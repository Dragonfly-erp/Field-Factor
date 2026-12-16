# -*- coding: utf-8 -*-
# ЗАМОРОЖЕНО (аудит 15.12.2026, слово Власника «один мозок»): поза робочим шляхом мозку поля. Не розвивати й не підключати до мозку; не видаляти. Рішення — в Е4 (docs/КАРТА_ОДНОГО_МОЗКУ.md).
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
import hashlib
import re
import importlib.util
import json
import os
import pathlib
import subprocess
import sys

КОРІНЬ_ПАКЕТА = next(п for п in pathlib.Path(__file__).resolve().parents if (п / "app" / "core").is_dir() and (п / "перевірки").is_dir())
if str(КОРІНЬ_ПАКЕТА) not in sys.path:
    sys.path.insert(0, str(КОРІНЬ_ПАКЕТА))

from app.core import водний_баланс as ВБ  # noqa: E402
from app.core.еталон import джерела as ДЖ  # noqa: E402
from app.core.еталон import рушій as Р  # noqa: E402
from app.core import напрями as Н  # noqa: E402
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
НОСІЙ_ПРИЙНЯТОГО = "прийнятий_еталон.json"
# Один шлях на обох читачів: прогін і кеш API. Два визначення означали б,
# що кеш стежить за одним файлом, а авторитет береться з іншого.
ШЛЯХ_НОСІЯ_ПРИЙНЯТОГО = ("_АІК_звіт", "validation", "y4",
                         НОСІЙ_ПРИЙНЯТОГО)
ІМʼЯ_ЗВЕДЕННЯ = "SCREEN03_DIRECTIONS_SUMMARY.json"
ІМʼЯ_КОНТРАКТУ = "SCREEN03_API_CONTRACT.json"
ІМʼЯ_ПРИКЛАДУ = "SCREEN03_API_EXAMPLE.json"
ІМʼЯ_МАТРИЦІ = "SCREEN03_COVERAGE_MATRIX.json"


def _y0():
    шлях = КОРІНЬ_ПАКЕТА / "перевірки" / "y0_factual_data_truth.py"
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
    from app.core.release_identity import code_commit
    return code_commit(КОРІНЬ_ПАКЕТА)


# ГЕОГРАФІЯ ГОСПОДАРСТВА · ТІЛЬКИ НА ШЛЯХУ ТОЖСАМОСТІ.
#
# Назва села й бригади їдуть у git тільки прибраними. Але ховати їх за
# ІМЕНЕМ ключа всюди — помилка: `unit` у решті payload означає ОДИНИЦЮ
# ВИМІРУ, і таке маскування перетворювало `"unit": "t/ha"` водного ефекту
# на текст про підрозділ. Тому шлях указується точно.
ГЕОГРАФІЯ_ШЛЯХИ = {
    ("field_identity", "block"): "масив (прибрано з tracked-артефакту)",
    ("field_identity", "unit"): "підрозділ (прибрано з tracked-артефакту)",
}
# Одиниці виміру й інші наукові позначення НЕ маскуються ніде й нічим.
НАУКОВІ_КЛЮЧІ = frozenset({"unit", "units", "unit_of_measure"})


def замаскувати_глибоко(значення, мапа, farm_id=None,
                        географія=ГЕОГРАФІЯ_ШЛЯХИ):
    """Рекурсивно замінює справжні коди полів масками у ВСЬОМУ, що їде в git.

    НАВІЩО. Маска стоїть у `canonical_field_id`, але справжній код живе ще й
    усередині канонічних ідентифікаторів: `effect_claim_id` і
    `reference_profile_id` склеєні з коду поля. Для живого localhost це
    правильно — господарство дивиться на власні дані. Для tracked-артефакту
    це вивіз приватних даних, тому підміна кодів робиться по ВСІХ рядках.

    ЩО ЗБЕРІГАЄТЬСЯ НЕДОТОРКАНИМ. Одиниці виміру, назви показників, версії
    методів і будь-які інші наукові позначення. Географія прибирається
    тільки там, де вона справді географія — на шляху тожсамості поля.
    """
    пари = sorted(мапа.items(), key=lambda п: -len(п[0]))
    if farm_id:
        пари.append((str(farm_id), "господарство"))

    def рядок(с):
        for код, маска in пари:
            if код and код in с:
                с = с.replace(код, маска)
        return с

    def обійти(о, шлях=()):
        if isinstance(о, dict):
            вихід = {}
            for к, в in о.items():
                ключ = рядок(к) if isinstance(к, str) else к
                новий_шлях = шлях + (к,) if isinstance(к, str) else шлях
                підміна = (географія or {}).get(новий_шлях[-2:])
                if підміна is not None and isinstance(в, str):
                    вихід[ключ] = підміна
                else:
                    вихід[ключ] = обійти(в, новий_шлях)
            return вихід
        if isinstance(о, (list, tuple)):
            return [обійти(е, шлях) for е in о]
        return рядок(о) if isinstance(о, str) else о

    return обійти(значення)


# ЗАЯВИ ПРО ПРИВАТНІСТЬ · ОПИСУЮТЬ ТЕ, ЩО СПРАВДІ ЛЕЖИТЬ У ФАЙЛІ.
#
# Попередня заява казала «без сирих урожаїв», а приклад ніс фактичні
# врожаї поля по сезонах. Невірна заява про приватність гірша за її
# відсутність: читач перестає перевіряти.
ПРИВАТНІСТЬ_ЗВЕДЕННЯ = {
    "contains": "aggregate counts and distributions over the cohort, the API "
                "contract, and the count of fields — no per-field values",
    "does_not_contain": "field codes, field names, coordinates, per-field "
                        "yields, village or brigade names, private paths",
    "field_identity": "absent: this file carries no field-level rows at all",
}
ПРИВАТНІСТЬ_ПРИКЛАДУ = {
    "purpose": "one real field payload so the frontend can implement against "
               "the exact response shape",
    "field_identity": "masked registry position; the real canonical field "
                      "code, village and brigade are removed",
    "contains": "for ONE field and ONE season: actual and reference yield in "
                "t/ha, the nine direction payloads with their evidence, and "
                "soil and management values of that field-season",
    "minimised": "only one of this field's seasons is kept; the live API "
                 "returns every season",
    "why_these_values_remain": "the response shape cannot be demonstrated "
                               "without real values in it, and the project "
                               "rule that governs tracked files is the field "
                               "code, which is masked here",
    "guard": "перевірки/дані_в_git.py --файл must pass on this file",
}


def звузити_приклад(payload, сезонів=1):
    """Мінімізація: форма повна, а полезначень у git їде якнайменше.

    Фронтендові потрібна ТОЧНА форма відповіді, а не вся історія поля. Тому
    в tracked-прикладі лишається один сезон: девʼять напрямів, знакове
    відхилення й атрибуція в ньому ті самі, що віддає живий API.
    """
    вихід = dict(payload)
    усі = list(вихід.get("seasons") or ())
    вихід["seasons"] = усі[:сезонів]
    вихід["seasons_in_this_artifact"] = len(вихід["seasons"])
    вихід["seasons_available_from_the_api"] = len(усі)
    вихід["artifact_is_minimised"] = len(вихід["seasons"]) < len(усі)
    return вихід


def позначити_маскованим(payload):
    """Артефакт каже сам, що в ньому маска, а не справжня тожсамість.

    Інакше читач бачить `masked: false` поряд із замаскованою назвою й не
    знає, якому з двох тверджень вірити.
    """
    вихід = dict(payload)
    тожсамість = dict(вихід.get("field_identity") or {})
    тожсамість["masked"] = True
    тожсамість["masking_scope"] = ("tracked validation artifact only: the "
                                   "live API returns the real canonical "
                                   "field identity")
    вихід["field_identity"] = тожсамість
    вихід["identity_is_masked_for_git"] = True
    return вихід


def _записати(шлях, значення):
    шлях = pathlib.Path(шлях)
    шлях.parent.mkdir(parents=True, exist_ok=True)
    шлях.write_text(json.dumps(значення, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")


def маски(контекст):
    """Позиція поля в реєстрі (`fields_all.json`), від 1 — одна функція `маска_поля` (Д.6).

    Кодів полів у tracked-виході не буває; посилання API за маскою веде на те саме поле, що «поле №N
    бази» в документах."""
    from app.core import маска_поля

    return маска_поля.підписи(контекст.поля)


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


def _знімок_ухвалений_у_проєкті():
    """The private carrier is a POINTER, never an authority of its own.

    An arbitrary JSON declaring this run's own fingerprint must NOT turn
    a provisional diagnostic into accepted Y4 monetary authority. The
    owner-approved, versioned Y4 summary is the trust anchor. Updating
    that anchor requires the separate owner-approved canonical Y4 path.
    """
    шлях = (КОРІНЬ_ПАКЕТА / "docs" / "validation" /
            "yield-reference" / "y4" / "Y4_REFERENCE_SUMMARY.json")
    try:
        підсумок = json.loads(шлях.read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return None
    відпечаток = підсумок.get("data_snapshot_id")
    авторитети = підсумок.get("authority") or ()
    if not isinstance(відпечаток, str) or not відпечаток.startswith("еталон-"):
        return None
    if not isinstance(авторитети, list) or not all(
            ід in авторитети for ід in ("DEC-030", "DEC-031", "DEC-032")):
        return None
    return відпечаток


def правило_постійного_прийняття():
    """Версійоване правило Власника DEC-058 → id рішення носія або None.

    Еталон завжди рахується на актуальних даних господарства: підписаний
    перерахунок програми сам записує прийняття нового знімка. Це правило
    живе у версійованому файлі поруч із підсумком Y4 — приватний носій не
    може сам його вигадати, а без файла правила постійне прийняття не діє.
    """
    шлях = (КОРІНЬ_ПАКЕТА / "docs" / "validation" /
            "yield-reference" / "y4" / "Y4_STANDING_ACCEPTANCE_RULE.json")
    try:
        правило = json.loads(шлях.read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return None
    if not isinstance(правило, dict) or правило.get("decision_id") != "DEC-058":
        return None
    рішення = правило.get("carrier_decision_id")
    return рішення if isinstance(рішення, str) and рішення else None


def перевірити_постійне_прийняття(farm_id, контекст, y4_file, comparator_file,
                                  запис_приймання):
    """DEC-058: прийняття, записане підписаним перерахунком, — лише якщо
    файли, джерела й код рівно ті, на яких перерахунок його записав."""
    from app.core.атоми import перерахунок as ПР
    запис = запис_приймання if isinstance(запис_приймання, dict) else {}
    рішення = правило_постійного_прийняття()
    рішення_ok = bool(рішення and запис.get("accepted_decision") == рішення)
    farm_ok = bool(farm_id and запис.get("farm_id") == farm_id)
    identity_ok = bool(запис.get("accepted_snapshot_id")
                       and запис.get("accepted_snapshot_id") == getattr(контекст, "знімок", None))
    file_hashes_ok = bool(
        запис.get("accepted_reference_artifact_sha256")
        and _sha256_байти_файлу(y4_file) == запис["accepted_reference_artifact_sha256"]
        and запис.get("accepted_comparator_profiles_sha256")
        and _sha256_байти_файлу(comparator_file) == запис["accepted_comparator_profiles_sha256"])
    записані = запис.get("source_state_sha256") or {}
    живі = getattr(контекст, "стан_джерел", {}) or {}
    wrong_inputs = [к for к, sha in записані.items()
                    if not sha or (живі.get(к) or {}).get("sha256") != sha]
    sources_ok = bool(записані) and not wrong_inputs
    code_ok = bool(запис.get("accepted_calculation_code_sha256")
                   and запис["accepted_calculation_code_sha256"] == ПР.відпечаток_коду())
    verified = bool(рішення_ok and farm_ok and identity_ok and file_hashes_ok
                    and sources_ok and code_ok)
    return {
        "original_y4_reference_verified": verified,
        "acceptance_path": "STANDING_RULE_DEC_058_SIGNED_RECALCULATION",
        "standing_rule_present": bool(рішення),
        "farm_matches_acceptance": farm_ok,
        "accepted_snapshot_matches_source": identity_ok,
        "reference_and_comparator_bytes_match_recorded_digests": file_hashes_ok,
        "source_state_sha256_mismatch_count": len(wrong_inputs),
        "calculation_code_matches_recorded": code_ok,
        "private_carrier_cannot_self_approve": True,
        "canonical_money_stays_shut": not verified,
        "why_not_verified": (None if verified else
            "the signed recalculation's acceptance record does not match the "
            "current reference files, source states or calculation code: "
            "recalculate to accept the current data (DEC-058)"),
    }


def перевірити_явний_знімок(оголошений):
    """CLI cannot grant itself accepted Y4 by declaring its own replay ID.

    The caller may request comparison to any snapshot, but only an ID
    EXACTLY MATCHING the versioned Owner-approved Y4 summary is allowed
    through to the money-authority seam. This is independent of the
    current source-fingerprint check performed later by клас_еталона.
    """
    ухвалений = _знімок_ухвалений_у_проєкті()
    збіг = bool(ухвалений and оголошений == ухвалений)
    return (оголошений if збіг else None), {
        "source": "CLI_EXPLICIT_ACCEPTED_SNAPSHOT_ARGUMENT",
        "accepted_snapshot_id": оголошений,
        "approved_summary_snapshot_id": ухвалений,
        "approved_summary_match": збіг,
        "canonical_money_stays_shut": True,
        "candidate_snapshot_id_only_not_original_artifact_authority": True,
        "why_absent": (None if збіг else
                       "the explicit snapshot ID does not match the "
                       "versioned Owner-approved Y4 summary"),
    }


def прийнятий_знімок_із_картотеки(корінь, farm_id):
    """Відпечаток ПРИЙНЯТОГО знімка еталона — з приватного носія.

    НАВІЩО НОСІЙ, А НЕ КОНСТАНТА. Відпечаток прийнятого знімка не може
    жити в коді: це дані приймання, а не метод. Поки носія немає, прогін
    не знає прийнятого авторитету — і саме тому `клас_еталона` називає
    свій результат `ACCEPTED_Y4_NOT_VERIFIED`, а не «прийнятий».

    ЩО САМЕ ЗВІРЯЄТЬСЯ. Носій оголошує, ЯКИЙ знімок прийнято. Прогін
    рахує свій відпечаток із самих файлів джерела, тому збіг означає, що
    файли джерела побайтово ті, на яких стояло приймання. Розбіжність
    лишає фізичну діагностику й закриває канонічні гроші.

    Повертає `(відпечаток_або_None, провенанс)`. Виняток назовні не летить:
    відсутній або нечитабельний носій — це НАЗВАНИЙ стан, а не аварія.
    """
    # Носій приймання — у теці звіту ЦЬОГО господарства (`корінь_звіту`): спільна — лише пілота (аудит 30.10, A9-2).
    from app.core import база_господарства as БГ
    шлях = pathlib.Path(БГ.корінь_звіту(корінь, farm_id)).joinpath(*ШЛЯХ_НОСІЯ_ПРИЙНЯТОГО)
    if not шлях.exists():
        return None, {
            "accepted_snapshot_carrier": str(шлях.name),
            "carrier_present": False,
            "accepted_snapshot_id": None,
            "why_absent": "the private accepted-reference carrier is not in "
                          "this catalogue: the run cannot verify an accepted "
                          "snapshot identity and does not assume one",
            "canonical_money_stays_shut": True}
    try:
        запис = json.loads(шлях.read_text(encoding="utf-8")) or {}
    except (OSError, ValueError) as помилка:
        return None, {
            "accepted_snapshot_carrier": str(шлях.name),
            "carrier_present": True,
            "carrier_readable": False,
            "accepted_snapshot_id": None,
            "why_absent": "the accepted-reference carrier exists but cannot "
                          "be read as JSON: %s" % type(помилка).__name__,
            "canonical_money_stays_shut": True}
    оголошений = запис.get("accepted_snapshot_id") or None
    ухвалений = _знімок_ухвалений_у_проєкті()
    # The carrier can be created or edited in a private work folder.
    # Its claim cannot promote its own arbitrary snapshot. Fail CLOSED
    # unless it agrees with the versioned Owner-approved Y4 summary.
    # A carrier for another farm is NOT even an approved-ID CANDIDATE.
    # The numeric output still requires original digests in a later gate.
    збіг_id = bool(ухвалений and оголошений == ухвалений)
    # DEC-058: знімок, прийнятий підписаним перерахунком за версійованим
    # правилом, — теж кандидат. Повна звірка файлів, джерел і коду далі,
    # у `перевірити_постійне_прийняття`; сам носій нічого не відкриває.
    постійне = правило_постійного_прийняття()
    if постійне and запис.get("accepted_decision") == постійне and оголошений:
        збіг_id = True
    farm_ok = bool(farm_id and запис.get("farm_id") == farm_id)
    підтверджено = bool(збіг_id and farm_ok)
    return (оголошений if підтверджено else None), {
        "accepted_snapshot_carrier": str(шлях.name),
        "carrier_present": True,
        "carrier_readable": True,
        "accepted_snapshot_id": оголошений,
        "approved_summary_snapshot_id": ухвалений,
        "accepted_at": запис.get("accepted_at"),
        "accepted_decision": запис.get("accepted_decision"),
        "declared_source_state_sha256": запис.get("source_state_sha256"),
        "approved_summary_match": збіг_id,
        "carrier_farm_matches_request": farm_ok,
        "candidate_snapshot_id_only_not_original_artifact_authority": True,
        "why_absent": (None if підтверджено else
                       "the private accepted-reference carrier is for a "
                       "different farm or does not match the versioned "
                       "Owner-approved Y4 snapshot identity"),
        # Even the right ID/farm is only a claim. Full Y4/comparator
        # hashes must be checked before canonical money ever opens.
        "canonical_money_stays_shut": True}


def _sha256_байти_файлу(шлях):
    try:
        digest = hashlib.sha256()
        with pathlib.Path(шлях).open("rb") as файл:
            for блок in iter(lambda: файл.read(1 << 20), b""):
                digest.update(блок)
        return digest.hexdigest()
    except (OSError, TypeError):
        return None


def перевірити_прийняті_оригінали(корінь, farm_id, контекст,
                                 y4_file, comparator_file,
                                 підсумок=None, запис_приймання=None):
    """Accept only an ORIGINAL approved Y4 artifact and comparator.

    A private JSON can self-claim the published snapshot ID. This is not
    proof of the approved numeric method or original artifact after method
    drift. The original Y4/comparator SHA256 digests must be independently
    approved in the ONE versioned Owner-approved Y4 summary. Until they
    are supplied after the Owner's archived PC files are inspected, canonical
    money stays CLOSED, but Y0 facts and provisional diagnostics survive.
    """
    if підсумок is None:
        норматив = (КОРІНЬ_ПАКЕТА / "docs" / "validation" /
                    "yield-reference" / "y4" /
                    "Y4_REFERENCE_SUMMARY.json")
        try:
            підсумок = json.loads(норматив.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            підсумок = {}
    if запис_приймання is None:
        from app.core import база_господарства as БГ
        носій = pathlib.Path(БГ.корінь_звіту(корінь, farm_id)).joinpath(*ШЛЯХ_НОСІЯ_ПРИЙНЯТОГО)
        try:
            запис_приймання = json.loads(носій.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            запис_приймання = {}
    підсумок = підсумок if isinstance(підсумок, dict) else {}
    запис_приймання = (запис_приймання if
                      isinstance(запис_приймання, dict) else {})
    h1 = підсумок.get("accepted_reference_artifact_sha256")
    h2 = підсумок.get("accepted_comparator_profiles_sha256")
    digest_anchor_present = all(
        isinstance(h, str) and re.fullmatch(r"[a-f0-9]{64}", h)
        for h in (h1, h2))
    source_states = підсумок.get("source_states") or {}
    live_states = getattr(контекст, "стан_джерел", {}) or {}
    wrong_inputs = [
        key for key, state in source_states.items()
        if not state.get("sha256") or
        (live_states.get(key) or {}).get("sha256") != state["sha256"]]
    accepted_id = підсумок.get("data_snapshot_id")
    method_sha = підсумок.get("git_sha")
    decisions = підсумок.get("authority") or ()
    decision = запис_приймання.get("accepted_decision")
    date = запис_приймання.get("accepted_at")
    farm_ok = bool(farm_id and запис_приймання.get("farm_id") == farm_id)
    method_ok = bool(
        method_sha and запис_приймання.get("accepted_method_git_sha")
        == method_sha)
    identity_ok = bool(
        accepted_id and accepted_id == getattr(контекст, "знімок", None)
        and запис_приймання.get("accepted_snapshot_id") == accepted_id)
    decision_ok = bool(
        isinstance(decision, str) and decision in decisions and
        isinstance(date, str) and re.fullmatch(
            r"\d{4}-\d{2}-\d{2}(?:T[0-9:.+Z-]+)?", date))
    file_hashes_ok = bool(
        digest_anchor_present and _sha256_байти_файлу(y4_file) == h1
        and _sha256_байти_файлу(comparator_file) == h2
        and запис_приймання.get("accepted_reference_artifact_sha256") == h1
        and запис_приймання.get("accepted_comparator_profiles_sha256") == h2)
    verified = bool(
        digest_anchor_present and not wrong_inputs and farm_ok and
        method_ok and identity_ok and decision_ok and file_hashes_ok)
    return {
        "original_y4_reference_verified": verified,
        "approved_artifact_digests_present": bool(digest_anchor_present),
        "farm_matches_acceptance": farm_ok,
        "accepted_method_matches_summary": method_ok,
        "accepted_snapshot_matches_source": identity_ok,
        "owner_decision_and_date_recorded": decision_ok,
        "source_state_sha256_mismatch_count": len(wrong_inputs),
        "reference_and_comparator_bytes_match_approved_digests": file_hashes_ok,
        "private_carrier_cannot_self_approve": True,
        "canonical_money_stays_shut": not verified,
        "why_not_verified": (None if verified else
            "the original approved Y4 artifact and comparator digests, "
            "farm, decision, accepted method SHA and original source hashes "
            "are not jointly verified against the Owner-approved Y4 summary"),
    }


def сумісність_носія_еталона(артефакт, знімок, farm_id):
    """A reference file is NOT valid just because it exists at that path.

    Y4 publishes its own data_snapshot_id and farm_id. An artifact
    generated for another source/farm cannot replace this run's Y4.
    This is separate from accepted-authority gate: even PROVISIONAL
    diagnostic numbers require a source-compatible artifact.
    """
    джерело = артефакт if isinstance(артефакт, dict) else {}
    версія = джерело.get("data_snapshot_id")
    господарство = джерело.get("farm_id")
    збіг_знімка = bool(версія is not None and знімок is not None
                      and str(версія) == str(знімок))
    збіг_господарства = bool(
        господарство is not None and farm_id is not None
        and str(господарство) == str(farm_id))
    return {
        "compatible": збіг_знімка and збіг_господарства,
        "state": ("REFERENCE_ARTIFACT_SOURCE_VERIFIED"
                  if збіг_знімка and збіг_господарства
                  else "REFERENCE_ARTIFACT_INCOMPATIBLE_WITH_RUN"),
        "snapshot_matches": збіг_знімка,
        "farm_matches": збіг_господарства,
        "artifact_declares_snapshot": версія is not None,
        "artifact_declares_farm": господарство is not None,
        "absence_is_not_zero_yield_or_gap": True,
    }


def прочитати_ґрунт_лише_свого_господарства(корінь, farm_id):
    """Read private modelled soil by EXACT farm+registry provenance.

    A historical common-root carrier is tolerated ONLY if it declares
    the correct farm and the exact raw registry SHA-256. An arbitrary JSON,
    a matching field code from another farm, or an older registry must
    never become this farm's soil evidence. Unknown stays unknown.
    """
    root = pathlib.Path(корінь)
    if (not isinstance(farm_id, str) or not farm_id.strip()
            or farm_id != farm_id.strip()
            or farm_id.startswith((".", "_"))
            or any(c in farm_id for c in ("/", "\\", "\x00"))):
        return {}, {"state": "SOIL_CARRIER_INVALID_FARM",
                    "why": "unsafe or missing farm identity"}
    registry_path = root / ДЖ.ДЖЕРЕЛА["field_registry"][0]
    if not registry_path.is_file():
        return {}, {"state": "SOIL_CARRIER_MISSING_REGISTRY",
                    "why": "the canonical registry is missing"}
    try:
        raw = registry_path.read_bytes()
        registry = json.loads(raw.decode("utf-8"))
    except (OSError, ValueError, UnicodeError):
        return {}, {"state": "SOIL_CARRIER_INVALID_REGISTRY"}
    if not isinstance(registry, list):
        return {}, {"state": "SOIL_CARRIER_INVALID_REGISTRY_SHAPE"}
    known = {row.get("field_id") for row in registry
             if isinstance(row, dict) and row.get("field_id")}
    digest = hashlib.sha256(raw).hexdigest()
    name = "ґрунт_модельований.json"
    paths = (
        (root / farm_id / "_АІК_звіт" / "ґрунт" / name, "FARM_SCOPED"),
        (root / "_АІК_звіт" / "ґрунт" / name, "LEGACY_SHARED"),
    )
    rejected = []
    for path, origin in paths:
        if not path.exists():
            continue
        if path.is_symlink() or not path.is_file():
            rejected.append("SOIL_CARRIER_SYMLINK_OR_NOT_FILE")
            continue
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            rejected.append("SOIL_CARRIER_UNREADABLE")
            continue
        if not isinstance(doc, dict):
            rejected.append("SOIL_CARRIER_INVALID_SCHEMA")
            continue
        prov, entries = doc.get("provenance"), doc.get("fields")
        if not isinstance(prov, dict) or not isinstance(entries, dict):
            rejected.append("SOIL_CARRIER_MISSING_PROVENANCE_OR_FIELDS")
            continue
        if prov.get("farm_id") != farm_id:
            rejected.append("SOIL_CARRIER_DIFFERENT_OR_UNDECLARED_FARM")
            continue
        if prov.get("field_registry_sha256") != digest:
            rejected.append("SOIL_CARRIER_DIFFERENT_OR_UNDECLARED_REGISTRY")
            continue
        values = {
            key: dict(record, _provenance=prov)
            for key, record in entries.items()
            if key in known and isinstance(record, dict)}
        return values, {
            "state": "SOIL_CARRIER_EXACT_PROVENANCE_VERIFIED",
            "origin": origin,
            "farm_matches": True,
            "registry_sha256_matches": True,
            "modelled_field_records": len(values),
            "unregistered_records_excluded": len(entries) - len(values),
            "source_is_not_measured_lab": True,
            "legacy_without_farm_provenance_is_rejected": True,
        }
    return {}, {
        "state": ("SOIL_CARRIER_REJECTED_UNVERIFIED_PROVENANCE"
                  if rejected else "SOIL_CARRIER_ABSENT"),
        "rejected_reason_codes": sorted(set(rejected)),
        "modelled_field_records": 0,
        "missing_is_not_zero_soil": True,
        "foreign_farm_values_attached": False,
    }


def зібрати(корінь, farm_id, terrain=None, артефакт_шлях=None,
            профілі_шлях=None, добові_шлях=None, прийнятий_знімок=None):
    """Повний згорток фактів для девʼяти напрямів. Нічого не рахує наново."""
    from app.core import база_господарства as БГ
    корінь = pathlib.Path(корінь)
    # Еталон і профілі порівняння — з теки звіту цього господарства: перерахунок пише їх туди ж (аудит 30.10, A9-2).
    корінь_звіту = pathlib.Path(БГ.корінь_звіту(корінь, farm_id))
    # АВТОРИТЕТ ЙДЕ ЗВИЧАЙНИМ ШЛЯХОМ, А НЕ ЛИШЕ З CLI.
    #
    # Приватний тест передавав `--accepted-snapshot` рукою, а продуктовий
    # шлях API не передавав нічого — і відтворена діагностика могла
    # виглядати прийнятою. Тепер, коли аргумент не названий, прогін сам
    # читає приватний носій приймання: немає носія — немає авторитету.
    # ЯВНИЙ АРГУМЕНТ — ТЕЖ ЗАЯВА, А НЕ АВТОРИТЕТ.
    #
    # Тут була друга хвіртка в тих самих воротах. Приватний носій уже
    # звірявся з ухваленою зведеною таблицею, але CLI обходив звірку
    # зовсім: достатньо було передати `--accepted-snapshot` з відпечатком
    # САМОГО відтворення, і `клас_еталона` бачив збіг, видаючи
    # `ACCEPTED_Y4_SNAPSHOT` на всіх 569 поле-сезонах. Разом із придатною
    # ціною це відкрило б канонічні гроші на еталоні, якого ніхто не
    # приймав — рівно те, що ці ворота мусять унеможливлювати.
    #
    # Тепер обидві дороги йдуть через той самий якір: ухвалений
    # ідентифікатор версійованої зведеної таблиці. Явний аргумент може
    # НАЗВАТИ діагностичну тожсамість порівняння, але авторитетом стає
    # лише за збігу з ухваленим.
    носій_приймання = None
    if прийнятий_знімок:
        # Explicit --accepted-snapshot is NOT a bypass around the
        # Owner-approved summary: the exact same authority check applies.
        прийнятий_знімок, носій_приймання = перевірити_явний_знімок(
            прийнятий_знімок)
    else:
        прийнятий_знімок, носій_приймання = прийнятий_знімок_із_картотеки(
            корінь, farm_id)
    terrain = рельєф(корінь, farm_id, terrain)
    # КОРІНЬ БАЗИ (план робочого фактора, B1): власна база господарства,
    # а спільна тека — лише якщо вона саме його. Друге господарство не
    # бачить полів, урожаїв і ґрунту пілота.
    from app.core import база_господарства as БГ
    база = pathlib.Path(БГ.корінь_бази(корінь, farm_id))
    контекст = ДЖ.прочитати(база, farm_id, "", terrain, (), _y0(), корінь_носіїв=корінь)
    p2 = _p2()
    args = argparse.Namespace(
        private_root=str(корінь), farm_id=farm_id, field_prefix="",
        terrain=terrain, daily_weather=добові_шлях,
        reference_artifact=артефакт_шлях, comparator_profiles=профілі_шлях)
    згорток = p2._згорток(база, контекст, args)

    # ── ВІДСУТНІЙ НОСІЙ НЕ ВБИВАЄ ЕКРАНА ─────────────────────────────────
    #
    # Тут стояли два `raise FileNotFoundError` ПЕРЕД побудовою будь-якого
    # payload: немає злитого артефакту еталона або профілів компаратора —
    # і господарство не бачило жодного зі своїх 133 полів. Це суперечить
    # правилу «усі поля лишаються в продукті»: поле не зникає через те,
    # чого немає в допоміжному носії.
    #
    # ЧОМУ ЦЕ НЕ ПІДМІНА ПРОВАЛУ ТИШЕЮ. Початкова причина була слушна:
    # без профілів водний компаратор не кваліфікується НІ на одному полі,
    # і прогін показав би «води немає» там, де вона є. Тому відсутність
    # носія не стає нулем і не стає доказом — вона стає НАЗВАНИМ станом
    # `NOT_ESTABLISHED`, який їде у зведення й у приймання. Залежне число
    # зникає разом із носієм; факт Y0, геометрія, погода й реєстр — ні.
    деградація = {"degraded": False, "absent_carriers": [],
                  "incompatible_carriers": [],
                  "metrics_not_established": [],
                  "absence_is_not_a_negative_proof": True}

    def _немає(носій, шлях_, метрики, чому):
        деградація["degraded"] = True
        деградація["absent_carriers"].append(
            {"carrier": носій, "path_tail": pathlib.Path(шлях_).name,
             "why_it_matters": чому})
        деградація["metrics_not_established"].extend(метрики)

    шлях = pathlib.Path(артефакт_шлях or (
        корінь_звіту / "_АІК_звіт" / "pipeline" / "out" / АРТЕФАКТ_ЕТАЛОНА))
    if шлях.exists():
        try:
            артефакт = json.loads(шлях.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            # An unreadable private Y4 carrier must not hide 133 field
            # identities or 569 Y0 facts behind a server exception.
            # Its own reference rows remain fully unavailable.
            артефакт = None
        перевірка_носія = сумісність_носія_еталона(
            артефакт, контекст.знімок, farm_id)
        if перевірка_носія["compatible"]:
            еталон_рядки = НД.рядки_еталона(артефакт)
            конверти = ПВх.конверт_з_артефакту(артефакт)
        else:
            # Wrong farm/source Y4 is not an "absent carrier": it is
            # a present but INCOMPATIBLE artifact. Do not use ANY of its
            # field-crop-season numbers, P1/P2 envelopes or money flags.
            # The 133 field identities and observed Y0 yields survive.
            деградація["degraded"] = True
            деградація["incompatible_carriers"].append({
                "carrier": "screen_03_merged_reference_artifact",
                "path_tail": шлях.name,
                "source_compatibility": перевірка_носія,
                "why_it_matters": (
                    "the Y4 artifact declares a different farm or data "
                    "snapshot, or declares neither; it cannot supply "
                    "field reference, P1/P2 or canonical money for this run"),
            })
            деградація["metrics_not_established"].extend(
                ["signed_deviation_t_ha", "shortfall_t_ha",
                 "canonical_historical_shortfall", "P1_cause_assessment",
                 "P2_strict_attribution"])
            артефакт, еталон_рядки, конверти = None, {}, {}
    else:
        артефакт, еталон_рядки, конверти = None, {}, {}
        _немає("screen_03_merged_reference_artifact", шлях,
               ["signed_deviation_t_ha", "shortfall_t_ha",
                "canonical_historical_shortfall", "P1_cause_assessment",
                "P2_strict_attribution"],
               "without the merged reference artifact there is no attainable "
               "reference row, so every field-season reports "
               "REFERENCE_NOT_ESTABLISHED and no canonical money: the "
               "factual Y0 yield, the field registry, weather and geometry "
               "stay on screen")
    сезони_артефакту = {к: в for к, в in еталон_рядки.items()}

    шлях_профілів = pathlib.Path(профілі_шлях or (
        корінь_звіту / "_АІК_звіт" / "validation" / "y4" / str(контекст.знімок)
        / ПРОФІЛІ_КОМПАРАТОРА))
    параметри_комп = {}
    if шлях_профілів.exists():
        try:
            записані_профілі = json.loads(
                шлях_профілів.read_text(encoding="utf-8"))
            if not isinstance(записані_профілі, dict):
                raise ValueError("comparator_profiles is not a crop-keyed object")
        except (OSError, ValueError):
            записані_профілі = {}
            деградація["degraded"] = True
            деградація["incompatible_carriers"].append({
                "carrier": "y4_comparator_profiles",
                "path_tail": шлях_профілів.name,
                "state": "COMPARATOR_CARRIER_UNREADABLE_OR_INVALID",
                "why_it_matters": ("a damaged crop comparator cannot "
                                   "qualify water or strict P2; Y0 facts "
                                   "and field navigation remain available"),
            })
            деградація["metrics_not_established"].extend(
                ["water_comparator_qualification", "P2_water_pressure_booking"])
        for культура, запис in записані_профілі.items():
            try:
                параметри = p2.параметри_компаратора(запис)
            except (ValueError, TypeError, KeyError):
                параметри = None
            if параметри is None:
                деградація["degraded"] = True
                деградація["incompatible_carriers"].append({
                    "carrier": "y4_comparator_profiles",
                    "state": "CROP_COMPARATOR_NOT_ADMISSIBLE",
                    "crop": культура,
                    "why_it_matters": ("this crop has no verifiable comparator "
                                       "parameters; its strict P2 booking "
                                       "must remain unestablished"),
                })
                деградація["metrics_not_established"].extend(
                    ["water_comparator_qualification", "P2_water_pressure_booking"])
                continue
            параметри_комп[культура] = параметри
    else:
        # Знімок у шляху не випадковий: профілі належать САМЕ цьому знімку.
        _немає("y4_comparator_profiles", шлях_профілів,
               ["water_comparator_qualification",
                "P2_water_pressure_booking"],
               "without the comparator profiles of this very data snapshot "
               "the water comparator qualifies on no field: that is NOT "
               "evidence that water was fine, so the water metric is named "
               "NOT_ESTABLISHED instead of zero")

    # A private acceptance carrier or a CLI argument naming the correct
    # public snapshot ID CANNOT, by itself, approve a newly recomputed Y4
    # after estimator/comparator code has changed. The original files'
    # digests must first be approved independently in the versioned Y4
    # summary, and the private carrier must match actual farm/source/method.
    if прийнятий_знімок:
        original_proof = перевірити_прийняті_оригінали(
            корінь, farm_id, контекст, шлях, шлях_профілів)
        if not original_proof["original_y4_reference_verified"]:
            # DEC-058: прийняття підписаним перерахунком на актуальних даних.
            try:
                запис_постійного = json.loads(корінь_звіту.joinpath(
                    *ШЛЯХ_НОСІЯ_ПРИЙНЯТОГО).read_text(encoding="utf-8"))
            except (OSError, ValueError):
                запис_постійного = {}
            постійне = перевірити_постійне_прийняття(
                farm_id, контекст, шлях, шлях_профілів, запис_постійного)
            if постійне["original_y4_reference_verified"]:
                original_proof = постійне
        носій_приймання = dict(
            носій_приймання or {}, original_artifact_proof=original_proof)
        if not original_proof["original_y4_reference_verified"]:
            прийнятий_знімок = None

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
        if параметри_комп.get(ціль["crop"]) is None:
            # Preserve P1 diagnostics. Never book strict water/P2 against
            # an absent, unreadable or inadmissible crop comparator.
            continue
        склад = p2.склад_цілі(контекст, кеш, ціль,
                              параметри_комп.get(ціль["crop"]),
                              p2._центри_артефакту(сезони_артефакту.get(ключ)))
        розклади_p2.append(А.атрибуція_цілі(
            запис, контекст, згорток, склад, ціль,
            p2.ворота_артефакту(сезони_артефакту.get(ключ)), мапа))

    журнал, колонки = НД.журнал_операцій(база)
    # Ціни ЦЬОГО господарства. Другого авторитету ціни продукції немає.
    from app.core.напрями import гроші as ГР

    ціни, ціни_провенанс = ГР.прочитати_ціни(корінь, farm_id)
    # ПРИВАТНИЙ МОДЕЛЬОВАНИЙ ҒРУНТ · поза Git, із власним провенансом і
    # власною звіркою проти лабораторії господарства. Немає шару — немає
    # модельованого класу; рушій у мережу не ходить.
    модельований, носій_ґрунту = прочитати_ґрунт_лише_свого_господарства(
        корінь, farm_id)
    if носій_ґрунту["state"] == "SOIL_CARRIER_REJECTED_UNVERIFIED_PROVENANCE":
        деградація["degraded"] = True
        деградація["incompatible_carriers"].append({
            "carrier": "external_modelled_soil",
            "state": носій_ґрунту["state"],
            "reason_codes": носій_ґрунту["rejected_reason_codes"],
            "why_it_matters": "the modelled-soil carrier has no verified "
                              "farm and registry ownership: a neighbouring "
                              "farm's SoilGrids pixel cannot become this "
                              "field's soil context",
        })
    деградація["external_soil_carrier"] = носій_ґрунту
    # ОГОЛОШЕНА ВЛАСНИКОМ ТЕХНОЛОГІЯ · приватний шар, та сама перевірка
    # власності, що й у модельованого ґрунту: `farm_id` плюс точний
    # SHA-256 сирих байтів канонічного реєстру. Оголошення сусіднього
    # господарства не стає міжряддям цього поля.
    from app.core.напрями import оголошена_практика as ОП

    практика, носій_практики = ОП.прочитати(корінь, farm_id)
    if носій_практики["state"] == ОП.НОСІЙ_ВІДХИЛЕНО:
        деградація["degraded"] = True
        деградація["incompatible_carriers"].append({
            "carrier": "owner_declared_practice",
            "state": носій_практики["state"],
            "reason_codes": носій_практики.get("rejected_reason_codes"),
            "why_it_matters": "a practice declaration that does not name "
                              "this farm and this exact registry cannot "
                              "supply a row spacing for these fields",
        })
    деградація["owner_declared_practice_carrier"] = носій_практики
    дані = НД.Дані(
        контекст=контекст, еталон_рядки=еталон_рядки,
        p1=НД.оцінки_p1(записи_p1), p2=НД.атрибуції_p2(розклади_p2),
        журнал=журнал, журнал_колонки=колонки,
        # E1b · СИРІ рядки журналу йдуть поряд зі згорнутим словником.
        # Без них виявлення дубля ключа `(поле, рік)` у живому потоці
        # просто не має на що дивитись, і відсутність дублів виглядала б
        # доведеною там, де вона лише не перевірена.
        журнал_сирі=НД.журнал_операцій_сирі(база)[0],
        зони_полів=НД.зональний_протокол(база),
        реєстр=НД.реєстр_полів(база),
        # D2 · добовий ряд метеоточок іде тим самим звичайним
        # шляхом, що й решта фактів: інакше погодний контекст
        # строку працював би лише в приватному пробнику.
        добові_ряди=ДЖ._прочитати_добовий(база, farm_id)[0],
        хімія=НД.додаткові_колонки_протоколу(база),
        захист=НД.шар_захисту(база),
        ціни=ціни, ціни_провенанс=ціни_провенанс, farm=farm_id,
        глибокі=глибокі, знімок=контекст.знімок,
        # ПРИЙНЯТИЙ знімок еталона приходить ВХОДОМ прогону, а не
        # домислюється методом: якщо відпечаток не збігся, еталон лишається
        # явно попереднім, а канонічні грошові ворота — закритими.
        прийнятий_знімок=прийнятий_знімок,
        приймання_провенанс=носій_приймання,
        деградація_носіїв=деградація,
        ґрунт_модельований=модельований,
        практика=практика,
        практика_провенанс=носій_практики,
        вапнування_параметри=None)
    return дані, мапа, когорта, записи_p1, розклади_p2


def прогнати(args):
    дані, мапа, когорта, записи_p1, розклади_p2 = зібрати(
        args.private_root, args.farm_id, args.terrain,
        args.reference_artifact, args.comparator_profiles, args.daily_weather,
        getattr(args, "accepted_snapshot", None))
    глибокі = sorted(дані.глибокі)
    # УСІ ПОЛЯ РЕЄСТРУ, А НЕ ГЛИБОКА КОГОРТА.
    #
    # Тут був продуктовий блокер: payload будувався лише для глибокої
    # когорти, `api.py` індексував саме ці payload — і решта реальних полів
    # господарства отримувала `FIELD_NOT_IN_COHORT`. Поле не має зникати з
    # екрана через те, що в нього немає журналу операцій або лабораторного
    # ґрунту: «глибокий профіль» — це ГЛИБИНА ДОКАЗУ, а не фільтр полів.
    #
    # ЖИВА ТОЖСАМІСТЬ. Payload будується зі СПРАВЖНІМ канонічним кодом поля:
    # localhost показує господарству його власне поле, і жоден сезонний
    # розрахунок не відривається від поля, якому належить. Маскування —
    # не тут, а рівно на межі tracked-артефакту.
    усі_поля = дані.поля()
    поля = [Е3.поле(ід, дані) for ід in усі_поля]
    зв = зведення(поля, дані, когорта, глибокі, усі_поля)
    зв.update({
        "coverage_matrix": матриця_покриття(поля),
        "price_authority": дані.ціни_провенанс,
        "run_schema": СХЕМА,
        "git_sha": git_sha(),
        "data_snapshot_id": дані.знімок,
        "carrier_degradation": дані.деградація_носіїв,
        "accepted_reference_authority": {
            "accepted_snapshot_id": дані.прийнятий_знімок,
            "run_snapshot_id": дані.знімок,
            "verified": bool(дані.прийнятий_знімок)
            and str(дані.прийнятий_знімок) == str(дані.знімок),
            "carrier": дані.приймання_провенанс or {
                "accepted_snapshot_id": дані.прийнятий_знімок,
                "declared_by": "run argument"},
            "canonical_money_opens_only_on_a_verified_match": True},
        "p1_targets": len(записи_p1),
        "p2_targets": len(розклади_p2),
        "privacy": ПРИВАТНІСТЬ_ЗВЕДЕННЯ,
    })
    return дані, мапа, поля, зв


def зведення(поля, дані, когорта, глибокі, усі_поля=None):
    """Неідентифікуючі агрегати прогону напрямів.

    ДВА ЗНАМЕННИКИ, А НЕ ОДИН. `registry_fields` — усі поля господарства,
    які продукт зобовʼязаний показати; `deep_profile_fields` — скільки з
    них мають повний доказовий шар. Другий НІКОЛИ не підміняє першого.
    """
    усі_поля = list(усі_поля if усі_поля is not None else дані.поля())
    сезони = [с for п in поля for с in п["seasons"]]
    напрями = [н for с in сезони for н in с["directions"]]
    по_напряму = {}
    for ключ in КЛЮЧІ:
        свої = [н for н in напрями if н["direction_key"] == ключ]
        стани, оцінки, причини = {}, {}, {}
        числові = {}
        з_числом = 0
        з_нулем = 0
        без_числа = 0
        умовних = 0
        з_рядком_ефекту = 0
        for н in свої:
            стани[н["evaluation_state"]] = стани.get(
                н["evaluation_state"], 0) + 1
            оцінки[н["assessment_direction"]] = оцінки.get(
                н["assessment_direction"], 0) + 1
            # ЧИСЛО — ЦЕ ЧИСЛО, А НЕ НЕПОРОЖНІЙ СПИСОК. Рядок ефекту може
            # нести провенанс і `null` замість величини; `null` не рахується
            # за пораховане й не підмінюється нулем.
            if н["effect_estimates"]:
                з_рядком_ефекту += 1
            стан_ч = н["numeric_effect_state"]
            числові[стан_ч] = числові.get(стан_ч, 0) + 1
            # УМОВНЕ ЧИТАННЯ — НЕ «БЕЗ ЧИСЛА».
            #
            # `CONDITIONAL_MODEL_LOW` падало в `else` і рахувалось як
            # «без порахованого числа». На справжніх даних це 555 рядків
            # із 569: зведення казало, що D2 не має жодного числа, хоча
            # вона віддає чотири умовні читання на подію. Рахуємо його
            # окремо й не додаємо до історичних ефектів: умовна модель
            # не стає порахованим історичним ефектом від перейменування.
            if стан_ч == "COMPUTED_NONZERO":
                з_числом += 1
            elif стан_ч == "COMPUTED_LEGITIMATE_ZERO":
                з_нулем += 1
            elif стан_ч == "CONDITIONAL_MODEL_LOW":
                умовних += 1
            else:
                без_числа += 1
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
            # Чотири різні відповіді замість однієї двійки.
            "field_seasons_with_an_effect_row": з_рядком_ефекту,
            "field_seasons_with_a_computed_numeric_effect": з_числом,
            "field_seasons_with_a_legitimate_computed_zero": з_нулем,
            "field_seasons_without_a_computed_number": без_числа,
            "field_seasons_with_a_conditional_model_reading": умовних,
            "a_conditional_model_reading_is_not_a_computed_historical_effect": True,
            "numeric_states": dict(sorted(числові.items())),
            "null_counted_as_a_number": False,
            "missing_model_reasons": dict(sorted(причини.items())),
            "positive_findings": sum(1 for н in свої if н["positive_evidence"]),
            "negative_findings": sum(1 for н in свої if н["negative_evidence"]),
            "neutral_findings": sum(1 for н in свої if н["neutral_evidence"]),
            "unknown_findings": sum(1 for н in свої if н["unknown_evidence"]),
            "action_candidates": sum(len(н["possible_actions"]) for н in свої),
        }
    # ТРИ ШАРИ ВОДИ НА РІВНІ КОГОРТИ · кожен окремо, жоден не підміняє інший.
    шари = {"water_exposure_evaluated": 0,
            "raw_modelled_pressure_present": 0,
            "diagnostic_contribution_present": 0,
            "strict_attributed_present": 0,
            "computed_zero_pressure": 0,
            "pressure_not_computed": 0}
    for с in сезони:
        вода = next((н for н in с["directions"]
                     if н["direction_key"] == "water"), None)
        if вода is None:
            continue
        if вода["evaluation_state"] in ("EVALUATED",
                                        "EVALUATED_WITH_PARTIAL_INPUTS"):
            шари["water_exposure_evaluated"] += 1
        for е in вода["effect_estimates"]:
            тиск = е.get("raw_modelled_water_pressure_t_ha")
            внесок = е.get("diagnostic_contribution_to_yield_gap_t_ha")
            if isinstance(тиск, (int, float)) and abs(float(тиск)) > 1e-9:
                шари["raw_modelled_pressure_present"] += 1
            elif isinstance(тиск, (int, float)):
                шари["computed_zero_pressure"] += 1
            else:
                шари["pressure_not_computed"] += 1
            if isinstance(внесок, (int, float)) and abs(float(внесок)) > 1e-9:
                шари["diagnostic_contribution_present"] += 1
        if вода["strict_historical_attributions"]:
            шари["strict_attributed_present"] += 1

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
        # ── ДВА ЗНАМЕННИКИ ПОЛІВ ─────────────────────────────────────
        "registry_fields": len(усі_поля),
        "fields_in_the_payload": len(поля),
        "fields_with_a_completed_yield_history": sum(
            1 for п in поля if п["crop_seasons_count"]),
        "fields_without_a_completed_yield_history": sum(
            1 for п in поля if not п["crop_seasons_count"]),
        "deep_profile_fields": len(глибокі),
        "deep_profile_is_an_evidence_depth_not_a_field_filter": True,
        "every_registry_field_is_in_the_payload": len(поля) == len(усі_поля),
        "evidence_depth_distribution": {
            "DEEP_PROFILE": sum(1 for п in поля
                                if п.get("evidence_depth") == "DEEP_PROFILE"),
            "PARTIAL_PROFILE": sum(
                1 for п in поля
                if п.get("evidence_depth") == "PARTIAL_PROFILE")},
        "deep_cohort_definition": {к: в for к, в in когорта.items()
                                   if к != "fields"},
        "field_seasons_evaluated": len(сезони),
        "field_direction_evaluations": len(поля) * len(КЛЮЧІ),
        "field_season_direction_evaluations": len(напрями),
        "field_direction_denominator": "%d fields x %d directions" % (
            len(поля), len(КЛЮЧІ)),
        "field_season_direction_denominator": "%d field-seasons x %d "
                                              "directions" % (len(сезони),
                                                              len(КЛЮЧІ)),
        "signed_yield_states": dict(sorted(розподіл.items())),
        "signed_yield_disagreeing_with_the_stored_shortfall": len(розбіжності),
        "water_layers": шари,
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
        "money_present": True,
        "money_is_gross_shortfall_value_not_net_profit": True,
    }


def матриця_покриття(поля):
    """Покриття числами по кожному напряму · чисельник і знаменник.

    ЦЕ НЕ «1080 КІЛЬКІСНИХ ПРИЧИННИХ ЕФЕКТІВ». Заповнений запис і
    пораховане число — різні речі, і тут вони лежать окремо: скільки
    величин розглянуто, скільки пораховано, скільки заблоковано і чим
    саме. Для кожної перешкоди названо її точний код.
    """
    from app.core.напрями import кількісно as КВ
    from app.core.напрями import екран_03 as Е3_

    сезони = [с for п in поля for с in п["seasons"]]
    по_напряму = {}
    for ключ in КЛЮЧІ:
        свої = [н for с in сезони for н in с["directions"]
                if н["direction_key"] == ключ]
        статуси, перешкоди, рівні = {}, {}, {}
        сценаріїв = оцінених = суворих = діагностичних = 0
        з_величинами = числових = фактів = нулів = перенесених = 0
        for н in свої:
            величини = Е3_._величини(н.get("quantities"))
            if величини:
                з_величинами += 1
            for в in величини:
                статуси[в["status"]] = статуси.get(в["status"], 0) + 1
                рівні[в["evidence_level"]] = рівні.get(
                    в["evidence_level"], 0) + 1
                if в.get("obstruction"):
                    перешкоди[в["obstruction"]] = перешкоди.get(
                        в["obstruction"], 0) + 1
                if в["status"] == КВ.ЗАБЛОКОВАНО:
                    continue
                if Е3_.числове(в.get("value")):
                    числових += 1
                    нулів += в["status"] == КВ.ПОРАХОВАНО_НУЛЬ
                    перенесених += в["status"] == КВ.ПЕРЕНЕСЕНА_МОДЕЛЬ
                elif в.get("value") is not None:
                    фактів += 1
            for с in (н.get("conditional_scenarios") or ()):
                сценаріїв += 1
                if с.get("preplanning_gross_uah_per_ha"):
                    оцінених += 1
            суворих += len(н.get("strict_historical_attributions") or ())
            діагностичних += sum(
                1 for е in (н.get("effect_estimates") or ())
                if е.get("result_status") == КВ.ЛИШЕ_ДІАГНОСТИКА)
        усього = sum(статуси.values())
        по_напряму[ключ] = {
            "direction_key": ключ,
            "field_seasons": len(свої),
            "field_seasons_with_quantities": з_величинами,
            "quantities_examined": усього,
            "numeric_values_computed": числових,
            "legitimate_zeros": нулів,
            "recorded_text_or_date_facts": фактів,
            "transferred_model_values": перенесених,
            "quantities_blocked": статуси.get(КВ.ЗАБЛОКОВАНО, 0),
            "numeric_over_examined": "%d/%d" % (числових, усього),
            "by_status": dict(sorted(статуси.items())),
            "by_evidence_level": dict(sorted(рівні.items())),
            "obstructions": dict(sorted(перешкоди.items())),
            "conditional_scenarios": сценаріїв,
            "conditional_scenarios_valued": оцінених,
            "strict_attributions": суворих,
            "diagnostic_effects": діагностичних,
        }
    гроші = {}
    for с in сезони:
        г = с.get("historical_valuation") or {}
        гроші[str(г.get("state"))] = гроші.get(str(г.get("state")), 0) + 1
    усі_перешкоди = {}
    for в in по_напряму.values():
        for к, ч in в["obstructions"].items():
            усі_перешкоди[к] = усі_перешкоди.get(к, 0) + ч
    return {
        "schema": "fieldfactor.screen03-coverage-matrix/v1.0",
        "fields": len(поля),
        "field_seasons": len(сезони),
        "directions": len(КЛЮЧІ),
        "field_season_direction_entries": len(сезони) * len(КЛЮЧІ),
        "populated_entries_are_not_quantified_causal_effects": True,
        "by_direction": по_напряму,
        "quantities_examined": sum(в["quantities_examined"]
                                   for в in по_напряму.values()),
        "numeric_values_computed": sum(в["numeric_values_computed"]
                                       for в in по_напряму.values()),
        "legitimate_zeros": sum(в["legitimate_zeros"]
                                for в in по_напряму.values()),
        "recorded_text_or_date_facts": sum(в["recorded_text_or_date_facts"]
                                           for в in по_напряму.values()),
        "transferred_model_values": sum(в["transferred_model_values"]
                                        for в in по_напряму.values()),
        "quantities_blocked": sum(в["quantities_blocked"]
                                  for в in по_напряму.values()),
        "recorded_facts_are_not_counted_as_numeric_coverage": True,
        "obstructions": dict(sorted(усі_перешкоди.items())),
        "conditional_scenarios": sum(в["conditional_scenarios"]
                                     for в in по_напряму.values()),
        "conditional_scenarios_valued": sum(в["conditional_scenarios_valued"]
                                            for в in по_напряму.values()),
        "strict_attributions": sum(в["strict_attributions"]
                                   for в in по_напряму.values()),
        "diagnostic_effects": sum(в["diagnostic_effects"]
                                  for в in по_напряму.values()),
        "historical_valuation_states": dict(sorted(гроші.items())),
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
            "component_assessments", "effect_estimates",
            "numeric_effect_state", "has_a_computed_numeric_effect",
            "strict_historical_attributions",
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
        "effect_estimate_keys": [
            "numeric_state", "numeric_keys_present", "numeric_values_known",
            "null_counted_as_zero", "unit",
        ],
        "numeric_states": list(Н.СТАНИ_ЧИСЛА),
        "null_counts_as_a_computed_number": False,
        "action_keys": [
            "action_id", "role", "why", "conditions", "lifecycle_state",
            "is_runtime_connected", "is_an_executable_recommendation",
            "register_only_note", "is_a_confirmed_recommendation",
        ],
        "action_lifecycle_states": ["ACTIVE", "REGISTER_ONLY"],
        "register_only_action_is_an_executable_recommendation": False,
        "live_api_returns_the_real_canonical_field_id": True,
        "tracked_example_is_minimised_to_one_season": True,
        "tracked_example_privacy": ПРИВАТНІСТЬ_ПРИКЛАДУ,
        "masking_applies_only_to_tracked_validation_artifacts": True,
        "caching": "the nine-direction cohort is evaluated once per process "
                   "per snapshot and held in memory; a repeated request for "
                   "the same field is served from that cache",
        "frontend_must_not_recompute_methodology": True,
        "money_present": True,
        "money_is_gross_shortfall_value_not_net_profit": True,
        "season_payload_adds": [
            "historical_valuation", "quantitative_coverage"],
        "direction_payload_adds": ["quantities", "conditional_scenarios"],
        "field_payload_adds": [
            "farm", "quantitative_coverage", "historical_valuation_summary",
            "price_authority", "quantities_contract", "valuation_contract"],
    }


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--private-root")
    parser.add_argument("--farm-id", default="FARM")
    parser.add_argument("--terrain")
    parser.add_argument("--daily-weather")
    parser.add_argument("--reference-artifact")
    parser.add_argument("--comparator-profiles")
    parser.add_argument("--accepted-snapshot",
                        help="відпечаток ПРИЙНЯТОГО знімка еталона. Якщо "
                             "прогін відтворив інший, його результат "
                             "лишається явно попереднім, а канонічні "
                             "грошові ворота — закритими")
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
        _записати(тека / ІМʼЯ_МАТРИЦІ, зв["coverage_matrix"])
        # Приклад — із замаскованим полем: це tracked-артефакт.
        приклад = next((п for п in поля
                        if п["signed_yield_states"].get(
                            Е3.ВІДХИЛЕННЯ_МІНУС)), поля[0] if поля else None)
        if приклад:
            безпечний = позначити_маскованим(замаскувати_глибоко(
                звузити_приклад(приклад), мапа, args.farm_id))
            безпечний["privacy"] = dict(ПРИВАТНІСТЬ_ПРИКЛАДУ)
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
    print("PASS: екран 03 · напрями %s · полів реєстру %d (із них глибоких "
          "%d) · поле-сезонів %d"
          % (дані.знімок, зв["registry_fields"], зв["deep_profile_fields"],
             зв["field_seasons_evaluated"]))
    print("  поля: у payload %d · з історією врожаю %d · без історії %d"
          % (зв["fields_in_the_payload"],
             зв["fields_with_a_completed_yield_history"],
             зв["fields_without_a_completed_yield_history"]))
    print("  оцінок поле×напрям: %d · поле-сезон×напрям: %d"
          % (зв["field_direction_evaluations"],
             зв["field_season_direction_evaluations"]))
    print("  знак відхилення:", зв["signed_yield_states"])
    print("  шари води:", зв["water_layers"])
    м = зв["coverage_matrix"]
    print("  величини: числа %d · з них нулів %d · перенесених %d · "
          "записані факти %d · заблоковано %d · розглянуто %d"
          % (м["numeric_values_computed"], м["legitimate_zeros"],
             м["transferred_model_values"], м["recorded_text_or_date_facts"],
             м["quantities_blocked"], м["quantities_examined"]))
    print("  сценарії: %d · оцінені в грн: %d · сувора бронь: %d · "
          "діагностичні ефекти: %d"
          % (м["conditional_scenarios"], м["conditional_scenarios_valued"],
             м["strict_attributions"], м["diagnostic_effects"]))
    print("  історична оцінка:", м["historical_valuation_states"])
    print("  перешкоди:", м["obstructions"])
    ніколи = зв["directions_never_evaluated_anywhere"]
    if ніколи:
        print("  напрями без жодної оцінки (з названою причиною):", ніколи)
    for ключ in КЛЮЧІ:
        в = зв["by_direction"][ключ]
        print("  %-10s полів %2d/%2d · оцінок %3d · %s"
              % (ключ, в["fields_evaluated_on_at_least_one_season"],
                 зв["registry_fields"], в["field_season_evaluations"],
                 в["assessment_directions"]))
        м_н = зв["coverage_matrix"]["by_direction"][ключ]
        print("             числа %s (факти %d) · сценарії %d (у грн %d) · "
              "діагностика %d · сувора бронь %d"
              % (м_н["numeric_over_examined"],
                 м_н["recorded_text_or_date_facts"],
                 м_н["conditional_scenarios"],
                 м_н["conditional_scenarios_valued"],
                 м_н["diagnostic_effects"], м_н["strict_attributions"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
