# -*- coding: utf-8 -*-
"""Пакети валідації знань (контракт 25.10, Е3.8; вигляд Г7).

Кожен пакет: питання, 3–4+ джерела з посиланням і числом із тексту, пріоритет українських джерел,
запропоноване число, межі, ризик, «для рішень — ні» до слова Власника; джерела — у довіднику «Джерела»
без другого переліку; «так» робить вузол «для рішень — так» з рішенням хто й коли; «інше число» без
числа не приймається; повторний засів рішення не скасовує."""
import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if КОРІНЬ not in sys.path:
    sys.path.insert(0, КОРІНЬ)

from app.core.атоми import валідація as ВЛ  # noqa: E402
from app.core.довідники import сховище as С  # noqa: E402


class Пакети(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(ВЛ.ПАКЕТИ, encoding="utf-8") as ф:
            cls.пакети = json.load(ф)["пакети"]

    def test_правило_джерел(self):
        self.assertGreaterEqual(len(self.пакети), 4)
        for п in self.пакети:
            self.assertGreaterEqual(len(п["джерела"]), 3, "3–4 авторитетні джерела на число: %s" % п["код"])
            self.assertTrue(any("Україн" in (д.get("країна") or "") for д in п["джерела"]), "є українське джерело: %s" % п["код"])
            for д in п["джерела"]:
                self.assertTrue(д.get("посилання", "").startswith("http"), "посилання: %s" % д["назва"])
                self.assertTrue(д.get("що_каже") and д.get("назва") and д.get("рік"), п["код"])
            for поле in ("питання", "пропоноване_число", "межі", "ризик", "хто_бере"):
                self.assertTrue(п.get(поле), "%s · %s" % (п["код"], поле))

    def test_засів_для_рішень_ні(self):
        з = ВЛ.засів(self.пакети)
        self.assertEqual(з["записів"], len(self.пакети))
        for р in з["записи"]:
            self.assertEqual((р["дані"]["стан"], р["дані"]["для_рішень"]), ("новий", "ні"))
            self.assertTrue(р["джерела"] and all(к in з["джерела"] for к in р["джерела"]))
        self.assertNotIn("власні_дані", json.dumps(з, ensure_ascii=False), "дані господарства не в репозиторії")


class Рішення(unittest.TestCase):
    def setUp(self):
        self.корінь = tempfile.mkdtemp(prefix="ff-валідація-")
        from app.core.довідники import api as ЗН
        self.ЗН = ЗН
        self.с = ЗН.загальна(self.корінь)
        self.ід = self.с.записи(ВЛ.ДОВІДНИК)[0]["ід"]

    def tearDown(self):
        self.с.закрити()
        shutil.rmtree(self.корінь, ignore_errors=True)

    def test_так_робить_для_рішень_так(self):
        р = ВЛ.вирішити(self.с, self.ід, "так", хто="Власник")
        self.assertEqual((р["дані"]["стан"], р["дані"]["для_рішень"]), ("погоджено", "так"))
        self.assertIn("Власник", р["дані"]["рішення"])
        self.assertEqual(р["дані"]["погоджене_число"], р["дані"]["пропоноване_число"])

    def test_інше_число(self):
        with self.assertRaises(ValueError):
            ВЛ.вирішити(self.с, self.ід, "інше число")
        р = ВЛ.вирішити(self.с, self.ід, "інше число", "−9 %")
        self.assertEqual((р["дані"]["стан"], р["дані"]["погоджене_число"], р["дані"]["для_рішень"]), ("інше число", "−9 %", "так"))

    def test_ні_і_повторний_засів(self):
        ВЛ.вирішити(self.с, self.ід, "ні")
        from app.core.довідники import засів
        засів.завантажити(self.с)
        р = self.с.запис(ВЛ.ДОВІДНИК, self.ід)
        self.assertEqual((р["дані"]["стан"], р["дані"]["для_рішень"]), ("відхилено", "ні"), "засів не скасовує рішення")
        with self.assertRaises(ValueError):
            ВЛ.вирішити(self.с, self.ід, "можливо")

    def test_джерела_в_довіднику_джерел(self):
        р = self.с.запис(ВЛ.ДОВІДНИК, self.ід)
        for д in р["джерела"]:
            self.assertIsNotNone(self.с.запис(С.ДЖЕРЕЛА, д["джерело"]))
        from app.core.довідники import шари as Ш
        with self.assertRaises(Ш.ПозаІнтерфейсом):         # «На валідацію» — лише адмінська частина (DEC-199)
            self.ЗН.знання_пакети(self.корінь, {})
        with mock.patch.dict(os.environ, {"FF_ADMIN": "1"}):
            пакети = self.ЗН.знання_пакети(self.корінь, {"адмін": "1"})
        # чекають — ще без відповіді Власника (у випуску кухні частина вже має відповідь)
        self.assertEqual(пакети["чекають"], sum(1 for п in пакети["пакети"] if п["дані"].get("стан") == "новий"))
        self.assertTrue(all(п["джерела"] for п in пакети["пакети"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
