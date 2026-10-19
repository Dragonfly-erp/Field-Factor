# -*- coding: utf-8 -*-
"""Список робіт мусить лишатись операбельним і чесним.

Чотири способи зробити його шкідливим, кожен із яких стереже свій тест:

    1. склеїти дві роботи в одну («не встановлено групу поля І тип
       насіння» — це дві різні дії різних людей);
    2. порахувати площу по читанню, а не по полю — сто гектарів із
       чотирма порожніми клітинами стали б чотирмастами;
    3. показати одне число замість трьох знаменників;
    4. тихо проковтнути причину, якої класифікатор не знає, — тоді
       список робіт порожніє саме там, де роботи найбільше.
"""
import os
import sys
import unittest

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if КОРІНЬ not in sys.path:
    sys.path.insert(0, КОРІНЬ)

from app.core.напрями import причини as П         # noqa: E402
from app.core.напрями import список_робіт as СР   # noqa: E402


def рядок(field_id, season, *, missing_reason=None, клітини=None, area=None,
          position=None, crop="пшениця", component="SEEDING_DENSITY"):
    return {
        "field_id": field_id,
        "masked_field_position": position,
        "season": season,
        "crop": crop,
        "component": component,
        "missing_reason": missing_reason,
        "field_area_ha": area,
        "sparse_2x2_cells": {
            імʼя: {"why_absent": чому}
            for імʼя, чому in (клітини or {}).items()
        },
    }


class ДвіРоботиНеСклеюються(unittest.TestCase):
    def test_складена_причина_дає_два_рядки(self):
        рядки = [рядок("F-1", 2024, missing_reason=(
            "Не встановлено: група поля, гібридний чи сортовий тип насіння"))]
        робота = СР.зібрати(СР.з_покриття_d1(рядки))["masked"]["work"]
        входи = {р["missing_input"] for р in робота}
        self.assertEqual(входи, {П.ГРУПА_ПОЛЯ, П.ТИП_НАСІННЯ})


class ПлощаПоПолюАНеПоЧитанню(unittest.TestCase):
    def test_чотири_порожні_клітини_не_множать_гектари(self):
        рядки = [рядок("F-1", 2024, area=100.0, клітини={
            "PAST/INTERNAL_FARM_EVIDENCE": "SEEDING_RATE_NOT_RECORDED",
            "PAST/EXTERNAL_LIBRARY_EVIDENCE": "SEEDING_RATE_NOT_RECORDED",
            "FUTURE/INTERNAL_FARM_EVIDENCE": "SEEDING_RATE_NOT_RECORDED",
            "FUTURE/EXTERNAL_LIBRARY_EVIDENCE": "SEEDING_RATE_NOT_RECORDED",
        })]
        робота = СР.зібрати(СР.з_покриття_d1(рядки))["masked"]["work"][0]
        self.assertEqual(робота["hectares_blocked"], 100.0)
        self.assertEqual(робота["readings_blocked"], 4)
        self.assertEqual(робота["field_seasons_blocked"], 1)
        self.assertEqual(робота["fields_blocked"], 1)

    def test_два_сезони_одного_поля_це_одне_поле(self):
        рядки = [рядок("F-1", 2023, area=50.0,
                       missing_reason="SEEDING_RATE_NOT_RECORDED"),
                 рядок("F-1", 2024, area=50.0,
                       missing_reason="SEEDING_RATE_NOT_RECORDED")]
        робота = СР.зібрати(СР.з_покриття_d1(рядки))["masked"]["work"][0]
        self.assertEqual(робота["field_seasons_blocked"], 2)
        self.assertEqual(робота["fields_blocked"], 1)
        self.assertEqual(робота["hectares_blocked"], 50.0)


class ТриЗнаменникиОкремо(unittest.TestCase):
    def test_читання_ніколи_не_менше_за_поле_сезони(self):
        рядки = [рядок("F-%d" % і, 2024, area=10.0,
                       missing_reason="SEEDING_RATE_NOT_RECORDED",
                       клітини={"PAST/INTERNAL_FARM_EVIDENCE":
                                "SEEDING_RATE_NOT_RECORDED"})
                 for і in range(5)]
        м = СР.зібрати(СР.з_покриття_d1(рядки))["masked"]
        р = м["work"][0]
        self.assertEqual(р["readings_blocked"], 10)
        self.assertEqual(р["field_seasons_blocked"], 5)
        self.assertEqual(р["fields_blocked"], 5)
        self.assertEqual(м["field_seasons_seen"], 5)


class НевідомеНеКовтається(unittest.TestCase):
    def test_незнана_причина_видна_окремо_а_не_зникає(self):
        рядки = [рядок("F-1", 2024, missing_reason="ЦІЛКОМ_НОВА_ПРИЧИНА_2027")]
        м = СР.зібрати(СР.з_покриття_d1(рядки))["masked"]
        self.assertEqual(м["work"], [])
        self.assertEqual(м["unclassified_reasons"],
                         {"ЦІЛКОМ_НОВА_ПРИЧИНА_2027": 1})
        self.assertTrue(м["an_unclassified_reason_is_not_an_empty_worklist"])

    def test_незнана_причина_валить_сторожу(self):
        import importlib.util
        шлях = os.path.join(КОРІНЬ, "перевірки", "список_робіт.py")
        спец = importlib.util.spec_from_file_location("ff_worklist_guard",
                                                      шлях)
        модуль = importlib.util.module_from_spec(спец)
        спец.loader.exec_module(модуль)
        рядки = [рядок("F-1", 2024, missing_reason="ЦІЛКОМ_НОВА_ПРИЧИНА_2027")]
        зв = СР.зібрати(СР.з_покриття_d1(рядки))
        провали = модуль.перевірити(зв, рядки)
        self.assertTrue(провали)
        self.assertIn("некласифікованих", провали[0])


class НеПіддатнеЗаповненнюНеМовчить(unittest.TestCase):
    def test_межа_моделі_не_стає_роботою_господарства(self):
        рядки = [рядок("F-1", 2024, missing_reason="OUT_OF_EXPERT_DOMAIN")]
        м = СР.зібрати(СР.з_покриття_d1(рядки))["masked"]
        self.assertEqual(м["work"], [])
        self.assertIn(П.ПОЗА_МЕТОДОМ,
                      м["kinds_not_unlockable_by_filling_in_data"])
        self.assertEqual(м["readings_by_kind"], {П.ПОЗА_МЕТОДОМ: 1})


class ПриватністьРоздільна(unittest.TestCase):
    def test_справжній_код_лишається_лише_у_приватній_частині(self):
        import json
        рядки = [рядок("СПРАВЖНІЙ-КОД-1406", 2024, position=47, area=10.0,
                       missing_reason="SEEDING_RATE_NOT_RECORDED")]
        зв = СР.зібрати(СР.з_покриття_d1(рядки))
        масковане = json.dumps(зв["masked"], ensure_ascii=False)
        self.assertNotIn("СПРАВЖНІЙ-КОД-1406", масковане)
        приватне = json.dumps(зв["private"], ensure_ascii=False)
        self.assertIn("СПРАВЖНІЙ-КОД-1406", приватне)
        self.assertTrue(зв["masked"]["no_real_field_code_appears_in_this_part"])


class НайдорожчеЗгори(unittest.TestCase):
    def test_порядок_за_кількістю_заблокованих_поле_сезонів(self):
        рядки = [рядок("F-%d" % і, 2024,
                       missing_reason="SEEDING_RATE_NOT_RECORDED")
                 for і in range(4)]
        рядки.append(рядок("F-9", 2024,
                           missing_reason="Не встановлено: група поля"))
        робота = СР.зібрати(СР.з_покриття_d1(рядки))["masked"]["work"]
        self.assertEqual([р["missing_input"] for р in робота],
                         [П.НОРМА_ВИСІВУ, П.ГРУПА_ПОЛЯ])


class КогортнийАдаптерТойСамий(unittest.TestCase):
    def test_девʼять_напрямів_читаються_тим_самим_збирачем(self):
        поля = [{
            "canonical_field_id": "F-1",
            "seasons": [{"season": 2024, "crop": "пшениця", "directions": [
                {"direction_key": "sowing", "missing_model_reasons": [
                    {"reason": "ABSENT_NO_OPERATION_JOURNAL_FOR_FIELD"}]}]}],
        }]
        м = СР.зібрати(СР.з_напрямів(поля))["masked"]
        self.assertEqual(м["work"][0]["missing_input"], П.ЖУРНАЛ_ОПЕРАЦІЙ)
        self.assertEqual(м["work"][0]["petals"], ["sowing"])
        self.assertEqual(м["work"][0]["petal_labels"], ["Сівба та строки"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
