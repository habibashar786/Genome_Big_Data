"""Isolated-only CPU and Server-Timing instrumentation; no production entrypoint."""
import contextvars
import cProfile
import hashlib
import io
import json
import os
import pstats
import time
from pathlib import Path

from api.context_review import build_context_review
from api.main import app as api_app
from api.routers import evidence

_span = contextvars.ContextVar('review_profile_span', default=None)
_build = evidence.build_context_review


def timed_build(*args, **kwargs):
    span = _span.get()
    started = time.perf_counter()
    if span is not None:
        span['dispatch_ms'] = (started - span['started']) * 1000
    try:
        return _build(*args, **kwargs)
    finally:
        if span is not None:
            span['build_ms'] = (time.perf_counter() - started) * 1000
            span['build_finished'] = time.perf_counter()


evidence.build_context_review = timed_build


class ProfileApp:
    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http':
            return await api_app(scope, receive, send)
        span = {'started': time.perf_counter()}
        token = _span.set(span)
        async def timed_send(message):
            if message['type'] == 'http.response.start':
                now = time.perf_counter()
                metrics = {'asgi': (now - span['started']) * 1000,
                           'dispatch': span.get('dispatch_ms', 0), 'build': span.get('build_ms', 0),
                           'serialize': (now - span.get('build_finished', now)) * 1000}
                message = {**message, 'headers': [*message.get('headers', []),
                    (b'server-timing', ', '.join(f'{name};dur={value:.3f}' for name, value in metrics.items()).encode())]}
            await send(message)
        try:
            await api_app(scope, receive, timed_send)
        finally:
            _span.reset(token)


app = ProfileApp()


def main():
    output = Path(os.environ.get('GENOMEFLOW_PROFILE_OUTPUT', '/perf-evidence'))
    prefix = os.environ.get('GENOMEFLOW_PROFILE_PREFIX', '')
    cases = [('39353', 0, 50), ('15592', 0, 50), ('2374', 0, 50), ('6978', 0, 50),
             ('3572', 0, 200), ('3572', 50, 50)]
    start = time.perf_counter()
    build_context_review(*cases[0])
    cold = (time.perf_counter() - start) * 1000
    records = []
    profiler = cProfile.Profile()
    profiler.enable()
    for _ in range(20):
        for case in cases:
            start = time.perf_counter()
            response = build_context_review(*case)
            built = time.perf_counter()
            body = response.model_dump_json().encode()
            records.append({'variation_id': case[0], 'offset': case[1], 'build_ms': (built-start)*1000,
                            'serialize_ms': (time.perf_counter()-built)*1000, 'bytes': len(body),
                            'body_sha256': hashlib.sha256(body).hexdigest()})
    profiler.disable()
    profiler.dump_stats(str(output / (prefix + 'reader-profile.prof')))
    stream = io.StringIO()
    pstats.Stats(profiler, stream=stream).sort_stats('cumulative').print_stats(50)
    (output / (prefix + 'reader-profile.txt')).write_text(stream.getvalue())
    (output / (prefix + 'reader-profile.json')).write_text(json.dumps({'cold_ms': cold, 'requests': records}, indent=2))
    print(stream.getvalue())


if __name__ == '__main__':
    main()
