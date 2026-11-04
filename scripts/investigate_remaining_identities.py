"""Corroborate exact source IDs with a newly pinned NCBI reference; export gene-link candidates."""
import hashlib
import json
from pathlib import Path

import pandas as pd

from data_transformation.ncbi_reconciliation import GENE_TYPES


def main():
    root = Path.cwd()
    output = root/'.tools/identity-followup-20261031'
    receipt = json.loads((output/'reference_receipt.json').read_text())
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    if sha(output/'gene_info.gz') != receipt['sha256']:
        raise ValueError('Fresh NCBI hash mismatch')
    original_path = root/'.tools/identity-investigation-20261031/candidate_relationships.parquet'
    prior = json.loads((original_path.parent/'summary.json').read_text())
    if sha(original_path) != prior['candidate_sha256']:
        raise ValueError('Prior candidate hash mismatch')
    original_hash = sha(original_path)
    fresh = pd.read_csv(output/'gene_info.gz', sep='\t', dtype=str).fillna('')
    fresh = fresh[fresh['#tax_id'].eq('9606')]
    if not fresh.GeneID.is_unique:
        raise ValueError('Duplicate human GeneID')
    lookup = fresh.set_index('GeneID').to_dict('index')
    candidate = pd.read_parquet(original_path)
    pending = candidate[candidate.identity_status.ne('identified')]
    if pending.variant_key.nunique() != 461 or len(pending) != 582:
        raise ValueError('Unexpected remaining population')
    rows = []
    for index, row in pending.iterrows():
        raw = json.loads(row.raw_attributes)
        pinned = json.loads(row.reference_evidence) if row.reference_evidence else {}
        current = lookup.get(raw.get('GeneID', ''))
        reason = 'requires_identity_or_history_review'
        resolved = False
        if row.identity_reasons == 'symbol_conflict' and current:
            symbols = {current['Symbol'], *current['Synonyms'].split('|')}
            hgnc = {x[len('HGNC:'):] for x in current['dbXrefs'].split('|') if x.startswith('HGNC:HGNC:')}
            if (raw.get('Symbol') in symbols and raw.get('Symbol') not in ('', '-')
                    and (not raw.get('HGNC_ID') or raw['HGNC_ID'] in hgnc)
                    and current['chromosome'] == pinned.get('chromosome')
                    and current['type_of_gene'] == row.entity_type):
                resolved = True
                reason = 'exact_source_geneid_with_ncbi_symbol_corroboration'
                candidate.loc[index, ['identity_status', 'exact_entity_id', 'technical_identity_method']] = ['identified', raw['GeneID'], reason]
        rows.append({'variant_key': row.variant_key, 'source_ordinal': row.source_ordinal,
                     'source_geneid': raw.get('GeneID'), 'source_symbol': raw.get('Symbol'),
                     'prior_reason': row.identity_reasons, 'resolved_technically': resolved,
                     'disposition': reason, 'reference_sha256': receipt['sha256'],
                     'scientific_approval': False, 'quality_credit': False})
    audit = pd.DataFrame(rows)
    audit.to_csv(output/'remaining_identity_audit.csv', index=False)
    candidate.to_parquet(output/'candidate_relationships.parquet', index=False)
    # Candidate gene links retain exact source token and stable ID. They do not
    # grant coverage, replace annotations or assert effects from overlaps.
    gold = root/'.tools/reconciliation-rerun-20261031/gold'
    genes = pd.read_parquet(gold/'dim_gene.parquet')
    gene_lookup = genes.set_index('ensembl_gene_id').to_dict('index')
    fact = pd.read_parquet(gold/'fact_variant.parquet').set_index('variant_key')
    tokens = pd.read_csv(root/'.tools/reconciliation-rerun-20261031/pending_gene_tokens.csv')
    proposals = []
    raw_rows = candidate.raw_attributes.map(json.loads)
    symbol_index = {}
    for key, attrs in zip(candidate.variant_key, raw_rows):
        symbol_index.setdefault((key, attrs.get('Symbol')), set()).add(attrs.get('GeneID'))
    for row in tokens.itertuples():
        ids = symbol_index.get((row.variant_key, row.source_identifier), set())
        targets = set()
        for geneid in ids:
            record = lookup.get(geneid)
            if not record or record['type_of_gene'] not in GENE_TYPES:
                continue
            for xref in record['dbXrefs'].split('|'):
                if xref.startswith('Ensembl:'):
                    target = xref.split(':', 1)[1]
                    if target in gene_lookup and gene_lookup[target]['chromosome_key'] == fact.loc[row.variant_key, 'chromosome_key']:
                        targets.add(target)
        proposals.append({'variant_key': row.variant_key, 'source_identifier': row.source_identifier,
                          'source_geneids': '|'.join(sorted(ids)), 'same_chromosome_local_targets': '|'.join(sorted(targets)),
                          'unique_target_candidate': len(targets) == 1,
                          'disposition': 'candidate_requires_source_identity_and_consumer_review' if targets else 'no_exact_local_gene_target',
                          'quality_credit': False})
    proposals = pd.DataFrame(proposals)
    proposals.to_csv(output/'gene_link_candidates.csv', index=False)
    remaining = candidate[candidate.identity_status.ne('identified')]
    assert len(candidate) == 452968 and not candidate.quality_credit.any()
    assert candidate.effect_status.eq('unassessed').all()
    preserved = [c for c in candidate if c not in ('identity_status', 'exact_entity_id', 'technical_identity_method')]
    assert candidate[preserved].equals(pd.read_parquet(original_path)[preserved])
    assert sha(original_path) == original_hash
    summary = {'prior_affected_variants': 461, 'prior_issue_entries': 582,
               'new_technical_identity_resolutions': int(audit.resolved_technically.sum()),
               'remaining_issue_entries': len(remaining), 'remaining_affected_variants': int(remaining.variant_key.nunique()),
               'new_variants_with_all_identity_issues_resolved': 461-int(remaining.variant_key.nunique()),
               'remaining_reason_counts': remaining.identity_reasons.value_counts().to_dict(),
               'unique_target_candidate_tokens': int(proposals.unique_target_candidate.sum()),
               'variants_with_unique_target_candidate': int(proposals[proposals.unique_target_candidate].variant_key.nunique()),
               'gene_bridge_changes': 0, 'scientific_approval': False,
               'original_candidate_unchanged': True, 'source_reference': receipt,
               'prior_candidate_sha256': original_hash, 'candidate_sha256': sha(output/'candidate_relationships.parquet')}
    (output/'summary.json').write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
