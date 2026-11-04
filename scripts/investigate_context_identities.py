"""Isolated technical identity corrections; no bridge/effect/gate activation."""
import hashlib
import json
from pathlib import Path

import pandas as pd

from data_transformation.gene_reconciliation import load_reference


def main():
    root = Path.cwd()
    original = root/'.tools/scientific-review-20261031/unresolved_relationship_evidence.parquet'
    prior = root/'.tools/population-shapes-20261024'
    reference = root/'.tools/airflow-fresh-20261023-v8/runs/94f1d592a7787780/data_lake/bronze/hgnc_reference'
    output = root/'.tools/identity-investigation-20261031'
    history_dir = root/'.tools/population-shapes-history-20261024'
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    inputs = [original, prior/'identity_investigation.csv', reference/'hgnc_complete_set.tsv', reference/'manifest.json', history_dir/'gene_history.gz', history_dir/'history_review.json']
    before = {str(p.relative_to(root)): sha(p) for p in inputs}
    old_manifest = json.loads((root/'.tools/scientific-review-20261031/artifact_sha256.json').read_text())
    if sha(original) != old_manifest[original.name]:
        raise ValueError('Relationship artifact hash mismatch')
    hgnc, manifest = load_reference(reference)
    hgnc = hgnc[hgnc.status.eq('Approved')]
    history_manifest = json.loads((history_dir/'history_review.json').read_text())
    if sha(history_dir/'gene_history.gz') != history_manifest['compressed_sha256']:
        raise ValueError('NCBI history hash mismatch')
    history = pd.read_csv(history_dir/'gene_history.gz', sep='\t', dtype=str).fillna('')
    history = history[history['#tax_id'].eq('9606')]
    relationships = pd.read_parquet(original)
    pending = relationships[relationships.identity_status.ne('identified')].copy()
    if pending.variant_key.nunique() != 802 or len(pending) != 1242:
        raise ValueError('Unexpected issue population')
    rows = []
    candidate = relationships.copy()
    candidate['technical_identity_method'] = 'retained_original_state'
    for index, row in pending.iterrows():
        raw = json.loads(row.raw_attributes)
        current = json.loads(row.reference_evidence) if row.reference_evidence else {}
        geneid = raw.get('GeneID', '')
        matches = hgnc[hgnc.entrez_id.eq(geneid)]
        method = 'unresolved_requires_review'
        target = None
        if row.identity_reasons == 'symbol_conflict' and len(matches) == 1:
            record = matches.iloc[0]
            ncbi_hgnc = {x[len('HGNC:'):] for x in current.get('dbXrefs', '').split('|') if x.startswith('HGNC:HGNC:')}
            symbols = {record.symbol, *record.prev_symbol.split('|')}
            if (raw.get('HGNC_ID') == record.hgnc_id and ncbi_hgnc == {record.hgnc_id}
                    and raw.get('Symbol') in symbols and raw.get('Symbol')
                    and current.get('#tax_id') == '9606'):
                method = 'exact_geneid_hgnc_current_or_previous_symbol'
                target = geneid
                candidate.loc[index, ['identity_status', 'exact_entity_id', 'technical_identity_method']] = ['identified', target, method]
        history_rows = history[history.Discontinued_GeneID.eq(geneid)] if row.identity_status == 'missing' else history.iloc[:0]
        history_status = 'not_applicable'
        replacements = []
        if row.identity_status == 'missing':
            replacements = sorted(set(history_rows.GeneID) - {'-'})
            history_status = 'replacement_candidate_not_applied' if replacements else 'discontinued_without_replacement' if len(history_rows) else 'not_found_in_pinned_history'
        rows.append({'variant_key': row.variant_key, 'source_ordinal': row.source_ordinal,
                     'source_geneid': geneid, 'source_symbol': raw.get('Symbol'),
                     'original_status': row.identity_status, 'original_reasons': row.identity_reasons,
                     'technical_method': method, 'resolved_entity_id': target,
                     'history_status': history_status, 'replacement_candidates': '|'.join(replacements),
                     'reference_sha256': manifest['sha256'], 'scientific_approval': False,
                     'quality_credit': False})
    audit = pd.DataFrame(rows)
    remaining = candidate[candidate.identity_status.ne('identified')]
    original_columns = [c for c in relationships if c not in ('identity_status', 'exact_entity_id')]
    assert candidate[original_columns].equals(relationships[original_columns])
    assert len(candidate) == len(relationships) and not candidate.quality_credit.any()
    assert candidate.effect_status.eq('unassessed').all()
    assert before == {str(p.relative_to(root)): sha(p) for p in inputs}
    output.mkdir(exist_ok=False)
    audit.to_csv(output/'identity_adjudication.csv', index=False)
    candidate.to_parquet(output/'candidate_relationships.parquet', index=False)
    summary = {'original_affected_variants': 802, 'original_issue_entries': len(pending),
               'technically_resolved_entries': int(audit.resolved_entity_id.notna().sum()),
               'remaining_issue_entries': len(remaining), 'remaining_affected_variants': int(remaining.variant_key.nunique()),
               'variants_with_all_identity_issues_resolved': 802-int(remaining.variant_key.nunique()),
               'methods': audit.technical_method.value_counts().to_dict(),
               'history_entry_states': audit.history_status.value_counts().to_dict(),
               'scientific_approval': False, 'gene_bridge_changes': 0, 'legacy_gate_changed': False,
               'inputs_unchanged': True, 'input_sha256': before,
               'candidate_sha256': sha(output/'candidate_relationships.parquet')}
    (output/'summary.json').write_text(json.dumps(summary, indent=2))
    print(json.dumps({k: v for k, v in summary.items() if k != 'input_sha256'}, indent=2))


if __name__ == '__main__':
    main()
