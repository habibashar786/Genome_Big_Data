"""Seal the security finding, correction and unresolved independent decisions."""
import collections
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'docs/project_management/evidence/context_background_security_20261026'
OS=ROOT/'.tools/context-background-os-20261026'
FIX=ROOT/'.tools/context-background-security-20261026-fixed'
FAIL=ROOT/'.tools/context-background-security-20261026'

def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):p.write_text(json.dumps(v,indent=2),encoding='utf-8')
def docker(*args):return subprocess.check_output(['docker',*args],text=True).strip()

def main():
    assert not OUT.exists(), 'Never overwrite a sealed packet'
    prior=ROOT/'docs/project_management/evidence/context_background_replay_20261026'
    assert sha(prior/'scientific_evidence_packet.json')=='7b6f0f23f56a24a7a0dac36714e700271fa2a0b2a8779bcb97d37a52fd00b6f5'
    assert all(sha(prior/n)==h for n,h in read(prior/'execution_receipt.json')['artifact_sha256'].items())
    legacy=ROOT/'docs/project_management/evidence/context_combined_os_20261026'
    assert sha(legacy/'scientific_evidence_packet.json')=='c9c16a3a6fee5a2e26c9e9bd999bec2fa4f61ef258f61a4d5b3628c5e19a5145'
    assert all(sha(legacy/n)==h for n,h in read(legacy/'execution_receipt.json')['artifact_sha256'].items())
    assert read(FIX/'security-complete.json')['complete']
    boundary=read(FIX/'extended-boundaries.json')
    assert boundary['complete'] and boundary['passed']==29
    failed=read(FAIL/'extended-boundaries-failed.json')[-1]
    assert failed['status']==405 and 'cache-control' not in failed['headers']
    fixed=[r for r in boundary['cases'] if r['label']=='review sink not mounted in frontend'][0]
    assert fixed['status']==405 and fixed['headers']['cache-control']=='no-store'
    assert read(FIX/'http_acceptance.json')['assertions_passed']
    assert read(FIX/'local-security-negative.json')['negative_cases_passed']
    assets=read(OS/'frontend-derivative-verification.json')
    assert assets['assets_identical'] and assets['added_layers']==1
    pins=read(ROOT/'.tools/population-xml-20261024/isolation_before.json')
    assert len(pins)==100 and all(sha(ROOT/n)==h for n,h in pins.items())
    draft=read(ROOT/'contracts/source_annotation_shapes_policy.draft.json')
    assert not draft['effective'] and not draft['activation']['automatic_activation']
    rows=json.loads(docker('inspect',*docker('ps','-q').split()))
    live=[dict(name=r['Name'],id=r['Id'],image=r['Image'],started=r['State']['StartedAt'],ports=r['HostConfig']['PortBindings']) for r in rows]
    baseline=read(prior/'isolation_verification.json')['active_services_unchanged']
    assert sorted(live,key=lambda r:r['id'])==sorted(baseline,key=lambda r:r['id'])
    query="SELECT json_agg(t) FROM (SELECT dag_id,is_paused FROM dag WHERE dag_id LIKE 'genomeflow_local_fresh_daily%' ORDER BY dag_id) t;"
    schedules=json.loads(docker('exec','genomeflow_postgres','psql','-X','-U','airflow','-d','genomeflow_acceptance_20261021','-At','-c',query))
    assert len(schedules)==9 and all(r['is_paused'] for r in schedules)
    identities=read(OS/'fresh-scan-images.json')
    assert identities['frontend-fixed']==assets['fixed']['image_id']
    queue=[]
    for kind in ['api','frontend-fixed']:
        assert read(OS/(kind+'-fresh-scan-result.json'))['returncode']==0
        for rule in read(OS/(kind+'-fresh.sarif.json'))['runs'][0]['tool']['driver']['rules']:
            p=rule['properties']
            queue.append(dict(candidate=kind,image_id=identities[kind],cve=rule['id'],packages=p['purls'],
                severity=p['cvssV3_severity'],affected_range=p['affected_version'],scanner_fixed_version=p['fixed_version'],
                scanner_reference=rule['helpUri'],vendor_reference=('https://security-tracker.debian.org/tracker/' if kind=='api' else 'https://security.alpinelinux.org/vuln/')+rule['id'],
                reviewer=None,decision=None,risk_accepted=False,suppressed=False))
    assert len(queue)==29
    write(OS/'fresh-os-advisory-review-queue.json',queue)
    write(OS/'vendor-review-notes.json',dict(
        date='2026-10-26',scope='Evidence for qualified independent review; no applicability waiver',
        zlib=dict(url='https://security-tracker.debian.org/tracker/CVE-2026-85091',
            observation='Tracker still lists trixie vulnerable. Its described affected upstream range begins after candidate Python zlib runtime 1.3.1; the tracker links the non-blocking feature introduction and fix. Reconcile Debian source/backports and native-library call paths before a signed disposition.',
            upstream_introduction='https://github.com/madler/zlib/commit/81cc0bebedd935daeb81b0b6e475d8786b51af3d',
            upstream_fix='https://github.com/madler/zlib/commit/df84af25dc1942490e1d1c899a07619152a46148'),
        tar=dict(url='https://security-tracker.debian.org/tracker/CVE-2025-45582',
            observation='Debian notes the issue is disputed and described by upstream. Candidate first-party import inventory found no tarfile import; absence of a direct import does not prove no extraction or transitive exposure. Named security disposition still required.',
            upstream_link='https://lists.gnu.org/archive/html/bug-tar/2025-08/msg00012.html',upstream_link_retrievable=False),
        musl=dict(url='https://security.alpinelinux.org/vuln/CVE-2026-107891',vendor_page_retrievable=False,
            observation='Repository refresh still offers 1.2.6-r3; scanner names r6 fixed. Keep finding open.'),
        supported_repositories='Debian simulation: zero upgrades. Alpine: no newer installed-package versions listed.',
        raw_queue_origin='fresh unfiltered scans of exact candidate image IDs',gate_blocked=True))
    OUT.mkdir(parents=True)
    for name,folder in [('initial-failed-rehearsal',FAIL),('fixed-rehearsal',FIX),('os-review',OS)]:
        shutil.copytree(folder,OUT/name)
    sources=['docker/nginx.conf','scripts/check_context_security_boundaries_20261026.py',
             'scripts/run_background_security_20261026.py','scripts/scan_background_candidates_20261026.py',
             'scripts/review_candidate_exposure_20261026.py','scripts/compare_frontend_assets_20261026.py',
             'scripts/seal_background_security_20261026.py','scripts/review_context_security_20261026.py',
             'scripts/review_os_advisories_20261026.py','scripts/check_context_local_security.py']
    for name in sources:
        dest=OUT/'source'/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/name,dest)
    write(OUT/'isolation_verification.json',dict(live_pins_verified=100,active_services_unchanged=live,
          paused_schedules=schedules,test_containers_removed=True,active_deployment_changed=False))
    write(OUT/'finding_dispositions.json',dict(
        **{'SEC-CACHE-01':dict(status='fixed in isolated candidate; not deployed',
            before='Frontend SPA-location 405 omitted Cache-Control.',after='Non-success document responses use no-store; success/304 use no-cache; asset rules preserved.',
            evidence='fixed-rehearsal/extended-boundaries.json')},
        native_findings=dict(status='pending per user instruction',findings=['A11Y-COMBINED-01','A11Y-COMBINED-02']),
        os_findings=dict(status='29 retained; no waivers or suppressions',severity=dict(collections.Counter(r['severity'] for r in queue))),
        independent_security_approval=False,gate_blocked=True))
    decisions=read(ROOT/'docs/project_management/evidence/context_activation_replay_20261026/decision_record.template.json')
    decisions['packet_sha256']=None
    decisions['background_security_addendum']=dict(candidate_images=identities,
        required=['Qualified review of all 29 OS rows, especially zlib source/version discrepancy, tar disputed status and musl supported fix availability.',
                  'External HTTPS, identity, rate-limit, secrets, audit and network security acceptance remains open; localhost evidence does not qualify external ingress.',
                  'Native Edge/Narrator combined acceptance pending; no foreground interaction while user works.',
                  'Independent performance acceptance must bind the exact API/frontend/config artifacts, including the new config-only frontend candidate.',
                  'SCI-01–SCI-06 signed decisions, authorized migration/backfill/rollback and release verification, then explicit activation and schedule/promotion authorization.'])
    report=ROOT/'docs/project_management/context_background_security_review_20261026.md'
    report.write_text('''# Background security review — 2026-10-26

**The existing gate remains blocked: 2,895/49,981 (5.79%) against 5%.** SCI-01–SCI-06 are unsigned, the draft contract is inactive and all nine fresh schedules remain paused. Native Edge/Narrator validation stays pending while the user works in other windows. No desktop input, active deployment, model training or promotion occurred.

## Finding addressed

SEC-CACHE-01: the expanded boundary probes reproduced a frontend 405 response without Cache-Control. The nginx document location now uses a status-aware header on every response: successful/304 documents retain no-cache and errors receive no-store. Asset caching is unchanged. The original failure is preserved, rather than overwritten.

A separate candidate `genomeflow-context-frontend:cache-errors-20261026` adds one configuration layer to the prior frontend. All 29 static UI files are byte-for-byte identical. Exact image IDs are recorded in the packet. The candidate was tested with non-root execution, a read-only root filesystem, dropped capabilities and no-new-privileges on an internal network with no published ports.

The corrected rehearsal passed 29 expanded boundary checks, 11 existing negative probes, seven exact fixtures and 24 HTTP/cache checks. These cover trusted/untrusted Host handling, allowed/denied/null Origin preflight, read-only context methods, bounded query input, JSON validation, absent API docs/review sink, excluded review recorder, missing source maps, single security/cache headers and the repaired 405 policy. CORS is not authentication; unauthenticated internal context reads remain an explicitly measured boundary, not external deployment acceptance.

## OS findings and independent decisions

Fresh unfiltered Docker Scout scans of the API and fixed frontend retain 29 OS findings: one high, one medium, 26 low and one unspecified. The supported Debian repository simulation offers zero upgrades. Alpine still offers musl r3 while the scanner names r6 fixed. No unsupported repository mixing, risk waiver or suppression was applied.

The [Debian zlib tracker](https://security-tracker.debian.org/tracker/CVE-2026-85091) still labels trixie vulnerable while describing an upstream affected range beginning after the candidate's Python zlib runtime 1.3.1. The linked upstream introduction/fix provide more evidence for qualified source/backport and exposure review, not grounds for automatic dismissal. The [Debian tar tracker](https://security-tracker.debian.org/tracker/CVE-2025-45582) notes disputed upstream behavior. A 47-file candidate first-party import inventory found no tarfile import; transitive/native exposure was not excluded. The Alpine vendor page and linked GNU discussion could not be retrieved; their absence is not evidence of safety.

The unsigned queue retains every finding. Independent reviewers must adjudicate all 29 rows or require supported remediation. External HTTPS/identity/rate-limit/secrets/network/audit acceptance, exact-artifact performance acceptance, native accessibility acceptance and SCI-01–SCI-06 remain open. Explicit migration/release/activation requirements remain in force. The prior six-case headless keyboard replay does not close the native findings.

All rehearsal containers were removed. Active service IDs/images/start times, 100 live data pins and paused schedule state were verified unchanged. No user browser or desktop focus was used.

Evidence: [packet](evidence/context_background_security_20261026/scientific_evidence_packet.json), [finding dispositions](evidence/context_background_security_20261026/finding_dispositions.json), [fresh advisory queue](evidence/context_background_security_20261026/os-review/fresh-os-advisory-review-queue.json), [unsigned decisions](evidence/context_background_security_20261026/decision_record.template.json), [prior background replay](context_background_replay_review_20261026.md).
''',encoding='utf-8')
    packet=dict(gate_blocked=True,scientific_approval=False,independent_security_approval=False,
        native_validation='pending',active_deployment_changed=False,candidate_image_ids=identities,
        prior_packet=dict(path=str((prior/'scientific_evidence_packet.json').relative_to(ROOT)),sha256=sha(prior/'scientific_evidence_packet.json')),
        prior_os_packet=dict(path=str((legacy/'scientific_evidence_packet.json').relative_to(ROOT)),sha256=sha(legacy/'scientific_evidence_packet.json')),
        scientific_decisions=decisions['scientific_decisions'],
        summary=dict(expanded_checks=29,negative_checks=11,fixtures=7,http_checks=24,os_advisories=29),
        artifact_sha256={str(p.relative_to(OUT)):sha(p) for p in OUT.rglob('*') if p.is_file()})
    write(OUT/'scientific_evidence_packet.json',packet)
    decisions['packet_sha256']=sha(OUT/'scientific_evidence_packet.json');write(OUT/'decision_record.template.json',decisions)
    write(OUT/'execution_receipt.json',dict(gate_blocked=True,report_sha256=sha(report),
        artifact_sha256={str(p.relative_to(OUT)):sha(p) for p in OUT.rglob('*') if p.is_file()}))
    print(json.dumps(dict(packet_sha256=sha(OUT/'scientific_evidence_packet.json'),gate_blocked=True)))

if __name__=='__main__':main()
