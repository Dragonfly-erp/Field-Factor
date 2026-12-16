# -*- coding: utf-8 -*-
"""Один мозок (аудит 15.12.2026, частина В; слово Власника: «головний — мозок поля; решта заморожується без видалення»).

Перелік — `перевірки/один_мозок.json`, карта — `docs/КАРТА_ОДНОГО_МОЗКУ.md`. Перевіряє:
  1) кожен заморожений модуль несе мітку «# ЗАМОРОЖЕНО» на початку файла;
  2) з робочого шляху (усі модулі `app/core/мозок/` та інструменти Е4) жоден заморожений модуль не досяжний
     статично — граф імпортів ast, разом з імпортами всередині функцій;
  3) імпорт усіх модулів мозку в окремому процесі не завантажує жодного замороженого модуля;
  4) жоден модуль, що несе мітку, не загубився з переліку (мітку не ставлять «тихо»).
Підключення інструментів до мозку — в Е4; тут лише межа.
"""
from __future__ import annotations

import ast
import json
import pathlib
import subprocess
import sys
import unittest

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
ПЕРЕЛІК = json.loads((КОРІНЬ / "перевірки" / "один_мозок.json").read_text(encoding="utf-8"))
МІТКА = "# ЗАМОРОЖЕНО"


def _імʼя(шлях: pathlib.Path) -> str:
    частини = list(шлях.relative_to(КОРІНЬ).with_suffix("").parts)
    if частини[-1] == "__init__":
        частини = частини[:-1]
    return ".".join(частини)


def _модулі() -> dict[str, pathlib.Path]:
    return {_імʼя(п): п for п in (КОРІНЬ / "app").rglob("*.py")}


def _граф(мод: dict[str, pathlib.Path]) -> dict[str, set[str]]:
    def розвʼязати(імʼя):
        while імʼя and імʼя not in мод:
            імʼя = імʼя.rpartition(".")[0]
        return імʼя or None

    ребра = {}
    for м, п in мод.items():
        дерево = ast.parse(п.read_text(encoding="utf-8"))
        пак = м if п.name == "__init__.py" else м.rpartition(".")[0]
        цілі = set()
        for в in ast.walk(дерево):
            if isinstance(в, ast.Import):
                цілі |= {а.name for а in в.names}
            elif isinstance(в, ast.ImportFrom):
                база = в.module or ""
                if в.level:
                    верх = пак.split(".")
                    if в.level > 1:
                        верх = верх[:len(верх) - (в.level - 1)]
                    база = ".".join(верх + ([база] if база else []))
                цілі.add(база)
                цілі |= {база + "." + а.name for а in в.names}
        ребра[м] = {р for р in (розвʼязати(ц) for ц in цілі if ц) if р and р != м}
    return ребра


def _замикання(ребра, корені):
    з, стек = set(), list(корені)
    while стек:
        м = стек.pop()
        if м not in з:
            з.add(м)
            стек.extend(ребра.get(м, ()))
    return з


class ОдинМозок(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.мод = _модулі()
        cls.ребра = _граф(cls.мод)
        cls.заморожені = {_імʼя(КОРІНЬ / ш) for ш in ПЕРЕЛІК["заморожено"]}
        cls.мозок = sorted(м for м in cls.мод if м.startswith("app.core.мозок"))
        cls.інструменти = sorted(_імʼя(КОРІНЬ / ш) for ш in ПЕРЕЛІК["інструменти_Е4"].values())

    def test_мітка_в_кожному_замороженому(self):
        без = [ш for ш in ПЕРЕЛІК["заморожено"]
               if МІТКА not in "\n".join((КОРІНЬ / ш).read_text(encoding="utf-8").splitlines()[:4])]
        self.assertEqual(без, [], "заморожений модуль без мітки на початку файла")

    def test_усі_мічені_в_переліку(self):
        мічені = {м for м, п in self.мод.items()
                  if any(р.startswith(МІТКА) for р in п.read_text(encoding="utf-8").splitlines()[:4])}
        self.assertEqual(sorted(мічені - self.заморожені), [], "мітку поставлено поза переліком один_мозок.json")

    def test_робочий_шлях_не_торкається_замороженого(self):
        self.assertTrue(self.мозок, "модулів мозку не знайдено")
        for ш in ПЕРЕЛІК["інструменти_Е4"].values():
            self.assertTrue((КОРІНЬ / ш).exists(), ш)
        робочий = _замикання(self.ребра, self.мозок + self.інструменти)
        self.assertEqual(sorted(робочий & self.заморожені), [],
                         "з мозку чи інструментів Е4 досяжний заморожений модуль")

    def test_імпорт_мозку_не_вантажить_замороженого(self):
        код = ("import importlib, json, sys\n"
               f"sys.path.insert(0, {str(КОРІНЬ)!r})\n"
               f"for м in {self.мозок!r}:\n"
               "    importlib.import_module(м)\n"
               "print(json.dumps(sorted(sys.modules)))\n")
        р = subprocess.run([sys.executable, "-X", "utf8", "-c", код], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", cwd=КОРІНЬ, timeout=300)
        self.assertEqual(р.returncode, 0, р.stderr[-2000:])
        завантажено = set(json.loads(р.stdout.strip().splitlines()[-1]))
        self.assertEqual(sorted(завантажено & self.заморожені), [], "імпорт мозку завантажив заморожений модуль")


if __name__ == "__main__":
    unittest.main()
