"""Serving contracts must preserve measured units and artifact identity."""
import hashlib
import json

import joblib
import numpy as np
import pytest
from fastapi.testclient import TestClient

from api.config import api_settings
from api.main import app
from api.routers import predict


class CapturingModel:
    def predict_proba(self, frame):
        assert frame.iloc[0]['expr_rsem_TP53'] == 123.5
        assert frame.iloc[0]['mut_TP53'] == 1
        return np.array([[0.7, 0.3]])


@pytest.fixture
def preview(tmp_path, monkeypatch):
    joblib.dump(CapturingModel(), tmp_path/'survival_classifier.joblib')
    metadata = {'feature_names': ['age_at_diagnosis', 'mutation_count', 'mut_TP53', 'expr_rsem_TP53'],
                'input_contract': {'expression_unit': 'RSEM_normalized'},
                'explanation_background_artifact': 'explanation_background.csv'}
    (tmp_path/'_model_metadata.json').write_text(json.dumps(metadata))
    (tmp_path/'evaluation_report.json').write_text(json.dumps({'roc_auc': 0.71}))
    (tmp_path/'explanation_background.csv').write_text('age_at_diagnosis,mutation_count,mut_TP53,expr_rsem_TP53\n62,1,1,123.5\n')
    files = {'model': 'survival_classifier.joblib', 'metadata': '_model_metadata.json',
             'evaluation': 'evaluation_report.json', 'xai_background': 'explanation_background.csv'}
    manifest = {'promotion_status': 'research_only_not_promoted', 'artifacts': {
        key: {'sha256': hashlib.sha256((tmp_path/name).read_bytes()).hexdigest()} for key, name in files.items()}}
    (tmp_path/'run_manifest.json').write_text(json.dumps(manifest))
    monkeypatch.setattr(api_settings, 'research_model_dir', tmp_path)
    monkeypatch.setattr(predict, 'explain_local_prediction', lambda *a, **kw: [])
    payload = {'model_id': 'local_multiomic', 'model_sha256': manifest['artifacts']['model']['sha256'],
               'age_at_diagnosis': 62, 'mutation_count': 1, 'somatic_mutations': ['TP53'],
               'gene_expression_rsem': {'tp53': 123.5}}
    return TestClient(app), payload, tmp_path


def test_rsem_vector_and_selected_evaluation(preview):
    client, payload, _ = preview
    result = client.post('/api/v1/predict/survival', json=payload)
    assert result.status_code == 200, result.text
    assert result.json()['risk_score'] == 0.3
    assert result.json()['input_contract']['submitted_expression'] == {'TP53': 123.5}
    evaluation = client.get('/api/v1/predict/evaluation?model_id=local_multiomic').json()
    assert evaluation['roc_auc'] == 0.71
    assert evaluation['model_contract']['model_sha256'] == payload['model_sha256']


@pytest.mark.parametrize(('change', 'status'), [
    ({'model_sha256': '0'*64}, 409), ({'model_sha256': None}, 422),
    ({'gene_expression_rsem': {}}, 422),
    ({'gene_expression_rsem': {}, 'gene_expression_tpm': {'TP53': 123.5}}, 422),
    ({'gene_expression_tpm': {'TP53': 1}}, 422),
    ({'gene_expression_rsem': {'TP53': -1}}, 422),
    ({'gene_expression_rsem': {'TP53': 'NaN'}}, 422),
    ({'gene_expression_rsem': {'TP53': 1, 'OTHER': 2}}, 422),
    ({'gene_expression_rsem': {'TP53': 1, 'tp53': 2}}, 422),
    ({'somatic_mutations': ['OTHER']}, 422), ({'model_id': 'arbitrary'}, 422),
])
def test_rejects_invalid_contract(preview, change, status):
    client, payload, _ = preview
    assert client.post('/api/v1/predict/survival', json={**payload, **change}).status_code == status


def test_corrupt_preview_fails_closed(preview):
    client, payload, directory = preview
    (directory/'explanation_background.csv').write_text('corrupt')
    assert client.post('/api/v1/predict/survival', json=payload).status_code == 503
    models = client.get('/api/v1/predict/models').json()['models']
    assert next(m for m in models if m['model_id'] == 'local_multiomic')['available'] is False


def test_unconfigured_preview_fails_closed(monkeypatch):
    monkeypatch.setattr(api_settings, 'research_model_dir', None)
    assert TestClient(app).get('/api/v1/predict/evaluation?model_id=local_multiomic').status_code == 503
