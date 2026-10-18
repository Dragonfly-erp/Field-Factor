"""DEC-041: exhaustive categorical scenarios within the approved D1 matrix.

Known inputs are immutable. An unsupported branch is retained, never silently
removed. Continuous unknowns without an approved finite domain stay unresolved.
"""
from copy import deepcopy
from itertools import product
from math import prod
from .генотип_майбутнє import number
from .гроші import умовна_вартість

METHOD = 'D1_ADMISSIBLE_CONTEXT_SET_V1'
MAX_VARIANTS = 256  # execution budget, not an agronomic parameter
LABELS = {'field_group':'група поля (історія та сумісні аналізи)',
          'sowing_stage':'строк сівби', 'genotype_subtype':'тип насіння',
          'weather_or_emergence_context':'погодні та стартові умови',
          'row_spacing_cm':'міжряддя', 'rainfed':'водний режим'}


def _weather_options(crop, matrix, horizon, available):
    axes = matrix.get(horizon + '_axes') or {}
    weather = matrix.get('phase_weather') or {}
    if horizon == 'future':
        weather = weather.get('future') or {}
    labels = [p.get('class') for p in weather.get('candidate_periods', [])]
    if crop == 'Гречка':
        mapping = {'Сухий':'Обмежена волога', 'Типовий':'Типова', 'Вологий':'Сприятлива'}
        labels = [mapping.get(x) for x in labels]
    if crop in ('Соя', 'Горох'):
        start = (matrix.get('emergence_weather') or {}).get(horizon) or {}
        if isinstance(axes.get('dry_start'), bool):
            dry = [axes['dry_start']]
        elif isinstance(start.get('dry'), bool):
            dry = [start['dry']]
        else:
            dry = [p.get('dry') for p in start.get('candidate_periods', [])]
        if dry and all(isinstance(d, bool) for d in dry):
            labels = [('Сухий старт' if d else 'Типові умови') if crop == 'Соя'
                      else ('Сухувато' if d else 'Нормальна волога') for d in dry]
            if (crop == 'Соя' and False in dry and 'Добра стартова волога' in available
                    and axes.get('favourable_phase_rain') is not False
                    and axes.get('maturity_resource_sufficient') is not False):
                labels.append('Добра стартова волога')
        else:
            labels = []
    # A partly unknown candidate period must not disappear from the set.
    options = sorted(set(labels)) if labels and all(x in available for x in labels) else available
    if crop in ('Соя','Горох'):
        dry_label = 'Сухий старт' if crop == 'Соя' else 'Сухувато'
        if axes.get('dry_start') is True or axes.get('adequate_emergence_moisture') is False:
            options = [dry_label] if dry_label in options else []
        elif axes.get('dry_start') is False or axes.get('adequate_emergence_moisture') is True:
            options = [x for x in options if x != dry_label]
    return options


def variants(crop, matrix, horizon):
    from . import норма_контекст as C, норма_відгук as R
    axes = deepcopy(matrix.get(horizon + '_axes') or {})
    rows = [r for r in R.пакет_v2()[0]['matrix_cells'] if r['crop'] == crop]
    domains = {}
    for key in ('field_group', 'sowing_stage', 'genotype_subtype', 'weather_or_emergence_context'):
        available = sorted({r[key] for r in rows if r.get(key) is not None})
        if axes.get(key) is not None or not available:
            continue
        if key == 'genotype_subtype' and len(available) == 1:
            continue  # descriptive single subtype, same as the canonical selector
        options = available
        if key == 'field_group':
            options = (matrix.get('field_grouping') or {}).get('possible_groups') or list(C.GROUPS)
        elif key == 'weather_or_emergence_context':
            options = _weather_options(crop, matrix, horizon, available)
        elif key == 'genotype_subtype':
            constraint = matrix.get('genotype_type_constraint') or {}
            kind, ploidy = constraint.get('kind'), constraint.get('ploidy')
            if kind in ('F1', 'HYBRID'):
                options = [x for x in available if x.startswith('F1')]
            elif kind == 'OPEN_POLLINATED':
                options = ([x for x in available if not x.startswith('F1')]
                           if crop != 'Жито озиме' or ploidy in (None, 2) else ['НЕПІДТРИМАНИЙ_ТИП'])
            if not options:
                options = ['НЕПІДТРИМАНИЙ_ТИП']
        domains[key] = list(dict.fromkeys(options))
    count = prod(len(v) for v in domains.values())
    if count > MAX_VARIANTS:
        return [], domains, count, 'VARIANT_BUDGET_EXCEEDED'
    cases = []
    keys = list(domains)
    for values in product(*(domains[k] for k in keys)):
        assumptions = dict(zip(keys, values))
        scenario = dict(axes, **assumptions)
        weather = scenario.get('weather_or_emergence_context')
        if 'weather_or_emergence_context' in assumptions and crop in ('Соя', 'Горох'):
            dry = weather in ('Сухий старт', 'Сухувато')
            for key,value in (('dry_start',dry),('adequate_emergence_moisture',not dry)):
                if scenario.get(key) is None:
                    scenario[key] = value
        if (crop == 'Соя' and scenario.get('sowing_stage') == 'Пізній'
                and weather == 'Добра стартова волога'
                and not all(scenario.get(k) is True for k in ('adequate_emergence_moisture', 'favourable_phase_rain', 'maturity_resource_sufficient'))):
            rule, why = None, 'Не підтверджені всі умови верхньої пізньої норми сої; цей можливий варіант не вилучено.'
        else:
            rule, why = C.select_cell(crop, scenario)
        cases.append({'scenario_id':len(cases)+1, 'assumptions':assumptions,
                      'axes':scenario, 'rule_id':rule, 'why':why})
    return cases, domains, count, None



def _value_case(case, crop, matrix, horizon, actual_yield, price_gate):
    """Value each admitted branch separately; never average conflicting states."""
    from . import норма_контекст as C
    a = case['assessment']
    case['penalty_not_accrued'] = a.get('state') in (
        'NO_MISMATCH_DETECTED', 'NEAR_BOUNDARY_NO_NUMERIC')
    p = a.get('loss_percent')
    if not p:
        return
    baseline = matrix.get('future_yield_baseline') or {}
    base = actual_yield if horizon == 'past' else baseline.get('yield_t_ha')
    as_of = baseline.get('as_of_completed_season')
    valid = horizon == 'past' or (
        baseline.get('state') == 'OWNER_APPROVED_CONDITIONAL_MEDIAN'
        and baseline.get('is_y4_reference') is False
        and baseline.get('is_a_forecast') is False
        and isinstance(as_of, int) and not isinstance(as_of, bool)
        and baseline.get('source_seasons')
        and all(isinstance(y, int) and not isinstance(y, bool) and y <= as_of
                for y in baseline['source_seasons']))
    if not valid or not number(base) or base < 0:
        case['tonnes_missing_reason'] = 'Немає придатної основи врожайності для цього горизонту.'
        return
    lo, hi = p['min'], p['max']
    low, high = base * lo / (100 - lo), base * hi / (100 - hi)
    low, high = (-high, -low) if horizon == 'past' else (low, high)
    case['signed_t_ha_range'] = {'min':low, 'max':high}
    case['yield_basis'] = {'kind':'MEASURED_SELECTED_SEASON' if horizon == 'past'
                          else 'OWN_CROP_HISTORY_MEDIAN', 'yield_t_ha':base}
    gate = deepcopy(price_gate or {})
    if C.matrix_crop(gate.get('crop')) != crop:
        gate.update(eligible=False, state='Немає ціни саме цієї культури господарства')
    case['conditional_money_valuation'] = умовна_вартість(
        None, low, high, gate, stream='D1_CONTEXT_RANGE_CONDITIONAL_GROSS',
        modelled_input=True, allow_range_only=True)


def evaluate(crop, matrix, horizon, count_input, actual_yield, price_gate):
    from . import норма_відгук as R, норма_контекст as C
    cases, domains, total, error = variants(crop, matrix, horizon)
    out = {'method_id':METHOD, 'owner_approval':'DEC-041/2026-10-15', 'horizon':horizon,
           'state':'CONTEXT_SCENARIOS_INCOMPLETE', 'scope':'APPROVED_MATRIX_CATEGORICAL_DOMAIN',
           'is_conditional_scenario':True, 'modelled_input':True, 'evidence_strength':'LOW',
           'known_inputs_unchanged':True, 'scenario_domains':domains,
           'variant_count':total, 'evaluated_count':0, 'scenarios':cases,
           'all_admissible_variants_evaluated':False, 'all_variants_numerically_supported':False,
           'common_verdict':None, 'loss_percent_range':None, 'signed_t_ha_range':None,
           'central_estimate':None, 'scenario_probabilities_assigned':False,
           'scenarios_were_averaged':False, 'summable_with_any_other_stream':False,
           'clarifications':[LABELS.get(k,k) for k in domains], 'why':None}
    if error:
        return dict(out, state=error, why='Набір допустимих варіантів перевищив ліміт обчислення; оцінка незавершена, жоден варіант мовчки не відкинуто.')
    for case in cases:
        assessment = (R._інтервал_v2(case['rule_id'], count_input) if case['rule_id']
                      else {'state':'UNSUPPORTED_CONTEXT', 'loss_percent':None})
        case['assessment'] = assessment
        _value_case(case, crop, matrix, horizon, actual_yield, price_gate)
    out.update(evaluated_count=len(cases), all_admissible_variants_evaluated=len(cases)==total)
    assessments = [c['assessment'] for c in cases]
    supported_states = {'OWNER_LOW_RESPONSE_ESTIMATED', 'NO_MISMATCH_DETECTED', 'NEAR_BOUNDARY_NO_NUMERIC'}
    supported = bool(cases) and all(a['state'] in supported_states for a in assessments)
    out['penalty_not_accrued_in_all_variants'] = supported and all(c.get('penalty_not_accrued') for c in cases)
    sides = {a.get('side') for a in assessments}
    if not supported:
        out['why'] = 'Не всі допустимі варіанти мають підтриманий метод або вхід. Повний числовий діапазон не встановлено.'
        for case in cases:
            if case['rule_id'] is None:
                for key in ('row_spacing_cm', 'rainfed'):
                    if case['axes'].get(key) is None and LABELS[key] not in out['clarifications']:
                        out['clarifications'].append(LABELS[key])
        return out
    if len(sides) != 1 or None in sides:
        return dict(out, state='CONTEXT_SCENARIOS_DISAGREE',
                    why='Результат залежить від невідомих умов: нижче наведено кожен допустимий варіант, його норму та окрему оцінку. Єдину суму не обчислюємо.')
    side = next(iter(sides))
    out['common_verdict'] = {'HIGH':'Вище погодженої смуги', 'LOW':'Нижче погодженої смуги',
                             'INSIDE':'Всередині погодженої смуги'}.get(side)
    if not all(a.get('loss_percent') is not None for a in assessments):
        return dict(out, state='CONTEXT_COMMON_DIRECTION_ONLY',
                    why='Висновок збігається для всіх допустимих умов. Окремий числовий ефект установлено не для кожного варіанта; відсутність ефекту не перетворюється на нуль.')
    lo = min(a['loss_percent']['min'] for a in assessments)
    hi = max(a['loss_percent']['max'] for a in assessments)
    out.update(state='CONTEXT_COMMON_RANGE', all_variants_numerically_supported=True,
               loss_percent_range={'min':lo, 'max':hi},
               why='Висновок збігається для всіх допустимих умов; показано повний умовний діапазон без усереднення.')
    baseline = matrix.get('future_yield_baseline') or {}
    base = actual_yield if horizon == 'past' else baseline.get('yield_t_ha')
    as_of = baseline.get('as_of_completed_season')
    baseline_valid = (horizon == 'past' or (
        baseline.get('state') == 'OWNER_APPROVED_CONDITIONAL_MEDIAN'
        and baseline.get('is_y4_reference') is False and baseline.get('is_a_forecast') is False
        and isinstance(as_of, int) and not isinstance(as_of, bool)
        and baseline.get('source_seasons') and all(isinstance(y, int) and not isinstance(y, bool)
            and y <= as_of for y in baseline['source_seasons'])))
    if number(base) and base >= 0 and baseline_valid:
        low, high = base*lo/(100-lo), base*hi/(100-hi)
        low, high = (-high, -low) if horizon == 'past' else (low, high)
        out['signed_t_ha_range'] = {'min':low, 'max':high}
        out['yield_basis'] = {'kind':'MEASURED_SELECTED_SEASON' if horizon == 'past' else 'OWN_CROP_HISTORY_MEDIAN', 'yield_t_ha':base}
        gate = deepcopy(price_gate or {})
        if C.matrix_crop(gate.get('crop')) != crop:
            gate.update(eligible=False, state='Немає ціни саме цієї культури господарства')
        out['conditional_money_valuation'] = умовна_вартість(
            None, low, high, gate, stream='D1_CONTEXT_RANGE_CONDITIONAL_GROSS',
            modelled_input=True, allow_range_only=True)
    else:
        out['tonnes_missing_reason'] = 'Немає придатної основи врожайності для цього горизонту.'
    return out
