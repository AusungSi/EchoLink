import json
import os
import time
from pathlib import Path

import requests

from flask import Blueprint, current_app, jsonify, request
from flask_cors import cross_origin

from flask_server.workflow.auth import WorkflowError, require_dataset


COMM_DIR = "C:/temp/slicer_vue_comm"
REQUEST_FILE = os.path.join(COMM_DIR, "load_request.json")
RESPONSE_FILE = os.path.join(COMM_DIR, "load_response.json")

slicer_request_compat_bp = Blueprint('slicer-request-compat', __name__, url_prefix='/api/slicer')
annotation_compat_bp = Blueprint('annotation-compat', __name__, url_prefix='/api/annotation')
file_comm_compat_bp = Blueprint('file-comm-compat', __name__, url_prefix='/api/file-comm')


def ensure_comm_dir():
    os.makedirs(COMM_DIR, exist_ok=True)


def validate_image_path(image_path):
    if not image_path:
        return jsonify({'success': False, 'message': 'image_path is required'}), 400
    if not os.path.exists(image_path):
        return jsonify({'success': False, 'message': f'Image file not found: {image_path}'}), 400
    return None


def queue_request_payload(data, default_action='load_image_and_annotate'):
    ensure_comm_dir()
    payload = {
        'action': data.get('action', default_action),
        'image_path': data.get('image_path'),
        'dataset_id': data.get('dataset_id'),
        'case_id': data.get('case_id'),
        'switch_to_annotation_mode': bool(data.get('switch_to_annotation_mode', False)),
        'timestamp': time.time()
    }
    if os.path.exists(RESPONSE_FILE):
        os.remove(RESPONSE_FILE)
    with open(REQUEST_FILE, 'w', encoding='utf-8') as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    return payload


@slicer_request_compat_bp.route('/send-request', methods=['POST'])
@cross_origin(supports_credentials=True)
def send_request():
    try:
        data = request.get_json(silent=True) or {}
        validation_error = validate_image_path(data.get('image_path'))
        if validation_error:
            return validation_error
        payload = queue_request_payload(data, data.get('action', 'load_image_and_annotate'))
        return jsonify({'success': True, 'message': 'Slicer request queued', 'data': payload})
    except Exception as exc:
        return jsonify({'success': False, 'message': f'Slicer request failed: {exc}'}), 500


@file_comm_compat_bp.route('/send-request', methods=['POST'])
@cross_origin(supports_credentials=True)
def send_request_legacy():
    return send_request()


def _dispatch_annotations(dataset_id, items):
    """Forward one validated batch to the actual EchoLink desktop listener."""
    dataset_id = str(dataset_id or '')
    if not dataset_id.isascii() or not dataset_id.isdecimal() or len(dataset_id) > 19:
        return jsonify(success=False, message='Invalid dataset_id'), 400
    if current_app.config.get('config', {}).get('WORKFLOW_REQUIRE_BRIDGE_AUTH'):
        try:
            require_dataset(dataset_id)
        except WorkflowError as exc:
            return jsonify(success=False, message=str(exc)), exc.status
    if not isinstance(items, list) or not 1 <= len(items) <= 100:
        return jsonify(success=False, message='Expected 1–100 annotation items'), 400

    upload_root = Path(current_app.config['UPLOAD_FOLDER']).resolve()
    dataset_root = upload_root / format(int(dataset_id), 'X')
    if dataset_root.resolve() != dataset_root:
        return jsonify(success=False, message='Invalid dataset directory'), 400

    validated = []
    for idx, item in enumerate(items, 1):
        raw = (item.get('relative_path') or item.get('image_path')) if isinstance(item, dict) else None
        if not isinstance(raw, str) or not raw:
            return jsonify(success=False, message=f'Item {idx}: relative_path is required'), 400
        try:
            image = (dataset_root / raw).resolve(strict=True)
            rel = image.relative_to(dataset_root)
            if len(rel.parts) != 4 or not image.is_file():
                raise ValueError('Expected class/case/modality/image')
        except (OSError, RuntimeError, ValueError):
            return jsonify(success=False, message=f'Item {idx}: image is not in this dataset'), 400
        validated.append({'image_path': str(image), 'case_id': rel.parts[1]})

    bridge = current_app.config.get('SLICER_ANNOTATION_URL', 'http://127.0.0.1:5555/api/annotation/batch')
    try:
        key = current_app.config.get('config', {}).get('DESKTOP_UPLOAD_TOKEN')
        headers = {'X-EchoLink-Desktop-Key': key} if key else {}
        resp = requests.post(bridge, json={'dataset_id': dataset_id, 'items': validated}, headers=headers, timeout=(2, 5))
        result = resp.json()
        if resp.ok and isinstance(result, dict) and result.get('success') is True:
            return jsonify(success=True, accepted=len(validated), message='Slicer 已接收请求，等待桌面端完成标注'), 202
    except requests.ConnectionError:
        return jsonify(success=False, message='未连接到 EchoLink 桌面端，请在 3D Slicer 中打开 EcholinkPlatform'), 503
    except (requests.RequestException, ValueError):
        pass
    return jsonify(success=False, message='未收到 EchoLink 桌面端的接收确认，请先检查桌面端状态再重试'), 502


@annotation_compat_bp.route('/start', methods=['POST'])
@cross_origin(supports_credentials=True)
def start_annotation():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(success=False, message='Expected a JSON object'), 400
    return _dispatch_annotations(data.get('dataset_id'), [data])


@annotation_compat_bp.route('/batch', methods=['POST'])
@cross_origin(supports_credentials=True)
def batch_annotation():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(success=False, message='Expected a JSON object'), 400
    return _dispatch_annotations(data.get('dataset_id'), data.get('items'))
