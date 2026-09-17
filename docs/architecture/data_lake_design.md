# GenomeFlow — Phase 5: Data Lake Design

## Why Bronze / Silver / Gold

- **Bronze** answers "what did the source actually send us?" It's an append-only, minimally-modified copy (Phase 4's connectors rename columns to our convention and apply obvious scope filters — e.g. GRCh38-only for ClinVar — but never drop rows for data-quality reasons here). Partitioned by `ingestion_date` so every run is preserved, not overwritten.
- **Silver** answers "is this clean, typed, and safe to join?" This phase implements silver: schema validation against a required-column contract, type coercion (e.g. ClinVar's `position_vcf` from string to integer), dropping rows that are genuinely out of the project's declared scope (Phase 2: SNP/indel via VCF-normalized coordinates only — structural variants without those fields are dropped here, not fabricated), and deduplication.
- **Gold** answers "is this ready for a BI tool or a model?" — the star schema aggregates from the Phase 3 architecture diagram. **Gold is deliberately deferred to Phase 6**, because its shape follows directly from the dimensional model (fact/dim tables) Phase 6 defines. Building gold now would mean redoing it once Phase 6 locks the schema — a documented, intentional sequencing choice, not a skipped requirement.

## What's implemented this phase

`data_transformation/base_promoter.py` — a shared `BaseSilverPromoter` contract (mirrors Phase 4's `BaseIngestor` pattern): read the latest bronze partition → validate required columns → `transform()` (source-specific casting) → deduplicate → write partitioned silver Parquet → write a `_lineage.json` sidecar.

`data_transformation/silver_promoters.py` — five concrete promoters:

| Promoter | Partitioned by | Dedup key | Notable transform |
|---|---|---|---|
| `EnsemblSilverPromoter` | `chromosome` | `ensembl_gene_id` | Coerces start/end position to numeric, drops unparseable rows |
| `ClinVarSilverPromoter` | `chromosome`, `reference_build` | `variation_id` | Coerces `position_vcf` to numeric; drops rows missing VCF-normalized coordinates (structural variants — declared out of scope in Phase 2) |
| `CBioPortalClinicalSilverPromoter` | `study_id` | patient + attribute + study | — |
| `CBioPortalMutationSilverPromoter` | `study_id` | patient + gene + protein change | — |
| `GTExSilverPromoter` | `gtex_file_mode` | `ensembl_gene_id` | Keeps dev-tier and scale-tier data physically separate so switching modes never mixes silver partitions |

## Partitioning & compression

Snappy-compressed Parquet throughout (fast decompression, good enough ratio for a dev-tier lake; a scale-tier deployment might reconsider zstd, but that's a tuning decision, not a correctness one). Partition columns were chosen to match the query patterns each source will actually see: variant data by chromosome (genomic-coordinate range queries are the norm), study-shaped data by `study_id` (analyses are almost always within one study), expression by `gtex_file_mode` (dev vs. scale tier should never accidentally mix).

## Schema management & versioning

There's no formal schema registry in the local dev tier — the `required_columns` contract on each promoter *is* the schema enforcement mechanism: if a bronze source's shape drifts, promotion fails loudly with the missing-column list, rather than silently writing bad silver data. Versioning is handled by never overwriting bronze (dated partitions) and by treating silver as **fully rebuildable from bronze** — if a promoter's transform logic changes, rerunning it regenerates silver from the same bronze inputs. This is why bronze is retained rather than discarded after promotion.

## Metadata & lineage

Every silver promotion writes `_lineage.json` recording: which bronze file fed it, rows in, rows after transform, rows dropped as duplicates, rows out, and the partition/dedup configuration used. This is a deliberately lightweight lineage mechanism (a file, not a lineage service like OpenLineage/Marquez) — appropriate for this project's scale, with the trade-off named explicitly rather than pretending it's production-grade data governance.

## Known simplification: incremental ingestion

Phase 4's connectors currently do a **full refresh** each run (re-fetch the entire source, write a new `ingestion_date` bronze partition). True incremental ingestion — e.g., pulling only ClinVar records changed since the last run — is not implemented. This is named here as a documented gap rather than silently skipped: a real incremental design would track a high-water mark (last-modified date or a ClinVar release version) and would be a natural Phase 8 (Kafka) extension, since ClinVar's weekly release cadence is exactly what makes an incremental/event-driven design worthwhile there.

## Scaling narrative: 1GB → 100GB → 1TB+

| Tier | What changes | What stays the same |
|---|---|---|
| **Dev (current, ~1–5GB)** | Local disk, pandas-based promotion (this phase), GTEx median-by-tissue mode | Partition scheme, lineage sidecar format, required-column contracts |
| **Scale-demo (~20–100GB)** | GTEx switched to `full_per_sample` mode; promotion logic moves to PySpark (Phase 7) instead of pandas, because a 56.2k × 17.4k matrix doesn't comfortably fit in a single pandas DataFrame | Same partition columns, same lineage concept (Spark job writes an equivalent metadata record) |
| **1TB+ (documented only, not executed)** | Local disk → S3 (per the Phase 3 AWS diagram), single-node Spark → EMR/Glue cluster, promotion triggered by Airflow instead of run manually | Same star schema (Phase 6), same bronze→silver→gold contract — the lake's *logical* design doesn't change, only where it physically runs |

This table is the honest version of "how would this scale" — nothing here has been run at the 1TB tier, and the README will say so explicitly.
