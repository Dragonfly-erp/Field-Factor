# -*- coding: utf-8 -*-
"""Відтворюваний погодний сигнал старту ріпаку · R1 §6.

ЩО ЦЕ Є І ЧИМ НЕ Є. Це ПОГОДНИЙ ВХІД до спільного контексту. Він не
закриває пелюстку «Сівба», не створює її врожайної гривні й не є
доведеним оптимумом. Головне відображення — «≥20 мм за ДВІ послідовні
календарні доби» — це обрана координатором КОНВЕНЦІЯ для перевірки
повідомленого Власником орієнтира, і поруч із нею рахується сітка
чутливості 15/20/30 мм × 1/2/3 доби. Якби лишилося тільке одне
сполучення, продукт видавав би конвенцію за межу.

ДОБОВІ ДАНІ НЕ ДОВОДЯТЬ ГОДИННОЇ ІНТЕНСИВНОСТІ. 30 мм за добу — це не
30 мм за дві години, не кірка й не змив. 12+8 мм за дві доби проходить
профіль СУМИ й на цьому все: ярлика «ідеальні сходи» тут немає.

ОДИН ДОЩ — ОДНЕ СПОСТЕРЕЖЕННЯ. Ковзні вікна перекриваються, тому той
самий дощ породжує кілька придатних вікон. Вони групуються у КЛАСТЕРИ
перекриття, і n/N агрегується за РОКАМИ, а не за перекритими вікнами.
Інакше один вдалий серпневий дощ рахувався б як чотири незалежні
підтвердження.

ПРОПУСК НЕ НУЛЬ. Вікно, у якому бракує хоч однієї доби, НЕ допускається
до профілю — воно не стає вікном із меншою сумою.

ЖОДНОГО КОЕФІЦІЄНТА ВИЖИВАННЯ. Сухий проміжок після сівби показується
числом, але «10 або 14 діб → загибель» тут немає: встановленого
коефіцієнта виживання джерела не дали, тому числової ймовірності
сходів чи перезимівлі цей модуль не рахує.
"""
import datetime

from app.core.напрями import погода_фази as ПФ

ВЕРСІЯ = "rape-start-signal/1.0.0"

# ── ГОЛОВНЕ ВІДОБРАЖЕННЯ · КОНВЕНЦІЯ, НЕ НОРМА ──────────────────────────
ГОЛОВНИЙ_ПОРІГ_ММ = 20.0
ГОЛОВНА_ТРИВАЛІСТЬ = 2
# Сітка чутливості · R1 §6 прямо вимагає показати її ПОРУЧ.
ПОРОГИ_ММ = (15.0, 20.0, 30.0)
ТРИВАЛОСТІ = (1, 2, 3)

# Вікна відносно дати сівби `S`.
ДО_СІВБИ = (-4, -1)
ПІСЛЯ_СІВБИ = (1, 10)
# Скільком послідовним датам сівби даємо шанс у кожному році (§6 п.5).
ДАТ_СІВБИ_МАКС = 10

НЕМА_РЯДУ = "NO_DAILY_SERIES"
ВІКНО_НЕДОПУЩЕНЕ = "WINDOW_INADMISSIBLE_MISSING_DAY"
БЕЗ_КОЕФІЦІЄНТА = "NO_ESTABLISHED_SURVIVAL_COEFFICIENT"


def _ряд_у_словник(ряд):
    """`{дата: (опади, t_сер, t_макс)}` · пропуск лишається пропуском."""
    дати = ряд.get("дати") or []
    ряди = ряд.get("ряди") or {}
    опади = ряди.get(ПФ.ОПАДИ) or []
    t = ряди.get(ПФ.T_СЕРЕДНЯ) or []
    tmax = ряди.get(ПФ.T_МАКС) or []
    вихід = {}
    for і, д in enumerate(дати):
        дата = ПФ._дата(д)
        if дата is None:
            continue
        вихід[дата] = (
            опади[і] if і < len(опади) else None,
            t[і] if і < len(t) else None,
            tmax[і] if і < len(tmax) else None,
        )
    return вихід


def вікна(добові, від, до, поріг_мм, тривалість):
    """Усі ПОВНІ ковзні вікна заданої тривалості в `[від, до]`.

    Вікно з пропущеною добою НЕ допускається: `W03` каже, що пропуск не
    дорівнює нулю опадів, тому таке вікно називається недопущеним, а не
    вікном із меншою сумою.
    """
    усі, придатні, недопущені = [], [], 0
    день = від
    while день + datetime.timedelta(days=тривалість - 1) <= до:
        дні = [день + datetime.timedelta(days=і) for і in range(тривалість)]
        значення = [добові.get(д, (None, None, None))[0] for д in дні]
        if any(v is None for v in значення):
            недопущені += 1
            усі.append({"from": день.isoformat(),
                        "to": дні[-1].isoformat(),
                        "state": ВІКНО_НЕДОПУЩЕНЕ, "sum_mm": None})
            день += datetime.timedelta(days=1)
            continue
        сума = round(sum(float(v) for v in значення), 2)
        запис = {"from": день.isoformat(), "to": дні[-1].isoformat(),
                 "state": "WINDOW_READ", "sum_mm": сума,
                 "qualifies": сума >= поріг_мм,
                 "daily_mm": [round(float(v), 2) for v in значення]}
        усі.append(запис)
        if запис["qualifies"]:
            придатні.append(запис)
        день += datetime.timedelta(days=1)
    return усі, придатні, недопущені


def кластери(придатні):
    """Групи ПЕРЕКРИТИХ придатних вікон · один дощ не стає кількома.

    Суми перекритих вікон НЕ додаються між собою: це була б та сама
    вода, порахована двічі. Кластер несе лише свої межі, кількість
    вікон у ньому й МАКСИМАЛЬНУ суму одного вікна.
    """
    групи = []
    for в in sorted(придатні, key=lambda x: x["from"]):
        початок = ПФ._дата(в["from"])
        кінець = ПФ._дата(в["to"])
        if групи and початок <= ПФ._дата(групи[-1]["to"]):
            г = групи[-1]
            г["to"] = max(г["to"], в["to"])
            г["windows"] += 1
            г["max_single_window_sum_mm"] = max(
                г["max_single_window_sum_mm"], в["sum_mm"])
            continue
        групи.append({"from": в["from"], "to": кінець.isoformat(),
                      "windows": 1,
                      "max_single_window_sum_mm": в["sum_mm"]})
    for г in групи:
        г["overlapping_window_sums_were_not_added"] = True
        г["one_rain_is_one_observation_not_several"] = True
    return групи


def сітка_чутливості(добові, від, до):
    """15/20/30 мм × 1/2/3 доби · поруч із головним відображенням."""
    сітка = []
    for поріг in ПОРОГИ_ММ:
        for тривалість in ТРИВАЛОСТІ:
            усі, придатні, недопущені = вікна(добові, від, до, поріг,
                                              тривалість)
            гр = кластери(придатні)
            сітка.append({
                "threshold_mm": поріг,
                "duration_days": тривалість,
                "is_the_main_display": (поріг == ГОЛОВНИЙ_ПОРІГ_ММ
                                        and тривалість == ГОЛОВНА_ТРИВАЛІСТЬ),
                "windows_read": sum(1 for в in усі
                                    if в["state"] == "WINDOW_READ"),
                "windows_inadmissible_missing_day": недопущені,
                "qualifying_windows": len(придатні),
                "independent_rain_clusters": len(гр),
                "clusters": гр,
            })
    return сітка


def відносно_сівби(добові, дата_сівби, поріг_мм=ГОЛОВНИЙ_ПОРІГ_ММ,
                   тривалість=ГОЛОВНА_ТРИВАЛІСТЬ):
    """Три РІЗНІ вікна відносно `S` · §6 п.3, і вони не зливаються.

    Дощ ПІСЛЯ сівби не входить у фактичну інформацію рішення `I0`: на
    дату сівби його ще не було. Він бере участь лише в читанні `S` або
    в історичних траєкторіях для `J`.
    """
    S = (дата_сівби if isinstance(дата_сівби, datetime.date)
         else ПФ._дата(дата_сівби))
    if S is None:
        return {"state": "NO_SOWING_DATE", "module_version": ВЕРСІЯ}
    перед_від = S + datetime.timedelta(days=ДО_СІВБИ[0])
    перед_до = S + datetime.timedelta(days=ДО_СІВБИ[1])
    _, перед, перед_недоп = вікна(добові, перед_від, перед_до, поріг_мм,
                                  тривалість)
    після_від = S + datetime.timedelta(days=ПІСЛЯ_СІВБИ[0])
    після_до = S + datetime.timedelta(days=ПІСЛЯ_СІВБИ[1])
    _, після, після_недоп = вікна(добові, після_від, після_до, поріг_мм,
                                  тривалість)
    дощ_дня = добові.get(S, (None, None, None))[0]
    return {
        "module_version": ВЕРСІЯ,
        "state": "SPLIT_READ",
        "sowing_date": S.isoformat(),
        "threshold_mm": поріг_мм,
        "duration_days": тривалість,
        "before_sowing": {
            "window": [перед_від.isoformat(), перед_до.isoformat()],
            "rain_window_ended_here": len(перед) > 0,
            "qualifying_windows": len(перед),
            "inadmissible_windows": перед_недоп,
            "enters_the_decision_information_I0": True,
        },
        "on_the_sowing_day": {
            "precipitation_mm": (None if дощ_дня is None
                                 else round(float(дощ_дня), 2)),
            "timing_relative_to_the_operation_is_unknown": True,
            "not_declared_known_in_advance": True,
            "why": "часу сівби в межах доби журнал не записує, тому "
                   "фактичний добовий дощ дня сівби не оголошується "
                   "заздалегідь відомим агроному",
        },
        "after_sowing": {
            "window": [після_від.isoformat(), після_до.isoformat()],
            "qualifying_windows": len(після),
            "inadmissible_windows": після_недоп,
            "enters_the_decision_information_I0": False,
            "why": "дощ після сівби на дату рішення ще не існував; він "
                   "бере участь лише в читанні S або в історичних "
                   "траєкторіях для J",
        },
        "the_three_windows_are_not_merged": True,
    }


def сухий_і_тепло(добові, від, до):
    """Сухий проміжок і тепло · БЕЗ вироку про сходи чи зимівлю."""
    найдовший = поточний = 0
    пропущено = є = 0
    тепло0 = 0.0
    день = від
    while день <= до:
        о, t, _ = добові.get(день, (None, None, None))
        if о is None:
            пропущено += 1
            # Пропуск ОБРИВАЄ встановленість довжини проміжку.
            поточний = 0
        else:
            є += 1
            if float(о) > 0.0:
                поточний = 0
            else:
                поточний += 1
                найдовший = max(найдовший, поточний)
        if t is not None:
            тепло0 += max(0.0, float(t))
        день += datetime.timedelta(days=1)
    return {
        "longest_dry_gap_days": найдовший if є else None,
        "days_present": є,
        "days_missing": пропущено,
        "a_missing_day_is_not_a_dry_day": True,
        "heat_sum_base_0_c": round(тепло0, 1) if є else None,
        "heat_base_c": 0.0,
        "why_base_zero": "W05 · робоча база озимих 0 °C. Джерело з "
                         "порогами GDD5 на цю базу НЕ переноситься",
        "survival_coefficient": БЕЗ_КОЕФІЦІЄНТА,
        "no_numeric_emergence_or_overwintering_probability": True,
        "why_no_probability": (
            "встановленого коефіцієнта виживання джерела не дали, тому "
            "«10 або 14 діб сухо → загибель» тут немає. Показано число "
            "проміжку, а не вирок"),
    }


def рік_можливості(добові, рік, вікно, поріг_мм=ГОЛОВНИЙ_ПОРІГ_ММ,
                   тривалість=ГОЛОВНА_ТРИВАЛІСТЬ):
    """ОДИН запис на рік · §6 п.5: чи була погодна можливість.

    Для до десяти послідовних дат сівби в межах джерельного вікна
    рахується, скільком із них погода давала старт. Агрегат — за
    РОКАМИ, не за перекритими вікнами.
    """
    межі = ПФ.рік_вікна(вікно, рік)
    if межі is None:
        return {"year": рік, "state": ПФ.НЕ_РОЗМІЩЕНЕ}
    початок, кінець = межі
    дати_сівби = []
    день = початок
    while день <= кінець and len(дати_сівби) < ДАТ_СІВБИ_МАКС:
        дати_сівби.append(день)
        день += datetime.timedelta(days=1)
    з_можливістю, недопущені = 0, 0
    for S in дати_сівби:
        перед_від = S + datetime.timedelta(days=ДО_СІВБИ[0])
        перед_до = S + datetime.timedelta(days=ДО_СІВБИ[1])
        _, придатні, недоп = вікна(добові, перед_від, перед_до, поріг_мм,
                                   тривалість)
        недопущені += недоп
        if придатні:
            з_можливістю += 1
    тепло = сухий_і_тепло(добові, початок, кінець)
    усього_діб = (кінець - початок).days + 1
    return {
        "year": рік,
        "state": "YEAR_READ",
        "window_id": вікно.get("window_id"),
        "window": [початок.isoformat(), кінець.isoformat()],
        "window_days_total": усього_діб,
        "sowing_dates_tested": len(дати_сівби),
        # ОБМЕЖЕННЯ ВИДИМЕ. §6 п.5 просить «вікно до 10 послідовних дат
        # сівби», тому довше джерельне вікно обрізається. Без цього
        # прапорця широке `DT02` і вузьке `DT04` виглядали б однаково
        # перевіреними, хоча в першому перевірено лише початок.
        "dates_tested_were_capped": усього_діб > ДАТ_СІВБИ_МАКС,
        "why_capped": ("джерельне вікно має %d діб, а конвенція §6 п.5 "
                       "перевіряє до %d послідовних дат сівби, тому "
                       "перевірено лише їх початок"
                       % (усього_діб, ДАТ_СІВБИ_МАКС)
                       if усього_діб > ДАТ_СІВБИ_МАКС else None),
        "sowing_dates_with_a_weather_opportunity": з_можливістю,
        "a_weather_opportunity_existed": з_можливістю > 0,
        "inadmissible_windows": недопущені,
        "longest_dry_gap_days": тепло["longest_dry_gap_days"],
        "heat_sum_base_0_c": тепло["heat_sum_base_0_c"],
        "this_is_one_record_per_year_not_per_overlapping_window": True,
    }


def сигнал(ряд, культура, вікно_ід, роки, дата_сівби=None):
    """Повний сигнал старту · вікна джерела, сітка, роки, n/N РОКІВ."""
    вікно = ПФ.ВІКНА.get(вікно_ід)
    базове = {
        "module_version": ВЕРСІЯ,
        "window_id": вікно_ід,
        "main_display": {"threshold_mm": ГОЛОВНИЙ_ПОРІГ_ММ,
                         "duration_days": ГОЛОВНА_ТРИВАЛІСТЬ},
        "main_display_is_a_processing_convention": True,
        "why_convention": (
            "«≥20 мм за дві послідовні доби» — обрана координатором "
            "конвенція для перевірки повідомленого Власником орієнтира, "
            "НЕ науково доведений оптимум і НЕ поправка до книги"),
        "daily_totals_do_not_prove_hourly_intensity": True,
        "no_guaranteed_emergence_label": True,
        "this_signal_alone_does_not_activate_G9": True,
        "why_not_G9": (
            "G9 вимагає ПРИДАТНОГО правила, що пов'язує цей сигнал із "
            "ризиком неповного встановлення. Сам сигнал такого правила "
            "не створює"),
        "creates_no_delta_y_and_no_money": True,
    }
    if вікно is None or вікно.get("crop") != ПФ.РІПАК:
        return dict(базове, state="WINDOW_IS_NOT_A_RAPE_SOWING_WINDOW",
                    why="цей сигнал оголошений для вікон сівби озимого "
                        "ріпаку; інші вікна тут не читаються")
    добові = _ряд_у_словник(ряд)
    if not добові:
        return dict(базове, state=НЕМА_РЯДУ)
    записи = [рік_можливості(добові, р, вікно) for р in роки]
    прочитані = [з for з in записи if з.get("state") == "YEAR_READ"]
    з_можливістю = [з for з in прочитані
                    if з["a_weather_opportunity_existed"]]
    результат = dict(
        базове,
        state="SIGNAL_READ",
        window=вікно,
        years=записи,
        N_years=len(прочитані),
        n_years_with_a_weather_opportunity=len(з_можливістю),
        aggregation_is_over_years_not_over_overlapping_windows=True,
    )
    if дата_сівби is not None:
        S = (дата_сівби if isinstance(дата_сівби, datetime.date)
             else ПФ._дата(дата_сівби))
        результат["relative_to_the_recorded_sowing_date"] = відносно_сівби(
            добові, дата_сівби)
        if S is not None:
            результат["sensitivity_grid"] = сітка_чутливості(
                добові,
                S + datetime.timedelta(days=ДО_СІВБИ[0]),
                S + datetime.timedelta(days=ПІСЛЯ_СІВБИ[1]))
            результат["after_sowing_dry_and_heat"] = сухий_і_тепло(
                добові, S + datetime.timedelta(days=1),
                S + datetime.timedelta(days=ПІСЛЯ_СІВБИ[1]))
    return результат


def рейтинг_вікон(ряд, роки, вікна_ід):
    """Джерельні вікна `DT` ПОРУЧ · широке й вузьке не усереднюються.

    §6 п.6: ранжувати за погодною підтримкою й осіннім розвитком
    ОКРЕМО, без довільної суми балів. Кілька непереважених вікон
    лишаються альтернативами; єдиного оптимального тут не вигадують.
    """
    рядки = []
    for ід in вікна_ід:
        с = сигнал(ряд, ПФ.РІПАК, ід, роки)
        if с.get("state") != "SIGNAL_READ":
            рядки.append({"window_id": ід, "state": с.get("state")})
            continue
        N = с["N_years"]
        рядки.append({
            "window_id": ід,
            "state": "RANKED",
            "N_years": N,
            "n_years_with_a_weather_opportunity":
                с["n_years_with_a_weather_opportunity"],
            "weather_support_share": (None if not N else
                                      round(с["n_years_with_a_weather_"
                                              "opportunity"] / N, 3)),
            "autumn_development_is_reported_separately": True,
            "autumn_development_heat_sums": [
                {"year": з["year"], "heat_sum_base_0_c":
                 з.get("heat_sum_base_0_c")}
                for з in с["years"] if з.get("state") == "YEAR_READ"],
        })
    return {
        "module_version": ВЕРСІЯ,
        "windows": рядки,
        "a_broad_allowable_and_a_narrow_advisory_window_are_not_averaged":
            True,
        "no_arbitrary_score_sum_was_formed": True,
        "weather_support_and_autumn_development_are_ranked_separately": True,
        "several_unbeaten_windows_remain_alternatives": True,
        "no_single_optimal_window_was_invented": True,
        "out_of_year_validation_state":
            "NOT_PERFORMED_SO_NO_WINDOW_IS_CALLED_CHOSEN_BY_HISTORY",
        "why_out_of_year": (
            "§6 п.8 · назвати вікно «обраним за історією» можна лише "
            "після rolling-origin перевірки: вибір на попередніх роках, "
            "оцінка на наступному. Доки її немає, це описові погодні "
            "кандидати"),
    }


# ── ТРИГЕР `G9` · ІЗ ФАКТІВ І ПРАВИЛА, НЕ З РУЧНОГО ПРАПОРЦЯ ─────────────
#
# ЩО БУЛО. `застосувати_поправки` читала `establishment_risk_defensible`
# із контексту, а контекст її ніколи не заповнював. Поле лишалося
# `None`, тому `G9` не спрацьовувала НІКОЛИ — і спрацьовувала лише там,
# де тест ставив прапорець рукою. Це саме те, що додаток забороняє:
# «Стан тригера мусить посилатися на факти/правило, не на вручну
# проставлений прапорець у тесті».
#
# ЧОМУ ПОРІГ НЕ ВИГАДАНО. `W11` називає ПОКАЗНИКИ («Опади у вікні
# отримання сходів; тривалість бездощових проміжків») і каже, що ризик
# сходів МОЖЕ активувати `G9` один раз. Числа, за яким ризик стає
# обґрунтованим, `W11` не дає, і вигадати його тут нікому не дозволено.
#
# ЄДИНИЙ ВИПАДОК БЕЗ ПОРОГА — ПОВНА ВІДСУТНІСТЬ ПОКАЗНИКА. Коли вікно
# сходів прочитане ПОВНІСТЮ і опадів у ньому РІВНО нуль, показник `W11`
# стоїть на своєму дні, і це не поріг, а відсутність явища. Будь-який
# дощ, менший за «якийсь поріг», лишає ризик НЕВСТАНОВЛЕНИМ: назвати
# 9 мм недостатніми означало б завести межу, якої в книзі немає.
#
# І ЦЕ ЧИТАННЯ `S`, НЕ `J`. Дощ після сівби на дату рішення не існував,
# тому в читанні `J` ризик встановлення лишається невідомим завжди.
РИЗИК_ОБҒРУНТОВАНИЙ = "ESTABLISHMENT_RISK_IS_DEFENSIBLE_ZERO_RAIN_IN_THE_WINDOW"
РИЗИК_НЕ_ВСТАНОВЛЕНО = "ESTABLISHMENT_RISK_NOT_ESTABLISHED_NO_THRESHOLD_IN_W11"
РИЗИК_ЗНЯТО = "A_QUALIFYING_RAIN_WINDOW_EXISTS_IN_THE_EMERGENCE_WINDOW"
РИЗИК_НЕ_В_J = "POST_SOWING_RAIN_IS_NOT_KNOWN_AT_THE_DECISION_DATE"


def ризик_встановлення(ряд, дата_сівби, читання="S_ACTUAL_SEASON"):
    """`(True/False/None, журнал)` · тригер `G9` із фактів вікна сходів."""
    базове = {"module_version": ВЕРСІЯ, "rule": "W11",
              "reading": читання,
              "no_threshold_was_invented": True,
              "why_rule": "W11 · «Опади у вікні отримання сходів; "
                          "тривалість бездощових проміжків»; «Ризик "
                          "сходів може активувати G9 +15% один раз»"}
    if читання != "S_ACTUAL_SEASON":
        return None, dict(базове, state=РИЗИК_НЕ_В_J,
                          why="дощ після сівби на дату рішення ще не "
                              "існував, тому в читанні рішення ризик "
                              "встановлення невідомий за визначенням")
    S = (дата_сівби if isinstance(дата_сівби, datetime.date)
         else ПФ._дата(дата_сівби))
    if S is None:
        return None, dict(базове, state="NO_SOWING_DATE")
    добові = _ряд_у_словник(ряд)
    if not добові:
        return None, dict(базове, state=НЕМА_РЯДУ)
    від = S
    до = S + datetime.timedelta(days=ПІСЛЯ_СІВБИ[1])
    сума, пропущено, є = 0.0, 0, 0
    день = від
    while день <= до:
        о = добові.get(день, (None, None, None))[0]
        if о is None:
            пропущено += 1
        else:
            є += 1
            сума += float(о)
        день += datetime.timedelta(days=1)
    журнал = dict(
        базове,
        emergence_window=[від.isoformat(), до.isoformat()],
        precipitation_mm=round(сума, 2) if є else None,
        days_present=є, days_missing=пропущено,
        window_fully_read=(пропущено == 0),
    )
    if пропущено:
        return None, dict(журнал, state=РИЗИК_НЕ_ВСТАНОВЛЕНО,
                          why="у вікні сходів є пропущені доби, тому "
                              "«опадів рівно нуль» підтвердити нічим")
    _, придатні, _ = вікна(добові, від, до, ГОЛОВНИЙ_ПОРІГ_ММ,
                           ГОЛОВНА_ТРИВАЛІСТЬ)
    if придатні:
        return False, dict(журнал, state=РИЗИК_ЗНЯТО,
                           qualifying_windows=len(придатні),
                           why="у вікні сходів є придатне дощове вікно "
                               "головного відображення")
    if сума == 0.0:
        return True, dict(журнал, state=РИЗИК_ОБҒРУНТОВАНИЙ,
                          why="вікно сходів прочитане повністю, і опадів "
                              "у ньому РІВНО нуль. Це не поріг, а "
                              "відсутність самого показника W11")
    return None, dict(журнал, state=РИЗИК_НЕ_ВСТАНОВЛЕНО,
                      why="опади у вікні сходів є (%.2f мм), але числа, "
                          "за яким вони стають недостатніми, W11 не дає. "
                          "Назвати їх недостатніми означало б завести "
                          "межу, якої в книзі немає" % сума)
