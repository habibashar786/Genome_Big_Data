"""Read-only queue for reviewed gene cross-reference work."""

from __future__ import annotations

from typing import Any

import pandas as pd

from api.config import PROJECT_ROOT, api_settings

_LEDGER_PATH = PROJECT_ROOT / "data_governance" / "gene_cross_reference.csv"


def _approved_mapping_count() -> int:
    if not _LEDGER_PATH.exists():
        return 0
    ledger = pd.read_csv(_LEDGER_PATH)
    if "decision" not in ledger:
        return 0
    return int((ledger["decision"].astype(str).str.lower() == "approved").sum())


def build_gene_resolution_review(limit: int = 25) -> dict[str, Any]:
    """Builds a review queue without changing any gold fact or gene key."""
    dim_gene = pd.read_parquet(api_settings.gold_root / "dim_gene.parquet", columns=["ensembl_gene_id", "gene_symbol"])
    known_symbols = set(dim_gene["gene_symbol"].dropna())
    known_ids = set(dim_gene["ensembl_gene_id"].dropna())

    clinvar = pd.read_parquet(api_settings.gold_root.parent / "silver" / "clinvar", columns=["gene_symbol"])
    variant_candidates = clinvar[~clinvar["gene_symbol"].isin(known_symbols)]["gene_symbol"].value_counts().head(limit)
    gtex = pd.read_parquet(api_settings.gold_root.parent / "silver" / "gtex_expression", columns=["ensembl_gene_id", "gene_symbol"])
    expression_candidates = gtex[~gtex["ensembl_gene_id"].isin(known_ids)].groupby(
        ["ensembl_gene_id", "gene_symbol"], dropna=False
    ).size().sort_values(ascending=False).head(limit)

    return {
        "status": "review_required",
        "ledger_path": "data_governance/gene_cross_reference.csv",
        "schema_path": "contracts/gene_cross_reference.schema.json",
        "approved_mapping_count": _approved_mapping_count(),
        "application_status": "no approved mapping has been applied to gold facts",
        "variant_symbol_candidates": [
            {"source_identifier": str(symbol), "identifier_type": "gene_symbol", "unresolved_rows": int(count), "reason": "not present in current dim_gene"}
            for symbol, count in variant_candidates.items()
        ],
        "expression_id_candidates": [
            {"source_identifier": str(identifier), "gene_symbol": None if pd.isna(symbol) else str(symbol), "identifier_type": "ensembl_gene_id", "unresolved_gene_rows": int(count), "reason": "not present in current dim_gene"}
            for (identifier, symbol), count in expression_candidates.items()
        ],
        "limitations": "This is a review queue, not an alias engine. Only independently reviewed, versioned records may be considered for a future controlled rebuild.",
    }
