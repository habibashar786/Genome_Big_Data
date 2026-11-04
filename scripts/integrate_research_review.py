"""Isolated API/export rehearsal against a staged full-population candidate."""
import argparse
import hashlib
import json
from pathlib import Path
from shutil import copyfile

import pandas as pd
from fastapi.testclient import TestClient

from api.config import api_settings
from api.context_review import snapshot
from api.main import app


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    require(not args.stage.exists() and not args.output.exists(), 'Use new stage and output directories')
    source = Path('.tools/population-shapes-20261024')
    candidate = Path('.tools/identity-423-20261031/candidate_relationships.parquet')
    contract = Path('contracts/source_annotation_review_candidate.json')
    packet = json.loads(Path('docs/project_management/evidence/population_shapes_20261024/scientific_evidence_packet.json').read_text())
    for name in ('annotations.parquet', 'relationships.parquet'):
        require(sha(source/name) == packet['artifact_sha256'][name], 'Source pin mismatch')
    require(sha(candidate) == json.loads((candidate.parent/'summary.json').read_text())['candidate_sha256'], 'Candidate pin mismatch')
    # Only exact-key identity candidates may differ; raw context remains unchanged.
    relationships = pd.read_parquet(source/'relationships.parquet').set_index(['variant_key', 'source_ordinal'])
    updates = pd.read_parquet(candidate).set_index(['variant_key', 'source_ordinal'])
    require(relationships.index.is_unique and updates.index.is_unique and updates.index.isin(relationships.index).all(), 'Identity key mismatch')
    preserved = [c for c in relationships if c not in ('identity_status', 'exact_entity_id')]
    require(relationships.loc[updates.index, preserved].equals(updates[preserved]), 'Candidate changed raw evidence')
    relationships.loc[updates.index, ['identity_status', 'exact_entity_id']] = updates[['identity_status', 'exact_entity_id']]
    relationships = relationships.reset_index()
    summary = json.loads((source/'validation_summary.json').read_text())
    pins = [source/'annotations.parquet', source/'relationships.parquet', source/'validation_summary.json',
            source/'multi_locus_investigation.json', candidate, contract,
            Path('contracts/gene_reconciliation_policy.json')]
    pins += list(Path('data_lake/gold').rglob('*.parquet'))
    before = {str(p): sha(p) for p in pins}
    args.stage.mkdir(parents=True)
    args.output.mkdir(parents=True)
    copyfile(source/'annotations.parquet', args.stage/'annotations.parquet')
    copyfile(source/'multi_locus_investigation.json', args.stage/'multi_locus_investigation.json')
    relationships.to_parquet(args.stage/'relationships.parquet', index=False)
    summary['artifacts'] = {name: sha(args.stage/name) for name in ('annotations.parquet', 'relationships.parquet')}
    summary['identity_states'] = relationships.identity_status.value_counts().to_dict()
    summary['candidate_contract_sha256'] = sha(contract)
    summary['candidate_relationships_sha256'] = sha(candidate)
    summary['scientific_approval'] = False
    summary['runtime_activation'] = False
    summary['gate_blocked'] = True
    (args.stage/'validation_summary.json').write_text(json.dumps(summary, indent=2))
    fields = ['context_review_dir', 'context_review_manifest_sha256', 'context_review_locus_sha256']
    old = {name: getattr(api_settings, name) for name in fields}
    fixtures, checks = {}, []
    try:
        api_settings.context_review_dir = args.stage.resolve()
        api_settings.context_review_manifest_sha256 = sha(args.stage/'validation_summary.json')
        api_settings.context_review_locus_sha256 = sha(args.stage/'multi_locus_investigation.json')
        snapshot.cache_clear()
        with TestClient(app) as client:
            for label, vid in [('haplotype', '39353'), ('included', '15592'), ('empty', '2374'), ('conflict', '6978'), ('paginated', '3572')]:
                url = f'/api/v1/evidence/variant-context/{vid}'
                response = client.get(url)
                require(response.status_code == 200, f'{label}: API failure')
                page = response.json()
                response = client.get(url+'/export')
                require(response.status_code == 200, f'{label}: export failure')
                exported = response.json()
                require('attachment;' in response.headers.get('content-disposition', ''), 'Missing download disposition')
                require(exported['scientific_approval'] is False and exported['runtime_activation'] is False, 'Unexpected approval')
                require(exported['snapshot'] == page['snapshot'], 'Export provenance differs')
                require(sum(exported['identity_counts'].values()) == exported['total_relationships'], 'Identity counts differ')
                rows = []
                for offset in range(0, page['total_relationships'], 50):
                    result = client.get(url+f'?offset={offset}').json()
                    rows.extend(result['relationships'])
                require(rows == exported['relationships'], 'Export omitted or changed paginated rows')
                require([r['source_ordinal'] for r in rows] == list(range(1, len(rows)+1)), 'Ordinal loss')
                require(all(r['quality_credit'] is False and r['effect_status'] == 'unassessed' for r in rows), 'Effect credit changed')
                (args.output/f'{label}.json').write_text(json.dumps(exported, indent=2))
                fixtures[label] = {'page': page, 'export': exported}
                checks.append(f'{label}: API, all pages and complete export equivalent')
            baseline = client.get('/api/v1/evidence/variant-context/3572/export').json()
            stage = api_settings.context_review_dir
            api_settings.context_review_dir = None
            for suffix in ['', '/export']:
                response = client.get('/api/v1/evidence/variant-context/3572'+suffix)
                require(response.status_code == 503 and 'relationships' not in response.json(), 'Disable rollback leaked data')
                require('content-disposition' not in response.headers, 'Error advertised download')
            api_settings.context_review_dir = stage
            pin = api_settings.context_review_manifest_sha256
            api_settings.context_review_manifest_sha256 = '0'*64
            for suffix in ['', '/export']:
                require(client.get('/api/v1/evidence/variant-context/3572'+suffix).status_code == 503, 'Bad pin not rejected')
            api_settings.context_review_manifest_sha256 = pin
            snapshot.cache_clear()
            require(client.get('/api/v1/evidence/variant-context/3572/export').json() == baseline, 'Restore differed')
            checks.extend(['Disable rollback: API and export fail closed', 'Bad manifest pin: warm-cache API and export fail closed', 'Cold restore: byte-equivalent JSON payload'])
    finally:
        for name, value in old.items():
            setattr(api_settings, name, value)
        snapshot.cache_clear()
    require(all(sha(Path(p)) == digest for p, digest in before.items()), 'Retained/serving input changed')
    require(all(getattr(api_settings, name) == value for name, value in old.items()), 'Process configuration not restored')
    (args.output/'api_cases.json').write_text(json.dumps(fixtures, indent=2))
    report = {'scope': 'in-process full application HTTP and staged filesystem rehearsal; no live activation or database migration',
              'scientific_approval': False, 'runtime_activation': False, 'checks': checks,
              'source_and_serving_pins_unchanged': before, 'process_configuration_restored': True,
              'candidate_identity_states': summary['identity_states'],
              'stage_manifest_sha256': sha(args.stage/'validation_summary.json'),
              'artifacts': {p.name: sha(p) for p in args.output.iterdir() if p.is_file()}}
    (args.output/'report.json').write_text(json.dumps(report, indent=2))
    print(json.dumps({k: v for k, v in report.items() if k not in ('source_and_serving_pins_unchanged', 'artifacts')}, indent=2))


if __name__ == '__main__':
    main()
