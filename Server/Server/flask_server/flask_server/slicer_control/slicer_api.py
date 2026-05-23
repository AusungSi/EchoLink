# -*- coding:utf-8 -*-
# Create with PyCharm.
# @Project Name: ImageManagePlatform
# @Author      : Shukang Zhang  
# @Owner       : fusheng
# @Data        : 2024/5/23
# @Time        : 下午9:22
# @Description :
from flask import Blueprint
slicer_bp = Blueprint('slicer-control', __name__, url_prefix='/slicer/control')
@slicer_bp.route('load', methods=['get', 'post'])
def get_path_info_api():
    pass

if __name__ == '__main__':
    slicerio.server.stop_server()