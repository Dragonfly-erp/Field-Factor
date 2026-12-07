# -*- coding: utf-8 -*-
"""Ключ господарства не виводить шлях за межі картотеки (аудит 22.10, F01) і розділ «таблиці» поза інтерфейсом довідників.
Повернено 08.12.2026 з видаленого тесту оболонки: перевірка стоїть у ядрі (catalog.перевірити_ключ, directory.ПОЗА_ІНТЕРФЕЙСОМ)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.core import catalog, directory  # noqa: E402


class КлючКартотеки(unittest.TestCase):
    def test_небезпечні_ключі_відхиляються(self):
        for поганий in ("../outside", "..", "a/b", "a\\b", "C:x", "_службова", ".прихований", "", " х", None):
            with self.assertRaises(catalog.НебезпечнийКлюч, msg=repr(поганий)):
                catalog.перевірити_ключ(поганий)

    def test_звичайний_ключ_проходить(self):
        self.assertEqual(catalog.перевірити_ключ("Агроінвест"), "Агроінвест")

    def test_таблиці_поза_інтерфейсом_довідників(self):
        self.assertIn("таблиці", directory.ПОЗА_ІНТЕРФЕЙСОМ)


if __name__ == "__main__":
    unittest.main()
