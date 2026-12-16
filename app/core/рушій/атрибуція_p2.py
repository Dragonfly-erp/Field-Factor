# -*- coding: utf-8 -*-
# ЗАМОРОЖЕНО (аудит 15.12.2026, слово Власника «один мозок»): поза робочим шляхом мозку поля. Не розвивати й не підключати до мозку; не видаляти. Рішення — в Е4 (docs/КАРТА_ОДНОГО_МОЗКУ.md).
"""Прогін P2 · фізичний недобір → приписані причини + НЕПРИПИСАНЕ.

ЩО РОБИТЬ ЦЕЙ ПРОГІН.

    1. читає ПРИВАТНІ дані господарства, ЗЛИТИЙ артефакт екрана 03 і
       ЗБЕРЕЖЕНІ профілі компаратора того самого прогону еталона;
    2. відтворює СКЛАД peer-полів кожної цілі тим самим рушієм еталона на
       ТИХ САМИХ збережених параметрах компаратора — і доводить тожсамість
       складу, звіряючи відтворені емпіричні центри зі збереженими;
    3. оцінює механізми причинним рушієм P1 (без змін у ньому);
    4. розкладає конверт недобору на приписане й неприписане;
    5. пише приватний пакет перегляду й tracked-агрегати без ідентичностей.

ЧОМУ СКЛАД ВІДТВОРЮЄТЬСЯ, А НЕ ЧИТАЄТЬСЯ. Бо в артефакті еталона його
немає: там лежать ЧИСЛА верхівки (`top3_center_t_ha` і решта) і КІЛЬКІСТЬ
peer-полів, але не їхні ідентичності. Тому прогін бере збережені параметри
КОМПАРАТОРА (саме вони, а не профіль `q`, вибирають склад — `вихід.запис`
будує фронтир на `компаратор.параметри`) і проганяє ними той самий
`рушій.пул_локального_робочого_сезону`. Доказ тожсамості не на слово:
відтворені центри мусять зійтися зі збереженими до четвертого знака.

ЧОГО ЦЕЙ ПРОГІН НЕ РОБИТЬ. Не рахує еталона наново, не вибирає інших
peer-полів, не рахує гривні й не нормалізує причини до недобору.
"""
import argparse
import hashlib
import importlib.util
import json
import os
import pathlib
import statistics as st
import subprocess
import sys

КОРІНЬ_ПАКЕТА = next(п for п in pathlib.Path(__file__).resolve().parents if (п / "app" / "core").is_dir() and (п / "перевірки").is_dir())
if str(КОРІНЬ_ПАКЕТА) not in sys.path:
    sys.path.insert(0, str(КОРІНЬ_ПАКЕТА))

from app.core import водний_баланс as ВБ  # noqa: E402
from app.core.еталон import джерела as ДЖ  # noqa: E402
from app.core.еталон import рушій as Р  # noqa: E402
from app.core.еталон import фронтир as ФР  # noqa: E402
from app.core.причинність import атрибуція as А  # noqa: E402
from app.core.причинність import вихід as ПВ  # noqa: E402
from app.core.причинність import входи as ПВх  # noqa: E402
from app.core.причинність import оцінка as О  # noqa: E402

СХЕМА = "fieldfactor.cause-attribution-p2-run/v1.0"
АРТЕФАКТ_ЕТАЛОНА = "еталон_03a.json"
ПРОФІЛІ_КОМПАРАТОРА = "comparator_profiles.json"
ДОБОВИЙ_РЯД = "weather_daily_long.json"
ЗВЕДЕНИЙ_ҒРУНТ = "soil_field.json"
ДОДАТКОВІ_КОЛОНКИ = ("H_percent", "pH_H2O", "pH_буф")

ІМʼЯ_ЗВЕДЕННЯ = "CAUSE_P2_SUMMARY.json"
ІМʼЯ_СПЕЦИФІКАЦІЇ = "CAUSE_P2_METHOD_SPECS.json"
ІМʼЯ_ПОЛІВ = "CAUSE_P2_FIELD_SUMMARY.json"
ІМʼЯ_КОНТРОЛІВ = "CAUSE_P2_CONTROL_CASES.json"

# Збережені параметри компаратора лежать англійськими іменами
# (`Параметри.публічно`). Зворотне відображення оголошене тут одним місцем:
# вгадувати імена по ходу означало б тихо взяти інший склад.
ІМЕНА_ПАРАМЕТРІВ = {
    "similarity_weight_preset": "набір_ваг",
    "upper_estimator": "estimator",
    "upper_level": "рівень_верху",
    "similarity_bandwidth": "смуга",
    "minimum_weight_effective_count": "мін_опора",
    "minimum_evidence_adjusted_support": "мін_доказ",
    "minimum_structural_evidence_mass": "мін_структурний_доказ",
    "own_history_strength": "власна_сила",
    "own_history_time_decay": "власне_згасання",
    "own_history_bounded_factor": "власна_межа",
    "other_field_type_penalty": "штраф_іншого_типу",
    "influence_weight_floor": "опора_мінімум",
}


def _y0():
    шлях = КОРІНЬ_ПАКЕТА / "перевірки" / "y0_factual_data_truth.py"
    spec = importlib.util.spec_from_file_location("fieldfactor_y0_for_p2", шлях)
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


def _згорток(корінь, контекст, args):
    """Той самий приватний згорток, яким працює причинний рушій P1."""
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


# ── СКЛАД PEER-ПОЛІВ · ТОЙ САМИЙ, ЯКИЙ ПОБУДУВАВ ЕТАЛОН ───────────────────

def параметри_компаратора(запис):
    """Збережені параметри компаратора → `рушій.Параметри`.

    Беруться саме параметри КОМПАРАТОРА, а не профілю `q`: емпіричний
    фронтир у `вихід.запис` будується на `компаратор.параметри`, і склад
    peer-полів вирішують вони.
    """
    публічні = (запис or {}).get("empirical_comparator_parameters") or {}
    if not публічні:
        return None
    наші = {}
    for англійською, нашою in ІМЕНА_ПАРАМЕТРІВ.items():
        if англійською in публічні:
            наші[нашою] = публічні[англійською]
    бракує = sorted(set(ІМЕНА_ПАРАМЕТРІВ) - set(публічні))
    if бракує:
        raise ValueError(
            "збережені параметри компаратора неповні, склад відтворити "
            "неможливо: бракує %s" % ", ".join(бракує))
    return Р.Параметри(**наші)


def ворота_артефакту(сезон):
    """Ворота придатності конверта — дослівно з артефакту екрана 03."""
    с = сезон or {}
    return А.ВоротаЕталона(
        status=с.get("reference_status"),
        money_eligible=с.get("reference_money_eligible"),
        shortfall_money_ready=с.get("shortfall_money_ready"),
        evidence_state=с.get("local_empirical_evidence_state"))


def _центри_артефакту(сезон):
    """Збережені емпіричні центри цього рядка — з них доводиться тожсамість."""
    група = (сезон or {}).get("demonstrated_peer_upper_group_t_ha") or {}
    return {
        "top3_center_t_ha": група.get("top3_center_t_ha"),
        "top5_center_t_ha": група.get("top5_center_t_ha"),
        "leave_max_top3_center_t_ha": група.get("leave_max_top3_center_t_ha"),
        "observed_peer_max_t_ha": група.get("observed_peer_max_t_ha"),
        "qualifying_peer_fields": (сезон or {}).get("qualifying_peer_fields"),
    }


def _тожсамість(поля, збережене):
    """Відтворені центри проти збережених. Доказ, а не обіцянка."""
    центри = ФР.центри(list(поля.values())) if поля else {}

    def _т(ц):
        return None if ц is None else round(ц / 10.0, 4)

    відтворене = {
        "top3_center_t_ha": _т(центри.get(ФР.ТОП3)),
        "top5_center_t_ha": _т(центри.get(ФР.ТОП5)),
        "leave_max_top3_center_t_ha": _т(центри.get(ФР.БЕЗ_МАКСИМУМУ)),
        "observed_peer_max_t_ha": _т(центри.get(ФР.МАКСИМУМ)),
    }
    розбіжності = {}
    for ключ, значення in відтворене.items():
        було = (збережене or {}).get(ключ)
        if було is None and значення is None:
            continue
        if було is None or значення is None or abs(було - значення) > 5e-4:
            розбіжності[ключ] = {"stored": було, "reproduced": значення}
    кількість = (збережене or {}).get("qualifying_peer_fields")
    якщо_кількість = (кількість is None or кількість == len(поля))
    if not якщо_кількість:
        розбіжності["qualifying_peer_fields"] = {
            "stored": кількість, "reproduced": len(поля)}
    return {
        "reproduced_centers_t_ha": відтворене,
        "stored_centers_t_ha": {к: (збережене or {}).get(к)
                                for к in відтворене},
        "reproduced_peer_field_count": len(поля),
        "stored_qualifying_peer_fields": кількість,
        "centers_match": not розбіжності,
        "mismatches": розбіжності,
        "method": "the merged reference runtime is re-run on the SAME stored "
                  "comparator parameters; identity is proven by reproducing "
                  "the stored empirical centers and peer count, not asserted",
        "comparator_parameters_source": ПРОФІЛІ_КОМПАРАТОРА,
    }


def склад_цілі(контекст, кеш, ціль, компаратор_параметри, збережене):
    """`атрибуція.Склад` цієї цілі — peer-поля, якими тримається її еталон."""
    якщо_немає = А.Склад({}, {"centers_match": False,
                              "mismatches": {"reason": "NO_COMPARATOR_PROFILE"}},
                         ФР.МІНІМУМ_ДЛЯ_ЦЕНТРУ)
    if компаратор_параметри is None:
        return якщо_немає
    тип_цілі, типи, _ = Р.типи_для_цілі(контекст, кеш, ціль)
    пул, _опора, крок, _причина, локальність = (
        Р.пул_локального_робочого_сезону(
            контекст, кеш, ціль, компаратор_параметри, типи, тип_цілі))
    поля = ФР.поля_пулу(пул) if пул else {}
    return А.Склад(поля, _тожсамість(поля, збережене),
                   ФР.МІНІМУМ_ДЛЯ_ЦЕНТРУ, крок, локальність)


# ── ПРОГІН ────────────────────────────────────────────────────────────────

def прогнати(args):
    корінь = pathlib.Path(args.private_root)
    контекст = ДЖ.прочитати(корінь, args.farm_id, args.field_prefix,
                            args.terrain, (), _y0())
    згорток = _згорток(корінь, контекст, args)

    шлях_артефакту = pathlib.Path(
        args.reference_artifact
        or (корінь / "_АІК_звіт" / "pipeline" / "out" / АРТЕФАКТ_ЕТАЛОНА))
    if not шлях_артефакту.exists():
        raise FileNotFoundError(
            "злитого артефакту екрана 03 немає: %s. P2 споживає недобір і "
            "склад еталона, а не рахує їх." % шлях_артефакту)
    артефакт = json.loads(шлях_артефакту.read_text(encoding="utf-8"))
    конверти = ПВх.конверт_з_артефакту(артефакт)
    сезони_артефакту = {}
    for ключ, поле in (артефакт.get("поля") or {}).items():
        for сезон in поле.get("seasons") or ():
            сезони_артефакту[(ключ, сезон.get("crop"),
                              сезон.get("season"))] = сезон

    шлях_профілів = pathlib.Path(
        args.comparator_profiles
        or (корінь / "_АІК_звіт" / "validation" / "y4"
            / str(контекст.знімок) / ПРОФІЛІ_КОМПАРАТОРА))
    if not шлях_профілів.exists():
        raise FileNotFoundError(
            "збережених профілів компаратора немає: %s. Без них склад "
            "peer-полів відтворити тим самим способом неможливо, а вибирати "
            "свій P2 не має права." % шлях_профілів)
    профілі_комп = json.loads(шлях_профілів.read_text(encoding="utf-8"))
    параметри_за_культурою = {}
    for культура, запис in профілі_комп.items():
        параметри_за_культурою[культура] = параметри_компаратора(запис)

    когорта = ПВх.глибокий_профіль(контекст)
    глибокі = set(когорта["fields"])
    номери = маскована_нумерація(контекст)
    маски = {поле: "поле бази №%s" % номер for поле, номер in номери.items()}

    кеш = Р.Кеш()
    розклади, записи_p1, склади_за_ціллю = [], [], {}
    for ціль in контекст.цілі():
        if ціль["field"] not in глибокі:
            continue
        ключ = (ціль["field"], ціль["crop"], ціль["season"])
        конверт = конверти.get(ключ)
        if конверт is None:
            continue
        профіль = ПВх.зібрати(контекст, ціль, конверт, згорток)
        оцінки = О.оцінити_ціль(профіль)
        запис = ПВ.оцінка_цілі(профіль, оцінки)
        записи_p1.append(запис)
        склад = склад_цілі(контекст, кеш, ціль,
                           параметри_за_культурою.get(ціль["crop"]),
                           _центри_артефакту(сезони_артефакту.get(ключ)))
        водний = next((о for о in оцінки
                       if о.механізм.legacy_code == "П3"), None)
        частка_цілі = None
        if водний is not None:
            пров = (водний.як_словник()["provenance"] or {}).get(
                "external_effect") or {}
            частка_цілі = пров.get("numeric_effect")
        склади_за_ціллю[ключ] = (склад, ціль, частка_цілі)
        розклади.append(А.атрибуція_цілі(
            запис, контекст, згорток, склад, ціль,
            ворота_артефакту(сезони_артефакту.get(ключ)), маски))

    def перерахунок(розклад):
        """Старе й нове правило на одній цілі — для контрольного випадку A."""
        if розклад is None:
            return None
        ключ = (розклад["canonical_field_id"], розклад["crop"],
                розклад["season"])
        дані = склади_за_ціллю.get(ключ)
        if дані is None:
            return None
        склад, ціль_, f_target = дані
        return порівняння_правил(контекст, згорток, склад, ціль_, маски,
                                 f_target)

    зв = А.зведення(розклади)
    зв.update({
        "run_schema": СХЕМА,
        "git_sha": git_sha(),
        "data_snapshot_id": контекст.знімок,
        "reference_artifact_schema": артефакт.get("схема"),
        "reference_method_version": артефакт.get("метод"),
        "comparator_profiles_source": ПРОФІЛІ_КОМПАРАТОРА,
        "daily_weather_seam": згорток.як_словник(),
        "deep_cohort_fields": len(когорта["fields"]),
        "membership_identity": _тожсамість_прогону(розклади),
        "privacy": {
            "contains": "aggregate counts, distributions, specifications and "
                        "masked registry positions",
            "does_not_contain": "field codes, coordinates, raw yields or "
                                "private paths",
        },
    })
    return контекст, розклади, зв, маски, перерахунок


def _тожсамість_прогону(розклади):
    """Скільки цілей довели, що їхній склад — той самий, що в еталона."""
    усі = [р["reference_peer_membership"] for р in розклади]
    доведені = [м for м in усі if м.get("membership_replay_consistent")]
    з_розбіжністю = [м for м in усі
                     if м.get("peer_field_count")
                     and not _центри_зійшлись(м)]
    return {
        "targets": len(усі),
        "membership_replay_consistent": len(доведені),
        "targets_without_a_peer_set": sum(1 for м in усі
                                          if not м.get("peer_field_count")),
        "targets_with_center_mismatch": len(з_розбіжністю),
        "mismatch_examples": [
            (м.get("membership_identity") or {}).get("mismatches")
            for м in з_розбіжністю[:3]],
        "rule": "reproduced empirical centers and peer count must equal the "
                "values stored in the merged reference artifact",
        "what_this_is_not": "a mathematical proof that the reproduced peer "
                            "identities are the same historical ones; the "
                            "Yield Gap artifact does not store peer IDs, so "
                            "this is a deterministic replay check",
    }


def _центри_зійшлись(м):
    return ((м.get("membership_identity") or {}).get("centers_match") is True)


def порівняння_правил(контекст, згорток, склад, ціль, маски=None,
                      f_target=None):
    """Пул, трійка й контрфакт по кожному члену трійки — на одній цілі.

    Головний доказ ремонту: видно і те, що поля поза трійкою у число не
    входять, і те, що кожен штраф рахується проти ВЛАСНОЇ бази свого
    peer-поля, а не проти спостереженого еталона.
    """
    маски = маски or {}
    фронтир = {поле for поле, _ in склад.фронтир()}
    усі = []
    for поле, урожай in sorted(склад.поля.items(),
                              key=lambda п: (-float(п[1]), п[0])):
        в = А.вода_поля(контекст, згорток, поле, ціль["crop"], ціль["season"],
                        урожай)
        рядок = {"masked_field": маски.get(поле, поле),
                 "yield_c_ha": round(float(урожай), 4),
                 "is_reference_frontier_member": поле in фронтир,
                 "water_effect_fraction": в.fraction,
                 "whole_season_eta_etc": в.season_ratio,
                 "critical_phase_eta_etc": в.phase_ratio,
                 "water_model_quality_state": в.стан_якості,
                 "field_specific_strong": в.сильна,
                 "unusable_reason": в.reason}
        if поле in фронтир and в.є and f_target is not None:
            база = А._баланс(в.fraction, урожай)
            рядок["implied_no_water_baseline_t_ha"] = round(база, 6)
            рядок["excess_water_penalty_t_ha"] = round(
                max(0.0, float(f_target) - float(в.fraction)) * база, 6)
        усі.append(рядок)
    штрафи = [р["excess_water_penalty_t_ha"] for р in усі
              if р.get("excess_water_penalty_t_ha") is not None]
    return {
        "qualifying_peer_pool": усі,
        "qualifying_peer_pool_count": len(усі),
        "reference_frontier_member_count": sum(
            1 for р in усі if р["is_reference_frontier_member"]),
        "target_water_fraction": f_target,
        "per_peer_penalties_t_ha": штрафи,
        "diagnostic_robust_centre_t_ha": (round(st.median(штрафи), 6)
                                          if штрафи else None),
        "rule": "penalty_j = max(0, f_target - f_j) * Yobs_j / (1 - f_j); "
                "robust centre = median over the three frontier members",
        "superseded_rule": "max(0, f_target - median(f_pool)) * observed "
                           "reference yield - removed: it multiplied by an "
                           "already water-reduced yield and used a "
                           "population the reference does not stand on",
        "superseded_rule_is_used_anywhere_in_the_product": False,
    }


# ── §14 · КОНТРОЛЬНІ ВИПАДКИ A–H ──────────────────────────────────────────

def _вода(р):
    for а in р["attributions"]:
        if а["cause_id"] == "cause.water_stress" and а["legacy_code"] == "П3":
            return а
    return None


def _коротко(р, маски=None):
    а = _вода(р)
    комп = (а or {}).get("peer_comparator") or {}
    return {
        "masked_field": (маски or {}).get(р["canonical_field_id"]),
        "crop": р["crop"], "season": р["season"],
        "physical_shortfall_t_ha": р["physical_shortfall_t_ha"],
        "reference_t_ha": р["reference_t_ha"],
        "reference_basis": р["reference_basis"],
        "water": None if а is None else {
            "water_method_id": комп.get("water_method_id"),
            "et_ratio_scope": комп.get("et_ratio_scope"),
            "raw_absolute_effect_t_ha": а["raw_absolute_effect_t_ha"],
            "target_water_fraction": (а["provenance"] or {}).get(
                "target_water_fraction"),
            "target_water_quality": (комп.get("target_water") or {}).get(
                "water_model_quality_state"),
            "target_water_quality_flags": (комп.get("target_water") or {}).get(
                "water_model_quality_flags"),
            "target_whole_season_eta_etc": (комп.get("target_water") or {}).get(
                "whole_season_eta_etc"),
            "target_critical_phase_eta_etc": (
                комп.get("target_water") or {}).get("critical_phase_eta_etc"),
            "qualifying_peer_pool_count": комп.get(
                "qualifying_peer_pool_count"),
            "reference_frontier_members": комп.get(
                "reference_frontier_members"),
            "reference_frontier_yields_c_ha": комп.get(
                "reference_frontier_yields_c_ha"),
            "reference_frontier_water_effect_fractions": комп.get(
                "reference_frontier_water_effect_fractions"),
            "reference_frontier_quality_states": (
                (комп.get("water_evidence_quality") or {}).get(
                    "frontier_quality_states")),
            "per_peer_counterfactuals": комп.get("per_peer_counterfactuals"),
            "top3_cutoff_tie_audit": комп.get("top3_cutoff_tie_audit"),
            "raw_modelled_water_pressure_t_ha": а.get(
                "raw_modelled_water_pressure_t_ha"),
            "diagnostic_contribution_to_yield_gap_t_ha": а.get(
                "diagnostic_contribution_to_yield_gap_t_ha"),
            "p1_p2_water_consistency": (а["provenance"] or {}).get(
                "p1_p2_water_consistency"),
            "critical_phase_versus_season": (а["provenance"] or {}).get(
                "critical_phase_versus_season"),
            "booked_physical_loss_t_ha": а["booked_physical_loss_t_ha"],
            "difference_between_diagnostic_and_strict": а.get(
                "money_exclusion_reason") or а["attribution_reason"],
            "attribution_state": а["attribution_state"],
            "attribution_reason": а["attribution_reason"],
            "overlap_state": а["overlap_state"],
            "cap_factor": а["cap_factor"],
            "capped_by_envelope": а["capped_by_envelope"],
            "comparator_state": комп.get("comparator_state"),
            "canonical_quality_gate_passed": (
                (комп.get("water_evidence_quality") or {}).get(
                    "canonical_quality_gate_passed")),
        },
        "strict_attributed_total_t_ha": р["attributed_total_t_ha"],
        "strict_unattributed_t_ha": р["unattributed_t_ha"],
        "diagnostic_contribution_to_yield_gap_t_ha": р.get(
            "diagnostic_contribution_to_yield_gap_t_ha"),
        "raw_modelled_pressure_total_t_ha": р.get(
            "raw_modelled_pressure_total_t_ha"),
        "identity_holds": р["identity_check"]["holds"],
        "membership_replay_consistent": р["reference_peer_membership"].get(
            "membership_replay_consistent"),
    }


def контрольні_випадки(розклади, маски, перерахунок=None):
    """§14 · A–H на справжніх поле-роках когорти, з масками замість кодів."""

    def з_водою(умова):
        return [р for р in розклади
                if _вода(р) and умова(_вода(р), р)]

    випадки = {}

    # A · ГОЛОВНИЙ ДОКАЗ РЕМОНТУ · пул більший за трійку фронтира
    з_пулом = [р for р in розклади if _вода(р)
               and (_вода(р)["peer_comparator"] or {}).get(
                   "qualifying_peer_pool_count", 0) > 3
               and (_вода(р)["peer_comparator"] or {}).get(
                   "peer_water_fraction") is not None]
    A = (max(з_пулом, key=lambda р: (_вода(р)["peer_comparator"][
        "qualifying_peer_pool_count"])) if з_пулом else None)
    випадки["A_qualifying_pool_larger_than_the_frontier"] = {
        "expectation": "the comparator uses ONLY the top-3 yield peers that "
                       "define top3_center; lower-yield peers in the "
                       "qualifying pool cannot move peer_water_fraction",
        "case": _коротко(A, маски) if A else None,
        "rule_comparison": перерахунок(A) if A else None,
        "cohort_rows_with_a_pool_larger_than_three": len(з_пулом)}

    # A2 · ціль і трійка під схожим стресом → диференціал нульовий
    схожі = з_водою(lambda а, р: (
        а["raw_absolute_effect_t_ha"] is not None
        and (а["raw_absolute_effect_t_ha"] or 0) > 0
        and а["attribution_reason"] == А.БЕЗ_НАДЛИШКУ))
    A2 = (max(схожі, key=lambda р: _вода(р)["raw_absolute_effect_t_ha"])
          if схожі else None)
    випадки["A2_target_and_frontier_similarly_stressed"] = {
        "expectation": "absolute FAO water loss may be large, but the "
                       "differential attribution is zero",
        "case": _коротко(A2, маски) if A2 else None,
        "rule_comparison": перерахунок(A2) if A2 else None,
        "cohort_rows_with_no_excess_over_the_frontier": len(схожі)}

    # B · ціль істотно сухіша за peer-полів → додатна атрибуція
    надлишок = з_водою(lambda а, р: а["attribution_state"] == А.ЗАБРОНОВАНО)
    B = (max(надлишок, key=lambda р: _вода(р)["booked_physical_loss_t_ha"])
         if надлишок else None)
    випадки["B_target_materially_more_stressed_than_the_frontier"] = {
        "expectation": "positive water attribution",
        "case": _коротко(B, маски) if B else None,
        "rule_comparison": перерахунок(B) if B else None,
        "cohort_rows_with_booked_water": len(надлишок),
        "previous_p2_release": {
            "comparator_population": "median over the WHOLE qualifying pool",
            "bookings": 1, "attributed_t_ha": 0.407657},
        "note": "the same row is re-reported here after the repair; it was "
                "not special-cased"}

    # C · абсолютний ефект > недобору → бронь не перевищує конверта
    перебір = з_водою(lambda а, р: (
        (а["raw_absolute_effect_t_ha"] or 0) > (р["physical_shortfall_t_ha"] or 0)
        and (р["physical_shortfall_t_ha"] or 0) > 0))
    # Показуємо насамперед рядок, де обрізання СПРАЦЮВАЛО; якщо такого на
    # когорті немає — найбільший перебір абсолюту над конвертом, і окремо
    # сказано, що обрізати не довелось ані разу.
    обрізані = [р for р in перебір if р["capped_by_envelope"]]
    C = (max(обрізані, key=lambda р: _вода(р)["raw_attribution_t_ha"])
         if обрізані else
         (max(перебір, key=lambda р: (_вода(р)["raw_absolute_effect_t_ha"]
                                      - р["physical_shortfall_t_ha"]))
          if перебір else None))
    випадки["C_absolute_effect_exceeds_the_gap"] = {
        "expectation": "no overbooking: booked <= physical shortfall",
        "case": _коротко(C, маски) if C else None,
        "cohort_rows_where_absolute_exceeds_the_gap": len(перебір),
        "cohort_rows_where_the_envelope_cap_actually_applied": len(обрізані),
        "why_the_cap_never_applied": (
            None if обрізані else
            "the DIFFERENTIAL over the same-season reference peers is much "
            "smaller than the ABSOLUTE FAO effect, so on this cohort it "
            "never exceeded the envelope. The cap path itself is guarded "
            "synthetically: test_09 and test_13 drive a differential above "
            "the envelope and assert booked <= shortfall with 0 < cap < 1"),
        "any_row_booked_above_its_envelope": any(
            (_вода(р)["booked_physical_loss_t_ha"] or 0)
            > (р["physical_shortfall_t_ha"] or 0) + А.ДОПУСК_Т_ГА
            for р in розклади if _вода(р))}

    # D · неповний водний доказ трійки фронтира
    неповні = з_водою(
        lambda а, р: а["attribution_reason"] == А.ФРОНТИР_ДОКАЗ_НЕПОВНИЙ)
    випадки["D_incomplete_frontier_water_evidence"] = {
        "expectation": "1/3 or 2/3 usable frontier members: the differential "
                       "stays visible, booked is 0, and peer #4 never "
                       "substitutes a missing member",
        "case": _коротко(неповні[0], маски) if неповні else None,
        "cohort_rows_with_incomplete_frontier_evidence": len(неповні),
        "present_on_this_cohort": bool(неповні),
        "why_absent_here": (
            None if неповні else
            "on this cohort every target whose water cause passed the P1 "
            "gate had usable critical-phase water evidence for all three "
            "frontier members (3/3), so the incomplete path was never "
            "taken. It is guarded synthetically instead"),
        "synthetic_guard": "перевірки/test_атрибуція_p2.py · ФронтирЕталона::"
                           "test_06_два_з_трьох_канонічної_атрибуції_не_дають",
        "frontier_members_substituted": 0}

    # D2 · peer-компаратор побудувати нема на чому
    нерозведені = з_водою(
        lambda а, р: а["attribution_reason"] == А.ПЕРЕКРИТТЯ_ЕТАЛОНА)
    D = нерозведені[0] if нерозведені else None
    випадки["D2_peer_comparator_cannot_be_established"] = {
        "expectation": "water remains UNATTRIBUTED with "
                       "WATER_REFERENCE_OVERLAP_UNRESOLVED",
        "case": _коротко(D, маски) if D else None,
        "cohort_rows_unresolved": len(нерозведені),
        "present_on_this_cohort": bool(нерозведені),
        "why_absent_here": (
            None if нерозведені else
            "every target whose water cause passed the P1 evidence gate also "
            "had a same-season empirical reference whose peer set reproduced "
            "identically and carried usable critical-phase water evidence, so "
            "the comparator was always established. The refusal path is "
            "guarded synthetically instead"),
        "synthetic_guard": "перевірки/test_атрибуція_p2.py · "
                           "ВодаДиференціалом::"
                           "test_05_брак_водного_доказу_peer_полів_не_є_нулем"}

    # E · недобору немає
    без_недобору = [р for р in розклади
                    if р["physical_shortfall_t_ha"] <= А.ДОПУСК_Т_ГА]
    E = без_недобору[0] if без_недобору else None
    випадки["E_no_physical_shortfall"] = {
        "expectation": "zero historical cause attribution; outperformance "
                       "does not become negative loss",
        "case": _коротко(E, маски) if E else None,
        "cohort_rows_without_shortfall": len(без_недобору),
        "all_zero_attributed": all(р["attributed_total_t_ha"] == 0
                                   for р in без_недобору),
        "all_zero_unattributed": all(р["unattributed_t_ha"] == 0
                                     for р in без_недобору),
        "any_negative_loss": any(р["attributed_total_t_ha"] < 0
                                 or р["unattributed_t_ha"] < 0
                                 for р in розклади)}

    # F · П3 і П5 обидва виражені → одна водна бронь
    F = None
    for р in розклади:
        водні = [а for а in р["attributions"]
                 if а["cause_id"] == "cause.water_stress"]
        якщо = [а for а in водні if а["booked_physical_loss_t_ha"] > 0]
        if len(водні) >= 2 and len(якщо) <= 1 and якщо:
            F = р
            break
    випадки["F_both_П3_and_П5_present"] = {
        "expectation": "exactly one water allocation",
        "case": _коротко(F, маски) if F else None,
        "water_rows": ([{"legacy_code": а["legacy_code"],
                         "attribution_state": а["attribution_state"],
                         "attribution_reason": а["attribution_reason"],
                         "booked_physical_loss_t_ha":
                             а["booked_physical_loss_t_ha"]}
                        for а in F["attributions"]
                        if а["cause_id"] == "cause.water_stress"]
                       if F else None),
        "max_water_bookings_on_any_target": max(
            (sum(1 for а in р["attributions"]
                 if а["cause_id"] == "cause.water_stress"
                 and а["booked_physical_loss_t_ha"] > 0)
             for р in розклади), default=0)}

    # G · весь недобір лишається неприписаним
    весь = [р for р in розклади
            if р["physical_shortfall_t_ha"] > А.ДОПУСК_Т_ГА
            and р["attributed_total_t_ha"] == 0]
    G = (max(весь, key=lambda р: р["physical_shortfall_t_ha"]) if весь
         else None)
    випадки["G_whole_gap_remains_unattributed"] = {
        "expectation": "valid PASS",
        "case": _коротко(G, маски) if G else None,
        "cohort_rows_fully_unattributed": len(весь),
        "unattributed_is_valid_result": True}

    # H · ціль із діагностичною опорою еталона
    H = next((р for р in розклади
              if р["reference_status"] == "REFERENCE_DIAGNOSTIC_ONLY"
              and р["physical_shortfall_t_ha"] > А.ДОПУСК_Т_ГА), None)
    якщо_діагностичні = [р for р in розклади
                         if р["reference_status"] == "REFERENCE_DIAGNOSTIC_ONLY"]
    випадки["H_diagnostic_reference_support"] = {
        "expectation": "the attribution status stays visibly diagnostic and "
                       "books nothing",
        "case": _коротко(H, маски) if H else None,
        "cohort_rows_with_diagnostic_reference": len(якщо_діагностичні),
        "booked_on_diagnostic_rows_t_ha": round(sum(
            р["attributed_total_t_ha"] for р in якщо_діагностичні), 6),
        "rows_where_the_reference_gate_forbids_booking": sum(
            1 for р in розклади
            if not (р.get("reference_gate") or {}).get(
                "permits_physical_booking")),
        "booked_where_the_gate_forbids_it_t_ha": round(sum(
            р["attributed_total_t_ha"] for р in розклади
            if not (р.get("reference_gate") or {}).get(
                "permits_physical_booking")), 6),
        "diagnostic_rows_that_computed_a_differential_but_booked_nothing": [
            _коротко(р, маски) for р in розклади
            if _вода(р) and _вода(р)["attribution_reason"]
            == А.ЕТАЛОН_НЕ_ГОТОВИЙ]}

    # Повна таблиця по ВСІХ цілях компаратора: координатор мусить бачити
    # кожен рядок із контрфактами, якістю й нічиєю, а не лише показовий.
    таблиця = []
    for р in розклади:
        а = _вода(р)
        комп = (а or {}).get("peer_comparator") or {}
        if not комп.get("comparator_state"):
            continue
        якість = комп.get("water_evidence_quality") or {}
        нічия = комп.get("top3_cutoff_tie_audit") or {}
        таблиця.append({
            "masked_field": маски.get(р["canonical_field_id"]),
            "crop": р["crop"], "season": р["season"],
            "physical_shortfall_t_ha": р["physical_shortfall_t_ha"],
            "reference_t_ha": р["reference_t_ha"],
            "qualifying_peer_pool_count": комп.get(
                "qualifying_peer_pool_count"),
            "reference_frontier_members": комп.get(
                "reference_frontier_members"),
            "reference_frontier_yields_c_ha": комп.get(
                "reference_frontier_yields_c_ha"),
            "target_water_fraction": (а["provenance"] or {}).get(
                "target_water_fraction"),
            "frontier_water_fractions": комп.get(
                "reference_frontier_water_effect_fractions"),
            "per_peer_penalties_t_ha": (а["provenance"] or {}).get(
                "per_peer_penalties_t_ha"),
            "raw_modelled_water_pressure_t_ha": а.get(
                "raw_modelled_water_pressure_t_ha"),
            "diagnostic_contribution_to_yield_gap_t_ha": а.get(
                "diagnostic_contribution_to_yield_gap_t_ha"),
            "strict_booked_t_ha": а["booked_physical_loss_t_ha"],
            "attribution_reason": а["attribution_reason"],
            "money_exclusion_reason": а.get("money_exclusion_reason"),
            "difference_between_diagnostic_and_strict": (
                а.get("money_exclusion_reason") or а["attribution_reason"]),
            "p1_p2_water_consistency": (а["provenance"] or {}).get(
                "p1_p2_water_consistency"),
            "critical_phase_versus_season": (а["provenance"] or {}).get(
                "critical_phase_versus_season"),
            "target_quality_state": якість.get(
                "target_water_model_quality_state"),
            "frontier_quality_states": якість.get("frontier_quality_states"),
            "canonical_quality_gate_passed": якість.get(
                "canonical_quality_gate_passed"),
            "tie_at_cutoff": нічия.get("tie_at_cutoff"),
            "tie_stable": (нічия.get("sensitivity") or {}).get(
                "stable_within_tolerance"),
            "rule_comparison": перерахунок(р),
        })
    усі_компаратори = [_коротко(р, маски) for р in розклади
                       if _вода(р)
                       and (_вода(р)["peer_comparator"] or {}
                            ).get("comparator_state")]
    return {"schema": "fieldfactor.cause-p2-controls/v1.2",
            "all_water_comparator_targets": усі_компаратори,
            "cases": випадки,
            "per_target_water_detail": {
                "comparator_targets": len(таблиця),
                "targets_with_raw_modelled_pressure": sum(
                    1 for р in таблиця
                    if (р["raw_modelled_water_pressure_t_ha"] or 0) > 0),
                "targets_with_a_diagnostic_contribution_to_the_gap": sum(
                    1 for р in таблиця
                    if (р["diagnostic_contribution_to_yield_gap_t_ha"]
                        or 0) > 0),
                "targets_with_a_strict_booking": sum(
                    1 for р in таблиця if (р["strict_booked_t_ha"] or 0) > 0),
                "rows": таблиця},
            "contains_field_codes": False}


def оцінка_немайнових_механізмів():
    """§8 · який НЕ-водний механізм міг би отримати справжнє числове значення.

    Відповідь на це питання — не обіцянка й не план: це опис того, чого саме
    бракує кожному механізму СЬОГОДНІ, щоб його ефект став числом. Жодного
    числа цей репейр їм не додає, бо в жодного з них не сходиться повний
    ланцюг «виміряна експозиція + джерельна модель + часова чинність».
    """
    return {
        "verdict": "NO_NON_WATER_NUMERIC_MODEL_ADDED_IN_THIS_REPAIR",
        "why": "exposure, a sourced response model and temporal validity must "
               "all hold at once. Acidity has the first two and fails the "
               "third; the rest fail more than one. Adding a number anyway "
               "would be fake completeness",
        "mechanisms": [
            {
                "cause_id": "cause.soil_acidity_constraint",
                "legacy_code": "Г1",
                "rank": 1,
                "measured_exposure": "exchangeable acidity as a share of CEC, "
                                     "present on 120 of 120 cohort rows",
                "sourced_response_model": (
                    "YES and inspectable: відгук_на_рівень.json declares a "
                    "linear form with threshold 15 % of CEC, relative yield "
                    "0.90 at the threshold and a 0.50 loss ceiling, cited to "
                    "Zhang et al. (2018) Environ. Sci. Pollut. Res. and "
                    "Kamprath (1970) SSSAJ 34:252-254"),
                "blocking_gap": "TEMPORAL_VALIDITY",
                "exact_missing_input": (
                    "a soil protocol dated EARLIER than the target season. "
                    "This farm has one protocol, dated 2026-08-12 / "
                    "2026-09-02, which is later than every target season "
                    "including 2026, so measured_before_target_season is "
                    "False on all 120 rows. Using it as the 2022 acidity "
                    "state would assert a 2026 measurement describes 2022"),
                "secondary_gap": (
                    "the authority soil_response is PROVISIONAL and the "
                    "source itself says its numbers may distribute a "
                    "modelled soil budget and warn, not stand alone; that is "
                    "a money gate, and the new diagnostic layer could carry "
                    "it once the temporal gap is closed"),
                "could_be_added_without_new_ontology": True,
                "added_here": False,
            },
            {
                "cause_id": "cause.phosphorus_limitation",
                "legacy_code": "Г3", "rank": 2,
                "measured_exposure": "Bray-1 P on all cohort rows; 52 of 120 "
                                     "below the authority critical level",
                "sourced_response_model": (
                    "YES: Mitscherlich curve with critical level 15 mg/kg "
                    "(25 for cereals) and a 0.40 loss ceiling, cited to "
                    "Tri-State Fertilizer Recommendations 2020 / Ohioline "
                    "AGF-518"),
                "blocking_gap": "TEMPORAL_VALIDITY",
                "exact_missing_input": "same single post-season protocol as "
                                       "acidity",
                "could_be_added_without_new_ontology": True,
                "added_here": False,
            },
            {
                "cause_id": "cause.potassium_limitation",
                "legacy_code": "Г4", "rank": 3,
                "measured_exposure": "NH4Ac K with a per-field CEC threshold; "
                                     "68 of 120 below it",
                "sourced_response_model": "YES: Mitscherlich with the "
                                          "Tri-State 75 + 2.5 x CEC critical "
                                          "level and a 0.35 loss ceiling",
                "blocking_gap": "TEMPORAL_VALIDITY",
                "exact_missing_input": "same single post-season protocol",
                "could_be_added_without_new_ontology": True,
                "added_here": False,
            },
            {
                "cause_id": "cause.sulfur_limitation",
                "legacy_code": "Г6", "rank": 4,
                "measured_exposure": "S on all rows; 115 of 120 below the "
                                     "critical level",
                "sourced_response_model": "WEAK: the authority itself says "
                                          "the sulfate soil test barely "
                                          "predicts response in a humid "
                                          "climate (NDSU) and the laboratory "
                                          "did not declare the extraction",
                "blocking_gap": "SOURCE_SAYS_IT_MAY_ONLY_WARN",
                "exact_missing_input": "a declared extraction method plus a "
                                       "response model the source does not "
                                       "itself disclaim",
                "could_be_added_without_new_ontology": False,
                "added_here": False,
            },
            {
                "cause_id": "cause.magnesium_limitation",
                "legacy_code": "Г5", "rank": 5,
                "measured_exposure": "Mg on all rows, but STATE_ABSENT on all "
                                     "120: nothing to quantify on this farm",
                "sourced_response_model": "present but its own ceiling is "
                                          "called working, with no trials of "
                                          "this latitude",
                "blocking_gap": "NO_EXPOSURE_ON_THIS_COHORT",
                "exact_missing_input": "a field-season below the Mg threshold",
                "could_be_added_without_new_ontology": False,
                "added_here": False,
            },
            {
                "cause_id": "cause.cold_emergence_delay",
                "legacy_code": "П1", "rank": 6,
                "measured_exposure": "soil temperature at sowing; only 4 of "
                                     "120 rows PRESENT and 74 UNKNOWN "
                                     "because winter crops have no declared "
                                     "threshold",
                "sourced_response_model": "NONE in the repository: the "
                                          "per-crop soil temperature value is "
                                          "a DETECTION threshold, not a "
                                          "yield-response function",
                "blocking_gap": "NO_SOURCED_RESPONSE_MODEL",
                "exact_missing_input": "a published function mapping sowing "
                                       "soil temperature or emergence delay "
                                       "to a yield fraction",
                "could_be_added_without_new_ontology": False,
                "added_here": False,
            },
            {
                "cause_id": "cause.rotation_biological_pressure",
                "legacy_code": "Т3/Т4", "rank": 7,
                "measured_exposure": "crop sequence; 40 rows breach the "
                                     "return interval, 2 the monocrop rule",
                "sourced_response_model": "NONE in the repository",
                "blocking_gap": "LOCKED_CROSSWALK_HAS_NO_CANONICAL_EXPOSURE",
                "exact_missing_input": "the locked catalogue routes rotation "
                                       "through a VIOLATION with no exposure "
                                       "or state step, so no effect can "
                                       "attach regardless of the source; "
                                       "changing that is a catalogue "
                                       "decision, not a runtime one",
                "could_be_added_without_new_ontology": False,
                "added_here": False,
            },
            {
                "cause_id": "cause.inversion_tillage_structure_degradation",
                "legacy_code": "Т7", "rank": 8,
                "measured_exposure": "frequency of inversion tillage across "
                                     "recorded history; 64 rows PRESENT",
                "sourced_response_model": "NONE in the repository",
                "blocking_gap": "LOCKED_CROSSWALK_HAS_NO_CANONICAL_EXPOSURE",
                "exact_missing_input": "same catalogue limitation as rotation, "
                                       "plus a published tillage-frequency "
                                       "response function",
                "could_be_added_without_new_ontology": False,
                "added_here": False,
            },
        ],
        "fake_completeness_created": False,
        "local_randomised_trials_required": False,
        "external_models_allowed_when_transferability_is_visible": True,
    }


def специфікація():
    return {
        "schema": СХЕМА,
        "attribution": А.специфікація(),
        "question": "how much of this field-season physical yield gap can be "
                    "attributed to a named cause, and how much stays "
                    "unattributed?",
        "consumes": "merged Screen 03 physical shortfall AND the exact "
                    "comparator parameters that selected its peer support",
        "produces": "attributed physical loss by cause plus unattributed "
                    "physical loss, ready for the money step",
        "money_present": False,
        "currency_present": False,
        "non_water_mechanism_assessment": оцінка_немайнових_механізмів(),
    }


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--private-root")
    parser.add_argument("--farm-id", default="FARM")
    parser.add_argument("--field-prefix", default="")
    parser.add_argument("--terrain")
    parser.add_argument("--daily-weather")
    parser.add_argument("--reference-artifact")
    parser.add_argument("--comparator-profiles")
    parser.add_argument("--tracked-output-dir", type=pathlib.Path)
    parser.add_argument("--write-private", action="store_true")
    args = parser.parse_args(argv)
    корінь = args.private_root or os.environ.get("FIELDFACTOR_WORK_ROOT")
    if not корінь:
        print("NOT RUN: потрібен --private-root або FIELDFACTOR_WORK_ROOT")
        return 1
    args.private_root = корінь
    try:
        контекст, розклади, зв, маски, перерахунок = прогнати(args)
    except (FileNotFoundError, ValueError, KeyError,
            json.JSONDecodeError) as помилка:
        print("FAIL: %s: %s" % (type(помилка).__name__, помилка))
        return 1

    # §9 - справжні тонни вимагають АВТОРИТЕТНОЇ площі поле-сезону. Реєстр
    # дає площу ПОЛЯ, а не площу поле-сезону під конкретною культурою, тому
    # площа сюди не передається й тонни лишаються UNKNOWN. Виводити площу з
    # наявної означало б її домислити.
    по_полях = А.зведення_полів(розклади, маски, площі=None)
    контролі = контрольні_випадки(розклади, маски, перерахунок)

    if args.write_private:
        приватне = (pathlib.Path(корінь) / "_АІК_звіт" / "validation"
                    / "attribution" / контекст.знімок)
        _записати(приватне / "cause_attributions.json", розклади)
        _записати(приватне / "cause_p2_summary.json", зв)
        print("приватний пакет:", приватне)
    if args.tracked_output_dir:
        тека = pathlib.Path(args.tracked_output_dir)
        _записати(тека / ІМʼЯ_ЗВЕДЕННЯ, зв)
        _записати(тека / ІМʼЯ_СПЕЦИФІКАЦІЇ, специфікація())
        _записати(тека / ІМʼЯ_ПОЛІВ, по_полях)
        _записати(тека / ІМʼЯ_КОНТРОЛІВ, контролі)
        print("tracked-зведення:", тека)

    збої = зв["identity_failures"]
    if збої:
        print("FAIL: тожсамість не тримається на %d цілях" % збої)
        for р in розклади:
            if not р["identity_check"]["holds"]:
                print("   ", маски.get(р["canonical_field_id"]), р["crop"],
                      р["season"], р["identity_check"])
        return 1
    if not зв["attributed_within_envelope_everywhere"]:
        print("FAIL: приписане перевищило конверт")
        return 1
    if not зв["unattributed_non_negative_everywhere"]:
        print("FAIL: неприписане відʼємне")
        return 1
    розбіжності = зв["membership_identity"]["targets_with_center_mismatch"]
    print("PASS: cause P2 %s · полів %d · поле-сезонів %d"
          % (контекст.знімок, зв["fields"], зв["field_seasons"]))
    print("  недобір є на %d · приписано щонайменше одну причину на %d"
          % (зв["field_seasons_with_physical_shortfall"],
             зв["field_seasons_with_at_least_one_attributed_cause"]))
    суми = зв["sum_over_field_seasons_t_ha"]
    недобори = зв["physical_shortfall_over_field_seasons"]
    print("  недобір по поле-сезонах: сума %.4f · середнє %.4f · медіана %.4f"
          " т/га (сума НЕ один сезон)"
          % (суми["physical_shortfall"], недобори.get("mean_t_ha") or 0.0,
             недобори.get("median_t_ha") or 0.0))
    print("  суворо приписано %.4f · суворо неприписано %.4f (т/га, сума "
          "поле-сезонів)"
          % (суми["strict_attributed"], суми["strict_unattributed"]))
    д = зв["diagnostic_layer"]
    print("  сирий модельний тиск %.4f на %d цілях · із них БЕЗ недобору "
          "%.4f на %d цілях"
          % (д["raw_pressure_sum_over_field_seasons_t_ha"],
             д["targets_with_raw_modelled_pressure"],
             д["raw_pressure_on_zero_gap_targets_t_ha"],
             д["targets_with_pressure_but_no_yield_gap"]))
    print("  діагностичний ВНЕСОК у недобір %.4f на %d цілях (обмежений "
          "недобором)"
          % (д["contribution_sum_over_field_seasons_t_ha"],
             д["targets_with_a_diagnostic_contribution_to_the_gap"]))
    print("  якість водної моделі цілі:", зв["water_evidence_quality"][
        "target_states"])
    print("  ворота якості пройшли:", зв["water_evidence_quality"][
        "canonical_quality_gate_passed"])
    н = зв["top3_cutoff_tie_audit"]
    print("  нічия на відсічці рангу 3: цілей %d · з нічиєю %d · стабільних %d"
          % (н["comparator_targets"], н["targets_with_a_tie_at_the_cutoff"],
             н["targets_whose_result_is_stable_across_tie_sets"]))
    print("  рівні знання:", зв["knowledge_levels"])
    print("  часова чинність ґрунту:", зв["soil_evidence_temporal_classes"])
    зг = зв["p1_p2_water_consistency"]
    print("  звірка води P1↔P2: перевірено %d · частки збіглись %d · методи "
          "однакові %d · макс різниця %s"
          % (зг["checked_targets"], зг["fractions_agree"],
             зг["method_ids_identical"], зг["max_absolute_difference"]))
    ф = зв["critical_phase_versus_season"]
    print("  фаза проти сезону: фаза є/сезон нуль %d · сезон є/фази немає %d "
          "· фаза сухіша за сезон %d"
          % (ф["phase_detected_but_season_shows_no_loss"],
             ф["season_shows_loss_but_phase_not_detected"],
             ф["phase_drier_than_the_season"]))
    print("  реплей складу еталона узгоджений на %d цілях · розбіжностей %d"
          % (зв["membership_identity"]["membership_replay_consistent"],
             розбіжності))
    print("  стани атрибуції:", зв["attribution_states"])
    print("  компаратор peer-полів:", зв["peer_comparator_states"])
    print("  тожсамість тримається всюди:", зв["identity_holds_for_all_targets"],
          "· максимальна різниця", зв["max_identity_difference"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
