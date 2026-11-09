# -*- coding: utf-8 -*-
"""Читач ЗЗР (`ззр._загальна`) не перечитує базу за порожнім WAL і перечитує її під замком (вада 09.11, ланка ґрунту:
інші зʼєднання то створюють, то видаляють порожній `знання.sqlite-wal`; перечитування з кількох потоків саме тоді
падало з `access violation`). Герметично: тимчасова база."""
import os
import shutil
import sqlite3
import sys
import tempfile
import threading
import unittest

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if КОРІНЬ not in sys.path:
    sys.path.insert(0, КОРІНЬ)

from app.core import ззр as ЗЗ  # noqa: E402


class РевізіяЧитача(unittest.TestCase):
    def setUp(self):
        self.тека = tempfile.mkdtemp(prefix="ff-ззр-wal-")
        os.makedirs(os.path.join(self.тека, "_база_знань"))
        self.шлях = os.path.join(self.тека, "_база_знань", "знання.sqlite")
        б = sqlite3.connect(self.шлях)
        б.execute("CREATE TABLE записи (ід TEXT, довідник TEXT, дані TEXT, архів INTEGER)")
        б.commit()
        б.close()
        ЗЗ._КЕШ.clear()

    def tearDown(self):
        ЗЗ._КЕШ.clear()
        from app.core.довідники import кухня_як_є as КЯ
        КЯ.забути(ЗЗ._назва_знімка(self.шлях))
        shutil.rmtree(self.тека, ignore_errors=True)

    def test_порожній_wal_як_відсутній(self):
        до = ЗЗ.ревізія_читача(self.шлях)
        open(self.шлях + "-wal", "wb").close()
        self.assertEqual(ЗЗ.ревізія_читача(self.шлях), до, "порожній WAL — як відсутній")
        with open(self.шлях + "-wal", "wb") as ф:
            ф.write(b"x" * 32)
        self.assertNotEqual(ЗЗ.ревізія_читача(self.шлях), до, "непорожній WAL — зміна")
        розмір = ЗЗ.ревізія_читача(self.шлях)
        os.utime(self.шлях + "-wal", (1, 1))
        self.assertEqual(ЗЗ.ревізія_читача(self.шлях), розмір, "час WAL у відбитку не рахується")

    def test_потоки_одне_збирання(self):
        зібрано = []
        справжнє = ЗЗ._зібрати_загальну

        def лічити(шлях, ключ):
            зібрано.append(ключ)
            return справжнє(шлях, ключ)
        ЗЗ._зібрати_загальну = лічити
        try:
            бар = threading.Barrier(8)
            помилки = []

            def читати():
                try:
                    бар.wait()
                    ЗЗ._загальна(self.тека)
                except Exception as п:  # noqa: BLE001
                    помилки.append(п)
            пп = [threading.Thread(target=читати) for _ in range(8)]
            for п in пп:
                п.start()
            for п in пп:
                п.join()
            self.assertEqual(помилки, [])
            self.assertEqual(len(зібрано), 1, "8 потоків — одне збирання бази")
            open(self.шлях + "-wal", "wb").close()
            ЗЗ._загальна(self.тека)
            os.remove(self.шлях + "-wal")
            ЗЗ._загальна(self.тека)
            self.assertEqual(len(зібрано), 1, "порожній WAL зʼявився й зник — без перечитування")
        finally:
            ЗЗ._зібрати_загальну = справжнє


if __name__ == "__main__":
    unittest.main()
