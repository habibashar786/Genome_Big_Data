# GenomeFlow AI Drug Discovery UI/UX benchmark and product blueprint

Date: 2026-10-16

## Executive recommendation

Position GenomeFlow as an **evidence cockpit for genomic target discovery**, not
as a generic dashboard and not as a claim of automated drug creation. The core
journey should be:

`Question → Dataset → Processing → Finding → Evidence synthesis → Candidate hypothesis → Review decision`

Every visible conclusion must preserve its source, release, transformation,
model/run, uncertainty, limitations, and publication citations. Measured facts,
model predictions, literature-supported mechanisms, and hypotheses must use
visually distinct states.

## Benchmark synthesis

| Platform | What it does best | Pattern to adapt | Pattern to avoid |
|---|---|---|---|
| Open Targets | Target–disease evidence aggregation and source-specific scoring | Evidence matrix, target profile, genetics/literature/tractability facets, API/export links | One opaque overall score without showing source-level evidence |
| cBioPortal | Cohort-first and gene-first cancer exploration | Query builder, OncoPrint-style cohort overview, mutation/protein mapping, linked tabs | Dense expert UI as the landing experience for new users |
| DepMap | Question-oriented workflows for dependencies, biomarkers and contexts | Start from gene/context/compound; small multiples; current-release visibility | Mixing release versions or hiding empty/weak results |
| Terra | Scalable data/workflow workspace | Dataset/workflow separation, secure collaboration, job state and cost/provenance awareness | Making cloud machinery the primary scientific narrative |
| Schrödinger LiveDesign | Collaborative design–make–test–analyze decisions | Unified experimental + predicted data, molecule/target workspaces, decision history, configurable dashboards | Implying Schrödinger is only a human-genomics platform; it spans molecular discovery modalities |
| Benchling | Structured research records and lineage | Searchable entities, schema-driven records, experiment lineage, collaborative review | Recreating a full ELN/LIMS before GenomeFlow has that operational need |
| GWAS Catalog | Search, entity pages, downloads and genome context | Gene/variant/trait/publication entities, stable accessions, interactive genome location, export/API affordances | Visualization without direct filtered export |

## Product principles

1. **Scientific question first.** The home page begins with “What do you want
   to investigate?” and examples: target evidence, variant landscape, tissue
   expression, dependency, druggability, or literature change.
2. **Evidence before synthesis.** A synthesis is never shown without expandable
   source evidence and provenance.
3. **Progressive disclosure.** Executives see a concise decision summary;
   scientists can open methods, cohorts, thresholds, rows, code/run IDs and
   limitations.
4. **Honest state semantics.** Use four permanent labels:
   `Observed`, `Literature-supported`, `Model-predicted`, `Hypothesis`.
5. **Version everything.** Show genome build, dataset release, retrieval date,
   pipeline run, model version and literature-search timestamp.
6. **Empty is a result.** Zero rows, conflicting classifications and blocked
   promotion are informative states, not errors to disguise.
7. **Actions remain human-governed.** AI may summarize, compare and propose;
   promotion, external use and scientific conclusions require named review.

## Recommended information architecture

### 1. Discover

- Universal search across gene, variant, disease, pathway, target, compound,
  study, dataset and publication.
- Question templates and recently viewed investigations.
- “What changed?” feed for new data releases, papers and model runs.

### 2. Data Atlas

- Dataset cards for ClinVar, GTEx, Ensembl, cBioPortal/TCGA, future GWAS and
  DepMap sources.
- Each card: purpose, source owner, release, build, cohort/sample size, grain,
  license, freshness, quality status, lineage, download/API.
- A compact flow view shows Bronze → Silver → Gold, row counts and rejected or
  unresolved records.

### 3. Target Workspace

- Header: gene identity, aliases, chromosome, target class and review state.
- Evidence tabs: genetics, variants, expression, cancer dependency, pathways,
  disease associations, drugs/clinical precedence, safety, tractability,
  literature and provenance.
- Evidence matrix with source-specific values; never collapse all evidence into
  one unexplained score.

### 4. Findings

- Saved, reproducible findings generated from a named query/run.
- Visuals: cohort distribution, variant lollipop/OncoPrint, tissue expression,
  dependency small multiples, pathway/network view and uncertainty intervals.
- Findings can be compared, annotated and added to an investigation.

### 5. Evidence Synthesis

- Three-column desktop layout:
  - left: question, filters and evidence-state controls;
  - center: claim/evidence graph and structured synthesis;
  - right: publications, conflicts, limitations and review history.
- Every sentence-level claim links to dataset rows, a model artifact or one or
  more publications.

### 6. Models & Experiments

- MLflow-linked model/run comparison, dataset/split identifiers, metrics,
  calibration, confusion matrix, SHAP/LIME stability and promotion gates.
- Explicitly show “research-only” and why a model is or is not promotable.

### 7. Operations

- Current 7/7 service connectivity, Airflow DAGs, data-quality trends, alerts,
  freshness SLAs and security status.
- Keep infrastructure here rather than dominating the scientific home page.

## Homepage composition

1. Hero: “From genomic evidence to reviewable target hypotheses.”
2. Universal scientific search.
3. Four workflow entry cards: Explore a target, Compare cohorts, Investigate a
   variant, Review emerging literature.
4. Current evidence snapshot: datasets, last refresh, quality warnings, models,
   publications indexed and blocked decisions.
5. Featured investigation with a short evidence chain.
6. Latest high-relevance publications, grouped by target/disease and labeled as
   peer-reviewed or preprint.
7. Operations strip: compact health/freshness only.

## Publication intelligence design

### Sources

- PubMed through NCBI E-utilities for biomedical indexing and stable PMIDs.
- Europe PMC for unified articles/preprints, open-access metadata and annotations.
- arXiv API for early computational-method preprints.
- Semantic Scholar Academic Graph for citation/reference graph, recommendations,
  author metadata and optional SPECTER2 embeddings.

### Ingestion and normalization

1. Scheduled queries keyed by GenomeFlow entities and controlled vocabulary.
2. Store raw responses with source, query, retrieval time and API version.
3. Normalize DOI, PMID, PMCID, arXiv ID and Semantic Scholar paper ID.
4. Deduplicate by DOI, then PMID/arXiv ID, then conservative title/year matching.
5. Classify peer-reviewed article, review, preprint, dataset paper or method paper.
6. Entity-link genes, variants, diseases, pathways, compounds and datasets.
7. Rank relevance using transparent components: entity match, study type,
   recency, citation context, open evidence, and contradiction/replication.
8. Generate extractive evidence snippets before any abstractive summary.
9. Require citations at claim level and preserve retraction/correction status.

### UI presentation

Publication cards should show source badge, publication state, title, year,
authors, journal/server, matched entities, one evidence excerpt, study type,
citations, open-access state, “why this matched,” and direct DOI/PMID/arXiv links.
Do not rank purely by citation count: it systematically disadvantages new work.

## Few-shot screen examples

### Example A — target summary

**Question:** Is TP53 a useful target for this cancer context?

**Answer surface:**

- `Observed`: 891 ClinVar-linked TP53 variants; classifications include
  pathogenic, conflicting and benign records.
- `Observed`: expression available across 54 GTEx tissue summaries.
- `Literature-supported`: five recent relevant reviews/studies, each with PMID
  or DOI and matched claim excerpt.
- `Model-predicted`: local model attribution, model/run ID, uncertainty and
  validation metrics.
- `Hypothesis`: “Prioritize a context-specific TP53 investigation,” followed by
  counter-evidence and required validation—not “TP53 is validated.”

### Example B — dataset card

**ClinVar variant summary**

- Role: germline/somatic clinical-classification evidence
- Genome build: GRCh38
- Grain: one submitted/normalized variant record
- Latest local ingestion: timestamp
- Bronze/Silver/Gold rows: values from the selected Airflow run
- Quality: build consistency passed; unresolved gene mappings shown separately
- Source and license: linked, with retrieval/version metadata
- Actions: Explore, inspect schema, view lineage, download filtered rows

### Example C — publication card

**Target discovery and drug design in the era of artificial intelligence**

- `Peer reviewed · Review · 2026`
- Matched because: target discovery + multimodal data + tractability
- Supports: integrated, context-aware workflows connecting target evidence,
  chemical design and experimental feedback
- Limitation: review evidence; not validation of a particular GenomeFlow target
- Actions: PubMed, DOI, cite, add to investigation, inspect cited evidence

### Example D — model decision panel

**Promotion: blocked**

- OOF ROC-AUC: 0.6052; accuracy: 0.64; F1: 0.4375
- Artifact integrity, reproducibility and safety labeling: passed
- Blockers: weak discrimination, no independent review, no prospective or
  external validation
- Next actions: register external cohort, define locked endpoint, rerun candidate
  comparison, conduct independent scientific review

## Visual system

- Dark scientific workspace is appropriate, but increase neutral space and use
  color semantically rather than decoratively.
- Observed: cyan; literature-supported: blue; model-predicted: violet;
  hypothesis: amber; passed: green; warning: amber; failed/blocked: rose.
- Use compact entity chips, confidence intervals and source logos sparingly.
- Prefer linked views and small multiples to crowded “everything charts.”
- Default typography: readable sans-serif; monospace only for identifiers,
  coordinates, hashes and run IDs.
- Accessibility: WCAG AA contrast, keyboard navigation, non-color status icons,
  descriptive chart summaries and exportable tables.

## Delivery plan

### Increment 1 — UX foundation

- Replace mock Overview metrics with artifact/API-backed values.
- Add global entity search and new navigation: Discover, Data Atlas, Targets,
  Findings, Literature, Models, Operations.
- Implement evidence-state and provenance components.

### Increment 2 — target evidence cockpit

- Build target workspace for TP53, BRCA1, EGFR and KRAS.
- Add linked variant, expression, analytics, XAI and evidence-manifest panels.
- Save an investigation with query parameters and artifact hashes.

### Increment 3 — literature intelligence

- Add PubMed/Europe PMC, arXiv and Semantic Scholar connectors with caching,
  deduplication, entity linking and rate-limit handling.
- Add publication cards, filters, alerts and claim-level citation links.

### Increment 4 — drug-discovery extension

- Add Open Targets/GWAS/DepMap evidence contracts.
- Add tractability, clinical precedence, safety and dependency panels.
- Only then add compound/assay evidence and design–make–test–analyze workflows.

### Increment 5 — evaluation

- Conduct task-based usability testing with scientist, data engineer and
  executive personas.
- Measure time-to-evidence, successful query completion, provenance inspection,
  conflict discovery, export success and comprehension of uncertainty.

## Acceptance criteria

- No headline metric is hard-coded as live evidence.
- Every finding exposes dataset release and pipeline run.
- Every model result exposes model/run, validation and limitations.
- Every synthesized claim has a resolvable evidence link.
- Preprints are never styled as peer-reviewed evidence.
- Conflicting evidence is visible by default.
- Empty, stale, failed and blocked states are explicit.
- No clinical, causal, safety or efficacy claim can be generated from correlation
  or model attribution alone.

