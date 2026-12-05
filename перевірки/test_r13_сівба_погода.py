# -*- coding: utf-8 -*-
"""Синтетичні ворота для адресного контексту сівба × погода."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.аналітика_поля import сівба_погода as СП
from app.core.аналітика_поля import релевантність as РЕЛ


SHA = "a" * 64


def набір():
    return {
        "правило": {"сім_я_поправки": "поєднання — описові, без грошей"},
        "рядки": [
            {"поле": "синтетичне_поле_1", "рік": "2024", "культура": "соняшник",
             "посів": "2024-04-15", "строк_днів": 3.0, "волога_крит_мм_відхилення": -12.0,
             "індекс": 0.96},
            {"поле": "синтетичне_поле_2", "рік": "2024", "культура": "соняшник",
             "посів": "2024-04-19", "строк_днів": 7.0, "волога_крит_мм_відхилення": 9.0},
        ],
        "поєднання": [
            {"культура": "соняшник", "поєднання": СП.НАЗВА, "чинник": СП.ЧИННИК,
             "умова": СП.УМОВА, "висновок": "нестійко в усіх частинах — умова висновку не змінює",
             "рядків": 9, "полів": 4, "частини": {"нижче медіани": {"висновок": "нестійко"},
                                                    "медіана й вище": {"висновок": "нестійко"}}},
        ],
    }


class СівбаПогодаTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "фактори.json"
        self.data = набір()
        self.write()

    def write(self):
        self.path.write_text(json.dumps(self.data, ensure_ascii=False), encoding="utf-8")

    def result(self, field="синтетичне_поле_1", season=2024, crop="соняшник"):
        return СП.зібрати(self.path, "синтетичне_господарство", field, season, crop, код_sha256=SHA)

    def test_exact_field_context_and_no_numeric_effect(self):
        packet = self.result()
        factor = packet["factor"]
        self.assertEqual(packet["method"]["field_applicability"], "контекст_виміряно")
        self.assertFalse(packet["method"]["historical_effect_admitted"])
        self.assertEqual(factor["стан"], "спостережний_контекст_поля")
        self.assertEqual(factor["напрям_впливу"], "невідомо")
        self.assertEqual(factor["стани_рішень"]["сівба"]["стан"], "потрібні_дані")
        self.assertEqual(factor["стани_рішень"]["водний_режим"]["стан"], "потрібні_дані")
        self.assertEqual(factor["пов'язані_дії"], [])
        for key in ("історичний_вплив_т_га", "історичний_вплив_грн", "майбутній_ефект_т_га", "майбутній_ефект_грн"):
            self.assertIsNone(factor[key])
        self.assertEqual(packet["sources"][0]["json_pointer"], "/рядки/0")
        self.assertEqual(packet["sources"][1]["json_pointer"], "/поєднання/0")
        for source in packet["sources"]:
            for key in ("source_id", "шлях", "файл_sha256", "рядок_або_json_path", "підзначення_sha256"):
                self.assertTrue(source[key])
        matrix = РЕЛ.побудувати_матрицю([factor])
        cells = {x["напрям_рішення"]: x for x in matrix["матриця"] if x["factor_id"] == factor["factor_id"]}
        self.assertEqual(cells["сівба"]["статус"], "потрібні_дані")
        self.assertEqual(cells["водний_режим"]["статус"], "потрібні_дані")
        self.assertEqual(matrix["можливості"], [])

    def test_negative_control_other_field_does_not_inherit_first_field(self):
        other = self.result(field="синтетичне_поле_2")
        self.assertEqual(other["sources"][0]["json_pointer"], "/рядки/1")
        self.assertEqual(other["factor"]["factor_id"], "сівба.строк_погода")
        self.assertNotEqual(other["factor"]["finding_id"], self.result()["factor"]["finding_id"])
        self.assertEqual(other["factor"]["значення_поля"][СП.ЧИННИК], 7.0)
        self.assertIsNone(self.result(field="немає_такого_поля")["factor"]["значення_поля"])
        self.assertEqual(self.result(field="немає_такого_поля")["method"]["field_applicability"], "не_підтверджено")

    def test_missing_input_and_crop_season_mismatch_fail_closed(self):
        self.data["рядки"][0][СП.УМОВА] = None
        self.write()
        self.assertEqual(self.result()["factor"]["стан"], "частковий_спостережний_контекст_поля")
        self.assertIsNone(self.result()["factor"]["значення_поля"].get(СП.УМОВА))
        self.assertIsNone(self.result(season=2025)["factor"]["значення_поля"])
        self.assertIsNone(self.result(crop="пшениця")["factor"]["значення_поля"])

    def test_observation_without_yield_or_cohort_median_survives(self):
        self.data["рядки"] = []
        self.data["поєднання"] = []
        self.data["контекстні_рядки"] = [{
            "поле": "синтетичне_поле_1", "рік": "2024", "культура": "соняшник",
            "посів": "2024-04-15", "строк_днів": None,
            "волога_крит_мм_відхилення": -12.0}]
        self.write()
        packet = self.result()
        factor = packet["factor"]
        self.assertEqual(packet["sources"][0]["json_pointer"], "/контекстні_рядки/0")
        self.assertEqual(factor["стан"], "частковий_спостережний_контекст_поля")
        self.assertEqual(factor["значення_поля"]["посів"], "2024-04-15")
        self.assertEqual(factor["значення_поля"][СП.УМОВА], -12.0)
        self.assertIsNone(factor["значення_поля"].get(СП.ЧИННИК))
        self.assertEqual(packet["method"]["field_applicability"], "контекст_частково_спостережено")
        self.assertIsNone(packet["method"]["cohort_conclusion"])
        self.assertIsNone(factor["історичний_вплив_т_га"])
        self.assertIsNone(factor["майбутній_ефект_грн"])
        matrix = РЕЛ.побудувати_матрицю([factor])
        self.assertEqual(matrix["фактори"][0]["стан"], "частковий_спостережний_контекст_поля")

    def test_planned_sowing_does_not_become_observation(self):
        self.data["рядки"] = []
        self.data["контекстні_рядки"] = [{"поле": "синтетичне_поле_1", "рік": "2024",
                                         "культура": "соняшник", "рід": "план",
                                         "посів": "2024-04-15", "волога_крит_мм_відхилення": -12}]
        self.write()
        packet = self.result()
        self.assertIsNone(packet["factor"]["значення_поля"])
        self.assertEqual(packet["method"]["field_applicability"], "не_підтверджено")

    def test_unrelated_row_does_not_change_revision(self):
        before = self.result()
        self.data["рядки"][1][СП.ЧИННИК] = 99.0
        self.data["рядки"][0]["індекс"] = 0.77
        self.write()
        after = self.result()
        self.assertEqual(after["factor"]["revision"], before["factor"]["revision"])
        self.assertNotEqual(after["sources"][0]["файл_sha256"], before["sources"][0]["файл_sha256"])
        self.data["рядки"][0][СП.ЧИННИК] = 4.0
        self.write()
        self.assertNotEqual(self.result()["factor"]["revision"], before["factor"]["revision"])

    def test_ambiguous_and_wrong_method_rejected(self):
        self.data["рядки"].append(dict(self.data["рядки"][0]))
        self.write()
        with self.assertRaisesRegex(ValueError, "неоднозначний рядок"):
            self.result()
        self.data = набір()
        self.data["правило"]["сім_я_поправки"] = "поєднання — оцінка в т/га"
        self.write()
        with self.assertRaisesRegex(ValueError, "не підтверджено описову"):
            self.result()


if __name__ == "__main__":
    unittest.main()
