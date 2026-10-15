# -*- coding: utf-8 -*-
"""Оголошена Власником технологія господарства · приватний шар із походженням.

ЧОМУ ЦЕЙ ШАР ІСНУЄ. Журнал операцій цього господарства не має колонки
міжряддя — жодного рядка. Через це два загальні комбінаційні рядки
кукурудзи (`G-C02`, `G-C03`) ніколи не ставали придатними: вони
обмежують міжряддя, а факту не було, і матриця правильно казала
`ROW_CONSTRAINS_ROW_SPACING_BUT_THE_OPERATION_HAS_NO_DOCUMENTED_SPACING`.
Власник оголосив фактичну історичну технологію свого господарства. Це
НЕ вимір і НЕ запис операції — це третій, названий клас факту.

ЧОТИРИ КЛАСИ, А НЕ ОДНЕ «ЗНАЧЕННЯ». Порядок використання оголошено
додатком R1 §3.1 і реалізований тут буквально:

    1  `RECORDED_OPERATION_ENTRY`      конкретний документований запис
    2  `OWNER_DECLARED_CROP_PRACTICE`  підтверджена технологія цього
                                       господарства в межах оголошеного
                                       історичного scope
    3  `SCENARIO_PARAMETER`            явно вибраний сценарний параметр
    4  `UNKNOWN`                       з причиною

ОРИГІНАЛ НЕ ПЕРЕПИСУЄТЬСЯ. Жодна функція цього модуля не змінює
`agronomy.json`. Запис операції лишається тим, чим був; оголошення
живе окремим файлом і окремим ключем, а результат розв'язання НЕСЕ
обидва: `effective` і `recorded`. Якщо вони різні — це видно, а не
згладжено.

ЦЕ НЕ ГЛОБАЛЬНА НОРМА ПРОДУКТУ. Оголошення прив'язане до `farm_id` і
до SHA-256 канонічного реєстру полів. Для іншого господарства збіг
назви культури або локального коду поля НЕ підтягує ці значення — так
само, як для модельованого ґрунту. Перевірка тут та сама і з тієї ж
причини.

ЦЕ НЕ ПРИПИС НА МАЙБУТНЄ. Власник описав, як господарство СІЯЛО.
`is_a_future_prescription` завжди `False`, і scope називає сезони, до
яких оголошення застосовне. Технологія, якою сіяли десять років,
не стає рекомендацією сіяти так наступного року.

НЕОДНОЗНАЧНЕ НЕ СТАЄ ПІДТВЕРДЖЕНИМ. Про соняшник сказано «не 70» —
речення, яке не називає числа і навіть не каже впевнено, що 70 там не
було. Таке оголошення потрапляє у `ambiguous` і дає `UNKNOWN` з
причиною, а не тихе число. Культура, про яку Власник не казав нічого,
теж лишається `UNKNOWN`: порожнє місце в оголошенні — не дозвіл
вгадати.
"""
import hashlib
import json
import math
import pathlib

from app.core.еталон import джерела as ДЖ

ВЕРСІЯ = "owner-declared-practice/1.0.0"

# ── КЛАСИ ПОХОДЖЕННЯ ────────────────────────────────────────────────────
ЗАПИС = "RECORDED_OPERATION_ENTRY"
ОГОЛОШЕНО = "OWNER_DECLARED_CROP_PRACTICE"
СЦЕНАРІЙ = "SCENARIO_PARAMETER"
НЕВІДОМО = "UNKNOWN"

ПОРЯДОК = (ЗАПИС, ОГОЛОШЕНО, СЦЕНАРІЙ, НЕВІДОМО)

# ── ПРИЧИНИ, КОЖНА НАЗВАНА ──────────────────────────────────────────────
НЕМА_ШАРУ = "NO_OWNER_DECLARATION_LAYER_FOR_THIS_FARM"
НЕМА_КУЛЬТУРИ = "OWNER_DECLARED_NOTHING_FOR_THIS_CROP"
НЕМА_ВИМІРУ = "OWNER_DECLARATION_FOR_THIS_CROP_OMITS_THIS_DIMENSION"
НЕОДНОЗНАЧНО = "OWNER_SENTENCE_IS_AMBIGUOUS_AND_NAMES_NO_VALUE"
ПОЗА_SCOPE = "SEASON_IS_OUTSIDE_THE_DECLARED_HISTORICAL_SCOPE"
ВИТІСНЕНО = "A_DOCUMENTED_OPERATION_ENTRY_OVERRIDES_THE_DECLARATION"

# ── СТАНИ НОСІЯ · дослівно за зразком модельованого ґрунту ──────────────
НОСІЙ_ОК = "PRACTICE_CARRIER_EXACT_PROVENANCE_VERIFIED"
НОСІЙ_НЕМА = "PRACTICE_CARRIER_ABSENT"
НОСІЙ_ВІДХИЛЕНО = "PRACTICE_CARRIER_REJECTED_UNVERIFIED_PROVENANCE"
НОСІЙ_ФЕРМА = "PRACTICE_CARRIER_INVALID_FARM"
НОСІЙ_РЕЄСТР = "PRACTICE_CARRIER_MISSING_REGISTRY"

ІМʼЯ_ФАЙЛУ = "оголошена_практика.json"

# Виміри, які цей шар має право нести. Перелік закритий НАВМИСНО:
# оголошення — не чорний хід, яким у контекст заходить довільне поле.
ВИМІРИ = ("row_spacing_cm", "irrigation_present")


def _безпечний_farm(farm_id):
    return (isinstance(farm_id, str) and farm_id.strip()
            and farm_id == farm_id.strip()
            and not farm_id.startswith((".", "_"))
            and not any(c in farm_id for c in ("/", "\\", "\x00")))


def прочитати(корінь, farm_id):
    """`(оголошення, провенанс)` для САМЕ цього господарства.

    Перевірка власності та сама, що в модельованого ґрунту: оголошення
    мусить назвати `farm_id` і точний SHA-256 сирих байтів канонічного
    реєстру полів. Інакше це оголошення не про це господарство, і
    підставляти його числа нікому не дозволено.
    """
    корінь = pathlib.Path(корінь)
    if not _безпечний_farm(farm_id):
        return {}, {"state": НОСІЙ_ФЕРМА, "version": ВЕРСІЯ,
                    "why": "unsafe or missing farm identity"}
    реєстр_шлях = корінь / ДЖ.ДЖЕРЕЛА["field_registry"][0]
    if not реєстр_шлях.is_file():
        return {}, {"state": НОСІЙ_РЕЄСТР, "version": ВЕРСІЯ,
                    "why": "канонічного реєстру полів немає, тому "
                           "підтвердити власність оголошення нічим"}
    try:
        сирі = реєстр_шлях.read_bytes()
    except OSError:
        return {}, {"state": НОСІЙ_РЕЄСТР, "version": ВЕРСІЯ}
    відпечаток = hashlib.sha256(сирі).hexdigest()
    шляхи = (
        (корінь / farm_id / "_АІК_звіт" / "практика" / ІМʼЯ_ФАЙЛУ,
         "FARM_SCOPED"),
        (корінь / "_АІК_звіт" / "практика" / ІМʼЯ_ФАЙЛУ, "LEGACY_SHARED"),
    )
    відхилено = []
    for шлях, походження in шляхи:
        if not шлях.exists():
            continue
        if шлях.is_symlink() or not шлях.is_file():
            відхилено.append("PRACTICE_CARRIER_SYMLINK_OR_NOT_FILE")
            continue
        try:
            документ = json.loads(шлях.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            відхилено.append("PRACTICE_CARRIER_UNREADABLE")
            continue
        if not isinstance(документ, dict):
            відхилено.append("PRACTICE_CARRIER_INVALID_SCHEMA")
            continue
        провенанс = документ.get("provenance")
        культури = документ.get("crops")
        if not isinstance(провенанс, dict) or not isinstance(культури, dict):
            відхилено.append("PRACTICE_CARRIER_MISSING_PROVENANCE_OR_CROPS")
            continue
        if провенанс.get("farm_id") != farm_id:
            відхилено.append("PRACTICE_CARRIER_DIFFERENT_OR_UNDECLARED_FARM")
            continue
        if провенанс.get("field_registry_sha256") != відпечаток:
            відхилено.append(
                "PRACTICE_CARRIER_DIFFERENT_OR_UNDECLARED_REGISTRY")
            continue
        неоднозначні = документ.get("ambiguous")
        неоднозначні = (неоднозначні
                        if isinstance(неоднозначні, dict) else {})
        оголошення = {
            "crops": {назва: запис for назва, запис in культури.items()
                      if isinstance(запис, dict)},
            "ambiguous": {назва: запис
                          for назва, запис in неоднозначні.items()
                          if isinstance(запис, dict)},
            "provenance": провенанс,
            # Separate scenario inputs, never historical practice facts.
            "modelled_seed_weights": документ.get("modelled_seed_weights", {}),
            "seeding_rate_clarifications": (
                документ.get("seeding_rate_clarifications", [])
                if isinstance(документ.get("seeding_rate_clarifications", []), list) else []),
            # Explicit, field/season scoped permissions for conditional models.
            # These are neither observations nor crop-wide practice defaults.
            "conditional_genotype_scenarios": (
                документ.get("conditional_genotype_scenarios", [])
                if isinstance(документ.get("conditional_genotype_scenarios", []), list) else []),
            # Price records use the same verified farm/registry boundary.
            "seed_price_records": (документ.get("seed_price_records", [])
                                   if isinstance(документ.get("seed_price_records", []), list) else []),
        }
        return оголошення, {
            "state": НОСІЙ_ОК,
            "version": ВЕРСІЯ,
            "origin": походження,
            "farm_matches": True,
            "registry_sha256_matches": True,
            "declared_crops": sorted(оголошення["crops"]),
            "declared_but_ambiguous_crops": sorted(оголошення["ambiguous"]),
            "declared_on": провенанс.get("declared_on"),
            "declaration_version": провенанс.get("version"),
            "source_is_an_owner_statement_not_a_measurement": True,
            "is_a_future_prescription": False,
            "a_matching_crop_name_on_another_farm_inherits_nothing": True,
        }
    return {}, {
        "state": НОСІЙ_ВІДХИЛЕНО if відхилено else НОСІЙ_НЕМА,
        "version": ВЕРСІЯ,
        "rejected_reason_codes": sorted(set(відхилено)),
        "declared_crops": [],
        "missing_is_not_a_default": True,
    }


def модельна_м1000(культура, оголошення=None):
    """Owner-fixed LOW input from the already farm/registry-verified carrier.

    It applies to assessments until replaced, not to seed-lot fact coverage.
    Crop-specific values never become product-wide defaults.
    """
    оголошення = оголошення or {}
    значення = оголошення.get("modelled_seed_weights")
    if not isinstance(значення, dict):
        return None
    запис = значення.get(культура)
    if not isinstance(запис, dict):
        return None
    маса = запис.get("value_g")
    if (isinstance(маса, bool) or not isinstance(маса, (int, float))
            or not math.isfinite(маса) or маса <= 0
            or запис.get("status") != "OWNER_APPROVED_LOW"
            or запис.get("applies_until") != "OWNER_REPLACES_OR_REVOKES"
            or not запис.get("source_locator") or not запис.get("declared_on")):
        return None
    return {
        "crop": культура, "value_g": float(маса),
        "origin": "OWNER_APPROVED_FARM_TSW_ASSUMPTION",
        "evidence_strength": "LOW", "is_a_measurement": False,
        "counts_towards_factual_coverage": False,
        "declared_on": запис["declared_on"],
        "source_locator": запис["source_locator"],
        "applies_until": запис["applies_until"],
        "farm_id": (оголошення.get("provenance") or {}).get("farm_id"),
    }


def _у_scope(запис, сезон):
    """Чи оголошення поширюється на цей сезон.

    `ALL_RECORDED_SEASONS` означає «усі сезони вже записаної історії» —
    саме це Власник і оголосив. Явний перелік років звужує. Жодна
    форма scope не поширює оголошення на майбутнє.
    """
    scope = запис.get("applies_to_seasons")
    if scope in (None, "ALL_RECORDED_SEASONS"):
        return True, "ALL_RECORDED_SEASONS"
    if isinstance(scope, list):
        try:
            роки = {int(р) for р in scope}
        except (TypeError, ValueError):
            return False, "DECLARED_SCOPE_IS_NOT_A_LIST_OF_YEARS"
        if сезон is None:
            return False, "SEASON_UNKNOWN_SO_A_YEAR_SCOPE_CANNOT_BE_VERIFIED"
        return (int(сезон) in роки), "DECLARED_YEARS"
    return False, "DECLARED_SCOPE_IS_NOT_RECOGNISED"


def розвʼязати(вимір, культура, сезон, записане=None, оголошення=None,
               сценарій=None):
    """Один вимір, чотири класи, повне походження · нічого не вгадано.

    Повертає словник, у якому `value` — те, чим має користуватися
    розрахунок, а `recorded_value` — те, що насправді стоїть у журналі.
    Коли оголошення витісняється записом, воно лишається видимим у
    `declaration_present_but_overridden`: пріоритет мусить бути
    простежуваним, а не безслідним.
    """
    if вимір not in ВИМІРИ:
        raise ValueError("цей шар не несе виміру %r" % (вимір,))
    оголошення = оголошення or {}
    основа = {
        "dimension": вимір,
        "crop": культура,
        "season": сезон,
        "layer_version": ВЕРСІЯ,
        "recorded_value": записане,
        "is_a_future_prescription": False,
    }

    # ── 1 · КОНКРЕТНИЙ ЗАПИС ОПЕРАЦІЇ ────────────────────────────────
    #
    # Явний операційний виняток має пріоритет НАД оголошенням, і це
    # прямий текст R1 §3.1. Власник сказав «кукурудза завжди 70, якщо
    # таблиця господарства не записує інше» — тобто сам віддав
    # першість записові.
    if записане is not None:
        запис_культури = (оголошення.get("crops") or {}).get(культура) or {}
        було = запис_культури.get(вимір)
        return dict(
            основа,
            value=записане,
            origin=ЗАПИС,
            source_locator="agronomy.json · операція поле-року",
            declaration_present_but_overridden=(
                {"declared_value": було, "why": ВИТІСНЕНО}
                if було is not None else None),
            why="документований запис операції сильніший за оголошену "
                "технологію; оголошення не вписується поверх оригіналу",
        )

    # ── 2 · ОГОЛОШЕНА ТЕХНОЛОГІЯ ЦЬОГО ГОСПОДАРСТВА ──────────────────
    неоднозначне = (оголошення.get("ambiguous") or {}).get(культура) or {}
    if неоднозначне.get("dimension") == вимір:
        return dict(
            основа, value=None, origin=НЕВІДОМО, reason=НЕОДНОЗНАЧНО,
            owner_sentence_is_quoted_not_interpreted=True,
            ambiguity=неоднозначне.get("why"),
            why="Власник сказав про цю культуру щось, що не називає "
                "числа. Неоднозначне речення не стає підтвердженим "
                "історичним фактом",
        )
    if not оголошення.get("crops"):
        return dict(основа, value=None, origin=НЕВІДОМО, reason=НЕМА_ШАРУ)
    запис_культури = оголошення["crops"].get(культура)
    if not isinstance(запис_культури, dict):
        return dict(основа, value=None, origin=НЕВІДОМО,
                    reason=НЕМА_КУЛЬТУРИ,
                    declared_crops=sorted(оголошення["crops"]),
                    why="культура, про яку Власник не оголошував нічого, "
                        "не успадковує оголошення іншої культури")
    значення = запис_культури.get(вимір)
    if значення is None:
        return dict(основа, value=None, origin=НЕВІДОМО, reason=НЕМА_ВИМІРУ)
    if вимір == "irrigation_present" and not isinstance(значення, bool):
        return dict(основа, value=None, origin=НЕВІДОМО,
                    reason="IRRIGATION_DECLARATION_MUST_BE_BOOLEAN")
    у_scope, яке = _у_scope(запис_культури, сезон)
    if not у_scope:
        return dict(основа, value=None, origin=НЕВІДОМО, reason=ПОЗА_SCOPE,
                    declared_scope=запис_культури.get("applies_to_seasons"),
                    scope_kind=яке)
    провенанс = оголошення.get("provenance") or {}
    return dict(
        основа,
        value=значення if вимір == "irrigation_present" else float(значення),
        origin=ОГОЛОШЕНО,
        source_locator=(провенанс.get("source_locator")
                        or "оголошення Власника · приватний шар практики"),
        declared_on=провенанс.get("declared_on"),
        scope={
            "farm_id": провенанс.get("farm_id"),
            "crop": культура,
            "seasons": яке,
            "applies_to": "HISTORICAL_REPLAY_OF_THE_RECORDED_SEASONS",
        },
        source_class="OWNER_STATEMENT",
        is_a_measurement=False,
        is_a_manufacturer_passport=False,
        why=(запис_культури.get("why")
             or "підтверджена Власником технологія цього господарства й "
                "цієї культури в межах записаної історії"),
    )


def сценарний(вимір, культура, сезон, значення, scenario_id, чому=None):
    """Явно позначений сценарний параметр · клас 3, не факт.

    Сценарне число існує, щоб прогнати механізм там, де факту немає.
    Воно НЕ входить у фактичне покриття й несе власний `scenario_id`,
    щоб жоден підрахунок не змішав його з історією.
    """
    if вимір not in ВИМІРИ:
        raise ValueError("цей шар не несе виміру %r" % (вимір,))
    if not scenario_id:
        raise ValueError("сценарне значення без scenario_id не існує")
    return {
        "dimension": вимір,
        "crop": культура,
        "season": сезон,
        "layer_version": ВЕРСІЯ,
        "value": (значення if вимір == "irrigation_present" else
                  None if значення is None else float(значення)),
        "origin": СЦЕНАРІЙ,
        "scenario_id": scenario_id,
        "recorded_value": None,
        "is_a_future_prescription": False,
        "counts_towards_factual_coverage": False,
        "enters_p2": False,
        "why": чому or "сценарний параметр для перевірки механізму",
    }
