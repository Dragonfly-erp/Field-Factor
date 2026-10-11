# -*- coding: utf-8 -*-
"""Світова наукова бібліотека відгуку · ОДИН авторитет, офлайн, без господарств.

ЩО ЦЕ ТАКЕ. Версійований реєстр СВІТОВИХ дослідницьких фактів про відгук
урожаю на генотип і на густоту стояння, плюс правила, за якими один такий
факт стає придатним до конкретного поле-сезону. Усе, що тут лежить, —
опубліковане; усе, що стосується господарства, лишається у приватних
даних і в цей файл не потрапляє.

ЧОТИРИ РЕЧІ, ЯКІ ЦЕЙ МОДУЛЬ РОБИТЬ.

    1. ЧИТАЄ реєстр `params/global_crop_response_evidence_v1.json`;
    2. ПЕРЕВІРЯЄ його: запис, оголошений виконуваним без напряму
       порівняння, без знаменника відсотка, без воріт культури й
       середовища або без джерела, реєстр відхиляє;
    3. ПІДБИРАЄ записи за АГРОНОМІЧНИМ контекстом поля — культура, водний
       режим, стан дефіциту в критичній фазі, позиція записаної норми
       щодо власної практики господарства. Країна в записі лишається
       провенансом і НЕ бере участі у підборі;
    4. ПЕРЕКЛАДАЄ опублікований контраст у відношення
       `R = очікуване при альтернативі / очікуване при записаному`, не
       втрачаючи орієнтації й знаменника.

ЧОГО ТУТ НЕ З'ЯВЛЯЄТЬСЯ. Жодного «за замовчуванням 3 %». Жодної
екстраполяції за межі опублікованого контрасту. Жодного переводу
насінин у рослини, кілограмів у насінини чи тренду за рік селекції в
ефект заміни названого гібрида. Жодного мережевого запиту в рантаймі.
"""
import io
import json
import os
import re

from app.core import evidence_runtime as E

ВЕРСІЯ = "screen03-global-evidence/1.0.0"
ФАЙЛ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "params",
                    "global_crop_response_evidence_v1.json")

# ── РОЛІ ЗАПИСУ ───────────────────────────────────────────────────────────
ВИКОНУВАНИЙ = "ELIGIBLE_EXECUTABLE_CONTRAST"
ЛИШЕ_КОНТЕКСТ = "CONTEXT_ONLY"
# ── ЕКСПЕРТНА МОДЕЛЬ ВІДГУКУ · ОКРЕМА РОЛЬ, А НЕ ПОСЛАБЛЕНА ПУБЛІКАЦІЯ ──
#
# Власник дозволив версійні ЕКСПЕРТНІ кількісні криві відгуку норми висіву
# з доказовістю LOW. Вони живуть у ЦЬОМУ ж авторитеті, щоб не зʼявилось
# другої бази, але мають власну роль і власні — СТРОГІШІ — ворота:
# опублікований запис доводить своє число таблицею плечей, а експертна
# модель мусить довести протилежне — що кожен її параметр ОГОЛОШЕНИЙ
# експертним і що жоден DOI не названий його оцінювачем.
ЕКСПЕРТНА_МОДЕЛЬ = "EXPERT_RESPONSE_MODEL"
РОЛІ = (ВИКОНУВАНИЙ, ЛИШЕ_КОНТЕКСТ, ЕКСПЕРТНА_МОДЕЛЬ)
# Якір експертної моделі — КОНТЕКСТ, а не оцінювач її параметрів.
ЯКІР_КОНТЕКСТУ = "ANCHOR_CONTEXT_ONLY_NOT_THE_ESTIMATOR_OF_THESE_PARAMETERS"
ЧУТЛИВІСТЬ_ЕКСПЕРТА = "EXPERT_SENSITIVITY_NOT_A_MEASURED_CONFIDENCE_INTERVAL"
СМУГА_ЯКІРНА = "EXPERT_BAND_ANCHORED_ON_SOURCE_ARMS_IN_THE_RECORDED_UNIT"
СМУГА_ПРАКТИКИ = "EXPERT_PRACTICE_BAND_IN_THE_RECORDED_UNIT_NO_SOURCE_ARMS"
КЛАСИ_СМУГИ = (СМУГА_ЯКІРНА, СМУГА_ПРАКТИКИ)
МІТКИ = ("low", "central", "high")

# ── ПІДТИПИ НАПРЯМУ D1 ────────────────────────────────────────────────────
ГЕНОТИП = "GENOTYPE"
ГУСТОТА = "SEEDING_DENSITY"

# ── ВИДИ ОПУБЛІКОВАНОГО ЕФЕКТУ ───────────────────────────────────────────
ВІДНОШЕННЯ = "RATIO_TREATMENT_OVER_CONTROL"
ТРЕНД_ЗА_РІК = "ABSOLUTE_DELTA_PER_BREEDING_YEAR"
# ТАБЛИЦЯ ПЛЕЧЕЙ · ДРУГА ФОРМА ЧИСЛОВОГО ДОКАЗУ.
#
# Перша редакція приймала виконуваний запис ЛИШЕ як одне пулове
# відношення. Справжній source-level доказ так не приходить: польовий
# факторний дослід публікує ТАБЛИЦЮ плечей — по врожаю на кожен рівень
# густоти, з власним LSD. Викласти її одним відношенням означало б або
# вибрати одне плече й замовчати решту, або видати один дослід за
# пʼятдесят окремих «джерел».
#
# Тому тут другий вид ефекту. Він нічого не послаблює: його гілка
# валідації вимагає БІЛЬШОГО за гілку відношення — самі плечі, оголошену
# опору, оголошену одиницю рівня й підставу значимості.
ТАБЛИЦЯ_ПЛЕЧЕЙ = "ARM_TABLE_OF_SIGNED_CONTRASTS"
ВИДИ_З_ЧИСЛОМ = (ВІДНОШЕННЯ, ТАБЛИЦЯ_ПЛЕЧЕЙ)

# ── ВОДНИЙ РЕЖИМ · із записів, не з вигаданого порога ────────────────────
БЕЗ_ПОЛИВУ = "RAINFED_NO_IRRIGATION_RECORD"
РЕЖИМ_НЕ_ЗАПИСАНИЙ = "WATER_REGIME_NOT_RECORDED"
ПОЛИВ = "IRRIGATED"
ФЕРТИГАЦІЯ = "FERTIGATED"

# ── ДЕФІЦИТ У КРИТИЧНІЙ ФАЗІ · класифікатор P1, не свій ──────────────────
ДЕФІЦИТ_ЄСТЬ = "CRITICAL_PHASE_WATER_DEFICIT_PRESENT"
ДЕФІЦИТ_НЕМА = "CRITICAL_PHASE_WATER_DEFICIT_ABSENT"
ДЕФІЦИТ_НЕВІДОМО = "CRITICAL_PHASE_WATER_DEFICIT_UNKNOWN"

# ── ПОЗИЦІЯ ЗАПИСАНОЇ НОРМИ ЩОДО ВЛАСНОЇ ПРАКТИКИ ГОСПОДАРСТВА ───────────
# Контроль джерела — «густота, найближча до місцевої практики». Тому
# відповідь на питання «чи записана норма мапиться на контроль» дають
# ВЛАСНІ записи господарства тієї самої культури того самого сезону, а не
# зовнішній регіональний орієнтир.
НА_ПРАКТИЦІ_АБО_НИЖЧЕ = "AT_OR_BELOW_LOCAL_PRACTICE"
ВИЩЕ_ПРАКТИКИ = "ABOVE_LOCAL_PRACTICE"
ПРАКТИКА_НЕ_ВСТАНОВЛЕНА = "LOCAL_PRACTICE_NOT_ESTABLISHED"

# ── КЛАСИ ОДИНИЦІ НОРМИ ВИСІВУ · чотири РІЗНІ виміри ────────────────────
# Насінини, тисячі насінин, кілограми й фактично отримані рослини — це не
# одне число в різних обгортках. Перевідного правила між ними тут немає.
НАСІНИН_ГА = "SEEDS_PER_HA"
ТИС_НАСІНИН_ГА = "THOUSAND_SEEDS_PER_HA"
НАСІНИН_М2 = "SEEDS_PER_M2"
КГ_ГА = "KG_PER_HA"
РОСЛИН_ГА = "ESTABLISHED_PLANTS_PER_HA"
БЕЗ_ОДИНИЦІ = "UNQUALIFIED"
НЕ_РОЗІБРАНО = "UNPARSEABLE"

# Класи, зведені до спільної шкали «кількість насінин на гектар». Це
# десятковий префікс того самого виміру, а не агрономічний перевід.
ШКАЛА_НАСІНИН = {НАСІНИН_ГА: 1.0, ТИС_НАСІНИН_ГА: 1000.0,
                  НАСІНИН_М2: 10000.0}

# Класи, у яких експертна модель узагалі має право оголосити смугу: та
# сама одиниця, у якій лежить запис господарства, і жодного переводу.
КЛАСИ_ОДИНИЦІ = (НАСІНИН_ГА, ТИС_НАСІНИН_ГА, НАСІНИН_М2, КГ_ГА, РОСЛИН_ГА)

# ── ЧОМУ ЗАПИС НЕ ПІДІЙШОВ ───────────────────────────────────────────────
ІНШИЙ_ПІДТИП = "RECORD_IS_FOR_ANOTHER_D1_SUBTYPE"
КУЛЬТУРА_НЕ_ТА = "RECORD_IS_FOR_ANOTHER_CROP_GROUP"
КУЛЬТУРА_НЕ_ВІДОБРАЖЕНА = "RECORDED_CROP_NAME_IS_NOT_MAPPED_TO_A_CROP_GROUP"
РЕЖИМ_НЕ_ТОЙ = "FIELD_WATER_REGIME_IS_OUTSIDE_THE_SOURCE_GATE"
РЕЖИМ_ВИКЛЮЧЕНО = "FIELD_WATER_REGIME_IS_EXPLICITLY_EXCLUDED_BY_THE_SOURCE"
БРАКУЄ_КОНТЕКСТУ = "REQUIRED_AGRONOMIC_CONTEXT_KEY_IS_NOT_ESTABLISHED"
БРАКУЄ_ЗАПИСУ = "REQUIRED_FARM_RECORD_IS_ABSENT"
МАПІНГ_НЕ_НА_КОНТРОЛЬ = "RECORDED_PRACTICE_DOES_NOT_MAP_TO_THE_SOURCE_CONTROL"
ЛИШЕ_КОНТЕКСТНИЙ = "RECORD_IS_CONTEXT_ONLY_AND_CARRIES_NO_TRANSFERABLE_NUMBER"
ПОЗА_ОПОРОЮ = "RECORDED_RATE_LIES_OUTSIDE_THE_TESTED_SUPPORT_OF_THE_SOURCE"
ОДИНИЦЯ_НЕ_НА_ШКАЛІ = "RECORDED_UNIT_CANNOT_BE_PLACED_ON_THE_SOURCE_SCALE"
# ТРИ РІЗНІ СТАНИ, А НЕ ОДИН НУЛЬ.
#
# Я прирівняв «|Δ| менше за LSD» до нуля й віддавав відношення рівно
# 1.0. Це статистична помилка: НЕвідхилення значимості не доводить, що
# ефект нульовий. Воно означає рівно одне — дослід НЕ ЗМІГ виявити
# різницю, менша за його власну роздільну здатність. Доведена
# еквівалентність — окреме твердження, якого це джерело не робило, бо
# equivalence-тесту в ньому немає.
НЕ_ВИЯВЛЕНО_ЕФЕКТУ = "NO_EFFECT_DETECTED_WITHIN_THE_SOURCE_RESOLUTION"
ЕКВІВАЛЕНТНІСТЬ_НЕ_ДОВЕДЕНА = "EQUIVALENCE_WAS_NOT_TESTED_BY_THIS_SOURCE"
ПОСІВ_НЕ_СТОЯННЯ = "SOWN_SEEDS_ARE_AN_UPPER_BOUND_ON_THE_STAND_NOT_THE_STAND"

_КЕШ = {}


def _читати(шлях=ФАЙЛ):
    with io.open(шлях, encoding="utf-8") as ф:
        return json.load(ф)


def реєстр(шлях=ФАЙЛ, перечитати=False):
    """Реєстр світових доказів. Читається один раз на процес."""
    if перечитати or шлях not in _КЕШ:
        _КЕШ[шлях] = _читати(шлях)
    return _КЕШ[шлях]


# ── ПЕРЕВІРКА СХЕМИ · виконуваний запис без знаменника не живе ───────────

ОБОВʼЯЗКОВІ_ДЖЕРЕЛА = ("authors", "year", "title", "journal", "doi",
                        "publication_type", "design")


def перевірити(дані=None):
    """Проблеми реєстру. Порожній список — реєстр придатний до рантайму."""
    дані = дані if дані is not None else реєстр()
    проблеми = []
    якщо = проблеми.append
    if not str(дані.get("schema") or "").startswith(
            "fieldfactor.global-crop-response-evidence/"):
        якщо({"where": "schema", "problem": "UNKNOWN_REGISTRY_SCHEMA"})
    if дані.get("farm_data_present"):
        якщо({"where": "farm_data_present",
              "problem": "FARM_DATA_MUST_NEVER_LIVE_IN_THE_WORLD_REGISTRY"})
    if дані.get("runtime_network_access"):
        якщо({"where": "runtime_network_access",
              "problem": "RUNTIME_MUST_NOT_DEPEND_ON_A_LIVE_QUERY"})
    карта = ((дані.get("crop_groups") or {}).get("map") or {})
    if not карта:
        якщо({"where": "crop_groups.map", "problem": "CROP_GROUP_MAP_EMPTY"})
    ідентифікатори = set()
    for запис in дані.get("records") or ():
        ід = запис.get("evidence_id")
        if not ід:
            якщо({"where": "records", "problem": "RECORD_WITHOUT_EVIDENCE_ID"})
            continue
        if ід in ідентифікатори:
            якщо({"where": ід, "problem": "DUPLICATE_EVIDENCE_ID"})
        ідентифікатори.add(ід)
        if запис.get("subtype") not in (ГЕНОТИП, ГУСТОТА):
            якщо({"where": ід, "problem": "UNKNOWN_D1_SUBTYPE"})
        if запис.get("role") not in РОЛІ:
            якщо({"where": ід, "problem": "UNKNOWN_RESEARCH_ROLE"})
        if not запис.get("overlap_claim_id"):
            якщо({"where": ід, "problem": "OVERLAP_CLAIM_ID_MISSING"})
        if запис.get("role") == ЕКСПЕРТНА_МОДЕЛЬ:
            # Експертна модель НЕ має одного джерела — і не вдає, що має.
            # Її ворота перевіряють інше: чи параметр підписаний як
            # експертний, чи якір оголошений лише контекстом і чи
            # невизначеність названа чутливістю, а не інтервалом оцінки.
            проблеми.extend(_перевірити_експерта(ід, запис))
            continue
        джерело = запис.get("source") or {}
        for поле in ОБОВʼЯЗКОВІ_ДЖЕРЕЛА:
            if джерело.get(поле) in (None, "", []):
                якщо({"where": ід, "problem": "SOURCE_FIELD_MISSING",
                      "field": поле})
        if not (запис.get("verified") or {}).get("date"):
            якщо({"where": ід, "problem": "RECORD_NEVER_VERIFIED"})
        ефект = запис.get("effect") or {}
        ворота = запис.get("gates") or {}
        if запис.get("role") != ВИКОНУВАНИЙ:
            # Контекстний запис не має права нести активоване число.
            if ефект.get("kind") in ВИДИ_З_ЧИСЛОМ and ефект.get(
                    "ratio_treatment_over_control") is not None:
                якщо({"where": ід,
                      "problem": "CONTEXT_ONLY_RECORD_CARRIES_AN_ACTIVE_"
                                 "RATIO"})
            continue
        # ── ворота виконуваного запису ───────────────────────────────────
        if ефект.get("kind") not in ВИДИ_З_ЧИСЛОМ:
            якщо({"where": ід, "problem": "EXECUTABLE_RECORD_WITHOUT_A_"
                                          "TRANSFERABLE_EFFECT_KIND"})
        таблиця = ефект.get("kind") == ТАБЛИЦЯ_ПЛЕЧЕЙ
        if таблиця:
            проблеми.extend(_перевірити_плечі(ід, запис))
        elif not isinstance(ефект.get("ratio_treatment_over_control"),
                            (int, float)):
            якщо({"where": ід, "problem": "EXECUTABLE_RECORD_WITHOUT_A_RATIO"})
        if not ефект.get("orientation"):
            якщо({"where": ід, "problem": "EFFECT_ORIENTATION_MISSING"})
        if not ефект.get("percent_of"):
            якщо({"where": ід, "problem": "PERCENT_DENOMINATOR_MISSING"})
        if not ефект.get("denominator"):
            якщо({"where": ід, "problem": "EFFECT_DENOMINATOR_NOT_DESCRIBED"})
        if ефект.get("is_a_percent_of_a_yield_gap"):
            якщо({"where": ід,
                  "problem": "A_PERCENT_OF_A_YIELD_GAP_IS_NOT_A_PERCENT_OF_"
                             "YIELD"})
        if ефект.get("is_a_per_year_trend"):
            якщо({"where": ід,
                  "problem": "A_PER_YEAR_BREEDING_TREND_IS_NOT_AN_EXECUTABLE_"
                             "SUBSTITUTION_CONTRAST"})
        if not ворота.get("crop_group"):
            якщо({"where": ід, "problem": "CROP_GATE_MISSING"})
        if not ворота.get("water_regime"):
            якщо({"where": ід, "problem": "ENVIRONMENT_GATE_MISSING"})
        if not ворота.get("requires_context_keys"):
            якщо({"where": ід, "problem": "NO_REQUIRED_CONTEXT_KEYS"})
        if запис.get("subtype") == ГУСТОТА:
            мапінг = запис.get("mapping") or {}
            # No source rate/stand treatment arms or source-to-farm
            # agroclimatic matching: a pooled meta-average cannot become
            # this field's numerical response.
            if not all(мапінг.get(k) is not None for k in (
                    "source_control_population", "source_treatment_population",
                    "source_population_unit")):
                якщо({"where": ід,
                      "problem": "DENSITY_SOURCE_TREATMENT_MAGNITUDE_UNKNOWN"})
            if not ворота.get("source_agroclimatic_match_rule"):
                якщо({"where": ід,
                      "problem": "DENSITY_SOURCE_ENVIRONMENT_NOT_MATCHED"})
        if запис.get("subtype") == ГУСТОТА and not (
                ворота.get("recorded_practice_must_map_to")):
            якщо({"where": ід,
                  "problem": "DENSITY_RECORD_WITHOUT_A_COMPARATOR_MAPPING_"
                             "RULE"})
        if (запис.get("mapping") or {}).get(
                "linear_scaling_to_an_arbitrary_density_change_permitted"):
            якщо({"where": ід,
                  "problem": "ARBITRARY_LINEAR_SCALING_IS_NOT_PERMITTED"})
        невизначеність = запис.get("uncertainty") or {}
        if невизначеність.get("central") is not None and не_число(
                невизначеність.get("central")):
            якщо({"where": ід, "problem": "UNCERTAINTY_CENTRAL_IS_NOT_A_"
                                          "NUMBER"})
        if not невизначеність.get("type"):
            якщо({"where": ід, "problem": "UNCERTAINTY_TYPE_NOT_DECLARED"})
    return проблеми


def _перевірити_експерта(ід, запис):
    """Ворота ЕКСПЕРТНОЇ моделі. Строгіші, не слабші за публікацію.

    Опублікований запис доводить число таблицею плечей. Експертна модель
    числа з джерела НЕ має, тому мусить довести протилежне: що кожен її
    параметр оголошений ЕКСПЕРТНИМ, що жоден якір не названий оцінювачем,
    що невизначеність названа чутливістю припущення, а не інтервалом
    оцінки, і що смуга стоїть у ТІЙ САМІЙ одиниці, у якій лежить запис
    господарства — бо саме так і народжується вигадане число насінин із
    кілограмів.
    """
    проблеми = []
    якщо = проблеми.append
    if запис.get("evidence_strength") != "LOW":
        якщо({"where": ід, "problem": "EXPERT_MODEL_MUST_DECLARE_LOW"})
    if запис.get("origin_type") != "EXPERT_MODEL":
        якщо({"where": ід, "problem": "EXPERT_MODEL_ORIGIN_NOT_DECLARED"})
    if запис.get("source"):
        якщо({"where": ід,
              "problem": "EXPERT_MODEL_MUST_NOT_CARRY_A_SOURCE_BLOCK_AS_"
                         "IF_IT_ESTIMATED_THE_PARAMETERS"})
    основа = запис.get("rate_basis") or {}
    if основа.get("unit_class") not in КЛАСИ_ОДИНИЦІ:
        якщо({"where": ід,
              "problem": "EXPERT_MODEL_WITHOUT_A_RATE_UNIT_CLASS"})
    if not основа.get("why_this_unit"):
        якщо({"where": ід,
              "problem": "EXPERT_MODEL_UNIT_CHOICE_NOT_EXPLAINED"})
    смуга = запис.get("indicative_band") or {}
    for поле in ("low", "centre", "high"):
        if не_число(смуга.get(поле)):
            якщо({"where": ід, "problem": "EXPERT_BAND_BOUND_MISSING",
                  "field": поле})
    if not any(не_число(смуга.get(п)) for п in ("low", "centre", "high")):
        if not смуга["low"] <= смуга["centre"] <= смуга["high"]:
            якщо({"where": ід, "problem": "EXPERT_BAND_IS_NOT_ORDERED"})
    if смуга.get("band_basis") not in КЛАСИ_СМУГИ:
        якщо({"where": ід, "problem": "EXPERT_BAND_BASIS_NOT_DECLARED"})
    if смуга.get("unit_class") != основа.get("unit_class"):
        якщо({"where": ід,
              "problem": "EXPERT_BAND_UNIT_DOES_NOT_MATCH_THE_RATE_BASIS"})
    if смуга.get("band_is_a_universal_optimum") is not False:
        якщо({"where": ід,
              "problem": "EXPERT_BAND_MUST_DENY_BEING_A_UNIVERSAL_OPTIMUM"})
    if not смуга.get("why"):
        якщо({"where": ід, "problem": "EXPERT_BAND_WITHOUT_A_REASON"})
    крива = запис.get("response_curve") or {}
    if крива.get("uncertainty_kind") != ЧУТЛИВІСТЬ_ЕКСПЕРТА:
        якщо({"where": ід,
              "problem": "EXPERT_CURVE_UNCERTAINTY_NOT_DECLARED_A_"
                         "SENSITIVITY"})
    if крива.get("k_is_an_expert_parameter") is not True:
        якщо({"where": ід,
              "problem": "EXPERT_CURVE_PARAMETER_NOT_LABELLED_EXPERT"})
    if крива.get("k_was_not_estimated_by_any_cited_source") is not True:
        якщо({"where": ід,
              "problem": "EXPERT_CURVE_DOES_NOT_DISCLAIM_SOURCE_ESTIMATION"})
    for бік in ("k_below_centre", "k_above_centre"):
        к = крива.get(бік) or {}
        if sorted(к) != sorted(МІТКИ):
            якщо({"where": ід, "field": бік,
                  "problem": "EXPERT_CURVE_SIDE_WITHOUT_THREE_BOUNDS"})
            continue
        if any(не_число(к[м]) for м in МІТКИ):
            якщо({"where": ід, "field": бік,
                  "problem": "EXPERT_CURVE_BOUND_NOT_A_NUMBER"})
            continue
        if not к["low"] <= к["central"] <= к["high"]:
            якщо({"where": ід, "field": бік,
                  "problem": "EXPERT_CURVE_BOUNDS_NOT_ORDERED"})
        if к["low"] < 0:
            якщо({"where": ід, "field": бік,
                  "problem": "EXPERT_CURVE_PENALTY_IS_NEGATIVE"})
    якорі = запис.get("source_anchors")
    if not якорі:
        якщо({"where": ід,
              "problem": "EXPERT_MODEL_WITHOUT_A_SINGLE_SOURCE_ANCHOR"})
    for я in якорі or ():
        if я.get("role") != ЯКІР_КОНТЕКСТУ:
            якщо({"where": ід, "field": я.get("url") or я.get("doi"),
                  "problem": "ANCHOR_NOT_TYPED_AS_CONTEXT_ONLY"})
        if not я.get("url"):
            якщо({"where": ід, "problem": "ANCHOR_WITHOUT_A_STABLE_URL"})
        if not я.get("transfer_limit"):
            якщо({"where": ід, "field": я.get("url"),
                  "problem": "ANCHOR_WITHOUT_A_TRANSFER_LIMIT"})
    for страта in запис.get("condition_strata") or ():
        if страта.get("shift_is_an_expert_assumption") is not True:
            якщо({"where": ід, "field": страта.get("driver"),
                  "problem": "CONDITION_SHIFT_NOT_LABELLED_EXPERT"})
        if страта.get("extrapolation_outside_the_named_range") != (
                "CLAMPED_NOT_EXTENDED"):
            якщо({"where": ід, "field": страта.get("driver"),
                  "problem": "CONDITION_SHIFT_ALLOWS_SILENT_EXTRAPOLATION"})
        if not (страта.get("shift_points") or ()):
            якщо({"where": ід, "field": страта.get("driver"),
                  "problem": "CONDITION_SHIFT_WITHOUT_POINTS"})
    return проблеми


def _перевірити_плечі(ід, запис):
    """Ворота ТАБЛИЦІ ПЛЕЧЕЙ · строгіші за ворота одного відношення.

    Кожне плече мусить нести знакову дельту, свій знаменник і підставу
    значимості. Без оголошеної опори таблиця не має права виконуватись:
    інакше перше ж поле поза дослідженим діапазоном отримає число, якого
    дослід не міряв.
    """
    ефект = запис.get("effect") or {}
    мапінг = запис.get("mapping") or {}
    проблеми = []
    якщо = проблеми.append
    поверхні = ефект.get("arms_by_row_spacing_cm") or ефект.get("arms") or {}
    if not isinstance(поверхні, dict) or not поверхні:
        якщо({"where": ід, "problem": "ARM_TABLE_WITHOUT_ARMS"})
        return проблеми
    опора = ефект.get("tested_support") or {}
    if not опора:
        якщо({"where": ід, "problem": "ARM_TABLE_WITHOUT_A_DECLARED_SUPPORT"})
    if not ефект.get("source_unit_of_the_rate"):
        якщо({"where": ід, "problem": "ARM_TABLE_WITHOUT_A_DECLARED_RATE_UNIT"})
    if not (запис.get("uncertainty") or {}).get("type"):
        якщо({"where": ід, "problem": "ARM_TABLE_WITHOUT_AN_UNCERTAINTY_TYPE"})
    if мапінг.get("sown_seeds_equal_established_stand"):
        якщо({"where": ід,
              "problem": "ARM_TABLE_CLAIMS_SOWN_SEEDS_ARE_THE_STAND"})
    if мапінг.get("interpolation_between_tested_steps_permitted"):
        якщо({"where": ід,
              "problem": "ARM_TABLE_PERMITS_INTERPOLATION_BETWEEN_STEPS"})
    for імʼя, поверхня in поверхні.items():
        плечі = (поверхня or {}).get("arms") if isinstance(поверхня, dict) \
            else поверхня
        if not плечі:
            якщо({"where": ід, "problem": "ARM_SURFACE_WITHOUT_ARMS",
                  "surface": імʼя})
            continue
        for плече in плечі:
            for ключ in ("delta_yield_t_ha", "denominator_yield_t_ha",
                         "significant_at_lsd5", "direction"):
                if плече.get(ключ) is None:
                    якщо({"where": ід, "problem": "ARM_FIELD_MISSING",
                          "surface": імʼя, "field": ключ})
    return проблеми


def не_число(x):
    return not isinstance(x, (int, float)) or isinstance(x, bool)


# ── КУЛЬТУРА → НАУКОВА ГРУПА ─────────────────────────────────────────────

def група_культури(назва, дані=None):
    """Наукова група записаної культури, або `None`. Родини не вгадуються."""
    дані = дані if дані is not None else реєстр()
    карта = ((дані.get("crop_groups") or {}).get("map") or {})
    ключ = " ".join(str(назва or "").strip().lower().split())
    return карта.get(ключ)


# ── ОДИНИЦЯ НОРМИ ВИСІВУ · чотири різні виміри, без переводу ────────────

_ЧИСЛО = re.compile(r"-?\d+(?:[.,]\d+)?")

_ОДИНИЦІ = (
    (РОСЛИН_ГА, ("рослин/га", "рослин на га", "рослин га", "plants/ha",
                 "plants per ha", "стояння")),
    (ТИС_НАСІНИН_ГА, ("тис.нас", "тис нас", "тис. нас", "тис. шт/га", "тис.шт/га", "тис шт/га", "тис. шт", "тис.шт", "тис/га", "тис. /га",
                      "тис./га", "thousand seeds", "тис. насінин")),
    (НАСІНИН_М2, ("насінин/м2", "нас/м2", "насінин на м2", "seeds/m2",
                  "шт/м2")),
    (НАСІНИН_ГА, ("насінин/га", "нас/га", "насінин на га", "seeds/ha",
                  "seeds per ha", "шт/га")),
    (КГ_ГА, ("кг/га", "кг на га", "kg/ha", "kg per ha", "ц/га")),
)


def одиниця_норми(значення):
    """Що саме записано в нормі висіву. Нічого не домислюється.

    ЧОТИРИ РІЗНІ ВИМІРИ. Насінини на гектар, тисячі насінин на гектар,
    кілограми на гектар і ФАКТИЧНО отримані рослини на гектар — це чотири
    різні речі. Схожість чисел між ними не є перевідним правилом, маса
    тисячі насінин і схожість у продукті не записані, тому ні кілограми в
    насінини, ні норма висіву в стояння тут не переводяться.
    """
    if значення is None:
        return {"value": None, "unit_class": None, "unit_text": None,
                "seeds_per_ha_scale": None,
                "why": "no seeding rate in the operation journal"}
    if isinstance(значення, (int, float)) and not isinstance(значення, bool):
        return {"value": float(значення), "unit_class": БЕЗ_ОДИНИЦІ,
                "unit_text": None, "seeds_per_ha_scale": None,
                "why": "the journal records a bare number with no unit: what "
                       "it counts is not stated"}
    текст = " ".join(str(значення).strip().lower().split())
    if not текст:
        return {"value": None, "unit_class": None, "unit_text": None,
                "seeds_per_ha_scale": None, "why": "empty seeding rate"}
    знайдено = _ЧИСЛО.search(текст.replace(" ", " "))
    число = float(знайдено.group(0).replace(",", ".")) if знайдено else None
    клас = None
    for імʼя, маркери in _ОДИНИЦІ:
        if any(м in текст for м in маркери):
            клас = імʼя
            break
    if клас is None:
        # A numeric value with an unknown TEXT unit (e.g. "47,8мішк")
        # is not a comparable bare seeding rate. Bare numbers remain
        # LOW-confidence and are compared within their original column only.
        стороння_одиниця = bool(re.search(r"[a-zа-яіїєґ]", текст, re.I))
        клас = (НЕ_РОЗІБРАНО if число is None or стороння_одиниця
                else БЕЗ_ОДИНИЦІ)
    return {
        "value": число,
        "unit_class": клас,
        "unit_text": текст,
        "seeds_per_ha_scale": ШКАЛА_НАСІНИН.get(клас),
        "why": (None if число is not None else
                "the recorded seeding rate carries no readable number"),
        "seed_count_is_not_a_plant_stand": True,
        "kg_per_ha_was_not_converted_to_seeds": True,
    }


def порівнянні_норми(записи):
    """Норми, які МОЖНА поставити в один ряд · спільна шкала насінин.

    Порівнюються лише записи того самого класу одиниці. Клас без
    оголошеної одиниці порівнюється лише з таким самим класом, і це
    ОГОЛОШЕНЕ припущення про одну колонку журналу, а не перевід одиниць.
    """
    за_класом = {}
    for ід, сире in записи:
        розбір = одиниця_норми(сире)
        клас, число = розбір["unit_class"], розбір["value"]
        if клас in (None, НЕ_РОЗІБРАНО, РОСЛИН_ГА) or число is None:
            continue
        масштаб = розбір["seeds_per_ha_scale"]
        шкала = (число * масштаб) if масштаб else число
        за_класом.setdefault(клас, []).append((ід, число, шкала))
    return за_класом


# ── ПІДБІР ЗАПИСІВ ЗА АГРОНОМІЧНИМ КОНТЕКСТОМ ───────────────────────────

def підібрати(підтип, контекст, дані=None):
    """Виконувані й контекстні записи для цього підтипу й цього контексту.

    Повертає `(виконувані, контекстні, відхилені)`. Відхилення завжди
    несе ПРИЧИНУ: тихого «нічого не знайшлось» тут не буває.
    """
    дані = дані if дані is not None else реєстр()
    виконувані, контекстні, відхилені = [], [], []
    for запис in дані.get("records") or ():
        причина = _чому_не(запис, підтип, контекст)
        if причина is None:
            if запис.get("role") == ВИКОНУВАНИЙ:
                виконувані.append(запис)
            else:
                контекстні.append(запис)
            continue
        if причина["reason"] == ЛИШЕ_КОНТЕКСТНИЙ:
            контекстні.append(запис)
        відхилені.append(причина)
    return виконувані, контекстні, відхилені


def _чому_не(запис, підтип, контекст):
    ід = запис.get("evidence_id")
    ворота = запис.get("gates") or {}
    якщо = lambda причина, **д: dict(  # noqa: E731 — короткий конструктор
        {"evidence_id": ід, "reason": причина}, **д)
    if запис.get("subtype") != підтип:
        return якщо(ІНШИЙ_ПІДТИП, record_subtype=запис.get("subtype"),
                    asked_for=підтип)
    група = контекст.get("crop_group")
    if група is None:
        return якщо(КУЛЬТУРА_НЕ_ВІДОБРАЖЕНА,
                    recorded_crop=контекст.get("crop"))
    if група not in (ворота.get("crop_group") or ()):
        return якщо(КУЛЬТУРА_НЕ_ТА, field_crop_group=група,
                    record_crop_group=ворота.get("crop_group"))
    режим = контекст.get("water_regime")
    if режим in (ворота.get("water_regime_excluded") or ()):
        return якщо(РЕЖИМ_ВИКЛЮЧЕНО, field_water_regime=режим)
    if режим not in (ворота.get("water_regime") or ()):
        return якщо(РЕЖИМ_НЕ_ТОЙ, field_water_regime=режим,
                    record_water_regime=ворота.get("water_regime"))
    for ключ in ворота.get("requires_context_keys") or ():
        if контекст.get(ключ) in (None, "", ПРАКТИКА_НЕ_ВСТАНОВЛЕНА):
            return якщо(БРАКУЄ_КОНТЕКСТУ, context_key=ключ,
                        context_value=контекст.get(ключ))
    for ключ in ворота.get("requires_recorded") or ():
        if контекст.get(ключ) in (None, ""):
            return якщо(БРАКУЄ_ЗАПИСУ, record_key=ключ)
    мапінг = ворота.get("recorded_practice_must_map_to")
    if мапінг == "CONTROL" and контекст.get(
            "local_practice_rank") != НА_ПРАКТИЦІ_АБО_НИЖЧЕ:
        return якщо(МАПІНГ_НЕ_НА_КОНТРОЛЬ,
                    local_practice_rank=контекст.get("local_practice_rank"),
                    source_control=(запис.get("source") or {}).get(
                        "comparator_control"),
                    why="the source excluded densities below its own control, "
                        "so it carries no evidence for a density already at "
                        "or above comparable local practice")
    if запис.get("role") != ВИКОНУВАНИЙ:
        return якщо(ЛИШЕ_КОНТЕКСТНИЙ,
                    why=(запис.get("mapping") or {}).get("why_context_only"))
    return None


# ── ПЕРЕКЛАД ОПУБЛІКОВАНОГО КОНТРАСТУ В R ───────────────────────────────

def відношення(запис, записане_це="CONTROL"):
    """`R = очікуване при альтернативі / очікуване при записаному`.

    ОРІЄНТАЦІЯ НЕ ГУБИТЬСЯ. Джерело публікує `treated / control`. Якщо
    записана практика господарства мапиться на КОНТРОЛЬ, то R — це саме
    опубліковане відношення. Якщо вона мапиться на ОБРОБКУ, напрям
    обертається (`1 / R`), і це окреме твердження, а не те саме число.
    """
    ефект = запис.get("effect") or {}
    опубліковане = ефект.get("ratio_treatment_over_control")
    if ефект.get("kind") not in ВИДИ_З_ЧИСЛОМ or не_число(опубліковане):
        return {"ratio_alternative_over_recorded": None,
                "why": "this record publishes no transferable ratio",
                "effect_kind": ефект.get("kind")}
    опубліковане = float(опубліковане)
    if записане_це == "CONTROL":
        r = опубліковане
        орієнтація = "RECORDED_PRACTICE_IS_THE_SOURCE_CONTROL"
    elif записане_це == "TREATMENT":
        if опубліковане == 0:
            return {"ratio_alternative_over_recorded": None,
                    "why": "published ratio of zero cannot be inverted"}
        r = 1.0 / опубліковане
        орієнтація = "RECORDED_PRACTICE_IS_THE_SOURCE_TREATMENT_INVERTED"
    else:
        return {"ratio_alternative_over_recorded": None,
                "why": "the recorded practice maps to neither arm of this "
                       "contrast"}
    return {
        "ratio_alternative_over_recorded": round(r, 6),
        "published_ratio_treatment_over_control": опубліковане,
        "published_percent": ефект.get("percent"),
        "percent_of": ефект.get("percent_of"),
        "published_orientation": ефект.get("orientation"),
        "recorded_practice_maps_to": записане_це,
        "applied_orientation": орієнтація,
        "denominator": ефект.get("denominator"),
        "inverted": записане_це == "TREATMENT",
        "percent_of_a_yield_gap": False,
    }


def конверт_плечей(запис, норма, клас_одиниці, сходість=None):
    """Знакова відповідь ТАБЛИЦІ ПЛЕЧЕЙ на записану норму господарства.

    ЩО САМЕ ТУТ ВІДБУВАЄТЬСЯ. Плечі індексовані густотою СТОЯННЯ, а
    господарство записує НОРМУ ВИСІВУ. Це різні величини, і перевідного
    коефіцієнта тут немає: посіяні насінини — лише ВЕРХНЯ межа стояння.
    Тому замість вигаданої сходості повертається конверт:

      · `stand_upper_bound` — стояння при 100 % сходості, тобто сама норма;
      · плечі, застосовні САМЕ при цій верхній межі;
      · плечі, застосовні при будь-якому стоянні від найнижчого
        дослідженого рівня до цієї межі;
      · знаковий конверт лише з тих плечей, які джерело оголосило
        ЗНАЧИМИМИ за власним LSD.

    Якщо сходість справді виміряна, викликач передає її, і конверт
    звужується до одного рівня. Без неї точкового числа не буває.

    Нуль тут — РЕЗУЛЬТАТ. Коли жодне застосовне плече не значиме,
    відповідь — «немає матеріального ефекту», а не відмова.
    """
    ефект = запис.get("effect") or {}
    if ефект.get("kind") != ТАБЛИЦЯ_ПЛЕЧЕЙ:
        return {"state": "RECORD_IS_NOT_AN_ARM_TABLE",
                "effect_kind": ефект.get("kind")}
    масштаб = ШКАЛА_НАСІНИН.get(клас_одиниці)
    if масштаб is None or не_число(норма):
        return {"state": ОДИНИЦЯ_НЕ_НА_ШКАЛІ,
                "recorded_unit_class": клас_одиниці,
                "scale_known_for": sorted(ШКАЛА_НАСІНИН),
                "why": "the recorded rate cannot be expressed on the seed "
                       "scale, so it cannot be compared with a stand at all"}
    насінин = float(норма) * масштаб
    опора = ефект.get("tested_support") or {}
    низ = опора.get("min_tested_plants_per_ha")
    верх = опора.get("max_tested_plants_per_ha")
    стояння_межа = насінин if сходість is None else насінин * float(сходість)
    if низ is not None and стояння_межа < низ:
        return {"state": ПОЗА_ОПОРОЮ, "sown_seeds_per_ha": насінин,
                "stand_upper_bound_plants_per_ha": стояння_межа,
                "tested_support_plants_per_ha": [низ, верх],
                "side": "BELOW", "emergence_measured": сходість is not None,
                "why": "even at full emergence this stand is below the "
                       "lowest density the source tested"}
    if верх is not None and (сходість is not None and стояння_межа > верх):
        return {"state": ПОЗА_ОПОРОЮ, "sown_seeds_per_ha": насінин,
                "stand_plants_per_ha": стояння_межа,
                "tested_support_plants_per_ha": [низ, верх],
                "side": "ABOVE", "emergence_measured": True,
                "why": "the measured stand is above the highest density the "
                       "source tested"}
    стеля = min(стояння_межа, верх) if верх is not None else стояння_межа
    # Ключ поверхні НЕ прив'язаний до міжряддя. Міжряддя — фактор ОДНОГО
    # досліду, а не властивість таблиці плечей: інший факторний дослід
    # може класти свої плечі на іншу поверхню (маргінальний ефект,
    # гібрид, строк сівби). Тому тут читається те саме, що й у
    # валідатора: спершу іменована поверхня міжрядь, інакше загальна.
    поверхні = (ефект.get("arms_by_row_spacing_cm")
                or ефект.get("arms") or {})
    при_межі, у_діапазоні = [], []
    for імʼя, поверхня in sorted(поверхні.items()):
        for плече in (поверхня or {}).get("arms") or ():
            звідки = плече.get("from_plants_per_ha")
            куди = плече.get("to_plants_per_ha")
            if звідки is None or куди is None:
                continue
            запис_плеча = dict(плече, surface=імʼя)
            # УСІ плечі таблиці лежать у дослідженій опорі за побудовою.
            # Обмежувати їх стоянням поля не можна: питання «що дасть
            # зміна густоти» саме й означає рух ВГОРУ від того рівня, де
            # поле стоїть, тобто `куди` має право перевищувати стеля.
            у_діапазоні.append(запис_плеча)
            if abs(звідки - стеля) < 1e-6:
                при_межі.append(запис_плеча)
    # ── РІШЕННЯ БЕРЕТЬСЯ ВІД ТОГО РІВНЯ, ДЕ ПОЛЕ СТОЇТЬ ─────────────────
    #
    # Перша редакція брала НАЙВИГІДНІШЕ плече з усього припустимого
    # діапазону. Для поля, яке сіє 78 тис., це означало плече «від 50
    # тис. угору» — тобто обіцянку приросту, якого там немає, бо поле вже
    # стоїть набагато вище. Саме про цю підміну й попереджав Власник.
    #
    # Тому вирішальні плечі — ті, що починаються з НАЙВИЩОГО дослідженого
    # рівня, який не перевищує стояння поля. Решта лишається окремо
    # названою ЧУТЛИВІСТЮ на випадок, коли стояння справді нижче, і
    # вимірювання стояння цю невизначеність закриває.
    рівні = sorted({п["from_plants_per_ha"] for п in у_діапазоні})
    опорний = max([р for р in рівні if р <= стеля], default=None)
    вирішальні = [п for п in у_діапазоні
                  if опорний is not None
                  and п["from_plants_per_ha"] == опорний]
    значимі = [п for п in вирішальні if п.get("significant_at_lsd5")]
    чутливість = [п for п in у_діапазоні
                  if опорний is not None
                  and п["from_plants_per_ha"] < опорний]
    вище_опори = (опорний is None or not вирішальні)
    дельти = [float(п["delta_yield_t_ha"]) for п in значимі]
    # Роздільна здатність джерела — його власний LSD на тій поверхні,
    # з якої взяті вирішальні плечі. Саме вона, а не нуль, є чесною
    # межею твердження «різниці не видно».
    поріг = [(поверхні.get(п["surface"]) or {}).get("lsd5_density_t_ha")
             for п in вирішальні]
    поріг = max([x for x in поріг if x is not None], default=None)
    return {
        "state": (НЕ_ВИЯВЛЕНО_ЕФЕКТУ if not значимі
                  else "SIGNED_ARM_ENVELOPE"),
        "equivalence": ЕКВІВАЛЕНТНІСТЬ_НЕ_ДОВЕДЕНА,
        "smallest_detectable_difference_t_ha": поріг,
        "why_not_a_zero": (
            None if значимі else
            "the source could not detect a difference between these "
            "densities; its own LSD is the smallest difference it could "
            "have seen, so the effect lies somewhere inside that band and "
            "is NOT established as zero"),
        "undetected_is_not_zero": True,
        "decision_level_plants_per_ha": опорний,
        "decision_arms": вирішальні,
        "stand_is_at_or_above_the_highest_tested_level": вище_опори,
        "why_the_decision_level": (
            "the arms that start at the highest tested density not above "
            "this field's stand: a field already standing there cannot be "
            "promised the gain of moving up from the lowest tested density"),
        "sensitivity_arms_if_the_stand_is_lower": чутливість,
        "measuring_the_stand_would_close_this": bool(чутливість)
        and сходість is None,
        "sown_seeds_per_ha": насінин,
        "recorded_unit_class": клас_одиниці,
        "source_rate_unit": ефект.get("source_unit_of_the_rate"),
        "emergence_measured": сходість is not None,
        "stand_upper_bound_plants_per_ha": стояння_межа,
        "stand_used_plants_per_ha": стеля,
        "tested_support_plants_per_ha": [низ, верх],
        "sown_seeds_are_an_upper_bound_on_the_stand": сходість is None,
        "why_not_a_point_estimate": (
            None if сходість is not None else ПОСІВ_НЕ_СТОЯННЯ),
        "arms_applicable_at_the_stand_bound": при_межі,
        "arms_applicable_across_the_admissible_range": у_діапазоні,
        "significant_arms": значимі,
        "signed_envelope_t_ha": {
            "lower": (round(min(дельти), 6) if дельти
                      else (-поріг if поріг is not None else None)),
            "upper": (round(max(дельти), 6) if дельти
                      else (поріг if поріг is not None else None)),
            "central_is_not_invented": True,
            "is_a_detection_bound_not_an_effect": not значимі,
            "meaning": ("with significant arms: the smallest and largest "
                        "published deltas admissible for this stand. "
                        "Without them: the source's own detection limit "
                        "(plus and minus its LSD), which bounds where the "
                        "effect may lie and is NOT a zero effect"),
        },
        "no_effect_detected": not значимі,
        # Ключа `no_material_effect` тут НЕМА свідомо: він читався як
        # «матеріального ефекту немає», тобто як встановлений нуль, і
        # саме цим приховував те, що джерело віддало лише МЕЖУ.
        "lsd_basis": {імʼя: (п or {}).get("lsd5_density_t_ha")
                      for імʼя, п in sorted(поверхні.items())},
        "surfaces_kept_separate_because": (запис.get("mapping") or {}).get(
            "why_row_spacing_matters"),
    }


def дельта_y(база_t_ha, r):
    """`ΔY = Y_база × (R − 1)`. Знаменник — урожай, а не розрив еталона."""
    if база_t_ha is None or не_число(r):
        return None
    return round(float(база_t_ha) * (float(r) - 1.0), 6)


# ── ПРОВЕНАНС ОДНОГО ЗАПИСУ ДЛЯ PAYLOAD ─────────────────────────────────

def провенанс(запис):
    """Рівно те, що робить число перевірюваним читачем. Без таблиць джерела."""
    джерело = запис.get("source") or {}
    ефект = запис.get("effect") or {}
    перенос = запис.get("transfer") or {}
    return {
        "evidence_id": запис.get("evidence_id"),
        "evidence_model_version": запис.get("model_version"),
        "subtype": запис.get("subtype"),
        "research_role": запис.get("role"),
        "authors": джерело.get("authors"),
        "year": джерело.get("year"),
        "title": джерело.get("title"),
        "journal": джерело.get("journal"),
        "doi": джерело.get("doi"),
        "publication_type": джерело.get("publication_type"),
        "studies": джерело.get("studies"),
        "observations": джерело.get("observations"),
        "sites": джерело.get("sites"),
        "countries": джерело.get("countries"),
        "comparator_control": джерело.get("comparator_control"),
        "comparator_treatment": джерело.get("comparator_treatment"),
        "experimental_source_environment": запис.get("source_environment"),
        "experimental_density_levels": (запис.get("mapping") or {}).get(
            "source_population_treatments"),
        "experimental_density_unit": (запис.get("mapping") or {}).get(
            "source_population_unit"),
        "source_is_context_not_a_numeric_field_effect": (
            запис.get("role") != ВИКОНУВАНИЙ),
        "field_agroclimatic_similarity_confirmed": False,
        "effect_kind": ефект.get("kind"),
        "published_percent": ефект.get("percent"),
        "percent_of": ефект.get("percent_of"),
        "uncertainty": запис.get("uncertainty"),
        "transferability": перенос.get("state"),
        "transfer_note": перенос.get("note"),
        "source_limitations": list(перенос.get("limitations") or ()),
        "sampling_bias": перенос.get("sampling_bias"),
        "overlap_claim_id": запис.get("overlap_claim_id"),
        "verified": запис.get("verified"),
        "origin_type": E.OriginType.EXTERNAL_RESEARCH,
        "country_decided_the_match": False,
        "network_was_queried_at_runtime": False,
    }


_ПЕРЕНОС = {
    "LIMITED_TRANSFER": E.TransferabilityState.LIMITED_TRANSFER,
    "ACCEPTABLE_TRANSFER": E.TransferabilityState.ACCEPTABLE_TRANSFER,
    "DIRECT_MATCH": E.TransferabilityState.DIRECT_MATCH,
    "NOT_TRANSFERABLE": E.TransferabilityState.NOT_TRANSFERABLE,
}


def стан_переносу(запис):
    """Стан переносу словником чинного evidence-рантайму, не своїм."""
    стан = (запис.get("transfer") or {}).get("state")
    return _ПЕРЕНОС.get(стан, E.TransferabilityState.UNASSESSED)


# ── ЕКСПЕРТНА КРИВА ВІДГУКУ НОРМИ · ЧИСЛО, ЯКЕ ОГОЛОШУЄ СВОЮ ПРИРОДУ ────
#
# ЩО ЦЕ РОБИТЬ. Бере записану норму висіву поля, знаходить експертну смугу
# своєї культури, зсуває її центр за РЕАЛЬНИМИ умовами цього поле-сезону,
# називає здійсненну альтернативу й віддає знаковий `ΔY low/central/high`.
#
# ЧОГО ЦЕ НЕ РОБИТЬ. Не перекладає кілограми в насінини, не вважає
# посіяне зійшлим, не оголошує смугу оптимумом, не обрізає відʼємний
# результат і не вдає, що DOI оцінив її параметри. Усе, що тут є
# припущенням, підписане припущенням.
#
# ЧОМУ ВІДНОСНЕ ВІДХИЛЕННЯ. Крива працює на `d = (норма − центр)/центр` —
# безрозмірній величині. Тому вона однаково коректна для тисяч насінин і
# для кілограмів, ПОКИ смуга оголошена в тій самій одиниці, що й запис.
# Саме це й стережуть ворота схеми: смуга в іншій одиниці — не модель, а
# вигадане число.

НЕМА_МОДЕЛІ_КУЛЬТУРИ = "NO_EXPERT_RESPONSE_MODEL_FOR_THIS_CROP_GROUP"
ОДИНИЦЯ_НЕ_ТА = "RECORDED_RATE_UNIT_IS_NOT_THE_UNIT_OF_THE_EXPERT_BAND"
НОРМИ_НЕМА = "NO_RECORDED_SEEDING_RATE_TO_COMPARE"
НОРМА_НЕ_ЧИСЛО = "RECORDED_SEEDING_RATE_IS_NOT_A_NUMBER"
БЕЗ_ВРОЖАЮ = "NO_OWN_ACTUAL_YIELD_FOR_THIS_FIELD_SEASON"
ДАЛЕКО_ВІД_СМУГИ = "RECORDED_RATE_IS_SO_FAR_FROM_THE_BAND_THAT_THE_CURVE_" \
                   "LEAVES_ITS_DECLARED_PLAUSIBILITY"
# Наскільки далеко від центру крива ще вважає себе осмисленою.
МЕЖА_ВІДХИЛЕННЯ = 1.0
# Стан, коли крива віддала знакове число.
ЕКСПЕРТНИЙ_ВІДГУК = "SIGNED_EXPERT_CURVE_RESPONSE"


def експертна_модель(культура, дані=None):
    """Експертна модель відгуку норми для цієї культури, або причина."""
    дані = дані if дані is not None else реєстр()
    група = група_культури(культура, дані)
    if not група:
        return None, КУЛЬТУРА_НЕ_ВІДОБРАЖЕНА, None
    for запис in дані.get("records") or ():
        if (запис.get("role") == ЕКСПЕРТНА_МОДЕЛЬ
                and запис.get("subtype") == ГУСТОТА
                and запис.get("crop_group") == група):
            return запис, None, група
    return None, НЕМА_МОДЕЛІ_КУЛЬТУРИ, група


def _між(точки, значення):
    """Лінійно між НАЗВАНИМИ точками; за межами — притиснуто, не продовжено."""
    if значення is None or not точки:
        return None, "DRIVER_NOT_AVAILABLE"
    впорядковані = sorted(точки, key=lambda т: т["at"])
    if значення <= впорядковані[0]["at"]:
        return впорядковані[0]["centre_shift"], "CLAMPED_AT_THE_LOW_POINT"
    if значення >= впорядковані[-1]["at"]:
        return впорядковані[-1]["centre_shift"], "CLAMPED_AT_THE_HIGH_POINT"
    for а, б in zip(впорядковані, впорядковані[1:]):
        if а["at"] <= значення <= б["at"]:
            проліт = б["at"] - а["at"]
            якщо = 0.0 if проліт == 0 else (значення - а["at"]) / проліт
            зсув = а["centre_shift"] + якщо * (
                б["centre_shift"] - а["centre_shift"])
            return зсув, "INTERPOLATED_WITHIN_THE_NAMED_RANGE"
    return None, "DRIVER_NOT_AVAILABLE"


def смуга_для_контексту(запис, контекст):
    """Смуга цього поле-сезону · базова смуга плюс НАЗВАНІ зсуви.

    Кожен зсув видно окремо: який драйвер, яке його значення на цьому
    поле-сезоні, скільком одиницям норми він відповідає й чи був він
    інтерпольований між названими точками, чи притиснутий на межі. Коли
    драйвера в даних немає, зсув НЕ застосовується й це сказано — поле не
    викидається й нуль не підставляється.
    """
    смуга = запис.get("indicative_band") or {}
    база = _число_або_нічого(смуга.get("centre"))
    if база is None:
        return None
    низ = _число_або_нічого(смуга.get("low"))
    верх = _число_або_нічого(смуга.get("high"))
    застосовані, пропущені = [], []
    центр = база
    for страта in запис.get("condition_strata") or ():
        драйвер = страта.get("driver")
        значення = (контекст or {}).get(драйвер)
        зсув, як = _між(страта.get("shift_points") or (), значення)
        if зсув is None:
            пропущені.append({
                "driver": драйвер,
                "why": "this field-season does not carry the driver, so the "
                       "shift is NOT applied and the band stays at its base",
                "driver_value": None})
            continue
        центр += зсув
        застосовані.append({
            "driver": драйвер, "driver_value": значення,
            "driver_unit": страта.get("driver_unit"),
            "centre_shift": round(зсув, 4), "how": як,
            "shift_is_an_expert_assumption": True,
            "why": страта.get("why")})
    # Ширина смуги лишається тією самою: зсувається ЦЕНТР, а не довіра.
    напів_низ = (база - низ) if низ is not None else None
    напів_верх = (верх - база) if верх is not None else None
    return {
        "unit_class": смуга.get("unit_class"),
        "band_basis": смуга.get("band_basis"),
        "base_centre": база,
        "centre": round(центр, 4),
        "low": (None if напів_низ is None else round(центр - напів_низ, 4)),
        "high": (None if напів_верх is None else round(центр + напів_верх, 4)),
        "shifts_applied": застосовані,
        "shifts_skipped_for_missing_drivers": пропущені,
        "band_is_a_universal_optimum": False,
        "band_width_was_not_narrowed_by_the_shift": True,
        "why": смуга.get("why"),
    }


def _число_або_нічого(x):
    try:
        якщо = float(x)
    except (TypeError, ValueError):
        return None
    return якщо if якщо == якщо and якщо not in (float("inf"),
                                                 float("-inf")) else None


def _відносний_урожай(норма, центр, крива, мітка):
    """`RY = 1 − k·d²`, з підлогою й несиметричною карою. Не перевіряє одиниць."""
    if центр in (None, 0):
        return None
    d = (норма - центр) / центр
    бік = "k_below_centre" if d < 0 else "k_above_centre"
    k = _число_або_нічого(((крива.get(бік) or {}).get(мітка)))
    if k is None:
        return None
    підлога = _число_або_нічого(крива.get("relative_yield_floor")) or 0.0
    return max(підлога, 1.0 - k * d * d)


def альтернатива_далі(норма, смуга):
    """Друга НАЗВАНА альтернатива: посунутись ДАЛІ в тому ж напрямі.

    НАВІЩО ВОНА ІСНУЄ. Якщо єдиною альтернативою завжди робити кращу
    норму, знак результату ніколи не буде відʼємним — а це неправда про
    агрономію. Поле, яке вже стоїть у центрі смуги, має втрачати від
    дальшого руху, і саме це число є його РИЗИКОМ. Тому тут оголошується
    друга альтернатива: той край смуги, що лежить у бік, куди поле вже
    хилиться (а від самого центру — верхній край, бо перевисів є
    звичайнішою спокусою, ніж недосів).

    Це НЕ порада. Це друга точка порівняння, щоб знак міг піти в обидва
    боки, і вона підписана власним правилом.
    """
    низ, верх, центр = смуга.get("low"), смуга.get("high"), смуга.get("centre")
    if центр is None:
        return None, None, None
    # Коли норма вже ПОЗА смугою, «далі» відмірюється від самої норми, а
    # не від краю смуги: інакше крок «далі» міг виявитись кроком НАЗАД і
    # віддати виграш там, де мав бути ризик.
    if низ is not None and норма < низ:
        return норма * 0.9, "PUSH_FURTHER_BELOW_THE_RECORDED_RATE", (
            "the recorded rate is already below the band; a further tenth "
            "down from where the field actually is, is the risk direction")
    if верх is not None and норма > верх:
        return норма * 1.1, "PUSH_FURTHER_ABOVE_THE_RECORDED_RATE", (
            "the recorded rate is already above the band; a further tenth "
            "up from where the field actually is, is the risk direction")
    if норма < центр and низ is not None:
        return низ, "MOVE_TO_THE_LOWER_EDGE_OF_THE_BAND", (
            "the recorded rate leans below the band centre; the lower edge "
            "is the further step in that same direction")
    if верх is not None:
        return верх, "MOVE_TO_THE_UPPER_EDGE_OF_THE_BAND", (
            "the recorded rate is at or above the band centre; the upper "
            "edge is the further step in that same direction")
    return None, None, None


def альтернатива_норми(норма, смуга):
    """ЗДІЙСНЕННА альтернатива й чому саме вона. Не «більше завжди краще».

    Норма поза смугою → найближчий край смуги: це найменший крок, який
    повертає практику в межі. Норма вже у смузі → центр смуги, і якщо
    норма вже в центрі, альтернативи немає й це НЕ помилка: це
    підтверджений нуль.
    """
    низ, верх, центр = смуга.get("low"), смуга.get("high"), смуга.get("centre")
    if низ is not None and норма < низ:
        return низ, "MOVE_UP_TO_THE_NEAREST_EDGE_OF_THE_BAND", (
            "the recorded rate is below the indicative band; the nearest "
            "feasible alternative is its lower edge")
    if верх is not None and норма > верх:
        return верх, "MOVE_DOWN_TO_THE_NEAREST_EDGE_OF_THE_BAND", (
            "the recorded rate is above the indicative band; the nearest "
            "feasible alternative is its upper edge")
    if центр is None:
        return None, None, None
    if abs(норма - центр) <= 1e-9:
        return None, "RECORDED_RATE_IS_ALREADY_AT_THE_BAND_CENTRE", (
            "the recorded rate already sits at the centre of the indicative "
            "band: there is no alternative to compare and the response is a "
            "supported zero, not an unknown")
    return центр, "MOVE_TO_THE_BAND_CENTRE", (
        "the recorded rate is inside the indicative band; the alternative "
        "compared is the band centre")


def відгук_норми(запис, норма, клас_одиниці, контекст, врожай_т_га):
    """Знаковий `ΔY low/central/high` норми висіву · ОДНА експертна модель.

    Повертає словник із числом або з НАЗВАНОЮ причиною його відсутності.
    Нуль тут буває справжнім: норма в центрі смуги означає підтверджений
    нуль, а не невідоме.
    """
    спільне = {
        "model": (запис or {}).get("model_version"),
        "evidence_id": (запис or {}).get("evidence_id"),
        "origin_type": "EXPERT_MODEL",
        "evidence_strength": "LOW",
        "effect_evidence_class": "EXPERT_PARAMETRISED_MODEL",
        "uncertainty_kind": ЧУТЛИВІСТЬ_ЕКСПЕРТА,
        "is_a_published_experimental_coefficient": False,
        "is_a_historical_proven_cause": False,
        "may_enter_p2_or_canonical_y4_money": False,
        "is_a_seeder_prescription": False,
    }
    if запис is None:
        return dict(спільне, state=None, why_not=НЕМА_МОДЕЛІ_КУЛЬТУРИ)
    основа = запис.get("rate_basis") or {}
    if норма is None:
        return dict(спільне, state=None, why_not=НОРМИ_НЕМА)
    чисельна = _число_або_нічого(норма)
    if чисельна is None:
        return dict(спільне, state=None, why_not=НОРМА_НЕ_ЧИСЛО)
    if клас_одиниці != основа.get("unit_class"):
        # САМЕ ТУТ і народжувалось би вигадане число: смуга в насінинах,
        # запис у кілограмах. Переводу немає, тому немає й числа.
        return dict(
            спільне, state=None, why_not=ОДИНИЦЯ_НЕ_ТА,
            recorded_unit_class=клас_одиниці,
            band_unit_class=основа.get("unit_class"),
            no_conversion_was_invented=True,
            why=("the recorded rate and the expert band are in different "
                 "measurements; converting one into the other would need "
                 "thousand-kernel weight, germination or an emergence "
                 "assumption that this farm does not record"))
    смуга = смуга_для_контексту(запис, контекст)
    if смуга is None:
        return dict(спільне, state=None, why_not="EXPERT_BAND_HAS_NO_CENTRE")
    центр = смуга.get("centre")
    if центр in (None, 0):
        return dict(спільне, state=None, why_not="EXPERT_BAND_HAS_NO_CENTRE")
    відхилення = (чисельна - центр) / центр
    if abs(відхилення) > МЕЖА_ВІДХИЛЕННЯ:
        return dict(
            спільне, state=None, why_not=ДАЛЕКО_ВІД_СМУГИ,
            band=смуга, recorded_rate=чисельна,
            relative_deviation=round(відхилення, 4),
            plausibility_limit=МЕЖА_ВІДХИЛЕННЯ,
            why=("the recorded rate differs from the band centre by more "
                 "than the curve declares itself plausible for; a number "
                 "here would be an extrapolation and is not produced"))
    альт, правило, чому_альт = альтернатива_норми(чисельна, смуга)
    крива = запис.get("response_curve") or {}
    база = _число_або_нічого(врожай_т_га)
    вихід = dict(
        спільне,
        band=смуга,
        recorded_rate=чисельна,
        recorded_unit_class=клас_одиниці,
        relative_deviation=round(відхилення, 4),
        rate_is_inside_the_band=(
            смуга.get("low") is not None and смуга.get("high") is not None
            and смуга["low"] <= чисельна <= смуга["high"]),
        alternative_rate=альт,
        alternative_rule=правило,
        alternative_why=чому_альт,
        response_curve=dict(крива),
        baseline_yield_t_ha=база,
        baseline_is_the_own_actual_yield=True,
        baseline_is_a_forecast=False,
    )
    if альт is None:
        # Норма вже в центрі: підтверджений нуль, не невідоме.
        return dict(вихід, state=НЕ_ВИЯВЛЕНО_ЕФЕКТУ,
                    delta_y_t_ha={м: 0.0 for м in МІТКИ},
                    relative_yield_change={м: 0.0 for м in МІТКИ},
                    zero_is_supported_not_unknown=True,
                    direction="NO_CHANGE_AT_THE_BAND_CENTRE")
    if база is None:
        return dict(вихід, state=None, why_not=БЕЗ_ВРОЖАЮ,
                    why=("the signed yield response is a change relative to "
                         "this field-season's own actual yield, and that "
                         "yield is not available here"))
    дельти, відносні = {}, {}
    for мітка in МІТКИ:
        ry_зап = _відносний_урожай(чисельна, центр, крива, мітка)
        ry_альт = _відносний_урожай(альт, центр, крива, мітка)
        if ry_зап in (None, 0) or ry_альт is None:
            дельти[мітка] = None
            відносні[мітка] = None
            continue
        відносна = ry_альт / ry_зап - 1.0
        відносні[мітка] = round(відносна, 6)
        дельти[мітка] = round(база * відносна, 6)
    центральна = дельти.get("central")
    напрям = ("ALTERNATIVE_WOULD_GIVE_MORE" if (центральна or 0) > 0 else
              "ALTERNATIVE_WOULD_GIVE_LESS" if (центральна or 0) < 0 else
              "NO_MATERIAL_DIFFERENCE")
    # ── ДРУГА НАЗВАНА АЛЬТЕРНАТИВА · ЩОБ ЗНАК МІГ БУТИ ВІДʼЄМНИМ ──────
    далі, правило_далі, чому_далі = альтернатива_далі(чисельна, смуга)
    дельти_далі, відносні_далі = {}, {}
    for мітка in МІТКИ:
        ry_зап = _відносний_урожай(чисельна, центр, крива, мітка)
        ry_далі = (None if далі is None
                   else _відносний_урожай(далі, центр, крива, мітка))
        if ry_зап in (None, 0) or ry_далі is None:
            дельти_далі[мітка] = None
            відносні_далі[мітка] = None
            continue
        відносна = ry_далі / ry_зап - 1.0
        відносні_далі[мітка] = round(відносна, 6)
        дельти_далі[мітка] = round(база * відносна, 6)
    далі_центр = дельти_далі.get("central")
    return dict(
        вихід, state=ЕКСПЕРТНИЙ_ВІДГУК if центральна is not None else None,
        why_not=None if центральна is not None else "CURVE_GAVE_NO_NUMBER",
        delta_y_t_ha=дельти,
        relative_yield_change=відносні,
        direction=напрям,
        # Друга альтернатива їде ОКРЕМО й НЕ додається до першої: це два
        # різні порівняння тієї самої записаної норми, а не два доданки.
        alternatives={
            "TOWARD_THE_BAND": {
                "alternative_rate": альт, "rule": правило,
                "why": чому_альт, "delta_y_t_ha": дельти,
                "relative_yield_change": відносні, "direction": напрям},
            "FURTHER_FROM_THE_BAND": {
                "alternative_rate": далі, "rule": правило_далі,
                "why": чому_далі, "delta_y_t_ha": дельти_далі,
                "relative_yield_change": відносні_далі,
                "direction": (
                    "ALTERNATIVE_WOULD_GIVE_MORE" if (далі_центр or 0) > 0
                    else "ALTERNATIVE_WOULD_GIVE_LESS"
                    if (далі_центр or 0) < 0 else "NO_MATERIAL_DIFFERENCE")},
        },
        alternatives_are_two_comparisons_not_two_addends=True,
        both_signs_are_reachable=True,
        signed_downside_was_not_clipped=True,
        low_central_high_is_a_sensitivity_not_a_confidence_interval=True,
    )


def специфікація():
    """Машиночитний контракт бібліотеки — для сторожі й для звіту."""
    дані = реєстр()
    записи = дані.get("records") or ()
    return {
        "version": ВЕРСІЯ,
        "registry_schema": дані.get("schema"),
        "registry_model_version": дані.get("model_version"),
        "registry_last_verified": дані.get("last_verified"),
        "registry_file": "app/core/напрями/params/"
                         "global_crop_response_evidence_v1.json",
        "records_total": len(записи),
        "records_executable": sum(1 for з in записи
                                  if з.get("role") == ВИКОНУВАНИЙ),
        "records_context_only": sum(1 for з in записи
                                    if з.get("role") == ЛИШЕ_КОНТЕКСТ),
        "executable_by_crop_group": sorted({
            з.get("crop_group") for з in записи
            if з.get("role") == ВИКОНУВАНИЙ}),
        "crop_groups_mapped": len(
            ((дані.get("crop_groups") or {}).get("map") or {})),
        "crop_groups_without_executable_evidence": list(
            (дані.get("crop_groups") or {}).get(
                "groups_without_executable_evidence_in_this_version") or ()),
        "subtypes": [ГЕНОТИП, ГУСТОТА],
        "seeding_rate_unit_classes": [НАСІНИН_ГА, ТИС_НАСІНИН_ГА, НАСІНИН_М2,
                                      КГ_ГА, РОСЛИН_ГА, БЕЗ_ОДИНИЦІ,
                                      НЕ_РОЗІБРАНО],
        "seed_count_converted_to_plant_stand": False,
        "kg_per_ha_converted_to_seed_count": False,
        "emergence_fraction_assumed": False,
        "country_or_region_is_a_matching_rule": False,
        "runtime_network_access": False,
        "second_evidence_authority_created": False,
        "registry_problems": перевірити(дані),
        "rejection_reasons": sorted({
            ІНШИЙ_ПІДТИП, КУЛЬТУРА_НЕ_ТА, КУЛЬТУРА_НЕ_ВІДОБРАЖЕНА,
            РЕЖИМ_НЕ_ТОЙ, РЕЖИМ_ВИКЛЮЧЕНО, БРАКУЄ_КОНТЕКСТУ, БРАКУЄ_ЗАПИСУ,
            МАПІНГ_НЕ_НА_КОНТРОЛЬ, ЛИШЕ_КОНТЕКСТНИЙ}),
        "next_verification_targets": list(
            дані.get("next_verification_targets") or ()),
    }
