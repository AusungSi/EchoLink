"""Execution boundary for workflow workers."""
from __future__ import annotations

from concurrent.futures import Executor, Future
from typing import Callable, Any


class WorkflowExecutor:
    def __init__(self, executor: Executor):
        self.executor = executor

    def submit(self, fn: Callable[..., Any], *args, **kwargs) -> Future:
        return self.executor.submit(fn, *args, **kwargs)
