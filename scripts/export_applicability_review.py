"""Build and export unsigned applicability/structural worksheets; no decision ingestion."""
import argparse
import hashlib
import json
from pathlib import Path

import pandas as pd

from orchestration.fresh_pipeline import configure

DECISION_FIELDS=('independent_reviewer','independent_decision_date','independent_decision','supporting_reference','rationale')


def build_worksheet(fact,review,source,effects):
    if len(fact)!=len(source) or fact.variation_id.astype(str).tolist()!=source.variation_id.astype(str).tolist():
        raise ValueError('Worksheet source identity mismatch')
    if not review.variant_key.is_unique or set(review.variant_key)!=set(fact.variant_key) or not effects.variant_key.is_unique or not set(effects.variant_key).issubset(set(fact.variant_key)):
        raise ValueError('Worksheet review coverage mismatch')
    queue=fact[['variant_key','variation_id','source_gene_annotation']].merge(review,on='variant_key',validate='one_to_one')
    for column in ('chromosome','variant_type','reference_build','start_grch38','stop_grch38'):queue[column]=source[column].to_numpy()
    queue['gene_applicability_review_required']=queue.gene_link_status.eq('review_required')
    queue['structural_effect_review_required']=queue.variant_key.isin(effects.variant_key)
    queue=queue[queue.gene_applicability_review_required|queue.structural_effect_review_required].copy()
    columns=['variant_key','interval_status','candidate_gene_count','gene_fully_spanned_count','partial_gene_overlap_count','endpoint_gene_count','technical_effect_finding','evidence_needed','review_workstream']
    queue=queue.merge(effects[columns],on='variant_key',how='left',validate='one_to_one')
    for column in ('candidate_gene_count','gene_fully_spanned_count','partial_gene_overlap_count','endpoint_gene_count'):queue[column]=queue[column].astype('Int64')
    for column,value in [('interval_status','not_a_typed_structural_record'),('technical_effect_finding','not_in_structural_interval_review_scope'),('evidence_needed','Establish explicit gene/entity applicability from source and references'),('review_workstream','gene_entity_applicability')]:queue[column]=queue[column].fillna(value)
    queue['automated_applicability_finding']=queue.gene_scope_class
    queue['functional_effect_established']=False
    for column in DECISION_FIELDS:queue[column]=''
    if not queue.variant_key.is_unique or queue.quality_credit.any() or queue.independent_scientific_review.any():raise ValueError('Unapproved worksheet credit or duplicate review')
    return queue


def export(run_id):
    root=configure(run_id);destination=root.parent/'applicability_structural_effect_review.csv'
    if destination.exists():raise ValueError('Refusing to overwrite an existing review worksheet')
    queue=build_worksheet(pd.read_parquet(root/'gold/fact_variant.parquet'),pd.read_parquet(root/'gold/variant_applicability_review.parquet'),pd.read_parquet(root/'silver/clinvar'),pd.read_parquet(root/'gold/variant_structural_effect_review.parquet'))
    payload=queue.to_csv(index=False).encode();destination.write_bytes(payload)
    return {'run_id':run_id,'rows':len(queue),'incomplete_gene_rows':int(queue.gene_applicability_review_required.sum()),
        'structural_rows':int(queue.structural_effect_review_required.sum()),'gene_complete_structural_rows':int((~queue.gene_applicability_review_required&queue.structural_effect_review_required).sum()),
        'path':destination.relative_to(Path(__file__).resolve().parents[1]).as_posix(),'sha256':hashlib.sha256(payload).hexdigest(),
        'source_sha256':json.loads((root.parent/'start.json').read_text())['source_sha256'],'automated_findings_populated':True,
        'decision_fields':'blank; independent evidence and review required','decisions_ingested':False,'applied_to_pipeline':False}


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--run-id',required=True)
    print(json.dumps(export(parser.parse_args().run_id),indent=2))
