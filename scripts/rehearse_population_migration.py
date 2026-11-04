"""Committed additive migration/backfill/rollback in a dedicated review database."""
import argparse
import csv
import io
import json
import subprocess
from pathlib import Path

import pandas as pd

from scripts.validate_population_xml import sha

DATABASE = 'genomeflow_xml_review_20261024'
ROOT = Path(__file__).resolve().parents[1]


def sql(statement, database=DATABASE):
    result=subprocess.run(['docker','exec','-i','genomeflow_postgres','psql','-X','-U','airflow',
        '-d',database,'-v','ON_ERROR_STOP=1','-At'],input=statement,text=True,capture_output=True,timeout=120,check=True)
    return result.stdout.strip()


def copy(frame, table):
    stream=io.StringIO()
    frame.to_csv(stream,index=False,header=False,na_rep='\\N',quoting=csv.QUOTE_MINIMAL,lineterminator='\n')
    columns=','.join(frame.columns)
    return f"COPY {table} ({columns}) FROM STDIN WITH (FORMAT csv, NULL '\\N');\n"+stream.getvalue()+"\\.\n"


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence',type=Path,required=True)
    parser.add_argument('--run-root',type=Path,required=True)
    parser.add_argument('--resume-empty-baseline',action='store_true')
    args=parser.parse_args(); out=args.evidence
    summary=json.loads((out/'validation_summary.json').read_text())
    for name,digest in summary['artifacts'].items():
        if sha(out/name)!=digest:raise ValueError('Validated artifact changed')
    exists=sql(f"SELECT count(*) FROM pg_database WHERE datname='{DATABASE}';",'postgres')!='0'
    if exists:
        if not args.resume_empty_baseline:raise ValueError('Isolated database exists; explicit empty-baseline recovery required')
        if sql('SELECT count(*) FROM baseline_variant;')!='0':raise ValueError('Baseline not empty')
        if sql("SELECT count(*) FROM pg_namespace WHERE nspname='source_annotation_review';")!='0':raise ValueError('Draft schema already present')
        if sql("SELECT count(*) FROM information_schema.tables WHERE table_schema='public';")!='1':raise ValueError('Unexpected existing tables')
    else:
        sql(f'CREATE DATABASE {DATABASE};','postgres')
    factpath=args.run_root/'data_lake/gold/fact_variant.parquet'
    if sha(factpath)!=summary['population']['fact_sha256']:raise ValueError('Baseline changed')
    fact=pd.read_parquet(factpath)[['variant_key','variation_id','gene_key','gene_link_status']]
    baseline_ddl='' if exists else 'CREATE TABLE baseline_variant (variant_key BIGINT PRIMARY KEY, variation_id TEXT UNIQUE NOT NULL, gene_key BIGINT, gene_link_status TEXT);\n'
    sql('BEGIN;\n'+baseline_ddl+copy(fact,'baseline_variant')+'COMMIT;')
    fingerprint="SELECT md5(string_agg(row_to_json(b)::text, E'\\n' ORDER BY variant_key)) FROM baseline_variant b;"
    before=sql(fingerprint)
    ddl=(ROOT/'data_modeling/source_annotation_review.sql').read_text()
    sql('BEGIN;\n'+ddl+'\nCOMMIT;')
    manifest=summary['population']; run='fresh-v8-xml-review'
    a=pd.read_parquet(out/'annotations.parquet').rename(columns={'version':'accession_version'})
    r=pd.read_parquet(out/'relationships.parquet')
    a.insert(0,'run_id',run);r.insert(0,'run_id',run)
    transaction=f"BEGIN; INSERT INTO source_annotation_review.run_manifest VALUES ('{run}','{manifest['population_sha256']}','{manifest['policy_sha256']}',{len(a)});\n"
    transaction+=copy(a,'source_annotation_review.variant_annotation')+copy(r,'source_annotation_review.relationship')
    transaction+=f"SELECT source_annotation_review.validate_capture('{run}');\n"
    transaction+="""DO $$ BEGIN
IF EXISTS ((SELECT variant_key,variation_id FROM baseline_variant EXCEPT SELECT variant_key,variation_id FROM source_annotation_review.variant_annotation)
UNION ALL (SELECT variant_key,variation_id FROM source_annotation_review.variant_annotation EXCEPT SELECT variant_key,variation_id FROM baseline_variant))
THEN RAISE EXCEPTION 'Exact population identity mismatch'; END IF;
END $$; COMMIT;"""
    sql(transaction)
    counts=sql('SELECT (SELECT count(*) FROM source_annotation_review.variant_annotation),(SELECT count(*) FROM source_annotation_review.relationship),(SELECT count(*) FROM source_annotation_review.relationship WHERE quality_credit OR effect_status<>\'unassessed\');')
    if counts!=f'{len(a)}|{len(r)}|0':raise ValueError('Backfill mismatch')
    after=sql(fingerprint)
    if after!=before:raise ValueError('Baseline changed during backfill')
    # Exact dedicated schema only, in the explicitly named isolated database.
    sql('BEGIN; DROP SCHEMA source_annotation_review CASCADE; COMMIT;')
    absent=sql("SELECT count(*) FROM pg_namespace WHERE nspname='source_annotation_review';")
    restored=sql(fingerprint)
    if absent!='0' or restored!=before:raise ValueError('Rollback verification failed')
    receipt={'database':DATABASE,'migration':'committed','backfill':'committed',
        'annotations':len(a),'relationships':len(r),'exact_population_verified':True,
        'rollback':'committed schema removal; baseline retained','schema_absent':True,
        'baseline_md5_before':before,'baseline_md5_after_backfill':after,'baseline_md5_after_rollback':restored,
        'legacy_gate_blocked':True,'production_database_migration':False,
        'sql_sha256':sha(ROOT/'data_modeling/source_annotation_review.sql'),
        'boundary':'Dedicated database with actual retained variant baseline; not a full production database clone or service failover'}
    (out/'migration_rehearsal.json').write_text(json.dumps(receipt,indent=2));print(json.dumps(receipt,indent=2))


if __name__=='__main__':main()
