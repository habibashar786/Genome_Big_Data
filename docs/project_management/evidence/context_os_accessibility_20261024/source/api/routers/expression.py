"""
Tissue Expression Router — Phase 14.
"""

from __future__ import annotations

import pandas as pd
from fastapi import APIRouter, Query

from api.config import api_settings
from api.provenance import source_provenance
from api.schemas import TissueExpressionResponse

router = APIRouter(prefix="/expression", tags=["Tissue Expression"])


@router.get("/tissue", response_model=TissueExpressionResponse)
def get_tissue_expression(
    tissue: str | None = Query(default=None, description="Tissue site detail (e.g. Breast, Lung, Muscle)"),
    gene: str | None = Query(default=None, description="Gene symbol (e.g. TP53, BRCA1)"),
    limit: int = Query(default=50, ge=1, le=500),
) -> TissueExpressionResponse:
    """Retrieves GTEx tissue expression summary metrics."""
    expression_path = api_settings.gold_root / "fact_expression.parquet"
    df_expr = pd.DataFrame()
    if expression_path.exists():
        raw = pd.read_parquet(expression_path)
        raw = raw.merge(pd.read_parquet(api_settings.gold_root / "dim_gene.parquet")[["gene_key", "gene_symbol"]], on="gene_key", how="left")
        raw = raw.merge(pd.read_parquet(api_settings.gold_root / "dim_tissue.parquet")[["tissue_key", "tissue_name"]], on="tissue_key", how="left")
        df_expr = raw.groupby(["tissue_name", "gene_symbol"], dropna=False).agg(
            mean_tpm=("tpm_value", "mean"), median_tpm=("tpm_value", "median"), sample_count=("tpm_value", "size")
        ).reset_index().rename(columns={"tissue_name": "tissue_site_detail", "gene_symbol": "hgnc_symbol"})

    if tissue:
        tiss_upper = tissue.strip().upper()
        if "tissue_site_detail" in df_expr.columns:
            df_expr = df_expr[df_expr["tissue_site_detail"].astype(str).str.upper().str.contains(tiss_upper)]

    if gene:
        gene_upper = gene.strip().upper()
        if "hgnc_symbol" in df_expr.columns:
            df_expr = df_expr[df_expr["hgnc_symbol"].astype(str).str.upper() == gene_upper]

    total_records = len(df_expr)
    records = df_expr.head(limit).to_dict(orient="records")

    return TissueExpressionResponse(
        query_tissue=tissue,
        query_symbol=gene,
        total_records=total_records,
        records=records,
        provenance=source_provenance("gtex_expression", expression_path),
    )
