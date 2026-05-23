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
        r_command = f'"{R_EXE_PATH}" --vanilla'  # 添加 --vanilla 选项
        process = subprocess.Popen(r_command, shell=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE, cwd=self.cwd)
        add_state(self.task_data, 2)
        add_log(self.task_data, "正在执行特征分析")
        for command in self.commands:
            process.stdin.write(command.encode('utf-8') + b"\n")  # 按行发送指令
            process.stdin.flush()

        process.stdin.close()
        max_progress = 0
        while True:
            time.sleep(0.01)
            output_line = process.stdout.readline().strip()
            if output_line:
                output_line = output_line.decode('utf-8')
                output_line = output_line.strip('"')
                print(f"Info: {output_line}")
                if "[ResponseLog][INFO]" in str(output_line):
                    info = output_line.split("[ResponseLog][INFO]: ")[1]
                    add_log(self.task_data, str(info))
                elif "[ResponseLog][PROGRESS]" in str(output_line):
                    info = output_line.split("[ResponseLog][PROGRESS]: ")[1]
                    set_state(self.task_data, int(info))
                    max_progress = int(info)
                elif "[ResponseLog][ERROR]" in str(output_line):
                    info = output_line.split("[ResponseLog][ERROR]: ")[1]
                    add_log(self.task_data, str(info), 'error')
                elif "[ResponseLog][WARN]" in str(output_line):
                    info = output_line.split("[ResponseLog][WARN]: ")[1]
                    add_log(self.task_data, str(info), 'warn')
            error = process.stderr.readline().strip()
            if error:
                print(f"Error: {error.decode('utf-8')}")
            if error == b'' and output_line == b'' and process.poll() is not None:
                print(max_progress)
                save_result(self.task_data, os.path.relpath(self.output_path, app.config['config']['UPLOAD_FOLDER']))
                set_state(self.task_data, 100)
                if max_progress < 100:
                    add_log(self.task_data, "任务异常终止", 'error')
                else:
                    add_log(self.task_data, "任务完成", 'sys')
                break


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
