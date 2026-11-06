# -*- coding: utf-8 -*-
"""DEC-141: озимі плану вважаються посіяними лише за фактом сівби в історії поля.

1. Сервер (`планування_атлас.факт_сівби_плану`): культура з сортом, датою чи нормою сезону плану — «посіяно»; лише
   назва культури (план, без факту) — «заплановано»; історію не прочитано — «невідомо».
2. Екран: культуру закріплює лише факт; давня ручна позначка `осінь` у стані плану нічого не закріплює.
"""
import json
import os
import re
import subprocess
import sys
import unittest
from unittest import mock

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, КОРІНЬ)

from app.core import планування_атлас as ПА, сівба_плану as СП  # noqa: E402


class Сервер(unittest.TestCase):
    def факт(self, практика):
        with mock.patch.object(СП, "практика_поля", return_value=практика):
            return ПА.факт_сівби_плану("тека", 2027)

    def test_факт_сівби_посіяно(self):
        р = self.факт({"2027": {"культура": "Пшениця озима", "гібрид": "Сорт 1", "посів": "2026-09-25", "норма": None}})
        self.assertEqual((р["стан"], р["культура"], р["сорт"], р["дата"]), ("посіяно", "Пшениця озима", "Сорт 1", "2026-09-25"))

    def test_без_факту_заплановано(self):
        self.assertEqual(self.факт({"2027": {"культура": "Пшениця озима", "гібрид": None, "посів": None, "норма": None}}),
                         {"стан": "заплановано"})
        self.assertEqual(self.факт({"2026": {"культура": "Ріпак озимий", "гібрид": "Г", "посів": "2025-08-20"}}),
                         {"стан": "заплановано"})

    def test_історію_не_прочитано_невідомо(self):
        with mock.patch.object(СП, "практика_поля", side_effect=OSError("немає доступу")):
            р = ПА.факт_сівби_плану("тека", 2027)
        self.assertEqual(р["стан"], "невідомо")


class Екран(unittest.TestCase):
    def test_закріплює_лише_факт(self):
        js = open(os.path.join(КОРІНЬ, "app", "web", "планування-атлас.js"), encoding="utf-8").read()
        частини = []
        for імʼя in ("_сівба_поля", "_осінь", "_закріплена"):
            м = re.search(r"function %s\(fi\)\{.*?\n" % імʼя, js)
            self.assertTrue(м, імʼя)
            частини.append(м.group(0))
        поля = [{"ключ": "п1", "культури": {"Пшениця озима": {}}, "сівба_плану": {"стан": "посіяно", "культура": "Пшениця озима"}},
                {"ключ": "п2", "культури": {"Пшениця озима": {}}, "сівба_плану": {"стан": "заплановано"}},
                {"ключ": "п3", "культури": {"Пшениця озима": {}}}]
        код = ("const F=%s;const S={осінь:{п2:'Пшениця озима',п3:'Пшениця озима'}};" % json.dumps(поля, ensure_ascii=False)
               + "".join(частини) + "console.log(JSON.stringify([0,1,2].map(_закріплена).concat([_сівба_поля(2).стан])))")
        try:
            в = subprocess.run(["node", "-e", код], capture_output=True, text=True, encoding="utf-8", timeout=60)
        except FileNotFoundError:
            self.skipTest("node не знайдено")
        self.assertEqual(в.returncode, 0, в.stderr)
        self.assertEqual(json.loads(в.stdout), ["Пшениця озима", None, None, "невідомо"])


if __name__ == "__main__":
    unittest.main()
