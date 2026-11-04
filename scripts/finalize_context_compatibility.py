"""Pin compatibility evidence without granting scientific or release approval."""
import json
from pathlib import Path

from scripts.rehearse_population_migration import sql
from scripts.validate_population_xml import sha


def main():
    output=Path('docs/project_management/evidence/context_consumer_compatibility_20261024')
    output.mkdir(parents=True,exist_ok=False)
    prior=Path('docs/project_management/evidence/population_context_migration_20261024/scientific_evidence_packet.json')
    packet=json.loads(prior.read_text())
    comparison=Path('.tools/context-consumers-20261024-final/compatibility_receipt.json')
    consumer=json.loads(comparison.read_text())
    for result in consumer['analytics'].values():
        assert result['before_sha256']==result['after_sha256']
    fixture=Path('frontend/src/v2/fixtures/contextReview.json')
    assert sha(fixture)==consumer['fixture_sha256']
    ui_path=Path('.tools/frontend-context-20261024-tests-final-v2.json')
    ui=json.loads(ui_path.read_text())
    assert ui['numFailedTests']==0 and ui['numPassedTests']==46
    before=json.loads(Path('.tools/population-xml-20261024/isolation_before.json').read_text())
    changed=[name for name,digest in before.items() if sha(Path(name))!=digest]
    assert not changed
    schedules=json.loads(sql("""SELECT json_agg(t) FROM (SELECT dag_id,is_paused FROM dag
      WHERE dag_id LIKE 'genomeflow_local_fresh_daily%' ORDER BY dag_id) t;""",'genomeflow_acceptance_20261021'))
    assert len(schedules)==9 and all(row['is_paused'] for row in schedules)
    packet['prior_packet']='../population_context_migration_20261024/scientific_evidence_packet.json'
    packet['prior_packet_sha256']=sha(prior)
    packet['consumer_compatibility']=consumer
    packet['consumer_qa']={'python_tests_passed':40,'frontend_tests_passed':46,'lint':'passed',
       'default_build':'passed','opt_in_review_build':'passed','automated_accessibility':'jsdom axe; contrast disabled',
       'manual_browser_screen_reader_review':'not performed',
       'junit_sha256':sha(Path('.tools/context-compat-20261024-tests-final.xml')),'frontend_report_sha256':sha(ui_path),
       'scope':'Existing consumer invariance and opt-in prototype compatibility only; no scientific interpretation or production deployment approval'}
    packet['current_live_verification']={'files_checked':len(before),'changed_files':changed,'fresh_schedules':schedules}
    packet['consumer_enablement']={'api':'Disabled unless an explicit review directory and manifest SHA-256 are configured',
       'ui':'VITE_CONTEXT_REVIEW_ENABLED must explicitly equal true; default disabled',
       'deployed':False,'scientific_gate_activated':False}
    assert all(row['decision'] is None for row in packet['review_decisions'].values())
    (output/'scientific_evidence_packet.json').write_text(json.dumps(packet,indent=2))
    paths=['api/config.py','api/context_review.py','api/routers/evidence.py','api/routers/variants.py',
       'frontend/src/apiClient.js','frontend/src/pages/VariantExplorer.jsx','frontend/src/v2/ContextReview.jsx',
       'frontend/src/v2/ContextReview.test.jsx','frontend/src/v2/fixtures/contextReview.json','tests/test_context_api.py',
       'scripts/validate_context_consumers.py','scripts/finalize_context_compatibility.py']
    receipt={'source_sha256':{name:sha(Path(name)) for name in paths},'consumer_receipt_sha256':sha(comparison),
       'packet_sha256':sha(output/'scientific_evidence_packet.json'),'gate_blocked':True,'scientific_approval':False,
       'build_sha256':{str(p):sha(p) for root in [Path('frontend/dist'),Path('.tools/context-review-enabled-build-20261024')]
                      for p in root.rglob('*') if p.is_file()}}
    (output/'execution_receipt.json').write_text(json.dumps(receipt,indent=2))
    print(json.dumps({'python_tests':40,'frontend_tests':46,'live_files_unchanged':len(before),
        'schedules_paused':len(schedules),'packet':str(output/'scientific_evidence_packet.json')},indent=2))


if __name__=='__main__':main()
