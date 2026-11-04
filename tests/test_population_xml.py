import xml.etree.ElementTree as ET
import json

import pandas as pd
import pytest

from scripts.validate_population_xml import parse_batch
from scripts.validate_population_xml import sha, validate, coordinate_status, source_locus_review
from scripts.rehearse_population_migration import copy


def xml(vid='1', body='<ClassifiedRecord><SimpleAllele/></ClassifiedRecord>'):
    return f'<VariationArchive VariationID="{vid}" Accession="VCV000000001" Version="1">{body}</VariationArchive>'


@pytest.mark.parametrize('payload,expected',[
    ('<root/>',['1']),
    ('<root>'+xml()+xml()+'</root>',['1']),
    ('<root>'+xml('2')+'</root>',['1']),
    ('<root>',['1']),
])
def test_rejects_missing_duplicate_unexpected_or_truncated(tmp_path,payload,expected):
    path=tmp_path/'response.xml';path.write_text(payload)
    with pytest.raises((ValueError, ET.ParseError)):
        parse_batch(path,expected)


def test_composite_is_retained_as_unsupported(tmp_path):
    path=tmp_path/'response.xml';path.write_text('<root>'+xml(body='<ClassifiedRecord><Haplotype/></ClassifiedRecord>')+'</root>')
    result=parse_batch(path,['1'])
    assert result[0]['supported'] is False
    assert result[0]['variation_id']=='1'


def test_included_record_retains_classification_links_without_inheriting_claims(tmp_path):
    body='<IncludedRecord><SimpleAllele><GeneList><Gene GeneID="12"/></GeneList></SimpleAllele><ClassifiedVariationList><ClassifiedVariation VariationID="99"/></ClassifiedVariationList></IncludedRecord>'
    path=tmp_path/'r.xml';path.write_text('<root>'+xml(body=body)+'</root>')
    result=parse_batch(path,['1'])[0]
    assert result['record_shape']=='IncludedRecord/SimpleAllele'
    assert result['supported']
    assert result['gene_contexts'][0]['scope']=='IncludedRecord/SimpleAllele'
    assert 'VariationID="99"' in result['included_classification_links_xml'][0]


def test_haplotype_component_locations_never_become_parent_locations(tmp_path):
    child='<SimpleAllele VariationID="2" AlleleID="3"><GeneList><Gene GeneID="12"/></GeneList><Location><SequenceLocation Assembly="GRCh38" Chr="1" start="10" stop="11"/></Location></SimpleAllele>'
    path=tmp_path/'r.xml';path.write_text('<root>'+xml(body=f'<ClassifiedRecord><Haplotype>{child}{child}</Haplotype></ClassifiedRecord>')+'</root>')
    result=parse_batch(path,['1'])[0]
    assert result['supported'] and result['locations']==[]
    assert [g['component_ordinal'] for g in result['gene_contexts']]==[1,2]
    assert result['components'][0]['component_variation_id']=='2'
    assert len(result['genes'])==2


def test_ambiguous_containers_and_genotypes_stay_unsupported(tmp_path):
    for body in ['<ClassifiedRecord><Genotype/></ClassifiedRecord>',
                 '<ClassifiedRecord><SimpleAllele/><Haplotype/></ClassifiedRecord>']:
        path=tmp_path/'r.xml';path.write_text('<root>'+xml(body=body)+'</root>')
        assert parse_batch(path,['1'])[0]['supported'] is False


@pytest.mark.parametrize('locations,expected',[
    ([{'Chr':'1','start':'10','stop':'11'}],'exact_start_stop'),
    ([{'Chr':'1','innerStart':'10','innerStop':'11'}],'exact_inner_bounds'),
    ([{'Chr':'1','outerStart':'10','outerStop':'11'}],'exact_outer_bounds'),
    ([{'Chr':'1','display_start':'10','display_stop':'11'}],'exact_display_bounds'),
    ([{'Chr':'2','start':'10','stop':'11'}],'chromosome_conflict'),
    ([{'Chr':'1','start':'12','stop':'13'}],'bounds_mismatch'),
    ([], 'component_locations_only'),
])
def test_coordinate_types_do_not_collapse_bounds_into_exact_positions(locations,expected):
    assert coordinate_status(locations,'1','10','11',True)==expected


def test_multiple_source_loci_are_not_selected_or_mislabelled_as_conflicts():
    locs=[{'Chr':c,'start':'10','stop':'11'} for c in ['X','Y']]
    result=source_locus_review(locs,[{'chromosome':c,'start':'10','stop':'11'} for c in ['X','Y']])
    assert result['status']=='multiple_source_loci_review'
    assert result['preferred_locus'] is None
    assert [r['match'] for r in result['loci']]==['exact_start_stop','exact_start_stop']


def test_duplicate_gene_entries_and_raw_vocabulary_are_preserved(tmp_path):
    gene='<Gene GeneID="12" Source="unfamiliar" RelationshipType="novel"/>'
    body=f'<ClassifiedRecord><SimpleAllele><GeneList>{gene}{gene}</GeneList></SimpleAllele></ClassifiedRecord>'
    path=tmp_path/'response.xml';path.write_text('<root>'+xml(body=body)+'</root>')
    result=parse_batch(path,['1'])[0]
    assert len(result['genes'])==2
    assert result['genes'][0]['RelationshipType']=='novel'


def test_copy_retains_quoted_json_and_nulls():
    frame=pd.DataFrame([{'id':1,'raw':'{"x":"a,b"}','empty':None}])
    text=copy(frame,'review_table')
    assert '"{""x"":""a,b""}"' in text
    assert '\\N' in text
    assert text.endswith('\\.\n')
    assert '\r' not in text


@pytest.mark.parametrize('gene,expected',[
    ('<Gene GeneID="12" Symbol="G1" Source="calculated" RelationshipType="within single gene"/>','identified'),
    ('<Gene GeneID="12" Symbol="WRONG" Source="calculated"/>','conflict'),
    ('',None),
])
def test_full_validator_keeps_release_review_and_handles_empty(tmp_path,gene,expected):
    root=tmp_path/'data';out=tmp_path/'out';out.mkdir()
    (root/'gold').mkdir(parents=True)
    (root/'bronze/clinvar').mkdir(parents=True)
    ref=root/'bronze/ncbi_gene_reference';ref.mkdir()
    pd.DataFrame([{'variation_id':'1','variant_key':1}]).to_parquet(root/'gold/fact_variant.parquet')
    pd.DataFrame([{'variation_id':'1','chromosome':'1','start_grch38':'10','stop_grch38':'11'}]).to_parquet(root/'bronze/clinvar/a.parquet')
    (root/'bronze/clinvar/source_receipt.json').write_text('{}')
    pd.DataFrame([{'#tax_id':'9606','GeneID':'12','Symbol':'G1','chromosome':'1','dbXrefs':'','type_of_gene':'protein-coding'}]).to_csv(ref/'human_gene_reference.tsv',sep='\t',index=False)
    (ref/'manifest.json').write_text(json.dumps({'sha256':sha(ref/'human_gene_reference.tsv')}))
    body=f'<ClassifiedRecord><SimpleAllele><GeneList>{gene}</GeneList><Location><SequenceLocation Assembly="GRCh38" Chr="1" start="10" stop="11"/></Location></SimpleAllele></ClassifiedRecord>'
    path=out/'batch_000000.xml';path.write_text('<root>'+xml(body=body)+'</root>')
    path.with_suffix('.json').write_text(json.dumps({'ids':['1'],'sha256':sha(path),'retrieved_utc':'2026-10-24T00:00:00Z'}))
    validate(out,root,{'policy_sha256':'a'*64})
    summary=json.loads((out/'validation_summary.json').read_text())
    assert summary['release_alignment_review_count']==1
    assert summary['gate_blocked'] is True
    assert summary['identity_states']==({expected:1} if expected else {})
    assert summary['coordinate_review_count']==0
    path.write_text('<root/>')
    with pytest.raises(ValueError,match='Batch hash changed'):
        validate(out,root,{'policy_sha256':'a'*64})
