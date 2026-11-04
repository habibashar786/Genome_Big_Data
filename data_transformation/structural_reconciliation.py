"""Structural overlap candidates and Ensembl retirement evidence; neither implies equivalence."""
from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

ARCHIVE_URL = 'https://rest.ensembl.org/archive/id'


def normalize_archive_batch(batch: list[str], rows: object) -> list[dict]:
    # The batch endpoint can omit IDs. Preserve this uncertainty explicitly;
    # it is not a not-found assertion and cannot supply a replacement.
    if not isinstance(rows, list) or any(not isinstance(r, dict) for r in rows):
        raise ValueError('Malformed Ensembl archive response')
    returned = [r.get('id') for r in rows]
    if len(set(returned)) != len(returned) or not set(returned).issubset(batch):
        raise ValueError('Unexpected or duplicate Ensembl archive identifiers')
    return rows + [{'id': identifier, 'batch_response_omitted': True}
                   for identifier in batch if identifier not in set(returned)]


def request_archive_batch(batch: list[str], attempts: list[dict]) -> list[dict]:
    response = requests.post(ARCHIVE_URL, json={'id': batch}, timeout=60)
    attempt = {'requested_ids': batch, 'status': response.status_code,
               'body_sha256': hashlib.sha256(response.content).hexdigest()}
    attempts.append(attempt)
    # A large archive request can fail upstream. One bounded subdivision layer
    # preserves errors and retries smaller requests; small-request failure aborts.
    if response.status_code >= 500 and len(batch) > 50:
        rows = []
        for offset in range(0, len(batch), 50):
            rows.extend(request_archive_batch(batch[offset:offset+50], attempts))
        return rows
    response.raise_for_status()
    rows = response.json()
    attempt['response'] = rows
    return normalize_archive_batch(batch, rows)


def fetch_archive_reference(destination: Path) -> dict:
    root = Path(os.environ['GENOMEFLOW_DATA_LAKE_ROOT'])
    genes = pd.read_parquet(next((root/'bronze/ensembl').rglob('ensembl.parquet')))
    expression = pd.read_parquet(next((root/'bronze/gtex_expression').rglob('gtex_expression.parquet')))
    ids = sorted(set(expression.ensembl_gene_id)-set(genes.ensembl_gene_id))
    destination.mkdir(parents=True, exist_ok=False)
    records=[]; raw_batches=[]
    for offset in range(0,len(ids),250):
        batch=ids[offset:offset+250]
        records.extend(request_archive_batch(batch, raw_batches))
    (destination/'raw_batch_responses.json').write_text(json.dumps(raw_batches,sort_keys=True))
    payload=json.dumps(records,sort_keys=True).encode()
    (destination/'archive_responses.json').write_bytes(payload)
    manifest={'url':ARCHIVE_URL,'retrieved_utc':datetime.now(timezone.utc).isoformat(),
              'sha256':hashlib.sha256(payload).hexdigest(),'requested_ids':ids,'requests':len(raw_batches),
              'raw_batch_sha256':hashlib.sha256((destination/'raw_batch_responses.json').read_bytes()).hexdigest(),
              'omitted_ids':sum(bool(r.get('batch_response_omitted')) for r in records),
              'application_policy':'possible replacements are review candidates, never automatic expression remaps'}
    (destination/'manifest.json').write_text(json.dumps(manifest,indent=2))
    return {'rows':len(records),'endpoint':ARCHIVE_URL,'reference_sha256':manifest['sha256']}


def archive_review(queue: pd.DataFrame, directory: Path, genes: pd.DataFrame) -> pd.DataFrame:
    manifest=json.loads((directory/'manifest.json').read_text())
    raw=(directory/'archive_responses.json').read_bytes()
    if hashlib.sha256(raw).hexdigest()!=manifest['sha256']:
        raise ValueError('Ensembl archive evidence hash mismatch')
    records=json.loads(raw)
    lookup={record['id']:record for record in records}
    if len(lookup)!=len(records) or set(lookup)!=set(queue.ensembl_gene_id):
        raise ValueError('Archive evidence does not cover the exact pending identifier set')
    rows=[]
    current=set(genes.ensembl_gene_id)
    for record in queue.to_dict('records'):
        item=lookup[record['ensembl_gene_id']]
        candidates=item.get('possible_replacement') or []
        if item.get('batch_response_omitted'):
            status='archive_batch_omitted_unverified'
        elif item.get('error'):
            status='archive_not_found'
        elif item.get('assembly')!='GRCh38' or item.get('type')!='Gene':
            status='archive_reference_or_type_conflict'
        elif str(item.get('is_current','')).lower() in ('1','true'):
            status='current_identifier_absent_local_reference'
        else:
            status='retired_no_replacement' if not candidates else 'retired_single_possible_replacement' if len(candidates)==1 else 'retired_multiple_possible_replacements'
        rows.append({**record,'archive_status':status,'archive_latest':item.get('latest'),
            'archive_release':str(item.get('release','')),'possible_replacements_json':json.dumps(candidates,sort_keys=True),
            'candidate_ids_present_local':json.dumps([r.get('stable_id') for r in candidates if r.get('stable_id') in current]),
            'reference_source':manifest['url'],'reference_version':manifest['sha256'],
            'reviewer':'Codex automated archive classification','decision_date':manifest['retrieved_utc'][:10],
            'independent_scientific_review':False,'application_status':'not_applied; possible replacement does not establish expression equivalence'})
    return pd.DataFrame(rows)


def structural_candidates(fact: pd.DataFrame, source: pd.DataFrame, genes: pd.DataFrame) -> tuple[pd.DataFrame,pd.DataFrame]:
    columns=['variant_key','gene_key','relationship','reference_build','coordinate_convention','reference_version']
    if len(fact)!=len(source) or fact.variation_id.astype(str).tolist()!=source.variation_id.astype(str).tolist():
        raise ValueError('Structural source identity mismatch')
    reference_version=hashlib.sha256(genes.sort_values('gene_key').to_json(orient='records').encode()).hexdigest()
    reviews=[];links=[]
    for index,row in enumerate(fact.itertuples()):
        raw=source.iloc[index]
        kind=str(raw.get('variant_type','')).lower()
        if not any(term in kind for term in ('deletion','duplication','copy number','inversion','indel')):
            continue
        start=pd.to_numeric(raw.get('start_grch38'),errors='coerce')
        stop=pd.to_numeric(raw.get('stop_grch38'),errors='coerce')
        status='overlap_review_only'
        if raw.get('reference_build') != 'GRCh38':
            status='reference_build_conflict'
        elif pd.isna(start) or pd.isna(stop) or start<1 or stop<start or not float(start).is_integer() or not float(stop).is_integer():
            status='invalid_or_missing_interval'
        elif stop-start+1<50:
            status='short_interval_not_structural_overlap_scope'
        elif stop-start+1>10000000:
            status='long_interval_requires_capacity_review'
        matches=genes.iloc[:0]
        if status=='overlap_review_only':
            matches=genes[genes.chromosome_key.eq(row.chromosome_key) & genes.start_position.le(stop) & genes.end_position.ge(start)]
            for key in matches.gene_key:
                links.append({'variant_key':row.variant_key,'gene_key':key,'relationship':'coordinate_overlap_candidate_only',
                              'reference_build':'GRCh38','coordinate_convention':'1-based inclusive','reference_version':reference_version})
        reviews.append({'variant_key':row.variant_key,'source_variant_type':kind,
            'source_start':None if pd.isna(start) else float(start),'source_stop':None if pd.isna(stop) else float(stop),
            'status':status,'overlap_gene_count':len(matches),'quality_credit':False,'independent_scientific_review':False,'reference_version':reference_version})
    return pd.DataFrame(links,columns=columns),pd.DataFrame(reviews,columns=['variant_key','source_variant_type','source_start','source_stop','status','overlap_gene_count','quality_credit','independent_scientific_review','reference_version'])
