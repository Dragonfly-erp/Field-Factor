# -*- coding: utf-8 -*-
"""Сторожі однієї грошової істини господарства й READ-ONLY comparator.

Кожен тест стереже одну межу DEC-034: зерно не враховується двічі, дев'ять
пелюсток не складаються, сума за роки не стає річною, вузька вибірка не
підміняє широкої популяції, відсутнє число не стає нулем, невідома площа
не робить поле нульовим, два екрани на ОДНОМУ зерні збігаються до копійки,
а comparator не підганяє старе число під нове.
"""
import pathlib
import sys
import unittest

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
if str(КОРІНЬ) not in sys.path:
    sys.path.insert(0, str(КОРІНЬ))

from app.core.напрями import зведення_господарства as ЗГ  # noqa: E402


def _з(поле, культура, сезон, грн, площа=None, **решта):
    запис = {"canonical_field_id": поле, "crop": культура, "season": сезон,
             "uah_per_ha": грн}
    if площа is not None:
        запис["eligible_area_ha"] = площа
    запис.update(решта)
    return запис


class АгрегаціяПоУнікальномуЗерну(unittest.TestCase):

    def test_сума_це_грн_га_помножені_на_придатну_площу(self):
        р = ЗГ.агрегувати([_з("F1", "A", 2024, "1000.00", "50"),
                           _з("F2", "A", 2024, "2000.00", "25")])
        self.assertEqual(р["total_uah"], "100000.00")
        self.assertEqual(р["eligible_area_ha"], "75")
        self.assertEqual(р["area_weighted_uah_per_ha"], "1333.33")

    def test_дубль_зерна_не_враховується_двічі(self):
        р = ЗГ.агрегувати([_з("F1", "A", 2024, "1000.00", "50"),
                           _з("F1", "A", 2024, "1000.00", "50")])
        self.assertEqual(р["field_crop_seasons_accepted"], 1)
        self.assertEqual(р["total_uah"], "50000.00")
        self.assertIn(ЗГ.ДУБЛЬ, р["refusal_reasons"])

    def test_та_сама_культура_іншого_сезону_це_інше_зерно(self):
        р = ЗГ.агрегувати([_з("F1", "A", 2024, "1000.00", "50"),
                           _з("F1", "A", 2025, "1000.00", "50")])
        self.assertEqual(р["field_crop_seasons_accepted"], 2)
        self.assertEqual(р["seasons_included"], [2024, 2025])

    def test_неповне_зерно_відхиляється_із_причиною(self):
        р = ЗГ.агрегувати([_з("F1", "A", None, "1000.00", "50"),
                           _з(None, "A", 2024, "1000.00", "50")])
        self.assertEqual(р["field_crop_seasons_accepted"], 0)
        self.assertEqual(р["refusal_reasons"], [ЗГ.НЕМА_ЗЕРНА])

    def test_округлення_до_копійки(self):
        р = ЗГ.агрегувати([_з("F1", "A", 2024, "1000.005", "1")])
        self.assertEqual(р["total_uah"], "1000.01")


class ДевʼятьПелюстокНеСкладаються(unittest.TestCase):

    def test_запис_напряму_не_приймається(self):
        р = ЗГ.агрегувати([_з("F1", "A", 2024, "500.00", "10",
                              direction_key="water")])
        self.assertEqual(р["field_crop_seasons_accepted"], 0)
        self.assertEqual(р["refusal_reasons"], [ЗГ.ПЕЛЮСТКА])
        self.assertFalse(р["nine_directions_were_summed"])

    def test_специфікація_забороняє_суму_напрямів(self):
        с = ЗГ.специфікація()
        self.assertFalse(с["nine_directions_may_be_summed"])
        self.assertFalse(с["overlapping_prospective_actions_may_be_summed"])

    def test_неісторичний_клас_не_складається(self):
        for клас in (ЗГ.МАЙБУТНЄ, ЗГ.ПРОСТОРОВЕ, ЗГ.LEGACY, ЗГ.МОДЕЛЬНЕ):
            with self.subTest(клас):
                р = ЗГ.агрегувати([_з("F1", "A", 2024, "900.00", "10",
                                      presentation_class=клас)])
                self.assertEqual(р["field_crop_seasons_accepted"], 0)
                self.assertEqual(р["refusal_reasons"], [ЗГ.НЕ_ІСТОРИЧНЕ])

    def test_лише_канонічне_історичне_сумовне(self):
        self.assertEqual(list(ЗГ.СУМОВНІ), [ЗГ.КАНОНІЧНЕ])


class СумаЗаРокиНеРічна(unittest.TestCase):

    ТРИ_РОКИ = (_з("F1", "A", 2023, "1000.00", "10"),
                _з("F1", "A", 2024, "1000.00", "10"),
                _з("F1", "A", 2025, "1000.00", "10"))

    def test_без_періоду_річного_числа_немає(self):
        р = ЗГ.агрегувати(list(self.ТРИ_РОКИ))
        self.assertEqual(р["total_uah"], "30000.00")
        self.assertIsNone(р["annual_representation"])
        self.assertIn("not an annual", р["why_no_annual_representation"])
        self.assertFalse(р["is_an_annual_quantity"])
        self.assertFalse(
            р["multi_year_sum_of_uah_per_ha_is_an_annual_uah_per_ha"])

    def test_період_без_правила_теж_не_дає_річного(self):
        р = ЗГ.агрегувати(list(self.ТРИ_РОКИ), period="2023–2025")
        self.assertIsNone(р["annual_representation"])

    def test_річне_зʼявляється_лише_з_періодом_і_правилом(self):
        р = ЗГ.агрегувати(list(self.ТРИ_РОКИ), period="2023–2025",
                          annualization_rule="total divided by the completed "
                                             "seasons included")
        річне = р["annual_representation"]
        self.assertEqual(річне["completed_seasons_included"], 3)
        self.assertEqual(річне["annual_total_uah"], "10000.00")
        self.assertEqual(річне["period"], "2023–2025")


class ВідсутнєНеНуль(unittest.TestCase):

    def test_без_суми_запис_відхиляється_а_не_обнуляється(self):
        р = ЗГ.агрегувати([_з("F1", "A", 2024, None, "10",
                              why="еталон сезону не придатний до грошей")])
        self.assertEqual(р["field_crop_seasons_accepted"], 0)
        відмова = р["refused"][0]
        self.assertEqual(відмова["reason"], ЗГ.НЕМА_СУМИ)
        self.assertFalse(відмова["counted_as_zero"])
        self.assertIn("еталон сезону", відмова["why"])
        self.assertFalse(р["missing_is_zero"])

    def test_невідома_площа_не_робить_поле_нульовим(self):
        """Грн/га лишається чинним; невідома лише вага поля в сумі."""
        р = ЗГ.агрегувати([_з("F1", "A", 2024, "1000.00", "10"),
                           _з("F2", "A", 2024, "3000.00")])
        self.assertEqual(р["field_crop_seasons_accepted"], 2)
        self.assertEqual(р["field_crop_seasons_without_area"], 1)
        # Сума НЕ вдає, ніби друге поле коштує нуль: воно просто не зважене.
        self.assertEqual(р["total_uah"], "10000.00")
        self.assertFalse(р["coverage"]["area_known_for_every_included_record"])
        self.assertIn("not worth zero", р["coverage"]["why_area_matters"])

    def test_жодної_площі_немає_суми_але_є_записи(self):
        р = ЗГ.агрегувати([_з("F1", "A", 2024, "1000.00")])
        self.assertIsNone(р["total_uah"])
        self.assertIsNone(р["area_weighted_uah_per_ha"])
        self.assertEqual(р["field_crop_seasons_accepted"], 1)

    def test_нульова_або_відʼємна_площа_не_зважує(self):
        for площа in ("0", "-5"):
            with self.subTest(площа):
                р = ЗГ.агрегувати([_з("F1", "A", 2024, "1000.00", площа)])
                self.assertIsNone(р["total_uah"])


class ПокриттяОголошене(unittest.TestCase):

    def test_знаменник_широкої_популяції_не_зникає(self):
        р = ЗГ.агрегувати([_з("F1", "A", 2024, "1000.00", "10")],
                          population_total_fields=133,
                          population_total_area_ha="4200")
        п = р["coverage"]
        self.assertEqual(п["population_total_fields"], 133)
        self.assertEqual(п["population_total_area_ha"], "4200")
        self.assertEqual(п["money_eligible_field_crop_seasons"], 1)
        self.assertFalse(
            р["narrow_eligible_subset_replaces_the_broad_population"])

    def test_знімок_і_ціна_оголошені(self):
        р = ЗГ.агрегувати([
            _з("F1", "A", 2024, "1000.00", "10", data_snapshot="s1",
               price_basis="p1"),
            _з("F2", "A", 2024, "1000.00", "10", data_snapshot="s2",
               price_basis="p1")])
        self.assertEqual(р["data_snapshots"], ["s1", "s2"])
        self.assertFalse(р["one_snapshot"])
        self.assertTrue(р["one_price_basis"])
        self.assertTrue(р["comparable_only_within_one_snapshot_and_price_basis"])

    def test_відмови_полічені(self):
        р = ЗГ.агрегувати([_з("F1", "A", 2024, "1000.00", "10"),
                           _з("F1", "A", 2024, "1000.00", "10"),
                           _з("F2", "A", 2024, None, "10")])
        self.assertEqual(р["coverage"]["records_offered"], 3)
        self.assertEqual(р["coverage"]["records_refused"], 2)


class ІнваріантОдногоЗерна(unittest.TestCase):
    """На ОДНОМУ зерні два екрани читають один канонічний розрахунок."""

    def test_збіг_до_копійки(self):
        з = ЗГ.звірити_зерно("1959.95", "1959.95")
        self.assertTrue(з["holds"])
        self.assertEqual(з["state"], "IDENTICAL")
        self.assertEqual(з["difference_uah"], "0.00")
        self.assertEqual(з["tolerance_uah"], "0.00")

    def test_копійка_розбіжності_це_дефект(self):
        з = ЗГ.звірити_зерно("1959.95", "1959.96")
        self.assertFalse(з["holds"])
        self.assertEqual(з["state"], "MISMATCH")
        self.assertEqual(з["difference_uah"], "-0.01")
        self.assertIn("defect", з["why"])

    def test_відсутнє_з_одного_боку_не_розбіжність(self):
        з = ЗГ.звірити_зерно("1959.95", None)
        self.assertIsNone(з["holds"])
        self.assertEqual(з["state"], "ONE_SIDE_HAS_NO_AMOUNT")
        self.assertIn("not zero", з["why"])

    def test_нечислове_не_вдає_збіг(self):
        self.assertIsNone(ЗГ.звірити_зерно("—", "1959.95")["holds"])


class ComparatorНеПідганяє(unittest.TestCase):

    КАНОН = {"total_uah": "250000.00", "area_weighted_uah_per_ha": "1250.00",
             "eligible_area_ha": "200", "field_crop_seasons_accepted": 14,
             "seasons_included": [2024, 2025], "price_bases": ["p1"],
             "data_snapshots": ["s1"],
             "coverage": {"money_eligible_field_crop_seasons": 14,
                          "population_total_fields": 133}}
    LEGACY = {"label": "Сценарій A · нормальний рік", "fields": 131,
              "area_ha": "4100", "seasons": "модельний нормальний рік",
              "reference_basis": "історична модельна стеля",
              "price_basis": "стара цінова основа",
              "metric_type": "LEGACY_COMPARATOR",
              "evidence_level": "модельна оцінка", "uah": "9100000.00"}

    def test_числа_не_зводяться_докупи(self):
        п = ЗГ.порівняти(self.КАНОН, self.LEGACY)
        self.assertTrue(п["comparison_is_read_only"])
        self.assertFalse(п["numbers_were_reconciled_to_each_other"])
        self.assertIn("forcing them to agree", п["why_not_reconciled"])

    def test_обидва_числа_лишаються_під_своїми_назвами(self):
        п = ЗГ.порівняти(self.КАНОН, self.LEGACY)
        self.assertEqual(п["canonical"]["presentation_class"], ЗГ.КАНОНІЧНЕ)
        self.assertEqual(п["legacy"]["presentation_class"], ЗГ.LEGACY)
        self.assertEqual(п["canonical"]["total_uah"], "250000.00")
        self.assertEqual(п["legacy"]["uah"], "9100000.00")

    def test_стара_оцінка_не_видаляється_і_не_підміняється(self):
        п = ЗГ.порівняти(self.КАНОН, self.LEGACY)
        self.assertFalse(п["legacy"]["is_the_same_canonical_number"])
        self.assertFalse(п["legacy"]["is_deleted"])
        self.assertFalse(п["the_narrow_number_replaces_the_broad_one"])
        self.assertFalse(п["the_broad_number_is_deleted"])
        self.assertIn("lose coverage", п["legacy"]["why_kept"])

    def test_усі_шість_вимірів_названі(self):
        п = ЗГ.порівняти(self.КАНОН, self.LEGACY)
        self.assertEqual(sorted({р["dimension"] for р in п["differences"]}),
                         sorted(ЗГ.ВИМІРИ))

    def test_вимір_популяції_називає_обидва_знаменники(self):
        п = ЗГ.порівняти(self.КАНОН, self.LEGACY)
        р = next(р for р in п["differences"]
                 if р["dimension"] == ЗГ.ВИМІР_ПОПУЛЯЦІЯ)
        self.assertEqual(р["legacy"], 131)
        self.assertEqual(р["canonical"], 14)
        self.assertIn("НЕ скасовує більшого", р["why_it_matters"])

    def test_кожна_розбіжність_має_клієнтську_назву(self):
        п = ЗГ.порівняти(self.КАНОН, self.LEGACY)
        for р in п["differences"]:
            with self.subTest(р["dimension"]):
                self.assertTrue(р["dimension_label"].strip())
                self.assertRegex(р["dimension_label"], r"[а-яіїєґА-ЯІЇЄҐ]")

    def test_порожній_legacy_не_ламає_порівняння(self):
        п = ЗГ.порівняти(self.КАНОН, None)
        self.assertTrue(п["differences"])
        self.assertFalse(п["legacy"]["is_deleted"])


class МежіОголошені(unittest.TestCase):

    def test_класи_презентаційні_а_не_канонічні(self):
        с = ЗГ.специфікація()
        self.assertFalse(с["presentation_classes_are_canonical_semantic_types"])
        self.assertEqual(len(с["presentation_classes"]), 7)

    def test_другого_рушія_грошей_немає(self):
        с = ЗГ.специфікація()
        self.assertFalse(с["second_money_engine_created"])
        self.assertFalse(с["second_reference_formula_created"])
        self.assertFalse(с["new_price_authority_created"])

    def test_стара_оцінка_не_канонічне_число_і_не_видалена(self):
        с = ЗГ.специфікація()
        self.assertFalse(с["legacy_screen_00_ab_is_the_same_canonical_number"])
        self.assertFalse(с["legacy_screen_00_ab_is_deleted"])

    def test_зерно_агрегації_оголошене(self):
        с = ЗГ.специфікація()
        self.assertEqual(с["aggregation_grain"],
                         "field × crop × completed season")
        self.assertFalse(с["duplicate_grain_is_counted_twice"])
        self.assertFalse(с["unknown_area_makes_the_field_worth_zero"])
        self.assertEqual(с["same_grain_tolerance_uah"], "0.00")

    def test_кожен_клас_має_клієнтську_назву(self):
        for клас in ЗГ.КЛАСИ:
            with self.subTest(клас):
                self.assertRegex(ЗГ.КЛАС_НАЗВА[клас], r"[а-яіїєґА-ЯІЇЄҐ]")


if __name__ == "__main__":
    unittest.main(verbosity=2)
