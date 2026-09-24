"""
Unit tests for the cBioPortal ingestors. Mocks the module-level `_get`/`_post`
HTTP helpers (and a stand-in `settings` object) so these run offline —
validating our own aggregation, tagging, and error-handling logic, not
cBioPortal's live availability.

Note: `settings` is a frozen dataclass instance, so individual attributes
can't be monkeypatched in place. Instead we rebind the module-level `settings`
name to a small stand-in object with just the fields each test needs.
"""

from __future__ import annotations

import requests
import pytest

from data_ingestion import cbioportal_ingestor as mod


class _StubSettings:
    def __init__(self, study_ids=(), gene_panel=()):
        self.cbioportal_study_ids = study_ids
        self.cbioportal_gene_panel = gene_panel


def test_clinical_ingestor_concatenates_studies_and_tags_study_id(monkeypatch):
    def fake_get(endpoint, params=None):
        if "brca" in endpoint:
            return [{"patientId": "P1", "clinicalAttributeId": "AGE", "value": "54"}]
        if "luad" in endpoint:
            return [{"patientId": "P2", "clinicalAttributeId": "AGE", "value": "61"}]
        return []

    monkeypatch.setattr(mod, "_get", fake_get)
    monkeypatch.setattr(
        mod, "settings",
        _StubSettings(study_ids=("brca_tcga_pan_can_atlas_2018", "luad_tcga_pan_can_atlas_2018")),
    )

    df = mod.CBioPortalClinicalIngestor().fetch()

    assert len(df) == 2
    assert set(df["study_id"]) == {"brca_tcga_pan_can_atlas_2018", "luad_tcga_pan_can_atlas_2018"}


def test_clinical_ingestor_handles_a_study_with_no_data(monkeypatch):
    monkeypatch.setattr(mod, "_get", lambda endpoint, params=None: [])
    monkeypatch.setattr(mod, "settings", _StubSettings(study_ids=("gbm_tcga_pan_can_atlas_2018",)))

    df = mod.CBioPortalClinicalIngestor().fetch()

    assert df.empty


def test_resolve_entrez_ids_raises_on_unknown_symbol(monkeypatch):
    monkeypatch.setattr(
        mod, "_post",
        lambda endpoint, body, params=None: [{"hugoGeneSymbol": "TP53", "entrezGeneId": 7157}],
    )
    with pytest.raises(ValueError, match="did not resolve"):
        mod._resolve_entrez_ids(("TP53", "NOT_A_REAL_GENE"))


def test_resolve_entrez_ids_sends_flat_symbol_array_and_geneidtype_param(monkeypatch):
    """Regression test: the real cBioPortal API expects a flat array of
    symbol strings in the body and geneIdType as a query param -- an array
    of {"hugoGeneSymbol": ...} objects returns a 400 (found by actually
    running this ingestor against the live API)."""
    captured = {}

    def fake_post(endpoint, body, params=None):
        captured["endpoint"] = endpoint
        captured["body"] = body
        captured["params"] = params
        return [{"hugoGeneSymbol": "TP53", "entrezGeneId": 7157}]

    monkeypatch.setattr(mod, "_post", fake_post)
    mod._resolve_entrez_ids(("TP53",))

    assert captured["endpoint"] == "genes/fetch"
    assert captured["body"] == ["TP53"]
    assert captured["params"] == {"geneIdType": "HUGO_GENE_SYMBOL"}


def test_mutation_ingestor_skips_study_on_http_error(monkeypatch):
    monkeypatch.setattr(mod, "_resolve_entrez_ids", lambda genes: {"TP53": 7157})
    monkeypatch.setattr(
        mod, "settings",
        _StubSettings(
            study_ids=("brca_tcga_pan_can_atlas_2018", "luad_tcga_pan_can_atlas_2018"),
            gene_panel=("TP53",),
        ),
    )

    def fake_post(endpoint, body):
        if "brca" in endpoint:
            return [{"patientId": "P1", "entrezGeneId": 7157, "mutationType": "Missense_Mutation"}]
        raise requests.HTTPError("404 profile not found")

    monkeypatch.setattr(mod, "_post", fake_post)

    df = mod.CBioPortalMutationIngestor().fetch()

    assert len(df) == 1
    assert df.iloc[0]["study_id"] == "brca_tcga_pan_can_atlas_2018"
