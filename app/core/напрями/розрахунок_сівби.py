"""Approved D2 numerical evaluator used by the existing sowing assembly.

Algorithms derive from D2-NUMERIC/2.0.0 and the accepted G01/G02 addendum.
Coefficients are loaded only by the existing SHA-bound profile provider.
This module produces physical scenarios; money remains in гроші_сівби.
All dates, comparison choices and weather windows stay server-side.
"""
from datetime import date, timedelta
from pathlib import Path
import math
import statistics
import hashlib
import json
import copy
from types import MappingProxyType
from app.core.напрями import профіль_сівби as profiles

class FrozenWeatherYear(tuple):
    """Snapshot-owned immutable daily rows, constructed by the source adapter."""
    def __new__(cls, rows):
        return super().__new__(cls, (MappingProxyType(dict(row)) for row in rows))


class Evaluator:
    _window_cache = {}
    _weather_cache = {}
    _horizon_cache = {}

    @classmethod
    def weather_identity(cls, rows):
        cached = cls._weather_cache.get(id(rows)) if isinstance(rows,FrozenWeatherYear) else None
        if cached is not None and cached[0] is rows:
            return cached[1]
        # Normalized rows are immutable for the lifetime of a loaded snapshot.
        # Include every calculation input; distinct contents never share a key.
        payload = [[r.get(k) for k in ('date','tmean','tmin','tmax','rain','soil_measured','soil_modelled')] for r in rows]
        identity = hashlib.sha256(json.dumps(payload,separators=(',',':')).encode()).hexdigest()
        if isinstance(rows,FrozenWeatherYear):
            if len(cls._weather_cache) >= 2048:
                cls._weather_cache.pop(next(iter(cls._weather_cache)))
            cls._weather_cache[id(rows)] = (rows, identity)
        return identity

    def __init__(self, temp_shift=0, gdd_shift=0):
        bundle = profiles.погоджені_числа()
        carrier = json.loads((Path(__file__).parent / 'params/d2_low_boundary_penalty_v1.json').read_text('utf-8'))
        self.boundary_penalty_enabled = (
            carrier.get('status') == 'OWNER_APPROVED_LOW'
            and carrier.get('id') == 'D2_LOW_BOUNDARY_PENALTY_V1'
            and carrier.get('rule') == 'HOLD_LAST_APPROVED_KNOT'
            and carrier.get('rules_sha256') == bundle['rules_sha256']
            and carrier.get('guards_sha256') == bundle['guards_sha256']
            and carrier.get('boundary_days') == bundle['rules']['settings']['response_max_days'])
        self.boundary_penalty_calls = 0
        calendar = json.loads((Path(__file__).parent / 'params/d2_soy_calendar_ceiling_v1.json').read_text('utf-8'))
        self.soy_calendar_ceiling_enabled = (
            calendar.get('status') == 'OWNER_APPROVED_RULE'
            and calendar.get('id') == 'D2_SOY_CALENDAR_CEILING_V1'
            and calendar.get('decision') == 'DEC-053'
            and calendar.get('crop') == 'SOY'
            and calendar.get('last_acceptable_month_day') == '05-10'
            and calendar.get('rule') == 'POST_CEILING_IS_LATE_INDEPENDENT_OF_WEATHER'
            and calendar.get('response') == 'EXISTING_APPROVED_LATE_CURVE_ONLY'
            and calendar.get('numeric_application_state') in ('REVIEW_CANDIDATE', 'OWNER_APPROVED_DEC057')
            and calendar.get('new_loss_coefficients') is False
            and calendar.get('extend_profile_calendar_domain') is False
            and calendar.get('rules_sha256') == bundle['rules_sha256']
            and calendar.get('guards_sha256') == bundle['guards_sha256'])
        # СОЯ · ТЕХНОЛОГІЧНЕ ВІКНО (DEC-054, гроші разом — DEC-057, 20.10.2026):
        # пошук сприятливого періоду за погодою лише всередині 20.04–10.05,
        # бажана частина 20.04–01.05. Погода вікна не переносить; холодний
        # ризик не ховається. Коефіцієнти — чинні погоджені криві.
        tech = json.loads((Path(__file__).parent / 'params/d2_soy_technological_window_v1.json').read_text('utf-8'))
        self.soy_tech_window = (
            (tech['from_month_day'], tech['from_month_day'], tech['preferred_to_month_day'], tech['to_month_day'])
            if tech.get('status') == 'OWNER_APPROVED_RULE' and tech.get('id') == 'D2_SOY_TECHNOLOGICAL_WINDOW_V1'
            and tech.get('new_loss_coefficients') is False and tech.get('weather_moves_the_window') is False
            and tech.get('to_month_day') == '05-10' and self.soy_calendar_ceiling_enabled
            else None)
        self.CFG = bundle['rules']
        self.P = {p['id']: dict(p) for p in self.CFG['profiles']}
        self.K = self.CFG['settings']
        self.SOIL = self.CFG['soil_profiles']
        self.G01 = bundle['guards']['G01']['parameters']
        self.G02 = bundle['guards']['G02']['parameters']
        self.temp_shift = temp_shift
        self.gdd_shift = gdd_shift
        self.source_identity = (bundle['rules_sha256'], bundle['guards_sha256'],
                                'D2_SOY_CALENDAR_CEILING_V1' if self.soy_calendar_ceiling_enabled else None,
                                'D2_SOY_TECHNOLOGICAL_WINDOW_V1' if self.soy_tech_window else None)
        for p in self.P.values():
            if p['winter']:
                for k in ('gmin', 'gcorelo', 'gcorehi', 'gmax'):
                    p[k] += gdd_shift

    def year_window(self, crop, rows, soil='UNKNOWN', temp_shift=0, gdd_shift=0):
        if temp_shift != self.temp_shift or gdd_shift != self.gdd_shift:
            return Evaluator(temp_shift, gdd_shift).year_window(crop, rows, soil, temp_shift, gdd_shift)
        if not rows:
            raise ValueError('NO_DAILY_SERIES')
        key = (self.source_identity, crop, soil, temp_shift, gdd_shift, self.weather_identity(rows))
        if key in self._window_cache:
            result = self._window_cache[key]
            if isinstance(result, str):
                raise ValueError(result)
            return copy.deepcopy(result)
        if crop == 'SOY' and self.soy_tech_window:
            result = self._soy_tech_year_window(rows, soil, temp_shift, gdd_shift)
            self._window_cache[key] = result
            return copy.deepcopy(result)
        w = (self.historical_winter_window(rows, crop) if self.P[crop]['winter']
             else self.historical_spring_window(rows, crop, soil))
        if len(self._window_cache) >= 24000:
            self._window_cache.pop(next(iter(self._window_cache)))
        if w['state'] != 'WINDOW_OK':
            self._window_cache[key] = w['state']
            raise ValueError(w['state'])
        ds = [date.fromisoformat(w[k]) for k in ('a','c','core_end','b')]
        result = {'year': ds[0].year, 'bounds': [self.coord(d) for d in ds],
                'dates': [d.isoformat() for d in ds], 'soil_scenario': soil,
                'temp_shift_C': temp_shift, 'gdd_shift': gdd_shift,
                'autumn_stop': w.get('stop'), 'origin': 'MODELLED_EXPERT_WINDOW',
                'guard_version': 'fieldfactor.d2.g01-g02.review-addendum/1.0'}
        self._window_cache[key] = result
        return copy.deepcopy(result)

    def _soy_tech_year_window(self, rows, soil, temp_shift, gdd_shift):
        """Технологічне вікно сої року + сприятливість за погодою всередині нього."""
        rmap = self.rows_by_date(rows)
        year = min(rmap).year
        ds = [date.fromisoformat('%d-%s' % (year, md)) for md in self.soy_tech_window]
        p = self.P['SOY']
        favourable = None
        for d in self.dayrange(ds[0], ds[3]):
            if self.thermal_run(rmap, d, p['tacc'], soil, temp_shift):
                favourable = d
                break
        if favourable is None:
            weather_state = 'NO_FAVOURABLE_DAY_IN_TECH_WINDOW_COLD_RISK'
        elif favourable > ds[2]:
            weather_state = 'FAVOURABLE_ONLY_AFTER_PREFERRED_PART_COLD_RISK'
        else:
            weather_state = 'FAVOURABLE_INSIDE_PREFERRED_PART'
        return {'year': year, 'bounds': [self.coord(d) for d in ds], 'dates': [d.isoformat() for d in ds],
                'soil_scenario': soil, 'temp_shift_C': temp_shift, 'gdd_shift': gdd_shift,
                'autumn_stop': None, 'origin': 'OWNER_TECHNOLOGICAL_WINDOW_DEC054',
                'weather_favourable_from': favourable.isoformat() if favourable else None,
                'weather_state': weather_state, 'cold_risk': weather_state != 'FAVOURABLE_INSIDE_PREFERRED_PART',
                'guard_version': 'fieldfactor.d2.soy-tech-window/1.0'}

    def thermal_run(self, rmap, d, threshold, soil, shift=0):
        n = self.G01['lookback_days']
        values = []
        for i in range(n, 0, -1):
            row = rmap.get(d-timedelta(days=i))
            if row is None:
                return False
            try:
                values.append(self.soil_T(row, soil, shift) >= threshold)
            except ValueError:
                return False
        return (sum(values) >= self.G01['minimum_warm_days']
                and all(values[-self.G01['last_consecutive_days']:]))

    def finite(self, x):
        return isinstance(x, (int, float)) and (not isinstance(x, bool)) and math.isfinite(x)

    def coord(self, d):
        if d.month == 2 and d.day == 29:
            return 59.5
        return (date(2001, d.month, d.day) - date(2001, 1, 1)).days + 1

    def actual_day(self, x, year):
        z = date(2001, 1, 1) + timedelta(days=int(x) - 1)
        return date(year, z.month, z.day)

    def quantile(self, a, p):
        z = sorted(a)
        if not z:
            raise ValueError('EMPTY_SAMPLE')
        v = (len(z) - 1) * p
        i = int(v)
        j = min(i + 1, len(z) - 1)
        return z[i] + (z[j] - z[i]) * (v - i)

    def mean_T(self, row):
        if self.finite(row.get('tmean')):
            return row['tmean']
        lo, hi = (row.get('tmin'), row.get('tmax'))
        if not self.finite(lo) or not self.finite(hi) or lo > hi:
            raise ValueError('MISSING_OR_INVALID_TEMPERATURE')
        return (lo + hi) / 2

    def soil_T(self, row, soil='UNKNOWN', shift=0):
        for key in ('soil_measured', 'soil_modelled'):
            if self.finite(row.get(key)):
                return row[key]
        return self.mean_T(row) - self.SOIL[soil]['air_offset_C'] + shift

    def rows_by_date(self, rows):
        out = {}
        for r in rows:
            d = date.fromisoformat(r['date'])
            if d in out:
                raise ValueError('DUPLICATE_WEATHER_DAY')
            out[d] = r
        return out

    def dayrange(self, a, b):
        while a <= b:
            yield a
            a += timedelta(days=1)

    def med_bounds(self, windows, rounded=False):
        vals = [statistics.median((w['bounds'][j] for w in windows)) for j in range(4)]
        if rounded:
            vals = [math.ceil(vals[0]), math.ceil(vals[1]), math.floor(vals[2]), math.floor(vals[3])]
        if not vals[0] <= vals[1] <= vals[2] <= vals[3]:
            raise ValueError('NON_ORDERED_WINDOW')
        return vals

    def horizon(self, crop, weather, cutoff, soil='UNKNOWN', temp_shift=0, gdd_shift=0):
        year = date.fromisoformat(cutoff).year
        cache_key = (self.source_identity, crop, year, soil, temp_shift, gdd_shift,
                     tuple((y,self.weather_identity(rows)) for y,rows in sorted(weather.items()) if y < year))
        if cache_key in self._horizon_cache:
            return dict(copy.deepcopy(self._horizon_cache[cache_key]), knowledge_cutoff=cutoff)
        years = sorted((y for y in weather if y < year))
        if not years:
            raise ValueError('NO_PRIOR_WEATHER')
        newest = years[-1]
        if year - newest > self.K['max_climate_age_years']:
            raise ValueError('CLIMATE_TOO_OLD')
        ws = {}
        rejected = {}
        for y in years:
            try:
                ws[y] = self.year_window(crop, weather[y], soil, temp_shift, gdd_shift)
            except ValueError as e:
                rejected[y] = str(e)
        candidates = []
        missing = [y for y in range(newest - 2, newest + 1) if y not in ws]
        if missing:
            # Preserve the actual model-window rejection when all missing
            # windows have that same known cause. Missing data still retains
            # the original coverage error; no year is skipped or substituted.
            reasons = {rejected.get(y) for y in missing}
            if len(reasons) == 1 and None not in reasons:
                raise ValueError(next(iter(reasons)))
            raise ValueError('NO_THREE_CONSECUTIVE_COMPLETE_YEARS')
        h3 = self.med_bounds([ws[y] for y in range(newest - 2, newest + 1)])
        for n in self.K['horizon_candidates']:
            yy = list(range(newest - n + 1, newest + 1))
            if not all((y in ws for y in yy)):
                continue
            full = [ws[y] for y in yy]
            h = self.med_bounds(full)
            noise = max((abs(h[j] - self.med_bounds([ws[y] for y in yy if y != drop])[j]) for drop in yy for j in range(4)))
            drift = max((abs(h[j] - h3[j]) for j in range(4)))
            candidates.append({'n': n, 'years': yy, 'bounds_raw': h, 'noise': noise, 'drift': drift, 'passes': noise <= self.K['horizon_loo_days'] and drift <= self.K['horizon_drift_days']})
        passing = [c for c in candidates if c['passes']]
        if passing:
            chosen = max(passing, key=lambda c: c['n'])
            state = 'RECENT_CONTEXT_LOW'
        else:
            chosen = next((c for c in candidates if c['n'] == self.K['horizon_fallback_years']), next((c for c in candidates if c['n'] == 3)))
            state = 'UNSTABLE_LOW'
        result = {'state': state, 'n': chosen['n'], 'years': chosen['years'], 'bounds': self.med_bounds([ws[y] for y in chosen['years']], True), 'candidates': candidates, 'weather_age_years': year - newest, 'knowledge_cutoff': cutoff, 'rejected_years': rejected, 'soil_scenario': soil, 'temp_shift_C': temp_shift, 'gdd_shift': gdd_shift}
        if len(self._horizon_cache) >= 5000:
            self._horizon_cache.pop(next(iter(self._horizon_cache)))
        self._horizon_cache[cache_key] = result
        return copy.deepcopy(result)

    def classify(self, crop, A, bounds, calendar_rule=False):
        if A is None:
            return {'state': 'NO_FACTUAL_DATE', 'penalty': None}
        d = date.fromisoformat(A)
        p = self.P[crop]
        if crop == 'SOY' and calendar_rule:
            if not self.soy_calendar_ceiling_enabled:
                raise ValueError('SOY_CALENDAR_CEILING_NOT_BOUND')
            ceiling = date(d.year, 5, 10)
            if d > ceiling:
                b = self.actual_day(bounds[3], d.year)
                return {'state': 'LATE', 'penalty': True, 'side': 'late',
                        'distance_days': (d - min(b, ceiling)).days,
                        'numeric_domain_covered': d.strftime('%m-%d') <= p['calendar_end']}
        if not p['calendar_start'] <= d.strftime('%m-%d') <= p['calendar_end']:
            return {'state': 'DOMAIN_NOT_COVERED', 'penalty': None}
        a, c, ce, b = [self.actual_day(v, d.year) for v in bounds]
        if d < a:
            return {'state': 'EARLY', 'penalty': True, 'side': 'early', 'distance_days': (a - d).days}
        if d > b:
            return {'state': 'LATE', 'penalty': True, 'side': 'late', 'distance_days': (d - b).days}
        return {'state': 'CORE' if c <= d <= ce else 'ACCEPTABLE', 'penalty': False, 'side': 'inside', 'distance_days': 0}

    def assessed_bounds(self, crop, bounds, year):
        """Dates that can be shown as an admitted retrospective window."""
        dates = [self.actual_day(v, year) for v in bounds]
        if crop != 'SOY':
            return dates
        if not self.soy_calendar_ceiling_enabled:
            raise ValueError('SOY_CALENDAR_CEILING_NOT_BOUND')
        ceiling = date(year, 5, 10)
        if dates[1] > ceiling:
            # There is no weather-qualified core before the calendar limit.
            return None
        return [dates[0], dates[1], min(dates[2], ceiling), min(dates[3], ceiling)]

    def admitted_boundary(self, crop, side, bounds, year):
        """Nearest admissible reference for an observed sowing date."""
        a, _, _, b = [self.actual_day(v, year) for v in bounds]
        if crop == 'SOY':
            if not self.soy_calendar_ceiling_enabled:
                raise ValueError('SOY_CALENDAR_CEILING_NOT_BOUND')
            ceiling = date(year, 5, 10)
            if a > ceiling:
                raise ValueError('NO_ADMITTED_SOY_DATE_BEFORE_CALENDAR_CEILING')
            b = min(b, ceiling)
        return (a if side == 'early' else b).isoformat()

    def L(self, crop, side, d, severity='central'):
        if not self.finite(d) or d < 0:
            raise ValueError('OUT_OF_EXPERT_DOMAIN')
        if d > self.K['response_max_days']:
            if not self.boundary_penalty_enabled:
                raise ValueError('OUT_OF_EXPERT_DOMAIN')
            d = self.K['response_max_days']
            self.boundary_penalty_calls += 1
        if side == 'inside':
            return 0.0
        nodes = [0.0] + self.P[crop][side]
        step = self.K['knot_step_days']
        i = min(int(d // step), len(nodes) - 2)
        x0 = step * i
        val = nodes[i] + (nodes[i + 1] - nodes[i]) * (d - x0) / step
        return val * {'low': self.K['loss_low_multiplier'], 'central': 1.0, 'high': self.K['loss_high_multiplier']}[severity]

    def q(self, crop, A, bounds, severity='central', calendar_rule=False):
        c = self.classify(crop, A, bounds, calendar_rule=calendar_rule)
        if c.get('numeric_domain_covered') is False:
            raise ValueError('DOMAIN_NOT_COVERED')
        if c['state'] in ('NO_FACTUAL_DATE', 'DOMAIN_NOT_COVERED'):
            raise ValueError(c['state'])
        return 1 - self.L(crop, c['side'], c['distance_days'], severity)

    def S_relative(self, y, qa, qb):
        if not self.finite(y) or y <= 0:
            raise ValueError('ZERO_OR_INVALID_Y_FOR_RATIO')
        if not self.finite(qa) or qa <= 0 or (not self.finite(qb)) or (qb < 0):
            raise ValueError('INVALID_RESPONSE')
        return y * (1 - qb / qa)

    def S_absolute(self, a_minus_b):
        if not self.finite(a_minus_b):
            raise ValueError('INVALID_ABSOLUTE_CONTRAST')
        return a_minus_b

    def rain_flag(self, rmap, d, soil, crop):
        n = self.SOIL[soil]['rain_days']
        vals = [rmap.get(d - timedelta(days=k), {}).get('rain') for k in range(1, n + 1)]
        if not all((self.finite(x) and x >= 0 for x in vals)):
            return 'UNKNOWN'
        total = sum(vals)
        if total < 10 and (soil == 'LIGHT' or crop == 'RAPE_W'):
            return 'DRY'
        if total >= 40 and soil in ('MEDIUM', 'HEAVY'):
            return 'WET'
        return 'CLEAR'

    def baseline_date(self, crop, year, history, bounds, cutoff=None):
        cutoff = cutoff or f'{year}-01-01'
        valid = [r for r in history if r['crop'] == crop and r.get('completed', False) and (r['sowing_year'] < year) and (r['sowing_year'] >= year - self.K['pi0_history_years']) and r.get('sowing_date') and (r.get('available_at', '9999') < cutoff)]
        field = [r for r in valid if r.get('target_field', False)]
        peers = [r for r in valid if r.get('context_compatible')]

        def med_annual(v):
            yy = sorted(set((r['sowing_year'] for r in v)))
            return statistics.median((statistics.median((self.coord(date.fromisoformat(r['sowing_date'])) for r in v if r['sowing_year'] == y)) for y in yy))
        if len(set((r['sowing_year'] for r in field))) >= self.K['pi0_field_min_years']:
            dd = med_annual(field)
            origin = 'FIELD_MEDIAN'
        elif len(set((r['field_id'] for r in peers))) >= self.K['pi0_peer_min_fields'] and len(set((r['sowing_year'] for r in peers))) >= self.K['pi0_peer_min_years']:
            dd = med_annual(peers)
            origin = 'PEER_MEDIAN'
        elif field:
            latest = max(field, key=lambda r: r['sowing_date'])
            dd = self.coord(date.fromisoformat(latest['sowing_date']))
            origin = 'REPEAT_LAST_SCENARIO'
        else:
            dd = (bounds[1] + bounds[2]) / 2
            origin = 'CLIMATE_MIDPOINT_SCENARIO'
        return (self.actual_day(math.floor(dd + 0.5), year), origin)

    def policies(self, crop, rows, training_bounds, history, soil='UNKNOWN', available_from=None, baseline_override=None, temp_shift=0, calendar_rule=False):
        if crop == 'SOY' and calendar_rule and not self.soy_calendar_ceiling_enabled:
            raise ValueError('SOY_CALENDAR_CEILING_NOT_BOUND')
        p = self.P[crop]
        r = self.rows_by_date(rows)
        year = min(r).year
        if baseline_override is None:
            d0, origin = self.baseline_date(crop, year, history, training_bounds)
        else:
            md, origin = baseline_override
            d0 = date.fromisoformat(f'{year}-{md}')
        available = date.fromisoformat(available_from) if available_from else date(year, 1, 1)
        d0 = max(d0, available)
        start = max(self.actual_day(math.ceil((training_bounds[1] + training_bounds[2]) / 2) - self.K['pi1_target_advance_days'], year), available, self.crop_date(year, p['calendar_start']))
        end = date.fromisoformat(f"{year}-{p['calendar_end']}")
        policy_end = min(end, date(year, 5, 10)) if crop == 'SOY' and calendar_rule else end
        thermal_start = None
        chosen = None
        flags = []
        for d in self.dayrange(start, policy_end):
            if p['winter']:
                ok = self.actual_day(training_bounds[1], year) <= d <= self.actual_day(training_bounds[2], year)
                fallback_ok = self.actual_day(training_bounds[0], year) <= d <= self.actual_day(training_bounds[3], year)
            else:
                ok = self.thermal_run(r, d, p['tcore'], soil, temp_shift)
                fallback_ok = self.thermal_run(r, d, p['tacc'], soil, temp_shift)
            planned_core_end = self.actual_day(training_bounds[2], year)
            if thermal_start is None and (ok or (d >= planned_core_end and fallback_ok)):
                thermal_start = d
            if thermal_start is not None:
                rf = self.rain_flag(r, d, soil, crop)
                flags.append([d.isoformat(), rf])
                if fallback_ok and (rf in ('CLEAR', 'UNKNOWN') or (d - thermal_start).days >= self.K['pi1_max_rain_wait_days']):
                    chosen = d
                    break
        cold_risk_day = False
        if chosen is None and crop == 'SOY' and calendar_rule and self.soy_tech_window and policy_end >= available:
            # DEC-054: погода не виводить сівбу сої за технологічне вікно.
            # Сприятливого дня до межі немає — політика сіє в останній день
            # вікна, а холодний ризик позначено, не приховано.
            # Аудит 22.10 (F08): резервний день не раніше доступності ресурсу;
            # ресурс доступний лише після межі вікна — допустимого дня немає.
            chosen = policy_end
            cold_risk_day = True
        if chosen is None:
            raise ValueError('POLICY_NO_FEASIBLE_DAY_BEFORE_SOY_CEILING'
                             if crop == 'SOY' and calendar_rule else 'POLICY_NO_FEASIBLE_DAY')
        if d0 > end:
            raise ValueError('BASELINE_NO_FEASIBLE_DAY')
        return {'pi0_date': d0.isoformat(), 'pi1_date': chosen.isoformat(), 'pi0_origin': origin, 'availability_assumed': available_from is None, 'rain_trace': flags, 'decision_reads_end_at_previous_day': True,
                'soy_cold_risk_policy_day': cold_risk_day}

    def BF(self, rows, crop, cutoff, exclude_event, field_id):
        cy = date.fromisoformat(cutoff).year
        v = [r for r in rows if r['crop'] == crop and r.get('completed') and (r['event_id'] != exclude_event) and (cy - self.K['bf_history_years'] <= r['harvest_year'] <= cy) and (r.get('available_at', '9999') < cutoff) and self.finite(r.get('yield_t_ha')) and (r['yield_t_ha'] >= 0)]
        field = [r for r in v if r['field_id'] == field_id]
        if len(set((r['harvest_year'] for r in field))) >= self.K['bf_field_min_years']:
            v = field
            origin = 'FIELD_HISTORY_SCALE'
            margin = self.K['bf_field_envelope_fraction']
        else:
            peer = [r for r in v if r.get('context_compatible', False)]

            def enough(z):
                return len(z) >= self.K['bf_peer_min_rows'] and len(set((r['field_id'] for r in z))) >= self.K['bf_peer_min_fields'] and (len(set((r['harvest_year'] for r in z))) >= self.K['bf_peer_min_years'])
            if enough(peer):
                v = peer
                origin = 'MATCHED_FARM_CROP_SCALE'
                margin = self.K['bf_peer_envelope_fraction']
            elif enough(v):
                origin = 'GENERIC_FARM_CROP_SCALE'
                margin = self.K['bf_generic_peer_envelope_fraction']
            else:
                raise ValueError('NO_INDEPENDENT_BF_SCALE')
        annual = [statistics.median((r['yield_t_ha'] for r in v if r['harvest_year'] == yy)) for yy in sorted(set((r['harvest_year'] for r in v)))]
        m = statistics.median(annual)
        if m <= 0:
            raise ValueError('NONPOSITIVE_BF_SCALE')
        return {'central': m, 'min': min(self.quantile(annual, 0.25), (1 - margin) * m), 'max': max(self.quantile(annual, 0.75), (1 + margin) * m), 'origin': origin, 'event_ids': [r['event_id'] for r in v], 'target_excluded': exclude_event not in [r['event_id'] for r in v], 'is_forecast': False, 'is_q1_scale_proxy': True}

    def future_replay(self, crop, weather, eval_years, history, bf, soil='UNKNOWN', train_cutoff=None, mode='ROLLING_VALIDATION', temp_shift=0, gdd_shift=0, field_id=None, exclude_event=None, calendar_rule=False):
        if len(set(eval_years)) != len(eval_years) or len(eval_years) < self.K['min_complete_weather_years']:
            raise ValueError('INSUFFICIENT_INDEPENDENT_SCENARIO_YEARS')
        if mode == 'ROLLING_VALIDATION' and (field_id is None or exclude_event is None):
            raise ValueError('ROLLING_VALIDATION_REQUIRES_YEAR_SPECIFIC_BASES')
        rows = []
        for year in eval_years:
            cutoff = train_cutoff or f'{year}-01-01'
            if mode not in ('ROLLING_VALIDATION', 'CURRENT_POLICY_SCENARIO'):
                raise ValueError('INVALID_F_MODE')
            if mode == 'ROLLING_VALIDATION' and date.fromisoformat(cutoff).year > year:
                raise ValueError('TRAINING_CUTOFF_AFTER_TEST_START')
            hh = self.horizon(crop, weather, cutoff, soil, temp_shift, gdd_shift)
            hist = [r for r in history if r.get('available_at', '9999') < cutoff]
            year_bf = (self.BF(hist, crop, cutoff, exclude_event, field_id)
                       if mode == 'ROLLING_VALIDATION' else bf)
            override = None
            if mode == 'CURRENT_POLICY_SCENARIO':
                current_year = date.fromisoformat(cutoff).year + 1
                bd, bo = self.baseline_date(crop, current_year, hist, hh['bounds'], cutoff)
                override = (bd.strftime('%m-%d'), bo)
            po = self.policies(crop, weather[year], hh['bounds'], hist, soil, baseline_override=override, temp_shift=temp_shift, calendar_rule=calendar_rule)
            actual = self.year_window(crop, weather[year], soil, temp_shift, gdd_shift)
            vals = {}
            for sev in ('low', 'central', 'high'):
                q0 = self.q(crop, po['pi0_date'], actual['bounds'], sev, calendar_rule=calendar_rule)
                q1 = self.q(crop, po['pi1_date'], actual['bounds'], sev, calendar_rule=calendar_rule)
                vals[sev] = {'q0': q0, 'q1': q1, 'delta_q': q1 - q0}
            rows.append({'year': year, 'training_years': hh['years'], 'training_bounds': hh['bounds'], 'outcome_bounds': actual['bounds'], **po, 'profiles': vals, 'BF': year_bf})
        return self.aggregate_future(rows, bf, mode)

    def aggregate_future(self, rows, bf, mode):
        """Aggregate complete, already validated paired policy scenarios."""
        if not rows:
            raise ValueError('NO_SCENARIOS')
        dq = {sev: statistics.mean((r['profiles'][sev]['delta_q'] for r in rows)) for sev in ('low', 'central', 'high')}
        allv = [statistics.mean(r['profiles'][sev]['delta_q'] * r['BF'][b] for r in rows)
                for sev in dq for b in ('min', 'central', 'max')]
        central = statistics.mean(r['profiles']['central']['delta_q'] * r['BF']['central'] for r in rows)
        return {'F': central, 'F_min': min(allv), 'F_max': max(allv), 'delta_q': dq, 'rows': rows, 'weights': [1 / len(rows)] * len(rows), 'BF': bf if mode == 'CURRENT_POLICY_SCENARIO' else None, 'state': 'EXPERT_SCENARIO', 'mode': mode, 'is_independent_policy_validation': mode == 'ROLLING_VALIDATION', 'is_forecast': False, 'all_years_included': True}

    def local_ratio_result(self, yobs, armA, armB, critical_unknown_count=0):
        if not self.finite(yobs) or yobs <= 0:
            raise ValueError('ZERO_OR_INVALID_Y_FOR_RATIO')
        if critical_unknown_count > self.K['local_missing_critical_max']:
            raise ValueError('LOCAL_CRITICAL_UNKNOWNS')
        if len(armA) < self.K['local_min_fields_per_arm'] or len(armB) < self.K['local_min_fields_per_arm']:
            raise ValueError('INSUFFICIENT_INDEPENDENT_PEERS')
        ids = [r['field_id'] for r in armA + armB]
        if len(set(ids)) != len(ids):
            raise ValueError('NONINDEPENDENT_PEERS')

        def ratio(a, b):
            ma = statistics.median((x['yield_t_ha'] for x in a))
            mb = statistics.median((x['yield_t_ha'] for x in b))
            if ma <= 0 or mb <= 0:
                raise ValueError('INVALID_ARM_YIELD')
            return mb / ma
        R = ratio(armA, armB)
        rr = [ratio([r for r in armA if r['field_id'] != fid], [r for r in armB if r['field_id'] != fid]) for fid in ids]
        if max(rr) - min(rr) > self.K['local_max_loo_ratio_spread']:
            raise ValueError('LOCAL_LOO_UNSTABLE')
        if not self.K['local_ratio_min'] <= R <= self.K['local_ratio_max']:
            raise ValueError('LOCAL_MODEL_MISMATCH')
        u = self.K['local_one_missing_margin'] if critical_unknown_count else self.K['local_ratio_residual_margin']
        lo = min(rr + [R]) * (1 - u)
        hi = max(rr + [R]) * (1 + u)
        return {'R': R, 'S': yobs * (1 - R), 'S_min': yobs * (1 - hi), 'S_max': yobs * (1 - lo), 'origin': 'CONDITIONAL_LOCAL_MODEL', 'parent': 'ASSOCIATION_ONLY', 'strength': 'LOW', 'residual_margin': u, 'loo_ratios': rr}

    def days(self, a, b):
        while a <= b:
            yield a
            a += timedelta(days=1)

    def mapped(self, rows):
        out = {}
        for r in rows:
            d = date.fromisoformat(r['date'])
            if d in out:
                raise ValueError('DUPLICATE_DAY')
            out[d] = r
        return out

    def field_temp(self, row, soil='MEDIUM'):
        if row is None:
            return None
        if self.finite(row.get('soil_measured')):
            return float(row['soil_measured'])
        if self.finite(row.get('soil_modelled')):
            return float(row['soil_modelled'])
        t = self.mean_temp(row)
        if not self.finite(t):
            return None
        return t - self.CFG['soil_profiles'][soil]['air_offset_C'] + self.temp_shift

    def mean_temp(self, row):
        if row is None:
            return None
        t = row.get('tmean')
        if self.finite(t):
            return float(t)
        t0, t1 = (row.get('tmin'), row.get('tmax'))
        if self.finite(t0) and self.finite(t1) and (t0 <= t1):
            return (t0 + t1) / 2
        return None

    def crop_date(self, year, md):
        return date.fromisoformat(f'{year}-{md}')

    def spring_asof(self, rows, crop, d, arm='accept', soil='MEDIUM'):
        """Only uses days strictly before d. Output applies to thermal gate, not J alone."""
        p = self.P[crop]
        assert not p['winter']
        r = self.mapped(rows) if not isinstance(rows, dict) else rows
        thr = float(p['tacc'] if arm == 'accept' else p['tcore'])
        n = int(self.G01['lookback_days'])
        need = [d - timedelta(days=i) for i in range(n, 0, -1)]
        temps = [self.field_temp(r.get(z), soil) for z in need]
        if any((x is None for x in temps)):
            return {'state': 'G01_CRITICAL_TEMPERATURE_GAP', 'as_of_date': d.isoformat(), 'missing_dates': [x.isoformat() for x, t in zip(need, temps) if t is None]}
        warm = [x >= thr for x in temps]
        count = sum(warm)
        if count >= self.G01['minimum_warm_days'] and all(warm[-self.G01['last_consecutive_days']:]):
            state = 'G01_PERSISTENT_AS_OF'
        elif all(warm[-self.G01['last_consecutive_days']:]):
            state = 'G01_SHORT_WARM_PULSE_UNCONFIRMED'
        else:
            state = 'G01_NOT_PERSISTENT_AS_OF'
        return {'state': state, 'as_of_date': d.isoformat(), 'crop': crop, 'arm': arm, 'threshold_C': thr, 'warm_days': count, 'lookback_days': n, 'used_latest_day': (d - timedelta(days=1)).isoformat(), 'future_days_read': 0}

    def historical_spring_anchor(self, rows, crop, arm='accept', soil='MEDIUM'):
        """Uses complete historical weather for calibration/outcome ONLY."""
        r = self.mapped(rows) if not isinstance(rows, dict) else rows
        p = self.P[crop]
        assert not p['winter']
        yr = min(r).year
        start, end = (self.crop_date(yr, p['calendar_start']), self.crop_date(yr, p['calendar_end']))
        for d in self.days(start - timedelta(days=self.G01['lookback_days']), end + timedelta(days=self.G01['relapse_horizon_days'])):
            if self.field_temp(r.get(d), soil) is None:
                return {'state': 'G01_YEAR_CRITICAL_TEMPERATURE_INCOMPLETE', 'missing_date': d.isoformat(), 'crop': crop, 'arm': arm}
        threshold = p['tacc'] if arm == 'accept' else p['tcore']
        candidates = []
        for d in self.days(start, end):
            prev = self.spring_asof(r, crop, d, arm, soil)
            if prev['state'] != 'G01_PERSISTENT_AS_OF':
                continue
            cold = []
            for z in self.days(d, d + timedelta(days=self.G01['relapse_horizon_days'] - 1)):
                x = self.field_temp(r.get(z), soil)
                cold.append(x <= threshold - self.G01['relapse_margin_C'])
            hard_run = 0
            relapsed = False
            for c in cold:
                hard_run = hard_run + 1 if c else 0
                if hard_run >= self.G01['relapse_consecutive_days']:
                    relapsed = True
                    break
            if relapsed:
                candidates.append(d.isoformat())
                continue
            return {'state': 'G01_HISTORICAL_ANCHOR_QUALIFIED', 'anchor': d.isoformat(), 'rejected_candidates': candidates, 'crop': crop, 'arm': arm, 'retro_used_future_to_test_anchor': True}
        return {'state': 'G01_NO_PERSISTENT_SPRING_ONSET', 'crop': crop, 'arm': arm, 'rejected_candidates': candidates}

    def historical_spring_window(self, rows, crop, soil='MEDIUM'):
        p = self.P[crop]
        assert not p['winter']
        a = self.historical_spring_anchor(rows, crop, 'accept', soil)
        c = self.historical_spring_anchor(rows, crop, 'core', soil)
        if a['state'] != 'G01_HISTORICAL_ANCHOR_QUALIFIED' or c['state'] != 'G01_HISTORICAL_ANCHOR_QUALIFIED':
            return {'state': 'G01_NO_COMPLETE_WINDOW', 'a_state': a, 'c_state': c}
        aa, cc = (date.fromisoformat(a['anchor']), date.fromisoformat(c['anchor']))
        ce = cc + timedelta(days=p['span'] - 1)
        b = ce + timedelta(days=p['tail'])
        if not aa <= cc <= ce <= b:
            return {'state': 'G01_BAD_WINDOW_ORDER'}
        if aa == self.crop_date(aa.year, p['calendar_start']) or b >= self.crop_date(aa.year, p['calendar_end']):
            return {'state': 'G01_WINDOW_CENSORED_BY_DOMAIN'}
        return {'state': 'WINDOW_OK', 'crop': crop, 'a': aa.isoformat(), 'c': cc.isoformat(), 'core_end': ce.isoformat(), 'b': b.isoformat(), 'reject_a': a['rejected_candidates'], 'reject_c': c['rejected_candidates']}

    def autumn_asof(self, rows, d):
        """Only observed days < d. Neither terminality nor future GDD is claimed."""
        r = self.mapped(rows) if not isinstance(rows, dict) else rows
        yr = d.year
        for z in self.days(date(yr, 9, 7), d - timedelta(days=1)):
            if self.mean_temp(r.get(z)) is None:
                return {'state': 'G02_CRITICAL_TEMPERATURE_GAP_AS_OF', 'missing_date': z.isoformat(), 'as_of_date': d.isoformat()}
        first = date(yr, 9, 7)
        finish = d - timedelta(days=self.G02['cold_consecutive_days'])
        if finish >= first:
            for z in self.days(first, finish):
                if all((self.mean_temp(r[z + timedelta(days=k)]) < self.G02['cold_threshold_C'] for k in range(self.G02['cold_consecutive_days']))):
                    return {'state': 'G02_COLD_RUN_OBSERVED_TERMINALITY_UNKNOWN_AS_OF', 'first_candidate': z.isoformat(), 'as_of_date': d.isoformat(), 'future_days_read': 0}
        return {'state': 'G02_NO_COLD_RUN_AS_OF', 'as_of_date': d.isoformat(), 'future_days_read': 0}

    def historical_autumn_stop(self, rows, crop):
        p = self.P[crop]
        assert p['winter']
        r = self.mapped(rows) if not isinstance(rows, dict) else rows
        yr = min(r).year
        for d in self.days(self.crop_date(yr, p['calendar_start']), date(yr, 12, 31)):
            if self.mean_temp(r.get(d)) is None:
                return {'state': 'G02_YEAR_CRITICAL_TEMPERATURE_INCOMPLETE', 'missing_date': d.isoformat(), 'crop': crop}
        rejected = []
        late = []
        n = int(self.G02['cold_consecutive_days'])
        for d in self.days(date(yr, 9, 7), date(yr, 12, 31) - timedelta(days=n - 1)):
            if not all((self.mean_temp(r[d + timedelta(days=i)]) < self.G02['cold_threshold_C'] for i in range(n))):
                continue
            after = d + timedelta(days=n)
            recovered = None
            for z in self.days(after, date(yr, 12, 31) - timedelta(days=self.G02['recovery_consecutive_days'] - 1)):
                if all((self.mean_temp(r[z + timedelta(days=i)]) >= self.G02['recovery_threshold_C'] for i in range(self.G02['recovery_consecutive_days']))):
                    recovered = z
                    break
            if recovered:
                rejected.append({'cold_start': d.isoformat(), 'recovery_start': recovered.isoformat()})
                continue
            future_days = (date(yr, 12, 31) - after).days + 1
            if future_days < self.G02['minimum_tail_days_to_verify']:
                late.append(d.isoformat())
                continue
            return {'state': 'G02_TERMINAL_STOP_QUALIFIED', 'stop': d.isoformat(), 'crop': crop, 'rejected_temporary': rejected, 'late_unverified': late, 'retrospective_only': True}
        return {'state': 'G02_TERMINAL_STOP_UNCERTAIN' if late else 'G02_NO_TERMINAL_AUTUMN_STOP', 'crop': crop, 'rejected_temporary': rejected, 'late_unverified': late}

    def historical_winter_window(self, rows, crop):
        p = self.P[crop]
        assert p['winter']
        r = self.mapped(rows) if not isinstance(rows, dict) else rows
        st = self.historical_autumn_stop(r, crop)
        if st['state'] != 'G02_TERMINAL_STOP_QUALIFIED':
            return {'state': st['state'], 'stop_info': st}
        stop = date.fromisoformat(st['stop'])
        y = stop.year
        fromd = self.crop_date(y, p['calendar_start'])
        tod = self.crop_date(y, p['calendar_end'])
        accu = []
        cores = []
        for d in self.days(fromd, tod):
            rem = sum((max(self.mean_temp(r[z]) - p['base'], 0.0) for z in self.days(d, stop - timedelta(days=1)))) if d < stop else 0.0
            if p['gmin'] <= rem <= p['gmax']:
                accu.append(d)
            if p['gcorelo'] <= rem <= p['gcorehi']:
                cores.append(d)
        if not accu or not cores:
            return {'state': 'G02_NO_THERMAL_WINDOW', 'stop_info': st}
        if accu[0] == fromd or accu[-1] == tod:
            return {'state': 'G02_WINDOW_CENSORED_BY_DOMAIN', 'stop_info': st}
        return {'state': 'WINDOW_OK', 'crop': crop, 'a': accu[0].isoformat(), 'c': cores[0].isoformat(), 'core_end': cores[-1].isoformat(), 'b': accu[-1].isoformat(), 'stop': st['stop'], 'rejected_temporary': st['rejected_temporary']}
