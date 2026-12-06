# -*- coding: utf-8 -*-
"""Синтетичні перевірки передачі знань R13; приватних полів немає."""

import copy
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from app.core.аналітика_поля import релевантність, знання_для_солверів, комплексний_паспорт


class KnowledgeHandoffTests(unittest.TestCase):
    def test_умовні_альтернативи_р27_доходять_до_канону_та_паспорта(self):
        value = {"база": "внесено − винос", "роки_відомого_виносу": ["2025"],
                 "варіанти": [{"умова": "залишено", "баланс_кг_P2O5_га": 4, "знак": "невід'ємний"},
                              {"умова": "вивезено", "баланс_кг_P2O5_га": -4, "знак": "від'ємний"}],
                 "питання": "За які роки вивезено рештки?", "межа": "не ефект на врожай"}
        factor = {"factor_id": "живлення.P_рештки_альтернативи", "назва": "Рештки P",
                  "стан": "повний_облік_за_моделлю", "значення_поля": value,
                  "напрями_рішень": ["живлення", "управління_знаннями"], "revision": "source-rev"}
        matrix = релевантність.побудувати_матрицю([factor])
        self.assertEqual(matrix["фактори"][0]["значення_поля"], value)
        package = знання_для_солверів.зібрати(matrix)
        self.assertEqual(package["записи"][0]["значення_поля"], value)
        passport = комплексний_паспорт.зібрати({"релевантність_до_рішень": matrix,
                                                  "канонічні_знання": package})
        self.assertEqual(passport["розділи"]["фактори_впливу"]["дані"][0]["запис"]["значення_поля"], value)
        self.assertIn("баланс_кг_P2O5_га", str(passport["розділи"]["знання_для_солверів"]["дані"]))
        self.assertIn("Якщо вивезено: -4 кг P₂O₅/га", passport["markdown"])

    def test_partial_cost_link_survives_matrix_passport_and_handoff(self):
        link = {"стан": "частково_різні_грошові_бази",
                "оцінка_id_revision": "money-r6@money-rev",
                "грн_га_дії": 600, "грн_га_оцінки": 750,
                "межа_висновку": "умовні витрати; не історична втрата врожаю"}
        factor = {"factor_id": "історія_пшениця_N_понад_межу", "revision": "factor-rev",
                  "стан": "оцінено_порядково", "напрями_рішень": ["живлення"],
                  "грошовий_звязок": link}
        matrix = релевантність.побудувати_матрицю([factor])
        row = matrix["фактори"][0]
        self.assertEqual(row["грошовий_звязок"], link)
        package = знання_для_солверів.зібрати(matrix)
        record = package["записи"][0]
        self.assertEqual(record["грошовий_звязок"], link)
        self.assertEqual(record["джерельні_revision"], ["factor-rev"])
        self.assertTrue(all(x["майбутній_ефект_грн"] is None for x in record["напрями"]))
        passport = комплексний_паспорт.зібрати({
            "релевантність_до_рішень": matrix, "канонічні_знання": package})["розділи"]
        self.assertEqual(passport["фактори_впливу"]["дані"][0]["запис"]["грошовий_звязок"], link)
        self.assertEqual(passport["знання_для_солверів"]["дані"]["записи"][0]["грошовий_звязок"], link)

    def test_explicit_link_and_unknown_do_not_become_solver_prescription(self):
        matrix = релевантність.побудувати_матрицю(
            [{"factor_id": "f", "назва": "синтетичний ризик", "стан": "оцінено_порядково",
              "напрям_впливу": "обмеження", "revision": "r-f", "finding_id": "finding-f",
              "пов'язані_дії": ["a"], "напрями_рішень": ["ротація", "захист"],
              "механізм": "синтетичний механізм", "джерела": [{"шлях": "synthetic"}]}], [],
            [{"finding_id": "a", "revision": "r-a", "правило": "Р9", "площина": "Ротація / захист",
              "тип": "дія", "місце": 3}])
        before = copy.deepcopy(matrix)
        package = знання_для_солверів.зібрати(matrix)
        self.assertEqual(matrix, before)
        self.assertEqual(package["покриття"]["клітинок"], 9)
        record = package["записи"][0]
        self.assertEqual(record["factor_id"], "f")
        self.assertEqual(record["джерельні_revision"], ["r-f"])
        self.assertEqual(record["тип_revision"], "відбиток_всього_переданого_знання")
        self.assertEqual(len(record["revision"]), 64)
        self.assertEqual(record["характер_чинника"], "обмеження")
        rotation = next(x for x in record["напрями"] if x["напрям"] == "ротація")
        nutrition = next(x for x in record["напрями"] if x["напрям"] == "живлення")
        self.assertEqual(rotation["дії_id"], ["a"])
        self.assertTrue(rotation["для_розгляду_солвером"])
        self.assertEqual(nutrition["стан"], "не_оцінено")
        self.assertFalse(nutrition["для_розгляду_солвером"])
        self.assertIsNone(rotation["майбутній_ефект_т_га"])
        passport = комплексний_паспорт.зібрати({"канонічні_знання": package})["розділи"]
        self.assertEqual(passport["знання_для_солверів"]["стан"], "частково")
        self.assertEqual(passport["знання_для_солверів"]["дані"]["записи"][0]["factor_id"], "f")

    def test_source_without_revision_gets_explicit_derived_fingerprint(self):
        source = {"factor_id": "soil", "стан": "оцінено", "значення_поля": 5}
        a = знання_для_солверів.зібрати(релевантність.побудувати_матрицю([source]))
        b = знання_для_солверів.зібрати(релевантність.побудувати_матрицю([source]))
        self.assertEqual(a, b)
        self.assertEqual(a["записи"][0]["джерельні_revision"], [])
        self.assertEqual(a["записи"][0]["тип_revision"], "відбиток_всього_переданого_знання")
        changed = знання_для_солверів.зібрати(релевантність.побудувати_матрицю([
            {**source, "значення_поля": 6}]))
        self.assertNotEqual(a["записи"][0]["revision"], changed["записи"][0]["revision"])

    def test_action_revision_changes_handoff_revision_and_questions_survive(self):
        factor = {"factor_id": "f", "revision": "soil-r1", "пов'язані_дії": ["a"]}
        def make(revision):
            return релевантність.побудувати_матрицю([factor], [], [
                {"finding_id": "a", "revision": revision, "правило": "Р9",
                 "площина": "Ротація / захист", "тип": "дія", "місце": 1},
                {"finding_id": "gap", "правило": "Р11", "площина": "Управління знаннями",
                 "тип": "знання", "пропуск_даних": "синтетичний пропуск"},
            ])
        a = знання_для_солверів.зібрати(make("action-r1"))
        b = знання_для_солверів.зібрати(make("action-r2"))
        self.assertNotEqual(a["записи"][0]["revision"], b["записи"][0]["revision"])
        self.assertEqual(len(a["сигнали_дій"]), 1)
        self.assertEqual(a["відкриті_питання"][0]["чого_бракує"], "синтетичний пропуск")

    def test_historical_estimate_is_preserved_without_future_benefit(self):
        matrix = релевантність.побудувати_матрицю([{"factor_id": "soil"}])
        effect = {"чинник": "soil", "питання": "обмеження", "т_га": 0.4,
                  "грн_га": None, "method_id": "synthetic", "база": "синтетична"}
        package = знання_для_солверів.зібрати(matrix, [effect, {"чинник": "soil", "питання": "резерв", "т_га": 1}])
        self.assertEqual(package["записи"][0]["історичні_оцінки"][0]["запис"], effect)
        self.assertEqual(len(package["записи"][0]["історичні_оцінки"]), 1)
        self.assertTrue(all(d["майбутній_ефект_т_га"] is None for d in package["записи"][0]["напрями"]))

    def test_broken_matrix_is_rejected(self):
        matrix = релевантність.побудувати_матрицю([{"factor_id": "f"}])
        matrix["матриця"].pop()
        with self.assertRaises(ValueError):
            знання_для_солверів.зібрати(matrix)


if __name__ == "__main__":
    unittest.main()
