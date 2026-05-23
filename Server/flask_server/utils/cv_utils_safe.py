import os

import numpy as np
from PIL import Image


def _require_cv2():
    try:
        import cv2
        return cv2
    except Exception as exc:
        raise RuntimeError(f"OpenCV is unavailable in the current Python environment: {exc}")


def image_size_off(input_image_path, output_image_path, max_size=100):
    original_image = Image.open(input_image_path)
    width, height = original_image.size

    if width > height:
        ratio = max_size / width
        new_width = max_size
        new_height = int(height * ratio)
    else:
        ratio = max_size / height
        new_height = max_size
        new_width = int(width * ratio)

    thumbnail_size = (new_width, new_height)
    original_image.thumbnail(thumbnail_size)
    original_image.save(output_image_path)


def imread(path):
    cv2 = _require_cv2()
    return cv2.imread(path)


def cv_imread(path, flags):
    cv2 = _require_cv2()
    return cv2.imdecode(np.fromfile(path, dtype=np.uint8), flags)


def cv_write(path, image):
    cv2 = _require_cv2()
    cv2.imencode('.' + str(path).split('.')[-1], image)[1].tofile(path)


def draw_polygon_bbox_on_mask(mask_image, polygon_coords):
    cv2 = _require_cv2()
    cv2.polylines(mask_image, [np.array(polygon_coords)], True, (0, 255, 0), 2)
    return mask_image


def get_polygon_coordinates(mask_image, thresh=125):
    cv2 = _require_cv2()
    if isinstance(mask_image, str):
        mask_image = imread(mask_image)
    if mask_image is None:
        return []

    gray = cv2.cvtColor(mask_image, cv2.COLOR_BGR2GRAY)
    _, threshold = cv2.threshold(gray, thresh, 255, cv2.THRESH_BINARY)
    contours, _ = cv2.findContours(threshold, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    polygon_coords = []
    for contour in contours:
        epsilon = 0.01 * cv2.arcLength(contour, True)
        approx = cv2.approxPolyDP(contour, epsilon, True)
        for point in approx:
            x, y = point[0]
            polygon_coords.append({"x": int(x), "y": int(y)})
    return polygon_coords
