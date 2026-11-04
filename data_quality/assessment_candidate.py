"""Research-review accounting gates. Independent of the active release gate."""
import pandas as pd


def assess(annotations, relationships, fact, complete):
    errors = []
    if not annotations.variant_key.is_unique or not fact.variant_key.is_unique:
        errors.append('duplicate variant identity')
    if set(annotations.variant_key) != set(fact.variant_key):
        errors.append('variant population mismatch')
    if relationships.duplicated(['variant_key', 'source_ordinal']).any():
        errors.append('duplicate relationship ordinal')
    if not set(relationships.variant_key).issubset(set(annotations.variant_key)):
        errors.append('unexpected relationship variant')
    counts = relationships.groupby('variant_key').size()
    if not annotations.variant_key.map(counts).fillna(0).eq(annotations.source_entry_count).all():
        errors.append('relationship accounting mismatch')
    for _, group in relationships.groupby('variant_key', sort=False):
        if sorted(group.source_ordinal.tolist()) != list(range(1, len(group)+1)):
            errors.append('noncontiguous ordinals')
            break
    if not annotations.capture_status.isin(['captured', 'source_empty']).all():
        errors.append('unsupported capture state')
    if not annotations.capture_status.eq('source_empty').eq(annotations.source_entry_count.eq(0)).all():
        errors.append('source-empty state mismatch')
    if set(complete.index) != set(fact.variant_key):
        errors.append('gene coverage population mismatch')
    if not relationships.identity_status.isin(['identified', 'conflict', 'missing', 'unreviewed', 'unsupported']).all():
        errors.append('unknown identity state')
    if not complete.index.is_unique or complete.isna().any() or not complete.isin([True, False]).all():
        errors.append('invalid gene coverage states')
    quarantine = relationships.identity_status.ne('identified')
    unresolved = int((~complete).sum())
    percent = 100 * unresolved / len(fact) if len(fact) else None
    if not len(fact):
        errors.append('empty population')
    return {
        'population': len(fact), 'relationships': len(relationships),
        'source_accounting': {'status': 'fail' if errors else 'pass', 'errors': errors},
        'review_output': {'status': 'blocked' if errors else 'candidate_ready', 'scope': 'research review only; unresolved records visible'},
        'accepted_identity': {'status': 'blocked' if quarantine.any() or errors else 'technical_pass',
                              'accepted_entries': int((~quarantine).sum()), 'quarantined_entries': int(quarantine.sum()),
                              'affected_variants': int(relationships.loc[quarantine, 'variant_key'].nunique())},
        'legacy_gene_gate': {'status': 'fail' if errors or percent is None or percent > 5 else 'warn' if percent > 1 else 'pass',
                             'unresolved': unresolved, 'denominator': len(fact), 'percent': percent, 'threshold': 5},
        'release_alignment': {'status': 'pending', 'reason': 'source/reference chronology requires independent adjudication'},
        'structural_effects': {'status': 'pending', 'reason': 'geometry and source context do not establish functional effects'},
        'scientific_review': {'status': 'pending_reviewer', 'reviewer': None},
        'consumer_acceptance': {'review_display_export': 'pending_scientific_review',
                                'gene_analytics': 'not_authorized', 'model_inputs': 'not_authorized'},
        'scientific_approval': False, 'activation': False, 'overall_release': 'blocked',
    }
