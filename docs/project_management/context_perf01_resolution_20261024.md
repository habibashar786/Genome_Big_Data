# PERF-01 profiling and resolution — 2026-10-24

**PERF-01 is resolved for the isolated engineering qualification.** The final
candidate passes the unchanged cold-max <5 seconds and warm-p95 <1 second
criteria at concurrency eight. The production entrypoint records approximately
50 ms repeated-case p95, 34 ms population-sample p95 and 80 ms p95 for a
960-request burst, with no errors. Independent intended-host release/SLA
acceptance remains pending. **The existing scientific gene-link gate stays
blocked**, and SCI-01–SCI-06 remain unsigned.

## Profile findings and changes

Two separate causes contributed to the prior result:

1. **Reader work:** integer-array `.iloc` gathers on the large Arrow-backed
   frames copied data unnecessarily. Most reader profile time was in
   pandas/Arrow `take`. The cached row index now uses zero-copy slices for
   contiguous source groups, including empty selections. Scattered groups retain
   their exact integer-position fallback. Counts, source ordinals, contexts,
   identity/effect states and response validation still run; no response cache,
   relationship approval or gene-quality credit was introduced.
2. **Benchmark setup:** the first eight urllib threads raced to construct eight
   default HTTPS contexts, even for an HTTP-only workload. Instrumented context
   construction took 540–963 ms per concurrent call in the reproduction, outside
   the API handler. The default opener now initializes once before request
   threads. The one-time setup cost is recorded separately; API cold snapshot
   loading, connections, response reads and serialization remain timed.

Default certificate/hostname verification remains enabled. No TLS validation was
disabled. The workload itself is internal HTTP; this is not a TLS deployment
test. Client instrumentation version 2 counts the actual http.client context
factory; earlier zero counts from the wrong alias are retained as diagnostic
attempts, not proof of no context creation.

The measurement correction is explicit: the former ~1.4-second figure combined
server work with redundant load-generator setup. It is not a pure server baseline
and must not be presented as a code-only speedup. On the old candidate, corrected
client initialization alone changed measured p95 from 1,321 ms to 220 ms.
The independent reader CPU comparison still demonstrates a real service change:
120 identical responses took 3.910 seconds of cumulative profile time before,
versus 0.852 seconds after (4.59×). Median profiled reader build time fell from
31.45 ms to 4.22 ms. All 120 serialized response hashes match exactly.

## Candidate and qualification boundary

The final built image is `genomeflow-context-api:perf01-final-20261024`, identity
`sha256:01250f3bfaf08e5ee3dfaea4131820676d2b531711afccd96cb3a1ede024008a`.
It derives from the previously patched candidate, with unchanged dependencies and
the current API source baked in. Source hashes extracted from the candidate
match the workspace. The nginx runtime and opt-in static frontend are unchanged.

Resources and thresholds were not relaxed: two Uvicorn workers, four API CPUs /
3 GiB, one proxy CPU / 256 MiB and one runner CPU / 256 MiB, concurrency eight.
The Docker network is internal with no host-published ports. The API remains
non-root with capabilities dropped, read-only root/data mounts and no-new-privileges.
The final qualification uses `api.main:app`; diagnostic middleware, Server-Timing
headers and the profiling output mount were removed before those runs.

| Production-entrypoint workload | Requests/concurrency | p50 | p95 | Max | Errors |
|---|---:|---:|---:|---:|---:|
| Cold API snapshot | 8/8 | 1,708 ms | 1,713 ms | 1,714 ms | 0 |
| Repeated cases/pages | 96/8 | 29 ms | 50 ms | 117 ms | 0 |
| Distinct population quantiles | 96/8 | 23 ms | 34 ms | 129 ms | 0 |
| Quantile sample repeated ten times | 960/8 | 23 ms | 80 ms | 253 ms | 0 |

The 960 requests completed in 3.74 seconds, about 257 requests/second for this
closed-loop workload. This is a short burst, not a soak test or maximum-capacity
claim. Two additional diagnostic repeats each of the 96-request case and
population workloads also pass (warm p95 44–65 ms). No threshold or percentile
calculation was changed. Raw earlier and corrected results remain available.

The distinct sample contains 96 source records across relationship-count
quantiles, including source-empty and the 3,803-relationship maximum; responses
remain bounded to 200 relationships. Every successful request retains its correct
ID/page, gate-blocked and scientific-unapproved flags. Measured memory peak is
1,737,568,256 bytes (about 1.62 GiB) under the same 3 GiB budget; kernel counters
show zero memory-limit hits and OOM kills. No 2 GiB requalification is claimed.

## Compatibility and QA

- All **44 API/context/analytics tests** pass, including a regression for both
  contiguous slices and scattered-row fallback. Existing fail-closed tests remain
  passing; one existing Starlette/httpx deprecation warning remains.
- Independent deployed-runtime row enumeration confirms identical positions for
  all **49,981 annotation rows and 508,451 relationship rows** across 49,870
  relationship groups. This checks selection equivalence, not scientific effects.
- All seven prior API fixtures match exactly: haplotype, IncludedRecord, empty,
  conflicting identity, multi-locus and two pagination responses.
- Read-only consumer comparisons on isolated Gold reproduce the prior receipt
  exactly: eight analytics views, legacy variant API, literal filter behavior,
  1,742 × 24 ML features, labels and input contract. No training, analytics
  materialization or MLflow execution occurred.
- The regenerated UI fixture has its prior hash and was written to separate
  evidence, leaving the frontend fixture unchanged. All **46 frontend tests**
  pass; the existing optional jsdom canvas warning remains. UI source/static
  build did not change, so prior browser evidence is retained, not rerun.
- All 24 HTTP security/cache assertions and eight cache lifecycle scenarios
  (12 requests each) pass again, including corrupt cold data, wrong pin,
  default-disabled review, outage and recovery. Warm in-memory snapshots remain
  immutable; their pre/post-disk-mutation response hashes match. Copied data and
  configuration were restored. No-store and security policies remain intact.
- Fresh Bandit API scan has no medium/high findings or scan errors. Dependencies
  did not change; the preceding pinned-package audit is retained with its prior
  date/hash. No new base-OS image scan or penetration test is claimed.
- All 100 live data/gate-control file pins remain unchanged; all nine fresh
  schedules are verified paused. Existing API/frontend images and start times
  match the prior record. Isolated rehearsal containers/network were removed;
  candidate images and evidence remain local.

## Remaining independent decisions

PERF-01's local engineering criterion is closed, without granting production
release approval. The deployment owner and independent release QA still need to
confirm the SLA, supported workload and resource budget on the intended host,
including sustained/soak capacity and external/TLS/authentication topology.
The result is not a universal service guarantee.

The six independent scientific decisions remain unchanged: source completeness
versus identity/applicability/effects; relationship vocabulary and IncludedRecord/
haplotype semantics; entity eligibility/unresolved IDs; reference chronology and
coordinate/multi-locus treatment; consumer populations/denominators/missingness;
and explicit successor-gate activation. Reviewer, date, decision and rationale
remain null for SCI-01–SCI-06. Legacy failure remains 2,895/49,981 (5.79%) against
the unchanged 5% threshold. No fresh pipeline, model promotion or active rollout
is authorized by this technical result.

## Evidence and reproduction

The [current scientific packet](evidence/context_perf01_20261024/scientific_evidence_packet.json)
chains the previous deployment packet by SHA-256 and records the local closure
separately from scientific/release approval. Its execution receipt pins source,
images, profiles, test reports, data-selection proof and HTTP/load receipts.
Working artifacts are in `.tools/context-perf01-20261024/`.

The saved compose manifest uses the production entrypoint. Start it with project
`genomeflow-context-perf01-20261024`, then run the runner's `cold`, `performance`
and `population --count 960` commands after health checks. The runner uses
`scripts.validate_context_perf01` with an initialized urllib client by default;
`--client cold-urllib` explicitly reproduces the old initialization race and
`--client phases` records connection/header/body timing. The existing generic
deployment harness now also initializes its client before timed worker creation.
Diagnostic CPU/ASGI tools are separate scripts and are not production entrypoints.
