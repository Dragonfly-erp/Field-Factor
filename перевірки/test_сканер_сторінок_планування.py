# -*- coding: utf-8 -*-
"""Тест сканера сторінок планування (16.12.2026): ловить запасні числа, власний розв'язувач, змішані літери."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import сканер_сторінок_планування as с  # noqa: E402


def скан(текст, ім="planning-x.js"):
    with tempfile.TemporaryDirectory() as т:
        ф = Path(т) / ім
        ф.write_text(текст, encoding="utf-8")
        return [(н, ра, нз) for _, н, ра, нз, _ in с.сканувати_файл(ф)]


class ТестСканера(unittest.TestCase):
    def test_запасне_число(self):
        р = скан("const maxN = rules.x || 150;\n")
        self.assertEqual([x[1] for x in р], ["ПОМИЛКА"])

    def test_піксельний_розмір_дозволено(self):
        self.assertEqual(скан("el.style.width = (w || 380) + 'px';\n"), [])

    def test_розв_язувач_і_кислотність(self):
        р = скан("const PRESETS = {};\nif (pH < 5,6) {}\n")
        self.assertEqual({x[2] for x in р}, {"клієнтський розв'язувач", "поріг кислотності в коді"})

    def test_змішані_літери(self):
        р = скан("const k = 'богарa_макс';\n")  # остання «a» латинська
        self.assertTrue(any(x[2] == "змішані літери" for x in р))
        self.assertEqual(скан("const k = 'стеля_N_за_сценаріями';\n"), [])  # змішування через «_» — не описка

    def test_дозвіл_із_причиною(self):
        self.assertEqual(скан("// ff-allow: тестовий стенд\nconst a = b || 200;\n"), [])

    def test_рік_лише_попередження(self):
        р = скан("const season = Number(raw.season || 2027);\n")
        self.assertEqual([x[1] for x in р], ["ПОПЕРЕДЖЕННЯ"])


if __name__ == "__main__":
    unittest.main()
