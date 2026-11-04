import hashlib
import json

from api.biological_evidence import supplement
from api.config import api_settings
from data_ingestion.biological_evidence import extract_frequencies, variant_key, explicit_ensembl_targets


KEY = {'assembly': 'GRCh38', 'chromosome': '1', 'position': 10, 'reference': 'G', 'alternate': 'A'}


def test_adjacent_cross_references_cannot_hide_multiple_targets():
    assert explicit_ensembl_targets({'dbXrefs': 'Ensembl:ENSG001|Ensembl:ENSG002|MIM:1'}) == ['ENSG001', 'ENSG002']
    assert explicit_ensembl_targets({'dbXrefs': 'Ensembl:ENSG001|Ensembl:ENSG001'}) == ['ENSG001']


def example():
    return {'mappings': [{'assembly_name': 'GRCh38', 'seq_region_name': '1', 'strand': 1,
                         'start': 10, 'end': 10, 'allele_string': 'G/A/T'}],
            'populations': [{'population': 'cohort:a', 'allele': 'G', 'frequency': 1},
                            {'population': 'cohort:a', 'allele': 'A', 'frequency': 0, 'allele_count': 0}]}


def test_missing_or_fractional_coordinates_cannot_become_variant_keys():
    row = {'chromosome': '1', 'position': float('nan'), 'reference_allele': 'G', 'alternate_allele': 'A'}
    assert variant_key(row) is None
    assert variant_key({**row, 'position': 10.5}) is None
    assert extract_frequencies(example(), None)[1] == ['unavailable_variant_identity']


def test_population_alt_and_zero_are_preserved_without_inventing_denominator():
    rows, issues = extract_frequencies(example(), KEY)
    assert not issues and len(rows) == 1
    assert rows[0]['frequency'] == 0 and rows[0]['allele_count'] == 0
    assert rows[0]['allele_number'] is None and rows[0]['population_dataset_release'] is None


def test_wrong_assembly_allele_or_locus_never_supplies_frequency():
    for key in [{**KEY, 'assembly': 'GRCh37'}, {**KEY, 'position': 11}, {**KEY, 'alternate': 'C'}]:
        rows, issues = extract_frequencies(example(), key)
        assert not rows and 'assembly_locus_or_allele_mismatch' in issues


def test_minimal_vcf_deletion_and_unsupported_allele():
    data = example()
    data['mappings'][0].update(start=11, end=11, allele_string='T/-')
    data['populations'] = [{'population': 'cohort:a', 'allele': '-', 'frequency': .1}]
    rows, issues = extract_frequencies(data, {**KEY, 'reference': 'GT', 'alternate': 'G'})
    assert len(rows) == 1 and not issues and rows[0]['vcf_alternate'] == 'G'
    assert extract_frequencies(data, {**KEY, 'alternate': '<DEL>'})[1] == ['unsupported_allele_representation']


def test_conflicting_cohort_rows_stay_visible_and_invalid_values_are_rejected():
    data = example()
    data['populations'] += [{'population': 'cohort:a', 'allele': 'A', 'frequency': .2},
                            {'population': 'cohort:b', 'allele': 'A', 'frequency': float('nan')}]
    rows, issues = extract_frequencies(data, KEY)
    assert len(rows) == 2
    assert 'conflicting_same_population_observations:cohort:a' in issues
    assert any(issue.startswith('invalid_frequency_row:') for issue in issues)


def test_supplement_rejects_tampering_and_wrong_context_then_restores(tmp_path, monkeypatch):
    (tmp_path/'raw').mkdir()
    raw = b'{"source":"test"}'
    (tmp_path/'raw/test.json').write_bytes(raw)
    data = {'variation_id': '1', 'variant_key': KEY, 'scientific_approval': False,
            'runtime_activation': False, 'status': 'captured', 'frequencies': [], 'pathways': [], 'issues': [],
            'prior_source_failures': ['ensembl_unavailable:earlier timeout'],
            'sources': [{'raw_file': 'raw/test.json', 'sha256': hashlib.sha256(raw).hexdigest()}]}
    payload = json.dumps(data).encode()
    (tmp_path/'1.json').write_bytes(payload)
    manifest = {'schema_version': 'biological-supplement-v1', 'scientific_approval': False, 'runtime_activation': False, 'context_manifest_sha256': 'a'*64, 'variants': {'1': {'sha256': hashlib.sha256(payload).hexdigest()}}}
    content = json.dumps(manifest).encode()
    (tmp_path/'manifest.json').write_bytes(content)
    monkeypatch.setattr(api_settings, 'biological_evidence_dir', tmp_path)
    monkeypatch.setattr(api_settings, 'biological_evidence_manifest_sha256', hashlib.sha256(content).hexdigest())
    monkeypatch.setattr(api_settings, 'context_review_manifest_sha256', 'a'*64)
    assert supplement('1', KEY)['status'] == 'captured'
    assert supplement('1', KEY)['retry_comparison']['recovered_sources'] == ['ensembl']
    assert supplement('2', KEY)['status'] == 'not_in_snapshot'
    assert supplement('1', {**KEY, 'position': 20})['status'] == 'failed_validation'
    (tmp_path/'1.json').write_text('{}')
    assert supplement('1', KEY)['status'] == 'failed_validation'
    (tmp_path/'1.json').write_bytes(payload)
    assert supplement('1', KEY)['status'] == 'captured'
    (tmp_path/'raw/test.json').write_bytes(b'changed')
    assert supplement('1', KEY)['status'] == 'failed_validation'
    (tmp_path/'raw/test.json').write_bytes(raw)
    assert supplement('1', KEY)['status'] == 'captured'
    monkeypatch.setattr(api_settings, 'context_review_manifest_sha256', 'b'*64)
    assert supplement('1', KEY)['status'] == 'failed_validation'
