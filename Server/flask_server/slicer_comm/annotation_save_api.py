"""
标注结果保存API
用于将Slicer中的标注结果保存回服务器数据集
"""
import os
import hmac
import re
import numpy as np
import json
from pathlib import Path
import requests
from flask import Blueprint, request, current_app as app, jsonify
from flask_server.utils.response_utils import response_success, response_error
from flask_server.utils.file_manage import get_file_path_from_url
from flask_server.utils.cv_utils_safe import _require_cv2

annotation_save_bp = Blueprint('annotation-save', __name__, url_prefix='/annotation/save')
# MedSAMLite 固定请求 /api/annotation/upload；用 Blueprint 注册，避免依赖 app.route 的辅助注册遗漏
annotation_api_bp = Blueprint('annotation-api', __name__, url_prefix='/api/annotation')


def _valid_desktop_token():
    expected = app.config.get('config', {}).get('DESKTOP_UPLOAD_TOKEN')
    received = request.headers.get('X-EchoLink-Desktop-Key', '')
    return not expected or hmac.compare_digest(str(expected).encode(), received.encode())


@annotation_save_bp.before_request
def check_desktop_write():
    if request.method == 'POST' and not _valid_desktop_token():
        return jsonify(code=403, msg='桌面回写凭据不正确'), 403


def resolve_dataset_id_for_backend(dataset_folder: str):
    """
    将数据集标识解析为 Java 患者接口使用的 dataSet（十进制字符串）。
    本地目录名常为 Snowflake ID 的十六进制（如 1B486CEF578B8001），需转为 1965941012568965121。
    若已是纯数字则原样返回。
    """
    if not dataset_folder:
        return None
    s = str(dataset_folder).strip()
    if s.isdigit():
        return s
    if re.fullmatch(r"[0-9A-Fa-f]+", s) and len(s) >= 8:
        try:
            return str(int(s, 16))
        except ValueError:
            return None
    return None


def _upload_folder():
    try:
        return app.config.get("UPLOAD_FOLDER") or app.config["config"].get("UPLOAD_FOLDER")
    except Exception:
        return os.path.join("E:", "data", "medical-image-platform", "data", "image")


def parse_mask_absolute_path(mask_abs_path, upload_root=None):
    """Parse a per-image mask or the legacy direct mask under the configured data root."""
    if not mask_abs_path:
        return None
    try:
        root = Path(upload_root or _upload_folder()).resolve()
        path = Path(mask_abs_path)
        if not path.is_absolute():
            return None
        parts = path.resolve().relative_to(root).parts
    except (OSError, RuntimeError, ValueError):
        return None
    if len(parts) != 5 and not (len(parts) == 6 and parts[-2].lower() == 'mask'):
        return None
    filename = parts[-1].lower()
    if not (filename == 'mask.png' or filename.startswith('mask_') and filename.endswith('.png')):
        return None
    return parts[:4]


@annotation_save_bp.route('mask', methods=['POST'])
def save_annotation_mask():
    """
    保存标注mask文件

    Request JSON:
    {
        "image_path": "类别/案例/模态/文件名",  # 如 "0/0/US/image_0.png"
        "mask_data": "base64编码的mask图像数据",
        "dataset_id": "数据集ID"  # 如 "1B486CEF578B8001"
    }
    """
    try:
        cv2 = _require_cv2()
        data = request.get_json()

        image_path = data.get('image_path')  # 如 "0/0/US/image_0.png"
        mask_data = data.get('mask_data')    # base64编码的mask数据
        dataset_id = data.get('dataset_id')  # 数据集ID

        if not all([image_path, mask_data, dataset_id]):
            return response_error("缺少必要参数")

        # 构建数据集路径（与全局 UPLOAD_FOLDER 一致）
        dataset_root = os.path.join(_upload_folder(), dataset_id)

        # 解析图像路径获取目录信息
        path_parts = image_path.split('/')
        if len(path_parts) != 4:
            return response_error("图像路径格式错误")

        category, case, modality, filename = path_parts

        # 构建mask文件路径
        mask_filename = filename.replace('image_', 'mask_').replace('.png', '.png')
        mask_dir = os.path.join(dataset_root, category, case, modality)
        mask_path = os.path.join(mask_dir, mask_filename)

        # 确保目录存在
        os.makedirs(mask_dir, exist_ok=True)

        # 解码base64数据并保存
        import base64
        mask_bytes = base64.b64decode(mask_data.split(',')[1] if ',' in mask_data else mask_data)
        mask_array = np.frombuffer(mask_bytes, dtype=np.uint8)
        mask_image = cv2.imdecode(mask_array, cv2.IMREAD_GRAYSCALE)

        # 保存mask文件
        cv2.imwrite(mask_path, mask_image)

        # 尝试更新数据库中的标注状态（目录名多为十六进制 Snowflake，需转十进制）
        try:
            raw_ds = data.get('database_dataset_id') or dataset_id
            resolved = resolve_dataset_id_for_backend(str(raw_ds))
            if resolved:
                update_result = update_patient_annotation_status(resolved, category, case, modality)
            else:
                update_result = {
                    'success': False,
                    'message': f'无法解析数据集ID: {raw_ds}（需为十进制或十六进制目录名）',
                }
        except Exception as e:
            update_result = {'success': False, 'message': f'更新数据库失败: {str(e)}'}

        return response_success({
            "message": "标注结果保存成功",
            "mask_path": mask_path,
            "database_updated": update_result.get('success', False),
            "database_message": update_result.get('message', '')
        })

    except Exception as e:
        return response_error(f"保存标注结果时发生错误: {str(e)}")


@annotation_save_bp.route('sync_from_disk', methods=['POST'])
def sync_annotation_status_from_disk():
    """
    本地已有 mask.png 但库中仍为未标注时，可 POST 此接口仅同步 annotationState。
    JSON: { "mask_absolute_path": "E:/.../image/<dataset>/<C>/<P>/<US>/mask.png" }
    """
    try:
        data = request.get_json(silent=True) or {}
        mask_abs = data.get("mask_absolute_path") or data.get("maskAbsolutePath")
        if not mask_abs:
            return response_error("缺少 mask_absolute_path")
        parsed = parse_mask_absolute_path(mask_abs)
        if not parsed:
            return response_error("路径无法解析（需在 UPLOAD_FOLDER 下且为 dataset/C/P/模态/mask.png）")
        dataset_folder, category, case, modality = parsed
        resolved = resolve_dataset_id_for_backend(dataset_folder)
        if not resolved:
            return response_error(f"无法解析数据集目录: {dataset_folder}")
        if not os.path.isfile(os.path.normpath(mask_abs)):
            return response_error("本地 mask 文件不存在")
        upd = update_patient_annotation_status(resolved, category, case, modality)
        return response_success(upd)
    except Exception as e:
        return response_error(str(e))


@annotation_save_bp.route('check_mask', methods=['GET'])
def check_mask_exists():
    """
    检查指定图像是否已有对应的mask文件
    """
    try:
        image_path = request.args.get('image_path')
        dataset_id = request.args.get('dataset_id')

        if not all([image_path, dataset_id]):
            return response_error("缺少必要参数")

        # 构建mask文件路径
        dataset_root = os.path.join(_upload_folder(), dataset_id)
        path_parts = image_path.split('/')
        category, case, modality, filename = path_parts

        mask_filename = filename.replace('image_', 'mask_')
        mask_path = os.path.join(dataset_root, category, case, modality, mask_filename)

        exists = os.path.exists(mask_path)

        return response_success({
            "mask_exists": exists,
            "mask_path": mask_path if exists else None
        })

    except Exception as e:
        return response_error(f"检查mask文件时发生错误: {str(e)}")


def update_patient_annotation_status(dataset_id, category, case, modality):
    """
    更新数据库中患者的标注状态

    根据类别(category)和案例(case)查找患者，并更新其标注状态为"已标注"
    """
    try:
        # 获取配置
        base_url = app.config['config']['BASE_URL']
        api_key = app.config['config']['API_KEY']

        response = requests.put(f"{base_url}/patient/patient/api/workflowAnnotationState",
                                params={"apiKey": api_key},
                                json={"dataSet": str(dataset_id), "caseIndex": str(case)}, timeout=10)
        if response.status_code != 404:
            result = response.json()
            if result.get('code') == 200:
                return {'success': True, 'message': '已按案例编号更新标注状态'}
            if result.get('code') != 404:
                return {'success': False, 'message': result.get('msg', '更新案例状态失败')}
        # Historic imports may have pathology numbers but no case_index.


        # 构建病理号（根据文件路径推断）
        # 需要从数据库查询该数据集的名称，或者直接查询所有患者

        # 方案1：根据数据集ID和路径信息查询患者
        query_url = f"{base_url}/patient/patient/api/listSelected"
        query_params = {'apiKey': api_key, 'pageSize': 500, 'pageNum': 1}
        query_data = {
            'pageSize': 500,
            'pageNum': 0,
            'data': [{
                'selected': True,
                'anaPatient': {
                    'dataSet': int(dataset_id) if dataset_id.isdigit() else dataset_id
                }
            }]
        }

        response = requests.post(query_url, params=query_params, json=query_data, timeout=10)
        if response.status_code != 200:
            return {'success': False, 'message': f'查询患者失败: HTTP {response.status_code}'}

        result = response.json()
        if result.get('code') != 200:
            return {'success': False, 'message': f"查询患者失败: {result.get('msg')}"}

        patients = result.get('rows', [])

        # 病理号形如 ..._C1_P1；若用 endswith("_C1_P1") 会误匹配 ..._C1_P10、..._C1_P100
        try:
            path_re = re.compile(rf"_C{re.escape(str(category))}_P{re.escape(str(case))}$")
        except re.error:
            path_re = None
        matched_patient = None

        for patient in patients:
            pathology_number = patient.get('pathologyNumber', '') or ''
            if path_re and path_re.search(pathology_number):
                matched_patient = patient
                break

        if not matched_patient:
            # 患者不存在，返回提示信息（不是错误，因为可能是新标注的数据）
            return {
                'success': False,
                'message': f'未找到匹配的患者 (C{category}_P{case})，可能需要重新索引数据集'
            }

        # 更新标注状态：必须用带 @PermissionCheck 的接口（apiKey），普通 PUT /patient/patient 需登录会 401
        patient_id = matched_patient['id']
        update_url = f"{base_url}/patient/patient/api/annotationState"
        update_params = {'apiKey': api_key}
        update_data = {
            'id': patient_id,
            'annotationState': '1',
        }

        update_response = requests.put(update_url, params=update_params, json=update_data, timeout=10)

        if update_response.status_code == 200:
            update_result = update_response.json()
            if update_result.get('code') == 200:
                return {
                    'success': True,
                    'message': f"已更新患者 {matched_patient['pathologyNumber']} 的标注状态"
                }
            else:
                return {
                    'success': False,
                    'message': f"更新失败: {update_result.get('msg')}"
                }
        else:
            return {
                'success': False,
                'message': f"更新失败: HTTP {update_response.status_code}"
            }

    except Exception as e:
        import traceback
        return {
            'success': False,
            'message': f"更新标注状态时发生错误: {str(e)}\n{traceback.format_exc()}"
        }


def _api_annotation_upload_response():
    """POST multipart：file + mask_absolute_path；同步 Java 患者 annotationState。"""
    if not _valid_desktop_token():
        return jsonify(code=403, msg='桌面回写凭据不正确'), 403
    try:
        upload_root = app.config.get("UPLOAD_FOLDER")
        mask_abs = request.form.get("mask_absolute_path") or request.form.get("maskAbsolutePath")
        if not mask_abs:
            return jsonify({"code": 500, "msg": "缺少 mask_absolute_path，无法匹配患者并同步标注状态"}), 200

        parsed = parse_mask_absolute_path(mask_abs, upload_root=upload_root)
        if not parsed:
            return jsonify({
                "code": 500,
                "msg": "mask 路径不在数据根目录下，或不符合 <数据集目录>/<C>/<P>/<模态>/mask/mask_*.png 结构",
                "path": mask_abs,
                "upload_root": upload_root,
            }), 200

        dataset_folder, category, case, modality = parsed
        resolved = resolve_dataset_id_for_backend(dataset_folder)
        if not resolved:
            return jsonify({"code": 500, "msg": f"无法解析数据集目录名: {dataset_folder}"}), 200

        if "file" in request.files and request.files["file"].filename:
            dest = os.path.normpath(mask_abs)
            try:
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                request.files["file"].save(dest)
            except Exception as ex:
                return jsonify({"code": 500, "msg": f"保存上传的 mask 文件失败: {ex}"}), 200

        upd = update_patient_annotation_status(resolved, category, case, modality)
        if upd.get("success"):
            return jsonify({"code": 200, "msg": upd.get("message", "ok"), "data": upd}), 200
        return jsonify({"code": 500, "msg": upd.get("message", "同步标注状态失败"), "data": upd}), 200
    except Exception as e:
        return jsonify({"code": 500, "msg": str(e)}), 200


@annotation_api_bp.route("/upload", methods=["POST"])
def api_annotation_upload():
    return _api_annotation_upload_response()
