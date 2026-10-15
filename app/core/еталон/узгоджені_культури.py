"""Read the existing F5 crop resolution; never rewrite the source journal.

The saved resolution is usable only while its source anchors still match.
Inferred harvest dates are retained as provenance, not promoted to observations.
"""
import hashlib
import json
import math
from pathlib import Path


ШЛЯХ = Path('_F5') / 'звірка.json'


def _назва(value):
    return str(value or '').strip().casefold().replace('_', ' ')


def прочитати(root, history, operations, fields):
    path = Path(root) / ШЛЯХ
    if not path.exists():
        return {}, {'state': 'ABSENT', 'applied': 0}
    raw = path.read_bytes()
    try:
        records = json.loads(raw.decode('utf-8-sig'))
    except (ValueError, UnicodeError):
        return {}, {'state': 'INVALID_CARRIER', 'applied': 0}
    if not isinstance(records, list):
        return {}, {'state': 'INVALID_CARRIER', 'applied': 0}
    provenance = {'state': 'READ', 'logical_source': ШЛЯХ.as_posix(),
                  'sha256': hashlib.sha256(raw).hexdigest(), 'applied': 0,
                  'rejected': [], 'raw_sources_are_preserved': True}
    histories, journals, candidates = {}, {}, {}
    for row in history:
        histories.setdefault((row.get('field_id'), row.get('рік')), []).append(row)
    for row in operations or ():
        journals.setdefault((row.get('field_id'), row.get('рік')), []).append(row)
    for row in records:
        if isinstance(row, dict) and row.get('статус_розвʼязання') == 'SOURCE_CONFLICT_RESOLVED':
            key = (row.get('поле'), row.get('рік_збирання'))
            candidates.setdefault(key, []).append(row)
    resolved = {}
    for key, rows in candidates.items():
        if key[0] not in fields:
            continue
        hs, ops = histories.get(key, []), journals.get(key, [])
        reason = None
        if len(rows) != 1 or len(hs) != 1 or len(ops) != 1:
            reason = 'AMBIGUOUS_SOURCE_ROWS'
        else:
            row, h, op = rows[0], hs[0], ops[0]
            anchors = (
                _назва(h.get('культура')) == _назва(row.get('культура_з_історії')),
                _назва(op.get('культура')) == _назва(row.get('культура_з_операцій')),
                str(op.get('дата_посіву')) == str(row.get('дата_сівби_заявлена')),
                str(h.get('дата_збирання')) == str(row.get('дата_збирання_заявлена')),
                _назва(op.get('культура')) == _назва(row.get('розвʼязана_культура')),
                row.get('впевненість_розвʼязання') in (
                    'RESOLVED_HIGH_CONFIDENCE', 'RESOLVED_MEDIUM_CONFIDENCE'),
                bool(row.get('підстави')),
            )
            try:
                yield_matches = math.isclose(float(h.get('врожайність_ц_га')) / 10,
                                             float(row.get('урожай_т_га')), abs_tol=1e-8)
            except (ValueError, TypeError):
                yield_matches = False
            if not all(anchors) or not yield_matches:
                reason = 'RESOLUTION_SOURCE_ANCHORS_CHANGED'
        if reason:
            provenance['rejected'].append({'field': key[0], 'season': key[1], 'reason': reason})
            continue
        resolved[key] = {
            'crop': op['культура'], 'raw_crop': h['культура'],
            'state': row['статус_розвʼязання'], 'source': ШЛЯХ.as_posix(),
            'source_sha256': provenance['sha256'], 'basis': row['підстави'],
            'harvest_date_status': row.get('природа_дати_збирання'),
            'inferred_harvest_date': row.get('дата_збирання_вжита')
                if row.get('природа_дати_збирання') == 'INFERRED_DATE' else None,
            'inferred_date_is_not_observed': True,
        }
    provenance['applied'] = len(resolved)
    return resolved, provenance
