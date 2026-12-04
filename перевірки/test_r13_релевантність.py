# -*- coding: utf-8 -*-
"""Синтетична семантична перевірка матриці R13; без даних господарств."""

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from app.core.аналітика_поля.релевантність import НАПРЯМИ, НАСКРІЗНІ_ОДЕРЖУВАЧІ, markdown_summary, матриця_поля, побудувати_матрицю
from app.core.аналітика_поля.контекст_чинників import НАПРЯМИ as НАПРЯМИ_КОНТЕКСТУ


class RelevanceTests(unittest.TestCase):
    def cell(self, result, factor, direction):
        return next(c for c in result["матриця"] if c["factor_id"] == factor and c["напрям_рішення"] == direction)

    def test_explicit_factor_action_link_and_no_invented_other_links(self):
        factor = {"factor_id": "f1", "назва": "синтетичний чинник", "стан": "оцінено",
                  "напрям_впливу": "обмеження", "механізм": "джерело описало механізм",
                  "керованість": "адаптувати", "finding_id": "finding-f1", "revision": "rev1"}
        action = {"finding_id": "action-a1", "revision": "rev-a1", "factor_ids": ["f1"],
                  "правило": "Р9", "площина": "Ротація / захист", "тип": "дія", "місце": 2}
        result = побудувати_матрицю([factor], [], [action])
        self.assertEqual(len(result["матриця"]), len(НАПРЯМИ))
        for direction in ("ротація", "захист"):
            cell = self.cell(result, "f1", direction)
            self.assertEqual(cell["статус"], "релевантно")
            self.assertEqual(cell["доказ_зв'язку"][0]["правило"], "Р9")
            self.assertEqual(cell["майбутній_ефект_т_га"], None)
        self.assertEqual(self.cell(result, "f1", "живлення")["статус"], "не_оцінено")
        self.assertEqual(len(result["можливості"]), 2)

    def test_unlinked_historical_effect_does_not_predict_a_tool(self):
        effect = {"чинник": "soil-A", "питання": "обмеження", "т_га": 0.6,
                  "грн_га": 3000, "method_id": "synthetic", "джерела": [{"назва": "synthetic"}]}
        result = побудувати_матрицю([], [effect], [])
        self.assertEqual(len(result["можливості"]), 0)
        self.assertTrue(all(c["статус"] == "не_оцінено" for c in result["матриця"]))
        self.assertTrue(all(c["майбутній_ефект_грн"] is None for c in result["матриця"]))

    def test_data_gap_and_preserve_are_separate(self):
        result = побудувати_матрицю([], [], [
            {"ключ_інсайту": "gap", "правило": "Р11", "площина": "Управління знаннями",
             "тип": "знання", "пропуск_даних": "немає виміру"},
            {"ключ_інсайту": "keep", "правило": "Р18", "площина": "Збирання",
             "тип": "зберегти", "підстава": "підстав змінювати немає"},
        ])
        self.assertEqual(result["матриця"], [])
        self.assertEqual(result["сигнали_дій"][0]["стан"], "потрібні_дані")
        self.assertEqual(result["сигнали_дій"][1]["стан"], "без_зміни_за_наявними_даними")
        self.assertEqual(result["сигнали_дій"][1]["напрями"], ["збирання"])
        self.assertEqual(result["відкриті_питання"][0]["чого_бракує"], "немає виміру")

    def test_neutral_action_does_not_become_factor_link(self):
        result = побудувати_матрицю([{"factor_id": "f", "напрями_рішень": ["ротація"]}], [], [
            {"ключ_інсайту": "other", "правило": "Р14", "площина": "Сівба — генетика", "тип": "дія"},
        ])
        self.assertEqual(self.cell(result, "f", "культура_й_гібрид")["статус"], "не_оцінено")
        self.assertEqual(self.cell(result, "f", "ротація")["статус"], "релевантно_без_визначеної_дії")
        self.assertEqual(result["сигнали_дій"][0]["напрями"], ["культура_й_гібрид", "сівба"])

    def test_adapter_uses_current_field_shape(self):
        result = матриця_поля({"гроші": [], "дії": [{"ключ_інсайту": "a", "правило": "Р5",
                                                          "площина": "Ротація", "тип": "дія"}]})
        self.assertEqual(result["фактори"], [])
        self.assertEqual(result["сигнали_дій"][0]["напрями"], ["ротація"])

    def test_native_factor_inventory_and_effect_filter(self):
        field = {"гроші_запис": {"перевірено": [{"чинник": "soil-A", "назва": "A",
                                                  "висновок": "оцінено", "значення_поля": 3.4},
                                                 {"чинник": "soil-B", "назва": "B",
                                                  "висновок": "неможливо", "бракує": "немає виміру"}]},
                 "гроші": [{"чинник": "soil-A", "питання": "обмеження", "т_га": 0.3,
                             "method_id": "synthetic"},
                            {"питання": "резерв", "т_га": 2.0},
                            {"питання": "витрати", "грн": 1000}],
                 "дії": [{"ключ_інсайту": "action", "правило": "Р3", "площина": "Живлення", "тип": "дія"}]}
        result = матриця_поля(field)
        self.assertEqual({r["factor_id"] for r in result["фактори"]}, {"soil-A", "soil-B"})
        self.assertEqual(next(r for r in result["фактори"] if r["factor_id"] == "soil-A")["напрям_впливу"], "обмеження")
        self.assertEqual(self.cell(result, "soil-A", "живлення")["статус"], "не_оцінено")
        self.assertEqual(result["сигнали_дій"][0]["напрями"], ["живлення"])

    def test_documented_factor_context_is_not_action_or_future_effect(self):
        field = {"гроші_запис": {"перевірено": [
            {"чинник": "норма", "назва": "норма", "висновок": "оцінено", "значення_поля": 4},
            {"чинник": "ґ_pH_KCl", "назва": "pH", "висновок": "неможливо", "бракує": "немає виміру"},
        ]}, "гроші": [], "дії": []}
        result = матриця_поля(field)
        sowing = self.cell(result, "норма", "сівба")
        self.assertEqual(sowing["статус"], "контекст_для_оцінювання")
        self.assertEqual(sowing["дії_id"], [])
        self.assertIsNone(sowing["майбутній_ефект_т_га"])
        self.assertEqual(sowing["доказ_зв'язку"][0]["тип"], "документований_контекст_рішення")
        self.assertEqual(self.cell(result, "ґ_pH_KCl", "вапнування")["статус"], "контекст_без_оцінки")
        self.assertEqual(self.cell(result, "ґ_pH_KCl", "точне_управління")["статус"], "не_оцінено")
        self.assertEqual(result["можливості"], [])

    def test_existing_r9_factor_and_action_share_explicit_id(self):
        field = {"гроші_запис": {"перевірено": []}, "гроші": [],
                 "фактори_поля": [{"factor_id": "ризик_післядії_гербіцидів",
                                    "стан": "оцінено_порядково", "значення_поля": 2,
                                    "напрями_рішень": ["ротація", "захист"],
                                    "пов'язані_дії": ["r9-finding"],
                                    "джерела": [{"шлях": "синтетичні факти"}]}],
                 "дії": [{"finding_id": "r9-finding", "revision": "r1", "правило": "Р9",
                           "площина": "Ротація / захист", "тип": "дія", "місце": 7}]}
        result = матриця_поля(field)
        self.assertEqual(len(result["фактори"]), 1)
        for direction in ("ротація", "захист"):
            cell = self.cell(result, "ризик_післядії_гербіцидів", direction)
            self.assertEqual(cell["статус"], "релевантно")
            self.assertEqual(cell["дії_id"], ["r9-finding"])
            self.assertIsNone(cell["майбутній_ефект_т_га"])
        self.assertEqual(len(result["можливості"]), 2)

    def test_explicit_inapplicability_and_no_action_require_reason(self):
        result = побудувати_матрицю([{"factor_id": "f", "стани_рішень": {
            "захист": {"стан": "не_застосовується", "чому": "контекст не містить об'єкта", "джерело": "synthetic"},
            "сівба": {"стан": "без_зміни_за_наявними_даними", "чому": "перевірку проведено", "джерело": "synthetic"},
        }}])
        self.assertEqual(self.cell(result, "f", "захист")["статус"], "не_застосовується")
        self.assertEqual(self.cell(result, "f", "сівба")["статус"], "без_зміни_за_наявними_даними")

    def test_r01_nine_directions_keep_crosscutting_recipients_separate(self):
        self.assertEqual(НАПРЯМИ, (
            "культура_й_гібрид", "сівба", "живлення", "ротація", "захист",
            "обробіток_і_трафік", "вапнування", "водний_режим", "точне_управління"))
        self.assertEqual(НАСКРІЗНІ_ОДЕРЖУВАЧІ, ("збирання", "управління_знаннями"))
        self.assertEqual(НАПРЯМИ, НАПРЯМИ_КОНТЕКСТУ)
        result = побудувати_матрицю([], [], [
            {"ключ_інсайту": "h", "правило": "Р18", "площина": "Збирання", "тип": "зберегти"},
            {"ключ_інсайту": "k", "правило": "Р11", "площина": "Управління знаннями", "тип": "знання"},
        ])
        self.assertEqual(result["матриця"], [])
        self.assertEqual([s["напрями"] for s in result["сигнали_дій"]], [["збирання"], ["управління_знаннями"]])

    def test_inherited_action_and_question_priority_without_new_score(self):
        actions = [
            {"ключ_інсайту": "late", "правило": "Р11", "площина": "Управління знаннями",
             "тип": "знання", "пропуск_даних": "потрібен аналіз", "місце": 4},
            {"ключ_інсайту": "first", "правило": "Р9", "площина": "Ротація / захист",
             "тип": "дія", "місце": 1},
            {"ключ_інсайту": "tie", "правило": "Р14", "площина": "Сівба — генетика",
             "тип": "дія", "місце": 1},
        ]
        result = побудувати_матрицю([{"factor_id": "missing", "бракує": "немає джерела"}], [], actions)
        self.assertEqual([s["дія_id"] for s in result["сигнали_дій"]], ["first", "tie", "late"])
        self.assertEqual([s["пріоритет"]["місце"] for s in result["сигнали_дій"]], [1, 1, 4])
        self.assertTrue(all(o["пріоритет"]["новий_бал"] is None for o in result["можливості"]))
        self.assertEqual(result["відкриті_питання"][0]["дії_id"], ["late"])
        self.assertEqual(result["відкриті_питання"][0]["пріоритет"]["місце"], 4)
        self.assertEqual(result["відкриті_питання"][1]["factor_id"], "missing")
        self.assertEqual(result["відкриті_питання"][1]["пріоритет"]["стан"], "не_ранжовано")

    def test_markdown_renders_all_directions_and_only_inherited_priorities(self):
        result = побудувати_матрицю([{"factor_id": "f", "напрями_рішень": ["ротація"]}], [], [
            {"ключ_інсайту": "a", "правило": "Р9", "площина": "Ротація / захист",
             "тип": "дія", "місце": 2},
            {"ключ_інсайту": "b", "правило": "Р11", "площина": "Управління знаннями",
             "тип": "знання", "пропуск_даних": "немає виміру", "місце": 1},
        ])
        rendered = markdown_summary(result)
        for direction in НАПРЯМИ:
            self.assertIn(f"| {direction} |", rendered)
        self.assertIn("| ротація | 1 | 1 | 0 |", rendered)
        self.assertIn("Місце 1: Р11", rendered)
        self.assertLess(rendered.index("Місце 1: Р11"), rendered.index("Місце 2: Р9"))
        self.assertEqual(rendered.count("Місце 2: Р9"), 1)
        self.assertIn("Майбутній ефект заходу невідомий", rendered)

    def test_linked_question_inherits_place_and_unlinked_factor_question_does_not(self):
        result = побудувати_матрицю(
            [{"factor_id": "linked"}, {"factor_id": "unlinked", "бракує": "немає даних"}], [],
            [{"ключ_інсайту": "ask", "factor_ids": ["linked"], "правило": "Р11",
              "площина": "Управління знаннями", "тип": "знання",
              "пропуск_даних": "потрібен вимір", "місце": 3}],
        )
        self.assertEqual(result["відкриті_питання"][0]["factor_id"], "linked")
        self.assertEqual(result["відкриті_питання"][0]["пріоритет"]["місце"], 3)
        self.assertEqual(result["відкриті_питання"][1]["factor_id"], "unlinked")
        self.assertIsNone(result["відкриті_питання"][1]["пріоритет"]["місце"])


if __name__ == "__main__":
    unittest.main()
