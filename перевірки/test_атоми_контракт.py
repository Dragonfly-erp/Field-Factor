# -*- coding: utf-8 -*-
"""Контракт атома, тлумачення й інсайту тримає свої межі.

Чотири способи зробити атом брехливим, кожен зі своїм тестом: атом без
джерела, невідоме зі значенням (невідоме ≠ 0), гроші без сенсу, варіант
дії як припис. І дві тожсамості, які не можуть злитись: два господарства
й дві версії знімка.
"""
import os
import sys
import unittest

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if КОРІНЬ not in sys.path:
    sys.path.insert(0, КОРІНЬ)

from app.core.атоми import контракт as К  # noqa: E402


def адреса(**з):
    п = dict(farm="Г1", field="П1", crop="К", harvest_season=2025, input_snapshot="еталон-тест",
             method_version="v1")
    п.update(з)
    return К.адреса(**п)


class АтомБезПровенансуНеІснує(unittest.TestCase):
    def test_без_джерела_не_приймається(self):
        with self.assertRaises(ValueError) as з:
            К.атом(адреса(), "хімія", "pH", 6.1, origin=К.ВИМІРЯНО, джерело=None)
        self.assertIn("source", str(з.exception))

    def test_без_поля_адреси_не_буває(self):
        with self.assertRaises(ValueError):
            К.адреса(farm="Г1", field=None)

    def test_невідоме_не_несе_числа(self):
        with self.assertRaises(ValueError):
            К.атом(адреса(), "хімія", "pH", 6.1, стан=К.НЕВІДОМО, origin=К.ПРИПУЩЕННЯ, джерело="тест")

    def test_невідоме_без_значення_це_окремий_стан_а_не_нуль(self):
        а = К.атом(адреса(), "склад", "щільність", None, джерело="названий відсутній вхід")
        self.assertEqual(а["state"], К.НЕВІДОМО)
        self.assertIsNone(а["value"])
        self.assertEqual(а["confidence"], "D")
        self.assertTrue(а["unknown_is_not_zero"])

    def test_родина_лише_з_переліку(self):
        with self.assertRaises(ValueError):
            К.атом(адреса(), "вигадана", "x", 1, origin=К.ЗАПИСАНО, джерело="тест")

    def test_довіра_без_виробника_береться_з_походження_і_каже_про_це(self):
        а = К.атом(адреса(), "хімія", "pH", 6.1, origin=К.ПЕРЕНЕСЕНО, джерело="література")
        self.assertEqual(а["confidence"], "C")
        self.assertEqual(а["confidence_source"], "derived_from_origin")
        б = К.атом(адреса(), "хімія", "pH", 6.1, origin=К.ПЕРЕНЕСЕНО, джерело="література", довіра="A")
        self.assertEqual(б["confidence_source"], "producer")


class ТожсамістьНеЗливається(unittest.TestCase):
    def test_два_господарства_дають_різні_адреси(self):
        self.assertNotEqual(адреса(farm="Г1")["key"], адреса(farm="Г2")["key"])

    def test_інший_знімок_це_інша_адреса(self):
        self.assertNotEqual(адреса()["key"], адреса(input_snapshot="еталон-інший")["key"])

    def test_озимі_тримають_рік_сівби_окремо(self):
        self.assertNotEqual(адреса(sowing_year=2024)["key"], адреса(sowing_year=2025)["key"])

    def test_та_сама_адреса_той_самий_атом(self):
        а = К.атом(адреса(), "хімія", "pH", 6.1, origin=К.ВИМІРЯНО, джерело="лаб")
        б = К.атом(адреса(), "хімія", "pH", 6.1, origin=К.ВИМІРЯНО, джерело="лаб")
        self.assertEqual(а["id"], б["id"])


class ТлумаченняЗнаєСвійСенс(unittest.TestCase):
    def setUp(self):
        self.а = К.атом(адреса(), "хімія", "P", 8.2, одиниця="мг/кг", origin=К.ВИМІРЯНО, джерело="лаб")

    def test_гроші_без_сенсу_не_показуються(self):
        with self.assertRaises(ValueError):
            К.тлумачення([self.а], К.МІНУС, "P нижче порогу", "поріг 25", "оцінювач", "B", "лаб",
                         сума_грн_га=-500.0)

    def test_пʼять_сенсів_грошей_і_жодної_суми(self):
        т = К.тлумачення([self.а], К.МІНУС, "P нижче порогу", "поріг 25", "оцінювач", "B", "лаб",
                         тип_грошей=К.ІСТОРИЧНА_ДІАГНОСТИКА, фізика_т_га=-1.0)
        self.assertTrue(т["money_types_must_not_be_summed"])
        self.assertTrue(т["directions_must_not_be_summed"])
        self.assertFalse(т["is_a_proven_cause"])
        self.assertEqual(len(К.ТИПИ_ГРОШЕЙ), 5)

    def test_тлумачення_без_атомів_це_здогад(self):
        with self.assertRaises(ValueError):
            К.тлумачення([], К.ПЛЮС, "x", "y", "z", "B", "лаб")

    def test_невідомий_знак_лишається_в_словнику(self):
        т = К.тлумачення([self.а], К.ЗНАК_НЕВІДОМИЙ, "ефект не встановлено", "немає бази",
                         "оцінювач", "D", "лаб", причина_відсутності="бракує запису")
        self.assertEqual(т["sign_label"], "?")


class ІнсайтНеНаказ(unittest.TestCase):
    def test_варіант_як_припис_заборонений(self):
        а = К.атом(адреса(), "хімія", "P", 8.2, origin=К.ВИМІРЯНО, джерело="лаб")
        т = К.тлумачення([а], К.МІНУС, "P нижче порогу", "поріг", "оцінювач", "B", "лаб")
        і = К.інсайт(адреса(), "живлення", [а], [т], {"direction_keys": ["nutrition"]},
                     [{"option": "оцінити в плануванні"}], {}, {}, "Обмеження: P нижче порогу.")
        self.assertFalse(і["options"][0]["is_an_executable_prescription"])
        self.assertIn("NOT_A_PRESCRIPTION", і["planning_readiness"])
        зламаний = dict(і, options=[dict(і["options"][0], is_an_executable_prescription=True)])
        with self.assertRaises(ValueError):
            К.перевірити_інсайт(зламаний)

    def test_інсайт_без_тлумачення_не_існує(self):
        with self.assertRaises(ValueError):
            К.інсайт(адреса(), "живлення", [], [], {}, [], {}, {}, "речення")

    def test_специфікація_оголошує_межі(self):
        с = К.специфікація()
        self.assertFalse(с["unknown_is_zero"])
        self.assertFalse(с["shelves_are_summable"])
        self.assertFalse(с["an_insight_is_a_recommendation"])
        self.assertFalse(с["mechanism_depth_is_enabled"])
        self.assertEqual(len(с["families"]), 12)


if __name__ == "__main__":
    unittest.main()
