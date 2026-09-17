"""
Consumer group 1: writes valid events to a streaming bronze increment;
invalid events go to the dead-letter topic.

This is the concrete answer to the "incremental ingestion" gap flagged back
in Phase 5's data lake design doc -- instead of a full daily re-fetch,
records arrive one at a time and get appended as small batches, which is
what a real event-driven ingestion path looks like.

Batching, not per-event writes: writing one Parquet file per single event
would create the small-files problem (same failure mode as GTEx's
partitioning choice in Phase 7). Events are buffered and flushed every
BATCH_SIZE messages or BATCH_TIMEOUT_SECONDS, whichever comes first.
"""

from __future__ import annotations

import logging
import time
from datetime import datetime, timezone
from typing import Any

import pandas as pd

from data_ingestion.config import settings
from streaming.schemas import validate_event

logging.basicConfig(level=settings.log_level, format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")
logger = logging.getLogger("bronze_writer_consumer")

BATCH_SIZE = 100
BATCH_TIMEOUT_SECONDS = 10


def split_valid_invalid(events: list[dict[str, Any]]) -> tuple[list[dict], list[tuple[dict, list[str]]]]:
    """Pure function: separates a batch of raw events into (valid, invalid)
    -- invalid entries carry their validation problems alongside the event so
    the DLQ record can say *why* it failed, not just that it did."""
    valid, invalid = [], []
    for event in events:
        problems = validate_event(event)
        if problems:
            invalid.append((event, problems))
        else:
            valid.append(event)
    return valid, invalid


def write_bronze_increment(valid_events: list[dict[str, Any]]) -> str | None:
    if not valid_events:
        return None
    rows = [e["payload"] for e in valid_events]
    df = pd.DataFrame(rows)

    ingestion_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    batch_id = datetime.now(timezone.utc).strftime("%H%M%S%f")
    partition_dir = settings.bronze_root / "clinvar_streaming" / f"ingestion_date={ingestion_date}"
    partition_dir.mkdir(parents=True, exist_ok=True)

    out_path = partition_dir / f"batch_{batch_id}.parquet"
    df.to_parquet(out_path, index=False, compression="snappy")
    logger.info("Wrote streaming bronze increment: %s rows -> %s", len(df), out_path)
    return str(out_path)


def run_consumer() -> None:
    from kafka import KafkaConsumer

    consumer = KafkaConsumer(
        settings.kafka_variant_topic,
        bootstrap_servers=settings.kafka_bootstrap_servers,
        group_id=settings.kafka_bronze_writer_group,
        value_deserializer=lambda m: _json_loads(m),
        auto_offset_reset="earliest",
        enable_auto_commit=True,
    )

    buffer: list[dict] = []
    last_flush = time.monotonic()
    logger.info("Bronze writer consumer started (group=%s)", settings.kafka_bronze_writer_group)

    try:
        for message in consumer:
            buffer.append(message.value)
            timed_out = time.monotonic() - last_flush >= BATCH_TIMEOUT_SECONDS
            if len(buffer) >= BATCH_SIZE or (buffer and timed_out):
                _flush(buffer)
                buffer = []
                last_flush = time.monotonic()
    except KeyboardInterrupt:
        logger.info("Stopping (KeyboardInterrupt) -- flushing remaining buffer")
        _flush(buffer)
    finally:
        consumer.close()


def _flush(buffer: list[dict]) -> None:
    from streaming.dlq import send_to_dlq

    if not buffer:
        return
    valid, invalid = split_valid_invalid(buffer)
    write_bronze_increment(valid)
    for event, problems in invalid:
        send_to_dlq(event, reason="; ".join(problems))
    if invalid:
        logger.warning("Routed %s invalid events to DLQ this batch", len(invalid))


def _json_loads(raw_bytes: bytes) -> dict:
    import json
    return json.loads(raw_bytes.decode("utf-8"))


if __name__ == "__main__":
    run_consumer()
