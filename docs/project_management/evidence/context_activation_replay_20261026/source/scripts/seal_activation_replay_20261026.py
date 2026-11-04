"""Seal timestamped replay findings while keeping scientific/release gates blocked."""
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/'.tools/context-activation-replay-20261026'
OUT=ROOT/'docs/project_management/evidence/context_activation_replay_20261026'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,x):p.write_text(json.dumps(x,indent=2),encoding='utf-8')
def docker(*args):return subprocess.check_output(['docker',*args],text=True).strip()


def main():
    assert not OUT.exists(),'Never overwrite sealed evidence'
    prior=ROOT/'docs/project_management/evidence/context_combined_os_20261026/scientific_evidence_packet.json'
    assert sha(prior)=='c9c16a3a6fee5a2e26c9e9bd999bec2fa4f61ef258f61a4d5b3628c5e19a5145'
    receipt=read(prior.parent/'execution_receipt.json')
    assert all(sha(prior.parent/p)==h for p,h in receipt['artifact_sha256'].items())
    correlation=read(RAW/'timestamp-correlation.json');summary=correlation['summary']
    assert summary['focus_reset_after_result_ms']==458 and summary['next_recorded_tab_after_reset_ms']==19298
    assert not summary['focus_reset_correlated_action']['inside_action_or_100ms_delivery_window']
    trace=read(RAW/summary['trace_file'])
    assert trace['version']=='activation-replay-v2'
    activation=[e for e in trace['events'] if e['kind']=='activation']
    assert len(activation)==1 and activation[0]['target']['name']=='Inspect source context'
    assert [r['offset'] for r in trace['context_requests']]==[0,0]
    assert all(r['gate_blocked'] and not r['scientific_approval'] and r['started_ms']<=r['finished_ms'] for r in trace['context_requests'])
    assert read(RAW/'narrator-mode.json')['before']
    pins=read(ROOT/'.tools/population-xml-20261024/isolation_before.json')
    assert len(pins)==100 and all(sha(ROOT/p)==h for p,h in pins.items())
    policy=read(ROOT/'contracts/source_annotation_shapes_policy.draft.json')
    assert not policy['effective'] and not policy['activation']['automatic_activation']
    rows=json.loads(docker('inspect',*docker('ps','-q').split()))
    live=[{'name':r['Name'],'id':r['Id'],'image':r['Image'],'started':r['State']['StartedAt'],
           'ports':r['HostConfig']['PortBindings']} for r in rows]
    baseline=read(prior.parent/'isolation_verification.json')['active_services_unchanged']
    assert sorted(live,key=lambda r:r['id'])==sorted(baseline,key=lambda r:r['id'])
    query="SELECT json_agg(t) FROM (SELECT dag_id,is_paused FROM dag WHERE dag_id LIKE 'genomeflow_local_fresh_daily%' ORDER BY dag_id) t;"
    schedules=json.loads(docker('exec','genomeflow_postgres','psql','-X','-U','airflow','-d','genomeflow_acceptance_20261021','-At','-c',query))
    assert len(schedules)==9 and all(r['is_paused'] for r in schedules)
    listeners=subprocess.check_output(['powershell','-NoProfile','-Command',
       "@(Get-NetTCPConnection -State Listen -LocalPort 5184,8094 -ErrorAction SilentlyContinue | Select-Object LocalAddress,LocalPort) | ConvertTo-Json -Compress"],text=True).strip()
    assert not json.loads(listeners or '[]')
    write(RAW/'review_findings.json',{
      'A11Y-COMBINED-01':{'status':'investigating; narrowed mechanism',
        'finding':'Focus reset to Skip preceded the next Tab by 19.298s; next Tab moved Skip to Discover. This replay does not demonstrate a table-to-pagination Tab-order defect.',
        'reset_after_result_ms':458,'actor':'not established'},
      'A11Y-COMBINED-02':{'status':'open','finding':'Extra page advance from prior run remains unexplained. Current replay left the review route for Discover before controlled pagination replay; no clean negative reproduction claimed.'},
      'TOOL-TARGET-01':{'status':'observed and locally recovered',
        'finding':'Initial screenshot showed a separate training-lab page while UIA described GenomeFlow. No input was sent to that surface. Explicit activation of returned Edge window restored matching screenshot/URL/tree. Earlier events cannot be causally attributed from this observation alone.'},
      'diagnostic_changes':['wall-clock and performance timestamps','activation and keyup events','page-wide focus transitions','request start/end timing','versioned recorder','automatic local snapshots','recorded native action intervals'],
      'followup':'v3 additionally records all app-link/button activations, app key events and window focus/visibility. Syntax checked and version captured in local snapshots; no controlled native action replay on v3 yet.',
      'coordination':'Requested a two-minute idle keyboard/mouse interval. No availability reply received during this run. Further dependent native input was not issued while waiting.',
      'runtime_application_changed':False,'combined_acceptance':False,'gate_blocked':True,
      'computer_use_safety_stop_this_run':False})
    write(RAW/'isolation_verification.json',{'live_pins_verified':100,'active_services_unchanged':live,
      'paused_schedules':schedules,'temporary_loopback_servers_stopped':True})
    OUT.mkdir(parents=True)
    for p in RAW.iterdir():
        if p.is_file():shutil.copy2(p,OUT/p.name)
    for name in ['frontend/src/browserReviewAudit.js','scripts/analyze_activation_replay_20261026.py','scripts/seal_activation_replay_20261026.py']:
        dest=OUT/'source'/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/name,dest)
    decisions=read(prior.parent/'decision_record.template.json')
    assert all(d['decision'] is None for d in decisions['scientific_decisions'].values())
    decisions['release_decisions'][0]['decision_needed']='Complete controlled idle-input v3 replay, attribute intervening focus reset/extra activation, then obtain independent combined Narrator/keyboard acceptance.'
    packet={'date':'2026-10-26','gate_blocked':True,'scientific_approval':False,
      'prior_packet':{'path':str(prior.relative_to(ROOT)),'sha256':sha(prior)},
      'scientific_decisions':decisions['scientific_decisions'],'timestamp_findings':summary,
      'open_findings':['A11Y-COMBINED-01','A11Y-COMBINED-02'],'runtime_application_changed':False,
      'combined_acceptance':False,'independent_release_approval':False,
      'artifact_sha256':{str(p.relative_to(OUT)):sha(p) for p in OUT.rglob('*') if p.is_file()}}
    write(OUT/'scientific_evidence_packet.json',packet)
    decisions['packet_sha256']=sha(OUT/'scientific_evidence_packet.json');write(OUT/'decision_record.template.json',decisions)
    report=ROOT/'docs/project_management/context_activation_replay_review_20261026.md'
    report.write_text('''# Timestamped activation replay — 2026-10-26

**Gate blocked: 2,895/49,981 (5.79%) against 5%. SCI-01–SCI-06 unsigned; nine schedules paused.** No active rollout, scientific activation, training or model promotion occurred.

Use the [latest packet](evidence/context_activation_replay_20261026/scientific_evidence_packet.json), [timestamp correlation](evidence/context_activation_replay_20261026/timestamp-correlation.json), [finding dispositions](evidence/context_activation_replay_20261026/review_findings.json) and [unsigned decision template](evidence/context_activation_replay_20261026/decision_record.template.json). Prior evidence remains sealed and chained.

## What the replay established

The versioned review-only recorder captured wall-clock/performance timestamps, activation/key events, active-node identity, page-wide focus transitions and request timing. Native actions have separate start/end timestamps. Local snapshots were automatically saved, preserving evidence even after route changes. Narrator was observed running.

The initial screenshot showed a separate training-lab page while UIA described GenomeFlow. No input was sent to that surface. Explicitly activating the returned GenomeFlow Edge window restored a matching screenshot, local URL and recorder version. This is evidence of a capture/foreground inconsistency; it does not by itself explain all prior navigation. The unrelated screenshot was not saved into the evidence packet.

In the verified window, Tab reached Submit. One trusted Enter down/up sequence produced exactly one recorded submit-button activation and one submit event. Two near-simultaneous offset-zero requests followed, consistent with the development StrictMode effect; these are retained, not mistaken for two user activations.

The result appeared, then actual DOM focus moved from Submit to the skip link 458ms later, 941ms after the preceding native action ended. The next recorded Tab was issued 19.298s after that reset and moved from Skip to Discover. The page subsequently navigated to Discover. Therefore the observed Tab was acting on an already-changed focus position; this replay does not show a table-to-pagination Tab-order defect. The actor causing the intervening focus reset and later activation is still unassigned. Correlation windows are diagnostic aids, not proof that Narrator, the application, a human or the input tool caused an event.

## Findings and next controlled test

A11Y-COMBINED-01 is narrowed to an intervening focus-reset problem and remains open. A11Y-COMBINED-02, the earlier extra page advance, remains open: this replay navigated away before a controlled pagination comparison, so no clean negative reproduction is claimed.

The recorder was broadened again to include all app link/button activations, root key events, window focus/blur and visibility changes. Version v3 syntax passed and a local v3 snapshot was saved. A controlled native v3 input sequence was not completed. An idle keyboard/mouse interval was requested to isolate external input; no availability reply was received during the run, so further dependent native input was not issued while waiting. No Computer Use safety stop occurred in this attempt.

No application focus override or debounce was added without a demonstrated application cause. These changes affect only the isolated review harness, not the production entry point or final runtime images. Complete the controlled v3 replay during an idle-input interval, compare normal Narrator activation with documented pass-through, and obtain independent accessibility acceptance. Preserve the original human listening report and all prior anomalous traces.

Temporary API/Vite servers are stopped, active service identities/images/start times and all 100 live pins are unchanged, and nine schedules remain paused. Narrator remains available for user cleanup if still running. The 29 OS advisories, external deployment security, independent performance and scientific approvals remain open under the existing evidence chain. Keep the current gate blocked until independent decisions, release QA and explicit activation requirements are met.
''',encoding='utf-8')
    write(OUT/'execution_receipt.json',{'gate_blocked':True,
      'artifact_sha256':{str(p.relative_to(OUT)):sha(p) for p in OUT.rglob('*') if p.is_file()},
      'report_sha256':{str(report.relative_to(ROOT)):sha(report)}})
    receipt=read(OUT/'execution_receipt.json');assert all(sha(OUT/p)==h for p,h in receipt['artifact_sha256'].items())
    print(json.dumps({'sealed':str(OUT),'packet_sha256':sha(OUT/'scientific_evidence_packet.json'),
                      'artifacts_verified':len(receipt['artifact_sha256']),'gate_blocked':True}))


if __name__=='__main__':main()
