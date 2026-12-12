# -*- coding: utf-8 -*-
"""Щоденна перевірка стану (DEC-209 п. 4, ІП-51): зелене лише коли все зелене; червона сторожа, зіпсована чи стара
копія, невдала копія на Диск — червоне з HTML у «Завантаження»; NOT RUN — код 2, не «зелене»; пише лише `_стан/`."""
import datetime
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
import щоденна_перевірка as Щ  # noqa: E402
from test_резерв import _дзеркало_python  # noqa: E402


class ЩоденнаПеревірка(unittest.TestCase):
    def setUp(self):
        self.тимч = tempfile.mkdtemp(prefix="тест_щоденної_")
        self.корінь = os.path.join(self.тимч, "робота")
        шлях = os.path.join(self.корінь, Р.ЗАГАЛЬНА)
        os.makedirs(os.path.dirname(шлях))
        з = sqlite3.connect(шлях)
        з.executescript("CREATE TABLE записи(довідник TEXT, ід TEXT, дані TEXT, версія INTEGER, архів INTEGER DEFAULT 0);"
                        "INSERT INTO записи VALUES('сорти','1','{}',1,0),('сорти','2','{}',1,0);")
        з.commit()
        з.close()
        self.ціль = os.path.join(self.тимч, "диск", "FieldFactor_резерв", "робота")
        os.makedirs(os.path.dirname(self.ціль))
        self.завантаження = os.path.join(self.тимч, "Downloads")
        os.makedirs(self.завантаження)
        self.скрипти = os.path.join(self.тимч, "сторожі")
        os.makedirs(self.скрипти)

    def tearDown(self):
        shutil.rmtree(self.тимч, ignore_errors=True)

    def _сторожа(self, ім, друк, код):
        шлях = os.path.join(self.скрипти, ім + ".py")
        with open(шлях, "w", encoding="utf-8") as ф:
            ф.write("import os, sys\nassert os.environ['FF_PRIVATE_ROOT']\nprint(%r)\nsys.exit(%d)\n" % (друк, код))
        return (ім, ім, [шлях], "зелене " + ім, "червоне " + ім)

    def _сторожі(self, **особливі):
        return [особливі.get(ім) or self._сторожа(ім, "PASS", 0) for ім in ("А", "Б", "В")]

    def _копія(self, тека="2026-11-09_1300"):
        дзеркальник = None if shutil.which("robocopy") else _дзеркало_python
        запис, ok = Р.на_диск(self.корінь, self.ціль, тека=тека,
                              друк=lambda *_: None, дзеркальник=дзеркальник)
        self.assertTrue(ok, запис)

    def _прогін(self, сторожі=None):
        # Зовнішні адреси — справжні місця на диску машини (DEC-300); тест комбінує стани й не залежить від них
        # (на GitHub приватних тек немає — П-15). Справжня перевірка адрес лишається в щоденному прогоні.
        звіт = Щ.перевірити_все(self.корінь, перевіряти_задачу=False, сторожі=сторожі or self._сторожі(),
                                зовнішні=lambda: {"код": "ЗШ-1", "назва": "Зовнішні адреси програми",
                                                  "стан": Щ.ЗЕЛЕНЕ, "що": "підміна тесту", "доказ": "тест",
                                                  "сек": 0.0})
        return звіт, Щ.записати(звіт, self.корінь, self.завантаження)

    def _файли(self):
        return sorted(os.path.relpath(os.path.join(т, ф), self.корінь) for т, _, фф in os.walk(self.корінь)
                      for ф in фф if not os.path.relpath(т, self.корінь).startswith("_стан"))

    def test_усе_зелене_код_0_без_html(self):
        self._копія()
        до = self._файли()
        звіт, (шлях, сторінка) = self._прогін()
        self.assertEqual(звіт["загалом"], Щ.ЗЕЛЕНЕ, звіт)
        self.assertEqual(звіт["код"], 0)
        self.assertIsNone(сторінка)
        self.assertEqual(self._файли(), до, "перевірка нічого не пише, крім _стан/")
        with open(шлях, encoding="utf-8") as ф:
            записано = json.load(ф)
        self.assertEqual(os.path.dirname(шлях), os.path.join(self.корінь, "_стан"))
        self.assertTrue(os.path.basename(шлях).startswith("стан_"))
        self.assertEqual([п["код"] for п in записано["перевірки"]], ["А", "Б", "В", "С-07, С-09", "С-11", "С-08", "ЗШ-1"])
        self.assertIn("ціла", записано["перевірки"][3]["що"])

    def test_червона_сторожа_червоне_з_html(self):
        self._копія()
        звіт, (_, сторінка) = self._прогін(self._сторожі(Б=self._сторожа("Б", "знайдено", 1)))
        self.assertEqual((звіт["загалом"], звіт["код"]), (Щ.ЧЕРВОНЕ, 1))
        self.assertEqual([п["код"] for п in звіт["перевірки"] if п["стан"] == Щ.ЧЕРВОНЕ], ["Б"])
        self.assertTrue(сторінка and os.path.dirname(сторінка) == self.завантаження)
        with open(сторінка, encoding="utf-8") as ф:
            текст = ф.read()
        self.assertIn("Перевірити", текст)
        self.assertIn("червоне Б", текст)
        # наступний прогін бачить, що червоне зникло
        звіт2, _ = self._прогін()
        self.assertEqual(звіт2["зникло_червоне"], ["Б"])

    def test_not_run_код_2(self):
        self._копія()
        звіт, (_, сторінка) = self._прогін(self._сторожі(В=self._сторожа("В", "NOT RUN: немає джерела", 1)))
        self.assertEqual((звіт["загалом"], звіт["код"]), (Щ.NOT_RUN, 2))
        self.assertIsNone(сторінка, "NOT RUN — не червоне, сторінки немає")

    def test_зіпсована_копія_червона(self):
        self._копія()
        тека = os.path.join(self.корінь, "_резерв", Р.ЩОДЕННІ, "2026-11-09_1300")
        with open(os.path.join(тека, "знання.sqlite"), "r+b") as ф:
            ф.seek(200)
            ф.write(b"\xff" * 32)
        звіт, _ = self._прогін()
        копія = звіт["перевірки"][3]
        self.assertEqual(копія["стан"], Щ.ЧЕРВОНЕ)
        self.assertIn("пошкоджена", копія["що"])

    def test_копія_старша_за_добу_червона(self):
        self._копія()
        тека = os.path.join(self.корінь, "_резерв", Р.ЩОДЕННІ, "2026-11-09_1300")
        м = Р._прочитати_маніфест(тека)
        м["перевірено"] = (datetime.datetime.now() - datetime.timedelta(hours=30)).isoformat(timespec="seconds")
        Р._записати_маніфест(тека, м)
        звіт, _ = self._прогін()
        self.assertEqual(звіт["перевірки"][3]["стан"], Щ.ЧЕРВОНЕ)
        self.assertIn("старша за добу", звіт["перевірки"][3]["що"])

    def test_копії_немає_і_диск_не_вдався_червоне(self):
        звіт, _ = self._прогін()
        self.assertEqual(звіт["перевірки"][3]["стан"], Щ.ЧЕРВОНЕ)
        self.assertEqual(звіт["перевірки"][4]["стан"], Щ.ЧЕРВОНЕ)
        os.makedirs(os.path.join(self.корінь, "_резерв"), exist_ok=True)
        with open(os.path.join(self.корінь, "_резерв", Р.ДЗЕРКАЛО), "w", encoding="utf-8") as ф:
            ф.write(json.dumps({"коли": datetime.datetime.now().isoformat(timespec="seconds"), "ok": False,
                                "біда": "Google Диск не підключено"}, ensure_ascii=False) + "\n")
        звіт, _ = self._прогін()
        self.assertIn("не підключено", звіт["перевірки"][4]["що"])

    def test_немає_приватного_кореня_not_run(self):
        звіт = Щ.перевірити_все(os.path.join(self.тимч, "немає"), перевіряти_задачу=False, сторожі=self._сторожі())
        self.assertEqual((звіт["загалом"], звіт["код"]), (Щ.NOT_RUN, 2))


if __name__ == "__main__":
    unittest.main()
