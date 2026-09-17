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
