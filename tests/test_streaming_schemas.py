"""Tests for the Kafka-free event schema logic (streaming/schemas.py)."""

from __future__ import annotations

from streaming.schemas import SCHEMA_VERSION, build_variant_event, validate_event


def _sample_record():
    return {
        "variation_id": "12345",
        "gene_symbol": "TP53",
        "chromosome": "17",
        "position_vcf": 7676154,
        "ref_allele_vcf": "C",
        "alt_allele_vcf": "T",
        "clinical_significance": "Pathogenic",
        "review_status": "reviewed",
        "reference_build": "GRCh38",
    }


def test_build_variant_event_has_required_envelope_fields():
    event = build_variant_event(_sample_record())

    assert event["schema_version"] == SCHEMA_VERSION
    assert event["event_type"] == "clinvar_variant_upsert"
    assert "event_id" in event and "emitted_at" in event
    assert event["payload"]["variation_id"] == "12345"


def test_validate_event_passes_for_well_formed_event():
    event = build_variant_event(_sample_record())
    assert validate_event(event) == []


def test_validate_event_catches_missing_envelope_field():
    event = build_variant_event(_sample_record())
    del event["schema_version"]
    problems = validate_event(event)
    assert any("schema_version" in p for p in problems)


def test_validate_event_catches_missing_payload_field():
    event = build_variant_event(_sample_record())
    event["payload"]["clinical_significance"] = None
    problems = validate_event(event)
    assert any("clinical_significance" in p for p in problems)


def test_validate_event_catches_wrong_schema_version():
    event = build_variant_event(_sample_record())
    event["schema_version"] = "9.9"
    problems = validate_event(event)
    assert any("unsupported schema_version" in p for p in problems)
