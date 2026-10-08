# -*- coding: utf-8 -*-
"""Шов причинного рушія · payload для екрана 03 і агрегати для звіту.

ЩО В ЦЬОМУ ШВІ Є І ЧОГО НЕМА.

    Є:  фізичний недобір (спожитий, не перерахований),
        перелік оцінок механізмів,
        клас доказу ефекту для кожного,
        оцінка й діапазон там, де клас це дозволяє,
        підготовлений граф каскадів,
        стан НЕПОЯСНЕНОГО залишку.

    Нема: гривні. Жодної. P1 на гроші не заходить.

НЕПОЯСНЕНИЙ ЗАЛИШОК — НЕ ПОМИЛКА. Він є станом продукту, а не дірою в
розрахунку. Сума ефектів до недобору не підганяється, причини на 100 %
не нормалізуються, і `UNATTRIBUTED` лишається валідним.

ПІДГОТОВКА ПРОТИ ПОДВІЙНОГО РАХУНКУ. Кожна оцінка несе `effect_claim_id`,
`exposure_claim_id`, роль у каскаді й зв'язки вгору/вниз. P1 нічого не
згортає — він лише лишає P2 достатньо тожсамості, щоб кислотність і фосфор
не стали двома незалежними втратами.
"""
from app.core import evidence_runtime as E
from app.core.причинність import ВЕРСІЯ_МЕТОДУ, ГРОШІ_В_ЦЬОМУ_КРОЦІ, ЗЕРНО
from app.core.причинність import зовнішнє as З
from app.core.причинність import механізми as М
from app.core.причинність import оцінка as О
from app.core.причинність import пороги as ПР
from app.core.причинність import фаза as Ф

СХЕМА = "fieldfactor.cause-assessment/p1/v1.0"

# Стани неприписаного залишку. Нуля замість «невідомо» тут не буває.
ЗАЛИШОК_Є = "UNEXPLAINED_REMAINDER_PRESENT"
ЗАЛИШОК_НЕМАЄ_НЕДОБОРУ = "NO_PHYSICAL_SHORTFALL"
ЗАЛИШОК_НЕВІДОМИЙ = "UNEXPLAINED_REMAINDER_NOT_QUANTIFIED"


def _залишок(конверт, оцінки):
    """Стан непоясненого залишку. ЧИСЛА не вигадується.

    Відняти суму перенесених оцінок від недобору було б арифметикою, яка
    вдає розклад: перенесені частки перетинаються між собою, і їхня сума
    не є «поясненою частиною». Тому P1 називає СТАН і перелічує, що саме
    могло б його пояснити, а віднімання лишає P2 — разом із розвʼязаним
    перетином.
    """
    недобір = конверт.get("physical_shortfall_central_t_ha")
    if недобір is None or недобір <= О.МІНІМАЛЬНИЙ_НЕДОБІР_Т_ГА:
        return {"state": ЗАЛИШОК_НЕМАЄ_НЕДОБОРУ,
                "physical_shortfall_t_ha": недобір,
                "quantified_here": False}
    з_ефектом = [о for о in оцінки if о.придатний_до_грошей]
    return {
        "state": ЗАЛИШОК_Є if з_ефектом else ЗАЛИШОК_НЕВІДОМИЙ,
        "physical_shortfall_t_ha": недобір,
        "candidate_causes_with_effect_class": len(з_ефектом),
        "quantified_here": False,
        "why_not_quantified":
            "transferred effect fractions overlap and are not an explained "
            "share; subtraction belongs to P2 together with the resolved "
            "intersection",
        "effects_sum_to_shortfall": False,
        "causes_normalised_to_100_percent": False,
        "unattributed_is_valid": True,
    }


def _каскади(оцінки):
    """Граф перетину причин — підготовка, не згортання.

    Ребро ставиться ЛИШЕ тоді, коли обидва кінці справді виражені: інакше
    граф обіцяв би перетин там, де одного з учасників немає.
    """
    за_причиною = {}
    for о in оцінки:
        за_причиною.setdefault(о.механізм.canonical_id, []).append(о)
    ребра = []
    for о in оцінки:
        for вниз in о.механізм.каскад_до:
            нижні = за_причиною.get(вниз) or []
            обидва = (о.стан == О.СТАН_ВИРАЖЕНИЙ
                      and any(н.стан == О.СТАН_ВИРАЖЕНИЙ for н in нижні))
            ребра.append({
                "upstream": о.механізм.canonical_id,
                "downstream": вниз,
                "upstream_claim_id": о.claim_id,
                "downstream_claim_ids": [н.claim_id for н in нижні],
                "both_states_present": обидва,
                "relation": "upstream restricts or mediates downstream",
                "independent_losses": False,
                "resolved_here": False,
                "resolution_owner": "P2 money reconciliation",
            })
    return ребра


def оцінка_цілі(профіль, оцінки):
    """Повний запис `поле × культура × сезон` для шва екрана 03."""
    конверт = профіль.конверт
    return {
        "schema": СХЕМА,
        "method_version": ВЕРСІЯ_МЕТОДУ,
        "grain": ЗЕРНО,
        "canonical_field_id": профіль.field,
        "crop": профіль.crop,
        "season": профіль.season,
        # ── конверт: СПОЖИТИЙ, не перерахований ──────────────────────────
        "physical_shortfall": {
            "central_t_ha": конверт.get("physical_shortfall_central_t_ha"),
            "low_t_ha": конверт.get("physical_shortfall_low_t_ha"),
            "high_t_ha": конверт.get("physical_shortfall_high_t_ha"),
            "actual_t_ha": конверт.get("actual_t_ha"),
            "reference_t_ha": конверт.get("reference_central_t_ha"),
            "reference_status": конверт.get("reference_status"),
            "reference_basis": конверт.get("reference_basis"),
            "reference_profile_id": конверт.get("reference_profile_id"),
            "reference_method_version": конверт.get("reference_method_version"),
            "data_snapshot_id": конверт.get("data_snapshot_id"),
            "source_schema": конверт.get("source_schema"),
            "recomputed_by_cause_engine": False,
        },
        "cause_assessments": [о.як_словник() for о in оцінки],
        "cascade_edges": _каскади(оцінки),
        "unexplained": _залишок(конверт, оцінки),
        "money_present": ГРОШІ_В_ЦЬОМУ_КРОЦІ,
        "currency_present": False,
    }


def _лічба(значення):
    вихід = {}
    for з in значення:
        вихід[з] = вихід.get(з, 0) + 1
    return dict(sorted(вихід.items()))


def зведення(записи):
    """Агрегати без ідентичностей — для tracked-артефакту."""
    оцінки = [о for з in записи for о in з["cause_assessments"]]
    причинні = [о for о in оцінки
                if о["mechanism_role"] == М.РОЛЬ_ПРИЧИНА]
    не_тестовані = [о for о in оцінки
                    if о["state_assessment"] == О.НЕ_ПЕРЕВІРЯЄТЬСЯ]
    return {
        "schema": СХЕМА,
        "method_version": ВЕРСІЯ_МЕТОДУ,
        "grain": ЗЕРНО,
        "field_seasons": len(записи),
        "fields": len({з["canonical_field_id"] for з in записи}),
        "mechanism_evaluations": len(оцінки),
        "mechanisms_per_target": len(М.КАТАЛОГ),
        # ── §C звіту · розклад класів доказу ефекту ──────────────────────
        "effect_state_distribution": _лічба(
            [о["effect_state"] for о in оцінки]),
        "effect_state_distribution_causes_only": _лічба(
            [о["effect_state"] for о in причинні]),
        "state_assessment_distribution": _лічба(
            [о["state_assessment"] for о in оцінки]),
        "not_testable": len(не_тестовані),
        "not_testable_by_mechanism": _лічба(
            [о["legacy_code"] for о in не_тестовані]),
        "missing_inputs": _лічба(
            [в for о in оцінки for в in о["missing_inputs"]]),
        "attribution_eligible": sum(1 for о in оцінки
                                    if о["attribution_eligible"]),
        "not_eligible_reasons": _лічба(
            [о["not_eligible_reason"] for о in оцінки
             if о["not_eligible_reason"]]),
        # ── інваріанти, які мусять лишатись такими ───────────────────────
        "local_identified_claims": sum(
            1 for о in оцінки
            if о["effect_state"] == E.EffectEvidenceClass.LOCAL_IDENTIFIED),
        "signal_with_attribution": sum(
            1 for о in оцінки
            if о["mechanism_role"] == М.РОЛЬ_СИГНАЛ
            and о["attribution_eligible"]),
        "indicator_with_attribution": sum(
            1 for о in оцінки
            if о["mechanism_role"] == М.РОЛЬ_ПОКАЗНИК
            and о["attribution_eligible"]),
        "money_present": ГРОШІ_В_ЦЬОМУ_КРОЦІ,
        "effects_normalised_to_shortfall": False,
        "unattributed_is_valid": True,
        "unexplained_states": _лічба([з["unexplained"]["state"]
                                      for з in записи]),
        "cascade_edges": sum(len(з["cascade_edges"]) for з in записи),
        "cascade_edges_with_both_states_present": sum(
            1 for з in записи for р in з["cascade_edges"]
            if р["both_states_present"]),
        "legacy_crosswalk": М.crosswalk(),
        "external_effect_library": З.специфікація(),
        # ── R1 · пороги з авторитетом, а не словник літералів ────────────
        "detection_thresholds": ПР.специфікація(),
        "detection_thresholds_version": О.ВЕРСІЯ_ПОРОГІВ,
        "thresholds_are_declared_implementation_choices": True,
        "thresholds_are_effects": False,
        "thresholds_authored_by_implementer": ПР.специфікація()[
            "implementer_authored_count"],
        "critical_phase_seam": Ф.специфікація(),
        "assessor_specification": О.специфікація(),
        # ── R1 · чому причина числа не отримала, названо кодом ────────────
        "effect_refusal_reasons": _лічба(
            [о["effect_refusal_reason"] for о in причинні
             if о.get("effect_refusal_reason")]),
        "critical_phase_evidence": _лічба(
            [(о["observed_indicators"] or {}).get("phase_evidence")
             for о in оцінки
             if (о["observed_indicators"] or {}).get("phase_evidence")]),
        "critical_phase_equals_whole_season": sum(
            1 for з in записи for о in з["cause_assessments"]
            if (о["observed_indicators"] or {}).get(
                "critical_phase_share_of_season") == 1.0),
        "indicator_origin_distribution": _лічба(
            [походження for о in оцінки
             for походження in (о.get("indicator_origins") or {}).values()]),
        "root_claims_declared": sum(
            len(о.get("root_claims") or ()) for о in оцінки),
        "placeholder_literature_sources": 0,
    }
