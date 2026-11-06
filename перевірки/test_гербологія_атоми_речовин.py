# -*- coding: utf-8 -*-
"""Н-2 (DEC-150, DEC-146): атоми гербіцидних діючих речовин — повнота й провенанс.

1. Перелік повний: кожна гербіцидна речовина (є в офіційному списку HRAC 2026), що трапляється в довіднику ЗЗР,
   продуктах Спектр-Агро 2027 або в гербіцидних рядках книг захисту 8 культур, має атоми в
   `пакети_даних/гербологія/атоми_речовин.csv`. Нова речовина в книзі без атомів — червоний тест (перезібрати).
2. Кожна речовина має обовʼязкові атоми: клас, групи HRAC / WSSA, мішень, механізм, поглинання, переміщення,
   ґрунт (розчинність, Koc, DT50, волога, гумус, гранулометрія), післядія, температура, спектр (злакові, дводольні,
   багаторічні, чому), толерантність і механізм вибірковості для кожної з 8 культур, ризик резистентності, доза.
3. Провенанс: кожен атом має джерело, рік (крім «невідомо»), впевненість і спосіб отримання; «невідомо» — з причиною.
4. Джерела Н-2 є в спільному `джерела.csv`, ід унікальні.
5. Вибіркові агрономічні звірки (мішень ACCase і дводольні, технології соняшнику, неселективні речовини).

Збирач потребує звітів PPDB у `робота/`; тест — ні (читає готовий CSV і пакети в Git).
"""
import collections
import csv
import importlib.util
import os
import sys
import unittest

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, КОРІНЬ)
ТЕКА = os.path.join(КОРІНЬ, "пакети_даних", "гербологія")
sys.path.insert(0, ТЕКА)

КУЛЬТУРИ = ["кукурудза", "пшениця", "жито", "соя", "горох", "ріпак", "соняшник", "гречка"]
ОБОВʼЯЗКОВІ = (["хімічний_клас_HRAC", "група_HRAC", "група_HRAC_літера", "група_WSSA", "мішень", "механізм_загибелі", "поглинання",
                "переміщення", "розчинність_у_воді", "Koc", "DT50_ґрунт_типовий", "ґрунтова_дія", "потреба_у_волозі", "залежність_від_гумусу",
                "залежність_від_гранулометрії", "післядія_ризик", "температурні_умови", "спектр_злакові", "спектр_дводольні",
                "спектр_багаторічні", "спектр_пояснення", "ризик_резистентності", "доза_д_р", "назва_укр"]
               + ["толерантність_" + к for к in КУЛЬТУРИ] + ["вибірковість_" + к for к in КУЛЬТУРИ])
ПОЛЯ = ["речовина", "ключ_HRAC", "атом", "значення", "одиниця", "джерело", "сторінка_url", "рік", "впевненість", "як_отримано", "примітка"]


def _збирач():
    шлях = os.path.join(ТЕКА, "зібрати_атоми_речовин.py")
    spec = importlib.util.spec_from_file_location("зібрати_атоми_речовин", шлях)
    м = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(м)
    return м


def _рядки():
    with open(os.path.join(ТЕКА, "атоми_речовин.csv"), encoding="utf-8", newline="") as ф:
        ч = csv.DictReader(ф)
        return ч.fieldnames, list(ч)


class АтомиРечовин(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.поля, cls.р = _рядки()
        cls.за = collections.defaultdict(dict)
        for х in cls.р:
            cls.за[х["ключ_HRAC"]].setdefault(х["атом"], х)

    def test_колонки(self):
        self.assertEqual(self.поля, ПОЛЯ)

    def test_перелік_повний(self):
        перелік = _збирач().зібрати_перелік()
        бракує = sorted(set(перелік) - set(self.за))
        self.assertFalse(бракує, "речовини без атомів (перезібрати збирачем): %s" % бракує)
        self.assertGreaterEqual(len(self.за), 100)

    def test_обовʼязкові_атоми(self):
        for к, атоми in self.за.items():
            with self.subTest(речовина=к):
                бракує = [а for а in ОБОВʼЯЗКОВІ if а not in атоми]
                self.assertFalse(бракує, бракує)

    def test_провенанс(self):
        for х in self.р:
            with self.subTest(речовина=х["ключ_HRAC"], атом=х["атом"]):
                self.assertTrue(х["джерело"].strip())
                self.assertIn(х["як_отримано"], ("взято", "виведено", "невідомо"))
                self.assertIn(х["впевненість"], ("висока", "середня", "низька", "—"))
                if х["значення"] == "невідомо":
                    self.assertEqual(х["як_отримано"], "невідомо")
                    self.assertTrue(х["примітка"].strip(), "«невідомо» без причини")
                else:
                    self.assertNotEqual(х["як_отримано"], "невідомо")
                    self.assertNotEqual(х["впевненість"], "—")
                    self.assertTrue(х["рік"].strip(), "атом без року джерела")
                if х["як_отримано"] == "виведено":
                    self.assertTrue(х["примітка"].strip() or х["джерело"].strip(), "виведене без правила")

    def test_числа_ppdb(self):
        for к, атоми in self.за.items():
            for а in ("Koc", "DT50_ґрунт_типовий", "розчинність_у_воді"):
                з = атоми[а]["значення"]
                if з != "невідомо" and а != "розчинність_у_воді":
                    with self.subTest(речовина=к, атом=а):
                        float(з.replace(" ", ""))

    def test_джерела(self):
        з = _збирач()
        with open(os.path.join(ТЕКА, "джерела.csv"), encoding="utf-8", newline="") as ф:
            ч = csv.DictReader(ф)
            рядки = list(ч)
            ключ = ч.fieldnames[0]
        іди = [р[ключ] for р in рядки]
        self.assertEqual(len(іди), len(set(іди)), "ід джерел не унікальні")
        мої = {і for і in іди if і.startswith("Н2-")}
        self.assertEqual(мої, {"Н2-" + к for к in з.З.ДЖЕРЕЛА})

    def test_агрономія(self):
        def зн(к, а):
            return self.за[к][а]["значення"]
        self.assertEqual(зн("clomazone", "група_HRAC"), "13")
        self.assertEqual(зн("metolachlor", "група_HRAC"), "15")
        # ACCase-граміциди: дводольна культура стійка за будовою мішені, кукурудза чутлива
        for к in ("clethodim", "quizalofop-ethyl", "fluazifop-butyl", "propaquizafop"):
            for культ in ("соя", "ріпак", "соняшник", "горох", "гречка"):
                self.assertTrue(зн(к, "толерантність_" + культ).startswith("толерантна"), (к, культ))
            self.assertTrue(зн(к, "толерантність_кукурудза").startswith("чутлива") or "застосовується" not in зн(к, "толерантність_кукурудза"), к)
        self.assertIn("ExpressSun", зн("tribenuron-methyl", "толерантність_соняшник"))
        self.assertIn("Clearfield", зн("imazamox", "толерантність_соняшник"))
        for к in ("glyphosate", "glufosinate-ammonium", "diquat"):
            for культ in КУЛЬТУРИ:
                self.assertTrue(зн(к, "толерантність_" + культ).startswith("чутлива"), (к, культ))
        self.assertIn("паросток", зн("metolachlor", "поглинання"))
        self.assertIn("листя", зн("clethodim", "поглинання"))
        self.assertIn("флоема", зн("clopyralid", "переміщення"))
        # дози в межах здорового глузду (г д. р./га)
        for к, межа in (("tribenuron-methyl", 60), ("metsulfuron-methyl", 15), ("pendimethalin", 3000), ("chlorsulfuron", 30),
                        ("sulfentrazone", 500), ("pyroxasulfone", 300)):
            мін, макс = (float(х) for х in (зн(к, "доза_д_р") + "–" + зн(к, "доза_д_р")).split("–")[:2])
            self.assertLessEqual(макс, межа, к)


class Н2б(unittest.TestCase):
    """Н-2б: звірка джерел, дози, сульфонілсечовини на соняшнику, бали ґрунту, гербіциди в таблиці толерантності."""

    @classmethod
    def setUpClass(cls):
        _, cls.р = _рядки()
        cls.за = collections.defaultdict(dict)
        for х in cls.р:
            cls.за[х["ключ_HRAC"]].setdefault(х["атом"], х)
        cls.з = _збирач()

    def test_монографія_не_єдине_джерело(self):
        """Незвірена монографія (Shaner 2014) більше не є джерелом жодного атома."""
        назва = self.з.З.ДЖЕРЕЛА["SHANER2014"]["назва"]
        self.assertFalse([х for х in self.р if х["джерело"].startswith(назва)])

    def test_статті_вибірковості_звірені(self):
        for (реч, культ), (текст, дж, впевн) in self.з.З.ВИБІРКОВІСТЬ.items():
            for д in дж:
                with self.subTest(речовина=реч, культура=культ, джерело=д):
                    self.assertIn("звірено", self.з.З.ДЖЕРЕЛА[д]["тип"])

    def test_дози_майже_всі(self):
        невідомі = [к for к, а in self.за.items() if а["доза_д_р"]["значення"] == "невідомо"]
        self.assertLessEqual(len(невідомі), 3, невідомі)

    def test_сульфонілсечовини_на_класичному_соняшнику(self):
        т = self.за["ethametsulfuron-methyl"]["толерантність_соняшник"]["значення"]
        self.assertTrue(т.startswith("чутлива"), т)
        for х in self.р:
            if х["атом"] == "толерантність_соняшник" and "Sulfonylurea" in self.за[х["ключ_HRAC"]].get("хімічний_клас_HRAC", {}).get("значення", ""):
                with self.subTest(речовина=х["ключ_HRAC"]):
                    self.assertFalse(х["значення"].startswith("толерантна (застосовується"), х["значення"])

    def test_бали_ґрунту_для_всіх(self):
        for к, а in self.за.items():
            for атом in ("потреба_у_волозі", "залежність_від_гумусу", "залежність_від_гранулометрії"):
                with self.subTest(речовина=к, атом=атом):
                    self.assertRegex(а[атом]["значення"], r"^[1-9] з 9$")

    def test_гербіциди_в_таблиці_толерантності(self):
        with open(os.path.join(ТЕКА, "толерантність_гербіцидів.csv"), encoding="utf-8-sig", newline="") as ф:
            р = list(csv.DictReader(ф))
        self.assertTrue(р and all(х["клас"] == "гербіцид" for х in р))
        with open(os.path.join(ТЕКА, "толерантність_культур.csv"), encoding="utf-8-sig", newline="") as ф:
            поля_з10 = csv.DictReader(ф).fieldnames
        with open(os.path.join(ТЕКА, "толерантність_гербіцидів.csv"), encoding="utf-8-sig", newline="") as ф:
            self.assertEqual(csv.DictReader(ф).fieldnames, поля_з10, "колонки — як у таблиці З-10")
        пари = {(х["культура"], х["речовина"]) for х in р}
        культури = ("Кукурудза на зерно", "Пшениця озима", "Жито озиме", "Соя", "Горох", "Ріпак озимий", "Соняшник", "Гречка")
        for к, а in self.за.items():
            for культ in культури:
                self.assertIn((культ, а["назва_укр"]["речовина"].lower()), пари)
        for х in р:
            self.assertIn(х["висновок"], ("толерантна", "чутлива", "невідомо"))
        mcpa = {х["висновок"] for х in р if х["культура"] == "Гречка" and х["речовина"] == "mcpa"}
        self.assertEqual(mcpa, {"чутлива"})


if __name__ == "__main__":
    unittest.main()
