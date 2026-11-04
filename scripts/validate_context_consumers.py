"""Read-only compatibility comparisons on isolated copies; never runs training."""
import hashlib
import argparse
import json
import shutil
from pathlib import Path

import pandas as pd
from fastapi.testclient import TestClient

from analytics import views
from api.config import api_settings
from api.context_review import snapshot
from api.main import app
from ml.feature_engineering import create_feature_matrix, load_gold_tables
from scripts.validate_population_xml import sha

ROOT=Path(__file__).resolve().parents[1]


def frame_hash(frame):
    return hashlib.sha256(frame.to_json(orient='split',double_precision=15).encode()).hexdigest()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=ROOT/'.tools/context-consumers-20261024')
    parser.add_argument('--fixture-output',type=Path,help='Write regenerated UI evidence separately when reviewing compatibility')
    args=parser.parse_args()
    output=args.output.resolve();output.mkdir(exist_ok=False)
    gold=output/'gold';gold.mkdir()
    original=ROOT/'.tools/airflow-fresh-20261023-v8/runs/94f1d592a7787780/data_lake/gold'
    review=ROOT/'.tools/population-shapes-20261024'
    for path in original.glob('*.parquet'):
        if path.is_file():shutil.copy2(path,gold/path.name)
    client=TestClient(app);api_settings.gold_root=gold
    baseline_api=client.get('/api/v1/variants/search?limit=500')
    assert baseline_api.status_code==200,baseline_api.text
    views.settings=type('IsolatedSettings',(),{'gold_root':gold})()
    def analytics():
        conn=views.load_gold_into_sqlite()
        try:return {name:fn(conn) for name,fn in views.VIEW_REGISTRY.items()}
        finally:conn.close()
    before=analytics();print('Baseline eight analytics views read in memory',flush=True)
    inputs_before=load_gold_tables(gold);X,y,names=create_feature_matrix(*inputs_before)
    model_before={'shape':list(X.shape),'features':names,'X_sha256':frame_hash(X),'y_sha256':frame_hash(y.to_frame()),'input_contract':X.attrs['input_contract']}
    shutil.copy2(review/'annotations.parquet',gold/'source_annotations.parquet')
    shutil.copy2(review/'relationships.parquet',gold/'source_relationship_context.parquet')
    after=analytics()
    for name in before:pd.testing.assert_frame_equal(before[name],after[name])
    inputs_after=load_gold_tables(gold)
    for old,new in zip(inputs_before,inputs_after):pd.testing.assert_frame_equal(old,new)
    newX,newy,newnames=create_feature_matrix(*inputs_after)
    pd.testing.assert_frame_equal(X,newX);pd.testing.assert_series_equal(y,newy)
    assert newnames==names and newX.attrs==X.attrs
    assert client.get('/api/v1/variants/search?limit=500').json()==baseline_api.json()
    assert client.get('/api/v1/variants/search?significance=%5B').status_code==200
    api_settings.context_review_dir=review
    api_settings.context_review_manifest_sha256=sha(review/'validation_summary.json')
    api_settings.context_review_locus_sha256=sha(review/'multi_locus_investigation.json')
    snapshot.cache_clear()
    a=pd.read_parquet(review/'annotations.parquet');r=pd.read_parquet(review/'relationships.parquet')
    shapes=a.provenance.map(lambda text:json.loads(text)['record_shape'])
    conflict_key=r.loc[r.identity_status.eq('conflict'),'variant_key'].iloc[0]
    ids={'haplotype':'39353','included':a.loc[shapes.eq('IncludedRecord/SimpleAllele'),'variation_id'].iloc[0],
        'empty':a.loc[a.capture_status.eq('source_empty'),'variation_id'].iloc[0],
        'conflict':a.loc[a.variant_key.eq(conflict_key),'variation_id'].iloc[0],
        'multi_locus':'2374','paginated':a.loc[a.source_entry_count.gt(50),'variation_id'].iloc[0]}
    cases={}
    for label,vid in ids.items():
        response=client.get(f'/api/v1/evidence/variant-context/{vid}')
        assert response.status_code==200,(label,response.text)
        payload=response.json();assert payload['gate_blocked'] and not payload['scientific_approval']
        cases[label]=payload
    assert cases['haplotype']['relationships'][0]['relationship_context']['component_ordinal']==1
    assert len(cases['multi_locus']['source_loci'])==2 and cases['multi_locus']['preferred_locus'] is None
    assert cases['empty']['relationships']==[]
    page=client.get(f"/api/v1/evidence/variant-context/{ids['paginated']}?offset=50").json()
    assert page['relationships'][0]['source_ordinal']==51
    cases['next_page']=page
    fixture=args.fixture_output.resolve() if args.fixture_output else ROOT/'frontend/src/v2/fixtures/contextReview.json';fixture.parent.mkdir(exist_ok=True)
    fixture.write_text(json.dumps(cases,indent=2))
    receipt={'analytics':{name:{'rows':len(before[name]),'before_sha256':frame_hash(before[name]),'after_sha256':frame_hash(after[name])} for name in before},
        'ml_features':model_before,'legacy_api_equal':True,'literal_filter_passed':True,
        'review_api_cases':ids,'fixture_sha256':sha(fixture),'review_api_schema':cases['haplotype']['schema_version'],
        'source_artifacts':{name:sha(review/name) for name in ['validation_summary.json','annotations.parquet','relationships.parquet','multi_locus_investigation.json']},
        'gate_blocked':True,'training_executed':False,'boundary':'Read-only in-memory consumer comparison on isolated Gold copy; no accepted pipeline run or model fitting'}
    (output/'compatibility_receipt.json').write_text(json.dumps(receipt,indent=2))
    print(json.dumps(receipt,indent=2),flush=True)


if __name__=='__main__':main()
