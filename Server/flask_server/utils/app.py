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
import mimetypes
import os
import sys
import re

from werkzeug.routing import BaseConverter

# 修复模块导入路径
current_dir = os.path.dirname(os.path.abspath(__file__))
server_root = os.path.dirname(os.path.dirname(current_dir))
sys.path.insert(0, server_root)

from flask_server.utils.request_utils import init_request_config

import time
import uuid
from flask import Flask, request, send_file, send_from_directory, jsonify, g
from flask_cors import cross_origin

from flask_server.feature_analysis.api import feature_analysis_bp
from flask_server.utils import deepzoom_fork
from flask_server.feature_extraction.feature_api import extraction_bp
from flask_server.dataset_manage.dataset_api import dataset_bp
from flask_server.task_manage.task_api import task_manage_bp
#from task_manage.task_api import task_manage_bp
from flask_server.utils.cv_utils_safe import image_size_off
from flask_server.server_control.api import server_bp
from flask_server.slicer_comm.slicer_file_comm import slicer_comm_bp
from flask_server.slicer_comm.compat_routes import slicer_request_compat_bp, annotation_compat_bp, file_comm_compat_bp
from flask_server.slicer_comm.annotation_save_api import annotation_save_bp, annotation_api_bp
from flask_server.utils.observability import elapsed_ms, log_event, new_request_id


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


@app.before_request
def _observability_request_start():
    g.request_started_at = time.perf_counter()
    g.request_id = new_request_id()


@app.after_request
def _observability_request_end(response):
    request_id = str(getattr(g, 'request_id', '-'))
    response.headers['X-Request-ID'] = request_id
    log_event('request.completed', method=request.method, route=request.path,
              status=response.status_code,
              duration_ms=elapsed_ms(getattr(g, 'request_started_at', time.perf_counter())))
    return response


_ENV_PATTERN = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(?::([^}]*))?\}")


def _expand_config_env(value):
    if isinstance(value, dict):
        return {key: _expand_config_env(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_expand_config_env(item) for item in value]
    if isinstance(value, str):
        return _ENV_PATTERN.sub(lambda match: os.environ.get(match.group(1), match.group(2) or ''), value)
    return value
from flask_server.workflow.api import workflow_bp

app.register_blueprint(workflow_bp)
app.register_blueprint(extraction_bp)
app.register_blueprint(dataset_bp)
app.register_blueprint(task_manage_bp)
app.register_blueprint(feature_analysis_bp)
app.register_blueprint(server_bp)
app.register_blueprint(slicer_comm_bp)
app.register_blueprint(slicer_request_compat_bp)
app.register_blueprint(annotation_compat_bp)
app.register_blueprint(file_comm_compat_bp)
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
    upload_root = os.path.abspath(app.config['UPLOAD_FOLDER'])
    rel = os.path.normpath(str(path).replace("\\", "/").lstrip("/"))
    if rel.startswith("..") or os.path.isabs(rel):
        return jsonify({"code": 404, "msg": "not found"}), 404
    full_path = os.path.abspath(os.path.join(upload_root, rel))
    try:
        if os.path.commonpath([upload_root, full_path]) != upload_root:
            return jsonify({"code": 404, "msg": "not found"}), 404
    except ValueError:
        return jsonify({"code": 404, "msg": "not found"}), 404
    if not os.path.isfile(full_path):
        return jsonify({"code": 404, "msg": "not found"}), 404

    size = 2160
    min_dir = os.path.join(upload_root, 'min', str(size))
    min_path = os.path.join(min_dir, rel)
    if not os.path.exists(os.path.join(min_dir, os.path.dirname(rel))):
        os.makedirs(os.path.join(min_dir, os.path.dirname(rel)))
    mime, _ = mimetypes.guess_type(full_path)
    if not mime and full_path.lower().endswith('.png'):
        mime = 'image/png'
    max_sz = app.config.get('IMAGE_MAX_SIZE')
    if (
        max_sz is not None
        and os.path.isfile(full_path)
        and os.path.getsize(full_path) > max_sz
    ):
        try:
            image_size_off(full_path, min_path, int(size))
            return send_file(min_path, mimetype=mime)
        except Exception:
            # R 等生成的大 PNG 偶发无法被 PIL 解码缩略，直接原图下发以免前端整页图表 加载失败
            pass
    return send_file(full_path, mimetype=mime)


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


if __name__ == '__main__':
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
    config_file = opts.config_file
    # Load config file if specified
    # if opts.config is not None:
    #     app.config.from_pyfile(opts.config)
    # Overwrite only those settings specified on the command line
    for k in dir(opts):
        if not k.startswith('_') and getattr(opts, k) is None:
            delattr(opts, k)
    app.config.from_object(opts)
    # Set slide directory
    if config_file is None:
        local_config = os.path.join(server_root, 'Resources', 'Config', 'config.local.yml')
        default_config = os.path.join(server_root, 'Resources', 'Config', 'config.yml')
        if os.path.exists(local_config):
            config_file = local_config
        elif os.path.exists(default_config):
            config_file = default_config

    if config_file is not None:
        import yaml
        with open(config_file, 'r', encoding='utf-8-sig') as f:
            opts.config_data = _expand_config_env(yaml.load(f.read(), Loader=yaml.FullLoader))
    for key in ('RADIOMICS_PYTHON', 'RSCRIPT', 'DESKTOP_UPLOAD_TOKEN'):
        if os.environ.get(key):
            opts.config_data[key] = os.environ[key]
    app.config['config'] = opts.config_data
    app.config['API_KEY'] = app.config['config']['API_KEY']
    app.config['UPLOAD_FOLDER'] = app.config['config']['UPLOAD_FOLDER']
    app.config['IMAGE_MAX_SIZE'] = app.config['config']['IMAGE_MAX_SIZE']
    init_request_config(opts.config_data)
    run_host = opts.host
    run_port = opts.port
    if config_file is not None and '--port' not in sys.argv and '-p' not in sys.argv:
        run_host = app.config['config'].get('server', {}).get('host', run_host)
        run_port = app.config['config'].get('server', {}).get('port', run_port)
    app.run(host=run_host, port=run_port)
