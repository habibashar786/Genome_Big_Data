"""Read-only summary of a retained reconciliation run; no data or gate changes."""
import argparse
import json

import pandas as pd

from data_transformation.gene_reconciliation import bridge_coverage
from orchestration.fresh_pipeline import configure


def summarize(run_id: str) -> dict:
    root=configure(run_id)
    fact=pd.read_parquet(root/'gold/fact_variant.parquet')
    audit=pd.read_parquet(root/'gold/variant_gene_audit.parquet')
    bridge=pd.read_parquet(root/'gold/bridge_variant_gene.parquet')
    genes=pd.read_parquet(root/'gold/dim_gene.parquet')
    complete=bridge_coverage(fact,bridge,audit,genes)
    technical=audit[audit.method.eq('hgnc_exact_reference')].copy()
    technical['target_symbol']=technical.gene_key.map(genes.set_index('gene_key').gene_symbol)
    columns=['source_identifier','identifier_type','proposed_ensembl_gene_id','target_symbol','hgnc_id','reference_source',
             'reference_version','reviewer','decision','decision_date','independent_scientific_review','policy_version']
    approved=json.loads(technical[columns].drop_duplicates().to_json(orient='records'))
    return {'run_id':run_id,'variants':len(fact),'bridge_links':len(bridge),'audited_gene_tokens':len(audit),
            'complete_variants':int(complete.sum()),'unresolved_variants':int((~complete).sum()),
            'unresolved_percent':round(100*int((~complete).sum())/len(fact),6),
            'scalar_gene_key_nulls':int(fact.gene_key.isna().sum()),
            'multi_token_variants':int(fact.source_gene_annotation.str.contains(';',regex=False).sum()),
            'audit_token_methods':audit.method.value_counts().to_dict(),
            'technical_hgnc_mapping_rows':len(technical),'unique_technical_hgnc_mappings':approved,
            'gtex_ids_pending_review':len(pd.read_parquet(root/'gold/expression_identifier_review.parquet')),
            'quality_threshold_changed':False,'all_variants_in_denominator':True,
            'independent_scientific_review':False,'data_changed':False}


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--run-id',required=True)
    arguments=parser.parse_args()
    print(json.dumps(summarize(arguments.run_id),indent=2))
