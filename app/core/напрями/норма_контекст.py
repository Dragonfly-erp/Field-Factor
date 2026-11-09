"""Context adapter for Owner v2; yield-response arithmetic stays in норма_відгук.

No private values or farm defaults are stored here. Unknown axes stay unknown.
Calendar anchors and field scoring are Owner decisions dated 2026-10-13.
"""
from bisect import bisect_right
from datetime import date
from functools import lru_cache
import math
import re
from statistics import mean, median

from app.core.еталон import тип_поля as ТП
from app.core.напрями import кількісно as КВ
from app.core.напрями import норма_відгук as НВ
from app.core.напрями import погода_фази as ПФ
from app.core.напрями import наука as Н
from app.core.напрями import генотип as ГТ
from app.core.напрями import погода_матриці as ПМ
from app.core import кухня_сівби as КС

# Numbers of this link come from the kitchen «як є в коді» (Р5-3, commit (а) of К.5): `кухня_сівби`, ЯЄ-СІВ-003…017.
CEC_STARTS = КС.значення('ЯЄ-СІВ-003') + КС.значення('ЯЄ-СІВ-004')
GROUPS = ('Дуже слабкий', 'Слабкий', 'Середній', 'Добрий')
WINDOWS = {'Ріпак озимий': КС.значення('ЯЄ-СІВ-008'),
           'Пшениця озима': КС.значення('ЯЄ-СІВ-009'),
           'Жито озиме': КС.значення('ЯЄ-СІВ-010'),
           'Горох': КС.значення('ЯЄ-СІВ-011')}
CEC_POINTS_PER_GROUP = КС.значення('ЯЄ-СІВ-005')     # group = (CEC score − 1) // 4
CHEMISTRY_UNKNOWN = КС.межі_діапазон('ЯЄ-СІВ-006')   # unknown chemistry: every adjustment −3…0
GROUP_SHIFT_MAX = КС.значення('ЯЄ-СІВ-007')          # group moves at most ±1 from the CEC base
RAPE_VERY_LATE_AFTER = КС.значення('ЯЄ-СІВ-012')     # winter rape sown after 05.09 — «Дуже пізній»
PEA_EDGE_D1 = КС.значення('ЯЄ-СІВ-013')              # pea D1 cell with edges 15 — seeds/m², not row spacing
DEFICIT_STEPS = КС.значення('ЯЄ-СІВ-014')            # (points, deficit share): −1 ≥ 0.1; −2 ≥ 0.2; −3 ≥ 0.4
CHEMISTRY_FLOOR = КС.значення('ЯЄ-СІВ-015')          # sum of chemistry adjustments not below −3
SOY_WINDOW_PEAT = КС.значення('ЯЄ-СІВ-016')
SOY_WINDOW_MINERAL = КС.значення('ЯЄ-СІВ-017')


def deficit_points(deficit):
    """−3 / −2 / −1 / 0 by deficit share (ЯЄ-СІВ-014): the deepest step whose threshold is reached."""
    for points, threshold in sorted(DEFICIT_STEPS, key=lambda s: s[1], reverse=True):
        if deficit >= threshold:
            return points
    return 0


def matrix_crop(name):
    # Canonical register spelling is an alias, not a ninth crop.
    return 'Кукурудза' if name == 'Кукурудза на зерно' else name


def number(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def field_group(cec, chemical_adjustment, history_code, crop):
    """Missing modifiers propagate through possible groups, never as measured 0."""
    if not number(cec) or cec < 0:
        # Власник 46037e1: назвати ВІДСУТНЮ ЄКО у поясненні потрібно —
        # це не вимір, і сторожа тепер стереже саме ключ `"ЄКО":`.
        return {'group': None, 'why': 'Немає придатної ЄКО поля або середнього господарства'}
    scores = len(CEC_STARTS)
    score = min(scores, bisect_right(CEC_STARTS, cec))
    base = (score-1)//CEC_POINTS_PER_GROUP
    history = {'СВ': 1, 'ВН': 0, 'НН': -1, 'СН': -1}.get(history_code)
    chem_used = crop not in ('Кукурудза', 'Соняшник')
    chemicals = ([0] if not chem_used else
                 chemical_adjustment if isinstance(chemical_adjustment, (tuple, list)) else
                 [chemical_adjustment] if chemical_adjustment is not None else CHEMISTRY_UNKNOWN)
    histories = [history] if history is not None else (-1, 0, 1)
    possible = set()
    for ch in chemicals:
        for hi in histories:
            group = (min(scores, max(1, score+ch+hi))-1)//CEC_POINTS_PER_GROUP
            possible.add(min(3, base+GROUP_SHIFT_MAX, max(0, base-GROUP_SHIFT_MAX, group)))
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
    if crop == 'Ріпак озимий' and md > RAPE_VERY_LATE_AFTER:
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
            if crop == 'Горох' and lower == upper == PEA_EDGE_D1:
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
    return ПМ.build(ц, data, context)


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
        points = None if deficit is None else deficit_points(deficit)
        chemistry.append({'element': element, 'points': points, 'method_compatible': valid,
                          'value_source': source, 'n': n, 'value': measured,
                          'threshold': threshold, 'threshold_source': q.get('critical_level_origin')})
    known_sum = sum(q['points'] for q in chemistry if q['points'] is not None)
    adjustment = (max(CHEMISTRY_FLOOR, known_sum) if all(q['points'] is not None for q in chemistry)
                  else list(range(CHEMISTRY_FLOOR, max(CHEMISTRY_FLOOR, known_sum)+1)))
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
            window = SOY_WINDOW_PEAT
        elif texture in ('sand', 'loamy sand', 'sandy loam', 'loam', 'silt',
                          'silt loam', 'sandy clay loam', 'clay loam', 'silty clay loam',
                          'sandy clay', 'silty clay', 'clay'):
            window = SOY_WINDOW_MINERAL
    stage = sowing_stage(crop, context.get('recorded_sowing_date'), window)
    row = (getattr(data.контекст, 'добовий', None) or {}).get(context.get('weather_point_id'))
    thermal = ПМ.thermal_sowing_window(row, crop, ц['season'], context.get('recorded_sowing_date'))
    if crop in ('Соя', 'Горох') and thermal['state'] == 'LOCAL_MEDIAN_WINDOWS_COMPUTED':
        stage, window = thermal['stage'], thermal['window']
        window_source = 'LOCAL_MEDIAN_TEMPERATURE'
    passport = context.get('genotype_characteristics') or {}
    kind = passport.get('genotype_kind') if passport.get('primary_source_read') else None
    kind_sources = [passport.get('source_url')] if kind else []
    kind_evidence = [passport] if kind else []
    kind_origin = 'PRIMARY_PASSPORT' if kind else None
    identity = context.get('genotype_identity') or {}
    if kind is None and identity.get('state') == ГТ.БАГАТО:
        # Several named hybrids do not become ONE genotype. They can share
        # a categorical type only if EVERY parsed name has a read passport.
        passports = [ГТ.характеристики(ГТ.розібрати(name), crop) for name in identity.get('names', [])]
        kinds = {p.get('genotype_kind') for p in passports if p.get('primary_source_read')}
        if passports and len(kinds) == 1 and None not in kinds and all(p.get('primary_source_read') for p in passports):
            kind = next(iter(kinds))
            kind_sources = [p.get('source_url') for p in passports]
            kind_evidence = passports
            kind_origin = 'ALL_RECORDED_NAMES_SHARE_PRIMARY_TYPE'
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
            if subtype is not None:
                kind_origin = 'RECORDED_TYPE_WORDING'
                kind_sources, kind_evidence = [], []
    weather = phase_weather(ц, data, context)
    axes = {'field_group': grouping['group'], 'sowing_stage': stage,
            'genotype_subtype': subtype, 'row_spacing_cm': context.get('row_spacing_cm'),
            'rainfed': (True if context.get('water_regime') == Н.БЕЗ_ПОЛИВУ else
                        False if context.get('water_regime') in (Н.ПОЛИВ, Н.ФЕРТИГАЦІЯ) else None),
            'weather_or_emergence_context': weather['class']}
    if crop == 'Гречка':
        axes['weather_or_emergence_context'] = {
            'Сухий': 'Обмежена волога', 'Типовий': 'Типова',
            'Вологий': 'Сприятлива'}.get(weather['class'])
    start_past = start_future = None
    if crop in ('Соя', 'Горох'):
        start_past = ПМ.emergence(row, context.get('recorded_sowing_date'), ц['season'])
        start_future = ПМ.emergence(row, context.get('recorded_sowing_date'), ц['season'], future=True)
        def start_axes(start):
            dry = start['dry']
            label = (('Сухий старт' if dry else 'Типові умови') if crop == 'Соя' else
                     ('Сухувато' if dry else 'Нормальна волога')) if dry is not None else None
            return {'weather_or_emergence_context': label, 'dry_start': dry,
                    'adequate_emergence_moisture': None if dry is None else not dry,
                    'moisture_is_owner_assumption_not_measurement': True}
        axes.update(start_axes(start_past))
    # No dry/wet label is invented from annual rain, ET or missing phase data.
    # Winter cereals and rape do not require this axis.
    past_id, past_reason = select_cell(crop, axes)
    future = dict(axes)
    if crop in ('Кукурудза', 'Соняшник'):
        future['weather_or_emergence_context'] = weather['future']['class']
    elif crop == 'Гречка':
        future['weather_or_emergence_context'] = {
            'Сухий': 'Обмежена волога', 'Типовий': 'Типова',
            'Вологий': 'Сприятлива'}.get(weather['future']['class'])
    if start_future is not None:
        future.update(start_axes(start_future))
    # Future uses SAME recorded practice as a labelled scenario, not an
    # alternative rate nor an assumed future operation. The baseline below is
    # the explicitly approved conditional median, not a new yield reference.
    future_id, future_reason = select_cell(crop, future)
    baseline = future_yield_baseline(ц, data)
    return {'matrix_crop': crop, 'past_rule_id': past_id, 'past_missing_reason': past_reason,
            'future_rule_id': future_id, 'future_missing_reason': future_reason,
            'field_grouping': grouping, 'phase_weather': weather,
            'emergence_weather': {'past': start_past, 'future': start_future},
            'thermal_sowing_window': thermal,
            'genotype_type_sources': kind_sources,
            'genotype_type_evidence': {'origin': kind_origin,
                'recorded_text': context.get('recorded_hybrid'),
                'identity_state': identity.get('state'),
                'identity_names': list(identity.get('names') or []),
                'selected_subtype': subtype, 'passports': kind_evidence},
            'genotype_type_constraint': {'kind':kind, 'ploidy':passport.get('ploidy')},
            'past_axes': axes, 'future_axes': future,
            'sowing_window_source': window_source, 'sowing_window': (window if window_source == 'LOCAL_MEDIAN_TEMPERATURE' else window or WINDOWS.get(crop)),
            'future_yield_baseline': baseline,
            'future_context_kind': 'EXPLICIT_MEDIAN_CLIMATE_SAME_RECORDED_PRACTICE_SCENARIO',
            'future_climate_is_not_an_observed_season': True}


def future_yield_baseline(ц, data):
    """Owner-approved conditional scale; no crop borrowing or future leakage."""
    baseline_rows = [r for r in data.сезони_поля(ц['field'])
                     if r['crop'] == ц['crop'] and r['season'] <= ц['season']
                     and number(r.get('yield_c_ha')) and r['yield_c_ha'] >= 0]
    baseline = {
        'state': 'OWNER_APPROVED_CONDITIONAL_MEDIAN' if baseline_rows else 'NO_OWN_CROP_HISTORY',
        'yield_t_ha': median(r['yield_c_ha']/10 for r in baseline_rows) if baseline_rows else None,
        'as_of_completed_season': ц['season'],
        'source_seasons': sorted(r['season'] for r in baseline_rows),
        'observations': len(baseline_rows),
        'meaning': 'Умовний урожай за збереження записаної норми; медіана власної історії цієї культури',
        'is_y4_reference': False, 'is_a_forecast': False,
        'approval': 'Owner direct clarification 2026-10-14',
    }
    return baseline
