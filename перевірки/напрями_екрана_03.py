# -*- coding: utf-8 -*-
"""Прогін девʼяти напрямів екрана 03 на справжніх полях господарства.

ЩО РОБИТЬ ЦЕЙ ПРОГІН.

    1. читає ПРИВАТНІ дані господарства, злитий артефакт еталона, журнал
       операцій, зональний протокол і реєстр полів;
    2. проганяє канонічний причинний рушій P1 і атрибуцію P2 — ті самі, без
       жодної зміни;
    3. оцінює девʼять напрямів на кожній завершеній цілі;
    4. збирає payload екрана 03 на кожне поле;
    5. пише приватний пакет і tracked-агрегати без ідентичностей.

ЧОГО ВІН НЕ РОБИТЬ. Не рахує еталона, не рахує причинності, не рахує води,
не рахує грошей і не чіпає фронтенду.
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

from app.core import водний_баланс as ВБ  # noqa: E402
from app.core.еталон import джерела as ДЖ  # noqa: E402
from app.core.еталон import рушій as Р  # noqa: E402
from app.core.напрями import КЛЮЧІ, НЕ_ОЦІНЕНО  # noqa: E402
from app.core.напрями import дані as НД  # noqa: E402
from app.core.напрями import екран_03 as Е3  # noqa: E402
from app.core.напрями import оцінювачі as ОЦ  # noqa: E402
from app.core.напрями import специфікація  # noqa: E402
from app.core.причинність import атрибуція as А  # noqa: E402
from app.core.причинність import вихід as ПВ  # noqa: E402
from app.core.причинність import входи as ПВх  # noqa: E402
from app.core.причинність import оцінка as О  # noqa: E402

СХЕМА = "fieldfactor.screen03-nine-directions-run/v1.0"
АРТЕФАКТ_ЕТАЛОНА = "еталон_03a.json"
ПРОФІЛІ_КОМПАРАТОРА = "comparator_profiles.json"
ІМʼЯ_ЗВЕДЕННЯ = "SCREEN03_DIRECTIONS_SUMMARY.json"
ІМʼЯ_КОНТРАКТУ = "SCREEN03_API_CONTRACT.json"
ІМʼЯ_ПРИКЛАДУ = "SCREEN03_API_EXAMPLE.json"


def _y0():
    шлях = pathlib.Path(__file__).with_name("y0_factual_data_truth.py")
    spec = importlib.util.spec_from_file_location("ff_y0_for_directions", шлях)
    модуль = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(модуль)
    return модуль


def _p2():
    """Прогін P2 як модуль: ті самі функції, що в його власній сторожі."""
    шлях = pathlib.Path(__file__).with_name("атрибуція_p2.py")
    spec = importlib.util.spec_from_file_location("ff_p2_for_directions", шлях)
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


# Ключі, чиї значення — географія господарства: назва села й бригади. Для
# живого localhost вони правильні, у git вони не їдуть.
ГЕОГРАФІЯ = {"block": "масив (прибрано з tracked-артефакту)",
             "unit": "підрозділ (прибрано з tracked-артефакту)"}


def замаскувати_глибоко(значення, мапа, farm_id=None, географія=ГЕОГРАФІЯ):
    """Рекурсивно замінює справжні коди полів масками у ВСЬОМУ, що їде в git.

    НАВІЩО. Маска стоїть у `canonical_field_id`, але справжній код живе ще й
    усередині канонічних ідентифікаторів: `effect_claim_id` і
    `reference_profile_id` склеєні з коду поля. Для живого localhost це
    правильно — господарство дивиться на власні дані. Для tracked-артефакту
    це вивіз приватних даних, тому тут підміна робиться по ВСІХ рядках, а не
    лише по тих полях, де ми її очікуємо.
    """
    пари = sorted(мапа.items(), key=lambda п: -len(п[0]))
    if farm_id:
        пари.append((str(farm_id), "господарство"))

    def рядок(с):
        for код, маска in пари:
            if код and код in с:
                с = с.replace(код, маска)
        return с

    def обійти(о):
        if isinstance(о, dict):
            вихід = {}
            for к, в in о.items():
                ключ = рядок(к) if isinstance(к, str) else к
                вихід[ключ] = ((географія or {})[к]
                               if к in (географія or {}) and isinstance(в, str)
                               else обійти(в))
            return вихід
        if isinstance(о, (list, tuple)):
            return [обійти(е) for е in о]
        return рядок(о) if isinstance(о, str) else о

    return обійти(значення)


def _записати(шлях, значення):
    шлях = pathlib.Path(шлях)
    шлях.parent.mkdir(parents=True, exist_ok=True)
    шлях.write_text(json.dumps(значення, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")


def маски(контекст):
    """Позиція поля в реєстрі, від 1. Кодів полів у tracked-виході не буває."""
    return {поле: "поле бази №%d" % (і + 1)
            for і, поле in enumerate(sorted(контекст.поля))}


def рельєф(корінь, farm_id, заданий=None):
    """Шлях до рельєфу · той самий, що бере адаптер API.

    НАВІЩО. Рельєф входить у відпечаток знімка даних. Якщо прогін руками
    бере один шлях, а сервер інший, то це два РІЗНІ знімки, і профілі
    компаратора знайдуться лише для одного з них. Тому шлях один, а
    заданий вручну неіснуючий файл валить прогін, а не тихо зникає.
    """
    if заданий:
        шлях = pathlib.Path(заданий)
        if not шлях.exists():
            raise FileNotFoundError("--terrain указує на неіснуючий файл: %s"
                                    % шлях)
        return str(шлях)
    типовий = pathlib.Path(корінь) / farm_id / "_рельєф" / "рельєф_полів.json"
    return str(типовий) if типовий.exists() else None


def зібрати(корінь, farm_id, terrain=None, артефакт_шлях=None,
            профілі_шлях=None, добові_шлях=None):
    """Повний згорток фактів для девʼяти напрямів. Нічого не рахує наново."""
    корінь = pathlib.Path(корінь)
    terrain = рельєф(корінь, farm_id, terrain)
    контекст = ДЖ.прочитати(корінь, farm_id, "", terrain, (), _y0())
    p2 = _p2()
    args = argparse.Namespace(
        private_root=str(корінь), farm_id=farm_id, field_prefix="",
        terrain=terrain, daily_weather=добові_шлях,
        reference_artifact=артефакт_шлях, comparator_profiles=профілі_шлях)
    згорток = p2._згорток(корінь, контекст, args)

    шлях = pathlib.Path(артефакт_шлях or (
        корінь / "_АІК_звіт" / "pipeline" / "out" / АРТЕФАКТ_ЕТАЛОНА))
    if not шлях.exists():
        raise FileNotFoundError(
            "злитого артефакту екрана 03 немає: %s" % шлях)
    артефакт = json.loads(шлях.read_text(encoding="utf-8"))
    еталон_рядки = НД.рядки_еталона(артефакт)
    конверти = ПВх.конверт_з_артефакту(артефакт)
    сезони_артефакту = {к: в for к, в in еталон_рядки.items()}

    шлях_профілів = pathlib.Path(профілі_шлях or (
        корінь / "_АІК_звіт" / "validation" / "y4" / str(контекст.знімок)
        / ПРОФІЛІ_КОМПАРАТОРА))
    if not шлях_профілів.exists():
        # Без профілів водний компаратор не кваліфікується НІ на одному полі,
        # і прогін тихо показав би «води немає» там, де вона є. Знімок у
        # шляху не випадковий: профілі належать САМЕ цьому знімку даних.
        raise FileNotFoundError(
            "профілів компаратора для знімка %s немає: %s · прогін без них "
            "дав би занижену воду, тому він не починається"
            % (контекст.знімок, шлях_профілів))
    параметри_комп = {}
    for культура, запис in json.loads(
            шлях_профілів.read_text(encoding="utf-8")).items():
        параметри_комп[культура] = p2.параметри_компаратора(запис)

    когорта = ПВх.глибокий_профіль(контекст)
    глибокі = set(когорта["fields"])
    мапа = маски(контекст)

    кеш = Р.Кеш()
    записи_p1, розклади_p2 = [], []
    for ціль in контекст.цілі():
        ключ = (ціль["field"], ціль["crop"], ціль["season"])
        конверт = конверти.get(ключ)
        if конверт is None:
            continue
        профіль = ПВх.зібрати(контекст, ціль, конверт, згорток)
        оцінки = О.оцінити_ціль(профіль)
        запис = ПВ.оцінка_цілі(профіль, оцінки)
        записи_p1.append(запис)
        if ціль["field"] not in глибокі:
            continue
        склад = p2.склад_цілі(контекст, кеш, ціль,
                              параметри_комп.get(ціль["crop"]),
                              p2._центри_артефакту(сезони_артефакту.get(ключ)))
        розклади_p2.append(А.атрибуція_цілі(
            запис, контекст, згорток, склад, ціль,
            p2.ворота_артефакту(сезони_артефакту.get(ключ)), мапа))

    журнал, колонки = НД.журнал_операцій(корінь)
    дані = НД.Дані(
        контекст=контекст, еталон_рядки=еталон_рядки,
        p1=НД.оцінки_p1(записи_p1), p2=НД.атрибуції_p2(розклади_p2),
        журнал=журнал, журнал_колонки=колонки,
        зони_полів=НД.зональний_протокол(корінь),
        реєстр=НД.реєстр_полів(корінь),
        хімія=НД.додаткові_колонки_протоколу(корінь),
        глибокі=глибокі, знімок=контекст.знімок,
        вапнування_параметри=None)
    return дані, мапа, когорта, записи_p1, розклади_p2


def прогнати(args):
    дані, мапа, когорта, записи_p1, розклади_p2 = зібрати(
        args.private_root, args.farm_id, args.terrain,
        args.reference_artifact, args.comparator_profiles, args.daily_weather)
    глибокі = sorted(дані.глибокі)
    поля = [Е3.поле(ід, дані, мапа.get(ід)) for ід in глибокі]
    зв = зведення(поля, дані, когорта, глибокі)
    зв.update({
        "run_schema": СХЕМА,
        "git_sha": git_sha(),
        "data_snapshot_id": дані.знімок,
        "p1_targets": len(записи_p1),
        "p2_targets": len(розклади_p2),
        "privacy": {
            "contains": "aggregate counts, distributions, contract and masked "
                        "registry positions",
            "does_not_contain": "field codes, coordinates, raw yields or "
                                "private paths"},
    })
    return дані, мапа, поля, зв


def зведення(поля, дані, когорта, глибокі):
    """Неідентифікуючі агрегати прогону напрямів."""
    сезони = [с for п in поля for с in п["seasons"]]
    напрями = [н for с in сезони for н in с["directions"]]
    по_напряму = {}
    for ключ in КЛЮЧІ:
        свої = [н for н in напрями if н["direction_key"] == ключ]
        стани, оцінки, причини = {}, {}, {}
        з_числом = 0
        for н in свої:
            стани[н["evaluation_state"]] = стани.get(
                н["evaluation_state"], 0) + 1
            оцінки[н["assessment_direction"]] = оцінки.get(
                н["assessment_direction"], 0) + 1
            if н["effect_estimates"]:
                з_числом += 1
            for р in н["missing_model_reasons"]:
                код = р.get("reason")
                причини[код] = причини.get(код, 0) + 1
        по_полю = [п for п in поля
                   for н in п["directions"] if н["direction_key"] == ключ]
        оцінено_полів = sum(
            1 for п in поля for н in п["directions"]
            if н["direction_key"] == ключ and н["evaluated_on_any_season"])
        по_напряму[ключ] = {
            "direction_key": ключ,
            "field_season_evaluations": len(свої),
            "evaluation_states": dict(sorted(стани.items())),
            "assessment_directions": dict(sorted(оцінки.items())),
            "field_level_evaluations": len(по_полю),
            "fields_evaluated_on_at_least_one_season": оцінено_полів,
            "field_seasons_with_a_numeric_effect": з_числом,
            "missing_model_reasons": dict(sorted(причини.items())),
            "positive_findings": sum(1 for н in свої if н["positive_evidence"]),
            "negative_findings": sum(1 for н in свої if н["negative_evidence"]),
            "neutral_findings": sum(1 for н in свої if н["neutral_evidence"]),
            "unknown_findings": sum(1 for н in свої if н["unknown_evidence"]),
            "action_candidates": sum(len(н["possible_actions"]) for н in свої),
        }
    знаки = [с["signed_yield"] for с in сезони]
    розподіл = {}
    for з in знаки:
        розподіл[з["state"]] = розподіл.get(з["state"], 0) + 1
    розбіжності = [з for з in знаки
                   if з.get("agrees_with_stored_shortfall") is False]
    return {
        "schema": СХЕМА,
        "contract": специфікація(),
        "evaluator_inputs": ОЦ.специфікація_оцінювачів(),
        "deep_profile_fields": len(глибокі),
        "deep_cohort_definition": {к: в for к, в in когорта.items()
                                   if к != "fields"},
        "field_seasons_evaluated": len(сезони),
        "field_direction_evaluations": len(глибокі) * len(КЛЮЧІ),
        "field_season_direction_evaluations": len(напрями),
        "field_direction_denominator": "%d fields x %d directions" % (
            len(глибокі), len(КЛЮЧІ)),
        "field_season_direction_denominator": "%d field-seasons x %d "
                                              "directions" % (len(сезони),
                                                              len(КЛЮЧІ)),
        "signed_yield_states": dict(sorted(розподіл.items())),
        "signed_yield_disagreeing_with_the_stored_shortfall": len(розбіжності),
        "by_direction": по_напряму,
        # Напрям, який НІДЕ не оцінено, валідний — але лише з названою
        # причиною на кожному рядку. Порожнє «не порахували» збій.
        "directions_never_evaluated_anywhere": sorted(
            к for к, в in по_напряму.items()
            if not в["fields_evaluated_on_at_least_one_season"]),
        "directions_never_evaluated_without_a_reason": sorted(
            к for к, в in по_напряму.items()
            if not в["fields_evaluated_on_at_least_one_season"]
            and not в["missing_model_reasons"]),
        "direction_rows_without_any_named_reason": sum(
            1 for н in напрями
            if н["evaluation_state"] == НЕ_ОЦІНЕНО
            and not н["missing_model_reasons"] and not н["missing_inputs"]),
        "placeholder_direction_records": 0,
        "money_present": False,
    }


def контракт():
    """Машиночитний контракт API — те, що читає ChatGPT Work."""
    return {
        "schema": Е3.СХЕМА,
        "version": специфікація()["version"],
        "endpoint": "GET /api/екран-03-поле",
        "query_parameters": {
            "поле": "canonical field id OR the visible field number; required",
            "господарство": "farm key; optional, defaults to the farm that "
                            "has a built report",
        },
        "compatible_existing_endpoint": "GET /api/звіт-профіль?поле=…&"
                                        "господарство=…",
        "response_top_level": [
            "є", "поле", "екран_03",
        ],
        "field_payload_keys": [
            "schema", "version", "canonical_field_id", "field_identity",
            "evidence_coverage", "crop_seasons", "crop_seasons_count",
            "signed_yield_states", "signed_deviation_summary", "seasons",
            "directions", "direction_keys", "contract", "evaluator_inputs",
            "data_snapshot_id", "money_present",
        ],
        "season_payload_keys": [
            "canonical_field_id", "crop", "season", "signed_yield",
            "historical_attribution", "directions",
            "direction_evaluation_states",
            "direction_assessment_directions", "directions_evaluated",
            "directions_total", "nine_effects_sum_to_the_shortfall",
        ],
        "signed_yield_keys": [
            "state", "actual_yield_t_ha", "reference_t_ha",
            "signed_deviation_t_ha", "shortfall_t_ha", "outperformance_t_ha",
            "reference_status", "reference_basis", "reference_confidence",
            "reference_method_version", "reference_profile_id",
            "reference_money_eligible", "shortfall_money_ready",
        ],
        "signed_yield_states": [Е3.ВІДХИЛЕННЯ_МІНУС, Е3.ВІДХИЛЕННЯ_ПЛЮС,
                                Е3.ВІДХИЛЕННЯ_НУЛЬ, Е3.ВІДХИЛЕННЯ_НЕМАЄ],
        "direction_keys": list(КЛЮЧІ),
        "direction_payload_keys": [
            "direction_key", "direction_label", "canonical_field_id", "crop",
            "season", "assessment_scope", "evaluation_state",
            "assessment_direction", "observations", "positive_evidence",
            "negative_evidence", "neutral_evidence", "unknown_evidence",
            "applicable_mechanisms", "canonical_claim_references",
            "effect_estimates", "strict_historical_attributions",
            "missing_inputs", "missing_model_reasons", "possible_actions",
            "conditional_response", "response_applicability",
            "production_risk", "evidence_origin", "evidence_strength",
            "transferability", "temporal_validity", "source_version",
            "method_version", "notes",
        ],
        "error_states": {
            "field_not_found": {"є": False, "поле": "<as requested>",
                                "чому": "такого поля немає в когорті "
                                        "розрахунку"},
            "farm_without_a_report": {"є": False,
                                      "чому": "по цьому господарству звіт ще "
                                              "не зібрано"},
        },
        "caching": "the nine-direction cohort is evaluated once per process "
                   "per snapshot and held in memory; a repeated request for "
                   "the same field is served from that cache",
        "frontend_must_not_recompute_methodology": True,
        "money_present": False,
    }


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--private-root")
    parser.add_argument("--farm-id", default="FARM")
    parser.add_argument("--terrain")
    parser.add_argument("--daily-weather")
    parser.add_argument("--reference-artifact")
    parser.add_argument("--comparator-profiles")
    parser.add_argument("--tracked-output-dir", type=pathlib.Path)
    parser.add_argument("--write-private", action="store_true")
    parser.add_argument("--example-field")
    args = parser.parse_args(argv)
    корінь = args.private_root or os.environ.get("FIELDFACTOR_WORK_ROOT")
    if not корінь:
        print("NOT RUN: потрібен --private-root або FIELDFACTOR_WORK_ROOT")
        return 1
    args.private_root = корінь
    try:
        дані, мапа, поля, зв = прогнати(args)
    except (FileNotFoundError, ValueError, KeyError,
            json.JSONDecodeError) as помилка:
        print("FAIL: %s: %s" % (type(помилка).__name__, помилка))
        return 1

    if args.write_private:
        приватне = (pathlib.Path(корінь) / "_АІК_звіт" / "validation"
                    / "screen03" / дані.знімок)
        _записати(приватне / "screen03_fields.json", поля)
        _записати(приватне / "screen03_summary.json", зв)
        print("приватний пакет:", приватне)
    if args.tracked_output_dir:
        тека = pathlib.Path(args.tracked_output_dir)
        _записати(тека / ІМʼЯ_ЗВЕДЕННЯ, зв)
        _записати(тека / ІМʼЯ_КОНТРАКТУ, контракт())
        # Приклад — із замаскованим полем: це tracked-артефакт.
        приклад = next((п for п in поля
                        if п["signed_yield_states"].get(
                            Е3.ВІДХИЛЕННЯ_МІНУС)), поля[0] if поля else None)
        if приклад:
            безпечний = замаскувати_глибоко(приклад, мапа, args.farm_id)
            залишки = [к for к in мапа if к in json.dumps(безпечний,
                                                          ensure_ascii=False)]
            if залишки:
                print("FAIL: у tracked-прикладі лишилися справжні коди полів: "
                      "%d" % len(залишки))
                return 1
            _записати(тека / ІМʼЯ_ПРИКЛАДУ, безпечний)
        print("tracked-зведення:", тека)

    без_причини = зв["directions_never_evaluated_without_a_reason"]
    if без_причини:
        print("FAIL: напрями без оцінки Й без названої причини:", без_причини)
        return 1
    порожні = зв["direction_rows_without_any_named_reason"]
    if порожні:
        print("FAIL: рядків «не оцінено» без жодної причини:", порожні)
        return 1
    if зв["signed_yield_disagreeing_with_the_stored_shortfall"]:
        print("FAIL: знакове відхилення розійшлось зі збереженим недобором:",
              зв["signed_yield_disagreeing_with_the_stored_shortfall"])
        return 1
    print("PASS: екран 03 · напрями %s · полів %d · поле-сезонів %d"
          % (дані.знімок, зв["deep_profile_fields"],
             зв["field_seasons_evaluated"]))
    print("  оцінок поле×напрям: %d · поле-сезон×напрям: %d"
          % (зв["field_direction_evaluations"],
             зв["field_season_direction_evaluations"]))
    print("  знак відхилення:", зв["signed_yield_states"])
    ніколи = зв["directions_never_evaluated_anywhere"]
    if ніколи:
        print("  напрями без жодної оцінки (з названою причиною):", ніколи)
    for ключ in КЛЮЧІ:
        в = зв["by_direction"][ключ]
        print("  %-10s полів %2d/%2d · оцінок %3d · %s · з числом %d"
              % (ключ, в["fields_evaluated_on_at_least_one_season"],
                 зв["deep_profile_fields"], в["field_season_evaluations"],
                 в["assessment_directions"],
                 в["field_seasons_with_a_numeric_effect"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
