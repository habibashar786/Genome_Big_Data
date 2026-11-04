"""Preserve partial combined-mode findings and unsigned OS review evidence."""
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/'.tools/context-combined-os-20261026'
OUT=ROOT/'docs/project_management/evidence/context_combined_os_20261026'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):p.write_text(json.dumps(v,indent=2),encoding='utf-8')
def docker(*args):return subprocess.check_output(['docker',*args],text=True).strip()


def main():
    assert not OUT.exists(),'Never overwrite sealed evidence'
    prior=ROOT/'docs/project_management/evidence/context_keyboard_deploy_20261026/scientific_evidence_packet.json'
    assert sha(prior)=='6f8cac79bd4d1bfa2ebc2fe8d90d2d01915628338bdadee05c52ffe29d019111'
    receipt=read(prior.parent/'execution_receipt.json')
    assert all(sha(prior.parent/p)==h for p,h in receipt['artifact_sha256'].items())
    queue=read(RAW/'os-advisory-review-queue.json');os_review=read(RAW/'os-review-summary.json')
    assert len(queue)==29 and os_review['candidate_counts']=={'api':28,'frontend':1}
    assert all(r['decision'] is None and not r['suppressed'] and not r['risk_accepted'] for r in queue)
    assert '0 upgraded, 0 newly installed, 0 to remove and 0 not upgraded' in (RAW/'api-repository-check.txt').read_text()
    assert '1.2.6-r3' in (RAW/'frontend-repository-check.txt').read_text()
    assert all(read(RAW/(k+'-repository-check.command.json'))['returncode']==0 for k in ['api','frontend'])
    trace=read(next(RAW.glob('browser-audit*.json')));events=trace['events']
    assert trace['kind']=='keyboard-focus' and trace['gate_blocked'] and not trace['scientific_approval']
    requests=trace['context_requests']
    assert [r['offset'] for r in requests]==[0,0,50,100,50]
    assert all(r['status']==200 and r['gate_blocked'] and not r['scientific_approval'] for r in requests)
    page_two=[e for e in events if e['kind']=='state' and e['busy']=='false' and 'Showing 51 through 100 of 137' in e['status']]
    assert page_two and page_two[0]['active']['name']=='Next context page'
    focus_node=page_two[0]['active']['node']
    pending=[e for e in events if e['busy']=='true' and e['active']['name']=='Next context page']
    assert pending and all(e['active']['node']==focus_node and not e['result_present'] for e in pending)
    keys=[e for e in events if e['kind']=='keydown'];assert len(keys)==7 and all(e['trusted'] for e in keys)
    pins=read(ROOT/'.tools/population-xml-20261024/isolation_before.json')
    assert len(pins)==100 and all(sha(ROOT/p)==h for p,h in pins.items())
    policy=read(ROOT/'contracts/source_annotation_shapes_policy.draft.json')
    assert not policy['effective'] and not policy['activation']['automatic_activation']
    current=json.loads(docker('inspect',*docker('ps','-q').split()))
    live=[{'name':r['Name'],'id':r['Id'],'image':r['Image'],'started':r['State']['StartedAt'],
           'ports':r['HostConfig']['PortBindings']} for r in current]
    baseline=read(prior.parent/'native/isolation_verification.json')['active_services_unchanged']
    assert sorted(live,key=lambda r:r['id'])==sorted(baseline,key=lambda r:r['id'])
    query="SELECT json_agg(t) FROM (SELECT dag_id,is_paused FROM dag WHERE dag_id LIKE 'genomeflow_local_fresh_daily%' ORDER BY dag_id) t;"
    schedules=json.loads(docker('exec','genomeflow_postgres','psql','-X','-U','airflow','-d','genomeflow_acceptance_20261021','-At','-c',query))
    assert len(schedules)==9 and all(r['is_paused'] for r in schedules)
    listeners=subprocess.check_output(['powershell','-NoProfile','-Command',
      "@(Get-NetTCPConnection -State Listen -LocalPort 5184,8094 -ErrorAction SilentlyContinue | Select-Object LocalAddress,LocalPort) | ConvertTo-Json -Compress"],text=True).strip()
    assert not json.loads(listeners or '[]')
    write(RAW/'combined_findings.json',{'narrator_observed_running_window_id':1705500,
      'window_inventory_observed_before_and_mid_run':True,
      'human_readiness_verbatim':'I can listen now',
      'human_listening_and_input_report_verbatim':'Heard all; I did not press navigation keys',
      'observed_successes':['Tab input to submit','keyboard submit with Narrator active','Tab to source table',
        'documented Narrator+3 pass-through allowed table-to-pagination Tab','page-two focus node retained while pending and complete',
        'Shift+Tab returned to Previous; Space activated reverse pagination'],
      'findings':[{'id':'A11Y-COMBINED-01','status':'open','detail':'Initial default Narrator Tab path moved to skip link rather than pagination; pass-through reached pagination. Exact mode state was not independently observed.'},
        {'id':'A11Y-COMBINED-02','status':'open','detail':'Additional advance from offset 50 to 100 occurred while tool reported window input. User denies navigation input. Root cause not established; do not claim clean end-to-end acceptance.'}],
      'trace_events':len(events),'trusted_key_events':len(keys),'page_offsets':[r['offset'] for r in requests],
      'activation_trace_limit':'Narrator primary activation can occur without page keydown; initial harness did not record click or request start timestamps.',
      'followup_harness':'Added activation, keyup and request timestamps. Syntax checked, but native reload/replay was prevented by Computer Use safety stop; initial executed harness preserved.',
      'computer_use_stop':'Could not determine the current browser URL on Windows with enough confidence to enforce policy.',
      'ui_actions_after_stop':0,'combined_acceptance':False,'independent_accessibility_approval':False})
    write(RAW/'vendor_review_sources.json',[
      {'url':'https://security-tracker.debian.org/tracker/CVE-2026-85091','observed_date':'2026-10-26',
       'note':'Tracker still marks trixie vulnerable and sid fixed. Description identifies upstream 1.3.1.2–1.3.2; installed source version is based on 1.3.1. Requires qualified applicability review; no automatic exception.'},
      {'url':'https://security.alpinelinux.org/vuln/CVE-2026-107891','observed_date':'2026-10-26','note':'Page inaccessible through web tool; supported repository policy and scanner evidence retained instead.'},
      {'url':'https://support.microsoft.com/en-us/accessibility/windows/narrator/appendix-b-narrator-keyboard-commands-and-touch-gestures','note':'Official reference documents Narrator+3 pass keys to application.'},
      {'url':'https://support.microsoft.com/en-US/accessibility/windows/narrator/chapter-3-using-scan-mode','note':'Official reference explains automatic scan mode in Edge and Narrator+Space mode toggle. No scan-mode setting was changed in this run.'}])
    write(RAW/'isolation_verification.json',{'live_pins_verified':100,'active_services_unchanged':live,
      'paused_schedules':schedules,'temporary_loopback_servers_stopped':True,'no_active_images_changed':True})
    OUT.mkdir(parents=True)
    for p in RAW.iterdir():
        if p.is_file():shutil.copy2(p,OUT/p.name)
    for name in ['scripts/review_os_advisories_20261026.py','scripts/seal_context_combined_os_20261026.py','frontend/src/browserReviewAudit.js']:
        dest=OUT/'source'/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/name,dest)
    decisions=read(prior.parent/'decision_record.template.json')
    assert all(r['decision'] is None for r in decisions['scientific_decisions'].values())
    decisions['release_decisions'][0]['decision_needed']='Resolve A11Y-COMBINED-01/02 with timestamped activation replay; independent combined Narrator/keyboard acceptance remains pending despite positive human speech feedback.'
    packet={'date':'2026-10-26','gate_blocked':True,'scientific_approval':False,
      'prior_packet':{'path':str(prior.relative_to(ROOT)),'sha256':sha(prior)},
      'scientific_decisions':decisions['scientific_decisions'],'os_review':os_review,
      'combined_acceptance':False,'independent_release_approval':False,
      'open_findings':['A11Y-COMBINED-01','A11Y-COMBINED-02','SEC-OS-01–03','external deployment security approval','independent performance acceptance'],
      'artifact_sha256':{str(p.relative_to(OUT)):sha(p) for p in OUT.rglob('*') if p.is_file()}}
    write(OUT/'scientific_evidence_packet.json',packet)
    decisions['packet_sha256']=sha(OUT/'scientific_evidence_packet.json');write(OUT/'decision_record.template.json',decisions)
    report=ROOT/'docs/project_management/context_combined_narrator_os_review_20261026.md'
    report.write_text('''# Combined Narrator/keyboard and OS advisory review — 2026-10-26

**Existing gate blocked: 2,895/49,981 (5.79%) against 5%. SCI-01–SCI-06 unsigned; nine schedules paused.** No activation, active deployment, training or model promotion occurred.

The [latest packet](evidence/context_combined_os_20261026/scientific_evidence_packet.json) chains preserved prior evidence. Start with [combined findings](evidence/context_combined_os_20261026/combined_findings.json), the [29-advisory queue](evidence/context_combined_os_20261026/os-advisory-review-queue.json) and the [unsigned decision record](evidence/context_combined_os_20261026/decision_record.template.json).

## Combined validation: useful evidence, acceptance still open

Narrator was observed running before and during the native Edge sequence. Tab reached Submit and the source table; keyboard submission worked. The initial next Tab moved to the skip link rather than pagination (A11Y-COMBINED-01). Using the officially documented [Narrator+3 pass-through command](https://support.microsoft.com/en-us/accessibility/windows/narrator/appendix-b-narrator-keyboard-commands-and-touch-gestures), table-to-pagination Tab worked. Narrator remained running. The same Next DOM node retained focus while aria-busy/aria-disabled during the two-second test-only delay, stale results were hidden, and the final status showed 51 through 100 of 137. Reverse Tab reached Previous and Space returned from page three to page two.

The user reported “Heard all; I did not press navigation keys.” This is positive listening feedback, retained verbatim. However, an additional advance to page three occurred while the tool reported window input (A11Y-COMBINED-02). The user denies navigation input. The preserved trace has offsets 0, 0, 50, 100, 50; the source of the extra activation is not established. No clean end-to-end or independent combined acceptance is claimed. Scan-mode behavior is a plausible contributor, not a proven cause; [Microsoft's scan-mode documentation](https://support.microsoft.com/en-US/accessibility/windows/narrator/chapter-3-using-scan-mode) is retained as context. No scan-mode preference was changed.

The initial harness captured seven trusted page key events and focus/state changes, but Narrator primary activation need not produce a page keydown. Added activation/keyup events and request timestamps to the review-only harness for attribution. JavaScript syntax passed. The new native replay could not run: Computer Use stopped because it could not confidently verify the current Edge URL for policy enforcement. All UI interaction stopped; no workaround was attempted. The initial executed harness and its trace are preserved separately from the revised, not-yet-replayed harness. Runtime application code and candidate images were not changed to hide the findings.

## OS review: all findings retained

Fresh unfiltered Docker Scout 1.26.0 scans of exact candidates report 28 API OS advisories across 13 packages (one high, one medium, 26 low), plus one frontend musl advisory of unspecified severity. Every advisory has an unsigned review row containing its package, candidate image, range, scanner fix version and vendor reference. None is suppressed or accepted automatically.

Disposable supported-repository checks completed. Debian offered zero upgrades. Alpine still offers musl 1.2.6-r3 while the scanner names r6 fixed for CVE-2026-107891. The vendor advisory page could not be retrieved through the web tool; this does not invalidate the finding. The [Debian zlib tracker](https://security-tracker.debian.org/tracker/CVE-2026-85091) still marks trixie vulnerable, while its description identifies a different upstream affected range. Qualified applicability review or supported vendor remediation is required. No unstable packages were mixed into the runtime, no risk waiver was signed and no active image was patched.

## Remaining action and decisions

Resolve both combined-mode findings using the timestamped activation harness and an independent accessibility review. Qualified security reviewers must adjudicate the 29 OS rows, including the zlib range discrepancy and musl fix availability, or require supported remediation. External TLS/identity/rate-limit/secrets acceptance remains open under the user's localhost-only scope. Scientific decisions, independent performance acceptance, authorized migration/publication/rollback and explicit activation remain required before any fresh pipeline/training/MLflow verification or separate schedule/promotion authorization.

Temporary API/Vite services are stopped; active services/images/start times and all 100 live pins are unchanged. Nine schedules remain paused. Narrator was left running because the safety stop prevented UI cleanup; the user can exit with Windows+Ctrl+Enter. Preserve the gate as blocked throughout.
''',encoding='utf-8')
    write(OUT/'execution_receipt.json',{'gate_blocked':True,
      'artifact_sha256':{str(p.relative_to(OUT)):sha(p) for p in OUT.rglob('*') if p.is_file()},
      'report_sha256':{str(report.relative_to(ROOT)):sha(report)}})
    receipt=read(OUT/'execution_receipt.json');assert all(sha(OUT/p)==h for p,h in receipt['artifact_sha256'].items())
    print(json.dumps({'sealed':str(OUT),'packet_sha256':sha(OUT/'scientific_evidence_packet.json'),
                      'artifacts_verified':len(receipt['artifact_sha256']),'gate_blocked':True,'combined_acceptance':False}))


if __name__=='__main__':main()
