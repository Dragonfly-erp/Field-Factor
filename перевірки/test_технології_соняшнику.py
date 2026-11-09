# -*- coding: utf-8 -*-
"""Б-5 (DEC-129 п. 6, DEC-146 п. 4): соняшник — системи за технологіями гібрида.

1. Трибенурон-метил на соняшнику — лише ExpressSun; імазамокс / імазапір — лише Clearfield; «Геліантекс»
   (галауксифен-метил) речовини технології не містить — на будь-якій технології. На пшениці трибенурон — звичайний.
2. Гербіцид технології — лише за підтвердженою технологією поля (`умови.технологія` ← `стан.технологія_полів`).
3. Технологія поля невідома — три системи (класична, ExpressSun, Clearfield); у системах технологій — позначка
   «потрібна технологія гібрида»; класична — ґрунтова схема базовою закупівлею, гербіцидів технологій немає.
4. Євро-Лайтнінг програма не обирає ніколи.

Розділ «НаРеєстрі» потребує реєстру препаратів із теки даних (`робота/` або FF_PRIVATE_ROOT); без неї — NOT RUN.
"""
import os
import sys
import unittest

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, КОРІНЬ)

from app.core import контракт_розвязувача as К, системи_захисту as СЗ, захист_групи as ЗГ  # noqa: E402

ДАНІ = os.environ.get("FF_PRIVATE_ROOT") or os.path.join(КОРІНЬ, "робота")
С = "Соняшник"


def варіант(ключ, речовини, сила=4):
    return {"ключ": ключ, "речовини": list(речовини), "групи": {"HRAC 2"}, "бал": (1, сила, сила, 0),
            "оцінки": {"об": {"пріоритет": 1, "клас": "добра", "ранг": сила}}, "сила_відмічених": 0}


class Технології(unittest.TestCase):
    def test_норма_технології(self):
        for т, о in (("ExpressSun", "ExpressSun"), ("Express", "ExpressSun"), ("Експрес", "ExpressSun"),
                     ("Clearfield", "Clearfield"), ("Clearfield Plus", "Clearfield"), ("класична", "класична"),
                     (None, "невідомо"), ("", "невідомо")):
            self.assertEqual(СЗ.норм_технологія(т), о, т)

    def test_hts_як_expresssun(self):
        """HTS (Syngenta) — стійкість до трибенурон-метилу: правило ExpressSun."""
        тр = СЗ.технології_речовин(С)
        self.assertEqual(СЗ.норм_технологія("HTS"), "ExpressSun")
        self.assertTrue(СЗ.тех_допустимо({"tribenuron-methyl"}, СЗ.норм_технологія("HTS"), тр))
        self.assertFalse(СЗ.тех_допустимо({"imazamox"}, СЗ.норм_технологія("HTS"), тр))

    def test_air_обидві_технології(self):
        """A.I.R.™ (Syngenta) — стійкість і до імазамоксу / імазапіру, і до трибенурон-метилу."""
        тр = СЗ.технології_речовин(С)
        for запис in ("A.I.R.", "A.I.R.™", "AIR"):
            self.assertEqual(СЗ.норм_технологія(запис), СЗ.AIR, запис)
        for англ in ({"tribenuron-methyl"}, {"imazamox"}, {"imazamox", "imazapyr"}, {"halauxifen-methyl"}):
            self.assertTrue(СЗ.тех_допустимо(англ, СЗ.AIR, тр), англ)
        self.assertTrue(СЗ.тех_сумісна("ExpressSun", СЗ.AIR) and СЗ.тех_сумісна("Clearfield", СЗ.AIR))
        self.assertFalse(СЗ.тех_сумісна("Clearfield", "ExpressSun"))

    def test_clearfield_plus_як_clearfield(self):
        """Clearfield Plus — стійкість до імазамоксу: правило Clearfield; трибенурон — ні."""
        тр = СЗ.технології_речовин(С)
        for запис in ("Clearfield Plus", "Clearfield®Plus", "Клірфілд Плюс"):
            self.assertEqual(СЗ.норм_технологія(запис), "Clearfield", запис)
        self.assertTrue(СЗ.тех_допустимо({"imazamox"}, "Clearfield", тр))
        self.assertFalse(СЗ.тех_допустимо({"tribenuron-methyl"}, "Clearfield", тр))

    def test_речовини_технологій(self):
        self.assertEqual(СЗ.технологія_речовин({"tribenuron-methyl"}, С), "ExpressSun")
        self.assertEqual(СЗ.технологія_речовин({"imazamox", "imazapyr"}, С), "Clearfield")
        self.assertIsNone(СЗ.технологія_речовин({"halauxifen-methyl"}, С))        # «Геліантекс» — будь-яка технологія
        self.assertIsNone(СЗ.технологія_речовин({"tribenuron-methyl"}, "Пшениця озима"))
        self.assertEqual(СЗ.технологія_речовин({"imazamox"}, "Пшениця озима"), "Clearfield")

    def test_допустимо_лише_своя_технологія(self):
        тр = СЗ.технології_речовин(С)
        for тех in ("невідомо", "класична", "Clearfield"):
            self.assertFalse(СЗ.тех_допустимо({"tribenuron-methyl"}, тех, тр), тех)
        self.assertTrue(СЗ.тех_допустимо({"tribenuron-methyl"}, "ExpressSun", тр))
        for тех in ("невідомо", "класична", "ExpressSun"):
            self.assertFalse(СЗ.тех_допустимо({"imazamox"}, тех, тр), тех)
        self.assertTrue(СЗ.тех_допустимо({"imazamox"}, "Clearfield", тр))
        for тех in ("невідомо", "класична", "ExpressSun", "Clearfield"):
            self.assertTrue(СЗ.тех_допустимо({"halauxifen-methyl"}, тех, тр), тех)

    def test_ранжування_за_технологією(self):
        вв = [варіант("т", ["tribenuron-methyl"], 5), варіант("і", ["imazamox"], 5), варіант("г", ["halauxifen-methyl"], 4)]
        тр = СЗ.технології_речовин(С)
        def ряд(тех):
            return [в["ключ"] for в in СЗ._ранжувати(вв, "надійний", set(), set(), (), тех, set(), "гербіцид",
                                                     СЗ.речовини_технології(С), тр)]
        self.assertEqual(ряд("невідомо"), ["г"])
        self.assertEqual(ряд("класична"), ["г"])
        self.assertEqual(set(ряд("ExpressSun")), {"т", "г"})
        self.assertEqual(set(ряд("Clearfield")), {"і", "г"})

    def test_євро_лайтнінг_не_обирається(self):
        кк = [{"назва": "Євро-Лайтнінг", "технологія": "Clearfield", "покриває": ["а"], "доказ": 5, "групи": []},
              {"назва": "Євро-Лайтнінг Плюс", "технологія": "Clearfield", "покриває": ["а"], "доказ": 5, "групи": []},
              {"назва": "Бритекс 40 РК", "технологія": "Clearfield", "покриває": ["а"], "доказ": 3, "групи": []}]
        к = СЗ._вибрати(кк, "надійний", set(), set(), lambda х: None, (), "Clearfield")
        self.assertEqual(к["назва"], "Бритекс 40 РК")
        self.assertIsNone(СЗ._вибрати(кк[:2], "надійний", set(), set(), lambda х: None, (), "Clearfield"))
        self.assertIsNone(СЗ._вибрати(кк[2:], "надійний", set(), set(), lambda х: None, (), "невідомо"))

    def test_системи_групи_соняшнику(self):
        коди = ЗГ._коди_систем(С)
        self.assertEqual([к for к, _, _ in коди], ["класична:надійний", "express:надійний", "clearfield:надійний",
                                                   "air:надійний"])
        self.assertEqual([к for к, _, _ in ЗГ._коди_систем("Кукурудза на зерно")], ["надійний", "пороги", "стійкість"])


@unittest.skipUnless(os.path.isdir(ДАНІ), "NOT RUN: немає теки даних із реєстром препаратів")
class НаРеєстрі(unittest.TestCase):
    ПРАЙС = ["Геліантекс", "Містард", "Бритекс 40 РК", "Євро-Лайтнінг", "Челендж 600 SC", "Стомп Аква"]

    @classmethod
    def setUpClass(cls):
        def рахувати(технологія=None, прайс=None):
            return СЗ.системи_сезону(ДАНІ, "п", С, 2027, "Пшениця озима", [("Пшениця озима", 11)], [], {}, None, прайс,
                                     [], [], lambda х: 100.0 if х.get("норма") else None, lambda п: None, None,
                                     {"технологія": технологія} if технологія else None,
                                     {"обʼєкти": [], "практика": {}, "рівень_даних": "немає", "за_джерелами": {}})
        cls.невідома = рахувати()
        cls.express = рахувати("ExpressSun")
        cls.класична = рахувати("класична")
        cls.прайс = рахувати(None, cls.ПРАЙС)
        cls.clearfield_прайс = рахувати("Clearfield", cls.ПРАЙС)

    @staticmethod
    def тех_дії(с):
        """Дії з речовиною технології в повному складі препарату (`технологія` дії — за складом і варіантом)."""
        return [д for д in с["дії"] if д["клас"] == "гербіцид" and д.get("технологія")]

    def test_невідома_три_технології(self):
        тех = {с.get("технологія_системи") for с in self.невідома["системи"]}
        self.assertEqual(тех, {"класична", "ExpressSun", "Clearfield"})
        for с in self.невідома["системи"]:
            with self.subTest(система=с["ід"]):
                self.assertTrue(с["ід"].split(":")[0] in ("класична", "express", "clearfield"))
                self.assertEqual(bool(с.get("потрібна_технологія_гібрида")), с["технологія_системи"] != "класична")

    def test_класична_без_гербіцидів_технологій_із_ґрунтовою_схемою(self):
        for с in [с for с in self.невідома["системи"] + self.класична["системи"] if с["технологія_системи"] == "класична"]:
            with self.subTest(система=с["ід"]):
                self.assertFalse([д["назва"] for д in self.тех_дії(с)])
                ґрунт = [д for д in с["дії"] if д["клас"] == "гербіцид" and СЗ._bbch_від(д.get("bbch")) < 10]
                self.assertTrue(ґрунт, "ґрунтової схеми немає")
                self.assertTrue(all(д["закупівля"] == К.БАЗОВА for д in ґрунт))

    def test_системи_технологій_беруть_свій_гербіцид_з_позначкою(self):
        for с in self.невідома["системи"]:
            if с["технологія_системи"] == "класична":
                continue
            # Слот N02 — власна дія або дія іншого слота, що його також закриває (той самий гербіцид технології двічі не
            # купується, П-1; варіант МР-ЗАХ-ПРЕПАРАТ може поставити його в N03).
            д = next((д for д in с["дії"] if д["потреба"] == "N02" or "N02" in (д.get("також_закриває") or [])), None)
            with self.subTest(система=с["ід"]):
                self.assertIsNotNone(д)
                self.assertEqual(д["технологія"], с["технологія_системи"])
                self.assertFalse(д["технологія_підтверджена"])
                self.assertEqual(д["закупівля"], К.БАЗОВА)
                self.assertTrue(any("потрібна технологія гібрида" in (п.get("підстава") or "") for п in с["перевірки"]))

    def test_підтверджена_технологія_лише_вона(self):
        self.assertEqual({с["технологія_системи"] for с in self.express["системи"]}, {"ExpressSun"})
        self.assertEqual({с["технологія_системи"] for с in self.класична["системи"]}, {"класична"})
        for с in self.express["системи"]:
            д = next(д for д in с["дії"] if д["потреба"] == "N02")
            self.assertTrue(д["технологія_підтверджена"])
            self.assertFalse(с.get("потрібна_технологія_гібрида"))

    def test_air_підтверджена_одна_система_технології(self):
        р = СЗ.системи_сезону(ДАНІ, "п", С, 2027, "Пшениця озима", [("Пшениця озима", 11)], [], {}, None, None, [], [],
                              lambda х: 100.0 if х.get("норма") else None, lambda п: None, None, {"технологія": "A.I.R."},
                              {"обʼєкти": [], "практика": {}, "рівень_даних": "немає", "за_джерелами": {}})
        self.assertEqual({с["технологія_системи"] for с in р["системи"]}, {СЗ.AIR})
        for с in р["системи"]:
            д = next(д for д in с["дії"] if "N02" in [д["потреба"]] + list(д.get("також_закриває") or []))
            with self.subTest(система=с["ід"]):
                self.assertIn(д["технологія"], ("ExpressSun", "Clearfield"))
                self.assertTrue(д["технологія_підтверджена"])
                self.assertFalse(с.get("потрібна_технологія_гібрида"))

    def test_геліантекс_на_класичному(self):
        for с in [с for с in self.прайс["системи"] if с["технологія_системи"] == "класична"]:
            д = next((д for д in с["дії"] if д["потреба"] == "N02"), None)
            with self.subTest(система=с["ід"]):
                self.assertIsNotNone(д)
                self.assertTrue(д["назва"].startswith("Геліантекс"), д["назва"])
                self.assertEqual(д["закупівля"], К.МОЖЛИВА)     # база класики — ґрунтова схема

    def test_євро_лайтнінг_ніколи(self):
        for р in (self.невідома, self.express, self.класична, self.прайс, self.clearfield_прайс):
            for с in р["системи"]:
                for д in с["дії"]:
                    self.assertFalse(СЗ.НЕ_ОБИРАТИ.search(д["назва"]), (с["ід"], д["назва"]))
        # Слот технології N02 закриває препарат Clearfield з прайсу (сам чи разом зі злаковим слотом — `також_закриває`).
        д = next(д for д in self.clearfield_прайс["системи"][0]["дії"]
                 if "N02" in [д["потреба"]] + list(д.get("також_закриває") or []))
        self.assertEqual(д["технологія"], "Clearfield")
        self.assertFalse(СЗ.НЕ_ОБИРАТИ.search(д["назва"]))


if __name__ == "__main__":
    unittest.main()
