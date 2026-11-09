"""Owner matrix weather adapter: phase rainfall, no soil-water balance.

Reuse the product's FAO-56 phase geometry, not the dependent P1 result.
Approximate dates remain LOW and never become observed flowering dates.
"""
from datetime import date, timedelta
from functools import lru_cache
import math
from app.core import водний_баланс as V
from app.core.напрями import погода_фази as P
from app.core import кухня_сівби as КС

# Numbers of this module come from the kitchen «як є в коді» (Р5-3, commit (а) of К.5): `кухня_сівби`,
# ЯЄ-СІВ-032…036.
TERCILES = КС.значення('ЯЄ-СІВ-032')            # phase rainfall terciles 1/3, 2/3 → weather class
DRY_START_DAYS = КС.значення('ЯЄ-СІВ-033')      # dry start: 14 rainless days after sowing
DRY_START_SHARE = КС.значення('ЯЄ-СІВ-034')     # typical dry start: more than half of the years
SOIL_T_LIMITS = КС.значення('ЯЄ-СІВ-035')       # soil temperature for the local window (sensitivity)
STABLE_DAYS, WINDOW_DAYS = КС.значення('ЯЄ-СІВ-036')  # 5 warm days in a row → 10-day window


def number(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def as_date(x):
    try:
        return date.fromisoformat(str(x)[:10])
    except (TypeError, ValueError):
        return None


@lru_cache(maxsize=1)
def crop_parameters():
    return V.параметри()['культури']


def phase(crop, season, future=False):
    """Pure existing phase indices. ET/soil-water/P1 are never evaluated."""
    return phase_with_reason(crop, season, future)[0]


def phase_with_reason(crop, season, future=False):
    """Same geometry with an exact input failure; no replacement dates."""
    params = crop_parameters().get(crop)
    sow = as_date(season.get('дата_посіву'))
    if params is None:
        return None, 'У чинній моделі немає параметрів фазового вікна для цієї культури'
    if sow is None:
        return None, 'Немає придатної дати сівби для фазового вікна'
    harvest = as_date(season.get('дата_збирання'))
    # A future scenario has its own nominal crop duration, not the target
    # season's realised harvest date. Source phase lengths are not new values.
    days = sum(params['фази']) if future else ((harvest-sow).days if harvest else None)
    if days is None:
        return None, 'Немає придатної дати збирання для минулого фазового вікна'
    if not 60 <= days <= 400:
        return None, 'Дати дають тривалість %s діб поза межами моделі 60–400 діб' % days
    a, b = V.критичне_вікно_фаз(params, days)
    start, end = sow+timedelta(days=a), sow+timedelta(days=b)
    if start.year != end.year:
        return None, 'Наближене фазове вікно перетинає межу календарного року; ця геометрія не підтримана'
    return {'from': (start.month, start.day), 'to': (end.month, end.day),
            'window_id': 'EXISTING_FAO56_APPROXIMATE_MIDSEASON',
            'placement': 'MODELLED_APPROXIMATE_PHASE', 'confidence': 'LOW',
            'source': params.get('фази_джерело'),
            'method': 'app/core/водний_баланс.критичне_вікно_фаз',
            'sowing_date_source': season.get('джерело_вікна'),
            'season_window_suspect': season.get('вікно_підозріле') == 'так',
            'harvest_adjusted': bool(season.get('вікно_скориговане')) if not future else False,
            'duration_days': days, 'duration_source': (
                'SOURCE_NOMINAL_CROP_DURATION' if future else 'EXISTING_CANONICAL_SEASON_WINDOW'),
            'is_observed_flowering_date': False,
            'water_balance_was_not_run': True, 'uses_future_actual_weather': False}, None


def rainfall(row, window, target_year, future=False):
    base = {'class': None, 'phase': window, 'candidate_periods': [],
            'selected_period': None, 'confidence': 'LOW',
            'class_requires_agreement_across_candidate_periods': True,
            'is_retrospective_explanation_not_decision_quality': not future,
            'future_climate_is_not_an_observed_season': future}
    if not row:
        return dict(base, why='Немає добового погодного ряду для метеоточки поля')
    if not window:
        return dict(base, why='Не встановлено фазове вікно; наявність добової погоди сама не задає його дат')
    idx, first, _ = P._індекс_для_ряду(row)
    history = [P.фазовий_рік(row, window, year, idx)
               for year in range(first.year, target_year)] if first else []
    history = [r for r in history if r.get('is_complete') and number(r.get('precipitation_mm'))]
    actual = None if future else P.фазовий_рік(row, window, target_year, idx)
    if not future and (not actual.get('is_complete') or not number(actual.get('precipitation_mm'))):
        return dict(base, why='Неповні фактичні опади фазового вікна')
    periods = []
    for name, n in P.ПЕРІОДИ:
        # Last N calendar years, not the last N surviving observations.
        years = history if n is None else [r for r in history if r['year'] >= target_year-n]
        if len(years) < P.МІНІМУМ_РОКІВ:
            continue
        values = sorted(r['precipitation_mm'] for r in years)
        p33, p67 = P._квантиль(values, TERCILES[0]), P._квантиль(values, TERCILES[1])
        median = P._квантиль(values, .5)
        value = median if future else actual['precipitation_mm']
        label = 'Сухий' if value < p33 else 'Вологий' if value > p67 else 'Типовий'
        periods.append({'period_id': name, 'n': len(years),
                        'first_year': years[0]['year'], 'last_year': years[-1]['year'],
                        'p33_mm': p33, 'p67_mm': p67, 'median_mm': median,
                        'value_mm': value, 'class': label})
    classes = {p['class'] for p in periods}
    return dict(base, **{'class': next(iter(classes)) if len(classes) == 1 else None},
                candidate_periods=periods,
                actual_precipitation_mm=None if future else actual['precipitation_mm'],
                why=None if len(classes) == 1 else
                'Клас не стійкий між наявними періодами або історії замало')


def build(target, data, context):
    row = (getattr(data.контекст, 'добовий', None) or {}).get(context.get('weather_point_id'))
    season = data.погода(target['field'], target['crop'], target['season']) or {}
    # Prefer the actual operation date to the canonical crop-median fallback.
    if context.get('recorded_sowing_date'):
        season = dict(season, дата_посіву=context['recorded_sowing_date'], джерело_вікна='журнал')
    past_window, past_reason = phase_with_reason(target['crop'], season)
    future_window, future_reason = phase_with_reason(target['crop'], season, future=True)
    past = rainfall(row, past_window, target['season'])
    future = rainfall(row, future_window, target['season'], future=True)
    if row and past_reason:
        past['why'] = past_reason
    if row and future_reason:
        future['why'] = future_reason
    return dict(past, future=future)


SOIL_TEMPERATURE = 'soil_temperature_0_to_7cm_mean (°C)'
RAIN = 'rain_sum (mm)'


def dry_start_year(row, sowing_date):
    """Owner: no rain on all first 14 days AFTER sowing; sowing day excluded.

    All rains count. A missing day is not a dry day. A measured positive
    rain already disproves the 14-day dry-start criterion even with gaps.
    """
    sow = as_date(sowing_date)
    if sow is None or not row:
        return {'dry': None, 'why': 'Немає дати сівби або добового ряду'}
    columns = row.get('ряди') or {}
    # Rain only is preferred; precipitation is an explicitly named proxy,
    # never silently labelled measured seedbed moisture.
    column = RAIN if RAIN in columns else P.ОПАДИ
    values = columns.get(column) or []
    index, _, _ = P._індекс_для_ряду(row)
    lookup = {d: values[i] if i < len(values) else None
              for y in (sow.year, sow.year+1) for i,d in index.get(y, ())}
    days = [lookup.get(sow+timedelta(days=i)) for i in range(1,DRY_START_DAYS+1)]
    valid = [v for v in days if number(v) and v >= 0]
    rained = any(v > 0 for v in valid)
    dry = False if rained else True if len(valid) == DRY_START_DAYS else None
    return {'dry': dry, 'days_required': DRY_START_DAYS, 'days_available': len(valid),
            'from': (sow+timedelta(days=1)).isoformat(),
            'to': (sow+timedelta(days=DRY_START_DAYS)).isoformat(),
            'rain_mm': sum(valid) if len(valid) == DRY_START_DAYS else None,
            'rain_column': column, 'uses_after_sowing_observations': True,
            'seedbed_moisture_was_not_measured': True,
            'why': None if dry is not None else 'Не можна підтвердити 14 сухих днів: у ряді є пропуски'}


def emergence(row, sowing_date, target_year, future=False):
    sow = as_date(sowing_date)
    base = {'dry': None, 'confidence': 'LOW', 'owner_rule': '14_RAINLESS_DAYS_AFTER_SOWING',
            'spring_moisture_baseline': 'OWNER_ASSUMPTION_OF_POST_WINTER_MOISTURE',
            'is_observed_seedbed_moisture': False, 'future': future}
    if sow is None or not row:
        return dict(base, why='Немає дати сівби або добової погоди')
    if not future:
        return dict(base, **dry_start_year(row, sow))
    _, first, _ = P._індекс_для_ряду(row)
    history = []
    for year in range(first.year if first else target_year, target_year):
        try:
            d = sow.replace(year=year)
        except ValueError:
            continue
        result = dry_start_year(row, d)
        if result.get('days_available') == DRY_START_DAYS:
            history.append((year, result['dry']))
    periods = []
    for name,n in P.ПЕРІОДИ:
        years = history if n is None else [r for r in history if r[0] >= target_year-n]
        if len(years) < P.МІНІМУМ_РОКІВ:
            continue
        dry_count = sum(r[1] for r in years)
        # A half/half split has no unique typical class; never break ties
        # by choosing the interval with the bigger/smaller penalty.
        typical_dry = (True if dry_count > len(years)*DRY_START_SHARE else
                       False if dry_count < len(years)*DRY_START_SHARE else None)
        periods.append({'period_id':name, 'n':len(years), 'dry_years':dry_count,
                        'first_year':years[0][0], 'last_year':years[-1][0], 'dry':typical_dry})
    classes = {r['dry'] for r in periods}
    dry = next(iter(classes)) if len(classes) == 1 else None
    return dict(base, dry=dry, candidate_periods=periods,
                uses_actual_future_rain=False,
                why=None if dry is not None else 'Типовий старт не визначено: історії замало або періоди не узгоджуються')


def thermal_sowing_window(row, crop, target_year, sowing_date):
    """Owner 2026-10-13: 5 warm days, following 10-day sowing window.

    Temperature climatology is computed locally for each candidate period.
    No period is silently selected; stage must agree across them. The upper
    threshold is sensitivity of the dates, not an additional rate multiplier.
    """
    limits = SOIL_T_LIMITS.get(crop)
    base = {'window': None, 'stage': None, 'candidate_periods': [],
            'source': 'OWNER_APPROVED_LOCAL_MEDIAN_SOIL_TEMPERATURE',
            'confidence': 'LOW', 'soil_layer_cm': [0,7],
            'proxy_for_layer_cm': [0,10], 'stable_days': STABLE_DAYS, 'window_days': WINDOW_DAYS}
    if limits is None:
        return dict(base, state='NOT_APPLICABLE_TO_CROP',
                    why='Температурне правило вікна сівби застосовується лише до сої та гороху')
    vals = ((row or {}).get('модельовані_ряди') or {}).get(SOIL_TEMPERATURE) or []
    if not vals:
        return dict(base, state='TEMPERATURE_SERIES_ABSENT', why='Немає температури посівного шару')
    idx, first, _ = P._індекс_для_ряду(row)
    date_sown = as_date(sowing_date)
    periods = []
    for name,n in P.ПЕРІОДИ:
        years = range(max(first.year, target_year-n) if n else first.year, target_year)
        groups = {}
        for y in years:
            for i,d in idx.get(y, ()):
                if (d.month,d.day) == (2,29):
                    continue
                if i < len(vals) and number(vals[i]):
                    groups.setdefault((d.month,d.day),[]).append(vals[i])
        profile = {md:P._квантиль(sorted(v),.5) for md,v in groups.items() if len(v) >= P.МІНІМУМ_РОКІВ}
        def crossing(threshold):
            d = date(2001,1,1)
            run = 0
            # Northern-hemisphere spring: only the first half of the year.
            # No regional optimum is invented; dates come from temperatures.
            while d <= date(2001,6,30):
                value = profile.get((d.month,d.day))
                run = run+1 if value is not None and value >= threshold else 0
                if run == STABLE_DAYS:
                    start, end = d+timedelta(days=1), d+timedelta(days=WINDOW_DAYS)
                    return [[start.month,start.day],[end.month,end.day]]
                d += timedelta(days=1)
            return None
        window = crossing(limits[0])
        if window:
            md = (date_sown.month,date_sown.day) if date_sown else None
            stage = None if md is None else ('Ранній' if md < tuple(window[0]) else
                     'Оптимальний' if md <= tuple(window[1]) else 'Пізній')
            if crop == 'Горох' and stage in ('Ранній','Оптимальний'):
                stage = 'Своєчасний'
            periods.append({'period_id':name, 'from_year':years.start, 'to_year':target_year-1,
                            'threshold_c':limits[0], 'window':window, 'stage':stage,
                            'sensitivity_threshold_c':limits[1], 'sensitivity_window':crossing(limits[1])})
    stages = {p['stage'] for p in periods}
    windows = {tuple(tuple(x) for x in p['window']) for p in periods}
    return dict(base, candidate_periods=periods,
                window=list(next(iter(windows))) if len(windows) == 1 else None,
                stage=next(iter(stages)) if len(stages) == 1 else None,
                state='LOCAL_MEDIAN_WINDOWS_COMPUTED' if periods else 'TEMPERATURE_WINDOW_UNRESOLVED',
                why=None if len(stages) == 1 and None not in stages else
                'Строк сівби не визначено однозначно для доступних кліматичних періодів')
