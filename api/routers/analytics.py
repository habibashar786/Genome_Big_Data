"""
Analytics Views Router — Phase 14.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from api.config import api_settings
from api.dependencies import get_analytics_view_df
from api.schemas import (
    AnalyticsViewDataResponse,
    AnalyticsViewMetadata,
    AnalyticsViewsListResponse,
)

router = APIRouter(prefix="/analytics", tags=["Analytics Views"])

KNOWN_ANALYTICS_VIEWS = [
    "gene_cross_fact_rollup",
    "survival_by_mutation",
    "tissue_expression_profile",
    "study_cohort_summary",
    "chromosome_variant_density",
    "cross_study_driver_genes",
    "clinical_attribute_coverage",
    "tissue_specificity_index",
]


@router.get("/views", response_model=AnalyticsViewsListResponse)
def list_analytics_views() -> AnalyticsViewsListResponse:
    """Lists all available materialized Gold analytics views with row counts."""
    views = []
    for v in KNOWN_ANALYTICS_VIEWS:
        view_path = api_settings.analytics_root / f"{v}.parquet"
        row_count = 0
        if view_path.exists():
            df = get_analytics_view_df(v)
            row_count = len(df)
        views.append(
            AnalyticsViewMetadata(
                view_name=v,
                row_count=row_count,
                data_path=str(view_path),
            )
        )
    return AnalyticsViewsListResponse(available_views=views, total_views=len(views))


@router.get("/views/{view_name}", response_model=AnalyticsViewDataResponse)
def get_analytics_view_data(
    view_name: str,
    limit: int = Query(default=100, ge=1, le=1000, description="Max rows to return"),
    offset: int = Query(default=0, ge=0, description="Row offset for pagination"),
) -> AnalyticsViewDataResponse:
    """Retrieves paginated data records for a specific analytical view."""
    if view_name not in KNOWN_ANALYTICS_VIEWS:
        raise HTTPException(
            status_code=404,
            detail=f"Analytics view '{view_name}' not found. Available views: {KNOWN_ANALYTICS_VIEWS}",
        )

    df = get_analytics_view_df(view_name)
    if df.empty:
        # Fallback empty list response if parquet file doesn't exist
        return AnalyticsViewDataResponse(view_name=view_name, row_count=0, data=[])

    total_rows = len(df)
    paginated_df = df.iloc[offset : offset + limit]
    records = paginated_df.to_dict(orient="records")

    return AnalyticsViewDataResponse(
        view_name=view_name,
        row_count=total_rows,
        data=records,
    )
