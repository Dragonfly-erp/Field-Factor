"""Immutable, farm-scoped copies of already projected Screen 03 results.

No calculation, price lookup, or historical aggregation happens here. Each
revision references content-addressed field payloads, so reading one old field
does not load the entire farm. The active producer never reads this archive.
"""
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
import threading
from datetime import datetime, timezone

# ── ВЕРСІЯ СХЕМИ · ПИШЕМО v2, ЧИТАЄМО ОБИДВІ ─────────────────────────────
#
# v1 не мав де сказати, ЯКИМ кодом пораховано збережену оцінку: у ньому
# був лише знімок вхідних даних. Тому архівна оцінка не відрізнялась від
# такої самої, порахованої іншою версією методу.
#
# v2 додає провенанс до ТОЖСАМОСТІ ревізії, а не збоку: оцінка є функцією
# і даних, і коду, тож дві різні версії коду на тих самих даних мусять
# дати різні ревізії. Старі файли від цього не ламаються — їхній хеш
# рахується з їхнього ж вмісту, і читання v1 лишається дозволеним.
#
# Історичні записи НЕ перепідписуються: у них провенанс просто відсутній,
# і дескриптор каже це прямо, а не підставляє сьогоднішню версію.
SCHEMA = 'fieldfactor.assessment-history/v2'
SCHEMA_V1 = 'fieldfactor.assessment-history/v1'
СХЕМИ_ДЛЯ_ЧИТАННЯ = (SCHEMA_V1, SCHEMA)
ПРОВЕНАНС_НЕВІДОМИЙ = 'UNKNOWN_NOT_RECORDED_BY_THIS_SCHEMA'
_LOCK = threading.RLock()
_ID = re.compile(r'^[0-9a-f]{64}$')


def провенанс(корінь_пакета, контракт_версія=None):
    """Походження розрахунку · три РІЗНІ речі, і їх не змішують.

    `code_commit` — версія програми, яка рахувала;
    `method_version` — версія контракту напрямів (методика й параметри);
    `input_snapshot_id` — знімок вхідних даних, і він уже є окремо.

    Джерело ідентичності випуску тут не вигадується: береться те саме
    `release_identity.code_commit`, що підписує payload і проходить
    сторожу паспорта.
    """
    from app.core import release_identity

    try:
        коміт = release_identity.code_commit(корінь_пакета)
    except (ValueError, OSError):
        коміт = None
    return {
        'code_commit': коміт,
        'method_version': контракт_версія,
        'code_commit_state': 'RECORDED' if коміт else ПРОВЕНАНС_НЕВІДОМИЙ,
        'code_version_is_not_the_method_version': True,
        'neither_is_the_input_snapshot': True,
    }


def _bytes(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(',', ':'), allow_nan=False).encode('utf-8')


def _sha(value):
    return hashlib.sha256(value).hexdigest()


# ── КЛЮЧ АРХІВУ · ГОСПОДАРСТВО, НЕ ШЛЯХ ТЕКИ (А-7) ─────────────────────────
#
# Раніше тека архіву була відбитком АБСОЛЮТНОГО шляху картотеки й
# господарства. Копія тієї самої картотеки в іншій теці (перевірки на копіях,
# переїзд диска) свого архіву не бачила, і «Фактор поля» в ній був порожній.
# Тепер ключ — ідентифікатор господарства (тека господарства в картотеці);
# відбиток даних живе в кожній ревізії (`snapshot`) і її тотожності, тож
# дві різні бази даних того самого господарства — різні ревізії, а не
# підміна. Різні картотеки розділяє база архіву (`<картотека>/_screen03_history`).
#
# Зворотна сумісність: старі теки (відбиток шляху) читаються далі —
# своя за поточним шляхом завжди, а в типовій базі картотеки — і будь-яка
# інша, чий маніфест належить тому самому господарству (копія, перенесена
# разом із `_screen03_history`). Пишемо лише в нову теку; старі не
# перейменовуються й не змінюються.
_КЛЮЧ_АРХІВУ = 'fieldfactor.assessment-archive-scope/2'


def _довгий(root):
    # Windows hard-link publication still needs the extended path spelling
    # in a deeply nested workspace, even when ordinary Python open succeeds.
    if os.name == 'nt' and not str(root).startswith('\\\\?\\'):
        raw = str(root)
        root = Path('\\\\?\\UNC\\' + raw[2:] if raw.startswith('\\\\') else '\\\\?\\' + raw)
    return root


def _база(catalog):
    catalog = Path(catalog).resolve()
    override = os.environ.get('FF_SCREEN03_HISTORY_ROOT')
    return Path(override or catalog / '_screen03_history').resolve(), not override


def _root(catalog, farm):
    """Тека, куди пишеться архів господарства: ключ — господарство, не шлях."""
    base, _ = _база(catalog)
    return _довгий(base / _sha(_bytes([_КЛЮЧ_АРХІВУ, farm])))


def _root_за_шляхом(catalog, farm):
    """Стара тека (до А-7): відбиток абсолютного шляху картотеки й господарства."""
    base, _ = _база(catalog)
    return _довгий(base / _sha(_bytes([str(Path(catalog).resolve()), farm])))


def _roots(catalog, farm):
    """Усі теки, звідки читається архів господарства: нова, стара за поточним шляхом і (лише в типовій базі
    картотеки) інші старі теки з маніфестами цього господарства. Перша — тека запису."""
    нова, стара = _root(catalog, farm), _root_за_шляхом(catalog, farm)
    вихід = [нова, стара]
    base, своя = _база(catalog)
    if своя:
        try:
            теки = sorted(п for п in _довгий(base).iterdir() if п.is_dir())
        except OSError:
            теки = []
        for т in теки:
            if т.name in (нова.name, стара.name) or not _ID.fullmatch(т.name):
                continue
            маніфест = next(iter(sorted((т / 'revisions').glob('*.json'))), None)
            try:
                if маніфест and json.loads(маніфест.read_text(encoding='utf-8')).get('farm') == farm:
                    вихід.append(т)
            except (OSError, ValueError):
                continue
    return вихід


def _id(value):
    if not isinstance(value, str) or not _ID.fullmatch(value):
        raise ValueError('INVALID_ASSESSMENT_REVISION')
    return value


def _publish(path, content, compressed=False):
    """Atomic publication; an existing immutable object is never replaced."""
    if path.exists():
        if compressed:
            try:
                with gzip.open(path, 'rb') as existing:
                    if existing.read() != content:
                        raise ValueError('ASSESSMENT_ARCHIVE_INTEGRITY_ERROR')
            except EOFError as error:
                raise ValueError('ASSESSMENT_ARCHIVE_TRUNCATED_OBJECT') from error
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix='.pending-', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            if compressed:
                with gzip.GzipFile(fileobj=stream, mode='wb', mtime=0) as zipped:
                    zipped.write(content)
            else:
                stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        # os.link publishes without replacing another process's completed copy.
        try:
            os.link(temporary, path)
        except FileExistsError:
            pass
    finally:
        Path(temporary).unlink(missing_ok=True)


def _manifest(root, revision, farm):
    path = root / 'revisions' / (_id(revision) + '.json')
    value = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(value, dict) or not isinstance(value.get('field_objects'), dict) or not isinstance(value.get('recorded_at'), str):
        raise ValueError('ASSESSMENT_ARCHIVE_INVALID_MANIFEST')
    identity = {k: v for k, v in value.items() if k != 'recorded_at'}
    if (value.get('schema') not in СХЕМИ_ДЛЯ_ЧИТАННЯ or value.get('farm') != farm
            or _sha(_bytes(identity)) != revision):
        raise ValueError('ASSESSMENT_ARCHIVE_INTEGRITY_ERROR')
    return value


def _descriptor(revision, value):
    # Провенанс віддається таким, яким він ЗАПИСАНИЙ. Запис без нього —
    # це запис попередньої схеми, і дескриптор каже саме це, а не
    # підставляє версію застосунку, який його сьогодні читає.
    записаний = value.get('provenance')
    провенанс_поле = записаний if isinstance(записаний, dict) else {
        'code_commit': None,
        'method_version': None,
        'code_commit_state': ПРОВЕНАНС_НЕВІДОМИЙ,
        'why': 'ревізію збережено схемою, яка версії коду не записувала',
    }
    return {'schema': value.get('schema', SCHEMA_V1), 'revision_id': revision,
            'input_snapshot_id': value['snapshot'], 'recorded_at': value['recorded_at'],
            'field_count': len(value['field_objects']),
            'recorded_at_is_assessment_archive_time': True,
            'provenance': провенанс_поле,
            'provenance_is_of_the_run_that_produced_it': True,
            'not_of_the_application_reading_it_now': True}


def save(catalog, farm, snapshot, fields, provenance=None):
    """Save all produced fields before a newer cohort can replace the cache."""
    root = _root(catalog, farm)
    objects = {}
    with _LOCK:
        for field, payload in sorted(fields.items()):
            if payload.get('canonical_field_id') != field:
                raise ValueError('ASSESSMENT_ARCHIVE_FIELD_MISMATCH')
            if payload.get('farm') is not None and payload['farm'] != farm:
                raise ValueError('ASSESSMENT_ARCHIVE_FARM_MISMATCH')
            content = _bytes(payload)
            digest = _sha(content)
            _publish(root / 'objects' / (digest + '.json.gz'), content, compressed=True)
            objects[field] = digest
        # Провенанс входить у ТОЖСАМІСТЬ: та сама когорта, порахована
        # іншою версією коду, — інша ревізія, а не мовчазний дублікат.
        identity = {'schema': SCHEMA, 'farm': farm, 'snapshot': snapshot,
                    'field_objects': objects,
                    'provenance': provenance if isinstance(provenance, dict) else {
                        'code_commit': None, 'method_version': None,
                        'code_commit_state': ПРОВЕНАНС_НЕВІДОМИЙ}}
        revision = _sha(_bytes(identity))
        manifest = dict(identity, recorded_at=datetime.now(timezone.utc).isoformat())
        _publish(root / 'revisions' / (revision + '.json'), _bytes(manifest))
        return _descriptor(revision, _manifest(root, revision, farm))


def revisions(catalog, farm, field):
    records, бачено = [], set()
    for root in _roots(catalog, farm):
        for path in (root / 'revisions').glob('*.json'):
            if path.stem in бачено:
                continue
            value = _manifest(root, path.stem, farm)
            if field in value['field_objects']:
                бачено.add(path.stem)
                records.append(_descriptor(path.stem, value))
    return sorted(records, key=lambda x: (x['recorded_at'], x['revision_id']), reverse=True)


def _тека_ревізії(catalog, farm, revision):
    """Тека, де лежить маніфест ревізії (нова чи стара); немає ніде — FileNotFoundError, як і раніше."""
    _id(revision)
    roots = _roots(catalog, farm)
    for root in roots:
        if (root / 'revisions' / (revision + '.json')).is_file():
            return root
    return roots[0]


def read(catalog, farm, field, revision):
    root = _тека_ревізії(catalog, farm, revision)
    manifest = _manifest(root, revision, farm)
    digest = manifest['field_objects'].get(field)
    if digest is None:
        raise KeyError('FIELD_NOT_IN_ARCHIVED_REVISION')
    path = root / 'objects' / (_id(digest) + '.json.gz')
    try:
        with gzip.open(path, 'rb') as stream:
            content = stream.read()
    except EOFError as error:
        raise ValueError('ASSESSMENT_ARCHIVE_TRUNCATED_OBJECT') from error
    if _sha(content) != digest:
        raise ValueError('ASSESSMENT_ARCHIVE_INTEGRITY_ERROR')
    payload = json.loads(content)
    if payload.get('canonical_field_id') != field or (payload.get('farm') is not None and payload['farm'] != farm):
        raise ValueError('ASSESSMENT_ARCHIVE_CONTEXT_MISMATCH')
    return payload, _descriptor(revision, manifest)
