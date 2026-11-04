"""Tests for the pathogenic-flip detection logic -- no Kafka needed."""

from __future__ import annotations

from streaming.consumer_pathogenic_alert import (
    detect_significance_flip,
    load_state,
    save_state,
)
from streaming.schemas import build_variant_event


def _event(variation_id, significance, gene_symbol="TP53"):
    return build_variant_event({
        "variation_id": variation_id, "gene_symbol": gene_symbol, "chromosome": "17",
        "position_vcf": 100, "ref_allele_vcf": "A", "alt_allele_vcf": "G",
        "clinical_significance": significance,
    })


def test_first_sighting_of_a_variant_produces_no_alert():
    state: dict[str, str] = {}
    alert = detect_significance_flip(_event("1", "Pathogenic"), state)
    assert alert is None
    assert state["1"] == "Pathogenic"


def test_flip_to_pathogenic_produces_alert():
    state = {"1": "Benign"}
    alert = detect_significance_flip(_event("1", "Pathogenic"), state)
    assert alert is not None
    assert alert["direction"] == "flipped_to_pathogenic"
    assert alert["previous_significance"] == "Benign"
    assert alert["new_significance"] == "Pathogenic"


def test_flip_from_pathogenic_produces_alert():
    state = {"1": "Pathogenic"}
    alert = detect_significance_flip(_event("1", "Benign"), state)
    assert alert is not None
    assert alert["direction"] == "flipped_from_pathogenic"


def test_unchanged_significance_produces_no_alert():
    state = {"1": "Benign"}
    alert = detect_significance_flip(_event("1", "Benign"), state)
    assert alert is None


def test_non_pathogenic_to_non_pathogenic_change_produces_no_alert():
    state = {"1": "Benign"}
    alert = detect_significance_flip(_event("1", "Uncertain significance"), state)
    assert alert is None


def test_load_state_returns_empty_dict_when_file_missing(tmp_path):
    assert load_state(tmp_path / "does_not_exist.json") == {}


def test_save_and_load_state_roundtrip(tmp_path):
    path = tmp_path / "state.json"
    save_state({"1": "Pathogenic", "2": "Benign"}, path)
    assert load_state(path) == {"1": "Pathogenic", "2": "Benign"}
