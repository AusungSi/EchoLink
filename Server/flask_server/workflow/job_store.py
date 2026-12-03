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
    def read(self, path: Path) -> dict[str, Any]:\n        return self.get(path)\n\n    def get(self, path: Path) -> dict[str, Any]: ...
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

    def read(self, path: Path) -> dict[str, Any]:\n        return self.get(path)\n\n    def get(self, path: Path) -> dict[str, Any]:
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

