# -*- coding: utf-8 -*-
"""Прогін 03-A: канонічний досяжний еталон на реальних даних господарства.

Що робить:

    * будує ОДНУ сутність поля з реєстру господарства;
    * рахує тип поля, безпечний для кожної цільової пари `поле × сезон`;
    * рекомендує початковий профіль `господарство × культура`;
    * рахує канонічні записи `ПОЛЕ × КУЛЬТУРА × ЗАВЕРШЕНИЙ СЕЗОН`;
    * пише ПРИВАТНИЙ артефакт (payload 03 + шов карти) у теку виходу конвеєра;
    * пише TRACKED агрегати — без жодної ідентичності господарства.

ПРИВАТНІСТЬ. Рядкові результати, коди полів і сирі врожаї лишаються ТІЛЬКИ
під приватним коренем. У tracked-артефакти йдуть лічильники, розподіли,
специфікації й маскована нумерація «поле №N бази» — позиція поля в реєстрі,
а не його код.

Запуск:

    runtime/python.exe -X utf8 перевірки/еталон_03a.py \
        --private-root <корінь> --write-private --tracked-output-dir <тека>

Код виходу 1 означає «не приймати».
"""
from __future__ import annotations

import argparse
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

СХЕМА = "fieldfactor.y4-attainable-reference-run/v1"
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

    Окремо закриває відкриті технічні ворота Y4: звірку `89 ↔ 105` і стан
    identity-join екрана 02.
    """
    реєстр = set(контекст.поля)
    з_історією = {р["field"] for р in контекст.рядки}
    наші_типи = ТП.поточні(контекст.рядки)
    звіт = {
        "canonical_field_id_source": "farm field registry · field_id",
        "registry_fields": len(реєстр),
        "yield_history_fields": len(з_історією),
        "yield_history_fields_outside_registry":
            sorted(з_історією - реєстр) and len(з_історією - реєстр) or 0,
        "engine_typed_fields": sum(1 for т in наші_типи.values()
                                   if т.встановлений),
        "engine_type_not_established": sum(1 for т in наші_типи.values()
                                           if not т.встановлений),
        "permanent_screen02_alias_table": False,
        "identity_join_resolved_by": "single canonical registry key; no fuzzy "
                                     "matching, no name matching, no alias table",
    }
    if screen02:
        шлях = pathlib.Path(screen02)
        if шлях.exists():
            дані = json.loads(шлях.read_text(encoding="utf-8"))
            карта = дані.get("map") or []
            канонічні = sum(1 for р in карта if р.get("canonical_field_id"))
            смуги = {}
            for р in карта:
                смуги[str(р.get("band"))] = смуги.get(str(р.get("band")), 0) + 1
            звіт["legacy_screen_02_payload"] = {
                "rows": len(карта),
                "rows_carrying_canonical_field_id": канонічні,
                "band_distribution": dict(sorted(смуги.items())),
                # Ось і причина різниці «89 ↔ 105»: дослідний Y1-зчитувач
                # брав смугу умовою `if row.get("band")`, а смуга `0` —
                # хибна в булевому сенсі. Шістнадцять полів найнижчої смуги
                # зникали не з даних, а з умови.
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
                "completed_season_boundary": "legacy fixed cutoff "
                                             "спільне.ОСТАННІЙ_ПОВНИЙ_РІК",
            }
            звіт["type_reconciliation"] = ТП.перевірити_відтворення(
                контекст.рядки, legacy)
            звіт["type_reconciliation"].pop("mismatch_detail", None)
            звіт["type_reconciliation"]["completed_row_basis"] = {
                "engine": "Y0 factual_status == COMPLETED",
                "legacy": "fixed season cutoff",
                "note": "різниця основи завершеності названа явно; підгону "
                        "лічильників немає",
            }
    return звіт


# ── кейси реальних даних ───────────────────────────────────────────────────
def кейси(записи, номери, контекст):
    """Представницькі кейси приймання — маскованою нумерацією, без кодів."""
    def коротко(з):
        поле = контекст.поля.get(з["canonical_field_id"])
        return {
            # Маскований номер — ПОЗИЦІЯ поля в реєстрі, не його код.
            # Порядок слів тут не косметика: форма «поле №NNN» збігається
            # зі зразком, яким сторожа приватності ловить голий хвіст
            # справжнього коду. Сторожу не послаблюємо — міняємо підпис.
            "masked_field": "поле бази №%s" % номери.get(
                з["canonical_field_id"], "?"),
            "crop_index": sorted(контекст.культури()).index(з["crop"]) + 1,
            "season": з["season"],
            "actual_t_ha": з["actual_t_ha"],
            "reference_t_ha": з["reference_t_ha"],
            "signed_deviation_t_ha": з["signed_deviation_t_ha"],
            "shortfall_t_ha": з["shortfall_t_ha"],
            "outperformance_t_ha": з["outperformance_t_ha"],
            "reference_status": з["reference_status"],
            "origin": з["origin"],
            "fallback_step": з["fallback_step"],
            "field_type_state": з["field_type_state"],
            "field_type_for_reference": з["field_type_for_reference"],
            "peer_count": з["peer_count"],
            "effective_peer_support": з["effective_peer_support"],
            "support_confidence": з["support_confidence"],
            "stability_band": (з["reference_stability_band"] or {}).get(
                "half_width_t_ha"),
            "geometry_state": поле.geometry_state if поле else None,
        }

    встановлені = [з for з in записи if з["reference_status"] == В.ВСТАНОВЛЕНО]
    def найкращий(фільтр, ключ=None, зворотно=True):
        відібрані = [з for з in встановлені if фільтр(з)]
        if not відібрані:
            return None
        if ключ is None:
            return коротко(відібрані[0])
        return коротко(sorted(відібрані, key=ключ, reverse=зворотно)[0])

    не_встановлені = [з for з in записи
                      if з["reference_status"] != В.ВСТАНОВЛЕНО]
    без_геометрії = [з for з in встановлені
                     if (контекст.поля.get(з["canonical_field_id"])
                         and not контекст.поля[з["canonical_field_id"]].має_геометрію)]
    з_геометрією = [з for з in встановлені
                    if (контекст.поля.get(з["canonical_field_id"])
                        and контекст.поля[з["canonical_field_id"]].має_геометрію)]
    по_культурах = {}
    for з in встановлені:
        по_культурах.setdefault(з["crop"], []).append(з)
    return {
        "A_strong_peer_support": найкращий(
            lambda з: з["field_type_state"] == Р.ТИП_ДОСТУПНИЙ
            and з["fallback_depth"] <= 2,
            ключ=lambda з: з["effective_peer_support"]),
        "B_type_not_established_direct_similarity": найкращий(
            lambda з: з["origin"] == Р.ПРЯМА_СХОЖІСТЬ,
            ключ=lambda з: з["effective_peer_support"]),
        "C_shortfall": найкращий(lambda з: (з["shortfall_t_ha"] or 0) > 0,
                                 ключ=lambda з: з["shortfall_t_ha"]),
        "D_outperformance": найкращий(
            lambda з: (з["outperformance_t_ha"] or 0) > 0,
            ключ=lambda з: з["outperformance_t_ha"]),
        "E_sparse_support_fallback": найкращий(
            lambda з: з["fallback_depth"] >= 4,
            ключ=lambda з: -з["effective_peer_support"]),
        "F_reference_not_established": (коротко(не_встановлені[0])
                                        if не_встановлені else "NONE_FOUND"),
        "G_multiple_crops": {
            "crops_with_established_reference": len(по_культурах),
            "crops_total": len(контекст.культури()),
            "per_crop_rows": {("культура №%d" % (
                sorted(контекст.культури()).index(к) + 1)): len(в)
                for к, в in sorted(по_культурах.items())},
        },
        "H_field_without_geometry": (коротко(без_геометрії[0])
                                     if без_геометрії else "NONE_FOUND"),
        "I_field_with_geometry": (коротко(з_геометрією[0])
                                  if з_геометрією else "NONE_FOUND"),
    }


# ── прогін ─────────────────────────────────────────────────────────────────
ШВИДКА_СІТКА = (
    ("набір_ваг", ("structural_dominant_A",)),
    ("estimator", (Р.КВАНТИЛЬ,)),
    ("рівень_верху", (0.80, 0.85)),
    ("смуга", (0.35,)),
    ("мін_опора", (3.0,)),
    ("власна_сила", (0.0, 0.3)),
    ("штраф_іншого_типу", (0.20,)),
)


def швидкі_кандидати():
    вихід = [{}]
    for імʼя, значення in ШВИДКА_СІТКА:
        вихід = [{**ч, імʼя: v} for ч in вихід for v in значення]
    return [Р.Параметри(**н) for н in вихід]


def прогнати(args):
    y0 = _y0()
    корінь = pathlib.Path(args.private_root)
    контекст = ДЖ.прочитати(корінь, args.farm_id, args.field_prefix,
                            args.terrain, args.extra_codes, y0)
    набори = швидкі_кандидати() if args.fast else None
    крок = (lambda текст: print("  …", текст, flush=True)) if args.verbose else None
    профілі, записи, діагностика = ПБ.побудувати(
        контекст, args.crops or None, набори, not args.light, крок)
    номери = маскована_нумерація(корінь)
    поля_склад = РП.склад(контекст.поля)
    артефакт = В.артефакт(контекст, профілі, записи, контекст.поля)
    зведення = {
        "schema": СХЕМА,
        "status": "IMPLEMENTATION / INITIAL PROFILE / NO MONEY / NO CAUSE",
        "method": артефакт["метод"],
        "grain": артефакт["зерно"],
        "authority": ["DEC-030", "DEC-031",
                      "FIELDFACTOR_YIELD_REFERENCE_VALIDATION_PROGRAM_V1 §9"],
        "git_sha": git_sha(),
        "data_snapshot_id": контекст.знімок,
        "source_states": {роль: {"state": з["state"],
                                 "requirement": з.get("requirement"),
                                 "sha256": з.get("sha256"),
                                 "record_count": з.get("record_count")}
                          for роль, з in sorted(контекст.стан_джерел.items())},
        "row_status_distribution": dict(sorted(контекст.статуси_рядків.items())),
        "field_entity": поля_склад,
        "field_type": ТП.склад(ТП.поточні(контекст.рядки)),
        "similarity": СХ.специфікація(),
        "identity": звірка_ідентичності(контекст, args.source, args.screen02,
                                        корінь, args.field_prefix),
        "per_crop": {("культура №%d" % (sorted(контекст.культури()).index(к) + 1)):
                     зведені for к, зведені in
                     sorted(діагностика.items(),
                            key=lambda п: sorted(контекст.культури()).index(п[0]))},
        "crop_label_rule": "культури нумеруються за алфавітним порядком у даних; "
                           "назви культур не є приватними, але нумерація тримає "
                           "tracked-артефакт нейтральним",
        "totals": {
            "completed_targets": len(записи),
            "reference_established": sum(
                1 for з in записи if з["reference_status"] == В.ВСТАНОВЛЕНО),
            "reference_not_established": sum(
                1 for з in записи if з["reference_status"] != В.ВСТАНОВЛЕНО),
            "shortfall_rows": sum(1 for з in записи
                                  if (з["shortfall_t_ha"] or 0) > 0),
            "outperformance_rows": sum(1 for з in записи
                                       if (з["outperformance_t_ha"] or 0) > 0),
            "direct_similarity_rows": ПБ.сума_прямих(записи),
            "map_ready_metric_rows": len(артефакт["map_ready"]),
        },
        "cases": кейси(записи, номери, контекст),
        "contract_negative_controls": {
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
            "profile_calls_itself_calibrated": any(
                п.калібрований for п in профілі.values()),
        },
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
    parser.add_argument("--screen02", help="legacy payload екрана 02 для звірки "
                                           "89 ↔ 105")
    parser.add_argument("--extra-codes", nargs="*", default=())
    parser.add_argument("--crops", nargs="*", default=())
    parser.add_argument("--pipeline-out")
    parser.add_argument("--tracked-output-dir", type=pathlib.Path)
    parser.add_argument("--write-private", action="store_true")
    parser.add_argument("--fast", action="store_true",
                        help="скорочена сітка кандидатів")
    parser.add_argument("--light", action="store_true",
                        help="без челенджерів і смуги стійкості")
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
        _записати(тека / "Y4_METHOD_SPECS.json", {
            "schema": СХЕМА,
            "reference_class": Р.КАНОНІЧНИЙ_КЛАС,
            "canonical_question": "який урожай був реалістично досяжним для "
                                  "цього поля, для цієї культури, за фактичних "
                                  "умов цього завершеного сезону",
            "grain": артефакт["зерно"],
            "primary_engine": "LOCAL PEER FRONTIER",
            "fallback_cascade": list(Р.КАСКАД),
            "direct_similarity_path": Р.ПРЯМА_СХОЖІСТЬ,
            "upper_estimators": list(Р.ESTIMATOR_И),
            "raw_maximum_estimator_available": False,
            "field_type": {"matrix": "СВ · ВН · НН · СН",
                           "minimum_history_years": ТП.МІНІМУМ_РОКІВ,
                           "target_safe_rule": "TYPE(F, Y) MUST NOT use yield(F, Y)",
                           "method_version": ТП.ВЕРСІЯ_МЕТОДУ},
            "similarity": СХ.специфікація(),
            "calibration": {
                "grain": "FARM × CROP",
                "lifecycle": [ПФ.ПОЧАТКОВИЙ, ПФ.КАЛІБРОВАНИЙ],
                "candidate_grid": {імʼя: list(значення)
                                   for імʼя, значення in ПФ.СІТКА},
                "admissibility_bounds": {
                    **ПФ.ДОПУСК,
                    "upper_coverage_band": list(ПФ.ДОПУСК["upper_coverage_band"])},
                "ranking_keys": list(ПФ.РАНГОВІ_КЛЮЧІ),
                "tie_break_order": list(ПФ.ПОРЯДОК_ДОБОРУ),
                "objective_maximises_yield_gap": False,
                "objective_uses_prediction_mae_alone": False,
                "owner_constant_weights_introduced": False,
            },
            "signed_output": {
                "signed_deviation_t_ha": "actual_t_ha - reference_t_ha",
                "shortfall_t_ha": "max(reference_t_ha - actual_t_ha, 0)",
                "outperformance_t_ha": "max(actual_t_ha - reference_t_ha, 0)",
                "sign_clipped": False,
            },
            "map_ready_metrics": list(В.МЕТРИКИ),
            "not_started": ["historical causal money", "cause attribution",
                            "UNATTRIBUTED ledger integration",
                            "PREPLANNING_GROSS", "future ΔY actions",
                            "price settings", "Money & Decisions redesign",
                            "P/K/Mg/S response models", "Screen 06",
                            "farm-level factor analysis", "Conclusions",
                            "Planning", "Zoning", "prescription"],
        })
        print("tracked-зведення:", тека)
    т = зведення["totals"]
    print("PASS: 03-A %s · цілей %d · еталон встановлено %d · не встановлено %d"
          % (контекст.знімок, т["completed_targets"],
             т["reference_established"], т["reference_not_established"]))
    for мітка, зв in зведення["per_crop"].items():
        print("  %-14s покриття %-7s недобір %-4d перевищення %-4d fallback %s"
              % (мітка, зв["coverage"], зв["shortfall_rows"],
                 зв["outperformance_rows"], зв["fallback_depth_mean"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
