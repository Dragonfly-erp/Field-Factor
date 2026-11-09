# -*- coding: utf-8 -*-
"""Решта читачів бази знань — безпечно (пакет 09.11.2026, після «безпечного читача кухні»).

Вада та сама, що валила програму в ланці «ґрунт»: бюджет плану тримав **одне** зʼєднання `mode=ro` з
`check_same_thread=False` на всі потоки запитів; читач ЗЗР на кожен виклик опитував файли бази й відкривав `mode=ro`
з потоків запитів (частина читань — ще й без замка). Тепер усі вони читають спільним знімком
`довідники/кухня_як_є` (`знімок` / `знімок_читання`): один раз на процес під замком, зʼєднанням лише на читання в
одній транзакції, одразу закритим; свіжість — явним `перечитати` (перерахунок, новий випуск кухні). Інструменти поза
програмою (міст назв, прийом прайсів) — `зʼєднання_для_читання`, що не народжує `-wal` поруч із програмою.

Герметично: тимчасові бази, синтетичні записи, без даних господарств."""
import json
import os
import shutil
import sqlite3
import sys
import tempfile
import threading
import unittest
from unittest import mock

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if КОРІНЬ not in sys.path:
    sys.path.insert(0, КОРІНЬ)

from app.core import бюджет_сервер as БС  # noqa: E402
from app.core import ззр as ЗЗ  # noqa: E402
from app.core.довідники import кухня_як_є as КЯ  # noqa: E402
from app.core.довідники import сховище as С  # noqa: E402

ПОТОКІВ, ЧИТАНЬ = 8, 200


def _паралельно(функція, потоків=ПОТОКІВ):
    """`функція(і)` у `потоків` потоках одночасно → список винятків."""
    бар, помилки = threading.Barrier(потоків), []

    def тіло(і):
        try:
            бар.wait()
            функція(і)
        except Exception as е:  # noqa: BLE001 — будь-який виняток потоку — провал
            помилки.append((і, type(е).__name__, str(е)))
    пп = [threading.Thread(target=тіло, args=(і,)) for і in range(потоків)]
    for п in пп:
        п.start()
    for п in пп:
        п.join(120)
    return помилки


class ЗнімокЧитання(unittest.TestCase):
    """`кухня_як_є.знімок_читання`: довільне читання бази тим самим безпечним порядком."""

    НАЗВА = "тест-знімок-читання"

    def setUp(self):
        self.тека = tempfile.mkdtemp(prefix="ff-знімок-читання-")
        self.шлях = os.path.join(self.тека, "б.sqlite")
        б = sqlite3.connect(self.шлях)
        б.execute("PRAGMA journal_mode=WAL")
        б.execute("CREATE TABLE т (н INTEGER)")
        б.executemany("INSERT INTO т VALUES (?)", [(н,) for н in range(10)])
        б.commit()
        б.close()
        КЯ.забути(self.НАЗВА)
        self.потоки_читання = []

    def tearDown(self):
        КЯ.забути(self.НАЗВА)
        shutil.rmtree(self.тека, ignore_errors=True)

    def читати(self, з):
        self.потоки_читання.append(threading.get_ident())
        return tuple(р[0] for р in з.execute("SELECT н FROM т ORDER BY н"))

    def test_один_раз_на_процес_і_явне_перечитування(self):
        до = КЯ.читань_бази()
        бачили = []
        помилки = _паралельно(lambda і: [бачили.append(КЯ.знімок_читання(self.НАЗВА, self.шлях, self.читати).дані)
                                         for _ in range(ЧИТАНЬ)])
        self.assertEqual(помилки, [])
        self.assertEqual(КЯ.читань_бази() - до, 1, "8 потоків × 200 — базу відкрито один раз")
        self.assertEqual(set(бачили), {tuple(range(10))})
        б = sqlite3.connect(self.шлях)
        б.execute("INSERT INTO т VALUES (10)")
        б.commit()
        б.close()
        self.assertEqual(КЯ.знімок_читання(self.НАЗВА, self.шлях, self.читати).дані, tuple(range(10)),
                         "без явного перечитування — той самий знімок")
        КЯ.перечитати()                                    # спільне: усі знімки разом, зокрема знімки читання
        self.assertEqual(КЯ.знімок_читання(self.НАЗВА, self.шлях, self.читати).дані, tuple(range(11)))
        self.assertFalse(os.path.exists(self.шлях + "-wal"), "зʼєднання читання закрите — `-wal` прибрано")

    def test_бази_немає(self):
        зн = КЯ.знімок_читання(self.НАЗВА, os.path.join(self.тека, "немає.sqlite"), self.читати)
        self.assertIsNone(зн.дані)
        self.assertIn("бази знань немає", зн.причина)
        self.assertEqual(self.потоки_читання, [])
        self.assertFalse(os.path.exists(os.path.join(self.тека, "немає.sqlite")), "читач бази не створює")


class БюджетЗнімком(unittest.TestCase):
    """Бюджет плану: числа кухні — зі спільного знімка, без зʼєднання, спільного між потоками."""

    def setUp(self):
        self.тека = tempfile.mkdtemp(prefix="ff-бюджет-знімок-")
        з = С.Сховище(С.шлях_загальної(self.тека))
        дж = з.зберегти("джерела", {"назва": "код @ тест"})
        for код, значення, діапазон in (("ЯЄ-БЮД-006", 2, None), ("ЯЄ-БЮД-010", 2, None),
                                        ("ЯЄ-БЮД-014", None, "0,8; 1,2")):
            дані = dict(код=код, назва=код, рішення="інше", тип_походження="технічний крок чи округлення",
                        стан=КЯ.ЯК_Є, місце_в_коді="тест/x.py:1 @ 0000000")
            if значення is not None:
                дані["значення"] = значення
            if діапазон:
                дані["діапазон"] = діапазон
            з.зберегти("параметри_методик", дані, [дж])
        з.закрити()
        self.середовище = mock.patch.dict(os.environ, {"FIELDFACTOR_WORK_ROOT": self.тека})
        self.середовище.start()
        БС.скинути_кухню()

    def tearDown(self):
        БС.скинути_кухню()
        self.середовище.stop()
        shutil.rmtree(self.тека, ignore_errors=True)

    def test_8_потоків_одне_читання_числа_з_бази(self):
        до = КЯ.читань_бази()
        бачили = []

        def читач(_і):
            for _ in range(ЧИТАНЬ):
                бачили.append((БС.число_кухні("ЯЄ-БЮД-006"), БС.число_кухні("ЯЄ-БЮД-010"),
                               tuple(БС.число_кухні("ЯЄ-БЮД-014"))))
        self.assertEqual(_паралельно(читач), [])
        self.assertEqual(КЯ.читань_бази() - до, 1, "8 потоків — одне читання бази")
        self.assertEqual(set(бачили), {(2, 2, (0.8, 1.2))})
        в = БС.версії_кухні()
        self.assertEqual((в["ЯЄ-БЮД-006"]["звідки"], в["ЯЄ-БЮД-006"]["стан"]), ("база", КЯ.ЯК_Є))
        self.assertFalse(hasattr(БС, "_сховище"), "власного сховища з одним зʼєднанням на всі потоки немає")

    def test_перечитування_спільне(self):
        self.assertEqual(БС.число_кухні("ЯЄ-БЮД-006"), 2)
        з = С.Сховище(С.шлях_загальної(self.тека))
        ід = next(р["ід"] for р in з.записи("параметри_методик") if р["дані"].get("код") == "ЯЄ-БЮД-006")
        з.зберегти("параметри_методик", {"значення": 3}, ід=ід)
        з.закрити()
        self.assertEqual(БС.число_кухні("ЯЄ-БЮД-006"), 2, "без явного перечитування — прочитане")
        КЯ.перечитати()
        self.assertEqual(БС.число_кухні("ЯЄ-БЮД-006"), 3, "після спільного перечитування — нове")

    def test_бази_немає_числа_з_коду(self):
        with mock.patch.dict(os.environ, {"FIELDFACTOR_WORK_ROOT": tempfile.mkdtemp(prefix="ff_без_бази_")}):
            БС.скинути_кухню()
            self.assertEqual(БС.число_кухні("ЯЄ-БЮД-006"), 2)
            self.assertEqual(БС.версії_кухні()["ЯЄ-БЮД-006"]["звідки"], "код")


def _база_ззр(тека, wal=False):
    os.makedirs(os.path.join(тека, "_база_знань"), exist_ok=True)
    шлях = os.path.join(тека, "_база_знань", "знання.sqlite")
    б = sqlite3.connect(шлях)
    if wal:
        б.execute("PRAGMA journal_mode=WAL")
    б.execute("CREATE TABLE записи (довідник TEXT, ід TEXT, дані TEXT, архів INTEGER)")
    б.execute("CREATE TABLE запис_джерело (довідник TEXT, ід TEXT, джерело TEXT, примітка TEXT)")
    for д, і, дані in (
            ("діючі_речовини", "р-1", {"назва": "Тестазин", "назва_англ": "testazine"}),
            ("препарати", "п-1", {"назва": "Тестин", "клас": "Гербіцид", "склад": [{"назва": "Тестазин"}]}),
            ("реєстрація_препаратів", "реє-1", {"препарат": "п-1", "культура": "Пшениця", "обєкт": "бурʼяни"}),
            ("шкідливі_обєкти", "о-1", {"назва": "Пирій", "культури": "пшениця", "латинська": "Elymus repens",
                                        "погодний_драйвер": "вологий"}),
            ("ефективність", "е-1", {"речовина_або_препарат": "Тестазин", "обєкт": "Пирій", "ефективність": "4"})):
        б.execute("INSERT INTO записи VALUES (?, ?, ?, 0)", (д, і, json.dumps(дані, ensure_ascii=False)))
    б.commit()
    б.close()
    return шлях


class ЗЗРЗнімком(unittest.TestCase):
    """Читач ЗЗР: загальна база — знімком, без опитування файлів у потоках запитів."""

    def setUp(self):
        self.тека = tempfile.mkdtemp(prefix="ff-ззр-знімок-")
        self.шлях = _база_ззр(self.тека, wal=True)
        ЗЗ._КЕШ.clear()

    def tearDown(self):
        ЗЗ._КЕШ.clear()
        КЯ.забути(ЗЗ._назва_знімка(self.шлях))
        shutil.rmtree(self.тека, ignore_errors=True)

    def test_8_потоків_одне_читання_без_опитування(self):
        опитувань = []
        справжня = ЗЗ.ревізія_читача

        def лічена(шлях):
            опитувань.append(threading.get_ident())
            return справжня(шлях)
        with mock.patch.object(ЗЗ, "ревізія_читача", лічена):
            def читач(_і):
                for _ in range(ЧИТАНЬ):
                    self.assertIsNotNone(ЗЗ.речовина(self.тека, "Тестазин"))
                    self.assertEqual(ЗЗ.обєкти_культури(self.тека, "Пшениця"), ["Пирій"])
                    ЗЗ.драйвери_обʼєктів(self.тека)
                    ЗЗ._ефективність(self.тека)
            self.assertEqual(_паралельно(читач), [])
        # (інші ланки, яких торкаються ці функції, мають власні знімки — лічиться саме знімок ЗЗР)
        self.assertEqual(КЯ.готовий(ЗЗ._назва_знімка(self.шлях)).покоління, 1, "8 потоків × 200 — одне читання бази")
        self.assertEqual(len(опитувань), 1, "ревізія — лише при читанні знімка, не на кожен виклик")
        self.assertFalse(os.path.exists(self.шлях + "-wal"), "зʼєднання читання закрите — `-wal` прибрано")

    def test_збирання_перечитує_змінену_базу(self):
        self.assertIsNone(ЗЗ.речовина(self.тека, "Новазин"))
        б = sqlite3.connect(self.шлях)
        б.execute("INSERT INTO записи VALUES ('діючі_речовини', 'р-2', ?, 0)", (json.dumps({"назва": "Новазин"}),))
        б.commit()
        б.close()
        self.assertIsNone(ЗЗ.речовина(self.тека, "Новазин"), "поза збиранням — готовий знімок")
        with ЗЗ.одна_ревізія_бази(self.тека):
            self.assertIsNotNone(ЗЗ.речовина(self.тека, "Новазин"), "збирання Планування — свіжий знімок")
        with ЗЗ.одна_ревізія_бази(self.тека):
            ЗЗ.речовина(self.тека, "Новазин")
        self.assertEqual(КЯ.готовий(ЗЗ._назва_знімка(self.шлях)).покоління, 2,
                         "база не змінилась — друге збирання не перечитує")

    def test_рівність_прямому_читанню(self):
        """Зібране зі знімка = зібраному прямим читанням бази (ті самі запити, той самий порядок)."""
        з = ЗЗ._загальна(self.тека)
        self.assertEqual(sorted(з["препарати"]), ["п-1"])
        self.assertEqual([р["культура"] for р in з["реєстрації"]["п-1"]], ["Пшениця"])
        self.assertFalse(з["накази_в_базі"])
        self.assertEqual(ЗЗ.драйвери_обʼєктів(self.тека)["elymus repens"]["драйвер"], "вологий")


class Інструменти(unittest.TestCase):
    """Міст назв і прийом прайсів — зʼєднання лише на читання, що не лишає `-wal`/`-shm` і не змінює бази."""

    def setUp(self):
        self.тека = tempfile.mkdtemp(prefix="ff-інструменти-")
        self.шлях = _база_ззр(self.тека, wal=True)
        self.до = open(self.шлях, "rb").read()

    def tearDown(self):
        shutil.rmtree(self.тека, ignore_errors=True)

    def _без_слідів(self):
        self.assertFalse(os.path.exists(self.шлях + "-wal"))
        self.assertFalse(os.path.exists(self.шлях + "-shm"))
        self.assertEqual(open(self.шлях, "rb").read(), self.до, "база не змінилась")

    def test_міст_назв(self):
        from app.core.довідники.пакети import мости_назв as М
        міст = М.база_для_мосту(self.шлях)
        self.assertIn("стан", міст.зіставити("Тестин"))
        self._без_слідів()

    def test_прийом_прайсів(self):
        from app.core import прийом_прайсів_постачальника as П
        with mock.patch.dict(os.environ, {"FF_PRIVATE_ROOT": self.тека}):
            індекс = П._індекс_ззр()
        self.assertTrue(any("загальна_база" in в for в in індекс.values()))
        self._без_слідів()

    def test_зʼєднання_лише_на_читання(self):
        з = КЯ.зʼєднання_для_читання(self.шлях)
        try:
            with self.assertRaises(sqlite3.OperationalError):
                з.execute("DELETE FROM записи")
        finally:
            з.close()
        with self.assertRaises(sqlite3.OperationalError):
            КЯ.зʼєднання_для_читання(os.path.join(self.тека, "немає.sqlite"))
        self.assertFalse(os.path.exists(os.path.join(self.тека, "немає.sqlite")))
        self._без_слідів()


class ПерерахунокПеречитує(unittest.TestCase):
    def test_фоновий_перерахунок_спершу_перечитує_кухню(self):
        from app.core.напрями import api as А
        порядок = []
        with mock.patch.object(КЯ, "перечитати", lambda *а, **к: порядок.append("перечитати")):
            А._запустити_у_фоні("тест-ферма-читачі", lambda: порядок.append("робота") or {"ok": True})
            А._ПЕРЕРАХУНОК_У_РОБОТІ["тест-ферма-читачі"].join(30)
        self.assertEqual(порядок, ["перечитати", "робота"])
        self.assertEqual(А._ОСТАННІЙ_ПЕРЕРАХУНОК["тест-ферма-читачі"], {"ok": True})


if __name__ == "__main__":
    unittest.main()
