# -*- coding: utf-8 -*-
"""R13, блок 1: синтетичний контракт діагностичних впливів поля.

Виконуються справжні тіла функцій грошового шару. AST вибирає їх без
імпорту модуля, бо його верхній рівень читає локальні дані господарств.
Жоден тест не використовує або не створює клієнтських знімків.
"""

import ast
import collections
import contextlib
import io
import json
import pathlib
import tempfile
import types
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
SOURCE = ROOT / "app" / "core" / "аналітика_поля" / "гроші.py"
FUNCTIONS = ("база_поля", "частки", "головне")
REASONING_SOURCE = ROOT / "app" / "core" / "аналітика_поля" / "обґрунтування.py"
REASONING_FUNCTIONS = ("м", "суми_ефекту", "відставання", "внесок_оцінений")
FIELD = "synthetic_field"
CROP = "SYNTHETIC_CROP"
YEAR = "2026"


def actual_functions(namespace, source=SOURCE, names=FUNCTIONS):
    """Compile selected production functions without module-level data reads."""
    tree = ast.parse(source.read_text(encoding="utf-8-sig"), filename=str(source))
    selected = [node for node in tree.body
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                and node.name in names]
    assert {node.name for node in selected} == set(names)
    code = compile(ast.Module(body=selected, type_ignores=[]), str(source), "exec")
    exec(code, namespace)
    return namespace


def fixture(*, yield_t_ha=5.0, price=10000.0, area=10.0):
    """A complete synthetic crop comparison; factor values encode effects."""
    field = {"поле": {"площа_га": area, "площа_заявлена_га": None,
                      "назва": "synthetic", "масив": None},
             "заг": {YEAR: {"культура": CROP, "урожай_т_га": yield_t_ha}}}
    # With median 6 t/ha and slope 1, the values below yield +1.2, +0.6
    # and -0.4 t/ha. These are arbitrary software fixtures, not agronomic norms.
    effects = {"loss_A": -0.2, "loss_B": -0.1, "benefit": 1.0 / 15.0}
    tests = [{"культура": CROP, "чинник": name, "назва": name,
              "висновок": "оцінено", "площина": "технологія",
              "нахил_індексу_на_одиницю": 1.0,
              "діапазон_нахилу": [1.0, 1.0], "рядків": 8,
              "полів": 3, "роки": [YEAR], "p": 0.01, "q": 0.02,
              "покращення_поза_навчанням": 0.05}
             for name in effects]
    ns = {"__doc__": "Synthetic R13 acceptance fixture",
          "collections": collections, "json": json,
          "ПОЛЯ": {FIELD: field}, "РІК": YEAR,
          "МОД": {}, "МЕДІАНА": {CROP: (6.0, 3)},
          "ЦІНА": ({CROP: {"грн_т": price}} if price is not None else {}),
          "БАЗА": {}, "ТЕСТИ": {CROP: tests},
          "ЯКІСНІ_ЗА_СЛОВОМ": set(),
          "ПЛОЩИНА_СТОРІНКИ": {"технологія": "технологія"},
          "РЯДКИ_СТОРІНКИ": ["технологія"],
          "значення": lambda f, key: effects[key],
          "типове": lambda crop, key: 0.0,
          "ВИБРАНІ": [FIELD], "П56": [], "ВХОДИ": {},
          "Ф": {"тести": tests}, "ЦІНА_N": None,
          "перевірено": lambda f, crop: [],
          "резерв": lambda f, base: None,
          "погода_року": lambda f, base: None,
          "азот": lambda f, base: None,
          "оцінки": lambda f, record: [],
          "МЕТОДИ": types.SimpleNamespace(
              attempts_from_money_record=lambda record, season: [],
              select_historical_methods=lambda context, attempts: {"methods": [], "accounting_status": "synthetic"}),
          "С": types.SimpleNamespace(параметр=lambda key: None)}
    actual_functions(ns)
    ns["БАЗА"][FIELD] = ns["база_поля"](FIELD)
    return ns


def output_of_main(ns):
    with tempfile.TemporaryDirectory(prefix="ff_r13_block1_") as temp:
        path = pathlib.Path(temp) / "output.json"
        ns["ВИХІД"] = path
        with contextlib.redirect_stdout(io.StringIO()):
            ns["головне"]()
        return json.loads(path.read_text(encoding="utf-8"))


def reasoning_functions():
    ns = {"С": types.SimpleNamespace(Р=YEAR, ОПИС={})}
    return actual_functions(ns, REASONING_SOURCE, REASONING_FUNCTIONS)


class R13Block1PhysicalEffects(unittest.TestCase):
    def test_effects_are_not_clipped_to_observed_yield_gap(self):
        ns = fixture(yield_t_ha=5.0)
        rows, compressed = ns["частки"](FIELD)
        by_factor = {row["чинник"]: row for row in rows}
        self.assertAlmostEqual(ns["БАЗА"][FIELD]["розрив_т_га"], 1.0)
        self.assertAlmostEqual(by_factor["loss_A"]["т_га"], 1.2)
        self.assertAlmostEqual(by_factor["loss_B"]["т_га"], 0.6)
        self.assertAlmostEqual(by_factor["benefit"]["т_га"], -0.4)
        self.assertFalse(compressed)
        for row in rows:
            with self.subTest(factor=row["чинник"]):
                self.assertAlmostEqual(row["у_підсумок_т_га"], row["т_га"])

    def test_above_median_field_retains_both_effect_directions(self):
        ns = fixture(yield_t_ha=7.0)
        rows, compressed = ns["частки"](FIELD)
        self.assertEqual(ns["БАЗА"][FIELD]["розрив_т_га"], 0.0)
        self.assertFalse(compressed)
        retained = [row["у_підсумок_т_га"] for row in rows]
        self.assertTrue(any(value > 0 for value in retained))
        self.assertTrue(any(value < 0 for value in retained))
        for row in rows:
            with self.subTest(factor=row["чинник"]):
                self.assertAlmostEqual(row["у_підсумок_т_га"], row["т_га"])

    def test_distinct_effects_are_not_reported_as_additive_gap(self):
        ns = fixture(yield_t_ha=5.0)
        result = output_of_main(ns)
        field = result["поля"][FIELD]
        summary = result["підсумок"]
        self.assertEqual(field["база"]["грн"], 100000.0)
        self.assertIsNone(field["не_зясовано_грн"])
        self.assertIsNone(summary["не_зясовано_грн"])
        self.assertIsNone(summary["площини_грн"]["технологія"])
        self.assertIsNone(summary["окремо"]["резерв_полів_вище_медіани_т"])
        self.assertFalse(field["частки_стиснуто"])
        self.assertTrue(all("сумув" in row["сумування"] for row in field["частки"]))

    def test_no_crop_price_does_not_block_physical_estimates(self):
        ns = fixture(price=None)
        out = output_of_main(ns)["поля"][FIELD]
        self.assertFalse(out["база"]["в_базі"])
        self.assertEqual(out["база"]["натуральний"]["медіана"], 6.0)
        self.assertEqual(out["база"]["натуральний"]["розрив_т_га"], 1.0)
        self.assertEqual(len(out["частки"]), 3)
        for row in out["частки"]:
            with self.subTest(factor=row["чинник"]):
                self.assertAlmostEqual(row["у_підсумок_т_га"], row["т_га"])
                self.assertIsNone(row["грн_га"])
                self.assertIsNone(row["грн"])

    def test_no_field_area_does_not_block_per_hectare_estimates(self):
        ns = fixture(area=None)
        out = output_of_main(ns)["поля"][FIELD]
        self.assertFalse(out["база"]["в_базі"])
        self.assertEqual(out["база"]["натуральний"]["площа"], None)
        self.assertEqual(len(out["частки"]), 3)
        for row in out["частки"]:
            with self.subTest(factor=row["чинник"]):
                self.assertAlmostEqual(row["у_підсумок_т_га"], row["т_га"])
                self.assertIsNotNone(row["грн_га"])
                self.assertIsNone(row["грн"])

    def test_reasoning_keeps_both_signs_above_median_without_gap_attribution(self):
        ns = fixture(yield_t_ha=7.0)
        functions = reasoning_functions()
        base = ns["БАЗА"][FIELD]
        rows = {row["чинник"]: row for row in ns["частки"](FIELD)[0]}
        tests = {test["чинник"]: test for test in ns["ТЕСТИ"][CROP]}
        loss = functions["внесок_оцінений"](FIELD, base, rows["loss_A"], tests["loss_A"])
        benefit = functions["внесок_оцінений"](FIELD, base, rows["benefit"], tests["benefit"])
        gap = functions["відставання"](FIELD, base)
        self.assertEqual(gap["т_га"], 0.0)
        self.assertEqual(gap["грн"], 0.0)
        self.assertEqual(loss["питання"], "обмеження")
        self.assertAlmostEqual(loss["т_га"], 1.2)
        self.assertAlmostEqual(loss["грн_га"], 12000.0)
        self.assertEqual(benefit["питання"], "перевага")
        self.assertAlmostEqual(benefit["т_га"], -0.4)
        self.assertAlmostEqual(benefit["грн"], -40000.0)
        for effect in (loss, benefit):
            self.assertIn("не сумувати", effect["статус"])
            self.assertIn("віднесення частки розриву", effect["достатньо_для"])

    def test_reasoning_keeps_physical_estimates_without_price(self):
        ns = fixture(price=None)
        functions = reasoning_functions()
        base = ns["БАЗА"][FIELD]
        rows = {row["чинник"]: row for row in ns["частки"](FIELD)[0]}
        tests = {test["чинник"]: test for test in ns["ТЕСТИ"][CROP]}
        gap = functions["відставання"](FIELD, base)
        self.assertEqual(gap["т_га"], 1.0)
        self.assertIsNone(gap["грн_га"])
        self.assertIsNone(gap["грн"])
        for name, direction in (("loss_A", "обмеження"), ("benefit", "перевага")):
            effect = functions["внесок_оцінений"](FIELD, base, rows[name], tests[name])
            with self.subTest(factor=name):
                self.assertEqual(effect["питання"], direction)
                self.assertAlmostEqual(effect["т_га"], rows[name]["т_га"])
                if name == "loss_A":
                    self.assertGreater(effect["т_га"], gap["т_га"])
                self.assertIn("не сумувати", effect["статус"])
                self.assertIsNone(effect["грн_га"])
                self.assertIsNone(effect["грн"])

    def test_reasoning_keeps_per_hectare_money_without_area(self):
        ns = fixture(area=None)
        functions = reasoning_functions()
        base = ns["БАЗА"][FIELD]
        rows = {row["чинник"]: row for row in ns["частки"](FIELD)[0]}
        tests = {test["чинник"]: test for test in ns["ТЕСТИ"][CROP]}
        gap = functions["відставання"](FIELD, base)
        self.assertEqual(gap["т_га"], 1.0)
        self.assertEqual(gap["грн_га"], 10000.0)
        self.assertIsNone(gap["грн"])
        for name, direction in (("loss_A", "обмеження"), ("benefit", "перевага")):
            effect = functions["внесок_оцінений"](FIELD, base, rows[name], tests[name])
            with self.subTest(factor=name):
                self.assertEqual(effect["питання"], direction)
                self.assertAlmostEqual(effect["т_га"], rows[name]["т_га"])
                self.assertIsNotNone(effect["грн_га"])
                self.assertIsNone(effect["грн"])


if __name__ == "__main__":
    unittest.main()
