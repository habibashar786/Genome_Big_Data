"""Review-only v1->v2 backfill and rollback, preserving the isolated v1 baseline."""
import argparse
import json
import subprocess
from pathlib import Path

import pandas as pd

from scripts.rehearse_population_migration import copy, sql as execute
from scripts.validate_population_xml import sha

DATABASE='genomeflow_context_review_20261024'
ROOT=Path(__file__).resolve().parents[1]
SCHEMA='source_annotation_review'
OLD_RUN='legacy-v1'
NEW_RUN='context-v2'


def sql(text):
    try:
        output=execute("SET work_mem='64MB';\n"+text,DATABASE)
        lines=output.splitlines()
        return '\n'.join(lines[1:]) if lines and lines[0]=='SET' else output
    except subprocess.CalledProcessError as error:
        raise RuntimeError(error.stderr) from error


def fingerprint():
    result={}
    for table,order in [('run_manifest','run_id'),('variant_annotation','variant_key')]:
        result[table]=sql(f"SELECT md5(string_agg(md5(row_to_json(t)::text),'' ORDER BY {order})) FROM {SCHEMA}.{table} t WHERE run_id='{OLD_RUN}';")
    result['relationship']=sql(f"""SELECT md5(string_agg(h,'' ORDER BY variant_key)) FROM (
      SELECT variant_key,md5(string_agg(row_to_json(r)::text,'' ORDER BY source_ordinal)) h
      FROM {SCHEMA}.relationship r WHERE run_id='{OLD_RUN}' GROUP BY variant_key) t;""")
    result['columns']=sql("SELECT table_name,column_name,data_type,is_nullable,column_default FROM information_schema.columns WHERE table_schema='source_annotation_review' ORDER BY table_name,ordinal_position;")
    return result


def load(directory,run,extended):
    summary=json.loads((directory/'validation_summary.json').read_text())
    for name,digest in summary['artifacts'].items():
        if sha(directory/name)!=digest:raise ValueError('Artifact hash mismatch')
    a=pd.read_parquet(directory/'annotations.parquet').rename(columns={'version':'accession_version'})
    r=pd.read_parquet(directory/'relationships.parquet')
    if extended and list(r.columns)[-3:]!=['relationship_context','identity_reasons','reference_evidence']:
        raise ValueError('Expected extended schema')
    a.insert(0,'run_id',run);r.insert(0,'run_id',run)
    p=summary['population']
    text=f"BEGIN; INSERT INTO {SCHEMA}.run_manifest VALUES ('{run}','{p['population_sha256']}','{p['policy_sha256']}',{len(a)});\n"
    text+=copy(a,SCHEMA+'.variant_annotation')+copy(r,SCHEMA+'.relationship')
    text+=f'ANALYZE {SCHEMA}.run_manifest; ANALYZE {SCHEMA}.variant_annotation; ANALYZE {SCHEMA}.relationship;\n'
    if extended:
        refdir=Path('.tools/airflow-fresh-20261023-v8/runs/94f1d592a7787780/data_lake/bronze/ncbi_gene_reference')
        meta=json.loads((refdir/'manifest.json').read_text())
        if sha(refdir/'human_gene_reference.tsv')!=meta['sha256']:raise ValueError('Pinned reference changed')
        ref=pd.read_csv(refdir/'human_gene_reference.tsv',sep='\t',dtype=str).fillna('')
        wanted={json.loads(raw).get('GeneID') for raw in r.raw_attributes}
        ref=ref[ref.GeneID.isin(wanted)]
        if not ref.GeneID.is_unique or not ref['#tax_id'].eq('9606').all():raise ValueError('Invalid reference control')
        control=pd.DataFrame([{'gene_id':row['GeneID'],'evidence':json.dumps({k:v for k,v in row.items() if k!='GeneID'})} for row in ref.to_dict('records')])
        text+='CREATE TEMP TABLE reference_control (gene_id TEXT PRIMARY KEY,evidence JSONB NOT NULL) ON COMMIT DROP;\n'
        text+=copy(control,'reference_control')
        text+=f"""DO $$ BEGIN
         IF EXISTS (SELECT 1 FROM {SCHEMA}.relationship r LEFT JOIN reference_control c ON c.gene_id=r.raw_attributes->>'GeneID'
          WHERE r.run_id='{run}' AND ((r.identity_status='missing' AND c.gene_id IS NOT NULL)
           OR (r.identity_status<>'missing' AND (c.gene_id IS NULL OR r.reference_evidence IS DISTINCT FROM c.evidence
             OR r.reference_sha256<>'{meta['sha256']}'))))
         THEN RAISE EXCEPTION 'Pinned reference linkage mismatch'; END IF;
         END $$;\n"""
    function='validate_context_run' if extended else 'validate_capture'
    text+=f"SELECT {SCHEMA}.{function}('{run}');\nCOMMIT;"
    sql(text)
    print(f'Committed {run}: {len(a)} annotations, {len(r)} relationships',flush=True)
    return summary


def negative_checks():
    # Each injected change runs in a PL/pgSQL exception subtransaction, so its
    # expected rejection also restores the row. The outer transaction rolls back.
    changes={
      'unknown_scope':"relationship_context=jsonb_set(relationship_context,'{scope}','\"unknown\"')",
      'component_parent_conflation':"relationship_context=jsonb_set(relationship_context,'{scope}','\"ClassifiedRecord/Haplotype\"')",
      'wrong_component_id':"relationship_context=jsonb_set(relationship_context,'{component_variation_id}','\"999999999\"')",
      'missing_reference':"reference_evidence=NULL",
      'identity_reason_loss':"identity_reasons=''",
    }
    output=[]
    for label,change in changes.items():
        where=("relationship_context->>'component_ordinal' IS NOT NULL" if label in ('component_parent_conflation','wrong_component_id')
               else "identity_status='conflict'" if label=='identity_reason_loss' else "identity_status='identified'")
        statement=f"""BEGIN; DO $$ DECLARE hit INTEGER; BEGIN
        BEGIN
         UPDATE {SCHEMA}.relationship SET {change} WHERE (run_id,variant_key,source_ordinal) IN
          (SELECT run_id,variant_key,source_ordinal FROM {SCHEMA}.relationship WHERE run_id='{NEW_RUN}' AND {where} LIMIT 1);
         GET DIAGNOSTICS hit=ROW_COUNT;
         IF hit<>1 THEN RAISE EXCEPTION 'Negative fixture missing'; END IF;
         PERFORM {SCHEMA}.validate_context_run('{NEW_RUN}');
        EXCEPTION WHEN raise_exception THEN
         IF SQLERRM='Relationship context or identity evidence mismatch' THEN RETURN; ELSE RAISE; END IF;
        END;
        RAISE EXCEPTION 'Invalid context accepted';
        END $$; ROLLBACK;"""
        sql(statement);output.append(label)
    return output


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--resume-failed-backfill',action='store_true')
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=args.resume_failed_backfill)
    exists=execute(f"SELECT count(*) FROM pg_database WHERE datname='{DATABASE}';",'postgres')!='0'
    if exists and not args.resume_failed_backfill:raise ValueError('Refuse to overwrite existing review database')
    original=Path('.tools/population-xml-20261024'); extended=Path('.tools/population-shapes-20261024')
    summaries=[json.loads((p/'validation_summary.json').read_text()) for p in [original,extended]]
    if summaries[0]['population']['population_sha256']!=summaries[1]['population']['population_sha256']:
        raise ValueError('Population changed')
    if args.resume_failed_backfill:
        if not exists:raise ValueError('Missing isolated baseline')
        if sql(f"SELECT string_agg(run_id,',') FROM {SCHEMA}.run_manifest;")!=OLD_RUN:raise ValueError('Unexpected published run')
        before=json.loads((args.output/'baseline_fingerprint.json').read_text());old=summaries[0]
        ddl=(ROOT/'data_modeling/source_annotation_context_review.sql').read_text()
        function=ddl[ddl.index('CREATE FUNCTION'):].replace('CREATE FUNCTION','CREATE OR REPLACE FUNCTION',1)
        sql('BEGIN;\n'+function+'\nCOMMIT;')
        print('Recovered v1-only baseline; replaced draft validation function',flush=True)
    else:
        execute(f'CREATE DATABASE {DATABASE};','postgres')
        sql('BEGIN;\n'+(ROOT/'data_modeling/source_annotation_review.sql').read_text()+'\nCOMMIT;')
        old=load(original,OLD_RUN,False)
        before=fingerprint()
        (args.output/'baseline_fingerprint.json').write_text(json.dumps(before,indent=2))
        sql('BEGIN;\n'+(ROOT/'data_modeling/source_annotation_context_review.sql').read_text()+'\nCOMMIT;')
    # Interrupted backfill rehearsal: no new run is published by an aborted txn.
    sql(f"BEGIN; INSERT INTO {SCHEMA}.run_manifest VALUES ('interrupted',repeat('a',64),repeat('b',64),1); ROLLBACK;")
    if sql(f"SELECT count(*) FROM {SCHEMA}.run_manifest WHERE run_id='interrupted';")!='0':raise ValueError('Interrupted import leaked')
    new=load(extended,NEW_RUN,True)
    # Compare PostgreSQL JSONB serialization for every field with a separately
    # copied expected table; this tests COPY/JSON normalization, not just counts.
    expected=pd.read_parquet(extended/'relationships.parquet')
    verify='BEGIN; CREATE TEMP TABLE expected_relationship (LIKE '+SCHEMA+'.relationship INCLUDING DEFAULTS);\n'
    expected.insert(0,'run_id',NEW_RUN)
    verify+=copy(expected,'expected_relationship')
    verify+=f"""DO $$ BEGIN
     IF EXISTS ((SELECT * FROM expected_relationship EXCEPT SELECT * FROM {SCHEMA}.relationship WHERE run_id='{NEW_RUN}')
       UNION ALL (SELECT * FROM {SCHEMA}.relationship WHERE run_id='{NEW_RUN}' EXCEPT SELECT * FROM expected_relationship))
     THEN RAISE EXCEPTION 'Backfill field roundtrip mismatch'; END IF;
     IF EXISTS ((SELECT variant_key,variation_id FROM {SCHEMA}.variant_annotation WHERE run_id='{OLD_RUN}' EXCEPT SELECT variant_key,variation_id FROM {SCHEMA}.variant_annotation WHERE run_id='{NEW_RUN}')
       UNION ALL (SELECT variant_key,variation_id FROM {SCHEMA}.variant_annotation WHERE run_id='{NEW_RUN}' EXCEPT SELECT variant_key,variation_id FROM {SCHEMA}.variant_annotation WHERE run_id='{OLD_RUN}'))
     THEN RAISE EXCEPTION 'Population identity mismatch'; END IF;
     END $$; ROLLBACK;"""
    sql(verify)
    checks=negative_checks()
    sql(f"SELECT {SCHEMA}.validate_context_run('{NEW_RUN}');")
    sql(f"""BEGIN;
     DELETE FROM {SCHEMA}.relationship WHERE run_id='{NEW_RUN}';
     DELETE FROM {SCHEMA}.variant_annotation WHERE run_id='{NEW_RUN}';
     DELETE FROM {SCHEMA}.run_manifest WHERE run_id='{NEW_RUN}';
     DROP FUNCTION {SCHEMA}.validate_context_run(TEXT);
     ALTER TABLE {SCHEMA}.relationship DROP CONSTRAINT context_object, DROP CONSTRAINT evidence_object,
      DROP COLUMN relationship_context, DROP COLUMN identity_reasons, DROP COLUMN reference_evidence;
     COMMIT;""")
    after=fingerprint()
    if before!=after:raise ValueError('Rollback changed v1 baseline')
    receipt={'database':DATABASE,'v1_annotations':old['captured_variants'],'v1_relationships':old['relationships'],
      'v2_annotations':new['captured_variants'],'v2_relationships':new['relationships'],
      'migration':'committed','backfill':'committed','field_roundtrip':'all relationship columns equal',
      'exact_population_verified':True,'interrupted_import_rollback':True,'negative_checks_passed':checks,
      'reference_linkage':'All new-run nonmissing evidence JSON matched the pinned reference by raw GeneID; missing IDs verified absent',
      'rollback':'committed; v1 schema, rows and fingerprints restored','baseline_fingerprint':before,
      'restored_fingerprint':after,'gate_blocked':True,'scientific_approval':False,
      'input_artifacts':{str(p/name):sha(p/name) for p in [original,extended] for name in ['annotations.parquet','relationships.parquet','validation_summary.json']},
      'migration_sha256':sha(ROOT/'data_modeling/source_annotation_context_review.sql'),
      'boundary':'Dedicated v1/v2 review database; not a production migration or full platform recovery'}
    (args.output/'migration_rehearsal.json').write_text(json.dumps(receipt,indent=2))
    print(json.dumps({k:v for k,v in receipt.items() if k not in ('baseline_fingerprint','restored_fingerprint','input_artifacts')},indent=2))


if __name__=='__main__':main()
