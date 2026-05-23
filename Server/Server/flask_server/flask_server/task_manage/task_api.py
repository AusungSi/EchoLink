import os

from flask_server.utils.response_utils import response_success
from flask import Blueprint, request, send_file, jsonify
from flask_server.task_manage.task_utils import *
import datetime
import json
from flask_server.utils.thread_manage import create_new_task

task_manage_bp = Blueprint('task_manage', __name__, url_prefix='/tasks')

@task_manage_bp.route('export', methods=["post"])
def export_task():
    task = request.get_json()
    current_time = datetime.datetime.now()
    directory_name = current_time.strftime("%Y-%m-%d")
    
    # 获取Flask应用配置
    try:
        from flask import current_app
        app_config = current_app.config['config']
    except (RuntimeError, KeyError):
        app_config = None
    
    result = create_new_task('ExportTask', task['id'],
                             export_photos,task,
                             json.loads(task['config']),
                             EXPORT_FOLDER, os.path.join(task['id'],task['name']))
    return response_success(result)


@task_manage_bp.route('download',methods=["get"])
def download_task():
    try:
        name = request.values.get('name')
        id = request.values.get('id')
        
        if not name or not id:
            return jsonify({"error": "Missing name or id parameter"}), 400
        
        # 获取EXPORT_FOLDER配置
        export_folder = EXPORT_FOLDER
        if export_folder is None:
            try:
                from flask import current_app
                export_folder = current_app.config['config']['EXPORT_FOLDER']
            except (RuntimeError, KeyError):
                return jsonify({"error": "EXPORT_FOLDER not configured"}), 500
        
        # 构建文件路径
        file_path = os.path.join(export_folder, id, name + '.zip')
        
        # 检查文件是否存在
        if not os.path.exists(file_path):
            return jsonify({"error": f"File not found: {file_path}"}), 404
        
        # 检查是否是文件而不是目录
        if not os.path.isfile(file_path):
            return jsonify({"error": f"Path is not a file: {file_path}"}), 400
            
        return send_file(file_path, as_attachment=True, download_name=name + '.zip')
        
    except Exception as e:
        print(f"Download error: {str(e)}")
        return jsonify({"error": f"Download failed: {str(e)}"}), 500
    '''
    file_name=task['name']
    file_path=os.path.join(EXPORT_FOLDER,file_name+'.zip')
    def send_file():
        store_path=file_path
        with open(store_path,'rb') as target_file:
            while 1:
                data = target_file.read(20 * 1024 * 1024)  # 每次读取20M
                if not data:
                    break
                yield data

    response = Response(send_file(), content_type='application/octet-stream')
    response.headers["Content-disposition"] = 'attachment; filename=%s' % file_name  # 如果不加上这行代码，导致下图的问题
    return response

   '''



