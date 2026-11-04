"""Preserve completed checks and explicitly record interrupted qualification."""
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / '.tools/context-final-20261026'
OUT = ROOT / 'docs/project_management/evidence/context_final_20261026'


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, indent=2), encoding='utf-8')


def docker(*args):
    return subprocess.check_output(['docker', *args], text=True).strip()


def main():
    if OUT.exists():
        raise ValueError('Never overwrite sealed evidence')
    prior = ROOT / 'docs/project_management/evidence/context_followup_20261025/scientific_evidence_packet.json'
    assert sha(prior) == 'fa784b155c1618dc227660a46576375065e24db4951965bbed5a13f0c336064d'
    decisions = read(prior.parent / 'decision_record.template.json')
    assert all(x['decision'] is None for x in decisions['scientific_decisions'].values())
    policy = read(ROOT / 'contracts/source_annotation_shapes_policy.draft.json')
    assert not policy['effective'] and not policy['activation']['automatic_activation']
    pins = read(ROOT / '.tools/population-xml-20261024/isolation_before.json')
    assert len(pins) == 100 and all(sha(ROOT / p) == h for p, h in pins.items())
    rows = json.loads(docker('inspect', *docker('ps', '-q').split()))
    live = [{'name': r['Name'], 'id': r['Id'], 'image': r['Image'], 'started': r['State']['StartedAt']} for r in rows]
    assert sorted(live, key=lambda r:r['id']) == sorted(read(RAW / 'live-before.json'), key=lambda r:r['id'])
    query = "SELECT json_agg(t) FROM (SELECT dag_id,is_paused FROM dag WHERE dag_id LIKE 'genomeflow_local_fresh_daily%' ORDER BY dag_id) t;"
    schedules = json.loads(docker('exec', 'genomeflow_postgres', 'psql', '-X', '-U', 'airflow', '-d', 'genomeflow_acceptance_20261021', '-At', '-c', query))
    assert len(schedules) == 9 and all(x['is_paused'] for x in schedules)
    assert not docker('ps', '-aq', '--filter', 'label=com.docker.compose.project=genomeflow-context-final-20261026')
    assert not docker('network', 'ls', '-q', '--filter', 'label=com.docker.compose.project=genomeflow-context-final-20261026')
    OUT.mkdir(parents=True)
    selected = ['api-full.sarif.json', 'frontend-full.sarif.json', 'debian-supported-updates.txt',
                'debian-supported-updates.command.json', 'alpine-supported-updates.txt',
                'alpine-supported-updates.command.json', 'compose.json', 'live-before.json', 'start.txt']
    for name in selected:
        shutil.copy2(RAW / name, OUT / name)
    counts = {}
    for kind in ['api', 'frontend']:
        rules = read(OUT / (kind + '-full.sarif.json'))['runs'][0]['tool']['driver']['rules']
        counts[kind] = len(rules)
    assert counts == {'api': 28, 'frontend': 1}
    write(OUT / 'isolation_verification.json', {'live_services_unchanged': live,
          'live_file_pins_verified': len(pins), 'paused_schedules': schedules,
          'isolated_containers_and_network_removed': True})
    write(OUT / 'interruption.json', {
        'computer_use_stop': "Could not determine the current browser URL on Windows with enough confidence to enforce policy.",
        'ui_actions_after_stop': 0, 'native_listening_retest': 'not completed; no new speech acceptance',
        'narrator_launched': True, 'narrator_exit_requires_user': True,
        'temporary_api_and_vite_sessions_stopped': True,
        'candidate_performance': 'started stack; stopped before cold/soak measurement; no new performance claim',
        'user_selected_host': 'Docker Desktop, candidate checks only; independent acceptance remains open',
        'docker_scout_transmission': 'explicit user approval obtained after automatic review rejection'})
    packet = {'date': '2026-10-26', 'gate_blocked': True, 'scientific_approval': False,
              'prior_packet': {'path': str(prior.relative_to(ROOT)), 'sha256': sha(prior)},
              'scientific_decisions': decisions['scientific_decisions'],
              'legacy_metric': {'unresolved': 2895, 'variants': 49981, 'percent': 5.79, 'threshold_percent': 5},
              'current_scan_advisories': counts, 'supported_repository_updates': 'none available in completed checks',
              'performance_acceptance': False, 'native_accessibility_acceptance': False,
              'release_gates': ['SCI-01–SCI-06', 'SEC-OS-01–03', 'A11Y-NATIVE-01', 'PERF-COLD-01',
                               'deployment TLS/auth/rate-limits/secrets review', 'migration/publication/rollback authorization',
                               'explicit activation; separate schedules and promotion authorization'],
              'artifact_sha256': {str(p.relative_to(OUT)): sha(p) for p in OUT.iterdir() if p.is_file()}}
    write(OUT / 'scientific_evidence_packet.json', packet)
    decisions['packet_sha256'] = sha(OUT / 'scientific_evidence_packet.json')
    decisions.pop('receipt_sha256', None)
    write(OUT / 'decision_record.template.json', decisions)
    report = ROOT / 'docs/project_management/context_final_review_20261026.md'
    report.write_text('''# Final qualification attempt — 2026-10-26

**Existing gate remains blocked: 2,895/49,981 (5.79%) against 5%. All SCI-01–SCI-06 decisions remain unsigned and nine schedules remain paused.**

The [new evidence packet](evidence/context_final_20261026/scientific_evidence_packet.json) chains the October 25 packet without changing its evidence. The [decision template](evidence/context_final_20261026/decision_record.template.json) remains unsigned.

Docker Scout 1.26.0 rescanned the exact API/frontend candidate images without severity, unfixed or suppression exclusions, after explicit user approval for image/package metadata transmission to Docker Scout. API still has 28 OS advisories; frontend still has one. Disposable supported-repository checks completed: Debian reports zero upgrades, and Alpine still offers musl 1.2.6-r3. No supported patch was available in these checks; no exception or applicability determination was signed. Active images were not changed. Prior Python-package remediation is retained; this scan found no additional advisories beyond the recorded OS totals.

The user selected Docker Desktop for candidate checks only, keeping independent performance acceptance open. A pinned-image rehearsal stack was started. Computer Use then stopped because it could not confidently determine Edge's current URL to enforce policy. UI interaction stopped immediately; no workaround was used. Native final speech/focus validation did not complete. Narrator had been launched and may need the user to exit it (Windows+Ctrl+Enter). No new listening pass is claimed.

The candidate performance process was interrupted before cold or soak measurements; no new performance acceptance is claimed. Temporary API/Vite sessions were stopped and the isolated containers/network removed. All 12 existing service identities/start times and all 100 live file pins were verified unchanged; nine fresh schedules remain paused. Prior October 25 performance and regression results remain historical evidence, not new checks.

Next: complete final native Edge/Narrator speech and keyboard/focus checks when browser control can verify the URL; rerun the prepared three-cold/five-minute candidate qualification; obtain independent security disposition or supported patches, intended-host performance acceptance and deployment security review. Scientific review, approved-rule population QA, authorized migration/publication/rollback and explicit activation remain required before fresh quality → analytics → training → MLflow → final verification. Keep the gate blocked throughout.
''', encoding='utf-8')
    write(OUT / 'execution_receipt.json', {
        'artifact_sha256': {str(p.relative_to(OUT)): sha(p) for p in OUT.iterdir() if p.is_file()},
        'report_sha256': {str(report.relative_to(ROOT)): sha(report)},
        'script_sha256': {p: sha(ROOT / p) for p in ['scripts/qualify_context_final_20261026.py', 'scripts/seal_context_interruption_20261026.py']}})
    receipt = read(OUT / 'execution_receipt.json')
    assert all(sha(OUT / p) == h for p, h in receipt['artifact_sha256'].items())
    print(json.dumps({'sealed': str(OUT), 'packet_sha256': sha(OUT / 'scientific_evidence_packet.json'),
                      'artifacts_verified': len(receipt['artifact_sha256']), 'gate_blocked': True}))


if __name__ == '__main__':
    main()
