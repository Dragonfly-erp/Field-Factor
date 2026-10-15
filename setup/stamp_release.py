"""Verify a portable build against a clean checkout before identifying it.

Generated files belong to the build, not Git. Local settings, runtime libraries
and private data are deliberately outside the verified application-file scope.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
from datetime import datetime, timezone

ENTRY_FILES = {'start.py', 'version.json', 'requirements.txt', 'ЗАПУСК.bat', 'ВСТАНОВИТИ.bat', 'довідник_цін.json'}
LOCAL_ONLY = {'налаштування.json', '.claude', '.codex'}


def git(source: Path, *args: str) -> str:
    return subprocess.check_output(['git', '-C', str(source), *args]).decode('utf-8').strip()


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def stamp(source: Path, target: Path, data_snapshot: Path | None = None) -> dict:
    source, target = source.resolve(), target.resolve()
    if source == target or not (target / 'app').is_dir():
        raise ValueError('Target must be a separate existing build with app/.')
    if git(source, 'status', '--porcelain', '--untracked-files=all'):
        raise ValueError('Source checkout is not clean; commit or preserve changes first.')
    commit = git(source, 'rev-parse', 'HEAD')
    names = git(source, 'ls-files', '-z').split('\0')
    # Screen 03 executes modules in перевірки/; docs also contain method inputs.
    # Shipping only app/** can silently mix versions of one calculation.
    names = sorted(name for name in names if name and Path(name).parts[0] not in LOCAL_ONLY)
    if not names or 'start.py' not in names:
        raise ValueError('Source is not a FieldFactor checkout.')
    hashes = {}
    for name in names:
        original, built = source / name, target / name
        if not built.is_file() or sha(original) != sha(built):
            raise ValueError(f'Build does not match source: {name}')
        hashes[name] = sha(built)
    extra = sorted(p.relative_to(target).as_posix() for p in (target / 'app').rglob('*')
                   if p.is_file() and '__pycache__' not in p.parts and p.relative_to(target).as_posix() not in hashes)
    if extra:
        raise ValueError(f'Unexpected application files: {extra[:5]}')
    # Recheck after reading the files: a concurrent edit/checkout cannot be
    # silently attributed to the earlier commit.
    if git(source, 'rev-parse', 'HEAD') != commit or git(source, 'status', '--porcelain', '--untracked-files=all'):
        raise ValueError('Source changed during verification.')
    manifest = {
        'schema_version': 2, 'commit': commit, 'branch': git(source, 'branch', '--show-current'),
        'verified_at_utc': datetime.now(timezone.utc).isoformat(),
        'verification': 'EXACT_APPLICATION_BYTES_MATCH_CLEAN_CHECKOUT',
        'scope': 'ALL_TRACKED_RELEASE_FILES',
        'excluded_local_state': sorted(LOCAL_ONLY),
        'not_verified': ['runtime libraries', 'local settings', 'private input completeness', 'product acceptance'],
        'files_sha256': hashes,
        'application_manifest_sha256': hashlib.sha256(json.dumps(hashes, sort_keys=True, ensure_ascii=False).encode()).hexdigest(),
        'data_snapshot_sha256': sha(data_snapshot) if data_snapshot else None,
        'runtime_manifest_sha256': sha(target / 'RUNTIME_MANIFEST.json') if (target / 'RUNTIME_MANIFEST.json').is_file() else None,
    }
    (target / 'RELEASE_MANIFEST.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    (target / 'RELEASE_COMMIT.txt').write_text(commit+'\n', encoding='utf-8')
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', required=True, type=Path)
    parser.add_argument('--target', required=True, type=Path)
    parser.add_argument('--data-snapshot', type=Path)
    args = parser.parse_args()
    result = stamp(args.source, args.target, args.data_snapshot)
    print(f"PASS: {len(result['files_sha256'])} files match {result['commit']}; build passport written.")


if __name__ == '__main__':
    main()
