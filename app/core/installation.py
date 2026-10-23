"""Local installation identity and a process-held lock; no UI or agronomy."""
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import urllib.request

SCHEMA = 'fieldfactor.installation/v2'

# Аудит 22.10 (F09): що саме виконує живий процес. У релізі — паспорт пакета; у робочій
# копії — коміт і кількість незафіксованих змін НА МОМЕНТ ЗАПУСКУ процесу (код уже в
# пам'яті), окремо від коміту на диску зараз. Розбіжність = код змінено без перезапуску.
_ЗАПУСК = {}


def _коміт_на_диску(base):
    """HEAD з файлів .git без запуску git (дешево на кожен запит)."""
    git = Path(base) / '.git'
    try:
        голова = (git / 'HEAD').read_text('utf-8').strip()
        if not голова.startswith('ref: '):
            return голова or None
        реф = голова[5:]
        файл = git / реф
        if файл.is_file():
            return файл.read_text('utf-8').strip()
        for рядок in (git / 'packed-refs').read_text('utf-8').splitlines():
            if рядок.endswith(' ' + реф):
                return рядок.split(' ', 1)[0]
    except OSError:
        return None
    return None


def _стан_при_запуску(base):
    if 'commit' not in _ЗАПУСК:
        import subprocess
        _ЗАПУСК['commit'] = _коміт_на_диску(base)
        try:
            р = subprocess.run(['git', 'status', '--porcelain', '--untracked-files=no', '--', 'app', 'перевірки'],
                               cwd=base, capture_output=True, text=True, timeout=20)
            _ЗАПУСК['uncommitted_files'] = len([р_ for р_ in р.stdout.splitlines() if р_.strip()]) if р.returncode == 0 else None
        except (OSError, subprocess.SubprocessError):
            _ЗАПУСК['uncommitted_files'] = None
    return _ЗАПУСК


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
    value = {'schema': SCHEMA, 'installation_root': str(base),
             'data_root': str(data.resolve()), 'commit': release.get('commit'),
             'manifest_sha256': hashlib.sha256(manifest.read_bytes()).hexdigest() if manifest.is_file() else None,
             'pid': os.getpid(), 'port': port}
    if manifest.is_file():
        value['mode'] = 'RELEASE'
    else:
        запуск = _стан_при_запуску(base)
        на_диску = _коміт_на_диску(base)
        value.update({'mode': 'WORKING_COPY', 'running_commit': запуск.get('commit'),
                      'running_uncommitted_files': запуск.get('uncommitted_files'),
                      'disk_commit': на_диску,
                      'restart_needed': bool(запуск.get('commit') and на_диску and запуск['commit'] != на_диску)})
    return value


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
