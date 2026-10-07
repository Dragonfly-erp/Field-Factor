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
from app.core.еталон import компаратор as КМ
from app.core.еталон import фронтир as ФР
from app.core.еталон import профіль as ПФ
from app.core.еталон import рушій as Р
from app.core.еталон import тип_поля as ТП


def типи_цілей(контекст, кеш, цілі, побудова=None):
    """`{(поле, сезон): (тип цілі, типи всіх полів)}` — один раз на ціль.

    `побудова` вибирає КОНТЕКСТ компаратора: канонічний сезонно-виключений
    або попарний челенджер. Обидва потрібні профілю компаратора, бо його
    метрика стабільності складу міряє саме різницю між ними.
    """
    вихід = {}
    for ціль in цілі:
        ключ = (ціль["field"], ціль["season"])
        if ключ in вихід:
            continue
        тип_цілі, типи, _ = Р.типи_для_цілі(контекст, кеш, ціль, побудова)
        вихід[ключ] = (тип_цілі, типи)
    return вихід


def побудувати(контекст, культури=None, набори=None, повний=True,
               прогрес=None, компараторні=None):
    """Контекст → `(профілі, записи, діагностика, компаратори)`.

    `набори` — обмежений перелік `q`-кандидатів, `компараторні` — обмежений
    перелік кандидатів компаратора (для тестів і швидкого прогону). `None`
    означає повну оголошену сітку.
    """
    кеш = Р.Кеш()
    профілі, записи, компаратори = {}, [], {}
    діагностика = {}
    for культура in (культури or контекст.культури()):
        цілі = контекст.цілі(культура)
        if not цілі:
            continue
        if прогрес:
            прогрес("типи · %s · цілей %d" % (культура, len(цілі)))
        карта_типів = типи_цілей(контекст, кеш, цілі)
        карта_попарних = типи_цілей(контекст, кеш, цілі, ТП.ПОПАРНИЙ)
        # R5 §1. ПЕРШИМ обирається профіль КОМПАРАТОРА — хто з ким
        # порівнюється. Його вибір не бачить жодної метрики `q`.
        if прогрес:
            прогрес("профіль компаратора · %s" % культура)
        компаратор = КМ.рекомендувати(контекст, кеш, культура, цілі,
                                      карта_типів, карта_попарних,
                                      компараторні)
        компаратори[культура] = компаратор
        if прогрес:
            прогрес("множина підтриманих q + вкладені згортки · %s" % культура)
        профіль = ПФ.рекомендувати(контекст, кеш, культура, цілі, карта_типів,
                                   набори)
        профілі[культура] = профіль
        if прогрес:
            прогрес("записи · %s · компаратор %s · q=%s з %s · профіль %s"
                    % (культура, компаратор.profile_state,
                       профіль.параметри.рівень_верху, профіль.підтримані_q,
                       профіль.profile_state))
        для_культури = [В.запис(контекст, кеш, ціль, профіль, повний,
                                компаратор)
                        for ціль in цілі]
        записи.extend(для_культури)
        діагностика[культура] = зведення(для_культури, профіль, компаратор)
    return профілі, записи, діагностика, компаратори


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


def зведення(записи, профіль, компаратор=None):
    """Неідентифікуючі агрегати по культурі — для tracked-артефактів."""
    усього = len(записи)
    канон = [з for з in записи if з["reference_status"] == В.ВСТАНОВЛЕНО]
    діагностика = [з for з in записи
                   if з["reference_status"] == В.ДІАГНОСТИЧНИЙ]
    немає = [з for з in записи if з["reference_status"] == В.НЕ_ВСТАНОВЛЕНО]
    гроші = [з for з in канон if з["reference_money_eligible"]]
    крос = [з for з in записи if з["fallback_step"] == Р.КРОК_КРОС_СЕЗОН]
    свій_сезон = [з for з in канон
                  if з["fallback_step"] in Р.КРОКИ_ЦІЛЬОВОГО_СЕЗОНУ]
    недобір = [з for з in канон if (з["shortfall_t_ha"] or 0) > 0]
    перевищення = [з for з in канон if (з["outperformance_t_ha"] or 0) > 0]
    кроки, походження = {}, {}
    for з in записи:
        кроки[з["fallback_step"]] = кроки.get(з["fallback_step"], 0) + 1
        походження[з["origin"]] = походження.get(з["origin"], 0) + 1
    причини_не_канону, причини_грошей, причини = {}, {}, {}
    for з in діагностика:
        причина = з["not_canonical_reason"] or "UNSPECIFIED"
        причини_не_канону[причина] = причини_не_канону.get(причина, 0) + 1
    for з in записи:
        for причина in з["money_ineligible_reasons"]:
            причини_грошей[причина] = причини_грошей.get(причина, 0) + 1
    for з in немає:
        причина = з["reference_not_established_reason"] or "UNSPECIFIED"
        причини[причина] = причини.get(причина, 0) + 1
    смуги = [(з["reference_stability_band"] or {}).get("half_width_t_ha")
             for з in канон]
    рекомендація = профіль.рекомендація or {}
    сезонне = рекомендація.get("season_blocked") or {}
    return {
        "completed_targets": усього,
        "canonical_reference_established": len(канон),
        "diagnostic_only": len(діагностика),
        "reference_not_established": len(немає),
        "money_eligible": len(гроші),
        "money_ineligible": усього - len(гроші),
        # R2 · гроші в розрізі МАРШРУТУ: приведення має власні ворота.
        "same_season_money_eligible": sum(
            1 for з in гроші if з["fallback_step"] in Р.КРОКИ_ЦІЛЬОВОГО_СЕЗОНУ),
        "cross_season_money_eligible": sum(
            1 for з in гроші if з["fallback_step"] == Р.КРОК_КРОС_СЕЗОН),
        "cross_season_rows": len(крос),
        "cross_season_canonical": sum(
            1 for з in канон if з["fallback_step"] == Р.КРОК_КРОС_СЕЗОН),
        "cross_season_diagnostic_only": sum(
            1 for з in діагностика
            if з["fallback_step"] == Р.КРОК_КРОС_СЕЗОН),
        "same_season_canonical": len(свій_сезон),
        "money_ineligible_reasons": dict(sorted(причини_грошей.items())),
        "not_canonical_reasons": dict(sorted(причини_не_канону.items())),
        "reference_not_established_reasons": dict(sorted(причини.items())),
        "coverage": round(len(канон) / усього, 4) if усього else None,
        "shortfall_rows": len(недобір),
        # Два РІЗНІ числа, і їх не можна читати як одне. Перше — скільки
        # недоборів лежить під грошово-придатним еталоном (ворота R1/R2).
        # Друге живе нижче, у блоці R3, і додає ворота робастності.
        "money_eligible_shortfall_rows": sum(
            1 for з in гроші if (з["shortfall_t_ha"] or 0) > 0),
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
        "money_ready_shortfall_t_ha": перцентилі(
            [з["shortfall_t_ha"] for з in гроші
             if (з["shortfall_t_ha"] or 0) > 0]),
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
        "extreme_gap_rows": sum(1 for з in канон if з["extreme_gap"]),
        "extreme_gap_money_ready_rows": sum(
            1 for з in гроші if з["extreme_gap"]),
        "extreme_gap_data_check_failed": sum(
            1 for з in канон
            if з["extreme_gap_data_check"] == В.ЕКСТРЕМУМ_НЕ_ВСТАНОВЛЕНО),
        # ── R3 · робастність недобору під невизначеністю рівня ───────────
        "robust_shortfall_rows": sum(
            1 for з in канон if з["robust_shortfall_established"]),
        "shortfall_money_ready_rows": sum(
            1 for з in записи if з["shortfall_money_ready"]),
        # Скільки рядків забрала КОЖНА з воріт R4, і скільки — лише вона одна.
        "lost_by_reason": _лічба([п for з in записи
                                  for п in з["money_ineligible_reasons"]]),
        "lost_as_sole_reason": _лічба(
            [з["money_ineligible_reasons"][0] for з in записи
             if len(з["money_ineligible_reasons"]) == 1]),
        "lost_to_extreme_gap_review": sum(
            1 for з in записи
            if В.ГРОШІ_ПЕРЕГЛЯД in з["money_ineligible_reasons"]),
        # ── R6 · декомпозиція ПОПУЛЯЦІЇ за джерелом робочого рівня ───────
        "qualified_same_season_empirical": sum(
            1 for з in записи
            if з["local_empirical_evidence_state"] == Р.ЛОКАЛЬНИЙ_КВАЛІФІКОВАНИЙ
            and з["same_season_empirical_working_level"]),
        "diagnostic_same_season_empirical": sum(
            1 for з in записи
            if з["local_empirical_evidence_state"] == Р.ЛОКАЛЬНИЙ_ДІАГНОСТИЧНИЙ
            and з["same_season_empirical_working_level"]),
        "total_same_season_empirical": sum(
            1 for з in записи if з["same_season_empirical_working_level"]),
        "q_cross_season_fallback": sum(
            1 for з in записи if з["reference_basis"] == В.ОСНОВА_Q),
        "no_reference_established": sum(
            1 for з in записи if з["reference_basis"] == В.ОСНОВА_НЕМАЄ),
        "no_local_empirical_reasons": _лічба(
            [з["no_local_empirical_reason"] for з in записи
             if not з["same_season_empirical_working_level"]]),
        "other_same_crop_season_fields": перцентилі(
            [з["same_season_universe"]["other_same_crop_season_fields"]
             for з in записи]),
        # ── R4 · емпіричний фронтир ──────────────────────────────────────
        "empirical_reference_rows": sum(
            1 for з in записи if з["reference_basis"] == В.ОСНОВА_ЕМПІРИЧНА),
        "q_fallback_rows": sum(
            1 for з in записи if з["reference_basis"] == В.ОСНОВА_Q),
        "qualifying_peer_fields": перцентилі(
            [з["qualifying_peer_fields"] for з in канон]),
        "rows_with_five_or_more_peers": sum(
            1 for з in канон
            if (з["qualifying_peer_fields"] or 0) >= ФР.МІНІМУМ_ДЛЯ_ГРОШЕЙ),
        "comparability_distribution": _лічба(
            [з["comparability_class"] for з in записи]),
        "comparator_membership_distribution": _лічба(
            [з["comparator_membership_state"] for з in записи]),
        "q_challenger_distribution": _лічба(
            [з["q_challenger_state"] for з in записи]),
        "cross_season_demonstration_distribution": _лічба(
            [(з["cross_season_local_demonstration"] or {}).get("state")
             for з in записи]),
        "trajectory_distribution": _лічба(
            [(з["field_trajectory"] or {}).get(
                "trajectory_agrees_with_empirical_frontier") for з in записи]),
        "empirical_range_width_t_ha": перцентилі(
            [(з["empirical_reference_high_t_ha"] or 0)
             - (з["empirical_reference_low_t_ha"] or 0) for з in канон
             if з["empirical_reference_high_t_ha"] is not None]),
        "physical_shortfall_low_t_ha": перцентилі(
            [з["physical_shortfall_low_t_ha"] for з in канон
             if (з["physical_shortfall_low_t_ha"] or 0) > 0]),
        # ── інваріанти, які мусять лишатись нулями ────────────────────────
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
        "canonical_confidence_distribution": _лічба(
            [з["support_confidence"] for з in канон]),
        "profile": {
            "reference_profile_id": профіль.reference_profile_id,
            "reference_profile_version": профіль.reference_profile_version,
            "status": профіль.status,
            "profile_state": профіль.profile_state,
            "canonical_reference_allowed": профіль.канонічний_дозволено,
            "not_accepted_reason": рекомендація.get("not_accepted_reason"),
            "selected_q": рекомендація.get("selected_q"),
            # Це estimator ЧЕЛЕНДЖЕРА. Канонічний первинний живе у
            # `comparator_profile` і у специфікації фронтира.
            "q_challenger_estimator": рекомендація.get("canonical_estimator"),
            "is_canonical_primary_estimator": False,
            "upper_level_is_global_constant": False,
            "parameters": профіль.параметри.публічно(),
            "recommendation_outcome": рекомендація.get("outcome"),
            "candidate_space_size": рекомендація.get("candidate_space_size"),
            "pareto_front_size": рекомендація.get("pareto_front_size"),
            "admissible_candidates": рекомендація.get("admissible_candidates"),
            "rejection_reasons": рекомендація.get("rejection_reasons"),
            "in_sample": рекомендація.get("in_sample"),
            "season_blocked": _коротко_сезонне(сезонне),
            "cross_season_validation": профіль.крос_сезон,
            "cross_season_money_ready": профіль.крос_сезон_для_грошей,
            "q_support": рекомендація.get("q_support"),
            "supported_q_values": профіль.підтримані_q,
            "q_identification_state": профіль.стан_ідентифікації_q,
            "central_q_selection": рекомендація.get("central_q_selection"),
            "supported_q_profiles": рекомендація.get("supported_q_profiles"),
            "q_spread_is_acceptance_authority": False,
            "role": "challenger / diagnostic / fallback only",
        },
        # R5 §4. Профіль, що обрав peer-поля, стоїть окремо й поіменно.
        "comparator_profile": ({**компаратор.ідентичність(),
                                "system_recommendation":
                                    компаратор.рекомендація,
                                "selected_metrics": компаратор.оцінка}
                               if компаратор else None),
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
        "design", "credible_folds", "selected_q_by_fold",
        "distinct_selected_q", "selected_q_spread", "selected_q_iqr",
        "selected_q_median", "selected_q_range",
        "pooled_out_of_fold_calibration", "pooled_nominal_q_weighted",
        "bounds", "verdict", "observed_yield_treated_as_counterfactual",
        "selected_by_prediction_mae") if к in сезонне} | {
        "folds": [{к: з[к] for к in ("season", "fold_targets", "state",
                                     "selected_q") if к in з}
                  | ({"out_of_fold": з["out_of_fold"],
                      "out_of_fold_calibration": з["out_of_fold_calibration"]}
                     if "out_of_fold" in з else {})
                  for з in сезонне.get("folds") or ()]}


# ── чутливість масштабу фронтира до одного кроку `q` ────────────────────────
def перерахувати_з_q(контекст, кеш, профіль, цілі, зсув):
    """Записи тієї самої культури з `q`, зсунутим на один крок сітки.

    Профіль НЕ перевибирається й не переприймається: питання стоїть саме про
    масштаб фронтира, а не про те, чи був би інший `q` прийнятний. Усе інше —
    прийнятість, валідація приведення, ворота — лишається тим самим.
    """
    новий_q = round(профіль.параметри.рівень_верху + зсув, 6)
    if not 0.5 <= новий_q <= 0.95:
        return None
    зсунутий = ПФ.Профіль(
        профіль.farm_id, профіль.crop,
        профіль.параметри.копія(рівень_верху=новий_q),
        профіль.data_snapshot_id, профіль.рекомендація, профіль.оцінка,
        крос_сезон=профіль.крос_сезон)
    return новий_q, [В.запис(контекст, кеш, ціль, зсунутий, True)
                     for ціль in цілі]


def зріз_масштабу(записи):
    """Те, що треба порівняти при зсуві `q`.

    R4 змінив сенс цієї чутливості. Канонічне число з `q` більше не
    виходить, тому зсув `q` не рухає ні еталона, ні недобору — він рухає
    ЧЕЛЕНДЖЕРА. Важливо інше: чи починає челенджер перевертати грошовий
    висновок там, де раніше він із ним погоджувався.
    """
    канон = [з for з in записи if з["reference_status"] == В.ВСТАНОВЛЕНО]
    гроші = [з for з in канон if з["reference_money_eligible"]]
    недобори = [з["shortfall_t_ha"] for з in канон
                if (з["shortfall_t_ha"] or 0) > 0]
    return {
        "canonical_rows": len(канон),
        "money_ready_rows": len(гроші),
        "money_eligible_shortfall_rows": sum(
            1 for з in гроші if (з["shortfall_t_ha"] or 0) > 0),
        # R3. Зсув `q` рухає і робастний недобір — саме це число наступний
        # крок перетворює в гроші, тому в чутливості воно обовʼязкове.
        "robust_shortfall_rows": sum(
            1 for з in канон if з["robust_shortfall_established"]),
        "shortfall_money_ready_rows": sum(
            1 for з in записи if з["shortfall_money_ready"]),
        "q_challenges_empirical_rows": sum(
            1 for з in записи if з["q_challenger_state"] == В.Q_ОСКАРЖУЄ),
        "median_reference_t_ha": перцентилі(
            [з["reference_t_ha"] for з in канон]).get("median"),
        "median_shortfall_t_ha": перцентилі(недобори).get("median"),
        "p90_shortfall_t_ha": перцентилі(недобори).get("p90"),
    }


def чутливість_q(контекст, кеш, профілі, цілі_культур, крок, прогрес=None):
    """§10 · один крок сітки `q` вгору й униз після калібрування.

    Нульової чутливості ніхто не вимагає. Але якщо один крок принципово
    змінює економічне населення або масштаб, це мусить бути видно числом.
    """
    вихід = {}
    for культура, профіль in sorted(профілі.items()):
        цілі = цілі_культур[культура]
        if прогрес:
            прогрес("чутливість q · %s" % культура)
        база = зріз_масштабу([В.запис(контекст, кеш, ціль, профіль, True)
                              for ціль in цілі])
        сценарії = {"baseline_q": {**база,
                                   "q": профіль.параметри.рівень_верху}}
        for мітка, зсув in (("q_minus_one_step", -крок),
                            ("q_plus_one_step", крок)):
            готове = перерахувати_з_q(контекст, кеш, профіль, цілі, зсув)
            if готове is None:
                сценарії[мітка] = {"state": "OUTSIDE_CANDIDATE_GRID"}
                continue
            новий_q, записи = готове
            зріз = зріз_масштабу(записи)
            сценарії[мітка] = {
                **зріз, "q": новий_q,
                "canonical_rows_delta": зріз["canonical_rows"] - база["canonical_rows"],
                "money_ready_rows_delta": (зріз["money_ready_rows"]
                                           - база["money_ready_rows"]),
                "robust_shortfall_rows_delta": (
                    зріз["robust_shortfall_rows"]
                    - база["robust_shortfall_rows"]),
                "shortfall_money_ready_rows_delta": (
                    зріз["shortfall_money_ready_rows"]
                    - база["shortfall_money_ready_rows"]),
                "median_reference_delta_t_ha": _дельта(
                    зріз["median_reference_t_ha"], база["median_reference_t_ha"]),
                "median_shortfall_delta_t_ha": _дельта(
                    зріз["median_shortfall_t_ha"], база["median_shortfall_t_ha"]),
                "p90_shortfall_delta_t_ha": _дельта(
                    зріз["p90_shortfall_t_ha"], база["p90_shortfall_t_ha"]),
            }
        вихід[культура] = сценарії
    return вихід


def _дельта(a, b):
    return None if a is None or b is None else round(a - b, 4)
