"""
Event schema for ClinVar variant streaming events -- the pure, Kafka-free
part of Phase 8. Kept separate from producer.py/consumer_*.py so the schema
and validation logic can be unit-tested without a running broker.

Schema strategy: a plain JSON envelope with an explicit `schema_version`
field, not a formal registry (Confluent Schema Registry + Avro). That's a
deliberate scope decision for this project's size -- a schema registry earns
its complexity when multiple independent teams/services produce and consume
the same topic and need enforced compatibility checking. Here, one producer
and two consumers are all defined in this same repository, so a
`schema_version` field plus this module being the single source of truth for
what that version means is sufficient. Documented as a simplification, not
an oversight -- a real multi-team deployment would replace this with Avro +
Schema Registry without changing the envelope shape much.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

SCHEMA_VERSION = "1.0"
EVENT_TYPE_VARIANT_UPSERT = "clinvar_variant_upsert"

# The fields fact_variant (Phase 6) actually needs. A payload missing any of
# these is not just "incomplete" -- it's unusable downstream, so it's a hard
# validation failure, not a warning.
REQUIRED_PAYLOAD_FIELDS = (
    "variation_id", "chromosome", "position_vcf",
    "ref_allele_vcf", "alt_allele_vcf", "clinical_significance",
)


def build_variant_event(record: dict[str, Any]) -> dict[str, Any]:
    """One ClinVar row -> one event envelope. `record` is expected to look
    like a row from ClinVar silver data (see data_ingestion/clinvar_ingestor.py)."""
    return {
        "event_id": str(uuid.uuid4()),
        "event_type": EVENT_TYPE_VARIANT_UPSERT,
        "schema_version": SCHEMA_VERSION,
        "emitted_at": datetime.now(timezone.utc).isoformat(),
        "payload": {
            "variation_id": record.get("variation_id"),
            "gene_symbol": record.get("gene_symbol"),
            "chromosome": record.get("chromosome"),
            "position_vcf": record.get("position_vcf"),
            "ref_allele_vcf": record.get("ref_allele_vcf"),
            "alt_allele_vcf": record.get("alt_allele_vcf"),
            "clinical_significance": record.get("clinical_significance"),
            "review_status": record.get("review_status"),
            "reference_build": record.get("reference_build"),
        },
    }


def validate_event(event: dict[str, Any]) -> list[str]:
    """Returns a list of validation problems (empty list = valid). Returning
    problems instead of raising lets both the producer (pre-send check, for
    the corruption-injection demo) and the consumer (post-receive check, for
    real-world malformed messages) share this exact logic."""
    problems: list[str] = []

    for envelope_field in ("event_id", "event_type", "schema_version", "emitted_at", "payload"):
        if envelope_field not in event or event[envelope_field] is None:
            problems.append(f"missing envelope field: {envelope_field}")

    if event.get("schema_version") not in (None, SCHEMA_VERSION):
        problems.append(f"unsupported schema_version: {event.get('schema_version')!r} (expected {SCHEMA_VERSION})")

    payload = event.get("payload") or {}
    for field in REQUIRED_PAYLOAD_FIELDS:
        if payload.get(field) in (None, ""):
            problems.append(f"missing or empty required payload field: {field}")

    return problems
