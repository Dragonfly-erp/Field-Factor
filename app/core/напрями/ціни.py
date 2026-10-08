# -*- coding: utf-8 -*-
"""ОДИН авторитет цін продукції · погосподарственний, із історією ревізій.

ДЕ ЖИВЕ. `робота/<господарство>/ціни.json` — приватний носій самого
господарства. Власність встановлюється РОЗТАШУВАННЯМ: файл лежить у теці
господарства, отже належить йому. Спільна таблиця бази лишається
історичним джерелом імпорту, а не авторитетом.

ДВА НАБОРИ, ЯКІ НЕ ЗМІШУЮТЬСЯ.

    FARM_ACTUAL       ціна самого господарства: закупівельна, контрактна,
                      та, за якою воно справді продає.
    MARKET_REFERENCE  публічне котирування ринку з датою, джерелом,
                      посиланням і базисом. Це ОРІЄНТИР, а не продаж
                      господарства, і він ніколи не вдає факт продажу.

ПДВ. Робоча економічна подача — БЕЗ ПДВ (рішення Власника 2026-10-08).
Коли джерело друкує ціну З ПДВ, ціна без ПДВ рахується за ставкою ЦІЄЇ
культури з названим кодом УКТ ЗЕД — і результат позначається як ДОПУЩЕННЯ
з джерелом ставки, а не як факт джерела. Коли джерело про ПДВ молчить,
котирування зберігається як є, а робоча ціна без ПДВ — теж допущення, і це
сказано вголос. Глобальні 20 % ні до чого тут не застосовуються.

ЧОГО ТУТ НЕ З'ЯВЛЯЄТЬСЯ. Друга таблиця цін. Автоматичне качання котирувань.
Ціна іншої культури замість відсутньої. Ціна іншого господарства. Нуль
замість невідомої ціни. Перейменування дати котирування.
"""
import copy
import datetime
import io
import json
import os

ВЕРСІЯ = "farm-crop-prices/1.0.0"
СХЕМА = "fieldfactor.farm-crop-prices/v1.0"
ФАЙЛ = "ціни.json"
ВАЛЮТА = "UAH"

# ── КЛАСИ ЗАПИСУ ──────────────────────────────────────────────────────────
ФАКТ_ГОСПОДАРСТВА = "FARM_ACTUAL"
РИНКОВИЙ_ОРІЄНТИР = "MARKET_REFERENCE"
КЛАСИ = (ФАКТ_ГОСПОДАРСТВА, РИНКОВИЙ_ОРІЄНТИР)

# ── ПДВ · СТАВКА НА КУЛЬТУРУ, А НЕ ОДНА НА ВСЕ ───────────────────────────
# Пільгова ставка 14 % діє для перелічених кодів УКТ ЗЕД; решта зерна й
# бобових — загальна ставка. Це ДОПУЩЕННЯ з названим джерелом, яке треба
# звіряти з чинною ст. 193.1 ПКУ, а не факт котирування.
ДЖЕРЕЛО_СТАВКИ = ("ст. 193.1 ПКУ · пільгова ставка 14 % для кодів УКТ ЗЕД "
                  "1001, 1003, 1005, 1201, 1205, 1206 00 · огляди "
                  "consulting.dtkt.ua та balance.ua, читано 2026-10-08")
ПДВ_КУЛЬТУР = {
    "Пшениця озима": {"код_УКТЗЕД": "1001", "ставка": 0.14},
    "Пшениця": {"код_УКТЗЕД": "1001", "ставка": 0.14},
    "Кукурудза на зерно": {"код_УКТЗЕД": "1005", "ставка": 0.14},
    "Соя": {"код_УКТЗЕД": "1201", "ставка": 0.14},
    "Ріпак озимий": {"код_УКТЗЕД": "1205", "ставка": 0.14},
    "Соняшник": {"код_УКТЗЕД": "1206 00", "ставка": 0.14},
    "Ячмінь": {"код_УКТЗЕД": "1003", "ставка": 0.14},
    # Поза пільговим переліком · загальна ставка.
    "Жито озиме": {"код_УКТЗЕД": "1002", "ставка": 0.20},
    "Горох": {"код_УКТЗЕД": "0713", "ставка": 0.20},
    "Гречка": {"код_УКТЗЕД": "1008", "ставка": 0.20},
}

# Стани трактування ПДВ у джерелі.
З_ПДВ = "SOURCE_STATES_VAT_INCLUDED"
БЕЗ_ПДВ = "SOURCE_STATES_VAT_EXCLUDED"
ПДВ_НЕ_НАЗВАНО = "SOURCE_DOES_NOT_STATE_VAT"
ТРАКТУВАННЯ = (З_ПДВ, БЕЗ_ПДВ, ПДВ_НЕ_НАЗВАНО)


def _трактування(сире):
    """Рядок старого носія → стан трактування ПДВ. Невідоме не вдає відоме."""
    текст = str(сире or "").strip().lower()
    if текст in (т.lower() for т in ТРАКТУВАННЯ):
        return next(т for т in ТРАКТУВАННЯ if т.lower() == текст)
    if не_порожнє(текст) and ("без пдв" in текст or "without vat" in текст
                             or "ex vat" in текст or "ex-vat" in текст):
        return БЕЗ_ПДВ
    if не_порожнє(текст) and ("з пдв" in текст or "with vat" in текст
                             or "incl" in текст):
        return З_ПДВ
    return ПДВ_НЕ_НАЗВАНО


def не_порожнє(текст):
    return bool(текст)


def _тека(корінь, farm):
    return os.path.join(корінь, str(farm))


def шлях(корінь, farm):
    return os.path.join(_тека(корінь, farm), ФАЙЛ)


def _сьогодні():
    return datetime.date.today().isoformat()


def ставка_пдв(культура):
    """Ставка ПДВ ЦІЄЇ культури з кодом і джерелом. Невідому не вгадуємо."""
    запис = ПДВ_КУЛЬТУР.get(str(культура).strip())
    if запис is None:
        return {"rate": None, "ukt_zed": None, "source": ДЖЕРЕЛО_СТАВКИ,
                "state": "VAT_RATE_NOT_DECLARED_FOR_THIS_CROP",
                "why": "this crop is not in the declared rate table, and a "
                       "global rate is not applied to it"}
    return {"rate": запис["ставка"], "ukt_zed": запис["код_УКТЗЕД"],
            "source": ДЖЕРЕЛО_СТАВКИ, "state": "DECLARED_ASSUMPTION",
            "requires_verification": True,
            "why": "the rate is taken from the declared table, not from the "
                   "quotation: the quotation does not state a rate"}


def робоча_без_пдв(ціна, трактування, культура):
    """Робоча ціна БЕЗ ПДВ плюс чесне ім'я тому, звідки вона взялась.

    Три різні випадки, і жоден не вдає інший:

        джерело каже «без ПДВ»   → беремо як є, допущення не потрібне;
        джерело каже «з ПДВ»     → ділимо на (1 + ставка цієї культури) і
                                   називаємо ставку, код і джерело;
        джерело молчить          → котирування лишається недоторканим, а
                                   робоча ціна — ДОПУЩЕННЯ «вважаємо, що
                                   котирування вже без ПДВ».
    """
    ставка = ставка_пдв(культура)
    if ціна is None:
        return {"working_price_uah_t": None, "basis": None,
                "assumption": None, "vat_rate": ставка}
    ціна = float(ціна)
    if трактування == БЕЗ_ПДВ:
        return {
            "working_price_uah_t": round(ціна, 2),
            "basis": "SOURCE_PRICE_IS_ALREADY_EX_VAT",
            "assumption": None,
            "vat_rate": ставка,
            "derivation": "no conversion applied",
        }
    if трактування == З_ПДВ:
        if ставка["rate"] is None:
            return {
                "working_price_uah_t": None,
                "basis": "CANNOT_DERIVE_EX_VAT",
                "assumption": {
                    "declared": False,
                    "why": "the quotation includes VAT but no rate is "
                           "declared for this crop, and a global rate is not "
                           "applied"},
                "vat_rate": ставка,
            }
        без = ціна / (1.0 + ставка["rate"])
        return {
            "working_price_uah_t": round(без, 2),
            "basis": "DERIVED_FROM_VAT_INCLUSIVE_QUOTE",
            "assumption": {
                "declared": True,
                "statement": ("ex-VAT working price = quoted price / (1 + "
                              "%.2f) using the rate declared for UKT ZED %s"
                              % (ставка["rate"], ставка["ukt_zed"])),
                "rate": ставка["rate"],
                "ukt_zed": ставка["ukt_zed"],
                "rate_source": ставка["source"],
                "requires_verification": True,
                "is_a_source_fact": False},
            "vat_rate": ставка,
            "derivation": "%.2f / (1 + %.2f) = %.2f" % (ціна, ставка["rate"],
                                                        без),
        }
    # Джерело про ПДВ молчить.
    return {
        "working_price_uah_t": round(ціна, 2),
        "basis": "ASSUMED_EX_VAT_BECAUSE_SOURCE_IS_SILENT",
        "assumption": {
            "declared": True,
            "statement": ("the source does not state VAT treatment; the "
                          "quoted figure is used as the ex-VAT working price "
                          "without conversion"),
            "requires_verification": True,
            "is_a_source_fact": False},
        "vat_rate": ставка,
        "derivation": "no conversion applied; treatment unknown",
    }


def запис(культура, ціна_грн_т, дата, джерело, базис, клас,
          трактування_пдв=ПДВ_НЕ_НАЗВАНО, url=None, нотатка=None,
          якість=None, farm=None, знімок=None):
    """Один рядок ціни з повним провенансом. Нічого не домислює."""
    робоча = робоча_без_пдв(ціна_грн_т, трактування_пдв, культура)
    return {
        "farm": farm,
        "crop": культура,
        "price_uah_t": ціна_грн_т,
        "currency": ВАЛЮТА,
        "quote_date": дата,
        "snapshot_version": знімок or ("quote/%s" % дата),
        "source": джерело,
        "source_url": url,
        "delivery_basis": базис,
        "source_vat_treatment": трактування_пдв,
        "working_price_ex_vat_uah_t": робоча["working_price_uah_t"],
        "ex_vat_basis": робоча["basis"],
        "ex_vat_assumption": робоча["assumption"],
        "ex_vat_derivation": робоча.get("derivation"),
        "vat_rate": робоча["vat_rate"],
        "price_class": клас,
        "quality_terms": якість,
        "note": нотатка,
        "is_an_actual_farm_sale": клас == ФАКТ_ГОСПОДАРСТВА,
        "recorded_at": _сьогодні(),
    }


# ── НОСІЙ ─────────────────────────────────────────────────────────────────

def порожній(farm):
    return {"schema": СХЕМА, "version": ВЕРСІЯ, "farm": farm,
            "records": [], "active_reference": {}, "revisions": []}


def прочитати(корінь, farm):
    """Таблиця цін цього господарства. Відсутній файл — не помилка."""
    ш = шлях(корінь, farm)
    if not os.path.exists(ш):
        return порожній(farm), {"exists": False, "path": ш, "farm": farm}
    with io.open(ш, encoding="utf-8") as ф:
        таблиця = json.load(ф)
    if isinstance(таблиця, list):
        # СТАРИЙ ПЛОСКИЙ НОСІЙ. Такий файл не губиться й не падає: рядки
        # читаються в нову схему, власність — за розташуванням у теці.
        перенесені = порожній(farm)
        for р in таблиця:
            if not isinstance(р, dict):
                continue
            культура = (р.get("культура") or р.get("crop") or "").strip()
            ціна = р.get("ціна_грн_т", р.get("price_uah_t"))
            if not культура or ціна is None:
                continue
            додати(перенесені, запис(
                культура, ціна,
                р.get("дата") or р.get("quote_date") or "",
                р.get("джерело") or р.get("source") or "flat carrier",
                р.get("базис") or р.get("delivery_basis") or "",
                р.get("клас_ціни") or р.get("price_class")
                or ФАКТ_ГОСПОДАРСТВА,
                трактування_пдв=_трактування(
                    р.get("ПДВ") or р.get("source_vat_treatment")),
                url=р.get("url"), нотатка="прочитано зі старого плоского "
                                          "носія того самого господарства",
                farm=farm, знімок=р.get("версія") or р.get("snapshot_version")))
            обрати_активну(перенесені, культура,
                           р.get("клас_ціни") or ФАКТ_ГОСПОДАРСТВА,
                           р.get("дата") or "",
                           р.get("джерело") or "flat carrier")
        return перенесені, {"exists": True, "path": ш, "farm": farm,
                            "records": len(перенесені["records"]),
                            "legacy_flat_carrier_imported": True}
    if таблиця.get("farm") != farm:
        # Файл у теці одного господарства, а оголошує інше — не читаємо.
        return порожній(farm), {
            "exists": True, "path": ш, "farm": farm,
            "rejected": "the file declares farm %r but lies in the directory "
                        "of %r" % (таблиця.get("farm"), farm)}
    return таблиця, {"exists": True, "path": ш, "farm": farm,
                     "records": len(таблиця.get("records") or ())}


def записати(корінь, farm, таблиця, причина, автор="backend"):
    """Запис із РЕВІЗІЄЮ. Попередній стан не зникає, а стає історією."""
    ш = шлях(корінь, farm)
    os.makedirs(os.path.dirname(ш), exist_ok=True)
    таблиця = copy.deepcopy(таблиця)
    таблиця.setdefault("schema", СХЕМА)
    таблиця.setdefault("version", ВЕРСІЯ)
    таблиця["farm"] = farm
    ревізії = list(таблиця.get("revisions") or ())
    ревізії.append({
        "revision": len(ревізії) + 1,
        "at": datetime.datetime.now().isoformat(timespec="seconds"),
        "by": автор,
        "reason": причина,
        "records": len(таблиця.get("records") or ()),
        "active_reference": copy.deepcopy(таблиця.get("active_reference") or {}),
    })
    таблиця["revisions"] = ревізії
    with io.open(ш, "w", encoding="utf-8") as ф:
        ф.write(json.dumps(таблиця, ensure_ascii=False, indent=2) + "\n")
    return таблиця, {"path": ш, "revision": ревізії[-1]["revision"]}


def додати(таблиця, новий):
    """Додає або ЗАМІНЮЄ рядок (культура · клас · дата · джерело)."""
    ключ = (новий["crop"], новий["price_class"], новий["quote_date"],
            новий.get("source"))
    рядки = [р for р in (таблиця.get("records") or ())
             if (р["crop"], р["price_class"], р["quote_date"],
                 р.get("source")) != ключ]
    рядки.append(новий)
    таблиця["records"] = sorted(
        рядки, key=lambda р: (р["crop"], р["price_class"],
                              str(р["quote_date"]), str(р.get("source"))))
    return таблиця


def обрати_активну(таблиця, культура, клас, дата, джерело=None):
    """Який саме рядок обслуговує екран 03 для цієї культури."""
    таблиця.setdefault("active_reference", {})
    таблиця["active_reference"][культура] = {
        "price_class": клас, "quote_date": дата, "source": джерело,
        "selected_at": _сьогодні()}
    return таблиця


def активний(таблиця, культура):
    """Активний рядок цієї культури · єдиний, що йде в розрахунок."""
    вибір = (таблиця.get("active_reference") or {}).get(культура)
    рядки = [р for р in (таблиця.get("records") or ())
             if р["crop"] == культура]
    if not рядки:
        return None, {"state": "NO_RECORD_FOR_THIS_CROP",
                      "candidates": 0}
    if вибір is None:
        return None, {
            "state": "NO_ACTIVE_REFERENCE_SELECTED",
            "candidates": len(рядки),
            "available": [{"price_class": р["price_class"],
                           "quote_date": р["quote_date"],
                           "source": р.get("source")} for р in рядки],
            "why": "more than one price may exist for a crop; which one "
                   "serves the screen is a choice, not a default"}
    свої = [р for р in рядки
            if р["price_class"] == вибір["price_class"]
            and str(р["quote_date"]) == str(вибір["quote_date"])
            and (вибір.get("source") in (None, р.get("source")))]
    if not свої:
        return None, {"state": "ACTIVE_REFERENCE_POINTS_AT_A_MISSING_RECORD",
                      "selection": вибір, "candidates": len(рядки)}
    return свої[0], {"state": "ACTIVE", "selection": вибір,
                     "candidates": len(рядки)}


def специфікація():
    return {
        "schema": СХЕМА,
        "version": ВЕРСІЯ,
        "carrier": "робота/<farm>/%s" % ФАЙЛ,
        "ownership": "established by location: the file lies in the farm "
                     "directory",
        "record_classes": list(КЛАСИ),
        "market_reference_is_an_actual_farm_sale": False,
        "working_presentation": "ex VAT (Owner decision 2026-10-08)",
        "vat_treatment_states": list(ТРАКТУВАННЯ),
        "vat_rate_is_per_crop_not_global": True,
        "global_20_percent_applied_blindly": False,
        "vat_rate_source": ДЖЕРЕЛО_СТАВКИ,
        "ex_vat_from_a_vat_inclusive_quote_is_an_assumption": True,
        "quote_date_is_never_relabelled": True,
        "second_price_authority_created": False,
        "web_price_auto_fetch_performed": False,
        "required_fields": [
            "farm", "crop", "price_uah_t", "currency", "quote_date",
            "snapshot_version", "source", "source_url", "delivery_basis",
            "source_vat_treatment", "working_price_ex_vat_uah_t",
            "ex_vat_basis", "ex_vat_assumption", "vat_rate", "price_class",
            "is_an_actual_farm_sale", "recorded_at"],
        "history": "every write appends a revision; nothing is overwritten "
                   "without a trace",
        "active_reference": "one record per crop serves Screen 03 and later "
                            "planning",
    }
