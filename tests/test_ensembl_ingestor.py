"""
Unit test for the Ensembl gene reference ingestor.

Mocks the BioMart HTTP call so this test runs offline and deterministically —
we're validating our own parsing/filtering logic here, not Ensembl's uptime.
"""

from __future__ import annotations

import pandas as pd
import pytest

from data_ingestion.ensembl_ingestor import EnsemblGeneReferenceIngestor

_SAMPLE_TSV = (
    "Gene stable ID\tGene name\tChromosome/scaffold name\tGene start (bp)\t"
    "Gene end (bp)\tStrand\tGene type\n"
    "ENSG00000141510\tTP53\t17\t7661779\t7687550\t-1\tprotein_coding\n"
    "ENSG00000012048\tBRCA1\t17\t43044295\t43125483\t-1\tprotein_coding\n"
    "ENSG00000999999\tJUNK1\tCHR_HSCHR17_1_CTG5\t1\t100\t1\tprotein_coding\n"
)


def test_fetch_renames_columns_and_filters_scaffolds(monkeypatch):
    ingestor = EnsemblGeneReferenceIngestor()
    monkeypatch.setattr(ingestor, "_query_biomart", lambda: _SAMPLE_TSV)

    df = ingestor.fetch()

    expected_columns = {
        "ensembl_gene_id",
        "gene_symbol",
        "chromosome",
        "start_position",
        "end_position",
        "strand",
        "gene_biotype",
        "reference_build",
    }
    assert expected_columns.issubset(df.columns)

    # The unplaced-scaffold row (CHR_HSCHR17_1_CTG5) must be dropped
    assert len(df) == 2
    assert "JUNK1" not in df["gene_symbol"].values

    # Reference build is stamped on every row
    assert (df["reference_build"] == "GRCh38").all()


def test_fetch_raises_on_html_error_page(monkeypatch):
    ingestor = EnsemblGeneReferenceIngestor()
    monkeypatch.setattr(
        ingestor, "_query_biomart", lambda: (_ for _ in ()).throw(
            ValueError("BioMart returned an HTML page instead of TSV")
        )
    )
    with pytest.raises(ValueError, match="HTML page"):
        ingestor.fetch()
