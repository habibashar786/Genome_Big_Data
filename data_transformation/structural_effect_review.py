"""Reported-interval geometry review; no functional, dosage or clinical assertions."""
from __future__ import annotations

VERSION='structural-effect-review-v1'


def finding(kind,status,genes,contained):
    if status!='overlap_review_only':return 'outside_bounded_interval_scope'
    if genes==0:return 'no_gene_overlap_recorded'
    if kind=='deletion':return 'deletion_gene_span_geometry_only' if contained else 'deletion_partial_overlap_geometry_only'
    if kind in ('duplication','copy number gain'):return 'copy_gain_overlap_geometry_only'
    if kind=='copy number loss':return 'copy_loss_overlap_geometry_only'
    if kind=='inversion':return 'inversion_overlap_effect_unresolved'
    if kind=='indel':return 'complex_indel_overlap_effect_unresolved'
    return 'structural_mechanism_unestablished'


def evidence_needed(kind,status):
    if status!='overlap_review_only':return 'Review source coordinates and applicability outside the bounded structural interval scope'
    if kind in ('duplication','copy number gain'):return 'Copy state, insertion/orientation, endpoint resolution, transcripts and dosage evidence'
    if kind=='inversion':return 'Breakpoint sequence, transcript and regulatory-effect evidence'
    return 'Copy state where relevant, endpoint/callability, transcript/exon and dosage or non-gene functional evidence'


def build_effect_review(fact,genes,source,candidates,structural,decision_date):
    if len(fact)!=len(source) or fact.variation_id.astype(str).tolist()!=source.variation_id.astype(str).tolist():
        raise ValueError('Structural effect source identity mismatch')
    if not structural.variant_key.is_unique or not set(structural.variant_key).issubset(set(fact.variant_key)):
        raise ValueError('Structural effect variant coverage mismatch')
    if candidates.duplicated(['variant_key','gene_key']).any():raise ValueError('Duplicate structural candidates')
    merged=candidates.merge(structural[['variant_key','source_start','source_stop','status']],on='variant_key',validate='many_to_one')
    merged=merged.merge(genes[['gene_key','start_position','end_position','chromosome_key']],on='gene_key',validate='many_to_one')
    if len(merged)!=len(candidates) or not merged.status.eq('overlap_review_only').all():
        raise ValueError('Invalid structural candidate scope or foreign key')
    if not merged.chromosome_key.eq(merged.variant_key.map(fact.set_index('variant_key').chromosome_key)).all():
        raise ValueError('Structural candidate chromosome mismatch')
    if not (merged.start_position.le(merged.source_stop)&merged.end_position.ge(merged.source_start)).all():
        raise ValueError('Structural candidate interval does not overlap')
    common={'effect_review_policy_version':VERSION,'reviewer':'Codex automated geometry and scope review',
        'decision_date':decision_date,'functional_effect_established':False,'independent_scientific_review':False,'quality_credit':False}
    geometry=candidates[['variant_key','gene_key','reference_version']].copy()
    geometry['gene_fully_spanned']=(merged.source_start.le(merged.start_position)&merged.source_stop.ge(merged.end_position)).to_numpy()
    geometry['left_endpoint_within_gene']=(merged.source_start.ge(merged.start_position)&merged.source_start.le(merged.end_position)).to_numpy()
    geometry['right_endpoint_within_gene']=(merged.source_stop.ge(merged.start_position)&merged.source_stop.le(merged.end_position)).to_numpy()
    geometry['relationship']='reported_interval_geometry_only; exact_breakpoints_unestablished'
    for key,value in common.items():geometry[key]=value
    review=structural[['variant_key','source_variant_type','status','overlap_gene_count','reference_version']].copy()
    review=review.rename(columns={'status':'interval_status','overlap_gene_count':'candidate_gene_count'})
    for column in ('gene_fully_spanned','left_endpoint_within_gene','right_endpoint_within_gene'):
        review[column+'_count']=review.variant_key.map(geometry.groupby('variant_key')[column].sum()).fillna(0).astype(int)
    endpoint=geometry[geometry.left_endpoint_within_gene|geometry.right_endpoint_within_gene].groupby('variant_key').size()
    review['endpoint_gene_count']=review.variant_key.map(endpoint).fillna(0).astype(int)
    review['partial_gene_overlap_count']=review.candidate_gene_count-review.gene_fully_spanned_count
    review['technical_effect_finding']=[finding(r.source_variant_type,r.interval_status,r.candidate_gene_count,r.gene_fully_spanned_count) for r in review.itertuples()]
    review['evidence_needed']=[evidence_needed(r.source_variant_type,r.interval_status) for r in review.itertuples()]
    review['review_workstream']='other_structural_evidence'
    review.loc[review.gene_fully_spanned_count.gt(0),'review_workstream']='gene_span_and_dosage_evidence'
    review.loc[review.endpoint_gene_count.gt(0),'review_workstream']='endpoint_and_transcript_evidence'
    review.loc[review.interval_status.ne('overlap_review_only'),'review_workstream']='interval_scope_and_source_evidence'
    for key,value in common.items():review[key]=value
    return geometry,review


def validate_effect_review(fact,genes,source,candidates,structural,geometry,review):
    if not review.variant_key.is_unique or set(review.variant_key)!=set(structural.variant_key):
        raise ValueError('Structural effect review coverage mismatch')
    if geometry.duplicated(['variant_key','gene_key']).any() or set(map(tuple,geometry[['variant_key','gene_key']].to_numpy()))!=set(map(tuple,candidates[['variant_key','gene_key']].to_numpy())):
        raise ValueError('Structural geometry relationship coverage mismatch')
    for frame in (geometry,review):
        if frame.functional_effect_established.any() or frame.quality_credit.any() or frame.independent_scientific_review.any() or not frame.effect_review_policy_version.eq(VERSION).all():
            raise ValueError('Unapproved structural effect or review credit')
    expected_geometry,expected_review=build_effect_review(fact,genes,source,candidates,structural,review.decision_date.iloc[0] if len(review) else '')
    for actual,expected,keys,columns in [
        (geometry,expected_geometry,['variant_key','gene_key'],['gene_fully_spanned','left_endpoint_within_gene','right_endpoint_within_gene','reference_version','relationship']),
        (review,expected_review,['variant_key'],['source_variant_type','interval_status','candidate_gene_count','gene_fully_spanned_count','partial_gene_overlap_count','endpoint_gene_count','left_endpoint_within_gene_count','right_endpoint_within_gene_count','technical_effect_finding','evidence_needed','review_workstream','reference_version'])]:
        left=actual.sort_values(keys).reset_index(drop=True)
        right=expected.sort_values(keys).reset_index(drop=True)
        if not left[columns].equals(right[columns]):raise ValueError('Structural geometry or findings inconsistent with retained source evidence')
