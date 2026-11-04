# Source context deployment validation — 2026-10-24

Deployment-specific security, caching and bounded performance validation are
complete in an isolated nginx/two-worker API rehearsal. Correctness, HTTP
security/cache assertions and candidate package audits pass. **Performance
acceptance remains conditional:** the provisional one-second warm p95 target
was not met consistently. **The existing gene-link gate remains blocked.**
SCI-01–SCI-06 remain unsigned. No fresh pipeline, analytics rebuild, training,
MLflow run or model promotion was executed.

## Candidate and isolation

The rehearsal uses the deployed nginx 1.27.5 runtime image and a derived API
candidate, `genomeflow-context-api:review-20261024`, with baked current API source
and patched dependencies. Its image identity is
`sha256:717b7976d890f74573c27421cd11859b042a44d77c7492e0609d165dd511d48f`.
Hashes extracted from the candidate match workspace API source. The proxy uses
the previously verified opt-in static production build and current nginx config,
mounted read-only. This is not a fresh full frontend image build or rollout.

The final profile has two Uvicorn workers, a 3 GiB / four-CPU API limit and a
256 MiB / one-CPU proxy limit. A separate one-CPU HTTP runner sends real traffic
through nginx on an internal Docker bridge. No host ports are published. Docker
Desktop did not expose the initial internal-network loopback mapping; the runner
was moved inside the network, retaining external isolation. Early startup and
incorrect runner Host-header attempts are not counted as passes. Successful
probes use the deployment's allowed loopback Host header.

The API runs as `appuser`, drops all capabilities, and has a read-only root,
read-only Gold/snapshot mounts and `no-new-privileges`. The proxy retains the
standard nginx master/worker privilege model, a read-only filesystem, temporary
runtime mounts and `no-new-privileges`; it is not claimed wholly non-root. The
short-lived runner writes rehearsal evidence only.

Fault injection used a separate pinned copy of the 49,981-variant / 508,451-
relationship snapshot. Existing API/frontend images and services were not
replaced or restarted. Rehearsal containers/network were removed; the candidate
image remains local. Default review enablement remains off.

## Findings addressed

| Finding | Resolution |
|---|---|
| Concurrent cold cache misses duplicated Parquet decoding; 2 GiB baseline recorded an OOM kill and worker churn | Serialize snapshot loads per worker; compact nullable Arrow storage and cached row-position indexes; final 3 GiB profile has no OOM or limit hits |
| pandas 3 nullable identity values became NaN, causing conflict-record 6978 to return 503 | Normalize optional identity fields to JSON null without resolving identities/effects; all seven prior fixtures match exactly |
| Invalid-host 400 responses bypassed security headers | Security middleware now wraps host rejection; CSP, nosniff, frame denial and no-store retained |
| Proxy responses duplicated security/cache policies | Hide upstream duplicates and retain one nginx-owned policy; correct location-level inheritance found in the first fix |
| Missing assets lacked explicit negative-cache policy | 404/no-store; successful fingerprinted assets remain one-year immutable |
| Hidden-file paths fell through to SPA 200 | Explicit 404/no-store; no actual secret disclosure observed in baseline |
| `/version` fell through to SPA | Exact API proxy route returns JSON/no-store |
| Fresh audit found 38 advisories in certifi and Pillow | Pin certifi 2026.10.19 and Pillow 13.0.0, build offline candidate from downloaded wheels, rerun pip check and audit |

The candidate records certifi 2026.10.19, Pillow 13.0.0, pandas 3.0.6 and FastAPI
0.143.2. PNG encoding and `pip check` pass. Wheel/build hashes are pinned.
The active deployment still uses its previous image/dependencies; prepared fixes
have not been rolled out.

## Security and HTTP cache checks

Twenty-four response probes pass explicit assertions, covering review success,
404/422, invalid-host and rejected-preflight 400, allowed/untrusted origins,
disabled docs/OpenAPI, hidden files, unknown routes, gzip, ETags, health and
version. Non-numeric IDs, limit 201 and negative offsets fail validation.
CORS is an origin policy, not authentication; this rehearsal is internal.

| Resource | Verified policy |
|---|---|
| Review success/errors | Exactly one no-store header; conditional requests return current data rather than 304 |
| Upstream outage | Proxy 502, no-store/security headers, no substitute relationships |
| SPA/index | no-cache; matching ETag returns 304 for revalidation |
| Fingerprinted assets | public, max-age=31536000, immutable; ETag 304, gzip and Vary retained |
| Missing assets/hidden files | 404/no-store |

Eight candidate cache lifecycle scenarios each pass twelve real HTTP requests:

1. Warm verified snapshot returns 200 with blocked/unapproved flags.
2. Disk-copy mutation under the same pin retains the already verified in-memory
   snapshot and original response bytes.
3. Restart against corrupted artifact returns 503 without relationships.
4. Wrong manifest pin returns 503.
5. Removing explicit review configuration returns default-disabled 503.
6. Restoring correct configuration/artifacts returns 200.
7. Stopping the isolated API returns proxy 502 without substitution.
8. Restarting restores the correct pinned responses.

Cache entries are process-local immutable snapshots, not freshness monitors or
live-disk integrity checks. Rotation/revocation requires explicit pinned config
and worker restart/recreation. Stage complete artifacts before changing pins;
restart the proxy if the upstream container address changes. Do not hot-replace
files and expect workers to discover them. HTTP no-store and verified in-memory
caching serve different purposes. The copied artifact and config were restored.

## Performance and remaining technical finding

These are observations on a shared Docker Desktop host, not an SLA or independent
capacity certification. Provisional guardrails were cold max below five seconds,
warm p95 below one second at concurrency eight, no failed/cross-ID responses and
no OOM. The one-second target is an engineering proposal without owner approval.

| Final candidate workload | Requests/concurrency | p50 | p95 | Max | Errors |
|---|---:|---:|---:|---:|---:|
| Concurrent cold start | 8/8 | 2,619 ms | 2,888 ms | 2,894 ms | 0 |
| Repeated cases/pages | 96/8 | 217 ms | 1,459 ms | 2,186 ms | 0 |
| Distinct population quantiles | 96/8 | 178 ms | 1,375 ms | 1,517 ms | 0 |

The distinct sample spans relationship-count quantiles, source-empty records and
the maximum 3,803-relationship record; responses return at most 200 relationships.
It is a 96-record performance sample, not a new full scientific validation.
Responses preserve requested IDs/pages and blocked/unapproved states.

Final memory peak: 2,318,733,312 bytes (about 2.16 GiB), explaining 2 GiB pressure.
At 3 GiB, counters record zero OOM kills and zero memory-limit hits. Failed and
intermediate runs remain in evidence. Four CPUs improve throughput relative to
two, but tail latency still misses the proposed target.

**PERF-01 remains open:** the deployment owner must define supported concurrency,
latency objective and resource budget, then independent QA must repeat on the
intended host. If one-second p95 at concurrency eight is required, profile the
remaining request/host scheduling cost and qualify the remedy there. The measured
3 GiB/four-CPU profile is a review candidate, not an approved minimum for arbitrary
traffic/populations. Performance is not marked passed or waived.

## Verification and approvals

- 43 API/context/analytics tests pass, including concurrent-load, nullable-identity
  and host-rejection regressions; one existing Starlette/httpx deprecation warning.
- All seven prior fixtures match the built candidate exactly. Frontend code/build
  did not change; prior real-browser and 46-test frontend evidence is retained.
- Bandit API scan: no medium/high results. Patched pinned API audit: zero known
  advisories versus 38 before remediation. Runtime npm audit: zero known findings.
  No full base-OS image scan or independent penetration test is claimed. API
  dependencies have exact version pins, not a fully hash-locked requirements file.
- nginx syntax, pip check, image smoke, HTTP assertions and lifecycle checks pass.
- All 100 pinned live data/gate-control files are unchanged. Fresh v1–v9 schedules
  are verified paused. Rehearsal resources are removed.

SCI-01–SCI-06 still require named independent reviewer/date/decision/rationale for
completeness/identity/effect separation; relationship vocabulary and IncludedRecord/
haplotype semantics; eligible entities/unresolved IDs; chronology/bounds/multiple
loci; consumer denominators/missingness; and explicit successor-gate activation.
All decisions remain null. Legacy failure remains 2,895/49,981 (5.79%) against 5%.

Release additionally requires PERF-01 adjudication and independent security/release
QA. TLS/HSTS, identity-aware access, edge rate limiting, secrets, OS-image scanning
and external exposure were not exercised in this internal HTTP rehearsal. No
public-deployment, clinical-use or model-promotion approval is granted.

The [scientific packet](evidence/context_deployment_20261024/scientific_evidence_packet.json)
chains the browser packet by SHA-256. The execution receipt pins source, candidate
image/wheels, config, audits, tests, load and lifecycle evidence. Working artifacts
remain in `.tools/context-deployment-20261024/`; prior evidence was not overwritten.
