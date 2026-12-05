# -*- coding: utf-8 -*-
"""Лише синтетичний первинний ряд для спостережного фактора Р6."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "р6_історія", ROOT / "app" / "core" / "аналітика_поля" / "р6_історія.py")
Р6 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(Р6)


def _action(years, threshold=90, revision="r1"):
    last_year, last_n = years[-1]
    basis = ("практика поля на пшениці: " +
             ", ".join(f"{y} — {n:.0f} кг N" for y, n in years) +
             f"; межа Власника {threshold}; якщо практика {last_year} повториться — "
             f"{last_n - threshold:.0f} кг понад межу")
    a = {"правило": "Р6", "що": f"Азот на пшениці — не вище межі {threshold} кг",
         "підстава": basis,
         "finding_id": "action-r6", "revision": revision}
    f = {"id": "action-r6", "revision": revision,
         "область": {"господарство_id": "farm", "поле_id": "field", "сезон": 2024},
         "твердження": {"код": "дія.Р6", "людською": a["що"]},
         "подання": {"запис": {"підстава": basis, "інсайт": "Азот на пшениці вище межі Власника"}},
         "залежності": {"правила": [{"правило_id": "Р6"}]}}
    return a, f


class Р6ІсторіяTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="ff-r6-synthetic-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.history = self.root / "farm" / "field" / "історія"
        self.history.mkdir(parents=True)
        self.rule = self.root / "рушій.py"
        self.rule.write_text("МЕЖА_N_ПШЕНИЦЯ = 90\n", encoding="utf-8")
        self.general = {"2021": {"культура": "Пшениця озима", "статус": "WORKING",
                                 "джерело": "synthetic-general-2021", "записано": "2023-01-01"},
                        "2022": {"культура": "Соя", "статус": "WORKING",
                                 "джерело": "synthetic-general-2022", "записано": "2023-01-01"},
                        "2024": {"культура": "Пшениця озима", "статус": "WORKING",
                                 "джерело": "synthetic-general-2024", "записано": "2025-01-01"}}
        self.nutrition = {"2021": {"N": 80, "P": 11, "статус": "WORKING",
                                   "джерело": "synthetic-N-2021", "записано": "2023-01-01"},
                          "2024": {"N": 120, "P": 20, "статус": "WORKING",
                                   "джерело": "synthetic-N-2024", "записано": "2025-01-01"}}
        self.write()

    def write(self):
        (self.history / "загальне.json").write_text(
            json.dumps({"блок": "загальне", "роки": self.general}, ensure_ascii=False), encoding="utf-8")
        (self.history / "живлення.json").write_text(
            json.dumps({"блок": "живлення", "роки": self.nutrition}, ensure_ascii=False), encoding="utf-8")

    def run_factor(self, years=None, cutoff=None, revision="r1", with_action=True):
        years = years or [(2021, 80), (2024, 120)]
        action, finding = _action(years, revision=revision)
        record = {"історичний_ряд": {"сезони": [
            {"рік": y, "культура": r["культура"]} for y, r in sorted(self.general.items())]},
            "дії": [action] if with_action else []}
        return Р6.зібрати(record, [finding] if with_action else [], self.root,
                           господарство="farm", поле="field", сезон=2024,
                           виробник_sha256="a" * 64, рушій_path=self.rule,
                           дата_знань=cutoff)

    def money_case(self, money_price=20, action_price=20, stale_arithmetic=False):
        action, finding = _action([(2021, 80), (2024, 120)])
        action["грн"] = 30 * action_price
        finding["твердження"]["значення"] = {"грн": action["грн"]}
        finding["подання"]["запис"]["грн"] = action["грн"]
        total = 30 * 10 * money_price
        name = "азот понад межу Власника (120 кг/га д. р. при межі 90)"
        money_row = {"питання": "витрати", "що": name, "грн": total,
                     "finding_id": "money-r6", "revision": "money-rev"}
        money_finding = {
            "id": "money-r6", "revision": "money-rev",
            "область": {"господарство_id": "farm", "поле_id": "field", "сезон": 2024},
            "твердження": {"код": "гроші.витрати", "людською": name,
                            "значення": {"грн": total}},
            "економіка": {"оцінки": [{"тип": "потенціал_економії",
                                       "статус": "окремо: гроші витрат, не урожаю",
                                       "арифметика_з_первинних": {
                                           "відтворено": not stale_arithmetic,
                                           "грн_з_первинних": total}}]},
            "джерела": [
                {"роль": "норма азоту сезону", "рядок_або_json_path": "роки/2024/N",
                 "значення": 120, "source_id": "farm/field/історія/живлення.json#роки/2024/N"},
                {"роль": "межа", "значення": 90, "source_id": "ПРАВИЛА/03#N"},
                {"роль": "площа поля", "значення": 10, "source_id": "field/поле.json#площа_га"},
                {"роль": "ціна азоту (карбамід)", "ціна_N_грн_кг": money_price,
                 "source_id": "ціни_добрив.json#карбамід_грн_т"}]}
        for source in money_finding["джерела"]:
            source["підполе_sha256"] = "s" * 64
        record = {"історичний_ряд": {"сезони": [
            {"рік": y, "культура": r["культура"]} for y, r in sorted(self.general.items())]},
                  "дії": [action], "гроші": [money_row]}
        return Р6.зібрати(record, [finding, money_finding], self.root,
                           господарство="farm", поле="field", сезон=2024,
                           виробник_sha256="a" * 64, рушій_path=self.rule)

    def test_primary_years_threshold_and_canonical_action(self):
        f = self.run_factor()
        self.assertEqual(f["значення_поля"]["N_кг_га"], 120)
        self.assertEqual(f["значення_поля"]["понад_межу_кг_га"], 30)
        self.assertEqual(f["значення_поля"]["сезонів_з_N"], 2)
        self.assertEqual(f["пов'язані_дії"], ["action-r6"])
        self.assertIn("частковий", f["тип_звязку"])
        self.assertEqual(f["джерела"][0]["пов'язана_дія"], "action-r6@r1")
        self.assertEqual(f["джерела"][0]["роки"][1]["живлення"]["статус"], "WORKING")
        for key in ("історичний_вплив_т_га", "історичний_вплив_грн",
                    "майбутній_ефект_т_га", "майбутній_ефект_грн"):
            self.assertIsNone(f[key])

    def test_exact_money_line_links_conditional_cost_only(self):
        factor = self.money_case()
        link = factor["грошовий_звязок"]
        self.assertEqual(link["стан"], "частково_числовий_збіг")
        self.assertEqual(link["оцінка_id_revision"], "money-r6@money-rev")
        self.assertEqual(link["грн_га_дії"], link["грн_га_оцінки"])
        self.assertIn("не історична втрата врожаю", link["межа_висновку"])
        self.assertIn("джерело ціни дії", factor["тип_звязку"])

    def test_different_prices_keep_partial_link_and_two_amounts(self):
        link = self.money_case(money_price=25)["грошовий_звязок"]
        self.assertEqual(link["стан"], "частково_різні_грошові_бази")
        self.assertNotEqual(link["грн_га_дії"], link["грн_га_оцінки"])

    def test_unverified_primary_money_arithmetic_fails_closed(self):
        link = self.money_case(stale_arithmetic=True)["грошовий_звязок"]
        self.assertEqual(link["стан"], "не_повязано")
        self.assertNotIn("оцінка_id_revision", link)

    def test_changed_N_cannot_keep_old_action_link(self):
        self.nutrition["2024"]["N"] = 130
        self.write()
        f = self.run_factor()
        self.assertEqual(f["значення_поля"]["N_кг_га"], 130)
        self.assertEqual(f["пов'язані_дії"], [])

    def test_action_from_other_season_cannot_link(self):
        action, finding = _action([(2021, 80), (2024, 120)])
        finding["область"]["сезон"] = 2023
        record = {"історичний_ряд": {"сезони": [
            {"рік": y, "культура": r["культура"]} for y, r in sorted(self.general.items())]},
            "дії": [action]}
        factor = Р6.зібрати(record, [finding], self.root,
                            господарство="farm", поле="field", сезон=2024,
                            виробник_sha256="a" * 64, рушій_path=self.rule)
        self.assertEqual(factor["пов'язані_дії"], [])

    def test_unrelated_nutrient_and_action_price_revision_do_not_revise_observation(self):
        before = self.run_factor()
        self.nutrition["2024"]["P"] = 99
        self.write()
        after = self.run_factor(revision="price-changed")
        self.assertEqual(before["revision"], after["revision"])
        self.assertNotEqual(before["джерела"][0]["живлення"]["файл_sha256"],
                            after["джерела"][0]["живлення"]["файл_sha256"])
        self.assertEqual(after["джерела"][0]["пов'язана_дія"], "action-r6@price-changed")

    def test_threshold_comes_from_current_engine_code(self):
        self.rule.write_text("МЕЖА_N_ПШЕНИЦЯ = 100\n", encoding="utf-8")
        f = self.run_factor()
        self.assertEqual(f["значення_поля"]["межа_Власника_кг_га"], 100)
        self.assertEqual(f["пов'язані_дії"], [])

    def test_unrelated_engine_edit_changes_provenance_not_observation(self):
        before = self.run_factor()
        self.rule.write_text("МЕЖА_N_ПШЕНИЦЯ = 90\n# Інше правило змінилося\n", encoding="utf-8")
        after = self.run_factor()
        self.assertEqual(before["revision"], after["revision"])
        self.assertNotEqual(before["джерела"][0]["межа"]["код_рушія_sha256"],
                            after["джерела"][0]["межа"]["код_рушія_sha256"])

    def test_knowledge_cutoff_rejects_undated_or_later_source(self):
        self.assertIsNone(self.run_factor(cutoff="2024-12-31"))
        self.nutrition["2024"].pop("записано")
        self.write()
        self.assertIsNone(self.run_factor(cutoff="2025-12-31"))

    def test_missing_provenance_and_wrong_field_are_fail_closed(self):
        self.nutrition["2024"]["джерело"] = ""
        self.write()
        self.assertIsNone(self.run_factor())
        self.nutrition["2024"]["джерело"] = "synthetic-N-2024"
        self.write()
        action, finding = _action([(2021, 80), (2024, 120)])
        finding["область"]["поле_id"] = "other-field"
        record = {"історичний_ряд": {"сезони": [
            {"рік": y, "культура": r["культура"]} for y, r in sorted(self.general.items())]},
            "дії": [action]}
        f = Р6.зібрати(record, [finding], self.root, господарство="farm", поле="field",
                        сезон=2024, виробник_sha256="a" * 64, рушій_path=self.rule)
        self.assertEqual(f["пов'язані_дії"], [])

    def test_duplicate_derived_year_cannot_replace_missing_year(self):
        action, finding = _action([(2021, 80), (2024, 120)])
        record = {"історичний_ряд": {"сезони": [
            {"рік": 2021, "культура": "Пшениця озима"},
            {"рік": 2021, "культура": "Пшениця озима"},
            {"рік": 2024, "культура": "Пшениця озима"}]},
            "дії": [action]}
        self.assertIsNone(Р6.зібрати(record, [finding], self.root,
                                     господарство="farm", поле="field", сезон=2024,
                                     виробник_sha256="a" * 64, рушій_path=self.rule))

    def test_incomplete_context_and_below_limit(self):
        self.assertIsNone(
            Р6.зібрати({}, [], self.root / "absent", господарство="farm",
                       поле="field", сезон=2024, виробник_sha256="a" * 64,
                       рушій_path=self.rule))
        self.nutrition["2024"]["N"] = 89
        self.write()
        f = self.run_factor(with_action=False)
        self.assertEqual(f["значення_поля"]["понад_межу_кг_га"], 0)
        self.assertEqual(f["пов'язані_дії"], [])


if __name__ == "__main__":
    unittest.main()
