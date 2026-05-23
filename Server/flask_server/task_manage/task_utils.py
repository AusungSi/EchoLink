import csv

from flask_server.utils.cv_utils_safe import cv_write, _require_cv2
import os.path


from flask_server.utils.thread_manage import add_log, set_state
from flask_server.utils.request_utils import get_selected_task_info
from flask_server.utils.file_manage import get_file_path_from_url
from flask_server.utils.config import EXPORT_FOLDER
import json
import numpy as np

annotation_type_info = ['rect', 'ellipse', 'polygon']

from flask import current_app as app

# 导出常量供其他模块使用
__all__ = ['export_csv', 'export_photos', 'zip_folder', 'EXPORT_FOLDER']




def export_csv(config_params,output_path,name, api_key=None):
    #print(config_params['modeList'])
    #print(config_params["selectedParams"])
    case_data = get_selected_task_info(config_params["selectedParams"], api_key)
    json_data_list=[]
    #print(case_data)
    #print(get_file_path_from_url('http://localhost:5000/images/1734071845271040002/10/CEUS/img1.png'))
    for case in case_data:
        if case['jsonData']==None:
            continue
        else:
            json_data_list.append(case['jsonData'])
    
    if not json_data_list:
        print("没有找到可导出的数据")
        return
        
    json_data_list = [json.loads(item) for item in json_data_list]
    
    # 收集所有可能的字段名
    all_fields = set()
    for data_dict in json_data_list:
        if 'formData' in data_dict:
            all_fields.update(data_dict['formData'].keys())
    
    fields = sorted(list(all_fields))  # 排序以保持一致性
    print(f"所有字段: {fields}")

    # 确保输出目录存在
    if not os.path.exists(output_path):
        os.makedirs(output_path)
        print(f"创建输出目录: {output_path}")

    #csv_file_path =('D:\export\output.csv')
    csv_file_path = os.path.join(output_path,name+'.csv')
    print(f"创建CSV文件: {csv_file_path}")
    
    with open(csv_file_path, 'w+', newline='', encoding='utf-8') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fields)
        writer.writeheader()
        for data_dict in json_data_list:
            # 创建一个包含所有字段的行，缺失的字段用空字符串填充
            row_data = {}
            form_data = data_dict.get('formData', {})
            for field in fields:
                row_data[field] = form_data.get(field, '')
            writer.writerow(row_data)
    print("CSV文件导出成功！")


def export_photos(task,config_params,output_path,name, task_data=None, app_config=None):
    cv2 = _require_cv2()
    add_log(task_data, "任务开始运行")
    
    # 获取配置信息，优先使用传入的app_config
    if app_config is None:
        try:
            from flask import current_app
            app_config = current_app.config['config']
        except RuntimeError:
            # 在线程中没有Flask上下文，使用默认配置
            app_config = {
                'EXPORT_FOLDER': EXPORT_FOLDER,
                'API_KEY': '',
                'BASE_URL': ''
            }
    
    #print(config_params)
    case_data = get_selected_task_info(config_params["selectedParams"], app_config.get('API_KEY'))
    total_num = len(case_data)+5
    add_log(task_data, "开始导出图像和标注")
    for i,case in enumerate(case_data):
        images = []
        set_state(task_data, i/total_num*100)
        for section in case['sections']:
            image_url = section['url']
            case_name = case['pathologyNumber']
            data_set = case['dataSet']
            mode_name = 'UnKnownMode'
            if 'mode' in section:
                mode_name = section['mode']
            #if mode_name not in self.mode_list:
                #continue
            image_path = get_file_path_from_url(image_url)
            print(image_path)
            image_name = os.path.basename(image_path)
            if "IMG" not in image_name.upper():
                continue
            image = cv2.imread(image_path)
            if image is None:
                continue
            height, width, _ = image.shape
            #mask_map = {}
            for annotation in section['anaAnnotations']:
                pointers = []
                #if annotation['questionType'] in self.label_list_id:
                annotation_type = annotation['annotationType']
                if annotation_type is None:
                    continue
                if annotation_type < len(annotation_type_info):
                    mark_data = json.loads(annotation['jsonData'])
                    if annotation_type_info[annotation_type] == 'rect':
                        pointers.append([mark_data['left'], mark_data['top']])
                        pointers.append([mark_data['left'], mark_data['top'] + mark_data['height']])
                        pointers.append(
                            [mark_data['left'] + mark_data['width'], mark_data['top'] + mark_data['height']])
                        pointers.append([mark_data['left'] + mark_data['width'], mark_data['top']])
                    elif annotation_type_info[annotation_type] == 'polygon':
                        for xy in mark_data['points']:
                            pointers.append([xy['x'], xy['y']])
                pointers_np = np.array([pointers], dtype=np.int32)
                #if annotation['questionType'] not in mask_map:
                    #mask_map[annotation['questionType']] = 255 * np.zeros((height, width, 1), np.uint8)
                mask_map = 255 * np.zeros((height, width, 1), np.uint8)
                #cv2.fillPoly(mask_map[annotation['questionType']], pointers_np, 255)
                cv2.fillPoly(mask_map, pointers_np, 255)
            mode = os.path.basename(os.path.dirname(image_path))
            path = os.path.join(output_path,name,case['patientName'],mode)
            if not os.path.exists(path):
                os.makedirs(path)
            image_name = os.path.splitext(image_name)[0]
            image_index = image_name.upper().replace("IMG", "")
            mask_name = "mask" + image_index + ".bmp"
            mask_path = os.path.join(path, mask_name)
            print(mask_path)
            image_name = os.path.basename(image_path)
            image_path = os.path.join(path, image_name)
            cv_write(mask_path, mask_map)
            cv_write(image_path, image)
    add_log(task_data, "图像导出完成")
    add_log(task_data, "开始导出信息")
    export_csv(json.loads(task['config']), os.path.join(app_config.get('EXPORT_FOLDER', EXPORT_FOLDER), task['id'], task['name']), task['name'], app_config.get('API_KEY'))
    
    # 压缩文件夹
    zip_success = zip_folder(os.path.join(app_config.get('EXPORT_FOLDER', EXPORT_FOLDER), os.path.join(task['id'], task['name'])),
                            os.path.join(app_config.get('EXPORT_FOLDER', EXPORT_FOLDER), task['id']), task['name'])
    
    if zip_success:
        add_log(task_data, "文件压缩完成")
    else:
        add_log(task_data, "文件压缩失败", "error")
    
    set_state(task_data, 100)
    add_log(task_data, "任务正常结束")


import os
import shutil

def zip_folder(folder_path, output_path, taskname):
    try:
        print(f"开始压缩文件夹: {folder_path}")
        print(f"输出路径: {output_path}")
        print(f"任务名称: {taskname}")
        
        # 检查源文件夹是否存在
        if not os.path.exists(folder_path):
            print(f"错误：源文件夹不存在: {folder_path}")
            return False
        
        # 确保输出目录存在
        if not os.path.exists(output_path):
            os.makedirs(output_path)
            print(f"创建输出目录: {output_path}")
        
        # 生成zip文件路径
        zip_file_path = os.path.join(output_path, taskname)
        print(f"将创建zip文件: {zip_file_path}.zip")
        
        # 创建zip文件
        shutil.make_archive(zip_file_path, 'zip', folder_path)
        
        # 验证zip文件是否创建成功
        final_zip_path = zip_file_path + '.zip'
        if os.path.exists(final_zip_path):
            print(f"成功创建zip文件: {final_zip_path}")
            return True
        else:
            print(f"错误：zip文件创建失败: {final_zip_path}")
            return False
            
    except Exception as e:
        print(f"压缩文件时出错: {str(e)}")
        return False











