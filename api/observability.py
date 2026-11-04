"""Minimal, dependency-free API observability primitives for Phase 20."""

from __future__ import annotations

import json
import logging
import re
import time
import uuid
from collections import Counter
from threading import Lock
from typing import Any

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware


class JSONFormatter(logging.Formatter):
    """Render application logs as structured JSON for collection systems."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": self.formatTime(record, self.datefmt),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        for key in ("request_id", "method", "path", "status_code", "duration_ms"):
            if hasattr(record, key):
                payload[key] = getattr(record, key)
        return json.dumps(payload, default=str)


class RequestMetrics:
    """In-process counters and latency summary; reset on process restart."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._requests_total = Counter()
        self._duration_seconds_total = Counter()

    def observe(self, method: str, path: str, status_code: int, duration_seconds: float) -> None:
        key = (method, path, str(status_code))
        with self._lock:
            self._requests_total[key] += 1
            self._duration_seconds_total[key] += duration_seconds

    def render_prometheus(self) -> str:
        lines = [
            "# HELP genomeflow_http_requests_total Total HTTP responses by route and status.",
            "# TYPE genomeflow_http_requests_total counter",
        ]
        with self._lock:
            for (method, path, status), value in sorted(self._requests_total.items()):
                labels = f'method="{method}",path="{path}",status="{status}"'
                lines.append(f"genomeflow_http_requests_total{{{labels}}} {value}")
            lines.extend([
                "# HELP genomeflow_http_request_duration_seconds_total Total HTTP request duration by route and status.",
                "# TYPE genomeflow_http_request_duration_seconds_total counter",
            ])
            for (method, path, status), value in sorted(self._duration_seconds_total.items()):
                labels = f'method="{method}",path="{path}",status="{status}"'
                lines.append(f"genomeflow_http_request_duration_seconds_total{{{labels}}} {value:.6f}")
        return "\n".join(lines) + "\n"


metrics = RequestMetrics()
logger = logging.getLogger("genomeflow_api.request")
_REQUEST_ID_RE = re.compile(r"^[A-Za-z0-9._:-]{1,128}$")


def safe_request_id(value: str | None) -> str:
    """Accept bounded printable IDs and replace unsafe input with a generated ID."""
    if value and _REQUEST_ID_RE.fullmatch(value):
        return value
    return uuid.uuid4().hex


class RequestObservabilityMiddleware(BaseHTTPMiddleware):
    """Adds request IDs, structured logs, and low-cardinality route metrics."""

    async def dispatch(self, request: Request, call_next: Any) -> Response:
        request_id = safe_request_id(request.headers.get("X-Request-ID"))
        request.state.request_id = request_id
        started = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception:
            duration_seconds = time.perf_counter() - started
            route = request.scope.get("route")
            path = getattr(route, "path", "__unmatched__")
            metrics.observe(request.method, path, 500, duration_seconds)
            logger.exception(
                "request_failed",
                extra={
                    "request_id": request_id,
                    "method": request.method,
                    "path": path,
                    "status_code": 500,
                    "duration_ms": round(duration_seconds * 1000, 2),
                },
            )
            raise

        duration_seconds = time.perf_counter() - started
        route = request.scope.get("route")
        path = getattr(route, "path", "__unmatched__")
        metrics.observe(request.method, path, response.status_code, duration_seconds)
        response.headers["X-Request-ID"] = request_id
        logger.info(
            "request_complete",
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": path,
                "status_code": response.status_code,
                "duration_ms": round(duration_seconds * 1000, 2),
            },
        )
        return response
