import hashlib
import json

import pandas as pd
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.config import api_settings
from api.context_review import snapshot
from api.routers import evidence, variants

app=FastAPI();app.include_router(evidence.router);app.include_router(variants.router)
client=TestClient(app)


@pytest.fixture
def configured(tmp_path,monkeypatch):
    context={'scope':'ClassifiedRecord/Haplotype/SimpleAllele','component_ordinal':1,
             'component_variation_id':'2','component_allele_id':'3'}
    provenance={'record_shape':'ClassifiedRecord/Haplotype','components':[{**context,'locations':[]}],
        'coordinate_status':'component_locations_only','retrieved_utc':'2026-10-24T00:00:00Z'}
    a=pd.DataFrame([{'variation_id':'1','variant_key':1,'source_entry_count':2,'capture_status':'captured','provenance':json.dumps(provenance)}])
    rows=[{'variant_key':1,'source_ordinal':ordinal,'raw_attributes':json.dumps({'Symbol':'G1','GeneID':'12'}),
        'relationship_context':json.dumps(context),'identity_status':'missing','identity_reasons':'geneid_absent_pinned_reference',
        'entity_type':None,'exact_entity_id':None,'reference_sha256':'a'*64,'reference_evidence':None,
        'effect_status':'unassessed','quality_credit':False} for ordinal in [1,2]]
    a.to_parquet(tmp_path/'annotations.parquet');pd.DataFrame(rows).to_parquet(tmp_path/'relationships.parquet')
    summary={'population':{'population_sha256':'a'*64,'policy_sha256':'b'*64},'gate_blocked':True,'scientific_approval':False,
        'artifacts':{name:hashlib.sha256((tmp_path/name).read_bytes()).hexdigest() for name in ['annotations.parquet','relationships.parquet']}}
    path=tmp_path/'validation_summary.json';path.write_text(json.dumps(summary))
    monkeypatch.setattr(api_settings,'context_review_dir',tmp_path)
    monkeypatch.setattr(api_settings,'context_review_manifest_sha256',hashlib.sha256(path.read_bytes()).hexdigest())
    monkeypatch.setattr(api_settings,'context_review_locus_sha256',None)
    snapshot.cache_clear()
    yield tmp_path
    snapshot.cache_clear()


def test_disabled_by_default(monkeypatch):
    monkeypatch.setattr(api_settings,'context_review_dir',None)
    assert client.get('/evidence/variant-context/1').status_code==503


def test_component_pagination_nulls_and_unapproved_state(configured):
    first=client.get('/evidence/variant-context/1?limit=1').json()
    assert first['gate_blocked'] is True and first['scientific_approval'] is False
    assert first['total_relationships']==2 and len(first['relationships'])==1
    assert first['relationships'][0]['entity_type'] is None
    assert first['relationships'][0]['relationship_context']['component_variation_id']=='2'
    assert first['preferred_locus'] is None
    second=client.get('/evidence/variant-context/1?offset=1&limit=1').json()
    assert second['relationships'][0]['source_ordinal']==2
    assert client.get('/evidence/variant-context/99').status_code==404


@pytest.mark.parametrize('path',['not-numeric','1?offset=-1','1?limit=201'])
def test_invalid_queries_fail(configured,path):
    assert client.get('/evidence/variant-context/'+path).status_code==422


def test_hash_failure_returns_no_substitute(configured):
    (configured/'relationships.parquet').write_bytes(b'corrupted')
    response=client.get('/evidence/variant-context/1')
    assert response.status_code==503
    assert 'relationships' not in response.json()


def test_nan_nullable_identity_remains_null(configured, monkeypatch):
    from api import context_review
    original = context_review.snapshot
    def nullable_snapshot(*args):
        summary, annotations, relationships, loci, annotation_index, relationship_index = original(*args)
        relationships = relationships.copy()
        for name in ['entity_type', 'exact_entity_id', 'reference_evidence']:
            relationships[name] = float('nan')
        return summary, annotations, relationships, loci, annotation_index, relationship_index
    monkeypatch.setattr(context_review, 'snapshot', nullable_snapshot)
    result = client.get('/evidence/variant-context/1')
    assert result.status_code == 200
    row = result.json()['relationships'][0]
    assert row['exact_entity_id'] is None and row['entity_type'] is None and row['reference_evidence'] is None
    assert row['effect_status'] == 'unassessed' and row['quality_credit'] is False


def test_concurrent_snapshot_misses_decode_once(configured, monkeypatch):
    import concurrent.futures
    import time
    calls = []
    read_parquet = pd.read_parquet
    def counted_read(*args, **kwargs):
        calls.append(1)
        time.sleep(.03)
        return read_parquet(*args, **kwargs)
    monkeypatch.setattr(pd, 'read_parquet', counted_read)
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: snapshot(configured, api_settings.context_review_manifest_sha256), range(8)))
    assert len(calls) == 2  # two files, decoded once across all concurrent callers
    assert all(result[1] is results[0][1] for result in results)


def test_row_selection_preserves_contiguous_and_scattered_source_rows():
    from api.context_review import _row_selections
    frame = pd.DataFrame({'key': [1, 1, 2, 3, 2], 'ordinal': [1, 2, 1, 1, 2]})
    selections = _row_selections(frame.groupby('key', sort=False).indices)
    assert selections[1] == slice(0, 2)
    assert frame.iloc[selections[2]].ordinal.tolist() == [1, 2]
    assert frame.iloc[selections[3]].key.tolist() == [3]


@pytest.mark.parametrize('keys', [[], [3, 3, 1, 2, 2], [3, 1, 3, 2, 1], [1, None, 1, 2]])
def test_cold_index_preserves_general_group_membership(keys):
    from api.context_review import _indexed_rows
    column = pd.Series(keys, dtype='int64[pyarrow]')
    frame = pd.DataFrame({'key': column, 'source_position': range(len(column))})
    actual = _indexed_rows(column)
    expected = frame.groupby('key', sort=False).indices
    assert set(actual) == set(expected)
    for key, positions in expected.items():
        assert frame.iloc[actual[key]].source_position.tolist() == positions.tolist()


def test_parent_conflation_and_effect_credit_rejected(configured,monkeypatch):
    original=pd.read_parquet(configured/'relationships.parquet')
    for column,value in [('relationship_context',json.dumps({'scope':'ClassifiedRecord/Haplotype'})),
                         ('quality_credit',True),('effect_status','approved')]:
        r=original.copy();r[column]=value
        r.to_parquet(configured/'relationships.parquet')
        summary=json.loads((configured/'validation_summary.json').read_text())
        summary['artifacts']['relationships.parquet']=hashlib.sha256((configured/'relationships.parquet').read_bytes()).hexdigest()
        (configured/'validation_summary.json').write_text(json.dumps(summary))
        monkeypatch.setattr(api_settings,'context_review_manifest_sha256',hashlib.sha256((configured/'validation_summary.json').read_bytes()).hexdigest())
        snapshot.cache_clear()
        assert client.get('/evidence/variant-context/1').status_code==503


def test_legacy_null_serialization_and_literal_filter(tmp_path,monkeypatch):
    pd.DataFrame([{'variation_id':'9','gene_key':None,'chromosome_key':1,'clinical_significance':None}]).to_parquet(tmp_path/'fact_variant.parquet')
    pd.DataFrame([{'gene_key':1,'gene_symbol':'G1'}]).to_parquet(tmp_path/'dim_gene.parquet')
    pd.DataFrame([{'chromosome_key':1,'chromosome':'1'}]).to_parquet(tmp_path/'dim_chromosome.parquet')
    monkeypatch.setattr(api_settings,'gold_root',tmp_path)
    monkeypatch.setattr(variants,'source_provenance',lambda *args:{'mode':'gold'})
    result=client.get('/variants/search')
    assert result.status_code==200
    assert result.json()['variants'][0]['hgnc_symbol'] is None
    assert client.get('/variants/search?significance=%5B').status_code==200
