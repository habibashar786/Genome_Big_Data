"""
Unit test for the GTEx expression ingestor.

Mocks the HTTP stream with a small in-memory GCT-format gzip fixture (version
line + dims line + real header, matching GTEx's actual file layout) so this
runs offline and deterministically.
"""

from __future__ import annotations

import gzip
import io

import pytest

from data_ingestion.gtex_ingestor import GTExExpressionIngestor

_GCT_FIXTURE = (
    "#1.2\n"
    "2\t3\n"
    "Name\tDescription\tWhole Blood\tMuscle - Skeletal\tLiver\n"
    "ENSG00000141510.11\tTP53\t12.3\t8.1\t15.0\n"
    "ENSG00000012048.23\tBRCA1\t3.4\t2.2\t1.9\n"
)


def _make_gzip_stream(text: str) -> io.BytesIO:
    buf = io.BytesIO()
    with gzip.GzipFile(fileobj=buf, mode="wb") as gz:
        gz.write(text.encode("utf-8"))
    buf.seek(0)
    return buf


class _FakeResponse:
    def __init__(self, raw: io.BytesIO) -> None:
        self.raw = raw


def test_fetch_strips_version_suffix_and_stamps_metadata(monkeypatch):
    ingestor = GTExExpressionIngestor()
    monkeypatch.setattr(
        ingestor, "_open_stream", lambda: _FakeResponse(_make_gzip_stream(_GCT_FIXTURE))
    )

    df = ingestor.fetch()

    assert list(df["ensembl_gene_id"]) == ["ENSG00000141510", "ENSG00000012048"]
    assert list(df["ensembl_gene_id_versioned"]) == ["ENSG00000141510.11", "ENSG00000012048.23"]
    assert list(df["gene_symbol"]) == ["TP53", "BRCA1"]
    assert (df["reference_build"] == "GRCh38").all()
    assert "Whole Blood" in df.columns  # tissue columns preserved as-is (wide format kept)


def test_invalid_file_mode_raises_on_construction(monkeypatch):
    # Simulate a bad env value via a stub settings object (the real `settings`
    # is a frozen dataclass, so individual attributes can't be monkeypatched in place).
    class _BadSettings:
        gtex_file_mode = "not_a_real_mode"

    monkeypatch.setattr("data_ingestion.gtex_ingestor.settings", _BadSettings())
    with pytest.raises(ValueError):
        GTExExpressionIngestor()


def test_fetch_raises_on_unexpected_columns(monkeypatch):
    ingestor = GTExExpressionIngestor()
    bad_fixture = "#1.2\n1\t2\nGeneID\tSampleA\nENSG1\t5.0\n"
    monkeypatch.setattr(
        ingestor, "_open_stream", lambda: _FakeResponse(_make_gzip_stream(bad_fixture))
    )
    with pytest.raises(ValueError, match="did not parse as expected"):
        ingestor.fetch()
