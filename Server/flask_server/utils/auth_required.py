import json
from functools import wraps
from flask import request

from flask_server.utils.request_utils import auth


def auth_required(func):
    @wraps(func)
    def decorated(*args, **kwargs):
        # 获取请求头中的鉴权信息
        auth_token = request.headers.get('Authorization')

        # 根据你的鉴权规则进行验证
        # response = validate_auth_token(auth_token)
        # if response['code'] == 200:
        #     # 鉴权通过，执行目标函数
        #     return func(*args, **kwargs)
        # else:
        #     # 鉴权失败，返回 401 Unauthorized
        #     return response, 401
        return func(*args, **kwargs)


    return decorated


def validate_auth_token(token):
    # 在这里实现你的鉴权逻辑，例如校验 token 的有效性
    header = {'Authorization': token}
    response = auth(header)
    return json.loads(response.text)
