# GenomeFlow — local-first completion and public-release plan

Decision date: 2026-10-21\
Direction: complete the agreed scope locally, verify processes and outcomes,
then select the lowest-cost suitable public cloud. No cloud purchase or public
exposure is authorized by this planning document.

## 1. Controlling delivery sequence

`Scope reconciliation → local engineering deployment → V2/research completion → full local acceptance → public-cloud selection → controlled public release`

Local engineering deployment is a test environment used during development.
It is not the final local acceptance milestone. No public cloud deployment
begins until the complete agreed local release passes its acceptance gates.
Existing V2.0–V2.6 gates and E1–E6 remain intact; this plan coordinates them.
The historical AWS architecture is a reference, not a provider commitment.

## 2. Starting position

- Core roadmap delivered through Phase 21; Phases 22–24 remain.
- V2.0 closed. V2.1 implemented with review gaps; V2.2–V2.6 not complete.
- Latest frontend verification: 34 tests, lint and build pass. Last focused
  backend/API verification: 23 tests pass. These are dated subset results,
  not full-system acceptance or current runtime-health claims.
- Local source preview has evolved beyond the Docker release. Source recovery
  was verified for 220 files; runtime/dependency/data restoration is not proven.
- E1/E3/E4 active; chemistry/assay E2 and generative-design E5 planned. E6 audit
  overlaps V2.6 but also covers those research extensions.
- Research model remains unpromoted. A usable research release can truthfully
  display a blocked promotion gate; software acceptance cannot imply model
  scientific/clinical acceptance.

## 3. Bounded release scope

Inventory every requirement from PROJECT_SCOPE.md, the core roadmap, E1–E6,
V2.0–V2.6 and the ML/XAI acceptance standard in one ledger. Each receives a
requirement ID, implementation location, test/evidence ID, dependency and state.
Record overlaps once and map all parent requirements to that work item.

Carry all currently recorded scope into the candidate local release, including
chemistry and constrained generative-design research. Before implementing those
large work packages, record finite acceptance datasets, supported tasks, source
licenses, model choices and acceptance thresholds. Do not silently replace a
planned research capability with a placeholder or call it complete. Any scope
removal requires an explicit user decision and a recorded reason.

Default scale: bounded public/synthetic development data; selected genes TP53,
BRCA1, EGFR and KRAS for target acceptance journeys. Full-data scale claims
require measured runs. No clinical, wet-lab or autonomous research use is added.

## 4. Ordered work packages

| ID | Package / mapped scope | Deliverable and expected outcome | Acceptance evidence | Depends on |
|---|---|---|---|---|
| L01 | Scope and repository consolidation | Requirement ledger, bounded research briefs, reproducible source/dependency baseline and rollback reference | No unmapped requirement; clean release candidate assembled without discarding unrelated work; documented source/runtime exclusions | None |
| L02 | Local engineering deployment | Updated frontend/API in Compose with all platform services, durable mounts and repeatable startup | Compose validation, image IDs, health evidence, fresh-start and restart tests; latest UI/API contract works inside containers | L01 |
| L03 | V2.1 closure | Screen-reader journey, remaining rendered contrast/browser checks, feature-flag and runtime recovery drill | V2.1 matrix resolved; independent findings and decision recorded | L02 |
| L04 | Data contracts / E1 | Dataset releases, terms, build, grain, source identity, cross-reference policy and complete lineage | Source-level validation and contract tests; warnings visible; no redistribution without verified permission | L01, L02 |
| L05 | Data Atlas + targets / V2.2 | Live dataset/row-flow views, four target workspaces, source-specific evidence and provenance export | API/UI equality, failed-source isolation, empty/conflicting states and export round trip | L03, L04 |
| L06 | Findings / V2.3 | Versioned investigations with queries, filters, releases, run/model IDs, hashes and review annotations | Reopen identical snapshot; changed inputs create a new version; retention and recovery tests | L05 |
| L07 | Literature / V2.4 | Bounded publication connectors, caching, normalized IDs, conservative deduplication, preprint/correction states | Source terms/rate-limit checks; acceptance corpus; outage isolation; traceable citations and retrieval dates | L04, L06 |
| L08 | ML/XAI / E3–E4 | Run linkage, reproducible comparison, calibration/OOF evidence, explanation fidelity/stability and explicit promotion decision | Reproduction from recorded inputs/environment; SHAP/LIME linked to same run; leakage and failure tests | L04, L06 |
| L09 | Chemistry / E2 | Bounded compound/assay ingestion, identity/structure/unit normalization and evidence context | Valid/invalid structure and unit cases; source/license/release lineage; no implied binding/efficacy | L04, L07 |
| L10 | Evidence synthesis / V2.5 + E4 | Cited claims, source-specific target context, contradictions and reviewer decisions | Every claim resolves to evidence; unsupported-claim red-team corpus; no opaque invented target score | L05, L06, L07, L08 |
| L11 | Generative research / E5 | Bounded constrained candidate generation, recorded model/seed/constraints and review queue | Validity/constraint/dedup tests; uncertainty and generated-hypothesis labels; reproducible logs; human review | L08, L09, L10 |
| L12 | Integrated cockpit / E6 + V2.6 | Coherent final UI and investigations across genomics, models, literature and chemistry | End-to-end persona journeys, accessibility/performance/security/failure checks; independent scientific and QA decisions | L06–L11 |
| L13 | Full local acceptance | Complete local release, repeatable orchestration, real outcomes and measured resource profile | All release gates below pass; evidence packet and operational recovery drill | L02–L12 |
| L14 | Repository and positioning / Phases 22–24 | Release repository, accurate README/runbooks/demo, evidence-linked portfolio and scorecard | Instructions reproduced; claims match measured results; final local demo accepted | L13 |
| C01 | Cloud cost selection | Current quotes and measured architecture comparison; choose cheapest suitable option | Total-cost worksheet and provider constraints verified at decision time; user approves budget/design | L13, L14 |
| C02 | Public deployment and acceptance | Research-only public portal with controlled exposure, TLS, backups, limits and rollback | Public smoke/security/load tests, billing controls and restore drill; user authorizes publication | C01 |

After L04, L07 and L08 can overlap only where upstream evidence is approved.
Do not let parallel work merge incomplete source contracts into displayed results.
This is dependency scheduling, not permission to bypass sequential V2 gates.

## 5. UI/UX target condition

The final experience follows:

`Discover question → choose dataset → inspect target → compare evidence → save finding → review literature/chemistry → examine model/synthesis → record review → export`

- Discover: clear research boundary and question-led entry.
- Data Atlas: release/build/grain/terms/freshness and Bronze→Silver→Gold lineage.
- Targets: variants, expression, genetics/dependency/tractability evidence only
  when their source contracts pass; missing/conflicting evidence stays visible.
- Findings: immutable investigation snapshots, annotations, comparison and export.
- Literature: identifiers, publication state, why matched, corrections and citations.
- Models: evaluation, run identity, submitted inputs, SHAP/LIME and promotion state.
- Research chemistry/design: integrated source-labelled panels and review queue;
  no fabricated structures, assay values or claims of validated candidates.
- Operations: actual service/run/DQ/model status with dated verification evidence.

Every primary flow must work at desktop, tablet and mobile sizes, by keyboard,
with screen-reader support and reduced motion. Charts have readable text/table
alternatives. Every output exposes provenance; pending/error states never become
zero observations, fake scores or silent fixture substitutions.

## 6. Full local acceptance gates

| Gate | Required proof |
|---|---|
| Scope | All frozen requirements implemented and tested, or explicitly changed by user decision; no required placeholder accepted as complete |
| Data | Source terms/releases captured; schemas/build/units/identity/lineage checked; rejected and unresolved records accounted for |
| Pipeline | Batch source→silver→gold→analytics→ML run and Kafka valid/error/DLQ paths complete in the supported local environment |
| Results | Row counts reconcile, analytical queries reproduce, UI/API/artifacts agree, empty views explained and recorded |
| ML/research | Actual OOF/calibration/error results, run reproducibility, XAI limitations, claim citations and independent research review; no required improvement fabricated |
| Product | Target/evidence/provenance/export journeys meet V2 usability criteria; all evidence-state distinctions remain understandable |
| Engineering | Full applicable Python/Spark/container-DAG/API/frontend/security suite passes on the same release candidate; exclusions justified |
| Accessibility | Primary-flow automated checks, rendered contrast, keyboard and manual screen-reader journeys; result/error/loading states covered |
| Operations | Fresh start, restart, degraded service, backup/restore and release rollback exercised; scheduling, logs, metrics and alerts verified |
| Capacity/cost input | Peak/idle RAM, CPU, disk, artifact/data sizes, startup and query/inference latency, background job duration and egress recorded |
| Release | Named product/scientific/QA decisions and hashes/image IDs; no unresolved release-blocking issues |

Use the original V2.6 usability targets (≥90% task success and evidence-state
comprehension; median evidence discovery ≤3 minutes) and performance reference
profile. Establish load/latency thresholds for every new service before claiming
a pass. A proposed starting soak is 24 hours with scheduled jobs and controlled
faults; this is a plan, not a test already performed.

## 7. Orchestration and control

For each package: define requirement → bounded change record → implement → run
targeted checks → integrate into local Compose → verify scientific and UI
outcome → retain evidence → review → update ledger. Test execution counts alone
do not establish acceptance. Re-run the integrated release suite after the final
merge, not just individual development slices.

Maintain one active integration package and one ordered next queue. Keep research
design decisions separate from implementation claims. Logical owners are product,
platform/data, models/research, UX/accessibility and independent QA; roles may be
shared locally, but independent approval must name an actual reviewer.

Weekly or milestone review: completed requirements, failed/blocked checks,
decisions needed, measured risks and next dependency-ready package. New ideas
enter a later backlog unless explicitly added to the frozen release.

Every evidence packet records code revision/dirty state, source snapshot,
dataset/model/run IDs, environment/image versions, exact commands, timestamps,
results, limitations, approver and rollback reference. Store only safe evidence;
secrets stay outside the repository.

## 8. Cheapest suitable public cloud — decision deferred

Do not select a provider from headline free-tier prices. After L13, compare:

1. Full always-on single-machine container deployment, if measured resources fit.
2. Public serving tier plus scheduled/private batch processing, with the complete
   local system retained for processing. This is a deployment topology change,
   not removal of functionality, and needs an explicit acceptance decision.
3. Split/static frontend and API/artifact services only if the measured total
   cost and operational burden are lower.

At that time obtain current official provider pricing and compare the same
capacity, region, availability and data volume. Include compute, persistent disk,
object storage, database, backup, egress, IP/domain, logs, build minutes and taxes;
separate one-time credits from recurring costs. Check ARM/library compatibility,
memory limits, sleep/cold starts and source redistribution rights. Benchmark the
smallest viable configuration before recommending a budget.

Public portal exposure does not require making Airflow, Kafka, PostgreSQL, MLflow
or operational admin panels public. Define access, abuse/rate limits, allowed
prediction workloads, artifact caching and cost ceilings before deployment.
Reprice before purchase. No provider, price or "free" operation is claimed now.

## 9. Immediate next execution

Start **L01**: reconcile the scope ledger, inventory Git/runtime/dependency assets,
map existing evidence, and define the research briefs. Then **L02**: build and
verify the latest local Compose candidate with persistent data and recovery.
Resolve V2.1 acceptance through that integrated local environment, rather than
continuing isolated UI polishing without release integration.

No completion date is asserted. Estimate each remaining bounded package after
scope reconciliation and resource measurement; update forecasts from actual
delivery evidence. The destination is complete verified local operation first,
then a cost-approved public research release.
