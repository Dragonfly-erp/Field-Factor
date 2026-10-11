# -*- coding: utf-8 -*-
"""Три часові читання одного контексту · J, S, F · і одна адреса.

ОДНА ОБЧИСЛЮВАЛЬНА АДРЕСА. Генетика, норма й строк читають той самий
контекст, а не три автономні джерела чисел. Ключ оголошений додатком
R1 §2 і будується тут буквально:

    farm × field × crop × harvest_season × sowing_event
          × temporal_view × scenario × input_snapshot × method_version

Для озимих рік СІВБИ й сезон ЗБИРАННЯ зберігаються окремими полями:
ріпак, посіяний у серпні 2023-го, збирають у 2024-му, і злити це в
«поле × рік» означало б втратити подію.

ТРИ ЧИТАННЯ — ЦЕ НЕ ТРИ ТОЧНОСТІ ОДНОГО ЧИСЛА.

    J  якість РІШЕННЯ на дату сівби. Бачить лише те, що було відоме
       ДО cutoff: історичний ряд, кліматичні траєкторії, факти поля.
       Фактична погода сезону в J не входить ЗА ВИЗНАЧЕННЯМ — `W15`:
       «Випадкова посуха не доказ, що агроном мав її передбачити».

    S  ФАКТИЧНИЙ сезон. Може змінити ПОЯСНЕННЯ реакції, але не J.

    F  СВІЖІ майбутні сценарії. Кожен оцінюється цілим; `F` ніколи не
       є дзеркалом `S` із перевернутим знаком.

ЧАСТОТА УМОВНИХ ОЦІНОК — НЕ ЧАСТОТА ДОСЛІДІВ. `J` рахує, у скількох
історичних роках ТОЙ САМИЙ селектор книги дав «усередині / нижче /
вище / не оцінено» для записаної норми. Це частоти УМОВНИХ оцінок за
обраним періодом, а не частота фактичних дослідів норми. Жодного
`p_min` тут немає: продукт не оголошує рішення правильним тому, що
воно «вкладається у 70 % років».

ПОРОЖНЯ ОПОРА НЕ СТАЄ ЗГОДОЮ. Якщо повністю оцінених років немає,
`agreement` — `None`, а не `True`: згода нуля сценаріїв не є згодою.
"""
import datetime

from app.core.напрями import норма_книга as КН
from app.core.напрями import погода_фази as ПФ

ВЕРСІЯ = "temporal-readings/1.0.0"

# ── ТРИ ЧИТАННЯ ─────────────────────────────────────────────────────────
J = "J_DECISION_QUALITY_AT_THE_SOWING_DATE"
S = "S_ACTUAL_SEASON"
F = "F_FRESH_FUTURE_SCENARIOS"
ЧИТАННЯ = (J, S, F)

# ── КЛАСИ РЕЗУЛЬТАТУ ОДНОГО РОКУ ────────────────────────────────────────
ВСЕРЕДИНІ = "WITHIN_THE_REFERENCE_BAND"
НИЖЧЕ = "BELOW_THE_REFERENCE_BAND"
ВИЩЕ = "ABOVE_THE_REFERENCE_BAND"
ПЛОСКО = "FLAT_RESPONSE"
НЕ_ОЦІНЕНО = "NOT_EVALUATED"
КОНФЛІКТ = "CONFLICTING_ROWS"

# Присуди книги → клас року. Відповідність будується з КОНСТАНТ
# закритої множини `Н.ПРИСУДИ`, а не з їхніх українських назв: перша
# редакція цього словника писала ключами «ПРИДАТНА», «НИЖЧЕ_ДОВІДКИ»
# тощо — рядки, яких у продукті немає. Через це НІ ОДИН присуд не
# збігався, і кожен рік тихо падав у `NOT_EVALUATED`, тобто J виглядав
# «нічого не оцінено» навіть там, де книга дала повний присуд.
ПРИСУД_У_КЛАС = {
    КН.Н.ПРИДАТНА: ВСЕРЕДИНІ,
    КН.Н.НИЖЧЕ_ДОВІДКИ: НИЖЧЕ,
    КН.Н.ВИЩЕ_ДОВІДКИ: ВИЩЕ,
    КН.Н.ВІДГУК_ПЛОСКИЙ: ПЛОСКО,
    КН.Н.НЕ_ОЦІНЮВАНА: НЕ_ОЦІНЕНО,
}

БЕЗ_АРХІВНОГО_ПРОГНОЗУ = "FORECAST_NOT_ARCHIVED"
ПЕРІОД_НЕ_ВИРІШЕНО = "WORKING_PERIOD_NOT_RESOLVED"


def адреса(farm, field, crop, harvest_season, sowing_event=None,
           temporal_view=None, scenario=None, input_snapshot=None,
           method_version=None, sowing_year=None):
    """Канонічний ключ контексту · усі дев'ять складників названі.

    Відсутній складник лишається `None` і ВИДИМИМ. Кеш, побудований на
    ключі, у якому зникла версія правил або сценарій, повертав би чуже
    число під правильною назвою.
    """
    if temporal_view is not None and temporal_view not in ЧИТАННЯ:
        raise ValueError("невідоме часове читання %r" % (temporal_view,))
    return {
        "farm_id": farm,
        "canonical_field_id": field,
        "crop_id": crop,
        "harvest_season": harvest_season,
        # ДЛЯ ОЗИМИХ ЦЕ РІЗНІ РОКИ, І ВОНИ НЕ ЗЛИВАЮТЬСЯ.
        "sowing_year": sowing_year,
        "sowing_event_id": sowing_event,
        "temporal_view": temporal_view,
        "scenario_id": scenario,
        "input_snapshot": input_snapshot,
        "method_version": method_version or ВЕРСІЯ,
        "winter_crops_keep_sowing_and_harvest_years_apart": True,
        "a_resown_or_second_pass_is_not_merged_by_field_and_year": True,
    }


def ключ_кешу(адр, версія_правил=None, версія_оголошень=None):
    """Рядок кешу · інвалідується КОЖНИМ зі своїх складників.

    `R1` §2: «Кеш має залежати від farm, input snapshot, private
    override version, rule/model version і сценарію. Зміна міжряддя
    через форму мусить реально інвалідовувати відповідні висновки, не
    лише текст.» Саме тому версія приватних оголошень входить у ключ:
    без неї зміна оголошеного міжряддя мовчки повертала б старий
    висновок.
    """
    складники = (
        адр.get("farm_id"), адр.get("canonical_field_id"),
        адр.get("crop_id"), адр.get("harvest_season"),
        адр.get("sowing_year"), адр.get("sowing_event_id"),
        адр.get("temporal_view"), адр.get("scenario_id"),
        адр.get("input_snapshot"), адр.get("method_version"),
        версія_правил, версія_оголошень,
    )
    return "|".join("~" if с is None else str(с) for с in складники)


def _клас_року(рік_дані, вікно):
    """Погодний клас `W09` цього року · або названа відмова."""
    пр = ПФ.профіль(рік_дані.get("precipitation_mm"), вікно)
    return пр.get("profile"), пр


def _оцінити_рік(культура, норма, факти, умови, клас):
    """Той САМИЙ селектор книги, але з погодою одного року."""
    свої = dict(факти, weather_class=клас)
    присуд = КН.присуд(культура, норма, свої, умови)
    стан = присуд.get("suitability")
    if присуд.get("state") == "APPLICABLE_ROWS_CONFLICT_AND_NO_TIE_BREAKER_IS_JUSTIFIED":
        return КОНФЛІКТ, присуд
    return ПРИСУД_У_КЛАС.get(стан, НЕ_ОЦІНЕНО), присуд


def читання_J(культура, норма, факти, умови, ряд, вікно_ід, дата_рішення,
              архівний_прогноз=None):
    """Якість рішення на дату сівби · частоти умовних оцінок.

    Повертає n_in / n_below / n_above / n_conflict / n_unknown і `N`
    ПОВНИХ років, плюс самі роки. Нічого не усереднюється й жоден
    поріг «достатньої частки» не вводиться.
    """
    кліматологія = ПФ.передсівна_кліматологія(ряд, вікно_ід, дата_рішення)
    вікно = ПФ.ВІКНА.get(вікно_ід) or {}
    базове = {
        "reading": J,
        "module_version": ВЕРСІЯ,
        "window_id": вікно_ід,
        "decision_date": кліматологія.get("decision_date"),
        "climatology_state": кліматологія.get("state"),
        "the_actual_season_is_excluded_by_definition": True,
        "why_actual_season_excluded":
            "W15 · «Погода рішення ≠ погода результату»; випадкова "
            "посуха не доказ, що агроном мав її передбачити",
        # АРХІВНОГО ПРОГНОЗУ НЕМА — ЦЕ НЕ «СІЯВ НАВМАННЯ».
        "archived_forecast": (архівний_прогноз or БЕЗ_АРХІВНОГО_ПРОГНОЗУ),
        "why_forecast_state": (
            None if архівний_прогноз else
            "архівного прогнозу на дату рішення в даних немає. Це стан "
            "ДАНИХ, а не твердження, що агроном не мав прогнозу або "
            "сіяв навмання"),
        "no_minimum_share_threshold_was_introduced": True,
        "why_no_p_min": (
            "жодне джерело не дало частки років, за якої рішення стає "
            "«правильним». Вводити її тут означало б вигадати критерій "
            "приймання агрономічного рішення"),
        "these_are_frequencies_of_conditional_assessments": True,
        "not_a_frequency_of_actual_rate_trials": True,
    }
    роки = [р for р in (кліматологія.get("years") or [])
            if р.get("is_complete")]
    if not роки:
        return dict(базове, state=кліматологія.get("state"),
                    years_fully_evaluated=0, N=0,
                    counts={}, agreement=None,
                    why_no_agreement=(
                        "повністю оцінених років немає, тому згоди нуля "
                        "сценаріїв не оголошуємо згодою"),
                    why=кліматологія.get("why"),
                    what_would_place_the_window=кліматологія.get(
                        "what_would_place_it"))
    рядки = []
    підрахунок = {ВСЕРЕДИНІ: 0, НИЖЧЕ: 0, ВИЩЕ: 0, ПЛОСКО: 0,
                  КОНФЛІКТ: 0, НЕ_ОЦІНЕНО: 0}
    for р in роки:
        клас, профіль = _клас_року(р, вікно)
        наслідок, присуд = _оцінити_рік(культура, норма, факти, умови, клас)
        підрахунок[наслідок] = підрахунок.get(наслідок, 0) + 1
        рядки.append({
            "year": р["year"],
            "precipitation_mm": р.get("precipitation_mm"),
            "longest_dry_gap_days": р.get("longest_dry_gap_days"),
            "rain_events_ge_15mm": р.get("rain_events_ge_15mm"),
            "heat_sum_above_base": р.get("heat_sum_above_base"),
            "days_tmax_ge_32": р.get("days_tmax_ge_32"),
            "weather_class": клас,
            "weather_class_state": профіль.get("state"),
            "why_no_class": (None if клас else профіль.get("why")),
            "outcome": наслідок,
            "workbook_state": присуд.get("state"),
        })
    оцінені = sum(v for k, v in підрахунок.items()
                  if k not in (НЕ_ОЦІНЕНО, КОНФЛІКТ))
    різні = {к for к, v in підрахунок.items()
             if v and к not in (НЕ_ОЦІНЕНО, КОНФЛІКТ)}
    # ЗГОДА — ЛИШЕ В МЕЖАХ ПОКРИТТЯ, І ЦЕ СКАЗАНО СЛОВАМИ.
    згода = None if not оцінені else (len(різні) == 1)
    # ЧИ ПОГОДА ВЗАГАЛІ ДОХОДИТЬ ДО ВОРІТ. Якщо клас не обчислюється ні
    # для одного року, однаковість присудів НЕ є доказом стійкості
    # рішення — вона лише означає, що погода у ворота не входить.
    класів = {р["weather_class"] for р in рядки if р["weather_class"]}
    return dict(
        базове,
        state="J_EVALUATED",
        N=len(роки),
        years=рядки,
        counts={
            "n_in": підрахунок[ВСЕРЕДИНІ],
            "n_below": підрахунок[НИЖЧЕ],
            "n_above": підрахунок[ВИЩЕ],
            "n_flat": підрахунок[ПЛОСКО],
            "n_conflict": підрахунок[КОНФЛІКТ],
            "n_unknown": підрахунок[НЕ_ОЦІНЕНО],
        },
        years_fully_evaluated=оцінені,
        agreement=згода,
        agreement_is_only_within_coverage=True,
        why_agreement=(
            None if згода is None else
            ("усі ПОВНІСТЮ оцінені роки періоду дали той самий клас — у "
             "МЕЖАХ покриття, не «підтверджено для всіх умов»" if згода
             else "висновок сценарно залежний: різні роки дають різні "
                  "класи, і усереднювати їх ніхто не має права")),
        weather_classes_observed=sorted(класів),
        weather_reaches_the_workbook_gate=bool(класів),
        why_weather_does_not_reach_the_gate=(
            None if класів else
            "жоден рік не отримав класу W09, тому однаковість присудів "
            "означає НЕ стійкість рішення до погоди, а те, що погода у "
            "ворота книги для цього базису не входить зовсім"),
        # КЛЮЧ НАЗИВАЄТЬСЯ `candidate_working_periods`, І ЦЕ НАВМИСНО:
        # «кандидати», а не «періоди». Перша редакція читала тут
        # `periods` — ключа, якого в кліматології немає, — і перелік
        # кандидатів приходив порожнім, тобто чутливість до періоду
        # тихо зникала з J.
        working_period_candidates=кліматологія.get(
            "candidate_working_periods"),
        chosen_working_period=кліматологія.get("chosen_working_period"),
        working_period_state=ПЕРІОД_НЕ_ВИРІШЕНО,
        why_working_period_not_resolved=(
            "прийнятого профілю `господарство × культура × локація × "
            "фаза` з власним обґрунтуванням немає, а доказового "
            "переможця між 30/20/15 роками не встановлено. Тому це "
            "ТЕХНІЧНІ кандидати для аналізу чутливості, а не три "
            "затверджені кліматичні норми"),
        no_period_was_chosen_to_justify_the_recorded_rate=True,
    )


def читання_S(культура, норма, факти, умови, ряд, вікно_ід, сезон):
    """Фактичний сезон · може змінити пояснення, але не J."""
    фактична = ПФ.фактичний_сезон(ряд, вікно_ід, сезон)
    вікно = ПФ.ВІКНА.get(вікно_ід) or {}
    клас, профіль = _клас_року(фактична, вікно)
    наслідок, присуд = _оцінити_рік(культура, норма, факти, умови, клас)
    return {
        "reading": S,
        "module_version": ВЕРСІЯ,
        "window_id": вікно_ід,
        "season": сезон,
        "state": фактична.get("state"),
        "precipitation_mm": фактична.get("precipitation_mm"),
        "longest_dry_gap_days": фактична.get("longest_dry_gap_days"),
        "weather_class": клас,
        "weather_class_state": профіль.get("state"),
        "outcome": наслідок,
        "workbook_state": присуд.get("state"),
        "this_reading_cannot_change_J": True,
        "why": "W15 · погода рішення і погода результату — порівняльні "
               "шари, а не два штрафи за одне",
        "rarity_is_not_unpredictability": True,
        "why_rarity": "вихід за P10–P90 не є доказом вини або "
                      "невинуватості агронома",
    }


def читання_F(культура, кандидати, факти, умови, сценарії,
              абсолютна_база=None):
    """Свіжі майбутні сценарії · кожен оцінюється ЦІЛИМ.

    `сценарії` — перелік `{"scenario_id":…, "weather_class":…}`. Кожен
    кандидат норми оцінюється на КОЖНОМУ сценарії наново. Історичний
    знак сюди не переноситься.

    Абсолютної шкали тут немає, доки її не дало джерело: без неї
    відносний відгук, ризик і придатність дозволені, а т/га й гривня
    лишаються невизначеними. Минуле `Y0` абсолютною базою майбутнього
    НЕ є.
    """
    рядки = []
    for сц in сценарії or ():
        for кандидат in кандидати or ():
            наслідок, присуд = _оцінити_рік(
                культура, кандидат, факти, умови, сц.get("weather_class"))
            рядки.append({
                "scenario_id": сц.get("scenario_id"),
                "candidate_rate": кандидат,
                "weather_class": сц.get("weather_class"),
                "outcome": наслідок,
                "workbook_state": присуд.get("state"),
                "evaluated_freshly_on_the_whole_scenario": True,
            })
    return {
        "reading": F,
        "module_version": ВЕРСІЯ,
        "rows": рядки,
        "scenarios": len(сценарії or ()),
        "candidates": len(кандидати or ()),
        "is_not_a_sign_flip_of_the_historical_reading": True,
        "why": "F оцінює альтернативи наново на цілих сценаріях; "
               "копіювати історичне −x у +x заборонено прямо",
        "absolute_scale": абсолютна_база,
        "t_ha_and_uah_are_undefined_without_an_absolute_base": (
            абсолютна_база is None),
        "why_no_absolute_base": (
            None if абсолютна_база is not None else
            "абсолютна шкала F мусить мати джерело: модельна абсолютна "
            "врожайність, локально перевірений прогноз або явно заданий "
            "сценарний baseline. Минуле Y0 — лише видима історична "
            "шкала, а НЕ незалежно встановлений прогноз майбутнього"),
        "equal_weight_scenarios_are_not_a_probabilistic_forecast": True,
        "why_not_probabilistic": (
            "верифікованих імовірностей цих сценаріїв немає, тому "
            "множина з однаковими вагами прогнозом не називається"),
        "no_hidden_averaging_of_the_four_2x2_cells": True,
    }
