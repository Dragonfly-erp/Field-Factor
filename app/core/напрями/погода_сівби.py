# -*- coding: utf-8 -*-
"""D2 E3 · погодний контекст строку: ЦІЛІ роки, відсічка знань, покриття.

ЩО РОБИТЬ ЦЕЙ МОДУЛЬ. Відповідає на три фактичні питання про погодний
ряд поля:

    1. які календарні роки ряду ПОВНІ, а де саме пропуски;
    2. які з них були відомі НА ДАТУ РІШЕННЯ про сівбу;
    3. які горизонти 3–10 повних сезонів узагалі є кандидатами.

ЧОГО ВІН НЕ РОБИТЬ, І ЦЕ ГОЛОВНЕ. Не має жодного агрономічного порога:
ні температури старту, ні теплових сум, ні меж вікна, ні критерію
стійкості. Тому він не називає ні робочий горизонт, ні біологічний
сезон, ні клас J — усе це потребує ПРИЙНЯТОГО культурного профілю, і
без нього тут стоїть названа відмова, а не замовчування.

ДВА ПРАВИЛА, ЯКІ МОДУЛЬ ТРИМАЄ ФІЗИЧНО.

    ЦІЛІ РОКИ. Назовні йдуть посилання на справжні роки, і ніколи —
    «типовий рік», зшитий із медіан окремих днів. Такий рік втрачає
    чергування дощів і спеки, а виглядає як спостереження.

    ВІДСІЧКА ЗНАНЬ. Для оцінки обґрунтованості рішення беруться лише
    роки, що закінчились СТРОГО до дати цього рішення. Погоду, яка
    сталася після сівби, агроному не приписуємо.

Та сама відсічка для фазових вікон уже реалізована в
`погода_фази.передсівна_кліматологія`; тут вона застосована до цілих
календарних років, і індекс дат узятий звідти ж, щоб у продукті не
з'явилось другого визначення «якого року цей день».
"""
import datetime
import math

from app.core.напрями import погода_фази as ФАЗИ
from app.core.напрями import профіль_сівби as ПРОФ
from app.core import кухня_сівби as КС


def числові_роки(ряд_точки):
    """Normalize the existing daily carrier without interpolation or new facts."""
    source = ряд_точки or {}
    dates = source.get("дати") or []
    series = source.get("ряди") or {}
    columns = {
        "tmean": "temperature_2m_mean (°C)",
        "tmin": "temperature_2m_min (°C)",
        "tmax": "temperature_2m_max (°C)",
        "rain": "precipitation_sum (mm)",
    }
    years, seen = {}, set()
    for i, raw in enumerate(dates):
        day = _календарний(raw)
        if day is None:
            raise ValueError("INVALID_WEATHER_DATE")
        if day in seen:
            raise ValueError("DUPLICATE_WEATHER_DAY")
        seen.add(day)
        row = {"date": day.isoformat()}
        for key, column in columns.items():
            values = series.get(column) or []
            value = values[i] if i < len(values) else None
            row[key] = float(value) if _придатне(value) else None
        years.setdefault(day.year, []).append(row)
    from .розрахунок_сівби import FrozenWeatherYear
    return {year: FrozenWeatherYear(rows) for year, rows in years.items()}

ВЕРСІЯ = "d2-sowing-weather/v1.0"

# Горизонти, які Власник назвав кандидатами (OD-11, документ 01 §4).
# Це перелік того, ЩО досліджувати, а не вибір. Числа — з кухні «як є в коді» (Р5-3, коміт (а) К.5):
# `кухня_сівби`, ЯЄ-СІВ-030, ЯЄ-СІВ-031.
МІН_ГОРИЗОНТ = КС.значення("ЯЄ-СІВ-030")
МАКС_ГОРИЗОНТ = КС.значення("ЯЄ-СІВ-031")

БЕЗ_РЯДУ = "NO_DAILY_SERIES_FOR_THIS_POINT"
БЕЗ_ДАТИ_РІШЕННЯ = "NO_DECISION_DATE"
БЕЗ_ПОВНИХ_РОКІВ = "NO_COMPLETE_YEAR_BEFORE_THE_DECISION_DATE"
ГОРИЗОНТИ_Є = "HORIZON_CANDIDATES_ENUMERATED"
СЕЗОН_БЕЗ_ПРОФІЛЮ = "BIOLOGICAL_SEASON_NEEDS_AN_APPROVED_PROFILE_WINDOW"
ВИБІР_БЕЗ_КРИТЕРІЮ = "HORIZON_CHOICE_NEEDS_AN_ACCEPTED_STABILITY_CRITERION"
J_БЕЗ_ПРОФІЛЮ = "J_VERDICT_NEEDS_AN_APPROVED_PROFILE"


def _дата(значення):
    if isinstance(значення, datetime.date):
        return значення
    return ФАЗИ._дата(значення)


def _довжина_року(рік):
    високосний = рік % 4 == 0 and (рік % 100 != 0 or рік % 400 == 0)
    return 366 if високосний else 365


def _календарний(значення):
    """Справжній календарний день або `None`.

    Рядок виду `2024-02-30` має форму дати, але такого дня немає, і
    зараховувати його як присутню добу не можна.
    """
    if isinstance(значення, datetime.date):
        return значення
    текст = str(значення or "")[:10]
    частини = текст.split("-")
    if len(частини) != 3 or not all(ч.isdigit() for ч in частини):
        return None
    try:
        return datetime.date(int(частини[0]), int(частини[1]),
                             int(частини[2]))
    except ValueError:
        return None


def _придатне(значення):
    """Чи значення показника взагалі є числом, яке можна читати."""
    if значення is None or isinstance(значення, bool):
        return False
    try:
        return math.isfinite(float(значення))
    except (TypeError, ValueError):
        return False


def покриття_ряду(ряд_точки, потрібні_показники=None):
    """Повнота ряду по календарних роках · факт, не оцінка.

    ДВІ РІЗНІ ПОВНОТИ, ЯКІ НЕ ЗЛИВАЮТЬСЯ.

        календар    — чи є в році стільки РІЗНИХ СПРАВЖНІХ діб, скільки
                      він має;
        показники   — чи присутні потрібні показники і чи їхні значення
                      взагалі читаються як числа.

    Перша редакція рахувала добу за префіксом рядка, тому 365 копій
    одного дня робили рік «повним», а `2024-02-30` зараховувалась як
    присутня доба. І коли набір показників був порожній, рік ставав
    повним із самого календаря — тобто «немає чого бракувати» читалось як
    готовність. Тепер доби унікальні й справжні, непридатне значення не
    є присутнім, а без ОГОЛОШЕНОГО переліку потрібних показників
    готовність не встановлюється взагалі.
    """
    вміст = ряд_точки or {}
    дати = list(вміст.get("дати") or ())
    ряди = dict(вміст.get("ряди") or {})
    потрібні = tuple(потрібні_показники or ())
    якщо_оголошені = bool(потрібні)
    if not дати:
        return {"state": БЕЗ_РЯДУ, "years": {}, "indicators": [],
                "required_indicators": list(потрібні),
                "required_indicators_declared": якщо_оголошені,
                "a_gap_is_never_read_as_a_zero": True,
                "complete_years": []}
    за_роком, дублі, непридатні_дати = {}, 0, 0
    бачені = set()
    for індекс, значення in enumerate(дати):
        день = _календарний(значення)
        if день is None:
            непридатні_дати += 1
            continue
        if день in бачені:
            дублі += 1
            continue
        бачені.add(день)
        за_роком.setdefault(день.year, []).append(індекс)
    відсутні_показники = [п for п in потрібні if п not in ряди]
    роки = {}
    for рік, індекси in sorted(за_роком.items()):
        непридатні = {}
        for показник in потрібні:
            значення = ряди.get(показник)
            if значення is None:
                continue
            погані = sum(1 for і in індекси
                         if і >= len(значення) or not _придатне(значення[і]))
            if погані:
                непридатні[показник] = погані
        очікувано = _довжина_року(рік)
        календар = len(індекси) == очікувано
        показники_повні = (якщо_оголошені and not відсутні_показники
                           and not непридатні)
        роки[рік] = {
            "distinct_valid_days_present": len(індекси),
            "days_expected": очікувано,
            "missing_days": max(0, очікувано - len(індекси)),
            "unusable_values_by_indicator": непридатні,
            "calendar_complete": календар,
            "required_indicators_complete": показники_повні,
            "complete": bool(календар and показники_повні),
        }
    return {
        "state": "READ",
        "indicators": sorted(ряди),
        "required_indicators": list(потрібні),
        "required_indicators_declared": якщо_оголошені,
        "required_indicators_absent_from_the_series": відсутні_показники,
        "duplicate_dates_ignored": дублі,
        "invalid_dates_ignored": непридатні_дати,
        "first_date": str(дати[0]),
        "last_date": str(дати[-1]),
        "years": роки,
        "calendar_complete_years": sorted(
            р for р, з in роки.items() if з["calendar_complete"]),
        "complete_years": sorted(р for р, з in роки.items() if з["complete"]),
        "an_empty_indicator_set_is_not_readiness": True,
        "why": ("без оголошеного переліку потрібних показників повнота "
                "календаря не робить погодний сценарій готовим"),
        "a_gap_is_never_read_as_a_zero": True,
    }


def придатні_роки(ряд_точки, дата_рішення, потрібні_показники=None):
    """Повні роки, що закінчились СТРОГО до дати рішення.

    Сезон, у якому приймали рішення, сюди не входить за визначенням: це
    і є відсічка знань. Роки після рішення не входять теж.
    """
    покриття = покриття_ряду(ряд_точки, потрібні_показники)
    рішення = _дата(дата_рішення)
    основа = {
        "decision_date": (рішення.isoformat() if рішення else None),
        "only_years_that_ended_before_the_decision_are_used": True,
        "the_season_of_the_decision_is_excluded_by_definition": True,
        "no_weather_after_the_decision_is_attributed_to_the_agronomist": True,
    }
    if покриття["state"] != "READ":
        return dict(основа, state=покриття["state"], years=[])
    if рішення is None:
        return dict(основа, state=БЕЗ_ДАТИ_РІШЕННЯ, years=[],
                    why=("без дати рішення не можна відділити відоме до "
                         "сівби від того, що сталося потім"))
    придатні = [р for р in покриття["complete_years"]
                if datetime.date(р, 12, 31) < рішення]
    return dict(основа,
                state=("READ" if придатні else БЕЗ_ПОВНИХ_РОКІВ),
                years=придатні,
                complete_years_in_the_series=покриття["complete_years"],
                years_excluded_by_the_cutoff=[
                    р for р in покриття["complete_years"]
                    if р not in придатні])


def горизонти(роки, мін=МІН_ГОРИЗОНТ, макс=МАКС_ГОРИЗОНТ):
    """Кандидати горизонтів 3–10 повних років · перелік, не вибір.

    Кожен кандидат несе СПИСОК своїх років. Жодного усередненого року
    тут не з'являється й не може з'явитись: назовні йдуть самі роки.
    """
    впорядковані = sorted(роки or ())
    кандидати = []
    for n in range(мін, макс + 1):
        if len(впорядковані) < n:
            continue
        вибірка = впорядковані[-n:]
        кандидати.append({"length": n, "years": вибірка,
                          "from": вибірка[0], "to": вибірка[-1]})
    return {
        "module_version": ВЕРСІЯ,
        "candidate_horizons": кандидати,
        "longest_available": кандидати[-1]["length"] if кандидати else None,
        "these_are_candidates_not_a_choice": True,
        "whole_years_only_no_synthetic_median_year": True,
        "why_no_median_year": ("медіани окремих днів, зшиті в «типовий рік», "
                               "втрачають чергування дощів і спеки, але "
                               "виглядають як спостереження"),
        "a_horizon_is_never_chosen_by_the_largest_money": True,
    }


БЕЗ_МЕТЕОТОЧКИ = "FIELD_HAS_NO_DECLARED_WEATHER_POINT"
ТОЧКА_БЕЗ_РЯДУ = "DECLARED_WEATHER_POINT_HAS_NO_DAILY_SERIES"


def ряд_поля(реєстр_поля, добові_ряди, поле=None):
    """Добовий ряд САМЕ ЦЬОГО поля · через оголошену метеоточку реєстру.

    НАВІЩО ОКРЕМА ФУНКЦІЯ. Погодний контекст рахується на ряді, а ряд
    належить метеоточці, не полю. Якщо кожен виклик сам вирішує, де взяти
    цю прив'язку, рано чи пізно хтось візьме «першу точку» або середнє по
    господарству — і погода поля стане погодою сусіда. Тут прив'язка одна:
    `метеоточка_id` із реєстру полів. Немає її — названа відмова, а не
    підстановка.
    """
    запис = реєстр_поля if isinstance(реєстр_поля, dict) else {}
    точка = запис.get("метеоточка_id")
    основа = {"module_version": ВЕРСІЯ, "canonical_field_id": поле,
              "weather_point": точка,
              "distance_km": запис.get("відстань_до_метеоточки_км"),
              "the_nearest_point_is_never_guessed": True}
    if not точка:
        return dict(основа, state=БЕЗ_МЕТЕОТОЧКИ, series=None,
                    why=("у реєстрі цього поля метеоточка не оголошена; "
                         "брати першу або середню по господарству не можна"))
    ряд = (добові_ряди or {}).get(точка)
    if not ряд:
        return dict(основа, state=ТОЧКА_БЕЗ_РЯДУ, series=None,
                    why="оголошена метеоточка не має добового ряду")
    return dict(основа, state="READ", series=ряд)


def контекст(ряд_точки, дата_рішення, культура=None, метеоточка=None,
             потрібні_показники=None):
    """Повний погодний контекст строку для цієї точки й дати рішення.

    Біологічний сезон і вибір робочого горизонту тут НЕ формуються:
    перший потребує вікна прийнятого культурного профілю, другий —
    прийнятого критерію стійкості. Обидві відмови названі, і залежна
    частина зупинена саме одна, а не весь контекст.
    """
    покриття = покриття_ряду(ряд_точки, потрібні_показники)
    придатні = придатні_роки(ряд_точки, дата_рішення, потрібні_показники)
    кандидати = горизонти(придатні.get("years") or ())
    дозвіл_j = (ПРОФ.дозвіл(культура, "J") if культура
                else {"allowed": False, "state": "NO_CROP_GIVEN"})
    return {
        "module_version": ВЕРСІЯ,
        "weather_point": метеоточка,
        "crop": культура,
        "series_coverage": покриття,
        "admissible_years": придатні,
        "horizons": кандидати,
        # ── ЧОГО ТУТ НЕМА, І ЧОМУ ────────────────────────────────────────
        "biological_season": {
            "state": СЕЗОН_БЕЗ_ПРОФІЛЮ,
            "why": ("межі біологічного сезону — параметр культурного "
                    "профілю; для озимих сезон охоплює осінь і наступну "
                    "весну, і ці межі не вигадуються тут"),
            "what_would_establish_it": "прийняте вікно профілю культури",
        },
        "working_horizon": {
            "state": ВИБІР_БЕЗ_КРИТЕРІЮ,
            "why": ("правило «найдовший горизонт, що залишає практично той "
                    "самий висновок» потребує прийнятого критерію "
                    "практичної однаковості; інакше вибір був би довільним"),
            "candidates_are_available": bool(кандидати["candidate_horizons"]),
        },
        "j_verdict": {
            "state": J_БЕЗ_ПРОФІЛЮ if not дозвіл_j.get("allowed") else "OPEN",
            "profile_gate": дозвіл_j,
            "why": ("клас CORE/ACCEPTABLE/OUTSIDE потребує прийнятого "
                    "числового профілю; без нього нормативний присуд не "
                    "друкується"),
        },
        "feature_distributions": {
            "state": СЕЗОН_БЕЗ_ПРОФІЛЮ,
            "why": ("біологічно суттєві ознаки — дати придатного теплового "
                    "режиму, ризик заморозків, доступне тепло — визначає "
                    "профіль; без нього будь-яка «ознака» була б нашим "
                    "власним порогом"),
        },
        "numeric_eligibility": "NOT_EVALUATED",
        "this_module_has_no_agronomic_threshold": True,
        "no_delta_y_and_no_money_is_produced_here": True,
    }


def специфікація():
    return {
        "module_version": ВЕРСІЯ,
        "answers": ["повнота ряду по роках", "які роки відомі на дату рішення",
                    "які горизонти 3–10 є кандидатами"],
        "never_answers": ["який горизонт робочий", "де межі біологічного "
                          "сезону", "який клас J", "скільки це коштувало"],
        "invariants": [
            "цілі роки, ніколи зшитий медіанний рік",
            "відсічка знань за датою рішення",
            "пропуск у ряді не стає нулем",
            "горизонт не обирається за найбільшою гривнею",
        ],
        "horizon_candidates": [МІН_ГОРИЗОНТ, МАКС_ГОРИЗОНТ],
    }
