# -*- coding: utf-8 -*-
"""Ітерація 0 Планування — виправлення за аудитом ChatGPT 01.11 (АН-94…98, ДП-98, ЗВ-94, ЧТ-90): невідоме не стає
«добре» чи нулем, висновки поля з остаточної картки, межі шкал, прийом, черга."""

import json
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core import живлення_зон as ЖЗ, master_table as МТ, прийом_ґрунту as ПҐ  # noqa: E402
from app.core.атоми import висновки_фактора as ВФ  # noqa: E402


class Живлення(unittest.TestCase):
    def test_внесення_за_елементом(self):
        пд = {"полів_для_порівняння": 3, "частка_за_факт_внесення": 0.5}
        д = ЖЗ.зробили_добре({"S": 3.0, "Mg": 5.0, "P": 7.0}, {"N": 120.0, "S": None, "Mg": 0, "P": "абв"}, 50.0, {}, пд)
        self.assertFalse(д["S"]["записано"], "S не записана — «не записане», а не «не вносили» (A12-01)")
        self.assertTrue(д["Mg"]["записано"] and д["Mg"]["внесено"] == 0.0, "явний 0 — не вносили")
        self.assertTrue(д["P"].get("нечитане"), "нерозбірне значення — запис не читається")

    def test_ph_першим_показник_класу(self):
        з = {"значення": {"H_percent": 1.0, "pH_KCl": 6.8, "pH_H2O": 7.4}, "_клас_pH": "лужне"}
        self.assertTrue(ЖЗ._показ("pH", з).startswith("pH водний 7,4"), "A14-02")

    def test_межі_olsen_за_dec_083(self):
        шкала = ЖЗ._шкала("P_Olsen")["межі"]
        self.assertLess(3.44, шкала[0])
        self.assertGreaterEqual(3.45, шкала[0])
        self.assertLess(9.44, шкала[1])
        self.assertGreaterEqual(9.45, шкала[1])


class Прийом(unittest.TestCase):
    def test_ph_нуль_не_міряли(self):
        self.assertIn("pH_KCl", ПҐ.НУЛЬ_НЕ_МІРЯЛИ)
        self.assertIn("pH_H2O", ПҐ.НУЛЬ_НЕ_МІРЯЛИ)

    def test_маса_матеріалу_не_урожай(self):
        for підпис in ("Гній, т/га", "Вапно, т/га", "Карбамід, т/га"):
            self.assertNotEqual(МТ._вид_колонки(підпис), "урожай", підпис)
        self.assertEqual(МТ._вид_колонки("Врожайність, т/га"), "урожай")


class Висновки(unittest.TestCase):
    PAYLOAD = {"farm": "Г", "canonical_field_id": "П1", "data_snapshot_id": "з", "version": "т"}

    def _проєкція(self):
        return {"shelves_by_season": {"2025|Соя": [
            {"shelf_key": "ротація", "label": "Ротація", "status": "unknown", "assessment_label": None, "headline": ""},
            {"shelf_key": "живлення", "label": "Живлення", "status": "unknown", "assessment_label": None, "headline": ""}]}}

    def _слабкі(self, атоми):
        return next(а for а in атоми if а["kind"] == "висновок_слабкі_місця_поля")

    def test_усе_невідоме_не_жодна_не_обмежує(self):
        а = self._слабкі(ВФ.висновки(self.PAYLOAD, self._проєкція()))
        self.assertIsNone(а.get("value"), "A02-02 / A06-01: невідоме — невідомо")

    def test_з_остаточної_картки(self):
        картки = {"2025|Соя": [{"key": "живлення", "state": "є оцінка", "money": [1000, None, -1000, None],
                                "panels": [{"fact": "калій обмежує"}]},
                               {"key": "ротація", "state": "немає даних", "money": [None] * 4}]}
        атоми = ВФ.висновки(self.PAYLOAD, self._проєкція(), картки=картки)
        живл = next(а for а in атоми if а.get("name", "").endswith("Живлення") or "Живлення" in str(а.get("name")))
        self.assertEqual(живл.get("value"), ВФ.ОБМЕЖУЄ, "A02-01: оцінка — з остаточної картки")
        self.assertIn("Живлення — 1 з 1", str(self._слабкі(атоми).get("value")))


class Черга(unittest.TestCase):
    def test_пошкоджений_стан_не_перезаписується(self):
        from app.core import робоча_черга as РЧ
        тека = tempfile.mkdtemp()
        try:
            шлях = РЧ._шлях(тека, "Г")
            os.makedirs(os.path.dirname(шлях))
            with open(шлях, "w", encoding="utf-8") as ф:
                ф.write("{зіпсовано")
            self.assertIsNone(РЧ._прочитати(тека, "Г"), "ЧТ-90: пошкоджений файл — не порожній стан")
            self.assertEqual(РЧ._прочитати(os.path.join(тека, "немає"), "Г"), {})
        finally:
            shutil.rmtree(тека, ignore_errors=True)

    def test_збій_джерела_не_завершує_справу(self):
        from app.core import робоча_черга as РЧ
        с = РЧ._зібрати_справу(None, {"ід": "x", "джерело": "поля господарства", "стан": "моя дія"},
                                {"поля господарства"})
        self.assertEqual(с["стан"], "моя дія")
        self.assertIn("не вдалося перевірити", с["стан_підпис"])
        с = РЧ._зібрати_справу(None, {"ід": "x", "джерело": "поля господарства", "стан": "моя дія"}, set())
        self.assertEqual(с["стан"], "завершено")


if __name__ == "__main__":
    unittest.main()
