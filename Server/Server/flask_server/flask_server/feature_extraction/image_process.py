import os

import cv2
import numpy as np
import pywt
from skimage.feature import local_binary_pattern


def original_image(image_path):
    """
    原始图像
    """
    image = cv2.imread(image_path)
    return image

def wavelet_transform(image_path):
    """
    小波变换
    """
    image = cv2.imread(image_path, 0)  # 以灰度图像读取
    coeffs = []
    for i in range(3):
        for j in range(2):
            for k in range(2):
                cA, (cH, cV, cD) = pywt.dwt2(image, wavelet='db1')
                coeffs.append(cA)
                image = cA
    return coeffs

def laplacian_of_gaussian(image_path, sigma):
    """
    LoG滤波器
    """
    image = cv2.imread(image_path, 0)  # 以灰度图像读取
    blurred = cv2.GaussianBlur(image, (5, 5), sigma)
    laplacian = cv2.Laplacian(blurred, cv2.CV_64F)
    return laplacian

def square(image_path):
    """
    平方
    """
    image = cv2.imread(image_path)
    square_image = cv2.multiply(image, image)
    return square_image

def square_root(image_path):
    """
    平方根
    """
    image = cv2.imread(image_path).astype(np.float32)
    square_root = cv2.sqrt(image)
    return square_root

def logarithm(image_path):
    """
    对数
    """
    image = cv2.imread(image_path).astype(np.float32)
    logarithm_image = np.log1p(image)
    return logarithm_image

def exponential(image_path):
    """
    指数
    """
    image = cv2.imread(image_path).astype(np.float32)
    exponential_image = cv2.exp(image)
    return exponential_image

def gradient(image_path):
    """
    梯度
    """
    image = cv2.imread(image_path, 0)  # 以灰度图像读取
    sobelx = cv2.Sobel(image, cv2.CV_64F, 1, 0, ksize=3)
    sobely = cv2.Sobel(image, cv2.CV_64F, 0, 1, ksize=3)
    gradient_image = np.sqrt(np.square(sobelx) + np.square(sobely))
    return gradient_image

def local_binary_pattern_2d(image_path):
    """
    二维局部二进制模式
    """
    image = cv2.imread(image_path, 0)  # 以灰度图像读取
    lbp_image = local_binary_pattern(image, 8, 1, method='default')
    return lbp_image

def local_binary_pattern_3d(image_path):
    """
    三维局部二进制模式
    """
    image = cv2.imread(image_path)
    gray_image = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)  # 转换为灰度图像
    lbp_image = local_binary_pattern(gray_image, 8, 1, method='default')
    return lbp_image




if __name__ == '__main__':
    image_path = r'E:\data\image\1734071845271040002\3\US\img1.png'

    original = original_image(image_path)
    wavelet = wavelet_transform(image_path)
    log = laplacian_of_gaussian(image_path, sigma=3)
    square_image = square(image_path)
    square_root_image = square_root(image_path)
    logarithm_image = logarithm(image_path)
    exponential_image = exponential(image_path)
    gradient_image = gradient(image_path)
    lbp_2d_image = local_binary_pattern_2d(image_path)
    lbp_3d_image = local_binary_pattern_3d(image_path)
    os.makedirs(r'E:\data\image\test', exist_ok=True)
    cv2.imwrite(r'E:\data\image\test\original.png',original)
    cv2.imwrite(r'E:\data\image\test\owavelet.png',wavelet)
    cv2.imwrite(r'E:\data\image\test\logarithm.png',log)
    cv2.imwrite(r'E:\data\image\test\square.png',square_image)
    cv2.imwrite(r'E:\data\image\test\square_root.png',square_root_image)
    cv2.imwrite(r'E:\data\image\test\logarithm.png',logarithm_image)
    cv2.imwrite(r'E:\data\image\test\exponential.png',exponential_image)
    cv2.imwrite(r'E:\data\image\test\gradient_image.png',gradient_image)
    cv2.imwrite(r'E:\data\image\test\lbp_2d_image.png',lbp_2d_image)
    cv2.imwrite(r'E:\data\image\test\lbp_3d_image.png',lbp_3d_image)
