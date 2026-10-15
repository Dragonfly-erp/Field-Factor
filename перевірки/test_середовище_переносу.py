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
        self.assertEqual(с["measured_axis_count"], 3)
        self.assertEqual(len(с["modelled_axes"]), 6)
        for name in с["modelled_axes"]:
            self.assertEqual(с['axes'][name]['source_kind'], 'GRIDDED_REANALYSIS')
            self.assertFalse(с['axes'][name]['is_field_observation'])

    def test_реаналіз_зберігає_справжній_нуль_і_відсутність(self):
        с = СР.описати(Дані(погода={'днів_Tmax_вище_30': 0}), ЦІЛЬ)
        heat = с['axes']['days_tmax_above_30']
        self.assertEqual(heat['value'], 0)
        self.assertEqual(heat['measurement'], СР.МОДЕЛЬ)
        self.assertIsNone(с['axes']['growing_season_precipitation']['value'])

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

    def test_контекстний_запис_не_відкриває_числа(self):
        """Розширення бібліотеки контекстом не відкриває нових чисел.

        Перша редакція цієї перевірки стверджувала «виконуваний рівно
        один». Це був ПРОКСІ до намір, а не сам намір, і він зламався
        тоді, коли в бібліотеку законно увійшла справжня таблиця плечей
        із опублікованим LSD. Намір був інший: запис, який не має
        плечей, не стає виконуваним від самої своєї присутності.
        """
        виконувані = [з["evidence_id"] for з in Н.реєстр()["records"]
                      if з.get("role") == Н.ВИКОНУВАНИЙ]
        self.assertNotIn(АЙОВА, виконувані)
        self.assertNotIn(НЕБРАСКА, виконувані)
        self.assertNotIn("ev.maize.density.significance_ceiling."
                         "hungary_meadow.2005", виконувані)

    def test_кожен_виконуваний_має_плечі_опору_і_невизначеність(self):
        """Виконуваність вимагає форми, а не лише ролі."""
        for з in Н.реєстр()["records"]:
            if з.get("role") != Н.ВИКОНУВАНИЙ:
                continue
            ід = з["evidence_id"]
            е = з["effect"]
            self.assertEqual(е["kind"], Н.ТАБЛИЦЯ_ПЛЕЧЕЙ, ід)
            поверхні = (е.get("arms_by_row_spacing_cm")
                        or е.get("arms"))
            self.assertTrue(поверхні, ід)
            self.assertTrue(е["tested_support"], ід)
            self.assertTrue(е["source_unit_of_the_rate"], ід)
            self.assertTrue(з["uncertainty"]["type"], ід)
            self.assertFalse(з["mapping"][
                "interpolation_between_tested_steps_permitted"], ід)
            self.assertFalse(з["mapping"][
                "sown_seeds_equal_established_stand"], ід)

    def test_поливний_запис_НЕ_дотягується_до_дощового_поля(self):
        """Головна межа нового виконуваного запису.

        Це найспокусливіша таблиця в бібліотеці: три рівні густоти
        70/80/90 тис. саме в тій смузі, яку господарство сіє, з
        опублікованим LSD 0.03 т/га і розрішеним внутрішнім оптимумом.
        І вона ПОЛИВНА — 5-8 поливів нормою 2000-4000 м3/га. Для поля,
        чий режим води не записано, ворота мусять її відмовити.
        """
        з = self.запис("ev.maize.density.arms.irrigated_dark_chestnut."
                       "kherson.2020")
        self.assertEqual(з["role"], Н.ВИКОНУВАНИЙ)
        self.assertEqual(з["gates"]["water_regime"], [Н.ПОЛИВ])
        self.assertIn(Н.РЕЖИМ_НЕ_ЗАПИСАНИЙ, з["gates"]["water_regime_excluded"])
        self.assertIn(Н.БЕЗ_ПОЛИВУ, з["gates"]["water_regime_excluded"])
        # І ворота справді відмовляють, а не лише оголошують це.
        контекст = {"crop": "Кукурудза на зерно", "crop_group": "maize",
                    "water_regime": Н.РЕЖИМ_НЕ_ЗАПИСАНИЙ,
                    "seeding_rate_value": 78.0,
                    "seeding_rate_unit_class": Н.ТИС_НАСІНИН_ГА,
                    "local_practice_rank": None}
        вик, _, відх = Н.підібрати(Н.ГУСТОТА, контекст)
        self.assertNotIn(з["evidence_id"],
                         [в["evidence_id"] for в in вик])
        причина = next(в for в in відх
                       if в["evidence_id"] == з["evidence_id"])
        self.assertIn("REGIME", причина["reason"])

    def test_поливний_запис_несе_розрішений_внутрішній_оптимум(self):
        з = self.запис("ev.maize.density.arms.irrigated_dark_chestnut."
                       "kherson.2020")
        е = з["effect"]
        self.assertEqual(е["interior_optimum_plants_per_ha"], 80000)
        self.assertTrue(е["interior_optimum_is_statistically_resolved"])
        плечі = е["arms"]["across_hybrids_and_sowing_dates"]["arms"]
        self.assertEqual(len(плечі), 3)
        # Відповідь НЕ монотонна: 70->80 плюс, 80->90 мінус.
        напрями = {(п["from_plants_per_ha"], п["to_plants_per_ha"]):
                   п["direction"] for п in плечі}
        self.assertEqual(напрями[(70000, 80000)], "POSITIVE")
        self.assertEqual(напрями[(80000, 90000)], "NEGATIVE")
        self.assertTrue(all(п["significant_at_lsd5"] for п in плечі))
        # Величина названа чесно: увесь ефект менший за два відсотки.
        self.assertIn("under", е["honest_magnitude_note"])

    def test_взаємодія_гібрид_густота_задокументована_але_не_виконувана(self):
        е = self.запис("ev.maize.density.arms.irrigated_dark_chestnut."
                       "kherson.2020")["effect"]
        в = е["documented_genotype_by_density_interaction"]
        self.assertEqual(sorted(в["direction_by_hybrid"].values()),
                         ["NEGATIVE_WITH_DENSITY", "POSITIVE_WITH_DENSITY",
                          "POSITIVE_WITH_DENSITY"])
        self.assertIn("parked", в["why_not_an_executable_surface"])
        # Вона НЕ є поверхнею плечей, тобто з неї не рахується.
        self.assertNotIn("documented_genotype_by_density_interaction",
                         е["arms"])

    def test_DOI_знайдено_а_не_оголошено_відсутнім(self):
        """Спершу я записав «DOI не зареєстровано». Це було неправдою."""
        з = self.запис("ev.maize.density.arms.irrigated_dark_chestnut."
                       "kherson.2020")
        self.assertEqual(з["source"]["doi"],
                         "10.32636/01308521.2020-(67)-2-2")
        self.assertNotIn("no_doi_is_registered_for_this_article", з["source"])
        self.assertIn("ISSN 0130-8521", з["verified"]["doi_resolved_via"])
        self.assertIn("29-43", з["verified"]["doi_resolved_via"])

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

    def test_стеля_значимості_угорщина_2005_стоїть_у_смузі_господарства(self):
        """Найцінніший рядок цього запису для цього господарства.

        Стеля значимості 75 тис. рослин/га падає ВСЕРЕДИНУ смуги, яку це
        господарство справді сіє (74-81 тис. посіяних). Це робить запис
        дотичним, не роблячи його виконуваним.
        """
        з = self.запис("ev.maize.density.significance_ceiling."
                       "hungary_meadow.2005")
        е = з["effect"]
        self.assertEqual(е["significance_ceiling_plants_per_ha"], 75000)
        self.assertEqual(е["tested_stand_levels_plants_per_ha"],
                         [45000, 60000, 75000, 90000])
        self.assertEqual(з["gates"]["stand_support_plants_per_ha"],
                         [45000, 90000])
        self.assertEqual(з["role"], Н.ЛИШЕ_КОНТЕКСТ)
        self.assertEqual(з["transfer"]["state"], "NO_FIELD_TRANSFER")

    def test_угорщина_2005_не_дає_числа_бо_урожаї_лише_в_графіках(self):
        з = self.запис("ev.maize.density.significance_ceiling."
                       "hungary_meadow.2005")
        self.assertTrue(з["verified"]["full_text_read"])
        self.assertIn("FIGURES", з["verified"]["what_is_absent"])
        self.assertIn("no LSD", з["verified"]["what_is_absent"])
        self.assertIn("bar chart", з["effect"]["why_no_field_number"])
        # Вага публікації названа прямо: це не повна стаття.
        self.assertIn("workshop paper", з["verified"]["publication_weight"])
        self.assertIsNone(з["uncertainty"]["central"])
        self.assertFalse(з["mapping"][
            "linear_scaling_to_an_arbitrary_density_change_permitted"])

    def test_два_сайт_роки_дають_ДВА_напрями_а_не_один(self):
        """Протилежне водозабезпечення — протилежні твердження."""
        е = self.запис("ev.maize.density.significance_ceiling."
                       "hungary_meadow.2005")["effect"]
        self.assertEqual(е["dry_year_direction"],
                         "HIGHEST_YIELD_AT_THE_HIGHEST_DENSITY")
        self.assertIn("75 000", е["significance_ceiling_statement"])
        self.assertIn("90 000", е["dry_year_statement"])
        # Маса 1000 зерен падала з густотою в ОБИДВА роки — окремий факт.
        self.assertIn("ALL hybrids",
                      е["yield_component_directions"]["thousand_kernel_weight"])

    def test_джерела_не_згодні_між_собою_і_це_зафіксовано(self):
        """Небраска каже «менше», Угорщина-2005 — «більше». Обидві стоять.

        Усереднити їх означало б вигадати третє твердження, якого не
        робить ніхто. Незгода тут — результат, а не дефект бібліотеки.
        """
        небраска = self.запис(НЕБРАСКА)["effect"]
        угорщина = self.запис("ev.maize.density.significance_ceiling."
                              "hungary_meadow.2005")["effect"]
        self.assertEqual(небраска["direction_above_20k"],
                         "NEGATIVE_IN_THREE_OF_SIX_ENVIRONMENTS")
        self.assertEqual(угорщина["dry_year_direction"],
                         "HIGHEST_YIELD_AT_THE_HIGHEST_DENSITY")
        # Обидва лишаються контекстними: незгода не підвищує жодного.
        self.assertEqual(self.запис(НЕБРАСКА)["role"], Н.ЛИШЕ_КОНТЕКСТ)
        self.assertEqual(
            self.запис("ev.maize.density.significance_ceiling."
                       "hungary_meadow.2005")["role"], Н.ЛИШЕ_КОНТЕКСТ)
        # І опори в них РІЗНІ, тому вони навіть не про те саме.
        self.assertEqual(self.запис(НЕБРАСКА)["gates"][
            "sown_seed_support_seeds_per_ha"], [20000, 57000])
        self.assertEqual(self.запис("ev.maize.density.significance_ceiling."
                                    "hungary_meadow.2005")["gates"][
            "stand_support_plants_per_ha"], [45000, 90000])

    def test_коефіцієнти_licht_оголошені_непридатними(self):
        """Маршрут закрито ДОКАЗОМ, і доказ лежить у записі."""
        к = self.запис(АЙОВА)["effect"]["site_year_regression_coefficients"]
        self.assertTrue(к["coefficients_are_not_usable_as_marginal_rate_effects"])
        пр = к["worked_check"]
        self.assertEqual(пр["sign_contradiction_at"], "Ames 2012")
        # Знакове протиріччя справді є: кореляція +, а відгук найбільш −.
        self.assertGreater(пр["published_rate_yield_correlation"]["Ames 2012"], 0)
        self.assertEqual(min(пр["implied_delta_mg_ha_as_printed"].values()),
                         пр["implied_delta_mg_ha_as_printed"]["Ogden 2012"])
        # Величина суперечить середньому урожаю майданчиків.
        self.assertLess(пр["implied_delta_mg_ha_as_printed"]["Ogden 2012"],
                        -0.5 * пр["site_mean_yield_mg_ha"][0])
        self.assertIn("no rate response may be computed", к["consequence"])

    def test_реєстр_проходить_свою_схему(self):
        self.assertEqual(Н.перевірити(), [])




# ── РИЗИК МАЙБУТНЬОГО СЕЗОНУ · 1991-2020 ─────────────────────────────────

def ряд(точка="WX-1", роки=range(1991, 2021), квітень=30.0, крок=5.0):
    """Штучний ряд: кожен наступний рік на `крок` мм вологіший."""
    вихід = {точка: {}}
    for і, рік in enumerate(роки):
        вихід[точка][рік] = {м: (квітень + і * крок if 4 <= м <= 9 else 10.0)
                             for м in range(1, 13)}
    return вихід


ПОГОДА_ВЕСНА = {"дата_посіву": "2025-04-20", "дата_збирання": "2025-09-30",
                "опади_сума_мм": 500.0, "метеоточка_id": "WX-1"}
ПОГОДА_ОЗИМА = {"дата_посіву": "2024-10-10", "дата_збирання": "2025-08-05",
                "опади_сума_мм": 400.0, "метеоточка_id": "WX-1"}


class РизикОпадів(unittest.TestCase):

    def test_вікно_береться_із_записаних_дат(self):
        р = СР.ризик_опадів(ряд(), "WX-1", ПОГОДА_ВЕСНА)
        self.assertEqual(р["state"], "PAST_SEASON_FREQUENCY")
        self.assertEqual([м for _, м in map(tuple, р["window_months"])],
                         [4, 5, 6, 7, 8, 9])
        self.assertFalse(р["window_crosses_the_calendar_year"])
        self.assertEqual(р["complete_years"], 30)

    def test_озиме_вікно_переходить_межу_року_і_рік_випадає(self):
        """Для 1991 потрібен жовтень 1990, якого в ряді немає."""
        р = СР.ризик_опадів(ряд(), "WX-1", ПОГОДА_ОЗИМА)
        self.assertTrue(р["window_crosses_the_calendar_year"])
        self.assertEqual(р["complete_years"], 29)
        self.assertEqual(р["years_dropped_for_incomplete_months"], [1991])
        self.assertIn((-1, 10), [tuple(м) for м in р["window_months"]])

    def test_квантилі_рахуються_з_ряду_а_не_з_константи(self):
        """Шість місяців по 30 мм у найсухіший рік — це 180 мм."""
        р = СР.ризик_опадів(ряд(), "WX-1", ПОГОДА_ВЕСНА)
        о = р["precipitation_mm"]
        self.assertAlmostEqual(о["min"], 180.0, places=4)
        self.assertAlmostEqual(о["max"], 180.0 + 29 * 6 * 5.0, places=4)
        self.assertLess(о["q10"], о["median"])
        self.assertLess(о["median"], о["q90"])

    def test_частка_сухіших_це_лічильник_а_не_прогноз(self):
        р = СР.ризик_опадів(ряд(), "WX-1", ПОГОДА_ВЕСНА)
        self.assertEqual(р["measured_season_precipitation_mm"], 500.0)
        # 180, 210, … крок 30: сухіших за 500 рівно 11 (180..480).
        self.assertEqual(р["past_seasons_drier_than_the_measured_one"], 11)
        self.assertAlmostEqual(р["share_of_past_seasons_drier"],
                               round(11 / 30, 4), places=4)
        self.assertTrue(р["is_a_frequency_of_past_seasons_not_a_forecast"])
        self.assertTrue(р["no_future_season_hindsight_is_used"])

    def test_різниця_основ_оголошена(self):
        """Цілі місяці проти точного добового вікна — це різні відрізки."""
        р = СР.ризик_опадів(ряд(), "WX-1", ПОГОДА_ВЕСНА)
        self.assertEqual(р["basis"], "WHOLE_CALENDAR_MONTHS")
        self.assertEqual(р["measured_season_basis"],
                         "EXACT_DAY_WINDOW_BETWEEN_SOWING_AND_HARVEST")
        self.assertTrue(р["bases_differ_so_the_position_is_approximate"])

    def test_нічого_не_множиться_на_урожай(self):
        """Блок ризику несе ВОДУ й РОКИ, і більше нічого числового.

        Перша версія цієї перевірки шукала слово «ratio» у тексті блоку
        і падала на назві того самого прапорця, який і стверджує, що
        відношення тут немає. Тепер перевіряється контракт, а не текст:
        кожне число в блоці мусить належати оголошеному переліку
        водних і лічильних ключів.
        """
        р = СР.ризик_опадів(ряд(), "WX-1", ПОГОДА_ВЕСНА)
        self.assertTrue(р["nothing_here_scales_a_yield_or_a_ratio"])
        числові = {"complete_years", "measured_season_precipitation_mm",
                   "past_seasons_drier_than_the_measured_one",
                   "share_of_past_seasons_drier"}
        for ключ, значення in р.items():
            if isinstance(значення, bool) or значення is None:
                continue
            if isinstance(значення, (int, float)):
                self.assertIn(ключ, числові,
                              "число під неоголошеним ключем: %s" % ключ)
        # Квантилі — рівно вода, в міліметрах.
        self.assertEqual(sorted(р["precipitation_mm"]),
                         ["max", "median", "min", "q10", "q25", "q75", "q90"])
        for ключ in р:
            self.assertFalse(ключ.endswith("_t_ha"), ключ)
            self.assertFalse(ключ.endswith("_uah_per_ha"), ключ)

    def test_без_записаних_дат_числа_немає(self):
        р = СР.ризик_опадів(ряд(), "WX-1", {"опади_сума_мм": 500.0})
        self.assertEqual(р["state"], СР.ВІКНО_НЕ_ЗАПИСАНЕ)
        self.assertNotIn("precipitation_mm", р)
        self.assertTrue(р["why"])

    def test_без_ряду_на_цій_точці_числа_немає(self):
        р = СР.ризик_опадів(ряд(точка="ІНША"), "WX-1", ПОГОДА_ВЕСНА)
        self.assertEqual(р["state"], СР.РЯДУ_НЕМА)
        self.assertNotIn("precipitation_mm", р)

    def test_надто_тонкий_ряд_не_оголошується_розподілом(self):
        """Девʼять років — це ще не розподіл, і так і сказано."""
        р = СР.ризик_опадів(ряд(роки=range(2012, 2021)), "WX-1",
                            ПОГОДА_ВЕСНА)
        self.assertEqual(р["state"], СР.РЯДУ_НЕМА)
        self.assertEqual(р["complete_years"], 9)
        self.assertIn("too thin", р["why"])

    def test_дірка_в_місяці_викидає_рік_а_не_занижує_суму(self):
        р_ = ряд()
        del р_["WX-1"][2005][7]
        р = СР.ризик_опадів(р_, "WX-1", ПОГОДА_ВЕСНА)
        self.assertEqual(р["complete_years"], 29)
        self.assertEqual(р["years_dropped_for_incomplete_months"], [2005])

    def test_незміряний_сезон_не_дає_нульової_частки(self):
        р = СР.ризик_опадів(ряд(), "WX-1", dict(ПОГОДА_ВЕСНА,
                                                опади_сума_мм=None))
        self.assertIsNone(р["measured_season_precipitation_mm"])
        self.assertIsNone(р["past_seasons_drier_than_the_measured_one"])
        self.assertIsNone(р["share_of_past_seasons_drier"])
        # Розподіл при цьому лишається: він про поле, не про цей сезон.
        self.assertEqual(р["complete_years"], 30)




# ── ВІДПЕЧАТОК ЗНІМКА ДАНИХ · ЩО В НЬОМУ Є І ЧОГО НЕ МАЄ БУТИ ────────────

class ВідпечатокЗнімка(unittest.TestCase):
    """Нова роль у `ДЖЕРЕЛА` зсуває відпечаток УСЬОГО набору даних.

    Саме це тут і сталось. 30-річний ряд спершу додали як ще одну роль у
    `джерела.ДЖЕРЕЛА`. Відпечаток знімка рахується по РОЛЯХ, тому поява
    нової — навіть read-only й потрібної лише для ризику майбутнього —
    зсунула відпечаток із `еталон-71a5895b…` на `еталон-f2dae7da…`, і
    нижче за течією орієнтовна гривня зникла з 382 поле-сезонів.

    Перелік ролей закріплено НАВМИСНО: наступне додавання входу має
    впасти тут і змусити автора вирішити, чи цей вхід справді живить
    еталон, а не з'ясовувати це по зниклій гривні на справжніх даних.
    """

    РОЛІ_ЕТАЛОНА = {
        "field_registry", "yield_history", "soil_field", "soil_zones",
        "operations", "weather_season", "geometry_index",
    }

    def test_перелік_ролей_відпечатка_закріплений(self):
        from app.core.еталон import джерела as ДЖ
        self.assertEqual(set(ДЖ.ДЖЕРЕЛА), self.РОЛІ_ЕТАЛОНА,
                         "склад ролей змінився: новий вхід зсуває відпечаток "
                         "знімка даних і може зняти авторитет прийнятого "
                         "еталона — це рішення, а не дрібниця")

    def test_ряд_30_НЕ_серед_ролей_відпечатка(self):
        from app.core.еталон import джерела as ДЖ
        self.assertNotIn(ДЖ.РЯД_30_РОЛЬ, ДЖ.ДЖЕРЕЛА)
        self.assertNotIn("weather_thirty_year", ДЖ.ДЖЕРЕЛА)

    def test_ряд_30_несе_власний_провенанс_із_прямою_відмовою(self):
        from app.core.еталон import джерела as ДЖ
        _, п = ДЖ._прочитати_ряд_30("/не/існує", "НЕМА")
        self.assertEqual(п["state"], "ABSENT")
        self.assertIsNone(п["sha256"])
        self.assertFalse(п["is_an_input_to_the_yield_reference"])
        self.assertFalse(п["is_in_the_data_snapshot_fingerprint"])
        self.assertIn("does not touch", п["why_not"])
        self.assertEqual(п["used_for"],
                         "forward-season precipitation risk only")

    def test_відсутній_ряд_не_вигадує_розподілу(self):
        """Немає файлу — немає квантилів, а не нульові опади."""
        from app.core.еталон import джерела as ДЖ
        ряд_, _ = ДЖ._прочитати_ряд_30("/не/існує", "НЕМА")
        self.assertEqual(ряд_, {})
        р = СР.ризик_опадів(ряд_, "WX-1", ПОГОДА_ВЕСНА)
        self.assertEqual(р["state"], СР.РЯДУ_НЕМА)
        self.assertNotIn("precipitation_mm", р)




# ── ЕКСПЕРТНА СМУГА ГОСПОДАРСТВА · ПОВЕДІНКОВІ УМОВИ ────────────────────

class ДаніГ:
    def __init__(self, ознаки):
        self._ознаки = ознаки
        self.ґрунт_модельований = {}

    def ознаки(self, поле):
        return self._ознаки

    def погода(self, *а):
        return {}


ЦІЛЬ_К = {"field": "F1", "crop": "Кукурудза на зерно", "season": 2025}


АВТОРИЗОВАНЕ = "АгроІнвест"


def смуга(єко=None, орг=None, текстура=None, норма=None, режим=None,
          культура="Кукурудза на зерно",
          клас=None, farm=АВТОРИЗОВАНЕ):
    ознаки = {}
    if єко is not None:
        ознаки["ЄКО"] = єко
    if орг is not None:
        ознаки["орг_речовина"] = орг
    if текстура is not None:
        ознаки["USDA_texture"] = текстура
    с = СР.описати(ДаніГ(ознаки), dict(ЦІЛЬ_К, crop=культура), режим=режим)
    return СР.експертна_смуга(культура, с, норма,
                              клас or СР.ТИС_НАСІНИН_ГА, farm=farm)


class ЕкспертнаСмуга(unittest.TestCase):
    """ПОВЕДІНКОВІ перевірки умов, а не закріплення числа Власника.

    Жоден тест тут не стверджує, що названа агрономом норма є
    правильною відповіддю. Перевіряється поведінка: яка умова
    застосовна, чому інша ні, і що з цього шару НІКОЛИ не постає ні
    тонн, ні гривень.
    """

    def test_це_окрема_категорія_провенансу_а_не_наука(self):
        с = смуга(єко=7.0, орг=2.0, текстура="SANDY LOAM", норма=50.0)
        self.assertEqual(с["provenance_category"], СР.ЕКСПЕРТНА_ГІПОТЕЗА)
        self.assertEqual(с["evidence_strength"], "LOW")
        self.assertFalse(с["is_a_published_experiment"])
        self.assertTrue(с["no_doi_is_claimed"])
        self.assertFalse(с["is_a_universal_optimum"])
        self.assertFalse(с["is_a_slope_per_cec_unit"])
        self.assertTrue(с["is_a_test_hypothesis_not_a_universal_constant"])

    def test_жодного_числа_відгуку_й_жодної_гривні(self):
        """Головна межа шару: він порівнює, а не рахує ефект.

        Перевіряється КОНТРАКТ, а не текст ключів: кожне число, що
        виходить із цього шару, мусить бути або насінням, або ємністю
        вбирання, або лічильником. Тонн, гривень і відсотків відгуку
        тут не буває.
        """
        с = смуга(єко=7.0, орг=2.0, текстура="SANDY LOAM", норма=78.0)
        self.assertTrue(с["produces_no_yield_response"])
        self.assertTrue(с["produces_no_money"])
        self.assertTrue(с["identifies_no_historical_loss"])
        self.assertTrue(с["assigns_no_percent_response"])
        дозволені_числа = {
            "sown_seeds_per_ha", "extreme_low_resource_edge_seeds_per_ha",
            "stated_cec_about", "cec_distance_from_the_stated_condition",
            "local_upper_working_rate_seeds_per_ha",
        }
        def перевір(вузол, шлях=""):
            if isinstance(вузол, dict):
                for к, в in вузол.items():
                    перевір(в, к)
            elif isinstance(вузол, list):
                for в in вузол:
                    перевір(в, шлях)
            elif isinstance(вузол, (int, float)) and not isinstance(
                    вузол, bool):
                self.assertTrue(
                    шлях in дозволені_числа
                    or шлях.endswith("_seeds_per_ha")
                    or шлях.startswith("cation_exchange_capacity"),
                    "число під неоголошеним ключем: %s" % шлях)
        перевір(с)

    def test_носій_не_може_потрапити_в_наукову_бібліотеку(self):
        г = СР.гіпотези()
        self.assertFalse(г["may_be_promoted_to_the_scientific_library"])
        self.assertFalse(г["may_produce_a_money_number"])
        self.assertFalse(г["may_produce_a_yield_response"])
        self.assertFalse(г["is_a_compulsory_seeder_setpoint"])
        # ЖОДЕН ЗАПИС не заявляє власного джерела з DOI.
        #
        # Перша версія цієї перевірки шукала рядок «doi» у всьому файлі
        # і падала на ПРАВИЛЬНІЙ цитаті: Licht 2017 згадано з DOI саме
        # як підставу, чому градієнта між умовами не буває. Заборонено
        # не згадувати DOI, а ПРИПИСУВАТИ його власній гіпотезі.
        for з in г["records"]:
            self.assertNotIn("source", з, з["hypothesis_id"])
            self.assertNotIn("doi", з, з["hypothesis_id"])
            self.assertFalse(з.get("is_a_published_experiment", False))

    def test_поливна_умова_вимагає_ЗАПИСАНОГО_поливу(self):
        """Висока ЄКО сама НЕ несе поливну густоту на дощове поле."""
        с = смуга(єко=20.0, орг=4.0, текстура="LOAM", норма=90.0)
        відхилені = {в["condition_id"] for в in с["conditions_rejected"]}
        self.assertIn("irrigated_high_input", відхилені)
        причина = next(в["why_not"] for в in с["conditions_rejected"]
                       if в["condition_id"] == "irrigated_high_input")
        self.assertTrue(any("WATER_REGIME_NOT_RECORDED" in п or "RECORDED" in п
                            for п in причина))

    def test_записаний_полив_відкриває_поливну_умову(self):
        с = смуга(єко=20.0, орг=4.0, текстура="LOAM", норма=90.0,
                  режим=Н.ПОЛИВ)
        self.assertIn("irrigated_high_input", с["conditions_matched"])

    def test_незаписаний_режим_дає_УМОВНИЙ_збіг_дощової_умови(self):
        с = смуга(єко=7.0, орг=2.0, текстура="SANDY LOAM", норма=50.0)
        self.assertTrue(с["any_match_is_conditional"])
        смуги = {б["condition_id"]: б for б in с["working_bands"]}
        self.assertEqual(sorted(смуги), ["rainfed_weak_exchange_capacity"])
        б = смуги["rainfed_weak_exchange_capacity"]
        self.assertTrue(б["match_is_conditional"])
        self.assertTrue(any("NOT RECORDED" in п
                            for п in б["conditional_because"]))

    def test_крайній_край_40_тисяч_не_стертий_смугою_45_90(self):
        с = смуга(єко=7.0, орг=2.0, текстура="SANDY LOAM", норма=40.0)
        self.assertEqual(с["extreme_low_resource_edge_seeds_per_ha"], 40000)
        self.assertTrue(с["at_or_below_the_extreme_low_edge"])
        self.assertFalse(с["inside_the_illustrative_sweep"])
        self.assertTrue(с["the_edge_is_not_erased_by_the_sweep"])

    def test_широкий_огляд_45_90_визначає_лише_належність(self):
        всередині = смуга(єко=7.0, орг=2.0, текстура="SANDY LOAM", норма=60.0)
        вище = смуга(єко=7.0, орг=2.0, текстура="SANDY LOAM", норма=95.0)
        self.assertTrue(всередині["inside_the_illustrative_sweep"])
        self.assertFalse(всередині["above_the_illustrative_sweep"])
        self.assertTrue(вище["above_the_illustrative_sweep"])
        self.assertFalse(вище["inside_the_illustrative_sweep"])

    def test_роздільність_2_3_тисячі_це_показ_а_не_схил(self):
        с = смуга(єко=7.0, орг=2.0, текстура="SANDY LOAM", норма=50.0)
        self.assertEqual(с["grid_resolution_seeds_per_ha"], [2000, 3000])
        self.assertEqual(с["grid_resolution_is"], "DISPLAY_DISCRETIZATION")
        # Перелік того, чим роздільність НЕ є, оголошений і непорожній;
        # три заперечення названі, а не вгадуються з тексту.
        відмови = с["grid_resolution_is_not"]
        self.assertEqual(len(відмови), 3)
        self.assertTrue(any("coefficient" in в for в in відмови))
        self.assertTrue(any("interpolation" in в for в in відмови))
        self.assertFalse(с["is_a_slope_per_cec_unit"])
        self.assertFalse(с["is_a_universal_optimum"])

    def test_точка_без_допуску_це_ПОГЛЯД_а_не_збіг(self):
        """Виправлення: раніше «близько 15» збігалося з будь-чим.

        Я показував відстань — це було чесно. Але САМ ЯРЛИК «збіг»
        стверджував застосовність, якої ніщо не підтверджує: поле з ЄКО
        80 потрапляло у `conditions_matched` і несло твердження
        «записане вище робочої норми». Тепер точка без оголошеного
        допуску живе в окремому кошику й не стверджує нічого.
        """
        с = смуга(єко=7.0, орг=2.0, текстура="SANDY LOAM", норма=50.0)
        self.assertNotIn("rainfed_better_exchange_capacity",
                         с["conditions_matched"])
        близькі = {б["condition_id"]: б
                   for б in с["proximity_only_not_matched"]}
        далека = близькі["rainfed_better_exchange_capacity"]
        self.assertEqual(далека["stated_cec_about"], 15.0)
        self.assertAlmostEqual(
            далека["cec_distance_from_the_stated_condition"], 8.0, places=4)
        self.assertTrue(далека["this_is_a_proximity_view_not_a_match"])
        self.assertIn("never as a match", далека["why"])
        self.assertTrue(
            с["a_point_without_an_authorized_tolerance_is_not_a_match"])
        self.assertTrue(с["no_similarity_threshold_was_invented"])

    def test_далеке_ЄКО_не_стає_збігом_точки(self):
        """ЄКО 80 проти «близько 15» — 65 одиниць, і це не збіг."""
        с = смуга(єко=80.0, орг=3.2, текстура="LOAM", норма=65.0)
        self.assertEqual(с["conditions_matched"], [])
        self.assertEqual(с["state"], СР.УМОВИ_НЕ_ЗІЙШЛИСЬ)
        близькі = {б["condition_id"]: б
                   for б in с["proximity_only_not_matched"]}
        self.assertAlmostEqual(
            близькі["rainfed_better_exchange_capacity"][
                "cec_distance_from_the_stated_condition"], 65.0, places=4)
        # І жодної смуги з цього не постає.
        self.assertNotIn("working_bands", с)

    def test_інтерполяція_між_умовами_заборонена(self):
        """ЄКО 11 між названими 7 і 15 — і лінії через них не проводиться.

        Жодна умова тут не збігається: 7 відкидає «або менше», а 15 —
        точка без допуску. Саме тому інтерполяція й була б спокусою, і
        саме тому вона прямо заборонена.
        """
        с = смуга(єко=11.0, орг=3.0, текстура="LOAM", норма=57.0)
        self.assertFalse(
            с["linear_interpolation_between_conditions_permitted"])
        self.assertIn("manufacture a gradient", с["why_no_interpolation"])
        self.assertEqual(с["conditions_matched"], [])
        self.assertEqual(с["state"], СР.УМОВИ_НЕ_ЗІЙШЛИСЬ)

    def test_застосовні_умови_не_зводяться_в_одну(self):
        с = смуга(єко=7.0, орг=2.0, текстура="SANDY LOAM", норма=50.0)
        self.assertTrue(с["working_bands"])
        self.assertTrue(с["matched_conditions_are_not_averaged"])
        self.assertIn("invent a figure nobody stated", с["why_not_averaged"])

    def test_без_лабораторної_ЄКО_умова_не_зараховується(self):
        с = смуга(орг=3.0, текстура="SANDY LOAM", норма=50.0)
        self.assertEqual(с["conditions_matched"], [])
        причини = [п for в in с["conditions_rejected"] for п in в["why_not"]]
        self.assertTrue(any("exchange capacity" in п for п in причини))

    def test_кілограми_на_цю_шкалу_не_зводяться(self):
        с = смуга(єко=7.0, орг=2.0, текстура="SANDY LOAM", норма=194.0,
                  клас=Н.КГ_ГА)
        self.assertEqual(с["state"], СР.НОРМА_НЕ_НА_ШКАЛІ)
        self.assertNotIn("working_bands", с)
        self.assertIn("no unit conversion to seeds is permitted", с["why"])

    def test_гіпотеза_НЕ_їде_до_іншого_господарства(self):
        """Негативна регресія на два господарства.

        Той самий ґрунт, та сама культура, та сама норма — і лише
        прямо авторизоване господарство отримує названу смугу. Раніше
        `farm_scope: THIS_FARM_ONLY` стояв у відповіді ЯРЛИКОМ, а смуга
        віддавалась усе одно: запис обирався лише за культурою.
        """
        своє = смуга(єко=7.0, орг=2.0, текстура="SANDY LOAM", норма=50.0,
                     farm=АВТОРИЗОВАНЕ)
        чуже = смуга(єко=7.0, орг=2.0, текстура="SANDY LOAM", норма=50.0,
                     farm="ІНШЕ-ГОСПОДАРСТВО")
        self.assertTrue(своє["working_bands"])
        self.assertEqual(чуже["state"], СР.БЕЗ_АВТОРИЗАЦІЇ)
        self.assertNotIn("working_bands", чуже)
        self.assertEqual(чуже["requested_farm"], "ІНШЕ-ГОСПОДАРСТВО")
        self.assertTrue(чуже["scope_is_enforced_not_merely_labelled"])
        self.assertTrue(чуже["no_global_fallback_band_exists"])
        self.assertIn("does not travel", чуже["why"])
        # І жодного числа смуги в чужій відповіді немає взагалі.
        self.assertNotIn("local_upper_working_rate_seeds_per_ha", str(чуже))

    def test_неназване_господарство_теж_не_отримує_смуги(self):
        с = смуга(єко=7.0, орг=2.0, текстура="SANDY LOAM", норма=50.0,
                  farm=None)
        self.assertEqual(с["state"], СР.БЕЗ_АВТОРИЗАЦІЇ)
        self.assertIsNone(с["requested_farm"])
        self.assertNotIn("working_bands", с)

    def test_відмова_за_правом_НЕ_зветься_відсутністю_гіпотези(self):
        """Дві різні причини не зливаються в одну.

        «Гіпотези для цієї культури немає» і «гіпотеза є, але вона
        чужа» — різні твердження, і друге не має права виглядати як
        перше.
        """
        чуже = смуга(єко=7.0, орг=2.0, текстура="SANDY LOAM", норма=50.0,
                     farm="ІНШЕ-ГОСПОДАРСТВО")
        self.assertEqual(чуже["state"], СР.БЕЗ_АВТОРИЗАЦІЇ)
        self.assertNotEqual(чуже["state"], СР.ГІПОТЕЗИ_НЕМА)
        # А для культури, якої в носії немає, і для чужого господарства
        # відповідь — відмова за правом, бо право перевіряється ПЕРШИМ.
        пшениця = смуга(єко=7.0, орг=2.0, текстура="LOAM", норма=200.0,
                        культура="Пшениця озима", farm=АВТОРИЗОВАНЕ)
        self.assertEqual(пшениця["state"], СР.ГІПОТЕЗИ_НЕМА)

    def test_оголошена_обовязкова_ковариата_перевіряється(self):
        """Органіка оголошена обов'язковою — і її відсутність помічена.

        Дощові умови оголошують органіку окремою обов'язковою
        ковариатою, а перевірки на неї не було зовсім: відсутня органіка
        маскувалась під встановлений збіг середовища.
        """
        без = смуга(єко=7.0, текстура="SANDY LOAM", норма=50.0)
        self.assertTrue(без["any_match_is_conditional"])
        б = {x["condition_id"]: x for x in без["working_bands"]}[
            "rainfed_weak_exchange_capacity"]
        self.assertTrue(б["match_is_conditional"])
        self.assertTrue(any("organic matter" in п
                            for п in б["conditional_because"]))
        self.assertTrue(any("not established" in п
                            for п in б["conditional_because"]))
        # З органікою умова лишається умовною лише через режим води.
        з_орг = смуга(єко=7.0, орг=2.0, текстура="SANDY LOAM", норма=50.0)
        б2 = {x["condition_id"]: x for x in з_орг["working_bands"]}[
            "rainfed_weak_exchange_capacity"]
        self.assertFalse(any("organic matter" in п
                             for п in б2["conditional_because"]))

    def test_носій_оголошує_scope_воротами(self):
        г = СР.гіпотези()
        а = г["authorization"]
        self.assertTrue(а["scope_is_enforced_not_merely_labelled"])
        self.assertTrue(а["default_is_deny"])
        self.assertTrue(а["no_global_fallback_band_exists"])
        for з in г["records"]:
            self.assertTrue(з["requires_explicit_farm_authorization"])
            self.assertFalse(з["applies_to_an_unnamed_or_unknown_farm"])
            self.assertTrue(з["authorized_farm_ids"])

    def test_культура_без_гіпотези_так_і_сказана(self):
        с = смуга(єко=15.0, орг=3.0, текстура="LOAM", норма=200.0,
                  культура="Пшениця озима")
        self.assertEqual(с["state"], СР.ГІПОТЕЗИ_НЕМА)
        self.assertNotIn("working_bands", с)
        self.assertIn("not filled in from a neighbouring crop", с["why"])

    def test_соняшник_не_отримав_кукурудзяної_таблиці(self):
        с = смуга(єко=15.0, орг=3.0, текстура="LOAM", норма=55.0,
                  культура="Соняшник")
        self.assertEqual(с["illustrative_sweep_seeds_per_ha"], [50000, 58000])
        self.assertEqual(с["state"], СР.УМОВИ_НЕ_ЗІЙШЛИСЬ)
        self.assertIsNone(с["grid_resolution_seeds_per_ha"])

    def test_органіка_лишається_окремою_вимогою(self):
        """Поливна умова вимагає ЗМІРЯНОЇ органіки, не лише високої ЄКО."""
        без_органіки = смуга(єко=20.0, текстура="LOAM", норма=90.0,
                             режим=Н.ПОЛИВ)
        причини = [п for в in без_органіки["conditions_rejected"]
                   for п in в["why_not"]]
        self.assertTrue(any("organic" in п for п in причини))
        self.assertTrue(
            без_органіки["cec_and_om_are_one_mechanism_with_two_indicators"])


def json_текст(об):
    import json
    return json.dumps(об, ensure_ascii=False)


if __name__ == "__main__":
    unittest.main(verbosity=2)
