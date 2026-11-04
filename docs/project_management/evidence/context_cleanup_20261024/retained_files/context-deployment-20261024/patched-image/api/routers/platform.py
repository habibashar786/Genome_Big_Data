"""Live local-platform connectivity used by the React operations view."""

from __future__ import annotations

import socket
from concurrent.futures import ThreadPoolExecutor
from time import perf_counter
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from fastapi import APIRouter

router = APIRouter(prefix="/platform", tags=["Platform Operations"])

HTTP_SERVICES = {
    "airflow": ("http://airflow-webserver:8080/api/v2/monitor/health", "http://localhost:8080"),
    "mlflow": ("http://mlflow:5000/health", "http://localhost:5000"),
    "prometheus": ("http://prometheus:9090/-/healthy", "http://localhost:9090"),
    "grafana": ("http://grafana:3000/api/health", "http://localhost:3001"),
}

TCP_SERVICES = {
    "postgres": ("postgres", 5432),
    "kafka": ("kafka", 9092),
}


def _http_check(name: str, internal_url: str, public_url: str) -> dict:
    started = perf_counter()
    try:
        if urlparse(internal_url).scheme not in {"http", "https"}:
            raise ValueError("platform health checks permit HTTP(S) URLs only")
        request = Request(internal_url, headers={"User-Agent": "GenomeFlow-health/1.0"})
        # The parsed scheme is allow-listed immediately above.
        with urlopen(request, timeout=2) as response:  # nosec B310
            healthy = 200 <= response.status < 400
        error = None
    except (OSError, ValueError) as exc:  # Report partial outages without failing the endpoint.
        healthy = False
        error = type(exc).__name__
    return {
        "name": name,
        "status": "healthy" if healthy else "unavailable",
        "latency_ms": round((perf_counter() - started) * 1000),
        "url": public_url,
        "error": error,
    }


def _tcp_check(name: str, host: str, port: int) -> dict:
    started = perf_counter()
    try:
        with socket.create_connection((host, port), timeout=2):
            healthy = True
        error = None
    except OSError as exc:
        healthy = False
        error = type(exc).__name__
    return {
        "name": name,
        "status": "healthy" if healthy else "unavailable",
        "latency_ms": round((perf_counter() - started) * 1000),
        "url": None,
        "error": error,
    }


@router.get("/status")
def platform_status() -> dict:
    """Return bounded connectivity checks; it does not expose credentials."""
    jobs = []
    with ThreadPoolExecutor(max_workers=6) as executor:
        for name, (internal_url, public_url) in HTTP_SERVICES.items():
            jobs.append(executor.submit(_http_check, name, internal_url, public_url))
        for name, (host, port) in TCP_SERVICES.items():
            jobs.append(executor.submit(_tcp_check, name, host, port))
        services = [job.result() for job in jobs]

    services.insert(0, {"name": "api", "status": "healthy", "latency_ms": 0, "url": "http://localhost:8000/docs", "error": None})
    healthy = sum(service["status"] == "healthy" for service in services)
    return {
        "status": "healthy" if healthy == len(services) else "degraded",
        "healthy_services": healthy,
        "total_services": len(services),
        "services": services,
        "roadmap": {"completed": 21, "total": 24, "next_phase": 22},
        "verification": {
            "status": "unavailable",
            "python_tests": None,
            "airflow_dags": None,
            "known_vulnerabilities": None,
            "limitations": "Connectivity checks do not execute tests or vulnerability scans. Consult dated verification evidence.",
        },
    }
