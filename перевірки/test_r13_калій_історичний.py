# -*- coding: utf-8 -*-
"""Контролі ЖВ-016 і сезонної застосовності типового сценарію A1.4."""
from pathlib import Path
import json
import os
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.core.аналітика_поля import висновки as В, калій_історичний as К


class КалійЗаСезоном(unittest.TestCase):
    def setUp(self):
        self.zone = {"zone_id": "zone", "sample_id": "sample", "дата_відбору": "2025-09-01",
                     "площа_га": 10, "K": 60, "K_метод": "NH4Ac", "K_одиниця": "мг/кг",
                     "ЄКО": 15, "ЄКО_одиниця": "meq/100g"}
        self.facts = []
        for key in ("K", "ЄКО"):
            unit = self.zone[key + "_одиниця"]
            fact = {"id": key, "revision": В.sha256(key), "тип": "факт",
                    "твердження": {"код": "ґрунт." + key, "придатність": "придатний",
                                   "значення": self.zone[key], "одиниця": unit},
                    "область": {"господарство_id": "farm", "поле_id": "field"},
                    "джерела": [{"зона_id": "zone", "проба_id": "sample", "підполе_sha256": В.sha256(self.zone[key]),
                                 "метод": self.zone.get(key + "_метод"), "одиниця": unit,
                                 "дата_виміру": self.zone["дата_відбору"]}]}
            self.zone["факт_" + key] = В.посилання(fact)
            self.facts.append(fact)
        self.zone["клас"], self.zone["бенд"], _ = В.клас_K(60, 15, "NH4Ac", В.бенди_кабінету())
        self.finding = {"id": "finding", "revision": В.sha256(self.zone), "тип": "інтерпретація",
                        "твердження": {"код": "ґрунт.K_зони"},
                        "область": {"господарство_id": "farm", "поле_id": "field", "сезон": 2026,
                                    "площа_контуру_га": 10}, "зональні": [self.zone]}
        self.season = {"поле": "field", "2026": {"культура": "Пшениця озима", "посів": "2025-10-01",
                       "збирання": "2026-07-25", "урожай_т_га": 4.65}, "живлення": {"2026": {"K": 0.0}}}
        self.season["сезони"] = [{"рік": 2025, "збирання": "2025-07-20", "урожай": 5}]
        self.source = {"шлях": "дані/факти_field.json", "файл_sha256": "a" * 64}

    def evaluate(self, **kwargs):
        return К.оцінити("field", 2026, self.facts, [self.finding], виробник_sha256="c" * 64,
                         факти_сезону=self.season, джерело_сезону=self.source, **kwargs)

    def sample_date(self, day):
        self.zone["дата_відбору"] = day
        for x in self.facts:
            x["джерела"][0]["дата_виміру"] = day

    def test_percent_base_and_money(self):
        result = self.evaluate(ціна_грн_т=5000, джерело_ціни="ціна з параметрів прогону")
        value = result["значення_поля"]
        self.assertEqual(value["історичний_контраст_відс"], [7, 7])
        self.assertAlmostEqual(value["історичний_сценарій_т_га"], 0.35)
        self.assertAlmostEqual(value["історичний_сценарій_грн_га"], 1750)
        self.assertAlmostEqual(value["історичний_сценарій_грн"], 17500)
        self.assertIsNone(result["майбутній_ефект_т_га"])
        self.assertEqual(result["стани_рішень"]["живлення"]["стан"], "релевантно")

    def test_documented_nonzero_vs_unknown_input(self):
        for n in (12, None, -1, True, float("nan"), "0"):
            with self.subTest(n=n):
                self.season["живлення"]["2026"]["K"] = n
                value = self.evaluate()["значення_поля"]
                self.assertIsNone(value["історичний_контраст_відс"])
                self.assertIsNone(value["історичний_сценарій_т_га"])
                self.assertEqual(value["зони"][0]["довідковий_контраст_відс"], 7)
                self.assertEqual(value["альтернатива"]["стан"], "застосовано")

    def test_incomplete_zero_is_unknown(self):
        self.season["живлення"]["2026"]["повнота"] = "частково"
        self.assertIsNone(self.evaluate()["значення_поля"]["історичний_контраст_відс"])

    def test_after_harvest_or_undated(self):
        for day in ("2026-08-12", None, "2026-02-30"):
            self.sample_date(day)
            self.assertIsNone(self.evaluate()["значення_поля"]["історичний_сценарій_т_га"])

    def test_intervening_harvest(self):
        self.sample_date("2022-05-10")
        self.season["сезони"] = [{"рік": 2024, "урожай": 5}]
        self.assertIsNone(self.evaluate()["значення_поля"]["історичний_контраст_відс"])

    def test_dates_in_same_year_and_year_boundary(self):
        for sample, sow, harvest, expected in [
                ("2025-04-01", "2025-10-01", "2025-07-20", "інший завершений урожай"),
                ("2025-04-01", "2025-10-01", "2025-04-01", "порядок подій"),
                ("2025-04-01", "2025-10-01", "2025-10-01", "порядок подій"),
                ("2025-04-01", "2025-10-01", "2025-03-31", None),
                ("2025-04-01", "2025-10-01", "2025-10-02", None),
                ("2025-12-30", "2026-01-02", "2025-12-31", "інший завершений урожай")]:
            with self.subTest(harvest=harvest, sample=sample):
                self.sample_date(sample)
                self.season["2026"]["посів"] = sow
                self.season["сезони"] = [{"рік": 2025, "збирання": harvest}]
                value = self.evaluate(ціна_грн_т=5000, джерело_ціни="контроль")["значення_поля"]
                if expected:
                    self.assertIn(expected, " ".join(value["причини_відмови"]))
                    for key in ("історичний_контраст_відс", "історичний_сценарій_т_га", "історичний_сценарій_грн"):
                        self.assertIsNone(value[key])
                else:
                    self.assertEqual(value["причини_відмови"], [])
                    self.assertAlmostEqual(value["історичний_сценарій_грн"], 17500)

    def test_year_only_incomplete_and_planned(self):
        self.sample_date("2024-12-30")
        for rows, missing in [
                ([{"рік": 2024, "урожай": 4}, {"рік": 2025, "урожай": 3}], "без дати жнив"),
                ([{"рік": 2024, "збирання": "2024-11-01"}], "Історія 2025"),
                ([{"рік": 2024, "збирання": "2024-11-01"}, {"рік": 2025, "урожай": 3, "рід": "план",
                                                              "збирання": "2025-07-20"}], "фактичного календаря"),
                ([{"рік": 2025, "урожай": 3, "збирання": "2025-02-31"}], "фактичного календаря")]:
            with self.subTest(rows=rows):
                self.season["сезони"] = rows
                value = self.evaluate()["значення_поля"]
                self.assertIsNone(value["історичний_контраст_відс"])
                self.assertIn(missing, " ".join(value["причини_відмови"]))
                self.assertEqual(value["альтернатива"]["стан"], "застосовано")

    def test_legacy_year_uses_exact_date_and_updates_revision(self):
        self.sample_date("2025-04-01")
        self.season["сезони"] = [{"рік": 2025, "урожай": 5}]
        unknown = self.evaluate()
        self.assertIsNone(unknown["значення_поля"]["історичний_контраст_відс"])
        self.season["2025"] = {"культура": "Ячмінь", "збирання": "2025-03-31"}
        admitted = self.evaluate()
        self.assertEqual(admitted["значення_поля"]["історичний_контраст_відс"], [7, 7])
        self.season["2025"]["збирання"] = "2025-07-20"
        rejected = self.evaluate()
        self.assertIsNone(rejected["значення_поля"]["історичний_контраст_відс"])
        self.assertNotEqual(admitted["revision"], rejected["revision"])
        source = rejected["джерела"][2]["значення"]["/2025"][0]
        self.assertEqual(source["збирання"], "2025-07-20")

    def test_full_facts_stage_keeps_primary_dates_without_median(self):
        repo = Path(__file__).resolve().parents[1]
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            field = root / "fixture" / "field"
            journal = field / "історія"
            journal.mkdir(parents=True)
            (field / "поле.json").write_text(json.dumps({"назва": "field", "площа_га": 10}), encoding="utf8")
            previous = {"культура": "Ячмінь", "збирання": "2025-07-20", "рід": "факт"}
            history = {"роки": {"2025": previous, "2026": self.season["2026"]}}
            (journal / "загальне.json").write_text(json.dumps(history), encoding="utf8")
            (journal / "живлення.json").write_text(json.dumps({"роки": self.season["живлення"]}), encoding="utf8")
            params = root / "params.json"
            params.write_text(json.dumps({"господарство": "fixture", "рік": 2026, "знімок": str(root),
                                          "культури": ["Ячмінь", "Пшениця озима"]}), encoding="utf8")
            result = root / "out"
            env = dict(os.environ, FF_CORE_APP=str(repo), FF_CORE_PARAMS=str(params), FF_CORE_OUT=str(result))
            subprocess.run([sys.executable, "-B", "-X", "utf8", str(repo / "app/core/аналітика_поля/факти.py"), "--усі"],
                           env=env, check=True, capture_output=True)
            f = result / "дані" / "факти_field.json"
            self.season = json.loads(f.read_text(encoding="utf8"))
            self.source["файл_sha256"] = В.sha_файла(f)
        row = next(r for r in self.season["сезони"] if r["рік"] == "2025")
        self.assertIsNone(row["урожай"])
        self.assertIsNone(row["індекс"])
        self.assertEqual((row["збирання"], row["рід"]), ("2025-07-20", "факт"))
        self.sample_date("2025-04-01")
        value = self.evaluate(ціна_грн_т=5000, джерело_ціни="контроль")["значення_поля"]
        self.assertIn("2025-07-20", " ".join(value["причини_відмови"]))
        self.assertIsNone(value["історичний_сценарій_грн"])

    def test_primary_malformed_date_and_documented_fallow(self):
        repo = Path(__file__).resolve().parents[1]
        self.sample_date("2025-04-01")
        cases = [(["2025-07-20"], "Ячмінь", "непридатний тип", False),
                 ({"date": "2025-07-20"}, "Ячмінь", "непридатний тип", False),
                 (None, "Чорний пар", None, True),
                 (None, "Ячмінь", "не підтверджує час жнив", False)]
        for harvest, crop, reason, admitted in cases:
            with self.subTest(harvest=harvest, crop=crop), TemporaryDirectory() as tmp:
                root = Path(tmp)
                field = root / "fixture" / "field"
                journal = field / "історія"
                journal.mkdir(parents=True)
                (field / "поле.json").write_text(json.dumps({"назва": "field", "площа_га": 10}), encoding="utf8")
                history = {"роки": {"2025": {"культура": crop, "збирання": harvest, "рід": "факт"},
                                    "2026": self.season["2026"]}}
                (journal / "загальне.json").write_text(json.dumps(history), encoding="utf8")
                (journal / "живлення.json").write_text(
                    json.dumps({"роки": self.season["живлення"]}), encoding="utf8")
                params = root / "params.json"
                params.write_text(json.dumps({"господарство": "fixture", "рік": 2026, "знімок": str(root),
                                              "культури": [crop, "Пшениця озима"]}), encoding="utf8")
                result = root / "out"
                env = dict(os.environ, FF_CORE_APP=str(repo), FF_CORE_PARAMS=str(params), FF_CORE_OUT=str(result))
                subprocess.run([sys.executable, "-B", "-X", "utf8", str(repo / "app/core/аналітика_поля/факти.py"),
                                "--усі"], env=env, check=True, capture_output=True)
                facts_file = result / "дані" / "факти_field.json"
                self.season = json.loads(facts_file.read_text(encoding="utf8"))
                self.source["файл_sha256"] = В.sha_файла(facts_file)
                row = next(r for r in self.season["сезони"] if r["рік"] == "2025")
                self.assertEqual(row["збирання"], harvest)
                value = self.evaluate()["значення_поля"]
                self.assertEqual(value["зони"][0]["клас"], "низько")
                self.assertEqual(value["історичний_контраст_відс"] is not None, admitted)
                if reason:
                    self.assertIn(reason, " ".join(value["причини_відмови"]))
                else:
                    self.assertEqual(value["причини_відмови"], [])

    def test_crop_outside_original_trials(self):
        self.season["2026"]["культура"] = "Соняшник"
        result = self.evaluate()["значення_поля"]
        self.assertIsNone(result["історичний_контраст_відс"])
        self.assertEqual(result["зони"][0]["клас"], "низько")

    def test_conflicting_area_does_not_create_field_money(self):
        self.zone["площа_га"] = 9.99
        result = self.evaluate(ціна_грн_т=5000, джерело_ціни="контроль")["значення_поля"]
        self.assertIsNotNone(result["історичний_сценарій_т_га"])
        self.assertIsNone(result["історичний_сценарій_грн"])

    def test_future_or_planned_harvest(self):
        self.finding["час"] = {"оцінка_станом_на": "2026-02-01"}
        self.assertIsNone(self.evaluate()["значення_поля"]["історичний_контраст_відс"])
        self.finding.pop("час")
        self.season["2026"]["рід"] = "план"
        self.assertIsNone(self.evaluate()["значення_поля"]["історичний_контраст_відс"])

    def test_yield_area_and_price_independence(self):
        self.season["2026"]["урожай_т_га"] = None
        self.zone["площа_га"] = None
        value = self.evaluate()["значення_поля"]
        self.assertEqual(value["історичний_контраст_відс"], [7, 7])
        self.assertIsNone(value["історичний_сценарій_грн"])
        self.assertIsNone(value["історичний_сценарій_т_га"])

    def test_real_zero_price_distinct_from_no_price(self):
        self.assertIsNone(self.evaluate()["значення_поля"]["історичний_сценарій_грн"])
        value = self.evaluate(ціна_грн_т=0, джерело_ціни="контроль")["значення_поля"]
        self.assertEqual(value["історичний_сценарій_грн"], 0)

    def test_one_agronomic_change(self):
        self.zone["K"] = self.facts[0]["твердження"]["значення"] = 115
        self.zone["клас"], self.zone["бенд"], _ = В.клас_K(115, 15, "NH4Ac", В.бенди_кабінету())
        result = self.evaluate()
        self.assertEqual(result["стани_рішень"]["живлення"]["стан"], "без_зміни_за_наявними_даними")
        self.assertEqual(result["значення_поля"]["історичний_сценарій_т_га"], 0)

    def test_unrelated_change_does_not_change_revision(self):
        first = self.evaluate()
        self.season["2026"]["гібрид"] = "контроль"
        self.source["файл_sha256"] = "b" * 64
        second = self.evaluate()
        self.assertEqual(first["revision"], second["revision"])
        self.assertEqual(first["значення_поля"], second["значення_поля"])
        self.assertNotEqual(first["джерела"][-1]["файл_sha256"], second["джерела"][-1]["файл_sha256"])

    def test_conflicting_or_incomplete_sample(self):
        self.facts[0]["джерела"][0]["зона_id"] = "інша"
        self.assertEqual(self.evaluate()["стан"], "потрібні_дані")
        self.facts[0]["джерела"][0]["зона_id"] = "zone"
        self.facts[0]["твердження"]["одиниця"] = "г/кг"
        self.assertEqual(self.evaluate()["стан"], "потрібні_дані")

    def test_missing_reference_not_out_of_range(self):
        self.assertIn("не підключено", В.клас_K(60, 15, "NH4Ac", [])[2])
        self.assertIn("нижче", В.клас_K(60, 1, "NH4Ac", В.бенди_кабінету())[2])

    def test_other_field_or_untraced_season(self):
        self.season["поле"] = "інше"
        self.assertIsNone(self.evaluate()["значення_поля"]["історичний_сценарій_т_га"])
        self.finding["область"]["поле_id"] = "інше"
        self.assertIsNone(self.evaluate())


if __name__ == "__main__":
    unittest.main()
