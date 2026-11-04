"""Cold snapshot CPU/phase profiling in isolated containers only."""
import cProfile
import hashlib
import io
import json
import os
import pstats
import time
from pathlib import Path

from api import context_review as reader


def main():
    output = Path(os.environ.get('COLD_PROFILE_OUTPUT', '/cold-evidence'))
    label = os.environ.get('COLD_PROFILE_LABEL', 'baseline')
    spans = []
    original_read = Path.read_bytes
    original_parquet = reader.pd.read_parquet
    original_selections = reader._row_selections
    def timed(name, function, *args, **kwargs):
        started = time.perf_counter()
        result = function(*args, **kwargs)
        spans.append({'phase': name, 'ms': (time.perf_counter() - started) * 1000})
        return result
    def read(path):
        return timed('read:' + path.name, original_read, path)
    Path.read_bytes = read
    reader.pd.read_parquet = lambda *a, **kw: timed('parquet_decode', original_parquet, *a, **kw)
    reader._row_selections = lambda *a, **kw: timed('row_selections', original_selections, *a, **kw)
    profiler = cProfile.Profile()
    started = time.perf_counter()
    profiler.enable()
    response = reader.build_context_review('39353')
    profiler.disable()
    elapsed = (time.perf_counter() - started) * 1000
    profile = output / (label + '-cold.prof')
    profiler.dump_stats(str(profile))
    stream = io.StringIO()
    pstats.Stats(profiler, stream=stream).sort_stats('cumulative').print_stats(60)
    (output / (label + '-cold.txt')).write_text(stream.getvalue())
    result = {'label': label, 'instrumented_cold_ms': elapsed, 'phases': spans,
              'gate_blocked': response.gate_blocked, 'scientific_approval': response.scientific_approval,
              'body_sha256': hashlib.sha256(response.model_dump_json().encode()).hexdigest(),
              'boundary': 'Fresh process request; application imports excluded; cProfile adds overhead; not HTTP qualification'}
    (output / (label + '-cold.json')).write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
