"""Tests for streaming/dlq.py's pure record-building logic."""

from __future__ import annotations

from streaming.dlq import build_dlq_record


def test_build_dlq_record_wraps_original_event_with_reason():
    event = {"event_id": "abc", "payload": {"variation_id": "1"}}
    record = build_dlq_record(event, reason="missing required field: clinical_significance")

    assert record["original_event"] == event
    assert record["error_reason"] == "missing required field: clinical_significance"
    assert "failed_at_utc" in record
