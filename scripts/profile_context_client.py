"""Profile the original urllib benchmark's first HTTP request."""
import cProfile
import io
import pstats
import urllib.request

from scripts.validate_context_deployment import OUT, ROUTE, request


def main():
    assert urllib.request._opener is None
    profiler = cProfile.Profile()
    profiler.enable()
    result = request(ROUTE + '39353')
    profiler.disable()
    stream = io.StringIO()
    pstats.Stats(profiler, stream=stream).sort_stats('cumulative').print_stats(35)
    (OUT / 'client-first-request-profile.txt').write_text(stream.getvalue())
    profiler.dump_stats(str(OUT / 'client-first-request.prof'))
    print(stream.getvalue())
    print('first_request_ms', result['ms'])


if __name__ == '__main__': main()
