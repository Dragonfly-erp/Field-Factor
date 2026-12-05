"""A1.8 від штатного відбору і грошової оцінки до можливості та пакета знань."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.core.аналітика_поля import висновки, знання_для_солверів, методи, релевантність
from перевірки.test_r13_інтеграція_методів import CROP, FIELD, production_route, selected


class ПередачаA18(unittest.TestCase):
    def тракт(self, ratio, actual_yield, *, reject=False, attach=True):
        rec = selected(price=12000)
        rec["база"].update(урожай=actual_yield, записаний=actual_yield is not None)
        model = методи.group_weather_contrast([(FIELD, 0.5, ratio * 0.5)],
                    recorded_yield_t_ha=actual_yield, area_ha=10, price_uah_t=12000)
        model["календар_групи"] = [{"поле": FIELD, "причина": None, "початок_моделі": "2025-10-02",
                                     "збирання_попередника": "2025-09-01"}]
        rec["погода_року"] = model
        if reject:
            del rec["погода_року"]
            rec["погода_року_не_оцінено"] = "модель закінчується після фактичного збирання"
        context = {"crop": CROP, "season": 2026, "yield_t_ha": actual_yield, "yield_status": "recorded"}
        methods = методи.select_historical_methods(context, методи.attempts_from_money_record(rec, 2026))
        rec["методичний_відбір"] = methods
        rows = [r for r in production_route()(FIELD, rec) if r.get("method_id") == "A1.8"]
        subject = "гроші.резерв" if rows else "гроші.запис_поля"
        source = висновки._запис("розрахунок", висновки.ід("synthetic", FIELD, subject, "2026"),
                                {"код": subject}, {"поле_id": FIELD}, {}, [], {}, {}, {},
                                {"вхід": rows or rec.get("погода_року_не_оцінено")})
        if rows and attach:
            rows[0].update(finding_id=source["id"], revision=source["revision"])
        factor = релевантність.фактор_водного_контрасту(rows, methods, source if not rows else None)
        matrix = релевантність.матриця_поля({"гроші": rows, "фактори_поля": [factor] if factor else []})
        return matrix, знання_для_солверів.зібрати(matrix, rows), source

    def test_напрям_сума_та_підстава(self):
        for typical, actual_yield, impact, money, direction in [
                (0.9, 5, -0.5, -60000, "перевага"), (1.1, 5, 0.5, 60000, "обмеження"),
                (1.0, 5, 0, 0, "нейтрально"),
                (0.9, None, None, None, "перевага")]:
            with self.subTest(typical=typical, actual_yield=actual_yield):
                matrix, solvers, source = self.тракт(typical, actual_yield)
                factor, = solvers["записи"]
                value, = factor["історичні_оцінки"]
                value = value["запис"]
                self.assertEqual(factor["характер_чинника"], direction)
                self.assertAlmostEqual(value["контраст_частка"], typical - 1)
                if impact is None:
                    self.assertIsNone(value["т_га"])
                    self.assertIsNone(value["грн"])
                else:
                    self.assertAlmostEqual(value["т_га"], impact)
                    self.assertAlmostEqual(value["грн"], money)
                self.assertEqual((value["finding_id"], value["revision"]), (source["id"], source["revision"]))
                opportunity, = matrix["можливості"]
                self.assertEqual(opportunity["напрям_рішення"], "водний_режим")
                priority = opportunity["пріоритет"]
                self.assertEqual(priority["стан"], "зберегти_і_спостерігати" if typical == 1 else "звірити_польову_експозицію")
                self.assertEqual(priority["джерело"], висновки.посилання(source))
                self.assertIsNone(opportunity["майбутній_ефект"])

    def test_відмова_несе_підставу_і_не_породжує_можливості(self):
        matrix, solvers, source = self.тракт(0.9, 5, reject=True)
        factor, = solvers["записи"]
        self.assertEqual(factor["історичні_оцінки"], [])
        self.assertEqual(matrix["можливості"], [])
        question, = matrix["відкриті_питання"]
        self.assertIn("фактичного збирання", question["чого_бракує"])
        self.assertEqual(question["пріоритет"]["джерело"], висновки.посилання(source))

    def test_паспорт_показує_відносну_перевагу_без_урожаю(self):
        from app.core.аналітика_поля import комплексний_паспорт

        rec = selected(weather="chosen", price=12000)
        rec["база"].update(урожай=None, записаний=False)
        rec["погода_року"] = методи.group_weather_contrast([(FIELD, 0.8, 0.6)])
        rows = [r for r in production_route()(FIELD, rec) if r.get("method_id") == "A1.8"]
        self.assertEqual(len(rows), 1)
        self.assertIsNone(rows[0]["т_га"])
        self.assertIsNone(rows[0]["грн_га"])
        md = комплексний_паспорт.зібрати({"гроші": rows})["markdown"]
        rendered = next(line for line in md.splitlines() if "проти типового року" in line)
        self.assertIn("−25,00% (умовна перевага)", rendered)
        self.assertIn(rows[0]["база"], rendered)
        self.assertIn("| невідомо | невідомо |", rendered)

    def test_сирий_рядок_без_канонічного_посилання(self):
        matrix, solvers, _ = self.тракт(0.9, 5, attach=False)
        self.assertEqual(matrix["можливості"], [])
        self.assertEqual(solvers["записи"], [])


if __name__ == "__main__":
    unittest.main()
