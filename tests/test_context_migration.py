"""Regressions for the isolated rehearsal command boundary."""
import subprocess

import pytest

from scripts import rehearse_context_migration as migration


@pytest.mark.parametrize('response,expected',[
    ('SET\nlegacy-v1','legacy-v1'),
    ('SET\n0','0'),
    ('SET',''),
    ('SET\nSET-like-data','SET-like-data'),
])
def test_session_setting_does_not_break_database_safety_guards(monkeypatch,response,expected):
    calls=[]
    def execute(statement,database):
        calls.append((statement,database))
        return response
    monkeypatch.setattr(migration,'execute',execute)
    assert migration.sql('SELECT 1;')==expected
    assert calls[0][1]=='genomeflow_context_review_20261024'


def test_postgres_errors_surface_instead_of_becoming_success(monkeypatch):
    def reject(*args):
        raise subprocess.CalledProcessError(3,['psql'],stderr='Relationship context or identity evidence mismatch')
    monkeypatch.setattr(migration,'execute',reject)
    with pytest.raises(RuntimeError,match='context or identity evidence mismatch'):
        migration.sql('SELECT 1;')
