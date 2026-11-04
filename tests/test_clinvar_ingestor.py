"""
Unit test for the ClinVar ingestor.

Mocks the HTTP stream with an in-memory gzip buffer so this runs offline and
deterministically. Validates: GRCh38-only filtering, column renaming, and the
dev-tier CLINVAR_MAX_ROWS cap.
"""

from __future__ import annotations

import gzip
import io

from data_ingestion.clinvar_ingestor import _RENAME_MAP, ClinVarIngestor

_HEADER = "\t".join(_RENAME_MAP.keys())
_ROWS = [
    # variation_id, type, gene, sig, clin_sig_simple, review, phenotype, rsid, assembly, chrom, pos, ref, alt, submitters, evaluated
    "1\tSNV\tTP53\tPathogenic\t1\treviewed\tLi-Fraumeni\trs123\tGRCh38\t17\t7676154\tC\tT\t3\t2024-01-01",
    "2\tSNV\tBRCA1\tBenign\t0\treviewed\tHereditary cancer\trs456\tGRCh37\t17\t43091000\tG\tA\t2\t2023-06-01",
    "3\tSNV\tBRCA2\tPathogenic\t1\treviewed\tHereditary cancer\trs789\tGRCh38\t13\t32363000\tA\tG\t5\t2024-03-01",
]


def _make_gzip_stream(rows: list[str]) -> io.BytesIO:
    text = _HEADER + "\n" + "\n".join(rows) + "\n"
    buf = io.BytesIO()
    with gzip.GzipFile(fileobj=buf, mode="wb") as gz:
        gz.write(text.encode("utf-8"))
    buf.seek(0)
    return buf


class _FakeResponse:
    def __init__(self, raw: io.BytesIO) -> None:
        self.raw = raw


def test_fetch_keeps_only_grch38_and_renames_columns(monkeypatch):
    ingestor = ClinVarIngestor()
    monkeypatch.setattr(
        ingestor, "_open_stream", lambda: _FakeResponse(_make_gzip_stream(_ROWS))
    )

    df = ingestor.fetch()

    assert len(df) == 2  # rows 1 and 3 are GRCh38; row 2 (GRCh37) is dropped
    assert set(df["reference_build"]) == {"GRCh38"}
    assert set(df.columns) == set(_RENAME_MAP.values())
    assert set(df["gene_symbol"]) == {"TP53", "BRCA2"}


def test_fetch_respects_max_rows_cap(monkeypatch):
    ingestor = ClinVarIngestor()
    monkeypatch.setattr(
        ingestor, "_open_stream", lambda: _FakeResponse(_make_gzip_stream(_ROWS))
    )
    # `settings` is a frozen dataclass instance, so we can't mutate an attribute
    # on it directly — instead we rebind the module-level name to a small
    # stand-in with just the field this test needs (fetch() only reads
    # clinvar_max_rows once _open_stream itself is mocked).
    class _StubSettings:
        clinvar_max_rows = 1

    monkeypatch.setattr("data_ingestion.clinvar_ingestor.settings", _StubSettings())

    df = ingestor.fetch()

    assert len(df) == 1


def test_fetch_returns_empty_dataframe_when_no_grch38_rows(monkeypatch):
    grch37_only = [
        "9\tSNV\tXYZ\tBenign\t0\treviewed\tSomething\trs999\tGRCh37\t1\t100\tA\tG\t1\t2022-01-01",
    ]
    ingestor = ClinVarIngestor()
    monkeypatch.setattr(
        ingestor, "_open_stream", lambda: _FakeResponse(_make_gzip_stream(grch37_only))
    )

    df = ingestor.fetch()

    assert df.empty


def test_optional_stable_identifiers_and_intervals_are_retained(monkeypatch):
    extra_header = _HEADER+'\tGeneID\tHGNC_ID\tStart\tStop'
    raw=io.BytesIO(gzip.compress((extra_header+'\n'+_ROWS[0]+'\t7157\tHGNC:11998\t7676154\t7676154\n').encode()))
    ingestor=ClinVarIngestor()
    monkeypatch.setattr(ingestor,'_open_stream',lambda:_FakeResponse(raw))
    frame=ingestor.fetch()
    assert frame.iloc[0].ncbi_gene_ids=='7157' and frame.iloc[0].hgnc_ids=='HGNC:11998'
    assert frame.iloc[0].start_grch38=='7676154' and frame.iloc[0].stop_grch38=='7676154'
