"""
Variants Search Router — Phase 14.
"""

from __future__ import annotations

import pandas as pd
from fastapi import APIRouter, Query

from api.config import api_settings
from api.provenance import source_provenance
from api.schemas import VariantSearchResponse
from api.variant_annotations import attach_annotations

router = APIRouter(prefix="/variants", tags=["Genomic Variants"])


@router.get("/search", response_model=VariantSearchResponse)
def search_variants(
    gene: str | None = Query(default=None, description="Gene symbol (e.g., TP53, BRCA1)"),
    significance: str | None = Query(default=None, description="Clinical significance (e.g. Pathogenic, Benign)"),
    limit: int = Query(default=50, ge=1, le=500),
) -> VariantSearchResponse:
    """Searches genomic variants from ClinVar gold star schema with filters."""
    variant_path = api_settings.gold_root / "fact_variant.parquet"
    df_var = pd.DataFrame()
    if variant_path.exists():
        df_var = pd.read_parquet(variant_path)
        df_var['gene_key'] = pd.to_numeric(df_var['gene_key'], errors='raise').astype('Int64')
        df_var = df_var.merge(pd.read_parquet(api_settings.gold_root / "dim_gene.parquet")[["gene_key", "gene_symbol"]], on="gene_key", how="left", validate='many_to_one')
        df_var = df_var.merge(pd.read_parquet(api_settings.gold_root / "dim_chromosome.parquet")[["chromosome_key", "chromosome"]], on="chromosome_key", how="left", validate='many_to_one')
        df_var = df_var.rename(columns={
            "variation_id": "variant_id", "position_vcf": "position", "ref_allele_vcf": "reference_allele",
            "alt_allele_vcf": "alternate_allele", "gene_symbol": "hgnc_symbol",
        })

    # Apply gene filter if requested
    if gene:
        gene_upper = gene.strip().upper()
        if "hgnc_symbol" in df_var.columns:
            df_var = df_var[df_var["hgnc_symbol"].astype(str).str.upper() == gene_upper]

    # Apply clinical significance filter if requested
    if significance:
        sig_upper = significance.strip().upper()
        sig_col = "clinical_significance" if "clinical_significance" in df_var.columns else "significance"
        if sig_col in df_var.columns:
            df_var = df_var[df_var[sig_col].astype(str).str.upper().str.contains(sig_upper, regex=False)]

    total_matches = len(df_var)
    selected = attach_annotations(df_var.head(limit), api_settings.gold_root)
    records = selected.astype(object).where(pd.notna(selected), None).to_dict(orient="records")

    return VariantSearchResponse(
        query_symbol=gene,
        query_significance=significance,
        total_matches=total_matches,
        variants=records,
        provenance=source_provenance("clinvar", variant_path),
    )
