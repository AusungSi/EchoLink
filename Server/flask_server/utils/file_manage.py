import copy
import json
import os
import re
import shutil
import time
import uuid
from urllib.parse import urlparse

import numpy as np
import pandas

from flask import current_app as app
from flask_server.dataset_manage.dataset_file_utils import polygon_base_data
from flask_server.utils.cv_utils_safe import get_polygon_coordinates
from flask_server.utils.request_utils import batch_add_case


def batch_save_file(root_path, out_path, file_type_list, image_patten_list, host_url):
    case_dict = {}
    image_patten_reg_list = []
    for image_info in image_patten_list:
        image_patten = image_info['image']['patten']
        image_patten = image_patten.replace('{caseName}', '(.*?)')
        image_patten = os.path.normpath(image_patten)
        image_patten = image_patten.replace('\\', '\\\\')
        mask_patten = image_info['mask']['patten']
        mask_patten = mask_patten.replace('{caseName}', '(.*?)')
        mask_patten = os.path.normpath(mask_patten)
        mask_patten = mask_patten.replace('\\', '\\\\')
        image_patten_reg_list.append((re.compile(image_patten), re.compile(mask_patten)))
    for root, dirs, files in os.walk(root_path):
        for file in files:
            filepath = os.path.relpath(os.path.join(root, file), root_path)
            if file.lower().endswith(tuple(file_type_list)):
                for index in range(len(image_patten_reg_list)):
                    image_regex, mask_regex = image_patten_reg_list[index]
                    image_match = image_regex.search(filepath)
                    mask_match = mask_regex.search(filepath)
                    case_name = None
                    if image_match:
                        case_name = image_match.group(1)
                        out_name = image_patten_list[index]['image']['outName']
                        if case_name in case_dict:
                            if str(index) not in case_dict[case_name]:
                                case_dict[case_name][str(index)] = [None, None]
                            case_dict[case_name][str(index)][0] = os.path.join(root, file)
                        else:
                            case_dict[case_name] = {str(index): [os.path.join(root, file), None]}
                        break
                    elif mask_match:
                        case_name = mask_match.group(1)
                        thresh = image_patten_list[index]['mask']['thresh']
                        if case_name in case_dict:
                            if str(index) not in case_dict[case_name]:
                                case_dict[case_name][str(index)] = [None, None]
                            mask_path = os.path.join(root, file)
                            polygon = get_polygon_coordinates(mask_path, thresh)
                            case_dict[case_name][str(index)][1] = polygon
                        else:
                            mask_path = os.path.join(root, file)
                            polygon = get_polygon_coordinates(mask_path, thresh)
                            case_dict[case_name] = {str(index): [None, polygon]}
                        break
    if not os.path.exists(out_path):
        os.mkdir(out_path)
    format_data = {}
    for case_name, case_image in case_dict.items():
        format_data[case_name] = []
        case_path = os.path.join(out_path, case_name)
        if not os.path.exists(case_path):
            os.mkdir(case_path)
        for patten_index, match_image in case_image.items():
            out_name = image_patten_list[int(patten_index)]['image']['outName']
            src_path = match_image[0]
            if src_path is not None:
                image_out_path = os.path.join(case_path, out_name)
                url_path = os.path.relpath(image_out_path, app.config['config']['UPLOAD_FOLDER'])
                shutil.copy(src_path, image_out_path)
                match_image[0] = image_out_path
                polygon_data = copy.copy(polygon_base_data)
                if len(match_image) >= 2:
                    polygon_data['points'] = match_image[1]

                section = {
                    'url': host_url + ("images/" +  app.config['config']['HOST']).replace("\\", "/") + '.dzi',
                    "anaAnnotations": [{
                        "annotationType": 2,
                        "color": "red",
                        "questionType": '0',
                        "jsonData": json.dumps(polygon_data, ensure_ascii=False)
                    }]
                }
                format_data[case_name].append(section)
    return format_data


def test_file_format(xlsx_path):
    test_data = pandas.read_excel(xlsx_path, index_col=0)
    print(test_data)


def load_info_from_csv(csv_path, data_map, ext_data):
    csv_data = None
    if csv_path.lower().endswith(".csv"):
        csv_data = pandas.read_csv(csv_path)
    else:
        csv_data = pandas.read_excel(csv_path, index_col=0)
    csv_data = csv_data.replace(np.nan, None)
    all_case_info = []
    for index, data in csv_data.iterrows():
        case_info = {}
        if 'name' in data_map:
            case_info['patientName'] = data[data_map['name']]
        if 'caseName' in data_map:
            case_info['pathologyNumber'] = data[data_map['caseName']]
        if 'age' in data_map:
            case_info['age'] = int(''.join(filter(str.isdigit, data[data_map['age']])))
        if 'imageType' in ext_data:
            case_info['imageType'] = ext_data['imageType']
        if 'admissionNumber' in data_map:
            case_info['admissionNumber'] = data[data_map['admissionNumber']]
        if 'department' in ext_data:
            case_info['department'] = ext_data['department']
        if 'checkItem' in ext_data:
            case_info['checkItem'] = ext_data['checkItem']
        if 'ward' in ext_data:
            case_info['ward'] = ext_data['ward']
        if 'dataTagList' in ext_data:
            case_info['dataTagList'] = ext_data['dataTagList']
        if 'userId' in ext_data:
            case_info['userId'] = ext_data['userId']
        all_case_info.append(case_info)
    return all_case_info


def get_file_path_from_url(url):
    if isinstance(url, str):
        parsed_url = urlparse(url)
        path = parsed_url.path
        path = path.replace(app.config['config']['FILE_REQUEST_BASE_URL'], "", 1).replace("/", "\\")
        if path.startswith("\\"):
            path = path[1:]
        path = path.rstrip(".dzi")
        return os.path.join(app.config['config']['UPLOAD_FOLDER'], path)
    elif isinstance(url, list):
        file_list = []
        for one_url in url:
            file_list.append(get_file_path_from_url(one_url))
        return file_list


def get_url_from_file_path(path):
    path = os.path.relpath(str(path), str(app.config['config']['UPLOAD_FOLDER']))
    return app.config['config']['HOST'] + ("/images/" + path).replace("\\", "/")


if __name__ == '__main__':
    info = load_info_from_csv(r"E:\data\thyroid\鼓楼医院甲状腺超声1000例\临床信息.xlsx",
                              {'name': "患者姓名",
                               'caseName': "序列",
                               'age': "年龄",
                               'admissionNumber': '住院号'},
                              {'imageType': 1, 'department': '内分泌科', 'checkItem': '甲状腺超声', 'ward': '普通病房',
                               'dataTagList': [13], 'userId': 1}
                              )
    time_path = time.strftime("%Y_%m_%d", time.localtime())
    time_path = os.path.join(UPLOAD_FOLDER, time_path)
    if not os.path.exists(time_path):
        os.mkdir(time_path)
    file_path = os.path.join(time_path, str(uuid.uuid4()))
    if not os.path.exists(file_path):
        os.mkdir(file_path)
    sections = batch_save_file(r'E:\data\thyroid\鼓楼医院甲状腺超声1000例', file_path, ['.bmp', '.jpg'],
                               [
                                   {
                                       "image": {"patten": r"{caseName}\\img1.bmp", "outName": 'outImg1.bmp'},
                                       "mask": {"patten": r"{caseName}/[M|m]ask1.jpg", "thresh": 128}
                                   },
                                   {"image": {"patten": r"{caseName}\\img2.bmp", "outName": "outImg2.bmp"},
                                    "mask": {"patten": r"{caseName}/[M|m]ask2.jpg", "thresh": 128}
                                    }
                               ], 'http://127.0.0.1:5000/')
    for case_info in info:
        case_name = case_info['pathologyNumber']
        case_info['userId'] = 0
        if str(case_name) in sections:
            case_info['sections'] = sections[str(case_name)]
    print(info)
    batch_add_case(info)
    # path = get_file_path_from_url("http://127.0.0.1:5000/images/ed65eae4-a364-4957-a0fb-a94b081fbb0a.bmp.dzi")
    # print(path)
