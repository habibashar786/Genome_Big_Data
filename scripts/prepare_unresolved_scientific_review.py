"""Prepare unsigned, evidence-bound review queues for the retained unresolved variants."""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from data_transformation.gene_reconciliation import bridge_coverage


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare(replay: Path, context: Path, packet: Path, output: Path):
    replay, context, packet, output = [p.resolve() for p in (replay, context, packet, output)]
    for source in (replay, context, packet.parent):
        if output == source or output.is_relative_to(source) or source.is_relative_to(output):
            raise ValueError('Output must be separate from retained evidence')
    sealed = json.loads(packet.read_text())
    inputs = [packet, replay/'summary.json', replay/'pending_gene_tokens.csv']
    for name, digest in sealed['artifact_sha256'].items():
        path = context/name
        if sha(path) != digest:
            raise ValueError(f'Sealed context hash mismatch: {name}')
        inputs.append(path)
    locus = context/'multi_locus_investigation.json'
    if sha(locus) != sealed['multi_locus_artifact_sha256']:
        raise ValueError('Multi-locus evidence hash mismatch')
    inputs.append(locus)
    read = lambda name: pd.read_parquet(replay/'gold'/f'{name}.parquet')
    names = ['fact_variant', 'bridge_variant_gene', 'variant_gene_audit', 'dim_gene',
             'variant_description_review', 'variant_entity_annotation', 'variant_structural_effect_review']
    inputs.extend(replay/'gold'/f'{name}.parquet' for name in names)
    before = {str(path): sha(path) for path in inputs}
    fact, bridge, audit, genes, descriptions, entities, effects = map(read, names)
    complete = bridge_coverage(fact, bridge, audit, genes)
    pending = pd.read_csv(replay/'pending_gene_tokens.csv', dtype={'variation_id': str})
    unresolved = fact[fact.variant_key.isin(complete.index[~complete])].copy()
    if set(unresolved.variant_key) != set(pending.variant_key):
        raise ValueError('Pending queue differs from current bridge coverage')
    annotations = pd.read_parquet(context/'annotations.parquet')
    annotations['variation_id'] = annotations.variation_id.astype(str)
    fact['variation_id'] = fact.variation_id.astype(str)
    if not annotations.variation_id.is_unique or not annotations.variant_key.is_unique or not fact.variation_id.is_unique:
        raise ValueError('Population identity is not unique')
    joined = fact[['variant_key', 'variation_id']].merge(annotations, on='variation_id', validate='one_to_one', suffixes=('', '_context'))
    if len(joined) != len(fact) or not joined.variant_key.eq(joined.variant_key_context).all():
        raise ValueError('Retained XML population/variant keys do not match replay')
    relationships = pd.read_parquet(context/'relationships.parquet')
    if not set(relationships.variant_key).issubset(set(fact.variant_key)) or relationships.duplicated(['variant_key', 'source_ordinal']).any():
        raise ValueError('Relationship identity or ordinal duplicate')
    counts = relationships.groupby('variant_key').size()
    if not annotations.variant_key.map(counts).fillna(0).eq(annotations.source_entry_count).all():
        raise ValueError('Source relationship accounting mismatch')
    for _, group in relationships.groupby('variant_key', sort=False):
        if sorted(group.source_ordinal.tolist()) != list(range(1, len(group)+1)):
            raise ValueError('Relationship ordinal gap')
    selected = relationships[relationships.variant_key.isin(unresolved.variant_key)].copy()
    raw = selected.raw_attributes.map(json.loads)
    selected['source'] = raw.map(lambda row: row.get('Source', ''))
    selected['relationship_type'] = raw.map(lambda row: row.get('RelationshipType', ''))
    selected['source_symbol'] = raw.map(lambda row: row.get('Symbol', ''))
    conventional = {'protein-coding', 'ncRNA', 'pseudo', 'tRNA', 'rRNA', 'snoRNA', 'snRNA', 'scRNA', 'miscRNA'}
    identified_gene = selected.identity_status.eq('identified') & selected.entity_type.isin(conventional)
    selected['identified_conventional_gene_context'] = identified_gene
    queue = unresolved.merge(pending[['variant_key', 'review_bucket']].drop_duplicates(), on='variant_key', validate='one_to_one')
    queue = queue.merge(annotations, on=['variant_key', 'variation_id'], validate='one_to_one')
    provenance = queue.provenance.map(json.loads)
    queue['record_shape'] = provenance.map(lambda row: row['record_shape'])
    queue['coordinate_status'] = provenance.map(lambda row: row['coordinate_status'])
    multilocus = {str(row['variation_id']) for row in json.loads(locus.read_text())['records']}
    queue.loc[queue.variation_id.isin(multilocus), 'coordinate_status'] = 'multiple_source_loci_review'
    queue['identified_conventional_gene_context_entries'] = queue.variant_key.map(selected[identified_gene].groupby('variant_key').size()).fillna(0).astype(int)
    queue['conflict_or_missing_identity_entries'] = queue.variant_key.map(selected[selected.identity_status.ne('identified')].groupby('variant_key').size()).fillna(0).astype(int)
    queue = queue.merge(effects[['variant_key', 'interval_status', 'technical_effect_finding', 'evidence_needed']], on='variant_key', how='left', validate='one_to_one')
    queue['recommended_disposition'] = queue.review_bucket.map({
        'descriptive_or_missing_gene_annotation': 'retain description/source-empty; review typed XML contexts; do not infer complete gene set',
        'non_gene_entity_applicability': 'retain typed entity context; no conventional-gene projection or effect assertion',
        'gene_identifier_or_target_unestablished': 'hold mapping pending authoritative stable-ID/target evidence',
        'identifier_or_chromosome_conflict': 'hold conflicting mapping; adjudicate chronology and every locus',
    })
    queue['reviewer'] = ''
    queue['decision'] = ''
    queue['rationale'] = ''
    queue['review_date'] = ''
    queue['independent_scientific_review'] = False
    output.mkdir(parents=True, exist_ok=False)
    queue.sort_values(['review_bucket', 'variant_key']).to_csv(output/'variant_decision_queue.csv', index=False)
    selected.to_parquet(output/'unresolved_relationship_evidence.parquet', index=False)
    vocabulary = selected.groupby(['source', 'relationship_type', 'entity_type', 'identity_status'], dropna=False).agg(entries=('variant_key', 'size'), variants=('variant_key', 'nunique')).reset_index()
    vocabulary.to_csv(output/'relationship_strata.csv', index=False)
    technical = queue[queue.review_bucket.isin(['gene_identifier_or_target_unestablished', 'identifier_or_chromosome_conflict'])]
    pending[pending.variant_key.isin(technical.variant_key)].to_csv(output/'technical_exception_tokens.csv', index=False)
    desc = descriptions[descriptions.variant_key.isin(queue.variant_key)]
    ent = entities[entities.variant_key.isin(queue.variant_key)]
    summary = {
        'prepared_utc': datetime.now(timezone.utc).isoformat(), 'scope': 'all legacy-unresolved variants; retained evidence only',
        'variants': len(fact), 'unresolved_variants': len(queue),
        'review_buckets': queue.review_bucket.value_counts().to_dict(),
        'description_token_counts': desc.description_class.value_counts().to_dict(),
        'entity_token_counts': ent.groupby(['entity_type', 'evidence_status']).size().to_dict(),
        'record_shapes': queue.record_shape.value_counts().to_dict(),
        'coordinate_states': queue.coordinate_status.value_counts().to_dict(),
        'structural_effect_findings': queue.technical_effect_finding.fillna('not_in_structural_review').value_counts().to_dict(),
        'source_empty_variants': int(queue.capture_status.eq('source_empty').sum()),
        'unresolved_relationship_entries': len(selected),
        'relationship_identity_states': selected.identity_status.value_counts().to_dict(),
        'variants_with_identified_conventional_gene_context': int(queue.identified_conventional_gene_context_entries.gt(0).sum()),
        'variants_with_conflict_or_missing_identity': int(queue.conflict_or_missing_identity_entries.gt(0).sum()),
        'context_by_legacy_bucket': queue.groupby('review_bucket').agg(
            variants=('variant_key', 'size'),
            source_empty=('capture_status', lambda s: int(s.eq('source_empty').sum())),
            with_gene_context=('identified_conventional_gene_context_entries', lambda s: int(s.gt(0).sum())),
            with_identity_issue=('conflict_or_missing_identity_entries', lambda s: int(s.gt(0).sum())),
        ).to_dict('index'),
        'scientific_approval': False, 'legacy_gate_blocked': True, 'quality_credit': False,
        'input_sha256': before,
    }
    summary['entity_token_counts'] = {' / '.join(key): int(value) for key, value in summary['entity_token_counts'].items()}
    if before != {str(path): sha(path) for path in inputs}:
        raise RuntimeError('Inputs changed during preparation')
    summary['inputs_unchanged'] = True
    (output/'review_summary.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
    (output/'artifact_sha256.json').write_text(json.dumps({p.name: sha(p) for p in output.iterdir() if p.is_file()}, indent=2), encoding='utf-8')
    return {key: value for key, value in summary.items() if key != 'input_sha256'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--replay', type=Path, required=True)
    parser.add_argument('--context', type=Path, required=True)
    parser.add_argument('--packet', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(prepare(args.replay, args.context, args.packet, args.output), indent=2))
