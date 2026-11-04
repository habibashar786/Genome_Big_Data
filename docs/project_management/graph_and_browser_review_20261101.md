# Evidence graph, phenotype repair and browser review — 1 November 2026

The isolated research-review candidate now displays retained phenotype annotations and a dedicated, source-backed evidence graph. Scientific approval and runtime activation remain pending. This work does not authorize production deployment, policy replacement, model promotion or scheduling.

## Phenotype and allele frequency

ClinVar ingestion retained `PhenotypeList` in Bronze/Silver, but the Gold fact projection omitted it and the UI only looked for `disease_name`. The Gold builder now preserves optional source phenotype/frequency fields for future builds. Existing snapshots are enriched read-only from their sibling same-run Silver partitions, using VariationID plus exact GRCh38 chromosome, position, reference and alternate allele agreement. Duplicate or mismatched source identities cannot supply an annotation. Source hashes accompany successful joins. No existing Gold artifacts were rewritten.

The variant UI consumes `phenotype_list` and links each VariationID to its graph. The browser verified ClinVar 1108 displays the retained Glycogen storage disease annotations. Raw source missingness strings such as `not provided` remain visible; graph nodes distinguish them from phenotype claims. These are source-reported labels, not normalized ontology identities or patient measurements.

Population allele frequency is absent from the current ClinVar summary ingestion. The API returns explicit null/not-ingested status and explains the missing population/count/denominator; the UI provides a Frequency availability disclosure. No zero or inferred population estimate was invented. Adding a population-frequency source remains separate work with release/assembly/allele/population provenance requirements.

## Findings and evidence visualization

Findings → Open evidence graph now opens `/evidence-graph`, rather than the repository question-answer page. Variant links prefill and automatically load their graph. `GET /api/v1/evidence/graph/{VariationID}` projects the pinned review relationships and matched phenotype text into uniquely identified nodes and edges. Repeated/missing/conflicting source occurrences retain their ordinals and separate identities.

The visualization supports keyboard-selectable nodes, filters, zoom, a complete node list, source links, a selected-evidence inspector and issue-location controls. Large drawings are explicitly bounded to 17 nodes while every matching node remains available in the list. The inspector shows source ID/symbol, pinned-reference symbol/chromosome/hash, relationship scope, identity reasons and connected evidence. For ClinVar 6978, the browser verified source symbol SLC22A18 versus pinned symbol SLC67A1 and the unresolved `symbol_conflict` state.

Comparison scope is pinned identity discrepancies and source-evidence gaps. No broader biological knowledge graph is connected, and no biological-effect contradiction, causal relationship or clinical interpretation is inferred. This limitation is explicit in the UI.

## Real-browser verification

The previous access problem was resolved by creating a fresh correctly bound in-app Chromium tab. Native Chrome had previously stopped before page interaction because its URL could not be verified. This run used the supported browser APIs against loopback-only Vite/API processes at 5184/8094.

Verified with real browser input:

- Tab from VariationID to Inspect and then Download; Enter query submission and JSON download.
- Space pagination with focus retained while loading and after the result; the live status announced 51–100 of 137.
- Export 503: accessible error, retained focus and no substituted download.
- Source 503: stale results/download control removed; restoring access and pressing Enter recovered the same query and cleared its error.
- Downloads 3572 (137 relationships) and 6978 (one relationship) reached disk and exactly matched retained expected exports. Both preserve scientific_approval=false and runtime_activation=false.
- Findings navigation, automatic variant-to-graph navigation, keyboard graph-node selection and the discrepancy locator.
- Desktop and narrow-screen graph layouts; the temporary viewport override was reset.

During verification, the download button was changed from native disabled to guarded aria-disabled so keyboard focus survives export preparation. A polite download-status announcement was added. A rendered graph source-link contrast violation was fixed.

Rendered axe results: context review zero violations/zero incomplete checks; graph application zero violations/one incomplete contrast rule group for eight SVG nodes. SVG/native screen-reader/manual scientific acceptance remain pending. jsdom checks are supplementary, not a substitute for these rendered results.

## Verification and evidence

39 focused Python tests and 39 frontend tests pass. Production build passes. Lint exits successfully with existing pagination ref warnings; the backend retains one Starlette/httpx deprecation warning and jsdom reports its canvas limitation during axe checks.

24 retained source, serving Parquet and active-policy pins match the preceding integration report. Fault injection was confined to `.tools/research-review-browser-20261101/fault.json` and restored to `{}`. No live configuration, active policy or serving data was changed. The isolated preview processes remain running for the user's ongoing review; this is not runtime activation.

Evidence: `evidence/graph_review_20261101/` contains the browser screenshot, exact downloaded JSON, API graph/annotation samples, rendered axe reports, keyboard traces and `review-report.json` with code/artifact hashes. Raw browser replay history remains in `.tools/research-review-browser-20261101/`.

The active legacy gene-completeness failure and unsigned scientific decisions are unchanged. Next acceptance work includes broader knowledge-source contracts if desired, remaining manual accessibility review and independent scientific/consumer decisions before any release activation.
