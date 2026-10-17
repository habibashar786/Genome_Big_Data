# GenomeFlow Version 2 — Controlled delivery action plan

Status: V2.0 approved; V2.1 evidence-safe UX foundation active  
Plan date: 2026-10-17  
Product intent: evolve GenomeFlow from a genomic analytics dashboard into a
governed evidence cockpit for AI-assisted drug-target research.

## 1. Outcome and boundary

Version 2 will let a user move through a traceable scientific journey:

`Question → Dataset → Processing → Finding → Evidence synthesis → Hypothesis → Review decision`

It will not claim clinical validity, causal proof, target validation, drug
efficacy, safety, synthesizability, or autonomous scientific decision-making.
The original 24-phase platform remains intact. Version 2 is an additive product
release built on its APIs, artifacts, tests and operational services.

## 2. Cause-and-effect delivery map

| Current cause or gap | Action | Direct product effect | Measurable outcome | Failure signal |
|---|---|---|---|---|
| Mock values can look like live evidence | Replace or visibly label every mock metric; create typed live summary APIs | Users can distinguish platform evidence from demonstration content | 100% of headline metrics have source/run metadata or a fixture label | Any unlabeled fixed value remains |
| Users enter through infrastructure rather than a scientific question | Create Discover home and universal entity search | Faster transition from question to relevant evidence | A user reaches a target/data result in ≤3 interactions | Users must know a page or service name first |
| Dataset identity, release and lineage are fragmented | Add Data Atlas and dataset contracts | Trustworthy dataset selection and reproducible filtering | Every dataset card shows owner, release, build, grain, license, freshness and lineage | A result cannot identify its input release |
| Gene evidence is split across pages | Build a Target Workspace with source-specific evidence tabs | One coherent target investigation without hiding conflicts | TP53, BRCA1, EGFR and KRAS load variants, expression, analytics, publications and provenance | A tab shows a synthetic score without evidence rows |
| Findings cannot be reproduced or reviewed as a unit | Add saved Investigations and immutable finding manifests | A finding can be reopened, compared and audited | Saved item includes query, filters, dataset/run/model IDs and artifact hashes | Reopening changes the result without a new version |
| Literature is disconnected from data findings | Add governed PubMed/Europe PMC, arXiv and Semantic Scholar ingestion | Current publications become contextual evidence | Deduplicated cards show IDs, peer-review state, retrieval date and match reason | Preprint appears as peer-reviewed or citation is unresolved |
| AI synthesis can overstate evidence | Add claim-level citations, evidence-state labels, conflicts and limitations | Synthesis becomes inspectable and safer | Every generated claim resolves to data/model/publication evidence | Unsupported sentence appears in a synthesis |
| Current model is visible despite modest validation | Make promotion gates and external-validation blockers prominent | Users interpret the model as exploratory, not deployable | Model panel always shows OOF metrics, limitations and blocked status | Prediction appears without validation context |
| Genomics evidence does not yet establish target tractability | Add Open Targets, GWAS and DepMap only after contracts pass | Target prioritization gains genetics, dependency and tractability context | Source-specific evidence can be compared without one opaque score | External evidence lacks release/license/provenance |
| UI quality is assumed rather than measured | Run persona-based usability and comprehension tests | Design decisions become evidence-driven | Target success, time-to-evidence and uncertainty comprehension meet thresholds | Users confuse observed, predicted and hypothesis states |

## 3. Release structure and stage gates

### Gate V2.0 — Baseline lock

Purpose: create a reproducible starting point before product changes.

Actions:

- Inventory every frontend metric and classify it as live, fixture, stale or
  unavailable.
- Capture current API contracts, screenshots, bundle size, accessibility scan,
  test results and service-health evidence.
- Freeze the Version 1 demonstration story and tag its evidence manifest.
- Create Architecture Decision Records for the V2 information architecture,
  evidence-state vocabulary and publication-source policy.

Exit criteria:

- Baseline report exists and names all known mock values.
- Existing API, security, platform-health and UI smoke tests pass.
- Rollback point is identified before any V2 migration.

Expected effect: future improvements and regressions can be measured against a
known state rather than memory or screenshots alone.

### Gate V2.1 — Evidence-safe UX foundation

Purpose: make the current product honest, searchable and structurally ready.

Actions:

- Replace navigation with Discover, Data Atlas, Targets, Findings, Literature,
  Models and Operations.
- Introduce reusable `EvidenceBadge`, `ProvenanceDrawer`, `FreshnessBadge`,
  `LimitationPanel`, `EmptyEvidenceState` and `ReviewStatus` components.
- Implement semantic colors and non-color icons for `Observed`,
  `Literature-supported`, `Model-predicted` and `Hypothesis`.
- Replace or label remaining mock Overview/Pipeline content.
- Add responsive layouts, keyboard traversal and accessible chart summaries.

Exit criteria:

- No unlabeled fixed value is presented as live.
- WCAG AA automated checks pass for primary flows.
- All evidence components have unit/component tests.
- Existing portal routes remain available or redirect intentionally.

Expected effect: users understand what is known, predicted, missing or blocked
before more data sources increase complexity.

### Gate V2.2 — Data Atlas and Target Workspace

Purpose: connect datasets and findings around a research target.

Actions:

- Add dataset-summary, lineage and freshness API contracts.
- Build Data Atlas cards for ClinVar, GTEx, Ensembl and cBioPortal/TCGA.
- Add Bronze → Silver → Gold row-flow and unresolved/rejected-record views.
- Build Target Workspace routes for TP53, BRCA1, EGFR and KRAS.
- Join target identity, aliases, variants, expression, analytics, XAI and
  evidence-manifest information without manufacturing a composite score.
- Add filtered CSV/JSON export with embedded provenance metadata.

Exit criteria:

- Each target page loads only live API/artifact data.
- Each displayed finding exposes dataset release/build and pipeline run.
- Conflicting and empty results are visible.
- API/UI values agree in automated contract tests.

Expected effect: a scientist can answer “what evidence do we have for this
target?” in one workspace while retaining source-level detail.

### Gate V2.3 — Saved findings and reproducible investigations

Purpose: turn temporary exploration into a reviewable research object.

Actions:

- Define versioned `Investigation`, `Finding`, `EvidenceReference` and
  `ReviewDecision` schemas.
- Save question, entities, filters, result snapshot, input releases, run IDs,
  model IDs, publication-search time and artifact hashes.
- Add compare, annotation, export and supersede workflows.
- Make snapshots immutable; changed inputs create a new version.

Exit criteria:

- A saved investigation can be reopened with identical evidence.
- Changes create a new version and retain the prior version.
- Deletion/retention behavior is documented and tested.

Expected effect: findings become auditable assets instead of screenshots or
untraceable dashboard states.

### Gate V2.4 — Literature intelligence

Purpose: connect recent scholarship to genomic evidence safely.

Actions:

- Implement cached connectors for PubMed/Europe PMC, arXiv and Semantic Scholar.
- Store raw source responses, query, API version and retrieval timestamp.
- Normalize DOI, PMID, PMCID, arXiv and Semantic Scholar identifiers.
- Deduplicate conservatively and record merge decisions.
- Classify preprint, peer-reviewed article, review, method and dataset paper.
- Entity-link genes, variants, diseases, pathways, drugs and datasets.
- Add transparent relevance factors, retraction/correction state, “why matched,”
  evidence excerpts and direct source links.
- Add rate limits, retries, cache TTLs and source-specific failure states.

Exit criteria:

- Duplicate rate in the curated acceptance set is <2%.
- 100% of cards show publication state and a stable external identifier.
- No preprint is styled as peer-reviewed.
- Connector outages degrade independently without breaking target pages.
- Terms, attribution and API usage requirements are documented per source.

Expected effect: users see current research in context without confusing search
rank, citation count or AI summaries with scientific validation.

### Gate V2.5 — Evidence synthesis and target prioritization

Purpose: produce reviewable synthesis rather than unsupported summaries.

Actions:

- Build the three-column synthesis workspace: filters, evidence/claim graph,
  and publications/conflicts/review history.
- Require each generated claim to reference evidence IDs.
- Show supporting, contradictory and unavailable evidence together.
- Present source-specific evidence factors; do not create an unexplained global
  “target score.”
- Add Open Targets, GWAS Catalog and DepMap through approved source contracts.
- Add tractability, clinical precedence, dependency and safety panels only when
  their provenance gates pass.

Exit criteria:

- 100% claim-to-evidence resolution on the acceptance corpus.
- Unsupported-claim red-team tests return zero unflagged claims.
- External evidence exposes source release, license/terms and retrieval time.
- Independent scientific reviewer can approve, reject or request changes.

Expected effect: GenomeFlow can help prioritize research questions while making
uncertainty, conflict and human accountability first-class.

### Gate V2.6 — Usability, audit and controlled release

Purpose: prove that Version 2 improves decisions without weakening governance.

Actions:

- Test scientist, data-engineer and executive/reviewer personas.
- Run accessibility, performance, security, provenance, failure-mode and
  rollback exercises.
- Compare results with the V2.0 baseline.
- Produce a release evidence packet and updated video/story script.

Exit criteria:

- ≥90% successful completion for the target-evidence and provenance tasks.
- Median time to locate supporting evidence is ≤3 minutes.
- ≥90% correctly distinguish observed, literature-supported, predicted and
  hypothesis states.
- Primary route LCP target ≤2.5 seconds on the agreed reference machine.
- Zero critical/high security findings and zero unresolved provenance blockers.
- Named product, scientific and independent QA approvals are recorded.

Expected effect: Version 2 ships because it demonstrated usability, integrity
and safety—not merely because its feature list is complete.

## 4. Dependency chain

```mermaid
flowchart LR
    B["V2.0 Baseline lock"] --> U["V2.1 Evidence-safe UX"]
    U --> D["V2.2 Data Atlas + Targets"]
    D --> I["V2.3 Investigations"]
    I --> L["V2.4 Literature intelligence"]
    L --> S["V2.5 Evidence synthesis"]
    S --> R["V2.6 Audit + release"]
```

No downstream gate may be presented as complete while an upstream evidence
packet is failed or incomplete.

## 5. Workstreams and accountability

| Workstream | Accountable role | Required evidence |
|---|---|---|
| Product/UX | Product owner | Task flows, prototypes, usability results, accessibility report |
| Data contracts | Data/provenance steward | Schemas, releases, licenses, lineage, DQ results |
| Literature | Evidence curator | Query policy, normalized IDs, dedupe audit, source terms |
| API/backend | Platform engineer | Versioned OpenAPI contract, tests, performance and failure behavior |
| Frontend | UI evidence presenter | Component tests, screenshots, API/UI agreement |
| Models/XAI | Modeling and XAI reviewers | Run IDs, evaluation, stability, limitations, promotion state |
| Security/operations | Platform/security owner | Scans, access boundaries, alerts, rollback evidence |
| Independent approval | QA/scientific reviewer | Signed decision, blockers, date and reviewed artifact IDs |

One person may perform several roles locally, but the evidence packets and
approval responsibilities must remain logically separate.

## 6. Development-control rules

1. Use a `codex/v2-*` feature branch per gate or bounded vertical slice.
2. Every change starts with a small change record: objective, affected contracts,
   cause/effect hypothesis, risks, tests and rollback.
3. API contracts are additive within V2 unless a documented migration exists.
4. Frontend work may not invent substitute scientific values when an API fails.
5. Feature flags protect incomplete navigation, literature and synthesis work.
6. Each pull request links requirements to tests and generated evidence.
7. A gate closes only after automated validation, independent review and an
   updated decision log.
8. Failed experiments remain recorded; they are not rewritten as successes.

## 7. Version strategy

| Version | Meaning |
|---|---|
| `1.x` | Current genomics platform and operational hardening |
| `2.0.0-alpha` | Evidence-safe navigation/components behind flags |
| `2.0.0-beta` | Data Atlas, targets, investigations and literature available for review |
| `2.0.0-rc.1` | Synthesis complete; audit and usability acceptance in progress |
| `2.0.0` | All V2.0–V2.6 gates approved |

Dataset releases, pipeline runs, model versions and UI versions remain separate
identifiers. A UI release must never imply that data or a model was refreshed.

## 8. Metrics dashboard

### Scientific integrity

- Claim-to-evidence resolution rate: target 100%.
- Findings with full dataset/run provenance: target 100%.
- Preprint classification accuracy on acceptance corpus: target 100%.
- Unresolved conflicting evidence hidden by default: target 0.

### User outcome

- Successful target-evidence task completion: target ≥90%.
- Median time to supporting evidence: target ≤3 minutes.
- Evidence-state comprehension: target ≥90%.
- Successful filtered export with provenance: target ≥95%.

### Engineering

- API contract tests: 100% passing.
- Critical/high vulnerabilities: 0.
- Primary-page error-free sessions in test: ≥99%.
- Literature connector failure isolation: 100% of tested source outages.

## 9. Top risks and controls

| Risk | Control | Release impact |
|---|---|---|
| Scope expands into a full ELN/LIMS | Keep Benchling-like lineage patterns, exclude lab inventory/operations | Defer rather than dilute V2 |
| Literature terms or rate limits are violated | Source register, cached connectors, rate limiting and attribution review | Block V2.4 |
| AI synthesis hallucinates or overstates | Extractive evidence first, claim IDs, unsupported-claim validator and human review | Block V2.5 |
| External datasets use incompatible builds/entities | Versioned crosswalks and explicit unresolved state | Block affected source, not whole portal |
| UI becomes too dense | Progressive disclosure and persona usability tests | Redesign before V2.6 |
| Current model appears clinically useful | Persistent research-only banner and promotion blockers | Block release if absent |
| New UI breaks current demo | Feature flags, route compatibility and baseline screenshots | Roll back affected slice |

## 10. Immediate execution backlog

The first implementation slice is **V2.0 Baseline lock**, in this order:

1. Create the frontend metric inventory.
2. Mark each metric live, fixture, stale or unavailable.
3. Capture the existing route/API matrix and screenshots.
4. Add V2 ADRs for navigation, evidence states and literature policy.
5. Define feature flags and rollback behavior.
6. Run the baseline test, accessibility, performance and security evidence set.
7. Review and approve the V2.0 evidence packet before starting V2.1.

Progress: items 1-6 are captured in `v2_baseline_inventory.md`,
`v2_ui_001_implementation_evidence.md` and evidence packet
`v2_0_gate_evidence.md`. Airflow DAG integrity passed in its Linux container.
The five Java-dependent Spark tests and the evidence-only review passed. V2.0
closed on 2026-10-18 and V2.1 may proceed behind feature flags. External
release approval remains a V2.6 requirement.

The UI/UX implementation sequence, scientific-motion policy, technology
decisions and first controlled development ticket are defined in
`v2_ui_ux_implementation_plan.md`.

V2.1 slice 1 is complete: shared provenance, freshness, limitation and conflict
components are implemented and verified. Evidence is recorded in
`v2_1_foundation_evidence.md`. Navigation and route architecture remain the
next bounded slice.

## 11. Decision record

The plan is ready for implementation when the user approves:

- Version 2 scope and exclusions;
- the sequential gate model;
- V2.0 Baseline lock as the first slice;
- the rule that no synthesis or external-source panel ships without provenance
  and independent-review evidence.
