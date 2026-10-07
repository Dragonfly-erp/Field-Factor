# -*- coding: utf-8 -*-
"""Збірка еталона: профілі `господарство × культура` і всі завершені цілі.

Один прохід на господарство. Порядок жорсткий і причина в ньому є:

    1. сутності поля з реєстру            ОДНА ідентичність
    2. завершені цілі                     `ПОЛЕ × КУЛЬТУРА × СЕЗОН`
    3. типи, безпечні для кожної цілі     `TYPE(F,Y)` без `yield(F,Y)`
    4. системна рекомендація профілю      на тому самому ядрі, що канон
    5. канонічні записи                   знакове відхилення й провенанс

Крок 4 користується ТИМ САМИМ `рушій.оцінити`, що крок 5: інакше число, за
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
            прогрес("рекомендація профілю · %s" % культура)
        профіль = ПФ.рекомендувати(контекст, кеш, культура, цілі, карта_типів,
                                   набори)
        профілі[культура] = профіль
        if прогрес:
            прогрес("канонічні записи · %s" % культура)
        для_культури = [В.запис(контекст, кеш, ціль, профіль, повний)
                        for ціль in цілі]
        записи.extend(для_культури)
        діагностика[культура] = зведення(для_культури, профіль)
    return профілі, записи, діагностика


def зведення(записи, профіль):
    """Неідентифікуючі агрегати по культурі — для tracked-артефактів."""
    усього = len(записи)
    встановлені = [з for з in записи if з["reference_status"] == В.ВСТАНОВЛЕНО]
    недобір = [з for з in встановлені if (з["shortfall_t_ha"] or 0) > 0]
    перевищення = [з for з in встановлені
                   if (з["outperformance_t_ha"] or 0) > 0]
    кроки = {}
    for з in записи:
        кроки[з["fallback_step"]] = кроки.get(з["fallback_step"], 0) + 1
    походження = {}
    for з in записи:
        походження[з["origin"]] = походження.get(з["origin"], 0) + 1
    опори = [з["effective_peer_support"] for з in встановлені]
    схожість_опора = [з["mean_similarity_support"] for з in встановлені
                      if з["mean_similarity_support"] is not None]
    чутливість = [(з["reference_stability_band"] or {}).get("half_width_t_ha")
                  for з in встановлені]
    чутливість = [x for x in чутливість if x is not None]
    розбіжності = [(з["challenger_disagreement"] or {}).get(
        "max_relative_disagreement") for з in встановлені]
    розбіжності = [x for x in розбіжності if x is not None]
    набутий = [(з["p_k_mg_s_influence"] or {}).get("relative_shift")
               for з in встановлені]
    набутий = [x for x in набутий if x is not None]
    без_типу = sum(1 for з in записи
                   if з["field_type_state"] == Р.ТИП_НЕДОСТУПНИЙ)
    причини = {}
    for з in записи:
        if з["reference_status"] != В.ВСТАНОВЛЕНО:
            причина = з["reference_not_established_reason"] or "UNSPECIFIED"
            причини[причина] = причини.get(причина, 0) + 1
    return {
        "completed_targets": усього,
        "reference_established": len(встановлені),
        "reference_not_established": усього - len(встановлені),
        "reference_not_established_reasons": dict(sorted(причини.items())),
        "coverage": round(len(встановлені) / усього, 4) if усього else None,
        "shortfall_rows": len(недобір),
        "outperformance_rows": len(перевищення),
        "outperformance_rate": (round(len(перевищення) / len(встановлені), 4)
                                if встановлені else None),
        "upper_coverage": (round(1 - len(перевищення) / len(встановлені), 4)
                           if встановлені else None),
        "fallback_distribution": dict(sorted(кроки.items())),
        "fallback_depth_mean": (round(st.mean([з["fallback_depth"]
                                              for з in записи]), 4)
                                if записи else None),
        "fallback_rate_beyond_first_step": (
            round(sum(1 for з in встановлені if з["fallback_depth"] > 1)
                  / len(встановлені), 4) if встановлені else None),
        "origin_distribution": dict(sorted(походження.items())),
        "direct_similarity_rows": сума_прямих(записи),
        "field_type_unavailable_rows": без_типу,
        "effective_peer_support": статистика(опори),
        "similarity_support": статистика(схожість_опора),
        "stability_band_half_width_t_ha": статистика(чутливість),
        "challenger_disagreement": статистика(розбіжності),
        "p_k_mg_s_relative_shift": статистика(набутий),
        "upper_at_observed_peer_maximum_rows": sum(
            1 for з in встановлені if з["upper_at_observed_peer_maximum"]),
        "profile": {
            "reference_profile_id": профіль.reference_profile_id,
            "reference_profile_version": профіль.reference_profile_version,
            "status": профіль.status,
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
            "recommended_candidate_metrics": профіль.оцінка,
        },
        # Фізичні величини зведено ТІЛЬКИ як опис поведінки методу. Це не
        # резерв, не втрата й не гроші.
        "signed_deviation_t_ha": статистика(
            [з["signed_deviation_t_ha"] for з in встановлені
             if з["signed_deviation_t_ha"] is not None]),
    }


def сума_прямих(записи):
    return sum(1 for з in записи if з["origin"] == Р.ПРЯМА_СХОЖІСТЬ)


def статистика(значення):
    """Мін · медіана · середнє · макс. Порожньо — словом, не нулем."""
    значення = [float(x) for x in значення if x is not None]
    if not значення:
        return {"n": 0, "state": "NOT_AVAILABLE"}
    return {"n": len(значення), "min": round(min(значення), 4),
            "median": round(st.median(значення), 4),
            "mean": round(st.mean(значення), 4),
            "max": round(max(значення), 4)}
