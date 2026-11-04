"""Retirement chronology and local GRCh38 locus review; no inferred gene links."""
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pandas as pd

from data_quality import checks
from data_quality.models import DataQualityReport


def main():
    root = Path.cwd()
    output = root/'.tools/replacement-compatibility-20261031-v2'
    output.mkdir(exist_ok=False)
    prior = root/'.tools/identity-423-20261031/remaining_adjudication.csv'
    source = pd.read_csv(prior, dtype=str).fillna('')
    source = source[source.disposition.eq('explicit_history_replacement_requires_chronology_review')]
    assert len(source) == 191
    annotations_path = root/'.tools/population-shapes-20261024/annotations.parquet'
    annotations = pd.read_parquet(annotations_path).set_index('variant_key')
    gold = root/'.tools/identity-followup-20261031/gene_link_candidate'
    genes = pd.read_parquet(gold/'dim_gene.parquet').set_index('ensembl_gene_id')
    chromosomes = pd.read_parquet(gold/'dim_chromosome.parquet')
    chrom = chromosomes.set_index('chromosome_key')['chromosome'].astype(str).to_dict()
    audit = pd.read_parquet(gold/'variant_gene_audit.parquet')
    pending = audit[audit.decision.ne('approved')]
    rows = []
    for r in source.itertuples():
        key = int(r.variant_key)
        annotation = annotations.loc[key]
        provenance = json.loads(annotation.provenance)
        updated = provenance.get('updated', '')
        retired = f'{r.history_date[:4]}-{r.history_date[4:6]}-{r.history_date[6:8]}'
        chronology = 'source_updated_before_retirement' if updated and updated < retired else 'source_updated_on_or_after_retirement' if updated else 'source_update_unknown'
        targets = [t for t in r.replacement_local_targets.split('|') if t]
        evidence = []
        for target in targets:
            gene = genes.loc[target]
            matches = []
            for loc in provenance.get('grch38_locations', []):
                if loc.get('Chr') != chrom[gene.chromosome_key]:
                    continue
                for kind, left, right in [('exact', 'start', 'stop'), ('inner', 'innerStart', 'innerStop'), ('outer', 'outerStart', 'outerStop')]:
                    if str(loc.get(left, '')).isdigit() and str(loc.get(right, '')).isdigit():
                        lo, hi = int(loc[left]), int(loc[right])
                        if lo > 0 and hi >= lo:
                            overlaps = lo <= int(gene.end_position) and hi >= int(gene.start_position)
                            matches.append({'bound_kind': kind, 'overlap': overlaps, 'variant_start': lo, 'variant_stop': hi})
            evidence.append({'ensembl_id': target, 'gene_start': int(gene.start_position), 'gene_stop': int(gene.end_position), 'chromosome': chrom[gene.chromosome_key], 'location_comparisons': matches})
        overlap = any(m['overlap'] for e in evidence for m in e['location_comparisons'])
        token_match = bool(((pending.variant_key == key) & pending.source_identifier.eq(r.source_symbol)).any())
        rows.append({'variant_key': key, 'variation_id': str(annotation.variation_id), 'accession': annotation.accession, 'version': annotation.version,
                     'old_geneid': r.source_geneid, 'source_symbol': r.source_symbol, 'replacement_geneid': r.history_replacement,
                     'retirement_date': retired, 'source_updated': updated, 'xml_retrieved': provenance.get('retrieved_utc'),
                     'chronology': chronology, 'local_target_count': len(targets), 'any_recorded_bound_overlap': overlap,
                     'locus_evidence': json.dumps(evidence), 'matches_pending_gene_token': token_match,
                     'disposition': 'historical_redirect_context_only; no_pending_gene_token' if not token_match else 'requires_further_mapping_review',
                     'gene_link_applied': False, 'scientific_approval': False})
    frame = pd.DataFrame(rows)
    frame.to_csv(output/'replacement_locus_review.csv', index=False)
    retained = root/'.tools/airflow-fresh-20261023-v8/runs/94f1d592a7787780/data_lake'
    with patch.object(checks, 'settings', SimpleNamespace(gold_root=gold, silver_root=retained/'silver')):
        report = DataQualityReport(checks=checks.run_all_checks())
    (output/'quality_report.json').write_text(report.model_dump_json(indent=2))
    paths = [prior, annotations_path, gold/'dim_gene.parquet', gold/'variant_gene_audit.parquet', root/'.tools/identity-followup-20261031/reference_receipt.json']
    summary = {'relationship_entries': len(frame), 'variants': int(frame.variant_key.nunique()), 'distinct_old_ids': int(frame.old_geneid.nunique()),
               'chronology_counts': frame.chronology.value_counts().to_dict(), 'entries_with_local_targets': int(frame.local_target_count.gt(0).sum()),
               'entries_with_recorded_bound_overlap': int(frame.any_recorded_bound_overlap.sum()),
               'entries_matching_pending_gene_token': int(frame.matches_pending_gene_token.sum()), 'new_gene_links': 0,
               'quality_status': report.overall_status, 'quality_counts': {s: sum(c.status == s for c in report.checks) for s in ['pass', 'warn', 'fail']},
               'input_sha256': {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
               'limitation': 'Source updated date does not date each annotation. Bound overlap is geometric context, not identity/effect proof. Current replacement/reference chronology remains explicit.'}
    (output/'summary.json').write_text(json.dumps(summary, indent=2))
    print(json.dumps({k:v for k,v in summary.items() if k != 'input_sha256'}, indent=2))


if __name__ == '__main__':
    main()
