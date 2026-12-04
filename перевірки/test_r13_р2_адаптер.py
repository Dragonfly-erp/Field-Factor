# -*- coding: utf-8 -*-
"""Вхід Р2 з прийнятих синтетичних записів і звірка з фактичним OR."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.аналітика_поля.р2_адаптер import адаптувати_р2  # noqa: E402


def example(*, raw=15.004, norm=15.0, p=30, sign="невід'ємний", action=True,
            zones=1, second_field=False, upper=False, max_p=10, book_critical=20,
            file_sha_suffix="", low_p=None, winner_p=10, history_status=None,
            sample_key="zone-a"):
    soil = {"2026": {sample_key: {"zone_id": "Z1", "sample_id": "S1", "P_Bray": raw,
                                  "P_Bray_норм": norm, "P_method": "Bray",
                                  "_джерело": {"файл": "synthetic-lab", "рядок_файла": 3,
                                               "показники": {"P_Bray": {"одиниця": "мг/кг", "метод": "Bray-1"}}}}}}
    general = {"2024": {"культура": "Соя", "урожай_т_га": 2, "статус": history_status}}
    nutrition = {"2024": {"P": p}}
    if upper:
        general.update({"2022": {"культура": "Соя", "урожай_т_га": 2},
                        "2023": {"культура": "Соя", "урожай_т_га": 2}})
        nutrition.update({"2022": {"P": 0}, "2023": {"P": 0}})
    return адаптувати_р2(
        "synthetic-farm", "synthetic-field", ґрунт_роки=soil,
        загальне_роки=general,
        живлення_роки=nutrition,
        критичні_чинні={"Соя": 20}, винос_чинний={"Соя": 8},
        джерела_sha256={k: "sha-" + k + file_sha_suffix for k in ("ґрунт", "загальне", "живлення", "рушій", "живлення_плану", "книга_p_tbl")},
        виробник_sha256="producer-sha", нормалізація_sha256="intake-sha",
        дія={"id": "action-r2", "revision": "rev", "твердження": {"код": "дія.Р2"},
             "область": {"господарство_id": "other" if second_field else "synthetic-farm",
                         "поле_id": "synthetic-field"}, "залежності": {"факти": []}},
        фактичне_правило={"P_Bray_гірша_зона": norm, "культури_книги": ["Соя"],
                          "баланс_P_знак": sign, "дія_створена": action, "зон": zones,
                          "поля_господарства": (["synthetic-field", "other-field"] + (["low-field"] if low_p is not None else [])) if upper else [],
                          "макс_P_невідомі_роки": {"2024": max_p} if upper else {}},
        практика_господарства={
            "synthetic-field": {"поле_sha256": "field-1" + file_sha_suffix, "загальне_sha256": "gen-1" + file_sha_suffix, "живлення_sha256": "nut-1" + file_sha_suffix,
                                "загальне_роки": general, "живлення_роки": nutrition},
            "other-field": {"поле_sha256": "field-2" + file_sha_suffix, "загальне_sha256": "gen-2" + file_sha_suffix, "живлення_sha256": "nut-2" + file_sha_suffix,
                            "загальне_роки": {"2024": {"культура": "Соя"}}, "живлення_роки": {"2024": {"P": winner_p}}},
            **({"low-field": {"поле_sha256": "field-3" + file_sha_suffix,
                              "загальне_sha256": "gen-3" + file_sha_suffix,
                              "живлення_sha256": "nut-3" + file_sha_suffix,
                              "загальне_роки": {"2024": {"культура": "Соя"}},
                              "живлення_роки": {"2024": {"P": low_p}}}} if low_p is not None else {}),
        } if upper else None,
        книга_p_tbl={"адреса": "Довідник_азот_мікро!AA3:AE21", "рядки": [["soy", 0, book_critical, 0, 0]]},
        ключі_книги={"Соя": "soy"})


class Р2АдаптерTest(unittest.TestCase):
    def test_exact_raw_bray_round_and_or(self):
        result = example()
        self.assertTrue(result["готове_до_приєднання"])
        self.assertEqual(result["розклад"]["спрацювали"], ["Bray_нижче_критичного"])
        fact = next(f for f in result["пакет"]["факти"] if f["твердження"]["код"] == "ґрунт.P_Bray")
        self.assertEqual(fact["твердження"]["значення"], 15.004)
        self.assertEqual(fact["твердження"]["нормалізація"]["значення_для_Р2"], 15.0)
        self.assertEqual(fact["джерела"][0]["первинний_протокол"]["рядок_файла"], 3)
        self.assertIsNone(result["норма"])
        self.assertIsNone(result["майбутній_ефект"])

    def test_rule_input_mismatch_stays_open(self):
        result = example(zones=2)
        self.assertFalse(result["готове_до_приєднання"])
        self.assertIn("набір зон", result["розклад"]["чого_бракує"])

    def test_unknown_p_is_not_zero(self):
        result = example(p=None, sign="невідомий")
        self.assertIsNone(result["розклад"]["гілки"][1]["спрацювала"])
        self.assertFalse(result["готове_до_приєднання"])

    def test_unknown_p_with_versioned_farm_upper_bound(self):
        result = example(p=None, sign="від'ємний", upper=True)
        self.assertTrue(result["готове_до_приєднання"])
        self.assertEqual(result["розклад"]["спрацювали"], ["Bray_нижче_критичного", "баланс_P_відємний"])
        upper = next(f for f in result["пакет"]["факти"] if f["твердження"]["код"] == "метод.P2O5_макс_практики")
        self.assertEqual(upper["твердження"]["походження"], "умовна_верхня_межа")
        self.assertEqual(upper["твердження"]["значення"], 10)
        self.assertEqual(result["розклад"]["гілки"][1]["верхня_межа_невідомого_кг_P2O5_га"], 10)

    def test_upper_bound_must_match_runtime_max_and_complete_field_selection(self):
        self.assertFalse(example(p=None, sign="від'ємний", upper=True, max_p=11)["готове_до_приєднання"])

    def test_critical_level_must_match_source_book(self):
        result = example()
        level = next(f for f in result["пакет"]["факти"] if f["твердження"]["код"] == "метод.P_Bray_критичний")
        self.assertEqual(level["джерела"][0]["первинний_метод"]["рядок_або_json_path"], "$.таблиці.p_tbl.рядки[0][2]")
        self.assertEqual(level["джерела"][0]["первинний_метод"]["первинний_протокол"]["комірка"], "Довідник_азот_мікро!AC3")
        self.assertFalse(example(book_critical=21)["готове_до_приєднання"])

    def test_cross_field_and_wrong_normalization_rejected(self):
        self.assertFalse(example(second_field=True)["готове_до_приєднання"])
        self.assertFalse(example(norm=15.01)["готове_до_приєднання"])

    def test_revision_tracks_primary_change(self):
        one, two = example(raw=15.004), example(raw=15.014, norm=15.01)
        def soil_revision(result):
            return next(f["revision"] for f in result["пакет"]["факти"]
                        if f["твердження"]["код"] == "ґрунт.P_Bray")
        self.assertNotEqual(soil_revision(one), soil_revision(two))

    def test_unrelated_file_edit_does_not_reset_precise_fact_revision(self):
        one = example(p=None, sign="від'ємний", upper=True)
        two = example(p=None, sign="від'ємний", upper=True, file_sha_suffix="-unrelated-edit")
        for code in ("ґрунт.P_Bray", "історія.урожай", "метод.P2O5_макс_практики"):
            revision = lambda result: next(f["revision"] for f in result["пакет"]["факти"]
                                           if f["твердження"]["код"] == code)
            self.assertEqual(revision(one), revision(two), code)

    def test_nonmaximum_practice_edit_keeps_upper_revision_but_maximum_changes_it(self):
        one = example(p=None, sign="від'ємний", upper=True, low_p=5)
        two = example(p=None, sign="від'ємний", upper=True, low_p=6,
                      file_sha_suffix="-edited-other-row")
        three = example(p=None, sign="від'ємний", upper=True, low_p=5,
                        winner_p=12, max_p=12)
        def upper_revision(result):
            return next(f["revision"] for f in result["пакет"]["факти"]
                        if f["твердження"]["код"] == "метод.P2O5_макс_практики")
        self.assertEqual(upper_revision(one), upper_revision(two))
        self.assertNotEqual(upper_revision(one), upper_revision(three))

    def test_history_provenance_change_updates_fact_revision(self):
        one, two = example(history_status="прийнято"), example(history_status="потребує_звірки")
        def yield_revision(result):
            return next(f["revision"] for f in result["пакет"]["факти"]
                        if f["твердження"]["код"] == "історія.урожай")
        self.assertNotEqual(yield_revision(one), yield_revision(two))

    def test_primary_pointer_escapes_realistic_sample_key(self):
        result = example(sample_key="57314 · зона 1/a~b")
        soil = next(f for f in result["пакет"]["факти"] if f["твердження"]["код"] == "ґрунт.P_Bray")
        self.assertEqual(soil["джерела"][0]["рядок_або_json_path"], "/роки/2026/57314 · зона 1~1a~0b/P_Bray")


if __name__ == "__main__":
    unittest.main()
