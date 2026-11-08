# -*- coding: utf-8 -*-
"""Засів загальної бази з AgroPlace: повнота, джерела, зв'язки, правки не затираються (Е3)."""
import json
import os
import shutil
import sys
import tempfile
import unittest

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if КОРІНЬ not in sys.path:
    sys.path.insert(0, КОРІНЬ)

from app.core.довідники import засів as З, сховище as С  # noqa: E402


def _знімок(довідник):
    with open(os.path.join(З.ТЕКА, довідник + ".json"), encoding="utf-8") as ф:
        return json.load(ф)


class Засів(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.тека = tempfile.mkdtemp(prefix="ff-засів-")
        cls.с = С.Сховище(С.шлях_загальної(cls.тека), С.ЗАГАЛЬНА)
        cls.підсумок = З.завантажити(cls.с)

    @classmethod
    def tearDownClass(cls):
        cls.с.закрити()
        shutil.rmtree(cls.тека, ignore_errors=True)

    def test_кожен_запис_знімка_завантажено(self):
        # довідник кухні з випуску (DEC-198 крок 3) береться лише з випуску `засів/кухня/`
        випуск = set((З._маніфест_кухні(З.ТЕКА) or {}).get("довідники") or {})
        for довідник in З.ПОРЯДОК:
            ідентифікатори = set()
            теки = (os.path.join(З.ТЕКА, "кухня"),) if довідник in випуск else (З.ТЕКА, os.path.join(З.ТЕКА, З.ДОШУК))
            for тека in теки:
                шлях = os.path.join(тека, довідник + ".json")
                if os.path.isfile(шлях):
                    with open(шлях, encoding="utf-8") as ф:
                        ідентифікатори |= {С.ідентифікатор(довідник, р["дані"]) for р in json.load(ф)["записи"]}
            if not ідентифікатори:
                continue
            with self.subTest(довідник=довідник):
                self.assertEqual(self.с.кількість(довідник), len(ідентифікатори))

    def test_дошук_лише_з_перевіреними_посиланнями(self):
        """Шар «дошук» (Е11): кожен запис має джерело-посилання з датою перевірки."""
        тека = os.path.join(З.ТЕКА, З.ДОШУК)
        for файл in sorted(os.listdir(тека)):
            with open(os.path.join(тека, файл), encoding="utf-8") as ф:
                знімок = json.load(ф)
            for р in знімок["записи"]:
                with self.subTest(файл=файл, дані=str(р["дані"])[:60]):
                    self.assertTrue(р["джерела"])
                    for ключ in р["джерела"]:
                        д = знімок["джерела"][ключ]
                        if ключ.startswith("url:"):
                            self.assertTrue(д["посилання"].startswith("https://") or д["посилання"].startswith("http://"))
                            self.assertRegex(д.get("дата_перевірки") or "", r"^\d{4}-\d{2}-\d{2}$")

    def test_ціни_з_різними_базисами_не_злипаються(self):
        пшениця = [р["дані"] for р in self.с.записи("ціни") if р["дані"]["товар"] == "Пшениця 2 клас"]
        self.assertGreaterEqual(len({д.get("базис") for д in пшениця}), 2)

    def test_жодного_запису_без_джерела(self):
        for довідник in З.ПОРЯДОК:
            for р in self.с.записи(довідник):
                self.assertTrue(self.с.джерела_запису(довідник, р["ід"]), "%s %s без джерела" % (довідник, р["ід"]))

    def test_зв_язки_розв_язані(self):
        for р in self.с.записи("сорти", ліміт=200):
            self.assertIsNotNone(self.с.запис("культури", р["дані"]["культура"]))
        склад = [x for р in self.с.записи("препарати") for x in (р["дані"].get("склад") or [])]
        нерозв = [x for x in склад if x.get("не_розв_язано")]
        self.assertLess(len(нерозв) / max(len(склад), 1), 0.02, "нерозв'язаних речовин у складі понад 2 %")
        for x in склад:
            if not x.get("не_розв_язано"):
                self.assertIsNotNone(self.с.запис("діючі_речовини", x["речовина"]))

    def test_основні_обсяги_agroplace(self):
        self.assertGreaterEqual(self.с.кількість("сорти"), 3000)
        self.assertGreaterEqual(self.с.кількість("препарати"), 1600)
        self.assertGreaterEqual(self.с.кількість("культури"), 21)
        self.assertGreaterEqual(self.с.кількість("добрива"), 95)
        кук = next(р for р in self.с.записи("культури") if р["дані"]["назва"] == "Кукурудза")
        self.assertEqual(кук["дані"]["синоніми"], "Кукурудза на зерно")

    def test_повторне_завантаження_нічого_не_змінює_і_не_затирає_правок(self):
        кук = next(р for р in self.с.записи("культури") if р["дані"]["назва"] == "Кукурудза")
        дж = self.с.джерела_запису("культури", кук["ід"])[0]["джерело"]
        self.с.зберегти("культури", {"ph_оптимум": "6,0–7,0 (правка консультанта)"}, ід=кук["ід"], хто="Власник")
        повторно = З.завантажити(self.с)
        self.assertTrue(all(п["нових"] == 0 for п in повторно.values()), повторно)
        self.assertEqual(self.с.запис("культури", кук["ід"])["дані"]["ph_оптимум"], "6,0–7,0 (правка консультанта)")
        self.assertTrue(дж)


if __name__ == "__main__":
    unittest.main(verbosity=2)
