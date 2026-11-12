# -*- coding: utf-8 -*-
"""Г07 · невідоме ≠ нуль у «Факторі поля» (DEC-227, ПВ-652; МКК-45, МКК-46; ДАНІ_І_ПРОБЛЕМИ §9).

Очікування — з методики: три стани (невідомо · не розраховано · розраховано нуль). Де значення є — число як було."""
import os
import sys
import unittest

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if КОРІНЬ not in sys.path:
    sys.path.insert(0, КОРІНЬ)

from app.core.напрями import api as A  # noqa: E402
from app.core.причинність import атрибуція as АТ  # noqa: E402


def _елемент(назва, виміряно):
    return {"назва": назва, "га_виміряно": 10.0 if виміряно else 0.0}


class СтанГрошейЖивлення(unittest.TestCase):
    def test_є_дані_розраховано(self):
        о = {"pH": _елемент("pH", True), "P": _елемент("P", True)}
        р = A._стан_грошей_живлення(о, 40.0, 7000)
        self.assertEqual(р["стан"], "розраховано")
        self.assertEqual(р["невідомо_елементи"], [])

    def test_частково_виміряно_сума_з_відомих_перелік_невідомих(self):
        о = {"pH": _елемент("pH", True), "P": _елемент("P", False)}
        р = A._стан_грошей_живлення(о, 40.0, 7000)
        self.assertEqual(р["стан"], "розраховано")
        self.assertEqual(р["невідомо_елементи"], ["P"])

    def test_жоден_елемент_не_виміряно_невідомо_не_нуль(self):
        о = {"pH": _елемент("pH", False), "P": _елемент("P", False)}
        р = A._стан_грошей_живлення(о, 40.0, 7000)
        self.assertEqual(р["стан"], "невідомо")
        self.assertTrue(р["причина"])

    def test_без_урожаю_невідомо(self):
        р = A._стан_грошей_живлення({"pH": _елемент("pH", True)}, None, 7000)
        self.assertEqual((р["стан"], р["причина"]), ("невідомо", "урожаю сезону немає"))

    def test_без_ціни_невідомо(self):
        р = A._стан_грошей_живлення({"pH": _елемент("pH", True)}, 40.0, None)
        self.assertEqual(р["стан"], "невідомо")


class НедобірУКонверті(unittest.TestCase):
    """Стан конверта: відсутній недобір ≠ нульовий."""

    @staticmethod
    def _запис(недобір):
        return {"physical_shortfall": {"central_t_ha": недобір}, "cause_assessments": [],
                "canonical_field_id": "ПОЛЕ-ТЕСТ", "crop": "пшениця", "season": "2025"}

    def _розклад(self, недобір):
        return АТ.атрибуція_цілі(self._запис(недобір), None, None, [], None)

    def test_недобору_немає_невідомо(self):
        р = self._розклад(None)
        self.assertEqual(р["стан"], "невідомо")
        self.assertEqual(р["envelope_state"], "UNKNOWN_ENVELOPE")
        self.assertTrue(р["стан_причина"])

    def test_нульовий_недобір_розраховано_нуль(self):
        р = self._розклад(0.0)
        self.assertEqual(р["стан"], "розраховано")
        self.assertEqual(р["envelope_state"], "ZERO_ENVELOPE")
        self.assertIsNone(р["стан_причина"])

    def test_є_недобір_число_як_було(self):
        р = self._розклад(1.2)
        self.assertEqual(р["стан"], "розраховано")
        self.assertEqual(р["envelope_state"], "ENVELOPE_PRESENT")
        self.assertEqual(р["physical_shortfall_t_ha"], 1.2)


if __name__ == "__main__":
    unittest.main()
