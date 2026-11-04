"""Read-only evidence-governance endpoint."""

from fastapi import APIRouter, Path, Query
from fastapi.responses import JSONResponse
from api.context_review import ContextReviewResponse, build_context_review, build_context_export

from api.evidence import build_data_quality_report, build_evidence_manifest
from api.gene_resolution import build_gene_resolution_review
from api.datasets import build_dataset_inventory
from api.evidence_graph import build_evidence_graph

router = APIRouter(prefix="/evidence", tags=["Evidence Governance"])


@router.get('/graph/{variation_id}')
def get_evidence_graph(variation_id: str = Path(pattern=r'^[0-9]+$')):
    return build_evidence_graph(variation_id)


@router.get('/variant-context/{variation_id}/export')
def export_variant_context(variation_id: str = Path(pattern=r'^[0-9]+$')):
    result = build_context_export(variation_id)
    return JSONResponse(result.model_dump(mode='json'), headers={
        'Content-Disposition': f'attachment; filename="research-review-{variation_id}.json"',
        'Cache-Control': 'no-store',
    })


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
