# -*- coding: utf-8 -*-
"""Прийняття еталона за постійним правилом Власника DEC-058.

Підписаний перерахунок записує прийняття знімка на актуальних даних.
Прийняття діє, лише поки файли еталона, стани джерел і код розрахунку
рівно ті, на яких його записано; приватний носій без версійованого
правила нічого не відкриває.
"""
import hashlib
import os
import sys
import tempfile
import types
import unittest

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if КОРІНЬ not in sys.path:
    sys.path.insert(0, КОРІНЬ)

from app.core.атоми import перерахунок as ПР  # noqa: E402
from app.core.рушій import напрями_екрана_03 as Н  # noqa: E402


def sha(шлях):
    with open(шлях, "rb") as ф:
        return hashlib.sha256(ф.read()).hexdigest()


class ПостійнеПрийняття(unittest.TestCase):
    def setUp(self):
        self.тека = tempfile.mkdtemp(prefix="ff-dec058-")
        self.y4 = os.path.join(self.тека, "еталон.json")
        self.комп = os.path.join(self.тека, "профілі.json")
        for шлях, текст in ((self.y4, "{\"a\": 1}"), (self.комп, "{\"b\": 2}")):
            with open(шлях, "w", encoding="utf-8") as ф:
                ф.write(текст)
        self.контекст = types.SimpleNamespace(
            знімок="еталон-тест", стан_джерел={"operations": {"sha256": "aa"}, "soil_zones": {"sha256": "bb"}})
        self.запис = {
            "accepted_snapshot_id": "еталон-тест", "farm_id": "Тестове",
            "accepted_decision": Н.правило_постійного_прийняття(),
            "accepted_calculation_code_sha256": ПР.відпечаток_коду(),
            "accepted_reference_artifact_sha256": sha(self.y4),
            "accepted_comparator_profiles_sha256": sha(self.комп),
            "source_state_sha256": {"operations": "aa", "soil_zones": "bb"}}

    def перевірити(self, **зміни):
        return Н.перевірити_постійне_прийняття(
            зміни.pop("farm", "Тестове"), self.контекст, self.y4, self.комп,
            dict(self.запис, **зміни))["original_y4_reference_verified"]

    def test_правило_версійоване(self):
        self.assertEqual(Н.правило_постійного_прийняття(), "DEC-058-SIGNED-RECALCULATION")

    def test_усе_збігається_прийнято(self):
        self.assertTrue(self.перевірити())

    def test_інше_рішення_чи_господарство_не_прийнято(self):
        self.assertFalse(self.перевірити(accepted_decision="OWNER-Y4-ACCEPTANCE-2026-10-14"))
        self.assertFalse(self.перевірити(farm="Інше"))

    def test_інший_знімок_не_прийнято(self):
        self.assertFalse(self.перевірити(accepted_snapshot_id="еталон-інший"))

    def test_змінений_файл_еталона_не_прийнято(self):
        with open(self.y4, "w", encoding="utf-8") as ф:
            ф.write("{\"a\": 2}")
        self.assertFalse(self.перевірити())

    def test_змінене_джерело_не_прийнято(self):
        self.контекст.стан_джерел["operations"] = {"sha256": "zz"}
        self.assertFalse(self.перевірити())

    def test_новий_код_розрахунку_потребує_перерахунку(self):
        self.assertFalse(self.перевірити(accepted_calculation_code_sha256="0" * 64))


if __name__ == "__main__":
    unittest.main(verbosity=2)
