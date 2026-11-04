"""Fail-closed reader for an opt-in, hash-pinned biological evidence supplement."""
import hashlib
import json

from api.config import api_settings


def supplement(variation_id, expected_key=None):
    root = api_settings.biological_evidence_dir
    pin = api_settings.biological_evidence_manifest_sha256
    if root is None or pin is None:
        return {'status': 'not_configured', 'frequencies': [], 'pathways': [], 'issues': []}
    try:
        manifest_bytes = (root/'manifest.json').read_bytes()
        if hashlib.sha256(manifest_bytes).hexdigest() != pin:
            raise ValueError('Supplement manifest mismatch')
        manifest = json.loads(manifest_bytes)
        if manifest.get('schema_version') != 'biological-supplement-v1':
            raise ValueError('Unsupported supplement schema')
        if manifest.get('scientific_approval') is not False or manifest.get('runtime_activation') is not False:
            raise ValueError('Unexpected supplement manifest approval')
        if api_settings.context_review_manifest_sha256 and manifest['context_manifest_sha256'] != api_settings.context_review_manifest_sha256:
            raise ValueError('Supplement belongs to a different context snapshot')
        item = manifest['variants'].get(str(variation_id))
        if item is None:
            return {'status': 'not_in_snapshot', 'frequencies': [], 'pathways': [], 'issues': [], 'manifest_sha256': pin}
        # File names are derived from numeric VariationIDs, not manifest-supplied paths.
        if not str(variation_id).isdigit():
            raise ValueError('Invalid identity')
        payload = (root/(str(variation_id)+'.json')).read_bytes()
        if hashlib.sha256(payload).hexdigest() != item['sha256']:
            raise ValueError('Supplement artifact mismatch')
        data = json.loads(payload)
        if data['variation_id'] != str(variation_id) or data['scientific_approval'] is not False or data['runtime_activation'] is not False:
            raise ValueError('Unexpected supplement identity or approval')
        if expected_key is not None and data['variant_key'] != expected_key:
            raise ValueError('Supplement allele identity mismatch')
        for source in data.get('sources', []):
            filename = source['raw_file']
            if not filename.startswith('raw/') or '/' in filename[4:] or '\\' in filename or '..' in filename:
                raise ValueError('Invalid raw provenance path')
            if hashlib.sha256((root/filename).read_bytes()).hexdigest() != source['sha256']:
                raise ValueError('Raw source evidence hash mismatch')
        failures = {provider: any(issue.startswith(provider+'_unavailable:') for issue in data.get('issues', []))
                    for provider in ['ensembl', 'reactome']}
        prior = {provider for provider in failures if any(issue.startswith(provider+'_unavailable:') for issue in data.get('prior_source_failures', []))}
        current = {provider for provider, failed in failures.items() if failed}
        return {**data, 'status': 'partial_source_failure' if any(failures.values()) else data['status'],
                'coverage': manifest.get('selection', {'total': len(manifest['variants'])}),
                'baseline_manifest_sha256': manifest.get('baseline_manifest_sha256'),
                'acquisition_attempts_sha256': manifest.get('attempts_sha256'),
                'retry_comparison': {'recovered_sources': sorted(prior-current), 'still_failed_sources': sorted(prior & current), 'new_source_failures': sorted(current-prior)},
                'source_status': {
                    'Ensembl': 'unavailable' if failures['ensembl'] else 'matched_observations' if data.get('frequencies') else 'no_matched_observation',
                    'Reactome': 'unavailable' if failures['reactome'] else 'linked_pathways' if data.get('pathways') else 'no_linked_pathways_or_ineligible'},
                'manifest_sha256': pin, 'artifact_sha256': item['sha256']}
    except (OSError, ValueError, KeyError, TypeError):
        return {'status': 'failed_validation', 'frequencies': [], 'pathways': [],
                'issues': ['Supplement provenance or allele identity failed validation; no external evidence substituted.']}
