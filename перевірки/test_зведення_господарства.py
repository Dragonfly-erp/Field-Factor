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


ФЕРМА = "ГОСП-A"
ЗНІМОК = "snapshot/2026-10-01"


def _з(поле, культура, сезон, грн, площа=None, **решта):
    """Запис із ПОВНИМ провенансом · інакше тести міряли б відмову."""
    запис = {"farm": ФЕРМА, "canonical_field_id": поле, "crop": культура,
             "season": сезон, "uah_per_ha": грн, "data_snapshot": ЗНІМОК,
             "price_basis": "EXW", "price_vat_status": "ex VAT",
             "price_version": "quote/2026-09-20", "season_completed": True}
    if площа is not None:
        запис["eligible_area_ha"] = площа
    запис.update(решта)
    return запис


class АгрегаціяПоУнікальномуЗерну(unittest.TestCase):

    def test_сума_це_грн_га_помножені_на_придатну_площу(self):
        р = ЗГ.агрегувати([_з("F1", "A", 2024, "1000.00", "50"),
                           _з("F2", "A", 2024, "2000.00", "25")])
        self.assertEqual(р["total_uah"], "100000.00")
        self.assertEqual(р["area_season_exposure_ha_seasons"], "75")
        self.assertEqual(р["unique_field_area_ha"], "75")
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
    """M3 · приведення до року має ВОРОТА, а не прапорець."""

    ТРИ_РОКИ = (_з("F1", "A", 2023, "1000.00", "10"),
                _з("F1", "A", 2024, "1000.00", "10"),
                _з("F1", "A", 2025, "1000.00", "10"))
    ПЕРІОД = {"label": "2023–2025", "seasons": [2023, 2024, 2025]}

    def test_без_періоду_річного_числа_немає(self):
        р = ЗГ.агрегувати(list(self.ТРИ_РОКИ))
        self.assertEqual(р["total_uah"], "30000.00")
        self.assertIsNone(р["annual_representation"])
        self.assertEqual(р["annualization_blocked_reason"], ЗГ.НЕМА_ПЕРІОДУ)
        self.assertFalse(р["is_an_annual_quantity"])
        self.assertFalse(
            р["multi_year_sum_of_uah_per_ha_is_an_annual_uah_per_ha"])

    def test_період_без_правила_теж_не_дає_річного(self):
        р = ЗГ.агрегувати(list(self.ТРИ_РОКИ), period=self.ПЕРІОД)
        self.assertIsNone(р["annual_representation"])
        self.assertEqual(р["annualization_blocked_reason"], ЗГ.НЕМА_ПЕРІОДУ)

    def test_річне_зʼявляється_лише_з_періодом_і_підтриманим_правилом(self):
        р = ЗГ.агрегувати(list(self.ТРИ_РОКИ), period=self.ПЕРІОД,
                          annualization_rule=ЗГ.ПРАВИЛО_ПОДІЛ)
        річне = р["annual_representation"]
        self.assertEqual(річне["completed_seasons_included"], 3)
        self.assertEqual(річне["annual_total_uah"], "10000.00")
        self.assertEqual(річне["period"], self.ПЕРІОД)

    def test_невідоме_правило_не_приводить(self):
        """РЕГРЕСІЯ M3. Раніше будь-який непорожній рядок ділив підсумок."""
        р = ЗГ.агрегувати(list(self.ТРИ_РОКИ), period=self.ПЕРІОД,
                          annualization_rule="поділити якось")
        self.assertIsNone(р["annual_representation"])
        self.assertEqual(р["annualization_blocked_reason"],
                         ЗГ.ПРАВИЛО_НЕВІДОМЕ)
        self.assertIn("no method", р["why_no_annual_representation"])

    def test_період_що_не_збігається_із_сезонами_не_приводить(self):
        р = ЗГ.агрегувати(list(self.ТРИ_РОКИ),
                          period={"seasons": [2023, 2024, 2025, 2026]},
                          annualization_rule=ЗГ.ПРАВИЛО_ПОДІЛ)
        self.assertIsNone(р["annual_representation"])
        self.assertEqual(р["annualization_blocked_reason"],
                         ЗГ.ПЕРІОД_НЕ_ЗБІГАЄТЬСЯ)
        self.assertIn("invent a rate", р["why_no_annual_representation"])

    def test_період_без_названих_сезонів_не_перевіряється(self):
        р = ЗГ.агрегувати(list(self.ТРИ_РОКИ), period="2023–2025",
                          annualization_rule=ЗГ.ПРАВИЛО_ПОДІЛ)
        self.assertIsNone(р["annual_representation"])
        self.assertEqual(р["annualization_blocked_reason"],
                         ЗГ.ПЕРІОД_НЕ_ЗБІГАЄТЬСЯ)

    def test_незавершений_сезон_не_приводиться(self):
        """Часткового 2026 не можна ділити як повний рік."""
        записи = [_з("F1", "A", 2025, "1000.00", "10"),
                  _з("F1", "A", 2026, "1000.00", "10",
                     season_completed=False)]
        р = ЗГ.агрегувати(записи, period={"seasons": [2025, 2026]},
                          annualization_rule=ЗГ.ПРАВИЛО_ПОДІЛ)
        self.assertIsNone(р["annual_representation"])
        self.assertEqual(р["annualization_blocked_reason"],
                         ЗГ.СЕЗОН_НЕ_ЗАВЕРШЕНИЙ)
        self.assertIn("[2026]", р["why_no_annual_representation"])
        # Сам підсумок при цьому лишається: заблоковано саме ПРИВЕДЕННЯ.
        self.assertEqual(р["total_uah"], "20000.00")

    def test_несумісні_групи_не_приводяться(self):
        р = ЗГ.агрегувати([_з("F1", "A", 2024, "1000.00", "10"),
                           _з("F2", "A", 2024, "1000.00", "10",
                              data_snapshot="інший")],
                          period={"seasons": [2024]},
                          annualization_rule=ЗГ.ПРАВИЛО_ПОДІЛ)
        self.assertIsNone(р["annual_representation"])
        self.assertIn("no single total", р["why_no_annual_representation"])

    def test_підтримані_правила_оголошені(self):
        self.assertEqual(ЗГ.специфікація()["supported_annualization_rules"],
                         [ЗГ.ПРАВИЛО_ПОДІЛ])
        self.assertFalse(
            ЗГ.специфікація()["any_nonempty_rule_triggers_annualization"])


class НесуміснеНеСкладається(unittest.TestCase):
    """M1 · різне господарство, знімок або ціна однієї культури."""

    def test_два_господарства_дають_дві_групи_без_спільного_підсумку(self):
        р = ЗГ.агрегувати([_з("F1", "A", 2024, "1000.00", "10"),
                           _з("F2", "A", 2024, "1000.00", "10",
                              farm="ГОСП-Б")])
        self.assertEqual(р["group_count"], 2)
        self.assertIsNone(р["total_uah"])
        self.assertIn("incompatible", р["why_no_single_total"])
        self.assertFalse(р["groups_are_additive"])
        # Кожна група має СВІЙ підсумок, і вони не додаються.
        self.assertEqual(sorted(г["total_uah"] for г in р["groups"]),
                         ["10000.00", "10000.00"])

    def test_два_знімки_дають_дві_групи(self):
        р = ЗГ.агрегувати([_з("F1", "A", 2024, "1000.00", "10"),
                           _з("F2", "A", 2024, "1000.00", "10",
                              data_snapshot="snapshot/інший")])
        self.assertEqual(р["group_count"], 2)
        self.assertIsNone(р["total_uah"])

    def test_одна_культура_з_двома_ціновими_версіями_відхиляється(self):
        р = ЗГ.агрегувати([
            _з("F1", "A", 2024, "1000.00", "10", price_version="v1"),
            _з("F2", "A", 2024, "1000.00", "10", price_version="v2")])
        self.assertEqual(р["field_crop_seasons_accepted"], 1)
        self.assertIn(ЗГ.ЧУЖА_ЦІНА, р["refusal_reasons"])
        self.assertEqual(р["total_uah"], "10000.00")

    def test_одна_культура_з_двома_базисами_відхиляється(self):
        р = ЗГ.агрегувати([
            _з("F1", "A", 2024, "1000.00", "10", price_basis="EXW"),
            _з("F2", "A", 2024, "1000.00", "10", price_basis="CPT")])
        self.assertIn(ЗГ.ЧУЖА_ЦІНА, р["refusal_reasons"])

    def test_одна_культура_з_двома_статусами_пдв_відхиляється(self):
        р = ЗГ.агрегувати([
            _з("F1", "A", 2024, "1000.00", "10", price_vat_status="ex VAT"),
            _з("F2", "A", 2024, "1000.00", "10", price_vat_status="incl VAT")])
        self.assertIn(ЗГ.ЧУЖА_ЦІНА, р["refusal_reasons"])

    def test_РІЗНІ_культури_можуть_мати_різні_ціни(self):
        """Вимагати один ціновий рядок на всі культури було б вигадкою."""
        р = ЗГ.агрегувати([
            _з("F1", "A", 2024, "1000.00", "10", price_version="пшениця/v1"),
            _з("F2", "Б", 2024, "2000.00", "10", price_version="ріпак/v1")])
        self.assertEqual(р["field_crop_seasons_accepted"], 2)
        self.assertEqual(р["refusal_reasons"], [])
        self.assertEqual(р["total_uah"], "30000.00")
        self.assertEqual(sorted(р["price_provenance_by_crop"]), ["A", "Б"])

    def test_одне_господарство_й_знімок_складаються(self):
        р = ЗГ.агрегувати([_з("F1", "A", 2024, "1000.00", "10"),
                           _з("F2", "A", 2024, "1000.00", "10")])
        self.assertEqual(р["group_count"], 1)
        self.assertEqual(р["total_uah"], "20000.00")
        self.assertEqual(р["farm"], ФЕРМА)

    def test_специфікація_забороняє_суму_несумісного(self):
        с = ЗГ.специфікація()
        self.assertFalse(с["incompatible_snapshots_or_farms_may_be_summed"])
        self.assertFalse(с["one_price_row_required_across_different_crops"])
        self.assertTrue(с["price_provenance_checked_per_crop"])


class ГектариНеРозмножуються(unittest.TestCase):
    """M2 · поле у двох сезонах не є подвоєною землею."""

    ДВА_СЕЗОНИ = (_з("F1", "A", 2024, "1000.00", "50"),
                  _з("F1", "A", 2025, "1000.00", "50"))

    def test_експозиція_й_унікальна_площа_це_різні_величини(self):
        р = ЗГ.агрегувати(list(self.ДВА_СЕЗОНИ))
        self.assertEqual(р["area_season_exposure_ha_seasons"], "100")
        self.assertEqual(р["unique_field_area_ha"], "50")
        self.assertEqual(р["total_uah"], "100000.00")

    def test_експозиція_прямо_названа_не_гектарами(self):
        р = ЗГ.агрегувати(list(self.ДВА_СЕЗОНИ))
        п = р["coverage"]
        self.assertFalse(п["area_season_exposure_is_physical_hectares"])
        self.assertIn("not twice the land",
                      п["why_area_season_exposure_is_not_hectares"])

    def test_суперечлива_площа_поля_названа_а_не_усереднена(self):
        р = ЗГ.агрегувати([_з("F1", "A", 2024, "1000.00", "50"),
                           _з("F1", "A", 2025, "1000.00", "60")])
        self.assertEqual(р["fields_with_conflicting_area"], ["F1"])
        self.assertEqual(р["unique_field_area_ha"], "60")
        self.assertIn("ONCE", р["groups"][0]["unique_field_area_assumption"])

    def test_частковий_підсумок_позначений_частковим(self):
        р = ЗГ.агрегувати([_з("F1", "A", 2024, "1000.00", "10"),
                           _з("F2", "A", 2024, "3000.00")])
        self.assertTrue(р["total_is_partial"])
        self.assertIn("NOT the whole", р["why_total_is_partial"])
        self.assertIn("not zero", р["why_total_is_partial"])

    def test_повний_підсумок_не_позначений_частковим(self):
        р = ЗГ.агрегувати([_з("F1", "A", 2024, "1000.00", "10")])
        self.assertFalse(р["total_is_partial"])
        self.assertIsNone(р["why_total_is_partial"])


class НескінченнеНеЧисло(unittest.TestCase):
    """M5 · `NaN` і `Infinity` є законними Decimal — і не є грошима."""

    def test_нескінченні_значення_відхиляються_із_причиною(self):
        for погане in ("NaN", "Infinity", "-Infinity"):
            with self.subTest(погане):
                р = ЗГ.агрегувати([_з("F1", "A", 2024, погане, "10")])
                self.assertEqual(р["field_crop_seasons_accepted"], 0)
                self.assertEqual(р["refusal_reasons"], [ЗГ.НЕСКІНЧЕННЕ])
                self.assertFalse(р["refused"][0]["counted_as_zero"])
                self.assertIsNone(р["total_uah"])

    def test_порожнє_й_пробільне_значення_відхиляються(self):
        for погане in ("", "   ", "\t"):
            with self.subTest(repr(погане)):
                р = ЗГ.агрегувати([_з("F1", "A", 2024, погане, "10")])
                self.assertEqual(р["field_crop_seasons_accepted"], 0)
                self.assertEqual(р["refusal_reasons"], [ЗГ.НЕСКІНЧЕННЕ])

    def test_булеве_не_є_гривнею(self):
        for погане in (True, False):
            with self.subTest(погане):
                р = ЗГ.агрегувати([_з("F1", "A", 2024, погане, "10")])
                self.assertEqual(р["field_crop_seasons_accepted"], 0)
                self.assertEqual(р["refusal_reasons"], [ЗГ.НЕСКІНЧЕННЕ])

    def test_справжній_нуль_проходить(self):
        """Нуль — це число, і він НЕ є відсутнім значенням."""
        for нуль in ("0", "0.00", 0):
            with self.subTest(нуль):
                р = ЗГ.агрегувати([_з("F1", "A", 2024, нуль, "10")])
                self.assertEqual(р["field_crop_seasons_accepted"], 1)
                self.assertEqual(р["total_uah"], "0.00")

    def test_нескінченна_площа_не_зважує(self):
        for погане in ("Infinity", "NaN", "-Infinity"):
            with self.subTest(погане):
                р = ЗГ.агрегувати([_з("F1", "A", 2024, "1000.00", погане)])
                self.assertEqual(р["field_crop_seasons_accepted"], 1)
                self.assertIsNone(р["total_uah"])
                self.assertIn(ЗГ.ПЛОЩА_НЕПРИДАТНА, р["refusal_reasons"])

    def test_нескінченне_не_отруює_підсумок_сусіда(self):
        р = ЗГ.агрегувати([_з("F1", "A", 2024, "1000.00", "10"),
                           _з("F2", "A", 2024, "NaN", "10")])
        self.assertEqual(р["total_uah"], "10000.00")
        self.assertNotIn("NaN", str(р["total_uah"]))
        self.assertFalse(р["non_finite_amount_counted_as_zero"])

    def test_специфікація_оголошує_відсічку(self):
        с = ЗГ.специфікація()
        self.assertTrue(с["non_finite_amount_is_rejected"])
        self.assertFalse(с["non_finite_amount_counted_as_zero"])
        self.assertFalse(с["boolean_is_a_valid_amount"])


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
        """M1 · два знімки лишаються ДВОМА групами, а не одним підсумком."""
        р = ЗГ.агрегувати([
            _з("F1", "A", 2024, "1000.00", "10", data_snapshot="s1"),
            _з("F2", "A", 2024, "1000.00", "10", data_snapshot="s2")])
        self.assertEqual(р["data_snapshots"], ["s1", "s2"])
        self.assertFalse(р["one_snapshot"])
        self.assertIsNone(р["total_uah"])
        self.assertEqual(р["group_count"], 2)
        self.assertTrue(р["comparable_only_within_one_snapshot_and_price_basis"])

    def test_відмови_полічені(self):
        р = ЗГ.агрегувати([_з("F1", "A", 2024, "1000.00", "10"),
                           _з("F1", "A", 2024, "1000.00", "10"),
                           _з("F2", "A", 2024, None, "10")])
        self.assertEqual(р["coverage"]["records_offered"], 3)
        self.assertEqual(р["coverage"]["records_refused"], 2)


class ІнваріантОдногоЗерна(unittest.TestCase):
    """M4 · рівність перевіряє ТОЖСАМІСТЬ, а не лише два числа."""

    ЗЕРНО = {"farm": ФЕРМА, "canonical_field_id": "F1", "crop": "A",
             "season": 2024, "method": "Y4 reference · P2 ledger",
             "price_basis": "EXW", "data_snapshot": ЗНІМОК}

    def _пара(self, ліве, праве, **зсув):
        return (dict(self.ЗЕРНО, uah=ліве),
                dict(self.ЗЕРНО, uah=праве, **зсув))

    def test_збіг_до_копійки(self):
        з = ЗГ.звірити_зерно(*self._пара("1959.95", "1959.95"))
        self.assertTrue(з["holds"])
        self.assertEqual(з["state"], "IDENTICAL")
        self.assertEqual(з["difference_uah"], "0.00")
        self.assertEqual(з["tolerance_uah"], "0.00")
        self.assertTrue(з["grain_identity_was_checked"])
        self.assertTrue(з["comparable"])

    def test_копійка_розбіжності_це_дефект(self):
        з = ЗГ.звірити_зерно(*self._пара("1959.95", "1959.96"))
        self.assertFalse(з["holds"])
        self.assertEqual(з["state"], "MISMATCH")
        self.assertEqual(з["difference_uah"], "-0.01")
        self.assertIn("defect", з["why"])

    def test_однакові_суми_різних_сезонів_не_збіг(self):
        """РЕГРЕСІЯ M4. Раніше це казало IDENTICAL."""
        з = ЗГ.звірити_зерно(*self._пара("1959.95", "1959.95", season=2025))
        self.assertIsNone(з["holds"])
        self.assertEqual(з["state"], ЗГ.ЗЕРНО_РІЗНЕ)
        self.assertEqual(з["mismatched_identity_fields"], ["season"])
        self.assertFalse(з["comparable"])
        self.assertIn("would not prove agreement", з["why"])

    def test_кожне_поле_тожсамості_ловиться(self):
        for поле, інше in (("farm", "ГОСП-Б"), ("canonical_field_id", "F9"),
                           ("crop", "Б"), ("season", 2025),
                           ("method", "інший метод"),
                           ("price_basis", "CPT"),
                           ("data_snapshot", "snapshot/інший")):
            with self.subTest(поле):
                з = ЗГ.звірити_зерно(
                    *self._пара("1000.00", "1000.00", **{поле: інше}))
                self.assertEqual(з["state"], ЗГ.ЗЕРНО_РІЗНЕ)
                self.assertEqual(з["mismatched_identity_fields"], [поле])

    def test_неповна_тожсамість_не_порівнюється(self):
        ліве = dict(self.ЗЕРНО, uah="1000.00")
        праве = dict(self.ЗЕРНО, uah="1000.00")
        праве.pop("data_snapshot")
        з = ЗГ.звірити_зерно(ліве, праве)
        self.assertIsNone(з["holds"])
        self.assertEqual(з["state"], ЗГ.ЗЕРНО_НЕПОВНЕ)
        self.assertEqual(з["missing_identity_fields"], ["data_snapshot"])

    def test_відсутнє_з_одного_боку_не_розбіжність(self):
        з = ЗГ.звірити_зерно(*self._пара("1959.95", None))
        self.assertIsNone(з["holds"])
        self.assertEqual(з["state"], "ONE_SIDE_HAS_NO_AMOUNT")
        self.assertIn("not zero", з["why"])

    def test_нескінченне_не_вдає_збіг(self):
        for погане in ("NaN", "Infinity", "-Infinity", "", "   ", True):
            with self.subTest(погане):
                з = ЗГ.звірити_зерно(*self._пара("1959.95", погане))
                self.assertIsNone(з["holds"])
                self.assertEqual(з["state"], "ONE_SIDE_HAS_NO_AMOUNT")

    def test_голе_порівняння_має_чесне_імʼя(self):
        """`звірити_суми` прямо каже, що тожсамості не перевіряло."""
        з = ЗГ.звірити_суми("1959.95", "1959.95")
        self.assertTrue(з["holds"])
        self.assertFalse(з["grain_identity_was_checked"])
        self.assertTrue(з["amount_only_comparison"])
        self.assertIn("says nothing about", з["why"])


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
