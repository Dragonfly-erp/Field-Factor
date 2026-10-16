# -*- coding: utf-8 -*-
"""D2 E7 · СЕРВЕРНА аналітична проєкція й перевірка приватності.

ЩО РОБИТЬ ЦЕЙ МОДУЛЬ. Перетворює внутрішню оцінку строку в те, що
дозволено віддати клієнтові, і вміє сказати «ні» з названою причиною.
Клієнтських файлів візуалу він не торкається: подання — окрема робота
погодженого виконавця.

ПРИНЦИП — ПЕРЕЛІК ДОЗВОЛЕНОГО, А НЕ ПЕРЕЛІК ЗАБОРОНЕНОГО.

Фільтр заборонених імен завжди відстає від наступного нового поля. Тому
проєкція будується з ОГОЛОШЕНОГО переліку дозволених ключів: усе, чого в
переліку немає, просто не виходить назовні, навіть якщо його додали
всередині після цього модуля.

ЩО ЛИШАЄТЬСЯ СЕРВЕРНИМ. Точні альтернативні дати, кандидатні вікна,
параметри політик і машинні сигнали планувальника. Їх не передають ні
полем JSON, ні текстом, ні атрибутом DOM — і це не про приховану
методику: доказ, джерело й причина відсутності числа лишаються видимими.

МЕЖА ПЕРЕВІРКИ ПРИВАТНОСТІ, І ВОНА НЕ КОСМЕТИЧНА. Перевірка дивиться на
піддерево D2, а не на весь payload Screen 03. Чинна пелюстка вже
показує джерельні вікна сівби канонічної книги норм — це оголошене
правило D1, випущене до D2. Глобальний пошук слова «вікно» завалив би
саме його й підштовхнув «полагодити» чужу пелюстку без дозволу.
"""
ВЕРСІЯ = "d2-sowing-projection/v1.0"

# ── ОГОЛОШЕНИЙ ПЕРЕЛІК ДОЗВОЛЕНОГО ─────────────────────────────────────
КОНТЕКСТ = ("farm_id", "canonical_field_id", "crop", "crop_form",
            "harvest_season", "sowing_year", "sowing_event_id",
            "input_snapshot", "method_version", "assessment_id")
ДАТА = ("factual_single_day", "factual_interval",
        "factual_sowing_date_is_available", "factual_date_value_state",
        "date_provenance_class", "no_factual_date_reason")
ПРИСУД = ("class", "penalty_flag", "explanation", "window_profile_id",
          "window_version", "why_not_established")
КЛІТИНКА = ("value_t_ha", "value_uah_per_ha", "low", "central", "high",
            "units", "sign_is_actual_minus_reference", "evidence_origin",
            "evidence_class", "evidence_strength", "conflict_state",
            "approval_state", "baseline_in_words", "state", "reason",
            "numeric_eligibility")
ЦІНА = ("price_as_of", "price_source", "price_class", "vat_status",
        "delivery_basis", "currency", "price_snapshot")
КЛІТИНКИ = ("S_local", "S_external", "F_local", "F_external")

# Імена, яких у клієнтській проєкції не буває НІКОЛИ. Перелік дозволеного
# вище вже не пускає їх; це другий, незалежний рубіж саме на ці імена.
СЛУЖБОВІ = ("planning_private", "exact_comparator_dates",
            "candidate_windows", "candidate_date", "policy_parameters",
            "machine_signals", "recommended_date", "optimal_window",
            "optimal_sowing_date", "shift_days", "solver_payload",
            "solver", "planner_signal", "suggested_date")

ПРОЄКЦІЮ_ЗРОБЛЕНО = "PROJECTED_THROUGH_THE_DECLARED_ALLOWLIST"
СЛУЖБОВЕ_ЗНАЙДЕНО = "SERVER_ONLY_FIELD_FOUND_IN_THE_CLIENT_PROJECTION"
ЧИСТО = "NO_SERVER_ONLY_FIELD_IN_THE_CLIENT_PROJECTION"


def _взяти(джерело, ключі):
    """Рівно оголошені ключі, і тільки ті, що справді є."""
    д = джерело if isinstance(джерело, dict) else {}
    return {к: д[к] for к in ключі if к in д}


def клітинка(вміст):
    """Одна з чотирьох клітин `S/F × local/external`.

    Порожня клітина — це НАЗВАНА відсутність, а не нуль: `state` і
    `reason` лишаються, значення немає.
    """
    в = вміст if isinstance(вміст, dict) else {}
    якщо = _взяти(в, КЛІТИНКА)
    якщо.setdefault("state", "NOT_EVALUATED")
    якщо["value_is_absent_not_zero"] = (
        якщо.get("value_t_ha") is None
        and якщо.get("value_uah_per_ha") is None)
    return якщо


def проєкція(оцінка):
    """Внутрішня оцінка строку → клієнтська аналітична проєкція.

    Чотири клітини виходять окремо й не сумуються. Урожайний сезон
    названий завжди: без нього читач не знає, про який посів число.
    """
    о = оцінка if isinstance(оцінка, dict) else {}
    вихід = {
        "module_version": ВЕРСІЯ,
        "projection": ПРОЄКЦІЮ_ЗРОБЛЕНО,
        "context": _взяти(о.get("context"), КОНТЕКСТ),
        "sowing_date": _взяти(о.get("date"), ДАТА),
        "J": _взяти(о.get("J"), ПРИСУД),
        "cells": {імʼя: клітинка((о.get("cells") or {}).get(імʼя))
                  for імʼя in КЛІТИНКИ},
        "price": _взяти(о.get("price"), ЦІНА),
        "the_four_cells_are_separate_readings_not_four_incomes": True,
        "cells_are_never_summed": True,
        "harvest_season_is_always_named": bool(
            (о.get("context") or {}).get("harvest_season")),
        # Прапорець НЕ містить службових імен: інакше він сам ловився б
        # у перевірці як знахідка.
        "no_prescription_is_projected": True,
        "the_evidence_and_the_reason_stay_visible": True,
        "allowlist_is_declared_not_derived": True,
    }
    return вихід


def перевірити_приватність(проєкція_або_блок, шлях=("d2",)):
    """Чи немає у ПІДДЕРЕВІ D2 службового планувального поля.

    Перевіряється саме піддерево D2, а не весь payload екрана: чинні
    джерельні вікна сівби канонічної книги норм належать D1 і випущені
    до D2, тому глобальний пошук завалив би чужу пелюстку.
    """
    знайдені = []

    def обійти(вузол, адреса):
        if isinstance(вузол, dict):
            for ключ, значення in вузол.items():
                if str(ключ) in СЛУЖБОВІ:
                    знайдені.append(".".join(адреса + (str(ключ),)))
                обійти(значення, адреса + (str(ключ),))
        elif isinstance(вузол, (list, tuple)):
            for індекс, значення in enumerate(вузол):
                обійти(значення, адреса + ("[%d]" % індекс,))

    обійти(проєкція_або_блок, tuple(шлях))
    return {
        "module_version": ВЕРСІЯ,
        "passed": not знайдені,
        "state": СЛУЖБОВЕ_ЗНАЙДЕНО if знайдені else ЧИСТО,
        "server_only_fields_found": знайдені,
        "scope": ".".join(шлях),
        "scope_is_the_d2_subtree_not_the_whole_screen_payload": True,
        "why_scoped": ("джерельні вікна сівби канонічної книги норм "
                       "належать D1 і випущені до D2; глобальний пошук "
                       "завалив би чужу пелюстку й підштовхнув правити її "
                       "без дозволу"),
        "hiding_a_field_with_css_is_not_a_privacy_measure": True,
    }


def специфікація():
    return {
        "module_version": ВЕРСІЯ,
        "principle": "перелік дозволеного, не перелік забороненого",
        "allowlist": {"context": list(КОНТЕКСТ), "sowing_date": list(ДАТА),
                      "J": list(ПРИСУД), "cell": list(КЛІТИНКА),
                      "price": list(ЦІНА), "cells": list(КЛІТИНКИ)},
        "server_only_names": list(СЛУЖБОВІ),
        "privacy_scope": "піддерево D2, не весь payload екрана",
        "client_files_are_not_touched_by_this_module": True,
        "four_cells_are_never_summed": True,
    }
