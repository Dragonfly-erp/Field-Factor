"""DEC-043: a declared A -> B comparison using the unchanged LOW v2 profiles.

The caller supplies a comparator and its rationale before evaluation. No search,
optimisation, replacement of absent penalties by zero, or field-data mutation.
"""
from copy import deepcopy
import hashlib
import json
from statistics import median

from . import норма_відгук as R, норма_контекст as C, контрасти as K

METHOD = 'D1_EXPLICIT_RATE_PAIR_V1'
PROFILES = ('min', 'central', 'max')
WORDS = {
    'NO_MISMATCH_DETECTED': 'Норма всередині погодженої смуги; числового p немає',
    'NEAR_BOUNDARY_NO_NUMERIC': 'Норма у 2% допуску; числового p немає',
    'OUTSIDE_APPROVED_RESPONSE_DOMAIN': 'Норма поза погодженою числовою опорою',
    'NO_RESPONSE_PROFILE': 'Для цієї сторони немає погодженого відгуку',
    'NO_MATRIX': 'Для цих умов немає погодженої клітинки',
    'INVALID_RECORDED_RATE': 'Норма має бути додатним скінченним числом',
    'NO_RECORDED_RATE': 'Норму не задано',
}


def contrast(rule_id, a, b, baseline):
    """One context, one yield scale, three whole paired parameter scenarios."""
    # DEC-050 approves single-rate penalties, not comparative tail response.
    pa = R.профіль_v2(rule_id, a, allow_penalty_extension=False)
    pb = R.профіль_v2(rule_id, b, allow_penalty_extension=False)
    result = {'rule_id': rule_id, 'A': pa, 'B': pb, 'profiles': [],
              'delta_y_t_ha': None, 'range_t_ha': None,
              'formula': 'Y_A * ((1-p(B)/100)/(1-p(A)/100)-1)',
              'profile_bounds_are_not_probabilities': True}
    missing = []
    for name, p in (('A', pa), ('B', pb)):
        values = p.get('loss_percent')
        if (p.get('state') != 'OWNER_LOW_RESPONSE_ESTIMATED' or
                not isinstance(values, dict) or
                not all(C.number(values.get(k)) and 0 <= values[k] < 100 for k in PROFILES)):
            missing.append({'endpoint': name, 'state': p['state'],
                            'why': WORDS.get(p['state'], 'Немає придатного числового p')})
    if missing:
        return dict(result, state='NO_NUMERIC_PAIR', missing=missing,
                    why='; '.join(p['endpoint']+': '+p['why'] for p in missing))
    if not C.number(baseline) or baseline < 0:
        return dict(result, state='NO_VALID_YIELD_SCALE',
                    why='Немає придатної окремої бази врожаю для цього горизонту')
    for name in PROFILES:
        p_a, p_b = pa['loss_percent'][name], pb['loss_percent'][name]
        scaled = K.масштабувати_відносне(1-p_a/100, 1-p_b/100, baseline)
        # The shared layer returns actual-minus-reference. Here the named
        # direction is explicitly B-minus-A (transition), hence the reversal.
        delta = -scaled['delta_y_t_ha']
        if delta == 0:
            delta = 0.0
        result['profiles'].append({'profile': name, 'p_A': p_a, 'p_B': p_b,
                                  'delta_y_t_ha': delta,
                                  'zero_is_a_model_scenario_not_proven_field_equivalence': delta == 0})
    values = [p['delta_y_t_ha'] for p in result['profiles']]
    signs = {1 if v > 0 else -1 if v < 0 else 0 for v in values}
    return dict(result, state='CONDITIONAL_LOW_PAIR_EVALUATED',
                delta_y_t_ha=result['profiles'][1]['delta_y_t_ha'],
                range_t_ha={'min': min(values), 'max': max(values)},
                signs_disagree=(-1 in signs and 1 in signs),
                has_zero_scenario=0 in signs,
                why='Умовний LOW-відгук переходу A → B; не доведена польова прибавка')


def compare_contexts(first, second, mechanism):
    """§10, fixed A/B and scale: E' minus E, keeping profile identity."""
    rows = []
    for name in PROFILES:
        a = next((p for p in first.get('profiles', []) if p['profile'] == name), {})
        b = next((p for p in second.get('profiles', []) if p['profile'] == name), {})
        x, y = a.get('delta_y_t_ha'), b.get('delta_y_t_ha')
        d = y-x if x is not None and y is not None else None
        rows.append({'profile': name, 'contrast_at_E': x, 'contrast_at_E_prime': y,
                     'D_k': d, 'state': 'EVALUATED' if d is not None else 'NOT_EVALUATED'})
    values = [abs(r['D_k']) for r in rows if r['D_k'] is not None]
    return {'mechanism': mechanism, 'rows': rows,
            'state': 'EVALUATED' if len(values) == len(PROFILES) else 'NOT_EVALUATED',
            'median_abs_D_k': median(values) if len(values) == len(PROFILES) else None,
            'min_abs_D_k': min(values) if len(values) == len(PROFILES) else None,
            'max_abs_D_k': max(values) if len(values) == len(PROFILES) else None,
            'same_pair_same_scale': True, 'is_a_share_of_yield_gap': False,
            'rank': None, 'why_no_rank': 'Немає спільної опори для ранжування всіх механізмів'}


def _weather_variants(crop, axes):
    """Only declared matrix categories; no fabricated daily weather or water balance.

Soy/pea dry-start categories contain dependent flags. They are deliberately not
changed by this categorical probe; their real weather is still evaluated by the
existing daily emergence producer.
"""
    if crop not in ('Кукурудза', 'Соняшник', 'Гречка'):
        return []
    values = sorted({r['weather_or_emergence_context'] for r in R.пакет_v2()[0]['matrix_cells']
                     if r['crop'] == crop and r.get('weather_or_emergence_context')})
    return [dict(axes, weather_or_emergence_context=v) for v in values]


def build(expert, actual_yield, request=None):
    """Shared producer/API entry. Trusted contexts come from the field producer."""
    matrix = expert.get('matrix_context') or {}
    crop = matrix.get('matrix_crop')
    count = expert.get('count_input') or {}
    counts = count.get('values') or []
    recorded = counts[0] if counts and len(set(counts)) == 1 and C.number(counts[0]) else None
    future_base = deepcopy(matrix.get('future_yield_baseline') or {})
    result = {'method_id': METHOD, 'approval': 'DEC-043', 'evidence_strength': 'LOW',
              'state': 'COMPARATOR_REQUIRED', 'recorded_rate_a': recorded,
              'rate_a_is_modelled_count': bool(count.get('modelled')),
              'recorded_count_provenance': deepcopy(count),
              'actual_yield_t_ha': actual_yield, 'future_yield_baseline': future_base,
              'rate_unit': 'фізичних насінин/га', 'crop': crop,
              'is_proven_historical_loss': False, 'is_p2_attribution': False,
              'is_optimum_prescription': False, 'summable_with_any_other_stream': False,
              'joint_genotype_density_model_available': False,
              'money_state': 'NOT_VALUED_IN_THIS_COMPARISON',
              'why': 'Задайте компаратор B і підставу його вибору до розрахунку',
              'past': None, 'future': None}
    if request is None:
        return result
    if not isinstance(request, dict):
        return dict(result, state='INVALID_COMPARISON_REQUEST', why='Некоректний запит порівняння')
    mode = request.get('baseline_kind', 'RECORDED')
    a = recorded if mode == 'RECORDED' else request.get('rate_a')
    b, rationale = request.get('rate_b'), request.get('comparator_rationale')
    if (mode not in ('RECORDED', 'EXPLICIT_SCENARIO') or
            not C.number(a) or a <= 0 or not C.number(b) or b <= 0 or
            not isinstance(rationale, str) or not rationale.strip() or len(rationale) > 2000):
        return dict(result, state='INVALID_COMPARISON_REQUEST',
                    why='Потрібні додатні A та B і підстава B. Якщо записана кількість неоднозначна, явно задайте сценарну A')
    declared = {'baseline_kind': mode, 'rate_a': a, 'rate_b': b,
                'comparator_rationale': rationale.strip()}
    # Before calling any model. A content identity lets a reader check that
    # every context used the same declared pair, without claiming to know a
    # person's earlier choices or persist a field-data clarification.
    result.update(comparison=declared, comparison_id=hashlib.sha256(
        json.dumps(declared, ensure_ascii=False, sort_keys=True).encode('utf8')).hexdigest(),
        comparator_selected_by_system=False, state='PAIR_EVALUATED',
        why='Обидва горизонти розраховані окремо; умовні контексти не змінюють факти поля')
    for horizon in ('past', 'future'):
        axes = deepcopy(matrix.get(horizon+'_axes') or {})
        rule_id, reason = C.select_cell(crop, axes)
        scale = actual_yield if horizon == 'past' else future_base.get('yield_t_ha')
        if horizon == 'future' and future_base.get('state') != 'OWNER_APPROVED_CONDITIONAL_MEDIAN':
            scale = None
        current = contrast(rule_id, a, b, scale)
        current.update(axes=axes, context_missing_reason=reason,
                       rule_selection_source='OWNER_APPROVED_V2_MATRIX',
                       yield_scale_t_ha=scale,
                       yield_basis=('ACTUAL_YIELD_CONDITIONAL_COUNTERFACTUAL' if horizon == 'past'
                                    else 'OWNER_APPROVED_CONDITIONAL_MEDIAN_NOT_MEASURED_AT_A'),
                       is_a_forecast=False)
        if reason:
            current['why'] = reason+'; '+current['why']
        probes = []
        for alternate in _weather_variants(crop, axes):
            if alternate == axes:
                continue
            rid, why = C.select_cell(crop, alternate)
            other = contrast(rid, a, b, scale)
            other.update(axes=alternate, context_missing_reason=why,
                         context_kind='EXPLICIT_WEATHER_CLASS_SCENARIO_NOT_OBSERVED_WEATHER',
                         sensitivity=compare_contexts(current, other, 'PHASE_WEATHER_CLASS'))
            probes.append(other)
        current['weather_scenarios'] = probes
        current['weather_role'] = ('SELECTS_RATE_PROFILE' if _weather_variants(crop, axes)
                                   else 'NO_SEPARATE_WEATHER_PROBE_IN_THIS_ROUTE')
        crop_rows = [r for r in R.пакет_v2()[0]['matrix_cells'] if r['crop'] == crop]
        uses_group = any(r.get('field_group') is not None for r in crop_rows)
        current['soil_role'] = ('FIELD_GROUP_SELECTS_PROFILE_VIA_APPROVED_CEC_HISTORY_CHEMISTRY'
                                if uses_group and axes.get('field_group') is not None else
                                'REQUIRED_FIELD_GROUP_UNRESOLVED' if uses_group else
                                'FIELD_GROUP_NOT_USED_BY_THIS_RATE_MATRIX')
        current['factor_roles'] = {
            key: ('SELECTS_PROFILE' if axes.get(key) is not None else 'REQUIRED_INPUT_UNRESOLVED')
            if any(r.get(key) is not None for r in crop_rows) else 'NOT_A_SELECTION_AXIS'
            for key in ('field_group', 'sowing_stage', 'weather_or_emergence_context')}
        types = {r.get('genotype_subtype') for r in crop_rows if r.get('genotype_subtype')}
        current['factor_roles']['genotype_subtype'] = (
            'SELECTS_PROFILE' if axes.get('genotype_subtype') is not None else 'REQUIRED_INPUT_UNRESOLVED'
        ) if len(types) > 1 else 'DESCRIPTIVE_CROP_TYPE_NOT_GENOTYPE_RESPONSE'
        current['unmodelled_roles'] = ['генотипний урожайний ефект', 'водний баланс',
                                      'взаємодія генотипу й густоти']
        result[horizon] = current
    return result
