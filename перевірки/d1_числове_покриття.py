# -*- coding: utf-8 -*-
"""Числове покриття D1 на СПРАВЖНІХ 133 полях · із чесним знаменником.

ЧОМУ ЦЕЙ ФАЙЛ ІСНУЄ. Зелений CI і порожні грошові картки — не
завершений продукт. Координатор #6114777182 вимагає назвати, на скількох
саме полях D1 дає число, якого саме класу це число і чому його немає там,
де немає. Ця сторожа рахує саме це й НЕ має права змішати три різні речі:

    ФАКТ         · число з записів господарства, придатне до P2;
    СЦЕНАРІЙ     · умовне число моделі, підписане й НЕ факт;
    ГРОШІ        · канонічна гривня проти сценарної гривні.

Жоден із трьох потоків не додається до іншого, і жоден не підміняє
іншого в знаменнику.

ПРИВАТНІСТЬ. У `stdout` виходять ЛИШЕ агрегати й масковані номери полів
за порядком у реєстрі. Детальний машинний результат по полях пишеться у
ПРИВАТНИЙ корінь (`робота/`), який під `.gitignore` і з репозиторію не
виїжджає. Справжніх кодів полів тут не друкується ніде.

Запуск:
    python -X utf8 перевірки/d1_числове_покриття.py --private-root робота
    python -X utf8 перевірки/d1_числове_покриття.py --private-root робота \\
        --вимагати-джерело
"""
import argparse
import collections
import importlib.util
import json
import pathlib
import sys

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
if str(КОРІНЬ) not in sys.path:
    sys.path.insert(0, str(КОРІНЬ))

from app.core.напрями import сценарне_число as СЧ   # noqa: E402

ВЕРСІЯ = "d1-numeric-coverage/1.0.0"

# Куди ляже приватний машинний результат. Під приватним коренем, тому
# під `.gitignore`: у Git не потрапляє ні рядок.
ПРИВАТНА_ТЕКА = ("_АІК_звіт", "d1_числове_покриття")
ПРИВАТНИЙ_ФАЙЛ = "d1_числове_покриття.jsonl"

провали = []


def каже(умова, що, деталь=""):
    print(("  ok   " if умова else "  ПРОВАЛ ") + що
          + (("\n         " + str(деталь)) if деталь and not умова else ""))
    if not умова:
        провали.append(що)


def _прогін():
    шлях = pathlib.Path(__file__).with_name("напрями_екрана_03.py")
    spec = importlib.util.spec_from_file_location("ff_coverage", шлях)
    модуль = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(модуль)
    return модуль


def _d1(сезон):
    напрями = сезон.get("directions")
    if isinstance(напрями, list):
        for н in напрями:
            if н.get("direction_key") == "hybrid":
                return н
        return {}
    return (напрями or {}).get("hybrid", {})


def _сценарії(d1):
    """Лише підписані сценарні рядки цього шару, за складовою."""
    зі = {}
    for сц in (d1.get("conditional_scenarios") or ()):
        if not isinstance(сц, dict):
            continue
        if not сц.get("is_a_labelled_scenario"):
            continue
        складова = сц.get("component")
        if складова in ("SEEDING_DENSITY", "GENOTYPE"):
            зі[складова] = сц
    return зі


# ── КЛАСИ ПОКРИТТЯ · приймання §6 вимагає саме цього розрізнення ────
#
# «історичне числове, обчислений нуль, модельоване/демо, майбутнє, лише
# джерельна чутливість, невідоме й причини». Нижче — КЛАС кожного
# присуду про ЗАПИСАНУ норму. Порожнє, нуль і межа роздільності тут три
# різні класи, а не один.
ІСТОРИЧНЕ_ЧИСЛО = "HISTORICAL_NUMBER_FROM_THE_RECORDED_RATE"
# Норма ВСЕРЕДИНІ довідки · якісний присуд плюс ефекти НАЗВАНИХ пар.
#
# Це НЕ відмова: присуд є, і числа є — просто не ОДНЕ. Попередня
# редакція звала цей випадок «обчислений нуль», бо шар сам призначав
# `B := A`; приймання Власника (пункт 3) це відкинуло, і разом із
# семантикою мусив змінитися й клас покриття, інакше 42 поле-роки
# падали б у «інша названа відмова» й читались як відмова.
ПРИСУД_І_ПАРИ = "QUALITATIVE_VERDICT_PLUS_NAMED_PAIR_EFFECTS"
# Пари Є, присуду про придатність НЕМА · окремий клас, не той самий.
#
# Знайдено незалежною перевіркою. Там, де `condition_reference` страти —
# це лише двоє ВИПРОБУВАНИХ плечей, входження в неї дозволяє розрахунок,
# але агрономічним твердженням про придатність не є. Старий клас
# рахував обидва випадки разом, тому 28 поле-років озимого ріпаку
# звітувались як «присуд + названі пари», хоч присуду про придатність
# там немає ні в бібліотеки, ні в книги.
ПАРИ_БЕЗ_ПРИСУДУ = "NAMED_PAIR_EFFECTS_WITHOUT_AN_AGRONOMIC_SUITABILITY_VERDICT"
МЕЖА_РОЗДІЛЬНОСТІ = "FLAT_OR_UNDETECTABLE_NOT_A_ZERO"
ПОЗА_ОБЛАСТЮ = "REFUSED_OUTSIDE_THE_DECLARED_DOMAIN"
МАСА_БЕЗ_МТН = "REFUSED_MASS_WITHOUT_A_MEASURED_THOUSAND_SEED_WEIGHT"
ЗАПИС_НЕЧИТАНИЙ = "REFUSED_RECORD_EXISTS_BUT_ITS_UNIT_IS_UNREADABLE"
НОРМИ_НЕМА = "NO_RECORDED_RATE_IN_THE_JOURNAL"
ІНША_ВІДМОВА = "REFUSED_OTHER_NAMED_REASON"

# Коротка НЕДВОЗНАЧНА мітка кожного класу. Перший прохід скорочував по
# першому слову, і три різні відмови ставали однаковим «REFUSED…» —
# тобто таблиця по культурах зливала саме те, що мусила розрізнити.
КОРОТКО = {
    ІСТОРИЧНЕ_ЧИСЛО: "історичне число",
    ПРИСУД_І_ПАРИ: "присуд + названі пари",
    ПАРИ_БЕЗ_ПРИСУДУ: "пари без присуду",
    МЕЖА_РОЗДІЛЬНОСТІ: "межа роздільності",
    ПОЗА_ОБЛАСТЮ: "поза областю",
    МАСА_БЕЗ_МТН: "маса без МТН",
    ЗАПИС_НЕЧИТАНИЙ: "запис нечитаний",
    НОРМИ_НЕМА: "норми немає",
    ІНША_ВІДМОВА: "інша названа відмова",
}


def _клас_покриття(оцінка):
    """Клас покриття ОДНОГО присуду про записану норму."""
    if not оцінка:
        return None
    стан = оцінка.get("state")
    if оцінка.get("signed_delta_y_t_ha") is not None:
        return ІСТОРИЧНЕ_ЧИСЛО
    if оцінка.get("numeric_effects_by_named_alternative") is not None:
        # Присуд про придатність і числові пари — РІЗНІ речі. Де
        # агрономічного орієнтира немає, присуду немає теж, і клас це
        # каже прямо замість того, щоб ховати за спільною назвою.
        return (ПАРИ_БЕЗ_ПРИСУДУ
                if оцінка.get("suitability_is_not_assessed_here")
                else ПРИСУД_І_ПАРИ)
    if оцінка.get("a_record_exists_but_its_unit_is_unreadable"):
        return ЗАПИС_НЕЧИТАНИЙ
    if стан == "NO_RECORDED_SEEDING_RATE_FOR_THIS_FIELD_SEASON":
        return НОРМИ_НЕМА
    if стан == "RATE_IS_A_MASS_AND_NO_THOUSAND_SEED_WEIGHT_IS_RECORDED":
        return МАСА_БЕЗ_МТН
    if стан == "RATE_IS_OUTSIDE_THE_MODEL_SUPPORT":
        return ПОЗА_ОБЛАСТЮ
    if (оцінка.get("response_is_flat_or_undetectable")
            or оцінка.get("undetected_is_not_zero")):
        return МЕЖА_РОЗДІЛЬНОСТІ
    return ІНША_ВІДМОВА


def рядки(дані, поля):
    """Один рядок на поле × сезон × складову · приватна деталізація."""
    реєстр = list(дані.поля())
    # Позиція в `fields_all.json` (одна функція `маска_поля`, Д.6), а не в відсортованому переліку.
    from app.core import маска_поля

    маскований = маска_поля.номери(дані.контекст.поля)
    # Площа живе в ПРИВАТНОМУ реєстрі. У stdout виходить лише сума по
    # класу: приймання просить розрізняти поля, поле-роки й площу.
    площі = {ід: (дані.реєстр.get(ід) or {}).get("площа_га")
             for ід in реєстр}
    із = []
    for п in поля:
        ід = п["canonical_field_id"]
        for с in п.get("seasons") or ():
            d1 = _d1(с)
            сц = _сценарії(d1)
            факт_є = bool(d1.get("has_a_computed_numeric_effect"))
            канон = ((с.get("historical_valuation") or {})
                     .get("gross_shortfall_value_uah_per_ha"))
            склади = d1.get("component_assessments") or {}
            # Походження САМОГО входу норми: це той вхід, який сценарій
            # і заміщує, тому саме його клас тут і рахується. Міжряддя —
            # інший вхід, і його походження лежить у попередньому
            # receipt (487 оголошено / 82 UNKNOWN); у payload екрана
            # воно не виходить, і розширювати payload тут не просили.
            факт_норми = склади.get("recorded_rate_fact") or {}
            # ФАКТИЧНИЙ маршрут · присуд про ЗАПИСАНУ норму. Він НЕ той
            # самий, що сценарій смуги: приймання §6 вимагає звітувати
            # класи покриття окремо, а не одним числом.
            оцінка = склади.get("rate_expert_response") or {}
            матриця = склади.get("rate_bipolar_2x2") or {}
            клітини = {}
            for полюс in ("past", "future"):
                for походження in ("INTERNAL_FARM_EVIDENCE",
                                   "EXTERNAL_LIBRARY_EVIDENCE"):
                    к = ((матриця.get(полюс) or {}).get(походження)) or {}
                    клітини["%s/%s" % (полюс.upper(), походження)] = {
                        "signed_t_ha": к.get("signed_t_ha"),
                        "signed_uah_per_ha": к.get("signed_uah_per_ha"),
                        "state": к.get("state"),
                        "why_absent": к.get("why_absent"),
                    }
            for складова in ("SEEDING_DENSITY", "GENOTYPE"):
                с_рядок = сц.get(складова) or {}
                гр = с_рядок.get("scenario_money") or {}
                із.append({
                    # Справжній код поля лишається у ПРИВАТНОМУ файлі й
                    # ніколи не йде в stdout.
                    "field_id": ід,
                    "masked_field_position": маскований.get(ід),
                    "crop": с.get("crop"),
                    "season": с.get("season"),
                    "component": складова,
                    "comparison": с_рядок.get("scenario_meaning"),
                    "comparison_from_rate": с_рядок.get("scenario_from_rate"),
                    "comparison_to_rate": с_рядок.get("scenario_to_rate"),
                    "comparison_rate_unit": с_рядок.get("scenario_rate_unit"),
                    "model_id": с_рядок.get("model_id"),
                    "model_version": с_рядок.get("model_version"),
                    "evidence_origin": с_рядок.get("evidence_origin"),
                    "evidence_strength": с_рядок.get("evidence_strength"),
                    "signed_delta_y_low": с_рядок.get(
                        "signed_delta_y_low_t_ha"),
                    "signed_delta_y_central": с_рядок.get(
                        "signed_delta_y_central_t_ha"),
                    "signed_delta_y_high": с_рядок.get(
                        "signed_delta_y_high_t_ha"),
                    "gross_uah_ha": гр.get("gross_uah_ha"),
                    "pricing_class": гр.get("pricing_class"),
                    "uncertainty": с_рядок.get("sensitivity_multipliers"),
                    "state": с_рядок.get("state"),
                    # F2: приклáдна до дії чутливість і просто
                    # обчислена — різні речі, і знаменник у них різний.
                    "farm_action_feasible": с_рядок.get(
                        "farm_action_feasible"),
                    "model_is_evaluable": с_рядок.get("model_is_evaluable"),
                    "operative_dimensions": с_рядок.get(
                        "operative_dimensions"),
                    "zero_is_imposed_by_the_assumed_symmetry": с_рядок.get(
                        "zero_is_imposed_by_the_assumed_symmetry"),
                    "recorded_rate_state": с_рядок.get("recorded_rate_state"),
                    "missing_reason": с_рядок.get("why"),
                    # Три потоки лишаються роздільними в КОЖНОМУ рядку.
                    "fact_numeric_effect_present": факт_є,
                    "canonical_gross_uah_ha": канон,
                    "scenario_is_not_the_fact": True,
                    # ── РОЗРІЗИ, ЯКИХ КООРДИНАТОР ВИМАГАЄ ОКРЕМО ──────
                    "input_fact_class": (
                        "RECORDED_OPERATION_ENTRY"
                        if факт_норми.get("recorded_value") is not None
                        else "RATE_NOT_RECORDED_SCENARIO_SUPPLIES_ENDPOINTS"),
                    "input_rate_recorded_value": факт_норми.get(
                        "recorded_value"),
                    "input_rate_unit_class": факт_норми.get(
                        "original_unit_class"),
                    "input_rate_evidence_level": факт_норми.get(
                        "evidence_level"),
                    "sparse_2x2_cells": клітини,
                    # ── КЛАС ПОКРИТТЯ ФАКТИЧНОГО МАРШРУТУ ────────────
                    "fact_route_state": оцінка.get("state"),
                    "fact_route_signed_delta_y_t_ha": оцінка.get(
                        "signed_delta_y_t_ha"),
                    # Скільки НАЗВАНИХ пар справді дали число, і скільки
                    # з них якого знака. Інакше «присуд + названі пари»
                    # не відрізнявся б від «присуд і нуль пар».
                    "fact_route_named_pairs": len(
                        оцінка.get("numeric_effects_by_named_alternative")
                        or ()),
                    "fact_route_named_pairs_with_a_number": sum(
                        1 for п in (оцінка.get(
                            "numeric_effects_by_named_alternative") or ())
                        if п.get("signed_delta_y_t_ha") is not None),
                    "fact_route_named_pair_signs": sorted({
                        ("NEGATIVE" if п["signed_delta_y_t_ha"] < 0 else
                         "POSITIVE" if п["signed_delta_y_t_ha"] > 0 else
                         "ZERO")
                        for п in (оцінка.get(
                            "numeric_effects_by_named_alternative") or ())
                        if п.get("signed_delta_y_t_ha") is not None}),
                    # ПІДСТАВА кожної названої пари · саме вона, а не
                    # знак, доводить, що контроль не підбирався. Набір
                    # імен і підстав мусить бути той самий на всіх
                    # поле-сезонах тієї самої страти, яким би не вийшло
                    # число.
                    "fact_route_named_pair_names": sorted(
                        п.get("alternative") for п in (оцінка.get(
                            "numeric_effects_by_named_alternative") or ())),
                    "fact_route_named_pair_bases": sorted(
                        "%s=%s" % (п.get("alternative"),
                                   п.get("alternative_applicability"))
                        for п in (оцінка.get(
                            "numeric_effects_by_named_alternative") or ())),
                    "fact_route_every_pair_is_named_before_any_sign": all(
                        п.get("named_before_any_sign") is True
                        for п in (оцінка.get(
                            "numeric_effects_by_named_alternative") or ())),
                    "fact_route_condition_reference_kind": оцінка.get(
                        "condition_reference_kind"),
                    "fact_route_agronomic_reference_exists": (
                        оцінка.get("agronomic_reference") or {}).get("exists"),
                    "fact_route_qualitative_verdict": оцінка.get(
                        "qualitative_verdict"),
                    "fact_route_coverage_class": _клас_покриття(оцінка),
                    "field_area_ha": площі.get(ід),
                    "coverage_tool_version": ВЕРСІЯ,
                })
    return із, реєстр, маскований


def записати_приватно(корінь, farm, із):
    """Машинний результат у приватний корінь · не в Git."""
    тека = pathlib.Path(корінь) / farm
    for частина in ПРИВАТНА_ТЕКА:
        тека = тека / частина
    тека.mkdir(parents=True, exist_ok=True)
    шлях = тека / ПРИВАТНИЙ_ФАЙЛ
    with open(шлях, "w", encoding="utf-8") as ф:
        for р in із:
            ф.write(json.dumps(р, ensure_ascii=False) + "\n")
    return шлях


def звести(із, реєстр):
    """Агрегати · ЛИШЕ вони виходять у stdout."""
    поля_факт, поля_дy, поля_грн, поля_канон = set(), set(), set(), set()
    стани = collections.defaultdict(collections.Counter)
    культури = collections.defaultdict(collections.Counter)
    ціна_клас = collections.Counter()
    клітини = collections.defaultdict(collections.Counter)
    входи = collections.Counter()
    здійсненні = collections.Counter()
    поля_здійсненні = set()
    накладені_нулі = collections.Counter()
    без_предиката = collections.Counter()
    # ── ПОКРИТТЯ ФАКТИЧНОГО МАРШРУТУ · поля / поле-роки / площа ──────
    клас_сезони = collections.Counter()
    клас_поля = collections.defaultdict(set)
    клас_площа = collections.defaultdict(float)
    клас_культура = collections.defaultdict(collections.Counter)
    for р in із:
        ід, складова = р["field_id"], р["component"]
        if р["fact_numeric_effect_present"]:
            поля_факт.add(ід)
        if р["signed_delta_y_central"] is not None:
            поля_дy.add(ід)
            культури[р["crop"]][складова] += 1
        if р["gross_uah_ha"] is not None:
            поля_грн.add(ід)
            ціна_клас[р["pricing_class"]] += 1
        if р["canonical_gross_uah_ha"] is not None:
            поля_канон.add(ід)
        стани[складова][р["state"]] += 1
        if складова == "SEEDING_DENSITY":
            входи[р["input_fact_class"]] += 1
            if р["signed_delta_y_central"] is not None:
                здійсненні[bool(р["farm_action_feasible"])] += 1
                if р["farm_action_feasible"]:
                    поля_здійсненні.add(р["field_id"])
                if р["zero_is_imposed_by_the_assumed_symmetry"]:
                    накладені_нулі[р["crop"]] += 1
                if not (р["operative_dimensions"] or []):
                    без_предиката[р["crop"]] += 1
            клас = р.get("fact_route_coverage_class")
            if клас:
                клас_сезони[клас] += 1
                клас_поля[клас].add(ід)
                клас_культура[р["crop"]][клас] += 1
                if р.get("field_area_ha") is not None:
                    клас_площа[клас] += float(р["field_area_ha"])
            for імʼя, к in (р["sparse_2x2_cells"] or {}).items():
                клітини[імʼя]["число" if к.get("signed_t_ha") is not None
                               else "порожньо"] += 1
                if к.get("signed_uah_per_ha") is not None:
                    клітини[імʼя]["гривня"] += 1
    return {
        "fields_in_the_registry": len(реєстр),
        "fields_with_a_fact_numeric_effect": len(поля_факт),
        "fields_with_a_scenario_delta_y": len(поля_дy),
        "fields_with_scenario_uah": len(поля_грн),
        "fields_with_canonical_farm_uah": len(поля_канон),
        "states_by_component": {к: dict(v) for к, v in стани.items()},
        "scenario_delta_y_by_crop": {к: dict(v) for к, v in культури.items()},
        "scenario_pricing_classes": dict(ціна_клас),
        "sparse_2x2_cells": {к: dict(v) for к, v in клітини.items()},
        "input_fact_classes": dict(входи),
        "sensitivity_farm_action_feasible": dict(здійсненні),
        "fields_with_a_feasible_sensitivity": len(поля_здійсненні),
        "model_imposed_zeros_by_crop": dict(накладені_нулі),
        "no_operative_condition_by_crop": dict(без_предиката),
        # ── ПОКРИТТЯ ФАКТИЧНОГО МАРШРУТУ ────────────────────────────
        #
        # Три різні знаменники НЕ зливаються: поле, поле-рік і площа —
        # це три різні твердження, і приймання просить саме їх.
        # Площа — СУМА ПО КЛАСУ, тобто поле-роки одного поля входять у
        # неї стільки разів, скільки разів поле зустрілося; тому це
        # «гектаро-поле-роки», а не фізична площа господарства, і
        # називається так прямо.
        "fact_route_classes_by_field_season": dict(клас_сезони),
        "fact_route_classes_by_field": {к: len(v)
                                        for к, v in клас_поля.items()},
        "fact_route_class_hectare_field_years": {
            к: round(v, 1) for к, v in клас_площа.items()},
        "fact_route_hectares_are_field_year_sums_not_farm_area": True,
        "fact_route_classes_by_crop": {к: dict(v)
                                       for к, v in клас_культура.items()},
    }


def перевірити(корінь, farm):
    прогін = _прогін()
    дані, маски, поля, зв = прогін.прогнати(argparse.Namespace(
        private_root=корінь, farm_id=farm, terrain=None, daily_weather=None,
        reference_artifact=None, comparator_profiles=None,
        accepted_snapshot=None))
    із, реєстр, маскований = рядки(дані, поля)
    зведення = звести(із, реєстр)
    шлях = записати_приватно(корінь, farm, із)

    print("=== D1 ЧИСЛОВЕ ПОКРИТТЯ · знімок %s" % дані.знімок)
    print("    приватний машинний результат: %d рядків" % len(із))
    print("    (шлях під приватним коренем, у Git не входить)")
    print()
    print("    полів реєстру ................................. %d"
          % зведення["fields_in_the_registry"])
    print("    ФАКТ · числовий ефект із записів .............. %d"
          % зведення["fields_with_a_fact_numeric_effect"])
    print("    СЦЕНАРІЙ · підписаний ΔY ...................... %d"
          % зведення["fields_with_a_scenario_delta_y"])
    print("    СЦЕНАРІЙ · умовна гривня ...................... %d"
          % зведення["fields_with_scenario_uah"])
    print("    КАНОН · гривня господарства ................... %d"
          % зведення["fields_with_canonical_farm_uah"])
    print()
    for складова, стани in зведення["states_by_component"].items():
        print("    %s:" % складова)
        for стан, скільки in sorted(стани.items(), key=lambda п: -п[1]):
            print("       %-54s %d" % (стан, скільки))
    print()
    print("    СЦЕНАРІЙ · приклáдний до дії господарства .... %d полів"
          % зведення["fields_with_a_feasible_sensitivity"])
    print("       поле-сезонів здійсненних/ні: %s"
          % зведення["sensitivity_farm_action_feasible"])
    print("    НАКЛАДЕНІ моделлю нулі (не виявлені): %s"
          % (зведення["model_imposed_zeros_by_crop"] or "немає"))
    print("    БЕЗ дієвої умови страти (та сама крива на кожному полі):")
    for культура, скільки in sorted(
            зведення["no_operative_condition_by_crop"].items()):
        print("       %-26s %d" % (str(культура)[:26], скільки))
    print()
    print("    ФАКТИЧНИЙ МАРШРУТ · класи покриття присуду про ЗАПИСАНУ "
          "норму")
    print("    (поля / поле-роки / гектаро-поле-роки · три різні "
          "знаменники)")
    for клас, n in sorted(зведення["fact_route_classes_by_field_season"]
                          .items(), key=lambda п: -п[1]):
        print("       %-52s %3d поле-років · %3d полів · %8.1f га·поле-рік"
              % (клас, n,
                 зведення["fact_route_classes_by_field"].get(клас, 0),
                 зведення["fact_route_class_hectare_field_years"].get(
                     клас, 0.0)))
    print()
    print("    ФАКТИЧНИЙ МАРШРУТ · за культурою:")
    for культура in sorted(зведення["fact_route_classes_by_crop"]):
        розбивка = зведення["fact_route_classes_by_crop"][культура]
        print("       %-22s %s" % (культура, " · ".join(
            "%s %d" % (КОРОТКО.get(к, к), v)
            for к, v in sorted(розбивка.items(), key=lambda п: -п[1]))))
    print()
    print("    розріджена 2×2 · ПОЛЮС/ПОХОДЖЕННЯ (поле-сезонів):")
    for імʼя, лічба in sorted(зведення["sparse_2x2_cells"].items()):
        print("       %-44s %s" % (імʼя, dict(лічба)))
    print()
    print("    походження входу НОРМИ (поле-сезонів):")
    for клас, скільки in sorted(
            зведення["input_fact_classes"].items(),
            key=lambda п: -п[1]):
        print("       %-44s %d" % (клас, скільки))
    print()
    print("    сценарний ΔY за культурами (поле-сезонів):")
    for культура, за_скл in sorted(
            зведення["scenario_delta_y_by_crop"].items()):
        print("       %-26s %s" % (str(культура)[:26], dict(за_скл)))

    # ── ВОРОТА · ТРИ ПОТОКИ НЕ ЗЛИВАЮТЬСЯ ────────────────────────────
    каже(зведення["fields_in_the_registry"] == len(поля),
         "знаменник полів сходиться з payload",
         "реєстр %d · payload %d" % (зведення["fields_in_the_registry"],
                                     len(поля)))
    каже(all(р["scenario_is_not_the_fact"] for р in із),
         "кожен сценарний рядок прямо каже, що він НЕ факт")
    # Сценарій НЕ має права надути фактичне покриття.
    сценарні_як_факт = [р for р in із
                        if р["signed_delta_y_central"] is not None
                        and р["state"] == СЧ.ОЦІНЕНО
                        and р["fact_numeric_effect_present"] is True
                        and р["component"] == "GENOTYPE"]
    каже(not сценарні_як_факт,
         "сценарій генотипу не зарахований як фактичний ефект",
         "таких рядків: %d" % len(сценарні_як_факт))
    # Канонічна гривня й сценарна гривня — різні класи.
    змішані = [р for р in із
               if р["gross_uah_ha"] is not None
               and р["pricing_class"] != "HYPOTHETICAL_PRICE_SCENARIO"]
    каже(not змішані,
         "сценарна гривня НІДЕ не позначена канонічним класом ціни",
         "таких рядків: %d" % len(змішані))
    # Нуль не з'являється замість невідомого.
    нулі = [р for р in із
            if р["signed_delta_y_central"] == 0
            and р["state"] != СЧ.ОЦІНЕНО]
    каже(not нулі, "порожнє НІДЕ не стало нулем",
         "таких рядків: %d" % len(нулі))
    # Кожна відмова названа.
    безіменні = [р for р in із
                 if р["signed_delta_y_central"] is None and not р["state"]]
    каже(not безіменні, "кожна відмова має НАЗВАНИЙ стан",
         "безіменних: %d" % len(безіменні))
    # ── КЛАСИ ПОКРИТТЯ МУСЯТЬ РОЗБИВАТИ ЗНАМЕННИК БЕЗ ЗАЛИШКУ ───────
    #
    # Інакше «покриття» можна було б звітувати, не покривши нічого:
    # частина поле-років просто не попала б ні в один клас.
    густота = [р for р in із if р["component"] == "SEEDING_DENSITY"]
    без_класу = [р for р in густота if not р.get("fact_route_coverage_class")]
    каже(not без_класу,
         "КОЖЕН поле-рік має клас покриття фактичного маршруту",
         "без класу: %d" % len(без_класу))
    каже(sum(зведення["fact_route_classes_by_field_season"].values())
         == len(густота),
         "класи покриття розбивають знаменник поле-років без залишку",
         "сума класів %d проти %d поле-років"
         % (sum(зведення["fact_route_classes_by_field_season"].values()),
            len(густота)))
    # Жоден клас із парами НІКОЛИ не рахується історичним числом.
    КЛАСИ_З_ПАРАМИ = (ПРИСУД_І_ПАРИ, ПАРИ_БЕЗ_ПРИСУДУ)
    сплутані = [р for р in густота
                if р.get("fact_route_coverage_class") in КЛАСИ_З_ПАРАМИ
                and р.get("fact_route_signed_delta_y_t_ha") is not None]
    каже(not сплутані,
         "класи з названими парами НЕ несуть єдиного історичного числа",
         "таких рядків: %d" % len(сплутані))
    # ── ПІДСТАВА ПЕРЕД РОЗРАХУНКОМ · А НЕ ОБОВʼЯЗКОВІ ДВА ЗНАКИ ─────
    #
    # ЩО БУЛО НЕ ТАК. Тут стояла перевірка «жоден перелік названих пар
    # не однобокий за знаком». Незалежна перевірка справедливо
    # відкинула її: наявність обох знаків НЕ доводить правильності
    # контролю, а законний набір може бути однобоким або й порожнім.
    # Вимагати обох знаків означало б вимагати від даних того, чого
    # метод не обіцяє, — і одного дня підганяти перелік під тест.
    #
    # Доводить правильність контролю інше: ПІДСТАВА кожної
    # альтернативи, оголошена ДО розрахунку, і незмінність переліку
    # від того, що вийшло. Саме це й перевіряється — на справжніх
    # даних, по стратах.
    з_парами = [р for р in густота
                if р.get("fact_route_coverage_class") in КЛАСИ_З_ПАРАМИ]
    без_підстави = [р for р in з_парами
                    if not р.get(
                        "fact_route_every_pair_is_named_before_any_sign")]
    каже(not без_підстави,
         "кожна названа пара оголошена ДО будь-якого знака",
         "рядків без оголошення: %d із %d"
         % (len(без_підстави), len(з_парами)))
    # Перелік імен і підстав ОДНАКОВИЙ у межах страти, яким би не
    # вийшло число. Якби контроль підбирався під знак, набір імен
    # розійшовся б між поле-сезонами тієї самої страти.
    за_стратою = collections.defaultdict(set)
    for р in з_парами:
        ключ = (р.get("crop"), р.get("fact_route_condition_reference_kind"))
        за_стратою[ключ].add(tuple(р.get("fact_route_named_pair_bases") or ()))
    розбіжні = {к: в for к, в in за_стратою.items() if len(в) > 1}
    каже(not розбіжні,
         "перелік названих пар і їхніх підстав НЕ залежить від результату",
         "страт із розбіжним переліком: %d" % len(розбіжні))
    # Де смуга — лише ВИПРОБУВАНІ плеча, її край НЕ називається
    # рекомендацією джерела. Це те саме твердження, але перевірене на
    # справжніх даних, а не лише в юніт-тесті.
    хибна_рекомендація = []
    for р in з_парами:
        if р.get("fact_route_condition_reference_kind") != (
                "TESTED_SUPPORT_EXTREMES_ONLY"):
            continue
        for підстава in р.get("fact_route_named_pair_bases") or ():
            if (підстава.startswith("THE_LOW_EDGE_OF_THE_CONDITION_REFERENCE")
                    or підстава.startswith(
                        "THE_HIGH_EDGE_OF_THE_CONDITION_REFERENCE")):
                if "SOURCE_RECOMMENDED" in підстава:
                    хибна_рекомендація.append(р)
    каже(not хибна_рекомендація,
         "край ЛИШЕ ВИПРОБУВАНОЇ смуги не названий рекомендацією джерела",
         "таких рядків: %d" % len(хибна_рекомендація))
    # І клас «пари без присуду» справді не несе присуду придатності.
    хибний_присуд = [
        р for р in густота
        if р.get("fact_route_coverage_class") == ПАРИ_БЕЗ_ПРИСУДУ
        and р.get("fact_route_agronomic_reference_exists")]
    каже(not хибний_присуд,
         "«пари без присуду» НЕ оголошує агрономічного орієнтира",
         "таких рядків: %d" % len(хибний_присуд))
    # І жоден історичний присуд не додатний: плюс із цього походження
    # заборонений прямо, і це перевіряється на СПРАВЖНІХ даних.
    плюси = [р for р in густота
             if (р.get("fact_route_signed_delta_y_t_ha") or 0) > 0]
    каже(not плюси,
         "жоден присуд про записану норму не дав ДОДАТНОГО числа",
         "таких рядків: %d" % len(плюси))
    # Жоден справжній код поля не виходить у stdout: друкуємо лише
    # агрегати, і це перевіряється прямо.
    каже(all(str(ід) not in json.dumps(зведення, ensure_ascii=False)
             for ід in реєстр),
         "у зведенні stdout немає жодного справжнього коду поля")
    return зведення, шлях


def main():
    розбір = argparse.ArgumentParser()
    розбір.add_argument("--private-root")
    розбір.add_argument("--farm-id", default="АгроІнвест")
    розбір.add_argument("--вимагати-джерело", action="store_true",
                        dest="вимагати_джерело")
    args = розбір.parse_args()
    корінь = args.private_root
    if not корінь or not pathlib.Path(корінь).exists():
        if args.вимагати_джерело:
            print("ПРОВАЛ: числове покриття запущено без приватного кореня. "
                  "У режимі --вимагати-джерело це ПРОВАЛ, а не NOT RUN.")
            return 1
        print("NOT RUN: числове покриття потребує приватного кореня "
              "(--private-root). Це НЕ PASS і не доказ приймання.")
        return 0
    try:
        перевірити(корінь, args.farm_id)
    except FileNotFoundError as біда:
        if args.вимагати_джерело:
            print("ПРОВАЛ: %s: %s" % (type(біда).__name__, біда))
            return 1
        print("NOT RUN: %s: %s" % (type(біда).__name__, біда))
        print("Це НЕ PASS: приватного джерела немає.")
        return 0
    if провали:
        print("ПРОВАЛ: %d" % len(провали))
        for п in провали:
            print("   ·", п)
        return 1
    print("\nPASS: три потоки роздільні, кожна відмова названа, "
          "справжніх кодів полів у stdout немає")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
