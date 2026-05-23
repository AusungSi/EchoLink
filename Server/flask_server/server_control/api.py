# -*- coding:utf-8 -*-
# Create with PyCharm.
# @Project Name: ImageManagePlatform
# @Author      : Shukang Zhang  
# @Owner       : fusheng
# @Data        : 2024/5/24
# @Time        : 下午7:57
# @Description :
import sys

from flask import Blueprint

from flask_server.utils.response_utils import response_success

server_bp = Blueprint('server-control', __name__, url_prefix='/server/control')


@server_bp.route('info', methods=['get', 'post'])
def get_server_info():
    return response_success(True)


@server_bp.route('stop', methods=['get', 'post'])
def stop_server():
    print("Flask server will be stopped!")
    sys.exit(0)


if __name__ == '__main__':
    slicerio.server.stop_server()
