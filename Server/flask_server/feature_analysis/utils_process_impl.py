import datetime
import glob
import json
import os.path
import queue
import re
import time
import subprocess
import threading
import uuid
from io import StringIO

import pandas as pd
from flask import current_app as app

from flask_server.utils.file_manage import *
from flask_server.utils.request_utils import get_task_info, get_selected_case_info
from flask_server.utils.thread_manage import add_log, add_state, set_state, save_result


def _abort_feature_analysis_task(task_data, message):
    """线程池任务内禁止 return response_error：不会进任务日志，且 state 不会结束。"""
    add_log(task_data, message, "error")
    set_state(task_data, 100)


def _feature_r_stderr_harmless(text: str) -> bool:
    """R 常把包加载信息打到 stderr（Windows 下偶带 BOM），勿当成任务失败。"""
    t = (text or "").replace("\r", "").strip()
    # UTF-8 BOM / 零宽字符会导致 startswith('loaded ') 失效，从而误报「R错误: Loaded glmnet」
    t = t.lstrip("\ufeff\u200b\u200c\u200d").strip()
    if not t:
        return True
    u = t.lower()
    if re.search(r"loaded\s+['\"]?glmnet", u) or re.search(r"loading\s+['\"]?glmnet", u):
        return True
    if re.search(r"loading\s+required\s+package", u):
        return True
    if u.startswith("loading ") or u.startswith("loaded "):
        return True
    if u.startswith("attaching package"):
        return True
    if "registered s3 methods" in u:
        return True
    if u.startswith("the following object") or u.startswith("the following objects"):
        return True
    if u.startswith("note:") and "package" in u:
        return True
    # R 小版本不一致时的提示，非致命错误
    if "was built under r version" in u:
        return True
    if re.match(r"^\d+:\s*package\s+['\"]", u):
        return True
    if u.startswith("warning messages:") or u.startswith("in addition: warning"):
        return True
    # 包启动时打到 stderr 的短行（常见于 caret 依赖加载）
    if re.match(r"^(margin|element|impute|filter|cov|smooth|var|get_legend)\s*$", u):
        return True
    if re.search(r"\bcorrplot\s+[\d.]+\s+loaded\s*$", u):
        return True
    if re.search(r"\brandomforest\s+[\d.]+\s*$", u) and "type" not in u:
        return True
    return False


def _select_feature_image_file(image_paths):
    """
    模态目录下常有 image.png、image_0.png、image_1.png 等多文件；listdir 顺序不定，
    若简单覆盖为「最后一个」会与 mask 不对齐，导致 ROI 全黑、特征全 0。
    优先 image_0.png，其次 image.png，再按 image_<数字> 的最小编号，否则按文件名排序取第一个。
    """
    if not image_paths:
        return None
    paths = list(dict.fromkeys(image_paths))
    lower_base = {os.path.basename(p).lower(): p for p in paths}

    if "image_0.png" in lower_base:
        return lower_base["image_0.png"]
    if "image.png" in lower_base:
        return lower_base["image.png"]

    numbered = []
    for p in paths:
        base = os.path.basename(p).lower()
        m = re.match(r"image_(\d+)\.(png|jpg|jpeg)$", base)
        if m:
            numbered.append((int(m.group(1)), p))
    if numbered:
        numbered.sort(key=lambda x: x[0])
        return numbered[0][1]

    return sorted(paths, key=lambda x: os.path.basename(x).lower())[0]


def extract_features_from_patients(selected_data, mode_list, processing_method, task_data):
    """
    从选中的患者数据中提取特征

    数据结构说明：
    - 数据集路径: E:/data/medical-image-platform/data/image/{dataset_id}/
    - 目录结构: {dataset_id}/{category}/{case}/{modality}/
    - 文件: image.png (或 Image.png) 和 mask.png

    返回格式与 feature_analysis_task_with_init_input 期望的 input_list 相同:
    [
        {
            'data': {
                'mode': 'US',
                'data': '<CSV格式的特征数据>'
            }
        },
        ...
    ]
    """
    import cv2
    import numpy as np

    add_log(task_data, f"开始特征提取，处理方法: {processing_method}")

    # 获取患者数据
    patient_list = get_selected_case_info(selected_data)
    add_log(task_data, f"获取到 {len(patient_list)} 个患者的数据")

    # 按模态组织特征数据
    features_by_mode = {mode: [] for mode in mode_list}

    # 遍历每个患者
    for patient_idx, patient in enumerate(patient_list):
        patient_id = patient.get('id')
        patient_name = patient.get('patientName', f'Patient_{patient_idx}')
        dataset_id = patient.get('dataSet')  # 数据集ID（数据库主键）
        pathology_number = patient.get('pathologyNumber', '')  # 病理号，如: Liver_HCC_ICC_C0_P0

        add_log(task_data, f"处理患者 {patient_idx + 1}/{len(patient_list)}: {patient_name}")
        add_log(task_data, f"  - 患者ID: {patient_id}")
        add_log(task_data, f"  - 数据集ID: {dataset_id}")
        add_log(task_data, f"  - 病理号: {pathology_number}")

        # 从病理号中提取数据集名称和类别、案例信息
        # 格式: Liver_HCC_ICC_C0_P0 -> 数据集: Liver_HCC_ICC, 类别: 0, 案例: 0
        if not pathology_number:
            add_log(task_data, f"  警告: 患者 {patient_name} 缺少病理号，跳过", 'warn')
            continue

        # 解析病理号
        parts = pathology_number.split('_C')
        if len(parts) != 2:
            add_log(task_data, f"  警告: 病理号格式不正确: {pathology_number}，跳过", 'warn')
            continue

        dataset_prefix = parts[0]  # 如: Liver_HCC_ICC
        category_and_patient = parts[1]  # 如: 0_P0

        if '_P' not in category_and_patient:
            add_log(task_data, f"  警告: 病理号格式不正确: {pathology_number}，跳过", 'warn')
            continue

        category = category_and_patient.split('_P')[0]  # 类别号，如: 0
        patient_case = category_and_patient.split('_P')[1]  # 案例号，如: 0

        add_log(task_data, f"  - 解析: 数据集前缀={dataset_prefix}, 类别={category}, 案例={patient_case}")

        # 查找匹配的数据集目录
        base_path = r"E:\data\medical-image-platform\data\image"
        dataset_root = None

        if os.path.exists(base_path):
            # 列出所有数据集目录
            available_datasets = [d for d in os.listdir(base_path) if os.path.isdir(os.path.join(base_path, d))]

            # 尝试通过检查每个数据集目录下是否有匹配的病理号结构
            for ds_dir in available_datasets:
                ds_path = os.path.join(base_path, ds_dir)
                # 检查是否存在 {ds_path}/{category}/{patient_case} 目录
                expected_path = os.path.join(ds_path, category, patient_case)
                if os.path.exists(expected_path):
                    dataset_root = ds_path
                    add_log(task_data, f"  ✓ 找到匹配的数据集: {ds_dir}")
                    break

            if not dataset_root:
                add_log(task_data, f"  警告: 未找到匹配的数据集目录", 'warn')
                add_log(task_data, f"  可用的数据集: {', '.join(available_datasets)}", 'warn')
                continue
        else:
            add_log(task_data, f"  错误: 基础路径不存在: {base_path}", 'error')
            continue

        add_log(task_data, f"  - 数据集路径: {dataset_root}")
        add_log(task_data, f"  - 将检查的模态: {mode_list}")

        # 遍历请求的模态，提取特征
        for mode in mode_list:
            # 构建模态路径: {dataset_root}/{category}/{patient_case}/{mode}/
            modality_path = os.path.join(dataset_root, category, patient_case, mode)

            add_log(task_data, f"  - 检查模态路径: {modality_path}")

            if not os.path.exists(modality_path):
                add_log(task_data, f"    模态目录不存在，跳过", 'warn')
                continue

            # 查找图像和mask文件
            image_candidates = []
            mask_file = None

            try:
                files_in_modality = os.listdir(modality_path)
                add_log(task_data, f"    文件列表: {files_in_modality}")
            except Exception as e:
                add_log(task_data, f"    错误: 无法访问目录: {str(e)}", 'error')
                continue

            for filename in files_in_modality:
                filename_lower = filename.lower()
                # 匹配图像文件：image.png, image_0.png, image_1.png 等
                if filename_lower.startswith('image') and filename_lower.endswith(('.png', '.jpg', '.jpeg')):
                    image_candidates.append(os.path.join(modality_path, filename))
                elif filename_lower == 'mask.png':
                    mask_file = os.path.join(modality_path, filename)

            image_file = _select_feature_image_file(image_candidates)
            if len(image_candidates) > 1:
                add_log(
                    task_data,
                    f"    多幅候选图像 {len(image_candidates)} 个，选用: {os.path.basename(image_file)}",
                    "info",
                )

            # 检查是否找到文件
            if not mask_file:
                add_log(task_data, f"    警告: 未找到mask.png文件", 'warn')
                continue

            if not image_file:
                add_log(task_data, f"    警告: 未找到图像文件", 'warn')
                continue

            # 提取特征
            try:
                # 读取mask
                mask = cv2.imread(mask_file, cv2.IMREAD_GRAYSCALE)

                if mask is None:
                    add_log(task_data, f"    错误: 无法读取mask文件", 'error')
                    continue

                # TODO: 这里应该从数据库读取图像，但现在先从文件读取
                image = cv2.imread(image_file, cv2.IMREAD_GRAYSCALE)

                if image is None:
                    add_log(task_data, f"    错误: 无法读取图像文件", 'error')
                    continue

                # 尺寸不一致时 bitwise_and 后 ROI 常为空，表现为特征全 0
                if mask.shape[:2] != image.shape[:2]:
                    add_log(
                        task_data,
                        f"    警告: mask{mask.shape[:2]} 与 图像{image.shape[:2]} 尺寸不一致，已将 mask 缩放到图像大小",
                        "warn",
                    )
                    mask = cv2.resize(
                        mask,
                        (image.shape[1], image.shape[0]),
                        interpolation=cv2.INTER_NEAREST,
                    )

                fg = int(cv2.countNonZero(mask))
                add_log(
                    task_data,
                    f"    特征匹配: 图像={os.path.basename(image_file)}, 尺寸={image.shape[1]}x{image.shape[0]}, mask 前景像素={fg}",
                    "info",
                )
                if fg == 0:
                    add_log(
                        task_data,
                        f"    警告: mask 无前景像素，该样本强度/形状特征将为 0（请检查标注是否保存为 mask.png）",
                        "warn",
                    )

                # 提取特征
                features = extract_basic_features_for_analysis(image, mask)

                # 添加元数据
                features.update({
                    'image_id': patient_idx,
                    'patient_id': patient_id,
                    'patient_name': patient_name,
                    'class': category,
                    'class_name': category,
                    'category': category,
                    'case': patient_case,
                    'modality': mode,
                    'pathology_number': pathology_number,
                })

                features_by_mode[mode].append(features)
                add_log(task_data, f"    ✓ 成功提取特征")

            except Exception as e:
                add_log(task_data, f"    错误: 提取特征时出错: {str(e)}", 'error')

    # 转换为期望的格式
    input_list = []
    for mode in mode_list:
        if features_by_mode[mode]:
            df = pd.DataFrame(features_by_mode[mode])
            csv_string = df.to_csv(index=False)

            input_list.append({
                'data': {
                    'mode': mode,
                    'data': csv_string
                }
            })
            add_log(task_data, f"模态 {mode}: 提取了 {len(features_by_mode[mode])} 个样本的特征")
        else:
            add_log(task_data, f"警告: 模态 {mode} 未提取到任何特征", 'warn')

    return input_list


def extract_basic_features_for_analysis(image, mask):
    """
    提取基础图像特征（用于特征分析）
    """
    import cv2
    import numpy as np

    # 获取ROI区域
    roi = cv2.bitwise_and(image, mask)
    roi_pixels = roi[mask > 0]

    if len(roi_pixels) == 0:
        return {
            'mean_intensity': 0.0,
            'std_intensity': 0.0,
            'min_intensity': 0.0,
            'max_intensity': 0.0,
            'median_intensity': 0.0,
            'area_pixels': 0,
            'perimeter': 0.0,
            'compactness': 0.0,
            'eccentricity': 0.0,
            'contrast': 0.0,
            'homogeneity': 0.0,
            'energy': 0.0
        }

    # 基础统计特征
    features = {
        'mean_intensity': float(np.mean(roi_pixels)),
        'std_intensity': float(np.std(roi_pixels)),
        'min_intensity': float(np.min(roi_pixels)),
        'max_intensity': float(np.max(roi_pixels)),
        'median_intensity': float(np.median(roi_pixels)),
        'area_pixels': int(np.sum(mask > 0)),
        'perimeter': 0.0,
        'compactness': 0.0,
        'eccentricity': 0.0
    }

    # 计算轮廓特征
    try:
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if contours:
            largest_contour = max(contours, key=cv2.contourArea)
            features['perimeter'] = float(cv2.arcLength(largest_contour, True))

            # 计算紧凑度
            if features['perimeter'] > 0:
                features['compactness'] = float(4 * np.pi * features['area_pixels'] / (features['perimeter'] ** 2))

            # 计算椭圆拟合
            if len(largest_contour) >= 5:
                ellipse = cv2.fitEllipse(largest_contour)
                a, b = ellipse[1][0] / 2, ellipse[1][1] / 2  # 长短轴
                if a > 0 and b > 0:
                    features['eccentricity'] = float(np.sqrt(1 - (min(a, b) / max(a, b)) ** 2))
    except Exception as e:
        print(f"计算轮廓特征时出错: {e}")

    # 纹理特征（简单版本）
    features.update({
        'contrast': float(np.std(roi_pixels) ** 2) if len(roi_pixels) > 0 else 0.0,
        'homogeneity': float(1.0 / (1.0 + np.var(roi_pixels))) if len(roi_pixels) > 0 and np.var(roi_pixels) > 0 else 1.0,
        'energy': float(np.sum(roi_pixels ** 2) / len(roi_pixels)) if len(roi_pixels) > 0 else 0.0
    })

    return features


def _collect_feature_analysis_plot_files(output_path, mode_list=None):
    """扫描 R 在 savepath 下生成的图。savepath = basepath/modality（见 process.R），与 weighted_features 同目录。"""
    if not output_path or not os.path.isdir(output_path):
        return []
    mode_list = mode_list or []
    modality_key = "+".join(mode_list)
    search_roots = []
    if modality_key:
        sub = os.path.join(output_path, modality_key)
        if os.path.isdir(sub):
            search_roots.append(sub)
    search_roots.append(output_path)

    fixed = [
        ("heatmap.png", "特征热力图"),
        ("roc.png", "ROC 曲线（多模型）"),
        ("nomogram.png", "诺莫图"),
        ("corr.png", "特征相关性矩阵"),
        ("cv_lasso_model.png", "Lasso 交叉验证曲线"),
        ("multi_boxplot.png", "多特征箱线图"),
        ("multi_density.png", "多特征密度图"),
    ]
    out = []
    seen_rel = set()

    for search_root in search_roots:
        for fn, label in fixed:
            fp = os.path.join(search_root, fn)
            if not os.path.isfile(fp):
                continue
            rel = os.path.relpath(fp, output_path).replace("\\", "/")
            if rel in seen_rel:
                continue
            out.append({"file": rel, "label": label})
            seen_rel.add(rel)
        for pattern in ("hist_*.png", "boxplot_*.png", "scatter_*.png"):
            for fp in sorted(glob.glob(os.path.join(search_root, pattern))):
                rel = os.path.relpath(fp, output_path).replace("\\", "/")
                if rel in seen_rel:
                    continue
                fn = os.path.basename(fp)
                if fn.startswith("hist_"):
                    label = "直方图: " + fn[5:-4]
                elif fn.startswith("boxplot_"):
                    label = "箱线图: " + fn[8:-4]
                elif fn.startswith("scatter_"):
                    label = "散点图: " + fn[8:-4]
                else:
                    label = fn
                out.append({"file": rel, "label": label})
                seen_rel.add(rel)
    return out


def _save_feature_analysis_task_result(task_data, output_path, upload_folder, mode_list):
    """与特征提取任务一致：result 条目的 data 为 { mode, path, data: CSV文本 }，供前端查看/下载。"""
    relp = os.path.relpath(output_path, upload_folder)
    modality_key = "+".join(mode_list)
    weighted_path = os.path.join(output_path, modality_key, "weighted_features.csv")
    payload = {"mode": "feature_analysis", "path": relp.replace("\\", "/")}
    try:
        if os.path.isfile(weighted_path):
            with open(weighted_path, "r", encoding="utf-8", errors="replace") as fp:
                payload["data"] = fp.read()
        else:
            add_log(
                task_data,
                f"[WARN] 未找到加权特征 CSV（路径 {weighted_path}），前端可能无法预览下载",
                "warn",
            )
    except OSError as e:
        add_log(task_data, f"[WARN] 读取 weighted_features.csv 失败: {e}", "warn")
    try:
        plot_files = _collect_feature_analysis_plot_files(output_path, mode_list)
        if plot_files:
            payload["plotFiles"] = plot_files
    except OSError:
        pass
    save_result(task_data, payload)


class FeatureAnalysisThread(threading.Thread):
    def __init__(self, config, input_path, output_path, class_label1, class_label2, task_data, app_config=None):
        super().__init__()
        input_path = os.path.normpath(input_path).replace('\\', '/')
        self.output_path = os.path.normpath(output_path)
        output_path = self.output_path.replace('\\', '/')

        if not input_path.endswith('/'):
            input_path += '/'
        if not output_path.endswith('/'):
            output_path += '/'
        self.mode_list = config['modeList']

        self.cwd = 'flask_server/feature_analysis/StastsAnalysis'

        # 获取配置
        if app_config is not None:
            self.r_exe_path = app_config['R_EXE_PATH']
            self.upload_folder = app_config['UPLOAD_FOLDER']
        else:
            self.r_exe_path = app.config['config']['R_EXE_PATH']
            self.upload_folder = app.config['config']['UPLOAD_FOLDER']

        self.commands_init = [
            'source("FunctionSets.R")',
            'save.image("workspace.RData")',
            'modality <<- "{}"'.format("+".join(self.mode_list)),
            'class_label1 <<- "{}"'.format(class_label1),
            'class_label2 <<- "{}"'.format(class_label2),
            'input_path <<- "{}"'.format(input_path),
            'output_path <<- "{}"'.format(output_path),
            'source("Para.R")',
            'source("process.R")',
            'q()',
            'n'
        ]
        self.commands_load = [
            'load("workspace.RData")',
            'modality <<- "{}"'.format("+".join(self.mode_list)),
            'class_label1 <<- "{}"'.format(class_label1),
            'class_label2 <<- "{}"'.format(class_label2),
            'input_path <<- "{}"'.format(input_path),
            'output_path <<- "{}"'.format(output_path),
            'source("Para.R")',
            'source("process.R")',
            'q()',
            'n'
        ]
        self.commands = self.commands_init
        self.task_data = task_data

    def run(self):
        import traceback

        try:
            add_log(self.task_data, "正在初始化R语言环境")

            # 检查工作目录是否存在
            if not os.path.exists(self.cwd):
                add_log(self.task_data, f"错误：工作目录不存在: {self.cwd}", 'error')
                set_state(self.task_data, 100)
                return

            add_log(self.task_data, f"工作目录: {os.path.abspath(self.cwd)}")

            # ⭐ 关键修改：使用实例变量而不是app.config
            R_EXE_PATH = self.r_exe_path
            add_log(self.task_data, f"R语言路径: {R_EXE_PATH}")

            # 检查R可执行文件是否存在
            if not os.path.exists(R_EXE_PATH):
                add_log(self.task_data, f"错误：R可执行文件不存在: {R_EXE_PATH}", 'error')
                set_state(self.task_data, 100)
                return

            r_command = f'"{R_EXE_PATH}" --vanilla --quiet'
            add_log(self.task_data, f"将执行 {len(self.commands)} 条R命令")

            # 输出命令列表用于调试
            add_log(self.task_data, "R命令列表:")
            for i, cmd in enumerate(self.commands, 1):
                add_log(self.task_data, f"{i}. {cmd}")

            add_log(self.task_data, "正在启动R进程...")

            process = subprocess.Popen(
                r_command,
                shell=True,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                cwd=self.cwd,
                bufsize=0,
                universal_newlines=False
            )

            add_log(self.task_data, f"R进程已启动，PID: {process.pid}")
            add_state(self.task_data, 2)
            add_log(self.task_data, "开始向R进程发送命令")

            # 发送命令
            try:
                for i, command in enumerate(self.commands, 1):
                    process.stdin.write(command.encode('utf-8') + b"\n")
                    process.stdin.flush()
                    if i <= 3 or i == len(self.commands):
                        add_log(self.task_data, f"已发送命令 {i}/{len(self.commands)}")
                process.stdin.close()
                add_log(self.task_data, "所有命令已发送，等待R执行...")
            except Exception as e:
                add_log(self.task_data, f"发送命令时出错: {str(e)}", 'error')
                process.terminate()
                set_state(self.task_data, 100)
                return

            add_log(self.task_data, "正在执行特征分析")

            max_progress = 0
            all_errors = []
            no_output_count = 0
            # 单线程交替 readline(stdout)/readline(stderr) 会在一侧无输出时永久阻塞；
            # R 包加载等信息常走 stderr，导致卡在 stdout.readline()，表现为「步骤2 后不动」。
            line_queue = queue.Queue()
            queue_timeout = 0.05
            max_idle_iters = int(30 / queue_timeout)

            def _pipe_reader(pipe, name):
                try:
                    for raw in iter(pipe.readline, b""):
                        line_queue.put((name, raw))
                except Exception:
                    pass
                finally:
                    try:
                        pipe.close()
                    except Exception:
                        pass

            t_out = threading.Thread(
                target=_pipe_reader, args=(process.stdout, "stdout"), daemon=True, name="r-stdout"
            )
            t_err = threading.Thread(
                target=_pipe_reader, args=(process.stderr, "stderr"), daemon=True, name="r-stderr"
            )
            t_out.start()
            t_err.start()

            def _consume_r_line(tag, raw_line):
                nonlocal max_progress
                if not raw_line:
                    return
                piece = raw_line.strip()
                if not piece:
                    return
                if tag == "stdout":
                    try:
                        output_line = piece.decode("utf-8", errors="ignore").strip('"')
                        print(f"R输出: {output_line}")
                        if "[ResponseLog][INFO]" in output_line:
                            info = output_line.split("[ResponseLog][INFO]: ")[1]
                            add_log(self.task_data, str(info))
                        elif "[ResponseLog][PROGRESS]" in output_line:
                            info = output_line.split("[ResponseLog][PROGRESS]: ")[1]
                            progress = int(info)
                            set_state(self.task_data, progress)
                            max_progress = progress
                            add_log(self.task_data, f"进度: {progress}%")
                        elif "[ResponseLog][ERROR]" in output_line:
                            info = output_line.split("[ResponseLog][ERROR]: ")[1]
                            add_log(self.task_data, str(info), "error")
                            all_errors.append(info)
                        elif "[ResponseLog][WARN]" in output_line:
                            info = output_line.split("[ResponseLog][WARN]: ")[1]
                            add_log(self.task_data, str(info), "warn")
                    except Exception as e:
                        print(f"解析输出时出错: {e}")
                else:
                    try:
                        error_str = piece.decode("utf-8", errors="ignore")
                        if error_str and not _feature_r_stderr_harmless(error_str):
                            print(f"R错误: {error_str}")
                            all_errors.append(error_str)
                            add_log(self.task_data, f"R错误: {error_str}", "error")
                    except Exception as e:
                        print(f"解析错误时出错: {e}")

            while True:
                try:
                    tag, raw_line = line_queue.get(timeout=queue_timeout)
                    no_output_count = 0
                    _consume_r_line(tag, raw_line)
                except queue.Empty:
                    no_output_count += 1
                    if process.poll() is not None:
                        while True:
                            try:
                                tag2, raw2 = line_queue.get_nowait()
                                _consume_r_line(tag2, raw2)
                            except queue.Empty:
                                break
                        break
                    if no_output_count >= max_idle_iters:
                        add_log(self.task_data, "R进程长时间无响应，强制终止", "error")
                        process.terminate()
                        time.sleep(1)
                        if process.poll() is None:
                            process.kill()
                        set_state(self.task_data, 100)
                        return

            t_out.join(timeout=2)
            t_err.join(timeout=2)

            # 处理结束
            add_log(self.task_data, f"R进程已结束，返回码: {process.returncode}")
            add_log(self.task_data, f"最大进度: {max_progress}%")

            # 再次剔除误收集的 stderr 噪声（如带 BOM 的 Loaded glmnet）
            real_errors = [e for e in all_errors if not _feature_r_stderr_harmless(e)]

            # 与 FeatureExtraction 一致：写入 CSV 文本，避免前端只拿到路径字符串而无法「查看结果」
            _save_feature_analysis_task_result(
                self.task_data, self.output_path, self.upload_folder, self.mode_list
            )
            set_state(self.task_data, 100)

            if max_progress < 100:
                if real_errors:
                    error_summary = "\n".join(real_errors[-5:])
                    add_log(self.task_data, f"任务异常终止，错误信息：\n{error_summary}", 'error')
                elif process.returncode not in (0, None):
                    add_log(
                        self.task_data,
                        "任务异常终止：R 退出码非 0，且未收到 [ResponseLog] 进度；"
                        "stderr 中亦无有效报错（若曾出现 Loaded glmnet 属正常包加载提示）。"
                        "请在工作目录 StastsAnalysis 下用 R 交互执行 source(\"Para.R\"); source(\"process.R\") "
                        "或检查样本量、US.csv 列名与 Para.R 中 feature_select_method 等配置。",
                        "error",
                    )
                else:
                    add_log(self.task_data, "任务异常终止，未捕获到错误信息。可能是样本数量不足或R脚本执行失败。",
                            'error')
            else:
                add_log(self.task_data, "任务完成", 'sys')

        except Exception as e:
            add_log(self.task_data, f"Python异常: {str(e)}", 'error')
            add_log(self.task_data, f"堆栈跟踪: {traceback.format_exc()}", 'error')
            set_state(self.task_data, 100)





def feature_analysis_task_with_init_input(config, task_data=None, app_config=None):
    add_log(task_data, "初始化输入数据")

    # 调试：打印配置信息
    print(f"DEBUG: Received config keys: {config.keys()}")
    print(f"DEBUG: processingMethod = {config.get('processingMethod')}")
    print(f"DEBUG: modeList = {config.get('modeList')}")
    print(f"DEBUG: Full config: {json.dumps(config, indent=2, ensure_ascii=False)}")

    # 检查必要的配置字段
    if 'modeList' not in config:
        error_msg = f"配置中缺少 'modeList' 字段。当前配置: {list(config.keys())}"
        add_log(task_data, error_msg, 'error')
        raise KeyError(error_msg)

    mode_list = config['modeList']

    # 检查 modeList 是否为空
    if not mode_list or len(mode_list) == 0:
        error_msg = (
            f"modeList 为空，无法进行特征提取。\n"
            f"当前配置: {json.dumps(config, indent=2, ensure_ascii=False)}\n\n"
            f"请在配置界面中选择至少一个模态（如: US, CEUS, PARA）"
        )
        add_log(task_data, error_msg, 'error')
        raise ValueError(error_msg)

    add_log(task_data, f"选择的模态: {', '.join(mode_list)}")
    processing_method = config.get('processingMethod')

    # 判断是从已有任务获取数据，还是从选中的患者数据开始
    if 'selectedData' in config and config['selectedData'].get('data'):
        # 工作流程：选中患者数据 -> 特征提取 -> 特征分析（集成模式）
        add_log(task_data, f"检测到患者数据输入，将执行完整的特征提取和分析流程")
        selected_data = config['selectedData']

        # 先进行特征提取
        add_log(task_data, f"步骤1: 对 {len(selected_data.get('data', []))} 个患者进行特征提取")
        input_list = extract_features_from_patients(selected_data, mode_list, processing_method, task_data)

        if not input_list:
            error_msg = "特征提取未产生任何结果"
            add_log(task_data, error_msg, 'error')
            raise ValueError(error_msg)

        add_log(task_data, f"特征提取完成，共提取 {len(input_list)} 个模态的特征")

    elif 'input' in config and isinstance(config['input'], dict) and 'id' in config['input']:
        # 从已完成的特征提取任务获取数据
        input_task_id = config['input']['id']
        add_log(task_data, f"从特征提取任务 {input_task_id} 获取数据")
        try:
            task_info = get_task_info(input_task_id)
            input_list = json.loads(task_info['result'])
        except Exception as e:
            add_log(task_data, f"无法获取任务结果: {str(e)}", 'error')
            raise

    else:
        error_msg = (
            f"无法确定输入数据源。\n"
            f"processingMethod = {processing_method}\n"
            f"config keys = {list(config.keys())}\n\n"
            f"需要以下之一：\n"
            f"  - config['selectedData']: 选中的患者数据\n"
            f"  - config['input']['id']: 已完成的特征提取任务ID\n"
        )
        add_log(task_data, error_msg, 'error')
        raise ValueError(error_msg)

    # 继续处理特征数据
    add_log(task_data, "步骤2: 进行特征分析")
    current_time = datetime.datetime.now()
    directory_name = current_time.strftime("%Y-%m-%d")

    # 使用 app_config 而不是直接访问 app.config
    if app_config and 'UPLOAD_FOLDER' in app_config:
        upload_folder = app_config['UPLOAD_FOLDER']
    else:
        # 如果没有传递 app_config，尝试从 Flask 上下文获取，或使用默认值
        try:
            upload_folder = app.config['config']['UPLOAD_FOLDER']
        except (RuntimeError, KeyError):
            # 使用默认路径
            upload_folder = r"E:\data\medical-image-platform\upload"
            add_log(task_data, f"警告: 使用默认上传路径: {upload_folder}", 'warn')

    output_path = os.path.join(upload_folder, "output", directory_name, str(uuid.uuid4()))
    os.makedirs(output_path, exist_ok=True)
    class_1 = None
    class_2 = None
    mode_df = {}
    merge_ids = None

    for input_info in input_list:
        data = input_info['data']
        mode = data['mode']
        if mode in mode_list:
            df = pd.read_csv(StringIO(data['data']), index_col=False).drop_duplicates(subset='image_id')

            df = df.loc[:, ~df.columns.str.contains('Unnamed')]
            result = df.groupby('class')['class_name'].apply(lambda x: x.unique()[0]).reset_index()
            n_cls = result.shape[0]
            add_log(
                task_data,
                f"本模态 {mode} 特征表中共有 {len(df)} 条样本、{n_cls} 个类别（class 列）",
            )
            if n_cls != 2:
                by_cls = (
                    df.groupby("class")["class_name"]
                    .apply(lambda x: ",".join(map(str, x.unique())))
                    .to_dict()
                )
                _abort_feature_analysis_task(
                    task_data,
                    "智能分析为二分类流程，需要 **恰好两个类别** 的样本（例如病理号中同时包含 C0 与 C1 的案例）。"
                    f"当前已选数据在模态 {mode} 下只有 {n_cls} 类: {by_cls}。"
                    "请在「已选数据」中同时勾选两个不同类别后再提交。",
                )
                return
            if result.values[0][0] > result.values[1][0]:
                result.values[0] = result.values[1]
            if class_1 is not None:
                if class_1[0] != result.values[0][0]:
                    _abort_feature_analysis_task(
                        task_data,
                        "多模态合并时各类别需一致：当前模态与之前模态的「第一类」标签不匹配，请检查所选数据。",
                    )
                    return
            if class_2 is not None:
                if class_2[0] != result.values[1][0]:
                    _abort_feature_analysis_task(
                        task_data,
                        "多模态合并时各类别需一致：当前模态与之前模态的「第二类」标签不匹配，请检查所选数据。",
                    )
                    return
            else:
                class_1 = (result.values[0][0], result.values[0][1])
                class_2 = (result.values[1][0], result.values[1][1])
            df['class'].replace({result.values[0][0]: 0, result.values[1][0]: 1}, inplace=True)
            # df.rename(columns=rename_columns, inplace=True)
            # 重新排序列
            df = df.reindex(columns=[col for col in df.columns if col != 'class'] + ['class'])
            mode_df[mode] = df

            if merge_ids is None:
                merge_ids = df['image_id'].to_frame()
                merge_ids.to_csv('{}merge_ids.csv'.format(mode), index=False)
            else:
                merge_ids = merge_ids.merge(df['image_id'], on=['image_id'])
                merge_ids.to_csv('{}merge_ids.csv'.format(mode), index=False)
    for key in mode_df.keys():
        result_csv = merge_ids.merge(mode_df[key], on=['image_id'])
        csv_file_path = os.path.join(output_path, key + '.csv')
        result_csv.to_csv(csv_file_path, index=False)
        add_log(task_data, f"已保存CSV文件: {csv_file_path}")
        add_log(task_data, f"CSV文件包含 {len(result_csv)} 行数据，{len(result_csv.columns)} 列特征")

    add_log(task_data, "初始化完成")
    add_log(task_data, f"类别标签: {class_1[1]} vs {class_2[1]}")
    add_log(task_data, f"输入/输出路径: {output_path}")
    feature_analysis_task(config, output_path, output_path, class_1[1], class_2[1], task_data, app_config)


def analysis_result_path(path):
    items = os.listdir(path)
    result = {"images": []}
    for item in items:
        if os.path.isdir(os.path.join(path, item)) and ("US" in item or "CEUS" in item or "PARA" in item):
            mode_path = os.path.join(path, item)
            images = os.listdir(mode_path)
            for image in images:
                if image.endswith(".jpg") or image.endswith(".png"):
                    url = get_url_from_file_path(os.path.join(mode_path, image))
                    result['images'].append({"url": url, "name": image})
    return result


def feature_analysis_task(config_params, input_path, output_path, class_label1, class_label2, task_data=None, app_config=None):
    add_log(task_data, "开始进行特征分析")
    t = FeatureAnalysisThread(config_params, input_path, output_path, class_label1, class_label2, task_data, app_config)
    t.start()  # 使用 start() 而不是 run(),让线程异步执行
    t.join()   # 等待线程完成
    # set_state 已经在线程内部设置为100,这里不需要重复设置
