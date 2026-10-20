"""Verify and install a local, complete release. Never downloads or touches facts.

Installation is an explicit CLI operation after owner approval. A fresh full
backup is verified before writes. A journal allows recovery after interruption;
rollback restores only application files, never newer private data.
"""
from pathlib import Path, PurePosixPath
import hashlib
import json
import os
import shutil
import socket
from .installation import installation_lock, read_settings

META = ('RELEASE_MANIFEST.json', 'RELEASE_COMMIT.txt')
RUNTIME_META = 'RUNTIME_MANIFEST.json'
PROTECTED = {'.git', '.codex', '.claude', 'runtime', 'робота', 'налаштування.json'}


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def safe_file(root, name):
    rel = PurePosixPath(name)
    if (not name or '\\' in name or ':' in name or rel.is_absolute() or
            any(p in ('..', '.') for p in name.split('/')) or rel.parts[0] in PROTECTED):
        raise ValueError('Unsafe/protected release path: ' + name)
    target = Path(root).resolve().joinpath(*rel.parts)
    ancestry = [target, *list(target.parents)[:len(rel.parts)-1]]
    if (not target.resolve().is_relative_to(Path(root).resolve()) or
            any(p.is_symlink() or (hasattr(p, 'is_junction') and p.is_junction()) for p in ancestry)):
        raise ValueError('Release path escapes installation: ' + name)
    return target


def verify(root, expected_commit=None):
    root = Path(root).resolve()
    manifest = json.loads(safe_file(root, META[0]).read_text('utf-8'))
    if manifest.get('schema_version') != 2 or manifest.get('scope') != 'ALL_TRACKED_RELEASE_FILES':
        raise ValueError('A complete schema-v2 release manifest is required')
    commit = safe_file(root, META[1]).read_text('utf-8').strip()
    if commit != manifest.get('commit') or (expected_commit and commit != expected_commit):
        raise ValueError('Release identity mismatch')
    files = manifest['files_sha256']
    if not {'start.py', 'app/main.py', 'перевірки/напрями_екрана_03.py', 'app/core/рушій/напрями_екрана_03.py'} <= files.keys():
        raise ValueError('Incomplete executable report package')
    for name, digest in files.items():
        file = safe_file(root, name)
        if not file.is_file() or sha(file) != digest:
            raise ValueError('Release file mismatch: ' + name)
    for folder in ('app', 'setup', 'перевірки', 'tests'):
        for file in (root / folder).rglob('*'):
            if file.is_file() and '__pycache__' not in file.parts and file.relative_to(root).as_posix() not in files:
                raise ValueError('Unmanifested executable/package file: ' + str(file.relative_to(root)))
    if manifest.get('runtime_manifest_sha256'):
        runtime_manifest = safe_file(root, RUNTIME_META)
        if not runtime_manifest.is_file() or sha(runtime_manifest) != manifest['runtime_manifest_sha256']:
            raise ValueError('Runtime manifest mismatch')
        verify_runtime(root, json.loads(runtime_manifest.read_text('utf-8')))
    return manifest


def verify_runtime(root, files):
    if 'runtime/python.exe' not in files:
        raise ValueError('Portable runtime identity is missing')
    for name, digest in files.items():
        rel = PurePosixPath(name)
        if rel.parts[0] != 'runtime':
            raise ValueError('Invalid runtime manifest path')
        file = safe_file(Path(root) / 'runtime', '/'.join(rel.parts[1:]))
        if not file.is_file() or sha(file) != digest:
            raise ValueError('Runtime differs from the tested package: ' + name)


def _require_stopped(target):
    settings = read_settings(target)
    port = int(settings.get('порт') or 8756)
    with socket.socket() as probe:
        probe.settimeout(2)
        if probe.connect_ex(('127.0.0.1', port)) == 0:
            raise RuntimeError('Stop the running installation before installing or recovering')
    data = Path(settings.get('тека_результатів') or 'робота')
    data = data if data.is_absolute() else target / data
    if not data.resolve().is_relative_to(target):
        raise ValueError('External data directory requires a separately approved backup procedure')


def _write_json(path, value):
    temporary = path.with_suffix(path.suffix + '.new')
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')
    os.replace(temporary, path)


def _replace(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    temporary = dst.with_name(dst.name + '.ff-new')
    shutil.copy2(src, temporary)
    os.replace(temporary, dst)


def _rollback(target, backup, journal):
    snapshot = json.loads((backup / 'backup-sha256.json').read_text('utf-8'))
    # Check every original program file before restoring any of them.
    for name in journal['files']:
        old = safe_file(backup / 'installation', name)
        if name in snapshot:
            if not old.is_file() or sha(old) != snapshot[name]:
                raise ValueError('Recovery backup mismatch: ' + name)
        elif old.exists():
            raise ValueError('Unexpected recovery file: ' + name)
    for name in reversed(journal['files']):
        dst = safe_file(target, name)
        old = backup / 'installation' / name
        if old.is_file():
            _replace(old, dst)
        elif dst.is_file():
            dst.unlink()
        temporary = dst.with_name(dst.name + '.ff-new')
        if temporary.is_file():
            temporary.unlink()


def recover(target, backup):
    target, backup = Path(target).resolve(), Path(backup).resolve()
    journal = json.loads((backup / 'transaction.json').read_text('utf-8'))
    if str(target) != journal['target'] or journal['state'] != 'APPLYING':
        raise ValueError('Recovery requires the matching interrupted transaction')
    pending = json.loads((target / '.fieldfactor-update-pending.json').read_text('utf-8'))
    if Path(pending['backup']).resolve() != backup:
        raise ValueError('Recovery does not match the pending backup')
    _require_stopped(target)
    with installation_lock(target):
        _rollback(target, backup, journal)
        journal['state'] = 'ROLLED_BACK'
        _write_json(backup / 'transaction.json', journal)
        (target / '.fieldfactor-update-pending.json').unlink()
    return journal


def install(package, target, backup, expected_commit, _after_replace=None, progress=None):
    report = progress or (lambda message: None)
    report('1/5 Перевірка пакета та середовища. Файли цілі ще не змінюються.')
    package, target, backup = map(lambda p: Path(p).resolve(), (package, target, backup))
    if any(a == b or a.is_relative_to(b) or b.is_relative_to(a)
           for a, b in ((package, target), (backup, target), (backup, package))):
        raise ValueError('Package, target and fresh backup must be separate directories')
    manifest = verify(package, expected_commit)
    if backup.exists() or not target.is_dir():
        raise ValueError('Existing installation and unused backup directory are required')
    if (target / '.fieldfactor-update-pending.json').exists():
        raise ValueError('Recover the interrupted update first')
    _require_stopped(target)
    if manifest.get('runtime_manifest_sha256'):
        verify_runtime(target, json.loads((package / RUNTIME_META).read_text('utf-8')))
    old_manifest = target / META[0]
    old_files = json.loads(old_manifest.read_text('utf-8')).get('files_sha256', {}) if old_manifest.exists() else {}
    names = sorted(set(manifest['files_sha256']) | set(old_files) | set(META))
    if (package / RUNTIME_META).exists() or (target / RUNTIME_META).exists():
        names = sorted(set(names) | {RUNTIME_META})
    for name in names:
        safe_file(target, name)
    with installation_lock(target):
        for file in target.rglob('*'):
            if file.is_symlink() or (hasattr(file, 'is_junction') and file.is_junction()):
                raise ValueError('Linked installation contents need an explicit backup procedure')
        # Keep all originals, including private data, runtime and Git metadata.
        report('2/5 Повна резервна копія. Велика тека може копіюватися кілька хвилин.')
        backup.mkdir(parents=True)
        shutil.copytree(target, backup / 'installation', ignore=shutil.ignore_patterns('.fieldfactor-runtime.lock'))
        report('3/5 Перевірка байтів резерву; програма цілі ще не змінюється.')
        snapshot = {}
        for file in (backup / 'installation').rglob('*'):
            if file.is_file():
                name = file.relative_to(backup / 'installation').as_posix()
                snapshot[name] = sha(file)
                if sha(target / name) != snapshot[name]:
                    raise ValueError('Backup verification failed: ' + name)
                if len(snapshot) % 1000 == 0:
                    report('Перевірено файлів резерву: ' + str(len(snapshot)))
        _write_json(backup / 'backup-sha256.json', snapshot)
        # Revalidate staged bytes immediately before replacing anything.
        report('4/5 Повторна перевірка пакета перед заміною програмних файлів.')
        verify(package, expected_commit)
        journal = {'state': 'APPLYING', 'target': str(target), 'commit': expected_commit, 'files': names}
        _write_json(backup / 'transaction.json', journal)
        pending = target / '.fieldfactor-update-pending.json'
        _write_json(pending, {'backup': str(backup), 'commit': expected_commit})
        try:
            for index, name in enumerate(names):
                src, dst = package / name, safe_file(target, name)
                if name in manifest['files_sha256'] or name in META or (name == RUNTIME_META and src.is_file()):
                    _replace(src, dst)
                elif dst.is_file():
                    dst.unlink()
                if _after_replace:
                    _after_replace(index)
            report('5/5 Перевірка встановлених файлів. Дані та runtime збережено.')
            verify(target, expected_commit)
        except Exception:
            _rollback(target, backup, journal)
            journal['state'] = 'ROLLED_BACK'
            _write_json(backup / 'transaction.json', journal)
            pending.unlink()
            raise
        journal['state'] = 'INSTALLED'
        _write_json(backup / 'transaction.json', journal)
        pending.unlink()
        return journal
