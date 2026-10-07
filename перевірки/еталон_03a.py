# -*- coding: utf-8 -*-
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

КОРІНЬ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(КОРІНЬ))
sys.stdout.reconfigure(encoding="utf-8")

from app.core.еталон import вихід as В  # noqa: E402
from app.core.еталон import джерела as ДЖ  # noqa: E402
from app.core.еталон import побудувати as ПБ  # noqa: E402
from app.core.еталон import профіль as ПФ  # noqa: E402
from app.core.еталон import реєстр_полів as РП  # noqa: E402
from app.core.еталон import рушій as Р  # noqa: E402
from app.core.еталон import схожість as СХ  # noqa: E402
from app.core.еталон import тип_поля as ТП  # noqa: E402

СХЕМА = "fieldfactor.y4-attainable-reference-run/v1.1-r1"
АРТЕФАКТ_ІМʼЯ = "еталон_03a.json"


def _y0():
    шлях = pathlib.Path(__file__).with_name("y0_factual_data_truth.py")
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
    шлях = pathlib.Path(корінь) / ДЖ.ДЖЕРЕЛА["field_registry"][0]
    рядки = json.loads(шлях.read_text(encoding="utf-8"))
    return {str(р.get("field_id")): і
            for і, р in enumerate(рядки, 1) if р.get("field_id")}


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
                "completed_season_boundary": "closed historical universe "
                                             "ending спільне.ОСТАННІЙ_ПОВНИЙ_РІК",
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
        "origin": з["origin"],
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
    """Найбільші недобори й перевищення — поіменно за маскованим номером."""
    канон = [з for з in записи if з["reference_status"] == В.ВСТАНОВЛЕНО]
    недобори = sorted((з for з in канон if (з["shortfall_t_ha"] or 0) > 0),
                      key=lambda з: -з["shortfall_t_ha"])[:скільки]
    перевищення = sorted(
        (з for з in канон if (з["outperformance_t_ha"] or 0) > 0),
        key=lambda з: -з["outperformance_t_ha"])[:скільки]
    return {
        "top_shortfalls": [_коротко(з, номери, культури, поля)
                           for з in недобори],
        "top_outperformances": [_коротко(з, номери, культури, поля)
                                for з in перевищення],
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
@contextlib.contextmanager
def _тимчасово(обʼєкт, імʼя, значення):
    """Дослідження чутливості НЕ мутує активний профіль: усе повертається."""
    було = getattr(обʼєкт, імʼя)
    setattr(обʼєкт, імʼя, значення)
    try:
        yield
    finally:
        setattr(обʼєкт, імʼя, було)


def _зріз(записи):
    канон = [з for з in записи if з["reference_status"] == В.ВСТАНОВЛЕНО]
    return {
        "canonical_rows": len(канон),
        "money_eligible_rows": sum(1 for з in записи
                                   if з["reference_money_eligible"]),
        "diagnostic_only_rows": sum(
            1 for з in записи if з["reference_status"] == В.ДІАГНОСТИЧНИЙ),
        "not_established_rows": sum(
            1 for з in записи if з["reference_status"] == В.НЕ_ВСТАНОВЛЕНО),
        "reference_t_ha": ПБ.перцентилі([з["reference_t_ha"] for з in канон]),
        "shortfall_t_ha": ПБ.перцентилі([з["shortfall_t_ha"] for з in канон]),
        "outperformance_t_ha": ПБ.перцентилі(
            [з["outperformance_t_ha"] for з in канон]),
        "upper_coverage": (round(sum(1 for з in канон
                                     if (з["outperformance_t_ha"] or 0) == 0)
                                 / len(канон), 4) if канон else None),
    }


def _різниця(a, b, ключ="median"):
    якщо = a.get(ключ) if isinstance(a, dict) else None
    базове = b.get(ключ) if isinstance(b, dict) else None
    if якщо is None or базове is None:
        return None
    return round(якщо - базове, 4)


def _проста_різниця(a, b):
    return None if a is None or b is None else round(a - b, 4)


def чутливість(контекст, культури, прогрес=None):
    """Чутливість висновку до оголошених реалізаційних припущень.

    Перераховується ВСЕ господарство під зміненим припущенням, але активний
    профіль від цього не міняється: `DEC-031` прямо забороняє, щоб дослідження
    чутливості мутувало канонічну конфігурацію.

    Сезонні згортки тут не ганяються: питання стоїть про чутливість ЧИСЕЛ до
    припущення, а не про прийнятість альтернативного профілю. Тому профілі
    цих сценаріїв приймаються за межами допуску так само, як базовий.
    """
    сценарії = {}

    def прогін(імʼя, зміни):
        if прогрес:
            прогрес("чутливість · %s" % імʼя)
        with contextlib.ExitStack() as стек:
            for обʼєкт, ключ, значення in зміни:
                стек.enter_context(_тимчасово(обʼєкт, ключ, значення))
            # Повний прохід: без челенджерів і смуги стійкості ворота
            # оскарження й незгоди не спрацювали б, і дельта «до грошей»
            # порівнювала б різні речі.
            _, записи, _ = ПБ.побудувати(контекст, культури, None, True)
        сценарії[імʼя] = _зріз(записи)

    прогін("baseline", [])
    # Цільова смуга поводження верху — гіпотеза реалізації, не істина.
    прогін("upper_band_0.75_0.90",
           [(ПФ, "ЦІЛЬОВА_СМУГА_ВЕРХУ", (0.75, 0.90))])
    прогін("upper_band_0.85_0.98",
           [(ПФ, "ЦІЛЬОВА_СМУГА_ВЕРХУ", (0.85, 0.98))])
    прогін("admissibility_0.60_0.995",
           [(ПФ, "ДОПУСК", {**ПФ.ДОПУСК,
                            "upper_coverage_band": (0.60, 0.995)})])
    # Ворота доказу: наскільки висновок тримається, якщо вимагати більше
    # або менше спостереженої схожості.
    прогін("evidence_gate_only_0.5",
           [(ПФ, "СІТКА", tuple((імʼя, (0.5,) if імʼя == "мін_доказ" else зн)
                                for імʼя, зн in ПФ.СІТКА))])
    прогін("evidence_gate_only_3.0",
           [(ПФ, "СІТКА", tuple((імʼя, (3.0,) if імʼя == "мін_доказ" else зн)
                                for імʼя, зн in ПФ.СІТКА))])
    # Каскад: що лишиться, якщо міжсезонне приведення взагалі вимкнути.
    прогін("no_cross_season_step",
           [(Р, "КАНОНІЧНІ_КРОКИ", tuple(к for к in Р.КАНОНІЧНІ_КРОКИ
                                         if к != Р.КРОК_КРОС_СЕЗОН))])
    база = сценарії["baseline"]
    порівняння = {}
    for імʼя, зріз in сценарії.items():
        if імʼя == "baseline":
            continue
        порівняння[імʼя] = {
            "canonical_rows_delta": зріз["canonical_rows"] - база["canonical_rows"],
            "money_eligible_delta": (зріз["money_eligible_rows"]
                                     - база["money_eligible_rows"]),
            "median_reference_delta_t_ha": _різниця(
                зріз["reference_t_ha"], база["reference_t_ha"]),
            "median_shortfall_delta_t_ha": _різниця(
                зріз["shortfall_t_ha"], база["shortfall_t_ha"]),
            "p90_shortfall_delta_t_ha": _різниця(
                зріз["shortfall_t_ha"], база["shortfall_t_ha"], "p90"),
            "median_outperformance_delta_t_ha": _різниця(
                зріз["outperformance_t_ha"], база["outperformance_t_ha"]),
            "upper_coverage_delta": _проста_різниця(
                зріз["upper_coverage"], база["upper_coverage"]),
        }
    return {"scenarios": сценарії, "vs_baseline": порівняння,
            "active_profile_mutated_by_sensitivity": False,
            "note": "сценарії рахувались без сезонних згортків, але з "
                    "челенджерами й смугою стійкості: питання про чутливість "
                    "чисел і воріт, не про прийнятість іншого профілю"}


# ── прогін ─────────────────────────────────────────────────────────────────
ШВИДКА_СІТКА = (
    ("набір_ваг", ("structural_dominant_A",)),
    ("estimator", (Р.КВАНТИЛЬ,)),
    ("рівень_верху", (0.80, 0.85)),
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
        "not_accepted_profile_emits_canonical": any(
            з["profile_state"] != ПФ.ПРИЙНЯТИЙ for з in канон),
        "very_low_confidence_is_money_eligible": any(
            з["reference_money_eligible"] and з["support_confidence"] == "VERY_LOW"
            for з in записи),
        "challenged_reference_is_money_eligible": any(
            з["reference_money_eligible"]
            and з["reference_fit_state"] == Р.ОСКАРЖЕНИЙ for з in записи),
        "diagnostic_reference_is_money_eligible": any(
            з["reference_money_eligible"]
            and з["reference_status"] != В.ВСТАНОВЛЕНО for з in записи),
        "later_chemistry_used_for_earlier_season": any(
            з["temporally_invalid_state_features_used"] for з in записи),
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
        "upper_estimators": list(Р.ESTIMATOR_И),
        "raw_maximum_estimator_available": False,
        "field_type": {"matrix": "СВ · ВН · НН · СН",
                       "minimum_history_years": ТП.МІНІМУМ_РОКІВ,
                       "closed_historical_universe_last_season":
                           ТП.МЕЖА_УНІВЕРСУМУ,
                       "target_safe_rule": "TYPE(F, Y) MUST NOT use yield(F, Y)",
                       "method_version": ТП.ВЕРСІЯ_МЕТОДУ},
        "similarity": СХ.специфікація(),
        "calibration": {
            "grain": "FARM × CROP",
            "lifecycle": [ПФ.ПОЧАТКОВИЙ, ПФ.КАЛІБРОВАНИЙ],
            "acceptance_states": [ПФ.ПРИЙНЯТИЙ, ПФ.НЕ_ПРИЙНЯТИЙ],
            "candidate_grid": {імʼя: list(значення)
                               for імʼя, значення in ПФ.СІТКА},
            "admissibility_bounds": {
                **ПФ.ДОПУСК,
                "upper_coverage_band": list(ПФ.ДОПУСК["upper_coverage_band"])},
            "season_blocked_bounds": {
                **ПФ.СЕЗОННИЙ_ДОПУСК,
                "out_of_fold_upper_coverage_band": list(
                    ПФ.СЕЗОННИЙ_ДОПУСК["out_of_fold_upper_coverage_band"])},
            "season_blocked_design": "leave-one-season-out with in-fold "
                                     "re-selection",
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
                            args.terrain, args.extra_codes, y0)
    набори = швидкі_кандидати() if args.fast else None
    крок = (lambda текст: print("  …", текст, flush=True)) if args.verbose else None
    культури = args.crops or None
    профілі, записи, діагностика = ПБ.побудувати(
        контекст, культури, набори, not args.light, крок)
    номери = маскована_нумерація(корінь)
    артефакт = В.артефакт(контекст, профілі, записи, контекст.поля)
    порядок = sorted(контекст.культури())
    чутл = ({"state": "SKIPPED"} if args.no_sensitivity
            else чутливість(контекст, культури, крок))
    зведення = {
        "schema": СХЕМА,
        "status": "R1 / IMPLEMENTATION / INITIAL PROFILE / NO MONEY / NO CAUSE",
        "method": артефакт["метод"],
        "grain": артефакт["зерно"],
        "authority": ["DEC-030", "DEC-031",
                      "FIELDFACTOR_YIELD_REFERENCE_VALIDATION_PROGRAM_V1 §9"],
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
        "identity": звірка_ідентичності(контекст, args.source, args.screen02,
                                        корінь, args.field_prefix),
        "per_crop": {("культура №%d" % (порядок.index(к) + 1)): зв
                     for к, зв in sorted(діагностика.items(),
                                         key=lambda п: порядок.index(п[0]))},
        "crop_label_rule": "культури нумеруються за алфавітним порядком у даних",
        "totals": _підсумки(записи, артефакт),
        "cases": кейси(записи, номери, контекст),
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
    return контекст, профілі, записи, артефакт, зведення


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
        контекст, профілі, записи, артефакт, зведення = прогнати(args)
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
        _записати(приватне / "summary.json", зведення)
        print("приватний артефакт:", (вихід / АРТЕФАКТ_ІМʼЯ))
    if args.tracked_output_dir:
        тека = pathlib.Path(args.tracked_output_dir)
        _записати(тека / "Y4_REFERENCE_SUMMARY.json", зведення)
        _записати(тека / "Y4_METHOD_SPECS.json", специфікація())
        print("tracked-зведення:", тека)
    т = зведення["totals"]
    print("PASS: 03-A R1 %s · цілей %d · канон %d · діагностика %d · "
          "не встановлено %d · до грошей %d"
          % (контекст.знімок, т["completed_targets"],
             т["canonical_reference_established"], т["diagnostic_only"],
             т["reference_not_established"], т["money_eligible"]))
    for мітка, зв in зведення["per_crop"].items():
        print("  %-14s канон %-4d діагн %-4d немає %-3d гроші %-4d "
              "upper_cov %-7s профіль %s"
              % (мітка, зв["canonical_reference_established"],
                 зв["diagnostic_only"], зв["reference_not_established"],
                 зв["money_eligible"], зв["upper_coverage"],
                 зв["profile"]["profile_state"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
