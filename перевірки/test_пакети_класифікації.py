# -*- coding: utf-8 -*-
"""Пакет «класифікації_груп»: канонічні коди, офіційні списки 2026, старі коди, розбіжності.

Перевірки за офіційними списками (FRAC 2026, HRAC 2026, IRAC 11.5) читають пакет на диску; факти взято з
опублікованих списків (thiophanate-methyl — FRAC 1, azoxystrobin — 11, mesotrione — HRAC 27 тощо).
"""
import json
import os
import sys
import unittest

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if КОРІНЬ not in sys.path:
    sys.path.insert(0, КОРІНЬ)

from app.core.довідники.пакети import класифікації_груп as К, спільне as С  # noqa: E402

ТЕКА = os.path.join(КОРІНЬ, "пакети_даних", "класифікації_груп")


class КанонічніКоди(unittest.TestCase):
    def test_hrac(self):
        self.assertEqual(К.код_hrac("HRAC 15.0"), "15")
        self.assertEqual(К.код_hrac(4), "4")
        self.assertIsNone(К.код_hrac("K3"))

    def test_frac(self):
        self.assertEqual(К.код_frac("C2 (7)"), ("7", "C2"))
        self.assertEqual(К.код_frac("FRAC 7"), ("7", None))
        self.assertEqual(К.код_frac("M 01"), ("M01", None))
        self.assertEqual(К.код_frac("BM 02"), ("BM02", None))
        self.assertEqual(К.код_frac("U 6"), ("U06", None))
        self.assertEqual(К.код_frac("C3"), (None, None))   # цільовий сайт, не FRAC-код

    def test_irac(self):
        self.assertEqual(К.код_irac("IRAC 4A"), "4A")
        self.assertEqual(К.код_irac(6), "6")
        self.assertEqual(К.код_irac("UN*"), "UN")


@unittest.skipUnless(os.path.isfile(os.path.join(ТЕКА, "маніфест.json")), "пакет не зібрано")
class Пакет(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.маніфест = json.load(open(os.path.join(ТЕКА, "маніфест.json"), encoding="utf-8"))
        cls.речовини = С.читати_jsonl(os.path.join(ТЕКА, "речовини.jsonl"))
        cls.зіставлення = С.читати_jsonl(os.path.join(ТЕКА, "зіставлення_кодів.jsonl"))
        cls.конфлікти = С.читати_jsonl(os.path.join(ТЕКА, "конфлікти.jsonl"))

    def _офіційний(self, клас, ключ):
        return {р["код_канонічний"] for р in self.речовини
                if р["класифікація"] == клас and р["ключ"] == ключ and "офіційний" in р["джерело"]}

    def test_frac_2026_відомі_групи(self):
        for ключ, код in (("thiophanate-methyl", "1"), ("azoxystrobin", "11"), ("tebuconazole", "3"),
                          ("boscalid", "7"), ("fluazinam", "29"), ("mancozeb", "M03"), ("metalaxyl", "4"),
                          ("fenpropidin", "5"), ("cyflufenamid", "U06")):
            self.assertIn(код, self._офіційний("FRAC", ключ), ключ)

    def test_hrac_2026_відомі_групи(self):
        for ключ, код in (("mesotrione", "27"), ("diflufenican", "12"), ("clomazone", "13"), ("aclonifen", "32"),
                          ("glyphosate", "9"), ("tribenuron-methyl", "2"), ("metolachlor", "15")):
            self.assertEqual(self._офіційний("HRAC", ключ), {код}, ключ)

    def test_irac_11_5_відомі_групи(self):
        for ключ, код in (("acetamiprid", "4A"), ("chlorantraniliprole", "28"), ("lambda-cyhalothrin", "3A"),
                          ("chlorpyrifos", "1B"), ("abamectin", "6")):
            self.assertEqual(self._офіційний("IRAC", ключ), {код}, ключ)

    def test_старі_літери_hrac(self):
        літери = {з["старий_код_як_написано"]: з["нові_коди"] for з in self.зіставлення
                  if з["класифікація"] == "HRAC" and "Master List" in з["джерело"]}
        self.assertEqual(set(літери["B"]), {"2"})
        self.assertEqual(set(літери["K3"]), {"15"})

    def test_frac_44_bm02(self):
        фрази = [з for з in self.зіставлення if з["класифікація"] == "FRAC" and з.get("фраза_як_написано")]
        self.assertTrue(any(з["новий_код"] == "BM02" and "44" in з["фраза_як_написано"] for з in фрази))

    def test_кожен_запис_має_джерело_й_місце(self):
        for р in self.речовини:
            self.assertTrue(р["джерело"])
            self.assertTrue(р["місце"])

    def test_розбіжності_тримають_обидва_записи(self):
        for к in self.конфлікти:
            self.assertGreaterEqual(len(к["коди"]), 2)
            self.assertGreaterEqual(len(к["записи"]), 2)


if __name__ == "__main__":
    unittest.main()
