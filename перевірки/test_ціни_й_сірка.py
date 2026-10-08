# -*- coding: utf-8 -*-
"""Сторожі авторитету цін і родоводу методу сірки."""
import importlib.util
import json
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
from app.core.напрями import ціни as Ц  # noqa: E402


def _модуль(імʼя):
    шлях = КОРІНЬ / "перевірки" / (імʼя + ".py")
    spec = importlib.util.spec_from_file_location("ff_" + імʼя, шлях)
    м = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(м)
    return м


# ── ПДВ · СТАВКА НА КУЛЬТУРУ ─────────────────────────────────────────────

class СтавкаПДВ(unittest.TestCase):

    def test_пільгові_культури_мають_14(self):
        for культура, код in (("Пшениця озима", "1001"),
                              ("Кукурудза на зерно", "1005"),
                              ("Соя", "1201"), ("Ріпак озимий", "1205"),
                              ("Соняшник", "1206 00")):
            с = Ц.ставка_пдв(культура)
            self.assertEqual(с["rate"], 0.14, культура)
            self.assertEqual(с["ukt_zed"], код, культура)
            self.assertTrue(с["requires_verification"], культура)

    def test_поза_пільговим_переліком_загальна_ставка(self):
        for культура in ("Жито озиме", "Горох", "Гречка"):
            с = Ц.ставка_пдв(культура)
            self.assertEqual(с["rate"], 0.20, культура)

    def test_невідома_культура_не_отримує_глобальних_20(self):
        с = Ц.ставка_пдв("Кукурудза цукрова")
        self.assertIsNone(с["rate"])
        self.assertEqual(с["state"], "VAT_RATE_NOT_DECLARED_FOR_THIS_CROP")

    def test_ставка_не_глобальна(self):
        к = Ц.специфікація()
        self.assertTrue(к["vat_rate_is_per_crop_not_global"])
        self.assertFalse(к["global_20_percent_applied_blindly"])


# ── РОБОЧА ЦІНА БЕЗ ПДВ ─────────────────────────────────────────────────

class РобочаБезПДВ(unittest.TestCase):

    def test_джерело_каже_без_пдв_перерахунку_немає(self):
        р = Ц.робоча_без_пдв(7500, Ц.БЕЗ_ПДВ, "Пшениця озима")
        self.assertEqual(р["working_price_uah_t"], 7500.0)
        self.assertEqual(р["basis"], "SOURCE_PRICE_IS_ALREADY_EX_VAT")
        self.assertIsNone(р["assumption"])

    def test_джерело_каже_з_пдв_ділимо_за_ставкою_культури(self):
        р = Ц.робоча_без_пдв(8600, Ц.З_ПДВ, "Пшениця озима")
        self.assertEqual(р["working_price_uah_t"], 7543.86)
        self.assertEqual(р["basis"], "DERIVED_FROM_VAT_INCLUSIVE_QUOTE")
        self.assertTrue(р["assumption"]["declared"])
        self.assertEqual(р["assumption"]["rate"], 0.14)
        self.assertEqual(р["assumption"]["ukt_zed"], "1001")
        self.assertFalse(р["assumption"]["is_a_source_fact"])
        self.assertIn("8600.00 / (1 + 0.14)", р["derivation"])

    def test_соняшник_з_пдв_за_своїм_кодом(self):
        р = Ц.робоча_без_пдв(17000, Ц.З_ПДВ, "Соняшник")
        self.assertEqual(р["working_price_uah_t"], 14912.28)
        self.assertEqual(р["assumption"]["ukt_zed"], "1206 00")

    def test_джерело_молчить_робоча_ціна_це_допущення(self):
        р = Ц.робоча_без_пдв(17279, Ц.ПДВ_НЕ_НАЗВАНО, "Соняшник")
        self.assertEqual(р["working_price_uah_t"], 17279.0)
        self.assertEqual(р["basis"],
                         "ASSUMED_EX_VAT_BECAUSE_SOURCE_IS_SILENT")
        self.assertTrue(р["assumption"]["declared"])
        self.assertFalse(р["assumption"]["is_a_source_fact"])

    def test_з_пдв_без_ставки_не_виводиться(self):
        р = Ц.робоча_без_пдв(10000, Ц.З_ПДВ, "Кукурудза цукрова")
        self.assertIsNone(р["working_price_uah_t"])
        self.assertEqual(р["basis"], "CANNOT_DERIVE_EX_VAT")
        self.assertFalse(р["assumption"]["declared"])


# ── НОСІЙ · ІСТОРІЯ Й АКТИВНИЙ ВИБІР ────────────────────────────────────

class НосійЦін(unittest.TestCase):

    def setUp(self):
        self.корінь = pathlib.Path(tempfile.mkdtemp(prefix="ff_ціни_"))
        self.farm = "ТЕСТ-ГОСП"

    def tearDown(self):
        shutil.rmtree(self.корінь, ignore_errors=True)

    def запис(self, ціна=7000, дата="2026-10-08", клас=None, джерело="тест"):
        return Ц.запис("Пшениця озима", ціна, дата, джерело, "EXW",
                       клас or Ц.ФАКТ_ГОСПОДАРСТВА,
                       трактування_пдв=Ц.БЕЗ_ПДВ, farm=self.farm)

    def test_кожен_запис_додає_ревізію(self):
        таблиця = Ц.порожній(self.farm)
        Ц.додати(таблиця, self.запис())
        таблиця, де = Ц.записати(self.корінь, self.farm, таблиця, "перший")
        self.assertEqual(де["revision"], 1)
        Ц.додати(таблиця, self.запис(ціна=7200, дата="2026-10-09"))
        таблиця, де = Ц.записати(self.корінь, self.farm, таблиця, "другий")
        self.assertEqual(де["revision"], 2)
        # Історія не стирається.
        self.assertEqual(len(таблиця["revisions"]), 2)
        self.assertEqual(len(таблиця["records"]), 2)

    def test_без_активного_вибору_ціна_не_береться(self):
        таблиця = Ц.порожній(self.farm)
        Ц.додати(таблиця, self.запис(ціна=7000, джерело="А"))
        Ц.додати(таблиця, self.запис(ціна=9000, джерело="Б"))
        рядок, стан = Ц.активний(таблиця, "Пшениця озима")
        self.assertIsNone(рядок)
        self.assertEqual(стан["state"], "NO_ACTIVE_REFERENCE_SELECTED")
        self.assertEqual(стан["candidates"], 2)

    def test_активний_вибір_визначає_рядок(self):
        таблиця = Ц.порожній(self.farm)
        Ц.додати(таблиця, self.запис(ціна=7000, джерело="А"))
        Ц.додати(таблиця, self.запис(ціна=9000, джерело="Б"))
        Ц.обрати_активну(таблиця, "Пшениця озима", Ц.ФАКТ_ГОСПОДАРСТВА,
                         "2026-10-08", "Б")
        рядок, стан = Ц.активний(таблиця, "Пшениця озима")
        self.assertEqual(стан["state"], "ACTIVE")
        self.assertEqual(рядок["price_uah_t"], 9000)

    def test_файл_чужого_господарства_не_читається(self):
        таблиця = Ц.порожній("ІНШЕ")
        Ц.додати(таблиця, self.запис())
        ш = Ц.шлях(self.корінь, self.farm)
        ш_дир = pathlib.Path(ш).parent
        ш_дир.mkdir(parents=True, exist_ok=True)
        pathlib.Path(ш).write_text(json.dumps(таблиця, ensure_ascii=False),
                                   encoding="utf-8")
        прочитане, де = Ц.прочитати(self.корінь, self.farm)
        self.assertEqual(прочитане["records"], [])
        self.assertIn("declares farm", де["rejected"])

    def test_старий_плоский_носій_не_губиться(self):
        ш = pathlib.Path(Ц.шлях(self.корінь, self.farm))
        ш.parent.mkdir(parents=True, exist_ok=True)
        ш.write_text(json.dumps(
            [{"культура": "Пшениця озима", "ціна_грн_т": 7500,
              "дата": "2026-09-20", "джерело": "старий носій",
              "ПДВ": "без ПДВ"}], ensure_ascii=False), encoding="utf-8")
        таблиця, де = Ц.прочитати(self.корінь, self.farm)
        self.assertTrue(де["legacy_flat_carrier_imported"])
        self.assertEqual(len(таблиця["records"]), 1)
        self.assertEqual(таблиця["records"][0]["source_vat_treatment"],
                         Ц.БЕЗ_ПДВ)


# ── ЗАСІВ · СПРАВЖНІ КОТИРУВАННЯ ────────────────────────────────────────

class ЗасівЦін(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.таблиця, _ = Ц.прочитати(КОРІНЬ / "робота", "Агроінвест")

    def рядки(self, клас):
        return [р for р in self.таблиця["records"]
                if р["price_class"] == клас]

    def test_ціни_господарства_імпортовані(self):
        свої = self.рядки(Ц.ФАКТ_ГОСПОДАРСТВА)
        self.assertGreaterEqual(len(свої), 8)
        культури = {р["crop"] for р in свої}
        for очікувана in ("Пшениця озима", "Кукурудза на зерно", "Соняшник",
                          "Соя", "Горох", "Гречка", "Жито озиме",
                          "Ріпак озимий"):
            self.assertIn(очікувана, культури)
        for р in свої:
            self.assertTrue(р["is_an_actual_farm_sale"])

    def test_ринкові_орієнтири_окремо_й_не_продаж(self):
        ринок = self.рядки(Ц.РИНКОВИЙ_ОРІЄНТИР)
        self.assertTrue(ринок)
        for р in ринок:
            self.assertFalse(р["is_an_actual_farm_sale"])
            self.assertTrue(р["source_url"])
            self.assertTrue(р["delivery_basis"])

    def test_дати_котирувань_не_перейменовані(self):
        ринок = self.рядки(Ц.РИНКОВИЙ_ОРІЄНТИР)
        дати = {р["quote_date"] for р in ринок}
        # GrainTrade — 7 жовтня, Kernel і Agrotender — 8 жовтня.
        self.assertIn("2026-10-07", дати)
        self.assertIn("2026-10-08", дати)
        for р in ринок:
            if "GrainTrade" in р["source"]:
                self.assertEqual(р["quote_date"], "2026-10-07", р["crop"])
            if "Kernel" in р["source"]:
                self.assertEqual(р["quote_date"], "2026-10-08", р["crop"])

    def test_котирування_kernel_з_пдв_виведене_з_допущенням(self):
        kernel = [р for р in self.рядки(Ц.РИНКОВИЙ_ОРІЄНТИР)
                  if "Kernel" in р["source"]]
        self.assertTrue(kernel)
        for р in kernel:
            self.assertEqual(р["source_vat_treatment"], Ц.З_ПДВ)
            self.assertEqual(р["ex_vat_basis"],
                             "DERIVED_FROM_VAT_INCLUSIVE_QUOTE")
            self.assertTrue(р["ex_vat_assumption"]["declared"])
            self.assertFalse(р["ex_vat_assumption"]["is_a_source_fact"])
            self.assertLess(р["working_price_ex_vat_uah_t"], р["price_uah_t"])

    def test_котирування_без_слова_про_пдв_лишається_як_є(self):
        молчать = [р for р in self.рядки(Ц.РИНКОВИЙ_ОРІЄНТИР)
                   if р["source_vat_treatment"] == Ц.ПДВ_НЕ_НАЗВАНО]
        self.assertTrue(молчать)
        for р in молчать:
            self.assertEqual(р["working_price_ex_vat_uah_t"],
                             float(р["price_uah_t"]))
            self.assertEqual(р["ex_vat_basis"],
                             "ASSUMED_EX_VAT_BECAUSE_SOURCE_IS_SILENT")

    def test_активним_для_екрана_є_ціна_господарства(self):
        for культура in ("Пшениця озима", "Соняшник", "Кукурудза на зерно"):
            рядок, стан = Ц.активний(self.таблиця, культура)
            self.assertEqual(стан["state"], "ACTIVE", культура)
            self.assertEqual(рядок["price_class"], Ц.ФАКТ_ГОСПОДАРСТВА,
                             культура)

    def test_один_авторитет_без_другої_таблиці(self):
        _, провенанс = ГР.прочитати_ціни(str(КОРІНЬ / "робота"), "Агроінвест")
        self.assertEqual(провенанс["authority"], "app/core/напрями/ціни.py")
        self.assertFalse(провенанс["competing_authority_used"])
        self.assertFalse(провенанс["old_price_book_used"])


# ── API ЦІН ─────────────────────────────────────────────────────────────

class ApiЦін(unittest.TestCase):

    def setUp(self):
        self.корінь = pathlib.Path(tempfile.mkdtemp(prefix="ff_api_ціни_"))
        for farm in ("ГОСП-1", "ГОСП-2"):
            тека = self.корінь / farm
            тека.mkdir(parents=True)
            (тека / "господарство.json").write_text(
                json.dumps({"назва": farm, "компас": True},
                           ensure_ascii=False), encoding="utf-8")
        API.скинути_кеш()

    def tearDown(self):
        shutil.rmtree(self.корінь, ignore_errors=True)
        API.скинути_кеш()

    def запит(self, farm, **зміни):
        дані = {"господарство": farm, "культура": "Пшениця озима",
                "ціна_грн_т": 7000, "дата": "2026-10-08",
                "джерело": "контракт", "базис": "EXW",
                "пдв": Ц.БЕЗ_ПДВ, "активна": True}
        дані.update(зміни)
        return API.записати_ціну(str(self.корінь), дані, farm)

    def test_запис_і_читання(self):
        о = self.запит("ГОСП-1")
        self.assertTrue(о["гаразд"])
        self.assertEqual(о["ревізія"], 1)
        прочитане = API.ціни(str(self.корінь), "ГОСП-1")
        self.assertTrue(прочитане["є"])
        self.assertEqual(len(прочитане["ціни"]), 1)
        self.assertEqual(прочитане["активні"]["Пшениця озима"]["state"],
                         "ACTIVE")

    def test_неповний_запит_відхиляється(self):
        о = self.запит("ГОСП-1", культура="")
        self.assertFalse(о["гаразд"])
        self.assertEqual(о["стан"], "INCOMPLETE_REQUEST")
        self.assertIn("культура", о["бракує"])

    def test_невідомий_клас_і_пдв_відхиляються(self):
        self.assertEqual(self.запит("ГОСП-1", клас="ВИГАДКА")["стан"],
                         "UNKNOWN_PRICE_CLASS")
        self.assertEqual(self.запит("ГОСП-1", пдв="як_завгодно")["стан"],
                         "UNKNOWN_VAT_TREATMENT")

    def test_чуже_господарство_не_приймається(self):
        о = API.записати_ціну(str(self.корінь),
                              {"господарство": "НЕМА-ТАКОГО",
                               "культура": "Пшениця озима",
                               "ціна_грн_т": 1, "дата": "2026-10-08",
                               "джерело": "х", "базис": "EXW"},
                              "НЕМА-ТАКОГО")
        self.assertFalse(о["гаразд"])
        self.assertEqual(о["стан"], "NO_SUCH_FARM")

    def test_ціни_не_перетікають_між_господарствами(self):
        self.запит("ГОСП-1", ціна_грн_т=7000)
        self.запит("ГОСП-2", ціна_грн_т=9500)
        одне = API.ціни(str(self.корінь), "ГОСП-1")
        друге = API.ціни(str(self.корінь), "ГОСП-2")
        self.assertEqual(одне["ціни"][0]["price_uah_t"], 7000)
        self.assertEqual(друге["ціни"][0]["price_uah_t"], 9500)
        self.assertEqual(одне["ціни"][0]["farm"], "ГОСП-1")
        self.assertEqual(друге["ціни"][0]["farm"], "ГОСП-2")

    def test_зміна_ціни_скидає_кеш_лише_свого_господарства(self):
        with API._ЗАМОК:
            API._КЕШ[(str(self.корінь), "ГОСП-1", "fp1")] = {"farm": "ГОСП-1"}
            API._КЕШ[(str(self.корінь), "ГОСП-2", "fp2")] = {"farm": "ГОСП-2"}
        о = self.запит("ГОСП-1", ціна_грн_т=7100)
        self.assertEqual(о["кеш_скинуто"]["scope"], "FARM")
        self.assertEqual(о["кеш_скинуто"]["entries_dropped"], 1)
        with API._ЗАМОК:
            ключі = list(API._КЕШ)
        self.assertEqual([к[1] for к in ключі], ["ГОСП-2"])


# ── РОДОВІД МЕТОДУ СІРКИ ────────────────────────────────────────────────

class РодовідСірки(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.м = _модуль("родовід_сірки")
        cls.звіт = cls.м.родовід(str(КОРІНЬ / "робота"), "Агроінвест")

    def крок(self, імʼя):
        return next(к for к in self.звіт["steps"] if к["step"].endswith(імʼя))

    def test_ланцюг_пройдено_повністю(self):
        self.assertEqual(len(self.звіт["steps"]), 6)
        кроки = [к["step"] for к in self.звіт["steps"]]
        self.assertTrue(кроки[0].startswith("1_"))
        self.assertTrue(кроки[-1].startswith("6_"))

    def test_носій_несе_метод_фосфору_і_не_несе_сірки(self):
        к = self.крок("NORMALIZED_SOIL_JSON")
        self.assertIn("P_method", к["method_keys_present"])
        self.assertFalse(к["sulfur_method_key_present"])
        self.assertGreater(к["sulfur_values_present"], 0)
        self.assertEqual(к["state"], "SULFUR_VALUE_PRESENT_METHOD_ABSENT")

    def test_експорт_csv_не_друкує_рядка_методів(self):
        к = self.крок("CSV_EXPORT_CARRIER")
        self.assertFalse(к["method_row_present"])
        self.assertTrue(к["sulfur_column"])
        self.assertEqual(len(к["phosphorus_columns"]), 2)

    def test_чужий_метод_не_скопійовано(self):
        к = self.крок("ANOTHER_LABORATORY_PROFILE_IN_THE_CODEBASE")
        self.assertFalse(к["belongs_to_agroinvest"])
        self.assertIn("56667", к["profile_method_source"])
        self.assertEqual(к["state"],
                         "PRESENT_BUT_NOT_APPLICABLE_WITHOUT_PROOF")
        self.assertFalse(self.звіт["another_farm_method_copied"])

    def test_сценарій_сірки_це_умовна_гіпотеза(self):
        к = self.крок("SCREEN_03_RESPONSE_SCENARIO")
        self.assertTrue(к["is_a_marked_hypothesis"])
        self.assertFalse(к["method_compatible"])
        self.assertFalse(к["valuation_eligible"])
        self.assertEqual(к["blocked_reason"],
                         "EXTRACTION_METHOD_COMPATIBILITY_UNKNOWN")
        # Вимір збережений.
        self.assertIsNotNone(к["measured_s_mg_kg"])
        self.assertTrue(к["measurement_preserved"])

    def test_вирок_названий_точно(self):
        self.assertEqual(self.звіт["verdict"],
                         "SULFUR_METHOD_NOT_ESTABLISHED_FOR_THIS_FARM")
        self.assertTrue(self.звіт["ingestion_repaired"])
        self.assertTrue(self.звіт["other_nutrients_unaffected"])

    def test_приймання_віддає_метод_кожного_показника(self):
        """РЕМОНТ ПЕРЕНОСУ: метод тепер читається не лише для фосфору."""
        from app.core import intake_soil, normalization as N

        проба = {"виміри": {
            "S": [{"колонка": 25, "значення": 4.75, "вид": N.ЧИСЛО,
                   "одиниця": "мг/кг", "метод": "монокальційфосфат"}],
            "Р": [{"колонка": 11, "значення": 15.6, "вид": N.ЧИСЛО,
                   "одиниця": "мг/кг", "метод": "Bray-1"}],
            "B": [{"колонка": 26, "значення": 0.5, "вид": N.ЧИСЛО,
                   "одиниця": "мг/кг", "метод": None}]}}
        усі = intake_soil.методи_проби(проба)
        self.assertEqual(усі["S"]["метод"], "монокальційфосфат")
        self.assertEqual(усі["S"]["вирок"], "чинний")
        self.assertEqual(усі["Р"]["метод"], "Bray-1")
        # Порожній метод у рядку 4 — це «не назвали», а не чужий метод.
        self.assertIsNone(усі["B"]["метод"])
        self.assertEqual(усі["B"]["вирок"], "немає")

    def test_інші_елементи_рахуються_далі(self):
        from app.core.напрями import кількісно as КВ

        res = КВ.живлення_кількісно(
            {"P_Bray_норм": 15.6, "K": 90.9, "S": 4.75, "ЄКО": 20.0}, {},
            "Горох", 30.0, елементи=("P", "K", "S"), сезон=2026)
        # УСІ елементи пораховані: сірка не валить ні фосфору, ні калію.
        рахунки = {р["indicator"]: р["diagnostic_loss_c_ha"]
                   for р in res["indicators"]}
        self.assertEqual(sorted(рахунки), ["K", "P", "S"])
        for елемент, число in рахунки.items():
            self.assertIsNotNone(число, елемент)
        self.assertIsNotNone(res["diagnostic_total_c_ha"])
        # Несумісною позначена РІВНО сірка.
        несумісні = [с["action_id"] for с in res["scenarios"]
                     if not с["method_compatible"]]
        self.assertEqual(несумісні, ["action.correct_sulfur"])
        сумісні = [с["action_id"] for с in res["scenarios"]
                   if с["method_compatible"]]
        self.assertIn("action.correct_potassium", сумісні)


if __name__ == "__main__":
    unittest.main(verbosity=2)
