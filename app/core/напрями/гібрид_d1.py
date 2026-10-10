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
from app.core.напрями import (БЕЗ_ВХОДУ, БЕЗ_МОДЕЛІ, КОНТРАСТ_НЕ_ПРИЧИННИЙ,
                              НЕМАЄ_ЕТАЛОНА)

ВЕРСІЯ = "screen03-d1-hybrid-and-seeding-rate/1.0.0"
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

МАРКЕРИ_ПОЛИВУ = ("полив", "ірига", "iriga", "irrig", "фертига", "fertiga")


def водний_режим(журнал, ознаки):
    """Режим зволоження З ЗАПИСІВ. Відсутність запису названа в самій назві."""
    for ключ, значення in (журнал or {}).items():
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


def контекст_поля(ц, дані):
    """Усе, за чим світова бібліотека вирішує придатність. Без країни."""
    журнал = дані.операція(ц["field"], ц["season"]) or {}
    ознаки = дані.ознаки(ц["field"]) or {}
    гібрид = (журнал.get("гібрид") or "").strip() or None
    норма = сирий_запис_норми(журнал)
    погода_сезону = дані.погода(ц["field"], ц["crop"], ц["season"]) or {}
    свої, інші = _ровесники(ц, дані)
    практика = місцева_практика(норма, інші, ц["season"])
    розбір = Н.одиниця_норми(норма)
    стояння = журнал.get("фактична_густота") or журнал.get("рослин_га")
    return {
        "crop": ц["crop"],
        "crop_group": Н.група_культури(ц["crop"]),
        "weather_point_id": (погода_сезону.get("метеоточка_id")
                         or (дані.реєстр.get(ц["field"]) or {}).get("метеоточка_id")),
        "water_regime": водний_режим(журнал, ознаки),
        "water_regime_assumption": (
            "No explicit irrigation status recorded: not automatically "
            "classified as RAINFED on a different farm."
            if водний_режим(журнал, ознаки) == Н.РЕЖИМ_НЕ_ЗАПИСАНИЙ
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
        "critical_phase_water_deficit": дефіцит_критичної_фази(
            дані.оцінки_p1(ц)),
        "soil_texture_class": ознаки.get("USDA_texture"),
        "nitrogen_kg_ha": _число(журнал.get("N_кг_га")),
        "recorded_hybrid": гібрид,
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
    if not гібрид:
        return {"status": НЕ_ОЦІНЕНО_СКЛАДОВА, "why": ГІБРИД_НЕ_ЗАПИСАНИЙ}
    текстура = контекст["soil_texture_class"]
    того_сезону = погодні_аналоги(контекст, [
        р for р in контекст["peers"]
        if р["season"] == ц["season"] and р["hybrid"]])
    своє = [р for р in того_сезону if р["hybrid"] == гібрид]
    чуже = [р for р in того_сезону if р["hybrid"] != гібрид]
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
        "status": ОЦІНЕНО_ЧИСЛОМ if r else НЕ_ОЦІНЕНО_СКЛАДОВА,
        "evidence_class": клас,
        "strength": сила,
        "ratio_alternative_over_recorded": round(r, 6) if r else None,
        "recorded_arm_mean_c_ha": round(своя_сер, 4),
        "alternative_arm_mean_c_ha": round(чужа_сер, 4),
        "recorded_arm_fields": len(своє),
        "alternative_arm_fields": len(чуже),
        "alternative_hybrids_pooled": sorted({р["hybrid"] for р in чуже}),
        "alternative_arm_is_pooled_not_cherry_picked": True,
        "season_is_shared_so_weather_is_controlled": False,
        "compared_peer_weather_point_ids": sorted({
            p.get("weather_point_id") for p in того_сезону
            if p.get("weather_point_id")}),
        "weather_point_match_is_not_a_full_phase_weather_control": True,
        "leave_target_field_out": True,
        "soil_texture_comparable": bool(текстура) and текстури == {текстура},
        "weather_point_comparable": погодна_опора,
        "declared_total_n_rate_comparable": азот_опора,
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


# ── ЛОКАЛЬНИЙ КОНТРАСТ НОРМИ ВИСІВУ ────────────────────────────────────

def локальна_норма(ц, контекст):
    """Два плеча власних записів: вище медіани практики й на ній або нижче."""
    практика = контекст["local_practice"]
    клас_одиниці = контекст["seeding_rate_unit_class"]
    if контекст["seeding_rate_value"] is None:
        return {"status": НЕ_ОЦІНЕНО_СКЛАДОВА,
                "why": практика.get("why") or НОРМА_НЕ_ЗАПИСАНА}
    if практика["rank"] == Н.ПРАКТИКА_НЕ_ВСТАНОВЛЕНА:
        return {"status": НЕ_ОЦІНЕНО_СКЛАДОВА, "why": ПЛЕЧЕЙ_НЕ_ВИЙШЛО,
                "local_practice": практика}
    медіана = практика["local_practice_median"]
    того_сезону = погодні_аналоги(контекст, [
        р for р in контекст["peers"] if р["season"] == ц["season"]])
    за_класом = Н.порівнянні_норми(
        [(р["field"], р["rate_raw"]) for р in того_сезону])
    свої_класу = {ід: ш for ід, _, ш in (за_класом.get(клас_одиниці) or ())}
    урожаї = {р["field"]: р["yield_c_ha"] for р in того_сезону}
    низьке = [урожаї[ід] for ід, ш in свої_класу.items()
              if ш <= медіана and ід in урожаї]
    високе = [урожаї[ід] for ід, ш in свої_класу.items()
              if ш > медіана and ід in урожаї]
    if len(низьке) < 2 or len(високе) < 2:
        return {"status": НЕ_ОЦІНЕНО_СКЛАДОВА, "why": ПЛЕЧЕЙ_НЕ_ВИЙШЛО,
                "at_or_below_median_fields": len(низьке),
                "above_median_fields": len(високе),
                "what_would_be_needed": "at least two OTHER fields on each "
                                        "side of the farm's own practice "
                                        "median, same crop, same season, "
                                        "same recorded unit"}
    низька_сер, висока_сер = st.mean(низьке), st.mean(високе)
    записане_нижче = практика["rank"] == Н.НА_ПРАКТИЦІ_АБО_НИЖЧЕ
    своя = низька_сер if записане_нижче else висока_сер
    чужа = висока_сер if записане_нижче else низька_сер
    r = (чужа / своя) if своя else None
    return {
        "status": ОЦІНЕНО_ЧИСЛОМ if r else НЕ_ОЦІНЕНО_СКЛАДОВА,
        "evidence_class": ЛОКАЛЬНА_АСОЦІАЦІЯ,
        "strength": E.EvidenceStrength.LOW,
        "ratio_alternative_over_recorded": round(r, 6) if r else None,
        "recorded_side": ("AT_OR_BELOW_OWN_PRACTICE_MEDIAN" if записане_нижче
                          else "ABOVE_OWN_PRACTICE_MEDIAN"),
        "at_or_below_median_mean_c_ha": round(низька_сер, 4),
        "above_median_mean_c_ha": round(висока_сер, 4),
        "at_or_below_median_fields": len(низьке),
        "above_median_fields": len(високе),
        "unit_class": клас_одиниці,
        "unit_is_unqualified": клас_одиниці == Н.БЕЗ_ОДИНИЦІ,
        "unqualified_unit_reason": (ОДИНИЦЯ_НОРМИ_НЕВІДОМА
                                    if клас_одиниці == Н.БЕЗ_ОДИНИЦІ
                                    else None),
        "local_practice_median": медіана,
        "leave_target_field_out": True,
        "season_is_shared_so_weather_is_controlled": False,
        "compared_peer_weather_point_ids": sorted({
            p.get("weather_point_id") for p in того_сезону
            if p.get("weather_point_id")}),
        "weather_point_match_is_not_a_full_phase_weather_control": True,
        "is_causal_identification": False,
        "confounded_by": ["field quality",
                          "the seeding rate is chosen IN RESPONSE to the "
                          "field, so rate and field quality are not "
                          "independent",
                          "nutrition applied", "sowing date"],
        "shares_observations_with_the_attainable_reference": True,
        "seed_count_is_not_a_plant_stand": True,
        "established_plant_population_status": (
            "RECORDED" if контекст["established_plant_population_per_ha"]
            else СТОЯННЯ_НЕ_ЗАПИСАНЕ),
        "origin_type": E.OriginType.LOCAL_ASSOCIATION,
        "subtype": Н.ГУСТОТА,
    }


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
    if not кандидати:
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
    придатні = [с for с in складові
                if с.get("status") in (ОЦІНЕНО_ЧИСЛОМ, ЗАПИСАНЕ_КРАЩЕ,
                                       БЕЗ_МАТЕРІАЛЬНОГО_ЕФЕКТУ)
                and с.get("ratio_alternative_over_recorded") is not None]
    спільне = {
        "components_estimated": [с["subtype"] for с in придатні],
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
        return КВ.сценарій(
            "action.select_hybrid",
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
            is_historical_yield_recovery=False,
            evidence_absence_is_not_a_zero_effect=True)
    r = обраний["ratio_alternative_over_recorded"]
    факт = знак.get("actual_yield_t_ha")
    дельта = Н.дельта_y(факт, r) if факт is not None else None
    дельта = None if дельта is None else round(max(0.0, дельта), 6)
    світове_обрано = обраний.get("evidence_class") == СВІТОВИЙ_ПЕРЕНОС
    перенос = обраний.get("transfer_match") or {}
    # Невизначеність ДЖЕРЕЛА належить лише джерельному числу. Якщо напрям
    # веде локальний контраст, інтервал чужого дослідження до нього не
    # приклеюється — у локального контрасту своя природа невизначеності.
    провенанс = перенос.get("provenance") if світове_обрано else None
    невизначеність = (провенанс or {}).get("uncertainty") or {}
    статус = (КВ.ЗАБЛОКОВАНО if дельта is None else
              КВ.ПОРАХОВАНО_НУЛЬ if дельта == 0.0 else КВ.ПЕРЕНЕСЕНА_МОДЕЛЬ)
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
        # ЗАКОННИЙ НУЛЬ ОЦІНЮЄТЬСЯ ЯК НУЛЬ, А НЕ БЛОКУЄТЬСЯ. «Цей контраст
        # не дає приросту» — повноцінна відповідь, і 0,00 грн/га говорить
        # саме це; заблокованим лишається тільки невідоме.
        valuation_eligible=дельта is not None,
        baseline_yield_available=факт is not None,
        fabricated_yield_baseline_used=False,
        blocked_reason=(None if дельта is not None else
                        БЕЗ_БАЗИ_СЦЕНАРІЮ if факт is None
                        else НАУКИ_НЕ_ВИЙШЛО))


# ── ВХІД НАПРЯМУ ──────────────────────────────────────────────────────

def оцінити(ц, дані):
    """Повний результат D1 на одній цілі. Жодного тихого нуля."""
    from app.core.напрями import екран_03 as Е3
    from app.core.напрями import гроші as ГР

    контекст = контекст_поля(ц, дані)
    знак = dict(Е3.знакове_відхилення(дані.еталон(ц)), season=ц["season"])

    ген = складова(Н.ГЕНОТИП, локальний_генотип(ц, контекст),
                   світовий(Н.ГЕНОТИП, контекст), контекст)
    норма = складова(Н.ГУСТОТА, локальна_норма(ц, контекст),
                     світовий(Н.ГУСТОТА, контекст), контекст)
    # Названий гібрид без ознак і без винтажу: клас-рівневу можливість
    # НЕ видаємо за дефект саме цього гібрида.
    if контекст["recorded_hybrid"] and ген["status"] == НЕ_ОЦІНЕНО_СКЛАДОВА:
        ген["named_genotype_has_no_traits_or_vintage"] = True
        ген["class_level_opportunity_is_not_a_defect_of_this_hybrid"] = True
        ген["traits_were_not_inferred_from_the_crop_name"] = True
        # ДВІ РІЗНІ ПРИЧИНИ, ЯКІ НЕ ЗЛИВАЮТЬСЯ В ОДНУ. «Локальних плечей
        # не вийшло» і «у названого гібрида немає ні ознак, ні винтажу» —
        # це різні перешкоди, і друга лишається названою завжди, бо саме
        # вона закриває світовий перенос генотипу.
        ген["genotype_catalogue_status"] = ОЗНАК_ГІБРИДА_НЕМА
        if ген.get("reason") == НАУКИ_НЕ_ВИЙШЛО:
            ген["reason"] = ОЗНАК_ГІБРИДА_НЕМА

    вибір = вибрати_напрям([ген, норма])
    icт = історичний(вибір, знак)
    сцен = майбутній(вибір, знак, контекст, (ген, норма))

    ворота = дані.ворота_ціни(ц["crop"])
    icт = ГР.оцінити_діагностичний_внесок(icт, ворота)
    return {
        "d1_model_version": ВЕРСІЯ,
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
        "direction_level_selection": вибір,
        "historical_diagnostic": icт,
        "future_opportunity": сцен,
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
