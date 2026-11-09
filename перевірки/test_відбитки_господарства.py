# -*- coding: utf-8 -*-
"""Дешеві й правильні відбитки входів господарства (МШ-1).

1. Відбиток стану господарства бачить кожен файл-вхід і не обходить супутникові знімки й кеші.
2. Риски історії Планування одним переліком теки — ті самі, що `stat` на кожен файл.
3. Ревізія бази знань бачить запис у режимі WAL до злиття журналу (час самого файла бази тоді не змінюється).
4. У збиранні Планування ревізія бази перевіряється один раз.
"""
import json
import os
import shutil
import sqlite3
import sys
import tempfile
import time
import unittest

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if КОРІНЬ not in sys.path:
    sys.path.insert(0, КОРІНЬ)

from app.core import відбитки_господарства as ВГ  # noqa: E402


def _писати(шлях, текст):
    os.makedirs(os.path.dirname(шлях), exist_ok=True)
    with open(шлях, "w", encoding="utf-8") as ф:
        ф.write(текст)


class ВідбитокВходів(unittest.TestCase):
    def setUp(self):
        self.корінь = tempfile.mkdtemp(prefix="ff-відбитки-")
        self.addCleanup(shutil.rmtree, self.корінь, True)
        self.г = "Тестове"
        self.поле = os.path.join(self.корінь, self.г, "П1")
        _писати(os.path.join(self.поле, "історія", "загальне.json"), "{}")
        _писати(os.path.join(self.поле, "шари", "шари.json"), "[]")
        _писати(os.path.join(self.корінь, self.г, "господарство.json"), "{}")

    def відбиток(self):
        return ВГ.відбиток_входів(self.корінь, self.г)

    def test_зміна_історії_змінює_відбиток(self):
        до = self.відбиток()
        _писати(os.path.join(self.поле, "історія", "загальне.json"), '{"роки": {}}')
        self.assertNotEqual(self.відбиток(), до)

    def test_новий_файл_у_полі_змінює_відбиток(self):
        до = self.відбиток()
        _писати(os.path.join(self.поле, "історія", "ґрунт.json"), "{}")
        self.assertNotEqual(self.відбиток(), до)

    def test_знімки_й_кеші_не_входять(self):
        до = self.відбиток()
        _писати(os.path.join(self.поле, "шари", "знімки_дат", "2025", "s2_2025-03-08.npz"), "x")
        _писати(os.path.join(self.корінь, self.г, "_зовнішні", "кеш", "a.tif"), "x")
        _писати(os.path.join(self.корінь, self.г, "_зовнішні", "черга.json"), "[]")
        _писати(os.path.join(self.корінь, self.г, "_зонування", "кеш_s2", "s2.npz"), "x")
        _писати(os.path.join(self.корінь, self.г, "_атоми", "П1.json"), "{}")
        self.assertEqual(self.відбиток(), до)

    def test_ключ_той_самий_що_у_старого_обходу(self):
        """Ті самі (тека, файл, час, розмір), що давав os.walk + os.stat, за винятком відкинутих тек."""
        старі = []
        for кор, теки, файли in os.walk(os.path.join(self.корінь, self.г)):
            теки[:] = [т for т in теки if т not in ВГ.ВІДКИНУТІ_ТЕКИ]
            for ф in файли:
                с = os.stat(os.path.join(кор, ф))
                старі.append((кор, ф, с.st_mtime_ns, с.st_size))
        self.assertEqual(ВГ.файли_входів(os.path.join(self.корінь, self.г)), tuple(sorted(старі)))

    def test_онбординг_бере_той_самий_відбиток(self):
        from app.core import онбординг
        from app.core.catalog import Картотека
        self.assertEqual(онбординг._відбиток(Картотека(self.корінь), self.г), self.відбиток())


class РискиТеки(unittest.TestCase):
    def test_ті_самі_риски_що_stat_на_файл(self):
        from app.core import планування_атлас as ПА
        тека = tempfile.mkdtemp(prefix="ff-риски-")
        self.addCleanup(shutil.rmtree, тека, True)
        for ім in ("загальне.json", "ґрунт.json", "захист.json"):
            _писати(os.path.join(тека, ім), ім * 3)
        os.makedirs(os.path.join(тека, "вкладена"))
        старі = [ПА._риска_файла(os.path.join(тека, ф)) for ф in sorted(os.listdir(тека))]
        self.assertEqual(ВГ.риски_теки(тека, ПА._риска_зі_стану), старі)
        _писати(os.path.join(тека, "вкладена", "a.json"), "1")
        старі = [ПА._риска_файла(os.path.join(тека, ф)) for ф in sorted(os.listdir(тека))]
        self.assertEqual(ВГ.риски_теки(тека, ПА._риска_зі_стану), старі)
        with self.assertRaises(FileNotFoundError):
            ВГ.риски_теки(os.path.join(тека, "немає"), ПА._риска_зі_стану)


class РевізіяБази(unittest.TestCase):
    def test_запис_у_wal_видно_до_злиття(self):
        тека = tempfile.mkdtemp(prefix="ff-база-")
        self.addCleanup(shutil.rmtree, тека, True)
        шлях = os.path.join(тека, "знання.sqlite")
        б = sqlite3.connect(шлях)
        self.addCleanup(б.close)
        б.execute("PRAGMA journal_mode=WAL")
        б.execute("PRAGMA wal_autocheckpoint=0")
        б.execute("CREATE TABLE записи(ід TEXT, дані TEXT)")
        б.commit()
        б.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        час_файла = os.stat(шлях).st_mtime_ns
        до = ВГ.ревізія_бази(шлях)
        time.sleep(0.02)
        б.execute("INSERT INTO записи VALUES ('a', '{}')")
        б.commit()
        self.assertEqual(os.stat(шлях).st_mtime_ns, час_файла, "запис лежить лише в журналі WAL")
        self.assertNotEqual(ВГ.ревізія_бази(шлях), до)

    def test_немає_бази(self):
        self.assertEqual(ВГ.ревізія_бази(os.path.join(tempfile.gettempdir(), "немає-такої.sqlite")), "немає|немає")


class ОднаРевізіяНаЗбирання(unittest.TestCase):
    def test_у_збиранні_ревізія_перевіряється_один_раз(self):
        from app.core import ззр
        лічба = []
        # Читач ЗЗР має власний відбиток (`ззр.ревізія_читача`: порожній WAL — як відсутній, час WAL не рахується).
        справжня = ззр.ревізія_читача

        def лічена(шлях):
            лічба.append(шлях)
            return справжня(шлях)
        ззр.ревізія_читача = лічена
        self.addCleanup(setattr, ззр, "ревізія_читача", справжня)
        корінь = tempfile.mkdtemp(prefix="ff-ззр-")
        self.addCleanup(shutil.rmtree, корінь, True)
        os.makedirs(os.path.join(корінь, "_база_знань"))
        б = sqlite3.connect(os.path.join(корінь, "_база_знань", "знання.sqlite"))
        б.execute("CREATE TABLE записи (ід TEXT, довідник TEXT, дані TEXT, архів INTEGER)")
        б.commit()
        б.close()
        from app.core.довідники import кухня_як_є as КЯ
        self.addCleanup(КЯ.забути, ззр._назва_знімка(ззр._шлях_загальної(корінь)))
        ззр._КЕШ.clear()
        with ззр.одна_ревізія_бази(корінь):
            for _ in range(50):
                ззр._загальна(корінь)
        self.assertEqual(len(лічба), 1, "знімок бази (пакет «решта читачів»): ревізія — при читанні знімка")
        with ззр.одна_ревізія_бази(корінь):
            for _ in range(50):
                ззр._загальна(корінь)
        self.assertEqual(len(лічба), 2, "наступне збирання — одна перевірка на початку")
        ззр._загальна(корінь)
        self.assertEqual(len(лічба), 2, "поза збиранням файли бази не опитуються")


if __name__ == "__main__":
    unittest.main()
