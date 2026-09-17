"""
Consumer group 2: watches the same topic as the bronze writer (independent
consumer group -> independent read position, the actual point of Phase 3's
fan-out design) and raises an alert when a variant's clinical significance
flips to or from "Pathogenic" -- the kind of change a clinical team would
plausibly want to know about the moment it happens, not the next time
someone runs a batch report.

State store: a plain local JSON file mapping variation_id -> last-seen
clinical_significance. This is a deliberate scope decision, not a production
pattern -- a real deployment would use a Kafka Streams KTable (state
co-located with the stream) or an external store like Redis, so state
survives a consumer restart without replaying the whole topic and so
multiple consumer instances could share state. Named here as a documented
simplification.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

from data_ingestion.config import settings

logging.basicConfig(level=settings.log_level, format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")
logger = logging.getLogger("pathogenic_alert_consumer")

PATHOGENIC = "Pathogenic"
_STATE_PATH = settings.data_lake_root / "_streaming_state" / "clinvar_last_significance.json"
_ALERTS_PATH = settings.data_lake_root / "_streaming_state" / "pathogenic_flip_alerts.jsonl"


def load_state(path: Path = _STATE_PATH) -> dict[str, str]:
    if not path.exists():
        return {}
    return json.loads(path.read_text())


def save_state(state: dict[str, str], path: Path = _STATE_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state))


def detect_significance_flip(event: dict[str, Any], state: dict[str, str]) -> dict | None:
    """Pure function: given one event and the current state dict (mutated in
    place, mirroring how a real KTable would update), returns an alert dict
    if this event represents a flip to/from Pathogenic, else None."""
    payload = event.get("payload", {})
    variation_id = payload.get("variation_id")
    new_significance = payload.get("clinical_significance")
    if not variation_id or not new_significance:
        return None

    previous_significance = state.get(variation_id)
    state[variation_id] = new_significance

    if previous_significance is None:
        return None  # first time we've seen this variant -- nothing to compare against

    flipped_to_pathogenic = previous_significance != PATHOGENIC and new_significance == PATHOGENIC
    flipped_from_pathogenic = previous_significance == PATHOGENIC and new_significance != PATHOGENIC
    if not (flipped_to_pathogenic or flipped_from_pathogenic):
        return None

    return {
        "variation_id": variation_id,
        "gene_symbol": payload.get("gene_symbol"),
        "previous_significance": previous_significance,
        "new_significance": new_significance,
        "direction": "flipped_to_pathogenic" if flipped_to_pathogenic else "flipped_from_pathogenic",
        "event_id": event.get("event_id"),
    }


def append_alert(alert: dict, path: Path = _ALERTS_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as f:
        f.write(json.dumps(alert) + "\n")


def run_consumer() -> None:
    from kafka import KafkaConsumer

    consumer = KafkaConsumer(
        settings.kafka_variant_topic,
        bootstrap_servers=settings.kafka_bootstrap_servers,
        group_id=settings.kafka_alert_group,
        value_deserializer=lambda m: _json_loads(m),
        auto_offset_reset="earliest",
        enable_auto_commit=True,
    )

    state = load_state()
    logger.info(
        "Pathogenic-flip alert consumer started (group=%s, %s known variants in state)",
        settings.kafka_alert_group, len(state),
    )

    try:
        for message in consumer:
            alert = detect_significance_flip(message.value, state)
            if alert:
                append_alert(alert)
                logger.warning("PATHOGENIC FLIP ALERT: %s", alert)
    except KeyboardInterrupt:
        logger.info("Stopping (KeyboardInterrupt)")
    finally:
        save_state(state)
        consumer.close()


def _json_loads(raw_bytes: bytes) -> dict:
    return json.loads(raw_bytes.decode("utf-8"))


if __name__ == "__main__":
    run_consumer()
