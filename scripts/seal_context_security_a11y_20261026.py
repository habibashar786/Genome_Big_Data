"""Seal scoped security/accessibility evidence without granting release approval."""
import hashlib
import json
import shutil
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/'.tools/context-security-a11y-20261026'
FINAL=ROOT/'.tools/context-security-a11y-20261026-final'
OUT=ROOT/'docs/project_management/evidence/context_security_a11y_20261026'


def read(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,x): p.write_text(json.dumps(x,indent=2),encoding='utf-8')
def docker(*args): return subprocess.check_output(['docker',*args],text=True).strip()


def main():
    assert not OUT.exists(), 'Never overwrite sealed evidence'
    prior=ROOT/'docs/project_management/evidence/context_soak_20261026/scientific_evidence_packet.json'
    assert sha(prior)=='e113953fe9db9f8ade744e3b4d0000cf2f39af3bf6b2fb0f291b4f577c800144'
    receipt=read(prior.parent/'execution_receipt.json')
    assert all(sha(prior.parent/p)==h for p,h in receipt['artifact_sha256'].items())
    for path in [RAW,FINAL]:
        assert read(path/'security-complete.json')['complete']
        assert read(path/'http_acceptance.json')['assertions_passed']
        fixtures=read(path/'fixture_equivalence.json')
        assert len(fixtures)==7 and all(r['equal'] for r in fixtures)
        assert read(path/'live-before.json')==read(path/'live-after.json')
        assert all(r['read_only'] and not r['privileged'] and not r['ports']
                   and 'ALL' in r['cap_drop'] and 'no-new-privileges:true' in r['security_opt']
                   and r['user'] in ['appuser','101:101'] for r in read(path/'runtime-security.json'))
    identity=(FINAL/'frontend-identity.txt').read_text()
    assert 'uid=101(nginx)' in identity and 'CapEff:\t0000000000000000' in identity and 'NoNewPrivs:\t1' in identity
    tests=read(RAW/'frontend-tests.json')
    assert tests['success'] and tests['numPassedTests']==49 and tests['numFailedTests']==0
    suites=ET.parse(RAW/'security-tests.xml').getroot().findall('testsuite')
    assert sum(int(s.attrib['tests']) for s in suites)==37
    assert all(int(s.attrib.get(k,0))==0 for s in suites for k in ['errors','failures','skipped'])
    audits=[{'file':p.name,**read(p)} for p in sorted(RAW.glob('browser-audit*.json'))]
    clean=[r for r in audits if r['scope']=='app' and not r['violations'] and not r['incomplete']]
    assert clean and '3572' in clean[-1]['context_result']
    scan=read(RAW/'frontend-final.sarif.json')['runs'][0]['tool']['driver']['rules']
    assert len(scan)==1 and scan[0]['id']=='CVE-2026-107891'
    import yaml
    ci=yaml.safe_load((ROOT/'.github/workflows/ci.yml').read_text(encoding='utf-8'))
    assert next(s for s in ci['jobs']['security']['steps'] if s.get('uses','').startswith('aquasecurity/trivy-action'))['with']['ignore-unfixed'] is False
    pins=read(ROOT/'.tools/population-xml-20261024/isolation_before.json')
    assert len(pins)==100 and all(sha(ROOT/p)==h for p,h in pins.items())
    policy=read(ROOT/'contracts/source_annotation_shapes_policy.draft.json')
    assert not policy['effective'] and not policy['activation']['automatic_activation']
    query="SELECT json_agg(t) FROM (SELECT dag_id,is_paused FROM dag WHERE dag_id LIKE 'genomeflow_local_fresh_daily%' ORDER BY dag_id) t;"
    schedules=json.loads(docker('exec','genomeflow_postgres','psql','-X','-U','airflow','-d','genomeflow_acceptance_20261021','-At','-c',query))
    assert len(schedules)==9 and all(r['is_paused'] for r in schedules)
    for project in ['genomeflow-context-security-20261026','genomeflow-context-security-final-20261026']:
        assert not docker('ps','-aq','--filter','label=com.docker.compose.project='+project)
        assert not docker('network','ls','-q','--filter','label=com.docker.compose.project='+project)
    current=json.loads(docker('inspect',*docker('ps','-q').split()))
    live=[{'name':r['Name'],'id':r['Id'],'image':r['Image'],'started':r['State']['StartedAt'],
           'ports':r['HostConfig']['PortBindings']} for r in current]
    assert sorted(live,key=lambda r:r['id'])==sorted(read(RAW/'live-before.json'),key=lambda r:r['id'])
    assert all(b['HostIp'] in ['127.0.0.1','::1'] for r in live for rows in (r['ports'] or {}).values() for b in rows)
    listeners=json.loads(subprocess.check_output(['powershell','-NoProfile','-Command',
      "@(Get-NetTCPConnection -State Listen -LocalPort 5184,8094 -ErrorAction SilentlyContinue | Select-Object LocalAddress,LocalPort) | ConvertTo-Json -Compress"],text=True).strip() or '[]')
    assert not listeners
    previous_sources=read(ROOT/'docs/project_management/evidence/context_followup_20261025/execution_receipt.json')['source_sha256']
    changes={p:{'prior':h,'current':sha(ROOT/p)} for p,h in previous_sources.items() if sha(ROOT/p)!=h}
    assert set(changes)<=set(['frontend/src/v2/ContextReview.jsx','frontend/src/v2/ContextReview.test.jsx','frontend/src/browserReviewAudit.js'])
    write(RAW/'isolation-verification.json',{'live_pins_verified':100,'live_services_unchanged':live,
          'paused_schedules':schedules,'isolated_stacks_removed':True,'loopback_listeners':listeners,'source_changes':changes})
    write(RAW/'native-listening.json',{
      'question':'What did Narrator actually announce? Report whether Review VariationID, Inspect source context, 15592 gate blocked/pending, and 3572 showing 51 through 100 of 137 were heard; note missing/repeated output.',
      'readiness_response_verbatim':'I can listen now','listening_response_verbatim':'yes',
      'interpretation':'Affirmative listening feedback for requested checks; not an itemized transcript or independent approval.',
      'native_keyboard_focus_acceptance':False,
      'limitation':'Native UIA repeatedly reported address bar focus despite page interactions. Functional mouse/pagination outcomes verified; full keyboard/focus acceptance remains open.',
      'native_functional_cases_before_group_role_fix':['15592 blocked/pending, 1 through 3 of 3','3572 blocked/pending, 51 through 100 of 137'],
      'after_group_role_fix':'3572 page one verified with named pagination group; final application audit 0 violations/0 incomplete',
      'independent_accessibility_approval':False})
    write(RAW/'security-decisions-required.json',[
      {'id':'SEC-OS-01','decision':'Independent applicability/remediation or scoped risk disposition for retained high zlib advisory; no suppression inferred','reviewer':None,'approval':None},
      {'id':'SEC-OS-02','decision':'Disposition remaining Debian OS advisories against exact API image; earlier supported repository check had no upgrades','reviewer':None,'approval':None},
      {'id':'SEC-OS-03','decision':'Supported musl patch or explicit scoped disposition; final frontend still reports CVE-2026-107891','reviewer':None,'approval':None},
      {'id':'SEC-DEPLOY-01','decision':'Approve actual ingress TLS hostname/certificate/trust chain, identity issuer/audience/roles, rate budgets/storage/bypass tests, secret manager/rotation and fallback removal, network/audit policy, and independent penetration testing before exposure beyond localhost','reviewer':None,'approval':None}])
    OUT.mkdir(parents=True)
    for source,label in [(RAW,'initial-and-native'),(FINAL,'final-candidate')]:
        dest=OUT/label;dest.mkdir()
        for p in source.iterdir():
            if p.is_file(): shutil.copy2(p,dest/p.name)
    source_dir=OUT/'source';source_dir.mkdir()
    source_files=['.github/workflows/ci.yml','frontend/src/v2/ContextReview.jsx','frontend/src/v2/ContextReview.test.jsx',
                  'frontend/src/browserReviewAudit.js','Dockerfile.frontend','docker/nginx.conf',
                  'scripts/review_context_security_20261026.py','scripts/seal_context_security_a11y_20261026.py']
    for name in source_files:
        dest=source_dir/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/name,dest)
    images={r['name']:r['image'] for r in read(FINAL/'runtime-security.json')}
    decisions=read(prior.parent/'decision_record.template.json')
    assert all(d['decision'] is None for d in decisions['scientific_decisions'].values())
    packet={'date':'2026-10-26','gate_blocked':True,'scientific_approval':False,
            'prior_packet':{'path':str(prior.relative_to(ROOT)),'sha256':sha(prior)},
            'scientific_decisions':decisions['scientific_decisions'],'candidate_image_ids':images,
            'native_spoken_feedback':'User affirmative yes retained verbatim; independent and keyboard/focus approval pending',
            'final_application_audit':{'scope':'app','violations':0,'incomplete':0,'artifact':clean[-1]['file']},
            'full_page_extension_findings_retained':True,'frontend_tests':49,'host_api_tests':37,
            'final_candidate_fixtures':7,'final_candidate_http_cases':24,
            'security_scans':{'api':'same exact image; prior 28 OS advisories retained','new_frontend_advisories':1},
            'release_approval':False,'performance_scope':'Prior five-minute soak used the prior frontend/configuration. New frontend/non-root configuration has compatibility checks, not a repeated soak or independent acceptance.',
            'open_gates':['SCI-01–SCI-06','native keyboard/focus and independent accessibility','SEC-OS-01–03 and external deployment security','independent intended-host performance acceptance','migration/publication/rollback and explicit activation'],
            'artifact_sha256':{str(p.relative_to(OUT)):sha(p) for p in OUT.rglob('*') if p.is_file()}}
    write(OUT/'scientific_evidence_packet.json',packet)
    decisions['packet_sha256']=sha(OUT/'scientific_evidence_packet.json')
    write(OUT/'decision_record.template.json',decisions)
    report=ROOT/'docs/project_management/context_security_a11y_review_20261026.md'
    report.write_text('''# Security and native accessibility review — 2026-10-26

**The existing gene-link gate remains blocked: 2,895/49,981 (5.79%) against 5%. SCI-01–SCI-06 remain unsigned and nine fresh schedules remain paused.** No active deployment, scientific activation, training or MLflow promotion occurred.

Use the [latest packet](evidence/context_security_a11y_20261026/scientific_evidence_packet.json), [unsigned decision template](evidence/context_security_a11y_20261026/decision_record.template.json) and [security decisions](evidence/context_security_a11y_20261026/initial-and-native/security-decisions-required.json). All earlier evidence, including the completed candidate performance soak, remains chained and unmodified.

## Findings addressed

CI-SEC-01: the repository's high/critical Trivy configuration excluded unfixed advisories. `ignore-unfixed` is now false; YAML was parsed and checked. No CI workflow run is claimed, and no waiver was added.

SEC-RUNTIME-01: the prior frontend rehearsal used nginx's default root identity/capabilities. Both initial and rebuilt candidates were exercised in isolation with UID/GID 101, all capabilities dropped, no-new-privileges, read-only root and temporary writable runtime directories. `/proc/1/status` confirmed UID 101, zero effective capabilities and NoNewPrivs=1. Seven exact API fixtures and 24 HTTP/security/cache cases passed on each pair. The final [Compose candidate](evidence/context_security_a11y_20261026/final-candidate/compose.json) binds exact image IDs. This hardening is a reviewed candidate override, not an active deployment or a changed image-default user. The harmless nginx warning about its root-only user directive is retained.

A11Y-PAG-01: native Edge's full-page audit found an untyped labelled pagination div. Added `role="group"` and a named-group regression assertion. All 49 frontend tests pass. Native Edge exposes the named group. The final application-scope audit, with the independently scrollable sidebar logo revealed, has zero violations and zero incomplete checks. The earlier obscured-logo contrast check and full-page findings are preserved. The two full-page violation categories originate in extension-injected controls/images; user extensions were not altered. Application-scope success is not a clean whole-browser or independent WCAG certification.

## Native listening and limits

Native Edge accepted 15592 and displayed blocked/pending plus 1 through 3 of 3; 3572 pagination displayed 51 through 100 of 137 with blocked/pending status, and pagination controls remained mounted while loading. Those cases preceded the later semantic group-role repair; 3572 page one and application audit were verified after repair. The user replied “I can listen now” and “yes” to the requested announcement checks. Both responses and the question are preserved verbatim. This is affirmative human listening feedback, not an itemized transcript or independent approval. Native UIA focus repeatedly reported the address bar despite page actions, so reliable native keyboard/focus acceptance remains open. No Computer Use safety stop occurred in this attempt.

37 targeted API/context tests passed in host Python 3.14 with unrelated pytest auto-plugins disabled. The initial sandbox attempt stalled and was stopped. Host tests emitted existing dependency/deprecation and scikit-learn 1.7.2 versus artifact 1.9.1 compatibility warnings; they do not qualify host inference. The isolated API uses the unchanged locked candidate with scikit-learn 1.9.1, and exact context fixtures passed. No host package or persisted model was changed.

## Security decisions still open

The rebuilt frontend's unfiltered Docker Scout scan still has one musl advisory (CVE-2026-107891). The unchanged API image retains the earlier 28 OS advisories, including high zlib. Earlier October 26 supported-repository checks reported zero Debian upgrades and only musl 1.2.6-r3. No applicability finding or security exception is signed. Docker Scout candidate metadata transmission was previously explicitly authorized. No new full-repository secret scan, penetration test, TLS/auth/rate-limit or secret-manager validation is claimed.

Live port mappings were verified loopback-only; `.env` is git-ignored, which is not a comprehensive secret audit. Public exposure remains blocked pending approved TLS/certificate/trust-chain evidence, identity issuer/audience/role rules, per-principal rate budgets/persistence/bypass tests, managed secrets/rotation/fallback removal, network and audit retention controls, and independent security review. Reviewer identities, exact deployment and acceptance decisions remain unassigned.

Both isolated stacks/networks and API/Vite loopback servers are stopped. All 100 live pins, active service identities/start times and paused schedules were verified unchanged. The prior performance soak applies to its recorded frontend/configuration; the new role/non-root candidate has compatibility validation but no repeated soak or independent performance acceptance. All scientific and release approvals remain required before authorized migration/publication/rollback, explicit activation and fresh quality → analytics → training → MLflow → final verification. Scheduling and promotion require separate authorization. Narrator was already running and is left for the user to exit if desired (Windows+Ctrl+Enter).
''',encoding='utf-8')
    write(OUT/'execution_receipt.json',{'gate_blocked':True,
          'artifact_sha256':{str(p.relative_to(OUT)):sha(p) for p in OUT.rglob('*') if p.is_file()},
          'report_sha256':{str(report.relative_to(ROOT)):sha(report)}})
    receipt=read(OUT/'execution_receipt.json')
    assert all(sha(OUT/p)==h for p,h in receipt['artifact_sha256'].items())
    print(json.dumps({'packet':str(OUT/'scientific_evidence_packet.json'),'sha256':sha(OUT/'scientific_evidence_packet.json'),
                      'artifacts_verified':len(receipt['artifact_sha256']),'gate_blocked':True}))


if __name__=='__main__': main()
