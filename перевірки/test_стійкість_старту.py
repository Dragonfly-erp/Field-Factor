# -*- coding: utf-8 -*-
"""Стійкість старту й запису (план ред. 5, 09.11.2026) — без приватних даних, на тимчасових базах.

Причина (відтворено на ізольованій копії 09.11): після кожного оновлення коду знімок засіву інший, і кожен потік, що
відкривав базу знань до кінця засіву (прогрів, карта проблем, кожен запит «Фактора поля»), сам починав засів наново —
`оновити_покажчик` тримав замок запису над усіма записами довідника (до 117 с на довідник, 197 с разом за 3 хв), а
інші записувачі (записувач партій, перерахунок) чекали понад 60 с і падали. Перевіряється:

* `оновити_покажчик` без змін не відкриває транзакції запису, зі змінами — лише для змінених записів, з тим самим
  результатом, що й раніше;
* засів — один на процес: кілька потоків, що відкривають базу з новим знімком засіву, засівають один раз;
* під час засіву сторонній записувач бере замок за ≤ 5 с (засів пише частинами);
* «частинами» — не «або все, або нічого», але `масово` усередині лишається цілою транзакцією;
* перерахунок (публікація знеособлених атомів) при базі, зайнятій 20 с, завершується успішно — повтор цілої транзакції;
* записувач партій (`імпорт_довідника`) при зайнятій базі чекає й повторює;
* міграція схеми — лише коли версія нижча, з резервною копією;
* карта проблем: тимчасова зайнятість бази — повтор поля, а не «не оцінено»; стійка — карта не закріплюється.
"""
import os
import shutil
import sqlite3
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if КОРІНЬ not in sys.path:
    sys.path.insert(0, КОРІНЬ)

from app.core.довідники import api as A, сховище as С  # noqa: E402


def _тримати_замок(шлях, с, готово):
    """Сторонній записувач: BEGIN IMMEDIATE і тримати `с` секунд."""
    з = sqlite3.connect(шлях, timeout=30, isolation_level=None)
    з.execute("BEGIN IMMEDIATE")
    готово.set()
    time.sleep(с)
    з.execute("ROLLBACK")
    з.close()


class _Тека(unittest.TestCase):
    def setUp(self):
        self.тека = tempfile.mkdtemp(prefix="ff-старт-")
        self.шлях = С.шлях_загальної(self.тека)

    def tearDown(self):
        shutil.rmtree(self.тека, ignore_errors=True)


class Покажчик(_Тека):
    def setUp(self):
        super().setUp()
        self.с = С.Сховище(self.шлях, С.ЗАГАЛЬНА)
        self.дж = self.с.зберегти("джерела", {"назва": "Державний реєстр сортів 2025", "рік": "2025"})
        for н in ("Кукурудза на зерно", "Соя", "Пшениця озима", "Ріпак озимий"):
            self.с.зберегти("культури", {"назва": н}, [self.дж])

    def tearDown(self):
        self.с.закрити()
        super().tearDown()

    def _записи_покажчика(self):
        return (sorted(map(tuple, self.с.з.execute("SELECT * FROM ключі").fetchall())),
                sorted(map(tuple, self.с.з.execute("SELECT довідник, старий, ід FROM псевдоніми").fetchall())))

    def test_без_змін_транзакції_запису_немає(self):
        інструкції = []
        self.с.з.set_trace_callback(інструкції.append)
        self.assertEqual(self.с.оновити_покажчик("культури"), 0)
        self.с.з.set_trace_callback(None)
        self.assertFalse([і for і in інструкції if і.split()[0].upper() in ("BEGIN", "INSERT", "DELETE", "UPDATE")])

    def test_зі_зміною_той_самий_результат(self):
        """Ід запису змінено вручну (новий ключ засіву): ключ веде на запис, якого вже немає → покажчик і псевдонім
        оновлюються лише для нього, результат — як у повного проходу."""
        кук = self.с.знайти("культури", {"назва": "Кукурудза на зерно"})
        for т in ("записи", "запис_джерело", "історія", "редакції"):
            self.с.з.execute("UPDATE %s SET ід='культури-старийключ' WHERE ід=?" % т, (кук,))
        self.с.з.commit()
        self.assertEqual(self.с.оновити_покажчик("культури"), 1)
        після = self._записи_покажчика()
        # повний прохід старим способом на копії — той самий покажчик
        копія = os.path.join(self.тека, "копія.sqlite")
        ц = sqlite3.connect(копія)
        self.с.з.backup(ц)
        ц.close()
        з = С.Сховище(копія, С.ЗАГАЛЬНА)
        try:
            for р in з.з.execute("SELECT ід, дані FROM записи WHERE довідник='культури'").fetchall():
                import json
                з._покажчик("культури", р["ід"], json.loads(р["дані"]), С._зараз())
            з.з.commit()
            self.assertEqual(після[0], sorted(map(tuple, з.з.execute("SELECT * FROM ключі").fetchall())))
            self.assertEqual(після[1], sorted(map(tuple, з.з.execute("SELECT довідник, старий, ід FROM псевдоніми"))))
        finally:
            з.закрити()
        self.assertEqual(self.с.знайти("культури", {"назва": "Кукурудза на зерно"}), "культури-старийключ")
        self.assertEqual(self.с.оновити_покажчик("культури"), 0)


class Засів(_Тека):
    """Засів справжнім знімком засіву програми у тимчасову базу."""

    def test_засів_один_на_процес(self):
        з = A.загальна(self.тека)          # перший засів
        з.закрити()
        with open(os.path.join(self.тека, "_база_знань", "засів.sha256"), "w", encoding="utf-8") as ф:
            ф.write("інший знімок\n")       # новий код — новий знімок засіву
        лічба = []
        справжній = A._засіяти

        def _лічити(*а, **к):
            лічба.append(threading.current_thread().name)
            time.sleep(0.3)
            return справжній(*а, **к)

        помилки = []

        def відкрити():
            try:
                A.загальна(self.тека).закрити()
            except Exception as п:  # noqa: BLE001
                помилки.append(п)

        with mock.patch.object(A, "_засіяти", _лічити):
            потоки = [threading.Thread(target=відкрити, name="потік-%d" % і) for і in range(6)]
            for п in потоки:
                п.start()
            for п in потоки:
                п.join(120)
        self.assertEqual(помилки, [])
        self.assertEqual(len(лічба), 1, лічба)
        with open(os.path.join(self.тека, "_база_знань", "засів.sha256"), encoding="utf-8") as ф:
            self.assertEqual(ф.read().strip(), A.відбиток_засіву())

    def test_записувач_під_час_засіву_за_5_с(self):
        """Старт після оновлення коду: база наповнена, знімок засіву новий, і випуск кухні треба покласти заново
        (позначку редакції прибрано) — засів іде цілим, а сторонній записувач щокілька десятих секунди бере замок,
        чекаючи не довше 5 с."""
        A.загальна(self.тека).закрити()
        with open(os.path.join(self.тека, "_база_знань", "засів.sha256"), "w", encoding="utf-8") as ф:
            ф.write("інший знімок\n")
        з = sqlite3.connect(self.шлях)
        try:
            з.execute("DELETE FROM випуски_кухні")
            з.commit()
        except sqlite3.OperationalError:
            pass                          # засів без випуску кухні
        finally:
            з.close()
        готово = threading.Event()
        результати = []

        def записувач():
            while not готово.is_set():
                т = time.time()
                з = sqlite3.connect(self.шлях, timeout=5.0, isolation_level=None)
                try:
                    з.execute("BEGIN IMMEDIATE")
                    з.execute("ROLLBACK")
                    результати.append(("ок", time.time() - т))
                except sqlite3.OperationalError as п:
                    результати.append((str(п), time.time() - т))
                finally:
                    з.close()
                time.sleep(0.2)

        потік = threading.Thread(target=записувач)
        потік.start()
        try:
            т0 = time.time()
            A.загальна(self.тека).закрити()
            тривало = time.time() - т0
        finally:
            готово.set()
            потік.join(30)
        self.assertTrue(результати)
        невдалі = [р for р in результати if р[0] != "ок"]
        self.assertEqual(невдалі, [], "засів %.1f с" % тривало)
        self.assertLessEqual(max(р[1] for р in результати), 5.0)


class ВипускКухніЦілим(_Тека):
    """Рецензія 09.11, блокер 1: випуск кухні (усі його довідники й позначка редакції) лягає однією транзакцією —
    збій на будь-якому довіднику випуску не лишає суміші редакцій для читачів, що відкривають базу напряму."""

    def test_збій_посередині_випуску_нічого_не_лишає(self):
        from app.core.довідники import засів as З, випуск_кухні as В
        маніфест = З._маніфест_кухні(З.ТЕКА)
        if not маніфест:
            self.skipTest("у засіві немає випуску кухні")
        с = С.Сховище(self.шлях, С.ЗАГАЛЬНА)
        справжній = З._кухня_з_випуску
        виклики = []

        def збій_на_третьому(с_, довідник, *а, **к):
            виклики.append(довідник)
            if len(виклики) == 3:
                raise RuntimeError("збій посередині випуску (перевірка)")
            return справжній(с_, довідник, *а, **к)

        try:
            with mock.patch.object(З, "_кухня_з_випуску", збій_на_третьому):
                with self.assertRaises(RuntimeError):
                    З.завантажити(с)
            self.assertEqual(len(виклики), 3)
            self.assertEqual({д: с.кількість(д, з_архівом=True) for д in виклики[:2]}, {д: 0 for д in виклики[:2]})
            self.assertIsNone(В.редакція_кухні(с))
            # повторний засів після збою — увесь випуск і позначка редакції
            З.завантажити(с)
            self.assertTrue(all(с.кількість(д, з_архівом=True) for д in виклики[:2]))
            self.assertEqual((В.редакція_кухні(с) or {}).get("редакція"), маніфест["редакція"])
        finally:
            с.закрити()

    def test_повторний_засів_без_замка_запису(self):
        """Засів, що вже весь у базі (старт після оновлення коду без нової кухні), не відкриває транзакції запису."""
        from app.core.довідники import засів as З
        с = С.Сховище(self.шлях, С.ЗАГАЛЬНА)
        try:
            З.завантажити(с)
            інструкції = []
            с.з.set_trace_callback(інструкції.append)
            З.завантажити(с)
            с.з.set_trace_callback(None)
            self.assertEqual([і for і in інструкції if і.split()[0].upper() in ("BEGIN", "INSERT", "UPDATE", "DELETE")],
                             [])
        finally:
            с.закрити()


class Частинами(_Тека):
    def setUp(self):
        super().setUp()
        self.с = С.Сховище(self.шлях, С.ЗАГАЛЬНА)
        self.дж = self.с.зберегти("джерела", {"назва": "Джерело", "рік": "2025"})

    def tearDown(self):
        self.с.закрити()
        super().tearDown()

    def test_частини_закриваються_за_межею(self):
        коміти = []
        with self.с.частинами(межа_с=0.0):
            for н in ("А", "Б", "В"):
                self.с.зберегти("культури", {"назва": н}, [self.дж])
                коміти.append(self.с.з.in_transaction)
        self.assertEqual(коміти, [False, False, False])   # межа 0 — кожен запис окремою частиною
        self.assertEqual(self.с.кількість("культури"), 3)

    def test_збій_відкочує_лише_поточну_частину(self):
        with self.assertRaises(С.ПомилкаЗапису):
            with self.с.частинами(межа_с=0.0):
                self.с.зберегти("культури", {"назва": "А"}, [self.дж])
                self.с.зберегти("культури", {"назва": "Б"})          # без джерела — помилка
        self.assertEqual(self.с.кількість("культури"), 1)

    def test_масово_всередині_ціле(self):
        with self.assertRaises(С.ПомилкаЗапису):
            with self.с.частинами(межа_с=10.0):
                self.с.зберегти("культури", {"назва": "А"}, [self.дж])
                with self.с.масово():
                    self.с.зберегти("культури", {"назва": "Б"}, [self.дж])
                    self.с.зберегти("культури", {"назва": "В"})      # без джерела — увесь пакет відкочено
        # «А» — у частині, закритій перед пакетом; «Б» відкочено разом із пакетом
        self.assertEqual(sorted(р["дані"]["назва"] for р in self.с.записи("культури")), ["А"])


class ПовторЗайнятої(_Тека):
    def test_перерахунок_при_зайнятій_20_с(self):
        """Публікація знеособлених атомів (крок перерахунку, що пише в базу знань) при базі, яку інший записувач
        тримає 20 с: спроба чекає замка (ЦЗ-4, до 30 с) і повторюється цілою — перерахунок не падає."""
        from app.core.атоми import знеособлення as ЗО
        A.загальна(self.тека).закрити()
        готово = threading.Event()
        тримач = threading.Thread(target=_тримати_замок, args=(self.шлях, 20.0, готово))
        тримач.start()
        готово.wait(10)
        т0 = time.time()
        try:
            with mock.patch.object(С, "ЧЕКАТИ_С", 4.0), mock.patch.object(С, "СПРОБ_ЗАПИСУ", 1), \
                    mock.patch.object(С, "ПАУЗА_ЗАЙНЯТОЇ_С", 1.0), mock.patch.object(С, "ПОВТОРІВ_ЗАЙНЯТОЇ", 10):
                р = С.повторювати_при_зайнятій(lambda: ЗО.опублікувати(self.тека))
        finally:
            тримач.join(60)
        self.assertEqual(р["проблеми"], [])
        self.assertGreaterEqual(time.time() - т0, 15.0)   # справді чекала, а не проскочила
        з = С.Сховище(self.шлях, С.ЗАГАЛЬНА)
        try:
            self.assertTrue(з.запис(С.ДЖЕРЕЛА, С.ідентифікатор(С.ДЖЕРЕЛА, ЗО.ДЖЕРЕЛО)))
        finally:
            з.закрити()

    def test_публікація_закриває_зʼєднання_на_винятку(self):
        """Рецензія п. 7: `опублікувати` без переданої бази закриває своє зʼєднання й тоді, коли запис упав (кожен
        повтор при зайнятій базі інакше лишав би відкрите зʼєднання)."""
        from app.core.атоми import знеособлення as ЗО
        A.загальна(self.тека).закрити()
        відкриті = []
        справжня = A.загальна

        def загальна(корінь):
            с = справжня(корінь)
            відкриті.append(с)
            return с

        def збій(*а, **к):
            raise С.БазаЗайнята(["база довідників зайнята"])
        with mock.patch.object(A, "загальна", загальна), \
                mock.patch.object(ЗО, "зібрати", lambda корінь: ([], {})), \
                mock.patch.object(ЗО, "перевірити", lambda *а: []), \
                mock.patch.object(С.Сховище, "зберегти", збій):
            with self.assertRaises(С.БазаЗайнята):
                ЗО.опублікувати(self.тека)
        self.assertEqual(len(відкриті), 1)
        with self.assertRaises(sqlite3.ProgrammingError):
            відкриті[0].з.execute("SELECT 1")

    def test_перерахунок_кличе_повтор(self):
        """`індекс_атомів` публікує знеособлені атоми через повтор при зайнятій базі."""
        import inspect
        from app.core.атоми import перерахунок as ПР
        self.assertIn("повторювати_при_зайнятій(lambda: ЗО.опублікувати", inspect.getsource(ПР.індекс_атомів))

    def test_повтор_не_ковтає_інших_помилок(self):
        лічба = []

        def дія():
            лічба.append(1)
            raise С.ПомилкаЗапису(["запис без жодного джерела зберегти не можна"])

        with self.assertRaises(С.ПомилкаЗапису):
            С.повторювати_при_зайнятій(дія, спати=lambda с: None)
        self.assertEqual(len(лічба), 1)

    def test_вичерпано_спроби_база_зайнята(self):
        лічба = []

        def дія():
            лічба.append(1)
            raise sqlite3.OperationalError("database is locked")

        with self.assertRaises(С.БазаЗайнята):
            С.повторювати_при_зайнятій(дія, спроб=3, спати=lambda с: None)
        self.assertEqual(len(лічба), 3)

    def test_повтор_лише_на_верхньому_рівні(self):
        """Рецензія п. 2: вкладений повтор (засів у `загальна` всередині публікації перерахунку) не множить спроб."""
        внутрішні = []

        def внутрішня():
            внутрішні.append(1)
            raise С.БазаЗайнята(["база довідників зайнята"])

        with self.assertRaises(С.БазаЗайнята):
            С.повторювати_при_зайнятій(lambda: С.повторювати_при_зайнятій(внутрішня, спати=lambda с: None),
                                       спроб=5, спати=lambda с: None)
        self.assertEqual(len(внутрішні), 5)

    def test_загальна_межа_часу(self):
        лічба = []

        def дія():
            лічба.append(1)
            raise sqlite3.OperationalError("database is locked")

        т0 = time.time()
        with self.assertRaises(С.БазаЗайнята):
            С.повторювати_при_зайнятій(дія, спроб=1000, пауза_с=0.05, межа_с=0.3)
        self.assertLess(time.time() - т0, 2.0)
        self.assertLess(len(лічба), 1000)

    def test_записувач_партій_повторює(self):
        """`імпорт_довідника` пише через повтор: база зайнята 6 с при очікуванні 2 с — запис усе одно лягає."""
        import importlib.util
        шлях_ = os.path.join(КОРІНЬ, "перевірки", "імпорт_довідника.py")
        spec = importlib.util.spec_from_file_location("імпорт_довідника_тест", шлях_)
        м = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(м)
        A.загальна(self.тека).закрити()
        csv = os.path.join(self.тека, "культури.csv")
        with open(csv, "w", encoding="utf-8-sig") as ф:
            ф.write("назва\nКультура перевірки стійкості\n")
        готово = threading.Event()
        тримач = threading.Thread(target=_тримати_замок, args=(self.шлях, 6.0, готово))
        тримач.start()
        готово.wait(10)
        try:
            with mock.patch.object(С, "ЧЕКАТИ_С", 1.0), mock.patch.object(С, "СПРОБ_ЗАПИСУ", 1), \
                    mock.patch.object(С, "ПАУЗА_ЗАЙНЯТОЇ_С", 1.0), mock.patch.object(С, "ПОВТОРІВ_ЗАЙНЯТОЇ", 20), \
                    mock.patch("sys.stdout"):
                код = м.головне(["--довідник", "культури", "--файл", csv, "--джерело", "Перевірка стійкості старту", "--корінь", self.тека,
                                 "--записати"])
        finally:
            тримач.join(60)
        self.assertEqual(код, 0)
        з = С.Сховище(self.шлях, С.ЗАГАЛЬНА)
        try:
            self.assertTrue(з.знайти("культури", {"назва": "Культура перевірки стійкості"}))
        finally:
            з.закрити()


class ЗамокЗасіву(_Тека):
    def test_чекання_засіву_з_межею(self):
        """Рецензія п. 6: потік, що чекає чужого засіву, чекає не вічно — після межі `БазаЗайнята` (тимчасова; карта
        проблем і перерахунок її повторюють), відкрите сховище закрите."""
        вихід = {}
        відкриті = []
        справжнє = С.Сховище

        def сховище(*а, **к):
            с = справжнє(*а, **к)
            відкриті.append(с)
            return с

        def робота():
            т0 = time.monotonic()
            try:
                A.загальна(self.тека)
                вихід["помилка"] = None
            except Exception as п:  # noqa: BLE001
                вихід["помилка"] = п
            вихід["с"] = time.monotonic() - т0
        with mock.patch.object(A, "_треба_засів", lambda *а: True), \
                mock.patch.object(A, "_засіяти", lambda *а: None), \
                mock.patch.object(A.С, "Сховище", сховище), \
                mock.patch.object(A, "МЕЖА_ЗАМКА_ЗАСІВУ_С", 0.2, create=True):
            A._ЗАМОК_ЗАСІВУ.acquire()
            потік = threading.Thread(target=робота, daemon=True)
            try:
                потік.start()
                потік.join(5)
                завис = потік.is_alive()
            finally:
                A._ЗАМОК_ЗАСІВУ.release()
                потік.join(5)
        self.assertFalse(завис, "чекання засіву без межі часу")
        self.assertIsInstance(вихід["помилка"], С.БазаЗайнята)
        self.assertLess(вихід["с"], 3.0)
        for с in відкриті:
            with self.assertRaises(sqlite3.ProgrammingError):
                с.з.execute("SELECT 1")


class Міграція(_Тека):
    def test_лише_коли_версія_нижча_з_резервною_копією(self):
        с = С.Сховище(self.шлях, С.ЗАГАЛЬНА)
        дж = с.зберегти("джерела", {"назва": "Джерело", "рік": "2025"})
        с.зберегти("культури", {"назва": "Соя"}, [дж])
        с.закрити()
        копія = "%s.до_міграції_v%d" % (self.шлях, С.ВЕРСІЯ_СХОВИЩА)
        self.assertFalse(os.path.exists(копія))            # звичайне відкриття не мігрує й копій не робить
        з = sqlite3.connect(self.шлях)
        з.execute("PRAGMA user_version=1")
        з.commit()
        з.close()
        с = С.Сховище(self.шлях, С.ЗАГАЛЬНА)
        try:
            self.assertEqual(с.з.execute("PRAGMA user_version").fetchone()[0], С.ВЕРСІЯ_СХОВИЩА)
            self.assertFalse(с.з.in_transaction)
        finally:
            с.закрити()
        self.assertTrue(os.path.exists(копія))
        к = sqlite3.connect(копія)
        try:
            self.assertEqual(к.execute("PRAGMA user_version").fetchone()[0], 1)
            self.assertEqual(к.execute("SELECT COUNT(*) FROM записи").fetchone()[0], 2)
        finally:
            к.close()

    def _стара_база(self):
        с = С.Сховище(self.шлях, С.ЗАГАЛЬНА)
        дж = с.зберегти("джерела", {"назва": "Джерело", "рік": "2025"})
        с.зберегти("культури", {"назва": "Соя"}, [дж])
        с.закрити()
        з = sqlite3.connect(self.шлях)
        з.execute("PRAGMA user_version=1")
        з.commit()
        з.close()

    def test_новіша_версія_лише_читання(self):
        """Рецензія п. 5: база новішої версії схеми відкривається лише на читання; запис — зрозуміла помилка, база не
        змінюється; засів у таку базу не йде."""
        с = С.Сховище(self.шлях, С.ЗАГАЛЬНА)
        с.зберегти("культури", {"назва": "Соя"}, [с.зберегти("джерела", {"назва": "Джерело", "рік": "2025"})])
        с.закрити()
        з = sqlite3.connect(self.шлях)
        з.execute("PRAGMA user_version=%d" % (С.ВЕРСІЯ_СХОВИЩА + 1))
        з.commit()
        з.close()
        с = С.Сховище(self.шлях, С.ЗАГАЛЬНА)
        try:
            self.assertTrue(с.лише_читання)
            self.assertEqual(с.кількість("культури"), 1)
            with self.assertRaises(С.ПомилкаЗапису) as п:
                с.зберегти("культури", {"назва": "Ріпак озимий"})
            self.assertNotIsInstance(п.exception, С.БазаЗайнята)
            with self.assertRaises(sqlite3.OperationalError):
                с.з.execute("DELETE FROM записи")
        finally:
            с.закрити()
        к = sqlite3.connect(self.шлях)
        try:
            self.assertEqual(к.execute("PRAGMA user_version").fetchone()[0], С.ВЕРСІЯ_СХОВИЩА + 1)
            self.assertEqual(к.execute("SELECT COUNT(*) FROM записи WHERE довідник='культури'").fetchone()[0], 1)
        finally:
            к.close()
        засіви = []
        with mock.patch.object(A, "_засіяти", lambda *а: засіви.append(1)):
            з = A.загальна(self.тека)
        try:
            self.assertTrue(з.лише_читання)
            self.assertEqual(засіви, [])
        finally:
            з.закрити()

    def test_резервна_копія_під_замком(self):
        """Рецензія п. 5: резервна копія (`.частина` → копія) робиться вже під замком запису міграції — інший
        записувач у цей час замка не дістає, і копія — точно той стан, з якого мігрують."""
        self._стара_база()
        вільно = []
        справжній = shutil.move

        def переміщення(звідки, куди):
            з = sqlite3.connect(self.шлях, timeout=0.1, isolation_level=None)
            try:
                з.execute("BEGIN IMMEDIATE")
                з.execute("ROLLBACK")
                вільно.append(True)
            except sqlite3.OperationalError:
                вільно.append(False)
            finally:
                з.close()
            return справжній(звідки, куди)
        with mock.patch.object(С.shutil, "move", переміщення):
            с = С.Сховище(self.шлях, С.ЗАГАЛЬНА)
        с.закрити()
        self.assertEqual(вільно, [False])
        self.assertTrue(os.path.exists("%s.до_міграції_v%d" % (self.шлях, С.ВЕРСІЯ_СХОВИЩА)))
        self.assertFalse([ф for ф in os.listdir(self.тека) if ф.endswith(".частина")])

    def test_зʼєднання_закрите_коли_міграція_впала(self):
        """Рецензія п. 5: міграція впала — жодне зʼєднання сховища не лишається відкритим; база на старій версії."""
        self._стара_база()
        зʼєднання = []
        справжнє = sqlite3.connect

        def відкрити(*а, **к):
            з = справжнє(*а, **к)
            зʼєднання.append(з)
            return з

        def збій(*а, **к):
            raise RuntimeError("збій міграції")
        with mock.patch.object(С.sqlite3, "connect", відкрити), \
                mock.patch.object(С.Сховище, "_мігрувати_під_замком", збій):
            with self.assertRaises(RuntimeError):
                С.Сховище(self.шлях, С.ЗАГАЛЬНА)
        self.assertTrue(зʼєднання)
        for з in зʼєднання:
            with self.assertRaises(sqlite3.ProgrammingError):
                з.execute("SELECT 1")
        к = sqlite3.connect(self.шлях)
        try:
            self.assertEqual(к.execute("PRAGMA user_version").fetchone()[0], 1)
        finally:
            к.close()


class КартаПроблем(unittest.TestCase):
    """Тимчасова зайнятість бази у «Факторі поля» — повтор поля, а не «не оцінено» (синтетичне господарство)."""

    def setUp(self):
        from app.core import проблеми_полів as ПП
        sys.path.insert(0, os.path.join(КОРІНЬ, "перевірки"))
        import test_проблеми_полів as ТП
        self.ПП, self.ТП = ПП, ТП
        self.виклики = {}

    def _фактор(self, зайнятих):
        def фактор(корінь, поле, господарство):
            н = self.виклики[поле] = self.виклики.get(поле, 0) + 1
            if поле == "поле_1" and н <= зайнятих:
                return {"є": False, "поле": поле, "стан": "FIELD_SCREEN_FAILED",
                        "чому": "OperationalError: database is locked"}
            return self.ТП._фактор(корінь, поле, господарство)
        return фактор

    def _зібрати(self, зайнятих, зайняті=None):
        with mock.patch("app.core.catalog.Картотека", self.ТП._Картотека), \
                mock.patch("app.core.напрями.api.фактор_поля", self._фактор(зайнятих)), \
                mock.patch.object(self.ПП, "ПАУЗИ_ЗАЙНЯТОЇ_С", (0.0, 0.0, 0.0)):
            return self.ПП.проблеми_господарства("корінь_тест", self.ТП.ГОСП, зайняті=зайняті)

    def test_повтор_поля_без_не_оцінено(self):
        зайняті = []
        р = self._зібрати(зайнятих=2, зайняті=зайняті)
        поле = next(п for п in р["поля"] if п["поле"] == "поле_1")
        self.assertEqual(self.виклики["поле_1"], 3)
        self.assertEqual(зайняті, [])
        self.assertFalse([п for п in поле["проблеми"] if "locked" in str(п.get("причина"))])
        еталон = self._еталон()
        self.assertEqual(поле, next(п for п in еталон["поля"] if п["поле"] == "поле_1"))

    def test_після_першого_зайнятого_решта_без_пауз(self):
        """Рецензія п. 2: перше поле впало на зайнятій базі й після повторів — решту полів позначено «зайнято» одразу,
        «Фактор поля» для них не кличеться й пауз немає."""
        паузи = []
        зайняті = []
        with mock.patch("app.core.catalog.Картотека", self.ТП._Картотека), \
                mock.patch("app.core.напрями.api.фактор_поля", self._фактор(зайнятих=100)), \
                mock.patch.object(self.ПП, "ПАУЗИ_ЗАЙНЯТОЇ_С", (0.0, 0.0)), \
                mock.patch("time.sleep", паузи.append):
            р = self.ПП.проблеми_господарства("корінь_тест", self.ТП.ГОСП, зайняті=зайняті)
        self.assertEqual(self.виклики, {"поле_1": 3})
        self.assertEqual(зайняті, ["поле_1", "поле_2", "поле_3"])
        self.assertEqual(len(р["поля"]), 3)

    def _еталон(self):
        with mock.patch("app.core.catalog.Картотека", self.ТП._Картотека), \
                mock.patch("app.core.напрями.api.фактор_поля", self.ТП._фактор):
            return self.ПП.проблеми_господарства("корінь_тест", self.ТП.ГОСП)

    def test_стійка_зайнятість_не_закріплюється(self):
        ПП = self.ПП
        ключ = ("корінь_тест", self.ТП.ГОСП, None)
        for к in list(ПП._КЕШ):
            if к[:3] == ключ:
                ПП._КЕШ.pop(к)
        with mock.patch("app.core.catalog.Картотека", self.ТП._Картотека), \
                mock.patch("app.core.напрями.api.фактор_поля", self._фактор(зайнятих=100)), \
                mock.patch.object(ПП, "ПАУЗИ_ЗАЙНЯТОЇ_С", (0.0,)), \
                mock.patch.object(ПП, "_відбиток", lambda *а: "відбиток"):
            self.assertFalse(ПП.проблеми_у_фоні(*ключ).get("готово"))
            ПП._ЗБИРАЄТЬСЯ[ключ].join(30)
            self.assertEqual(ПП._КЕШ[ключ][0], "відбиток" + ПП.ТИМЧАСОВО)   # не закріплено
            р = ПП.проблеми_у_фоні(*ключ)                                   # віддає, але збирає знову
            self.assertTrue(р.get("готово"))
            ПП._ЗБИРАЄТЬСЯ[ключ].join(30)
        with mock.patch("app.core.catalog.Картотека", self.ТП._Картотека), \
                mock.patch("app.core.напрями.api.фактор_поля", self.ТП._фактор), \
                mock.patch.object(ПП, "_відбиток", lambda *а: "відбиток"):
            ПП.проблеми_у_фоні(*ключ)                                       # база звільнилась — повна карта
            ПП._ЗБИРАЄТЬСЯ[ключ].join(30)
            self.assertEqual(ПП._КЕШ[ключ][0], "відбиток")
            р = ПП.проблеми_у_фоні(*ключ)
        поле = next(п for п in р["поля"] if п["поле"] == "поле_1")
        self.assertFalse([п for п in поле["проблеми"] if "locked" in str(п.get("причина"))])
        for к in list(ПП._КЕШ):
            if к[:3] == ключ:
                ПП._КЕШ.pop(к)

    def test_тимчасова_карта_з_ознакою(self):
        """Рецензія п. 3: карта, зібрана на зайнятій базі, — `готово` з ознакою `тимчасово` (клієнт опитує далі);
        реєстр причин віддає ту саму тимчасову карту з тією самою ознакою, а не скидає її й не починає збирати наново."""
        ПП = self.ПП
        ключ = ("корінь_тест_п3", self.ТП.ГОСП, None)

        def чисто():
            for к in list(ПП._КЕШ):
                if к[:3] == ключ:
                    ПП._КЕШ.pop(к)
        чисто()
        try:
            with mock.patch("app.core.catalog.Картотека", self.ТП._Картотека), \
                    mock.patch("app.core.напрями.api.фактор_поля", self._фактор(зайнятих=100)), \
                    mock.patch.object(ПП, "ПАУЗИ_ЗАЙНЯТОЇ_С", (0.0,)), \
                    mock.patch.object(ПП, "_відбиток", lambda *а: "відбиток"):
                ПП.проблеми_у_фоні(*ключ)
                ПП._ЗБИРАЄТЬСЯ[ключ].join(30)
                р = ПП.проблеми_у_фоні(*ключ)
                self.assertTrue(р.get("готово"))
                self.assertIs(р.get("тимчасово"), True)
                ПП._ЗБИРАЄТЬСЯ[ключ].join(30)
                пр = ПП.причини_у_фоні(*ключ)
                self.assertTrue(пр.get("готово"), пр)
                self.assertIs(пр.get("тимчасово"), True)
                self.assertEqual(set(пр["поля"]), {п["поле"] for п in р["поля"]})
                ПП._ЗБИРАЄТЬСЯ[ключ].join(30)
            with mock.patch("app.core.catalog.Картотека", self.ТП._Картотека), \
                    mock.patch("app.core.напрями.api.фактор_поля", self.ТП._фактор), \
                    mock.patch.object(ПП, "_відбиток", lambda *а: "відбиток"):
                ПП.проблеми_у_фоні(*ключ)
                ПП._ЗБИРАЄТЬСЯ[ключ].join(30)
                р = ПП.проблеми_у_фоні(*ключ)
                self.assertTrue(р.get("готово"))
                self.assertFalse(р.get("тимчасово"))
                пр = ПП.причини_у_фоні(*ключ)
                self.assertTrue(пр.get("готово"))
                self.assertFalse(пр.get("тимчасово"))
        finally:
            чисто()


class ФакторПоляЗайнятість(unittest.TestCase):
    """Рецензія п. 4: зайнята база в допоміжному шарі «Фактора поля» (ціни, довідники) не гаситься мовчки — відповідь
    несе службову ознаку `зайнято`, і карта проблем її бачить (повтор поля, карта не закріплюється)."""

    ДОПОМІЖНІ = ("_живлення_по_зонах", "_ротація_з_історії", "_захист_і_обробіток", "_гібрид_з_полів",
                 "_модель_строку", "_джерела")

    def _зібрати(self, падає, помилка):
        from app.core.напрями import api as НА
        from app.core import кабінет as КБ

        def поле(*а, **к):
            return {"є": True, "поле": "п1", "знімок": "з1",
                    "екран_03": {"farm": "г1", "atoms_projection": {"field_screen": {"cards_by_season": {"2025|соя": []}}}}}

        def збій(*а, **к):
            raise помилка
        латки = [mock.patch.object(НА, "поле", поле), mock.patch.object(НА, "_врожаї_поля", lambda *а: {}),
                 mock.patch.object(НА, "_лог", lambda *а: None),
                 mock.patch.object(КБ, "прочитати", lambda *а: {"правила": []})]
        латки += [mock.patch.object(НА, і, збій if і == падає else (lambda *а, **к: None)) for і in self.ДОПОМІЖНІ]
        for л in латки:
            л.start()
        try:
            return НА.фактор_поля("корінь", "п1", "г1")
        finally:
            for л in латки:
                л.stop()

    def test_зайнятість_допоміжного_шару_видно(self):
        from app.core import проблеми_полів as ПП
        for помилка in (sqlite3.OperationalError("database is locked"), С.БазаЗайнята(["база довідників зайнята"])):
            в = self._зібрати("_живлення_по_зонах", помилка)
            self.assertTrue(в["є"])
            self.assertTrue(в.get("зайнято"), в)
            self.assertTrue(ПП._зайнята_база(в))

    def test_інша_помилка_як_раніше(self):
        from app.core import проблеми_полів as ПП
        в = self._зібрати("_джерела", KeyError("x"))
        self.assertTrue(в["є"])
        self.assertNotIn("зайнято", в)
        self.assertFalse(ПП._зайнята_база(в))

    def test_зайнятість_екрана_поля(self):
        """`ДА.загальна` зайнята під час збирання екрана поля — `field_screen` з ознакою, відповідь `зайнято`."""
        from app.core.напрями import api as НА
        from app.core.довідники import api as ДА
        from app.core.атоми import полиці as ПЛ, перерахунок as ПР, висновки_фактора as ВФ

        def зайнята(*а):
            raise С.БазаЗайнята(["база довідників зайнята іншим записом довше, ніж 60 с"])
        with mock.patch.object(ПР, "картки_компаса", lambda *а: {}), \
                mock.patch.object(ВФ, "з_кошика", lambda *а: {"atoms": [], "interpretations": [], "denominator": {}}), \
                mock.patch.object(ПЛ, "проєкція", lambda *а: {}), \
                mock.patch.object(ПР, "стан", lambda *а: {}), \
                mock.patch.object(ДА, "загальна", зайнята):
            пр = НА._проєкція_атомів("корінь", {"farm": "г1"}, {"canonical_field_id": "п1"})
        self.assertEqual(пр["field_screen"]["state"], "FIELD_SCREEN_FAILED")
        self.assertTrue(пр["field_screen"].get("зайнято"))


if __name__ == "__main__":
    unittest.main()
