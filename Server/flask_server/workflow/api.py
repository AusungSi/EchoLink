"""Authenticated dataset workflow (import, feature extraction, R analysis, files and reports)."""
import hashlib
import io
import json
import os
import re
import threading
import time
import uuid
from pathlib import Path

from flask import Blueprint, current_app, jsonify, request, send_file
from PIL import Image

from flask_server.utils.thread_manage import thread_pool
from .executor import WorkflowExecutor
from .auth import WorkflowError, java_call, require_dataset
from .catalog import CASE_KEY, dataset_folder, decimal_id, image_catalog, under, validate_image, write_atomic
from .catalog_service import list_public_images
from .workers import analysis, export_dataset, extraction, report
from .contracts import JOB_KINDS, JOB_STATES
from .job_store import FileJobStore, JobStoreConflict
from flask_server.utils.observability import elapsed_ms, log_event, request_id

workflow_bp = Blueprint('workflow', __name__, url_prefix='/workflow')
_import_lock = threading.Lock()
_jobs_lock = threading.RLock()
_active = set()


job_store = FileJobStore(lock=_jobs_lock, active=_active)
executor = WorkflowExecutor(thread_pool)


def _cleanup_retention_seconds():
    raw = current_app.config.get('config', {}).get('WORKFLOW_JOB_RETENTION_SECONDS', 7 * 24 * 3600)
    try:
        return max(3600, min(float(raw), 90 * 24 * 3600))
    except (TypeError, ValueError):
        return 7 * 24 * 3600


def read_job(path):
    try:
        return job_store.get(path)
    except FileNotFoundError as exc:
        raise WorkflowError('任务不存在', 404) from exc


def _write_job(path, job):
    job_store.update(path, job)


@workflow_bp.errorhandler(WorkflowError)
def domain_error(error):
    return jsonify(code=error.status, msg=str(error)), error.status


@workflow_bp.errorhandler(ValueError)
def invalid_input(error):
    return jsonify(code=400, msg=str(error)), 400


def ok(data, status=200):
    return jsonify(code=200, data=data), status


def context(dataset_id):
    dataset = require_dataset(dataset_id)
    options = dataset.get('taskConfig') or {}
    class_names = {format(int(decimal_id(c['id'])), 'X'): str(c.get('name') or c['id'])
                   for c in (options.get('classes') or []) if c.get('id')}
    folder = dataset_folder(current_app.config['UPLOAD_FOLDER'], dataset_id)
    return folder, class_names


@workflow_bp.get('/datasets/<dataset_id>/images')
def list_images(dataset_id):
    folder, classes = context(dataset_id)
    return ok(list_public_images(folder, dataset_id, classes))


def _register_image(dataset_id, row):
    image = row.get('_image')
    if image is None or not image.is_file():
        return None
    digest = hashlib.sha256()
    with image.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    width = height = None
    try:
        with Image.open(image) as opened:
            width, height = opened.size
    except Exception:
        pass
    mask = row.get('_mask')
    payload = {
        'dataSet': str(dataset_id),
        'patientId': None,
        'caseIndex': row['case_index'],
        'modality': row['modality'],
        'fileName': row['filename'],
        'relativePath': row['relative_path'],
        'fileHash': digest.hexdigest(),
        'maskPath': mask.relative_to(Path(image).parents[3]).as_posix() if mask else None,
        'annotationState': '1' if mask else '0',
        'width': width,
        'height': height,
        'depth': 1,
    }
    patient = java_call('POST', '/patient/patient/workflowCase', json={
        'dataSet': str(dataset_id), 'caseIndex': row['case_index'],
    }).get('data')
    payload['patientId'] = patient
    return java_call('POST', '/patient/image/workflowImage', json=payload).get('data')


@workflow_bp.post('/datasets/<dataset_id>/index')
def rebuild_index(dataset_id):
    folder, classes = context(dataset_id)
    rows = image_catalog(folder, dataset_id, classes)
    registered = 0
    for row in rows.values():
        _register_image(dataset_id, row)
        registered += 1
    return ok({'registered': registered, 'images': len(rows)})


@workflow_bp.post('/datasets/<dataset_id>/import')
def import_images(dataset_id):
    # `datasetId` and class IDs are decimal strings; disk directories use uppercase hex.
    folder, classes = context(dataset_id)
    class_key = format(int(decimal_id(request.form.get('class_id'))), 'X')
    case = request.form.get('case_index', '')
    modality = request.form.get('modality', '').strip().upper()
    if class_key not in classes or not CASE_KEY.fullmatch(case) or modality not in {'US', 'CEUS', 'PARA'}:
        raise WorkflowError('请选择数据集类别，提供有效案例编号和模态')
    files = request.files.getlist('files')
    if not 1 <= len(files) <= 20 or (request.content_length or 0) > 80_000_000:
        raise WorkflowError('单次限 1–20 张图，合计不超过 80 MB', 413)
    blobs = [validate_image(file, 16_000_000) for file in files]
    target = under(folder, folder / class_key / case / modality)
    if target != folder / class_key / case / modality:
        raise WorkflowError('导入目标不能是链接')
    with _import_lock:
        for cl in classes:
            if cl != class_key and (folder / cl / case).exists():
                raise WorkflowError('同一个数据集内，案例不能同时属于两个类别', 409)
        patient_id = java_call('POST', '/patient/patient/workflowCase', json={
            'dataSet': dataset_id, 'caseIndex': case,
        }).get('data')
        if not patient_id:
            raise WorkflowError('业务服务未返回案例 ID', 502)
        target.mkdir(parents=True, exist_ok=True)
        existing = {path.name: path for path in target.iterdir() if path.is_file()}
        saved = []
        for ext, payload in blobs:
            prefix = 0
            while any(name.startswith(f'image_{prefix}.') for name in existing):
                prefix += 1
            dest = target / f'image_{prefix}{ext}'
            write_atomic(dest, payload)
            existing[dest.name] = dest
            saved.append(dest.relative_to(folder).as_posix())
        # Register the imported files immediately.  The explicit index endpoint
        # remains available for old folders and files copied outside this API.
        for relative in saved:
            image_path = folder / relative
            row = {
                'case_index': case, 'modality': modality, 'filename': image_path.name,
                'relative_path': relative, '_image': image_path, '_mask': None,
            }
            _register_image(dataset_id, row)
    return ok({'patient_id': str(patient_id), 'imported': saved, 'index_required': False}, 201)


def job_root(dataset_id):
    temp = Path(current_app.config['config']['TEMP_FOLDER']).resolve() / 'workflow'
    return under(temp, temp / decimal_id(dataset_id))


def _check_job_id(job_id):
    if not re.fullmatch(r'[0-9a-f]{32}', str(job_id or '')):
        raise WorkflowError('任务不存在', 404)
    return job_id


def _state_path(dataset_id, job_id):
    root = job_root(dataset_id)
    return under(root, root / _check_job_id(job_id) / 'job.json')


def cancel_job(path):
    try:
        return job_store.request_cancel(path)
    except FileNotFoundError as exc:
        raise WorkflowError('任务不存在', 404) from exc



def _run(path, job, work):
    started = time.perf_counter()

    def patch(**values):
        with _jobs_lock:
            job.update(values)
            _write_job(path, job)

    def progress(value):
        patch(progress=value)
        if value in (1, 25, 50, 75, 100):
            log_event('workflow.progress', job_id=job.get('id'), dataset_id=job.get('dataset_id'),
                      kind=job.get('kind'), progress=value)

    log_event('workflow.started', job_id=job.get('id'), dataset_id=job.get('dataset_id'),
              kind=job.get('kind'), method=job.get('method'), request_id=job.get('request_id'))
    try:
        patch(status='running', progress=1, started_at=time.time())
        if job.get('cancel_requested'):
            patch(status='cancelled', error='任务已取消', finished_at=time.time(),
                  duration_ms=elapsed_ms(started))
            return
        files = work(path.parent, progress)
        duration = elapsed_ms(started)
        if job.get('cancel_requested'):
            patch(status='cancelled', error='任务已取消', finished_at=time.time(), duration_ms=duration)
            log_event('workflow.cancelled', job_id=job.get('id'), dataset_id=job.get('dataset_id'),
                      duration_ms=duration)
        else:
            patch(status='completed', progress=100, artifacts=files, finished_at=time.time(),
                  duration_ms=duration)
            log_event('workflow.completed', job_id=job.get('id'), dataset_id=job.get('dataset_id'),
                      kind=job.get('kind'), duration_ms=duration, artifact_count=len(files or []))
    except Exception as exc:
        duration = elapsed_ms(started)
        patch(status='failed', error=str(exc)[:1200], finished_at=time.time(), duration_ms=duration)
        log_event('workflow.failed', job_id=job.get('id'), dataset_id=job.get('dataset_id'),
                  kind=job.get('kind'), duration_ms=duration, error=str(exc)[:300])
    finally:
        with _jobs_lock:
            _active.discard(path)


def _source(dataset_id, job_id, kind, name):
    path = _state_path(dataset_id, job_id)
    job = read_job(path)
    if job['status'] != 'completed' or job['kind'] != kind or name not in job['artifacts']:
        raise WorkflowError('请选择已完成且有结果的上游任务', 409)
    return under(path.parent, path.parent / name)


def _selected(catalog, ids, needs_mask):
    if (not isinstance(ids, list) or not 1 <= len(ids) <= 150 or
            any(not isinstance(x, str) or x not in catalog for x in ids) or len(set(ids)) != len(ids)):
        raise WorkflowError('请选择 1–150 张不同的当前数据集图像')
    rows = [catalog[i] for i in ids]
    if needs_mask and any(not r['has_mask'] for r in rows):
        raise WorkflowError('所选影像中有图像尚未保存掩膜')
    return rows


@workflow_bp.get('/datasets/<dataset_id>/jobs')
def list_jobs(dataset_id):
    require_dataset(dataset_id)
    root = job_root(dataset_id)
    removed = job_store.cleanup(root, _cleanup_retention_seconds())
    if removed:
        log_event('workflow.cleanup', dataset_id=dataset_id, removed=removed)
    results = [read_job(path) for path in root.glob('*/job.json') if path.resolve().is_relative_to(root)]
    return ok(sorted(results, key=lambda item: item['created_at'], reverse=True)[:100])


@workflow_bp.post('/datasets/<dataset_id>/jobs')
def submit(dataset_id):
    folder, classes = context(dataset_id)
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        raise WorkflowError('请求参数必须为对象')
    kind = body.get('kind')
    method = body.get('method')
    if kind not in JOB_KINDS:
        raise WorkflowError('不支持的任务类型')
    config = current_app.config['config'].copy()
    if kind in ('extraction', 'export'):
        rows = _selected(image_catalog(folder, dataset_id, classes), body.get('image_ids'), kind == 'extraction')
        image_count = len(rows)
        if kind == 'extraction':
            if method not in ('basic', 'radiomics'):
                raise WorkflowError('请选择基础特征或 PyRadiomics')
            work = lambda out, progress: extraction(out, dataset_id, rows, method, config, progress)
        else:
            work = lambda out, progress: export_dataset(out, rows, progress)
    elif kind == 'analysis':
        image_count = None
        features = _source(dataset_id, body.get('source_job'), 'extraction', 'features.csv')
        work = lambda out, progress: analysis(out, features, config, progress)
    elif kind == 'report':
        stats = _source(dataset_id, body.get('source_job'), 'analysis', 'statistics.csv')
        title = str(body.get('title') or 'EchoLink 统计分析报告').strip()[:120]
        notes = str(body.get('notes') or '')[:4000]
        work = lambda out, progress: report(out, stats, title, notes)
    image_count = locals().get('image_count')
    uid = uuid.uuid4().hex
    path = _state_path(dataset_id, uid)
    job = {'id': uid, 'dataset_id': dataset_id, 'kind': kind, 'method': method or '',
           'source_job': body.get('source_job'), 'progress': 0, 'status': 'queued', 'artifacts': [],
           'error': '', 'created_at': time.time(), 'request_id': request_id(), 'image_count': image_count}
    with _jobs_lock:
        try:
            job_store.create(path, job)
        except JobStoreConflict as exc:
            raise WorkflowError(str(exc), 409) from exc
        _active.add(path)
        try:
            executor.submit(_run, path, job.copy(), work)
        except RuntimeError:
            _active.discard(path)
            raise WorkflowError('任务执行器不可用，请重启服务后重试', 503)
    log_event('workflow.queued', job_id=uid, dataset_id=dataset_id, kind=kind, method=method or '', image_count=job.get('image_count'))
    return ok(job, 202)


@workflow_bp.post('/datasets/<dataset_id>/jobs/<job_id>/cancel')
def cancel(dataset_id, job_id):
    require_dataset(dataset_id)
    path = _state_path(dataset_id, job_id)
    job = job_store.read(path)
    job['cancel_requested'] = True
    job_store.update(path, job)
    return ok(cancel_job(path))


@workflow_bp.get('/datasets/<dataset_id>/jobs/<job_id>/files/<name>')
def artifact(dataset_id, job_id, name):
    require_dataset(dataset_id)
    path = _state_path(dataset_id, job_id)
    job = job_store.read(path)
    if job['status'] != 'completed' or name not in job['artifacts']:
        raise WorkflowError('结果不存在', 404)
    result = under(path.parent, path.parent / name)
    if not result.is_file():
        raise WorkflowError('结果文件已移除', 404)
    if request.args.get('preview') == '1':
        if result.suffix == '.csv':
            with result.open(encoding='utf-8-sig') as stream:
                return ok(stream.read(12000))
        if result.suffix == '.png':
            return send_file(result, mimetype='image/png', max_age=0)
        raise WorkflowError('此类文件只能下载', 400)
    return send_file(result, as_attachment=True, download_name=name, max_age=0)


@workflow_bp.get('/datasets/<dataset_id>/jobs/<job_id>/retry')
def retry(dataset_id, job_id):
    # Retry is explicit and creates a fresh task, avoiding mutation of completed artifacts.
    require_dataset(dataset_id)
    old = job_store.read(_state_path(dataset_id, job_id))
    if old['status'] != 'failed':
        raise WorkflowError('只有失败任务可以重试', 409)
    return ok({'retry_of': old['id'], 'message': '请使用原任务参数重新提交'}, 202)


