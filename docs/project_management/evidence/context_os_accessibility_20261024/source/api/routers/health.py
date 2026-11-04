"""
Health & Version Router — Phase 14.
"""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter

from api.config import api_settings
from api.schemas import HealthResponse

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthResponse)
def get_health() -> HealthResponse:
    """Returns application health status, version, and server timestamp."""
    return HealthResponse(
        status="healthy",
        app_name=api_settings.app_name,
        version=api_settings.app_version,
        timestamp_utc=datetime.now(timezone.utc).isoformat(),
    )


@router.get("/version")
def get_version() -> dict[str, str]:
    """Returns application semantic version."""
    return {"version": api_settings.app_version, "name": api_settings.app_name}
