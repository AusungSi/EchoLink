"""Pure helpers for exporting Slicer segmentation masks."""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image


def mask_path_for_image(image_path: str | Path) -> Path:
    image = Path(image_path)
    stem = image.stem
    suffix = stem[6:] if stem.startswith('image_') else stem
    return image.parent / 'mask' / f'mask_{suffix}.png'


def labelmap_to_uint8(labelmap_array) -> np.ndarray:
    array = np.asarray(labelmap_array)
    if array.ndim == 3:
        array = array[array.shape[0] // 2]
    if array.ndim != 2:
        raise ValueError(f'Expected a 2D labelmap or a 3D stack, got shape {array.shape}')
    return (array > 0).astype(np.uint8) * 255


def save_labelmap_png(labelmap_array, output_path: str | Path) -> Path:
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(labelmap_to_uint8(labelmap_array), mode='L').save(destination)
    return destination
