# -*- coding: utf-8 -*-
"""Прийом даних · тести-сценарії гілки плану (ПД-1, ПД-2, ПД-4, ПД-7; 08.11.2026).

ПД-1 · одне читання CSV:
  Т16 той самий зміст у UTF-8, UTF-8 з BOM, Windows-1251, UTF-16 і з «,», «;», табуляцією →
      однаковий розбір на всіх шляхах (майстер, ґрунт, лабораторія, погода, довідник);
  Т17 після нечитаного файла інші CSV читаються як раніше (спільний `csv.excel` не змінено);
  Т18 файл Excel «;» + «30,5» → поле знайдено, урожай 8,4.

Синтетичні файли в тимчасовій теці; даних господарств не читає.
"""
import csv
import io
import os
import shutil
import sys
import tempfile
import unittest

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, КОРІНЬ)

from app.core import прийом_даних as П  # noqa: E402

ЗМІСТ = [["Поле", "Рік", "Культура", "Урожайність, т/га"],
         ["Біля ставу", "2024", "Соя", "3"],
         ["Поле №2 Вишневе", "2023", "Пшениця озима", "6"],
         ["Їжакове", "2022", "Ячмінь ярий", "5"]]
КОДУВАННЯ = ("utf-8", "utf-8-sig", "cp1251", "utf-16")
РОЗДІЛЬНИКИ = (",", ";", "\t")


def байти(зміст, кодування, роздільник):
    буфер = io.StringIO(newline="")
    csv.writer(буфер, delimiter=роздільник, lineterminator="\r\n").writerows(зміст)
    return буфер.getvalue().encode(кодування)


class Основа(unittest.TestCase):
    def setUp(self):
        self.т = tempfile.mkdtemp(prefix="ff_прийом_")

    def tearDown(self):
        shutil.rmtree(self.т, ignore_errors=True)

    def файл(self, назва, вміст):
        шлях = os.path.join(self.т, назва)
        with open(шлях, "wb") as ф:
            ф.write(вміст)
        return шлях


class ПД1ЧитанняCSV(Основа):
    def варіанти(self, зміст=ЗМІСТ):
        for к in КОДУВАННЯ:
            for р in РОЗДІЛЬНИКИ:
                yield к, р, байти(зміст, к, р)

    def test_Т16_одне_читання_на_всіх_шляхах(self):
        from app.core import lab, master_table, погода_csv, прийом_ґрунту
        sys.path.insert(0, os.path.join(КОРІНЬ, "перевірки"))
        import імпорт_довідника
        очікувано = [[к or None for к in р] for р in ЗМІСТ]
        for к, р, б in self.варіанти():
            with self.subTest(кодування=к, роздільник=repr(р)):
                рядки, опис = П.прочитати_csv_байти(б)
                self.assertEqual(рядки, ЗМІСТ)
                self.assertEqual(опис["роздільник"], р)
                шлях = self.файл("таблиця.csv", б)
                self.assertEqual(master_table.прочитати_аркуш(шлях), очікувано, "майстер-таблиця")
                self.assertEqual(прийом_ґрунту._сітки_файла(шлях)[0], очікувано, "протокол ґрунту")
                self.assertEqual(lab.заголовки_файлу(шлях), ЗМІСТ[0], "лабораторія")
                шапка, дані, _ = погода_csv._таблиця(б)
                self.assertEqual([шапка] + дані, ЗМІСТ, "погода станції")
                словники = імпорт_довідника.прочитати_csv(шлях)
                self.assertEqual([[з[ш] for ш in ЗМІСТ[0]] for з in словники], ЗМІСТ[1:], "імпорт довідника")

    def test_Т16_кодування_визначено(self):
        for к in КОДУВАННЯ:
            текст = "Поле;Культура\nБіля ставу;Соя\n"
            розкодовано, назва = П.розкодувати(текст.encode(к))
            self.assertEqual(розкодовано.lstrip("﻿"), текст, к)
        # UTF-16 без BOM (так інколи віддають сторонні вивантаження)
        self.assertEqual(П.розкодувати("Поле;Соя\n".encode("utf-16-le"))[0], "Поле;Соя\n")
        try:
            import charset_normalizer  # noqa: F401
        except ImportError:
            return                 # без бібліотеки однобайтове кириличне — Windows-1251
        текст = "Поле;Культура;Гібрид\nПівнічне;Кукурудза;ДКС\nЗахідне;Соняшник;Ясон\n"
        self.assertEqual(П.розкодувати(текст.encode("koi8_u")), (текст, "koi8-u"))

    def test_Т16_кома_в_лапках_не_ламає_колонок(self):
        рядки, опис = П.прочитати_csv_байти('Поле,"Урожайність, т/га"\nА,"8,4"\n'.encode("utf-8"))
        self.assertEqual(опис["роздільник"], ",")
        self.assertEqual(рядки, [["Поле", "Урожайність, т/га"], ["А", "8,4"]])

    def test_Т17_нечитаний_файл_не_змінює_спільного_діалекту(self):
        from app.core import master_table, прийом_ґрунту
        до = (csv.excel.delimiter, csv.excel.quotechar)
        одна_колонка = self.файл("сміття.csv", "щось без роздільника\nі ще рядок\n".encode("utf-8"))
        master_table.прочитати_аркуш(одна_колонка)
        прийом_ґрунту._сітки_файла(одна_колонка)
        with self.assertRaises(П.ФайлНеЧитається):
            П.прочитати_csv_байти(b"\x00\x01\x02\x03PK\x00\x00" * 20)
        self.assertEqual((csv.excel.delimiter, csv.excel.quotechar), до, "спільний csv.excel не змінено")
        self.assertEqual(next(csv.reader(["a,b"])), ["a", "b"])
        self.assertEqual(next(csv.reader(["a,b"], csv.excel)), ["a", "b"])
        рядки, _ = П.прочитати_csv_байти(байти(ЗМІСТ, "utf-8", ","))
        self.assertEqual(рядки, ЗМІСТ, "наступний CSV читається як раніше")

    def test_Т18_excel_крапка_з_комою_і_десяткова_кома(self):
        from app.core import master_table
        зміст = "Поле;Площа, га;Рік;Культура;Урожайність, т/га\r\n10101;30,5;2025;Кукурудза;8,4\r\n" \
                "10102;12,0;2025;Соя;2,9\r\n"
        шлях = self.файл("excel.csv", зміст.encode("cp1251"))
        рядки, опис = П.прочитати_csv(шлях)
        self.assertEqual((опис["роздільник"], опис["десяткова"], опис["кодування"]), (";", ",", "cp1251"))
        розбір = master_table.розібрати(шлях)
        self.assertTrue(розбір["гаразд"], розбір)
        поля = {п["поле"]: п for п in розбір["поля"]}
        self.assertIn("10101", поля, "поле знайдено")
        self.assertEqual(поля["10101"]["площа_га"], 30.5)
        self.assertEqual(поля["10101"]["роки"]["2025"]["урожай"], 8.4)
        self.assertEqual(поля["10102"]["роки"]["2025"]["урожай"], 2.9)

    def test_Т18_роздільник_за_всіма_рядками(self):
        """Шапка з комами в назвах, дані — «;»: перший рядок більше не вирішує сам."""
        текст = "Поле;N, кг/га;P, кг/га;K, кг/га\nА;30,5;12,1;8,0\nБ;31,0;11,9;7,5\nВ;29,8;12,4;8,2\n"
        self.assertEqual(П.вгадати_роздільник(текст), (";", ","))
        self.assertEqual(П.вгадати_роздільник("a\tb\tc\n1,5\t2\t3\n"), ("\t", ","))
        self.assertEqual(П.вгадати_роздільник("a,b,c\n1.5,2,3\n"), (",", "."))

    def test_порожній_файл_людська_відмова(self):
        with self.assertRaises(П.ФайлНеЧитається) as відмова:
            П.прочитати_csv_байти(b"   \r\n ")
        self.assertIn("порожній", str(відмова.exception))


if __name__ == "__main__":
    unittest.main()
