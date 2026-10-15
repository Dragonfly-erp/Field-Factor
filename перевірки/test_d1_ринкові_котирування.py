# -*- coding: utf-8 -*-
"""Bounded real canonical farm price-cabinet tests. Public source only.

No private field data or real farm IDs. Never write a tracked price carrier.
"""
import datetime
import importlib.util
import json
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
MODULE = ROOT / "перевірки" / "d1_ринкові_котирування.py"
spec = importlib.util.spec_from_file_location("ff_d1_quote_import", MODULE)
S = importlib.util.module_from_spec(spec)
spec.loader.exec_module(S)
from app.core.напрями import ціни as C, гроші as MONEY  # noqa: E402
from app.core.catalog import ПАСПОРТ_ГОСПОДАРСТВА  # noqa: E402

FARM = "SYNTH-FARM-MARKET"
AS_OF = datetime.date(2026, 10, 10)


def make_farm(root, farm=FARM):
    path = pathlib.Path(root) / farm / ПАСПОРТ_ГОСПОДАРСТВА
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"farm_id": farm}), encoding="utf-8")


class MarketReferenceOfflineSafeImport(unittest.TestCase):
    def test_01_quote_sources_are_dated_and_correctly_bounded(self):
        self.assertEqual(S.SOURCE_DATE, "2026-10-09")
        self.assertIn("9-zhovtnya-2026", S.SOURCE_URL)
        # Активуються РІВНО однозначні EXW-культури. Гречка в джерелі є
        # лише на FCA, тому вона лежить кандидатом: оцінювати недобір коло
        # воріт ціною з нерозкладеною доставкою — рішення Власника, а не
        # замовчувана поведінка імпортера. Базис при цьому не переписаний.
        self.assertEqual(len(S.QUOTES), 3)
        self.assertEqual({x[0] for x in S.QUOTES},
                         {"Соя", "Соняшник", "Горох"})
        self.assertTrue(all(x[2].upper().startswith("EXW") for x in S.QUOTES))
        self.assertEqual({x[0] for x in S.BASIS_NOT_COMPARABLE_AT_THE_FARM_GATE},
                         {"Гречка"})
        self.assertEqual(
            [x[3] for x in S.BASIS_NOT_COMPARABLE_AT_THE_FARM_GATE], ["FCA"])
        self.assertEqual(len(S.NOT_TRANSFERABLE_TO_GENERIC), 2)
        self.assertEqual({x[0] for x in S.NOT_TRANSFERABLE_TO_GENERIC},
                         {"Ріпак озимий", "Жито озиме"})

    def test_01b_fca_candidate_is_stored_with_its_own_basis_but_never_active(self):
        """РЕГРЕСІЯ З РЕАЛЬНИХ ДАНИХ, НЕ З CI.

        З активованою гречкою `перевірки/d1_реальні_133.py
        --вимагати-джерело` червоніє на власній сторожі «жоден
        CPT/FCA/CIF не перерахований у EXW»: базиси оцінених рядків
        стають ['EXW', 'EXW elevators', 'FCA']. У CI цей прогін —
        SMOKE/NOT RUN, тому там видно нічого не було.

        Котирування НЕ викидається: воно лежить у носії з базисом FCA,
        повним провенансом і причиною, але активним не стає.
        """
        with tempfile.TemporaryDirectory() as root:
            make_farm(root)
            S.import_quotes(root, FARM, apply=True, now=AS_OF)
            t, _ = C.прочитати(root, FARM)
            кандидат = next(r for r in t["records"] if r["crop"] == "Гречка")
            self.assertEqual(кандидат["delivery_basis"], "FCA")
            self.assertEqual(кандидат["price_uah_t"], 38000)
            self.assertEqual(кандидат["price_class"], "MARKET_REFERENCE")
            self.assertIn("CANDIDATE", кандидат["note"])
            row, state = C.активний(t, "Гречка")
            self.assertIsNone(row)
            self.assertEqual(state["state"], "NO_ACTIVE_REFERENCE_SELECTED")
            self.assertEqual(state["candidates"], 1)

    def test_02_without_explicit_apply_nothing_written(self):
        with tempfile.TemporaryDirectory() as root:
            make_farm(root)
            out = S.import_quotes(root, FARM, now=AS_OF)
            self.assertFalse(out["applied"])
            self.assertEqual(len(out["crops_added_to_existing_authority"]), 3)
            self.assertEqual(
                [c["crop"] for c in out["crops_kept_as_candidate_not_activated"]],
                ["Гречка"])
            self.assertFalse(pathlib.Path(C.шлях(root, FARM)).exists())

    def test_03_provenance_in_existing_single_authority_and_revision(self):
        with tempfile.TemporaryDirectory() as root:
            make_farm(root)
            out = S.import_quotes(root, FARM, apply=True, now=AS_OF)
            self.assertTrue(out["applied"])
            self.assertEqual(out["added_price_records"], 3)
            t, where = C.прочитати(root, FARM)
            self.assertTrue(where["exists"])
            # Три активні плюс гречка-кандидат: рядків чотири, активних три.
            self.assertEqual(len(t["records"]), 4)
            self.assertEqual(sorted(t["active_reference"]),
                             ["Горох", "Соняшник", "Соя"])
            self.assertEqual(len(t["revisions"]), 1)
            for crop, price, basis, _ in S.QUOTES:
                row, state = C.активний(t, crop)
                self.assertEqual(state["state"], "ACTIVE")
                self.assertEqual(row["price_uah_t"], price)
                self.assertEqual(row["delivery_basis"], basis)
                self.assertEqual(row["quote_date"], S.SOURCE_DATE)
                self.assertEqual(row["source_url"], S.SOURCE_URL)
                self.assertEqual(row["price_class"], "MARKET_REFERENCE")
                self.assertEqual(row["source_vat_treatment"],
                                 C.ПДВ_НЕ_НАЗВАНО)
                self.assertFalse(row["is_an_actual_farm_sale"])
                self.assertTrue(row["ex_vat_assumption"]["declared"])
            for crop in ("Ріпак озимий", "Жито озиме"):
                self.assertIsNone(C.активний(t, crop)[0])
            # No special test root becomes a second price authority.
            records, prov = MONEY.прочитати_ціни(root, FARM)
            self.assertEqual(prov["authority"],
                             "app/core/напрями/ціни.py")
            self.assertEqual(set(records), {q[0] for q in S.QUOTES})

    def test_04_idempotent_repeat_does_not_write_revision(self):
        with tempfile.TemporaryDirectory() as root:
            make_farm(root)
            S.import_quotes(root, FARM, apply=True, now=AS_OF)
            repeated = S.import_quotes(root, FARM, apply=True, now=AS_OF)
            self.assertFalse(repeated["applied"])
            self.assertEqual(repeated["crops_added_to_existing_authority"], [])
            table, _ = C.прочитати(root, FARM)
            self.assertEqual(len(table["revisions"]), 1)
            self.assertEqual(len(table["records"]), 4)

    def test_05_preserves_existing_farm_price_active_and_revisions(self):
        with tempfile.TemporaryDirectory() as root:
            make_farm(root)
            t = C.порожній(FARM)
            own = C.запис("Соя", 15999, "2026-10-08",
                          "existing farm reference", "EXW",
                          "FARM_APPROVED_REFERENCE",
                          трактування_пдв=C.БЕЗ_ПДВ,
                          farm=FARM, знімок="preexisting")
            C.додати(t, own)
            C.обрати_активну(t, "Соя", own["price_class"],
                              own["quote_date"], own["source"])
            C.записати(root, FARM, t, "pre-existing owner reference")
            out = S.import_quotes(root, FARM, apply=True, now=AS_OF)
            self.assertNotIn("Соя", out["crops_added_to_existing_authority"])
            self.assertIn("Соя", out["crops_with_existing_price_preserved"])
            t2, _ = C.прочитати(root, FARM)
            row, _ = C.активний(t2, "Соя")
            self.assertEqual(row["price_uah_t"], 15999)
            self.assertEqual(row["price_class"], "FARM_APPROVED_REFERENCE")
            self.assertEqual(len(t2["revisions"]), 2)

    def test_06_closed_price_envelope_cannot_open_unaccepted_y4(self):
        with tempfile.TemporaryDirectory() as root:
            make_farm(root)
            S.import_quotes(root, FARM, apply=True, now=AS_OF)
            prices, _ = MONEY.прочитати_ціни(root, FARM)
            g = MONEY.ворота_ціни(prices["Соя"], "Соя")
            self.assertTrue(g["eligible"], g.get("why"))
            signed = {
                "shortfall_t_ha": 1.0, "outperformance_t_ha": 0.0,
                "reference_money_eligible": True,
                "shortfall_money_ready": True,
                "reference_class": "ACCEPTED_Y4_NOT_VERIFIED"}
            indicative = MONEY.оцінити_орієнтовний_масштаб(signed, g)
            canonical = MONEY.оцінити_недобір(signed, g)
            self.assertEqual(indicative["valuation_state"], "VALUED")
            self.assertEqual(indicative["indicative_gap_uah_per_ha"],
                             "16650.00")
            self.assertFalse(indicative["is_canonical_historical_value"])
            self.assertIsNone(canonical["gross_shortfall_value_uah_per_ha"])

    def test_07_missing_private_passport_and_invalid_farm_are_blocked(self):
        with tempfile.TemporaryDirectory() as root:
            for bad in ("../escape", "SYNTH/OTHER", ".hidden", "_admin"):
                with self.subTest(farm=bad):
                    with self.assertRaises((ValueError, FileNotFoundError)):
                        S.import_quotes(root, bad, apply=True, now=AS_OF)
            with self.assertRaises(FileNotFoundError):
                S.import_quotes(root, FARM, apply=True, now=AS_OF)

    def test_08_stale_quote_is_not_relabeled_current(self):
        with tempfile.TemporaryDirectory() as root:
            make_farm(root)
            with self.assertRaises(ValueError):
                S.import_quotes(root, FARM, apply=True,
                                now=datetime.date(2026, 11, 1))
            self.assertFalse(pathlib.Path(C.шлях(root, FARM)).exists())

    def test_09_preview_does_not_require_any_farm_context(self):
        self.assertEqual(S.main([]), 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
