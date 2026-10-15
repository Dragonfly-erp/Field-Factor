# -*- coding: utf-8 -*-
"""Погодний індекс прискорює читання, не змінюючи пропуски й роки."""
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.core.напрями import погода_фази as ПФ  # noqa: E402


class ІндексПогоди(unittest.TestCase):
    ВІКНО = {"from": (7, 1), "to": (7, 3), "crop": ПФ.КУКУРУДЗА,
             "length_days": 3, "placement": "SOURCED_SOWING_WINDOW"}

    def test_пропуск_не_стає_нулем_або_сухим_днем(self):
        ряд = {"дати": ["2000-07-01", "2000-07-02", "2000-07-03",
                        "2001-07-01", "зіпсована дата"],
               "ряди": {ПФ.ОПАДИ: [0, None, 15, 8, 100]}}
        перший = ПФ.фазовий_рік(ряд, self.ВІКНО, 2000)
        self.assertEqual(перший["precipitation_mm"], 15.0)
        self.assertEqual(перший["days_present"], 2)
        self.assertEqual(перший["days_missing"], 1)
        self.assertFalse(перший["is_complete"])
        self.assertEqual(перший["longest_dry_gap_days"], 1)
        другий = ПФ.фазовий_рік(ряд, self.ВІКНО, 2001)
        self.assertEqual(другий["precipitation_mm"], 8.0)
        self.assertEqual(другий["days_present"], 1)

    def test_заміна_дати_того_самого_розміру_змінює_результат(self):
        ряд = {"дати": ["2000-07-01", "2000-07-02", "2000-07-03"],
               "ряди": {ПФ.ОПАДИ: [1, 2, 3]}}
        перший = ПФ.фазовий_рік(ряд, self.ВІКНО, 2000)
        self.assertEqual(перший["precipitation_mm"], 6.0)
        ряд["дати"][1] = "2001-07-02"
        другий = ПФ.фазовий_рік(ряд, self.ВІКНО, 2000)
        self.assertEqual(другий["precipitation_mm"], 4.0)
        self.assertFalse(другий["is_complete"])


if __name__ == "__main__":
    unittest.main()
