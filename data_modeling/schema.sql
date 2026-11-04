-- GenomeFlow — Phase 6: Star Schema DDL (PostgreSQL)
--
-- See docs/architecture/data_model.md for the ER diagram and design rationale
-- (surrogate keys, SCD Type 1, symbol-based gene linkage as a known limitation).
--
-- Note: this schema is authoritative from Phase 6 onward, but PostgreSQL
-- itself is not containerized until Phase 16. Until then, gold data lives as
-- Parquet in data_lake/gold/ with this exact shape — see
-- data_transformation/gold_builder.py. Run this file against a real Postgres
-- once Phase 16 stands one up.

-- ============================================================
-- DIMENSIONS
-- ============================================================

CREATE TABLE dim_chromosome (
    chromosome_key      SERIAL PRIMARY KEY,
    chromosome          VARCHAR(5) NOT NULL,     -- '1'..'22', 'X', 'Y', 'MT'
    reference_build     VARCHAR(10) NOT NULL,    -- 'GRCh38' project-wide (Phase 2)
    UNIQUE (chromosome, reference_build)
);

CREATE TABLE dim_gene (
    gene_key             SERIAL PRIMARY KEY,
    ensembl_gene_id      VARCHAR(20) NOT NULL UNIQUE,   -- natural key, e.g. 'ENSG00000141510'
    gene_symbol          VARCHAR(50) NOT NULL,
    chromosome_key       INTEGER REFERENCES dim_chromosome (chromosome_key),
    start_position       BIGINT,
    end_position          BIGINT,
    strand                SMALLINT,               -- 1 or -1
    gene_biotype          VARCHAR(50)
);
CREATE INDEX idx_dim_gene_symbol ON dim_gene (gene_symbol);  -- symbol joins are the common case

CREATE TABLE dim_tissue (
    tissue_key           SERIAL PRIMARY KEY,
    tissue_name          VARCHAR(100) NOT NULL UNIQUE
);

CREATE TABLE dim_study (
    study_key            SERIAL PRIMARY KEY,
    study_id             VARCHAR(100) NOT NULL UNIQUE,   -- e.g. 'brca_tcga_pan_can_atlas_2018'
    cancer_type          VARCHAR(100),
    source_system        VARCHAR(30) NOT NULL DEFAULT 'cBioPortal'
);

CREATE TABLE dim_subject (
    subject_key          SERIAL PRIMARY KEY,
    subject_id           VARCHAR(50) NOT NULL,          -- patientId (cBioPortal) or donor ID (GTEx)
    source_system        VARCHAR(30) NOT NULL,          -- 'cBioPortal' | 'GTEx'
    sex                  VARCHAR(10),
    age                  SMALLINT,
    os_status            VARCHAR(20),                   -- overall survival status, curated subset
    os_months            REAL,
    cancer_stage         VARCHAR(20),
    UNIQUE (subject_id, source_system)
);

CREATE TABLE dim_time (
    date_key             INTEGER PRIMARY KEY,            -- YYYYMMDD
    full_date            DATE NOT NULL UNIQUE,
    year                 SMALLINT NOT NULL,
    month                SMALLINT NOT NULL,
    day                  SMALLINT NOT NULL
);

-- ============================================================
-- FACTS
-- ============================================================

CREATE TABLE fact_variant (
    variant_key            SERIAL PRIMARY KEY,
    variation_id           VARCHAR(20) NOT NULL UNIQUE,   -- ClinVar natural key
    chromosome_key         INTEGER REFERENCES dim_chromosome (chromosome_key),
    gene_key               INTEGER REFERENCES dim_gene (gene_key),   -- NULL if symbol didn't resolve
    position_vcf           BIGINT,
    ref_allele_vcf         VARCHAR(500),
    alt_allele_vcf         VARCHAR(500),
    variant_type           VARCHAR(30),
    clinical_significance  VARCHAR(100),
    clin_sig_simple        SMALLINT,          -- 0 benign, 1 pathogenic, per ClinVar convention
    review_status          VARCHAR(100),
    rsid                   VARCHAR(20),
    number_submitters      SMALLINT,
    last_evaluated_date_key INTEGER REFERENCES dim_time (date_key)
);
-- Optional audited reconciliation columns; scalar gene_key stays NULL for multi-gene annotations.
ALTER TABLE fact_variant ADD COLUMN source_gene_annotation TEXT;
ALTER TABLE fact_variant ADD COLUMN gene_link_status VARCHAR(32);

CREATE TABLE bridge_variant_gene (
    variant_key BIGINT NOT NULL REFERENCES fact_variant(variant_key),
    gene_key INTEGER NOT NULL REFERENCES dim_gene(gene_key),
    method VARCHAR(64) NOT NULL,
    PRIMARY KEY (variant_key, gene_key)
);
CREATE TABLE variant_gene_audit (
    variant_key BIGINT NOT NULL REFERENCES fact_variant(variant_key),
    source_identifier TEXT NOT NULL,
    identifier_type VARCHAR(32) NOT NULL,
    gene_key INTEGER REFERENCES dim_gene(gene_key),
    proposed_ensembl_gene_id VARCHAR(32),
    method VARCHAR(64) NOT NULL,
    decision VARCHAR(32) NOT NULL,
    hgnc_id TEXT,
    reference_source TEXT NOT NULL,
    reference_version TEXT NOT NULL,
    reviewer TEXT NOT NULL,
    decision_date DATE NOT NULL,
    independent_scientific_review BOOLEAN NOT NULL,
    policy_version VARCHAR(64) NOT NULL,
    PRIMARY KEY (variant_key, source_identifier)
);
CREATE TABLE expression_identifier_review (
    ensembl_gene_id VARCHAR(32) NOT NULL,
    gene_symbol TEXT,
    decision VARCHAR(32) NOT NULL,
    method VARCHAR(64) NOT NULL,
    application_status TEXT NOT NULL
);

CREATE INDEX idx_fact_variant_gene ON fact_variant (gene_key);
CREATE INDEX idx_fact_variant_chromosome ON fact_variant (chromosome_key);

CREATE TABLE fact_expression (
    expression_key       BIGSERIAL PRIMARY KEY,
    gene_key             INTEGER REFERENCES dim_gene (gene_key),
    tissue_key           INTEGER REFERENCES dim_tissue (tissue_key),
    tpm_value            REAL,
    gtex_file_mode        VARCHAR(20) NOT NULL     -- 'median_by_tissue' | 'full_per_sample'
);
CREATE INDEX idx_fact_expression_gene ON fact_expression (gene_key);
CREATE INDEX idx_fact_expression_tissue ON fact_expression (tissue_key);

CREATE TABLE fact_mutation (
    mutation_key          BIGSERIAL PRIMARY KEY,
    subject_key           INTEGER REFERENCES dim_subject (subject_key),
    study_key             INTEGER REFERENCES dim_study (study_key),
    gene_key              INTEGER REFERENCES dim_gene (gene_key),
    protein_change        VARCHAR(100),
    mutation_type         VARCHAR(50)
);
CREATE INDEX idx_fact_mutation_gene ON fact_mutation (gene_key);
CREATE INDEX idx_fact_mutation_study ON fact_mutation (study_key);
CREATE INDEX idx_fact_mutation_subject ON fact_mutation (subject_key);

CREATE TABLE fact_clinical_observation (
    observation_key       BIGSERIAL PRIMARY KEY,
    subject_key           INTEGER REFERENCES dim_subject (subject_key),
    study_key             INTEGER REFERENCES dim_study (study_key),
    clinical_attribute_id VARCHAR(100) NOT NULL,   -- e.g. 'TUMOR_STAGE', 'SMOKING_HISTORY'
    value                 VARCHAR(500),
    UNIQUE (subject_key, study_key, clinical_attribute_id)
);
CREATE INDEX idx_fact_clinical_obs_subject ON fact_clinical_observation (subject_key);

-- Structural/GTEx reconciliation bootstrap schema; existing databases need a reviewed migration.
ALTER TABLE fact_variant ADD COLUMN source_ncbi_gene_ids TEXT;
ALTER TABLE fact_variant ADD COLUMN source_hgnc_ids TEXT;
ALTER TABLE variant_gene_audit ADD COLUMN source_ncbi_gene_ids TEXT;
ALTER TABLE variant_gene_audit ADD COLUMN source_hgnc_ids TEXT;
ALTER TABLE variant_gene_audit ADD COLUMN source_stable_id_status VARCHAR(64);
CREATE TABLE variant_interval_gene_candidate (
    variant_key BIGINT REFERENCES fact_variant(variant_key),
    gene_key INTEGER REFERENCES dim_gene(gene_key),
    relationship TEXT NOT NULL CHECK (relationship='coordinate_overlap_candidate_only'),
    reference_build TEXT NOT NULL,
    coordinate_convention TEXT NOT NULL,
    reference_version TEXT NOT NULL,
    PRIMARY KEY (variant_key,gene_key)
);
CREATE TABLE variant_structural_review (
    variant_key BIGINT PRIMARY KEY REFERENCES fact_variant(variant_key),
    source_variant_type TEXT, source_start BIGINT, source_stop BIGINT,
    status TEXT NOT NULL, overlap_gene_count INTEGER NOT NULL,
    quality_credit BOOLEAN NOT NULL CHECK (quality_credit=false),
    independent_scientific_review BOOLEAN NOT NULL,
    reference_version TEXT NOT NULL
);
ALTER TABLE expression_identifier_review ADD COLUMN archive_status TEXT;
ALTER TABLE expression_identifier_review ADD COLUMN archive_latest TEXT;
ALTER TABLE expression_identifier_review ADD COLUMN archive_release TEXT;
ALTER TABLE expression_identifier_review ADD COLUMN possible_replacements_json TEXT;
ALTER TABLE expression_identifier_review ADD COLUMN candidate_ids_present_local TEXT;
ALTER TABLE expression_identifier_review ADD COLUMN reference_source TEXT;
ALTER TABLE expression_identifier_review ADD COLUMN reference_version TEXT;
ALTER TABLE expression_identifier_review ADD COLUMN reviewer TEXT;
ALTER TABLE expression_identifier_review ADD COLUMN decision_date DATE;
ALTER TABLE expression_identifier_review ADD COLUMN independent_scientific_review BOOLEAN;

-- NCBI entity review bootstrap additions; no existing database migration applied.
ALTER TABLE variant_gene_audit ADD COLUMN ncbi_gene_id TEXT;
ALTER TABLE variant_gene_audit ADD COLUMN ncbi_gene_type TEXT;
ALTER TABLE variant_gene_audit ADD COLUMN ncbi_review_status TEXT;
ALTER TABLE variant_gene_audit ADD COLUMN ncbi_reference_version TEXT;
ALTER TABLE variant_structural_review ADD COLUMN unresolved_gene_tokens INTEGER;
ALTER TABLE variant_structural_review ADD COLUMN non_gene_entity_tokens INTEGER;
ALTER TABLE variant_structural_review ADD COLUMN review_bucket TEXT;

-- Applicability review bootstrap only; no existing database migration applied.
CREATE TABLE variant_description_review (
    variant_key BIGINT NOT NULL REFERENCES fact_variant(variant_key),
    source_identifier TEXT NOT NULL,
    description_class TEXT NOT NULL,
    reported_gene_count BIGINT,
    named_symbols_json TEXT NOT NULL,
    complete_gene_set_established BOOLEAN NOT NULL CHECK (complete_gene_set_established=false),
    evidence_source TEXT NOT NULL,
    review_policy_version TEXT NOT NULL,
    reviewer TEXT NOT NULL,
    decision_date DATE NOT NULL,
    independent_scientific_review BOOLEAN NOT NULL CHECK (independent_scientific_review=false),
    quality_credit BOOLEAN NOT NULL CHECK (quality_credit=false),
    PRIMARY KEY (variant_key,source_identifier)
);

CREATE TABLE variant_source_gene_mention (
    variant_key BIGINT NOT NULL REFERENCES fact_variant(variant_key),
    source_identifier TEXT NOT NULL,
    mentioned_symbol TEXT NOT NULL,
    candidate_gene_key INTEGER REFERENCES dim_gene(gene_key),
    relationship TEXT NOT NULL,
    evidence_status TEXT NOT NULL,
    reference_version TEXT NOT NULL,
    review_policy_version TEXT NOT NULL,
    reviewer TEXT NOT NULL,
    decision_date DATE NOT NULL,
    independent_scientific_review BOOLEAN NOT NULL CHECK (independent_scientific_review=false),
    quality_credit BOOLEAN NOT NULL CHECK (quality_credit=false),
    PRIMARY KEY (variant_key,source_identifier,mentioned_symbol),
    FOREIGN KEY (variant_key,source_identifier) REFERENCES variant_description_review(variant_key,source_identifier)
);

CREATE TABLE variant_entity_annotation (
    variant_key BIGINT NOT NULL REFERENCES fact_variant(variant_key),
    source_identifier TEXT NOT NULL,
    ncbi_gene_id TEXT NOT NULL,
    entity_type TEXT NOT NULL,
    reference_source TEXT NOT NULL,
    reference_version TEXT NOT NULL,
    evidence_status TEXT NOT NULL,
    relationship TEXT NOT NULL,
    gene_projection_approved BOOLEAN NOT NULL CHECK (gene_projection_approved=false),
    review_policy_version TEXT NOT NULL,
    reviewer TEXT NOT NULL,
    decision_date DATE NOT NULL,
    independent_scientific_review BOOLEAN NOT NULL CHECK (independent_scientific_review=false),
    quality_credit BOOLEAN NOT NULL CHECK (quality_credit=false),
    PRIMARY KEY (variant_key,source_identifier)
);

CREATE TABLE variant_applicability_review (
    variant_key BIGINT PRIMARY KEY REFERENCES fact_variant(variant_key),
    gene_link_status TEXT NOT NULL,
    pending_gene_tokens INTEGER NOT NULL,
    description_tokens INTEGER NOT NULL,
    named_subset_mentions INTEGER NOT NULL,
    entity_annotations INTEGER NOT NULL,
    verified_biological_regions INTEGER NOT NULL,
    gene_scope_class TEXT NOT NULL,
    acceptance_disposition TEXT NOT NULL,
    review_policy_version TEXT NOT NULL,
    reviewer TEXT NOT NULL,
    decision_date DATE NOT NULL,
    independent_scientific_review BOOLEAN NOT NULL CHECK (independent_scientific_review=false),
    quality_credit BOOLEAN NOT NULL CHECK (quality_credit=false)
);
