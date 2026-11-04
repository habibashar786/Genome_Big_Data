-- Additive v2 migration for an isolated review database only; never activated.
ALTER TABLE source_annotation_review.relationship
 ADD COLUMN relationship_context JSONB NOT NULL DEFAULT '{"scope":"legacy_unreviewed"}'::jsonb,
 ADD COLUMN identity_reasons TEXT NOT NULL DEFAULT 'legacy_unreviewed',
 ADD COLUMN reference_evidence JSONB;
ALTER TABLE source_annotation_review.relationship
 ADD CONSTRAINT context_object CHECK (jsonb_typeof(relationship_context)='object'),
 ADD CONSTRAINT evidence_object CHECK (reference_evidence IS NULL OR jsonb_typeof(reference_evidence)='object');

CREATE FUNCTION source_annotation_review.validate_context_run(selected_run TEXT)
RETURNS VOID LANGUAGE plpgsql AS $$
BEGIN
 PERFORM source_annotation_review.validate_capture(selected_run);
 IF EXISTS (
  SELECT 1 FROM source_annotation_review.relationship r
  JOIN source_annotation_review.variant_annotation a USING(run_id,variant_key)
  WHERE r.run_id=selected_run AND (
   r.relationship_context->>'scope' IS NULL
   OR a.provenance->>'record_shape' IS NULL
   OR NOT (
    (r.relationship_context->>'scope'=a.provenance->>'record_shape'
     AND r.relationship_context->>'component_ordinal' IS NULL
     AND r.relationship_context->>'component_variation_id' IS NULL
     AND r.relationship_context->>'component_allele_id' IS NULL)
    OR
    (a.provenance->>'record_shape' IN ('ClassifiedRecord/Haplotype','IncludedRecord/Haplotype')
     AND r.relationship_context->>'scope'=(a.provenance->>'record_shape')||'/SimpleAllele'
     AND EXISTS (
      SELECT 1 FROM jsonb_array_elements(a.provenance->'components') c
      WHERE c->>'component_ordinal'=r.relationship_context->>'component_ordinal'
       AND (c->>'component_ordinal') ~ '^[1-9][0-9]*$'
       AND c->>'component_variation_id' IS NOT NULL AND c->>'component_allele_id' IS NOT NULL
       AND c->>'component_variation_id'=r.relationship_context->>'component_variation_id'
       AND c->>'component_allele_id'=r.relationship_context->>'component_allele_id'))
   )
   OR r.relationship_context->>'scope'='legacy_unreviewed'
   OR r.identity_reasons='legacy_unreviewed'
   OR (r.identity_status='identified' AND r.identity_reasons<>'')
   OR (r.identity_status IN ('conflict','missing') AND r.identity_reasons='')
   OR (r.identity_status<>'missing' AND r.reference_evidence IS NULL)
   OR (r.identity_status='missing' AND r.reference_evidence IS NOT NULL)
   OR (r.identity_status='identified' AND
       ((r.reference_evidence ? 'GeneID' AND r.reference_evidence->>'GeneID' IS DISTINCT FROM r.raw_attributes->>'GeneID')
        OR r.reference_evidence->>'Symbol' IS DISTINCT FROM r.raw_attributes->>'Symbol'
        OR r.exact_entity_id IS DISTINCT FROM r.raw_attributes->>'GeneID'))
  )
 ) THEN RAISE EXCEPTION 'Relationship context or identity evidence mismatch'; END IF;
END;
$$;
