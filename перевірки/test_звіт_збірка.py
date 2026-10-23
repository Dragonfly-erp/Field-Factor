# -*- coding: utf-8 -*-
"""Збірка екранів звіту програмою (план робочого фактора, B5).

Синтетичне господарство з крихітним конвеєром: скрипт пише out/ з бази.
Перевіряється: показаний звіт не змінюється збіркою; розбіжність стає
кандидатом; заміна — лише з підписом, попередній — в архіві й повертається;
власна база господарства доходить до кандидата.
"""
import json
import os
import shutil
import sys
import tempfile
import unittest

КОРІНЬ_ПРОДУКТУ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, КОРІНЬ_ПРОДУКТУ)

from app.core import звіт_збірка as ЗЗ  # noqa: E402

СКРИПТ = '''import json, pathlib
ТЕКА = pathlib.Path(__file__).parent
база = json.load(open(ТЕКА.parent.parent / "_АІК_база" / "проміжне" / "yields_all.json", encoding="utf-8"))
(ТЕКА / "out").mkdir(exist_ok=True)
json.dump({"сума": sum(р["т"] for р in база)}, open(ТЕКА / "out" / "число.json", "w", encoding="utf-8"))
'''


def _записати(шлях, дані):
    os.makedirs(os.path.dirname(шлях), exist_ok=True)
    with open(шлях, "w", encoding="utf-8") as ф:
        ф.write(дані if isinstance(дані, str) else json.dumps(дані))


class ЗбіркаЗвіту(unittest.TestCase):
    def setUp(self):
        self.корінь = tempfile.mkdtemp(prefix="ff_тест_звіту_")
        self.г = "Синтетичне"
        ферма = os.path.join(self.корінь, self.г)
        os.makedirs(os.path.join(ферма, "П1"))
        self.пайп = os.path.join(ферма, "_АІК_звіт", "pipeline")
        _записати(os.path.join(self.пайп, "build_01.py"), СКРИПТ)
        _записати(os.path.join(ферма, "_АІК_база", "проміжне", "yields_all.json"), [{"т": 2}, {"т": 3}])
        _записати(os.path.join(self.пайп, "out", "число.json"), json.dumps({"сума": 5}))
        self.показаний = os.path.join(self.пайп, "out", "число.json")

    def tearDown(self):
        shutil.rmtree(self.корінь, ignore_errors=True)

    def _зібрати(self):
        return ЗЗ.зібрати_кандидата(self.корінь, self.г, кроки=("build_01",))

    def _показане(self):
        with open(self.показаний, encoding="utf-8") as ф:
            return json.load(ф)

    def test_той_самий_вихід_нічого_не_замінює(self):
        п = self._зібрати()
        self.assertEqual(п["state"], "SAME_AS_PUBLISHED", п)
        self.assertIsNone(ЗЗ.кандидат(self.корінь, self.г))

    def test_нові_дані_стають_кандидатом_а_не_показаним(self):
        _записати(os.path.join(self.корінь, self.г, "_АІК_база", "проміжне", "yields_all.json"),
                  [{"т": 2}, {"т": 4}])
        п = self._зібрати()
        self.assertEqual(п["state"], "CANDIDATE_DIFFERS_NEEDS_OWNER")
        self.assertEqual(п["changed_files"], ["число.json"])
        self.assertEqual(self._показане(), {"сума": 5})
        self.assertIsNotNone(ЗЗ.кандидат(self.корінь, self.г))

    def test_заміна_лише_з_підписом_і_повертається(self):
        _записати(os.path.join(self.корінь, self.г, "_АІК_база", "проміжне", "yields_all.json"),
                  [{"т": 10}])
        self._зібрати()
        self.assertFalse(ЗЗ.прийняти_кандидата(self.корінь, self.г, "власник", "")["ok"])
        self.assertEqual(self._показане(), {"сума": 5})
        р = ЗЗ.прийняти_кандидата(self.корінь, self.г, "власник", "нові врожаї")
        self.assertTrue(р["ok"])
        self.assertEqual(self._показане(), {"сума": 10})
        self.assertIsNone(ЗЗ.кандидат(self.корінь, self.г))
        ЗЗ.повернути(self.корінь, self.г, р["archive"])
        self.assertEqual(self._показане(), {"сума": 5})

    def test_провал_скрипта_видно_і_показане_ціле(self):
        _записати(os.path.join(self.пайп, "build_01.py"), "raise SystemExit('зламано')")
        п = self._зібрати()
        self.assertEqual(п["failed_scripts"], ["build_01"])
        self.assertEqual(п["state"], "SAME_AS_PUBLISHED_WITH_FAILURES")
        self.assertEqual(self._показане(), {"сума": 5})

    def test_господарство_без_конвеєра(self):
        п = ЗЗ.зібрати_кандидата(self.корінь, "Інше")
        self.assertEqual(п["state"], "NO_REPORT_PIPELINE_FOR_THIS_FARM")


    def test_збій_публікації_не_лишає_суміші(self):
        # Аудит 22.10 (F06): два файли звіту; збій на заміні другого — обидва лишаються старими.
        _записати(os.path.join(self.пайп, "build_01.py"), СКРИПТ + (
            'json.dump({"друге": sum(р["т"] for р in база) * 2}, open(ТЕКА / "out" / "друге.json", "w", encoding="utf-8"))\n'))
        _записати(os.path.join(self.пайп, "out", "друге.json"), json.dumps({"друге": 10}))
        _записати(os.path.join(self.корінь, self.г, "_АІК_база", "проміжне", "yields_all.json"), [{"т": 7}])
        self.assertEqual(sorted(self._зібрати()["changed_files"]), ["друге.json", "число.json"])
        справжній, виклики = os.replace, []

        def збій(а, б):
            виклики.append(б)
            if len(виклики) == 2:
                raise OSError("диск зайнятий")
            return справжній(а, б)
        from unittest import mock
        with mock.patch.object(ЗЗ.os, "replace", side_effect=збій):
            with self.assertRaises(OSError):
                ЗЗ.прийняти_кандидата(self.корінь, self.г, "власник", "нові врожаї")
        with open(os.path.join(self.пайп, "out", "друге.json"), encoding="utf-8") as ф:
            self.assertEqual((self._показане(), json.load(ф)), ({"сума": 5}, {"друге": 10}))
        self.assertFalse([ф for ф in os.listdir(os.path.join(self.пайп, "out")) if ф.endswith((".нове", ".повернення"))])
        self.assertIsNotNone(ЗЗ.кандидат(self.корінь, self.г), "кандидат лишився — можна повторити")


if __name__ == "__main__":
    unittest.main()
