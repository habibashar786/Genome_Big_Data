"""
Tests for Phase 10 data quality checks. Uses synthetic silver/gold fixtures
under tmp_path rather than real pipeline output, so these run standalone
without requiring Phases 4-9 to have been executed first.
"""

from __future__ import annotations

import json

import pandas as pd
import pytest

from data_quality.checks import (
    check_gene_key_resolution,
    check_reference_build_consistency,
    check_silver_drop_rates,
)
from data_quality.models import CheckResult, DataQualityReport


@pytest.fixture
def dq_settings(tmp_path, monkeypatch):
    """Settings is a frozen dataclass, so its fields can't be mutated
    directly. Instead, swap out the `settings` name inside
    data_quality.checks for a lightweight stand-in with just the
    attributes these checks read."""
    import types

    silver_root = tmp_path / "silver"
    gold_root = tmp_path / "gold"
    silver_root.mkdir()
    gold_root.mkdir()

    fake_settings = types.SimpleNamespace(silver_root=silver_root, gold_root=gold_root)
    monkeypatch.setattr("data_quality.checks.settings", fake_settings)
    return fake_settings


def test_reference_build_consistency_passes_when_all_grch38(dq_settings):
    ensembl_dir = dq_settings.silver_root / "ensembl"
    ensembl_dir.mkdir()
    pd.DataFrame({"reference_build": ["GRCh38"] * 5}).to_parquet(ensembl_dir / "ensembl.parquet")

    results = [r for r in check_reference_build_consistency() if r.source == "ensembl"]
    assert results[0].status == "pass"


def test_reference_build_consistency_fails_on_mismatch(dq_settings):
    ensembl_dir = dq_settings.silver_root / "ensembl"
    ensembl_dir.mkdir()
    pd.DataFrame({"reference_build": ["GRCh38", "GRCh38", "GRCh37"]}).to_parquet(
        ensembl_dir / "ensembl.parquet"
    )

    results = [r for r in check_reference_build_consistency() if r.source == "ensembl"]
    assert results[0].status == "fail"
    assert results[0].actual_value == 1


def test_gene_key_resolution_warns_and_fails_at_thresholds(dq_settings):
    # 10% unresolved -> above FAIL threshold (5%)
    pd.DataFrame({"gene_key": [1, 2, None, None, 5, 6, 7, 8, 9, 10]}).to_parquet(
        dq_settings.gold_root / "fact_variant.parquet"
    )
    results = check_gene_key_resolution()
    variant_result = next(r for r in results if r.source == "gold.fact_variant")
    assert variant_result.status == "fail"


def test_silver_drop_rate_reads_lineage_sidecar(dq_settings):
    source_dir = dq_settings.silver_root / "clinvar"
    source_dir.mkdir()
    lineage = {
        "source_name": "clinvar", "rows_in": 100, "rows_out": 60,
        "rows_after_transform": 65, "rows_dropped_as_duplicates": 5,
    }
    (source_dir / "_lineage.json").write_text(json.dumps(lineage))

    results = check_silver_drop_rates()
    result = next(r for r in results if r.source == "clinvar")
    assert result.status == "fail"  # 40% drop > 25% fail threshold
    assert result.actual_value == 40.0


def test_report_overall_status_is_worst_of_its_checks():
    report = DataQualityReport(checks=[
        CheckResult(check_name="a", status="pass", details="ok"),
        CheckResult(check_name="b", status="warn", details="hmm"),
    ])
    assert report.overall_status == "warn"
    assert report.has_hard_failure is False

    report2 = DataQualityReport(checks=[
        CheckResult(check_name="a", status="pass", details="ok"),
        CheckResult(check_name="b", status="fail", details="bad"),
    ])
    assert report2.overall_status == "fail"
    assert report2.has_hard_failure is True
