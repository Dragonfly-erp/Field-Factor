# -*- coding: utf-8 -*-
"""One-time PUBLIC market-quote import into the EXISTING private farm cabinet.

NO second price authority. NO automatic runtime network query.
NO hardcoded farm sales. No write without explicit --apply and a pre-existing
farm passport. Never replace an existing crop's active price, grade selection,
revision history, or the Owner's Windows carrier.

Example (preview): python -X utf8 перевірки/d1_ринкові_котирування.py
Example (approved private work root, explicit):
 python -X utf8 перевірки/d1_ринкові_котирування.py \
     --private-root "C:/WORK D/FieldFactor/робота" \
     --farm-id "АгроІнвест" --apply

The 2026-10-09 source is only a 2026-10-09 MARKET_REFERENCE.
Never present it as an Owner-entered farm price or documented farm sale.
No price in this file is consumed by the calculation runtime; it only runs
on explicit one-time import into app/core/напрями/ціни.py authority.
"""
import argparse
import datetime
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.core.напрями import ціни as PRICE  # noqa: E402

SOURCE_URL = ("https://graintrade.com.ua/novosti/"
              "zakupivelni-tcini-na-zerno-v-ukraini-na-"
              "9-zhovtnya-2026-roku.html")
SOURCE = "GrainTrade Ukraine · dated market quotations 2026-10-09"
SOURCE_DATE = "2026-10-09"
MAX_AGE_DAYS = 7

# Exact public row + price column with crop-compatible, non-premium type.
# The SOURCE, VAT uncertainty and basis are declared for each value.
# These entries are IMPORT CANDIDATES, NOT the farm's active price authority.
QUOTES = (
    ("Соя", 16650, "EXW elevators", "Соя · EXW елеватори"),
    ("Соняшник", 17383, "EXW elevators", "Соняшник · EXW елеватори"),
    ("Горох", 13000, "EXW elevators", "Горох · EXW елеватори"),
)
# ГРЕЧКА · КОТИРУВАННЯ ЗБЕРЕЖЕНО, АКТИВАЦІЯ ВИНЕСЕНА ВЛАСНИКОВІ.
#
# У джерела для гречки є ЛИШЕ FCA. Перерахунку в EXW тут немає й не
# буде: без джерельного фрахту він був би вигадкою. Але активувати цей
# рядок означало б оцінювати недобір КОЛО ВОРІТ господарства ціною, що
# включає нерозкладену доставку до перевізника.
#
# Це видно не в CI, а на справжніх даних: із активованою гречкою
# `перевірки/d1_реальні_133.py --вимагати-джерело` червоніє на власній
# сторожі «жоден CPT/FCA/CIF не перерахований у EXW» (базиси оцінених
# рядків стають ['EXW', 'EXW elevators', 'FCA']). У CI цей прогін —
# SMOKE/NOT RUN, тому там зелено.
#
# Тому рядок їде КАНДИДАТОМ: лежить у носії з власним базисом, видимий
# у провенансі, і `ціни.активний` чесно звітує
# `NO_ACTIVE_REFERENCE_SELECTED`. Ціна 6 поле-сезонів гречки з 569 не
# варта того, щоб метод вибрав виконавець. Щоб порахувати ними — перенести
# рядок назад у `QUOTES` (одна правка) після рішення Власника про те, чи
# FCA допускається до оцінювання недобору.
BASIS_NOT_COMPARABLE_AT_THE_FARM_GATE = (
    ("Гречка", "Гречка · FCA, NOT EXW", 38000, "FCA",
     "the source quotes this crop ONLY at FCA; valuing a farm-gate "
     "shortfall with it would silently include undisclosed delivery, and "
     "the real-data gate requires every valued row to be EXW"),
)
# Observed source prices, but unverified product/grade identity in this farm.
# Do not activate by replacing generic \`Ріпак озимий\` or \`Жито озиме\`.
NOT_TRANSFERABLE_TO_GENERIC = (
    ("Ріпак озимий", "Ріпак з ГМО", 21000, "EXW elevators",
     "GMO status of farm harvest NOT VERIFIED"),
    ("Жито озиме", "Жито 1 клас", 6100, "CPT processor",
     "quality/grade of farm harvest NOT VERIFIED"),
)


def _safe_farm_name(farm):
    if not isinstance(farm, str) or not farm.strip() or farm != farm.strip():
        return False
    if farm in (".", "..") or farm.startswith((".", "_")):
        return False
    return not any(x in farm for x in ("/", "\\", "\x00"))


def _fresh(source_date, now=None, max_age=MAX_AGE_DAYS):
    today = now or datetime.date.today()
    delta = (today - datetime.date.fromisoformat(source_date)).days
    return 0 <= delta <= max_age


def _passport(root, farm):
    """Requires an existing catalog farm: importing creates no new farms."""
    from app.core.catalog import ПАСПОРТ_ГОСПОДАРСТВА
    if not _safe_farm_name(farm):
        raise ValueError("Farm name is not a safe exact directory name")
    if not pathlib.Path(root).is_dir():
        raise FileNotFoundError("Private farm root is missing")
    passport = pathlib.Path(root) / farm / ПАСПОРТ_ГОСПОДАРСТВА
    if not passport.is_file() or passport.is_symlink():
        raise FileNotFoundError("Farm directory has no regular farm passport")
    return passport


def prepared(root, farm, *, now=None, max_age=MAX_AGE_DAYS):
    """Build proposal in memory. No write, no implicit active-row overwrite."""
    _passport(root, farm)
    if not _fresh(SOURCE_DATE, now=now, max_age=max_age):
        raise ValueError("The 2026-10-09 market quote is stale or future: "
                         "obtain a NEW dated quote, do not relabel this one")
    table, provenance = PRICE.прочитати(root, farm)
    if provenance.get("rejected"):
        raise ValueError("Price carrier belongs to a different farm")
    imported, left_untouched = [], []
    for crop, value, basis, terms in QUOTES:
        issues = PRICE.перевірити(
            crop, value, SOURCE_DATE, SOURCE, basis, PRICE.РИНКОВИЙ_ОРІЄНТИР,
            PRICE.ПДВ_НЕ_НАЗВАНО)
        if issues:
            raise ValueError("Public source row is incomplete: "+str(issues))
        rows = [r for r in table.get("records", ()) if r.get("crop") == crop]
        active = (table.get("active_reference") or {}).get(crop)
        if rows or active:
            left_untouched.append(crop)
            continue
        quote = PRICE.запис(
            crop, value, SOURCE_DATE, SOURCE, basis,
            PRICE.РИНКОВИЙ_ОРІЄНТИР, трактування_пдв=PRICE.ПДВ_НЕ_НАЗВАНО,
            url=SOURCE_URL, farm=farm,
            нотатка=("Public market quote, not a farm sale, exact source: "
                     + terms + "; original VAT not stated; EX-VAT working "
                     "price is an explicit UNVERIFIED assumption."),
            якість=terms,
            знімок="GrainTrade/2026-10-09/public-quote-v1")
        PRICE.додати(table, quote)
        PRICE.обрати_активну(table, crop, PRICE.РИНКОВИЙ_ОРІЄНТИР,
                              SOURCE_DATE, SOURCE)
        imported.append(crop)
    # КАНДИДАТИ · РЯДОК Є, АКТИВНИМ НЕ СТАЄ.
    #
    # Котирування зберігається з власним базисом і повним провенансом,
    # але без `обрати_активну`: `ціни.активний` віддає
    # `NO_ACTIVE_REFERENCE_SELECTED`, і до оцінювання рядок не доходить.
    # Так зберігається і джерело, і межа методу.
    candidates = []
    for crop, terms, value, basis, why in BASIS_NOT_COMPARABLE_AT_THE_FARM_GATE:
        if [r for r in table.get("records", ()) if r.get("crop") == crop]:
            left_untouched.append(crop)
            continue
        PRICE.додати(table, PRICE.запис(
            crop, value, SOURCE_DATE, SOURCE, basis,
            PRICE.РИНКОВИЙ_ОРІЄНТИР, трактування_пдв=PRICE.ПДВ_НЕ_НАЗВАНО,
            url=SOURCE_URL, farm=farm,
            нотатка=("Public market quote kept as a CANDIDATE, not an active "
                     "price: " + why + "; exact source: " + terms),
            якість=terms,
            знімок="GrainTrade/2026-10-09/public-quote-v1"))
        candidates.append({"crop": crop, "delivery_basis": basis, "why": why})
    return table, {
        "crops_kept_as_candidate_not_activated": candidates,
        "as_of": SOURCE_DATE, "source_url": SOURCE_URL,
        "market_reference_not_farm_sale": True,
        "original_vat_source_state": PRICE.ПДВ_НЕ_НАЗВАНО,
        "ex_vat_presentation_is_assumed_not_source_fact": True,
        "crops_added_to_existing_authority": imported,
        "crops_with_existing_price_preserved": left_untouched,
        "grade_specific_crops_not_imported": [
            {"farm_crop": x[0], "source_variant": x[1], "why": x[4]}
            for x in NOT_TRANSFERABLE_TO_GENERIC],
        "existing_price_records_never_replaced": True,
        "writes_on_dry_run": False,
    }


def import_quotes(root, farm, *, apply=False, now=None,
                  max_age=MAX_AGE_DAYS):
    table, report = prepared(root, farm, now=now, max_age=max_age)
    if not apply or not report["crops_added_to_existing_authority"]:
        return dict(report, applied=False)
    result, revision = PRICE.записати(
        root, farm, table,
        причина="One-time sourced public MARKET_REFERENCE snapshot 2026-10-09; "
                "no existing active crop prices overwritten",
        автор="public-quote-import-approved-d1")
    return dict(report, applied=True,
                added_price_records=len(report["crops_added_to_existing_authority"]),
                revision=revision["revision"])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-root")
    parser.add_argument("--farm-id")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--max-age-days", type=int, default=MAX_AGE_DAYS)
    args = parser.parse_args(argv)
    if not args.private_root or not args.farm_id:
        if args.apply:
            parser.error("--apply requires both --private-root and --farm-id")
        print(json.dumps({"mode": "PUBLIC_QUOTES_PREVIEW_ONLY",
                          "source_date": SOURCE_DATE,
                          "source_url": SOURCE_URL,
                          "quotes": [{"crop": x[0], "uah_t": x[1],
                                      "delivery_basis": x[2]} for x in QUOTES],
                          "ambiguous_grade_quotes_not_imported": [
                              x[0] for x in NOT_TRANSFERABLE_TO_GENERIC],
                          "basis_not_comparable_kept_as_candidate": [
                              {"crop": x[0], "delivery_basis": x[3]}
                              for x in BASIS_NOT_COMPARABLE_AT_THE_FARM_GATE]},
                         ensure_ascii=False, indent=2))
        return 0
    if args.max_age_days < 0:
        parser.error("--max-age-days must be >= 0")
    try:
        result = import_quotes(
            args.private_root, args.farm_id, apply=args.apply,
            max_age=args.max_age_days)
    except (ValueError, FileNotFoundError) as error:
        print("BLOCKED: %s" % error)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
