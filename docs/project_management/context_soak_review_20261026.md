# Browser-independent performance qualification — 2026-10-26

**The existing gate remains blocked: 2,895/49,981 (5.79%) versus 5%. SCI-01–SCI-06 remain unsigned; nine schedules remain paused.** No browser interaction, active rollout, contract activation, fresh analytics/training or MLflow promotion occurred.

The [new packet](evidence/context_soak_20261026/scientific_evidence_packet.json) chains the preserved interrupted-review packet. [Summary](evidence/context_soak_20261026/review_summary.json), raw per-request evidence, command receipts, runtime configuration and resource samples are sealed together. All 42 prior source hashes and 100 live pins match; existing service identities and start times are unchanged.

## Candidate results

Three process-cold concurrency-eight maxima were 4.548s, 1.130s, 2.138s; all passed the unchanged five-second local guardrail with zero errors. Readiness probes touched only health. Restarts retain the host file cache; these are cold snapshot loads, not machine/host-cache cold tests. The 4.548s first run is retained and is materially slower than the prior October 25 final runs. No single cause is established, and its limited margin supports keeping independent cold acceptance open.

A 302.2-second candidate soak completed 47 sequential batches of 960 requests (45,120 requests total), concurrency eight. Aggregate p95 was 52.7ms; worst batch p95 71.8ms; maximum 237.1ms. All batches passed the unchanged one-second warm p95 guardrail with zero errors/cross-ID responses and blocked/unapproved state retained. Measured batch request windows total 177.3s. Runner startup and resource sampling gaps are included in elapsed duration; this is a bounded repeated-batch soak, not uninterrupted saturation or an approved production SLA. The 96-case population sample p95 was 53.4ms. Seven exact API fixtures and 24 HTTP/security/cache responses passed.

Peak cgroup memory was 1,338,171,392 bytes under the 3GiB API limit. Sampled current memory changed from 1,324,253,184 to 1,119,043,584 bytes; no OOM or memory-limit events occurred. CPU throttling before soak was 514,616 microseconds; during soak 0 microseconds across 0 periods. Quota effects are retained rather than suppressed. Five minutes does not establish long-term leak freedom or capacity. Two production workers, four CPU quota, bounded Arrow/BLAS pools, read-only inputs/root and no published ports were retained. No automatic container restart or OOM was observed.

## Findings and disposition

No application performance guardrail failed, so application code and quotas were not changed. QA found that the generic `http` probe label records responses without enabling the harness's conditional acceptance assertions. The sealing verifier now independently applies every existing acceptance assertion to all 24 captured responses; all passed without injecting extra traffic into the soak. Historical cold misses and OS advisories remain in the evidence chain. No security waiver, native accessibility pass or scientific approval is inferred.

The isolated stack and network were removed. Independent PERF-COLD-01 acceptance still must approve the intended workload/SLA, cold margin, resource configuration and required longer soak. Native Edge/Narrator retest, OS/security dispositions and deployment TLS/auth/rate-limit/secrets review remain open. Scientific decisions and approved-rule population QA, authorized migration/publication/rollback, explicit activation and separate scheduling/promotion authorization remain required before fresh quality → analytics → training → MLflow → final verification.
