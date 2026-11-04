"""Seal deployment evidence with unresolved performance and science gates."""
import json
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

from scripts.rehearse_population_migration import sql
from scripts.validate_population_xml import sha


def main():
    raw = Path('.tools/context-deployment-20261024')
    output = Path('docs/project_management/evidence/context_deployment_20261024')
    if output.exists() and any(output.iterdir()):
        raise ValueError('Review evidence already populated; do not overwrite')
    output.mkdir(parents=True, exist_ok=True)
    def read(name):
        return json.loads((raw / name).read_text(encoding='utf-8-sig'))
    prior = Path('docs/project_management/evidence/context_browser_integration_20261024/scientific_evidence_packet.json')
    packet = json.loads(prior.read_text())
    assert packet['gate_blocked'] is True
    assert all(row['decision'] is None for row in packet['review_decisions'].values())
    suites = ET.parse(raw / 'python-tests-final.xml').getroot().findall('testsuite')
    assert sum(int(s.attrib['tests']) for s in suites) == 43
    assert all(int(s.attrib.get('errors', 0)) + int(s.attrib.get('failures', 0)) + int(s.attrib.get('skipped', 0)) == 0 for s in suites)
    assert read('http_acceptance.json')['assertions_passed']
    assert all(row['equal'] for row in read('fixture_equivalence.json'))
    lifecycle = read('candidate-cache_lifecycle_receipt.json')
    assert lifecycle['completed'] and lifecycle['config_restored']
    assert lifecycle['original_relationship_sha256'] == lifecycle['restored_relationship_sha256']
    assert lifecycle['original_relationship_sha256'] == sha(Path('.tools/population-shapes-20261024/relationships.parquet'))
    for left, right in zip(read('candidate-cached-before-mutation_state.json'), read('candidate-cached-after-disk-mutation_state.json'), strict=True):
        assert left['path'] == right['path'] and left['body_sha256'] == right['body_sha256']
    for name, digest in read('candidate-baked-source.json').items():
        assert sha(Path(name)) == digest
    assert not any(row['vulns'] for row in read('pip-audit-api-patched.json')['dependencies'])
    assert read('npm-audit-runtime.json')['metadata']['vulnerabilities']['total'] == 0
    assert not read('bandit-api.json')['results']
    controls = read('runtime_controls.json')
    assert all(row['readonly_rootfs'] and not row['privileged'] for row in controls)
    assert all('no-new-privileges:true' in row['security_opt'] for row in controls)
    assert all(not any(row['published_ports'].values()) for row in controls)
    assert read('network_controls.json')['internal']
    assert not read('cleanup.json')['remaining_project_containers']
    assert not read('cleanup.json')['remaining_project_networks']
    memory = dict(line.split() for line in (raw / 'candidate-memory-events.txt').read_text(encoding='utf-8-sig').splitlines())
    assert memory['oom_kill'] == '0' and memory['max'] == '0'
    performance = {name: read(name + '_performance.json')['summary'] for name in ['candidate-cold', 'candidate-warm', 'candidate-population']}
    assert all(row['errors'] == 0 for row in performance.values())
    # Never turn the failed provisional target into a passing release claim.
    assert performance['candidate-warm']['engineering_guardrails']['warm_p95_under_1000ms'] is False
    before = json.loads(Path('.tools/population-xml-20261024/isolation_before.json').read_text())
    changed = [name for name, digest in before.items() if sha(Path(name)) != digest]
    assert not changed
    schedules = json.loads(sql("""SELECT json_agg(t) FROM (SELECT dag_id,is_paused FROM dag
        WHERE dag_id LIKE 'genomeflow_local_fresh_daily%' ORDER BY dag_id) t;""", 'genomeflow_acceptance_20261021'))
    assert len(schedules) == 9 and all(row['is_paused'] for row in schedules)
    identities = read('existing-service-identity.json')
    assert all(row['running'] for row in identities)
    parent = read('runtime_identity.json')
    assert identities[0]['image'] == parent['api_image'] and identities[1]['image'] == parent['frontend_image']
    files = [p for p in raw.iterdir() if p.is_file()]
    for path in files:
        shutil.copy2(path, output / path.name)
    packet['prior_packet'] = '../context_browser_integration_20261024/scientific_evidence_packet.json'
    packet['prior_packet_sha256'] = sha(prior)
    packet['deployment_validation'] = {
        'date_local': '2026-10-24', 'scope': 'Isolated internal Docker nginx/two-worker API candidate; no production rollout',
        'candidate_image': read('patched-image-identity.json'), 'runtime_controls': controls,
        'security_http_acceptance': read('http_acceptance.json'), 'cache_lifecycle': lifecycle,
        'python_tests_passed': 43, 'api_fixtures_equal': read('fixture_equivalence.json'),
        'scans': {'bandit_medium_high_findings': 0, 'patched_api_lock_known_advisories': 0,
                  'baseline_api_lock_known_advisories': sum(len(row['vulns']) for row in read('pip-audit-api.json')['dependencies']),
                  'frontend_runtime_npm_findings': 0, 'full_os_image_scan': 'not performed', 'independent_penetration_test': 'not performed'},
        'performance': performance, 'performance_acceptance': 'pending; PERF-01 provisional warm p95 target unmet',
        'candidate_memory_events': memory, 'candidate_memory_peak_bytes': int((raw / 'candidate-memory-peak.txt').read_text(encoding='utf-8-sig')),
        'required_technical_decision': 'Deployment owner to define latency/concurrency/resource budget; independent QA to qualify on intended hardware',
        'production_deployed': False, 'gate_blocked': True, 'scientific_approval': False,
    }
    packet['current_live_verification'] = {'files_checked': len(before), 'changed_files': changed, 'fresh_schedules': schedules}
    packet['scientific_approval'] = False
    (output / 'scientific_evidence_packet.json').write_text(json.dumps(packet, indent=2))
    sources = ['api/main.py', 'api/context_review.py', 'docker/nginx.conf', 'requirements-api.lock.txt',
               'tests/test_api.py', 'tests/test_context_api.py', 'scripts/validate_context_deployment.py',
               'scripts/rehearse_deployment_cache.py', 'scripts/finalize_context_deployment.py',
               'docs/project_management/context_deployment_validation_20261024.md']
    receipt = {'source_sha256': {name: sha(Path(name)) for name in sources},
               'artifact_sha256': {p.name: sha(output / p.name) for p in files},
               'candidate_build_sha256': {str(p): sha(p) for p in (raw / 'patched-image').rglob('*') if p.is_file()},
               'packet_sha256': sha(output / 'scientific_evidence_packet.json'),
               'gate_blocked': True, 'scientific_approval': False, 'performance_acceptance': 'pending PERF-01'}
    (output / 'execution_receipt.json').write_text(json.dumps(receipt, indent=2))
    print(json.dumps({'python_tests': 43, 'live_files_unchanged': len(before), 'fresh_schedules_paused': len(schedules),
                      'performance': 'pending PERF-01', 'packet': str(output / 'scientific_evidence_packet.json')}, indent=2))


if __name__ == '__main__':
    main()
