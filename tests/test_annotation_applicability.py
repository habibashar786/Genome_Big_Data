"""Scope review must preserve source uncertainty, entity identity and unchanged gene credit."""
import json
from types import SimpleNamespace

import pandas as pd
import pytest
from test_gene_reconciliation import fixtures

from data_quality import checks
from data_transformation.annotation_applicability import (
    build_review,
    parse_description,
    validate_review,
)
from data_transformation.gene_reconciliation import reconcile_variants
from data_transformation.ncbi_reconciliation import refine


@pytest.mark.parametrize('text,kind,count,names',[
    ('-','missing_gene_annotation',None,[]),
    ('covers 10 genes, none of which curated to show dosage sensitivity','reported_gene_count_no_named_genes',10,[]),
    ('subset of 10 genes: G1:G2','reported_gene_set_with_named_subset',10,['G1','G2']),
    ('subset of 1 genes: G1:G2','invalid_count_or_duplicate_named_subset',1,['G1','G2']),
    ('subset of 2 genes: G1:G1','invalid_count_or_duplicate_named_subset',2,['G1','G1']),
    ('subset of 10 genes: G1 extra','unrecognized_annotation',None,[]),
    ('covers 0 genes, none of which curated to show dosage sensitivity','unrecognized_annotation',None,[]),
    ('PCDHB@','unrecognized_annotation',None,[])])
def test_descriptions_preserve_counts_without_inventing_gene_sets(text,kind,count,names):
    assert parse_description(text)==(kind,count,names)


def sample():
    args=list(fixtures(['subset of 10 genes: G1:G2','REGION','OTHER','G1','-']))
    args[1]['chromosome']='1'
    fact,bridge,audit=reconcile_variants(*args)
    reference=pd.DataFrame([{'Symbol':'REGION','GeneID':'101','dbXrefs':'-','chromosome':'1','type_of_gene':'biological-region'},
                            {'Symbol':'OTHER','GeneID':'102','dbXrefs':'-','chromosome':'1','type_of_gene':'other'}])
    fact,bridge,audit=refine(fact,bridge,audit,args[2],reference,args[4],args[1])
    tables=build_review(fact,audit,args[2],args[1],reference,args[4])
    return fact,audit,args[2],tables,args,reference


def test_named_subset_mentions_are_candidates_without_quality_credit():
    fact,audit,genes,tables,_,_=sample()
    desc,mentions,_entities,_review=tables
    assert mentions.candidate_gene_key.tolist()==[1,2]
    assert json.loads(desc.iloc[0].named_symbols_json)==['G1','G2']
    assert not desc.complete_gene_set_established.any()
    assert not any(frame.quality_credit.any() for frame in tables)
    assert fact.iloc[0].gene_link_status=='review_required'
    validate_review(fact,audit,genes,*tables)


def test_exact_biological_region_is_an_entity_annotation_without_gene_projection():
    _,_,_,(_,_,entities,review),_,_=sample()
    assert entities.iloc[0].evidence_status=='exact_biological_region_annotation_verified'
    assert not entities.gene_projection_approved.any()
    assert entities.iloc[1].evidence_status=='other_or_unknown_type_requires_model_review'
    assert review.iloc[1].gene_scope_class=='biological_region_annotation_only'
    assert review.iloc[3].gene_scope_class=='explicit_gene_annotations_complete'
    assert not review.independent_scientific_review.any()


@pytest.mark.parametrize('column,value,status',[('chromosome','2','source_chromosome_conflict'),('GeneID','999','source_identifier_conflict')])
def test_entity_identity_and_chromosome_conflicts_are_not_verified(column,value,status):
    fact,audit,genes,_,args,ref=sample()
    if column=='GeneID':audit.loc[audit.source_identifier.eq('REGION'),'source_ncbi_gene_ids']='101'
    ref.loc[ref.Symbol.eq('REGION'),column]=value
    entities=build_review(fact,audit,genes,args[1],ref,args[4])[2]
    assert entities.iloc[0].evidence_status==status


def test_source_row_mismatch_is_rejected():
    fact,audit,genes,_,args,ref=sample();args[1]['variation_id']='wrong'
    with pytest.raises(ValueError,match='identity'):
        build_review(fact,audit,genes,args[1],ref,args[4])


@pytest.mark.parametrize('which,column,value',[(0,'complete_gene_set_established',True),(1,'quality_credit',True),(2,'gene_projection_approved',True),(3,'independent_scientific_review',True),(3,'description_tokens',99),(2,'ncbi_gene_id','wrong'),(1,'candidate_gene_key',5)])
def test_corrupt_review_outputs_fail_closed(which,column,value):
    fact,audit,genes,tables,_,_=sample()
    tables[which].loc[tables[which].index[0],column]=value
    with pytest.raises(ValueError):validate_review(fact,audit,genes,*tables)


def test_missing_variant_or_source_token_is_rejected():
    fact,audit,genes,tables,_,_=sample()
    with pytest.raises(ValueError,match='every variant'):
        validate_review(fact,audit,genes,*tables[:3],tables[3].iloc[:-1])
    with pytest.raises(ValueError,match='coverage'):
        validate_review(fact,audit,genes,tables[0].iloc[:0],*tables[1:])


def test_required_missing_review_artifacts_fail_the_quality_check(tmp_path,monkeypatch):
    monkeypatch.setenv('GENOMEFLOW_APPLICABILITY_REVIEW','true')
    monkeypatch.setattr(checks,'settings',SimpleNamespace(gold_root=tmp_path))
    result=checks.check_annotation_applicability()
    assert len(result)==1 and result[0].status=='fail'


def test_fully_gene_annotated_input_has_valid_empty_review_relationships():
    args=list(fixtures(['G1']));args[1]['chromosome']='1'
    fact,bridge,audit=reconcile_variants(*args)
    reference=pd.DataFrame(columns=['Symbol','GeneID','dbXrefs','chromosome','type_of_gene'])
    fact,bridge,audit=refine(fact,bridge,audit,args[2],reference,args[4],args[1])
    tables=build_review(fact,audit,args[2],args[1],reference,args[4])
    assert all(frame.empty for frame in tables[:3])
    validate_review(fact,audit,args[2],*tables)
