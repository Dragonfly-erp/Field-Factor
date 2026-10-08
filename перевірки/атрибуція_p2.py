# -*- coding: utf-8 -*-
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
import subprocess
import sys

КОРІНЬ_ПАКЕТА = pathlib.Path(__file__).resolve().parents[1]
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
    шлях = pathlib.Path(__file__).with_name("y0_factual_data_truth.py")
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
    """Позиція поля в реєстрі, від 1. Кодів полів у tracked-виході не буває."""
    return {поле: і + 1 for і, поле in enumerate(sorted(контекст.поля))}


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
    розклади, записи_p1 = [], []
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
        розклади.append(А.атрибуція_цілі(
            запис, контекст, згорток, склад, ціль,
            ворота_артефакту(сезони_артефакту.get(ключ)), маски))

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
    return контекст, розклади, зв, маски


def _тожсамість_прогону(розклади):
    """Скільки цілей довели, що їхній склад — той самий, що в еталона."""
    усі = [р["reference_peer_membership"] for р in розклади]
    доведені = [м for м in усі if м.get("membership_proven_identical")]
    з_розбіжністю = [м for м in усі
                     if м.get("peer_field_count")
                     and not _центри_зійшлись(м)]
    return {
        "targets": len(усі),
        "membership_proven_identical": len(доведені),
        "targets_without_a_peer_set": sum(1 for м in усі
                                          if not м.get("peer_field_count")),
        "targets_with_center_mismatch": len(з_розбіжністю),
        "mismatch_examples": [
            (м.get("membership_identity") or {}).get("mismatches")
            for м in з_розбіжністю[:3]],
        "rule": "reproduced empirical centers and peer count must equal the "
                "values stored in the merged reference artifact",
    }


def _центри_зійшлись(м):
    return ((м.get("membership_identity") or {}).get("centers_match") is True)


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
            "raw_absolute_effect_t_ha": а["raw_absolute_effect_t_ha"],
            "reference_peer_effect_t_ha": а["reference_peer_effect_t_ha"],
            "differential_effect_t_ha": а["differential_effect_t_ha"],
            "raw_attribution_t_ha": а["raw_attribution_t_ha"],
            "booked_physical_loss_t_ha": а["booked_physical_loss_t_ha"],
            "attribution_state": а["attribution_state"],
            "attribution_reason": а["attribution_reason"],
            "overlap_state": а["overlap_state"],
            "cap_factor": а["cap_factor"],
            "capped_by_envelope": а["capped_by_envelope"],
            "target_water_fraction": (а["provenance"] or {}).get(
                "target_water_fraction"),
            "peer_water_fraction": (а["provenance"] or {}).get(
                "peer_water_fraction"),
            "comparator_state": комп.get("comparator_state"),
            "peer_fields_in_reference_support": комп.get(
                "peer_fields_in_reference_support"),
            "peer_fields_with_usable_water_evidence": комп.get(
                "peer_fields_with_usable_water_evidence"),
            "peer_water_evidence_coverage": комп.get(
                "peer_water_evidence_coverage"),
        },
        "attributed_total_t_ha": р["attributed_total_t_ha"],
        "unattributed_t_ha": р["unattributed_t_ha"],
        "identity_holds": р["identity_check"]["holds"],
        "membership_proven_identical": р["reference_peer_membership"].get(
            "membership_proven_identical"),
    }


def контрольні_випадки(розклади, маски):
    """§14 · A–H на справжніх поле-роках когорти, з масками замість кодів."""

    def з_водою(умова):
        return [р for р in розклади
                if _вода(р) and умова(_вода(р), р)]

    випадки = {}

    # A · ціль і peer-поля під схожим стресом → диференціал малий / нульовий
    схожі = з_водою(lambda а, р: (
        а["raw_absolute_effect_t_ha"] is not None
        and (а["raw_absolute_effect_t_ha"] or 0) > 0
        and а["attribution_reason"] == А.БЕЗ_НАДЛИШКУ))
    A = (max(схожі, key=lambda р: _вода(р)["raw_absolute_effect_t_ha"])
         if схожі else None)
    випадки["A_target_and_peers_similarly_stressed"] = {
        "expectation": "absolute FAO water loss may be large, but the "
                       "differential attribution is zero",
        "case": _коротко(A, маски) if A else None,
        "cohort_rows_with_no_excess_over_peers": len(схожі)}

    # B · ціль істотно сухіша за peer-полів → додатна атрибуція
    надлишок = з_водою(lambda а, р: а["attribution_state"] == А.ЗАБРОНОВАНО)
    B = (max(надлишок, key=lambda р: _вода(р)["booked_physical_loss_t_ha"])
         if надлишок else None)
    випадки["B_target_materially_more_stressed_than_peers"] = {
        "expectation": "positive water attribution",
        "case": _коротко(B, маски) if B else None,
        "cohort_rows_with_booked_water": len(надлишок)}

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

    # D · peer-компаратор побудувати нема на чому
    нерозведені = з_водою(
        lambda а, р: а["attribution_reason"] == А.ПЕРЕКРИТТЯ_ЕТАЛОНА)
    D = нерозведені[0] if нерозведені else None
    випадки["D_peer_comparator_cannot_be_established"] = {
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

    return {"schema": "fieldfactor.cause-p2-controls/v1.0",
            "cases": випадки,
            "contains_field_codes": False}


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
        контекст, розклади, зв, маски = прогнати(args)
    except (FileNotFoundError, ValueError, KeyError,
            json.JSONDecodeError) as помилка:
        print("FAIL: %s: %s" % (type(помилка).__name__, помилка))
        return 1

    по_полях = А.зведення_полів(розклади, маски)
    контролі = контрольні_випадки(розклади, маски)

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
    print("  недобір усього %.4f т/га · приписано %.4f · неприписано %.4f"
          % (зв["total_physical_shortfall_t_ha"], зв["total_attributed_t_ha"],
             зв["total_unattributed_t_ha"]))
    print("  склад еталона доведено тожсамим на %d цілях · розбіжностей %d"
          % (зв["membership_identity"]["membership_proven_identical"],
             розбіжності))
    print("  стани атрибуції:", зв["attribution_states"])
    print("  компаратор peer-полів:", зв["peer_comparator_states"])
    print("  тожсамість тримається всюди:", зв["identity_holds_for_all_targets"],
          "· максимальна різниця", зв["max_identity_difference"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
