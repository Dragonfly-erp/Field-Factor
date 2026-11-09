# -*- coding: utf-8 -*-
"""Коміт (а) К.4: числа ланки «захист» «як є в коді» читаються з бази (`app/core/кухня_захисту.py`).

Герметично: тимчасова база з записами «Параметрів методик»; без бази — число з коду й позначка в журналі; база лише
читається (байти файла не змінюються, нового файла не народжується). Окремо — статична звірка: у шести файлах ланки
кожен код ЯЄ-ЗАХ читається з тим самим запасним числом, що й деінде."""
import ast
import hashlib
import logging
import os
import shutil
import sys
import tempfile
import unittest

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if КОРІНЬ not in sys.path:
    sys.path.insert(0, КОРІНЬ)

from app.core import кухня_захисту as КЗ  # noqa: E402
from app.core.довідники import сховище as С  # noqa: E402

ФАЙЛИ_ЛАНКИ = ("системи_захисту.py", "вибір_захисту.py", "захист_поля.py", "програми_захисту.py",
               "потреби_захисту.py", "матриця_ефективності.py")


def _sha(шлях):
    with open(шлях, "rb") as ф:
        return hashlib.sha256(ф.read()).hexdigest()


def параметр(код, стан="як є в коді", **дод):
    return dict(код=код, назва="Параметр " + код, рішення="захист", тип_походження="технічний крок чи округлення",
                стан=стан, **дод)


class ЗБазою(unittest.TestCase):
    def setUp(self):
        self.тека = tempfile.mkdtemp(prefix="ff-кухня-захисту-")
        з = С.Сховище(С.шлях_загальної(self.тека))
        дж = з.зберегти("джерела", {"назва": "код @ А0"})
        for д in (параметр("ЯЄ-Т-001", значення=3, діапазон="ДІЯ_ВІД = 3"),
                  параметр("ЯЄ-Т-002", діапазон='ЩАБЛІ = {"суворо": 3, "стандарт": 2}'),
                  параметр("ЯЄ-Т-003", діапазон='{1: "немає дії", 3: "слабка"}'),
                  параметр("ЯЄ-Т-004", значення=5),
                  параметр("ЯЄ-Т-005", діапазон="if соло:"),
                  параметр("ЯЄ-Т-006", стан="замінено", значення=9, замінено_чим="ПМ-Т-1"),
                  параметр("ЯЄ-Т-007", діапазон="межа=200"),
                  параметр("ЯЄ-Т-008", значення=1.8),
                  параметр("ЯЄ-Т-009", значення=2.5),
                  параметр("ЯЄ-Т-010", стан="чинне", значення=7),
                  параметр("ЯЄ-Т-011", діапазон="ПРЕСЕТИ = {")):
            з.зберегти("параметри_методик", д, [дж])
        з.з.execute("PRAGMA journal_mode=DELETE")
        з.закрити()
        self.шлях = С.шлях_загальної(self.тека)
        self.хеш = _sha(self.шлях)
        self.старе = os.environ.get("FIELDFACTOR_WORK_ROOT")
        os.environ["FIELDFACTOR_WORK_ROOT"] = self.тека
        КЗ.скинути()

    def tearDown(self):
        КЗ.скинути()
        if self.старе is None:
            os.environ.pop("FIELDFACTOR_WORK_ROOT", None)
        else:
            os.environ["FIELDFACTOR_WORK_ROOT"] = self.старе
        shutil.rmtree(self.тека, ignore_errors=True)

    def test_число_з_бази_типом_коду(self):
        з = КЗ.значення("ЯЄ-Т-001", 3)
        self.assertEqual(з, 3)
        self.assertIs(type(з), int)
        self.assertEqual(КЗ.СЛІД["ЯЄ-Т-001"]["звідки"], "база")
        self.assertEqual(КЗ.СЛІД["ЯЄ-Т-001"]["слід"]["стан"], "як є в коді")
        self.assertEqual(КЗ.значення("ЯЄ-Т-008", 1.80), 1.8)
        self.assertIs(type(КЗ.значення("ЯЄ-Т-008", 1.80)), float)

    def test_таблиця_з_діапазону(self):
        self.assertEqual(КЗ.значення("ЯЄ-Т-002", {"суворо": 0}), {"суворо": 3, "стандарт": 2})
        self.assertEqual(КЗ.значення("ЯЄ-Т-003", {}), {1: "немає дії", 3: "слабка"})
        self.assertEqual(КЗ.значення("ЯЄ-Т-007", 100), 200, "«межа=200» — число з присвоєння")

    def test_правило_й_обрізаний_фрагмент_лишаються_в_коді(self):
        with self.assertLogs("fieldfactor.кухня_захисту", logging.WARNING):
            self.assertEqual(КЗ.значення("ЯЄ-Т-005", ("код",)), ("код",))
        self.assertEqual(КЗ.СЛІД["ЯЄ-Т-005"]["звідки"], "код")
        self.assertEqual(КЗ.значення("ЯЄ-Т-011", {"Стандарт": {}}), {"Стандарт": {}})

    def test_дробове_для_цілого_коду_не_береться(self):
        with self.assertLogs("fieldfactor.кухня_захисту", logging.WARNING):
            self.assertEqual(КЗ.значення("ЯЄ-Т-009", 2), 2)

    def test_інше_число_бази_береться_з_попередженням(self):
        with self.assertLogs("fieldfactor.кухня_захисту", logging.WARNING) as ж:
            self.assertEqual(КЗ.значення("ЯЄ-Т-004", 4), 5)
        self.assertIn("у базі 5", "\n".join(ж.output))

    def test_замінене_й_відсутнє_з_коду_чинне_з_бази(self):
        with self.assertLogs("fieldfactor.кухня_захисту", logging.WARNING):
            self.assertEqual(КЗ.значення("ЯЄ-Т-006", 3), 3)
            self.assertEqual(КЗ.значення("ЯЄ-Т-999", 10), 10)
        self.assertEqual(КЗ.значення("ЯЄ-Т-010", 7), 7)
        self.assertEqual(КЗ.СЛІД["ЯЄ-Т-010"]["звідки"], "база")

    def test_база_лише_читається(self):
        КЗ.значення("ЯЄ-Т-001", 1)
        КЗ.значення("ЯЄ-Т-002", {})
        with self.assertLogs("fieldfactor.кухня_захисту", logging.WARNING):
            КЗ.значення("ЯЄ-Т-999", 1)
        КЗ.скинути()
        self.assertEqual(_sha(self.шлях), self.хеш)
        self.assertEqual(sorted(os.listdir(os.path.dirname(self.шлях))), ["знання.sqlite"])

    def test_прочитане_без_другого_запасного(self):
        self.assertEqual(КЗ.значення("ЯЄ-Т-001", 3), 3)
        self.assertEqual(КЗ.прочитане("ЯЄ-Т-001"), 3)
        КЗ.скинути()
        self.assertEqual(КЗ.прочитане("ЯЄ-Т-001"), 3, "після скидання — знову з бази з тим самим запасним")
        self.assertEqual(КЗ.СЛІД["ЯЄ-Т-001"]["звідки"], "база")
        with self.assertRaises(KeyError):
            КЗ.прочитане("ЯЄ-Т-НІХТО-НЕ-ЧИТАВ")

    def test_потоки_й_порожній_wal_одне_відкриття(self):
        """Вада 09.11 (ланка ґрунту): інші зʼєднання то створюють, то видаляють порожній `-wal`; читач, що перечитує
        базу за зміною відбитка з кількох потоків, відкривав `mode=ro` саме тоді й падав. Тут — одне відкриття на
        процес під замком; порожній WAL поруч чи його зникнення відкриття не повторюють."""
        import threading
        відкриття = []
        справжній = КЗ._ЛишеЧитання.__init__

        def лічити(сам, шлях):
            відкриття.append(threading.get_ident())
            справжній(сам, шлях)
        КЗ._ЛишеЧитання.__init__ = лічити
        try:
            бар = threading.Barrier(8)
            помилки, значення = [], []

            def читати():
                try:
                    бар.wait()
                    значення.append(КЗ.значення("ЯЄ-Т-001", 3))
                except Exception as п:  # noqa: BLE001
                    помилки.append(п)
            пп = [threading.Thread(target=читати) for _ in range(8)]
            for п in пп:
                п.start()
            for п in пп:
                п.join()
            self.assertEqual(помилки, [])
            self.assertEqual(значення, [3] * 8)
            self.assertEqual(len(відкриття), 1, "база відкривається один раз на процес")
            wal = self.шлях + "-wal"
            open(wal, "wb").close()                       # порожній WAL зʼявився
            self.assertEqual(КЗ.значення("ЯЄ-Т-004", 1), 5)
            os.remove(wal)                                 # і зник
            self.assertEqual(КЗ.значення("ЯЄ-Т-008", 1.0), 1.8)
            self.assertEqual(len(відкриття), 1, "WAL не змінює відбитка читача — без перечитування")
        finally:
            КЗ._ЛишеЧитання.__init__ = справжній

    def test_памʼятає_прочитане(self):
        self.assertEqual(КЗ.значення("ЯЄ-Т-001", 3), 3)
        КЗ._БАЗА["сховище"].з.close()
        КЗ._БАЗА["сховище"] = None
        self.assertEqual(КЗ.значення("ЯЄ-Т-001", 3), 3, "друге читання — з памʼяті, не з бази")


class БезБази(unittest.TestCase):
    def test_чиста_установка_число_з_коду_без_нового_файла(self):
        тека = tempfile.mkdtemp(prefix="ff-кухня-захисту-без-")
        старе = os.environ.get("FIELDFACTOR_WORK_ROOT")
        os.environ["FIELDFACTOR_WORK_ROOT"] = тека
        КЗ.скинути()
        try:
            with self.assertLogs("fieldfactor.кухня_захисту", logging.WARNING) as ж:
                self.assertEqual(КЗ.значення("ЯЄ-ЗАХ-001", 3), 3)
            self.assertIn("бази знань немає", "\n".join(ж.output))
            self.assertEqual(КЗ.СЛІД["ЯЄ-ЗАХ-001"]["звідки"], "код")
            self.assertEqual(os.listdir(тека), [], "читач не створює бази")
        finally:
            КЗ.скинути()
            if старе is None:
                os.environ.pop("FIELDFACTOR_WORK_ROOT", None)
            else:
                os.environ["FIELDFACTOR_WORK_ROOT"] = старе
            shutil.rmtree(тека, ignore_errors=True)


class ВикликиЛанки(unittest.TestCase):
    """Статично: кожен `КЗ.значення("ЯЄ-ЗАХ-…", запасне)` у файлах ланки — літерал коду й літерал запасного; той самий
    код скрізь з тим самим запасним; модулі ланки імпортуються без бази."""

    def виклики(self):
        вихід = []
        for ф in ФАЙЛИ_ЛАНКИ:
            дерево = ast.parse(open(os.path.join(КОРІНЬ, "app", "core", ф), encoding="utf-8").read())
            for в in ast.walk(дерево):
                if isinstance(в, ast.Call) and isinstance(в.func, ast.Attribute) and в.func.attr == "значення" \
                        and isinstance(в.func.value, ast.Name) and в.func.value.id == "КЗ":
                    код, запасне = в.args
                    вихід.append((ф, ast.literal_eval(код), ast.literal_eval(запасне)))
        return вихід

    def test_коди_й_запасні_узгоджені(self):
        вв = self.виклики()
        self.assertGreaterEqual(len({к for _, к, _ in вв}), 25)
        за_кодом = {}
        for ф, к, з in вв:
            self.assertRegex(к, r"^ЯЄ-ЗАХ-0\d\d$")
            за_кодом.setdefault(к, set()).add(repr(з))
        for к, зз in за_кодом.items():
            self.assertEqual(len(зз), 1, "%s читається з різними запасними: %s" % (к, зз))

    def test_ззр_не_читає_кухні_ланки(self):
        текст = open(os.path.join(КОРІНЬ, "app", "core", "ззр.py"), encoding="utf-8").read()
        self.assertNotIn("кухня_захисту", текст, "ззр.py у коміті (а) не змінюється")


if __name__ == "__main__":
    unittest.main()
