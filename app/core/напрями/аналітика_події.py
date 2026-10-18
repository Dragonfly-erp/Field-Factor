"""Read-only, allowlisted observations. Never evaluates a policy or money.

The calendar is centred on the recorded date, not a recommended window.
Peer points are descriptive observations, not a causal contrast.
"""
from datetime import date, timedelta
import math


def number(value):
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) else None


def record(payload, event_id):
    rows = (payload.get('historical_portrait') or {}).get('events') or []
    return next((r for r in rows if r['event']['production_event_id'] == event_id), None)


def build(data, fields, field_id, event_id, snapshot, source_revision):
    payload = fields.get(field_id) or {}
    chosen = record(payload, event_id)
    if chosen is None:
        return {'є': False, 'стан': 'EVENT_NOT_IN_FIELD'}
    event = chosen['event']
    crop, year = event['crop'], event['harvest_season']
    result = {'є': True, 'schema': 'screen03-observations/v1',
              'field_id': field_id, 'event_id': event_id, 'snapshot': snapshot,
              'source_revision': source_revision, 'crop': crop, 'harvest_season': year}
    # Facts remain available independently of either monetary model. Join by
    # admitted event, crop and harvest year; never borrow another crop's journal.
    history = []
    for item in (payload.get('historical_portrait') or {}).get('events') or []:
        e = item['event']
        if e['crop'] != crop:
            continue
        seasons = [s for s in payload.get('seasons', [])
                   if s['crop'] == crop and s['season'] == e['harvest_season']]
        operation = getattr(data, 'операція', lambda *args: {})(field_id, e['harvest_season']) or {}
        matches = [r for r in (payload.get('historical_portrait') or {}).get('events') or []
                   if r['event']['crop'] == crop and r['event']['harvest_season'] == e['harvest_season']]
        valid = (len(matches) == 1 and not operation.get('source_conflict')
                 and operation.get('культура') == crop)
        row = {'event_id': e['production_event_id'], 'harvest_season': e['harvest_season'],
               'date': item.get('factual_date'), 'rate': number(item.get('recorded_rate')),
               'rate_unit': item.get('recorded_rate_unit'),
               'yield_t_ha': number((seasons[0].get('signed_yield') or {}).get('actual_yield_t_ha')) if len(seasons) == 1 and len(matches) == 1 else None,
               'operation_state': 'RECORDED' if valid else 'NO_UNAMBIGUOUS_OPERATION',
               'nitrogen_kg_ha': number(operation.get('N_кг_га')) if valid else None,
               'phosphorus_kg_ha': number(operation.get('P2O5_кг_га')) if valid else None,
               'potassium_kg_ha': number(operation.get('K2O_кг_га')) if valid else None,
               'sulfur_kg_ha': number(operation.get('S_кг_га')) if valid else None,
               'tillage': [str(operation[k]) for k in ('обробіток_1', 'обробіток_2', 'обробіток_3')
                           if valid and operation.get(k)]}
        history.append(row)
    result['practice_history'] = {'scope': 'SAME_FIELD_AND_CROP',
        'is_causal_comparison': False, 'rows': sorted(history, key=lambda r: r['harvest_season'])}
    # Only completed events already admitted by the shared event selector.
    peers = []
    for code, item in fields.items():
        for row in (item.get('historical_portrait') or {}).get('events') or []:
            e = row['event']
            if e['crop'] != crop or e['harvest_season'] != year:
                continue
            season = next((s for s in item.get('seasons', []) if s['crop'] == crop and s['season'] == year), {})
            peers.append({'field_id': code, 'event_id': e['production_event_id'],
                          'date': row.get('factual_date'), 'rate': number(row.get('recorded_rate')),
                          'rate_unit': row.get('recorded_rate_unit'),
                          'yield_t_ha': number((season.get('signed_yield') or {}).get('actual_yield_t_ha'))})
    result['peers'] = {'scope': 'SAME_CROP_AND_HARVEST_SEASON', 'causal_effect_established': False,
                       'rows': peers, 'n_events': len(peers),
                       'n_peer_events': sum(r['event_id'] != event_id for r in peers),
                       'source': 'ADMITTED_TERMINAL_EVENTS_AND_RECORDED_PRACTICE'}
    from .погода_сівби import ряд_поля
    link = ряд_поля(data.реєстр.get(field_id), data.добові_ряди, field_id)
    provenance = getattr(data.контекст, 'добовий_провенанс', {}) or {}
    weather = {'state': link.get('state'), 'weather_point': link.get('weather_point'),
               'distance_km': number(link.get('distance_km')), 'source_nature': provenance.get('nature'),
               'source_sha256': provenance.get('sha256'), 'rows': [],
               'source_first_date': provenance.get('first_date'),
               'source_last_date': provenance.get('last_date'),
               'is_field_sensor_measurement': False, 'period_basis': 'RECORDED_SOWING_DATE_PLUS_MINUS_14_DAYS'}
    result['weather'] = weather
    try:
        actual = date.fromisoformat(chosen.get('factual_date') or '')
    except ValueError:
        weather['state'] = 'NO_UNAMBIGUOUS_RECORDED_DATE'
        return result
    series = link.get('series') or {}
    if not series:
        return result
    dates = series.get('дати') or []
    if len(dates) != len(set(dates)):
        weather['state'] = 'DUPLICATE_WEATHER_DATES'
        return result
    indices = {d: i for i, d in enumerate(dates)}
    columns = {'air_c': ('ряди', 'temperature_2m_mean (°C)'),
               'rain_mm': ('ряди', 'precipitation_sum (mm)'),
               'modelled_soil_c': ('модельовані_ряди', 'soil_temperature_0_to_7cm_mean (°C)')}
    for offset in range(-14, 15):
        day = (actual + timedelta(days=offset)).isoformat()
        i = indices.get(day)
        row = {'date': day, 'is_sowing_date': offset == 0}
        for key, (bucket, column) in columns.items():
            values = (series.get(bucket) or {}).get(column) or []
            row[key] = number(values[i]) if i is not None and i < len(values) else None
        weather['rows'].append(row)
    weather['state'] = 'AVAILABLE' if any(r['air_c'] is not None or r['rain_mm'] is not None for r in weather['rows']) else 'NO_DAILY_VALUES_IN_PERIOD'
    weather['coverage'] = {key: sum(r[key] is not None for r in weather['rows']) for key in columns}
    return result
