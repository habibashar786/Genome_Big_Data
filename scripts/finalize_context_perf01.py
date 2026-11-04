"""Seal local PERF-01 resolution without scientific or release activation."""
import json
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

from scripts.rehearse_population_migration import sql
from scripts.validate_population_xml import sha


def main():
    raw = Path('.tools/context-perf01-20261024')
    output = Path('docs/project_management/evidence/context_perf01_20261024')
    if output.exists() and any(output.iterdir()):
        raise ValueError('Review evidence already populated; do not overwrite')
    output.mkdir(parents=True, exist_ok=True)
    def read(name):
        return json.loads((raw / name).read_text(encoding='utf-8-sig'))
    prior = Path('docs/project_management/evidence/context_deployment_20261024/scientific_evidence_packet.json')
    packet = json.loads(prior.read_text())
    assert packet['gate_blocked'] and packet['scientific_approval'] is False
    assert all(row['decision'] is None for row in packet['review_decisions'].values())
    suites = ET.parse(raw / 'python-tests.xml').getroot().findall('testsuite')
    assert sum(int(s.attrib['tests']) for s in suites) == 44
    assert all(int(s.attrib.get('errors', 0)) + int(s.attrib.get('failures', 0)) + int(s.attrib.get('skipped', 0)) == 0 for s in suites)
    ui = read('frontend-tests.json')
    assert ui['success'] and ui['numPassedTests'] == 46 and ui['numFailedTests'] == 0
    labels = ['production-cold', 'production-warm-1', 'production-population-1', 'production-sustained']
    performance = {}
    for name in labels:
        data = read(name + '_performance.json')
        summary = data['summary']
        assert summary['errors'] == 0 and summary['concurrency'] == 8
        assert all(summary['engineering_guardrails'].values())
        assert not any(k.lower() == 'server-timing' for row in data['requests'] for k, _ in row['headers'])
        assert all(row['review_state']['gate_blocked'] and not row['review_state']['scientific_approval'] for row in data['requests'])
        client = read(name + '_client.json')
        assert client['ssl_context_creations'] == 1 and client['created_contexts_verify_certificates']
        assert client['tls_verification_disabled'] is False and client['initialization_outside_measurement_ms'] > 0
        performance[name] = summary
    assert performance['production-sustained']['requests'] == 960
    assert read('candidate-init-race_client.json')['ssl_context_creations'] == 8
    before_profile = read('baseline-reader-profile.json')['requests']
    after_profile = read('final-reader-profile.json')['requests']
    assert len(before_profile) == len(after_profile) == 120
    assert all(a['body_sha256'] == b['body_sha256'] for a, b in zip(before_profile, after_profile, strict=True))
    coverage = read('selection_equivalence.json')
    assert coverage['annotations']['rows_checked'] == 49981 and coverage['annotations']['positions_equal']
    assert coverage['relationships']['rows_checked'] == 508451 and coverage['relationships']['positions_equal']
    consumer = read('consumers/compatibility_receipt.json')
    old_consumer = json.loads(Path('.tools/context-consumers-20261024-final/compatibility_receipt.json').read_text())
    assert consumer == old_consumer
    assert sha(raw / 'consumer-ui-fixture.json') == sha(Path('frontend/src/v2/fixtures/contextReview.json')) == consumer['fixture_sha256']
    assert read('http_acceptance.json')['assertions_passed']
    assert all(row['equal'] for row in read('fixture_equivalence.json'))
    cache = read('final-cache_lifecycle_receipt.json')
    assert cache['completed'] and cache['config_restored']
    assert cache['original_relationship_sha256'] == cache['restored_relationship_sha256'] == sha(raw / 'snapshot/relationships.parquet')
    for a, b in zip(read('final-cached-before-mutation_state.json'), read('final-cached-after-disk-mutation_state.json'), strict=True):
        assert a['path'] == b['path'] and a['body_sha256'] == b['body_sha256']
    for name, digest in read('baked_source.json').items():
        assert sha(Path(name)) == digest
    controls = read('runtime_controls.json')
    assert 'api.main:app' in controls[0]['command'] and controls[0]['nano_cpus'] == 4000000000
    assert controls[0]['memory_limit_bytes'] == 3 * 1024**3
    assert all(row['readonly_rootfs'] and not row['privileged'] and not any(row['published_ports'].values()) for row in controls)
    assert read('network_controls.json')['internal']
    memory = dict(line.split() for line in (raw / 'qualification-memory-events.txt').read_text(encoding='utf-8-sig').splitlines())
    assert memory['max'] == memory['oom_kill'] == '0'
    assert not read('bandit-api.json')['results'] and not read('bandit-api.json')['errors']
    assert not read('cleanup.json')['remaining_containers'] and not read('cleanup.json')['remaining_networks']
    before = json.loads(Path('.tools/population-xml-20261024/isolation_before.json').read_text())
    changed = [name for name, digest in before.items() if sha(Path(name)) != digest]
    assert not changed
    schedules = json.loads(sql("""SELECT json_agg(t) FROM (SELECT dag_id,is_paused FROM dag
        WHERE dag_id LIKE 'genomeflow_local_fresh_daily%' ORDER BY dag_id) t;""", 'genomeflow_acceptance_20261021'))
    assert len(schedules) == 9 and all(row['is_paused'] for row in schedules)
    assert read('existing-service-identity.json') == json.loads(Path('.tools/context-deployment-20261024/existing-service-identity.json').read_text())
    # Prior package results are carried forward only because dependency pins did not change.
    prior_receipt = json.loads(Path('docs/project_management/evidence/context_deployment_20261024/execution_receipt.json').read_text())
    assert sha(Path('requirements-api.lock.txt')) == prior_receipt['source_sha256']['requirements-api.lock.txt']
    files = [p for p in raw.iterdir() if p.is_file()]
    for path in files:
        shutil.copy2(path, output / path.name)
    shutil.copy2(raw / 'consumers/compatibility_receipt.json', output / 'consumer_compatibility.json')
    packet['prior_packet'] = '../context_deployment_20261024/scientific_evidence_packet.json'
    packet['prior_packet_sha256'] = sha(prior)
    packet['perf01_resolution'] = {
        'status': 'resolved_local_engineering_qualification', 'independent_release_approval': False,
        'root_causes': ['Arrow integer gathers copied large buffers; zero-copy contiguous/empty slices now used',
                        'Concurrent default urllib opener initialization built eight HTTPS contexts; initialize once before timed workers'],
        'measurement_boundary': 'Client initialization recorded separately; API cold loading and all HTTP request work measured; TLS verification retained',
        'profile_comparison': read('profile_comparison.json'), 'performance': performance,
        'selection_equivalence': coverage, 'consumer_compatibility': consumer,
        'python_tests_passed': 44, 'frontend_tests_passed': 46, 'http_acceptance': read('http_acceptance.json'),
        'cache_lifecycle': cache, 'bandit_medium_high_findings': 0,
        'candidate_image': read('image_identity.json'), 'runtime_controls': controls,
        'memory_events': memory, 'memory_peak_bytes': int((raw / 'qualification-memory-peak.txt').read_text(encoding='utf-8-sig')),
        'deployment_scope': 'Internal isolated Docker; production entrypoint; no active rollout',
        'release_boundary': 'Independent intended-host SLA/resource/soak/security acceptance still required',
        'gate_blocked': True, 'scientific_approval': False,
    }
    current = packet['deployment_validation']
    current.update({'candidate_image': read('image_identity.json'), 'runtime_controls': controls, 'performance': performance,
        'performance_acceptance': 'PERF-01 resolved for isolated engineering qualification; independent release approval pending',
        'python_tests_passed': 44, 'frontend_tests_passed': 46, 'cache_lifecycle': cache,
        'candidate_memory_events': memory, 'candidate_memory_peak_bytes': packet['perf01_resolution']['memory_peak_bytes'],
        'required_technical_decision': 'Independent intended-host release/SLA/workload qualification; local PERF-01 criterion passed'})
    current['scans']['current_api_bandit'] = 'No medium/high findings; fresh scan'
    current['scans']['dependency_audit_provenance'] = 'Retained prior pinned-package audit; dependency lock hash unchanged'
    packet['current_live_verification'] = {'files_checked': len(before), 'changed_files': changed, 'fresh_schedules': schedules}
    (output / 'scientific_evidence_packet.json').write_text(json.dumps(packet, indent=2))
    sources = ['api/context_review.py', 'tests/test_context_api.py', 'scripts/validate_context_deployment.py',
        'scripts/validate_context_perf01.py', 'scripts/profile_context_review.py', 'scripts/profile_context_client.py',
        'scripts/verify_context_selections.py', 'scripts/validate_context_consumers.py', 'scripts/finalize_context_perf01.py',
        'docs/project_management/context_perf01_resolution_20261024.md', 'requirements-api.lock.txt']
    receipt = {'source_sha256': {name: sha(Path(name)) for name in sources},
        'artifact_sha256': {p.name: sha(output / p.name) for p in files},
        'consumer_receipt_sha256': sha(output / 'consumer_compatibility.json'),
        'candidate_build_sha256': {str(p): sha(p) for p in (raw / 'candidate-image').rglob('*') if p.is_file()},
        'packet_sha256': sha(output / 'scientific_evidence_packet.json'),
        'performance_status': 'resolved_local_engineering_qualification', 'independent_release_approval': False,
        'gate_blocked': True, 'scientific_approval': False}
    (output / 'execution_receipt.json').write_text(json.dumps(receipt, indent=2))
    print(json.dumps({'python_tests': 44, 'frontend_tests': 46, 'live_files_unchanged': len(before),
        'paused_schedules': len(schedules), 'PERF-01': 'resolved locally; independent release/scientific approval pending',
        'packet': str(output / 'scientific_evidence_packet.json')}, indent=2))


if __name__ == '__main__': main()
