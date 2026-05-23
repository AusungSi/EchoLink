import cv2
from flask_server.feature_extraction.US_Toolbox_Python.Custom_feats_CEUS import Custom_feats_CEUS
from flask_server.feature_extraction.US_Toolbox_Python.Custom_feats_US import Custom_feats_US

def Preprocessing_and_FeatureExtraction(I, BW, B=None):
    # image通道转换
    if len(I.shape) > 2:
        I1 = cv2.cvtColor(I, cv2.COLOR_BGR2GRAY)
    else:
        I1 = I
    
    # 图像滤波去噪
    I3 = I1  # 此处可以添加图像滤波去噪的步骤

    # 形状纹理特征提取
    if B is not None:
        x, feats = Custom_feats_CEUS(I3, BW, B)
    else:
        x, feats = Custom_feats_US(I3, BW)
        # x, feats = Custom_feats_ELA(I3, BW)  # 如果有Custom_feats_ELA函数的实现

    return x, feats