"""Small structured logging helpers shared by HTTP requests and background jobs."""
from __future__ import annotations

import logging
import re
import time
import uuid
from contextvars import ContextVar

from flask import g, has_request_context, request

_REQUEST_ID = ContextVar("echolink_request_id", default="-")
_SAFE_ID = re.compile(r"^[A-Za-z0-9._:-]{1,96}$")
logger = logging.getLogger("echolink.workflow")


def new_request_id() -> str:
    candidate = request.headers.get("X-Request-ID", "") if has_request_context() else ""
    value = candidate if _SAFE_ID.fullmatch(candidate or "") else uuid.uuid4().hex
    _REQUEST_ID.set(value)
    if has_request_context():
        g.request_id = value
    return value


def request_id() -> str:
    if has_request_context():
        return str(getattr(g, "request_id", None) or new_request_id())
    return str(_REQUEST_ID.get())


def log_event(event: str, **fields) -> None:
    """Log bounded key/value context without headers, tokens or patient payloads."""
    safe = {"event": event, "request_id": request_id()}
    for key, value in fields.items():
        if key.lower() in {"authorization", "token", "api_key", "password", "secret"}:
            continue
        if value is None:
            continue
        text = str(value)
        safe[key] = text[:500] if len(text) > 500 else value
    logger.info("%s", " ".join(f"{key}={value!r}" for key, value in safe.items()))


def elapsed_ms(start: float) -> int:
    return max(0, int((time.perf_counter() - start) * 1000))
