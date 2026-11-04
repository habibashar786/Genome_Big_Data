"""Seal native key/focus evidence and scoped localhost security checks."""
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/'.tools/context-keyboard-deploy-20261026'
SEC=ROOT/'.tools/context-keyboard-deploy-security-20261026-final'
FAILED=ROOT/'.tools/context-keyboard-deploy-security-20261026'
OUT=ROOT/'docs/project_management/evidence/context_keyboard_deploy_20261026'


def read(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v): p.write_text(json.dumps(v,indent=2),encoding='utf-8')
def docker(*args): return subprocess.check_output(['docker',*args],text=True).strip()


def main():
    assert not OUT.exists(), 'Never overwrite sealed evidence'
    prior=ROOT/'docs/project_management/evidence/context_security_a11y_20261026/scientific_evidence_packet.json'
    assert sha(prior)=='8960154fb1fd6f26d17bacb1b795307850769d7ef396112f03336dd12a9e344f'
    receipt=read(prior.parent/'execution_receipt.json')
    assert all(sha(prior.parent/p)==h for p,h in receipt['artifact_sha256'].items())
    traces=[(p,read(p)) for p in RAW.glob('browser-audit*.json') if read(p).get('kind')=='keyboard-focus']
    assert len(traces)==1
    trace_path,trace=traces[0];events=trace['events']
    keys=[e for e in events if e['kind']=='keydown']
    assert keys and all(e['trusted'] for e in keys)
    actual=[(e['key'],bool(e['shift']),e['active']['name']) for e in keys]
    expected=[('Tab',False,'Review VariationID'),('Enter',False,'Inspect source context'),
              ('Tab',False,'Inspect source context'),('Tab',False,'Source relationship table'),
              ('Enter',False,'Previous context page'),('Tab',False,'Previous context page'),
              ('Enter',False,'Next context page'),('Tab',True,'Next context page'),(' ',False,'Previous context page')]
    assert actual==expected,actual
    page_two=[e for e in events if e['kind']=='state' and 'Showing 51 through 100 of 137' in e['status']]
    assert page_two
    active=page_two[0]['active']
    assert active['name']=='Next context page' and active['disabled']=='false'
    busy=[e for e in events if e['busy']=='true' and e['active']['name']=='Next context page']
    assert busy and all(e['active']['node']==active['node'] and e['active']['disabled']=='true' and not e['result_present'] for e in busy)
    busy_duration=page_two[0]['ms']-busy[0]['ms']
    assert busy_duration>=1900
    requests=trace['context_requests']
    assert [r['offset'] for r in requests]==[0,0,50,0]
    assert all(r['status']==200 and r['gate_blocked'] and not r['scientific_approval'] for r in requests)
    assert all('Gate blocked. Independent approval pending.' in e['status'] for e in events if e['status'])
    assert read(SEC/'security-complete.json')['complete']
    negative=read(SEC/'local-security-negative.json')
    assert negative['negative_cases_passed'] and len(negative['cases'])==11 and not negative['external_release_ready']
    assert read(SEC/'http_acceptance.json')['assertions_passed']
    assert len(read(SEC/'fixture_equivalence.json'))==7 and all(r['equal'] for r in read(SEC/'fixture_equivalence.json'))
    before=read(SEC/'live-before.json');after=read(SEC/'live-after.json')
    assert sorted(before,key=lambda r:r['id'])==sorted(after,key=lambda r:r['id'])
    current=json.loads(docker('inspect',*docker('ps','-q').split()))
    live=[{'name':r['Name'],'id':r['Id'],'image':r['Image'],'started':r['State']['StartedAt'],
           'ports':r['HostConfig']['PortBindings']} for r in current]
    assert sorted(live,key=lambda r:r['id'])==sorted(before,key=lambda r:r['id'])
    assert all(b['HostIp'] in ['127.0.0.1','::1'] for r in live for rows in (r['ports'] or {}).values() for b in rows)
    for project in ['genomeflow-context-keyboard-security-20261026','genomeflow-context-keyboard-security-final-20261026']:
        assert not docker('ps','-aq','--filter','label=com.docker.compose.project='+project)
        assert not docker('network','ls','-q','--filter','label=com.docker.compose.project='+project)
    listeners=subprocess.check_output(['powershell','-NoProfile','-Command',
      "@(Get-NetTCPConnection -LocalPort 5184,8094 -State Listen -ErrorAction SilentlyContinue | Select-Object LocalAddress,LocalPort) | ConvertTo-Json -Compress"],text=True).strip()
    assert not json.loads(listeners or '[]')
    pins=read(ROOT/'.tools/population-xml-20261024/isolation_before.json')
    assert len(pins)==100 and all(sha(ROOT/p)==h for p,h in pins.items())
    policy=read(ROOT/'contracts/source_annotation_shapes_policy.draft.json')
    assert not policy['effective'] and not policy['activation']['automatic_activation']
    query="SELECT json_agg(t) FROM (SELECT dag_id,is_paused FROM dag WHERE dag_id LIKE 'genomeflow_local_fresh_daily%' ORDER BY dag_id) t;"
    schedules=json.loads(docker('exec','genomeflow_postgres','psql','-X','-U','airflow','-d','genomeflow_acceptance_20261021','-At','-c',query))
    assert len(schedules)==9 and all(r['is_paused'] for r in schedules)
    runtime=read(SEC/'runtime-security.json')
    assert all(r['read_only'] and not r['privileged'] and not r['ports'] and 'ALL' in r['cap_drop']
               and 'no-new-privileges:true' in r['security_opt'] for r in runtime)
    assert {r['image'] for r in runtime}==set(read(prior)['candidate_image_ids'].values())
    # Runtime app files are unchanged; only the review harness/server and new probes changed.
    for name in ['frontend/src/v2/ContextReview.jsx','frontend/src/v2/ContextReview.test.jsx','docker/nginx.conf','Dockerfile.frontend','.github/workflows/ci.yml']:
        assert sha(ROOT/name)==sha(prior.parent/'source'/name)
    summary={'native_browser':trace['userAgent'],'trace_events':len(events),'trusted_key_events':len(keys),
             'tab_order':['Review VariationID','Inspect source context','Source relationship table','Previous context page','Next context page'],
             'enter_submit':True,'unavailable_previous_guard':True,'reverse_tab':True,'space_previous':True,
             'page_two_focus_node_retained':active['node'],'observed_pending_interval_ms':busy_duration,
             'page_offsets':[r['offset'] for r in requests],
             'boundary_activation_did_not_advance_page':True,
             'request_attribution_limit':'Two initial offset-zero responses retained; consistent with development StrictMode. Request timestamps were not captured, so no per-key network attribution is claimed.',
             'mode':'Native Edge standard keyboard; Narrator exited before successful recorded sequence',
             'narrator_mode_combined_acceptance':False,'independent_accessibility_approval':False,
             'negative_security_cases':11,'http_cases':24,'exact_fixtures':7,
             'scope_decision_verbatim':'Use localhost candidate checks; external security approval stays open',
             'gate_blocked':True,'scientific_approval':False}
    write(RAW/'verification_summary.json',summary)
    write(RAW/'isolation_verification.json',{'live_pins_verified':100,'active_services_unchanged':live,
          'paused_schedules':schedules,'temporary_stacks_and_listeners_removed':True})
    OUT.mkdir(parents=True)
    for source,label in [(RAW,'native'),(SEC,'security-final'),(FAILED,'security-initial-failed-probe')]:
        dest=OUT/label;dest.mkdir()
        for p in source.iterdir():
            if p.is_file():shutil.copy2(p,dest/p.name)
    for name in ['frontend/src/browserReviewAudit.js','scripts/run_browser_review_api.py','scripts/check_context_local_security.py',
                 'scripts/run_context_local_security_20261026.py','scripts/review_context_security_20261026.py',
                 'scripts/seal_context_keyboard_deploy_20261026.py']:
        dest=OUT/'source'/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/name,dest)
    decisions=read(prior.parent/'decision_record.template.json')
    assert all(d['decision'] is None for d in decisions['scientific_decisions'].values())
    decisions['release_decisions']=[
       {'id':'A11Y-NATIVE-01','decision_needed':'Independent review of standard native keyboard/focus evidence plus prior human speech feedback; combined Narrator-mode and broader accessibility acceptance as required','decision':None},
       {'id':'SEC-OS-01–03','decision_needed':'Supported patches or independent scoped disposition of retained 28 API OS/one frontend musl findings','decision':None},
       {'id':'SEC-DEPLOY-01','decision_needed':'External release TLS/identity/rate-limit/secrets/network/audit/penetration acceptance remains open by explicit user scope decision','decision':None},
       {'id':'PERF-COLD-01','decision_needed':'Independent intended-host SLA/resource/cold/soak acceptance against exact final artifacts','decision':None}]
    packet={'date':'2026-10-26','gate_blocked':True,'scientific_approval':False,
       'prior_packet':{'path':str(prior.relative_to(ROOT)),'sha256':sha(prior)},
       'scientific_decisions':decisions['scientific_decisions'],'verification':summary,
       'candidate_image_ids':{r['name']:r['image'] for r in runtime},
       'open_release_decisions':decisions['release_decisions'],
       'runtime_application_changed':False,'review_only_delay_ms':2000,
       'artifact_sha256':{str(p.relative_to(OUT)):sha(p) for p in OUT.rglob('*') if p.is_file()}}
    write(OUT/'scientific_evidence_packet.json',packet)
    decisions['packet_sha256']=sha(OUT/'scientific_evidence_packet.json')
    write(OUT/'decision_record.template.json',decisions)
    report=ROOT/'docs/project_management/context_keyboard_deployment_review_20261026.md'
    report.write_text(f'''# Native keyboard/focus and localhost deployment review — 2026-10-26

**The existing gene-link gate remains blocked: 2,895/49,981 (5.79%) against 5%. SCI-01–SCI-06 remain unsigned; nine schedules remain paused.** No scientific activation, deployment, training or MLflow promotion occurred.

Use the [latest packet](evidence/context_keyboard_deploy_20261026/scientific_evidence_packet.json), [verified summary](evidence/context_keyboard_deploy_20261026/native/verification_summary.json) and [unsigned decision record](evidence/context_keyboard_deploy_20261026/decision_record.template.json). The previous security, browser audit and performance evidence remains chained and unmodified.

## Native keyboard findings and verification

Windows UIA continued reporting address-bar focus despite visible page focus. A review-only harness now records genuine trusted browser key/focus events, active DOM-node identity, status and busy state. It never moves focus and is excluded from the production entry point. Its observer records state transitions without reading user input values. A two-second page-two delay exists only in the separately launched loopback test service, with a zero default and a 3000ms upper bound. It is not production latency or performance evidence.

Initial typing with Narrator active did not reliably reach the form. Narrator was exited using its normal Caps Lock+Escape shortcut; the running-window inventory then showed no Narrator window. The successful sequence is **standard native Edge keyboard mode**, not combined Narrator-mode certification. Prior affirmative human speech feedback remains separate evidence.

The native sequence verified input → submit → scrollable table → Previous → Next, visible focus outlines, Enter submission, unavailable Previous not advancing the page, Next activation, Shift+Tab back to Previous, and Space returning to page one. The saved trace has {len(keys)} trusted key events in {len(events)} records. The same Next DOM node stayed focused while busy/aria-disabled, with stale result content removed, then remained focused after showing 51 through 100 of 137. Observed pending interval was {busy_duration:.1f}ms. Captured offsets were 0, 0, 50, 0. The two offset-zero responses are retained and are consistent with the development StrictMode double effect; the initial verifier expected only three requests and was corrected to match the preserved evidence. Request start timestamps were not captured, so per-key network attribution and zero-duplicate-request claims are not made. The state trace confirms the unavailable boundary activation did not advance the page. Blocked/pending and scientific-unapproved state were retained.

This resolves the local standard-keyboard/focus evidence gap without relying on stale UIA focus metadata. Independent accessibility approval, required combined screen-reader-mode checks and broader application acceptance remain open. Runtime application code, final candidate images and prior accessibility repair are unchanged.

## Scoped deployment security

The user explicitly selected “Use localhost candidate checks; external security approval stays open.” On the same pinned, non-root, capability-free, read-only candidate pair, seven exact fixtures, 24 existing HTTP/security/cache cases and 11 additional negative cases passed. Additional probes cover dotfiles/encoded traversal, malformed JSON, a request above the proxy's 1MiB body boundary (413), TRACE rejection (405), overlong request-ID replacement and spoofed forwarding headers. These are scoped negative probes, not a penetration-test certificate or comprehensive secrets audit.

The first probe used `/knowledge/query` instead of the actual `/knowledge/ask`; its 404-versus-422 mismatch was a harness error. The endpoint was corrected and a new isolated run passed. The failed attempt and raw logs remain preserved. No application behavior was weakened to pass the checks.

The internal candidate uses HTTP and permits context reads without identity authentication; absence of HSTS on that local HTTP boundary was verified. It has no independently accepted edge rate limiter or managed-secret deployment. Those are recorded scope boundaries, not accepted external-release controls. External TLS/hostname/certificate chain, identity issuer/audience/roles, per-principal rate policies and persistence, managed secrets/rotation/fallback removal, network/audit policy and independent penetration review remain required before any exposure beyond localhost. Prior 28 API OS advisories and one frontend musl advisory still need supported remediation or qualified independent disposition. No new image scan or waiver is inferred.

Both isolated security attempts cleaned up their containers/networks, the test API/Vite servers are stopped and loopback listeners removed. Active service identities/start times, localhost-only bindings and all 100 live pins are unchanged. Nine schedules remain paused. No runtime application or image changes require claiming a fresh performance result; prior performance evidence retains its exact recorded configuration scope.

Independent SCI-01–SCI-06 and release decisions, approved-rule population QA, authorized migration/publication/rollback and explicit activation remain required before fresh quality → analytics → training → MLflow → final verification. Scheduling and model promotion require separate authorization.
''',encoding='utf-8')
    write(OUT/'execution_receipt.json',{'gate_blocked':True,
       'artifact_sha256':{str(p.relative_to(OUT)):sha(p) for p in OUT.rglob('*') if p.is_file()},
       'report_sha256':{str(report.relative_to(ROOT)):sha(report)}})
    receipt=read(OUT/'execution_receipt.json')
    assert all(sha(OUT/p)==h for p,h in receipt['artifact_sha256'].items())
    print(json.dumps({'sealed':str(OUT),'packet_sha256':sha(OUT/'scientific_evidence_packet.json'),
                      'artifacts_verified':len(receipt['artifact_sha256']),'summary':summary},indent=2))


if __name__=='__main__':main()
