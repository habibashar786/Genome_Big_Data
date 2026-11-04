"""Exercise draft staging constraints in PostgreSQL, then roll back all changes."""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    ddl = (ROOT/'data_modeling/source_annotation_review.sql').read_text()
    tests = """
INSERT INTO source_annotation_review.run_manifest VALUES ('a',repeat('a',64),repeat('b',64),1),('b',repeat('c',64),repeat('b',64),1);
INSERT INTO source_annotation_review.variant_annotation VALUES ('a',1,'1','VCV000000001',1,repeat('d',64),1,'captured','{}'),('b',1,'2','VCV000000002',1,repeat('e',64),0,'source_empty','{}');
INSERT INTO source_annotation_review.relationship (run_id,variant_key,source_ordinal,raw_attributes,identity_status) VALUES ('a',1,1,'{"Source":"calculated"}','unreviewed');
SELECT source_annotation_review.validate_capture('a');
SELECT source_annotation_review.validate_capture('b');
DO $$ BEGIN
 BEGIN
  INSERT INTO source_annotation_review.relationship (run_id,variant_key,source_ordinal,raw_attributes,identity_status) VALUES ('a',1,1,'{}','unreviewed');
  RAISE EXCEPTION 'Duplicate accepted';
 EXCEPTION WHEN unique_violation THEN NULL; END;
 BEGIN
  INSERT INTO source_annotation_review.relationship (run_id,variant_key,source_ordinal,raw_attributes,identity_status) VALUES ('absent',1,1,'{}','unreviewed');
  RAISE EXCEPTION 'Orphan accepted';
 EXCEPTION WHEN foreign_key_violation THEN NULL; END;
 BEGIN
  UPDATE source_annotation_review.relationship SET quality_credit=TRUE;
  RAISE EXCEPTION 'Quality credit accepted';
 EXCEPTION WHEN check_violation THEN NULL; END;
 BEGIN
  UPDATE source_annotation_review.relationship SET effect_status='approved';
  RAISE EXCEPTION 'Effect approval accepted';
 EXCEPTION WHEN check_violation THEN NULL; END;
 BEGIN
  UPDATE source_annotation_review.relationship SET identity_status='identified';
  RAISE EXCEPTION 'Identity without evidence accepted';
 EXCEPTION WHEN check_violation THEN NULL; END;
 UPDATE source_annotation_review.variant_annotation SET source_entry_count=2 WHERE run_id='a';
 BEGIN
  PERFORM source_annotation_review.validate_capture('a');
 EXCEPTION WHEN raise_exception THEN
  IF SQLERRM <> 'Relationship count or ordinal mismatch' THEN RAISE; END IF;
  RETURN;
 END;
 RAISE EXCEPTION 'Incomplete capture accepted';
END $$;
"""
    base = ['docker','exec','-i','genomeflow_postgres','psql','-U','airflow',
            '-d','genomeflow_acceptance_20261021','-X','-v','ON_ERROR_STOP=1','-At']
    result = subprocess.run(base, input='BEGIN;\n'+ddl+'\n'+tests+'\nROLLBACK;',
                            text=True, capture_output=True, check=True, timeout=60)
    absent = subprocess.run(base, input="SELECT count(*) FROM pg_namespace WHERE nspname='source_annotation_review';",
                            text=True, capture_output=True, check=True, timeout=30)
    if absent.stdout.strip() != '0':
        raise RuntimeError('Draft schema remains after rollback')
    print(json.dumps({'draft_sql_and_constraints':'passed', 'rollback_schema_absent':True,
        'checks':['run_key_isolation','valid_capture','explicit_empty','duplicate_rejected',
                  'orphan_rejected','quality_credit_rejected','effect_approval_rejected',
                  'identity_without_evidence_rejected','incomplete_capture_rejected'],
        'boundary':'staging prototype only; no live migration, full-data backfill or release approval',
        'psql_output':result.stdout}, indent=2))


if __name__ == '__main__':
    main()
