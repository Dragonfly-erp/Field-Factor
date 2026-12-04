# -*- coding: utf-8 -*-
"""Вхід Р2 з прийнятих синтетичних записів і звірка з фактичним OR."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.аналітика_поля.р2_адаптер import адаптувати_р2  # noqa: E402


def example(*, raw=15.004, norm=15.0, p=30, sign="невід'ємний", action=True,
            zones=1, second_field=False):
    soil = {"2026": {"zone-a": {"zone_id": "Z1", "sample_id": "S1", "P_Bray": raw,
                                  "P_Bray_норм": norm, "P_method": "Bray",
                                  "_джерело": {"файл": "synthetic-lab", "рядок_файла": 3,
                                               "показники": {"P_Bray": {"одиниця": "мг/кг", "метод": "Bray-1"}}}}}}
    return адаптувати_р2(
        "synthetic-farm", "synthetic-field", ґрунт_роки=soil,
        загальне_роки={"2024": {"культура": "Соя", "урожай_т_га": 2}},
        живлення_роки={"2024": {"P": p}},
        критичні_чинні={"Соя": 20}, винос_чинний={"Соя": 8},
        джерела_sha256={k: "sha-" + k for k in ("ґрунт", "загальне", "живлення", "рушій", "живлення_плану")},
        виробник_sha256="producer-sha", нормалізація_sha256="intake-sha",
        дія={"id": "action-r2", "revision": "rev", "твердження": {"код": "дія.Р2"},
             "область": {"господарство_id": "other" if second_field else "synthetic-farm",
                         "поле_id": "synthetic-field"}, "залежності": {"факти": []}},
        фактичне_правило={"P_Bray_гірша_зона": norm, "культури_книги": ["Соя"],
                          "баланс_P_знак": sign, "дія_створена": action, "зон": zones})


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

    def test_cross_field_and_wrong_normalization_rejected(self):
        self.assertFalse(example(second_field=True)["готове_до_приєднання"])
        self.assertFalse(example(norm=15.01)["готове_до_приєднання"])

    def test_revision_tracks_primary_change(self):
        one, two = example(raw=15.004), example(raw=15.014, norm=15.01)
        def soil_revision(result):
            return next(f["revision"] for f in result["пакет"]["факти"]
                        if f["твердження"]["код"] == "ґрунт.P_Bray")
        self.assertNotEqual(soil_revision(one), soil_revision(two))


if __name__ == "__main__":
    unittest.main()
