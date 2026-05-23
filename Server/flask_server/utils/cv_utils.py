import cv2
import numpy as np

import os
from PIL import Image  # 要先安装pillow包


# 单个图片生成缩略图

def image_size_off(input_image_path, output_image_path, max_size=100):
    original_image = Image.open(input_image_path)
    width, height = original_image.size

    if width > height:
        # 图像宽度较大
        ratio = max_size / width
        new_width = max_size
        new_height = int(height * ratio)
    else:
        # 图像高度较大
        ratio = max_size / height
        new_height = max_size
        new_width = int(width * ratio)

    thumbnail_size = (new_width, new_height)
    original_image.thumbnail(thumbnail_size)
    original_image.save(output_image_path)



# 取宽和高的值小的那一个来生成裁剪图片用的box, 并且尽可能的裁剪出图片的中间部分
def clipimage(size):
    width = int(size[0])
    height = int(size[1])
    if width > height:
        dx = width - height
        box = (dx / 2, 0, height + dx / 2, height)
    else:
        dx = height - width
        box = (0, dx / 2, width, width + dx / 2)
    return box


def create_img_url(url):
    return 'static/thub/' + 'thub_' + url.lstrip('static/uploads/').rstrip('.jpg').rstrip(
        '.JPG').rstrip('.png').rstrip('.PNG') + '.jpg'


# 附加参考： 将文件夹下的图片批量压缩成缩略图并储存到文件夹下
# def image_size_all():
#     rootDir = './app/static/uploads/'
#     for lists in os.listdir(rootDir):
#         path = os.path.join(rootDir, lists)
#         im = Image.open(path)
#         box = clipimage(im.size)
#         region = im.crop(box)
#         size = (100, 70)
#         region.thumbnail(size, Image.ANTIALIAS)
#         # 这里保存thumbnail以后的结果
#         if lists[lists.rfind('.'):].lower() == '.jpg':
#             name = 'thub_' + lists
#         else:
#             name = 'thub_' + lists + '.jpg'
#         print(name)
#         region.save(
#             os.path.join("./app/static/thub/", name))


def imread(path):
    return cv2.imread(path)

def cv_imread(path,flags):
    cv_img = cv2.imdecode(np.fromfile(path, dtype=np.uint8), flags)
    return cv_img

def cv_write(path,image):
    cv2.imencode('.'+str(path).split('.')[-1],image)[1].tofile(path)

def draw_polygon_bbox_on_mask(mask_image, polygon_coords):
    # 在原始mask图像上绘制多边形标注框
    cv2.polylines(mask_image, [np.array(polygon_coords)], True, (0, 255, 0), 2)

    return mask_image


def get_polygon_coordinates(mask_image, thresh=125):
    if type(mask_image) is str:
        mask_image = imread(mask_image)
    if mask_image is None:
        return []
    # 将mask图像转换为灰度图像
    gray = cv2.cvtColor(mask_image, cv2.COLOR_BGR2GRAY)

    # 二值化处理
    _, threshold = cv2.threshold(gray, thresh, 255, cv2.THRESH_BINARY)
    # 查找轮廓
    contours, _ = cv2.findContours(threshold, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    # 获取多边形顶点坐标
    polygon_coords = []
    for contour in contours:
        # 多边形逼近
        epsilon = 0.01 * cv2.arcLength(contour, True)
        approx = cv2.approxPolyDP(contour, epsilon, True)

        # 获取坐标并添加到列表
        for point in approx:
            x, y = point[0]
            polygon_coords.append({"x":int(x), "y":int(y)})

    return polygon_coords


def get_polygon_coordinates_test(mask_image, thresh=125):
    if type(mask_image) is str:
        mask_image = imread(mask_image)

    if mask_image is None:
        return []
    # 将mask图像转换为灰度图像
    gray = cv2.cvtColor(mask_image, cv2.COLOR_BGR2GRAY)

    # 二值化处理
    _, threshold = cv2.threshold(gray, thresh, 255, cv2.THRESH_BINARY)
    # 查找轮廓
    contours, _ = cv2.findContours(threshold, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    # 获取多边形顶点坐标
    polygon_coords = []
    for contour in contours:
        # 多边形逼近
        epsilon = 0.01 * cv2.arcLength(contour, True)
        approx = cv2.approxPolyDP(contour, epsilon, True)

        # 获取坐标并添加到列表
        for point in approx:
            x, y = point[0]
            polygon_coords.append((x,y))

    return polygon_coords

if __name__ == '__main__':
    image_size_off(r'E:\data\thyroid\鼓楼医院甲状腺超声1000例\9\Mask1.jpg')
    exit(0)
    mask_image = imread(r'E:\data\thyroid\鼓楼医院甲状腺超声1000例\9\Mask1.jpg')
    coords = get_polygon_coordinates_test(mask_image)
    mask_image = cv2.imread(r'./img1.bmp')
    print(mask_image)
    draw_polygon_bbox_on_mask(mask_image, coords)
    print(coords)
    cv2.imshow("test", mask_image)
    cv2.waitKey(0)
    cv2.destroyAllWindows()
