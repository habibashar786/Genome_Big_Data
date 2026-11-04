"""Evidence-backed identifiers, multi-gene cardinality and unchanged fail-closed quality."""
import hashlib
import json
from types import SimpleNamespace

import pandas as pd
import pytest

from data_quality.checks import check_gene_key_resolution
from data_transformation.gene_reconciliation import (
    bridge_coverage,
    expression_review,
    load_reference,
    reconcile_variants,
)


def fixtures(annotations):
    genes = pd.DataFrame({'gene_key': [1, 2, 3, 4, 5],
        'ensembl_gene_id': ['ENSG00000000001','ENSG00000000002','ENSG00000000003','ENSG00000000004','ENSG00000000005'],
        'gene_symbol': ['G1','G2','AMB','AMB','OTHER_CHR'], 'chromosome_key': [1,1,1,1,2]})
    reference = pd.DataFrame([
        {'status':'Approved','symbol':'G1','prev_symbol':'OLD1|CONFLICT','ensembl_gene_id':'ENSG00000000001','hgnc_id':'HGNC:1'},
        {'status':'Approved','symbol':'G2','prev_symbol':'CONFLICT','ensembl_gene_id':'ENSG00000000002','hgnc_id':'HGNC:2'},
    ])
    source = pd.DataFrame({'variation_id':[str(i) for i in range(len(annotations))], 'gene_symbol':annotations})
    fact = source[['variation_id']].assign(variant_key=range(1,len(source)+1), chromosome_key=1, gene_key=None)
    manifest = {'url':'https://reference.example/official.tsv','sha256':'a'*64,'retrieved_utc':'2026-10-23T00:00:00+00:00'}
    return fact, source, genes, reference, manifest


def test_multi_gene_links_keep_one_variant_and_no_preferred_scalar_gene():
    inputs = fixtures(['G1;G2','OLD1;G1','G1'])
    fact, bridge, audit = reconcile_variants(*inputs)
    assert len(fact)==3 and len(bridge)==4
    assert fact.iloc[:2].gene_key.isna().all() and fact.iloc[2].gene_key==1
    assert fact.source_gene_annotation.tolist()==['G1;G2','OLD1;G1','G1']
    assert bridge_coverage(fact,bridge,audit,inputs[2]).all()


def test_historical_symbol_uses_explicit_versioned_technical_audit():
    fact, bridge, audit = reconcile_variants(*fixtures(['OLD1']))
    assert fact.iloc[0].gene_key==1 and len(bridge)==1
    record = audit.iloc[0]
    assert record.method=='hgnc_exact_reference' and record.hgnc_id=='HGNC:1'
    assert record.reference_version=='a'*64 and record.decision=='approved'
    assert record.reviewer and not record.independent_scientific_review


def test_ambiguous_and_non_gene_annotations_are_never_guessed():
    inputs = fixtures(['AMB','CONFLICT','covers 10 genes','-','G1;MISSING','OTHER_CHR'])
    fact, bridge, audit = reconcile_variants(*inputs)
    assert fact.gene_key.isna().all() and len(bridge)==1
    assert not bridge_coverage(fact,bridge,audit,inputs[2]).any()
    assert {'ambiguous_current_symbol','ambiguous_reference_symbol','non_gene_annotation','unresolved_symbol','chromosome_conflict'}.issubset(set(audit.method))


def test_source_identity_mismatch_is_rejected():
    args = list(fixtures(['G1','G2']));args[0] = args[0].iloc[::-1]
    with pytest.raises(ValueError, match='identity'):
        reconcile_variants(*args)


def test_bridge_requires_complete_audit_and_valid_foreign_keys():
    args=fixtures(['G1;G2'])
    fact,bridge,audit=reconcile_variants(*args)
    with pytest.raises(ValueError, match='Audit source'):
        bridge_coverage(fact,bridge,audit.iloc[:1],args[2])
    broken=bridge.copy();broken.loc[0,'gene_key']=999
    with pytest.raises(ValueError,match='invalid bridge'):
        bridge_coverage(fact,broken,audit,args[2])


def test_stable_expression_identifiers_do_not_fall_back_to_symbols():
    genes=fixtures([])[2]
    expression=pd.DataFrame({'ensembl_gene_id':['OLD_ID','ENSG00000000001'],'gene_symbol':['G1','G1']})
    queue=expression_review(expression,genes)
    assert len(queue)==1 and queue.iloc[0].ensembl_gene_id=='OLD_ID'
    assert queue.iloc[0].decision=='needs_review'


def test_reference_content_hash_required(tmp_path):
    content=b'status\tsymbol\nApproved\tG1\n'
    (tmp_path/'hgnc_complete_set.tsv').write_bytes(content)
    (tmp_path/'manifest.json').write_text(json.dumps({'sha256':hashlib.sha256(content).hexdigest()}))
    assert len(load_reference(tmp_path)[0])==1
    (tmp_path/'hgnc_complete_set.tsv').write_bytes(b'changed')
    with pytest.raises(ValueError,match='hash mismatch'):
        load_reference(tmp_path)


@pytest.mark.parametrize(('annotations','expected'), [(['G1;G2'],'pass'), (['G1','G2','OLD1','covers 10 genes'],'fail')])
def test_quality_counts_all_variants_and_requires_complete_links(tmp_path,monkeypatch,annotations,expected):
    args=fixtures(annotations)
    fact,bridge,audit=reconcile_variants(*args)
    for name,frame in [('fact_variant',fact),('bridge_variant_gene',bridge),('variant_gene_audit',audit),('dim_gene',args[2])]:
        frame.to_parquet(tmp_path/(name+'.parquet'),index=False)
    monkeypatch.setattr('data_quality.checks.settings',SimpleNamespace(gold_root=tmp_path,silver_root=tmp_path/'silver'))
    check=check_gene_key_resolution()[0]
    assert check.status==expected and check.threshold==5
    if expected=='fail':assert check.actual_value==25
