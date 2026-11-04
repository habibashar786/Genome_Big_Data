"""Stable source identifiers, structural candidate separation and retirement evidence."""
import hashlib
import json

import pandas as pd
import pytest
from test_gene_reconciliation import fixtures

from data_transformation.gene_reconciliation import reconcile_variants
from data_transformation.structural_reconciliation import (
    archive_review,
    structural_candidates,
)


def stable_inputs(annotation,ncbi,hgnc):
    args=list(fixtures([annotation]))
    args[1]['ncbi_gene_ids']=ncbi;args[1]['hgnc_ids']=hgnc
    args[3]['entrez_id']=['101','102']
    return args


def test_explicit_source_ids_resolve_nonstandard_annotation_without_guessing():
    fact,_,audit=reconcile_variants(*stable_inputs('old unparsed annotation','101','HGNC:1'))
    assert fact.iloc[0].gene_key==1
    assert audit.iloc[0].method=='clinvar_explicit_stable_ids'
    assert audit.iloc[0].source_ncbi_gene_ids=='101'


def test_conflicting_source_ids_reject_symbol_even_if_it_would_match():
    fact,_,audit=reconcile_variants(*stable_inputs('G1','101','HGNC:2'))
    assert fact.gene_key.isna().all() and audit.iloc[0].method=='conflicting_source_stable_ids'


def test_explicit_ids_disambiguate_current_duplicate_symbol():
    args=stable_inputs('AMB','101','HGNC:1')
    args[2].loc[args[2].gene_key.eq(1),'gene_symbol']='AMB'
    fact,_,audit=reconcile_variants(*args)
    assert fact.iloc[0].gene_key==1 and audit.iloc[0].method=='clinvar_explicit_stable_ids'


def test_placeholder_ids_never_create_links():
    fact,bridge,_=reconcile_variants(*stable_inputs('covers 10 genes','-1','-'))
    assert fact.gene_key.isna().all() and bridge.empty


def interval_inputs(starts,stops,builds=None):
    source=pd.DataFrame({'variation_id':[str(i) for i in range(len(starts))],'variant_type':'Deletion',
                         'start_grch38':starts,'stop_grch38':stops,'reference_build':builds or ['GRCh38']*len(starts)})
    fact=source[['variation_id']].assign(variant_key=range(1,len(source)+1),chromosome_key=1)
    genes=pd.DataFrame({'gene_key':[1,2],'chromosome_key':[1,2],'start_position':[100,100],'end_position':[200,200]})
    return fact,source,genes


def test_structural_overlap_is_inclusive_and_never_quality_credit():
    candidates,review=structural_candidates(*interval_inputs([50],[100]))
    assert candidates.gene_key.tolist()==[1]
    assert candidates.relationship.eq('coordinate_overlap_candidate_only').all()
    assert not review.quality_credit.any()


def test_invalid_short_and_oversized_intervals_are_explicitly_reviewed():
    candidates,review=structural_candidates(*interval_inputs([-1,100,1],[200,101,20000000]))
    assert candidates.empty
    assert set(review.status)=={'invalid_or_missing_interval','short_interval_not_structural_overlap_scope','long_interval_requires_capacity_review'}


def test_reference_build_conflict_does_not_create_candidate():
    candidates,review=structural_candidates(*interval_inputs([50],[200],['GRCh37']))
    assert candidates.empty and review.iloc[0].status=='reference_build_conflict'


def archive_fixture(tmp_path,records):
    raw=json.dumps(records).encode();(tmp_path/'archive_responses.json').write_bytes(raw)
    (tmp_path/'manifest.json').write_text(json.dumps({'sha256':hashlib.sha256(raw).hexdigest(),'url':'https://rest.ensembl.org/archive/id','retrieved_utc':'2026-10-23T00:00:00+00:00'}))
    queue=pd.DataFrame({'ensembl_gene_id':[r['id'] for r in records],'gene_symbol':'G1','decision':'needs_review'})
    return queue


def test_possible_replacement_does_not_remap_expression_even_at_perfect_score(tmp_path):
    queue=archive_fixture(tmp_path,[{'id':'OLD','type':'Gene','assembly':'GRCh38','is_current':'',
        'possible_replacement':[{'stable_id':'NEW','score':1.0}],'release':'100'}])
    result=archive_review(queue,tmp_path,pd.DataFrame({'ensembl_gene_id':['NEW']}))
    assert result.iloc[0].archive_status=='retired_single_possible_replacement'
    assert result.iloc[0].ensembl_gene_id=='OLD' and result.iloc[0].decision=='needs_review'
    assert result.iloc[0].application_status.startswith('not_applied')


def test_archive_classifies_retired_current_and_missing_records(tmp_path):
    queue=archive_fixture(tmp_path,[{'id':'A','type':'Gene','assembly':'GRCh38','is_current':'','possible_replacement':[]},
        {'id':'B','type':'Gene','assembly':'GRCh38','is_current':'1'}, {'id':'C','error':'not found'}])
    result=archive_review(queue,tmp_path,pd.DataFrame({'ensembl_gene_id':[]}))
    assert set(result.archive_status)=={'retired_no_replacement','current_identifier_absent_local_reference','archive_not_found'}


def test_archive_hash_and_identifier_coverage_are_required(tmp_path):
    queue=archive_fixture(tmp_path,[{'id':'A'}])
    queue.ensembl_gene_id='B'
    with pytest.raises(ValueError,match='exact pending'):
        archive_review(queue,tmp_path,pd.DataFrame({'ensembl_gene_id':[]}))
    (tmp_path/'archive_responses.json').write_text('changed')
    with pytest.raises(ValueError,match='hash mismatch'):
        archive_review(queue,tmp_path,pd.DataFrame({'ensembl_gene_id':[]}))


def test_asserted_stable_target_absent_locally_still_rejects_conflicting_symbol():
    args=stable_inputs('G1','101','HGNC:1')
    args[3].loc[args[3].hgnc_id.eq('HGNC:1'),'ensembl_gene_id']='ENSG_RETIRED'
    fact,_,audit=reconcile_variants(*args)
    assert fact.gene_key.isna().all()
    assert audit.iloc[0].method=='source_symbol_stable_id_conflict'


def test_archive_batch_omissions_remain_unverified_not_not_found(tmp_path):
    from data_transformation.structural_reconciliation import normalize_archive_batch
    rows=normalize_archive_batch(['A','B'],[{'id':'A','type':'Gene','assembly':'GRCh38','is_current':'1'}])
    assert rows[1]=={'id':'B','batch_response_omitted':True}
    queue=archive_fixture(tmp_path,rows)
    result=archive_review(queue,tmp_path,pd.DataFrame({'ensembl_gene_id':[]}))
    assert result.iloc[1].archive_status=='archive_batch_omitted_unverified'
    assert result.iloc[1].application_status.startswith('not_applied')


@pytest.mark.parametrize('rows',[[{'id':'WRONG'}],[{'id':'A'},{'id':'A'}],{'error':'failed'}])
def test_archive_batch_rejects_unexpected_duplicate_or_malformed_records(rows):
    from data_transformation.structural_reconciliation import normalize_archive_batch
    with pytest.raises(ValueError):
        normalize_archive_batch(['A'],rows)


def test_large_archive_server_error_uses_bounded_smaller_batches(monkeypatch):
    from data_transformation.structural_reconciliation import request_archive_batch
    calls=[]
    class Response:
        content=b'response'
        def __init__(self,ids):
            self.ids=ids;self.status_code=500 if len(ids)>50 else 200
        def raise_for_status(self):
            if self.status_code>=500:raise RuntimeError('upstream failure')
        def json(self):return [{'id':i} for i in self.ids]
    def post(url,json,timeout):
        calls.append(json['id']);return Response(json['id'])
    monkeypatch.setattr('data_transformation.structural_reconciliation.requests.post',post)
    attempts=[];ids=[str(i) for i in range(125)]
    rows=request_archive_batch(ids,attempts)
    assert [r['id'] for r in rows]==ids
    assert list(map(len,calls))==[125,50,50,25]
    assert [a['status'] for a in attempts]==[500,200,200,200]


def test_small_archive_server_failure_aborts_instead_of_becoming_omission(monkeypatch):
    from data_transformation.structural_reconciliation import request_archive_batch
    class Response:
        content=b'failed';status_code=500
        def raise_for_status(self):raise RuntimeError('upstream unavailable')
    monkeypatch.setattr('data_transformation.structural_reconciliation.requests.post',lambda *a,**k:Response())
    with pytest.raises(RuntimeError,match='upstream unavailable'):
        request_archive_batch(['A'],[])
