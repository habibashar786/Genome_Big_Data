# GenomeFlow Phase 21 — Portal-in-action story

## The story

GenomeFlow begins with four public genomic sources and preserves them through a
Bronze → Silver → Gold data contract. Airflow coordinates the batch journey,
Spark and pandas materialize analytical views, the model produces explicitly
research-only estimates, SHAP/LIME explain model behavior, and FastAPI gives the
React portal one governed interface. Prometheus, Grafana, MLflow and the evidence
manifest make the work inspectable rather than invisible.

## Live checkpoint (2026-10-15)

- Phase 21 Security: complete; 0 known Python/npm vulnerabilities.
- Platform connectivity: 7/7 healthy — API, Airflow, MLflow, Prometheus,
  Grafana, PostgreSQL and Kafka.
- Verification: 94/94 applicable local tests, 2/2 Airflow DAGs parsed in the
  supported Linux container, API security suite 21/21.
- Evidence: 15/15 governed artifacts available with SHA-256 fingerprints.
- Promotion state: `research_only_not_promoted`; independent promotion review
  remains intentionally blocked.

## Demonstration queries and qualitative interpretation

### 1. TP53 variant capacity

Query: search variants for `TP53`, limit 5.

Result: 891 matching variants were available. The sample included pathogenic,
pathogenic/likely-pathogenic, conflicting-classification and benign records,
with chromosome, GRCh38 position, alleles, review status, rsID and submitter
count. This demonstrates filterable evidence retrieval; it does not resolve
clinical meaning for an individual.

### 2. TP53 tissue expression

Query: retrieve the first five tissue summaries for `TP53`.

Result: 54 tissue records were available. Example mean TPM values included
22.459 in subcutaneous adipose, 17.8035 in visceral adipose, 13.5 in adrenal
gland, 18.4817 in aorta and 19.7309 in coronary artery. These are descriptive
dataset summaries, not causal or diagnostic findings.

### 3. Analytical capacity

Query: list materialized analytics views.

Result: eight views were exposed. The largest returned views were
`gene_cross_fact_rollup` (41,826 rows) and `tissue_specificity_index` (40,685
rows). Two views currently contain zero rows, which is surfaced honestly rather
than replaced with fabricated content.

### 4. Model and explainability

Query: age 62.5, three mutations including TP53/BRCA1, with TP53 and BRCA1
expression values.

Result: the live model returned a research-only estimate with local SHAP and
LIME explanations tied to seed 42. The current out-of-fold ROC-AUC is 0.6052,
accuracy 0.64 and F1 0.4375; these modest values are evidence against production
or clinical promotion, not numbers to hide.

### 5. Data quality and governance

Query: run read-only quality checks and build the evidence manifest.

Result: all reference-build and silver drop-rate checks passed. Gene-key
unresolved rates of 4.67% (variants) and 2.82% (expression) are below the 5%
failure threshold but remain warnings for review. All 15 required artifacts are
present. Artifact, evaluation, reproducibility and safety gates pass; independent
promotion review remains blocked.

## Recording sequence

1. Open Overview and show Phase 21 of 24 complete.
2. Open Pipeline Status and show 7/7 live services.
3. Search TP53 in Variant Explorer and discuss evidence fields.
4. Open Gene Expression and compare tissue TPM without causal claims.
5. Run the sample prediction and show SHAP/LIME plus the research-only warning.
6. Open Model Evaluation and explain why ROC-AUC 0.6052 blocks promotion.
7. Open Knowledge & Evidence and show citations, hashes, DQ warnings and the
   blocked independent-review gate.
8. Finish in Grafana, Airflow and MLflow to connect operations, orchestration
   and experiment lineage back to the portal.
