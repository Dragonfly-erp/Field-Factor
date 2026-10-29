# -*- coding: utf-8 -*-
"""Агрохімія по зонах (слово Власника 29.10.2026): висновок — по зоні, поле — сума зон за площею.

Кисла зона не розмазується на кращі, кращі не розбавляють кислу; поле з одним зразком — уся площа."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core import ґрунт_зони as ҐЗ  # noqa: E402

РЯДКИ = [
    {"field_id": "F_1", "zone_id": "F_1_Z1", "pH_H2O": 4.8},
    {"field_id": "F_1", "zone_id": "F_1_Z2", "pH_H2O": 6.8},
    {"field_id": "F_1", "zone_id": "F_1_Z3", "pH_H2O": 6.9},
    {"field_id": "F_2", "zone_id": "F_2_Z1", "pH_H2O": 5.0},
]
ЗОНИ = [{"zone_id": "F_1_Z1", "площа_зони_га": 10.0}, {"zone_id": "F_1_Z2", "площа_зони_га": 20.0},
        {"zone_id": "F_1_Z3", "площа_зони_га": 30.0}]


def недобір(проба):
    """Нелінійна крива: недобір лише нижче pH 5,5."""
    return None if проба["pH_H2O"] is None else max(0.0, (5.5 - проба["pH_H2O"]) * 10) ** 2


class ЗониПоля(unittest.TestCase):
    def test_кисла_зона_лише_на_своїй_площі(self):
        з = ҐЗ.проби_зон(РЯДКИ, ЗОНИ, ("pH_H2O",))
        поле = ҐЗ.зважено(з["F_1"], недобір)
        self.assertAlmostEqual(поле, 49.0 * 10 / 60)
        # Середній pH поля (6,6) недобору не дав би зовсім — проблему кислої зони загубило б.
        середнє = sum(в * п["pH_H2O"] for в, п in з["F_1"]) / 60
        self.assertEqual(недобір({"pH_H2O": середнє}), 0.0)

    def test_один_зразок_уся_площа(self):
        з = ҐЗ.проби_зон(РЯДКИ, ЗОНИ, ("pH_H2O",))
        self.assertEqual(з["F_2"], [(1.0, {"pH_H2O": 5.0})])
        self.assertAlmostEqual(ҐЗ.зважено(з["F_2"], недобір), 25.0)

    def test_зона_без_виміру_не_входить(self):
        рядки = РЯДКИ[:2] + [dict(РЯДКИ[2], pH_H2O=None)]
        з = ҐЗ.проби_зон(рядки, ЗОНИ, ("pH_H2O",))
        self.assertAlmostEqual(ҐЗ.зважено(з["F_1"], недобір), 49.0 * 10 / 30)
        self.assertIsNone(ҐЗ.зважено([(1.0, {"pH_H2O": None})], недобір))


if __name__ == "__main__":
    unittest.main()
