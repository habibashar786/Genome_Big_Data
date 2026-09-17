-- GenomeFlow — Phase 6: Sample analytical queries against the star schema.
-- These assume the gold tables have been loaded (see gold_builder.py).

-- 1. Pathogenic variant burden per gene — which genes carry the most
--    ClinVar-flagged pathogenic variants in our data?
SELECT
    g.gene_symbol,
    COUNT(*) AS pathogenic_variant_count
FROM fact_variant v
JOIN dim_gene g ON g.gene_key = v.gene_key
WHERE v.clinical_significance ILIKE '%pathogenic%'
GROUP BY g.gene_symbol
ORDER BY pathogenic_variant_count DESC
LIMIT 20;

-- 2. Top expressed genes in a given tissue (median TPM mode).
SELECT
    g.gene_symbol,
    t.tissue_name,
    e.tpm_value
FROM fact_expression e
JOIN dim_gene g ON g.gene_key = e.gene_key
JOIN dim_tissue t ON t.tissue_key = e.tissue_key
WHERE t.tissue_name = 'Whole Blood'
ORDER BY e.tpm_value DESC
LIMIT 20;

-- 3. Mutation frequency per gene per study — a basic driver-gene burden view.
SELECT
    s.study_id,
    g.gene_symbol,
    COUNT(DISTINCT m.subject_key) AS mutated_subject_count,
    COUNT(*) AS total_mutation_events
FROM fact_mutation m
JOIN dim_gene g ON g.gene_key = m.gene_key
JOIN dim_study s ON s.study_key = m.study_key
GROUP BY s.study_id, g.gene_symbol
ORDER BY s.study_id, mutated_subject_count DESC;

-- 4. Cross-source: subjects with a driver-gene mutation AND known clinical stage
--    — the kind of join that only works because everything lands in one star schema.
SELECT
    sub.subject_id,
    st.study_id,
    g.gene_symbol,
    m.protein_change,
    sub.cancer_stage
FROM fact_mutation m
JOIN dim_subject sub ON sub.subject_key = m.subject_key
JOIN dim_study st ON st.study_key = m.study_key
JOIN dim_gene g ON g.gene_key = m.gene_key
WHERE sub.cancer_stage IS NOT NULL
ORDER BY st.study_id, g.gene_symbol;

-- 5. Data-quality check query: what fraction of ClinVar variants failed to
--    resolve a gene_key via symbol matching? (See docs/architecture/data_model.md
--    — this is the known limitation Phase 10 should formalize into a real check.)
SELECT
    COUNT(*) FILTER (WHERE gene_key IS NULL) AS unresolved_gene_variants,
    COUNT(*) AS total_variants,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE gene_key IS NULL) / NULLIF(COUNT(*), 0), 2
    ) AS unresolved_pct
FROM fact_variant;
