# -*- coding: utf-8 -*-
"""Синтетичний числовий оракул §12.1 · ТІЛЬКИ ТЕСТ · і шар контрастів.

Значення оракула ВИГАДАНІ координатором лише для арифметичного та
поведінкового тесту. Вони НЕ агрономічні параметри, НЕ локальний
дослід, НЕ runtime evidence і НЕ доказ жодного ефекту. Саме тому
окрема перевірка стежить, що продуктовий завантажувач відхиляє цей
запис НАВІТЬ за повної схеми.

Що ще стережуть ці перевірки:

· усі дев'ять чисел таблиці §12.1 відтворені точно;
· майбутні +400 грн/га НЕ є копією історичних −2000: знак і величина
  рахуються наново на цілих сценаріях;
· за відсутньої ціни фізичні величини ТІ САМІ, а гривня `None` —
  і жодної кукурудзяної ціни на чужу культуру;
· при `b = 0` і квадратичному коефіцієнті `0` модель дає ЛЕГІТИМНИЙ
  нуль `0.0`; за відсутньої моделі — `None`, не нуль;
· `β` не беруться з книжкової смуги, і екстраполяція поза опорою —
  явний недопуск, а не продовження прямої;
· жоден ранг чутливості не множиться на ΔY і не стає часткою
  Yield Gap; ознака поза моделлю — `NOT_EVALUATED`, не нуль.
"""
import json
import pathlib
import sys
import unittest

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
if str(КОРІНЬ) not in sys.path:
    sys.path.insert(0, str(КОРІНЬ))

from app.core.напрями import контрасти as К  # noqa: E402

ОРАКУЛ = (КОРІНЬ / "app" / "core" / "напрями" / "params"
          / "synthetic_oracle_v1.json")


def оракул():
    with open(ОРАКУЛ, encoding="utf-8") as f:
        return json.load(f)


class ПродуктВідмовляє(unittest.TestCase):

    def test_продуктовий_завантажувач_відхиляє_синтетику(self):
        о = оракул()
        прийняті, відхилені = К.завантажити(о["records"], у_продукті=True)
        self.assertEqual(прийняті, [])
        self.assertEqual(len(відхилені), 1)
        self.assertEqual(відхилені[0]["state"], К.СИНТЕТИКА_В_ПРОДУКТІ)
        self.assertTrue(відхилені[0]["schema_completeness_does_not_matter"])

    def test_схема_запису_НАВМИСНО_повна(self):
        """Неповний запис відхилився б не з тієї причини."""
        з = оракул()["records"][0]
        self.assertTrue(з["schema_is_deliberately_complete"])
        for ключ in ("rate_basis", "shape", "support", "parameter_sets"):
            self.assertIn(ключ, з)
        self.assertTrue(оракул()["the_production_loader_must_refuse_this_file"])

    def test_тестовий_завантажувач_приймає(self):
        прийняті, _ = К.завантажити(оракул()["records"], у_продукті=False)
        self.assertEqual(len(прийняті), 1)

    def test_продуктовий_РЕЄСТР_відкидає_підсаджений_запис(self):
        """Відмова стоїть у САМОМУ читачі реєстру, не десь за течією.

        Перевірка підсаджує запис оракула у копію продуктового реєстру
        й вимагає, щоб читач його не пропустив. Інакше «завантажувач
        відхиляє» було б твердженням про функцію, якої продукт не
        викликає.
        """
        import json as _json
        import os
        import tempfile
        from app.core.напрями import наука as Н

        чистий = Н.реєстр()
        self.assertEqual(чистий["synthetic_test_only_records_refused"], [])

        шлях_реєстру = (КОРІНЬ / "app" / "core" / "напрями" / "params"
                        / "global_crop_response_evidence_v1.json")
        with open(шлях_реєстру, encoding="utf-8") as f:
            дані = _json.load(f)
        дані["records"] = list(дані["records"]) + оракул()["records"]
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False,
                                          encoding="utf-8") as f:
            _json.dump(дані, f, ensure_ascii=False)
            тимчасовий = f.name
        try:
            з_оракулом = Н.реєстр(тимчасовий)
            self.assertEqual(len(з_оракулом["records"]),
                             len(чистий["records"]),
                             "синтетичний запис протік у рантайм")
            self.assertEqual(
                з_оракулом["synthetic_test_only_records_refused"],
                ["oracle.maize.rate_response.synthetic.v1"])
        finally:
            os.unlink(тимчасовий)

    def test_файл_сам_каже_що_він_не_доказ(self):
        о = оракул()
        for слово in ("INVENTED", "NOT agronomic parameters",
                      "NOT runtime evidence"):
            self.assertIn(слово, о["what_this_is"])


class ТаблицяОракула(unittest.TestCase):
    """Усі дев'ять рядків таблиці §12.1, число за числом."""

    def setUp(self):
        о = оракул()
        self.м = о["records"][0]
        self.набори = self.м["parameter_sets"]
        self.ціна = self.м["test_price_uah_per_t"]
        self.очікувано = self.м["expected"]

    def Y(self, норма, сценарій):
        return К.відгук(self.м, норма, self.набори[сценарій])["value"]

    def test_01_Y_у_компараторі_8_00_в_обох_сценаріях(self):
        self.assertAlmostEqual(self.Y(75000, "W"), 8.00, places=10)
        self.assertAlmostEqual(self.Y(75000, "D"), 8.00, places=10)
        self.assertAlmostEqual(self.Y(75000, "W"),
                               self.очікувано["Y_75000_W"], places=10)

    def test_02_Y_80000_W_це_8_15(self):
        self.assertAlmostEqual(self.Y(80000, "W"), 8.15, places=10)

    def test_03_Y_80000_D_це_7_75(self):
        self.assertAlmostEqual(self.Y(80000, "D"), 7.75, places=10)

    def test_04_історична_перевага_у_W_плюс_0_15_і_1200_грн(self):
        к = К.історичний(self.м, 80000, 75000, self.набори["W"],
                         comparison_id="ORACLE-C1",
                         чому_альтернатива="заздалегідь названий компаратор")
        self.assertAlmostEqual(к["delta_y_t_ha"], 0.15, places=10)
        г = К.гроші(к["delta_y_t_ha"], self.ціна)
        self.assertAlmostEqual(г["delta_gross_uah_per_ha"], 1200.0, places=6)

    def test_05_історична_перевага_у_D_мінус_0_25_і_мінус_2000_грн(self):
        к = К.історичний(self.м, 80000, 75000, self.набори["D"])
        self.assertAlmostEqual(к["delta_y_t_ha"], -0.25, places=10)
        г = К.гроші(к["delta_y_t_ha"], self.ціна)
        self.assertAlmostEqual(г["delta_gross_uah_per_ha"], -2000.0, places=6)

    def test_06_майбутня_зміна_80000_у_75000_у_W_це_мінус_0_15(self):
        f = К.майбутній(self.м, 75000, 80000, [{"scenario_id": "W"}],
                        self.набори)
        self.assertAlmostEqual(f["rows"][0]["delta_y_t_ha"], -0.15, places=10)

    def test_07_майбутня_зміна_80000_у_75000_у_D_це_плюс_0_25(self):
        f = К.майбутній(self.м, 75000, 80000, [{"scenario_id": "D"}],
                        self.набори)
        self.assertAlmostEqual(f["rows"][0]["delta_y_t_ha"], 0.25, places=10)

    def test_08_тестовий_F_за_0_5_0_5_це_плюс_0_05_і_400_грн(self):
        f = К.майбутній(self.м, 75000, 80000,
                        [{"scenario_id": "W"}, {"scenario_id": "D"}],
                        self.набори)
        з = К.зважити_сценарії(f["rows"], self.м["forward_test_weights"],
                               чому_ваги="тестовий пристрій §12.1")
        self.assertAlmostEqual(з["weighted_delta_y_t_ha"], 0.05, places=10)
        г = К.гроші(з["weighted_delta_y_t_ha"], self.ціна)
        self.assertAlmostEqual(г["delta_gross_uah_per_ha"], 400.0, places=6)

    def test_09_зміна_історичного_контрасту_W_у_D_це_мінус_0_40(self):
        W = К.історичний(self.м, 80000, 75000, self.набори["W"])
        D = К.історичний(self.м, 80000, 75000, self.набори["D"])
        self.assertAlmostEqual(D["delta_y_t_ha"] - W["delta_y_t_ha"],
                               -0.40, places=10)

    def test_усі_очікувані_числа_файлу_збігаються_з_обчисленими(self):
        """Сторожа самої таблиці: файл і код не можуть розійтись тихо."""
        о = self.очікувано
        self.assertAlmostEqual(self.Y(80000, "W"), о["Y_80000_W"], places=10)
        self.assertAlmostEqual(self.Y(80000, "D"), о["Y_80000_D"], places=10)
        W = К.історичний(self.м, 80000, 75000, self.набори["W"])
        D = К.історичний(self.м, 80000, 75000, self.набори["D"])
        self.assertAlmostEqual(W["delta_y_t_ha"],
                               о["historical_W_delta_y"], places=10)
        self.assertAlmostEqual(D["delta_y_t_ha"],
                               о["historical_D_delta_y"], places=10)
        self.assertAlmostEqual(
            К.гроші(W["delta_y_t_ha"], self.ціна)["delta_gross_uah_per_ha"],
            о["historical_W_uah"], places=6)
        self.assertAlmostEqual(
            D["delta_y_t_ha"] - W["delta_y_t_ha"],
            о["contrast_change_W_to_D"], places=10)


class МайбутнєНеДзеркало(unittest.TestCase):

    def setUp(self):
        о = оракул()
        self.м = о["records"][0]
        self.набори = self.м["parameter_sets"]
        self.ціна = self.м["test_price_uah_per_t"]

    def test_400_не_є_копією_2000_ні_за_знаком_ні_за_величиною(self):
        W = К.історичний(self.м, 80000, 75000, self.набори["W"])
        D = К.історичний(self.м, 80000, 75000, self.набори["D"])
        історичні = {
            К.гроші(W["delta_y_t_ha"], self.ціна)["delta_gross_uah_per_ha"],
            К.гроші(D["delta_y_t_ha"], self.ціна)["delta_gross_uah_per_ha"]}
        f = К.майбутній(self.м, 75000, 80000,
                        [{"scenario_id": "W"}, {"scenario_id": "D"}],
                        self.набори)
        з = К.зважити_сценарії(f["rows"], self.м["forward_test_weights"])
        майбутні = К.гроші(з["weighted_delta_y_t_ha"],
                           self.ціна)["delta_gross_uah_per_ha"]
        self.assertAlmostEqual(майбутні, 400.0, places=6)
        self.assertNotIn(майбутні, історичні)
        self.assertNotIn(-майбутні, історичні)
        self.assertTrue(f["is_not_a_sign_flip_of_the_historical_contrast"])

    def test_рівні_ваги_не_прогноз(self):
        f = К.майбутній(self.м, 75000, 80000,
                        [{"scenario_id": "W"}, {"scenario_id": "D"}],
                        self.набори)
        з = К.зважити_сценарії(f["rows"], {"W": 0.5, "D": 0.5})
        self.assertTrue(з["equal_weights_are_not_a_probabilistic_forecast"])
        self.assertTrue(
            з["within_model_bands_are_not_between_model_disagreement"])

    def test_без_оголошених_ваг_немає_зваженого_числа(self):
        f = К.майбутній(self.м, 75000, 80000, [{"scenario_id": "W"}],
                        self.набори)
        з = К.зважити_сценарії(f["rows"], None)
        self.assertIsNone(з["weighted_delta_y_t_ha"])
        self.assertEqual(з["state"], "NO_DECLARED_WEIGHTS")


class ЦінаНеМінаєТонн(unittest.TestCase):

    def setUp(self):
        self.м = оракул()["records"][0]
        self.набори = self.м["parameter_sets"]

    def test_без_ціни_ті_самі_тонни_і_гривня_None(self):
        к = К.історичний(self.м, 80000, 75000, self.набори["W"])
        з_ціною = К.гроші(к["delta_y_t_ha"], 8000)
        без_ціни = К.гроші(к["delta_y_t_ha"], None)
        self.assertAlmostEqual(з_ціною["delta_gross_uah_per_ha"], 1200.0,
                               places=6)
        self.assertIsNone(без_ціни["delta_gross_uah_per_ha"])
        self.assertEqual(без_ціни["state"], К.БЕЗ_ЦІНИ)
        # ФІЗИЧНА ВЕЛИЧИНА НЕ ЗМІНИЛАСЬ.
        self.assertAlmostEqual(без_ціни["delta_y_t_ha_is_still_defined"],
                               0.15, places=10)
        self.assertTrue(
            без_ціни["the_physical_quantity_is_unchanged_by_the_price"])

    def test_жодної_чужої_ціни(self):
        г = К.гроші(0.15, None)
        self.assertTrue(г["no_fallback_price_from_another_crop"])
        self.assertTrue(г["same_crop_price_only"])

    def test_гроші_валові_а_не_net(self):
        г = К.гроші(0.15, 8000)
        self.assertTrue(г["is_gross_revenue_change_not_net"])
        self.assertIn("DEC-038", г["why_gross"])


class НульПротиПорожнього(unittest.TestCase):

    def setUp(self):
        self.м = оракул()["records"][0]
        self.набори = self.м["parameter_sets"]

    def test_легітимний_нуль_це_0_0_а_не_None(self):
        к = К.історичний(self.м, 80000, 75000, self.набори["FLAT"])
        self.assertEqual(к["state"], К.ОК)
        self.assertEqual(к["delta_y_t_ha"], 0.0)
        self.assertIsNotNone(к["delta_y_t_ha"])

    def test_відсутня_модель_це_None_а_не_0_0(self):
        к = К.історичний({"shape": "NO_SUCH_SHAPE"}, 80000, 75000, {})
        self.assertIsNone(к["delta_y_t_ha"])
        self.assertNotEqual(к["delta_y_t_ha"], 0.0)
        self.assertEqual(к["state"], "SHAPE_IS_NOT_EXECUTABLE")

    def test_легітимний_нуль_дає_нуль_гривень_а_порожнє_не_дає_нічого(self):
        нуль = К.гроші(0.0, 8000)
        порожнє = К.гроші(None, 8000)
        self.assertEqual(нуль["delta_gross_uah_per_ha"], 0.0)
        self.assertIsNone(порожнє["delta_gross_uah_per_ha"])
        self.assertEqual(порожнє["state"], "NO_DELTA_Y_SO_NO_MONEY")

    def test_неповний_набір_параметрів_названо(self):
        в = К.відгук(self.м, 80000, {"centre_rate": 75000})
        self.assertIsNone(в["value"])
        self.assertEqual(в["state"], "PARAMETER_SET_INCOMPLETE")


class ОпораЙБета(unittest.TestCase):

    def setUp(self):
        self.м = оракул()["records"][0]
        self.набори = self.м["parameter_sets"]

    def test_поза_опорою_це_явний_недопуск(self):
        в = К.відгук(self.м, 500000, self.набори["W"])
        self.assertIsNone(в["value"])
        self.assertEqual(в["state"], К.ПОЗА_ОПОРОЮ)
        self.assertTrue(в["extrapolation_is_an_explicit_refusal"])
        self.assertIn("екстраполювати", в["why"])

    def test_бета_не_з_книжкової_смуги(self):
        в = К.відгук(self.м, 80000, self.набори["W"])
        self.assertTrue(в["beta_is_not_derived_from_a_workbook_band"])
        self.assertTrue(
            в["parameters_came_from_the_registry_not_from_the_workbook"])
        # Коефіцієнти — саме ті, що в наборі, а не середина чи ширина
        # жодної книжкової смуги (72000–82000 → середина 77000, ширина
        # 10000; ні 77000, ні 0.1 тут не з'являються як коефіцієнт).
        self.assertEqual(self.набори["W"]["linear_coefficient"], 0.4)
        self.assertEqual(self.набори["W"]["quadratic_coefficient"], 0.2)

    def test_обидва_кінці_контрасту_на_ТИХ_САМИХ_умовах(self):
        к = К.історичний(self.м, 80000, 75000, self.набори["W"])
        self.assertEqual(к["actual_response"]["model_version"],
                         к["reference_response"]["model_version"])
        self.assertTrue(
            к["this_is_a_model_conditional_counterfactual_not_a_proven_cause"])
        self.assertTrue(
            к["being_inside_a_workbook_band_is_not_a_positive_contribution"])


class ВідносноЙY0(unittest.TestCase):

    def test_знаменник_саме_q_actual(self):
        r = К.масштабувати_відносне(0.98, 1.00, 10.0)
        self.assertAlmostEqual(r["counterfactual_yield_t_ha"],
                               10.0 * 1.00 / 0.98, places=10)
        self.assertAlmostEqual(r["delta_y_t_ha"],
                               10.0 - 10.0 * 1.00 / 0.98, places=10)
        self.assertTrue(r["denominator_is_q_actual"])
        self.assertTrue(r["both_ends_use_one_base_not_two_different_yields"])

    def test_недодатний_знаменник_відхилено(self):
        for q in (0.0, -0.1):
            r = К.масштабувати_відносне(q, 1.0, 10.0)
            self.assertIsNone(r["delta_y_t_ha"])
            self.assertEqual(r["state"], "DENOMINATOR_IS_NOT_POSITIVE")

    def test_порожній_вхід_не_стає_нулем(self):
        r = К.масштабувати_відносне(None, 1.0, 10.0)
        self.assertIsNone(r["delta_y_t_ha"])
        self.assertEqual(r["state"], "MISSING_INPUT")


class Чутливість(unittest.TestCase):

    def setUp(self):
        self.м = оракул()["records"][0]
        self.набори = self.м["parameter_sets"]

    def test_D_k_це_зміна_КОНТРАСТУ_а_не_врожаю(self):
        ч = К.чутливість(self.м, 80000, 75000, [
            {"mechanism": "WEATHER", "E": "W", "E_prime": "D",
             "support": "oracle scenarios"}], self.набори)
        self.assertAlmostEqual(ч["rows"][0]["D_k"], -0.40, places=10)
        self.assertAlmostEqual(ч["rows"][0]["contrast_at_E"], 0.15,
                               places=10)
        self.assertAlmostEqual(ч["rows"][0]["contrast_at_E_prime"], -0.25,
                               places=10)
        self.assertEqual(ч["rows"][0]["direction"], "DECREASES_THE_CONTRAST")

    def test_жоден_ранг_не_множиться_на_ΔY(self):
        ч = К.чутливість(self.м, 80000, 75000, [
            {"mechanism": "WEATHER", "E": "W", "E_prime": "D"}], self.набори)
        self.assertTrue(ч["no_rank_is_multiplied_by_delta_y_or_uah"])
        self.assertTrue(ч["no_rank_is_a_share_of_the_yield_gap"])
        self.assertTrue(ч["full_shapley_or_sobol_is_not_a_closing_gate"])
        # У відповіді немає жодної гривні.
        self.assertNotIn("uah_per_ha", json_keys(ч))

    def test_ознака_поза_моделлю_НЕ_ОЦІНЕНА_а_не_нульова(self):
        ч = К.чутливість(self.м, 80000, 75000, [
            {"mechanism": "SOIL_TEXTURE", "E": "НЕМА", "E_prime": "НЕМА2"}],
            self.набори)
        мех = {м["mechanism"]: м for м in ч["by_mechanism"]}
        self.assertEqual(мех["SOIL_TEXTURE"]["state"], "NOT_EVALUATED")
        self.assertIsNone(мех["SOIL_TEXTURE"]["median_abs_D_k"])
        self.assertIn("НЕ ВСТАНОВЛЕНА",
                      мех["SOIL_TEXTURE"]["why_not_evaluated"])
        self.assertTrue(
            ч["a_feature_outside_the_model_is_not_evaluated_not_zero"])

    def test_нерозділювані_механізми_лишаються_згрупованими(self):
        ч = К.чутливість(self.м, 80000, 75000, [
            {"mechanism": "WEATHER", "E": "W", "E_prime": "D"},
            {"mechanism": "WEATHER", "E": "D", "E_prime": "W"}], self.набори)
        мех = {м["mechanism"]: м for м in ч["by_mechanism"]}
        self.assertEqual(мех["WEATHER"]["pairs"], 2)
        self.assertTrue(ч["inseparable_mechanisms_stay_grouped"])
        self.assertTrue(ч["ties_and_unstable_ranks_are_allowed"])
        self.assertTrue(ч["low_confidence_does_not_shrink_the_effect_itself"])


def json_keys(об):
    """Усі ключі вкладеної структури одним переліком."""
    знайдені = set()
    стек = [об]
    while стек:
        x = стек.pop()
        if isinstance(x, dict):
            знайдені.update(x.keys())
            стек.extend(x.values())
        elif isinstance(x, list):
            стек.extend(x)
    return знайдені


if __name__ == "__main__":
    unittest.main(verbosity=2)
