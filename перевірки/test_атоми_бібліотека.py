# -*- coding: utf-8 -*-
"""Бібліотека атомів: статистика, похідні, довідник видів, сховище кухні, знеособлення, граф (Е5).

Пілотна частина читає приватні атоми; без них друкує NOT RUN і пропускається.
"""
import glob
import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if КОРІНЬ not in sys.path:
    sys.path.insert(0, КОРІНЬ)

from app.core.атоми import (граф as Г, види as В, знеособлення as ЗО, похідні as П,  # noqa: E402
                            статистика as С, сховище_атомів as СА)
from app.core.довідники import засів as З, сховище as Сх  # noqa: E402

ПРИВАТНЕ = os.environ.get("FF_PRIVATE_ROOT") or os.path.join(КОРІНЬ, "робота")


class Статистика(unittest.TestCase):
    def test_тейл_сен_стійкий_до_викиду(self):
        роки = [2019, 2020, 2021, 2022, 2023, 2024]
        ряд = [100, 102, 104, 160, 108, 110]          # рівно +2 на рік, один рік-викид
        self.assertAlmostEqual(С.тейл_сен(роки, ряд), 2.0)
        self.assertIsNone(С.тейл_сен(роки[:3], ряд[:3]))

    def test_cv(self):
        self.assertAlmostEqual(С.cv([90, 100, 110]), 10.0)
        self.assertIsNone(С.cv([100, 100]))

    def test_пірсон_і_регресія(self):
        xs = [300, 400, 500, 600, 700]
        self.assertAlmostEqual(С.пірсон(xs, [1, 2, 3, 4, 5]), 1.0)
        self.assertAlmostEqual(С.пірсон(xs, [5, 4, 3, 2, 1]), -1.0)
        self.assertIsNone(С.пірсон(xs, [3, 3, 3, 3, 3]))          # вироджений ряд — невідомо, не нуль
        р = С.мнк(xs, [90 + 0.05 * x for x in xs])
        self.assertAlmostEqual(р["нахил"], 0.05)
        self.assertAlmostEqual(р["r2"], 1.0)

    def test_довіра_за_кількістю(self):
        self.assertIsNone(С.довіра_за_кількістю(4, 5))
        self.assertEqual(С.довіра_за_кількістю(5, 5), "D")
        self.assertEqual(С.довіра_за_кількістю(7, 5), "C")
        self.assertEqual(С.довіра_за_кількістю(10, 5), "B")


def _база(тека):
    роки = list(range(2019, 2026))
    дані = {
        "index": [{"field_id": "П1", "рік": р, "культура": "Пшениця озима" if р % 2 else "Соняшник",
                   "індекс": 1 + 0.02 * (р - 2019), "n_полів_у_базі": 8} for р in роки],
        "weather_season_all": [{"field_id": "П1", "рік": р, "опади_сума_мм": 300 + 50 * (р - 2019),
                                "сума_активних_температур_вище_10": 2500} for р in роки],
        "yields_all": [{"field_id": "П1", "рік": р, "культура": "Пшениця озима" if р % 2 else "Соняшник",
                        "врожайність_ц_га": 50.0} for р in роки],
        "ai_load": [{"field_id": "П1", "рік": р, "moa_code": "FRAC 3"} for р in (2023, 2024, 2025)],
        "agronomy": [{"field_id": "П1", "рік": 2025, "N_кг_га": 150.0}],
        "removal": [{"культура": "Пшениця озима", "N": 26.0}],
    }
    for імʼя, рядки in дані.items():
        with open(os.path.join(тека, імʼя + ".json"), "w", encoding="utf-8") as ф:
            json.dump(рядки, ф, ensure_ascii=False)


class Похідні(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.тека = tempfile.mkdtemp(prefix="ff-похідні-")
        _база(cls.тека)
        cls.атоми = {а["kind"] + "|" + str(а["address"].get("harvest_season")) + "|" + str(а["address"].get("crop")): а
                     for а in П.зібрати(cls.тека, "Г")["П1"]}

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.тека, ignore_errors=True)

    def _один(self, вид, сезон=None, культура=None):
        return self.атоми["%s|%s|%s" % (вид, сезон, культура)]

    def test_тренд_мінливість_чутливість(self):
        self.assertAlmostEqual(self._один("похідний_тренд_урожаю")["value"], 2.0)       # +2 п.п. на рік
        self.assertEqual(self._один("похідний_тренд_урожаю")["confidence"], "C")        # 7 років, мінімум 4
        self.assertIsNotNone(self._один("похідний_мінливість_урожаю")["value"])
        self.assertAlmostEqual(self._один("похідний_кореляція_опади")["value"], 1.0)
        self.assertAlmostEqual(self._один("похідний_нахил_опади")["value"], 4.0)         # 2 п.п. / 50 мм × 100
        тепло = self._один("похідний_кореляція_тепло")
        self.assertEqual(тепло["state"], "UNKNOWN")                                      # тепло незмінне — невідомо
        self.assertIsNone(тепло["value"])

    def test_ротація_механізм_азот(self):
        self.assertEqual(self._один("похідний_інтервал_повернення", 2021, "Пшениця озима")["value"], 2)
        self.assertEqual(self._один("похідний_інтервал_повернення", 2020, "Соняшник")["state"], "UNKNOWN")
        self.assertAlmostEqual(self._один("похідний_частка_зернових")["value"], 4 / 7 * 100, places=3)
        self.assertEqual(self._один("похідний_повтор_механізму", 2025)["value"], 3)
        self.assertEqual(self._один("похідний_повтор_механізму", 2022)["state"], "UNKNOWN")
        self.assertAlmostEqual(self._один("похідний_баланс_азоту", 2025, "Пшениця озима")["value"], 150 - 26 * 5)
        self.assertEqual(self._один("похідний_баланс_азоту", 2024, "Соняшник")["state"], "UNKNOWN")

    def test_кожен_похідний_має_вид_у_довіднику(self):
        коди = {в["код"] for в in В.ВИДИ}
        for а in self.атоми.values():
            self.assertIn(а["kind"], коди)


class ДовідникВидів(unittest.TestCase):
    def test_коди_унікальні_й_звязки_цілі(self):
        коди = [в["код"] for в in В.ВИДИ]
        self.assertEqual(len(коди), len(set(коди)))
        for від, _, до, пояснення, джерело in В.ЗВ_ЯЗКИ:
            self.assertIn(від, коди)
            self.assertIn(до, коди)
            self.assertIn(джерело, В.ДЖЕРЕЛА_ЗВ_ЯЗКІВ)
            self.assertTrue(пояснення)

    def test_засів_збігається_з_кодом(self):
        for імʼя, знімок in (("види_атомів", В.засів()), ("звязки_атомів", В.засів_зв_язків())):
            with open(os.path.join(З.ТЕКА, імʼя + ".json"), encoding="utf-8") as ф:
                self.assertEqual(json.load(ф), json.loads(json.dumps(знімок, ensure_ascii=False)), імʼя)

    def test_службове_не_вид_а_невідоме_явне(self):
        self.assertIsNone(В.вид_атома({"family": "хімія", "name": "liming_model_source"}))
        self.assertEqual(В.вид_атома({"family": "хімія", "name": "measured · pH_KCl"}), "ґрунт_ph_kcl")
        self.assertEqual(В.вид_атома({"family": "хімія", "name": "щось нове"}), "невідомий")


class СховищеІЗнеособлення(unittest.TestCase):
    def setUp(self):
        self.корінь = tempfile.mkdtemp(prefix="ff-атоми-")

    def tearDown(self):
        shutil.rmtree(self.корінь, ignore_errors=True)

    def _атоми(self, полів):
        вихід = {}
        for і in range(полів):
            тека = tempfile.mkdtemp(dir=self.корінь)
            _база(тека)
            вихід["ПОЛЕ-%d" % і] = [dict(а, address=dict(а["address"], field="ПОЛЕ-%d" % і))
                                    for а in П.зібрати(тека, "Г")["П1"]]
        return вихід

    def test_запис_і_читання(self):
        п = СА.записати(self.корінь, "Г", self._атоми(1), "знімок-1")
        self.assertGreater(п["значень"], 0)
        self.assertEqual(п["полів"], 1)
        рядки = СА.читати(self.корінь, "Г", вид="похідний_тренд_урожаю")
        self.assertAlmostEqual(рядки[0]["значення"], 2.0)
        СА.записати(self.корінь, "Г", self._атоми(1), "знімок-2")      # перерахунок замінює, а не дублює
        self.assertEqual(len(СА.читати(self.корінь, "Г", вид="похідний_тренд_урожаю")), 1)
        self.assertEqual([р["знімок"] for р in СА.прогони(self.корінь, "Г")], ["знімок-1", "знімок-2"])

    def test_знеособлення_мінімум_полів_і_сторожа(self):
        СА.записати(self.корінь, "Г", self._атоми(2), "x")
        записи, _ = ЗО.зібрати(self.корінь)
        self.assertEqual(записи, [])                                    # два поля — розріз не публікується
        СА.записати(self.корінь, "Г", self._атоми(3), "x")
        записи, ідентифікатори = ЗО.зібрати(self.корінь)
        self.assertTrue(записи)
        self.assertEqual(ЗО.перевірити(записи, ідентифікатори), [])
        self.assertTrue(all(з["полів"] >= ЗО.МІНІМУМ_ПОЛІВ for з in записи))
        брудний = [dict(записи[0], розріз=записи[0]["розріз"] + " · ПОЛЕ-1")]
        self.assertTrue(ЗО.перевірити(брудний, ідентифікатори))
        self.assertTrue(ЗО.перевірити([dict(записи[0], розріз="%d.%d" % (50, 451234))], ідентифікатори))


class Граф(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.корінь = tempfile.mkdtemp(prefix="ff-граф-")
        cls.с = Сх.Сховище(Сх.шлях_загальної(cls.корінь), Сх.ЗАГАЛЬНА)
        З.завантажити(cls.с)

    @classmethod
    def tearDownClass(cls):
        cls.с.закрити()
        shutil.rmtree(cls.корінь, ignore_errors=True)

    def test_засів_атомів_завантажено(self):
        self.assertEqual(self.с.кількість("види_атомів"), В.засів()["записів"])
        self.assertEqual(self.с.кількість("звязки_атомів"), В.засів_зв_язків()["записів"])
        self.assertGreater(self.с.кількість("атоми_довідників"), 0)

    def test_новий_засів_доливається_в_наявну_базу(self):
        from app.core.довідники import api as A
        с = A.загальна(self.корінь)                  # база вже наповнена; позначки відбитка ще нема
        с.закрити()
        позначка = os.path.join(os.path.dirname(Сх.шлях_загальної(self.корінь)), "засів.sha256")
        with open(позначка, encoding="utf-8") as ф:
            self.assertEqual(ф.read().strip(), A.відбиток_засіву())

    def test_api_розділу_довідників(self):
        from app.core.довідники import api as A, шари as Ш
        # «Атоми» — кухня: лише в адмінській частині (DEC-199); з інтерфейсу користувача — відмова.
        with self.assertRaises(Ш.ПозаІнтерфейсом):
            A.атоми_довідник(self.корінь, {})
        with mock.patch.dict(os.environ, {"FF_ADMIN": "1"}):
            атоми = A.атоми_довідник(self.корінь, {"адмін": "1"})["види"]
        self.assertEqual(len(атоми), В.засів()["записів"])
        урожай = next(а for а in атоми if а["код"] == "урожай_фактичний")
        self.assertGreater(урожай["звязки"]["впливає"], 0)
        сорти = A.записи(self.корінь, {"довідник": "сорти", "ліміт": "5"})
        культури = {р["дані"]["культура"] for р in сорти["записи"] if р["дані"].get("культура")}
        self.assertTrue(культури)
        for і in культури:                       # у таблиці — назва культури, не ідентифікатор
            self.assertIn(і, сорти["назви"])
            self.assertFalse(сорти["назви"][і].startswith("культури-"))
        варіанти = A.варіанти(self.корінь, {"довідник": "культури", "ліміт": "50"})["варіанти"]
        self.assertTrue(all(в["назва"] and not в["назва"].startswith("культури-") for в in варіанти))

    def test_мережа_з_активними_ребрами(self):
        тека = tempfile.mkdtemp(dir=self.корінь)
        _база(тека)
        СА.записати(self.корінь, "Г", П.зібрати(тека, "Г"), "x")
        м = Г.мережа(self.с, "похідний_відносний_урожай", self.корінь, "Г", "П1")
        self.assertTrue(м["відомий"])
        коди = {в["вид"] for в in м["вузли"]}
        self.assertIn("похідний_тренд_урожаю", коди)
        тренд = next(р for р in м["ребра"] if р["від"] == "похідний_тренд_урожаю")
        self.assertTrue(тренд["активне"])
        self.assertFalse(Г.мережа(self.с, "немає_такого")["відомий"])


class Пілот(unittest.TestCase):
    def test_кожен_атом_пілота_має_вид(self):
        файли = [ф for ф in glob.glob(os.path.join(ПРИВАТНЕ, "*", "_атоми", "*.json"))
                 if not os.path.basename(ф).startswith("_")]
        if not файли:
            print("\nNOT RUN: приватних атомів немає — пілотну частину не перевірено")
            self.skipTest("NOT RUN: немає приватних атомів")
        невідомі = set()
        for ф in файли:
            with open(ф, encoding="utf-8") as д:
                for а in json.load(д).get("atoms", []):
                    if В.вид_атома(а) == "невідомий":
                        невідомі.add((а.get("family"), а.get("name")))
        self.assertEqual(невідомі, set())


if __name__ == "__main__":
    unittest.main()
