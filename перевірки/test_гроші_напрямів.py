# -*- coding: utf-8 -*-
"""Сторожі грошового шва напрямів і перенесених моделей відгуку.

Кожен тест стереже одну межу: чотири грошові сенси не змішуються, майбутня
вигода не стає історією, перенесена оцінка не стає суворою бронею,
відсутнє число не стає нулем, а модель відгуку не зʼявляється без джерела
й воріт.
"""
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
    "applies_to_farm": "SYN",
    "applicability_basis": "config read from this farm's own private root",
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
        сцен = напрям(сезон(), "sowing")["conditional_scenarios"][0]
        дельта = float(сцен["conditional_delta_y"])
        сума = float(сцен["preplanning_gross_uah_per_ha"])
        self.assertAlmostEqual(сума, дельта * 7500.0, places=2)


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
    """РЕГРЕСІЯ. `_суворе` брало УСЮ сезонну суворо атрибутовану суму на
    КОЖЕН напрям, у якого є бронь. З однією бронею це збігалось
    випадково; з двома обидва заголовки показали б повну суму сезону й
    кожен назвав би себе єдиним власником.
    """

    ВОРОТА = ГР.ворота_ціни(ЦІНА, КУЛЬТУРА)
    # Сезон: 1.0 т/га суворо, з них 0.4 вода і 0.6 живлення.
    ЗНАК = {"shortfall_t_ha": 1.6, "outperformance_t_ha": 0.0,
            "reference_t_ha": 5.0, "actual_yield_t_ha": 3.4}
    АТРИБ = {"strict_attributed_t_ha": 1.0, "physical_shortfall_t_ha": 1.6}
    ГРОШІ = {"state": ГР.ОЦІНЕНО,
             "strict_attributed_value_uah_per_ha": "7500.00",
             "physical_shortfall_t_ha": 1.6}

    def _заг(self, напрям):
        return ФН.заголовок(напрям, знак=self.ЗНАК,
                            сезонні_гроші=self.ГРОШІ, ворота=self.ВОРОТА,
                            атрибуція=self.АТРИБ)

    def test_дві_брони_не_показують_повну_суму_кожна(self):
        вода = self._заг(_напрям_із_бронею("water", 0.4, "C1"))
        живлення = self._заг(_напрям_із_бронею("nutrition", 0.6, "C2"))
        для_обох = [вода["primary"]["uah_per_ha"],
                    живлення["primary"]["uah_per_ha"]]
        self.assertNotIn("-7500.00", для_обох,
                         "напрям показав ПОВНУ сезонну суворо атрибутовану суму")
        self.assertEqual(вода["primary"]["uah_per_ha"], "-3000.00")
        self.assertEqual(живлення["primary"]["uah_per_ha"], "-4500.00")

    def test_частки_двох_напрямів_сходяться_в_сезонну_суму(self):
        сума = 0.0
        for ключ, тонни in (("water", 0.4), ("nutrition", 0.6)):
            з = self._заг(_напрям_із_бронею(ключ, тонни, ключ))
            сума += abs(float(з["primary"]["uah_per_ha"]))
        self.assertAlmostEqual(сума, 7500.00, places=2)

    def test_частка_позначена_часткою_а_не_єдиним_власником(self):
        з = self._заг(_напрям_із_бронею("water", 0.4, "C1"))["primary"]
        self.assertTrue(з["is_a_share_of_the_season_strict_total"])
        self.assertFalse(з["single_money_owner"])
        self.assertEqual(з["allocation"],
                         "SHARE_VALUED_AT_THE_SAME_LEDGER_PRICE")
        self.assertEqual(з["reconciliation"]["season_strict_total_t_ha"], 1.0)

    def test_єдиний_власник_бере_суму_леджера_дослівно(self):
        з = self._заг(_напрям_із_бронею("water", 1.0, "C1"))["primary"]
        self.assertEqual(з["allocation"], "SOLE_OWNER_EXACT_LEDGER_VALUE")
        self.assertTrue(з["single_money_owner"])
        self.assertEqual(з["uah_per_ha"], "-7500.00")
        self.assertFalse(з["season_total_recomputed_here"])

    def test_бронь_більша_за_конверт_числа_не_дає(self):
        з = self._заг(_напрям_із_бронею("water", 1.4, "C1"))["primary"]
        self.assertEqual(з["state"], ФН.НЕ_ПОРАХОВАНО)
        self.assertIsNone(з["uah_per_ha"])
        self.assertEqual(з["why_not_calculated"], ФН.БЕЗ_РОЗПОДІЛУ)

    def test_контракт_забороняє_дубль(self):
        self.assertFalse(ФН.специфікація()[
            "two_directions_may_each_show_the_full_season_strict_total"])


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

    def test_конфігурація_іншого_господарства_коридору_не_дає(self):
        чуже = dict(КОНФІГ, applies_to_farm="ІНШЕ")
        д = дані(конфіг=чуже)
        self.assertIsNone(д.коридор_сівби(КУЛЬТУРА))

    def test_назва_зони_сама_не_доводить_застосовності(self):
        д = дані()
        к = д.коридор_сівби(КУЛЬТУРА)
        self.assertFalse(к["zone_name_alone_establishes_applicability"])
        self.assertTrue(к["applicability_basis"])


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
        сцен = напрям(сезон(), "sowing")["conditional_scenarios"][0]
        н = сцен["uncertainty"]
        очікувано = (сцен["baseline_yield_t_ha"]
                     * н["response_fraction_per_day"]["central"]
                     * н["delay_days_used_for_valuation"])
        self.assertAlmostEqual(сцен["conditional_delta_y"], очікувано,
                               places=6)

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


if __name__ == "__main__":
    unittest.main(verbosity=2)
