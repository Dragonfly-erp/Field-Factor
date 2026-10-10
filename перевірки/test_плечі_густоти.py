# -*- coding: utf-8 -*-
"""Сторожі ТАБЛИЦІ ПЛЕЧЕЙ · друга форма числового доказу.

Кожен тест стереже одну межу: нуль є результатом, рішення береться від
того рівня, де поле стоїть, посіяні насінини не стають стоянням,
кілограми не зводяться на шкалу насінин, а поза дослідженою опорою
числа не буває.
"""
import pathlib
import sys
import unittest

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
if str(КОРІНЬ) not in sys.path:
    sys.path.insert(0, str(КОРІНЬ))

from app.core.напрями import наука as Н  # noqa: E402

ЗАПИС = next(з for з in Н.реєстр()["records"]
             if з.get("effect", {}).get("kind") == Н.ТАБЛИЦЯ_ПЛЕЧЕЙ)


class ТаблицяПлечей(unittest.TestCase):

    def test_реєстр_чистий_і_запис_виконуваний(self):
        self.assertEqual(Н.перевірити(), [])
        self.assertEqual(ЗАПИС["role"], Н.ВИКОНУВАНИЙ)
        self.assertEqual(ЗАПИС["effect"]["source_unit_of_the_rate"],
                         "ESTABLISHED_PLANTS_PER_HA")

    def test_рішення_береться_від_рівня_де_поле_стоїть(self):
        """Поле, що сіє 78 тис., не отримує приросту «від 50 тис. угору».

        Саме це була б підміна: джерело міряло крок 50→70, а поле вже
        стоїть вище за 70. Вирішальні плечі мусять починатись із
        найвищого дослідженого рівня, що не перевищує стояння.
        """
        к = Н.конверт_плечей(ЗАПИС, 78.0, Н.ТИС_НАСІНИН_ГА)
        self.assertEqual(к["decision_level_plants_per_ha"], 70000)
        for плече in к["decision_arms"]:
            self.assertEqual(плече["from_plants_per_ha"], 70000)
        self.assertTrue(к["sensitivity_arms_if_the_stand_is_lower"])

    def test_невиявлений_ефект_це_межа_а_не_нуль(self):
        """Відсутність значимого плеча — це МЕЖА, не нуль.

        Це була моя власна помилка: конверт віддавав 0.0/0.0, тобто
        точковий нуль, і читач бачив «ефекту немає». Джерело такого не
        казало. Воно сказало лише, що різниці меншої за власний LSD воно
        побачити не могло, тому ефект лежить десь у цій смузі.
        """
        к = Н.конверт_плечей(ЗАПИС, 78.0, Н.ТИС_НАСІНИН_ГА)
        self.assertEqual(к["state"], Н.НЕ_ВИЯВЛЕНО_ЕФЕКТУ)
        self.assertTrue(к["no_effect_detected"])
        self.assertTrue(к["undetected_is_not_zero"])
        # Старий ключ, що читався як встановлений нуль, не повертається.
        self.assertNotIn("no_material_effect", к)
        # Еквівалентність — окреме твердження, і це джерело його не робило.
        self.assertEqual(к["equivalence"], Н.ЕКВІВАЛЕНТНІСТЬ_НЕ_ДОВЕДЕНА)
        # Межа — це власний LSD джерела, а не нуль.
        self.assertEqual(к["smallest_detectable_difference_t_ha"], 0.96)
        self.assertEqual(к["signed_envelope_t_ha"]["lower"], -0.96)
        self.assertEqual(к["signed_envelope_t_ha"]["upper"], 0.96)
        self.assertTrue(к["signed_envelope_t_ha"][
            "is_a_detection_bound_not_an_effect"])

    def test_тонке_стояння_отримує_знаковий_конверт(self):
        к = Н.конверт_плечей(ЗАПИС, 55.0, Н.ТИС_НАСІНИН_ГА)
        self.assertEqual(к["state"], "SIGNED_ARM_ENVELOPE")
        self.assertEqual(к["decision_level_plants_per_ha"], 50000)
        self.assertGreater(к["signed_envelope_t_ha"]["upper"], 1.0)
        self.assertTrue(к["significant_arms"])

    def test_поза_дослідженою_опорою_числа_немає(self):
        к = Н.конверт_плечей(ЗАПИС, 45.0, Н.ТИС_НАСІНИН_ГА)
        self.assertEqual(к["state"], Н.ПОЗА_ОПОРОЮ)
        self.assertEqual(к["side"], "BELOW")
        self.assertIsNone(к.get("signed_envelope_t_ha"))

    def test_кілограми_на_шкалу_насінин_не_зводяться(self):
        к = Н.конверт_плечей(ЗАПИС, 194.0, Н.КГ_ГА)
        self.assertEqual(к["state"], Н.ОДИНИЦЯ_НЕ_НА_ШКАЛІ)
        self.assertNotIn(Н.КГ_ГА, к["scale_known_for"])

    def test_посіяне_не_оголошується_стоянням(self):
        к = Н.конверт_плечей(ЗАПИС, 78.0, Н.ТИС_НАСІНИН_ГА)
        self.assertTrue(к["sown_seeds_are_an_upper_bound_on_the_stand"])
        self.assertEqual(к["why_not_a_point_estimate"], Н.ПОСІВ_НЕ_СТОЯННЯ)
        self.assertFalse((ЗАПИС["mapping"] or {}).get(
            "sown_seeds_equal_established_stand"))

    def test_виміряна_сходість_звужує_конверт(self):
        к = Н.конверт_плечей(ЗАПИС, 80.0, Н.ТИС_НАСІНИН_ГА, сходість=0.9)
        self.assertTrue(к["emergence_measured"])
        self.assertEqual(к["stand_used_plants_per_ha"], 72000.0)
        self.assertIsNone(к["why_not_a_point_estimate"])

    def test_обидва_міжряддя_лишаються_окремими_поверхнями(self):
        поверхні = ЗАПИС["effect"]["arms_by_row_spacing_cm"]
        self.assertEqual(sorted(поверхні), ["45", "76"])
        # Ефект густоти є при 45 см і зникає при 76 см — і це видно.
        self.assertTrue(поверхні["45"]["density_effect_significant_anywhere"])
        self.assertFalse(поверхні["76"]["density_effect_significant_anywhere"])

    def test_інтерполяція_між_кроками_заборонена(self):
        self.assertFalse((ЗАПИС["mapping"] or {}).get(
            "interpolation_between_tested_steps_permitted"))
        self.assertFalse((ЗАПИС["mapping"] or {}).get(
            "linear_scaling_to_an_arbitrary_density_change_permitted"))




# ── КОНТЕКСТНИЙ ЗАПИС НЕ СТАЄ ВИКОНУВАНИМ ЧЕРЕЗ ЧОРНИЙ ХІД ─────────────
#
# Паннонський чорнозем 2024 несе внутрішній оптимум 65 000 і друкує
# стандартну помилку 0,54 т/га. Спокуса тут очевидна: узяти цю помилку
# за критичну різницю й зібрати «таблицю плечей». Помилка описує
# середнє по 24 гібридах, двох майданчиках і двох роках, а не контраст
# густот. До того ж джерело НЕ оголошує ні основи своїх чисел (посіяне
# чи стояння), ні власного водного режиму. Кожна з трьох причин сама
# по собі блокує виконуваність.
ПАННОНІЯ = next(з for з in Н.реєстр()["records"]
                if з["evidence_id"].endswith("pannonian_chernozem.2024"))


class ПаннонськийКонтекстНеВиконуваний(unittest.TestCase):

    def test_роль_контекстна_і_числа_відгуку_немає(self):
        self.assertEqual(ПАННОНІЯ["role"], "CONTEXT_ONLY")
        self.assertNotEqual(ПАННОНІЯ["effect"]["kind"], Н.ТАБЛИЦЯ_ПЛЕЧЕЙ)
        for ключ in ("ratio_treatment_over_control", "percent",
                     "arms", "arms_by_row_spacing_cm"):
            self.assertIsNone(ПАННОНІЯ["effect"].get(ключ), ключ)

    def test_основа_чисел_джерелом_НЕ_оголошена(self):
        self.assertEqual(ПАННОНІЯ["mapping"]["source_population_unit"],
                         "UNDECLARED_BY_THE_SOURCE")
        self.assertFalse(
            ПАННОНІЯ["mapping"]["sown_seeds_equal_established_stand"])

    def test_стандартна_помилка_не_є_критичною_різницею(self):
        ефект = ПАННОНІЯ["effect"]
        self.assertEqual(ефект["printed_standard_error_t_ha"], 0.54)
        опис = ефект["what_the_printed_standard_error_describes"]
        self.assertIn("NOT the critical difference", опис)
        # Розкид найкращого й найгіршого середнього МЕНШИЙ за цю помилку.
        середні = [float(v) for v in
                   ефект["mean_grain_yield_t_ha_by_level"].values()]
        self.assertLess(max(середні) - min(середні),
                        ефект["printed_standard_error_t_ha"])

    def test_водний_режим_джерела_оголошений_невідомим(self):
        конверт = ПАННОНІЯ["source_environment_envelope"]["water_regime"]
        self.assertIn("source_does_not_state", конверт)
        self.assertNotIn("one_of", конверт)
        self.assertEqual(ПАННОНІЯ["source_environment"]["water_regime"],
                         "SOURCE_DOES_NOT_STATE")
        # Невідомий режим НЕ їде на поле, де полив записано.
        self.assertIn("IRRIGATED", ПАННОНІЯ["gates"]["water_regime_excluded"])

    def test_інтерполяція_й_масштабування_заборонені(self):
        м = ПАННОНІЯ["mapping"]
        self.assertFalse(м["interpolation_between_tested_steps_permitted"])
        self.assertFalse(
            м["linear_scaling_to_an_arbitrary_density_change_permitted"])

    def test_внутрішній_оптимум_не_є_нормою_для_цього_господарства(self):
        ефект = ПАННОНІЯ["effect"]
        self.assertEqual(ефект["interior_optimum_plants_per_ha"], 65000)
        чому = ефект["why_this_record_matters_here"]
        self.assertIn("not a response model", чому)
        self.assertIn("no UAH", чому)
        self.assertEqual(ПАННОНІЯ["transfer"]["state"], "NO_FIELD_TRANSFER")


if __name__ == "__main__":
    unittest.main(verbosity=2)
