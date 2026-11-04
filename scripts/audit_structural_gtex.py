"""Export bounded technical audit statistics without applying mappings or changing gates."""
import argparse
import hashlib
import json

import pandas as pd

from data_transformation.gene_reconciliation import bridge_coverage
from orchestration.fresh_pipeline import configure


def summarize(run_id):
    root=configure(run_id)
    read=lambda name:pd.read_parquet(root/'gold'/(name+'.parquet'))
    fact,audit,bridge,genes=map(read,['fact_variant','variant_gene_audit','bridge_variant_gene','dim_gene'])
    complete=bridge_coverage(fact,bridge,audit,genes)
    structural,candidates,expression=map(read,['variant_structural_review','variant_interval_gene_candidate','expression_identifier_review'])
    technical=audit[audit.method.isin(['hgnc_exact_reference','clinvar_explicit_stable_ids'])].copy()
    technical['target_symbol']=technical.gene_key.map(genes.set_index('gene_key').gene_symbol)
    columns=['source_identifier','source_ncbi_gene_ids','source_hgnc_ids','source_stable_id_status','proposed_ensembl_gene_id','target_symbol','method','hgnc_id','reference_source','reference_version','reviewer','decision','decision_date','independent_scientific_review','policy_version']
    counts=lambda frame,column:{str(k):int(v) for k,v in frame[column].value_counts(dropna=False).items()}
    return {'run_id':run_id,'variants':len(fact),'bridge_links':len(bridge),'audited_gene_tokens':len(audit),
        'complete_variants':int(complete.sum()),'unresolved_variants':int((~complete).sum()),
        'unresolved_percent':round(100*int((~complete).sum())/len(fact),6),
        'scalar_gene_key_nulls':int(fact.gene_key.isna().sum()),'audit_token_methods':counts(audit,'method'),
        'source_stable_id_status_tokens':counts(audit,'source_stable_id_status'),
        'unique_technical_mappings':json.loads(technical[columns].drop_duplicates().to_json(orient='records')),
        'structural_variants_reviewed':len(structural),'structural_statuses':counts(structural,'status'),
        'interval_candidate_links':len(candidates),'interval_candidate_variants':int(candidates.variant_key.nunique()),
        'structural_quality_credit':bool(structural.quality_credit.any()),
        'gtex_ids_pending_review':len(expression),'gtex_archive_statuses':counts(expression,'archive_status'),
        'gtex_application_statuses':counts(expression,'application_status'),
        'gtex_candidate_count_distribution':expression.possible_replacements_json.map(lambda s:len(json.loads(s))).value_counts().to_dict(),
        'artifact_sha256':{name:hashlib.sha256((root/'gold'/(name+'.parquet')).read_bytes()).hexdigest() for name in ['fact_variant','variant_gene_audit','bridge_variant_gene','variant_structural_review','variant_interval_gene_candidate','expression_identifier_review']},
        'all_variants_in_denominator':True,'quality_threshold_changed':False,'independent_scientific_review':False,'data_changed':False}


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--run-id',required=True)
    print(json.dumps(summarize(parser.parse_args().run_id),indent=2))
