"""DEC-041: conditional transfer of an admissible own rate contrast.

Source selection lives with the existing rate matcher. This calculation uses
only an independent own-crop median and explicit future conditions, never YA.
"""
from copy import deepcopy
from datetime import date
from .генотип_майбутнє import number
from app.core import кухня_сівби as КС

# Numbers come from the kitchen «як є в коді» (Р5-3, commit (а) of К.5): `кухня_сівби`, ЯЄ-СІВ-061, ЯЄ-СІВ-062.
MIN_RECORDS = КС.значення('ЯЄ-СІВ-061')       # own rate comparison: at least 4 records
MIN_RECORDS_PER_ARM = КС.значення('ЯЄ-СІВ-062')  # … and at least 2 in each arm

METHOD = 'OWN_RATE_CONDITIONAL_TRANSFER_V1'
ESTIMATED = 'INTERNAL_RATE_FUTURE_CONDITIONAL_ESTIMATED'


def evaluate(target, context, evidence):
    target, context, evidence = target or {}, context or {}, evidence or {}
    matrix = context.get('owner_matrix_v2') or {}
    baseline = deepcopy(matrix.get('future_yield_baseline') or {})
    climate = deepcopy((matrix.get('phase_weather') or {}).get('future') or {})
    year = target.get('season')
    source_year = evidence.get('source_season')
    records = deepcopy(evidence.get('comparison_records') or [])
    out = dict(method_id=METHOD, owner_approval='DEC-041/2026-10-15',
               state='INTERNAL_RATE_FUTURE_NO_COMPARISON', signed_t_ha=None,
               signed_conditional_delta_y=None, signed_uah_per_ha=None,
               positive_prospective_gross_uah_per_ha=None,
               positive_prospective_gross_opportunity_t_ha=None,
               possible_negative_signed_downside_t_ha=None,
               evidence_class='LOCAL_OBSERVATIONAL_ASSOCIATION',
               evidence_strength='LOW', is_conditional_scenario=True,
               is_a_proven_predictive_model=False, is_observational_not_causal=True,
               exploratory_local_association_not_a_response_model=True,
               is_a_source_qualified_response_model=False,
               no_target_rate_is_named=True, empty_is_not_zero=True,
               future_yield_baseline=baseline, future_conditions=climate,
               source_season=source_year, comparison_records=records,
               source_missing_code=evidence.get('why'),
               searched_source_seasons=deepcopy(evidence.get('searched_source_seasons', [])),
               source_selection_rule='LATEST_ADMISSIBLE_COMPLETED_COHORT_NOT_MAXIMUM_GAIN',
               time_meaning=f'умовний наступний сезон після сезону {year}',
               climatic_risk=deepcopy(context.get('forward_precipitation_risk')),
               climatic_risk_is_a_past_frequency_not_a_forecast=True,
               money_withheld_because='Власне порівняння норм перенесено умовно; грошова оцінка цього внутрішнього сценарію не погоджена.',
               assumptions=[
                   'Спостережну різницю між групами норм умовно переносимо на майбутні умови; причинність і точність прогнозу не встановлені.',
                   'Основа — медіана завершеної історії цієї культури на цьому полі станом на вибраний сезон.',
                   'Група альтернативних норм є порівнянням, а не призначенням точної норми.'],
               summable_with_any_other_stream=False, is_a_p2_booking=False)

    def absent(state, why):
        return dict(out, state=state, why=why, why_absent=why,
                    what_would_be_needed=why)

    if evidence.get('status') != 'ESTIMATED':
        reasons = {
            'SEEDING_RATE_NOT_RECORDED':'Норму висіву не записано.',
            'RATE_RESPONSE_INSUFFICIENT_MATCHED_PEER_ARMS':'Бракує зіставних полів у двох групах норм.',
            'RATE_RESPONSE_CONFOUNDED_BY_NONOVERLAPPING_N':'Групи норм відрізняються також азотним живленням; відокремити ефект норми не можна.',
            'TARGET_N_OUTSIDE_COMPARABLE_PEER_SUPPORT':'Записаний азотний фон цього поля поза умовами порівняних груп.',
            'RATE_COMPARATOR_HAS_NO_VALID_YIELD_BASELINE':'У групі записаної норми немає додатної врожайності для обчислення співвідношення.',
        }
        return absent('INTERNAL_RATE_FUTURE_NO_COMPARISON',
                      'Немає придатного власного порівняння норм у завершеному сезоні. ' + reasons.get(evidence.get('why'), 'Наявні записи не проходять перевірку зіставності норм і умов.'))
    ratio = evidence.get('ratio_alternative_over_recorded')
    valid = (isinstance(year, int) and not isinstance(year, bool)
             and isinstance(source_year, int) and not isinstance(source_year, bool)
             and source_year <= year and number(ratio) and ratio >= 0
             and evidence.get('agroclimatic_soil_support', {}).get('supports_transfer') is True
             and evidence.get('target_field_excluded_from_all_source_years') is True
             and len(records) >= MIN_RECORDS
             and len({(r.get('field'), r.get('season')) for r in records}) == len(records)
             and all(sum(r.get('arm') == a for r in records) >= MIN_RECORDS_PER_ARM
                     for a in ('recorded', 'alternative'))
             and all(r.get('field') and r['field'] != target.get('field')
                     and r.get('crop') == target.get('crop') and r.get('season') == source_year
                     and r.get('arm') in ('recorded', 'alternative')
                     and number(r.get('yield_c_ha')) and r['yield_c_ha'] >= 0 for r in records))
    if not valid:
        return absent('INTERNAL_RATE_FUTURE_EVIDENCE_INVALID', 'Порівняння норм не має придатних вихідних записів і підтвердження зіставності.')
    base, seasons = baseline.get('yield_t_ha'), baseline.get('source_seasons') or []
    if not (number(base) and base >= 0 and seasons
            and baseline.get('state') == 'OWNER_APPROVED_CONDITIONAL_MEDIAN'
            and baseline.get('is_y4_reference') is False and baseline.get('is_a_forecast') is False
            and baseline.get('as_of_completed_season') == year
            and all(isinstance(s, int) and not isinstance(s, bool) and s <= year for s in seasons)):
        return absent('INTERNAL_RATE_FUTURE_BASELINE_UNAVAILABLE', 'Немає окремої придатної основи врожайності цієї культури на цьому полі; минулий факт замість неї не підставляється.')
    try:
        sowing = date.fromisoformat(str(context.get('recorded_sowing_date')))
    except (ValueError, TypeError):
        sowing = None
    periods = climate.get('candidate_periods') or []
    if not (matrix.get('future_context_kind') == 'EXPLICIT_MEDIAN_CLIMATE_SAME_RECORDED_PRACTICE_SCENARIO'
            and matrix.get('future_climate_is_not_an_observed_season') is True
            and climate.get('future_climate_is_not_an_observed_season') is True
            and climate.get('class') in ('Сухий', 'Типовий', 'Вологий')
            and (climate.get('phase') or {}).get('uses_future_actual_weather') is False
            and context.get('weather_point_id') and sowing and sowing.year <= year
            and periods and all(isinstance(p.get('last_year'), int) and not isinstance(p['last_year'], bool)
                                and p['last_year'] < year for p in periods)):
        return absent('INTERNAL_RATE_FUTURE_CONTEXT_UNAVAILABLE', 'Немає придатного окремого майбутнього погодного сценарію; фактичну погоду вибраного сезону за майбутню не видаємо.')
    delta = round(base * (ratio - 1), 6)
    if not number(delta) or not number(base * ratio):
        return absent('INTERNAL_RATE_FUTURE_EVIDENCE_INVALID', 'Розрахунок виходить за числові межі.')
    return dict(out, state=ESTIMATED, signed_t_ha=delta, signed_conditional_delta_y=delta,
                scenario_direction=('ALTERNATIVE_WOULD_GIVE_MORE' if delta > 0 else
                                    'ALTERNATIVE_WOULD_GIVE_LESS' if delta < 0 else 'NO_MATERIAL_DIFFERENCE'),
                ratio_alternative_over_recorded=ratio, baseline_yield_t_ha=base,
                alternative_scenario_yield_t_ha=round(base * ratio, 6),
                positive_prospective_gross_opportunity_t_ha=max(0, delta),
                possible_negative_signed_downside_t_ha=min(0, delta),
                comparison_context=f"Власне порівняння сезону {source_year}; майбутній погодний сценарій: {climate['class'].lower()}.",
                arithmetic=f'{base:g} × ({ratio:g} − 1) = {delta:g} т/га',
                why=None, why_absent=None, a_negative_scenario_was_not_clipped_to_zero=True,
                downside_is_not_a_past_loss=True, downside_must_not_be_shown_as_a_gain=True)


def as_scenario(reading, target):
    """Generic consumers read the same result; no second calculation."""
    from . import кількісно as Q
    r = deepcopy(reading)
    delta = r['signed_t_ha']
    r.update(action_id='action.adjust_seeding_rate', d1_component='SEEDING_DENSITY',
             is_d1_scenario=True, is_a_labelled_scenario=True,
             conditional_delta_y=delta, signed_conditional_delta_y=delta,
             unit='t/ha', horizon=r['time_meaning'],
             baseline={'crop': target.get('crop'), 'baseline_crop':target.get('crop'),
                       'indicator':'Медіана власних урожаїв культури',
                       'measured':r['future_yield_baseline'].get('yield_t_ha'), 'unit':'t/ha',
                       'baseline_yield_t_ha': r['future_yield_baseline'].get('yield_t_ha')},
             alternative={'component':'SEEDING_DENSITY', 'no_target_rate_named':True},
             status=Q.ЗАБЛОКОВАНО if delta is None else Q.ПОРАХОВАНО_НУЛЬ if delta == 0 else Q.ЛОКАЛЬНИЙ_СЦЕНАРІЙ,
             strength='LOW', evidence_level=Q.РІВЕНЬ_ДІАГНОЗ,
             evidence={'evidence_class':r['evidence_class'], 'source_season':r['source_season']},
             response_model=METHOD, risk=' '.join(r['assumptions']),
             applicability=r.get('comparison_context') or r.get('why'),
             valuation_eligible=False, preplanning_gross_uah_per_ha=None,
             is_a_historical_loss=False, additive_with_other_scenarios=False,
             blocked_reason=r['state'] if delta is None else None,
             blocking_component='SEEDING_DENSITY' if delta is None else None,
             canonical_reading_path='component_assessments.rate_bipolar_2x2.future.INTERNAL_FARM_EVIDENCE')
    return r
