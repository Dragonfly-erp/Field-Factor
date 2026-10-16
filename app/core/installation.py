"""Local installation identity and a process-held lock; no UI or agronomy."""
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import urllib.request

SCHEMA = 'fieldfactor.installation/v2'


def read_settings(base):
    path = Path(base) / 'налаштування.json'
    if not path.exists():
        return {}
    try:
        value = json.loads(path.read_text('utf-8-sig'))
        if not isinstance(value, dict):
            raise ValueError('expected object')
        return value
    except (OSError, ValueError) as error:
        raise ValueError('Не вдалося прочитати налаштування.json. Перевірте JSON та кодування UTF-8; налаштування не замінено типовими.') from error


def public_identity(value):
    """Stable local matching without exposing filesystem paths over HTTP."""
    result = {k: v for k, v in value.items() if k not in ('installation_root', 'data_root')}
    for key in ('installation_root', 'data_root'):
        if key in value:
            normalized = os.path.normcase(str(Path(value[key]).resolve()))
            result[key.replace('_root', '_id')] = hashlib.sha256(normalized.encode('utf-8')).hexdigest()
    return result


def identity(base, settings, port=None):
    base = Path(base).resolve()
    data = Path(settings.get('тека_результатів') or 'робота')
    if not data.is_absolute():
        data = base / data
    manifest = base / 'RELEASE_MANIFEST.json'
    release = json.loads(manifest.read_text('utf-8')) if manifest.is_file() else {}
    return {'schema': SCHEMA, 'installation_root': str(base),
            'data_root': str(data.resolve()), 'commit': release.get('commit'),
            'manifest_sha256': hashlib.sha256(manifest.read_bytes()).hexdigest() if manifest.is_file() else None,
            'pid': os.getpid(), 'port': port}


def same_installation(expected, actual):
    expected, actual = public_identity(expected), public_identity(actual)
    return (actual.get('schema') == SCHEMA and
            all(actual.get(k) == expected.get(k) for k in
                ('installation_id', 'data_id', 'commit', 'manifest_sha256')))


def running_identity(port):
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(f'http://127.0.0.1:{port}/api/installation-identity', timeout=2) as response:
            value = json.load(response)
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError):
        return {}


@contextmanager
def installation_lock(base):
    """OS releases the lock after crashes; a leftover file is not a live lock."""
    path = Path(base).resolve() / '.fieldfactor-runtime.lock'
    with path.open('a+b') as stream:
        stream.seek(0, 2)
        if not stream.tell():
            stream.write(b'0'); stream.flush()
        stream.seek(0)
        try:
            if os.name == 'nt':
                import msvcrt
                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            raise RuntimeError('Ця інсталяція вже працює або оновлюється.') from error
        try:
            yield
        finally:
            stream.seek(0)
            if os.name == 'nt':
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(stream.fileno(), fcntl.LOCK_UN)
