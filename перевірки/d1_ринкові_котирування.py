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
    ("Гречка", 38000, "FCA", "Гречка · FCA, NOT EXW"),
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
    return table, {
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
                              x[0] for x in NOT_TRANSFERABLE_TO_GENERIC]},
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
