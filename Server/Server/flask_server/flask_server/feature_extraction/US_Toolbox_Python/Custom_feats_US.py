import numpy as np 
from flask_server.feature_extraction.US_Toolbox_Python.feature import *

def Custom_feats_US(I, BW):
    # 调用自定义函数，假设你已经有了这些函数的实现
    xshape, fshape = shape_feats_US(I, BW)  # Shape
    xorie, forie = orient_feats(BW)  # Orientation 该函数计算了 BI-RADS（乳腺超声报告和数据系统）方向特征
    xpab, fpab = pab(I, BW)  # Posterior behavior
    xmarg, fmarg = margin_feats(BW)  # Margin
    xboun, fboun = bound_feats(I, BW)  # Boundary
    xecho, fecho = echo_feats_US(I, BW)

    # 合并特征
    x = np.concatenate([xshape, xorie, xpab, xmarg, xboun, xecho])
    feats = np.concatenate([fshape, forie, fpab, fmarg, fboun, fecho])
    # 144个特征，完全版145
    return x, feats