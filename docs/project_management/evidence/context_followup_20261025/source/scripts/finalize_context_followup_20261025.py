"""Seal follow-up evidence; retain all unresolved independent release gates."""
import collections
import hashlib
import json
import shutil
import socket
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / '.tools/context-followup-20261025'
OUT = ROOT / 'docs/project_management/evidence/context_followup_20261025'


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
    return {'file': name, 'sha256': sha(RAW / name), 'advisories': len(rules),
            'severity': dict(collections.Counter(r['properties']['cvssV3_severity'] for r in rules))}


def main():
    if OUT.exists():
        raise ValueError('Do not overwrite sealed evidence')
    prior = ROOT / 'docs/project_management/evidence/context_os_accessibility_20261024/scientific_evidence_packet.json'
    packet = read(prior)
    prior_receipt = read(prior.parent / 'execution_receipt.json')
    assert all(sha(prior.parent / p) == h for p, h in prior_receipt['artifact_sha256'].items())
    assert all(sha(ROOT / p) == h for p, h in prior_receipt['report_sha256'].items())
    assert packet['gate_blocked'] and packet['scientific_approval'] is False
    assert len(packet['review_decisions']) == 6 and all(d['decision'] is None for d in packet['review_decisions'].values())
    policy = read(ROOT / 'contracts/source_annotation_shapes_policy.draft.json')
    assert policy['effective'] is False and policy['activation']['automatic_activation'] is False
    pins = read(ROOT / '.tools/population-xml-20261024/isolation_before.json')
    changed = [p for p, h in pins.items() if sha(ROOT / p) != h]
    assert len(pins) == 100 and not changed, changed
    query = "SELECT json_agg(t) FROM (SELECT dag_id,is_paused FROM dag WHERE dag_id LIKE 'genomeflow_local_fresh_daily%' ORDER BY dag_id) t;"
    schedules = json.loads(docker('exec', '-i', 'genomeflow_postgres', 'psql', '-X', '-U', 'airflow', '-d', 'genomeflow_acceptance_20261021', '-v', 'ON_ERROR_STOP=1', '-At', '-c', query))
    assert len(schedules) == 9 and all(r['is_paused'] for r in schedules)
    services = [{'name': d['Name'], 'id': d['Id'], 'image': d['Image'], 'started': d['State']['StartedAt']}
                for d in json.loads(docker('inspect', *docker('ps', '-q').splitlines()))]
    previous_services = packet['current_live_verification']['existing_services_unchanged']
    assert sorted(services, key=lambda r: r['id']) == sorted(previous_services, key=lambda r: r['id'])
    assert not docker('ps', '-a', '-q', '--filter', 'label=com.docker.compose.project=genomeflow-context-followup-20261025')
    assert not docker('network', 'ls', '-q', '--filter', 'label=com.docker.compose.project=genomeflow-context-followup-20261025')
    ports = {}
    for port in [5184, 8094]:
        with socket.socket() as connection:
            connection.settimeout(2)
            ports[str(port)] = connection.connect_ex(('127.0.0.1', port))
    assert read(RAW / 'loopback-listeners.json') == []
    suites = ET.parse(RAW / 'python-tests.xml').getroot().findall('testsuite')
    assert sum(int(s.attrib['tests']) for s in suites) == 48
    assert all(int(s.attrib.get(k, 0)) == 0 for s in suites for k in ['errors', 'failures', 'skipped'])
    ui = read(RAW / 'frontend-tests-corrected.json')
    assert ui['success'] and ui['numPassedTests'] == 49 and ui['numFailedTests'] == 0
    indexes = read(RAW / 'cold-index-equivalence.json')
    assert indexes['annotations']['rows_checked'] == 49981 and indexes['relationships']['rows_checked'] == 508451
    assert all(r['positions_equal'] for r in indexes.values())
    assert read(RAW / 'variant-layout-equivalence.json')['equal']
    assert read(RAW / 'variant-layout-equivalence.json')['rows'] == 100
    baseline = read(RAW / 'baseline-cold.json')
    optimized = read(RAW / 'optimized-cold.json')
    assert baseline['body_sha256'] == optimized['body_sha256']
    assert baseline['gate_blocked'] and optimized['gate_blocked'] and not optimized['scientific_approval']
    cold = [read(RAW / f'final-cold-{n}_performance.json')['summary'] for n in range(1, 4)]
    assert all(r['errors'] == 0 and all(r['engineering_guardrails'].values()) for r in cold)
    warm = read(RAW / 'final-warm_performance.json')['summary']
    population = read(RAW / 'final-population_performance.json')['summary']
    assert warm['requests'] == 960 and population['requests'] == 96
    assert all(r['errors'] == 0 and all(r['engineering_guardrails'].values()) for r in [warm, population])
    assert all(r['equal'] for r in read(RAW / 'fixture_equivalence.json'))
    assert read(RAW / 'http_acceptance.json')['assertions_passed']
    runtimes = read(RAW / 'final-runtime-inspect.json')
    assert all(r['HostConfig']['ReadonlyRootfs'] and not r['HostConfig']['Privileged']
               and not r['HostConfig']['PortBindings'] for r in runtimes)
    assert runtimes[0]['HostConfig']['NanoCpus'] == 4_000_000_000
    assert runtimes[0]['HostConfig']['Memory'] == 3 * 1024**3
    assert all(not m['RW'] for m in runtimes[0]['Mounts'] if m['Destination'] in ['/review', '/gold'])
    scans = {'api_os': scan('api-os-release-final.sarif.json'),
             'frontend_os': scan('frontend-os-final-live-fix.sarif.json'),
             'python_before': scan('api-python-packages.sarif.json'),
             'python_final': scan('api-python-packages-final.sarif.json')}
    assert [scans[n]['advisories'] for n in scans] == [28, 1, 15, 0]
    baked = read(RAW / 'final-api-verification.json')
    assert baked['native_imports'] and baked['installers_absent'] and not baked['dependency_errors']
    assert all(sha(ROOT / p) == h for p, h in baked['source'].items())
    assert all(sha(ROOT / p) == h for p, h in baked['knowledge_documents'].items())
    native = read(RAW / 'native_listening_review.json')
    assert native['post_fix_native_listening_accepted'] is False
    assert native['further_ui_input_attempted_after_stop'] is False
    audits = []
    for path in sorted(RAW.glob('browser-audit-*.json')):
        value = read(path)
        audits.append({'file': path.name, 'viewport': value['viewport'], 'scope': value['scope'],
                       'violations': len(value['violations']), 'incomplete': len(value['incomplete'])})
    assert len(audits) >= 5 and all(r['violations'] == 0 and r['incomplete'] == 0 for r in audits)
    isolation = {'live_file_pins_checked': len(pins), 'changed_live_files': changed,
                 'active_services_match_prior_packet': True, 'existing_services_unchanged': services, 'schedules': schedules,
                 'temporary_loopback_connection_results': ports,
                 'temporary_loopback_listeners': [],
                 'port_verification_boundary': 'OS listener table confirms no listeners; socket status may be inconclusive on Windows',
                 'isolated_containers_remaining': [],
                 'isolated_networks_remaining': [], 'gate_blocked': True, 'scientific_approval': False}
    write(RAW / 'isolation_verification.json', isolation)
    write(RAW / 'accessibility_summary.json', {'pre_live_repair_full_page_audits': audits,
          'layout_equivalence': {'rows': 100, 'all_fields_equal': True},
          'final_live_region_tests': 49, 'native_listening': native,
          'final_native_and_browser_retest': 'Blocked by Computer Use URL-safety stop; not accepted'})
    OUT.mkdir(parents=True)
    for file in RAW.iterdir():
        if file.is_file():
            shutil.copy2(file, OUT / file.name)
    shutil.copytree(RAW / 'production-build', OUT / 'production-build')
    source_files = ['Dockerfile', 'Dockerfile.frontend', 'requirements-api.lock.txt',
                    'frontend/src/v2/ContextReview.jsx', 'frontend/src/v2/ContextReview.test.jsx',
                    'frontend/src/pages/VariantExplorer.jsx', 'frontend/src/pages/EvidenceRequests.test.jsx',
                    'frontend/src/useCompactLayout.js', 'frontend/src/index.css',
                    'frontend/src/browserReviewAudit.js', 'frontend/vite.review.config.js',
                    'scripts/run_browser_review_api.py', 'scripts/profile_context_cold.py', 'scripts/verify_context_runtime.py',
                    'scripts/validate_context_perf01.py', 'scripts/validate_context_deployment.py',
                    'scripts/finalize_context_followup_20261025.py', 'tests/test_context_api.py',
                    'docker/nginx.conf', *baked['source'].keys()]
    for name in source_files:
        target = OUT / 'source' / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / name, target)
    open_reviews = [
        {'id': 'SEC-OS-01–03', 'decision_needed': 'Supported OS patches or independent disposition of remaining 28 Debian/one Alpine findings', 'decision': None},
        {'id': 'A11Y-NATIVE-01', 'decision_needed': 'Repeat actual Narrator listening and native keyboard/focus checks on the repaired final bundle; initial listening failed', 'decision': None},
        {'id': 'PERF-COLD-01', 'decision_needed': 'Accept intended-host resource limits, bounded pools and cold/soak workload; preserve all historical cold misses', 'decision': None},
    ]
    qualification = {'date_local': '2026-10-25', 'status': 'repairs_prepared_independent_release_reviews_open',
                     'full_multistage_builds': True, 'scans': scans,
                     'runtime_packaging': 'Unused global/venv pip removed; all six allowlisted knowledge documents retained; historical review archive preserved in workspace',
                     'cold_index_equivalence': indexes, 'instrumented_baseline_ms': baseline['instrumented_cold_ms'],
                     'instrumented_optimized_ms': optimized['instrumented_cold_ms'],
                     'instrumentation_boundary': 'CPU profiling and filesystem cache differences; not direct HTTP/SLA evidence',
                     'thread_configuration': {k: read(RAW / 'compose.json')['services']['api']['environment'][k] for k in ['OMP_NUM_THREADS', 'ARROW_IO_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS']},
                     'final_cold': cold, 'warm': warm, 'population': population,
                     'historical_and_uncapped_misses_retained': True,
                     'backend_tests': 48, 'frontend_tests': 49, 'exact_api_fixtures': 7, 'http_probes': 24,
                     'accessibility': read(RAW / 'accessibility_summary.json'),
                     'candidate_images': [{'id': i['Id'], 'tags': i['RepoTags']} for i in read(RAW / 'final-image-inspect.json')],
                     'open_release_reviews': open_reviews, 'release_approval': False}
    packet['date_local'] = '2026-10-25'
    packet['prior_packet'] = '../context_os_accessibility_20261024/scientific_evidence_packet.json'
    packet['prior_packet_sha256'] = sha(prior)
    packet['followup_20261025'] = qualification
    packet['current_live_verification'] = isolation
    packet['latest_technical_evidence'] = 'followup_20261025; inherited prior milestone fields remain historical'
    write(OUT / 'scientific_evidence_packet.json', packet)
    report = ROOT / 'docs/project_management/context_followup_review_20261025.md'
    cold_values = ', '.join(f"{r['max_ms']/1000:.3f}s" for r in cold)
    report.write_text(f'''# OS, accessibility and cold-load follow-up — 2026-10-25

**Gate blocked: 2,895/49,981 (5.79%) against the unchanged 5% threshold.** SCI-01–SCI-06 are unsigned; nine fresh schedules remain paused. No active rollout, contract activation, fresh pipeline, training or model promotion occurred. The [new packet](evidence/context_followup_20261025/scientific_evidence_packet.json) chains the preserved 2026-10-24 packet; the [receipt](evidence/context_followup_20261025/execution_receipt.json) binds raw results and source.

**OS/runtime remediation.** Supported Debian and Alpine repositories still offer no updates for the retained findings: API **28 OS advisories** (one high, one medium, 26 low); frontend **one unspecified-severity musl advisory**. Removing apt would remove essential base packages, so the simulation was retained and that removal was not performed. No findings were suppressed and no independent security exception was granted. The [Debian tracker](https://security-tracker.debian.org/tracker/CVE-2026-85091) still marks installed zlib vulnerable while discussing a different upstream affected range; this is evidence for qualified applicability review, not permission to mark it fixed. Alpine still offers musl r3 while the scanner names r6 as fixed.

A fresh full-image Python scan additionally reported **15 advisories**. Locations included installed global pip, the virtualenv pip's vendored components, and historical SBOM documents copied as application files. Unused global/venv installers were removed from the runtime. Packaging now copies only the knowledge API's five allowlisted documentation files plus PROJECT_SCOPE.md; all six document hashes and native imports were verified. Scientific/security archives remain intact in the workspace. The full final Python-package scan reports **zero findings**, while the OS findings remain visible. This is component removal plus packaging correction, not merely hiding metadata. Complete before/after SARIF and SPDX evidence is retained.

Both candidates were built through the full root multistage Dockerfiles with locked Python dependencies. The final frontend explicitly opts into review; the Dockerfile default remains false. Runtime installers are intentionally absent, while application dependency consistency was checked through installed metadata. Builder tooling stays in the builder stage.

**Cold profiling and mitigation.** Index construction previously materialized thousands of groups and Python position comparisons. The new contiguous-run index keeps the general fallback for scattered/nullable keys. All **49,981 annotations and 508,451 relationships** retain exactly the same group membership. Instrumented fresh-process time was **{baseline['instrumented_cold_ms']/1000:.3f}s → {optimized['instrumented_cold_ms']/1000:.3f}s**, with the same response hash; this includes profiling overhead and file-cache variation and is not an HTTP/SLA claim.

The uncapped Arrow pool exposed 18 CPU threads per worker despite a four-CPU API quota. The review configuration now explicitly uses two Arrow CPU and two I/O threads per worker, with BLAS/MKL limited to one. The unchanged production entrypoint, two workers and four-CPU/3GiB quota were used. Three final process-cold maxima were **{cold_values}**; all passed the retained five-second local guardrail with zero errors. The final 960-request workload had **{warm['p95_ms']:.1f}ms p95**, and the population workload **{population['p95_ms']:.1f}ms p95**, both error-free. A new uncapped fresh-build run reached 6.232s; the earlier 5.197s miss and all controls/repeats are preserved. The evidence does not prove one cause for every outlier. Intended-host resource/SLA/soak acceptance remains required; process-cold restarts do not flush host caches.

**Legacy-layout validation.** Narrow screens now use semantic variant cards with all fields and explicit sorting controls; long alleles expand in a keyboard-operable disclosure. Desktop tables remain available at desktop widths. All eight displayed fields match across **100 records**. Before the later live-region repair, full-page axe checks at requested 320/390/768/1280 widths and an expanded long-allele state each had **zero violations and zero incomplete checks**. These are local automated/DOM results, not an independent whole-application WCAG certificate. Raw artifacts record actual CSS viewport rounding. The legacy clipping finding is locally addressed; final native acceptance remains open.

**Narrator finding and repair — NOT accepted.** Native Edge displayed the pinned haplotype, IncludedRecord and VariationID 3572 page-two result (51–100 of 137). Narrator launched, but its protected window had higher integrity than the helper. The user heard “Inspect source context” and did **not** hear the blocked/pending or record/page-range announcements. This listening check is recorded as failed/unconfirmed, not passed.

The observed DOM lifecycle inserted an already-populated status region and removed the focused pagination button during fetch. The repair keeps a visible polite/atomic live region mounted, updates its record/range text, associates it with action buttons, and retains pagination controls with guarded aria-disabled states while hiding stale evidence. A pending-request regression verifies live-region identity and focus retention. **49 frontend tests and 48 backend tests pass.**

The native listening retest could not finish: **Computer Use stopped because it could not determine Edge's current URL confidently enough to enforce policy.** All UI interaction stopped. Therefore final native speech/focus acceptance and a final browser pass over the live-region repair remain open; earlier responsive audits are explicitly pre-repair evidence. The native Edge window and launched Narrator were left for user cleanup because the safety stop prevented UI close actions. No shell workaround was used.

**Remaining independent decisions:** SCI-01–SCI-06 against the unchanged contract/population; SEC-OS-01–03 patch/applicability/risk dispositions; A11Y-NATIVE-01 actual listening and keyboard/focus acceptance on the final bundle; PERF-COLD-01 intended-host resource/cold/soak acceptance; remaining TLS/auth/rate-limit/secrets and deployment review; authorized migration/backfill/publication/rollback; explicit activation. Only then run the fresh pipeline through quality, analytics, training, MLflow and final verification. Keep schedules paused until separately authorized.

Seven exact API fixtures and 24 final HTTP/security/cache probes passed. All 100 live pins, active service identities/start times, inactive contract and nine paused schedules were rechecked. Isolated containers/network and loopback servers were stopped. The [handoff addendum](scientific_review_handoff_followup_20261025.md) and [unsigned decision record](evidence/context_followup_20261025/decision_record.template.json) identify what reviewers must return.
''', encoding='utf-8')
    handoff = ROOT / 'docs/project_management/scientific_review_handoff_followup_20261025.md'
    handoff.write_text(f'''# Independent review handoff — 2026-10-25 addendum

**Gate remains blocked; SCI-01–SCI-06 remain unsigned; nine fresh schedules remain paused.** The scientific decisions in the [original handoff](scientific_review_handoff_20261024.md) are unchanged. Use the [latest packet](evidence/context_followup_20261025/scientific_evidence_packet.json), [artifact bindings](evidence/context_followup_20261025/review_bundle.json) and [follow-up report](context_followup_review_20261025.md).

| Item | Evidence/status | Required independent decision |
|---|---|---|
| SCI-01–SCI-06 | Contract/population/migration targets unchanged | Named approve/reject/revise decisions with exact hashes, scope and restrictions; no automatic activation |
| SEC-OS-01–03 | API 28 OS findings; frontend one musl finding; supported patches unavailable | Qualified applicability and supported remediation or explicit scoped security disposition; no exceptions signed |
| Runtime tooling | 15 Python scan findings investigated; installers removed; final scan zero; full Docker builds and doc/import compatibility checked | Review final image provenance, SBOMs and packaging scope |
| A11Y-LEGACY-01 | Narrow card layout; 100-record field equivalence; pre-live-repair full-page checks clean | Independent acceptance within final native accessibility review |
| A11Y-NATIVE-01 | Native Edge functional cases verified; user did not hear result announcements; persistent-status/focus repair tested in 49 frontend tests | Repeat actual spoken output and keyboard/focus checks on final bundle; URL-safety stop prevented retest |
| PERF-COLD-01 | Final cold maxima {cold_values}; warm p95 {warm['p95_ms']:.1f}ms; all misses retained | Intended-host thread/resource/cold/SLA/soak acceptance |

Return a new [decision record](evidence/context_followup_20261025/decision_record.template.json), bound to exact artifacts; preserve prior packets. No reviewer is assigned and no approval is inferred. Then resolve approved scientific rules/full-population QA, independent release checks, authorized migration/publication/rollback and explicit activation before fresh quality → analytics → training → MLflow → final verification. Scheduling and promotion require their own authorization.
''', encoding='utf-8')
    receipt = {'date_local': '2026-10-25', 'timezone': 'Asia/Riyadh', 'gate_blocked': True,
               'scientific_approval': False, 'prior_packet_sha256': sha(prior),
               'source_sha256': {p: sha(ROOT / p) for p in source_files},
               'report_sha256': {str(p.relative_to(ROOT)).replace('\\', '/'): sha(p) for p in [report, handoff]},
               'artifact_sha256': {str(p.relative_to(OUT)).replace('\\', '/'): sha(p) for p in OUT.rglob('*') if p.is_file()},
               'isolation': isolation, 'native_acceptance': False, 'open_reviews': open_reviews}
    write(OUT / 'execution_receipt.json', receipt)
    template = {'gate_blocked': True, 'scientific_approval': False, 'scientific_decisions': packet['review_decisions'],
                'release_decisions': open_reviews, 'packet_sha256': sha(OUT / 'scientific_evidence_packet.json'),
                'receipt_sha256': sha(OUT / 'execution_receipt.json'),
                'instructions': 'Return a new named, dated, reasoned record, with exact artifact hashes, scope and restrictions. No implied activation.'}
    write(OUT / 'decision_record.template.json', template)
    old_bundle = read(prior.parent / 'review_bundle.json')
    bindings = dict(old_bundle['artifacts_sha256'])
    for p in [report, handoff, OUT / 'scientific_evidence_packet.json', OUT / 'execution_receipt.json', OUT / 'decision_record.template.json']:
        bindings[str(p.relative_to(ROOT)).replace('\\', '/')] = sha(p)
    write(OUT / 'review_bundle.json', {'gate_blocked': True, 'scientific_approval': False,
          'active_policy_sha256': old_bundle['active_policy_sha256'],
          'proposed_contract_sha256': old_bundle['proposed_contract_sha256'], 'artifacts_sha256': bindings})
    assert all(sha(ROOT / p) == h for p, h in bindings.items())
    print(json.dumps({'packet_sha256': sha(OUT / 'scientific_evidence_packet.json'),
                      'live_pins': len(pins), 'paused_schedules': len(schedules),
                      'backend_tests': 48, 'frontend_tests': 49, 'native_acceptance': False,
                      'gate_blocked': True, 'evidence': str(OUT)}, indent=2))


if __name__ == '__main__':
    main()
