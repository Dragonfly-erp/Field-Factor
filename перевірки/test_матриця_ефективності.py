# -*- coding: utf-8 -*-
"""Матриця ефективності «об'єкт × речовина» (рішення Власника 04.11).

Контрольні точки — з джерел, а не з виходу розв'язувача: оцінка береться з джерела найвищого пріоритету, без
усереднення; реєстрація й етикетка в матриці участі не беруть; знімок `матриця_ефективності.csv` збігається з
побудовою (`--записати` — перезаписати знімок після погодженої зміни джерел)."""
import csv
import io
import json
import os
import sys
import unittest

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, КОРІНЬ)

from app.core import матриця_ефективності as МЕ  # noqa: E402

ЗНІМОК = os.path.join(КОРІНЬ, "пакети_даних", "захист_ріпаку", "матриця_ефективності.csv")
ПОЛЯ = ("таблиця", "обʼєкт", "речовини", "клас", "джерело", "як_написано", "строк", "суперечність", "інші")


def _записати():
    with io.open(ЗНІМОК, "w", encoding="utf-8", newline="") as ф:
        п = csv.DictWriter(ф, fieldnames=ПОЛЯ)
        п.writeheader()
        for р in МЕ.знімок("Ріпак озимий"):
            п.writerow(р)


ПАКЕТ_КНИГИ = "ефективність_книги_2026-11-04"
ОСНОВНІ = os.path.join(КОРІНЬ, "пакети_даних", "захист_ріпаку", "основні_обʼєкти.csv")
ПРОГАЛИНИ = os.path.join(КОРІНЬ, "пакети_даних", "захист_ріпаку", "прогалини_книги.csv")


def _пара(о, кл):
    return МЕ.побудувати("Ріпак озимий")["пари"].get((о, кл))


def _пакет_книги_підключено():
    """Чи читає матриця пакет дозібраних таблиць книги (латка сесії А в `матриця_ефективності._записи`)."""
    return any(з["ід"].startswith("ЕФК-") for з in МЕ._записи(*МЕ.ПАКЕТИ["ріпак озимий"]))


class Матриця(unittest.TestCase):
    def test_основне_джерело_гербіцидів_lfl(self):
        е = _пара("alopecurus myosuroides", "clethodim")
        self.assertEqual(е["клас"], "висока")
        self.assertIn("LfL", е["джерело"])
        # LfL позначає «слабше на резистентних біотипах» — досліди на стійких популяціях живуть у таблиці профілю.
        self.assertTrue(е["слабша_на_резистентних"])

    def test_фунгіциди_lfl_перед_ahdb(self):
        е = _пара("sclerotinia sclerotiorum", "prothioconazole")
        self.assertEqual(е["клас"], "середня")              # LfL 5
        self.assertIn("LfL", е["джерело"])
        self.assertIn("висока", {х["клас"] for х in е["інші"]})   # AHDB — лише в доказах
        self.assertTrue(е["суперечність"])

    def test_піретроїди_проти_квіткоїда_слабкі(self):
        self.assertEqual(_пара("brassicogethes aeneus", "lambda-cyhalothrin")["клас"], "слабка")
        self.assertEqual(_пара("brassicogethes aeneus", "acetamiprid")["клас"], "середня")   # JKI перед NORBARAG

    def test_резистентність_не_оцінка(self):
        self.assertIsNone(_пара("sclerotinia sclerotiorum", "fluopyram"))
        self.assertTrue(МЕ.резистентність("Ріпак озимий", "sclerotinia sclerotiorum"))

    def test_суміш_успадковує_складник(self):
        вв = МЕ.варіанти("Ріпак озимий", "гербіцид", [{"ключ": "cirsium arvense"}], ("POST",))
        в = next(х for х in вв if х["ключ"] == "aminopyralid+clopyralid+picloram")
        self.assertEqual(в["оцінки"]["cirsium arvense"]["клас"], "висока")
        self.assertEqual(в["оцінки"]["cirsium arvense"]["успадковано"], "clopyralid+picloram")

    def test_строк_до_сходів_критичний(self):
        вв = МЕ.варіанти("Ріпак озимий", "гербіцид", [{"ключ": "alopecurus myosuroides"}], ("PRE",))
        self.assertFalse(any(х["ключ"] == "clethodim" for х in вв))

    def test_профіль_стійкого_лисохвосту(self):
        об = [{"ключ": "alopecurus myosuroides"}]
        база = {в["ключ"]: в["оцінки"]["alopecurus myosuroides"] for в in МЕ.варіанти("Ріпак озимий", "гербіцид", об, None, {"строк": "POST"})}
        вибір_б = dict(МЕ._ВИБІР)["alopecurus myosuroides"]
        стійкий = {в["ключ"]: в["оцінки"]["alopecurus myosuroides"] for в in МЕ.варіанти(
            "Ріпак озимий", "гербіцид", об, None,
            {"строк": "POST", "стійкість": [{"лат": "Alopecurus myosuroides", "група": "HRAC 1"}]})}
        вибір_с = dict(МЕ._ВИБІР)["alopecurus myosuroides"]
        self.assertEqual((вибір_б["ід"], вибір_с["ід"]), ("Г-ПО", "Г-ПО-ACCase"))
        self.assertEqual(база["cycloxydim"]["клас"], "висока")
        self.assertEqual(стійкий["cycloxydim"]["клас"], "немає дії")       # досліди на стійких популяціях
        self.assertEqual(стійкий["propyzamide"]["клас"], "висока")         # інша група — та сама сила
        # Немає досліду на стійкій популяції — немає застосовної оцінки, а не мовчазна база.
        self.assertNotIn("fluazifop-p-butyl", стійкий)
        self.assertIn("fluazifop-p-butyl", вибір_с["без_оцінки_через_профіль"])

    def test_база_інсектицидів_припущення(self):
        об = [{"ключ": "brassicogethes aeneus"}]
        МЕ.варіанти("Ріпак озимий", "інсектицид", об, None, {})
        self.assertEqual(dict(МЕ._ВИБІР)["brassicogethes aeneus"]["ід"], "І-ЄВР")
        self.assertTrue(dict(МЕ._ВИБІР)["brassicogethes aeneus"]["припущення"])    # планове припущення, не вимір
        чутл = {в["ключ"]: в["оцінки"]["brassicogethes aeneus"]["клас"] for в in МЕ.варіанти(
            "Ріпак озимий", "інсектицид", об, None, {"чутливість": [{"лат": "Brassicogethes aeneus", "група": "IRAC 3"}]})}
        self.assertNotIn("lambda-cyhalothrin", чутл)          # «слабка» бази не переноситься на чутливу популяцію
        self.assertEqual(чутл["acetamiprid"], "середня")       # без IRAC 3 — успадковано з бази

    def test_латинські_ключі(self):
        self.assertEqual(МЕ.лат_ключі("Leptosphaeria maculans / L. biglobosa"),
                         {"leptosphaeria maculans", "leptosphaeria biglobosa"})
        self.assertEqual(МЕ.лат_ключі("Triticum/Hordeum spp. (volunteer)"), {"triticum spp", "hordeum spp"})
        self.assertTrue(МЕ.збіг("triticum aestivum", {"triticum spp"}))

    def test_без_реєстрації_й_етикетки(self):
        with io.open(os.path.join(КОРІНЬ, "app", "core", "матриця_ефективності.py"), encoding="utf-8") as ф:
            текст = ф.read()
        self.assertNotIn("import ззр", текст)
        self.assertNotIn("етикетк", текст.split('"""', 2)[2].replace("Реєстрація, етикетка", ""))

    def test_пакет_книги_цілісний(self):
        """Пакет дозібраних таблиць: кожен запис має джерело з URL і SHA-256 прочитаного файла, клас оцінки — один з
        п'яти, лічильник маніфесту збігається, джерело оцінки — у пріоритетах класу."""
        тека = os.path.join(КОРІНЬ, "пакети_даних", ПАКЕТ_КНИГИ)
        with io.open(os.path.join(тека, "джерела.jsonl"), encoding="utf-8") as ф:
            джерела = {д["ід"]: д for д in (json.loads(р) for р in ф if р.strip())}
        with io.open(os.path.join(тека, "маніфест.json"), encoding="utf-8") as ф:
            маніфест = json.load(ф)
        записи = МЕ._csv(os.path.join(тека, "записи.csv"))
        self.assertEqual(маніфест["рядків"]["записи.csv"], len(записи))
        self.assertEqual(len({з["ід"] for з in записи}), len(записи))
        оцінки = {п["запис"]: п for п in МЕ._csv(os.path.join(КОРІНЬ, "пакети_даних", "захист_ріпаку", "оцінки_записів.csv"))}
        пріоритети = МЕ._csv(os.path.join(КОРІНЬ, "пакети_даних", "захист_ріпаку", "джерела_матриці.csv"))
        for з in записи:
            д = джерела[з["джерело_ід"]]
            self.assertTrue(д["url"].startswith("http") and len(д.get("sha256") or "") == 64, з["ід"])
            self.assertNotIn("етикет", (д["назва"] + д.get("шкала", "")).lower())
            self.assertTrue(з["результат_як_написано"], з["ід"])
            п = оцінки[з["ід"]]
            if п["роль"] == "оцінка":
                self.assertIn(п["клас"], МЕ.КЛАСИ, з["ід"])
                self.assertTrue(any(р["клас"] == з["клас"] and р["джерело_містить"].lower() in д["назва"].lower()
                                    for р in пріоритети), д["назва"])

    def test_джерела_шкідників_після_європейських(self):
        """Таблиці США (інша резистентність популяцій) — нижче за JKI, AHDB, NORBARAG, IOBC."""
        пр = {р["джерело_містить"]: int(р["пріоритет"]) for р in МЕ._csv(os.path.join(
            КОРІНЬ, "пакети_даних", "захист_ріпаку", "джерела_матриці.csv")) if р["клас"] == "інсектицид"}
        for сша in ("Southeastern U.S. Vegetable Crop Handbook", "University of Arizona"):
            self.assertGreater(пр[сша], max(пр[є] for є in ("JKI", "AHDB", "NORBARAG", "IOBC")))

    @unittest.skipUnless(_пакет_книги_підключено(), "пакет книги не підключено (латка сесії А, Б/ЛАТКА_ДЛЯ_А.md)")
    def test_основні_обʼєкти_мають_оцінки_або_прогалину(self):
        """DEC-128 п. 2: кожен основний шкідник ріпаку — щонайменше 2 речовини з оцінкою; бурʼян і хвороба — рядки
        книги; інакше — позначена прогалина з пунктом пошуку (`прогалини_книги.csv`)."""
        пари = МЕ.побудувати("Ріпак озимий")["пари"]
        прогалини = {(р["тип"], р["лат"].lower()) for р in МЕ._csv(ПРОГАЛИНИ) if р["що_шукати"] and р["пункт_плану"]}
        клас = {"бурʼян": "гербіцид", "хвороба": "фунгіцид", "шкідник": "інсектицид"}
        мінімум = {"бурʼян": 1, "хвороба": 1, "шкідник": 2}
        бракує = []
        for р in МЕ._csv(ОСНОВНІ):
            if р["культура"] not in ("усі", "Ріпак озимий") or р["лат"].lower().startswith("brassica napus"):
                continue
            for кл in МЕ.лат_ключі(р["лат"]):
                речовини = {рч for (о, рч), е in пари.items() if е["клас_обʼєкта"] == клас[р["тип"]]
                            and (о == кл or МЕ.збіг(кл, {о}))}
                if len(речовини) < мінімум[р["тип"]] and (р["тип"], р["лат"].lower()) not in прогалини:
                    бракує.append("%s %s (%d)" % (р["тип"], р["лат"], len(речовини)))
        self.assertEqual(бракує, [], "; ".join(бракує))

    @unittest.skipUnless(_пакет_книги_підключено(), "пакет книги не підключено (латка сесії А, Б/ЛАТКА_ДЛЯ_А.md)")
    def test_шкідники_з_таблиць_джерел(self):
        self.assertEqual(_пара("pieris rapae", "chlorantraniliprole")["клас"], "висока")        # SE US: E
        self.assertEqual(_пара("plutella xylostella", "lambda-cyhalothrin")["клас"], "середня")  # SE US: F
        self.assertEqual(_пара("phyllotreta spp", "acetamiprid")["клас"], "добра")              # SE US: G
        self.assertEqual(_пара("brevicoryne brassicae", "pymetrozine")["клас"], "слабка")      # U Arizona: Marginal
        self.assertEqual(_пара("athalia rosae", "deltamethrin")["клас"], "висока")            # Raicu 2019: E 97,3 %
        е = _пара("dasineura brassicae", "lambda-cyhalothrin")                                 # Pavela 2007 перед Vaitelytė
        self.assertEqual((е["клас"], "Pavela" in е["джерело"]), ("слабка", True))
        self.assertEqual(_пара("autographa gamma", "emamectin benzoate")["клас"], "немає дії")  # Abbott ≈ 0 %
        е = _пара("myzus persicae", "flonicamid")
        self.assertIn("JKI", е["джерело"])                                    # європейське джерело перед США
        self.assertTrue(any("Arizona" in х["джерело"] for х in е["інші"]))
        self.assertTrue(any("Myzus" in р["обʼєкт"] for р in МЕ.резистентність("Ріпак озимий", "myzus persicae")
                            if "IRAG" in р["джерело"]))

    def test_знімок_збігається(self):
        with io.open(ЗНІМОК, encoding="utf-8", newline="") as ф:
            було = list(csv.DictReader(ф))
        стало = [{к: str(в) for к, в in р.items()} for р in МЕ.знімок("Ріпак озимий")]
        self.assertEqual(len(було), len(стало), "знімок застарів: python перевірки/test_матриця_ефективності.py --записати")
        self.assertEqual(було, стало)


if __name__ == "__main__":
    if "--записати" in sys.argv:
        _записати()
        print("знімок записано:", ЗНІМОК)
        sys.exit(0)
    unittest.main()
