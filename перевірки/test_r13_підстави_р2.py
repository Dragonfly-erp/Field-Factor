# -*- coding: utf-8 -*-
"""Синтетичні OR-гілки Р2, без клієнтських даних і солвера."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.аналітика_поля.первинні_р2 import створити_первинні_р2  # noqa: E402
from app.core.аналітика_поля.підстави_р2 import розкласти_р2  # noqa: E402


def src(path, unit=None, method=None):
    return {"source_id": f"synthetic/{path}", "файл_sha256": "synthetic-file-sha",
            "рядок_або_json_path": path, "одиниця_у_джерелі": unit,
            "метод_у_протоколі": method}


def pack(*, bray=15, normalized=None, method="Bray", applied=30, yield_=2):
    if normalized is None and bray is not None:
        normalized = round(bray, 2)
    return створити_первинні_р2(
        "synthetic-farm", "synthetic-field",
        проби=[{"zone_id": "Z1", "sample_id": "S1", "P_Bray": bray,
                "P_Bray_норм": normalized, "P_method": method,
                "джерело_Bray": src("soil/Z1/P_Bray", "мг/кг", "Bray-1"),
                "джерело_норм": src("soil/Z1/P_Bray_норм", "мг/кг")}],
        сезони=[{"сезон": "2024", "культура": "Соя", "урожай_т_га": yield_,
                 "P2O5_внесено_кг_га": applied, "джерело_культури": src("history/2024/crop"),
                 "джерело_урожаю": src("history/2024/yield", "т/га"), "джерело_P": src("nutrition/2024/P", "кг P₂O₅/га")}],
        критичні=[{"культура": "Соя", "мг_кг": 20, "джерело": src("book/p_tbl/soy", "мг/кг")}],
        норми_виносу=[{"культура": "Соя", "кг_P2O5_т": 8, "джерело": src("method/removal/soy", "кг P₂O₅/т")}],
        виробник_sha256="synthetic-code-sha", нормалізація_sha256="synthetic-intake-sha")


def action(links=()):
    return {"id": "action-r2", "revision": "action-rev", "твердження": {"код": "дія.Р2"},
            "область": {"господарство_id": "synthetic-farm", "поле_id": "synthetic-field"},
            "залежності": {"факти": list(links), "розкладено_на_факти": "так" if links else "ні"}}


def evaluate(package, links=()):
    return розкласти_р2(action(links), package["факти"], bray=package["bray"], balance=package["balance"])


class ПідставиР2Test(unittest.TestCase):
    def test_існуюче_округлення_bray_до_двох_знаків_простежується(self):
        p = pack(bray=15.004, normalized=15.0)
        branch = evaluate(p)["гілки"][0]
        self.assertEqual(branch["стан"], "перевірено")
        self.assertEqual(branch["гірша_зона_мг_кг"], 15.0)
        bad = pack(bray=15.004, normalized=15.01)
        self.assertEqual(evaluate(bad)["гілки"][0]["стан"], "невідомо")

    def test_bray_лише_нижче_критичного(self):
        p = pack(bray=15, applied=30)
        initial = evaluate(p)
        self.assertEqual(initial["спрацювали"], ["Bray_нижче_критичного"])
        self.assertEqual(initial["стан"], "потрібне_приєднання_до_дії")
        traced = evaluate(p, initial["залежності_id_revision"])
        self.assertEqual(traced["стан"], "простежено")
        self.assertIn("нижче критичного", traced["причина_спрацювання"])
        self.assertIsNone(traced["норма"])
        self.assertIsNone(traced["майбутній_ефект"])

    def test_баланс_лише_відємний(self):
        p = pack(bray=30, applied=10)
        result = evaluate(p)
        self.assertEqual(result["спрацювали"], ["баланс_P_відємний"])
        balance = result["гілки"][1]
        self.assertEqual(balance["внесено_кг_P2O5_га"], 10)
        self.assertEqual(balance["винос_кг_P2O5_га"], 16)

    def test_обидві_гілки_зберігаються_без_змішування(self):
        p = pack(bray=15, applied=10)
        result = evaluate(p)
        self.assertEqual(result["спрацювали"], ["Bray_нижче_критичного", "баланс_P_відємний"])
        self.assertIn(" АБО ", result["причина_спрацювання"])
        self.assertEqual(len(result["залежності_id_revision"]), len(set(result["залежності_id_revision"])))

    def test_olsen_еквівалент_не_стає_первинним_bray(self):
        p = pack(bray=None, normalized=15, method="Olsen→Bray", applied=30)
        result = evaluate(p)
        self.assertIsNone(result["гілки"][0]["спрацювала"])
        self.assertFalse(result["гілки"][1]["спрацювала"])
        self.assertTrue(any("коефіцієнта Olsen→Bray" in gap for gap in p["прогалини"]))

    def test_невідоме_внесення_не_дорівнює_нулю(self):
        p = pack(bray=30, applied=None)
        result = evaluate(p)
        self.assertIsNone(result["гілки"][1]["спрацювала"])
        self.assertEqual(result["стан"], "відкрито")
        self.assertTrue(any("історія.P2O5_внесено" in gap for gap in p["прогалини"]))

    def test_ревізія_змінюється_разом_із_первинним_значенням(self):
        a, b = pack(bray=15), pack(bray=16)
        fa = next(f for f in a["факти"] if f["твердження"]["код"] == "ґрунт.P_Bray")
        fb = next(f for f in b["факти"] if f["твердження"]["код"] == "ґрунт.P_Bray")
        self.assertEqual(fa["id"], fb["id"])
        self.assertNotEqual(fa["revision"], fb["revision"])


if __name__ == "__main__":
    unittest.main()
