"""Slicer-independent image capture helpers for MedSAMLite."""
from __future__ import annotations

from typing import Any

import numpy as np


def capture_volume_array(slicer_util: Any, volume_node: Any) -> np.ndarray:
    """Read a volume and normalize RGBA data to RGB without changing the node."""
    if volume_node is None:
        raise ValueError('没有找到体积节点，请在选择器中选择一个图像')
    image_data = np.asarray(slicer_util.arrayFromVolume(volume_node))
    if image_data.ndim == 4 and image_data.shape[-1] == 4:
        image_data = image_data[:, :, :, :3]
    return image_data
