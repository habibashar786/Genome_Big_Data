"""Fresh snapshots must be complete, immutable, and retry-safe; local alerts deduplicate."""
import json
import os
from types import SimpleNamespace

import pytest

from orchestration import fresh_pipeline, local_acceptance, local_alerts


@pytest.fixture
def prepared(tmp_path, monkeypatch):
    for key in ('GENOMEFLOW_ACCEPTANCE_NAMESPACE', 'GENOMEFLOW_DATA_LAKE_ROOT', 'GOLD_ROOT', 'MODEL_OUTPUT_DIR',
                'DATABASE_URL', 'MLFLOW_ENABLED', 'CLINVAR_MAX_ROWS', 'GTEX_FILE_MODE', 'CBIOPORTAL_GENE_PANEL', 'GENOMEFLOW_RECONCILE_REFERENCE_DIR','GENOMEFLOW_ENSEMBL_ARCHIVE_DIR','GENOMEFLOW_NCBI_REFERENCE_DIR','GENOMEFLOW_APPLICABILITY_REVIEW','GENOMEFLOW_STRUCTURAL_EFFECT_REVIEW'):
        monkeypatch.setenv(key, os.environ.get(key, ''))
    monkeypatch.setattr(local_acceptance, 'ROOT', tmp_path)
    monkeypatch.setattr(local_acceptance, 'source_hash', lambda: 'fixed-source')
    monkeypatch.setattr(local_alerts, 'ALERT_ROOT', tmp_path/'alerts')
    return fresh_pipeline.prepare('test_run')


def fetched(source, destination):
    destination.mkdir(parents=True)
    (destination/'data.txt').write_text(source)
    return {'rows': 1, 'endpoint': 'fixture://local'}


def test_atomic_snapshot_and_retry_reuses_committed_bytes(prepared):
    first = fresh_pipeline.ingest('test_run', 'ensembl', fetched)
    def forbidden(*args):
        raise AssertionError('Committed retry must not fetch again')
    second = fresh_pipeline.ingest('test_run', 'ensembl', forbidden)
    assert second['reused_committed_snapshot'] and first['hashes'] == second['hashes']


def test_partial_failure_never_publishes_and_retry_recovers(prepared):
    def interrupted(source, destination):
        fetched(source, destination)
        raise ConnectionError('controlled outage')
    with pytest.raises(ConnectionError):
        fresh_pipeline.ingest('test_run', 'clinvar', interrupted)
    root = fresh_pipeline.configure('test_run')
    assert not (root/'bronze/clinvar').exists()
    assert fresh_pipeline.ingest('test_run', 'clinvar', fetched)['rows'] == 1
    assert len(list((root.parent/'attempts/clinvar').iterdir())) == 1  # Failed attempt retained.


def test_corrupt_snapshot_fails_closed(prepared):
    fresh_pipeline.ingest('test_run', 'ensembl', fetched)
    root = fresh_pipeline.configure('test_run')
    (root/'bronze/ensembl/data.txt').write_text('corrupt')
    with pytest.raises(ValueError, match='hash mismatch'):
        fresh_pipeline.ingest('test_run', 'ensembl', fetched)


def test_all_sources_seal_to_manifest(prepared):
    for source in fresh_pipeline.SOURCES:
        fresh_pipeline.ingest('test_run', source, fetched)
    result = fresh_pipeline.seal('test_run')
    assert result['sources'] == 9
    root = fresh_pipeline.configure('test_run')
    start = json.loads((root.parent/'start.json').read_text())
    assert start['cached_inputs'] == local_acceptance.hashes(root/'bronze')


def test_seal_rejects_missing_source(prepared):
    with pytest.raises(FileNotFoundError):
        fresh_pipeline.seal('test_run')


def test_seal_rejects_predating_snapshot(prepared):
    for source in fresh_pipeline.SOURCES:
        fresh_pipeline.ingest('test_run', source, fetched)
    root = fresh_pipeline.configure('test_run')
    p = root/'bronze/ensembl/source_receipt.json'
    receipt = json.loads(p.read_text());receipt['retrieval_started_utc'] = '2000-01-01T00:00:00+00:00'
    p.write_text(json.dumps(receipt))
    with pytest.raises(ValueError, match='time verification'):
        fresh_pipeline.seal('test_run')


def test_unknown_source_rejected(prepared):
    with pytest.raises(ValueError, match='Unknown source'):
        fresh_pipeline.ingest('test_run', '../outside', fetched)


def test_local_callback_events_deduplicate_and_recover(prepared):
    ti = SimpleNamespace(dag_id='drill', run_id='test_run', task_id='source', try_number=1)
    context = {'ti': ti, 'exception': ConnectionError('sensitive detail excluded')}
    first = local_alerts.on_retry(context)
    assert local_alerts.on_retry(context)['id'] == first['id']
    ti.try_number = 2
    local_alerts.on_failure(context)
    local_alerts.on_success(context)
    records = [json.loads(p.read_text()) for p in local_alerts.ALERT_ROOT.glob('*.json')]
    assert {r['event'] for r in records} == {'retry', 'failure', 'recovered'}
    assert len(records) == 3 and all('sensitive' not in json.dumps(r) for r in records)
