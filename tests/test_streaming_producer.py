"""Tests for producer-side pure logic (streaming/producer.py) -- no Kafka needed."""

from __future__ import annotations

import random

import pandas as pd

from streaming.producer import build_events_from_dataframe, maybe_corrupt


def test_build_events_from_dataframe_produces_one_event_per_row():
    df = pd.DataFrame([
        {"variation_id": "1", "chromosome": "17", "position_vcf": 100,
         "ref_allele_vcf": "A", "alt_allele_vcf": "G", "clinical_significance": "Pathogenic"},
        {"variation_id": "2", "chromosome": "13", "position_vcf": 200,
         "ref_allele_vcf": "C", "alt_allele_vcf": "T", "clinical_significance": "Benign"},
    ])
    events = build_events_from_dataframe(df)
    assert len(events) == 2
    assert {e["payload"]["variation_id"] for e in events} == {"1", "2"}


def test_maybe_corrupt_is_a_noop_at_zero_rate():
    event = {"payload": {"variation_id": "1", "chromosome": "17"}}
    rng = random.Random(0)
    result = maybe_corrupt(event, corruption_rate=0.0, rng=rng)
    assert result == event


def test_maybe_corrupt_nulls_a_required_field_at_full_rate():
    event = {"payload": {"variation_id": "1", "chromosome": "17", "position_vcf": 5, "clinical_significance": "Benign"}}
    rng = random.Random(0)
    result = maybe_corrupt(event, corruption_rate=1.0, rng=rng)
    assert any(v is None for v in result["payload"].values())
    # original event object must not be mutated
    assert all(v is not None for v in event["payload"].values())
