"""Owner-approved maize R6 screening; isolated clock, LOW, no yield/money model.

The frozen parameter/approval files retain their pre-GO activation flags.
The separate, hash-bound implementation receipt authorizes this runtime only.
No group is assigned by FAO or by a manufacturer's maturity adjective.
"""
from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path
import hashlib
import json
import math
import statistics

PARAMS = Path(__file__).with_name('params')
TMAX = 'temperature_2m_max (°C)'
TMIN = 'temperature_2m_min (°C)'
TMEAN = 'temperature_2m_mean (°C)'
DAY = timedelta(days=1)


@lru_cache(maxsize=1)
def parameters():
    raw = (PARAMS / 'd1_maize_maturity_low_v1.json').read_bytes()
    approval = (PARAMS / 'd1_maize_maturity_owner_approval.json').read_bytes()
    go = json.loads((PARAMS / 'd1_maize_maturity_implementation_go.json').read_text(encoding='utf-8'))
    p, a = json.loads(raw), json.loads(approval)
    if not (go.get('implementation_go') is True
            and go.get('parameters_sha256') == hashlib.sha256(raw).hexdigest()
            and go.get('approval_sha256') == hashlib.sha256(approval).hexdigest()
            and a.get('status') == 'OWNER_APPROVED_LOW_METHOD'
            and p.get('owner_method_approval', {}).get('record_sha256') == go['approval_sha256']):
        raise ValueError('MAIZE_METHOD_NOT_AUTHORIZED_OR_HASH_MISMATCH')
    return p


def number(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def as_date(x):
    try:
        return date.fromisoformat(str(x))
    except (TypeError, ValueError):
        return None


def thermal(tmax, tmin):
    p = parameters()['thermal_clock']
    base, cap = p['base_c']['value'], p['max_cap_c']['value']
    if not number(tmax) or not number(tmin) or tmax < tmin or tmin > cap:
        return None
    return max(0., (min(cap, max(base, tmax)) + max(base, tmin))/2 - base)


def quantile(values, q):
    if not values:
        return None
    a = sorted(values)
    z = (len(a)-1)*q
    lo, hi = math.floor(z), math.ceil(z)
    return a[lo] + (a[hi]-a[lo])*(z-lo)


def ordinal(d):
    return (date(2001, d.month, d.day)-date(2001, 1, 1)).days+1


def month_day(n):
    return (date(2001, 1, 1)+DAY*(n-1)).strftime('%m-%d')


@lru_cache(maxsize=8)
def _series(dates, maxima, minima, means):
    """One immutable point cache; full-year validation never zero-fills a gap."""
    p = parameters()
    if not dates or any(len(x) != len(dates) for x in (maxima, minima, means)):
        return {'reason': 'WEATHER_ARRAYS_ABSENT_OR_UNALIGNED'}
    ds = [as_date(x) for x in dates]
    if any(d is None for d in ds) or any(b-a != DAY for a, b in zip(ds, ds[1:])):
        return {'reason': 'WEATHER_DATES_DUPLICATE_UNSORTED_OR_GAPPED'}
    if any(number(a) and number(b) and a < b for a, b in zip(maxima, minima)):
        return {'reason': 'WEATHER_TMAX_BELOW_TMIN'}
    by_year = {}
    for d, tx, tn, tm in zip(ds, maxima, minima, means):
        by_year.setdefault(d.year, []).append((d, tx, tn, tm))
    years = {}
    for y, rows in by_year.items():
        start, confirmation, run = None, None, 0
        lo, hi = p['window']['search_months']['value']
        for d, tx, tn, tm in rows:
            if not lo <= d.month <= hi:
                continue
            if not number(tm) or tm < p['window']['threshold_c']['value']:
                run, start = 0, None
                continue
            if run == 0:
                start = d
            run += 1
            if run == p['window']['sustain_days']['value']:
                confirmation = d
                break
        complete = (len(rows) == (date(y+1, 1, 1)-date(y, 1, 1)).days
                    and all(number(tm) and thermal(tx, tn) is not None for _, tx, tn, tm in rows))
        frost = {key: next((d for d, _, tn, _ in rows
                           if d.strftime('%m-%d') >= p['end']['search_start_month_day']['value']
                           and number(tn) and tn <= threshold), None)
                 for key, threshold in p['end']['frost_thresholds_c']['value'].items()}
        years[y] = {'complete': complete, 'confirmation': confirmation,
                    'transition_start': start if confirmation else None, 'frost': frost,
                    'heat': {d: thermal(tx, tn) for d, tx, tn, _ in rows}}
    return {'reason': None, 'years': years, 'first_year': ds[0].year,
            'last_date': ds[-1].isoformat()}


def climate(row, cutoff, local_window=None, descriptive=False):
    """Prior completed calendar years only; each period has its own median date.

    A supplied local window must be documented, known at cutoff, and carry
    three explicit scenario dates. Malformed overrides fail closed, rather
    than silently switching the agronomic method back to the climate proxy.
    """
    p = parameters()
    cut = as_date(cutoff)
    result = {'state': 'INSUFFICIENT', 'reason_code': None, 'scenarios': [],
              'knowledge_cutoff': str(cutoff), 'clock_id': p['thermal_clock']['id'],
              'formula': p['thermal_clock']['formula'], 'confidence': 'LOW',
              'weather_kind': 'MODELLED_GRID_REANALYSIS_NOT_FIELD_MEASUREMENT',
              'uses_future_actual_weather': False, 'partial_years_excluded': [],
              'local_window': local_window, 'descriptive_scenarios': []}
    if cut is None:
        return dict(result, reason_code='KNOWLEDGE_CUTOFF_UNKNOWN')
    data = (row or {}).get('ряди') or {}
    ds = tuple((row or {}).get('дати') or ())
    arrays = [tuple(data.get(k) or ()) for k in (TMAX, TMIN, TMEAN)]
    if any(len(a) != len(ds) for a in arrays):
        return dict(result, reason_code='WEATHER_ARRAYS_ABSENT_OR_UNALIGNED')
    if any(as_date(d) is None for d in ds):
        return dict(result, reason_code='WEATHER_DATES_DUPLICATE_UNSORTED_OR_GAPPED')
    # The assessed season and later values must not change a prior decision,
    # even when those future temperatures are missing or out of domain.
    positions = [i for i, d in enumerate(ds) if as_date(d).year < cut.year]
    parsed = _series(tuple(ds[i] for i in positions),
                     *(tuple(a[i] for i in positions) for a in arrays))
    if parsed['reason']:
        return dict(result, reason_code=parsed['reason'])
    local_dates = None
    if local_window is not None:
        known = as_date(local_window.get('known_as_of'))
        local_dates = local_window.get('scenario_month_days')
        if (not known or known > cut or not local_window.get('source')
                or not isinstance(local_dates, dict)
                or set(local_dates) != set(p['window']['sowing_offsets']['value'])
                or any(as_date('2001-'+str(md)) is None for md in local_dates.values())
                or not local_dates['early'] <= local_dates['middle'] <= local_dates['late']):
            return dict(result, reason_code='LOCAL_OPTIMAL_WINDOW_UNQUALIFIED_AT_CUTOFF')
    last = cut.year-1
    periods = [('RECENT20', last-p['climate']['primary_length']['value']+1, last),
               ('RECENT15', last-p['climate']['robustness_length']['value']+1, last)]
    if descriptive:
        periods += [('ROLLING30', last-29, last), ('FULL35', last-34, last)]
        if last >= 2020:
            periods += [('WMO30', 1991, 2020)]
    years = parsed['years']
    result['partial_years_excluded'] = sorted(set(
        [y for y, d in years.items() if not d['complete']]
        + [as_date(d).year for d in ds if as_date(d).year >= cut.year]))
    result['window_source'] = 'DOCUMENTED_LOCAL_OPTIMUM' if local_dates else p['window']['type']
    for name, first, end in periods:
        yy = list(range(first, end+1))
        confirmations = [years.get(y, {}).get('confirmation') for y in yy]
        valid_dates = [ordinal(d) for d in confirmations if d]
        anchor = math.floor(statistics.median(valid_dates)+.5) if valid_dates else None
        sow_dates = local_dates or ({k: month_day(anchor+off)
                     for k, off in p['window']['sowing_offsets']['value'].items()} if anchor else {})
        for sow, md in sow_dates.items():
            for endpoint in p['end']['frost_thresholds_c']['value']:
                annual = []
                for y in yy:
                    one = years.get(y, {})
                    sowing = as_date(f'{y}-{md}')
                    frost = one.get('frost', {}).get(endpoint)
                    reason = None
                    if not one.get('complete'):
                        reason = 'WEATHER_YEAR_INCOMPLETE_OR_OUTSIDE_CLOCK_DOMAIN'
                    elif frost is None:
                        reason = 'END_NOT_OBSERVED'
                    elif sowing is None or sowing >= frost:
                        reason = 'SOWING_NOT_BEFORE_ENDPOINT'
                    value = None if reason else math.fsum(one['heat'][sowing+DAY*i]
                                                         for i in range((frost-sowing).days))
                    annual.append({'year': y, 'resource_C_day': value, 'reason_code': reason,
                                   'sowing': str(sowing) if sowing else None,
                                   'frost': str(frost) if frost else None,
                                   'transition_start': str(one['transition_start']) if one.get('transition_start') else None,
                                   'transition_confirmation': str(one['confirmation']) if one.get('confirmation') else None})
                values = [a['resource_C_day'] for a in annual if a['resource_C_day'] is not None]
                valid = (len(values) == len(yy) and len(values) >= p['climate']['minimum_years']['value']
                         and (local_dates is not None or len(valid_dates) == len(yy)))
                s = {'period': name, 'from_year': first, 'to_year': end, 'sowing': sow,
                     'endpoint': endpoint, 'frost_threshold_c': p['end']['frost_thresholds_c']['value'][endpoint],
                     'sowing_md': md, 'n': len(values), 'n_expected': len(yy),
                     'valid_for_decision': bool(valid), 'median': statistics.median(values) if values else None,
                     'min': min(values) if values else None, 'max': max(values) if values else None,
                     'quantiles': {str(q): quantile(values, q) for q in p['decision']['quantiles']['value']},
                     'annual': annual}
                result['scenarios' if name in p['climate']['decision_periods'] else 'descriptive_scenarios'].append(s)
    if len(result['scenarios']) == 12 and all(s['valid_for_decision'] for s in result['scenarios']):
        result.update(state='CLIMATE_READY', reason_code=None)
    else:
        result['reason_code'] = 'REQUIRED_CLIMATE_SCENARIOS_INCOMPLETE'
    return result


def qualify(identity, passport, cutoff):
    """Validate an explicit catalogue assignment; never create one."""
    from app.core.напрями import генотип as G
    p = parameters()
    assignment = (passport or {}).get('maturity_assignment')
    base = {'state': 'INSUFFICIENT', 'group_id': None, 'assignment': assignment,
            'genotype_id': (passport or {}).get('genotype_id'), 'confidence': 'LOW'}
    def refused(reason):
        return dict(base, reason_code=reason)
    if not identity or identity.get('state') != G.ОДНА:
        return refused('GENOTYPE_IDENTITY_UNKNOWN_OR_MIXED')
    if not assignment:
        return refused('MATURITY_GROUP_NOT_QUALIFIED')
    a = assignment
    if (a.get('assignment_status') != 'OWNER_APPROVED_LOW_ASSIGNMENT'
            or a.get('genotype_id') != base['genotype_id'] or not base['genotype_id']):
        return refused('SPECIFIC_GENOTYPE_ASSIGNMENT_NOT_APPROVED')
    evidence = a.get('assignment_evidence') or {}
    if (evidence.get('path') not in p['assignment']['qualified_paths']
            or not all(evidence.get(k) for k in ('source', 'non_fao_basis', 'region', 'transfer_assumption'))):
        return refused('NON_FAO_ASSIGNMENT_EVIDENCE_INCOMPLETE')
    assigned, cut = as_date(a.get('assignment_as_of')), as_date(cutoff)
    source_date = as_date(evidence.get('source_as_of'))
    if not assigned or not source_date or not cut or assigned > cut or source_date > assigned:
        return refused('ASSIGNMENT_NOT_AVAILABLE_AT_ASSESSMENT_DATE')
    groups = {g['id']: g['requirement']['value'] for g in p['groups']}
    group = a.get('maturity_group_id')
    if group not in groups:
        return refused('OUTSIDE_GROUP_LIBRARY')
    if evidence['path'] == p['assignment']['qualified_paths'][0]:
        if (evidence.get('clock_id') != p['thermal_clock']['id']
                or evidence.get('start_event') != 'SOWING_DAY_INCLUDED'
                or evidence.get('target') != p['thermal_clock']['target']):
            return refused('PASSPORT_CLOCK_OR_STAGE_INCOMPATIBLE')
        interval = evidence.get('thermal_requirement_C_day')
        if (not isinstance(interval, list) or len(interval) != 2
                or not all(number(x) for x in interval) or interval[0] > interval[1]):
            return refused('PASSPORT_THERMAL_INTERVAL_UNKNOWN')
        fits = [k for k, (lo, hi) in groups.items() if lo <= interval[0] <= interval[1] <= hi]
        if group not in fits:
            return refused('OUTSIDE_GROUP_LIBRARY')
        if len(fits) > 1 and not evidence.get('selection_rationale'):
            return refused('GROUP_ASSIGNMENT_AMBIGUOUS')
    elif not all(evidence.get(k) for k in ('normal_r6_anchor', 'phenological_rationale', 'selection_rationale')):
        return refused('PHENOLOGY_OR_EXPERT_RATIONALE_INCOMPLETE')
    return dict(base, state='QUALIFIED_LOW', group_id=group, requirement_C_day=groups[group], reason_code=None)


def decide(climate_result, group_id):
    p = parameters()
    group = next((g for g in p['groups'] if g['id'] == group_id), None)
    base = {'state': 'INSUFFICIENT', 'group_id': group_id, 'scenarios': [],
            'reason_code': 'MATURITY_GROUP_NOT_QUALIFIED', 'loss_percent': None}
    if group is None:
        return base
    lo, hi = group['requirement']['value']
    base['requirement_C_day'] = [lo, hi]
    if climate_result.get('state') != 'CLIMATE_READY':
        return dict(base, reason_code=climate_result.get('reason_code'))
    for s in climate_result['scenarios']:
        values = [a['resource_C_day'] for a in s['annual']]
        base['scenarios'].append(dict(s, count_L=sum(x >= lo for x in values),
                                       count_U=sum(x >= hi for x in values),
                                       f_L=sum(x >= lo for x in values)/len(values),
                                       f_U=sum(x >= hi for x in values)/len(values)))
    f_u = min(s['f_U'] for s in base['scenarios'])
    f_l = max(s['f_L'] for s in base['scenarios'])
    if f_u >= p['decision']['fit_fraction']['value']:
        state = 'FIT'
    elif f_l <= p['decision']['mismatch_fraction']['value'] and all(s['median'] < lo for s in base['scenarios']):
        state = 'MISMATCH_LOW'
    else:
        state = 'BORDERLINE'
    return dict(base, state=state, reason_code=None, min_f_U=f_u, max_f_L=f_l)


def assessment(row, identity, passport, weather_cutoff, assessment_date,
               internal_eligible=False, local_window=None):
    p = parameters()
    c = climate(row, weather_cutoff, local_window)
    q = qualify(identity, passport, assessment_date)
    d = decide(c, q.get('group_id'))
    if q['state'] != 'QUALIFIED_LOW':
        d['reason_code'] = q['reason_code']
    percent = None
    if d['state'] == 'MISMATCH_LOW' and not internal_eligible:
        percent = {k: p['approved_effect'][k] for k in ('min', 'max', 'central')}
    return dict(d, loss_percent=percent, climate=c, qualification=q,
                confidence='LOW', internal_comparison_eligible=bool(internal_eligible),
                percent_withheld_reason=('ELIGIBLE_INTERNAL_COMPARISON_EXISTS' if internal_eligible else d['reason_code']),
                assessment_as_of=assessment_date, weather_knowledge_cutoff=weather_cutoff,
                method_knowledge_date=p['owner_method_approval']['approved_date'],
                historical_interpretation='CURRENT_METHOD_RETROSPECTIVE_WITH_PRESEASON_WEATHER',
                source_ids=p['thermal_clock']['source_ids'],
                signed_t_ha=None, signed_uah_per_ha=None,
                money_withheld_because='Цей метод визначає лише умовний відсотковий діапазон; бази для тонн і гривень він не створює.',
                never_added_to_rate_or_y4_or_p2=True)


def for_field(target, data, context, internal_past_eligible=False, as_of=None,
              internal_future_eligible=False):
    if context.get('crop_group') != 'maize':
        return None
    now = as_date(as_of) if as_of else date.today()
    point = context.get('weather_point_id')
    rows = getattr(data.контекст, 'добовий', {}) or {}
    row = rows.get(point) if point else None
    sowing = as_date(context.get('recorded_sowing_date'))
    past_cutoff = str(sowing) if sowing and sowing.year == target['season'] else f"{target['season']}-01-01"
    # No independent documented optimum exists in today's catalogue. The
    # optional field-scoped record is never inferred from actual sowing.
    local_window = (data.реєстр.get(target['field']) or {}).get('maize_optimal_sowing_window')
    common = (row, context.get('genotype_identity'), context.get('genotype_characteristics'))
    past = assessment(*common, past_cutoff, now.isoformat(), internal_past_eligible, local_window)
    future = assessment(*common, now.isoformat(), now.isoformat(), internal_future_eligible, local_window)
    future['historical_interpretation'] = 'CURRENT_CLIMATE_CONDITIONAL_FUTURE_NOT_FORECAST'
    for item in (past, future):
        item['weather_point_id'] = point
        item['weather_provenance'] = getattr(data.контекст, 'добовий_провенанс', {})
        if not point:
            item.update(state='INSUFFICIENT', reason_code='FIELD_WEATHER_POINT_UNMAPPED', loss_percent=None)
    return {'method_status': 'OWNER_APPROVED_LOW_METHOD', 'runtime_implemented': True,
            'method_id': 'FIELDFACTOR_D1_MAIZE_MATURITY_LOW_V1_0',
            'clock_id': parameters()['thermal_clock']['id'], 'past': past, 'future': future,
            'groups_assigned_automatically': False, 'normal_r6_not_harvest_or_drydown': True}
