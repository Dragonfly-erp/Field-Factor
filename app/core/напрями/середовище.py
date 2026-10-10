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
                                    РЕЖИМ_НЕ_ЗАПИСАНИЙ, ФЕРТИГАЦІЯ)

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
    кожна вісь або несе зміряне число з одиницею, або несе названу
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
    return (_вісь(з, "mm", ЗМІРЯНО) if з is not None
            else _вісь(None, "mm", НЕ_ВСТАНОВЛЕНО, чому))


def _метео(погода, ключ, одиниця):
    з = _число(погода.get(ключ))
    return (_вісь(з, одиниця, ЗМІРЯНО) if з is not None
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
