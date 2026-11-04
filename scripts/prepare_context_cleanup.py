"""Preserve evidence and inventory exact disposable context-review workspaces."""
import hashlib
import json
import shutil
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'docs/project_management/evidence/context_cleanup_20261024'
NAMES = ['browser-context-review-20261024', 'context-deployment-20261024', 'context-perf01-20261024',
         'context-consumers-20261024', 'context-consumers-20261024-final', 'context-consumers-20261024-local',
         'context-consumers-20261024-v2', 'context-review-enabled-build-20261024',
         'pytest-context-api-20261024-fixed', 'pytest-context-api-20261024-local',
         'pytest-context-compat-20261024-final', 'pytest-context-migration-20261024',
         'pytest-context-migration-20261024-final']
LOOSE = ['context-api-20261024-tests-final.xml', 'context-api-20261024-tests.xml',
         'context-compat-20261024-tests-final.xml', 'context-migration-20261024-tests-final.xml',
         'context-migration-20261024-tests.xml', 'frontend-context-20261024-tests-final-v2.json',
         'frontend-context-20261024-tests-final.json', 'frontend-context-20261024-tests.json']


def sha(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def relative(path):
    return path.relative_to(ROOT).as_posix()


def main():
    if OUTPUT.exists():
        raise ValueError('Cleanup evidence exists; do not overwrite')
    tools_root = (ROOT / '.tools').resolve(strict=True)
    targets = [tools_root / name for name in NAMES + LOOSE if (tools_root / name).exists()]
    files = []
    for target in targets:
        resolved = target.resolve(strict=True)
        assert resolved.parent == tools_root and target.name in NAMES + LOOSE
        assert not target.is_symlink()
        entries = list(target.rglob('*')) if target.is_dir() else [target]
        assert not any(p.is_symlink() or (hasattr(p, 'is_junction') and p.is_junction()) for p in entries)
        files.extend(p for p in entries if p.is_file())
    evidence_root = ROOT / 'docs/project_management/evidence'
    original_evidence = {relative(p): sha(p) for p in evidence_root.rglob('*') if p.is_file()}
    sizes = {p.stat().st_size for p in files}
    candidates = defaultdict(list)
    for name, digest in original_evidence.items():
        path = ROOT / name
        candidates[(path.stat().st_size, digest)].append(path)
    # Original pinned inputs remain in place. No raw XML, original Gold,
    # scientific queues, source fixtures, migration databases or live data is removed.
    canonical_roots = [ROOT / '.tools/population-shapes-20261024', ROOT / '.tools/population-xml-20261024',
        ROOT / '.tools/airflow-fresh-20261023-v8/runs/94f1d592a7787780/data_lake/gold']
    for base in canonical_roots:
        entries = base.rglob('*') if base.name == 'gold' else base.iterdir()
        for path in entries:
            if path.is_file() and path.stat().st_size in sizes:
                candidates[(path.stat().st_size, sha(path))].append(path)
    OUTPUT.mkdir(parents=True)
    records = []
    copied = 0
    for path in sorted(files):
        digest, size = sha(path), path.stat().st_size
        matches = candidates.get((size, digest))
        if matches:
            preserved = matches[0]
            method = 'verified-existing-copy'
        else:
            preserved = OUTPUT / 'retained_files' / path.relative_to(tools_root)
            preserved.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, preserved)
            assert sha(preserved) == digest
            candidates[(size, digest)].append(preserved)
            copied += size
            method = 'archived-unique-content'
        records.append({'original': relative(path), 'preserved': relative(preserved), 'sha256': digest,
                        'bytes': size, 'method': method})
    receipt = {'date_local': '2026-10-24', 'scope': 'Temporary context profiling/validation copies only',
        'targets': [{'path': str(p.resolve()), 'relative': relative(p), 'directory': p.is_dir()} for p in targets],
        'files': records, 'original_evidence_sha256': original_evidence,
        'temporary_bytes': sum(r['bytes'] for r in records), 'unique_archived_bytes': copied,
        'gate_blocked': True, 'scientific_approval': False, 'deletion_completed': False}
    (OUTPUT / 'preservation_manifest.json').write_text(json.dumps(receipt, indent=2))
    # Verify every preserved counterpart and every pre-existing evidence file
    # before making the deletion plan available to PowerShell.
    assert all(sha(ROOT / r['preserved']) == r['sha256'] for r in records)
    assert all(sha(ROOT / name) == digest for name, digest in original_evidence.items())
    print(json.dumps({'targets': len(targets), 'files_preserved': len(records),
        'temporary_bytes': receipt['temporary_bytes'], 'unique_archived_bytes': copied,
        'net_bytes_to_reclaim': receipt['temporary_bytes'] - copied,
        'preexisting_evidence_files_verified': len(original_evidence)}, indent=2))


if __name__ == '__main__': main()
