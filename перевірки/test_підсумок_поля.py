# -*- coding: utf-8 -*-
"""Підсумок по полю мусить відповідати, не додаючи від себе.

Три способи зробити його брехливим, кожен зі своїм тестом:

    1. скласти гривні за різні сезони — сума різних років, культур і цін
       не є ні втратою, ні виграшем, і жодне погоджене правило її не
       визначає;
    2. обрати «головне» з чотирьох незалежних читань — метод каже, що
       вони не зводяться до одного;
    3. назвати сезон без втрат прогалиною — «практика в межах
       погодженого» це ВІДПОВІДЬ.
"""
import os
import sys
import unittest

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if КОРІНЬ not in sys.path:
    sys.path.insert(0, КОРІНЬ)

from app.core.напрями import підсумок_поля as ПП  # noqa: E402


def норма(**клітини):
    """Сезон пелюстки «норма висіву» з чотирма читаннями 2×2."""
    матриця = {"past": {}, "future": {}}
    for імʼя, значення in клітини.items():
        полюс, походження = імʼя.split("__")
        матриця[полюс][походження] = значення
    return {"direction_key": "hybrid",
            "component_assessments": {"rate_bipolar_2x2": матриця}}


def сезон(рік, культура, напрям):
    return {"season": рік, "crop": культура, "directions": [напрям]}


ПОРОЖНЯ = {"signed_t_ha": None, "signed_uah_per_ha": None}


def бракує(причина):
    return dict(ПОРОЖНЯ, why_absent=причина)


class СумиМіжСезонамиНемає(unittest.TestCase):
    def test_жодне_поле_не_додає_гривень_за_роки(self):
        п = {"seasons": [
            сезон(2023, "Ріпак", норма(
                past__EXTERNAL_LIBRARY_EVIDENCE={"signed_uah_per_ha": -700.0,
                                                 "signed_t_ha": -0.03})),
            сезон(2024, "Пшениця", норма(
                past__EXTERNAL_LIBRARY_EVIDENCE={"signed_uah_per_ha": -300.0,
                                                 "signed_t_ha": -0.02})),
        ]}
        з = ПП.підсумок(п, "hybrid")
        self.assertTrue(з["no_total_is_computed_across_seasons"])
        числа = [v for v in з.values() if isinstance(v, (int, float))]
        self.assertNotIn(-1000.0, числа)
        self.assertNotIn(1000.0, числа)
        self.assertEqual(з["seasons_with_a_number"], 2)

    def test_читання_перелічені_а_не_зведені(self):
        п = {"seasons": [сезон(2025, "Ріпак", норма(
            past__EXTERNAL_LIBRARY_EVIDENCE={"signed_uah_per_ha": -180.0,
                                             "signed_t_ha": -0.008},
            future__EXTERNAL_LIBRARY_EVIDENCE={"signed_uah_per_ha": 1016.0,
                                               "signed_t_ha": 0.048}))]}
        с = ПП.підсумок(п, "hybrid")["seasons"][0]
        self.assertEqual(len(с["readings_with_a_number"]), 2)
        гроші = sorted(r["money_uah_per_ha"]
                       for r in с["readings_with_a_number"])
        self.assertEqual(гроші, [-180.0, 1016.0])
        for r in с["readings_with_a_number"]:
            self.assertTrue(r["label"])


class БезВтратЦеВідповідь(unittest.TestCase):
    def test_усі_читання_кажуть_без_втрат(self):
        п = {"seasons": [сезон(2024, "Пшениця", норма(
            past__INTERNAL_FARM_EVIDENCE=бракує("NO_CONTRAST_NO_PENALTY"),
            past__EXTERNAL_LIBRARY_EVIDENCE=бракує("ZERO_ENVELOPE")))]}
        з = ПП.підсумок(п, "hybrid")
        self.assertEqual(з["seasons"][0]["state"], "NO_LOSS_FOUND")
        self.assertEqual(з["seasons_with_no_loss_found"], 1)
        self.assertEqual(з["seasons_blocked_by_missing_input"], 0)
        self.assertTrue(з["a_season_without_loss_is_an_answer_not_a_gap"])
        self.assertIn("втрат не знайдено", з["sentence"])


class ЩоЗаповнитиНазваноПоіменно(unittest.TestCase):
    def test_входи_згруповано_за_сезонами(self):
        п = {"seasons": [
            сезон(2021, "Ріпак", норма(past__EXTERNAL_LIBRARY_EVIDENCE=бракує(
                "Не встановлено: гібридний чи сортовий тип насіння"))),
            сезон(2022, "Пшениця", норма(past__EXTERNAL_LIBRARY_EVIDENCE=
                                         бракує("Не встановлено: група поля"))),
            сезон(2025, "Ріпак", норма(past__EXTERNAL_LIBRARY_EVIDENCE=бракує(
                "Не встановлено: гібридний чи сортовий тип насіння"))),
        ]}
        з = ПП.підсумок(п, "hybrid")
        перший = з["what_to_fill"][0]
        self.assertEqual(перший["label"], "Гібридний чи сортовий тип насіння")
        self.assertEqual(перший["seasons"], [2025, 2021])
        self.assertEqual(з["seasons_blocked_by_missing_input"], 3)
        self.assertIn("заповніть", з["sentence"])
        self.assertIn("2022", з["sentence"])

    def test_межу_моделі_не_видають_за_роботу_господарства(self):
        п = {"seasons": [сезон(2024, "Пшениця", норма(
            past__EXTERNAL_LIBRARY_EVIDENCE=бракує("OUT_OF_EXPERT_DOMAIN")))]}
        з = ПП.підсумок(п, "hybrid")
        self.assertEqual(з["what_to_fill"], [])
        self.assertEqual(з["seasons_blocked_by_method_or_base"], 1)
        self.assertIn("заповненням даних не розблокувати", з["sentence"])


class СівбаЧитаєтьсяТимСамимПідсумком(unittest.TestCase):
    def test_клітини_проєкції_d2(self):
        напрям = {"direction_key": "sowing", "component_assessments": {
            "d2_client_projection": {"cells": {
                "S_external": {"value_uah_per_ha": -762.54,
                               "value_t_ha": -0.036},
                "F_external": {"value_uah_per_ha": 693.23,
                               "value_t_ha": 0.033},
                "S_local": {"value_uah_per_ha": None, "value_t_ha": None,
                            "reason_text": "LOCAL_CONTEXT_MISMATCH"},
                "F_local": {"value_uah_per_ha": None, "value_t_ha": None,
                            "blockers": ["LOCAL_NO_REFERENCE_CLUSTER"]}}}}}
        з = ПП.підсумок({"seasons": [сезон(2023, "Ріпак", напрям)]}, "sowing")
        с = з["seasons"][0]
        self.assertEqual(с["state"], "NUMBER_PRESENT")
        self.assertEqual(len(с["readings_with_a_number"]), 2)
        підписи = sorted(r["label"] for r in с["readings_with_a_number"])
        self.assertEqual(підписи, ["минулий сезон · експертна модель",
                                   "наступний сезон · експертна модель"])
        self.assertIn("Строк сівби", з["sentence"])


class НічогоНеВигадуємо(unittest.TestCase):
    def test_невідома_пелюстка_не_обслуговується(self):
        self.assertIsNone(ПП.підсумок({"seasons": []}, "water"))

    def test_сезон_без_оцінки_названо_окремо(self):
        п = {"seasons": [{"season": 2020, "crop": "Соя", "directions": []}]}
        з = ПП.підсумок(п, "hybrid")
        self.assertEqual(з["seasons"][0]["state"],
                         "NO_ASSESSMENT_FOR_THIS_SEASON")
        self.assertEqual(з["seasons_with_a_number"], 0)

    def test_порожнє_поле_не_вигадує_речення(self):
        з = ПП.підсумок({"seasons": []}, "hybrid")
        self.assertEqual(з["seasons_total"], 0)
        self.assertIn("жодного сезону з 0", з["sentence"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
