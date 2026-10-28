# -*- coding: utf-8 -*-
"""Прийом аналізів ґрунту за полями й зонами (зауваження Власника №5, DEC-056).

Синтетичні файли того самого формату, що надсилає лабораторія й підрядник
відбору: протокол .xlsx («Таблиця даних»: підпис · одиниця · метод), той
самий протокол у CSV, зони .zip з KML на поле і зони .zip із Shapefile.
Перевіряє: вид «по полю / по зонах», правило фосфору, нуль «не міряли»,
конфлікти, ручну привʼязку поля, два протоколи одного поля поруч і
`проєкцію()` назад у вигляд `ґрунт.json`.
"""

import csv
import datetime as dt
import os
import shutil
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import openpyxl  # noqa: E402

from app.core import history, прийом_ґрунту as Г, зміни_даних as З  # noqa: E402
from app.core.catalog import Картотека  # noqa: E402

ШАПКА = ["Постачальник", "Лаб. ID зразка", "Номер поля", "рН (Н2О, 1:1)", "рН (КСІ)", "pH Sikora buffer",
         "Орг. р-на", "Р", "Р", "К", "Mg", "Ca", "S", "Пісок ", "USDA Texture"]
ОДИНИЦІ = [None, None, None, None, None, None, "%", "мг/кг", "мг/кг", "мг/кг", "мг/кг", "%", "мг/кг", "%", None]
МЕТОДИ = [None, None, None, None, None, None, "Ox-Red", "Bray", "Olsen", "NH4Ac", "NH4Ac", None, "P500ppm", None, None]
# (лаб, підпис, pH H2O, pH KCl, буфер, ОР, P Bray, P Olsen, K, Mg, Ca%, S, пісок, текстура)
ЗРАЗКИ = [
    (91001, "Клієнт: Тест, Поле: F_A, Зразок №1", 5.4, 4.8, 6.6, 3.3, 30.0, 0, 160, 90, 50.0, 9.9, 48.6, "LOAM"),
    (91002, "Клієнт: Тест, Поле: F_A, Зразок №2", 7.1, 6.5, 0, 5.0, 0, 20.0, 130, 240, 80.0, 6.1, 20.0, "SILT LOAM"),
    (91003, "Клієнт: Тест, Поле: F_B", 6.0, 5.2, 6.7, 4.0, 15.0, 0, 120, 150, 70.0, 8.0, 30.0, "LOAM"),
    (91004, "Клієнт: Тест, Поле: F_X, Зразок №1", 6.2, 5.5, 6.8, 4.1, 18.0, 0, 110, 140, 69.0, 7.0, 31.0, "LOAM"),
]


def книга(шлях, зразки=ЗРАЗКИ, номер="91001/004", дата=dt.datetime(2026, 9, 2)):
    wb = openpyxl.Workbook()
    д = wb.active
    д.title = "Діаграма"
    д.append([None, "     Протокол агрохімічного аналізу ґрунту   №", номер])
    д.append([None, "від", дата])
    т = wb.create_sheet("Таблиця даних")
    т.append([])
    т.append(ШАПКА)
    т.append(ОДИНИЦІ)
    т.append(МЕТОДИ)
    for з in зразки:
        т.append(["Тест"] + list(з))
    wb.save(шлях)


def csv_файл(шлях):
    with open(шлях, "w", encoding="utf-8-sig", newline="") as ф:
        п = csv.writer(ф, delimiter=";")
        п.writerow(ШАПКА)
        п.writerow([о or "" for о in ОДИНИЦІ])
        п.writerow([м or "" for м in МЕТОДИ])
        for з in ЗРАЗКИ:
            п.writerow(["Тест"] + [str(х).replace(".", ",") if isinstance(х, float) else х for х in з])


# Синтетичний квадрат зони: координати будуються, а не пишуться числами,
# щоб сторожа приватності не плутала їх зі справжніми.
Х0, У0, КРОК = 30, 50, 1e-3


def _квадрат(зсув):
    х, у = Х0 + зсув, У0
    точки = [(х, у), (х + КРОК, у), (х + КРОК, у + КРОК), (х, у + КРОК), (х, у)]
    return " ".join("%.4f,%.4f,0" % т for т in точки)


def kml(зони, дата="13.08.2026"):
    мітки = "".join(
        '<Placemark><ExtendedData><SchemaData><SimpleData name="Field">x</SimpleData>'
        '<SimpleData name="Dataset">%s</SimpleData><SimpleData name="Obj. Id">%d</SimpleData>'
        '</SchemaData></ExtendedData><MultiGeometry><Polygon><outerBoundaryIs><LinearRing>'
        '<coordinates>%s</coordinates></LinearRing></outerBoundaryIs></Polygon></MultiGeometry></Placemark>'
        % (дата, н, _квадрат(н * 0.01)) for н in зони)
    return ('<?xml version="1.0" encoding="UTF-8"?><kml><Document>%s</Document></kml>' % мітки).encode("utf-8")


class Прийом(unittest.TestCase):
    def setUp(self):
        self.т = tempfile.mkdtemp(prefix="ff_ґрунт_")
        self.корінь = os.path.join(self.т, "робота")
        os.makedirs(os.path.join(self.корінь, "Тестове"))
        self.к = Картотека(self.корінь)
        for поле in ("F_A", "F_B", "F_C", "F_Y"):
            self.к.завести_поле("Тестове", поле)
        self.протокол = os.path.join(self.т, "протокол.xlsx")
        книга(self.протокол)
        self.зони = os.path.join(self.т, "зони.zip")
        with zipfile.ZipFile(self.зони, "w") as z:
            z.writestr("Зони/F_A_Feature ID.kml", kml([1, 2]))
            z.writestr("Зони/F_B_Feature ID.kml", kml([1]))
            z.writestr("Зони/F_C_Feature ID.kml", kml([1, 2, 3]))

    def tearDown(self):
        shutil.rmtree(self.т, ignore_errors=True)

    def test_протокол_і_правила(self):
        п = Г.прочитати_протокол(self.протокол)
        self.assertEqual(п["протокол"]["номер"], "91001/004")
        self.assertEqual(п["протокол"]["дата"], "2026-09-02")
        р = {х["zone_id"]: х for х in п["рядки"]}
        self.assertEqual(set(р), {"F_A_Z1", "F_A_Z2", "F_B_Z1", "F_X_Z1"})
        self.assertEqual(р["F_B_Z1"]["sample_id"], "91003", "зразок без «Зразок №» — зона 1")
        self.assertEqual((р["F_A_Z1"]["P_Bray_норм"], р["F_A_Z1"]["P_method"]), (30.0, "Bray"))
        self.assertEqual((р["F_A_Z2"]["P_Bray_норм"], р["F_A_Z2"]["P_method"]), (28.0, "Olsen→Bray"))
        self.assertIsNone(р["F_A_Z1"]["P_Olsen"], "нуль у колонці Olsen — «не міряли»")
        self.assertIsNone(р["F_A_Z2"]["pH_буф"], "нуль у буферному pH — «не міряли»")
        self.assertEqual(р["F_A_Z1"]["Ca_percent"], 50.0, "Ca у % — насиченість, не мг/кг")
        self.assertEqual(р["F_A_Z1"]["S"], 9.9)
        self.assertEqual(р["F_A_Z1"]["USDA_texture"], "LOAM")
        self.assertEqual(п["невпізнані_колонки"], [])

    def test_csv_той_самий_результат_із_датою_з_форми(self):
        шлях = os.path.join(self.т, "протокол.csv")
        csv_файл(шлях)
        без = Г.прочитати_протокол(шлях)
        self.assertTrue(any("немає дати" in з["що"] for з in без["застереження"]))
        п = Г.прочитати_протокол(шлях, номер="91001/004", дата="2026-09-02")
        еталон = Г.прочитати_протокол(self.протокол)
        прибрати = lambda р: {к: v for к, v in р.items() if к != "джерело_протоколу"}
        self.assertEqual([прибрати(р) for р in п["рядки"]], [прибрати(р) for р in еталон["рядки"]])

    def test_зони_kml_і_вид(self):
        з = Г.прочитати_зони(self.зони)
        self.assertEqual(sorted(з["F_A"]["зони"]), ["1", "2"])
        self.assertEqual(з["F_A"]["дата_набору"], "2026-08-13")
        self.assertGreater(з["F_A"]["зони"]["1"]["площа_га"], 0)
        звʼязок = Г.зіставити(self.к, "Тестове", Г.прочитати_протокол(self.протокол), з)
        вид = {п["поле"]: п["вид"] for п in звʼязок["поля"]}
        self.assertEqual((вид["F_A"], вид["F_B"], вид["F_C"]), ("зони", "поле", "зони"))
        що = [(к["поле"], к["що"]) for к in звʼязок["конфлікти"]]
        self.assertTrue(any(п == "F_X" and "немає в картотеці" in т for п, т in що))

    def test_зони_shapefile(self):
        import geopandas as gpd
        from shapely.geometry import box
        тека = os.path.join(self.т, "шейп")
        os.makedirs(тека)
        gpd.GeoDataFrame({"Field": ["F_A", "F_A"], "Obj. Id": [1, 2], "Dataset": ["13.08.2026"] * 2},
                         geometry=[box(Х0, У0, Х0 + КРОК, У0 + КРОК), box(Х0 + 2 * КРОК, У0, Х0 + 3 * КРОК, У0 + КРОК)],
                         crs=4326).to_file(os.path.join(тека, "зони.shp"))
        шлях = os.path.join(self.т, "зони_shp.zip")
        with zipfile.ZipFile(шлях, "w") as z:
            for ім in os.listdir(тека):
                z.write(os.path.join(тека, ім), ім)
        з = Г.прочитати_зони(шлях)
        self.assertEqual(sorted(з["F_A"]["зони"]), ["1", "2"])
        self.assertAlmostEqual(з["F_A"]["зони"]["1"]["площа_га"], з["F_A"]["зони"]["2"]["площа_га"], places=2)
        self.assertEqual(з["F_A"]["дата_набору"], "2026-08-13")

    def test_зони_проти_контуру_поля(self):
        """Центр зони — у контурі свого поля; площа зон — як у контуру; без контуру — так і сказано."""
        import geopandas as gpd
        from shapely.geometry import box
        # F_A: контур рівно під двома зонами (квадрати зі зсувом 0,01 і 0,02)
        контур_a = box(Х0 + 0.01, У0, Х0 + 0.02 + КРОК, У0 + КРОК).difference(
            box(Х0 + 0.01 + КРОК, У0, Х0 + 0.02, У0 + КРОК))
        self.к.покласти_контур("Тестове", "F_A", gpd.GeoDataFrame(geometry=[контур_a], crs=4326))
        # F_C: контур далеко від своїх зон
        self.к.покласти_контур("Тестове", "F_C", gpd.GeoDataFrame(
            geometry=[box(Х0 + 1, У0 + 1, Х0 + 1 + КРОК, У0 + 1 + КРОК)], crs=4326))
        звʼязок = Г.зіставити(self.к, "Тестове", Г.прочитати_протокол(self.протокол), Г.прочитати_зони(self.зони))
        за_полем = {}
        for п in звʼязок["попередження"]:
            за_полем.setdefault(п["поле"], []).append(п["що"])
        self.assertNotIn("F_A", за_полем, за_полем.get("F_A"))
        self.assertEqual(sum("поза контуром" in т for т in за_полем["F_C"]), 3)
        self.assertTrue(any("площа зон" in т for т in за_полем["F_C"]))
        self.assertTrue(any("немає контуру" in т for т in за_полем["F_B"]))
        self.assertTrue(all(к["що"] for к in звʼязок["конфлікти"]), "попередження не підмішуються в конфлікти")

    def test_ручна_привʼязка_поля(self):
        п = Г.прочитати_протокол(self.протокол)
        звʼязок = Г.зіставити(self.к, "Тестове", п, None, звірка={"F_X": "F_Y"})
        поля = {х["поле"]: х for х in звʼязок["поля"]}
        self.assertNotIn("F_X", поля)
        self.assertTrue(поля["F_Y"]["у_картотеці"])
        self.assertEqual(поля["F_Y"]["зразки"][0]["zone_id"], "F_Y_Z1")
        self.assertEqual(поля["F_Y"]["зразки"][0]["поле_у_файлі"], "F_X")

    def test_код_поля_кирилицею_двійниками(self):
        """«КМ_02_229» у протоколі (кирилиця) — те саме поле, що «KM_02_229» у господарстві; кирилична назва
        без латинського двійника лишається, як є (протокол товариство «Зерно» 21.08.2026)."""
        self.к.завести_поле("Тестове", "KM_02_229")
        шлях = os.path.join(self.т, "кирилиця.xlsx")
        книга(шлях, [(91010, "Клієнт: Тест, Поле: КМ_02_229; Зразок № 1") + ЗРАЗКИ[0][2:],
                     (91011, "Клієнт: Тест, Поле: Берестівка, Зразок №1") + ЗРАЗКИ[0][2:]])
        п = Г.прочитати_протокол(шлях)
        self.assertEqual([р["field_id"] for р in п["рядки"]], ["КМ_02_229", "Берестівка"])
        поля = {х["поле"]: х for х in Г.зіставити(self.к, "Тестове", п)["поля"]}
        self.assertTrue(поля["KM_02_229"]["у_картотеці"])
        self.assertEqual(поля["KM_02_229"]["зразки"][0]["поле_у_файлі"], "КМ_02_229")
        self.assertFalse(поля["Берестівка"]["у_картотеці"])

    def test_зразок_без_зони_і_зона_без_зразка(self):
        з = Г.прочитати_зони(self.зони)
        з["F_A"]["зони"].pop("2")
        з["F_B"]["зони"]["5"] = dict(з["F_B"]["зони"]["1"])
        звʼязок = Г.зіставити(self.к, "Тестове", Г.прочитати_протокол(self.протокол), з)
        що = {(к["поле"], к["зона"], к["що"].split(",")[0]) for к in звʼязок["конфлікти"]}
        self.assertIn(("F_A", "2", "зразок є"), що)
        self.assertIn(("F_B", "5", "зона є"), що)

    def test_закладання_два_протоколи_і_проєкція(self):
        г = os.path.join(self.корінь, "Тестове")
        пр, _ = Г.пропозиції(self.к, "Тестове", Г.прочитати_протокол(self.протокол), Г.прочитати_зони(self.зони))
        З.прийняти(г, З.скласти("Тестове", пр, режим="додати"))
        другий = os.path.join(self.т, "другий.xlsx")
        книга(другий, зразки=[ЗРАЗКИ[2]], номер="99000/001", дата=dt.datetime(2026, 10, 1))
        пр2, _ = Г.пропозиції(self.к, "Тестове", Г.прочитати_протокол(другий), None)
        З.прийняти(г, З.скласти("Тестове", пр2, режим="додати"))
        блок = history.блок(self.к.тека_поля("Тестове", "F_B"), Г.БЛОК)["роки"]["2026"]
        self.assertIn("91001/004 · зона 1", блок)
        self.assertIn("99000/001 · зона 1", блок, "новий протокол не стирає попереднього")
        self.assertEqual(блок["91001/004 · зона 1"]["_зона"]["вид"], "поле")
        рядки = Г.проєкція(self.к, "Тестове")
        self.assertEqual(len(рядки), 4)
        self.assertTrue(all("_зона" not in р for р in рядки), "службова частина не потрапляє в рядки")
        self.assertEqual(рядки[0]["zone_id"], "F_A_Z1", "порядок закладання зберігається")

    def test_методи_одиниці_межа_й_невідоме_дп04(self):
        """ДП-04: метод і одиниця кожного показника — з протоколу; Mehlich-3 — окремими ключами, без зведення до
        Bray; «<1», нуль і порожньо різні; непідтримана колонка збережена без тлумачення; глибина з шапки."""
        шапка = ["Постачальник", "Лаб. ID зразка", "Номер поля", "рН (КСІ)", "Р", "К", "К", "Mo"]
        одиниці = [None, None, None, None, "мг/кг", "мг/кг", "мг/кг", "мг/кг"]
        методи = [None, None, None, None, "Mehlich-3", "Mehlich-3", "NH4Ac", "Grigg"]
        wb = openpyxl.Workbook()
        д = wb.active
        д.title = "Діаграма"
        д.append([None, "Протокол №", "93001/002"])
        д.append([None, "від", dt.datetime(2026, 9, 2)])
        д.append([None, "Глибина відбору: 0-30 см"])
        т = wb.create_sheet("Таблиця даних")
        for ряд in ([], шапка, одиниці, методи,
                    ["Тест", 93001, "Клієнт: Тест, Поле: F_A, Зразок №1", 5.1, 41.0, 150.0, 120.0, "<0,1"],
                    ["Тест", 93002, "Клієнт: Тест, Поле: F_A, Зразок №2", 5.6, "<1", 0, None, 0.3]):
            т.append(ряд)
        шлях = os.path.join(self.т, "мехліх.xlsx")
        wb.save(шлях)
        п = Г.прочитати_протокол(шлях)
        р = {х["zone_id"]: х for х in п["рядки"]}
        self.assertEqual((р["F_A_Z1"]["P_Mehlich3"], р["F_A_Z1"]["K_M3"], р["F_A_Z1"]["K"]), (41.0, 150.0, 120.0))
        self.assertEqual((р["F_A_Z1"]["P_Bray_норм"], р["F_A_Z1"]["P_method"]), (None, None),
                         "Mehlich-3 не зводиться до Bray наздогад")
        self.assertEqual(п["показники"]["K_M3"]["метод"], "Mehlich-3")
        self.assertEqual((п["показники"]["K"]["метод"], п["показники"]["K"]["одиниця"]), ("NH4Ac", "мг/кг"))
        self.assertEqual(п["протокол"]["глибина_см"], "0–30")
        дж1, дж2 = п["походження"]["F_A_Z1"], п["походження"]["F_A_Z2"]
        self.assertIsNone(р["F_A_Z2"]["P_Mehlich3"])
        self.assertEqual(дж2["нижче_межі"], {"P_Mehlich3": "<1"}, "«<1» — не число і не порожньо")
        self.assertEqual(р["F_A_Z2"]["K_M3"], 0.0, "нуль — вимір")
        self.assertIsNone(р["F_A_Z2"]["K"])
        self.assertNotIn("K", дж2["нижче_межі"], "порожня клітинка — не «нижче межі»")
        self.assertEqual([(і["підпис"], і["метод"], і["значення"]) for і in дж1["інші"]], [("Mo", "Grigg", "<0,1")])
        self.assertEqual((дж1["рядок_файла"], дж2["рядок_файла"]), (5, 6))
        # Історія: значення — як у ґрунт.json; походження — поруч, у «_джерелі»; проєкція його знімає.
        г = os.path.join(self.корінь, "Тестове")
        пр, _ = Г.пропозиції(self.к, "Тестове", п, None)
        З.прийняти(г, З.скласти("Тестове", пр, режим="додати"))
        запис = history.блок(self.к.тека_поля("Тестове", "F_A"), Г.БЛОК)["роки"]["2026"]["93001/002 · зона 2"]
        self.assertEqual(запис["_джерело"]["показники"]["P_Mehlich3"]["метод"], "Mehlich-3")
        self.assertEqual(запис["_джерело"]["нижче_межі"], {"P_Mehlich3": "<1"})
        self.assertTrue(all("_джерело" not in х for х in Г.проєкція(self.к, "Тестове")))

    def test_протокол_одного_поля_зі_сторінки_аналізів(self):
        комірка = lambda з: {"сирець": str(з), "значення": з, "вид": "число"}
        розбір = {"файл": "лаб.csv", "точки": [
            {"номер_лабораторії": "1", "pH_KCl": комірка(5.4), "P_Olsen": комірка(20.0), "K_нас": комірка(3.1),
             "Mo": комірка(0.2)},
            {"номер_лабораторії": "2", "pH_KCl": {"сирець": "<4", "значення": None, "вид": "цензуровано"},
             "P_Bray": комірка(35.0)}]}
        протокол = Г.протокол_з_лабораторії(розбір, "F_Y", "77/1", "2026-09-15")
        р1, р2 = протокол["рядки"]
        self.assertEqual((р1["zone_id"], р1["pH_KCl"], р1["K_percent"]), ("F_Y_Z1", 5.4, 3.1))
        self.assertEqual((р1["P_Bray_норм"], р1["P_method"]), (28.0, "Olsen→Bray"))
        self.assertNotIn("Mo", р1)
        self.assertNotIn("pH_KCl", р2, "цензуроване значення не стає числом")
        пр, _ = Г.пропозиції(self.к, "Тестове", протокол)
        З.прийняти(os.path.join(self.корінь, "Тестове"), З.скласти("Тестове", пр, режим="уточнити"))
        блок = history.блок(self.к.тека_поля("Тестове", "F_Y"), Г.БЛОК)["роки"]["2026"]
        self.assertEqual(sorted(к for к in блок if "зона" in к), ["77/1 · зона 1", "77/1 · зона 2"])
        self.assertFalse(Г.протокол_з_лабораторії(розбір, "F_Y", None, None)["протокол"]["дата"])

    def test_без_дати_не_закладається(self):
        шлях = os.path.join(self.т, "протокол.csv")
        csv_файл(шлях)
        пр, звʼязок = Г.пропозиції(self.к, "Тестове", Г.прочитати_протокол(шлях), None)
        self.assertEqual(пр, [])
        self.assertTrue(any("немає дати" in к["що"] for к in звʼязок["конфлікти"]))

    def test_рядки_з_системи_в_історію(self):
        рядки = Г.прочитати_протокол(self.протокол)["рядки"][:3]
        зони = [{"zone_id": "F_A_Z1", "площа_зони_га": 1.5}]
        пр, поза = Г.пропозиції_з_рядків(self.к, "Тестове", рядки, зони)
        З.прийняти(os.path.join(self.корінь, "Тестове"), З.скласти("Тестове", пр, режим="додати"))
        self.assertEqual(Г.проєкція(self.к, "Тестове"), рядки)
        блок = history.блок(self.к.тека_поля("Тестове", "F_A"), Г.БЛОК)["роки"]["2026"]
        self.assertEqual(блок["91001/004 · зона 1"]["_зона"]["площа_га"], 1.5)
        self.assertEqual(поза, [])


class КонтуриЗонKML(unittest.TestCase):
    """Карта перевірки ґрунту (доробка після плану «стиль A»): контур кожної зони з KML для показу."""

    def test_контури_за_номером_зони(self):
        from app.core import zones_kml
        кільце = "30.0,50.0 30.01,50.0 30.01,50.01 30.0,50.01 30.0,50.0"
        текст = "".join('<Placemark><SimpleData name="Obj. Id">%d</SimpleData><Polygon><outerBoundaryIs><LinearRing>'
                        '<coordinates>%s</coordinates></LinearRing></outerBoundaryIs></Polygon></Placemark>' % (н, кільце)
                        for н in (1, 2))
        к = zones_kml.контури(текст)
        self.assertEqual(sorted(к), ["1", "2"])
        self.assertEqual(к["1"]["type"], "MultiPolygon")
        self.assertEqual(к["1"]["coordinates"][0][0][1], [30.01, 50.0])
        # Площі й центри рахує `розібрати` — контури їх не змінюють.
        self.assertEqual(len(zones_kml.розібрати(текст)), 2)


if __name__ == "__main__":
    unittest.main()
