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


class Затвердження(unittest.TestCase):
    def test_затверджена_редакція_незмінна(self):
        тека = tempfile.mkdtemp()
        try:
            знімок = {"revision": 1, "who": "Консультант", "when": "2026-11-02T10:00:00Z", "назва": "Ощадливий",
                      "reason": "менші витрати", "finance": [{"cost": 1, "margin": 1}] * 3, "risks": [], "riskAnswers": {}}
            гаразд, _ = ПА.затвердити(тека, "Г", 2027, знімок)
            self.assertTrue(гаразд)
            гаразд, що = ПА.затвердити(тека, "Г", 2027, dict(знімок, who="Хтось інший"))
            self.assertFalse(гаразд)
            self.assertIn("новою редакцією", що)
            self.assertEqual(ПА.затверджені(тека, "Г", 2027)[0]["хто"], "Консультант")
            self.assertTrue(ПА.затвердити(тека, "Г", 2027, dict(знімок, revision=2))[0])
            self.assertEqual([з["редакція"] for з in ПА.затверджені(тека, "Г", 2027)], [2, 1])
        finally:
            shutil.rmtree(тека, ignore_errors=True)

    def test_неповний_план_сервер_не_затверджує(self):
        тека = tempfile.mkdtemp()
        try:
            база = {"revision": 1, "who": "А", "when": "x", "reason": "р", "finance": [{"cost": 1, "margin": 1}] * 3,
                    "risks": [{"id": "р1"}], "riskAnswers": {"р1": {}}}
            self.assertTrue(ПА._бракує_для_затвердження(база) == [])
            for зміна in ({"finance": [{"cost": None, "margin": None}] * 3}, {"riskAnswers": {}}, {"reason": " "},
                          {"множники": {"ціна": 0.7, "витрати": 1}}, {"заборон": 1},
                          {"бюджет": [{"поле": "П", "статті": [{"грн": None}]}]}):
                self.assertFalse(ПА.затвердити(тека, "Г", 2027, dict(база, **зміна))[0], зміна)
            self.assertEqual(ПА.затверджені(тека, "Г", 2027), [])
        finally:
            shutil.rmtree(тека, ignore_errors=True)

    def test_зіпсований_стан_відкладається(self):
        тека = tempfile.mkdtemp()
        try:
            ПА.зберегти_стан(тека, "Г", 2027, {"a": 1})
            with open(ПА._шлях_стану(тека, "Г", 2027), "w", encoding="utf-8") as ф:
                ф.write("{зіпсовано")
            self.assertIsNone(ПА.стан(тека, "Г", 2027))
            self.assertTrue(any(".зіпсований-" in ім for ім in os.listdir(os.path.join(тека, "Г", "_планування"))))
        finally:
            shutil.rmtree(тека, ignore_errors=True)

    def test_без_автора_не_затверджується(self):
        тека = tempfile.mkdtemp()
        try:
            self.assertFalse(ПА.затвердити(тека, "Г", 2027, {"revision": 1, "who": " ", "when": "x"})[0])
            self.assertFalse(ПА.затвердити(тека, "Г", 2027, {"who": "А", "when": "x"})[0])
            self.assertEqual(ПА.затверджені(тека, "Г", 2027), [])
        finally:
            shutil.rmtree(тека, ignore_errors=True)


class Практика(unittest.TestCase):
    def test_прохід_це_слот_а_ціна_з_прайсу(self):
        прайс = [(ПА._н(н), {"назва": н, "ціна": ц, "одиниця": о}) for н, ц, о in
                 (("Рекс® Дуо", 900, "л"), ("Камінар Голд", 1000, "л"), ("Штефурон, ВГ", 2000, "кг"), ("Іназума, ВГ", 50, "шт"))]
        проходів, внесення = ПА._вартість_сезону([
            {"слот": 1, "препарат": "Рекс Дуо", "норма_л_кг_га": 0.5, "клас": "фунгіцид"},
            {"слот": 1, "препарат": "Штефурон", "норма_л_кг_га": 0.02, "клас": "гербіцид"},
            {"слот": 2, "препарат": "Камінар Голд 220 КС", "норма_л_кг_га": 0.1, "клас": "інсектицид"},
            {"слот": 2, "препарат": "Іназума", "норма_л_кг_га": 0.1, "клас": "інсектицид"},
            {"слот": 3, "препарат": "Невідомий", "норма_л_кг_га": 1, "клас": "гербіцид"}], прайс)
        self.assertEqual(проходів, 3)
        self.assertEqual([г for _, г in внесення], [450.0, 40.0, 100.0, None, None])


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
