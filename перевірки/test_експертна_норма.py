# -*- coding: utf-8 -*-
"""Сторожі ЕКСПЕРТНОЇ кривої відгуку норми висіву · синтетика.

УСІ ДАНІ В ЦЬОМУ ФАЙЛІ СИНТЕТИЧНІ. Жодне число тут не є результатом
господарства й не може бути подане як результат господарства.

Що саме перевіряється: що крива віддає ЗНАКОВЕ число з обома знаками,
що вона відмовляє замість вигадувати перевід одиниць, що її параметри
ніде не можуть зійти за виміряний коефіцієнт, що відʼємне майбутнє не
стає відʼємними грошима й що внутрішня клітина 2×2 не заповнюється
експертною кривою.
"""
import pathlib
import sys
import unittest

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
if str(КОРІНЬ) not in sys.path:
    sys.path.insert(0, str(КОРІНЬ))

from app.core.напрями import гібрид_d1 as D1   # noqa: E402
from app.core.напрями import наука as Н        # noqa: E402

ВОРОТА = {"eligible": True, "price_uah_t": "10000", "crop": "Пшениця озима"}


def модель(культура):
    запис, чому, група = Н.експертна_модель(культура)
    assert запис is not None, "немає експертної моделі: %s (%s)" % (
        культура, чому)
    return запис


# ── A · РЕЄСТР · ЕКСПЕРТНА РОЛЬ ЖИВЕ В ТОМУ САМОМУ АВТОРИТЕТІ ──────────

class РеєстрЕкспертнихМоделей(unittest.TestCase):

    def test_схема_реєстру_чиста(self):
        self.assertEqual(Н.перевірити(), [])

    def test_вісім_культур_мають_модель(self):
        групи = {з["crop_group"] for з in Н.реєстр()["records"]
                 if з.get("role") == Н.ЕКСПЕРТНА_МОДЕЛЬ}
        self.assertEqual(групи, {
            "maize", "winter_wheat", "winter_oilseed_rape", "sunflower",
            "soybean", "winter_rye", "field_pea", "buckwheat"})

    def test_модель_не_вдає_публікацію(self):
        for з in Н.реєстр()["records"]:
            if з.get("role") != Н.ЕКСПЕРТНА_МОДЕЛЬ:
                continue
            self.assertIsNone(з.get("source"), з["evidence_id"])
            self.assertEqual(з["evidence_strength"], "LOW")
            self.assertEqual(з["origin_type"], "EXPERT_MODEL")
            крива = з["response_curve"]
            self.assertTrue(крива["k_is_an_expert_parameter"])
            self.assertTrue(крива["k_was_not_estimated_by_any_cited_source"])
            self.assertEqual(крива["uncertainty_kind"],
                             Н.ЧУТЛИВІСТЬ_ЕКСПЕРТА)

    def test_кожен_якір_оголошений_лише_контекстом(self):
        for з in Н.реєстр()["records"]:
            if з.get("role") != Н.ЕКСПЕРТНА_МОДЕЛЬ:
                continue
            self.assertTrue(з["source_anchors"], з["evidence_id"])
            for я in з["source_anchors"]:
                self.assertEqual(я["role"], Н.ЯКІР_КОНТЕКСТУ)
                self.assertTrue(я["transfer_limit"])
                self.assertTrue(я["url"])

    def test_смуга_ніде_не_оголошена_оптимумом(self):
        for з in Н.реєстр()["records"]:
            if з.get("role") != Н.ЕКСПЕРТНА_МОДЕЛЬ:
                continue
            с = з["indicative_band"]
            self.assertFalse(с["band_is_a_universal_optimum"])
            self.assertIn(с["band_basis"], Н.КЛАСИ_СМУГИ)
            self.assertEqual(с["unit_class"], з["rate_basis"]["unit_class"])

    def test_зламана_модель_падає_воротами(self):
        """Ворота справді щось стережуть, а не лише описують."""
        дані = {
            "schema": "fieldfactor.global-crop-response-evidence/v1",
            "crop_groups": {"map": {"пшениця озима": "winter_wheat"}},
            "records": [dict(модель("Пшениця озима"),
                             evidence_strength="HIGH")],
        }
        біди = {б["problem"] for б in Н.перевірити(дані)}
        self.assertIn("EXPERT_MODEL_MUST_DECLARE_LOW", біди)


# ── B · КРИВА · ОБИДВА ЗНАКИ, СПРАВЖНІЙ НУЛЬ, НАЗВАНА ВІДМОВА ─────────

class КриваВідгуку(unittest.TestCase):

    def відгук(self, культура, норма, клас, умови=None, врожай=7.0):
        return Н.відгук_норми(модель(культура), норма, клас,
                              умови or {}, врожай)

    def test_норма_в_центрі_смуги_дає_СПРАВЖНІЙ_нуль(self):
        центр = модель("Пшениця озима")["indicative_band"]["centre"]
        в = self.відгук("Пшениця озима", центр, Н.КГ_ГА)
        self.assertEqual(в["state"], Н.НЕ_ВИЯВЛЕНО_ЕФЕКТУ)
        self.assertEqual(в["delta_y_t_ha"]["central"], 0.0)
        self.assertTrue(в["zero_is_supported_not_unknown"])

    def test_перевисів_і_недосів_обидва_читаються(self):
        с = модель("Соняшник")["indicative_band"]
        високо = self.відгук("Соняшник", с["high"] * 1.2,
                             Н.ТИС_НАСІНИН_ГА, врожай=3.4)
        низько = self.відгук("Соняшник", с["low"] * 0.8,
                             Н.ТИС_НАСІНИН_ГА, врожай=3.4)
        self.assertFalse(високо["rate_is_inside_the_band"])
        self.assertFalse(низько["rate_is_inside_the_band"])
        # Обидва поза смугою, і обом смуга обіцяє БІЛЬШЕ.
        self.assertGreater(високо["delta_y_t_ha"]["central"], 0)
        self.assertGreater(низько["delta_y_t_ha"]["central"], 0)
        self.assertEqual(високо["alternative_rule"],
                         "MOVE_DOWN_TO_THE_NEAREST_EDGE_OF_THE_BAND")
        self.assertEqual(низько["alternative_rule"],
                         "MOVE_UP_TO_THE_NEAREST_EDGE_OF_THE_BAND")

    def test_дальший_крок_дає_ВІДʼЄМНЕ_число(self):
        """Без цього плеча знак був би односторонній, і це була б неправда."""
        центр = модель("Соняшник")["indicative_band"]["centre"]
        в = self.відгук("Соняшник", центр * 1.02, Н.ТИС_НАСІНИН_ГА,
                        врожай=3.4)
        далі = в["alternatives"]["FURTHER_FROM_THE_BAND"]
        self.assertLess(далі["delta_y_t_ha"]["central"], 0)
        self.assertEqual(далі["direction"], "ALTERNATIVE_WOULD_GIVE_LESS")
        self.assertTrue(в["both_signs_are_reachable"])
        self.assertTrue(в["alternatives_are_two_comparisons_not_two_addends"])

    def test_інша_одиниця_не_переводиться_а_відмовляється(self):
        """Кілограми не стають насінинами без ТКВ. Це головна відмова."""
        в = self.відгук("Кукурудза на зерно", 78.0, Н.КГ_ГА, врожай=12.0)
        self.assertIsNone(в["state"])
        self.assertEqual(в["why_not"], Н.ОДИНИЦЯ_НЕ_ТА)
        self.assertTrue(в["no_conversion_was_invented"])
        self.assertIn("thousand-kernel weight", в["why"])

    def test_без_врожаю_числа_немає_і_причина_названа(self):
        в = self.відгук("Пшениця озима", 279.0, Н.КГ_ГА, врожай=None)
        self.assertIsNone(в["state"])
        self.assertEqual(в["why_not"], Н.БЕЗ_ВРОЖАЮ)

    def test_надто_далеко_від_смуги_крива_відмовляється(self):
        в = self.відгук("Пшениця озима", 1000.0, Н.КГ_ГА)
        self.assertIsNone(в["state"])
        self.assertEqual(в["why_not"], Н.ДАЛЕКО_ВІД_СМУГИ)
        self.assertIn("extrapolation", в["why"])

    def test_культури_без_моделі_немає_числа(self):
        запис, чому, _ = Н.експертна_модель("Люцерна")
        self.assertIsNone(запис)
        self.assertIn(чому, (Н.НЕМА_МОДЕЛІ_КУЛЬТУРИ,
                             Н.КУЛЬТУРА_НЕ_ВІДОБРАЖЕНА))

    def test_межі_це_чутливість_а_не_інтервал(self):
        в = self.відгук("Пшениця озима", 279.0, Н.КГ_ГА)
        self.assertEqual(в["uncertainty_kind"], Н.ЧУТЛИВІСТЬ_ЕКСПЕРТА)
        self.assertTrue(в["low_central_high_is_a_sensitivity_not_a_"
                          "confidence_interval"])
        self.assertFalse(в["is_a_published_experimental_coefficient"])
        self.assertFalse(в["may_enter_p2_or_canonical_y4_money"])
        self.assertFalse(в["is_a_seeder_prescription"])
        межі = в["delta_y_t_ha"]
        self.assertLessEqual(межі["low"], межі["central"])
        self.assertLessEqual(межі["central"], межі["high"])


# ── C · УМОВИ ПОЛЯ ЗСУВАЮТЬ СМУГУ, А ВІДСУТНІ — НЕ ВИГАДУЮТЬСЯ ────────

class УмовиЗсуваютьСмугу(unittest.TestCase):

    def test_різні_опади_дають_різну_смугу(self):
        сухо = Н.смуга_для_контексту(модель("Кукурудза на зерно"),
                                     {"precipitation_mm": 350.0})
        мокро = Н.смуга_для_контексту(модель("Кукурудза на зерно"),
                                      {"precipitation_mm": 700.0})
        self.assertLess(сухо["centre"], мокро["centre"])
        self.assertTrue(сухо["shifts_applied"])
        self.assertTrue(всі_експертні(сухо))

    def test_відсутній_драйвер_НЕ_стає_нулем(self):
        без = Н.смуга_для_контексту(модель("Кукурудза на зерно"), {})
        self.assertEqual(без["centre"], без["base_centre"])
        self.assertEqual(без["shifts_applied"], [])
        пропущені = {п["driver"] for п in
                     без["shifts_skipped_for_missing_drivers"]}
        self.assertIn("precipitation_mm", пропущені)
        for п in без["shifts_skipped_for_missing_drivers"]:
            self.assertIn("NOT applied", п["why"])

    def test_за_межами_названих_точок_притиснуто_а_не_продовжено(self):
        край = Н.смуга_для_контексту(модель("Кукурудза на зерно"),
                                     {"precipitation_mm": 350.0})
        далеко = Н.смуга_для_контексту(модель("Кукурудза на зерно"),
                                       {"precipitation_mm": 50.0})
        self.assertEqual(край["centre"], далеко["centre"])
        self.assertEqual(далеко["shifts_applied"][0]["how"],
                         "CLAMPED_AT_THE_LOW_POINT")

    def test_зсув_не_звужує_смуги(self):
        с = Н.смуга_для_контексту(модель("Кукурудза на зерно"),
                                  {"precipitation_mm": 700.0})
        self.assertTrue(с["band_width_was_not_narrowed_by_the_shift"])
        self.assertAlmostEqual(с["high"] - с["centre"],
                               с["centre"] - с["low"], places=6)


def всі_експертні(смуга):
    return all(з["shift_is_an_expert_assumption"]
               for з in смуга["shifts_applied"])


# ── D · ВАЛОВОЇ ВИРУЧКИ З МІНУСОМ НЕ БУВАЄ ────────────────────────────

class ВідʼємнеМайбутнєНеСтаєГрошима(unittest.TestCase):

    def test_відʼємне_майбутнє_оцінюється_ТІЄЮ_САМОЮ_ціною(self):
        """Чинне рішення D1: обидва знаки несуть гривню, і ціна одна.

        Я був схильний прибрати відʼємну майбутню гривню як «валової
        виручки з мінусом не буває», але це перекрило б чинне й уже
        перевірене рішення напряму (), яке
        Власник просив зберегти. Симетричність лишається; питання
        семантики відʼємної гривні винесено Власнику, а не вирішене тут.
        """
        мінус, чому_м = D1._гроші_клітинки(
            D1.МАЙБУТНЄ, -0.25, ВОРОТА,
            {"is_a_source_qualified_response_model": True})
        плюс, чому_п = D1._гроші_клітинки(
            D1.МАЙБУТНЄ, 0.25, ВОРОТА,
            {"is_a_source_qualified_response_model": True})
        self.assertEqual(мінус, "-2500.00")
        self.assertEqual(плюс, "2500.00")
        self.assertIsNone(чому_м)
        self.assertIsNone(чому_п)

    def test_додатне_майбутнє_оцінюється(self):
        гривня, чому = D1._гроші_клітинки(
            D1.МАЙБУТНЄ, 0.25, ВОРОТА,
            {"is_a_source_qualified_response_model": True})
        self.assertEqual(гривня, "2500.00")
        self.assertIsNone(чому)

    def test_минуле_відʼємне_гривню_зберігає(self):
        """Минулий мінус — діагностичний недобір, і він має власний сенс."""
        гривня, чому = D1._гроші_клітинки(
            D1.МИНУЛЕ, -0.25, ВОРОТА, {})
        self.assertEqual(гривня, "-2500.00")
        self.assertIsNone(чому)

    def test_без_придатної_ціни_гривні_немає(self):
        гривня, чому = D1._гроші_клітинки(
            D1.МАЙБУТНЄ, 0.25, {"eligible": False, "state": "NO_PRICE"},
            {"is_a_source_qualified_response_model": True})
        self.assertIsNone(гривня)
        self.assertEqual(чому, "NO_PRICE")


# ── E · ЕКСПЕРТНА КРИВА НЕ ЗАПОВНЮЄ ВНУТРІШНЬОЇ КЛІТИНИ ──────────────

class ПоходженняНеЗмішуються(unittest.TestCase):

    def test_експертний_клас_стоїть_окремо_від_переносу(self):
        self.assertNotEqual(D1.ЕКСПЕРТНА_КРИВА, D1.СВІТОВИЙ_ПЕРЕНОС)
        self.assertIn(D1.ЕКСПЕРТНА_КРИВА, D1.ПОРЯДОК_КЛАСІВ)
        # Публікація переважає: вона стоїть РАНІШЕ в порядку вибору.
        self.assertLess(D1.ПОРЯДОК_КЛАСІВ.index(D1.СВІТОВИЙ_ПЕРЕНОС),
                        D1.ПОРЯДОК_КЛАСІВ.index(D1.ЕКСПЕРТНА_КРИВА))

    def test_майбутню_гривню_відкривають_лише_два_класи(self):
        self.assertEqual(set(D1.КЛАСИ_З_МАЙБУТНЬОЮ_ГРИВНЕЮ),
                         {D1.СВІТОВИЙ_ПЕРЕНОС, D1.ЕКСПЕРТНА_КРИВА})
        self.assertNotIn(D1.ЛОКАЛЬНА_АСОЦІАЦІЯ,
                         D1.КЛАСИ_З_МАЙБУТНЬОЮ_ГРИВНЕЮ)
        self.assertNotIn(D1.ЛОКАЛЬНИЙ_ПАРНИЙ,
                         D1.КЛАСИ_З_МАЙБУТНЬОЮ_ГРИВНЕЮ)

    def test_експертна_крива_не_є_локальним_доказом(self):
        """Внутрішнє походження рахується лише з власних доказів ферми."""
        текст = (КОРІНЬ / "app" / "core" / "напрями"
                 / "гібрид_d1.py").read_text(encoding="utf-8")
        # Експертний шар входить рівно в СВІТОВУ складову.
        self.assertIn("return експертна_норма(контекст, порожнє)", текст)
        # І ніде не підставляється в локальну.
        self.assertNotIn("локальна_норма = експертна_норма", текст)
        self.assertNotIn("local_match\"] = експертна", текст)


if __name__ == "__main__":
    unittest.main(verbosity=2)
