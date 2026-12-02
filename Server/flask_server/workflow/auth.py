"""Authorization for new dataset-scoped work. Java remains the source of truth."""
from .clients.java_client import client
from .errors import WorkflowError


def java_call(method, route, *, bearer=True, **kwargs):
    if not bearer:
        raise WorkflowError('工作流业务调用必须携带用户身份', 401)
    return client().call(method, route, **kwargs)


def require_dataset(dataset_id):
    from .catalog import decimal_id
    normalized = decimal_id(dataset_id)
    data = java_call('GET', '/anaDataSet/list', params={'id': normalized}).get('data') or []
    for item in data:
        if str(item.get('id')) == normalized:
            return item
    raise WorkflowError('数据集不存在或无权访问', 404)
