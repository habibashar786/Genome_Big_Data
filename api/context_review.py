"""Opt-in pinned research snapshot reader. Never joins a serving gene bridge."""
import hashlib
import io
import json
from functools import lru_cache
from threading import Lock
from typing import Literal

import pandas as pd
import numpy as np
from fastapi import HTTPException
from pydantic import BaseModel

from api.config import api_settings


class ContextRelationship(BaseModel):
    source_ordinal: int
    raw_attributes: dict
    relationship_context: dict
    identity_status: Literal['identified','conflict','missing','unreviewed','unsupported']
    identity_reasons: list[str]
    entity_type: str | None
    exact_entity_id: str | None
    reference_sha256: str
    reference_evidence: dict | None
    effect_status: Literal['unassessed']
    quality_credit: Literal[False]


class ContextReviewResponse(BaseModel):
    schema_version: Literal['context-review-v1'] = 'context-review-v1'
    variation_id: str
    record_shape: Literal['ClassifiedRecord/SimpleAllele','IncludedRecord/SimpleAllele','ClassifiedRecord/Haplotype','IncludedRecord/Haplotype']
    acceptance_states: dict[str, str]
    identity_counts: dict[str, int]
    capture_status: str
    total_relationships: int
    offset: int
    limit: int
    relationships: list[ContextRelationship]
    components: list[dict]
    source_loci: list[dict] = []
    preferred_locus: Literal[None] = None
    coordinate_status: str
    snapshot: dict
    gate_blocked: Literal[True] = True
    scientific_approval: Literal[False] = False
    runtime_activation: Literal[False] = False
    disclaimer: str = ('Source relationships only. Included variants do not inherit classifications; '
        'component relationships do not establish parent effects. Independent approval is pending.')


def _row_selections(groups):
    """Use zero-copy slices for contiguous groups; preserve scattered rows."""
    selections = {}
    for key, positions in groups.items():
        start = int(positions[0])
        if all(int(right) == int(left) + 1 for left, right in zip(positions, positions[1:])):
            selections[key] = slice(start, int(positions[-1]) + 1)
        else:
            selections[key] = positions
    return selections


def _indexed_rows(column):
    """Index contiguous source runs without materializing a group per row.

    Repeated runs and nullable keys retain the general groupby path, so no
    ordering assumption changes which source rows belong to an annotation.
    """
    if column.empty:
        return {}
    if column.hasnans:
        return _row_selections(column.groupby(column, sort=False).indices)
    values = column.to_numpy()
    starts = np.r_[0, np.flatnonzero(values[1:] != values[:-1]) + 1]
    stops = np.r_[starts[1:], len(values)]
    selections = {key: slice(int(start), int(stop))
                  for key, start, stop in zip(values[starts], starts, stops)}
    if len(selections) == len(starts):
        return selections
    return _row_selections(column.groupby(values, sort=False).indices)


@lru_cache(maxsize=1)
def _cached_snapshot(directory, digest, locus_digest=None):
    manifest=(directory/'validation_summary.json').read_bytes()
    if hashlib.sha256(manifest).hexdigest()!=digest:raise ValueError('Manifest hash mismatch')
    summary=json.loads(manifest)
    frames=[]
    for name in ('annotations.parquet','relationships.parquet'):
        payload=(directory/name).read_bytes()
        if hashlib.sha256(payload).hexdigest()!=summary['artifacts'][name]:raise ValueError('Artifact hash mismatch')
        # Keep nullable strings in compact Arrow buffers instead of expanding
        # every relationship into Python objects in each deployed worker.
        frames.append(pd.read_parquet(io.BytesIO(payload), dtype_backend='pyarrow'))
    if not summary.get('gate_blocked') or summary.get('scientific_approval') is not False:
        raise ValueError('Unexpected review status')
    loci={}
    if locus_digest:
        payload=(directory/'multi_locus_investigation.json').read_bytes()
        if hashlib.sha256(payload).hexdigest()!=locus_digest:raise ValueError('Locus evidence hash mismatch')
        review=json.loads(payload)
        loci={row['variation_id']:row for row in review['records']}
        if len(loci)!=len(review['records']):raise ValueError('Duplicate locus review')
    annotations, relationships = frames
    # Build compact row-position indexes once rather than scanning 508k source
    # relationships and casting every annotation ID on each request.
    annotation_index = _indexed_rows(annotations.variation_id.astype(str))
    relationship_index = _indexed_rows(relationships.variant_key)
    return summary, annotations, relationships, loci, annotation_index, relationship_index


_snapshot_lock = Lock()


def snapshot(directory, digest, locus_digest=None):
    # lru_cache allows duplicate work on concurrent misses. Parquet decoding is
    # large enough that duplicate cold loads can exhaust a worker's memory.
    with _snapshot_lock:
        return _cached_snapshot(directory, digest, locus_digest)


def _clear_snapshot():
    with _snapshot_lock:
        _cached_snapshot.cache_clear()


snapshot.cache_clear = _clear_snapshot
snapshot.cache_info = _cached_snapshot.cache_info


def build_context_export(variation_id):
    """Export one complete variant, using the same validation as the review API."""
    result = build_context_review(variation_id, limit=0)
    result = build_context_review(variation_id, limit=result.total_relationships)
    if len(result.relationships) != result.total_relationships:
        raise HTTPException(503, 'Incomplete review export; no substitute was generated.')
    return result


def build_context_review(variation_id, offset=0, limit=50):
    settings=api_settings
    if settings.context_review_dir is None or settings.context_review_manifest_sha256 is None:
        raise HTTPException(503,'Source context review is disabled pending explicit snapshot configuration.')
    try:
        summary,a,r,loci,annotation_index,relationship_index=snapshot(settings.context_review_dir,settings.context_review_manifest_sha256,settings.context_review_locus_sha256)
        selected=a.iloc[annotation_index.get(variation_id, slice(0, 0))]
        if selected.empty:raise HTTPException(404,'VariationID is not in this review snapshot.')
        if len(selected)!=1:raise ValueError('Nonunique annotation')
        row=selected.iloc[0]; provenance=json.loads(row.provenance)
        items=r.iloc[relationship_index.get(row.variant_key, slice(0, 0))].sort_values('source_ordinal')
        if len(items)!=row.source_entry_count or items.source_ordinal.tolist()!=list(range(1,len(items)+1)):
            raise ValueError('Relationship coverage mismatch')
        relationships=[]
        for record in items.to_dict('records'):
            # pandas 3 string inference represents Parquet nulls as NaN; API
            # nullable fields must remain JSON null, without changing identity.
            for nullable in ('entity_type', 'exact_entity_id', 'reference_evidence'):
                if pd.isna(record[nullable]):
                    record[nullable] = None
            raw=json.loads(record['raw_attributes']); context=json.loads(record['relationship_context'])
            if not isinstance(raw,dict) or not isinstance(context,dict):raise ValueError('Invalid context object')
            shape=provenance['record_shape']
            direct=(context.get('scope')==shape and context.get('component_ordinal') is None
                    and context.get('component_variation_id') is None and context.get('component_allele_id') is None)
            if shape.endswith('/Haplotype'):
                direct=direct and 0 < record['source_ordinal'] <= provenance.get('parent_relationship_count',0)
            component=(shape in ('ClassifiedRecord/Haplotype','IncludedRecord/Haplotype')
                and context.get('scope')==shape+'/SimpleAllele'
                and any(all(context.get(k) is not None and context.get(k)==child.get(k) for k in
                    ('component_ordinal','component_variation_id','component_allele_id')) for child in provenance['components']))
            if not (direct or component):raise ValueError('Context scope mismatch')
            record.update(raw_attributes=raw,relationship_context=context,
                identity_reasons=record['identity_reasons'].split(';') if record['identity_reasons'] else [],
                reference_evidence=json.loads(record['reference_evidence']) if record['reference_evidence'] else None)
            relationships.append(ContextRelationship.model_validate(record))
        locus=loci.get(variation_id)
        coordinate=provenance['coordinate_status']
        if locus:
            if locus['preferred_locus'] is not None or locus['status']!='multiple_source_loci_review':raise ValueError('Unexpected locus approval')
            coordinate=locus['status']
        elif coordinate=='chromosome_conflict':coordinate='multi_locus_review_unavailable'
        return ContextReviewResponse(variation_id=variation_id,record_shape=provenance['record_shape'],
            acceptance_states={'review_display_export': 'engineering_candidate',
                'scientific_review': 'pending_reviewer', 'accepted_identity': 'not_approved',
                'gene_analysis': 'not_authorized', 'model_inputs': 'not_authorized'},
            identity_counts={str(k): int(v) for k, v in items.identity_status.value_counts().items()},
            capture_status=row.capture_status,total_relationships=len(items),offset=offset,limit=limit,
            relationships=relationships[offset:offset+limit],components=provenance['components'],
            coordinate_status=coordinate,source_loci=locus['source_loci'] if locus else [],snapshot={
                'population_sha256':summary['population']['population_sha256'],
                'contract_sha256':summary['population']['policy_sha256'],
                'candidate_contract_sha256':summary.get('candidate_contract_sha256'),
                'candidate_relationships_sha256':summary.get('candidate_relationships_sha256'),
                'manifest_sha256':settings.context_review_manifest_sha256,
                'locus_review_sha256':settings.context_review_locus_sha256,
                'artifact_sha256':summary['artifacts'],'retrieved_utc':provenance['retrieved_utc']})
    except HTTPException:raise
    except (ValueError,KeyError,OSError,TypeError) as error:
        raise HTTPException(503,'Pinned source context evidence failed validation; no substitute was generated.') from error
