# -*- coding:utf-8 -*-
# Create with PyCharm.
# @Project Name: ImageManagePlatform
# @Author      : Shukang Zhang  
# @Owner       : fusheng
# @Data        : 2024/5/24
# @Time        : 下午7:57
# @Description :
import os
import sys

from flask import Blueprint, current_app

from flask_server.utils.response_utils import response_success

server_bp = Blueprint('server-control', __name__, url_prefix='/server/control')


@server_bp.route('info', methods=['get', 'post'])
def get_server_info():
    return response_success(True)


@server_bp.route('ready', methods=['get'])
def get_server_ready():
    """Dependency-aware readiness probe without exposing secrets or paths."""
    config = current_app.config.get('config', {}) or {}
    rscript = str(config.get('RSCRIPT') or '')
    radiomics = str(config.get('RADIOMICS_PYTHON') or '')
    return response_success({
        'python': True,
        'r': bool(rscript and os.path.isfile(rscript)),
        'radiomics': bool(radiomics and os.path.isfile(radiomics)),
    })


@server_bp.route('stop', methods=['get', 'post'])
def stop_server():
    print("Flask server will be stopped!")
    sys.exit(0)


if __name__ == '__main__':
    slicerio.server.stop_server()
