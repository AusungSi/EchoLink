"""HTTP client for the Java business authority."""
from __future__ import annotations

from typing import Any
import requests
import time
from flask import current_app, request

from ..catalog import decimal_id
from ..errors import WorkflowError
from flask_server.utils.observability import elapsed_ms, log_event


class JavaClient:
    def __init__(self, config: dict[str, Any], authorization: str = ''):
        self.base_url = str(config['BASE_URL']).rstrip('/')
        self.authorization = authorization

    def call(self, method: str, route: str, **kwargs):
        if not self.authorization.startswith('Bearer '):
            raise WorkflowError('请先登录', 401)
        headers = dict(kwargs.pop('headers', {}) or {})
        headers['Authorization'] = self.authorization
        started = time.perf_counter()
        try:
            response = requests.request(method, self.base_url + route, headers=headers, timeout=(3, 10), **kwargs)
            if response.status_code in (401, 403):
                raise WorkflowError('没有权限', response.status_code)
            result = response.json()
            log_event('java.sync', method=method, route=route, status=response.status_code,
                      duration_ms=elapsed_ms(started))
        except (requests.RequestException, ValueError) as exc:
            log_event('java.sync.failed', method=method, route=route,
                      duration_ms=elapsed_ms(started), error=str(exc)[:240])
            raise WorkflowError('无法连接业务服务', 502) from exc
        if not isinstance(result, dict):
            raise WorkflowError('业务服务响应无效', 502)
        if result.get('code') in (401, 403):
            raise WorkflowError('没有权限', result['code'])
        if result.get('code') != 200:
            raise WorkflowError(str(result.get('msg') or '业务服务操作失败'), 409)
        return result

    def dataset(self, dataset_id):
        normalized = decimal_id(dataset_id)
        data = self.call('GET', '/anaDataSet/list', params={'id': normalized}).get('data') or []
        for item in data:
            if str(item.get('id')) == normalized:
                return item
        raise WorkflowError('数据集不存在或无权访问', 404)

    def ensure_case(self, dataset_id, case_index):
        return self.call('POST', '/patient/patient/workflowCase', json={
            'dataSet': decimal_id(dataset_id), 'caseIndex': case_index,
        }).get('data')


def client() -> JavaClient:
    return JavaClient(current_app.config['config'], request.headers.get('Authorization', ''))
