import datetime
import json
import os
import uuid
from flask import Blueprint, request
# 暂时注释掉，避免radiomics导入错误
# from flask_server.feature_extraction.feature_utils import feature_task
from flask_server.utils.response_utils import response_success, response_error
from flask_server.utils.thread_manage import create_new_task
from flask_server.utils.config import TEMP_FOLDER

extraction_bp = Blueprint('feature-extraction', __name__, url_prefix='/feature/extraction')


@extraction_bp.route('submit', methods=["post"])
def radiomics_feature():
    task = request.get_json()
    print(task['config'])
    current_time = datetime.datetime.now()
    directory_name = current_time.strftime("%Y-%m-%d")
    # 暂时返回错误，需要修复radiomics导入问题
    return response_error("Radiomics功能暂时不可用，请联系管理员修复numpy兼容性问题")
    # result = create_new_task('RadiomicsFeatureTask', task['id'],
    #                          feature_task,
    #                          json.loads(task['config']),
    #                          os.path.join(TEMP_FOLDER, directory_name, str(uuid.uuid4())), task['type'])

    return response_success(result)


@extraction_bp.route('submit_annotated', methods=["post"])
def extract_features_from_annotated_data():
    """
    对已标注的数据进行特征提取

    Request JSON:
    {
        "dataset_id": "数据集ID",
        "image_paths": ["0/0/US/image_0.png", ...],  # 要处理的图像路径列表
        "extraction_params": {
            "mode": "US",  # 提取模式：US, CEUS, PARA
            "method": 0,   # 0: Radiomics, 1: US专用特征
            "normalize": false,
            "resample": {"select": false, "x": 0, "y": 0, "z": 0}
        }
    }
    """
    try:
        data = request.get_json()
        dataset_id = data.get('dataset_id')
        image_paths = data.get('image_paths', [])
        extraction_params = data.get('extraction_params', {})

        if not dataset_id or not image_paths:
            return response_error("缺少必要参数")

        # 创建任务配置
        task_config = {
            'selectedParams': {'data': []},
            'classList': [],
            'modeList': [extraction_params],
            'inputType': {},
            'normalize': extraction_params.get('normalize', False),
            'resample': extraction_params.get('resample', {"select": False, "x": 0, "y": 0, "z": 0})
        }

        current_time = datetime.datetime.now()
        directory_name = current_time.strftime("%Y-%m-%d")
        output_path = os.path.join(TEMP_FOLDER, directory_name, str(uuid.uuid4()))

        # 创建任务
        task_id = str(uuid.uuid4())
        result = create_new_task('AnnotatedFeatureTask', task_id,
                               extract_features_from_dataset,
                               {
                                   'dataset_id': dataset_id,
                                   'image_paths': image_paths,
                                   'config': task_config,
                                   'output_path': output_path
                               })

        return response_success(result)

    except Exception as e:
        return response_error(f"提交特征提取任务失败: {str(e)}")


def extract_features_from_dataset(params):
    """
    从数据集中提取特征的任务函数（简化版，只支持基础特征）
    """
    import cv2
    import numpy as np
    import pandas as pd
    from flask_server.utils.thread_manage import add_log, set_state

    dataset_id = params['dataset_id']
    image_paths = params['image_paths']
    config = params['config']
    output_path = params['output_path']

    # 构建数据集根路径
    dataset_root = os.path.join("E:", "data", "medical-image-platform", "data", "image", dataset_id)

    # 准备数据
    results = []

    for idx, img_path in enumerate(image_paths):
        try:
            path_parts = img_path.split('/')
            if len(path_parts) != 4:
                continue

            category, case, modality, filename = path_parts

            # 构建完整路径
            image_full_path = os.path.join(dataset_root, img_path)
            mask_filename = filename.replace('image_', 'mask_')
            mask_full_path = os.path.join(dataset_root, category, case, modality, mask_filename)

            # 检查文件是否存在
            if os.path.exists(image_full_path) and os.path.exists(mask_full_path):
                # 读取图像和mask
                image = cv2.imread(image_full_path, cv2.IMREAD_GRAYSCALE)
                mask = cv2.imread(mask_full_path, cv2.IMREAD_GRAYSCALE)

                if image is not None and mask is not None:
                    # 提取基础特征
                    features = extract_basic_features(image, mask)

                    # 添加元数据
                    features.update({
                        'image_id': idx,
                        'case_name': f"{category}_{case}",
                        'category': category,
                        'case': case,
                        'modality': modality,
                        'filename': filename,
                        'dataset_id': dataset_id
                    })

                    results.append(features)

        except Exception as e:
            print(f"处理图像 {img_path} 时发生错误: {e}")
            continue

    # 保存结果
    if results:
        df = pd.DataFrame(results)
        os.makedirs(output_path, exist_ok=True)
        csv_path = os.path.join(output_path, f"basic_features.csv")
        df.to_csv(csv_path, index=False)
        print(f"特征提取完成，保存到: {csv_path}")
    else:
        print("未提取到任何特征")


def extract_basic_features(image, mask):
    """
    提取基础图像特征
    """
    # 获取ROI区域
    roi = cv2.bitwise_and(image, mask)
    roi_pixels = roi[mask > 0]

    if len(roi_pixels) == 0:
        return {}

    # 基础统计特征
    features = {
        'mean_intensity': float(np.mean(roi_pixels)),
        'std_intensity': float(np.std(roi_pixels)),
        'min_intensity': float(np.min(roi_pixels)),
        'max_intensity': float(np.max(roi_pixels)),
        'median_intensity': float(np.median(roi_pixels)),
        'area_pixels': int(np.sum(mask > 0)),
        'perimeter': 0.0,  # 需要轮廓计算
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
        'contrast': float(np.std(roi_pixels) ** 2),
        'homogeneity': float(1.0 / (1.0 + np.var(roi_pixels))),
        'energy': float(np.sum(roi_pixels ** 2) / len(roi_pixels))
    })

    return features


var_task = {'createBy': None, 'createTime': '2023-11-24 15:57:47', 'updateBy': None,
            'updateTime': '2023-11-24 15:57:47',
            'remark': None, 'id': 1, 'name': 'test', 'state': None, 'userId': None, 'logs': None, 'result': None,
            'type': None,
            'config': '{"selectedParams":{"pageSize":3,"pageNum":0,"data":[]},"label":{"name":"asas","id":0},'
                      '"normalize":true,"resample":{"select":false,"x":0,"y":0,"z":0}}'}
var_config = {"selectedParams": {"pageSize": 3, "pageNum": 0, "data": []}, "label": {"name": "asas", "id": 0},
              "normalize": True, "resample": {"select": False, "x": 0, "y": 0, "z": 0}}
