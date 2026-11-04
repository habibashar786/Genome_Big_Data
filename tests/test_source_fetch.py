import requests
import pytest
from data_ingestion.source_fetch import get_with_retries


def response(status, retry_after=None):
    result = requests.Response()
    result.status_code = status
    result.url = 'https://example.org/source'
    if retry_after:
        result.headers['Retry-After'] = retry_after
    return result


def test_timeout_then_success_preserves_attempt_history():
    calls, sleeps, log = [], [], []
    def get(*args, **kwargs):
        calls.append(args)
        if len(calls) == 1:
            raise requests.ReadTimeout('temporary timeout')
        return response(200)
    assert get_with_retries('https://example.org', headers={}, get=get, sleep=sleeps.append, log=log).status_code == 200
    assert len(calls) == 2 and sleeps == [1]
    assert log[0]['attempt'] == 1 and log[-1]['status'] == 200


def test_permanent_not_found_is_not_retried():
    calls = []
    def get(*args, **kwargs):
        calls.append(args)
        return response(404)
    with pytest.raises(requests.HTTPError):
        get_with_retries('https://example.org', headers={}, get=get, sleep=lambda _: None)
    assert len(calls) == 1


def test_rate_limit_honors_bounded_retry_after():
    results, sleeps = iter([response(429, '45'), response(200)]), []
    get_with_retries('https://example.org', headers={}, get=lambda *a, **k: next(results), sleep=sleeps.append)
    assert sleeps == [45]


def test_long_retry_after_is_left_unavailable_without_early_retry():
    sleeps = []
    with pytest.raises(requests.HTTPError):
        get_with_retries('https://example.org', headers={}, get=lambda *a, **k: response(429, '120'), sleep=sleeps.append)
    assert not sleeps
