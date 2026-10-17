"""R2 conditional local design, distinct from the descriptive candidate pool.

Selection functions receive only dates and controls. Yield is joined by event
identity after the two groups have been fixed. Nothing here upgrades raw
associations to identified causal effects or substitutes for the external path.
"""
from datetime import date, timedelta
import math
import statistics
from . import подія_сівби as events
from . import генотип


def number(value):
    if isinstance(value, bool):
        return None
    try:
        n = float(value)
        return n if math.isfinite(n) else None
    except (TypeError, ValueError):
        return None


def controls(data, field, crop, season, context):
    op = data.операція(field, season) if hasattr(data, 'операція') else {}
    feat = data.ознаки(field) if hasattr(data, 'ознаки') else {}
    actual = context.get('target_event') or {}
    predecessor = actual.get('predecessor') or {}
    compatible_soil = isinstance(feat.get('state_as_of_year'), int) and feat['state_as_of_year'] <= season
    soil = {k: feat.get(k) for k in ('USDA_texture', 'пісок', 'глина', 'pH_KCl',
        'орг_речовина', 'ЄКО', 'схил_град', 'ph_method', 'ph_depth')} if compatible_soil else {}
    return {'field_id': field, 'crop': crop, 'season': season,
        'event_id': (context.get('address') or {}).get('sowing_event_id'),
        'date': context.get('factual_single_day'),
        'weather_point': ((getattr(data, 'реєстр', {}) or {}).get(field) or {}).get('метеоточка_id'),
        'predecessor': predecessor.get('crop') if predecessor.get('state') == 'ESTABLISHED_FROM_ADJACENT_SEASON_ROW' else None,
        'genotype': генотип.comparison_identity(op.get('гібрид')).get('comparison_key'),
        'genotype_class': op.get('genotype_class'),
        'rate': number(op.get('норма_висіву')), 'unit': op.get('одиниця'),
        'N': number(op.get('N_кг_га')), 'S': number(op.get('S_кг_га')),
        'P': number(op.get('P2O5_кг_га')), 'K': number(op.get('K2O_кг_га')),
        'tillage': tuple(op.get(k) for k in ('обробіток_1', 'обробіток_2', 'обробіток_3')),
        'irrigation': op.get('зрошення'), 'severe_damage': op.get('severe_damage'),
        'soil': soil, 'source_conflict': bool(op.get('source_conflict'))}


def compatible(target, peer, settings, same_season=True):
    """Return unknown families explicitly; unknown never means matched."""
    if target.get('source_conflict') or peer.get('source_conflict'):
        raise ValueError('LOCAL_CONTEXT_MISMATCH')
    for key in ('crop', 'weather_point', 'predecessor', 'unit'):
        if target.get(key) in (None, '') or peer.get(key) in (None, ''):
            raise ValueError('LOCAL_REQUIRED_CONTEXT_UNKNOWN')
        if target[key] != peer[key]:
            raise ValueError('LOCAL_CONTEXT_MISMATCH')
    if same_season and target['season'] != peer['season']:
        raise ValueError('LOCAL_CONTEXT_MISMATCH')
    if not target.get('rate') or not peer.get('rate') or target['rate'] <= 0 or peer['rate'] <= 0:
        raise ValueError('LOCAL_REQUIRED_CONTEXT_UNKNOWN')
    if abs(peer['rate'] - target['rate']) / target['rate'] > settings['local_rate_relative_tolerance']:
        raise ValueError('LOCAL_CONTEXT_MISMATCH')
    unknown = set()
    if target.get('genotype') and peer.get('genotype') and target['genotype'] == peer['genotype']:
        pass
    elif target.get('genotype_class') and peer.get('genotype_class'):
        if target['genotype_class'] != peer['genotype_class']:
            raise ValueError('LOCAL_CONTEXT_MISMATCH')
    elif target.get('genotype') and peer.get('genotype'):
        raise ValueError('LOCAL_CONTEXT_MISMATCH')
    else:
        unknown.add('GENOTYPE')
    if target.get('N') is None or peer.get('N') is None:
        unknown.add('N')
    elif abs(target['N'] - peer['N']) > max(settings['local_N_absolute_tolerance'],
                                          settings['local_N_relative_tolerance'] * max(target['N'], peer['N'])):
        raise ValueError('LOCAL_CONTEXT_MISMATCH')
    for key, limit in (('S', 'local_S_absolute_tolerance'), ('P', 'local_PK_absolute_tolerance'), ('K', 'local_PK_absolute_tolerance')):
        if target.get(key) is not None and peer.get(key) is not None and abs(target[key] - peer[key]) > settings[limit]:
            raise ValueError('LOCAL_CONTEXT_MISMATCH')
    for key in ('tillage', 'irrigation'):
        a, b = target.get(key), peer.get(key)
        if key == 'tillage':
            a, b = (a if a and any(a) else None), (b if b and any(b) else None)
        if a is not None and b is not None and a != b:
            raise ValueError('LOCAL_CONTEXT_MISMATCH')
    if target.get('severe_damage') or peer.get('severe_damage'):
        raise ValueError('LOCAL_CONTEXT_MISMATCH')
    a, b = target.get('soil') or {}, peer.get('soil') or {}
    if not a.get('USDA_texture') or not b.get('USDA_texture'):
        unknown.add('SOIL')
    elif a['USDA_texture'] != b['USDA_texture']:
        raise ValueError('LOCAL_CONTEXT_MISMATCH')
    else:
        for key, limit in (('пісок', 'local_sand_tolerance_pp'), ('глина', 'local_clay_tolerance_pp'),
            ('орг_речовина', 'local_OM_tolerance_pp'), ('схил_град', 'local_slope_tolerance_degrees')):
            av, bv = number(a.get(key)), number(b.get(key))
            if av is not None and bv is not None and abs(av-bv) > settings[limit]:
                raise ValueError('LOCAL_CONTEXT_MISMATCH')
        if a.get('ph_method') and a.get('ph_method') == b.get('ph_method') and a.get('ph_depth') == b.get('ph_depth'):
            av, bv = number(a.get('pH_KCl')), number(b.get('pH_KCl'))
            if av is not None and bv is not None and abs(av-bv) > settings['local_pH_tolerance']:
                raise ValueError('LOCAL_CONTEXT_MISMATCH')
        av, bv = number(a.get('ЄКО')), number(b.get('ЄКО'))
        if av is not None and bv is not None and abs(av-bv) > settings['local_CEC_relative_tolerance'] * max(av, bv):
            raise ValueError('LOCAL_CONTEXT_MISMATCH')
    if len(unknown) > settings['local_missing_critical_max']:
        raise ValueError('LOCAL_CRITICAL_UNKNOWNS')
    return unknown


def candidates(data, target, target_context, engine, same_season=True, cutoff=None):
    cache = getattr(data, 'd2_cache', {})
    key = ('local_controls', getattr(data, 'знімок', None), target['crop'])
    if key not in cache:
        refs = []
        for field in data.поля():
            for raw in events.події_поля(field, data):
                if raw.get('crop') != target['crop'] or raw.get('d2_event_role') not in events.ТЕРМІНАЛЬНІ:
                    continue
                context = events.для_цілі(field, raw['crop'], raw['harvest_season'], data)
                if context.get('target_event'):
                    refs.append(controls(data, field, raw['crop'], raw['harvest_season'], context))
        cache[key] = refs
    target_controls = controls(data, target['field'], target['crop'], target['season'], target_context)
    refs, excluded = [], []
    for peer in cache[key]:
        if peer['field_id'] == target['field'] or not peer['event_id'] or not peer['date']:
            continue
        if same_season and peer['season'] != target['season']:
            continue
        if cutoff and str(peer['season'] + 1) + '-01-01' >= cutoff:
            continue
        try:
            unknown = compatible(target_controls, peer, engine.K, same_season)
            refs.append(dict(peer, critical_unknowns=unknown))
        except ValueError as e:
            excluded.append(str(e))
    if not refs:
        raise ValueError(excluded[0] if excluded else 'INSUFFICIENT_INDEPENDENT_PEERS')
    return refs


def scale_context_matches(data, target_field, peer_field, peer_year, cutoff):
    """Weather/soil match for BF2 and calendar peers, never inferred from yield.

    This is not the stricter local contrast design. Unknown or later soil
    observations do not establish a match; the declared BF3 fallback remains.
    """
    registry = getattr(data, 'реєстр', {}) or {}
    a = (registry.get(target_field) or {}).get('метеоточка_id')
    b = (registry.get(peer_field) or {}).get('метеоточка_id')
    if not a or a != b or not hasattr(data, 'ознаки'):
        return False
    target, peer = data.ознаки(target_field), data.ознаки(peer_field)
    for feature, year in ((target, date.fromisoformat(cutoff).year), (peer, peer_year)):
        observed = feature.get('state_as_of_year')
        if isinstance(observed, bool) or not isinstance(observed, int) or observed > year:
            return False
    texture = target.get('USDA_texture')
    return bool(texture and texture == peer.get('USDA_texture'))


def select_groups(engine, crop, actual_day, bounds, peers):
    """Choose B without outcomes. Every field has exactly one vote."""
    a = date.fromisoformat(actual_day)
    cls = engine.classify(crop, actual_day, bounds)
    if cls['state'] not in ('EARLY', 'LATE', 'CORE', 'ACCEPTABLE'):
        raise ValueError(cls['state'])
    width = engine.K['local_date_band_halfwidth_days']
    min_n = engine.K['local_min_fields_per_arm']
    arm_a = [p for p in peers if abs((date.fromisoformat(p['date'])-a).days) <= width]
    if len({p['field_id'] for p in arm_a}) < min_n:
        raise ValueError('INSUFFICIENT_INDEPENDENT_PEERS')
    earliest, latest = [engine.actual_day(bounds[i], a.year) for i in (0, 3)]
    choices = []
    for offset in range(-engine.K['local_max_date_separation_days'], engine.K['local_max_date_separation_days']+1):
        if abs(offset) < engine.K['local_min_date_separation_days']:
            continue
        b = a + timedelta(days=offset)
        if cls['penalty'] and not earliest <= b <= latest:
            continue
        if not cls['penalty'] and earliest <= b <= latest:
            continue
        arm_b = [p for p in peers if abs((date.fromisoformat(p['date'])-b).days) <= width]
        ids = [p['field_id'] for p in arm_a + arm_b]
        if len(arm_b) < min_n or len(ids) != len(set(ids)):
            continue
        unknown = set().union(*(p['critical_unknowns'] for p in arm_a + arm_b))
        if len(unknown) > engine.K['local_missing_critical_max']:
            continue
        reference = earliest if cls.get('side') == 'early' else latest
        distance = abs((b-reference).days) if cls['penalty'] else abs(offset)
        choices.append((distance, -len(arm_b), b, arm_b, unknown))
    if not choices:
        raise ValueError('LOCAL_NO_REFERENCE_CLUSTER')
    _, _, b, arm_b, unknown = min(choices, key=lambda v: v[:3])
    return {'A': arm_a, 'B': arm_b, 'unknown': unknown, 'b': b,
            'selected_without_outcomes': True}


def join_yields(data, peers):
    out = []
    for p in peers:
        context = events.для_цілі(p['field_id'], p['crop'], p['season'], data)
        if (context.get('address') or {}).get('sowing_event_id') != p['event_id']:
            raise ValueError('NO_CONFIRMED_EVENT_ID')
        value = number((context.get('target_event') or {}).get('recorded_yield_c_ha'))
        if value is None or value < 0:
            raise ValueError('INVALID_ARM_YIELD')
        out.append({'field_id': p['field_id'], 'yield_t_ha': value / 10})
    return out


def date_class(engine, crop, day, bounds):
    cls = engine.classify(crop, day, bounds)
    if cls['state'] in ('CORE', 'ACCEPTABLE'):
        return cls['state']
    distance = cls.get('distance_days')
    if distance is None or not 0 < distance <= engine.K['response_max_days']:
        raise ValueError('LOCAL_DATE_CLASS_UNSUPPORTED')
    return cls['state'] + '_' + str(math.ceil(distance / engine.K['knot_step_days']))


def local_curve(engine, crop, weather, soil, peers, data, temp_shift=0, gdd_shift=0):
    grouped = {}
    for p in peers:
        try:
            h = engine.horizon(crop, weather, p['date'], soil, temp_shift, gdd_shift)
            label = date_class(engine, crop, p['date'], h['bounds'])
        except ValueError:
            continue
        grouped.setdefault(p['season'], {}).setdefault(label, []).append(p)
    seasonal, unsupported = {}, set()
    for year, bins in grouped.items():
        controls_ = bins.get('ACCEPTABLE', [])
        if len({p['field_id'] for p in controls_}) < engine.K['local_min_fields_per_arm']:
            continue
        reference = statistics.median(r['yield_t_ha'] for r in join_yields(data, controls_))
        if reference <= 0:
            continue
        for label, records in bins.items():
            if len({p['field_id'] for p in records}) < engine.K['local_min_fields_per_arm']:
                continue
            unknown = set().union(*(p['critical_unknowns'] for p in records + controls_))
            if len(unknown) > engine.K['local_missing_critical_max']:
                continue
            q = statistics.median(r['yield_t_ha'] for r in join_yields(data, records)) / reference
            if not .5 <= q <= 1.5:
                unsupported.add(label)
                continue
            seasonal.setdefault(label, []).append((year, q, bool(unknown)))
    curve = {}
    for label, values in seasonal.items():
        if len(values) < 2 or label in unsupported:
            continue
        q = statistics.median(v[1] for v in values)
        loo = [statistics.median(v[1] for v in values if v[0] != year) for year, *_ in values]
        margin = engine.K['local_one_missing_margin'] if any(v[2] for v in values) else engine.K['local_ratio_residual_margin']
        curve[label] = {'central': q, 'min': min(loo + [q]) * (1-margin),
                        'max': max(loo + [q]) * (1+margin), 'seasons': len(values)}
        if label == 'ACCEPTABLE':
            curve[label].update(central=1., min=1., max=1.)
    if not curve:
        raise ValueError('LOCAL_DATE_CLASS_UNSUPPORTED')
    return curve


def future(engine, crop, weather, horizon, history, bf, curve, cutoff, soil, temp_shift=0, gdd_shift=0):
    bd, origin = engine.baseline_date(crop, date.fromisoformat(cutoff).year+1,
                                       history, horizon['bounds'], cutoff)
    differences = []
    for year in horizon['years']:
        po = engine.policies(crop, weather[year], horizon['bounds'], history, soil,
                             baseline_override=(bd.strftime('%m-%d'), origin), temp_shift=temp_shift)
        outcome = engine.year_window(crop, weather[year], soil, temp_shift, gdd_shift)
        labels = [date_class(engine, crop, po[k], outcome['bounds']) for k in ('pi0_date', 'pi1_date')]
        if any(label not in curve for label in labels):
            raise ValueError('LOCAL_DATE_CLASS_UNSUPPORTED')
        a, b = [curve[label] for label in labels]
        differences.append((b['central']-a['central'], b['min']-a['max'], b['max']-a['min'])
                           if labels[0] != labels[1] else (0., 0., 0.))
    central = bf['central'] * statistics.mean(v[0] for v in differences)
    limits = [bf[base] * statistics.mean(v[i] for v in differences)
              for base in ('min', 'central', 'max') for i in range(3)]
    return central, min(limits), max(limits)
