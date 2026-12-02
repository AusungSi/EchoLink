"""Authenticated dataset workflow (import, feature extraction, R analysis, files and reports)."""
import json
import os
import re
import threading
import time
import uuid
from pathlib import Path

from flask import Blueprint, current_app, jsonify, request, send_file

from flask_server.utils.thread_manage import thread_pool
from .auth import WorkflowError, java_call, require_dataset
from .catalog import CASE_KEY, dataset_folder, decimal_id, image_catalog, public_row, under, validate_image, write_atomic
from .workers import analysis, export_dataset, extraction, report
from .contracts import JOB_KINDS, JOB_STATES

workflow_bp = Blueprint('workflow', __name__, url_prefix='/workflow')
_import_lock = threading.Lock()
_jobs_lock = threading.RLock()
_active = set()


class JobConflict(Exception):
    pass


class FileJobStore:
    """File-backed job store used by the current single-process worker.

    Keeping this seam explicit lets the next phase replace it with Redis or a
    database without changing the HTTP handlers.
    """
    def create(self, path, job):
        if path.exists():
            raise JobConflict('任务 ID 已存在')
        _write_job(path, job)

    def read(self, path):
        return read_job(path)

    def update(self, path, job):
        _write_job(path, job)


job_store = FileJobStore()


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
    return ok([public_row(r) for r in image_catalog(folder, dataset_id, classes).values()])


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
    return ok({'patient_id': str(patient_id), 'imported': saved, 'index_required': True}, 201)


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


def read_job(path):
    with _jobs_lock:
        if not path.is_file():
            raise WorkflowError('任务不存在', 404)
        job = json.loads(path.read_text(encoding='utf-8'))
        if job['status'] in {'queued', 'running'} and path not in _active:
            job['status'] = 'failed'
            job['error'] = '上次服务中断；请重新提交任务'
            _write_job(path, job)
        return job


def _write_job(path, job):
    write_atomic(path, json.dumps(job, ensure_ascii=False, allow_nan=False).encode('utf-8'))


def cancel_job(path):
    with _jobs_lock:
        if not path.is_file():
            raise WorkflowError('任务不存在', 404)
        job = json.loads(path.read_text(encoding='utf-8'))
        if job['status'] in {'completed', 'failed', 'cancelled'}:
            return job
        job['status'] = 'cancelled'
        job['cancelled_at'] = time.time()
        job['error'] = '任务已取消'
        _write_job(path, job)
        return job


def _run(path, job, work):
    def patch(**values):
        with _jobs_lock:
            job.update(values)
            _write_job(path, job)
    try:
        patch(status='running', progress=1)
        if job.get('cancel_requested'):
            patch(status='cancelled', error='任务已取消', finished_at=time.time())
            return
        files = work(path.parent, lambda value: patch(progress=value))
        if job.get('cancel_requested'):
            patch(status='cancelled', error='任务已取消', finished_at=time.time())
        else:
            patch(status='completed', progress=100, artifacts=files, finished_at=time.time())
    except Exception as exc:
        patch(status='failed', error=str(exc)[:1200], finished_at=time.time())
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
        if kind == 'extraction':
            if method not in ('basic', 'radiomics'):
                raise WorkflowError('请选择基础特征或 PyRadiomics')
            work = lambda out, progress: extraction(out, dataset_id, rows, method, config, progress)
        else:
            work = lambda out, progress: export_dataset(out, rows, progress)
    elif kind == 'analysis':
        features = _source(dataset_id, body.get('source_job'), 'extraction', 'features.csv')
        work = lambda out, progress: analysis(out, features, config, progress)
    elif kind == 'report':
        stats = _source(dataset_id, body.get('source_job'), 'analysis', 'statistics.csv')
        title = str(body.get('title') or 'EchoLink 统计分析报告').strip()[:120]
        notes = str(body.get('notes') or '')[:4000]
        work = lambda out, progress: report(out, stats, title, notes)
    uid = uuid.uuid4().hex
    path = _state_path(dataset_id, uid)
    job = {'id': uid, 'dataset_id': dataset_id, 'kind': kind, 'method': method or '',
           'source_job': body.get('source_job'), 'progress': 0, 'status': 'queued', 'artifacts': [],
           'error': '', 'created_at': time.time()}
    with _jobs_lock:
        job_store.create(path, job)
        _active.add(path)
        try:
            thread_pool.submit(_run, path, job.copy(), work)
        except RuntimeError:
            _active.discard(path)
            raise WorkflowError('任务执行器不可用，请重启服务后重试', 503)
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


