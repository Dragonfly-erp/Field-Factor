# -*- coding: utf-8 -*-
"""Знання Constellation у загальному графі (контракт 25.10, Е3.2; вигляд Г2).

Лічби збігаються з реєстрами Constellation; усе «для рішень — ні»; твердження посилаються на наявні
записи «Джерел»; на екрані — українські слова без службових кодів; повторне перенесення не дублює;
переклад зроблено для тих самих версій, що в знімку. Якщо архів Constellation є на цій машині,
знімок звіряється з ним."""
import json
import os
import re
import shutil
import sys
import tempfile
import unittest

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if КОРІНЬ not in sys.path:
    sys.path.insert(0, КОРІНЬ)

from app.core.атоми import знання_constellation as ЗК  # noqa: E402
from app.core.довідники import сховище as С  # noqa: E402

from app.core import зовнішні_шляхи as ЗШ  # noqa: E402

АРХІВ = str(ЗШ.шлях("сузірʼя"))  # FF_CONSTELLATION перевизначає
ЛІЧБИ = {"SOURCE": 207, "CLAIM": 240, "MECHANISM": 10, "TRAIT": 43, "SCALE": 18, "CALIBRATION": 8,
         "HARMONIZATION": 11, "ACTIVATION_MAP": 1}
РОЗДІЛИ = {"твердження": 240, "ознаки_культур": 43, "шкали": 18, "калібрування": 8, "гармонізації": 11,
           "карта_активації": 11}
# Службове на екрані: коди записів Constellation, слова в snake_case, позначки прикладів.
СЛУЖБОВЕ = re.compile(r"\b(SRC|CLM|MECH|SV|TRT|SCL|HRM|CAL)-\w+|EXAMPLE_ONLY|\b[a-z]+_[a-z_]+\b")
БЕЗ_ПЕРЕВІРКИ = {"код", "оригінал", "посилання", "видання", "власник"}


def _текст_екрана(дані):
    for к, з in дані.items():
        if к in БЕЗ_ПЕРЕВІРКИ or not isinstance(з, str):
            continue
        yield к, з


class Знімок(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.знімок, cls.переклад = ЗК.прочитати()
        cls.засів = {з["довідник"]: з for з in ЗК.засів(cls.знімок, cls.переклад)}
        cls.механізми = ЗК.механізми(cls.знімок, cls.переклад)

    def test_лічби_збігаються_з_реєстрами(self):
        self.assertEqual(self.знімок["маніфест"]["constellation"]["записів"], ЛІЧБИ)
        for довідник, n in РОЗДІЛИ.items():
            self.assertEqual(self.засів[довідник]["записів"], n, довідник)
        self.assertEqual(len(self.механізми), 10)
        карти = {з["дані"]["карта"] for з in self.засів["карта_активації"]["записи"]}
        self.assertEqual(len(карти), 1, "одна карта активації")

    def test_без_дублів(self):
        for довідник, з in self.засів.items():
            коди = [р["дані"]["код"] for р in з["записи"]]
            if довідник == "твердження":
                коди = коди[:з["записів"]]  # другий прохід дописує лише «суперечить» тим самим записам
            self.assertEqual(len(коди), len(set(коди)), довідник)

    def test_усе_для_рішень_ні(self):
        for з in self.засів.values():
            for р in з["записи"][:з["записів"]]:
                self.assertEqual(р["дані"]["для_рішень"], "ні", р["дані"]["код"])
        for м in self.механізми:
            self.assertEqual(м["дані"]["для_рішень"], "ні")

    def test_твердження_на_наявні_джерела(self):
        with open(os.path.join(КОРІНЬ, "app", "core", "довідники", "засів", "_джерела.json"), encoding="utf-8") as ф:
            джерела = json.load(ф)["джерела"]
        з = self.засів["твердження"]
        for ключ, дані in з["джерела"].items():
            self.assertEqual(джерела.get(ключ), дані, "джерело твердження — той самий запис «Джерел»: %s" % ключ)
        # 110 джерел Constellation; три пари з них — один запис «Джерел» (імпорт джерел звів дублі).
        коди = {р["запис"]["source_id"] for р in self.знімок["записи"]["CLAIM"].values()}
        за_кодом = ЗК._джерела_тверджень()
        self.assertEqual(len(коди), 110)
        self.assertEqual({р["джерела"][0] for р in з["записи"]}, {за_кодом[к][0] for к in коди})

    def test_суперечності_й_механізми(self):
        з = self.засів["твердження"]
        другий = з["записи"][з["записів"]:]
        self.assertEqual(len(другий), 13)
        self.assertTrue(all(set(р["дані"]) == {"код", "суперечить"} for р in другий))
        з_механізмом = sum(1 for р in з["записи"][:з["записів"]] if р["дані"].get("механізм"))
        self.assertEqual(з_механізмом, 31)

    def test_українською_без_службового(self):
        for з in list(self.засів.values()) + [{"записи": self.механізми, "записів": 10}]:
            for р in з["записи"][:з["записів"]]:
                for к, текст in _текст_екрана(р["дані"]):
                    self.assertNotRegex(текст, СЛУЖБОВЕ, "%s · %s" % (р["дані"]["код"], к))
                self.assertRegex(р["дані"].get("назва") or р["дані"].get("твердження") or р["дані"].get("обґрунтування") or "",
                                 r"[а-яіїєґ]",
                                 "немає української назви: %s" % р["дані"]["код"])

    def test_переклад_для_тих_самих_версій(self):
        розділи = {"твердження": "CLAIM", "механізми": "MECHANISM", "калібрування": "CALIBRATION", "ознаки": "TRAIT",
                   "шкали": "SCALE", "гармонізації": "HARMONIZATION"}
        for розділ, тип in розділи.items():
            записи = self.знімок["записи"][тип]
            self.assertEqual(set(self.переклад[розділ]), set(записи), розділ)
            for ід, п in self.переклад[розділ].items():
                self.assertEqual(п["_версія"], записи[ід]["версії"][-1], ід)

    @unittest.skipUnless(os.path.isdir(os.path.join(АРХІВ, ЗК.АРХІВ)), "архіву Constellation на цій машині немає")
    def test_знімок_відповідає_архіву(self):
        свіжий = ЗК.зібрати(АРХІВ)
        self.assertEqual(свіжий["записи"], self.знімок["записи"], "знімок застарів — оновіть знання_constellation")


def _випуск(довідник):
    """Записи довідника з випуску кухні (DEC-198 крок 3) або None: чиста база тоді несе саме випуск, а не засів коду."""
    from app.core.довідники import засів as З
    if довідник not in ((З._маніфест_кухні(З.ТЕКА) or {}).get("довідники") or {}):
        return None
    with open(os.path.join(З.ТЕКА, "кухня", довідник + ".json"), encoding="utf-8") as ф:
        return [р["дані"] for р in json.load(ф)["записи"]]


class НаБазі(unittest.TestCase):
    """Засів у порожню загальну базу: лічби, повторне перенесення без дублів, картка механізму.
    Довідник кухні з випуску приходить із випуску — лічби тоді з випуску, а записи Constellation серед них."""

    @classmethod
    def setUpClass(cls):
        cls.корінь = tempfile.mkdtemp(prefix="ff-знання-")
        from app.core.довідники import api as ЗН
        cls.ЗН = ЗН
        cls.с = ЗН.загальна(cls.корінь)

    @classmethod
    def tearDownClass(cls):
        cls.с.закрити()
        shutil.rmtree(cls.корінь, ignore_errors=True)

    def test_лічби(self):
        засів_коду = {з["довідник"]: з for з in ЗК.засів()}
        for довідник, n in РОЗДІЛИ.items():
            випуск = _випуск(довідник)
            self.assertEqual(self.с.кількість(довідник), n if випуск is None else len(випуск), довідник)
            коди = {р["дані"]["код"] for р in self.с.записи(довідник)}
            self.assertTrue({р["дані"]["код"] for р in засів_коду[довідник]["записи"]} <= коди, довідник)
        механізми = _випуск("агро_механізми")                               # Д.3: + механізми пакетів знань у випуску кухні
        self.assertEqual(self.с.кількість("агро_механізми"), 100 if механізми is None else len(механізми))
        суперечать = [р for р in self.с.записи("твердження") if р["дані"].get("суперечить")]
        випуск = _випуск("твердження")
        self.assertEqual(len(суперечать), 13 if випуск is None else sum(1 for д in випуск if д.get("суперечить")))

    def test_повторне_перенесення_не_дублює(self):
        from app.core.довідники import засів
        до = {д: self.с.кількість(д) for д in list(РОЗДІЛИ) + ["агро_механізми", С.ДЖЕРЕЛА]}
        засів.завантажити(self.с)
        self.assertEqual({д: self.с.кількість(д) for д in до}, до)

    def test_картка_механізму(self):
        from unittest import mock
        from app.core.довідники import шари as Ш
        with self.assertRaises(Ш.ПозаІнтерфейсом):         # картки знань — лише адмінська частина (DEC-199)
            self.ЗН.знання_механізми(self.корінь, {})
        адмін = mock.patch.dict(os.environ, {"FF_ADMIN": "1"})
        адмін.start()
        self.addCleanup(адмін.stop)
        перелік = self.ЗН.знання_механізми(self.корінь, {"адмін": "1"})
        походження = перелік["походження"]
        self.assertEqual((походження.get("Constellation"), походження.get("реєстр FieldFactor")), (10, 90))
        механізми = _випуск("агро_механізми")                               # Д.3: решта — пакети знань у випуску кухні
        self.assertEqual(sum(походження.values()), 100 if механізми is None else len(механізми))
        випуск = _випуск("твердження")
        self.assertEqual(перелік["тверджень"], 240 if випуск is None else len(випуск))
        з_твердженнями = [м for м in перелік["механізми"] if м["тверджень"]]
        self.assertEqual(sum(м["тверджень"] for м in з_твердженнями),
                         31 if випуск is None else sum(1 for д in випуск if д.get("механізм")))
        к = self.ЗН.знання_механізм(self.корінь, {"ід": з_твердженнями[0]["ід"], "адмін": "1"})
        self.assertTrue(к["є"] and к["твердження"])
        for т in к["твердження"]:
            self.assertTrue(т["джерела"], "твердження без джерела")
        self.assertFalse(self.ЗН.знання_механізм(self.корінь, {"ід": "немає", "адмін": "1"})["є"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
