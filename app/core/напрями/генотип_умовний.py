"""DEC-048: one expressly approved R1.3 case, outside all aggregate effects.

Permission lives in the existing private farm/registry-verified carrier. A
passport, an API flag, or the crop name alone never grants this permission.
The source arithmetic remains DEC-044/045; no production domain is activated.
"""
from copy import deepcopy
from decimal import Decimal
from functools import lru_cache
import hashlib
import json
from pathlib import Path

from . import генотип_перенос as T, норма_контекст as C, оголошена_практика as P, наука as N

METHOD = 'D1_R13_ARCHITECT_CONDITIONAL_V1'
APPROVAL = 'DEC-048'
COMPUTED = 'APPROVED_CONDITIONAL_LOW_SCENARIOS'
ASSUMPTIONS = (
    'Перенос форми відгуку старіших F1 на Архітект — погоджене LOW-припущення.',
    'Перенос із silty clay loam на LOAM — погоджене LOW-припущення.',
    'Нормальне встановлення посіву припускається; історичних спостережень немає.',
    'Відсутність іншого істотного обмеження живлення припускається, а не встановлена.',
    'Зіставність погоди не доведена: всі десять сценаріїв збережені без добору року.',
)


@lru_cache(maxsize=1)
def source_bundle():
    raw = (Path(__file__).parent/'params/r13_source_scenarios_v1.json').read_bytes()
    bundle = json.loads(raw)
    return bundle, hashlib.sha256(raw).hexdigest()


def evaluate(target, data, context, expert, actual_yield):
    """Return None outside the exact private approval; never infer permission."""
    practice = getattr(data, 'практика', {}) or {}
    carrier = getattr(data, 'практика_провенанс', {}) or {}
    if (carrier.get('state') != P.НОСІЙ_ОК or
            (practice.get('provenance') or {}).get('farm_id') != getattr(data, 'farm', None)):
        return None
    approvals = [r for r in practice.get('conditional_genotype_scenarios', [])
                 if isinstance(r, dict) and r.get('method_id') == METHOD
                 and r.get('target') == {k: target.get(k) for k in ('field', 'crop', 'season')}]
    if not approvals:
        return None
    result = dict(method_id=METHOD, approval=APPROVAL, evidence_strength='LOW',
                  scope='OWNER_APPROVED_SINGLE_FIELD_SEASON_CONDITIONAL_SCENARIO',
                  assumptions=list(ASSUMPTIONS), assumptions_are_field_observations=False,
                  signed_t_ha=None, signed_uah_per_ha=None, enters_field_total=False,
                  enters_proven_historical_loss=False, enters_p2=False,
                  summable_with_any_other_stream=False, is_optimum_prescription=False,
                  genotype_replacement_model_available=False,
                  joint_genotype_density_model_available=False,
                  weather_selects_source_year=False, scenarios=[])
    def blocked(code, why):
        return dict(result, state='CONDITIONAL_SCENARIO_BLOCKED', reason_code=code, why=why, scenarios=[],
                    past={'state': code, 'scenarios': [], 'range_t_ha': None},
                    future={'state': code, 'scenarios': [], 'range_t_ha': None})
    if len(approvals) != 1:
        return blocked('AMBIGUOUS_APPROVAL', 'Є кілька суперечливих дозволів для цього поля-сезону.')
    permission = approvals[0]
    if (permission.get('status') != 'OWNER_APPROVED_CONDITIONAL_LOW'
            or permission.get('approval') != APPROVAL or not permission.get('source_locator')
            or not permission.get('approved_on') or target.get('season') != 2022
            or target.get('crop') != 'Ріпак озимий'):
        return blocked('INVALID_OR_REVOKED_APPROVAL', 'Немає чинного вузького дозволу R1.3 для цього запису.')
    result['permission_provenance'] = {
        'approval': APPROVAL, 'approved_on': permission['approved_on'],
        'source_locator': permission['source_locator'],
        'permission_sha256': T._fingerprint(permission), 'carrier': deepcopy(carrier),
        'farm_and_registry_verified': True, 'scope_is_single_field_season': True}
    identity = context.get('genotype_identity') or {}
    passport = context.get('genotype_characteristics') or {}
    if (identity.get('state') != 'ONE_GENOTYPE_IDENTIFIED' or identity.get('key') != 'архітект'
            or passport.get('genotype_id') != 'архітект' or not passport.get('primary_source_read')
            or passport.get('genotype_kind') not in ('HYBRID', 'F1')
            or (passport.get('provenance') or {}).get('aliases_for_genotype_kind_only')):
        return blocked('GENOTYPE_OUTSIDE_APPROVED_CASE', 'R1.3 погоджено лише для однозначно встановленого Архітекта.')
    if context.get('soil_texture_class') != 'LOAM' or context.get('row_spacing_cm') != 12.5:
        return blocked('SOIL_OR_ROW_OUTSIDE_APPROVED_CASE', 'R1.3 вимагає підтверджених LOAM і міжряддя 12,5 см.')
    # The Owner's scoped rainfed declaration is retained separately; an
    # incompatible recorded water regime takes precedence and closes the route.
    if (permission.get('water_regime') != 'OWNER_DECLARED_RAINFED'
            or context.get('water_regime') in (N.ПОЛИВ, N.ФЕРТИГАЦІЯ)):
        return blocked('WATER_REGIME_INCOMPATIBLE', 'Погоджений сценарій стосується лише незрошуваного ріпаку.')
    if permission.get('reported_incompatibilities'):
        return blocked('KNOWN_MATERIAL_INCOMPATIBILITY',
                       'Відома несумісність блокує припущення: '+str(permission['reported_incompatibilities']))
    count = expert.get('count_input') or {}
    values = count.get('values') or []
    if (count.get('state') != 'RECORDED_PHYSICAL_COUNT' or count.get('modelled')
            or count.get('count_basis') != 'SOWN_PHYSICAL_SEEDS_PER_HA'
            or not values or any(not C.number(v) or v <= 0 for v in values)
            or len(set(values)) != 1):
        return blocked('PHYSICAL_RECORDED_RATE_REQUIRED', 'Потрібна однозначна записана кількість фізичних насінин; маса й кількість рослин її не замінюють.')
    a = float(Decimal(str(values[0]))/Decimal(10000))
    b = permission.get('comparator_B_seeds_m2')
    if not C.number(b) or not 20 <= a <= 160 or not 20 <= b <= 160:
        return blocked('OUTSIDE_COMMON_SOURCE_SUPPORT', 'Обидві норми мають бути в межах 20–160 фізичних насінин/м²; екстраполяція заборонена.')
    if a != permission.get('approved_recorded_A_seeds_m2') or not permission.get('comparator_rationale'):
        return blocked('APPROVED_COMPARISON_CHANGED', 'Записана A або обґрунтування компаратора не відповідає погодженому порівнянню.')
    bundle, sha = source_bundle()
    selected = [s for s in bundle['series'] if s['scenario_id'] in bundle['r13_f1_scenario_ids']]
    if len(selected) != 10 or len({s['scenario_id'] for s in selected}) != 10:
        return blocked('INCOMPLETE_SOURCE_SCENARIO_SET', 'Немає всіх десяти джерельних сценаріїв; вибір підмножини заборонено.')
    future = deepcopy((context.get('owner_matrix_v2') or {}).get('future_yield_baseline') or {})
    past_provenance = {'origin': 'RECORDED_FIELD_CROP_SEASON_YIELD',
                       'season': target['season'], 'crop': target['crop'],
                       'source_locator': 'канонічний запис урожаю цього поля-сезону',
                       'use': 'CONDITIONAL_COUNTERFACTUAL_SCALE_NOT_PROVEN_LOSS'}
    result.update(comparison={'A_seeds_m2': a, 'B_seeds_m2': b,
                             'comparator_rationale': permission['comparator_rationale'],
                             'recorded_count_provenance': deepcopy(count)},
                  source_bundle_sha256=sha, source_csv_sha256=bundle['source_csv_sha256'],
                  source_url=bundle['source_url'], source_locator=bundle['source_locator'],
                  future_yield_baseline=future,
                  passport_provenance=deepcopy(passport.get('provenance')),
                  weather_role='CONTEXT_ONLY_NO_APPROVED_SOURCE_YEAR_MATCHING',
                  soil_role='DOMAIN_GATE_WITH_EXPLICIT_APPROVED_TRANSFER_ASSUMPTION',
                  genotype_role='EXACT_IDENTITY_GATE_NOT_A_TRAIT_YIELD_COEFFICIENT',
                  irrigation_provenance='DEC-048 scoped Owner rainfed declaration; not inferred from absent irrigation records')
    for series in selected:
        try:
            calc = T.source_comparison(series, series, a, b,
                comparator_rationale=permission['comparator_rationale'],
                past_actual_yield=actual_yield, future_baseline=future,
                past_scale_provenance=past_provenance)
        except ValueError as error:
            return blocked('SOURCE_CALCULATION_UNSUPPORTED', str(error))
        # Same source genotype at both rates. No spurious zero G×D interaction
        # is published from the duplicated four corners of the arithmetic API.
        result['scenarios'].append({'scenario_id': series['scenario_id'],
            'source_genotype': series['genotype'], 'context_id': series['context_id'],
            'A': calc['source_corners']['AA'], 'B': calc['source_corners']['BB'],
            'ratio_B_over_A': calc['ratio_B_over_A'], 'past': calc['past'], 'future': calc['future']})
    for horizon in ('past', 'future'):
        rows = [dict(scenario_id=s['scenario_id'], **deepcopy(s[horizon])) for s in result['scenarios']]
        numbers = [r['signed_t_ha'] for r in rows if C.number(r.get('signed_t_ha'))]
        for row in rows:
            if row['state'] == 'SOURCE_CONTRACT_CONTROL_COMPUTED':
                row.update(state=COMPUTED, is_conditional_field_scenario=True,
                           is_measured_field_effect=False)
        result[horizon] = dict(state=COMPUTED if len(numbers) == 10 else 'YIELD_SCALE_UNAVAILABLE',
            scenarios=rows, range_t_ha={'min': min(numbers), 'max': max(numbers)} if len(numbers) == 10 else None,
            signs_disagree=any(v < 0 for v in numbers) and any(v > 0 for v in numbers),
            range_is_not_a_confidence_interval_or_guaranteed_field_bound=True,
            signed_t_ha=None, signed_uah_per_ha=None, enters_field_total=False)
    return dict(result, state=COMPUTED,
                why='Окремий умовний LOW-сценарій R1.3 для погодженого поля з Архітектом 2022 року. Усі десять результатів збережені; вони не є доведеним ефектом поля.')
