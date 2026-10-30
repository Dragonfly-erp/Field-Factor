# -*- coding: utf-8 -*-
"""Зсув відбивної здатності Sentinel-2 L2A (відома вада до 31.10.2026, хендоф 31.10 п. 3.14).

З обробки 04.00 (25.01.2022) до значень L2A додано 1000. Перевіряється: зсув сцени — з її обробки; знімки за датами
віднімають зсув, записаний з каналами, а в давнього файла без нього — за датою знімка; відбивна здатність не від'ємна.
"""
import os
import sys
import unittest
from types import SimpleNamespace

import numpy as np

КОРІНЬ_ПРОДУКТУ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, КОРІНЬ_ПРОДУКТУ)

from app.core import satellite as С  # noqa: E402
from app.core import знімки_дат as ЗД  # noqa: E402


class Зсув(unittest.TestCase):
    def test_зсув_сцени_з_обробки(self):
        self.assertEqual(С.зсув_l2a(SimpleNamespace(properties={"s2:processing_baseline": "04.00"})), 1000.0)
        self.assertEqual(С.зсув_l2a(SimpleNamespace(properties={"s2:processing_baseline": "03.01"})), 0.0)
        self.assertEqual(С.зсув_l2a(SimpleNamespace(properties={})), 0.0)

    def _дані(self, значення, **ще):
        дані = {к: np.full((2, 2), значення, dtype="uint16") for к in ЗД.КАНАЛИ}
        дані.update(ще)
        return дані

    def test_знімки_дат_віднімають_записаний_зсув(self):
        б = ЗД._смуги(self._дані(1500, ЗСУВ=np.array(1000.0)))
        self.assertAlmostEqual(float(б["B04"][0, 0]), 0.05, places=6)

    def test_давній_файл_за_датою(self):
        self.assertAlmostEqual(float(ЗД._смуги(self._дані(1500), "2023-06-01")["B04"][0, 0]), 0.05, places=6)
        self.assertAlmostEqual(float(ЗД._смуги(self._дані(1500), "2021-06-01")["B04"][0, 0]), 0.15, places=6)

    def test_не_відємна(self):
        self.assertEqual(float(ЗД._смуги(self._дані(500, ЗСУВ=np.array(1000.0)))["B04"][0, 0]), 0.0)


if __name__ == "__main__":
    unittest.main()
