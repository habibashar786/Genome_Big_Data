"""Isolated nginx/two-worker API deployment rehearsal; no scientific activation."""
import argparse
import concurrent.futures
import hashlib
import json
import os
import shutil
import statistics
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(os.environ.get('GENOMEFLOW_REVIEW_OUTPUT', str(ROOT / '.tools/context-deployment-20261024')))
PROJECT = 'genomeflow-context-deploy-20261024'
BASE = os.environ.get('GENOMEFLOW_REVIEW_BASE', 'http://127.0.0.1:5194')
API = os.environ.get('GENOMEFLOW_REVIEW_API', 'http://127.0.0.1:8194')
ROUTE = '/api/v1/evidence/variant-context/'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def docker(*args):
    p = subprocess.run(['docker', *args], capture_output=True, text=True, timeout=120, check=True)
    return p.stdout.strip()


def compose(*args):
    return docker('compose', '-p', PROJECT, '-f', str(OUT / 'compose.json'), *args)


def write(name, value):
    (OUT / name).write_text(json.dumps(value, indent=2))


def setup():
    OUT.mkdir(parents=True, exist_ok=True)
    data = OUT / 'snapshot'
    if data.exists():
        raise ValueError('Review snapshot already staged; do not overwrite')
    data.mkdir()
    for name in ['annotations.parquet', 'relationships.parquet', 'validation_summary.json', 'multi_locus_investigation.json']:
        shutil.copy2(ROOT / '.tools/population-shapes-20261024' / name, data / name)
    api_image = json.loads(docker('image', 'inspect', 'genomeflow-api:latest'))[0]
    frontend_image = json.loads(docker('image', 'inspect', 'genomeflow-frontend:latest'))[0]
    def mount(source, target):
        return {'type': 'bind', 'source': str(source), 'target': target, 'read_only': True}
    config = {'services': {
        'api': {'image': api_image['Id'], 'command': ['uvicorn', 'api.main:app', '--host', '0.0.0.0', '--port', '8000', '--workers', '2', '--no-server-header'],
            'environment': {'GENOMEFLOW_CONTEXT_REVIEW_DIR': '/review',
                'GENOMEFLOW_CONTEXT_REVIEW_MANIFEST_SHA256': digest(data / 'validation_summary.json'),
                'GENOMEFLOW_CONTEXT_REVIEW_LOCUS_SHA256': digest(data / 'multi_locus_investigation.json'),
                'GENOMEFLOW_GOLD_ROOT': '/gold', 'GENOMEFLOW_ANALYTICS_ROOT': '/unconfigured-analytics',
                'GENOMEFLOW_MODEL_DIR': '/unconfigured-model', 'GENOMEFLOW_ENABLE_API_DOCS': 'false',
                'GENOMEFLOW_TRUSTED_HOSTS': '["127.0.0.1","localhost","api"]',
                'GENOMEFLOW_CORS_ORIGINS': '["http://127.0.0.1:5194"]'},
            'volumes': [mount(ROOT / 'api', '/app/api'), mount(data, '/review'),
                        mount(ROOT / '.tools/context-consumers-20261024-final/gold', '/gold')],
            'read_only': True, 'tmpfs': ['/tmp'],
            'security_opt': ['no-new-privileges:true'], 'cap_drop': ['ALL'], 'mem_limit': '3g', 'cpus': 4},
        'frontend': {'image': frontend_image['Id'],
            'volumes': [mount(ROOT / '.tools/browser-context-review-20261024/enabled-build', '/usr/share/nginx/html'),
                        mount(ROOT / 'docker/nginx.conf', '/etc/nginx/conf.d/default.conf')],
            'depends_on': ['api'], 'read_only': True,
            'tmpfs': ['/var/cache/nginx', '/var/run', '/tmp'], 'security_opt': ['no-new-privileges:true'],
            'mem_limit': '256m', 'cpus': 1}}, 'networks': {'default': {'internal': True}}}
    config['services']['runner'] = {'image': api_image['Id'], 'profiles': ['validation'],
        'entrypoint': ['python', '/app/scripts/validate_context_deployment.py'],
        'environment': {'GENOMEFLOW_REVIEW_OUTPUT': '/evidence', 'GENOMEFLOW_REVIEW_BASE': 'http://frontend', 'GENOMEFLOW_REVIEW_API': 'http://api:8000'},
        'volumes': [mount(ROOT / 'scripts/validate_context_deployment.py', '/app/scripts/validate_context_deployment.py'),
                    {'type': 'bind', 'source': str(OUT), 'target': '/evidence'}],
        'user': '0:0', 'read_only': True, 'tmpfs': ['/tmp'], 'cap_drop': ['ALL'],
        'security_opt': ['no-new-privileges:true'], 'cpus': 1, 'mem_limit': '256m'}
    shutil.copy2(ROOT / 'frontend/src/v2/fixtures/contextReview.json', OUT / 'reference-fixture.json')
    write('compose.json', config)
    write('runtime_identity.json', {'api_image': api_image['Id'], 'frontend_image': frontend_image['Id'],
                                  'source_mount': 'Current API source mounted read-only over the deployed runtime image',
                                  'frontend_mount': 'Previously verified opt-in production build mounted read-only',
                                  'snapshot_sha256': {p.name: digest(p) for p in data.iterdir()}})


def request(path, *, base=BASE, headers=None, method='GET'):
    start = time.perf_counter()
    req = urllib.request.Request(base + path, headers={'Host': '127.0.0.1', **(headers or {})}, method=method)
    try:
        response = urllib.request.urlopen(req, timeout=30)
    except urllib.error.HTTPError as error:
        response = error
    with response:
        body = response.read()
        return {'path': path, 'status': response.status, 'ms': (time.perf_counter() - start) * 1000,
                'headers': list(response.headers.items()), 'bytes': len(body),
                'body_sha256': hashlib.sha256(body).hexdigest(), 'body': body.decode(errors='replace')}


def headers(row, name):
    return [v for k, v in row['headers'] if k.lower() == name.lower()]


def probe(label):
    rows = [request('/variants'), request('/assets/missing-validation.js'),
            request(ROUTE + '39353'), request(ROUTE + '3572?offset=50&limit=50'),
            request(ROUTE + '999999999999'), request(ROUTE + 'not-numeric'),
            request(ROUTE + '1?limit=201'), request(ROUTE + '1?offset=-1'),
            request(ROUTE + '39353', headers={'Origin': 'https://untrusted.example'}),
            request(ROUTE + '39353', headers={'Origin': 'https://untrusted.example', 'Access-Control-Request-Method': 'GET'}, method='OPTIONS'),
            request('/health', base=API, headers={'Host': 'untrusted.example'}),
            request('/docs', base=API), request('/openapi.json', base=API),
            request('/.env'), request('/.git/config'), request('/api/unknown-validation-path')]
    index = rows[0]['body']
    import re
    assets = re.findall(r'(?:src|href)="(/assets/[^\"]+)"', index)
    assert assets
    asset = request(assets[0])
    rows += [asset, request(assets[0], headers={'If-None-Match': headers(asset, 'etag')[0]}),
             request(assets[0], headers={'Accept-Encoding': 'gzip'}),
             request('/variants', headers={'If-None-Match': headers(rows[0], 'etag')[0]}),
             request(ROUTE + '39353', headers={'If-None-Match': '"arbitrary"', 'If-Modified-Since': 'Sat, 24 Oct 2099 00:00:00 GMT'}),
             request('/version'), request('/health'),
             request(ROUTE + '39353', headers={'Origin': 'http://127.0.0.1:5194'})]
    write(label + '_http.json', rows)
    print(json.dumps([{'path': r['path'], 'status': r['status'], 'cache': headers(r, 'Cache-Control'),
                       'csp_count': len(headers(r, 'Content-Security-Policy')),
                       'security': bool(headers(r, 'X-Content-Type-Options'))} for r in rows], indent=2))
    if label.startswith('accepted'):
        assert all(len(headers(row, 'Content-Security-Policy')) == 1 for row in rows)
        assert all(headers(row, 'X-Content-Type-Options') == ['nosniff'] for row in rows)
        assert all(headers(row, 'X-Frame-Options') == ['DENY'] for row in rows)
        assert rows[1]['status'] == 404 and headers(rows[1], 'Cache-Control') == ['no-store']
        assert [r['status'] for r in rows[2:8]] == [200, 200, 404, 422, 422, 422]
        assert not headers(rows[8], 'Access-Control-Allow-Origin')
        assert rows[9]['status'] == 400 and rows[10]['status'] == 400
        assert all(row['status'] == 404 for row in rows[11:16])
        assert headers(rows[16], 'Cache-Control') == ['public, max-age=31536000, immutable']
        assert rows[17]['status'] == 304 and headers(rows[18], 'Content-Encoding') == ['gzip']
        assert rows[19]['status'] == 304 and headers(rows[19], 'Cache-Control') == ['no-cache']
        assert rows[20]['status'] == 200 and headers(rows[20], 'Cache-Control') == ['no-store']
        assert all(row['status'] == 200 and json.loads(row['body']) for row in rows[21:23])
        assert headers(rows[23], 'Access-Control-Allow-Origin') == ['http://127.0.0.1:5194']
        write('http_acceptance.json', {'assertions_passed': True, 'responses': len(rows), 'gate_blocked': True})


def performance(label, count=96, concurrency=8, population=False, initialize_client=True):
    paths = [ROUTE + item for item in ['39353', '15592', '2374', '6978', '3572?offset=0&limit=200', '3572?offset=50&limit=50']]
    if population:
        paths = [ROUTE + row['variation_id'] + '?limit=200' for row in json.loads((OUT / 'population-cases.json').read_text())]
    client_started = time.perf_counter()
    if initialize_client:
        # Build the default opener once, before request threads race to create
        # redundant HTTPS trust stores even for this HTTP-only workload.
        urllib.request.install_opener(urllib.request.build_opener())
    client_setup_ms = (time.perf_counter()-client_started)*1000
    started = time.perf_counter()
    def observed_request(path):
        try:
            return request(path)
        except (OSError, urllib.error.URLError) as error:
            return {'path': path, 'status': 0, 'ms': 30000, 'error': str(error)}
    with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as pool:
        rows = list(pool.map(observed_request, [paths[i % len(paths)] for i in range(count)]))
    elapsed = time.perf_counter() - started
    write(label + '_requests.json', [{k: v for k, v in r.items() if k != 'body'} for r in rows])
    assert all(r['status'] == 200 for r in rows), 'Load errors; raw request outcomes preserved'
    for row in rows:
        data = json.loads(row['body'])
        assert data['gate_blocked'] is True and data['scientific_approval'] is False
        assert data['variation_id'] == row['path'].split('/')[-1].split('?')[0]
        assert len(data['relationships']) <= data['limit'] <= 200
        row['review_state'] = {'variation_id': data['variation_id'], 'offset': data['offset'], 'limit': data['limit'],
                               'gate_blocked': data['gate_blocked'], 'scientific_approval': data['scientific_approval']}
    durations = sorted(r['ms'] for r in rows)
    summary = {'requests': len(rows), 'concurrency': concurrency, 'elapsed_s': elapsed, 'requests_per_second': len(rows) / elapsed,
               'p50_ms': statistics.median(durations), 'p95_ms': durations[int(.95 * (len(rows) - 1))],
               'max_ms': max(durations), 'errors': 0,
               'client_setup_outside_measurement_ms': client_setup_ms,
               'population_quantile_sample': population,
               'engineering_guardrails': {('cold_max_under_5000ms' if count == 8 else 'warm_p95_under_1000ms'):
                                          max(durations) < 5000 if count == 8 else durations[int(.95 * (len(rows) - 1))] < 1000,
                                          'no_errors_or_cross_id_responses': True},
               'not_a_production_sla_or_capacity_claim': True}
    write(label + '_performance.json', {'summary': summary, 'requests': [{k: v for k, v in r.items() if k != 'body'} for r in rows]})
    if shutil.which('docker'):
        write(label + '_stats.json', json.loads('[' + ','.join(docker('stats', '--no-stream', '--format', '{{json .}}',
              *compose('ps', '-q').splitlines()).splitlines()) + ']'))
    print(json.dumps(summary, indent=2))


def state_check(label, expected):
    rows = [request(ROUTE + ['39353', '15592', '2374', '6978'][i % 4]) for i in range(12)]
    write(label + '_state.json', rows)
    assert all(row['status'] == expected for row in rows)
    assert all(headers(row, 'Cache-Control') == ['no-store'] for row in rows)
    assert all(len(headers(row, 'Content-Security-Policy')) == 1 for row in rows)
    if expected == 200:
        assert all(json.loads(row['body'])['gate_blocked'] is True and json.loads(row['body'])['scientific_approval'] is False for row in rows)
    else:
        assert all('"relationships":' not in row['body'] for row in rows)
    print(json.dumps({'scenario': label, 'requests': len(rows), 'expected_status': expected, 'passed': True}))


def fixture_check():
    cases = json.loads((OUT / 'reference-fixture.json').read_text())
    results = []
    for name, expected in cases.items():
        actual = request(ROUTE + expected['variation_id'] + f"?offset={expected['offset']}&limit={expected['limit']}")
        equal = actual['status'] == 200 and json.loads(actual['body']) == expected
        results.append({'case': name, 'status': actual['status'], 'equal': equal, 'body_sha256': actual['body_sha256']})
    write('fixture_equivalence.json', results)
    assert all(row['equal'] for row in results)
    print(json.dumps(results))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['setup', 'probe', 'performance', 'population', 'cold', 'state', 'fixtures'])
    parser.add_argument('--label', default='baseline')
    parser.add_argument('--expected', type=int, default=200)
    args = parser.parse_args()
    if args.action == 'setup': setup()
    elif args.action == 'probe': probe(args.label)
    elif args.action == 'state': state_check(args.label, args.expected)
    elif args.action == 'fixtures': fixture_check()
    else: performance(args.label, count=8 if args.action == 'cold' else 96, population=args.action == 'population')
