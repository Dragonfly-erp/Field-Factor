# -*- coding: utf-8 -*-
"""Збірка еталона: профілі `господарство × культура` і всі завершені цілі.

Один прохід на господарство. Порядок жорсткий і причина в ньому є:

    1. сутності поля з реєстру            ОДНА ідентичність
    2. завершені цілі                     `ПОЛЕ × КУЛЬТУРА × СЕЗОН`
    3. типи, безпечні для кожної цілі     `TYPE(F,Y)` без `yield(F,Y)`
    4. системна рекомендація профілю      на тому самому ядрі, що канон
    5. сезонно-блокована валідація        чи тримається поза згортком
    6. канонічні записи                   стан вжитку, знак, провенанс

Крок 4 користується ТИМ САМИМ `рушій.оцінити`, що крок 6: інакше число, за
яким вибрані параметри, і число, яке побачить агроном, розійшлись би.
"""
import statistics as st

from app.core.еталон import вихід as В
from app.core.еталон import профіль as ПФ
from app.core.еталон import рушій as Р


def типи_цілей(контекст, кеш, цілі):
    """`{(поле, сезон): (тип цілі, типи всіх полів)}` — один раз на ціль."""
    вихід = {}
    for ціль in цілі:
        ключ = (ціль["field"], ціль["season"])
        if ключ in вихід:
            continue
        тип_цілі, типи, _ = Р.типи_для_цілі(контекст, кеш, ціль)
        вихід[ключ] = (тип_цілі, типи)
    return вихід


def побудувати(контекст, культури=None, набори=None, повний=True,
               прогрес=None):
    """Контекст → `(профілі, записи, діагностика)`.

    `набори` — обмежений перелік кандидатів (для тестів і для швидкого
    прогону). `None` означає повну оголошену сітку.
    """
    кеш = Р.Кеш()
    профілі, записи = {}, []
    діагностика = {}
    for культура in (культури or контекст.культури()):
        цілі = контекст.цілі(культура)
        if not цілі:
            continue
        if прогрес:
            прогрес("типи · %s · цілей %d" % (культура, len(цілі)))
        карта_типів = типи_цілей(контекст, кеш, цілі)
        if прогрес:
            прогрес("рекомендація профілю + сезонні згортки · %s" % культура)
        профіль = ПФ.рекомендувати(контекст, кеш, культура, цілі, карта_типів,
                                   набори)
        профілі[культура] = профіль
        if прогрес:
            прогрес("записи · %s · профіль %s" % (культура,
                                                  профіль.profile_state))
        для_культури = [В.запис(контекст, кеш, ціль, профіль, повний)
                        for ціль in цілі]
        записи.extend(для_культури)
        діагностика[культура] = зведення(для_культури, профіль)
    return профілі, записи, діагностика


def перцентилі(значення):
    """P10 · медіана · P90 плюс межі. Порожньо — словом, не нулем."""
    значення = sorted(float(x) for x in значення if x is not None)
    if not значення:
        return {"n": 0, "state": "NOT_AVAILABLE"}
    def q(частка):
        якщо = (len(значення) - 1) * частка
        низ, верх = int(якщо), min(int(якщо) + 1, len(значення) - 1)
        доля = якщо - низ
        return значення[низ] * (1 - доля) + значення[верх] * доля
    return {"n": len(значення), "min": round(значення[0], 4),
            "p10": round(q(0.10), 4), "median": round(q(0.50), 4),
            "p90": round(q(0.90), 4), "max": round(значення[-1], 4),
            "mean": round(st.mean(значення), 4)}


def статистика(значення):
    """Коротка форма для величин, де перцентилі зайві."""
    значення = [float(x) for x in значення if x is not None]
    if not значення:
        return {"n": 0, "state": "NOT_AVAILABLE"}
    return {"n": len(значення), "min": round(min(значення), 4),
            "median": round(st.median(значення), 4),
            "mean": round(st.mean(значення), 4),
            "max": round(max(значення), 4)}


def сума_прямих(записи):
    return sum(1 for з in записи if з["origin"] == Р.ПРЯМА_СХОЖІСТЬ)


def _без_структурного_доказу(записи):
    """Скільки рядків маршруту СХОЖОСТІ не мають структурного доказу.

    Канонічно це число мусить бути нулем: мала відстань, зібрана самою
    ротацією, високою схожістю не називається.
    """
    return sum(1 for з in записи
               if з["fallback_step"] in Р.КРОКИ_СХОЖОСТІ
               and з["reference_status"] == В.ВСТАНОВЛЕНО
               and (з["structural_evidence_mass"] or 0) <= 0)


def зведення(записи, профіль):
    """Неідентифікуючі агрегати по культурі — для tracked-артефактів."""
    усього = len(записи)
    канон = [з for з in записи if з["reference_status"] == В.ВСТАНОВЛЕНО]
    діагностика = [з for з in записи
                   if з["reference_status"] == В.ДІАГНОСТИЧНИЙ]
    немає = [з for з in записи if з["reference_status"] == В.НЕ_ВСТАНОВЛЕНО]
    гроші = [з for з in канон if з["reference_money_eligible"]]
    недобір = [з for з in канон if (з["shortfall_t_ha"] or 0) > 0]
    перевищення = [з for з in канон if (з["outperformance_t_ha"] or 0) > 0]
    кроки = {}
    for з in записи:
        кроки[з["fallback_step"]] = кроки.get(з["fallback_step"], 0) + 1
    походження = {}
    for з in записи:
        походження[з["origin"]] = походження.get(з["origin"], 0) + 1
    причини_не_канону = {}
    for з in діагностика:
        причина = з["not_canonical_reason"] or "UNSPECIFIED"
        причини_не_канону[причина] = причини_не_канону.get(причина, 0) + 1
    причини_грошей = {}
    for з in записи:
        for причина in з["money_ineligible_reasons"]:
            причини_грошей[причина] = причини_грошей.get(причина, 0) + 1
    причини = {}
    for з in немає:
        причина = з["reference_not_established_reason"] or "UNSPECIFIED"
        причини[причина] = причини.get(причина, 0) + 1
    смуги = [(з["reference_stability_band"] or {}).get("half_width_t_ha")
             for з in канон]
    return {
        "completed_targets": усього,
        "canonical_reference_established": len(канон),
        "diagnostic_only": len(діагностика),
        "reference_not_established": len(немає),
        "money_eligible": len(гроші),
        "money_ineligible": усього - len(гроші),
        "money_ineligible_reasons": dict(sorted(причини_грошей.items())),
        "not_canonical_reasons": dict(sorted(причини_не_канону.items())),
        "reference_not_established_reasons": dict(sorted(причини.items())),
        "coverage": round(len(канон) / усього, 4) if усього else None,
        "shortfall_rows": len(недобір),
        "outperformance_rows": len(перевищення),
        "outperformance_rate": (round(len(перевищення) / len(канон), 4)
                                if канон else None),
        "upper_coverage": (round(1 - len(перевищення) / len(канон), 4)
                           if канон else None),
        # ── маршрути ──────────────────────────────────────────────────────
        "same_season_high_similarity": кроки.get(Р.КРОК_ВИСОКА_СХОЖІСТЬ, 0),
        "same_season_relaxed": кроки.get(Р.КРОК_ПОСЛАБЛЕНА, 0),
        "same_season_widened": кроки.get(Р.КРОК_ШИРША_ПОПУЛЯЦІЯ, 0),
        "same_season_other_type": кроки.get(Р.КРОК_ІНШИЙ_ТИП, 0),
        "cross_season_conditioned": кроки.get(Р.КРОК_КРОС_СЕЗОН, 0),
        "same_season_low_evidence": кроки.get(Р.КРОК_НИЗЬКИЙ_ДОКАЗ, 0),
        # Сире міжсезонне обʼєднання як КАНОН — заборонено. Лічильник мусить
        # лишатись нулем, і він тут саме для того, щоб це було видно.
        "raw_cross_season_canonical_rows": sum(
            1 for з in канон if not з["target_season_compatible"]),
        "fallback_distribution": dict(sorted(кроки.items())),
        "origin_distribution": dict(sorted(походження.items())),
        "direct_similarity_rows": сума_прямих(записи),
        "field_type_unavailable_rows": sum(
            1 for з in записи if з["field_type_state"] == Р.ТИП_НЕДОСТУПНИЙ),
        # ── опора: чотири різні числа ─────────────────────────────────────
        "raw_peer_count": статистика([з["raw_peer_count"] for з in канон]),
        "weight_effective_count": статистика(
            [з["weight_effective_count"] for з in канон]),
        "evidence_adjusted_effective_support": перцентилі(
            [з["evidence_adjusted_effective_support"] for з in канон]),
        "similarity_evidence_mass": статистика(
            [з["similarity_evidence_mass"] for з in канон]),
        "similarity_support": перцентилі(
            [з["mean_similarity_support"] for з in канон]),
        # ── фізика ────────────────────────────────────────────────────────
        "reference_t_ha": перцентилі([з["reference_t_ha"] for з in канон]),
        "signed_deviation_t_ha": перцентилі(
            [з["signed_deviation_t_ha"] for з in канон]),
        "shortfall_t_ha": перцентилі([з["shortfall_t_ha"] for з in канон]),
        "outperformance_t_ha": перцентилі(
            [з["outperformance_t_ha"] for з in канон]),
        "stability_band_half_width_t_ha": перцентилі(смуги),
        "challenger_disagreement": статистика(
            [(з["challenger_disagreement"] or {}).get(
                "max_relative_disagreement") for з in канон]),
        "p_k_mg_s_relative_shift": статистика(
            [(з["p_k_mg_s_influence"] or {}).get("relative_shift")
             for з in канон]),
        "upper_at_observed_peer_maximum_rows": sum(
            1 for з in канон if з["upper_at_observed_peer_maximum"]),
        # ── інваріанти R1, які мусять лишатись нулями ─────────────────────
        "references_challenged_by_observed_result": sum(
            1 for з in записи if з["reference_fit_state"] == Р.ОСКАРЖЕНИЙ),
        "canonical_rows_challenged": sum(
            1 for з in канон if з["reference_fit_state"] == Р.ОСКАРЖЕНИЙ),
        "rows_using_state_before_measurement": sum(
            з["temporally_invalid_state_features_used"] for з in записи),
        "high_similarity_rows_without_structural_evidence":
            _без_структурного_доказу(записи),
        "confidence_distribution": _лічба(
            [з["support_confidence"] for з in записи]),
        "profile": {
            "reference_profile_id": профіль.reference_profile_id,
            "reference_profile_version": профіль.reference_profile_version,
            "status": профіль.status,
            "profile_state": профіль.profile_state,
            "canonical_reference_allowed": профіль.канонічний_дозволено,
            "not_accepted_reason": (профіль.рекомендація or {}).get(
                "not_accepted_reason"),
            "parameters": профіль.параметри.публічно(),
            "recommendation_outcome": (профіль.рекомендація or {}).get("outcome"),
            "candidate_space_size": (профіль.рекомендація or {}).get(
                "candidate_space_size"),
            "pareto_front_size": (профіль.рекомендація or {}).get(
                "pareto_front_size"),
            "admissible_candidates": (профіль.рекомендація or {}).get(
                "admissible_candidates"),
            "rejection_reasons": (профіль.рекомендація or {}).get(
                "rejection_reasons"),
            "in_sample": профіль.оцінка,
            "season_blocked": _коротко_сезонне(
                (профіль.рекомендація or {}).get("season_blocked")),
        },
    }


def _лічба(значення):
    вихід = {}
    for з in значення:
        вихід[з] = вихід.get(з, 0) + 1
    return dict(sorted(вихід.items()))


def _коротко_сезонне(сезонне):
    """Сезонно-блокована валідація без повного переліку переможців згортків."""
    if not сезонне:
        return None
    return {к: сезонне[к] for к in (
        "design", "credible_folds", "distinct_fold_winners",
        "out_of_fold_coverage_mean", "out_of_fold_upper_coverage_mean",
        "out_of_fold_mean_effective_support",
        "out_of_fold_raw_cross_season_canonical_rows", "bounds", "verdict",
        "observed_yield_treated_as_counterfactual") if к in сезонне} | {
        "folds": [{к: з[к] for к in ("season", "fold_targets", "state")
                   if к in з} | ({"out_of_fold": з["out_of_fold"]}
                                 if "out_of_fold" in з else {})
                  for з in сезонне.get("folds") or ()]}
