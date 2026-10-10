# -*- coding: utf-8 -*-
"""Два господарства з ОДНАКОВОЮ культурою й кеш, що знає про зміну ціни.

НАВІЩО ОКРЕМИЙ ФАЙЛ. Ці дві перевірки працюють із СПРАВЖНІМИ файлами на
диску: тільки так видно, що ціна належить своєму господарству за
розташуванням, а не за припискою, і що кеш не віддає стару ціну як свіжу.
Господарства тут вигадані, тека тимчасова, приватних даних немає.
"""
import io
import json
import os
import pathlib
import shutil
import sys
import tempfile
import unittest

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
if str(КОРІНЬ) not in sys.path:
    sys.path.insert(0, str(КОРІНЬ))

from app.core.напрями import api as API  # noqa: E402
from app.core.напрями import гроші as ГР  # noqa: E402

КУЛЬТУРА = "Пшениця озима"


def _ціна(культура, грн, farm, дата="2026-01-15", клас="contract"):
    return {"культура": культура, "ціна_грн_т": грн, "дата": дата,
            "джерело": "synthetic %s contract" % farm,
            "ПДВ": "without VAT", "базис": "EXW farm storage",
            "клас_ціни": клас, "версія": "synthetic/%s" % дата}


class ДваГосподарстваОднаКультура(unittest.TestCase):
    """Та сама культура, ті самі номери полів — різні ціни й знімки."""

    @classmethod
    def setUpClass(cls):
        cls.корінь = pathlib.Path(tempfile.mkdtemp(prefix="ff_farms_"))
        for farm, ціна in (("ФЕРМА-А", 7000), ("ФЕРМА-Б", 9500)):
            тека = cls.корінь / farm
            тека.mkdir(parents=True)
            (тека / "господарство.json").write_text(
                json.dumps({"назва": farm, "компас": True},
                           ensure_ascii=False), encoding="utf-8")
            # Ціна лежить У ТЕЦІ ГОСПОДАРСТВА: власність за розташуванням.
            (тека / "ціни.json").write_text(
                json.dumps([_ціна(КУЛЬТУРА, ціна, farm)], ensure_ascii=False),
                encoding="utf-8")
        # Спільна база з ЧУЖОЮ ціною тієї самої культури.
        спільна = cls.корінь / "_АІК_база" / "проміжне"
        спільна.mkdir(parents=True)
        (спільна / "prices.json").write_text(
            json.dumps([_ціна(КУЛЬТУРА, 1, "СТОРОННЄ")], ensure_ascii=False),
            encoding="utf-8")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.корінь, ignore_errors=True)

    def test_кожне_господарство_бачить_свою_ціну(self):
        а, _ = ГР.прочитати_ціни(str(self.корінь), "ФЕРМА-А")
        б, _ = ГР.прочитати_ціни(str(self.корінь), "ФЕРМА-Б")
        # Ціна, якою оцінюють, — РОБОЧА без ПДВ; джерело каже «без ПДВ»,
        # тому перерахунку немає.
        self.assertEqual(float(а[КУЛЬТУРА]["price_uah_t"]), 7000.0)
        self.assertEqual(float(б[КУЛЬТУРА]["price_uah_t"]), 9500.0)
        self.assertEqual(а[КУЛЬТУРА]["source_vat_treatment"],
                         "SOURCE_STATES_VAT_EXCLUDED")

    def test_спільна_чужа_ціна_не_підставляється(self):
        for farm in ("ФЕРМА-А", "ФЕРМА-Б"):
            таблиця, провенанс = ГР.прочитати_ціни(str(self.корінь), farm)
            self.assertEqual(провенанс["source_kind"],
                             "farm_price_authority")
            # Ціна 1 грн/т зі спільної бази не зайшла нікуди.
            self.assertNotEqual(str(таблиця[КУЛЬТУРА]["price_uah_t"]), "1")

    def test_обидві_ціни_проходять_ворота_своїм_господарством(self):
        for farm, очікувана in (("ФЕРМА-А", "7000"), ("ФЕРМА-Б", "9500")):
            таблиця, _ = ГР.прочитати_ціни(str(self.корінь), farm)
            в = ГР.ворота_ціни(таблиця[КУЛЬТУРА], КУЛЬТУРА)
            self.assertTrue(в["eligible"], farm)
            self.assertEqual(float(в["price_uah_t"]),
                             float(очікувана), farm)
            self.assertEqual(в["farm"], farm)

    def test_однакові_номери_полів_не_плутаються(self):
        """Поле «1» є в обох господарствах, і це різні поля."""
        а = API.господарства(str(self.корінь))
        self.assertEqual(sorted(г["ключ"] for г in а),
                         ["ФЕРМА-А", "ФЕРМА-Б"])
        # Запит без явного господарства при двох наявних не вгадує.
        self.assertIsNone(API._господарство(str(self.корінь)))
        self.assertEqual(
            API._господарство(str(self.корінь), "ФЕРМА-Б")["ключ"], "ФЕРМА-Б")

    def test_відпечатки_господарств_різні(self):
        а = API._відпечаток_джерел(str(self.корінь), "ФЕРМА-А")
        б = API._відпечаток_джерел(str(self.корінь), "ФЕРМА-Б")
        self.assertNotEqual(а, б)


class КешЗнаєПроЗмінуЦіни(unittest.TestCase):
    """РЕГРЕСІЯ. Ціна не входить у відпечаток знімка даних, тому кеш віддавав
    стару ціну, називаючи її свіжою."""

    def setUp(self):
        self.корінь = pathlib.Path(tempfile.mkdtemp(prefix="ff_cache_"))
        тека = self.корінь / "ФЕРМА-В"
        тека.mkdir(parents=True)
        (тека / "господарство.json").write_text(
            json.dumps({"назва": "ФЕРМА-В", "компас": True},
                       ensure_ascii=False), encoding="utf-8")
        self.файл = тека / "ціни.json"
        self._записати(7000)

    def tearDown(self):
        shutil.rmtree(self.корінь, ignore_errors=True)

    def _записати(self, грн, дата="2026-01-15"):
        self.файл.write_text(
            json.dumps([_ціна(КУЛЬТУРА, грн, "ФЕРМА-В", дата)],
                       ensure_ascii=False), encoding="utf-8")
        # Час правки мусить відрізнятись, інакше відпечаток не зсунеться.
        нові = os.stat(self.файл).st_mtime + 10
        os.utime(self.файл, (нові, нові))

    def test_відпечаток_зсувається_при_зміні_ціни(self):
        до = API._відпечаток_джерел(str(self.корінь), "ФЕРМА-В")
        self._записати(9500)
        після = API._відпечаток_джерел(str(self.корінь), "ФЕРМА-В")
        self.assertNotEqual(до, після)

    def test_нова_ціна_читається_після_зміни(self):
        таблиця, _ = ГР.прочитати_ціни(str(self.корінь), "ФЕРМА-В")
        self.assertEqual(float(таблиця[КУЛЬТУРА]["price_uah_t"]), 7000.0)
        self._записати(9500)
        таблиця, провенанс = ГР.прочитати_ціни(str(self.корінь), "ФЕРМА-В")
        self.assertEqual(float(таблиця[КУЛЬТУРА]["price_uah_t"]), 9500.0)
        # Провенанс ціни несе відпечаток ЦІН; ключ кешу ширший — у ньому
        # ще й стан носія приймання. Звіряється саме цінова складова.
        self.assertEqual(
            провенанс["fingerprint"],
            API._відпечаток_джерел(str(self.корінь), "ФЕРМА-В")[0])

    def test_відпечаток_не_залежить_від_викликача(self):
        """РЕГРЕСІЯ. Відпечаток без модуля прогону давав ІНШЕ значення.

        Шлях носія приймання читався з аргумента `прогін`, тому виклик
        без нього повертав сентинел, а `когорта` — справжній стан носія.
        Ключі кешу з двох таких викликів не сходились: свіжий запис не
        віддавався, застарілий не прибирався.
        """
        без = API._відпечаток_джерел(str(self.корінь), "ФЕРМА-В")
        з = API._відпечаток_джерел(str(self.корінь), "ФЕРМА-В", API._прогін())
        self.assertEqual(без, з)
        self.assertNotEqual(без[1], "ACCEPTED_CARRIER_PATH_UNKNOWN_TO_THIS_CACHE")

    def test_запис_кешу_із_старим_відпечатком_не_віддається(self):
        API.скинути_кеш()
        відпечаток = API._відпечаток_джерел(str(self.корінь), "ФЕРМА-В")
        ключ = (str(self.корінь), "ФЕРМА-В", відпечаток)
        підробка = {"farm": "ФЕРМА-В", "snapshot": "s1",
                    "source_fingerprint": "СТАРИЙ",
                    "summary": {"deep_profile_fields": 0},
                    "by_private_id": {}, "masks": {}, "fields": {},
                    "by_mask": {}, "contract": {}}
        with API._ЗАМОК:
            API._КЕШ[ключ] = підробка
        стан, вантаж = API.когорта(str(self.корінь), "ФЕРМА-В")
        # Застарілий запис прибрано, а не віддано як CACHED.
        self.assertNotEqual(стан, "CACHED")
        with API._ЗАМОК:
            self.assertNotIn(ключ, API._КЕШ)
        API.скинути_кеш()

    def test_свіжий_запис_віддається(self):
        API.скинути_кеш()
        відпечаток = API._відпечаток_джерел(str(self.корінь), "ФЕРМА-В")
        ключ = (str(self.корінь), "ФЕРМА-В", відпечаток)
        свіже = {"farm": "ФЕРМА-В", "snapshot": "s1",
                 "source_fingerprint": відпечаток,
                 "summary": {"deep_profile_fields": 0},
                 "by_private_id": {}, "masks": {}, "fields": {},
                 "by_mask": {}, "contract": {}}
        with API._ЗАМОК:
            API._КЕШ[ключ] = свіже
        стан, вантаж = API.когорта(str(self.корінь), "ФЕРМА-В")
        self.assertEqual(стан, "CACHED")
        self.assertIs(вантаж, свіже)
        API.скинути_кеш()


if __name__ == "__main__":
    unittest.main(verbosity=2)
