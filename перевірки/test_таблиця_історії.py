# -*- coding: utf-8 -*-
"""Таблиця-редактор історії (Е12): блок за рік для всіх полів; правки — один пакет «вручну»."""
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core import history, таблиця_історії as ТІ, зміни_даних as З  # noqa: E402
from app.core.catalog import Картотека  # noqa: E402


class ТаблицяІсторії(unittest.TestCase):
    def setUp(self):
        self.т = tempfile.mkdtemp(prefix="ff_таблиця_")
        self.корінь = os.path.join(self.т, "робота")
        os.makedirs(os.path.join(self.корінь, "Тестове"))
        self.к = Картотека(self.корінь)
        for поле in ("П1", "П2"):
            self.к.завести_поле("Тестове", поле)
        history.записати(self.к.тека_поля("Тестове", "П1"), "загальне", 2025,
                         {"культура": "Соя", "урожай_т_га": 2.9, "зони": {"1": {"pH": 6}}}, джерело="імпорт")

    def tearDown(self):
        shutil.rmtree(self.т, ignore_errors=True)

    def test_прочитати_блок_за_рік(self):
        т = ТІ.прочитати(self.к, "Тестове", "загальне", 2025)
        self.assertEqual([р["поле"] for р in т["рядки"]], ["П1", "П2"])
        self.assertEqual(т["рядки"][0]["значення"], {"культура": "Соя", "урожай_т_га": 2.9},
                         "структури (зони) у таблиці не правляться")
        self.assertIn("гібрид", т["колонки"])
        self.assertEqual(т["роки"], ["2025"])
        with self.assertRaises(ValueError):
            ТІ.прочитати(self.к, "Тестове", "немає_такого", 2025)

    def test_живлення_тими_ключами_що_читає_розрахунок(self):
        """Вада К0: таблиця писала N_кг_га…, а розрахунок читає N, P, K, S, Mg — як форма історії."""
        from app.core import база_з_історії as Б
        т = ТІ.прочитати(self.к, "Тестове", "живлення", 2025)
        self.assertEqual(т["колонки"][:5], ["N", "P", "K", "S", "Mg"])
        self.assertEqual(т["колонки"][:5], [ключ_історії for _, ключ_історії in Б.ЖИВЛЕННЯ])

    def test_правки_одним_пакетом_вручну(self):
        п = ТІ.пакет(self.к, "Тестове", "загальне", 2025,
                     {"П1": {"урожай_т_га": 3.1}, "П2": {"культура": "Кукурудза на зерно", "урожай_т_га": 8.4}})
        self.assertEqual(п["джерело"]["вид"], "вручну")
        стани = {(р["поле"], р["ключ"]): р["стан"] for р in п["рядки"]}
        self.assertEqual(стани[("П1", "урожай_т_га")], З.ЗМІНЮЄТЬСЯ)
        self.assertEqual(стани[("П2", "культура")], З.НОВЕ)
        ревізія = З.прийняти(os.path.join(self.корінь, "Тестове"), п)
        self.assertEqual(len(З.журнал(os.path.join(self.корінь, "Тестове"))["ревізії"]), 1)
        self.assertEqual(len(ревізія["зміни"]), 3)
        т = ТІ.прочитати(self.к, "Тестове", "загальне", 2025)
        self.assertEqual(т["рядки"][1]["значення"]["урожай_т_га"], 8.4)


if __name__ == "__main__":
    unittest.main()
