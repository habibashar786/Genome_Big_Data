"""Required scheduled tracking, retry identity and artifact-integrity acceptance."""
import json
import os
import shutil
from pathlib import Path
from types import SimpleNamespace

import pytest

from orchestration import daily_pipeline, local_acceptance


class Client:
    def __init__(self, directory):
        self.directory = directory
        self.run = None
        self.created = 0
        self.fail_upload = False
        self.corrupt_download = False

    def get_experiment_by_name(self, name):
        return SimpleNamespace(experiment_id='1')

    def search_runs(self, *args, **kwargs):
        return [self.run] if self.run else []

    def create_run(self, experiment, tags, run_name):
        self.created += 1
        self.run = SimpleNamespace(info=SimpleNamespace(run_id='r1', status='RUNNING'),
                                   data=SimpleNamespace(metrics={}, tags=tags, params={}))
        return self.run

    def set_tag(self, identity, key, value):
        self.run.data.tags[key] = value

    def log_param(self, identity, key, value):
        assert self.run.data.params.get(key, value) == value
        self.run.data.params[key] = value

    def log_metric(self, identity, key, value):
        self.run.data.metrics[key] = value

    def log_artifact(self, identity, artifact, artifact_path):
        if self.fail_upload:
            raise ConnectionError('Local tracking outage')
        shutil.copyfile(artifact, self.directory/Path(artifact).name)

    def download_artifacts(self, identity, path, destination):
        result = Path(destination)/Path(path).name
        shutil.copyfile(self.directory/Path(path).name, result)
        if self.corrupt_download:
            result.write_bytes(b'corrupt')
        return str(result)

    def set_terminated(self, identity, status):
        self.run.info.status = status

    def get_run(self, identity):
        return self.run


@pytest.fixture
def tracking(tmp_path, monkeypatch):
    for key in ('GENOMEFLOW_DATA_LAKE_ROOT', 'GOLD_ROOT', 'MODEL_OUTPUT_DIR', 'DATABASE_URL', 'MLFLOW_ENABLED'):
        monkeypatch.setenv(key, os.environ.get(key, ''))
    monkeypatch.setattr(local_acceptance, 'ROOT', tmp_path)
    monkeypatch.setenv('GENOMEFLOW_ACCEPTANCE_NAMESPACE', daily_pipeline.NAMESPACE)
    root = daily_pipeline.configure('scheduled_test')
    directory = root/'gold/ml_models'
    directory.mkdir(parents=True)
    for name in daily_pipeline.ARTIFACTS:
        (directory/name).write_text('{}')
    (directory/'_model_metadata.json').write_text(json.dumps({'feature_names': ['expr_rsem_TP53']}))
    (directory/'evaluation_report.json').write_text(json.dumps({'n_samples': 10, 'cv_folds': 5, 'random_seed': 42,
        **dict.fromkeys(('roc_auc', 'accuracy', 'precision', 'recall', 'f1', 'brier_score'), 0.7)}))
    (root.parent/'start.json').write_text(json.dumps({'source_sha256': 'abc'}))
    remote = tmp_path/'remote'
    remote.mkdir()
    return Client(remote), root


def test_tracking_round_trip_and_retry_reuses_run(tracking):
    client, root = tracking
    result = daily_pipeline.track('scheduled_test', client)
    assert result['status'] == 'FINISHED'
    assert len(result['artifact_hashes']) == 6
    second = daily_pipeline.track('scheduled_test', client)
    assert second['reused_tracking_identity'] and client.created == 1
    assert (root.parent/'mlflow_receipt.json').exists()


def test_outage_fails_task_then_retry_recovers_same_run(tracking):
    client, root = tracking
    client.fail_upload = True
    with pytest.raises(ConnectionError):
        daily_pipeline.track('scheduled_test', client)
    assert client.run.info.status == 'FAILED'
    assert not (root.parent/'mlflow_receipt.json').exists()
    client.fail_upload = False
    assert daily_pipeline.track('scheduled_test', client)['status'] == 'FINISHED'
    assert client.created == 1


def test_corrupt_artifact_rejected(tracking):
    client, _ = tracking
    client.corrupt_download = True
    with pytest.raises(RuntimeError, match='hash mismatch'):
        daily_pipeline.track('scheduled_test', client)
    assert client.run.info.status == 'FAILED'


def test_run_namespaces_isolated(tracking):
    _, root = tracking
    other = daily_pipeline.configure('another_day')
    assert root != other and daily_pipeline.NAMESPACE in str(other)


def test_namespace_traversal_rejected(monkeypatch):
    monkeypatch.setenv('GENOMEFLOW_ACCEPTANCE_NAMESPACE', '../../outside')
    with pytest.raises(ValueError, match='namespace'):
        local_acceptance.configure('test')
