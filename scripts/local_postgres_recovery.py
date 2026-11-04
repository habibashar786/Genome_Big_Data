"""Logical PostgreSQL restore into new drill databases; preserve live databases."""
import hashlib
import json
from pathlib import Path
import subprocess
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / '.tools/pipeline-recovery-20261021'
OUT = ROOT / 'docs/project_management/evidence/pipeline_recovery_20261021'


def run(*args, data=None):
    return subprocess.run(['docker', 'compose', 'exec', '-T', 'postgres', *args],
                          input=data, capture_output=True, check=True).stdout


def counts(database):
    sql = b"SELECT format('SELECT %L, count(*) FROM %I.%I;', schemaname||'.'||tablename, schemaname, tablename) FROM pg_tables WHERE schemaname='public' ORDER BY tablename;\n\\gexec\n"
    # -q prevents command-status noise; use generated count queries only.
    result = run('psql', '-U', 'airflow', '-d', database, '-Atq', data=sql).decode()
    return dict(line.rsplit('|', 1) for line in result.splitlines() if '|' in line and not line.startswith('SELECT '))


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    receipt = {'started_utc': datetime.now(timezone.utc).isoformat(), 'databases': [],
               'scope': 'Logical snapshot restore into new databases on the existing local PostgreSQL server; no live DB replacement'}
    for source in ('genomeflow', 'airflow'):
        target = source + '_recovery_20261021'
        exists = run('psql', '-U', 'airflow', '-d', 'postgres', '-Atc',
                     f"SELECT 1 FROM pg_database WHERE datname='{target}'").strip()
        assert not exists, 'Refusing to overwrite an existing drill database'
        dump = run('pg_dump', '-U', 'airflow', '-d', source, '-Fc', '--no-owner', '--no-privileges')
        (WORK/(source+'.dump')).write_bytes(dump)
        run('createdb', '-U', 'airflow', target)
        run('pg_restore', '-U', 'airflow', '-d', target, '--no-owner', '--no-privileges', '--exit-on-error', data=dump)
        # Restore succeeded at the snapshot transaction boundary. Live Airflow may
        # advance while running, so compare the restored schema against dump TOC,
        # and report current counts separately rather than asserting equality.
        restored = counts(target)
        toc = run('pg_restore', '-l', data=dump).decode()
        expected_tables = [line for line in toc.splitlines() if ' TABLE public ' in line]
        assert len(restored) == len(expected_tables)
        receipt['databases'].append({'source': source, 'target': target, 'status': 'passed',
            'dump_bytes': len(dump), 'dump_sha256': hashlib.sha256(dump).hexdigest(),
            'restored_tables': len(restored), 'restored_row_counts': restored,
            'limitation': 'Live Airflow remains active; snapshot counts need not equal later live counts. Roles/PITR and new-host recovery not covered.'})
    receipt['completed_utc'] = datetime.now(timezone.utc).isoformat()
    receipt['live_databases_preserved'] = True
    (OUT/'postgres_recovery_receipt.json').write_text(json.dumps(receipt, indent=2))
    print(json.dumps({'restores': [{k:d[k] for k in ('source','target','status','restored_tables')} for d in receipt['databases']]}))


if __name__ == '__main__':
    main()
