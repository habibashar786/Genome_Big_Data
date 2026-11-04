"""Rebuild reconciliation and quality from retained inputs into a new local directory.

Run as python -m scripts.rerun_reconciliation_quality --data-lake ... --output ...
No downloads, database writes, schedule changes or scientific approvals occur.
Exit 1 means the quality gate failed; reports are still retained.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import pandas as pd

from data_quality import checks
from data_quality.models import DataQualityReport
from data_transformation import gold_builder
from data_transformation.gene_reconciliation import bridge_coverage


def fingerprint(paths: list[Path], root: Path) -> dict[str, str]:
    result = {}
    for path in sorted(set(paths)):
        digest = hashlib.sha256()
        with path.open('rb') as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b''):
                digest.update(chunk)
        result[str(path.relative_to(root))] = digest.hexdigest()
    return result


def rerun(data_lake: Path, output: Path) -> dict:
    data_lake, output = data_lake.resolve(), output.resolve()
    if output == data_lake or output.is_relative_to(data_lake) or data_lake.is_relative_to(output):
        raise ValueError('Output must be separate from retained data')
    references = {
        'GENOMEFLOW_RECONCILE_REFERENCE_DIR': data_lake/'bronze/hgnc_reference',
        'GENOMEFLOW_NCBI_REFERENCE_DIR': data_lake/'bronze/ncbi_gene_reference',
        'GENOMEFLOW_ENSEMBL_ARCHIVE_DIR': data_lake/'bronze/ensembl_archive_reference',
    }
    required = [data_lake/'silver', data_lake/'gold', *references.values()]
    if not all(path.is_dir() for path in required):
        raise ValueError('Retained Silver, Gold and three reference directories are required')
    inputs = [file for directory in required for file in directory.rglob('*') if file.is_file()]
    before = fingerprint(inputs, data_lake)
    output.mkdir(parents=True, exist_ok=False)
    started = datetime.now(timezone.utc).isoformat()
    settings = SimpleNamespace(silver_root=data_lake/'silver', gold_root=output/'gold', database_url='')
    environment = {name: str(path) for name, path in references.items()}
    environment.update(GENOMEFLOW_APPLICABILITY_REVIEW='true', GENOMEFLOW_STRUCTURAL_EFFECT_REVIEW='true')
    with patch.dict('os.environ', environment), patch.object(gold_builder, 'settings', settings), patch.object(checks, 'settings', settings):
        gold_builder.main()
        report = DataQualityReport(checks=checks.run_all_checks())
    (output/'quality_report.json').write_text(report.model_dump_json(indent=2), encoding='utf-8')
    read = lambda name: pd.read_parquet(output/'gold'/f'{name}.parquet')
    fact, bridge, audit, genes = map(read, ['fact_variant', 'bridge_variant_gene', 'variant_gene_audit', 'dim_gene'])
    complete = bridge_coverage(fact, bridge, audit, genes)
    pending = audit[audit.decision.ne('approved')].copy()
    buckets = {}
    for key, rows in pending.groupby('variant_key'):
        if rows.ncbi_review_status.isin(['source_identifier_conflict_requires_review', 'ncbi_source_chromosome_conflict']).any() or rows.method.eq('chromosome_conflict').any():
            bucket = 'identifier_or_chromosome_conflict'
        elif rows.ncbi_gene_type.isin(['biological-region', 'other', 'unknown']).any():
            bucket = 'non_gene_entity_applicability'
        elif rows.method.eq('non_gene_annotation').any():
            bucket = 'descriptive_or_missing_gene_annotation'
        else:
            bucket = 'gene_identifier_or_target_unestablished'
        buckets[key] = bucket
    pending['review_bucket'] = pending.variant_key.map(buckets)
    pending = pending.merge(fact[['variant_key', 'variation_id']], on='variant_key', validate='many_to_one')
    pending.to_csv(output/'pending_gene_tokens.csv', index=False)
    counts = pd.Series(buckets, dtype=str).value_counts().to_dict()
    unresolved = int((~complete).sum())
    max_unresolved = math.floor(len(fact) * checks.GENE_RESOLUTION_FAIL_PCT / 100)
    technical = sum(counts.get(name, 0) for name in ('identifier_or_chromosome_conflict', 'gene_identifier_or_target_unestablished'))
    after_inputs = [file for directory in required for file in directory.rglob('*') if file.is_file()]
    after = fingerprint(after_inputs, data_lake)
    source_files = list(Path('data_transformation').glob('*.py')) + list(Path('data_quality').glob('*.py')) + [Path(__file__)]
    code_hashes = {str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in source_files}
    summary = {
        'started_utc': started, 'finished_utc': datetime.now(timezone.utc).isoformat(),
        'retained_data_lake': str(data_lake), 'output': str(output),
        'mode': 'current-code rebuild from retained Silver and pinned reference snapshots; no fresh acquisition',
        'overall_status': report.overall_status, 'variants': len(fact),
        'complete_variants': int(complete.sum()), 'unresolved_variants': unresolved,
        'unresolved_percent': 100 * unresolved / len(fact), 'failure_threshold_percent': checks.GENE_RESOLUTION_FAIL_PCT,
        'maximum_unresolved_to_avoid_failure': max_unresolved,
        'additional_complete_variants_needed': max(0, unresolved-max_unresolved),
        'pending_variant_review_buckets': counts,
        'best_case_unresolved_if_all_technical_cases_resolved': unresolved-technical,
        'best_case_percent_if_all_technical_cases_resolved': 100*(unresolved-technical)/len(fact),
        'retained_inputs_unchanged': before == after,
        'checks_by_status': {status: sum(c.status == status for c in report.checks) for status in ('pass', 'warn', 'fail')},
        'scientific_approval': False, 'serving_publication': False, 'schedule_activation': False,
        'retained_file_sha256': before, 'code_sha256': code_hashes,
    }
    (output/'summary.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
    if before != after:
        raise RuntimeError('Retained inputs changed during replay; qualification invalid')
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data-lake', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    result = rerun(args.data_lake, args.output)
    print(json.dumps({key: value for key, value in result.items() if not key.endswith('sha256')}, indent=2))
    return 1 if result['overall_status'] == 'fail' else 0


if __name__ == '__main__':
    raise SystemExit(main())
