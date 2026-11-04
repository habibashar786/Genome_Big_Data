-- DRAFT review schema only. Not wired into bootstrap, migrations or consumers.
-- Execute only inside an explicit BEGIN/ROLLBACK review transaction.
CREATE SCHEMA source_annotation_review;
CREATE TABLE source_annotation_review.run_manifest (
    run_id TEXT PRIMARY KEY,
    population_sha256 TEXT NOT NULL CHECK (population_sha256 ~ '^[a-f0-9]{64}$'),
    contract_sha256 TEXT NOT NULL CHECK (contract_sha256 ~ '^[a-f0-9]{64}$'),
    expected_variants INTEGER NOT NULL CHECK (expected_variants > 0)
);
CREATE TABLE source_annotation_review.variant_annotation (
    run_id TEXT NOT NULL REFERENCES source_annotation_review.run_manifest(run_id),
    variant_key BIGINT NOT NULL,
    variation_id TEXT NOT NULL CHECK (variation_id ~ '^[0-9]+$'),
    accession TEXT NOT NULL CHECK (accession ~ '^VCV[0-9]+$'),
    accession_version INTEGER NOT NULL CHECK (accession_version > 0),
    raw_xml_sha256 TEXT NOT NULL CHECK (raw_xml_sha256 ~ '^[a-f0-9]{64}$'),
    source_entry_count INTEGER NOT NULL CHECK (source_entry_count >= 0),
    capture_status TEXT NOT NULL CHECK (capture_status IN ('captured','source_empty','unsupported','conflict')),
    provenance JSONB NOT NULL CHECK (jsonb_typeof(provenance) = 'object'),
    PRIMARY KEY (run_id, variant_key), UNIQUE (run_id, variation_id),
    CHECK (capture_status <> 'source_empty' OR source_entry_count = 0)
);
CREATE TABLE source_annotation_review.relationship (
    run_id TEXT NOT NULL,
    variant_key BIGINT NOT NULL,
    source_ordinal INTEGER NOT NULL CHECK (source_ordinal > 0),
    raw_attributes JSONB NOT NULL CHECK (jsonb_typeof(raw_attributes) = 'object'),
    identity_status TEXT NOT NULL CHECK (identity_status IN ('unreviewed','identified','conflict','unsupported','missing')),
    entity_type TEXT,
    exact_entity_id TEXT,
    reference_sha256 TEXT CHECK (reference_sha256 ~ '^[a-f0-9]{64}$'),
    effect_status TEXT NOT NULL DEFAULT 'unassessed' CHECK (effect_status = 'unassessed'),
    quality_credit BOOLEAN NOT NULL DEFAULT FALSE CHECK (quality_credit = FALSE),
    PRIMARY KEY (run_id, variant_key, source_ordinal),
    FOREIGN KEY (run_id, variant_key) REFERENCES source_annotation_review.variant_annotation(run_id, variant_key),
    CHECK (identity_status <> 'identified' OR
           (NULLIF(exact_entity_id,'') IS NOT NULL AND NULLIF(entity_type,'') IS NOT NULL AND reference_sha256 IS NOT NULL))
);
-- Explicit validation boundary: row checks cannot enforce cross-table counts.
-- Reject partial imports before publishing any reader-visible manifest.
CREATE FUNCTION source_annotation_review.validate_capture(selected_run TEXT)
RETURNS VOID LANGUAGE plpgsql AS $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM source_annotation_review.run_manifest WHERE run_id=selected_run) THEN
        RAISE EXCEPTION 'Unknown run';
    END IF;
    IF (SELECT count(*) FROM source_annotation_review.variant_annotation WHERE run_id=selected_run)
       <> (SELECT expected_variants FROM source_annotation_review.run_manifest WHERE run_id=selected_run) THEN
        RAISE EXCEPTION 'Variant population count mismatch';
    END IF;
    IF EXISTS (
        SELECT 1 FROM source_annotation_review.variant_annotation a
        LEFT JOIN source_annotation_review.relationship r USING(run_id,variant_key)
        WHERE a.run_id=selected_run GROUP BY a.run_id,a.variant_key,a.source_entry_count
        HAVING count(r.source_ordinal) <> a.source_entry_count
            OR (count(r.source_ordinal)>0 AND (min(r.source_ordinal)<>1 OR max(r.source_ordinal)<>a.source_entry_count))
    ) THEN RAISE EXCEPTION 'Relationship count or ordinal mismatch'; END IF;
END;
$$;
-- This staging check proves cardinality only, not identity/source acceptance.
-- Expected-ID set/hash validation, provenance and biological review remain
-- mandatory application-level gates before any future publishing operation.
