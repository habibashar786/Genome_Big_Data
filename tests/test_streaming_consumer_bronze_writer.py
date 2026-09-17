"""Tests for bronze-writer consumer's pure logic -- no Kafka needed."""

from __future__ import annotations

from streaming.consumer_bronze_writer import split_valid_invalid, write_bronze_increment
from streaming.schemas import build_variant_event


def _valid_event(variation_id="1"):
    return build_variant_event({
        "variation_id": variation_id, "chromosome": "17", "position_vcf": 100,
        "ref_allele_vcf": "A", "alt_allele_vcf": "G", "clinical_significance": "Pathogenic",
    })


def test_split_valid_invalid_separates_correctly():
    good = _valid_event("1")
    bad = _valid_event("2")
    bad["payload"]["clinical_significance"] = None

    valid, invalid = split_valid_invalid([good, bad])

    assert valid == [good]
    assert len(invalid) == 1
    assert invalid[0][0] == bad
    assert any("clinical_significance" in p for p in invalid[0][1])


def test_write_bronze_increment_returns_none_for_empty_list():
    assert write_bronze_increment([]) is None


def test_write_bronze_increment_writes_parquet(tmp_path, monkeypatch):
    import streaming.consumer_bronze_writer as mod

    class _StubSettings:
        bronze_root = tmp_path

    monkeypatch.setattr(mod, "settings", _StubSettings())

    events = [_valid_event("1"), _valid_event("2")]
    out_path = write_bronze_increment(events)

    assert out_path is not None
    import pandas as pd
    df = pd.read_parquet(out_path)
    assert len(df) == 2
    assert set(df["variation_id"]) == {"1", "2"}
