import json

import requests
from flask import current_app as app
import math

request_config={
    'BASE_URL':"",
    "API_KEY":"",
}

def init_request_config(config):
    request_config['BASE_URL'] = config['server']['data-server-url']
    request_config['API_KEY'] = config['server']['apikey']

def get_selected_case_info(selected_params, api_key=None):
    """
    获取选择的案例数据
    :param selected_params: 选择参数
    :param api_key: API密钥（用于线程中调用）
    :return: 案例数据列表
    """
    #print(selected_params)
    #{'pageSize': 3, 'pageNum': 0, 'data': [{'selected': True, 'anaPatient': {'pageNum': 1, 'pageSize': 3, 'dataTagList': []}}]}
    # 如果没有传入api_key，尝试从Flask上下文获取
    if api_key is None:
        try:
            from flask import current_app
            api_key = current_app.config['config']['API_KEY']
        except RuntimeError:
            api_key = request_config['API_KEY']
    
    total_page = 1
    page_num = 1
    total_rows = []
    while page_num <= total_page:
        response = requests.post(
            request_config['BASE_URL'] + "/patient/patient/api/listSelected?apiKey=" + api_key + "&pageSize=10&pageNum=" + str(page_num),
            json=selected_params)
        page_num += 1
        reponse_dict = json.loads(response.text)

        total = reponse_dict['total']
        total_page = math.ceil(int(total) / 10)
        for row in reponse_dict['rows']:
            total_rows.append(row)

    return total_rows

def get_selected_task_info(selected_params, api_key=None):
    """
    获取选择的案例数据
    :param selected_params: 选择参数
    :param api_key: API密钥（用于线程中调用）
    :return: 案例数据列表
    """
    #print(selected_params)
    # 如果没有传入api_key，尝试从Flask上下文获取
    if api_key is None:
        try:
            from flask import current_app
            api_key = current_app.config['config']['API_KEY']
        except RuntimeError:
            api_key = request_config['API_KEY']
    
    total_page = 1
    page_num = 1
    total_rows = []
    while page_num <= total_page:
        response = requests.post(
            request_config['BASE_URL'] + "/patient/patient/api/listSelected?apiKey=" + api_key + "&pageSize=10&pageNum=" + str(page_num),
            json=selected_params)
        page_num += 1
        reponse_dict = json.loads(response.text)
        total = reponse_dict['total']
        total_page = math.ceil(int(total) / 10)
        for row in reponse_dict['rows']:
            total_rows.append(row)
    #print(total_rows)
    return total_rows


def commit_task_info(task_info, base_url=None, api_key=None):
    # 如果没有传入参数，尝试从Flask上下文获取
    if base_url is None or api_key is None:
        try:
            from flask import current_app
            base_url = base_url or current_app.config['config']['BASE_URL']
            api_key = api_key or current_app.config['config']['API_KEY']
        except RuntimeError:
            base_url = base_url or request_config['BASE_URL']
            api_key = api_key or request_config['API_KEY']
    
    response = requests.put(base_url + "/tasks/api?apiKey=" + api_key, json=task_info)
    return json.loads(response.text)['code'] == 200


def batch_add_case(data, api_key=None):
    # 如果没有传入api_key，尝试从Flask上下文获取
    if api_key is None:
        try:
            from flask import current_app
            api_key = current_app.config['config']['API_KEY']
        except RuntimeError:
            api_key = request_config['API_KEY']
    
    response = requests.post(request_config['BASE_URL'] + "/patient/patient/batch?apiKey=" + api_key, json=data)
    return json.loads(response.text)['code'] == 200


def batch_add_section(data, api_key=None):
    # 如果没有传入api_key，尝试从Flask上下文获取
    if api_key is None:
        try:
            from flask import current_app
            api_key = current_app.config['config']['API_KEY']
        except RuntimeError:
            api_key = request_config['API_KEY']
    
    response = requests.post(request_config['BASE_URL'] + "/annotation/section/addBatch?apiKey=" + api_key, json=data)
    return json.loads(response.text)['code'] == 200


def batch_re_indexes_section(data, api_key=None):
    # 如果没有传入api_key，尝试从Flask上下文获取
    if api_key is None:
        try:
            from flask import current_app
            api_key = current_app.config['config']['API_KEY']
        except RuntimeError:
            api_key = request_config['API_KEY']
    
    response = requests.post(request_config['BASE_URL'] + "/annotation/section/reIndexesBatch?apiKey=" + api_key, json=data)
    if json.loads(response.text)['code'] != 200:
        print(response.text)
    return json.loads(response.text)['code'] == 200


def auth(header):
    return requests.get(request_config['BASE_URL'] + "/Utils/auth", headers=header)


def get_task_info(id, api_key=None):
    # 如果没有传入api_key，尝试从Flask上下文获取
    if api_key is None:
        try:
            from flask import current_app
            api_key = current_app.config['config']['API_KEY']
        except RuntimeError:
            api_key = request_config['API_KEY']
    
    response = requests.get(request_config['BASE_URL'] + "/tasks/api/id?apiKey=" + api_key+"&id=" + str(id))
    data = json.loads(response.text)
    return data['data']


def re_index_add_case_batch(case_list):
    response = requests.post(request_config['BASE_URL'] + "/patient/patient/reIndexAddBatch?apiKey=" + request_config['API_KEY'], json=case_list)
    return json.loads(response.text)['code'] == 200