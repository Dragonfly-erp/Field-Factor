# -*- coding: utf-8 -*-
"""Цілісність фактів і ревізій (аудит 22.10: F04, F05).

- F04: пошкоджений файл історії чи журналу — окремий стан з помилкою, не «порожньо»;
  звичайне збереження його байти не стирає. Пошкоджений паспорт картотеки зберігається копією.
- F05: факт і запис ревізії — одна подія. Збій журналу після зміни фактів повертає старі
  факти; незавершена зміна після аварії відкочується при наступному читанні журналу.
"""
import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, КОРІНЬ)

from app.core import history, зміни_даних as ЗД  # noqa: E402
from app.core.catalog import Картотека  # noqa: E402


class Цілісність(unittest.TestCase):
    def setUp(self):
        self.т = tempfile.mkdtemp(prefix="ff_цілісність_")
        self.к = Картотека(self.т)
        self.г = self.к.завести_господарство("Тестове")
        self.п = self.к.завести_поле(self.г, "Поле")
        self.тека = self.к.тека_поля(self.г, self.п)
        self.тека_г = os.path.join(self.т, self.г)
        history.записати(self.тека, "загальне", 2024, {"культура": "Соя", "урожай_т_га": 3.0})

    def tearDown(self):
        shutil.rmtree(self.т, ignore_errors=True)

    def пакет(self, урожай):
        return ЗД.скласти(self.тека_г, [ЗД.пропозиція(self.п, self.тека, "загальне", 2024, {"урожай_т_га": урожай})],
                          режим="уточнити", джерело={"вид": "вручну", "назва": "тест"})

    def урожай(self):
        return history.блок(self.тека, "загальне")["роки"]["2024"]["урожай_т_га"]

    # ── F04 ──
    def test_пошкоджена_історія_не_стирається(self):
        шлях = history._шлях(self.тека, "загальне")
        with open(шлях, "wb") as ф:
            ф.write(b'{"\xd0\xb1\xd0\xbb\xd0\xbe\xd0\xba": "\xd0\xb7')       # обрізаний JSON
        байти = open(шлях, "rb").read()
        with self.assertRaises(history.ПошкодженаІсторія):
            history.блок(self.тека, "загальне")
        with self.assertRaises(history.ПошкодженаІсторія):
            history.записати(self.тека, "загальне", 2025, {"культура": "Пшениця"})
        self.assertEqual(open(шлях, "rb").read(), байти, "байти пошкодженого файла не перезаписано")

    def test_пошкоджений_журнал_не_читається_як_порожній(self):
        ЗД.прийняти(self.тека_г, self.пакет(3.2))
        with open(ЗД._шлях_журналу(self.тека_г), "w", encoding="utf-8") as ф:
            ф.write('{"ревізії": [')
        with self.assertRaises(ЗД.ПошкодженийЖурнал):
            ЗД.журнал(self.тека_г)

    def test_пошкоджений_паспорт_зберігається_копією(self):
        шлях = os.path.join(self.тека, "поле.json") if os.path.exists(os.path.join(self.тека, "поле.json")) else None
        шлях = шлях or next(os.path.join(self.тека, ф) for ф in os.listdir(self.тека) if ф.endswith(".json"))
        with open(шлях, "w", encoding="utf-8") as ф:
            ф.write("{зламано")
        self.к.паспорт_поля(self.г, self.п)
        копії = [ф for ф in os.listdir(self.тека) if ".пошкоджений-" in ф]
        self.assertEqual(len(копії), 1)
        self.assertEqual(open(os.path.join(self.тека, копії[0]), encoding="utf-8").read(), "{зламано")

    # ── F05 ──
    def test_збій_журналу_повертає_старі_факти(self):
        with mock.patch.object(ЗД, "_писати_журнал", side_effect=OSError("диск повний")):
            with self.assertRaises(OSError):
                ЗД.прийняти(self.тека_г, self.пакет(42.0))
        self.assertEqual(self.урожай(), 3.0, "факт не змінився без ревізії")
        self.assertEqual(ЗД.журнал(self.тека_г)["ревізії"], [])
        self.assertFalse(os.path.exists(ЗД._шлях_наміру(self.тека_г)))

    def test_аварія_посеред_зміни_відкочується_записувачем(self):
        # Імітуємо аварію процесу: факти змінено, намір лишився, журнал не записано.
        def аварія(*_):
            raise SystemExit("аварія процесу")
        with mock.patch.object(ЗД, "_писати_журнал", side_effect=аварія), \
                mock.patch.object(ЗД, "_відновити", side_effect=lambda намір: None), \
                mock.patch.object(os, "remove", side_effect=lambda шлях: None):
            with self.assertRaises(SystemExit):
                ЗД.прийняти(self.тека_г, self.пакет(42.0))
        self.assertEqual(self.урожай(), 42.0)
        self.assertTrue(os.path.exists(ЗД._шлях_наміру(self.тека_г)))
        # ЦЗ-1: читання журналу записки не торкається — відкочує лише записувач чи запуск.
        self.assertEqual(ЗД.журнал(self.тека_г)["ревізії"], [])
        self.assertTrue(os.path.exists(ЗД._шлях_наміру(self.тека_г)))
        self.assertEqual(ЗД.відновити_після_збою(self.т), {self.г: "відкочено"})   # запуск програми
        self.assertEqual(self.урожай(), 3.0, "незавершену зміну відкочено")
        self.assertFalse(os.path.exists(ЗД._шлях_наміру(self.тека_г)))

    def test_успішна_зміна_разом_із_ревізією(self):
        р = ЗД.прийняти(self.тека_г, self.пакет(3.4))
        self.assertEqual(self.урожай(), 3.4)
        self.assertEqual([х["номер"] for х in ЗД.журнал(self.тека_г)["ревізії"]], [р["номер"]])
        ЗД.скасувати(self.тека_г, р["номер"])
        self.assertEqual(self.урожай(), 3.0)


if __name__ == "__main__":
    unittest.main()
