import datetime
import json
import os.path
import time
import subprocess
import threading
import uuid
from io import StringIO

import pandas as pd
from flask import current_app as app

from flask_server.utils.file_manage import *


from flask_server.utils.thread_manage import add_log, add_state, set_state, save_result


class FeatureAnalysisThread(threading.Thread):
    def __init__(self, config, input_path, output_path, class_label1, class_label2, task_data):
        super().__init__()
        input_path = os.path.normpath(input_path).replace('\\', '/')
        self.output_path = os.path.normpath(output_path)
        output_path = self.output_path.replace('\\', '/')

        if not input_path.endswith('/'):
            input_path += '/'
        if not output_path.endswith('/'):
            output_path += '/'
        self.mode_list = config['modeList']

        self.cwd = 'feature_analysis/StastsAnalysis'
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
        add_log(self.task_data, "正在初始化R语言环境")
        R_EXE_PATH = app.config['config']['R_EXE_PATH']

        # 记录详细的配置信息
        add_log(self.task_data, f"工作目录: {self.cwd}")
        add_log(self.task_data, f"R路径: {R_EXE_PATH}")
        add_log(self.task_data, f"命令数量: {len(self.commands)}")

        r_command = f'"{R_EXE_PATH}" --vanilla --no-save'

        try:
            process = subprocess.Popen(
                r_command,
                shell=True,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                cwd=self.cwd,
                bufsize=1,
                universal_newlines=False
            )

            add_log(self.task_data, f"R进程已启动，PID: {process.pid}")
            add_state(self.task_data, 2)
            add_log(self.task_data, "正在执行特征分析")

            # 发送所有命令
            for i, command in enumerate(self.commands, 1):
                add_log(self.task_data, f"发送命令 {i}/{len(self.commands)}: {command[:50]}...")
                process.stdin.write(command.encode('utf-8') + b"\n")
                process.stdin.flush()

            process.stdin.close()
            add_log(self.task_data, "所有命令已发送，等待R执行...")

            max_progress = 0
            stderr_lines = []
            stdout_lines = []

            # 使用非阻塞方式读取输出
            while True:
                # 检查进程是否结束
                poll_result = process.poll()

                # 读取stdout
                try:
                    output_line = process.stdout.readline()
                    if output_line:
                        output_line = output_line.decode('utf-8', errors='replace').strip()
                        stdout_lines.append(output_line)

                        if output_line:
                            output_line = output_line.strip('"')

                            if "[ResponseLog][INFO]" in output_line:
                                info = output_line.split("[ResponseLog][INFO]: ")[1]
                                add_log(self.task_data, str(info))
                            elif "[ResponseLog][PROGRESS]" in output_line:
                                info = output_line.split("[ResponseLog][PROGRESS]: ")[1]
                                progress = int(info)
                                set_state(self.task_data, progress)
                                max_progress = max(max_progress, progress)
                                add_log(self.task_data, f"进度更新: {progress}%")
                            elif "[ResponseLog][ERROR]" in output_line:
                                info = output_line.split("[ResponseLog][ERROR]: ")[1]
                                add_log(self.task_data, str(info), 'error')
                            elif "[ResponseLog][WARN]" in output_line:
                                info = output_line.split("[ResponseLog][WARN]: ")[1]
                                add_log(self.task_data, str(info), 'warn')
                            else:
                                # 记录普通R输出
                                print(f"R stdout: {output_line}")
                except Exception as e:
                    print(f"读取stdout错误: {e}")

                # 读取stderr
                try:
                    error_line = process.stderr.readline()
                    if error_line:
                        error_text = error_line.decode('utf-8', errors='replace').strip()
                        if error_text:
                            stderr_lines.append(error_text)
                            print(f"R stderr: {error_text}")

                            # 检测真正的错误(排除正常的包加载信息)
                            if any(keyword in error_text.lower() for keyword in ['error', 'fatal', 'cannot', 'failed']):
                                if 'loaded' not in error_text.lower():  # 排除"Loaded xxx"这类信息
                                    add_log(self.task_data, f"R错误: {error_text}", 'error')
                except Exception as e:
                    print(f"读取stderr错误: {e}")

                # 如果进程已结束且没有更多输出
                if poll_result is not None:
                    # 读取剩余的输出
                    remaining_out = process.stdout.read()
                    remaining_err = process.stderr.read()

                    if remaining_out:
                        stdout_lines.append(remaining_out.decode('utf-8', errors='replace'))
                    if remaining_err:
                        stderr_lines.append(remaining_err.decode('utf-8', errors='replace'))

                    break

                time.sleep(0.01)

            # 进程结束后的处理
            return_code = process.returncode
            add_log(self.task_data, f"R进程已结束，返回码: {return_code}")
            add_log(self.task_data, f"最大进度: {max_progress}%")

            if return_code != 0:
                # 任务失败
                error_summary = "\n".join(stderr_lines[-10:]) if stderr_lines else "未捕获到具体错误信息"
                add_log(self.task_data, f"任务异常终止，错误信息： {error_summary}", 'error')

                # 保存完整日志到文件用于调试
                log_file = os.path.join(self.output_path, 'r_error_log.txt')
                try:
                    with open(log_file, 'w', encoding='utf-8') as f:
                        f.write("=== STDOUT ===\n")
                        f.write("\n".join(stdout_lines))
                        f.write("\n\n=== STDERR ===\n")
                        f.write("\n".join(stderr_lines))
                    add_log(self.task_data, f"详细日志已保存到: {log_file}")
                except Exception as e:
                    print(f"保存日志文件失败: {e}")

                set_state(self.task_data, -1)  # 设置失败状态
            elif max_progress < 100:
                add_log(self.task_data, "任务未完成就退出", 'warn')
                set_state(self.task_data, -1)
            else:
                # 任务成功
                save_result(self.task_data, os.path.relpath(self.output_path, app.config['config']['UPLOAD_FOLDER']))
                set_state(self.task_data, 100)
                add_log(self.task_data, "任务完成", 'sys')

        except Exception as e:
            add_log(self.task_data, f"启动R进程失败: {str(e)}", 'error')
            set_state(self.task_data, -1)
            raise


def feature_analysis_task_with_init_input(config, task_data):
    add_log(task_data, "初始化输入数据")
    mode_list = config['modeList']
    task_info = get_task_info(config['input']['id'])
    input_list = json.loads(task_info['result'])
    current_time = datetime.datetime.now()
    directory_name = current_time.strftime("%Y-%m-%d")
    output_path = os.path.join(os.path.join(app.config['config']['UPLOAD_FOLDER'], "output"), directory_name, str(uuid.uuid4()))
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
            if len(result.values) != 2:
                return response_error("必须具有两个类别")
            if result.values[0][0] > result.values[1][0]:
                result.values[0] = result.values[1]
            if class_1 is not None:
                if class_1[0] != result.values[0][0]:
                    return response_error("必须具有两个类别")
            if class_2 is not None:
                if class_2[0] != result.values[1][0]:
                    return response_error("必须具有两个类别")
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
        result_csv.to_csv(os.path.join(output_path, key + '.csv'), index=False)
    add_log(task_data, "初始化完成")
    feature_analysis_task(config, output_path, output_path, class_1[1], class_2[1], task_data)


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


def feature_analysis_task(config_params, input_path, output_path, class_label1, class_label2, task_data=None):
    add_log(task_data, "开始进行特征分析")
    t = FeatureAnalysisThread(config_params, input_path, output_path, class_label1, class_label2, task_data)
    t.run()
    set_state(task_data, 100)
