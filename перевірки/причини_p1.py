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
import hashlib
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
from app.core import водний_баланс as ВБ  # noqa: E402
from app.core import evidence_runtime as E  # noqa: E402
from app.core.еталон import джерела as ДЖ  # noqa: E402
from app.core.причинність import ВЕРСІЯ_МЕТОДУ  # noqa: E402
from app.core.причинність import claims as ПК  # noqa: E402
from app.core.причинність import вихід as ПВ  # noqa: E402
from app.core.причинність import входи as ПВх  # noqa: E402
from app.core.причинність import механізми as М  # noqa: E402
from app.core.причинність import оцінка as О  # noqa: E402

СХЕМА = "fieldfactor.cause-engine-p1-run/v1.1"
АРТЕФАКТ_ЕТАЛОНА = "еталон_03a.json"
# Добовий ряд — ДОВГИЙ, той самий, яким стоїть метод А. Короткий
# `weather_daily.json` тут не читається навмисно: маршрут §2.1 забороняє
# другого читача погоди, і критична фаза мусить стояти на тому ж ряді,
# на якому стоїть водний баланс продукту.
ДОБОВИЙ_РЯД = "weather_daily_long.json"
ЗВЕДЕНИЙ_ҒРУНТ = "soil_field.json"
# Колонки протоколу, яких канонічні ознаки поля не несуть: шарові
# еталона вони не потрібні, а авторитет `soil_response` веде кислий бік
# саме ними. Читаються, не перераховуються.
ДОДАТКОВІ_КОЛОНКИ = ("H_percent", "pH_H2O", "pH_буф")
ІМʼЯ_ЗВЕДЕННЯ = "CAUSE_P1_SUMMARY.json"
ІМʼЯ_СПЕЦИФІКАЦІЇ = "CAUSE_P1_METHOD_SPECS.json"
ІМʼЯ_КОНТРОЛІВ = "CAUSE_P1_R1_CONTROL_CASES.json"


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
    """Позиція поля в реєстрі (`fields_all.json`), від 1 — одна функція `маска_поля` (Д.6).
    Кодів полів у tracked-виході не буває."""
    from app.core import маска_поля

    return маска_поля.номери(контекст.поля)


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


def _згорток(корінь, контекст, args):
    """Приватні добові дані й додаткові колонки протоколу — одним згортком.

    Метод про розташування даних нічого не припускає: шлях знає прогін.
    Згорток повертається ЗАВЖДИ; коли добового ряду немає, він порожній, і
    критична фаза тоді не рахується — механізми лишаються НЕ
    ПЕРЕВІРЯЮТЬСЯ, а не міряють сезон замість фази.
    """
    база = корінь / "_АІК_база" / "проміжне"
    шлях_ряду = pathlib.Path(args.daily_weather or (база / ДОБОВИЙ_РЯД))
    ряди, межі, sha = {}, {}, None
    if шлях_ряду.exists():
        сирі = шлях_ряду.read_bytes()
        sha = hashlib.sha256(сирі).hexdigest()
        ряди, межі = ВБ.добові_довгі(шлях_ряду)
    шлях_ґрунту = база / ЗВЕДЕНИЙ_ҒРУНТ
    хімія, хімія_sha = {}, None
    if шлях_ґрунту.exists():
        сирі = шлях_ґрунту.read_bytes()
        хімія_sha = hashlib.sha256(сирі).hexdigest()
        for рядок in json.loads(сирі.decode("utf-8")):
            ключ = (рядок or {}).get("field_id")
            if not ключ:
                continue
            хімія[ключ] = {к: рядок.get(к) for к in ДОДАТКОВІ_КОЛОНКИ}
    return ПВх.Згорток(
        ряди=ряди, параметри=ВБ.параметри(),
        медіана=ПВх.медіана_ґрунту(контекст),
        джерело=шлях_ряду.name if шлях_ряду.exists() else None,
        sha256=sha, межі=межі, хімія=хімія,
        хімія_джерело=шлях_ґрунту.name if шлях_ґрунту.exists() else None,
        хімія_sha256=хімія_sha)


def прогнати(args):
    корінь = pathlib.Path(args.private_root)
    контекст = ДЖ.прочитати(корінь, args.farm_id, args.field_prefix,
                            args.terrain, (), _y0())
    добові = _згорток(корінь, контекст, args)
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
        профіль = ПВх.зібрати(контекст, ціль, конверт, добові)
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
        "daily_weather_seam": добові.як_словник(),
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


# ── §15 · КОНТРОЛЬНІ ВИПАДКИ НА СПРАВЖНІЙ КОГОРТІ ──────────────────────────
# Не «найкращі» рядки, а по одному на кожну межу, яку R1 ремонтував. Коли
# межі на цій когорті немає, це сказано словом і названо, який синтетичний
# тест її стереже: порожнє місце в переліку виглядало б як «перевірено».

def _за(запис, код):
    return next(о for о in запис["cause_assessments"] if о["legacy_code"] == код)


def _витяг(запис, коди, показники=()):
    """Один рядок контролю. Кодів полів тут не буває — лише маска."""
    вихід = {"masked_field": запис.get("_masked"),
             "crop": запис["crop"], "season": запис["season"],
             "physical_shortfall_t_ha": запис["physical_shortfall"][
                 "central_t_ha"],
             "reference_t_ha": запис["physical_shortfall"]["reference_t_ha"],
             "actual_t_ha": запис["physical_shortfall"]["actual_t_ha"],
             "unexplained_state": запис["unexplained"]["state"],
             "mechanisms": []}
    for код in коди:
        о = _за(запис, код)
        п = о["observed_indicators"] or {}
        вихід["mechanisms"].append({
            "legacy_code": код, "cause_id": о["cause_id"],
            "state_assessment": о["state_assessment"],
            "effect_estimate_t_ha": о["effect_estimate"],
            "effect_state": о["effect_state"],
            "effect_refusal_reason": о["effect_refusal_reason"],
            "attribution_eligible": о["attribution_eligible"],
            "not_eligible_reason": о["not_eligible_reason"],
            "indicators": {к: п[к] for к in показники if к in п},
            "thresholds": [
                {ключ: т[ключ] for ключ in ("threshold_key", "value",
                                            "authored_by", "approval_state",
                                            "authority_id")}
                for т in (о["detection_thresholds"] or ())],
        })
    return вихід


def контрольні_випадки(записи, номери):
    """§15 · A–K на реальних поле-роках когорти, з масками замість кодів."""
    for з in записи:
        з["_masked"] = "поле бази №%s" % номери.get(з["canonical_field_id"], "?")

    def перший(умова):
        return next((з for з in записи if умова(з)), None)

    def найбільший(умова, ключ):
        відібрані = [з for з in записи if умова(з)]
        return max(відібрані, key=ключ) if відібрані else None

    випадки = {}

    A = найбільший(lambda з: _за(з, "П3")["attribution_eligible"],
                   lambda з: _за(з, "П3")["effect_estimate"])
    випадки["A_water_deficit_with_real_critical_phase_evidence"] = {
        "question": "water deficit with REAL critical-phase evidence",
        "case": _витяг(A, ("П3",), (
            "critical_phase_start", "critical_phase_end",
            "critical_phase_days", "critical_phase_share_of_season",
            "indicator.crop_water_supply_ratio", "whole_season_eta_etc",
            "critical_phase_precipitation_mm", "critical_phase_demand_mm",
            "phase_evidence",
            "overlaps_same_season_empirical_reference")) if A else None}

    кандидати = []
    for з in записи:
        п = _за(з, "П3")["observed_indicators"] or {}
        ф, с = (п.get("indicator.crop_water_supply_ratio"),
                п.get("whole_season_eta_etc"))
        if ф is None or с is None or с >= ф:
            continue
        if _за(з, "П3")["state_assessment"] != О.СТАН_ВИРАЖЕНИЙ:
            кандидати.append((ф - с, з))
    B = max(кандидати, key=lambda п: п[0])[1] if кандидати else None
    без_фази = [з for з in записи
                if _за(з, "П3")["state_assessment"] == О.НЕ_ПЕРЕВІРЯЄТЬСЯ]
    випадки["B_whole_season_drought_without_critical_phase_claim"] = {
        "question": "whole-season deficit but the critical phase was wetter: "
                    "П3 must NOT overclaim",
        "case": _витяг(B, ("П3",), (
            "indicator.crop_water_supply_ratio", "whole_season_eta_etc",
            "critical_phase_days")) if B else None,
        "field_seasons_without_a_usable_phase_window": len(без_фази),
        "those_rows_are_not_testable_not_absent": [
            {"masked_field": з["_masked"], "crop": з["crop"],
             "season": з["season"],
             "state_assessment": _за(з, "П3")["state_assessment"],
             "missing_inputs": _за(з, "П3")["missing_inputs"]}
            for з in без_фази]}

    C = перший(lambda з: (
        _за(з, "Г1")["state_assessment"] == О.СТАН_ВИРАЖЕНИЙ
        and not (_за(з, "Г1")["observed_indicators"] or {}).get(
            "measured_before_target_season")))
    випадки["C_acidity_from_a_later_protocol_stays_context"] = {
        "question": "measured acidity from a later soil protocol: state and "
                    "context visible, historical measurement not faked",
        "case": _витяг(C, ("Г1",), (
            "acidity_measure_used", "exchangeable_acidity_percent_of_cec",
            "acid_side_threshold_percent_of_cec", "indicator.ph_kcl",
            "measured_at", "measured_before_target_season")) if C else None,
        "temporal_state": _за(C, "Г1")["temporal_state"] if C else None,
        "note": next((н for н in _за(C, "Г1")["notes"] if "CONTEXT" in н),
                     None) if C else None}

    D = перший(lambda з: (
        _за(з, "Г3")["state_assessment"] == О.СТАН_ВИРАЖЕНИЙ
        and (_за(з, "Г3")["observed_indicators"] or {}).get(
            "threshold_resolved")))
    випадки["D_low_nutrient_with_a_valid_threshold_authority"] = {
        "question": "low nutrient indicator where the threshold authority "
                    "is valid",
        "case": _витяг(D, ("Г3",), (
            "indicator.soil_phosphorus", "threshold_value",
            "threshold_basis", "threshold_resolved")) if D else None,
        "previous_implementation_literal_mg_per_kg": 80,
        "authority_value_mg_per_kg": "15 default · 25 for cereals"}

    E = None
    for з in записи:
        for код in ("Г4", "Г5"):
            if (_за(з, код)["observed_indicators"] or {}).get(
                    "threshold_resolved") is False:
                E = (з, код)
                break
        if E:
            break
    випадки["E_low_nutrient_without_a_threshold_authority"] = {
        "question": "low nutrient indicator where the threshold authority "
                    "is absent: the state must remain UNKNOWN",
        "case": _витяг(E[0], (E[1],), ("threshold_resolved", "cec"))
                if E else None,
        "present_on_this_cohort": bool(E),
        "why_absent_here": None if E else (
            "every one of the 22 cohort fields carries cation exchange "
            "capacity in its protocol, so the potassium and magnesium "
            "thresholds always resolve. The behaviour is guarded "
            "synthetically instead: with CEC = None both mechanisms return "
            "STATE_UNKNOWN with an empty threshold list, which is not "
            "«the level is sufficient»"),
        "synthetic_guard": "перевірки/test_причини_p1.py · R1АвторитетПорогів"
                           "::test_15_поріг_без_авторитету_стану_не_ставить"}

    F = перший(lambda з: _за(з, "Т3")["state_assessment"] == О.СТАН_ВИРАЖЕНИЙ)
    випадки["F_consecutive_same_crop"] = {
        "question": "Т3 consecutive-crop case",
        "case": _витяг(F, ("Т3", "Т4"), (
            "indicator.consecutive_crop_years",
            "indicator.crop_return_interval", "measures")) if F else None}

    G = перший(lambda з: (
        _за(з, "Т4")["state_assessment"] == О.СТАН_ВИРАЖЕНИЙ
        and _за(з, "Т3")["state_assessment"] == О.СТАН_ВІДСУТНІЙ))
    випадки["G_short_return_interval_distinct_from_Т3"] = {
        "question": "Т4 short-return case distinct from Т3",
        "case": _витяг(G, ("Т3", "Т4"), (
            "indicator.consecutive_crop_years",
            "indicator.crop_return_interval", "measures")) if G else None,
        "cohort_rows_with_Т4_present_and_Т3_absent": sum(
            1 for з in записи
            if _за(з, "Т4")["state_assessment"] == О.СТАН_ВИРАЖЕНИЙ
            and _за(з, "Т3")["state_assessment"] == О.СТАН_ВІДСУТНІЙ)}

    з_записом = [з for з in записи
                 if (_за(з, "Т7")["observed_indicators"] or {}).get(
                     "seasons_with_tillage_record")]
    H = (min(з_записом,
             key=lambda з: (_за(з, "Т7")["observed_indicators"] or {}).get(
                 "seasons_with_tillage_record"))
         if з_записом else None)
    випадки["H_single_ploughing_is_not_frequent_inversion"] = {
        "question": "a single ploughing event must NOT become frequent "
                    "inversion tillage",
        "case": _витяг(H, ("Т7",), (
            "indicator.ploughing_share", "seasons_with_tillage_record",
            "seasons_with_inversion_tillage",
            "target_season_has_inversion_tillage", "measures")) if H else None,
        "note": next((н for н in _за(H, "Т7")["notes"] if "denominator" in н),
                     None) if H else None}

    I = (max(з_записом,
             key=lambda з: (_за(з, "Т7")["observed_indicators"] or {}).get(
                 "seasons_with_tillage_record"))
         if з_записом else None)
    випадки["I_multi_year_tillage_history_frequency_evaluable"] = {
        "question": "multi-year tillage history where frequency can actually "
                    "be evaluated",
        "case": _витяг(I, ("Т7",), (
            "indicator.ploughing_share", "seasons_with_tillage_record",
            "seasons_with_inversion_tillage", "inversion_tillage_seasons",
            "measures")) if I else None}

    J = перший(lambda з: _за(з, "П3")["effect_estimate"] is not None)
    відмова = перший(lambda з: _за(з, "П3")["effect_refusal_reason"]
                     == "KY_SOURCE_ABSENT_FOR_CROP")
    випадки["J_transferred_effect_with_real_source_provenance"] = {
        "question": "external effect with real source provenance",
        "case": _витяг(J, ("П3",), ()) if J else None,
        "provenance": (_за(J, "П3")["provenance"]["external_effect"]
                       if J else None),
        "counter_case_crop_without_a_ky_source": (
            {"masked_field": відмова["_masked"], "crop": відмова["crop"],
             "season": відмова["season"],
             "state_assessment": _за(відмова, "П3")["state_assessment"],
             "effect_estimate_t_ha": _за(відмова, "П3")["effect_estimate"],
             "refusal_reason": _за(відмова, "П3")["effect_refusal_reason"],
             "ky_source": _за(відмова, "П3")["provenance"][
                 "external_effect"]["ky"]["ky_source"]}
            if відмова else None)}

    K = найбільший(
        lambda з: (з["unexplained"]["state"]
                   == "UNEXPLAINED_REMAINDER_NOT_QUANTIFIED"
                   and (з["physical_shortfall"]["central_t_ha"] or 0) > 0),
        lambda з: з["physical_shortfall"]["central_t_ha"])
    випадки["K_most_or_all_of_the_gap_remains_unexplained"] = {
        "question": "field-season where most or all of the Yield Gap remains "
                    "unexplained — this is VALID",
        "case": _витяг(K, ("П3", "П5", "Г1", "Г3", "Т7"), ()) if K else None,
        "quantified_here": False,
        "unattributed_is_valid": True}

    for з in записи:
        з.pop("_masked", None)
    return {"schema": "fieldfactor.cause-p1-r1-controls/v1.0",
            "cases": випадки,
            "half_rule_sensitivity": _чутливість_половини(записи),
            "contains_field_codes": False}


def _чутливість_половини(записи):
    """Що зробили б інші відсічки правила половини фази. Для координатора.

    Поріг не калібрувався під лічильник, і довести це можна лише показавши
    сусідні відсічки поруч із обраною.
    """
    смуги, покриття = [], []
    for з in записи:
        п = _за(з, "П5")["observed_indicators"] or {}
        суха = п.get("critical_phase_dry_spell_share_of_phase")
        якщо = (_за(з, "П4")["observed_indicators"] or {}).get(
            "critical_phase_rain_covers_demand")
        if суха is not None:
            смуги.append(суха)
        if якщо is not None:
            покриття.append(якщо)
    return {
        "chosen_fraction": 0.5,
        "chosen_basis": "structural fraction: more than half of the "
                        "yield-deciding phase, not a fitted number",
        "П5_dry_spell_share_at_other_cutoffs": {
            str(в): sum(1 for ч in смуги if ч >= в)
            for в in (0.25, 0.3, 0.4, 0.5, 0.6, 0.75)},
        "П4_rain_cover_at_other_cutoffs": {
            str(в): sum(1 for ч in покриття if ч < в)
            for в in (0.3, 0.4, 0.5, 0.6, 0.75, 1.0)},
        "rows_measured": {"П5": len(смуги), "П4": len(покриття)},
        "previous_absolute_day_rule": {
            "rule": "longest dry spell >= 10 days",
            "why_wrong": "the critical phase runs 43–66 days on these crops, "
                         "so ten days mean different things in each; on this "
                         "cohort it fired on 114 of 118 rows and "
                         "discriminated nothing"},
    }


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
        "assessor": О.специфікація(),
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
    parser.add_argument("--daily-weather")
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
        _записати(тека / ІМʼЯ_КОНТРОЛІВ, контрольні_випадки(записи, номери))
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
