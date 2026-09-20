"""
Phase 10 entrypoint: runs every data quality check, writes a JSON report,
and raises on any hard failure -- this is what the Airflow data_quality_gate
task calls (see orchestration/dags/genomeflow_batch_pipeline.py), sitting
after spark_analytics and before Serving per the DQ gate node in
ARCHITECTURE.md's Processing subgraph.
"""

from __future__ import annotations

import json
import logging

from data_ingestion.config import settings
from data_quality.checks import run_all_checks
from data_quality.models import DataQualityReport

logging.basicConfig(level=settings.log_level, format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")
logger = logging.getLogger("data_quality.run_checks")


def main() -> DataQualityReport:
    checks = run_all_checks()
    report = DataQualityReport(checks=checks)

    report_dir = settings.gold_root.parent / "data_quality_reports"
    report_dir.mkdir(parents=True, exist_ok=True)
    report_path = report_dir / "latest_report.json"
    report_path.write_text(report.model_dump_json(indent=2))

    for c in report.checks:
        log_fn = {"pass": logger.info, "warn": logger.warning, "fail": logger.error}[c.status]
        log_fn("[%s] %s (%s): %s", c.status.upper(), c.check_name, c.source, c.details)

    logger.info("Data quality report written to %s -- overall status: %s",
                report_path, report.overall_status.upper())

    if report.has_hard_failure:
        failures = [c for c in report.checks if c.status == "fail"]
        raise RuntimeError(
            f"Data quality gate FAILED ({len(failures)} hard failure(s)): "
            + "; ".join(f"{c.check_name}/{c.source}: {c.details}" for c in failures)
        )
    return report


if __name__ == "__main__":
    main()
