# GenomeFlow V2 UI/UX implementation plan

Status: implementation-ready proposal; V2.0 controls remain active  
Date: 2026-10-17  
Decision: proceed through a gated vertical slice, not a full-site rewrite.

## 1. Readiness opinion

GenomeFlow is ready to begin **design-system and prototype implementation**.
It is not ready for an uncontrolled visual rewrite or for literature/synthesis
features to be presented as production evidence.

The backend, live API surface, React application, observability and security
foundation are sufficient for a V2 shell. The principal readiness gap is the
presentation layer: mixed live/fixture states, page-specific styling, limited
responsive/accessibility evidence, and no shared motion language.

### Version 1 compared with the proposed Version 2

| Dimension | Version 1 | Version 2 target | Readiness |
|---|---|---|---|
| Product model | Analytics dashboard organized by implementation area | Scientific journey organized by question, evidence and decision | Ready to prototype |
| Evidence integrity | Strong on newer live pages; fixed values remain elsewhere | Every value carries evidence state, provenance and freshness | Baseline inventory exists; remediation required |
| Navigation | Page/service oriented | Discover, Data Atlas, Targets, Findings, Literature, Models, Operations | Ready for information-architecture test |
| Visual system | Dark theme with local component styles | Tokenized, responsive, accessible scientific design system | Ready to build |
| Motion | Basic CSS entry/pulse/shimmer | Purposeful micro-motion plus bounded scientific scenes | Ready for a performance spike |
| 3D biology | None | Optional real molecular structure views; decorative hero scenes clearly identified | Requires prototype and device testing |
| Reproducibility | API/artifact provenance exists in selected views | Saved, versioned investigations and claim-level evidence | Backend contracts not yet complete |
| Literature | Not integrated | Governed multi-source publication intelligence | Not ready until V2.4 contracts pass |

## 2. Experience direction

The visual idea is **living evidence**: genomic information moves from raw
biological context into increasingly structured, reviewable evidence.

The interface must feel advanced without turning biology into decoration that
competes with the work. Motion has three permitted purposes:

1. **Orient**: show location, hierarchy, state change or drill-down.
2. **Explain**: reveal an evidence path, lineage transition or molecular context.
3. **Confirm**: acknowledge selection, loading, save, comparison or review.

Animation that serves none of these purposes is optional atmosphere and must be
disabled in data-dense workspaces.

## 3. Motion and scientific-visual language

| Biological motif | Use | Interaction | Truth boundary |
|---|---|---|---|
| Cell | Discover hero and phenotype transition | Slow membrane/parallax response; selecting a phenotype focuses its evidence path | Label as illustrative unless generated from a named image/data source |
| DNA | Search and genomic-location journey | Base-pair ribbon resolves into chromosome/variant coordinates | Decorative bases must not resemble a real patient sequence |
| RNA | Expression workflow | Transcription ribbon transitions into tissue-expression marks | Values appear only after the live expression contract resolves |
| Molecule/protein | Target structure workspace | Rotate, zoom, select residue/pocket and open provenance | Use Mol* and a real PDB/AlphaFold identifier for scientific views |
| Phenotype | Disease/context explorer | Entity nodes expand into source-specific evidence | Node size/color must have a visible legend and data definition |
| Evidence graph | Synthesis workspace | Claims highlight supporting, conflicting and missing evidence | No animated edge implies causality; edge type is explicit |
| Pipeline lineage | Data Atlas | Bronze-to-Silver-to-Gold transitions animate on user request | Counts and timestamps come from a selected run only |

### Motion modes

- **Full**: subtle ambient hero plus functional transitions.
- **Reduced**: opacity/color changes only; no parallax, orbit or auto-rotation.
- **Focus**: no ambient motion inside analysis workspaces.
- **Static export**: meaningful first frame with text alternatives and legends.

The application must default to the operating-system motion preference and
provide an in-product motion control.

## 4. Technology decision

Retain React 19, Vite 8, React Router and Recharts for the initial slice.

Add technology only when its role is proven:

| Layer | Recommended technology | Scope rule |
|---|---|---|
| Design tokens/theme | CSS custom properties with typed token modules | One source for color, type, spacing, elevation and motion |
| UI/layout animation | Motion for React | Route transitions, shared layout, drawers, filters and micro-interactions |
| Lightweight biology | SVG/CSS, animated through Motion | DNA/RNA/cell illustrations and data-linked transitions |
| 3D atmosphere | Three.js through React Three Fiber | Lazy-loaded hero only; pause offscreen; no permanent render loop when idle |
| Molecular inspection | Mol* | Real structure data only, isolated behind a structure-viewer adapter |
| Evidence networks | SVG/Canvas graph renderer selected by benchmark | Must expose keyboard/table alternative and never encode causality implicitly |
| Charts | Recharts initially | Replace only individual charts that fail scientific or accessibility needs |
| Component laboratory | Storybook or equivalent isolated preview | Every state: live, loading, empty, stale, failed, blocked and reduced-motion |
| Verification | Vitest/component tests, Playwright, axe-core, Lighthouse CI | Required in the UI gate, not deferred to final release |

Do not combine multiple general animation engines. Do not introduce WebGPU as a
baseline dependency. A WebGL failure must leave a complete, usable HTML/SVG UI.

## 5. Information architecture and primary journey

```mermaid
flowchart LR
    Q["Ask a scientific question"] --> D["Discover entities and datasets"]
    D --> T["Open Target Workspace"]
    T --> E["Inspect observed and published evidence"]
    E --> F["Save a reproducible finding"]
    F --> S["Synthesize support, conflict and gaps"]
    S --> R["Human review decision"]
```

Primary navigation:

- Discover
- Data Atlas
- Targets
- Findings
- Literature
- Models
- Operations

The first acceptance journey is deliberately narrow: search `TP53`, open its
target workspace, inspect live variants and expression, inspect provenance,
save a draft finding, and return to the investigation.

## 6. Component architecture

### Foundations

- Semantic tokens for surface, text, evidence states and review states.
- Responsive grid, typography scale, focus style, density modes and icon rules.
- `MotionProvider` with system preference, focus mode and test/static mode.
- `EvidenceState` vocabulary: Observed, Literature-supported,
  Model-predicted, Hypothesis, Missing, Conflicting and Blocked.

### Reusable evidence components

- `EvidenceBadge`
- `SourceReleaseBadge`
- `FreshnessBadge`
- `ProvenanceDrawer`
- `LimitationPanel`
- `ConflictPanel`
- `EmptyEvidenceState`
- `ReviewStatus`
- `MetricWithSource`
- `ScientificScene` with static fallback

### Page compositions

- `DiscoverPage`: universal search, question templates and restrained living-cell/DNA hero.
- `DataAtlasPage`: dataset cards and lineage/run view.
- `TargetWorkspacePage`: identity header plus variants, expression, models,
  publications, structure and provenance tabs.
- `FindingPage`: immutable query/filter/run snapshot.
- `LiteraturePage`: source/state filters and claim-linked publication cards.
- `OperationsPage`: existing pipeline/service health moved out of the scientific journey.

## 7. Development sequence

### UI-0 — Evidence and performance baseline

Duration target: 2–3 working days.

- Finish V2.0 screenshots, accessibility and performance capture.
- Record route bundle sizes, LCP, INP and animation frame stability.
- Create representative low-power, mobile and desktop device profiles.
- Approve the static fallback and motion accessibility policy.

Gate: no visual implementation proceeds without measurable baselines and a
named rollback reference.

### UI-1 — Design system and shell

Duration target: 4–6 working days.

- Implement tokens, typography, grid, navigation and responsive shell.
- Add evidence-state primitives and all failure/empty/stale states.
- Add Motion provider and route transitions.
- Build components in isolation with accessibility tests.

Gate: keyboard navigation, reduced-motion mode, WCAG AA contrast and fixture
labelling pass before page migration.

### UI-2 — Discover vertical slice

Duration target: 4–6 working days.

- Build the question-first home and universal entity search.
- Add an SVG-based DNA/cell scene with static and reduced-motion variants.
- Connect only live summary/search contracts; visibly label unavailable data.
- Instrument search-to-result time and scene performance.

Gate: target result in at most three interactions, LCP at most 2.5 seconds on
the reference profile, and no unlabeled fixed metric.

### UI-3 — TP53 Target Workspace

Duration target: 6–9 working days.

- Compose live variants, expression, evaluation, XAI and provenance.
- Add phenotype/evidence graph with explicit typed edges.
- Prototype lazy-loaded Mol* structure view using a named structure source.
- Preserve a complete table/text alternative.

Gate: every visible scientific value resolves to source/release/run metadata;
WebGL-disabled and API-failure tests remain fully usable.

### UI-4 — Findings and investigation continuity

Duration target: 5–8 working days after backend schema approval.

- Save query, filters, results, source versions, run/model IDs and hashes.
- Add compare, annotate, supersede and export flows.
- Animate only continuity and state transitions, never result magnitude.

Gate: reopening a finding reproduces the same evidence snapshot.

### UI-5 — Literature and synthesis

Begins only after V2.4/V2.5 source contracts pass.

- Build publication cards, match reasons, peer-review/preprint states and
  retraction/correction states.
- Add claim-to-evidence graph and conflict/limitation panels.
- Require resolvable citations for every generated claim.

Gate: unsupported-claim tests, source outage isolation and independent
scientific review pass.

### UI-6 — World-class quality gate

- Scientist, data-engineer and reviewer usability studies.
- Cross-browser, responsive, accessibility and reduced-motion validation.
- CPU/GPU throttling, memory-leak and long-session testing.
- Security review of external structure/publication content.
- Visual regression and design-consistency audit.

Gate: release only on measured outcomes, never on aesthetic approval alone.

## 8. Quality budgets

| Quality | Required target |
|---|---|
| Evidence integrity | 100% visible scientific values resolve to evidence metadata |
| Claim integrity | 100% generated claims resolve to evidence IDs |
| Accessibility | WCAG 2.2 AA target; full keyboard journey; reduced-motion support |
| Performance | LCP <=2.5 s on reference profile; avoid long animation tasks; lazy-load 3D |
| Motion | 60 fps target on reference desktop; graceful static fallback on constrained devices |
| Comprehension | >=90% distinguish observed, literature-supported, predicted and hypothesis |
| Task success | >=90% complete target-to-provenance journey |
| Reliability | API/WebGL failure never removes navigation, provenance or text evidence |

## 9. Cause-and-effect implementation controls

| Implementation decision | Intended effect | Risk | Control |
|---|---|---|---|
| Question-first Discover page | Faster entry into scientific work | Hero becomes marketing-only | Test time-to-target; keep evidence snapshot above fold |
| Semantic motion | Better orientation and comprehension | Motion distracts or implies causality | Motion review checklist, focus mode and typed legends |
| 3D molecular view | Spatial understanding and engagement | GPU cost or false scientific authority | Lazy-load, real structure IDs, static fallback and provenance |
| Progressive disclosure | Cleaner first view | Important limitations become hidden | Limitations remain visible at decision points |
| Shared evidence components | Consistent trust signals | Incorrect reuse across evidence types | Typed component contracts and story/test matrix |
| Feature flags by slice | Safe migration and comparison | Two experiences drift | Route-level flags, expiry dates and rollback owner |

## 10. First implementation ticket

**V2-UI-001: Evidence-safe design-system spike**

Implementation status: development slice delivered; evidence and remaining
gate work are recorded in `v2_ui_001_implementation_evidence.md`.

Deliverables:

1. Design tokens and semantic evidence colors.
2. Responsive application shell prototype.
3. `MotionProvider` with full, reduced, focus and static modes.
4. `EvidenceBadge`, `MetricWithSource`, `ProvenanceDrawer` and
   `EmptyEvidenceState` prototypes.
5. One animated DNA/cell SVG scene with no-data and static fallbacks.
6. Component accessibility, reduced-motion and visual-regression tests.
7. Before/after performance report and rollback instructions.

This ticket changes no scientific API and displays no new scientific claim. It
is the safest slice for validating visual ambition before committing to 3D or
full-route migration.

## 11. Start/stop decision

**Start now:** UI-0 evidence capture and V2-UI-001 prototype work behind a
feature flag.

**Do not start yet:** full navigation cutover, saved-investigation persistence,
external literature ingestion, evidence synthesis, or broad 3D deployment.

Stop and revise the approach if the prototype fails reduced-motion,
accessibility, source-labelling or performance gates. Visual novelty is never a
reason to waive those controls.
