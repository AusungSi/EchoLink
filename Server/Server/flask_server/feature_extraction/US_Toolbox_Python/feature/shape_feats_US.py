import cv2

from scipy.spatial.distance import cdist
from skimage.measure import find_contours
from flask_server.feature_extraction.US_Toolbox_Python.utils.regionprops import regionprops
from flask_server.feature_extraction.US_Toolbox_Python.utils.requested_inputs import requested_inputs

def nrl(BW, *args):
    # Check for options
    if not args:
        opts = ['all']
    else:
        opts = args

    official_stats = ['mean', 'std', 'ar', 'rough', 'ent', 'zcr']
    idx_stats = requested_inputs(official_stats, *opts)

    # Convert binary image to double
    BW = BW.astype(float)
    prps = regionprops(BW.astype(int))
    yc, xc = prps.centroid

    # Get boundary points
    boundary = find_contours(BW, 0.5)
    b_aux = max(boundary, key=lambda c: len(c)).astype(int)

    # Normalized radial length
    D = cdist(np.array([[xc, yc]]), b_aux)
    Dn = D / np.max(D)
    N = Dn.size

    # Features
    Dn_mean = np.mean(Dn)
    Dn_sd = np.std(Dn)
    Dn_ar = (1 / (N * Dn_mean)) * np.sum(Dn[Dn > Dn_mean] - Dn_mean)
    Dn_rg = (1 / N) * np.sum(np.abs(np.diff(Dn)))
    h, _ = np.histogram(Dn, bins=np.arange(0, 1.01, 1/99))
    Pk = h / np.sum(h)
    Dn_ent = -np.sum(Pk * np.log(Pk + np.finfo(float).eps))
    Dn_zc = np.sum(np.abs(np.diff((Dn - Dn_mean) > 0)))

    aux_x = [Dn_mean, Dn_sd, Dn_ar, Dn_rg, Dn_ent, Dn_zc]
    aux_f = ['sNRL_mean', 'sNRL_sd', 'sNRL_ar', 'sNRL_rg', 'sNRL_ent', 'sNRL_zc']
    x = [aux_x[i] for i in idx_stats]
    feats = [aux_f[i] for i in idx_stats]

    return x, feats


def histequ(I):
    I = I.astype(float)
    N = np.prod(I.shape)

    # Image histogram
    Hc = np.bincount(I.flatten().astype(int), minlength=256)

    # Cumulative sum
    c = 255 / N
    fa = c * np.cumsum(Hc)

    # Transformation function
    J = fa[I.astype(int)]
    
    return J.astype(np.uint8)

# 这段函数计算灰度图像的一些分形纹理特征，包括分形维数（FD）和分形布朗运动（FBM）的一些值。
# 计算图像的分形特征
def fractaltexture(US, BW):
    from skimage import morphology
    kernel = morphology.disk(3)
    US = cv2.morphologyEx(US, cv2.MORPH_CLOSE, kernel) # 对输入的图像 US 进行闭运算，通过使用半径为3的圆形结构元素进行形态学闭运算。这一步目的是平滑图像并填充小的孔洞。
    US = histequ(US)  # 请注意，需要提供histequ函数的实现
    y, x = np.nonzero(BW)
    xmin, xmax = np.min(x), np.max(x)
    ymin, ymax = np.min(y), np.max(y)
    I = US[ymin:ymax + 1, xmin:xmax + 1].astype(float)
    M, N = I.shape
    K = 8
    i = np.arange(1, K + 1)
    id = np.zeros(K)

    for k in i:
        # Primera diferencia: Vertical
        yp = np.concatenate((np.ones(k, dtype=int), np.arange(1, M - k + 1, dtype=int)))
        D1 = np.abs(I - I[yp - 1, :]) / (M * (M - k))

        # Segunda diferencia: Horizontal
        xp = np.concatenate((np.ones(k, dtype=int), np.arange(1, N - k + 1, dtype=int)))
        D2 = np.abs(I - I[:, xp - 1]) / (N * (N - k))

        # Tercera diferencia: Diagonal
        dp = round(k / np.sqrt(2))
        xp = np.concatenate((np.ones(dp, dtype=int), np.arange(1, N - dp+1, dtype=int)))
        yp = np.concatenate((np.ones(dp, dtype=int), np.arange(1, M - dp+1, dtype=int)))

        D3 = np.abs(I - I[np.ix_(yp, xp)]) / ((M - dp) * (N - dp)) # np.ix_ 可以像matlab一样组合行列索引

        # # Cuarta diferencia: Diagonal asimetrica
        # xp = np.concatenate((np.arange(dp + 1, N + 1, dtype=int), N * np.ones(dp, dtype=int)))
        # yp = np.concatenate((np.ones(dp, dtype=int), np.arange(1, M - dp + 1, dtype=int)))
        # D4 = np.abs(I - I[np.ix_(yp, xp)]) / ((M - dp) * (N - dp))

        # Calcula id(k)
        id[k - 1] = np.sum(D1 + D2 + D3) / 3

    # Salidas
    y = np.log(id) - np.log(id[0])
    p = np.polyfit(np.log(i), y, 1)
    y = y[1:]
    x = np.concatenate(([p[0]], y))
    feats = ['FD', 'FBM1', 'FBM2', 'FBM3', 'FBM4', 'FBM5', 'FBM6', 'FBM7']

    return x, feats


import numpy as np
from skimage import measure, morphology
def cart2pol(x, y, z=None):
    th = np.arctan2(y, x)
    r = np.hypot(x, y)

    if z is not None:
        return th, r, z
    else:
        return th, r
    
def spiculation(BW, *args):
    # Check for options
    if not args:
        opts = ['all']
    else:
        opts = args

    official_stats = ['spic', 'skend']
    idx_stats = requested_inputs(official_stats, *opts)

    # Convert BW to double
    BW = BW.astype(float)

    # Compute regionprops
    prps = regionprops(BW.astype(int))
    yc, xc = prps.centroid

    # Compute boundary coordinates
    Baux = measure.find_contours(BW, 0.5)[0]
    Baux[:, 1] -= yc
    Baux[:, 0] -= xc
    th, r = cart2pol(Baux[:, 1], Baux[:, 0])

    R = np.fft.fft(r)
    N = len(R)
    w = 2 * np.pi * np.arange(N) / N

    spic = np.sum(np.abs(R[w <= np.pi / 4])) / np.sum(np.abs(R[(np.pi / 4 < w) & (w <= np.pi / 2)]))

    # Skeletonization and endpoints
    # Skeletonize the binary image
    BW = BW.astype(float)
    skl = morphology.skeletonize(BW)
    # Find endpoints in the skeleton
    skend = morphology.binary_erosion(skl) & (skl == 1)
    # Count the number of endpoints
    skl_end = np.sum(skend)

    aux_x = np.array([spic, skl_end])
    aux_f = ['Spicul', 'SkelEnds']

    x = aux_x[idx_stats]
    feat = [aux_f[i] for i in idx_stats]

    return x, feat


def bwareaopen(image, area_threshold):
    # 查找轮廓
    contours, _ = cv2.findContours(image, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    # 过滤面积小于阈值的轮廓
    filtered_contours = [cnt for cnt in contours if cv2.contourArea(cnt) >= area_threshold]

    # 创建新的二值图像
    result = np.zeros_like(image)
    cv2.drawContours(result, filtered_contours, -1, 1, thickness=cv2.FILLED)

    return result

def shape_feats_US(I, BW):
    # Crop
    # print(np.mean(BW))
    BW = bwareaopen(BW, 10)  # 移除小的区域
#    print(np.mean(BW))
    y, x = np.where(BW)
    xmn, xmx = min(x), max(x)
    ymn, ymx = min(y), max(y)
    BW2 = BW[ymn:ymx+1, xmn:xmx+1]
    BW2 = np.pad(BW2, ((1, 1), (1, 1)), mode='constant', constant_values=0)


    # Normalized Residual Value
    # CH = cv2.convexHull(BW2.astype(np.uint8) * 255)
    # NRV = np.sum(np.logical_xor(BW2, CH)) / np.sum(CH)
    
    # Normalized Radial Length
    xnrl, fnrl = nrl(BW)
    
    # Equivalent Ellipse
    Pbw = regionprops(BW)
    A = Pbw.area
    yc, xc = Pbw.centroid
    y, x = np.nonzero(BW)
    xx, yy = np.meshgrid(np.arange(BW.shape[1]), np.arange(BW.shape[0]))
    Sxx = (1/A) * np.sum((x - xc)**2)
    Syy = (1/A) * np.sum((y - yc)**2)
    Sxy = (1/A) * np.sum((x - xc) * (y - yc))
    coef = (1 / (4 * Sxx * Syy - Sxy**2)) * np.array([[Syy, -Sxy], [-Sxy, Sxx]])
    a, b, c = coef[0, 0], coef[0, 1], coef[1, 1]
    E = (a * (xx - xc)**2 + 2 * b * (xx - xc) * (yy - yc) + c * (yy - yc)**2) < 1
    E_props = regionprops(E)

    # Overlap with Equivalent Ellipse
    OR = np.sum(np.logical_and(BW, E)) / np.sum(np.logical_or(BW, E))
    
    # Long Axis to Short Axis Ratio of EE
    LS = E_props.major_axis_length / E_props.minor_axis_length
    
    # Major and Minor Axis Length of EE
    Emax, Emin = E_props.major_axis_length, E_props.minor_axis_length
    
    # Compactness
    R = 1 - ((4 * np.pi * A) / Pbw.perimeter**2)
    
    # Fractal Feature
    xfra, ffra = fractaltexture(I, BW)
    xfra = xfra[0]
    ffra = ffra[0]
    
    # Spiculation Feature | Number of Skeleton End-Points
    xspi, fspi = spiculation(BW, 'spic')
    
    # Features
    x = np.hstack([xnrl, OR, LS, Emax, Emin, R, xfra, xspi])
    feats = np.hstack([fnrl,'sOR','sLS','sAX_MX','sAX_MN','sROUND',ffra,fspi])
    # x = xnrl + [OR] + [LS] + [Emax] + [Emin] + [R] + [xfra] + [xspi]
    # feats = fnrl + ['sOR','sLS','sAX_MX','sAX_MN','sROUND',ffra,fspi]    
    return x, feats