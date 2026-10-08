# -*- coding: utf-8 -*-
"""Збирач payload екрана 03 · ОДИН авторитетний адаптер для фронтенду.

ЩО ВІН ВІДДАЄ. На одне поле: тожсамість, покриття даними, перелік
культуро-сезонів, ЗНАКОВЕ відхилення факт–еталон по кожному з них, девʼять
напрямів управління з доказами й кандидатами дій, звʼязані канонічні claims,
підтримані числа, причини, чому числа немає.

ЩО ВІН НЕ РОБИТЬ. Не рахує еталона, не рахує причинності, не рахує води, не
рахує грошей. Усе це вже пораховано: він читає й розкладає. Другого джерела
правди тут не зʼявляється.

ЗНАК ЗБЕРІГАЄТЬСЯ ТРЬОМА ОКРЕМИМИ ЧИСЛАМИ.

    signed_deviation_t_ha = actual − reference      може бути відʼємним
    shortfall_t_ha        = max(reference − actual, 0)
    outperformance_t_ha   = max(actual − reference, 0)

Плюс НІКОЛИ не стає відʼємною грошовою втратою: сувора історична атрибуція
користується невідʼємним фізичним недобором, і це інше подання.
"""
import statistics as st

from app.core.напрями import (ЗЕРНО_ПОЛЯ, КЛЮЧІ, НЕ_ОЦІНЕНО, НЕЙТРАЛЬНО,
                              НЕВІДОМО, ОБМЕЖУЄ, ОЦІНЕНО, ОЦІНЕНО_ЧАСТКОВО,
                              СПРИЯТЛИВО, СХЕМА, ВЕРСІЯ, специфікація)
from app.core.напрями import оцінювачі as ОЦ

# Поля знакового відхилення, які адаптер бере з артефакту еталона. Перелік
# закритий: усе інше екранові 03 не потрібне, а зайве поле — це зайвий шанс
# розійтись із методом.
ПОЛЯ_ЕТАЛОНА = (
    "actual_t_ha", "reference_t_ha", "reference_central_t_ha",
    "signed_deviation_t_ha", "shortfall_t_ha", "outperformance_t_ha",
    "physical_shortfall_central_t_ha", "reference_status", "reference_basis",
    "support_confidence", "reference_method_version", "reference_profile_id",
    "reference_money_eligible", "shortfall_money_ready",
    "local_empirical_evidence_state", "comparability_class",
    "qualifying_peer_fields", "data_snapshot_id",
)

ВІДХИЛЕННЯ_МІНУС = "BELOW_REFERENCE"
ВІДХИЛЕННЯ_ПЛЮС = "ABOVE_REFERENCE"
ВІДХИЛЕННЯ_НУЛЬ = "AT_REFERENCE"
ВІДХИЛЕННЯ_НЕМАЄ = "NOT_ESTABLISHED"
ДОПУСК_Т_ГА = 1e-9


def _число(x):
    try:
        return None if x is None else float(x)
    except (TypeError, ValueError):
        return None


def знакове_відхилення(рядок):
    """Знак, недобір і перевищення — три окремі числа з одного еталона.

    Де еталона немає, не зʼявляється нуль: зʼявляється `NOT_ESTABLISHED`.
    Вигаданий нуль виглядав би як «поле точно на еталоні», чого ми не знаємо.
    """
    рядок = рядок or {}
    факт = _число(рядок.get("actual_t_ha"))
    еталон = _число(рядок.get("reference_t_ha"))
    if еталон is None:
        еталон = _число(рядок.get("reference_central_t_ha"))
    if факт is None or еталон is None:
        return {
            "state": ВІДХИЛЕННЯ_НЕМАЄ,
            "actual_yield_t_ha": факт,
            "reference_t_ha": еталон,
            "signed_deviation_t_ha": None,
            "shortfall_t_ha": None,
            "outperformance_t_ha": None,
            "why_not_established": ("no factual yield" if факт is None
                                    else "no valid comparison reference"),
            "absent_reference_became_zero": False,
        }
    знак = round(факт - еталон, 6)
    недобір = round(max(еталон - факт, 0.0), 6)
    перевищення = round(max(факт - еталон, 0.0), 6)
    стан = (ВІДХИЛЕННЯ_НУЛЬ if abs(знак) <= 1e-6
            else ВІДХИЛЕННЯ_ПЛЮС if знак > 0 else ВІДХИЛЕННЯ_МІНУС)
    # Збережений недобір конверта мусить збігатись із порахованим: інакше
    # адаптер показував би інше число, ніж те, на якому стоїть атрибуція.
    збережений = _число(рядок.get("physical_shortfall_central_t_ha"))
    if збережений is None:
        збережений = _число(рядок.get("shortfall_t_ha"))
    return {
        "state": стан,
        "actual_yield_t_ha": факт,
        "reference_t_ha": еталон,
        "signed_deviation_t_ha": знак,
        "shortfall_t_ha": недобір,
        "outperformance_t_ha": перевищення,
        "stored_physical_shortfall_t_ha": збережений,
        "agrees_with_stored_shortfall": (
            збережений is None
            or abs(збережений - недобір) <= 5e-4),
        "positive_deviation_is_a_negative_money_loss": False,
        "reference_status": рядок.get("reference_status"),
        "reference_basis": рядок.get("reference_basis"),
        "reference_confidence": рядок.get("support_confidence"),
        "reference_method_version": рядок.get("reference_method_version"),
        "reference_profile_id": рядок.get("reference_profile_id"),
        "reference_money_eligible": рядок.get("reference_money_eligible"),
        "shortfall_money_ready": рядок.get("shortfall_money_ready"),
        "local_empirical_evidence_state": рядок.get(
            "local_empirical_evidence_state"),
        "comparability_class": рядок.get("comparability_class"),
        "qualifying_peer_fields": рядок.get("qualifying_peer_fields"),
    }


def _атрибуція(розклад):
    """Суворий і діагностичний шари P2 — як вони є, без перерахунку."""
    if not розклад:
        return {"state": "NO_P2_ATTRIBUTION_FOR_THIS_TARGET"}
    return {
        "state": "AVAILABLE",
        "physical_shortfall_t_ha": розклад.get("physical_shortfall_t_ha"),
        "strict_attributed_t_ha": розклад.get("attributed_total_t_ha"),
        "strict_unattributed_t_ha": розклад.get("unattributed_t_ha"),
        "raw_modelled_pressure_total_t_ha": розклад.get(
            "raw_modelled_pressure_total_t_ha"),
        "diagnostic_contribution_to_yield_gap_t_ha": розклад.get(
            "diagnostic_contribution_to_yield_gap_t_ha"),
        "identity_check": розклад.get("identity_check"),
        "reference_gate": розклад.get("reference_gate"),
        "attribution_method_version": розклад.get(
            "attribution_method_version"),
        "strict_plus_unattributed_equals_shortfall": (
            (розклад.get("identity_check") or {}).get("holds")),
        "diagnostic_reduces_strict_unattributed": False,
    }


def сезон_поля(ціль, дані):
    """Один `поле × культура × сезон`: знак, девʼять напрямів, атрибуція.

    ТОЖСАМІСТЬ ТУТ ЗАВЖДИ СПРАВЖНЯ. Збирач payload не вміє маскувати — і це
    навмисно: інакше той самий код міг би віддати живому екрану маску
    замість поля, а сезонні розрахунки відірвались би від поля, якому
    належать. Маскування живе рівно в одному місці — на межі tracked-
    артефакту валідації (`перевірки/напрями_екрана_03.py`).
    """
    рядок = дані.еталон(ціль) or {}
    оцінки = ОЦ.оцінити_ціль(ціль, дані)
    напрями = [о.як_словник() for о in оцінки]
    стани = {}
    напрямки_оцінки = {}
    for о in оцінки:
        стани[о.state] = стани.get(о.state, 0) + 1
        напрямки_оцінки[о.direction] = напрямки_оцінки.get(о.direction, 0) + 1
    return {
        "canonical_field_id": ціль["field"],
        "crop": ціль["crop"],
        "season": ціль["season"],
        "signed_yield": знакове_відхилення(рядок),
        "historical_attribution": _атрибуція(дані.атрибуція_p2(ціль)),
        "directions": напрями,
        "direction_evaluation_states": dict(sorted(стани.items())),
        "direction_assessment_directions": dict(
            sorted(напрямки_оцінки.items())),
        "directions_evaluated": sum(
            1 for о in оцінки if о.state in СТАНИ_З_ОЦІНКОЮ),
        "directions_total": len(КЛЮЧІ),
        "nine_effects_sum_to_the_shortfall": False,
    }


СТАНИ_З_ОЦІНКОЮ = (ОЦІНЕНО, ОЦІНЕНО_ЧАСТКОВО)


def покриття_поля(поле, дані):
    """Які шари даних це поле справді має. Без них жоден напрям не бреше."""
    ознаки = дані.ознаки(поле) or {}
    геометрія = дані.геометрія(поле) or {}
    сезони = дані.сезони_поля(поле)
    з_журналом = [с for с in сезони
                  if (дані.сезон(поле, с["season"]) or {}).get(
                      "management_source")]
    зони = дані.унікальні_зони(поле)
    покриття = {
        "yield_history_seasons": len(сезони),
        "seasons_with_an_operation_record": len(з_журналом),
        "soil_laboratory": ознаки.get("soil_source") == "laboratory",
        "soil_protocol_date": ознаки.get("state_measured_at"),
        "soil_protocol_is_later_than_every_season": bool(
            ознаки.get("state_as_of_year") and сезони
            and int(ознаки["state_as_of_year"]) >= max(
                int(с["season"]) for с in сезони)),
        "measured_soil_zones": len(зони),
        "zonal_rows_read": len(дані.зони(поле)),
        "terrain_derivatives": ознаки.get("terrain_source"),
        "field_contour": bool(геометрія.get("має_контур")),
        "field_area_ha": геометрія.get("площа_га"),
        "weather_point": геометрія.get("метеоточка_id"),
        "deep_profile_cohort": поле in дані.глибокі,
        "field_traffic_layer": False,
        "measured_zonal_yield": False,
    }
    # ПОКРИТТЯ ЗАХИСТОМ — З РЕАЛЬНИХ ДЖЕРЕЛ, НЕ З КОНСТАНТИ.
    #
    # Чотири різні твердження, які не можна зливати в одну двійку: шар є в
    # господарстві · записи є в цього поля · обробки є в цьому сезоні ·
    # скаутинг і ефективність є взагалі. Остання відповідь — ні.
    покриття.update(покриття_захисту(поле, дані))
    return покриття


def покриття_захисту(поле, дані):
    """Чим саме підтверджений захист цього поля. Записана обробка — не доказ,
    що тиск був контрольований."""
    джерела = дані.джерела_захисту()
    сезони = дані.сезони_поля(поле)
    з_обробками = [с for с in сезони
                   if дані.захист_сезону(поле, с["season"])]
    усього = sum(len(дані.захист_сезону(поле, с["season"])) for с in сезони)
    return {
        "protection_source_available_for_the_farm": bool(джерела),
        "protection_sources": джерела,
        "protection_records_for_this_field": усього > 0,
        "protection_applications_recorded": усього,
        "seasons_with_a_protection_application": len(з_обробками),
        "seasons_without_a_protection_application": len(сезони) - len(
            з_обробками),
        "field_resistance_verdict_available": bool(дані.резистентність(поле)),
        "scouting_records": False,
        "measured_protection_efficacy": False,
        "recorded_application_proves_pressure_was_controlled": False,
        # Сумісність зі старим ключем: тепер він ПОХОДИТЬ із даних.
        "protection_layer": усього > 0,
    }


def поле(ід, дані):
    """Повний payload одного поля для екрана 03 · справжня тожсамість."""
    якщо = дані.цілі_поля(ід)
    сезони = [сезон_поля(ц, дані) for ц in якщо]
    знаки = [с["signed_yield"] for с in сезони]
    встановлені = [з for з in знаки if з["state"] != ВІДХИЛЕННЯ_НЕМАЄ]
    розподіл = {}
    for з in знаки:
        розподіл[з["state"]] = розподіл.get(з["state"], 0) + 1
    напрями_поля = {}
    for ключ in КЛЮЧІ:
        свої = [н for с in сезони for н in с["directions"]
                if н["direction_key"] == ключ]
        стани = {}
        оцінки = {}
        for н in свої:
            стани[н["evaluation_state"]] = стани.get(
                н["evaluation_state"], 0) + 1
            оцінки[н["assessment_direction"]] = оцінки.get(
                н["assessment_direction"], 0) + 1
        # Напрям поля оцінений, якщо його оцінили хоч на одному сезоні.
        оцінений = any(н["evaluation_state"] in СТАНИ_З_ОЦІНКОЮ for н in свої)
        переважний = (ОБМЕЖУЄ if оцінки.get(ОБМЕЖУЄ) else
                      СПРИЯТЛИВО if оцінки.get(СПРИЯТЛИВО) else
                      НЕЙТРАЛЬНО if оцінки.get(НЕЙТРАЛЬНО) else НЕВІДОМО)
        напрями_поля[ключ] = {
            "direction_key": ключ,
            "evaluated_on_any_season": оцінений,
            "evaluation_state": (ОЦІНЕНО if оцінений else НЕ_ОЦІНЕНО),
            "field_level_assessment_direction": переважний,
            "seasons_evaluated": len(свої),
            "evaluation_states_by_season": dict(sorted(стани.items())),
            "assessment_directions_by_season": dict(sorted(оцінки.items())),
            "scope": (ЗЕРНО_ПОЛЯ if свої and свої[0]["assessment_scope"]
                      == ЗЕРНО_ПОЛЯ else "FIELD_CROP_SEASON"),
        }
    return {
        "schema": СХЕМА,
        "version": ВЕРСІЯ,
        "canonical_field_id": ід,
        "field_identity": дані.тожсамість(ід),
        "evidence_coverage": покриття_поля(ід, дані),
        "crop_seasons": [{"crop": ц["crop"], "season": ц["season"]}
                         for ц in якщо],
        "crop_seasons_count": len(якщо),
        "signed_yield_states": dict(sorted(розподіл.items())),
        "signed_deviation_summary": _зведення_знаку(встановлені),
        "seasons": сезони,
        "directions": [напрями_поля[к] for к in КЛЮЧІ],
        "direction_keys": list(КЛЮЧІ),
        "contract": специфікація(),
        "evaluator_inputs": ОЦ.специфікація_оцінювачів(),
        "data_snapshot_id": дані.знімок,
        "money_present": False,
    }


def _зведення_знаку(знаки):
    """Знак по сезонах поля. Тонни на гектар за роки НЕ складаються в один."""
    якщо = [з["signed_deviation_t_ha"] for з in знаки
            if з.get("signed_deviation_t_ha") is not None]
    if not якщо:
        return {"n": 0, "state": "NO_ESTABLISHED_SIGNED_DEVIATION"}
    return {
        "n": len(якщо),
        "seasons_below_reference": sum(1 for в in якщо if в < -1e-6),
        "seasons_above_reference": sum(1 for в in якщо if в > 1e-6),
        "seasons_at_reference": sum(1 for в in якщо if abs(в) <= 1e-6),
        "mean_signed_deviation_t_ha": round(st.mean(якщо), 6),
        "median_signed_deviation_t_ha": round(st.median(якщо), 6),
        "min_signed_deviation_t_ha": round(min(якщо), 6),
        "max_signed_deviation_t_ha": round(max(якщо), 6),
        "sum_over_field_seasons_t_ha": round(sum(якщо), 6),
        "sum_is_not_a_single_season_quantity": True,
    }
