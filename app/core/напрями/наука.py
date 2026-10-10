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

# ── ПІДТИПИ НАПРЯМУ D1 ────────────────────────────────────────────────────
ГЕНОТИП = "GENOTYPE"
ГУСТОТА = "SEEDING_DENSITY"

# ── ВИДИ ОПУБЛІКОВАНОГО ЕФЕКТУ ───────────────────────────────────────────
ВІДНОШЕННЯ = "RATIO_TREATMENT_OVER_CONTROL"
ТРЕНД_ЗА_РІК = "ABSOLUTE_DELTA_PER_BREEDING_YEAR"
ВИДИ_З_ЧИСЛОМ = (ВІДНОШЕННЯ,)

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
        if запис.get("role") not in (ВИКОНУВАНИЙ, ЛИШЕ_КОНТЕКСТ):
            якщо({"where": ід, "problem": "UNKNOWN_RESEARCH_ROLE"})
        джерело = запис.get("source") or {}
        for поле in ОБОВʼЯЗКОВІ_ДЖЕРЕЛА:
            if джерело.get(поле) in (None, "", []):
                якщо({"where": ід, "problem": "SOURCE_FIELD_MISSING",
                      "field": поле})
        if not (запис.get("verified") or {}).get("date"):
            якщо({"where": ід, "problem": "RECORD_NEVER_VERIFIED"})
        if not запис.get("overlap_claim_id"):
            якщо({"where": ід, "problem": "OVERLAP_CLAIM_ID_MISSING"})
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
        if not isinstance(ефект.get("ratio_treatment_over_control"),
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
