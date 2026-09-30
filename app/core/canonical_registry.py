# -*- coding: utf-8 -*-
"""Канонічний реєстр сутностей FieldFactor · машинне представлення Блоків 2 і 5.

ЧОМУ ЦЕЙ МОДУЛЬ ІСНУЄ. Залочені контракти живуть у Markdown, і це правильно:
Markdown — джерело влади, яке читає людина й ухвалює Власник. Але рантайм не
має права розбирати Markdown: одна кома в таблиці — і змінилася б поведінка
продукту. Тому тут стоїть ЯВНЕ машинне представлення тієї самої тожсамості, а
сторожа `перевірки/канонічний_реєстр.py` щоразу доводить, що воно збігається з
документами ДО ОДНОГО ID.

ЩО ЦЕЙ МОДУЛЬ НЕ РОБИТЬ. Він не заміняє наявних споживачів. `механізми.py`,
`причини.py`, `площини_поля.py`, Radar, екран 04 і конвеєр Report працюють як
раніше — B6.1 створює фундамент, не переключає нікого. Це тверда межа між B6.1
і B6.2, і переступати її в цьому модулі заборонено.

ТОЖСАМІСТЬ ≠ ДОЗВІЛ НА ГРОШІ. `historical_money_role` каже, до якої категорії
придатності належить сутність, а не те, що ця Cause зараз має гроші. Cause
бронює гроші тільки коли проходять її власні гейти доказу за Блоком 4; станом
на D01 жодна ґрунтова Cause їх не проходить. Наявність ID у реєстрі не
активує жодного числа.

Джерела влади · Product main d9108c57a6ad174a5b97b408980767a9c7bfbc6b:
  docs/FIELDFACTOR_CANONICAL_CATALOG_V1_0.md                  183 ID
  docs/FIELDFACTOR_CANONICAL_CATALOG_EXTENSION_V1_1_DRAFT.md    55 ID
  docs/FIELDFACTOR_SEMANTIC_CONTRACT_V1_1.md              семантичні типи
  docs/FIELDFACTOR_MONEY_ATTRIBUTION_CONTRACT_V1_0.md     роль у грошах
  docs/FIELDFACTOR_D01_METHOD_DECISIONS_LOCK_V1_0.md      стан активації
"""
import types
from dataclasses import dataclass
from typing import Dict, Optional, Tuple

__all__ = [
    "SemanticType", "LifecycleState", "MoneyRole", "CanonicalEntity",
    "UnknownCanonicalId", "DuplicateCanonicalId", "build_registry",
    "get_entity", "find_entity", "has_entity",
    "all_entities", "entities_by_type", "canonical_ids", "registry_counts",
    "БАЗОВИЙ_КАТАЛОГ", "РОЗШИРЕННЯ_БЛОКУ_5", "ДОЗВОЛЕНІ_ТИПИ",
    "ДОЗВОЛЕНІ_СТАНИ", "ДОЗВОЛЕНІ_РОЛІ", "ТИПИ_БЕЗ_ГРОШЕЙ",
]


class UnknownCanonicalId(KeyError):
    """Строгий пошук не знайшов ID. Реєстр НІКОЛИ не вигадує сутність."""


# ── СЕМАНТИЧНІ ТИПИ ──────────────────────────────────────────────────
#
# Словник Семантичного контракту v1.1. `PLANE` тут немає і бути не може:
# площина — не канонічна семантична сутність, а презентаційне групування.
# `DOMAIN_TAG` — багато-до-багатьох метадані показу й рішення, і грошей не
# отримує ніколи.
#
# `EVIDENCE` внесений виправленням R01-A: Блок 1 §11 називає його
# канонічним семантичним типом («Evidence — підстава довіри до твердження
# або relationship»), а перша редакція цього модуля його пропустила.
# Канонічних `evidence.*` ID у каталогах НЕМА, тому тип існує в словнику,
# але жодної сутності не додає: 238 лишається 238.
#
# ЩО ЩЕ ЗНАЄ БЛОК 1 І ЧОГО ТУТ НЕМА. Під `PRACTICE` контракт називає
# підвид `OBSERVED`. Канонічних `observed.*` ID так само немає, і R01
# його не вимагав, тому він тут не зʼявляється. Це названо вголос, щоб
# наступний читач не прийняв цей словник за повний перелік Блоку 1.
class SemanticType:
    FORCE = "FORCE"
    INDICATOR = "INDICATOR"
    STATE = "STATE"
    CONDITION = "CONDITION"
    EXPOSURE = "EXPOSURE"
    CAUSE = "CAUSE"
    SIGNAL = "SIGNAL"
    PRACTICE = "PRACTICE"
    VIOLATION = "VIOLATION"
    ACTION = "ACTION"
    EVIDENCE = "EVIDENCE"
    UNATTRIBUTED_LOSS = "UNATTRIBUTED_LOSS"
    DOMAIN_TAG = "DOMAIN_TAG"


ДОЗВОЛЕНІ_ТИПИ: frozenset = frozenset({
    SemanticType.FORCE, SemanticType.INDICATOR, SemanticType.STATE,
    SemanticType.CONDITION, SemanticType.EXPOSURE, SemanticType.CAUSE,
    SemanticType.SIGNAL, SemanticType.PRACTICE, SemanticType.VIOLATION,
    SemanticType.ACTION, SemanticType.EVIDENCE,
    SemanticType.UNATTRIBUTED_LOSS, SemanticType.DOMAIN_TAG,
})


class LifecycleState:
    """Стільки життєвого циклу, скільки треба, щоб реалізувати каталог.

    ACTIVE            — сутність описує чинний продукт;
    REGISTER_ONLY     — тожсамість залочена, до рантайму НЕ підключена;
    PRESENTATION_ONLY — лишається тільки для показу, за явним locked-рішенням.
    """
    ACTIVE = "ACTIVE"
    REGISTER_ONLY = "REGISTER_ONLY"
    PRESENTATION_ONLY = "PRESENTATION_ONLY"


ДОЗВОЛЕНІ_СТАНИ: frozenset = frozenset({
    LifecycleState.ACTIVE, LifecycleState.REGISTER_ONLY,
    LifecycleState.PRESENTATION_ONLY,
})


class MoneyRole:
    """КАТЕГОРІЯ ПРИДАТНОСТІ, А НЕ ДОЗВІЛ БРОНЮВАТИ ЗАРАЗ.

    NONE                — не власник історичних грошей ні за яких умов;
    ALLOCATION_ENVELOPE — конверт, із якого розподіляють. Каталог прямо
                          каже: це фінансова роль, не новий семантичний тип;
    FORCE_ENVELOPE      — кошик сили; модельний конверт, не чиста причина;
    CAUSE_ELIGIBLE      — МОЖЕ володіти історичними грошима, ЯКЩО проходять
                          гейти доказу Блоку 4. Не означає, що гроші є;
    UNATTRIBUTED_BUCKET — носій неприписаної втрати.
    """
    NONE = "NONE"
    ALLOCATION_ENVELOPE = "ALLOCATION_ENVELOPE"
    FORCE_ENVELOPE = "FORCE_ENVELOPE"
    CAUSE_ELIGIBLE = "CAUSE_ELIGIBLE"
    UNATTRIBUTED_BUCKET = "UNATTRIBUTED_BUCKET"


ДОЗВОЛЕНІ_РОЛІ: frozenset = frozenset({
    MoneyRole.NONE, MoneyRole.ALLOCATION_ENVELOPE, MoneyRole.FORCE_ENVELOPE,
    MoneyRole.CAUSE_ELIGIBLE, MoneyRole.UNATTRIBUTED_BUCKET,
})

# Типи, яким роль у грошах заборонена ЗАВЖДИ. Закон Блоку 3: глибше
# пояснення не створює більшої втрати, а показник, стан, експозиція,
# практика, порушення, сигнал і дія не є власниками причинних грошей.
ТИПИ_БЕЗ_ГРОШЕЙ: frozenset = frozenset({
    SemanticType.INDICATOR, SemanticType.STATE, SemanticType.CONDITION,
    SemanticType.EXPOSURE, SemanticType.PRACTICE, SemanticType.VIOLATION,
    SemanticType.SIGNAL, SemanticType.ACTION, SemanticType.EVIDENCE,
    SemanticType.DOMAIN_TAG,
})

BASE_CONTRACT = "FIELDFACTOR_CANONICAL_CATALOG_V1_0"
EXTENSION_CONTRACT = "FIELDFACTOR_CANONICAL_CATALOG_EXTENSION_V1_1"


@dataclass(frozen=True)
class CanonicalEntity:
    """Один канонічний запис тожсамості. Незмінний за побудовою."""
    canonical_id: str
    semantic_type: str
    source_contract: str
    lifecycle_state: str
    historical_money_role: str


# ──── БАЗОВИЙ КАТАЛОГ v1.0 · 183 ID
_БАЗА: Tuple[str, ...] = (
    "action.adjust_nitrogen_rate",
    "action.adjust_protection_program",
    "action.adjust_rotation",
    "action.adjust_seeding_rate",
    "action.adjust_sowing_date",
    "action.adjust_tillage_system",
    "action.avoid_carryover_conflict",
    "action.correct_magnesium",
    "action.correct_phosphorus",
    "action.correct_potassium",
    "action.correct_sulfur",
    "action.liming",
    "action.place_crop",
    "action.residue_management",
    "action.rotate_moa",
    "action.select_hybrid",
    "action.soil_sampling",
    "cause.cold_emergence_delay",
    "cause.disease_damage",
    "cause.herbicide_carryover_phytotoxicity",
    "cause.insect_damage",
    "cause.inversion_tillage_structure_degradation",
    "cause.magnesium_limitation",
    "cause.nitrogen_limitation",
    "cause.phosphorus_limitation",
    "cause.potassium_limitation",
    "cause.resistance_selection_pressure",
    "cause.root_hypoxia",
    "cause.rotation_biological_pressure",
    "cause.salt_osmotic_stress",
    "cause.seedbed_moisture_limitation",
    "cause.sodicity_structure_degradation",
    "cause.soil_acidity_constraint",
    "cause.sulfur_limitation",
    "cause.water_stress",
    "cause.weed_competition",
    "exposure.cold_soil_at_sowing",
    "exposure.critical_phase_heat",
    "exposure.critical_phase_low_precipitation",
    "exposure.critical_phase_water_deficit",
    "exposure.disease_pressure",
    "exposure.dry_start",
    "exposure.frost",
    "exposure.herbicide_carryover",
    "exposure.high_vpd",
    "exposure.insect_pressure",
    "exposure.irregular_precipitation",
    "exposure.low_solar_radiation",
    "exposure.waterlogging",
    "exposure.weed_pressure",
    "force.soil",
    "force.technology",
    "force.weather",
    "indicator.aspect",
    "indicator.awc_0_30",
    "indicator.base_saturation",
    "indicator.buffer_ph",
    "indicator.ca_saturation",
    "indicator.cec",
    "indicator.climatic_water_balance",
    "indicator.consecutive_crop_years",
    "indicator.critical_phase_precipitation",
    "indicator.crop_return_interval",
    "indicator.crop_water_supply_ratio",
    "indicator.curvature",
    "indicator.depression_share",
    "indicator.dry_spell_length",
    "indicator.elevation_range",
    "indicator.emergence_date",
    "indicator.emergence_uniformity",
    "indicator.established_plant_population",
    "indicator.et0",
    "indicator.exchangeable_sodium_percentage",
    "indicator.field_level",
    "indicator.field_loss_envelope",
    "indicator.field_reference_level",
    "indicator.field_slope",
    "indicator.field_stability",
    "indicator.field_weather_sensitivity_slope",
    "indicator.flow_accumulation",
    "indicator.h_saturation",
    "indicator.hot_day_count",
    "indicator.hybrid_maturity_group",
    "indicator.k_saturation",
    "indicator.lime_requirement",
    "indicator.liming_product_rate",
    "indicator.maturity_date",
    "indicator.mg_saturation",
    "indicator.moa_streak_length",
    "indicator.nitrogen_overspend",
    "indicator.nitrogen_rate",
    "indicator.nitrogen_rate_reference",
    "indicator.organic_matter",
    "indicator.ph_h2o",
    "indicator.ph_kcl",
    "indicator.phosphorus_balance",
    "indicator.ploughing_share",
    "indicator.potassium_balance",
    "indicator.precipitation",
    "indicator.relative_yield",
    "indicator.same_moa_applications_per_season",
    "indicator.scouting_observation",
    "indicator.shared_year_effect",
    "indicator.soil_boron",
    "indicator.soil_bulk_density",
    "indicator.soil_calcium",
    "indicator.soil_clay_fraction",
    "indicator.soil_copper",
    "indicator.soil_iron",
    "indicator.soil_magnesium",
    "indicator.soil_manganese",
    "indicator.soil_moisture",
    "indicator.soil_nitrate_n",
    "indicator.soil_phosphorus",
    "indicator.soil_potassium",
    "indicator.soil_salinity",
    "indicator.soil_sand_fraction",
    "indicator.soil_sodium",
    "indicator.soil_sulfur",
    "indicator.soil_temperature_at_sowing",
    "indicator.soil_zinc",
    "indicator.solar_radiation",
    "indicator.thermal_time",
    "indicator.topographic_wetness",
    "indicator.type_crop_effect",
    "indicator.vapor_pressure_deficit",
    "indicator.yield",
    "indicator.zone_variability",
    "loss.unattributed",
    "practice.crop_placement",
    "practice.crop_sequence",
    "practice.fertilizer_application",
    "practice.hybrid_selection",
    "practice.liming",
    "practice.predecessor",
    "practice.protection_application",
    "practice.protection_timing",
    "practice.row_spacing",
    "practice.seeding_depth",
    "practice.seeding_rate",
    "practice.sowing_date",
    "practice.tillage_system",
    "signal.crop_affinity",
    "signal.crop_field_mismatch",
    "signal.crop_massif_underperformance",
    "signal.nutrient_balance_at_low_supply",
    "signal.poor_establishment",
    "signal.protection_load_outlier",
    "signal.type_crop_interaction",
    "signal.weather_sensitivity",
    "state.crop_development_stage",
    "state.crop_nitrogen_status",
    "state.effective_rooting_depth",
    "state.field_relief",
    "state.pest_resistance",
    "state.root_zone_aeration",
    "state.rooting_restriction",
    "state.soil_acidity",
    "state.soil_cec",
    "state.soil_compaction",
    "state.soil_drainage_capacity",
    "state.soil_magnesium_supply",
    "state.soil_organic_matter",
    "state.soil_phosphorus_supply",
    "state.soil_potassium_supply",
    "state.soil_salinity",
    "state.soil_sodicity",
    "state.soil_structure",
    "state.soil_sulfur_supply",
    "state.soil_texture",
    "state.soil_water_holding_capacity",
    "state.within_field_soil_heterogeneity",
    "violation.consecutive_same_crop",
    "violation.crop_return_interval",
    "violation.frequent_inversion_tillage",
    "violation.liming_omission",
    "violation.moa_rotation_rule",
    "violation.nitrogen_rate_rule",
    "violation.predecessor_rule",
    "violation.protection_timing_rule",
    "violation.rotation_diversity_rule",
    "violation.seeding_rate_rule",
    "violation.sowing_window_rule",
)

# ──── РОЗШИРЕННЯ БЛОКУ 5 v1.1 · 55 НОВИХ ID
_РОЗШИРЕННЯ: Tuple[str, ...] = (
    "action.adjust_seed_placement",
    "action.assess_establishment",
    "action.assess_soil_structure",
    "action.calibrate_application_equipment",
    "action.evaluate_protection_efficacy",
    "action.evaluate_reseeding",
    "action.manage_field_traffic",
    "action.relieve_verified_compaction",
    "action.remediate_surface_crust",
    "action.scout_crop",
    "action.test_pest_resistance",
    "cause.crust_limited_emergence",
    "cause.mechanical_root_restriction",
    "cause.non_carryover_pesticide_phytotoxicity",
    "cause.seed_viability_limitation",
    "exposure.non_carryover_pesticide_exposure",
    "indicator.crop_injury_extent",
    "indicator.disease_incidence",
    "indicator.disease_severity",
    "indicator.establishment_fraction",
    "indicator.moa_seasons_with_use",
    "indicator.pest_density",
    "indicator.pest_development_stage",
    "indicator.ploughing_season_count",
    "indicator.seed_germination",
    "indicator.seed_spacing_variability",
    "indicator.seed_vigour",
    "indicator.seeding_depth_variability",
    "indicator.soil_infiltration_rate",
    "indicator.soil_penetration_resistance",
    "indicator.spray_mixture_ph",
    "indicator.spray_target_coverage",
    "indicator.spray_water_alkalinity",
    "indicator.spray_water_hardness",
    "indicator.spray_water_ph",
    "indicator.surface_residue_cover",
    "indicator.target_control_efficacy",
    "indicator.tillage_depth",
    "indicator.tillage_pass_count",
    "practice.field_traffic",
    "practice.residue_management",
    "signal.insufficient_target_control",
    "signal.suspected_resistance",
    "state.seed_physiological_quality",
    "state.seed_soil_contact",
    "state.seedbed_condition",
    "state.soil_infiltration_constraint",
    "state.surface_crusting",
    "violation.protection_application_conditions_rule",
    "violation.protection_rate_rule",
    "violation.protection_target_match_rule",
    "violation.required_protection_omission",
    "violation.seeding_depth_rule",
    "violation.soil_workability_rule",
    "violation.tillage_depth_rule",
)

# Префікс ID → семантичний тип. Це не здогад: на 148 рядках залочених
# таблиць, де тип оголошено явно, префікс і оголошений тип не розійшлися
# НІ РАЗУ. Сторожа доводить цю тожсамість щоразу, а не покладається на
# добру волю.
_ТИП_ЗА_ПРЕФІКСОМ: Dict[str, str] = {
    "indicator": SemanticType.INDICATOR,
    "state": SemanticType.STATE,
    "condition": SemanticType.CONDITION,
    "exposure": SemanticType.EXPOSURE,
    "cause": SemanticType.CAUSE,
    "signal": SemanticType.SIGNAL,
    "practice": SemanticType.PRACTICE,
    "violation": SemanticType.VIOLATION,
    "action": SemanticType.ACTION,
    # `evidence` відображений на випадок майбутніх канонічних ID;
    # станом на цей коміт таких ID у каталогах немає жодного.
    "evidence": SemanticType.EVIDENCE,
    "force": SemanticType.FORCE,
    "loss": SemanticType.UNATTRIBUTED_LOSS,
    "domain": SemanticType.DOMAIN_TAG,
}

# Явні фінансові ролі, оголошені в залочених контрактах поіменно.
# `indicator.field_loss_envelope` лишається семантично INDICATOR.
_РОЛЬ_ПОІМЕННО: Dict[str, str] = {
    "indicator.field_loss_envelope": MoneyRole.ALLOCATION_ENVELOPE,
}


def _роль(canonical_id: str, semantic_type: str) -> str:
    поіменно = _РОЛЬ_ПОІМЕННО.get(canonical_id)
    if поіменно is not None:
        return поіменно
    if semantic_type == SemanticType.CAUSE:
        return MoneyRole.CAUSE_ELIGIBLE
    if semantic_type == SemanticType.FORCE:
        return MoneyRole.FORCE_ENVELOPE
    if semantic_type == SemanticType.UNATTRIBUTED_LOSS:
        return MoneyRole.UNATTRIBUTED_BUCKET
    return MoneyRole.NONE


def _запис(canonical_id: str, contract: str, lifecycle: str) -> CanonicalEntity:
    префікс = canonical_id.split(".", 1)[0]
    тип = _ТИП_ЗА_ПРЕФІКСОМ.get(префікс)
    if тип is None:
        raise ValueError(
            "префікс %r не має канонічного семантичного типу: %s"
            % (префікс, canonical_id))
    return CanonicalEntity(
        canonical_id=canonical_id,
        semantic_type=тип,
        source_contract=contract,
        lifecycle_state=lifecycle,
        historical_money_role=_роль(canonical_id, тип),
    )


class DuplicateCanonicalId(ValueError):
    """Один канонічний ID оголошено двічі. Двох тожсамостей бути не може."""


def build_registry(база, розширення) -> Dict[str, CanonicalEntity]:
    """Чиста збірка реєстру з двох переліків ID.

    Виділена з `_зібрати()` виправленням R01-B. Причина: червоний контроль
    першої редакції називався «дубль ID», а насправді викликав `_запис()` із
    невідомим префіксом — тобто перевіряв зовсім інше правило. Перевірку на
    дубль ніхто не проганяв ні разу. Тепер вона стоїть у чистій функції, яку
    сторожа кличе на СИНТЕТИЧНИХ переліках, не чіпаючи ні реєстру, ні даних.
    """
    вихід: Dict[str, CanonicalEntity] = {}
    # БАЗА — ACTIVE: ці сутності описують чинний продукт.
    for i in база:
        if i in вихід:
            raise DuplicateCanonicalId("дубль канонічного ID у базі: %s" % i)
        вихід[i] = _запис(i, BASE_CONTRACT, LifecycleState.ACTIVE)
    # РОЗШИРЕННЯ — REGISTER_ONLY: тожсамість залочена, до рантайму не
    # підключена. Наявність ID не активує числового ефекту (D01).
    for i in розширення:
        if i in вихід:
            raise DuplicateCanonicalId("колізія розширення з базою: %s" % i)
        вихід[i] = _запис(i, EXTENSION_CONTRACT, LifecycleState.REGISTER_ONLY)
    return вихід


def _зібрати() -> Dict[str, CanonicalEntity]:
    return build_registry(_БАЗА, _РОЗШИРЕННЯ)


_РЕЄСТР = types.MappingProxyType(_зібрати())

БАЗОВИЙ_КАТАЛОГ: frozenset = frozenset(_БАЗА)
РОЗШИРЕННЯ_БЛОКУ_5: frozenset = frozenset(_РОЗШИРЕННЯ)


# ── ЧИТАЛЬНЕ API ─────────────────────────────────────────────────────

def get_entity(canonical_id: str) -> CanonicalEntity:
    """Строгий пошук. Невідомий ID — помилка, а не вигадана сутність."""
    try:
        return _РЕЄСТР[canonical_id]
    except KeyError:
        raise UnknownCanonicalId(
            "канонічного ID немає в реєстрі: %r" % (canonical_id,)) from None


def find_entity(canonical_id: str) -> Optional[CanonicalEntity]:
    """Необовʼязковий пошук: явно названий, повертає None."""
    return _РЕЄСТР.get(canonical_id)


def has_entity(canonical_id: str) -> bool:
    return canonical_id in _РЕЄСТР


def all_entities() -> Tuple[CanonicalEntity, ...]:
    return tuple(_РЕЄСТР[i] for i in sorted(_РЕЄСТР))


def entities_by_type(semantic_type: str) -> Tuple[CanonicalEntity, ...]:
    if semantic_type not in ДОЗВОЛЕНІ_ТИПИ:
        raise ValueError("невідомий семантичний тип: %r" % (semantic_type,))
    return tuple(e for e in all_entities() if e.semantic_type == semantic_type)


def canonical_ids() -> frozenset:
    return frozenset(_РЕЄСТР)


def registry_counts() -> Dict[str, int]:
    return {
        "усього": len(_РЕЄСТР),
        "база": len(БАЗОВИЙ_КАТАЛОГ),
        "розширення": len(РОЗШИРЕННЯ_БЛОКУ_5),
        "колізій": len(БАЗОВИЙ_КАТАЛОГ & РОЗШИРЕННЯ_БЛОКУ_5),
    }
