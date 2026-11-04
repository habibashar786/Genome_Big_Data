"""Seal OS/accessibility candidate evidence without activation or approval."""
import collections
import hashlib
import json
import re
import shutil
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / '.tools/context-os-a11y-20261024'
OUT = ROOT / 'docs/project_management/evidence/context_os_accessibility_20261024'


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False), encoding='utf-8')


def docker(*args):
    return subprocess.check_output(['docker', *args], text=True).strip()


def scan(name):
    rules = read(RAW / name)['runs'][0]['tool']['driver']['rules']
    findings = [{'id': r['id'], **r['properties'], 'source': r['helpUri'],
                 'reviewer': None, 'decision': None,
                 'disposition': 'Independent security disposition pending; no suppression applied'} for r in rules]
    return {'file': name, 'sha256': sha(RAW / name), 'advisories': len(rules),
            'packages': len({p for r in rules for p in r['properties']['purls']}),
            'severity': dict(collections.Counter(r['properties']['cvssV3_severity'] for r in rules)),
            'fixed_version_reported': sum(r['properties'].get('fixed_version') not in [None, '', 'not fixed'] for r in rules),
            'findings': findings}


def main():
    if OUT.exists():
        raise ValueError('Do not overwrite a sealed evidence directory')
    prior = ROOT / 'docs/project_management/evidence/context_perf01_20261024/scientific_evidence_packet.json'
    packet = read(prior)
    assert packet['gate_blocked'] and packet['scientific_approval'] is False
    assert all(r['decision'] is None and r['reviewer'] is None for r in packet['review_decisions'].values())
    old_bundle = read(ROOT / 'docs/project_management/evidence/scientific_handoff_20261024/review_bundle.json')
    assert all(sha(ROOT / p) == h for p, h in old_bundle['artifacts_sha256'].items())
    old_handoff = ROOT / 'docs/project_management/scientific_review_handoff_20261024.md'
    assert sha(old_handoff) == old_bundle['handoff_sha256']
    policy = read(ROOT / 'contracts/source_annotation_shapes_policy.draft.json')
    assert policy['effective'] is False and policy['activation']['automatic_activation'] is False
    live_pins = read(ROOT / '.tools/population-xml-20261024/isolation_before.json')
    changed = [p for p, h in live_pins.items() if sha(ROOT / p) != h]
    assert len(live_pins) == 100 and not changed, changed
    query = "SELECT json_agg(t) FROM (SELECT dag_id,is_paused FROM dag WHERE dag_id LIKE 'genomeflow_local_fresh_daily%' ORDER BY dag_id) t;"
    schedules = json.loads(subprocess.check_output(['docker', 'exec', '-i', 'genomeflow_postgres', 'psql', '-X', '-U', 'airflow', '-d', 'genomeflow_acceptance_20261021', '-v', 'ON_ERROR_STOP=1', '-At', '-c', query], text=True))
    assert len(schedules) == 9 and all(r['is_paused'] for r in schedules)
    existing = [{'name': d['Name'], 'id': d['Id'], 'image': d['Image'], 'started': d['State']['StartedAt']}
                for d in json.loads(docker('inspect', *docker('ps', '-q').splitlines()))]
    assert sorted(existing, key=lambda r: r['id']) == sorted(read(RAW / 'existing_services_before.json'), key=lambda r: r['id'])
    assert not docker('ps', '-a', '-q', '--filter', 'label=com.docker.compose.project=genomeflow-context-os-a11y-20261024')
    assert not docker('network', 'ls', '-q', '--filter', 'label=com.docker.compose.project=genomeflow-context-os-a11y-20261024')
    baked = read(RAW / 'baked-api-source.json')
    assert all(sha(ROOT / p) == h for p, h in baked.items())
    suites = ET.parse(RAW / 'python-tests-supported.xml').getroot().findall('testsuite')
    assert sum(int(s.attrib['tests']) for s in suites) == 44
    assert all(int(s.attrib.get(k, 0)) == 0 for s in suites for k in ['failures', 'errors', 'skipped'])
    ui = read(RAW / 'frontend-tests-final.json')
    assert ui['success'] and ui['numPassedTests'] == 47 and ui['numFailedTests'] == 0
    assert all(r['equal'] for r in read(RAW / 'fixture_equivalence.json'))
    assert read(RAW / 'http_acceptance.json')['assertions_passed']
    assert 'No broken requirements found' in (RAW / 'pip-check.txt').read_text(encoding='utf-8-sig')
    scans = {name: scan(file) for name, file in {
        'api_before': 'api-os-before.sarif.json', 'frontend_before': 'frontend-os-before.sarif.json',
        'api_final': 'api-os-after.sarif.json', 'frontend_final': 'frontend-os-release-candidate.sarif.json'}.items()}
    assert [scans[n]['advisories'] for n in scans] == [68, 183, 28, 1]
    assert scans['api_final']['fixed_version_reported'] == 0
    assert scans['frontend_final']['findings'][0]['id'] == 'CVE-2026-107891'
    positive, other = [], []
    for file in sorted(RAW.glob('browser-audit-*.json')):
        audit = read(file)
        row = {'file': file.name, 'sha256': sha(file), 'viewport': audit['viewport'], 'scope': audit['scope'],
               'violations': len(audit['violations']),
               'incomplete': [{'id': v['id'], 'nodes': len(v['nodes'])} for v in audit['incomplete']]}
        text = audit.get('context_result')
        if text and audit['scope'] == 'context':
            identity = re.search(r'VariationID\s+(\d+)', text).group(1)
            request = audit['context_requests'][-1]
            assert identity == request['variation_id']
            assert request['gate_blocked'] and request['scientific_approval'] is False
            assert not audit['violations'] and not audit['incomplete']
            row.update(variation_id=identity, offset=request['offset'], bound_to_real_api=True)
            positive.append(row)
        else:
            other.append(row)
    assert len(positive) == 19
    for width in [390, 769, 1280]:
        rows = [r for r in positive if r['viewport']['width'] == width]
        assert len(rows) == 6 and any(r['offset'] == 50 for r in rows)
    page_rows = [r for r in other if r['scope'] == 'page']
    assert not page_rows[-2]['violations'] and not page_rows[-2]['incomplete']  # final desktop
    assert page_rows[-1]['incomplete'] and not page_rows[-1]['violations']  # final narrow legacy table
    reflow = read(RAW / 'reflow-320.json')
    assert not reflow['pageOverflow'] and not reflow['contextOverflow']
    assert all(r['height'] >= 43.9 for r in reflow['controls'])
    keyboard = read(RAW / 'mobile-variant-table-keyboard-final.json')
    assert keyboard['focused'] and keyboard['scrollLeft'] > 0
    accessibility = {'bound_positive_context_audits': positive, 'other_and_preliminary_audits': other,
                     'positive_context_zero_violations_and_incomplete': 19,
                     'final_desktop_page': page_rows[-2], 'final_mobile_page': page_rows[-1],
                     'reflow': reflow, 'keyboard': keyboard,
                     'native_browser_and_spoken_screen_reader_accepted': False,
                     'native_blocker': 'Computer Use app approval timed out; no native input result or spoken output accepted',
                     'whole_application_accessibility_certified': False}
    warm = read(RAW / 'final-os-warm_performance.json')['summary']
    population = read(RAW / 'final-os-population_performance.json')['summary']
    assert warm['requests'] == 960 and warm['errors'] == 0 and all(warm['engineering_guardrails'].values())
    assert population['requests'] == 96 and population['errors'] == 0 and all(population['engineering_guardrails'].values())
    initial_cold = read(RAW / 'os-cold_performance.json')['summary']
    assert not initial_cold['engineering_guardrails']['cold_max_under_5000ms']
    for row in read(RAW / 'cold_comparison.json'):
        assert all(row['summary']['engineering_guardrails'].values())
    runtime_hosts = [json.loads(line) for line in (RAW / 'runtime-host-config.jsonl').read_text(encoding='utf-8-sig').splitlines() if line.strip()]
    assert all(r['ReadonlyRootfs'] and not r['Privileged'] and not r['PortBindings'] for r in runtime_hosts)
    assert read(RAW / 'network-controls.json')[0]['Internal']
    runtime_images = read(RAW / 'final-image-inspect.json')
    findings = [
        ('SEC-OS-01', 'Independent disposition of vendor-reported unfixed high zlib finding/applicability discrepancy'),
        ('SEC-OS-02', 'Supported musl fixed build/rescan or independent security disposition; pinned repositories offer r3, scanner fixed r6'),
        ('SEC-OS-03', 'Independent assessment of the other 27 remaining Debian advisories'),
        ('A11Y-NATIVE-01', 'Native second-browser and actual spoken screen-reader acceptance; app approval timed out'),
        ('A11Y-LEGACY-01', 'Manual/pixel narrow legacy-table contrast and focus acceptance across scrolling'),
        ('PERF-COLD-01', 'Intended-host cold-load and soak acceptance retaining the initial 5.197 second miss'),
    ]
    open_reviews = [{'id': i, 'required_decision': d, 'reviewer': None, 'decision': None, 'date': None} for i, d in findings]
    isolation = {'live_file_pins_checked': len(live_pins), 'changed_live_files': changed,
                 'existing_services_unchanged': existing, 'schedules': schedules,
                 'isolated_containers_remaining': [], 'isolated_networks_remaining': [],
                 'proposed_contract_effective': False, 'automatic_activation': False,
                 'gate_blocked': True, 'scientific_approval': False}
    write(RAW / 'os_triage.json', scans)
    write(RAW / 'accessibility_summary.json', accessibility)
    write(RAW / 'isolation_verification.json', isolation)
    OUT.mkdir(parents=True)
    for file in RAW.iterdir():
        if file.is_file():
            shutil.copy2(file, OUT / file.name)
    for source, name in [('enabled-build', 'preliminary-build'), ('final-enabled-build', 'production-build')]:
        shutil.copytree(RAW / source, OUT / name)
    source_files = ['Dockerfile', 'Dockerfile.frontend', 'requirements-api.lock.txt',
                    'frontend/src/v2/ContextReview.jsx', 'frontend/src/v2/ContextReview.test.jsx',
                    'frontend/src/pages/VariantExplorer.jsx', 'frontend/src/index.css',
                    'frontend/src/browserReviewAudit.js', 'frontend/vite.review.config.js',
                    'scripts/run_browser_review_api.py', 'scripts/validate_context_deployment.py',
                    'scripts/validate_context_perf01.py', 'scripts/finalize_context_os_accessibility.py', 'docker/nginx.conf', *baked.keys()]
    for name in source_files:
        target = OUT / 'source' / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / name, target)
    qualification = {'status': 'engineering_checks_completed_with_open_release_findings',
                     'scientific_or_release_approval_granted': False,
                     'scans': {k: {a: b for a, b in v.items() if a != 'findings'} for k, v in scans.items()},
                     'candidate_images': [{'id': r['Id'], 'tags': r['RepoTags'], 'digests': r['RepoDigests']} for r in runtime_images],
                     'api_build_boundary': 'Pinned trixie runtime plus prior validated virtualenv/API; root multistage build not executed',
                     'python_tests': 44, 'frontend_tests': 47, 'exact_api_fixtures': 7, 'final_http_probes': 24,
                     'accessibility': {k: v for k, v in accessibility.items() if k not in ['other_and_preliminary_audits', 'bound_positive_context_audits']},
                     'performance': {'final_warm': warm, 'population': population, 'initial_cold_miss': initial_cold,
                                     'diagnostic_restarts_and_baseline': read(RAW / 'cold_comparison.json'),
                                     'release_cold_acceptance': False},
                     'open_release_reviews': open_reviews,
                     'no_active_rollout': True, 'execution_receipt': 'execution_receipt.json'}
    packet['prior_packet'] = '../context_perf01_20261024/scientific_evidence_packet.json'
    packet['prior_packet_sha256'] = sha(prior)
    packet['os_accessibility_validation'] = qualification
    packet['current_live_verification'] = isolation
    packet['latest_technical_evidence'] = 'os_accessibility_validation; inherited milestone fields are historical, not final candidate approval'
    write(OUT / 'scientific_evidence_packet.json', packet)
    reports = ['docs/project_management/context_os_accessibility_review_20261024.md',
               'docs/project_management/scientific_review_handoff_os_a11y_20261024.md']
    receipt = {'date_local': '2026-10-24', 'gate_blocked': True, 'scientific_approval': False,
               'source_sha256': {p: sha(ROOT / p) for p in source_files},
               'report_sha256': {p: sha(ROOT / p) for p in reports},
               'artifact_sha256': {str(p.relative_to(OUT)).replace('\\', '/'): sha(p) for p in OUT.rglob('*') if p.is_file()},
               'prior_packet_sha256': sha(prior), 'historical_handoff_unchanged': True,
               'isolation': isolation, 'open_reviews': open_reviews}
    write(OUT / 'execution_receipt.json', receipt)
    template = {'scientific_approval': False, 'gate_blocked': True,
                'approval_target_sha256': old_bundle['proposed_contract_sha256'],
                'packet_sha256': sha(OUT / 'scientific_evidence_packet.json'),
                'execution_receipt_sha256': sha(OUT / 'execution_receipt.json'),
                'instructions': 'Return a new named, dated, reasoned record with exact scope/restrictions and evidence bindings. No implicit activation.',
                'scientific_decisions': packet['review_decisions'], 'release_decisions': open_reviews}
    write(OUT / 'decision_record.template.json', template)
    bindings = dict(old_bundle['artifacts_sha256'])
    for p in [OUT / 'scientific_evidence_packet.json', OUT / 'execution_receipt.json', OUT / 'decision_record.template.json', *[ROOT / p for p in reports]]:
        bindings[str(p.relative_to(ROOT)).replace('\\', '/')] = sha(p)
    write(OUT / 'review_bundle.json', {'status': 'awaiting_independent_scientific_and_release_review',
          'gate_blocked': True, 'scientific_approval': False,
          'active_policy_sha256': old_bundle['active_policy_sha256'],
          'proposed_contract_sha256': old_bundle['proposed_contract_sha256'],
          'population': old_bundle['population'], 'artifacts_sha256': bindings})
    assert all(sha(ROOT / p) == h for p, h in bindings.items())
    print(json.dumps({'evidence': str(OUT), 'packet_sha256': sha(OUT / 'scientific_evidence_packet.json'),
                      'live_pins': len(live_pins), 'paused_schedules': len(schedules), 'gate_blocked': True,
                      'scientific_decisions_unsigned': 6, 'open_release_reviews': len(open_reviews)}, indent=2))


if __name__ == '__main__':
    main()
