"""The public D2 boundary, applied after the canonical calculations.

Legacy sowing records, model dates and source windows remain server-side.
They cannot bypass the typed projection in a sibling field of Screen 03.
"""
from app.core.напрями import подія_сівби as ПС
from app.core.напрями import проєкція_сівби as ПР
from app.core.напрями import зведення_сівби as ЗС


def напрям(внутрішній):
    """Serialize the sowing direction using an explicit public envelope."""
    if внутрішній.get('direction_key') != 'sowing':
        return внутрішній
    складові = внутрішній.get('component_assessments') or {}
    проєкція = складові.get('d2_client_projection') or {}
    приватність = ПР.перевірити_приватність(проєкція)
    if not приватність['passed']:
        raise ValueError('D2 public projection failed its privacy contract')
    ключі = ('direction_key', 'direction_label', 'canonical_field_id', 'crop',
             'season', 'assessment_scope', 'evaluation_state',
             'assessment_direction', 'assessment_direction_is_a_causal_claim',
             'numeric_effect_state', 'has_a_computed_numeric_effect',
             'evidence_origin', 'evidence_strength', 'method_version',
             'numeric_effect_invented_for_a_qualitative_state',
             'favorable_practice_counted_as_loss', 'money_present')
    вихід = {к: внутрішній[к] for к in ключі if к in внутрішній}
    for к in ('observations', 'positive_evidence', 'negative_evidence',
              'neutral_evidence', 'unknown_evidence', 'applicable_mechanisms',
              'canonical_claim_references', 'conditional_scenarios',
              'effect_estimates', 'strict_historical_attributions',
              'missing_inputs', 'missing_model_reasons', 'possible_actions'):
        вихід[к] = []
    # Preserve the shared named-absence contract without copying legacy text.
    причини = (проєкція.get('readiness') or {}).get('named_blockers') or ()
    вихід['missing_model_reasons'] = [{'reason': к, 'what_is_missing': ПР.ФРАЗИ_ПРИЧИН[к]}
        for к in причини if к in ПР.ФРАЗИ_ПРИЧИН]
    if not вихід['missing_model_reasons']:
        вихід['missing_model_reasons'] = [{'reason': 'D2_EVIDENCE_CONTEXT_NOT_ESTABLISHED',
            'what_is_missing': 'Доказовий контекст строку сівби ще не визначено.'}]
    норма = (внутрішній.get('quantities') or {}).get('seeding_rate') or {}
    факт_норми = {к: норма[к] for к in ('value', 'unit', 'status', 'evidence_level',
                  'null_is_not_zero', 'is_a_recorded_fact_only', 'yield_effect_owner') if к in норма}
    вихід.update(quantities={'seeding_rate': факт_норми, 'sowing_response_delta_y': {'value': None, 'unit': 't/ha', 'status': 'BLOCKED_WITH_REASON', 'obstruction': 'NO_ACCEPTED_RESPONSE_MODEL', 'null_is_not_zero': True}}, notes={}, component_assessments={
        'seeding_rate_yield_effect_owner': 'hybrid',
        'sowing_date_yield_effect_owner': 'sowing',
        'd2_client_projection': проєкція,
        'd2_projection_privacy': приватність})
    return вихід


def актуальне(поле, дані, сезони):
    """Select the latest terminal event before inspecting its date or model."""
    вибір = ПС.вибрати(поле, дані)
    подія = вибір.get('latest_terminal_event')
    проєкція = None
    if подія:
        for сезон in сезони:
            if (сезон['season'], сезон['crop']) != (подія['harvest_season'], подія['crop']):
                continue
            for н in сезон['directions']:
                if н['direction_key'] == 'sowing':
                    проєкція = н['component_assessments']['d2_client_projection']
        if проєкція is None:
            ціль = {'field': поле, 'crop': подія['crop'], 'season': подія['harvest_season']}
            проєкція = ЗС.зведення(ціль, дані)['projection']
    else:
        причина = вибір['selection_state']
        проєкція = ПР.проєкція({
            'context': {'canonical_field_id': поле},
            'date': {'factual_sowing_date_is_available': False,
                     'no_factual_date_reason': причина},
            'J': {'class': 'UNKNOWN', 'penalty_flag': 'UNKNOWN', 'blockers': [причина]},
            'cells': {к: {'state': 'NOT_EVALUATED', 'reason': причина,
                          'blockers': [причина]} for к in ПР.КЛІТИНКИ}})
    приватність = ПР.перевірити_приватність(проєкція)
    if not приватність['passed']:
        raise ValueError('D2 current projection failed its privacy contract')
    return {'selection_state': вибір['selection_state'],
            'projection': проєкція, 'privacy': приватність,
            'latest_terminal_event_before_date_and_model': True}
