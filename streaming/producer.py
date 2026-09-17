"""
ClinVar variant event producer -- simulates the "new/updated submission"
event stream a real integration would get from watching ClinVar's actual
weekly release, by replaying rows from our already-ingested silver data one
event at a time.

`corruption_rate` exists ONLY to make the DLQ path demonstrable end-to-end
without waiting for a real malformed message to show up naturally -- it's a
test/demo knob, explicitly not a production feature, and defaults to 0.0.
"""

from __future__ import annotations

import logging
import random
from typing import Any, Iterable

import pandas as pd

from data_ingestion.config import settings
from streaming.schemas import build_variant_event

logging.basicConfig(level=settings.log_level, format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")
logger = logging.getLogger("clinvar_producer")

# Fields a corruption pass may strip, chosen because they're all in
# REQUIRED_PAYLOAD_FIELDS -- stripping one should always trigger a validation
# failure downstream, proving the check actually works rather than passing
# trivially.
_CORRUPTIBLE_FIELDS = ("variation_id", "chromosome", "position_vcf", "clinical_significance")


def build_events_from_dataframe(df: pd.DataFrame) -> list[dict[str, Any]]:
    return [build_variant_event(row) for row in df.to_dict(orient="records")]


def maybe_corrupt(event: dict[str, Any], corruption_rate: float, rng: random.Random) -> dict[str, Any]:
    """Pure function: with probability `corruption_rate`, null out one
    required payload field. Returns a new dict; never mutates the input."""
    if corruption_rate <= 0 or rng.random() >= corruption_rate:
        return event
    corrupted = {**event, "payload": dict(event["payload"])}
    field_to_corrupt = rng.choice(_CORRUPTIBLE_FIELDS)
    corrupted["payload"][field_to_corrupt] = None
    return corrupted


def _load_silver_clinvar() -> pd.DataFrame:
    path = settings.silver_root / "clinvar"
    if not path.exists():
        raise FileNotFoundError(
            f"No ClinVar silver data at {path}. Run Phases 4-5's ClinVar "
            "ingestor/promoter first -- there's nothing to replay otherwise."
        )
    return pd.read_parquet(path)


def run_producer(corruption_rate: float = 0.0, limit: int | None = None, seed: int = 42) -> None:
    # Imported lazily so schema/producer logic (build_events_from_dataframe,
    # maybe_corrupt) stays importable and unit-testable without kafka-python's
    # broker-dependent bits ever loading.
    from kafka import KafkaProducer

    df = _load_silver_clinvar()
    if limit:
        df = df.head(limit)

    rng = random.Random(seed)
    events = build_events_from_dataframe(df)
    events = [maybe_corrupt(e, corruption_rate, rng) for e in events]

    producer = KafkaProducer(
        bootstrap_servers=settings.kafka_bootstrap_servers,
        value_serializer=lambda v: _json_dumps(v).encode("utf-8"),
    )
    try:
        for event in events:
            producer.send(settings.kafka_variant_topic, value=event)
        producer.flush()
    finally:
        producer.close()

    logger.info(
        "Sent %s events to topic=%s (corruption_rate=%s)",
        len(events), settings.kafka_variant_topic, corruption_rate,
    )


def _json_dumps(value: dict) -> str:
    import json
    return json.dumps(value)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Replay ClinVar silver rows as Kafka events")
    parser.add_argument("--limit", type=int, default=None, help="Only send the first N rows")
    parser.add_argument(
        "--corruption-rate", type=float, default=0.0,
        help="Demo-only: fraction of events to deliberately corrupt (0.0-1.0), to exercise the DLQ path",
    )
    args = parser.parse_args()
    run_producer(corruption_rate=args.corruption_rate, limit=args.limit)
