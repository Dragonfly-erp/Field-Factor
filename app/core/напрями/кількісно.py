# -*- coding: utf-8 -*-
"""Кількісний шар девʼяти напрямів · рахує все, що можна захистити.

ЩО ЦЕ ТАКЕ. Місце, де напрям перестає бути якісною карткою й віддає числа:
факти поля, діагностичні оцінки за джерельними моделями й умовні
прогнозні сценарії. Кожне число несе свій СТАТУС, свій РІВЕНЬ доказу й
причину, якщо його немає.

ТРИ РІВНІ ДОКАЗУ — НІКОЛИ НЕ ЗЛИВАЮТЬСЯ.

    A · ФАКТ ПОЛЯ          виміряно або задокументовано: врожай, pH, P, K,
                           внесене, обробки, зони, дати. Рахуємо все, що
                           можна порахувати.
    B · ДІАГНОСТИКА АБО    що агрономічна наука каже про такий стан. Крива
        СЦЕНАРІЙ           відгуку, перенесена з чужих дослідів, сценарій
                           «що буде, якщо». ОГОЛОШУЄ своє джерело,
                           переносність і невизначеність.
    C · СУВОРА АТРИБУЦІЯ   те, що пройшло замок контракту атрибуції. Живе
                           в P2 і тільки там.

РІВЕНЬ B НЕ СТАЄ НЕВАЛІДНИМ ЧЕРЕЗ ТЕ, ЩО НЕ ДОРІС ДО C. Відмова на одному
щаблі не вбиває інших: заблокована сувора атрибуція не блокує діагностику,
відсутня ціна не блокує фізичний ΔY, відсутня модель відгуку не блокує
фактичних показників.

ДЕВʼЯТЬ ЕФЕКТІВ НЕ СУМУЮТЬСЯ ДО ЗНАКОВОГО РОЗРИВУ — і не мають. Поле це
відкрита система: обмежувальний фактор міняє відгук на інший, сприятливий
частково компенсує несприятливий. Нерозкладений залишок — честний
результат. Єдина тожсамість, яка тут обовʼязкова, — грошова:
`сувора атрибуція + нічия = придатний недобір`, і вона живе в леджері.

ЧОГО ТУТ НЕ З'ЯВЛЯЄТЬСЯ. Друга онтологія причин. Другий еталон. Другий
водний рушій. Другий калькулятор вапна. Вигаданий нуль. Вигадана точність.
"""
import statistics as st

from app.core import evidence_runtime as E
from app.core import відгук_ґрунту as ВГ

ВЕРСІЯ = "screen03-quantities/1.0.0"

# ── СТАТУС РЕЗУЛЬТАТУ · що саме сталося з цим числом ──────────────────────
ПОРАХОВАНО = "COMPUTED"
ПОРАХОВАНО_НУЛЬ = "COMPUTED_ZERO"
ПЕРЕНЕСЕНА_МОДЕЛЬ = "MODELLED_TRANSFERRED"
ЛИШЕ_ДІАГНОСТИКА = "DIAGNOSTIC_ONLY"
ЗАБЛОКОВАНО = "BLOCKED_WITH_REASON"
НЕ_ЗАСТОСОВНО_РЕЗУЛЬТАТ = "NOT_APPLICABLE"
СТАТУСИ = (ПОРАХОВАНО, ПОРАХОВАНО_НУЛЬ, ПЕРЕНЕСЕНА_МОДЕЛЬ, ЛИШЕ_ДІАГНОСТИКА,
           ЗАБЛОКОВАНО, НЕ_ЗАСТОСОВНО_РЕЗУЛЬТАТ)

# ── РІВЕНЬ ДОКАЗУ ─────────────────────────────────────────────────────────
РІВЕНЬ_ФАКТ = "A_ESTABLISHED_FIELD_FACT"
РІВЕНЬ_ДІАГНОЗ = "B_AGRONOMIC_DIAGNOSTIC_OR_SCENARIO"
РІВЕНЬ_СУВОРО = "C_STRICT_HISTORICAL_ATTRIBUTION"
РІВНІ = (РІВЕНЬ_ФАКТ, РІВЕНЬ_ДІАГНОЗ, РІВЕНЬ_СУВОРО)

# ── ЧОМУ ЧИСЛА НЕМАЄ · точні перешкоди, не «невідомо» ────────────────────
НЕМА_ВИМІРУ = "MISSING_PRIMARY_MEASUREMENT"
НЕМА_МЕТОДУ = "MISSING_SOURCE_COMPATIBLE_METHOD"
ЧАС_НЕСУМІСНИЙ = "TEMPORALLY_INCOMPATIBLE_EVIDENCE"
ПЕРЕНОС_НЕ_ПЕРЕВІРЕНИЙ = "UNVALIDATED_EXTERNAL_TRANSFER"
РИЗИК_ПОДВІЙНОГО = "OVERLAP_OR_DOUBLE_COUNTING_RISK"
НЕМА_ВІДГУКУ_ДІЇ = "MISSING_ACTION_RESPONSE_MODEL"
НЕМА_ПРОВЕНАНСУ_ЦІНИ = "MISSING_PRICE_PROVENANCE"
ЗАМОК_КОНТРАКТУ = "LOCKED_CONTRACT_PROHIBITS_THIS_OUTPUT"
ПЕРЕШКОДИ = (НЕМА_ВИМІРУ, НЕМА_МЕТОДУ, ЧАС_НЕСУМІСНИЙ,
             ПЕРЕНОС_НЕ_ПЕРЕВІРЕНИЙ, РИЗИК_ПОДВІЙНОГО, НЕМА_ВІДГУКУ_ДІЇ,
             НЕМА_ПРОВЕНАНСУ_ЦІНИ, ЗАМОК_КОНТРАКТУ)

# Авторитет кривої відгуку ґрунту · статус оголошений у самому файлі.
АВТОРИТЕТ_ҒРУНТУ = "app/core/фактор_поля/params/відгук_на_рівень.json"
СТАТУС_АВТОРИТЕТУ = "PROVISIONAL"
ПЕРЕНОСНІСТЬ_КРИВОЇ = (
    "transferred: the response levels come from trials at other latitudes and "
    "on other soils; the file declares this itself")


def величина(значення, одиниця, статус=None, рівень=РІВЕНЬ_ФАКТ, метод=None,
             джерело=None, невизначеність=None, перешкода=None, чому=None,
             **додатково):
    """Одне число з усім, що робить його перевірюваним.

    `None` НІКОЛИ не стає нулем: якщо значення невідоме, статус каже, чому.
    """
    if статус is None:
        if значення is None:
            статус = ЗАБЛОКОВАНО if перешкода else НЕ_ЗАСТОСОВНО_РЕЗУЛЬТАТ
        elif isinstance(значення, (int, float)) and abs(float(значення)) <= 1e-12:
            статус = ПОРАХОВАНО_НУЛЬ
        else:
            статус = ПОРАХОВАНО
    вихід = {
        "value": значення,
        "unit": одиниця,
        "status": статус,
        "evidence_level": рівень,
        "method": метод,
        "source": джерело,
        "uncertainty": невизначеність,
        "obstruction": перешкода,
        "why": чому,
        "null_is_not_zero": True,
    }
    вихід.update(додатково)
    return вихід


def заблоковано(одиниця, перешкода, чому, рівень=РІВЕНЬ_ФАКТ, **додатково):
    """Числа немає — і причина названа точно, а не словом «невідомо»."""
    return величина(None, одиниця, ЗАБЛОКОВАНО, рівень,
                    перешкода=перешкода, чому=чому, **додатково)


# ── СЦЕНАРІЙ МАЙБУТНЬОЇ ДІЇ ───────────────────────────────────────────────

def сценарій(дія, базова_лінія, альтернатива, дельта, одиниця="t/ha",
             застосовність=None, доказ=None, невизначеність=None, ризик=None,
             статус=None, рівень=РІВЕНЬ_ДІАГНОЗ, модель=None, **додатково):
    """Умовний сценарій: дія · база · альтернатива · ΔY · доказ · ризик.

    ЦЕ НЕ ІСТОРИЧНА ВТРАТА. Історична втрата каже, що СТАЛОСЬ; сценарій
    каже, що МОЖЕ дати зміна управління. Історичний недобір сюда не
    переписується: сценарій стоїть на власній моделі відгуку або не
    існує взагалі.
    """
    вихід = {
        "action_id": дія,
        "baseline": базова_лінія,
        "alternative": альтернатива,
        "conditional_delta_y": дельта,
        "unit": одиниця,
        "applicability": застосовність,
        "evidence": доказ,
        "uncertainty": невизначеність,
        "risk": ризик,
        "response_model": модель,
        "status": статус or (ЗАБЛОКОВАНО if дельта is None
                             else ПЕРЕНЕСЕНА_МОДЕЛЬ),
        "evidence_level": рівень,
        "is_a_historical_loss": False,
        "is_recovered_historical_shortfall": False,
        "is_a_confirmed_prescription": False,
        "preplanning_gross_uah_per_ha": None,
    }
    вихід.update(додатково)
    return вихід


# ── ЖИВЛЕННЯ · ДІАГНОСТИКА Й СЦЕНАРІЙ НА ЧИННІЙ КРИВІЙ ───────────────────

# Показники кривої відгуку → канонічні дії корекції.
ЕЛЕМЕНТ_ДІЯ = {
    "P": "action.correct_phosphorus",
    "K": "action.correct_potassium",
    "Mg": "action.correct_magnesium",
    "S": "action.correct_sulfur",
    "pH": "action.liming",
    "N": "action.adjust_nitrogen_rate",
}


def проба_поля(ознаки, хімія):
    """Рядок протоколу у вигляді, який читає авторитет відгуку ґрунту.

    Імена колонок задає сам авторитет (`колонка` кожного показника), тому
    тут вони беруться з нього, а не вгадуються.
    """
    проба = {
        "P_Bray": ознаки.get("P_Bray_норм"),
        "K": ознаки.get("K"),
        "Mg": ознаки.get("Mg"),
        "S": ознаки.get("S"),
        "ЄКО": ознаки.get("ЄКО"),
        "орг_вуглець": ознаки.get("орг_вуглець"),
        "H_percent": хімія.get("H_percent"),
        "pH_H2O": хімія.get("pH_H2O"),
        "pH_буф": хімія.get("pH_буф"),
        "pH_KCl": ознаки.get("pH_KCl"),
        "N_мін": ознаки.get("N_мін"),
    }
    if ознаки.get("орг_речовина") is not None and проба["орг_вуглець"] is None:
        # Органічний вуглець ≈ органічна речовина / 1,724 (Van Bemmelen).
        проба["орг_вуглець"] = round(float(ознаки["орг_речовина"]) / 1.724, 4)
    return проба


def відгук_елемента(ключ, проба, культура, врожай_ц_га):
    """Що чинна крива відгуку каже про цей елемент на цьому полі.

    Віддає три різні числа й не плутає їх:

        relative_yield     частка досяжного при ТАКОМУ рівні
        diagnostic_loss    скільки врожаю коштує цей рівень · ДІАГНОСТИКА
        prospective_gain   що дала б корекція до критичного рівня · СЦЕНАРІЙ

    Обидва останніх — рівень B: крива перенесена з чужих дослідів, і її
    статус у файлі оголошений як попередній. Суворою історичною причиною
    вона не стає й грошей не отримує.
    """
    try:
        ry = ВГ.відносний_урожай(ключ, проба, культура)
        частка = ВГ.втрата(ключ, проба, культура)
        недобір_ц = ВГ.недобір_ц_га(ключ, проба, врожай_ц_га, культура)
        рівень_кр, звідки = ВГ.критичний_рівень(ключ, культура,
                                                проба.get("ЄКО"))
        стеля = ВГ.стеля_спрацювала(ключ, проба, культура)
    except Exception as біда:               # noqa: BLE001 — причина їде читачеві
        return {"indicator": ключ, "error": "%s: %s" % (type(біда).__name__,
                                                        біда)}
    пок = (ВГ.параметри()["показники"] or {}).get(ключ) or {}
    виміряне = проба.get(пок.get("колонка"))
    джерела = ВГ.джерела(ключ) if hasattr(ВГ, "джерела") else None
    return {
        "indicator": ключ,
        "indicator_name": пок.get("назва"),
        "measured": виміряне,
        "measured_unit": пок.get("одиниця"),
        "extraction": пок.get("витяжка"),
        "critical_level": рівень_кр,
        "critical_level_origin": звідки,
        "relative_yield": None if ry is None else round(float(ry), 4),
        "loss_fraction": None if частка is None else round(float(частка), 4),
        "diagnostic_loss_c_ha": None if недобір_ц is None else round(
            float(недобір_ц), 3),
        "curve": пок.get("крива"),
        "curve_ceiling_hit": стеля,
        "response_frequency": пок.get("частота_відгуку"),
        "sources": джерела,
        "authority_status": СТАТУС_АВТОРИТЕТУ,
        "transferability": ПЕРЕНОСНІСТЬ_КРИВОЇ,
    }


def живлення_кількісно(ознаки, хімія, культура, врожай_ц_га, елементи=None):
    """Повний кількісний розбір живлення: факт · діагностика · сценарій."""
    проба = проба_поля(ознаки, хімія)
    елементи = елементи or ("P", "K", "Mg", "S", "pH")
    рядки, сценарії = [], []
    діагностика_всього = 0.0
    порахованих = 0
    for ключ in елементи:
        р = відгук_елемента(ключ, проба, культура, врожай_ц_га)
        рядки.append(р)
        недобір = р.get("diagnostic_loss_c_ha")
        if недобір is not None:
            порахованих += 1
            діагностика_всього += float(недобір)
            if недобір > 0:
                сценарії.append(сценарій_елемента(ключ, р, культура))
    return {
        "indicators": рядки,
        "sample": {к: в for к, в in проба.items() if в is not None},
        "diagnostic_total_c_ha": (round(діагностика_всього, 3)
                                  if порахованих else None),
        "indicators_with_a_computed_loss": порахованих,
        "indicators_examined": len(рядки),
        # Сума діагностик НЕ дорівнює розриву врожаю — і не мусить.
        "diagnostic_total_equals_the_yield_gap": False,
        "diagnostic_total_is_strictly_attributed": False,
        "why_not_strictly_attributed":
            "the response authority is PROVISIONAL and transferred: it may "
            "split the soil-force budget, but it may not book a historical "
            "cause",
        "scenarios": сценарії,
        "authority": АВТОРИТЕТ_ҒРУНТУ,
        "authority_status": СТАТУС_АВТОРИТЕТУ,
    }


def сценарій_елемента(ключ, рядок, культура):
    """Що дала б корекція цього елемента до критичного рівня.

    ЯК САМЕ. Крива каже відносний урожай при поточному рівні (RY₀) і при
    критичному (RY_кр = 0,95 за означенням самої калібрувальної роботи).
    Відстань між ними — це умовний приріст, виражений у частці досяжного.
    Він НЕ дорівнює історичній втраті й не бере її числа.
    """
    ry = рядок.get("relative_yield")
    недобір = рядок.get("diagnostic_loss_c_ha")
    дія = ЕЛЕМЕНТ_ДІЯ.get(ключ)
    if ry is None or недобір is None or дія is None:
        return сценарій(
            дія or "action.soil_sampling",
            базова_лінія={"indicator": ключ, "measured": рядок.get("measured")},
            альтернатива="raise the level to the authority critical level",
            дельта=None, статус=ЗАБЛОКОВАНО,
            доказ=АВТОРИТЕТ_ҒРУНТУ,
            застосовність="the response curve returned no value for this "
                          "indicator on this field",
            обструкція=НЕМА_ВИМІРУ)
    цільовий_ry = ВГ.параметри()["критичний_це"]["відносний_урожай"]
    приріст_частка = max(0.0, float(цільовий_ry) - float(ry))
    return сценарій(
        дія,
        базова_лінія={"indicator": ключ, "measured": рядок.get("measured"),
                      "unit": рядок.get("measured_unit"),
                      "relative_yield_now": ry},
        альтернатива={"target": "authority critical level",
                      "target_level": рядок.get("critical_level"),
                      "relative_yield_at_target": цільовий_ry},
        дельта=round(float(недобір) / 10.0, 4),
        одиниця="t/ha",
        застосовність=("a corrective application is a decision for the next "
                       "season; the curve describes the level, not the "
                       "product or the rate"),
        доказ={"authority": АВТОРИТЕТ_ҒРУНТУ,
               "authority_status": СТАТУС_АВТОРИТЕТУ,
               "curve": рядок.get("curve"),
               "sources": рядок.get("sources"),
               "response_frequency": рядок.get("response_frequency")},
        невизначеність={
            "relative_yield_gain_fraction": round(приріст_частка, 4),
            "transferability": ПЕРЕНОСНІСТЬ_КРИВОЇ,
            "ceiling_hit": рядок.get("curve_ceiling_hit"),
            "bounded_range_supported": False,
            "why_no_range": "the authority publishes one response level per "
                            "indicator, not a distribution"},
        ризик=("correcting one element while another stays limiting may give "
               "no measurable response"),
        модель="відгук_ґрунту · мітчерліх/крива рівня",
        статус=ПЕРЕНЕСЕНА_МОДЕЛЬ)


# ── ВАПНУВАННЯ · ТЕОРЕТИЧНА ПОТРЕБА ЧИННОЇ МОДЕЛІ ───────────────────────

def вапнування_кількісно(застосовність, рядок_pH):
    """Числа вапнування — з ЧИННОЇ моделі, без другого калькулятора."""
    статус = застосовність.get("liming_model_status")
    потрібно = застосовність.get("liming_is_required")
    вихід = {
        "liming_model_status": статус,
        "liming_model_basis": застосовність.get("liming_model_basis"),
        "liming_required": потрібно,
        "theoretical_requirement_caco3_kg_ha": застосовність.get(
            "liming_requirement_caco3_kg_ha"),
        "requirement_interval_caco3_kg_ha": застосовність.get(
            "liming_requirement_interval"),
        "rate_source": застосовність.get("liming_model_rate_source"),
        "rate_is_computed_here": False,
        "rate_authority": "app/core/liming.py",
    }
    if потрібно and рядок_pH and рядок_pH.get("diagnostic_loss_c_ha"):
        вихід["scenario"] = сценарій(
            "action.liming",
            базова_лінія={"exchangeable_acidity_percent_of_cec":
                          рядок_pH.get("measured"),
                          "relative_yield_now":
                          рядок_pH.get("relative_yield")},
            альтернатива={"target": "the working band of the authority",
                          "liming_model_status": статус},
            дельта=round(float(рядок_pH["diagnostic_loss_c_ha"]) / 10.0, 4),
            застосовність=("the existing liming model concludes %r for this "
                           "field" % статус),
            доказ={"authority": АВТОРИТЕТ_ҒРУНТУ,
                   "authority_status": СТАТУС_АВТОРИТЕТУ,
                   "liming_model": "app/core/liming.py · потреба()"},
            невизначеність={"transferability": ПЕРЕНОСНІСТЬ_КРИВОЇ,
                            "lime_reaction_is_not_instant": True},
            ризик="over-liming raises pH beyond the band and can depress "
                  "micronutrient availability",
            модель="liming.потреба + відгук_ґрунту кислотність",
            статус=ПЕРЕНЕСЕНА_МОДЕЛЬ)
    else:
        вихід["scenario"] = None
        вихід["why_no_scenario"] = (
            "the existing liming model does not require liming on this field"
            if статус else "the existing liming model returned no status")
    return вихід


# ── РОТАЦІЯ · ФАКТИЧНІ ІНТЕРВАЛИ ────────────────────────────────────────

def ротація_кількісно(культура, попередники, сезони, сезон):
    """Факти послідовності: інтервал повернення, повтор, частка культури."""
    свої = [с for с in сезони if с.get("crop") == культура]
    роки = sorted(int(с["season"]) for с in свої if с.get("season"))
    інтервали = [b - a for a, b in zip(роки, роки[1:])] if len(роки) > 1 else []
    попередні = [п for п in (попередники or ()) if п]
    поспіль = 0
    for п in попередні:
        if п == культура:
            поспіль += 1
        else:
            break
    усіх = len([с for с in сезони if с.get("season")])
    return {
        "crop": культура,
        "seasons_of_this_crop": величина(len(свої), "seasons"),
        "share_of_the_recorded_rotation": величина(
            round(len(свої) / усіх, 4) if усіх else None, "fraction"),
        "return_interval_years": величина(
            min(інтервали) if інтервали else None, "years",
            чому=None if інтервали else "this crop appears once in the record"),
        "mean_return_interval_years": величина(
            round(st.mean(інтервали), 2) if інтервали else None, "years"),
        "consecutive_years_of_this_crop": величина(поспіль + 1, "years"),
        "declared_predecessors": величина(len(попередні), "seasons"),
        "recorded_horizon_years": величина(усіх, "seasons"),
        "rotation_rule_verdict_owner": "Cause Engine P1 · Т3/Т4",
    }


# ── ОБРОБІТОК · ЧАСТОТА І ОБЕРТАННЯ ПЛАСТА ──────────────────────────────

ОБЕРТАЛЬНІ = ("оранка", "плуг", "оборот")


def обробіток_кількісно(історія, сезон):
    """Факти обробітку: скільки операцій, скільки обертальних, яка частка."""
    усі = [з for з in історія if з.get("season") is not None]
    операцій = sum(len(з.get("tillage") or ()) for з in усі)
    обертальних = 0
    сезонів_з_обертанням = 0
    for з in усі:
        свої = [о for о in (з.get("tillage") or ())
                if any(с in str(о).lower() for с in ОБЕРТАЛЬНІ)]
        обертальних += len(свої)
        if свої:
            сезонів_з_обертанням += 1
    цей = next((з for з in усі if int(з["season"]) == int(сезон)), None)
    return {
        "seasons_with_a_tillage_record": величина(len(усі), "seasons"),
        "tillage_operations_recorded": величина(операцій, "operations"),
        "inversion_operations": величина(обертальних, "operations"),
        "seasons_with_inversion": величина(сезонів_з_обертанням, "seasons"),
        "inversion_frequency": величина(
            round(сезонів_з_обертанням / len(усі), 4) if усі else None,
            "fraction"),
        "this_season_operations": величина(
            len((цей or {}).get("tillage") or ()), "operations"),
        "this_season_tillage": list((цей or {}).get("tillage") or ()),
    }


# ── ЗАХИСТ · НАВАНТАЖЕННЯ Й ПОВТОРИ ─────────────────────────────────────

def захист_кількісно(події, діючі, moa_рядки):
    """Факти захисту: обробки за класами, діюча речовина, повтори MoA."""
    за_класом = {}
    for п in події:
        клас = str(п.get("клас") or "невідомо").strip()
        за_класом[клас] = за_класом.get(клас, 0) + 1
    грами = [float(р["г_д_р_на_га"]) for р in діючі
             if р.get("г_д_р_на_га") is not None]
    реконструйовані = sum(1 for р in діючі
                          if float(р.get("частка_реконструйована") or 0) > 0)
    повтори = {str(р.get("moa_group") or р.get("moa_code")):
               р.get("кількість_обробок_цим_moa_за_рік")
               for р in moa_рядки}
    return {
        "application_events": величина(len(події), "events"),
        "events_by_class": за_класом,
        "distinct_modes_of_action": величина(
            len({str(п.get("moa_code")) for п in події if п.get("moa_code")}),
            "modes"),
        "active_ingredient_load_g_ha": величина(
            round(sum(грами), 3) if грами else None, "g/ha",
            рівень=РІВЕНЬ_ДІАГНОЗ,
            статус=ПЕРЕНЕСЕНА_МОДЕЛЬ if грами else None,
            метод="product catalogue rate reconstruction",
            невизначеність="rate reconstructed for %d of %d rows"
                           % (реконструйовані, len(діючі)) if діючі else None,
            чому=None if грами else "no active ingredient row for this season"),
        "rate_is_a_measured_applied_dose": False,
        "applications_per_mode_of_action_this_season": повтори,
        "modes_applied_twice_or_more": величина(
            sum(1 for в in повтори.values() if (в or 0) >= 2), "modes"),
        "per_season_application_limit": заблоковано(
            "applications", НЕМА_МЕТОДУ,
            "no sourced per-season application limit for these modes of "
            "action on these crops"),
        "efficacy_percent": заблоковано(
            "percent", НЕМА_ВИМІРУ,
            "no scouting record of actual pressure and no efficacy function "
            "for these products on these crops"),
    }


# ── ТОЧНІСТЬ · ЗОНАЛЬНИЙ РОЗКИД І МЕЖІ СЦЕНАРІЮ ─────────────────────────

def точність_кількісно(зони, конфлікти, площа_га, розкид):
    """Факти простору плюс чесна межа змінної норми."""
    суттєві = [імʼя for імʼя, р in (розкид or {}).items()
               if (р.get("relative_spread") or 0) >= 0.30]
    return {
        "measured_zones": величина(len(зони), "zones"),
        "zone_conflicts": величина(len(конфлікти), "conflicts"),
        "field_area_ha": величина(площа_га, "ha"),
        "hectares_per_measured_zone": величина(
            round(float(площа_га) / len(зони), 3)
            if (площа_га and зони) else None, "ha/zone"),
        "indicators_with_material_spread": величина(len(суттєві), "indicators"),
        "spread_by_indicator": розкид,
        "variable_rate_delta_y": заблоковано(
            "t/ha", НЕМА_ВІДГУКУ_ДІЇ,
            "no measured per-zone yield and no uniform-versus-variable "
            "management contrast on this field: the gain from differentiating "
            "cannot be estimated, and soil variation alone does not establish "
            "it", рівень=РІВЕНЬ_ДІАГНОЗ),
        "zonal_correction_scenario_requires": [
            "measured per-zone yield OR a zonal management contrast",
            "a per-zone response model tied to the zonal indicator"],
    }


# ── ГІБРИД І СІВБА · ФАКТИ Й ЧЕСНІ МЕЖІ ─────────────────────────────────

def гібрид_кількісно(культура, історія, сезон, гібрид_назва):
    """Факти врожайної історії культури на полі. Контраст — не причинність."""
    свої = [(int(р["season"]), float(р["yield_c_ha"])) for р in історія
            if р.get("crop") == культура and р.get("yield_c_ha") is not None]
    свої.sort()
    цей = next((в for р, в in свої if р == int(сезон)), None)
    інші = [в for р, в in свої if р != int(сезон)]
    return {
        "hybrid_recorded": гібрид_назва,
        "seasons_of_this_crop_with_yield": величина(len(свої), "seasons"),
        "this_season_yield_c_ha": величина(цей, "c/ha"),
        "median_of_other_seasons_c_ha": величина(
            round(st.median(інші), 3) if інші else None, "c/ha"),
        "spread_of_other_seasons_c_ha": величина(
            round(max(інші) - min(інші), 3) if len(інші) > 1 else None, "c/ha"),
        "relative_to_own_median": величина(
            round(цей / st.median(інші), 4)
            if (цей and інші and st.median(інші)) else None, "ratio",
            рівень=РІВЕНЬ_ДІАГНОЗ, метод="own-field across-season contrast",
            невизначеність="confounded by weather and by every other "
                           "management decision of those seasons"),
        "contrast_is_a_causal_identification": False,
        "hybrid_response_delta_y": заблоковано(
            "t/ha", НЕМА_МЕТОДУ,
            "no catalogue of maturity group, drought or disease tolerance for "
            "the recorded hybrids, and no trial comparing them on this field",
            рівень=РІВЕНЬ_ДІАГНОЗ),
    }


def сівба_кількісно(дата, джерело, норма, фактична, вікно=None):
    """Факти сівби плюс точна причина, чому вікна немає."""
    return {
        "sowing_date": величина(дата, "date",
                                статус=ПОРАХОВАНО if дата else ЗАБЛОКОВАНО,
                                метод=джерело,
                                перешкода=None if дата else НЕМА_ВИМІРУ),
        "sowing_date_is_a_recorded_fact": фактична,
        "sowing_date_source": джерело,
        "seeding_rate": величина(норма, "units as recorded",
                                 чому=None if норма is not None
                                 else "no seeding rate in the record"),
        "agronomic_window": вікно or заблоковано(
            "day of year", НЕМА_МЕТОДУ,
            "no sourced optimal sowing window (date range and rate band) for "
            "this crop in this zone"),
        "timing_deviation_days": заблоковано(
            "days", НЕМА_МЕТОДУ,
            "a deviation needs a window to deviate from"),
        "sowing_response_delta_y": заблоковано(
            "t/ha", НЕМА_ВІДГУКУ_ДІЇ,
            "no published function mapping sowing date or seeding rate to a "
            "yield fraction for these crops in this zone",
            рівень=РІВЕНЬ_ДІАГНОЗ),
    }


def специфікація():
    """Машиночитний контракт кількісного шару."""
    return {
        "version": ВЕРСІЯ,
        "result_statuses": list(СТАТУСИ),
        "evidence_levels": list(РІВНІ),
        "obstruction_reasons": list(ПЕРЕШКОДИ),
        "soil_response_authority": АВТОРИТЕТ_ҒРУНТУ,
        "soil_response_authority_status": СТАТУС_АВТОРИТЕТУ,
        "soil_response_transferability": ПЕРЕНОСНІСТЬ_КРИВОЇ,
        "provisional_curve_may_book_a_historical_cause": False,
        "provisional_curve_may_support_a_diagnostic_or_scenario": True,
        "nine_direction_effects_sum_to_the_signed_gap": False,
        "diagnostic_total_is_not_the_yield_gap": True,
        "historical_shortfall_is_not_recoverable_opportunity": True,
        "null_is_never_zero": True,
        "second_response_authority_created": False,
        "second_liming_calculator_created": False,
    }
