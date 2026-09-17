"""
Dead-letter queue helper -- shared by any consumer that needs to route a
malformed event somewhere durable instead of dropping it silently.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import Any

from data_ingestion.config import settings

logging.basicConfig(level=settings.log_level, format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")
logger = logging.getLogger("dlq")


def build_dlq_record(original_event: dict[str, Any], reason: str) -> dict[str, Any]:
    return {
        "original_event": original_event,
        "error_reason": reason,
        "failed_at_utc": datetime.now(timezone.utc).isoformat(),
    }


def send_to_dlq(original_event: dict[str, Any], reason: str) -> None:
    from kafka import KafkaProducer

    record = build_dlq_record(original_event, reason)
    producer = KafkaProducer(
        bootstrap_servers=settings.kafka_bootstrap_servers,
        value_serializer=lambda v: json.dumps(v).encode("utf-8"),
    )
    try:
        producer.send(settings.kafka_dlq_topic, value=record)
        producer.flush()
    finally:
        producer.close()
    logger.warning("Sent event %s to DLQ (%s): %s", original_event.get("event_id"), settings.kafka_dlq_topic, reason)
