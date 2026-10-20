# -*- coding: utf-8 -*-
"""Корінь бази розрахунків господарства (план робочого фактора, B1).

Спільна тека `_АІК_база` — база лише того господарства, чиї поля в ній;
друге господарство не отримує даних пілота; власна база господарства має
перевагу над спільною.
"""

import json
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core import база_господарства as БГ  # noqa: E402


def реєстр(тека, поля):
    os.makedirs(тека, exist_ok=True)
    with open(os.path.join(тека, "fields_all.json"), "w", encoding="utf-8") as ф:
        json.dump([{"field_id": п} for п in поля], ф)


class КоріньБази(unittest.TestCase):
    def setUp(self):
        self.к = tempfile.mkdtemp(prefix="ff_база_")
        for господарство, поля in (("Пілот", ["P_1", "P_2", "P_3"]), ("Друге", ["D_1"])):
            for п in поля:
                os.makedirs(os.path.join(self.к, господарство, п))
        реєстр(os.path.join(self.к, "_АІК_база", "проміжне"), ["P_1", "P_2", "P_3"])

    def tearDown(self):
        shutil.rmtree(self.к, ignore_errors=True)

    def test_спільна_база_належить_пілоту(self):
        self.assertTrue(БГ.спільна_належить(self.к, "Пілот"))
        self.assertEqual(БГ.корінь_бази(self.к, "Пілот"), self.к)
        self.assertEqual(БГ.опис(self.к, "Пілот")["state"], "LEGACY_SHARED_BASE_OF_THIS_FARM")

    def test_друге_господарство_не_бачить_пілота(self):
        self.assertFalse(БГ.спільна_належить(self.к, "Друге"))
        self.assertEqual(БГ.корінь_бази(self.к, "Друге"), os.path.join(self.к, "Друге"))
        self.assertFalse(os.path.exists(БГ.тека_бази(self.к, "Друге")))
        self.assertEqual(БГ.опис(self.к, "Друге")["state"], "NO_BASE_FOR_THIS_FARM")

    def test_власна_база_має_перевагу(self):
        реєстр(os.path.join(self.к, "Пілот", "_АІК_база", "проміжне"), ["P_1"])
        self.assertEqual(БГ.корінь_бази(self.к, "Пілот"), os.path.join(self.к, "Пілот"))
        реєстр(os.path.join(self.к, "Друге", "_АІК_база", "проміжне"), ["D_1"])
        self.assertEqual(БГ.корінь_бази(self.к, "Друге"), os.path.join(self.к, "Друге"))

    def test_без_господарства_спільний_корінь(self):
        self.assertEqual(БГ.корінь_бази(self.к, None), self.к)


if __name__ == "__main__":
    unittest.main()
