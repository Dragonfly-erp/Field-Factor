# -*- coding: utf-8 -*-
"""Цілісність запису даних господарства · тести-сценарії гілки плану (ЦЗ-1…ЦЗ-3, 08.11.2026).

ЦЗ-1 · відновлення лише в записувача:
  Т1 читач журналу посеред прийому → прийом без помилки, ревізія є, значення в полі є;
  Т2 збій посеред запису → поле як до пакета, ревізії немає;
  Т3 збій і перезапуск → після запуску поле як до пакета, записки немає.

Усе — у тимчасовій теці на синтетичному господарстві; даних господарств не читає.
"""
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, КОРІНЬ)

from app.core import history, зміни_даних as ЗД  # noqa: E402


class Основа(unittest.TestCase):
    def setUp(self):
        self.т = tempfile.mkdtemp(prefix="ff_запис_")
        self.тека_г = os.path.join(self.т, "господарство")
        self.поле = os.path.join(self.тека_г, "поле_1")
        history.записати(self.поле, "загальне", 2025, {"культура": "Кукурудза", "урожай_т_га": 7.9})

    def tearDown(self):
        shutil.rmtree(self.т, ignore_errors=True)

    def пакет(self, урожай, рік=2025, поле=None):
        return ЗД.скласти("господарство", [ЗД.пропозиція("поле_1", поле or self.поле, "загальне", рік,
                                                           {"урожай_т_га": урожай})],
                          режим="уточнити", джерело={"вид": "вручну", "назва": "тест"})

    def урожай(self, рік=2025):
        return ((history.блок(self.поле, "загальне").get("роки") or {}).get(str(рік)) or {}).get("урожай_т_га")

    def аварія(self, урожай):
        """Процес «помер» після запису історії: ні журналу, ні відкату, записка на диску."""
        def смерть(*_):
            raise SystemExit("аварія процесу")
        with mock.patch.object(ЗД, "_писати_журнал", side_effect=смерть), \
                mock.patch.object(ЗД, "_відновити", side_effect=lambda намір: None), \
                mock.patch.object(ЗД, "_прибрати", side_effect=lambda шлях: None):
            with self.assertRaises(SystemExit):
                ЗД.прийняти(self.тека_г, self.пакет(урожай))


class ЦЗ1ВідновленняЛишеВЗаписувача(Основа):
    def test_Т1_читач_посеред_прийому(self):
        """Екран із «дані станом на» читає журнал саме між записом історії й журналу."""
        справжнє = history.записати
        бачили = []

        def записати_і_дати_читачу(*а, **к):
            р = справжнє(*а, **к)
            бачили.append((ЗД.дата_останньої_зміни(self.тека_г), ЗД.голова(self.тека_г),
                           len(ЗД.журнал(self.тека_г)["ревізії"])))
            return р
        with mock.patch.object(history, "записати", записати_і_дати_читачу):
            ревізія = ЗД.прийняти(self.тека_г, self.пакет(8.4))
        self.assertEqual(бачили, [(None, 0, 0)], "читач бачив журнал до ревізії й нічого не відкотив")
        self.assertEqual(ревізія["номер"], 1)
        self.assertEqual([р["номер"] for р in ЗД.журнал(self.тека_г)["ревізії"]], [1])
        self.assertEqual(self.урожай(), 8.4, "прийняте значення лишилось у полі")
        self.assertFalse(os.path.exists(ЗД._шлях_наміру(self.тека_г)))

    def test_Т1_читач_із_записом_наміру_на_диску(self):
        """Записка на диску й живий прийом: читання журналу записки не торкається."""
        справжнє = history.записати

        def записати_і_перевірити(*а, **к):
            р = справжнє(*а, **к)
            self.assertTrue(os.path.exists(ЗД._шлях_наміру(self.тека_г)))
            ЗД.журнал(self.тека_г)
            ЗД.повтор_файла(self.тека_г, "ab" * 32)
            self.assertTrue(os.path.exists(ЗД._шлях_наміру(self.тека_г)), "читач записки не прибрав")
            return р
        with mock.patch.object(history, "записати", записати_і_перевірити):
            ЗД.прийняти(self.тека_г, self.пакет(8.6))
        self.assertEqual(self.урожай(), 8.6)

    def test_Т2_збій_посеред_запису(self):
        with mock.patch.object(ЗД, "_писати_журнал", side_effect=RuntimeError("збій після запису історії")):
            with self.assertRaises(RuntimeError):
                ЗД.прийняти(self.тека_г, self.пакет(9.9))
        self.assertEqual(self.урожай(), 7.9, "поле як до пакета")
        self.assertEqual(ЗД.журнал(self.тека_г)["ревізії"], [], "ревізії немає")
        self.assertFalse(os.path.exists(ЗД._шлях_наміру(self.тека_г)))

    def test_Т2_збій_на_другому_полі_пакета(self):
        поле_2 = os.path.join(self.тека_г, "поле_2")
        history.записати(поле_2, "загальне", 2025, {"урожай_т_га": 5.0})
        пакет = ЗД.скласти("господарство", [
            ЗД.пропозиція("поле_1", self.поле, "загальне", 2025, {"урожай_т_га": 8.1}),
            ЗД.пропозиція("поле_2", поле_2, "загальне", 2025, {"урожай_т_га": 5.5})],
            режим="уточнити", джерело={"вид": "вручну"})
        справжнє, лічильник = history.записати, []

        def другий_падає(*а, **к):
            лічильник.append(1)
            if len(лічильник) == 2:
                raise OSError("диск зник на другому полі")
            return справжнє(*а, **к)
        with mock.patch.object(history, "записати", другий_падає):
            with self.assertRaises(OSError):
                ЗД.прийняти(self.тека_г, пакет)
        self.assertEqual(self.урожай(), 7.9, "перше поле відкочено")
        self.assertEqual(history.блок(поле_2, "загальне")["роки"]["2025"]["урожай_т_га"], 5.0)
        self.assertEqual(ЗД.голова(self.тека_г), 0)

    def test_Т3_збій_і_перезапуск(self):
        self.аварія(42.0)
        self.assertEqual(self.урожай(), 42.0)
        self.assertTrue(os.path.exists(ЗД._шлях_наміру(self.тека_г)))
        # До запуску читачі нічого не відкочують.
        self.assertIsNone(ЗД.дата_останньої_зміни(self.тека_г))
        self.assertTrue(os.path.exists(ЗД._шлях_наміру(self.тека_г)))
        # Запуск програми.
        self.assertEqual(ЗД.відновити_після_збою(self.т), {"господарство": "відкочено"})
        self.assertEqual(self.урожай(), 7.9, "поле як до пакета")
        self.assertFalse(os.path.exists(ЗД._шлях_наміру(self.тека_г)), "записки немає")
        self.assertEqual(ЗД.відновити_після_збою(self.т), {}, "повторний запуск нічого не робить")

    def test_Т3_журнал_уже_має_ревізію(self):
        """Аварія після запису журналу, до прибирання записки: зміна лишається, записка йде."""
        with mock.patch.object(ЗД, "_прибрати", side_effect=lambda шлях: None):
            ЗД.прийняти(self.тека_г, self.пакет(8.8))
        self.assertTrue(os.path.exists(ЗД._шлях_наміру(self.тека_г)))
        self.assertEqual(ЗД.відновити_після_збою(self.т), {"господарство": "завершено"})
        self.assertEqual(self.урожай(), 8.8)
        self.assertFalse(os.path.exists(ЗД._шлях_наміру(self.тека_г)))

    def test_Т3_новий_рік_відкочується_без_сліду(self):
        """Блок, якого до збою не було, після відкату не лишається."""
        def смерть(*_):
            raise SystemExit("аварія")
        with mock.patch.object(ЗД, "_писати_журнал", side_effect=смерть), \
                mock.patch.object(ЗД, "_відновити", side_effect=lambda намір: None), \
                mock.patch.object(ЗД, "_прибрати", side_effect=lambda шлях: None):
            with self.assertRaises(SystemExit):
                ЗД.прийняти(self.тека_г, self.пакет(6.0, рік=2026))
        self.assertEqual(self.урожай(2026), 6.0)
        ЗД.відновити_після_збою(self.т)
        self.assertNotIn("2026", history.блок(self.поле, "загальне")["роки"])
        self.assertEqual(self.урожай(), 7.9)

    def test_нечитаний_журнал_не_дає_відкату_прийнятого(self):
        """Записка лишилась, а журнал є, але не читається: це не «нуль ревізій» — відкату немає."""
        with mock.patch.object(ЗД, "_прибрати", side_effect=lambda шлях: None):
            ЗД.прийняти(self.тека_г, self.пакет(8.8))           # прийнято, записка лишилась
        with open(ЗД._шлях_журналу(self.тека_г), "a", encoding="utf-8") as ф:
            ф.write("зіпсовано")
        with self.assertRaises(ЗД.ПошкодженийЖурнал):
            ЗД.прийняти(self.тека_г, self.пакет(9.0))
        self.assertEqual(self.урожай(), 8.8, "прийняту зміну не відкочено")
        self.assertTrue(os.path.exists(ЗД._шлях_наміру(self.тека_г)), "записку не чіпано")
        підсумок = ЗД.відновити_після_збою(self.т)
        self.assertTrue(підсумок["господарство"].startswith("не довершено"))
        self.assertEqual(self.урожай(), 8.8)
        справжній = ЗД.журнал
        with mock.patch.object(ЗД, "журнал", side_effect=PermissionError("файл зайнятий")):
            with self.assertRaises(PermissionError):
                ЗД.довершити_намір(self.тека_г)
        self.assertEqual(self.урожай(), 8.8)
        self.assertIs(ЗД.журнал, справжній)

    def test_журнал_пишеться_з_fsync(self):
        виклики = []
        справжній = os.fsync
        with mock.patch.object(os, "fsync", side_effect=lambda fd: (виклики.append(fd), справжній(fd))):
            with mock.patch.object(history, "_записати", lambda шлях, дані: None):
                ЗД._писати_журнал(self.тека_г, {"ревізії": []})
        self.assertEqual(len(виклики), 1, "журнал скинуто на диск до заміни")


ДИТИНА = r"""
import os, sys, time
sys.path.insert(0, sys.argv[1])
from app.core import зміни_даних as ЗД
тека_г, поле, скільки, старт = sys.argv[2], sys.argv[3], int(sys.argv[4]), sys.argv[5]
while not os.path.exists(старт):
    time.sleep(0.005)
for і in range(скільки):
    п = ЗД.скласти("господарство", [ЗД.пропозиція(os.path.basename(поле), поле, "загальне", 1901 + і,
                                                   {"урожай_т_га": float(і) + 0.5})],
                   режим="уточнити", джерело={"вид": "вручну", "назва": "процес " + os.path.basename(поле)})
    ЗД.прийняти(тека_г, п, хто=os.path.basename(поле))
print("гаразд")
"""

ТРИМАТИ = r"""
import os, sys, time
sys.path.insert(0, sys.argv[1])
from app.core import зміни_даних as ЗД
with ЗД.замок_господарства(sys.argv[2]):
    open(sys.argv[3], "w").close()
    time.sleep(float(sys.argv[4]))
"""


class ЦЗ2ОдинЗаписувач(Основа):
    def процес(self, код, *арг):
        import subprocess
        return subprocess.Popen([sys.executable, "-X", "utf8", "-B", "-c", код, КОРІНЬ, *арг],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8")

    def перевірити_журнал(self, очікувано):
        ревізії = ЗД.журнал(self.тека_г)["ревізії"]
        self.assertEqual([р["номер"] for р in ревізії], list(range(1, очікувано + 1)),
                         "номери 1…N без пропусків і повторів")
        return ревізії

    def test_Т4_два_процеси_по_50_пакетів(self):
        поле_2 = os.path.join(self.тека_г, "поле_2")
        старт = os.path.join(self.т, "старт")
        діти = [self.процес(ДИТИНА, self.тека_г, п, "50", старт) for п in (self.поле, поле_2)]
        open(старт, "w").close()
        for д in діти:
            вивід, помилки = д.communicate(timeout=300)
            self.assertEqual(д.returncode, 0, помилки)
            self.assertIn("гаразд", вивід)
        ревізії = self.перевірити_журнал(100)
        self.assertEqual(sorted(р["хто"] for р in ревізії).count("поле_2"), 50)
        for п in (self.поле, поле_2):
            роки = history.блок(п, "загальне")["роки"]
            for і in range(50):
                self.assertEqual(роки[str(1901 + і)]["урожай_т_га"], float(і) + 0.5,
                                 "усі значення на місці: %s %d" % (os.path.basename(п), 1901 + і))
        self.assertFalse(os.path.exists(ЗД._шлях_наміру(self.тека_г)))

    def test_Т5_програма_й_інструмент_на_одній_теці(self):
        import threading
        поле_2 = os.path.join(self.тека_г, "поле_2")
        старт = os.path.join(self.т, "старт")
        інструмент = self.процес(ДИТИНА, self.тека_г, поле_2, "15", старт)
        збої = []

        def запит(і):          # потоки сервера програми
            try:
                ЗД.прийняти(self.тека_г, self.пакет(10.0 + і, рік=1801 + і), хто="програма")
            except Exception as п:  # noqa: BLE001
                збої.append(п)
        потоки = [threading.Thread(target=запит, args=(і,)) for і in range(15)]
        open(старт, "w").close()
        for п in потоки:
            п.start()
        for п in потоки:
            п.join(300)
        вивід, помилки = інструмент.communicate(timeout=300)
        self.assertEqual(інструмент.returncode, 0, помилки)
        self.assertEqual(збої, [], "жоден запис програми не впав")
        ревізії = self.перевірити_журнал(30)
        self.assertEqual(sum(1 for р in ревізії if р["хто"] == "програма"), 15)
        self.assertEqual(sum(1 for р in ревізії if р["хто"] == "поле_2"), 15)
        for і in range(15):
            self.assertEqual(self.урожай(1801 + і), 10.0 + і)

    def test_зайнятий_замок_нічого_не_пише(self):
        import time
        тримаю = os.path.join(self.т, "тримаю")
        інший = self.процес(ТРИМАТИ, self.тека_г, тримаю, "3")
        до = time.monotonic() + 30
        while not os.path.exists(тримаю) and time.monotonic() < до:
            time.sleep(0.01)
        self.assertTrue(os.path.exists(тримаю))
        with mock.patch.object(ЗД, "ЧЕКАТИ_ЗАМОК_С", 0.3):
            with self.assertRaises(ЗД.ЗаписЗайнятий) as збій:
                ЗД.прийняти(self.тека_г, self.пакет(1.0))
        self.assertEqual(збій.exception.відповідь()["гаразд"], False)
        self.assertIn("нічого не записано", збій.exception.відповідь()["помилка"])
        self.assertEqual(self.урожай(), 7.9)
        інший.communicate(timeout=60)
        ЗД.прийняти(self.тека_г, self.пакет(1.0))        # замок відпущено — запис іде
        self.assertEqual(self.урожай(), 1.0)

    def test_HTTP_запит_чекає_15_с_і_отримує_503(self):
        import time
        тримаю = os.path.join(self.т, "тримаю")
        інший = self.процес(ТРИМАТИ, self.тека_г, тримаю, "5")
        до = time.monotonic() + 30
        while not os.path.exists(тримаю) and time.monotonic() < до:
            time.sleep(0.01)
        self.assertEqual(ЗД.ЧЕКАТИ_ЗАМОК_HTTP_С, 15.0)
        with mock.patch.object(ЗД, "ЧЕКАТИ_ЗАМОК_HTTP_С", 0.3):
            старт = time.monotonic()
            with ЗД.умова_з_запиту({}, {}):
                with self.assertRaises(ЗД.ЗаписЗайнятий) as відмова:
                    ЗД.прийняти(self.тека_г, self.пакет(1.0))
            self.assertLess(time.monotonic() - старт, 3.0, "запит не чекає 300 с під глобальним замком")
        self.assertEqual(відмова.exception.код, 503)
        self.assertEqual(self.урожай(), 7.9)
        інший.communicate(timeout=60)

    def test_паспорт_поля_й_маніфест_станцій_під_тим_самим_замком(self):
        import time
        from app.core import погода_csv as ПС
        from app.core.catalog import Картотека
        к = Картотека(self.т)
        г = к.завести_господарство("Друге")
        п = к.завести_поле(г, "Поле")
        тека_г = os.path.join(self.т, г)
        тримаю = os.path.join(self.т, "тримаю2")
        інший = self.процес(ТРИМАТИ, тека_г, тримаю, "4")
        до = time.monotonic() + 30
        while not os.path.exists(тримаю) and time.monotonic() < до:
            time.sleep(0.01)
        файл = "Дата;Т сер (°C);Опади (мм)\n01.01.2025;-2,4;0,0\n02.01.2025;-1,7;2,4\n".encode("utf-8")
        with mock.patch.object(ЗД, "ЧЕКАТИ_ЗАМОК_С", 0.3):
            with self.assertRaises(ЗД.ЗаписЗайнятий):
                к.оновити_поле(г, п, {"рейтинг": 5})
            with self.assertRaises(ЗД.ЗаписЗайнятий):
                ПС.прийняти(self.т, г, файл, "п.csv", ПС.розпізнати(файл, "п.csv")["зіставлення"], "С", [п])
        self.assertNotEqual(к.паспорт_поля(г, п).get("рейтинг"), 5)
        інший.communicate(timeout=60)
        к.оновити_поле(г, п, {"рейтинг": 5})
        self.assertEqual(к.паспорт_поля(г, п)["рейтинг"], 5)

    def test_повторний_вхід_того_самого_потоку(self):
        with ЗД.замок_господарства(self.тека_г):
            with ЗД.замок_господарства(self.тека_г):
                ЗД.прийняти(self.тека_г, self.пакет(2.0))
        self.assertEqual(self.урожай(), 2.0)


class ЦЗ3РевізіяІПовтор(Основа):
    def правка(self, урожай, рік=2025):
        return ЗД.прийняти(self.тека_г, self.пакет(урожай, рік=рік))

    def test_Т6_застаріле_прев_ю(self):
        for і in range(7):
            self.правка(5.0 + і, рік=2010 + і)                   # господарство на ревізії 7
        прев_ю = self.пакет(8.4)
        self.assertEqual(прев_ю["ревізія_господарства"], 7)
        self.правка(9.1)                                         # інша правка того самого → 8
        with self.assertRaises(ЗД.ДаніЗмінились) as відмова:
            ЗД.прийняти(self.тека_г, self.пакет(8.4), очікувана_ревізія=7)
        self.assertEqual(self.урожай(), 9.1, "нічого не записано")
        self.assertEqual(ЗД.голова(self.тека_г), 8)
        в = відмова.exception.відповідь()
        self.assertFalse(в["гаразд"])
        self.assertTrue(в["дані_змінились"])
        self.assertIn("Дані змінились", в["помилка"])
        self.assertEqual(в["ревізія_господарства"], 8)
        self.assertEqual(в["змінено_ревізіями"], [8])
        рядок = в["пакет"]["рядки"][0]
        self.assertEqual((рядок["було"], рядок["стане"], рядок["стан"]), (9.1, 8.4, ЗД.ЗМІНЮЄТЬСЯ),
                         "нове «було → стане» на поточних даних")
        self.assertEqual(в["пакет"]["ревізія_господарства"], 8)
        # Людина подивилась нове прев'ю й прийняла з ревізії 8 — проходить.
        р = ЗД.прийняти(self.тека_г, в["пакет"], очікувана_ревізія=8)
        self.assertEqual(р["номер"], 9)
        self.assertEqual(self.урожай(), 8.4)

    def test_Т6_пакет_складено_до_чужої_правки_того_самого(self):
        """Без очікуваної ревізії: пакет сам памʼятає, на якій ревізії складений."""
        старий = self.пакет(8.4)
        self.правка(9.1)
        with self.assertRaises(ЗД.ДаніЗмінились):
            ЗД.прийняти(self.тека_г, старий)
        self.assertEqual(self.урожай(), 9.1)

    def test_Т6_чужа_правка_іншого_поля_не_заважає(self):
        поле_2 = os.path.join(self.тека_г, "поле_2")
        прев_ю = self.пакет(8.4)
        ЗД.прийняти(self.тека_г, self.пакет(4.4, поле=поле_2))
        р = ЗД.прийняти(self.тека_г, прев_ю, очікувана_ревізія=прев_ю["ревізія_господарства"])
        self.assertEqual(р["номер"], 2)
        self.assertEqual(self.урожай(), 8.4)

    def test_Т6_ревізії_немає(self):
        with self.assertRaises(ЗД.ДаніЗмінились):
            ЗД.прийняти(self.тека_г, self.пакет(8.4), очікувана_ревізія=5)
        self.assertEqual(ЗД.голова(self.тека_г), 0)

    def test_Т7_подвійний_клік_з_ключем(self):
        перша = ЗД.прийняти(self.тека_г, self.пакет(8.4), очікувана_ревізія=0, ключ_повтору="клік-1")
        # Другий клік: сервер перескладає пакет (тепер «без змін») з тією самою умовою.
        друга = ЗД.прийняти(self.тека_г, self.пакет(8.4), очікувана_ревізія=0, ключ_повтору="клік-1")
        self.assertEqual(перша, друга, "обидві відповіді однакові")
        self.assertEqual(ЗД.голова(self.тека_г), 1, "одна ревізія")

    def test_Т7_повтор_після_обриву_без_ключа(self):
        перша = ЗД.прийняти(self.тека_г, self.пакет(8.4))
        друга = ЗД.прийняти(self.тека_г, self.пакет(8.4))
        self.assertEqual(перша, друга)
        self.assertEqual(ЗД.голова(self.тека_г), 1)

    def test_Т7_той_самий_ключ_пізніше_після_чужої_правки(self):
        перша = ЗД.прийняти(self.тека_г, self.пакет(8.4), ключ_повтору="к")
        self.правка(9.1)
        повтор = ЗД.прийняти(self.тека_г, self.пакет(8.4), ключ_повтору="к")
        self.assertEqual(повтор, перша, "ключ уже прийнято — та сама відповідь, без нового запису")
        self.assertEqual(self.урожай(), 9.1)

    def test_Т8_той_самий_ключ_інший_вміст(self):
        ЗД.прийняти(self.тека_г, self.пакет(8.4), ключ_повтору="к")
        with self.assertRaises(ЗД.ПовторІншийВміст) as відмова:
            ЗД.прийняти(self.тека_г, self.пакет(6.6), ключ_повтору="к")
        self.assertEqual(відмова.exception.код, 422)
        self.assertEqual(відмова.exception.відповідь()["ревізія"], 1)
        self.assertEqual(self.урожай(), 8.4, "нічого не записано")
        self.assertEqual(ЗД.голова(self.тека_г), 1)

    def test_Т8_інші_взяті_конфлікти_інший_вміст(self):
        файл = {"вид": "файл", "назва": "ф.xlsx", "sha256": "cd" * 32}

        def пакет():
            return ЗД.скласти("господарство", [ЗД.пропозиція("поле_1", self.поле, "загальне", 2025,
                                                               {"урожай_т_га": 6.0, "культура": "Соя"})],
                              режим="додати", джерело=файл)
        п = пакет()
        конфлікти = [р["ід"] for р in п["рядки"] if р["стан"] == ЗД.КОНФЛІКТ]
        self.assertEqual(len(конфлікти), 2)
        ЗД.прийняти(self.тека_г, п, прийняти_конфлікти=конфлікти[:1], ключ_повтору="к")
        with self.assertRaises(ЗД.ПовторІншийВміст):
            ЗД.прийняти(self.тека_г, пакет(), прийняти_конфлікти=конфлікти, ключ_повтору="к")

    def test_повтор_без_змін_не_дає_ревізії(self):
        ЗД.прийняти(self.тека_г, self.пакет(8.4))
        self.правка(5.5, рік=2024)
        self.assertIsNone(ЗД.прийняти(self.тека_г, self.пакет(8.4)), "нічого застосовувати — без ревізії")
        self.assertEqual(ЗД.голова(self.тека_г), 2)
        self.правка(9.1)
        третя = self.правка(8.4)               # те саме значення після чужої правки — справжня зміна
        self.assertEqual(третя["номер"], 4)
        self.assertEqual(ЗД.прийняти(self.тека_г, self.пакет(8.4)), третя, "повтор — та сама відповідь")
        self.assertEqual(ЗД.голова(self.тека_г), 4)

    def test_прибирання_перескладається(self):
        """Застаріле прев'ю з явним прибиранням: нове прев'ю зберігає запит прибрати."""
        history.записати(self.поле, "загальне", 2025, {"культура": "Кукурудза", "урожай_т_га": 7.9, "гібрид": "Г"})
        п = ЗД.скласти("господарство", [], режим="уточнити", джерело={"вид": "вручну"})
        ЗД.додати_прибирання(п, "поле_1", self.поле, "загальне", 2025, ["гібрид"])
        self.assertEqual(п["ревізія_господарства"], 0)
        ЗД.прийняти(self.тека_г, ЗД.скласти("господарство", [ЗД.пропозиція(
            "поле_1", self.поле, "загальне", 2025, {"гібрид": "Г2"})], джерело={"вид": "вручну"}))
        with self.assertRaises(ЗД.ДаніЗмінились) as відмова:
            ЗД.прийняти(self.тека_г, п, очікувана_ревізія=0)
        новий = відмова.exception.відповідь()["пакет"]
        self.assertEqual([(р["ключ"], р["було"], р["стан"]) for р in новий["рядки"]],
                         [("гібрид", "Г2", ЗД.ПРИБИРАЄТЬСЯ)])
        ЗД.прийняти(self.тека_г, новий, очікувана_ревізія=1)
        self.assertNotIn("гібрид", history.блок(self.поле, "загальне")["роки"]["2025"])

    def test_незавершена_зміна_робить_прев_ю_застарілим(self):
        старий = self.пакет(3.0)
        self.аварія(42.0)
        with self.assertRaises(ЗД.ДаніЗмінились):
            ЗД.прийняти(self.тека_г, self.пакет(3.0))       # складено на недовершеному стані
        self.assertEqual(self.урожай(), 7.9, "записувач спершу відкотив незавершене")
        р = ЗД.прийняти(self.тека_г, старий)
        self.assertEqual((р["зміни"][0]["було"], self.урожай()), (7.9, 3.0))

    def test_відкат_чужого_поля_не_робить_прев_ю_застарілим(self):
        поле_2 = os.path.join(self.тека_г, "поле_2")
        history.записати(поле_2, "загальне", 2025, {"урожай_т_га": 5.0})

        def смерть(*_):
            raise SystemExit("аварія")
        with mock.patch.object(ЗД, "_писати_журнал", side_effect=смерть), \
                mock.patch.object(ЗД, "_відновити", side_effect=lambda намір: None), \
                mock.patch.object(ЗД, "_прибрати", side_effect=lambda шлях: None):
            with self.assertRaises(SystemExit):
                ЗД.прийняти(self.тека_г, self.пакет(4.4, поле=поле_2))
        р = ЗД.прийняти(self.тека_г, self.пакет(8.4))       # пакет іншого поля — без 409
        self.assertEqual(р["номер"], 1)
        self.assertEqual(self.урожай(), 8.4)
        self.assertEqual(history.блок(поле_2, "загальне")["роки"]["2025"]["урожай_т_га"], 5.0, "чуже відкочено")

    def test_умова_запиту_береться_першим_прийомом(self):
        self.правка(9.1)
        with ЗД.умова_запиту(очікувана_ревізія='"0"', ключ_повтору="з-заголовка"):
            with self.assertRaises(ЗД.ДаніЗмінились):
                ЗД.прийняти(self.тека_г, self.пакет(8.4))
        with ЗД.умова_запиту(очікувана_ревізія="1", ключ_повтору="з-заголовка"):
            р = ЗД.прийняти(self.тека_г, self.пакет(8.4))
            self.assertEqual(р["ключ_повтору"], "з-заголовка")
            self.assertIsNotNone(ЗД.прийняти(self.тека_г, self.пакет(8.5)), "умова — лише першому прийому")


class ЦЗ4БазаЗнань(unittest.TestCase):
    """Довідники: правка чекає на великий імпорт замість «database is locked»; версія в записі."""

    def setUp(self):
        from app.core.довідники import сховище as С
        self.С = С
        self.т = tempfile.mkdtemp(prefix="ff_база_запис_")
        self.шлях = С.шлях_загальної(self.т)
        с = С.Сховище(self.шлях)
        self.дж = с.зберегти("джерела", {"назва": "Тестове джерело", "рік": "2025"})
        self.кук = с.зберегти("культури", {"назва": "Кукурудза на зерно", "озима": "яра"}, [self.дж])
        с.закрити()

    def tearDown(self):
        shutil.rmtree(self.т, ignore_errors=True)

    def test_Т9_великий_імпорт_і_правка_консультанта(self):
        import threading
        import time
        С = self.С
        почато, кінець = threading.Event(), {}

        def великий_імпорт():
            с = С.Сховище(self.шлях)
            try:
                with с.масово():
                    for і in range(30):
                        с.зберегти("культури", {"назва": "Імпорт %02d" % і, "озима": "яра"}, [self.дж],
                                   звідки="великий імпорт")
                    почато.set()
                    time.sleep(7)                    # довше за давні типові 5 с очікування
                кінець["імпорт"] = time.monotonic()
            finally:
                с.закрити()
        потік = threading.Thread(target=великий_імпорт)
        потік.start()
        self.assertTrue(почато.wait(30))
        консультант = С.Сховище(self.шлях)
        try:
            старт = time.monotonic()
            консультант.зберегти("культури", {"назва": "Кукурудза на зерно", "озима": "озима"}, [self.дж],
                                 ід=self.кук)
            кінець["правка"] = time.monotonic()
        finally:
            консультант.закрити()
        потік.join(60)
        self.assertGreater(кінець["правка"] - старт, 5.0, "правка чекала на імпорт, а не впала за 5 с")
        self.assertGreaterEqual(кінець["правка"], кінець["імпорт"] - 0.5)
        с = С.Сховище(self.шлях)
        try:
            self.assertEqual(с.запис("культури", self.кук)["дані"]["озима"], "озима", "правка пройшла")
            self.assertEqual(с.кількість("культури"), 31, "імпорт цілий")
        finally:
            с.закрити()

    def test_Т10_дві_правки_з_однієї_версії(self):
        С = self.С
        а, б = С.Сховище(self.шлях), С.Сховище(self.шлях)
        try:
            версія = а.запис("культури", self.кук)["версія"]
            self.assertEqual(б.запис("культури", self.кук)["версія"], версія)
            а.зберегти("культури", {"озима": "озима"}, ід=self.кук, версія=версія, хто="перший")
            with self.assertRaises(С.КонфліктВерсії) as відмова:
                б.зберегти("культури", {"назва": "Кукурудза (друга правка)"}, ід=self.кук, версія=версія,
                           хто="другий")
            self.assertIn("нічого не записано", str(відмова.exception))
            запис = а.запис("культури", self.кук)
            self.assertEqual(запис["дані"], {"назва": "Кукурудза на зерно", "озима": "озима"}, "перша не затерта")
            self.assertEqual(запис["версія"], версія + 1)
            self.assertEqual([р["хто"] for р in а.історія("культури", self.кук) if р["дія"] == "змінено"],
                             ["перший"])
        finally:
            а.закрити()
            б.закрити()

    def test_Т10_версія_в_UPDATE(self):
        """Навіть без версії від людини: зміна лягає лише на прочитану версію."""
        С = self.С
        с = С.Сховище(self.шлях)
        try:
            справжнє = с.запис

            def прочитав_і_версія_зрушила(довідник, ід):
                р = справжнє(довідник, ід)
                # Чужий запис між читанням і UPDATE під BEGIN IMMEDIATE неможливий; зрушуємо версію
                # на тому самому зʼєднанні, щоб перевірити саме умову `WHERE версія = ?`.
                с.з.execute("UPDATE записи SET версія=7 WHERE ід=?", (self.кук,))
                return р
            с.запис = прочитав_і_версія_зрушила
            with self.assertRaises(С.КонфліктВерсії):
                с.зберегти("культури", {"озима": "озима"}, ід=self.кук)
            с.запис = справжнє
            self.assertEqual(с.запис("культури", self.кук)["версія"], 1, "відкочено разом із транзакцією")
            self.assertEqual(с.запис("культури", self.кук)["дані"]["озима"], "яра")
        finally:
            с.закрити()

    def test_транзакція_запису_IMMEDIATE(self):
        С = self.С
        с = С.Сховище(self.шлях)
        try:
            команди = []
            с.з.set_trace_callback(команди.append)
            с.зберегти("культури", {"озима": "озима"}, ід=self.кук)
            с.з.set_trace_callback(None)
            self.assertEqual(команди[0], "BEGIN IMMEDIATE", "читання старого запису вже під замком запису")
        finally:
            с.закрити()


class ЦЗ3ЧерезСервер(unittest.TestCase):
    """Відмова «дані змінились» — у наявному полі «помилка» відповіді, з новим пакетом."""

    @classmethod
    def setUpClass(cls):
        import threading
        import app.main as М
        from app.core.catalog import Картотека
        from app.core.installation import read_settings
        from app.core.state import Сеанс
        cls.М = М
        cls.т = tempfile.mkdtemp(prefix="ff_запис_сервер_")
        cls.к = Картотека(os.path.join(cls.т, "картотека"))
        cls.г = cls.к.завести_господарство("Тестове")
        cls.п = cls.к.завести_поле(cls.г, "Поле")
        history.записати(cls.к.тека_поля(cls.г, cls.п), "загальне", 2025, {"урожай_т_га": 7.9})
        cls.старі = (М.БАЗА, М.НАЛАШТУВАННЯ, М.СЕАНС, М.КАРТОТЕКА)
        М.БАЗА = КОРІНЬ
        М.НАЛАШТУВАННЯ = read_settings(КОРІНЬ)
        М.СЕАНС = Сеанс(КОРІНЬ, М.НАЛАШТУВАННЯ)
        М.КАРТОТЕКА = cls.к
        cls.сервер = М.Сервер(("127.0.0.1", 0), М.Обробник)
        cls.сервер.daemon_threads = True
        cls.адреса = "http://127.0.0.1:%d" % cls.сервер.server_address[1]
        threading.Thread(target=cls.сервер.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.сервер.shutdown()
        cls.сервер.server_close()
        М = cls.М
        М.БАЗА, М.НАЛАШТУВАННЯ, М.СЕАНС, М.КАРТОТЕКА = cls.старі
        shutil.rmtree(cls.т, ignore_errors=True)

    def запит(self, тіло, заголовки=None):
        import json
        import urllib.error
        import urllib.parse
        import urllib.request
        з = {"Content-Type": "application/json"}
        з.update(заголовки or {})
        р = urllib.request.Request(self.адреса + "/api/" + urllib.parse.quote("історія-запис"),
                                   data=json.dumps(тіло).encode("utf-8"), headers=з, method="POST")
        try:
            with urllib.request.urlopen(р) as в:
                return в.status, json.loads(в.read())
        except urllib.error.HTTPError as п:
            return п.code, json.loads(п.read())

    def правка(self, урожай, **дод):
        return dict({"господарство": self.г, "поле": self.п, "рік": 2025, "блок": "загальне",
                     "значення": {"урожай_т_га": урожай}}, **дод)

    def test_прев_ю_застаріле_повтор_і_ключ(self):
        код, прев_ю = self.запит(self.правка(8.4, лише_показати=True))
        self.assertEqual(код, 200)
        ревізія = прев_ю["пакет"]["ревізія_господарства"]
        код, _ = self.запит(self.правка(9.1))                                   # інша вкладка
        self.assertEqual(код, 200)
        код, в = self.запит(self.правка(8.4, очікувана_ревізія=ревізія, ключ_повтору="а"))
        self.assertEqual(код, 409)
        self.assertIn("Дані змінились", в["помилка"])
        self.assertEqual(в["пакет"]["рядки"][0]["було"], 9.1)
        # Нове прев'ю прийнято двічі (подвійний клік) з тим самим ключем через заголовки.
        заголовки = {"If-Match": '"%d"' % в["ревізія_господарства"], "Idempotency-Key": "b-1"}
        код, перша = self.запит(self.правка(8.4), заголовки)
        код2, друга = self.запит(self.правка(8.4), заголовки)
        self.assertEqual((код, код2), (200, 200))
        self.assertEqual(перша["ревізія"], друга["ревізія"])
        тека_г = os.path.join(self.к.корінь, self.г)
        self.assertEqual(ЗД.голова(тека_г), 2)
        код, в = self.запит(self.правка(1.1), {"Idempotency-Key": "b-1"})
        self.assertEqual(код, 422)
        self.assertEqual(ЗД.голова(тека_г), 2)


if __name__ == "__main__":
    unittest.main()
