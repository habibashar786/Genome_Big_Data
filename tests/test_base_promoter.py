"""
Unit tests for the base bronze -> silver promotion contract.

Uses a small fixture promoter (not a real source) against a temp directory
standing in for the data lake root, so these run offline and don't touch the
real data_lake/ folder.
"""

from __future__ import annotations

import json

import pandas as pd
import pytest

from data_transformation.base_promoter import BaseSilverPromoter


class _StubSettings:
    def __init__(self, root):
        self.bronze_root = root / "bronze"
        self.silver_root = root / "silver"


class _FixturePromoter(BaseSilverPromoter):
    source_name = "fixture_source"
    required_columns = ("id", "value")
    partition_columns = ()
    dedup_subset = ("id",)


def _write_bronze(root, ingestion_date, rows):
    partition_dir = root / "bronze" / "fixture_source" / f"ingestion_date={ingestion_date}"
    partition_dir.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_parquet(partition_dir / "fixture_source.parquet", index=False)


def test_run_raises_when_no_bronze_exists(tmp_path, monkeypatch):
    monkeypatch.setattr(
        "data_transformation.base_promoter.settings", _StubSettings(tmp_path)
    )
    with pytest.raises(FileNotFoundError):
        _FixturePromoter().run()


def test_run_raises_on_missing_required_columns(tmp_path, monkeypatch):
    monkeypatch.setattr(
        "data_transformation.base_promoter.settings", _StubSettings(tmp_path)
    )
    _write_bronze(tmp_path, "2026-01-01", [{"id": 1, "not_value": "x"}])

    with pytest.raises(ValueError, match="missing required columns"):
        _FixturePromoter().run()


def test_run_dedups_and_writes_lineage(tmp_path, monkeypatch):
    monkeypatch.setattr(
        "data_transformation.base_promoter.settings", _StubSettings(tmp_path)
    )
    _write_bronze(
        tmp_path, "2026-01-02",
        [{"id": 1, "value": "a"}, {"id": 1, "value": "a-dupe"}, {"id": 2, "value": "b"}],
    )

    output_path = _FixturePromoter().run()
    df = pd.read_parquet(output_path)
    assert len(df) == 2  # id=1 duplicate dropped

    lineage = json.loads((tmp_path / "silver" / "fixture_source" / "_lineage.json").read_text())
    assert lineage["rows_in"] == 3
    assert lineage["rows_out"] == 2
    assert lineage["rows_dropped_as_duplicates"] == 1


def test_run_picks_latest_ingestion_date_partition(tmp_path, monkeypatch):
    monkeypatch.setattr(
        "data_transformation.base_promoter.settings", _StubSettings(tmp_path)
    )
    _write_bronze(tmp_path, "2026-01-01", [{"id": 1, "value": "old"}])
    _write_bronze(tmp_path, "2026-01-05", [{"id": 1, "value": "new"}])

    output_path = _FixturePromoter().run()
    df = pd.read_parquet(output_path)
    assert df.iloc[0]["value"] == "new"


class _PartitionedFixturePromoter(BaseSilverPromoter):
    """Same as _FixturePromoter but with a real partition column -- the
    idempotency bug below is specific to pyarrow's partitioned dataset
    writer (df.to_parquet(dir, partition_cols=...)), which generates
    uniquely named files per call and never clears prior ones on its own."""
    source_name = "fixture_source"
    required_columns = ("id", "value", "category")
    partition_columns = ("category",)
    dedup_subset = ("id",)


def test_run_is_idempotent_on_partitioned_writes(tmp_path, monkeypatch):
    """Regression test: running the same promoter twice (e.g. two pipeline
    runs on different days) must leave silver reflecting only the latest
    bronze partition, not the latest run appended on top of every prior
    run. Found by running the real pipeline twice end-to-end, where
    fact_variant's row count exactly doubled between runs."""
    monkeypatch.setattr(
        "data_transformation.base_promoter.settings", _StubSettings(tmp_path)
    )
    _write_bronze(
        tmp_path, "2026-01-01",
        [{"id": 1, "value": "a", "category": "x"}, {"id": 2, "value": "b", "category": "y"}],
    )
    _PartitionedFixturePromoter().run()

    _write_bronze(
        tmp_path, "2026-01-02",
        [{"id": 3, "value": "c", "category": "x"}, {"id": 4, "value": "d", "category": "y"}],
    )
    output_path = _PartitionedFixturePromoter().run()

    df = pd.read_parquet(output_path)
    # Must reflect only the second run's 2 rows, not 4 (2 + 2 accumulated).
    assert len(df) == 2
    assert set(df["id"]) == {3, 4}
