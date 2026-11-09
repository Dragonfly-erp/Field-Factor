# -*- coding: utf-8 -*-
"""Інструмент резерву (І.3): копія `VACUUM INTO` узгоджена, перевірена й описана; жива база не змінюється; зіпсована
копія — червона; пробне відновлення лише поза робочою текою; наявну копію не перезаписує."""
import json
import os
import shutil
import sqlite3
import sys
import tempfile
import unittest

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for ш in (КОРІНЬ, os.path.join(КОРІНЬ, "перевірки")):
    if ш not in sys.path:
        sys.path.insert(0, ш)

import резерв as Р  # noqa: E402


def _база(шлях, записів, архівних=0):
    os.makedirs(os.path.dirname(шлях), exist_ok=True)
    з = sqlite3.connect(шлях)
    з.executescript("""
        PRAGMA journal_mode=WAL;
        CREATE TABLE записи(довідник TEXT, ід TEXT, дані TEXT, створено TEXT, змінено TEXT, версія INTEGER,
                            архів INTEGER DEFAULT 0, PRIMARY KEY(довідник, ід));
        CREATE TABLE історія(н INTEGER PRIMARY KEY AUTOINCREMENT, довідник TEXT, ід TEXT, дія TEXT);
        CREATE TABLE імпорти(н INTEGER PRIMARY KEY AUTOINCREMENT, довідник TEXT);
        PRAGMA user_version=2;
    """)
    for і in range(записів + архівних):
        з.execute("INSERT INTO записи VALUES(?,?,?,?,?,?,?)",
                  ("культури" if і % 2 else "сорти", "ід%d" % і, json.dumps({"назва": "№%d" % і}), "", "", 1,
                   1 if і >= записів else 0))
        з.execute("INSERT INTO історія(довідник, ід, дія) VALUES(?,?,?)", ("культури", "ід%d" % і, "створено"))
    з.commit()
    return з  # лишається відкритим: жива база з WAL, як у програмі


class Резерв(unittest.TestCase):
    def setUp(self):
        self.тимч = tempfile.mkdtemp(prefix="тест_резерву_")  # не FF_*: ті теки — ізольовані копії інших агентів
        self.корінь = os.path.join(self.тимч, "робота")
        self.живі = [_база(os.path.join(self.корінь, Р.ЗАГАЛЬНА), 40, 3),
                     _база(os.path.join(self.корінь, "Пілот", "_кухня", "кухня.sqlite"), 5)]
        а = sqlite3.connect(os.path.join(self.корінь, "Пілот", "_кухня", "атоми.sqlite"))
        а.executescript("CREATE TABLE атоми(поле TEXT, атом TEXT); INSERT INTO атоми VALUES('1','а'),('2','б');")
        а.commit()
        а.close()
        # копія біля живої з шаблоном «.до_» — не жива база, не копіюється
        shutil.copy(os.path.join(self.корінь, "Пілот", "_кухня", "атоми.sqlite"),
                    os.path.join(self.корінь, "Пілот", "_кухня", "кухня.sqlite.до_чогось_20261108"))
        self.друк = []

    def tearDown(self):
        for з in self.живі:
            з.close()
        shutil.rmtree(self.тимч, ignore_errors=True)

    def _копія(self, **к):
        return Р.копія(self.корінь, "Т", друк=self.друк.append, **к)

    def test_копія_перевірена_й_описана(self):
        жива = os.path.join(self.корінь, Р.ЗАГАЛЬНА)
        sha_до = Р.sha256(жива)
        м, ok = self._копія()
        self.assertTrue(ok, self.друк)
        self.assertEqual([б["база"] for б in м["бази"]],
                         [Р.ЗАГАЛЬНА, os.path.join("Пілот", "_кухня", "атоми.sqlite"),
                          os.path.join("Пілот", "_кухня", "кухня.sqlite")])
        з = м["бази"][0]
        self.assertEqual((з["integrity"], з["journal_mode"], з["лічби_живої_рівні"]), ("ok", "delete", True))
        self.assertEqual(з["лічби"]["записів_чинних"], 40)
        self.assertEqual(з["лічби"]["рядків"]["записи"], 43)
        self.assertEqual(з["лічби"]["історія_max"], 43)
        self.assertEqual(з["лічби"]["user_version"], 2)
        копія = os.path.join(self.корінь, з["копія"])
        self.assertEqual(Р.sha256(копія), з["sha256"])
        self.assertEqual(Р.sha256(жива), sha_до, "жива база не змінюється")
        self.assertFalse(os.path.exists(копія + "-wal") or os.path.exists(копія + "-shm"))
        with open(os.path.join(self.корінь, "_резерв", Р.ЖУРНАЛ), encoding="utf-8") as ф:
            self.assertEqual(len(ф.readlines()), 3)
        self.assertTrue(Р.перевірити(self.корінь, "Т", друк=self.друк.append))

    def test_свіжий_запис_у_wal_потрапляє_в_копію(self):
        з = self.живі[0]
        з.execute("INSERT INTO записи VALUES('сорти','новий','{}','','',1,0)")
        з.commit()  # лише у WAL, без checkpoint
        м, ok = self._копія(господарства=False)
        self.assertTrue(ok)
        self.assertEqual(м["бази"][0]["лічби"]["записів_чинних"], 41)

    def test_дописати_в_теку_не_перезаписує(self):
        м, ok = self._копія(господарства=False)
        self.assertTrue(ok)
        м, ok = self._копія(загальна=False)
        self.assertTrue(ok)
        self.assertEqual(len(м["бази"]), 3)
        self.assertEqual(len(м["причини"]), 2)
        with self.assertRaises(FileExistsError):
            Р.скопіювати_базу(os.path.join(self.корінь, Р.ЗАГАЛЬНА), os.path.join(self.корінь, м["бази"][0]["копія"]))

    def test_зіпсована_копія_червона(self):
        м, _ = self._копія(господарства=False)
        копія = os.path.join(self.корінь, м["бази"][0]["копія"])
        with open(копія, "r+b") as ф:
            ф.seek(4096 + 200)
            ф.write(b"\xff" * 64)
        self.assertFalse(Р.перевірити(self.корінь, "Т", друк=self.друк.append))
        self.assertIn("SHA-256", self.друк[-1])

    def test_пробне_відновлення(self):
        self._копія()
        куди = os.path.join(self.тимч, "відновлення")
        шлях, ok = Р.відновити_пробно(self.корінь, "Т", куди, друк=self.друк.append)
        self.assertTrue(ok, self.друк)
        self.assertTrue(os.path.isfile(os.path.join(куди, "знання.sqlite")))
        self.assertTrue(os.path.isfile(os.path.join(куди, "Пілот", "кухня.sqlite")))
        м = Р._прочитати_маніфест(os.path.join(self.корінь, "_резерв", "Т"))
        self.assertTrue(м["пробні_відновлення"][-1]["ok"])
        with self.assertRaises(FileExistsError):
            Р.відновити_пробно(self.корінь, "Т", куди, друк=self.друк.append)
        with self.assertRaises(ValueError):
            Р.відновити_пробно(self.корінь, "Т", os.path.join(self.корінь, "_відновлення"), друк=self.друк.append)

    def test_зміна_під_час_копії_повторює(self):
        справжній = Р.лічби
        виклики = []

        def лічби(з, ключі=None):
            л = справжній(з, ключі)
            виклики.append(1)
            if len(виклики) == 2:  # «після» першої спроби: жива змінилась
                self.живі[0].execute("INSERT INTO історія(довідник, ід, дія) VALUES('сорти','х','змінено')")
                self.живі[0].commit()
                л = справжній(з, ключі)
            return л
        Р.лічби = лічби
        try:
            м, ok = self._копія(господарства=False)
        finally:
            Р.лічби = справжній
        self.assertTrue(ok)
        self.assertEqual(м["бази"][0]["спроб"], 2)
        self.assertEqual(м["бази"][0]["лічби"]["історія_max"], 44)


if __name__ == "__main__":
    unittest.main()
