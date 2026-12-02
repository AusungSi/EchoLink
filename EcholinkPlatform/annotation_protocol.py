"""Transport-neutral protocol helpers for the Slicer annotation bridge."""
from __future__ import annotations

import re
from typing import Any


_MAX_ITEMS = 100
_MAX_PATH = 4096
_ID = re.compile(r'^[0-9]+$')


def parse_batch_payload(payload: Any) -> tuple[str, list[dict[str, Any]]]:
    if not isinstance(payload, dict):
        raise ValueError('请求体必须是 JSON 对象')
    dataset_id = str(payload.get('dataset_id') or '')
    if not _ID.fullmatch(dataset_id) or len(dataset_id) > 19:
        raise ValueError('dataset_id 无效')
    raw_items = payload.get('items')
    if not isinstance(raw_items, list) or not 1 <= len(raw_items) <= _MAX_ITEMS:
        raise ValueError(f'items 必须包含 1-{_MAX_ITEMS} 项')
    items = []
    for index, raw in enumerate(raw_items, 1):
        if not isinstance(raw, dict):
            raise ValueError(f'第 {index} 项不是对象')
        image_path = str(raw.get('image_path') or '')
        if not image_path or len(image_path) > _MAX_PATH:
            raise ValueError(f'第 {index} 项 image_path 无效')
        items.append({'path': image_path, 'case_id': raw.get('case_id'), 'dataset_id': str(raw.get('dataset_id') or dataset_id)})
    return dataset_id, items


def success_payload(count: int) -> dict[str, Any]:
    return {'success': True, 'message': f'收到 {count} 张图像的批量标注请求'}
