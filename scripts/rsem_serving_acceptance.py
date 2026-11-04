"""Local HTTP acceptance; uses synthetic inputs, never promotes or trains a model."""
import json
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

BASE = 'http://127.0.0.1:3000/api/v1/predict'
checks = []


def call(path, payload=None, expected=200):
    request = Request(BASE+path, data=json.dumps(payload).encode() if payload is not None else None,
                      headers={'Content-Type': 'application/json'})
    try:
        with urlopen(request, timeout=60) as response:
            status, result = response.status, json.load(response)
    except HTTPError as error:
        status, result = error.code, json.load(error)
    assert status == expected, (path, status, result)
    return result


models = call('/models')['models']
assert all(m['available'] for m in models)
preview = next(m for m in models if m['model_id'] == 'local_multiomic')
assert preview['model_sha256'] == '6fcf74933dbd3a7f1859b055ebc34b0ab9e29054bc2faee2f78daec09f4f0488'
checks.append('accepted preview artifact identity and both model contracts')
payload = {'model_id': 'local_multiomic', 'model_sha256': preview['model_sha256'],
           'age_at_diagnosis': 62, 'mutation_count': 5, 'somatic_mutations': ['TP53'],
           'gene_expression_rsem': {g: 123.5 for g in preview['expression_genes']}}
result = call('/survival', payload)
assert result['expression_unit'] == 'RSEM_normalized'
assert result['promotion_status'] == 'research_only_not_promoted'
assert result['input_contract']['submitted_expression'] == payload['gene_expression_rsem']
assert {e['method'] for e in result['local_explanations'] if e['status'] == 'available'} == {'SHAP', 'LIME'}
checks.append('complete 11-gene RSEM real inference and SHAP/LIME')
for name, change, expected in [
    ('wrong unit', {'gene_expression_rsem': {}, 'gene_expression_tpm': {'TP53': 1}}, 422),
    ('mixed units', {'gene_expression_tpm': {'TP53': 1}}, 422),
    ('missing measurements', {'gene_expression_rsem': {}}, 422),
    ('negative', {'gene_expression_rsem': {'TP53': -1}}, 422),
    ('nonfinite', {'gene_expression_rsem': {'TP53': 'NaN'}}, 422),
    ('unknown gene', {'gene_expression_rsem': {**payload['gene_expression_rsem'], 'OTHER': 1}}, 422),
    ('stale version', {'model_sha256': '0'*64}, 409),
    ('missing version', {'model_sha256': None}, 422),
    ('unknown model', {'model_id': 'other'}, 422),
    ('RSEM on TPM model', {'model_id': 'active', 'model_sha256': None}, 422),
]:
    call('/survival', {**payload, **change}, expected)
    checks.append('reject '+name)
evaluation = call('/evaluation?model_id=local_multiomic')
assert abs(evaluation['roc_auc']-0.7084646394368501) < 1e-12
assert evaluation['model_contract']['model_sha256'] == preview['model_sha256']
checks.append('selected preview evaluation matches accepted OOF artifact')
legacy = call('/survival', {'age_at_diagnosis': 62, 'mutation_count': 5, 'somatic_mutations': ['TP53'], 'gene_expression_tpm': {'TP53': 10.2, 'KRAS': 18.5, 'EGFR': 9.1}})
assert legacy['model_id'] == 'active' and legacy['risk_score'] == 0.36
assert len(legacy['input_contract']['legacy_zero_default_genes']) == 8
checks.append('unchanged legacy probability and explicit missing-gene defaults')
receipt = {'passed': len(checks), 'checks': checks, 'synthetic_input_only': True, 'models': models,
           'rsem_probability': result['risk_score'], 'legacy_probability': legacy['risk_score'],
           'oof_roc_auc': evaluation['roc_auc'], 'model_promoted': False}
Path('docs/project_management/evidence/rsem_api_ui_20261022/http_acceptance.json').write_text(json.dumps(receipt, indent=2))
print(json.dumps(receipt, indent=2))
