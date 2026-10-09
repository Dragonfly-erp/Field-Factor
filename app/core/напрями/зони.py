# -*- coding: utf-8 -*-
"""Зональна економіка · U0 / U1 / Z на ВИМІРЯНИХ зонах із РЕАЛЬНИМИ площами.

ЩО ЦЕ ВІДПОВІДАЄ. «Чи варто працювати по зонах на ЦЬОМУ полі, і скільки
це коштує або приносить». Доти точне управління вміло показати лише
РОЗКИД аналізів, а гроші стояли заблокованими. Розкид сам собою — не
гроші: поле з різними аналізами може не дати нічого, якщо рівномірна
технологія і так близька до потрібної.

ТРИ СЦЕНАРІЇ, ОДНА МЕТРИКА:

    U0  фактична або ЯВНО ОГОЛОШЕНА рівномірна база
    U1  обґрунтована покращена РІВНОМІРНА технологія на тому ж полі
    Z   зональна технологія: своя норма на кожну виміряну зону

    U1 − U0   вигода кращого рішення, ще БЕЗ диференціації
    Z  − U1   додаткова вигода саме того, що працюємо по зонах
    Z  − U0   загальна зміна проти вихідної практики

ЦІ ТРИ РІЗНИЦІ НЕ СКЛАДАЮТЬСЯ. Вони телескопічні: `(U1−U0) + (Z−U1)`
дорівнює `Z−U0`, і подавати їх як три незалежні вигоди — подвійний
облік. Кожна з них може бути відʼємною: зональна технологія НЕ вигідна
за визначенням.

ЩО ТУТ НЕ З'ЯВЛЯЄТЬСЯ. Рівних третин поля. Вигаданих площ зон. Нової
кривої відгуку. Другого джерела цін. Зонального врожаю, якого ніхто не
міряв. Солвера. Якщо площі зони немає — поле не агрегується, і причина
називається.

ЧИЙ ЦЕ ЕФЕКТ. Ефект корекції кислотності належить ОДНОМУ механізму.
Точне управління не нараховує його вдруге: воно показує, скільки з того
самого ефекту додає саме СПОСІБ ВИКОНАННЯ — диференціація. Тому кожен
сценарій несе спільну `effect_identity`, і вапнування та живлення
бачать її як свою.
"""
import re

from app.core import liming as ВАП
from app.core import відгук_ґрунту as ВГ

ВЕРСІЯ = "screen03-zonal-economics/1.0.0"

# ── СЦЕНАРІЇ ────────────────────────────────────────────────────────────
U0 = "U0_ACTUAL_OR_DECLARED_UNIFORM_BASELINE"
U1 = "U1_IMPROVED_UNIFORM"
Z = "Z_ZONE_SPECIFIC"
СЦЕНАРІЇ = (U0, U1, Z)

# ── ЧОМУ ЧИСЛА НЕМАЄ ────────────────────────────────────────────────────
НЕМА_ПЛОЩІ = "MISSING_MEASURED_ZONE_AREA"
НЕМА_ЗОН = "FEWER_THAN_TWO_MEASURED_ZONES"
НЕМА_ВІДГУКУ = "NO_ELIGIBLE_RESPONSE_AUTHORITY_FOR_THIS_ZONE"
НЕМА_ЦІНИ_ПРОДУКТУ = "NO_AMENDMENT_PRODUCT_PRICE_AUTHORITY"
НЕМА_ЦІНИ_КУЛЬТУРИ = "NO_SAME_CROP_PRICE_FOR_THIS_FIELD_SEASON"
НЕМА_ВАРТОСТІ_VRA = "NO_VARIABLE_RATE_OPERATION_COST_AUTHORITY"

# ── ЕКСПЕРИМЕНТАЛЬНА ЕВРИСТИКА · ЧАСТКОВА КОРЕКЦІЯ ──────────────────────
#
# ЗАДАЧА. Авторитет вапнування віддає ПОТРЕБУ зони в CaCO₃ під її цільовий
# pH. Крива відгуку віддає втрату врожаю ПРИ ЦЬОМУ pH. Між ними бракує
# однієї ланки: що станеться з pH зони, якщо внести НЕ її норму, а
# рівномірну — чужу.
#
# ЦЕ НАША ВЛАСНА, ЯВНО ОГОЛОШЕНА МОДЕЛЬ. Опублікованої функції «частка
# внесеної норми → досягнутий pH» для цих ґрунтів ми не маємо, тому
# приймаємо найпростіше фізично осмислене припущення:
#
#     досягнутий приріст pH = min(внесено / потрібно, 1) × (ціль − pH)
#
# тобто корекція пропорційна внесеній частці потреби й НЕ переходить за
# ціль. Надлишок понад потребу не додає врожаю (і тут не карається —
# перевитрата видна окремо, у ресурсі й у грошах).
#
# ЧОМУ ЦЕ ЗАХИЩАЄТЬСЯ. Потреба в CaCO₃ у самому авторитеті лінійна за
# дефіцитом водню/pH-розривом, тому пропорційність між нормою й
# досягнутим pH узгоджена з тим самим рахунком, а не вводить другу
# криву. Ефективність нейтралізації в полі нижча за лабораторну, тому
# чутливість рахується трьома коефіцієнтами ефективності.
#
# ЧИМ ЦЕ НЕ Є. Не виміряним відгуком, не опублікованою функцією і не
# обіцянкою досягнутого pH. Це сценарна чутливість.
ЕВРИСТИКА = {
    "model_id": "heuristic.liming.partial_correction/1.0.0",
    "kind": "ORIGINAL_EXPLORATORY_HEURISTIC",
    "formula": "achieved_H = zone_H - efficiency * min(applied/required, 1) "
               "* (zone_H - cec_band_ceiling_H)",
    "response_variable": ("exchangeable acidity H%, which is the column the "
                          "active response curve actually reads"),
    "why_defensible": (
        "the liming authority computes the zone requirement FROM the excess "
        "of exchangeable acidity over the ceiling of its CEC band, so the "
        "applied share of that requirement removing the same share of that "
        "excess stays inside one accounting; the response curve then reads "
        "the very same H% column, so no second curve is introduced"),
    "is_a_published_function": False,
    "is_a_measured_response": False,
    "neutralisation_efficiency": {"low": 0.6, "central": 0.8, "high": 1.0},
    "efficiency_why": (
        "field neutralisation is less complete than laboratory CCE because "
        "of incorporation depth, particle size and contact time; the three "
        "factors are a declared sensitivity, not a measurement"),
    "two_scales_of_one_acidity": (
        "the requirement is computed from hydrogen derived from the "
        "BUFFER pH, while the response curve reads the PRINTED H% "
        "column: the excess is measured on the scale the authority "
        "used, and only the RELATIVE removal is carried over to the "
        "printed value - the two numbers are never mixed"),
    "excess_above_requirement_adds_yield": False,
    "verification_task": (
        "a paired strip at one zone rate versus the field-uniform rate, with "
        "pH re-tested after one season, would replace this heuristic with a "
        "local measurement"),
}
ЕФЕКТИВНІСТЬ = ЕВРИСТИКА["neutralisation_efficiency"]

# Спільна тожсамість ефекту: корекція кислотності — ОДИН механізм.
ТОЖСАМІСТЬ = "effect.acidity_correction"
ПЕРЕТИН = {
    "effect_identity": ТОЖСАМІСТЬ,
    "shared_with_directions": ["liming", "nutrition"],
    "precision_books_it_again": False,
    "what_precision_adds": (
        "precision does not re-book the acidity effect: it quantifies how "
        "much of that same effect is added or lost by the EXECUTION MODE - "
        "one uniform rate versus a rate per measured zone"),
}


def _ч(x):
    try:
        if x is None or isinstance(x, bool):
            return None
        return float(x)
    except (TypeError, ValueError):
        return None


# ── ПОТРЕБА ЗОНИ · ЧИННИЙ АВТОРИТЕТ, НЕ НОВИЙ РАХУНОК ───────────────────

def потреба_зони(проба, культура):
    """Потреба зони в CaCO₃ · рівно `liming.потреба` на хімії ЦІЄЇ зони."""
    try:
        результат = ВАП.потреба(
            _ч(проба.get("pH_KCl")), _ч(проба.get("pH_буф")), культура,
            _ч(проба.get("ЄКО")), H_друковане=_ч(проба.get("H_percent")),
            pH_H2O=_ч(проба.get("pH_H2O")),
            гранулометрія=проба.get("USDA_texture"),
            Ca_насичення=_ч(проба.get("Ca_percent")))
    except Exception as біда:               # noqa: BLE001 — причина їде далі
        return {"статус": None, "норма_CaCO3_кг_га": None,
                "чому": "%s: %s" % (type(біда).__name__, біда)}
    return результат


def _втрата_при_H(проба, культура, H):
    """Втрата врожаю кривою відгуку при ЗАДАНІЙ обмінній кислотності.

    КРИВА ТА САМА. Чинний показник кислотності в авторитеті відгуку —
    `pH`, і його КОЛОНКА — `H_percent`: крива читає обмінну кислотність,
    а не активний pH. Саме тому вапно тут і «працює»: воно нейтралізує
    той самий H, від надлишку якого авторитет рахує потребу.
    """
    якщо = dict(проба)
    якщо["H_percent"] = H
    try:
        частка = ВГ.втрата("pH", якщо, культура)
    except Exception:                       # noqa: BLE001
        return None
    return None if частка is None else float(частка)


def відгук_зони(проба, культура, внесено_кг_га, потреба_кг_га, ефективність,
                стеля_H=None, H_частка=None):
    """Відновлена частка втрати зони · наша евристика часткової корекції.

    Повертає `(відновлено, втрата_тепер, чому)`. `None` — коли крива чи
    потреба не дають числа: нуль тут НЕ підміняє невідомого.

    ЛАНЦЮГ. Потреба зони порахована авторитетом від НАДЛИШКУ обмінної
    кислотності над стелею свого бенда ЄКО. Внесена частка цієї норми
    знімає ту саму частку надлишку, а крива відгуку переводить досягнуту
    кислотність у втрату врожаю. Жодної другої кривої й жодного другого
    визначення потреби тут не зʼявляється.
    """
    H = _ч(проба.get("H_percent"))
    потр = _ч(потреба_кг_га)
    в_тепер = _втрата_при_H(проба, культура, H) if H is not None else None
    if H is None:
        return None, None, "no exchangeable acidity measured in this zone"
    if потр is None or потр <= 0:
        # Потреби немає — корекція нічого не відновлює. Це ЗАКОННИЙ нуль:
        # зона не кисла, і вапно їй врожаю не додає.
        return 0.0, в_тепер, "this zone needs no corrective liming"
    стеля = _ч(стеля_H)
    # ДВІ ШКАЛИ ОДНІЄЇ КИСЛОТНОСТІ, І ЦЕ НЕ ЗМІШУЄТЬСЯ. Норму авторитет
    # рахує від водню, ВИВЕДЕНОГО З БУФЕРНОГО pH, а крива відгуку читає
    # ДРУКОВАНИЙ `H_percent`. Числа різні, бо це різні методи. Тому
    # надлишок міряється на тій шкалі, на якій його побачив авторитет, а
    # на друковану кислотність переноситься лише ВІДНОСНЕ зняття.
    буферна = _ч(H_частка)
    поточна = буферна if буферна is not None else H
    шкала = ("buffer-derived hydrogen share" if буферна is not None
             else "printed exchangeable acidity percent")
    if стеля is None or поточна <= стеля:
        return 0.0, в_тепер, ("exchangeable acidity is already at or below "
                              "the ceiling of this CEC band")
    надлишок = (поточна - стеля) / поточна
    частка = min((_ч(внесено_кг_га) or 0.0) / потр, 1.0)
    знято = ефективність * частка * надлишок
    досягнуто = H * (1.0 - знято)
    в_після = _втрата_при_H(проба, культура, досягнуто)
    if в_тепер is None or в_після is None:
        return None, в_тепер, ("the response curve gives no loss fraction "
                               "here (scale: %s)" % шкала)
    return max(в_тепер - в_після, 0.0), в_тепер, None


def дельта_врожаю(врожай_т_га, втрата_тепер, відновлено):
    """ΔY за тією самою алгеброю, що `кількісно.сценарій_елемента`.

        Y_x = Y / (1 − втрата_тепер)      досяжний при нульовій втраті
        ΔY  = Y_x × відновлено

    Повного знімання втрати крива нікому не обіцяла: відновлюється РІВНО
    та частка, яку дала часткова корекція.
    """
    y = _ч(врожай_т_га)
    в = _ч(втрата_тепер)
    від = _ч(відновлено)
    if y is None or в is None or від is None or в >= 1.0:
        return None
    return round((y / (1.0 - в)) * від, 6)


# ── ЗОНАЛЬНА ЕКОНОМІКА ──────────────────────────────────────────────────

def _кг_продукту(норма_CaCO3, паспорт):
    """CaCO₃-еквівалент → кг продукту · рівно `liming.у_продукт`."""
    return ВАП.у_продукт(норма_CaCO3, паспорт)


def практична(потреба_CaCO3, єко, паспорт):
    """ПРАКТИЧНА норма продукту · рівно `liming.практична_норма`.

    Теоретична потреба — не те, що насправді розсівають: чинний
    авторитет обрізає її стелею за ємністю вбирання й завжди називає
    причину. Саме обрізана норма і є «внесено», тому корекція зони
    часто ЧАСТКОВА — і це не наше припущення, а стеля авторитету.
    """
    якщо = ВАП.практична_норма(потреба_CaCO3, єко, паспорт)
    продукт = _ч(якщо.get("норма_продукту_кг_га"))
    CCE = ВАП.CCE_паспорта(паспорт) if паспорт else None
    внесено = (продукт * (CCE / 100.0)
               if (продукт is not None and CCE) else None)
    return {
        "product_kg_ha": продукт,
        "caco3_applied_kg_ha": None if внесено is None else round(внесено, 3),
        "requirement_product_kg_ha": _ч(якщо.get("потреба_продукту_кг_га")),
        "ceiling_kg_ha": _ч(якщо.get("стеля_кг_га")),
        "ceiling_intervened": bool(якщо.get("стеля_втрутилась")),
        "closed_share_of_requirement": _ч(якщо.get("закрито_частка")),
        "reason": якщо.get("причина"),
        "reason_text": якщо.get("пояснення"),
    }


def _сценарій_норм(зони, потреби, практичні, вид, рівномірна_практична):
    """Внесене на кожну зону за сценарієм · ПРАКТИЧНА норма продукту.

    U0 нічого не вносить, U1 вносить ОДНЕ й те саме всюди, Z — свою
    практичну норму на кожну зону.
    """
    норми = {}
    for ід in зони:
        if вид == U0:
            норми[ід] = {"product_kg_ha": 0.0, "caco3_applied_kg_ha": 0.0}
        elif вид == U1:
            норми[ід] = dict(рівномірна_практична or {})
        else:
            норми[ід] = dict(практичні.get(ід) or {})
    return норми


def зональна_економіка(дані, ціль, паспорт=None, ціна_продукту=None,
                       горизонт=None):
    """U0 / U1 / Z на виміряних зонах поля · фізика, ресурс і гроші.

    `паспорт` — специфікація меліоранта (CaO/MgO), `ціна_продукту` —
    запис ціни з бюджетного довідника. Обидва НЕОБОВʼЯЗКОВІ: без них
    фізика й ресурс рахуються, а гроші кажуть, чого бракує.
    """
    поле, культура, сезон = ціль["field"], ціль["crop"], ціль["season"]
    зони_рядки = дані.унікальні_зони(поле)
    площі_карта = дані.площі_зон(поле) or {}
    контур = _ч(((дані.реєстр or {}).get(поле) or {}).get("площа_га"))
    рядок = дані.еталон(ціль) or {}
    врожай_ц = _ч(рядок.get("actual_t_ha"))
    врожай_ц = врожай_ц * 10.0 if врожай_ц is not None else None

    основа = {
        "schema": "fieldfactor.screen03-zonal-economics/v1.0",
        "version": ВЕРСІЯ,
        "canonical_field_id": поле, "crop": культура, "season": сезон,
        "data_snapshot_id": дані.знімок, "farm": дані.farm,
        "effect_identity": ТОЖСАМІСТЬ, "overlap": dict(ПЕРЕТИН),
        "scenarios_are_telescoping_not_additive": True,
        "zonal_yield_was_measured": False,
        "zonal_yield_is_modelled": True,
        "equal_area_split_used": False,
        "heuristic": dict(ЕВРИСТИКА),
    }

    # ── ворота: дві виміряні зони й РЕАЛЬНІ площі ───────────────────────
    ід_зон = [з.get("zone_id") for з in зони_рядки if з.get("zone_id")]
    if len(ід_зон) < 2:
        return dict(основа, state="NOT_CALCULATED", blocked_reason=НЕМА_ЗОН,
                    why=("fewer than two identified measured zones on this "
                         "field: there is nothing to differentiate between"),
                    measured_zones=len(ід_зон))
    без_площі = [і for і in ід_зон if _ч(площі_карта.get(і)) is None]
    if без_площі:
        return dict(основа, state="NOT_CALCULATED", blocked_reason=НЕМА_ПЛОЩІ,
                    why=("these measured zones carry no area, and the field "
                         "is NOT split into equal shares to invent one: the "
                         "resource quantity cannot be summed"),
                    zones_without_area=len(без_площі),
                    measured_zones=len(ід_зон))

    площі = {і: _ч(площі_карта[і]) for і in ід_зон}
    сума_площ = round(sum(площі.values()), 4)
    звірка = {
        "zone_area_sum_ha": сума_площ,
        "field_contour_ha": контур,
        "ratio": round(сума_площ / контур, 4) if контур else None,
        "reconciles_with_the_contour": (
            abs(сума_площ / контур - 1.0) <= 0.10 if контур else None),
        "why": ("zone areas come from the measured zonal geometry, not from "
                "a share of the field: their sum is reported against the "
                "contour so a mismatch is visible"),
    }

    # ── потреба кожної зони · чинний авторитет на її власній хімії ──────
    за_ід = {з["zone_id"]: з for з in зони_рядки if з.get("zone_id")}
    потреби = {і: потреба_зони(за_ід[і], культура) for і in ід_зон}
    практичні = {і: практична(
        (потреби.get(і) or {}).get("норма_CaCO3_кг_га"),
        _ч(за_ід[і].get("ЄКО")), паспорт) for і in ід_зон}
    # ── U1 · РІВНОМІРНА ПОКРАЩЕНА НОРМА ─────────────────────────────────
    #
    # Авторитет на ПОЛЬОВІЙ пробі. Проба мусить бути ПОВНОЮ: буферний pH,
    # друкована кислотність і водний pH лежать у додаткових колонках
    # протоколу, а не в основних ознаках поля. Без них `потреба()`
    # падала на слабобуферний шлях і казала «вапнувати не треба» навіть
    # там, де зони кислі — і U1 вироджувався в нуль.
    поле_проба = dict(дані.ознаки(поле) or {})
    поле_проба.update({к: в for к, в in (дані.хімія_плюс(поле) or {}).items()
                       if в is not None})
    польова = потреба_зони(поле_проба, культура)
    рівномірна = _ч(польова.get("норма_CaCO3_кг_га")) or 0.0
    рівномірна_практична = практична(рівномірна or None,
                                     _ч(поле_проба.get("ЄКО")), паспорт)

    зональні = {}
    for вид in СЦЕНАРІЇ:
        норми = _сценарій_норм(ід_зон, потреби, практичні, вид,
                               рівномірна_практична)
        рядки, ресурс_кг, площа_обробки = [], 0.0, 0.0
        продукт_кг = 0.0
        # ΔY поля — площинно-зважена сума ΔY ЗОН, а не частка, помножена
        # на поле: у зон різна втрата, тому різний досяжний урожай.
        дельта_га = {к: 0.0 for к in ЕФЕКТИВНІСТЬ}
        відомо_всі = True
        базовий_т = (врожай_ц / 10.0) if врожай_ц is not None else None
        for і in ід_зон:
            внесення = норми.get(і) or {}
            # ВНЕСЕНО — це CaCO₃-еквівалент ПРАКТИЧНОЇ норми продукту,
            # а не теоретична потреба: саме його порівнюємо з потребою.
            норма = _ч(внесення.get("caco3_applied_kg_ha"))
            продукт_га = _ч(внесення.get("product_kg_ha"))
            потр = _ч((потреби.get(і) or {}).get("норма_CaCO3_кг_га"))
            стеля = (потреби.get(і) or {}).get("стеля_H")
            буферна = (потреби.get(і) or {}).get("H_частка")
            га = площі[і]
            кг = (норма or 0.0) * га
            ресурс_кг += кг
            продукт_кг += (продукт_га or 0.0) * га
            if (норма or 0.0) > 0:
                площа_обробки += га
            відновлено, втрата, чому = {}, None, None
            зона_дy = {}
            for мітка, еф in ЕФЕКТИВНІСТЬ.items():
                від, втрата, чому = відгук_зони(
                    за_ід[і], культура, норма, потр, еф,
                    стеля_H=стеля, H_частка=буферна)
                відновлено[мітка] = (None if від is None else round(від, 6))
                д = дельта_врожаю(базовий_т, втрата, від)
                зона_дy[мітка] = д
                if д is None:
                    відомо_всі = False
                else:
                    дельта_га[мітка] += д * га
            рядки.append({
                "zone_id": і, "area_ha": га,
                "rate_caco3_applied_kg_ha": норма,
                "rate_product_kg_ha": продукт_га,
                "practical_rate_ceiling_intervened": bool(
                    внесення.get("ceiling_intervened")),
                "practical_rate_reason": внесення.get("reason"),
                "closed_share_of_requirement": внесення.get(
                    "closed_share_of_requirement"),
                "zone_requirement_caco3_kg_ha": потр,
                "requirement_status": (потреби.get(і) or {}).get("статус"),
                "applied_share_of_requirement": (
                    round(min((норма or 0.0) / потр, 1.0), 4)
                    if потр else None),
                "resource_caco3_kg": round(кг, 2),
                "loss_fraction_recovered": відновлено,
                "loss_fraction_now": (None if втрата is None
                                      else round(втрата, 6)),
                "delta_y_t_ha": зона_дy,
                "delta_y_is_modelled_not_measured": True,
                "baseline_yield_is_the_field_yield_not_a_zone_yield": True,
                "ph_kcl": _ч(за_ід[і].get("pH_KCl")),
                "exchangeable_acidity_percent": _ч(
                    за_ід[і].get("H_percent")),
                "cec_band_ceiling_h_percent": _ч(стеля),
                "buffer_derived_hydrogen_share": _ч(буферна),
                "cec": _ч(за_ід[і].get("ЄКО")),
                "p_method": за_ід[і].get("P_method"),
                "sampled_at": за_ід[і].get("дата_відбору"),
                "why_no_response": чому,
            })
        дy = {к: (round(дельта_га[к] / сума_площ, 6) if сума_площ else None)
              for к in ЕФЕКТИВНІСТЬ}
        продукт_га_серед = (round(продукт_кг / сума_площ, 3)
                            if сума_площ else None)
        зональні[вид] = {
            "scenario": вид,
            "zones": рядки,
            "resource_caco3_kg_field": round(ресурс_кг, 2),
            "resource_caco3_kg_ha_field_average": (
                round(ресурс_кг / сума_площ, 3) if сума_площ else None),
            "resource_quantity_rule": "sum(zone_area_ha * zone_rate_kg_ha)",
            "treated_area_ha": round(площа_обробки, 4),
            "product_kg_ha": продукт_га_серед,
            "product_t_field": round(продукт_кг / 1000.0, 4),
            "product_cce_percent": (ВАП.CCE_паспорта(паспорт)
                                    if паспорт else None),
            "product_rule": ("sum(zone_area_ha * practical product rate), "
                             "capped by the CEC ceiling of the authority"),
            "delta_y_t_ha_area_weighted": дy,
            "delta_y_is_modelled_not_measured": True,
            "delta_y_rule": ("area-weighted sum of per-zone delta-Y, not a "
                             "field fraction: zones differ in current loss, "
                             "so they differ in achievable yield"),
            "all_zones_have_a_response": відомо_всі,
        }

    return dict(основа, state="EVALUATED", measured_zones=len(ід_зон),
                area_reconciliation=звірка,
                uniform_improved_rate_caco3_kg_ha=рівномірна,
                uniform_improved_basis=(
                    "the same liming authority run on the field-level "
                    "laboratory sample, applied as ONE rate everywhere"),
                u0_basis=(
                    "declared scenario baseline of no corrective liming: the "
                    "operation journal of this snapshot carries no liming "
                    "column at all, so an actual uniform lime rate is NOT "
                    "documented and is not assumed to be zero as a fact"),
                u0_is_a_documented_practice=False,
                u0_is_an_explicit_scenario_baseline=True,
                baseline_yield_t_ha=(None if врожай_ц is None
                                     else round(врожай_ц / 10.0, 4)),
                horizon=горизонт,
                scenarios=зональні)


def _грн(x):
    return None if x is None else round(float(x), 2)


# ── МЕЛІОРАНТ · ІЗ ЧИННОГО БЮДЖЕТНОГО ДОВІДНИКА, НЕ З НОВОГО ────────────
#
# Ціна меліоранта — це витрата, і її авторитет — бюджетний довідник
# (`app/core/money.py`), а НЕ погосподарський реєстр цін ПРОДУКЦІЇ. Другого
# джерела цін тут не зʼявляється: читається той самий файл тим самим
# завантажувачем, і провенанс рядка їде в payload як є.
ОЗНАКИ_МЕЛІОРАНТА = ("дефекат", "вапн", "доломіт", "крейд")
_CaO_У_CaCO3 = 1.7848   # молярний перерахунок CaO → CaCO₃-еквівалент


def _частка(текст, оксид):
    """«CaO 42 %» → 42.0. Без числа — `None`, без вгадувань."""
    якщо = re.search(оксид + r"\s*([0-9]+(?:[.,][0-9]+)?)", str(текст or ""))
    return float(якщо.group(1).replace(",", ".")) if якщо else None


def меліорант(довідники):
    """Рядок меліоранта з бюджетного довідника плюс його паспорт.

    Повертає `(запис, паспорт)`. Якщо меліоранта в довіднику немає —
    `(None, None)`, і вартість ресурсу не вигадується.
    """
    for р in (довідники or {}).get("матеріали") or ():
        імʼя = str(р.get("назва") or "").lower()
        if not any(о in імʼя for о in ОЗНАКИ_МЕЛІОРАНТА):
            continue
        CaO = _частка(р.get("діюча"), "CaO")
        MgO = _частка(р.get("діюча"), "MgO")
        if CaO is None and MgO is None:
            continue
        паспорт = {"CaO": CaO, "MgO": MgO, "база": р.get("назва"),
                   "протокол": р.get("джерело_ціни")}
        return р, паспорт
    return None, None


def економіка(зведення, ворота_культури, ціна_продукту=None):
    """Гроші трьох сценаріїв і ТРИ телескопічні різниці.

    `ворота_культури` — чинні ворота ціни ТІЄЇ Ж культури (`гроші`).
    `ціна_продукту` — запис меліоранта з бюджетного довідника; без нього
    вартість ресурсу не вигадується, а поріг окупності все одно є.

    ЩО РОЗДІЛЕНО. Вартість врожайного відгуку, вартість ресурсу і
    НЕВІДОМА надбавка за змінну норму — три різні речі. Чистого числа
    немає, доки склад витрат неповний; замість нього йде ПОРІГ: наскільки
    дорогою може бути диференціація, щоб вона ще себе виправдала.
    """
    if зведення.get("state") != "EVALUATED":
        return dict(зведення)
    сценарії = зведення["scenarios"]
    площа = (зведення.get("area_reconciliation") or {}).get("zone_area_sum_ha")
    придатна = bool((ворота_культури or {}).get("eligible"))
    ціна_т = _ч((ворота_культури or {}).get("price_uah_t"))
    ціна_прод_т = _ч((ціна_продукту or {}).get("ціна"))

    гроші = {}
    for вид, с in сценарії.items():
        дy = с.get("delta_y_t_ha_area_weighted") or {}
        врожай = {к: (_грн(в * ціна_т) if (в is not None and придатна)
                      else None) for к, в in дy.items()}
        тонн = с.get("product_t_field")
        ресурс_поле = (_грн(тонн * ціна_прод_т)
                       if (тонн is not None and ціна_прод_т is not None)
                       else None)
        ресурс_га = (_грн(ресурс_поле / площа)
                     if (ресурс_поле is not None and площа) else None)
        гроші[вид] = {
            "scenario": вид,
            "crop_response_value_uah_ha": врожай,
            "crop_response_value_state": (
                "VALUED" if придатна else НЕМА_ЦІНИ_КУЛЬТУРИ),
            "resource_cost_uah_ha": ресурс_га,
            "resource_cost_uah_field": ресурс_поле,
            "resource_cost_state": (
                "VALUED" if ресурс_га is not None else НЕМА_ЦІНИ_ПРОДУКТУ),
            "resource_price_provenance": (ціна_продукту or {}).get(
                "джерело_ціни"),
            "resource_price_date": (ціна_продукту or {}).get("дата_ціни"),
            "resource_price_is_an_invoice": False,
            "gross_minus_resource_uah_ha": {
                к: (_грн(в - ресурс_га)
                    if (в is not None and ресурс_га is not None) else None)
                for к, в in врожай.items()},
            "variable_rate_operation_cost_uah_ha": None,
            "variable_rate_operation_cost_state": НЕМА_ВАРТОСТІ_VRA,
            "net_uah_ha": None,
            "net_state": НЕМА_ВАРТОСТІ_VRA,
            "net_why": ("the surcharge for variable-rate application, maps "
                        "and equipment has no price authority in this "
                        "snapshot, so NET is null rather than invented; the "
                        "break-even below says how large it may be"),
        }

    def різниця(а, б, мітка, сенс):
        """`а − б` в ОДНІЙ метриці: валовий відгук мінус ресурс."""
        па, пб = гроші[а], гроші[б]
        вихід = {"contrast": мітка, "meaning": сенс,
                 "is_an_independent_benefit": False,
                 "telescoping_with_the_other_contrasts": True}
        for к in ЕФЕКТИВНІСТЬ:
            ва = (па["gross_minus_resource_uah_ha"] or {}).get(к)
            вб = (пб["gross_minus_resource_uah_ha"] or {}).get(к)
            вихід[к] = _грн(ва - вб) if (ва is not None and вб is not None) \
                else None
        # Фізична різниця лишається видимою навіть без грошей.
        for к in ЕФЕКТИВНІСТЬ:
            да = (сценарії[а]["delta_y_t_ha_area_weighted"] or {}).get(к)
            дб = (сценарії[б]["delta_y_t_ha_area_weighted"] or {}).get(к)
            вихід["delta_y_t_ha_" + к] = (
                round(да - дб, 6) if (да is not None and дб is not None)
                else None)
        ра = па.get("resource_cost_uah_ha")
        рб = пб.get("resource_cost_uah_ha")
        вихід["resource_cost_difference_uah_ha"] = (
            _грн(ра - рб) if (ра is not None and рб is not None) else None)
        return вихід

    контрасти = {
        "U1-U0": різниця(U1, U0, "U1-U0",
                         "value of a better UNIFORM decision, before any "
                         "differentiation"),
        "Z-U1": різниця(Z, U1, "Z-U1",
                        "value added by executing per measured zone rather "
                        "than one uniform rate"),
        "Z-U0": різниця(Z, U0, "Z-U0",
                        "total change from the declared baseline practice"),
    }
    # ПОРІГ ОКУПНОСТІ ДИФЕРЕНЦІАЦІЇ. Саме `Z−U1` платить за змінну норму:
    # покращення рівномірного рішення змінної норми не потребує.
    поріг = {к: контрасти["Z-U1"].get(к) for к in ЕФЕКТИВНІСТЬ}
    висновок = {
        "break_even_variable_rate_surcharge_uah_ha": поріг,
        "rule": ("differentiation pays only while the variable-rate "
                 "surcharge stays below Z-U1"),
        "differentiation_is_worthwhile": {
            к: (None if в is None else в > 0) for к, в in поріг.items()},
        "why_it_may_not_be": (
            "if one uniform rate already lands close to what every zone "
            "needs, Z-U1 is near zero or negative and working by zones "
            "costs more than it returns"),
    }
    return dict(зведення, money=гроші, contrasts=контрасти,
                differentiation_verdict=висновок,
                money_is_gross_not_net=True,
                three_contrasts_are_not_independent_benefits=True)


def специфікація():
    """Машиночитний контракт зональної економіки."""
    return {
        "schema": "fieldfactor.screen03-zonal-economics/v1.0",
        "version": ВЕРСІЯ,
        "scenarios": list(СЦЕНАРІЇ),
        "contrasts": ["U1-U0", "Z-U1", "Z-U0"],
        "contrasts_are_telescoping_not_additive": True,
        "all_three_contrasts_may_be_negative": True,
        "zonal_management_is_profitable_by_definition": False,
        "equal_area_split_used": False,
        "zone_area_source": "measured zonal geometry",
        "zonal_yield_was_measured": False,
        "resource_quantity_rule": "sum(zone_area_ha * zone_rate_kg_ha)",
        "response_authority": "app/core/liming.py + app/core/відгук_ґрунту.py",
        "second_response_curve_created": False,
        "second_price_source_created": False,
        "effect_identity": ТОЖСАМІСТЬ,
        "overlap": dict(ПЕРЕТИН),
        "heuristic": dict(ЕВРИСТИКА),
        "blocked_reasons": sorted({
            НЕМА_ПЛОЩІ, НЕМА_ЗОН, НЕМА_ВІДГУКУ, НЕМА_ЦІНИ_ПРОДУКТУ,
            НЕМА_ЦІНИ_КУЛЬТУРИ, НЕМА_ВАРТОСТІ_VRA}),
    }
