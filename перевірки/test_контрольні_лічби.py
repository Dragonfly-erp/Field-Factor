"""Контрольні лічби: рахують активні записи довідників і атоми кухні, бачать зрушення (Е0.1)."""
import os
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from перевірки import контрольні_лічби as КЛ


class КонтрольніЛічби(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="ff_лічби_")
        self.addCleanup(self.tmp.cleanup)
        self.корінь = self.tmp.name
        p = patch.object(КЛ, "РОБОТА", self.корінь)
        p.start()
        self.addCleanup(p.stop)

    def _база_знань(self, записи):
        os.makedirs(os.path.join(self.корінь, "_база_знань"))
        з = sqlite3.connect(os.path.join(self.корінь, "_база_знань", "знання.sqlite"))
        з.execute("create table записи (довідник text, ід text, дані text, архів integer default 0)")
        з.executemany("insert into записи (довідник, ід, архів) values (?, ?, ?)", записи)
        з.commit()
        з.close()

    def test_архівні_записи_не_лічаться(self):
        self._база_знань([("культури", "1", 0), ("культури", "2", 0), ("одиниці", "1", 0), ("одиниці", "2", 1)])
        д = КЛ.довідники()
        self.assertEqual((д["груп"], д["записів"]), (2, 3))
        self.assertEqual(д["по_довідниках"], {"культури": 2, "одиниці": 1})

    def test_кухня_за_станом(self):
        тека = os.path.join(self.корінь, "СИНТ", "_кухня")
        os.makedirs(тека)
        з = sqlite3.connect(os.path.join(тека, "атоми.sqlite"))
        з.execute("create table значення (ід text, стан text)")
        з.execute("create table прогони (коли text)")
        з.executemany("insert into значення values (?, ?)", [("1", "KNOWN"), ("2", "UNKNOWN"), ("3", "KNOWN")])
        з.execute("insert into прогони values ('2026-10-25')")
        з.commit()
        з.close()
        self.assertEqual(КЛ.кухня("СИНТ"), {"значень": 3, "за_станом": {"KNOWN": 2, "UNKNOWN": 1}, "прогонів": 1})

    def test_без_даних_нічого_не_вигадує(self):
        self.assertIsNone(КЛ.довідники())
        self.assertIsNone(КЛ.кухня("СИНТ"))
        self.assertIsNone(КЛ.головне_число("СИНТ"))

    def test_зрушення_видно_до_довідника(self):
        було = {"довідники": {"груп": 2, "по_довідниках": {"культури": 2, "одиниці": 1}}, "полів": 133}
        стало = {"довідники": {"груп": 2, "по_довідниках": {"культури": 2, "одиниці": 2}}, "полів": 133}
        self.assertEqual(list(КЛ._розбіжності(було, стало)), ["/довідники/по_довідниках/одиниці: було 1, стало 2"])
        self.assertEqual(list(КЛ._розбіжності(було, було)), [])


if __name__ == "__main__":
    unittest.main()
