"""Compare immutable biological snapshots without granting scientific acceptance."""
import argparse
import hashlib
import json
from pathlib import Path
from data_ingestion.biological_evidence import variant_key


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_snapshot(root):
    manifest = json.loads((root/'manifest.json').read_text())
    assert manifest['scientific_approval'] is False and manifest['runtime_activation'] is False
    records = {}
    for vid, item in manifest['variants'].items():
        assert vid.isdigit()
        path = root/(vid+'.json')
        assert sha(path) == item['sha256']
        record = json.loads(path.read_text())
        assert record['variation_id'] == vid and record['scientific_approval'] is False and record['runtime_activation'] is False
        for source in record['sources']:
            path = (root/source['raw_file']).resolve()
            assert path.is_relative_to(root.resolve()) and sha(path) == source['sha256']
        records[vid] = record
    for source in manifest['version_provenance']:
        assert sha(root/source['raw_file']) == source['sha256']
    if manifest.get('attempts_sha256'):
        assert sha(root/'attempts.json') == manifest['attempts_sha256']
    return manifest, records


def failures(record):
    return {name for name in ['ensembl', 'reactome'] if any(issue.startswith(name+'_unavailable:') for issue in record['issues'])}


def totals(records):
    values = records.values()
    return {'variants': len(records), 'variants_with_frequencies': sum(bool(r['frequencies']) for r in values),
            'frequency_observations': sum(len(r['frequencies']) for r in values),
            'variants_with_pathways': sum(bool(r['pathways']) for r in values),
            'pathway_memberships': sum(len(r['pathways']) for r in values),
            'variants_with_source_failures': sum(bool(failures(r)) for r in values)}


def frequency_values(record):
    return [{k: v for k, v in row.items() if k != 'provenance'} for row in record['frequencies']]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--candidate', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a new output directory')
    old_manifest, old = read_snapshot(args.baseline)
    new_manifest, new = read_snapshot(args.candidate)
    assert set(old).issubset(new)
    assert old_manifest['gold_sha256'] == new_manifest['gold_sha256']
    assert old_manifest['context_manifest_sha256'] == new_manifest['context_manifest_sha256']
    rows = []
    for vid, before in old.items():
        after = new[vid]
        key_state = 'unchanged'
        if before['variant_key'] != after['variant_key']:
            key = before['variant_key']
            legacy_row = {'chromosome': key['chromosome'], 'position': key['position'],
                          'reference_allele': key['reference'], 'alternate_allele': key['alternate']} if key else {}
            assert variant_key(legacy_row) is None and after['variant_key'] is None
            assert not before['frequencies'] and not after['frequencies']
            key_state = 'invalid_source_key_withdrawn'
        rows.append({'variation_id': vid, 'prior_failed_sources': sorted(failures(before)),
                     'variant_key_state': key_state,
                     'previous_variant_key': before['variant_key'] if key_state != 'unchanged' else None,
                     'recovered_sources': sorted(failures(before)-failures(after)),
                     'still_failed_sources': sorted(failures(before) & failures(after)),
                     'new_failed_sources': sorted(failures(after)-failures(before)),
                     'frequency_rows_before': len(before['frequencies']), 'frequency_rows_after': len(after['frequencies']),
                     'frequency_values_changed': frequency_values(before) != frequency_values(after),
                     'prior_observations_preserved': all(item in frequency_values(after) for item in frequency_values(before))})
    result = {'scientific_approval': False, 'runtime_activation': False,
              'baseline_manifest_sha256': sha(args.baseline/'manifest.json'),
              'candidate_manifest_sha256': sha(args.candidate/'manifest.json'),
              'baseline': totals(old), 'expanded': totals(new),
              'new_variants': len(set(new)-set(old)),
              'prior_failure_variants_with_recovery': sum(bool(row['recovered_sources']) for row in rows),
              'prior_failure_variants_fully_recovered': sum(bool(row['prior_failed_sources']) and not row['still_failed_sources'] and not row['new_failed_sources'] for row in rows),
              'prior_successful_observations_preserved': all(row['prior_observations_preserved'] for row in rows),
              'release_comparison': {'baseline_ensembl': old_manifest['ensembl_release'], 'candidate_ensembl': new_manifest['ensembl_release'],
                                     'baseline_reactome': old_manifest['reactome_release'], 'candidate_reactome': new_manifest['reactome_release']}}
    args.output.mkdir(parents=True)
    (args.output/'comparison.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    (args.output/'record_comparison.json').write_text(json.dumps(rows, indent=2), encoding='utf-8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
