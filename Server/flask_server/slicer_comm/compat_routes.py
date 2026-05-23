import json
import os
import time

from flask import Blueprint, jsonify, request
from flask_cors import cross_origin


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


@annotation_compat_bp.route('/start', methods=['POST'])
@cross_origin(supports_credentials=True)
def start_annotation():
    try:
        data = request.get_json(silent=True) or {}
        validation_error = validate_image_path(data.get('image_path'))
        if validation_error:
            return validation_error
        data['switch_to_annotation_mode'] = True
        payload = queue_request_payload(data, 'load_image_and_annotate')
        return jsonify({'success': True, 'message': 'Annotation request queued', 'data': payload})
    except Exception as exc:
        return jsonify({'success': False, 'message': f'Annotation start failed: {exc}'}), 500


@annotation_compat_bp.route('/batch', methods=['POST'])
@cross_origin(supports_credentials=True)
def batch_annotation():
    try:
        data = request.get_json(silent=True) or {}
        items = data.get('items') or []
        if not isinstance(items, list) or not items:
            return jsonify({'success': False, 'message': 'items is required'}), 400

        queued = []
        skipped = []
        for item in items:
            image_path = item.get('image_path')
            if not image_path or not os.path.exists(image_path):
                skipped.append({
                    'case_id': item.get('case_id'),
                    'image_path': image_path,
                    'message': 'Image file not found'
                })
                continue
            payload = dict(item)
            payload['dataset_id'] = payload.get('dataset_id') or data.get('dataset_id')
            payload['switch_to_annotation_mode'] = True
            queued_payload = queue_request_payload(payload, 'load_image_and_annotate')
            queued.append({
                'case_id': queued_payload.get('case_id'),
                'image_path': queued_payload.get('image_path')
            })

        if not queued:
            return jsonify({'success': False, 'message': 'No valid images queued', 'queued': queued, 'skipped': skipped}), 400

        return jsonify({
            'success': True,
            'message': f'Queued {len(queued)} annotation request(s)',
            'queued': queued,
            'skipped': skipped
        })
    except Exception as exc:
        return jsonify({'success': False, 'message': f'Annotation batch failed: {exc}'}), 500
