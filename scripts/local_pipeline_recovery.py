"""Offline replay and non-destructive file recovery drill; never writes serving data.

Run with the local development Python and Java 17 configured. Retained datasets,
archives and models stay under ignored .tools; only safe receipts enter docs.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import time
import traceback
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / '.tools' / os.getenv('GENOMEFLOW_DRILL_NAME', 'pipeline-recovery-20261021')
EVIDENCE = ROOT / os.getenv('GENOMEFLOW_EVIDENCE_DIR', 'docs/project_management/evidence/pipeline_recovery_20261021')


def hashes(root):
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob('*')) if p.is_file()}


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    live = ROOT / 'data_lake'
    before = hashes(live)
    source_files = [p for folder in ('ml', 'data_transformation', 'data_ingestion', 'data_quality', 'analytics', 'api', 'scripts')
                    for p in (ROOT/folder).rglob('*.py')]
    def source_hash():
        return hashlib.sha256(''.join(f'{p.relative_to(ROOT).as_posix()}:{hashlib.sha256(p.read_bytes()).hexdigest()}\n'
            for p in sorted(source_files)).encode()).hexdigest()
    receipt = {'started_utc': datetime.now(timezone.utc).isoformat(),
               'scope': 'Offline existing Bronze replay; no fresh upstream ingestion, promotion or live-volume replacement',
               'code_head': subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip(),
               'working_tree_dirty': True, 'stages': []}
    receipt['input_profile'] = os.getenv('ML_INPUT_PROFILE', 'multiomic')
    receipt['source_sha256'] = source_hash()

    def stage(name, fn):
        start = time.perf_counter()
        try:
            result = fn()
            receipt['stages'].append({'name': name, 'status': 'passed',
                                      'seconds': round(time.perf_counter()-start, 3), 'result': result})
            print(name, 'passed', flush=True)
            (EVIDENCE/'pipeline_recovery_receipt.json').write_text(json.dumps(receipt, indent=2, default=str))
            return result
        except Exception as exc:  # noqa: BLE001 -- retain failure evidence at the drill boundary
            receipt['stages'].append({'name': name, 'status': 'failed',
                                      'seconds': round(time.perf_counter()-start, 3),
                                      'error': f'{type(exc).__name__}: {exc}'})
            traceback.print_exc()
            (EVIDENCE/'pipeline_recovery_receipt.json').write_text(json.dumps(receipt, indent=2, default=str))
            return None

    restored = WORK / 'restored'

    def recovery():
        assert not restored.exists(), 'Use a fresh drill destination'
        archive = WORK / 'data_lake.zip'
        with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as z:
            for relative in before:
                z.write(live / relative, relative)
        with zipfile.ZipFile(archive) as z:
            assert z.testzip() is None
            z.extractall(restored)
        assert hashes(restored) == before
        # Detect deliberate corruption in a disposable restored copy, then recover it.
        selected = next(iter(before))
        target = restored / selected
        target.write_bytes(target.read_bytes() + b'\nrecovery-drill-corruption')
        assert hashes(restored) != before
        with zipfile.ZipFile(archive) as z:
            target.write_bytes(z.read(selected))
        assert hashes(restored) == before
        return {'files': len(before), 'bytes': sum((live/p).stat().st_size for p in before),
                'archive_sha256': hashlib.sha256(archive.read_bytes()).hexdigest(),
                'byte_exact_restore': True, 'corruption_detected_and_repaired': True}

    if stage('data_lake_backup_restore', recovery) is None:
        raise RuntimeError('Recovery prerequisite failed; no pipeline run')
    (WORK / 'input_hashes.json').write_text(json.dumps(before, indent=2))
    replay = WORK / 'replay'
    assert not replay.exists(), 'Use a fresh replay destination'
    shutil.copytree(restored / 'bronze', replay / 'bronze')
    os.environ['GENOMEFLOW_DATA_LAKE_ROOT'] = str(replay)
    os.environ['DATABASE_URL'] = ''
    os.environ['MLFLOW_ENABLED'] = 'false'
    os.environ['GOLD_ROOT'] = str(replay / 'gold')
    os.environ['MODEL_OUTPUT_DIR'] = str(replay / 'gold/ml_models')
    import pandas as pd

    from analytics.run_views import main as views
    from data_quality.run_checks import main as dq
    from data_transformation import gold_builder
    from data_transformation.silver_promoters import (
        CBioPortalClinicalSilverPromoter,
        CBioPortalMutationSilverPromoter,
        ClinVarSilverPromoter,
        EnsemblSilverPromoter,
        GTExSilverPromoter,
    )
    from ml.feature_engineering import load_gold_tables
    from ml.run_pipeline import run_ml_pipeline

    prerequisites_passed = True
    for cls in (EnsemblSilverPromoter, ClinVarSilverPromoter, CBioPortalClinicalSilverPromoter,
                CBioPortalMutationSilverPromoter, GTExSilverPromoter):
        def promote(cls=cls):
            cls().run()
            lineage = json.loads((replay/'silver'/cls.source_name/'_lineage.json').read_text())
            return lineage
        if stage('silver_' + cls.source_name, promote) is None:
            prerequisites_passed = False

    def build_gold():
        gold_builder.main()
        return {p.stem: len(pd.read_parquet(p)) for p in (replay/'gold').glob('*.parquet')}
    if not prerequisites_passed:
        raise RuntimeError('Silver prerequisite failed; refusing downstream execution')
    if stage('gold_build', build_gold) is None:
        raise RuntimeError('Gold prerequisite failed; refusing downstream execution')

    def spark():
        from data_transformation.spark_clinvar_analytics import main as run
        run()
        output = pd.read_parquet(replay/'gold/spark_demo_gene_variant_burden.parquet')
        expected = len(pd.read_parquet(replay/'silver/clinvar'))
        assert int(output.total_variants.sum()) == expected
        return {'input_rows': expected, 'aggregate_rows': len(output), 'totals_reconcile': True}
    if os.getenv('GENOMEFLOW_SKIP_KNOWN_SPARK_FAILURE') == 'true':
        receipt['stages'].append({'name': 'spark_clinvar_analytics', 'status': 'blocked',
            'error': 'Prior actual attempt failed: Hadoop NativeIO$Windows.access0; see retained run-2.log'})
    else:
        spark_result = stage('spark_clinvar_analytics', spark)
        if spark_result is None:
            raise RuntimeError('Spark failed; refusing downstream execution')
    quality = stage('data_quality_gate', lambda: dq().model_dump(mode='json'))
    if quality is not None:
        if stage('analytics_views', views) is None:
            raise RuntimeError('Analytics prerequisite failed; refusing ML execution')
        def train():
            subjects, mutations, expression = load_gold_tables(replay/'gold')
            assert not subjects.empty and 'os_status' in subjects
            path = run_ml_pipeline(gold_dir=replay/'gold', output_dir=replay/'gold/ml_models')
            import joblib

            from ml.feature_engineering import create_feature_matrix
            X, _y, _ = create_feature_matrix(subjects, mutations, expression,
                input_profile=os.getenv('ML_INPUT_PROFILE', 'multiomic'))
            probabilities = joblib.load(path).predict_proba(X.iloc[:3])[:, 1]
            from ml.local_explanations import explain_local_prediction
            local_explanations = explain_local_prediction(joblib.load(path), X.iloc[:1], X)
            assert all(item['status'] == 'available' for item in local_explanations), local_explanations
            evaluation = json.loads((path.parent/'evaluation_report.json').read_text())
            return {'subjects': len(subjects), 'mutations': len(mutations), 'expression': len(expression),
                    'synthetic_fallback': False, 'sample_probabilities': probabilities.tolist(),
                    'roc_auc': evaluation.get('roc_auc'), 'promotion_status': 'research_only_not_promoted',
                    'input_contract': X.attrs['input_contract'],
                    'local_explanations': [{'method': e['method'], 'status': e['status']} for e in local_explanations],
                    'limitations': 'Clinical/mutation research profile only; multiomic needs subject-linked expression and independent scientific review.'}
        stage('ml_training_and_inference', train)
    receipt['live_data_unchanged'] = hashes(live) == before
    receipt['source_unchanged_during_run'] = source_hash() == receipt['source_sha256']
    receipt['completed_utc'] = datetime.now(timezone.utc).isoformat()
    receipt['passed'] = (all(s['status'] == 'passed' for s in receipt['stages'])
        and receipt['live_data_unchanged'] and receipt['source_unchanged_during_run'])
    (EVIDENCE/'pipeline_recovery_receipt.json').write_text(json.dumps(receipt, indent=2, default=str), encoding='utf-8')
    print(json.dumps({'passed': receipt['passed'], 'live_data_unchanged': receipt['live_data_unchanged']}))
    return 0 if receipt['passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
