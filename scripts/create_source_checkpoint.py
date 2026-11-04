"""Create and verify a source-only checkpoint without touching Git or runtime data."""

import hashlib
import json
import subprocess
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIRS = (
    "analytics", "api", "contracts", "data_governance", "data_ingestion",
    "data_modeling", "data_quality", "data_transformation", "data_validation",
    "docker", "docs", "frontend/src", "frontend/public", "infrastructure", "ml", "orchestration",
    "scripts", "streaming", "tests", ".github",
)
SUFFIXES = {".py", ".js", ".jsx", ".css", ".html", ".json", ".md", ".sql", ".yml", ".yaml", ".toml", ".txt", ".tf", ".sh", ".csv", ".png", ".svg"}
EXCLUDED_PARTS = {"__pycache__", "node_modules", ".terraform", ".git"}


def main():
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    output = ROOT / ".tools" / "checkpoints"
    output.mkdir(parents=True, exist_ok=True)
    archive = output / f"genomeflow-source-{stamp}.zip"
    files = set()
    for directory in SOURCE_DIRS:
        base = ROOT / directory
        if base.exists():
            files.update(path for path in base.rglob("*") if path.is_file()
                         and path.suffix in SUFFIXES
                         and not EXCLUDED_PARTS.intersection(path.relative_to(ROOT).parts))
    files.update(path for path in ROOT.iterdir() if path.is_file()
                 and (path.suffix in {".md", ".txt", ".ini", ".yml", ".yaml"}
                      or path.name.startswith("Dockerfile")
                      or path.name in {".dockerignore", ".gitignore", ".coveragerc"}))
    files.update(path for path in (ROOT / "frontend").iterdir() if path.is_file()
                 and path.suffix in {".json", ".js", ".html"})
    entries = []
    with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED) as handle:
        for path in sorted(files):
            relative = path.relative_to(ROOT).as_posix()
            if path.name.startswith(".env"):
                continue
            content = path.read_bytes()
            handle.writestr(relative, content)
            entries.append({"path": relative, "bytes": len(content), "sha256": hashlib.sha256(content).hexdigest()})
    with zipfile.ZipFile(archive) as handle:
        for entry in entries:
            assert hashlib.sha256(handle.read(entry["path"])).hexdigest() == entry["sha256"]
    revision = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    manifest = {
        "captured_at_utc": datetime.now(timezone.utc).isoformat(),
        "git_head_reference": revision,
        "archive": archive.relative_to(ROOT).as_posix(),
        "archive_sha256": hashlib.sha256(archive.read_bytes()).hexdigest(),
        "file_count": len(entries), "verified_archive_entries": True,
        "scope": "Working source files, including uncommitted files; not a complete runtime backup.",
        "excluded": [".env files", "data_lake", "mlruns", "databases/volumes", "Terraform state", "installed dependencies", "Git history"],
        "files": entries,
    }
    manifest_path = archive.with_suffix(".manifest.json")
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps({key: manifest[key] for key in ("archive", "archive_sha256", "file_count", "verified_archive_entries")}))
    print(manifest_path.relative_to(ROOT).as_posix())


if __name__ == "__main__":
    main()
