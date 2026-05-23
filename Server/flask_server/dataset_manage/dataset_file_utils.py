import copy
import json
import os
import time

from flask import current_app as app

from flask_server.utils.cv_utils_safe import get_polygon_coordinates
from flask_server.utils.request_utils import batch_re_indexes_section, re_index_add_case_batch
from flask_server.utils.thread_manage import set_state

allow_file_types = ['.jpg', '.jpeg', '.png', '.bmp']

polygon_base_data = {
    "fill": "",
    "type": "polygon",
    "angle": 0,
    "flipX": False,
    "flipY": False,
    "skewX": 0,
    "skewY": 0,
    "points": [],
    "scaleX": 1,
    "scaleY": 1,
    "shadow": None,
    "stroke": "red",
    "opacity": 1,
    "originX": "left",
    "originY": "top",
    "version": "5.3.0",
    "visible": True,
    "fillRule": "nonzero",
    "paintFirst": "fill",
    "strokeWidth": 5.44,
    "strokeLineCap": "butt",
    "strokeUniform": True,
    "strokeLineJoin": "miter",
    "backgroundColor": "",
    "strokeDashArray": None,
    "strokeDashOffset": 0,
    "strokeMiterLimit": 4,
    "globalCompositeOperation": "source-over"
}


def get_directory_size(directory):
    total_size = 0
    for path, dirs, files in os.walk(directory):
        for file in files:
            file_path = os.path.join(path, file)
            total_size += os.path.getsize(file_path)
    return total_size


def get_subdirectories_in_path(path):
    subdirectories = []
    if not os.path.isdir(path):
        return subdirectories
    for item in os.listdir(path):
        item_path = os.path.join(path, item)
        if os.path.isdir(item_path):
            if os.path.isdir(item_path):
                size = get_directory_size(item_path)
                subdirectories.append((item_path, size / (1024 * 1024)))
        elif os.path.isfile(item_path):
            subdirectories.append((item_path, os.path.getsize(item_path) / (1024 * 1024)))
    return subdirectories


def get_dataset_path_info(path):
    rel_file_dict = {}
    path = str(os.path.join(app.config['config']['UPLOAD_FOLDER'], path))
    if not is_subdirectory(os.path.join(app.config['config']['UPLOAD_FOLDER']), path):
        return rel_file_dict
    if not os.path.exists(path):
        return {}
    file_info = get_subdirectories_in_path(path)
    for file in file_info:
        rel_file_dict[str(os.path.relpath(file[0], path))] = file[1]
    return rel_file_dict


def get_dataset_file_info(path):
    rel_file_dict = {}
    upload_folder = app.config['config']['UPLOAD_FOLDER']
    full_path = str(os.path.join(upload_folder, path))
    print(f"[DEBUG] get_dataset_file_info 被调用，路径: {path}")
    print(f"[DEBUG] 完整路径: {full_path}")
    print(f"[DEBUG] 路径是否存在: {os.path.exists(full_path)}")
    
    if not is_subdirectory(os.path.join(upload_folder), full_path):
        print(f"[DEBUG] 路径不是子目录，返回空字典")
        return rel_file_dict
    if not os.path.exists(full_path):
        print(f"[DEBUG] 路径不存在，返回空字典")
        return {}
    
    print(f"[DEBUG] 开始遍历目录结构...")
    
    # 处理多级目录结构：dataset/class/case/mode/files
    try:
        class_dirs = os.listdir(full_path)
        print(f"[DEBUG] 找到 {len(class_dirs)} 个类别目录")
        file_count = 0
        
        for class_path_name in class_dirs:
            class_path = os.path.join(full_path, class_path_name)
            if not os.path.isdir(class_path):
                continue
            
            case_dirs = os.listdir(class_path)
            for case_path_name in case_dirs:
                case_path = os.path.join(class_path, case_path_name)
                if not os.path.isdir(case_path):
                    continue
                
                mode_dirs = os.listdir(case_path)
                for mode_path_name in mode_dirs:
                    mode_path = os.path.join(case_path, mode_path_name)
                    if not os.path.isdir(mode_path):
                        continue
                    
                    # 获取该模式目录下的所有文件
                    try:
                        files = os.listdir(mode_path)
                        for file_name in files:
                            file_path = os.path.join(mode_path, file_name)
                            if os.path.isfile(file_path):
                                # 使用文件名作为键，文件大小(MB)作为值
                                file_size_mb = os.path.getsize(file_path) / (1024 * 1024)
                                rel_file_dict[file_name] = file_size_mb
                                file_count += 1
                                # 调试信息：只显示前10个文件的详细信息
                                if file_count <= 10:
                                    print(f"[DEBUG] 文件: {file_name}, 大小: {file_size_mb:.6f}MB, 路径: {file_path}")
                    except Exception as e:
                        print(f"[DEBUG] 处理模态目录 {mode_path_name} 时出错: {str(e)}")
        
        print(f"[DEBUG] 最终文件字典包含 {len(rel_file_dict)} 个文件")
        if len(rel_file_dict) > 0:
            sample_files = list(rel_file_dict.keys())[:5]
            print(f"[DEBUG] 文件示例: {sample_files}")
        
    except Exception as e:
        print(f"[DEBUG] 遍历目录时出错: {str(e)}")
        import traceback
        print(f"[DEBUG] 错误详情: {traceback.format_exc()}")
    
    return rel_file_dict


def get_subdirectories_file_num_in_path(path, rel_file_dict):
    subdirectories = []
    if not os.path.isdir(path):
        return subdirectories
    for item in os.listdir(path):  # case
        item_path = os.path.join(path, item)
        if os.path.isdir(item_path):
            rel_file_dict['case'] += 1
            for mode in os.listdir(item_path):
                mode_path = os.path.join(item_path, mode)
                print(mode_path)
                rel_file_dict['image'] += len(os.listdir(mode_path))
                mask_path = os.path.join(mode_path, 'mask')
                if os.path.exists(mask_path) and os.path.isdir(mask_path):
                    rel_file_dict['mask'] += len(os.listdir(mask_path))
                    rel_file_dict['image'] -= 1  # -mask dir
        elif os.path.isfile(item_path):
            subdirectories.append((item_path, os.path.getsize(item_path) / (1024 * 1024)))
    return subdirectories


def is_subdirectory(parent_dir, child_dir):
    parent_dir = os.path.realpath(parent_dir)
    child_dir = os.path.realpath(child_dir)

    common = os.path.commonpath([parent_dir, child_dir])

    return common == parent_dir


def get_dataset_path_data_size_info(path):
    path = str(os.path.join(app.config['config']['UPLOAD_FOLDER'], path))
    rel_file_dict = {
        "case": 0,
        "image": 0,
        "mask": 0
    }
    if not is_subdirectory(os.path.join(app.config['config']['UPLOAD_FOLDER']), path):
        return rel_file_dict
    if not os.path.exists(path):
        return rel_file_dict
    for class_path in os.listdir(path):
        get_subdirectories_file_num_in_path(os.path.join(path, class_path), rel_file_dict)
    return rel_file_dict


def _re_indexes_dataset(dataset, class_id, thresh=128, task_data=None):
    dataset = str(dataset)
    with app.app_context():
        path = os.path.join(app.config['config']['UPLOAD_FOLDER'], dataset)
    section_buffer = []
    upload_len = 500
    paths = os.listdir(path)
    cur_case = 0
    for case_dir in paths:
        case_name = case_dir
        case_path = os.path.join(path, case_dir)
        for mode_dir in os.listdir(case_path):
            mode_name = mode_dir
            mode_path = os.path.join(case_path, mode_dir)
            images = {}
            for file_name in os.listdir(mode_path):
                file_basename, fix = os.path.splitext(file_name)
                if fix not in allow_file_types:
                    continue
                file_basename_upper = file_basename.upper()

                # 支持 MASK 命名（如 mask.png, mask_0.png, MASK_0.png）
                if "MASK" in file_basename_upper:
                    image_index = ""
                    image_index = file_basename_upper.replace("MASK", "").replace("_", "")
                    if image_index not in images:
                        images[image_index] = {"mask": file_name}
                    else:
                        images[image_index]["mask"] = file_name

                # 支持 IMAGE 命名（如 image_0.png, IMAGE_0.png）
                elif "IMAGE" in file_basename_upper:
                    image_index = ""
                    image_index = file_basename_upper.replace("IMAGE", "").replace("_", "")
                    if image_index not in images:
                        images[image_index] = {"img": file_name}
                    else:
                        images[image_index]["img"] = file_name

                # 支持旧的 IMG 命名（如 img_0.png, IMG_0.png）向后兼容
                elif "IMG" in file_basename_upper:
                    image_index = ""
                    image_index = file_basename_upper.replace("IMG", "").replace("_", "")
                    if image_index not in images:
                        images[image_index] = {"img": file_name}
                    else:
                        images[image_index]["img"] = file_name
            for image_index, image in images.items():
                if 'img' not in image:
                    continue
                url_path = os.path.relpath(os.path.join(mode_path, image['img']), app.config['config']['UPLOAD_FOLDER'])
                ana_annotations = []
                if 'mask' in image and class_id is not None:
                    polygon = get_polygon_coordinates(os.path.join(mode_path, image['mask']), int(thresh))
                    polygon_data = copy.copy(polygon_base_data)
                    polygon_data['points'] = polygon
                    ana_annotations.append({
                        "annotationType": 2,
                        "color": "red",
                        "questionType": str(class_id),
                        "code": 'sys-import_' + image_index,
                        "jsonData": json.dumps(polygon_data, ensure_ascii=False)
                    })
                section = {
                    'url': app.config['config']['HOST'] + ("/images/" + url_path).replace("\\", "/"),
                    "pathologyNumber": case_name,
                    "dataset": dataset,
                    "mode": mode_name,
                    "anaAnnotations": ana_annotations
                }
                section_buffer.append(section)
        if len(section_buffer) > upload_len:
            batch_re_indexes_section(section_buffer)
            section_buffer = []
        cur_case += 1
        set_state(task_data, (cur_case / len(paths)) * 100)

    if len(section_buffer) > 0:
        batch_re_indexes_section(section_buffer)
        section_buffer = []


def merge_dict_list_by_name(src_list, dict):
    for src in src_list:
        if src['name'] == dict['name']:
            src['value'] = src['value'] + dict['value']
            return
    src_list.append(dict)


def re_indexes_dataset(dataset_id, upload_folder, task_data=None, app_config=None):
    file_indexes = {
        "case": 0,  # 案例数
        "image": 0,  # 图像数
        "mask": 0,  # 掩膜数
        "fileTypes": [],  # 各文件类型的数量
        "fileModes": [],  # 各模态的文件数量
        "fileClass": [],  # 各类别的文件数量
        "fileTree": []  # 文件树
    }
    path_name = str(hex(int(dataset_id))).upper()
    case_list = []
    max_case_num = 50
    if path_name.startswith("0X"):
        path_name = path_name[2:]

    dataset_path = str(os.path.join(upload_folder, path_name))
    if not os.path.exists(dataset_path):
        return file_indexes
    if not is_subdirectory(upload_folder, dataset_path):
        return file_indexes
    total = 0
    cur_case = 0
    class_path_list = os.listdir(dataset_path)
    for class_path_name in class_path_list:
        class_path = os.path.join(dataset_path, class_path_name)
        if not os.path.isdir(class_path):
            continue
        case_path_name_list = os.listdir(class_path)
        total+=len(case_path_name_list)

    class_path_list = os.listdir(dataset_path)

    for class_path_name in class_path_list:
        class_path = os.path.join(dataset_path, class_path_name)
        if not os.path.isdir(class_path):
            continue
        case_path_name_list = os.listdir(class_path)
        one_class_path_info = {
            "name": class_path_name,
            "value": len(case_path_name_list),
        }
        cur_class_file_tree = {
            "name": class_path_name,
            "value": 0,
            "children": [],
            'type': 'class',
        }
        file_indexes["fileClass"].append(one_class_path_info)
        for case_path_name in case_path_name_list:
            case_path = os.path.join(class_path, case_path_name)
            # 跳过文件，只处理目录
            if not os.path.isdir(case_path):
                continue
                
            set_state(task_data,cur_case/total*100)
            cur_case+=1
            one_case = {
                "caseIndex": case_path_name,
                "dataSet": dataset_id
            }
            case_list.append(one_case)
            if len(case_list) >= max_case_num:
                re_index_add_case_batch(case_list)
                case_list = []
                time.sleep(0.5)
            file_indexes['case'] += 1
            cur_case_file_tree = {
                "name": case_path_name,
                "value": 0,
                'type': 'case',
                "children": [],
            }
            for mode in os.listdir(case_path):
                mode_path = os.path.join(case_path, mode)
                # 跳过文件，只处理目录
                if not os.path.isdir(mode_path):
                    continue
                mode_path_files = os.listdir(mode_path)
                cur_mode_file_tree = {
                    "name": mode,
                    "value": 0,
                    'type': 'mode',
                    "children": [

                    ]
                }
                one_mode_path_info = {
                    "name": mode,
                    "value": len(mode_path_files) - 1,
                }
                merge_dict_list_by_name(file_indexes['fileModes'], one_mode_path_info)
                for image_file_name in mode_path_files:
                    image_file_path = os.path.join(mode_path, image_file_name)
                    if os.path.isfile(image_file_path):
                        file_indexes['image'] += 1
                        filename, fix = os.path.splitext(image_file_name)
                        fix_info_dict = {
                            "name": fix,
                            "value": 1
                        }
                        merge_dict_list_by_name(file_indexes['fileTypes'], fix_info_dict)
                        cur_file_tree = {
                            "name": image_file_name,
                            "value": os.path.getsize(image_file_path),
                            'type': 'image',
                        }
                        cur_mode_file_tree["children"].append(cur_file_tree)
                        cur_mode_file_tree['value'] += cur_file_tree['value']

                # 检查mask子目录是否存在
                mode_mask_path = os.path.join(mode_path, 'mask')
                if os.path.exists(mode_mask_path) and os.path.isdir(mode_mask_path):
                    mask_file_tree = {
                        "name": "mask",
                        "value": 0,
                        'type': 'folder',
                        "children": []
                    }
                    for mask_file_name in os.listdir(mode_mask_path):
                        mask_file_path = os.path.join(mode_mask_path, mask_file_name)
                        if os.path.isfile(mask_file_path):
                            file_indexes['mask'] += 1
                            filename, fix = os.path.splitext(mask_file_name)
                            fix_info_dict = {
                                "name": fix,
                                "value": 1
                            }
                            merge_dict_list_by_name(file_indexes['fileTypes'], fix_info_dict)
                            cur_file_tree = {
                                "name": mask_file_name,
                                "value": os.path.getsize(mask_file_path),
                                'type': 'mask',
                            }
                            mask_file_tree["children"].append(cur_file_tree)
                            mask_file_tree['value'] += cur_file_tree['value']
                    cur_mode_file_tree["children"].append(mask_file_tree)
                    cur_mode_file_tree['value'] += mask_file_tree['value']
                cur_case_file_tree['children'].append(cur_mode_file_tree)
                cur_case_file_tree['value'] += cur_mode_file_tree['value']
            cur_class_file_tree['children'].append(cur_case_file_tree)
            cur_class_file_tree['value'] += cur_case_file_tree['value']
        file_indexes['fileTree'].append(cur_class_file_tree)
    with open(os.path.join(dataset_path, "index.json"), 'w', encoding='utf-8') as f:
        f.write(json.dumps(file_indexes, ensure_ascii=False))
    set_state(task_data, 100)

    return file_indexes


def upload_files_handle(dataset, files, task_data):
    batch_add_dataset(dataset, files)


def batch_add_dataset(dataset, file_list, thresh=128):
    pass


if __name__ == '__main__':
    print(re_indexes_dataset("1796142276668432386"))
