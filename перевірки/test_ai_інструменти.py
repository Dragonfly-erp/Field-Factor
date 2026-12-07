# -*- coding: utf-8 -*-
"""Тести 13 інструментів AI (етап Е4, `ПРАВИЛА/AI_КАРТА.md`): відома відповідь, права господарства, ідентифікатор, журнал.

Дві частини:
* без приватних даних — ядро на штучному господарстві: чуже поле → відмова, інше господарство → відмова, кожна відповідь
  має «ВИК-…», кожен виклик — рядок JSONL; калькулятор і гроші на відомій арифметиці;
* з приватними даними (`робота/_ai_стенд/еталони_інструментів.json`; на машині без них — пропуск) — кожен з 13
  інструментів на еталонах А і Б: числа документа-оцінки Власника 07.12 і конверта розбору 07.12. Розбіжності з
  документом описані в самому еталоні (поле «розбіжність»: причина й чия помилка).
"""
import json
import os
import pathlib
import sys
import tempfile
import unittest

КОРІНЬ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(КОРІНЬ))

from ai.інструменти import ІНСТРУМЕНТИ, Контекст, викликати  # noqa: E402
from ai.інструменти import джерела as Д  # noqa: E402

ЕТАЛОНИ = pathlib.Path(os.environ.get("FF_PRIVATE_ROOT") or КОРІНЬ / "робота") / "_ai_стенд" / "еталони_інструментів.json"


def _скинути():
    for ф in (Д.реєстр, Д.поля, Д.excel):
        ф.cache_clear()


def _за_шляхом(x, шлях):
    for к in шлях.split(".") if шлях else []:
        x = x[int(к)] if isinstance(x, list) else (x[к] if к in x else x[int(к)] if к.isdigit() and int(к) in x else x[к])
    return x


class ЯдроБезДаних(unittest.TestCase):
    """Штучне господарство типу excel_swat у тимчасовій теці: перевіряє права, ідентифікатор і журнал."""

    @classmethod
    def setUpClass(cls):
        cls._тек = tempfile.TemporaryDirectory()
        т = pathlib.Path(cls._тек.name)
        (т / "_ai_стенд").mkdir()
        (т / "г1").mkdir()
        рядок = lambda поле, з: {"1|№ поля": поле, "2|Crop": "soy", "4|Yield plan": 2.4, "5|Sample": з, "6|Площа, га": 10.0,
                                "13|pH KCl": 5.0 + з / 10, "39|Rec N": 30}
        (т / "г1" / "excel_значення.json").write_text(json.dumps([рядок("А", 1), рядок("А", 2), рядок("Б", 1)]), "utf-8")
        (т / "г2").mkdir()
        (т / "г2" / "excel_значення.json").write_text(json.dumps([рядок("В", 1)]), "utf-8")
        (т / "_ai_стенд" / "господарства.json").write_text(json.dumps({"господарства": {
            "Г1": {"тип": "excel_swat", "тека": "г1"}, "Г2": {"тип": "excel_swat", "тека": "г2"}}}), "utf-8")
        cls._старе = {к: os.environ.get(к) for к in ("FF_PRIVATE_ROOT", "FF_AI_СТЕНД")}
        os.environ["FF_PRIVATE_ROOT"] = str(т)
        os.environ.pop("FF_AI_СТЕНД", None)
        _скинути()
        cls.журнал = т / "журнал.jsonl"
        cls.к = Контекст("Г1", "2026-12-08", журнал=cls.журнал)

    @classmethod
    def tearDownClass(cls):
        for к, в in cls._старе.items():
            if в is None:
                os.environ.pop(к, None)
            else:
                os.environ[к] = в
        _скинути()
        cls._тек.cleanup()

    def test_тринадцять_інструментів(self):
        self.assertEqual(sorted(ІНСТРУМЕНТИ, key=lambda і: int(і[1:])), ["І%d" % i for i in range(1, 14)])

    def test_своє_поле_відповідь(self):
        р = викликати("І1", self.к, {"поле": "А"})
        self.assertEqual(р["стан"], "відповідь")
        self.assertTrue(р["ід_виклику"].startswith("ВИК-"))
        self.assertEqual(р["результат"]["зон"], 2)
        self.assertEqual(р["результат"]["площа_га"], 20.0)

    def test_чуже_поле_відмова(self):
        р = викликати("І3", self.к, {"поле": "В"})
        self.assertEqual((р["стан"], р["код"]), ("відмова", "права"))
        self.assertNotIn("Г2", р["причина"])

    def test_чуже_господарство_відмова(self):
        р = викликати("І8", Контекст("Г3", "2026-12-08", журнал=self.журнал), {"поле": "А", "культура": "Соя"})
        self.assertEqual((р["стан"], р["код"]), ("відмова", "права"))

    def test_без_дати_не_можна(self):
        with self.assertRaises(Exception):
            Контекст("Г1", None)

    def test_журнал_кожного_виклику(self):
        р1 = викликати("І10", self.к, {"операція": "медіана", "x": [3, 1, 2]})
        р2 = викликати("І1", self.к, {"поле": "В"})
        рядки = [json.loads(л) for л in self.журнал.read_text("utf-8").splitlines()]
        ід = {л["ід_виклику"]: л for л in рядки}
        self.assertIn(р1["ід_виклику"], ід)
        self.assertEqual(ід[р2["ід_виклику"]]["стан"], "відмова")
        for л in рядки:
            for поле in ("час", "сесія", "господарство", "інструмент", "версія", "станом_на", "вхід", "стан"):
                self.assertIn(поле, л)

    def test_калькулятор(self):
        р = викликати("І10", self.к, {"операція": "регресія", "x": [1, 2, 3, 4], "y": [3, 5, 7, 9]})["результат"]["результат"]
        self.assertAlmostEqual(р["нахил"], 2.0)
        self.assertAlmostEqual(р["зсув"], 1.0)
        self.assertAlmostEqual(р["R2"], 1.0)
        self.assertEqual(викликати("І10", self.к, {"операція": "частки", "x": [1, 3]})["результат"]["результат"], [0.25, 0.75])
        self.assertEqual(викликати("І10", self.к, {"операція": "корінь", "x": [1]})["стан"], "відмова")

    def test_гроші(self):
        р = викликати("І11", self.к, {"т_га": 0.4, "ціна_грн_т": 10000, "площа_га": 50, "частка": 0.5})["результат"]
        self.assertEqual((р["грн_га"], р["тис_грн_на_поле"]), (2000.0, 100.0))
        self.assertEqual(викликати("І11", self.к, {"т_га": 1, "ціна_грн_т": 1, "частка": 2})["стан"], "відмова")

    def test_невідомий_параметр(self):
        self.assertEqual(викликати("І1", self.к, {"поле": "А", "зайве": 1})["стан"], "відмова")


@unittest.skipUnless(ЕТАЛОНИ.exists(), "приватних еталонів немає на цій машині")
class ЕталониАіБ(unittest.TestCase):
    """Кожен з 13 інструментів — щонайменше один випадок з відомою відповіддю."""

    @classmethod
    def setUpClass(cls):
        _скинути()
        cls.випадки = json.loads(ЕТАЛОНИ.read_text("utf-8"))["випадки"]
        cls.тек = tempfile.TemporaryDirectory()
        cls.кеш = {}

    @classmethod
    def tearDownClass(cls):
        cls.тек.cleanup()

    def _виклик(self, в):
        ключ = json.dumps([в["ід"], в["г"], в["дата"], в["п"]], ensure_ascii=False, sort_keys=True)
        if ключ not in self.кеш:
            к = Контекст(в["г"], в["дата"], журнал=pathlib.Path(self.тек.name) / "журнал.jsonl")
            self.кеш[ключ] = викликати(в["ід"], к, в["п"])
        return self.кеш[ключ]

    def test_покриття_всіх_тринадцяти(self):
        self.assertEqual({в["ід"] for в in self.випадки}, set(ІНСТРУМЕНТИ))

    def test_відомі_відповіді(self):
        for в in self.випадки:
            with self.subTest(ід=в["ід"], г=в["г"], дата=в["дата"], шлях=в.get("шлях"), джерело=в["джерело"]):
                р = self._виклик(в)
                self.assertTrue(р["ід_виклику"].startswith("ВИК-"))
                if в.get("стан") == "відмова":
                    self.assertEqual(р["стан"], "відмова", р)
                    if в.get("код"):
                        self.assertEqual(р["код"], в["код"])
                    continue
                self.assertEqual(р["стан"], "відповідь", р.get("причина"))
                факт = _за_шляхом(р["результат"], в["шлях"])
                if isinstance(в["очік"], (int, float)) and not isinstance(в["очік"], bool):
                    self.assertAlmostEqual(факт, в["очік"], delta=в.get("доп", 1e-9))
                else:
                    self.assertEqual(факт, в["очік"])


if __name__ == "__main__":
    unittest.main()
