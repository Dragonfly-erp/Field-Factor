"""Read-only analytical review history; never a profile/approval input.

Private carrier keeps proposed windows, source descriptions and review notes.
The client gets an allowlisted status and links to already-known field events.
No threshold, QA verdict or approval is inferred from a high yield.
"""
import hashlib
import json
from pathlib import Path

SCHEMA = 'fieldfactor.sowing-review-history/v1'
STAGES = frozenset(('OBSERVED_CANDIDATE', 'FACTS_QA', 'COMPARABLE_CONTEXT',
    'CONTRAST_AND_RISK', 'MINIMUM_REVIEW_TRIGGER', 'CLIMATE_HOLDOUT',
    'METHOD_OWNER_DECISION', 'VERSION_ACTIVATION', 'FEEDBACK_MONITOR'))


def source_path(root, farm):
    return Path(root) / farm / '_АІК_звіт' / 'перегляди' / 'строки_сівби.json'


def load(root, farm):
    path = source_path(root, farm)
    try:
        raw = path.read_bytes()
    except FileNotFoundError:
        return {'state': 'NO_EVIDENCE', 'records': []}
    except OSError:
        return {'state': 'REVIEW_HISTORY_UNREADABLE', 'records': []}
    digest = hashlib.sha256(raw).hexdigest()
    try:
        value = json.loads(raw)
        if (not isinstance(value, dict) or value.get('schema') != SCHEMA
                or value.get('farm_id') != farm or not isinstance(value.get('records'), list)):
            raise ValueError('invalid review carrier')
    except (ValueError, UnicodeError):
        return {'state': 'REVIEW_HISTORY_INVALID', 'records': [], 'source_revision': digest}
    return {'state': 'AVAILABLE', 'records': value['records'], 'source_revision': digest}


def project(source, payload):
    """No free text, proposed dates/windows, private paths or authority claims."""
    result = {'schema': SCHEMA, 'state': source['state'],
        'source_revision': source.get('source_revision'), 'records': [],
        'unresolved_record_count': 0, 'profile_activation_performed': False,
        'past_assessments_recomputed': False, 'review_is_not_causal_evidence': True}
    known = {e['production_event_id']: e
             for e in payload.get('shared_selection', {}).get('events', [])}
    field, farm = payload.get('canonical_field_id'), payload.get('farm')
    scoped = [r for r in source['records'] if isinstance(r, dict)
              and r.get('farm_id') == farm and r.get('canonical_field_id') == field]
    identities = [r.get('review_id') for r in scoped]
    for row in scoped:
        identity, stage = row.get('review_id'), row.get('stage')
        refs, sources = row.get('event_ids'), row.get('sources')
        valid = (isinstance(identity, str) and bool(identity.strip())
            and identities.count(identity) == 1 and isinstance(stage, str) and stage in STAGES
            and isinstance(refs, list) and bool(refs)
            and all(isinstance(ref, str) and ref in known for ref in refs)
            and isinstance(sources, list) and bool(sources)
            and all(isinstance(s, dict) and isinstance(s.get('source_id'), str)
                    and s['source_id'].strip() and isinstance(s.get('sha256'), str)
                    and len(s['sha256']) == 64
                    and all(c in '0123456789abcdef' for c in s['sha256']) for s in sources))
        if not valid:
            result['unresolved_record_count'] += 1
            continue
        public_id = hashlib.sha256(json.dumps([farm, field, identity],
            ensure_ascii=False).encode('utf-8')).hexdigest()
        result['records'].append({'review_reference': public_id,
            'recorded_stage': stage, 'stage_is_source_assertion_not_system_verification': True,
            'supporting_events': [known[ref] for ref in sorted(set(refs))],
            'source_references': sorted({s['sha256'] for s in sources}),
            'source_count': len({s['sha256'] for s in sources}),
            'active_profile_changed': False})
    result['records'].sort(key=lambda r: r['review_reference'])
    if source['state'] == 'AVAILABLE':
        result['state'] = ('AVAILABLE_WITH_UNRESOLVED_RECORDS' if result['unresolved_record_count']
                           else 'AVAILABLE' if result['records'] else 'NO_EVIDENCE')
    return result


def attach(root, farm, payloads):
    source = load(root, farm)
    for payload in payloads.values():
        portrait = payload.get('historical_portrait')
        if isinstance(portrait, dict):
            portrait['review_history'] = project(source, payload)
