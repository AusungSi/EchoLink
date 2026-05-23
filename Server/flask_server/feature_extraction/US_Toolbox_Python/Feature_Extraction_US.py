import os
import cv2
import re 
import glob
from PIL import Image 
import numpy as np
import pandas as pd
from flask_server.feature_extraction.US_Toolbox_Python.Preprocessing_and_FeatureExtraction import Preprocessing_and_FeatureExtraction

def BW_Compare(US, CEUS):
    P_US = cv2.connectedComponentsWithStats(US, connectivity=8)
    P_CEUS = cv2.connectedComponentsWithStats(CEUS, connectivity=8)
    
    A_US = P_US[2][:, cv2.CC_STAT_AREA] # 返回的分别是像素为0和1的连通区域面积，
    A_CEUS = P_CEUS[2][:, cv2.CC_STAT_AREA]
    
    bw_x = (A_US[1] - A_CEUS[1]) / A_US[1] # 我们只需要为1的
    bw_feats = 'area_diff'
    
    return bw_x, bw_feats

Class = ['HCC', 'ICC']

for class_name in Class:
    Path = f'../data/{class_name}/'
    Files = os.listdir(Path)
    Dirs = [int(re.search(r'\d+', file_name).group()) for file_name in Files]
    Dirs = sorted(Dirs)

    Feats = []

    for Dir in Dirs:
        filename1 = str(Dir)

        # match the dir by *
        path = os.path.join(Path, f'{filename1}-*')
        path = glob.glob(path)[0]

        # read image
        images = [img for img in os.listdir(path) if img.startswith(('屏幕截图', 'Xnip')) or img.endswith(('图.png'))]
        image_path = images[0]

        if 'Xnip' in image_path:
            images = [img for img in os.listdir(path) if img.startswith('Image')]
            image_path = images[-1]  # Image40.jpg

        # I = cv2.imread(os.path.join(path, image_path))
        image = Image.open(os.path.join(path, image_path))
        I = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)

        H, W, _ = I.shape

        # read mask
        BW_US = cv2.imread(os.path.join(path, 'Mask1.png'), cv2.IMREAD_GRAYSCALE)
        BW_CEUS = cv2.imread(os.path.join(path, 'Mask2.png'), cv2.IMREAD_GRAYSCALE)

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
        print(os.path.join(path, image_path))  # ../GE参量成像肝脏造影/HCC/2-LIU SHI MIN-HCC/屏幕截图 2021-09-23 232542.png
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
