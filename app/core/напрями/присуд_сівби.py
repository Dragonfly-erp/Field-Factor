# -*- coding: utf-8 -*-
"""D2 · присуд своєчасності `J` · КЛАСИФІКАТОР, ЯКИЙ НІЧОГО НЕ ВИГАДУЄ.

ЩО ЦЕ. Один крок: межі вікна з погодного ряду за ОГОЛОШЕНИМИ
параметрами профілю — і клас фактичної дати відносно цих меж.

ЧОГО ТУТ НЕМАЄ, І ЧОМУ. Жодного порога, жодної тривалості, жодного
правила агрегування, жодного календарного діапазону кандидатів. Усе це —
параметри профілю. Немає параметра — названа відмова з його іменем, а не
«типове» значення. Саме так ламається найтихіший спосіб підмінити
погодження: один «очевидний» дефолт, якого ніхто не підписував.

ДВА РЕЖИМИ, І ВОНИ НЕ ЗМІШУЮТЬСЯ.

    виробничий   — параметри приходять ЛИШЕ через `профіль_сівби.числа`,
                   тобто через ворота з носієм погодження Власника.
    дослідницький — параметри передають прямо, і тоді результат несе
                   `status` джерела параметрів і прапорець
                   `is_not_a_production_verdict`. Такий присуд не
                   активує профілю й не стає числом продукту.

ЧОМУ МЕЖІ СТОЯТЬ НА ГОРИЗОНТІ, А НЕ НА СЕЗОНІ РІШЕННЯ. Погода сезону, у
якому сіють, на дату рішення невідома. Тому межі рахуються на повних
роках горизонту, що закінчились до рішення, а фактична дата порівнюється
з ними. Жодного «типового року» не зшивається: кожен рік горизонту дає
власну величину, і агрегат оголошений параметром.
"""
import datetime
import math

from app.core.напрями import профіль_сівби as ПРОФ

ВЕРСІЯ = "d2-sowing-verdict/v1.0"

ЯДРО = "CORE"
ДОПУСТИМО = "ACCEPTABLE"
ПОЗА = "OUTSIDE"
НЕВІДОМО = "UNKNOWN"

ВОРОТА_ЗАКРИТІ = "PROFILE_PATHWAY_NOT_APPROVED"
БЕЗ_ПАРАМЕТРА = "PROFILE_PARAMETER_IS_NOT_DECLARED"
ФОРМА_НЕВІДОМА = "BIOLOGICAL_FORM_IS_NOT_DECLARED"
БЕЗ_РЯДУ = "NO_DAILY_SERIES"
БЕЗ_ПОКАЗНИКА = "REQUIRED_INDICATOR_IS_ABSENT_FROM_THE_SERIES"
БЕЗ_РОКІВ = "NO_COMPLETE_HORIZON_YEARS"
БЕЗ_ПЕРЕТИНУ = "THE_THERMAL_THRESHOLD_IS_NEVER_REACHED_IN_THIS_YEAR"
БЕЗ_ОСІННЬОГО_КІНЦЯ = "THE_END_OF_AUTUMN_WARMTH_IS_NOT_REACHED_IN_THIS_YEAR"
МЕЖІ_ВСТАНОВЛЕНО = "BOUNDARIES_ESTABLISHED"
БЕЗ_ДАТИ = "NO_FACTUAL_SOWING_DAY"

ЗИМОВА = "WINTER"
ЯРА = "SPRING"

ЧИСЛОВИЙ = "NUMBER"
ДОБИ = "WHOLE_DAYS"                    # ціле ≥ 0
ДОБИ_ДОДАТНІ = "POSITIVE_WHOLE_DAYS"   # ціле ≥ 1
ДЕНЬ_РОКУ = "DAY_OF_YEAR"
ТЕКСТОВИЙ = "NON_EMPTY_TEXT"
ФОРМА = "BIOLOGICAL_FORM"
АГРЕГАТ = "AGGREGATION"
ДІАПАЗОН = "MONTH_DAY_RANGE"
ПРАВИЛО = "AUTUMN_END_RULE"

# ТИП КОЖНОГО ПАРАМЕТРА ОГОЛОШЕНИЙ. Перевіряти лише присутність було
# мало: `core_days_after_t = 10.0` проходило перевірку, а потім
# `_ціле` віддавало None, і `or 0` робило ядро одноденним. Тихий нуль
# замість названої відмови — рівно те, чого цей модуль не має робити.
# Так само `stable_days = 0` вимикав вимогу стабільності перетину.
ПОТРІБНІ_СПІЛЬНІ = {
    "biological_form": ФОРМА, "indicator": ТЕКСТОВИЙ,
    "aggregation": АГРЕГАТ, "candidate_days": ДІАПАЗОН,
}
ПОТРІБНІ_ЗИМОВІ = {
    "gdd_base": ЧИСЛОВИЙ, "gdd_min_tolerance": ЧИСЛОВИЙ,
    "gdd_core_low": ЧИСЛОВИЙ, "gdd_core_high": ЧИСЛОВИЙ,
    "gdd_max_tolerance": ЧИСЛОВИЙ, "autumn_end_rule": ПРАВИЛО,
}
ПОТРІБНІ_ОСІНЬ = {
    "mean_below_c": ЧИСЛОВИЙ, "consecutive_days": ДОБИ_ДОДАТНІ,
    "after_doy": ДЕНЬ_РОКУ,
}
ПОТРІБНІ_ЯРІ = {
    "t_acceptable_c": ЧИСЛОВИЙ, "t_core_c": ЧИСЛОВИЙ,
    "core_days_after_t": ДОБИ, "late_tolerance_days": ДОБИ,
    "stable_days": ДОБИ_ДОДАТНІ,
}
АГРЕГАТИ = ("MEDIAN", "MEAN")


def _число(значення):
    return (значення if isinstance(значення, (int, float))
            and not isinstance(значення, bool)
            and math.isfinite(значення) else None)


def _ціле(значення):
    return (значення if isinstance(значення, int)
            and not isinstance(значення, bool) else None)


def _дата(значення):
    if isinstance(значення, datetime.date):
        return значення
    try:
        return datetime.date.fromisoformat(str(значення)[:10])
    except (TypeError, ValueError):
        return None


def _місяць_день(значення):
    """`"08-01"` → (8, 1). Нічого не домислює."""
    частини = str(значення or "").split("-")
    if len(частини) != 2:
        return None
    try:
        місяць, день = int(частини[0]), int(частини[1])
    except ValueError:
        return None
    if not (1 <= місяць <= 12 and 1 <= день <= 31):
        return None
    return місяць, день


def _годиться(значення, тип):
    """Чи відповідає значення параметра оголошеному типу."""
    if тип == ЧИСЛОВИЙ:
        return _число(значення) is not None
    if тип == ДОБИ:
        ціле = _ціле(значення)
        return ціле is not None and ціле >= 0
    if тип == ДОБИ_ДОДАТНІ:
        ціле = _ціле(значення)
        return ціле is not None and ціле >= 1
    if тип == ДЕНЬ_РОКУ:
        ціле = _ціле(значення)
        return ціле is not None and 1 <= ціле <= 366
    if тип == ТЕКСТОВИЙ:
        return isinstance(значення, str) and bool(значення.strip())
    if тип == ФОРМА:
        return значення in (ЗИМОВА, ЯРА)
    if тип == АГРЕГАТ:
        return значення in АГРЕГАТИ
    if тип == ДІАПАЗОН:
        if not isinstance(значення, dict):
            return False
        return all(_місяць_день(значення.get(к)) is not None
                   for к in ("from_month_day", "to_month_day"))
    if тип == ПРАВИЛО:
        return isinstance(значення, dict)
    return False


def проблеми_параметрів(параметри):
    """Параметри, яких немає або які не того типу · кожен на імʼя.

    Повертає `{"missing": [...], "ill_typed": [{"name", "expected"}]}`.
    Жодного значення тут не підставляється: далі йде відмова, а не
    «типове» число.
    """
    п = параметри if isinstance(параметри, dict) else {}
    немає, не_той = [], []

    def перевірити(схема, джерело, префікс=""):
        for імʼя, тип in схема.items():
            значення = (джерело.get(імʼя) if isinstance(джерело, dict)
                        else None)
            повне = префікс + імʼя
            if значення is None:
                немає.append(повне)
            elif not _годиться(значення, тип):
                не_той.append({"name": повне, "expected": тип})

    перевірити(ПОТРІБНІ_СПІЛЬНІ, п)
    форма = п.get("biological_form")
    if форма == ЗИМОВА:
        перевірити(ПОТРІБНІ_ЗИМОВІ, п)
        правило = п.get("autumn_end_rule")
        if isinstance(правило, dict):
            перевірити(ПОТРІБНІ_ОСІНЬ, правило, "autumn_end_rule.")
    elif форма == ЯРА:
        перевірити(ПОТРІБНІ_ЯРІ, п)
    return {"missing": немає, "ill_typed": не_той}


def брак_параметрів(параметри):
    """Імена параметрів, яких бракує АБО які не того типу."""
    проблеми = проблеми_параметрів(параметри)
    return проблеми["missing"] + [з["name"] for з in проблеми["ill_typed"]]


def _агрегат(значення, спосіб):
    числа = sorted(з for з in значення if _число(з) is not None)
    if not числа:
        return None
    if спосіб == "MEAN":
        return sum(числа) / float(len(числа))
    середина = len(числа) // 2
    if len(числа) % 2:
        return float(числа[середина])
    return (числа[середина - 1] + числа[середина]) / 2.0


def _ряд_за_роком(ряд_точки, показник):
    """`{рік: {дата: значення}}` для одного показника. Пропуск — не нуль."""
    вміст = ряд_точки or {}
    дати = list(вміст.get("дати") or ())
    значення = ((вміст.get("ряди") or {}).get(показник)) or []
    за_роком = {}
    for індекс, сира in enumerate(дати):
        день = _дата(сира)
        if день is None or індекс >= len(значення):
            continue
        число = _число(значення[індекс])
        if число is None:
            continue
        за_роком.setdefault(день.year, {})[день] = число
    return за_роком


def _кандидатні_дні(рік, діапазон):
    від = _місяць_день((діапазон or {}).get("from_month_day"))
    до = _місяць_день((діапазон or {}).get("to_month_day"))
    if not (від and до):
        return []
    try:
        початок = datetime.date(рік, від[0], від[1])
        кінець = datetime.date(рік, до[0], до[1])
    except ValueError:
        return []
    if кінець < початок:
        return []
    дні, день = [], початок
    while день <= кінець:
        дні.append(день)
        день += datetime.timedelta(days=1)
    return дні


def _кінець_осені(денні, рік, правило):
    """Перший день, після якого тепло не вертається · за правилом профілю.

    Порожній або неповний ряд не дає кінця осені, і це НЕ те саме, що
    «осінь закінчилась 31 грудня».
    """
    поріг = _число(правило.get("mean_below_c"))
    підряд = _ціле(правило.get("consecutive_days"))
    після = _ціле(правило.get("after_doy"))
    if поріг is None or not підряд or після is None:
        return None
    лічильник, початок, попередній = 0, None, None
    for день in sorted(денні):
        if день.year != рік or день.timetuple().tm_yday < після:
            continue
        if попередній is not None and (день - попередній).days != 1:
            лічильник, початок = 0, None
        попередній = день
        значення = денні.get(день)
        if значення is None:
            лічильник, початок = 0, None
            continue
        if значення < поріг:
            лічильник += 1
            початок = початок or день
            if лічильник >= підряд:
                return початок
        else:
            лічильник, початок = 0, None
    return None


def _gdd_зимове(денні, рік, параметри):
    """GDD від кожного кандидатного дня до кінця осіннього тепла."""
    база = _число(параметри.get("gdd_base"))
    кінець = _кінець_осені(денні, рік, параметри.get("autumn_end_rule") or {})
    if база is None or кінець is None:
        return None, кінець
    накопичення, сума = {}, 0.0
    дні = [д for д in sorted(денні) if д.year == рік and д < кінець]
    # Ідемо назад: GDD(день) = сума приростів від цього дня до кінця осені.
    for день in reversed(дні):
        сума += max(0.0, денні[день] - база)
        накопичення[день] = сума
    return накопичення, кінець


def _перетин_ярий(денні, рік, поріг, стабільних, діапазон=None):
    """Перший день стабільного перетину порога знизу вгору."""
    дні = (_кандидатні_дні(рік, діапазон) if діапазон else
           [д for д in sorted(денні) if д.year == рік])
    for індекс, день in enumerate(дні):
        вікно = дні[індекс:індекс + стабільних]
        if len(вікно) < стабільних:
            return None
        if ((вікно[-1] - день).days == стабільних - 1
                and all(денні.get(д) is not None and денні[д] >= поріг for д in вікно)):
            return день
    return None


def межі(параметри, ряд_точки, роки, рік_цілі=None, статус=None):
    """Межі ядра й допустимої зони для цього профілю, ряду й горизонту.

    Кожен рік горизонту дає власну величину; агрегат — оголошений
    параметром. Результат несе таблицю по роках, тому межу завжди можна
    перерахувати вручну.
    """
    основа = {
        "module_version": ВЕРСІЯ, "status": статус,
        "is_not_a_production_verdict": статус != "APPROVED",
        "horizon_years": sorted(роки or ()),
        "aggregation": (параметри or {}).get("aggregation"),
        "every_year_keeps_its_own_value_no_typical_year_is_stitched": True,
    }
    проблеми = проблеми_параметрів(параметри)
    брак = проблеми["missing"] + [з["name"] for з in
                                  проблеми["ill_typed"]]
    if брак:
        return dict(основа, state=БЕЗ_ПАРАМЕТРА,
                    missing_parameters=брак,
                    absent_parameters=проблеми["missing"],
                    ill_typed_parameters=проблеми["ill_typed"],
                    why="жоден із цих параметрів тут не домислюється")
    п = параметри
    показник = п["indicator"]
    денні_за_роком = _ряд_за_роком(ряд_точки, показник)
    if not денні_за_роком:
        return dict(основа, state=БЕЗ_ПОКАЗНИКА, indicator=показник,
                    why="оголошеного показника немає в добовому ряді")
    роки = [р for р in sorted(роки or ()) if р in денні_за_роком]
    if not роки:
        return dict(основа, state=БЕЗ_РОКІВ,
                    why="жоден рік горизонту не має читаного ряду")
    форма = п["biological_form"]
    по_роках, відмови = [], []
    if форма == ЗИМОВА:
        for рік in роки:
            денні = денні_за_роком[рік]
            накопичення, кінець = _gdd_зимове(денні, рік, п)
            if накопичення is None:
                відмови.append({"year": рік, "why": БЕЗ_ОСІННЬОГО_КІНЦЯ})
                continue
            по_роках.append({
                "year": рік, "autumn_end": кінець.isoformat(),
                "gdd_by_candidate_day": {д.isoformat(): накопичення[д]
                                         for д in _кандидатні_дні(
                                             рік, п["candidate_days"])
                                         if д in накопичення},
            })
    elif форма == ЯРА:
        стабільних = _ціле(п["stable_days"])
        for рік in роки:
            денні = денні_за_роком[рік]
            допустимий = _перетин_ярий(денні, рік,
                                       _число(п["t_acceptable_c"]),
                                       стабільних, п["candidate_days"])
            ядровий = _перетин_ярий(денні, рік, _число(п["t_core_c"]),
                                    стабільних, п["candidate_days"])
            if допустимий is None or ядровий is None:
                відмови.append({"year": рік, "why": БЕЗ_ПЕРЕТИНУ})
                continue
            по_роках.append({
                "year": рік,
                "acceptable_opens_doy": допустимий.timetuple().tm_yday,
                "core_opens_doy": ядровий.timetuple().tm_yday,
            })
    else:
        return dict(основа, state=ФОРМА_НЕВІДОМА, declared_form=форма,
                    why="форма культури — WINTER або SPRING, не домисел")
    if not по_роках:
        return dict(основа, state=БЕЗ_РОКІВ, per_year_refusals=відмови,
                    why="жоден рік горизонту не дав величини")

    рік_цілі = рік_цілі or max(роки)
    спосіб = п["aggregation"]
    if форма == ЗИМОВА:
        # Межі в датах: день належить зоні, якщо агрегований GDD цього
        # календарного дня по роках горизонту потрапляє в смугу.
        смуги = {}
        for рядок in по_роках:
            for день, значення in рядок["gdd_by_candidate_day"].items():
                смуги.setdefault(день[5:], []).append(значення)
        агрегати = {мд: _агрегат(з, спосіб) for мд, з in смуги.items()}
        кандидати = _кандидатні_дні(рік_цілі, п["candidate_days"])
        зони = {}
        for день in кандидати:
            значення = агрегати.get(день.isoformat()[5:])
            if значення is None:
                continue
            if _число(п["gdd_core_low"]) <= значення <= _число(
                    п["gdd_core_high"]):
                зони[день] = ЯДРО
            elif _число(п["gdd_min_tolerance"]) <= значення <= _число(
                    п["gdd_max_tolerance"]):
                зони[день] = ДОПУСТИМО
            else:
                зони[день] = ПОЗА
        ядро = sorted(д for д, з in зони.items() if з == ЯДРО)
        допустимі = sorted(д for д, з in зони.items()
                           if з in (ЯДРО, ДОПУСТИМО))
        return dict(
            основа, state=МЕЖІ_ВСТАНОВЛЕНО, biological_form=форма,
            target_year=рік_цілі, per_year=по_роках,
            per_year_refusals=відмови,
            aggregated_gdd_by_month_day=агрегати,
            core_from=(ядро[0].isoformat() if ядро else None),
            core_to=(ядро[-1].isoformat() if ядро else None),
            acceptable_from=(допустимі[0].isoformat() if допустимі else None),
            acceptable_to=(допустимі[-1].isoformat() if допустимі else None),
            zone_by_day={д.isoformat(): з for д, з in sorted(зони.items())},
            # Зона може бути РОЗІРВАНОЮ: від краю до краю її не склеюють.
            core_days_count=len(ядро), acceptable_days_count=len(допустимі))

    ядро_doy = _агрегат([р["core_opens_doy"] for р in по_роках], спосіб)
    допуск_doy = _агрегат([р["acceptable_opens_doy"] for р in по_роках],
                          спосіб)
    if ядро_doy is None or допуск_doy is None:
        return dict(основа, state=БЕЗ_РОКІВ, per_year_refusals=відмови)

    def з_doy(doy):
        return (datetime.date(рік_цілі, 1, 1)
                + datetime.timedelta(days=int(round(doy)) - 1))

    ядро_від = з_doy(ядро_doy)
    # Після валідації це гарантовано ціле: `or 0` тут був тихим
    # дефолтом, який робив ядро одноденним.
    ядро_до = ядро_від + datetime.timedelta(
        days=_ціле(п["core_days_after_t"]))
    допуск_від = з_doy(допуск_doy)
    допуск_до = ядро_до + datetime.timedelta(
        days=_ціле(п["late_tolerance_days"]))
    return dict(
        основа, state=МЕЖІ_ВСТАНОВЛЕНО, biological_form=форма,
        target_year=рік_цілі, per_year=по_роках, per_year_refusals=відмови,
        core_from=ядро_від.isoformat(), core_to=ядро_до.isoformat(),
        acceptable_from=допуск_від.isoformat(),
        acceptable_to=допуск_до.isoformat(),
        core_days_count=(ядро_до - ядро_від).days + 1,
        acceptable_days_count=(допуск_до - допуск_від).days + 1)


def клас(день, межі_вікна):
    """Клас фактичного дня відносно встановлених меж."""
    м = межі_вікна if isinstance(межі_вікна, dict) else {}
    д = _дата(день)
    якщо = {"module_version": ВЕРСІЯ, "factual_day": (д.isoformat()
                                                      if д else None),
            "boundaries_state": м.get("state"),
            "status": м.get("status"),
            "is_not_a_production_verdict": м.get("is_not_a_production_verdict",
                                                 True)}
    if д is None:
        return dict(якщо, **{"class": НЕВІДОМО, "why": БЕЗ_ДАТИ})
    if м.get("state") != МЕЖІ_ВСТАНОВЛЕНО:
        return dict(якщо, **{"class": НЕВІДОМО,
                             "why": м.get("state") or БЕЗ_РЯДУ})
    # Для зимової форми зона кожного дня вже порахована й може бути
    # розірваною: беремо саму зону дня, а не «між краями».
    за_днем = м.get("zone_by_day") or {}
    if за_днем:
        зона = за_днем.get(д.isoformat())
        if зона is None:
            return dict(якщо, **{"class": НЕВІДОМО, "penalty_flag": "UNKNOWN",
                                 "why": "день поза кандидатним діапазоном "
                                        "профілю"})
        return dict(якщо, **{"class": зона,
                             "penalty_flag": "NO" if зона in (ЯДРО, ДОПУСТИМО) else
                             "UNKNOWN"})
    ядро_від, ядро_до = _дата(м.get("core_from")), _дата(м.get("core_to"))
    д_від, д_до = (_дата(м.get("acceptable_from")),
                   _дата(м.get("acceptable_to")))
    if ядро_від and ядро_до and ядро_від <= д <= ядро_до:
        зона = ЯДРО
    elif д_від and д_до and д_від <= д <= д_до:
        зона = ДОПУСТИМО
    else:
        зона = ПОЗА
    return dict(якщо, **{"class": зона,
                         "penalty_flag": "NO" if зона in (ЯДРО, ДОПУСТИМО) else "UNKNOWN"})


def присуд(культура, день, ряд_точки, роки, параметри=None, статус=None,
           профіль=None):
    """Виробничий присуд `J` · параметри ЛИШЕ через ворота профілю.

    `параметри` передають тільки в дослідницькому режимі, і тоді статус
    обовʼязковий і неспростовно потрапляє у результат.
    """
    if параметри is None:
        числа, дозвіл = ПРОФ.числа(культура, "J")
        if числа is None:
            return {
                "module_version": ВЕРСІЯ, "crop": культура,
                "class": НЕВІДОМО, "penalty_flag": НЕВІДОМО,
                "state": ВОРОТА_ЗАКРИТІ, "profile_gate": дозвіл,
                "is_not_a_production_verdict": True,
                "why": ("числовий профіль вікна цієї культури не "
                        "погоджено; клас не друкується"),
                "what_would_open_it": дозвіл.get("what_would_open_it"),
            }
        if числа.get('composition_version') == ПРОФ.COMPOSITION_VERSION:
            from .розрахунок_сівби import Evaluator
            from .погода_сівби import числові_роки
            base = {'module_version': ВЕРСІЯ, 'crop': культура, 'profile_gate': дозвіл,
                    'is_not_a_production_verdict': False}
            if профіль is not None and not ПРОФ.дозвіл(культура, 'J', профіль)['allowed']:
                return dict(base, state=ВОРОТА_ЗАКРИТІ, **{'class': НЕВІДОМО, 'penalty_flag': НЕВІДОМО})
            try:
                if not день:
                    raise ValueError(БЕЗ_ДАТИ)
                engine = Evaluator()
                weather = числові_роки(ряд_точки)
                horizon = engine.horizon(числа['id'], weather, str(день))
                value = engine.classify(числа['id'], str(день), horizon['bounds'])
                state = value['state']
                if state not in ('CORE', 'ACCEPTABLE', 'EARLY', 'LATE'):
                    raise ValueError(state)
                return dict(base, state='CLIMATE_CONDITIONAL', horizon=horizon,
                            **{'class': ПОЗА if state in ('EARLY', 'LATE') else state,
                               'penalty_flag': 'YES' if value['penalty'] else 'NO',
                               'boundaries': {'state': МЕЖІ_ВСТАНОВЛЕНО,
                                              'status': 'OWNER_APPROVED_EXPERT_LOW'}})
            except ValueError as error:
                return dict(base, state=str(error), why=str(error),
                            **{'class': НЕВІДОМО, 'penalty_flag': НЕВІДОМО,
                               'boundaries': {'state': str(error)}})
        параметри, статус = числа, "APPROVED"
    elif (статус or "").strip().casefold() in ("", "approved"):
        return {
            "module_version": ВЕРСІЯ, "crop": культура,
            "class": НЕВІДОМО, "state": "RESEARCH_STATUS_IS_NOT_DECLARED",
            "is_not_a_production_verdict": True,
            "why": ("прямо передані параметри потребують явного статусу "
                    "джерела, і цей статус не може бути APPROVED"),
        }
    д = _дата(день)
    # Calendar boundaries belong to the sowing year, not the last weather year.
    # The sowing year itself is not available to a pre-decision replay.
    роки = [р for р in (роки or ()) if д is not None and р < д.year]
    м = межі(параметри, ряд_точки, роки,
             рік_цілі=д.year if д else None, статус=статус)
    к = клас(день, м)
    return dict(к, crop=культура, boundaries=м, state=м.get("state"),
                profile_gate=(ПРОФ.дозвіл(культура, "J", профіль)
                              if статус == "APPROVED" else None))


def специфікація():
    return {
        "module_version": ВЕРСІЯ,
        "what_it_decides": "клас своєчасності CORE/ACCEPTABLE/OUTSIDE",
        "required_parameters": {
            "common": dict(ПОТРІБНІ_СПІЛЬНІ),
            "winter": dict(ПОТРІБНІ_ЗИМОВІ),
            "winter_autumn_end_rule": dict(ПОТРІБНІ_ОСІНЬ),
            "spring": dict(ПОТРІБНІ_ЯРІ)},
        "no_default_is_ever_substituted_for_a_parameter": True,
        "a_declared_parameter_of_the_wrong_type_is_a_named_refusal": True,
        "aggregations": list(АГРЕГАТИ),
        "what_it_never_does": [
            "не підставляє типового значення замість параметра",
            "не зшиває «типовий рік» із медіан окремих днів",
            "не бере погоди сезону рішення для меж вікна",
            "не склеює розірвану зону від краю до краю",
            "не повертає APPROVED для прямо переданих параметрів"],
        "production_parameters_come_only_through": "профіль_сівби.числа",
        "research_results_activate_nothing": True,
    }
