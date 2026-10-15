"""Field-facing external genotype evidence, separate from source-trial demos.

The supported type -> rate-rule link is not a genotype yield coefficient or a
joint response. Missing models and missing facts are recorded independently.
"""
from copy import deepcopy
from . import норма_контекст as C, неповні_умови as P, генотип_перенос as T

METHOD = 'D1_FIELD_GENOTYPE_APPLICABILITY_V1'


def build(crop, context, expert, maturity):
    crop = C.matrix_crop(crop)
    matrix = context.get('owner_matrix_v2') or {}
    passport = context.get('genotype_characteristics') or {}
    identity = context.get('genotype_identity') or {}
    rows = {}
    for horizon in ('past', 'future'):
        axes = matrix.get(horizon+'_axes') or {}
        row = {'method_id': METHOD, 'horizon': horizon,
               'identity_state': identity.get('state'),
               'passport_state': passport.get('state'),
               'passport_evidence': deepcopy(passport),
               'external_transfer_contract': T.field_domain_status(),
               'source_urls': list(dict.fromkeys(matrix.get('genotype_type_sources') or [])),
               'signed_t_ha': None, 'signed_uah_per_ha': None,
               'genotype_replacement_model_available': False,
               'joint_genotype_density_model_available': False,
               'model_gap': 'NO_APPROVED_FIELD_GENOTYPE_YIELD_TRANSFER',
               'fact_gaps': ([] if identity.get('names') else ['NO_GENOTYPE_RECORDED']),
               'assessed_with_current_knowledge_not_a_historical_decision_judgement': True,
               'future_is_same_recorded_genotype_scenario': horizon == 'future'}
        if crop == 'Кукурудза':
            m = (maturity or {}).get(horizon) or {}
            row.update(state='MATURITY_ROUTE_CONNECTED',
                       route='OWNER_APPROVED_MAIZE_MATURITY',
                       maturity_state=m.get('state'), maturity_reason=m.get('reason_code'),
                       model_gap='MATURITY_PERCENT_TO_YIELD_BASIS_NOT_APPROVED',
                       why='Погоджений метод стиглості застосовано до поля; результат і межі наведені в оцінці стиглості')
            if m.get('reason_code'):
                row['fact_gaps'].append(m['reason_code'])
        elif crop in ('Ріпак озимий', 'Жито озиме'):
            subtype = axes.get('genotype_subtype')
            rule_id, reason = C.select_cell(crop, axes)
            # Diagnostic removal of ONE known property, not a second field
            # history. All other inputs and their uncertainty are unchanged.
            before = deepcopy(matrix)
            before[horizon+'_axes'] = dict(axes, genotype_subtype=None)
            before['genotype_type_constraint'] = {}
            variants, domains, total, error = P.variants(crop, before, horizon)
            trace = {'property': 'genotype_subtype', 'confirmed_value': subtype,
                     'before_kind': 'DIAGNOSTIC_WITHOUT_TYPE_NOT_AN_OBSERVED_PAST',
                     'before_rule_ids': list(dict.fromkeys(v.get('rule_id') for v in variants)),
                     'before_variant_count': total, 'before_error': error,
                     'after_rule_id': rule_id, 'after_missing_reason': reason,
                     'after_assessment': deepcopy(expert.get(horizon+'_assessment') or {}),
                     'effect_owner': 'SEEDING_DENSITY',
                     'owner_matrix_version': expert.get('owner_matrix_version'),
                     'evidence': deepcopy(matrix.get('genotype_type_evidence') or {}),
                     'other_inputs_unchanged': True}
            row.update(state='TYPE_SELECTS_RATE_RULE' if subtype else 'TYPE_NOT_ESTABLISHED',
                       route='GENOTYPE_TYPE_TO_APPROVED_RATE_MATRIX', type_rule_trace=trace,
                       why=('Підтверджений тип насіння звужує придатні правила норми. '
                            'Це не окрема генотипна прибавка й не числова взаємодія') if subtype else
                       'Тип насіння не встановлений. Окремої моделі урожайного переносу також немає')
            if not subtype:
                row['fact_gaps'].append('GENOTYPE_TYPE_NOT_ESTABLISHED')
        else:
            row.update(state='NO_APPROVED_FIELD_TRANSFER_MODEL', route=None,
                       why='Для цієї культури зовнішній дослід ще не має погодженого переносу генотипного ефекту на поле. '
                           'Паспорт або додаткові факти самі по собі цієї моделі не створять')
        rows[horizon] = row
    return {'method_id': METHOD, 'crop': crop, **rows,
            'source_trial_demonstration_is_not_a_field_result': True,
            'type_rule_link_is_not_an_independent_yield_benefit': True}
