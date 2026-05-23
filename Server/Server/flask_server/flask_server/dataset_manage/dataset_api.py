import hashlib
import json
import os.path
import sys

from flask import Blueprint, request, current_app
from flask_server.dataset_manage.dataset_file_utils import allow_file_types, re_indexes_dataset, get_dataset_path_info, \
    get_dataset_file_info, get_dataset_path_data_size_info
from flask_server.utils.response_utils import response_error, response_success
from flask_server.utils.thread_manage import create_new_task, get_progress, is_running

dataset_bp = Blueprint('dataset-manage', __name__, url_prefix='/dataset/manage')
def calculate_file_hash(file):
    hash_value = hashlib.sha256()
    for chunk in iter(lambda: file.read(4096), b''):
        hash_value.update(chunk)
    return hash_value.hexdigest()

def is_subdirectory(parent_dir, child_dir):
    parent_dir = os.path.realpath(parent_dir)
    child_dir = os.path.realpath(child_dir)

    common = os.path.commonpath([parent_dir, child_dir])

    return common == parent_dir
@dataset_bp.route('/uploadBatch', methods=['POST'])
# @auth_required
def upload_file():
    files = request.files.getlist("file")
    dataset_id = str(hex(int(request.values.get('datasetId')))).upper()
    if dataset_id.startswith("0X"):
        dataset_id = dataset_id[2:]
    if dataset_id is None or dataset_id.isspace():
        return response_error("数据集不存在")

    dst_dir = os.path.join(current_app.config['UPLOAD_FOLDER'], dataset_id)
    for file in files:
        filename = os.path.normpath(file.filename)
        file_basename, fix = os.path.splitext(filename)
        if fix not in allow_file_types:
            continue
        dirname = os.path.dirname(file_basename)
        case_dst_dir = os.path.join(dst_dir, dirname)
        os.makedirs(case_dst_dir,exist_ok=True)
        if not is_subdirectory(os.path.join(current_app.config['UPLOAD_FOLDER'], dataset_id), case_dst_dir):
            continue
        exits_file = os.listdir(case_dst_dir)
        basename = None
        repeat_upload = False
        for i in range(sys.maxsize):
            basename = f"image_{i}{fix}"

            if basename in exits_file:
                local_file_hash = calculate_file_hash(open(os.path.join(case_dst_dir, basename), 'rb'))
                file.seek(0)
                form_data_file_hash = calculate_file_hash(file)
                if local_file_hash == form_data_file_hash:
                    repeat_upload = True
                    break
                continue
            else:
                break
        if basename is None or repeat_upload:
            continue
        dst_path = os.path.join(case_dst_dir,basename)
        os.makedirs(os.path.dirname(dst_path), exist_ok=True)
        file.save(dst_path)
    return response_success(True)


# @dataset_bp.route('reIndexes', methods=['get', 'post'])
# def re_indexes():
#     task_id = uuid.uuid4()
#     return response_success(str(task_id))
#     dataset_id = str(hex(int(request.values.get('datasetId'))))
#     class_id =  str(hex(int(request.values.get('classId'))))
#     create_new_task("ReIndexes", task_id, re_indexes_dataset, dataset_id, class_id, 128)
#
#
# @dataset_bp.route('reIndexes/state', methods=['get', 'post'])
# def re_indexes_state():
#     task_id = request.values.get('taskId')
#     return response_success(get_progress("ReIndexes", task_id))
@dataset_bp.route('reIndexes', methods=['get', 'post'])
def re_indexes():
    dataset_id = request.values.get('datasetId')
    task_id = dataset_id
    if is_running("ReIndexes", task_id):
        return response_success(str(task_id))

    create_new_task("ReIndexes", task_id, re_indexes_dataset, dataset_id, current_app.config['config']['UPLOAD_FOLDER'])
    return response_success(str(task_id))


@dataset_bp.route('reIndexes/state', methods=['get', 'post'])
def re_indexes_state():
    task_id = request.values.get('taskId')
    return response_success(get_progress("ReIndexes", task_id))

@dataset_bp.route('indexes', methods=['get', 'post'])
def get_indexes():
    dataset_id = request.values.get('datasetId')
    path_name = str(hex(int(dataset_id))).upper()
    if path_name.startswith("0X"):
        path_name = path_name[2:]
    dataset_path = str(os.path.join(current_app.config['config']['UPLOAD_FOLDER'], path_name))
    file_indexes = {}
    try:
        with open(os.path.join(dataset_path,"index.json"),'r',encoding='utf-8') as f:
            file_indexes = json.loads(f.read())
    except Exception as e:
        return response_success(file_indexes)

    return response_success(file_indexes)
@dataset_bp.route('pathInfo', methods=['get', 'post'])
def get_path_info_api():
    query_info = request.args.get("path")
    query_info = os.path.normpath(query_info)
    return response_success(get_dataset_path_info(query_info))

@dataset_bp.route('datasetFileInfo', methods=['get', 'post'])
def get_dataset_info_api():
    query_info = request.args.get("path")
    query_info = os.path.normpath(query_info)
    return response_success(get_dataset_file_info(query_info))


@dataset_bp.route('getPathFileNum', methods=['get', 'post'])
def get_path_info_num_api():
    query_info = request.args.get("path")
    query_info = os.path.normpath(query_info)
    return response_success(get_dataset_path_data_size_info(query_info))