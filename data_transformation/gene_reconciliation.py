"""Exact reference reconciliation with explicit variant/gene cardinality and audit rows."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

REFERENCE_URL = 'https://storage.googleapis.com/public-download-files/hgnc/tsv/tsv/hgnc_complete_set.txt'
REVIEWER = 'Codex automated exact-reference technical audit'
SYMBOL = re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]*')


def fetch_reference(destination: Path) -> dict:
    destination.mkdir(parents=True, exist_ok=False)
    response = requests.get(REFERENCE_URL, timeout=120)
    response.raise_for_status()
    path = destination/'hgnc_complete_set.tsv'
    path.write_bytes(response.content)
    frame = pd.read_csv(path, sep='\t', dtype=str).fillna('')
    if not {'hgnc_id', 'symbol', 'status', 'prev_symbol', 'ensembl_gene_id', 'entrez_id'}.issubset(frame):
        raise ValueError('HGNC reference schema mismatch')
    manifest = {'url': REFERENCE_URL, 'sha256': hashlib.sha256(response.content).hexdigest(),
                'retrieved_utc': datetime.now(timezone.utc).isoformat(),
                'last_modified': response.headers.get('Last-Modified'), 'etag': response.headers.get('ETag'),
                'independent_scientific_review': False}
    (destination/'manifest.json').write_text(json.dumps(manifest, indent=2))
    return {'rows': len(frame), 'endpoint': REFERENCE_URL, 'reference_sha256': manifest['sha256']}


def load_reference(directory: Path) -> tuple[pd.DataFrame, dict]:
    manifest = json.loads((directory/'manifest.json').read_text())
    path = directory/'hgnc_complete_set.tsv'
    if hashlib.sha256(path.read_bytes()).hexdigest() != manifest['sha256']:
        raise ValueError('HGNC reference hash mismatch')
    return pd.read_csv(path, sep='\t', dtype=str).fillna(''), manifest


def reconcile_variants(fact: pd.DataFrame, source: pd.DataFrame, genes: pd.DataFrame,
                       reference: pd.DataFrame, manifest: dict) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    # build_fact_variant preserves source row order; require a bijection before using it.
    if len(fact) != len(source) or fact.variation_id.astype(str).tolist() != source.variation_id.astype(str).tolist():
        raise ValueError('Variant/source row identity mismatch')
    known = genes.groupby('gene_symbol').gene_key.agg(set).to_dict()
    by_id = genes.set_index('ensembl_gene_id').to_dict('index')
    by_key = genes.set_index('gene_key').to_dict('index')
    candidates = {}
    for row in reference[reference.status.eq('Approved')].to_dict('records'):
        for field in ('symbol', 'prev_symbol'):
            for token in row[field].split('|'):
                if token:
                    candidates.setdefault(token, []).append((row['ensembl_gene_id'], row['hgnc_id'], field))
    stable = {}
    for record in reference[reference.status.eq('Approved')].to_dict('records'):
        target = record['ensembl_gene_id']
        for field, prefix in [('entrez_id', 'ncbi:'), ('hgnc_id', '')]:
            value = record.get(field, '')
            if value:
                stable.setdefault(prefix+value, set()).add(target)
    result = fact.copy()
    result['source_gene_annotation'] = source.gene_symbol.fillna('').astype(str).to_numpy()
    result['gene_key'] = pd.Series([None]*len(result), dtype='Int64')
    dim_version = 'dim_gene_logical_sha256:'+hashlib.sha256(genes.sort_values('gene_key').to_json(orient='records').encode()).hexdigest()
    audit = []
    ncbi_values = source.get('ncbi_gene_ids', pd.Series('', index=source.index)).fillna('').astype(str)
    hgnc_values = source.get('hgnc_ids', pd.Series('', index=source.index)).fillna('').astype(str)
    result['source_ncbi_gene_ids'] = ncbi_values.to_numpy()
    result['source_hgnc_ids'] = hgnc_values.to_numpy()
    for variant, text, chromosome, ncbi, hgnc in zip(result.variant_key, result.source_gene_annotation, result.chromosome_key, ncbi_values, hgnc_values):
        asserted_sets = []
        stable_status = 'not_supplied'
        for value, prefix, pattern in [(ncbi, 'ncbi:', r'[0-9]+'), (hgnc, '', r'HGNC:[0-9]+')]:
            raw_ids = [part.strip() for part in re.split(r'[;,|]', value) if part.strip() not in ('', '-', '-1', '0')]
            if raw_ids:
                options = [stable.get(prefix+part, set()) if re.fullmatch(pattern, part) else set() for part in raw_ids]
                if all(len(option) == 1 for option in options):
                    asserted_sets.append(set().union(*options))
                else:
                    stable_status = 'unresolved_or_ambiguous_stable_id'
        asserted = asserted_sets[0] if asserted_sets and all(value == asserted_sets[0] for value in asserted_sets) else set()
        if len(asserted_sets) > 1 and not asserted:
            stable_status = 'conflicting_source_stable_ids'
        elif asserted and stable_status == 'not_supplied':
            stable_status = 'consistent_explicit_stable_ids'
        if stable_status != 'consistent_explicit_stable_ids':
            asserted = set()
        for token in dict.fromkeys(text.split(';')):
            keys = known.get(token, set())
            gene_key, method, hgnc_id = None, 'unresolved_symbol', ''
            targets = {item[0] for item in candidates.get(token, [])}
            if not SYMBOL.fullmatch(token) or token == '-':
                method = 'non_gene_annotation'
            elif len(keys) == 1:
                gene_key, method = next(iter(keys)), 'exact_unique_current_symbol'
            elif len(keys) > 1:
                method = 'ambiguous_current_symbol'
            elif len(targets) == 1 and next(iter(targets)) in by_id:
                target = next(iter(targets))
                gene_key, method = by_id[target]['gene_key'], 'hgnc_exact_reference'
                hgnc_id = '|'.join(sorted({item[1] for item in candidates[token]}))
            elif len(targets) > 1:
                method = 'ambiguous_reference_symbol'
            explicit_keys = {by_id[target]['gene_key'] for target in asserted if target in by_id}
            if stable_status == 'conflicting_source_stable_ids':
                # Contradictory explicit identifiers cannot be hidden by a convenient symbol match.
                gene_key, method = None, stable_status
            elif asserted:
                if gene_key is not None and gene_key not in explicit_keys:
                    gene_key, method = None, 'source_symbol_stable_id_conflict'
                elif gene_key is None:
                    matches = keys & explicit_keys if keys else explicit_keys if len(asserted) == 1 else set()
                    if len(matches) == 1:
                        gene_key, method = next(iter(matches)), 'clinvar_explicit_stable_ids'
            if gene_key is not None and by_key[gene_key]['chromosome_key'] != chromosome:
                gene_key, method = None, 'chromosome_conflict'
            target_id = by_key[gene_key]['ensembl_gene_id'] if gene_key is not None else ''
            audit.append({'policy_version': 'gene-reconciliation-v2', 'variant_key': variant, 'source_identifier': token, 'identifier_type': 'gene_symbol',
                'gene_key': gene_key, 'proposed_ensembl_gene_id': target_id, 'method': method,
                'source_ncbi_gene_ids': ncbi, 'source_hgnc_ids': hgnc, 'source_stable_id_status': stable_status,
                'decision': 'approved' if gene_key is not None else 'needs_review', 'hgnc_id': hgnc_id,
                'reference_source': manifest['url'] if method in ('hgnc_exact_reference', 'clinvar_explicit_stable_ids') else 'run dim_gene',
                'reference_version': manifest['sha256'] if method in ('hgnc_exact_reference', 'clinvar_explicit_stable_ids') else dim_version, 'reviewer': REVIEWER,
                'decision_date': manifest['retrieved_utc'][:10], 'independent_scientific_review': False})
    audited = pd.DataFrame(audit)
    audited['gene_key'] = audited.gene_key.astype('Int64')
    bridge = audited[audited.decision.eq('approved')][['variant_key', 'gene_key', 'method']].drop_duplicates(['variant_key', 'gene_key'])
    grouped = audited.groupby('variant_key')
    complete = grouped.decision.agg(lambda values: values.eq('approved').all())
    unique_count = bridge.groupby('variant_key').gene_key.nunique()
    scalar_keys = bridge[bridge.variant_key.map(unique_count).eq(1)].set_index('variant_key').gene_key
    # Multi-token annotations never receive a preferred scalar gene, even if tokens converge.
    single = grouped.size().eq(1) & complete
    result['gene_key'] = result.variant_key.map(scalar_keys).where(result.variant_key.map(single)).astype('Int64')
    result['gene_link_status'] = result.variant_key.map(complete).map({True: 'fully_resolved', False: 'review_required'})
    return result, bridge.reset_index(drop=True), audited


def expression_review(expression: pd.DataFrame, genes: pd.DataFrame) -> pd.DataFrame:
    missing = expression[~expression.ensembl_gene_id.isin(genes.ensembl_gene_id)]
    return missing[['ensembl_gene_id', 'gene_symbol']].drop_duplicates().assign(
        decision='needs_review', method='absent_stable_id_in_current_reference',
        application_status='not_applied; no symbol fallback for stable identifiers')


def bridge_coverage(fact: pd.DataFrame, bridge: pd.DataFrame, audit: pd.DataFrame, genes: pd.DataFrame) -> pd.Series:
    if not fact.variant_key.is_unique or set(fact.variant_key) != set(audit.variant_key):
        raise ValueError('Audit must cover every variant exactly by identity')
    if audit.duplicated(['variant_key', 'source_identifier']).any():
        raise ValueError('Duplicate audit token')
    expected = {row.variant_key: set(row.source_gene_annotation.split(';')) for row in fact.itertuples()}
    actual = audit.groupby('variant_key').source_identifier.agg(set).to_dict()
    if expected != actual:
        raise ValueError('Audit source annotation mismatch')
    if bridge.duplicated(['variant_key', 'gene_key']).any() or not set(bridge.gene_key).issubset(set(genes.gene_key)):
        raise ValueError('Duplicate or invalid bridge gene key')
    approved = audit[audit.decision.eq('approved')]
    if approved.gene_key.isna().any() or audit.loc[~audit.decision.eq('approved'), 'gene_key'].notna().any():
        raise ValueError('Audit decision and gene key disagree')
    links = set(map(tuple, bridge[['variant_key', 'gene_key']].to_numpy()))
    if links != set(map(tuple, approved[['variant_key', 'gene_key']].to_numpy())):
        raise ValueError('Bridge and audit links disagree')
    return audit.groupby('variant_key').decision.agg(lambda values: values.eq('approved').all())
