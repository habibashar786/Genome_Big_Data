"""Bounded public-source retries; permanent HTTP errors are not retried."""
import time
import requests


def get_with_retries(url, *, headers, timeout=12, attempts=2, log=None, get=requests.get, sleep=time.sleep):
    for attempt in range(1, attempts + 1):
        try:
            response = get(url, headers=headers, timeout=(8, timeout))
            if log is not None:
                log.append({'url': url, 'attempt': attempt, 'status': response.status_code})
            response.raise_for_status()
            return response
        except requests.RequestException as error:
            status = error.response.status_code if error.response is not None else None
            if log is not None:
                log.append({'url': url, 'attempt': attempt, 'error': str(error), 'http_status': status})
            if attempt == attempts or (status is not None and status != 429 and status < 500):
                raise
            retry_after = error.response.headers.get('Retry-After') if error.response is not None else None
            if retry_after and retry_after.isdigit() and float(retry_after) > 60:
                # Leave unavailable rather than retry before the provider's deadline.
                raise
            sleep(float(retry_after) if retry_after and retry_after.isdigit() else min(4, attempt))
