"""Owner-approved conditional INTERNAL genotype scenario, 2026-10-14.

The observed ratio is evidence for a what-if assumption, not a fitted
forecast. Future tonnes use a separate, explicitly conditional own-field
baseline. No external effect, historical tonnes, price or Y4 enters here.
"""
from copy import deepcopy
from datetime import date
import math

METHOD = 'OWN_GENOTYPE_CONDITIONAL_TRANSFER_V1'
ESTIMATED = 'INTERNAL_FUTURE_CONDITIONAL_SCENARIO_ESTIMATED'


def number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def as_scenario(reading, target, *, climatic_risk=None):
    """Expose the same approved reading to generic consumers; do not recalculate it."""
    from app.core.напрями import кількісно as Q

    result = deepcopy(reading)
    delta = result['signed_t_ha']
    baseline = result['future_yield_baseline']
    result.update(
        action_id='action.select_hybrid', d1_component='GENOTYPE',
        is_d1_scenario=True, is_a_labelled_scenario=True,
        baseline={'crop': target.get('crop'),
                  'recorded_hybrid': result.get('comparison_a'),
                  'baseline_yield_t_ha': baseline.get('yield_t_ha'),
                  'scenario_baseline': result['comparison_basis']},
        alternative={'component': 'GENOTYPE',
                     'comparison_b': result.get('comparison_b'),
                     'ratio_alternative_over_recorded': result.get('ratio_alternative_over_recorded'),
                     'alternative_is_a_treatment_class_not_a_prescription': True,
                     'no_target_rate_named': True, 'no_named_hybrid_recommended': True},
        conditional_delta_y=delta, signed_conditional_delta_y=delta,
        positive_prospective_gross_opportunity_t_ha=None if delta is None else max(0, delta),
        possible_negative_signed_downside_t_ha=None if delta is None else min(0, delta),
        unit='t/ha', horizon=result['time_meaning'],
        status=(Q.ЗАБЛОКОВАНО if delta is None else
                Q.ПОРАХОВАНО_НУЛЬ if delta == 0 else Q.ЛОКАЛЬНИЙ_СЦЕНАРІЙ),
        strength=result['evidence_strength'], evidence_level=Q.РІВЕНЬ_ДІАГНОЗ,
        response_model=result['method_id'],
        evidence={'evidence_class': result['evidence_class'],
                  'source_season': result['source_season'],
                  'comparison_records': deepcopy(result['comparison_records'])},
        applicability=result.get('comparison_context') or result.get('why_absent'),
        uncertainty={'type': 'CONDITIONAL_ASSUMPTION_NOT_A_VALIDATED_FORECAST',
                     'why_no_range': 'Прогнозну точність власного порівняння не перевірено; інтервал не вигадуємо.'},
        risk=' '.join(result['assumptions']),
        climatic_risk=deepcopy(climatic_risk),
        climatic_risk_is_a_past_frequency_not_a_forecast=True,
        baseline_crop=target.get('crop'), baseline_season=target.get('season'),
        baseline_yield_available=(baseline.get('state') == 'OWNER_APPROVED_CONDITIONAL_MEDIAN'
                                  and number(baseline.get('yield_t_ha')) and baseline['yield_t_ha'] >= 0),
        baseline_yield_c_ha=(baseline['yield_t_ha'] * 10
                             if number(baseline.get('yield_t_ha')) else None),
        fabricated_yield_baseline_used=False,
        blocked_reason=result['state'] if delta is None else None,
        blocking_component='GENOTYPE' if delta is None else None,
        valuation_eligible=False, preplanning_gross_uah_per_ha=None,
        is_a_source_qualified_response_model=False,
        exploratory_local_association_not_a_response_model=True,
        promised_action_yield=False, is_a_historical_loss=False,
        is_historical_yield_recovery=False, is_recovered_historical_shortfall=False,
        is_a_confirmed_prescription=False, additive_with_other_scenarios=False,
        a_negative_scenario_was_not_clipped_to_zero=True,
        downside_is_not_a_past_loss=True, downside_must_not_be_shown_as_a_gain=True,
        scenario_direction=('NOT_ESTABLISHED' if delta is None else
                            'ALTERNATIVE_WOULD_GIVE_MORE' if delta > 0 else
                            'ALTERNATIVE_WOULD_GIVE_LESS' if delta < 0 else 'NO_MATERIAL_DIFFERENCE'),
        canonical_reading_path='component_assessments.genotype_bipolar_2x2.future.INTERNAL_FARM_EVIDENCE')
    return result


def evaluate(target, context, contrast):
    target, context, contrast = target or {}, context or {}, contrast or {}
    matrix = context.get('owner_matrix_v2') or {}
    baseline = deepcopy(matrix.get('future_yield_baseline') or {})
    climate = deepcopy((matrix.get('phase_weather') or {}).get('future') or {})
    year = target.get('season')
    source_year = contrast.get('source_season', year)
    source_records = deepcopy(contrast.get('comparison_records') or [])
    a = context.get('recorded_hybrid')
    alternatives = contrast.get('alternative_hybrids_pooled') or []
    result = {
        'state': 'INTERNAL_FUTURE_NO_COMPARISON',
        'method_id': METHOD, 'owner_approval_date': '2026-10-14',
        'signed_t_ha': None, 'signed_uah_per_ha': None,
        'evidence_strength': 'LOW', 'evidence_class': 'OWN_OBSERVATIONS_CONDITIONAL_TRANSFER',
        'origin_is_the_farms_own_paired_contrast': True,
        'empty_is_not_zero': True,
        'no_external_result_was_copied_into_this_cell': True,
        'no_number_was_copied_from_the_other_pole': True,
        'this_pole_needs_its_own_basis_not_the_past_one': True,
        'the_future_is_not_the_past_with_a_new_label': True,
        'observational_contrast_was_not_turned_into_a_forecast': True,
        'is_observational_not_causal': True,
        'is_not_presented_as_causal_proof': True,
        'is_conditional_scenario': True, 'is_validated_forecast': False,
        'internal_past_contrast_exists': contrast.get('status') == 'ESTIMATED',
        'comparison_a': a,
        'comparison_b': ' / '.join(alternatives) or None,
        'comparison_basis': 'OWN_CONDITIONAL_CROP_HISTORY_MEDIAN',
        'time_meaning': (f'умовний наступний сезон після сезону {year}'
                         if isinstance(year, int) else 'умовний наступний сезон'),
        'source_season': source_year, 'comparison_records': source_records,
        'source_selection_rule': contrast.get('source_selection_rule'),
        'searched_source_seasons': deepcopy(contrast.get('searched_source_seasons') or []),
        'recorded_arm_fields': contrast.get('recorded_arm_fields', contrast.get('peers_with_the_same_hybrid')),
        'alternative_arm_fields': contrast.get('alternative_arm_fields', contrast.get('peers_with_another_hybrid')),
        'future_yield_baseline': baseline,
        'future_conditions': {
            'crop': target.get('crop'), 'weather_point_id': context.get('weather_point_id'),
            'soil_texture': context.get('soil_texture_class'),
            'water_regime': context.get('water_regime'),
            'recorded_sowing_date': context.get('recorded_sowing_date'),
            'declared_nitrogen_kg_ha': context.get('nitrogen_kg_ha'),
            'climate': climate,
            'other_recorded_practice_is_held_constant_as_an_assumption': True,
        },
        'assumptions': [
            'Спостережене співвідношення врожайності генотипів збережеться за майбутніх умов; це припущення, його прогнозну точність не перевірено.',
            'Медіана історії цієї культури на цьому полі є умовною базою для збереження записаного генотипу. Це не окремий прогноз його врожайності.',
            'Інші записані прийоми вирощування зберігаються; погода відповідає показаному типовому сценарію власної погодної точки.',
            'Поля могли відрізнятися ґрунтом, живленням, захистом, строками сівби й попередником; різниця не доводить окремого внеску генотипу.',
        ],
        'comparison_controls': {k: contrast.get(k) for k in (
            'soil_texture_comparable', 'weather_point_comparable',
            'declared_total_n_rate_comparable')},
        'alternative_arm_is_pooled_not_cherry_picked': contrast.get('alternative_arm_is_pooled_not_cherry_picked'),
        'money_withheld_because': 'Погоджено лише умовний ефект у тоннах. Власне спостереження не доводить причинного внеску генотипу, тому гривні не призначаємо.',
        'never_added_to_rate_or_y4_or_p2': True,
        'sign_meaning': 'Плюс — можливий приріст при заміні записаного генотипу; мінус — можливе зниження.',
        'method': 'Умовна база врожаю × (співвідношення альтернативи до записаного генотипу − 1). Минула різниця в тоннах не переноситься.',
    }

    def absent(state, why, needed):
        return dict(result, state=state, why_absent=why, what_would_be_needed=needed)

    if contrast.get('status') != 'ESTIMATED':
        why = 'Власного числового порівняння записаного генотипу з іншими генотипами в доступних завершених сезонах немає.'
        needed = 'Щонайменше одне інше поле з тим самим і одне з іншим генотипом цієї культури в одному завершеному сезоні.'
        identity = contrast.get('identity_state')
        if identity == 'NO_GENOTYPE_RECORDED':
            why, needed = 'Назву генотипу цього поля не записано.', 'Додати назву з журналу сівби або накладної на насіння.'
        elif identity in ('AMBIGUOUS_MULTIPLE_GENOTYPES_IN_ONE_RECORD', 'RECORD_TEXT_YIELDS_NO_GENOTYPE_NAME'):
            why, needed = 'Запис не дає однозначно визначити генотип поля.', 'Уточнити назву або розділити записи різних генотипів; обирати одну назву навмання не можна.'
        elif contrast.get('recorded_arm_mean_c_ha') == 0:
            why, needed = 'Середній урожай групи записаного генотипу дорівнює нулю; відносний ефект через ділення на нього не визначається.', 'Потрібна інша придатна група порівняння. Нульовий урожай не замінюємо вигаданим знаменником.'
        elif not contrast.get('status'):
            why, needed = 'Вхідний шар не передав результат власного порівняння.', 'Перевірити підключення порівняння до розрахунку; це не підтверджена відсутність даних.'
        return absent('INTERNAL_FUTURE_NO_COMPARISON', why+' Умовний майбутній ефект не визначено.', needed)
    # The future route accepts the existing contrast only with inspectable
    # own-farm provenance; it cannot silently accept an external ratio.
    ratio = contrast.get('ratio_alternative_over_recorded')
    valid_sources = (
        isinstance(year, int) and not isinstance(year, bool) and target.get('field')
        and target.get('crop') and a and alternatives and source_records
        and isinstance(source_year, int) and not isinstance(source_year, bool) and source_year <= year
        and contrast.get('peers_are_from_the_same_crop_season') is True
        and contrast.get('leave_target_field_out') is True
        and contrast.get('alternative_arm_is_pooled_not_cherry_picked') is True
        and {r.get('arm') for r in source_records} == {'recorded', 'alternative'}
        and all(r.get('field') and r.get('field') != target['field']
                and r.get('crop') == target['crop'] and r.get('season') == source_year
                and number(r.get('yield_c_ha')) and r['yield_c_ha'] >= 0
                for r in source_records))
    if not (number(ratio) and ratio >= 0 and valid_sources):
        return absent('INTERNAL_FUTURE_EVIDENCE_INVALID',
            'Числове порівняння не має повного підтвердження власних вихідних записів або містить непридатне число. Його не переносимо в майбутнє.',
            'Перевірити обидві групи полів, культуру, сезон, ідентичність генотипів та врожайність у вихідних записах.')
    result['ratio_alternative_over_recorded'] = ratio
    result['recorded_arm_mean_c_ha'] = contrast.get('recorded_arm_mean_c_ha')
    result['alternative_arm_mean_c_ha'] = contrast.get('alternative_arm_mean_c_ha')
    base = baseline.get('yield_t_ha')
    seasons = baseline.get('source_seasons') or []
    if not (number(base) and base >= 0
            and baseline.get('state') == 'OWNER_APPROVED_CONDITIONAL_MEDIAN'
            and baseline.get('is_y4_reference') is False
            and baseline.get('is_a_forecast') is False
            and baseline.get('as_of_completed_season') == year and seasons
            and all(isinstance(s, int) and not isinstance(s, bool) and s <= year for s in seasons)):
        return absent('INTERNAL_FUTURE_BASELINE_UNAVAILABLE',
            'Власне порівняння є, але окремої придатної бази врожаю для майбутнього сценарію немає. Минулий урожай автоматично замість неї не підставляємо.',
            'Медіана завершеної історії цієї культури на цьому полі станом на вибраний сезон; майбутні записи не використовуються.')
    try:
        sowing = date.fromisoformat(str(context.get('recorded_sowing_date')))
    except ValueError:
        sowing = None
    periods = climate.get('candidate_periods') or []
    valid_climate = (matrix.get('future_context_kind') == 'EXPLICIT_MEDIAN_CLIMATE_SAME_RECORDED_PRACTICE_SCENARIO'
        and matrix.get('future_climate_is_not_an_observed_season') is True
        and climate.get('future_climate_is_not_an_observed_season') is True
        and climate.get('class') in ('Сухий', 'Типовий', 'Вологий')
        and context.get('weather_point_id') and sowing and sowing.year <= year
        and (climate.get('phase') or {}).get('uses_future_actual_weather') is False
        and periods and all(isinstance(p.get('last_year'), int) and p['last_year'] < year for p in periods))
    if not valid_climate:
        return absent('INTERNAL_FUTURE_CONTEXT_UNAVAILABLE',
            'Порівняння та база врожаю є, але майбутні погодні умови не визначені придатним сценарієм. Фактичну погоду минулого сезону за майбутню не видаємо.',
            'Прив’язка поля до погоди, коректна дата сівби й окремий типовий кліматичний сценарій із попередніх років.')
    result['comparison_context'] = (
        f"Та сама культура й поле; типовий сценарій погоди: {climate['class'].lower()}. "
        f"Строк сівби умовно зберігається: {sowing.day:02d}.{sowing.month:02d}; інші записані прийоми — без змін. "
        'Збереження співвідношення генотипів у цих умовах припускаємо, а не доводимо.')
    result['future_yield_baseline']['meaning'] = result['assumptions'][1]
    delta = round(base * (ratio - 1), 6)
    if not number(delta) or not number(base * ratio):
        return absent('INTERNAL_FUTURE_EVIDENCE_INVALID',
                      'Розрахунок виходить за числові межі.', 'Перевірити одиниці та вихідні значення врожайності.')
    return dict(result, state=ESTIMATED, signed_t_ha=delta,
                baseline_yield_t_ha=base, alternative_scenario_yield_t_ha=round(base * ratio, 6),
                relative_change_percent=round((ratio-1)*100, 6),
                arithmetic=f'{base:g} × ({ratio:g} − 1) = {delta:g} т/га',
                why_absent=None, what_would_be_needed=None)
