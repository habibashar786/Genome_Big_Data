"""Pin local browser integration evidence; never activate a scientific gate."""
import json
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

from scripts.rehearse_population_migration import sql
from scripts.validate_population_xml import sha


def main():
    raw = Path('.tools/browser-context-review-20261024')
    output = Path('docs/project_management/evidence/context_browser_integration_20261024')
    if output.exists() and any(output.iterdir()):
        raise ValueError('Evidence output already populated; do not overwrite review evidence')
    output.mkdir(parents=True, exist_ok=True)
    prior = Path('docs/project_management/evidence/context_consumer_compatibility_20261024/scientific_evidence_packet.json')
    packet = json.loads(prior.read_text())
    assert packet['gate_blocked'] is True
    assert all(row['decision'] is None for row in packet['review_decisions'].values())
    ui = json.loads((raw / 'frontend-tests.json').read_text())
    assert ui['success'] and ui['numFailedTests'] == 0 and ui['numPassedTests'] == 46
    suites = ET.parse(raw / 'python-tests.xml').getroot().findall('testsuite')
    assert sum(int(s.attrib['tests']) for s in suites) == 40
    assert all(int(s.attrib.get('failures', 0)) + int(s.attrib.get('errors', 0)) + int(s.attrib.get('skipped', 0)) == 0 for s in suites)
    audit_names = ['desktop-haplotype-audit.json', 'mobile-included-audit.json',
                   'tablet-haplotype-audit.json', 'desktop-final-context-audit.json']
    audits = {}
    for name in audit_names:
        data = json.loads((raw / name).read_text())
        assert not data['violations']
        # The first harness revision audited the full page before scope selection existed.
        scope = data.get('scope', 'page' if name == 'desktop-haplotype-audit.json' else None)
        assert scope in {'page', 'context'}
        audits[name] = {'scope': scope, 'viewport': data['viewport'],
                       'violations': len(data['violations']), 'incomplete_rules': len(data['incomplete']),
                       'incomplete_nodes': sum(len(row['nodes']) for row in data['incomplete'])}
    assert audits['desktop-final-context-audit.json']['incomplete_rules'] == 0
    requests = json.loads((raw / 'browser-requests.json').read_text())
    successes = [r for r in requests if r.get('status') == 200]
    expected_pin = sha(Path('.tools/population-shapes-20261024/validation_summary.json'))
    assert all(r['gate_blocked'] is True and r['scientific_approval'] is False and r['manifest_sha256'] == expected_pin for r in successes)
    assert any(r.get('status') == 404 for r in requests)
    assert any(r.get('status') == 502 for r in requests)
    assert any(r['variation_id'] == '3572' and r['offset'] == 50 and r['relationships_returned'] == 50 for r in successes)
    for name, digest in packet['consumer_compatibility']['source_artifacts'].items():
        assert sha(Path('.tools/population-shapes-20261024') / name) == digest
    before = json.loads(Path('.tools/population-xml-20261024/isolation_before.json').read_text())
    changed = [name for name, digest in before.items() if sha(Path(name)) != digest]
    assert not changed
    schedules = json.loads(sql("""SELECT json_agg(t) FROM (SELECT dag_id,is_paused FROM dag
      WHERE dag_id LIKE 'genomeflow_local_fresh_daily%' ORDER BY dag_id) t;""", 'genomeflow_acceptance_20261021'))
    assert len(schedules) == 9 and all(row['is_paused'] for row in schedules)
    cleanup = json.loads((raw / 'cleanup.json').read_text(encoding='utf-8-sig'))
    assert cleanup['review_listeners_remaining'] == 0 and cleanup['viewport_reset'] and cleanup['browser_tab_closed']
    default_js = '\n'.join(p.read_text(encoding='utf-8') for p in Path('frontend/dist/assets').glob('*.js'))
    enabled_js = '\n'.join(p.read_text(encoding='utf-8') for p in (raw / 'enabled-build/assets').glob('*.js'))
    assert 'Gate blocked · Independent approval pending' not in default_js
    assert 'Gate blocked · Independent approval pending' in enabled_js
    assert 'Browser validation controls' not in default_js and 'Browser validation controls' not in enabled_js
    evidence_files = [p for p in raw.iterdir() if p.is_file()]
    for path in evidence_files:
        shutil.copy2(path, output / path.name)
    packet['prior_packet'] = '../context_consumer_compatibility_20261024/scientific_evidence_packet.json'
    packet['prior_packet_sha256'] = sha(prior)
    packet['browser_integration'] = {
        'transport': 'Real in-app browser -> loopback Vite 5184 proxy -> loopback Uvicorn/FastAPI 8094 -> hash-pinned review Parquet',
        'mocks': False, 'production_deployment': False, 'database_reader': False,
        'summary': json.loads((raw / 'browser-summary.json').read_text()),
        'audits': audits, 'observed_requests': len(requests), 'successful_requests': len(successes),
        'request_receipt': 'browser-requests.json', 'cases': 'browser-cases.json',
        'accessibility_standard_tags': ['wcag2a', 'wcag2aa', 'wcag21aa'],
        'scope_note': 'Automated browser checks and keyboard/visual observations; no blanket WCAG certification or spoken screen-reader acceptance.',
        'computed_mobile_contrast': {'receipt': 'mobile-computed-contrast.json', 'method': 'Computed rendered-style bound, not pixel certification'},
        'qa_fixes': ['44 CSS pixel minimum input/button height and wrapping form',
                     'Wrapping snapshot hash and single-column mobile metadata',
                     'Named keyboard-focusable horizontal table region',
                     'Atomic status announcement with VariationID and pagination range'],
        'python_tests_passed': 40, 'frontend_tests_passed': 46, 'lint': 'passed',
        'default_build': 'passed; review disabled', 'opt_in_build': 'passed; isolated output',
        'test_harness_excluded_from_both_builds': True, 'cleanup': cleanup,
        'gate_blocked': True, 'scientific_approval': False,
    }
    packet['current_live_verification'] = {'files_checked': len(before), 'changed_files': changed, 'fresh_schedules': schedules}
    (output / 'scientific_evidence_packet.json').write_text(json.dumps(packet, indent=2))
    paths = ['scripts/run_browser_review_api.py', 'scripts/finalize_browser_context_review.py',
             'frontend/vite.review.config.js', 'frontend/src/browserReviewAudit.js',
             'frontend/src/v2/ContextReview.jsx', 'frontend/src/v2/ContextReview.test.jsx',
             'frontend/src/index.css', 'frontend/src/v2/fixtures/contextReview.json',
             'api/context_review.py', 'api/routers/evidence.py',
             'docs/project_management/context_browser_integration_review_20261024.md']
    receipt = {'source_sha256': {name: sha(Path(name)) for name in paths},
               'evidence_sha256': {p.name: sha(output / p.name) for p in evidence_files},
               'packet_sha256': sha(output / 'scientific_evidence_packet.json'),
               'build_sha256': {str(p): sha(p) for root in [Path('frontend/dist'), raw / 'enabled-build'] for p in root.rglob('*') if p.is_file()},
               'gate_blocked': True, 'scientific_approval': False}
    (output / 'execution_receipt.json').write_text(json.dumps(receipt, indent=2))
    print(json.dumps({'tests': [40, 46], 'live_files_unchanged': len(before), 'paused_schedules': len(schedules),
                      'audits': audits, 'packet': str(output / 'scientific_evidence_packet.json')}, indent=2))


if __name__ == '__main__':
    main()
