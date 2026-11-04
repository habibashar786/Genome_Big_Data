"""NCBI reference evidence must not turn regulatory regions or ambiguous IDs into genes."""
import hashlib
import json

import pandas as pd
import pytest
from test_gene_reconciliation import fixtures

from data_transformation.gene_reconciliation import bridge_coverage, reconcile_variants
from data_transformation.ncbi_reconciliation import (
    load_reference,
    refine,
    structural_review_buckets,
)


def inputs(annotation='UNKNOWN',**record):
    args=list(fixtures([annotation]));args[1]['chromosome']='1'
    fact,bridge,audit=reconcile_variants(*args)
    gene={'GeneID':'101','Symbol':annotation,'dbXrefs':'Ensembl:ENSG00000000001','chromosome':'1','type_of_gene':'ncRNA',**record}
    return [fact,bridge,audit,args[2],pd.DataFrame([gene]),args[4],args[1]]


def test_exact_ncbi_cross_reference_resolves_with_provenance():
    args=inputs();f,b,a=refine(*args)
    assert f.gene_key.tolist()==[1] and bridge_coverage(f,b,a,args[3]).all()
    assert a.iloc[0].method=='ncbi_exact_reference' and a.iloc[0].reference_version=='a'*64
    assert a.iloc[0].ncbi_gene_id=='101' and not a.iloc[0].independent_scientific_review


@pytest.mark.parametrize('kind',['biological-region','other','unknown','unexpected'])
def test_non_gene_and_unknown_types_never_receive_gene_credit(kind):
    f,b,a=refine(*inputs(type_of_gene=kind))
    assert f.gene_key.isna().all() and b.empty
    assert a.iloc[0].ncbi_review_status=='non_gene_entity_requires_applicability_review'


def test_ambiguous_ncbi_symbol_rejects_even_matching_ensembl_target():
    args=inputs();args[4]=pd.concat([args[4],args[4].assign(GeneID='102')])
    assert refine(*args)[2].iloc[0].ncbi_review_status=='ambiguous_ncbi_symbol'


@pytest.mark.parametrize('xref,status',[('Ensembl:ENSG99999999999','cross_reference_target_absent_locally'),('HGNC:HGNC:1','no_explicit_ensembl_cross_reference'),('Ensembl:ENSG00000000001|Ensembl:bad','malformed_ensembl_cross_reference'),('Ensembl:ENSG00000000001|Ensembl:ENSG00000000002','ambiguous_or_wrong_chromosome_cross_reference')])
def test_missing_malformed_or_ambiguous_targets_stay_pending(xref,status):
    _f,b,a=refine(*inputs(dbXrefs=xref));assert b.empty and a.iloc[0].ncbi_review_status==status


def test_source_geneid_conflict_blocks_reference_match():
    args=inputs();args[2]['source_ncbi_gene_ids']='999'
    assert refine(*args)[2].iloc[0].ncbi_review_status=='source_identifier_conflict_requires_review'


def test_source_hgnc_conflict_blocks_reference_match():
    args=inputs(dbXrefs='Ensembl:ENSG00000000001|HGNC:HGNC:1');args[2]['source_hgnc_ids']='HGNC:2'
    assert refine(*args)[1].empty


def test_ncbi_chromosome_and_gold_chromosome_both_must_agree():
    assert refine(*inputs(chromosome='2'))[1].empty
    args=inputs();args[0]['chromosome_key']=2
    assert refine(*args)[1].empty


def test_exact_cross_reference_can_disambiguate_current_symbol():
    args=inputs(annotation='AMB',dbXrefs='Ensembl:ENSG00000000003')
    assert refine(*args)[0].gene_key.tolist()==[3]


def test_preexisting_conflict_is_never_overridden():
    args=inputs();args[2]['method']='source_symbol_stable_id_conflict'
    assert refine(*args)[1].empty


def test_refinement_preserves_multi_token_scalar_and_source_identity():
    args=list(fixtures(['OLD1;UNKNOWN']));args[1]['chromosome']='1'
    f,b,a=reconcile_variants(*args)
    ref=pd.DataFrame([{'GeneID':'101','Symbol':'UNKNOWN','dbXrefs':'Ensembl:ENSG00000000001','chromosome':'1','type_of_gene':'ncRNA'}])
    f,b,a=refine(f,b,a,args[2],ref,args[4],args[1])
    assert f.gene_key.isna().all() and bridge_coverage(f,b,a,args[2]).all()
    bad=args[1].copy();bad['variation_id']='wrong'
    with pytest.raises(ValueError,match='identity'):
        refine(f,b,a,args[2],ref,args[4],bad)


def test_structural_buckets_keep_quality_credit_false():
    review=pd.DataFrame({'variant_key':[1,2,3],'quality_credit':False})
    audit=pd.DataFrame({'variant_key':[1,2,3],'decision':['approved','needs_review','needs_review'],'ncbi_gene_type':['','biological-region','ncRNA']})
    result=structural_review_buckets(review,audit)
    assert not result.quality_credit.any() and result.unresolved_gene_tokens.tolist()==[0,1,1]
    assert result.iloc[1].review_bucket=='non_gene_entity_applicability_and_structural_effect'


def test_ncbi_hash_and_taxon_identity_are_required(tmp_path):
    raw=b'#tax_id\tGeneID\tSymbol\n9606\t1\tG1\n'
    (tmp_path/'human_gene_reference.tsv').write_bytes(raw)
    (tmp_path/'manifest.json').write_text(json.dumps({'sha256':hashlib.sha256(raw).hexdigest()}))
    assert len(load_reference(tmp_path)[0])==1
    (tmp_path/'human_gene_reference.tsv').write_text('changed')
    with pytest.raises(ValueError,match='hash mismatch'):load_reference(tmp_path)


def test_species_named_download_filters_exact_human_taxon(monkeypatch,tmp_path):
    import gzip

    from data_transformation.ncbi_reconciliation import fetch_reference
    raw=b'#tax_id\tGeneID\tSymbol\tdbXrefs\tchromosome\ttype_of_gene\n9606\t1\tG1\tEnsembl:ENSG00000000001\t1\tncRNA\n63221\t2\tG1\tEnsembl:ENSG00000000002\t1\tncRNA\n'
    class Response:
        content=gzip.compress(raw)
        def __init__(self):self.headers={}
        def raise_for_status(self):pass
    monkeypatch.setattr('data_transformation.ncbi_reconciliation.requests.get',lambda *a,**kw:Response())
    destination=tmp_path/'reference'
    assert fetch_reference(destination)['rows']==1
    reference,manifest=load_reference(destination)
    assert reference.GeneID.tolist()==['1']
    assert manifest['upstream_rows']==2 and manifest['excluded_nonhuman_rows']==1
