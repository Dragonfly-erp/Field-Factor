# -*- coding: utf-8 -*-
"""Сторожа чисел бази (DEC-195 п. 3), режим звіту: що рахується агрономічним літералом, що виключається
(0/1, індекси, технічні аргументи, одиниці й фізичні сталі, версії), запасні `.get` окремо, бал впливу, код 0."""
import contextlib
import io
import os
import shutil
import sys
import tempfile
import textwrap
import unittest

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if КОРІНЬ not in sys.path:
    sys.path.insert(0, КОРІНЬ)

from перевірки import база_числа as Ч  # noqa: E402

ЗРАЗОК = textwrap.dedent('''
    """Синтетичний розвʼязувач для перевірки сторожі."""
    ВЕРСІЯ = 3
    ПОРІГ_PH = 5.5
    КОЛІР = (47, 107, 48)
    РІВНІ = {"низький": 0, "середній": 1, "високий": 2}
    ШКАЛА_НАСІНИН = {"тис": 1000.0, "м2": 10000.0}
    НОРМИ = {"пшениця": 4.5, "ріпак": 0.6, "кукурудза": 70}
    ДАТА = 20261026
    РІК = 2026


    def доза(ркн, норма=4.5, дані=None):
        дані = дані or {}
        запасна = дані.get("межа", 0.35)
        if ркн < ПОРІГ_PH:
            return норма * 1.7848 * 100
        if len(дані) > 3:
            return round(ркн, 2)
        перші = list(дані)[:5][2]
        for _ in range(12):
            pass
        return ркн * 0.42 + 1 + 0 + запасна + перші


    def форма(n):
        о, д = n % 10, n % 100
        if о in (2, 3, 4) and д not in (12, 13, 14):
            return "поля"
        return "полів"
''')


class СторожаЧисел(unittest.TestCase):
    def setUp(self):
        self.тека = tempfile.mkdtemp(prefix="ff-числа-")
        self.шлях = os.path.join(self.тека, "зразок.py")
        with open(self.шлях, "w", encoding="utf-8") as ф:
            ф.write(ЗРАЗОК)
        self.р = Ч.сканувати(self.шлях)

    def tearDown(self):
        shutil.rmtree(self.тека, ignore_errors=True)

    def значення(self):
        return sorted(л["значення"] for л in self.р["літерали"])

    def test_агрономічні_літерали(self):
        # ПОРІГ_PH 5.5, НОРМИ 4.5 / 0.6 / 70, типове норма=4.5, коефіцієнт 0.42 — і нічого технічного.
        self.assertEqual(self.значення(), [0.42, 0.6, 4.5, 4.5, 5.5, 70])

    def test_виключені_кошики(self):
        к = self.р["кошики"]
        self.assertEqual(к["запасне"], 1)               # .get("межа", 0.35)
        self.assertGreaterEqual(к["нуль_один"], 3)      # 0, 1 і порядок {0,1,2} частково
        self.assertGreaterEqual(к["індекс"], 3)         # [:5], [2], порядок РІВНІ
        self.assertGreaterEqual(к["одиниці"], 4)        # ×100, 1.7848, ШКАЛА_НАСІНИН 1000 / 10000
        self.assertGreaterEqual(к["версія"], 3)         # ВЕРСІЯ, 20261026, 2026
        # колір, round(…, 2), len(…) > 3, range(12), мовні форми 2–4 / 12–14
        self.assertGreaterEqual(к["технічне"], 3 + 1 + 1 + 1 + 6)
        self.assertEqual(self.р["запасні"][0]["значення"], 0.35)

    def test_бал_впливу(self):
        бал = {(л["рядок"], л["значення"]): л for л in self.р["літерали"]}
        поріг = next(л for л in self.р["літерали"] if л["значення"] == 5.5)
        self.assertIn("стала_модуля", поріг["ознаки"])
        норма = [л for л in self.р["літерали"] if л["значення"] == 4.5]
        self.assertTrue(any("типове_аргументу" in л["ознаки"] for л in норма))
        self.assertTrue(any("таблиця" in л["ознаки"] for л in норма))
        коеф = next(л for л in self.р["літерали"] if л["значення"] == 0.42)
        self.assertIn("коефіцієнт", коеф["ознаки"])
        self.assertGreater(поріг["бал"], коеф["бал"])
        self.assertTrue(бал)

    def test_найвпливовіші_групують_рядок(self):
        рядки = [dict(self.р, область="Тест", модуль="app/core/зразок.py")]
        топ = Ч.найвпливовіші(рядки, топ=50)
        ключі = [(м, н) for _, м, н, *_ in топ]
        self.assertEqual(len(ключі), len(set(ключі)))
        норми = next(т for т in топ if 70 in т[3])
        self.assertEqual(sorted(норми[3]), [0.6, 4.5, 70])
        self.assertEqual([т[0] for т in топ], sorted((т[0] for т in топ), reverse=True))

    def test_області_вказують_на_наявні_модулі(self):
        модулі = Ч.модулі()
        self.assertEqual(len(модулі), len({м for _, м in модулі}))
        for обл, шаблони in Ч.ОБЛАСТІ.items():
            self.assertTrue(any(о == обл for о, _ in модулі), обл)
        self.assertIn(("Вапнування", "app/core/liming.py"), модулі)
        self.assertFalse(any(м.endswith("report_norm.py") for _, м in модулі))

    def test_звіт_по_репозиторію_не_блокує(self):
        вихід = io.StringIO()
        with contextlib.redirect_stdout(вихід):
            код = Ч.головне(["--модуль", "liming.py", "--json", os.path.join(self.тека, "звіт.json")])
        текст = вихід.getvalue()
        self.assertEqual(код, 0)
        self.assertIn("| Вапнування | 1 |", текст)
        self.assertIn("Режим звіту: червоне не вмикається", текст)
        self.assertIn("вапнування_параметри.json", текст)
        self.assertTrue(os.path.isfile(os.path.join(self.тека, "звіт.json")))


    def test_храповик(self):
        """К.1: агрономічних літералів у модулі не побільшало проти базової лінії; новий модуль — від нуля."""
        рядки = [{"модуль": "app/core/а.py", "кошики": {"агро": 3}}, {"модуль": "app/core/б.py", "кошики": {"агро": 1}}]
        шлях = os.path.join(self.тека, "храповик.json")
        Ч.записати_храповик(рядки, шлях)
        self.assertEqual(Ч.храповик(рядки, шлях), ([], []))
        рядки[0]["кошики"]["агро"] = 4
        рядки[1]["кошики"]["агро"] = 0
        рядки.append({"модуль": "app/core/в.py", "кошики": {"агро": 2}})
        зросли, зменшились = Ч.храповик(рядки, шлях)
        self.assertEqual(зросли, [("app/core/а.py", 3, 4), ("app/core/в.py", 0, 2)])
        self.assertEqual(зменшились, [("app/core/б.py", 1, 0)])

    def test_храповик_рахує_decimal_і_запасні(self):
        """Рецензія К.1, п. 7: `Decimal("…")`, `D("…")` і `.get(ключ, N)` — у мірі храповика; prec і середина — ні."""
        шлях = os.path.join(self.тека, "кухня.py")
        with open(шлях, "w", encoding="utf-8") as ф:
            ф.write(textwrap.dedent('''
                from decimal import Decimal, Context
                D = Decimal
                ПОНИЖЕННЯ = Decimal("0.30")
                КОНТЕКСТ = Context(prec=36)


                def f(дані, а, б):
                    межа = D("0.35") * дані.get("x", 0.5)
                    середина = (а + б) / 2
                    return межа + Decimal("1") + середина
            '''))
        р = Ч.сканувати(шлях)
        self.assertEqual(sorted(л["значення"] for л in р["літерали"]), [0.3, 0.35])
        self.assertEqual(р["кошики"]["запасне"], 1)
        self.assertEqual(Ч.лічби([dict(р, модуль="м")]), {"м": 3})

    def test_читач_кухні_як_є_прозорий(self):
        """`_я("ЯЄ-…", N)` / `КЗ.значення("ЯЄ-…", N)` — той самий літерал N у тому самому місці: технічне лишається
        технічним, агрономічне — агрономічним (обгортка коміту (а) лічби храповика не міняє)."""
        шлях = os.path.join(self.тека, "обгортка.py")
        with open(шлях, "w", encoding="utf-8") as ф:
            ф.write(textwrap.dedent('''
                def f(x, га, _я, КЗ):
                    у = round(x * _я("ЯЄ-ЖИВ-001", 0.35), _я("ЯЄ-ЖИВ-002", 2))
                    return у / _я("ЯЄ-ЖИВ-003", 10000) * га + КЗ.значення("ЯЄ-ЗАХ-001", 7)
            '''))
        р = Ч.сканувати(шлях)
        self.assertEqual(sorted(л["значення"] for л in р["літерали"]), [0.35, 7])
        self.assertEqual((р["кошики"]["технічне"], р["кошики"]["одиниці"]), (1, 1))

    def test_храповик_зменшення_підтягує_базу(self):
        рядки = [{"модуль": "app/core/а.py", "кошики": {"агро": 3, "запасне": 1}}]
        шлях = os.path.join(self.тека, "храповик.json")
        Ч.записати_храповик(рядки, шлях)
        рядки[0]["кошики"]["агро"] = 2
        self.assertEqual(Ч.оновити_вниз(рядки, шлях), [("app/core/а.py", 4, 3)])
        self.assertEqual(Ч.храповик(рядки, шлях), ([], []))
        рядки[0]["кошики"]["агро"] = 5
        self.assertEqual(Ч.оновити_вниз(рядки, шлях), [])                   # лише вниз: зростання не записується
        self.assertEqual(Ч.храповик(рядки, шлях)[0], [("app/core/а.py", 3, 6)])

    def test_храповик_репозиторію_зелений(self):
        with contextlib.redirect_stdout(io.StringIO()):
            # `--модуль` — без автопідтягування бази: тест не пише у файл репозиторію.
            self.assertEqual(Ч.головне(["--храповик", "--модуль", "app/core/"]), 0)


if __name__ == "__main__":
    unittest.main()
