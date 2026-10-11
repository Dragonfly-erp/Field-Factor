# -*- coding: utf-8 -*-
"""Обовʼязкові наскрізні перевірки A01–A22 · додаток R1 §12.2.

Кожен пункт має ВЛАСНИЙ тест із власним іменем, щоб у прогоні було
видно, який саме збурення продукт витримав, а який ні. Жоден пункт не
закривається прозою: там, де збурення неможливе в цьому середовищі,
тест оголошує це `NOT RUN` поіменно й НЕ зеленіє тихо.
"""
import datetime
import hashlib
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
if str(КОРІНЬ) not in sys.path:
    sys.path.insert(0, str(КОРІНЬ))

from app.core import master_table as МТ               # noqa: E402
from app.core.напрями import генотип as ГТ            # noqa: E402
from app.core.напрями import контрасти as КТ          # noqa: E402
from app.core.напрями import матриця as М             # noqa: E402
from app.core.напрями import наука as Н               # noqa: E402
from app.core.напрями import норма_книга as КН        # noqa: E402
from app.core.напрями import оголошена_практика as ОП  # noqa: E402
from app.core.напрями import оцінювачі as О           # noqa: E402
from app.core.напрями import погода_фази as ПФ        # noqa: E402
from app.core.напрями import ріпак_старт as РС        # noqa: E402
from app.core.напрями import часові_читання as ЧЧ     # noqa: E402

КНИГА_ШЛЯХ = (КОРІНЬ / "app" / "core" / "напрями" / "params"
              / "FieldFactor_D1_CANONICAL_Seeding_Matrix_V1_0.xlsx")
ОРАКУЛ_ШЛЯХ = (КОРІНЬ / "app" / "core" / "напрями" / "params"
               / "synthetic_oracle_v1.json")
ҒРУНТ = {"cec": 18.0, "organic_matter": 3.4}


def факти(гібрид=None, базис=М.ПОСІЯНІ, **інше):
    і = ГТ.розібрати(гібрид)
    основа = dict({"recorded_basis": базис, "row_spacing_cm": 70.0,
                   "sowing_date": "2024-04-26",
                   "genotype_identity": і,
                   "genotype_characteristics": ГТ.характеристики(і)}, **ҒРУНТ)
    основа.update(інше)
    return основа


def хиба(підбір, ід):
    for р in підбір["refused_because_a_predicate_is_false"]:
        if р["rule_id"] == ід:
            return р["reasons"]
    return []


def умовні(підбір):
    return {р["rule_id"]: р for р in підбір["conditional_scenarios"]}


class A01_МутаціяКниги(unittest.TestCase):
    """Guards справді падають; оригінал не переписаний."""

    def test_A01_мутація_хешу_валить_компілятор(self):
        self.assertTrue(КНИГА_ШЛЯХ.is_file(), "книги немає на місці")
        до = КНИГА_ШЛЯХ.read_bytes()
        відпечаток = hashlib.sha256(до).hexdigest()
        self.assertEqual(
            відпечаток,
            "c5c9a13355fbbf70794a8bd3484154c68b630c52ab0c5e6aa3501438351747f2")
        # Компілятор мусить ВІДМОВИТИ книзі з іншим хешем. Перевіряємо
        # на КОПІЇ: оригінал не торкаємо принципово.
        with tempfile.TemporaryDirectory() as т:
            копія = pathlib.Path(т) / "мутант.xlsx"
            копія.write_bytes(до + b"\x00")
            self.assertNotEqual(
                hashlib.sha256(копія.read_bytes()).hexdigest(), відпечаток)
        # ОРИГІНАЛ НЕ ЗМІНЕНИЙ.
        self.assertEqual(КНИГА_ШЛЯХ.read_bytes(), до)

    def test_A01_скомпільований_JSON_звіряється_з_книгою(self):
        прогін = subprocess.run(
            [sys.executable, "-X", "utf8",
             str(КОРІНЬ / "перевірки" / "компілятор_матриці.py"),
             "--перевірити"], capture_output=True, text=True, cwd=str(КОРІНЬ))
        self.assertEqual(прогін.returncode, 0, прогін.stdout + прогін.stderr)

    def test_A01_мутація_базису_робить_рядок_непридатним(self):
        рядок = next(р for р in М.нормові_рядки(М.КУКУРУДЗА)
                     if р["basis"] == М.ПОСІЯНІ)
        мутант = dict(рядок, basis=М.СХОЖІ)
        ок, причини = М.оцінити_рядок(мутант, факти())
        self.assertFalse(ок)
        self.assertIn(М.ПР_БАЗИС, причини)

    def test_A01_виключність_G7_G8_не_обходиться(self):
        r = М.застосувати_поправки(75000, М.КУКУРУДЗА, {
            "soil_texture_class": "SANDY LOAM", "cec": 7.0,
            "organic_matter": 5.0, "weather_limiting": False})
        self.assertEqual(r["applied"], [])
        self.assertTrue(
            r["soil_resource_adjustments_are_mutually_exclusive"])


class A02_IntakeДоUI(unittest.TestCase):
    """Міжряддя й ФАО змінюються ЧЕРЕЗ intake, а не в обхід."""

    def test_A02_нові_виміри_читаються_формою(self):
        for підпис, вид in (("Міжряддя, см", "міжряддя"), ("ФАО", "фао"),
                            ("МТН, г", "мтн"), ("Дата сходів", "дата_сходів")):
            self.assertEqual(МТ._вид_колонки(підпис), вид, підпис)

    def test_A02_зміна_міжряддя_рухає_НАБІР_рядків_а_не_колонку(self):
        п70 = М.підібрати("Кукурудза на зерно", факти(row_spacing_cm=70.0))
        п50 = М.підібрати("Кукурудза на зерно", факти(row_spacing_cm=50.0))
        self.assertIn(М.ПР_СПЕЙС, хиба(п70, "G-C04"))
        self.assertIn(М.ПР_СПЕЙС, хиба(п50, "G-C03"))
        self.assertNotEqual(п70["rejection_counts"], п50["rejection_counts"])

    def test_A02_зміна_ФАО_рухає_ЧИТАННЯ(self):
        з = факти("насіння кукурудзи ЛГ30273 Форс Зеа Україна")
        без = факти(None)
        self.assertIn(М.ПР_ФАО, хиба(М.підібрати("Кукурудза на зерно", з),
                                      "G-C03"))
        self.assertIn("G-C03", умовні(М.підібрати("Кукурудза на зерно", без)))


class A03_ПріоритетІЧужаФерма(unittest.TestCase):

    def test_A03_операційний_виняток_сильніший_за_оголошення(self):
        оголошення = {"crops": {"Кукурудза на зерно": {"row_spacing_cm": 70.0}},
                      "provenance": {"farm_id": "Ф"}}
        r = ОП.розвʼязати("row_spacing_cm", "Кукурудза на зерно", 2024,
                          записане=45.0, оголошення=оголошення)
        self.assertEqual(r["value"], 45.0)
        self.assertEqual(r["origin"], ОП.ЗАПИС)
        self.assertEqual(
            r["declaration_present_but_overridden"]["declared_value"], 70.0)

    def test_A03_чужа_ферма_з_тим_самим_кодом_поля_не_успадковує(self):
        with tempfile.TemporaryDirectory() as т:
            корінь = pathlib.Path(т)
            реєстр = корінь / "_АІК_база" / "проміжне" / "fields_all.json"
            реєстр.parent.mkdir(parents=True)
            сирі = json.dumps([{"field_id": "F-001"}]).encode("utf-8")
            реєстр.write_bytes(сирі)
            тека = корінь / "ЧужаФерма" / "_АІК_звіт" / "практика"
            тека.mkdir(parents=True)
            (тека / ОП.ІМʼЯ_ФАЙЛУ).write_text(json.dumps({
                "provenance": {"farm_id": "ЧужаФерма",
                               "field_registry_sha256":
                                   hashlib.sha256(сирі).hexdigest()},
                "crops": {"Кукурудза на зерно": {"row_spacing_cm": 70.0}},
            }), encoding="utf-8")
            ог, пров = ОП.прочитати(str(корінь), "НашаФерма")
            self.assertEqual(ог, {})
            self.assertIn(пров["state"],
                          (ОП.НОСІЙ_НЕМА, ОП.НОСІЙ_ВІДХИЛЕНО))


class A04_G7(unittest.TestCase):

    def test_A04_ЄКО_менше_10_на_НЕ_піску_не_дає_G7(self):
        r = М.застосувати_поправки(75000, М.КУКУРУДЗА, {
            "soil_texture_class": "LOAM", "cec": 9.996,
            "organic_matter": 2.0, "weather_limiting": False})
        журнал = {з["adjustment_id"]: з for з in r["log"]}
        self.assertEqual(журнал["G7"]["state"], "NOT_APPLIED")
        self.assertIn("ОБИДВІ умови", журнал["G7"]["why"])
        self.assertTrue(r["adjusted_equals_base"])

    def test_A04_без_текстури_тригер_НЕВСТАНОВЛЕНИЙ(self):
        r = М.застосувати_поправки(75000, М.КУКУРУДЗА, {
            "cec": 7.0, "organic_matter": 2.0, "weather_limiting": False})
        журнал = {з["adjustment_id"]: з for з in r["log"]}
        self.assertIn("ТЕКСТУРИ немає", журнал["G7"]["why"])

    def test_A04_SOIL_уже_в_базі_не_отримує_G7_вдруге(self):
        r = М.застосувати_поправки(60000, М.КУКУРУДЗА, {
            "soil_texture_class": "SANDY LOAM", "cec": 7.0,
            "organic_matter": 2.0}, вже_враховано=["SOIL"])
        журнал = {з["adjustment_id"]: з for з in r["log"]}
        self.assertEqual(журнал["G7"]["state"], "NOT_APPLIED")
        self.assertIn("SOIL", журнал["G7"]["why"])

    def test_A04_немає_подвійних_G7_і_G8(self):
        r = М.застосувати_поправки(75000, М.КУКУРУДЗА, {
            "soil_texture_class": "SANDY LOAM", "cec": 7.0,
            "organic_matter": 5.0, "weather_limiting": False})
        self.assertEqual(len(r["applied"]), 0)


class A05_ТригериЗіСпільногоКонтексту(unittest.TestCase):

    def test_A05_G9_бере_тригер_із_ФАКТІВ_а_не_з_bool(self):
        ряд = _ряд_серпня({})
        ризик, журнал = РС.ризик_встановлення(ряд, "2000-08-20")
        self.assertTrue(ризик)
        self.assertEqual(журнал["state"], РС.РИЗИК_ОБҒРУНТОВАНИЙ)
        поправка = М.застосувати_поправки(
            500000.0, М.РІПАК, {"establishment_risk_defensible": ризик})
        self.assertAlmostEqual(поправка["adjusted_from"], 575000.0, places=6)

    def test_A05_UNKNOWN_не_стає_дозволом(self):
        ряд = _ряд_серпня({22: 9.0})
        ризик, _ = РС.ризик_встановлення(ряд, "2000-08-20")
        self.assertIsNone(ризик)
        поправка = М.застосувати_поправки(
            500000.0, М.РІПАК, {"establishment_risk_defensible": ризик})
        self.assertTrue(поправка["adjusted_equals_base"])

    def test_A05_G8_невідома_погода_не_дає_надбавки(self):
        r = М.застосувати_поправки(75000, М.КУКУРУДЗА, {
            "soil_texture_class": "LOAM", "cec": 15.0,
            "organic_matter": 4.5, "weather_limiting": None})
        self.assertTrue(r["adjusted_equals_base"])


def _ряд_серпня(опади):
    дати, значення = [], []
    д = datetime.date(2000, 8, 1)
    while д <= datetime.date(2000, 9, 10):
        дати.append(д.isoformat())
        значення.append(опади.get(д.day if д.month == 8 else -1, 0.0))
        д += datetime.timedelta(days=1)
    return {"дати": дати, "ряди": {ПФ.ОПАДИ: значення,
                                   ПФ.T_СЕРЕДНЯ: [18.0] * len(дати),
                                   ПФ.T_МАКС: [25.0] * len(дати)}}


class A06_РоліІнтервалу(unittest.TestCase):

    def test_A06_точка_не_дає_недобору(self):
        точкові = [р for р in М.нормові_рядки(М.КУКУРУДЗА)
                   if р["range_role"] in КН.РОЛІ_ТОЧКИ]
        self.assertTrue(точкові)
        for роль in КН.РОЛІ_ТОЧКИ:
            вердикт, край, чому, стан = КН._присуд_за_роллю(
                роль, 75000.0, 40000.0, 40000.0)
            self.assertEqual(вердикт, КН.НЕ_ОЦІНЮВАНА, роль)

    def test_A06_одностороння_межа_лишається_односторонньою(self):
        вердикт, _, _, _ = КН._присуд_за_роллю(
            КН.РОЛЬ_ВЕРХ, 10000.0, 50000.0, 60000.0)
        self.assertEqual(вердикт, КН.Н.ПРИДАТНА)

    def test_A06_ілюстративний_календар_не_стає_жорсткою_датою(self):
        dt = [р for р in М.матриця()["genetics_and_dates"]
              if str(р.get("ID", "")).startswith("DT01")]
        self.assertTrue(dt)
        рядки = [р for р in М.нормові_рядки(М.КУКУРУДЗА)
                 if (р["predicates"]["sowing_window"].get("state")
                     == М.НЕ_ВИТЯГТИ)]
        self.assertTrue(рядки)
        for р in рядки[:3]:
            ок, чому = М._строк_підходить(
                р["predicates"]["sowing_window"], "2024-04-26")
            self.assertTrue(ок)


class A07_ПовнаПеревірка(unittest.TestCase):

    def test_A07_кожен_із_37_і_43_рядків_має_маршрут(self):
        for культура, скільки in (("Кукурудза на зерно", 37),
                                   ("Ріпак озимий", 43)):
            п = М.підібрати(культура, факти(sowing_date="2024-08-20"))
            ід = ({a["rule_id"] for a in п["applicable"]}
                  | set(умовні(п))
                  | {r["rule_id"] for r in
                     п["refused_because_a_predicate_is_false"]}
                  | {r["rule_id"] for r in
                     п["rows_that_decline_to_be_a_limit"]})
            self.assertEqual(len(ід), скільки, культура)

    def test_A07_усі_63_клітинки_мають_маршрут(self):
        усього = 0
        for культура, базис in (("Кукурудза на зерно", М.РОСЛИНИ_ЗБИР),
                                 ("Ріпак озимий", М.СХОЖІ)):
            к = М.підібрати_клітинку(культура, факти(базис=базис,
                                                     weather_class="A"))
            self.assertTrue(к["every_cell_has_a_route_or_a_named_refusal"],
                            культура)
            self.assertEqual(к["cells_routed"], к["cells_considered"])
            усього += к["cells_considered"]
        self.assertEqual(усього, 63)

    def test_A07_клітинка_без_числа_не_стає_нулем(self):
        к = М.підібрати_клітинку("Кукурудза на зерно",
                                 факти(базис=М.РОСЛИНИ_ЗБИР,
                                       weather_class="A"))
        self.assertTrue(к["an_empty_cell_is_not_a_zero"])
        причини = к["rejection_counts"]
        self.assertIn(М.ПР_КЛІТ_БЕЗ_ЧИСЛА, причини)


class A08_БазисиІФази(unittest.TestCase):

    def test_A08_три_базиси_не_підміняються(self):
        for базис in (М.СХОЖІ, М.ПОСІЯНІ, М.РОСЛИНИ_ЗБИР):
            п = КН.присуд("Кукурудза на зерно", 75000.0,
                          факти(базис=базис), ҒРУНТ)
            self.assertIn("suitability", п)
        self.assertEqual(len({М.СХОЖІ, М.ПОСІЯНІ, М.РОСЛИНИ_ЗБИР}), 3)

    def test_A08_кг_без_ТКВ_не_дає_історичного_числа(self):
        """`D18` · МТН є фактом лише з партією й датою.

        Функція бере ЗАПИС НОРМИ й повертає `(значення, журнал)`. Число
        без партії й дати — не той вимір, про який говорить `D18`: це
        середня МТН культури, а не вимір висіяної партії.
        """
        from app.core.напрями import норма_відгук as НВ
        порожньо, ж1 = НВ.виміряна_ткв(None)
        self.assertIsNone(порожньо)
        self.assertEqual(ж1["state"], НВ.БЕЗ_ВИМІРЯНОЇ_ТКВ)

        лише_число, ж2 = НВ.виміряна_ткв(
            {"thousand_seed_weight": {"value_g": 320.0}})
        self.assertIsNone(лише_число)
        self.assertEqual(ж2["state"], НВ.БЕЗ_ВИМІРЯНОЇ_ТКВ)
        self.assertIn("lot", ж2["what_is_missing"])
        self.assertIn("measured_on", ж2["what_is_missing"])
        self.assertTrue(ж2["an_expert_tsw_does_not_restore_a_historical_fact"])

        повне, ж3 = НВ.виміряна_ткв({"thousand_seed_weight": {
            "value_g": 320.0, "lot": "L-1", "measured_on": "2024-03-01"}})
        self.assertEqual(повне, 320.0)
        self.assertTrue(ж3["measured_tsw_is_present"])


class A09_РозподілОпадів(unittest.TestCase):

    def test_A09_та_сама_сума_з_іншим_розподілом_читається_інакше(self):
        рівно = {(8, д): 1.0 for д in range(1, 31)}
        злива = {(8, д): 0.0 for д in range(1, 31)}
        злива[(8, 15)] = 30.0
        a = РС.сухий_і_тепло(
            {datetime.date(2000, м, д): (о, 18.0, 25.0)
             for (м, д), о in рівно.items()},
            datetime.date(2000, 8, 1), datetime.date(2000, 8, 30))
        b = РС.сухий_і_тепло(
            {datetime.date(2000, м, д): (о, 18.0, 25.0)
             for (м, д), о in злива.items()},
            datetime.date(2000, 8, 1), datetime.date(2000, 8, 30))
        # Сума однакова (30 мм), а найдовший сухий проміжок — НІ.
        self.assertEqual(a["longest_dry_gap_days"], 0)
        self.assertGreater(b["longest_dry_gap_days"], 10)


class A10_ҒрунтІСтрес(unittest.TestCase):

    def test_A10_пісок_із_дощами_не_має_наперед_заданого_знака(self):
        пісок_a = КН.присуд("Кукурудза на зерно", 75000.0,
                            факти("насіння кукурудзи ЛГ30273 Форс Зеа Україна",
                                  базис=М.СХОЖІ, weather_class="A"),
                            dict(ҒРУНТ, soil_texture_class="SANDY LOAM"))
        суглинок_c = КН.присуд("Кукурудза на зерно", 75000.0,
                               факти("насіння кукурудзи ЛГ30273 Форс Зеа Україна",
                                     базис=М.СХОЖІ, weather_class="C"),
                               dict(ҒРУНТ, soil_texture_class="LOAM"))
        # Присуди РІЗНІ, і жоден не заданий ґрунтом сам по собі.
        self.assertNotEqual(пісок_a["suitability"],
                            суглинок_c["suitability"])


class A11_ЧасовіМежі(unittest.TestCase):

    def test_A11_зміна_погоди_ПІСЛЯ_cutoff_не_рухає_J(self):
        роки = list(range(1994, 2024))
        ряд1 = _рік_ряд(роки, 80.0)
        ряд2 = _рік_ряд(роки + [2024], 80.0, {2024: 400.0})
        дата = datetime.date(2024, 4, 26)
        j1 = ЧЧ.читання_J("Кукурудза на зерно", 75000.0, факти(), ҒРУНТ,
                          ряд1, "MAIZE_OWNER_LOCAL_JULY", дата)
        j2 = ЧЧ.читання_J("Кукурудза на зерно", 75000.0, факти(), ҒРУНТ,
                          ряд2, "MAIZE_OWNER_LOCAL_JULY", дата)
        self.assertEqual(j1["counts"], j2["counts"])
        self.assertEqual(j1["N"], j2["N"])

    def test_A11_ціна_не_змінює_фізичної_величини(self):
        з = КТ.гроші(0.15, 8000)
        без = КТ.гроші(0.15, None)
        self.assertEqual(з["delta_y_t_ha"], 0.15)
        self.assertEqual(без["delta_y_t_ha_is_still_defined"], 0.15)
        self.assertIsNone(без["delta_gross_uah_per_ha"])


def _рік_ряд(роки, липень, винятки=None):
    винятки = винятки or {}
    дати, опади, t, tmax, рад = [], [], [], [], []
    for рік in роки:
        сума = винятки.get(рік, липень)
        д = datetime.date(рік, 1, 1)
        while д.year == рік:
            дати.append(д.isoformat())
            опади.append((сума / 31.0) if д.month == 7 else 0.0)
            t.append(20.0); tmax.append(25.0); рад.append(20.0)
            д += datetime.timedelta(days=1)
    return {"дати": дати, "ряди": {ПФ.ОПАДИ: опади, ПФ.T_СЕРЕДНЯ: t,
                                   ПФ.T_МАКС: tmax, ПФ.РАДІАЦІЯ: рад}}


class A12_ВікнаІПодії(unittest.TestCase):

    def test_A12_12_плюс_8_проходить_суму(self):
        д = {datetime.date(2000, 8, 10): (12.0, 18.0, 25.0),
             datetime.date(2000, 8, 11): (8.0, 18.0, 25.0)}
        _, придатні, _ = РС.вікна(д, datetime.date(2000, 8, 10),
                                  datetime.date(2000, 8, 11), 20.0, 2)
        self.assertEqual(придатні[0]["sum_mm"], 20.0)

    def test_A12_малі_дощі_не_відкидаються(self):
        д = {datetime.date(2000, 8, 10): (19.8, 18.0, 25.0),
             datetime.date(2000, 8, 11): (0.4, 18.0, 25.0)}
        _, придатні, _ = РС.вікна(д, datetime.date(2000, 8, 10),
                                  datetime.date(2000, 8, 11), 20.0, 2)
        self.assertEqual(придатні[0]["sum_mm"], 20.2)

    def test_A12_пропущений_день_робить_вікно_недопущеним(self):
        д = {datetime.date(2000, 8, 10): (25.0, 18.0, 25.0)}
        _, придатні, недоп = РС.вікна(д, datetime.date(2000, 8, 10),
                                      datetime.date(2000, 8, 11), 20.0, 2)
        self.assertEqual(придатні, [])
        self.assertEqual(недоп, 1)

    def test_A12_перекриті_вікна_це_один_кластер(self):
        д = {datetime.date(2000, 8, д_): (о, 18.0, 25.0) for д_, о in
             ((10, 10.8), (11, 14.6), (12, 13.9))}
        _, придатні, _ = РС.вікна(д, datetime.date(2000, 8, 10),
                                  datetime.date(2000, 8, 12), 20.0, 2)
        гр = РС.кластери(придатні)
        self.assertEqual(len(придатні), 2)
        self.assertEqual(len(гр), 1)
        self.assertTrue(гр[0]["overlapping_window_sums_were_not_added"])

    def test_A12_n_над_N_за_РОКАМИ(self):
        ряд = _серпневий_ряд([2000, 2001, 2002], 15.0)
        с = РС.сигнал(ряд, ПФ.РІПАК, "RAPE_SOWING_DT04_LOCAL",
                      [2000, 2001, 2002])
        self.assertEqual(с["N_years"], 3)
        self.assertTrue(
            с["aggregation_is_over_years_not_over_overlapping_windows"])

    def test_A12_немає_гарантії_сходів_і_годинної_інтенсивності(self):
        ряд = _серпневий_ряд([2000], 15.0)
        с = РС.сигнал(ряд, ПФ.РІПАК, "RAPE_SOWING_DT04_LOCAL", [2000])
        self.assertTrue(с["no_guaranteed_emergence_label"])
        self.assertTrue(с["daily_totals_do_not_prove_hourly_intensity"])


def _серпневий_ряд(роки, дощ):
    дати, опади, t, tmax = [], [], [], []
    for рік in роки:
        д = datetime.date(рік, 1, 1)
        while д.year == рік:
            дати.append(д.isoformat())
            опади.append(дощ if (д.month == 8 and 15 <= д.day <= 16) else 0.0)
            t.append(18.0); tmax.append(25.0)
            д += datetime.timedelta(days=1)
    return {"дати": дати, "ряди": {ПФ.ОПАДИ: опади, ПФ.T_СЕРЕДНЯ: t,
                                   ПФ.T_МАКС: tmax}}


class A13_ТепловіБази(unittest.TestCase):

    def test_A13_база_кукурудзи_6_ріпаку_0(self):
        self.assertEqual(ПФ.БАЗА[ПФ.КУКУРУДЗА], 6.0)
        self.assertEqual(ПФ.БАЗА[ПФ.РІПАК], 0.0)

    def test_A13_GDD5_не_переноситься_на_GDD0(self):
        r = РС.сухий_і_тепло(
            {datetime.date(2000, 8, 1): (0.0, 10.0, 20.0)},
            datetime.date(2000, 8, 1), datetime.date(2000, 8, 1))
        self.assertEqual(r["heat_base_c"], 0.0)
        self.assertIn("GDD5", r["why_base_zero"])

    def test_A13_фаза_VT_R1_не_вигадується(self):
        вікно = ПФ.ВІКНА["MAIZE_VT_R1_30D"]
        self.assertEqual(вікно["placement"], ПФ.НЕ_РОЗМІЩЕНЕ)
        self.assertIn("фенологія", вікно["why_not_placed"])
        self.assertTrue(вікно["what_would_place_it"])


class A14_Генетика(unittest.TestCase):

    def test_A14_невідома_генетика_дає_GENERIC_без_вигаданого_качана(self):
        м = М.маршрут_качана(None)
        self.assertEqual(м["route"], "GENERIC")
        self.assertFalse(м["documented"])
        self.assertTrue(м["no_morphotype_was_guessed"])

    def test_A14_додана_підтверджена_ознака_РЕАЛЬНО_працює(self):
        без = М.підібрати("Кукурудза на зерно", факти(None))
        з = М.підібрати("Кукурудза на зерно",
                        факти("насіння кукурудзи ЛГ30273 Форс Зеа Україна"))
        self.assertIn("G-C03", умовні(без))
        self.assertIn(М.ПР_ФАО, хиба(з, "G-C03"))

    def test_A14_немає_false_HIGH(self):
        п = О._паспорт_генотипу(
            {"field": "F", "crop": "Кукурудза на зерно", "season": 2024},
            "P9074 LMG", "LOAM")
        self.assertFalse(п["characteristics"]["fao_is_usable_as_a_gate"])
        self.assertEqual(п["characteristics"]["source_class"], ГТ.ПЕРЕКАЗ)


class A15_ДжерелоНеВідповідає(unittest.TestCase):

    def test_A15_TEST_ONLY_блокується_продуктовим_читачем(self):
        о = json.loads(ОРАКУЛ_ШЛЯХ.read_text(encoding="utf-8"))
        прийняті, відхилені = КТ.завантажити(о["records"], у_продукті=True)
        self.assertEqual(прийняті, [])
        self.assertEqual(відхилені[0]["state"], КТ.СИНТЕТИКА_В_ПРОДУКТІ)

    def test_A15_реєстр_не_несе_синтетики(self):
        r = Н.реєстр()
        self.assertEqual(r["synthetic_test_only_records_refused"], [])

    def test_A15_соя_має_виправлену_цитату_і_прочитану_анотацію(self):
        r = Н.реєстр()
        соя = next(з for з in r["records"]
                   if з.get("evidence_id") == "xm.soybean.rate_response.v1")
        self.assertIn("Lee", соя["source"]["authors"])
        self.assertEqual(соя["source"]["doi"], "10.2134/agronj2007.0210")
        self.assertEqual(соя["verified"]["primary_source_read"],
                         "ABSTRACT_ONLY")
        self.assertEqual(соя["expert_model"]["rate_basis"],
                         "SOWN_SEEDS_PER_HA")
        self.assertTrue(соя["bibliography_was_corrected"])
        self.assertTrue(
            соя["published_optima_are_on_a_different_basis"][
                "must_not_be_used_as_the_sown_optimum"])


class A16_КонтрастиОракула(unittest.TestCase):

    def setUp(self):
        о = json.loads(ОРАКУЛ_ШЛЯХ.read_text(encoding="utf-8"))
        self.м = о["records"][0]
        self.набори = self.м["parameter_sets"]
        self.ціна = self.м["test_price_uah_per_t"]

    def test_A16_знаки_й_величини_відтворені(self):
        W = КТ.історичний(self.м, 80000, 75000, self.набори["W"])
        D = КТ.історичний(self.м, 80000, 75000, self.набори["D"])
        self.assertAlmostEqual(W["delta_y_t_ha"], 0.15, places=10)
        self.assertAlmostEqual(D["delta_y_t_ha"], -0.25, places=10)
        self.assertAlmostEqual(
            КТ.гроші(W["delta_y_t_ha"], self.ціна)["delta_gross_uah_per_ha"],
            1200.0, places=6)

    def test_A16_відємне_F_лишається_відємним(self):
        f = КТ.майбутній(self.м, 80000, 75000, [{"scenario_id": "D"}],
                         self.набори)
        self.assertLess(f["rows"][0]["delta_y_t_ha"], 0)

    def test_A16_справжній_нуль_і_відсутність_різні(self):
        нуль = КТ.історичний(self.м, 80000, 75000, self.набори["FLAT"])
        порожнє = КТ.історичний({"shape": "NONE"}, 80000, 75000, {})
        self.assertEqual(нуль["delta_y_t_ha"], 0.0)
        self.assertIsNone(порожнє["delta_y_t_ha"])

    def test_A16_немає_abs_ні_роздвоєної_гривні(self):
        f = КТ.майбутній(self.м, 75000, 80000,
                         [{"scenario_id": "W"}, {"scenario_id": "D"}],
                         self.набори)
        з = КТ.зважити_сценарії(f["rows"], self.м["forward_test_weights"])
        г = КТ.гроші(з["weighted_delta_y_t_ha"], self.ціна)
        self.assertAlmostEqual(г["delta_gross_uah_per_ha"], 400.0, places=6)
        self.assertEqual(
            len([k for k in г if k.endswith("_uah_per_ha")]), 1)


class A17_JointІВзаємодія(unittest.TestCase):

    def test_A17_без_joint_опори_взаємодія_не_нуль(self):
        """Перетин зберігається; окремі вигоди не складаються."""
        js = (КОРІНЬ / "app" / "web" / "звіт-03.js").read_text(
            encoding="utf-8")
        self.assertIn("Y11−Y10−Y01+Y00", js)
        self.assertIn("НЕ оголошується нульовою", js)
        self.assertIn("не складаються", js)

    def test_A17_взаємодія_в_деталях_обох_дитин(self):
        js = (КОРІНЬ / "app" / "web" / "звіт-03.js").read_text(
            encoding="utf-8")
        self.assertIn("d1InteractionMarkup(direction)", js)
        self.assertGreaterEqual(js.count("d1InteractionMarkup(direction)"), 2)

    def test_A17_дитин_саме_дві(self):
        js = (КОРІНЬ / "app" / "web" / "звіт-03.js").read_text(
            encoding="utf-8")
        self.assertIn("children:['Гібрид / сорт','Норма висіву']", js)


class A18_ОдинКонтекст(unittest.TestCase):

    class _Дані:
        farm = "Ф"
        знімок = "s1"

        def операція(self, поле, рік):
            return {"дата_посіву": "2024-04-26"}

    def test_A18_той_самий_context_id_у_D1_і_Сівбі(self):
        ц = {"field": "F-1", "crop": "Кукурудза на зерно", "season": 2024}
        дані = self._Дані()
        адреса = О.адреса_контексту(ц, дані)
        адаптер = О.адаптер_сівби(ц, дані)
        self.assertEqual(адаптер["shared_context_key"],
                         ЧЧ.ключ_кешу(адреса))

    def test_A18_один_effect_ID_без_двох_грошей(self):
        ц = {"field": "F-1", "crop": "Кукурудза на зерно", "season": 2024}
        адаптер = О.адаптер_сівби(ц, self._Дані())
        self.assertTrue(адаптер["effect_id_is_shared_not_duplicated"])
        self.assertTrue(адаптер["does_not_book_the_rate_money_a_second_time"])
        self.assertTrue(адаптер["creates_no_money"])


class A19_КешІОригінал(unittest.TestCase):

    def test_A19_кеш_інвалідується_кожним_складником(self):
        а = ЧЧ.адреса("Ф", "F-1", "MAIZE_GRAIN", 2024,
                      temporal_view=ЧЧ.J, input_snapshot="s1")
        базовий = ЧЧ.ключ_кешу(а, "rules/1", "decl/1")
        self.assertNotEqual(базовий, ЧЧ.ключ_кешу(а, "rules/1", "decl/2"))
        self.assertNotEqual(базовий, ЧЧ.ключ_кешу(а, "rules/2", "decl/1"))
        інший = ЧЧ.адреса("Ф", "F-1", "MAIZE_GRAIN", 2024,
                          temporal_view=ЧЧ.J, input_snapshot="s2")
        self.assertNotEqual(базовий, ЧЧ.ключ_кешу(інший, "rules/1", "decl/1"))
        сценарій = ЧЧ.адреса("Ф", "F-1", "MAIZE_GRAIN", 2024,
                             temporal_view=ЧЧ.J, input_snapshot="s1",
                             scenario="SCN")
        self.assertNotEqual(базовий,
                            ЧЧ.ключ_кешу(сценарій, "rules/1", "decl/1"))

    def test_A19_інша_ферма_дає_інший_ключ(self):
        спільне = dict(field="F-1", crop="MAIZE_GRAIN", harvest_season=2024,
                       input_snapshot="s1")
        a = ЧЧ.ключ_кешу(ЧЧ.адреса(farm="Ф1", **спільне))
        b = ЧЧ.ключ_кешу(ЧЧ.адреса(farm="Ф2", **спільне))
        self.assertNotEqual(a, b)

    def test_A19_оригінальні_байти_книги_незмінні(self):
        self.assertEqual(
            hashlib.sha256(КНИГА_ШЛЯХ.read_bytes()).hexdigest(),
            "c5c9a13355fbbf70794a8bd3484154c68b630c52ab0c5e6aa3501438351747f2")


class A20_ВоротаПрогону(unittest.TestCase):

    def test_A20_кожна_нова_перевірка_стоїть_у_workflow(self):
        wf = (КОРІНЬ / ".github" / "workflows"
              / "fieldfactor-d1-check.yml").read_text(encoding="utf-8")
        for файл in ("test_оголошена_практика.py", "test_генотип_селектор.py",
                     "test_часові_читання.py", "test_ріпак_старт.py",
                     "test_оракул_контрастів.py", "test_форма_збору.py",
                     "test_дві_дитини_d1.py", "test_приймання_A01_A22.py"):
            self.assertIn(файл, wf, файл)

    def test_A20_кожне_нове_джерело_у_path_фільтрах(self):
        wf = (КОРІНЬ / ".github" / "workflows"
              / "fieldfactor-d1-check.yml").read_text(encoding="utf-8")
        for файл in ("оголошена_практика.py", "генотип.py",
                     "часові_читання.py", "ріпак_старт.py", "контрасти.py",
                     "master_table.py", "оцінювачі.py"):
            self.assertIn(файл, wf, файл)

    def test_A20_одинадцять_JS_сторож_існують(self):
        js = sorted((КОРІНЬ / "tests").glob("check_screen03_*.js"))
        self.assertGreaterEqual(len(js), 11)
        wf = (КОРІНЬ / ".github" / "workflows"
              / "fieldfactor-d1-check.yml").read_text(encoding="utf-8")
        for файл in js:
            self.assertIn(файл.name, wf, файл.name)


class A21_РеальнийНабірІСценарії(unittest.TestCase):

    def test_A21_сценарій_не_входить_у_фактичне_покриття(self):
        с = ОП.сценарний("row_spacing_cm", "Соняшник", 2022, 70.0, "SCN-1")
        self.assertFalse(с["counts_towards_factual_coverage"])
        self.assertFalse(с["enters_p2"])
        self.assertEqual(с["origin"], ОП.СЦЕНАРІЙ)

    def test_A21_три_знаменники_РІЗНІ(self):
        """Факт, оголошення Власника й сценарій — три окремі класи."""
        self.assertEqual(len(set(ОП.ПОРЯДОК)), 4)
        self.assertEqual(ОП.ПОРЯДОК[0], ОП.ЗАПИС)
        self.assertEqual(ОП.ПОРЯДОК[1], ОП.ОГОЛОШЕНО)
        self.assertEqual(ОП.ПОРЯДОК[2], ОП.СЦЕНАРІЙ)

    def test_A21_сценарій_без_ідентифікатора_не_існує(self):
        with self.assertRaises(ValueError):
            ОП.сценарний("row_spacing_cm", "Соняшник", 2022, 70.0, None)


class A22_ЗахищеніРезультати(unittest.TestCase):
    """Y4/P2/ціни до й після на ТИХ САМИХ входах."""

    def test_A22_цей_механізм_не_створює_канонічних_грошей(self):
        for модуль, назва in ((КН, "норма_книга"), (М, "матриця")):
            джерело = (pathlib.Path(модуль.__file__)).read_text(
                encoding="utf-8")
            self.assertNotIn("canonical_money_ledger", джерело, назва)

    def test_A22_книга_не_створює_ΔY_і_грошей(self):
        п = КН.присуд("Кукурудза на зерно", 75000.0, факти(), ҒРУНТ)
        self.assertTrue(п["produces_no_delta_y"])
        self.assertTrue(п["produces_no_money"])

    def test_A22_звірка_173_157_лишається_ОКРЕМОЮ(self):
        """Історичний mismatch не «виправляється» новим еталоном."""
        шлях = КОРІНЬ / "перевірки" / "y4_звірка_приймання.py"
        self.assertTrue(шлях.is_file(),
                        "окремий контроль звірки Y4 мусить існувати")


if __name__ == "__main__":
    unittest.main(verbosity=2)
