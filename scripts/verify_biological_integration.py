"""Rehearse biological supplement consumers and rollback without touching live services."""
import argparse
import hashlib
import json
from pathlib import Path

from fastapi.testclient import TestClient
from api.config import api_settings
from api.context_review import snapshot
from api.main import app


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['gold', 'context', 'supplement', 'output']:
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--baseline', type=Path)
    args = parser.parse_args()
    for name in ['gold', 'context', 'supplement', 'output']:
        setattr(args, name, getattr(args, name).resolve())
    if args.output.exists():
        parser.error('Use a new output directory')
    args.output.mkdir(parents=True)
    old = {key: getattr(api_settings, key) for key in ['gold_root', 'context_review_dir', 'context_review_manifest_sha256',
        'context_review_locus_sha256', 'biological_evidence_dir', 'biological_evidence_manifest_sha256']}
    inputs = [args.gold/'fact_variant.parquet', args.context/'validation_summary.json', args.supplement/'manifest.json', Path('contracts/gene_reconciliation_policy.json')]
    before = {str(path): sha(path) for path in inputs}
    try:
        api_settings.gold_root = args.gold
        api_settings.context_review_dir = args.context
        api_settings.context_review_manifest_sha256 = sha(args.context/'validation_summary.json')
        api_settings.context_review_locus_sha256 = sha(args.context/'multi_locus_investigation.json')
        api_settings.biological_evidence_dir = args.supplement
        pin = sha(args.supplement/'manifest.json')
        api_settings.biological_evidence_manifest_sha256 = pin
        snapshot.cache_clear()
        with TestClient(app) as client:
            response = client.get('/api/v1/evidence/graph/1108')
            assert response.status_code == 200
            graph = response.json()
            assert graph['scientific_approval'] is False and graph['runtime_activation'] is False
            bio = graph['biological_evidence']
            assert bio['status'] == 'captured' and bio['frequencies'] and bio['pathways']
            assert any(node['kind'] == 'pathway' for node in graph['nodes'])
            assert any(node['kind'] == 'population_frequency' for node in graph['nodes'])
            assert all(row['allele'] == 'A' for row in bio['frequencies'])
            assert all(row['allele_number'] is not None or row['denominator_status'] == 'not_reported_by_endpoint' for row in bio['frequencies'])
            assert not any(issue['kind'] == 'missing_frequency' for issue in graph['issues'])
            (args.output/'graph-1108.json').write_text(json.dumps(graph, indent=2), encoding='utf-8')
            variants = client.get('/api/v1/variants/search?gene=AGL&limit=100').json()
            variant = next(row for row in variants['variants'] if row['variant_id'] == '1108')
            assert variant['population_frequencies'] == bio['frequencies']
            (args.output/'variants-agl.json').write_text(json.dumps(variants, indent=2), encoding='utf-8')
            api_settings.biological_evidence_manifest_sha256 = '0'*64
            rejected = client.get('/api/v1/evidence/graph/1108').json()
            assert rejected['biological_evidence']['status'] == 'failed_validation'
            assert not any(node['kind'] in ['pathway', 'population_frequency'] for node in rejected['nodes'])
            assert any(issue['kind'] == 'missing_frequency' for issue in rejected['issues'])
            api_settings.biological_evidence_dir = None
            disabled = client.get('/api/v1/evidence/graph/1108').json()
            assert disabled['biological_evidence']['status'] == 'not_configured'
            assert [node for node in graph['nodes'] if node['kind'] not in ['pathway', 'population_frequency']] == disabled['nodes']
            api_settings.biological_evidence_dir = args.supplement
            api_settings.biological_evidence_manifest_sha256 = pin
            assert client.get('/api/v1/evidence/graph/1108').json() == graph
            # Every source/provenance record must remain retrievable and unchanged.
            manifest = json.loads((args.supplement/'manifest.json').read_text())
            expansion_cases = {}
            if args.baseline:
                baseline = json.loads((args.baseline/'manifest.json').read_text())
                records = {vid: json.loads((args.supplement/(vid+'.json')).read_text()) for vid in manifest['variants']}
                added = [vid for vid, row in records.items() if vid not in baseline['variants'] and row['frequencies']]
                recovered = [vid for vid, row in records.items() if row.get('prior_source_failures') and row['frequencies']
                             and not any('_unavailable:' in issue for issue in row['issues'])]
                if not recovered:
                    recovered = [vid for vid, row in records.items() if row.get('prior_source_failures') and row.get('variant_key')
                                 and not any('_unavailable:' in issue for issue in row['issues'])]
                assert added, 'Expansion has no new matched population observations'
                for label, choices in [('new_variant', added), ('recovered_variant', recovered)]:
                    if not choices:
                        continue
                    vid = sorted(choices, key=int)[0]
                    response = client.get('/api/v1/evidence/graph/'+vid)
                    assert response.status_code == 200
                    case = response.json()
                    assert case['biological_evidence']['frequencies'] == records[vid]['frequencies']
                    assert case['scientific_approval'] is False and case['runtime_activation'] is False
                    if label == 'recovered_variant':
                        assert case['biological_evidence']['retry_comparison']['recovered_sources']
                    expansion_cases[label] = case
                (args.output/'expansion-cases.json').write_text(json.dumps(expansion_cases, indent=2), encoding='utf-8')
            for source in manifest['version_provenance']:
                assert sha(args.supplement/source['raw_file']) == source['sha256']
            for vid, item in manifest['variants'].items():
                assert sha(args.supplement/(vid+'.json')) == item['sha256']
                data = json.loads((args.supplement/(vid+'.json')).read_text())
                for source in data['sources']:
                    assert sha(args.supplement/source['raw_file']) == source['sha256']
    finally:
        for key, value in old.items():
            setattr(api_settings, key, value)
        snapshot.cache_clear()
    assert all(sha(Path(path)) == digest for path, digest in before.items())
    result = {'scientific_approval': False, 'runtime_activation': False,
              'checks': ['Exact-allele API/variant-table frequency parity', 'Pathway and population graph nodes',
                         'Bad pin hides only supplemental evidence', 'Disable preserves base evidence',
                         'Restore reproduces exact graph', 'All retained raw source hashes verified'],
              'input_sha256_unchanged': before, 'process_configuration_restored': True,
              'manifest_sha256': pin, 'variant_count': len(manifest['variants']),
              'example_frequency_rows': len(bio['frequencies']), 'example_pathways': len(bio['pathways'])}
    result['expansion_examples'] = {label: case['variation_id'] for label, case in expansion_cases.items()}
    (args.output/'integration.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
