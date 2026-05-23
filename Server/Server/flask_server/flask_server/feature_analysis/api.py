import json
import os
import re

from flask import Blueprint, request

from flask_server.feature_analysis.utils_process_impl import feature_analysis_task_with_init_input,analysis_result_path


from flask_server.utils.response_utils import response_success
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
    config = json.loads(task['config'])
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
