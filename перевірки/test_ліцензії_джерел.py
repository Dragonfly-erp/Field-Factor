# -*- coding: utf-8 -*-
"""Ліцензії джерел кабінету (DEC-102): вид за доменом; внутрішні — з відкритою альтернативою; файл кабінету ліцензій
не зберігає (вони рахуються при читанні)."""
import json
import os
import shutil
import sys
import tempfile
import unittest

КОРІНЬ_ПРОДУКТУ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, КОРІНЬ_ПРОДУКТУ)

from app.core import кабінет as КБ  # noqa: E402


class Ліцензії(unittest.TestCase):
    def test_вид_за_доменом(self):
        self.assertEqual(КБ.ліцензія("https://www.nrcs.usda.gov/x.pdf"), "відкрите — державні дані")
        self.assertTrue(КБ.ліцензія("https://ahdb.org.uk/take-all").startswith("внутрішнє"))
        self.assertTrue(КБ.ліцензія("https://agcrops.osu.edu/a").startswith("авторське право"))
        self.assertIsNone(КБ.ліцензія(""))

    def test_кабінет_з_ліцензіями_файл_без(self):
        корінь = tempfile.mkdtemp(prefix="ff_ліцензії_")
        try:
            os.makedirs(os.path.join(корінь, "Г"))
            к = КБ.прочитати(корінь, "Г")
            ротація = next(п for п in к["правила"] if п["ід"] == "ротація_відсоток_від_урожаю")
            ahdb = next(д for д in ротація["джерела"] if "ahdb" in (д.get("посилання") or ""))
            self.assertIn("внутрішнє", ahdb["ліцензія"])
            self.assertIn("TLL", ahdb["відкрита_заміна"])
            with open(КБ._шлях(корінь, "Г"), encoding="utf-8") as ф:
                self.assertNotIn("\"ліцензія\":", ф.read())
        finally:
            shutil.rmtree(корінь, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
