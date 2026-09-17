# GenomeFlow — Phase 6: Data Modeling

## Design decisions

- **Surrogate keys** (`_key` suffix, integers) for all dimensions and facts — natural keys (`ensembl_gene_id`, `variation_id`, etc.) are preserved as unique attributes for traceability back to source, but joins use surrogates so a source ID format change never cascades through every fact table.
- **SCD Type 1 (overwrite), not Type 2**, for all dimensions. A real clinical warehouse might need history tracking (e.g. a patient's stage classification changing over time), but at this project's scope that adds real complexity for no current analytical payoff — named here as a documented simplification, not an oversight. Extending to Type 2 later only requires adding `valid_from`/`valid_to`/`is_current` to any dimension that needs it.
- **Clinical data modeled as a hybrid**, not fully pivoted or fully EAV: a curated set of high-value attributes (age, sex, overall survival status/months, cancer stage) are pivoted into `dim_subject` for easy BI filtering; everything else stays in `fact_clinical_observation` as attribute/value pairs. Pivoting all ~90 possible TCGA clinical attributes into one wide dimension would create an extremely sparse table for little query benefit.
- **Gene linkage is via `gene_symbol`**, not a formal cross-reference table. ClinVar and cBioPortal both report gene symbols; Ensembl is the authority for `ensembl_gene_id`. Symbol-based joins are a **known limitation** — gene symbol aliasing is a real, well-documented genomics data-quality problem (the same gene can have multiple historical symbols) — flagged here for Phase 10's data quality framework to formally measure (e.g. what % of ClinVar/cBioPortal gene symbols fail to resolve to a `dim_gene` row).
- **Gold lives as Parquet in `data_lake/gold/` for now**, not a live PostgreSQL table. The DDL below is the authoritative schema — Postgres itself isn't containerized until Phase 16. `data_transformation/gold_builder.py` can optionally load into Postgres if `DATABASE_URL` is set, but the default path (Parquet) is what's actually exercised locally right now. This is stated plainly rather than implying a live warehouse exists before Phase 16 stands one up.

## ER diagram

```mermaid
erDiagram
    DIM_CHROMOSOME ||--o{ DIM_GENE : "located on"
    DIM_GENE ||--o{ FACT_VARIANT : "annotates"
    DIM_GENE ||--o{ FACT_EXPRESSION : "measured for"
    DIM_GENE ||--o{ FACT_MUTATION : "mutated in"
    DIM_TISSUE ||--o{ FACT_EXPRESSION : "measured in"
    DIM_TIME ||--o{ FACT_VARIANT : "last evaluated on"
    DIM_STUDY ||--o{ FACT_MUTATION : "observed in"
    DIM_STUDY ||--o{ FACT_CLINICAL_OBSERVATION : "belongs to"
    DIM_SUBJECT ||--o{ FACT_MUTATION : "carries"
    DIM_SUBJECT ||--o{ FACT_CLINICAL_OBSERVATION : "has"

    DIM_CHROMOSOME {
        int chromosome_key PK
        string chromosome
        string reference_build
    }
    DIM_GENE {
        int gene_key PK
        string ensembl_gene_id
        string gene_symbol
        int chromosome_key FK
        bigint start_position
        bigint end_position
        int strand
        string gene_biotype
    }
    DIM_TISSUE {
        int tissue_key PK
        string tissue_name
    }
    DIM_STUDY {
        int study_key PK
        string study_id
        string cancer_type
        string source_system
    }
    DIM_SUBJECT {
        int subject_key PK
        string subject_id
        string source_system
        string sex
        int age
        string os_status
        float os_months
        string cancer_stage
    }
    DIM_TIME {
        int date_key PK
        date full_date
        int year
        int month
        int day
    }
    FACT_VARIANT {
        int variant_key PK
        string variation_id
        int chromosome_key FK
        int gene_key FK
        bigint position_vcf
        string ref_allele_vcf
        string alt_allele_vcf
        string clinical_significance
        int clin_sig_simple
        string review_status
        int last_evaluated_date_key FK
    }
    FACT_EXPRESSION {
        int expression_key PK
        int gene_key FK
        int tissue_key FK
        float tpm_value
        string gtex_file_mode
    }
    FACT_MUTATION {
        int mutation_key PK
        int subject_key FK
        int study_key FK
        int gene_key FK
        string protein_change
        string mutation_type
    }
    FACT_CLINICAL_OBSERVATION {
        int observation_key PK
        int subject_key FK
        int study_key FK
        string clinical_attribute_id
        string value
    }
```

## Star schema (fact-centric view)

```mermaid
flowchart TB
    subgraph Dimensions
        DG[dim_gene]
        DC[dim_chromosome]
        DTI[dim_tissue]
        DS[dim_study]
        DSU[dim_subject]
        DT[dim_time]
    end
    subgraph Facts
        FV[fact_variant]
        FE[fact_expression]
        FM[fact_mutation]
        FCO[fact_clinical_observation]
    end
    DC --> DG
    DG --> FV
    DG --> FE
    DG --> FM
    DTI --> FE
    DT --> FV
    DS --> FM
    DS --> FCO
    DSU --> FM
    DSU --> FCO
```
