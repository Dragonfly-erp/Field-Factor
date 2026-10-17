"""Descriptive D1/D2 history from admitted facts and already computed results.

The portrait is scoped to the input snapshot, never to the selected season.
It does not run models, add money, infer trends, or change profile admission.
"""
from collections import Counter
import statistics
from . import подія_сівби as events
from . import локальна_сівба as local
from .контекст_події import _correlation


def _distribution(values):
    return {'n': len(values), 'median': statistics.median(values) if values else None,
            'min': min(values) if values else None, 'max': max(values) if values else None,
            'one_observation': len(values) == 1}


def build(field, data, selection, seasons):
    groups, records = {}, []
    for event in selection['events']:
        crop, year = event['crop'], event['harvest_season']
        context = events.для_цілі(field, crop, year, data)
        ready = next((s for s in seasons if s['crop'] == crop and s['season'] == year), None)
        directions = {d['direction_key']: d for d in (ready or {}).get('directions', [])}
        d1 = directions.get('hybrid') or {}
        d2 = (directions.get('sowing', {}).get('component_assessments') or {}).get('d2_client_projection') or {}
        op = data.операція(field, year) if hasattr(data, 'операція') else {}
        # Use the existing reconciled, unit-aware rate from the result first.
        rate_fact = (d1.get('quantities') or {}).get('seeding_rate') or {}
        rate = local.number(rate_fact.get('value'))
        unit = rate_fact.get('unit')
        if rate is None and not op.get('source_conflict'):
            rate, unit = local.number(op.get('норма_висіву')), op.get('одиниця')
        genotype = op.get('гібрид') if not op.get('source_conflict') else None
        group = groups.setdefault(crop, {'crop': crop, 'terminal_events': 0, 'rates': {},
            'genotypes': Counter(), 'factual_sowing_month_days': Counter(),
            'factual_intervals': 0, 'date_known': 0, 'j_counts': Counter(),
            'd1_rate_states': Counter(), 'd1_rate_assessed_events': 0,
            'd1_genotype_states': Counter(), 'gaps': Counter(),
            'supporting_events': []})
        group['terminal_events'] += 1
        group['supporting_events'].append(event['production_event_id'])
        if rate is not None and unit:
            group['rates'].setdefault(unit, []).append(rate)
        else:
            group['gaps']['NO_RECORDED_RATE_WITH_UNIT'] += 1
        if genotype:
            group['genotypes'][str(genotype)] += 1
        else:
            group['gaps']['NO_RECORDED_GENOTYPE'] += 1
        day = context.get('factual_single_day')
        interval = context.get('factual_interval')
        if day:
            group['factual_sowing_month_days'][str(day)[5:]] += 1
            group['date_known'] += 1
        elif interval:
            group['factual_intervals'] += 1
            group['date_known'] += 1
        else:
            group['gaps'][context.get('no_factual_date_reason') or 'NO_FACTUAL_SOWING_DATE'] += 1
        j = (d2.get('J') or {}).get('class', 'UNKNOWN')
        group['j_counts'][j] += 1
        components = d1.get('component_assessments') or {}
        rate_state = ((components.get('rate_expert_response') or {}).get('past_assessment') or {}).get('state', 'UNKNOWN')
        group['d1_rate_states'][rate_state] += 1
        if ((components.get('rate_expert_response') or {}).get('past_assessment') or {}).get('loss_percent') is not None:
            group['d1_rate_assessed_events'] += 1
        genotype_states = (components.get('genotype_bipolar_2x2') or {}).get('past') or {}
        for origin, cell in genotype_states.items():
            if isinstance(cell, dict):
                group['d1_genotype_states'][origin + ':' + str(cell.get('state') or 'UNKNOWN')] += 1
        records.append({'event': event, 'factual_date': day, 'factual_interval': interval,
            'recorded_rate': rate, 'recorded_rate_unit': unit, 'recorded_genotype': genotype,
            'j_class': j, 'result_available': ready is not None,
            'result_reference': {'production_event_id': event['production_event_id'],
                                 'crop': crop, 'harvest_season': year},
            'future_readings_are_scenarios_not_realized_history': True})
    output_groups = []
    for crop, group in sorted(groups.items()):
        n = group['terminal_events']
        m = sum(v for k,v in group['j_counts'].items() if k in ('CORE','ACCEPTABLE','OUTSIDE'))
        group['rates'] = [{'unit': unit, **_distribution(values)} for unit,values in sorted(group['rates'].items())]
        group['j_recurrence'] = {k: {'count': group['j_counts'].get(k,0), 'assessed_events': m,
            'terminal_events': n, 'fraction_of_assessed': group['j_counts'].get(k,0)/m if m else None}
            for k in ('CORE','ACCEPTABLE','OUTSIDE')}
        for key in ('genotypes','factual_sowing_month_days','j_counts','d1_rate_states','d1_genotype_states','gaps'):
            group[key] = dict(sorted(group[key].items()))
        output_groups.append(group)
    years = sorted({e['harvest_season'] for e in events.події_поля(field,data)
                    if e.get('d2_event_role') in events.ТЕРМІНАЛЬНІ})
    total = len(records) + selection['unresolved_terminal_events']
    assessed = sum(r['j_class'] in ('CORE','ACCEPTABLE','OUTSIDE') for r in records)
    snapshot = getattr(data, 'знімок', None)
    return {'mode': 'HISTORICAL_PORTRAIT', 'scope_id': _correlation([field,snapshot,'ALL_TERMINAL_EVENTS']),
        'farm_id': events._ферма(data), 'canonical_field_id': field, 'input_snapshot_id': snapshot,
        'scope': 'ALL_AVAILABLE_TERMINAL_EVENTS_OF_FIELD_AS_OF_INPUT_SNAPSHOT',
        'period_from': min(years) if years else None, 'period_to': max(years) if years else None,
        'harvest_seasons_present': years, 'crop_filter': None, 'terminal_event_count': total,
        'harvest_seasons_without_terminal_records': [y for y in range(min(years), max(years)+1)
            if y not in years] if years else [],
        'unique_season_count': len(years), 'assessed_event_count': assessed,
        'unknown_event_count': total-assessed, 'unresolved_terminal_events': selection['unresolved_terminal_events'],
        'groups': output_groups, 'events': records,
        'source_links': [r['result_reference'] for r in records],
        'dates_are_factual_month_day_distribution_not_arithmetic_mean': True,
        'selected_season_does_not_filter_history': True,
        'new_historical_money_total': None, 'money_and_readings_are_not_summed': True,
        'profile_or_field_type_changed_by_portrait': False}
