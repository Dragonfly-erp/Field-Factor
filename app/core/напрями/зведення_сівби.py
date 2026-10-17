# -*- coding: utf-8 -*-
"""D2 · СЕРВЕРНЕ ЗВЕДЕННЯ ПЕЛЮСТКИ СІВБИ · уся послідовність в одному місці.

    актуальна подія → перевірені факти → погодний контекст →
    кандидати-аналоги → стан профілів → J і чотири доказові клітини →
    публічна аналітична проєкція

НАВІЩО ОКРЕМИЙ МОДУЛЬ. Кожна ланка вже існувала окремо й мала власну
названу відмову. Але «модуль проєкції існує» ще не означає, що пелюстка
її віддає: доки послідовність не зібрана в одному місці й не підключена
до серверного потоку, клієнт бачить або старий вихід, або нічого.

ГОЛОВНЕ ПРАВИЛО ЦЬОГО МОДУЛЯ. Без погоджених чисел результат НЕ
згортається в одне «не оцінено». Кожна клітина несе впорядкований
перелік `blockers` — усе, що САМЕ зараз стоїть на дорозі: і структурне
блокування профілю, і брак придатної дати, і односторонній пул, і
неповний погодний контекст, і закриті цінові ворота. Коли відомо, чого
бракує, це називають.

ЩО ЦЕЙ МОДУЛЬ НЕ РОБИТЬ. Не рахує ваг, порогів і причинності. Не
активує профілів. Не торкається клієнтських файлів візуалу. Не віддає
внутрішнього блоку назовні: публічним є лише те, що пройшло
`проєкція_сівби`.
"""
from app.core.напрями import аналоги_сівби as АН
from app.core.напрями import гроші_сівби as ГС
from app.core.напрями import подія_сівби as ПСВ
from app.core.напрями import погода_сівби as ПОГ
from app.core.напрями import присуд_сівби as ПРС
from app.core.напрями import проєкція_сівби as ПРО
from app.core.напрями import профіль_сівби as ПРОФ

ВЕРСІЯ = "d2-sowing-assembly/v1.0"

# ОГОЛОШЕНИЙ перелік потрібних показників добового ряду. Це заява про те,
# що D2 читає, а не поріг: порожній перелік робив би «повноту» порожньою
# умовою, і рік без жодного показника виглядав би готовим.
ПОКАЗНИКИ = ("temperature_2m_mean (°C)", "temperature_2m_min (°C)",
             "precipitation_sum (mm)")

# Коди блокувань · рівно ті, що мають фразу в словнику проєкції.
НЕ_ПОГОДЖЕНО = "PROFILE_PATHWAY_NOT_APPROVED"
БЕЗ_ДАТИ = "NO_FACTUAL_SOWING_DATE"
ІНТЕРВАЛ = "RECORD_IS_AN_INTERVAL_NOT_A_DAY"
ПОХОДЖЕННЯ = "PROVENANCE_NOT_ADMITTED"
ПОГОДА_НЕПОВНА = "WEATHER_CONTEXT_IS_INCOMPLETE"
ГОРИЗОНТ = "WORKING_HORIZON_IS_NOT_CHOSEN"
БЕЗ_КАНДИДАТІВ = "NO_CANDIDATES"
ОДНОБІЧНИЙ = "NO_SECOND_ARM_IN_THE_SAME_SEASON"
ЗОВНІШНІЙ_ПЛЮС = "EXTERNAL_HISTORICAL_PLUS_IS_NOT_ALLOWED_IN_V1"
ЦІНА_ЗАКРИТА = "PRICE_GATE_IS_CLOSED"
ЦІНА_ЧУЖОЇ = "PRICE_GATE_IS_FOR_ANOTHER_CROP"
БЕЗ_ПАРАМЕТРІВ = "PROFILE_PARAMETER_IS_NOT_DECLARED"
БЕЗ_БАЗИ_F = "FUTURE_BASE_IS_NOT_DECLARED"
БЕЗ_КРИВОЇ = "NO_SOURCED_RESPONSE_CURVE"
БЕЗ_ЗВЯЗКУ = "CONTRAST_EVALUATOR_NOT_CONNECTED"
БЕЗ_ДИЗАЙНУ = "LOCAL_CONTRAST_DESIGN_NOT_VALIDATED"
БЕЗ_ПОЛІТИК = "FUTURE_POLICIES_NOT_DECLARED"


def _дата_блокери(подія):
    """Чому немає придатного одного дня · саме з перевіреного контексту."""
    п = подія or {}
    if п.get("factual_single_day"):
        return []
    вхід = п.get("window_comparison_input") or {}
    стан = вхід.get("state") or ""
    якщо = [БЕЗ_ДАТИ]
    if п.get("factual_interval") or "INTERVAL" in стан:
        якщо.append(ІНТЕРВАЛ)
    причина = п.get("no_factual_date_reason") or ""
    if "PROVENANCE" in str(причина):
        якщо.append(ПОХОДЖЕННЯ)
    return якщо


def _погодні_блокери(звʼязок, погодний):
    якщо = []
    стан = (звʼязок or {}).get("state")
    if стан == ПОГ.БЕЗ_МЕТЕОТОЧКИ:
        якщо.append(ПОГ.БЕЗ_МЕТЕОТОЧКИ)
    elif стан == ПОГ.ТОЧКА_БЕЗ_РЯДУ:
        якщо.append(ПОГ.ТОЧКА_БЕЗ_РЯДУ)
    придатні = ((погодний or {}).get("admissible_years") or {}).get("years")
    if not придатні:
        якщо.append(ПОГОДА_НЕПОВНА)
    якщо.append(ГОРИЗОНТ)
    return якщо


def цінові_блокери(ворота_ціни, грошова_оцінка):
    """Чому гривні немає · саме з воріт ціни й грошового адаптера.

    Адаптер уже розрізняє закриті ворота й ворота ЧУЖОЇ культури;
    тут його присуд читається, а не перераховується вдруге.
    """
    в = ворота_ціни if isinstance(ворота_ціни, dict) else {}
    стан = (грошова_оцінка or {}).get("state")
    if стан == ГС.ЦІНА_ІНШОЇ_КУЛЬТУРИ:
        return [ЦІНА_ЧУЖОЇ]
    return [] if в.get("eligible") else [ЦІНА_ЗАКРИТА]


def _пулові_блокери(пул):
    баланс = (пул or {}).get("balance") or {}
    if not баланс.get("candidates"):
        return [БЕЗ_КАНДИДАТІВ]
    if not баланс.get("both_arms_present"):
        return [ОДНОБІЧНИЙ]
    return []


def _база_опис(пул):
    """Структурований код бази порівняння · текст складе проєкція."""
    баланс = (пул or {}).get("balance") or {}
    якщо_раніше = bool(баланс.get("earlier_arm_within_the_same_season"))
    якщо_пізніше = bool(баланс.get("later_arm_within_the_same_season"))
    if якщо_раніше and якщо_пізніше:
        код = "BOTH_ARMS_IN_THE_SAME_SEASON"
    elif якщо_раніше:
        код = "EARLIER_SOWING_IN_THE_SAME_SEASON"
    elif якщо_пізніше:
        код = "LATER_SOWING_IN_THE_SAME_SEASON"
    else:
        код = "NO_REFERENCE_ESTABLISHED"
    return {"reference_arm": код,
            "same_harvest_season": bool(
                баланс.get("same_harvest_season_candidates"))}


def клітини(дозволи, пул, погодний, звʼязок, подія, ворота_ціни, культура):
    """Чотири доказові читання · кожне з ПЕРЕЛІКОМ своїх блокувань."""
    дата_блок = _дата_блокери(подія)
    погода_блок = _погодні_блокери(звʼязок, погодний)
    пул_блок = _пулові_блокери(пул)
    баланс = (пул or {}).get("balance") or {}
    грошові = {ш: ГС.оцінити(культура, ш, None, ворота_ціни or {})
               for ш in ("S", "F")}
    ціна_блок = {ш: цінові_блокери(ворота_ціни, грошові[ш])
                 for ш in ("S", "F")}

    def зібрати(шлях, походження, власні, числові_факти=None):
        дозвіл = дозволи.get(шлях) or {}
        блокери = []
        if not дозвіл.get("allowed"):
            блокери.append(НЕ_ПОГОДЖЕНО)
        for код in власні:
            if код not in блокери:
                блокери.append(код)
        for код in ціна_блок[шлях]:
            if код not in блокери:
                блокери.append(код)
        if БЕЗ_КРИВОЇ not in блокери:
            блокери.append(БЕЗ_КРИВОЇ)
        блокери.append(БЕЗ_ЗВЯЗКУ)
        вміст = {
            "state": "NOT_EVALUATED" if блокери else "OPEN",
            "reason": блокери[0] if блокери else None,
            "blockers": блокери,
            "approval_state": дозвіл.get("state"),
            "evidence_origin": походження,
            "numeric_eligibility": "NOT_EVALUATED",
            "sign_is_actual_minus_reference": шлях == "S",
            "value_t_ha": None,
            "value_uah_per_ha": None,
            "units": "NONE",
            # Candidate availability is not an established comparison design.
            "baseline": {"reference_arm": "NO_REFERENCE_ESTABLISHED"},
        }
        if числові_факти:
            вміст.update(числові_факти)
        return вміст

    локальні_факти = {
        "evidence_class": (пул or {}).get("evidence_class"),
        "candidate_events": баланс.get("candidates"),
        "independent_fields": баланс.get("independent_fields"),
        "both_arms_present": bool(баланс.get("both_arms_present")),
    }
    return {
        "S_local": зібрати("S", "LOCAL", дата_блок + погода_блок + пул_блок + [БЕЗ_ДИЗАЙНУ],
                           локальні_факти),
        # The external-positive restriction is sign dependent and belongs to
        # the contrast gate. It must not blanket-block an external negative S.
        "S_external": зібрати("S", "EXTERNAL", дата_блок + погода_блок),
        # F can use an explicitly conditional policy and an independent base.
        # Historical A-date and its peer pool are not universal F prerequisites.
        "F_local": зібрати("F", "LOCAL", [БЕЗ_ПОЛІТИК, БЕЗ_БАЗИ_F, БЕЗ_ДИЗАЙНУ]),
        "F_external": зібрати("F", "EXTERNAL", [БЕЗ_ПОЛІТИК, БЕЗ_БАЗИ_F]),
    }


def внутрішнє(ц, дані, подія=None, добові=None, показники=ПОКАЗНИКИ):
    """Уся послідовність як ВНУТРІШНІЙ блок. Назовні він не йде.

    Публічним стає лише результат `проєкція_сівби.проєкція`, і саме це
    розділення не дозволяє «просто віддати все, що зібрали».
    """
    поле, культура, сезон = ц["field"], ц["crop"], ц["season"]
    подія = подія or ПСВ.для_цілі(поле, культура, сезон, дані)
    цільова = подія.get("target_event") or {}
    день = подія.get("factual_single_day")
    реєстр_поля = (getattr(дані, "реєстр", None) or {}).get(поле)
    добові = добові if добові is not None else getattr(дані, "добові_ряди",
                                                       None)
    звʼязок = ПОГ.ряд_поля(реєстр_поля, добові, поле)
    погодний = ПОГ.контекст(звʼязок.get("series") or {}, день,
                            культура=культура,
                            метеоточка=звʼязок.get("weather_point"),
                            потрібні_показники=показники)
    пул = АН.пул(поле, культура, сезон, дані)
    дозволи = {ш: ПРОФ.дозвіл(культура, ш) for ш in ПРОФ.ШЛЯХИ}
    ворота_ціни = (дані.ворота_ціни(культура)
                   if hasattr(дані, "ворота_ціни") else {})
    # No horizon has been selected. An approval signature alone must not
    # silently turn the full weather archive into an authorized horizon.
    j = ПРС.присуд(культура, день, звʼязок.get("series") or {}, ())
    # A signed J card does not authorize choosing all available weather years.
    # The working-horizon selector is not yet implemented/approved.
    if ГОРИЗОНТ in _погодні_блокери(звʼязок, погодний):
        j = dict(j, **{"class": "UNKNOWN", "penalty_flag": "UNKNOWN"})
    межі_j = j.get("boundaries") or {}
    параметри_j = [і for і in (межі_j.get("missing_parameters") or ())
                   if isinstance(і, str)]
    # Стан меж — це окрема причина, і вона мусить дійти до клієнта:
    # «профіль не погоджено» і «у профілі немає gdd_core_low» — різні
    # речі, і друга без першої теж буває.
    стан_меж = [к for к in (ПРС.БЕЗ_ПАРАМЕТРА if параметри_j else None,
                            межі_j.get("state")) if к] \
        if межі_j.get("state") != ПРС.МЕЖІ_ВСТАНОВЛЕНО else []
    присуд_блок = {
        "class": j.get("class") or "UNKNOWN",
        "penalty_flag": j.get("penalty_flag") or "UNKNOWN",
        "boundaries_state": межі_j.get("state"),
        "missing_profile_parameters": параметри_j,
        "blockers": ([] if (дозволи["J"] or {}).get("allowed")
                     else [НЕ_ПОГОДЖЕНО])
        + стан_меж
        + _дата_блокери(подія) + _погодні_блокери(звʼязок, погодний),
        "why_not_established": [НЕ_ПОГОДЖЕНО] if not (
            дозволи["J"] or {}).get("allowed") else [],
        "weather_context_state": (погодний.get("admissible_years")
                                  or {}).get("state"),
        "working_horizon_state": (погодний.get("working_horizon")
                                  or {}).get("state"),
        "admissible_weather_years": len(
            ((погодний.get("admissible_years") or {}).get("years") or ())),
        "window_profile_id": (дозволи["J"] or {}).get("profile_id"),
        "window_version": (дозволи["J"] or {}).get("profile_version"),
    }
    в = ворота_ціни if isinstance(ворота_ціни, dict) else {}
    якщо_чужа = (в.get("crop") is not None
                 and str(в.get("crop")) != str(культура))
    if якщо_чужа:
        # Ціна чужої культури не описує цього посіву нічим, навіть
        # класом і датою: вона просто не про нього.
        в = {}
    ціна = {імʼя: значення for імʼя, значення in (
        ("price_as_of", в.get("as_of_date")),
        # Повний текст джерела ціни НЕ переписується в пелюстку:
        # він уже є у грошовому блоці payload і належить
        # грошовому контракту, не D2.
        ("price_source_is_declared", bool(в.get("source"))
         if в else None),
        ("price_class", в.get("price_class")),
        ("vat_status", в.get("vat_status")),
        ("delivery_basis", в.get("delivery_basis")),
        ("currency", "UAH" if в.get("eligible") else None),
    ) if значення is not None}
    return {
        "module_version": ВЕРСІЯ,
        "context": {
            "farm_id": getattr(дані, "farm", None),
            "canonical_field_id": поле,
            "crop": культура,
            "crop_form": (ПРОФ.картка(культура) or {}).get(
                "biological_form"),
            "harvest_season": сезон,
            "sowing_year": цільова.get("sowing_year"),
            "sowing_event_id": (подія.get("address") or {}).get("sowing_event_id") or цільова.get("sowing_event_id"),
            "input_snapshot": подія.get("input_snapshot"),
            "method_version": подія.get("method_version"),
            "assessment_id": (подія.get("assessment_identity") or {}).get(
                "assessment_id"),
        },
        "date": {
            "factual_single_day": день,
            "factual_interval": ({к: подія["factual_interval"][к] for к in ("from", "to")}
                                 if подія.get("factual_interval") else None),
            "factual_sowing_date_is_available": bool(
                подія.get("factual_sowing_date_is_available")),
            "factual_date_value_state": подія.get("factual_date_value_state"),
            "date_provenance_class": (цільова.get("date_provenance")
                                      or {}).get("provenance_class"),
            "no_factual_date_reason": подія.get("no_factual_date_reason"),
        },
        "J": присуд_блок,
        "cells": клітини(дозволи, пул, погодний, звʼязок, подія,
                         ворота_ціни, культура),
        "price": ціна,
        # ── ЛАНКИ ПОСЛІДОВНОСТІ · ПЛОСКО Й ОГОЛОШЕНО ───────────────────
        #
        # Раніше ланки й готовність їхали ПОРУЧ із проєкцією, тобто поза
        # переліком дозволеного й поза перевіркою приватності. Усе, що
        # їде поруч, не перевіряється — тому тепер вони проходять той
        # самий перелік і ту саму перевірку, що й решта.
        "chain": {
            "actual_event": (подія.get("state")
                             or ("READ" if цільова else "NO_TERMINAL_EVENT")),
            "verified_facts": подія.get("factual_date_value_state"),
            "weather_context": звʼязок.get("state"),
            "weather_point_is_declared": bool(звʼязок.get("weather_point")),
            "analog_candidates": пул.get("state"),
            "profile_state_j": (дозволи["J"] or {}).get("state"),
            "profile_state_s": (дозволи["S"] or {}).get("state"),
            "profile_state_f": (дозволи["F"] or {}).get("state"),
            "j_and_four_cells": j.get("state") or ПРС.ВОРОТА_ЗАКРИТІ,
            "public_projection": "BUILT",
        },
        "weather": погодний,
        "pool": пул,
        "profile_gates": дозволи,
        "j_detail": j,
    }


def готовність(клітини_блок, присуд_блок):
    """Готовність як ФАКТ: скільки клітин відкрито й що саме названо."""
    return {
        "cells_open": sorted(імʼя for імʼя, к in клітини_блок.items()
                             if к["state"] == "OPEN"),
        "cells_blocked": sorted(імʼя for імʼя, к in клітини_блок.items()
                                if к["state"] != "OPEN"),
        "named_blockers": sorted({код for к in клітини_блок.values()
                                  for код in к["blockers"]}
                                 | set(присуд_блок.get("blockers") or ())),
        "j_class": присуд_блок.get("class") or "UNKNOWN",
    }


def зведення(ц, дані, подія=None, добові=None, показники=ПОКАЗНИКИ):
    """Публічний результат пелюстки · проєкція плюс її перевірка.

    Внутрішній блок тут НЕ повертається, і НІЧОГО не їде поруч із
    проєкцією: ланки й готовність входять у неї й тому проходять той
    самий перелік дозволеного й ту саму перевірку приватності.
    """
    блок = внутрішнє(ц, дані, подія=подія, добові=добові,
                     показники=показники)
    блок["readiness"] = готовність(блок["cells"], блок["J"])
    проєкція = ПРО.проєкція(блок)
    приватність = ПРО.перевірити_приватність(проєкція)
    return {
        "module_version": ВЕРСІЯ,
        "projection": проєкція,
        "privacy": приватність,
        "internal_block_is_not_published": True,
        "nothing_travels_beside_the_projection": True,
    }


def специфікація():
    return {
        "module_version": ВЕРСІЯ,
        "chain": list(ПРО.ПОРЯДОК_ЛАНОК),
        "declared_required_indicators": list(ПОКАЗНИКИ),
        "what_it_never_does": [
            "не згортає відсутність оцінки в одне «не оцінено»",
            "не активує профілів",
            "не віддає внутрішнього блоку клієнтові",
            "не торкається клієнтських файлів візуалу"],
        "blocker_codes_have_a_phrase_in_the_projection_vocabulary": True,
    }
