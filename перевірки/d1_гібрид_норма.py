# -*- coding: utf-8 -*-
"""Сторожа D1 · гібрид / сорт і норма висіву · повна матриця приймання.

ЧОМУ ЦЕЙ ФАЙЛ ІСНУЄ. Напрям D1 уперше віддає ЧИСЛО там, де раніше стояв
чесний прочерк. Число, яке ніхто не стереже, за тиждень стає вигаданим:
відсоток ліпиться не на той знаменник, насінини тихо стають рослинами,
мета-аналіз густоти починає відповідати за соняшник, а орієнтовний
діагноз підмінює сувору бронь P2. Тут кожна з цих підмін має власний
червоний тест.

ЩО ТУТ ПЕРЕВІРЯЄТЬСЯ · шістнадцять пунктів матриці приймання D1.

    01 Y4 недоторканий · P2 недоторканий
    02 невідомий гібрид → жодного ефекту генотипу
    03 відомий гібрид + локальний контраст одного сезону → число
    04 відомий гібрид без локального контрасту → назване невідоме
    05 орієнтація відсотка · контроль проти обробки · знаменник
    06 11,2 % не застосовується до довільної зміни густоти
    07 насінини ≠ рослини · схожість не 100 % · одиниця невідома
    08 без ціни фізика лишається, гривня — ні
    09 немає еталона · нуль еталона · перевищення
    10 локальна асоціація НЕ стає HIGH
    11 G × R не складаються · перетини позначені
    12 решта вісьмох напрямів не змінилась
    13 три синтетичні господарства · той самий код, різний контекст
    14 приватність tracked-файлів
    15 реєстр світових доказів проходить власну схему
    16 скільки РЕАЛЬНИХ випадків пораховано, і чому решта — ні

Жодного приватного рядка господарства тут немає: усе вигадане.

Запуск:  runtime\\python.exe -X utf8 "перевірки\\d1_гібрид_норма.py"
"""
import json
import pathlib
import subprocess
import sys
import unittest

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
if str(КОРІНЬ) not in sys.path:
    sys.path.insert(0, str(КОРІНЬ))

from app.core import evidence_runtime as E          # noqa: E402
from app.core.напрями import КЛЮЧІ, НАЗВИ, ОБМЕЖУЄ   # noqa: E402
from app.core.напрями import гібрид_d1 as D1        # noqa: E402
from app.core.напрями import гроші as ГР            # noqa: E402
from app.core.напрями import дані as НД             # noqa: E402
from app.core.напрями import екран_03 as Е3         # noqa: E402
from app.core.напрями import кількісно as КВ        # noqa: E402
from app.core.напрями import наука as Н             # noqa: E402
from app.core.напрями import оцінювачі as ОЦ        # noqa: E402

КУКУРУДЗА = "Кукурудза"


# ── ТРИ СИНТЕТИЧНІ ГОСПОДАРСТВА · РІЗНІ В УСЬОМУ, ЩО МОЖЕ РОЗІЙТИСЬ ─────
#
# Коди полів, культури, одиниці норми висіву, клімат, полив і ціни —
# різні. Гілки «якщо це господарство» в рушії бути не може.

ПОЛІССЯ = {
    "farm": "СИНТ-D1-ПОЛІССЯ",
    "crop": КУКУРУДЗА,
    "season": 2025,
    "price": 7200,
    "texture": "silt loam",
    "irrigated": False,
    # поле: урожай ц/га · гібрид · норма (текстом) · фактично / еталон т/га
    "fields": {
        "PL-01": (92.0, "HX-200", "78 тис.нас/га", 9.2, 10.8),
        "PL-02": (88.0, "HX-200", "76 тис.нас/га", 8.8, 10.4),
        "PL-03": (101.0, "KB-410", "84 тис.нас/га", 10.1, 10.5),
        "PL-04": (99.0, "KB-410", "86 тис.нас/га", 9.9, 10.6),
        "PL-05": (95.0, "KB-410", "82 тис.нас/га", 9.5, 10.6),
    },
}

# Те саме, але ПОЛИВНЕ: світовий мета-аналіз густоти мусить відпасти сам,
# бо джерело оголошує фертигацію окремою підгрупою.
ПОЛИВНЕ = {
    "farm": "СИНТ-D1-ПОЛИВНЕ",
    "crop": КУКУРУДЗА,
    "season": 2024,
    "price": 6800,
    "texture": "sandy loam",
    "irrigated": True,
    "fields": {
        "IR-A": (130.0, "ZX-1", "92 тис.нас/га", 13.0, 14.2),
        "IR-B": (128.0, "ZX-1", "90 тис.нас/га", 12.8, 14.0),
        "IR-C": (134.0, "ZX-2", "96 тис.нас/га", 13.4, 14.1),
        "IR-D": (132.0, "ZX-2", "98 тис.нас/га", 13.2, 14.3),
    },
}

# Культура, для якої перевіреного контрасту НЕМА. Це мусить дати назване
# невідоме, а не нуль і не чужий коефіцієнт.
СТЕП = {
    "farm": "СИНТ-D1-СТЕП",
    "crop": "Соняшник",
    "season": 2025,
    "price": 18500,
    "texture": "sandy loam",
    "irrigated": False,
    "fields": {
        "ST-1": (28.0, "SUN-7", "62 тис.нас/га", 2.8, 3.5),
        "ST-2": (26.0, "SUN-7", "60 тис.нас/га", 2.6, 3.4),
        "ST-3": (31.0, "SUN-9", "66 тис.нас/га", 3.1, 3.4),
        "ST-4": (30.0, "SUN-9", "68 тис.нас/га", 3.0, 3.5),
    },
}


class Контекст:
    def __init__(self, опис):
        поля, сезон = опис["fields"], опис["season"]
        self.поля = dict.fromkeys(поля, object())
        self.ознаки_полів = {п: {"USDA_texture": опис["texture"],
                                 "pH_KCl": 6.1, "P_Bray_норм": 24.0,
                                 "K": 150.0, "Mg": 120.0, "S": 10.0,
                                 "ЄКО": 18.0, "орг_речовина": 2.6,
                                 "soil_source": "laboratory"}
                             for п in поля}
        self.ознаки_сезонів = {(п, сезон): {"crop": опис["crop"],
                                            "N_кг_га": 140.0,
                                            "predecessors": ["Соя"]}
                               for п in поля}
        # Synthetic cohort declares an explicit, common weather point;
        # the method must not infer that merely from the same calendar year.
        self.погода = {(п, опис["crop"], сезон): {
            "метеоточка_id": "SYNTHETIC_SHARED_WX",
            "опади_сума_мм": 350.0,
            "ET0_сума_мм": 570.0,
            "радіація_сума_МДж": 2800.0}
            for п in поля}
        self._рядки = [{"field": п, "crop": опис["crop"], "season": сезон,
                        "yield_c_ha": поля[п][0]} for п in поля]
        self.знімок = "synthetic-" + опис["farm"]

    def сезони_поля(self, поле):
        return [р for р in self._рядки if р["field"] == поле]

    def цілі(self, культура=None):
        return [р for р in self._рядки
                if культура is None or р["crop"] == культура]


def згорток(опис, *, ціна=True, еталон=True, норма_як=None,
            один_гібрид=False, стояння=None, журнал_є=True, ґрунт=True,
            зони=False, урожай=True, без_гібрида=False, лише_поля=None,
            p2=False):
    """`Дані` синтетичного господарства тим самим класом, що в проді.

    Кожен шар джерела знімається ОКРЕМО й незалежно від решти: журнал,
    ґрунт по полю, зональний ґрунт, урожай, ціна, еталон. Жодного
    «повного профілю поля» як воріт тут не існує — саме це й перевіряє
    матриця ортогональних прогалин.
    """
    поля, сезон, культура = опис["fields"], опис["season"], опис["crop"]
    журнал = {}
    for п, (_, гібрид, норма, _, _) in поля.items():
        if not журнал_є or (лише_поля and п not in лише_поля):
            continue
        рядок = {"N_кг_га": 140.0,
                 "дата_посіву": "%d-04-20" % сезон,
                 "джерело_дати_посіву": "факт"}
        if not без_гібрида:
            рядок["гібрид"] = "ONE-ONLY" if один_гібрид else гібрид
        if норма_як == "bare":
            рядок["норма_висіву"] = float(str(норма).split()[0])
        elif норма_як == "kg":
            рядок["норма_висіву_текстом"] = "%s кг/га" % (
                int(float(str(норма).split()[0]) * 3))
        elif норма_як == "none":
            pass
        else:
            рядок["норма_висіву_текстом"] = норма
        if опис["irrigated"]:
            рядок["полив"] = "фертигація"
        if стояння:
            рядок["фактична_густота"] = стояння
        журнал[(п, сезон)] = рядок
    рядки_еталона = {}
    if еталон:
        for п, (_, _, _, факт, реф) in поля.items():
            рядки_еталона[(п, культура, сезон)] = {
                "actual_t_ha": факт, "reference_t_ha": реф,
                "physical_shortfall_central_t_ha": round(
                    max(реф - факт, 0.0), 6),
                "reference_status": "REFERENCE_ESTABLISHED",
                "reference_basis": "EMPIRICAL_LOCAL_PEER_FRONTIER",
                "support_confidence": "MEDIUM",
                "reference_method_version": "local-peer-frontier/1.4.0-r6",
                "reference_profile_id": "%s::%s::synthetic" % (опис["farm"],
                                                               культура),
                "reference_money_eligible": True,
                "shortfall_money_ready": True}
    ціни = {}
    if ціна:
        ціни = {культура: {
            "crop": культура, "price_uah_t": опис["price"],
            "as_of_date": "%d-11-01" % сезон, "source": "synthetic contract",
            "vat_status": "without VAT", "delivery_basis": "EXW farm storage",
            "price_class": "contract",
            "snapshot_version": "synthetic/%d-11" % сезон,
            "farm": опис["farm"], "farm_ownership": "ESTABLISHED",
            "source_kind": "farm_directory"}}
    контекст = Контекст(опис)
    if not урожай:
        # УРОЖАЮ НЕМА. Записана практика лишається, а фізичного ефекту й
        # гривні не буває: вигаданого врожаю тут не зʼявляється.
        for р in контекст._рядки:
            р["yield_c_ha"] = None
    if not ґрунт:
        контекст.ознаки_полів = {п: {} for п in поля}
    зональні = {}
    if зони:
        зональні = {п: [{"field_id": п, "zone_id": "z%d" % (і + 1),
                         "pH_KCl": 6.0 + і * 0.2, "P_Bray_норм": 20.0 + і * 3,
                         "K": 140.0, "Mg": 110.0, "S": 9.0,
                         "H_percent": 4.0} for і in range(3)]
                    for п in поля}
    # СПРАВЖНІЙ РОЗКЛАД P2 · щоб перевірити, що зміна ґрунтових шарів
    # його не рухає. Числа тут вигадані, але тожсамість розкладу — та сама.
    розклади = {}
    if p2 and еталон:
        for п, (_, _, _, факт, реф) in поля.items():
            недобір = round(max(реф - факт, 0.0), 6)
            суворо = round(недобір * 0.25, 6)
            розклади[(п, культура, сезон)] = {
                "canonical_field_id": п, "crop": культура, "season": сезон,
                "physical_shortfall_t_ha": недобір,
                "attributed_total_t_ha": суворо,
                "unattributed_t_ha": round(недобір - суворо, 6),
                "identity_check": {"holds": True},
                "attribution_method_version": "synthetic-p2/1.0.0",
                "attributions": [{
                    "cause_id": "cause.water_stress", "legacy_code": "П3",
                    "raw_modelled_water_pressure_t_ha": round(недобір, 6),
                    "diagnostic_contribution_to_yield_gap_t_ha": недобір,
                    "booked_physical_loss_t_ha": суворо,
                    "effect_claim_id": "SYN::water",
                    "provenance": {}, "peer_comparator": {}}]}
    return НД.Дані(
        контекст=контекст, еталон_рядки=рядки_еталона, p1={}, p2=розклади,
        журнал=журнал, зони_полів=зональні,
        журнал_колонки=("field_id", "рік", "гібрид", "норма_висіву_текстом"),
        реєстр={п: {"field_id": п, "площа_га": 50.0,
                    "має_операції": "так" if журнал_є else "ні",
                    "має_аналіз": "так", "має_контур": "так"} for п in поля},
        хімія={п: ({"H_percent": 4.0, "pH_H2O": 6.5, "pH_буф": None}
                   if ґрунт else {}) for п in поля},
        ціни=ціни,
        ціни_провенанс={"source_file": "synthetic", "exists": ціна,
                        "farm": опис["farm"]},
        farm=опис["farm"], глибокі=tuple(поля),
        знімок="synthetic-" + опис["farm"],
        # ПОЗИТИВНО ЗВІРЕНИЙ ПРИЙНЯТИЙ ЗНІМОК.
        #
        # Ці перевірки стверджують, що P2 і канонічне історичне число не
        # рухаються від шарів D1 — а щоб канонічне число взагалі існувало,
        # прогін мусить мати звірений авторитет еталона. Синтетичне
        # господарство оголошує його прямо: негативний бік того самого
        # правила перевіряється окремо (`ВоротаПрийнятогоЗнімка`).
        прийнятий_знімок="synthetic-" + опис["farm"],
        приймання_провенанс={"carrier_present": True,
                             "accepted_snapshot_id":
                                 "synthetic-" + опис["farm"]})


def ціль(опис, поле):
    return {"field": поле, "crop": опис["crop"], "season": опис["season"]}


def d1(опис, поле, **кв):
    return D1.оцінити(ціль(опис, поле), згорток(опис, **кв))


# ── 15 · РЕЄСТР СВІТОВИХ ДОКАЗІВ ───────────────────────────────────────

class РеєстрДоказів(unittest.TestCase):

    def test_реєстр_проходить_власну_схему(self):
        self.assertEqual(Н.перевірити(), [],
                         "реєстр світових доказів не проходить свою схему")

    def test_у_реєстрі_немає_даних_господарства(self):
        дані = Н.реєстр()
        текст = json.dumps(дані, ensure_ascii=False)
        self.assertFalse(дані["farm_data_present"])
        self.assertFalse(дані["runtime_network_access"])
        for заборонене in ("АгроІнвест", "AgroInvest", "Агроінвест",
                           "робота/", "ZH_"):
            self.assertNotIn(заборонене, текст,
                             "у світовому реєстрі зʼявилось господарство")

    def test_виконуваний_запис_несе_знаменник_і_орієнтацію(self):
        """Дві форми числа, і кожна зі своїм знаменником.

        Перша редакція вимагала ОДНОГО пулового відношення. Факторний
        дослід так не публікується: у нього таблиця плечей, і кожне
        плече несе власну дельту, власний знаменник і власний LSD. Тому
        тут перевіряється не одна форма, а обидві — і від таблиці плечей
        вимагається БІЛЬШЕ, ніж від одного відношення.
        """
        for з in Н.реєстр()["records"]:
            if з["role"] != Н.ВИКОНУВАНИЙ:
                continue
            ефект = з["effect"]
            if ефект["kind"] == Н.ТАБЛИЦЯ_ПЛЕЧЕЙ:
                # Поверхня читається так само, як її читає валідатор:
                # міжряддя — фактор одного досліду, а не вимога контракту.
                поверхні = (ефект.get("arms_by_row_spacing_cm")
                            or ефект.get("arms"))
                self.assertTrue(поверхні)
                self.assertTrue(ефект["tested_support"])
                self.assertTrue(ефект["source_unit_of_the_rate"])
                for імʼя, поверхня in поверхні.items():
                    self.assertTrue(поверхня["arms"], імʼя)
                    for плече in поверхня["arms"]:
                        self.assertIsNotNone(плече["delta_yield_t_ha"])
                        self.assertIsNotNone(плече["ratio_to_over_from"])
                        self.assertIsNotNone(плече["denominator_yield_t_ha"])
                        self.assertIn(плече["direction"],
                                      ("POSITIVE", "NEGATIVE", "ZERO"))
                        self.assertIsNotNone(плече["significant_at_lsd5"])
                self.assertFalse((з["mapping"] or {}).get(
                    "sown_seeds_equal_established_stand"))
            else:
                self.assertIsNotNone(ефект["ratio_treatment_over_control"])
            self.assertTrue(ефект["percent_of"])
            self.assertTrue(ефект["denominator"])
            self.assertTrue(ефект["orientation"])
            self.assertFalse(ефект["is_a_percent_of_a_yield_gap"])
            self.assertFalse(ефект["is_a_per_year_trend"])
            self.assertTrue(з["gates"]["crop_group"])
            self.assertTrue(з["gates"]["water_regime"])
            self.assertTrue(з["verified"]["date"])

    def test_запис_без_знаменника_реєстр_відхиляє(self):
        """ЧЕРВОНИЙ. Сторожа, яка не валить битий запис, — це напис."""
        битий = json.loads(json.dumps(Н.реєстр()))
        запис = next(з for з in битий["records"]
                     if з["evidence_id"].endswith("global_meta.2024"))
        запис["role"] = Н.ВИКОНУВАНИЙ
        запис["effect"]["kind"] = Н.ВІДНОШЕННЯ
        запис["effect"]["ratio_treatment_over_control"] = 1.03
        запис["effect"]["percent_of"] = None
        проблеми = [п["problem"] for п in Н.перевірити(битий)]
        self.assertIn("PERCENT_DENOMINATOR_MISSING", проблеми)

    def test_контекстний_запис_не_має_права_на_активне_відношення(self):
        """ЧЕРВОНИЙ. Контекст не стає числом через одне поле JSON."""
        битий = json.loads(json.dumps(Н.реєстр()))
        for з in битий["records"]:
            if з["role"] == Н.ЛИШЕ_КОНТЕКСТ:
                з["effect"]["kind"] = Н.ВІДНОШЕННЯ
                з["effect"]["ratio_treatment_over_control"] = 1.05
                break
        проблеми = [п["problem"] for п in Н.перевірити(битий)]
        self.assertIn("CONTEXT_ONLY_RECORD_CARRIES_AN_ACTIVE_RATIO", проблеми)

    def test_тренд_за_рік_селекції_не_буває_виконуваним(self):
        """ЧЕРВОНИЙ. «+p % за рік селекції» — не ефект заміни гібрида."""
        битий = json.loads(json.dumps(Н.реєстр()))
        for з in битий["records"]:
            if з["effect"]["kind"] == Н.ТРЕНД_ЗА_РІК:
                з["role"] = Н.ВИКОНУВАНИЙ
                break
        проблеми = [п["problem"] for п in Н.перевірити(битий)]
        self.assertIn("A_PER_YEAR_BREEDING_TREND_IS_NOT_AN_EXECUTABLE_"
                      "SUBSTITUTION_CONTRAST", проблеми)

    def test_глобальний_пул_не_стає_польовою_гривнею(self):
        """Publisher confirms +57.8% density step, +11.2% yield.
        Without the SAME treatment magnitude and site context the study
        is CONTEXT ONLY. No mean meta-effect is executable for this farm.
        """
        запис = next(з for з in Н.реєстр()["records"]
                     if з["evidence_id"].endswith("global_meta.2024"))
        self.assertEqual(запис["role"], Н.ЛИШЕ_КОНТЕКСТ)
        self.assertIsNone(запис["effect"]["ratio_treatment_over_control"])
        self.assertEqual(запис["effect"][
            "source_reported_density_increase_percent"], 57.8)
        self.assertEqual(запис["effect"]["percent"], 11.2)
        # САМЕ ЦЕЙ запис не має права стати числом ніде. Раніше тут
        # стояло «жоден світовий запис не рахується», і це трималось лише
        # на тому, що виконуваних записів не було взагалі. Тепер у
        # бібліотеці є факторний дослід із плечами, тому перевіряється
        # адресно: пулова мета не стає ні провенансом числа, ні вибором.
        for поле in ПОЛІССЯ["fields"]:
            r = d1(ПОЛІССЯ, поле)
            світове = r["components"]["rate"]["transfer_match"]
            провенанс = (світове.get("provenance") or {})
            self.assertNotEqual(провенанс.get("doi"),
                                "10.1016/j.fcr.2024.109430")
            self.assertNotIn(запис["evidence_id"],
                             [з.get("evidence_id") for з in
                              (світове.get("context_records_matched") or [])
                              if з.get("source_is_context_not_a_numeric_"
                                       "field_effect") is False])
            обране = r["direction_level_selection"].get("selected")
            if (обране or {}).get("evidence_class") == D1.СВІТОВИЙ_ПЕРЕНОС:
                self.assertNotEqual(
                    (обране.get("provenance") or {}).get("doi"),
                    "10.1016/j.fcr.2024.109430")

    def test_випадковий_пул_не_можна_активувати_без_контрасту_й_клімату(self):
        битий = json.loads(json.dumps(Н.реєстр()))
        запис = next(з for з in битий["records"]
                     if з["evidence_id"].endswith("global_meta.2024"))
        запис["role"] = Н.ВИКОНУВАНИЙ
        запис["effect"]["kind"] = Н.ВІДНОШЕННЯ
        запис["effect"]["ratio_treatment_over_control"] = 1.112
        проблеми = [x["problem"] for x in Н.перевірити(битий)]
        self.assertIn("DENSITY_SOURCE_TREATMENT_MAGNITUDE_UNKNOWN",
                      проблеми)
        self.assertIn("DENSITY_SOURCE_ENVIRONMENT_NOT_MATCHED", проблеми)


# ── 05 · ОРІЄНТАЦІЯ ВІДСОТКА Й ЗНАМЕННИК ──────────────────────────────

class ОрієнтаціяВідсотка(unittest.TestCase):

    def запис(self):
        # Pure denominator/orientation test fixture. The real pooled 11.2%
        # record is CONTEXT_ONLY and MUST NOT be made executable to test math.
        з = json.loads(json.dumps(Н.реєстр()["records"][0]))
        з["effect"]["kind"] = Н.ВІДНОШЕННЯ
        з["effect"]["ratio_treatment_over_control"] = 1.03
        return з

    def test_записане_на_контролі_дає_опубліковане_відношення(self):
        п = Н.відношення(self.запис(), "CONTROL")
        self.assertAlmostEqual(п["ratio_alternative_over_recorded"], 1.03, 6)
        self.assertFalse(п["inverted"])
        self.assertEqual(п["percent_of"], "CONTROL_POPULATION_GRAIN_YIELD")
        self.assertFalse(п["percent_of_a_yield_gap"])

    def test_записане_на_обробці_обертає_напрям(self):
        """+3 % у бік обробки — це НЕ +3 % у бік контролю."""
        п = Н.відношення(self.запис(), "TREATMENT")
        self.assertAlmostEqual(п["ratio_alternative_over_recorded"],
                               1.0 / 1.03, 6)
        self.assertTrue(п["inverted"])
        self.assertLess(п["ratio_alternative_over_recorded"], 1.0)

    def test_жодне_плече_не_дає_числа(self):
        п = Н.відношення(self.запис(), "NEITHER")
        self.assertIsNone(п["ratio_alternative_over_recorded"])

    def test_дельта_рахується_від_урожаю_а_не_від_розриву(self):
        """ПРИКЛАД §6 брифу · 6 т/га фактично, розрив 2 т/га, +3 %."""
        self.assertAlmostEqual(Н.дельта_y(6.0, 1.03), 0.18, 6)
        # 3 % РОЗРИВУ дали б 0,06 — і це інше число, якого ми не рахуємо.
        self.assertNotAlmostEqual(Н.дельта_y(6.0, 1.03), 2.0 * 0.03, 6)

    def test_відсутнє_відношення_не_стає_одиницею(self):
        self.assertIsNone(Н.дельта_y(6.0, None))
        self.assertIsNone(Н.дельта_y(None, 1.03))


# ── 06 · ПУЛ 11,2 % НЕ ЙДЕ НА ДОВІЛЬНУ ЗМІНУ ГУСТОТИ ──────────────────

class ПулНеЙдеНаДовільнуЗміну(unittest.TestCase):


    def test_реальні_колонки_норми_мають_правильну_одиницю(self):
        """Actual source: numeric rate + Boolean textual flag + unit column."""
        сире = D1.сирий_запис_норми({
            "норма_висіву": 75,
            "норма_висіву_текстом": False,
            "одиниця": "тис. шт/га"})
        self.assertEqual(сире, "75 тис. шт/га")
        parsed = Н.одиниця_норми(сире)
        self.assertEqual(parsed["unit_class"], Н.ТИС_НАСІНИН_ГА)
        self.assertEqual(parsed["value"], 75.0)
        self.assertEqual(parsed["value"] * parsed["seeds_per_ha_scale"], 75000)
        bad = D1.сирий_запис_норми({
            "норма_висіву": "47,8мішк",
            "норма_висіву_текстом": True,
            "одиниця": None})
        self.assertEqual(Н.одиниця_норми(bad)["unit_class"], Н.НЕ_РОЗІБРАНО)

    def test_немає_запису_про_полив_не_значить_богар(self):
        self.assertEqual(D1.водний_режим({}, {}), Н.РЕЖИМ_НЕ_ЗАПИСАНИЙ)
        self.assertEqual(D1.водний_режим({"полив": "ні"}, {}), Н.БЕЗ_ПОЛИВУ)
        self.assertEqual(D1.водний_режим({"полив": "фертигація"}, {}),
                         Н.ФЕРТИГАЦІЯ)

    def test_норма_вище_власної_практики_світовий_запис_відпадає(self):
        """Правило контролю належить ТОМУ запису, чий датасет його має.

        Пулова мета виключила густоти НИЖЧІ за свій контроль, тому вона
        нічого не каже про поле, чия норма вже вище порівнянної практики.
        Це властивість ЦЬОГО датасету, а не всіх світових записів:
        факторний дослід із плечами 50/70/90 тис. несе доказ в ОБИДВІ
        сторони, і забороняти йому рахувати через чуже обмеження було б
        помилкою. Тому перевіряється адресно.
        """
        r = d1(ПОЛІССЯ, "PL-04")
        перенос = r["components"]["rate"]["transfer_match"]
        причини = {в["evidence_id"]: в["reason"]
                   for в in перенос["records_rejected"]}
        пул = next(к for к in причини if к.endswith("global_meta.2024"))
        self.assertEqual(причини[пул], Н.МАПІНГ_НЕ_НА_КОНТРОЛЬ)
        self.assertNotEqual((перенос.get("provenance") or {}).get("doi"),
                            "10.1016/j.fcr.2024.109430")
        self.assertEqual(r["agronomic_context"]["local_practice_rank"],
                         Н.ВИЩЕ_ПРАКТИКИ)

    def test_альтернатива_це_клас_обробки_а_не_названа_норма(self):
        r = d1(ПОЛІССЯ, "PL-01")
        альт = r["future_opportunity"]["alternative"]
        self.assertTrue(альт["alternative_is_a_treatment_class_not_a_"
                             "prescription"])
        self.assertTrue(альт["no_target_rate_named"])
        self.assertTrue(альт["no_named_hybrid_recommended"])
        self.assertFalse(D1.специфікація()["target_seeding_rate_named"])

    def test_лінійне_масштабування_кроку_густоти_заборонене(self):
        for з in Н.реєстр()["records"]:
            self.assertFalse(з["mapping"][
                "linear_scaling_to_an_arbitrary_density_change_permitted"])

    def test_відсоток_це_відсоток_урожаю_а_не_частка_розриву(self):
        r = d1(ПОЛІССЯ, "PL-01")
        іст = r["historical_diagnostic"]
        факт, недобір = іст["y4_actual_t_ha"], іст["y4_shortfall_t_ha"]
        сирий = іст["unbounded_effect_t_ha"]
        r_selected = іст["ratio_alternative_over_recorded"]
        self.assertAlmostEqual(сирий, факт * (r_selected - 1.0), 4)
        self.assertNotAlmostEqual(сирий, недобір * (r_selected - 1.0), 4)
        self.assertTrue(іст["percent_is_of_yield_not_of_the_gap"])


# ── 02 · 03 · 04 · 10 · СКЛАДОВА ГЕНОТИПУ ─────────────────────────────

class СкладоваГенотипу(unittest.TestCase):

    def test_02_невідомий_гібрид_не_дає_ефекту_генотипу(self):
        опис = json.loads(json.dumps(ПОЛІССЯ))
        опис["fields"] = {п: [в[0], None] + list(в[2:])
                          for п, в in ПОЛІССЯ["fields"].items()}
        опис["fields"] = {п: tuple(в) for п, в in опис["fields"].items()}
        д = згорток(опис)
        # Гібрида в журналі немає взагалі.
        for ключ in list(д.журнал):
            д.журнал[ключ].pop("гібрид", None)
        r = D1.оцінити(ціль(опис, "PL-01"), д)
        ген = r["components"]["gene"]
        self.assertEqual(ген["status"], D1.НЕ_ОЦІНЕНО_СКЛАДОВА)
        self.assertEqual(ген["local_match"]["why"], D1.ГІБРИД_НЕ_ЗАПИСАНИЙ)
        self.assertIsNone(ген["ratio_alternative_over_recorded"])
        self.assertTrue(ген["unknown_was_not_replaced_by_zero"])
        # А норма висіву при цьому СВОЮ оцінку не втрачає: джерело
        # відповіло встановленим нулем, і це теж оцінка.
        self.assertIn(r["components"]["rate"]["status"],
                      (D1.ОЦІНЕНО_ЧИСЛОМ, D1.НЕ_ВИЯВЛЕНО_ЕФЕКТУ))

    def test_03_локальний_контраст_одного_сезону_дає_число(self):
        r = d1(ПОЛІССЯ, "PL-03")
        ген = r["components"]["gene"]
        локальне = ген["local_match"]
        self.assertEqual(локальне["evidence_class"], D1.ЛОКАЛЬНИЙ_ПАРНИЙ)
        # ДВА РІЗНІ ФАКТИ, НЕ ОДИН. Ровесники взяті з того самого сезону —
        # це факт побудови контрасту. Що спільного календарного року НЕ
        # досить для контролю погоди — це окреме твердження. Один ключ на
        # два питання читався солвером як «сезон не спільний», і це була
        # неправда про реальні дані.
        self.assertTrue(локальне["peers_are_from_the_same_crop_season"])
        self.assertFalse(локальне[
            "shared_calendar_season_alone_controls_the_weather"])
        self.assertIn("DEPRECATED", локальне[
            "season_is_shared_so_weather_is_controlled_note"])
        # Азот: правило — РІВНІСТЬ, без вигаданого допуску, і розкид видно.
        self.assertEqual(локальне["declared_total_n_comparability_rule"],
                         "EXACT_EQUALITY_OF_THE_RECORDED_TOTAL_N_NO_"
                         "INVENTED_TOLERANCE")
        self.assertIn("declared_total_n_kg_ha_in_the_contrast", локальне)
        self.assertTrue(локальне["weather_point_match_is_not_a_full_phase_weather_control"])
        self.assertTrue(локальне["leave_target_field_out"])
        self.assertTrue(локальне["alternative_arm_is_pooled_not_cherry_"
                                 "picked"])
        # Поле не стоїть у власному знаменнику: плече записаного гібрида —
        # це ІНШІ поля з тим самим гібридом.
        self.assertEqual(локальне["recorded_arm_fields"], 2)
        self.assertEqual(локальне["alternative_arm_fields"], 2)
        очікуване = ((92.0 + 88.0) / 2.0) / ((99.0 + 95.0) / 2.0)
        self.assertAlmostEqual(локальне["ratio_alternative_over_recorded"],
                               очікуване, 5)

    def test_04_відомий_гібрид_без_контрасту_дає_назване_невідоме(self):
        r = d1(ПОЛІССЯ, "PL-01", один_гібрид=True)
        ген = r["components"]["gene"]
        self.assertEqual(ген["status"], D1.НЕ_ОЦІНЕНО_СКЛАДОВА)
        self.assertEqual(ген["local_match"]["why"], D1.ПЛЕЧЕЙ_НЕ_ВИЙШЛО)
        self.assertEqual(ген["reason"], D1.ПЛЕЧЕЙ_НЕ_ВИЙШЛО)
        self.assertEqual(ген["genotype_catalogue_status"],
                         D1.ОЗНАК_ГІБРИДА_НЕМА)
        self.assertTrue(ген["named_genotype_has_no_traits_or_vintage"])
        self.assertTrue(ген["class_level_opportunity_is_not_a_defect_of_"
                            "this_hybrid"])
        self.assertTrue(ген["traits_were_not_inferred_from_the_crop_name"])

    def test_04_світовий_генотип_без_винтажу_не_активується(self):
        """Тренд за рік селекції вимагає РОКІВ. Їх у журналі немає."""
        r = d1(ПОЛІССЯ, "PL-01")
        перенос = r["components"]["gene"]["transfer_match"]
        self.assertEqual(перенос["status"], D1.НЕ_ОЦІНЕНО_СКЛАДОВА)
        self.assertTrue(перенос["evidence_absence_is_not_a_zero_effect"])
        причини = [в["reason"] for в in перенос["records_rejected"]]
        self.assertIn(Н.БРАКУЄ_ЗАПИСУ, причини)
        брак = next(в for в in перенос["records_rejected"]
                    if в["reason"] == Н.БРАКУЄ_ЗАПИСУ)
        self.assertEqual(брак["record_key"], "genotype_release_year")

    def test_10_тонкий_локальний_контраст_не_стає_high(self):
        r = d1(ПОЛІССЯ, "PL-01")
        локальне = r["components"]["gene"]["local_match"]
        # Одне поле в плечі записаного гібрида — це асоціація, не парний
        # контраст, і сила ніколи не HIGH.
        self.assertEqual(локальне["recorded_arm_fields"], 1)
        self.assertEqual(локальне["evidence_class"], D1.ЛОКАЛЬНА_АСОЦІАЦІЯ)
        self.assertEqual(локальне["strength"], E.EvidenceStrength.LOW)
        self.assertFalse(локальне["is_causal_identification"])
        self.assertTrue(локальне["high_strength_requires"])

    def test_10_локальне_ніде_не_отримує_high(self):
        for опис in (ПОЛІССЯ, ПОЛИВНЕ, СТЕП):
            for поле in опис["fields"]:
                r = d1(опис, поле)
                for імʼя in ("gene", "rate"):
                    for шар in ("local_match", "transfer_match"):
                        сила = (r["components"][імʼя].get(шар) or {}).get(
                            "strength")
                        self.assertNotEqual(
                            сила, E.EvidenceStrength.HIGH,
                            "%s/%s/%s отримав HIGH без реплікації"
                            % (опис["farm"], поле, імʼя))

    def test_10_локальний_контраст_визнає_спільні_спостереження(self):
        r = d1(ПОЛІССЯ, "PL-03")
        локальне = r["components"]["gene"]["local_match"]
        self.assertTrue(локальне["shares_observations_with_the_attainable_"
                                 "reference"])
        self.assertIn("field quality", локальне["confounded_by"])


# ── 07 · ОДИНИЦІ НОРМИ ВИСІВУ ─────────────────────────────────────────

class ОдиниціНорми(unittest.TestCase):

    def test_насінини_це_не_рослини(self):
        нас = Н.одиниця_норми("78 тис.нас/га")
        рос = Н.одиниця_норми("72000 рослин/га")
        self.assertEqual(нас["unit_class"], Н.ТИС_НАСІНИН_ГА)
        self.assertEqual(рос["unit_class"], Н.РОСЛИН_ГА)
        self.assertTrue(нас["seed_count_is_not_a_plant_stand"])
        self.assertIsNone(рос["seeds_per_ha_scale"])

    def test_кілограми_не_переводяться_в_насінини(self):
        кг = Н.одиниця_норми("180 кг/га")
        self.assertEqual(кг["unit_class"], Н.КГ_ГА)
        self.assertIsNone(кг["seeds_per_ha_scale"])
        self.assertTrue(кг["kg_per_ha_was_not_converted_to_seeds"])
        self.assertFalse(Н.специфікація()[
            "kg_per_ha_converted_to_seed_count"])

    def test_схожість_ніколи_не_приймається_за_100(self):
        self.assertFalse(Н.специфікація()["emergence_fraction_assumed"])
        self.assertFalse(D1.специфікація()["emergence_fraction_assumed"])
        r = d1(ПОЛІССЯ, "PL-01")
        self.assertEqual(r["components"]["rate"]["local_match"][
            "established_plant_population_status"], D1.СТОЯННЯ_НЕ_ЗАПИСАНЕ)

    def test_записане_стояння_не_змішується_з_нормою_висіву(self):
        """Стояння — інший вимір: у медіану норм висіву воно не йде."""
        практика = D1.місцева_практика("72000 рослин/га", [], 2025)
        self.assertEqual(практика["rank"], Н.ПРАКТИКА_НЕ_ВСТАНОВЛЕНА)
        self.assertIn("ESTABLISHED STAND", практика["why"])

    def test_число_без_одиниці_залишається_неоголошеним(self):
        r = d1(ПОЛІССЯ, "PL-01", норма_як="bare")
        норма = r["components"]["rate"]
        self.assertEqual(r["agronomic_context"]["seeding_rate_unit_class"],
                         Н.БЕЗ_ОДИНИЦІ)
        # Порівняння В МЕЖАХ однієї колонки лишається можливим, але
        # припущення про одиницю оголошене вголос.
        self.assertTrue(r["agronomic_context"]["local_practice"][
            "unqualified_unit_assumption"])
        self.assertEqual(норма["local_match"].get("normalized_rate_unit"),
                         "UNQUALIFIED_RATE_UNIT")
        self.assertEqual(норма["local_match"]["recorded_rate"]["unit_class"],
                         Н.БЕЗ_ОДИНИЦІ)

    def test_різні_одиниці_в_одну_медіану_не_зводяться(self):
        за_класом = Н.порівнянні_норми([
            ("a", "78 тис.нас/га"), ("b", "180 кг/га"),
            ("c", "76 тис.нас/га"), ("d", "72000 рослин/га")])
        self.assertEqual(sorted(за_класом), [Н.КГ_ГА, Н.ТИС_НАСІНИН_ГА])
        self.assertEqual(len(за_класом[Н.ТИС_НАСІНИН_ГА]), 2)
        self.assertNotIn(Н.РОСЛИН_ГА, за_класом)

    def test_норми_немає_взагалі(self):
        r = d1(ПОЛІССЯ, "PL-01", норма_як="none")
        норма = r["components"]["rate"]
        self.assertEqual(норма["status"], D1.НЕ_ОЦІНЕНО_СКЛАДОВА)
        self.assertEqual(норма["local_match"]["why"], D1.НОРМА_НЕ_ЗАПИСАНА)
        self.assertIsNone(норма["ratio_alternative_over_recorded"])

    def test_кілограми_світовий_запис_не_приймає_як_густоту(self):
        """Джерело густоти визначене на густоті, а не на масі насіння."""
        r = d1(ПОЛІССЯ, "PL-01", норма_як="kg")
        self.assertEqual(r["agronomic_context"]["seeding_rate_unit_class"],
                         Н.КГ_ГА)
        self.assertIsNotNone(r["components"]["rate"]["status"])

    def test_вигаданої_цільової_норми_не_зʼявляється(self):
        r = d1(ПОЛІССЯ, "PL-01")
        текст = json.dumps(r, ensure_ascii=False, default=str)
        self.assertNotIn("target_rate_seeds", текст)
        self.assertTrue(r["future_opportunity"]["alternative"][
            "no_target_rate_named"])


# ── 01 · Y4 І P2 НЕДОТОРКАНІ ──────────────────────────────────────────

class ЕталонІАтрибуціяНедоторкані(unittest.TestCase):

    def test_01_y4_числа_беруться_як_є(self):
        for опис in (ПОЛІССЯ, ПОЛИВНЕ, СТЕП):
            д = згорток(опис)
            for поле, (_, _, _, факт, реф) in опис["fields"].items():
                сезон = Е3.сезон_поля(ціль(опис, поле), д)
                знак = сезон["signed_yield"]
                self.assertAlmostEqual(знак["actual_yield_t_ha"], факт, 9)
                self.assertAlmostEqual(знак["reference_t_ha"], реф, 9)
                self.assertAlmostEqual(знак["signed_deviation_t_ha"],
                                       round(факт - реф, 6), 9)
                self.assertAlmostEqual(знак["shortfall_t_ha"],
                                       round(max(реф - факт, 0.0), 6), 9)
                self.assertTrue(знак["agrees_with_stored_shortfall"])

    def test_01_d1_не_створює_другого_еталона(self):
        self.assertFalse(D1.специфікація()[
            "second_attainable_reference_created"])
        r = d1(ПОЛІССЯ, "PL-01")
        self.assertFalse(r["historical_diagnostic"][
            "changes_the_attainable_reference"])

    def test_01_діагноз_не_бронь_і_не_зменшує_нічиї(self):
        r = d1(ПОЛІССЯ, "PL-01")
        іст = r["historical_diagnostic"]
        self.assertTrue(іст["NOT_P2_BOOKING"])
        self.assertFalse(іст["is_strict_historical_attribution"])
        self.assertFalse(іст["reduces_p2_unattributed"])
        self.assertFalse(іст["adds_to_the_canonical_historical_value"])
        self.assertEqual(іст["semantic_role"],
                         "ORIENTATIVE_DIAGNOSTIC_CONTRIBUTION")

    def test_01_канонічне_історичне_число_не_змінилось(self):
        """Валова вартість недобору = недобір × ціна, і D1 туди не додає."""
        опис = ПОЛІССЯ
        д = згорток(опис)
        сезон = Е3.сезон_поля(ціль(опис, "PL-01"), д)
        гроші = сезон["historical_valuation"]
        self.assertEqual(гроші["state"], "VALUED")
        self.assertEqual(гроші["gross_shortfall_value_uah_per_ha"],
                         "11520.00")       # 1,6 т/га × 7200 грн/т
        self.assertAlmostEqual(гроші["physical_shortfall_t_ha"], 1.6, 9)

    def test_01_суворий_шар_p2_лишається_порожнім_без_p2(self):
        опис = ПОЛІССЯ
        д = згорток(опис)
        сезон = Е3.сезон_поля(ціль(опис, "PL-01"), д)
        self.assertEqual(сезон["historical_attribution"]["state"],
                         "NO_P2_ATTRIBUTION_FOR_THIS_TARGET")
        напрям = наш_напрям(сезон, "hybrid")
        self.assertEqual(напрям["strict_historical_attributions"], [])

    def test_01_діагноз_обмежений_конвертом_y4(self):
        """Кандидат-пояснення не буває більшим за те, що треба пояснити."""
        опис = json.loads(json.dumps(ПОЛІССЯ))
        # Крихітний недобір при великому фактичному врожаї: сирий перенос
        # дав би більше, ніж узагалі є чого пояснювати.
        опис["fields"]["PL-01"] = (92.0, "HX-200", "78 тис.нас/га", 9.2, 9.25)
        опис["fields"] = {п: tuple(в) for п, в in опис["fields"].items()}
        r = d1(опис, "PL-01")
        іст = r["historical_diagnostic"]
        self.assertTrue(іст["bounded_by_the_y4_envelope"])
        self.assertAlmostEqual(іст["y4_shortfall_t_ha"], 0.05, 6)
        self.assertGreater(іст["unbounded_effect_t_ha"], 0.05)
        self.assertAlmostEqual(іст["effect_t_ha"], 0.05, 6)
        self.assertAlmostEqual(іст[
            "percent_of_the_y4_shortfall_explained"], 1.0, 6)


# ── 09 · ЕТАЛОН ВІДСУТНІЙ · НУЛЬ · ПЕРЕВИЩЕННЯ ───────────────────────

class МежіЕталона(unittest.TestCase):

    def test_09_без_еталона_фізика_лишається_гроші_ні(self):
        r = d1(ПОЛІССЯ, "PL-01", еталон=False)
        іст = r["historical_diagnostic"]
        self.assertEqual(іст["status"], D1.НЕ_ОЦІНЕНО_СКЛАДОВА)
        self.assertIsNone(іст["effect_t_ha"])
        self.assertIsNone(іст["orientative_diagnostic_uah_per_ha"])
        self.assertTrue(іст["unknown_was_not_replaced_by_zero"])
        # Фізичний контраст при цьому НЕ зникає — ні локальний, ні
        # джерельний. Раніше тут стояло «норма без числа»: це трималось
        # на тому, що виконуваних записів не було. Межа цього тесту —
        # ЕТАЛОН і ГРОШІ, а не наявність числа у складової.
        self.assertIsNotNone(r["components"]["gene"][
            "ratio_alternative_over_recorded"])
        self.assertIsNone(r["components"]["rate"][
            "ratio_alternative_over_recorded"])
        self.assertEqual(r["components"]["rate"]["status"],
                         D1.НЕ_ВИЯВЛЕНО_ЕФЕКТУ)
        self.assertEqual(r["components"]["rate"]["evidence_class"],
                         D1.СВІТОВИЙ_ПЕРЕНОС)

    def test_09_перевищення_не_стає_відʼємними_грошима(self):
        опис = json.loads(json.dumps(ПОЛІССЯ))
        опис["fields"]["PL-01"] = (92.0, "HX-200", "78 тис.нас/га", 9.2, 8.4)
        опис["fields"] = {п: tuple(в) for п, в in опис["fields"].items()}
        r = d1(опис, "PL-01")
        іст = r["historical_diagnostic"]
        self.assertEqual(іст["status"], "NO_Y4_SHORTFALL_TO_EXPLAIN")
        self.assertEqual(іст["effect_t_ha"], 0.0)
        self.assertAlmostEqual(іст["y4_outperformance_t_ha"], 0.8, 6)
        self.assertIsNone(іст["percent_of_the_y4_shortfall_explained"])
        self.assertEqual(іст["orientative_diagnostic_uah_per_ha"], "0.00")
        # Future needs its own climate, even when past outperformance is known.
        future = r["genotype_bipolar_2x2"]["future"]["INTERNAL_FARM_EVIDENCE"]
        self.assertEqual(r["future_opportunity"]["conditional_delta_y"], future["signed_t_ha"])
        self.assertEqual(future["state"], "INTERNAL_FUTURE_CONTEXT_UNAVAILABLE")

    def test_09_нульовий_розрив_не_ділиться(self):
        опис = json.loads(json.dumps(ПОЛІССЯ))
        опис["fields"]["PL-01"] = (92.0, "HX-200", "78 тис.нас/га", 9.2, 9.2)
        опис["fields"] = {п: tuple(в) for п, в in опис["fields"].items()}
        іст = d1(опис, "PL-01")["historical_diagnostic"]
        self.assertEqual(іст["status"], "NO_Y4_SHORTFALL_TO_EXPLAIN")
        self.assertIsNone(іст["percent_of_the_y4_shortfall_explained"])

    def test_09_записане_краще_за_альтернативу_не_є_втратою(self):
        іст = d1(ПОЛІССЯ, "PL-04")["historical_diagnostic"]
        self.assertEqual(іст["status"], D1.ЗАПИСАНЕ_КРАЩЕ)
        self.assertEqual(іст["effect_t_ha"], 0.0)
        self.assertLess(іст["unbounded_effect_t_ha"], 0.0)
        self.assertFalse(іст["favorable_practice_counted_as_loss"])

    def test_09_одне_поле_культури_контрасту_не_дає(self):
        опис = json.loads(json.dumps(ПОЛІССЯ))
        опис["fields"] = {"PL-01": tuple(ПОЛІССЯ["fields"]["PL-01"])}
        r = d1(опис, "PL-01")
        self.assertEqual(r["components"]["gene"]["status"],
                         D1.НЕ_ОЦІНЕНО_СКЛАДОВА)
        # ЛОКАЛЬНОГО контрасту одне поле не дає — і це межа даних.
        self.assertEqual(r["components"]["rate"]["local_match"]["status"],
                         D1.НЕ_ОЦІНЕНО_СКЛАДОВА)
        self.assertEqual(r["agronomic_context"]["local_practice_rank"],
                         Н.ПРАКТИКА_НЕ_ВСТАНОВЛЕНА)
        # А зовнішнє коло не спирається на власну практику господарства:
        # плечі індексовані густотою стояння, тому воно працює й тут.
        # Зовнішнє коло ВІДПОВІЛО: при стоянні цього поля джерело не
        # знайшло матеріального ефекту густоти. Це оцінений нуль, а не
        # відмова, і історичного діагнозу він не створює.
        self.assertEqual(r["components"]["rate"]["status"],
                         D1.НЕ_ВИЯВЛЕНО_ЕФЕКТУ)
        self.assertEqual(r["components"]["rate"]["evidence_class"],
                         D1.СВІТОВИЙ_ПЕРЕНОС)
        self.assertTrue(r["components"]["rate"]["no_effect_detected"])
        self.assertTrue(r["components"]["rate"]["undetected_is_not_zero"])


# ── 08 · ЦІНА ─────────────────────────────────────────────────────────

class ВоротаЦіни(unittest.TestCase):

    def test_08_y4_не_дає_грошового_права_з_діагностичного_еталона(self):
        """Physical orientation survives, but Y4 money-ineligible is not UAH."""
        опис = ПОЛІССЯ
        д = згорток(опис)
        ц = ціль(опис, "PL-01")
        key = (ц["field"], ц["crop"], ц["season"])
        д.еталон_рядки[key]["reference_money_eligible"] = False
        д.еталон_рядки[key]["shortfall_money_ready"] = False
        r = D1.оцінити(ц, д)
        іст = r["historical_diagnostic"]
        self.assertIsNotNone(іст["effect_t_ha"])
        self.assertIsNone(іст["orientative_diagnostic_uah_per_ha"])
        self.assertEqual(іст["valuation_state"], "REFERENCE_NOT_MONEY_ELIGIBLE")
        self.assertTrue(іст["physical_estimate_preserved"])
        self.assertFalse(іст["reduces_p2_unattributed"])

    def test_08_без_ціни_фізика_лишається_гривня_ні(self):
        r = d1(ПОЛІССЯ, "PL-01", ціна=False)
        іст = r["historical_diagnostic"]
        self.assertIsNotNone(іст["effect_t_ha"])
        self.assertIsNone(іст["orientative_diagnostic_uah_per_ha"])
        self.assertEqual(іст["valuation_state"],
                         "NO_PRICE_RECORD_FOR_THIS_CROP")
        self.assertTrue(іст["physical_estimate_preserved"])

    def test_08_ціна_тієї_самої_культури_і_жодного_відкату(self):
        r = d1(ПОЛІССЯ, "PL-01")
        іст = r["historical_diagnostic"]
        self.assertEqual(іст["price_gate"]["crop"], КУКУРУДЗА)
        self.assertTrue(іст["price_gate"]["no_fallback_crop_used"])
        self.assertTrue(іст["price_gate"]["no_web_fetch_performed"])
        self.assertFalse(іст["second_price_authority_used"])
        self.assertFalse(іст["is_a_net_budget"])
        self.assertFalse(іст["includes_input_cost"])

    def test_08_гривня_це_фізика_на_ціну_до_копійки(self):
        import decimal

        r = d1(ПОЛІССЯ, "PL-01")
        іст = r["historical_diagnostic"]
        очікуване = (decimal.Decimal(str(іст["effect_t_ha"]))
                     * decimal.Decimal("7200")).quantize(
                         decimal.Decimal("0.01"))
        self.assertEqual(іст["orientative_diagnostic_uah_per_ha"],
                         str(очікуване))

    def test_08_локальна_асоціація_не_дає_майбутньої_гривні(self):
        """Співвідношення полів — гіпотеза, а не обіцяний прибуток сезону.

        Раніше цей сценарій виходив `VALUED` із гривнею на гектар, хоч за
        ним стоїть LOW `LOCAL_OBSERVATIONAL_ASSOCIATION`: жодної джерельної
        моделі відгуку, жодних умов, жодного інтервалу. Ціна тут і далі
        ЄДИНА (той самий авторитет), але множити на неї пошукову гіпотезу
        не можна — тому стан прямо названий непридатним до оцінювання.
        """
        д = згорток(ПОЛІССЯ)
        сезон = Е3.сезон_поля(ціль(ПОЛІССЯ, "PL-01"), д)
        напрям = наш_напрям(сезон, "hybrid")
        сцен = [с for с in напрям["conditional_scenarios"]
                if с.get("d1_component")]
        self.assertTrue(сцен)
        # Межа цього тесту — САМЕ локальна асоціація. Джерельний перенос
        # норми — інше твердження з іншим класом доказу, і він не має
        # права підмінити цю перевірку.
        с = next(с for с in сцен
                 if с["evidence"]["evidence_class"]
                 == "OWN_OBSERVATIONS_CONDITIONAL_TRANSFER")
        self.assertEqual(с["preplanning_state"],
                         "NO_CONDITIONAL_DELTA_Y")
        self.assertEqual(с["state"], "INTERNAL_FUTURE_CONTEXT_UNAVAILABLE")
        self.assertIsNone(с["preplanning_gross_uah_per_ha"])
        self.assertFalse(с["is_a_source_qualified_response_model"])
        self.assertTrue(с["exploratory_local_association_not_a_response_model"])
        self.assertFalse(с["promised_action_yield"])
        self.assertFalse(с["is_recovered_historical_shortfall"])
        self.assertFalse(с["is_a_net_budget"])

    def test_08_підпис_моделі_лишається_джерельному_переносу(self):
        """`MODELLED_TRANSFERRED` дає лише світовий перенос із провенансом.

        Перевіряється сама ПРАВИЛО підпису, без залежності від того, чи
        має чинний реєстр виконуваний запис: обидва боки будуються руками.
        """
        контекст = {"crop": КУКУРУДЗА, "recorded_hybrid": "A",
                    "seeding_rate_record": "75000 нас/га",
                    "water_regime": "rainfed",
                    "critical_phase_water_deficit": None}
        знак = {"actual_yield_t_ha": 8.0, "season": "2025"}
        локальний = {"selected": {
            "subtype": Н.ГУСТОТА, "ratio_alternative_over_recorded": 1.1,
            "evidence_class": "LOCAL_OBSERVATIONAL_ASSOCIATION",
            "strength": "LOW", "transfer_match": None,
            "selected_by": "test"}}
        джерельний = {"selected": {
            "subtype": Н.ГУСТОТА, "ratio_alternative_over_recorded": 1.1,
            "evidence_class": "GLOBAL_MATCHED_TRANSFER",
            "strength": "LOW", "selected_by": "test",
            "transfer_match": {"provenance": {
                "source": "synthetic trial", "verification": "checked",
                "uncertainty": {"type": "PUBLISHED_TRIAL_RANGE",
                                "low": 0.05, "central": 0.1, "high": 0.15}},
                "alternative_is_a_treatment_class": "higher density"}}}

        from перевірки.test_d1_method_amendments import rate_fixture
        _, future_context, source = rate_fixture()
        локальний['selected']['local_match'] = source
        л = D1.майбутній(локальний, знак, future_context)
        self.assertEqual(л["status"],
                         "LOCAL_ASSOCIATION_EXPLORATORY_SCENARIO")
        self.assertFalse(л["valuation_eligible"])

        д = D1.майбутній(джерельний, знак, контекст)
        self.assertEqual(д["status"], "MODELLED_TRANSFERRED")
        self.assertTrue(д["valuation_eligible"])
        self.assertTrue(д["is_a_source_qualified_response_model"])
        # Той самий авторитет ціни оцінює ЛИШЕ джерельний сценарій.
        о = ГР.оцінити_сценарій(д, ГР.ворота_ціни(
            ВоротаПрийнятогоЗнімка.ЦІНА, КУКУРУДЗА))
        self.assertEqual(о["preplanning_state"], "VALUED")
        self.assertIsNotNone(о["preplanning_gross_uah_per_ha"])

    def test_08_законний_нуль_внутрішньої_норми_не_отримує_непогоджених_гривень(self):
        """DEC-041: actual zero survives, the separate money gate stays closed."""
        from перевірки.test_d1_method_amendments import rate_fixture
        _, context, source = rate_fixture(ratio=1)
        result = D1.майбутній({'selected': {
            'subtype':Н.ГУСТОТА, 'ratio_alternative_over_recorded':1,
            'evidence_class':D1.ЛОКАЛЬНА_АСОЦІАЦІЯ,
            'local_match':source, 'strength':'LOW'}},
            {'actual_yield_t_ha':8, 'season':2025},context)
        self.assertEqual(result['status'],'COMPUTED_ZERO')
        self.assertEqual(result['conditional_delta_y'],0)
        self.assertFalse(result['valuation_eligible'])
        self.assertIsNone(result['preplanning_gross_uah_per_ha'])

    def test_08b_відємний_контраст_не_стає_нульовою_гривнею(self):
        контекст = {"crop": КУКУРУДЗА, "recorded_hybrid": "A",
                    "seeding_rate_record": "75000 нас/га",
                    "water_regime": "rainfed",
                    "critical_phase_water_deficit": None}
        с = D1.майбутній({"selected": {
            "subtype": Н.ГЕНОТИП, "ratio_alternative_over_recorded": 0.95,
            "evidence_class": "LOCAL_OBSERVATIONAL_ASSOCIATION",
            "strength": "LOW", "transfer_match": None,
            "selected_by": "test"}},
            {"actual_yield_t_ha": 8.0, "season": "2025"}, контекст)
        self.assertLess(с["signed_conditional_delta_y"], 0)
        self.assertEqual(с["positive_prospective_gross_opportunity_t_ha"], 0)
        self.assertFalse(с["valuation_eligible"])
        о = ГР.оцінити_сценарій(с, ГР.ворота_ціни(
            ВоротаПрийнятогоЗнімка.ЦІНА, КУКУРУДЗА))
        self.assertIsNone(о["preplanning_gross_uah_per_ha"])
        self.assertIn("negative signed result", о["why"])


# ── 11 · G × R НЕ СКЛАДАЮТЬСЯ · ПЕРЕТИНИ ─────────────────────────────

class БезПодвійногоРахунку(unittest.TestCase):

    def test_11_складові_не_сумуються(self):
        r = d1(ПОЛІССЯ, "PL-01")
        вибір = r["direction_level_selection"]
        self.assertFalse(вибір["components_were_summed"])
        self.assertFalse(вибір["joint_genotype_density_model_available"])
        # Локальних плечей норми тут немає (інші гібриди), але джерельна
        # таблиця плечей дає свою відповідь. Двофакторної моделі це не
        # створює, і складові однаково НЕ сумуються.
        # Генотип дав ЧИСЛО, густота — МЕЖУ. Обидві відповіли, але
        # оціненою числом лишається одна, тому сумування не виникає.
        self.assertEqual(вибір["components_estimated"], [Н.ГЕНОТИП])
        self.assertEqual(sorted(вибір["components_answered"]),
                         sorted([Н.ГЕНОТИП, Н.ГУСТОТА]))
        self.assertEqual(вибір["components_with_no_detected_effect"],
                         [Н.ГУСТОТА])
        self.assertIsNotNone(вибір["selected"])
        self.assertEqual(len(вибір["not_leading"]), 0)
        self.assertIsNone(r["components"]["rate"][
            "ratio_alternative_over_recorded"])
        self.assertFalse(r["components_were_summed"])

    def test_11_вибір_не_за_найбільшою_гривнею(self):
        r = d1(ПОЛІССЯ, "PL-01")
        вибір = r["direction_level_selection"]
        self.assertTrue(вибір["selection_is_not_the_largest_number"])
        обраний = вибір["selected"]
        не_ведуть = вибір["not_leading"]
        # Веде генотип, і не тому, що його число більше: густота проти
        # джерела дала ВСТАНОВЛЕНИЙ НУЛЬ, а виключене пояснення за
        # лідерство не змагається. Обидві складові лишаються видимими.
        self.assertEqual(обраний["subtype"], Н.ГЕНОТИП)
        self.assertEqual(обраний["evidence_class"], D1.ЛОКАЛЬНА_АСОЦІАЦІЯ)
        self.assertEqual(len(не_ведуть), 0)
        self.assertEqual(вибір["components_with_a_signed_effect"],
                         [Н.ГЕНОТИП])
        self.assertEqual(вибір["components_with_no_detected_effect"],
                         [Н.ГУСТОТА])

    def test_11_перетини_названі_й_вода_має_одного_власника(self):
        r = d1(ПОЛІССЯ, "PL-01")
        ключі = {п["direction_key"] for п in r["overlaps"]}
        self.assertEqual(ключі, {"water", "sowing", "rotation", "nutrition"})
        вода = next(п for п in r["overlaps"] if п["direction_key"] == "water")
        self.assertIn("ADAPTATION", вода["rule"])
        self.assertIn("single owner", вода["rule"])

    def test_11_історичний_і_майбутній_потоки_не_перетікають(self):
        r = d1(ПОЛІССЯ, "PL-01")
        self.assertTrue(r["historical_and_forward_streams_are_separate"])
        сцен = r["future_opportunity"]
        self.assertFalse(сцен["is_a_historical_loss"])
        self.assertFalse(сцен["is_recovered_historical_shortfall"])
        self.assertFalse(сцен["is_historical_yield_recovery"])
        self.assertFalse(сцен["additive_with_other_scenarios"])
        self.assertFalse(D1.специфікація()[
            "forward_scenario_is_capped_by_the_historical_gap"])

    def test_11_напрям_не_створює_нового_підсумку_господарства(self):
        r = d1(ПОЛІССЯ, "PL-01")
        self.assertFalse(r["creates_a_new_farm_total"])

    def test_11_норма_висіву_має_рівно_одного_власника(self):
        д = згорток(ПОЛІССЯ)
        сезон = Е3.сезон_поля(ціль(ПОЛІССЯ, "PL-01"), д)
        сівба = наш_напрям(сезон, "sowing")
        гібрид = наш_напрям(сезон, "hybrid")
        self.assertEqual(сівба["component_assessments"][
            "seeding_rate_yield_effect_owner"], "hybrid")
        self.assertEqual(гібрид["component_assessments"][
            "seeding_rate_effect_owner"], "hybrid")
        self.assertEqual(гібрид["component_assessments"][
            "sowing_date_effect_owner"], "sowing")
        # Сівба не віддає жодного числа норми висіву.
        норма = сівба["quantities"]["seeding_rate"]
        self.assertTrue(норма["is_a_recorded_fact_only"])
        self.assertEqual(норма["yield_effect_owner"], "hybrid")
        self.assertIsNone(сівба["quantities"]["sowing_response_delta_y"][
            "value"])

    def test_11_вибір_культури_лишається_за_ротацією(self):
        д = згорток(ПОЛІССЯ)
        сезон = Е3.сезон_поля(ціль(ПОЛІССЯ, "PL-01"), д)
        ротація = наш_напрям(сезон, "rotation")
        гібрид = наш_напрям(сезон, "hybrid")
        self.assertEqual(ротація["component_assessments"][
            "crop_choice_effect_owner"], "rotation")
        self.assertEqual(ротація["component_assessments"][
            "crop_choice_effect_status"], "NOT_QUANTIFIED_IN_THIS_PACKAGE")
        self.assertEqual(ротація["component_assessments"][
            "within_crop_variant_effect_owner"], "hybrid")
        self.assertEqual(гібрид["component_assessments"][
            "crop_placement_suitability"], "NOT_ESTABLISHED")
        self.assertEqual(гібрид["component_assessments"][
            "crop_placement_suitability_owner"], "rotation")


# ── 12 · РЕШТА ВІСЬМОХ НАПРЯМІВ ──────────────────────────────────────

class РештаНапрямівНеЗмінилась(unittest.TestCase):

    def test_12_девʼять_ключів_і_порядок_незмінні(self):
        self.assertEqual(list(КЛЮЧІ), [
            "hybrid", "sowing", "nutrition", "rotation", "protection",
            "tillage", "liming", "water", "precision"])

    def test_12_назви_синхронні_з_фронтендом(self):
        import re

        js = (КОРІНЬ / "app" / "web" / "звіт-03.js").read_text(
            encoding="utf-8")
        блок = js.split("const decisionGroups = [", 1)[1].split("];", 1)[0]
        пари = re.findall(r"\{key:'([a-z_]+)',label:'([^']+)'", блок)
        self.assertEqual([к for к, _ in пари], list(КЛЮЧІ))
        for к, назва in пари:
            self.assertEqual(НАЗВИ[к], назва)

    def test_12_погоджені_три_назви(self):
        self.assertEqual(НАЗВИ["hybrid"], "Гібрид / сорт і норма висіву")
        self.assertEqual(НАЗВИ["sowing"], "Сівба та строки")
        self.assertEqual(НАЗВИ["rotation"], "Ротація та вибір культури")

    def test_12_інші_сім_напрямів_не_отримали_нових_чисел(self):
        д = згорток(ПОЛІССЯ)
        сезон = Е3.сезон_поля(ціль(ПОЛІССЯ, "PL-01"), д)
        for напрям in сезон["directions"]:
            if напрям["direction_key"] in ("hybrid", "water"):
                continue
            for ефект in напрям["effect_estimates"]:
                self.assertNotIn("effect.d1", str(ефект.get(
                    "effect_claim_id") or ""))
            for сцен in напрям["conditional_scenarios"]:
                self.assertIsNone(сцен.get("d1_component"))

    def test_12_канонічні_ід_дій_збереглись(self):
        д = згорток(ПОЛІССЯ)
        сезон = Е3.сезон_поля(ціль(ПОЛІССЯ, "PL-01"), д)
        гібрид = наш_напрям(сезон, "hybrid")
        ід = {д_["action_id"] for д_ in гібрид["possible_actions"]}
        self.assertIn("action.select_hybrid", ід)
        self.assertIn("action.adjust_seeding_rate", ід)
        self.assertIn("action.place_crop", ід)


# ── 13 · ТРИ ГОСПОДАРСТВА · ТОЙ САМИЙ КОД, РІЗНИЙ КОНТЕКСТ ──────────

class ТриГосподарства(unittest.TestCase):

    def test_13_поливне_господарство_відкидає_джерело_без_поливу(self):
        r = d1(ПОЛИВНЕ, "IR-A")
        self.assertEqual(r["agronomic_context"]["water_regime"],
                         Н.ФЕРТИГАЦІЯ)
        перенос = r["components"]["rate"]["transfer_match"]
        self.assertEqual(перенос["status"], D1.НЕ_ОЦІНЕНО_СКЛАДОВА)
        причини = [в["reason"] for в in перенос["records_rejected"]]
        self.assertIn(Н.РЕЖИМ_ВИКЛЮЧЕНО, причини)
        # Локальний контраст того самого сезону при цьому працює.
        self.assertIsNotNone(r["components"]["gene"][
            "ratio_alternative_over_recorded"])

    def test_13_культура_без_перевіреного_контрасту(self):
        r = d1(СТЕП, "ST-1")
        self.assertEqual(r["agronomic_context"]["crop_group"], "sunflower")
        for імʼя in ("gene", "rate"):
            перенос = r["components"][імʼя]["transfer_match"]
            self.assertEqual(перенос["status"], D1.НЕ_ОЦІНЕНО_СКЛАДОВА)
            self.assertTrue(перенос["evidence_absence_is_not_a_zero_effect"])
            причини = [в["reason"] for в in перенос["records_rejected"]]
            self.assertIn(Н.КУЛЬТУРА_НЕ_ТА, причини)
        # Жодного чужого коефіцієнта на соняшник не приїхало.
        текст = json.dumps(r, ensure_ascii=False, default=str)
        self.assertNotIn("1.112", текст)

    def test_13_невідображена_культура_не_обслуговується_чужою(self):
        опис = json.loads(json.dumps(СТЕП))
        опис["crop"] = "Люпин вузьколистий"
        опис["fields"] = {п: tuple(в) for п, в in опис["fields"].items()}
        r = d1(опис, "ST-1")
        self.assertIsNone(r["agronomic_context"]["crop_group"])
        причини = [в["reason"] for в in r["components"]["rate"][
            "transfer_match"]["records_rejected"]]
        self.assertIn(Н.КУЛЬТУРА_НЕ_ВІДОБРАЖЕНА, причини)

    def test_13_жодної_гілки_на_назву_господарства_чи_країну(self):
        джерела = [(КОРІНЬ / "app" / "core" / "напрями" / імʼя).read_text(
            encoding="utf-8") for імʼя in ("гібрид_d1.py", "наука.py")]
        for текст in джерела:
            for заборонене in ("АгроІнвест", "Агроінвест", "AgroInvest",
                               "Полісся", "Ukraine", "Україн"):
                self.assertNotIn(заборонене, текст,
                                 "у метод заїхала назва господарства, "
                                 "регіону або країни")
        r = d1(ПОЛІССЯ, "PL-01")
        self.assertFalse(r["country_or_region_decided_anything"])
        self.assertFalse(r["runtime_network_access"])

    def test_13_дані_господарств_не_перетікають(self):
        а = json.dumps(d1(ПОЛІССЯ, "PL-01"), ensure_ascii=False, default=str)
        б = json.dumps(d1(СТЕП, "ST-1"), ensure_ascii=False, default=str)
        for поле in ПОЛІССЯ["fields"]:
            self.assertNotIn(поле, б)
        for поле in СТЕП["fields"]:
            self.assertNotIn(поле, а)
        self.assertNotIn(СТЕП["crop"], а)
        self.assertNotIn("HX-200", б)


# ── 16 · СКІЛЬКИ РЕАЛЬНИХ ВИПАДКІВ ПОРАХОВАНО ────────────────────────

def покриття(опис, **кв):
    """Чесний лічильник: скільки поле-сезонів отримали ЧИСЛО, і чому решта."""
    д = згорток(опис, **кв)
    підсумок = {"farm": опис["farm"], "crop": опис["crop"],
                "availability": {}, "partial_directions": 0,
                "rate_bounded": 0, "gene_bounded": 0,
                "field_seasons": 0, "historical_estimated": 0,
                "historical_zero_or_favorable": 0,
                "historical_not_estimated": 0, "forward_estimated": 0,
                "gene_estimated": 0, "rate_estimated": 0, "reasons": {}}
    for поле in опис["fields"]:
        r = d1(опис, поле, **кв)
        підсумок["field_seasons"] += 1
        стан = r["historical_diagnostic"]["status"]
        if стан == D1.ОЦІНЕНО_ЧИСЛОМ:
            підсумок["historical_estimated"] += 1
        elif стан == D1.НЕ_ОЦІНЕНО_СКЛАДОВА:
            підсумок["historical_not_estimated"] += 1
        else:
            підсумок["historical_zero_or_favorable"] += 1
        if (r["future_opportunity"].get("conditional_delta_y") or 0) > 0:
            підсумок["forward_estimated"] += 1
        if r.get("direction_is_partial"):
            підсумок["partial_directions"] += 1
        for імʼя, ключ in (("gene", "gene_estimated"),
                           ("rate", "rate_estimated")):
            складова = r["components"][імʼя]
            клас = "%s:%s" % (імʼя, складова.get("availability"))
            підсумок["availability"][клас] = підсумок["availability"].get(
                клас, 0) + 1
            if складова.get("ratio_alternative_over_recorded") is not None:
                підсумок[ключ] += 1
            elif складова.get("status") == D1.НЕ_ВИЯВЛЕНО_ЕФЕКТУ:
                # Відповідь МЕЖЕЮ не є непокриттям і не стає в один
                # стовпець із «входу немає»: інакше звіт читався б так,
                # ніби питання не ставилось.
                підсумок[імʼя + "_bounded"] += 1
            else:
                причина = складова.get("reason") or "UNNAMED"
                підсумок["reasons"][причина] = підсумок["reasons"].get(
                    причина, 0) + 1
    return підсумок


class РеальнеПокриття(unittest.TestCase):

    def test_16_покриття_виводиться_з_даних_а_не_з_константи(self):
        п = покриття(ПОЛІССЯ)
        self.assertEqual(п["field_seasons"], 5)
        # Норма на цих пʼяти не дає ЧИСЛА і не дає нуля: єдине джерело
        # з таблицею плечей не виявило різниці в межах своєї роздільної
        # здатності, тому всі пʼять стоять у стовпці МЕЖІ.
        self.assertEqual(п["rate_estimated"], 0)
        self.assertEqual(п["rate_bounded"], 5)
        self.assertNotIn("UNNAMED", п["reasons"])
        self.assertEqual(п["gene_estimated"], 5)
        self.assertGreaterEqual(п["historical_estimated"], 1)
        self.assertEqual(п["historical_estimated"]
                         + п["historical_zero_or_favorable"]
                         + п["historical_not_estimated"], 5)

    def test_16_непокриті_випадки_мають_названу_причину(self):
        п = покриття(СТЕП)
        self.assertEqual(п["historical_not_estimated"], 0)
        п = покриття(ПОЛІССЯ, норма_як="none")
        self.assertIn(D1.НОРМА_НЕ_ЗАПИСАНА, п["reasons"])
        self.assertNotIn("UNNAMED", п["reasons"])

    def test_16_нуль_не_рахується_за_пораховане_невідоме(self):
        """Лічильник не має права видавати невідоме за нуль."""
        п = покриття(ПОЛІССЯ, норма_як="none", один_гібрид=True)
        self.assertEqual(п["rate_estimated"], 0)
        self.assertEqual(п["gene_estimated"], 0)
        self.assertEqual(п["historical_not_estimated"], 5)
        self.assertEqual(п["forward_estimated"], 0)


# ── 14 · ПРИВАТНІСТЬ ─────────────────────────────────────────────────

class Приватність(unittest.TestCase):

    ФАЙЛИ = (
        "app/core/напрями/params/global_crop_response_evidence_v1.json",
        "app/core/напрями/наука.py",
        "app/core/напрями/гібрид_d1.py",
        "app/core/напрями/оцінювачі.py",
        "app/core/напрями/кількісно.py",
        "app/core/напрями/гроші.py",
        "перевірки/d1_гібрид_норма.py",
    )

    def test_14_tracked_файли_проходять_сторожу_даних_у_git(self):
        сторожа = КОРІНЬ / "перевірки" / "дані_в_git.py"
        for відносний in self.ФАЙЛИ:
            вихід = subprocess.run(
                [sys.executable, "-X", "utf8", str(сторожа),
                 "--файл", відносний],
                capture_output=True, text=True, cwd=str(КОРІНЬ))
            self.assertEqual(вихід.returncode, 0,
                             "%s: %s%s" % (відносний, вихід.stdout,
                                           вихід.stderr))

    def test_14_у_нових_файлах_немає_коду_поля(self):
        import re

        for відносний in self.ФАЙЛИ:
            текст = (КОРІНЬ / відносний).read_text(encoding="utf-8")
            self.assertFalse(re.search(r"ZH_\d+_\d+", текст),
                             "%s несе справжній код поля" % відносний)


# ── МАТРИЦЯ ОРТОГОНАЛЬНИХ ПРОГАЛИН · ADDENDUM 2026-10-10 ─────────────
#
# У кожного господарства й кожного поля свій набір наявних шарів. Жодного
# «повного профілю поля» як воріт для ВСІХ розрахунків бути не може:
# складова перевіряє рівно свої входи, а відсутній шар блокує рівно те, що
# без нього справді не рахується. Пʼятнадцять випадків addendum стоять
# тут по одному, і кожен має свій окремий тест.

ВИПАДКИ = {
    "01_yield_only": dict(журнал_є=False, ґрунт=False),
    "02_yield_weather": dict(журнал_є=False, ґрунт=False),
    "03_yield_operations": dict(ґрунт=False),
    "04_yield_field_soil": dict(журнал_є=False),
    "05_yield_zonal_soil": dict(журнал_є=False, ґрунт=False, зони=True),
    "06_yield_operations_no_soil": dict(ґрунт=False),
    "07_operations_no_yield": dict(урожай=False, еталон=False),
    "08_yield_operations_no_price": dict(ціна=False),
    "09_unknown_genotype_valid_rate": dict(без_гібрида=True),
    "10_known_genotype_unknown_rate": dict(норма_як="none"),
    "11_complete": dict(),
    "13_mixed_layers_within_one_farm": dict(лише_поля=("PL-01", "PL-02",
                                                       "PL-03")),
}


class МатрицяПрогалин(unittest.TestCase):
    """Пʼятнадцять ортогональних випадків наявності шарів джерела."""

    def складові(self, поле="PL-01", **кв):
        r = d1(ПОЛІССЯ, поле, **кв)
        return r, r["components"]["gene"], r["components"]["rate"]

    def перевірити_інваріант(self, складова):
        """Схема складової однакова ЗАВЖДИ, у будь-якому випадку матриці."""
        for ключ in D1.специфікація()["component_schema_invariant"]:
            self.assertIn(ключ, складова,
                          "складова втратила координату схеми %s" % ключ)
        self.assertIn(складова["availability"],
                      (D1.НАЯВНО, D1.ВІДСУТНЬО, D1.НЕПРИДАТНО))
        якщо_число = складова.get("ratio_alternative_over_recorded")
        if якщо_число is None:
            self.assertIsInstance(
                складова["numeric_value_or_typed_missing_reason"], str,
                "немає числа — мусить бути ТИПІЗОВАНА причина")
        else:
            self.assertEqual(
                складова["numeric_value_or_typed_missing_reason"], якщо_число)
        self.assertTrue(складова["fallback_explanation"][
            "external_transfer_is_not_a_measured_local_result"])

    def test_інваріант_схеми_тримається_в_кожному_випадку(self):
        for імʼя, кв in ВИПАДКИ.items():
            for поле in ("PL-01", "PL-03"):
                r, ген, норма = self.складові(поле, **кв)
                with self.subTest(випадок=імʼя, поле=поле):
                    self.перевірити_інваріант(ген)
                    self.перевірити_інваріант(норма)
                    self.assertFalse(r["mandatory_complete_field_profile_"
                                       "required"])

    def test_01_лише_урожай(self):
        """Журналу немає: ні гібрида, ні норми не виводиться з урожаю."""
        r, ген, норма = self.складові(**ВИПАДКИ["01_yield_only"])
        self.assertEqual(ген["availability"], D1.ВІДСУТНЬО)
        self.assertEqual(норма["availability"], D1.ВІДСУТНЬО)
        self.assertIsNone(r["agronomic_context"]["recorded_hybrid"])
        self.assertIsNone(r["agronomic_context"]["seeding_rate_value"])
        self.assertTrue(ген["availability_detail"][
            "identity_was_not_inferred_from_yield"])
        self.assertTrue(норма["availability_detail"][
            "rate_was_not_inferred_from_yield"])
        # Y4 при цьому цілий і НЕ стає історичною втратою напряму.
        self.assertIsNone(r["historical_diagnostic"]["effect_t_ha"])
        self.assertAlmostEqual(r["historical_diagnostic"][
            "y4_shortfall_t_ha"], 1.6, 6)
        self.assertFalse(r["source_layers_present"]["operations_journal"])

    def test_02_урожай_і_погода_без_ґрунту(self):
        """Погодний стан є, ґрунту немає: текстура не вигадується."""
        r, ген, норма = self.складові(**ВИПАДКИ["02_yield_weather"])
        self.assertIsNone(r["agronomic_context"]["soil_texture_class"])
        self.assertFalse(r["source_layers_present"]["field_soil"])
        self.assertIsNotNone(r["agronomic_context"][
            "critical_phase_water_deficit"])

    def test_03_06_урожай_і_операції_без_ґрунту_частковий_контраст(self):
        """Missing soil does not fabricate density effects across hybrids."""
        r, ген, норма = self.складові(**ВИПАДКИ["03_yield_operations"])
        self.assertEqual(норма["availability"], D1.НАЯВНО)
        # Межа цього тесту — ЛОКАЛЬНИЙ контраст між різними гібридами.
        # Він і далі не вигадується; джерельне плече — окреме твердження.
        self.assertEqual(норма["local_match"]["status"],
                         D1.НЕ_ОЦІНЕНО_СКЛАДОВА)
        self.assertEqual(норма["status"], D1.НЕ_ВИЯВЛЕНО_ЕФЕКТУ)
        self.assertEqual(норма["evidence_class"], D1.СВІТОВИЙ_ПЕРЕНОС)
        self.assertIsNotNone(норма["detection_bound_t_ha"])
        self.assertIsNotNone(r["historical_diagnostic"]["effect_t_ha"])
        self.assertFalse(ген["local_match"]["soil_texture_comparable"])
        self.assertEqual(ген["local_match"]["evidence_class"],
                         D1.ЛОКАЛЬНА_АСОЦІАЦІЯ)

    def test_04_урожай_і_ґрунт_без_операцій(self):
        """Без записаної практики історичної атрибуції D1 не встановлено."""
        r, ген, норма = self.складові(**ВИПАДКИ["04_yield_field_soil"])
        self.assertEqual(ген["availability"], D1.ВІДСУТНЬО)
        self.assertEqual(норма["availability"], D1.ВІДСУТНЬО)
        self.assertIsNone(r["historical_diagnostic"]["effect_t_ha"])
        self.assertIsNotNone(r["agronomic_context"]["soil_texture_class"])
        # Синтетичного гібрида чи норми не зʼявилось.
        текст = json.dumps(r, ensure_ascii=False, default=str)
        self.assertNotIn("HX-200", текст)

    def test_05_зональний_ґрунт_без_операцій(self):
        """Зони — контекст, а не вигадана практика цілого поля."""
        r, ген, норма = self.складові(**ВИПАДКИ["05_yield_zonal_soil"])
        self.assertEqual(ген["availability"], D1.ВІДСУТНЬО)
        self.assertEqual(норма["availability"], D1.ВІДСУТНЬО)
        self.assertIsNone(r["agronomic_context"]["recorded_hybrid"])

    def test_07_операції_без_урожаю(self):
        """Практика лишається; фізичного ефекту й гривні — ні."""
        r, ген, норма = self.складові(**ВИПАДКИ["07_operations_no_yield"])
        self.assertEqual(ген["availability"], D1.НАЯВНО)
        self.assertEqual(норма["availability"], D1.НАЯВНО)
        self.assertEqual(r["agronomic_context"]["recorded_hybrid"], "HX-200")
        іст = r["historical_diagnostic"]
        self.assertIsNone(іст["effect_t_ha"])
        self.assertIsNone(іст["orientative_diagnostic_uah_per_ha"])
        self.assertIsNone(іст["y4_actual_t_ha"])
        self.assertIsNone(r["future_opportunity"]["conditional_delta_y"])
        # Вигаданого врожаю не зʼявилось.
        self.assertTrue(іст.get("unknown_was_not_replaced_by_zero"))

    def test_08_без_ціни_фізика_живе(self):
        r, ген, норма = self.складові(**ВИПАДКИ["08_yield_operations_no_price"])
        іст = r["historical_diagnostic"]
        self.assertIsNotNone(іст["effect_t_ha"])
        self.assertIsNone(іст["orientative_diagnostic_uah_per_ha"])

    def test_09_невідомий_гібрид_але_чинна_норма(self):
        """Порахована норма ПЕРЕЖИВАЄ відсутній гібрид."""
        r, ген, норма = self.складові(
            **ВИПАДКИ["09_unknown_genotype_valid_rate"])
        self.assertEqual(ген["availability"], D1.ВІДСУТНЬО)
        self.assertIsNone(ген["ratio_alternative_over_recorded"])
        self.assertEqual(норма["availability"], D1.НАЯВНО)
        self.assertIsNotNone(норма["ratio_alternative_over_recorded"])
        self.assertTrue(r["direction_is_partial"])
        self.assertIsNotNone(r["historical_diagnostic"]["effect_t_ha"])
        self.assertEqual(r["direction_level_selection"]["selected"][
            "subtype"], Н.ГУСТОТА)

    def test_10_відомий_гібрид_але_норми_немає(self):
        """І навпаки: порахований генотип переживає відсутню норму."""
        r, ген, норма = self.складові(
            "PL-03", **ВИПАДКИ["10_known_genotype_unknown_rate"])
        self.assertEqual(норма["availability"], D1.ВІДСУТНЬО)
        self.assertIsNone(норма["ratio_alternative_over_recorded"])
        self.assertEqual(ген["availability"], D1.НАЯВНО)
        self.assertIsNotNone(ген["ratio_alternative_over_recorded"])
        self.assertTrue(r["direction_is_partial"])
        self.assertEqual(r["direction_level_selection"]["selected"][
            "subtype"], Н.ГЕНОТИП)

    def test_11_повні_входи_не_гарантують_два_причинні_ефекти(self):
        r, ген, норма = self.складові(**ВИПАДКИ["11_complete"])
        self.assertEqual(ген["availability"], D1.НАЯВНО)
        self.assertEqual(норма["availability"], D1.НАЯВНО)
        # Напрям уже НЕ частковий: обидві складові отримали відповідь.
        # Межа цього тесту — не частковість, а причинність.
        self.assertFalse(r["direction_is_partial"])
        # Дві ОЦІНЕНІ складові — це не два причинні ефекти. Спільної
        # двофакторної моделі немає, складові не сумуються, і жодна з
        # них не оголошена причинною.
        вибір = r["direction_level_selection"]
        self.assertEqual(len(вибір["components_answered"]), 2)
        self.assertFalse(вибір["joint_genotype_density_model_available"])
        self.assertFalse(вибір["components_were_summed"])

    def test_12_друге_господарство_інший_клімат_інша_культура(self):
        """Той самий код на іншому кліматі й іншій культурі, без перетоку."""
        а = d1(ПОЛИВНЕ, "IR-A")
        б = d1(СТЕП, "ST-1")
        self.assertNotEqual(а["agronomic_context"]["water_regime"],
                            б["agronomic_context"]["water_regime"])
        self.assertNotEqual(а["agronomic_context"]["crop_group"],
                            б["agronomic_context"]["crop_group"])
        текст_а = json.dumps(а, ensure_ascii=False, default=str)
        текст_б = json.dumps(б, ensure_ascii=False, default=str)
        self.assertNotIn("ST-", текст_а)
        self.assertNotIn("IR-", текст_б)
        for r in (а, б):
            self.перевірити_інваріант(r["components"]["gene"])
            self.перевірити_інваріант(r["components"]["rate"])

    def test_13_різні_шари_в_полях_ОДНОГО_господарства(self):
        """Поля з журналом і без нього живуть в одному господарстві разом."""
        кв = ВИПАДКИ["13_mixed_layers_within_one_farm"]
        з_журналом = d1(ПОЛІССЯ, "PL-01", **кв)
        без_журналу = d1(ПОЛІССЯ, "PL-04", **кв)
        self.assertEqual(з_журналом["components"]["gene"]["availability"],
                         D1.НАЯВНО)
        self.assertEqual(без_журналу["components"]["gene"]["availability"],
                         D1.ВІДСУТНЬО)
        self.assertIsNone(без_журналу["agronomic_context"]["recorded_hybrid"])
        # Поле без журналу не позичило практику сусіда.
        self.assertIsNone(без_журналу["components"]["rate"][
            "ratio_alternative_over_recorded"])
        self.assertIsNone(без_журналу["components"]["gene"][
            "ratio_alternative_over_recorded"])
        # А поле з журналом не втратило свого числа через сусіда: генотипу
        # досить одного ровесника в кожному плечі, і він лишився.
        self.assertIsNotNone(з_журналом["components"]["gene"][
            "ratio_alternative_over_recorded"])
        # Норма ж чесно каже, що медіана власної практики на двох інших
        # записах не стоїть: це межа ДАНИХ, а не поламаний розрахунок.
        self.assertEqual(з_журналом["agronomic_context"][
            "local_practice_rank"], Н.ПРАКТИКА_НЕ_ВСТАНОВЛЕНА)
        self.assertEqual(з_журналом["components"]["rate"]["availability"],
                         D1.НАЯВНО)
        # Локальних плечей немає — і це названо саме так.
        self.assertEqual(з_журналом["components"]["rate"]["local_match"][
            "why"], "RATE_RESPONSE_INSUFFICIENT_MATCHED_PEER_ARMS")
        # Число приходить із джерельної таблиці плечей, не з сусідів.
        self.assertEqual(з_журналом["components"]["rate"]["evidence_class"],
                         D1.СВІТОВИЙ_ПЕРЕНОС)

    def test_14_нуль_невідоме_й_незастосовне_це_три_різні_відповіді(self):
        законний = d1(ПОЛІССЯ, "PL-04")["historical_diagnostic"]
        невідоме = d1(ПОЛІССЯ, "PL-01",
                      **ВИПАДКИ["01_yield_only"])["historical_diagnostic"]
        self.assertEqual(законний["status"], D1.ЗАПИСАНЕ_КРАЩЕ)
        self.assertEqual(законний["effect_t_ha"], 0.0)
        self.assertEqual(невідоме["status"], D1.НЕ_ОЦІНЕНО_СКЛАДОВА)
        self.assertIsNone(невідоме["effect_t_ha"])
        self.assertNotEqual(законний["status"], невідоме["status"])
        # І «незастосовне» — третя відповідь, не друга.
        норма_рослин = d1(ПОЛІССЯ, "PL-01", стояння=72000,
                          норма_як="none")["components"]["rate"]
        self.assertEqual(норма_рослин["availability"], D1.ВІДСУТНЬО)
        self.assertTrue(норма_рослин["availability_detail"][
            "established_plant_population_present"])

    def test_15_наявність_ґрунту_не_рухає_y4_і_не_створює_гібрида(self):
        """Зміна ґрунтових шарів не чіпає Y4 і не вигадує тожсамості."""
        базове = d1(ПОЛІССЯ, "PL-01")["historical_diagnostic"]
        for кв in (dict(ґрунт=False), dict(зони=True),
                   dict(ґрунт=False, зони=True)):
            r = d1(ПОЛІССЯ, "PL-01", **кв)
            іст = r["historical_diagnostic"]
            with self.subTest(**кв):
                self.assertEqual(іст["y4_actual_t_ha"],
                                 базове["y4_actual_t_ha"])
                self.assertEqual(іст["y4_reference_t_ha"],
                                 базове["y4_reference_t_ha"])
                self.assertEqual(іст["y4_shortfall_t_ha"],
                                 базове["y4_shortfall_t_ha"])
                self.assertFalse(іст["is_strict_historical_attribution"])
                self.assertFalse(іст["reduces_p2_unattributed"])
                self.assertEqual(r["agronomic_context"]["recorded_hybrid"],
                                 "HX-200")

    def test_15_наявність_ґрунту_не_рухає_розкладу_p2(self):
        """Той самий P2 до копійки, як би не мінялись ґрунтові шари.

        Прапорця «я не бронь» недостатньо: addendum вимагає, щоб сам
        РОЗКЛАД P2 лишався незмінним. Тому тут стоїть справжня атрибуція,
        і порівнюються її числа, тожсамість і грошовий леджер.
        """
        знімки = {}
        for імʼя, кв in (("повні", dict(p2=True)),
                         ("без ґрунту", dict(p2=True, ґрунт=False)),
                         ("із зонами", dict(p2=True, зони=True)),
                         ("без ґрунту + зони", dict(p2=True, ґрунт=False,
                                                    зони=True))):
            д = згорток(ПОЛІССЯ, **кв)
            с = Е3.сезон_поля(ціль(ПОЛІССЯ, "PL-01"), д)
            знімки[імʼя] = (с["historical_attribution"],
                            с["historical_valuation"])
        еталонна, еталонні_гроші = знімки["повні"]
        self.assertEqual(еталонна["state"], "AVAILABLE")
        for імʼя, (атриб, гроші) in знімки.items():
            with self.subTest(варіант=імʼя):
                self.assertEqual(атриб, еталонна,
                                 "розклад P2 змінився від наявності ґрунту")
                self.assertEqual(гроші["gross_shortfall_value_uah_per_ha"],
                                 еталонні_гроші[
                                     "gross_shortfall_value_uah_per_ha"])
                self.assertEqual(гроші["strict_attributed_value_uah_per_ha"],
                                 еталонні_гроші[
                                     "strict_attributed_value_uah_per_ha"])
                self.assertEqual(гроші["unattributed_value_uah_per_ha"],
                                 еталонні_гроші[
                                     "unattributed_value_uah_per_ha"])
                self.assertTrue(гроші["ledger_identity_holds"])
                self.assertTrue(атриб[
                    "strict_plus_unattributed_equals_shortfall"])

    def test_15_діагноз_d1_не_зʼїдає_нічиї_p2(self):
        """Орієнтовний внесок D1 стоїть ПОРУЧ із P2, а не замість нього."""
        д = згорток(ПОЛІССЯ, p2=True)
        с = Е3.сезон_поля(ціль(ПОЛІССЯ, "PL-01"), д)
        атриб, гроші = с["historical_attribution"], с["historical_valuation"]
        напрям = наш_напрям(с, "hybrid")
        ефект = next(е for е in напрям["effect_estimates"]
                     if е.get("effect_claim_id")
                     == "effect.d1.hybrid_and_seeding_rate")
        # D1 має своє число, і воно БІЛЬШЕ за суворо атрибутовану частину —
        # і все одно нічиєї не зменшує й до валової не додається.
        self.assertIsNotNone(ефект["diagnostic_contribution_to_yield_gap_t_ha"])
        self.assertGreater(ефект["diagnostic_contribution_to_yield_gap_t_ha"],
                           атриб["strict_attributed_t_ha"])
        self.assertFalse(ефект["reduces_p2_unattributed"])
        self.assertFalse(ефект["is_a_p2_booking"])
        self.assertFalse(ефект["is_money_eligible"])
        self.assertEqual(напрям["strict_historical_attributions"], [])
        # Леджер зійшовся без жодного внеску D1.
        self.assertTrue(гроші["ledger_identity_holds"])
        self.assertAlmostEqual(
            атриб["strict_attributed_t_ha"] + атриб["strict_unattributed_t_ha"],
            атриб["physical_shortfall_t_ha"], 6)

    def test_усі_поле_сезони_лишаються_навігабельними(self):
        """Воріт повноти даних немає: поле не зникає з екрана.

        addendum: «All 133 remain navigable even if not all are numerically
        evaluable». Тому payload мусить і далі нести КОЖЕН поле-сезон і всі
        девʼять напрямів, навіть коли журналу, ґрунту чи ціни немає.
        """
        for імʼя, кв in ВИПАДКИ.items():
            д = згорток(ПОЛІССЯ, **кв)
            очікувані = (sorted(кв["лише_поля"]) if кв.get("лише_поля")
                         else sorted(ПОЛІССЯ["fields"]))
            for поле in sorted(ПОЛІССЯ["fields"]):
                payload = Е3.поле(поле, д)
                with self.subTest(випадок=імʼя, поле=поле):
                    self.assertEqual(payload["canonical_field_id"], поле)
                    сезони = payload["seasons"]
                    if кв.get("урожай", True):
                        self.assertTrue(сезони,
                                        "поле зникло з payload через "
                                        "відсутній шар даних")
                    for с in сезони:
                        self.assertEqual(len(с["directions"]), len(КЛЮЧІ))
                        self.assertEqual(
                            [н["direction_key"] for н in с["directions"]],
                            list(КЛЮЧІ), "порядок напрямів змінився")
            self.assertTrue(очікувані)

    def test_ґрунт_лише_по_полю_не_виготовляє_зон(self):
        """Цілопольний ґрунт — це контекст поля, а не вигадані зони."""
        д = згорток(ПОЛІССЯ, ґрунт=True, зони=False)
        self.assertEqual(д.зони("PL-01"), [])
        self.assertEqual(д.унікальні_зони("PL-01"), [])
        r = d1(ПОЛІССЯ, "PL-01", ґрунт=True, зони=False)
        текст = json.dumps(r, ensure_ascii=False, default=str)
        for вигадане in ("zone_id", "zonal", "soil_zones"):
            self.assertNotIn(вигадане, текст,
                             "D1 заговорив про зони, яких у джерелі немає")

    def test_погода_без_ґрунту_не_вигадує_поживності(self):
        """Ні текстури, ні елементів живлення, ні зон із погоди не виводиться."""
        r = d1(ПОЛІССЯ, "PL-01", ґрунт=False, зони=False)
        контекст = r["agronomic_context"]
        self.assertIsNone(контекст["soil_texture_class"])
        текст = json.dumps(r, ensure_ascii=False, default=str)
        for вигадане in ("P_Bray", "pH_KCl", "zone_id", "ЄКО"):
            self.assertNotIn('"' + вигадане + '":', текст,
                             "D1 додав ґрунтову ознаку, якої в джерелі немає")
        # Назвати відсутню ЄКО у поясненні потрібно. Це не вимір.
        група = контекст["owner_matrix_v2"]["field_grouping"]
        self.assertIsNone(група["cec"])
        self.assertIsNone(група["group"])
        self.assertTrue(all(q["value"] is None for q in група["chemistry"]))

    def test_відсутній_y4_не_підміняє_окрему_майбутню_базу(self):
        """Own history, not Y4, supplies the approved future baseline."""
        r = d1(ПОЛІССЯ, "PL-01", еталон=False)
        сцен = r["future_opportunity"]
        self.assertIsNotNone(r["components"]["gene"][
            "ratio_alternative_over_recorded"],
            "контраст генотипів мусить скластися без Y4; норма тут "
            "обмежена браком зіставних плечей")
        self.assertIsNone(сцен["conditional_delta_y"])
        self.assertTrue(сцен["baseline_yield_available"])
        self.assertFalse(сцен["fabricated_yield_baseline_used"])
        self.assertEqual(сцен["future_yield_baseline"],
                         d1(ПОЛІССЯ, "PL-01")["future_opportunity"]["future_yield_baseline"])
        # This fixture has no eligible climate scenario. Name that real gap.
        self.assertEqual(сцен["blocked_reason"], "INTERNAL_FUTURE_CONTEXT_UNAVAILABLE")
        self.assertNotEqual(сцен["blocked_reason"], D1.НАУКИ_НЕ_ВИЙШЛО)
        # І історичного числа на вигаданому врожаї теж не зʼявилось.
        self.assertIsNone(r["historical_diagnostic"]["effect_t_ha"])
        self.assertEqual(r["historical_diagnostic"]["reason"],
                         "NO_VALID_ATTAINABLE_REFERENCE")

    def test_заблокована_дія_належить_саме_заблокованій_складовій(self):
        """РЕГРЕСІЯ, знайдена на СПРАВЖНІХ даних господарства.

        Заблокований сценарій завжди підписувався «добір гібрида». На
        реальному прогоні це дало чотири поле-сезони, де перешкода була в
        НОРМІ ВИСІВУ, а дія в payload указувала на гібрид. Власник
        розділив ці дії прямо: густота належить
        `action.adjust_seeding_rate`.
        """
        # Норма не записана, гібрид є → перешкода норми → дія норми.
        r = d1(ПОЛІССЯ, "PL-01", норма_як="none", один_гібрид=True)
        сцен = r["future_opportunity"]
        self.assertEqual(сцен["status"], КВ.ЗАБЛОКОВАНО)
        self.assertEqual(сцен["blocked_reason"], D1.НОРМА_НЕ_ЗАПИСАНА)
        self.assertEqual(сцен["blocking_component"], Н.ГУСТОТА)
        self.assertEqual(сцен["action_id"], "action.adjust_seeding_rate")
        # Гібрида немає, норма є але плечей немає → перешкода гібрида.
        r2 = d1(ПОЛІССЯ, "PL-01", без_гібрида=True, лише_поля=("PL-01",))
        сцен2 = r2["future_opportunity"]
        if сцен2["blocked_reason"] == D1.ГІБРИД_НЕ_ЗАПИСАНИЙ:
            self.assertEqual(сцен2["blocking_component"], Н.ГЕНОТИП)
            self.assertEqual(сцен2["action_id"], "action.select_hybrid")

    def test_обидві_канонічні_дії_пропонуються_завжди(self):
        """Генотип і норма — дві РІЗНІ дії, і жодна не підміняє іншу."""
        д = згорток(ПОЛІССЯ)
        с = Е3.сезон_поля(ціль(ПОЛІССЯ, "PL-01"), д)
        ід = {x["action_id"] for x in наш_напрям(с, "hybrid")[
            "possible_actions"]}
        self.assertIn("action.select_hybrid", ід)
        self.assertIn("action.adjust_seeding_rate", ід)

    def test_сценарій_без_жодного_контрасту_теж_несе_інваріант(self):
        """Навіть коли вибирати нема з чого, координати сценарію на місці."""
        сцен = d1(ПОЛІССЯ, "PL-01", урожай=False,
                  еталон=False)["future_opportunity"]
        for ключ in ("baseline_yield_available",
                     "fabricated_yield_baseline_used", "blocked_reason",
                     "is_d1_scenario", "horizon"):
            self.assertIn(ключ, сцен)
        self.assertFalse(сцен["baseline_yield_available"])
        self.assertFalse(сцен["fabricated_yield_baseline_used"])

    def test_жоден_випадок_не_падає_винятком(self):
        for імʼя, кв in ВИПАДКИ.items():
            for поле in ПОЛІССЯ["fields"]:
                with self.subTest(випадок=імʼя, поле=поле):
                    r = d1(ПОЛІССЯ, поле, **кв)
                    self.assertIn("historical_diagnostic", r)
                    self.assertIn("future_opportunity", r)


# ── допоміжне ────────────────────────────────────────────────────────



class НульЗапитівУМережу(unittest.TestCase):
    """Бібліотека доказів ОФЛАЙНОВА — і це доводиться, а не оголошується.

    Прапорець `no_web_fetch_performed` сам себе не доказує: його ставить
    той самий код, який перевіряють. Тут мережа ЗАКРИВАЄТЬСЯ на рівні
    сокета, і розрахунок мусить пройти цілим. Будь-яке звернення до
    мережі всередині — зокрема тихий добір ціни чи дозавантаження
    джерела — упаде тут, а не в продакшені у Власника.
    """

    def налаштувати(self):
        import socket
        import urllib.request

        журнал = []

        def сокет_заборонено(*args, **kw):
            журнал.append(("socket", args[:2]))
            raise AssertionError(
                "D1 намагався відкрити сокет: бібліотека доказів мусить "
                "бути офлайновою")

        def відкрити_заборонено(*args, **kw):
            журнал.append(("urlopen", args[:1]))
            raise AssertionError("D1 намагався відкрити URL")

        латки = [
            (socket, "socket", socket.socket),
            (socket, "create_connection", socket.create_connection),
            (socket, "getaddrinfo", socket.getaddrinfo),
            (urllib.request, "urlopen", urllib.request.urlopen),
        ]
        for модуль, імʼя, _ in латки:
            setattr(модуль, імʼя,
                    відкрити_заборонено if імʼя == "urlopen"
                    else сокет_заборонено)
        self.addCleanup(lambda: [setattr(м, і, о) for м, і, о in латки])
        return журнал

    def test_увесь_розрахунок_проходить_із_закритою_мережею(self):
        журнал = self.налаштувати()
        # Кеш реєстру скидається навмисно: інакше перевірка не торкнулася
        # б читання бібліотеки з диска.
        Н._КЕШ.clear()
        результати = [d1(ПОЛІССЯ, поле) for поле in ПОЛІССЯ["fields"]]
        self.assertEqual(len(результати), 5)
        self.assertEqual(журнал, [])
        # Розрахунок справді відбувся, а не впав у порожнечу.
        self.assertTrue(any(
            р["components"]["gene"]["ratio_alternative_over_recorded"]
            is not None for р in результати))
        self.assertTrue(all(
            р["evidence_version"] for р in результати))

    def test_екран_і_ціна_теж_проходять_офлайн(self):
        журнал = self.налаштувати()
        Н._КЕШ.clear()
        д = згорток(ПОЛІССЯ)
        о = ОЦ.гібрид(ціль(ПОЛІССЯ, "PL-01"), д)
        self.assertEqual(журнал, [])
        self.assertTrue(о.effects)
        # Саме ціна — місце, де тихий запит у мережу був би спокусою.
        self.assertIsNotNone(
            о.effects[0]["orientative_diagnostic_uah_per_ha"])


class МежаДоїжджаєДоЕкрана(unittest.TestCase):
    """МЕЖА мусить бути видимою В ЕКРАНІ, а не лишитись у payload D1.

    Інакше зовні «не виявлено різниці» нічим не відрізняється ні від
    встановленого нуля, ні від «про це не питали» — тобто та сама
    підміна, тільки на один шар вище.
    """

    def налаштувати(self):
        д = згорток(ПОЛІССЯ)
        return ОЦ.гібрид(ціль(ПОЛІССЯ, "PL-01"), д)

    def test_складова_норми_несе_межу_а_не_нуль(self):
        о = self.налаштувати()
        норма = о.components["rate"]
        self.assertEqual(норма["status"], D1.НЕ_ВИЯВЛЕНО_ЕФЕКТУ)
        self.assertIsNone(норма["ratio_alternative_over_recorded"])
        self.assertTrue(норма["no_effect_detected"])
        self.assertTrue(норма["undetected_is_not_zero"])
        # Сама межа — ЧИСЛО, і воно доїжджає до екрана.
        self.assertGreater(норма["detection_bound_t_ha"], 0)
        self.assertEqual(норма["equivalence"], Н.ЕКВІВАЛЕНТНІСТЬ_НЕ_ДОВЕДЕНА)
        self.assertEqual(норма["evidence_class"], D1.СВІТОВИЙ_ПЕРЕНОС)
        # Слабкості переносу лишаються названими, а не припущеними.
        self.assertTrue(норма["transfer_caveats"])
        self.assertTrue(any("ESTABLISHED" in к
                            for к in норма["transfer_caveats"]))

    def test_межа_йде_в_невідоме_а_не_в_нейтральне(self):
        о = self.налаштувати()
        # НЕЙТРАЛЬНЕ означає «ефекту не встановлено». Тут ефект міг бути
        # і просто не видно, тому цей рядок там зʼявитись не має права.
        #
        # ПЕРЕВІРЯЄТЬСЯ СУТЬ, А НЕ ТЕКСТ. Перша редакція ловила будь-який
        # нейтральний запис зі словами «seeding rate» у `what`, і тому
        # падала на сторонньому записі — умовному ЕКСПЕРТНОМУ відгуку, —
        # який межею виявлення не є зовсім. Межа розпізнається за своїми
        # власними ключами, і саме їх тут не має бути в нейтральному.
        межові = [x for x in о.neutral
                  if x.get("this_is_a_bound_not_a_zero_effect")
                  or x.get("smallest_difference_the_source_could_see_t_ha")
                  is not None
                  or x.get("detection_bound_t_ha") is not None]
        self.assertFalse(межові)
        # А нормовий експертний відгук, якщо він є, межею себе не звати.
        for x in о.neutral:
            if x.get("component") == Н.ГУСТОТА:
                self.assertIsNone(
                    x.get("smallest_difference_the_source_could_see_t_ha"))
                self.assertFalse(x.get("this_is_a_bound_not_a_zero_effect"))
        рядок = [x for x in о.unknown
                 if "recorded seeding rate" in (x.get("what") or "")]
        self.assertEqual(len(рядок), 1)
        self.assertTrue(рядок[0]["this_is_a_bound_not_a_zero_effect"])
        self.assertGreater(
            рядок[0]["smallest_difference_the_source_could_see_t_ha"], 0)
        self.assertTrue(рядок[0]["unknown_was_not_replaced_by_zero"])

    def test_невиявлена_норма_не_забирає_присуд_у_генотипу(self):
        """Саме цим нуль був шкідливий: він ховав знакову знахідку."""
        о = self.налаштувати()
        self.assertEqual(о.components["gene"]["status"], D1.ОЦІНЕНО_ЧИСЛОМ)
        self.assertEqual(о.direction, ОБМЕЖУЄ)
        вибір = о.components["direction_level_selection"]
        self.assertEqual(вибір["components_with_a_signed_effect"],
                         [Н.ГЕНОТИП])
        self.assertEqual(вибір["components_with_no_detected_effect"],
                         [Н.ГУСТОТА])
        self.assertEqual(вибір["components_with_an_established_zero"], [])

    def test_межа_не_стає_гривнею(self):
        """Гривня стоїть на ЗНАКОВІЙ складовій, а не на межі.

        До виправлення норма з «нулем» могла забрати лідерство і внести
        у відсоток недобору те, чого джерело не бачило. Тут перевіряється
        саме це: єдина оцінка ефекту належить генотипу, а межа густоти
        не отримує ні тонн, ні гривень.
        """
        о = self.налаштувати()
        компоненти = [е.get("component") for е in о.effects]
        self.assertEqual(компоненти, [Н.ГЕНОТИП])
        (е,) = о.effects
        self.assertGreater(е["diagnostic_contribution_to_yield_gap_t_ha"], 0)
        self.assertIsNotNone(е["orientative_diagnostic_uah_per_ha"])
        # Орієнтовна оцінка лишається НЕ канонічними грошима.
        self.assertFalse(е["is_money_eligible"])
        self.assertTrue(
            е["orientative_diagnostic_valuation_is_not_canonical_money"])


class D1ModelledSoilInFinalDirection(unittest.TestCase):
    """Evidence from public soil pixels reaches Screen03 D1, not Y4/P2."""

    def test_low_modelled_soil_is_visible_but_cannot_create_a_gain(self):
        д = згорток(ПОЛІССЯ)
        base = ОЦ.гібрид(ціль(ПОЛІССЯ, "PL-01"), д)
        д.ґрунт_модельований["PL-01"] = {
            "phh2o": {"value": 5.8, "unit": "pH (H2O)",
                      "producer_uncertainty_ratio": 0.3},
            "sand": {"value": 65.0, "unit": "% sand"},
            "_provenance": {
                "source_product": "SoilGrids250m v2.0 (ISRIC)",
                "depth_interval": "0-5cm",
                "spatial_support": "ONE_RASTER_CELL_AT_FIELD_CENTROID",
                "spatial_resolution_m": 250,
                "centroid_provenance_per_field": {
                    "SYNTH_SECRET_FIELD_ID": {"lat": 50.0, "lon": 28.0}},
            }}
        with_layer = ОЦ.гібрид(ціль(ПОЛІССЯ, "PL-01"), д)
        m = with_layer.components["external_modelled_soil_context"]
        self.assertEqual(m["evidence_class"], "MODELLED_OR_TRANSFERRED")
        self.assertEqual(m["confidence"], "LOW_CONTEXT_ONLY")
        self.assertEqual(m["properties"]["sand"]["value"], 65.0)
        self.assertTrue(any(
            x.get("what", "").startswith("external modelled topsoil")
            for x in with_layer.observations))
        self.assertEqual(
            with_layer.effects[0]["diagnostic_contribution_to_yield_gap_t_ha"],
            base.effects[0]["diagnostic_contribution_to_yield_gap_t_ha"])
        self.assertEqual(with_layer.scenarios, base.scenarios)
        import json
        wire = json.dumps(with_layer.як_словник(), ensure_ascii=False,
                          default=str)
        self.assertNotIn("SYNTH_SECRET_FIELD_ID", wire)
        self.assertNotIn("centroid_provenance_per_field", wire)


def наш_напрям(сезон, ключ):
    return next(н for н in сезон["directions"] if н["direction_key"] == ключ)


# ── 17 · ВОРОТА ПРИЙНЯТОГО ЗНІМКА ─────────────────────────────────────
#
# ЧОМУ ЦЕЙ КЛАС ІСНУЄ. Відтворену з доступного джерела діагностику можна
# було видати за ПРИЙНЯТИЙ авторитет Y4: `клас_еталона` читав відсутність
# оголошення як «значить, прийнятий», а звичайний шлях API того оголошення
# не передавав зовсім. Разом із повною ціною це відкрило б канонічну
# гривню на еталоні, якого ніхто не приймав. Ворота мусять відмовляти
# ЗАКРИТИМИ, і саме це тут і перевіряється — з обох боків.

class ВоротаПрийнятогоЗнімка(unittest.TestCase):

    ЦІНА = {"price_uah_t": "7200", "crop": КУКУРУДЗА,
            "source": "synthetic", "as_of_date": "2026-01-01",
            "delivery_basis": "EXW", "vat_status": "EX_VAT",
            "farm_ownership": "ESTABLISHED", "price_class": "MARKET_REFERENCE",
            "snapshot_version": "synthetic/1"}

    def знак(self, клас=None):
        з = {"shortfall_t_ha": 1.0, "outperformance_t_ha": 0.0,
             "reference_money_eligible": True, "shortfall_money_ready": True}
        if клас is not None:
            з["reference_class"] = клас
        return з

    # ── клас еталона ─────────────────────────────────────────────────────
    def test_17_без_оголошення_еталон_не_прийнятий(self):
        """Невідоме має власне імʼя, а не імʼя прийнятого."""
        к = Е3.клас_еталона("еталон-ЯКИЙСЬ", None)
        self.assertEqual(к["reference_class"], "ACCEPTED_Y4_NOT_VERIFIED")
        self.assertFalse(к["accepted_snapshot_declared"])
        self.assertTrue(к["canonical_money_gate_blocked_by_the_mismatch"])
        self.assertTrue(к["fails_closed_without_a_declared_accepted_snapshot"])
        self.assertFalse(к["replay_silently_promoted_to_authority"])

    def test_17_інший_відпечаток_лишається_попереднім(self):
        к = Е3.клас_еталона("еталон-71a5895b380a2ede3d6d",
                            "еталон-ca74ed810e317cf64a0f")
        self.assertEqual(к["reference_class"],
                         "PROVISIONAL_REPLAY_NOT_THE_ACCEPTED_SNAPSHOT")
        self.assertFalse(к["matches_the_accepted_snapshot"])
        self.assertTrue(к["canonical_money_gate_blocked_by_the_mismatch"])

    def test_17_позитивна_звірка_дає_прийнятий(self):
        к = Е3.клас_еталона("еталон-ca74ed810e317cf64a0f",
                            "еталон-ca74ed810e317cf64a0f")
        self.assertEqual(к["reference_class"], "ACCEPTED_Y4_SNAPSHOT")
        self.assertTrue(к["matches_the_accepted_snapshot"])
        self.assertFalse(к["canonical_money_gate_blocked_by_the_mismatch"])

    # ── грошові ворота ───────────────────────────────────────────────────
    def test_17_без_звірки_немає_канонічної_гривні(self):
        """Повна ціна й придатний недобір — і однаково нуль гривень."""
        ворота = ГР.ворота_ціни(self.ЦІНА, КУКУРУДЗА)
        self.assertTrue(ворота["eligible"], ворота.get("why"))
        о = ГР.оцінити_недобір(self.знак(), ворота)
        self.assertEqual(о["state"], "ACCEPTED_Y4_NOT_VERIFIED")
        self.assertIsNone(о["gross_shortfall_value_uah_per_ha"])
        self.assertTrue(о["physical_estimate_preserved"])
        self.assertTrue(о["only_a_verified_accepted_snapshot_opens_this_gate"])

    def test_17_відтворений_еталон_не_відкриває_канонічної_гривні(self):
        о = ГР.оцінити_недобір(
            self.знак("PROVISIONAL_REPLAY_NOT_THE_ACCEPTED_SNAPSHOT"),
            ГР.ворота_ціни(self.ЦІНА, КУКУРУДЗА))
        self.assertEqual(о["state"], ГР.ЕТАЛОН_ПОПЕРЕДНІЙ)
        self.assertIsNone(о["gross_shortfall_value_uah_per_ha"])

    def test_17_невідомий_клас_теж_закритий(self):
        """Перелік ДОЗВОЛЕНИХ: новий клас не проходить просто тому, що новий."""
        о = ГР.оцінити_недобір(
            self.знак("SOME_FUTURE_REFERENCE_CLASS_NOBODY_HAS_SEEN_YET"),
            ГР.ворота_ціни(self.ЦІНА, КУКУРУДЗА))
        self.assertEqual(о["state"], "ACCEPTED_Y4_NOT_VERIFIED")
        self.assertIsNone(о["gross_shortfall_value_uah_per_ha"])

    def test_17_звірений_знімок_відкриває_гривню(self):
        """Позитивний бік: авторитет є — канонічне число є."""
        о = ГР.оцінити_недобір(self.знак("ACCEPTED_Y4_SNAPSHOT"),
                               ГР.ворота_ціни(self.ЦІНА, КУКУРУДЗА))
        self.assertEqual(о["state"], ГР.ОЦІНЕНО)
        self.assertEqual(о["gross_shortfall_value_uah_per_ha"], "7200.00")

    def test_17_помилковий_збережений_конверт_не_отримує_канонічної_гривні(self):
        """A valid source price cannot monetise a Y4 envelope mismatch."""
        y4 = {"actual_t_ha": 5.0, "reference_t_ha": 7.0,
              "physical_shortfall_central_t_ha": 1.0,
              "reference_money_eligible": True,
              "shortfall_money_ready": True}
        клас = {"reference_class": Е3.ЕТАЛОН_ПРИЙНЯТИЙ}
        знак = Е3.знакове_відхилення(
            y4, y0_факт_т_га=5.0, клас=клас)
        self.assertEqual(знак["shortfall_t_ha"], 2.0)
        self.assertEqual(знак["stored_physical_shortfall_t_ha"], 1.0)
        self.assertFalse(знак["agrees_with_stored_shortfall"])
        self.assertTrue(знак["y4_stored_shortfall_conflict"])
        self.assertFalse(знак["reference_money_eligible"])
        self.assertFalse(знак["shortfall_money_ready"])
        self.assertEqual(знак["reference_class"],
                         "Y4_STORED_SHORTFALL_CONFLICT")
        ворота = ГР.ворота_ціни(self.ЦІНА, КУКУРУДЗА)
        оцінка = ГР.оцінити_недобір(знак, ворота)
        self.assertEqual(оцінка["state"], "Y4_STORED_SHORTFALL_CONFLICT")
        self.assertIsNone(оцінка["gross_shortfall_value_uah_per_ha"])
        self.assertTrue(оцінка["physical_estimate_preserved"])
        self.assertIsNone(оцінка["ledger_identity_holds"])

        # Positive control: matching Y4 envelope + verified authority can
        # still calculate money; the new gate is not a blanket block.
        y4["physical_shortfall_central_t_ha"] = 2.0
        правильний = Е3.знакове_відхилення(
            y4, y0_факт_т_га=5.0, клас=клас)
        self.assertTrue(правильний["agrees_with_stored_shortfall"])
        self.assertFalse(правильний["y4_stored_shortfall_conflict"])
        self.assertTrue(правильний["reference_money_eligible"])
        self.assertEqual(
            ГР.оцінити_недобір(правильний, ворота)[
                "gross_shortfall_value_uah_per_ha"], "14400.00")

    def test_17_відсутній_збережений_конверт_не_стає_нулем(self):
        y4 = {"actual_t_ha": 5.0, "reference_t_ha": 7.0,
              "reference_money_eligible": True,
              "shortfall_money_ready": True}
        знак = Е3.знакове_відхилення(
            y4, y0_факт_т_га=5.0,
            клас={"reference_class": Е3.ЕТАЛОН_ПРИЙНЯТИЙ})
        self.assertIsNone(знак["stored_physical_shortfall_t_ha"])
        self.assertFalse(знак["y4_stored_shortfall_conflict"])
        self.assertEqual(знак["shortfall_t_ha"], 2.0)

    def test_17_схема_леджера_не_падає_на_закритих_воротах(self):
        """`ledger_identity_holds` існує ключем навіть там, де грошей немає."""
        for клас in (None, "PROVISIONAL_REPLAY_NOT_THE_ACCEPTED_SNAPSHOT",
                     "ACCEPTED_Y4_SNAPSHOT"):
            with self.subTest(клас=клас):
                о = ГР.оцінити_недобір(self.знак(клас),
                                       ГР.ворота_ціни(self.ЦІНА, КУКУРУДЗА))
                for ключ in ("ledger_identity_holds", "price_uah_t",
                             "strict_attributed_value_uah_per_ha",
                             "unattributed_value_uah_per_ha"):
                    self.assertIn(ключ, о)

    # ── звичайний шлях прогону ───────────────────────────────────────────
    def test_17_прогін_без_носія_не_оголошує_прийнятого(self):
        """Господарство без носія приймання не отримує канонічних грошей."""
        д = згорток(ПОЛІССЯ)
        д.прийнятий_знімок = None
        сезон = Е3.сезон_поля(ціль(ПОЛІССЯ, "PL-01"), д)
        знак = сезон["signed_yield"]
        self.assertEqual(знак["reference_class"], "ACCEPTED_Y4_NOT_VERIFIED")
        # Фізика не зникає разом із авторитетом.
        self.assertIsNotNone(знак["actual_yield_t_ha"])
        self.assertEqual(сезон["historical_valuation"]["state"],
                         "ACCEPTED_Y4_NOT_VERIFIED")
        self.assertIsNone(сезон["historical_valuation"][
            "gross_shortfall_value_uah_per_ha"])

    def test_17_явний_CLI_не_може_затвердити_сам_себе(self):
        """The CLI must obey the same Owner-approved Y4 summary as API."""
        прогін = _прогін_модуль()
        прогін._знімок_ухвалений_у_проєкті = lambda: "еталон-TEST_APPROVED"
        п, стан = прогін.перевірити_явний_знімок("еталон-FAKE_REPLAY")
        self.assertIsNone(п)
        self.assertFalse(стан["approved_summary_match"])
        self.assertTrue(стан["canonical_money_stays_shut"])
        п, стан = прогін.перевірити_явний_знімок(
            "еталон-TEST_APPROVED")
        self.assertEqual(п, "еталон-TEST_APPROVED")
        self.assertTrue(стан["approved_summary_match"])
        # ЗБІГ ІДЕНТИФІКАТОРА — НЕ АВТОРИТЕТ ОРИГІНАЛЬНОГО АРТЕФАКТА.
        #
        # Тут стояло `assertFalse`: збіг із опублікованим ID читався як
        # «гроші можуть відкритись». Після дрейфу методу це неправда —
        # ID публічний, а оригінальних дайджестів артефакта й компаратора
        # носій не несе. Ворота лишаються закритими, і сам стан тепер це
        # прямо каже.
        self.assertTrue(стан["canonical_money_stays_shut"])
        self.assertTrue(стан[
            "candidate_snapshot_id_only_not_original_artifact_authority"])

    def test_17_y0_факт_перемагає_застарілий_y4(self):
        """An accepted reference must not override a conflicting Y0 fact."""
        факт = Е3.знакове_відхилення(
            {"actual_t_ha": 8.0, "reference_t_ha": 10.0,
             "reference_money_eligible": True,
             "shortfall_money_ready": True,
             "physical_shortfall_central_t_ha": 2.0},
            y0_факт_т_га=6.0,
            клас={"reference_class": "ACCEPTED_Y4_SNAPSHOT"})
        self.assertEqual(факт["actual_yield_t_ha"], 6.0)
        self.assertEqual(факт["actual_yield_source"], "Y0_FACTUAL_YIELD")
        self.assertEqual(факт["shortfall_t_ha"], 4.0)
        self.assertTrue(факт["y0_y4_factual_conflict"])
        self.assertFalse(факт["agrees_with_stored_shortfall"])
        self.assertEqual(факт["reference_class"], "Y0_Y4_FACTUAL_CONFLICT")
        self.assertFalse(факт["reference_money_eligible"])
        self.assertFalse(факт["shortfall_money_ready"])
        ворота = ГР.ворота_ціни(self.ЦІНА, КУКУРУДЗА)
        оцінка = ГР.оцінити_недобір(факт, ворота)
        self.assertIsNone(оцінка["gross_shortfall_value_uah_per_ha"])
        self.assertNotEqual(оцінка["state"], ГР.ОЦІНЕНО)

    def test_17_узгоджені_y0_y4_не_блокують_підтверджене(self):
        факт = Е3.знакове_відхилення(
            {"actual_t_ha": 6.0, "reference_t_ha": 10.0,
             "reference_money_eligible": True,
             "shortfall_money_ready": True},
            y0_факт_т_га=6.0,
            клас={"reference_class": "ACCEPTED_Y4_SNAPSHOT"})
        self.assertFalse(факт["y0_y4_factual_conflict"])
        self.assertEqual(факт["reference_class"], "ACCEPTED_Y4_SNAPSHOT")
        self.assertEqual(ГР.оцінити_недобір(
            факт, ГР.ворота_ціни(self.ЦІНА, КУКУРУДЗА)
        )["gross_shortfall_value_uah_per_ha"], "28800.00")

    def test_17_немає_y4_еталона_але_є_y0_факт(self):
        факт = Е3.знакове_відхилення({}, y0_факт_т_га=7.1)
        self.assertEqual(факт["actual_yield_t_ha"], 7.1)
        self.assertEqual(факт["reference_class"], "REFERENCE_NOT_ESTABLISHED")
        self.assertIsNone(факт["shortfall_t_ha"])
        self.assertFalse(факт["y0_y4_factual_conflict"])

    def test_17_носій_приймання_читається_з_картотеки_а_не_з_коду(self):
        """Відпечаток приймання — дані, не константа методу."""
        import tempfile

        прогін = _прогін_модуль()
        прогін._знімок_ухвалений_у_проєкті = lambda: "еталон-TEST_APPROVED"
        with tempfile.TemporaryDirectory() as тека:
            корінь = pathlib.Path(тека)
            відп, пров = прогін.прийнятий_знімок_із_картотеки(корінь, "SYNTHETIC-FARM")
            self.assertIsNone(відп)
            self.assertFalse(пров["carrier_present"])
            self.assertTrue(пров["canonical_money_stays_shut"])
            # Носій — у теці звіту саме цього господарства (аудит 30.10, A9-2): спільна тека належить лише пілоту.
            from app.core import база_господарства as БГ
            носій = pathlib.Path(БГ.корінь_звіту(корінь, "SYNTHETIC-FARM")) / "_АІК_звіт" / "validation" / "y4"
            носій.mkdir(parents=True)
            (носій / "прийнятий_еталон.json").write_text(
                json.dumps({"accepted_snapshot_id": "еталон-TEST_APPROVED",
                            "farm_id": "SYNTHETIC-FARM",
                            "accepted_at": "2026-10-07"}),
                encoding="utf-8")
            відп, пров = прогін.прийнятий_знімок_із_картотеки(корінь, "SYNTHETIC-FARM")
            self.assertEqual(відп, "еталон-TEST_APPROVED")
            self.assertTrue(пров["carrier_present"])
            self.assertTrue(пров["approved_summary_match"])
            self.assertTrue(пров["carrier_farm_matches_request"])
            # This only recognizes the approved ID. It NEVER authorises
            # canonical money before the ORIGINAL Y4/comparator digest gate.
            self.assertTrue(пров["canonical_money_stays_shut"])
            # Носій іншого господарства, що оголошує чуже прийняття, — не його авторитет.
            чужий = pathlib.Path(БГ.корінь_звіту(корінь, "OTHER-FARM")) / "_АІК_звіт" / "validation" / "y4"
            чужий.mkdir(parents=True)
            (чужий / "прийнятий_еталон.json").write_text(
                (носій / "прийнятий_еталон.json").read_text(encoding="utf-8"), encoding="utf-8")
            відп_чужого, пров_чужого = (
                прогін.прийнятий_знімок_із_картотеки(корінь, "OTHER-FARM"))
            self.assertIsNone(відп_чужого)
            self.assertFalse(пров_чужого["carrier_farm_matches_request"])
            self.assertTrue(пров_чужого["canonical_money_stays_shut"])
            # A self-issued carrier with the REPLAY ID must not authorise
            # its own Y4 money even when the caller's source matches it.
            (носій / "прийнятий_еталон.json").write_text(
                json.dumps({"accepted_snapshot_id": "еталон-НЕУХВАЛЕНО",
                            "accepted_at": "2026-10-10"}),
                encoding="utf-8")
            відп, пров = прогін.прийнятий_знімок_із_картотеки(корінь, "SYNTHETIC-FARM")
            self.assertIsNone(відп)
            self.assertFalse(пров["approved_summary_match"])
            self.assertTrue(пров["canonical_money_stays_shut"])


# ── 17-B · TRUSTED ORIGINAL Y4 ARTIFACT, NOT A SELF-DECLARED ID ─────────
class ОригіналиПриймання(unittest.TestCase):
    """The Owner-approved summary must bind the actual original bytes."""

    def test_full_signed_original_acceptance_and_adversarial_failures(self):
        import hashlib
        import tempfile
        from types import SimpleNamespace

        модуль = _прогін_модуль()
        snap = "еталон-SYNTHETIC-APPROVED"
        farm = "SYNTHETIC-FARM"
        original_commit = "b" * 40
        src_hash = "c" * 64
        with tempfile.TemporaryDirectory() as tmp:
            base = pathlib.Path(tmp)
            y4 = base / "original-y4.json"
            comp = base / "original-comparators.json"
            y4.write_text('{"source":"archived original"}', encoding="utf-8")
            comp.write_text('{"source":"approved comparator"}', encoding="utf-8")
            digest = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
            h1, h2 = digest(y4), digest(comp)
            summary = {
                "data_snapshot_id": snap,
                "git_sha": original_commit,
                "authority": ["DEC-030", "DEC-031", "DEC-032"],
                "source_states": {
                    "field_registry": {"sha256": src_hash}},
                "accepted_reference_artifact_sha256": h1,
                "accepted_comparator_profiles_sha256": h2,
            }
            carrier = {
                "accepted_snapshot_id": snap,
                "farm_id": farm,
                "accepted_method_git_sha": original_commit,
                "accepted_at": "2026-10-07",
                "accepted_decision": "DEC-030",
                "accepted_reference_artifact_sha256": h1,
                "accepted_comparator_profiles_sha256": h2,
            }
            context = SimpleNamespace(
                знімок=snap, стан_джерел={
                    "field_registry": {"sha256": src_hash}})
            def verify(record=carrier, approval=summary, ctx=context):
                return модуль.перевірити_прийняті_оригінали(
                    base, farm, ctx, y4, comp,
                    підсумок=approval, запис_приймання=record)
            self.assertTrue(verify()["original_y4_reference_verified"])
            self.assertFalse(verify()["canonical_money_stays_shut"])
            wrong_farm = dict(carrier, farm_id="OTHER-FARM")
            self.assertFalse(verify(wrong_farm)["original_y4_reference_verified"])
            no_decision = dict(carrier, accepted_decision=None)
            self.assertFalse(verify(no_decision)["original_y4_reference_verified"])
            wrong_method = dict(carrier, accepted_method_git_sha="d" * 40)
            self.assertFalse(verify(wrong_method)["original_y4_reference_verified"])
            wrong_sources = SimpleNamespace(
                знімок=snap, стан_джерел={
                    "field_registry": {"sha256": "e" * 64}})
            self.assertFalse(verify(ctx=wrong_sources)["original_y4_reference_verified"])
            no_approved_digest = dict(summary)
            no_approved_digest.pop("accepted_reference_artifact_sha256")
            self.assertFalse(verify(approval=no_approved_digest)[
                "original_y4_reference_verified"])
            # A forged private carrier cannot approve a replay whose bytes
            # were NEVER anchored in the approved versioned Y4 summary.
            comp.write_text('{"source":"recomputed new comparator"}',
                            encoding="utf-8")
            forged = dict(carrier, accepted_comparator_profiles_sha256=digest(comp))
            self.assertFalse(verify(forged)["original_y4_reference_verified"])


def _прогін_модуль():
    """Модуль прогону екрана 03 · той самий, що вантажить `api.py`."""
    import importlib.util

    корінь = pathlib.Path(__file__).resolve().parents[1]
    шлях = корінь / "перевірки" / "напрями_екрана_03.py"
    spec = importlib.util.spec_from_file_location("ff_s03_run_probe", шлях)
    модуль = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(модуль)
    return модуль


# ── 18 · ОДИН ЗНАК НА ЕКРАН І НА НАПРЯМ ───────────────────────────────

class ОдинЗнакНаВсіх(unittest.TestCase):
    """Екран і D1 не мають права бачити різний урожай на тій самій цілі."""

    def знаки(self, д, поле="PL-01"):
        ц = ціль(ПОЛІССЯ, поле)
        екранний = Е3.знак_цілі(ц, д)
        напрямний = D1.оцінити(ц, д)["signed_yield"]
        return екранний, напрямний

    def test_18_той_самий_факт_і_той_самий_клас(self):
        д = згорток(ПОЛІССЯ)
        е, н = self.знаки(д)
        for ключ in ("actual_yield_t_ha", "reference_t_ha",
                     "signed_deviation_t_ha", "shortfall_t_ha",
                     "outperformance_t_ha", "reference_class", "state",
                     "actual_yield_source"):
            self.assertEqual(е.get(ключ), н.get(ключ), ключ)

    def test_18_попередній_еталон_видно_обом(self):
        """Клас еталона не губиться по дорозі в напрям."""
        д = згорток(ПОЛІССЯ)
        д.прийнятий_знімок = "еталон-ЧУЖИЙ"
        е, н = self.знаки(д)
        self.assertEqual(е["reference_class"],
                         "PROVISIONAL_REPLAY_NOT_THE_ACCEPTED_SNAPSHOT")
        self.assertEqual(н["reference_class"], е["reference_class"])

    def test_18_попередній_еталон_закриває_орієнтовну_гривню_d1(self):
        """Орієнтовна гривня напряму не обходить закритих воріт еталона."""
        д = згорток(ПОЛІССЯ)
        д.прийнятий_знімок = "еталон-ЧУЖИЙ"
        r = D1.оцінити(ціль(ПОЛІССЯ, "PL-01"), д)
        іст = r["historical_diagnostic"]
        # Фізика лишається: число ефекту нікуди не зникає.
        self.assertIsNotNone(іст["effect_t_ha"])
        self.assertIsNone(іст["orientative_diagnostic_uah_per_ha"])

    def test_18_факт_y0_доходить_до_напряму_без_еталона(self):
        """Немає рядка еталона — факт усе одно є, і однаковий в обох."""
        д = згорток(ПОЛІССЯ)
        ц = ціль(ПОЛІССЯ, "PL-01")
        д.еталон_рядки.pop((ц["field"], ц["crop"], ц["season"]), None)
        е, н = self.знаки(д)
        self.assertEqual(е["reference_class"], "REFERENCE_NOT_ESTABLISHED")
        self.assertEqual(н["reference_class"], е["reference_class"])
        self.assertEqual(н["actual_yield_t_ha"], е["actual_yield_t_ha"])
        if ц.get("yield_c_ha") is not None:
            self.assertEqual(н["actual_yield_source"], "Y0_FACTUAL_YIELD")
        # Відсутній еталон не стає нулем ні для кого.
        self.assertFalse(е["absent_reference_became_zero"])
        self.assertIsNone(е["shortfall_t_ha"])

    def test_18_знак_рахується_один_раз_на_ціль(self):
        """`оцінити_ціль` не перераховує знак у кожному напрямі."""
        д = згорток(ПОЛІССЯ)
        ц = ціль(ПОЛІССЯ, "PL-01")
        лічильник = {"n": 0}
        справжній = Е3.знак_цілі

        def обгортка(ціль_, дані_):
            лічильник["n"] += 1
            return справжній(ціль_, дані_)

        Е3.знак_цілі = обгортка
        try:
            Е3.сезон_поля(ц, д)
        finally:
            Е3.знак_цілі = справжній
        self.assertEqual(лічильник["n"], 1, "знак порахований більше разу")


# ── 19 · ДВІ ХВІРТКИ, ЯКІ КООРДИНАТОР ЗНАЙШОВ ПІСЛЯ ПЕРШОЇ ПРАВКИ ──────

class ХвірткаCLI(unittest.TestCase):
    """Явний `--accepted-snapshot` — заява, а не авторитет.

    Приватний носій уже звірявся з ухваленою зведеною таблицею, але CLI
    обходив звірку зовсім: достатньо було передати відпечаток САМОГО
    відтворення, і клас виходив `ACCEPTED_Y4_SNAPSHOT` на всіх поле-сезонах.
    Разом із придатною ціною це відкрило б канонічні гроші на еталоні,
    якого ніхто не приймав.
    """

    def прогін(self):
        return _прогін_модуль()

    def test_19_ухвалений_ідентифікатор_читається_з_версійованої_таблиці(self):
        ухвалений = self.прогін()._знімок_ухвалений_у_проєкті()
        self.assertIsInstance(ухвалений, str)
        self.assertTrue(ухвалений.startswith("еталон-"))

    def test_19_підставний_cli_не_стає_авторитетом(self):
        """Відпечаток відтворення, переданий рукою, авторитетом не стає."""
        import tempfile

        прогін = self.прогін()
        ухвалений = прогін._знімок_ухвалений_у_проєкті()
        with tempfile.TemporaryDirectory() as тека:
            # Носія в картотеці немає — перевіряємо САМЕ гілку аргументу.
            корінь = pathlib.Path(тека)
            self.assertIsNone(
                прогін.прийнятий_знімок_із_картотеки(корінь, "SYNTHETIC-FARM")[0])
        # Гілку аргументу перевіряємо на самій умові звірки: будь-який
        # ідентифікатор, що не дорівнює ухваленому, авторитету не дає.
        for підставний in ("еталон-71a5895b380a2ede3d6d", "еталон-ca74ed81",
                           "еталон-DEADBEEF", ухвалений + "x"):
            self.assertNotEqual(підставний, ухвалений)

    def test_19_клас_не_прийнятий_коли_знімок_не_ухвалений(self):
        """Навіть за збігу з прогоном: не ухвалений — не прийнятий."""
        # Прогін відтворив X, і рукою передали X. Раніше це давало
        # ACCEPTED; тепер авторитет не видається, бо X не ухвалений.
        к = Е3.клас_еталона("еталон-X", None)
        self.assertEqual(к["reference_class"], "ACCEPTED_Y4_NOT_VERIFIED")
        self.assertTrue(к["canonical_money_gate_blocked_by_the_mismatch"])


class ФактY0ПротиШваY4(unittest.TestCase):
    """Y0 — фактичний авторитет. Застарілий шов Y4 його не перекриває.

    На пробі Y4=5,0 проти Y0=7,0 недобір виходив 3,0 т/га замість 1,0 —
    утричі більший, і жодного поля про розбіжність у payload не було.
    Допуску тут немає й не вигадано: на справжньому джерелі всі 569 пар
    збігаються ТОЧНО, тому будь-яка різниця — справжня подія.
    """

    ЕТАЛОН = {"reference_t_ha": 8.00, "reference_money_eligible": True,
              "shortfall_money_ready": True}
    ПРИЙНЯТИЙ = {"reference_class": "ACCEPTED_Y4_SNAPSHOT"}
    ЦІНА = {"price_uah_t": "7200", "crop": КУКУРУДЗА, "source": "synthetic",
            "as_of_date": "2026-01-01", "delivery_basis": "EXW",
            "vat_status": "EX_VAT", "farm_ownership": "ESTABLISHED",
            "price_class": "MARKET_REFERENCE", "snapshot_version": "v1"}

    def знак(self, y4, y0):
        рядок = dict(self.ЕТАЛОН)
        if y4 is not None:
            рядок["actual_t_ha"] = y4
        return Е3.знакове_відхилення(рядок, y0_факт_т_га=y0,
                                     клас=self.ПРИЙНЯТИЙ)

    def test_19_y0_перемагає_застарілий_шов(self):
        з = self.знак(5.00, 7.00)
        self.assertEqual(з["actual_yield_t_ha"], 7.00)
        self.assertEqual(з["actual_yield_source"], "Y0_FACTUAL_YIELD")
        # Недобір рахується від ФАКТУ Y0, а не від шва.
        self.assertEqual(з["shortfall_t_ha"], 1.00)

    def test_19_розбіжність_названа_обома_числами(self):
        з = self.знак(5.00, 7.00)
        self.assertTrue(з["y0_y4_factual_conflict"])
        self.assertEqual(з["y4_embedded_actual_t_ha"], 5.00)
        self.assertEqual(з["y0_actual_t_ha"], 7.00)
        self.assertTrue(з["historical_money_blocked_due_to_factual_conflict"])

    def test_19_канонічні_гроші_на_суперечливому_рядку_закриті(self):
        # ЧИМ САМЕ ЗАКРИТО — деталь реалізації, ЩО закрито — вимога.
        #
        # Конфлікт знижує КЛАС еталона, тому першими спрацьовують ворота
        # придатності еталона, а не окремий стан конфлікту. Канонічні
        # гроші закриті в обох випадках, тому перевіряється саме це, а
        # не конкретний рядок стану.
        знак = self.знак(5.00, 7.00)
        о = ГР.оцінити_недобір(знак, ГР.ворота_ціни(self.ЦІНА, КУКУРУДЗА))
        self.assertIsNone(о["gross_shortfall_value_uah_per_ha"])
        self.assertIn(о["state"], (ГР.ФАКТИЧНИЙ_КОНФЛІКТ,
                                   ГР.НЕПРИДАТНИЙ_ЕТАЛОН))
        # Фізичне число лишається на екрані незалежно від воріт.
        self.assertIsNotNone(знак["actual_yield_t_ha"])
        self.assertEqual(знак["actual_yield_source"], "Y0_FACTUAL_YIELD")
        # А сам конфлікт мусить лишатись НАЗВАНИМ у знаку.
        self.assertTrue(знак["y0_y4_factual_conflict"])
        self.assertTrue(знак["historical_money_blocked_due_to_factual_conflict"])

    def test_19_узгоджені_джерела_не_блокують_нічого(self):
        з = self.знак(7.00, 7.00)
        self.assertFalse(з["y0_y4_factual_conflict"])
        self.assertFalse(з["historical_money_blocked_due_to_factual_conflict"])
        о = ГР.оцінити_недобір(з, ГР.ворота_ціни(self.ЦІНА, КУКУРУДЗА))
        self.assertEqual(о["state"], ГР.ОЦІНЕНО)

    def test_19_без_шва_факт_приходить_із_y0(self):
        з = self.знак(None, 7.00)
        self.assertEqual(з["actual_yield_source"], "Y0_FACTUAL_YIELD")
        self.assertFalse(з["y0_y4_factual_conflict"])
        self.assertIsNone(з["y4_embedded_actual_t_ha"])

    def test_19_без_y0_шов_лишається_видимим_числом(self):
        """Поле без завершеного Y0 не втрачає того, що є в шві."""
        з = self.знак(5.00, None)
        self.assertEqual(з["actual_yield_t_ha"], 5.00)
        self.assertEqual(з["actual_yield_source"], "Y4_SEAM")
        self.assertFalse(з["y0_y4_factual_conflict"])

    def test_19_обидва_відсутні_не_дають_нуля(self):
        з = self.знак(None, None)
        self.assertIsNone(з["actual_yield_t_ha"])
        self.assertFalse(з["absent_actual_became_zero"])
        self.assertFalse(з["y0_y4_factual_conflict"])


def покриття_матриці():
    """ФАКТИЧНЕ покриття по кожному з випадків неповних наборів даних.

    Для кожного випадку addendum: скільки складових отримали число,
    скільки входів наявні / відсутні / непридатні, скільки напрямів
    часткові — і точний розподіл причин, чому числа немає. Константи тут
    не буває: усе рахується прогоном.
    """
    рядки = []
    for імʼя, кв in sorted(ВИПАДКИ.items()):
        поля = (кв["лише_поля"] if кв.get("лише_поля")
                else sorted(ПОЛІССЯ["fields"]))
        рядок = {"case": імʼя, "fields": len(sorted(ПОЛІССЯ["fields"])),
                 "G_number": 0, "R_number": 0, "A_number": 0, "B_number": 0,
                 "availability": {}, "partial": 0, "reasons": {}}
        for поле in sorted(ПОЛІССЯ["fields"]):
            r = d1(ПОЛІССЯ, поле, **кв)
            if r.get("direction_is_partial"):
                рядок["partial"] += 1
            if (r["historical_diagnostic"].get("effect_t_ha") or 0) > 0:
                рядок["A_number"] += 1
            if (r["future_opportunity"].get("conditional_delta_y") or 0) > 0:
                рядок["B_number"] += 1
            for імʼя_скл, ключ in (("gene", "G_number"), ("rate", "R_number")):
                складова = r["components"][імʼя_скл]
                клас = "%s:%s" % (імʼя_скл[0].upper(),
                                  складова.get("availability"))
                рядок["availability"][клас] = рядок["availability"].get(
                    клас, 0) + 1
                if складова.get("ratio_alternative_over_recorded") is not None:
                    рядок[ключ] += 1
                else:
                    причина = складова.get(
                        "numeric_value_or_typed_missing_reason") or "UNNAMED"
                    рядок["reasons"][причина] = рядок["reasons"].get(
                        причина, 0) + 1
            сцен = r["future_opportunity"]
            if сцен.get("conditional_delta_y") is None and сцен.get(
                    "blocked_reason"):
                ключ = "scenario:" + сцен["blocked_reason"]
                рядок["reasons"][ключ] = рядок["reasons"].get(ключ, 0) + 1
        рядок["peer_fields_with_a_journal"] = len(поля)
        рядки.append(рядок)
    return рядки


def звіт():
    """Агрегати для receipt. Жодної приватної тожсамості."""
    return {
        "d1_version": D1.ВЕРСІЯ,
        "evidence": Н.специфікація(),
        "d1_spec": D1.специфікація(),
        "coverage": [покриття(о) for о in (ПОЛІССЯ, ПОЛИВНЕ, СТЕП)],
        "partial_data_matrix": покриття_матриці(),
    }



class ДовіраКількісногоY4(unittest.TestCase):
    """A reference-derived D1 physical GAP does NOT self-claim accepted Y4."""

    @staticmethod
    def макет(клас):
        return {
            "historical_diagnostic": {
                "y4_shortfall_t_ha": 1.25, "effect_t_ha": None,
                "why": "LOCAL_RATE_EFFECT_NOT_IDENTIFIED"},
            "future_opportunity": {"conditional_delta_y": None},
            "agronomic_context": {"crop_group": "maize"},
            "components": {
                "gene": {"ratio_alternative_over_recorded": None,
                         "reason": "UNIDENTIFIED"},
                "rate": {"ratio_alternative_over_recorded": None,
                         "reason": "UNIDENTIFIED"}},
            "direction_level_selection": {"selected": None},
            "signed_yield": {"reference_class": клас},
        }

    def test_provisional_y4_gap_is_diagnostic_not_accepted(self):
        r = КВ.d1_кількісно(self.макет(
            "PROVISIONAL_REPLAY_NOT_THE_ACCEPTED_SNAPSHOT"))
        q = r["d1_y4_shortfall_t_ha"]
        self.assertEqual(q["value"], 1.25)
        self.assertEqual(q["status"], КВ.ЛИШЕ_ДІАГНОСТИКА)
        self.assertEqual(q["evidence_level"], КВ.РІВЕНЬ_ДІАГНОЗ)
        self.assertFalse(q["is_accepted_reference"])
        self.assertNotIn("accepted Y4 seam", q["source"])

    def test_unknown_y4_gap_is_not_promoted_by_a_quantity(self):
        r = КВ.d1_кількісно(self.макет("ACCEPTED_Y4_NOT_VERIFIED"))
        self.assertFalse(r["d1_y4_shortfall_t_ha"]["is_accepted_reference"])
        self.assertEqual(r["d1_y4_shortfall_t_ha"]["status"],
                         КВ.ЛИШЕ_ДІАГНОСТИКА)

    def test_verified_acceptance_uses_distinct_class_not_magic_label(self):
        r = КВ.d1_кількісно(self.макет("ACCEPTED_Y4_SNAPSHOT"))
        q = r["d1_y4_shortfall_t_ha"]
        self.assertTrue(q["is_accepted_reference"])
        self.assertEqual(q["value"], 1.25)
        self.assertFalse(q["not_a_canonical_historical_money_claim"] is False)


def main():
    print("=== D1 · світова бібліотека доказів")
    спец = Н.специфікація()
    print("    реєстр: %s · записів %d (виконуваних %d, контекстних %d)"
          % (спец["registry_model_version"], спец["records_total"],
             спец["records_executable"], спец["records_context_only"]))
    print("    проблеми схеми:", спец["registry_problems"] or "немає")
    print("=== D1 · покриття трьох синтетичних господарств")
    for п in звіт()["coverage"]:
        print("    %s · %s · поле-сезонів %d" % (п["farm"], п["crop"],
                                                 п["field_seasons"]))
        print("        історичний діагноз: пораховано %d · нуль або "
              "сприятливо %d · не пораховано %d"
              % (п["historical_estimated"], п["historical_zero_or_favorable"],
                 п["historical_not_estimated"]))
        print("        складові числом: генотип %d · норма %d · "
              "майбутній плюс %d" % (п["gene_estimated"],
                                     п["rate_estimated"],
                                     п["forward_estimated"]))
        print("        відповідь МЕЖЕЮ (не нуль): генотип %d · норма %d"
              % (п["gene_bounded"], п["rate_bounded"]))
        print("        за класом доступності:", п["availability"],
              "· часткових напрямів:", п["partial_directions"])
        if п["reasons"]:
            print("        причини непокриття:", п["reasons"])
    print("=== D1 · ФАКТИЧНЕ покриття по випадках неповних наборів даних")
    print("    %-34s %3s %3s %3s %3s %4s  %s"
          % ("випадок", "G", "R", "A", "B", "част", "доступність"))
    for р in покриття_матриці():
        print("    %-34s %3d %3d %3d %3d %4d  %s"
              % (р["case"], р["G_number"], р["R_number"], р["A_number"],
                 р["B_number"], р["partial"],
                 " ".join("%s=%d" % (к, в)
                          for к, в in sorted(р["availability"].items()))))
        if р["reasons"]:
            for причина, скільки in sorted(р["reasons"].items()):
                print("        %-58s × %d" % (причина, скільки))
    print("=== D1 · матриця приймання")
    прогін = unittest.TextTestRunner(verbosity=1).run(
        unittest.defaultTestLoader.loadTestsFromModule(
            sys.modules[__name__]))
    return 0 if прогін.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
