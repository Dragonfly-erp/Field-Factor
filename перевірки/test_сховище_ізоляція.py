# -*- coding: utf-8 -*-
"""Хвиля 16: тест-запобіжник ізоляції БД у `сховище.py:шлях_загальної`.

Перевіряє, що:
  1. `сховище.шлях_загальної(temp_dir)` НЕ перехоплюється змінною `FF_KNOWLEDGE_DB`,
     тож герметичні тести не можуть записати тестові рядки (`ЯЄ-ТП-*`, `ПМ-N-НОВЕ` тощо)
     у живу `знання.sqlite`.
  2. `сховище.шлях_бази_знань(корінь)` і далі поважає `FF_KNOWLEDGE_DB` першим пріоритетом.
  3. `кухня_ротації.завантажити(temp_dir)` та `кухня_сівби.завантажити(temp_dir)` читають
     саме з `temp_dir`, а без аргументу (`корінь=None`) читають із `FF_KNOWLEDGE_DB`
     (включно з нестандартним іменем файла SQLite).
"""
from __future__ import annotations

import hashlib
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if КОРІНЬ not in sys.path:
    sys.path.insert(0, КОРІНЬ)

from app.core import кухня_ротації as КР  # noqa: E402
from app.core import кухня_сівби as КС  # noqa: E402
from app.core.довідники import кухня_як_є as ЯЄ  # noqa: E402
from app.core.довідники import сховище as С  # noqa: E402


def _sha256(шлях: str) -> str:
    h = hashlib.sha256()
    with open(шлях, "rb") as ф:
        for блок in iter(lambda: ф.read(65536), b""):
            h.update(блок)
    return h.hexdigest()


class TestСховищеІзоляція(unittest.TestCase):
    def setUp(self):
        self.live_dir = tempfile.mkdtemp(prefix="ff-iso-live-")
        self.test_dir = tempfile.mkdtemp(prefix="ff-iso-test-")
        self.live_db = os.path.join(self.live_dir, "custom_live_knowledge.sqlite")
        з = С.Сховище(self.live_db)
        дж = з.зберегти("джерела", {"назва": "імітація живої бази"})
        self.live_id = з.зберегти(
            "параметри_методик",
            dict(
                код="ЯЄ-ЖИВА-001",
                назва="Живий маркер",
                рішення="азот",
                тип_походження="технічний крок чи округлення",
                значення="42",
                одиниця="кг/га",
                стан=ЯЄ.ЯК_Є,
            ),
            [дж],
        )
        з.з.execute("PRAGMA journal_mode=DELETE")
        з.закрити()
        self.live_sha_before = _sha256(self.live_db)

    def tearDown(self):
        ЯЄ.забути(КР.ЗНІМОК)
        ЯЄ.забути(КС.ЗНІМОК)
        shutil.rmtree(self.live_dir, ignore_errors=True)
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_shlyakh_zagalnoyi_ignores_ff_knowledge_db_and_protects_live_db(self):
        очікуваний = os.path.join(self.test_dir, "_база_знань", "знання.sqlite")
        with mock.patch.dict(os.environ, {"FF_KNOWLEDGE_DB": self.live_db}):
            шлях = С.шлях_загальної(self.test_dir)
            self.assertEqual(os.path.abspath(шлях), os.path.abspath(очікуваний))
            self.assertNotEqual(os.path.abspath(шлях), os.path.abspath(self.live_db))

            # Запис тестового сміття в `шлях_загальної(test_dir)` не має торкатися live_db
            з = С.Сховище(шлях)
            try:
                дж = з.зберегти("джерела", {"назва": "герметичний тест"})
                tp_id = з.зберегти(
                    "параметри_методик",
                    dict(
                        код="ЯЄ-ТП-001",
                        назва="Тестове сміття",
                        рішення="інше",
                        тип_походження="технічний крок чи округлення",
                        значення="999",
                        стан=ЯЄ.ЯК_Є,
                    ),
                    [дж],
                )
                pm_id = з.зберегти(
                    "параметри_методик",
                    dict(
                        код="ПМ-N-НОВЕ",
                        назва="Тестове сміття 2",
                        рішення="азот",
                        тип_походження="технічний крок чи округлення",
                        значення="111",
                        стан=ЯЄ.ЯК_Є,
                    ),
                    [дж],
                )
            finally:
                з.закрити()

            self.assertEqual(С.шлях_загальної(""), "")
            self.assertEqual(
                os.path.abspath(С.шлях_бази_знань(КОРІНЬ)),
                os.path.abspath(self.live_db),
            )

        self.assertEqual(_sha256(self.live_db), self.live_sha_before)
        перевірка_live = С.Сховище(self.live_db, С.ЗАГАЛЬНА)
        try:
            self.assertIsNone(перевірка_live.запис("параметри_методик", tp_id))
            self.assertIsNone(перевірка_live.запис("параметри_методик", pm_id))
            self.assertIsNotNone(перевірка_live.запис("параметри_методик", self.live_id))
            live_codes = {р[0] for р in перевірка_live.з.execute(
                "SELECT json_extract(дані, '$.код') FROM записи WHERE довідник='параметри_методик'"
            ).fetchall()}
            self.assertIn("ЯЄ-ЖИВА-001", live_codes)
            self.assertNotIn("ЯЄ-ТП-001", live_codes)
            self.assertNotIn("ПМ-N-НОВЕ", live_codes)
        finally:
            перевірка_live.закрити()

        перевірка_test = С.Сховище(очікуваний, С.ЗАГАЛЬНА)
        try:
            self.assertIsNotNone(перевірка_test.запис("параметри_методик", tp_id))
            self.assertIsNotNone(перевірка_test.запис("параметри_методик", pm_id))
        finally:
            перевірка_test.закрити()

    def test_rotation_and_sowing_kitchen_respect_explicit_dir_and_env_file(self):
        # Готуємо тестову базу зі специфічним кодом ротації та сівби
        код_рот = КР.УСІ_КОДИ[0]
        код_сів = КС.КОДИ_ЗАПИСІВ[0]
        test_db = os.path.join(self.test_dir, "_база_знань", "знання.sqlite")
        з = С.Сховище(test_db)
        try:
            дж = з.зберегти("джерела", {"назва": "тест ізоляції кухонь"})
            з.зберегти(
                "параметри_методик",
                dict(
                    код=код_рот,
                    назва="Тест ротації",
                    рішення="ротація",
                    тип_походження="технічний крок чи округлення",
                    значення="77",
                    стан=ЯЄ.ЯК_Є,
                ),
                [дж],
            )
            з.зберегти(
                "параметри_методик",
                dict(
                    код=код_сів,
                    назва="Тест сівби",
                    рішення="норма висіву",
                    тип_походження="технічний крок чи округлення",
                    значення="88",
                    стан=ЯЄ.ЯК_Є,
                ),
                [дж],
            )
            з.з.execute("PRAGMA journal_mode=DELETE")
        finally:
            з.закрити()

        # У live_db кладемо інше значення для тих самих кодів
        з_live = С.Сховище(self.live_db)
        try:
            дж_live = з_live.зберегти("джерела", {"назва": "жива база кухонь"})
            з_live.зберегти(
                "параметри_методик",
                dict(
                    код=код_рот,
                    назва="Жива ротація",
                    рішення="ротація",
                    тип_походження="технічний крок чи округлення",
                    значення="11",
                    стан=ЯЄ.ЯК_Є,
                ),
                [дж_live],
            )
            з_live.зберегти(
                "параметри_методик",
                dict(
                    код=код_сів,
                    назва="Жива сівба",
                    рішення="норма висіву",
                    тип_походження="технічний крок чи округлення",
                    значення="22",
                    стан=ЯЄ.ЯК_Є,
                ),
                [дж_live],
            )
            з_live.з.execute("PRAGMA journal_mode=DELETE")
        finally:
            з_live.закрити()
        sha_live_after_seed = _sha256(self.live_db)

        with mock.patch.dict(os.environ, {"FF_KNOWLEDGE_DB": self.live_db}):
            # 1. Явна тека test_dir має читатися саме з test_dir, а НЕ з FF_KNOWLEDGE_DB
            self.assertEqual(os.path.abspath(КР._шлях_бази(self.test_dir)), os.path.abspath(test_db))
            self.assertEqual(os.path.abspath(КС._шлях_бази(self.test_dir)), os.path.abspath(test_db))
            рот_test = КР.завантажити(self.test_dir)
            self.assertEqual(str(рот_test[код_рот]["дані"]["значення"]), "77")
            сів_test = КС.завантажити(self.test_dir)
            self.assertIn(код_сів, КС.КОДИ_ЗАПИСІВ)
            self.assertIsInstance(сів_test, dict)
            # Перевіримо напряму знімок сівби (оскільки значення може не пройти розбір числа)
            зн_сів_test = ЯЄ.знімок(КС.ЗНІМОК, КС._шлях_бази(self.test_dir),
                                    коди=КС.КОДИ_ЗАПИСІВ, спосіб=ЯЄ.ЧИННЕ_АБО_ЯК_Є, довідник=КС.ДОВІДНИК)
            self.assertEqual(str(зн_сів_test.запис(код_сів)["дані"]["значення"]), "88")

            # 2. Без явної теки (корінь=None) має читатися нестандартний шлях із FF_KNOWLEDGE_DB
            self.assertEqual(os.path.abspath(КР._шлях_бази(None)), os.path.abspath(self.live_db))
            self.assertEqual(os.path.abspath(КС._шлях_бази(None)), os.path.abspath(self.live_db))
            рот_live = КР.завантажити(None)
            self.assertEqual(str(рот_live[код_рот]["дані"]["значення"]), "11")
            КС.завантажити(None)
            зн_сів_live = ЯЄ.знімок(КС.ЗНІМОК, КС._шлях_бази(None),
                                    коди=КС.КОДИ_ЗАПИСІВ, спосіб=ЯЄ.ЧИННЕ_АБО_ЯК_Є, довідник=КС.ДОВІДНИК)
            self.assertEqual(str(зн_сів_live.запис(код_сів)["дані"]["значення"]), "22")

        self.assertEqual(_sha256(self.live_db), sha_live_after_seed)


if __name__ == "__main__":
    unittest.main()
