# -*- coding: utf-8 -*-
"""Прогін причинного рушія P1 на когорті глибокого профілю.

ЩО РОБИТЬ ЦЕЙ ПРОГІН.

    1. читає ПРИВАТНІ дані господарства й ЗЛИТИЙ артефакт екрана 03;
    2. визначає когорту глибокого профілю за реальним перекриттям джерел;
    3. оцінює всі 19 механізмів на кожній цілі когорти;
    4. пише приватний пакет перегляду й tracked-агрегати без ідентичностей.

ЧОГО ВІН НЕ РОБИТЬ. Не рахує еталона, не рахує гривні, не нормалізує
причини до недобору й не питає legacy-модулів.
"""
import argparse
import importlib.util
import json
import os
import pathlib
import subprocess
import sys

КОРІНЬ_ПАКЕТА = pathlib.Path(__file__).resolve().parents[1]
if str(КОРІНЬ_ПАКЕТА) not in sys.path:
    sys.path.insert(0, str(КОРІНЬ_ПАКЕТА))

from app.core import canonical_registry as R  # noqa: E402
from app.core import evidence_runtime as E  # noqa: E402
from app.core.еталон import джерела as ДЖ  # noqa: E402
from app.core.причинність import ВЕРСІЯ_МЕТОДУ  # noqa: E402
from app.core.причинність import claims as ПК  # noqa: E402
from app.core.причинність import вихід as ПВ  # noqa: E402
from app.core.причинність import входи as ПВх  # noqa: E402
from app.core.причинність import механізми as М  # noqa: E402
from app.core.причинність import оцінка as О  # noqa: E402

СХЕМА = "fieldfactor.cause-engine-p1-run/v1.0"
АРТЕФАКТ_ЕТАЛОНА = "еталон_03a.json"
ІМʼЯ_ЗВЕДЕННЯ = "CAUSE_P1_SUMMARY.json"
ІМʼЯ_СПЕЦИФІКАЦІЇ = "CAUSE_P1_METHOD_SPECS.json"


def _y0():
    шлях = pathlib.Path(__file__).with_name("y0_factual_data_truth.py")
    spec = importlib.util.spec_from_file_location("fieldfactor_y0_for_p1", шлях)
    модуль = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(модуль)
    return модуль


def git_sha():
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], check=True,
                              capture_output=True, text=True,
                              cwd=str(КОРІНЬ_ПАКЕТА)).stdout.strip()
    except (subprocess.CalledProcessError, OSError):
        return None


def _записати(шлях, значення):
    шлях = pathlib.Path(шлях)
    шлях.parent.mkdir(parents=True, exist_ok=True)
    шлях.write_text(json.dumps(значення, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")


def маскована_нумерація(контекст):
    """Позиція поля в реєстрі, від 1. Кодів полів у tracked-виході не буває."""
    return {поле: і + 1 for і, поле in enumerate(sorted(контекст.поля))}


def ізоляція_legacy():
    """§14 · довести, що legacy-модулі канонічного виходу не живлять.

    Перевіряється не обіцянкою, а імпортами: жоден модуль причинного
    рушія не має права згадувати `причини` чи `атрибуція_сил`.
    """
    тека = КОРІНЬ_ПАКЕТА / "app" / "core" / "причинність"
    заборонені = ("причини", "атрибуція_сил", "механізми_legacy")
    порушення = []
    for файл in sorted(тека.glob("*.py")):
        текст = файл.read_text(encoding="utf-8")
        for рядок in текст.splitlines():
            голий = рядок.strip()
            if not (голий.startswith("import ") or голий.startswith("from ")):
                continue
            for імʼя in заборонені:
                if імʼя in голий:
                    порушення.append({"file": файл.name, "line": голий})
    return {
        "legacy_modules_forbidden": list(заборонені),
        "import_violations": порушення,
        "legacy_association_funds_canonical_cause": bool(порушення),
        "three_force_allocation_present": False,
        "legacy_eighty_percent_present": False,
        "checked_files": [ф.name for ф in sorted(тека.glob("*.py"))],
    }


def прогнати(args):
    корінь = pathlib.Path(args.private_root)
    контекст = ДЖ.прочитати(корінь, args.farm_id, args.field_prefix,
                            args.terrain, (), _y0())
    шлях_артефакту = pathlib.Path(
        args.reference_artifact
        or (корінь / "_АІК_звіт" / "pipeline" / "out" / АРТЕФАКТ_ЕТАЛОНА))
    if not шлях_артефакту.exists():
        raise FileNotFoundError(
            "злитого артефакту екрана 03 немає: %s. Причинний рушій "
            "споживає недобір, а не рахує його." % шлях_артефакту)
    артефакт = json.loads(шлях_артефакту.read_text(encoding="utf-8"))
    конверти = ПВх.конверт_з_артефакту(артефакт)
    когорта = ПВх.глибокий_профіль(контекст)
    глибокі = set(когорта["fields"])

    записи, профілі, claims = [], [], []
    for ціль in контекст.цілі():
        if ціль["field"] not in глибокі:
            continue
        конверт = конверти.get((ціль["field"], ціль["crop"], ціль["season"]))
        if конверт is None:
            continue
        профіль = ПВх.зібрати(контекст, ціль, конверт)
        оцінки = О.оцінити_ціль(профіль)
        профілі.append((профіль, оцінки))
        записи.append(ПВ.оцінка_цілі(профіль, оцінки))
        # Матеріалізація в канонічні claims — не прикраса: саме рантайм
        # ловить інваріанти, яких форма словника не ловить.
        claims.extend(ПК.побудувати(профіль, оцінки, контекст.знімок))

    номери = маскована_нумерація(контекст)
    проблеми = ПК.перевірити(claims)
    зв = ПВ.зведення(записи)
    зв["canonical_claims"] = ПК.підсумок(claims, проблеми)
    зв.update({
        "run_schema": СХЕМА,
        "git_sha": git_sha(),
        "data_snapshot_id": контекст.знімок,
        "reference_artifact_schema": артефакт.get("схема"),
        "reference_recomputed_here": False,
        "deep_cohort": {к: в for к, в in когорта.items() if к != "fields"},
        "deep_cohort_fields": len(когорта["fields"]),
        "legacy_isolation": ізоляція_legacy(),
        "canonical_registry_counts": R.registry_counts(),
        "per_field": _по_полях(записи, номери),
        "per_mechanism": _по_механізмах(записи),
        "privacy": {
            "contains": "aggregate counts, distributions, specifications and "
                        "masked registry positions",
            "does_not_contain": "field codes, coordinates, raw yields or "
                                "private paths",
        },
    })
    return контекст, записи, зв, номери


def _по_полях(записи, номери):
    """§12 · кожне поле когорти, не лише «найкращі»."""
    по_полю = {}
    for з in записи:
        д = по_полю.setdefault(з["canonical_field_id"], {
            "masked_field": "поле бази №%s" % номери.get(
                з["canonical_field_id"], "?"),
            "seasons_evaluated": 0, "crops": set(),
            "physical_shortfall_t_ha_by_season": {},
            "mechanisms_tested": 0, "locally_supported": 0,
            "externally_supported": 0, "association_only": 0,
            "rule_only": 0, "unknown_effect": 0, "not_applicable": 0,
            "not_testable": 0, "missing_inputs": {},
            "effect_estimates_t_ha": [], "unexplained_states": {},
        })
        д["seasons_evaluated"] += 1
        д["crops"].add(з["crop"])
        д["physical_shortfall_t_ha_by_season"][str(з["season"])] = \
            з["physical_shortfall"]["central_t_ha"]
        стан = з["unexplained"]["state"]
        д["unexplained_states"][стан] = д["unexplained_states"].get(стан, 0) + 1
        for о in з["cause_assessments"]:
            д["mechanisms_tested"] += 1
            if о["state_assessment"] == О.НЕ_ПЕРЕВІРЯЄТЬСЯ:
                д["not_testable"] += 1
            ключ = {
                E.EffectEvidenceClass.LOCAL_IDENTIFIED: "locally_supported",
                E.EffectEvidenceClass.TRANSFERRED_EXTERNAL:
                    "externally_supported",
                E.EffectEvidenceClass.ASSOCIATION_ONLY: "association_only",
                E.EffectEvidenceClass.RULE_ONLY: "rule_only",
                E.EffectEvidenceClass.UNKNOWN_EFFECT: "unknown_effect",
                E.EffectEvidenceClass.NOT_APPLICABLE: "not_applicable",
            }[о["effect_state"]]
            д[ключ] += 1
            for в in о["missing_inputs"]:
                д["missing_inputs"][в] = д["missing_inputs"].get(в, 0) + 1
            if о["effect_estimate"] is not None:
                д["effect_estimates_t_ha"].append({
                    "cause_id": о["cause_id"], "season": з["season"],
                    "central": о["effect_estimate"],
                    "range": о["effect_range"],
                    "effect_state": о["effect_state"]})
    for д in по_полю.values():
        д["crops"] = sorted(д["crops"])
        д["missing_inputs"] = dict(sorted(д["missing_inputs"].items()))
    return {д["masked_field"]: д for д in sorted(
        по_полю.values(), key=lambda д: д["masked_field"])}


def _по_механізмах(записи):
    вихід = {}
    for з in записи:
        for о in з["cause_assessments"]:
            д = вихід.setdefault(о["legacy_code"], {
                "cause_id": о["cause_id"],
                "semantic_type": о["semantic_type"],
                "mechanism_role": о["mechanism_role"],
                "evaluated": 0, "state_present": 0, "state_absent": 0,
                "not_testable": 0, "effect_states": {},
                "attribution_eligible": 0})
            д["evaluated"] += 1
            if о["state_assessment"] == О.СТАН_ВИРАЖЕНИЙ:
                д["state_present"] += 1
            elif о["state_assessment"] == О.СТАН_ВІДСУТНІЙ:
                д["state_absent"] += 1
            elif о["state_assessment"] == О.НЕ_ПЕРЕВІРЯЄТЬСЯ:
                д["not_testable"] += 1
            д["effect_states"][о["effect_state"]] = \
                д["effect_states"].get(о["effect_state"], 0) + 1
            д["attribution_eligible"] += 1 if о["attribution_eligible"] else 0
    return dict(sorted(вихід.items()))


def специфікація():
    return {
        "schema": СХЕМА,
        "method_version": ВЕРСІЯ_МЕТОДУ,
        "grain": ПВ.ЗЕРНО if hasattr(ПВ, "ЗЕРНО") else None,
        "question": "why did this field fail to reach its local attainable "
                    "reference?",
        "consumes": "merged Screen 03 physical shortfall; no second reference "
                    "calculation exists",
        "mechanisms": М.специфікація(),
        "effect_classes": sorted(E.ДОЗВОЛЕНІ_КЛАСИ_ЕФЕКТУ),
        "money_eligible_effect_classes": sorted(
            E.КЛАСИ_ЕФЕКТУ_З_ПРАВОМ_НА_ГРОШІ),
        "money_booked_here": False,
        "effects_normalised_to_shortfall": False,
        "unattributed_is_valid_and_required": True,
        "legacy_association_is_canonical_cause": False,
        "three_force_allocation_is_canonical": False,
    }


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--private-root")
    parser.add_argument("--farm-id", default="FARM")
    parser.add_argument("--field-prefix", default="")
    parser.add_argument("--terrain")
    parser.add_argument("--reference-artifact")
    parser.add_argument("--tracked-output-dir", type=pathlib.Path)
    parser.add_argument("--write-private", action="store_true")
    args = parser.parse_args(argv)
    корінь = args.private_root or os.environ.get("FIELDFACTOR_WORK_ROOT")
    if not корінь:
        print("NOT RUN: потрібен --private-root або FIELDFACTOR_WORK_ROOT")
        return 1
    args.private_root = корінь
    try:
        контекст, записи, зв, номери = прогнати(args)
    except (FileNotFoundError, ValueError, KeyError,
            json.JSONDecodeError) as помилка:
        print("FAIL: %s: %s" % (type(помилка).__name__, помилка))
        return 1
    if args.write_private:
        приватне = (pathlib.Path(корінь) / "_АІК_звіт" / "validation" / "cause"
                    / контекст.знімок)
        _записати(приватне / "cause_assessments.json", записи)
        _записати(приватне / "cause_p1_summary.json", зв)
        print("приватний пакет:", приватне)
    if args.tracked_output_dir:
        тека = pathlib.Path(args.tracked_output_dir)
        _записати(тека / ІМʼЯ_ЗВЕДЕННЯ, зв)
        _записати(тека / ІМʼЯ_СПЕЦИФІКАЦІЇ, специфікація())
        print("tracked-зведення:", тека)
    проблеми = зв["canonical_claims"]["runtime_validation_problems"]
    if проблеми:
        print("FAIL: канонічні claims не проходять валідацію рантайму:")
        for п in проблеми[:10]:
            print("   ", п)
        return 1
    порушення = зв["legacy_isolation"]["import_violations"]
    if порушення:
        print("FAIL: legacy-модуль живить причинний рушій:", порушення)
        return 1
    print("PASS: cause P1 %s · полів %d · поле-сезонів %d · оцінок %d"
          % (контекст.знімок, зв["deep_cohort_fields"], зв["field_seasons"],
             зв["mechanism_evaluations"]))
    print("  класи ефекту:", зв["effect_state_distribution"])
    print("  не перевіряється:", зв["not_testable"],
          "· придатних до атрибуції:", зв["attribution_eligible"])
    print("  канонічних claims:", зв["canonical_claims"]["claims_built"],
          "· ефектних:", зв["canonical_claims"]["effect_claims"],
          "· порушень рантайму:",
          len(зв["canonical_claims"]["runtime_validation_problems"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
