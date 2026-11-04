"""Read-only export of descriptive annotation and non-gene scope review evidence."""
import argparse
import hashlib
import json

import pandas as pd

from data_transformation.annotation_applicability import validate_review
from orchestration.fresh_pipeline import configure
from scripts.audit_variant_review import summarize as gene_summary


def summarize(run_id):
    result=gene_summary(run_id);root=configure(run_id)
    names=['variant_description_review','variant_source_gene_mention','variant_entity_annotation','variant_applicability_review']
    desc,mentions,entities,review=[pd.read_parquet(root/'gold'/(name+'.parquet')) for name in names]
    validate_review(pd.read_parquet(root/'gold/fact_variant.parquet'),pd.read_parquet(root/'gold/variant_gene_audit.parquet'),pd.read_parquet(root/'gold/dim_gene.parquet'),desc,mentions,entities,review)
    count=lambda frame,column:{str(k):int(v) for k,v in frame[column].value_counts().items()}
    result.update({'review_variants':len(review),'description_tokens_reviewed':len(desc),'description_classes':count(desc,'description_class'),
        'named_subset_mentions':len(mentions),'mention_statuses':count(mentions,'evidence_status'),
        'entity_annotations':len(entities),'entity_statuses':count(entities,'evidence_status'),'entity_types':count(entities,'entity_type'),
        'gene_scope_classes':count(review,'gene_scope_class'),'review_quality_credit':False,
        'bounded_description_examples':json.loads(desc.groupby('description_class',group_keys=False).head(2).to_json(orient='records')),
        'bounded_entity_examples':json.loads(entities.groupby('evidence_status',group_keys=False).head(2).to_json(orient='records')),
        'applicability_integrity_verified':True})
    result['artifact_sha256'].update({name:hashlib.sha256((root/'gold'/(name+'.parquet')).read_bytes()).hexdigest() for name in names})
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--run-id',required=True)
    print(json.dumps(summarize(parser.parse_args().run_id),indent=2))
