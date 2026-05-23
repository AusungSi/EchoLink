from skimage import measure, morphology
import numpy as np 

def regionprops(BW2):
    labeled_bw = measure.label(BW2.astype(int))
    props = measure.regionprops(labeled_bw)
    
    max_area_idx = np.argmax([prop.area for prop in props])
    prop = props[max_area_idx]
    # 注意返回的质心坐标是row,col（y,x）的形式，不同于matlab中的（x,y）
    # convex_hull = prop.image_convex
    # perimeter = prop.perimeter
    # centroid = prop.centroid
    # area = prop.area

    return prop
