# -*- coding: utf-8 -*-
"""Сторожі грошового шва напрямів і перенесених моделей відгуку.

Кожен тест стереже одну межу: чотири грошові сенси не змішуються, майбутня
вигода не стає історією, перенесена оцінка не стає суворою бронею,
відсутнє число не стає нулем, а модель відгуку не зʼявляється без джерела
й воріт.
"""
import json
import pathlib
import sys
import unittest

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
if str(КОРІНЬ) not in sys.path:
    sys.path.insert(0, str(КОРІНЬ))

from app.core.напрями import КЛЮЧІ, специфікація  # noqa: E402
from app.core.напрями import гроші as ГР  # noqa: E402
from app.core.напрями import дані as НД  # noqa: E402
from app.core.напрями import екран_03 as Е3  # noqa: E402
from app.core.напрями import відгуки as ВД  # noqa: E402
from app.core.напрями import фінанси as ФН  # noqa: E402

ПОЛЕ = "SYN-M01"
КУЛЬТУРА = "Пшениця озима"
СЕЗОН = 2023

# Ціна з ПОВНИМ провенансом: без нього ворота ціни не відчиняються, і
# тести грошей міряли б відмову замість арифметики.
ЦІНА = {
    "crop": КУЛЬТУРА, "price_uah_t": 7500.0, "as_of_date": "2026-09-20",
    "source": "ціни господарства (синтетичний стенд)",
    "vat_status": "ex VAT (working presentation)",
    "delivery_basis": "EXW господарство",
    "price_class": "FARM_APPROVED_REFERENCE",
    "snapshot_version": "quote/2026-09-20",
    "farm_ownership": "ESTABLISHED", "farm": "SYN",
    "source_kind": "farm_price_authority",
}
# Коридор сівби — рівно у формі, яку віддає `конфігурація_культур`.
КОНФІГ = {
    "zone": "Лісостеп і Полісся · синтетична зона",
    "status": "позиція агронома · не підтверджено головним агрономом",
    "authority": "params/культури_погода.json",
    "confirmed_by_the_farm_chief_agronomist": False,
    "sources": {"пшениця_озима": "регіональні рекомендації"},
    "requested_for_farm": "SYN",
    "applicability": НД.ЗАСТОСОВНІСТЬ_ВЛАСНА,
    "applicability_verified": True,
    "applicability_basis": "the farm has its own configuration file",
    "config_is_farm_scoped": True,
    "zone_name_alone_establishes_applicability": False,
    "crops": {КУЛЬТУРА: {
        "crop": КУЛЬТУРА, "crop_key": "пшениця_озима", "crop_group": "озимі",
        # 5–20 вересня у невисокосному відліку.
        "corridor_from_doy": 248, "corridor_to_doy": 263,
        "corridor_from": [9, 5], "corridor_to": [9, 20],
        "pre_winter_heat_requirement_c": 300, "soil_threshold_c": None}},
}
ЕТАЛОН = {
    "field": ПОЛЕ, "crop": КУЛЬТУРА, "season": СЕЗОН,
    "actual_t_ha": 4.0, "reference_t_ha": 5.0,
    "physical_shortfall_central_t_ha": 1.0,
    "reference_status": "REFERENCE_ESTABLISHED",
    "reference_basis": "EMPIRICAL_LOCAL_PEER_FRONTIER",
    "support_confidence": "MEDIUM",
    "reference_money_eligible": True, "shortfall_money_ready": True,
}


class Контекст:
    """Рівно стільки контексту, скільки читають напрями цього файлу."""

    def __init__(self, попередники=None, дата="2023-10-05"):
        self.поля = {ПОЛЕ: object()}
        self.ознаки_полів = {ПОЛЕ: {
            "soil_source": "laboratory", "pH_KCl": 6.2, "P_Bray_норм": 30.0,
            "K": 200.0, "Mg": 200.0, "S": 20.0, "орг_речовина": 2.4,
            "ЄКО": 20.0, "USDA_texture": "loam", "схил_град": 1.0,
            "state_as_of_year": 2026, "state_measured_at": "2026-09-02",
            "soil_zones": 2, "terrain_source": "derived"}}
        поп = попередники if попередники is not None else [
            "Соя", "Кукурудза на зерно", "Горох"]
        self.ознаки_сезонів = {(ПОЛЕ, СЕЗОН): {
            "crop": КУЛЬТУРА, "predecessors": поп,
            "same_crop_as_predecessor": bool(поп and поп[0] == КУЛЬТУРА),
            "N_кг_га": 120.0, "P2O5_кг_га": 40.0, "K2O_кг_га": 30.0,
            "обробіток": ("Дискування",), "день_сівби": 278,
            "норма_висіву": 4.2, "management_source": "operation journal"}}
        self.погода = {(ПОЛЕ, КУЛЬТУРА, СЕЗОН): {
            "дата_посіву": дата, "дата_збирання": "2024-07-20",
            "джерело_вікна": "факт", "метеоточка_id": "P1"}}
        self._рядки = [
            {"field": ПОЛЕ, "crop": КУЛЬТУРА, "season": СЕЗОН,
             "yield_c_ha": 40.0},
            {"field": ПОЛЕ, "crop": КУЛЬТУРА, "season": 2021,
             "yield_c_ha": 38.0}]
        self.знімок = "SYN"

    def сезони_поля(self, поле):
        return [р for р in self._рядки if р["field"] == поле]

    def цілі(self, культура=None):
        return [р for р in self._рядки
                if культура is None or р["crop"] == культура]


def дані(попередники=None, дата="2023-10-05", джерело="з таблиці",
         впевненість=None, конфіг=КОНФІГ, ціна=ЦІНА, еталон=None):
    контекст = Контекст(попередники=попередники, дата=дата)
    return НД.Дані(
        контекст=контекст,
        еталон_рядки={(ПОЛЕ, КУЛЬТУРА, СЕЗОН): dict(ЕТАЛОН, **(еталон or {}))},
        p1={(ПОЛЕ, КУЛЬТУРА, СЕЗОН): {}},
        журнал={(ПОЛЕ, СЕЗОН): {
            "гібрид": "Богдана", "норма_висіву": 4.2, "дата_посіву": дата,
            "джерело_дати_посіву": джерело,
            "впевненість_дати_посіву": впевненість,
            "N_кг_га": 120.0, "обробіток_1": "Дискування"}},
        журнал_колонки=("field_id", "рік", "культура", "дата_посіву",
                        "джерело_дати_посіву", "впевненість_дати_посіву",
                        "норма_висіву", "обробіток_1", "N_кг_га"),
        зони_полів={ПОЛЕ: []},
        реєстр={ПОЛЕ: {"field_id": ПОЛЕ, "площа_га": 50.0,
                       "має_контур": "так", "має_аналіз": "так",
                       "має_операції": "так", "масив": "A",
                       "підрозділ": "U", "метеоточка_id": "P1"}},
        хімія={ПОЛЕ: {"H_percent": 8.0, "pH_H2O": 6.5, "pH_буф": 6.6,
                      "bulk_density": None}},
        ціни={КУЛЬТУРА: ціна} if ціна else {},
        farm="SYN", глибокі=(ПОЛЕ,), знімок="SYN",
        культури_конфіг=конфіг)


ЦІЛЬ = {"field": ПОЛЕ, "crop": КУЛЬТУРА, "season": СЕЗОН, "yield_c_ha": 40.0}


def сезон(**кв):
    return Е3.сезон_поля(ЦІЛЬ, дані(**кв))


def напрям(payload, ключ):
    return next(н for н in payload["directions"]
                if н["direction_key"] == ключ)


# ── A · ШОВ СТОЇТЬ НА ВСІХ ДЕВʼЯТИ ───────────────────────────────────────

class ШовНаДевʼятиНапрямах(unittest.TestCase):

    def setUp(self):
        self.payload = сезон()

    def test_кожен_напрям_несе_грошовий_заголовок(self):
        for ключ in КЛЮЧІ:
            з = напрям(self.payload, ключ).get("monetary_headline")
            self.assertIsNotNone(з, "напрям %s без заголовка" % ключ)
            self.assertEqual(з["primary_unit"], "UAH/ha")
            self.assertEqual(з["secondary_unit"], "t/ha")
            self.assertIn(з["primary"]["state"], ФН.СТАНИ)

    def test_заголовок_завжди_каже_базу_порівняння(self):
        for ключ in КЛЮЧІ:
            з = напрям(self.payload, ключ)["monetary_headline"]
            self.assertIn("comparison_basis", з)
            self.assertIn("historical_reference_t_ha", з["comparison_basis"])

    def test_девʼять_заголовків_не_сумуються(self):
        for ключ in КЛЮЧІ:
            з = напрям(self.payload, ключ)["monetary_headline"]
            self.assertTrue(з["money_types_must_not_be_summed"])
            self.assertTrue(з["directions_must_not_be_summed"])
            self.assertFalse(з["nine_headlines_sum_to_the_physical_shortfall"])

    def test_заголовок_не_є_чистим_прибутком(self):
        for ключ in КЛЮЧІ:
            з = напрям(self.payload, ключ)["monetary_headline"]
            self.assertFalse(з["includes_input_cost"])
            self.assertFalse(з["is_a_net_budget"])

    def test_без_числа_заголовок_називає_точну_причину(self):
        for ключ in КЛЮЧІ:
            п = напрям(self.payload, ключ)["monetary_headline"]["primary"]
            if п["state"] != ФН.НЕ_ПОРАХОВАНО:
                continue
            self.assertIsNone(п["uah_per_ha"])
            self.assertTrue(п.get("why_not_calculated"),
                            "напрям %s не сказав ЧОМУ числа немає" % ключ)

    def test_версія_і_провенанс_їдуть_із_заголовком(self):
        з = напрям(self.payload, "sowing")["monetary_headline"]
        self.assertEqual(з["version"], ФН.ВЕРСІЯ)
        self.assertEqual(з["crop"], КУЛЬТУРА)
        self.assertEqual(з["season"], СЕЗОН)
        self.assertIn("price_gate", з)


# ── B · ЧОТИРИ ГРОШІ НЕ ЗМІШУЮТЬСЯ ───────────────────────────────────────

class ЧотириГрошовіСенси(unittest.TestCase):

    def test_проспективне_не_стає_історичним(self):
        п = напрям(сезон(), "sowing")["monetary_headline"]["primary"]
        self.assertEqual(п["money_type"], ФН.ТИП_ПРОСПЕКТИВНИЙ)
        self.assertFalse(п["is_historical"])
        self.assertFalse(п["is_strict_historical_money"])
        self.assertFalse(п["is_a_recovered_historical_loss"])

    def test_проспективне_не_підміняє_відсутнього_історичного(self):
        """Майбутня вигода НЕ стає доказом історичного внеску напряму."""
        з = напрям(сезон(), "sowing")["monetary_headline"]
        self.assertTrue(
            з["prospective_is_not_evidence_of_a_historical_contribution"])
        self.assertNotIn(ФН.ТИП_СУВОРИЙ, з["by_money_type"])

    def test_сценарії_одного_напряму_не_додаються(self):
        п = напрям(сезон(), "sowing")["monetary_headline"]["primary"]
        self.assertTrue(п["scenarios_are_not_additive"])
        self.assertTrue(п["headline_is_the_single_best_supported_scenario"])

    def test_просторова_економія_це_не_врожай(self):
        з = напрям(сезон(), "precision")["monetary_headline"]
        просторове = з["by_money_type"].get(ФН.ТИП_ПРОСТОРОВИЙ)
        self.assertIsNotNone(просторове)
        self.assertFalse(просторове["is_a_yield_effect"])
        self.assertEqual(просторове["state"], ФН.НЕ_ПОРАХОВАНО)
        self.assertEqual(просторове["why_not_calculated"], ФН.БЕЗ_ПЛОЩІ)

    def test_просторова_економія_не_стає_заголовком_без_площі(self):
        п = напрям(сезон(), "precision")["monetary_headline"]["primary"]
        self.assertNotEqual(п.get("money_type"), ФН.ТИП_ПРОСТОРОВИЙ)

    def test_сезонний_підсумок_суворих_грошей_не_перераховується(self):
        self.assertFalse(ФН.специфікація()[
            "strict_season_total_recomputed_outside_the_ledger"])

    def test_діагностичне_не_стає_суворою_бронею(self):
        self.assertFalse(ФН.специфікація()[
            "diagnostic_money_becomes_a_strict_booking"])


# ── C · НУЛЬ, ВІДСУТНЄ Й ПЛЮС ────────────────────────────────────────────

class НульВідсутнєПлюс(unittest.TestCase):

    def test_відсутнє_число_не_стає_нулем(self):
        for ключ in КЛЮЧІ:
            п = напрям(сезон(), ключ)["monetary_headline"]["primary"]
            if п["state"] == ФН.НЕ_ПОРАХОВАНО:
                self.assertIsNone(п["uah_per_ha"])
                self.assertIsNone(п["physical_t_ha"])

    def test_порахований_нуль_це_число_а_не_відсутнє(self):
        нуль = ГР.оцінити_фізичний_ефект(
            0.0, ГР.ворота_ціни(ЦІНА, КУЛЬТУРА), ФН.ТИП_ДІАГНОСТИЧНИЙ, "тест")
        self.assertEqual(нуль["state"], "COMPUTED_ZERO")
        self.assertEqual(нуль["gross_value_uah_per_ha"], "0.00")

    def test_перевищення_не_оцінюється_відʼємними_грошима(self):
        payload = сезон(еталон={"actual_t_ha": 5.4, "reference_t_ha": 5.0,
                                "physical_shortfall_central_t_ha": 0.0})
        self.assertEqual(payload["signed_yield"]["state"], "ABOVE_REFERENCE")
        for ключ in КЛЮЧІ:
            п = напрям(payload, ключ)["monetary_headline"]["primary"]
            сума = п.get("uah_per_ha")
            if сума is not None:
                self.assertGreaterEqual(
                    float(сума), 0.0,
                    "напрям %s оцінив перевищення відʼємними грошима" % ключ)

    def test_відʼємний_фізичний_ефект_не_стає_відʼємними_грошима(self):
        о = ГР.оцінити_фізичний_ефект(
            -0.5, ГР.ворота_ціни(ЦІНА, КУЛЬТУРА), ФН.ТИП_ДІАГНОСТИЧНИЙ, "тест")
        self.assertEqual(о["state"],
                         "NEGATIVE_PHYSICAL_EFFECT_NOT_VALUED_HERE")
        self.assertIsNone(о["gross_value_uah_per_ha"])

    def test_діагностика_не_перевищує_фізичного_конверта(self):
        о = ГР.оцінити_фізичний_ефект(
            2.0, ГР.ворота_ціни(ЦІНА, КУЛЬТУРА), ФН.ТИП_ДІАГНОСТИЧНИЙ,
            "тест", межа_т_га=1.0)
        self.assertEqual(о["state"], "EFFECT_EXCEEDS_THE_PHYSICAL_ENVELOPE")
        self.assertIsNone(о["gross_value_uah_per_ha"])
        self.assertTrue(о["physical_estimate_preserved"])

    def test_сприятливий_напрям_не_вигадує_плюсових_грошей(self):
        self.assertFalse(ФН.специфікація()[
            "favorable_direction_invents_a_positive_amount"])


# ── D · ЦІНА Й КУЛЬТУРА ──────────────────────────────────────────────────

class ЦінаЙКультура(unittest.TestCase):

    def test_без_ціни_гривні_не_зʼявляється_а_фізика_лишається(self):
        payload = сезон(ціна=None)
        п = напрям(payload, "sowing")["monetary_headline"]["primary"]
        self.assertNotEqual(п["state"], ФН.ОЦІНЕНО)
        сцен = напрям(payload, "sowing")["conditional_scenarios"]
        self.assertTrue(сцен)
        self.assertIsNotNone(сцен[0]["conditional_delta_y"])
        self.assertIsNone(сцен[0]["preplanning_gross_uah_per_ha"])

    def test_ціна_цієї_культури_а_не_іншої(self):
        з = напрям(сезон(), "sowing")["monetary_headline"]
        self.assertEqual(з["price_gate"]["crop"], КУЛЬТУРА)
        self.assertTrue(з["price_gate"]["no_fallback_crop_used"])
        self.assertTrue(з["price_gate"]["no_web_fetch_performed"])

    def test_сума_це_фізика_на_ціну_тієї_ж_культури(self):
        import decimal

        сцен = напрям(сезон(), "sowing")["conditional_scenarios"][0]
        дельта = decimal.Decimal(str(сцен["conditional_delta_y"]))
        очікувано = (дельта * decimal.Decimal("7500")).quantize(
            decimal.Decimal("0.01"))
        self.assertEqual(сцен["preplanning_gross_uah_per_ha"],
                         str(очікувано))


# ── E · МОДЕЛІ ВІДГУКУ · ДЖЕРЕЛО Й ВОРОТА ────────────────────────────────

class МоделіВідгуку(unittest.TestCase):

    def test_кожна_модель_називає_джерело(self):
        с = ВД.специфікація()
        self.assertTrue(с["every_model_declares_a_source_url_or_doi"])
        for м in с["models"]:
            найближче = м.get("nearest_rye_evidence") or {}
            self.assertTrue(м.get("doi") or м.get("url") or найближче.get("doi"),
                            "модель %s без джерела" % м.get("model_id"))
            self.assertTrue(м.get("why_transferable"))
            self.assertTrue(м.get("transferability_limits"))

    def test_кожна_модель_перенесена_і_попередня(self):
        с = ВД.специфікація()
        self.assertTrue(с["all_models_are_transferred_and_provisional"])
        self.assertFalse(с["effect_size_derived_from_a_diagnostic_threshold"])
        self.assertFalse(с["models_are_additive_across_directions"])
        self.assertFalse(с["any_model_is_execution_ready"])

    def test_кожна_модель_віддає_інтервал(self):
        відгук = ВД.ротація_відгук(КУЛЬТУРА, 3, 4.0,
                                   бобові_в_ротації=["Соя"])
        self.assertTrue(відгук["applicable"])
        for межа in ("low", "central", "high"):
            self.assertIn(межа, відгук["delta_y_t_ha"])
        self.assertLessEqual(відгук["delta_y_t_ha"]["central"],
                             відгук["delta_y_t_ha"]["high"])

    def test_перетин_моделей_оголошений(self):
        for ід in ВД.специфікація()["model_ids"]:
            п = ВД.перетин(ід)
            self.assertIsNotNone(п, "модель %s без оголошеного перетину" % ід)
            self.assertTrue(п["overlaps_directions"])
            self.assertTrue(п["why"])

    # ── R1 · ротація ─────────────────────────────────────────────────────
    def test_ротація_без_повтору_культури_числа_не_дає(self):
        відгук = ВД.ротація_відгук(КУЛЬТУРА, 1, 4.0, інтервал_повернення=2)
        self.assertFalse(відгук["applicable"])
        self.assertEqual(відгук["blocked_reason"], ВД.НЕМА_ПОСЛІДОВНОСТІ)

    def test_короткий_інтервал_сам_собою_не_стає_втратою(self):
        """Порушення інтервалу повернення — НЕ опублікований контраст."""
        відгук = ВД.ротація_відгук(КУЛЬТУРА, 1, 4.0, інтервал_повернення=1)
        self.assertFalse(відгук["applicable"])
        self.assertIsNone(відгук.get("central_delta_y_t_ha"))

    def test_ротація_без_базового_врожаю_числа_не_дає(self):
        відгук = ВД.ротація_відгук(КУЛЬТУРА, 3, None)
        self.assertFalse(відгук["applicable"])
        self.assertEqual(відгук["blocked_reason"], ВД.НЕМА_БАЗОВОГО_ВРОЖАЮ)

    def test_монокультура_дає_сценарій_із_горизонтом(self):
        payload = сезон(попередники=[КУЛЬТУРА, КУЛЬТУРА, "Соя"])
        сцен = напрям(payload, "rotation")["conditional_scenarios"]
        self.assertTrue(сцен)
        self.assertEqual(сцен[0]["action_id"], "action.adjust_rotation")
        self.assertTrue(сцен[0]["horizon"])
        self.assertFalse(сцен[0]["is_a_historical_loss"])
        self.assertFalse(сцен[0]["is_a_confirmed_prescription"])

    # ── R2 · сівба ───────────────────────────────────────────────────────
    def test_сівба_в_коридорі_відгуку_не_має(self):
        відгук = ВД.сівба_відгук(КУЛЬТУРА, 0, 4.0,
                                 дата_це_первинний_запис=True,
                                 коридор=КОНФІГ["crops"][КУЛЬТУРА])
        self.assertFalse(відгук["applicable"])
        self.assertEqual(відгук["blocked_reason"], ВД.БЕЗ_ЗАТРИМКИ)
        self.assertTrue(відгук["maintain_current_practice"])

    def test_оцінена_дата_не_дає_оціненого_відгуку(self):
        """Відновлена за аналогією дата числа НЕ підпирає."""
        відгук = ВД.сівба_відгук(КУЛЬТУРА, 15, 4.0,
                                 дата_це_первинний_запис=False,
                                 коридор=КОНФІГ["crops"][КУЛЬТУРА])
        self.assertFalse(відгук["applicable"])
        self.assertEqual(відгук["blocked_reason"], ВД.ДАТА_НЕ_ЗАПИС)

    def test_без_коридору_відгуку_не_буває(self):
        відгук = ВД.сівба_відгук(КУЛЬТУРА, 15, 4.0,
                                 дата_це_первинний_запис=True, коридор=None)
        self.assertFalse(відгук["applicable"])
        self.assertEqual(відгук["blocked_reason"], ВД.НЕМА_КОРИДОРУ)

    def test_культура_поза_моделлю_каже_це_прямо(self):
        відгук = ВД.сівба_відгук("Соняшник", 15, 4.0,
                                 дата_це_первинний_запис=True,
                                 коридор={"corridor_to_doy": 130})
        self.assertFalse(відгук["applicable"])
        self.assertEqual(відгук["blocked_reason"], ВД.КУЛЬТУРА_ПОЗА_МОДЕЛЛЮ)

    def test_затримка_обрізається_на_межі_доведеної_лінійності(self):
        відгук = ВД.сівба_відгук(КУЛЬТУРА, 90, 4.0,
                                 дата_це_первинний_запис=True,
                                 коридор=КОНФІГ["crops"][КУЛЬТУРА])
        self.assertTrue(відгук["applicable"])
        self.assertEqual(відгук["delay_days_recorded"], 90.0)
        self.assertEqual(відгук["delay_days_used_for_valuation"],
                         float(ВД.R2_МЕЖА_ЗАТРИМКИ_ДІБ))
        self.assertTrue(відгук["delay_was_capped"])
        # Межа — ОПЕРАЦІЙНЕ ДОПУЩЕННЯ, а не встановлена біологічна межа.
        self.assertEqual(відгук["delay_cap"]["kind"], "OPERATIONAL_ASSUMPTION")
        self.assertFalse(
            відгук["delay_cap"]["is_an_established_biological_limit"])
        self.assertTrue(відгук["delay_cap"]["why"])


# ── F · ПОХОДЖЕННЯ ДАТИ СІВБИ ────────────────────────────────────────────

class ПоходженняДатиСівби(unittest.TestCase):
    """РЕГРЕСІЯ. Напрям перевіряв три слова — «факт», «фактична», «журнал».

    Журнал господарства каже «з таблиці», тому ЖОДНА зі 120 записаних дат
    не рахувалась фактом, і продукт звітував «документованих дат сівби
    нуль» на даних, де дата є у всіх 120.
    """

    def _спостереження(self, **кв):
        return напрям(сезон(**кв), "sowing")["observations"][0]

    def test_запис_із_таблиці_господарства_це_факт(self):
        с = self._спостереження(джерело="з таблиці")
        self.assertTrue(с["sowing_date_is_recorded_fact"])
        self.assertTrue(с["sowing_date_is_a_primary_record"])

    def test_виправлена_при_імпорті_дата_лишається_записом(self):
        с = self._спостереження(
            джерело="виправлено, перестановка день/місяць")
        self.assertTrue(с["sowing_date_is_recorded_fact"])
        self.assertFalse(с["sowing_date_is_a_primary_record"])

    def test_реконструкція_за_аналогією_не_факт(self):
        с = self._спостереження(джерело="реконструкція за аналогією")
        self.assertFalse(с["sowing_date_is_recorded_fact"])
        self.assertFalse(с["sowing_date_is_a_primary_record"])

    def test_медіана_культури_не_факт(self):
        с = self._спостереження(джерело="медіана культури")
        self.assertFalse(с["sowing_date_is_recorded_fact"])

    def test_низька_впевненість_не_факт(self):
        с = self._спостереження(джерело="з таблиці", впевненість="низька")
        self.assertFalse(с["sowing_date_is_recorded_fact"])

    def test_класифікатор_не_дублюється_в_напрямах(self):
        """Визначення «записаної дати» одне — у шарі звіту."""
        with open(КОРІНЬ / "app" / "core" / "напрями" / "оцінювачі.py",
                  encoding="utf-8") as ф:
            текст = ф.read()
        self.assertIn("_стан_дати_сівби", текст)
        self.assertNotIn('"факт", "фактична", "журнал"', текст)


# ── G · КОРИДОР — ЦЕ НЕ ІСТОРИЧНИЙ ВИРОК ─────────────────────────────────

class КоридорНеВирок(unittest.TestCase):

    def test_коридор_не_робить_історичної_втрати(self):
        payload = сезон()
        с = напрям(payload, "sowing")
        self.assertFalse(с["strict_historical_attributions"])
        for сцен in с["conditional_scenarios"]:
            self.assertFalse(сцен["is_a_historical_loss"])
            self.assertFalse(сцен["is_recovered_historical_shortfall"])

    def test_оптимальність_практики_і_далі_не_встановлена(self):
        к = напрям(сезон(), "sowing")["component_assessments"]
        self.assertEqual(к["sowing_practice_optimality"], "NOT_ESTABLISHED")
        self.assertTrue(к["sourced_corridor_available"])
        self.assertFalse(к["corridor_confirmed_by_the_chief_agronomist"])

    def test_статус_конфігурації_не_підвищується(self):
        вікно = напрям(сезон(), "sowing")["quantities"]["agronomic_window"]
        self.assertIn("not confirmed", str(вікно["uncertainty"]))

    def test_без_коридору_напрям_каже_що_вікна_немає(self):
        payload = сезон(конфіг={"crops": {}})
        с = напрям(payload, "sowing")
        self.assertIn("agronomic_sowing_window_for_this_crop",
                      с["missing_inputs"])
        self.assertFalse(с["component_assessments"][
            "sourced_corridor_available"])

    def test_відхилення_строку_має_одне_імʼя(self):
        к = напрям(сезон(), "sowing")["quantities"]
        self.assertIn("timing_deviation_days", к)
        self.assertNotIn("days_after_the_sourced_corridor", к)
        self.assertEqual(к["timing_deviation_days"]["value"], 15)


# ── H · КОНТРАКТ ЗВЕДЕНИЙ В ОДНОМУ МІСЦІ ─────────────────────────────────

class КонтрактЗведений(unittest.TestCase):

    def test_специфікація_несе_шов_і_моделі(self):
        с = специфікація()
        self.assertEqual(с["direction_money_headline"]["money_types"],
                         list(ФН.ТИПИ))
        self.assertEqual(len(с["response_models"]["model_ids"]),
                         len(ВД.ДЖЕРЕЛА))

    def test_другого_леджера_й_онтології_не_зʼявилось(self):
        с = ФН.специфікація()
        self.assertFalse(с["second_money_ledger_created"])
        self.assertFalse(с["second_cause_ontology_created"])
        self.assertFalse(с["strict_season_total_recomputed_outside_the_ledger"])

    def test_порядок_вибору_заголовка_оголошений(self):
        с = ФН.специфікація()
        self.assertEqual(с["selection_order"][0], ФН.ТИП_СУВОРИЙ)
        self.assertFalse(
            с["prospective_may_substitute_for_a_historical_headline"])


# ── I · P0-A · ДВА ДОСЛІДЖЕННЯ НЕ ЗЛИВАЮТЬСЯ В ОДИН ДІАПАЗОН ─────────────

class РоздільніEstimand(unittest.TestCase):
    """РЕГРЕСІЯ. Перша редакція брала нижню межу 95 % ДІ зведеного
    середнього з Mudare 2025 і підгрупу високоврожайних середовищ із
    Zhao 2022 — дослідження ІНШОГО контрасту — і подавала це як один
    польовий діапазон `7/16/20 %`.
    """

    def test_два_контрасти_мають_різні_doi(self):
        с = ВД.специфікація()
        self.assertEqual(с["legume_contrast_doi"], "10.1038/s41467-022-32464-0")
        self.assertEqual(с["monoculture_contrast_doi"],
                         "10.1038/s41467-025-64567-9")
        self.assertNotEqual(с["legume_contrast_doi"],
                            с["monoculture_contrast_doi"])

    def test_старого_змішаного_діапазону_більше_немає(self):
        """`7/16/20` не існує як один набір часток жодної моделі."""
        for частки in (ВД.R1_БОБОВИЙ_ЧАСТКИ, ВД.R1_МОНО_ЧАСТКИ):
            self.assertNotEqual(sorted(частки.values()),
                                sorted([0.07, 0.16, 0.20]))

    def test_кожен_діапазон_з_ОДНОГО_дослідження(self):
        self.assertTrue(ВД.специфікація()[
            "each_sensitivity_range_comes_from_one_study"])
        for бобові, культура in ((["Соя"], "Кукурудза на зерно"), ([], КУЛЬТУРА)):
            відгук = ВД.ротація_відгук(культура, 3, 4.0,
                                       бобові_в_ротації=бобові)
            self.assertTrue(відгук["applicable"])
            self.assertEqual(відгук["all_bounds_come_from_one_study"],
                             відгук["source"]["doi"])
            for межа in ("low", "central", "high"):
                self.assertTrue(відгук["sensitivity_basis"].get(межа))

    def test_зведений_ДІ_не_подається_як_прогноз_поля(self):
        с = ВД.специфікація()
        self.assertFalse(
            с["pooled_confidence_interval_presented_as_a_field_prediction"])
        self.assertFalse(с["sensitivity_is_a_statistical_prediction_interval"])
        відгук = ВД.ротація_відгук("Соя", 3, 4.0, бобові_в_ротації=["Соя"])
        self.assertFalse(
            відгук["sensitivity_is_a_statistical_prediction_interval"])
        self.assertIn("pooled MEAN", відгук["sensitivity_basis"]["warning"])

    # ── який контраст застосовано ────────────────────────────────────────
    def test_бобовий_контраст_не_йде_незначущій_культурі(self):
        """Ріпак: той самий метааналіз дає НЕЗНАЧУЩІ 3,9 %."""
        відгук = ВД.ротація_відгук("Ріпак озимий", 3, 4.0,
                                   бобові_в_ротації=["Соя"])
        self.assertTrue(відгук["applicable"])
        self.assertFalse(відгук["legume_contrast_applied"])
        self.assertEqual(відгук["source"]["doi"],
                         ВД.R1_МОНОКУЛЬТУРА["doi"])
        self.assertEqual(відгук["response_class"], ВД.КЛАС_ПОШУКОВИЙ)
        self.assertIn("NON-SIGNIFICANT", відгук["contrast_choice_why"])

    def test_бобовий_контраст_не_йде_без_бобових_у_ротації(self):
        відгук = ВД.ротація_відгук("Кукурудза на зерно", 3, 4.0,
                                   бобові_в_ротації=[])
        self.assertFalse(відгук["legume_contrast_applied"])
        self.assertEqual(відгук["source"]["doi"], ВД.R1_МОНОКУЛЬТУРА["doi"])
        self.assertEqual(відгук["response_class"], ВД.КЛАС_ПОШУКОВИЙ)

    def test_бобова_культура_після_себе_це_інший_контраст(self):
        відгук = ВД.ротація_відгук("Соя", 3, 4.0, бобові_в_ротації=["Соя"])
        self.assertFalse(відгук["legume_contrast_applied"])
        self.assertEqual(відгук["source"]["doi"], ВД.R1_МОНОКУЛЬТУРА["doi"])
        self.assertIn("itself a legume", відгук["contrast_choice_why"])

    def test_бобовий_контраст_йде_підтриманій_культурі(self):
        відгук = ВД.ротація_відгук("Кукурудза на зерно", 3, 4.0,
                                   норма_n=100.0, бобові_в_ротації=["Соя"])
        self.assertTrue(відгук["legume_contrast_applied"])
        self.assertEqual(відгук["source"]["doi"], ВД.R1_БОБОВИЙ["doi"])
        self.assertEqual(відгук["response_class"], ВД.КЛАС_СУМІСНИЙ)

    def test_азот_вище_порога_гасить_бобовий_ефект(self):
        """Дослідження прямо каже: вище ~236 кг N/га ефект нульовий."""
        відгук = ВД.ротація_відгук("Кукурудза на зерно", 3, 4.0,
                                   норма_n=260.0, бобові_в_ротації=["Соя"])
        self.assertFalse(відгук["applicable"])
        self.assertEqual(відгук["blocked_reason"], ВД.АЗОТ_ГАСИТЬ_ЕФЕКТ)
        self.assertIsNone(відгук.get("central_delta_y_t_ha"))

    def test_фіксований_відсоток_не_йде_всім_культурам_однаково(self):
        """16 % після двох сезонів поспіль більше не нараховується всім."""
        свої = {}
        for культура in ("Кукурудза на зерно", "Ріпак озимий", "Соя"):
            в = ВД.ротація_відгук(культура, 3, 4.0, норма_n=100.0,
                                  бобові_в_ротації=["Соя"])
            свої[культура] = (в["source"]["doi"], в["response_class"],
                              в["central_delta_y_t_ha"])
        self.assertNotEqual(свої["Кукурудза на зерно"], свої["Ріпак озимий"])
        self.assertNotEqual(свої["Кукурудза на зерно"][0], свої["Соя"][0])


# ── J · P0-B · ВИСОКОСНИЙ РІК ────────────────────────────────────────────

class ВисокосникДоби(unittest.TestCase):
    """РЕГРЕСІЯ. `_день_року_дати` віднімала добу у високосні роки після
    лютого, хоч таблиця зсувів уже невисокосна. Доба зʼїжджала на одну
    назад, і в цьому пакеті з неї рахується гривня.
    """

    def _д(self, дата):
        from app.core import звіт_дані as ЗД

        return ЗД._день_року_дати(дата)

    def test_високосний_вересень_не_зсувається(self):
        self.assertEqual(self._д("2024-09-20"), 263)
        self.assertEqual(self._д("2024-09-21"), 264)

    def test_невисокосний_вересень_той_самий(self):
        self.assertEqual(self._д("2023-09-20"), 263)
        self.assertEqual(self._д("2025-09-20"), 263)

    def test_високосний_і_невисокосний_дають_однакову_добу(self):
        for місяць_день in ("03-01", "09-20", "12-31"):
            self.assertEqual(self._д("2024-" + місяць_день),
                             self._д("2023-" + місяць_день),
                             "доба %s розійшлась між роками" % місяць_день)

    def test_відлік_збігається_з_парою_коридору(self):
        from app.core import звіт_дані as ЗД
        from app.core.напрями import дані as НД

        self.assertEqual(self._д("2024-09-20"), ЗД._день_пари([9, 20]))
        self.assertEqual(self._д("2024-09-20"), НД._день_пари([9, 20]))

    def test_межа_лютого(self):
        self.assertEqual(self._д("2024-02-28"), 59)
        self.assertEqual(self._д("2024-03-01"), 60)

    def test_непридатна_дата_не_стає_числом(self):
        for погано in (None, "", "2024-13-01", "хрінь"):
            self.assertIsNone(self._д(погано))


# ── K · P0-C · СУВОРІ ГРОШІ НЕ ДУБЛЮЮТЬСЯ ────────────────────────────────

def _напрям_із_бронею(ключ, тонни, claim):
    """Мінімальний напрям із суворою бронею — для адверсарного стенду."""
    return {
        "direction_key": ключ, "crop": КУЛЬТУРА, "season": СЕЗОН,
        "assessment_direction": "LIMITING",
        "strict_historical_attributions": [{
            "cause_id": "cause.%s" % ключ, "effect_claim_id": claim,
            "booked_physical_loss_t_ha": тонни}],
        "effect_estimates": [], "conditional_scenarios": [],
        "missing_model_reasons": [],
    }


class СуворіГрошіНеДублюються(unittest.TestCase):
    """РЕГРЕСІЯ · ДВІ. Спершу `_суворе` брало УСЮ сезонну суворо
    атрибутовану суму на КОЖЕН напрям, у якого є бронь. Потім кожна
    частка округлювалась HALF_UP НЕЗАЛЕЖНО, і сума часток могла не
    зійтися з підсумком леджера на копійку — а локальна перевірка «не
    більше за конверт» цього не бачила. Обидва випадки тут.
    """

    ВОРОТА = ГР.ворота_ціни(ЦІНА, КУЛЬТУРА)
    ЗНАК = {"shortfall_t_ha": 1.6, "outperformance_t_ha": 0.0,
            "reference_t_ha": 5.0, "actual_yield_t_ha": 3.4}

    def _контекст(self, тонни, сума):
        гроші = {"state": ГР.ОЦІНЕНО,
                 "strict_attributed_value_uah_per_ha": сума,
                 "physical_shortfall_t_ha": 1.6}
        атриб = {"strict_attributed_t_ha": тонни,
                 "physical_shortfall_t_ha": 1.6}
        return гроші, атриб

    def _заголовки(self, напрями, тонни, сума):
        """Заголовки ВСІХ напрямів, зведені одним сезонним розподілом."""
        гроші, атриб = self._контекст(тонни, сума)
        розподіл = ФН.розподіл_суворих(напрями, сезонні_гроші=гроші,
                                       ворота=self.ВОРОТА, атрибуція=атриб)
        return {н["direction_key"]: ФН.заголовок(
            н, знак=self.ЗНАК, сезонні_гроші=гроші, ворота=self.ВОРОТА,
            атрибуція=атриб, розподіл=розподіл)["primary"] for н in напрями}

    # ── повна сума не показується двічі ──────────────────────────────────
    def test_дві_брони_не_показують_повну_суму_кожна(self):
        з = self._заголовки([_напрям_із_бронею("water", 0.4, "C1"),
                             _напрям_із_бронею("nutrition", 0.6, "C2")],
                            1.0, "7500.00")
        суми = [з["water"]["uah_per_ha"], з["nutrition"]["uah_per_ha"]]
        self.assertNotIn(
            "-7500.00", суми,
            "напрям показав ПОВНУ сезонну суворо атрибутовану суму")
        self.assertEqual(з["water"]["uah_per_ha"], "-3000.00")
        self.assertEqual(з["nutrition"]["uah_per_ha"], "-4500.00")

    def test_частки_сходяться_в_сезонну_суму_точно(self):
        з = self._заголовки([_напрям_із_бронею("water", 0.4, "C1"),
                             _напрям_із_бронею("nutrition", 0.6, "C2")],
                            1.0, "7500.00")
        сума = sum(abs(float(в["uah_per_ha"])) for в in з.values())
        self.assertEqual("%.2f" % сума, "7500.00")

    def test_частка_позначена_часткою_а_не_єдиним_власником(self):
        з = self._заголовки([_напрям_із_бронею("water", 0.4, "C1"),
                             _напрям_із_бронею("nutrition", 0.6, "C2")],
                            1.0, "7500.00")["water"]
        self.assertTrue(з["is_a_share_of_the_season_strict_total"])
        self.assertFalse(з["single_money_owner"])
        self.assertEqual(з["allocation"],
                         "SHARE_VALUED_AT_THE_SAME_LEDGER_PRICE")
        self.assertEqual(з["reconciliation"]["season_strict_total_t_ha"], 1.0)
        self.assertEqual(
            з["reconciliation"]["exact_reconciliation_required_uah"], "0.00")

    # ── R2-2 · КОПІЙКА ОКРУГЛЕННЯ ────────────────────────────────────────
    def test_непарна_копійка_не_дає_розходження(self):
        """0.1234567 т/га двічі: кожна HALF_UP дала б 925.93, сума
        1851.86, а підсумок леджера для 0.2469134 — 1851.85."""
        тонни = 0.1234567
        з = self._заголовки([_напрям_із_бронею("water", тонни, "C1"),
                             _напрям_із_бронею("nutrition", тонни, "C2")],
                            тонни * 2, "1851.85")
        for ключ, в in з.items():
            self.assertEqual(в["state"], ФН.НЕ_ПОРАХОВАНО,
                             "напрям %s показав суму, що не зводиться" % ключ)
            self.assertIsNone(в["uah_per_ha"])
            self.assertEqual(в["why_not_calculated"],
                             ФН.ОКРУГЛЕННЯ_НЕ_СХОДИТЬСЯ)
            self.assertTrue(в["physical_estimate_preserved"])

    def test_жодна_прийнята_розбивка_не_має_розходження(self):
        """Прийнято — означає рівно 0.00 грн різниці."""
        for тонни, підсумок in ((0.4, "7500.00"), (0.25, "3750.00"),
                                (0.1234567, "1851.85"), (0.33, "4950.00")):
            напрями = [_напрям_із_бронею("water", тонни, "C1"),
                       _напрям_із_бронею("nutrition", тонни, "C2")]
            з = self._заголовки(напрями, тонни * 2, підсумок)
            прийняті = [в for в in з.values() if в["state"] == ФН.ОЦІНЕНО]
            if not прийняті:
                continue
            сума = sum(abs(float(в["uah_per_ha"])) for в in прийняті)
            self.assertEqual("%.2f" % сума, "%.2f" % float(підсумок),
                             "розбивка для %s не зводиться" % тонни)

    # ── R2-2 · ОДИН CLAIM — ОДИН ВЛАСНИК ─────────────────────────────────
    def test_той_самий_claim_у_двох_напрямах_числа_не_дає(self):
        з = self._заголовки(
            [_напрям_із_бронею("water", 0.4, "ТОЙ-САМИЙ"),
             _напрям_із_бронею("nutrition", 0.6, "ТОЙ-САМИЙ")],
            1.0, "7500.00")
        for ключ, в in з.items():
            self.assertEqual(в["state"], ФН.НЕ_ПОРАХОВАНО)
            self.assertIsNone(в["uah_per_ha"])
            self.assertEqual(в["why_not_calculated"], ФН.ДУБЛЬ_CLAIM)
            self.assertTrue(в["physical_estimate_preserved"])

    # ── межові випадки ───────────────────────────────────────────────────
    def test_єдиний_власник_бере_суму_леджера_дослівно(self):
        з = self._заголовки([_напрям_із_бронею("water", 1.0, "C1")],
                            1.0, "7500.00")["water"]
        self.assertEqual(з["allocation"], "SOLE_OWNER_EXACT_LEDGER_VALUE")
        self.assertTrue(з["single_money_owner"])
        self.assertEqual(з["uah_per_ha"], "-7500.00")
        self.assertFalse(з["reconciliation"]["season_total_recomputed_here"])

    def test_єдиний_власник_непарного_підсумку_теж_дослівно(self):
        """Один власник НЕ перераховується, тому копійка не зʼїжджає."""
        з = self._заголовки([_напрям_із_бронею("water", 0.2469134, "C1")],
                            0.2469134, "1851.85")["water"]
        self.assertEqual(з["uah_per_ha"], "-1851.85")
        self.assertEqual(з["allocation"], "SOLE_OWNER_EXACT_LEDGER_VALUE")

    def test_бронь_більша_за_конверт_числа_не_дає(self):
        з = self._заголовки([_напрям_із_бронею("water", 1.4, "C1")],
                            1.0, "7500.00")["water"]
        self.assertEqual(з["state"], ФН.НЕ_ПОРАХОВАНО)
        self.assertIsNone(з["uah_per_ha"])
        self.assertEqual(з["why_not_calculated"], ФН.БЕЗ_РОЗПОДІЛУ)

    def test_контракт_забороняє_дубль(self):
        с = ФН.специфікація()
        self.assertFalse(
            с["two_directions_may_each_show_the_full_season_strict_total"])
        self.assertTrue(с["strict_breakdown_reconciles_exactly_or_is_blocked"])
        self.assertFalse(с["rounding_remainder_written_onto_a_cause"])



# ── L · P0-D · КЕШ І ЗАСТОСОВНІСТЬ КОНФІГУРАЦІЇ ──────────────────────────

class КонфігураціяВКеші(unittest.TestCase):
    """РЕГРЕСІЯ. Відпечаток кешу рахував лише ціни, тому правка або
    підтвердження коридору на запущеному сервері лишались невидимими.
    """

    def _тека_з_конфігом(self, тека, культури):
        import json

        шлях = pathlib.Path(тека, *НД.ШЛЯХ_КОНФІГУ_КУЛЬТУР)
        шлях.parent.mkdir(parents=True, exist_ok=True)
        шлях.write_text(json.dumps({"зона": "A", "культури": культури},
                                   ensure_ascii=False), encoding="utf-8")
        return шлях

    def test_відпечаток_моделей_реагує_на_зміну_коридору(self):
        import tempfile

        from app.core.напрями import api as АПІ

        with tempfile.TemporaryDirectory() as тека:
            self._тека_з_конфігом(тека, [])
            до = АПІ._відпечаток_моделей(тека)
            self._тека_з_конфігом(тека, [
                {"назва": КУЛЬТУРА, "коридор": {"з": [9, 5], "по": [9, 20]}}])
            після = АПІ._відпечаток_моделей(тека)
        self.assertNotEqual(до, після,
                            "зміна коридору не зсунула відпечаток моделей")

    def test_провенанс_ціни_не_змішаний_із_конфігурацією(self):
        """Відпечаток ціни лишається провенансом таблиці цін для читача."""
        import tempfile

        from app.core.напрями import api as АПІ
        from app.core.напрями import гроші as ГР

        with tempfile.TemporaryDirectory() as тека:
            self._тека_з_конфігом(тека, [])
            self.assertEqual(АПІ._відпечаток_джерел(тека, "SYN"),
                             ГР.відпечаток_джерел(тека, "SYN"))

    def test_запис_кешу_зі_старою_конфігурацією_не_віддається(self):
        """Правка коридору на ЗАПУЩЕНОМУ сервері не лишається невидимою."""
        import tempfile

        from app.core.напрями import api as АПІ

        with tempfile.TemporaryDirectory() as тека:
            self._тека_з_конфігом(тека, [])
            АПІ.скинути_кеш()
            ключ = (тека, "SYN", АПІ._відпечаток_джерел(тека, "SYN"))
            запис = {"farm": "SYN", "snapshot": "s1",
                     "source_fingerprint": ключ[2],
                     "model_config_fingerprint": АПІ._відпечаток_моделей(тека),
                     "summary": {"deep_profile_fields": 0},
                     "by_private_id": {}, "masks": {}, "fields": {},
                     "by_mask": {}, "contract": {}}
            with АПІ._ЗАМОК:
                АПІ._КЕШ[ключ] = запис
            # Агроном підтвердив коридор, сервер не перезапускали.
            self._тека_з_конфігом(тека, [
                {"назва": КУЛЬТУРА, "коридор": {"з": [9, 5], "по": [9, 20]}}])
            новий = АПІ._відпечаток_моделей(тека)
            self.assertNotEqual(запис["model_config_fingerprint"], новий)
            with АПІ._ЗАМОК:
                збережений = АПІ._КЕШ.get(ключ)
            # Той самий ключ, але запис уже НЕ свіжий за конфігурацією.
            self.assertIsNotNone(збережений)
            self.assertNotEqual(збережений["model_config_fingerprint"], новий)
            АПІ.скинути_кеш()

    def test_контракт_не_несе_назв_культур_іншого_господарства(self):
        """РЕГРЕСІЯ. Контракт їде в payload КОЖНОГО поля, і статичний
        перелік українських назв культур у ньому читався сторожею
        ізоляції як перетік даних іншого господарства."""
        import json

        текст = json.dumps(ВД.специфікація(), ensure_ascii=False)
        for назва in (list(ВД.R1_БОБОВИЙ_ПІДТРИМАНІ)
                      + list(ВД.R1_БОБОВИЙ_НЕЗНАЧУЩІ)
                      + list(ВД.R2_КУЛЬТУРИ)):
            self.assertNotIn(назва, текст,
                             "контракт несе назву культури %s" % назва)

    def test_назва_зони_сама_не_доводить_застосовності(self):
        д = дані()
        к = д.коридор_сівби(КУЛЬТУРА)
        self.assertFalse(к["zone_name_alone_establishes_applicability"])
        self.assertTrue(к["applicability_basis"])


# ── L2 · R2-1 · ЗАСТОСОВНІСТЬ СПІЛЬНОЇ КОНФІГУРАЦІЇ ──────────────────────

class ЗастосовністьДоГосподарства(unittest.TestCase):
    """РЕГРЕСІЯ. `конфігурація_культур` читала ОДИН спільний файл конвеєра
    й писала `applies_to_farm` із САМОГО ЗАПИТУ, а `коридор_сівби`
    звіряла цю ж анотацію з тим самим `farm`. Перевірка була тавтологією:
    два різні господарства під одним коренем — зокрема з інших
    кліматичних зон — обидва отримували ту саму конфігурацію і
    виглядали так, ніби регіональна застосовність доведена.

    Тут викликається СПРАВЖНІЙ завантажувач на двох господарствах.
    """

    СПІЛЬНА = [{"назва": КУЛЬТУРА, "ключ": "пшениця_озима",
                "група": "озимі", "коридор": {"з": [9, 5], "по": [9, 20]},
                "потреба_тепла_до_зими_C": 300}]

    def _корінь(self, тека, паспорти, власна=None):
        import json

        корінь = pathlib.Path(тека)
        спільний = корінь / pathlib.Path(*НД.ШЛЯХ_КОНФІГУ_КУЛЬТУР)
        спільний.parent.mkdir(parents=True, exist_ok=True)
        спільний.write_text(json.dumps(
            {"зона": "Лісостеп · зона конвеєра", "статус": "позиція агронома",
             "культури": self.СПІЛЬНА}, ensure_ascii=False), encoding="utf-8")
        for імʼя, паспорт in паспорти.items():
            тека_г = корінь / імʼя
            тека_г.mkdir(parents=True, exist_ok=True)
            if паспорт is not None:
                (тека_г / НД.ПАСПОРТ_ГОСПОДАРСТВА).write_text(
                    json.dumps(паспорт, ensure_ascii=False), encoding="utf-8")
            if власна and імʼя in власна:
                (тека_г / НД.ШЛЯХ_КОНФІГУ_КУЛЬТУР[-1]).write_text(
                    json.dumps(власна[імʼя], ensure_ascii=False),
                    encoding="utf-8")
        return str(корінь)

    def test_дві_фірми_під_одним_коренем_не_рівні_за_застосовністю(self):
        import tempfile

        токен = НД._токен_конвеєра()
        with tempfile.TemporaryDirectory() as тека:
            корінь = self._корінь(тека, {
                # Паспорт САМ називає конвеєр, у параметрах якого лежить
                # спільна конфігурація.
                "СВОЯ": {"назва": "СВОЯ", "компас": "звіт-%s" % токен,
                         "джерело_зрізу": "%s_база · зріз 2026" % токен},
                # Інша кліматична зона, свого паспорта про конвеєр немає.
                "ЧУЖА_ЗОНА": {"назва": "ЧУЖА_ЗОНА", "компас": "звіт-степ",
                              "джерело_зрізу": "СТЕП_база · зріз 2026"},
            })
            своя = НД.конфігурація_культур(корінь, "СВОЯ")
            чужа = НД.конфігурація_культур(корінь, "ЧУЖА_ЗОНА")
        self.assertTrue(своя["applicability_verified"])
        self.assertEqual(своя["applicability"], НД.ЗАСТОСОВНІСТЬ_ПАСПОРТ)
        self.assertFalse(чужа["applicability_verified"])
        self.assertEqual(чужа["applicability"],
                         НД.ЗАСТОСОВНІСТЬ_НЕ_ДОВЕДЕНА)
        self.assertNotEqual(своя["applicability"], чужа["applicability"])

    def test_недоведена_застосовність_коридору_не_дає(self):
        import tempfile

        with tempfile.TemporaryDirectory() as тека:
            корінь = self._корінь(тека, {"ЧУЖА_ЗОНА": {"назва": "ЧУЖА_ЗОНА"}})
            конф = НД.конфігурація_культур(корінь, "ЧУЖА_ЗОНА")
        д = дані(конфіг=конф)
        self.assertIsNone(д.коридор_сівби(КУЛЬТУРА))
        стан = д.застосовність_коридору()
        self.assertFalse(стан["applicability_verified"])
        self.assertEqual(стан["applicability"], НД.ЗАСТОСОВНІСТЬ_НЕ_ДОВЕДЕНА)

    def test_без_коридору_немає_і_проспективної_гривні(self):
        import tempfile

        with tempfile.TemporaryDirectory() as тека:
            корінь = self._корінь(тека, {"ЧУЖА_ЗОНА": {"назва": "ЧУЖА_ЗОНА"}})
            конф = НД.конфігурація_культур(корінь, "ЧУЖА_ЗОНА")
        н = напрям(сезон(конфіг=конф), "sowing")
        self.assertFalse(н["conditional_scenarios"])
        self.assertNotEqual(н["monetary_headline"]["primary"]["state"],
                            ФН.ОЦІНЕНО)
        причини = [п.get("applicability") for п in н["missing_model_reasons"]
                   if isinstance(п, dict) and п.get("applicability")]
        self.assertTrue(причини, "напрям не сказав, що застосовність не доведена")

    def test_власна_конфігурація_господарства_застосовна(self):
        import tempfile

        with tempfile.TemporaryDirectory() as тека:
            корінь = self._корінь(
                тека, {"ЧУЖА_ЗОНА": {"назва": "ЧУЖА_ЗОНА"}},
                власна={"ЧУЖА_ЗОНА": {
                    "зона": "Степ · власна", "культури": self.СПІЛЬНА}})
            конф = НД.конфігурація_культур(корінь, "ЧУЖА_ЗОНА")
        self.assertTrue(конф["applicability_verified"])
        self.assertEqual(конф["applicability"], НД.ЗАСТОСОВНІСТЬ_ВЛАСНА)
        self.assertTrue(конф["config_is_farm_scoped"])
        self.assertEqual(конф["zone"], "Степ · власна")

    def test_анотація_запитом_не_є_застосовністю(self):
        import tempfile

        with tempfile.TemporaryDirectory() as тека:
            корінь = self._корінь(тека, {"ЧУЖА_ЗОНА": {"назва": "ЧУЖА_ЗОНА"}})
            конф = НД.конфігурація_культур(корінь, "ЧУЖА_ЗОНА")
        self.assertTrue(конф["annotating_the_requested_farm_is_not_applicability"])
        self.assertEqual(конф["requested_for_farm"], "ЧУЖА_ЗОНА")
        self.assertFalse(конф["applicability_verified"])


# ── M · P0-E · ВИВЕДЕНА ДОБА НЕ СТАЄ ОПЕРАЦІЄЮ ───────────────────────────

class ВиведенаДобаНеЗапис(unittest.TestCase):
    """РЕГРЕСІЯ. Без журналу доба бралась із погодного вікна, і будь-який
    незнайомий рядок джерела ставав `ДАТА_ЗАПИС`: виведена величина
    методу вдавала задокументовану операцію господарства й оцінювалась
    у гривні.
    """

    def _сівба_без_журналу(self):
        д = дані()
        д.журнал = {}
        return напрям(Е3.сезон_поля(ЦІЛЬ, д), "sowing")

    def test_без_журналу_доба_не_факт(self):
        from app.core import звіт_дані as ЗД

        с = self._сівба_без_журналу()["observations"][0]
        self.assertEqual(с["sowing_date_provenance_state"],
                         ЗД.ДАТА_ПОХІДНА_ПОГОДА)
        self.assertFalse(с["sowing_date_is_recorded_fact"])
        self.assertFalse(с["sowing_date_is_a_primary_record"])

    def test_без_журналу_гривні_не_зʼявляється(self):
        н = self._сівба_без_журналу()
        self.assertFalse(н["conditional_scenarios"])
        п = н["monetary_headline"]["primary"]
        self.assertNotEqual(п["state"], ФН.ОЦІНЕНО)
        відгук = н["quantities"]["sowing_response_model"]
        self.assertFalse(відгук["applicable"])
        self.assertEqual(відгук["blocked_reason"], ВД.ДАТА_НЕ_ЗАПИС)

    def test_похідна_доба_не_рахується_в_статистику_строку(self):
        from app.core import звіт_дані as ЗД

        self.assertNotIn(ЗД.ДАТА_ПОХІДНА_ПОГОДА, ЗД.ДАТИ_ДЛЯ_СТАТИСТИКИ)

    def test_незнайоме_джерело_журналу_лишається_записом(self):
        """«З таблиці» — справжній запис, і він НЕ стає оціненим."""
        с = напрям(сезон(джерело="з таблиці"), "sowing")["observations"][0]
        self.assertTrue(с["sowing_date_is_a_primary_record"])


# ── N · P1-F · КЛАС ПЕРЕНОСНОСТІ ─────────────────────────────────────────

class КласПереносності(unittest.TestCase):

    def test_пшениця_й_ріпак_це_перенос_між_регіонами(self):
        for культура in ("Пшениця озима", "Ріпак озимий"):
            self.assertEqual(ВД.R2_КУЛЬТУРИ[культура]["class"],
                             ВД.КЛАС_ІНШИЙ_РЕГІОН)

    def test_жито_це_пошукова_проба_а_не_сумісний_результат(self):
        запис = ВД.R2_КУЛЬТУРИ["Жито озиме"]
        self.assertEqual(запис["class"], ВД.КЛАС_ПОШУКОВИЙ)
        self.assertEqual(запис["fractions"]["low"], 0.0)
        джерело = запис["source"]
        self.assertFalse(джерело["supports_a_causal_response"])
        self.assertEqual(джерело["borrowed_from"], ВД.R2_ПШЕНИЦЯ["doi"])

    def test_контрдоказ_для_жита_записаний(self):
        найближче = ВД.R2_ЖИТО["nearest_rye_evidence"]
        self.assertEqual(найближче["doi"], "10.1080/03650340.2017.1319048")
        self.assertIn("stability", найближче["what_it_actually_reports"])
        self.assertTrue(найближче["why_it_does_not_support_a_rye_penalty"])

    def test_правильний_doi_пшениці(self):
        self.assertEqual(ВД.R2_ПШЕНИЦЯ["doi"], "10.1016/j.eja.2020.126120")
        self.assertEqual(ВД.R2_ПШЕНИЦЯ["publication"],
                         "European Journal of Agronomy")

    def test_клас_їде_в_грошовий_заголовок(self):
        п = напрям(сезон(), "sowing")["monetary_headline"]["primary"]
        self.assertEqual(п["money_type"], ФН.ТИП_ПРОСПЕКТИВНИЙ)
        self.assertIn(п["response_class"], ВД.КЛАСИ)
        self.assertFalse(п["is_execution_ready"])
        self.assertFalse(п["is_an_approved_farm_optimum"])
        self.assertTrue(п["requires_owner_method_approval_before_execution"])

    def test_непідтверджений_коридор_не_виглядає_оптимумом(self):
        сцен = напрям(сезон(), "sowing")["conditional_scenarios"][0]
        self.assertFalse(сцен["corridor_is_an_approved_farm_optimum"])
        self.assertFalse(сцен["uncertainty"][
            "corridor_confirmed_by_the_farm_chief_agronomist"])


# ── O · P1-G · БАЗА Є ЗВОРОТНОЮ ПРОЄКЦІЄЮ ────────────────────────────────

class БазаНеПрогноз(unittest.TestCase):

    def test_база_сценарію_названа_й_перевірювана(self):
        for ключ, кв in (("sowing", {}),
                         ("rotation", {"попередники": [КУЛЬТУРА, КУЛЬТУРА,
                                                       "Соя"]})):
            сцен = напрям(сезон(**кв), ключ)["conditional_scenarios"][0]
            self.assertEqual(сцен["baseline_basis"],
                             "RETROSPECTIVE_YIELD_PROXY")
            self.assertIsNotNone(сцен["baseline_yield_t_ha"])
            self.assertIn(str(СЕЗОН), сцен["baseline_provenance"])
            self.assertFalse(сцен["baseline_is_an_expected_yield_forecast"])

    def test_дельта_перевіряється_з_бази_через_api(self):
        """ΔY відтворюється з payload — за ЗНАМЕННИКОМ ДЖЕРЕЛА."""
        сцен = напрям(сезон(), "sowing")["conditional_scenarios"][0]
        н = сцен["uncertainty"]
        доля = (н["response_fraction_per_day"]["central"]
                * н["delay_days_used_for_valuation"])
        база = сцен["baseline_yield_t_ha"]
        очікувано = база * доля / (1.0 - доля)
        self.assertAlmostEqual(сцен["conditional_delta_y"], очікувано,
                               places=6)
        # Консервативна зворотна проєкція МЕНША — і це видно з payload.
        self.assertLess(н["conservative_proxy_t_ha"]["central"],
                        сцен["conditional_delta_y"])

    def test_база_їде_в_заголовок(self):
        п = напрям(сезон(), "sowing")["monetary_headline"]["primary"]
        self.assertEqual(п["baseline_basis"], "RETROSPECTIVE_YIELD_PROXY")
        self.assertFalse(п["baseline_is_an_expected_yield_forecast"])

    def test_ротація_каже_про_компроміс_сівозміни(self):
        сцен = напрям(сезон(попередники=[КУЛЬТУРА, КУЛЬТУРА, "Соя"]),
                      "rotation")["conditional_scenarios"][0]
        self.assertTrue(сцен["multi_year_crop_mix_tradeoff"])
        self.assertTrue(ВД.специфікація()["baseline_basis"])
        self.assertFalse(
            ВД.специфікація()["baseline_is_an_expected_yield_forecast"])


# ── P · R2-3 · БЕЗ ЗАГЛЯДАННЯ В МАЙБУТНЄ ─────────────────────────────────

class БезЗагляданняВМайбутнє(unittest.TestCase):
    """РЕГРЕСІЯ. `бобові_в_ротації` дивився в УСЮ історію поля, включно з
    сезонами ПІСЛЯ оцінюваного. Соя, вперше посіяна у 2025-му, давала
    сезону 2022 «сумісну з джерелом» бобову альтернативу, якої в
    контексті рішення 2022 року не існувало.
    """

    def _дані(self, роки_сої):
        # Попередники БЕЗ бобових: інакше горох зі стандартного стенду
        # сам дає бобову альтернативу, і відсічка не перевіряється.
        д = дані(попередники=["Соняшник", "Кукурудза на зерно", "Пшениця озима"])
        рядки = [{"field": ПОЛЕ, "crop": КУЛЬТУРА, "season": СЕЗОН,
                  "yield_c_ha": 40.0}]
        for рік in роки_сої:
            рядки.append({"field": ПОЛЕ, "crop": "Соя", "season": рік,
                          "yield_c_ha": 25.0})
        д.контекст._рядки = рядки
        return д

    def test_соя_після_цільового_сезону_не_дає_бобової_альтернативи(self):
        д = self._дані([СЕЗОН + 2])
        self.assertEqual(д.бобові_в_ротації(ПОЛЕ, до_сезону=СЕЗОН), [])

    def test_соя_до_цільового_сезону_дає_бобову_альтернативу(self):
        д = self._дані([СЕЗОН - 2])
        self.assertEqual(д.бобові_в_ротації(ПОЛЕ, до_сезону=СЕЗОН), ["Соя"])

    def test_соя_у_самому_цільовому_сезоні_не_рахується(self):
        """Відсічка СУВОРА: той самий сезон не є попередником."""
        д = self._дані([СЕЗОН])
        self.assertEqual(д.бобові_в_ротації(ПОЛЕ, до_сезону=СЕЗОН), [])

    def test_майбутня_соя_не_робить_сценарій_сумісним_із_джерелом(self):
        """Цільовий сезон 2023, соя вперше у 2025 — не SOURCE_COMPATIBLE."""
        д = self._дані([СЕЗОН + 2])
        д.контекст.ознаки_сезонів[(ПОЛЕ, СЕЗОН)]["predecessors"] = [
            КУЛЬТУРА, КУЛЬТУРА, "Соняшник"]
        відгук = ВД.ротація_відгук(
            КУЛЬТУРА, 3, 4.0,
            бобові_в_ротації=д.бобові_в_ротації(ПОЛЕ, до_сезону=СЕЗОН))
        self.assertNotEqual(відгук["response_class"], ВД.КЛАС_СУМІСНИЙ)
        self.assertFalse(відгук["legume_contrast_applied"])
        self.assertEqual(відгук["source"]["doi"], ВД.R1_МОНОКУЛЬТУРА["doi"])

    def test_без_відсічки_була_б_інша_відповідь(self):
        """Доказ, що відсічка справді працює, а не просто немає сої."""
        д = self._дані([СЕЗОН + 2])
        self.assertEqual(д.бобові_в_ротації(ПОЛЕ), ["Соя"])
        self.assertEqual(д.бобові_в_ротації(ПОЛЕ, до_сезону=СЕЗОН), [])

    def test_попередник_рахується_за_кроком_назад(self):
        """Попередники перелічені від найсвіжішого: крок 1 — сезон перед."""
        д = дані(попередники=["Соя", "Соняшник", "Кукурудза на зерно"])
        self.assertEqual(д.бобові_в_ротації(ПОЛЕ, до_сезону=СЕЗОН), ["Соя"])


# ── Q · R2-4 · СТРАТ — ЦЕ ПРИПУЩЕННЯ, НЕ ВСТАНОВЛЕНА КАТЕГОРІЯ ──────────

class СтратЯкПрипущення(unittest.TestCase):

    def test_належність_до_страту_не_доведена(self):
        п = ВД.R1_БОБОВИЙ_ПІДСТАВИ
        self.assertFalse(п["stratum_membership_verified"])
        self.assertTrue(п["stratum_membership_why"])
        self.assertIn("ASSUMPTION", п["central"])

    def test_страт_не_названий_встановленою_категорією(self):
        """Старе формулювання «господарство попадає в страт» прибрано."""
        п = ВД.R1_БОБОВИЙ_ПІДСТАВИ
        self.assertNotIn("the stratum this", п["central"])
        self.assertNotIn("falls in", п["central"])

    def test_сумісний_клас_означає_контраст_а_не_величину(self):
        чому = ВД.КЛАС_ЧОМУ[ВД.КЛАС_СУМІСНИЙ]
        self.assertIn("CONTRAST", чому)
        self.assertIn("does NOT mean the magnitude is validated", чому)

    def test_азотна_й_різноманітна_залежність_названі(self):
        self.assertIn("nitrogen", ВД.R1_БОБОВИЙ_ПІДСТАВИ[
            "stratum_membership_why"])
        self.assertIn("diversity", ВД.R1_БОБОВИЙ_ПІДСТАВИ[
            "stratum_membership_why"])


# ── R · R2-5 · ЗНАМЕННИК ВІДГУКУ СІВБИ ───────────────────────────────────

class ЗнаменникСівби(unittest.TestCase):
    """РЕГРЕСІЯ. `ΔY = факт × p × d` брало відсоток від урожаю
    ЗАПІЗНЕНОГО сезону, а джерела рахують втрату відносно врожаю
    ОПТИМАЛЬНОГО строку. Відновлення занижувалось.
    """

    КОРИДОР = КОНФІГ["crops"][КУЛЬТУРА]

    def _відгук(self, діб, база=4.0, культура=КУЛЬТУРА):
        return ВД.сівба_відгук(культура, діб, база,
                               дата_це_первинний_запис=True,
                               коридор=self.КОРИДОР)

    def test_десять_діб_відновлення_за_знаменником_джерела(self):
        в = self._відгук(10)
        self.assertTrue(в["applicable"])
        доля = 0.010 * 10
        self.assertAlmostEqual(в["central_delta_y_t_ha"],
                               4.0 * доля / (1 - доля), places=6)

    def test_консервативна_проєкція_менша_за_відновлення(self):
        в = self._відгук(10)
        self.assertLess(в["conservative_proxy_t_ha"]["central"],
                        в["central_delta_y_t_ha"])
        self.assertAlmostEqual(в["conservative_proxy_t_ha"]["central"],
                               4.0 * 0.010 * 10, places=6)

    def test_стара_формула_більше_не_центральна(self):
        в = self._відгук(10)
        self.assertNotAlmostEqual(в["central_delta_y_t_ha"], 4.0 * 0.010 * 10,
                                  places=6)

    def test_знаменник_кожного_джерела_оголошений(self):
        for культура, запис in ВД.R2_КУЛЬТУРИ.items():
            self.assertTrue(запис["source"].get("relative_to"),
                            "джерело для %s не каже знаменника" % культура)
        в = self._відгук(10)
        self.assertTrue(в["source_relative_to"])
        self.assertFalse(в["denominator"][
            "proxy_is_the_recovered_experimental_loss"])

    def test_абсолютний_нахил_ріпаку_записаний(self):
        к = ВД.R2_РІПАК["reported_quantities"]
        self.assertEqual(к["absolute_site_slope_kg_ha_per_day"], 68.9)
        self.assertEqual(к["loss_per_day_of_delay"], 0.015)

    def test_інверсія_поза_межею_числа_не_дає(self):
        """p*d >= межі — оптимум розходиться, числа немає."""
        межа = ВД.R2_МЕЖА_ІНВЕРСІЇ
        частка = ВД.R2_КУЛЬТУРИ["Ріпак озимий"]["fractions"]["central"]
        діб = межа / частка + 5
        в = ВД.сівба_відгук("Ріпак озимий", діб, 4.0,
                            дата_це_первинний_запис=True,
                            коридор=self.КОРИДОР)
        if в["applicable"]:
            # Обрізання затримки могло втримати долю в межах — тоді
            # перевіряємо саму межу напряму.
            self.assertLess(
                частка * в["delay_days_used_for_valuation"], межа)
        else:
            self.assertEqual(в["blocked_reason"], ВД.ІНВЕРСІЯ_ПОЗА_МЕЖЕЮ)
            self.assertTrue(в["conservative_proxy_t_ha"])

    def test_межа_інверсії_оголошена_як_межа_а_не_біологія(self):
        з = ВД.R2_ЗНАМЕННИК
        self.assertEqual(з["inversion_limit_p_times_d"], ВД.R2_МЕЖА_ІНВЕРСІЇ)
        self.assertTrue(з["inversion_limit_why"])


# ── S · ПОШУКОВА ПРОБА НЕ СТАЄ ЗЕЛЕНИМ ЗАГОЛОВКОМ ───────────────────────

class ПошуковаПробаНеЗеленийЗаголовок(unittest.TestCase):
    """Owner дозволив умовні орієнтири в грн/га. Умова — щоб більша
    пошукова сума не витісняла сумісний із джерелом сценарій і щоб
    пошуковий заголовок не читався як підтверджений.
    """

    def _напрям(self, *класи_й_суми):
        сцен = []
        for клас, грн in класи_й_суми:
            сцен.append({"action_id": "action.x", "response_class": клас,
                         "conditional_delta_y": 0.5,
                         "preplanning_gross_uah_per_ha": грн,
                         "baseline_yield_t_ha": 4.0,
                         "uncertainty": {"interval_t_ha": {"low": 0.1,
                                                           "central": 0.5,
                                                           "high": 0.9}}})
        return {"direction_key": "rotation", "crop": КУЛЬТУРА,
                "season": СЕЗОН, "assessment_direction": "LIMITING",
                "conditional_scenarios": сцен, "effect_estimates": [],
                "strict_historical_attributions": [],
                "missing_model_reasons": []}

    def test_більша_пошукова_сума_не_витісняє_сумісну(self):
        п = ФН.заголовок(self._напрям(
            ("CROSS_CROP_OR_POOLED_EXPLORATORY", "9000.00"),
            ("SOURCE_COMPATIBLE", "1000.00")))["primary"]
        self.assertEqual(п["response_class"], "SOURCE_COMPATIBLE")
        self.assertEqual(п["uah_per_ha"], "1000.00")
        self.assertFalse(п["headline_is_exploratory_only"])

    def test_пошуковий_заголовок_позначений_пошуковим(self):
        п = ФН.заголовок(self._напрям(
            ("CROSS_CROP_OR_POOLED_EXPLORATORY", "9000.00")))["primary"]
        self.assertTrue(п["headline_is_exploratory_only"])
        self.assertFalse(п["is_equivalent_to_a_source_compatible_estimate"])
        self.assertTrue(п["uncertainty_is_high"])
        self.assertFalse(п["is_execution_ready"])

    def test_заголовок_несе_діапазон_а_не_лише_центр(self):
        п = ФН.заголовок(self._напрям(
            ("CROSS_REGION_TRANSFER", "5000.00")))["primary"]
        self.assertEqual(sorted(п["sensitivity_range_t_ha"]),
                         ["central", "high", "low"])
        self.assertFalse(
            п["sensitivity_is_a_statistical_prediction_interval"])

    def test_правило_вибору_оголошене(self):
        п = ФН.заголовок(self._напрям(
            ("SOURCE_COMPATIBLE", "100.00")))["primary"]
        self.assertIn("response class first", п["headline_selected_by"])


# ═════════════════════════════════════════════════════════════════════════
# G1 · НЕВИЗНАЧЕНІСТЬ ЧИТАЄТЬСЯ В ГРИВНІ, А НЕ ЛИШЕ В ТОННАХ
# ═════════════════════════════════════════════════════════════════════════


class ДіапазонУГривні(unittest.TestCase):
    """Гривня перша — отже й межі моделі мусять бути в гривні.

    РЕГРЕСІЯ, ЯКУ СТЕРЕЖЕ ЦЕЙ КЛАС. `оцінити_сценарій` оцінював лише
    ЦЕНТР, а діапазон лишався в тоннах. Екран, щоб показати межі в
    гривні, мусив би сам множити тонни на ціну — тобто стати другим
    калькулятором грошей. Тепер межі рахує той самий ціновий авторитет.
    """

    ВОРОТА = ГР.ворота_ціни(ЦІНА, КУЛЬТУРА)

    def _сценарій(self, інтервал, дельта=0.5):
        сцен = {"action_id": "action.adjust_rotation",
                "conditional_delta_y": дельта,
                "horizon": "the next season this crop returns",
                "response_class": "CROSS_CROP_OR_POOLED_EXPLORATORY"}
        if інтервал is not None:
            сцен["uncertainty"] = {"interval_t_ha": інтервал}
        return сцен

    def test_центр_діапазону_дорівнює_головній_сумі(self):
        """Один авторитет — одне число. Центр не рахується двічі."""
        о = ГР.оцінити_сценарій(
            self._сценарій({"low": 0.0, "central": 0.5, "high": 0.6}),
            self.ВОРОТА)
        self.assertEqual(о["preplanning_gross_uah_per_ha"], "3750.00")
        self.assertEqual(о["preplanning_gross_range_uah_per_ha"]["central"],
                         "3750.00")
        self.assertTrue(о["preplanning_gross_range_central_matches_headline"])

    def test_межі_рахуються_тією_самою_ціною(self):
        о = ГР.оцінити_сценарій(
            self._сценарій({"low": 0.1, "central": 0.5, "high": 0.9}),
            self.ВОРОТА)
        д = о["preplanning_gross_range_uah_per_ha"]
        self.assertEqual(д["low"], "750.00")
        self.assertEqual(д["high"], "6750.00")
        self.assertEqual(о["preplanning_price_uah_t"], "7500.0")

    def test_нульова_нижня_межа_це_число_а_не_відсутність(self):
        """Нуль — чесна відповідь моделі, і він лишається нулем."""
        о = ГР.оцінити_сценарій(
            self._сценарій({"low": 0.0, "central": 0.5, "high": 0.6}),
            self.ВОРОТА)
        self.assertEqual(о["preplanning_gross_range_uah_per_ha"]["low"],
                         "0.00")

    def test_відсутній_інтервал_не_домальовується(self):
        о = ГР.оцінити_сценарій(self._сценарій(None), self.ВОРОТА)
        self.assertIsNone(о["preplanning_gross_range_uah_per_ha"])
        self.assertEqual(о["preplanning_gross_range_state"],
                         ГР.НЕМА_ДІАПАЗОНУ)
        self.assertIn("are fabricated for it",
                      о["preplanning_gross_range_why"])
        # Головна сума при цьому лишається.
        self.assertEqual(о["preplanning_gross_uah_per_ha"], "3750.00")

    def test_непридатна_межа_лишається_null_із_причиною(self):
        """«Не порахували» і «нуль» — різні відповіді."""
        о = ГР.оцінити_сценарій(
            self._сценарій({"low": -0.2, "central": 0.5, "high": "ні"}),
            self.ВОРОТА)
        д = о["preplanning_gross_range_uah_per_ha"]
        self.assertIsNone(д["low"])
        self.assertIsNone(д["high"])
        self.assertEqual(д["central"], "3750.00")
        причини = о["preplanning_gross_range_blocked_bounds"]
        self.assertIn("negative", причини["low"])
        self.assertIn("not a number", причини["high"])

    def test_без_ціни_немає_жодної_межі_в_гривні(self):
        ворота = ГР.ворота_ціни(None, КУЛЬТУРА)
        о = ГР.оцінити_сценарій(
            self._сценарій({"low": 0.0, "central": 0.5, "high": 0.6}),
            ворота)
        self.assertIsNone(о["preplanning_gross_uah_per_ha"])
        self.assertIsNone(о["preplanning_gross_range_uah_per_ha"])
        self.assertTrue(о["physical_estimate_preserved"])

    def test_заблокований_горизонт_не_дає_меж(self):
        сцен = self._сценарій({"low": 0.0, "central": 0.5, "high": 0.6})
        сцен.pop("horizon")
        о = ГР.оцінити_сценарій(сцен, self.ВОРОТА)
        self.assertIsNone(о["preplanning_gross_range_uah_per_ha"])
        self.assertEqual(о["preplanning_state"], ГР.НЕМА_ГОРИЗОНТУ)

    def test_діапазон_не_ймовірність(self):
        о = ГР.оцінити_сценарій(
            self._сценарій({"low": 0.0, "central": 0.5, "high": 0.6}),
            self.ВОРОТА)
        self.assertFalse(о["preplanning_gross_range_is_a_probability"])
        self.assertTrue(о["ui_must_not_multiply_bounds_by_price"])
        self.assertIn("not a probability",
                      о["preplanning_gross_range_meaning"])

    def test_заголовок_несе_діапазон_у_гривні(self):
        """Шов фінансів ПЕРЕДАЄ готові межі, а не рахує свої."""
        сцен = self._сценарій({"low": 0.0, "central": 0.5, "high": 0.6})
        о = ГР.оцінити_сценарій(сцен, self.ВОРОТА)
        напрям = {"direction_key": "rotation", "crop": КУЛЬТУРА,
                  "season": СЕЗОН, "assessment_direction": "LIMITING",
                  "conditional_scenarios": [о], "effect_estimates": [],
                  "strict_historical_attributions": [],
                  "missing_model_reasons": []}
        п = ФН.заголовок(напрям)["primary"]
        self.assertEqual(п["uah_per_ha"], "3750.00")
        self.assertEqual(п["sensitivity_range_uah_per_ha"],
                         {"low": "0.00", "central": "3750.00",
                          "high": "4500.00"})
        self.assertEqual(п["sensitivity_range_uah_state"], ГР.ОЦІНЕНО)
        self.assertFalse(п["sensitivity_range_is_a_probability"])
        self.assertFalse(п["sensitivity_range_is_a_guaranteed_minimum"])
        self.assertIn("гроші.py", п["sensitivity_range_uah_computed_by"])

    def test_заголовок_без_діапазону_каже_чому(self):
        о = ГР.оцінити_сценарій(self._сценарій(None), self.ВОРОТА)
        напрям = {"direction_key": "rotation", "crop": КУЛЬТУРА,
                  "season": СЕЗОН, "assessment_direction": "LIMITING",
                  "conditional_scenarios": [о], "effect_estimates": [],
                  "strict_historical_attributions": [],
                  "missing_model_reasons": []}
        п = ФН.заголовок(напрям)["primary"]
        self.assertIsNone(п["sensitivity_range_uah_per_ha"])
        self.assertEqual(п["sensitivity_range_uah_state"], ГР.НЕМА_ДІАПАЗОНУ)
        self.assertIsNotNone(п["sensitivity_range_uah_why"])

    def test_специфікація_оголошує_здатність(self):
        с = ГР.специфікація()
        self.assertTrue(с["preplanning_gross_range_supported"])
        self.assertFalse(с["preplanning_gross_range_is_a_probability"])
        self.assertFalse(с["preplanning_gross_range_is_a_guaranteed_minimum"])
        self.assertFalse(с["preplanning_gross_range_fabricated_when_absent"])
        self.assertTrue(с["ui_must_not_multiply_bounds_by_price"])

    def test_округлення_те_саме_що_в_історичних_грошах(self):
        """Межі й центр квантуються ROUND_HALF_UP, як оголошено."""
        о = ГР.оцінити_сценарій(
            self._сценарій({"low": 0.0000005, "central": 0.0000005,
                            "high": 0.0000005}, дельта=0.0000005),
            self.ВОРОТА)
        # 0.0000005 × 7500 = 0.00375 → 0.00 за будь-якого режиму;
        # наступний крок перевіряє саме половину копійки.
        о2 = ГР.оцінити_сценарій(
            self._сценарій({"low": 0.000001, "central": 0.000001,
                            "high": 0.000001}, дельта=0.000001),
            self.ВОРОТА)
        self.assertEqual(о["preplanning_gross_uah_per_ha"], "0.00")
        # 0.000001 × 7500 = 0.0075 → HALF_UP дає 0.01, HALF_EVEN дало б 0.01
        # теж; половина копійки рівно — 0.000002 × 7500 = 0.015.
        о3 = ГР.оцінити_сценарій(
            self._сценарій({"low": 0.000002, "central": 0.000002,
                            "high": 0.000002}, дельта=0.000002),
            self.ВОРОТА)
        self.assertEqual(о2["preplanning_gross_uah_per_ha"], "0.01")
        self.assertEqual(о3["preplanning_gross_uah_per_ha"], "0.02")
        self.assertEqual(
            о3["preplanning_gross_range_uah_per_ha"]["central"], "0.02")


# ═════════════════════════════════════════════════════════════════════════
# G2 · ЗВЕДЕНИЙ ДІ — НЕ МІНІМУМ ОДНОГО ПОЛЯ
# ═════════════════════════════════════════════════════════════════════════


class ЗведенийДІНеМінімумПоля(unittest.TestCase):
    """95 % ДІ описує, де лежить СЕРЕДНЄ по 738 дослідах.

    Подане нижньою межею чутливості, воно читалось би як «навіть у
    найгіршому разі буде +16 %». Саме дослідження такого не каже: воно
    повідомляє пари культур із НЕЗНАЧУЩИМ відгуком. Отже нуль входить у
    можливі наслідки для некаліброваної пари.
    """

    def test_нижня_межа_пошукового_контрасту_нульова(self):
        self.assertEqual(ВД.R1_МОНО_ЧАСТКИ["low"], 0.0)
        підстави = ВД.R1_МОНО_ПІДСТАВИ
        self.assertIn("NO POSITIVE EFFECT", підстави["low"])
        self.assertFalse(підстави["lower_bound_is_the_published_ci_low"])
        self.assertTrue(підстави["zero_is_inside_the_decision_sensitivity"])

    def test_опублікований_ді_збережено_окремо(self):
        """Науковий факт не видаляється — він перестає бути мінімумом."""
        ді = ВД.R1_МОНО_ОПУБЛІКОВАНИЙ_ДІ
        self.assertEqual(ді["ci_low"], 0.16)
        self.assertEqual(ді["ci_high"], 0.24)
        self.assertEqual(ді["pooled_mean"], 0.20)
        self.assertIn("MEAN", ді["what_it_describes"])
        self.assertEqual(ВД.R1_МОНО_ПІДСТАВИ["published_pooled_ci"], ді)

    def test_центр_не_змінився_отже_числа_не_зникли(self):
        """Owner просив НЕ видаляти провізорні гривні. Центр той самий."""
        відгук = ВД.ротація_відгук("Соняшник", 3, 2.5)
        self.assertTrue(відгук["applicable"])
        self.assertEqual(відгук["response_class"],
                         ВД.КЛАС_ПОШУКОВИЙ)
        self.assertAlmostEqual(відгук["central_delta_y_t_ha"], 0.5, places=6)
        self.assertEqual(відгук["delta_y_t_ha"]["low"], 0.0)
        self.assertAlmostEqual(відгук["delta_y_t_ha"]["high"], 0.6, places=6)

    def test_верхня_межа_названа_порівнянням_а_не_прогнозом(self):
        self.assertIn("NOT a credible upper bound",
                      ВД.R1_МОНО_ПІДСТАВИ["high"])

    def test_пошукова_гривня_має_нульову_нижню_межу(self):
        """Наскрізно: модель → ціна → заголовок."""
        відгук = ВД.ротація_відгук("Соняшник", 3, 2.5)
        сцен = {"action_id": "action.adjust_rotation",
                "conditional_delta_y": відгук["central_delta_y_t_ha"],
                "horizon": "the next season this crop returns",
                "response_class": відгук["response_class"],
                "uncertainty": {"interval_t_ha": відгук["delta_y_t_ha"]}}
        о = ГР.оцінити_сценарій(сцен, ГР.ворота_ціни(ЦІНА, КУЛЬТУРА))
        д = о["preplanning_gross_range_uah_per_ha"]
        self.assertEqual(д["low"], "0.00")
        self.assertEqual(д["central"], "3750.00")
        self.assertEqual(д["high"], "4500.00")

    def test_специфікація_каже_що_ді_не_мінімум(self):
        с = ВД.специфікація()
        self.assertFalse(с["pooled_ci_is_used_as_a_field_minimum"])
        self.assertTrue(с["exploratory_lower_bound_includes_no_effect"])
        self.assertEqual(с["monoculture_decision_sensitivity"]["low"], 0.0)
        self.assertEqual(с["monoculture_published_pooled_ci"]["ci_low"], 0.16)

    def test_сумісний_із_джерелом_контраст_не_зачеплено(self):
        """Межа виправлення — ПОШУКОВИЙ зведений контраст, не бобовий."""
        self.assertEqual(ВД.R1_БОБОВИЙ_ЧАСТКИ["low"], 0.07)
        self.assertEqual(ВД.R1_БОБОВИЙ_ЧАСТКИ["central"], 0.07)


# ═════════════════════════════════════════════════════════════════════════
# G3 · ВІДПЕЧАТОК КОНФІГУРАЦІЇ — ЗА ГОСПОДАРСТВОМ
# ═════════════════════════════════════════════════════════════════════════


class ВідпечатокКонфігураціїЗаГосподарством(unittest.TestCase):
    """Завантажувач читає ВЛАСНИЙ файл господарства з вищим приоритетом.

    Відпечаток же рахувався лише зі СПІЛЬНОГО файла. Отже правка власного
    коридору господарства на запущеному сервері лишалась невидимою: кеш
    віддавав стару проспективну гривню як свіжу.
    """

    def _власний(self, тека, farm, культури):
        шлях = pathlib.Path(тека, farm, НД.ШЛЯХ_КОНФІГУ_КУЛЬТУР[-1])
        шлях.parent.mkdir(parents=True, exist_ok=True)
        шлях.write_text(json.dumps({"зона": farm, "культури": культури},
                                   ensure_ascii=False), encoding="utf-8")
        return шлях

    def test_шляхи_за_господарством_несуть_власний_файл_першим(self):
        шляхи = НД.шляхи_моделей("/корінь", "ФЕРМА-А")
        види = [з["kind"] for з in шляхи]
        self.assertEqual(види, ["crop_model_config_farm_scoped",
                                "farm_passport",
                                "crop_model_config_shared"])
        self.assertIn("ФЕРМА-А", шляхи[0]["path"])
        self.assertEqual(шляхи[0]["precedence"], 1)

    def test_без_господарства_лишається_лише_спільний(self):
        шляхи = НД.шляхи_моделей("/корінь")
        self.assertEqual([з["kind"] for з in шляхи],
                         ["crop_model_config_shared"])

    def test_правка_власного_коридору_зсуває_відпечаток(self):
        import tempfile

        from app.core.напрями import api as АПІ

        with tempfile.TemporaryDirectory() as тека:
            self._власний(тека, "ФЕРМА-А", [])
            до = АПІ._відпечаток_моделей(тека, "ФЕРМА-А")
            self._власний(тека, "ФЕРМА-А", [
                {"назва": КУЛЬТУРА, "коридор": {"з": [9, 5], "по": [9, 20]}}])
            після = АПІ._відпечаток_моделей(тека, "ФЕРМА-А")
        self.assertNotEqual(до, після,
                            "правка ВЛАСНОГО коридору лишилась невидимою")

    def test_правка_одного_господарства_не_рухає_іншого(self):
        """Два господарства під одним коренем лишаються розділеними."""
        import tempfile

        from app.core.напрями import api as АПІ

        with tempfile.TemporaryDirectory() as тека:
            self._власний(тека, "ФЕРМА-А", [])
            self._власний(тека, "ФЕРМА-Б", [])
            а_до = АПІ._відпечаток_моделей(тека, "ФЕРМА-А")
            б_до = АПІ._відпечаток_моделей(тека, "ФЕРМА-Б")
            self.assertNotEqual(а_до, б_до)
            self._власний(тека, "ФЕРМА-А", [
                {"назва": КУЛЬТУРА, "коридор": {"з": [9, 1], "по": [9, 25]}}])
            а_після = АПІ._відпечаток_моделей(тека, "ФЕРМА-А")
            б_після = АПІ._відпечаток_моделей(тека, "ФЕРМА-Б")
        self.assertNotEqual(а_до, а_після)
        self.assertEqual(б_до, б_після,
                         "правка в ФЕРМА-А зсунула відпечаток ФЕРМА-Б")

    def test_запис_кешу_застаріває_без_перезапуску(self):
        """Поведінково: свіжість кешу звіряється з ВЛАСНОЮ конфігурацією."""
        import tempfile

        from app.core.напрями import api as АПІ

        with tempfile.TemporaryDirectory() as тека:
            self._власний(тека, "ФЕРМА-А", [])
            self._власний(тека, "ФЕРМА-Б", [])
            старий_а = АПІ._відпечаток_моделей(тека, "ФЕРМА-А")
            старий_б = АПІ._відпечаток_моделей(тека, "ФЕРМА-Б")
            # Агроном ФЕРМА-А править СВІЙ коридор, сервер не чіпали.
            self._власний(тека, "ФЕРМА-А", [
                {"назва": КУЛЬТУРА, "коридор": {"з": [9, 5], "по": [9, 20]}}])
            self.assertNotEqual(
                старий_а, АПІ._відпечаток_моделей(тека, "ФЕРМА-А"),
                "запис кешу ФЕРМА-А лишився б свіжим із старою гривнею")
            self.assertEqual(
                старий_б, АПІ._відпечаток_моделей(тека, "ФЕРМА-Б"),
                "запис кешу ФЕРМА-Б застарів би без причини")

    def test_паспорт_доводить_конвеєр_а_не_зону(self):
        """Провенанс конвеєра — не агрономічна валідація зони."""
        import tempfile

        with tempfile.TemporaryDirectory() as тека:
            спільний = pathlib.Path(тека, *НД.ШЛЯХ_КОНФІГУ_КУЛЬТУР)
            спільний.parent.mkdir(parents=True, exist_ok=True)
            спільний.write_text(
                json.dumps({"зона": "Лісостеп", "культури": []},
                           ensure_ascii=False), encoding="utf-8")
            паспорт = pathlib.Path(тека, "ФЕРМА-А", НД.ПАСПОРТ_ГОСПОДАРСТВА)
            паспорт.parent.mkdir(parents=True, exist_ok=True)
            паспорт.write_text(
                json.dumps({"компас": "_АІК_звіт/pipeline"},
                           ensure_ascii=False), encoding="utf-8")
            к = НД.конфігурація_культур(тека, "ФЕРМА-А")
        self.assertEqual(к["applicability"], НД.ЗАСТОСОВНІСТЬ_ПАСПОРТ)
        self.assertFalse(к["passport_proves_agro_climatic_zone_suitability"])
        self.assertFalse(к["agro_climatic_zone_validated_for_these_fields"])
        self.assertTrue(к["corridor_is_an_indicative_regional_transfer"])
        self.assertFalse(к["confirmed_by_the_farm_chief_agronomist"])
        self.assertIn("PIPELINE PROVENANCE", к["applicability_basis"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
