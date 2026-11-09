# -*- coding: utf-8 -*-
"""Інструмент резерву (І.3): копія `VACUUM INTO` узгоджена, перевірена й описана; жива база не змінюється; зіпсована
копія — червона; пробне відновлення лише поза робочою текою; наявну копію не перезаписує."""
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


def _база(шлях, записів, архівних=0):
    os.makedirs(os.path.dirname(шлях), exist_ok=True)
    з = sqlite3.connect(шлях)
    з.executescript("""
        PRAGMA journal_mode=WAL;
        CREATE TABLE записи(довідник TEXT, ід TEXT, дані TEXT, створено TEXT, змінено TEXT, версія INTEGER,
                            архів INTEGER DEFAULT 0, PRIMARY KEY(довідник, ід));
        CREATE TABLE історія(н INTEGER PRIMARY KEY AUTOINCREMENT, довідник TEXT, ід TEXT, дія TEXT);
        CREATE TABLE імпорти(н INTEGER PRIMARY KEY AUTOINCREMENT, довідник TEXT);
        PRAGMA user_version=2;
    """)
    for і in range(записів + архівних):
        з.execute("INSERT INTO записи VALUES(?,?,?,?,?,?,?)",
                  ("культури" if і % 2 else "сорти", "ід%d" % і, json.dumps({"назва": "№%d" % і}), "", "", 1,
                   1 if і >= записів else 0))
        з.execute("INSERT INTO історія(довідник, ід, дія) VALUES(?,?,?)", ("культури", "ід%d" % і, "створено"))
    з.commit()
    return з  # лишається відкритим: жива база з WAL, як у програмі


class _Теки:
    def setUp(self):
        self.тимч = tempfile.mkdtemp(prefix="тест_резерву_")  # не FF_*: ті теки — ізольовані копії інших агентів
        self.корінь = os.path.join(self.тимч, "робота")
        self.живі = [_база(os.path.join(self.корінь, Р.ЗАГАЛЬНА), 40, 3),
                     _база(os.path.join(self.корінь, "Пілот", "_кухня", "кухня.sqlite"), 5)]
        а = sqlite3.connect(os.path.join(self.корінь, "Пілот", "_кухня", "атоми.sqlite"))
        а.executescript("CREATE TABLE атоми(поле TEXT, атом TEXT); INSERT INTO атоми VALUES('1','а'),('2','б');")
        а.commit()
        а.close()
        # копія біля живої з шаблоном «.до_» — не жива база, не копіюється
        shutil.copy(os.path.join(self.корінь, "Пілот", "_кухня", "атоми.sqlite"),
                    os.path.join(self.корінь, "Пілот", "_кухня", "кухня.sqlite.до_чогось_20261108"))
        self.друк = []

    def tearDown(self):
        for з in self.живі:
            з.close()
        shutil.rmtree(self.тимч, ignore_errors=True)

class Резерв(_Теки, unittest.TestCase):
    def _копія(self, **к):
        return Р.копія(self.корінь, "Т", друк=self.друк.append, **к)

    def test_копія_перевірена_й_описана(self):
        жива = os.path.join(self.корінь, Р.ЗАГАЛЬНА)
        sha_до = Р.sha256(жива)
        м, ok = self._копія()
        self.assertTrue(ok, self.друк)
        self.assertEqual([б["база"] for б in м["бази"]],
                         [Р.ЗАГАЛЬНА, os.path.join("Пілот", "_кухня", "атоми.sqlite"),
                          os.path.join("Пілот", "_кухня", "кухня.sqlite")])
        з = м["бази"][0]
        self.assertEqual((з["integrity"], з["journal_mode"], з["лічби_живої_рівні"]), ("ok", "delete", True))
        self.assertEqual(з["лічби"]["записів_чинних"], 40)
        self.assertEqual(з["лічби"]["рядків"]["записи"], 43)
        self.assertEqual(з["лічби"]["історія_max"], 43)
        self.assertEqual(з["лічби"]["user_version"], 2)
        копія = os.path.join(self.корінь, з["копія"])
        self.assertEqual(Р.sha256(копія), з["sha256"])
        self.assertEqual(Р.sha256(жива), sha_до, "жива база не змінюється")
        self.assertFalse(os.path.exists(копія + "-wal") or os.path.exists(копія + "-shm"))
        with open(os.path.join(self.корінь, "_резерв", Р.ЖУРНАЛ), encoding="utf-8") as ф:
            self.assertEqual(len(ф.readlines()), 3)
        self.assertTrue(Р.перевірити(self.корінь, "Т", друк=self.друк.append))

    def test_свіжий_запис_у_wal_потрапляє_в_копію(self):
        з = self.живі[0]
        з.execute("INSERT INTO записи VALUES('сорти','новий','{}','','',1,0)")
        з.commit()  # лише у WAL, без checkpoint
        м, ok = self._копія(господарства=False)
        self.assertTrue(ok)
        self.assertEqual(м["бази"][0]["лічби"]["записів_чинних"], 41)

    def test_дописати_в_теку_не_перезаписує(self):
        м, ok = self._копія(господарства=False)
        self.assertTrue(ok)
        м, ok = self._копія(загальна=False)
        self.assertTrue(ok)
        self.assertEqual(len(м["бази"]), 3)
        self.assertEqual(len(м["причини"]), 2)
        with self.assertRaises(FileExistsError):
            Р.скопіювати_базу(os.path.join(self.корінь, Р.ЗАГАЛЬНА), os.path.join(self.корінь, м["бази"][0]["копія"]))

    def test_зіпсована_копія_червона(self):
        м, _ = self._копія(господарства=False)
        копія = os.path.join(self.корінь, м["бази"][0]["копія"])
        with open(копія, "r+b") as ф:
            ф.seek(4096 + 200)
            ф.write(b"\xff" * 64)
        self.assertFalse(Р.перевірити(self.корінь, "Т", друк=self.друк.append))
        self.assertIn("SHA-256", self.друк[-1])

    def test_пробне_відновлення(self):
        self._копія()
        куди = os.path.join(self.тимч, "відновлення")
        шлях, ok = Р.відновити_пробно(self.корінь, "Т", куди, друк=self.друк.append)
        self.assertTrue(ok, self.друк)
        self.assertTrue(os.path.isfile(os.path.join(куди, "знання.sqlite")))
        self.assertTrue(os.path.isfile(os.path.join(куди, "Пілот", "кухня.sqlite")))
        м = Р._прочитати_маніфест(os.path.join(self.корінь, "_резерв", "Т"))
        self.assertTrue(м["пробні_відновлення"][-1]["ok"])
        with self.assertRaises(FileExistsError):
            Р.відновити_пробно(self.корінь, "Т", куди, друк=self.друк.append)
        with self.assertRaises(ValueError):
            Р.відновити_пробно(self.корінь, "Т", os.path.join(self.корінь, "_відновлення"), друк=self.друк.append)

    def test_зміна_під_час_копії_повторює(self):
        справжній = Р.лічби
        виклики = []

        def лічби(з, ключі=None):
            л = справжній(з, ключі)
            виклики.append(1)
            if len(виклики) == 2:  # «після» першої спроби: жива змінилась
                self.живі[0].execute("INSERT INTO історія(довідник, ід, дія) VALUES('сорти','х','змінено')")
                self.живі[0].commit()
                л = справжній(з, ключі)
            return л
        Р.лічби = лічби
        try:
            м, ok = self._копія(господарства=False)
        finally:
            Р.лічби = справжній
        self.assertTrue(ok)
        self.assertEqual(м["бази"][0]["спроб"], 2)
        self.assertEqual(м["бази"][0]["лічби"]["історія_max"], 44)


def _дзеркало_python(корінь, ціль):
    """Заміна robocopy там, де його немає (CI на Linux): ті самі виключення, /MIR."""
    xf, xd = Р.виключення_дзеркала(корінь)
    живі = [os.path.relpath(ш, корінь) for ш in xf if os.path.isabs(ш)]
    xd_повні = {os.path.normcase(ш) for ш in xd if os.path.isabs(ш)}
    мають_бути = set()
    for тека, підтеки, файли in os.walk(корінь):
        підтеки[:] = [п for п in підтеки if п not in xd and
                      os.path.normcase(os.path.join(тека, п)) not in xd_повні]
        for ф in файли:
            відн = os.path.relpath(os.path.join(тека, ф), корінь)
            if Р.поза_дзеркалом(відн, живі):
                continue
            мають_бути.add(відн)
            os.makedirs(os.path.dirname(os.path.join(ціль, відн)), exist_ok=True)
            shutil.copy2(os.path.join(тека, ф), os.path.join(ціль, відн))
    for тека, _, файли in os.walk(ціль):
        for ф in файли:
            відн = os.path.relpath(os.path.join(тека, ф), ціль)
            if відн not in мають_бути and not Р.поза_дзеркалом(відн, живі):
                os.remove(os.path.join(тека, ф))
    for тека, _, _ in sorted(os.walk(ціль), key=lambda р: -len(р[0])):  # /MIR прибирає й зайві теки
        if тека != ціль and not os.listdir(тека) and not os.path.isdir(os.path.join(корінь, os.path.relpath(тека, ціль))):
            os.rmdir(тека)
    return 1


class НаДиск(_Теки, unittest.TestCase):
    """Щоденна копія на Google Диск (DEC-209 п. 4): на Диск — лише перевірені копії, живих баз і `-wal` там немає."""

    def setUp(self):
        super().setUp()
        with open(os.path.join(self.корінь, "Пілот", "поля.json"), "w", encoding="utf-8") as ф:
            ф.write('{"поля": 3}')
        self.ціль = os.path.join(self.тимч, "диск", "FieldFactor_резерв", "робота")
        os.makedirs(os.path.dirname(self.ціль))
        self.карантин = os.path.join(self.тимч, "карантин")
        self.дзеркальник = None if shutil.which("robocopy") else _дзеркало_python

    def _на_диск(self, тека, **к):
        return Р.на_диск(self.корінь, self.ціль, карантин=self.карантин, тека=тека, друк=self.друк.append,
                         дзеркальник=self.дзеркальник, **к)

    def test_на_диск_лише_перевірені_копії(self):
        жива = os.path.join(self.корінь, Р.ЗАГАЛЬНА)
        self.assertTrue(os.path.exists(жива + "-wal"), "жива база — у режимі WAL, як у програмі")
        sha_до = Р.sha256(жива)
        запис, ok = self._на_диск("2026-11-09_1300")
        self.assertTrue(ok, (запис, self.друк))
        self.assertEqual(Р.sha256(жива), sha_до, "жива база не змінюється")
        # звичайні дані — на Диску; живих баз, журналів SQLite й копій `.до_` — немає
        self.assertTrue(os.path.isfile(os.path.join(self.ціль, "Пілот", "поля.json")))
        for відн in (Р.ЗАГАЛЬНА, Р.ЗАГАЛЬНА + "-wal", Р.ЗАГАЛЬНА + "-shm",
                     os.path.join("Пілот", "_кухня", "кухня.sqlite"), os.path.join("Пілот", "_кухня", "атоми.sqlite"),
                     os.path.join("Пілот", "_кухня", "кухня.sqlite.до_чогось_20261108"), Р.ЖУРНАЛ_РЕЗЕРВУ):
            self.assertFalse(os.path.exists(os.path.join(self.ціль, відн)), відн)
        # бази — перевіреною копією, та сама SHA-256
        тека = os.path.join(self.ціль, "_резерв", Р.ЩОДЕННІ, "2026-11-09_1300")
        м = Р._прочитати_маніфест(тека)
        self.assertTrue(Р.перевірена(м))
        self.assertEqual(len(м["бази"]), 3)
        for б in м["бази"]:
            self.assertEqual(Р.sha256(os.path.join(self.ціль, б["копія"])), б["sha256"])
        self.assertTrue(Р.перевірити(self.ціль, os.path.join(Р.ЩОДЕННІ, "2026-11-09_1300"), друк=self.друк.append))
        with open(os.path.join(self.корінь, "_резерв", Р.ДЗЕРКАЛО), encoding="utf-8") as ф:
            рядок = json.loads(ф.readlines()[-1])
        self.assertTrue(рядок["ok"] and рядок["копія_ok"] and рядок["на_диску_ok"])
        with open(os.path.join(self.корінь, Р.ЖУРНАЛ_РЕЗЕРВУ), encoding="utf-8") as ф:
            self.assertIn("гаразд", ф.readlines()[-1])

    def test_ротація_сім_днів_у_карантин_не_видаляє(self):
        for д in range(1, 10):
            запис, ok = self._на_диск("2026-11-%02d_1300" % д)
            self.assertTrue(ok, запис)
        _, ok = self._на_диск("2026-11-09_1800")  # друга за день: лишається остання тека дня
        self.assertTrue(ok)
        локальні = [ім for ім, _, _ in Р.щоденні(self.корінь)]
        self.assertEqual(локальні, ["2026-11-%02d_1300" % д for д in range(3, 9)] + ["2026-11-09_1800"])
        на_диску = sorted(os.listdir(os.path.join(self.ціль, "_резерв", Р.ЩОДЕННІ)))
        self.assertEqual(на_диску, локальні, "на Диску — ті самі 7 днів")
        у_карантині = sorted(os.listdir(os.path.join(self.карантин, Р.datetime.date.today().isoformat(), Р.ЩОДЕННІ)))
        self.assertEqual(у_карантині, ["2026-11-01_1300", "2026-11-02_1300", "2026-11-09_1300"])
        for ім in у_карантині:  # перенесене ціле, не видалене: кожен файл на місці й з тим самим відбитком
            тека = os.path.join(self.карантин, Р.datetime.date.today().isoformat(), Р.ЩОДЕННІ, ім)
            for б in Р._прочитати_маніфест(тека)["бази"]:
                відн = os.path.relpath(б["копія"], os.path.join("_резерв", Р.ЩОДЕННІ, ім))
                self.assertEqual(Р.sha256(os.path.join(тека, відн)), б["sha256"])
        with open(os.path.join(self.карантин, Р.datetime.date.today().isoformat(), "ПЕРЕНЕСЕНО.jsonl"),
                  encoding="utf-8") as ф:
            self.assertEqual(len(ф.readlines()), 3)

    def test_червона_копія_не_їде_на_диск_і_не_запускає_ротацію(self):
        _, ok = self._на_диск("2026-11-08_1300")
        self.assertTrue(ok)
        справжня = Р.перевірити

        def червона(корінь, тека, друк=print):
            return False if корінь == self.корінь and "2026-11-09" in тека else справжня(корінь, тека, друк)
        Р.перевірити = червона
        try:
            запис, ok = self._на_диск("2026-11-09_1300")
        finally:
            Р.перевірити = справжня
        self.assertFalse(ok)
        self.assertFalse(запис["копія_ok"])
        self.assertEqual(запис["у_карантин"], [])
        self.assertFalse(os.path.exists(os.path.join(self.ціль, "_резерв", Р.ЩОДЕННІ, "2026-11-09_1300")),
                         "неперевірена копія на Диск не їде")
        self.assertTrue(os.path.isdir(os.path.join(self.ціль, "_резерв", Р.ЩОДЕННІ, "2026-11-08_1300")))
        self.assertTrue(os.path.isdir(os.path.join(self.корінь, "_резерв", Р.ЩОДЕННІ, "2026-11-09_1300")),
                        "червона тека лишається на місці, не видаляється")
        with open(os.path.join(self.корінь, Р.ЖУРНАЛ_РЕЗЕРВУ), encoding="utf-8") as ф:
            self.assertIn("ПОМИЛКА", ф.readlines()[-1])

    def test_диск_не_підключено_червоне_копія_лишається(self):
        запис, ok = Р.на_диск(self.корінь, os.path.join(self.тимч, "немає", "FieldFactor_резерв", "робота"),
                              карантин=self.карантин, тека="2026-11-09_1300", друк=self.друк.append,
                              дзеркальник=self.дзеркальник)
        self.assertFalse(ok)
        self.assertTrue(запис["копія_ok"])
        self.assertIn("не підключено", запис["біда"])

    def test_карантин_усередині_теки_даних_заборонено(self):
        with self.assertRaises(ValueError):
            Р.ротація_щоденних(self.корінь, 7, os.path.join(self.корінь, "_карантин"))

    def test_прибрати_з_цілі_переміщує_застиглі_живі(self):
        # стан до 09.11: дзеркало несло живі бази й -wal
        for відн in (Р.ЗАГАЛЬНА, Р.ЗАГАЛЬНА + "-wal", os.path.join("Пілот", "_кухня", "кухня.sqlite"),
                     os.path.join("_АРХІВ", "стара.sqlite"), os.path.join("Пілот", "поля.json")):
            os.makedirs(os.path.dirname(os.path.join(self.ціль, відн)), exist_ok=True)
            with open(os.path.join(self.ціль, відн), "w") as ф:
                ф.write("x")
        показ = Р.прибрати_з_цілі(self.корінь, self.ціль, записати=False, друк=self.друк.append)
        self.assertEqual(len(показ), 3)
        self.assertTrue(os.path.isfile(os.path.join(self.ціль, Р.ЗАГАЛЬНА)), "без --записати нічого не рухає")
        Р.прибрати_з_цілі(self.корінь, self.ціль, записати=True, друк=self.друк.append)
        замінено = os.path.join(os.path.dirname(self.ціль), "_замінено_" + Р.datetime.date.today().isoformat(),
                                "робота")
        for відн in (Р.ЗАГАЛЬНА, Р.ЗАГАЛЬНА + "-wal", os.path.join("Пілот", "_кухня", "кухня.sqlite")):
            self.assertFalse(os.path.exists(os.path.join(self.ціль, відн)))
            self.assertTrue(os.path.isfile(os.path.join(замінено, відн)), "переміщено, не видалено")
        self.assertTrue(os.path.isfile(os.path.join(self.ціль, "_АРХІВ", "стара.sqlite")), "архівні копії лишаються")
        self.assertTrue(os.path.isfile(os.path.join(self.ціль, "Пілот", "поля.json")))


if __name__ == "__main__":
    unittest.main()
