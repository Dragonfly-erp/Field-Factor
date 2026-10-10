#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Числова звірка середовища поля з оголошеним конвертом джерела.

Що саме тут стережеться. До появи `середовище.py` «агроклиматичне
зіставлення» запису бібліотеки було РЕЧЕННЯМ у полі
`source_agroclimatic_match_rule`, і ніщо його не перевіряло: запис
допускався до поля за культурою, режимом води й опорою норми. Поле з
зміряною текстурою SANDY LOAM отримувало плече з кальцієвого чорнозему,
бо проза твердила, що це «близький аналог».

Ці перевірки тримають три межі:

1. **Мовчання джерела не є збігом.** Вісь, про яку джерело не сказало
   нічого, лишається мовчанням і знижує довіру. Вона не йде ні в
   «всередині», ні в «поза».
2. **Невідоме на боці поля не стає нулем.** Незміряна вісь випадає з
   порівняння з названою причиною.
3. **ЄКО і органічна речовина не додаються.** Синтетичного індексу
   родючості немає: будь-яка вага для нього була б вигадана тут.
"""

import pathlib
import sys
import unittest

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(КОРІНЬ))

from app.core.напрями import наука as Н             # noqa: E402
from app.core.напрями import середовище as СР       # noqa: E402

УГОРЩИНА = "ev.maize.density.arms.hungary_chernozem.2015"
АЙОВА = "ev.maize.density.rate_by_soil_interaction.iowa.2017"
НЕБРАСКА = "ev.maize.density.rainfed_low_density.nebraska.2018"


def конверт(ід):
    for з in Н.реєстр()["records"]:
        if з["evidence_id"] == ід:
            return з.get("source_environment_envelope")
    raise AssertionError("запису %s у реєстрі немає" % ід)


class Дані:
    """Найменший носій, який питає рівно те, що питає модуль."""

    def __init__(self, ознаки=None, погода=None, модель=None):
        self._ознаки = ознаки or {}
        self._погода = погода or {}
        self.ґрунт_модельований = модель or {}

    def ознаки(self, поле):
        return self._ознаки

    def погода(self, поле, культура, сезон):
        return self._погода


ЦІЛЬ = {"field": "F1", "crop": "Кукурудза на зерно", "season": 2025}

ПОВНЕ = dict(
    ознаки={"ЄКО": 14.6, "орг_речовина": 2.31, "USDA_texture": "LOAM"},
    погода={"опади_сума_мм": 479.4, "опади_весна_мм": 117.1,
            "опади_осінь_мм": 57.6,
            "сума_активних_температур_вище_10": 2522.5,
            "днів_Tmax_вище_30": 10, "радіація_сума_МДж": 2896.7})


class ОсіСередовища(unittest.TestCase):

    def test_зміряне_несе_одиницю_і_клас(self):
        с = СР.описати(Дані(**ПОВНЕ), ЦІЛЬ, режим=None)
        єко = с["axes"]["cation_exchange_capacity"]
        self.assertEqual(єко["value"], 14.6)
        self.assertEqual(єко["unit"], "cmol(+)/kg")
        self.assertEqual(єко["measurement"], СР.ЗМІРЯНО)
        self.assertEqual(с["measured_axis_count"], 9)

    def test_незміряна_вісь_не_стає_нулем(self):
        """Головна межа: відсутнє число не підмінюється нулем."""
        с = СР.описати(Дані(ознаки={"USDA_texture": "LOAM"}), ЦІЛЬ)
        for і in ("cation_exchange_capacity", "organic_matter",
                  "growing_season_precipitation"):
            в = с["axes"][і]
            self.assertIsNone(в["value"], і)
            self.assertNotEqual(в["value"], 0, і)
            self.assertEqual(в["measurement"], СР.НЕ_ВСТАНОВЛЕНО, і)
            self.assertTrue(в["why_not_measured"], і)
        self.assertTrue(с["missing_axis_is_omitted_never_zeroed"])
        self.assertIn("cation_exchange_capacity", с["axes_not_established"])

    def test_полив_не_виводиться_з_опадів(self):
        """Сухий сезон не є доказом відсутності поливу."""
        сухо = СР.описати(Дані(ознаки={}, погода={"опади_сума_мм": 120.0}),
                          ЦІЛЬ, режим=None)
        вода = сухо["axes"]["water_regime"]
        self.assertEqual(вода["value"], СР.РЕЖИМ_НЕ_ЗАПИСАНИЙ)
        self.assertEqual(вода["measurement"], СР.НЕ_ВСТАНОВЛЕНО)
        self.assertTrue(вода["irrigation_was_not_inferred_from_rainfall"])
        self.assertTrue(вода["a_dry_season_is_not_proof_of_no_irrigation"])
        # Вологий сезон так само не доводить поливу.
        мокро = СР.описати(Дані(ознаки={}, погода={"опади_сума_мм": 900.0}),
                           ЦІЛЬ, режим=None)
        self.assertEqual(мокро["axes"]["water_regime"]["value"],
                         СР.РЕЖИМ_НЕ_ЗАПИСАНИЙ)

    def test_записаний_режим_береться_як_записаний(self):
        с = СР.описати(Дані(**ПОВНЕ), ЦІЛЬ, режим=Н.ПОЛИВ)
        вода = с["axes"]["water_regime"]
        self.assertEqual(вода["value"], Н.ПОЛИВ)
        self.assertEqual(вода["measurement"], СР.ЗМІРЯНО)

    def test_єко_і_орг_не_зливаються_в_індекс(self):
        """Вигадати вагу для одного з них тут було б вигадкою ознаки."""
        с = СР.описати(Дані(**ПОВНЕ), ЦІЛЬ)
        м = с["fertility_mechanism"]
        self.assertEqual(sorted(м["indicators"]),
                         ["cation_exchange_capacity", "organic_matter"])
        self.assertTrue(м["indicators_are_not_additive"])
        self.assertTrue(м["no_synthetic_fertility_index_is_computed"])
        # Підстава не вигадана: вона з опублікованого VIF джерела.
        self.assertIn("10.1007/s11119-016-9464-7", м["why"])
        for ключ in с:
            self.assertNotIn("fertility_index", str(ключ))

    def test_жодного_водного_балансу(self):
        с = СР.описати(Дані(**ПОВНЕ), ЦІЛЬ)
        self.assertTrue(с["no_root_zone_water_balance"])
        self.assertTrue(с["no_pedotransfer_or_moisture_prediction"])
        self.assertTrue(с["no_independent_water_penalty"])
        # Осі модельованої вологи в описі немає взагалі.
        self.assertNotIn("soil_moisture", str(sorted(с["axes"])))


class ЗвіркаЗДжерелом(unittest.TestCase):

    def налаштувати(self):
        return СР.описати(Дані(**ПОВНЕ), ЦІЛЬ, режим=None)

    def test_мовчання_джерела_не_зараховується_за_збіг(self):
        """Угорський запис не називає ЖОДНОГО свого агроклиматичного числа."""
        зв = СР.звірити(self.налаштувати(), конверт(УГОРЩИНА))
        self.assertEqual(зв["inside"], [])
        self.assertEqual(зв["outside"], [])
        self.assertEqual(зв["comparable_axis_count"], 0)
        self.assertGreaterEqual(len(зв["source_is_silent_about"]), 8)
        self.assertTrue(зв["unstated_axes_lower_confidence"])
        self.assertTrue(зв["silence_counts_as_neither_match_nor_mismatch"])
        for і in зв["source_is_silent_about"]:
            self.assertEqual(зв["axes"][і]["state"], СР.ДЖЕРЕЛО_МОВЧИТЬ, і)
            self.assertTrue(зв["axes"][і]["why"], і)

    def test_тип_ґрунту_не_порівнюється_з_класом_текстури(self):
        """Чорнозем — це тип ґрунту, а не клас текстури USDA."""
        зв = СР.звірити(self.налаштувати(), конверт(УГОРЩИНА))
        т = зв["axes"]["soil_texture_class"]
        self.assertEqual(т["state"], СР.НЕ_ПОРІВНЯННО)
        self.assertIn("soil TYPE", т["why"])
        self.assertIn("soil_texture_class", зв["not_comparable"])

    def test_незаписаний_режим_це_умовна_сумісність_а_не_збіг(self):
        зв = СР.звірити(self.налаштувати(), конверт(АЙОВА))
        в = зв["axes"]["water_regime"]
        self.assertEqual(в["state"], СР.СУМІСНО_БЕЗ_ЗАПИСУ)
        self.assertIn("water_regime",
                      зв["compatible_only_because_the_field_side_is_not_recorded"])
        # Умовна сумісність НЕ йде ні у збіг, ні в «не порівнянно».
        self.assertNotIn("water_regime", зв["inside"])
        self.assertNotIn("water_regime", зв["not_comparable"])
        self.assertIn("assumed, not established", в["why"])

    def test_числові_осі_справді_порівнюються(self):
        """Айова оголошує ЄКО, органіку і опади числами — їх і звіряємо."""
        зв = СР.звірити(self.налаштувати(), конверт(АЙОВА))
        for і in ("cation_exchange_capacity", "organic_matter",
                  "growing_season_precipitation"):
            self.assertIn(і, зв["inside"], і)
            self.assertEqual(зв["axes"][і]["state"], СР.ВСЕРЕДИНІ, і)
            self.assertEqual(зв["axes"][і]["distance_from_the_envelope"], 0.0)
        self.assertEqual(зв["comparable_axis_count"], 3)
        self.assertFalse(зв["any_axis_outside"])

    def test_поза_конвертом_несе_бік_і_відстань(self):
        """Поле з ЄКО 8 нижче за дослджений Айовою діапазон."""
        бідне = СР.описати(Дані(
            ознаки={"ЄКО": 8.0, "орг_речовина": 0.9, "USDA_texture": "SAND"},
            погода={"опади_сума_мм": 300.0}), ЦІЛЬ)
        зв = СР.звірити(бідне, конверт(АЙОВА))
        єко = зв["axes"]["cation_exchange_capacity"]
        self.assertEqual(єко["state"], СР.ПОЗА)
        self.assertEqual(єко["side"], "BELOW")
        self.assertAlmostEqual(єко["distance_from_the_envelope"], 4.2, places=4)
        опади = зв["axes"]["growing_season_precipitation"]
        self.assertEqual(опади["side"], "BELOW")
        self.assertAlmostEqual(опади["distance_from_the_envelope"], 128.0,
                               places=4)
        self.assertTrue(зв["any_axis_outside"])
        self.assertTrue(зв["a_single_outside_axis_is_a_mismatch"])

    def test_одна_розбіжна_вісь_не_перекривається_кількістю_збігів(self):
        """Три збіги не скасовують одну виразно іншу умову зростання."""
        майже = СР.описати(Дані(
            ознаки={"ЄКО": 14.6, "орг_речовина": 2.31, "USDA_texture": "LOAM"},
            погода={"опади_сума_мм": 150.0}), ЦІЛЬ)
        зв = СР.звірити(майже, конверт(АЙОВА))
        self.assertEqual(sorted(зв["inside"]),
                         ["cation_exchange_capacity", "organic_matter"])
        self.assertEqual(зв["outside"], ["growing_season_precipitation"])
        self.assertTrue(зв["any_axis_outside"])

    def test_незміряна_вісь_поля_названа_а_не_занулена(self):
        голе = СР.описати(Дані(ознаки={}, погода={}), ЦІЛЬ)
        зв = СР.звірити(голе, конверт(АЙОВА))
        self.assertIn("cation_exchange_capacity", зв["field_is_not_measured_for"])
        в = зв["axes"]["cation_exchange_capacity"]
        self.assertEqual(в["state"], СР.ПОЛЕ_МОВЧИТЬ)
        self.assertIsNone(в["field_value"])
        self.assertTrue(в["why"])
        self.assertEqual(зв["comparable_axis_count"], 0)

    def test_небраска_збігається_текстурою_бо_назвала_її(self):
        зв = СР.звірити(self.налаштувати(), конверт(НЕБРАСКА))
        self.assertIn("soil_texture_class", зв["inside"])
        self.assertIn("LOAM",
                      зв["axes"]["soil_texture_class"]["source_allows"])

    def test_порядок_осей_оголошений_і_стабільний(self):
        зв = СР.звірити(self.налаштувати(), конверт(АЙОВА))
        self.assertEqual(зв["axis_order"], list(СР.ОСІ))
        self.assertEqual(sorted(зв["axes"]), sorted(СР.ОСІ))


class ЗаписиДжерел(unittest.TestCase):
    """Те, що встановлено в бібліотеці, мусить відповідати прочитаному."""

    def запис(self, ід):
        for з in Н.реєстр()["records"]:
            if з["evidence_id"] == ід:
                return з
        raise AssertionError(ід)

    def test_айова_не_несе_жодного_польового_коефіцієнта(self):
        """Джерело саме заперечує стабільну взаємодію — числа тут немає."""
        з = self.запис(АЙОВА)
        self.assertEqual(з["role"], Н.ЛИШЕ_КОНТЕКСТ)
        self.assertEqual(з["transfer"]["state"], "NO_FIELD_TRANSFER")
        е = з["effect"]
        self.assertEqual(е["site_years_with_a_meaningful_optimization"], 3)
        self.assertEqual(е["site_years_with_a_negative_rate_yield_correlation"], 6)
        self.assertEqual(е["site_years_with_a_positive_rate_yield_correlation"], 1)
        self.assertEqual(е["site_years_not_significant"], 2)
        self.assertEqual(sum((е["site_years_with_a_negative_rate_yield_correlation"],
                              е["site_years_with_a_positive_rate_yield_correlation"],
                              е["site_years_not_significant"])), 9)
        self.assertTrue(е["cec_sign_is_not_stable_across_site_years"])
        self.assertFalse(з["mapping"][
            "linear_scaling_to_an_arbitrary_density_change_permitted"])

    def test_айова_несе_опубліковану_колінеарність_єко_і_органіки(self):
        """Підстава не додавати два бонуси — з джерела, не з голови."""
        к = self.запис(АЙОВА)["effect"]["collinearity_reported_by_the_source"]
        self.assertIn("CEC", к["variance_inflation_factor_above_10_for"])
        self.assertIn("SOM", к["variance_inflation_factor_above_10_for"])

    def test_небраска_це_НАПРЯМОК_бо_повного_тексту_немає(self):
        з = self.запис(НЕБРАСКА)
        self.assertFalse(з["verified"]["full_text_read"])
        self.assertIn("403", з["verified"]["access"])
        е = з["effect"]
        self.assertEqual(е["environments"], 6)
        self.assertEqual(е["environments_where_more_than_20k_decreased_yield"], 3)
        self.assertEqual(е["environments_where_more_than_20k_increased_yield"], 1)
        self.assertEqual(е["tested_rates_seeds_per_ha"], [20000, 57000])
        self.assertIn("would be invention", е["why_no_field_number"])

    def test_жоден_новий_запис_не_став_виконуваним(self):
        """Розширення бібліотеки не відкриває нових чисел саме по собі."""
        виконувані = [з["evidence_id"] for з in Н.реєстр()["records"]
                      if з.get("role") == Н.ВИКОНУВАНИЙ]
        self.assertNotIn(АЙОВА, виконувані)
        self.assertNotIn(НЕБРАСКА, виконувані)
        self.assertEqual(len(виконувані), 1)

    def test_опора_норми_трьох_джерел_не_перетинається_в_одну(self):
        """Три джерела тестували РІЗНІ діапазони, і це видно з записів."""
        небраска = self.запис(НЕБРАСКА)["gates"][
            "sown_seed_support_seeds_per_ha"]
        айова = self.запис(АЙОВА)["gates"]["sown_seed_support_seeds_per_ha"]
        угорщина = self.запис(УГОРЩИНА)["gates"]["stand_support_plants_per_ha"]
        self.assertEqual(небраска, [20000, 57000])
        self.assertEqual(айова, [61750, 111150])
        self.assertEqual(угорщина, [50000, 90000])
        # Небраска і Айова не перетинаються взагалі: між 57 і 61.75 тис.
        # не дослджено нічого, і інтерполяція між ними заборонена.
        self.assertLess(небраска[1], айова[0])

    def test_реєстр_проходить_свою_схему(self):
        self.assertEqual(Н.перевірити(), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
