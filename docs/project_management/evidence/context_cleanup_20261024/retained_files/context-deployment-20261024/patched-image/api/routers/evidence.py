"""Read-only evidence-governance endpoint."""

from fastapi import APIRouter, Path, Query
from api.context_review import ContextReviewResponse, build_context_review

from api.evidence import build_data_quality_report, build_evidence_manifest
from api.gene_resolution import build_gene_resolution_review
from api.datasets import build_dataset_inventory

router = APIRouter(prefix="/evidence", tags=["Evidence Governance"])


@router.get('/variant-context/{variation_id}', response_model=ContextReviewResponse)
def get_variant_context(variation_id: str = Path(pattern=r'^[0-9]+$'),
                       offset: int = Query(default=0,ge=0), limit: int = Query(default=50,ge=1,le=200)):
    return build_context_review(variation_id,offset,limit)


@router.get("/datasets")
def get_dataset_inventory() -> dict:
    """Return registered sources and local silver lineage without promotion."""
    return build_dataset_inventory()


@router.get("/manifest")
def get_evidence_manifest() -> dict:
    """Returns current local artifact fingerprints and non-promoting quality gates."""
    return build_evidence_manifest()


@router.get("/data-quality")
def get_data_quality_report() -> dict:
    """Runs current read-only data-contract checks for the local gold/silver artifacts."""
    return build_data_quality_report()


@router.get("/gene-resolution-review")
def get_gene_resolution_review() -> dict:
    """Returns unresolved identifiers for independent cross-reference review."""
    return build_gene_resolution_review()
