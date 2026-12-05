"""Persistent job storage boundary for the workflow service."""
from __future__ import annotations

import json
import threading
import time
from pathlib import Path
from typing import Any, Protocol

from .catalog import write_atomic


class JobStore(Protocol):
    def create(self, path: Path, job: dict[str, Any]) -> None: ...
    def read(self, path: Path) -> dict[str, Any]:
        return self.get(path)

    def get(self, path: Path) -> dict[str, Any]: ...
    def update(self, path: Path, job: dict[str, Any]) -> None: ...


class JobStoreConflict(Exception):
    pass


class FileJobStore:
    """Atomic JSON job storage for the single-process development worker."""

    def __init__(self, lock: threading.RLock | None = None, active: set[Path] | None = None):
        self.lock = lock or threading.RLock()
        self.active = active if active is not None else set()

    def create(self, path: Path, job: dict[str, Any]) -> None:
        with self.lock:
            if path.exists():
                raise JobStoreConflict('任务 ID 已存在')
            write_atomic(path, json.dumps(job, ensure_ascii=False, allow_nan=False).encode('utf-8'))

    def read(self, path: Path) -> dict[str, Any]:
        return self.get(path)

    def get(self, path: Path) -> dict[str, Any]:
        with self.lock:
            if not path.is_file():
                raise FileNotFoundError(path)
            job = json.loads(path.read_text(encoding='utf-8'))
            if job.get('status') in {'queued', 'running'} and path not in self.active:
                job.update(status='failed', error='上次服务中断；请重新提交任务', finished_at=time.time())
                self.update(path, job)
            return job

    def update(self, path: Path, job: dict[str, Any]) -> None:
        with self.lock:
            write_atomic(path, json.dumps(job, ensure_ascii=False, allow_nan=False).encode('utf-8'))

    def cleanup(self, root: Path, retention_seconds: float, now: float | None = None) -> int:
        """Delete old terminal job directories, keeping active/unfinished jobs."""
        root = Path(root).resolve()
        if retention_seconds <= 0 or not root.is_dir():
            return 0
        cutoff = (now if now is not None else time.time()) - retention_seconds
        removed = 0
        with self.lock:
            for job_file in root.glob('*/job.json'):
                try:
                    job_path = job_file.resolve()
                    if not job_path.is_relative_to(root) or job_path.parent in self.active:
                        continue
                    job = json.loads(job_path.read_text(encoding='utf-8'))
                    if job.get('status') not in {'completed', 'failed', 'cancelled'}:
                        continue
                    finished = float(job.get('finished_at') or job.get('created_at') or 0)
                    if finished > cutoff:
                        continue
                    for child in sorted(job_path.parent.rglob('*'), reverse=True):
                        if child.is_file() or child.is_symlink():
                            child.unlink(missing_ok=True)
                        elif child.is_dir():
                            child.rmdir()
                    job_path.parent.rmdir()
                    removed += 1
                except (OSError, ValueError, TypeError, json.JSONDecodeError):
                    # Cleanup is best-effort and must never break a user request.
                    continue
        return removed

    def request_cancel(self, path: Path) -> dict[str, Any]:
        with self.lock:
            if not path.is_file():
                raise FileNotFoundError(path)
            # Cancellation is a user action and must win over orphan recovery.
            job = json.loads(path.read_text(encoding='utf-8'))
            if job.get('status') not in {'completed', 'failed', 'cancelled'}:
                job.update(cancel_requested=True, status='cancelled', cancelled_at=time.time(), error='任务已取消')
                self.update(path, job)
            return job

