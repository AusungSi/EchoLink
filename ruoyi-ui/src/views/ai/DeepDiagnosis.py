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

import os
from collections import OrderedDict
from io import BytesIO
from optparse import OptionParser
from threading import Lock
import uuid
from flask import Flask, abort, make_response, url_for, request, send_file, send_from_directory, jsonify
from flask_cors import CORS, cross_origin
from werkzeug.routing import BaseConverter

import deepzoom_fork


def allowed_file(filename):
  return '.' in filename and \
    filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']


if os.name == 'nt':
  _dll_path = os.getenv('OPENSLIDE_PATH')
  if _dll_path is not None:
    if hasattr(os, 'add_dll_directory'):
      # Python >= 3.8
      with os.add_dll_directory(_dll_path):
        import openslide
    else:
      # Python < 3.8
      _orig_path = os.environ.get('PATH', '')
      os.environ['PATH'] = _orig_path + ';' + _dll_path
      import openslide

      os.environ['PATH'] = _orig_path
else:
  import openslide
import openslide

from openslide import OpenSlide, OpenSlideCache, OpenSlideError, OpenSlideVersionError
from openslide.deepzoom import DeepZoomGenerator

SLIDE_DIR = '.'
SLIDE_CACHE_SIZE = 20
SLIDE_TILE_CACHE_MB = 128
DEEPZOOM_FORMAT = 'jpeg'
DEEPZOOM_TILE_SIZE = 512
DEEPZOOM_OVERLAP = 1
DEEPZOOM_LIMIT_BOUNDS = True
DEEPZOOM_TILE_QUALITY = 75

app = Flask(__name__)
app.config.from_object(__name__)
app.config.from_envvar('DEEPZOOM_MULTISERVER_SETTINGS', silent=True)
UPLOAD_FOLDER = r"D:\code\Win11\project\annotation-xxr\image"
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['ALLOWED_EXTENSIONS'] = {'png', 'jpg', 'jpeg', 'gif', 'svs'}


class RegexConver(BaseConverter):
  def __init__(self, url_map, *items):
    super(RegexConver, self).__init__(url_map)
    self.regex = items[0]


app.url_map.converters['regex'] = RegexConver

if not os.path.exists(UPLOAD_FOLDER):
  os.makedirs(UPLOAD_FOLDER)


class _SlideCache:  # 其中包含了构建缓存等操作，用于存储图像文件的缓存。
  def __init__(self, cache_size, tile_cache_mb, dz_opts):
    self.cache_size = cache_size
    self.dz_opts = dz_opts
    self._lock = Lock()
    self._cache = OrderedDict()
    # Share a single tile cache among all slide handles, if supported
    try:
      self._tile_cache = OpenSlideCache(tile_cache_mb * 1024 * 1024)
    except OpenSlideVersionError:
      self._tile_cache = None

  def get(self, path):
    with self._lock:
      if path in self._cache:
        # Move to end of LRU
        slide = self._cache.pop(path)
        self._cache[path] = slide
        return slide

    osr = OpenSlide(path)
    if self._tile_cache is not None:
      osr.set_cache(self._tile_cache)
    slide = DeepZoomGenerator(osr, **self.dz_opts)
    try:
      mpp_x = osr.properties[openslide.PROPERTY_NAME_MPP_X]
      mpp_y = osr.properties[openslide.PROPERTY_NAME_MPP_Y]
      slide.mpp = (float(mpp_x) + float(mpp_y)) / 2
    except (KeyError, ValueError):
      slide.mpp = 0

    with self._lock:
      if path not in self._cache:
        if len(self._cache) == self.cache_size:
          self._cache.popitem(last=False)
        self._cache[path] = slide
    return slide


class _Directory:  # 该类用于构建目录树结构，方便用户浏览已上传的图像文件
  def __init__(self, basedir, relpath=''):
    self.name = os.path.basename(relpath)
    self.children = []
    for name in sorted(os.listdir(os.path.join(basedir, relpath))):
      cur_relpath = os.path.join(relpath, name)
      cur_path = os.path.join(basedir, cur_relpath)
      if os.path.isdir(cur_path):
        cur_dir = _Directory(basedir, cur_relpath)
        if cur_dir.children:
          self.children.append(cur_dir)
      elif OpenSlide.detect_format(cur_path):
        self.children.append(_SlideFile(cur_relpath))


class _SlideFile:  # 该类表示一个图像文件，并包含了文件名以及文件相对路径等属性。
  def __init__(self, relpath):
    self.name = os.path.basename(relpath)
    self.url_path = relpath


@app.before_first_request
def _setup():
  app.basedir = os.path.abspath(app.config['SLIDE_DIR'])
  config_map = {
    'DEEPZOOM_TILE_SIZE': 'tile_size',
    'DEEPZOOM_OVERLAP': 'overlap',
    'DEEPZOOM_LIMIT_BOUNDS': 'limit_bounds',
  }
  opts = {v: app.config[k] for k, v in config_map.items()}
  app.cache = _SlideCache(
    app.config['SLIDE_CACHE_SIZE'], app.config['SLIDE_TILE_CACHE_MB'], opts
  )


def _get_slide(path):  # 用于获取指定路径下的图像文件对象
  path = os.path.abspath(os.path.join(app.basedir, path))
  if not path.startswith(app.basedir + os.path.sep):
    # Directory traversal
    abort(404)
  if not os.path.exists(path):
    abort(404)
  try:
    slide = app.cache.get(path)
    slide.filename = os.path.basename(path)
    return slide
  except OpenSlideError:
    abort(404)


@app.route('/upload', methods=['POST'])
def upload_file():
  # 检查是否有文件被上传
  file = request.files['file']
  if file.filename == '':
    return jsonify({"code": 400, 'message': 'No file selected'})
  file_type = file.filename.split('.')[-1]
  if file_type not in ['jpg', 'png', 'jpeg','bmp']:
    return jsonify({"code": 400, 'message': '图片格式不支持'})
  filename = str(uuid.uuid4()) + "." + file_type
  filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
  file.save(filepath)
  return jsonify(
    {"code": 200, "data": request.host_url + "images/" + filename, 'message': 'File uploaded successfully'})


# 注册自定义转换器
@app.route('/images/<path:path>', methods=['GET'])
@cross_origin(supports_credentials=True)
def get_image(path):
  return send_from_directory(UPLOAD_FOLDER,path)

@app.route('/images/<path:path>.<fix>.dzi', methods=['GET'])
@app.route('/images/<path:path>.<fix>.dzi', methods=['GET'])
@app.route('/images/<path:path>.<fix>.dzi', methods=['GET'])
@cross_origin(supports_credentials=True)
def png(path,fix):  # 用于返回指定路径下图像文件的DZI格式化数据
  print(path,fix)
  path = os.path.abspath(os.path.join(UPLOAD_FOLDER, path +"."+fix ))
  creator = deepzoom_fork.ImageCreator(
    tile_size=128,
    tile_overlap=2,
    tile_format="png",
    image_quality=0.8,
    resize_filter="bicubic",
  )
  # Create Deep Zoom image pyramid from source
  creator.create(path, path + ".dzi")
  resp = make_response(open(path + '.dzi').read())
  resp.mimetype = 'application/xml'
  return resp


@app.route('/svs/<path:path>')
def slide(path):  # 用于展示指定路径下的图像文件，同时将图像文件的DZI格式化数据传递给客户端。
  # path = "TCGA-A1-A0SP-01Z-00-DX1.20D689C6-EFA5-4694-BE76-24475A89ACC0.svs"
  print(path)
  slide = _get_slide(path)
  # slide = "DeepZoomGenerator(OpenSlide('C:\\Users\\xxr\\Desktop\\summer\\DeepDiagnosis-xxr1\\TCGA-A1-A0SP-01Z-00-DX1.20D689C6-EFA5-4694-BE76-24475A89ACC0.svs'), tile_size=512, overlap=1, limit_bounds=True)"
  slide_url = url_for('dzi', path=path)
  # slide_url = "/TCGA-A1-A0SP-01Z-00-DX1.20D689C6-EFA5-4694-BE76-24475A89ACC0.svs.dzi"
  # print('--------------------------------')
  # print(slide)
  # print(slide_url)
  return slide_url


@app.route('/svs/<path:path>.jpeg', methods=['GET'])
def jpeg(path):  # 用于返回指定路径下图像文件的DZI格式化数据
  path = os.path.abspath(os.path.join(app.basedir, path))
  slide = OpenSlide(path)
  image = slide.get_thumbnail((120, 80))
  buf = BytesIO()
  image.save(buf, format='JPEG')
  buf.seek(0)
  return send_file(buf, mimetype='image/jpeg')


@app.route('/svs/<path:path>.dzi')
def dzi(path):  # 用于返回指定路径下图像文件的DZI格式化数据
  slide = _get_slide(path)
  format = app.config['DEEPZOOM_FORMAT']
  resp = make_response(slide.get_dzi(format))
  resp.mimetype = 'application/xml'
  file_path = "./file.xml"
  with open(file_path, 'w') as file:
    file.write(resp)

  return send_file(file_path, as_attachment=True)


@app.route('/svs/<path:path>_files/<int:level>/<int:col>_<int:row>.<format>')
def tile(path, level, col, row, format):  # 用于返回某个图像文件的指定瓦片数据
  slide = _get_slide(path)
  format = format.lower()
  if format != 'jpeg' and format != 'png':
    # Not supported by Deep Zoom
    abort(404)
  try:
    tile = slide.get_tile(level, (col, row))
  except ValueError:
    # Invalid level or coordinates
    abort(404)
  buf = BytesIO()
  tile.save(buf, format, quality=app.config['DEEPZOOM_TILE_QUALITY'])

  # 此处可以加入保存瓦片函数，或者接入模型进行分割,修改这里的tile即可改变展示的内容，
  # 先分割后展示，保存，改变保存后的图片无效，需要图片更改后刷新页面，重传图片

  resp = make_response(buf.getvalue())
  resp.mimetype = 'image/%s' % format
  return resp





if __name__ == '__main__':  # 创建一个OptionParser对象来解析命令行选项，并运行Flask应用。
  # OptionParser对象被初始化，并定义了一些命令行选项。例如，
  # -B选项用于关闭限制DeepZoom切片的边界，
  # -c选项用于指定配置文件，
  # -d选项用于启用调试模式，
  # -e选项用于设置瓦片重叠量，
  # -f选项用于指定切片图片格式，
  # -l选项用于设置Flask应用程式实例监听的地址，
  # -p选项用于监听的端口，
  # -Q选项用于指定JPEG的压缩质量，
  # -s选项用于指定缩略图的大小。
  parser = OptionParser(usage='Usage: %prog [options] [slide-directory]')
  parser.add_option(
    '-B',
    '--ignore-bounds',
    dest='DEEPZOOM_LIMIT_BOUNDS',
    default=True,
    action='store_false',
    help='display entire scan area',
  )
  parser.add_option(
    '-c', '--config', metavar='FILE', dest='config', help='config file'
  )
  parser.add_option(
    '-d',
    '--debug',
    dest='DEBUG',
    action='store_true',
    help='run in debugging mode (insecure)',
  )
  parser.add_option(
    '-e',
    '--overlap',
    metavar='PIXELS',
    dest='DEEPZOOM_OVERLAP',
    type='int',
    help='overlap of adjacent tiles [1]',
  )
  parser.add_option(
    '-f',
    '--format',
    metavar='{jpeg|png}',
    dest='DEEPZOOM_FORMAT',
    help='image format for tiles [jpeg]',
  )
  parser.add_option(
    '-l',
    '--listen',
    metavar='ADDRESS',
    dest='host',
    default='127.0.0.1',
    help='address to listen on [127.0.0.1]',
  )
  parser.add_option(
    '-p',
    '--port',
    metavar='PORT',
    dest='port',
    type='int',
    default=5000,
    help='port to listen on [5000]',
  )
  parser.add_option(
    '-Q',
    '--quality',
    metavar='QUALITY',
    dest='DEEPZOOM_TILE_QUALITY',
    type='int',
    help='JPEG compression quality [75]',
  )
  parser.add_option(
    '-s',
    '--size',
    metavar='PIXELS',
    dest='DEEPZOOM_TILE_SIZE',
    type='int',
    help='tile size [224]',
  )

  (opts, args) = parser.parse_args()  # 选项 参数值
  # Load config file if specified
  if opts.config is not None:
    app.config.from_pyfile(opts.config)
  # Overwrite only those settings specified on the command line
  for k in dir(opts):
    if not k.startswith('_') and getattr(opts, k) is None:
      delattr(opts, k)
  app.config.from_object(opts)
  # Set slide directory
  try:
    app.config['SLIDE_DIR'] = args[0]
  except IndexError:
    pass
  app.run(host=opts.host, port=opts.port, threaded=True)
