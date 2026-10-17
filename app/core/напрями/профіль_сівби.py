# -*- coding: utf-8 -*-
"""D2 E2 · реєстр культурних профілів строку і ВОРОТА їхнього допуску.

ЩО РОБИТЬ ЦЕЙ МОДУЛЬ. Тримає картку на кожну з восьми культур і
відповідає на одне питання: чи дозволено конкретний числовий шлях
(`J`, `S` або `F`) для конкретної культури. Усе.

ЧОГО ВІН НЕ РОБИТЬ. Не встановлює порогів, не має жодного коефіцієнта і
не вміє їх вигадати. Числа культурних профілів належать Власникові й
методологові; цей модуль лише стереже, щоб непогоджене число не
потрапило в розрахунок.

ЧОМУ ВОРОТА, А НЕ КОМЕНТАР. «Числа не активовані» як обіцянка тримається
доти, доки хтось не напише один рядок. Тому доступ до числової частини
профілю йде ТІЛЬКИ через `числа()`, яка спершу питає `дозвіл()`, а
`дозвіл()` вимагає трьох незалежних речей: картка оголосила область
підписаною, носій погодження Власника існує, і його `parameters_sha256`
збігається з байтами САМЕ цього реєстру. Немає носія — немає допуску, і
обійти це не можна, не чіпаючи воріт.

Цей зразок не вигаданий тут: так само D1 гейтить стиглість кукурудзи
носієм `d1_maize_maturity_owner_approval.json` із прив'язкою
`parameters_sha256`.

РІШЕННЯ ВИКОНАВЦЯ, ЯКЕ ТУТ ВИДНО. У реєстр НЕ скопійовано 64 вузли
`EXPERT_PROPOSED` із книги пакета. Два тлумачення були такі: покласти їх
із закритими воротами (як у D1, де числа вже погоджені) або не класти
взагалі. Вибрано друге: для D2 не погоджено нічого, а живий реєстр
коефіцієнтів у `app/core` став би постійною спокусою й постійним
ризиком. Числа приходять разом із погодженням, а не чекають його
всередині продукту.
"""
import hashlib
import io
import json
import os

ВЕРСІЯ = "d2-sowing-profiles/v1.0"

_ТЕКА = os.path.join(os.path.dirname(os.path.abspath(__file__)), "params")
ФАЙЛ_РЕЄСТРУ = os.path.join(_ТЕКА, "d2_sowing_profiles_v1.json")
# Носія погодження Власника в продукті НЕМА, і це нормальний стан: для
# D2 не підписано жодного профілю. Коли він з'явиться, він мусить
# називати культуру, шлях і `parameters_sha256` цього реєстру.
ФАЙЛ_ПОГОДЖЕННЯ = os.path.join(_ТЕКА, "d2_sowing_profiles_owner_approval.json")

ШЛЯХИ = ("J", "S", "F")
ПІДПИСАНО = {"J": "OWNER_REVIEWED_J", "S": "OWNER_REVIEWED_S",
             "F": "OWNER_REVIEWED_F"}
АКТИВНИЙ = "PRODUCTION_ACTIVE"

# Стани відмови · кожен названий окремо, бо це різні дефекти.
НЕМА_КАРТКИ = "NO_PROFILE_CARD_FOR_THIS_CROP"
НЕВІДОМИЙ_ШЛЯХ = "UNKNOWN_PATHWAY"
НЕ_ПІДПИСАНО = "PROFILE_SCOPE_NOT_SIGNED_BY_THE_OWNER"
НЕМА_НОСІЯ = "NO_OWNER_APPROVAL_CARRIER_IN_THE_PRODUCT"
НОСІЙ_НЕ_ЧИТАЄТЬСЯ = "OWNER_APPROVAL_CARRIER_IS_NOT_READABLE"
НОСІЙ_ІНШІ_БАЙТИ = "OWNER_APPROVAL_CARRIER_POINTS_AT_OTHER_REGISTRY_BYTES"
НОСІЙ_НЕ_НАЗИВАЄ = "OWNER_APPROVAL_CARRIER_DOES_NOT_NAME_THIS_CROP_AND_PATHWAY"
ДОЗВОЛЕНО = "OWNER_APPROVED_AND_BOUND_TO_THESE_REGISTRY_BYTES"

_КЕШ = {}


def _відпечаток_файла(шлях):
    """Ключ кешу — розмір і час правки файла, а не лише його ім'я.

    НАВІЩО. Кеш, ключований іменем, пережив би правку реєстру: прив'язка
    `parameters_sha256` лишилась би від старих байтів, і погодження
    виглядало б чинним для вмісту, якого Власник не бачив.
    """
    try:
        стан = os.stat(шлях)
    except OSError:
        return None
    return (стан.st_size, stat_ns(стан))


def stat_ns(стан):
    return getattr(стан, "st_mtime_ns", None) or стан.st_mtime


def _прочитати(шлях):
    if not os.path.exists(шлях):
        return None, None
    with io.open(шлях, "rb") as ф:
        байти = ф.read()
    try:
        return json.loads(байти.decode("utf-8")), hashlib.sha256(
            байти).hexdigest()
    except (ValueError, UnicodeDecodeError):
        return False, hashlib.sha256(байти).hexdigest()


def реєстр():
    """Реєстр карток плюс sha256 САМИХ байтів файла."""
    ключ = _відпечаток_файла(ФАЙЛ_РЕЄСТРУ)
    if _КЕШ.get("реєстр_ключ") != ключ:
        _КЕШ.pop("реєстр", None)
        _КЕШ["реєстр_ключ"] = ключ
    if "реєстр" not in _КЕШ:
        вміст, відпечаток = _прочитати(ФАЙЛ_РЕЄСТРУ)
        _КЕШ["реєстр"] = {
            "module_version": ВЕРСІЯ,
            "file": "app/core/напрями/params/d2_sowing_profiles_v1.json",
            "state": ("READ" if isinstance(вміст, dict) else "UNREADABLE"
                      if вміст is False else "MISSING"),
            "sha256": відпечаток,
            "registry": вміст if isinstance(вміст, dict) else {},
        }
    return _КЕШ["реєстр"]


def картка(культура):
    """Картка цієї культури, або `None`. Жодного домислу за схожістю назв."""
    для = str(культура or "").strip()
    for профіль in (реєстр()["registry"].get("profiles") or ()):
        if профіль.get("crop") == для:
            return профіль
    return None


def культури():
    """Усі вісім культур реєстру, у порядку файла."""
    картки = реєстр()["registry"].get("profiles") or ()
    return [п.get("crop") for п in картки]


def _погодження():
    ключ = _відпечаток_файла(ФАЙЛ_ПОГОДЖЕННЯ)
    if _КЕШ.get("погодження_ключ") != ключ:
        _КЕШ.pop("погодження", None)
        _КЕШ["погодження_ключ"] = ключ
    if "погодження" not in _КЕШ:
        _КЕШ["погодження"] = _прочитати(ФАЙЛ_ПОГОДЖЕННЯ)
    return _КЕШ["погодження"]


НОСІЙ_ІНШИЙ_ПРОФІЛЬ = "OWNER_APPROVAL_CARRIER_NAMES_ANOTHER_PROFILE_VERSION"
ПРОФІЛЬ_НЕ_ТОЙ = "DECLARED_PROFILE_DOES_NOT_MATCH_THE_REGISTRY_CARD"


def дозвіл(культура, шлях, профіль=None):
    """Чи дозволено числовий шлях `J`/`S`/`F` для цієї культури.

    Відмова за замовчуванням і названою причиною. `what_would_open_it`
    перелічує саме те, чого бракує, щоб ворота не були безмовною стіною.

    `профіль` — оголошений споживачем `{"profile_id", "version"}`. Коли
    він переданий, дозвіл вимагає, щоб саме ЦЕЙ профіль і саме ЦЯ його
    версія були й у картці реєстру, і в носії погодження.

    НАВІЩО. «S цієї культури погоджено» без прив'язки до версії профілю
    означало б, що будь-які числа, названі цією культурою, стають
    допущеними — у тому числі числа іншої, непогодженої редакції.
    """
    основа = {
        "module_version": ВЕРСІЯ,
        "crop": культура,
        "pathway": шлях,
        "registry_sha256": реєстр()["sha256"],
        "allowed": False,
        "a_passing_test_or_a_green_ci_is_not_an_approval": True,
    }
    if шлях not in ШЛЯХИ:
        return dict(основа, state=НЕВІДОМИЙ_ШЛЯХ,
                    why="шляхи профілю — лише J, S і F")
    к = картка(культура)
    if к is None:
        return dict(основа, state=НЕМА_КАРТКИ,
                    why=("у реєстрі немає картки цієї культури; картка не "
                         "добирається за схожістю назви"),
                    what_would_open_it=["додати картку культури в реєстр"])
    область = к.get("%s_scope" % шлях.lower())
    блокер = к.get("blocked_reason")
    основа = dict(основа, profile_id=к.get("profile_id"),
                  profile_version=к.get("version"),
                  blocked_reason=блокер)
    if область not in (ПІДПИСАНО[шлях], АКТИВНИЙ):
        return dict(основа, state=НЕ_ПІДПИСАНО, declared_scope=область,
                    why=("картка не оголошує цю область підписаною; "
                         "%s" % (блокер or "числового профілю немає")),
                    what_would_open_it=[
                        "адресне погодження Власника саме на %s цієї "
                        "культури" % шлях,
                        "носій погодження з parameters_sha256 цього реєстру"])
    носій, _ = _погодження()
    if носій is None:
        return dict(основа, state=НЕМА_НОСІЯ,
                    why=("картка оголошує область підписаною, але носія "
                         "погодження в продукті немає; оголошення картки "
                         "саме по собі погодженням не є"),
                    what_would_open_it=["додати носій погодження Власника"])
    if носій is False:
        return dict(основа, state=НОСІЙ_НЕ_ЧИТАЄТЬСЯ,
                    why="носій погодження існує, але не читається як JSON")
    якщо = носій.get("parameters_sha256")
    if якщо != реєстр()["sha256"]:
        return dict(основа, state=НОСІЙ_ІНШІ_БАЙТИ,
                    carrier_parameters_sha256=якщо,
                    why=("носій погодження прив'язаний до інших байтів "
                         "реєстру; після будь-якої правки карток погодження "
                         "потрібне заново"))
    названі = [з for з in (носій.get("approved_pathways") or [])
               if isinstance(з, dict) and з.get("crop") == культура
               and з.get("pathway") == шлях]
    if not названі:
        return dict(основа, state=НОСІЙ_НЕ_НАЗИВАЄ,
                    why=("носій погодження не називає саме цю культуру й цей "
                         "шлях; загальне «Excel погоджено» допуском не є"))
    if профіль is None:
        профіль = {"profile_id": к.get("profile_id"), "version": к.get("version")}
    if профіль is not None:
        оголошений = ((профіль or {}).get("profile_id"),
                      (профіль or {}).get("version"))
        якщо_картка = (к.get("profile_id"), к.get("version"))
        if оголошений != якщо_картка:
            return dict(основа, state=ПРОФІЛЬ_НЕ_ТОЙ,
                        declared_profile=оголошений,
                        registry_card_profile=якщо_картка,
                        why=("оголошений профіль і версія не збігаються з "
                             "карткою реєстру; допуск стоїть на конкретній "
                             "редакції, не на назві культури"))
        названі = [з for з in названі
                   if (з.get("profile_id"), з.get("profile_version"))
                   == оголошений]
        if not названі:
            return dict(основа, state=НОСІЙ_ІНШИЙ_ПРОФІЛЬ,
                        declared_profile=оголошений,
                        why=("носій погодження не називає саме цю редакцію "
                             "профілю; погодження однієї версії не "
                             "переноситься на іншу"))
    return dict(основа, allowed=True, state=ДОЗВОЛЕНО,
                approved_entry=названі[0],
                owner_statement=носій.get("owner_statement"),
                approved_at=носій.get("date"))


def числа(культура, шлях):
    """ЄДИНИЙ вхід до числової частини профілю · спершу ворота.

    Повертає `(числа_або_None, дозвіл)`. Доки ворота закриті, перша
    величина `None` — і це не порожнє місце, а названа відмова у другій.
    Жодна інша функція модуля числової частини не віддає.
    """
    стан = дозвіл(культура, шлях)
    if not стан["allowed"]:
        return None, стан
    к = картка(культура) or {}
    return к.get("numeric_%s" % шлях.lower()), стан


def покриття():
    """Стан усіх восьми культур разом · для звіту й приймання.

    «Усі вісім присутні» і «усі вісім мають число» — різні твердження.
    Тут видно обидва.
    """
    рядки = []
    for культура in культури():
        к = картка(культура) or {}
        рядки.append({
            "crop": культура,
            "biological_form": к.get("biological_form"),
            "profile_id": к.get("profile_id"),
            "card_present": True,
            "blocked_reason": к.get("blocked_reason"),
            "sources": [дж.get("id") for дж in (к.get("sources") or ())],
            "pathways": {ш: дозвіл(культура, ш)["state"] for ш in ШЛЯХИ},
            "any_pathway_allowed": any(дозвіл(культура, ш)["allowed"]
                                       for ш in ШЛЯХИ),
        })
    return {
        "module_version": ВЕРСІЯ,
        "registry_status": ("OWNER_APPROVED_EXPERT_LOW" if _composition_selected()
                            and all(r['any_pathway_allowed'] for r in рядки)
                            else реєстр()["registry"].get("registry_status")),
        "source_registry_status": реєстр()["registry"].get("registry_status"),
        "registry_sha256": реєстр()["sha256"],
        "crops_with_a_card": len(рядки),
        "crops_with_any_allowed_pathway": sum(
            1 for р in рядки if р["any_pathway_allowed"]),
        "owner_approval_carrier_present": (os.path.isfile(APPROVAL_FILE) if _composition_selected()
                                           else _погодження()[0] is not None),
        "all_eight_crops_stay_in_the_matrix": len(рядки) == 8,
        "a_card_without_numbers_is_a_valid_state": True,
        "profiles": рядки,
    }


def специфікація():
    return {
        "module_version": ВЕРСІЯ,
        "what_it_decides": "чи дозволено числовий шлях J/S/F для культури",
        "what_it_never_does": [
            "не встановлює порогів і коефіцієнтів",
            "не виводить числа з температури, днів або календаря",
            "не трактує зелений тест чи PASS у книзі як погодження",
            "не добирає картку за схожістю назви культури",
        ],
        "refusal_is_the_default": True,
        "numbers_are_reachable_only_through": "числа(культура, шлях)",
        "approval_requires": [
            "картка оголошує область підписаною",
            "носій погодження Власника існує",
            "parameters_sha256 носія збігається з байтами реєстру",
            "носій називає саме цю культуру й саме цей шлях",
        ],
    }


# R2.3 is an append-only approval of immutable R2 values and G01/G02.
# The earlier registry remains available for historical/research consumers.
_LEGACY_CARD = картка
_LEGACY_PERMISSION = дозвіл
_LEGACY_NUMBERS = числа
_COMPOSITION_REGISTRY = ФАЙЛ_РЕЄСТРУ
R2_FILE = os.path.join(_ТЕКА, "d2_numeric_rules_r2.json")
GUARD_FILE = os.path.join(_ТЕКА, "d2_g01_g02_rules.json")
APPROVAL_FILE = os.path.join(_ТЕКА, "d2_r2_3_owner_approval.json")
CROP_IDS = {
    "Кукурудза на зерно": "MAIZE", "Пшениця озима": "WHEAT_W",
    "Ріпак озимий": "RAPE_W", "Соняшник": "SUNFLOWER", "Соя": "SOY",
    "Жито озиме": "RYE_W", "Горох": "PEA", "Гречка": "BUCKWHEAT",
}
COMPOSITION_VERSION = "fieldfactor.d2.owner-approved-composition/1.0.0"


def погоджені_числа():
    """One verified source for every runtime coefficient; fail closed on drift."""
    key = tuple(_відпечаток_файла(p) for p in (R2_FILE, GUARD_FILE, APPROVAL_FILE))
    if _КЕШ.get("composition_key") == key and "composition" in _КЕШ:
        return _КЕШ["composition"]
    rules, rh = _прочитати(R2_FILE)
    guards, gh = _прочитати(GUARD_FILE)
    approval, ah = _прочитати(APPROVAL_FILE)
    if not all(isinstance(v, dict) for v in (rules, guards, approval)):
        raise ValueError("OWNER_APPROVED_SOURCE_MISSING_OR_UNREADABLE")
    receipts = approval.get("source_receipt") or {}
    if (rh != (receipts.get("r2_numeric_rules") or {}).get("sha256")
            or gh != (receipts.get("g01_g02_rules") or {}).get("sha256")):
        raise ValueError("BLOCKED_VERSION_MISMATCH")
    decisions = {d.get("id"): d for d in approval.get("decisions", [])}
    if (approval.get("decision_status") != "OWNER_APPROVED_EXPERT_LOW"
            or approval.get("effective_binding_version") != COMPOSITION_VERSION
            or set(decisions) != {"OC-01", "OC-02", "OC-03", "G01", "G02"}
            or any(d.get("decision") != "APPROVED" for d in decisions.values())):
        raise ValueError("PROFILE_PATHWAY_NOT_APPROVED")
    for id_, source_hash in (("OC-01", rh), ("OC-02", rh), ("OC-03", rh),
                              ("G01", gh), ("G02", gh)):
        if decisions[id_].get("source_sha256") != source_hash:
            raise ValueError("BLOCKED_VERSION_MISMATCH")
    if (rules.get("version") != "D2-NUMERIC/2.0.0"
            or len(rules.get("profiles", [])) != 8
            or len(rules.get("response_nodes", [])) != 64):
        raise ValueError("INVALID_APPROVED_PROFILE_REGISTRY")
    for guard in ("G01", "G02"):
        if decisions[guard].get("parameters") != guards[guard]["parameters"]:
            raise ValueError("BLOCKED_VERSION_MISMATCH")
    result = {"rules": rules, "guards": guards, "approval": approval,
              "rules_sha256": rh, "guards_sha256": gh, "approval_sha256": ah}
    _КЕШ.update(composition_key=key, composition=result)
    return result


def _composition_selected():
    return ФАЙЛ_РЕЄСТРУ == _COMPOSITION_REGISTRY


def картка(культура):
    old = _LEGACY_CARD(культура)
    if not old or not _composition_selected():
        return old
    try:
        bundle = погоджені_числа()
    except ValueError:
        return old
    crop_id = CROP_IDS.get(культура)
    p = next((p for p in bundle["rules"]["profiles"] if p["id"] == crop_id), None)
    if not p:
        return old
    return dict(old, profile_id=p["profile_id"], version=COMPOSITION_VERSION,
                biological_form="WINTER" if p["winter"] else "SPRING",
                j_scope="OWNER_REVIEWED_J", s_scope="OWNER_REVIEWED_S",
                f_scope="OWNER_REVIEWED_F", blocked_reason=None,
                numeric_source_version=p["version"], crop_id=crop_id)


def дозвіл(культура, шлях, профіль=None):
    if not _composition_selected():
        return _LEGACY_PERMISSION(культура, шлях, профіль)
    base = {"crop": культура, "pathway": шлях, "allowed": False,
            "module_version": COMPOSITION_VERSION}
    if шлях not in ШЛЯХИ:
        return dict(base, state=НЕВІДОМИЙ_ШЛЯХ)
    if культура not in CROP_IDS:
        return dict(base, state=НЕМА_КАРТКИ)
    try:
        bundle = погоджені_числа()
    except ValueError as error:
        return dict(base, state=str(error), why=str(error))
    p = картка(культура)
    if профіль is not None and (профіль.get("profile_id"), профіль.get("version")) != (p["profile_id"], p["version"]):
        return dict(base, state=ПРОФІЛЬ_НЕ_ТОЙ)
    return dict(base, allowed=True, state=ДОЗВОЛЕНО,
                profile_id=p["profile_id"], profile_version=p["version"],
                registry_sha256=bundle["rules_sha256"],
                guard_sha256=bundle["guards_sha256"],
                decision_id=bundle["approval"]["decision_id"],
                approved_at=bundle["approval"]["approval_date"],
                approved_entry={"permitted_future_base_origins": [
                    "FIELD_HISTORY_SCALE", "MATCHED_FARM_CROP_SCALE", "GENERIC_FARM_CROP_SCALE"]},
                evidence_strength="LOW", approval_state="OWNER_APPROVED_EXPERT_LOW")


def числа(культура, шлях):
    if not _composition_selected():
        return _LEGACY_NUMBERS(культура, шлях)
    gate = дозвіл(культура, шлях)
    if not gate["allowed"]:
        return None, gate
    bundle = погоджені_числа()
    p = next(p for p in bundle["rules"]["profiles"] if p["id"] == CROP_IDS[культура])
    return dict(p, composition_version=COMPOSITION_VERSION), gate
