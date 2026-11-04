# Independent scientific review handoff — 2026-10-24

**Decision requested:** approve, reject or request revision for SCI-01–SCI-06
against the pinned review bundle. All six are unsigned. **The existing gate
remains blocked:** 2,895/49,981 (5.79%) versus the unchanged 5% threshold. Fresh
schedules v1–v9 remain paused; no rollout, fresh training or model promotion.

Start with the [current scientific packet](evidence/context_perf01_20261024/scientific_evidence_packet.json)
and [review artifact hashes](evidence/scientific_handoff_20261024/review_bundle.json).
The approval target is the inactive [shape-extended v2 contract](../../contracts/source_annotation_shapes_policy.draft.json)
and [relationship-context migration](../../data_modeling/source_annotation_context_review.sql).
The active policy hash and proposed contract hashes are distinct in the bundle.
Earlier reports/draft milestone labels are historical; the current packet and
PERF-01 report supply the latest technical status.

| ID | Required independent decision | Evidence to examine |
|---|---|---|
| **SCI-01** | Accept separation of source completeness, entity identity, consumer applicability and biological effect. Specify treatment of source-empty records without equating them to no biology or successful gene resolution. | [Population/shape findings](included_haplotype_gap_review_20261024.md), [variant review queue](../../.tools/population-shapes-20261024/variant_scientific_queue.csv) |
| **SCI-02** | Approve permitted submitted/calculated Source–RelationshipType combinations, labels and restrictions. Decide IncludedRecord classification-link and haplotype component/parent semantics; no inherited classification or parent effect by default. | [Draft vocabulary/semantics](../../contracts/source_annotation_shapes_policy.draft.json), [representative API evidence](evidence/context_perf01_20261024/reference-fixture.json) |
| **SCI-03** | Define eligible entities for each gene consumer. Adjudicate conflicts, missing/retired IDs, replacement candidates and non-gene records. Specify allowed corrections/exclusions and their evidence; no automatic replacements or projection. | [Identity investigation](../../.tools/population-shapes-20261024/identity_investigation.csv), [pinned identity/history evidence](evidence/context_perf01_20261024/scientific_evidence_packet.json) |
| **SCI-04** | Approve source/reference chronology and coordinate reconciliation, inner/outer/display bounds, multiple loci and haplotype locations for each consumer. Decide whether any preferred locus is justified. | [Coordinate queue](../../.tools/population-shapes-20261024/coordinate_investigation.csv), [all multi-locus evidence](../../.tools/population-shapes-20261024/multi_locus_investigation.json) |
| **SCI-05** | Approve consumer populations, denominators, missingness/callability and subject-level ML use. Specify whether reviewed annotations may enter each consumer; missing annotation cannot become zero biology. | [Consumer review](context_consumer_compatibility_20261024.md), [revalidated consumer/feature hashes](evidence/context_perf01_20261024/consumer_compatibility.json) |
| **SCI-06** | Explicitly approve or reject successor-gate activation for a defined research scope, restrictions and transition criteria, conditional on SCI-01–05 and release QA. Retain the legacy metric; no automatic waiver, denominator exemption or schedule activation. | [Draft gate/activation rules](../../contracts/source_annotation_shapes_policy.draft.json), [migration rehearsal](context_migration_review_20261024.md), [current technical qualification](context_perf01_resolution_20261024.md) |

**Evidence snapshot:** 49,981 variants / 508,451 relationship entries; 111
source-empty variants; 1,267 conflict and 247 missing-identity relationship entries
remain for adjudication. Isolated migration/backfill/rollback, API/UI compatibility
and local performance qualification passed. PERF-01 is locally resolved: warm
p95 34–50 ms; 960-request burst p95 80 ms, zero errors. Latest regressions: 44
backend and 46 frontend tests. Technical passes do not supply scientific approval.

**Reviewer return:** use the [unsigned decision record](evidence/scientific_handoff_20261024/decision_record.template.json).
For each ID, record a named independent reviewer, approve/reject/revise, date,
rationale, approved scope/restrictions, evidence IDs and exact artifact binding.
Identify required revisions explicitly. Return a new record; retain the sealed
packet and its history. Biological-effect claims, clinical use and model promotion
require their own evidence/authorization beyond these six decisions.

**Remaining release gates, in order:**

1. Obtain independent SCI-01–SCI-06 decisions and resolve revisions against exact
   contract/population hashes; implement approved rules and validate their
   full-population results alongside the retained legacy metric.
2. Obtain release authorization for intended-environment migration/backfill,
   atomic publication and rollback. The completed migration drill was isolated.
3. Complete independent intended-host QA: approved SLA/resource/workload and soak
   qualification; native screen-reader/second-browser and remaining mobile
   contrast acceptance; external TLS/authentication/rate limits/secrets,
   base-OS image scanning and independent security review. Local PERF-01 closure
   and scoped package/static scans do not replace these checks.
4. After explicit activation authorization, run the fresh pipeline through quality,
   analytics, training, MLflow and final verification. Scheduling and model
   promotion require their approved release decisions. Until then, keep the
   existing gate blocked and all fresh schedules paused.

Supporting inputs removed during cleanup have a verified
[preservation map](evidence/context_cleanup_20261024/preservation_manifest.json).
The linked scientific queues/original data remain available locally; archived
build inputs can be restored by their mapped paths and hashes. This handoff
assigns no reviewers and records no approvals.
