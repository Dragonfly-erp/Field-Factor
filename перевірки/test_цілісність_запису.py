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

    def аварія(self, урожай):
        """Процес «помер» після запису історії: ні журналу, ні відкату, записка на диску."""
        def смерть(*_):
            raise SystemExit("аварія процесу")
        with mock.patch.object(ЗД, "_писати_журнал", side_effect=смерть), \
                mock.patch.object(ЗД, "_відновити", side_effect=lambda намір: None), \
                mock.patch.object(ЗД, "_прибрати", side_effect=lambda шлях: None):
            with self.assertRaises(SystemExit):
                ЗД.прийняти(self.тека_г, self.пакет(урожай))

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

    def test_повторний_вхід_того_самого_потоку(self):
        with ЗД.замок_господарства(self.тека_г):
            with ЗД.замок_господарства(self.тека_г):
                ЗД.прийняти(self.тека_г, self.пакет(2.0))
        self.assertEqual(self.урожай(), 2.0)


if __name__ == "__main__":
    unittest.main()
