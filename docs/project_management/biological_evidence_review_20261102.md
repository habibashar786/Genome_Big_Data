# Broader biological context and population allele frequencies — 2 November 2026

The isolated research-review graph now connects pinned ClinVar context to Reactome human pathways and exact-allele Ensembl population observations. Scientific approval, cross-source scientific release alignment, model use and runtime activation remain pending. The active 5% gene-completeness gate is unchanged.

## Acquired scope and actual coverage

The new supplement covers the first 100 retained variants plus the explicitly selected review examples: 102 distinct VariationIDs. It contains 393 population observations across 35 variants, and 301 gene-to-pathway membership edges across 98 variants. These are not 301 distinct pathways. Forty-five variants have at least one upstream source failure, including timeouts; the categories overlap. Source failures, no usable rsID, unsupported/mismatched allele mapping and absent observations remain visible. This is initial bounded coverage, not full 49,981-variant enrichment.

Ensembl server data release 116 and Reactome release 98 were checked at acquisition start and end. Raw responses, exact request URLs, timestamps, source hashes, stable IDs/versions and available HTTP metadata are retained under `.tools/biological-evidence-20261102/`. The acquisition manifest SHA256 is `b4651783995d8099f679e27be18b74511db28e701f147754f3677e253e0726e1`.

Provider data release is explicitly different from the underlying population dataset release. The endpoint does not supply a population dataset version or allele-number denominator for these observations; those fields remain missing. Counts are retained only when reported. Source population names such as gnomADe/gnomADg/ALFA/TOPMed identify provider-reported cohorts, not a direct, independently versioned download from each project.

## Matching and graph semantics

Population observations require matching rs identity, GRCh38 forward-strand chromosome/locus and the selected alternate allele. Minimal VCF prefix/suffix trimming is supported; repeat left alignment, liftover and redirected rsID acceptance are not inferred. Missing/fractional coordinates and unsupported representations cannot acquire a guessed variant identity. Zero is retained only when actually reported. Conflicting observations within the same population are retained and flagged; values from different populations are not averaged or called contradictions.

Reactome pathways are requested only through exact Ensembl cross-references on technically identified protein-coding source entities. Queries are bounded to five eligible source entity candidates per variant, with visible coverage. Unresolved/non-protein entities remain in the base graph and are not forced into a conventional-gene pathway mapping. Human stable pathway IDs, versions, inferred/disease flags and provenance are retained. A gene product participating in a pathway does not establish that the variant changes that pathway.

The graph has pathway and population filters, supporting gene nodes, source-specific links, provenance inspectors and full JSON export. The variant table exposes population-specific observations through an accessible disclosure rather than an invented global scalar. The old cross-population frequency sort was removed because it had no scientifically defined single population to compare.

## Integrity and rollback

Serving APIs perform no external network requests. The opt-in reader validates the supplement manifest, its context snapshot binding, per-variant allele identity, normalized artifact hash and every referenced raw source hash. Bad pins or altered evidence remove only the supplement with a visible failure state; base ClinVar evidence stays available. Disabling and restoring configuration reproduced the exact enriched graph, and source hashes verified across the full acquired panel. Twenty-four retained source, serving Parquet and active-policy pins are unchanged. No serving Gold data, model, schedule, .env file or active scientific contract was rewritten.

The loopback preview uses process-only biological-evidence settings on port 8094 behind the existing Vite preview on 5184. It remains a development/review candidate, not release activation. Review URL: `http://127.0.0.1:5184/evidence-graph?variation_id=1108`.

## Verified example and checks

ClinVar 1108 has 11 matched alternate-A population observations and two source-backed AGL pathways, including glycogen breakdown (R-HSA-70221.8). The real browser displayed population/count/denominator/version missingness, allowed keyboard selection of the pathway, and downloaded a complete graph JSON exactly equal to the API response. The export retains all nodes and relationships even when the drawing is filtered or bounded.

45 focused backend tests and 36 frontend tests passed; production build passed. Lint exits 0 with existing pagination ref warnings. The backend retains its Starlette/httpx deprecation warning; jsdom reports its canvas limitation during axe checks. The rendered browser audit has zero violations and one incomplete SVG contrast rule group; native screen-reader and independent accessibility acceptance remain pending.

The first integration rehearsal exposed a relative-path error in the reproduction script; paths were resolved and the final API/rollback rehearsal passed. The initial evidence directory is retained as history. Current normalization reproduces all 393 captured observations directly from their retained raw responses.

Evidence: `evidence/biological_integration_20261102_final/` contains coverage, API graph/table samples, acquisition manifest, exact browser download, screenshot, rendered audit, integration receipt and hash-bound verification. The candidate rules are in `../../contracts/biological_evidence_candidate.json`.

## Reproduction

Use a new directory for acquisition; do not overwrite pinned snapshots:

```powershell
.venv-win/Scripts/python.exe -m scripts.fetch_biological_evidence --gold .tools/airflow-fresh-20261023-v8/runs/94f1d592a7787780/data_lake/gold --context .tools/research-review-integration-20261101-final --output .tools/biological-evidence-NEW --first 100
.venv-win/Scripts/python.exe -m scripts.verify_biological_integration --gold .tools/airflow-fresh-20261023-v8/runs/94f1d592a7787780/data_lake/gold --context .tools/research-review-integration-20261101-final --supplement .tools/biological-evidence-NEW --output docs/project_management/evidence/biological-integration-NEW
```

The serving settings are `GENOMEFLOW_BIOLOGICAL_EVIDENCE_DIR` and `GENOMEFLOW_BIOLOGICAL_EVIDENCE_MANIFEST_SHA256`; they remain opt-in and were set only in the isolated process. Expanding coverage or retrying outages creates a new snapshot and requires another technical comparison; it does not silently update existing graphs or grant scientific acceptance.

## Primary source documentation

- Ensembl variation/population API: https://rest.ensembl.org/documentation/info/variation_id
- Ensembl variation schema: https://useast.ensembl.org/info/docs/api/variation/variation_schema.html
- Reactome Content Service: https://reactome.org/dev/content-service/
- Reactome data downloads: https://reactome.org/download-data/
- Reactome data license: https://reactome.org/license
