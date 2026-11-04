"""Exact NCBI human reference review; region annotations never become gene links."""
from __future__ import annotations

import gzip
import hashlib
import io
import json
import re
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

URL='https://ftp.ncbi.nlm.nih.gov/gene/DATA/GENE_INFO/Mammalia/Homo_sapiens.gene_info.gz'
NON_GENE_TYPES={'biological-region','other','unknown'}
GENE_TYPES={'protein-coding','ncRNA','pseudo','tRNA','rRNA','snoRNA','snRNA','scRNA','miscRNA'}


def fetch_reference(destination: Path) -> dict:
    response=requests.get(URL,timeout=120);response.raise_for_status()
    frame=pd.read_csv(io.BytesIO(gzip.decompress(response.content)),sep='\t',dtype=str).fillna('')
    required={'#tax_id','GeneID','Symbol','dbXrefs','chromosome','type_of_gene'}
    if not required.issubset(frame):
        raise ValueError('NCBI human gene reference schema mismatch')
    upstream_rows=len(frame)
    frame=frame[frame['#tax_id'].eq('9606')].copy()
    if frame.empty or not frame.GeneID.is_unique:
        raise ValueError('NCBI human gene reference identity mismatch')
    destination.mkdir(parents=True,exist_ok=False)
    payload=frame[sorted(required)].to_csv(sep='\t',index=False).encode()
    (destination/'human_gene_reference.tsv').write_bytes(payload)
    manifest={'url':URL,'retrieved_utc':datetime.now(timezone.utc).isoformat(),
        'upstream_compressed_sha256':hashlib.sha256(response.content).hexdigest(),
        'sha256':hashlib.sha256(payload).hexdigest(),'last_modified':response.headers.get('Last-Modified'),
        'upstream_rows':upstream_rows,'excluded_nonhuman_rows':upstream_rows-len(frame),
        'scope':'exact taxonomy 9606; all current human GeneID/Symbol/dbXrefs/type/chromosome records; no synonym lookup'}
    (destination/'manifest.json').write_text(json.dumps(manifest,indent=2))
    return {'rows':len(frame),'endpoint':URL,'reference_sha256':manifest['sha256']}


def load_reference(directory: Path) -> tuple[pd.DataFrame,dict]:
    manifest=json.loads((directory/'manifest.json').read_text())
    raw=(directory/'human_gene_reference.tsv').read_bytes()
    if hashlib.sha256(raw).hexdigest()!=manifest['sha256']:
        raise ValueError('NCBI reference hash mismatch')
    frame=pd.read_csv(io.BytesIO(raw),sep='\t',dtype=str).fillna('')
    if not frame['#tax_id'].eq('9606').all() or not frame.GeneID.is_unique:
        raise ValueError('NCBI reference identity mismatch')
    return frame,manifest


def _source_ids(value,pattern):
    parts=[p.strip() for p in re.split(r'[;,|]',str(value)) if p.strip() not in ('','-','-1','0')]
    return set(parts) if all(re.fullmatch(pattern,p) for p in parts) else {'INVALID'}


def refine(fact,bridge,audit,genes,reference,manifest,source):
    if len(fact)!=len(source) or fact.variation_id.astype(str).tolist()!=source.variation_id.astype(str).tolist():
        raise ValueError('NCBI variant/source identity mismatch')
    result=fact.copy();audit=audit.copy()
    for column in ('ncbi_gene_id','ncbi_gene_type','ncbi_review_status','ncbi_reference_version'):
        audit[column]=''
    audit['policy_version']='gene-reconciliation-v3'
    pending_symbols=set(audit.loc[audit.decision.ne('approved'),'source_identifier'])
    relevant=reference[reference.Symbol.isin(pending_symbols)]
    lookup={symbol:frame.to_dict('records') for symbol,frame in relevant.groupby('Symbol')}
    gene_ids=genes.set_index('ensembl_gene_id').to_dict('index')
    chromosomes=result.set_index('variant_key').chromosome_key.to_dict()
    # chromosome_key is not assumed to encode a chromosome number. NCBI source
    # chromosome validation uses the labels retained in the aligned source frame.
    symbol_keys=genes.groupby('gene_symbol').gene_key.agg(set).to_dict()
    fact_chromosomes=dict(zip(result.variant_key,source.chromosome.astype(str)))
    for index,row in audit[audit.decision.ne('approved')].iterrows():
        records=lookup.get(row.source_identifier,[])
        audit.loc[index,'ncbi_reference_version']=manifest['sha256']
        status='exact_symbol_not_in_current_ncbi_reference'
        if len(records)>1:
            status='ambiguous_ncbi_symbol'
        elif len(records)==1:
            record=records[0];kind=record['type_of_gene'];ncbi=record['GeneID']
            audit.loc[index,['ncbi_gene_id','ncbi_gene_type']]=[ncbi,kind]
            xrefs=record['dbXrefs'].split('|')
            targets={item.split(':',1)[1] for item in xrefs if re.fullmatch(r'Ensembl:ENSG[0-9]+',item)}
            hgnc={item[len('HGNC:'):] for item in xrefs if re.fullmatch(r'HGNC:HGNC:[0-9]+',item)}
            supplied=_source_ids(row.source_ncbi_gene_ids,r'[0-9]+')
            supplied_hgnc=_source_ids(row.source_hgnc_ids,r'HGNC:[0-9]+')
            blocked=row.method in ('chromosome_conflict','conflicting_source_stable_ids','source_symbol_stable_id_conflict')
            if blocked or (supplied and supplied!={ncbi}) or (supplied_hgnc and supplied_hgnc!=hgnc):
                status='source_identifier_conflict_requires_review'
            elif kind not in GENE_TYPES:
                status='non_gene_entity_requires_applicability_review'
            elif any(item.startswith('Ensembl:') and not re.fullmatch(r'Ensembl:ENSG[0-9]+',item) for item in xrefs):
                status='malformed_ensembl_cross_reference'
            elif str(fact_chromosomes[row.variant_key]) not in record['chromosome'].split('|'):
                status='ncbi_source_chromosome_conflict'
            elif not targets:
                status='no_explicit_ensembl_cross_reference'
            elif not targets.issubset(gene_ids):
                status='cross_reference_target_absent_locally'
            else:
                matches={gene_ids[t]['gene_key'] for t in targets if gene_ids[t]['chromosome_key']==chromosomes[row.variant_key]}
                if row.source_identifier in symbol_keys:
                    matches &= symbol_keys[row.source_identifier]
                status='ambiguous_or_wrong_chromosome_cross_reference'
                if len(matches)==1:
                    key=next(iter(matches));target=next(t for t in targets if gene_ids[t]['gene_key']==key)
                    status='exact_ncbi_gene_cross_reference_approved'
                    audit.loc[index,['gene_key','proposed_ensembl_gene_id','method','decision','reference_source','reference_version','reviewer','decision_date','hgnc_id']]=[key,target,'ncbi_exact_reference','approved',manifest['url'],manifest['sha256'],'Codex automated exact-reference technical audit',manifest['retrieved_utc'][:10],'|'.join(sorted(hgnc))]
        audit.loc[index,'ncbi_review_status']=status
    audit['gene_key']=audit.gene_key.astype('Int64')
    bridge=audit[audit.decision.eq('approved')][['variant_key','gene_key','method']].drop_duplicates(['variant_key','gene_key']).reset_index(drop=True)
    grouped=audit.groupby('variant_key');complete=grouped.decision.agg(lambda s:s.eq('approved').all())
    single=grouped.size().eq(1)&complete
    scalar=bridge[bridge.variant_key.map(bridge.groupby('variant_key').gene_key.nunique()).eq(1)].set_index('variant_key').gene_key
    result['gene_key']=result.variant_key.map(scalar).where(result.variant_key.map(single)).astype('Int64')
    result['gene_link_status']=result.variant_key.map(complete).map({True:'fully_resolved',False:'review_required'})
    return result,bridge,audit


def structural_review_buckets(review,audit):
    result=review.copy()
    pending=audit[audit.decision.ne('approved')]
    counts=pending.groupby('variant_key').size()
    regions=pending[pending.ncbi_gene_type.isin(NON_GENE_TYPES)].groupby('variant_key').size()
    result['unresolved_gene_tokens']=result.variant_key.map(counts).fillna(0).astype(int)
    result['non_gene_entity_tokens']=result.variant_key.map(regions).fillna(0).astype(int)
    result['review_bucket']='explicit_gene_links_complete; structural_effect_unreviewed'
    result.loc[result.unresolved_gene_tokens.gt(0),'review_bucket']='unresolved_identifiers_and_structural_effect'
    result.loc[result.non_gene_entity_tokens.gt(0),'review_bucket']='non_gene_entity_applicability_and_structural_effect'
    result['quality_credit']=False
    return result
