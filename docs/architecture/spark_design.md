# GenomeFlow — Phase 7: Apache Spark

## Why two different Spark jobs, not one

The project's two heaviest sources have opposite shapes, and that shape difference is the actual point of this phase:

- **ClinVar** at full scale is millions of **rows**, narrow — Spark's textbook use case (row-parallel aggregation).
- **GTEx full_per_sample** is 56.2k rows but ~17.4k **columns** — wide, not tall. This is genuinely awkward for Spark's DataFrame API, and pretending otherwise would be dishonest about what Spark is actually good at.

## ClinVar: `spark_clinvar_analytics.py`

**Real, biological skew, not synthetic:** TP53, BRCA1, BRCA2, MSH2, and MLH1 are among the most heavily studied genes in clinical genetics — ClinVar has vastly more submissions for them than a typical gene. A naive `groupBy("gene_symbol")` sends every one of TP53's rows to one task, which becomes the straggler.

- **Skew profiling first, salting second** — `profile_partition_skew()` exists precisely so skew is *measured*, not assumed. Salting only targets `KNOWN_SKEWED_GENES`; everything else avoids the extra aggregation stage entirely.
- **Correctness is asserted, not just performance** — the job asserts naive and salted totals match before trusting either output. An optimization that silently changes results is worse than no optimization.
- **Window function**: `rank()` over `Window.partitionBy("chromosome").orderBy(variant_count desc)` — answers "which gene dominates ClinVar submissions on this chromosome," a real analytical question, not a demo for its own sake.
- **Broadcast join**: against `dim_gene` (small — tens of thousands of rows, fits comfortably in every executor's memory), using `F.broadcast()` explicitly rather than relying on Spark's auto-broadcast threshold, so the intent is visible in the code.
- **Caching**: the salted aggregation is reused for the window function and the final write — cached once rather than recomputed per action.
- **Partition pruning**: reads silver ClinVar data already partitioned by `chromosome`/`reference_build` (Phase 5/6) — filtering by chromosome means Spark skips reading irrelevant partitions entirely, not scanning and then filtering.

## GTEx: `spark_gtex_melt.py`

**Why RDD `flatMap` instead of `DataFrame.melt`/SQL `stack()`:** Spark's DataFrame API builds one expression per unpivoted column. At ~17,400 sample columns, Catalyst's query-plan analysis time becomes the bottleneck — a genuine, documented Spark limitation on extremely wide schemas, not a hypothetical concern. Falling back to `df.rdd.flatMap(...)` processes the unpivot row-by-row in plain Python, so cost scales with **row** count (56.2k) instead of **column** count (17.4k) driving planner overhead.

This is exactly the kind of trade-off worth naming explicitly in an interview: the DataFrame API is the right default, and RDDs are the right tool specifically when a transformation's *shape* — not its size — defeats Catalyst.

**Partitioning the output**: explicitly *not* partitioned by `gene_symbol` or `ensembl_gene_id` — with 56.2k distinct genes that would create 56.2k tiny files (the classic Spark small-files problem). Instead, rows are hash-bucketed into a fixed 16 buckets via `pmod(hash(ensembl_gene_id), 16)`.

## When pandas is actually preferable

- **GTEx `median_by_tissue` mode** (the dev-tier default — 56.2k rows × 54 columns) stays on pandas (`gold_builder.py`, Phase 6) — it fits comfortably in memory, and Spark's session startup cost would dominate a job this small.
- **Anything under roughly a few hundred thousand rows on a single laptop** — see the benchmark below.

## Pandas vs. Spark: honest benchmark

Run `python -m data_transformation.benchmark_pandas_vs_spark` yourself and record the real numbers here — nothing below is invented:

| Data size (rows) | pandas time | Spark time | Faster |
|---|---|---|---|
| *(fill in after running against your ClinVar silver data — dev-tier default)* | | | |
| *(fill in after re-running with `CLINVAR_MAX_ROWS` unset — full ClinVar file)* | | | |

**Expected pattern** (to verify, not assume): at dev-tier row counts, Spark's JVM startup and task-scheduling overhead likely makes it *slower* than pandas — that would be the correct, expected result, not a failure. The crossover point — where a single machine's memory or pandas' single-threaded execution becomes the real bottleneck — is what the full-file run should reveal.

## Setup

Windows/PySpark has real friction points (winutils.exe, HADOOP_HOME) — see `docs/spark_setup.md` before running any of this phase's scripts.
