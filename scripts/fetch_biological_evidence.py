"""Fetch bounded public source context into a new isolated, immutable supplement."""
import argparse
import hashlib
import json
import re
import time
import shutil
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

from data_ingestion.biological_evidence import extract_frequencies, variant_key, explicit_ensembl_targets
from data_ingestion.source_fetch import get_with_retries


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--gold', type=Path, required=True)
    parser.add_argument('--context', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--variation-ids', default='1108,655,6978,57,3572')
    parser.add_argument('--first', type=int, default=0)
    parser.add_argument('--sample', type=int, default=0, help='Evenly spaced records across the retained population')
    parser.add_argument('--centered-sample', action='store_true', help='Sample interval centers instead of repeating a previous endpoint grid')
    parser.add_argument('--baseline', type=Path)
    parser.add_argument('--workers', type=int, default=4)
    args = parser.parse_args()
    if args.output.exists() or not 0 <= args.first <= 1000 or not 0 <= args.sample <= 1000 or not 1 <= args.workers <= 4:
        parser.error('Use new output, bounded first/sample (0..1000) and workers (1..4)')
    args.output.mkdir(parents=True)
    raw_dir = args.output/'raw'
    raw_dir.mkdir()
    cache = {}
    failed, attempts = {}, []

    def fetch(url, text=False):
        if url in cache:
            return cache[url]
        if url in failed:
            raise requests.RequestException(failed[url])
        time.sleep(.12)
        response = get_with_retries(url, headers={'Accept': 'text/plain' if text else 'application/json', 'User-Agent': 'GenomeFlow-research-review/1.0'}, log=attempts)
        filename = hashlib.sha256(url.encode()+response.content).hexdigest()+'.json'
        (raw_dir/filename).write_bytes(response.content)
        provenance = {'url': response.url, 'retrieved_utc': datetime.now(timezone.utc).isoformat(),
                      'raw_file': 'raw/'+filename, 'sha256': hashlib.sha256(response.content).hexdigest(),
                      'etag': response.headers.get('ETag'), 'last_modified': response.headers.get('Last-Modified')}
        cache[url] = (response.text.strip() if text else response.json(), provenance)
        return cache[url]

    ensembl_release, ensembl_version_pin = fetch('https://rest.ensembl.org/info/data?content-type=application/json')
    reactome_release, reactome_version_pin = fetch('https://reactome.org/ContentService/data/database/version', text=True)
    fact = pd.read_parquet(args.gold/'fact_variant.parquet')
    chr_frame = pd.read_parquet(args.gold/'dim_chromosome.parquet')
    fact = fact.merge(chr_frame[['chromosome_key', 'chromosome']], on='chromosome_key', validate='many_to_one')
    fact = fact.rename(columns={'position_vcf': 'position', 'ref_allele_vcf': 'reference_allele', 'alt_allele_vcf': 'alternate_allele'})
    ids = set(args.variation_ids.split(',')) | set(fact.head(args.first).variation_id.astype(str))
    if args.sample:
        positions = ([round((i+.5)*(len(fact)-1)/args.sample) for i in range(args.sample)] if args.centered_sample
                     else [round(i*(len(fact)-1)/max(args.sample-1, 1)) for i in range(args.sample)])
        ids.update(fact.iloc[positions].variation_id.astype(str))
    baseline_records, baseline_manifest = {}, None
    if args.baseline:
        baseline_manifest = json.loads((args.baseline/'manifest.json').read_text())
        if baseline_manifest['gold_sha256'] != sha(args.gold/'fact_variant.parquet') or baseline_manifest['context_manifest_sha256'] != sha(args.context/'validation_summary.json'):
            raise ValueError('Baseline population/context mismatch')
        for vid, item in baseline_manifest['variants'].items():
            path = args.baseline/(vid+'.json')
            if sha(path) != item['sha256']:
                raise ValueError('Baseline artifact mismatch')
            previous = json.loads(path.read_text())
            baseline_records[vid] = previous
            ids.add(vid)
            for source in previous['sources']:
                same_release = (source['provider'] == 'Ensembl' and source['server_data_release'] == ensembl_release) or (source['provider'] == 'Reactome' and source['release'] == reactome_release)
                source_path = (args.baseline/source['raw_file']).resolve()
                if source_path.parent != (args.baseline/'raw').resolve():
                    raise ValueError('Baseline raw source path escapes its raw directory')
                if sha(source_path) != source['sha256']:
                    raise ValueError('Baseline raw source mismatch')
                if same_release:
                    target = (args.output/source['raw_file']).resolve()
                    if target.parent != raw_dir.resolve():
                        raise ValueError('Raw source destination escapes output directory')
                    shutil.copyfile(source_path, target)
                    cache[source['url']] = (json.loads(source_path.read_text()), source)
    if len(ids) > 1100 or not all(x.isdigit() for x in ids):
        raise ValueError('Invalid bounded population')
    annotations = pd.read_parquet(args.context/'annotations.parquet')
    relationships = pd.read_parquet(args.context/'relationships.parquet')
    context_manifest = json.loads((args.context/'validation_summary.json').read_text())
    for name in ['annotations.parquet', 'relationships.parquet']:
        if sha(args.context/name) != context_manifest['artifacts'][name]:
            raise ValueError('Context artifact hash mismatch')
    manifest = {'schema_version': 'biological-supplement-v1', 'scientific_approval': False, 'runtime_activation': False,
                'ensembl_release': ensembl_release, 'reactome_release': reactome_release,
                'version_provenance': [ensembl_version_pin, reactome_version_pin],
                'context_manifest_sha256': sha(args.context/'validation_summary.json'),
                'gold_sha256': sha(args.gold/'fact_variant.parquet'), 'variants': {}}
    manifest['baseline_manifest_sha256'] = sha(args.baseline/'manifest.json') if args.baseline else None
    manifest['selection'] = {'first': args.first, 'evenly_spaced_sample': args.sample, 'centered_sample': args.centered_sample,
                             'baseline_variants': len(baseline_records), 'total': len(ids)}
    # Prefetch unique provider URLs with bounded concurrency; errors remain cached as errors.
    urls = set()
    for _, row in fact[fact.variation_id.astype(str).isin(ids)].iterrows():
        rs = 'rs'+str(row.get('rsid', '')).removeprefix('rs')
        if re.fullmatch(r'rs[0-9]+', rs):
            urls.add(f'https://rest.ensembl.org/variation/human/{rs}?pops=1;content-type=application/json')
    selected_keys = annotations[annotations.variation_id.astype(str).isin(ids)].variant_key
    for _, group in relationships[relationships.variant_key.isin(selected_keys)].groupby('variant_key'):
        eligible = group[group.identity_status.eq('identified') & group.entity_type.eq('protein-coding')]
        for _, entity in eligible.head(5).iterrows():
            evidence = json.loads(entity.reference_evidence) if entity.reference_evidence else {}
            targets = explicit_ensembl_targets(evidence)
            if len(targets) == 1:
                urls.add(f'https://reactome.org/ContentService/data/mapping/Ensembl/{targets[0]}/pathways')
    pending = sorted(urls-set(cache))
    print(f'{len(ids)} variants; {len(pending)} fresh/retry URLs; {len(urls & set(cache))} verified source URLs reused', flush=True)
    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        futures = {executor.submit(fetch, url): url for url in pending}
        for index, future in enumerate(as_completed(futures), 1):
            url = futures[future]
            try:
                future.result()
            except (requests.RequestException, ValueError, KeyError) as error:
                failed[url] = str(error)
            if index % 20 == 0:
                print(f'{index}/{len(pending)} source URLs finished; {len(failed)} unavailable', flush=True)
    for index, vid in enumerate(sorted(ids, key=int), 1):
        selected = fact[fact.variation_id.astype(str).eq(vid)]
        if len(selected) != 1:
            raise ValueError('Requested variant missing or ambiguous: '+vid)
        row = selected.iloc[0].to_dict()
        key = variant_key(row)
        result = {'variation_id': vid, 'variant_key': key, 'status': 'captured', 'frequencies': [], 'pathways': [],
                  'issues': [], 'sources': [], 'scientific_approval': False, 'runtime_activation': False}
        if vid in baseline_records:
            result['prior_source_failures'] = [issue for issue in baseline_records[vid]['issues'] if '_unavailable:' in issue]
        rs = 'rs'+str(row.get('rsid', '')).removeprefix('rs')
        if re.fullmatch(r'rs[0-9]+', rs):
            try:
                data, pin = fetch(f'https://rest.ensembl.org/variation/human/{rs}?pops=1;content-type=application/json')
                pin = {**pin, 'provider': 'Ensembl', 'server_data_release': ensembl_release,
                       'population_dataset_release': None, 'license_url': 'https://www.ensembl.org/info/about/legal/disclaimer.html'}
                result['sources'].append(pin)
                if data.get('name') != rs:
                    result['issues'].append('rs_identity_redirect_requires_review')
                else:
                    rows, issues = extract_frequencies(data, key)
                    result['frequencies'] = [{**item, 'provenance': pin} for item in rows]
                    result['issues'] += issues
                if not result['frequencies']:
                    result['issues'].append('no_matched_population_observation; not evidence of absence')
            except (requests.RequestException, ValueError, KeyError) as error:
                result['issues'].append('ensembl_unavailable:'+str(error))
        else:
            result['issues'].append('no_usable_rsid')
        annotated = annotations[annotations.variation_id.astype(str).eq(vid)]
        if len(annotated) == 1:
            entities = relationships[relationships.variant_key.eq(annotated.iloc[0].variant_key)]
            eligible = entities[entities.identity_status.eq('identified') & entities.entity_type.eq('protein-coding')]
            result['pathway_entity_coverage'] = {'eligible': len(eligible), 'queried': 0, 'considered': min(5, len(eligible)), 'limit': 5}
            if len(eligible) < len(entities):
                result['issues'].append('Unresolved or non-protein source entities are not projected into Reactome gene pathways.')
            for _, entity in eligible.head(5).iterrows():
                evidence = json.loads(entity.reference_evidence) if entity.reference_evidence else {}
                targets = explicit_ensembl_targets(evidence)
                if len(targets) != 1:
                    result['issues'].append(f'pathway_exact_ensembl_target_unavailable:{entity.source_ordinal}')
                    continue
                try:
                    result['pathway_entity_coverage']['queried'] += 1
                    data, pin = fetch(f'https://reactome.org/ContentService/data/mapping/Ensembl/{targets[0]}/pathways')
                    pin = {**pin, 'provider': 'Reactome', 'release': reactome_release,
                           'license_url': 'https://reactome.org/license'}
                    result['sources'].append(pin)
                    for pathway in data:
                        if pathway.get('speciesName') != 'Homo sapiens' or not re.fullmatch(r'R-HSA-[0-9]+', pathway.get('stId', '')):
                            result['issues'].append('nonhuman_or_invalid_pathway_rejected')
                            continue
                        result['pathways'].append({'source_ordinal': int(entity.source_ordinal), 'ensembl_gene_id': targets[0],
                            'stable_id': pathway['stId'], 'stable_id_version': pathway.get('stIdVersion'),
                            'label': pathway['displayName'], 'is_inferred': pathway.get('isInferred'),
                            'is_in_disease': pathway.get('isInDisease'), 'provenance': pin,
                            'source_url': 'https://reactome.org/content/detail/'+pathway['stId']})
                except (requests.RequestException, ValueError, KeyError) as error:
                    result['issues'].append('reactome_unavailable:'+str(error))
        result['issues'].append('Cross-source release chronology and biological effect acceptance remain pending.')
        path = args.output/(vid+'.json')
        path.write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
        manifest['variants'][vid] = {'sha256': sha(path)}
        if index % 10 == 0:
            print(f'{index}/{len(ids)} variants captured', flush=True)
    # Version changes during the bounded acquisition fail publication.
    for url, expected, text_mode in [('https://rest.ensembl.org/info/data?content-type=application/json', ensembl_release, False),
                                     ('https://reactome.org/ContentService/data/database/version', reactome_release, True)]:
        cache.pop(url, None)
        actual, _ = fetch(url, text=text_mode)
        if actual != expected:
            raise ValueError('Source release changed during capture; snapshot not published')
    (args.output/'attempts.json').write_text(json.dumps(attempts, indent=2)+'\n', encoding='utf-8')
    manifest['attempts_sha256'] = sha(args.output/'attempts.json')
    (args.output/'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({'captured': len(ids), 'manifest_sha256': sha(args.output/'manifest.json'),
                      'frequencies': sum(len(json.loads((args.output/(vid+'.json')).read_text())['frequencies']) for vid in ids)}, indent=2))


if __name__ == '__main__':
    main()
