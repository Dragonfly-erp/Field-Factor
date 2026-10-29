# -*- coding: utf-8 -*-
"""«Живлення» на господарстві без звіту (DEC-089): нове господарство з аналізом ґрунту й історією врожаїв отримує
пелюстку «Живлення», сезон аналізу й значки наповнення, хоча оцінок напрямів (звіту) у нього ще немає.

Береться одне поле пілота з аналізом і журналом, копіюється в тимчасову картотеку як окреме господарство без
ознаки звіту. Без приватних даних друкує NOT RUN і пропускається.
"""
import json
import os
import shutil
import sys
import tempfile
import unittest

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if КОРІНЬ not in sys.path:
    sys.path.insert(0, КОРІНЬ)

from app.core.напрями import api as A  # noqa: E402
from app.core import живлення_зон as ЖЗ  # noqa: E402
from app.core.catalog import Картотека  # noqa: E402

ПРИВАТНЕ = os.environ.get("FF_PRIVATE_ROOT") or os.path.join(КОРІНЬ, "робота")
ПІЛОТ = "Агроінвест"


def _поле_з_аналізом_і_журналом():
    кт = Картотека(ПРИВАТНЕ)
    for п in кт.поля(ПІЛОТ):
        тека = кт.тека_поля(ПІЛОТ, п["ключ"])
        if os.path.exists(os.path.join(тека, "історія", "живлення.json")) and ЖЗ.зони_поля(кт, ПІЛОТ, п["ключ"])[0]:
            return п["ключ"], тека
    return None, None


@unittest.skipUnless(os.path.isdir(os.path.join(ПРИВАТНЕ, ПІЛОТ)), "NOT RUN: немає приватних даних пілота")
class НовеГосподарство(unittest.TestCase):
    def test_живлення_без_звіту(self):
        поле, тека_поля = _поле_з_аналізом_і_журналом()
        self.assertIsNotNone(поле, "у пілоті є поле з аналізом і журналом")
        т = tempfile.mkdtemp(prefix="ff_нове_госп_")
        try:
            г = "НОВЕ_тест"
            os.makedirs(os.path.join(т, г))
            with open(os.path.join(ПРИВАТНЕ, ПІЛОТ, "господарство.json"), encoding="utf-8") as ф:
                паспорт = json.load(ф)
            паспорт.pop("компас", None)                       # звіту в нового господарства немає
            паспорт["назва"] = "Нове господарство (тест)"
            with open(os.path.join(т, г, "господарство.json"), "w", encoding="utf-8") as ф:
                json.dump(паспорт, ф, ensure_ascii=False)
            # Ціни — свої в теці господарства: файл цін підписаний господарством, чужий не читається.
            with open(os.path.join(ПРИВАТНЕ, ПІЛОТ, "ціни.json"), encoding="utf-8") as ф:
                ціни = json.load(ф)
            ціни["farm"] = г
            with open(os.path.join(т, г, "ціни.json"), "w", encoding="utf-8") as ф:
                json.dump(ціни, ф, ensure_ascii=False)
            shutil.copytree(тека_поля, os.path.join(т, г, поле))
            р = A.фактор_поля(т, поле, г)
            self.assertTrue(р["є"], "поле з аналізом відкривається й без звіту")
            атлас = р["екран"]["nutrition_atlas"]
            self.assertTrue(атлас["сезони"], "сезони з урожаєм — з історії поля")
            self.assertEqual(р["обраний_сезон"], sorted(атлас["сезони"])[-1], "сезон аналізу — останній з урожаєм")
            останній = атлас["сезони"][р["обраний_сезон"]]
            self.assertEqual(set(останній["елементи"]), {"pH", "P", "K", "Mg", "S"}, "п'ять елементів, азоту немає")
            джерела = {д["ключ"]: д["є"] for д in р["екран"]["sources"]}
            self.assertTrue(джерела["ґрунт"] and джерела["урожай"] and джерела["журнал"], "значки — з історії поля")
            self.assertTrue(any(с.get("разом") is not None or с.get("гроші_сезону") for с in атлас["сезони"].values()),
                            "гроші за правилом — з цінами господарства")
        finally:
            shutil.rmtree(т, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
