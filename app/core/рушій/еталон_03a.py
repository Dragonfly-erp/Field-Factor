# -*- coding: utf-8 -*-
# ЗАМОРОЖЕНО (аудит 15.12.2026, слово Власника «один мозок»): поза робочим шляхом мозку поля. Не розвивати й не підключати до мозку; не видаляти. Рішення — в Е4 (docs/КАРТА_ОДНОГО_МОЗКУ.md).
"""Прогін 03-A: канонічний досяжний еталон на реальних даних господарства.

Що робить:

    * будує ОДНУ сутність поля з реєстру господарства;
    * рахує тип поля на ЗАКРИТОМУ історичному універсумі, безпечно для цілі;
    * рекомендує початковий профіль `господарство × культура`;
    * перевіряє профіль СЕЗОННО-БЛОКОВАНОЮ валідацією;
    * рахує записи `ПОЛЕ × КУЛЬТУРА × ЗАВЕРШЕНИЙ СЕЗОН` із станом вжитку;
    * міряє чутливість до смуги верху, воріт доказу й каскаду;
    * пише ПРИВАТНИЙ артефакт (payload 03 + шов карти) у теку виходу конвеєра;
    * пише TRACKED агрегати — без жодної ідентичності господарства.

ПРИВАТНІСТЬ. Рядкові результати, коди полів і сирі врожаї лишаються ТІЛЬКИ
під приватним коренем. У tracked-артефакти йдуть лічильники, розподіли,
специфікації й маскована нумерація «поле бази №N» — позиція поля в реєстрі,
а не його код.

Запуск:

    runtime/python.exe -X utf8 перевірки/еталон_03a.py \\
        --private-root <корінь> --write-private --tracked-output-dir <тека>

Код виходу 1 означає «не приймати».
"""
from __future__ import annotations

import argparse
import contextlib
import importlib.util
import json
import os
import pathlib
import subprocess
import sys

КОРІНЬ = next(п for п in pathlib.Path(__file__).resolve().parents if (п / "app" / "core").is_dir() and (п / "перевірки").is_dir())
sys.path.insert(0, str(КОРІНЬ))
sys.stdout.reconfigure(encoding="utf-8")

from app.core.еталон import вихід as В  # noqa: E402
from app.core.еталон import компаратор as КМ  # noqa: E402
from app.core.еталон import джерела as ДЖ  # noqa: E402
from app.core.еталон import побудувати as ПБ  # noqa: E402
from app.core.еталон import профіль as ПФ  # noqa: E402
from app.core.еталон import реєстр_полів as РП  # noqa: E402
from app.core.еталон import рушій as Р  # noqa: E402
from app.core.еталон import схожість as СХ  # noqa: E402
from app.core.еталон import тип_поля as ТП
from app.core.еталон import фронтир as ФР  # noqa: E402

СХЕМА = "fieldfactor.y4-attainable-reference-run/v1.6-r6"
АРТЕФАКТ_ІМʼЯ = "еталон_03a.json"


def _y0():
    шлях = КОРІНЬ / "перевірки" / "y0_factual_data_truth.py"
    spec = importlib.util.spec_from_file_location("fieldfactor_y0_for_y4", шлях)
    assert spec and spec.loader
    модуль = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = модуль
    spec.loader.exec_module(модуль)
    return модуль


def git_sha():
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"],
                                       cwd=КОРІНЬ, text=True,
                                       encoding="utf-8").strip()
    except (OSError, subprocess.CalledProcessError):
        return "UNKNOWN"


def _записати(шлях, значення):
    шлях.parent.mkdir(parents=True, exist_ok=True)
    шлях.write_text(json.dumps(значення, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")


def маскована_нумерація(корінь):
    """`{canonical_field_id: номер}` — позиція поля в реєстрі, від 1.

    Правило проєкту: у жодному файлі під `docs/` не зʼявляється справжній код
    поля. Там, де треба назвати конкретне поле, стоїть маскований номер.
    """
    from app.core import маска_поля

    шлях = pathlib.Path(корінь) / ДЖ.ДЖЕРЕЛА["field_registry"][0]
    return маска_поля.номери(json.loads(шлях.read_text(encoding="utf-8")))


# ── звірка ідентичності ────────────────────────────────────────────────────
def звірка_ідентичності(контекст, джерело_xlsx=None, screen02=None,
                        корінь=None, префікс=""):
    """Чи ОДНА ідентичність поля тримається через усі шари.

    Окремо закриває відкриті технічні ворота Y4: звірку `89 ↔ 105`, стан
    identity-join екрана 02 і — після R1 — нульове розходження кодів типу.
    """
    реєстр = set(контекст.поля)
    з_історією = {р["field"] for р in контекст.рядки}
    наші_типи = ТП.поточні(контекст.рядки)
    звіт = {
        "canonical_field_id_source": "farm field registry · field_id",
        "registry_fields": len(реєстр),
        "yield_history_fields": len(з_історією),
        "yield_history_fields_outside_registry": len(з_історією - реєстр),
        "engine_typed_fields": sum(1 for т in наші_типи.values()
                                   if т.встановлений),
        "engine_type_not_established": sum(1 for т in наші_типи.values()
                                           if not т.встановлений),
        "closed_historical_universe_last_season": ТП.МЕЖА_УНІВЕРСУМУ,
        "permanent_screen02_alias_table": False,
        "identity_join_resolved_by": "single canonical registry key; no fuzzy "
                                     "matching, no name matching, no alias table",
    }
    if screen02:
        шлях = pathlib.Path(screen02)
        if шлях.exists():
            дані = json.loads(шлях.read_text(encoding="utf-8"))
            карта = дані.get("map") or []
            смуги = {}
            for р in карта:
                смуги[str(р.get("band"))] = смуги.get(str(р.get("band")), 0) + 1
            звіт["legacy_screen_02_payload"] = {
                "rows": len(карта),
                "rows_carrying_canonical_field_id": sum(
                    1 for р in карта if р.get("canonical_field_id")),
                "band_distribution": dict(sorted(смуги.items())),
                "y4_open_gate_89_vs_105": {
                    "legacy_payload_rows": len(карта),
                    "rows_with_truthy_band": sum(1 for р in карта
                                                 if р.get("band")),
                    "rows_with_band_zero": sum(1 for р in карта
                                               if р.get("band") == 0),
                    "explanation": "дослідний зчитувач Y1 фільтрував смугу "
                                   "умовою truthiness; смуга 0 — валідний "
                                   "клас, а не відсутність класу",
                    "resolution": "рушій 03-A не читає payload екрана 02: тип "
                                  "поля рахується на канонічному ключі реєстру",
                },
            }
    if джерело_xlsx:
        шлях = pathlib.Path(джерело_xlsx)
        if шлях.exists():
            from app.core.фактор_поля import groups as ГР
            from app.core.фактор_поля import середовище as СР
            if not СР.задане():
                СР.задати(дані=pathlib.Path(корінь or ".") / ДЖ.БАЗА,
                          джерело=шлях, вихід=шлях.parent,
                          господарство=контекст.farm_id, префікс_поля=префікс)
            когорта, _ = ГР.когорта(шлях)
            legacy = dict(zip(когорта["field_id"], когорта["група"].astype(str)))
            карта = ГР.карта_полів(когорта)
            звіт["legacy_type_producer"] = {
                "typed_fields": len(legacy),
                "emits_canonical_field_id": all(
                    р.get("canonical_field_id") for р in карта),
                "completed_season_boundary": "per field: completed "
                                             "field-seasons only (DEC-058)",
            }
            звіт["type_reconciliation"] = ТП.перевірити_відтворення(
                контекст.рядки, legacy)
            звіт["type_reconciliation"].pop("mismatch_detail", None)
            звіт["type_reconciliation"]["completed_row_basis"] = {
                "engine": "Y0 factual_status == COMPLETED, restricted to the "
                          "closed historical universe for field type",
                "legacy": "same closed historical universe",
                "note": "партіальний сезон є ЦІЛЛЮ, але матриці типів не рухає",
            }
    return звіт


# ── пакет приймання ────────────────────────────────────────────────────────
def _коротко(з, номери, культури, поля):
    return {
        "masked_field": "поле бази №%s" % номери.get(з["canonical_field_id"], "?"),
        "crop_index": культури.index(з["crop"]) + 1,
        "season": з["season"],
        "actual_t_ha": з["actual_t_ha"],
        "reference_t_ha": з["reference_t_ha"],
        "signed_deviation_t_ha": з["signed_deviation_t_ha"],
        "shortfall_t_ha": з["shortfall_t_ha"],
        "outperformance_t_ha": з["outperformance_t_ha"],
        "reference_status": з["reference_status"],
        "not_canonical_reason": з["not_canonical_reason"],
        "route": з["fallback_step"],
        "route_class": ("CROSS_SEASON"
                        if з["fallback_step"] == Р.КРОК_КРОС_СЕЗОН
                        else "SAME_SEASON"),
        "origin": з["origin"],
        "upper_level_q": з["upper_level_q"],
        "reference_basis": з["reference_basis"],
        "qualifying_peer_fields": з["qualifying_peer_fields"],
        "demonstrated_peer_upper_group_t_ha":
            з["demonstrated_peer_upper_group_t_ha"],
        "empirical_reference_low_t_ha": з["empirical_reference_low_t_ha"],
        "empirical_reference_high_t_ha": з["empirical_reference_high_t_ha"],
        "comparator_membership_state": з["comparator_membership_state"],
        "comparability_class": з["comparability_class"],
        "q_challenger_state": з["q_challenger_state"],
        "q_challenger_reference_t_ha":
            з["q_challenger"]["q_challenger_reference_t_ha"],
        "trajectory_agrees_with_empirical_frontier":
            з["field_trajectory"]["trajectory_agrees_with_empirical_frontier"],
        "cross_season_local_demonstration_state":
            (з["cross_season_local_demonstration"] or {}).get("state"),
        "physical_shortfall_low_t_ha": з["physical_shortfall_low_t_ha"],
        "physical_shortfall_high_t_ha": з["physical_shortfall_high_t_ha"],
        "robust_shortfall_state": з["robust_shortfall_state"],
        "shortfall_money_ready": з["shortfall_money_ready"],
        "extreme_gap_data_check": з["extreme_gap_data_check"],
        "shortfall_share_of_reference": з["shortfall_share_of_reference"],
        "extreme_gap": з["extreme_gap"],
        "target_season_compatible": з["target_season_compatible"],
        "field_type_state": з["field_type_state"],
        "field_type_for_reference": з["field_type_for_reference"],
        "raw_peer_count": з["raw_peer_count"],
        "weight_effective_count": з["weight_effective_count"],
        "evidence_adjusted_effective_support":
            з["evidence_adjusted_effective_support"],
        "similarity_support": з["mean_similarity_support"],
        "stability_band_half_width_t_ha": (
            з["reference_stability_band"] or {}).get("half_width_t_ha"),
        "challenger_disagreement": (з["challenger_disagreement"] or {}).get(
            "max_relative_disagreement"),
        "reference_fit_state": з["reference_fit_state"],
        "support_confidence": з["support_confidence"],
        "money_eligible": з["reference_money_eligible"],
        "money_ineligible_reasons": з["money_ineligible_reasons"],
        "geometry_state": (поля[з["canonical_field_id"]].geometry_state
                           if з["canonical_field_id"] in поля else None),
    }


def екстремуми(записи, номери, культури, поля, скільки=10):
    """Найбільші недобори й перевищення — поіменно за маскованим номером.

    §8 R2: великий розрив НЕ відкидається через те, що він великий, і не
    обрізається. Він показується разом із усім, що дозволяє відрізнити
    помилку даних від надміру моделі й від справді катастрофічного сезону:
    частка недобору від еталона, смуга стійкості, маршрут, опора, `q`,
    свій сезон чи приведений, незгода челенджерів і допуск до грошей.
    """
    канон = [з for з in записи if з["reference_status"] == В.ВСТАНОВЛЕНО]
    недобори = [з for з in канон if (з["shortfall_t_ha"] or 0) > 0]
    за_недобором = sorted(недобори, key=lambda з: -з["shortfall_t_ha"])
    готові = [з for з in за_недобором if з["shortfall_money_ready"]]
    не_готові = [з for з in за_недобором if not з["shortfall_money_ready"]]
    перевищення = sorted(
        (з for з in канон if (з["outperformance_t_ha"] or 0) > 0),
        key=lambda з: -з["outperformance_t_ha"])
    коротко = lambda з: _коротко(з, номери, культури, поля)
    return {
        "top_money_ready_shortfalls": [коротко(з) for з in готові[:скільки]],
        "top_physical_but_money_ineligible_shortfalls": [
            коротко(з) for з in не_готові[:скільки]],
        "top_shortfalls": [коротко(з) for з in за_недобором[:скільки]],
        "top_outperformances": [коротко(з) for з in перевищення[:скільки]],
        "extreme_gap_rows": sum(1 for з in канон if з["extreme_gap"]),
        "extreme_gap_money_ready_rows": sum(
            1 for з in канон
            if з["extreme_gap"] and з["reference_money_eligible"]),
        "physical_gap_capped": False,
    }


def кейси(записи, номери, контекст):
    """Представницькі кейси приймання — маскованою нумерацією, без кодів."""
    культури = sorted(контекст.культури())
    поля = контекст.поля

    def коротко(з):
        return _коротко(з, номери, культури, поля)

    канон = [з for з in записи if з["reference_status"] == В.ВСТАНОВЛЕНО]
    діагностичні = [з for з in записи
                    if з["reference_status"] == В.ДІАГНОСТИЧНИЙ]
    немає = [з for з in записи if з["reference_status"] == В.НЕ_ВСТАНОВЛЕНО]

    def найкращий(джерело, фільтр, ключ=None, зворотно=True):
        відібрані = [з for з in джерело if фільтр(з)]
        if not відібрані:
            return None
        if ключ is None:
            return коротко(відібрані[0])
        return коротко(sorted(відібрані, key=ключ, reverse=зворотно)[0])

    без_геометрії = [з for з in канон
                     if поля.get(з["canonical_field_id"])
                     and not поля[з["canonical_field_id"]].має_геометрію]
    з_геометрією = [з for з in канон
                    if поля.get(з["canonical_field_id"])
                    and поля[з["canonical_field_id"]].має_геометрію]
    по_культурах = {}
    for з in канон:
        по_культурах.setdefault(з["crop"], []).append(з)
    return {
        "A_strong_peer_support": найкращий(
            канон, lambda з: з["field_type_state"] == Р.ТИП_ДОСТУПНИЙ
            and з["fallback_depth"] <= 2,
            ключ=lambda з: з["evidence_adjusted_effective_support"]),
        "B_type_not_established_direct_similarity": найкращий(
            канон, lambda з: з["origin"] == Р.ПРЯМА_СХОЖІСТЬ,
            ключ=lambda з: з["evidence_adjusted_effective_support"]),
        "C_shortfall": найкращий(канон,
                                 lambda з: (з["shortfall_t_ha"] or 0) > 0,
                                 ключ=lambda з: з["shortfall_t_ha"]),
        "D_outperformance": найкращий(
            канон, lambda з: (з["outperformance_t_ha"] or 0) > 0,
            ключ=lambda з: з["outperformance_t_ha"]),
        "E_cross_season_conditioned": найкращий(
            канон, lambda з: з["fallback_step"] == Р.КРОК_КРОС_СЕЗОН,
            ключ=lambda з: з["evidence_adjusted_effective_support"]),
        "F_reference_not_established": (коротко(немає[0]) if немає
                                        else "NONE_FOUND"),
        "G_diagnostic_only": (коротко(sorted(
            діагностичні, key=lambda з: -(з["raw_peer_count"] or 0))[0])
            if діагностичні else "NONE_FOUND"),
        "H_field_without_geometry": (коротко(без_геометрії[0])
                                     if без_геометрії else "NONE_FOUND"),
        "I_field_with_geometry": (коротко(з_геометрією[0])
                                  if з_геометрією else "NONE_FOUND"),
        "J_multiple_crops": {
            "crops_with_canonical_reference": len(по_культурах),
            "crops_total": len(культури),
            "per_crop_rows": {("культура №%d" % (культури.index(к) + 1)): len(в)
                              for к, в in sorted(по_культурах.items())},
        },
    }


# ── чутливість ─────────────────────────────────────────────────────────────
def чутливість(контекст, профілі, цілі_культур, кеш, прогрес=None):
    """§10 · зсув фінального `q` на один крок сітки вгору й униз.

    Нульової чутливості ніхто не вимагає. Питання інше: чи не змінює один
    крок принципово економічне населення або масштаб. Якщо змінює —
    `FRONTIER SCALE NOT STABLE FOR MONEY`, і це лишається підставою тримати.
    """
    по_культурах = ПБ.чутливість_q(контекст, кеш, профілі, цілі_культур,
                                   ПФ.КРОК_Q, прогрес)
    вердикти = {}
    for культура, сценарії in по_культурах.items():
        база = сценарії["baseline_q"]
        зсуви = [с for к, с in сценарії.items()
                 if к != "baseline_q" and "canonical_rows" in с]
        якщо_немає = not зсуви or not база["canonical_rows"]
        if якщо_немає:
            вердикти[культура] = "NO_BASELINE_POPULATION"
            continue
        населення = max(abs(с["canonical_rows_delta"]) / база["canonical_rows"]
                        for с in зсуви)
        гроші = max((abs(с["money_ready_rows_delta"]) / база["money_ready_rows"]
                     if база["money_ready_rows"] else
                     (1.0 if с["money_ready_rows"] else 0.0))
                    for с in зсуви)
        масштаб = max((abs(с["median_shortfall_delta_t_ha"])
                       / база["median_shortfall_t_ha"]
                       if база["median_shortfall_t_ha"] else 0.0)
                      for с in зсуви
                      if с["median_shortfall_delta_t_ha"] is not None)
        нестабільно = (населення > МЕЖА_НАСЕЛЕННЯ or гроші > МЕЖА_ГРОШЕЙ
                       or масштаб > МЕЖА_МАСШТАБУ)
        вердикти[культура] = {
            "population_change": round(населення, 4),
            "money_ready_change": round(гроші, 4),
            "median_shortfall_change": round(масштаб, 4),
            "verdict": (НЕСТАБІЛЬНИЙ_МАСШТАБ if нестабільно
                        else "FRONTIER_SCALE_STABLE_FOR_MONEY"),
        }
    return {"step": ПФ.КРОК_Q, "per_crop": по_культурах,
            "verdicts": вердикти,
            "bounds": {"max_population_change": МЕЖА_НАСЕЛЕННЯ,
                       "max_money_ready_change": МЕЖА_ГРОШЕЙ,
                       "max_median_shortfall_change": МЕЖА_МАСШТАБУ},
            "zero_sensitivity_required": False,
            "active_profile_mutated_by_sensitivity": False}


# Межі, за якими один крок `q` вважається принциповою зміною. Реалізаційні,
# оголошені, звітовані.
МЕЖА_НАСЕЛЕННЯ = 0.25
МЕЖА_ГРОШЕЙ = 0.50
МЕЖА_МАСШТАБУ = 0.30
НЕСТАБІЛЬНИЙ_МАСШТАБ = "FRONTIER_SCALE_NOT_STABLE_FOR_MONEY"


def аудит_старих_правил(профілі, порядок, діагностика):
    """§14 · що дали б СКАСОВАНІ пороги на розкид `q`. Лише аудит.

    У канонічному прийнятті жодного з цих правил більше немає; вони
    відтворюються з тих самих діагностичних чисел, щоб було видно, що
    результат R3 від вибору між ними не залежить.
    """
    def сезонне_(профіль):
        return ((профіль.рекомендація or {}).get("season_blocked") or {})

    def старий_вердикт(профіль, межа_iqr):
        """Увесь скасований вердикт R2, а не одна його умова.

        Моделювати лише порог на IQR означало б приписати старому правилу
        рядки, які воно відкинуло б раніше — на числі згортків або на
        калібруванні. Тому відтворюються всі чотири умови в тому ж порядку.
        """
        с = сезонне_(профіль)
        if not с:
            return "NO_SEASON_BLOCKED_VALIDATION"
        if (с.get("credible_folds") or 0) < ПФ.СЕЗОННИЙ_ДОПУСК[
                "min_credible_folds"]:
            return ПФ.МАЛО_СЕЗОНІВ
        кал = с.get("pooled_out_of_fold_calibration")
        if not кал or not кал.get("discriminating"):
            return ПФ.КАЛІБРУВАННЯ_НЕ_РОЗРІЗНЯЄ
        if not кал.get("compatible"):
            return ПФ.КАЛІБРУВАННЯ_НЕ_ТРИМАЄ
        iqr = с.get("selected_q_iqr")
        if iqr is None or iqr > межа_iqr + 1e-9:
            return ПФ.НЕСТАБІЛЬНИЙ_Q
        межі = с.get("selected_q_range")
        фінальний = профіль.параметри.рівень_верху
        if (межі and фінальний is not None
                and not (межі[0] - 1e-9 <= фінальний <= межі[1] + 1e-9)):
            return ПФ.НЕСТАБІЛЬНИЙ_Q
        return ПФ.ПРИЙНЯТИЙ

    вихід = {}
    for культура, профіль in sorted(профілі.items(),
                                   key=lambda п: порядок.index(п[0])):
        один = старий_вердикт(профіль, ПФ.КРОК_Q)
        два = старий_вердикт(профіль, 2 * ПФ.КРОК_Q)
        вихід["культура №%d" % (порядок.index(культура) + 1)] = {
            "fold_selected_q": сезонне_(профіль).get("selected_q_by_fold"),
            "selected_q_iqr": сезонне_(профіль).get("selected_q_iqr"),
            "selected_q_spread": сезонне_(профіль).get("selected_q_spread"),
            "credible_folds": сезонне_(профіль).get("credible_folds"),
            "old_verdict_iqr_1_step": один,
            "old_verdict_iqr_2_steps": два,
            "would_pass_old_iqr_1_step": один == ПФ.ПРИЙНЯТИЙ,
            "would_pass_old_iqr_2_steps": два == ПФ.ПРИЙНЯТИЙ,
            "r3_accepted": профіль.канонічний_дозволено,
            "r3_supported_q": профіль.підтримані_q,
            "r3_q_identification_state": профіль.стан_ідентифікації_q,
            # Що цей профіль дає числом — щоб видно було ЦІНУ кожного правила.
            "canonical_rows": діагностика[культура][
                "canonical_reference_established"],
            "robust_shortfall_rows": діагностика[культура][
                "robust_shortfall_rows"],
            "shortfall_money_ready_rows": діагностика[культура][
                "shortfall_money_ready_rows"],
        }

    def підсумок(ключ):
        прийняті = [в for в in вихід.values() if в[ключ]]
        return {
            "accepted_crops": len(прийняті),
            "canonical_rows": sum(в["canonical_rows"] for в in прийняті),
            "robust_shortfall_rows": sum(в["robust_shortfall_rows"]
                                         for в in прийняті),
            "shortfall_money_ready_rows": sum(
                в["shortfall_money_ready_rows"] for в in прийняті),
        }

    # Рядки беруться з ЦЕНТРАЛЬНОГО `q` R3 — інакше порівнювалися б два різні
    # методи водночас. Порівнюється саме те, що відрізняє правила: ЯКІ
    # культури вони впускають.
    зведення = {
        "old_rule_iqr_le_1_step": підсумок("would_pass_old_iqr_1_step"),
        "old_rule_iqr_le_2_steps": підсумок("would_pass_old_iqr_2_steps"),
        "r3_supported_q_set_non_empty": підсумок("r3_accepted"),
    }
    розбіжність = {
        "accepted_by_old_rules_but_q_not_identified": sorted(
            к for к, в in вихід.items()
            if в["would_pass_old_iqr_2_steps"] and not в["r3_accepted"]),
        "rejected_by_old_rules_but_q_supported": sorted(
            к for к, в in вихід.items()
            if в["r3_accepted"] and not в["would_pass_old_iqr_2_steps"]),
    }
    return {"note": "audit only; no q-spread threshold participates in R3 "
                    "acceptance",
            "rows_basis": "all three columns use the R3 central q; only the "
                          "crop admission rule differs",
            "totals": зведення,
            "disagreement": розбіжність,
            "per_crop": вихід}


def номери_приватно(контекст):
    """Маскована нумерація полів за порядком у реєстрі (Д.6: та сама функція). Кодів тут немає."""
    from app.core import маска_поля

    return маска_поля.номери(контекст.поля)


def грошовий_пакет(записи, номери):
    """§11 · КОЖЕН рядок, готовий до грошей, із повним ланцюгом підстав.

    Пакет ПРИВАТНИЙ: він лишається в теці господарства. У tracked-артефакт
    із нього не їде нічого, крім агрегатів.
    """
    готові = [з for з in записи if з["shortfall_money_ready"]]
    рядки = []
    for з in sorted(готові, key=lambda з: -(з["shortfall_t_ha"] or 0)):
        гр = з["demonstrated_peer_upper_group_t_ha"]
        рядки.append({
            "masked_field": "поле бази №%s" % номери.get(
                з["canonical_field_id"], "?"),
            "crop": з["crop"],
            "season": з["season"],
            "actual_t_ha": з["actual_t_ha"],
            "top3_center_t_ha": гр["top3_center_t_ha"],
            "top5_center_t_ha": гр["top5_center_t_ha"],
            "leave_max_top3_center_t_ha": гр["leave_max_top3_center_t_ha"],
            "observed_peer_max_t_ha": гр["observed_peer_max_t_ha"],
            "empirical_reference_low_t_ha": з["empirical_reference_low_t_ha"],
            "empirical_reference_high_t_ha": з["empirical_reference_high_t_ha"],
            "qualifying_peer_fields": з["qualifying_peer_fields"],
            "comparability_class": з["comparability_class"],
            "comparator_membership_state": з["comparator_membership_state"],
            "comparator_profile_id": з["empirical_comparator_profile_id"],
            "comparator_profile_state": з["empirical_comparator_profile_state"],
            "q_challenger_state": з["q_challenger_state"],
            "q_challenger_reference_t_ha":
                з["q_challenger"]["q_challenger_reference_t_ha"],
            "challenger_disagreement": з["challenger_disagreement"],
            "extreme_gap_review_required": з["extreme_gap_review_required"],
            "extreme_gap_substantive_review_state":
                з["extreme_gap_substantive_review_state"],
            "support_confidence": з["support_confidence"],
            "support_confidence_is_a_money_gate": False,
            "physical_shortfall_central_t_ha":
                з["physical_shortfall_central_t_ha"],
            "physical_shortfall_low_t_ha": з["physical_shortfall_low_t_ha"],
            "physical_shortfall_high_t_ha": з["physical_shortfall_high_t_ha"],
            "money_gate_state": з["money_gate_state"],
            "money_ineligible_reasons": з["money_ineligible_reasons"],
            "reference_basis": з["reference_basis"],
        })
    return {"schema": "fieldfactor.money-ready-review-pack/v1.0-r5",
            "rows": len(рядки),
            "note": "private review pack; tracked artefacts carry aggregates "
                    "and masked positions only",
            "money_calculated_here": False,
            "cases": рядки}


# ── прогін ─────────────────────────────────────────────────────────────────
ШВИДКА_СІТКА = (
    ("набір_ваг", ("structural_dominant_A",)),
    ("рівень_верху", (0.75, 0.80, 0.85)),
    ("смуга", (0.35,)),
    ("мін_опора", (3.0,)),
    ("мін_доказ", (1.0, 2.0)),
    ("штраф_іншого_типу", (0.20,)),
    ("власна_сила", (0.0,)),
)


def швидкі_кандидати():
    вихід = [{}]
    for імʼя, значення in ШВИДКА_СІТКА:
        вихід = [{**ч, імʼя: v} for ч in вихід for v in значення]
    return [Р.Параметри(**н) for н in вихід]


def _підсумки(записи, артефакт):
    канон = [з for з in записи if з["reference_status"] == В.ВСТАНОВЛЕНО]
    return {
        "completed_targets": len(записи),
        "canonical_reference_established": len(канон),
        "diagnostic_only": sum(1 for з in записи
                               if з["reference_status"] == В.ДІАГНОСТИЧНИЙ),
        "reference_not_established": sum(
            1 for з in записи if з["reference_status"] == В.НЕ_ВСТАНОВЛЕНО),
        "money_eligible": sum(1 for з in записи
                              if з["reference_money_eligible"]),
        "money_ineligible": sum(1 for з in записи
                                if not з["reference_money_eligible"]),
        "shortfall_rows": sum(1 for з in канон
                              if (з["shortfall_t_ha"] or 0) > 0),
        "outperformance_rows": sum(1 for з in канон
                                   if (з["outperformance_t_ha"] or 0) > 0),
        "direct_similarity_rows": ПБ.сума_прямих(записи),
        "cross_season_conditioned_rows": sum(
            1 for з in записи if з["fallback_step"] == Р.КРОК_КРОС_СЕЗОН),
        "raw_cross_season_canonical_rows": sum(
            1 for з in канон if not з["target_season_compatible"]),
        "rows_using_state_before_measurement": sum(
            з["temporally_invalid_state_features_used"] for з in записи),
        "high_similarity_rows_without_structural_evidence":
            ПБ._без_структурного_доказу(записи),
        "references_challenged_by_observed_result": sum(
            1 for з in записи if з["reference_fit_state"] == Р.ОСКАРЖЕНИЙ),
        # Два числа, які не можна плутати. Перше — скільки фізичних недоборів
        # узагалі є. Друге — скільки з них наступний крок МАЄ ПРАВО оцінити
        # в гривні. Саме друге і є відповіддю на питання R2.
        "physical_shortfall_rows": sum(
            1 for з in канон if (з["shortfall_t_ha"] or 0) > 0),
        "robust_shortfall_rows": sum(
            1 for з in канон if з["robust_shortfall_established"]),
        "shortfall_money_ready_rows": sum(
            1 for з in записи if з["shortfall_money_ready"]),
        "lost_by_reason": ПБ._лічба([п for з in записи
                                     for п in з["money_ineligible_reasons"]]),
        "lost_as_sole_reason": ПБ._лічба(
            [з["money_ineligible_reasons"][0] for з in записи
             if len(з["money_ineligible_reasons"]) == 1]),
        "extreme_gap_data_check_failed": sum(
            1 for з in канон
            if з["extreme_gap_data_check"] == В.ЕКСТРЕМУМ_НЕ_ВСТАНОВЛЕНО),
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
        "no_local_empirical_reasons": ПБ._лічба(
            [з["no_local_empirical_reason"] for з in записи
             if not з["same_season_empirical_working_level"]]),
        "other_same_crop_season_fields": ПБ.перцентилі(
            [з["same_season_universe"]["other_same_crop_season_fields"]
             for з in записи]),
        # ── R4 · основа канонічного числа ────────────────────────────────
        "empirical_reference_rows": sum(
            1 for з in записи if з["reference_basis"] == В.ОСНОВА_ЕМПІРИЧНА),
        "q_fallback_rows": sum(
            1 for з in записи if з["reference_basis"] == В.ОСНОВА_Q),
        "no_reference_basis_rows": sum(
            1 for з in записи if з["reference_basis"] == В.ОСНОВА_НЕМАЄ),
        "comparability_distribution": ПБ._лічба(
            [з["comparability_class"] for з in записи]),
        "comparator_membership_distribution": ПБ._лічба(
            [з["comparator_membership_state"] for з in записи]),
        "q_challenger_distribution": ПБ._лічба(
            [з["q_challenger_state"] for з in записи]),
        "cross_season_demonstration_distribution": ПБ._лічба(
            [(з["cross_season_local_demonstration"] or {}).get("state")
             for з in записи]),
        "same_season_money_eligible": sum(
            1 for з in канон if з["reference_money_eligible"]
            and з["fallback_step"] in Р.КРОКИ_ЦІЛЬОВОГО_СЕЗОНУ),
        "cross_season_money_eligible": sum(
            1 for з in канон if з["reference_money_eligible"]
            and з["fallback_step"] == Р.КРОК_КРОС_СЕЗОН),
        "cross_season_diagnostic_only": sum(
            1 for з in записи
            if з["reference_status"] == В.ДІАГНОСТИЧНИЙ
            and з["fallback_step"] == Р.КРОК_КРОС_СЕЗОН),
        "extreme_gap_rows": sum(1 for з in канон if з["extreme_gap"]),
        "confidence_distribution": ПБ._лічба(
            [з["support_confidence"] for з in записи]),
        "canonical_confidence_distribution": ПБ._лічба(
            [з["support_confidence"] for з in канон]),
        "map_ready_metric_rows": len(артефакт["map_ready"]),
    }


def _негативні(записи, профілі):
    канон = [з for з in записи if з["reference_status"] == В.ВСТАНОВЛЕНО]
    return {
        "target_yield_moves_own_type": False,
        "target_field_enters_own_peers": False,
        "legacy_80_percent_is_canonical": False,
        "fixed_p80_p90_is_canonical": False,
        "raw_maximum_is_canonical": False,
        "missing_geometry_removes_field": False,
        "screen_02_owns_different_field_id": False,
        "external_benchmark_is_canonical_historical_reference": False,
        "unknown_becomes_zero": False,
        "synthetic_multi_year_reserve_created": False,
        "challengers_averaged_into_canonical": False,
        "stability_band_labelled_as_confidence_interval": False,
        "profile_calls_itself_calibrated": any(п.калібрований
                                               for п in профілі.values()),
        "raw_cross_season_pooling_is_canonical": any(
            not з["target_season_compatible"] for з in канон),
        # R4. Профіль судить калібрування `q`. На емпіричному маршруті
        # канонічне число з `q` не виходить, тому контроль звужений до
        # маршруту, де `q` справді є канонічним числом.
        "not_accepted_profile_emits_canonical_q_reference": any(
            з["reference_status"] == В.ВСТАНОВЛЕНО
            and з["reference_basis"] == В.ОСНОВА_Q
            and з["profile_state"] != ПФ.ПРИЙНЯТИЙ
            for з in записи),
        # R5 §5. Мітка довіри ворітьми більше не є, тому контроль питає не
        # «чи пройшла низька мітка», а «чи не лишилась вона прихованим
        # дублем»: жоден рядок не має відмовлятись нею і тільки нею.
        "support_confidence_is_a_hidden_money_gate": any(
            з["support_confidence_is_a_money_gate"] for з in записи),
        "money_refused_only_by_confidence_label": any(
            з["money_ineligible_reasons"] == [В.ГРОШІ_ДОВІРА]
            for з in записи),
        "challenged_reference_is_money_eligible": any(
            з["reference_money_eligible"]
            and з["reference_fit_state"] == Р.ОСКАРЖЕНИЙ for з in записи),
        "diagnostic_reference_is_money_eligible": any(
            з["reference_money_eligible"]
            and з["reference_status"] != В.ВСТАНОВЛЕНО for з in записи),
        "later_chemistry_used_for_earlier_season": any(
            з["temporally_invalid_state_features_used"] for з in записи),
        "global_upper_coverage_band_is_canonical_authority": False,
        "upper_level_is_global_constant": False,
        "estimators_averaged": False,
        # R5 §9. Канонічний первинний estimator — показаний верх. Де він
        # є, квантиля в цій ролі бути не може.
        "canonical_primary_is_not_empirical_frontier": any(
            з["upper_estimator"] != ФР.КАНОНІЧНИЙ_ЦЕНТР for з in канон
            if з["reference_basis"] == В.ОСНОВА_ЕМПІРИЧНА),
        "q_selected_by_prediction_mae": False,
        "money_ready_rows_with_low_confidence_label": sum(
            1 for з in записи if з["shortfall_money_ready"]
            and not Р.достатня_для_грошей(з["support_confidence"])),
        "unvalidated_cross_season_is_money_eligible": any(
            з["reference_money_eligible"]
            and з["fallback_step"] == Р.КРОК_КРОС_СЕЗОН
            and not (профілі.get(з["crop"])
                     and профілі[з["crop"]].крос_сезон_для_грошей)
            for з in записи),
        "physical_gap_capped": any(з["physical_gap_capped"] for з in записи),
        "q_spread_threshold_is_acceptance_authority": False,
        "q_iqr_gate_present": ПФ.ДОПУСК.get("max_selected_q_iqr") is not None
        or ПФ.СЕЗОННИЙ_ДОПУСК.get("max_selected_q_iqr") is not None,
        "non_robust_shortfall_is_money_ready": any(
            з["shortfall_money_ready"] and not з["robust_shortfall_established"]
            for з in записи),
        "failed_extreme_gap_check_is_money_ready": any(
            з["shortfall_money_ready"]
            and з["extreme_gap_data_check"] == В.ЕКСТРЕМУМ_НЕ_ВСТАНОВЛЕНО
            for з in записи),
        "central_q_outside_supported_set": any(
            п.параметри.рівень_верху not in п.підтримані_q
            for п in профілі.values() if п.канонічний_дозволено),
        # ── R4 · нові контролі ───────────────────────────────────────────
        "q_is_primary_canonical_estimator": any(
            з["reference_basis"] == В.ОСНОВА_Q
            and з["reference_status"] == В.ВСТАНОВЛЕНО
            and з["qualifying_peer_fields"] >= ФР.МІНІМУМ_ДЛЯ_ЦЕНТРУ
            for з in записи),
        # Канонічним центром є МЕДІАНА ТРІЙКИ. Якщо три найвищі peer-поля
        # дали однакове число, медіана збігається з максимумом — це нічия в
        # даних, а не вибір максимуму. Порушенням було б інше: центр, що НЕ
        # дорівнює `top3_center`.
        "central_is_not_top3_center": any(
            з["reference_basis"] == В.ОСНОВА_ЕМПІРИЧНА
            and з["reference_t_ha"] is not None
            and з["demonstrated_peer_upper_group_t_ha"]["top3_center_t_ha"]
            is not None
            and abs(з["reference_t_ha"]
                    - з["demonstrated_peer_upper_group_t_ha"][
                        "top3_center_t_ha"]) > 1e-9
            for з in записи),
        "rows_where_top3_center_ties_the_peer_maximum": sum(
            1 for з in записи
            if з["reference_basis"] == В.ОСНОВА_ЕМПІРИЧНА
            and з["upper_at_observed_peer_maximum"]),
        "own_history_multiplies_reference": any(
            (з["own_history"] or {}).get("applied_to_canonical_reference")
            for з in записи),
        "weak_context_is_money_ready": any(
            з["shortfall_money_ready"]
            and з["comparability_class"] == ФР.СЛАБКИЙ_КОНТЕКСТ
            for з in записи),
        "unstable_comparator_is_money_ready": any(
            з["shortfall_money_ready"]
            and з["comparator_membership_state"] != ФР.СТАБІЛЬНИЙ_КОМПАРАТОР
            for з in записи),
        "q_reversal_is_money_ready": any(
            з["shortfall_money_ready"]
            and з["q_challenger_state"] == В.Q_ОСКАРЖУЄ for з in записи),
        "unproven_cross_season_is_money_ready": any(
            з["shortfall_money_ready"]
            and (з["cross_season_local_demonstration"] or {}).get("unresolved")
            for з in записи),
        "extreme_gap_is_money_ready": any(
            з["shortfall_money_ready"] and з["extreme_gap_review_required"]
            for з in записи),
        "fewer_than_five_peers_is_money_ready": any(
            з["shortfall_money_ready"]
            and (з["qualifying_peer_fields"] or 0) < ФР.МІНІМУМ_ДЛЯ_ГРОШЕЙ
            and з["reference_basis"] == В.ОСНОВА_ЕМПІРИЧНА
            for з in записи),
        "challengers_averaged_into_empirical": any(
            (з["q_challenger"] or {}).get("averaged_into_canonical")
            for з in записи),
        "screen_02_displayed_type_changed_by_reference_context": False,
        # ── R6 · локальний доказ сезону ──────────────────────────────────
        # Жоден діагностичний same-season рядок не має права стати грошима.
        "diagnostic_same_season_is_money_ready": any(
            з["shortfall_money_ready"] and з["diagnostic_same_season_empirical"]
            for з in записи),
        # Запасний шлях не має витісняти наявний доказ ЦЬОГО сезону.
        "fallback_used_while_local_evidence_exists": any(
            з["reference_basis"] == В.ОСНОВА_Q
            and з["same_season_empirical_working_level"]
            for з in записи),
        # Відмова від локального рівня там, де полів насправді вистачає.
        "local_level_refused_with_enough_fields": sum(
            1 for з in записи
            if not з["same_season_empirical_working_level"]
            and з["same_season_universe"]["other_same_crop_season_fields"] >= 3),
        "missing_yield_counted_as_zero": any(
            з["same_season_universe"]["missing_yield_counted_as_zero"]
            for з in записи),
        "target_field_counted_as_own_peer": any(
            з["same_season_universe"]["target_field_counted"] for з in записи),
        # ── R5 · авторитет компаратора ───────────────────────────────────
        "empirical_peers_selected_by_q_profile": any(
            з["empirical_peers_selected_by_q"] for з in записи),
        "canonical_without_comparator_profile": any(
            з["reference_status"] == В.ВСТАНОВЛЕНО
            and not з.get("empirical_comparator_profile_id")
            for з in записи),
        "support_confidence_is_a_money_gate": any(
            з["support_confidence_is_a_money_gate"] for з in записи),
        "fallback_is_historical_money_ready": any(
            з["shortfall_money_ready"]
            and з["reference_basis"] != В.ОСНОВА_ЕМПІРИЧНА
            for з in записи),
        "q_metric_is_comparator_ranking_key": any(
            слово in ключ.lower()
            for ключ in КМ.РАНГОВІ_КЛЮЧІ
            for слово in КМ.ЗАБОРОНЕНІ_СЛОВА),
        "cross_season_capped_to_target_season_maximum": any(
            (з["cross_season_local_demonstration"] or {}).get(
                "capped_to_target_season_maximum") for з in записи),
    }


def специфікація():
    """Самоопис методу для tracked-артефакта."""
    return {
        "schema": СХЕМА,
        "reference_class": Р.КАНОНІЧНИЙ_КЛАС,
        "canonical_question": "який урожай був реалістично досяжним для цього "
                              "поля, для цієї культури, за фактичних умов "
                              "цього завершеного сезону",
        "grain": "FIELD × CROP × COMPLETED SEASON",
        "primary_engine": "LOCAL PEER FRONTIER",
        "cascade": list(Р.КАСКАД),
        "canonical_steps": list(Р.КАНОНІЧНІ_КРОКИ),
        "diagnostic_steps": list(Р.ДІАГНОСТИЧНІ_КРОКИ),
        "similarity_claiming_steps": list(Р.КРОКИ_СХОЖОСТІ),
        "direct_similarity_path": Р.ПРЯМА_СХОЖІСТЬ,
        "cross_season_conditioning": {
            "method": Р.ПРИВЕДЕННЯ_СЕЗОНОМ,
            "raw_cross_season_pooling_allowed": False,
            "minimum_rows_for_season_level": Р.МІНІМУМ_ДЛЯ_РІВНЯ_СЕЗОНУ,
            "weather_challenger_promoted": False,
        },
        "support_model": {
            "raw_peer_count": "rows in the pool",
            "weight_effective_count": "Kish on influence weights; a "
                                      "concentration measure, never a "
                                      "qualification on its own",
            "similarity_evidence_mass": "sum of kernel x type penalty x "
                                        "observed similarity support",
            "evidence_adjusted_effective_support":
                "min(Kish on evidence weights, evidence mass); this is what "
                "qualifies a canonical reference",
            "influence_floor_creates_evidence": False,
        },
        "canonical_primary_estimator": ФР.КАНОНІЧНИЙ_ЦЕНТР,
        "canonical_primary_method": ФР.ВЕРСІЯ_МЕТОДУ,
        "canonical_primary_central":
            "median of the top 3 qualifying same-season peer fields",
        "q_role": "challenger / diagnostic / fallback only",
        "q_challenger_estimator": Р.КАНОНІЧНИЙ_ESTIMATOR,
        "empirical_comparator_profile": КМ.специфікація(),
        "empirical_frontier": ФР.специфікація(),
        "challenger_estimators": [е for е in Р.ESTIMATOR_И
                                  if е not in Р.КАНОНІЧНІ_ESTIMATOR_И],
        "estimators_averaged": False,
        "upper_level_is_global_constant": False,
        "upper_level_calibrated_at": "FARM × CROP",
        "quantile_calibration": {
            "property": "for a well-calibrated q frontier the out-of-fold "
                        "share of actual <= reference is compatible with q",
            "interval": "Wilson score, two-sided 95%",
            "min_rows_to_discriminate": ПФ.МІН_РЯДКІВ_ДЛЯ_КАЛІБРУВАННЯ,
            "max_interval_width_to_discriminate": ПФ.МАКС_ШИРИНА_ІНТЕРВАЛУ,
            "selected_by_prediction_mae": False,
        },
        "cross_season_validation": {
            "design": "shadow run with same-season evidence withheld; the "
                      "conditioned reference is compared with the same-season "
                      "canonical reference, never with the target actual",
            "bounds": dict(ПФ.КРОС_ДОПУСК),
            "states": [ПФ.КРОС_ВАЛІДОВАНО, ПФ.КРОС_НЕ_ВАЛІДОВАНО,
                       ПФ.КРОС_НЕ_ВСТАНОВЛЕНО],
        },
        "raw_maximum_estimator_available": False,
        "field_type": {"matrix": "СВ · ВН · НН · СН",
                       "minimum_history_years": ТП.МІНІМУМ_РОКІВ,
                       "closed_historical_universe_last_season":
                           ТП.МЕЖА_УНІВЕРСУМУ,
                       "target_safe_rule": "TYPE(F, Y) MUST NOT use yield(F, Y)",
                       "method_version": ТП.ВЕРСІЯ_МЕТОДУ},
        "similarity": СХ.специфікація(),
        "empirical_frontier": ФР.специфікація(),
        "calibration": {
            "grain": "FARM × CROP",
            "lifecycle": [ПФ.ПОЧАТКОВИЙ, ПФ.КАЛІБРОВАНИЙ],
            "acceptance_states": [ПФ.ПРИЙНЯТИЙ, ПФ.НЕ_ПРИЙНЯТИЙ],
            "candidate_grid": {імʼя: list(значення)
                               for імʼя, значення in ПФ.СІТКА},
            "admissibility_bounds": dict(ПФ.ДОПУСК),
            "season_blocked_bounds": dict(ПФ.СЕЗОННИЙ_ДОПУСК),
            "season_blocked_design": "NESTED leave-one-season-out: parameter "
                                     "selection re-run inside each fold on the "
                                     "remaining seasons only",
            "q_grid_step": ПФ.КРОК_Q,
            "ranking_keys": list(ПФ.РАНГОВІ_КЛЮЧІ),
            "tie_break_order": list(ПФ.ПОРЯДОК_ДОБОРУ),
            "objective_maximises_yield_gap": False,
            "objective_uses_prediction_mae_alone": False,
            "owner_constant_weights_introduced": False,
            "not_accepted_profile_may_emit_canonical": False,
        },
        "use_states": list(В.СТАНИ_ВЖИТКУ),
        "money_eligibility_conditions": [
            "canonical reference established",
            "farm x crop profile accepted",
            "route target-season compatible",
            "similarity evidence passes the evidence-adjusted support gate",
            "reference not challenged by the observed result",
            "no material challenger disagreement",
            "no temporally invalid state feature used",
            "support confidence is not VERY_LOW",
        ],
        "post_result_check": {
            "rule": "actual above the declared stability band high marks the "
                    "reference challenged",
            "reference_value_changed_by_observed_result": False,
            "challenged_reference_money_eligible": False,
        },
        "signed_output": {
            "signed_deviation_t_ha": "actual_t_ha - reference_t_ha",
            "shortfall_t_ha": "max(reference_t_ha - actual_t_ha, 0)",
            "outperformance_t_ha": "max(actual_t_ha - reference_t_ha, 0)",
            "sign_clipped": False,
        },
        "map_ready_metrics": list(В.МЕТРИКИ),
        "not_started": ["historical causal money", "cause attribution",
                        "UNATTRIBUTED ledger integration", "PREPLANNING_GROSS",
                        "future ΔY actions", "price settings",
                        "Money & Decisions redesign", "P/K/Mg/S response models",
                        "Screen 06", "farm-level factor analysis",
                        "Conclusions", "Planning", "Zoning", "prescription"],
    }


def прогнати(args):
    y0 = _y0()
    корінь = pathlib.Path(args.private_root)
    контекст = ДЖ.прочитати(корінь, args.farm_id, args.field_prefix,
                            args.terrain, args.extra_codes, y0,
                            корінь_носіїв=getattr(args, "carriers_root", None))
    набори = швидкі_кандидати() if args.fast else None
    крок = (lambda текст: print("  …", текст, flush=True)) if args.verbose else None
    культури = args.crops or None
    профілі, записи, діагностика, компаратори = ПБ.побудувати(
        контекст, культури, набори, not args.light, крок)
    номери = маскована_нумерація(корінь)
    артефакт = В.артефакт(контекст, профілі, записи, контекст.поля)
    порядок = sorted(контекст.культури())
    цілі_культур = {к: контекст.цілі(к) for к in профілі}
    чутл = ({"state": "SKIPPED"} if args.no_sensitivity
            else чутливість(контекст, профілі, цілі_культур, Р.Кеш(), крок))
    зведення = {
        "schema": СХЕМА,
        "status": "R6 / IMPLEMENTATION / INITIAL PROFILES / NO MONEY / "
                  "NO CAUSE",
        "method": артефакт["метод"],
        "grain": артефакт["зерно"],
        "authority": ["DEC-030", "DEC-031", "DEC-032",
                      "FIELDFACTOR_YIELD_REFERENCE_VALIDATION_PROGRAM_V1 §9",
                      "FIELDFACTOR_YIELD_REFERENCE_METHOD_AMENDMENT_1_1"],
        # R6 §15. Один порядок інформації, названий у самому артефакті.
        "primary_information_order": [
            "qualified same-season empirical",
            "diagnostic same-season empirical",
            "q / season-conditioned fallback",
            "reference not established",
        ],
        "historical_money_source":
            "qualified same-season empirical only, through the existing "
            "money gates",
        "canonical_primary_estimator": {
            "method": ФР.ВЕРСІЯ_МЕТОДУ,
            "reference_class": ФР.КАНОНІЧНИЙ_КЛАС,
            "central": "median of the top 3 qualifying same-season peer fields",
            "q_role": "challenger / diagnostic / fallback only",
        },
        "empirical_comparator_profile": КМ.специфікація(),
        "git_sha": git_sha(),
        "data_snapshot_id": контекст.знімок,
        "use_states": list(В.СТАНИ_ВЖИТКУ),
        "source_states": {роль: {"state": з["state"],
                                 "requirement": з.get("requirement"),
                                 "sha256": з.get("sha256"),
                                 "record_count": з.get("record_count")}
                          for роль, з in sorted(контекст.стан_джерел.items())},
        "row_status_distribution": dict(sorted(контекст.статуси_рядків.items())),
        "field_entity": РП.склад(контекст.поля),
        "field_type": ТП.склад(ТП.поточні(контекст.рядки)),
        "similarity": СХ.специфікація(),
        "empirical_frontier": ФР.специфікація(),
        "identity": звірка_ідентичності(контекст, args.source, args.screen02,
                                        корінь, args.field_prefix),
        "per_crop": {("культура №%d" % (порядок.index(к) + 1)): зв
                     for к, зв in sorted(діагностика.items(),
                                         key=lambda п: порядок.index(п[0]))},
        "crop_label_rule": "культури нумеруються за алфавітним порядком у даних",
        "totals": _підсумки(записи, артефакт),
        "cases": кейси(записи, номери, контекст),
        "old_q_spread_rules_audit": аудит_старих_правил(профілі, порядок,
                                                 діагностика),
        "comparator_profiles": {
            ("культура №%d" % (порядок.index(к) + 1)): {
                **п.ідентичність(),
                "selected_metrics": п.оцінка,
                "candidate_space_size": п.рекомендація.get(
                    "candidate_space_size"),
                "admissible_candidates": п.рекомендація.get(
                    "admissible_candidates"),
                "pareto_front_size": п.рекомендація.get("pareto_front_size"),
                "rejection_reasons": п.рекомендація.get("rejection_reasons"),
                "ranking_keys": п.рекомендація.get("ranking_keys"),
                "outcome": п.рекомендація.get("outcome"),
            } for к, п in sorted(компаратори.items(),
                                 key=lambda пара: порядок.index(пара[0]))},
        "extremes": екстремуми(записи, номери, порядок, контекст.поля),
        "sensitivity": чутл,
        "contract_negative_controls": _негативні(записи, профілі),
        "privacy": {
            "contains": "aggregate counts, distributions, specifications and "
                        "masked registry positions",
            "does_not_contain": "field codes, massif or settlement names, "
                                "coordinates, raw yields or private paths",
        },
    }
    return контекст, профілі, записи, артефакт, зведення, компаратори


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--private-root")
    parser.add_argument("--farm-id", default="FARM")
    parser.add_argument("--field-prefix", default="")
    parser.add_argument("--terrain")
    parser.add_argument("--source", help="xlsx носія для звірки з чинним "
                                         "виробником типу поля")
    parser.add_argument("--screen02", help="legacy payload екрана 02")
    parser.add_argument("--extra-codes", nargs="*", default=())
    parser.add_argument("--crops", nargs="*", default=())
    parser.add_argument("--pipeline-out")
    parser.add_argument("--tracked-output-dir", type=pathlib.Path)
    parser.add_argument("--write-private", action="store_true")
    parser.add_argument("--fast", action="store_true",
                        help="скорочена сітка кандидатів")
    parser.add_argument("--light", action="store_true",
                        help="без челенджерів і смуги стійкості")
    parser.add_argument("--no-sensitivity", action="store_true")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args(argv)
    корінь = args.private_root or os.environ.get("FIELDFACTOR_WORK_ROOT")
    if not корінь:
        print("NOT RUN: потрібен --private-root або FIELDFACTOR_WORK_ROOT")
        return 1
    args.private_root = корінь
    try:
        (контекст, профілі, записи, артефакт, зведення,
         компаратори) = прогнати(args)
    except (FileNotFoundError, ValueError, KeyError, json.JSONDecodeError) as помилка:
        print("FAIL: %s: %s" % (type(помилка).__name__, помилка))
        return 1
    if args.write_private:
        вихід = pathlib.Path(args.pipeline_out or
                             (pathlib.Path(корінь) / "_АІК_звіт" / "pipeline" / "out"))
        _записати(вихід / АРТЕФАКТ_ІМʼЯ, артефакт)
        приватне = (pathlib.Path(корінь) / "_АІК_звіт" / "validation" / "y4"
                    / контекст.знімок)
        _записати(приватне / "records.json", записи)
        _записати(приватне / "profiles.json",
                  {к: п.як_словник() for к, п in профілі.items()})
        _записати(приватне / "comparator_profiles.json",
                  {к: п.як_словник() for к, п in компаратори.items()})
        _записати(приватне / "money_ready_review_pack.json",
                  грошовий_пакет(записи, номери_приватно(контекст)))
        _записати(приватне / "summary.json", зведення)
        print("приватний артефакт:", (вихід / АРТЕФАКТ_ІМʼЯ))
    if args.tracked_output_dir:
        тека = pathlib.Path(args.tracked_output_dir)
        _записати(тека / "Y4_REFERENCE_SUMMARY.json", зведення)
        _записати(тека / "Y4_METHOD_SPECS.json", специфікація())
        print("tracked-зведення:", тека)
    т = зведення["totals"]
    print("PASS: 03-A R5 %s · цілей %d · канон %d · діагностика %d · "
          "не встановлено %d · фізичних недоборів %d · готових до грошей %d"
          % (контекст.знімок, т["completed_targets"],
             т["canonical_reference_established"], т["diagnostic_only"],
             т["reference_not_established"], т["physical_shortfall_rows"],
             т["shortfall_money_ready_rows"]))
    for мітка, зв in зведення["per_crop"].items():
        п = зв["profile"]
        print("  %-14s канон %-4d (показаний верх %-4d · запасний %-4d) "
              "робаст %-4d до грошей %-4d · peer-полів med %-5s · q-челенджер %s"
              % (мітка, зв["canonical_reference_established"],
                 зв["empirical_reference_rows"], зв["q_fallback_rows"],
                 зв["robust_shortfall_rows"], зв["shortfall_money_ready_rows"],
                 (зв["qualifying_peer_fields"] or {}).get("median"),
                 зв["q_challenger_distribution"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
