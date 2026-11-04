"""Preserve background browser observations without changing release decisions."""
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / '.tools/context-background-replay-20261026'
OUT = ROOT / 'docs/project_management/evidence/context_background_replay_20261026'

def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def write(path, value):
    path.write_text(json.dumps(value, indent=2), encoding='utf-8')

def docker(*args):
    return subprocess.check_output(['docker', *args], text=True).strip()

def main():
    assert not OUT.exists(), 'Do not overwrite sealed evidence'
    replay = read(RAW / 'headless-replay.json')
    assert replay['completed'] and len(replay['cases']) == 6
    assert all(case['passed'] for case in replay['cases'])
    prior = ROOT / 'docs/project_management/evidence/context_activation_replay_20261026'
    assert sha(prior / 'scientific_evidence_packet.json') == 'd8932861bbf607cdff8a9c45b44e96d1f602011b603a5ec6bfcff4d33522aa98'
    assert all(sha(prior / name) == digest for name, digest in read(prior / 'execution_receipt.json')['artifact_sha256'].items())
    pins = read(ROOT / '.tools/population-xml-20261024/isolation_before.json')
    assert len(pins) == 100 and all(sha(ROOT / name) == digest for name, digest in pins.items())
    draft = read(ROOT / 'contracts/source_annotation_shapes_policy.draft.json')
    assert not draft['effective'] and not draft['activation']['automatic_activation']
    containers = json.loads(docker('inspect', *docker('ps', '-q').split()))
    live = [dict(name=r['Name'], id=r['Id'], image=r['Image'], started=r['State']['StartedAt'], ports=r['HostConfig']['PortBindings']) for r in containers]
    baseline = read(prior / 'isolation_verification.json')['active_services_unchanged']
    assert sorted(live, key=lambda r:r['id']) == sorted(baseline, key=lambda r:r['id'])
    query = "SELECT json_agg(t) FROM (SELECT dag_id,is_paused FROM dag WHERE dag_id LIKE 'genomeflow_local_fresh_daily%' ORDER BY dag_id) t;"
    schedules = json.loads(docker('exec', 'genomeflow_postgres', 'psql', '-X', '-U', 'airflow', '-d', 'genomeflow_acceptance_20261021', '-At', '-c', query))
    assert len(schedules) == 9 and all(row['is_paused'] for row in schedules)
    listeners = subprocess.check_output(['powershell', '-NoProfile', '-Command', "@(Get-NetTCPConnection -State Listen -LocalPort 5184,8094 -ErrorAction SilentlyContinue | Select-Object LocalAddress,LocalPort) | ConvertTo-Json -Compress"], text=True).strip()
    assert not json.loads(listeners or '[]')
    write(RAW / 'isolation_verification.json', dict(live_pins_verified=100, active_services_unchanged=live, paused_schedules=schedules, temporary_servers_stopped=True))
    write(RAW / 'review_findings.json', dict(
        background_only=True, desktop_input_used=False, native_replay='pending per user instruction',
        headless_edge='launch exited before connection, sandboxed and escalated attempts; not qualified',
        headless_chrome='six isolated keyboard replay cases passed',
        findings={'A11Y-COMBINED-01':'open; no focus reset reproduced headlessly', 'A11Y-COMBINED-02':'open; no extra page advance reproduced headlessly'},
        scientific_approval=False, gate_blocked=True, runtime_application_changed=False))
    OUT.mkdir(parents=True)
    for source in RAW.glob('*.json'):
        shutil.copy2(source, OUT / source.name)
    for name in ['scripts/replay_context_background_20261026.mjs', 'scripts/seal_background_replay_20261026.py', 'frontend/src/browserReviewAudit.js']:
        dest = OUT / 'source' / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / name, dest)
    report = ROOT / 'docs/project_management/context_background_replay_review_20261026.md'
    report.write_text('''# Background activation validation — 2026-10-26

The existing gene-link gate remains blocked: 2,895/49,981 (5.79%) against 5%. SCI-01–SCI-06 are unsigned, the draft contract is inactive and nine fresh schedules remain paused.

Six isolated headless Chrome cases passed: three Enter and three Space pagination activations. Each case checked input → Submit → table → Previous → Next keyboard order, focus remaining on Submit for three seconds after results, focus retention on Next while loading, and a repeated key activation during a review-only 750ms page delay. Every case made exactly one offset-50 request and no offset-100 request, remained on the Variants route and retained the blocked/pending status. No page JavaScript errors were observed. Wall-clock action intervals and v3 browser traces are retained.

This did not reproduce the focus reset or extra page advance, and does not establish their cause or close A11Y-COMBINED-01/02. The browser was headless, without Narrator or native desktop input. Headless Edge exited before connecting on both initial and escalated launch attempts; the successful browser identity is recorded in the replay JSON. The native Edge/Narrator replay stays pending as requested while the user works in other windows.

No application focus override, debounce, production change or scientific activation was made. The loopback servers were stopped. All 100 live file pins, active container identities/images/start times and paused schedule state were verified unchanged. Existing OS advisory dispositions, external deployment security and independent performance/scientific/accessibility acceptance remain open.

Evidence: [packet](evidence/context_background_replay_20261026/scientific_evidence_packet.json), [case results and action timestamps](evidence/context_background_replay_20261026/headless-replay.json), [finding dispositions](evidence/context_background_replay_20261026/review_findings.json). Prior native findings remain in the [timestamped review](context_activation_replay_review_20261026.md).
''', encoding='utf-8')
    packet = dict(gate_blocked=True, scientific_approval=False, combined_acceptance=False,
                  prior_packet=dict(path=str((prior / 'scientific_evidence_packet.json').relative_to(ROOT)), sha256=sha(prior / 'scientific_evidence_packet.json')),
                  scientific_decisions=read(prior / 'scientific_evidence_packet.json')['scientific_decisions'],
                  open_findings=['A11Y-COMBINED-01', 'A11Y-COMBINED-02'],
                  artifact_sha256={str(p.relative_to(OUT)):sha(p) for p in OUT.rglob('*') if p.is_file()})
    write(OUT / 'scientific_evidence_packet.json', packet)
    write(OUT / 'execution_receipt.json', dict(gate_blocked=True, report_sha256=sha(report), artifact_sha256={str(p.relative_to(OUT)):sha(p) for p in OUT.rglob('*') if p.is_file()}))
    print(json.dumps(dict(packet_sha256=sha(OUT / 'scientific_evidence_packet.json'), passed_cases=6, gate_blocked=True)))

if __name__ == '__main__':
    main()
