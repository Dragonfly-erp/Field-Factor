# -*- coding: utf-8 -*-
"""Синтетичні перевірки спостережного фактора Р10; даних господарств тут немає."""
import importlib.util
import pathlib
import tempfile
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "р10_історія", ROOT / "app" / "core" / "аналітика_поля" / "р10_історія.py")
MOD = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MOD)


def sample(years=(2020, 2022), action=True):
    seasons = [{"рік": year, "культура": "Соя", "урожай": 3.0, "індекс": 1.0} for year in years]
    source = {"шлях": "дані/факти_TEST.json", "файл_sha256": "a" * 64}
    lookup = {"шлях": "довідники_ротації/інтервали_повернення.csv", "файл_sha256": "b" * 64}
    record = {"історичний_ряд": {"сезони": seasons, "джерело": source["шлях"] + "#сезони",
                                  "файл_sha256": source["файл_sha256"]}, "дії": []}
    findings = []
    if action:
        basis = f"соя у {', '.join(map(str, years))} (найменший інтервал {years[1] - years[0]}); на полі: медіани"
        record["дії"] = [{"правило": "Р10", "що": "Соя — не частіше ніж раз на 4 роки",
                            "підстава": basis, "finding_id": "action.10", "revision": "c" * 64}]
        findings = [{"id": "action.10", "revision": "c" * 64,
                     "твердження": {"код": "дія.Р10", "людською": "Соя — не частіше ніж раз на 4 роки"},
                     "область": {"господарство_id": "TEST", "поле_id": "TEST_FIELD"},
                     "подання": {"запис": {"інсайт": "Соя повертається частіше за таблицю ротації",
                                              "підстава": basis}},
                     "залежності": {"правила": [{"правило_id": "Р10"}], "факти": []}}]
    rows = [{"crop": "Соя", "minReturnYears": "4"}]
    primary = {str(year): {"культура": "Соя", "статус": "WORKING",
                           "джерело": f"synthetic-source-{year}"} for year in years}
    primary_source = {"шлях": "знімок/TEST/TEST_FIELD/історія/загальне.json",
                      "файл_sha256": "f" * 64}
    return record, findings, {"сезони": seasons}, source, rows, lookup, primary, primary_source


def run(sample_data):
    return MOD.зібрати(*sample_data[:6], господарство="TEST", поле="TEST_FIELD",
                       виробник_sha256="d" * 64, первинні_роки=sample_data[6],
                       джерело_первинне=sample_data[7])


class RotationHistoryTest(unittest.TestCase):
    def test_broken_primary_block_is_an_empty_unconfirmed_source(self):
        with tempfile.TemporaryDirectory(prefix="ff-r10-primary-") as tmp:
            path = pathlib.Path(tmp) / "загальне.json"
            self.assertEqual(MOD.прочитати_первинні_роки(path), {})
            path.write_bytes(b"\xff\xfeinvalid")
            self.assertEqual(MOD.прочитати_первинні_роки(path), {})
            path.write_text("[]", encoding="utf-8")
            self.assertEqual(MOD.прочитати_первинні_роки(path), {})
            path.write_text('{"роки":{"2020":{"культура":"Соя"}}}', encoding="utf-8")
            self.assertIn("2020", MOD.прочитати_первинні_роки(path))

    def test_observed_interval_and_partial_action(self):
        factors = run(sample())
        self.assertEqual(len(factors), 1)
        factor = factors[0]
        self.assertEqual(factor["значення_поля"]["найменший_інтервал_років"], 2)
        self.assertEqual(factor["значення_поля"]["стан_щодо_орієнтира"], "коротший")
        self.assertEqual(factor["пов'язані_дії"], ["action.10"])
        self.assertIn("частковий", factor["тип_звязку"])
        for key in ("історичний_вплив_т_га", "історичний_вплив_грн",
                    "майбутній_ефект_т_га", "майбутній_ефект_грн"):
            self.assertIsNone(factor[key])

    def test_addressed_partial_action_names_remaining_cohort_gap(self):
        data = sample()
        original_revision = run(data)[0]["revision"]
        finding = data[1][0]
        finding["залежності"]["факти"] = ["a@1", "b@2", "c@3"]
        finding["залежності"]["розкладено_на_факти"] = "частково: первинні роки і рядок Р10"
        finding["предметний_розклад"] = {"джерела": ["a", "b", "c"],
                                         "джерела_id_revision": ["a@1", "b@2", "c@3"]}
        data[1].extend({"id": id_, "revision": rev, "тип": "факт",
                        "область": {"господарство_id": "TEST", "поле_id": "TEST_FIELD"}}
                       for id_, rev in (("a", "1"), ("b", "2"), ("c", "3")))
        factor = run(data)[0]
        self.assertIn("адресно пов'язані", factor["тип_звязку"])
        self.assertIn("когортних фактів Р5", factor["тип_звязку"])
        self.assertNotEqual(factor["revision"], original_revision)

    def test_full_action_requires_exact_year_row_and_cohort_refs(self):
        data = sample()
        finding = data[1][0]
        rows = [("y2020", "історія.культура_року", 2020, "Соя"),
                ("y2022", "історія.культура_року", 2022, "Соя"),
                ("table", "довідник.Р10.інтервал", None, 4),
                ("i2020", "історія.індекс_когорти", 2020, 1.0),
                ("i2022", "історія.індекс_когорти", 2022, 1.0)]
        refs = [f"{id_}@r1" for id_, _, _, _ in rows]
        finding["залежності"].update({"факти": refs, "розкладено_на_факти": "так"})
        finding["предметний_розклад"] = {"джерела_id_revision": refs}
        data[1].extend({"id": id_, "revision": "r1", "тип": "факт",
                        "твердження": {"код": code, "значення": value},
                        "область": {"господарство_id": "TEST", "поле_id": "TEST_FIELD",
                                    "сезон": year}}
                       for id_, code, year, value in rows)
        full = run(data)[0]
        self.assertIn("повний", full["тип_звязку"])
        data[1][-1]["revision"] = "r2"
        stale = run(data)[0]
        self.assertNotIn("повний", stale["тип_звязку"])
        self.assertNotEqual(full["revision"], stale["revision"])

    def test_stale_primary_revision_does_not_count_as_addressed(self):
        data = sample()
        finding = data[1][0]
        finding["залежності"]["факти"] = ["a@old"]
        finding["залежності"]["розкладено_на_факти"] = "частково: первинні роки і рядок Р10"
        finding["предметний_розклад"] = {"джерела": ["a"],
                                         "джерела_id_revision": ["a@old"]}
        data[1].append({"id": "a", "revision": "new", "тип": "факт",
                        "область": {"господарство_id": "TEST", "поле_id": "TEST_FIELD"}})
        self.assertNotIn("адресно пов'язані", run(data)[0]["тип_звязку"])

    def test_no_action_when_not_shorter(self):
        factors = run(sample(years=(2020, 2024)))
        self.assertEqual(factors[0]["значення_поля"]["стан_щодо_орієнтира"], "не_коротший")
        self.assertEqual(factors[0]["пов'язані_дії"], [])

    def test_revision_mismatch_does_not_link(self):
        data = sample()
        data[1][0]["revision"] = "e" * 64
        self.assertEqual(run(data)[0]["пов'язані_дії"], [])

    def test_rank_only_action_revision_keeps_factor_revision_and_updates_provenance(self):
        data = sample()
        before = run(data)[0]
        new_revision = "e" * 64
        data[0]["дії"][0]["revision"] = new_revision
        data[1][0]["revision"] = new_revision
        after = run(data)[0]
        self.assertEqual(after["revision"], before["revision"])
        self.assertEqual(after["пов'язані_дії"], before["пов'язані_дії"])
        self.assertNotEqual(after["джерела"][0]["пов'язані_дії"],
                            before["джерела"][0]["пов'язані_дії"])
        self.assertEqual(after["джерела"][0]["пов'язані_дії"],
                         ["action.10@" + new_revision])

    def test_wrong_crop_text_does_not_link(self):
        data = sample()
        data[0]["дії"][0]["що"] = "Пшениця — не частіше ніж раз на 4 роки"
        self.assertEqual(run(data)[0]["пов'язані_дії"], [])

    def test_stale_action_after_changed_year_does_not_link(self):
        data = sample()
        data[2]["сезони"][1]["рік"] = 2021  # accepted row shares the same list
        data[6]["2021"] = data[6].pop("2022")
        factor = run(data)[0]
        self.assertEqual(factor["значення_поля"]["найменший_інтервал_років"], 1)
        self.assertEqual(factor["пов'язані_дії"], [])

    def test_missing_primary_keeps_observation_but_unlinks_action(self):
        data = sample()
        data[6].clear()
        factor = run(data)[0]
        self.assertEqual(factor["значення_поля"]["найменший_інтервал_років"], 2)
        self.assertEqual(factor["пов'язані_дії"], [])
        self.assertIn("не підключено", factor["тип_звязку"])

    def test_relevant_primary_status_or_source_changes_revision(self):
        base = run(sample())[0]["revision"]
        data = sample()
        data[6]["2020"]["статус"] = "VERIFIED"
        self.assertNotEqual(run(data)[0]["revision"], base)
        data = sample()
        data[6]["2020"]["джерело"] = "corrected-source"
        self.assertNotEqual(run(data)[0]["revision"], base)

    def test_unrelated_primary_record_key_does_not_change_revision(self):
        data = sample()
        extra = {"рік": 2021, "культура": "Пшениця озима", "урожай": 4.0}
        data[2]["сезони"].insert(1, extra)
        data[6]["2021"] = {"культура": "Пшениця озима", "статус": "WORKING",
                            "джерело": "synthetic-source-2021", "нотатка": "old"}
        base = run(data)[0]["revision"]
        data[6]["2021"]["нотатка"] = "new"
        data[7]["файл_sha256"] = "e" * 64
        self.assertEqual(run(data)[0]["revision"], base)

    def test_changed_year_updates_factor_but_changed_yield_does_not(self):
        base = run(sample())[0]["revision"]
        changed_year = sample(years=(2020, 2021))
        self.assertNotEqual(run(changed_year)[0]["revision"], base)
        changed_yield = sample()
        changed_yield[2]["сезони"][0]["урожай"] = 9.0
        self.assertEqual(run(changed_yield)[0]["revision"], base)

    def test_accepted_row_mismatch_fails_closed(self):
        data = sample()
        data[0]["історичний_ряд"]["файл_sha256"] = "f" * 64
        self.assertEqual(run(data), [])

    def test_unknown_reference_row_still_observes_interval(self):
        data = sample(action=False)
        data[4].clear()
        factor = run(data)[0]
        self.assertEqual(factor["значення_поля"]["найменший_інтервал_років"], 2)
        self.assertEqual(factor["значення_поля"]["стан_щодо_орієнтира"], "бракує_рядка_довідника")
        self.assertEqual(factor["пов'язані_дії"], [])


if __name__ == "__main__":
    unittest.main()
