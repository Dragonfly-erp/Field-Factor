# -*- coding: utf-8 -*-
"""Планування сезону за макетом Р (DEC-110): рамка — лише поля із закритим попереднім сезоном; стан консультанта
зберігається й читається; перенесений макет підключено замість старого екрана."""

import io
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, КОРІНЬ)

from app.core import планування_атлас as ПА  # noqa: E402


class Стан(unittest.TestCase):
    def test_збереження_й_читання(self):
        тека = tempfile.mkdtemp()
        try:
            self.assertIsNone(ПА.стан(тека, "Г", 2027))
            ПА.зберегти_стан(тека, "Г", 2027, {"культури": {"П1": "Соя"}, "accepted": {"rotation": True}})
            self.assertEqual(ПА.стан(тека, "Г", 2027)["культури"]["П1"], "Соя")
        finally:
            shutil.rmtree(тека, ignore_errors=True)


class Рамка(unittest.TestCase):
    def test_поза_рамкою_без_урожаю_попереднього_року(self):
        поля = [{"ключ": "П1", "назва": "Перше"}, {"ключ": "П2", "назва": "Друге"}, {"ключ": "П3", "назва": "Третє"}]
        історії = {"П1": {("2026", "Соя"): 30.0}, "П2": {("2025", "Соя"): 28.0}, "П3": {}}

        class К:
            def __init__(self, корінь):
                pass

            def поля(self, г):
                return поля

            def тека_поля(self, г, к):
                return к

        with mock.patch("app.core.catalog.Картотека", К), \
                mock.patch("app.core.catalog.площа_поля", lambda п: (10.0, "контур")), \
                mock.patch("app.core.джерела_поля.з_історії", lambda тека: (історії[тека], {})), \
                mock.patch("app.core.напрями.api._записи_ротації", lambda *а: {"послідовності": {}, "записи": []}), \
                mock.patch("app.core.напрями.api.фактор_поля", lambda *а: {"екран": {}}), \
                mock.patch("app.core.напрями.api.можна_взяти_для_планування", lambda *а: {}), \
                mock.patch("app.core.живлення_зон.ціни_господарства", lambda *а: {}), \
                mock.patch("app.core.кабінет.прочитати", lambda *а: {"правила": []}):
            д = ПА.зібрати("корінь", "Г", 2027)
        self.assertEqual([п["ключ"] for п in д["fields"]], ["П1"])
        self.assertEqual({п["ключ"]: п["чому"] for п in д["outside"]},
                         {"П2": "немає записаного урожаю 2026", "П3": "немає історії культур і урожаю"})


class Екран(unittest.TestCase):
    def test_нове_планування_замість_старого(self):
        простір = io.open(os.path.join(КОРІНЬ, "app", "web", "простір.html"), encoding="utf-8").read()
        self.assertIn("/web/планування-атлас.js", простір)
        self.assertIn("/web/планування-сезону.js", простір)
        self.assertNotIn('"/web/планування.js"', простір)
        атлас = io.open(os.path.join(КОРІНЬ, "app", "web", "планування-атлас.js"), encoding="utf-8").read()
        self.assertNotIn("window.FF_DATA", атлас, "дані — з програми, не з пакета макета")
        self.assertNotIn("Макет · без запису", атлас)
        css = io.open(os.path.join(КОРІНЬ, "app", "web", "планування-атлас.css"), encoding="utf-8").read()
        for рядок in css.split("}"):
            селектори = рядок.split("{")[0].strip()
            if селектори and not селектори.startswith(("@", "/*")):
                for с in селектори.split(","):
                    self.assertTrue(с.strip().startswith(".пл-атлас") or с.strip() in ("from", "to") or с.strip().endswith("%"),
                                    "стилі Планування не виходять за рамку: " + с)


if __name__ == "__main__":
    unittest.main()
