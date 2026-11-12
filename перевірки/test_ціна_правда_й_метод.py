# -*- coding: utf-8 -*-
"""Сторожі на ЧИСТОМУ вивантаженні · приватної теки не торкаються.

Усе, що тут перевіряється, стоїть на СИНТЕТИЧНИХ фікстурах у тимчасовій
теці: одна правда про ціну, ідемпотентність засіву, історія значень,
довговічний запис, відмова до запису — і повний кругообіг методу з
робочого зошита XLSX до сценарію екрана 03.

Приймання на справжньому знімку господарства живе окремо:
`перевірки/приймання_цін_агроінвест.py`.
"""
import datetime
import io
import json
import math
import os
import pathlib
import shutil
import sys
import tempfile
import unittest

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
if str(КОРІНЬ) not in sys.path:
    sys.path.insert(0, str(КОРІНЬ))

from app.core import intake_soil as ІН  # noqa: E402
from app.core import money  # noqa: E402
from app.core.напрями import api as API  # noqa: E402
from app.core.напрями import гроші as ГР  # noqa: E402
from app.core.напрями import кількісно as КВ  # noqa: E402
from app.core.напрями import ціни as Ц  # noqa: E402

ГОСП = "СИНТ-ФЕРМА"
КУЛЬТУРА = "Пшениця озима"


class Стенд(unittest.TestCase):
    """Тимчасова картотека з одним господарством і старими носіями."""

    def setUp(self):
        self.корінь = pathlib.Path(tempfile.mkdtemp(prefix="ff_правда_"))
        self.тека = self.корінь / ГОСП
        self.тека.mkdir(parents=True)
        (self.тека / "господарство.json").write_text(
            json.dumps({"назва": ГОСП, "компас": True}, ensure_ascii=False),
            encoding="utf-8")
        # СТАРИЙ спільний носій, з якого колись імпортували.
        спільна = self.корінь / "_АІК_база" / "проміжне"
        спільна.mkdir(parents=True)
        (спільна / "prices.json").write_text(json.dumps([
            {"культура": КУЛЬТУРА, "ціна_грн_т": 7500, "дата": "2026-09-20",
             "джерело": "ціни господарства", "господарство": ГОСП},
            {"культура": "Соя", "ціна_грн_т": 15500, "дата": "2026-09-20",
             "джерело": "ціни господарства", "господарство": ГОСП},
        ], ensure_ascii=False), encoding="utf-8")
        # СТАРИЙ редакторський носій бюджету з ІНШОЮ ціною.
        (self.тека / money.ФАЙЛ_ГОСПОДАРСТВА).write_text(json.dumps({
            "матеріали": [], "роботи": [], "техніка": [], "витрати": [],
            "ціни_продукції": [{"культура": КУЛЬТУРА, "ціна_т": 9100,
                                "своє": True}],
            "пальне_грн_л": 50.0}, ensure_ascii=False), encoding="utf-8")
        API.скинути_кеш()

    def tearDown(self):
        shutil.rmtree(self.корінь, ignore_errors=True)
        API.скинути_кеш()

    def засіяти(self):
        м = _модуль("засів_цін")
        return м.засіяти(self.корінь, ГОСП)

    def ціна(self, культура=КУЛЬТУРА, грн=7500, дата="2026-09-20",
             джерело="тест", клас=None, пдв=None):
        return {"господарство": ГОСП, "культура": культура,
                "ціна_грн_т": грн, "дата": дата, "джерело": джерело,
                "базис": "EXW господарство",
                "пдв": пдв or Ц.З_ПДВ,          # К.9: ціна плану господарства — з ПДВ (КБ-Р-19)
                "клас": клас or Ц.ОРІЄНТИР_ГОСПОДАРСТВА, "активна": True}


def _модуль(імʼя):
    import importlib.util

    шлях = КОРІНЬ / "перевірки" / (імʼя + ".py")
    spec = importlib.util.spec_from_file_location("ff_" + імʼя, шлях)
    м = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(м)
    return м


# ── §1 · ОДНА ПРАВДА ПРО ЦІНУ ───────────────────────────────────────────

class ОднаПравда(Стенд):

    def test_бюджет_читає_канонічний_авторитет(self):
        """РЕГРЕСІЯ. Редактор бюджету й екран 03 читали різні таблиці."""
        API.записати_ціну(str(self.корінь), self.ціна(грн=7800), ГОСП)
        довід = money.довідники(str(self.корінь), str(self.тека))
        self.assertEqual(довід["ціни_продукції_джерело"],
                         "CANONICAL_AUTHORITY")
        рядок = next(р for р in довід["ціни_продукції"]
                     if р["культура"] == КУЛЬТУРА)
        self.assertEqual(рядок["ціна_т"], 7800.0)
        self.assertTrue(рядок["з_канонічного_авторитету"])
        self.assertTrue(рядок["тільки_читання_тут"])
        self.assertEqual(рядок["авторитет"], money.КАНОНІЧНИЙ_АВТОРИТЕТ_ЦІН)

    def test_екран_03_і_бюджет_бачать_одне_число(self):
        API.записати_ціну(str(self.корінь), self.ціна(грн=8123), ГОСП)
        таблиця, _ = ГР.прочитати_ціни(str(self.корінь), ГОСП)
        довід = money.довідники(str(self.корінь), str(self.тека))
        бюджетна = next(р["ціна_т"] for р in довід["ціни_продукції"]
                        if р["культура"] == КУЛЬТУРА)
        self.assertEqual(float(таблиця[КУЛЬТУРА]["price_uah_t"]), 8123.0)
        self.assertEqual(бюджетна, 8123.0)

    def test_старі_рядки_не_зникають_і_розбіжність_названа(self):
        API.записати_ціну(str(self.корінь), self.ціна(грн=7500), ГОСП)
        довід = money.довідники(str(self.корінь), str(self.тека))
        спадок = довід["ціни_продукції_спадок"]
        self.assertTrue(спадок)
        старий = next(р for р in спадок if р["культура"] == КУЛЬТУРА)
        self.assertEqual(старий["ціна_т"], 9100)
        розб = next(р for р in довід["ціни_продукції_розбіжності"]
                    if р["культура"] == КУЛЬТУРА)
        self.assertEqual(розб["conflict"], "PRICE_DIFFERS")
        self.assertEqual(розб["спадок_грн_т"], 9100.0)
        self.assertEqual(розб["канонічна_грн_т"], 7500.0)

    def test_старе_число_не_перекриває_канонічного(self):
        API.записати_ціну(str(self.корінь), self.ціна(грн=7500), ГОСП)
        довід = money.довідники(str(self.корінь), str(self.тека))
        рядок = next(р for р in довід["ціни_продукції"]
                     if р["культура"] == КУЛЬТУРА)
        self.assertNotEqual(рядок["ціна_т"], 9100)
        self.assertEqual(рядок["ціна_т"], 7500.0)

    def test_без_канонічної_таблиці_сказано_прямо(self):
        довід = money.довідники(str(self.корінь), str(self.тека))
        self.assertEqual(довід["ціни_продукції_джерело"], "LEGACY_ONLY")
        self.assertEqual(довід["ціни_продукції_авторитет"]["state"],
                         "NO_CANONICAL_PRICE_TABLE")

    def test_явна_ціна_плану_не_вдає_активної(self):
        API.записати_ціну(str(self.корінь), self.ціна(грн=7500), ГОСП)
        довід = money.довідники(str(self.корінь), str(self.тека))
        план = {"поле": {"площа_га": 50}, "культура": КУЛЬТУРА,
                "врожайність_т_га": 5.0, "ціна_т": 9999}
        б = money.скласти(довід, план, 50.0, 1000.0)
        self.assertEqual(б["ціна"]["походження"],
                         "FIELD_PLAN_EXPLICIT_OVERRIDE")
        self.assertTrue(б["ціна"]["є_явним_допущенням_плану"])
        self.assertFalse(б["ціна"]["є_активною_ціною_господарства"])

    def test_без_явної_ціни_бюджет_бере_активну(self):
        API.записати_ціну(str(self.корінь), self.ціна(грн=7500), ГОСП)
        довід = money.довідники(str(self.корінь), str(self.тека))
        план = {"поле": {"площа_га": 50}, "культура": КУЛЬТУРА,
                "врожайність_т_га": 5.0}
        б = money.скласти(довід, план, 50.0, 1000.0)
        self.assertEqual(
            б["ціна"]["походження"],
            "FARM_ACTIVE_REFERENCE_FROM_CANONICAL_AUTHORITY")
        self.assertEqual(б["ціна"]["грн_т"], 7500.0)
        self.assertTrue(б["ціна"]["це_не_історична_втрата"])
        self.assertTrue(б["ціна"]["це_не_прогнозна_валова"])

    def test_одна_правка_рухає_обох_споживачів(self):
        """Приймання §1: одна правка — і екран 03, і бюджет."""
        API.записати_ціну(str(self.корінь), self.ціна(грн=7000), ГОСП)
        до_екрана, _ = ГР.прочитати_ціни(str(self.корінь), ГОСП)
        до_бюджету = next(
            р["ціна_т"] for р in money.довідники(
                str(self.корінь), str(self.тека))["ціни_продукції"]
            if р["культура"] == КУЛЬТУРА)
        API.записати_ціну(str(self.корінь),
                          self.ціна(грн=9000, дата="2026-10-09"), ГОСП)
        після_екрана, _ = ГР.прочитати_ціни(str(self.корінь), ГОСП)
        після_бюджету = next(
            р["ціна_т"] for р in money.довідники(
                str(self.корінь), str(self.тека))["ціни_продукції"]
            if р["культура"] == КУЛЬТУРА)
        self.assertEqual(float(до_екрана[КУЛЬТУРА]["price_uah_t"]), 7000.0)
        self.assertEqual(до_бюджету, 7000.0)
        self.assertEqual(float(після_екрана[КУЛЬТУРА]["price_uah_t"]), 9000.0)
        self.assertEqual(після_бюджету, 9000.0)


# ── §2 · УХВАЛЕНА ЦІНА НЕ Є ПРОДАЖЕМ ────────────────────────────────────

class СемантикаЗапису(unittest.TestCase):

    def test_ухвалений_орієнтир_не_продаж(self):
        р = Ц.запис(КУЛЬТУРА, 7500, "2026-09-20", "ціни господарства", "EXW",
                    Ц.ОРІЄНТИР_ГОСПОДАРСТВА, трактування_пдв=Ц.БЕЗ_ПДВ,
                    farm=ГОСП)
        self.assertFalse(р["is_an_actual_farm_sale"])
        self.assertTrue(р["is_a_farm_approved_reference"])
        self.assertFalse(р["is_a_market_quotation"])

    def test_ринкове_котирування_не_продаж(self):
        р = Ц.запис(КУЛЬТУРА, 8600, "2026-10-08", "Kernel", "CPT",
                    Ц.РИНКОВИЙ_ОРІЄНТИР, трактування_пдв=Ц.З_ПДВ, farm=ГОСП)
        self.assertFalse(р["is_an_actual_farm_sale"])
        self.assertTrue(р["is_a_market_quotation"])

    def test_продаж_лише_з_підтвердними_даними(self):
        без = Ц.запис(КУЛЬТУРА, 7500, "2026-09-20", "накладна", "EXW",
                      Ц.ДОВЕДЕНИЙ_ПРОДАЖ, трактування_пдв=Ц.БЕЗ_ПДВ,
                      farm=ГОСП)
        self.assertFalse(без["is_an_actual_farm_sale"])
        з = Ц.запис(КУЛЬТУРА, 7500, "2026-09-20", "накладна", "EXW",
                    Ц.ДОВЕДЕНИЙ_ПРОДАЖ, трактування_пдв=Ц.БЕЗ_ПДВ,
                    farm=ГОСП,
                    підтвердні={"sale_document": "ВН-17",
                                "sale_volume_t": 420,
                                "sale_counterparty": "покупець"})
        self.assertTrue(з["is_an_actual_farm_sale"])

    def test_старе_імʼя_класу_читається_але_не_означає_продажу(self):
        р = Ц.запис(КУЛЬТУРА, 7500, "2026-09-20", "дж", "EXW", "FARM_ACTUAL",
                    трактування_пдв=Ц.БЕЗ_ПДВ, farm=ГОСП)
        self.assertEqual(р["price_class"], Ц.ОРІЄНТИР_ГОСПОДАРСТВА)
        self.assertFalse(р["is_an_actual_farm_sale"])

    def test_контракт_оголошує_межу(self):
        к = Ц.специфікація()
        self.assertFalse(к["farm_approved_reference_is_a_realised_sale"])
        self.assertFalse(к["market_reference_is_an_actual_farm_sale"])
        self.assertEqual(sorted(к["realised_sale_requires_evidence"]),
                         sorted(Ц.ПІДТВЕРДНІ_ПОЛЯ))


# ── §3 · ЗАСІВ, ІСТОРІЯ, БЕЗПЕЧНИЙ ЗАПИС ────────────────────────────────

class ЗасівІІсторія(Стенд):

    def test_засів_двічі_не_змінює_нічого(self):
        перша, де1, _ = self.засіяти()
        друга, де2, _ = self.засіяти()
        self.assertEqual(len(перша["records"]), len(друга["records"]))
        self.assertTrue(де2.get("no_change") or де2.get("added") == [])
        self.assertEqual({р["price_class"] for р in перша["records"]},
                         {р["price_class"] for р in друга["records"]})

    def test_засів_не_затирає_ручної_правки(self):
        self.засіяти()
        API.записати_ціну(str(self.корінь),
                          self.ціна(грн=8888, дата="2026-10-10",
                                    джерело="рука агронома"), ГОСП)
        таблиця, _ = Ц.прочитати(self.корінь, ГОСП)
        ручна = [р for р in таблиця["records"]
                 if р["source"] == "рука агронома"]
        self.assertEqual(len(ручна), 1)
        self.засіяти()
        таблиця, _ = Ц.прочитати(self.корінь, ГОСП)
        ручна = [р for р in таблиця["records"]
                 if р["source"] == "рука агронома"]
        self.assertEqual(len(ручна), 1)
        self.assertEqual(ручна[0]["price_uah_t"], 8888)
        # Активний вибір людини теж не перевибраний.
        рядок, стан = Ц.активний(таблиця, КУЛЬТУРА)
        self.assertEqual(стан["state"], "ACTIVE")
        self.assertEqual(рядок["source"], "рука агронома")

    def test_спадок_читається_зі_старого_носія_а_не_з_канонічного(self):
        import inspect

        м = _модуль("засів_цін")
        джерело = inspect.getsource(м.імпорт_свого)
        self.assertIn("прочитати_спадок", джерело)
        self.assertNotIn("ГР.прочитати_ціни", джерело)
        self.assertNotIn("farm_price_authority", str(ГР.LEGACY_ШЛЯХИ))

    def test_історія_несе_старе_й_нове_значення(self):
        API.записати_ціну(str(self.корінь), self.ціна(грн=7000), ГОСП)
        о = API.записати_ціну(str(self.корінь), self.ціна(грн=9000), ГОСП)
        таблиця, _ = Ц.прочитати(self.корінь, ГОСП)
        остання = таблиця["revisions"][-1]
        self.assertTrue(остання["price_changes"])
        зміна = остання["price_changes"][0]
        self.assertEqual(зміна["change"], "REPRICED")
        self.assertEqual(зміна["old"]["price_uah_t"], 7000)
        self.assertEqual(зміна["new"]["price_uah_t"], 9000)
        self.assertTrue(остання["reason"])
        self.assertTrue(остання["at"])
        self.assertIn(КУЛЬТУРА, зміна["key"])

    def test_get_віддає_історію_а_не_лічильник(self):
        API.записати_ціну(str(self.корінь), self.ціна(грн=7000), ГОСП)
        API.записати_ціну(str(self.корінь), self.ціна(грн=9000), ГОСП)
        відповідь = API.ціни(str(self.корінь), ГОСП)
        self.assertIn("історія", відповідь)
        self.assertTrue(відповідь["історія"])
        остання = відповідь["історія"][-1]
        self.assertIn("price_changes", остання)
        self.assertTrue(остання["price_changes"])

    def test_відмова_до_запису(self):
        for зміни, очікуване in (
                ({"ціна_грн_т": "абв"}, "INVALID_PRICE_RECORD"),
                ({"ціна_грн_т": 0}, "INVALID_PRICE_RECORD"),
                ({"ціна_грн_т": -5}, "INVALID_PRICE_RECORD"),
                ({"ціна_грн_т": float("inf")}, "INVALID_PRICE_RECORD"),
                ({"дата": "2026-02-31"}, "INVALID_PRICE_RECORD"),
                ({"дата": "жовтень"}, "INVALID_PRICE_RECORD"),
                ({"клас": "ВИГАДКА"}, "INVALID_PRICE_RECORD"),
                ({"пдв": "як_завгодно"}, "INVALID_PRICE_RECORD")):
            запит = self.ціна()
            запит.update(зміни)
            о = API.записати_ціну(str(self.корінь), запит, ГОСП)
            self.assertFalse(о["гаразд"], зміни)
            self.assertEqual(о["стан"], очікуване, зміни)
            self.assertTrue(о.get("зауваги"), зміни)
        # Нічого не записалось.
        таблиця, де = Ц.прочитати(self.корінь, ГОСП)
        self.assertEqual(таблиця["records"], [])

    def test_чуже_господарство_не_пише(self):
        о = API.записати_ціну(str(self.корінь),
                              dict(self.ціна(), господарство="НЕМА"), "НЕМА")
        self.assertFalse(о["гаразд"])
        self.assertEqual(о["стан"], "NO_SUCH_FARM")

    def test_запис_атомарний_і_без_залишків(self):
        API.записати_ціну(str(self.корінь), self.ціна(), ГОСП)
        ш = pathlib.Path(Ц.шлях(self.корінь, ГОСП))
        self.assertTrue(ш.exists())
        self.assertFalse(pathlib.Path(str(ш) + ".tmp").exists())
        # Файл читається як цілий JSON.
        json.loads(ш.read_text(encoding="utf-8"))

    def test_запис_переживає_перезапуск(self):
        API.записати_ціну(str(self.корінь), self.ціна(грн=7777), ГОСП)
        API.скинути_кеш()
        таблиця, де = Ц.прочитати(self.корінь, ГОСП)
        self.assertTrue(де["exists"])
        self.assertEqual(таблиця["records"][0]["price_uah_t"], 7777)


# ── §4 · КРУГООБІГ МЕТОДУ З XLSX ────────────────────────────────────────

class КругообігМетоду(unittest.TestCase):
    """Синтетичний робочий зошит → носій → екран 03."""

    @classmethod
    def setUpClass(cls):
        import openpyxl

        cls.тека = pathlib.Path(tempfile.mkdtemp(prefix="ff_xlsx_"))
        cls.шлях = cls.тека / "синтетичний_протокол.xlsx"
        wb = openpyxl.Workbook()
        w = wb.active
        w.title = ІН.АРКУШ_ПРОТОКОЛУ
        # рядок 1 — службовий, 2 — підписи, 3 — одиниці, 4 — МЕТОДИ
        w.cell(1, 1, "лабораторія")
        for стовпець, (підпис, одиниця, метод) in enumerate(
                [("№", "", ""), ("Лаб. №", "", ""), ("Підпис", "", ""),
                 ("Р", "мг/кг", "Bray-1"),
                 ("Сірка", "мг/кг", "монокальційфосфат 500 ppm P"),
                 ("Калій", "мг/кг", "NH4Ac")], start=1):
            w.cell(2, стовпець, підпис)
            w.cell(3, стовпець, одиниця)
            w.cell(4, стовпець, метод)
        w.cell(5, 1, 1)
        w.cell(5, 2, "58008")
        w.cell(5, 3, "СИНТ-ПОЛЕ-1 зона 1")
        w.cell(5, 4, 15.6)
        w.cell(5, 5, 4.7561)
        w.cell(5, 6, 90.9)
        wb.save(cls.шлях)
        wb.close()

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.тека, ignore_errors=True)

    def test_протокол_читається_з_методами(self):
        прочитане = ІН.протокол(str(self.шлях))
        self.assertTrue(прочитане["гаразд"])
        self.assertEqual(прочитане["проб"], 1)
        методи = ІН.методи_проби(прочитане["проби"][0])
        self.assertEqual(методи["Сірка"]["метод"],
                         "монокальційфосфат 500 ppm P")
        self.assertEqual(методи["Сірка"]["вирок"], "чинний")
        self.assertEqual(методи["Р"]["метод"], "Bray-1")

    def test_карта_для_носія_має_ключі_методів(self):
        карта, звіт = ІН.методи_для_носія(str(self.шлях))
        self.assertTrue(звіт["гаразд"])
        self.assertTrue(карта)
        свої = карта["58008"]
        self.assertEqual(свої["S_method"], "монокальційфосфат 500 ppm P")
        self.assertEqual(свої["P_method"], "Bray-1")
        self.assertEqual(свої["K_method"], "NH4Ac")

    def test_злиття_доливає_метод_у_носій(self):
        карта, _ = ІН.методи_для_носія(str(self.шлях))
        носій = [{"zone_id": "СИНТ-ПОЛЕ-1_Z1", "field_id": "СИНТ-ПОЛЕ-1",
                  "sample_id": "58008", "S": 4.7561, "P_Bray_норм": 15.6}]
        носій, звіт = ІН.злити_методи(носій, карта)
        self.assertGreater(звіт["methods_merged"], 0)
        self.assertEqual(носій[0]["S_method"],
                         "монокальційфосфат 500 ppm P")

    def test_повний_кругообіг_до_сценарію_екрана_03(self):
        """XLSX → карта → носій → ворота сумісності → сценарій."""
        карта, _ = ІН.методи_для_носія(str(self.шлях))
        носій = [{"zone_id": "СИНТ-ПОЛЕ-1_Z1", "field_id": "СИНТ-ПОЛЕ-1",
                  "sample_id": "58008", "S": 4.7561, "ЄКО": 15.0}]
        носій, _ = ІН.злити_методи(носій, карта)
        ознаки = dict(носій[0])
        без = КВ.живлення_кількісно({"S": 4.7561, "ЄКО": 15.0}, {}, "Горох",
                                    30.0, елементи=("S",), сезон=2026)
        з = КВ.живлення_кількісно(ознаки, {}, "Горох", 30.0,
                                  елементи=("S",), сезон=2026)
        # ЩО ДОВОДИТЬ КРУГООБІГ: метод із рядка 4 ДОЇХАВ до оцінювача.
        без_сум = без["indicators"][0]["extraction_compatibility"]
        з_сум = з["indicators"][0]["extraction_compatibility"]
        self.assertFalse(без_сум["method_recorded"])
        self.assertTrue(з_сум["method_recorded"])
        self.assertEqual(з_сум["declared_extraction"],
                         "монокальційфосфат 500 ppm P")
        # СУМІСНІСТЬ вирішує таблиця калібрування, а не сам факт запису:
        # фосфатна витяжка — не шкала Mehlich-3, якою калібрована крива.
        self.assertFalse(з_сум["calibration_compatible"])
        self.assertEqual(з_сум["calibration_extraction"], "Mehlich-3 S")
        self.assertTrue(з["scenarios"][0]["is_a_marked_hypothesis"])
        self.assertFalse(з["scenarios"][0]["valuation_eligible"])
        # ЧИСЛО НЕ ЗМІНИЛОСЬ: метод керує придатністю, не арифметикою.
        self.assertEqual(без["scenarios"][0]["conditional_delta_y"],
                         з["scenarios"][0]["conditional_delta_y"])

    def test_кругообіг_із_сумісною_витяжкою_відкриває_ворота(self):
        """Той самий шлях, але протокол називає шкалу калібрування."""
        карта = {"58008": {"S_method": "Mehlich-3"}}
        носій = [{"sample_id": "58008", "S": 4.7561, "ЄКО": 15.0}]
        носій, _ = ІН.злити_методи(носій, карта)
        res = КВ.живлення_кількісно(dict(носій[0]), {}, "Горох", 30.0,
                                    елементи=("S",), сезон=2026)
        сум = res["indicators"][0]["extraction_compatibility"]
        self.assertTrue(сум["method_recorded"])
        self.assertTrue(сум["calibration_compatible"])
        self.assertTrue(res["scenarios"][0]["valuation_eligible"])

    def test_порожній_рядок_методу_не_вигадує_методу(self):
        import openpyxl

        шлях = self.тека / "без_методу.xlsx"
        wb = openpyxl.Workbook()
        w = wb.active
        w.title = ІН.АРКУШ_ПРОТОКОЛУ
        for стовпець, підпис in enumerate(
                ["№", "Лаб. №", "Підпис", "Сірка"], start=1):
            w.cell(2, стовпець, підпис)
        w.cell(3, 4, "мг/кг")
        # рядок 4 лишається ПОРОЖНІМ
        w.cell(5, 2, "99999")
        w.cell(5, 3, "СИНТ-ПОЛЕ-2 зона 1")
        w.cell(5, 4, 5.0)
        wb.save(шлях)
        wb.close()
        карта, _ = ІН.методи_для_носія(str(шлях))
        свої = карта.get("99999") or {}
        self.assertIsNone(свої.get("S_method"))
        self.assertEqual(свої.get("S_method_вирок"), "немає")

    def test_різний_базовий_урожай_дає_різне_число_і_це_нормально(self):
        """НЕ ДЕФЕКТ. 30 ц/га і 48,2 ц/га — різні базові лінії."""
        один = КВ.живлення_кількісно({"S": 4.7561, "ЄКО": 15.0}, {}, "Горох",
                                     30.0, елементи=("S",), сезон=2026)
        другий = КВ.живлення_кількісно({"S": 4.7561, "ЄКО": 15.0}, {}, "Горох",
                                       48.2, елементи=("S",), сезон=2026)
        а, б = один["scenarios"][0], другий["scenarios"][0]
        self.assertNotEqual(а["conditional_delta_y"], б["conditional_delta_y"])
        # Кожен сценарій НАЗИВАЄ свою базу, тому різниця читається.
        self.assertEqual(а["baseline_yield_c_ha"], 30.0)
        self.assertEqual(б["baseline_yield_c_ha"], 48.2)
        self.assertEqual(а["baseline_crop"], "Горох")
        self.assertEqual(а["baseline_season"], 2026)
        self.assertEqual(а["horizon"], КВ.ГОРИЗОНТ_СЦЕНАРІЮ)
        # Відношення чисел дорівнює відношенню базових урожаїв.
        self.assertAlmostEqual(б["conditional_delta_y"] / а["conditional_delta_y"],
                               48.2 / 30.0, places=3)

    def test_сірка_не_блокує_решти(self):
        res = КВ.живлення_кількісно(
            {"P_Bray_норм": 8.0, "K": 70.0, "S": 4.7561, "ЄКО": 15.0}, {},
            "Горох", 30.0, елементи=("P", "K", "S"), сезон=2026)
        for р in res["indicators"]:
            self.assertIsNotNone(р["diagnostic_loss_c_ha"], р["indicator"])
        несумісні = [с["action_id"] for с in res["scenarios"]
                     if not с["method_compatible"]]
        self.assertEqual(несумісні, ["action.correct_sulfur"])

    def test_чужий_метод_lab_py_не_позичається(self):
        from app.core import lab

        # У довіднику іншої лабораторії метод сірки є…
        self.assertTrue(lab.ПОКАЗНИКИ["S"]["метод"])
        self.assertIn("56667", lab.ПРОФІЛЬ["джерело_методів"])
        # …але без оголошеного методу поля ворота лишаються закритими.
        res = КВ.живлення_кількісно({"S": 4.7561, "ЄКО": 15.0}, {}, "Горох",
                                    30.0, елементи=("S",), сезон=2026)
        сум = res["indicators"][0]["extraction_compatibility"]
        self.assertFalse(сум["method_compatible"])
        self.assertNotIn("500 ppm", str(сум["declared_extraction"]))


# ── МЕТОД ВІДОМИЙ ≠ МЕТОД СУМІСНИЙ ІЗ КАЛІБРУВАННЯМ ─────────────────────

class СумісністьКалібрування(unittest.TestCase):
    """РЕГРЕСІЯ. Непорожня назва витяжки давала `method_compatible=True`, і
    `P500ppm` ставав «сумісним» із кривою, каліброваною на Mehlich-3 S."""

    def сум(self, ключ, метод):
        from app.core import відгук_ґрунту as ВГ

        пок = (ВГ.параметри()["показники"] or {}).get(ключ)
        return КВ.сумісність_витяжки(пок, метод, ключ)

    # ── негативні: метод записаний, шкала інша ───────────────────────────
    def test_сірка_p500ppm_записана_але_не_сумісна(self):
        с = self.сум("S", "P500ppm")
        self.assertTrue(с["method_recorded"])
        self.assertFalse(с["calibration_compatible"])
        self.assertFalse(с["method_compatible"])
        self.assertEqual(с["method_compatibility"], КВ.МЕТОД_ЗАПИСАНИЙ)
        self.assertEqual(с["calibration_extraction"], "Mehlich-3 S")
        self.assertFalse(с["conversion_factor_invented"])
        self.assertTrue(с["measurement_preserved"])
        self.assertIsNone(с["harmonisation_rule"])

    def test_фосфор_olsen_без_зведення_не_сумісний(self):
        с = self.сум("P", "Olsen")
        self.assertTrue(с["method_recorded"])
        self.assertFalse(с["calibration_compatible"])
        self.assertEqual(с["calibration_extraction"], "Bray-1")

    def test_калій_mehlich_не_сумісний_із_амоній_ацетатом(self):
        с = self.сум("K", "Mehlich-3")
        self.assertTrue(с["method_recorded"])
        self.assertFalse(с["calibration_compatible"])

    def test_невідома_витяжка_це_не_записаний_метод(self):
        с = self.сум("S", None)
        self.assertFalse(с["method_recorded"])
        self.assertFalse(с["calibration_compatible"])
        self.assertEqual(с["method_compatibility"], КВ.МЕТОД_ПІД_ПИТАННЯМ)

    # ── позитивні: шкала та сама або зведена ─────────────────────────────
    def test_фосфор_bray_сумісний(self):
        с = self.сум("P", "Bray")
        self.assertTrue(с["method_recorded"])
        self.assertTrue(с["calibration_compatible"])
        self.assertEqual(с["method_compatibility"], КВ.МЕТОД_ЧИННИЙ)

    def test_наявна_гармонізація_olsen_bray_зберігається(self):
        """Крок нормалізації вже переводить Olsen у шкалу Bray."""
        с = self.сум("P", "Olsen→Bray")
        self.assertTrue(с["calibration_compatible"])
        self.assertEqual(с["harmonisation_rule"], "olsen→bray")

    def test_калій_і_магній_на_амоній_ацетаті_сумісні(self):
        for ключ in ("K", "Mg"):
            с = self.сум(ключ, "NH4Ac")
            self.assertTrue(с["calibration_compatible"], ключ)
            self.assertEqual(с["calibration_extraction"], "NH₄Ac", ключ)

    def test_сірка_на_mehlich_була_б_сумісною(self):
        с = self.сум("S", "Mehlich-3")
        self.assertTrue(с["calibration_compatible"])

    # ── наслідки для сценарію ────────────────────────────────────────────
    def test_p500ppm_не_стає_застосовним_ані_оціненим(self):
        res = КВ.живлення_кількісно(
            {"S": 4.7561, "ЄКО": 15.0, "S_method": "P500ppm"}, {}, "Горох",
            30.0, елементи=("S",), сезон=2026)
        р, с = res["indicators"][0], res["scenarios"][0]
        # Вимір і фізичний сценарій ЗБЕРЕЖЕНІ…
        self.assertEqual(р["measured"], 4.7561)
        self.assertIsNotNone(р["diagnostic_loss_c_ha"])
        self.assertIsNotNone(с["conditional_delta_y"])
        # …але застосовним і оцінюваним не стають.
        self.assertTrue(с["is_a_marked_hypothesis"])
        self.assertFalse(с["applicable"])
        self.assertFalse(с["valuation_eligible"])
        self.assertEqual(с["blocked_reason"], КВ.ВИТЯЖКА_НЕСУМІСНА)

    def test_p500ppm_не_оцінюється_в_гривні(self):
        from app.core.напрями import гроші as ГР

        res = КВ.живлення_кількісно(
            {"S": 4.7561, "ЄКО": 15.0, "S_method": "P500ppm"}, {}, "Горох",
            30.0, елементи=("S",), сезон=2026)
        ворота = ГР.ворота_ціни(
            {"crop": "Горох", "price_uah_t": 10000,
             "as_of_date": "2026-09-20", "source": "тест",
             "vat_status": "without VAT", "delivery_basis": "EXW",
             "price_class": "contract", "snapshot_version": "t/1",
             "farm_ownership": "ESTABLISHED",
             "source_kind": "farm_directory"}, "Горох")
        оцінений = ГР.оцінити_сценарій(res["scenarios"][0], ворота)
        self.assertIsNone(оцінений["preplanning_gross_uah_per_ha"])
        self.assertEqual(оцінений["preplanning_state"], КВ.ВИТЯЖКА_НЕСУМІСНА)
        self.assertTrue(оцінений["physical_estimate_preserved"])

    def test_pkmg_числа_не_змінились_від_цієї_правки(self):
        """Жоден НЕсірчаний результат не зрушив."""
        очікуване = {("P", "Bray"): 5.73, ("P", "Olsen→Bray"): 5.73,
                     ("K", "NH4Ac"): 3.73, ("Mg", "NH4Ac"): 0.0}
        for (ключ, метод), недобір in очікуване.items():
            колонка = "P_Bray_норм" if ключ == "P" else ключ
            вимір = {"P": 8.0, "K": 70.0, "Mg": 90.0}[ключ]
            res = КВ.живлення_кількісно(
                {"ЄКО": 15.0, колонка: вимір, "%s_method" % ключ: метод}, {},
                "Горох", 30.0, елементи=(ключ,), сезон=2026)
            р = res["indicators"][0]
            self.assertTrue(р["extraction_compatibility"]["calibration_compatible"],
                            (ключ, метод))
            self.assertAlmostEqual(р["diagnostic_loss_c_ha"], недобір, places=2,
                                   msg=(ключ, метод))

    def test_контракт_оголошує_межу(self):
        к = КВ.специфікація()
        self.assertFalse(к["method_recorded_implies_calibration_compatible"])
        self.assertFalse(к["conversion_factor_invented"])
        self.assertIn(КВ.МЕТОД_ЗАПИСАНИЙ, к["method_compatibility_states"])
        калібр = к["calibration_by_indicator"]
        self.assertEqual(калібр["S"]["calibration_extraction"], "Mehlich-3 S")
        self.assertEqual(калібр["P"]["calibration_extraction"], "Bray-1")
        self.assertEqual(калібр["P"]["harmonisations"], ["olsen→bray"])
        self.assertEqual(калібр["S"]["harmonisations"], [])


# ── ДВА ГОСПОДАРСТВА · ТА САМА КУЛЬТУРА ─────────────────────────────────

class ДваГосподарстваОднаКультура(unittest.TestCase):

    def setUp(self):
        self.корінь = pathlib.Path(tempfile.mkdtemp(prefix="ff_дві_"))
        for farm in ("ФЕРМА-X", "ФЕРМА-Y"):
            тека = self.корінь / farm
            тека.mkdir(parents=True)
            (тека / "господарство.json").write_text(
                json.dumps({"назва": farm, "компас": True},
                           ensure_ascii=False), encoding="utf-8")
        API.скинути_кеш()

    def tearDown(self):
        shutil.rmtree(self.корінь, ignore_errors=True)
        API.скинути_кеш()

    def test_незалежні_ціни_й_кеші(self):
        for farm, грн in (("ФЕРМА-X", 7000), ("ФЕРМА-Y", 9500)):
            API.записати_ціну(str(self.корінь), {
                "господарство": farm, "культура": КУЛЬТУРА,
                "ціна_грн_т": грн, "дата": "2026-10-08", "джерело": "своє",
                "базис": "EXW", "пдв": Ц.З_ПДВ,
                "клас": Ц.ОРІЄНТИР_ГОСПОДАРСТВА, "активна": True}, farm)
        x, _ = ГР.прочитати_ціни(str(self.корінь), "ФЕРМА-X")
        y, _ = ГР.прочитати_ціни(str(self.корінь), "ФЕРМА-Y")
        self.assertEqual(float(x[КУЛЬТУРА]["price_uah_t"]), 7000.0)
        self.assertEqual(float(y[КУЛЬТУРА]["price_uah_t"]), 9500.0)
        self.assertEqual(x[КУЛЬТУРА]["farm"], "ФЕРМА-X")
        self.assertEqual(y[КУЛЬТУРА]["farm"], "ФЕРМА-Y")

    def test_правка_одного_не_скидає_кеш_іншого(self):
        with API._ЗАМОК:
            API._КЕШ[(str(self.корінь), "ФЕРМА-X", "f1")] = {"farm": "X"}
            API._КЕШ[(str(self.корінь), "ФЕРМА-Y", "f2")] = {"farm": "Y"}
        о = API.записати_ціну(str(self.корінь), {
            "господарство": "ФЕРМА-X", "культура": КУЛЬТУРА,
            "ціна_грн_т": 7100, "дата": "2026-10-09", "джерело": "своє",
            "базис": "EXW", "пдв": Ц.БЕЗ_ПДВ,
            "клас": Ц.ОРІЄНТИР_ГОСПОДАРСТВА}, "ФЕРМА-X")
        self.assertEqual(о["кеш_скинуто"]["entries_dropped"], 1)
        with API._ЗАМОК:
            self.assertEqual([к[1] for к in API._КЕШ], ["ФЕРМА-Y"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
