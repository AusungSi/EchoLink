import numpy as np
from scipy.ndimage import label, distance_transform_edt
from skimage.morphology import skeletonize, disk, remove_small_objects, binary_erosion
from scipy.ndimage import label, sum

def bwareaopen(bw, min_size):
    labeled_bw, num_labels = label(bw)
    region_sizes = sum(bw, labeled_bw, range(1, num_labels + 1))
    bw_filtered = np.isin(labeled_bw, np.where(region_sizes > min_size))
    return bw_filtered

def margin_feats(BW):
    # Crop
    y, x = np.where(BW)
    xmn, xmx = min(x), max(x)
    ymn, ymx = min(y), max(y)
    BW2 = BW[ymn:ymx+1, xmn:xmx+1]
    BW2 = np.pad(BW2, ((1, 1), (1, 1)), mode='constant', constant_values=0)
    
    # Compute distance map
    D = distance_transform_edt(BW2) # 与bwdist函数作用刚好相反，所以不需要加~
    # Inscribed circle distance map
    M, N = BW2.shape
    y, x = np.where(D == np.max(D))
    xc, yc = np.mean(x), np.mean(y)
    X, Y = np.meshgrid(np.arange(1, N+1), np.arange(1, M+1))
    C = np.sqrt((X - xc) ** 2 + (Y - yc) ** 2)
    
    # Get lobules with the maximum inscribed circle
    r = np.max(D) + 1
    BW3 = np.logical_xor(np.logical_not(BW2), C >= r)
    BW3 = remove_small_objects(BW3, min_size=2, connectivity=2)
    D2 = distance_transform_edt(BW3)
    BW3[D2 < 2] = 0
    
    # Count undulations without considering slighter undulations
    L, nl = label(BW3)
    U = 0
    for i in range(1, nl + 1):
        idx = L == i
        D3 = distance_transform_edt(idx)
        if np.max(D3) > 3:
            U += 1
    
    # Compute angularity feature
    # Skeleton
    S = skeletonize(BW2)
    BW4 = remove_small_objects(np.logical_and(S, np.logical_not(C < r)), min_size=5, connectivity=2)
    L2, num_features = label(BW4)  # Add this line to label connected components
    A = np.max(L2)  # Angularity, using labeled connected components
    MUA = U + A
    
    # Features
    x = np.hstack([U, A, MUA])
    feats = np.hstack(['mMU', 'mMA', 'mMUA'])
    
    return x, feats

# 使用示例
# load('BUS01.mat')
# x, feats = margin_feats(Smanual)
# print(x)
# print(feats)
