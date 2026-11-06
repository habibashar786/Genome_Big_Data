"""Recapture staged recoveries with contemporaneous release pins into a new snapshot."""
import hashlib
import argparse
import json
import shutil
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from data_ingestion.biological_evidence import extract_frequencies
from data_ingestion.source_fetch import get_with_retries
from scripts.compare_biological_snapshots import read_snapshot


def main():
    base = Path('.tools/biological-evidence-expanded-20261104')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path('.tools/biological-evidence-recaptured-20261104'))
    parser.add_argument('--standard-query', action='store_true')
    parser.add_argument('--baseline', type=Path)
    parser.add_argument('--release-header-only', action='store_true', help='Request release JSON via Accept header without a format query')
    args = parser.parse_args()
    out = args.output
    if args.baseline:
        base = args.baseline
    probe = json.loads(Path('.tools/biological-source-probes-20261104/probe.json').read_text())
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    manifest, baseline_records = read_snapshot(base)
    if not args.baseline:
        assert sha(base/'manifest.json') == probe['baseline_manifest_sha256']
    assert not out.exists()
    shutil.copytree(base, out)
    (out/'manifest.json').unlink()
    attempts = []

    def fetch(url):
        response = get_with_retries(url, headers={'Accept': 'application/json', 'User-Agent': 'GenomeFlow-research-review/1.0'}, log=attempts, timeout=30 if '/info/data' in url else 12)
        payload = response.json()
        name = 'raw/'+hashlib.sha256(url.encode()+response.content).hexdigest()+'.json'
        (out/name).write_bytes(response.content)
        return payload, {'url': response.url, 'raw_file': name, 'sha256': sha(out/name),
                         'retrieved_utc': datetime.now(timezone.utc).isoformat(),
                         'etag': response.headers.get('ETag'), 'last_modified': response.headers.get('Last-Modified')}

    version_url = 'https://rest.ensembl.org/info/data?content-type=application/json'
    if args.release_header_only:
        version_url = 'https://rest.ensembl.org/info/data'
    try:
        release, before = fetch(version_url)
    except Exception:
        (out/'attempts.json').write_text(json.dumps(attempts, indent=2)+'\n')
        raise
    assert release == manifest['ensembl_release'], 'Release changed; baseline reuse requires a separate recapture'
    urls = [r['url'] for r in probe['results'] if 'raw_file' in r]
    if args.baseline:
        pending_ids = {c['variation_id'] for c in manifest['recapture']['changes'] if c['status'] == 'still_unavailable'}
        fact_ids = pd.read_parquet('.tools/airflow-fresh-20261023-v8/runs/94f1d592a7787780/data_lake/gold/fact_variant.parquet')
        pending_rs = set(fact_ids.loc[fact_ids.variation_id.astype(str).isin(pending_ids), 'rsid'].astype(str).str.removeprefix('rs'))
        urls = [url for url in urls if url.split('/human/rs')[1].split('?')[0] in pending_rs]
    if args.standard_query:
        urls = [url.replace(';content-type=', '&content-type=') for url in urls]
    def capture(url):
        try:
            payload, pin = fetch(url)
            return url, payload, pin, None
        except Exception as error:
            return url, None, None, str(error)
    with ThreadPoolExecutor(max_workers=4) as pool:
        responses = list(pool.map(capture, urls))
    try:
        end_release, after = fetch(version_url)
    except Exception:
        (out/'attempts.json').write_text(json.dumps(attempts, indent=2)+'\n')
        raise
    assert end_release == release, 'Source release changed during capture'
    fact = pd.read_parquet('.tools/airflow-fresh-20261023-v8/runs/94f1d592a7787780/data_lake/gold/fact_variant.parquet')
    changes = []
    for vid, item in manifest['variants'].items():
        assert sha(base/(vid+'.json')) == item['sha256']
        row = json.loads((base/(vid+'.json')).read_text())
        row['prior_source_failures'] = [i for i in row['issues'] if '_unavailable:' in i]
        for url, payload, pin, error in responses:
            rs = url.split('/human/')[1].split('?')[0]
            matching = fact.loc[fact.variation_id.astype(str).eq(vid), 'rsid'].astype(str).str.removeprefix('rs')
            if not matching.eq(rs[2:]).any():
                continue
            if error:
                row['issues'] = [i for i in row['issues'] if not i.startswith('ensembl_unavailable:')]
                row['issues'].append('ensembl_unavailable:'+error)
                changes.append({'variation_id': vid, 'status': 'still_unavailable', 'error': error})
                continue
            assert not row['frequencies'], 'Do not overwrite existing successful observations'
            normalized, issues = extract_frequencies(payload, row['variant_key']) if payload.get('name') == rs else ([], ['rs_identity_redirect_requires_review'])
            provenance = {**pin, 'provider': 'Ensembl', 'server_data_release': release,
                          'population_dataset_release': None, 'license_url': 'https://www.ensembl.org/info/about/legal/disclaimer.html'}
            row['sources'].append(provenance)
            row['issues'] = [i for i in row['issues'] if not i.startswith('ensembl_unavailable:')] + issues
            if not normalized:
                row['issues'].append('no_matched_population_observation; not evidence of absence')
            row['frequencies'] = [{**r, 'provenance': provenance} for r in normalized]
            changes.append({'variation_id': vid, 'frequency_rows': len(normalized), 'issues': issues, 'status': 'recaptured'})
        (out/(vid+'.json')).write_text(json.dumps(row, indent=2)+'\n')
        item['sha256'] = sha(out/(vid+'.json'))
    (out/'attempts.json').write_text(json.dumps(attempts, indent=2)+'\n')
    manifest['attempts_sha256'] = sha(out/'attempts.json')
    manifest['baseline_manifest_sha256'] = sha(base/'manifest.json')
    manifest['version_provenance'] += [before, after]
    manifest['recapture'] = {'release_before': before, 'release_after': after, 'changes': changes}
    (out/'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
    print(json.dumps({'manifest_sha256': sha(out/'manifest.json'), 'changes': changes}, indent=2))


if __name__ == '__main__':
    main()
