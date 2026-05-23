import json
import os
import re

from flask import Blueprint, request

from flask_server.feature_analysis.utils_process_impl import feature_analysis_task_with_init_input,analysis_result_path
from flask_server.feature_analysis.utils import RPY2_AVAILABLE, RPY2_IMPORT_ERROR

from flask_server.utils.response_utils import response_success, response_error
from flask_server.utils.thread_manage import create_new_task
from flask import current_app as app

feature_analysis_bp = Blueprint('feature-analysis', __name__, url_prefix='/feature/analysis')


def rename_columns(column):
    if 'lbpv' in column:
        match = re.search(r'(\d+)$', column)
        if match:
            # 获取匹配到的数字
            number = int(match.group())
            # 逐个加一
            return column[:match.start()] + str(number + 1)
        else:
            return column
    else:
        return column


@feature_analysis_bp.route('submit', methods=["post"])
def submit_feature():
    task = request.get_json()

    if not RPY2_AVAILABLE:
        return response_error(
            f"R 特征分析依赖缺失，当前功能不可用: {RPY2_IMPORT_ERROR}"
        )

    # 检查必要的字段
    if not task:
        return response_error("请求数据为空")

    if 'config' not in task or task['config'] is None:
        return response_error("缺少配置信息")

    if 'id' not in task:
        return response_error("缺少任务ID")

    # 解析配置
    try:
        if isinstance(task['config'], str):
            config = json.loads(task['config'])
        elif isinstance(task['config'], dict):
            config = task['config']
        else:
            return response_error(f"配置格式错误: {type(task['config'])}")
    except json.JSONDecodeError as e:
        return response_error(f"配置JSON解析失败: {str(e)}")

    result = create_new_task('FeatureAnalysisTask', task['id'],
                             feature_analysis_task_with_init_input,
                             config)
    return response_success(result)


@feature_analysis_bp.route('result', methods=["get"])
def get_result_list():
    path = request.values.get('path')
    print(path)
    path = os.path.join(app.config['UPLOAD_FOLDER'], os.path.normpath(path))
    return response_success(analysis_result_path(path))
