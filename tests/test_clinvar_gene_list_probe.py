"""The evidence probe must reject incomplete responses and keep overlap unapproved."""
import pytest

from scripts.probe_clinvar_gene_lists import parse_records


def record(identifier='1', body=None):
    if body is None:
        body = '<ClassifiedRecord><SimpleAllele><GeneList><Gene Symbol="G1" Source="calculated" RelationshipType="genes overlapped by variant"/></GeneList></SimpleAllele></ClassifiedRecord>'
    return f'<VariationArchive VariationID="{identifier}">{body}</VariationArchive>'


def test_preserves_source_relationship_without_quality_credit():
    result = parse_records(f'<root>{record()}</root>'.encode(), ['1'])[0]
    assert result['relationship_counts'] == {'calculated: genes overlapped by variant': 1}
    assert result['quality_credit'] is False
    assert result['independent_scientific_review'] is False


@pytest.mark.parametrize('xml,ids', [
    ('<root/>', ['1']),
    (f'<root>{record()}{record()}</root>', ['1']),
    (f'<root>{record("2")}</root>', ['1']),
    (f'<root>{record(body="<IncludedRecord/>")}</root>', ['1']),
])
def test_incomplete_duplicate_unexpected_and_composite_records_fail(xml, ids):
    with pytest.raises(ValueError):
        parse_records(xml.encode(), ids)
