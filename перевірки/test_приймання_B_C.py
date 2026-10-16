# -*- coding: utf-8 -*-
"""ОБОВʼЯЗКОВІ АГРОНОМІЧНІ КОНТРОЛІ ПРИЙМАННЯ · Owner GO §6, розділи B і C.

Ці перевірки не повторюють склад книги (`test_канонічна_матриця.py`) і не
повторюють межі присуду (`test_норма_книга.py`). Вони ставлять саме ті
питання, якими Власник перевіряє, чи продукт РОЗРІЗНЯЄ умови, а не
вдає, що розрізняє:

B · агрономічні контролі
  · та сама 75 тис. кукурудзи за ВОЛОГІШОГО й СУХІШОГО передсівного
    клімату не має права тихо дати ту саму «повністю підперту» оцінку;
  · 405,3 мм мусять показати, ЗА ЯКИЙ період вони пораховані;
  · 15–20 тис. кукурудзи позначається аномальною БЕЗ довільної втрати;
  · 634 тис. ріпаку за міжряддями 12,5 / 35 / 70 см — різна фізична
    геометрія, і автоматичної кари з цього не буває;
  · 70 тис. рослин Власника — ВЕСНЯНИЙ мінімум, не норма висіву;
  · невідомий генотип лишається GENERIC;
  · `GERMINABLE ≠ SOWN_PHYSICAL ≠ ESTABLISHED`.

C · дві часові бази
  · зміна ФАКТИЧНИХ опадів ПІСЛЯ сівби не рухає передсівну придатність;
  · зміна ПЕРЕДСІВНОЇ кліматології — рухати може;
  · дощ ≤5 мм рахується, ≥15 мм виділяється окремо;
  · теплова база 6/0 не змішується з фенологічним GDD10.
"""
import datetime
import pathlib
import sys
import unittest

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
if str(КОРІНЬ) not in sys.path:
    sys.path.insert(0, str(КОРІНЬ))

from app.core.напрями import матриця as М          # noqa: E402
from app.core.напрями import наука as Н            # noqa: E402
from app.core.напрями import норма_книга as НК     # noqa: E402
from app.core.напрями import погода_фази as ПФ     # noqa: E402

ҒРУНТ = {"cec": 15.45, "organic_matter": 3.45}


def факти(**інше):
    return dict({"recorded_basis": М.ПОСІЯНІ}, **інше)


def ряд(записи, інші=None):
    дати = sorted(записи)
    тіло = {ПФ.ОПАДИ: [записи[д] for д in дати]}
    for імʼя, значення in (інші or {}).items():
        тіло[імʼя] = [значення.get(д) for д in дати]
    return {"дати": дати, "ряди": тіло}


def рівномірно(рік, м1, д1, м2, д2, мм):
    початок = datetime.date(рік, м1, д1)
    кінець = datetime.date(рік, м2, д2)
    out, д = {}, початок
    while д <= кінець:
        out[д.isoformat()] = мм
        д += datetime.timedelta(days=1)
    return out


def ряд_років(мм, роки=range(1995, 2025), вікно=(7, 1, 7, 31)):
    записи = {}
    for рік in роки:
        записи.update(рівномірно(рік, вікно[0], вікно[1], вікно[2], вікно[3],
                                 мм))
    return ряд(записи)


# ══ B · АГРОНОМІЧНІ КОНТРОЛІ ═══════════════════════════════════════════

class B1_КліматРозрізняєтьсяАбоМовчить(unittest.TestCase):
    """Та сама норма за різного клімату не дає тихо однакову оцінку.

    Головне, що тут перевіряється, — НЕ «числа мусять відрізнятись».
    Перевіряється, що продукт або показує різницю, або прямо каже, що
    на цьому вимірі він не розрізняє. Тихої однаковості бути не може.
    """

    def кліматологія(self, мм):
        return ПФ.передсівна_кліматологія(
            ряд_років(мм), "MAIZE_OWNER_LOCAL_JULY",
            datetime.date(2026, 3, 1))

    def test_вологіший_і_сухіший_клімат_дають_РІЗНІ_числа(self):
        сухо = self.кліматологія(0.5)      # 15,5 мм за липень
        волого = self.кліматологія(5.0)    # 155 мм за липень
        def p50(r):
            return [п for п in r["candidate_working_periods"]
                    if п["period_id"] == "FULL_SERIES_BEFORE_THE_DECISION"
                    ][0]["p50_mm"]
        self.assertNotEqual(p50(сухо), p50(волого))
        self.assertLess(p50(сухо), p50(волого))

    def test_та_сама_норма_НЕ_отримує_однакової_підпертості(self):
        # Присуд книги про 75 тис. стоїть на рядках, а не на кліматі,
        # і саме це тут мусить бути СКАЗАНО, а не замовчано: інакше
        # читач вирішив би, що клімат оцінку підпирає.
        п = НК.присуд("Кукурудза на зерно", 75000.0,
                      факти(sowing_date="2025-04-26", **ҒРУНТ), ҒРУНТ)
        self.assertEqual(п["suitability"], Н.НЕ_ОЦІНЮВАНА)
        self.assertTrue(п["what_would_unblock_it"])
        # Кліматичного виміру серед підстав присуду немає — і це видно.
        текст = " ".join(str(v) for v in п.values())
        self.assertNotIn("PRE_SOWING_CLIMATOLOGY_READY", текст)

    def test_кліматологія_НЕ_народжує_ні_ΔY_ні_гривні(self):
        r = self.кліматологія(2.0)
        self.assertTrue(r["this_block_creates_no_delta_y_and_no_money"])

    def test_робочий_період_не_обирається_навіть_коли_періоди_згодні(self):
        r = self.кліматологія(2.0)
        self.assertIsNone(r["chosen_working_period"])
        self.assertTrue(r["no_period_is_proven_canonical"])


class B2_ПеріодЗавждиНазваний(unittest.TestCase):
    """405,3 мм мусять показати, за який період вони пораховані."""

    def test_кожна_сума_несе_своє_вікно_і_покриття(self):
        r = ПФ.передсівна_кліматологія(ряд_років(13.07),
                                        "MAIZE_OWNER_LOCAL_JULY",
                                        datetime.date(2026, 3, 1))
        рік = r["years"][0]
        self.assertTrue(рік["window_from"])
        self.assertTrue(рік["window_to"])
        self.assertEqual(рік["days_expected"], 31)
        self.assertEqual(рік["days_present"], 31)
        for п in r["candidate_working_periods"]:
            if п.get("state") != "QUANTILES_READY":
                continue
            self.assertTrue(п["from_year"])
            self.assertTrue(п["to_year"])
            self.assertTrue(п["n"])
            self.assertTrue(п["quantiles_are_across_years_not_across_days"])

    def test_число_без_періоду_в_цьому_шарі_неможливе(self):
        """Кожне число верхнього рівня — або покриття, або нічого."""
        r = ПФ.передсівна_кліматологія(ряд_років(2.0),
                                        "MAIZE_OWNER_LOCAL_JULY",
                                        datetime.date(2026, 3, 1))
        for ключ, значення in r.items():
            if isinstance(значення, (int, float)) \
                    and not isinstance(значення, bool):
                self.assertIn(ключ, ("years_considered", "years_complete"),
                              ключ)

    def test_річна_сума_НЕ_підміняє_фазову(self):
        """`W09` прямо: «Не за річною сумою»."""
        річна = ряд({**рівномірно(2000, 1, 1, 12, 31, 1.2)})
        r = ПФ.фазовий_рік(річна, ПФ.ВІКНА["MAIZE_OWNER_LOCAL_JULY"], 2000)
        # Порахувалось рівно 31 доба липня, а не 366.
        self.assertEqual(r["days_present"], 31)
        self.assertAlmostEqual(r["precipitation_mm"], 37.2, places=1)


class B3_АномальноНизькаНормаБезДовільноїВтрати(unittest.TestCase):
    """15–20 тис. кукурудзи позначається, але кари не вигадується."""

    def присуд(self, норма):
        return НК.присуд("Кукурудза на зерно", норма,
                         факти(sowing_date="2025-04-26",
                               row_spacing_cm=70.0, **ҒРУНТ), ҒРУНТ)

    def test_15_і_20_тисяч_не_дають_придатності(self):
        for норма in (15000.0, 20000.0):
            п = self.присуд(норма)
            self.assertNotEqual(п["suitability"], Н.ПРИДАТНА, норма)

    def test_жодної_величини_втрати_не_зʼявляється(self):
        for норма in (15000.0, 20000.0):
            п = self.присуд(норма)
            self.assertTrue(п["produces_no_delta_y"], норма)
            self.assertTrue(п["produces_no_money"], норма)
            текст = " ".join(п.keys()).lower()
            self.assertNotIn("uah", текст)

    def test_присуд_має_НАЗВУ_а_не_тишу(self):
        for норма in (15000.0, 20000.0):
            п = self.присуд(норма)
            self.assertIn(п["suitability"], Н.ПРИСУДИ_БІБЛІОТЕКИ, норма)
            self.assertTrue(п["state"], норма)
            self.assertTrue(п.get("why_this_verdict"), норма)

    def test_напрям_НИЖЧЕ_читається_там_де_смуга_є(self):
        """Якщо смуга з'явиться, 15 тис. мусять читатись як НИЖЧЕ."""
        в, край, _, стан = НК._присуд_за_роллю(
            НК.РОЛЬ_СМУГА, 15000.0, 60000.0, 68000.0)
        self.assertEqual(в, Н.НИЖЧЕ_ДОВІДКИ)
        self.assertEqual(край, 60000.0)
        self.assertIsNone(стан)


class B4_ГеометріяРіпакуРізнаБезАвтоматичноїКари(unittest.TestCase):
    """634 тис. × 12,5 / 35 / 70 см — різна фізика, не різна кара."""

    НОРМА = 634000.0

    def підбір(self, міжряддя):
        return М.підібрати("Ріпак озимий",
                           факти(sowing_date="2021-08-20",
                                 row_spacing_cm=міжряддя, **ҒРУНТ))

    def test_геометрія_справді_різна(self):
        """Арифметика книги, а не враження: відстань у рядку."""
        g125 = М.геометрія(self.НОРМА, 12.5)
        g35 = М.геометрія(self.НОРМА, 35.0)
        g70 = М.геометрія(self.НОРМА, 70.0)
        відстані = [g["in_row_interval_cm"] for g in (g125, g35, g70)]
        self.assertEqual(len(set(round(в, 4) for в in відстані)), 3)
        # Ширше міжряддя при тій самій нормі тісніше стоїть у рядку.
        self.assertLess(відстані[2], відстані[1])
        self.assertLess(відстані[1], відстані[0])

    def test_жодне_міжряддя_не_дає_автоматичної_кари(self):
        for міжряддя in (12.5, 35.0, 70.0):
            п = НК.присуд("Ріпак озимий", self.НОРМА,
                          факти(sowing_date="2021-08-20",
                                row_spacing_cm=міжряддя, **ҒРУНТ), ҒРУНТ)
            self.assertTrue(п["produces_no_delta_y"], міжряддя)
            self.assertTrue(п["produces_no_money"], міжряддя)

    def test_G12_лишається_сигналом_а_не_відсотком(self):
        журнал = {з["adjustment_id"]: з for з in М.застосувати_поправки(
            500000.0, М.РІПАК, {})["log"]}
        self.assertEqual(журнал["G12"]["state"], "RISK_SIGNAL_ONLY")
        self.assertIsNone(журнал["G12"]["factor_range"])

    def test_12_5_см_не_виводиться_з_переліку_техніки(self):
        без = self.підбір(None)
        причини = без["rejection_counts"]
        self.assertIn(М.ПР_СПЕЙС_НЕМА, причини)
        п = НК.присуд("Ріпак озимий", self.НОРМА,
                      факти(sowing_date="2021-08-20", **ҒРУНТ), ҒРУНТ)
        self.assertTrue(п["no_rate_is_inferred_from_the_equipment_list"])


class B5_ВеснянийМінімумНеНормаВисіву(unittest.TestCase):
    """`D17` · 70 тис. рослин/га — мінімум НАВЕСНІ після перезимівлі."""

    def рішення(self):
        for d in М.матриця()["owner_decisions"]:
            if d.get("ID") == "D17":
                return d
        self.fail("рішення D17 мусить бути в книзі")

    def test_рішення_каже_саме_весну(self):
        d = self.рішення()
        self.assertIn("НАВЕСНІ", d["Чинне рішення"])
        self.assertIn("мінімум", d["Чинне рішення"])

    def test_межа_застосування_прямо_забороняє_осінню_норму(self):
        d = self.рішення()
        self.assertIn("не осіння норма насіння", d["Межа застосування"])
        self.assertIn("Не оптимум", d["Межа застосування"])

    def test_70_тисяч_не_стає_смугою_норми_жодного_рядка(self):
        for р in М.нормові_рядки(М.РІПАК):
            if р["basis"] != М.ПОСІЯНІ:
                continue
            for край in (р["rate_from"], р["rate_to"]):
                self.assertNotEqual(край, 70000.0, р["rule_id"])

    def test_W12_не_дозволяє_плутати_густоти(self):
        for r in М.матриця()["weather_rules"]:
            if r["ID"] == "W12":
                self.assertIn("весняний мінімум", r["Коли застосовувати"])
                self.assertIn("Не ототожнювати", r["Обмеження"])
                return
        self.fail("правило W12 мусить бути в книзі")


class B6_НевідомийГенотипЛишаєтьсяGENERIC(unittest.TestCase):

    def test_UNKNOWN_дає_GENERIC_без_вгадування(self):
        for вхід in (None, "", "UNKNOWN", "невідомо", "   "):
            м = М.маршрут_качана(вхід)
            self.assertEqual(м["route"], "GENERIC", вхід)
            self.assertFalse(м["documented"], вхід)
            self.assertTrue(м["no_morphotype_was_guessed"], вхід)

    def test_FIXED_і_FLEX_не_вигадуються_як_два_сценарії(self):
        """Назвати заборону — не те саме, що її порушити.

        Пояснення рядка законно ЗГАДУЄ `FIXED/FLEX`, щоб сказати, що їх
        не вгадано. Перевіряється не слово, а те, що МАРШРУТ жодним із
        них не став і двох паралельних сценаріїв не з'явилось.
        """
        м = М.маршрут_качана(None)
        self.assertEqual(м["route"], "GENERIC")
        self.assertEqual(м["ear_type"], "UNKNOWN")
        self.assertNotIn(м["route"], ("FIXED", "FLEX"))
        self.assertNotIn("scenarios", м)
        self.assertEqual(
            [к for к in м if str(м[к]) in ("FIXED", "FLEX")], [])
        self.assertIn("без вгадування", м["why"])

    def test_підтверджений_тип_проходить_як_є(self):
        for т in ("FIXED", "FLEX"):
            м = М.маршрут_качана(т)
            self.assertEqual(м["route"], т)
            self.assertTrue(м["documented"])

    def test_рядки_для_названого_генотипу_без_документа_не_беруться(self):
        без = М.підібрати("Кукурудза на зерно",
                          факти(sowing_date="2025-04-26", **ҒРУНТ))
        self.assertIn(М.ПР_ГЕНОТИП, без["rejection_counts"])


class B7_ТриОдиниціНеОднаРіч(unittest.TestCase):
    """`GERMINABLE ≠ SOWN_PHYSICAL ≠ ESTABLISHED`."""

    def test_три_базиси_різні_константи(self):
        self.assertEqual(len({М.СХОЖІ, М.ПОСІЯНІ, М.РОСЛИНИ_ЗБИР}), 3)

    def test_рядок_одного_базису_не_підходить_під_інший(self):
        for мій in (М.СХОЖІ, М.ПОСІЯНІ, М.РОСЛИНИ_ЗБИР):
            рядки = [р for р in М.нормові_рядки(М.РІПАК)
                     if р["basis"] == мій]
            if not рядки:
                continue
            чужий = next(б for б in (М.СХОЖІ, М.ПОСІЯНІ, М.РОСЛИНИ_ЗБИР)
                         if б != мій)
            ок, причини = М.оцінити_рядок(рядки[0],
                                           факти(recorded_basis=чужий))
            self.assertFalse(ок, (мій, чужий))
            self.assertIn(М.ПР_БАЗИС, причини)

    def test_перетворення_схожих_у_рослини_вимагає_ОБОХ_часток(self):
        """Кожна частка несе СВОЮ фазу, і брак однієї не нуль.

        Книга тримає дві різні густоти — вхід у зиму й збирання — і
        кожна потребує своєї частки. Пропущена частка лишає ту густоту
        ПОРОЖНЬОЮ, а не нульовою: `D19` розрізняє схожість, енергію
        проростання, встановлення й подальше виживання.
        """
        повне = М.схожі_в_рослини(500000.0, 0.9, 0.95)
        self.assertEqual(повне["plants_per_m2_to_winter"], 45.0)
        self.assertEqual(повне["plants_per_m2_at_harvest"], 42.75)
        self.assertTrue(повне["each_factor_carries_its_phase"])
        self.assertTrue(
            повне["a_missing_phase_factor_leaves_that_density_"
                  "empty_not_zero"])
        for p, q in ((None, 0.95), (0.9, None), (None, None)):
            часткове = М.схожі_в_рослини(500000.0, p, q)
            self.assertIsNone(часткове["plants_per_m2_at_harvest"], (p, q))
            self.assertTrue(часткове.get("why"), (p, q))
            # НУЛЯ немає: порожнє лишається порожнім.
            self.assertNotEqual(часткове["plants_per_m2_at_harvest"], 0.0)
        # Брак лише `q` не стирає густоту входу в зиму: вона своя.
        лише_p = М.схожі_в_рослини(500000.0, 0.9, None)
        self.assertEqual(лише_p["plants_per_m2_to_winter"], 45.0)


# ══ C · ДВІ ЧАСОВІ БАЗИ ════════════════════════════════════════════════

class C1_ФактПісляСівбиНеРухаєПередсівного(unittest.TestCase):
    """`W15`/`D24` · погода результату не переписує ризик рішення."""

    def кліматологія(self, записи, рішення):
        return ПФ.передсівна_кліматологія(ряд(записи), "RAPE_SOWING_DT04_LOCAL",
                                           рішення)

    def базові_записи(self):
        записи = {}
        for рік in range(1995, 2021):
            записи.update(рівномірно(рік, 8, 15, 8, 25, 1.0))
        return записи

    def test_зміна_погоди_ПІСЛЯ_рішення_не_рухає_нічого(self):
        рішення = datetime.date(2021, 8, 15)
        до = self.кліматологія(self.базові_записи(), рішення)
        # Той самий ряд плюс РЕКОРДНИЙ сезон 2021 року — вже після рішення.
        після = dict(self.базові_записи())
        після.update(рівномірно(2021, 8, 15, 8, 25, 40.0))
        потім = self.кліматологія(після, рішення)
        self.assertEqual(до["years_complete"], потім["years_complete"])
        self.assertEqual(до["candidate_working_periods"],
                         потім["candidate_working_periods"])

    def test_зміна_ПЕРЕДСІВНОЇ_історії_рухати_МОЖЕ(self):
        рішення = datetime.date(2021, 8, 15)
        до = self.кліматологія(self.базові_записи(), рішення)
        сухіше = {д: 0.1 for д in self.базові_записи()}
        потім = self.кліматологія(сухіше, рішення)
        def p50(r):
            return [п for п in r["candidate_working_periods"]
                    if п["period_id"] == "FULL_SERIES_BEFORE_THE_DECISION"
                    ][0]["p50_mm"]
        self.assertNotEqual(p50(до), p50(потім))

    def test_фактичний_сезон_оголошує_що_не_переписує_ризик(self):
        записи = рівномірно(2021, 8, 15, 8, 25, 40.0)
        r = ПФ.фактичний_сезон(ряд(записи), "RAPE_SOWING_DT04_LOCAL", 2021)
        self.assertTrue(r["must_not_rewrite_the_pre_sowing_risk"])
        self.assertTrue(r["no_retrospective_penalty_is_produced_here"])

    def test_вікно_що_закінчується_після_рішення_не_входить(self):
        рішення = datetime.date(2021, 8, 20)      # всередині вікна 15-25.08
        r = self.кліматологія(self.базові_записи(), рішення)
        self.assertNotIn(2021, [x["year"] for x in r["years"]])


class C2_ДощіРахуютьсяЗаПравилом(unittest.TestCase):
    """`W02`/`D20` · ≤5 мм рахується, ≥15 мм виділяється окремо."""

    def вікно(self):
        return {"window_id": "ТЕСТ", "crop": ПФ.КУКУРУДЗА,
                "from": (7, 1), "to": (7, 31), "length_days": 31,
                "w09_eligible": False, "placement": "TEST"}

    def test_дощі_рівно_5_і_менше_рахуються(self):
        записи = рівномірно(2000, 7, 1, 7, 31, 0.0)
        записи["2000-07-03"] = 0.1
        записи["2000-07-05"] = 5.0
        записи["2000-07-07"] = 4.9
        r = ПФ.фазовий_рік(ряд(записи), self.вікно(), 2000)
        self.assertEqual(r["rain_events_total"], 3)
        self.assertEqual(r["rain_events_ge_15mm"], 0)
        self.assertAlmostEqual(r["precipitation_mm"], 10.0, places=1)

    def test_подія_15_мм_рівно_на_порозі_виділена(self):
        записи = рівномірно(2000, 7, 1, 7, 31, 0.0)
        записи["2000-07-10"] = 15.0
        r = ПФ.фазовий_рік(ряд(записи), self.вікно(), 2000)
        self.assertEqual(r["rain_events_ge_15mm"], 1)

    def test_14_9_мм_НЕ_велика_подія_але_рахується(self):
        записи = рівномірно(2000, 7, 1, 7, 31, 0.0)
        записи["2000-07-10"] = 14.9
        r = ПФ.фазовий_рік(ряд(записи), self.вікно(), 2000)
        self.assertEqual(r["rain_events_ge_15mm"], 0)
        self.assertEqual(r["rain_events_total"], 1)
        self.assertAlmostEqual(r["precipitation_mm"], 14.9, places=1)

    def test_поріг_із_книги_а_не_з_коду(self):
        for r in М.матриця()["weather_rules"]:
            if r["ID"] == "W02":
                self.assertIn("15", r["Числова межа / база"])
                return
        self.fail("правило W02 мусить бути в книзі")


class C3_ТепловаБазаНеЗмішуєтьсяЗGDD(unittest.TestCase):

    def test_робочі_бази_рівно_6_і_0(self):
        self.assertEqual(ПФ.БАЗА[ПФ.КУКУРУДЗА], 6.0)
        self.assertEqual(ПФ.БАЗА[ПФ.РІПАК], 0.0)

    def test_жодна_база_не_10(self):
        self.assertNotIn(10.0, ПФ.БАЗА.values())

    def test_сума_прямо_оголошує_що_вона_НЕ_фенологія(self):
        записи = рівномірно(2000, 7, 1, 7, 31, 0.0)
        t = {д: 16.0 for д in записи}
        r = ПФ.фазовий_рік(ряд(записи, інші={ПФ.T_СЕРЕДНЯ: t}),
                            ПФ.ВІКНА["MAIZE_OWNER_LOCAL_JULY"], 2000)
        self.assertTrue(r["heat_base_is_not_a_phenological_gdd_model"])
        self.assertIn("GDD10", r["why_heat_base"])
        self.assertIn("GDD6", r["why_heat_base"])
        # База 6, а не 10: 31 × (16−6) = 310, а не 31 × (16−10) = 186.
        self.assertAlmostEqual(r["heat_sum_above_base"], 310.0, places=1)

    def test_книга_забороняє_це_прямо(self):
        for d in М.матриця()["owner_decisions"]:
            if d.get("ID") == "D22":
                self.assertIn("GDD10", d["Межа застосування"])
                self.assertIn("GDD6", d["Межа застосування"])
                return
        self.fail("рішення D22 мусить бути в книзі")


# ══ A · ВОРОТА, ЯКІ ВИМАГАЮТЬ ДЖЕРЕЛА, НЕ БУВАЮТЬ ЗЕЛЕНИМИ БЕЗ НЬОГО ══

class A_ВоротаДжерелаНеЗеленіютьПорожніми(unittest.TestCase):
    """`§6A` · «a source-required method gate» мусить ПАДАТИ без джерела.

    Це не стилістика. `NOT RUN` у звичайному прогоні — законний стан,
    але він не доказ приймання. Якщо режим `--вимагати-джерело` колись
    почне віддавати нуль без приватного кореня, формулювання «усі
    сторожі пройдено» стане неправдою, і ніхто цього не помітить.
    """

    def запустити(self, аргументи):
        import os
        import subprocess
        import tempfile
        env = dict(os.environ)
        env.pop("FIELDFACTOR_WORK_ROOT", None)
        env.pop("FF_PRIVATE_ROOT", None)
        with tempfile.TemporaryDirectory() as empty:
            if "склад_набору_даних.py" in аргументи[0]:
                env["FIELDFACTOR_WORK_ROOT"] = empty
            return subprocess.run(
                [sys.executable, "-X", "utf8", "-B"] + аргументи,
                cwd=str(КОРІНЬ), env=env, capture_output=True,
                text=True, encoding="utf-8", timeout=600)

    def test_реальні_133_без_кореня_у_режимі_джерела_ПАДАЮТЬ(self):
        r = self.запустити(["перевірки/d1_реальні_133.py",
                            "--вимагати-джерело"])
        self.assertIn("ПРОВАЛ", r.stdout + r.stderr)
        self.assertNotIn("PASS:", r.stdout)

    def test_той_самий_прогін_БЕЗ_режиму_джерела_каже_NOT_RUN(self):
        r = self.запустити(["перевірки/d1_реальні_133.py"])
        текст = r.stdout + r.stderr
        self.assertIn("NOT RUN", текст.upper().replace("NOT_RUN", "NOT RUN"))
        self.assertEqual(r.returncode, 0)

    def test_склад_набору_даних_розрізняє_NOT_RUN_і_PASS(self):
        звичайний = self.запустити(["перевірки/склад_набору_даних.py"])
        суворий = self.запустити(["перевірки/склад_набору_даних.py",
                                   "--вимагати-джерело"])
        # Без приватного джерела звичайний прогін може сказати NOT RUN і
        # вийти нулем. Суворий — не має права сказати PASS.
        if "NOT RUN" in звичайний.stdout:
            self.assertNotIn("PASS", суворий.stdout.split("NOT RUN")[0]
                             if "NOT RUN" in суворий.stdout
                             else суворий.stdout)

    def test_NOT_RUN_ніде_не_переписаний_у_PASS(self):
        """Текст сторожі не має права називати `NOT RUN` пройденим."""
        текст = (КОРІНЬ / "перевірки/склад_набору_даних.py").read_text(
            encoding="utf-8")
        self.assertIn("NOT RUN", текст)
        self.assertNotIn('NOT RUN · PASS', текст)


if __name__ == "__main__":
    unittest.main(verbosity=2)
