import numpy as np
# from skimage.measure import regionprops
from flask_server.feature_extraction.US_Toolbox_Python.utils.regionprops import regionprops

def orient_feats(BW):
    BW = BW.astype(float)  # 双精度类型
    Pbw = regionprops(BW)  # 计算二值形状的一些属性，包括面积、质心、周长等
    yc, xc = Pbw.centroid  # 质心坐标 
    A = Pbw.area  # 面积
    y, x = np.where(BW)  # 病变区域
    # 计算二阶矩计算二阶矩(Sxx, Syy, Sxy)，这是计算主轴角度和深度宽度比的基础
    Sxx = (1 / A) * np.sum((x - xc) ** 2)
    Syy = (1 / A) * np.sum((y - yc) ** 2)
    Sxy = (1 / A) * np.sum((x - xc) * (y - yc))
    
    # 计算角度 theta
    theta = 0.5 * np.arctan2(2 * Sxy, Sxx - Syy)
    # 根据 Sxx、Syy 和 theta 的值，对 theta 进行修正，确保其落在适当的范围内
    if (Sxx > Syy) and (theta > 0):
        theta = 1 * theta
    elif (Sxx > Syy) and (theta < 0):
        theta = -1 * theta
    elif (Sxx < Syy) and (theta > 0):
        theta = np.pi / 2 - theta
    elif (Sxx < Syy) and (theta < 0):
        theta = np.pi / 2 - (-1 * theta)
    
    O = np.degrees(theta)  # 转换成以度为单位
    # 计算深度宽度比
    xBWmax, xBWmin = np.max(x), np.min(x)
    yBWmax, yBWmin = np.max(y), np.min(y)
    DWR = (yBWmax - yBWmin) / (xBWmax - xBWmin)  # 这里是用的矩形区域
    
    # 特征
    x = np.hstack([O, DWR])
    feats = np.hstack(['oAngle', 'oDWR'])
    
    return x, feats
