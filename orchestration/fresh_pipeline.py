"""Fresh bounded source snapshots, atomic publication and isolated daily research."""
from __future__ import annotations

import json
import os
import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path

from orchestration import daily_pipeline, local_acceptance

DAG_ID = 'genomeflow_local_fresh_daily_v9'
NAMESPACE = 'airflow-fresh-20261023-v9'
EXPERIMENT = 'genomeflow-local-fresh-v9'
SOURCES = ('ensembl', 'clinvar', 'cbioportal_clinical', 'cbioportal_mutation', 'gtex_expression', 'cbioportal_expression', 'hgnc_reference', 'ensembl_archive_reference', 'ncbi_gene_reference')


def configure(run_id: str) -> Path:
    root = daily_pipeline.configure(run_id, NAMESPACE)
    os.environ['GENOMEFLOW_RECONCILE_REFERENCE_DIR'] = str(root/'bronze/hgnc_reference')
    os.environ['GENOMEFLOW_ENSEMBL_ARCHIVE_DIR'] = str(root/'bronze/ensembl_archive_reference')
    os.environ['GENOMEFLOW_NCBI_REFERENCE_DIR'] = str(root/'bronze/ncbi_gene_reference')
    os.environ['GENOMEFLOW_APPLICABILITY_REVIEW'] = 'true'
    os.environ['GENOMEFLOW_STRUCTURAL_EFFECT_REVIEW'] = 'true'
    os.environ['CLINVAR_MAX_ROWS'] = '50000'
    os.environ['GTEX_FILE_MODE'] = 'median_by_tissue'
    os.environ['CBIOPORTAL_GENE_PANEL'] = 'TP53,BRCA1,BRCA2,EGFR,KRAS,PIK3CA,PTEN,MYC,RB1,BRAF,ERBB2'
    return root


def prepare(run_id: str) -> str:
    root = configure(run_id)
    start_path = root.parent/'start.json'
    if start_path.exists():
        start = json.loads(start_path.read_text())
        if start['source_sha256'] != local_acceptance.source_hash():
            raise ValueError('Run code changed; refuse to reuse prepared inputs')
        return str(root)
    if root.exists():
        raise ValueError('Incomplete preparation requires review')
    root.mkdir(parents=True)
    (root/'bronze').mkdir()
    start_path.write_text(json.dumps({'prepared_utc': datetime.now(timezone.utc).isoformat(),
        'source_sha256': local_acceptance.source_hash(),
        'live_data_hashes': local_acceptance.hashes(local_acceptance.ROOT/'data_lake')}))
    return str(root)


def fetch_source(source: str, destination: Path) -> dict:
    """Invoke live connectors; this path never reads the retained source cache."""
    if source == 'ncbi_gene_reference':
        from data_transformation.ncbi_reconciliation import fetch_reference
        return fetch_reference(destination)
    if source == 'ensembl_archive_reference':
        from data_transformation.structural_reconciliation import (
            fetch_archive_reference,
        )
        return fetch_archive_reference(destination)
    if source == 'hgnc_reference':
        from data_transformation.gene_reconciliation import fetch_reference
        return fetch_reference(destination)
    if source == 'cbioportal_expression':
        from data_ingestion.patient_expression import fetch_patient_expression
        result = fetch_patient_expression(destination)
        result['snapshot_limitation'] = 'Clinical and molecular inputs fetched in this run; upstream release alignment and independent scientific review remain required.'
        (destination/'manifest.json').write_text(json.dumps(result, indent=2))
        return {'rows': result['rows'], 'endpoint': result['api_base'], 'unit': result['unit']}
    from data_ingestion.cbioportal_ingestor import (
        CBioPortalClinicalIngestor,
        CBioPortalMutationIngestor,
    )
    from data_ingestion.clinvar_ingestor import ClinVarIngestor
    from data_ingestion.config import settings
    from data_ingestion.ensembl_ingestor import EnsemblGeneReferenceIngestor
    from data_ingestion.gtex_ingestor import GTExExpressionIngestor
    connectors = {'ensembl': EnsemblGeneReferenceIngestor, 'clinvar': ClinVarIngestor,
                  'cbioportal_clinical': CBioPortalClinicalIngestor,
                  'cbioportal_mutation': CBioPortalMutationIngestor, 'gtex_expression': GTExExpressionIngestor}
    frame = connectors[source]().fetch()
    if source == 'clinvar' and not {'ncbi_gene_ids','hgnc_ids','start_grch38','stop_grch38'}.issubset(frame):
        raise ValueError('ClinVar stable identifier/interval columns required for fresh v9')
    if frame.empty:
        raise ValueError('Empty source snapshot: '+source)
    if source.startswith('cbioportal_') and set(frame.study_id) != set(settings.cbioportal_study_ids):
        raise ValueError('Incomplete configured study coverage: '+source)
    directory = destination/('ingestion_date='+datetime.now(timezone.utc).strftime('%Y-%m-%d'))
    directory.mkdir(parents=True)
    frame.to_parquet(directory/(source+'.parquet'), index=False)
    endpoints = {'ensembl': settings.ensembl_rest_base_url, 'clinvar': settings.clinvar_variant_summary_url,
                 'gtex_expression': settings.gtex_median_tpm_url}
    return {'rows': len(frame), 'endpoint': endpoints.get(source, settings.cbioportal_api_base_url),
            'scope': '50000 GRCh38 rows' if source == 'clinvar' else 'GTEx v8 tissue medians' if source == 'gtex_expression' else 'configured reference/studies/panel'}


def ingest(run_id: str, source: str, fetcher=None) -> dict:
    if source not in SOURCES:
        raise ValueError('Unknown source')
    root = configure(run_id)
    target = root/'bronze'/source
    receipt_path = target/'source_receipt.json'
    if receipt_path.exists():
        receipt = json.loads(receipt_path.read_text())
        actual = {k: v for k, v in local_acceptance.hashes(target).items() if k != 'source_receipt.json'}
        if actual != receipt['hashes']:
            raise ValueError('Published source hash mismatch')
        return {**receipt, 'reused_committed_snapshot': True}
    if target.exists():
        raise ValueError('Uncommitted source destination requires review')
    attempt = root.parent/'attempts'/source/uuid.uuid4().hex
    attempt.parent.mkdir(parents=True, exist_ok=True)
    started = datetime.now(timezone.utc).isoformat()
    details = (fetcher or fetch_source)(source, attempt)
    hashes = local_acceptance.hashes(attempt)
    if not hashes:
        raise ValueError('No downloaded source artifacts')
    receipt = {'source': source, 'retrieval_started_utc': started,
               'retrieved_utc': datetime.now(timezone.utc).isoformat(), 'mode': 'live_fetch',
               'hashes': hashes, **details}
    (attempt/'source_receipt.json').write_text(json.dumps(receipt, indent=2))
    # Publish within the verified run directory only; failed attempt directories are retained.
    attempt.resolve().relative_to(root.parent.resolve())
    target.resolve().relative_to(root.resolve())
    attempt.rename(target)
    return receipt


def seal(run_id: str) -> dict:
    root = configure(run_id)
    start_path = root.parent/'start.json'
    start = json.loads(start_path.read_text())
    sources = []
    for source in SOURCES:
        receipt = json.loads((root/'bronze'/source/'source_receipt.json').read_text())
        actual = {k: v for k, v in local_acceptance.hashes(root/'bronze'/source).items() if k != 'source_receipt.json'}
        if actual != receipt['hashes'] or receipt['mode'] != 'live_fetch' or receipt['retrieval_started_utc'] < start['prepared_utc']:
            raise ValueError('Fresh source integrity/time verification failed')
        sources.append(receipt)
    manifest = {'run_id': run_id, 'mode': 'fresh_bounded_live_fetch', 'sources': sources,
                'cross_release_review': 'required; retrieval date does not establish upstream release equivalence'}
    (root.parent/'fresh_source_manifest.json').write_text(json.dumps(manifest, indent=2))
    start['cached_inputs'] = local_acceptance.hashes(root/'bronze')
    start_path.write_text(json.dumps(start, indent=2))
    return {'sources': len(sources), 'mode': manifest['mode']}


def stage(name: str, run_id: str):
    root = configure(run_id)
    if name == 'train':
        result = local_acceptance.train(run_id)
        shutil.copyfile(root.parent/'fresh_source_manifest.json', root/'gold/ml_models/fresh_source_manifest.json')
        return result
    return getattr(local_acceptance, name)(run_id)


def track(run_id: str):
    return daily_pipeline.track(run_id, namespace=NAMESPACE, dag_id=DAG_ID, experiment_name=EXPERIMENT,
        source_mode='fresh_bounded_live_fetch', release_parent='240e612a8bf2ab62025f96cf07099e4116019dfb',
        extra_artifacts=('fresh_source_manifest.json',))


def verify(run_id: str, run_type: str, training: dict, tracking: dict):
    root = configure(run_id)
    if tracking['status'] != 'FINISHED' or tracking['airflow_run_id'] != run_id:
        raise ValueError('Matching successful tracking required')
    return local_acceptance.verify(run_id, run_type, training, evidence_dir=root.parent,
        schedule_control='Fresh daily 00:00 UTC; isolated atomic source snapshots, bounded retries and local alert files',
        limitations=['Fresh retrieval is bounded to 50000 ClinVar GRCh38 rows, GTEx v8 medians and three TCGA studies/driver panel.',
                     'Independent upstream release/build/callability and held-out study review remain open.',
                     'Research-only observed-outcome classifier; no automatic serving promotion.'])
