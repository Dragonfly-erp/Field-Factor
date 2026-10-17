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

SCHEMA = 'fieldfactor.assessment-history/v1'
_LOCK = threading.RLock()
_ID = re.compile(r'^[0-9a-f]{64}$')


def _bytes(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(',', ':'), allow_nan=False).encode('utf-8')


def _sha(value):
    return hashlib.sha256(value).hexdigest()


def _root(catalog, farm):
    # Only hashes become path components. The override is for isolated replay;
    # its namespace still includes the absolute catalog and exact farm.
    catalog = Path(catalog).resolve()
    base = Path(os.environ.get('FF_SCREEN03_HISTORY_ROOT') or catalog / '_screen03_history').resolve()
    scope = _sha(_bytes([str(catalog), farm]))
    root = base / scope
    # Windows hard-link publication still needs the extended path spelling
    # in a deeply nested workspace, even when ordinary Python open succeeds.
    if os.name == 'nt' and not str(root).startswith('\\\\?\\'):
        raw = str(root)
        root = Path('\\\\?\\UNC\\' + raw[2:] if raw.startswith('\\\\') else '\\\\?\\' + raw)
    return root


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
    if value.get('schema') != SCHEMA or value.get('farm') != farm or _sha(_bytes(identity)) != revision:
        raise ValueError('ASSESSMENT_ARCHIVE_INTEGRITY_ERROR')
    return value


def _descriptor(revision, value):
    return {'schema': SCHEMA, 'revision_id': revision,
            'input_snapshot_id': value['snapshot'], 'recorded_at': value['recorded_at'],
            'field_count': len(value['field_objects']),
            'recorded_at_is_assessment_archive_time': True}


def save(catalog, farm, snapshot, fields):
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
        identity = {'schema': SCHEMA, 'farm': farm, 'snapshot': snapshot, 'field_objects': objects}
        revision = _sha(_bytes(identity))
        manifest = dict(identity, recorded_at=datetime.now(timezone.utc).isoformat())
        _publish(root / 'revisions' / (revision + '.json'), _bytes(manifest))
        return _descriptor(revision, _manifest(root, revision, farm))


def revisions(catalog, farm, field):
    root = _root(catalog, farm)
    records = []
    for path in (root / 'revisions').glob('*.json'):
        value = _manifest(root, path.stem, farm)
        if field in value['field_objects']:
            records.append(_descriptor(path.stem, value))
    return sorted(records, key=lambda x: (x['recorded_at'], x['revision_id']), reverse=True)


def read(catalog, farm, field, revision):
    root = _root(catalog, farm)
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
