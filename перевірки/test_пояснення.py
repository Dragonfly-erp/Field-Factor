# -*- coding: utf-8 -*-
"""Задатки ШІ, перша хвиля (контракт 25.10, Е3.6): ситуативна активація механізмів атомами складової,
«Чому так» ланцюгом факти → знання → висновок, «Чого бракує найбільше» за кількістю відкритих оцінок,
незвичні значення — названі, не виправлені."""
import os
import shutil
import sys
import tempfile
import unittest

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if КОРІНЬ not in sys.path:
    sys.path.insert(0, КОРІНЬ)

from app.core.атоми import пояснення as ПЯ  # noqa: E402


def _складова(види, причина="Кисле поле обмежує урожай", бракує=None, ключ="к1"):
    return {"key": ключ, "title": "Кислотність", "reason": причина, "confidence": "висока",
            "evidence": {"atoms": [{"name": "pH сольовий", "kind": в, "value": "5,1", "origin": "виміряно"} for в in види]},
            "missing_code": бракує, "bring": "Внесіть аналіз ґрунту" if бракує else None}


class Активація(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.корінь = tempfile.mkdtemp(prefix="ff-пояснення-")
        from app.core.довідники import api as ЗН
        cls.с = ЗН.загальна(cls.корінь)
        cls.механізми = ПЯ.механізми_за_видами(cls.с)

    @classmethod
    def tearDownClass(cls):
        cls.с.закрити()
        shutil.rmtree(cls.корінь, ignore_errors=True)

    def test_атом_вмикає_свої_механізми(self):
        self.assertTrue(self.механізми.get("ґрунт_ph_kcl"), "pH сольовий активує механізми кислотності")
        self.assertTrue(all(м["for_decisions"] in ("так", "ні", "на валідації") for м in self.механізми["ґрунт_ph_kcl"]))

    def test_ланцюг(self):
        ч = ПЯ.ланцюг(_складова(["ґрунт_ph_kcl"]), self.механізми)
        self.assertEqual([ф["name"] for ф in ч["facts"]], ["pH сольовий"])
        self.assertTrue(ч["knowledge"], "знання, що ввімкнулись")
        self.assertTrue(all(з["because"] == "pH сольовий" for з in ч["knowledge"]))
        self.assertEqual(ч["conclusion"]["owner"], "Фактор поля")
        self.assertIn("Ротація", ч["conclusion"]["taken_by"])
        порожня = ПЯ.ланцюг(_складова([]), self.механізми)
        self.assertEqual((порожня["facts"], порожня["knowledge"]), ([], []), "без атомів — нічого не вигадується")


class ЧогоБракує(unittest.TestCase):
    def test_за_кількістю_відкритих_оцінок(self):
        картки = {"2024|Пшениця": [{"key": "живлення", "name": "Живлення", "panels": [
                     _складова([], бракує="бракує_аналізу", ключ="а"), _складова([], бракує="бракує_норми", ключ="б")]}],
                  "2025|Кукурудза": [{"key": "живлення", "name": "Живлення", "panels": [_складова([], бракує="бракує_аналізу", ключ="а")]},
                                     {"key": "сівба", "name": "Сівба та строки", "panels": [_складова([], бракує="причина_інша", ключ="в")]}]}
        б = ПЯ.чого_бракує(картки)
        self.assertEqual([х["opens"] for х in б], [2, 1])
        self.assertEqual(б[0]["seasons"], 2)
        self.assertEqual(len(б), 2, "складова без запису, що його можна принести, у перелік не йде")


class Дивне(unittest.TestCase):
    def test_урожаї_в_чергу_не_йдуть(self):
        """Рішення Власника 26.10: низький урожай буває — справою в черзі не стає."""
        with open(os.path.join(КОРІНЬ, "app", "core", "робоча_черга.py"), encoding="utf-8") as ф:
            self.assertNotIn("незвичні-значення", ф.read())

    def test_назване_не_виправлене(self):
        рядки = [{"вид": "урожай_фактичний", "стан": "KNOWN", "значення": з, "культура": "Пшениця", "сезон": 2024,
                  "одиниця": "т/га", "поле": "П%d" % і} for і, з in enumerate([5.1, 5.3, 4.9, 5.0, 5.2, 1.0])]
        знімок = [dict(р) for р in рядки]
        д = ПЯ.дивне(рядки)
        self.assertEqual([(х["field"], х["value"]) for х in д], [("П5", 1.0)])
        self.assertEqual(рядки, знімок, "значення не змінено")

    def test_погода_року_не_дивна(self):
        """Посушливий рік низький на всіх полях — це не дивне: поле порівнюється з полями того самого року."""
        рядки = [{"вид": "урожай_фактичний", "стан": "KNOWN", "значення": з, "культура": "Кукурудза", "сезон": 2022,
                  "одиниця": "т/га", "поле": "П%d" % і} for і, з in enumerate([5.8, 6.1, 5.5, 6.4, 5.9])]
        self.assertEqual(ПЯ.дивне(рядки), [])

    def test_одиниці_не_змішуються_і_мало_полів(self):
        рядки = [{"вид": "урожай_фактичний", "стан": "KNOWN", "значення": з, "культура": "Пшениця", "сезон": 2024,
                  "одиниця": о, "поле": "П%d" % і} for і, (з, о) in enumerate([(5.1, "т/га"), (51.0, None), (5.0, "т/га")])]
        self.assertEqual(ПЯ.дивне(рядки), [], "ц/га не порівнюється з т/га; менше п'яти полів — не судимо")


if __name__ == "__main__":
    unittest.main(verbosity=2)
