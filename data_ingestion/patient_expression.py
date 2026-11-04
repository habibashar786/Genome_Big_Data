"""Bounded cBioPortal RNASeqV2 RSEM ingestion with explicit sample/patient links.

No values are called TPM. Raw API responses remain in the private local cache.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

from data_ingestion.cbioportal_ingestor import _get, _post, _resolve_entrez_ids
from data_ingestion.config import settings

GENES = ("TP53", "BRCA1", "BRCA2", "EGFR", "KRAS", "PIK3CA", "PTEN", "MYC", "RB1", "BRAF", "ERBB2")
UNIT = "RSEM_normalized"


def fetch_patient_expression(destination: Path) -> dict:
    destination.mkdir(parents=True, exist_ok=False)
    symbols = _resolve_entrez_ids(GENES)
    reverse = {v: k for k, v in symbols.items()}
    frames, mutation_frames, sources = [], [], []
    for study in settings.cbioportal_study_ids:
        profile_id = study + "_rna_seq_v2_mrna"
        profiles = _get(f"studies/{study}/molecular-profiles")
        profile = next(p for p in profiles if p["molecularProfileId"] == profile_id)
        if profile["datatype"] != "CONTINUOUS" or "RSEM" not in profile["name"]:
            raise ValueError(f"Unexpected expression units/profile: {profile_id}")
        samples = _get(f"studies/{study}/samples", {"projection": "DETAILED", "pageSize": 10000})
        records = _post(f"molecular-profiles/{profile_id}/molecular-data/fetch",
            {"entrezGeneIds": list(symbols.values()), "sampleListId": study + "_all"})
        mutations = _post(f"molecular-profiles/{study}_mutations/mutations/fetch",
            {"entrezGeneIds": list(symbols.values()), "sampleListId": study + "_all"})
        license_url = f"https://raw.githubusercontent.com/cBioPortal/datahub/master/public/{study}/LICENSE"
        license_response = requests.get(license_url, timeout=45)
        license_response.raise_for_status()
        if "TCGA" not in license_response.text or "License" not in license_response.text:
            raise ValueError(f"Study license review required: {study}")
        raw = {"profile": profile, "samples": samples, "expression": records, "mutations": mutations}
        raw_bytes = json.dumps(raw, sort_keys=True).encode()
        (destination/(study+".json")).write_bytes(raw_bytes)
        df = pd.DataFrame(records)
        df["study_id"] = study
        df["gene_symbol"] = df["entrezGeneId"].map(reverse)
        df["expression_value"] = pd.to_numeric(df["value"], errors="coerce")
        df["expression_unit"] = UNIT
        sample_frame = pd.DataFrame(samples)[["sampleId", "patientId", "sampleType", "sequenced"]]
        # Verify the expression API's patient field independently against sample metadata.
        linked = df.merge(sample_frame.rename(columns={"patientId": "mapped_patient_id"}),
                          on="sampleId", how="left", validate="many_to_one")
        if linked["mapped_patient_id"].isna().any():
            raise ValueError("Expression sample has no authoritative patient mapping")
        if "patientId" in linked and not linked["patientId"].eq(linked["mapped_patient_id"]).all():
            raise ValueError("Expression and sample API disagree on patient identity")
        linked["patientId"] = linked["mapped_patient_id"]
        frames.append(linked)
        mut = pd.DataFrame(mutations)
        mut["study_id"] = study
        mut["hugoGeneSymbol"] = mut["entrezGeneId"].map(reverse)
        mutation_frames.append(mut)
        sources.append({"study_id": study, "profile": profile, "retrieved_rows": len(records),
            "raw_sha256": hashlib.sha256(raw_bytes).hexdigest(), "license_url": license_url,
            "mutation_rows": len(mutations), "mutation_profile_id": study + "_mutations",
            "license_sha256": hashlib.sha256(license_response.content).hexdigest(),
            "terms_decision": "Bounded local research; cite TCGA/cBioPortal. No dataset redistribution authorized."})
    combined = pd.concat(frames, ignore_index=True)
    combined.to_parquet(destination/"expression.parquet", index=False)
    pd.concat(mutation_frames, ignore_index=True).to_parquet(destination/"mutations.parquet", index=False)
    manifest = {"retrieved_utc": datetime.now(timezone.utc).isoformat(), "genes": list(GENES),
        "unit": UNIT, "sources": sources, "rows": len(combined),
        "api_base": settings.cbioportal_api_base_url,
        "expression_sha256": hashlib.sha256((destination/"expression.parquet").read_bytes()).hexdigest(),
        "mutations_sha256": hashlib.sha256((destination/"mutations.parquet").read_bytes()).hexdigest(),
        "references": ["https://docs.cbioportal.org/user-guide/faq/", "https://docs.cbioportal.org/web-api-and-clients/"],
        "snapshot_limitation": "Expression retrieved now; existing clinical/mutation Bronze snapshot is dated September 24. Cross-release review remains required."}
    (destination/"manifest.json").write_text(json.dumps(manifest, indent=2))
    return manifest


def build_subject_expression(raw: pd.DataFrame, subjects: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Choose one primary tumor per study/patient, never average unrelated samples."""
    required = {"study_id", "patientId", "sampleId", "sampleType", "sequenced", "gene_symbol", "expression_value", "expression_unit"}
    if not required.issubset(raw):
        raise ValueError("Patient expression lacks required linkage/unit columns")
    if set(raw.expression_unit.dropna()) != {UNIT} or raw.expression_unit.isna().any():
        raise ValueError("Patient expression must use a single declared RSEM unit")
    if raw.expression_value.isna().any() or not raw.expression_value.map(lambda x: float('-inf') < x < float('inf') and x >= 0).all():
        raise ValueError("Invalid or non-finite RSEM measurement")
    if raw.duplicated(["study_id", "sampleId", "gene_symbol"]).any():
        raise ValueError("Duplicate expression sample/gene observation")
    if "study_id" not in subjects:
        raise ValueError("Subject expression requires study-scoped Gold subjects")
    primary = raw.loc[raw.sampleType.eq("Primary Solid Tumor") & raw.sequenced.eq(True)].copy()
    choices = primary[["study_id", "patientId", "sampleId"]].drop_duplicates().sort_values("sampleId")
    choices = choices.drop_duplicates(["study_id", "patientId"])
    selected = primary.merge(choices, on=["study_id", "patientId", "sampleId"], validate="many_to_one")
    selected = selected.merge(subjects[["study_id", "subject_id", "subject_key"]],
        left_on=["study_id", "patientId"], right_on=["study_id", "subject_id"],
        how="left", validate="many_to_one")
    unmatched = int(selected.subject_key.isna().sum())
    selected = selected.loc[selected.subject_key.notna()].copy()
    selected["subject_key"] = selected.subject_key.astype(int)
    output = selected[["subject_key", "study_id", "sampleId", "molecularProfileId", "gene_symbol", "expression_value", "expression_unit"]]
    return output, {"input_rows": len(raw), "selected_rows": len(output), "unmatched_subject_rows": unmatched,
        "excluded_non_primary_or_unsequenced_rows": int((~(raw.sampleType.eq("Primary Solid Tumor") & raw.sequenced.eq(True))).sum()),
        "subjects": output.subject_key.nunique(), "unit": UNIT,
        "sample_policy": "Sequenced Primary Solid Tumor; lexicographically first sample ID per study/patient; no averaging across samples"}
