#!/usr/bin/env python
#
# deepzoom_multiserver - Example web application for viewing multiple slides
#
# Copyright (c) 2010-2015 Carnegie Mellon University
# Copyright (c) 2021-2022 Benjamin Gilbert
#
# This library is free software; you can redistribute it and/or modify it
# under the terms of version 2.1 of the GNU Lesser General Public License
# as published by the Free Software Foundation.
#
# This library is distributed in the hope that it will be useful, but
# WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY
# or FITNESS FOR A PARTICULAR PURPOSE.  See the GNU Lesser General Public
# License for more details.
#
# You should have received a copy of the GNU Lesser General Public License
# along with this library; if not, write to the Free Software Foundation,
# Inc., 51 Franklin Street, Fifth Floor, Boston, MA 02110-1301 USA.
#



import argparse
import ast
import os
import sys

# 优先使用仓库根目录下的 flask_server（含 slicer_comm/annotation_save_api），避免仅用嵌套副本导致路由缺失
_utils_dir = os.path.dirname(os.path.abspath(__file__))
_server_repo_root = os.path.abspath(os.path.join(_utils_dir, '..', '..', '..'))
if os.path.isdir(os.path.join(_server_repo_root, 'flask_server')):
    sys.path.insert(0, _server_repo_root)

sys.path.insert(0, '')
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
sys.path.append(os.path.dirname(__file__))



from werkzeug.routing import BaseConverter

from flask_server.utils.request_utils import init_request_config



import time
import uuid
from flask import Flask, request, send_file, send_from_directory, jsonify
from flask_cors import cross_origin

from flask_server.feature_analysis.api import feature_analysis_bp
from flask_server.utils import deepzoom_fork
from flask_server.feature_extraction.feature_api import extraction_bp
from flask_server.dataset_manage.dataset_api import dataset_bp
from flask_server.task_manage.task_api import task_manage_bp
#from task_manage.task_api import task_manage_bp
from flask_server.utils.cv_utils import image_size_off
from flask_server.server_control.api import server_bp
from flask_server.slicer_comm.slicer_file_comm import slicer_comm_bp
from flask_server.slicer_comm.annotation_save_api import annotation_save_bp, annotation_api_bp


def allowed_file(filename):
    return '.' in filename and \
        filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']


SLIDE_DIR = '..'
SLIDE_CACHE_SIZE = 20
SLIDE_TILE_CACHE_MB = 128
DEEPZOOM_FORMAT = 'jpeg'
DEEPZOOM_TILE_SIZE = 512
DEEPZOOM_OVERLAP = 1
DEEPZOOM_LIMIT_BOUNDS = True
DEEPZOOM_TILE_QUALITY = 75

app = Flask(__name__)
# CORS(app)
app.config.from_object(__name__)
app.config.from_envvar('DEEPZOOM_MULTISERVER_SETTINGS', silent=True)
app.config['ALLOWED_EXTENSIONS'] = {'png', 'jpg', 'jpeg', 'gif', 'svs'}
app.config['MAX_CONTENT_LENGTH'] = 32 * 1024 * 1024  # 设置允许的最大响应内容长度为16MB
app.register_blueprint(extraction_bp)
app.register_blueprint(dataset_bp)
app.register_blueprint(task_manage_bp)
app.register_blueprint(feature_analysis_bp)
app.register_blueprint(server_bp)
app.register_blueprint(slicer_comm_bp)
app.register_blueprint(annotation_save_bp)
app.register_blueprint(annotation_api_bp)


class RegexConver(BaseConverter):
    def __init__(self, url_map, *items):
        super(RegexConver, self).__init__(url_map)
        self.regex = items[0]


@app.route('/upload', methods=['POST'])
def upload_file():
    # 检查是否有文件被上传
    file = request.files['file']
    if file.filename == '':
        return jsonify({"code": 400, 'message': 'No file selected'})
    file_type = file.filename.split('.')[-1]
    if file_type not in ['jpg', 'png', 'jpeg', 'bmp']:
        return jsonify({"code": 400, 'message': '图片格式不支持'})
    filename = file.filename
    time_path = time.strftime("%Y_%m_%d", time.localtime())
    id_path = str(uuid.uuid4())
    cur_path = os.path.join(os.path.join(time_path, id_path), filename)
    file_path = os.path.join(app.config['UPLOAD_FOLDER'], time_path)
    if not os.path.exists(file_path):
        os.mkdir(file_path)
    file_path = os.path.join(file_path, id_path)
    if not os.path.exists(file_path):
        os.mkdir(file_path)
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], cur_path)
    file.save(filepath)
    return jsonify(
        {"code": 200, "data": request.host_url + ("images/" + cur_path).replace("\\", "/"),
         'message': 'File uploaded successfully'})


@app.route('/images/<path:path>', methods=['GET'])
@cross_origin(supports_credentials=True)
def get_image(path):
    path = os.path.normpath(path)
    full_path = os.path.join(app.config['UPLOAD_FOLDER'], path)
    full_path = os.path.normpath(full_path)
    size = 2160
    min_dir = os.path.join(app.config['UPLOAD_FOLDER'], 'min', str(size))
    min_path = os.path.join(min_dir, path)
    if not os.path.exists(os.path.join(min_dir, os.path.dirname(path))):
        os.makedirs(os.path.join(min_dir, os.path.dirname(path)))
    if os.path.getsize(full_path) > app.config['IMAGE_MAX_SIZE']:
        image_size_off(full_path, min_path, int(size))
        return send_file(min_path)
    return send_file(full_path)


@app.route('/images/min/<path:path>', methods=['GET'])
@cross_origin(supports_credentials=True)
def get_image_min(path):
    size = request.values.get("size")
    if size is None:
        size = 200
    min_dir = os.path.join(app.config['UPLOAD_FOLDER'], 'min', str(size))
    if not os.path.exists(min_dir):
        os.makedirs(min_dir)
    min_path = os.path.join(min_dir, path)
    if not os.path.exists(min_path):
        try:
            os.makedirs(os.path.join(min_dir, os.path.dirname(path)))
        except Exception:
            pass
        image_size_off(os.path.join(app.config['UPLOAD_FOLDER'], path), min_path, int(size))

    return send_from_directory(os.path.join(app.config['UPLOAD_FOLDER'], 'min', str(size)), path)


creator = deepzoom_fork.ImageCreator(
    tile_size=128,
    tile_overlap=2,
    tile_format="png",
    image_quality=1,
    resize_filter="bicubic",
)



def parse_dict(s):
    try:
        return ast.literal_eval(s)  # 使用 ast.literal_eval 安全地将字符串转换为字典
    except (SyntaxError, ValueError):
        raise argparse.ArgumentTypeError("Invalid dictionary value: {}".format(s))


'''if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Process some integers.')

    # 添加选项
    parser.add_argument('-B', '--ignore-bounds', dest='DEEPZOOM_LIMIT_BOUNDS', default=True, action='store_false',
                        help='display entire scan area')
    parser.add_argument('-c', '--config', metavar='FILE', dest='config', help='config file')
    parser.add_argument('-d', '--debug', dest='DEBUG', action='store_true',
                        help='run in debugging mode (insecure)')
    parser.add_argument('-e', '--overlap', metavar='PIXELS', dest='DEEPZOOM_OVERLAP', type=int,
                        help='overlap of adjacent tiles [1]')
    parser.add_argument('-f', '--format', metavar='{jpeg|png}', dest='DEEPZOOM_FORMAT',
                        help='image format for tiles [jpeg]')
    parser.add_argument('-l', '--listen', metavar='ADDRESS', dest='host', default='127.0.0.1',
                        help='address to listen on [127.0.0.1]')
    parser.add_argument('-p', '--port', metavar='PORT', dest='port', type=int, default=5000,
                        help='port to listen on [5000]')
    parser.add_argument('-Q', '--quality', metavar='QUALITY', dest='DEEPZOOM_TILE_QUALITY', type=int,
                        help='JPEG compression quality [75]')
    parser.add_argument('-s', '--size', metavar='PIXELS', dest='DEEPZOOM_TILE_SIZE', type=int,
                        help='tile size [224]')
    parser.add_argument('--config-data', type=parse_dict,default={},
                        help='max file size')
    parser.add_argument('--config-file', type=str,default=None,
                        help='max file size')
    opts = parser.parse_args()  # 选项 参数值
    # Load config file if specified
    # if opts.config is not None:
    #     app.config.from_pyfile(opts.config)
    # Overwrite only those settings specified on the command line
    for k in dir(opts):
        if not k.startswith('_') and getattr(opts, k) is None:
            delattr(opts, k)
    app.config.from_object(opts)
    # Set slide directory
    if opts.config_file is not None:
        import yaml
        with open(opts.config_file, 'r', encoding='utf-8') as f:
            opts.config_data = yaml.load(f.read(), Loader=yaml.FullLoader)
    app.config['config'] = opts.config_data
    app.config['API_KEY'] = app.config['config']['API_KEY']
    app.config['UPLOAD_FOLDER'] = app.config['config']['UPLOAD_FOLDER']
    app.config['IMAGE_MAX_SIZE'] = app.config['config']['IMAGE_MAX_SIZE']
    init_request_config(opts.config_data)
    app.run(host=opts.host, port=opts.port)'''
if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Process some integers.')

    # 添加位置参数（无需前缀，直接接收配置文件路径）
    parser.add_argument('config_file', type=str, help='Path to the config.yml file')  # 新增这一行

    # 保留原有的其他可选参数
    parser.add_argument('-B', '--ignore-bounds', dest='DEEPZOOM_LIMIT_BOUNDS', default=True, action='store_false',
                        help='display entire scan area')
    parser.add_argument('-c', '--config', metavar='FILE', dest='config', help='config file')
    parser.add_argument('-d', '--debug', dest='DEBUG', action='store_true',
                        help='run in debugging mode (insecure)')
    parser.add_argument('-e', '--overlap', metavar='PIXELS', dest='DEEPZOOM_OVERLAP', type=int,
                        help='overlap of adjacent tiles [1]')
    parser.add_argument('-f', '--format', metavar='{jpeg|png}', dest='DEEPZOOM_FORMAT',
                        help='image format for tiles [jpeg]')
    parser.add_argument('-l', '--listen', metavar='ADDRESS', dest='host', default='127.0.0.1',
                        help='address to listen on [127.0.0.1]')
    parser.add_argument('-p', '--port', metavar='PORT', dest='port', type=int, default=5000,
                        help='port to listen on [5000]')
    parser.add_argument('-Q', '--quality', metavar='QUALITY', dest='DEEPZOOM_TILE_QUALITY', type=int,
                        help='JPEG compression quality [75]')
    parser.add_argument('-s', '--size', metavar='PIXELS', dest='DEEPZOOM_TILE_SIZE', type=int,
                        help='tile size [224]')
    parser.add_argument('--config-data', type=parse_dict, default={},
                        help='max file size')
    
    # 注意：这里移除了原有的--config-file参数，因为我们用位置参数替代了它
    
    opts = parser.parse_args()
    
    # 加载配置文件（现在直接使用位置参数获取路径）
    import yaml
    with open(opts.config_file, 'r', encoding='utf-8') as f:
        opts.config_data = yaml.load(f.read(), Loader=yaml.FullLoader)
    
    # 后续配置代码保持不变
    app.config['config'] = opts.config_data
    app.config['API_KEY'] = app.config['config']['API_KEY']
    app.config['UPLOAD_FOLDER'] = app.config['config']['UPLOAD_FOLDER']
    app.config['IMAGE_MAX_SIZE'] = app.config['config']['IMAGE_MAX_SIZE']
    init_request_config(opts.config_data)
    app.run(host=opts.host, port=opts.port)
