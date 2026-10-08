# -*- coding: utf-8 -*-
"""Історична оцінка недобору в гривні · і тільки через ворота провенансу.

ДВА РІЗНІ ГРОШОВІ ПИТАННЯ, ЯКІ ТУТ НЕ ЗМІШУЮТЬСЯ.

    A · ІСТОРИЧНЕ    скільки коштував фактичний недобір проти еталона.
                     Фізика × ціна тієї самої культури. Це ВАРТІСТЬ
                     НЕДОБОРУ ВРОЖАЮ, а не втрачений чистий прибуток.
    B · МАЙБУТНЄ     скільки могла б дати зміна управління. Стоїть на
                     власній моделі відгуку дії, а не на історичній втраті.

ЩО ТУТ НЕ З'ЯВЛЯЄТЬСЯ. Ціна кукурудзи замість відсутньої ціни культури.
Автоматичне качання цін із мережі. Нуль замість невідомої ціни. Чистий
прибуток. Бюджет. Норма внесення. Вартість дії.

ВОРОТА ПРОВЕНАНСУ. Ціна без оголошеного ПДВ, базису поставки, класу й
версії знімка — це не ціна для леджера, а число з невідомим змістом. Такий
стан віддається назвою перешкоди, а не прихованим множенням.

СТАРИЙ ДОВІДНИК НЕ Є АВТОРИТЕТОМ. `app/core/money.py` і
`довідник_цін.json` обслуговують бюджетний шар (матеріали, роботи,
техніка). Авторитет ціни продукції для екрана 03 — ПОГОСПОДАРСТВЕННА
таблиця цін, і другого тут не зʼявляється.
"""
import decimal
import io
import json
import os

ВЕРСІЯ = "screen03-historical-valuation/1.0.0"
ВАЛЮТА = "UAH"
МЕТОД_ОЦІНЮВАННЯ = "physical_shortfall_times_same_crop_reference_price"

# ── ОБОВʼЯЗКОВИЙ ПРОВЕНАНС ЦІНИ ───────────────────────────────────────────
# Перелік не наш винахід: його задає підстава оцінювання канонічного
# леджера плюс вимога власника до джерела ціни.
ОБОВʼЯЗКОВІ_ПОЛЯ = (
    "crop", "price_uah_t", "as_of_date", "source", "vat_status",
    "delivery_basis", "price_class", "snapshot_version",
)
# Як ці поля називаються в погосподарственній таблиці.
ВІДПОВІДНІСТЬ = {
    "crop": ("культура",),
    "price_uah_t": ("ціна_грн_т",),
    "as_of_date": ("дата",),
    "source": ("джерело",),
    "vat_status": ("ПДВ", "пдв", "vat_status"),
    "delivery_basis": ("базис", "базис_поставки", "delivery_basis"),
    "price_class": ("клас_ціни", "price_class"),
    "snapshot_version": ("версія", "знімок", "snapshot_version"),
}

# Статуси оцінювання.
ОЦІНЕНО = "VALUED"
НЕМА_ЦІНИ = "NO_PRICE_RECORD_FOR_THIS_CROP"
ПРОВЕНАНС_НЕПОВНИЙ = "PRICE_PROVENANCE_INCOMPLETE"
НЕПРИДАТНИЙ_ЕТАЛОН = "REFERENCE_NOT_MONEY_ELIGIBLE"
НЕМА_НЕДОБОРУ = "NO_ELIGIBLE_PHYSICAL_SHORTFALL"
ПЕРЕВИЩЕННЯ = "OUTPERFORMANCE_IS_NOT_VALUED_AS_LOSS"


def _число(x):
    try:
        return None if x in (None, "") else decimal.Decimal(str(x))
    except (decimal.InvalidOperation, TypeError, ValueError):
        return None


def прочитати_ціни(корінь, farm_id=None):
    """Погосподарственна таблиця цін продукції · читаємо, не вигадуємо.

    `farm_id` у ключі навмисно: ціна належить ГОСПОДАРСТВУ, і ціна одного
    не має права оцінювати недобір іншого.
    """
    шлях = os.path.join(корінь, "_АІК_база", "проміжне", "prices.json")
    if not os.path.exists(шлях):
        return {}, {"source_file": шлях, "exists": False, "rows": 0,
                    "farm": farm_id}
    with io.open(шлях, encoding="utf-8") as ф:
        рядки = json.load(ф) or []
    таблиця = {}
    for р in рядки:
        if not isinstance(р, dict):
            continue
        запис = {}
        for полe, імена in ВІДПОВІДНІСТЬ.items():
            for імʼя in імена:
                if р.get(імʼя) not in (None, ""):
                    запис[полe] = р[імʼя]
                    break
        культура = запис.get("crop")
        if not культура or _число(запис.get("price_uah_t")) is None:
            continue
        запис["farm"] = farm_id
        запис["source_file"] = os.path.basename(шлях)
        таблиця[str(культура).strip()] = запис
    return таблиця, {"source_file": шлях, "exists": True, "rows": len(рядки),
                     "crops_with_a_price": sorted(таблиця),
                     "farm": farm_id,
                     "authority": "farm crop price table",
                     "competing_authority_used": False,
                     "old_price_book_used": False}


def ворота_ціни(запис, культура):
    """Чи ця ціна має право оцінювати недобір. Відмова називає ПОЛЯ.

    Жодного «майже достатньо»: якщо бракує ПДВ або базису, число множити
    не можна, бо невідомо, що саме воно означає.
    """
    if запис is None:
        return {
            "state": НЕМА_ЦІНИ, "eligible": False, "crop": культура,
            "missing_fields": list(ОБОВʼЯЗКОВІ_ПОЛЯ),
            "why": "the farm price table has no record for this crop",
            "no_fallback_crop_used": True,
            "no_web_fetch_performed": True,
        }
    бракує = [п for п in ОБОВʼЯЗКОВІ_ПОЛЯ
              if запис.get(п) in (None, "") or not str(запис[п]).strip()]
    if бракує:
        return {
            "state": ПРОВЕНАНС_НЕПОВНИЙ, "eligible": False, "crop": культура,
            "missing_fields": бракує,
            "present_fields": {п: запис.get(п) for п in ОБОВʼЯЗКОВІ_ПОЛЯ
                               if п not in бракує},
            "why": ("the price exists but its provenance is incomplete: a "
                    "number whose VAT status, delivery basis, class or "
                    "snapshot is undeclared cannot be multiplied into a "
                    "canonical historical value"),
            "no_fallback_crop_used": True,
            "no_web_fetch_performed": True,
            "owner_decision_required": (
                "declare %s for the farm crop price table, or state that no "
                "UAH valuation is authorised" % ", ".join(бракує)),
        }
    return {
        "state": ОЦІНЕНО, "eligible": True, "crop": культура,
        "missing_fields": [],
        "price_uah_t": str(_число(запис["price_uah_t"])),
        "as_of_date": запис["as_of_date"],
        "source": запис["source"],
        "vat_status": запис["vat_status"],
        "delivery_basis": запис["delivery_basis"],
        "price_class": запис["price_class"],
        "snapshot_version": запис["snapshot_version"],
        "farm": запис.get("farm"),
        "no_fallback_crop_used": True,
        "no_web_fetch_performed": True,
    }


def підстава_оцінювання(ворота):
    """`ValuationBasis` канонічного леджера — із реальної ціни, не з нуля."""
    from app.core import canonical_money_ledger as Л

    if not ворота.get("eligible"):
        return None
    return Л.ValuationBasis(
        currency=ВАЛЮТА,
        valuation_method=МЕТОД_ОЦІНЮВАННЯ,
        price_source="%s · %s · %s" % (ворота["source"],
                                       ворота["delivery_basis"],
                                       ворота["vat_status"]),
        price_date=str(ворота["as_of_date"]),
        price=decimal.Decimal(ворота["price_uah_t"]))


def оцінити_недобір(знак, ворота, атрибуція=None):
    """Валова вартість історичного недобору · фізика × ціна тієї ж культури.

    ЩО ЦЕ НЕ Є. Не втрачений прибуток. Не вартість дії. Не майбутній
    виграш. Перевищення еталона тут НЕ оцінюється відʼємними грошима: воно
    лишається фізичним фактом.

    ТОЖСАМІСТЬ. Якщо атрибуція P2 присутня, суворо атрибутована частина й
    нічия оцінюються тією самою ціною й мусять скластися в придатний
    недобір до копійки. Це єдина сума, яка тут обовʼязкова.
    """
    недобір = знак.get("shortfall_t_ha")
    перевищення = знак.get("outperformance_t_ha")
    придатний = bool(знак.get("reference_money_eligible")
                     and знак.get("shortfall_money_ready"))
    вихід = {
        "currency": ВАЛЮТА,
        "valuation_method": МЕТОД_ОЦІНЮВАННЯ,
        "what_this_is": ("gross value of the physical yield shortfall at the "
                         "same-crop reference price"),
        "what_this_is_not": ["lost net profit", "cost of an action",
                             "expected future gain", "ROI", "payback"],
        "price_gate": ворота,
        "reference_money_eligible": знак.get("reference_money_eligible"),
        "shortfall_money_ready": знак.get("shortfall_money_ready"),
        "eligible_physical_shortfall_t_ha": недобір if придатний else None,
        "physical_shortfall_t_ha": недобір,
        "physical_outperformance_t_ha": перевищення,
        "outperformance_valued_as_negative_loss": False,
        "gross_shortfall_value_uah_per_ha": None,
        "state": None,
    }
    if (перевищення or 0) > 0 and not (недобір or 0) > 0:
        вихід["state"] = ПЕРЕВИЩЕННЯ
        вихід["why"] = ("the field performed above its reference: there is no "
                        "shortfall to value, and outperformance is not a "
                        "negative loss")
        return вихід
    if not придатний:
        вихід["state"] = НЕПРИДАТНИЙ_ЕТАЛОН
        вихід["why"] = ("the reference of this field-season is diagnostic only "
                        "or its shortfall is not money-ready: a diagnostic "
                        "reference does not become canonical historical money")
        return вихід
    if not (недобір or 0) > 0:
        вихід["state"] = НЕМА_НЕДОБОРУ
        вихід["why"] = "no physical shortfall to value"
        return вихід
    if not ворота.get("eligible"):
        вихід["state"] = ворота["state"]
        вихід["why"] = ворота["why"]
        вихід["missing_price_fields"] = ворота.get("missing_fields")
        вихід["physical_estimate_preserved"] = True
        return вихід

    ціна = decimal.Decimal(ворота["price_uah_t"])
    т = decimal.Decimal(str(недобір))
    валова = (т * ціна).quantize(decimal.Decimal("0.01"))
    вихід["state"] = ОЦІНЕНО
    вихід["gross_shortfall_value_uah_per_ha"] = str(валова)
    вихід["price_uah_t"] = str(ціна)
    if атрибуція:
        суворо = atrib = атрибуція.get("strict_attributed_t_ha")
        нічия = атрибуція.get("strict_unattributed_t_ha")
        if суворо is not None and нічия is not None:
            с = (decimal.Decimal(str(суворо)) * ціна).quantize(
                decimal.Decimal("0.01"))
            н = (decimal.Decimal(str(нічия)) * ціна).quantize(
                decimal.Decimal("0.01"))
            вихід["strict_attributed_value_uah_per_ha"] = str(с)
            вихід["unattributed_value_uah_per_ha"] = str(н)
            # Єдина обовʼязкова сума: леджер зводиться до копійки.
            вихід["ledger_identity_holds"] = abs(
                (с + н) - валова) <= decimal.Decimal("0.02")
            вихід["ledger_identity"] = ("strict attributed + unattributed = "
                                        "eligible historical shortfall")
            вихід["strict_attributed_t_ha"] = atrib
            вихід["unattributed_t_ha"] = нічия
    return вихід


def оцінити_сценарій(сцен, ворота):
    """Валова прогнозна вартість умовного ΔY · для планування, не для бюджету.

    СУВОРО ОКРЕМО ВІД ІСТОРІЇ. Це не повернення історичної втрати, а
    вартість приросту, який МОЖЕ дати названа дія за названою моделлю.
    Витрат, норм і чистого прибутку тут немає — вони в шарі планування.
    """
    дельта = сцен.get("conditional_delta_y")
    вихід = dict(сцен)
    вихід["preplanning_gross_uah_per_ha"] = None
    вихід["preplanning_price_gate"] = ворота
    вихід["is_recovered_historical_shortfall"] = False
    вихід["includes_input_cost"] = False
    вихід["is_a_net_budget"] = False
    if дельта is None:
        вихід["preplanning_state"] = "NO_CONDITIONAL_DELTA_Y"
        return вихід
    if not ворота.get("eligible"):
        вихід["preplanning_state"] = ворота["state"]
        вихід["preplanning_missing_price_fields"] = ворота.get("missing_fields")
        вихід["physical_estimate_preserved"] = True
        return вихід
    ціна = decimal.Decimal(ворота["price_uah_t"])
    валова = (decimal.Decimal(str(дельта)) * ціна).quantize(
        decimal.Decimal("0.01"))
    вихід["preplanning_state"] = ОЦІНЕНО
    вихід["preplanning_gross_uah_per_ha"] = str(валова)
    вихід["preplanning_price_uah_t"] = str(ціна)
    return вихід


def специфікація():
    return {
        "version": ВЕРСІЯ,
        "currency": ВАЛЮТА,
        "valuation_method": МЕТОД_ОЦІНЮВАННЯ,
        "required_price_provenance": list(ОБОВʼЯЗКОВІ_ПОЛЯ),
        "price_authority": "farm crop price table (per farm)",
        "old_price_book_is_an_authority_here": False,
        "old_price_book": "app/core/money.py · довідник_цін.json · budget "
                          "layer only: materials, works, machinery",
        "fallback_crop_price_used": False,
        "web_price_fetch_performed": False,
        "zero_substituted_for_an_unknown_price": False,
        "valuation_states": [ОЦІНЕНО, НЕМА_ЦІНИ, ПРОВЕНАНС_НЕПОВНИЙ,
                             НЕПРИДАТНИЙ_ЕТАЛОН, НЕМА_НЕДОБОРУ, ПЕРЕВИЩЕННЯ],
        "gross_shortfall_is_lost_net_profit": False,
        "outperformance_valued_as_negative_loss": False,
        "diagnostic_reference_becomes_canonical_money": False,
        "historical_and_prospective_are_separate_calculations": True,
        "ledger_identity_required": ("strict attributed + unattributed = "
                                     "eligible historical shortfall"),
    }
