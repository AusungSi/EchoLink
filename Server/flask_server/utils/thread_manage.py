import copy
import json
import math
import threading
import traceback
from concurrent.futures import ThreadPoolExecutor
import time

from flask_server.utils.request_utils import commit_task_info
from apscheduler.schedulers.background import BackgroundScheduler

scheduler = BackgroundScheduler()

thread_pool = ThreadPoolExecutor(max_workers=10)
task_pool_data_lock = threading.Lock()
task_pool = {}


def upload_data(task_info, base_url=None, api_key=None):
    task_info_copy = copy.copy(task_info)
    task_info_copy['result'] = json.dumps(task_info_copy['result'], ensure_ascii=False)
    task_info_copy['logs'] = json.dumps(task_info_copy['logs'], ensure_ascii=False)
    commit_task_info(task_info_copy, base_url, api_key)


def is_running(task_type, task_id):
    with task_pool_data_lock:
        print(task_pool)
        if task_type + str(task_id) not in task_pool:
            return False
        return True
def get_progress(task_type, task_id):
    with task_pool_data_lock:
        if task_type + str(task_id) not in task_pool:
            return 100
        task_data = task_pool[task_type + str(task_id)]
        if task_data is None:
            return 100
        with task_data['lock']:
            return task_data['info']['state']


def update_thread():
    with task_pool_data_lock:
        done_list = []
        for task_id, task_data in task_pool.items():
            with task_data['lock']:
                task = task_data['task']
                if task.done():
                    try:
                        print(task.result())
                    except Exception as e:
                        print(traceback.format_exc())
                        new_log = {
                            'time': time.strftime("%Y-%m-%d %H:%M:%S", time.localtime()),
                            'data': traceback.format_exc(),
                            'type': 'error'
                        }
                        task_data['info']['logs']['data'].append(new_log)
                        task_data['info']['state'] = -1
                    print(task_id + "完成")
                    done_list.append(task_id)
                if str(task_data['type']).endswith('Task'):
                    # 使用存储的配置信息
                    config_info = task_data.get('config_info', {})
                    upload_data(task_data['info'], 
                              config_info.get('BASE_URL'), 
                              config_info.get('API_KEY'))
        for task_id in done_list:
            task_pool.pop(task_id)


scheduler.add_job(update_thread, 'interval', seconds=5)
scheduler.start()


def add_log(task_data, logs, log_type='info'):
    if 'lock' not in task_data:
        return
    with task_data['lock']:
        new_log = {
            'time': time.strftime("%Y-%m-%d %H:%M:%S", time.localtime()),
            'data': logs,
            'type': log_type
        }
        task_data['info']['logs']['data'].append(new_log)


def add_state(task_data, step):
    if 'lock' not in task_data:
        return
    with task_data['lock']:
        task_data['info']['state'] += math.ceil(step)
        if task_data['info']['state'] >= 100:
            task_data['info']['state'] = 99


def set_state(task_data, step):
    if 'lock' not in task_data:
        return
    with task_data['lock']:
        task_data['info']['state'] = math.ceil(step)


def save_result(task_data, result):
    if 'lock' not in task_data:
        return
    with task_data['lock']:
        task_data['info']['result'].append(
            {'time': time.strftime("%Y-%m-%d %H:%M:%S", time.localtime()), 'data': result})


def create_new_task(task_type, task_id, task_function, *args, app_config=None):
    with task_pool_data_lock:
        if task_pool.__contains__(task_type + str(task_id)):
            return False
    
    # 获取配置信息
    config_info = {}
    if app_config is None:
        try:
            from flask import current_app
            config_info = {
                'BASE_URL': current_app.config['config']['BASE_URL'],
                'API_KEY': current_app.config['config']['API_KEY'],
                'EXPORT_FOLDER': current_app.config['config']['EXPORT_FOLDER'],
                'UPLOAD_FOLDER': current_app.config['config']['UPLOAD_FOLDER'],
                'R_EXE_PATH': current_app.config['config']['R_EXE_PATH']
            }
        except RuntimeError:
            # 在线程中没有Flask上下文
            config_info = {
                'BASE_URL': '',
                'API_KEY': '',
                'EXPORT_FOLDER': '',
                'UPLOAD_FOLDER': '',
                'R_EXE_PATH': ''
            }
    else:
        config_info = app_config
    
    lock = threading.Lock()
    start_log = {
        'time': time.strftime("%Y-%m-%d %H:%M:%S", time.localtime()),
        'data': '任务已提交',
        'type': 'sys'

    }
    with lock:
        task_data = {"lock": lock, "task": None, 'type': task_type,
                     "info": {"id": task_id, "result": [], "logs": {'data': [start_log]}, "state": 1},
                     "config_info": config_info}  # 存储配置信息
        if str(task_data['type']).endswith('Task'):
            upload_data(task_data['info'], config_info.get('BASE_URL'), config_info.get('API_KEY'))
        
        # 将app_config作为关键字参数传递给任务函数
        task = thread_pool.submit(task_function, *args, task_data=task_data, app_config=config_info)
        task_data['task'] = task
        with task_pool_data_lock:
            task_pool[task_type + str(task_id)] = task_data
    return True
