"""Context adapter for Owner v2; yield-response arithmetic stays in норма_відгук.

No private values or farm defaults are stored here. Unknown axes stay unknown.
Calendar anchors and field scoring are Owner decisions dated 2026-10-13.
"""
from bisect import bisect_right
from datetime import date
from functools import lru_cache
import math
import re
from statistics import mean

from app.core.еталон import тип_поля as ТП
from app.core.напрями import кількісно as КВ
from app.core.напрями import норма_відгук as НВ
from app.core.напрями import погода_фази as ПФ
from app.core.напрями import наука as Н
from app.core.напрями import генотип as ГТ

CEC_STARTS = (0, 1.25, 2.5, 3.75, 5, 6.25, 7.5, 8.75,
              10, 11.25, 12.5, 13.75, 15, 17.5, 20, 25)
GROUPS = ('Дуже слабкий', 'Слабкий', 'Середній', 'Добрий')
WINDOWS = {'Ріпак озимий': ((8, 15), (8, 25)),
           'Пшениця озима': ((9, 5), (9, 15)),
           'Жито озиме': ((9, 10), (9, 20)),
           'Горох': ((3, 25), (4, 5))}


def matrix_crop(name):
    # Canonical register spelling is an alias, not a ninth crop.
    return 'Кукурудза' if name == 'Кукурудза на зерно' else name


def number(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def field_group(cec, chemical_adjustment, history_code, crop):
    """Missing modifiers propagate through possible groups, never as measured 0."""
    if not number(cec) or cec < 0:
        # Причина названа тією ж простою мовою, що й сусідні осі
        # («група поля», «строк сівби»), а не приватним ключем
        # стовпця проби: у payload D1 ключі ґрунтових вимірів не
        # зʼявляються там, де ґрунтового джерела немає взагалі.
        return {'group': None,
                'why': 'Немає придатної ємності вбирання поля '
                       'або середнього господарства'}
    score = min(16, bisect_right(CEC_STARTS, cec))
    base = (score-1)//4
    history = {'СВ': 1, 'ВН': 0, 'НН': -1, 'СН': -1}.get(history_code)
    chem_used = crop not in ('Кукурудза', 'Соняшник')
    chemicals = ([0] if not chem_used else
                 chemical_adjustment if isinstance(chemical_adjustment, (tuple, list)) else
                 [chemical_adjustment] if chemical_adjustment is not None else range(-3, 1))
    histories = [history] if history is not None else (-1, 0, 1)
    possible = set()
    for ch in chemicals:
        for hi in histories:
            group = (min(16, max(1, score+ch+hi))-1)//4
            possible.add(min(3, base+1, max(0, base-1, group)))
    return {'group': GROUPS[next(iter(possible))] if len(possible) == 1 else None,
            'possible_groups': [GROUPS[g] for g in sorted(possible)],
            'cec_score': score, 'base_group': GROUPS[base],
            'history_code': history_code, 'history_adjustment': history,
            'chemical_adjustment': chemical_adjustment if chem_used else None,
            'chemistry_is_applicable_to_rate': chem_used,
            'why': None if len(possible) == 1 else
            'Невідомі поправки змінюють групу поля; одну колонку матриці вибрати неможливо'}


@lru_cache(maxsize=32)
def farm_chemical_mean(data, crop, element, extraction, unit):
    """One compatible observation per field; never average incompatible methods."""
    values = []
    for field in data.поля():
        f, c = data.ознаки(field), data.хімія_плюс(field)
        q = КВ.відгук_елемента(element, КВ.проба_поля(f, c), crop, None, КВ.методи_поля(f, c))
        compatibility = q.get('extraction_compatibility') or {}
        if (compatibility.get('method_compatible') and number(q.get('measured'))
                and q['measured'] >= 0 and q.get('measured_unit') == unit
                and compatibility.get('calibration_extraction') == extraction):
            values.append(q['measured'])
    return (mean(values) if values else None), len(values)


def sowing_stage(crop, sowing_date, window=None):
    try:
        d = date.fromisoformat(str(sowing_date)[:10])
    except ValueError:
        return None
    window = window or WINDOWS.get(crop)
    if not window:
        return None
    md = (d.month, d.day)
    if crop == 'Ріпак озимий' and md > (9, 5):
        return 'Дуже пізній'
    if md < tuple(window[0]):
        return 'Своєчасний' if crop == 'Горох' else 'Ранній'
    if md <= tuple(window[1]):
        return 'Своєчасний' if crop == 'Горох' else 'Оптимальний'
    return 'Пізніший' if crop == 'Ріпак озимий' else 'Пізній'


def select_cell(crop, axes):
    """Exact declared axes; no nearest-rate or largest-loss choice."""
    axes = dict(axes)
    if crop == 'Горох' and axes.get('dry_start') is True:
        axes['weather_or_emergence_context'] = 'Сухувато'
    if (crop == 'Соя' and axes.get('sowing_stage') == 'Пізній'
            and axes.get('weather_or_emergence_context') == 'Добра стартова волога'
            and not all(axes.get(k) is True for k in
                        ('adequate_emergence_moisture', 'favourable_phase_rain', 'maturity_resource_sufficient'))):
        if axes.get('adequate_emergence_moisture') is True:
            axes['weather_or_emergence_context'] = 'Типові умови'
        else:
            return None, 'Для верхньої пізньої норми сої не підтверджено три умови застосування'
    package, approval = НВ.пакет_v2()
    candidates = [r for r in package['matrix_cells'] if r['crop'] == crop]
    missing = set()
    selected = []
    for r in candidates:
        ok = True
        for key in ('field_group', 'sowing_stage', 'weather_or_emergence_context', 'genotype_subtype'):
            required = r.get(key)
            # A single crop subtype is descriptive (grain/winter), not a fabricated genotype.
            if key == 'genotype_subtype' and len({x[key] for x in candidates}) == 1:
                continue
            if required is not None and axes.get(key) != required:
                if axes.get(key) is None:
                    missing.add(key)
                ok = False
        if r.get('row_spacing_min_cm') is not None:
            spacing = axes.get('row_spacing_cm')
            lower, upper = r['row_spacing_min_cm'], r['row_spacing_max_cm']
            # Direct Owner amendment, 2026-10-13. Original workbook remains
            # unchanged; no percentage or rate adjustment is introduced.
            if crop == 'Горох' and lower == upper == 15:
                lower, upper = approval.get('pea_row_spacing_applicability_cm', [lower, upper])
            if not number(spacing):
                missing.add('row_spacing_cm')
                ok = False
            elif not lower <= spacing <= upper:
                ok = False
        if crop in ('Кукурудза', 'Соняшник') and axes.get('rainfed') is not True:
            missing.add('rainfed')
            ok = False
        if ok:
            selected.append(r)
    if len(selected) != 1:
        labels = {'field_group': 'група поля', 'sowing_stage': 'строк сівби',
                  'weather_or_emergence_context': 'погодні/стартові умови',
                  'genotype_subtype': 'гібридний чи сортовий тип насіння',
                  'row_spacing_cm': 'міжряддя', 'rainfed': 'богарний режим'}
        reason = ('Не встановлено: '+', '.join(labels[k] for k in sorted(missing))
                  if missing else 'Для поєднання записаних умов немає однієї клітинки матриці')
        return None, reason
    if selected[0]['physical_sown_seeds_min_ha'] is None:
        return None, 'У погодженій матриці для цього популяційного ріпаку діапазон не встановлено'
    return selected[0]['rule_id'], None


def phase_weather(ц, data, context):
    """Only existing phase placement; class must survive all candidate periods.

    We do not choose a new climate period. If candidate periods disagree,
    the axis stays unresolved. No ET, soil-water model or annual totals.
    """
    if matrix_crop(ц['crop']) not in ('Кукурудза', 'Соняшник'):
        return {'class': None, 'why': 'Цій матриці потрібні інші стартові умови або погодна вісь відсутня'}
    row = (getattr(data.контекст, 'добовий', None) or {}).get(context.get('weather_point_id'))
    if not row:
        return {'class': None, 'why': 'Немає добового погодного ряду'}
    phase = None
    for assessment in data.оцінки_p1(ц).values():
        indicators = (assessment or {}).get('indicators') or {}
        if indicators.get('critical_phase_start') and indicators.get('critical_phase_end'):
            try:
                a = date.fromisoformat(str(indicators['critical_phase_start'])[:10])
                b = date.fromisoformat(str(indicators['critical_phase_end'])[:10])
                phase = {'from': (a.month, a.day), 'to': (b.month, b.day),
                         'placement': 'EXISTING_P1_APPROXIMATE_PHASE'}
            except ValueError:
                pass
            if phase:
                break
    if phase is None and matrix_crop(ц['crop']) == 'Кукурудза':
        phase = dict(ПФ.ВІКНА['MAIZE_OWNER_LOCAL_JULY'])
    if phase is None:
        return {'class': None, 'why': 'Не розміщено навіть наближене фазове вікно'}
    actual = ПФ.фазовий_рік(row, phase, ц['season'])
    if not actual.get('is_complete'):
        return {'class': None, 'why': 'Неповні фактичні опади фазового вікна', 'phase': phase}
    idx, first, _ = ПФ._індекс_для_ряду(row)
    history = [ПФ.фазовий_рік(row, phase, year, idx)
               for year in range(first.year, ц['season'])] if first else []
    history = [r for r in history if r.get('is_complete')]
    periods = []
    for name, n in ПФ.ПЕРІОДИ:
        years = history if n is None else history[-n:]
        if len(years) < ПФ.МІНІМУМ_РОКІВ:
            continue
        values = sorted(r['precipitation_mm'] for r in years)
        p33, p67 = ПФ._квантиль(values, 1/3), ПФ._квантиль(values, 2/3)
        value = actual['precipitation_mm']
        label = 'Сухий' if value < p33 else 'Вологий' if value > p67 else 'Типовий'
        periods.append({'period_id': name, 'n': len(years), 'p33_mm': p33,
                        'p67_mm': p67, 'class': label})
    classes = {p['class'] for p in periods}
    return {'class': next(iter(classes)) if len(classes) == 1 else None,
            'candidate_periods': periods, 'selected_period': None,
            'phase': phase, 'actual_precipitation_mm': actual['precipitation_mm'],
            'why': None if len(classes) == 1 else 'Клас не стійкий між наявними періодами або історії замало',
            'class_requires_agreement_across_candidate_periods': True,
            'is_retrospective_explanation_not_decision_quality': True}


def build(ц, data, context):
    crop = matrix_crop(ц['crop'])
    features = data.ознаки(ц['field'])
    cec = features.get('ЄКО')
    cec_source = 'FIELD_LAB'
    cec_n = 1
    if not number(cec):
        values = [data.ознаки(f).get('ЄКО') for f in data.поля()]
        values = [v for v in values if number(v) and v >= 0]
        cec = mean(values) if values else None
        cec_source, cec_n = 'MODELLED_FARM_MEAN', len(values)
    # Canonical classifier, only earlier completed years, so the assessed
    # yield and later years cannot assign its own historical type.
    rows = [r for r in data.контекст.цілі() if r['season'] < ц['season']]
    historical = ТП.поточні(rows, межа_універсуму=ц['season']-1).get(ц['field'])
    history_code = historical.code if historical and historical.встановлений else None
    chemistry = []
    for element in ('P', 'K', 'Mg', 'S'):
        q = КВ.відгук_елемента(element, КВ.проба_поля(features, data.хімія_плюс(ц['field'])),
                              crop, None, КВ.методи_поля(features, data.хімія_плюс(ц['field'])))
        measured, threshold = q.get('measured'), q.get('critical_level')
        valid = (q.get('extraction_compatibility') or {}).get('method_compatible')
        source, n = 'FIELD_LAB', 1
        if not number(measured):
            method = q.get('extraction_compatibility') or {}
            measured, n = farm_chemical_mean(data, crop, element,
                                             method.get('calibration_extraction'), q.get('measured_unit'))
            source = 'MODELLED_COMPATIBLE_FARM_MEAN'
            valid = bool(n)
        deficit = max(0, (threshold-measured)/threshold) if (
            valid and number(measured) and number(threshold) and measured >= 0 and threshold > 0) else None
        points = None if deficit is None else -(3 if deficit >= .4 else 2 if deficit >= .2 else 1 if deficit >= .1 else 0)
        chemistry.append({'element': element, 'points': points, 'method_compatible': valid,
                          'value_source': source, 'n': n, 'value': measured,
                          'threshold': threshold, 'threshold_source': q.get('critical_level_origin')})
    known_sum = sum(q['points'] for q in chemistry if q['points'] is not None)
    adjustment = (max(-3, known_sum) if all(q['points'] is not None for q in chemistry)
                  else list(range(-3, max(-3, known_sum)+1)))
    grouping = field_group(cec, adjustment, history_code, crop)
    grouping.update(cec=cec, cec_source=cec_source, cec_n=cec_n,
                    chemistry=chemistry, target_yield_excluded=True)
    # Regional calendar is explicitly approximate; a measured local window
    # may replace it, never relabel the regional dates as computed medians.
    window = context.get('local_median_sowing_window')
    window_source = 'LOCAL_MEDIAN_TEMPERATURE' if window else 'OWNER_REGIONAL_CALENDAR_APPROXIMATION'
    if crop == 'Соя' and window is None:
        texture = str(context.get('soil_texture_class') or '').lower()
        if any(s in texture for s in ('peat', 'торф', 'organic')):
            window = ((5, 11), (5, 20))
        elif texture in ('sand', 'loamy sand', 'sandy loam', 'loam', 'silt',
                          'silt loam', 'sandy clay loam', 'clay loam', 'silty clay loam',
                          'sandy clay', 'silty clay', 'clay'):
            window = ((5, 1), (5, 10))
    stage = sowing_stage(crop, context.get('recorded_sowing_date'), window)
    passport = context.get('genotype_characteristics') or {}
    kind = passport.get('genotype_kind') if passport.get('primary_source_read') else None
    kind_sources = [passport.get('source_url')] if kind else []
    identity = context.get('genotype_identity') or {}
    if kind is None and identity.get('state') == ГТ.БАГАТО:
        # Several named hybrids do not become ONE genotype. They can share
        # a categorical type only if EVERY parsed name has a read passport.
        passports = [ГТ.характеристики(ГТ.розібрати(name)) for name in identity.get('names', [])]
        kinds = {p.get('genotype_kind') for p in passports if p.get('primary_source_read')}
        if passports and len(kinds) == 1 and None not in kinds and all(p.get('primary_source_read') for p in passports):
            kind = next(iter(kinds))
            kind_sources = [p.get('source_url') for p in passports]
    # Only explicit passport kind, never deduce F1 from a marketing name.
    subtype = {'F1': 'F1' if crop == 'Ріпак озимий' else 'F1_ГІБРИДНЕ',
               'HYBRID': 'F1' if crop == 'Ріпак озимий' else 'F1_ГІБРИДНЕ',
               'OPEN_POLLINATED': 'ПОПУЛЯЦІЙНИЙ' if crop == 'Ріпак озимий' else (
                   'СОРТОВЕ_ДИПЛОЇДНЕ' if passport.get('ploidy') == 2 else None)}.get(kind)
    if subtype is None:
        # An explicit invoice word is a recorded type, not a guess from brand.
        raw = str(context.get('recorded_hybrid') or '').lower()
        hybrid = bool(re.search(r'\b(?:гібрид\w*|f1)\b', raw))
        variety = bool(re.search(r'\b(?:сорт\w*|популяційн\w*)\b', raw))
        if hybrid != variety:
            subtype = ('F1' if crop == 'Ріпак озимий' else 'F1_ГІБРИДНЕ') if hybrid else (
                'ПОПУЛЯЦІЙНИЙ' if crop == 'Ріпак озимий' else (
                    'СОРТОВЕ_ДИПЛОЇДНЕ' if 'диплоїд' in raw else None))
    weather = phase_weather(ц, data, context)
    axes = {'field_group': grouping['group'], 'sowing_stage': stage,
            'genotype_subtype': subtype, 'row_spacing_cm': context.get('row_spacing_cm'),
            'rainfed': (True if context.get('water_regime') == Н.БЕЗ_ПОЛИВУ else
                        False if context.get('water_regime') in (Н.ПОЛИВ, Н.ФЕРТИГАЦІЯ) else None),
            'weather_or_emergence_context': weather['class']}
    # No dry/wet label is invented from annual rain, ET or missing phase data.
    # Winter cereals and rape do not require this axis.
    past_id, past_reason = select_cell(crop, axes)
    future = dict(axes)
    if crop in ('Кукурудза', 'Соняшник'):
        future['weather_or_emergence_context'] = 'Типовий'
    # Future uses SAME recorded practice as a labelled scenario, not an
    # alternative rate nor an assumed future operation. A new Y baseline is absent.
    future_id, future_reason = select_cell(crop, future)
    return {'matrix_crop': crop, 'past_rule_id': past_id, 'past_missing_reason': past_reason,
            'future_rule_id': future_id, 'future_missing_reason': future_reason,
            'field_grouping': grouping, 'phase_weather': weather,
            'genotype_type_sources': kind_sources,
            'past_axes': axes, 'future_axes': future,
            'sowing_window_source': window_source, 'sowing_window': window or WINDOWS.get(crop),
            'future_context_kind': 'EXPLICIT_MEDIAN_CLIMATE_SAME_RECORDED_PRACTICE_SCENARIO',
            'future_climate_is_not_an_observed_season': True}
