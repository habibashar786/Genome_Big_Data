import pandas as pd
from data_quality.assessment_candidate import assess


def inputs():
    return [pd.DataFrame({'variant_key':[1,2], 'source_entry_count':[1,0], 'capture_status':['captured','source_empty']}),
            pd.DataFrame({'variant_key':[1], 'source_ordinal':[1], 'identity_status':['conflict']}),
            pd.DataFrame({'variant_key':[1,2]}), pd.Series([False,False],index=[1,2])]


def test_review_readiness_does_not_approve_identity_or_release():
    r=assess(*inputs())
    assert r['review_output']['status']=='candidate_ready'
    assert r['accepted_identity']['status']=='blocked'
    assert r['legacy_gene_gate']['percent']==100
    assert not r['activation'] and r['overall_release']=='blocked'


def test_missing_relationship_blocks_review():
    a=inputs(); a[1]=a[1].iloc[:0]
    assert assess(*a)['review_output']['status']=='blocked'


def test_ordinal_corruption_blocks_review():
    a=inputs(); a[1].loc[0,'source_ordinal']=2
    assert assess(*a)['source_accounting']['status']=='fail'


def test_source_empty_must_match_zero_entries():
    a=inputs(); a[0].loc[1,'capture_status']='captured'
    assert assess(*a)['source_accounting']['status']=='fail'


def test_unknown_identity_state_blocks_review():
    a = inputs()
    a[1].loc[0, 'identity_status'] = 'accepted_by_guess'
    r = assess(*a)
    assert r['review_output']['status'] == 'blocked'
    assert 'unknown identity state' in r['source_accounting']['errors']


def test_technical_identity_pass_does_not_authorize_consumers():
    a = inputs()
    a[1].loc[0, 'identity_status'] = 'identified'
    r = assess(*a)
    assert r['accepted_identity']['status'] == 'technical_pass'
    assert r['scientific_review']['status'] == 'pending_reviewer'
    assert r['consumer_acceptance']['gene_analytics'] == 'not_authorized'
    assert not r['scientific_approval'] and not r['activation']


def test_missing_gene_coverage_state_blocks_review():
    a = inputs()
    a[3] = pd.Series([None, False], index=[1, 2], dtype='boolean')
    assert assess(*a)['review_output']['status'] == 'blocked'
