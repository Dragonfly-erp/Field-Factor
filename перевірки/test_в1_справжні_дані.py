# -*- coding: utf-8 -*-
"""В1 на справжніх даних (рецензія програми 23.11, «Тести»): виправлення перевіряються не лише на синтетиці.

Лише читання приватних даних (`FF_PRIVATE_ROOT`, його задає загальний запуск); без них — NOT RUN з причиною, не PASS.
Назв господарств і кодів полів тест не містить: господарство шукається за наявністю бази витрат."""
import json
import os
import sys
import unittest

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, КОРІНЬ)

from app.core import загальні_витрати as ЗВ  # noqa: E402

ПРИВАТНЕ = os.environ.get("FF_PRIVATE_ROOT") or os.path.join(КОРІНЬ, "робота")


def _господарства():
    вихід = []
    if not os.path.isdir(ПРИВАТНЕ):
        return вихід
    for г in sorted(os.listdir(ПРИВАТНЕ)):
        шлях = os.path.join(ПРИВАТНЕ, г, "_АІК_база", "проміжне", "costs.json")
        if not г.startswith(("_", ".")) and os.path.isfile(шлях):
            вихід.append((г, os.path.dirname(шлях)))
    return вихід


class ОрендаНаСправжніхДаних(unittest.TestCase):
    """3.1: рядки бригад господарства — незамінений приклад форми; загальні витрати поля йдуть за власною «Орендою
    землі» господарства, а не за 7 500 грн/га прикладу."""

    def test_бригади_прикладу_не_беруться(self):
        гг = _господарства()
        if not гг:
            self.skipTest("NOT RUN: немає приватних даних з базою витрат (FF_PRIVATE_ROOT)")
        перевірено = 0
        for _г, тека in гг:
            with open(os.path.join(тека, "costs.json"), encoding="utf-8") as ф:
                рядки = json.load(ф)
            поля_шлях = os.path.join(тека, "fields_all.json")
            if not os.path.isfile(поля_шлях):
                continue
            with open(поля_шлях, encoding="utf-8") as ф:
                поля = [п for п in json.load(ф) if isinstance(п, dict)]
            бригади = {п.get("підрозділ") for п in поля if п.get("підрозділ")}
            приклад = {б for б in бригади if ЗВ.рядок_приклад(рядки, б)}
            if not приклад:
                continue
            о = ЗВ.оцінити(рядки, 2027)
            оренда = next((с["грн_га"] for с in о["статті"] if с["назва"] == ЗВ.ОРЕНДА), None)
            self.assertIsNotNone(оренда)
            for б in приклад:
                з = ЗВ.загальні_поля(о, рядки, 2027, б)
                self.assertEqual(з["оренда"]["щабель"], "господарство", б)
                self.assertAlmostEqual(з["грн_га"], о["разом_грн_га"], places=2)
                перевірено += 1
        if not перевірено:
            self.skipTest("NOT RUN: у даних немає рядків бригад, що збігаються з прикладом форми")


if __name__ == "__main__":
    unittest.main()
