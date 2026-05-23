import datetime
from flask import Blueprint, request

extraction_bp = Blueprint('feature-extraction', __name__, url_prefix='/feature/extraction')


@extraction_bp.route('submit', methods=["post"])
def radiomics_feature():
    task = request.get_json()
    print(task['config'])
    #{'id': '55', 'name': 't', 'state': 1, 'userId': None,
    #'logs': {'data': [{'time': '2024-03-30 21:59:44', 'data': '任务已提交', 'type': 'sys'}]}, 'result': [], 'type': 0,
    #'config': '{"selectedParams":{"pageSize":3,"pageNum":0,"data":[{"selected":true,"anaPatient":{"pageNum":1,"pageSize":3,"dataTagList":[]}}]},"label":{"name":""},"normalize":false,"resample":{"select":false,"x":0,"y":0,"z":0},"classList":[{"id":"1738184912292470785","name":"HCC肝脏超声病变"},{"id":"1739213876565782530","name":"ICC肝脏超声病变"}],"inputType":{},"featureList":[],"modeList":[{"mode":"US","method":0},{},{}]}',
    #'taskType': 'feature-extract', 'createTime': '2024-03-22 09:07:28', 'updateTime': '2024-03-22 09:07:28'}
    current_time = datetime.datetime.now()
    directory_name = current_time.strftime("%Y-%m-%d")
    result = create_new_task('RadiomicsFeatureTask', task['id'],
                             feature_task,
                             json.loads(task['config']),
                             os.path.join(TEMP_FOLDER, directory_name, str(uuid.uuid4())), task['type'])

    return response_success(result)


var_task = {'createBy': None, 'createTime': '2023-11-24 15:57:47', 'updateBy': None,
            'updateTime': '2023-11-24 15:57:47',
            'remark': None, 'id': 1, 'name': 'test', 'state': None, 'userId': None, 'logs': None, 'result': None,
            'type': None,
            'config': '{"selectedParams":{"pageSize":3,"pageNum":0,"data":[]},"label":{"name":"asas","id":0},'
                      '"normalize":true,"resample":{"select":false,"x":0,"y":0,"z":0}}'}
var_config = {"selectedParams": {"pageSize": 3, "pageNum": 0, "data": []}, "label": {"name": "asas", "id": 0},
              "normalize": True, "resample": {"select": False, "x": 0, "y": 0, "z": 0}}
