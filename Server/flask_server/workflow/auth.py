"""Authorization for new dataset-scoped work. Java remains the source of truth."""
import requests
from flask import current_app, request

from .catalog import decimal_id


class WorkflowError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def java_call(method, route, *, bearer=True, **kwargs):
    config = current_app.config['config']
    auth = request.headers.get('Authorization', '') if bearer else None
    if bearer and not auth.startswith('Bearer '):
        raise WorkflowError('请先登录', 401)
    if bearer:
        kwargs['headers'] = {'Authorization': auth}
    try:
        response = requests.request(method, config['BASE_URL'].rstrip('/') + route, timeout=(3, 10), **kwargs)
        if response.status_code in (401, 403):
            raise WorkflowError('没有权限', response.status_code)
        result = response.json()
    except (requests.RequestException, ValueError) as exc:
        raise WorkflowError('无法连接业务服务', 502) from exc
    if not isinstance(result, dict):
        raise WorkflowError('业务服务响应无效', 502)
    if result.get('code') in (401, 403):
        raise WorkflowError('没有权限', result['code'])
    if result.get('code') != 200:
        raise WorkflowError(str(result.get('msg') or '业务服务操作失败'), 409)
    return result


def require_dataset(dataset_id):
    dataset_id = decimal_id(dataset_id)
    data = java_call('GET', '/anaDataSet/list', params={'id': dataset_id}).get('data') or []
    for dataset in data:
        if str(dataset.get('id')) == dataset_id:
            return dataset
    raise WorkflowError('数据集不存在或无权访问', 404)
