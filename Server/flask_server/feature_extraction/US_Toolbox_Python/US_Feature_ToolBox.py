import os

import cv2
import re
import glob
from PIL import Image
import numpy as np
import pandas as pd
from flask_server.feature_extraction.US_Toolbox_Python.Preprocessing_and_FeatureExtraction import Preprocessing_and_FeatureExtraction
from flask_server.utils import cv_imread


def BW_Compare(US, CEUS):
    P_US = cv2.connectedComponentsWithStats(US, connectivity=8)
    P_CEUS = cv2.connectedComponentsWithStats(CEUS, connectivity=8)

    A_US = P_US[2][:, cv2.CC_STAT_AREA]  # 返回的分别是像素为0和1的连通区域面积，
    A_CEUS = P_CEUS[2][:, cv2.CC_STAT_AREA]

    bw_x = (A_US[1] - A_CEUS[1]) / A_US[1]  # 我们只需要为1的
    bw_feats = 'area_diff'

    return bw_x, bw_feats


Class = ['HCC', 'ICC']


def test():
    for class_name in Class:
        Path = f'E:\\data\\参量成像\\{class_name}\\'
        Files = os.listdir(Path)
        Dirs = [int(re.search(r'\d+', file_name).group()) for file_name in Files]
        Dirs = sorted(Dirs)[0:1]

        Feats = []

        for Dir in Dirs:
            filename1 = str(Dir)

            # match the dir by *
            path = os.path.join(Path, f'{filename1}-*')
            path = glob.glob(path)[0]

            # read image
            images = [img for img in os.listdir(path) if
                      img.startswith(('屏幕截图', 'Xnip')) or img.endswith(('图.png'))]
            image_path = images[0]

            if 'Xnip' in image_path:
                images = [img for img in os.listdir(path) if img.startswith('Image')]
                image_path = images[-1]  # Image40.jpg

            # I = cv2.imread(os.path.join(path, image_path))
            image = Image.open(os.path.join(path, image_path))
            I = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)

            H, W, _ = I.shape

            # read mask

            BW_US = cv_imread(os.path.join(path, 'Mask1.png'), cv2.IMREAD_GRAYSCALE)

            BW_CEUS = cv_imread(os.path.join(path, 'Mask2.png'), cv2.IMREAD_GRAYSCALE)

            # mask preprocess
            # retval, thresholded_image = cv2.threshold(src, thresh, maxval, type)
            # 超过thresh的像素赋值为maxval，
            if len(BW_US.shape) > 2 or len(BW_CEUS.shape) > 2:
                BW_US = cv2.threshold(cv2.cvtColor(BW_US, cv2.COLOR_BGR2GRAY), 0, 1, cv2.THRESH_BINARY)[1]
                BW_CEUS = cv2.threshold(cv2.cvtColor(BW_CEUS, cv2.COLOR_BGR2GRAY), 0, 1, cv2.THRESH_BINARY)[1]
            else:
                BW_US = cv2.threshold(BW_US, 0, 1, cv2.THRESH_BINARY)[1]
                BW_CEUS = cv2.threshold(BW_CEUS, 0, 1, cv2.THRESH_BINARY)[1]

            if BW_US.shape[:2] != (H, W) or BW_CEUS.shape[:2] != (H, W):
                raise ValueError(f'{os.path.join(path, image_path)} --------------------------------------\n')

            # extract features
            feats = []
            # try:
            bw_x, bw_feats = BW_Compare(BW_US, BW_CEUS)
            x, featname = Preprocessing_and_FeatureExtraction(I, BW_US)  # Assuming this function is defined
            feat = np.hstack([Dir, bw_x, x])
            columns_order = ['ID', 'sNRV', 'sNRL_mean', 'sNRL_sd', 'sNRL_ar', 'sNRL_rg', 'sNRL_ent', 'sNRL_zc', 'sOR',
                             'sLS', 'sAX_MX', 'sAX_MN', 'sROUND', 'FD', 'Spicul', 'oAngle', 'oDWR', 'PS_D', 'MSD',
                             'mMU', 'mMA', 'mMUA', 'bLB10px', 'bLB25%', 'bLB50%', 'bLB100%', 'bNRG', 'eEPi', 'eEPc',
                             'eACOR', 'glcm_contr_D1_mean', 'glcm_contr_D2_mean', 'glcm_contr_D4_mean',
                             'glcm_contr_D8_mean', 'glcm_corrm_D1_mean', 'glcm_corrm_D2_mean', 'glcm_corrm_D4_mean',
                             'glcm_corrm_D8_mean', 'glcm_energ_D1_mean', 'glcm_energ_D2_mean', 'glcm_energ_D4_mean',
                             'glcm_energ_D8_mean', 'glcm_homom_D1_mean', 'glcm_homom_D2_mean', 'glcm_homom_D4_mean',
                             'glcm_homom_D8_mean', 'eE5L5_kur', 'eS5L5_kur', 'eW5L5_kur', 'eR5L5_kur', 'eE5E5_kur',
                             'eS5E5_kur', 'eW5E5_kur', 'eR5E5_kur', 'eS5S5_kur', 'eW5S5_kur', 'eR5S5_kur', 'eW5W5_kur',
                             'eR5W5_kur', 'eR5R5_kur', 'hBAG', 'hAG', 'hAHg', 'hSD', 'hEgy', 'hDiff', 'lbpv1_o1',
                             'lbpv2_o1', 'lbpv3_o1', 'lbpv4_o1', 'lbpv5_o1', 'lbpv6_o1', 'lbpv7_o1', 'lbpv8_o1',
                             'lbpv9_o1', 'lbpv10_o1', 'lbpv1_o2', 'lbpv2_o2', 'lbpv3_o2', 'lbpv4_o2', 'lbpv5_o2',
                             'lbpv6_o2', 'lbpv7_o2', 'lbpv8_o2', 'lbpv9_o2', 'lbpv10_o2', 'lbpv1_o3', 'lbpv2_o3',
                             'lbpv3_o3', 'lbpv4_o3', 'lbpv5_o3', 'lbpv6_o3', 'lbpv7_o3', 'lbpv8_o3', 'lbpv9_o3',
                             'lbpv10_o3', 'lbpv1_o4', 'lbpv2_o4', 'lbpv3_o4', 'lbpv4_o4', 'lbpv5_o4', 'lbpv6_o4',
                             'lbpv7_o4', 'lbpv8_o4', 'lbpv9_o4', 'lbpv10_o4', 'lbpv1_o5', 'lbpv2_o5', 'lbpv3_o5',
                             'lbpv4_o5', 'lbpv5_o5', 'lbpv6_o5', 'lbpv7_o5', 'lbpv8_o5', 'lbpv9_o5', 'lbpv10_o5',
                             'lbpv1_o6', 'lbpv2_o6', 'lbpv3_o6', 'lbpv4_o6', 'lbpv5_o6', 'lbpv6_o6', 'lbpv7_o6',
                             'lbpv8_o6', 'lbpv9_o6', 'lbpv10_o6', 'lbpv1_o7', 'lbpv2_o7', 'lbpv3_o7', 'lbpv4_o7',
                             'lbpv5_o7', 'lbpv6_o7', 'lbpv7_o7', 'lbpv8_o7', 'lbpv9_o7', 'lbpv10_o7', 'lbpv1_o8',
                             'lbpv2_o8', 'lbpv3_o8', 'lbpv4_o8', 'lbpv5_o8', 'lbpv6_o8', 'lbpv7_o8', 'lbpv8_o8',
                             'lbpv9_o8', 'lbpv10_o8', 'class']
            print(featname)

            # except Exception as e:
            #     raise ValueError(f'Extracting features failed from {os.path.join(path, image_path)}\n') from e

            feats.append(feat)
            Feats.extend(feats)

        m, p = len(Feats), len(Feats[0])
        # feat_cell = list(map(list, zip(*Feats)))
        featname = np.hstack(['ID', bw_feats, featname])
        # result = [featname] + feat_cell

        # Save file
        save_file_path = '../raw'  # Replace with your file path
        if not os.path.exists(save_file_path):
            os.makedirs(save_file_path)

        xls_file = os.path.join(save_file_path, f'{class_name}_US.xlsx')
        result_df = pd.DataFrame(Feats, columns=featname)
        result_df.to_excel(xls_file, index=False)


def extract_one(image, mask):
    if isinstance(image, str):
        image = Image.open(image)
        image = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
    if isinstance(mask, str):
        mask = cv_imread(mask, cv2.IMREAD_GRAYSCALE)
    H, W, _ = image.shape
    # read mask
    if len(mask.shape) > 2:
        mask = cv2.threshold(cv2.cvtColor(mask, cv2.COLOR_BGR2GRAY), 0, 1, cv2.THRESH_BINARY)[1]
    else:
        mask = cv2.threshold(mask, 0, 1, cv2.THRESH_BINARY)[1]
    feats = []
    # bw_x, bw_feats = BW_Compare(BW_US, BW_CEUS)
    return Preprocessing_and_FeatureExtraction(image, mask)


if __name__ == '__main__':
    test()
    exit(0)
    extract_one(r"D:\code\Win11\project\annotation-xxr\python-server\data\1735942264517210113\US\img1.bmp",
                r"D:\code\Win11\project\annotation-xxr\python-server\data\1735942264517210113\US\mask1.bmp")
