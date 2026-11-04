"""Same deployment workloads with connection/header/body phase measurements."""
import argparse
import hashlib
import http.client
import ssl
import threading
import time
import urllib.request
from urllib.parse import urlsplit

import scripts.validate_context_deployment as validation

_original_urllib_request = validation.request


def measured_request(path, *, base=None, headers=None, method='GET'):
    target = urlsplit(base or validation.BASE)
    connection = http.client.HTTPConnection(target.hostname, target.port or 80, timeout=30)
    start = time.perf_counter()
    try:
        connection.connect()
        connected = time.perf_counter()
        connection.request(method, path, headers={'Host': '127.0.0.1', **(headers or {})})
        response = connection.getresponse()
        received = time.perf_counter()
        body = response.read()
        finished = time.perf_counter()
        return {'path': path, 'status': response.status, 'ms': (finished-start)*1000,
                'connect_ms': (connected-start)*1000, 'headers_ms': (received-connected)*1000,
                'body_ms': (finished-received)*1000, 'headers': list(response.headers.items()),
                'bytes': len(body), 'body_sha256': hashlib.sha256(body).hexdigest(), 'body': body.decode(errors='replace')}
    finally:
        connection.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['performance', 'population', 'cold', 'probe', 'fixtures', 'state'])
    parser.add_argument('--label', default='profiled')
    parser.add_argument('--client', choices=['phases', 'cold-urllib', 'initialized-urllib'], default='initialized-urllib')
    parser.add_argument('--count', type=int, default=96)
    parser.add_argument('--expected', type=int, default=200)
    args = parser.parse_args()
    context_events = []
    verification_states = []
    context_lock = threading.Lock()
    original_context = http.client._create_https_context
    def counted_context(*a, **kw):
        started = time.perf_counter()
        result = original_context(*a, **kw)
        with context_lock:
            context_events.append((time.perf_counter()-started)*1000)
            verification_states.append(result.verify_mode == ssl.CERT_REQUIRED and result.check_hostname)
        return result
    # HTTPSHandler calls this alias even for an HTTP-only default opener.
    http.client._create_https_context = counted_context
    initialized_ms = 0
    if args.client == 'initialized-urllib':
        start = time.perf_counter()
        urllib.request.install_opener(urllib.request.build_opener())
        initialized_ms = (time.perf_counter()-start)*1000
    validation.request = measured_request if args.client == 'phases' else _original_urllib_request
    if args.action == 'probe': validation.probe(args.label)
    elif args.action == 'fixtures': validation.fixture_check()
    elif args.action == 'state': validation.state_check(args.label, args.expected)
    else: validation.performance(args.label, count=8 if args.action == 'cold' else args.count, population=args.action == 'population', initialize_client=False)
    validation.write(args.label + '_client.json', {'client': args.client, 'initialization_outside_measurement_ms': initialized_ms,
        'ssl_context_creations': len(context_events), 'ssl_context_durations_ms': context_events,
        'tls_verification_disabled': False, 'created_contexts_verify_certificates': all(verification_states), 'counter_version': 2})
