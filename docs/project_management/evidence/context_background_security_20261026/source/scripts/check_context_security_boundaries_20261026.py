"""Extra read-only host/origin/method/build checks on an isolated candidate."""
import http.client
import json
import os
import re
from pathlib import Path
from urllib.parse import urlsplit

OUT = Path(os.environ['GENOMEFLOW_REVIEW_OUTPUT'])
BASE = os.environ.get('GENOMEFLOW_REVIEW_BASE', 'http://frontend')
API = os.environ.get('GENOMEFLOW_REVIEW_API', 'http://api:8000')

def main():
    results = []
    def get(label, base, path, expected, method='GET', headers=None):
        target = urlsplit(base)
        connection = http.client.HTTPConnection(target.hostname, target.port or 80, timeout=30)
        try:
            connection.request(method, path, headers={'Host':'127.0.0.1', **(headers or {})})
            response = connection.getresponse()
            body = response.read()
            pairs = response.getheaders()
            h = {k.lower():v for k,v in pairs}
            row = dict(label=label, path=path, method=method, status=response.status,
                       expected=expected, headers=h, body_bytes=len(body))
            results.append(row)
            assert response.status == expected, row
            assert 'traceback' not in body[:2000].decode(errors='replace').lower(), label
            assert h.get('x-content-type-options') == 'nosniff', row
            if base == API or '/api/' in path:
                assert h.get('cache-control') == 'no-store', row
            if response.status >= 400:
                assert h.get('cache-control') == 'no-store', row
            for name in ['content-security-policy', 'x-frame-options', 'x-content-type-options', 'cache-control']:
                assert sum(k.lower() == name for k,v in pairs) == 1, (label, name, pairs)
            return h, body
        finally:
            connection.close()
    try:
        endpoint = '/api/v1/evidence/variant-context/3572'
        for path in ['/docs', '/redoc', '/openapi.json', '/_review/audit']:
            get('API review/docs route absent', API, path, 404)
        get('untrusted Host direct API', API, endpoint, 400, headers={'Host':'untrusted.example'})
        get('untrusted Host through proxy', BASE, endpoint, 400, headers={'Host':'untrusted.example'})
        h,_ = get('disallowed Origin read', BASE, endpoint, 200, headers={'Origin':'https://untrusted.example'})
        assert 'access-control-allow-origin' not in h
        for origin, expected in [('https://untrusted.example',400), ('null',400), ('http://127.0.0.1:5194',200)]:
            h,_ = get('CORS preflight '+origin, BASE, endpoint, expected, method='OPTIONS', headers={
                'Origin':origin, 'Access-Control-Request-Method':'GET', 'Access-Control-Request-Headers':'content-type'})
            assert h.get('access-control-allow-origin') == (origin if expected == 200 else None)
        for method in ['POST','PUT','PATCH','DELETE']:
            get('read-only context '+method, BASE, endpoint, 405, method=method)
        for query in ['offset=-1', 'limit=0', 'limit=201', 'offset=invalid']:
            get('bounded query '+query, BASE, endpoint+'?'+query, 422)
        h,_ = get('injection input is JSON validation', BASE, '/api/v1/evidence/variant-context/%3Cscript%3E', 422)
        assert h['content-type'].startswith('application/json')
        h,body = get('production HTML', BASE, '/variants', 200)
        assert b'browserReviewAudit' not in body and b'/_review/audit' not in body
        assets = sorted(set(re.findall(rb'(?:src|href)="(/assets/[^" ]+\.js)"', body)))
        assert assets, 'No entry asset identified'
        for asset in assets:
            name = asset.decode()
            _,bundle = get('production JS excludes review recorder', BASE, name, 200)
            assert b'activation-replay-v3' not in bundle and b'Save activation replay evidence' not in bundle
            get('source map absent', BASE, name+'.map', 404)
        get('review sink not mounted in frontend', BASE, '/_review/audit', 405, method='POST')
        output = dict(complete=True, cases=results, passed=len(results), scope='internal isolated HTTP candidate',
                      external_security_approval=False, gate_blocked=True, scientific_approval=False,
                      cors_is_authentication=False, native_validation='pending')
        (OUT/'extended-boundaries.json').write_text(json.dumps(output,indent=2))
        print(json.dumps({'passed':len(results),'gate_blocked':True}))
    except BaseException:
        (OUT/'extended-boundaries-failed.json').write_text(json.dumps(results,indent=2))
        raise

if __name__ == '__main__':
    main()
