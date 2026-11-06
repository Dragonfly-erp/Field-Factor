# -*- coding: utf-8 -*-
"""Кабінет не переписується щоразу (06.11, А-2): `прочитати` дописує ліцензії джерел у відповідь, але не в
`ПРАВИЛА`; інакше кожен запуск програми двічі переписував кабінет — і відбиток даних Планування застарівав."""
import copy
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core import кабінет as К  # noqa: E402


def _з_ліцензією(правила):
    return any(isinstance(д, dict) and "ліцензія" in д for п in правила for д in (п.get("джерела") or []))


class КабінетБезПерезапису(unittest.TestCase):
    def setUp(self):
        self.тека = tempfile.mkdtemp(prefix="кабінет_")
        os.makedirs(os.path.join(self.тека, "Г1"))
        self.шлях = os.path.join(self.тека, "Г1", "кабінет.json")
        self.зразок = copy.deepcopy(К.ПРАВИЛА)

    def tearDown(self):
        К.ПРАВИЛА = type(К.ПРАВИЛА)(self.зразок)
        for ф in os.listdir(os.path.join(self.тека, "Г1")):
            os.remove(os.path.join(self.тека, "Г1", ф))
        os.rmdir(os.path.join(self.тека, "Г1"))
        os.rmdir(self.тека)

    def test_правила_не_забруднюються_ліцензіями(self):
        # Кабінет зі старими словами джерел — `прочитати` оновлює слова з `ПРАВИЛА`.
        старий = {"господарство": "Г1", "правила": copy.deepcopy(К.ПРАВИЛА)}
        for п in старий["правила"]:
            if п.get("джерела"):
                п["джерела"] = [dict(д, що="старе") if isinstance(д, dict) else д for д in п["джерела"]]
        with open(self.шлях, "w", encoding="utf-8") as ф:
            json.dump(старий, ф, ensure_ascii=False)
        відповідь = К.прочитати(self.тека, "Г1")
        self.assertTrue(_з_ліцензією(відповідь["правила"]), "відповідь несе ліцензії джерел")
        self.assertFalse(_з_ліцензією(К.ПРАВИЛА), "ліцензії відповіді не потрапляють у ПРАВИЛА")

    def test_другий_і_третій_виклик_не_переписують(self):
        К.прочитати(self.тека, "Г1")  # створює кабінет
        for _ in range(3):
            мітка = os.stat(self.шлях).st_mtime_ns
            with open(self.шлях, encoding="utf-8") as ф:
                вміст = ф.read()
            К.прочитати(self.тека, "Г1")
            with open(self.шлях, encoding="utf-8") as ф:
                self.assertEqual(ф.read(), вміст)
            self.assertEqual(os.stat(self.шлях).st_mtime_ns, мітка, "кабінет переписано без зміни правил")


if __name__ == "__main__":
    unittest.main()
