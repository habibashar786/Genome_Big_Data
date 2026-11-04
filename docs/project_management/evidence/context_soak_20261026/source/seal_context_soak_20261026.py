"""Verify and seal the browser-independent performance review."""
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / '.tools/context-soak-20261026'
OUT = ROOT / 'docs/project_management/evidence/context_soak_20261026'


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, indent=2), encoding='utf-8')


def fields(text):
    return {k: int(v) for k, v in (line.split() for line in text.strip().splitlines())}


def docker(*args):
    return subprocess.check_output(['docker', *args], text=True).strip()


def validate_http(rows):
    def h(row, name):
        return [v for k, v in row['headers'] if k.lower() == name.lower()]
    assert len(rows) == 24
    assert all(len(h(r, 'Content-Security-Policy')) == 1 for r in rows)
    assert all(h(r, 'X-Content-Type-Options') == ['nosniff'] for r in rows)
    assert all(h(r, 'X-Frame-Options') == ['DENY'] for r in rows)
    assert rows[1]['status'] == 404 and h(rows[1], 'Cache-Control') == ['no-store']
    assert [r['status'] for r in rows[2:8]] == [200, 200, 404, 422, 422, 422]
    assert not h(rows[8], 'Access-Control-Allow-Origin')
    assert rows[9]['status'] == 400 and rows[10]['status'] == 400
    assert all(r['status'] == 404 for r in rows[11:16])
    assert h(rows[16], 'Cache-Control') == ['public, max-age=31536000, immutable']
    assert rows[17]['status'] == 304 and h(rows[18], 'Content-Encoding') == ['gzip']
    assert rows[19]['status'] == 304 and h(rows[19], 'Cache-Control') == ['no-cache']
    assert rows[20]['status'] == 200 and h(rows[20], 'Cache-Control') == ['no-store']
    assert all(r['status'] == 200 and json.loads(r['body']) for r in rows[21:23])
    assert h(rows[23], 'Access-Control-Allow-Origin') == ['http://127.0.0.1:5194']
    for r in [rows[2], rows[3], rows[8], rows[20], rows[23]]:
        data = json.loads(r['body'])
        assert data['gate_blocked'] and not data['scientific_approval']


def main():
    assert not OUT.exists(), 'Never overwrite sealed evidence'
    prior = ROOT / 'docs/project_management/evidence/context_final_20261026/scientific_evidence_packet.json'
    assert sha(prior) == 'ba97863fa904398ad7eb1291d60b8a60f9aefb309368df378d9a2e110a296e12'
    receipt = read(prior.parent / 'execution_receipt.json')
    assert all(sha(prior.parent / p) == h for p,h in receipt['artifact_sha256'].items())
    results = read(RAW / 'results.json')
    assert results['complete'] and results['gate_blocked'] and not results['scientific_approval']
    cleanup = read(RAW / 'cleanup-verification.json')
    assert cleanup['active_services_unchanged'] and not cleanup['isolated_container_ids'] and not cleanup['isolated_network_ids']
    fixture = read(RAW / 'fixture_equivalence.json')
    assert len(fixture) == 7 and all(r['equal'] for r in fixture)
    validate_http(read(RAW / 'http_http.json'))
    write(RAW / 'http_acceptance.json', {'assertions_passed': True, 'responses': 24,
          'verification': 'offline assertions over captured raw responses; no added traffic during soak'})
    soak = read(RAW / 'soak.json')
    assert soak['elapsed_s'] >= 300 and len(soak['rounds']) > 1
    summaries = results['cold'] + [results['population']] + soak['rounds']
    assert all(s['errors'] == 0 and all(s['engineering_guardrails'].values()) for s in summaries)
    assert not results['findings']
    # Independently reconcile each request, rather than trusting summary counters.
    all_warm = []
    for row in soak['rounds']:
        data = read(RAW / (row['label'] + '_performance.json'))
        assert len(data['requests']) == row['requests'] == 960
        for r in data['requests']:
            assert r['status'] == 200
            state = r['review_state']
            assert state['gate_blocked'] and not state['scientific_approval']
            assert state['variation_id'] == r['path'].split('/')[-1].split('?')[0]
        all_warm.extend(r['ms'] for r in data['requests'])
    assert len(all_warm) == soak['requests']
    samples = read(RAW / 'resource-samples.json')
    assert len(samples) == len(soak['rounds']) + 1
    assert all(fields(s['memory.events'])['oom'] == 0 and fields(s['memory.events'])['oom_kill'] == 0
               and fields(s['memory.events'])['max'] == 0 for s in samples)
    before, after = fields(samples[0]['cpu.stat']), fields(samples[-1]['cpu.stat'])
    durations = sorted(all_warm)
    resource = {'memory_peak_bytes': max(int(s['memory.peak']) for s in samples),
                'memory_current_start_bytes': int(samples[0]['memory.current']),
                'memory_current_end_bytes': int(samples[-1]['memory.current']),
                'memory_current_sample_min_bytes': min(int(s['memory.current']) for s in samples),
                'memory_current_sample_max_bytes': max(int(s['memory.current']) for s in samples),
                'oom_or_limit_events': fields(samples[-1]['memory.events']),
                'cpu_throttled_usec_before_soak': before['throttled_usec'],
                'cpu_throttled_usec_during_soak': after['throttled_usec']-before['throttled_usec'],
                'cpu_throttled_periods_during_soak': after['nr_throttled']-before['nr_throttled']}
    runtime = read(RAW / 'runtime-summary.json')
    host = runtime['HostConfig']
    assert host['ReadonlyRootfs'] and not host['Privileged'] and not host['PortBindings']
    assert host['NanoCpus'] == 4_000_000_000 and host['Memory'] == 3*1024**3
    assert runtime['RestartCount'] == 0 and not runtime['State']['OOMKilled']
    assert all(not m['RW'] for m in runtime['Mounts'] if m['Destination'] in ['/gold','/review'])
    pins = read(ROOT / '.tools/population-xml-20261024/isolation_before.json')
    assert len(pins) == 100 and all(sha(ROOT / p) == h for p,h in pins.items())
    sources = read(ROOT / 'docs/project_management/evidence/context_followup_20261025/execution_receipt.json')['source_sha256']
    assert all(sha(ROOT / p) == h for p,h in sources.items())
    policy = read(ROOT / 'contracts/source_annotation_shapes_policy.draft.json')
    assert not policy['effective'] and not policy['activation']['automatic_activation']
    query = "SELECT json_agg(t) FROM (SELECT dag_id,is_paused FROM dag WHERE dag_id LIKE 'genomeflow_local_fresh_daily%' ORDER BY dag_id) t;"
    schedules = json.loads(docker('exec','genomeflow_postgres','psql','-X','-U','airflow','-d','genomeflow_acceptance_20261021','-At','-c',query))
    assert len(schedules) == 9 and all(x['is_paused'] for x in schedules)
    assert not docker('ps','-aq','--filter','label=com.docker.compose.project=genomeflow-context-soak-20261026')
    assert not docker('network','ls','-q','--filter','label=com.docker.compose.project=genomeflow-context-soak-20261026')
    current = json.loads(docker('inspect',*docker('ps','-q').split()))
    live = [{'name':r['Name'],'id':r['Id'],'image':r['Image'],'started':r['State']['StartedAt']} for r in current]
    assert sorted(live,key=lambda r:r['id']) == sorted(read(RAW/'live-before.json'),key=lambda r:r['id'])
    summary = {'cold_max_ms': [s['max_ms'] for s in results['cold']], 'soak_duration_s': soak['elapsed_s'],
               'soak_requests': len(durations), 'soak_rounds': len(soak['rounds']),
               'measured_batch_windows_s': sum(r['elapsed_s'] for r in soak['rounds']),
               'aggregate_p95_ms': durations[int(.95*(len(durations)-1))],
               'worst_batch_p95_ms': max(r['p95_ms'] for r in soak['rounds']),
               'max_request_ms': max(durations), 'errors': 0, 'resources': resource,
               'population_p95_ms': results['population']['p95_ms'],
               'gate_blocked': True, 'scientific_approval': False, 'independent_acceptance': False}
    write(RAW / 'review_summary.json', summary)
    write(RAW / 'isolation-verification.json', {'live_files_verified':len(pins), 'source_files_verified':len(sources),
          'paused_schedules':schedules,'live_services_unchanged':live,'isolated_stack_removed':True})
    OUT.mkdir(parents=True)
    for p in RAW.iterdir():
        if p.is_file() and p.name not in ['host.txt']:
            shutil.copy2(p, OUT/p.name)
    (OUT/'source').mkdir()
    for p in ['scripts/qualify_context_soak_20261026.py','scripts/seal_context_soak_20261026.py',
              'scripts/validate_context_perf01.py','scripts/validate_context_deployment.py']:
        shutil.copy2(ROOT/p,OUT/'source'/Path(p).name)
    decision = read(prior.parent / 'decision_record.template.json')
    assert all(x['decision'] is None for x in decision['scientific_decisions'].values())
    packet = {'date':'2026-10-26','gate_blocked':True,'scientific_approval':False,
              'prior_packet':{'path':str(prior.relative_to(ROOT)),'sha256':sha(prior)},
              'scientific_decisions':decision['scientific_decisions'],'performance':summary,
              'scope':'Pinned candidates on user-selected Docker Desktop; no browser interaction or active deployment',
              'open_reviews':['SCI-01–SCI-06','independent PERF-COLD-01 acceptance','A11Y-NATIVE-01',
                              'SEC-OS-01–03 and deployment security','migration/publication/rollback and explicit activation'],
              'artifact_sha256':{str(p.relative_to(OUT)):sha(p) for p in OUT.rglob('*') if p.is_file()}}
    write(OUT/'scientific_evidence_packet.json',packet)
    decision['packet_sha256']=sha(OUT/'scientific_evidence_packet.json')
    write(OUT/'decision_record.template.json',decision)
    report=ROOT/'docs/project_management/context_soak_review_20261026.md'
    report.write_text(f'''# Browser-independent performance qualification — 2026-10-26

**The existing gate remains blocked: 2,895/49,981 (5.79%) versus 5%. SCI-01–SCI-06 remain unsigned; nine schedules remain paused.** No browser interaction, active rollout, contract activation, fresh analytics/training or MLflow promotion occurred.

The [new packet](evidence/context_soak_20261026/scientific_evidence_packet.json) chains the preserved interrupted-review packet. [Summary](evidence/context_soak_20261026/review_summary.json), raw per-request evidence, command receipts, runtime configuration and resource samples are sealed together. All {len(sources)} prior source hashes and 100 live pins match; existing service identities and start times are unchanged.

## Candidate results

Three process-cold concurrency-eight maxima were {', '.join(f'{v/1000:.3f}s' for v in summary['cold_max_ms'])}; all passed the unchanged five-second local guardrail with zero errors. Readiness probes touched only health. Restarts retain the host file cache; these are cold snapshot loads, not machine/host-cache cold tests. The 4.548s first run is retained and is materially slower than the prior October 25 final runs. No single cause is established, and its limited margin supports keeping independent cold acceptance open.

A {summary['soak_duration_s']:.1f}-second candidate soak completed {summary['soak_rounds']} sequential batches of 960 requests ({summary['soak_requests']:,} requests total), concurrency eight. Aggregate p95 was {summary['aggregate_p95_ms']:.1f}ms; worst batch p95 {summary['worst_batch_p95_ms']:.1f}ms; maximum {summary['max_request_ms']:.1f}ms. All batches passed the unchanged one-second warm p95 guardrail with zero errors/cross-ID responses and blocked/unapproved state retained. Measured batch request windows total {summary['measured_batch_windows_s']:.1f}s. Runner startup and resource sampling gaps are included in elapsed duration; this is a bounded repeated-batch soak, not uninterrupted saturation or an approved production SLA. The 96-case population sample p95 was {summary['population_p95_ms']:.1f}ms. Seven exact API fixtures and 24 HTTP/security/cache responses passed.

Peak cgroup memory was {resource['memory_peak_bytes']:,} bytes under the 3GiB API limit. Sampled current memory changed from {resource['memory_current_start_bytes']:,} to {resource['memory_current_end_bytes']:,} bytes; no OOM or memory-limit events occurred. CPU throttling before soak was {resource['cpu_throttled_usec_before_soak']:,} microseconds; during soak {resource['cpu_throttled_usec_during_soak']:,} microseconds across {resource['cpu_throttled_periods_during_soak']} periods. Quota effects are retained rather than suppressed. Five minutes does not establish long-term leak freedom or capacity. Two production workers, four CPU quota, bounded Arrow/BLAS pools, read-only inputs/root and no published ports were retained. No automatic container restart or OOM was observed.

## Findings and disposition

No application performance guardrail failed, so application code and quotas were not changed. QA found that the generic `http` probe label records responses without enabling the harness's conditional acceptance assertions. The sealing verifier now independently applies every existing acceptance assertion to all 24 captured responses; all passed without injecting extra traffic into the soak. Historical cold misses and OS advisories remain in the evidence chain. No security waiver, native accessibility pass or scientific approval is inferred.

The isolated stack and network were removed. Independent PERF-COLD-01 acceptance still must approve the intended workload/SLA, cold margin, resource configuration and required longer soak. Native Edge/Narrator retest, OS/security dispositions and deployment TLS/auth/rate-limit/secrets review remain open. Scientific decisions and approved-rule population QA, authorized migration/publication/rollback, explicit activation and separate scheduling/promotion authorization remain required before fresh quality → analytics → training → MLflow → final verification.
''',encoding='utf-8')
    handoff=ROOT/'docs/project_management/scientific_review_handoff_soak_20261026.md'
    handoff.write_text('''# Independent review handoff — performance addendum, 2026-10-26

**Existing gate blocked; SCI-01–SCI-06 unsigned; nine schedules paused.**

Review the [performance report](context_soak_review_20261026.md), [latest packet](evidence/context_soak_20261026/scientific_evidence_packet.json) and [unsigned decision template](evidence/context_soak_20261026/decision_record.template.json). The six decisions in the [original scientific handoff](scientific_review_handoff_20261024.md) are unchanged.

PERF-COLD-01 now has three passing process-cold runs and a completed five-minute concurrent repeated-batch soak on user-selected Docker Desktop. A qualified independent reviewer must decide whether the recorded workload, cold margin, quota/pool configuration and soak duration satisfy the intended release requirements, or specify further tests. This is candidate evidence only. Security and native accessibility gates remain open as recorded in the [previous addendum](scientific_review_handoff_followup_20261025.md); no new browser or security acceptance is claimed.

Return named, dated approve/reject/revise decisions bound to exact artifact hashes, scope, rationale and restrictions. Preserve all prior packets. Do not activate the successor contract, resume schedules or promote models through this review record.
''',encoding='utf-8')
    write(OUT/'execution_receipt.json',{'gate_blocked':True,
          'artifact_sha256':{str(p.relative_to(OUT)):sha(p) for p in OUT.rglob('*') if p.is_file()},
          'report_sha256':{str(p.relative_to(ROOT)):sha(p) for p in [report,handoff]}})
    receipt=read(OUT/'execution_receipt.json')
    assert all(sha(OUT/p)==h for p,h in receipt['artifact_sha256'].items())
    print(json.dumps({'sealed':str(OUT),'packet_sha256':sha(OUT/'scientific_evidence_packet.json'),
                      'artifacts_verified':len(receipt['artifact_sha256']),'summary':summary},indent=2))


if __name__ == '__main__':
    main()
