"""R13 block 3: synthetic overlap contracts, without farm data."""

import importlib.util
import pathlib
import unittest


PATH = pathlib.Path(__file__).resolve().parents[1] / "app/core/аналітика_поля/перекриття.py"
SPEC = importlib.util.spec_from_file_location("fieldfactor_effect_overlap", PATH)
OVERLAP = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(OVERLAP)

CONTEXT = {"поле": "synthetic", "культура": "synthetic_crop", "сезон": 2026}
BASE = "типове synthetic_crop 2026"


def effect(effect_id, t_ha, **extra):
    return {"effect_id": effect_id, "питання": "обмеження" if t_ha > 0 else "перевага",
            "що": effect_id, "т_га": t_ha, "база": BASE, "грн_га": t_ha * 10000,
            "method_id": "synthetic_method", **extra}


class OverlapTests(unittest.TestCase):
    def test_shared_mechanism_keeps_both_losses_without_double_count(self):
        out = OVERLAP.оцінити_перекриття([
            effect("root", 0.8, механізм_id="root_water"),
            effect("water", 0.5, механізм_id="root_water")], CONTEXT)
        self.assertEqual(out["пари"][0]["зв'язок"], "спільний_механізм")
        self.assertFalse(out["пари"][0]["сума_допустима"])
        self.assertIsNone(out["зведення"]["історичні_т_га"])
        self.assertEqual([r["т_га"] for r in out["оцінки"]], [0.8, 0.5])

    def test_total_and_component_are_not_added(self):
        out = OVERLAP.оцінити_перекриття([
            effect("total", 1.2, включає_ефекти=["part"]), effect("part", 0.4)], CONTEXT)
        self.assertEqual(out["пари"][0]["зв'язок"], "ціле_і_складова")
        self.assertIsNone(out["зведення"]["історичні_грн"])

    def test_positive_compensation_is_visible_but_not_net_calculated(self):
        out = OVERLAP.оцінити_перекриття([effect("stress", 0.9), effect("benefit", -0.3)], CONTEXT)
        pair = out["пари"][0]
        self.assertTrue(pair["можлива_компенсація"])
        self.assertEqual(out["оцінки"][1]["напрям"], "перевага")
        self.assertEqual(out["оцінки"][1]["грн_га"], -3000)
        self.assertIsNone(out["зведення"]["історичні_т_га"])

    def test_different_bases_are_incompatible_even_with_opposite_signs(self):
        out = OVERLAP.оцінити_перекриття([
            effect("a", 0.8), effect("b", -0.2, база="типовий погодний рік")], CONTEXT)
        self.assertEqual(out["пари"][0]["зв'язок"], "несумісні_порівняння")
        self.assertFalse(out["пари"][0]["можлива_компенсація"])
        self.assertFalse(out["пари"][0]["сума_допустима"])

    def test_same_evidence_is_not_an_independent_replication(self):
        out = OVERLAP.оцінити_перекриття([
            effect("a", 0.4, група_свідчень="trial_1"),
            effect("b", 0.3, група_свідчень="trial_1")], CONTEXT)
        self.assertEqual(out["пари"][0]["зв'язок"], "спільне_свідчення")

    def test_two_estimates_of_one_factor_are_alternatives(self):
        out = OVERLAP.оцінити_перекриття([
            effect("method_a", 0.4, чинник="density"),
            effect("method_b", 0.3, чинник="density")], CONTEXT)
        self.assertEqual(out["пари"][0]["зв'язок"], "альтернативні_оцінки")
        self.assertFalse(out["пари"][0]["сума_допустима"])

    def test_different_labels_do_not_prove_independence(self):
        out = OVERLAP.оцінити_перекриття([effect("a", 0.4), effect("b", 0.3)], CONTEXT)
        self.assertEqual(out["пари"][0]["зв'язок"], "перекриття_не_розв'язане")

    def test_explicit_pair_proof_is_recorded_without_automatic_sum(self):
        out = OVERLAP.оцінити_перекриття([
            effect("a", 0.4, площа_id="zone_a", доказ_незалежності={"b": "record-a"}),
            effect("b", 0.3, площа_id="zone_b", доказ_незалежності={"a": "record-b"})], CONTEXT)
        self.assertEqual(out["пари"][0]["зв'язок"], "кандидат_на_неперекриття")
        self.assertFalse(out["пари"][0]["сума_допустима"])

    def test_gap_and_future_scenario_are_not_historical_factor_effects(self):
        out = OVERLAP.оцінити_перекриття([
            effect("a", 0.4),
            {"effect_id": "gap", "питання": "відставання", "база": BASE, "т_га": 1.0},
            {"effect_id": "scenario", "питання": "резерв", "база": BASE, "т_га": 0.3}], CONTEXT)
        self.assertEqual({r["тип"] for r in out["оцінки"]},
                         {"історичний_вплив", "порівняльний_розрив", "сценарій_зміни_умов"})
        self.assertTrue(all(not p["сума_допустима"] for p in out["пари"]))

    def test_identity_survives_numeric_revision(self):
        before = effect("stable", 0.5)
        after = effect("stable", 0.8)
        self.assertEqual(OVERLAP.оцінити_перекриття([before], CONTEXT)["оцінки"][0]["effect_id"],
                         OVERLAP.оцінити_перекриття([after], CONTEXT)["оцінки"][0]["effect_id"])


if __name__ == "__main__":
    unittest.main()
