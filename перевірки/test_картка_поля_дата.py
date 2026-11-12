# -*- coding: utf-8 -*-
"""Г13 (аудит, Q1.2): тип і рівень поля з «картки поля» (`картка.json`) читаються РАЗОМ з датою розрахунку, джерелом і
повнотою; порожня чи відсутня картка — явний стан «немає даних» з причиною. Числа картки не змінюються.
Герметично: синтетична картотека з `test_похідне`."""
import json
import os
import pathlib
import sys
import unittest

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
for ш in (str(КОРІНЬ), str(КОРІНЬ / "перевірки")):
    if ш not in sys.path:
        sys.path.insert(0, ш)

import test_похідне as ТП  # noqa: E402
from app.core.похідне import дані as Д  # noqa: E402


def _шлях(тека):
    return os.path.join(str(тека), ТП.ГОСП, "_АІК_звіт", "pipeline", "out", "картка.json")


class Довідка(unittest.TestCase):
    def setUp(self):
        self.тека = ТП._тимчасова(self, "ff-кд-")

    def _пише(self, вміст):
        with open(_шлях(self.тека), "w", encoding="utf-8") as ф:
            json.dump(вміст, ф, ensure_ascii=False)

    def test_файл_є_дата_джерело_повнота(self):
        self._пише({"method": "компас-поля/1.1", "params_version": "p@1", "data_snapshot": "2026-09-20", "farm": "Ф",
                    "fields": {"A": {"header": {"group_02": {"code": "СВ"}}, "core_A": {"index": 1.1}},
                               "B": {"header": {"group_02": {"code": "НН"}}, "core_A": {}},
                               "C": {}}})
        д = Д.з_картотеки(self.тека, ТП.ГОСП)["картка_довідка"]
        self.assertEqual(д["стан"], "є")
        self.assertEqual(д["дата_розрахунку"], "2026-09-20")
        self.assertEqual(д["джерело_дати"], "data_snapshot у картці")
        self.assertIn("компас-поля/1.1", д["джерело"]["метод"])
        self.assertTrue(д["джерело"]["файл"].endswith("картка.json"))
        self.assertEqual(д["повнота"], {"полів": 3, "з_типом": 2, "без_типу": 1, "з_рівнем": 1, "без_рівня": 2})

    def test_без_дати_у_вмісті_дата_з_мітки_файлу(self):
        self._пише({"fields": {"A": {"header": {"group_02": {"code": "СВ"}}, "core_A": {"index": 1}}}})
        д = Д.з_картотеки(self.тека, ТП.ГОСП)["картка_довідка"]
        self.assertEqual(д["джерело_дати"], "мітка часу файлу")
        self.assertRegex(д["дата_розрахунку"], r"^\d{4}-\d\d-\d\d$")

    def test_немає_файлу(self):
        os.remove(_шлях(self.тека))
        в = Д.з_картотеки(self.тека, ТП.ГОСП)
        д = в["картка_довідка"]
        self.assertEqual(д["стан"], "немає даних")
        self.assertIn("файлу", д["причина"])
        self.assertEqual(д["дата_розрахунку"], "невідомо")
        self.assertTrue(all(п["тип"] is None and п["рівень"] is None for п in в["поля"]))

    def test_порожня_картка(self):
        self._пише({"fields": {}, "data_snapshot": "2026-09-20"})
        д = Д.з_картотеки(self.тека, ТП.ГОСП)["картка_довідка"]
        self.assertEqual(д["стан"], "немає даних")
        self.assertIn("порожня", д["причина"])

    def test_зіпсований_файл(self):
        with open(_шлях(self.тека), "w", encoding="utf-8") as ф:
            ф.write("{не json")
        д = Д.з_картотеки(self.тека, ТП.ГОСП)["картка_довідка"]
        self.assertEqual(д["стан"], "немає даних")
        self.assertIn("прочитати", д["причина"])

    def test_числа_не_змінені_і_старі_ключі_на_місці(self):
        в = Д.з_картотеки(self.тека, ТП.ГОСП)
        з_файлу = json.load(open(_шлях(self.тека), encoding="utf-8"))["fields"]
        for п in в["поля"]:
            к = з_файлу.get(п["ключ"]) or {}
            self.assertEqual(п["тип"], ((к.get("header") or {}).get("group_02") or {}).get("code"))
            self.assertEqual(п["рівень"], (к.get("core_A") or {}).get("index"))
        self.assertTrue({"господарство", "ряди", "поля", "відбитки"} <= set(в))

    def test_блюдо_несе_довідку(self):
        б = ТП.Б.погода_року(Д.з_картотеки(self.тека, ТП.ГОСП), ТП.кухня())
        self.assertEqual(б["картка_поля"]["стан"], "є")


if __name__ == "__main__":
    unittest.main()
