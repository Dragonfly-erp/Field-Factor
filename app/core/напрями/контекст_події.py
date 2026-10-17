"""Shared event selection for Screen 03, wrapping the existing Y0/event reader.

Selection never depends on a date, a price, a model or an admitted Y4. Event
identity remains owned by подія_сівби; the hash here is only UI correlation.
"""
import hashlib
import json
from . import подія_сівби as events

VERSION = 'shared-event-context/v1.0'


def _correlation(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     default=str).encode('utf-8')).hexdigest()


def catalog(field, data):
    raw = events.події_поля(field, data)
    options, unresolved = [], 0
    seen = set()
    for row in raw:
        if row.get('d2_event_role') not in events.ТЕРМІНАЛЬНІ:
            continue
        context = events.для_цілі(field, row['crop'], row['harvest_season'], data)
        actual = context.get('target_event') or {}
        address = context.get('address') or {}
        event_id = address.get('sowing_event_id')
        if not event_id or not actual:
            unresolved += 1
            continue
        if event_id in seen:
            continue
        seen.add(event_id)
        options.append({'farm_id': events._ферма(data), 'canonical_field_id': field,
            'crop': row['crop'], 'harvest_season': row['harvest_season'],
            'production_event_id': event_id, 'sowing_year': actual.get('sowing_year'),
            'event_role': actual.get('d2_event_role'),
            'input_snapshot_id': context.get('input_snapshot')})
    options.sort(key=lambda e: (-e['harvest_season'], e['crop'], e['production_event_id']))
    return options, unresolved


def select(field, data, requested=None):
    options, unresolved = catalog(field, data)
    mode = 'EXPLICIT_EVENT' if requested is not None else 'AUTO_LATEST_TERMINAL'
    selected = None
    if requested is not None:
        keys = ('farm_id', 'canonical_field_id', 'crop', 'harvest_season', 'production_event_id')
        if isinstance(requested, dict) and all(requested.get(k) is not None for k in keys):
            selected = next((e for e in options if all(e[k] == requested[k] for k in keys)), None)
        state = 'SELECTED' if selected else 'INVALID_SELECTED_EVENT'
    else:
        choice = events.вибрати(field, data)
        actual = choice.get('latest_terminal_event') or {}
        selected = next((e for e in options if e['production_event_id'] == actual.get('sowing_event_id')), None)
        state = 'SELECTED' if selected else choice.get('selection_state', 'NO_TERMINAL_EVENT_FOR_FIELD')
        if selected is None and actual and unresolved:
            state = 'EVENT_GRAIN_NOT_SUPPORTED_BY_D1'
    context = dict(selected or {'farm_id': events._ферма(data), 'canonical_field_id': field,
                               'input_snapshot_id': getattr(data,'знімок',None)}, selection_mode=mode, selection_state=state,
                   selection_context_id=_correlation([field, getattr(data,'знімок',None), mode, selected, requested]))
    return {'version': VERSION, 'context': context, 'events': options,
            'unresolved_terminal_events': unresolved,
            'unresolved_reason': 'EVENT_GRAIN_NOT_SUPPORTED_BY_D1' if unresolved else None,
            'selection_is_independent_of_model_and_money': True}


def bind(selection, seasons, data=None):
    """No mutation of existing D1/Y4 calculations; publish their exact binding."""
    bindings = []
    for event in selection['events']:
        indices = [i for i,s in enumerate(seasons)
                   if s['crop'] == event['crop'] and s['season'] == event['harvest_season']]
        index = indices[0] if len(indices) == 1 else None
        binding = {'event': event, 'season_index': index,
            'state': 'BOUND_TO_UNIQUE_EVENT' if index is not None else 'EVENT_RESULT_NOT_AVAILABLE',
            'unavailable_result_is_not_replaced_by_another_event': True}
        if index is None and data is not None:
            from . import зведення_сівби
            binding['d2_projection'] = зведення_сівби.зведення({'field': event['canonical_field_id'],
                'crop': event['crop'], 'season': event['harvest_season']}, data)['projection']
        bindings.append(binding)
    return bindings
