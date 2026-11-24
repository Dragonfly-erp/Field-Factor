# -*- coding: utf-8 -*-
"""D1 · ГІБРИД / СОРТ І НОРМА ВИСІВУ · локальні дані → світова наука → число.

ЩО САМЕ ЦЕЙ МОДУЛЬ ВІДДАЄ. Для завершеного `поле × культура × сезон` дві
РІЗНІ речі, які ніколи не складаються одна з одною:

    A · ОРІЄНТОВНИЙ ІСТОРИЧНИЙ МІНУС   який внесок у ВЖЕ ІСНУЮЧИЙ
        фізичний недобір Y4 міг дати записаний вибір гібрида та/або
        записана норма висіву. Це КАНДИДАТ-ПОЯСНЕННЯ ВСЕРЕДИНІ конверта
        Y4, а не бронь P2 і не зміна P2 UNATTRIBUTED.
    B · УМОВНИЙ МАЙБУТНІЙ ВАЛОВИЙ ПЛЮС  який приріст може дати перехід
        від записаної практики до однієї правдоподібної альтернативи за
        названою моделлю. Це НЕ повернення історичного недобору.

ПОРЯДОК ДОКАЗУ · ЛОКАЛЬНЕ ПЕРШЕ, СВІТОВЕ — ЯК ОПОРА, А НЕ ЯК ЗАМІНА.

    1 · ЛОКАЛЬНИЙ ПАРНИЙ КОНТРАСТ ОДНОГО СЕЗОНУ. Поля того самого
        господарства, та сама культура, ТОЙ САМИЙ сезон — отже та сама
        погода. Цільове поле зі свого ж плеча виймається: інакше його
        власний урожай стояв би і в знаменнику, і в результаті.
    2 · СВІТОВИЙ ПІДІБРАНИЙ ПЕРЕНОС. Перевірений виконуваний запис
        бібліотеки `наука.py`, у якого всі ворота контексту зійшлися.
    3 · ЛОКАЛЬНА СПОСТЕРЕЖУВАНА АСОЦІАЦІЯ. Той самий локальний контраст,
        але з тонкими плечима або неспівставною текстурою.

Тонкий локальний контраст НЕ переважує перевірений світовий мета-аналіз, і
вибір НІКОЛИ не робиться за найбільшою гривнею.

ЧОГО ТУТ НЕ З'ЯВЛЯЄТЬСЯ. Другий еталон. Друга ціна. Нова бронь P2. Норма
висіву в рекомендації. Переведення насінин у рослини. Ознаки гібрида,
виведені з його назви. Нуль замість невідомого.
"""
import statistics as st

from app.core import evidence_runtime as E
from app.core.напрями import кількісно as КВ
from app.core.напрями import наука as Н
from app.core.напрями import норма_відгук as НВ
from app.core.напрями import норма_контекст as НК
from app.core.напрями import норма_книга as КНИГА
from app.core.напрями import генотип as ГТ
from app.core.напрями import генотип_поле as ГП
from app.core.напрями import норма_пара as НП
from app.core.напрями import генотип_майбутнє as ГМ
from app.core.напрями import maize_maturity as МС
from app.core.напрями import оголошена_практика as ОП
from app.core.напрями import погода_фази as ПФ
from app.core.напрями import ріпак_старт as РС
from app.core.напрями import порівняння_норми as ПН
from app.core.напрями import сценарне_число as СЧ
from app.core.напрями import середовище as СР
from app.core.напрями import (БЕЗ_ВХОДУ, БЕЗ_МОДЕЛІ, КОНТРАСТ_НЕ_ПРИЧИННИЙ,
                              НЕМАЄ_ЕТАЛОНА)

ВЕРСІЯ = "screen03-d1-hybrid-and-seeding-rate/1.5.0"
ГОРИЗОНТ = "next completed season of the same crop on this field"

# ── КЛАСИ ДОКАЗУ · саме в цьому порядку вони й обираються ────────────────
ЛОКАЛЬНИЙ_ПАРНИЙ = "LOCAL_SEASON_CONTROLLED_PAIRED_CONTRAST"
СВІТОВИЙ_ПЕРЕНОС = "GLOBAL_MATCHED_TRANSFER"
ЛОКАЛЬНА_АСОЦІАЦІЯ = "LOCAL_OBSERVATIONAL_ASSOCIATION"
ПОРЯДОК_КЛАСІВ = (ЛОКАЛЬНИЙ_ПАРНИЙ, СВІТОВИЙ_ПЕРЕНОС, ЛОКАЛЬНА_АСОЦІАЦІЯ)
ПОРЯДОК_СИЛИ = (E.EvidenceStrength.HIGH, E.EvidenceStrength.MODERATE,
                E.EvidenceStrength.LOW, E.EvidenceStrength.UNASSESSED)
# Оголошена перевага при повній рівності доказу. Вона фіксована, видима й
# не залежить ні від розміру ефекту, ні від гривні.
ОГОЛОШЕНА_ПЕРЕВАГА = (Н.ГЕНОТИП, Н.ГУСТОТА)

# ── СТАНИ СКЛАДОВОЇ ──────────────────────────────────────────────────────
ОЦІНЕНО_ЧИСЛОМ = "ESTIMATED"
БЕЗ_МАТЕРІАЛЬНОГО_ЕФЕКТУ = "NO_MATERIAL_EFFECT_ESTABLISHED"
# НЕ ВИЯВЛЕНО ≠ НУЛЬ. Окремий стан для випадку, коли джерело не змогло
# побачити різницю: твердження обмежене його роздільною здатністю, а
# еквівалентність воно не перевіряло. Гривні тут немає — не тому, що
# ефект нульовий, а тому, що його величина не встановлена.
НЕ_ВИЯВЛЕНО_ЕФЕКТУ = "NO_EFFECT_DETECTED_WITHIN_SOURCE_RESOLUTION"
ЗАПИСАНЕ_КРАЩЕ = "RECORDED_CHOICE_OUTPERFORMED_THE_COMPARED_ALTERNATIVE"
НЕ_ОЦІНЕНО_СКЛАДОВА = "NOT_ESTIMATED"

# ── ЧОМУ СКЛАДОВОЇ НЕМА · точні причини, не слово «невідомо» ────────────
ГІБРИД_НЕ_ЗАПИСАНИЙ = "RECORDED_HYBRID_OR_VARIETY_IDENTITY_ABSENT"
ОЗНАК_ГІБРИДА_НЕМА = "NAMED_GENOTYPE_HAS_NO_RECORDED_TRAITS_OR_VINTAGE"
НОРМА_НЕ_ЗАПИСАНА = "SEEDING_RATE_NOT_RECORDED"
ОДИНИЦЯ_НОРМИ_НЕВІДОМА = "SEEDING_RATE_UNIT_UNQUALIFIED"
ОДИНИЦЯ_НЕ_РОЗІБРАНА = "SEEDING_RATE_NOT_READABLE"
ПЛЕЧЕЙ_НЕ_ВИЙШЛО = "NO_COMPARABLE_LOCAL_CONTRAST_ARMS"
НАУКИ_НЕ_ВИЙШЛО = "NO_APPLICABLE_VERIFIED_WORLD_EVIDENCE"
СТОЯННЯ_НЕ_ЗАПИСАНЕ = "ESTABLISHED_PLANT_POPULATION_NOT_RECORDED"
# Контраст підібрався, а базової лінії врожаю немає. Це брак БАЗИ, а не
# брак науки, і причина мусить казати саме це: addendum вимагає не
# виготовляти ні історичної втрати, ні прогнозу на вигаданому врожаї.
БЕЗ_БАЗИ_СЦЕНАРІЮ = "NO_INDEPENDENTLY_JUSTIFIED_YIELD_BASELINE_FOR_THE_SCENARIO"

# Мінімум записів власної практики, щоб медіана щось означала. Це правило
# достатності ДАНИХ, а не агрономічний коефіцієнт, і воно оголошене.
МІНІМУМ_ПРАКТИКИ = 3

# Псевдоніми класів одиниці й дефіциту · той самий словник `наука.py`
НЕ_РОЗІБРАНО_КЛАС = Н.НЕ_РОЗІБРАНО
РОСЛИН_ГА_КЛАС = Н.РОСЛИН_ГА
БЕЗ_ОДИНИЦІ_КЛАС = Н.БЕЗ_ОДИНИЦІ
НЕВІДОМИЙ_ДЕФІЦИТ = Н.ДЕФІЦИТ_НЕВІДОМО
ГЕНОТИП = Н.ГЕНОТИП
ГУСТОТА = Н.ГУСТОТА
СТОЯННЯ_ЗАМІСТЬ_НОРМИ = "RECORD_IS_AN_ESTABLISHED_STAND_NOT_A_SEEDING_RATE"

# ── ПЕРЕТИНИ · той самий механізм не стає другою копією ефекту ───────────
ПЕРЕТИНИ = (
    {"direction_key": "water",
     "shared_mechanism": "cause.water_stress",
     "rule": "genotype stress tolerance is ADAPTATION to water risk; it is "
             "not an additional historical water loss, and the water effect "
             "keeps its single owner"},
    {"direction_key": "sowing",
     "shared_mechanism": "sowing date and establishment window",
     "rule": "D1 owns the seeding-rate effect; the sowing date effect stays "
             "with sowing and is never re-booked here"},
    {"direction_key": "rotation",
     "shared_mechanism": "which crop stands on this field",
     "rule": "D1 compares variants WITHIN the recorded crop; the crop choice "
             "itself belongs to rotation"},
    {"direction_key": "nutrition",
     "shared_mechanism": "nitrogen response",
     "rule": "a density response is modified by N, but the N response itself "
             "is not re-booked under D1"},
)


def _число(x):
    if isinstance(x, bool) or x is None:
        return None
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


# ── АГРОНОМІЧНИЙ КОНТЕКСТ ПОЛЯ · без країни й без вигаданих порогів ─────

МАРКЕРИ_ПОЛИВУ = ("полив", "зрош", "ірига", "iriga", "irrig", "фертига", "fertiga")


def водний_режим(журнал, ознаки):
    """Режим зволоження З ЗАПИСІВ. Відсутність запису названа в самій назві."""
    for ключ, значення in (журнал or {}).items():
        # «Зрошення: ні» з форми історії приходить як False — це запис
        # «без поливу», а не порожня клітинка (план робочого фактора, C1).
        if any(м in str(ключ).lower() for м in МАРКЕРИ_ПОЛИВУ) and значення is False:
            return Н.БЕЗ_ПОЛИВУ
        if any(м in str(ключ).lower() for м in МАРКЕРИ_ПОЛИВУ) and значення:
            текст = str(значення).strip().lower()
            if текст in ("ні", "no", "0", "false", "-"):
                return Н.БЕЗ_ПОЛИВУ
            return (Н.ФЕРТИГАЦІЯ if "фертига" in текст or "fertiga" in текст
                    else Н.ПОЛИВ)
    for ключ, значення in (ознаки or {}).items():
        if any(м in str(ключ).lower() for м in МАРКЕРИ_ПОЛИВУ) and значення:
            return Н.ПОЛИВ
    # No recorded irrigation is not proof of RAINFED for another farm.
    return Н.РЕЖИМ_НЕ_ЗАПИСАНИЙ


def дефіцит_критичної_фази(оцінки_p1):
    """Клас дефіциту — зі СТАНУ канонічної оцінки П3, не зі свого порога."""
    стан = ((оцінки_p1 or {}).get("П3") or {}).get("state_assessment")
    if стан == "STATE_PRESENT":
        return Н.ДЕФІЦИТ_ЄСТЬ
    if стан == "STATE_ABSENT":
        return Н.ДЕФІЦИТ_НЕМА
    return Н.ДЕФІЦИТ_НЕВІДОМО


def сирий_запис_норми(журнал):
    """Use actual recorded seeding RATE plus its unit.

    In real agronomy.json, `норма_висіву_текстом` is a Boolean SOURCE
    marker. `одиниця` separately specifies e.g. kg/ha or THOUSAND seeds/ha.
    Never parse True as a rate or interpret 75 thousand as 75 seeds/ha.
    """
    журнал = журнал or {}
    сире = журнал.get("норма_висіву")
    текстове = журнал.get("норма_висіву_текстом")
    if сире in (None, "") and isinstance(текстове, str) and текстове.strip():
        сире = текстове.strip()
    if сире in (None, "") or isinstance(сире, bool):
        return None
    одиниця = str(журнал.get("одиниця") or "").strip()
    if одиниця and not any(c.isalpha() for c in str(сире)):
        return "%s %s" % (сире, одиниця)
    return сире


def _ровесники(ц, дані):
    """Завершені цілі ТОЇ САМОЇ культури з урожаєм · цільове поле окремо."""
    свої, інші = None, []
    for р in дані.контекст.цілі(ц["crop"]):
        урожай = _число(р.get("yield_c_ha"))
        if урожай is None:
            continue
        запис = {
            "field": р["field"], "season": р["season"], "yield_c_ha": урожай,
            "hybrid": ((дані.операція(р["field"], р["season"]) or {})
                       .get("гібрид") or "").strip() or None,
            "rate_raw": сирий_запис_норми(дані.операція(
                р["field"], р["season"]) or {}),
            "texture": (дані.ознаки(р["field"]) or {}).get("USDA_texture"),
            "weather_point_id": ((дані.погода(
                р["field"], ц["crop"], р["season"]) or {}).get("метеоточка_id")
                or (дані.реєстр.get(р["field"]) or {}).get("метеоточка_id")),
            "nitrogen_kg_ha": _число((дані.операція(
                р["field"], р["season"]) or {}).get("N_кг_га")),
            "soil_cec_cmol_kg": _число(
                (дані.ознаки(р["field"]) or {}).get("ЄКО")
                or (дані.ознаки(р["field"]) or {}).get("CEC")),
            "sowing_date": (дані.операція(
                р["field"], р["season"]) or {}).get("дата_посіву"),
            "seasonal_climate": {
                key: _число((дані.погода(
                    р["field"], ц["crop"], р["season"]) or {}).get(col))
                for key, col in (
                    ("precipitation_mm", "опади_сума_мм"),
                    ("et0_mm", "ET0_сума_мм"),
                    ("heat_sum_above_10", "сума_активних_температур_вище_10"),
                    ("solar_radiation_mj_m2", "радіація_сума_МДж"),
                    # Без цього ключа ознака спеки в `_підтримка_контексту` не працювала ніколи (рецензія 23.11, 2.11).
                    ("days_tmax_over_30", "днів_Tmax_вище_30"))
            },

        }
        if р["field"] == ц["field"] and р["season"] == ц["season"]:
            свої = запис
        else:
            інші.append(запис)
    return свої, інші


def місцева_практика(ціль_норма, інші, сезон):
    """Чи записана норма мапиться на КОНТРОЛЬ джерела — з власних записів.

    Контроль мета-аналізу густоти — «густота, найближча до МІСЦЕВОЇ
    ПРАКТИКИ». Тому відповідь дають власні записи господарства тієї самої
    культури в тій самій одиниці, а не зовнішній регіональний орієнтир.
    Цільове поле у свою ж медіану не входить.
    """
    розбір = Н.одиниця_норми(ціль_норма)
    клас, своє = розбір["unit_class"], розбір["value"]
    основа = {"recorded_rate": розбір, "minimum_records_required":
              МІНІМУМ_ПРАКТИКИ,
              "local_practice_is_the_farms_own_record": True,
              "external_regional_benchmark_used": False}
    if своє is None or клас in (None, Н.НЕ_РОЗІБРАНО):
        return dict(основа, rank=Н.ПРАКТИКА_НЕ_ВСТАНОВЛЕНА,
                    why=ОДИНИЦЯ_НЕ_РОЗІБРАНА if клас == Н.НЕ_РОЗІБРАНО
                    else НОРМА_НЕ_ЗАПИСАНА)
    if клас == Н.РОСЛИН_ГА:
        return dict(основа, rank=Н.ПРАКТИКА_НЕ_ВСТАНОВЛЕНА,
                    why="the record is an ESTABLISHED STAND, not a seeding "
                        "rate: the two are different measurements and are "
                        "not pooled")
    for обсяг, вибірка in (
            ("SAME_CROP_SAME_SEASON",
             [р for р in інші if р["season"] == сезон]),
            ("SAME_CROP_ALL_SEASONS", list(інші))):
        за_класом = Н.порівнянні_норми(
            [(р["field"], р["rate_raw"]) for р in вибірка])
        свої_класу = за_класом.get(клас) or []
        if len(свої_класу) < МІНІМУМ_ПРАКТИКИ:
            continue
        шкали = sorted(ш for _, _, ш in свої_класу)
        медіана = st.median(шкали)
        масштаб = розбір["seeds_per_ha_scale"]
        своя_шкала = своє * масштаб if масштаб else своє
        return dict(
            основа,
            rank=(Н.НА_ПРАКТИЦІ_АБО_НИЖЧЕ if своя_шкала <= медіана
                  else Н.ВИЩЕ_ПРАКТИКИ),
            scope=обсяг,
            unit_class=клас,
            records_compared=len(свої_класу),
            local_practice_median=round(медіана, 4),
            recorded_value_on_the_same_scale=round(своя_шкала, 4),
            unqualified_unit_assumption=(
                "the journal column records one unit consistently for this "
                "crop; the unit itself is not declared in the record"
                if клас == Н.БЕЗ_ОДИНИЦІ else None),
            why=None)
    return dict(основа, rank=Н.ПРАКТИКА_НЕ_ВСТАНОВЛЕНА,
                unit_class=клас,
                why="fewer than %d comparable records of this crop in the "
                    "same recorded unit: a median of local practice would "
                    "rest on too little" % МІНІМУМ_ПРАКТИКИ)


def _зовнішній_ґрунт_для_d1(шар):
    """Transfer *evidence*, not pseudo-measured soil or crop response.

    The offline SoilGrids layer is ONE public 250-m, 0–5 cm pixel at a
    field/weak farmland coordinate. It is not a sampled laboratory
    profile, a field-area estimate, an agronomic optimum, or a source of
    genotype/rate yield coefficients. Provenance here is WHITELISTED:
    the global private raster metadata includes real field identities
    under centroid_provenance_per_field and must NEVER be copied into a
    tracked masked Screen03 example through a D1 signal.
    """
    шар = шар if isinstance(шар, dict) else {}
    джерело = шар.get("_provenance") or {}
    продукт = джерело.get("source_product")
    глибина = джерело.get("depth_interval")
    опора = джерело.get("spatial_support")
    властивості = {}
    for ключ in ("phh2o", "sand", "clay"):
        запис = шар.get(ключ) or {}
        if not isinstance(запис, dict):
            continue
        число = _число(запис.get("value"))
        if число is not None and число == число:
            властивості[ключ] = {
                "value": число,
                "unit": запис.get("unit"),
                "producer_uncertainty_ratio": _число(
                    запис.get("producer_uncertainty_ratio")),
                "uncertainty_is_not_an_error_bar": True}
    придатний_контекст = bool(продукт and глибина and опора
                              and властивості)
    return {
        "evidence_class": ("MODELLED_OR_TRANSFERRED"
                           if придатний_контекст else "NOT_ESTABLISHED"),
        "source_product": продукт if придатний_контекст else None,
        "sampling_depth": глибина if придатний_контекст else None,
        "spatial_support": опора if придатний_контекст else None,
        "spatial_resolution_m": джерело.get("spatial_resolution_m")
        if придатний_контекст else None,
        "properties": властивості if придатний_контекст else {},
        "confidence": "LOW_CONTEXT_ONLY" if придатний_контекст
        else "UNKNOWN",
        "source_url": джерело.get("units_documentation")
        if придатний_контекст else None,
        "is_a_measured_field_soil_profile": False,
        "is_a_field_area_average": False,
        "soil_lab_depth_comparable": False,
        "is_fitted_for_field_agronomic_decisions": False,
        "can_create_a_numeric_genotype_or_seeding_response": False,
        "can_upgrade_y4_p2_money_or_causal_evidence": False,
        "source_includes_private_centroids_or_field_ids": False,
        "missing_reason": None if придатний_контекст
        else "NO_VALID_SOURCE_AND_UNITED_MODELLED_SOIL_VALUES",
    }


def з_мтн_форми(розбір, журнал, сезон):
    """МТН із форми історії → виміряна МТН партії (DEC-056), лише для кг/га."""
    мтн = _число((журнал or {}).get("мтн_г"))
    if мтн is None or (розбір or {}).get("unit_class") != Н.КГ_ГА:
        return розбір
    return dict(розбір, thousand_seed_weight={
        "value_g": мтн,
        "lot": журнал.get("партія_насіння") or "партія сезону з форми історії господарства",
        "measured_on": журнал.get("дата_виміру_мтн") or журнал.get("дата_посіву") or str(сезон),
        "method": "форма історії господарства · DEC-056",
        "source": "farm_history_form"})


def контекст_поля(ц, дані):
    """Усе, за чим світова бібліотека вирішує придатність. Без країни."""
    from . import уточнення_норми as U
    журнал = дані.операція(ц["field"], ц["season"]) or {}
    ознаки = дані.ознаки(ц["field"]) or {}
    гібрид = (журнал.get("гібрид") or "").strip() or None
    норма = сирий_запис_норми(журнал)
    погода_сезону = дані.погода(ц["field"], ц["crop"], ц["season"]) or {}
    свої, інші = _ровесники(ц, дані)
    практика = місцева_практика(норма, інші, ц["season"])
    розбір = Н.одиниця_норми(норма)
    # МТН ІЗ ФОРМИ ІСТОРІЇ ГОСПОДАРСТВА (DEC-056, 20.10.2026): Власник
    # вирішив вважати її виміряною — але лише для культур суцільного посіву,
    # що висіваються в кілограмах на гектар. Для норм у штуках на гектар
    # МТН зберігається в історії, але норми не перераховує.
    розбір = з_мтн_форми(розбір, журнал, ц["season"])
    стояння = журнал.get("фактична_густота") or журнал.get("рослин_га")
    ідентичність = ГТ.розібрати(гібрид)
    паспорт = ГТ.характеристики(ідентичність, ц['crop'])
    міжряддя = ОП.розвʼязати(
        "row_spacing_cm", ц["crop"], ц["season"],
        записане=_число(журнал.get("міжряддя_см")),
        оголошення=getattr(дані, "практика", None),
        сценарій=None)
    записаний_режим = водний_режим(журнал, ознаки)
    полив = ОП.розвʼязати(
        "irrigation_present", ц["crop"], ц["season"],
        записане=(False if записаний_режим == Н.БЕЗ_ПОЛИВУ else
                  True if записаний_режим in (Н.ПОЛИВ, Н.ФЕРТИГАЦІЯ) else None),
        оголошення=getattr(дані, "практика", None))
    режим = (записаний_режим if записаний_режим != Н.РЕЖИМ_НЕ_ЗАПИСАНИЙ else
             Н.БЕЗ_ПОЛИВУ if полив["value"] is False else
             Н.ПОЛИВ if полив["value"] is True else Н.РЕЖИМ_НЕ_ЗАПИСАНИЙ)
    return {
        "crop": ц["crop"],
        "season": ц["season"],
        "owner_tsw_assumption": ОП.модельна_м1000(
            ц["crop"], getattr(дані, "практика", None)),
        "farm_id": getattr(дані, "farm", None) or getattr(дані.контекст, "farm_id", None),
        "field_id": ц["field"],
        "rate_clarification": U.describe(
            (getattr(дані, 'журнал', {}) or {}).get((ц['field'], ц['season'])) or {},
            (getattr(дані, 'практика', {}) or {}).get(U.KEY, []),
            ц['field'], ц['crop'], ц['season']),
        "resource_area": {"value": (дані.реєстр.get(ц["field"]) or {}).get("площа_га"),
                          "source": "CANONICAL_FIELD_REGISTRY"},
        "seed_price_records": (getattr(дані, "практика", None) or {}).get("seed_price_records", []),
        "crop_group": Н.група_культури(ц["crop"]),
        "weather_point_id": (погода_сезону.get("метеоточка_id")
                         or (дані.реєстр.get(ц["field"]) or {}).get("метеоточка_id")),
        "water_regime": режим,
        "water_regime_provenance": полив,
        "water_regime_assumption": (
            "No explicit irrigation status recorded: not automatically "
            "classified as RAINFED on a different farm."
            if режим == Н.РЕЖИМ_НЕ_ЗАПИСАНИЙ
            else None),
        "seasonal_climate": {
            "precipitation_mm": _число(погода_сезону.get("опади_сума_мм")),
            "et0_mm": _число(погода_сезону.get("ET0_сума_мм")),
            "heat_sum_above_10": _число(погода_сезону.get(
                "сума_активних_температур_вище_10")),
            "solar_radiation_mj_m2": _число(погода_сезону.get(
                "радіація_сума_МДж")),
            "days_tmax_over_30": _число(погода_сезону.get(
                "днів_Tmax_вище_30")),
            "weather_point_id": (погода_сезону.get("метеоточка_id")
                         or (дані.реєстр.get(ц["field"]) or {}).get("метеоточка_id")),
            "source": "canonical field-season weather, not a country preset",
        },
        "rape_spring": весняний_дефіцит_ріпаку(
            дані, ц, {"weather_point_id": (
                (погода_сезону or {}).get("метеоточка_id")
                or (дані.реєстр.get(ц["field"]) or {}).get("метеоточка_id"))},
            погода_сезону),
        "critical_phase_water_deficit": дефіцит_критичної_фази(
            дані.оцінки_p1(ц)),
        "soil_texture_class": ознаки.get("USDA_texture"),
        # МІЖРЯДДЯ · чотири класи факту, не одне «значення».
        #
        # Журнал цього господарства колонки міжряддя НЕ МАЄ — жодного
        # рядка зі 132. Через це `G-C02` і `G-C03` кукурудзи ніколи не
        # ставали придатними. Власник оголосив фактичну технологію;
        # шар `оголошена_практика` дає її з повним походженням, а
        # запис операції, якби він колись з'явився, лишається
        # сильнішим. Числа тут не домислюються: немає оголошення —
        # `None` і названа причина.
        "row_spacing_cm": міжряддя["value"],
        "row_spacing_provenance": міжряддя,
        # The accepted measured field features remain the ONLY source
        # for the local numeric comparator. External soil is an explicit
        # separate low-confidence contextual layer for hypothesis search.
        "external_modelled_soil": _зовнішній_ґрунт_для_d1(
            (getattr(дані, "ґрунт_модельований", {}) or {}).get(
                ц["field"])),
        "nitrogen_kg_ha": _число(журнал.get("N_кг_га")),
        "recorded_sowing_date": журнал.get("дата_посіву"),
        "soil_context": {
            "CEC_cmol_kg": _число(ознаки.get("ЄКО") or ознаки.get("CEC")),
            "pH": _число(ознаки.get("pH_H2O")),
            "organic_matter": _число(ознаки.get("орг_речовина")),
            "source": "canonical field features; no invented values"},
        "measured_soil_zone_count": len(дані.унікальні_зони(ц["field"])),
        "recorded_hybrid": гібрид,
        # ІДЕНТИЧНІСТЬ І ПАСПОРТ · окремо від сирого рядка накладної.
        #
        # `recorded_hybrid` — це те, що написав бухгалтер: назва разом
        # з обробкою насіння, фасуванням і складським кодом. Рядок
        # книги, обмежений названим генотипом, мусить звірятися з
        # ІДЕНТИЧНІСТЮ, а не з цим текстом, інакше рядок для `LAURO`
        # стає придатним для поля з `P9074`.
        "genotype_identity": ідентичність,
        "genotype_characteristics": паспорт,
        "documented_genotype": (ідентичність.get("name")
                                if ідентичність["state"] == ГТ.ОДНА
                                else None),
        "genotype_release_year": журнал.get("рік_реєстрації_гібрида"),
        "alternative_genotype_release_year": None,
        "genotype_tillering_potential": None,
        "seeding_rate_value": розбір["value"],
        "seeding_rate_unit_class": розбір["unit_class"],
        "seeding_rate_record": розбір,
        "established_plant_population_per_ha": _число(стояння),
        "local_practice": практика,
        "local_practice_rank": практика["rank"],
        "peer_records_same_crop": len(інші),
        "own_record": свої,
        "peers": інші,
    }


# ── ДОСТУПНІСТЬ СКЛАДОВОЇ · КОЖЕН ШАР ДАНИХ ПЕРЕВІРЯЄТЬСЯ ОКРЕМО ────────
#
# У кожного господарства й кожного поля свій набір наявних шарів: урожай,
# журнал операцій, погода, ґрунт по полю, ґрунт по зонах — у будь-якому
# поєднанні. Жодного «повного профілю поля» як воріт для ВСІХ розрахунків
# не існує: складова перевіряє рівно СВОЇ входи, пробує свій локальний і
# свій світовий запас, а те, чого немає, лишається відсутнім із точною
# причиною. Напрям має право бути ЧАСТКОВИМ: порахована норма переживає
# відсутній гібрид, і навпаки.
НАЯВНО = "PRESENT"
ВІДСУТНЬО = "ABSENT"
НЕПРИДАТНО = "UNUSABLE"


def доступність(підтип, контекст):
    """Чи є в цієї складової її власний обовʼязковий вхід, і в якому стані."""
    if підтип == ГЕНОТИП:
        якщо = контекст.get("recorded_hybrid")
        return {
            "availability": НАЯВНО if якщо else ВІДСУТНЬО,
            "required_input": "recorded hybrid or variety identity of this "
                              "field-season",
            "recorded_value_present": bool(якщо),
            "why": None if якщо else ГІБРИД_НЕ_ЗАПИСАНИЙ,
            "genotype_traits_or_vintage_present": bool(
                контекст.get("genotype_release_year")),
            "identity_was_not_inferred_from_yield": True,
            "identity_was_not_inferred_from_the_crop_name": True,
        }
    розбір = контекст.get("seeding_rate_record") or {}
    клас = розбір.get("unit_class")
    if розбір.get("value") is None:
        стан, чому = ВІДСУТНЬО, НОРМА_НЕ_ЗАПИСАНА
    elif клас == НЕ_РОЗІБРАНО_КЛАС:
        стан, чому = НЕПРИДАТНО, ОДИНИЦЯ_НЕ_РОЗІБРАНА
    elif клас == РОСЛИН_ГА_КЛАС:
        стан, чому = НЕПРИДАТНО, СТОЯННЯ_ЗАМІСТЬ_НОРМИ
    else:
        стан, чому = НАЯВНО, None
    return {
        "availability": стан,
        "required_input": "recorded seeding rate of this field-season in a "
                          "readable unit",
        "recorded_value_present": розбір.get("value") is not None,
        "recorded_unit_class": клас,
        "unit_is_unqualified": клас == БЕЗ_ОДИНИЦІ_КЛАС,
        "why": чому,
        "established_plant_population_present": bool(
            контекст.get("established_plant_population_per_ha")),
        "rate_was_not_inferred_from_yield": True,
        "emergence_fraction_assumed": False,
    }


# ── ДВА ГЕНОТИПНІ ЧИТАННЯ · І ЯКЕ З НИХ ЯКОМУ ГОРИЗОНТУ ВІДПОВІДАЄ ───
#
# ЩО БУЛО НЕ ТАК. `_зовнішнє(полюс)` брало ОДНЕ число —
# `signed_delta_y_central_t_ha` зі спільного сценарію — і віддавало
# його і в минуле, і в майбутнє, змінюючи лише етикетку горизонту. Два
# полюси, підведені до одного числа, не є двома незалежними оцінками:
# читач бачив дві клітини там, де було одне читання.
#
# А незалежні читання ВЖЕ рахуються, кожне своєю арифметикою:
#
#   · ПАРНЕ · різниця двох плечей ТОГО САМОГО досліду при збіжних
#     умовах. Це вимір, який у джерела вже ВІДБУВСЯ, і він відповідає
#     на питання минулого полюса: чого вартий саме той генотип, що
#     стоїть у записі, проти названої альтернативи;
#   · ЕПОХАЛЬНЕ · опублікований схил приросту за РОКОМ ПЕРШОГО
#     ВИПРОБУВАННЯ кохорти. Це питання майбутнього полюса: чого варте
#     рішення взяти кохорту новішого року.
#
# Жодне з них не є другим рушієм іншого: інша вісь, інші дані, інша
# арифметика, інша область, інша відмова. Саме тому вони можуть стояти
# в РІЗНИХ полюсах, не підміняючи один одного. І саме тому відсутність
# одного не робить порожнім інший.


def _парне_читання(сц):
    """Читання осі ЗАМІНИ НАЗВАНОГО генотипу · якщо воно тут є."""
    if not сц:
        return None
    if (сц.get("genotype_axis") == Н.ПАРНА_ВІСЬ
            or str(сц.get("state") or "").startswith("GENOTYPE_PAIR_")):
        return сц
    for ч in (сц.get("other_genotype_readings") or ()):
        if ч.get("genotype_axis") == Н.ПАРНА_ВІСЬ:
            return ч
    return None


def _епохальне_читання(сц):
    """Читання осі РОКУ ПЕРШОГО ВИПРОБУВАННЯ · якщо воно тут є."""
    if not сц:
        return None
    for ч in (сц.get("other_genotype_readings") or ()):
        if (ч.get("reading") == "GENOTYPE_ERA_TREND"
                or ч.get("genotype_axis") == Н.ГЕНОТИПНА_ВІСЬ):
            return ч
    if (сц.get("genotype_axis") == Н.ГЕНОТИПНА_ВІСЬ
            or str(сц.get("state") or "").startswith("GENOTYPE_ERA_")):
        return сц
    return None


def _генотипна_матриця(сценарне, локальне=None, світове=None,
                       контекст=None, знак=None, maturity=None, internal_future=None):
    """Чотири клітини складової ГЕНОТИП · кожна зі СВОЄЮ підставою.

    ЩО БУЛО НЕ ТАК, ДВІЧІ.

    Перше. Найперша редакція зашивала `None` в усі чотири клітини,
    копіювала однакову причину в минуле й майбутнє, і — гірше за все —
    оголошувала «господарство не сіяло двох генотипів однієї культури в
    одному сезоні» як НЕЗМІННИЙ факт. Це обставина ОДНОГО господарства,
    вписана в метод.

    Друге, і його знайшла незалежна перевірка. Після того виправлення
    зовнішня колонка все одно брала ОДНЕ число зі спільного сценарію й
    віддавала його обом полюсам, змінивши тільки `horizon`. Клітинок
    стало чотири, читань лишилось три, а виглядало як чотири.

    Тепер кожна клітина стоїть на власному читанні з власним часом,
    власною парою A/B, власним базисом, контекстом, походженням і
    методом:

    ┌───────────┬──────────────────────────┬────────────────────────────┐
    │           │ ВНУТРІШНЄ                │ ЗОВНІШНЄ                   │
    ├───────────┼──────────────────────────┼────────────────────────────┤
    │ МИНУЛЕ    │ власний парний контраст  │ ПАРНЕ читання: вимір       │
    │           │ господарства того самого │ заміни названих генотипів  │
    │           │ сезону · спостережний    │ у досліді джерела          │
    ├───────────┼──────────────────────────┼────────────────────────────┤
    │ МАЙБУТНЄ  │ умовний перенос власної │ ЕПОХАЛЬНЕ читання: схил    │
    │           │ різниці на окрему базу  │ приросту за роком першого  │
    │           │ з явними припущеннями   │ випробування кохорти       │
    └───────────┴──────────────────────────┴────────────────────────────┘

    Порожні клітини дозволені й НОРМАЛЬНІ. Примусове заповнення,
    копіювання числа між полюсами чи походженнями й додавання ефектів —
    заборонені. Відсутність результату для горизонту — це названа
    причина цього горизонту, а не причина сусіднього.
    """
    сц = (сценарне or {}).get("genotype") or {}
    лок = локальне or {}
    світ = світове or {}
    парне = _парне_читання(сц)
    епоха = _епохальне_читання(сц)
    факт = (знак or {}).get("actual_yield_t_ha")

    def _внутрішнє(полюс):
        """Внутрішнє походження · із ФАКТИЧНОГО локального контрасту.

        Ключі читаються ті, які контраст справді віддає. Перша редакція
        вгадувала `value_t_ha`, якого там немає, і через це 36
        поле-сезонів із СПРАВЖНІМ контрастом виглядали як «порахувалось,
        але тонн не дало». Назви ключів тут — не припущення.
        """
        к = {
            "signed_t_ha": None,
            "signed_uah_per_ha": None,
            "state": "NO_NUMBER_IN_THIS_CELL",
            "origin_is_the_farms_own_paired_contrast": True,
            "empty_is_not_zero": True,
            "no_external_result_was_copied_into_this_cell": True,
            "no_number_was_copied_from_the_other_pole": True,
        }
        стан_лок = лок.get("status")
        # Лічильники плечей· у НЕВДАЧІ й в УСПІХУ контраст називає їх
        # різними ключами, тому читаються обидві назви.
        плечі = {
            "recorded_arm_fields": (
                лок.get("recorded_arm_fields")
                if лок.get("recorded_arm_fields") is not None
                else лок.get("peers_with_the_same_hybrid")),
            "alternative_arm_fields": (
                лок.get("alternative_arm_fields")
                if лок.get("alternative_arm_fields") is not None
                else лок.get("peers_with_another_hybrid")),
        }
        if полюс == "future":
            # Owner 2026-10-14: a labelled LOW what-if is allowed. It is
            # evaluated separately and never reads the past cell's tonnes.
            return (internal_future if internal_future is not None else
                    ГМ.evaluate({}, контекст, лок))
        if стан_лок == ОЦІНЕНО_ЧИСЛОМ:
            ratio = лок.get("ratio_alternative_over_recorded")
            # ── ВІДНОШЕННЯ У ТОННИ · СПІЛЬНИМ ПЕРЕРАХУНКОМ ───────────
            #
            # Попередня редакція лишала тут тонни порожніми й писала, що
            # масштабує їх «сценарний шлях напряму». На справжніх даних
            # це означало клітину, яка порахувала відношення й не
            # показала жодного числа.
            #
            # Перерахунок для цього вже є і він ОДИН: `Н.дельта_y`, та
            # сама функція й та сама орієнтація знака `-ΔY`, якими живе
            # минула клітина НОРМИ. Другого рушія тут не зʼявляється:
            # зʼявляється результат наявного. Знак означає внесок
            # ЗАПИСАНОГО генотипу: мінус — записаний відстав від
            # зведеної альтернативи.
            приріст = (None if (факт is None or Н.не_число(ratio))
                       else Н.дельта_y(факт, ratio))
            знакове = None if приріст is None else round(-приріст, 6)
            чужі = лок.get("alternative_hybrids_pooled") or []
            return dict(
                к, **плечі,
                state="INTERNAL_OBSERVED_CONTRAST_ESTIMATED",
                signed_t_ha=знакове,
                ratio_alternative_over_recorded=ratio,
                recorded_arm_mean_c_ha=лок.get("recorded_arm_mean_c_ha"),
                alternative_arm_mean_c_ha=лок.get(
                    "alternative_arm_mean_c_ha"),
                alternative_hybrids_pooled=чужі,
                alternative_arm_is_pooled_not_cherry_picked=лок.get(
                    "alternative_arm_is_pooled_not_cherry_picked"),
                evidence_class=лок.get("evidence_class"),
                evidence_strength=лок.get("strength"),
                is_observational_not_causal=True,
                randomisation_was_not_performed=True,
                is_not_presented_as_causal_proof=True,
                # ── ЧАС, ПАРА, БАЗИС, КОНТЕКСТ, МЕТОД ────────────────
                time_meaning=("сезон цього поля, що вже відбувся · "
                              "ровесники того самого сезону"),
                comparison_a="записаний генотип цього поля",
                comparison_b=("зведені інші записані генотипи цієї "
                              "культури того самого сезону"),
                comparison_basis="MEASURED_YIELD_C_HA_OF_PEER_FIELDS",
                comparison_context=("та сама культура, той самий сезон, "
                                    "та сама погодна точка й текстура, "
                                    "де вони звірені"),
                method=("відношення середніх двох плечей, масштабоване "
                        "у тонни ВИМІРЯНИМ урожаєм цього поля-сезону "
                        "ΔY записаного генотипу = Y × (1 − R); "
                        "R — урожайність альтернативи / записаного генотипу"),
                base_measured_yield_t_ha=факт,
                rescaled_by="Н.дельта_y · та сама, що в матриці норми",
                rescale_is_the_shared_one_not_a_second_engine=True,
                # ── ГРОШЕЙ ТУТ НЕМА, І ПРИЧИНА НАЗВАНА ───────────────
                money_withheld_because=(
                    "альтернативне плече ЗВОДИТЬ кілька гібридів із "
                    "кількох інших полів. Різниця між плечима несе й "
                    "ґрунт, і історію, і менеджмент цих полів, тому "
                    "приписати її ІДЕНТИЧНОСТІ генотипу й оцінити "
                    "гривнею означало б назвати причинним те, що "
                    "спостережне"),
                why_absent=None if знакове is not None else (
                    "відношення плечей обчислено, але виміряного "
                    "врожаю цього поля-сезону немає, тому масштабувати "
                    "його в тонни нема чим"),
                where_the_tonnes_come_from=(
                    "виміряний урожай ЦЬОГО поля-сезону"),
                derived_from_actual_peer_availability_not_a_hardcoded_claim=(
                    True))
        return dict(
            к, **плечі,
            state=стан_лок or "NO_NUMBER_IN_THIS_CELL",
            time_meaning="сезон цього поля, що вже відбувся",
            comparison_a=None, comparison_b=None,
            comparison_basis=None, comparison_context=None, method=None,
            why_absent=лок.get("why") or (
                "локальний генотипний контраст не порахувався, і причина "
                "не названа вхідним шаром"),
            what_would_be_needed=лок.get("what_would_be_needed"),
            derived_from_actual_peer_availability_not_a_hardcoded_claim=True)

    def _зовнішнє_спільне(читання):
        """Те, що однакове в обох зовнішніх клітинах · крім ЧИСЛА."""
        return {
            "signed_t_ha": None,
            "signed_uah_per_ha": None,
            "state": "NO_NUMBER_IN_THIS_CELL",
            "origin_is_the_external_evidence_library": True,
            "empty_is_not_zero": True,
            "no_number_was_copied_from_the_other_pole": True,
            "the_other_pole_was_not_consulted_for_this_cell": True,
            "model_state": (читання or {}).get("state"),
            "model_id": (читання or {}).get("model_id"),
            "model_version": (читання or {}).get("model_version"),
            "genotype_axis": (читання or {}).get("genotype_axis"),
            "evidence_strength": (читання or {}).get("evidence_strength"),
            "source": (читання or {}).get("source"),
            "declared_domain": (читання or {}).get("declared_domain"),
        }

    def _зовнішнє_минуле():
        """ПАРНЕ читання · вимір заміни названих генотипів у джерела.

        Чому саме минуле. Пара плечей того самого досліду при збіжних
        умовах — це результат, який у джерела ВЖЕ отриманий. Він
        відповідає на питання минулого полюса: чого вартий саме той
        генотип, що стоїть у записі, проти названої альтернативи. Це НЕ
        історія цього господарства й ніколи нею не стає.
        """
        if парне is None:
            return dict(
                _зовнішнє_спільне(None),
                state="NO_PAIRED_SUBSTITUTION_READING_FOR_THIS_CROP_GROUP",
                time_meaning="сезон(и) досліду джерела, що вже відбулися",
                why_absent=(
                    "для цієї групи культур у реєстрі немає читання осі "
                    "ЗАМІНИ НАЗВАНОГО генотипу. Епохальне читання, якщо "
                    "воно є, стоїть у майбутньому полюсі й сюди не "
                    "копіюється: це інша вісь і інше питання"),
                the_other_axis_was_not_borrowed_for_this_pole=True,
                derived_from_the_actual_model_state_not_a_hardcoded_claim=(
                    True))
        к = dict(
            _зовнішнє_спільне(парне),
            time_meaning=("сезон(и) досліду джерела, що вже відбулися · "
                          "НЕ сезон цього поля"),
            comparison_a=парне.get("requested_from"),
            comparison_b=парне.get("requested_to"),
            comparison_basis=(парне.get("source_basis")
                              or (парне.get("expert_model") or {}).get(
                                  "source_basis")),
            comparison_context=парне.get("requested_context"),
            pair_metric=парне.get("pair_metric"),
            method=("різниця двох плечей ТОГО САМОГО досліду при "
                    "збіжних умовах"
                    if парне.get("pair_metric") != Н.ПАРА_ВІДНОСНА
                    else "індекси двох плечей проти СПІЛЬНОГО контролю "
                         "того самого списку"),
            arithmetic=парне.get("arithmetic"),
            named_genotypes=парне.get("named_genotypes"),
            is_a_declared_test_or_future_example=bool(sc_тест(парне)),
            must_not_be_counted_as_farm_historical_coverage=True,
            is_a_demonstration_not_this_farms_history=True,
            the_models_own_domain_excludes_this_field=(
                парне.get("state") == СЧ.ПАРА_ПОЗА_ОБЛАСТЮ),
        )
        число = парне.get("signed_delta_y_central_t_ha")
        if число is None:
            # ТОЧНА причина цього горизонту стоїть у СТАНІ клітини, не
            # лише збоку: читач не має вгадувати, чому саме порожньо.
            return dict(
                к,
                state=парне.get("state") or "NO_NUMBER_IN_THIS_CELL",
                why_absent=парне.get("why") or (
                    "парне читання числа не дало, і причина не названа"),
                what_a_field_must_declare=парне.get(
                    "what_a_field_must_declare"),
                refusal_is_not_a_zero_effect=True,
                derived_from_the_actual_model_state_not_a_hardcoded_claim=(
                    True))
        return dict(
            к,
            state="EXTERNAL_PAIRED_SUBSTITUTION_MEASURED_BY_THE_SOURCE",
            signed_t_ha=число,
            arm_from_outcome=парне.get("arm_from_outcome"),
            arm_to_outcome=парне.get("arm_to_outcome"),
            both_arms_at_the_same_rate=парне.get("both_arms_at_the_same_rate"),
            index_from=парне.get("index_from"),
            index_to=парне.get("index_to"),
            shared_control_yield_t_ha=парне.get("shared_control_yield_t_ha"),
            money_withheld_because=(
                "це вимір ЧУЖОГО досліду в його власних умовах. "
                "Оцінювати його гривнею цього поля означало б видати "
                "демонстрацію за прибуток господарства"),
            why_absent=None)

    def _зовнішнє_майбутнє():
        """ЕПОХАЛЬНЕ читання · схил приросту за роком випробування.

        Чому саме майбутнє. Схил відповідає на питання вибору: чого
        варте рішення взяти кохорту НОВІШОГО року першого випробування.
        Це умовна оцінка майбутнього рішення, а не вимір того, що вже
        посіяно. Вона має власну область, власну опору років, власне
        потрібне середовище стресу й власну відмову — і жодного спільного
        числа з парним читанням.
        """
        if епоха is None:
            return dict(
                _зовнішнє_спільне(None),
                state="NO_FORWARD_GENOTYPE_READING_FOR_THIS_CROP_GROUP",
                time_meaning="умовний майбутній сезон цієї ж культури",
                why_absent=(
                    "для цієї групи культур у реєстрі немає читання з "
                    "власною МАЙБУТНЬОЮ підставою — осі року першого "
                    "випробування кохорти. Парне читання стоїть у "
                    "минулому полюсі: воно є ВИМІРОМ чужого досліду, і "
                    "перенести його сюди означало б назвати минулий "
                    "результат прогнозом"),
                the_past_reading_was_not_relabelled_as_a_forecast=True,
                derived_from_the_actual_model_state_not_a_hardcoded_claim=(
                    True))
        к = dict(
            _зовнішнє_спільне(епоха),
            time_meaning=("умовний майбутній сезон цієї ж культури · "
                          "вибір кохорти новішого року випробування"),
            comparison_a=епоха.get("recorded_cohort_year"),
            comparison_b=епоха.get("alternative_cohort_year"),
            comparison_basis="KG_PER_HA_PER_YEAR_OF_FIRST_TESTING",
            comparison_context=епоха.get("genotype_era_stress_environment"),
            method=("опублікований схил регресії за роком першого "
                    "випробування кохорти, помножений на розрив років"),
            arithmetic=епоха.get("arithmetic"),
            slope_kg_ha_per_year=епоха.get("slope_kg_ha_per_year"),
            slopes_kg_ha_per_year=епоха.get("slopes_kg_ha_per_year"),
            is_not_a_named_hybrid_substitution_effect=True,
            is_a_declared_test_or_future_example=bool(sc_тест(епоха)),
            must_not_be_counted_as_farm_historical_coverage=True,
            the_models_own_domain_excludes_this_field=(
                епоха.get("state")
                == "GENOTYPE_ERA_SLOPE_DOMAIN_EXCLUDES_THIS_FIELD"),
        )
        число = епоха.get("signed_delta_y_central_t_ha")
        if число is None:
            return dict(
                к,
                state=епоха.get("state") or "NO_NUMBER_IN_THIS_CELL",
                why_absent=епоха.get("why") or (
                    "епохальне читання числа не дало, і причина не "
                    "названа"),
                environments_the_source_names=епоха.get(
                    "environments_the_source_names"),
                support=епоха.get("support"),
                refusal_is_not_a_zero_effect=True,
                derived_from_the_actual_model_state_not_a_hardcoded_claim=(
                    True))
        return dict(
            к,
            state="EXTERNAL_ERA_TREND_CONDITIONAL_FOR_A_FUTURE_COHORT",
            signed_t_ha=число,
            cohort_year_span=епоха.get("cohort_year_span"),
            money_withheld_because=(
                "схил виміряний на ВЛАСНОМУ рівні врожаю чужої серії "
                "випробувань. Множити його на ціну цього господарства "
                "означало б видати умовний тренд за очікуваний прибуток"),
            why_absent=None)

    клітини = {
        "past": {"INTERNAL_FARM_EVIDENCE": _внутрішнє("past"),
                 "EXTERNAL_LIBRARY_EVIDENCE": _зовнішнє_минуле()},
        "future": {"INTERNAL_FARM_EVIDENCE": _внутрішнє("future"),
                   "EXTERNAL_LIBRARY_EVIDENCE": _зовнішнє_майбутнє()},
    }
    if maturity:
        for pole in ("past", "future"):
            # Independent subreading in the existing external cell. Never
            # overwrite a source demonstration or move it into INTERNAL.
            клітини[pole]["EXTERNAL_LIBRARY_EVIDENCE"]["maturity_assessment"] = maturity[pole]
    заповнено = sum(
        1 for полюс in клітини for пох in клітини[полюс]
        if клітини[полюс][пох]["signed_t_ha"] is not None
        or (клітини[полюс][пох].get("maturity_assessment") or {}).get("loss_percent") is not None)
    # ── ЧИМ САМЕ СТОЇТЬ МЕХАНІЗМ · ОКРЕМО ВІД ЗАПОВНЕНОСТІ КАРТКИ ────
    #
    # ЩО БУЛО НЕ ТАК. Матриця оголошувала
    # `this_component_is_numerically_complete: заповнено > 0` — тобто
    # ототожнювала заповненість ОДНІЄЇ картки з готовністю складової.
    # Це дві різні характеристики: механізм може бути реалізований
    # повністю й законно віддавати чотири порожні клітини на полі, до
    # якого жодна оголошена область не доходить, — і навпаки, одне
    # демонстраційне число не робить складову завершеною.
    механізм = {
        "internal_future_conditional_reading_is_implemented": True,
        "both_internal_horizons_have_their_own_basis": True,
        "maize_maturity_low_is_implemented": maturity is not None,
        "paired_substitution_reading_is_implemented": парне is not None,
        "forward_era_reading_is_implemented": епоха is not None,
        "both_poles_have_their_own_reading_path": (
            парне is not None and епоха is not None),
        "a_filled_card_is_not_a_complete_component": True,
        "an_empty_card_is_not_a_missing_implementation": True,
        "card_fill_and_mechanism_readiness_are_different_things": True,
    }
    return {
        "subtype": Н.ГЕНОТИП,
        # ── СЛОВНИК ТОЙ САМИЙ, ЩО В МАТРИЦІ НОРМИ ────────────────────
        #
        # Знайдено активним проходом екрана: перша редакція оголошувала
        # полюси як `past`/`future`, а матриця норми — як
        # `PAST_HISTORICAL`/`FUTURE_CONDITIONAL`. Дві складові одного
        # напряму з різними назвами тих самих полюсів означали б два
        # кодові шляхи для машинного читача й зайву запинку для
        # людського. Ключі лишаються `past`/`future`, як у норми.
        "poles": ["PAST_HISTORICAL", "FUTURE_CONDITIONAL"],
        "origins": ["INTERNAL_FARM_EVIDENCE", "EXTERNAL_LIBRARY_EVIDENCE"],
        "pole_labels_uk": {"PAST_HISTORICAL": "Минулі результати",
                           "FUTURE_CONDITIONAL": "Майбутні можливості "
                                                 "й ризики"},
        "pole_keys": {"PAST_HISTORICAL": "past",
                      "FUTURE_CONDITIONAL": "future"},
        "vocabulary_matches_the_rate_matrix": True,
        "past": клітини["past"],
        "future": клітини["future"],
        "filled_cell_count": заповнено,
        "four_cells_are_optional_not_required": True,
        "every_empty_cell_carries_a_named_reason": True,
        "empty_cells_are_never_zeros": True,
        "no_cell_was_force_filled": True,
        "no_origin_was_copied_into_another": True,
        "no_pole_was_copied_into_another": True,
        "poles_do_not_share_a_reason": True,
        "each_cell_states_its_own_time_pair_basis_context_and_method": True,
        "identical_values_are_allowed_if_independently_derived": True,
        "cells_are_summable": False,
        "why_not_summable": (
            "полюси й походження — НЕЗАЛЕЖНІ читання того самого "
            "рішення, а не доданки. Складати їх означало б рахувати "
            "один механізм двічі"),
        "the_rate_neither_hides_nor_supplies_the_genotype_number": True,
        "a_genotype_passport_is_not_a_quantified_effect": True,
        "component_mechanism": механізм,
        "availability_is_derived_from_evidence_not_hardcoded": True,
        "nothing_here_asserts_a_permanent_fact_about_any_farm": True,
    }


def sc_тест(сц):
    """Чи цей сценарний рядок сам оголошує себе тестовим прикладом."""
    return bool((сц or {}).get("is_a_declared_test_or_future_example"))


def шари_даних(контекст):
    """Які шари джерела реально є на цьому поле-сезоні. Без воріт повноти."""
    розбір = контекст.get("seeding_rate_record") or {}
    return {
        "operations_journal": bool(контекст.get("recorded_hybrid")
                                   or розбір.get("value") is not None),
        "recorded_genotype": bool(контекст.get("recorded_hybrid")),
        "recorded_seeding_rate": розбір.get("value") is not None,
        "field_soil": bool(контекст.get("soil_texture_class")),
        "season_water_state": контекст.get("critical_phase_water_deficit")
        != НЕВІДОМИЙ_ДЕФІЦИТ,
        "peer_records_of_this_crop": контекст.get("peer_records_same_crop"),
        "no_mandatory_complete_field_profile": True,
        "a_missing_layer_blocks_only_what_truly_needs_it": True,
    }


# ── ЛОКАЛЬНИЙ ПАРНИЙ КОНТРАСТ ГЕНОТИПУ ─────────────────────────────────

def погодні_аналоги(контекст, кандидати):
    """Same crop-season does not automatically imply the same weather.

    Use the recorded field weather-point identity for comparability;
    do not fabricate phase-wise weather equality when points are missing.
    """
    станція = контекст.get("weather_point_id")
    if станція and any(p.get("weather_point_id") for p in кандидати):
        return [p for p in кандидати if p.get("weather_point_id") == станція]
    return кандидати


def локальний_генотип(ц, контекст):
    """Той самий сезон, та сама культура, інші поля · погода спільна.

    Альтернативне плече — УСІ інші записані гібриди цієї культури цього
    сезону, зведені в одне. Так найкращий гібрид не вибирається під
    найбільше число: контраст один і визначений заздалегідь.
    """
    гібрид = контекст["recorded_hybrid"]
    identity = ГТ.comparison_identity(гібрид)
    target_key = identity['comparison_key']
    if target_key is None:
        return {"status": НЕ_ОЦІНЕНО_СКЛАДОВА,
                "why": (ГІБРИД_НЕ_ЗАПИСАНИЙ if identity['state'] == ГТ.ВІДСУТНЯ
                        else identity.get('why') or ГІБРИД_НЕ_ЗАПИСАНИЙ),
                "identity_explanation": identity.get('why'),
                "identity_state": identity['state'],
                "ambiguous_mixture_is_not_a_single_genotype": identity['state'] == ГТ.БАГАТО}
    текстура = контекст["soil_texture_class"]
    candidates = погодні_аналоги(контекст, [
        р for р in контекст["peers"]
        if р["season"] == ц["season"] and р["hybrid"]])
    того_сезону = []
    for peer in candidates:
        peer_identity = ГТ.comparison_identity(peer['hybrid'])
        if peer_identity['comparison_key'] is not None:
            того_сезону.append(dict(peer, genotype_comparison_key=peer_identity['comparison_key'],
                                   genotype_display_name=peer_identity['name']))
    своє = [р for р in того_сезону if р['genotype_comparison_key'] == target_key]
    чуже = [р for р in того_сезону if р['genotype_comparison_key'] != target_key]
    if not своє or not чуже:
        return {"status": НЕ_ОЦІНЕНО_СКЛАДОВА, "why": ПЛЕЧЕЙ_НЕ_ВИЙШЛО,
                "peers_with_the_same_hybrid": len(своє),
                "peers_with_another_hybrid": len(чуже),
                "leave_target_field_out": True,
                "what_would_be_needed": "at least one OTHER field with the "
                                        "same recorded hybrid and one with a "
                                        "different hybrid, same crop, same "
                                        "season"}
    текстури = {р["texture"] for р in того_сезону if р["texture"]}
    # A shared CALENDAR year and texture alone cannot make a seasonal
    # contrast comparable in weather. Without a documented matching
    # weather point, keep the comparison explicitly observational/LOW.
    погодна_опора = bool(контекст.get("weather_point_id")) and all(
        р.get("weather_point_id") == контекст["weather_point_id"]
        for р in того_сезону)
    # A shared total N rate is only a limited check; timing and crop
    # availability of N may still differ. Do not upgrade association
    # strength when total nitrogen inputs differ or are undocumented.
    азот_опора = (контекст.get("nitrogen_kg_ha") is not None
                 and all(р.get("nitrogen_kg_ha") ==
                         контекст["nitrogen_kg_ha"]
                         for р in того_сезону))
    співставна = (bool(текстура) and текстури == {текстура}
                 and погодна_опора and азот_опора)
    своя_сер = st.mean([р["yield_c_ha"] for р in своє])
    чужа_сер = st.mean([р["yield_c_ha"] for р in чуже])
    r = (чужа_сер / своя_сер) if своя_сер else None
    товсті = len(своє) >= 2 and len(чуже) >= 2
    клас = (ЛОКАЛЬНИЙ_ПАРНИЙ if (товсті and співставна)
            else ЛОКАЛЬНА_АСОЦІАЦІЯ)
    сила = (E.EvidenceStrength.MODERATE if клас == ЛОКАЛЬНИЙ_ПАРНИЙ
            else E.EvidenceStrength.LOW)
    return {
        "status": ОЦІНЕНО_ЧИСЛОМ if r is not None else НЕ_ОЦІНЕНО_СКЛАДОВА,
        "evidence_class": клас,
        "strength": сила,
        "ratio_alternative_over_recorded": round(r, 6) if r is not None else None,
        "recorded_arm_mean_c_ha": round(своя_сер, 4),
        "alternative_arm_mean_c_ha": round(чужа_сер, 4),
        "recorded_arm_fields": len(своє),
        "alternative_arm_fields": len(чуже),
        "alternative_hybrids_pooled": sorted({р["genotype_display_name"] for р in чуже}),
        "comparison_records": [{
            "field": р["field"], "crop": ц.get("crop"), "season": р["season"],
            "genotype": р["genotype_display_name"],
            "arm": "recorded" if р['genotype_comparison_key'] == target_key else "alternative",
            "yield_c_ha": р["yield_c_ha"],
            "weather_point_id": р.get("weather_point_id"),
            "soil_texture": р.get("texture"), "nitrogen_kg_ha": р.get("nitrogen_kg_ha"),
        } for р in того_сезону],
        "alternative_arm_is_pooled_not_cherry_picked": True,
        "comparison_identity_rule": "EXACT_PARSED_NAME_OR_PRIMARY_VERIFIED_ALIAS",
        "excluded_ambiguous_peer_count": len(candidates)-len(того_сезону),
        "recorded_comparison_key": target_key,
        # ДВА РІЗНІ ФАКТИ, ЯКІ РАНІШЕ СТОЯЛИ В ОДНОМУ КЛЮЧІ.
        #
        # Перший — чи ровесники взяті з ТОГО САМОГО сезону. Це факт
        # побудови контрасту, і він істинний: інших сезонів у плечі немає.
        # Другий — чи спільного календарного року ДОСИТЬ, щоб назвати
        # погоду контрольованою. Це твердження, і воно хибне. Один ключ на
        # два питання читався солвером як «сезон не спільний», що неправда.
        "peers_are_from_the_same_crop_season": True,
        "shared_calendar_season_alone_controls_the_weather": False,
        "season_is_shared_so_weather_is_controlled": False,
        "season_is_shared_so_weather_is_controlled_note":
            "DEPRECATED AND AMBIGUOUS: read "
            "peers_are_from_the_same_crop_season together with "
            "shared_calendar_season_alone_controls_the_weather instead",
        "compared_peer_weather_point_ids": sorted({
            p.get("weather_point_id") for p in того_сезону
            if p.get("weather_point_id")}),
        "weather_point_match_is_not_a_full_phase_weather_control": True,
        "leave_target_field_out": True,
        "soil_texture_comparable": bool(текстура) and текстури == {текстура},
        "weather_point_comparable": погодна_опора,
        "declared_total_n_rate_comparable": азот_опора,
        # СКІЛЬКИ САМЕ розійшовся азот · щоб солвер судив сам, а не вірив
        # одному булевому слову. Порога тут не вигадується: наводиться
        # спостережений розкид, і лише рівність лишається воротами.
        "declared_total_n_kg_ha_target": контекст.get("nitrogen_kg_ha"),
        "declared_total_n_kg_ha_in_the_contrast": sorted({
            р["nitrogen_kg_ha"] for р in того_сезону
            if р.get("nitrogen_kg_ha") is not None}),
        "declared_total_n_comparability_rule":
            "EXACT_EQUALITY_OF_THE_RECORDED_TOTAL_N_NO_INVENTED_TOLERANCE",
        "equal_total_n_does_not_guarantee_equal_available_n": True,
        "soil_texture_classes_in_the_contrast": sorted(текстури),
        "is_causal_identification": False,
        "high_strength_requires": "replication and randomised assignment of "
                                  "the hybrid to the field, which a farm "
                                  "operation journal cannot provide",
        "confounded_by": ["field quality", "nutrition applied",
                          "protection applied", "sowing date",
                          "predecessor",
                          "the hybrid is chosen FOR the field, so field and "
                          "hybrid are not independent"],
        "shares_observations_with_the_attainable_reference": True,
        "origin_type": E.OriginType.LOCAL_ASSOCIATION,
        "subtype": Н.ГЕНОТИП,
    }


def майбутнє_власне_порівняння(ц, контекст):
    """Latest available own comparison, never the largest observed gain.

    The existing within-season genotype method stays unchanged. Only its
    evidence lookup differs: the future may use an earlier completed cohort.
    Exclude this field from EVERY source year, not only its selected season.
    """
    peers = [p for p in контекст.get('peers', [])
             if p.get('field') != ц['field'] and isinstance(p.get('season'), int)
             and p['season'] <= ц['season']]
    scoped = dict(контекст, peers=peers)
    years = sorted({ц['season']} | {p['season'] for p in peers}, reverse=True)
    attempts, first = [], None
    for year in years:
        comparison = локальний_генотип(dict(ц, season=year), scoped)
        attempts.append({'season':year, 'status':comparison.get('status'),
                         'recorded_arm_fields':comparison.get('recorded_arm_fields', comparison.get('peers_with_the_same_hybrid')),
                         'alternative_arm_fields':comparison.get('alternative_arm_fields', comparison.get('peers_with_another_hybrid'))})
        first = first or comparison
        if comparison.get('status') == ОЦІНЕНО_ЧИСЛОМ:
            return dict(comparison, source_season=year, searched_source_seasons=attempts,
                        source_selection_rule='LATEST_AVAILABLE_COMPLETED_COHORT_NOT_MAXIMUM_GAIN',
                        target_field_excluded_from_all_source_years=True)
    return dict(first or {}, source_season=None, searched_source_seasons=attempts,
                source_selection_rule='LATEST_AVAILABLE_COMPLETED_COHORT_NOT_MAXIMUM_GAIN',
                target_field_excluded_from_all_source_years=True)


# ── ЛОКАЛЬНИЙ КОНТРАСТ НОРМИ ВИСІВУ ────────────────────────────────────

def майбутнє_власне_порівняння_норми(ц, контекст):
    """Latest admissible same-season rate contrast; no historical target climate."""
    peers = [p for p in контекст.get('peers', [])
             if p.get('field') != ц['field'] and isinstance(p.get('season'), int)
             and not isinstance(p['season'], bool) and p['season'] <= ц['season']
             and p.get('crop') in (None, ц['crop'])
             and _число(p.get('yield_c_ha')) is not None and p['yield_c_ha'] >= 0]
    # Source arms still need their own covariate overlap. The assessed past
    # season's weather must not act as the future target's measured weather.
    scoped = dict(контекст, peers=peers, seasonal_climate={},
                  critical_phase_water_deficit=None)
    attempts, first = [], None
    for year in sorted({ц['season']} | {p['season'] for p in peers}, reverse=True):
        comparison = локальна_норма(dict(ц, season=year), dict(scoped, season=year))
        attempts.append({'season':year, 'status':comparison.get('status'), 'why':comparison.get('why')})
        first = first or comparison
        if comparison.get('status') == ОЦІНЕНО_ЧИСЛОМ:
            return dict(comparison, source_season=year, searched_source_seasons=attempts,
                        target_field_excluded_from_all_source_years=True,
                        source_selection_rule='LATEST_ADMISSIBLE_COMPLETED_COHORT_NOT_MAXIMUM_GAIN')
    return dict(first or {}, source_season=None, searched_source_seasons=attempts,
                target_field_excluded_from_all_source_years=True)


def _число_норми(сире):
    """Compare seed COUNTS using lossless unit scaling; never plants=seeds.

    kg/ha can only be compared to other kg/ha of the same crop. Unqualified
    numbers can only be compared to the same unqualified column and remain
    LOW-confidence. Missing/bag units are not numeric comparisons.
    """
    запис = Н.одиниця_норми(сире)
    клас, число = запис["unit_class"], запис["value"]
    if число is None or клас in (None, Н.НЕ_РОЗІБРАНО, Н.РОСЛИН_ГА):
        return None, None, запис
    if клас in Н.ШКАЛА_НАСІНИН:
        return "SOWN_SEEDS_PER_HA", число * Н.ШКАЛА_НАСІНИН[клас], запис
    if клас == Н.КГ_ГА:
        return "SOWN_KG_PER_HA", число, запис
    if клас == Н.БЕЗ_ОДИНИЦІ:
        return "UNQUALIFIED_RATE_UNIT", число, запис
    return None, None, запис


def _декада_сівби(дата):
    """Calendar agrometeorological decade; an explicit event-date check.

    This is a comparability aid, NOT an owner-prescribed sowing window.
    A missing/invalid event date never becomes a made-up sowing date.
    """
    from datetime import date
    try:
        д = date.fromisoformat(str(дата)[:10])
        return (д.month, (д.day - 1) // 10 + 1)
    except (TypeError, ValueError):
        return None


def _середовище_норми(контекст):
    """Machine-readable environmental fingerprint. No inferred stress."""
    return {
        "weather_point_id": контекст.get("weather_point_id"),
        "seasonal_climate": dict(контекст.get("seasonal_climate") or {}),
        "critical_phase_water_deficit": контекст.get(
            "critical_phase_water_deficit"),
        "soil_texture_class": контекст.get("soil_texture_class"),
        "soil_context": dict(контекст.get("soil_context") or {}),
        "measured_soil_zone_count": контекст.get("measured_soil_zone_count"),
        "nitrogen_kg_ha": контекст.get("nitrogen_kg_ha"),
        "recorded_hybrid": контекст.get("recorded_hybrid"),
        "sowing_date": контекст.get("recorded_sowing_date"),
        "sowing_dekade": _декада_сівби(
            контекст.get("recorded_sowing_date")),
        "seed_count_is_not_emerged_plant_density": True,
        "high_or_low_relative_to_farm_median_is_not_an_agronomic_optimum": True,
    }


def _позиція_норми_і_ризик(контекст, unit_class, rate):
    """Descriptive position, NOT an optimum and NOT a field penalty.

    Above peer rates PLUS documented phase water deficit is a diagnostic
    hypothesis worth checking. Rainfall totals alone do not identify
    water stress; high rate alone does not establish overpopulation.
    """
    all_rates = []
    season = контекст.get("season")
    for p in контекст.get("peers", ()):
        if season is not None and p.get("season") != season:
            continue
        u, v, _ = _число_норми(p.get("rate_raw"))
        if u == unit_class and v is not None:
            all_rates.append(v)
    all_rates.sort()
    if rate is None or unit_class is None or not all_rates:
        return {
            "position": "NOT_ESTABLISHED",
            "observed_comparable_rate_records": len(all_rates),
            "possible_overdensity_signal": "UNKNOWN",
            "does_not_justify_a_yield_effect": True,
        }
    middle = st.median(all_rates)
    position = ("ABOVE_RECORDED_RANGE" if rate > all_rates[-1] else
                "BELOW_RECORDED_RANGE" if rate < all_rates[0] else
                "ABOVE_FARM_MEDIAN" if rate > middle else
                "AT_OR_BELOW_FARM_MEDIAN")
    water = контекст.get("critical_phase_water_deficit")
    possible_over = (rate > middle and water == Н.ДЕФІЦИТ_ЄСТЬ)
    return {
        "position": position,
        "recorded_rate": rate,
        "peer_median": middle,
        "peer_range": [all_rates[0], all_rates[-1]],
        "unit": unit_class,
        "peer_records": len(all_rates),
        "critical_phase_water_deficit": water,
        "possible_overdensity_signal": (
            "EXPLORATORY_CROWDING_RISK_UNDER_OBSERVED_WATER_STRESS"
            if possible_over else
            "NOT_ESTABLISHED_BY_AVAILABLE_RATE_AND_WATER_RECORDS"),
        "solar_radiation_mj_m2": (контекст.get(
            "seasonal_climate") or {}).get("solar_radiation_mj_m2"),
        "heat_sum_above_10": (контекст.get(
            "seasonal_climate") or {}).get("heat_sum_above_10"),
        "seasonal_precipitation_mm": (контекст.get(
            "seasonal_climate") or {}).get("precipitation_mm"),
        "does_not_justify_a_yield_effect": True,
        "does_not_prescribe_a_target_seeding_rate": True,
        "not_an_agronomic_optimum": True,
    }


def _підтримка_контексту(контекст, низькі, високі):
    """Check empirical common support of water, heat, sunlight and soil.

    No invented drought/heat/radiation threshold. Each observed group must
    overlap the other's source-value range for a known covariate; a field
    outside BOTH groups' measured support cannot receive a transferred
    group ratio. Missing measurements reduce support, NOT become zero.
    """
    ознаки = (
        ("precipitation_mm", "SEASON_PRECIPITATION", "seasonal_climate"),
        ("et0_mm", "SEASON_ET0", "seasonal_climate"),
        ("heat_sum_above_10", "SEASON_HEAT", "seasonal_climate"),
        ("solar_radiation_mj_m2", "SEASON_RADIATION", "seasonal_climate"),
        ("days_tmax_over_30", "SEASON_HEAT_STRESS_DAYS", "seasonal_climate"),
        ("soil_cec_cmol_kg", "SOIL_CEC", "soil"),
    )
    перевірки, блокери = [], []
    for ключ, назва, шар in ознаки:
        if шар == "soil":
            ціль = (контекст.get("soil_context") or {}).get("CEC_cmol_kg")
            витягти = lambda p: p.get("soil_cec_cmol_kg")
        else:
            ціль = (контекст.get("seasonal_climate") or {}).get(ключ)
            витягти = lambda p: (p.get("seasonal_climate") or {}).get(ключ)
        lo = [_число(витягти(p)) for p in низькі]
        hi = [_число(витягти(p)) for p in високі]
        опора = {
            "feature": назва,
            "target_measured": ціль is not None,
            "low_arm_complete": all(v is not None for v in lo),
            "high_arm_complete": all(v is not None for v in hi),
            "numeric_source_is_not_a_modelled_zero": True,
        }
        if not all(v is not None for v in lo + hi):
            опора["state"] = "PARTIAL_CONTEXT_MEASUREMENTS"
            перевірки.append(опора)
            continue
        lo_range = [min(lo), max(lo)]
        hi_range = [min(hi), max(hi)]
        опора.update(low_arm_range=lo_range, high_arm_range=hi_range)
        if lo_range[1] < hi_range[0] or hi_range[1] < lo_range[0]:
            опора["state"] = "OBSERVED_ARMS_HAVE_NO_COVARIATE_OVERLAP"
            блокери.append(назва)
        elif ціль is not None and (
                ціль < min(lo_range[0], hi_range[0]) or
                ціль > max(lo_range[1], hi_range[1])):
            опора["state"] = "TARGET_IS_OUTSIDE_OBSERVED_CONTEXT_SUPPORT"
            блокери.append(назва)
        else:
            опора["state"] = "EMPIRICAL_CONTEXT_SUPPORT_OVERLAPS"
        перевірки.append(опора)
    # Задум методу (перевірка `test_14`): відсутні виміри знижують підтримку, а не блокують — оцінка лишається з
    # силою LOW. Але «не заблоковано» ≠ «підтверджено виміром»: це окрема позначка (рецензія 23.11, 2.11).
    виміряні = [о["feature"] for о in перевірки
                if о.get("state") == "EMPIRICAL_CONTEXT_SUPPORT_OVERLAPS" and о["target_measured"]]
    return {
        "checks": перевірки,
        "blocking_features": блокери,
        "measured_support_features": виміряні,
        "source_feature_overlap_required": True,
        "unmeasured_is_unknown_not_zero": True,
        "numeric_weather_or_soil_threshold_invented": False,
        "supports_transfer": not блокери,
        "supported_by_measurement": bool(виміряні),
        "why_no_support": None if виміряні else "NO_MEASURED_CONTEXT_SUPPORT",
    }


def локальна_норма(ц, контекст):
    """Two-sided rate-yield comparison within matched environments.

    A high seed rate can reduce yield, as can an insufficient rate.
    Neither effect is inferred from high/low rate alone. Before converting
    observed contrasts into a tentative numeric effect we require both
    rate cohorts within SAME crop, same completed season, same recorded
    genotype when present, matched weather point, compatible measured
    texture and, where present, sowing-dekade. We also inspect N overlap.
    A failed comparison remains a typed diagnostic, NOT a zero loss.
    """
    fingerprint = _середовище_норми(контекст)
    одиниця, цільова, parsed = _число_норми(
        контекст.get("seeding_rate_record", {}).get("unit_text")
        if контекст.get("seeding_rate_record", {}).get("unit_text")
        else контекст.get("local_practice", {}).get("recorded_rate", {}).get("value"))
    # Preserve correctly parsed actual value+unit from контекст first;
    # the original row was normalized by сирий_запис_норми.
    rec = контекст.get("seeding_rate_record") or {}
    if rec.get("value") is not None:
        сирий = rec.get("unit_text")
        if not сирий:
            сирий = rec.get("value")
        одиниця, цільова, parsed = _число_норми(сирий)
    common = {
        "environment": fingerprint,
        "recorded_rate": parsed,
        "normalized_rate_unit": одиниця,
        "normalized_recorded_rate": цільова,
        "rate_position_and_stress_risk": _позиція_норми_і_ризик(
            контекст, одиниця, цільова),
        "reference_is_local_comparable_practice_not_optimal_rate": True,
        "confounding_not_removed_by_same_season_alone": True,
        "source_weather_and_soil_used_in_matching": True,
        "both_low_and_high_rates_can_limit_yield": True,
        "established_plant_population_status": (
            "RECORDED" if контекст.get("established_plant_population_per_ha")
            else СТОЯННЯ_НЕ_ЗАПИСАНЕ),
        "origin_type": E.OriginType.LOCAL_ASSOCIATION,
        "subtype": Н.ГУСТОТА,
    }
    if одиниця is None or цільова is None:
        return dict(common, status=НЕ_ОЦІНЕНО_СКЛАДОВА,
                    why=ОДИНИЦЯ_НЕ_РОЗІБРАНА if parsed.get("unit_class")
                    == Н.НЕ_РОЗІБРАНО else НОРМА_НЕ_ЗАПИСАНА,
                    rate_response_direction="NOT_ESTABLISHED")
    того_сезону = [p for p in контекст.get("peers", ())
                   if p["season"] == ц["season"]]
    matched, rejected = [], {
        "NOT_SAME_RECORDED_GENOTYPE": 0,
        "DIFFERENT_WEATHER_POINT": 0,
        "DIFFERENT_SOIL_TEXTURE": 0,
        "DIFFERENT_SOWING_DEKADE": 0,
        "INCOMPATIBLE_RATE_UNIT": 0,
    }
    неперевірено = {"weather_point": 0, "soil_texture": 0, "sowing_dekade": 0}
    hybrid = контекст.get("recorded_hybrid")
    hybrid_identity = ГТ.comparison_identity(hybrid)
    hybrid_key = hybrid_identity["comparison_key"]
    point = контекст.get("weather_point_id")
    texture = контекст.get("soil_texture_class")
    dekade = _декада_сівби(
        контекст.get("recorded_sowing_date"))
    for p in того_сезону:
        # A different hybrid chosen for better/worse fields cannot stand
        # in for a response to RATE within the recorded target hybrid.
        # Invoice treatments/packaging do not change genotype identity.
        # Reuse the same exact-name / primary-verified-alias policy as the
        # genotype component. Preserve the existing LOW association for
        # two absent names; it does not establish genotype comparability.
        # A mixture is never a single genotype, even with identical text.
        peer_identity = ГТ.comparison_identity(p.get("hybrid"))
        peer_key = peer_identity["comparison_key"]
        both_unrecorded = (hybrid_identity["state"] == ГТ.ВІДСУТНЯ
                           and peer_identity["state"] == ГТ.ВІДСУТНЯ)
        if not both_unrecorded and (hybrid_key is None or peer_key != hybrid_key):
            rejected["NOT_SAME_RECORDED_GENOTYPE"] += 1
            continue
        if point and p.get("weather_point_id") and (
                point != p.get("weather_point_id")):
            rejected["DIFFERENT_WEATHER_POINT"] += 1
            continue
        if texture and p.get("texture") and (
                texture != p.get("texture")):
            rejected["DIFFERENT_SOIL_TEXTURE"] += 1
            continue
        other_dekade = _декада_сівби(p.get("sowing_date"))
        if dekade and other_dekade and dekade != other_dekade:
            rejected["DIFFERENT_SOWING_DEKADE"] += 1
            continue
        p_unit, p_value, p_parsed = _число_норми(p.get("rate_raw"))
        if p_unit != одиниця or p_value is None:
            rejected["INCOMPATIBLE_RATE_UNIT"] += 1
            continue
        # Невідома метеоточка, текстура чи декада — не відсіює, але й не «збіглося»: лічиться окремо (рецензія 23.11, 2.11).
        for ім, а, б in (("weather_point", point, p.get("weather_point_id")), ("soil_texture", texture, p.get("texture")),
                         ("sowing_dekade", dekade, other_dekade)):
            if not а or not б:
                неперевірено[ім] += 1
        matched.append(dict(p, matched_rate=p_value))
    basis = dict(common, total_same_crop_season_peers=len(того_сезону),
                 matched_context_peer_count=len(matched),
                 peers_rejected_by_gate=rejected,
                 matched_peers_with_unverified_context=неперевірено,
                 weather_point_match_requires_the_same_observed_point=True,
                 sowing_dekade_is_a_comparability_gate_not_a_sowing_rule=True,
                 genotype_separation_required_for_rate_number=True,
                 matched_peer_environment_not_randomized=True,
                 sample_identities_not_exposed=True)
    if len(matched) < 4:
        return dict(basis, status=НЕ_ОЦІНЕНО_СКЛАДОВА,
                    why="RATE_RESPONSE_INSUFFICIENT_MATCHED_PEER_ARMS",
                    rate_response_direction="NOT_ESTABLISHED",
                    minimum_matched_peers_for_two_arms=4,
                    source_evidence_for_both_response_directions=True)
    med = st.median([p["matched_rate"] for p in matched])
    low = [p for p in matched if p["matched_rate"] <= med]
    high = [p for p in matched if p["matched_rate"] > med]
    basis.update(local_practice_median=med,
                 local_practice_reference_unit=одиниця,
                 at_or_below_median_fields=len(low),
                 above_median_fields=len(high),
                 at_or_below_median_mean_c_ha=(
                     st.mean(p["yield_c_ha"] for p in low) if low else None),
                 above_median_mean_c_ha=(
                     st.mean(p["yield_c_ha"] for p in high) if high else None),
                 low_arm_mean_seeding_rate=(
                     st.mean(p["matched_rate"] for p in low) if low else None),
                 high_arm_mean_seeding_rate=(
                     st.mean(p["matched_rate"] for p in high) if high else None),
                 this_rate_above_comparable_peer_median=цільова > med,
                 median_is_not_an_optimum=True,
                 recorded_rate_within_observed_peer_range=(
                     min(p["matched_rate"] for p in matched) <= цільова <=
                     max(p["matched_rate"] for p in matched)))
    if len(low) < 2 or len(high) < 2:
        return dict(basis, status=НЕ_ОЦІНЕНО_СКЛАДОВА,
                    why=ПЛЕЧЕЙ_НЕ_ВИЙШЛО,
                    rate_response_direction="NOT_ESTABLISHED",
                    minimum_per_arm=2)
    context_support = _підтримка_контексту(контекст, low, high)
    basis["agroclimatic_soil_support"] = context_support
    if not basis["recorded_rate_within_observed_peer_range"]:
        return dict(basis, status=НЕ_ОЦІНЕНО_СКЛАДОВА,
                    why="TARGET_SEED_RATE_OUTSIDE_COMPARABLE_PEER_SUPPORT",
                    rate_response_direction="NOT_ESTABLISHED",
                    raw_group_contrast_not_extrapolated_to_target=True)
    if not context_support["supports_transfer"]:
        return dict(basis, status=НЕ_ОЦІНЕНО_СКЛАДОВА,
                    why="RATE_RESPONSE_CONFOUNDED_BY_AGROCLIMATE_OR_SOIL",
                    rate_response_direction="NOT_ESTABLISHED",
                    numerical_effect_not_claimed=True)
    # If N supply separates entire low/high cohorts, the observed yield
    # contrast cannot be assigned to density. No invented N cutoff:
    # only demonstrably DISJOINT observed input ranges are a veto.
    nlow = [p.get("nitrogen_kg_ha") for p in low
            if p.get("nitrogen_kg_ha") is not None]
    nhigh = [p.get("nitrogen_kg_ha") for p in high
             if p.get("nitrogen_kg_ha") is not None]
    n_pair = {
        "target_n_kg_ha": контекст.get("nitrogen_kg_ha"),
        "low_arm_n_range_kg_ha": [min(nlow), max(nlow)] if nlow else None,
        "high_arm_n_range_kg_ha": [min(nhigh), max(nhigh)] if nhigh else None,
        "both_arms_n_fully_recorded": (
            len(nlow) == len(low) and len(nhigh) == len(high)),
        "N_response_is_not_attributed_to_seeding_rate": True,
    }
    basis["nitrogen_cohort_check"] = n_pair
    if n_pair["both_arms_n_fully_recorded"] and (
            max(nlow) < min(nhigh) or max(nhigh) < min(nlow)):
        return dict(basis, status=НЕ_ОЦІНЕНО_СКЛАДОВА,
                    why="RATE_RESPONSE_CONFOUNDED_BY_NONOVERLAPPING_N",
                    rate_response_direction="NOT_ESTABLISHED",
                    raw_group_yield_ratio_not_a_rate_effect=(
                        st.mean(p["yield_c_ha"] for p in high) /
                        st.mean(p["yield_c_ha"] for p in low)))
    target_n = контекст.get("nitrogen_kg_ha")
    if (target_n is not None and n_pair["both_arms_n_fully_recorded"]
            and (target_n < min(nlow + nhigh) or
                 target_n > max(nlow + nhigh))):
        return dict(basis, status=НЕ_ОЦІНЕНО_СКЛАДОВА,
                    why="TARGET_N_OUTSIDE_COMPARABLE_PEER_SUPPORT",
                    rate_response_direction="NOT_ESTABLISHED")
    own_high = цільова > med
    own_arm, alternative = (high, low) if own_high else (low, high)
    y_own = st.mean(p["yield_c_ha"] for p in own_arm)
    y_alt = st.mean(p["yield_c_ha"] for p in alternative)
    ratio = y_alt / y_own if y_own > 0 else None
    if ratio is None:
        return dict(basis, status=НЕ_ОЦІНЕНО_СКЛАДОВА,
                    why="RATE_COMPARATOR_HAS_NO_VALID_YIELD_BASELINE",
                    rate_response_direction="NOT_ESTABLISHED")
    if ratio > 1.0:
        direction = ("POSSIBLE_EXCESS_RATE_YIELD_PENALTY"
                     if own_high else
                     "POSSIBLE_INSUFFICIENT_RATE_YIELD_PENALTY")
    elif ratio < 1.0:
        direction = "RECORDED_RATE_SIDE_OUTPERFORMED_ALTERNATIVE"
    else:
        direction = "NO_OBSERVED_RATE_SIDE_DIFFERENCE"
    basis.update(
        status=ОЦІНЕНО_ЧИСЛОМ,
        evidence_class=ЛОКАЛЬНА_АСОЦІАЦІЯ,
        strength=E.EvidenceStrength.LOW,
        ratio_alternative_over_recorded=round(ratio, 6),
        comparison_records=[{'field':p.get('field'), 'crop':p.get('crop') or ц.get('crop'),
                             'season':p['season'], 'yield_c_ha':p['yield_c_ha'],
                             'arm':'recorded' if p in own_arm else 'alternative',
                             'rate':p['matched_rate'], 'rate_unit':одиниця,
                             'weather_point_id':p.get('weather_point_id'), 'soil_texture':p.get('texture')}
                            for p in matched],
        recorded_side=("ABOVE_MATCHED_PRACTICE_MEDIAN" if own_high
                       else "AT_OR_BELOW_MATCHED_PRACTICE_MEDIAN"),
        rate_response_direction=direction,
        high_rate_can_reduce_yield=(own_high and ratio > 1.0),
        low_rate_can_reduce_yield=(not own_high and ratio > 1.0),
        evidence_claim_is_observational_not_causal=True,
        alternative_is_observed_peer_rate_class_not_a_prescription=True,
        actual_plant_population_cannot_be_inferred_from_sowing_rate=True,
        matched_soil_texture=texture,
        matched_weather_point=point,
        low_confidence_due_to_nonrandomized_rate_and_management=True,
        is_causal_identification=False,
        # Той самий розділ двох фактів, що й у складовій генотипу: сезон
        # спільний, але спільного календарного року не досить, щоб назвати
        # погоду контрольованою.
        peers_are_from_the_same_crop_season=True,
        shared_calendar_season_alone_controls_the_weather=False,
        season_is_shared_so_weather_is_controlled=False,
        season_is_shared_so_weather_is_controlled_note=(
            "DEPRECATED AND AMBIGUOUS: read "
            "peers_are_from_the_same_crop_season together with "
            "shared_calendar_season_alone_controls_the_weather instead"),
        shares_observations_with_the_attainable_reference=True,
        origin_type=E.OriginType.LOCAL_ASSOCIATION,
        subtype=Н.ГУСТОТА,
    )
    return basis

# ── СВІТОВИЙ ПЕРЕНОС ───────────────────────────────────────────────────

def світовий(підтип, контекст):
    """Перевірений виконуваний запис бібліотеки, у якого зійшлись ворота."""
    виконувані, контекстні, відхилені = Н.підібрати(підтип, контекст)
    спільне = {
        "subtype": підтип,
        "context_records_matched": [Н.провенанс(з) for з in контекстні],
        "records_rejected": відхилені,
        "registry_model_version": Н.реєстр().get("model_version"),
    }
    if not виконувані:
        return dict(спільне, status=НЕ_ОЦІНЕНО_СКЛАДОВА,
                    why=НАУКИ_НЕ_ВИЙШЛО,
                    evidence_absence_is_not_a_zero_effect=True)
    # Кілька придатних записів — беремо найсильніший за дизайном джерела,
    # а не за розміром ефекту: мета-аналіз важить більше за один дослід.
    порядок = {"GLOBAL_META_ANALYSIS": 0, "GLOBAL_SYSTEMATIC_REVIEW": 1,
               "MULTI_LOCATION_SYNTHESIS": 2, "MULTI_ENVIRONMENT_ERA_TRIAL": 3,
               "REVIEW_PLUS_FIELD_STUDIES": 4}
    виконувані = sorted(виконувані, key=lambda з: (
        порядок.get((з.get("source") or {}).get("publication_type"), 9),
        -((з.get("source") or {}).get("studies") or 0)))
    обраний = виконувані[0]
    записане_це = ((обраний.get("gates") or {})
                   .get("recorded_practice_must_map_to") or "CONTROL")
    # ── ЧИСЛОВА ЗВІРКА СЕРЕДОВИЩ · РАНІШЕ ЇЇ НЕ БУЛО ВЗАГАЛІ ──────────
    #
    # До цього «агроклиматичне зіставлення» запису було РЕЧЕННЯМ у
    # полі `source_agroclimatic_match_rule`, і ніщо його не перевіряло.
    # Запис допускався до поля за культурою, режимом води й опорою
    # норми — і все. Тепер поруч із кожним переносом їде вісь-за-віссю
    # порівняння зміряного середовища поля з ОГОЛОШЕНИМ конвертом
    # джерела, і мовчання джерела рахується мовчанням, а не збігом.
    спільне["environment_match"] = СР.звірити(
        контекст.get("field_environment") or {},
        обраний.get("source_environment_envelope"))
    спільне["environment_match_is_not_a_similarity_score"] = True
    # ── ТАБЛИЦЯ ПЛЕЧЕЙ · ДРУГА ФОРМА ЧИСЛОВОГО ДОКАЗУ ────────────────────
    #
    # Факторний польовий дослід дає не одне пулове відношення, а таблицю
    # плечей із власним LSD. Тут вона й читається: записана норма
    # кладеться на шкалу насінин, стояння лишається ВЕРХНЬОЮ межею (бо
    # сходість не записана й не вигадується), і відповідь — конверт
    # знакових плечей, які джерело оголосило значимими.
    #
    # КОЛИ ЖОДНЕ ЗАСТОСОВНЕ ПЛЕЧЕ НЕ ЗНАЧИМЕ — це теж ВІДПОВІДЬ, але
    # відповідь МЕЖЕЮ, не числом. Складова лишається видимою з власним
    # класом доказу, провенансом і найменшою різницею, яку це джерело
    # взагалі здатне побачити; точкового відношення вона не віддає.
    if (обраний.get("effect") or {}).get("kind") == Н.ТАБЛИЦЯ_ПЛЕЧЕЙ:
        розбір = контекст.get("seeding_rate_record") or {}
        конверт = Н.конверт_плечей(
            обраний, розбір.get("value"), розбір.get("unit_class"),
            сходість=контекст.get("measured_emergence_fraction"))
        значимі = конверт.get("significant_arms") or []
        найкраще = max(значимі, key=lambda п: п["delta_yield_t_ha"],
                       default=None) if значимі else None
        # ВІДНОШЕННЯ 1.0 ТУТ БУЛО ХИБНИМ ТОЧКОВИМ НУЛЕМ.
        #
        # Коли жодне плече не значиме, джерело не сказало «ефект
        # нульовий» — воно сказало «різниці не видно в межах моєї
        # роздільної здатності». Точкового відношення тут немає: є
        # МЕЖА. Тому r лишається None, а стан — окремий.
        r = float(найкраще["ratio_to_over_from"]) if найкраще else None
        не_виявлено = bool(конверт.get("no_effect_detected"))
        стан_плечей = (ОЦІНЕНО_ЧИСЛОМ if r is not None
                       else НЕ_ВИЯВЛЕНО_ЕФЕКТУ if не_виявлено
                       else НЕ_ОЦІНЕНО_СКЛАДОВА)
        return dict(
            спільне,
            status=стан_плечей,
            why=(None if r is not None or не_виявлено
                 else конверт.get("state")),
            detection_bound_t_ha=конверт.get(
                "smallest_detectable_difference_t_ha"),
            equivalence=конверт.get("equivalence"),
            undetected_is_not_zero=True,
            why_no_point_estimate=конверт.get("why_not_a_zero"),
            # Слабкості переносу лишаються ВИДИМИМИ, а не припущеними.
            transfer_caveats=[
                "the source arms are ESTABLISHED plants; the farm records "
                "SOWN seeds and the actual stand is not measured",
                "row spacing is a published factor of this source and the "
                "farm journal does not record it",
                "no laboratory CEC or agroclimatic matching to the source "
                "site-year was performed by this record",
                "one site-year on one soil: season effects are not "
                "separable",
            ],
            evidence_class=СВІТОВИЙ_ПЕРЕНОС,
            strength=E.EvidenceStrength.LOW,
            ratio_alternative_over_recorded=(round(r, 6) if r is not None
                                             else None),
            arm_envelope=конверт,
            published_absolute_delta_t_ha=(найкраще["delta_yield_t_ha"]
                                           if найкраще else 0.0),
            no_effect_detected=не_виявлено,
            relative_and_absolute_are_not_the_same_claim=True,
            provenance=Н.провенанс(обраний),
            transferability=Н.стан_переносу(обраний),
            no_target_rate_is_named=True,
            alternatives_considered=[Н.провенанс(з) for з in виконувані[1:]],
            selection_rule="arm table of one factorial trial: the envelope "
                           "carries only arms the source itself called "
                           "significant at its published LSD",
            origin_type=E.OriginType.TRANSFERRED_BENCHMARK,
        )
    переклад = Н.відношення(обраний, записане_це)
    return dict(
        спільне,
        status=(ОЦІНЕНО_ЧИСЛОМ
                if переклад.get("ratio_alternative_over_recorded") is not None
                else НЕ_ОЦІНЕНО_СКЛАДОВА),
        evidence_class=СВІТОВИЙ_ПЕРЕНОС,
        strength=E.EvidenceStrength.LOW,
        ratio_alternative_over_recorded=переклад.get(
            "ratio_alternative_over_recorded"),
        translation=переклад,
        provenance=Н.провенанс(обраний),
        transferability=Н.стан_переносу(обраний),
        alternative_is_a_treatment_class=(обраний.get("mapping") or {}).get(
            "alternative_is_a_treatment_class_not_a_rate"),
        no_target_rate_is_named=True,
        alternatives_considered=[Н.провенанс(з) for з in виконувані[1:]],
        selection_rule="strongest SOURCE DESIGN first (meta-analysis before a "
                       "single trial series), never the largest effect",
        origin_type=E.OriginType.TRANSFERRED_BENCHMARK,
    )


# ── СКЛАДОВА НАПРЯМУ · локальне, потім світове ─────────────────────────

def складова(підтип, локальне, світове, контекст):
    """Одна складова D1 · інваріант схеми, однаковий для G і для R.

    Складова ЗАВЖДИ віддає один і той самий набір координат: чи є її
    власний вхід, звідки він, чи він чинний у часі, яке локальне покриття
    `n/N` на правильному зерні, які саме записи доказу підійшли, яка сила
    доказу, чи вона застосовна — і або ЧИСЛО, або ТИПІЗОВАНУ причину його
    відсутності разом із поясненням, який запас пробувався. Відсутній шар
    даних блокує рівно те, що без нього справді не рахується.
    """
    кандидати = [к for к in (локальне, світове)
                 if к and к.get("status") == ОЦІНЕНО_ЧИСЛОМ]
    # ТРЕТІЙ ВИХІД, А НЕ «НЕМА КАНДИДАТІВ».
    #
    # Результат «джерело не змогло виявити різницю» — це ВІДПОВІДЬ із
    # власною межею, класом доказу й провенансом. Без цієї гілки він
    # падав у «нема кандидатів» і втрачав і клас, і джерело, тобто читач
    # не бачив ні того, що питання ставилось, ні чим обмежене твердження.
    не_виявлені = [к for к in (локальне, світове)
                   if к and к.get("status") == НЕ_ВИЯВЛЕНО_ЕФЕКТУ]
    доступ = доступність(підтип, контекст)
    базовий = {
        "subtype": підтип,
        # ── ІНВАРІАНТ СХЕМИ ADDENDUM ─────────────────────────────────
        "availability": доступ["availability"],
        "availability_detail": доступ,
        "origin": (локальне.get("origin_type") if локальне else None)
        or (світове.get("origin_type") if світове else None),
        "temporal_validity": E.TemporalState.CURRENT_BY_RULE,
        "local_coverage": _покриття_локальне(локальне, контекст),
        "eligible_evidence_ids": sorted({
            (з.get("provenance") or {}).get("evidence_id")
            for з in (світове,) if з and з.get("provenance")} - {None}),
        "context_evidence_ids": sorted({
            з.get("evidence_id")
            for з in ((світове or {}).get("context_records_matched") or ())
            if з.get("evidence_id")}),
        "evidence_strength": None,
        "applicability": None,
        "fallback_explanation": _пояснення_запасу(локальне, світове),
        "numeric_value_or_typed_missing_reason": None,
        "local_match": світове and локальне or локальне,
        "transfer_match": світове,
        "selected_by": None,
        "selection_is_not_the_largest_number": True,
        "a_missing_layer_blocks_only_what_truly_needs_it": True,
    }
    базовий["local_match"] = локальне
    # ПОРЯДОК ГІЛОК ТУТ — ЧАСТИНА КОНТРАКТУ.
    #
    # «Жодного числа» і «джерело відповіло межею» — два різні виходи, і
    # другий мусить перехоплюватися ПЕРШИМ. Інакше відповідь із власною
    # межею, класом доказу й провенансом тихо падає у «нема кандидатів»
    # і читач не бачить ні того, що питання ставилось, ні чим обмежене
    # твердження.
    if not кандидати and not не_виявлені:
        причини = [к.get("why") for к in (локальне, світове)
                   if к and к.get("why")]
        причина = (доступ["why"] or (причини[0] if причини
                                     else НАУКИ_НЕ_ВИЙШЛО))
        return dict(базовий, status=НЕ_ОЦІНЕНО_СКЛАДОВА,
                    ratio_alternative_over_recorded=None,
                    reason=причина,
                    all_reasons=причини,
                    numeric_value_or_typed_missing_reason=причина,
                    evidence_strength=E.EvidenceStrength.UNASSESSED,
                    applicability="NOT_APPLICABLE_WITHOUT_THIS_INPUT"
                    if доступ["availability"] != НАЯВНО
                    else "INPUT_PRESENT_BUT_NO_COMPARABLE_CONTRAST",
                    unknown_was_not_replaced_by_zero=True)
    if not кандидати and не_виявлені:
        джерельне = не_виявлені[0]
        return dict(
            базовий,
            status=НЕ_ВИЯВЛЕНО_ЕФЕКТУ,
            ratio_alternative_over_recorded=None,
            # Причина НАЗВАНА навіть тоді, коли числа немає: читач і
            # лічильник покриття не мають права побачити тут «UNNAMED».
            reason=НЕ_ВИЯВЛЕНО_ЕФЕКТУ,
            numeric_value_or_typed_missing_reason=НЕ_ВИЯВЛЕНО_ЕФЕКТУ,
            no_effect_detected=True,
            undetected_is_not_zero=True,
            unknown_was_not_replaced_by_zero=True,
            detection_bound_t_ha=джерельне.get("detection_bound_t_ha"),
            equivalence=джерельне.get("equivalence"),
            why_no_point_estimate=джерельне.get("why_no_point_estimate"),
            transfer_caveats=джерельне.get("transfer_caveats"),
            arm_envelope=джерельне.get("arm_envelope"),
            evidence_class=джерельне.get("evidence_class"),
            evidence_strength=джерельне.get("strength"),
            strength=джерельне.get("strength"),
            applicability="SOURCE_ANSWERED_WITH_A_DETECTION_BOUND",
            origin=джерельне.get("origin_type"),
            origin_type=джерельне.get("origin_type"),
            provenance=джерельне.get("provenance"),
            transferability=джерельне.get("transferability"),
            local_match=локальне,
            world_outcome=(світове or {}).get("status"),
            local_outcome=(локальне or {}).get("status"))
    обраний = min(кандидати, key=_ключ_вибору)
    r = обраний["ratio_alternative_over_recorded"]
    стан = (ОЦІНЕНО_ЧИСЛОМ if r > 1.0 + 1e-9 else
            ЗАПИСАНЕ_КРАЩЕ if r < 1.0 - 1e-9 else БЕЗ_МАТЕРІАЛЬНОГО_ЕФЕКТУ)
    інші = [к for к in кандидати if к is not обраний]
    return dict(
        базовий,
        status=стан,
        ratio_alternative_over_recorded=r,
        numeric_value_or_typed_missing_reason=r,
        # Встановлений нуль мусить доїхати до рівня напряму: саме за ним
        # напрям вирішує, що ця складова — виключене пояснення, а не
        # конкурентне. Без цього прапорця нуль «перемагав» силою класу.
        no_effect_detected=bool(обраний.get("no_effect_detected")),
        detection_bound_t_ha=обраний.get("detection_bound_t_ha"),
        equivalence=обраний.get("equivalence"),
        transfer_caveats=обраний.get("transfer_caveats"),
        arm_envelope=обраний.get("arm_envelope"),
        published_absolute_delta_t_ha=обраний.get(
            "published_absolute_delta_t_ha"),
        evidence_class=обраний.get("evidence_class"),
        evidence_strength=обраний.get("strength"),
        applicability="APPLICABLE_UNDER_A_COMPARABLE_ENVIRONMENT",
        strength=обраний.get("strength"),
        origin=обраний.get("origin_type"),
        origin_type=обраний.get("origin_type"),
        selected_by="evidence class, then evidence strength, then support "
                    "size, then the declared subtype preference",
        selected_evidence_class_order=list(ПОРЯДОК_КЛАСІВ),
        declared_preference_order=list(ОГОЛОШЕНА_ПЕРЕВАГА),
        not_selected=[{"evidence_class": к.get("evidence_class"),
                       "ratio_alternative_over_recorded": к.get(
                           "ratio_alternative_over_recorded"),
                       "why_not": "a stronger evidence class was available"}
                      for к in інші],
        conflict_with_the_other_support=_конфлікт(обраний, інші),
    )


def _покриття_локальне(локальне, контекст):
    """`n/N` на ПРАВИЛЬНОМУ зерні: поля того самого сезону тієї культури."""
    локальне = локальне or {}
    n = ((локальне.get("recorded_arm_fields") or 0)
         + (локальне.get("alternative_arm_fields") or 0)
         + (локальне.get("at_or_below_median_fields") or 0)
         + (локальне.get("above_median_fields") or 0))
    return {
        "grain": "OTHER_FIELDS_OF_THE_SAME_CROP_IN_THE_SAME_SEASON",
        "n_used_in_the_contrast": n,
        "N_peer_records_of_this_crop": контекст.get("peer_records_same_crop"),
        "target_field_excluded_from_its_own_arm": True,
        "n_is_a_field_count_not_a_replication_count": True,
    }


def _пояснення_запасу(локальне, світове):
    """Який саме запас пробувався і чим закінчився. Без тихих відмов."""
    світове = світове or {}
    return {
        "order": "LOCAL_FIRST_THEN_VERIFIED_WORLD_EVIDENCE",
        "local_attempted": bool(локальне),
        "local_outcome": (локальне or {}).get("status"),
        "local_why_not": (локальне or {}).get("why"),
        "world_attempted": bool(світове),
        "world_outcome": світове.get("status"),
        "world_why_not": світове.get("why"),
        "world_records_rejected": світове.get("records_rejected") or [],
        "external_transfer_is_not_a_measured_local_result": True,
    }


def _ключ_вибору(к):
    клас = к.get("evidence_class")
    сила = к.get("strength")
    опора = (к.get("recorded_arm_fields") or 0) + (
        к.get("alternative_arm_fields") or 0) + (
        к.get("at_or_below_median_fields") or 0) + (
        к.get("above_median_fields") or 0)
    перевага = (ОГОЛОШЕНА_ПЕРЕВАГА.index(к["subtype"])
                if к.get("subtype") in ОГОЛОШЕНА_ПЕРЕВАГА else 9)
    return (ПОРЯДОК_КЛАСІВ.index(клас) if клас in ПОРЯДОК_КЛАСІВ else 9,
            ПОРЯДОК_СИЛИ.index(сила) if сила in ПОРЯДОК_СИЛИ else 9,
            -опора, перевага)


def _конфлікт(обраний, інші):
    """Розбіжність опор ЗБЕРІГАЄТЬСЯ. Несумісні знаменники не усереднюються."""
    r = обраний.get("ratio_alternative_over_recorded")
    for к in інші:
        інше = к.get("ratio_alternative_over_recorded")
        if інше is None or r is None:
            continue
        if (r - 1.0) * (інше - 1.0) < 0:
            return {
                "state": "LOCAL_AND_WORLD_EVIDENCE_POINT_IN_OPPOSITE_"
                         "DIRECTIONS",
                "selected_ratio": r,
                "other_ratio": інше,
                "other_evidence_class": к.get("evidence_class"),
                "resolution": "the conflict is preserved and shown; the two "
                              "ratios rest on different denominators and are "
                              "not averaged",
                "averaged": False}
    return {"state": "NO_DIRECTIONAL_CONFLICT", "averaged": False}


# ── ОДНА ВИБРАНА ОРІЄНТАЦІЯ НАПРЯМУ ────────────────────────────────────

def вибрати_напрям(складові):
    """Одна складова веде напрям. G і R не складаються без спільної моделі."""
    оцінені = [с for с in складові
               if с.get("status") in (ОЦІНЕНО_ЧИСЛОМ, ЗАПИСАНЕ_КРАЩЕ,
                                      БЕЗ_МАТЕРІАЛЬНОГО_ЕФЕКТУ)
               and с.get("ratio_alternative_over_recorded") is not None]
    # Складова з МЕЖЕЮ замість числа теж дала відповідь, і вона мусить
    # бути видимою у зведенні окремою категорією.
    без_виявленого = [с for с in складові
                      if с.get("status") == НЕ_ВИЯВЛЕНО_ЕФЕКТУ]
    # ── ВСТАНОВЛЕНИЙ НУЛЬ НЕ ВЕДЕ НАПРЯМУ ────────────────────────────────
    #
    # Складова без ЗНАКУ — не конкурентне пояснення, а виключене. Таких
    # дві різні: та, де пулове відношення вийшло рівно 1.0 (нуль
    # ВСТАНОВЛЕНО), і та, де джерело не змогло побачити різницю (нуль
    # НЕ встановлено, є лише межа). Жодна не має права вести напрям:
    # інакше напрям звітує 0,0 і ховає знакову знахідку другої
    # складової. Обидві лишаються ВИДИМИМИ, але ведуть лише тоді, коли
    # більше вести нікому.
    зі_знаком = [с for с in оцінені
                 if not с.get("no_effect_detected")
                 and с.get("status") != БЕЗ_МАТЕРІАЛЬНОГО_ЕФЕКТУ]
    придатні = зі_знаком or оцінені
    спільне = {
        "components_estimated": [с["subtype"] for с in оцінені],
        "components_with_a_signed_effect": [с["subtype"] for с in зі_знаком],
        "components_with_no_detected_effect": [
            с["subtype"] for с in (оцінені + без_виявленого)
            if с.get("no_effect_detected")],
        # Встановлений нуль із точкової оцінки — ІНША категорія, ніж
        # невиявлений ефект, і вони не зливаються в один список.
        "components_with_an_established_zero": [
            с["subtype"] for с in оцінені
            if с.get("status") == БЕЗ_МАТЕРІАЛЬНОГО_ЕФЕКТУ],
        "components_answered": [с["subtype"] for с in
                                (оцінені + без_виявленого)],
        "a_component_without_a_detected_effect_does_not_lead": True,
        "why_an_undetected_effect_does_not_lead": (
            "a component whose source could not detect a difference carries "
            "a BOUND, not a signed effect; letting it lead would replace "
            "the other component's finding with a non-answer. The bound "
            "stays visible and is never reported as a zero"),
        "joint_genotype_density_model_available": False,
        "components_were_summed": False,
        "why_not_summed": "no verified paired genotype x density model "
                          "identifies a non-overlapping increment, so the "
                          "two component effects are shown separately and "
                          "exactly one leads the direction",
        "selection_is_not_the_largest_number": True,
    }
    if not придатні:
        return dict(спільне, selected=None,
                    status=НЕ_ОЦІНЕНО_СКЛАДОВА)
    обраний = min(придатні, key=lambda с: _ключ_вибору({
        "evidence_class": с.get("evidence_class"),
        "strength": с.get("strength") or с.get("evidence_strength"),
        "subtype": с.get("subtype"),
    }))
    return dict(спільне, selected=обраний, status=обраний["status"],
                not_leading=[{"subtype": с["subtype"],
                              "ratio_alternative_over_recorded": с[
                                  "ratio_alternative_over_recorded"],
                              "evidence_class": с.get("evidence_class"),
                              "why_not_leading": "a stronger evidence class "
                                                 "or strength led the "
                                                 "direction"}
                             for с in придатні if с is not обраний])


# ── A · ОРІЄНТОВНИЙ ІСТОРИЧНИЙ МІНУС У КОНВЕРТІ Y4 ─────────────────────

def історичний(вибір, знак):
    """Кандидат-пояснення ВСЕРЕДИНІ недобору Y4. Це НЕ бронь P2."""
    обраний = вибір.get("selected")
    недобір = знак.get("shortfall_t_ha")
    факт = знак.get("actual_yield_t_ha")
    спільне = {
        "NOT_P2_BOOKING": True,
        "is_strict_historical_attribution": False,
        "reduces_p2_unattributed": False,
        "changes_the_attainable_reference": False,
        "y4_shortfall_t_ha": недобір,
        "y4_actual_t_ha": факт,
        "y4_reference_t_ha": знак.get("reference_t_ha"),
        "y4_reference_money_eligible": знак.get("reference_money_eligible"),
        "y4_shortfall_money_ready": знак.get("shortfall_money_ready"),
        # КЛАС ЕТАЛОНА ЇДЕ РАЗОМ ІЗ ПРИДАТНІСТЮ.
        #
        # Придатність рядка Y4 і АВТОРИТЕТ знімка, з якого цей рядок
        # узятий, — дві різні речі. Орієнтовна гривня напряму перевіряла
        # лише першу, тому на відтвореному (не прийнятому) еталоні вона
        # все одно рахувалась. Тепер клас іде в оцінювач, і закриті
        # ворота еталона закривають і цю гривню — число ефекту лишається.
        "y4_reference_class": знак.get("reference_class"),
        "y4_outperformance_t_ha": знак.get("outperformance_t_ha"),
        "reference_method_version": знак.get("reference_method_version"),
        "reference_profile_id": знак.get("reference_profile_id"),
        "semantic_role": "ORIENTATIVE_DIAGNOSTIC_CONTRIBUTION",
        "overlaps": [dict(п) for п in ПЕРЕТИНИ],
    }
    if обраний is None:
        return dict(спільне, status=НЕ_ОЦІНЕНО_СКЛАДОВА,
                    effect_t_ha=None, reason=НАУКИ_НЕ_ВИЙШЛО,
                    unknown_was_not_replaced_by_zero=True)
    r = обраний["ratio_alternative_over_recorded"]
    if факт is None:
        return dict(спільне, status=НЕ_ОЦІНЕНО_СКЛАДОВА, effect_t_ha=None,
                    reason=НЕМАЄ_ЕТАЛОНА,
                    ratio_alternative_over_recorded=r,
                    why="the Y4 seam gives no factual yield for this target, "
                        "so there is no baseline to apply the contrast to",
                    unknown_was_not_replaced_by_zero=True)
    сирий = Н.дельта_y(факт, r)
    if обраний["status"] == ЗАПИСАНЕ_КРАЩЕ:
        return dict(спільне, status=ЗАПИСАНЕ_КРАЩЕ, effect_t_ha=0.0,
                    ratio_alternative_over_recorded=r,
                    unbounded_effect_t_ha=сирий,
                    subtype=обраний["subtype"],
                    evidence_class=обраний.get("evidence_class"),
                    strength=обраний.get("strength"),
                    percent_of_the_y4_shortfall_explained=None,
                    favorable_practice_counted_as_loss=False,
                    why="the compared alternative performed WORSE than the "
                        "recorded choice: that is a favorable result for the "
                        "recorded choice, not a loss")
    обмежений = сирий
    if недобір is None:
        стан, чому = НЕ_ОЦІНЕНО_СКЛАДОВА, НЕМАЄ_ЕТАЛОНА
        обмежений = None
    elif недобір <= 0:
        стан = "NO_Y4_SHORTFALL_TO_EXPLAIN"
        обмежений = 0.0
        чому = ("this field-season met or beat its attainable reference, so "
                "there is no historical shortfall for any direction to "
                "explain; the forward scenario stays separate and valid")
    else:
        обмежений = round(min(недобір, max(0.0, сирий)), 6)
        стан = (ОЦІНЕНО_ЧИСЛОМ if обмежений > 1e-9
                else БЕЗ_МАТЕРІАЛЬНОГО_ЕФЕКТУ)
        чому = None
    частка = (round(обмежений / недобір, 6)
              if (обмежений is not None and недобір and недобір > 0) else None)
    return dict(
        спільне,
        status=стан,
        effect_t_ha=обмежений,
        unbounded_effect_t_ha=сирий,
        bounded_by_the_y4_envelope=True,
        ratio_alternative_over_recorded=r,
        subtype=обраний["subtype"],
        evidence_class=обраний.get("evidence_class"),
        strength=обраний.get("strength"),
        origin_type=обраний.get("origin_type"),
        percent_of_the_y4_shortfall_explained=частка,
        percent_is_of_yield_not_of_the_gap=True,
        why=чому)


# ── ЗНАКОВИЙ КОНТРАСТ ЗАПИСАНОЇ ПРАКТИКИ ───────────────────────────────
#
# ЩО ЦЕ ВИПРАВЛЯЄ. `історичний()` на стані ЗАПИСАНЕ_КРАЩЕ віддає
# `effect_t_ha = 0.0`. Для конверта Y4 це правильно: сприятливий вибір не
# є втратою і втратою рахуватись не має. Але читач бачив НУЛЬ там, де
# насправді є КОРИСТЬ, і добре рішення господарства лишалось невидимим.
#
# Тому тут стоїть ОКРЕМЕ число з власною семантикою, а кандидат-втрата
# Y4 лишається незмінним. Два питання — дві відповіді:
#
#   «яка частина недобору Y4 може об'яснюватись цим вибором»
#        → `історичний()`, стеля Y4, нуль на сприятливому виборі;
#   «наскільки записаний вибір виявився кращим або гіршим за названу
#    здійсненну альтернативу»
#        → ось це, зі ЗНАКОМ, без стелі Y4.
#
# ОРІЄНТАЦІЯ ЗНАКУ ОГОЛОШЕНА СЛОВАМИ. Знак — це внесок ЗАПИСАНОЇ
# ПРАКТИКИ. `дельта_y(факт, r)` дає приріст, який дала б АЛЬТЕРНАТИВА,
# тому внесок практики — рівно протилежне число:
#
#   альтернатива краща (r > 1) → практика гірша → контраст МІНУС;
#   альтернатива гірша  (r < 1) → практика краща → контраст ПЛЮС.
#
# Одна формула `-дельта_y`, одне правило, жодного виведення знаку з
# кольору чи зі статусу.

НЕМА_КОМПАРАТОРА = "NO_IDENTIFIED_FEASIBLE_COMPARATOR"
СЛАБКА_АСОЦІАЦІЯ = "OBSERVED_FAVOURABLE_ASSOCIATION_NOT_A_CAUSAL_SAVING"


def контраст_практики(вибір, знак, контекст):
    """Знаковий контраст «записане проти названої альтернативи».

    Поза конвертом Y4 і поза P2. Числа без названого компаратора тут не
    буває, і вигаданого рівно-нуля теж: «ефекту не виявлено» лишається
    власним станом.
    """
    # Імпорт локальний із тієї самої причини, що й в `оцінити`: модуль
    # грошей тягне цей модуль назад, і на рівні файлу це коло.
    from app.core.напрями import гроші as ГР

    обраний = вибір.get("selected")
    факт = знак.get("actual_yield_t_ha")
    спільне = {
        "crop": контекст["crop"],
        "season": знак.get("season"),
        # Орієнтація — у словах, щоб її не читали з кольору.
        "sign_orientation": (
            "PLUS means the RECORDED practice turned out BETTER than the "
            "named feasible alternative, a possible AVOIDED loss. MINUS "
            "means the recorded practice turned out WORSE than it."),
        "is_a_y4_loss_candidate": False,
        "is_bounded_by_the_y4_envelope": False,
        "is_a_y4_outperformance": False,
        "changes_the_y4_shortfall": False,
        "changes_the_attainable_reference": False,
        "is_a_p2_booking": False,
        "reduces_p2_unattributed": False,
        "summable_with_any_other_stream": False,
        "y4_shortfall_t_ha": знак.get("shortfall_t_ha"),
        "y4_outperformance_t_ha": знак.get("outperformance_t_ha"),
    }
    if обраний is None:
        return dict(спільне, status=НЕ_ОЦІНЕНО_СКЛАДОВА,
                    signed_t_ha=None, reason=НЕМА_КОМПАРАТОРА,
                    why="no component produced a comparator, so there is "
                        "nothing the recorded practice can be contrasted "
                        "against",
                    unknown_was_not_replaced_by_zero=True)
    if обраний.get("status") == НЕ_ВИЯВЛЕНО_ЕФЕКТУ:
        # МЕЖА — НЕ НУЛЬ І НЕ ЗНАК. Джерело не побачило різниці, тому ні
        # плюса, ні мінуса, ні вигаданого рівно-нуля тут не з'являється.
        return dict(спільне, status=НЕ_ВИЯВЛЕНО_ЕФЕКТУ,
                    signed_t_ha=None,
                    reason=НЕ_ВИЯВЛЕНО_ЕФЕКТУ,
                    detection_bound_t_ha=обраний.get("detection_bound_t_ha"),
                    equivalence=обраний.get("equivalence"),
                    undetected_is_not_zero=True,
                    why="the source could not detect a difference between "
                        "the recorded practice and the alternative, so "
                        "neither a plus nor a minus is established",
                    unknown_was_not_replaced_by_zero=True)
    r = обраний.get("ratio_alternative_over_recorded")
    if факт is None or Н.не_число(r):
        return dict(спільне, status=НЕ_ОЦІНЕНО_СКЛАДОВА, signed_t_ha=None,
                    reason=НЕМАЄ_ЕТАЛОНА if факт is None else НАУКИ_НЕ_ВИЙШЛО,
                    ratio_alternative_over_recorded=r,
                    why="no measured yield for this field-season, so the "
                        "contrast has no baseline to apply to"
                        if факт is None else
                        "the selected component carries no ratio",
                    unknown_was_not_replaced_by_zero=True)

    приріст_альтернативи = Н.дельта_y(факт, r)
    підписаний = (None if приріст_альтернативи is None
                  else round(-приріст_альтернативи, 6))
    клас = обраний.get("evidence_class")
    # СЛАБКА АСОЦІАЦІЯ НЕ НАЗИВАЄТЬСЯ «ЗБЕРЕЖЕНИМ». Локальний
    # спостережний контраст двох полів не є причинним доказом, тому
    # сприятливий бік такого контрасту лишається АСОЦІАЦІЄЮ.
    причинно = клас == СВІТОВИЙ_ПЕРЕНОС
    сприятливо = підписаний is not None and підписаний > 1e-9
    несприятливо = підписаний is not None and підписаний < -1e-9
    назва = (ГР.СПРИЯТЛИВИЙ_КОНТРАСТ if сприятливо
             else ГР.НЕСПРИЯТЛИВИЙ_КОНТРАСТ if несприятливо else None)
    стан = (ОЦІНЕНО_ЧИСЛОМ if (сприятливо or несприятливо)
            else БЕЗ_МАТЕРІАЛЬНОГО_ЕФЕКТУ)
    return dict(
        спільне,
        status=стан,
        signed_t_ha=підписаний,
        label=назва,
        # Яка саме складова стоїть за цим числом — видно ОДРАЗУ, щоб
        # генотипове число не прочитали як нормове.
        rests_on_component=обраний.get("subtype"),
        # ── ЩО ЦЕ ЧИСЛО Є І ЧИМ ВОНО НЕ Є ────────────────────────────
        #
        # На справжніх даних УСІ такі числа стоять на складовій
        # ГЕНОТИПУ і на класі LOCAL_OBSERVATIONAL_ASSOCIATION, тобто на
        # спостережному контрасті полів того самого господарства. Великі
        # привабливі суми тут особливо небезпечні: їх легко прочитати як
        # доведену користь або втрату НАЗВАНОГО гібрида, якою вони не є,
        # і ще легше — як доказ, що працює зріз НОРМИ, яким вони не є
        # зовсім. Аналіз гібридів відкладено Власником, тому це число
        # лишається ПОШУКОВИМ спостереженням із прямими застереженнями.
        is_a_low_exploratory_observation=(
            клас != СВІТОВИЙ_ПЕРЕНОС),
        is_a_validated_benefit_or_loss_of_a_named_genotype=False,
        is_a_seeding_rate_effect=(обраний.get("subtype") == Н.ГУСТОТА),
        must_not_be_a_d1_headline_number=True,
        must_be_absent_from_any_rate_summary=(
            обраний.get("subtype") != Н.ГУСТОТА),
        no_prescription_is_implied=True,
        genotype_analysis_is_parked=True,
        exploratory_warning=(
            "this contrast rests on an observational comparison between "
            "this farm's own fields. It is NOT an independently validated "
            "benefit or loss of the recorded hybrid, NOT a seeding-rate "
            "effect, and NOT a prescription. Hybrid and variety analysis "
            "is parked, so it stays an exploratory observation."
            if клас != СВІТОВИЙ_ПЕРЕНОС else
            "this contrast rests on a transferred source record and "
            "remains conditional on its declared environment envelope; "
            "it is not a prescription."),
        direction=("RECORDED_PRACTICE_WAS_BETTER" if сприятливо else
                   "RECORDED_PRACTICE_WAS_WORSE" if несприятливо else
                   "NO_MATERIAL_DIFFERENCE_FROM_THE_COMPARATOR"),
        favourable_reading=(
            None if not сприятливо else
            ("POSSIBLE_AVOIDED_LOSS" if причинно else СЛАБКА_АСОЦІАЦІЯ)),
        causal_claim_made=False,
        claim_is_causal_only_if_source_qualified=причинно,
        comparator={
            "component": обраний.get("subtype"),
            "treatment_class": (обраний.get("transfer_match") or {}).get(
                "alternative_is_a_treatment_class"),
            "evidence_class": клас,
            "evidence_strength": обраний.get("strength"),
            "origin_type": обраний.get("origin_type"),
            "provenance": (обраний.get("transfer_match") or {}).get(
                "provenance"),
            "local_match": обраний.get("local_match"),
            "comparator_is_named": True,
        },
        ratio_alternative_over_recorded=r,
        alternative_gain_t_ha=приріст_альтернативи,
        actual_yield_t_ha=факт,
        denominator_is_the_measured_yield_not_the_reference=True,
        applicability="the comparator is drawn from this same recorded "
                      "season, so the contrast speaks about the season that "
                      "actually happened",
        confounding_not_removed=True,
        confounding_note="the recorded practice was not randomised against "
                         "the alternative: nitrogen, sowing date, "
                         "predecessor and subfield water are not held",
        evidence_class=клас,
        strength=обраний.get("strength"),
        origin_type=обраний.get("origin_type"),
        # ЯВНА ТЕОРЕТИЧНА БАЗОВА ЛІНІЯ, І ВОНА ПОЗНАЧЕНА ЯК ТЕОРЕТИЧНА.
        #
        # Власник сказав прямо: якщо канонічний розрив 3 000, а
        # сприятливий контраст +300, то розрив лишається 3 000, а
        # «без цієї практики» було б 3 300. Не новий Y4 і не 2 700.
        counterfactual_baseline={
            "is_a_labelled_theoretical_baseline": True,
            "is_a_new_reference": False,
            "corrects_the_canonical_shortfall": False,
            "shortfall_under_the_named_alternative_t_ha": (
                None if (знак.get("shortfall_t_ha") is None
                         or підписаний is None)
                else round(знак["shortfall_t_ha"] + підписаний, 6)),
            "canonical_shortfall_stays_t_ha": знак.get("shortfall_t_ha"),
            # ЩО САМЕ ОЗНАЧАЄ ЦЕ ЧИСЛО — залежить від знаку, тому воно й
            # назване одним іменем «розрив за названої альтернативи», а
            # сенс проговорено окремо для кожного боку.
            "meaning": (
                "the shortfall this field-season would have shown if the "
                "NAMED alternative had been used instead of the recorded "
                "practice. With a FAVOURABLE contrast it is LARGER than "
                "the canonical shortfall, because the recorded practice "
                "held part of the loss away. With an UNFAVOURABLE one it "
                "is SMALLER. In neither case does it replace, correct or "
                "subtract from the canonical shortfall."),
            "canonical_shortfall_was_not_adjusted_by_this_number": True,
        },
        overlaps=[dict(п) for п in ПЕРЕТИНИ])


# ── РОЗРІДЖЕНА 2×2 · ДВА ПОЛЮСИ × ДВА ПОХОДЖЕННЯ ДОКАЗУ ────────────────
#
# Чотири клітини НЕ є чотирма обов'язковими сумами. Це розріджена
# матриця: кожна клітина або несе ЗНАКОВЕ число з усім, що робить його
# перевірюваним, або несе НАЗВАНУ причину, чому числа немає. Нуля на
# місці відсутньої клітини не з'являється.
#
#                 ВНУТРІШНІЙ доказ        ЗОВНІШНІЙ доказ
#   МИНУЛЕ    записана практика проти   перенесений/модельний
#             названої альтернативи     ефект під фактичним сезоном
#   МАЙБУТНЄ  відгук на дію, якщо є     умовний відгук і спад за
#             локальна валідація        джерельною моделлю
#
# ПОХОДЖЕННЯ — НЕ СИЛА. Внутрішнє не означає HIGH: асоціація двох полів
# лишається LOW. Зовнішнє не означає LOW: якість дослідження й
# ПЕРЕНОСИМІСТЬ на це поле оцінюються ОКРЕМО одна від одної. Тому в
# кожній клітині стоять три різні речі: походження, сила доказу і стан
# переносу — і жодна з них не виводиться з іншої.
#
# КОЛОНКИ Й ПОЛЮСИ НЕ СУМУЮТЬСЯ. Коли два походження не згодні, незгода
# ПОКАЗУЄТЬСЯ: ні середнього, ні вибору більшої гривні, ні приховування
# невигідного боку.

ВНУТРІШНІЙ = "INTERNAL_FARM_EVIDENCE"
ЗОВНІШНІЙ = "EXTERNAL_LIBRARY_EVIDENCE"
МИНУЛЕ = "PAST_HISTORICAL"
МАЙБУТНЄ = "FUTURE_CONDITIONAL"
КЛІТИНКА_ПОРОЖНЯ = "NO_NUMBER_IN_THIS_CELL"


def _гроші_клітинки(полюс, знакове, ворота, додатково):
    """ОДНЕ рішення про гривню для КОЖНОЇ вихідної клітини 2×2.

    ЩО ЦЕ ВИПРАВЛЯЄ. `майбутнє_походження` чесно відмовлялось оцінювати
    локальну спостережну асоціацію: `positive_prospective_gross_uah_per_ha`
    лишався `None`, а `money_withheld_because` називав причину. Але сама
    клітина 2×2 множила знакове число на ціну БЕЗУМОВНО — щойно ворота
    ціни придатні, незалежно від полюса й класу доказу. Вихідна клітина
    одночасно несла `signed_uah_per_ha: "2000.00"` і текст «майбутню
    гривню з цього не рахуємо». Два протилежні твердження в одному
    словнику — і під активним UI читач побачив би саме число.

    Тепер рішення одне й ухвалюється тут:

    * немає числа — немає гривні, і причина не потрібна: порожнечу
      пояснює `why_absent`;
    * ворота ціни непридатні — гривні немає, причина від воріт;
    * якщо клітина вже НАЗВАЛА заборону, заборона старша за ворота;
    * МАЙБУТНЄ оцінюється лише від джерельної переносної моделі
      відгуку. Локальне співвідношення двох груп полів лишається
      знаковим діагностичним числом і не підвищується до обіцяного
      прибутку наступного сезону;
    * МИНУЛЕ не зачіпається: історична діагностична гривня така, як була.
    """
    if знакове is None:
        return None, None
    if not (ворота or {}).get("eligible"):
        return None, ((ворота or {}).get("state")
                      or "the same-crop price gate is not eligible")
    названа = додатково.get("money_withheld_because")
    if названа:
        return None, названа
    if (полюс == МАЙБУТНЄ
            and додатково.get("is_a_source_qualified_response_model")
            is not True):
        return None, ("a prospective number is priced only from a "
                      "source-qualified transferable response model, and "
                      "this cell is not one: no forward UAH is computed")
    import decimal
    return str((decimal.Decimal(str(знакове))
                * decimal.Decimal(ворота["price_uah_t"])).quantize(
        decimal.Decimal("0.01"), rounding=decimal.ROUND_HALF_UP)), None


def _клітинка(походження, полюс, джерело, знакове, ворота, чому=None,
              **додатково):
    """Одна клітина 2×2 · або знакове число з провенансом, або причина."""
    # `джерело` — це САМА складова походження (локальна або світова), а
    # не обгортка з вкладеним `transfer_match`: провенанс, переносимість
    # і звірка середовищ лежать у ній безпосередньо.
    джерело = джерело or {}
    провенанс = джерело.get("provenance") or {}
    локальне = джерело.get("local_coverage") or {}
    # ОДНЕ рішення про гривню, і воно НЕ суперечить власному тексту
    # клітини: коли гривні немає, причина стоїть у тому самому ключі.
    гривня, заборона = _гроші_клітинки(полюс, знакове, ворота, додатково)
    if заборона is not None:
        додатково["money_withheld_because"] = заборона
        # ── ОДНЕ РІШЕННЯ ЗНІМАЄ ВСІ ГРОШОВІ КЛЮЧІ, А НЕ ОДИН ─────────
        #
        # ЗНАЙДЕНО ВЛАСНОЮ ПЕРЕВІРКОЮ. `_гроші_клітинки` забирав
        # `signed_uah_per_ha`, бо клітина не є джерельною переносною
        # моделлю відгуку, — і та сама клітина далі несла
        # `positive_prospective_gross_uah_per_ha: "1960.00"`, бо це
        # число приходило з читання прямо, мимо рішення. Клітина
        # одночасно казала «майбутньої гривні з цього не рахуємо» і
        # показувала гривню. Під активним UI читач побачив би саме
        # число.
        #
        # Перебір іде по ІМЕНІ ключа, а не за списком: грошовий ключ,
        # який хтось додасть завтра, обійти це рішення не зможе.
        знято = {}
        for ключ in list(додатково):
            if ключ == "money_withheld_because":
                continue
            if ключ.endswith("_uah_per_ha") or ключ == "money_stream":
                if додатково[ключ] is not None:
                    знято[ключ] = додатково[ключ]
                додатково[ключ] = None
        додатково["money_keys_cleared_by_the_single_decision"] = sorted(знято)
        додатково["one_decision_clears_every_money_key_not_just_one"] = True
        if знято:
            додатково["why_those_money_keys_were_cleared"] = (
                "рішення про гривню в цій клітині одне, і воно "
                "негативне: %s. Залишити поруч інше грошове число "
                "означало б два протилежні твердження в одному "
                "словнику" % заборона)
    elif "money_withheld_because" not in додатково:
        # Ключ стоїть у КОЖНІЙ клітині, навіть порожній: читачеві не
        # треба вгадувати, чи його відсутність означає «гроші можна».
        додатково["money_withheld_because"] = None
    додатково["money_decision_is_taken_once_for_the_whole_cell"] = True
    return dict({
        "origin_type": походження,
        "pole": полюс,
        "signed_t_ha": знакове,
        "signed_uah_per_ha": гривня,
        "why_absent": чому if знакове is None else None,
        "state": КЛІТИНКА_ПОРОЖНЯ if знакове is None else ОЦІНЕНО_ЧИСЛОМ,
        # ── ТРИ РІЗНІ РЕЧІ, ЖОДНА НЕ ВИВЕДЕНА З ІНШОЇ ────────────────
        # Клас доказу можна ЗАМІСТИТИ, і лише явно: експертна крива у
        # зовнішній клітині мусить називатись експертною, а не класом
        # того опублікованого запису, який цю клітину не заповнив.
        "evidence_class": (додатково.pop("evidence_class_override", None)
                           or джерело.get("evidence_class")),
        "evidence_strength": (додатково.pop("expert_strength", None)
                              or джерело.get("strength")),
        "transferability": джерело.get("transferability"),
        "origin_does_not_set_the_strength": True,
        # ── що робить число перевірюваним ────────────────────────────
        "grain": "FIELD_CROP_SEASON",
        "coverage_n_of_n": локальне or None,
        "treatment_versus_control": (провенанс.get("comparator")
                                     or джерело.get(
                                         "treatment_versus_control")),
        "source": {"doi": провенанс.get("doi"),
                   "evidence_id": провенанс.get("evidence_id"),
                   "publication_type": провенанс.get("publication_type")}
        if провенанс else None,
        "environment_match": джерело.get("environment_match"),
        "applicability": джерело.get("applicability"),
        "uncertainty": провенанс.get("uncertainty"),
        "data_state": джерело.get("availability"),
        "model_version": ВЕРСІЯ,
        "evidence_registry_version": Н.реєстр().get("model_version"),
        "price_gate_state": (ворота or {}).get("state"),
        "no_number_means_a_named_reason_never_a_zero": True,
    }, **додатково)


def майбутнє_походження(джерело, знак, контекст, ворота):
    """ЗНАКОВА майбутня відповідь ОДНОГО походження доказу.

    ЩО ЦЕ ВИПРАВЛЯЄ. Майбутня клітина 2×2 бралась із ОДНОГО сценарію
    напряму — того, що виграв відбір, — і другому походженню діставалась
    порожнеча навіть тоді, коли воно мало власне придатне відношення.
    Дві клітини, підведені до одного переможця, не є двома незалежно
    доказаними прочитаннями.

    Тут кожне походження рахує СВОЮ відповідь зі СВОГО відношення, зі
    своєю силою, своїм станом переносу й своєю придатністю до грошей. Їх
    не усереднюють і не складають: вони стоять поруч, навіть коли
    знаки протилежні.

    ГРОШІ — ЛИШЕ ВІД ДЖЕРЕЛЬНОЇ МОДЕЛІ. Локальна спостережна асоціація
    лишається знаковим діагностичним числом і НЕ підвищується до
    перевіреного відгуку дії: інакше співвідношення двох груп полів
    виглядало б обіцяним прибутком наступного сезону.
    """
    if (джерело or {}).get('evidence_class') == ЛОКАЛЬНА_АСОЦІАЦІЯ:
        from . import норма_майбутнє as RF
        return RF.evaluate(контекст.get('future_target') or {}, контекст, джерело)
    факт = знак.get("actual_yield_t_ha")
    r = (джерело or {}).get("ratio_alternative_over_recorded")
    клас = (джерело or {}).get("evidence_class")
    спільне = {
        "evidence_class": клас,
        "evidence_strength": (джерело or {}).get("strength"),
        "transferability": (джерело or {}).get("transferability"),
        "origin_type": (джерело or {}).get("origin_type"),
        "is_a_proven_predictive_model": False,
        "exploratory_local_association_not_a_response_model": (
            клас == ЛОКАЛЬНА_АСОЦІАЦІЯ),
        "no_target_rate_is_named": True,
        "climatic_risk": контекст.get("forward_precipitation_risk"),
        "climatic_risk_is_a_past_frequency_not_a_forecast": True,
        "a_sensitivity_interval_is_not_a_probability_or_ci": True,
    }
    if (джерело or {}).get("status") == НЕ_ВИЯВЛЕНО_ЕФЕКТУ:
        return dict(спільне, state=НЕ_ВИЯВЛЕНО_ЕФЕКТУ,
                    signed_conditional_delta_y=None,
                    why="the source could not detect a difference, so there "
                        "is no signed forward reading from this origin",
                    detection_bound_t_ha=(джерело or {}).get(
                        "detection_bound_t_ha"),
                    undetected_is_not_zero=True)
    if факт is None or Н.не_число(r):
        return dict(спільне, state=НЕ_ОЦІНЕНО_СКЛАДОВА,
                    signed_conditional_delta_y=None,
                    why=("no measured yield for this field-season"
                         if факт is None else
                         "this evidence origin produced no ratio of its own"))
    знакова = Н.дельта_y(факт, r)
    знакова = None if знакова is None else round(знакова, 6)
    плюс = None if знакова is None else round(max(0.0, знакова), 6)
    спад = None if знакова is None else round(min(0.0, знакова), 6)
    джерельна_модель = клас == СВІТОВИЙ_ПЕРЕНОС
    гривня = None
    if джерельна_модель and плюс and (ворота or {}).get("eligible"):
        import decimal as _d
        гривня = str((_d.Decimal(str(плюс))
                      * _d.Decimal(ворота["price_uah_t"])).quantize(
            _d.Decimal("0.01"), rounding=_d.ROUND_HALF_UP))
    return dict(
        спільне,
        state=ОЦІНЕНО_ЧИСЛОМ,
        signed_conditional_delta_y=знакова,
        positive_prospective_gross_opportunity_t_ha=плюс,
        possible_negative_signed_downside_t_ha=спад,
        positive_prospective_gross_uah_per_ha=гривня,
        ratio_alternative_over_recorded=r,
        downside_is_not_a_past_loss=True,
        downside_must_not_be_shown_as_a_gain=True,
        a_negative_scenario_was_not_clipped_to_zero=True,
        scenario_direction=(
            "ALTERNATIVE_WOULD_GIVE_MORE" if знакова > 1e-9 else
            "ALTERNATIVE_WOULD_GIVE_LESS" if знакова < -1e-9 else
            "NO_MATERIAL_DIFFERENCE"),
        # Гроші лише від джерельної моделі, і причина названа.
        is_a_source_qualified_response_model=джерельна_модель,
        money_withheld_because=(
            None if джерельна_модель else
            "a local observational association is a signed diagnostic "
            "number, not a verified action response: no forward UAH is "
            "computed from it"),
        provenance=(джерело or {}).get("provenance"),
    )


def не_межа_норми(джерело):
    """Складова віддала ЧИСЛО, а не межу виявлення."""
    return (джерело or {}).get("status") != НЕ_ВИЯВЛЕНО_ЕФЕКТУ


# ── ЗОВНІШНЄ ПОХОДЖЕННЯ · ОПУБЛІКОВАНЕ ПЕРШЕ, ЕКСПЕРТНЕ ЯК ОГОЛОШЕНА
#    ЗАМІНА ───────────────────────────────────────────────────────────
#
# Власник уточнив 2026-10-11: експертна крива НИЗЬКОЇ доказовості живе у
# ЗОВНІШНЬОМУ походженні цієї самої 2×2, а не окремою поверхнею збоку, і
# НІКОЛИ не копіюється у внутрішнє — внутрішнє рахується лише з
# самостійно придатного доказу господарства й лишається невідомим із
# НАЗВАНОЮ причиною, коли такого доказу немає.
#
# Порядок усередині зовнішнього суворий: ОПУБЛІКОВАНИЙ контраст старший
# за експертну криву завжди, бо він вимір, а вона — припущення. Клітина
# прямо каже, ЧИМ вона порахована.

ДЖЕРЕЛО_ОПУБЛІКОВАНЕ = "PUBLISHED_TRANSFERABLE_CONTRAST"
ДЖЕРЕЛО_ЕКСПЕРТНЕ = "OWNER_AUTHORISED_LOW_EXPERT_MODEL"


def _експертне_придатне(експертний):
    """Експертна крива дала ЧИСЛО для МИНУЛОГО полюса.

    Після перебудови шару (Owner 2026-10-11, координатор #6108302230)
    це знакове число — відʼємне діагностичне читання: чого записаній
    нормі НЕ ВИСТАЧИЛО проти довідки умов. Придатної норми тут немає за
    змістом, а не через брак даних.
    """
    return bool(експертний) and експертний.get(
        "signed_delta_y_t_ha") is not None


def _експертне_майбутнє_придатне(експертний):
    """Число майбутнього є окремим відгуком, а не дзеркалом минулого."""
    return (bool(експертний)
            and експертний.get("forward_numeric_state")
            == НВ.МАЙБУТНЄ_ДЖЕРЕЛЬНО_ПІДТВЕРДЖЕНЕ
            and експертний.get("forward_opportunity_signed_delta_y_t_ha")
            is not None)


def _присуд_придатності(експертний):
    """Присуд придатності як ЗМІСТ порожньої клітини, а не як тиша.

    «Норма придатна» — це ВІДПОВІДЬ, а не відсутня величина. Клітина
    без числа мусить нести саме її, інакше екран читався б так, ніби
    про норму нічого не відомо.
    """
    e = експертний or {}
    присуд = e.get("suitability")
    if not присуд:
        return {}
    return {
        "rate_suitability": присуд,
        "why_this_verdict": e.get("why_this_verdict"),
        "condition_reference_low": e.get("condition_reference_low"),
        "condition_reference_high": e.get("condition_reference_high"),
        "condition_reference_unit": e.get("condition_reference_unit"),
        "comparator": e.get("comparator"),
        "why_this_comparator_is_credible_here": e.get(
            "why_this_comparator_is_credible_here"),
        "no_quantified_credit_is_defensible": e.get(
            "no_quantified_credit_is_defensible"),
        "no_penalty_is_supported_on_this_side": e.get(
            "no_penalty_is_supported_on_this_side"),
        "this_is_not_a_zero_effect": e.get("this_is_not_a_zero_effect"),
        "a_suitable_rate_is_a_finding_not_a_missing_value": e.get(
            "a_suitable_rate_is_a_finding_not_a_missing_value"),
    }


def _зовнішнє_минуле(світове, світове_знак, межа, чому, ворота, експертний):
    """Минула клітина зовнішнього походження.

    ІСТОРИЧНЕ ЕКСПЕРТНЕ ЧИТАННЯ — НЕ ДОВЕДЕНА ПРИЧИНА. Це
    НЕКАНОНІЧНИЙ гіпотетичний діагностичний контрфакт: скільки названа
    альтернатива дала б у тому сезоні, що вже стався, за експертною
    кривою. Канонічними грошима конверта воно не стає ніколи, у P2 не
    потрапляє, і прийнятий Y4 лишається єдиним авторитетом.
    """
    if світове_знак is not None:
        return _клітинка(
            ЗОВНІШНІЙ, МИНУЛЕ, світове, світове_знак, ворота,
            чому=чому,
            applies_to_the_season_that_actually_happened=True,
            detection_bound_t_ha=світове.get("detection_bound_t_ha"),
            equivalence=світове.get("equivalence"),
            computed_from=ДЖЕРЕЛО_ОПУБЛІКОВАНЕ,
            a_published_contrast_outranks_the_expert_curve=True)
    # ── МЕЖА — НЕ ЧИСЛО ──────────────────────────────────────────────
    #
    # Опублікований ВИМІР старший за експертну криву завжди. Але межа
    # виявлення вимірю не дорівнює: вона каже «ефекту понад X я не
    # побачив», тобто числа не дає. Тому експертна крива має право
    # заповнити клітину, а межа лишається В ТІЙ САМІЙ клітині — і якщо
    # експертна оцінка більша за межу, це названо прямо.
    межа_число = світове.get("detection_bound_t_ha")
    if межа and not _експертне_придатне(експертний):
        return _клітинка(
            ЗОВНІШНІЙ, МИНУЛЕ, світове, None, ворота,
            чому=НЕ_ВИЯВЛЕНО_ЕФЕКТУ,
            applies_to_the_season_that_actually_happened=True,
            detection_bound_t_ha=межа_число,
            equivalence=світове.get("equivalence"),
            undetected_is_not_zero=True,
            computed_from=None)
    if not _експертне_придатне(експертний):
        return _клітинка(
            ЗОВНІШНІЙ, МИНУЛЕ, світове, None, ворота,
            чому=чому,
            applies_to_the_season_that_actually_happened=True,
            computed_from=None,
            expert_model_state=(експертний or {}).get("state"),
            why_the_expert_model_did_not_fill_this_cell=(
                (експертний or {}).get("why")
                or (експертний or {}).get("why_no_number")
                or "no expert response model produced a number for this "
                   "field-season"),
            **_присуд_придатності(експертний))
    знакове = експертний["signed_delta_y_t_ha"]
    return _клітинка(
        ЗОВНІШНІЙ, МИНУЛЕ, світове, знакове, ворота,
        чому=None,
        applies_to_the_season_that_actually_happened=True,
        computed_from=ДЖЕРЕЛО_ЕКСПЕРТНЕ,
        evidence_class_override=Н.ЕКСПЕРТНА_МОДЕЛЬ,
        expert_model_id=експертний.get("model_id"),
        expert_model_version=експертний.get("model_version"),
        expert_strength=експертний.get("evidence_strength"),
        signed_low_t_ha=експертний.get("signed_delta_y_low_t_ha"),
        signed_high_t_ha=експертний.get("signed_delta_y_high_t_ha"),
        uncertainty_kind=експертний.get("uncertainty_kind"),
        is_a_noncanonical_hypothetical_diagnostic_counterfactual=True,
        is_a_proven_historical_cause=False,
        is_accepted_y4_or_p2_money=False,
        # ── ЗНАК ТУТ ПРИХОДИТЬ ІЗ ПРИСУДУ, НЕ З ВИБОРУ КРАЮ ──────────
        #
        # Раніше ця клітина була невідʼємною за побудовою, бо
        # порівнювалась із власним оптимумом кривої. Так народжувалась
        # вигідна сума там, де її ніхто не доводив. Тепер число — це
        # те, чого ЗАПИСАНІЙ нормі не вистачило проти довідки умов, і
        # воно відʼємне саме тому, що записана норма стояла поза
        # довідкою.
        signed_reading_is_what_the_recorded_rate_fell_short_by=True,
        no_opposite_endpoint_was_chosen_to_manufacture_a_positive=True,
        a_negative_past_is_not_proven_historical_loss=True,
        sensitivity_signed_t_ha=експертний.get(
            "sensitivity_signed_delta_y_t_ha"),
        sensitivity_is_a_labelled_reading_not_the_finding=True,
        why_this_number_is_negative=(
            "the recorded rate lies outside the condition reference for the "
            "stratum this field-season matched, so the model expects it "
            "fell short of that reference. It is a hypothetical diagnostic "
            "shortfall, not a proven historical loss, and the accepted Y4 "
            "remains the only authority on what this field could have "
            "yielded"),
        rate_suitability=експертний.get("suitability"),
        why_this_verdict=експертний.get("why_this_verdict"),
        reference_edge_compared_against=експертний.get(
            "reference_edge_compared_against"),
        condition_reference_low=експертний.get("condition_reference_low"),
        condition_reference_high=експертний.get("condition_reference_high"),
        condition_reference_unit=експертний.get("condition_reference_unit"),
        comparator=експертний.get("comparator"),
        why_this_comparator_is_credible_here=експертний.get(
            "why_this_comparator_is_credible_here"),
        expert_parameters=експертний.get("expert_parameters"),
        model_support=експертний.get("model_rate_basis"),
        detection_bound_t_ha=межа_число,
        source_reported_only_a_detection_bound=bool(межа),
        undetected_is_not_zero=True if межа else None,
        expert_estimate_exceeds_the_source_detection_bound=(
            None if (межа_число is None or знакове is None)
            else abs(знакове) > float(межа_число)),
        why_the_bound_stays_visible=(
            "the only admissible published record could not detect a "
            "difference within its own resolution. That is a bound, not a "
            "number, so the Owner-authorised expert curve fills the cell "
            "while the bound stays beside it. An expert estimate larger "
            "than the bound is flagged, not hidden" if межа else None))


def _зовнішнє_майбутнє(світове, знак, контекст, ворота, експертний):
    """Майбутня клітина зовнішнього походження · та сама черга."""
    читання = майбутнє_походження(світове, знак, контекст, ворота)
    if читання.get("signed_conditional_delta_y") is not None:
        return dict(читання, computed_from=ДЖЕРЕЛО_ОПУБЛІКОВАНЕ,
                    a_published_contrast_outranks_the_expert_curve=True)
    if not _експертне_майбутнє_придатне(експертний):
        чому_нема = ((експертний or {}).get(
            "why_future_is_not_independently_validated")
            or читання.get("why")
            or (експертний or {}).get("why")
            or (експертний or {}).get("why_no_number")
            or "no independent future response for this field-season")
        return dict(читання, computed_from=None,
                    expert_model_state=(експертний or {}).get("state"),
                    why=чому_нема,
                    why_the_expert_model_did_not_fill_this_cell=чому_нема,
                    **_присуд_придатності(експертний))
    # Майбутнє читає лише окремо підтверджений відгук. Його інтервал,
    # якщо джерело його дало, також має бути незалежним від інтервалу
    # історичної діагностики. Відсутню межу не домислюємо.
    плюс = експертний["forward_opportunity_signed_delta_y_t_ha"]
    return dict(
        читання,
        state=ОЦІНЕНО_ЧИСЛОМ,
        computed_from=ДЖЕРЕЛО_ЕКСПЕРТНЕ,
        evidence_class=Н.ЕКСПЕРТНА_МОДЕЛЬ,
        evidence_strength=експертний.get("evidence_strength"),
        signed_conditional_delta_y=плюс,
        signed_low_t_ha=експертний.get("forward_signed_delta_y_low_t_ha"),
        signed_high_t_ha=експертний.get("forward_signed_delta_y_high_t_ha"),
        uncertainty_kind=експертний.get("uncertainty_kind"),
        positive_prospective_gross_opportunity_t_ha=плюс,
        positive_prospective_gross_uah_per_ha=експертний.get(
            "expert_modelled_conditional_gross_uah_per_ha"),
        money_stream=експертний.get("money_stream"),
        money_is_modelled_not_proven=True,
        money_withheld_because=експертний.get("money_withheld_because"),
        expert_model_id=експертний.get("model_id"),
        expert_model_version=експертний.get("model_version"),
        expert_parameters=експертний.get("expert_parameters"),
        rate_suitability=експертний.get("suitability"),
        why_this_verdict=експертний.get("why_this_verdict"),
        reference_edge_compared_against=експертний.get(
            "reference_edge_compared_against"),
        condition_reference_low=експертний.get("condition_reference_low"),
        condition_reference_high=експертний.get("condition_reference_high"),
        condition_reference_unit=експертний.get("condition_reference_unit"),
        comparator=експертний.get("comparator"),
        why_this_comparator_is_credible_here=експертний.get(
            "why_this_comparator_is_credible_here"),
        sensitivity_signed_t_ha=експертний.get(
            "sensitivity_signed_delta_y_t_ha"),
        sensitivity_is_a_labelled_reading_not_the_finding=True,
        forward_opportunity_meaning=експертний.get(
            "forward_opportunity_meaning"),
        the_past_penalty_and_the_forward_opportunity_are_one_magnitude_read_twice=False,
        they_must_never_be_summed=True,
        is_a_proven_predictive_model=False,
        is_an_expert_model_not_a_measurement=True,
        is_a_seeder_prescription=False,
        a_negative_scenario_was_not_clipped_to_zero=True,
        downside_must_not_be_shown_as_a_gain=True,
        no_opposite_endpoint_was_chosen_to_manufacture_a_positive=True,
        why_this_cell_is_positive=(
            "only an independently qualified future response can fill "
            "this cell; its sign is preserved and the past diagnostic "
            "is not added to it"),
        why=None)


def дві_на_дві(норма, знак, контекст, ворота, практика, сценарій,
               експертний=None, internal_future=None):
    """Розріджена 2×2 для складової НОРМИ ВИСІВУ.

    Реалізована й перевіряється саме для норми: решта восьми напрямів і
    складова генотипу лишаються як були. Форма спільна, щоб її можна
    було пізніше застосувати до інших напрямів без переписування.
    """
    import decimal as _dec

    локальне = норма.get("local_match") or {}
    світове = норма.get("transfer_match") or {}
    факт = знак.get("actual_yield_t_ha")

    def _знакове(джерело):
        """Внесок ЗАПИСАНОЇ практики за цим джерелом · той самий знак."""
        r = (джерело or {}).get("ratio_alternative_over_recorded")
        if факт is None or Н.не_число(r):
            return None
        приріст = Н.дельта_y(факт, r)
        return None if приріст is None else round(-приріст, 6)

    # Контраст практики САМОЇ норми: та сама орієнтація знаку, те саме
    # правило `-дельта_y`, але джерелом є складова норми, хай і не вона
    # веде напрям. Світова гілка має пріоритет лише тому, що в неї є
    # провенанс; коли жодна не дала відношення, тут None.
    контраст_норми = (_знакове(світове) if не_межа_норми(світове)
                      else None)
    if контраст_норми is None:
        контраст_норми = _знакове(локальне)

    чому_локальне = (локальне.get("why") or локальне.get("reason")
                     or "no comparable local contrast for this field-season")
    чому_світове = (світове.get("why") or світове.get("reason")
                    or "no admissible library record for this field-season")
    # МЕЖА — НЕ ЧИСЛО. Коли джерело не виявило різниці, клітина лишається
    # порожньою з НАЗВАНОЮ причиною, а межа їде поруч.
    межа = світове.get("status") == НЕ_ВИЯВЛЕНО_ЕФЕКТУ
    світове_знак = None if межа else _знакове(світове)

    минуле = {
        ВНУТРІШНІЙ: _клітинка(
            ВНУТРІШНІЙ, МИНУЛЕ, локальне, _знакове(локальне), ворота,
            чому=чому_локальне,
            comparator_is_the_farms_own_peer_fields=True,
            confounding_not_removed=True),
        ЗОВНІШНІЙ: _зовнішнє_минуле(світове, світове_знак, межа,
                                     чому_світове, ворота, експертний),
    }
    # ── МАЙБУТНЄ · КОЖНЕ ПОХОДЖЕННЯ РАХУЄ СВОЄ ──────────────────────
    #
    # ДВА ДЕФЕКТИ ПІДРЯД СТОЯЛИ ТУТ, І ОБИДВА ЗАКРИТІ.
    #
    # Перший: клітина бралась зі сценарію НАПРЯМУ незалежно від того,
    # чия це складова, тому матриця норми показувала генотипове число як
    # своє. Другий: навіть після того виправлення обидві клітини
    # підводились до ОДНОГО сценарію-переможця, і друге походження
    # лишалось порожнім, хоч мало власне придатне відношення. Дві
    # клітини на одному переможці — не два незалежно доказані
    # прочитання.
    #
    # Тепер кожне походження рахує СВОЮ майбутню відповідь зі СВОГО
    # відношення. Генотип тут не бере участі за побудовою, тому
    # підмінити норму він не може в принципі.
    майбутні = {
        ВНУТРІШНІЙ: (internal_future if internal_future is not None else
                       майбутнє_походження(локальне, знак, контекст, ворота)),
        ЗОВНІШНІЙ: _зовнішнє_майбутнє(світове, знак, контекст, ворота,
                                      експертний),
    }
    майбутнє = {}
    for походження, читання in майбутні.items():
        джерело = ((internal_future if internal_future is not None else локальне)
                   if походження == ВНУТРІШНІЙ else світове)
        майбутнє[походження] = _клітинка(
            походження, МАЙБУТНЄ, джерело,
            читання.get("signed_conditional_delta_y"), ворота,
            чому=читання.get("why"),
            positive_prospective_gross_opportunity_t_ha=читання.get(
                "positive_prospective_gross_opportunity_t_ha"),
            possible_negative_signed_downside_t_ha=читання.get(
                "possible_negative_signed_downside_t_ha"),
            positive_prospective_gross_uah_per_ha=читання.get(
                "positive_prospective_gross_uah_per_ha"),
            scenario_direction=читання.get("scenario_direction"),
            is_a_proven_predictive_model=False,
            exploratory_local_association_not_a_response_model=читання.get(
                "exploratory_local_association_not_a_response_model"),
            is_a_source_qualified_response_model=читання.get(
                "is_a_source_qualified_response_model"),
            money_withheld_because=читання.get("money_withheld_because"),
            downside_is_not_a_past_loss=читання.get(
                "downside_is_not_a_past_loss"),
            downside_must_not_be_shown_as_a_gain=читання.get(
                "downside_must_not_be_shown_as_a_gain"),
            a_negative_scenario_was_not_clipped_to_zero=читання.get(
                "a_negative_scenario_was_not_clipped_to_zero"),
            detection_bound_t_ha=читання.get("detection_bound_t_ha"),
            computed_from_this_origin_not_from_the_direction_winner=True,
            a_genotype_number_is_never_shown_as_a_rate_number=True,
            climatic_risk=читання.get("climatic_risk"),
            # ЧИМ порахована клітина — частина самої клітини, а не лише
            # читання: інакше читач бачить число без його походження.
            computed_from=читання.get("computed_from"),
            evidence_class_override=(читання.get("evidence_class")
                                     if читання.get("computed_from")
                                     == ДЖЕРЕЛО_ЕКСПЕРТНЕ else None),
            expert_strength=(читання.get("evidence_strength")
                             if читання.get("computed_from")
                             == ДЖЕРЕЛО_ЕКСПЕРТНЕ else None),
            expert_model_id=читання.get("expert_model_id"),
            expert_model_version=читання.get("expert_model_version"),
            signed_low_t_ha=читання.get("signed_low_t_ha"),
            signed_high_t_ha=читання.get("signed_high_t_ha"),
            uncertainty_kind=читання.get("uncertainty_kind"),
            # ПРИСУД ПРИДАТНОСТІ ЇДЕ В КЛІТИНУ РАЗОМ ІЗ ЧИСЛОМ І
            # ОКРЕМО ВІД НЬОГО: там, де числа немає, присуд і є
            # відповіддю.
            rate_suitability=читання.get("rate_suitability"),
            why_this_verdict=читання.get("why_this_verdict"),
            comparator=читання.get("comparator"),
            why_this_comparator_is_credible_here=читання.get(
                "why_this_comparator_is_credible_here"),
            condition_reference_low=читання.get("condition_reference_low"),
            condition_reference_high=читання.get("condition_reference_high"),
            condition_reference_unit=читання.get("condition_reference_unit"),
            reference_edge_compared_against=читання.get(
                "reference_edge_compared_against"),
            sensitivity_signed_t_ha=читання.get("sensitivity_signed_t_ha"),
            sensitivity_is_a_labelled_reading_not_the_finding=читання.get(
                "sensitivity_is_a_labelled_reading_not_the_finding"),
            no_quantified_credit_is_defensible=читання.get(
                "no_quantified_credit_is_defensible"),
            no_penalty_is_supported_on_this_side=читання.get(
                "no_penalty_is_supported_on_this_side"),
            this_is_not_a_zero_effect=читання.get("this_is_not_a_zero_effect"),
            a_suitable_rate_is_a_finding_not_a_missing_value=читання.get(
                "a_suitable_rate_is_a_finding_not_a_missing_value"),
            signed_reading_is_what_the_recorded_rate_fell_short_by=читання.get(
                "signed_reading_is_what_the_recorded_rate_fell_short_by"),
            expert_parameters=читання.get("expert_parameters"),
            is_an_expert_model_not_a_measurement=читання.get(
                "is_an_expert_model_not_a_measurement"),
            money_stream=читання.get("money_stream"),
            money_is_modelled_not_proven=читання.get(
                "money_is_modelled_not_proven"),
            why_the_expert_model_did_not_fill_this_cell=читання.get(
                "why_the_expert_model_did_not_fill_this_cell"),
            expert_model_state=читання.get("expert_model_state"),
            no_opposite_endpoint_was_chosen_to_manufacture_a_positive=(
                читання.get(
                    "no_opposite_endpoint_was_chosen_to_manufacture_a_"
                    "positive")),
            why_this_number_is_negative=читання.get(
                "why_this_number_is_negative"),
            why_this_cell_is_positive=читання.get("why_this_cell_is_positive"),
            they_must_never_be_summed=читання.get("they_must_never_be_summed"))
    if internal_future is not None:
        for key in ('method_id', 'future_yield_baseline', 'future_conditions', 'source_season',
                    'comparison_records', 'searched_source_seasons', 'source_selection_rule',
                    'assumptions', 'comparison_context', 'arithmetic', 'time_meaning'):
            майбутнє[ВНУТРІШНІЙ][key] = internal_future.get(key)
        майбутнє[ВНУТРІШНІЙ]['future_reading_state'] = internal_future['state']
        майбутнє[ВНУТРІШНІЙ]['evidence_strength'] = 'LOW'
        майбутнє[ВНУТРІШНІЙ]['is_conditional_scenario'] = True

    # Owner v2 percentages belong to their own temporal cell even without
    # a yield baseline. Do not copy the past suitability into the future.
    if (експертний or {}).get("owner_matrix_version"):
        for temporal, cells in (("past", минуле), ("future", майбутнє)):
            assessment = експертний[temporal + "_assessment"]
            cell = cells[ЗОВНІШНІЙ]
            cell["owner_expert_assessment"] = assessment
            cell['context_scenarios'] = (експертний.get('context_scenarios') or {}).get(temporal)
            cell["owner_context_missing_reason"] = експертний["matrix_context"].get(
                temporal + "_missing_reason")
            cell["owner_count_is_modelled"] = експертний["count_input"]["modelled"]
            cell["owner_expert_strength"] = "LOW"
            cell["owner_percent_is_not_a_proven_loss"] = True
            # Each temporal reading keeps its own context and yield basis.
            # Equal outputs are possible; they remain two views of one effect,
            # never additive effects or a claim of statistical independence.
            cell.update(they_must_never_be_summed=True,
                        no_pole_was_copied_into_another=True,
                        identical_values_are_allowed_if_independently_derived=True)
            if cell.get("computed_from") != ДЖЕРЕЛО_ОПУБЛІКОВАНЕ:
                valuation = експертний.get(temporal + "_money_valuation") or {}
                ft = експертний.get("future_conditional_delta_t_ha")
                # Норма в кг/га через модельну М1000 — теж число, з низькою впевненістю (DEC-098 п. 4, 30.10.2026,
                # замість D18 «порожня з причиною»); ознака «модельна М1000» лишається біля числа.
                if temporal == "future" and ft:
                    cell.update(signed_t_ha=ft["central"], signed_low_t_ha=ft["min"],
                                signed_high_t_ha=ft["max"], why_absent=None,
                                state=ОЦІНЕНО_ЧИСЛОМ, computed_from=ДЖЕРЕЛО_ЕКСПЕРТНЕ,
                                evidence_class=Н.ЕКСПЕРТНА_МОДЕЛЬ, evidence_strength="LOW",
                                is_a_source_qualified_response_model=False,
                                is_an_owner_approved_conditional_expert_scenario=True,
                                comparison=експертний.get("future_comparison"),
                                future_yield_baseline=експертний.get("future_yield_baseline"),
                                expert_model_state=assessment["state"],
                                why_the_expert_model_did_not_fill_this_cell=None,
                                is_an_expert_model_not_a_measurement=True,
                                exploratory_local_association_not_a_response_model=False,
                                no_forecast_is_implied_by_the_forward_reading=True)
                    cell["positive_prospective_gross_opportunity_t_ha"] = ft["central"]
                    cell["positive_prospective_gross_uah_per_ha"] = valuation.get("signed_uah_per_ha")
                cell["owner_money_valuation"] = valuation
                # Модельна М1000 (DEC-098 п. 4): гроші йдуть у клітинку з низькою впевненістю й позначкою.
                for key in ("signed_uah_per_ha", "signed_low_uah_per_ha",
                            "signed_high_uah_per_ha", "money_stream",
                            "money_withheld_because", "price_provenance"):
                    cell[key] = valuation.get(key)
                cell["money_is_modelled_not_proven"] = True
                if експертний["count_input"]["modelled"]:
                    cell.update(evidence_strength="LOW", count_is_modelled_m1000=True)
            if cell.get("computed_from") != ДЖЕРЕЛО_ОПУБЛІКОВАНЕ:
                cell["rate_suitability"] = None
                cell["condition_reference_low"] = assessment.get("reference_low")
                cell["condition_reference_high"] = assessment.get("reference_high")
                cell["condition_reference_unit"] = "SOWN_SEEDS_PER_HA"
                if cell.get("signed_t_ha") is None:
                    cell["why_absent"] = НВ.причина_відсутності_тонн_v2(експертний, temporal)

    # ── НЕЗГОДА ПОКАЗУЄТЬСЯ, А НЕ УСЕРЕДНЮЄТЬСЯ ──────────────────────
    внутр, зовн = (минуле[ВНУТРІШНІЙ]["signed_t_ha"],
                   минуле[ЗОВНІШНІЙ]["signed_t_ha"])
    незгода = (внутр is not None and зовн is not None
               and ((внутр > 1e-9) != (зовн > 1e-9)))
    заповнені = [(п, о) for п, кл in (("past", минуле),
                                      ("future", майбутнє))
                 for о, к in кл.items() if к["signed_t_ha"] is not None]
    return {
        "subtype": норма.get("subtype"),
        "past": минуле,
        "future": майбутнє,
        "poles": [МИНУЛЕ, МАЙБУТНЄ],
        "origins": [ВНУТРІШНІЙ, ЗОВНІШНІЙ],
        "filled_cells": [list(п) for п in заповнені],
        "filled_cell_count": len(заповнені),
        "four_cells_are_optional_not_required": True,
        "cells_are_summable": False,
        "poles_are_summable": False,
        "origins_are_summable": False,
        "why_not_summable": (
            "past and future answer different questions, and the two "
            "origins are two readings of the SAME question. Adding either "
            "pair would count one effect twice."),
        "origins_disagree": незгода,
        "disagreement_resolution": (
            "both readings are shown with their own provenance and "
            "strength; they are not averaged, the larger UAH is not "
            "chosen, and the unfavourable one is not hidden"
            if незгода else None),
        "averaged": False,
        "largest_uah_was_not_chosen": True,
        "unfavourable_evidence_was_not_hidden": True,
        "origin_is_not_strength": True,
        # Клієнтські ярлики полюсів. Ліворуч НЕ «Втрати»: там може
        # стояти і зелений плюс уникненої втрати поруч із мінусом. Мова
        # ярликів оголошена в самому ключі, а не в гілці по країні.
        "pole_labels_uk": {
            МИНУЛЕ: "Минулі результати",
            МАЙБУТНЄ: "Майбутні можливості й ризики",
        },
        "left_pole_is_not_called_losses_because": (
            "it may carry a positive avoided-loss contribution beside a "
            "negative one"),
        "implemented_for": Н.ГУСТОТА,
        "other_directions_unchanged": True,
        # Майбутнє рахується з ВЛАСНИХ складових норми, тому питання
        # «чия це складова» тут більше не виникає за побудовою.
        "forward_is_computed_per_origin_not_from_the_direction_winner": True,
        "forward_origins_are_independently_evidenced": True,
        "direction_level_scenario_owner_component": (сценарій or {}).get(
            "d1_component"),
        "the_genotype_neither_hides_nor_supplies_the_rate_number": True,
        "forward_readings": майбутні,
        # ── КОНТРАСТ ПРАКТИКИ САМОЇ НОРМИ, А НЕ НАПРЯМУ ──────────────
        #
        # ТУТ БУЛА ДРУГА ПІДМІНА ТОГО САМОГО РОДУ. Контраст практики
        # напряму стоїть на складовій, яка напрям ВЕДЕ, а на справжніх
        # даних це майже завжди ГЕНОТИП. Покласти його в матрицю НОРМИ
        # означало б показати генотипове число як нормове — рівно те,
        # що заборонено. Тому тут рахується власний контраст норми, і
        # коли норма числа не має, тут порожньо з названою причиною.
        "signed_practice_contrast_of_the_rate": {
            "signed_t_ha": контраст_норми,
            "signed_uah_per_ha": (
                None if (контраст_норми is None
                         or not (ворота or {}).get("eligible"))
                else str((_dec.Decimal(str(контраст_норми))
                          * _dec.Decimal(ворота["price_uah_t"])).quantize(
                    _dec.Decimal("0.01"), rounding=_dec.ROUND_HALF_UP))),
            "why_absent": (None if контраст_норми is not None
                           else "the seeding-rate component produced no "
                                "ratio of its own on this field-season"),
            "is_the_rate_own_number_not_the_directions": True,
        },
        # Контраст НАПРЯМУ подається окремо й ПІДПИСАНИЙ своєю складовою,
        # щоб його не прочитали як нормовий.
        "direction_level_practice_contrast": {
            "signed_t_ha": (практика or {}).get("signed_t_ha"),
            "signed_uah_per_ha": (практика or {}).get("signed_uah_per_ha"),
            "label": (практика or {}).get("label"),
            "stream": (практика or {}).get("stream"),
            "rests_on_component": ((практика or {}).get("comparator") or {}
                                   ).get("component"),
            "is_not_the_rate_number": True,
            "is_a_low_exploratory_observation": (практика or {}).get(
                "is_a_low_exploratory_observation"),
            "is_a_seeding_rate_effect": (практика or {}).get(
                "is_a_seeding_rate_effect"),
            "must_not_be_a_d1_headline_number": True,
            "exploratory_warning": (практика or {}).get(
                "exploratory_warning"),
            "shown_here_only_to_say_it_is_NOT_the_rate_number": True,
        },
        # ── ЗВЕДЕННЯ НОРМИ · ЛИШЕ ВЛАСНІ ЧИСЛА НОРМИ ─────────────────
        "rate_summary": {
            "signed_past_t_ha": контраст_норми,
            "signed_future_t_ha": next(
                (ч["signed_conditional_delta_y"] for ч in майбутні.values()
                 if ч.get("signed_conditional_delta_y") is not None), None),
            "signed_future_by_origin": {
                о: ч.get("signed_conditional_delta_y")
                for о, ч in майбутні.items()},
            "contains_no_genotype_number": True,
            "why": "a rate summary carries only numbers the seeding-rate "
                   "component produced itself. A genotype observation is "
                   "neither a rate effect nor evidence that the rate "
                   "slice computes.",
        },
    }


# ── B · УМОВНИЙ МАЙБУТНІЙ ВАЛОВИЙ ПЛЮС ────────────────────────────────

ДІЯ = {Н.ГЕНОТИП: "action.select_hybrid", Н.ГУСТОТА: "action.adjust_seeding_rate"}


def майбутній(вибір, знак, контекст, складові=()):
    """Сценарій наступного сезону. Історичний недобір сюда не переписується."""
    обраний = вибір.get("selected")
    if обраний is None:
        # ПРИЧИНА МУСИТЬ НАЗИВАТИ ТЕ, ЧОГО СПРАВДІ БРАКУЄ. «Світової науки
        # не знайшлось» — неправда, коли насправді в журналі немає ні
        # гібрида, ні норми: тоді бракує ВХОДУ, а не дослідження. Тому
        # причини складових їдуть у сценарій як є, а головною стає
        # найконкретніша з них.
        причини = [с.get("numeric_value_or_typed_missing_reason")
                   for с in складові
                   if isinstance(с.get(
                       "numeric_value_or_typed_missing_reason"), str)]
        вхідні = [п for п in причини if п in (
            ГІБРИД_НЕ_ЗАПИСАНИЙ, НОРМА_НЕ_ЗАПИСАНА, ОДИНИЦЯ_НЕ_РОЗІБРАНА,
            СТОЯННЯ_ЗАМІСТЬ_НОРМИ)]
        головна = (вхідні[0] if вхідні else
                   причини[0] if причини else НАУКИ_НЕ_ВИЙШЛО)
        # ДІЯ МУСИТЬ НАЛЕЖАТИ ТІЙ СКЛАДОВІЙ, ЯКА САМЕ Й ЗАБЛОКОВАНА.
        #
        # Раніше заблокований сценарій завжди підписувався добором гібрида.
        # На справжніх даних це дало чотири поле-сезони, де перешкода —
        # НОРМА ВИСІВУ (нечитабельна або не записана), а дія в payload
        # стояла «добір гібрида». Власник розділив ці дії прямо: густота
        # належить `action.adjust_seeding_rate`. Тому дія виводиться з того,
        # чия причина стала головною, а не з фіксованого запасу.
        перешкоджає = next(
            (с.get("subtype") for с in складові
             if с.get("numeric_value_or_typed_missing_reason") == головна
             and с.get("subtype")), None)
        return КВ.сценарій(
            ДІЯ.get(перешкоджає, "action.select_hybrid"),
            базова_лінія={"recorded_hybrid": контекст["recorded_hybrid"],
                          "recorded_seeding_rate": контекст[
                              "seeding_rate_record"],
                          "crop": контекст["crop"]},
            альтернатива=None, дельта=None, статус=КВ.ЗАБЛОКОВАНО,
            застосовність="no applicable verified contrast for this crop, "
                          "this genotype record and this seeding record",
            доказ={"why_not": головна,
                   "component_reasons": причини,
                   "missing_input_rather_than_missing_research": bool(вхідні)},
            horizon=ГОРИЗОНТ,
            valuation_eligible=False,
            baseline_yield_available=знак.get("actual_yield_t_ha") is not None,
            fabricated_yield_baseline_used=False,
            blocked_reason=головна,
            is_d1_scenario=True, d1_component=None,
            blocking_component=перешкоджає,
            action_belongs_to_the_blocking_component=True,
            is_historical_yield_recovery=False,
            evidence_absence_is_not_a_zero_effect=True)
    if (обраний.get('subtype') == Н.ГУСТОТА
            and обраний.get('evidence_class') == ЛОКАЛЬНА_АСОЦІАЦІЯ):
        from . import норма_майбутнє as RF
        target = контекст.get('future_target') or {}
        reading = RF.evaluate(target, контекст, обраний.get('local_match') or {})
        return RF.as_scenario(reading, target)
    r = обраний["ratio_alternative_over_recorded"]
    факт = знак.get("actual_yield_t_ha")
    # ── ЗНАК МАЙБУТНЬОГО ПЕРЕЖИВАЄ РОЗРАХУНОК ────────────────────────
    #
    # Тут стояло `max(0.0, дельта)`. Це тихо стирало РЕАЛЬНИЙ мінус:
    # сценарій, у якому інша норма висіву дала б МЕНШЕ, виглядав як
    # нульова можливість, тобто як відсутність ризику. Для рішення
    # наступного сезону це найгірша з можливих підмін: саме мінус і є
    # те, що господарство мусить побачити перед тим, як змінювати норму.
    #
    # Тому дельта лишається ЗНАКОВОЮ, а валова можливість і можливий
    # спад стоять ОКРЕМИМИ числами: «плюс» ніколи не показує мінус, а
    # мінус ніколи не подається зеленим.
    знакова = Н.дельта_y(факт, r) if факт is not None else None
    знакова = None if знакова is None else round(знакова, 6)
    плюс = None if знакова is None else round(max(0.0, знакова), 6)
    спад = None if знакова is None else round(min(0.0, знакова), 6)
    дельта = плюс
    світове_обрано = обраний.get("evidence_class") == СВІТОВИЙ_ПЕРЕНОС
    перенос = обраний.get("transfer_match") or {}
    # Невизначеність ДЖЕРЕЛА належить лише джерельному числу. Якщо напрям
    # веде локальний контраст, інтервал чужого дослідження до нього не
    # приклеюється — у локального контрасту своя природа невизначеності.
    провенанс = перенос.get("provenance") if світове_обрано else None
    невизначеність = (провенанс or {}).get("uncertainty") or {}
    # ПІДПИС «МОДЕЛЬ» НАЛЕЖИТЬ ЛИШЕ ДЖЕРЕЛЬНІЙ МОДЕЛІ.
    #
    # Тут стояв `ПЕРЕНЕСЕНА_МОДЕЛЬ` на ВСІХ ненульових сценаріях — і тим
    # самим підписом виходило співвідношення врожаїв між полями самого
    # господарства (LOW `LOCAL_OBSERVATIONAL_ASSOCIATION`), за яким немає
    # ні джерельного трактування, ні умов, ні інтервалу. На справжніх
    # даних так підписались 16 прогнозних плюсів.
    #
    # Тепер підпис «перенесена модель» дає лише ДВА умови разом: обраний
    # клас — світовий перенос, і за ним стоїть провенанс джерела. Усе
    # інше — кількісна пошукова гіпотеза: число лишається, обіцянки немає.
    модельний_перенос = bool(світове_обрано and провенанс)
    статус = (КВ.ЗАБЛОКОВАНО if дельта is None else
              КВ.ПОРАХОВАНО_НУЛЬ if дельта == 0.0 else
              КВ.ПЕРЕНЕСЕНА_МОДЕЛЬ if модельний_перенос else
              КВ.ЛОКАЛЬНИЙ_СЦЕНАРІЙ)
    return КВ.сценарій(
        ДІЯ.get(обраний["subtype"], "action.select_hybrid"),
        базова_лінія={
            "scenario_baseline": "THE_RECORDED_CHOICE_OF_THIS_FIELD_SEASON",
            "crop": контекст["crop"],
            "recorded_hybrid": контекст["recorded_hybrid"],
            "recorded_seeding_rate": контекст["seeding_rate_record"],
            "baseline_yield_t_ha": факт,
            "water_regime": контекст["water_regime"],
            "critical_phase_water_deficit": контекст[
                "critical_phase_water_deficit"]},
        альтернатива={
            "component": обраний["subtype"],
            "alternative_is_a_treatment_class_not_a_prescription": True,
            "treatment_class": (перенос.get(
                "alternative_is_a_treatment_class") if світове_обрано else None)
            or "a comparable alternative within the same crop, as defined by "
               "the selected contrast",
            "no_target_rate_named": True,
            "no_named_hybrid_recommended": True,
            "ratio_alternative_over_recorded": r},
        дельта=дельта,
        одиниця="t/ha",
        застосовність="the genotype and the seeding rate are both decided "
                      "again next season for the same crop; this is a "
                      "conditional scenario under a comparable environment, "
                      "not a prescription",
        доказ={"evidence_class": обраний.get("evidence_class"),
               "local_match": обраний.get("local_match"),
               "transfer_match": провенанс,
               "source_interval_borrowed_for_a_local_contrast": False,
               "selection_rule": обраний.get("selected_by")},
        невизначеність={
            "type": невизначеність.get("type")
            or "LOCAL_OBSERVATIONAL_ASSOCIATION_NOT_A_TRIAL_INTERVAL",
            "low": невизначеність.get("low"),
            "central": невизначеність.get("central"),
            "high": невизначеність.get("high"),
            "note": невизначеність.get("note")
            or "the contrast rests on the farm's own unreplicated records; "
               "no interval is published and none is invented",
            "is_a_field_outcome_probability": False},
        ризик="a different genotype or a higher density carries its own "
              "establishment, lodging and seed-cost risk, and the gain is "
              "conditional on a comparable season",
        # Ризик сезону перестає бути реченням: поруч стоїть розподіл
        # опадів 1991-2020 у ТОМУ САМОМУ вікні місяців і частка минулих
        # сезонів, сухіших за той, у якому зміряно контраст.
        climatic_risk=контекст.get("forward_precipitation_risk"),
        climatic_risk_is_a_past_frequency_not_a_forecast=True,
        # ── ДВА ОКРЕМІ ЧИСЛА, А НЕ ОДНЕ ОБРІЗАНЕ ─────────────────────
        signed_conditional_delta_y=знакова,
        positive_prospective_gross_opportunity_t_ha=плюс,
        possible_negative_signed_downside_t_ha=спад,
        downside_is_not_a_past_loss=True,
        downside_must_not_be_shown_as_a_gain=True,
        a_negative_scenario_was_not_clipped_to_zero=True,
        scenario_direction=(
            "NOT_ESTABLISHED" if знакова is None else
            "ALTERNATIVE_WOULD_GIVE_MORE" if знакова > 1e-9 else
            "ALTERNATIVE_WOULD_GIVE_LESS" if знакова < -1e-9 else
            "NO_MATERIAL_DIFFERENCE"),
        # Діапазон — лише якщо ДЖЕРЕЛО його публікує. Чутливісний
        # інтервал не є ні довірчим інтервалом, ні ймовірністю.
        range_is_published_by_the_source=bool(
            невизначеність.get("low") is not None
            or невизначеність.get("high") is not None),
        a_sensitivity_interval_is_not_a_probability_or_ci=True,
        модель="%s · %s" % (ВЕРСІЯ, обраний.get("evidence_class")),
        статус=статус,
        рівень=КВ.РІВЕНЬ_ДІАГНОЗ,
        horizon=ГОРИЗОНТ,
        baseline_crop=контекст["crop"],
        baseline_season=знак.get("season"),
        baseline_yield_c_ha=None if факт is None else round(факт * 10.0, 4),
        is_d1_scenario=True,
        d1_component=обраний["subtype"],
        strength=обраний.get("strength"),
        overlaps=[dict(п) for п in ПЕРЕТИНИ],
        is_historical_yield_recovery=False,
        is_recovered_historical_shortfall=False,
        additive_with_other_scenarios=False,
        # ТОЧНА РІВНІСТЬ оцінюється нулем. Відʼємний контраст теж має
        # `дельта == 0` після відсікання позитивного потенціалу, але його
        # нуль НЕ є грошовою оцінкою ризику й не допускається до гривні.
        # МАЙБУТНЯ ГРИВНЯ — ЛИШЕ З ДЖЕРЕЛЬНОЇ МОДЕЛІ.
        #
        # Законний нуль при точній рівності і далі оцінюється нулем.
        # Але ненульова пошукова гіпотеза
        # НЕ множиться на ціну: інакше локальне співвідношення полів
        # виглядало б обіцяним прибутком наступного сезону.
        valuation_eligible=(дельта is not None
                            and знакова is not None and знакова >= 0.0
                            and (модельний_перенос or дельта == 0.0)),
        is_a_source_qualified_response_model=модельний_перенос,
        exploratory_local_association_not_a_response_model=(
            not модельний_перенос),
        promised_action_yield=False,
        future_uah_requires_a_source_qualified_model=True,
        baseline_yield_available=факт is not None,
        fabricated_yield_baseline_used=False,
        blocked_reason=(None if дельта is not None else
                        БЕЗ_БАЗИ_СЦЕНАРІЮ if факт is None
                        else НАУКИ_НЕ_ВИЙШЛО))


def _сигнал_старту_ріпаку(дані, ц, контекст, погода_сезону):
    """Погодний сигнал старту ріпаку й тригер `G9` · або названа межа."""
    базове = {"module_version": РС.ВЕРСІЯ,
              "establishment_risk_defensible": None,
              "creates_no_delta_y_and_no_money": True}
    if КНИГА.керована(ц["crop"]) != ПФ.РІПАК:
        return dict(базове, state="SIGNAL_IS_DECLARED_FOR_WINTER_RAPE_ONLY")
    добовий = getattr(дані.контекст, "добовий", None) or {}
    точка = ((погода_сезону or {}).get("метеоточка_id")
             or контекст.get("weather_point_id"))
    ряд = добовий.get(точка)
    if not ряд:
        return dict(базове, state="NO_DAILY_SERIES_FOR_THIS_WEATHER_POINT",
                    weather_point_id=точка)
    дата = контекст.get("recorded_sowing_date")
    if not дата:
        return dict(базове, state="NO_RECORDED_SOWING_DATE")
    ризик, журнал = РС.ризик_встановлення(ряд, дата)
    роки = sorted({р for р in range(1991, int(ц["season"]) + 1)})
    сигнал = РС.сигнал(ряд, ПФ.РІПАК, "RAPE_SOWING_DT04_LOCAL", роки,
                       дата_сівби=дата)
    return dict(
        базове,
        state=сигнал.get("state"),
        establishment_risk_defensible=ризик,
        establishment_risk_log=журнал,
        weather_point_id=точка,
        N_years=сигнал.get("N_years"),
        n_years_with_a_weather_opportunity=сигнал.get(
            "n_years_with_a_weather_opportunity"),
        relative_to_the_recorded_sowing_date=сигнал.get(
            "relative_to_the_recorded_sowing_date"),
        sensitivity_grid=сигнал.get("sensitivity_grid"),
        after_sowing_dry_and_heat=сигнал.get("after_sowing_dry_and_heat"),
        window_ranking=РС.рейтинг_вікон(ряд, роки, (
            "RAPE_SOWING_DT04_LOCAL", "RAPE_SOWING_DT03_ADVISORY",
            "RAPE_SOWING_DT02_ALLOWABLE")),
        main_display_is_a_processing_convention=True,
        this_signal_alone_does_not_activate_G9=True,
    )


def _поріг_весняного_дефіциту():
    """Поріг страти беремо з РЕЄСТРУ, а не дублюємо константою."""
    гр = Н.група_культури("Ріпак озимий")
    for м in (Н.експертні_моделі(гр, Н.ГУСТОТА) or ()):
        for с in ((м.get("expert_model") or {}).get("strata") or ()):
            межа = (с.get("condition") or {}).get("rape_spring_relative_rain")
            if isinstance(межа, dict) and межа.get("below") is not None:
                return float(межа["below"])
    return None


_ЧАСТОТА_КЕШ = {}


def _частота_весняного_дефіциту(ряд, поріг):
    """Скільки років бази були нижче порога · з кешем на метеоточку.

    Частота залежить лише від ряду й порога, а не від поле-сезону: без
    кешу вона перераховувалась для кожного з 569 поле-сезонів.
    """
    if поріг is None:
        return 0, 0
    ключ = (ПФ._відпечаток_ряду(ряд), float(поріг))
    якщо_є = _ЧАСТОТА_КЕШ.get(ключ)
    if якщо_є is not None:
        return якщо_є
    низьких = усіх = 0
    for р in range(ПФ.ВЕСНА_БАЗА[0], ПФ.ВЕСНА_БАЗА[1] + 1):
        д = ПФ.відносна_весна(ряд, р)
        if д.get("relative") is None:
            continue
        усіх += 1
        if float(д["relative"]) < поріг:
            низьких += 1
    _ЧАСТОТА_КЕШ[ключ] = (низьких, усіх)
    return низьких, усіх


def весняний_дефіцит_ріпаку(дані, ц, контекст, погода_сезону):
    """Весна ріпаку ДВОМА читаннями · результат і те, що було відоме.

    Roques & Berry 2016 розділяють відгук норми за СУВОРОЮ ВЕСНЯНОЮ
    засухою. Але весна врожайного року настає ПІСЛЯ сівби, тому одне
    число тут обслуговувати два питання не може:

        `actual_relative` — фактична весна. Законна опора РЕАЛІЗОВАНОГО
        читання: вона пояснює, що вийшло. Карати нею рішення на дату
        сівби заборонено прямо (`W15`, `D24`).

        `deficit_frequency` — частка років бази 1991-2020, у яких вікно
        було нижче порога. Це те, що НА ДАТУ СІВБИ справді відомо, і
        саме воно має право входити в оцінку рішення — як частота
        сценарію, а не як вибір однієї страти.
    """
    базове = {
        "module_version": ПФ.ВЕРСІЯ,
        "window_id": "RAPE_SPRING_MAR_APR",
        "source_doi": "10.1017/S0021859614001373",
        "actual_spring_is_outcome_weather_not_decision_weather": True,
        "must_not_penalise_the_sowing_decision": True,
    }
    if КНИГА.керована(ц["crop"]) != ПФ.РІПАК:
        return dict(базове, state="CROP_IS_NOT_WINTER_OILSEED_RAPE",
                    actual_relative=None, deficit_frequency=None)
    добовий = getattr(дані.контекст, "добовий", None) or {}
    точка = ((погода_сезону or {}).get("метеоточка_id")
             or (контекст or {}).get("weather_point_id"))
    ряд = добовий.get(точка)
    if not ряд:
        return dict(базове, state="NO_DAILY_SERIES_FOR_THIS_WEATHER_POINT",
                    weather_point_id=точка, actual_relative=None,
                    deficit_frequency=None,
                    why="добового ряду цієї метеоточки немає, і це "
                        "ВІДСУТНІСТЬ, а не нуль опадів")
    рік = ц.get("season")
    фактична = ПФ.відносна_весна(ряд, рік) if рік else {}
    поріг = _поріг_весняного_дефіциту()
    низьких, усіх = _частота_весняного_дефіциту(ряд, поріг)
    return dict(
        базове, state="RAPE_SPRING_READ",
        weather_point_id=точка,
        threshold=поріг,
        actual_relative=фактична.get("relative"),
        actual_state=фактична.get("state"),
        actual_precipitation_mm=фактична.get("precipitation_mm"),
        window_normal_mm=фактична.get("normal_mm"),
        deficit_frequency=(None if not усіх else round(низьких / усіх, 4)),
        deficit_years=низьких, base_years_complete=усіх,
        frequency_is_a_frequency_of_past_springs_not_a_forecast=True,
        why_two_readings=(
            "фактична весна пояснює РЕЗУЛЬТАТ; частота дефіциту — те, що "
            "було відоме НА ДАТУ СІВБИ. Підміняти друге першим означало б "
            "карати рішення за погоду, якої ніхто не міг знати"))


def _передсівний_клімат(дані, ц, контекст, погода_сезону):
    """Фазова кліматологія, доступна до сівби · по НАЗВАНИХ вікнах.

    Віддає по одному запису на кожне оголошене вікно культури. Жодне
    вікно не оголошується канонічним, і робочий період не обирається:
    `D23` відхилив автоматичну медіану всіх 30 років.
    """
    культура = ц["crop"]
    код = КНИГА.керована(культура)
    базове = {
        "module_version": ПФ.ВЕРСІЯ,
        "crop_is_governed_by_the_canonical_workbook": bool(код),
        "this_layer_is_what_was_knowable_before_sowing": True,
        "the_actual_season_weather_is_a_separate_layer": True,
        "why_separate": "W15 і D24 · погода рішення ≠ погода результату",
        "no_delta_y_and_no_money_here": True,
    }
    if not код:
        return dict(базове, state="CROP_HAS_NO_DECLARED_PHASE_WINDOWS",
                    why="фазові вікна оголошені лише для культур книги")
    добовий = getattr(дані.контекст, "добовий", None) or {}
    точка = ((погода_сезону or {}).get("метеоточка_id")
             or контекст.get("weather_point_id"))
    ряд = добовий.get(точка)
    if not ряд:
        return dict(базове, state="NO_DAILY_SERIES_FOR_THIS_WEATHER_POINT",
                    weather_point_id=точка,
                    why="добового ряду цієї метеоточки немає, і це "
                        "ВІДСУТНІСТЬ, а не нуль опадів")
    # Дата рішення — дата сівби, якщо вона записана. Інакше вікно не
    # можна відсікти по часу, і це сказано, а не домислено.
    запис = контекст.get("seeding_rate_record") or {}
    дата = (контекст.get("recorded_sowing_date")
            or запис.get("sowing_date")
            or (погода_сезону or {}).get("дата_посіву"))
    if not дата:
        return dict(базове, state="NO_RECORDED_SOWING_DATE_AS_DECISION_DATE",
                    weather_point_id=точка,
                    why="без записаної дати сівби не можна відділити те, що "
                        "було відоме до рішення, від того, що сталося потім")
    вікна = []
    for в in ПФ.вікна_культури(код):
        # W15 і D24 · весняне фазове вікно врожайного року закривається
        # ПІСЛЯ сівби, тому передсівною інформацією воно не є за
        # побудовою. Тримати його тут означало б дати рішенню знати те,
        # чого на дату сівби знати не можна.
        if в.get("window_is_a_spring_phase_window_not_a_sowing_window"):
            continue
        вікна.append(ПФ.передсівна_кліматологія(ряд, в["window_id"], дата))
    return dict(базове, state="PRE_SOWING_WINDOWS_READ",
                weather_point_id=точка, decision_date=str(дата)[:10],
                windows=вікна,
                no_window_is_declared_canonical=True,
                no_working_period_is_chosen=True,
                why_no_working_period="D23 · Власник відхилив автоматичну "
                                      "медіану всіх 30 років")


# ── ВХІД НАПРЯМУ ──────────────────────────────────────────────────────

def оцінити(ц, дані, знак=None):
    """Повний результат D1 на одній цілі. Жодного тихого нуля."""
    from app.core.напрями import екран_03 as Е3
    from app.core.напрями import гроші as ГР

    контекст = контекст_поля(ц, дані)
    # ── СЕРЕДОВИЩЕ ПОЛЯ · ОДИН раз на ціль ───────────────────────────
    #
    # Складається тут, а не в кожній складовій: інакше дві складові
    # описували б те саме поле двома списками осей і могли б розійтись.
    контекст["field_environment"] = СР.описати(
        дані, ц, режим=контекст.get("water_regime"))
    # ── РИЗИК МАЙБУТНЬОГО СЕЗОНУ · ЧАСТОТА 1991-2020 ─────────────────
    #
    # Історичний діагноз цього ряду НЕ торкається: він стоїть на
    # фактичній погоді свого сезону. Ряд відповідає на одне питання —
    # як часто на цій самій метеоточці сезон несе менше води за той, у
    # якому зміряно контраст. Нічого з цього не множиться на урожай.
    погода_сезону = дані.погода(ц["field"], ц["crop"], ц["season"])
    # ── ЕКСПЕРТНА СМУГА ГОСПОДАРСТВА · ОКРЕМА КАТЕГОРІЯ ПРОВЕНАНСУ ───
    #
    # Це НЕ наукова бібліотека й НЕ відгук: порівняння записаної норми з
    # названою робочою смугою, без тонн, гривень і відсотків. Стоїть
    # поруч із джерельною відповіддю, щоб було видно, де вони згодні.
    розбір_норми = контекст.get("seeding_rate_record") or {}
    контекст["farm_expert_band"] = СР.експертна_смуга(
        ц["crop"], контекст["field_environment"],
        розбір_норми.get("value"), розбір_норми.get("unit_class"),
        # ГОСПОДАРСТВО ОБОВ'ЯЗКОВЕ. Без нього смуга одного господарства
        # поїхала б до іншого лише за збігом культури.
        farm=getattr(дані, "farm", None) or getattr(
            дані.контекст, "farm_id", None))
    контекст["forward_precipitation_risk"] = СР.ризик_опадів(
        getattr(дані.контекст, "ряд_30", None),
        (погода_сезону or {}).get("метеоточка_id")
        or контекст.get("weather_point_id"),
        погода_сезону)
    # ── ПЕРЕДСІВНА ФАЗОВА КЛІМАТОЛОГІЯ · `W01`–`W15`, `D20`–`D24` ────
    #
    # Те, що можна було знати НА ДАТУ РІШЕННЯ. Стоїть окремо від
    # фактичної погоди сезону: `W15` і `D24` забороняють карати за дощ,
    # якого на дату сівби ніхто не міг знати, тому ці два шари не
    # зливаються й не замінюють один одного.
    контекст["pre_sowing_phase_climate"] = _передсівний_клімат(
        дані, ц, контекст, погода_сезону)
    # ТРИГЕР `G9` ІЗ ФАКТІВ · поправка переставала бути мертвим кодом.
    #
    # `establishment_risk_defensible` читалося шаром поправок, але
    # контекст його НІКОЛИ не заповнював, тому `G9` спрацьовувала лише
    # там, де тест ставив прапорець рукою. Тепер він рахується з вікна
    # сходів за `W11` — і лишається `None`, коли правило порога не дає.
    контекст["rape_start_signal"] = _сигнал_старту_ріпаку(
        дані, ц, контекст, погода_сезону)
    контекст["establishment_risk_defensible"] = (
        (контекст["rape_start_signal"] or {}).get(
            "establishment_risk_defensible"))
    # ОДИН ЗНАК НА ВЕСЬ ПОЛЕ-СЕЗОН.
    #
    # Раніше тут стояв власний виклик `знакове_відхилення` з голого рядка
    # артефакту: без запасу Y0 і без класу прийнятого еталона. Через це D1
    # і екран могли бачити різні числа на тій самій цілі, а орієнтовна
    # гривня D1 не знала, що канонічні ворота закриті попереднім еталоном.
    # Тепер знак приходить входом від того, хто його вже порахував; якщо
    # виклик прямий (перевірка, інструмент), беремо ТУ САМУ нормалізацію,
    # а не колишню часткову.
    знак = dict(знак if знак is not None else Е3.знак_цілі(ц, дані),
                season=ц["season"])

    локальний_ген = локальний_генотип(ц, контекст)
    ген = складова(Н.ГЕНОТИП, локальний_ген,
                   світовий(Н.ГЕНОТИП, контекст), контекст)
    норма = складова(Н.ГУСТОТА, локальна_норма(ц, контекст),
                     світовий(Н.ГУСТОТА, контекст), контекст)
    # Названий гібрид без ознак і без винтажу: клас-рівневу можливість
    # НЕ видаємо за дефект саме цього гібрида.
    if контекст["recorded_hybrid"] and ген["status"] == НЕ_ОЦІНЕНО_СКЛАДОВА:
        primary_traits = bool((контекст.get("genotype_characteristics") or {}).get("primary_source_read"))
        ген["named_genotype_has_no_traits_or_vintage"] = not primary_traits
        ген["class_level_opportunity_is_not_a_defect_of_this_hybrid"] = True
        ген["traits_were_not_inferred_from_the_crop_name"] = True
        # ДВІ РІЗНІ ПРИЧИНИ, ЯКІ НЕ ЗЛИВАЮТЬСЯ В ОДНУ. «Локальних плечей
        # не вийшло» і «у названого гібрида немає ні ознак, ні винтажу» —
        # це різні перешкоди, і друга лишається названою завжди, бо саме
        # вона закриває світовий перенос генотипу.
        ген["genotype_catalogue_status"] = ОЗНАК_ГІБРИДА_НЕМА
        if ген.get("reason") == НАУКИ_НЕ_ВИЙШЛО:
            ген["reason"] = ОЗНАК_ГІБРИДА_НЕМА

    # This numeric descriptive comparison survives sparse/non-identifiable
    # causal rate cohorts. A signed peer difference is NOT booked as
    # seeding-rate loss; the numeric intervention response stays separate.
    патерн = ПН.порівняти(
        контекст, ц["season"], знак.get("actual_yield_t_ha"),
        _число_норми, Н.реєстр().get("records"))
    норма["peer_yield_comparison"] = патерн

    вибір = вибрати_напрям([ген, норма])
    icт = історичний(вибір, знак)
    сцен = майбутній(вибір, знак, контекст, (ген, норма))

    ворота = дані.ворота_ціни(ц["crop"])
    icт = ГР.оцінити_діагностичний_внесок(icт, ворота)
    # ЗНАКОВИЙ КОНТРАСТ ПРАКТИКИ · ОКРЕМЕ ЧИСЛО, ТА САМА ЦІНА.
    #
    # Кандидат-втрата Y4 вище лишається незмінним. Це — інше питання й
    # інша семантика, і вона ніколи не додається ні до канонічного
    # конверта, ні до орієнтовного масштабу, ні до майбутнього сценарію.
    практика = ГР.оцінити_контраст_практики(
        контраст_практики(вибір, знак, контекст), ворота)
    # Розріджена 2×2 саме для НОРМИ ВИСІВУ · решта напрямів без змін.
    # ── ЕКСПЕРТНИЙ ВІДГУК НОРМИ ──────────────────────────────────────
    #
    # Власник уточнив 2026-10-11: експертна крива живе у ЗОВНІШНЬОМУ
    # походженні цієї самої 2×2, а не окремою поверхнею збоку. Тому вона
    # рахується ДО матриці й передається в неї; окрема поверхня
    # лишається як ПРОВЕНАНС і аудит, а числа читач бачить у клітинах.
    контекст["owner_matrix_v2"] = НК.build(ц, дані, контекст)
    from . import норма_майбутнє as RF, генотип_гроші as GM
    контекст['future_target'] = dict(ц)
    майбутня_норма = RF.evaluate(ц, контекст, майбутнє_власне_порівняння_норми(ц, контекст))
    майбутній_ген = ГМ.evaluate(ц, контекст, майбутнє_власне_порівняння(ц, контекст))
    # The generic route must read the approved future assessment as well.
    # Keep a separate rate scenario when present; never let it hide genotype.
    сценарій_генотипу = ГМ.as_scenario(
        майбутній_ген, ц, climatic_risk=контекст.get("forward_precipitation_risk"))
    if (сцен.get("d1_component") != Н.ГУСТОТА
            and сцен.get("blocking_component") != Н.ГУСТОТА):
        сцен = сценарій_генотипу
    майбутні_сценарії = [сцен] if сцен is сценарій_генотипу else [сцен, сценарій_генотипу]
    if сцен.get('d1_component') == Н.ГУСТОТА and сцен.get('exploratory_local_association_not_a_response_model'):
        сцен = RF.as_scenario(майбутня_норма, ц)
        майбутні_сценарії = [сцен, сценарій_генотипу]
    elif майбутня_норма['state'] == RF.ESTIMATED:
        майбутні_сценарії.append(RF.as_scenario(майбутня_норма, ц))
    maturity = МС.for_field(
        ц, дані, контекст, локальний_ген.get("status") == ОЦІНЕНО_ЧИСЛОМ,
        internal_future_eligible=майбутній_ген["state"] == ГМ.ESTIMATED)
    експертний = НВ.оцінити(ц["crop"], контекст,
                            контекст.get("seeding_rate_record"), знак, ворота,
                            недобір_y4=знак.get("shortfall_t_ha"))
    # ── СЦЕНАРНЕ ЧИСЛО · ОКРЕМИЙ КАНАЛ, НЕ ПІДМІНА ФАКТУ ─────────────
    #
    # Координатор #6114777182: поле мусить говорити цифрами там, де це
    # агрономічно обґрунтовано. Там, де журнал не несе норми, або де
    # придатні рядки книги — точки, які вона сама зве «не межею»,
    # фактичного числа немає й бути не може. Сценарій стоїть ОКРЕМО:
    # він не входить у факт, у P2 і в канонічну гривню, і кожне його
    # число підписане як сценарій.
    сценарне = {
        "rate": СЧ.норма(ц["crop"], контекст, знак, ворота,
                         контекст.get("seeding_rate_record")),
        "genotype": СЧ.генотип(ц["crop"], контекст),
        "scenario_is_a_separate_channel_not_a_substitute_for_the_fact": True,
        "never_counted_as_recorded_history": True,
    }
    матриця = дві_на_дві(норма, знак, контекст, ворота, практика, сцен,
                         експертний=експертний, internal_future=майбутня_норма)
    генотипна_матриця = GM.attach(_генотипна_матриця(
        сценарне, локальний_ген, світовий(Н.ГЕНОТИП, контекст), контекст, знак,
        maturity=maturity, internal_future=майбутній_ген), ворота, ц['crop'])
    польовий_генотип = ГП.build(ц['crop'], контекст, експертний, maturity)
    from . import генотип_умовний as GU
    умовний_генотип = GU.evaluate(ц, дані, контекст, експертний, знак.get('actual_yield_t_ha'))
    if умовний_генотип is not None:
        польовий_генотип['approved_conditional_scenario'] = умовний_генотип
    for horizon in ('past', 'future'):
        генотипна_матриця[horizon][ЗОВНІШНІЙ]['production_assessment'] = польовий_генотип[horizon]
    пара_норми = НП.build(експертний, знак.get('actual_yield_t_ha'),
                          контекст.get('rate_pair_request'))
    for key in ('conditional_money_valuation', 'money_withheld_because',
                'strict_money_withheld_because', 'strict_money_and_conditional_money_are_separate'):
        сценарій_генотипу[key] = генотипна_матриця['future'][ВНУТРІШНІЙ][key]

    return {
        "d1_model_version": ВЕРСІЯ,
        "product_scope": {
            "version": "D1_RATE_RELEASE_DEC_049",
            "decision": "DEC-049",
            "label": "Норма висіву",
            "active_components": ["SEEDING_DENSITY"],
            "deferred_components": ["GENOTYPE", "MATURITY", "GENOTYPE_X_DENSITY"],
            "preserved_results_are_not_release_completion_claims": True,
        },
        "evidence_version": Н.реєстр().get("model_version"),
        "evidence_registry_schema": Н.реєстр().get("schema"),
        "calculation_scope": "FIELD_CROP_SEASON",
        "agronomic_context": _контекст_для_payload(контекст),
        "source_layers_present": шари_даних(контекст),
        "direction_is_partial": any(
            с["status"] == НЕ_ОЦІНЕНО_СКЛАДОВА for с in (ген, норма)) and any(
            с["status"] != НЕ_ОЦІНЕНО_СКЛАДОВА for с in (ген, норма)),
        "a_computed_component_survives_a_missing_sibling": True,
        "mandatory_complete_field_profile_required": False,
        "components": {"gene": ген, "rate": норма},
        "numeric_scenario": сценарне,
        "rate_yield_pattern": патерн,
        "direction_level_selection": вибір,
        # Знак, на якому СТОЇТЬ цей напрям. Він тут не для краси: читач
        # (і сторожа) мусить бачити, що напрям і екран стоять на одному.
        "signed_yield": знак,
        "historical_diagnostic": icт,
        "signed_practice_contrast": практика,
        "rate_bipolar_2x2": матриця,
        # ── 2×2 СКЛАДОВОЇ ГЕНОТИПУ · ЧОТИРИ НЕЗАЛЕЖНІ ЧИТАННЯ ────────
        #
        # Матриця норми була єдиною, і складова генотипу просто не мала
        # полюсів та походжень. Читач бачив ТИШУ там, де мусив бачити
        # ПРИЧИНУ: приймання вимагає двох полюсів × двох походжень для
        # ОБОХ складових.
        #
        # Кожна клітина стоїть на ВЛАСНОМУ читанні з власним часом,
        # парою A/B, базисом, контекстом і методом. Число між полюсами й
        # походженнями не копіюється; порожнє нулем не стає; клітини ні
        # з чим не складаються. Матриця читає СПРАВЖНІЙ локальний
        # контраст і СПРАВЖНІЙ стан обох моделей — нічого про це
        # господарство тут не зашито.
        "genotype_bipolar_2x2": генотипна_матриця,
        "genotype_field_application": польовий_генотип,
        "rate_comparison": пара_норми,
        "internal_rate_future": майбутня_норма,
        "maize_maturity": maturity,
        # Поверхня провенансу: припущення, якорі, межі переносу. Числа
        # читач бачить у КЛІТИНАХ 2×2, і це та сама відповідь.
        "rate_expert_response": експертний,
        # ── ПЕРЕДСІВНА ФАЗОВА КЛІМАТОЛОГІЯ · ПОРУЧ ІЗ ПРИСУДОМ ───────
        #
        # Стоїть у складових, а не лише в контексті: саме тут її читає
        # екран, і саме тут вона мусить бути видимою поряд із присудом
        # про норму. Фактична погода сезону лишається окремим шаром —
        # `W15` і `D24` не дозволяють їм зливатись.
        "pre_sowing_phase_climate": контекст.get("pre_sowing_phase_climate"),
        "the_pre_sowing_layer_is_not_the_actual_season_weather": True,
        # ── ПОГОДНИЙ СИГНАЛ СТАРТУ РІПАКУ · ПОРУЧ, НЕ ЗАМІСТЬ ────────
        #
        # Стоїть у складових із тієї ж причини: шар, який живе лише в
        # контексті, екран не бачить, а значить його ніхто не читає.
        # Сигнал не закриває пелюстку «Сівба» й не створює її гривні.
        "rape_start_signal": контекст.get("rape_start_signal"),
        "the_start_signal_does_not_close_the_sowing_petal": True,
        "the_expert_response_fills_the_external_origin_of_the_2x2": True,
        "the_expert_response_never_fills_the_internal_origin": True,
        "the_expert_response_is_never_summed_with_any_other_stream": True,
        "future_opportunity": сцен,
        "future_scenarios": майбутні_сценарії,
        "overlaps": [dict(п) for п in ПЕРЕТИНИ],
        "historical_and_forward_streams_are_separate": True,
        "components_were_summed": False,
        "creates_a_new_farm_total": False,
        "country_or_region_decided_anything": False,
        "runtime_network_access": False,
    }


def _контекст_для_payload(контекст):
    """Контекст без сирої таблиці ровесників: payload — не копія бази."""
    вихід = {к: в for к, в in контекст.items()
             if к not in ("peers", "own_record")}
    вихід["peer_records_same_crop"] = контекст["peer_records_same_crop"]
    return вихід


def специфікація():
    return {
        "version": ВЕРСІЯ,
        "evidence_classes_in_selection_order": list(ПОРЯДОК_КЛАСІВ),
        "declared_subtype_preference": list(ОГОЛОШЕНА_ПЕРЕВАГА),
        "selection_by_largest_money": False,
        "components": [Н.ГЕНОТИП, Н.ГУСТОТА],
        "component_effects_are_summed": False,
        "joint_genotype_density_model_available": False,
        "historical_candidate_is_bounded_by_the_y4_shortfall": True,
        "historical_candidate_is_a_p2_booking": False,
        "historical_candidate_reduces_p2_unattributed": False,
        "forward_scenario_is_capped_by_the_historical_gap": False,
        "forward_scenario_is_recovered_historical_shortfall": False,
        "second_attainable_reference_created": False,
        "second_price_authority_created": False,
        "unknown_hybrid_produces_a_genotype_effect": False,
        "unknown_is_replaced_by_zero": False,
        "seed_count_converted_to_plant_stand": False,
        "emergence_fraction_assumed": False,
        "target_seeding_rate_named": False,
        "named_hybrid_recommended": False,
        "minimum_local_practice_records": МІНІМУМ_ПРАКТИКИ,
        # ── ADDENDUM · ЧАСТКОВІ ДАНІ ───────────────────────────────
        "availability_states": [НАЯВНО, ВІДСУТНЬО, НЕПРИДАТНО],
        "component_schema_invariant": [
            "availability", "availability_detail", "origin",
            "temporal_validity", "local_coverage", "eligible_evidence_ids",
            "evidence_strength", "applicability", "fallback_explanation",
            "numeric_value_or_typed_missing_reason"],
        "mandatory_complete_field_profile_required": False,
        "minimum_data_completeness_percentage_required": False,
        "a_computed_component_survives_a_missing_sibling": True,
        "direction_may_be_partial": True,
        "genotype_identity_inferred_from_yield": False,
        "seeding_rate_inferred_from_yield": False,
        "external_transfer_is_reported_as_a_measured_local_result": False,
        "scenario_horizon": ГОРИЗОНТ,
        "overlap_markers": [п["direction_key"] for п in ПЕРЕТИНИ],
        "component_reasons": sorted({
            ГІБРИД_НЕ_ЗАПИСАНИЙ, ОЗНАК_ГІБРИДА_НЕМА, НОРМА_НЕ_ЗАПИСАНА,
            ОДИНИЦЯ_НОРМИ_НЕВІДОМА, ОДИНИЦЯ_НЕ_РОЗІБРАНА, ПЛЕЧЕЙ_НЕ_ВИЙШЛО,
            НАУКИ_НЕ_ВИЙШЛО, СТОЯННЯ_НЕ_ЗАПИСАНЕ, СТОЯННЯ_ЗАМІСТЬ_НОРМИ,
            БЕЗ_БАЗИ_СЦЕНАРІЮ}),
        "fabricated_yield_baseline_used": False,
        "forward_scenario_requires_a_justified_baseline": True,
    }
