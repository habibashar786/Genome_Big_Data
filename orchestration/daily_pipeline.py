"""Required, retryable tracking of immutable daily artifacts to local MLflow."""
from __future__ import annotations

import hashlib
import json
import logging
import os
import tempfile
from pathlib import Path

from orchestration import local_acceptance

DAG_ID = 'genomeflow_local_multiomic_daily_v1'
NAMESPACE = 'airflow-daily-20261022-v1'
EXPERIMENT = 'genomeflow-local-daily-v1'
ARTIFACTS = ('survival_classifier.joblib', '_model_metadata.json', 'evaluation_report.json',
             'explanation_background.csv', 'shap_summary.json', 'run_manifest.json')


def configure(run_id: str, namespace: str = NAMESPACE) -> Path:
    os.environ['GENOMEFLOW_ACCEPTANCE_NAMESPACE'] = namespace
    return local_acceptance.configure(run_id)


def stage(name: str, run_id: str):
    configure(run_id)
    return getattr(local_acceptance, name)(run_id)


def track(run_id: str, client=None, *, namespace=NAMESPACE, dag_id=DAG_ID,
          experiment_name=EXPERIMENT, source_mode='cached_bronze_replay',
          release_parent='7384e453ab1fd4b779bed6ec1fa149f3f9478016', extra_artifacts=()) -> dict:
    root = configure(run_id, namespace)
    directory = root/'gold/ml_models'
    if client is None:
        from mlflow import MlflowClient
        client = MlflowClient(tracking_uri=os.environ['MLFLOW_TRACKING_URI'])
    experiment = client.get_experiment_by_name(experiment_name)
    experiment_id = experiment.experiment_id if experiment else client.create_experiment(
        experiment_name, artifact_location='mlflow-artifacts:/'+experiment_name)
    key = hashlib.sha256((dag_id+':'+run_id).encode()).hexdigest()
    matches = client.search_runs([experiment_id], filter_string=f"tags.airflow_run_key = '{key}'")
    if len(matches) > 1:
        raise RuntimeError('Duplicate tracking identities require review')
    tags = {'airflow_dag_id': dag_id, 'airflow_run_id': run_id, 'airflow_run_key': key,
            'claim_level': 'exploratory_research_only', 'promotion_status': 'research_only_not_promoted',
            'source_mode': source_mode, 'release_parent': release_parent}
    run = matches[0] if matches else client.create_run(experiment_id, tags=tags, run_name=run_id)
    identity = run.info.run_id
    try:
        metadata = json.loads((directory/'_model_metadata.json').read_text())
        evaluation = json.loads((directory/'evaluation_report.json').read_text())
        start = json.loads((root.parent/'start.json').read_text())
        if matches and run.data.tags.get('source_sha256', start['source_sha256']) != start['source_sha256']:
            raise RuntimeError('Retry source differs from the original tracking run')
        for key, value in {**tags, 'source_sha256': start['source_sha256'],
                           'model_sha256': hashlib.sha256((directory/ARTIFACTS[0]).read_bytes()).hexdigest()}.items():
            client.set_tag(identity, key, value)
        params = {'expression_unit': 'RSEM_normalized', 'input_profile': 'multiomic',
                  'n_features': len(metadata['feature_names']), 'n_samples': evaluation['n_samples'],
                  'cv_folds': evaluation['cv_folds'], 'random_seed': evaluation['random_seed']}
        for key, value in params.items():
            client.log_param(identity, key, str(value))
        for key in ('roc_auc', 'accuracy', 'precision', 'recall', 'f1', 'brier_score'):
            client.log_metric(identity, key, float(evaluation[key]))
        hashes = {}
        with tempfile.TemporaryDirectory(dir=root.parent) as temporary:
            for name in (*ARTIFACTS, *extra_artifacts):
                artifact = directory/name
                digest = hashlib.sha256(artifact.read_bytes()).hexdigest()
                client.log_artifact(identity, str(artifact), artifact_path='model_artifacts')
                downloaded = Path(client.download_artifacts(identity, 'model_artifacts/'+name, temporary))
                if hashlib.sha256(downloaded.read_bytes()).hexdigest() != digest:
                    raise RuntimeError('MLflow artifact round-trip hash mismatch: '+name)
                hashes[name] = digest
        client.set_terminated(identity, status='FINISHED')
        persisted = client.get_run(identity)
        if persisted.info.status != 'FINISHED' or abs(persisted.data.metrics['roc_auc']-evaluation['roc_auc']) > 1e-12:
            raise RuntimeError('MLflow completion or evaluation persistence verification failed')
        receipt = {'run_id': identity, 'experiment_id': experiment_id, 'airflow_run_id': run_id,
                   'status': persisted.info.status, 'artifact_hashes': hashes,
                   'roc_auc': persisted.data.metrics['roc_auc'], 'artifact_round_trip_verified': True,
                   'model_promoted': False, 'reused_tracking_identity': bool(matches)}
        (root.parent/'mlflow_receipt.json').write_text(json.dumps(receipt, indent=2))
        return receipt
    except Exception:
        try:
            client.set_terminated(identity, status='FAILED')
        except Exception as error:  # noqa: BLE001
            logging.getLogger(__name__).warning('Could not mark tracking run failed: %s', error)
        raise


def verify(run_id: str, run_type: str, training: dict, tracking: dict) -> dict:
    root = configure(run_id)
    if tracking['status'] != 'FINISHED' or tracking['airflow_run_id'] != run_id:
        raise RuntimeError('A successful matching MLflow run is required')
    return local_acceptance.verify(run_id, run_type, training, evidence_dir=root.parent,
        schedule_control='Daily 00:00 UTC, catchup disabled, max_active_runs=1; required MLflow tracking')
