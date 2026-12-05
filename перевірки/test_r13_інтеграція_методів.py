# -*- coding: utf-8 -*-
"""R13: методичний відбір керує числовими рядками штатного маршруту оцінок.

Тест виконує фактичне тіло ``гроші.py:оцінки`` без імпорту модуля: його
верхній рівень читає локальні дані господарств. Усі входи тут синтетичні.
"""

import ast
import collections
import pathlib
import types
import unittest


SOURCE = (pathlib.Path(__file__).resolve().parents[1]
          / "app" / "core" / "аналітика_поля" / "гроші.py")
FIELD = "synthetic_field"
CROP = "SYNTHETIC_CROP"
YEAR = "2026"


def production_route():
    tree = ast.parse(SOURCE.read_text(encoding="utf-8-sig"), filename=str(SOURCE))
    functions = [node for node in tree.body
                 if isinstance(node, ast.FunctionDef) and node.name == "оцінки"]
    assert len(functions) == 1
    code = compile(ast.Module(body=functions, type_ignores=[]), str(SOURCE), "exec")

    def effect(field, base, row, method):
        return {"питання": "діагностичний_вплив", "чинник": row["чинник"],
                "т_га": row["т_га"], "грн": row["грн"]}

    reasoning = types.SimpleNamespace(
        відставання=lambda field, base: {"питання": "відставання", "т_га": base["розрив_т_га"]},
        внесок_оцінений=effect,
        резерв_ґрунту=lambda *args: [],
        контраст_зон=lambda *args: None,
        пул=lambda *args: None,
        сценарії_пулу=lambda *args: None)
    tests = [{"чинник": "limitation", "назва": "synthetic limitation",
              "висновок": "оцінено"},
             {"чинник": "advantage", "назва": "synthetic advantage",
              "висновок": "оцінено"}]
    namespace = {"ОБ": reasoning, "ТЕСТИ": {CROP: tests},
                 "ЯКІСНІ_ЗА_СЛОВОМ": set(), "collections": collections,
                 "ПОЛЯ_ЖИВ": {}, "РІК": YEAR, "МЕЖА_N": 90,
                 "ПЛОЩИНА_СТОРІНКИ": {}, "НАБІР_2026": {},
                 "внески_зон": lambda *args: {}, "ЦІНИ_ДОБРИВ": None,
                 "ЦІНА_N": None}
    exec(code, namespace)
    return namespace["оцінки"]


def selected(*, limitation=None, advantage=None, weather=None, price=10000.0):
    decisions = [("A1.1", "limitation", limitation),
                 ("A1.1", "advantage", advantage),
                 ("A1.8", "погода сезону", weather)]
    methods = [{"method_id": method, "target": target, "decision": decision}
               for method, target, decision in decisions if decision is not None]
    base = {"культура": CROP, "розрив_т_га": 0.0, "ціна": price, "площа": 10.0}
    return {"база": base,
            "частки": [{"чинник": "limitation", "т_га": 1.2, "грн": 120000.0},
                       {"чинник": "advantage", "т_га": -0.4, "грн": -40000.0}],
            "методичний_відбір": {"methods": methods},
            "погода_року": {"т_га": 0.7, "грн_га": 7000.0, "грн": 70000.0}}


class R13MethodSelectionIntegration(unittest.TestCase):
    def setUp(self):
        self.route = production_route()

    def test_chosen_a11_preserves_both_effect_directions(self):
        result = self.route(FIELD, selected(limitation="chosen", advantage="chosen",
                                            weather="rejected"))
        self.assertEqual([row["питання"] for row in result],
                         ["відставання", "діагностичний_вплив", "діагностичний_вплив"])
        self.assertEqual([(row["чинник"], row["т_га"]) for row in result[1:]],
                         [("limitation", 1.2), ("advantage", -0.4)])
        self.assertEqual(result[0]["т_га"], 0.0)

    def test_rejected_a11_does_not_emit_its_numeric_row(self):
        result = self.route(FIELD, selected(limitation="rejected", advantage="chosen",
                                            weather="rejected"))
        effects = [row for row in result if row["питання"] == "діагностичний_вплив"]
        self.assertEqual([(row["чинник"], row["т_га"]) for row in effects],
                         [("advantage", -0.4)])

    def test_chosen_a18_emits_weather_on_its_separate_base(self):
        result = self.route(FIELD, selected(limitation="rejected", advantage="rejected",
                                            weather="chosen"))
        self.assertEqual([row["питання"] for row in result], ["відставання", "резерв"])
        weather = result[1]
        self.assertEqual(weather["method_id"], "A1.8")
        self.assertEqual(weather["т_га"], 0.7)
        self.assertEqual(weather["грн_га"], 7000.0)
        self.assertIn("не сумується", weather["статус"])

    def test_rejected_or_missing_a18_keeps_numeric_weather_out(self):
        for decision in ("rejected", None):
            with self.subTest(decision=decision):
                result = self.route(FIELD, selected(limitation="rejected",
                                                    advantage="rejected", weather=decision))
                self.assertEqual([row["питання"] for row in result], ["відставання"])


if __name__ == "__main__":
    unittest.main()
