"""Technical scope review of descriptions and named non-gene entities; no gene credit."""
from __future__ import annotations

import hashlib
import json
import re

import pandas as pd

from data_transformation.ncbi_reconciliation import _source_ids

VERSION='annotation-applicability-v1'
COVERS=re.compile(r'covers ([1-9][0-9]*) genes, none of which curated to show dosage sensitivity')
SUBSET=re.compile(r'subset of ([1-9][0-9]*) genes: ([A-Za-z0-9._@-]+(?::[A-Za-z0-9._@-]+)*)')


def parse_description(text):
    if text in ('','-'):
        return 'missing_gene_annotation',None,[]
    match=COVERS.fullmatch(text)
    if match:
        return 'reported_gene_count_no_named_genes',int(match[1]),[]
    match=SUBSET.fullmatch(text)
    if match:
        names=match[2].split(':')
        if len(set(names))==len(names) and len(names)<=int(match[1]):
            return 'reported_gene_set_with_named_subset',int(match[1]),names
        return 'invalid_count_or_duplicate_named_subset',int(match[1]),names
    return 'unrecognized_annotation',None,[]


def build_review(fact,audit,genes,source,ncbi,manifest):
    if len(fact)!=len(source) or fact.variation_id.astype(str).tolist()!=source.variation_id.astype(str).tolist():
        raise ValueError('Applicability variant/source identity mismatch')
    if not fact.variant_key.is_unique or not set(audit.variant_key).issubset(set(fact.variant_key)):
        raise ValueError('Applicability audit identity mismatch')
    source_chr=dict(zip(fact.variant_key,source.chromosome.astype(str)))
    fact_chr=fact.set_index('variant_key').chromosome_key.to_dict()
    lookup={symbol:frame.to_dict('records') for symbol,frame in ncbi[ncbi.Symbol.isin(audit.loc[audit.ncbi_gene_type.ne(''),'source_identifier'])].groupby('Symbol')}
    named_symbols={symbol for text in audit.loc[audit.method.eq('non_gene_annotation'),'source_identifier'] for symbol in parse_description(text)[2]}
    by_symbol={symbol:frame for symbol,frame in genes[genes.gene_symbol.isin(named_symbols)].groupby('gene_symbol')}
    gene_hash=hashlib.sha256(genes.sort_values('gene_key').to_json(orient='records').encode()).hexdigest()
    descriptions=[];mentions=[];entities=[]
    common={'review_policy_version':VERSION,'reviewer':'Codex automated source scope classification',
            'decision_date':manifest['retrieved_utc'][:10],'independent_scientific_review':False,'quality_credit':False}
    for row in audit.itertuples():
        if row.method=='non_gene_annotation':
            kind,count,names=parse_description(row.source_identifier)
            descriptions.append({'variant_key':row.variant_key,'source_identifier':row.source_identifier,
                'description_class':kind,'reported_gene_count':count,'named_symbols_json':json.dumps(names),
                'complete_gene_set_established':False,'evidence_source':'retained ClinVar source annotation',**common})
            if kind=='reported_gene_set_with_named_subset':
                for symbol in names:
                    candidates=by_symbol.get(symbol,genes.iloc[:0])
                    matching=candidates[candidates.chromosome_key.eq(fact_chr[row.variant_key])]
                    key=matching.iloc[0].gene_key if len(candidates)==1 and len(matching)==1 else None
                    mentions.append({'variant_key':row.variant_key,'source_identifier':row.source_identifier,'mentioned_symbol':symbol,
                        'candidate_gene_key':key,'relationship':'source_named_subset_mention_only',
                        'evidence_status':'exact_unique_same_chromosome_symbol' if key is not None else 'unresolved_or_ambiguous_mention',
                        'reference_version':gene_hash,**common})
        if row.ncbi_gene_type not in ('biological-region','other','unknown'):
            continue
        records=lookup.get(row.source_identifier,[])
        status='reference_identity_unverified'
        ncbi_id='';entity_type=row.ncbi_gene_type
        if len(records)==1:
            record=records[0];ncbi_id=record['GeneID'];entity_type=record['type_of_gene']
            supplied=_source_ids(row.source_ncbi_gene_ids,r'[0-9]+')
            supplied_hgnc=_source_ids(row.source_hgnc_ids,r'HGNC:[0-9]+')
            ref_hgnc={item[len('HGNC:'):] for item in record['dbXrefs'].split('|') if re.fullmatch(r'HGNC:HGNC:[0-9]+',item)}
            if (supplied and supplied!={ncbi_id}) or (supplied_hgnc and supplied_hgnc!=ref_hgnc) or row.method in ('chromosome_conflict','conflicting_source_stable_ids','source_symbol_stable_id_conflict'):
                status='source_identifier_conflict'
            elif source_chr[row.variant_key] not in record['chromosome'].split('|'):
                status='source_chromosome_conflict'
            elif entity_type=='biological-region':
                status='exact_biological_region_annotation_verified'
            else:
                status='other_or_unknown_type_requires_model_review'
        entities.append({'variant_key':row.variant_key,'source_identifier':row.source_identifier,'ncbi_gene_id':ncbi_id,
            'entity_type':entity_type,'reference_source':manifest['url'],'reference_version':manifest['sha256'],
            'evidence_status':status,'relationship':'source_annotation_names_entity; functional_effect_unreviewed',
            'gene_projection_approved':False,**common})
    base=list(common)
    descriptions=pd.DataFrame(descriptions,columns=['variant_key','source_identifier','description_class','reported_gene_count','named_symbols_json','complete_gene_set_established','evidence_source',*base])
    descriptions['reported_gene_count']=descriptions.reported_gene_count.astype('Int64')
    mentions=pd.DataFrame(mentions,columns=['variant_key','source_identifier','mentioned_symbol','candidate_gene_key','relationship','evidence_status','reference_version',*base])
    mentions['candidate_gene_key']=mentions.candidate_gene_key.astype('Int64')
    entities=pd.DataFrame(entities,columns=['variant_key','source_identifier','ncbi_gene_id','entity_type','reference_source','reference_version','evidence_status','relationship','gene_projection_approved',*base])
    review=fact[['variant_key','gene_link_status']].copy()
    pending=audit[audit.decision.ne('approved')]
    for name,frame in [('pending_gene_tokens',pending),('description_tokens',descriptions),('named_subset_mentions',mentions),('entity_annotations',entities),('verified_biological_regions',entities[entities.evidence_status.eq('exact_biological_region_annotation_verified')])]:
        review[name]=review.variant_key.map(frame.groupby('variant_key').size()).fillna(0).astype(int)
    review['gene_scope_class']='gene_relationship_unestablished'
    review.loc[review.gene_link_status.eq('fully_resolved'),'gene_scope_class']='explicit_gene_annotations_complete'
    review.loc[review.verified_biological_regions.gt(0),'gene_scope_class']='mixed_gene_or_unresolved_and_region_annotations'
    no_genes=~review.variant_key.isin(audit.loc[audit.decision.eq('approved'),'variant_key'])
    review.loc[no_genes & review.verified_biological_regions.gt(0) & review.pending_gene_tokens.eq(review.verified_biological_regions),'gene_scope_class']='biological_region_annotation_only'
    review.loc[review.description_tokens.gt(0),'gene_scope_class']='descriptive_or_missing_gene_set_unestablished'
    review['acceptance_disposition']='technical_classification_only; independent_applicability_and_effect_review_required'
    for key,value in common.items():review[key]=value
    return descriptions,mentions,entities,review


def validate_review(fact,audit,genes,descriptions,mentions,entities,review):
    if not review.variant_key.is_unique or set(review.variant_key)!=set(fact.variant_key):
        raise ValueError('Applicability review must cover every variant exactly once')
    for frame,keys in [(descriptions,['variant_key','source_identifier']),(mentions,['variant_key','source_identifier','mentioned_symbol']),(entities,['variant_key','source_identifier'])]:
        if frame.duplicated(keys).any() or not set(frame.variant_key).issubset(set(fact.variant_key)):
            raise ValueError('Duplicate or invalid applicability relationship')
    expected=set(map(tuple,audit.loc[audit.method.eq('non_gene_annotation'),['variant_key','source_identifier']].to_numpy()))
    if expected!=set(map(tuple,descriptions[['variant_key','source_identifier']].to_numpy())):
        raise ValueError('Descriptive source token coverage mismatch')
    if descriptions.complete_gene_set_established.any() or entities.gene_projection_approved.any():
        raise ValueError('Applicability review cannot assert complete gene sets or gene projection')
    for frame in (descriptions,mentions,entities,review):
        if frame.quality_credit.any() or frame.independent_scientific_review.any() or not frame.review_policy_version.eq(VERSION).all():
            raise ValueError('Unapproved applicability credit or review policy')
    if not set(mentions.candidate_gene_key.dropna()).issubset(set(genes.gene_key)):
        raise ValueError('Invalid named gene candidate foreign key')
    expected_entities=set(map(tuple,audit.loc[audit.ncbi_gene_type.isin(['biological-region','other','unknown']),['variant_key','source_identifier']].to_numpy()))
    if expected_entities!=set(map(tuple,entities[['variant_key','source_identifier']].to_numpy())):
        raise ValueError('Entity source token coverage mismatch')
    known_genes=genes.set_index('gene_key')
    named=mentions[mentions.candidate_gene_key.notna()]
    if not named.mentioned_symbol.eq(named.candidate_gene_key.map(known_genes.gene_symbol)).all() or not named.variant_key.map(fact.set_index('variant_key').chromosome_key).eq(named.candidate_gene_key.map(known_genes.chromosome_key)).all():
        raise ValueError('Named candidate symbol/chromosome mismatch')
    entity_audit=entities.merge(audit[['variant_key','source_identifier','ncbi_gene_id','ncbi_gene_type','ncbi_reference_version']],on=['variant_key','source_identifier'],how='left',validate='one_to_one',suffixes=('','_audit'))
    if not entity_audit.ncbi_gene_id.eq(entity_audit.ncbi_gene_id_audit).all() or not entity_audit.entity_type.eq(entity_audit.ncbi_gene_type).all() or not entity_audit.reference_version.eq(entity_audit.ncbi_reference_version).all():
        raise ValueError('Entity audit provenance mismatch')
    for name,frame in [('pending_gene_tokens',audit[audit.decision.ne('approved')]),('description_tokens',descriptions),('named_subset_mentions',mentions),('entity_annotations',entities),('verified_biological_regions',entities[entities.evidence_status.eq('exact_biological_region_annotation_verified')])]:
        expected_counts=review.variant_key.map(frame.groupby('variant_key').size()).fillna(0).astype(int)
        if not review[name].eq(expected_counts).all():
            raise ValueError('Applicability summary count mismatch')
    if not review.set_index('variant_key').gene_link_status.equals(fact.set_index('variant_key').gene_link_status):
        raise ValueError('Applicability gene status mismatch')
    if not entities.loc[entities.evidence_status.eq('exact_biological_region_annotation_verified'),'entity_type'].eq('biological-region').all():
        raise ValueError('Only biological-region entities may receive this technical classification')
    for row in descriptions.itertuples():
        kind,count,names=parse_description(row.source_identifier)
        if row.description_class!=kind or json.loads(row.named_symbols_json)!=names or (None if pd.isna(row.reported_gene_count) else row.reported_gene_count)!=count:
            raise ValueError('Descriptive annotation parse mismatch')
    valid_mentions={(row.variant_key,row.source_identifier,symbol) for row in descriptions.itertuples() if row.description_class=='reported_gene_set_with_named_subset' for symbol in json.loads(row.named_symbols_json)}
    if valid_mentions!=set(map(tuple,mentions[['variant_key','source_identifier','mentioned_symbol']].to_numpy())):
        raise ValueError('Named subset mention coverage mismatch')
