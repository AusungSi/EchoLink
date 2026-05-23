"""
All rights reserved.
Author: Yang SONG (songyangmri@gmail.com)
"""

import os.path
import threading
import traceback
from itertools import chain

import SimpleITK as sitk
import cv2
import pandas as pd
import six
import numpy as np
from radiomics import imageoperations
from radiomics.featureextractor import RadiomicsFeatureExtractor

from flask_server.feature_extraction.US_Toolbox_Python.US_Feature_ToolBox import extract_one
from flask_server.utils.thread_manage import add_log, save_result, add_state, set_state


def get_file_path_from_url(url):
    """
    从URL转换为本地文件系统路径

    输入: /data/image/1B486CEF578B8001/0/0/US/image_0.png
    输出: E:/data/medical-image-platform/data/image/1B486CEF578B8001/0/0/US/image_0.png
    """
    if not url:
        return None

    # 如果URL以/data/image/开头，拼接基础路径
    if url.startswith('/data/image/'):
        base_path = 'E:/data/medical-image-platform'
        # 移除开头的斜杠
        relative_path = url.lstrip('/')
        # 拼接完整路径
        full_path = os.path.join(base_path, relative_path)
        # 规范化路径（处理反斜杠）
        full_path = os.path.normpath(full_path)
        return full_path

    # 如果已经是完整路径，直接返回
    if os.path.isabs(url):
        return os.path.normpath(url)

    # 其他情况，返回原值
    return url


def check_slicer_mask(image_path):
    """
    检查是否存在Slicer生成的mask文件

    Args:
        image_path: 原始图像路径

    Returns:
        mask_path: 如果存在Slicer生成的mask则返回路径，否则返回None
    """
    image_dir = os.path.dirname(image_path)

    # 优先检查同目录下的mask.png（数据集标准格式）
    standard_mask_path = os.path.join(image_dir, "mask.png")
    if os.path.exists(standard_mask_path):
        # 检查文件修改时间，确保不是空文件
        if os.path.getsize(standard_mask_path) > 0:
            return standard_mask_path

    # 备用方案：检查{image_name}_mask.png格式
    base_name = os.path.splitext(os.path.basename(image_path))[0]
    alternative_mask_name = f"{base_name}_mask.png"
    alternative_mask_path = os.path.join(image_dir, alternative_mask_name)

    if os.path.exists(alternative_mask_path):
        if os.path.getsize(alternative_mask_path) > 0:
            return alternative_mask_path

    return None


class FileCheckerThread(threading.Thread):

    def __init__(self, image_match_manager, roi_match_manager, root_folder):
        super().__init__()
        self.image_match_manager = image_match_manager
        self.roi_match_manager = roi_match_manager
        self.root = root_folder

    def MatchOneManager(self, manager, case_number, message):
        self.finish_signal.emit(False)
        self.text_signal.emit(message)
        self.progress_signal.emit(0)

        current_name = None
        count = 0
        for state, case_name, series_name in manager.MatchVerbose(self.root):
            if current_name is None:
                current_name = case_name
                message += '\n{}: '.format(case_name)
                count += 1
            elif current_name != case_name:
                current_name = case_name
                message += '\n{}: '.format(case_name)
                count += 1
            if not state:
                message += '{} {}'.format(series_name, manager.error_info.loc[case_name, series_name])
            self.progress_signal.emit(int(100 * count / case_number))
            self.text_signal.emit(message)

        self.text_signal.emit(message + '\nAll Done.')
        self.progress_signal.emit(100)
        self.finish_signal.emit(True)

        return message

    def run(self):
        case_number = self.image_match_manager.EstimateCaseNumber(self.root)
        message = 'Checking the Image Path: \n'
        message = self.MatchOneManager(self.image_match_manager, case_number, message)
        message += '\n\nChecking the Roi Path: \n'
        self.MatchOneManager(self.roi_match_manager, case_number, message)
        self.quit()


class InputDataHandle:
    def __init__(self, select_params, temp_root_path, label_list, task_data, mode_list=None, rate=1.0):
        if mode_list is None:
            mode_list = ['US']
        self.select_params = select_params
        self.temp_root_path = temp_root_path
        self.label_list_id = []
        self.label_list_name_map = {}
        for label in label_list:
            if 'id' not in label:
                continue
            if 'name' not in label:
                continue
            self.label_list_id.append(str(label['id']))
            self.label_list_name_map[str(label['id'])] = label['name']
        self.task_data = task_data
        self.state_rate = 0.1 * rate
        self.mode_list = mode_list

    def run(self):
        # 获取案例信息
        add_log(self.task_data, "开始生成输入文件")
        #{"pageSize":3,"pageNum":0,"data":[{"selected":true,"anaPatient":{"pageNum":1,"pageSize":3,"dataTagList":[]}}]}
        case_data = get_selected_case_info(self.select_params)
        #print(case_data)
        #带目标的全部
        input_datas = []
        progress_log_time = 5
        image_id = 0
        for case in case_data:
            images = []
            for section in case['sections']:
                image_url = section['url']
                case_name = case['pathologyNumber']
                data_set = case['dataSet']
                mode_name = 'UnKnownMode'
                if 'mode' in section:
                    mode_name = section['mode']
                if mode_name not in self.mode_list:
                    continue
                image_path = get_file_path_from_url(image_url)
                image_name = os.path.basename(image_path)
                if "IMG" not in image_name.upper():
                    continue
                image = cv2.imread(image_path)
                if image is None:
                    continue
                height, width, _ = image.shape

                # 检查是否存在mask.png标注文件
                slicer_mask_path = check_slicer_mask(image_path)

                if slicer_mask_path:
                    # 发现mask.png文件，使用标注数据
                    add_log(self.task_data, f"[OK] 发现标注: {os.path.basename(image_path)} -> mask.png")

                    # 读取mask
                    slicer_mask = cv2.imread(slicer_mask_path, cv2.IMREAD_GRAYSCALE)
                    if slicer_mask is None:
                        add_log(self.task_data, f"[错误] 无法读取mask: {slicer_mask_path}")
                        continue

                    # 为所有label创建相同的mask
                    for label_id in self.label_list_id:
                        path = os.path.join(self.temp_root_path, str(label_id), str(case_name), mode_name)
                        if not os.path.exists(path):
                            os.makedirs(path)

                        image_name_without_ext = os.path.splitext(image_name)[0]
                        image_index = image_name_without_ext.upper().replace("IMG", "")
                        mask_name = "mask" + image_index + ".bmp"
                        mask_path = os.path.join(path, mask_name)
                        image_name_full = os.path.basename(image_path)
                        dest_image_path = os.path.join(path, image_name_full)

                        # 保存mask和图像到临时目录
                        cv2.imwrite(mask_path, slicer_mask)
                        cv2.imwrite(dest_image_path, image)

                        images.append(
                            (dest_image_path, mask_path, mode_name, label_id, self.label_list_name_map[label_id], image_id))
                        image_id += 1
                else:
                    # 没有mask.png文件，跳过该图像
                    add_log(self.task_data, f"[跳过] 无标注数据: {os.path.basename(image_path)}")
                    continue
                input_data = {'case_name': case_name, 'images': images, 'data_set': data_set}
            input_datas.append(input_data)
            if len(input_data) % progress_log_time == 0:
                add_state(self.task_data, progress_log_time / len(case_data) * 100 * self.state_rate)
        add_log(self.task_data, "文件生成完成")
        #print(input_data)
        return input_datas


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


class FeatureExtractTask(threading.Thread):

    def __init__(self, data_info, store_path, config, task_data, mode,
                 rate, resample_roi: bool = False, only_matrix: bool = False):
        super().__init__()
        self.data_info = data_info
        # self.case_number = roi_paths.size
        self.store_path = store_path
        self.config = config
        self.extractor = RadiomicsFeatureExtractor()
        if 'imageType' in config:
            self.extractor.enableImageTypes(**config['imageType'])
        self.extractor.enableAllFeatures()
        self.task_data = task_data
        self.mode = mode

        self.only_matrix = only_matrix
        self.extractor.settings['correctMask'] = resample_roi
        self.state_rate = 0.9 * rate

    def run(self):
        if self.task_data is not None:
            add_log(self.task_data, "开始进行" + self.mode + "特征提取")
        # self.finish_signal.emit(False)

        message = 'Extract Featuresing: \n'
        # self.text_signal.emit(message)
        # self.progress_signal.emit(0)

        all_features = []
        count = 0
        progress_log_time = 5
        feature_name = []
        image_num = 0
        log_num = 10
        for data in self.data_info:
            data_set = data['data_set']
            count += 1
            for image in data["images"]:
                one_case_feature = {}
                image_num += 1
                try:
                    orig_image = sitk.ReadImage(image[0], sitk.sitkUInt8)
                    roi_image = sitk.ReadImage(image[1], sitk.sitkUInt8)
                    assert (orig_image.GetSize() == roi_image.GetSize())
                    file_name = os.path.basename(image[0])
                    result = self.extractor.execute(orig_image, roi_image, label=255)
                    values = []
                    for key, value in result.items():
                        if 'diagnostics' in key:
                            continue
                        if key not in feature_name:
                            feature_name.append(key)
                        values.append(value)
                    one_case_feature = np.hstack(
                        [image[5], data['case_name'], image[3], image[4], str(file_name), str(data_set), values])
                    all_features.append(one_case_feature)
                except Exception as e:
                    message += '异常{}.\n'.format(e.__str__())
                    message += '异常{}.\n'.format(traceback.format_exc())
                    print(message)
                if image_num % log_num == 0 and self.task_data is not None:
                    add_log(self.task_data, "正在处理，已处理{}张图片".format(image_num))

            if count % progress_log_time == 0 and self.task_data is not None:
                set_state(self.task_data, count / len(self.data_info) * 100 * self.state_rate)
        feature_name = np.hstack(["image_id", "ID", "class", "class_name", "file_name", "data_set", feature_name])
        all_features = pd.DataFrame(all_features, columns=feature_name)
        if self.task_data is not None:
            set_state(self.task_data, 100)
            add_log(self.task_data, "特征提取完成")
            add_log(self.task_data, "正在保存结果")
            save_result(self.task_data, {'mode': self.mode, 'data': all_features.to_csv(), 'path': self.store_path})

        all_features.to_csv(str(self.store_path))


class FeatureExtractUSTask(threading.Thread):

    def __init__(self, data_info, store_path, config, task_data, rate=1.0, mode='US'):
        super().__init__()
        self.data_info = data_info
        self.store_path = store_path
        self.task_data = task_data
        self.enabled_image_types = []
        if 'imageType' in config:
            self.enabled_image_types = config['imageType']
        self.state_rate = 0.9 * rate
        self.config = config
        self.mode = mode

    def run(self):
        if self.task_data is not None:
            add_log(self.task_data, "开始进行" + self.mode + "特征提取")

        message = '特征提取中: \n'
        count = 0
        progress_log_time = 1
        all_feature = []
        feature_name = None
        image_num = 0
        log_num = 10
        for data in self.data_info:
            data_set = data['data_set']
            count += 1
            for image in data["images"]:
                image_num+=1
                try:
                    file_name = os.path.basename(image[0])
                    if len(self.enabled_image_types) > 0:
                        all_type_feature = []
                        all_type_feature_name = []

                        orig_image = sitk.ReadImage(image[0], sitk.sitkUInt8)
                        roi_image = sitk.ReadImage(image[1], sitk.sitkUInt8)
                        assert (orig_image.GetSize() == roi_image.GetSize())
                        image_generators = []
                        for imageType, customKwargs in six.iteritems(self.enabled_image_types):
                            image_generators = chain(image_generators,
                                                     getattr(imageoperations,
                                                             'get%sImage' % imageType)(orig_image,
                                                                                       roi_image,
                                                                                       **self.enabled_image_types))
                        for input_image, image_type_name, _ in image_generators:
                            input_image = sitk.Cast(input_image, sitk.sitkFloat32)
                            input_image = sitk.GetArrayFromImage(input_image)
                            cv_image = cv2.cvtColor(input_image, cv2.COLOR_BGR2RGB).astype(np.uint8)
                            x, one_type_feature_name = extract_one(cv_image, image[1])
                            all_type_feature = np.hstack([all_type_feature, x])
                            one_type_feature_name = [image_type_name + "_" + word for word in one_type_feature_name]
                            all_type_feature_name = np.hstack([all_type_feature_name, one_type_feature_name])
                        one_case_feature = np.hstack(
                            [image[5],data['case_name'], image[3], image[4], str(file_name), str(data_set), all_type_feature])
                        feature_name = all_type_feature_name
                        extend_feature = [one_case_feature]
                        all_feature.extend(extend_feature)

                    else:
                        x, feature_name = extract_one(image[0], image[1])
                        prefix = 'Original_'
                        feature_name = [prefix + word for word in feature_name]
                        one_case_feature = np.hstack(
                            [image[5], data['case_name'], image[3], image[4], str(file_name), str(data_set), x])
                        extend_feature = [one_case_feature]
                        all_feature.extend(extend_feature)
                except Exception as e:
                    message += '{}.\n'.format(e.__str__())
                    message += '{}.\n'.format(traceback.format_exc())
                    print(message)
                if image_num % log_num == 0 and self.task_data is not None:
                    add_log(self.task_data, "正在处理，已处理{}张图片".format(image_num))
            if count % progress_log_time == 0 and self.task_data is not None:
                set_state(self.task_data, count / len(self.data_info) * 100 * self.state_rate)

        feature_name = np.hstack(["image_id", "ID", "class", "class_name", "file_name", "data_set", feature_name])
        all_features = pd.DataFrame(all_feature, columns=feature_name)

        if self.task_data is not None:
            add_log(self.task_data, "特征提取完成")
            add_log(self.task_data, "正在保存结果")
            save_result(self.task_data, {'mode': self.mode, 'data': all_features.to_csv(), 'path': self.store_path})

        all_features.to_csv(str(self.store_path), index=False)


def feature_task(config_params, output_path, task_type=0, task_data=None):
    add_log(task_data, "任务开始运行")
    label_list = config_params['classList']
    mode_list = config_params['modeList']
    config = {'imageType': config_params['inputType']}
    temp_mode_list = []
    for mode_config in mode_list:
        if 'mode' in mode_config:
            temp_mode_list.append(mode_config)
    mode_list = temp_mode_list
    print(mode_list)
    #print(label_list)
    for mode_config in mode_list:
        input_data_handle = InputDataHandle(config_params['selectedParams'], output_path, label_list, task_data,
                                            [mode_config['mode']], 1.0 / len(mode_list))
        input_data = input_data_handle.run()
        if input_data is not None:
            time_path = time.strftime("%Y_%m_%d", time.localtime())
            feature_extract = None
            task_type = mode_config['method']
            if task_type == 1:
                feature_extract = FeatureExtractUSTask(input_data,
                                                       os.path.join(output_path,
                                                                    mode_config[
                                                                        'mode'] + ".csv"), config, task_data,
                                                       1 / len(mode_list), mode_config['mode'])
            else:
                feature_extract = FeatureExtractTask(input_data,
                                                     os.path.join(output_path,
                                                                  mode_config[
                                                                      'mode'] + ".csv"),
                                                     config, task_data, mode_config['mode'], 1 / len(mode_list), False,
                                                     True)

            feature_extract.run()
    # shutil.rmtree(output_path)

    set_state(task_data, 100)
    add_log(task_data, "任务正常结束", 'sys')


if __name__ == '__main__':
    ex = RadiomicsFeatureExtractor()
    img = cv2.imread(
        r'D:\code\Win11\project\annotation-xxr\python-server\data\1735942264580124674\US\img1.bmp')
    cv2.imwrite(r'.\img1.bmp', img)
    img = cv2.imread(r'D:\code\Win11\project\annotation-xxr\python-server\data\1735942264580124674\US\mask1.bmp')
    cv2.imwrite(r'.\mask1.bmp', img)
    data = [{'case_name': '35', 'images': [(
        r'.\img1.bmp',
        r'.\mask1.bmp')]}]

    thread = FeatureExtractTask(
        data, 'result1.csv', ex, 1, None, True, True)
    thread.run()

# continue
