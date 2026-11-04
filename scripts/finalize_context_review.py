"""Read-only post-rehearsal checks and a new unsigned scientific packet revision."""
import json
from pathlib import Path

from scripts.rehearse_population_migration import sql
from scripts.validate_population_xml import sha


def main():
    source=Path('.tools/context-migration-20261024')
    database='genomeflow_context_review_20261024'
    isolated=json.loads(sql("""SELECT json_build_object(
     'runs',(SELECT json_agg(run_id) FROM source_annotation_review.run_manifest),
     'relationships',(SELECT count(*) FROM source_annotation_review.relationship),
     'extended_columns',(SELECT count(*) FROM information_schema.columns WHERE table_schema='source_annotation_review'
       AND table_name='relationship' AND column_name IN ('relationship_context','identity_reasons','reference_evidence')),
     'context_functions',(SELECT count(*) FROM information_schema.routines WHERE routine_schema='source_annotation_review'
       AND routine_name='validate_context_run'));""",database))
    assert isolated['runs']==['legacy-v1'] and isolated['relationships']==508299
    assert isolated['extended_columns']==0 and isolated['context_functions']==0
    schedules=json.loads(sql("""SELECT json_agg(t) FROM (SELECT dag_id,is_paused FROM dag
      WHERE dag_id LIKE 'genomeflow_local_fresh_daily%' ORDER BY dag_id) t;""",'genomeflow_acceptance_20261021'))
    assert len(schedules)==9 and all(row['is_paused'] for row in schedules)
    checks={'isolated':isolated,'fresh_schedules':schedules}
    (source/'post_rollback_checks.json').write_text(json.dumps(checks,indent=2))
    receipt=json.loads((source/'migration_rehearsal.json').read_text())
    for name,digest in receipt['input_artifacts'].items():
        if sha(Path(name))!=digest:raise ValueError('Reviewed source artifact changed')
    before=json.loads(Path('.tools/population-xml-20261024/isolation_before.json').read_text())
    changed=[name for name,digest in before.items() if sha(Path(name))!=digest]
    if changed:raise ValueError('Live data or gate controls changed')
    prior=Path('docs/project_management/evidence/population_shapes_20261024/scientific_evidence_packet.json')
    packet=json.loads(prior.read_text())
    packet['prior_packet_sha256']=sha(prior)
    packet['prior_packet']='../population_shapes_20261024/scientific_evidence_packet.json'
    packet['context_migration_rehearsal']=receipt
    packet['post_rollback_verification']=checks
    packet['live_file_verification']={'files_checked':len(before),'changed_files':changed}
    packet['migration_boundary']='New relationship context, reasons and reference evidence fields passed full isolated v1-to-v2 migration/backfill and v1 rollback. Production migration, service compatibility and scientific activation remain unapproved.'
    packet['qa']={'focused_tests_passed':93,'junit_sha256':sha(Path('.tools/context-migration-20261024-tests-final.xml')),
      'findings':[
       'Reference GeneID was a lookup index omitted from stored JSON. Every v2 evidence object was independently checked against the pinned reference by raw GeneID; original fields preserved.',
       'Initial bulk validation exceeded 120 seconds. Query was cancelled in the isolated database; uncommitted backfill rolled back. Aborted rows were vacuumed, bulk statistics refreshed and session work memory bounded before successful retry.',
       'SET command output interfered with the resume guard. Output parsing fixed and regression-tested; v1-only recovery guard remained enforced.']}
    packet['gate_blocked']=True
    if any(value.get('decision') is not None for value in packet['review_decisions'].values()):
        raise ValueError('Do not overwrite reviewer decisions')
    output=Path('docs/project_management/evidence/population_context_migration_20261024')
    output.mkdir(parents=True,exist_ok=False)
    (output/'scientific_evidence_packet.json').write_text(json.dumps(packet,indent=2))
    files=['data_modeling/source_annotation_context_review.sql','scripts/rehearse_context_migration.py',
           'scripts/finalize_context_review.py','tests/test_context_migration.py']
    (output/'execution_receipt.json').write_text(json.dumps({'source_sha256':{name:sha(Path(name)) for name in files},
       'raw_rehearsal_receipt_sha256':sha(source/'migration_rehearsal.json'),
       'packet_sha256':sha(output/'scientific_evidence_packet.json'),'gate_blocked':True,'scientific_approval':False},indent=2))
    print(json.dumps({'post_rollback':isolated,'schedules_paused':len(schedules),'files_unchanged':len(before),
       'packet':str(output/'scientific_evidence_packet.json')},indent=2))


if __name__=='__main__':main()
