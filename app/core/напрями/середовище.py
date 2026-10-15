"""Середовище поля й ЧИСЛОВА звірка його з середовищем джерела.

НАВІЩО ЦЕЙ МОДУЛЬ ІСНУЄ
=======================

До нього «агроклиматичне зіставлення» запису бібліотеки було РЕЧЕННЯМ.
Запис угорського досліду казав про себе:

    "the field must be rainfed maize on a temperate chernozem-like soil"

і ніщо цього не перевіряло. Запис допускався до поля за культурою,
режимом води й опорою стояння — і все. Поле з ЗМІРЯНОЮ текстурою
SANDY LOAM отримувало плече, зміряне на кальцієвому чорноземі, бо
проза твердила, що це «близький аналог».

Тут це стає ЧИСЛОМ. Модуль робить дві речі й жодної третьої:

1. `описати` — складає середовище поле-сезону з того, що справді
   зміряно, з класом вимірності на КОЖНІЙ осі окремо;
2. `звірити` — кладе його поруч із оголошеним конвертом джерела й на
   кожній осі каже одне з: всередині, поза, джерело про це МОВЧИТЬ,
   поле про це МОВЧИТЬ, або твердження різного роду й не порівнянні.

ЧОГО ТУТ НЕМА — І ЦЕ НАВМИСНО
=============================

**Немає синтетичного індексу родючості.** ЄКО і органічна речовина —
це ОДИН механізм із двома зміряними показниками, а не два доданки.
Злити їх у одне число можна лише вигадавши вагу, а вигадувати ваги
ознак заборонено. Тому обидва числа лишаються видимими поруч, із
прямою позначкою, що вони не додаються. Підстава не вигадана: Licht,
Lenssen & Elmore 2017 (DOI 10.1007/s11119-016-9464-7) друкують для
власних дев'яти сайт-років VIF > 10 для P, K, SOM і ЄКО і прямо
повідомляють колінеарність між піском, пилом, глиною, SOM і AWC.

**Немає жодного моделювання вологи.** Ні запасу в кореневій зоні, ні
педотрансферу, ні прогнозу зволоження, ні власної водної кари. Осі
води тут — тільки ЗМІРЯНІ суми опадів і їх розподіл за фазами.

**Немає виведення поливу з опадів.** Режим води береться лише з
записаного. Коли його не записано, це `НЕ_ЗАПИСАНО`, а не «без
поливу»: сухий сезон не є доказом відсутності поливу, а вологий — його
наявності.

**Немає нуля замість невідомого.** Відсутня вісь ВИПАДАЄ з порівняння
і розширює невизначеність. Нуля на її місці не з'являється.
"""

# ── клас вимірності однієї осі ───────────────────────────────────────────
ЗМІРЯНО = "MEASURED_HERE"
МОДЕЛЬ = "MODELLED_OR_TRANSFERRED"
НЕ_ВСТАНОВЛЕНО = "NOT_ESTABLISHED"

# ── режим води · лише записане ───────────────────────────────────────────
#
# Словник тут НЕ свій. Режим зволоження вже оголошений у `наука.py` і
# ним уже керуються ворота записів; друге визначення того самого
# означало б, що два місця продукту по-різному відповідають на одне
# питання.
from app.core.напрями.наука import (БЕЗ_ПОЛИВУ, ПОЛИВ,            # noqa: F401
                                    РЕЖИМ_НЕ_ЗАПИСАНИЙ, ТИС_НАСІНИН_ГА,
                                    ФЕРТИГАЦІЯ)

# ── стан однієї осі після звірки ──────────────────────────────────────────
ВСЕРЕДИНІ = "INSIDE_THE_SOURCE_ENVELOPE"
ПОЗА = "OUTSIDE_THE_SOURCE_ENVELOPE"
СУМІСНО_БЕЗ_ЗАПИСУ = "COMPATIBLE_BUT_THE_FIELD_SIDE_IS_NOT_RECORDED"
ДЖЕРЕЛО_МОВЧИТЬ = "SOURCE_DOES_NOT_STATE_THIS_AXIS"
ПОЛЕ_МОВЧИТЬ = "FIELD_SIDE_IS_NOT_MEASURED"
НЕ_ПОРІВНЯННО = "NOT_COMPARABLE_STATEMENTS_OF_DIFFERENT_KINDS"

# Оголошений порядок осей. Він фіксований, щоб звіт не перетасовувався
# між прогонами й щоб читач щоразу бачив їх в одному порядку.
ОСІ = (
    "water_regime",
    "soil_texture_class",
    "cation_exchange_capacity",
    "organic_matter",
    "growing_season_precipitation",
    "spring_precipitation",
    "autumn_precipitation",
    "growing_degree_days_above_10",
    "days_tmax_above_30",
    "shortwave_radiation",
)

# Осі, які описують ОДИН механізм родючості. Вони не додаються.
МЕХАНІЗМ_РОДЮЧОСТІ = ("cation_exchange_capacity", "organic_matter")
ЧОМУ_НЕ_ДОДАЮТЬСЯ = (
    "cation exchange capacity and organic matter describe ONE "
    "fertility and texture mechanism, not two independent bonuses. "
    "Licht, Lenssen & Elmore 2017 (DOI 10.1007/s11119-016-9464-7) "
    "report VIF above 10 for P, K, SOM and CEC in their own nine "
    "site-years and collinearity among sand, silt, clay, SOM and "
    "available water capacity. Both numbers stay visible; no "
    "synthetic fertility index is computed, because any weight for "
    "one would be invented here."
)


def _вісь(значення, одиниця, клас, чому=None, **додатково):
    """Одна вісь: число, одиниця, клас вимірності і чому його немає."""
    return dict({
        "value": значення,
        "unit": одиниця,
        "measurement": клас,
        "why_not_measured": чому,
    }, **додатково)


def _число(x):
    if x is None or isinstance(x, bool):
        return None
    try:
        return float(str(x).replace(",", "."))
    except (TypeError, ValueError):
        return None


def описати(дані, ц, режим=None):
    """Середовище одного поле-сезону · по осі на запитання.

    `ц` — ціль `{"field", "crop", "season"}`, `режим` — записаний режим
    зволоження з `гібрид_d1.водний_режим`. Нічого не припускається:
    кожна вісь або несе наявне число з одиницею та походженням, або несе названу
    причину, чому його немає.
    """
    поле = ц["field"]
    ознаки = дані.ознаки(поле) or {}
    погода = дані.погода(поле, ц["crop"], ц["season"]) or {}
    модельований = (дані.ґрунт_модельований or {}).get(поле) or {}

    # ── РЕЖИМ ВОДИ · лише записане, нічого не виведено ───────────────
    #
    # У даних цього господарства поля поливу немає ніде. Тому режим
    # лишається НЕ ЗАПИСАНИМ. Назвати його «без поливу» означало б
    # зробити твердження, якого жодне джерело даних не робить, а
    # вивести з опадів — тим паче: сухий сезон не доводить
    # відсутності поливу, вологий не доводить наявності.
    # Режим приходить ЗВЕРХУ, від того самого `гібрид_d1.водний_режим`,
    # яким уже керуються ворота записів. Свого другого визначення тут
    # немає й бути не має.
    записаний = режим not in (None, РЕЖИМ_НЕ_ЗАПИСАНИЙ)
    вода = _вісь(
        режим or РЕЖИМ_НЕ_ЗАПИСАНИЙ, None,
        ЗМІРЯНО if записаний else НЕ_ВСТАНОВЛЕНО,
        None if записаний else "the farm data carry no irrigation record "
                               "for this field",
        irrigation_was_not_inferred_from_rainfall=True,
        a_dry_season_is_not_proof_of_no_irrigation=True)

    # ── ТЕКСТУРА · зміряна лабораторія, інакше модель, інакше нічого ──
    текстура = ознаки.get("USDA_texture")
    якщо_модель = (модельований.get("_provenance") or {}) and модельований
    текстура_вісь = (
        # Кількості зон тут НЕ видається: цілопольний ґрунт — це
        # контекст поля, і згадка про зони там, де джерело їх не дає,
        # читалась би як вигадана просторова деталізація.
        _вісь(текстура, "USDA texture class", ЗМІРЯНО)
        if текстура else
        _вісь(None, "USDA texture class", МОДЕЛЬ,
              "no laboratory textural class for this field; only a public "
              "modelled raster cell is available",
              modelled_sand_percent=((якщо_модель.get("sand") or {})
                                     .get("value")))
        if якщо_модель else
        _вісь(None, "USDA texture class", НЕ_ВСТАНОВЛЕНО,
              "neither a laboratory textural class nor a modelled raster "
              "cell is available for this field"))

    єко = _число(ознаки.get("ЄКО"))
    орг = _число(ознаки.get("орг_речовина"))

    осі = {
        "water_regime": вода,
        "soil_texture_class": текстура_вісь,
        "cation_exchange_capacity": (
            _вісь(єко, "cmol(+)/kg", ЗМІРЯНО) if єко is not None else
            _вісь(None, "cmol(+)/kg", НЕ_ВСТАНОВЛЕНО,
                  "no laboratory exchange capacity for this field")),
        "organic_matter": (
            _вісь(орг, "% of dry soil", ЗМІРЯНО) if орг is not None else
            _вісь(None, "% of dry soil", НЕ_ВСТАНОВЛЕНО,
                  "no laboratory organic matter for this field")),
        "growing_season_precipitation": _опад(
            погода, "опади_сума_мм",
            "the season weather window for this field-season is absent"),
        "spring_precipitation": _опад(
            погода, "опади_весна_мм",
            "the season weather window for this field-season is absent"),
        "autumn_precipitation": _опад(
            погода, "опади_осінь_мм",
            "the season weather window for this field-season is absent"),
        "growing_degree_days_above_10": _метео(
            погода, "сума_активних_температур_вище_10", "degree-days above 10C"),
        "days_tmax_above_30": _метео(
            погода, "днів_Tmax_вище_30", "days"),
        "shortwave_radiation": _метео(
            погода, "радіація_сума_МДж", "MJ/m2"),
    }
    зміряних = [і for і in ОСІ if осі[і]["measurement"] == ЗМІРЯНО]
    return {
        "target": {"crop": ц["crop"], "season": ц["season"]},
        "axes": осі,
        "axis_order": list(ОСІ),
        "measured_axes": зміряних,
        "measured_axis_count": len(зміряних),
        "modelled_axes": [і for і in ОСІ if осі[і]["measurement"] == МОДЕЛЬ],
        "axes_not_established": [і for і in ОСІ
                                 if осі[і]["measurement"] == НЕ_ВСТАНОВЛЕНО],
        # ── ОДИН МЕХАНІЗМ, ДВА ПОКАЗНИКИ ────────────────────────────
        "fertility_mechanism": {
            "indicators": list(МЕХАНІЗМ_РОДЮЧОСТІ),
            "indicators_are_not_additive": True,
            "no_synthetic_fertility_index_is_computed": True,
            "why": ЧОМУ_НЕ_ДОДАЮТЬСЯ,
        },
        # ── межі, які цей модуль не переступає ───────────────────────
        "no_root_zone_water_balance": True,
        "no_pedotransfer_or_moisture_prediction": True,
        "no_independent_water_penalty": True,
        "missing_axis_is_omitted_never_zeroed": True,
        "weather_provenance": "reanalysis grid at the farm's own weather "
                              "points, not a field sensor",
    }


def _опад(погода, ключ, чому):
    з = _число(погода.get(ключ))
    return (_вісь(з, "mm", МОДЕЛЬ,
                   "gridded reanalysis, not an observation by a field sensor",
                   source_kind="GRIDDED_REANALYSIS", is_field_observation=False) if з is not None
            else _вісь(None, "mm", НЕ_ВСТАНОВЛЕНО, чому))


def _метео(погода, ключ, одиниця):
    з = _число(погода.get(ключ))
    return (_вісь(з, одиниця, МОДЕЛЬ,
                   "gridded reanalysis, not an observation by a field sensor",
                   source_kind="GRIDDED_REANALYSIS", is_field_observation=False) if з is not None
            else _вісь(None, одиниця, НЕ_ВСТАНОВЛЕНО,
                       "the season weather window for this field-season "
                       "is absent"))


# ── ЗВІРКА З ОГОЛОШЕНИМ КОНВЕРТОМ ДЖЕРЕЛА ───────────────────────────────

def звірити(середовище, конверт):
    """Поле поруч із оголошеним середовищем джерела · по осі.

    `конверт` — блок `source_environment_envelope` запису бібліотеки.
    Кожна вісь у ньому або інтервал `{"min": …, "max": …}`, або перелік
    `{"one_of": [...]}`, або `{"source_does_not_state": "чому"}`.

    Жодна вісь не вигадується. Коли джерело про вісь МОВЧИТЬ, так і
    сказано — і це не зараховується ні за збіг, ні за розбіжність.
    """
    осі, всередині, поза = {}, [], []
    мовчить_джерело, мовчить_поле, умовно, інше = [], [], [], []
    for імʼя in ОСІ:
        поле_вісь = (середовище.get("axes") or {}).get(імʼя) or {}
        оголошено = (конверт or {}).get(імʼя)
        стан, деталі = _звірити_вісь(поле_вісь, оголошено)
        осі[імʼя] = dict(деталі, axis=імʼя, state=стан,
                         field_value=поле_вісь.get("value"),
                         field_unit=поле_вісь.get("unit"),
                         field_measurement=поле_вісь.get("measurement"),
                         source_statement=оголошено)
        # Кожен стан має ВЛАСНИЙ кошик. «Сумісно, але не записано» не
        # зливається з «не порівнянно»: перше — умовний збіг, друге —
        # твердження різного роду, і читач мусить бачити різницю.
        {ВСЕРЕДИНІ: всередині, ПОЗА: поза, ДЖЕРЕЛО_МОВЧИТЬ: мовчить_джерело,
         ПОЛЕ_МОВЧИТЬ: мовчить_поле,
         СУМІСНО_БЕЗ_ЗАПИСУ: умовно}.get(стан, інше).append(імʼя)

    # Розбіжність хоч на одній зміряній осі — це розбіжність. Її не
    # перекриває кількість осей, що зійшлись: одна виразно інша умова
    # зростання робить перенос числа непридатним, навіть якщо решта
    # збіглась.
    return {
        "axes": осі,
        "axis_order": list(ОСІ),
        "inside": всередині,
        "outside": поза,
        "source_is_silent_about": мовчить_джерело,
        "field_is_not_measured_for": мовчить_поле,
        "compatible_only_because_the_field_side_is_not_recorded": умовно,
        "not_comparable": інше,
        "comparable_axis_count": len(всередині) + len(поза),
        "any_axis_outside": bool(поза),
        "a_single_outside_axis_is_a_mismatch": True,
        "silence_counts_as_neither_match_nor_mismatch": True,
        "why_silence_is_not_a_match": (
            "an axis the source never states cannot support a transfer. "
            "It is reported as silence and it lowers confidence; it is "
            "never counted as agreement."),
        "unstated_axes_lower_confidence": bool(мовчить_джерело),
    }


def _звірити_вісь(поле_вісь, оголошено):
    if оголошено is None or (isinstance(оголошено, dict)
                             and "source_does_not_state" in оголошено):
        чому = (оголошено or {}).get("source_does_not_state") if isinstance(
            оголошено, dict) else "the record declares no envelope for this axis"
        return ДЖЕРЕЛО_МОВЧИТЬ, {"why": чому}
    if isinstance(оголошено, dict) and "not_comparable" in оголошено:
        return НЕ_ПОРІВНЯННО, {"why": оголошено["not_comparable"]}

    значення = поле_вісь.get("value")
    if значення is None:
        return ПОЛЕ_МОВЧИТЬ, {"why": поле_вісь.get("why_not_measured")}

    if isinstance(оголошено, dict) and "one_of" in оголошено:
        дозволені = list(оголошено["one_of"] or ())
        # Поле, чий режим води НЕ ЗАПИСАНО, не оголошується сумісним
        # мовчки: сумісність тут умовна й так і названа.
        if значення == РЕЖИМ_НЕ_ЗАПИСАНИЙ:
            return СУМІСНО_БЕЗ_ЗАПИСУ, {
                "source_allows": дозволені,
                "why": "the source states its own water regime but the farm "
                       "data record none for this field, so the match is "
                       "assumed, not established"}
        return (ВСЕРЕДИНІ if значення in дозволені else ПОЗА), {
            "source_allows": дозволені}

    if isinstance(оголошено, dict) and ("min" in оголошено
                                        or "max" in оголошено):
        низ, верх = оголошено.get("min"), оголошено.get("max")
        нижче = низ is not None and значення < низ
        вище = верх is not None and значення > верх
        return (ПОЗА if (нижче or вище) else ВСЕРЕДИНІ), {
            "source_range": [низ, верх],
            "side": "BELOW" if нижче else "ABOVE" if вище else None,
            "distance_from_the_envelope": (
                round(низ - значення, 6) if нижче else
                round(значення - верх, 6) if вище else 0.0)}

    return НЕ_ПОРІВНЯННО, {"why": "the record states this axis in a shape "
                                  "this gate cannot compare"}


# ── РИЗИК МАЙБУТНЬОГО СЕЗОНУ · ЧАСТОТА МИНУЛОГО, НЕ ПРОГНОЗ ─────────────

ВІКНО_НЕ_ЗАПИСАНЕ = "RECORDED_SEASON_WINDOW_ABSENT"
РЯДУ_НЕМА = "THIRTY_YEAR_SERIES_ABSENT_FOR_THIS_WEATHER_POINT"


def _місяці_вікна(дата_посіву, дата_збирання):
    """Місяці вікна як пари `(зсув року, місяць)` від року збирання.

    Озимина сіється в попередньому календарному році, тому вікно може
    переходити межу року. Зсув -1 означає «той самий місяць, але рік
    перед роком збирання».
    """
    try:
        рік_п, міс_п = int(дата_посіву[:4]), int(дата_посіву[5:7])
        рік_з, міс_з = int(дата_збирання[:4]), int(дата_збирання[5:7])
    except (TypeError, ValueError, IndexError):
        return None
    if рік_з < рік_п or (рік_з - рік_п) > 1:
        return None
    пари = []
    if рік_п < рік_з:
        пари += [(-1, м) for м in range(міс_п, 13)]
        пари += [(0, м) for м in range(1, міс_з + 1)]
    else:
        пари += [(0, м) for м in range(міс_п, міс_з + 1)]
    return пари or None


def ризик_опадів(ряд_30, точка, погода):
    """Розподіл опадів 1991-2020 у ТОМУ САМОМУ вікні місяців, що й сезон.

    `ряд_30` — `{метеоточка: {рік: {місяць: мм}}}`. Вікно місяців беремо
    з ЗАПИСАНИХ дат посіву й збирання цього поле-сезону, щоб розподіл
    порівнювався з тим самим відрізком року, а не з чужим.

    ЦЕ НЕ ПРОГНОЗ. Віддається частота минулих сезонів: скільки з них
    мали менше води за той, у якому зміряно контраст. Нічого тут не
    множиться на урожай і жоден коефіцієнт взаємодії не з'являється.
    """
    загальне = {
        "thirty_year_window": [1991, 2020],
        "is_a_frequency_of_past_seasons_not_a_forecast": True,
        "no_future_season_hindsight_is_used": True,
        "nothing_here_scales_a_yield_or_a_ratio": True,
        "weather_point_id": точка,
    }
    місяці = _місяці_вікна((погода or {}).get("дата_посіву"),
                           (погода or {}).get("дата_збирання"))
    if місяці is None:
        return dict(загальне, state=ВІКНО_НЕ_ЗАПИСАНЕ,
                    why="the recorded sowing and harvest dates of this "
                        "field-season do not define a usable month window, "
                        "so no comparable climatology can be built")
    за_точкою = (ряд_30 or {}).get(точка) or {}
    if not за_точкою:
        return dict(загальне, state=РЯДУ_НЕМА,
                    window_months=[list(п) for п in місяці],
                    why="the 1991-2020 series carries no rows for this "
                        "field's own weather point")

    суми, пропущено = [], []
    for рік in sorted(за_точкою):
        разом, повно = 0.0, True
        for зсув, місяць in місяці:
            значення = (за_точкою.get(рік + зсув) or {}).get(місяць)
            if значення is None:
                повно = False
                break
            разом += значення
        if повно:
            суми.append(round(разом, 1))
        else:
            пропущено.append(рік)
    if len(суми) < 10:
        return dict(загальне, state=РЯДУ_НЕМА,
                    window_months=[list(п) for п in місяці],
                    complete_years=len(суми),
                    why="fewer than ten complete years cover this month "
                        "window, which is too thin to call a distribution")

    впорядковані = sorted(суми)
    q = lambda ч: впорядковані[min(len(впорядковані) - 1,  # noqa: E731
                                   int(round(ч * (len(впорядковані) - 1))))]
    фактичні = _число((погода or {}).get("опади_сума_мм"))
    сухіших = (sum(1 for з in впорядковані if з < фактичні)
               if фактичні is not None else None)
    return dict(
        загальне,
        state="PAST_SEASON_FREQUENCY",
        window_months=[list(п) for п in місяці],
        window_crosses_the_calendar_year=any(з == -1 for з, _ in місяці),
        complete_years=len(суми),
        years_dropped_for_incomplete_months=пропущено,
        precipitation_mm={
            "min": впорядковані[0], "q10": q(0.10), "q25": q(0.25),
            "median": q(0.50), "q75": q(0.75), "q90": q(0.90),
            "max": впорядковані[-1]},
        measured_season_precipitation_mm=фактичні,
        past_seasons_drier_than_the_measured_one=сухіших,
        share_of_past_seasons_drier=(None if сухіших is None
                                     else round(сухіших / len(суми), 4)),
        # ОДНА ВАЖЛИВА ЗАСТЕРЕГА ПРО ОСНОВУ ПОРІВНЯННЯ.
        #
        # Розподіл складений із ЦІЛИХ календарних місяців, а зміряна сума
        # сезону — з точного добового вікна між посівом і збиранням. Це
        # різні основи, і процентиль тут приблизний. Писати його як
        # точний означало б приховати, що порівнюються два різні відрізки.
        basis="WHOLE_CALENDAR_MONTHS",
        measured_season_basis=(
            "EXACT_DAY_WINDOW_BETWEEN_SOWING_AND_HARVEST"),
        bases_differ_so_the_position_is_approximate=True,
        why_this_is_forward_risk_only=(
            "the historical diagnostic stands on this season's own measured "
            "weather and never on this series. The series answers one "
            "question: how often a season at this weather point carried "
            "less water than the one the contrast was measured in."))


# ── ЕКСПЕРТНА ГІПОТЕЗА ГОСПОДАРСТВА · ОКРЕМА КАТЕГОРІЯ ПРОВЕНАНСУ ───────
#
# ЧОМУ ЦЕ ОКРЕМИЙ НОСІЙ, А НЕ ЗАПИС У НАУКОВІЙ БІБЛІОТЕЦІ. Робоча
# смуга, яку називає агроном господарства, — це ПОГЛЯД, а не
# опублікований дослід. Покласти її поруч із записами, що мають DOI,
# означало б дати їй їхню вагу. Тому вона живе у власному файлі з
# власною версією, власним класом провенансу `EXPERT_SCENARIO` і силою
# доказу LOW, і НІКОЛИ не стає виконуваним записом.
#
# ЩО ЦЯ ГІЛКА ВІДДАЄ. Рівно одне: де записана норма стоїть відносно
# названої смуги. Це ПОРІВНЯННЯ, не відгук. Ні тонн, ні гривень, ні
# відсотків звідси не постає — і перевірка це стереже окремо.
#
# ЧОМУ СМУГИ НЕ З'ЄДНУЮТЬСЯ ЛІНІЄЮ. Три умови — це три окремі погляди на
# три названі ситуації. Провести через них пряму означало б виготовити
# градієнт, якого агроном не заявляв і якого немає в літературі: Licht,
# Lenssen & Elmore 2017 звітують, що знак члена ємності вбирання
# змінюється між їхніми ж майданчиками.

ЕКСПЕРТНА_ГІПОТЕЗА = "EXPERT_SCENARIO"
ГІПОТЕЗИ_НЕМА = "NO_EXPERT_HYPOTHESIS_FOR_THIS_CROP"
УМОВИ_НЕ_ЗІЙШЛИСЬ = "NO_STATED_CONDITION_MATCHES_THIS_FIELD"
НОРМА_НЕ_НА_ШКАЛІ = "RECORDED_RATE_IS_NOT_ON_THE_SEED_SCALE"
# ── SCOPE СТАВ ВОРОТАМИ, А НЕ ЯРЛИКОМ ────────────────────────────────────
#
# ДЕФЕКТ, ЯКИЙ ЦЕ ЗАКРИВАЄ. `farm_scope: THIS_FARM_ONLY` стояв у відповіді
# як ПІДПИС, а смуга віддавалась усе одно: запис обирався лише за
# культурою. Будь-яке інше господарство з кукурудзою отримувало ВЛАСНУ
# агрономічну думку цього господарства — 50 і 65 тис. — як свою. Це
# втрата ізоляції даних, а не косметика.
#
# Тепер типова відповідь — ВІДМОВА. Запис застосовується лише до
# господарства, яке він прямо називає; неназване або невідоме
# господарство не отримує нічого, і глобальної смуги-запасу не існує.
БЕЗ_АВТОРИЗАЦІЇ = "NO_FARM_SCOPED_HYPOTHESIS"

_ГІПОТЕЗИ = {}


def гіпотези():
    """Носій експертних гіпотез господарства · читається один раз."""
    if not _ГІПОТЕЗИ:
        import json
        import pathlib
        шлях = (pathlib.Path(__file__).with_name("params")
                / "farm_expert_hypotheses_v1.json")
        _ГІПОТЕЗИ.update(json.loads(шлях.read_text(encoding="utf-8")))
    return _ГІПОТЕЗИ


def _умова_підходить(умова, осі):
    """Чи ця названа умова справді стосується цього поля.

    Незміряна вісь НЕ зараховується за збіг: умова, яка вимагає
    зміряної органіки, не застосовується до поля без неї.
    """
    причини, умовно = [], []
    режим = (осі.get("water_regime") or {}).get("value")
    # ── РЕЖИМ ВОДИ · АСИМЕТРІЯ ТУТ ПРИНЦИПОВА ────────────────────────
    #
    # Незаписаний режим МОЖЕ стояти за «немає запису про полив» — це
    # буквально те, що означає його назва. Але він НІКОЛИ не стоїть за
    # «поливне»: інакше високоресурсна густота поїхала б на поле, чиє
    # водозабезпечення ніхто не встановив. Тому поливна умова вимагає
    # ЗАПИСАНОГО режиму, а дощова приймає незаписаний УМОВНО й це
    # прямо позначає.
    дозволені = (умова.get("water_regime_acceptable")
                 or ([умова["water_regime"]] if умова.get("water_regime")
                     else None))
    if дозволені and режим not in дозволені:
        причини.append("water regime is %r, the condition accepts %r"
                       % (режим, дозволені))
    elif (дозволені and режим == РЕЖИМ_НЕ_ЗАПИСАНИЙ
          and умова.get("match_is_conditional_if_the_regime_is_unrecorded")):
        умовно.append("the water regime of this field is NOT RECORDED: the "
                      "band is matched conditionally, not established")
    if умова.get("water_regime_must_be_RECORDED") and (
            режим == РЕЖИМ_НЕ_ЗАПИСАНИЙ):
        причини.append("this condition requires a RECORDED irrigation "
                       "status and the farm data carry none")
    родина = умова.get("texture_family")
    текстура = (осі.get("soil_texture_class") or {}).get("value")
    if родина:
        if текстура is None:
            причини.append("no measured textural class for this field")
        elif текстура not in родина:
            причини.append("measured texture %r is outside the stated "
                           "family" % текстура)
    # ── ЄМНІСТЬ ВБИРАННЯ · ЖОРСТКА МЕЖА ЛИШЕ ТАМ, ДЕ ЇЇ НАЗВАЛИ ──────
    #
    # Агроном назвав дві ТОЧКИ («близько 7 або менше», «близько 15»), а
    # не два інтервали. Перетворити точку в інтервал можна лише вигадавши
    # поріг схожості, а вигадувати пороги заборонено. Тому жорстка межа
    # стоїть рівно там, де вона прозвучала словами («або менше»), а
    # решта віддається ВІДСТАННЮ до названої точки: читач бачить, що
    # поле з ЄКО 7 стоїть за 8 одиниць від умови «близько 15», і робить
    # висновок сам, замість того щоб побачити вигаданий збіг.
    єко = (осі.get("cation_exchange_capacity") or {}).get("value")
    низ = умова.get("cation_exchange_capacity_at_or_above")
    верх = умова.get("cation_exchange_capacity_at_or_below")
    якщо_точка = умова.get("cation_exchange_capacity_about")
    if (низ is not None or верх is not None
            or якщо_точка is not None) and єко is None:
        причини.append("no laboratory exchange capacity for this field")
    elif низ is not None and єко is not None and єко < низ:
        причини.append("exchange capacity %.2f is below the stated %.2f"
                       % (єко, низ))
    elif верх is not None and єко is not None and єко > верх:
        причини.append("exchange capacity %.2f is above the stated %.2f"
                       % (єко, верх))
    if умова.get("organic_matter_requirement") == "SUITABLE_AND_MEASURED":
        if (осі.get("organic_matter") or {}).get("value") is None:
            причини.append("this condition requires MEASURED organic "
                           "matter and the field has none")
    # ── ОГОЛОШЕНА ОБОВ'ЯЗКОВА КОВАРИАТА МУСИТЬ ПЕРЕВІРЯТИСЬ ──────────
    #
    # Дощові умови оголошують органіку окремою обов'язковою ковариатою,
    # а перевірки на неї не було зовсім. Відсутня органіка не відкидає
    # умову, але ЗНИЖУЄ її застосовність із названою причиною — бо
    # інакше вона маскувалась би під встановлений збіг середовища.
    if умова.get("organic_matter_is_a_separate_required_covariate"):
        if (осі.get("organic_matter") or {}).get("value") is None:
            умовно.append("this condition declares organic matter a "
                          "separate required covariate and the field has "
                          "no measured value: applicability is lowered, "
                          "not established")
    # ── ТОЧКА БЕЗ ОГОЛОШЕНОГО ДОПУСКУ НЕ Є ЗБІГОМ ───────────────────
    #
    # Агроном назвав ТОЧКУ «близько 15», а не інтервал. Раніше така
    # умова не відкидалась ніколи: поле з ЄКО 80 потрапляло в
    # `conditions_matched` і несло твердження «записане вище робочої
    # норми». Відстань я показував — але сам ЯРЛИК «збіг» стверджував
    # застосовність, якої ніщо не підтверджує. Тепер це окремий кошик:
    # погляд на близькість, не збіг.
    близькість = bool(умова.get(
        "cec_is_a_point_without_an_authorized_tolerance"))
    return (not причини and not близькість), причини, умовно, близькість


def експертна_смуга(культура, середовище, норма, клас_одиниці, farm=None):
    """Де записана норма стоїть відносно названої робочої смуги.

    Віддає ПОРІВНЯННЯ й нічого більше. Числа відгуку тут не буває.

    `farm` — ідентифікатор господарства, для якого рахуємо. Без нього
    відповідь — відмова: гіпотеза одного господарства не має права
    поїхати до іншого лише тому, що там та сама культура.
    """
    спільне = {
        "provenance_category": ЕКСПЕРТНА_ГІПОТЕЗА,
        "evidence_strength": "LOW",
        "is_a_published_experiment": False,
        "no_doi_is_claimed": True,
        "is_a_universal_optimum": False,
        "is_a_slope_per_cec_unit": False,
        "is_a_compulsory_seeder_setpoint": False,
        "produces_no_yield_response": True,
        "produces_no_money": True,
        "identifies_no_historical_loss": True,
        "assigns_no_percent_response": True,
        # Ці два прапорці — інваріанти ШАРУ, а не властивості окремого
        # запису, тому стоять і там, де гіпотези для культури немає.
        # Інакше сторожа, яка перевіряє шар цілком, спотикалась на
        # відсутньому ключі замість того щоб перевірити твердження.
        "is_a_test_hypothesis_not_a_universal_constant": True,
        "linear_interpolation_between_conditions_permitted": False,
        "hypotheses_version": гіпотези().get("model_version"),
        "farm_scope": "THIS_FARM_ONLY",
    }
    # ВОРОТА ГОСПОДАРСТВА ПЕРШІ. Спершу перевіряється право, і лише
    # потім культура: інакше відмова виглядала б як «немає гіпотези для
    # культури» там, де гіпотеза є, але вона чужа.
    дозволені = [з for з in гіпотези()["records"]
                 if farm is not None
                 and farm in (з.get("authorized_farm_ids") or ())]
    чужі = [з for з in гіпотези()["records"]
            if з.get("crop") == культура and з not in дозволені]
    if чужі and not дозволені:
        return dict(спільне, state=БЕЗ_АВТОРИЗАЦІЇ,
                    requested_farm=farm,
                    scope_is_enforced_not_merely_labelled=True,
                    no_global_fallback_band_exists=True,
                    why="a working band exists for this crop but it belongs "
                        "to another farm's agronomist. A farm-scoped "
                        "hypothesis does not travel to a farm it does not "
                        "name, and there is no generic band to fall back "
                        "on.")
    запис = next((з for з in дозволені if з.get("crop") == культура), None)
    if запис is None:
        return dict(спільне, state=ГІПОТЕЗИ_НЕМА,
                    why="no working band was stated for this crop, and one "
                        "is not filled in from a neighbouring crop")
    смуга = запис.get("illustrative_sweep_seeds_per_ha")
    край = запис.get("extreme_low_resource_edge_seeds_per_ha")
    загальне = dict(
        спільне,
        hypothesis_id=запис["hypothesis_id"],
        crop=культура,
        rate_unit=запис.get("rate_unit"),
        basis_is_sown_not_established=запис.get(
            "basis_is_sown_not_established"),
        illustrative_sweep_seeds_per_ha=смуга,
        extreme_low_resource_edge_seeds_per_ha=край,
        the_edge_is_not_erased_by_the_sweep=True,
        grid_resolution_seeds_per_ha=запис.get("grid_resolution_seeds_per_ha"),
        grid_resolution_is=запис.get("grid_resolution_is"),
        grid_resolution_is_not=запис.get("grid_resolution_is_not"),
        why_no_interpolation=запис.get("why_no_interpolation"),
        cec_and_om_are_one_mechanism_with_two_indicators=True,
    )
    if клас_одиниці != ТИС_НАСІНИН_ГА or норма is None:
        return dict(загальне, state=НОРМА_НЕ_НА_ШКАЛІ,
                    recorded_unit_class=клас_одиниці,
                    why="the recorded rate is not on the thousand-seeds "
                        "scale these bands are stated in, and no unit "
                        "conversion to seeds is permitted")
    насінин = float(норма) * 1000.0

    def _відстань(у):
        точка = у.get("cation_exchange_capacity_about")
        якщо = (середовище.get("axes") or {}).get(
            "cation_exchange_capacity") or {}
        if точка is None or якщо.get("value") is None:
            return None
        return round(abs(float(якщо["value"]) - float(точка)), 4)

    підійшли, відхилені, близькі = [], [], []
    for умова in запис.get("conditions") or ():
        ок, причини, умовно, близькість = _умова_підходить(
            умова, середовище.get("axes") or {})
        рядок = dict(умова, matched=ок,
                     why_not=None if ок else причини,
                     match_is_conditional=bool(умовно),
                     conditional_because=умовно or None)
        if близькість and not причини:
            близькі.append(рядок)
        elif ок:
            підійшли.append(рядок)
        else:
            відхилені.append(рядок)

    вихід = dict(
        загальне,
        sown_seeds_per_ha=насінин,
        conditions_matched=[у["condition_id"] for у in підійшли],
        conditions_rejected=[{"condition_id": у["condition_id"],
                              "why_not": у["why_not"]} for у in відхилені],
        inside_the_illustrative_sweep=bool(
            смуга and смуга[0] <= насінин <= смуга[1]),
        at_or_below_the_extreme_low_edge=bool(край and насінин <= край),
        above_the_illustrative_sweep=bool(смуга and насінин > смуга[1]),
    )
    вихід["proximity_only_not_matched"] = [
        {"condition_id": у["condition_id"],
         "stated_cec_about": у.get("cation_exchange_capacity_about"),
         "cec_distance_from_the_stated_condition": _відстань(у),
         "this_is_a_proximity_view_not_a_match": True,
         "why": у.get("why_it_cannot_match_on_its_own")}
        for у in близькі]
    вихід["a_point_without_an_authorized_tolerance_is_not_a_match"] = True
    if not підійшли:
        return dict(вихід, state=УМОВИ_НЕ_ЗІЙШЛИСЬ,
                    why="none of the stated conditions applies to this "
                        "field, so no working band is named for it. A "
                        "condition stated as a bare point, with no "
                        "authorized tolerance around it, is reported under "
                        "proximity_only_not_matched and asserts nothing.")
    # Коли підійшло кілька умов, вони НЕ зводяться в одну: показуються
    # усі, бо кожна — окремий погляд на окрему ситуацію.
    смуги = [{"condition_id": у["condition_id"],
              "stated_cec_about": у.get("cation_exchange_capacity_about"),
              "cec_distance_from_the_stated_condition": _відстань(у),
              "distance_is_not_a_similarity_threshold": True,
              "local_upper_working_rate_seeds_per_ha": у.get(
                  "local_upper_working_rate_seeds_per_ha"),
              "uncertainty_band_seeds_per_ha": у.get(
                  "uncertainty_band_seeds_per_ha"),
              "recorded_is_above_this_working_rate": (
                  у.get("local_upper_working_rate_seeds_per_ha") is not None
                  and насінин > у["local_upper_working_rate_seeds_per_ha"]),
              "recorded_is_inside_this_uncertainty_band": (
                  bool(у.get("uncertainty_band_seeds_per_ha"))
                  and у["uncertainty_band_seeds_per_ha"][0] <= насінин
                  <= у["uncertainty_band_seeds_per_ha"][1]),
              "match_is_conditional": у.get("match_is_conditional", False),
              "conditional_because": у.get("conditional_because")}
             for у in підійшли]
    return dict(вихід, state="COMPARED_AGAINST_A_STATED_BAND",
                working_bands=смуги,
                any_match_is_conditional=any(с["match_is_conditional"]
                                             for с in смуги),
                # Найближча названа умова визначена ВІДСТАННЮ до
                # названої точки — це арифметика на оголошених числах, а
                # не вигаданий поріг схожості.
                nearest_stated_condition=(
                    min((с for с in смуги
                         if с["cec_distance_from_the_stated_condition"]
                         is not None),
                        key=lambda с: с[
                            "cec_distance_from_the_stated_condition"],
                        default={}).get("condition_id")),
                no_similarity_threshold_was_invented=True,
                matched_conditions_are_not_averaged=True,
                why_not_averaged="each stated condition is a separate point "
                                 "of view on a separate situation; merging "
                                 "them would invent a figure nobody stated")
