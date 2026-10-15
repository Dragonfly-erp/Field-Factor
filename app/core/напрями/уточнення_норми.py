"""Documented seeding-rate corrections in the existing private practice carrier.

No agronomic defaults or conversion rules. Originals remain intact. Each revision
names one farm/field/crop/season and the exact operation it corrects.
"""
import hashlib
import json
import math
import os
import stat
from pathlib import Path
import threading
from datetime import datetime, timezone
from uuid import uuid4

from . import оголошена_практика as OP
from app.core.еталон import джерела as DJ

UNITS = ('насінин/га', 'тис. насінин/га', 'насінин/м2', 'кг/га')
KEY = 'seeding_rate_clarifications'
LOCK = threading.RLock()


def fingerprint(row):
    return hashlib.sha256(json.dumps(row or {}, ensure_ascii=False, sort_keys=True,
                                     default=str).encode('utf-8')).hexdigest()


def latest(records, field, crop, season):
    return next((r for r in reversed(records or []) if isinstance(r, dict)
                 and (r.get('field_id'), r.get('crop'), r.get('season')) ==
                 (field, crop, season)), None)


def describe(row, records, field, crop, season):
    record = latest(records, field, crop, season)
    state = 'ORIGINAL_OPERATION'
    if record:
        if record.get('action') == 'restore':
            state = 'ORIGINAL_RESTORED'
        elif record.get('source_operation_sha256') != fingerprint(row):
            state = 'SOURCE_CHANGED_RECHECK_REQUIRED'
        elif record.get('action') == 'save' and valid_value(record.get('value'), record.get('unit')) and all(
                isinstance(record.get(k), str) and record[k].strip()
                for k in ('source_locator', 'author', 'recorded_at', 'revision')):
            state = 'DOCUMENTED_RATE_CLARIFICATION'
        else:
            state = 'INVALID_CLARIFICATION'
    return {'state': state, 'revision': (record or {}).get('revision'),
            'allowed_units': list(UNITS),
            'source_operation_sha256': fingerprint(row),
            'original_value': row.get('норма_висіву'),
            'original_unit': row.get('одиниця'),
            'record': record, 'original_operation_preserved': True,
            'is_scenario_parameter': False}


def valid_value(value, unit):
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(value) and value > 0 and unit in UNITS)


def apply(row, records, field, crop, season):
    info = describe(row, records, field, crop, season)
    if info['state'] != 'DOCUMENTED_RATE_CLARIFICATION':
        return row
    record = info['record']
    return dict(row, норма_висіву=record['value'], одиниця=record['unit'],
                норма_висіву_текстом=False)


def _safe(root, path):
    # resolve also detects Windows junctions leaving the selected data root.
    if not path.resolve().is_relative_to(root.resolve()):
        raise ValueError('Носій уточнення виходить за межі картотеки')
    current = path
    while current != root:
        try:
            reparse = getattr(current.lstat(), 'st_file_attributes', 0) & getattr(stat, 'FILE_ATTRIBUTE_REPARSE_POINT', 0x400)
        except FileNotFoundError:
            reparse = False
        if current.is_symlink() or reparse:
            raise ValueError('Носій уточнення не може бути символічним посиланням')
        current = current.parent
    return path


def write(root, farm, field, crop, season, row, request):
    """Caller has verified canonical farm/field/season. Atomic, revision guarded."""
    if not isinstance(request, dict) or set(request) - {
            'action', 'value', 'unit', 'source_locator', 'author',
            'expected_revision', 'source_operation_sha256'}:
        raise ValueError('Невідомі поля уточнення')
    if not OP._безпечний_farm(farm):
        raise ValueError('Непридатний ідентифікатор господарства')
    action = request.get('action')
    if action not in ('save', 'restore') or 'expected_revision' not in request:
        raise ValueError('Потрібні дія та версія уточнення')
    for key in ('source_locator', 'author'):
        value = request.get(key)
        if not isinstance(value, str) or not value.strip() or len(value) > 2000:
            raise ValueError('Потрібні конкретне джерело та автор уточнення')
    if action == 'save' and not valid_value(request.get('value'), request.get('unit')):
        raise ValueError('Потрібні додатна скінченна норма та підтримана фізична одиниця')
    if row.get('source_conflict'):
        raise ValueError('Спочатку узгодьте культуру запису з історією поля')
    if request.get('source_operation_sha256') != fingerprint(row):
        raise ValueError('Первинний запис змінився. Оновіть картку перед уточненням')
    root = Path(root)
    target = _safe(root, root / farm / '_АІК_звіт' / 'практика' / OP.ІМʼЯ_ФАЙЛУ)
    registry = root / DJ.ДЖЕРЕЛА['field_registry'][0]
    registry_hash = hashlib.sha256(registry.read_bytes()).hexdigest()
    with LOCK:
        declaration, provenance = OP.прочитати(root, farm)
        if provenance['state'] not in (OP.НОСІЙ_ОК, OP.НОСІЙ_НЕМА):
            raise ValueError('Приватний носій має непідтверджене походження; його не перезаписано')
        if provenance['state'] == OP.НОСІЙ_ОК:
            carrier = target if provenance['origin'] == 'FARM_SCOPED' else (
                root / '_АІК_звіт' / 'практика' / OP.ІМʼЯ_ФАЙЛУ)
            document = json.loads(_safe(root, carrier).read_text(encoding='utf-8'))
        else:
            document = {'crops': {}, 'ambiguous': {}, 'provenance': {
                'farm_id': farm, 'field_registry_sha256': registry_hash,
                'version': 'field-rate-clarifications/1.0',
                'declared_on': datetime.now(timezone.utc).date().isoformat()}}
        records = document.setdefault(KEY, [])
        if not isinstance(records, list):
            raise ValueError('Історія уточнень пошкоджена; нічого не записано')
        previous = latest(records, field, crop, season)
        if request['expected_revision'] != (previous or {}).get('revision'):
            raise ValueError('Уточнення вже змінилося в іншій картці. Оновіть екран')
        record = {'field_id': field, 'crop': crop, 'season': season,
                  'action': action, 'revision': str(uuid4()),
                  'supersedes_revision': (previous or {}).get('revision'),
                  'source_operation_sha256': fingerprint(row),
                  'original_value': row.get('норма_висіву'),
                  'original_unit': row.get('одиниця'),
                  'source_locator': request['source_locator'].strip(),
                  'author': request['author'].strip(),
                  'recorded_at': datetime.now(timezone.utc).isoformat(),
                  'origin': 'DOCUMENTED_RATE_CLARIFICATION',
                  'value': request.get('value') if action == 'save' else None,
                  'unit': request.get('unit') if action == 'save' else None}
        records.append(record)
        target.parent.mkdir(parents=True, exist_ok=True)
        _safe(root, target)
        temporary = target.with_name(target.name + '.' + uuid4().hex + '.tmp')
        try:
            with temporary.open('x', encoding='utf-8', newline='\n') as output:
                json.dump(document, output, ensure_ascii=False, indent=2, allow_nan=False)
                output.write('\n')
                output.flush()
                os.fsync(output.fileno())
            os.replace(temporary, target)
        finally:
            temporary.unlink(missing_ok=True)
        return record
