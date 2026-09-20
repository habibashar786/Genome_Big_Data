"""
Pydantic models for GenomeFlow's Phase 10 data quality framework.

Deliberately pydantic-only (no Great Expectations/Deequ) -- consistent with
the rest of the project (data_ingestion/config.py, structured logging) and
appropriately scoped for dev-tier volume (see ARCHITECTURE.md's decision
table: depth over breadth).
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel

Status = Literal["pass", "warn", "fail"]


class CheckResult(BaseModel):
    check_name: str
    status: Status
    details: str
    actual_value: float | int | None = None
    threshold: float | int | None = None
    source: str | None = None


class DataQualityReport(BaseModel):
    checks: list[CheckResult]

    @property
    def overall_status(self) -> Status:
        statuses = {c.status for c in self.checks}
        if "fail" in statuses:
            return "fail"
        if "warn" in statuses:
            return "warn"
        return "pass"

    @property
    def has_hard_failure(self) -> bool:
        return self.overall_status == "fail"
