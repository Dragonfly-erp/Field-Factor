# -*- coding: utf-8 -*-
"""ЧИТАЧ СИГНАЛУ · чи повний машиночитний сигнал D1 без екранного тексту.

Координатор просив довести, що поле-сезонний payload D1 несе ЦІЛИЙ
діагностичний сигнал для майбутніх споживачів Planning — без зворотного
розбору екранного тексту й без другого авторитету.

ЦЕЙ ТЕСТ НЕ ВМИКАЄ ЖОДНОГО ВИРІШУВАЧА. Він лише серіалізує payload і
читає його так, як читав би гіпотетичний майбутній планувальник: за
ключами, а не за словами. Жодного Rotation, Nutrition, Protection чи
Tillage тут не викликається й не імітується.
"""
import json
import pathlib
import sys
import unittest

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
if str(КОРІНЬ) not in sys.path:
    sys.path.insert(0, str(КОРІНЬ))

from app.core.напрями import гібрид_d1 as Г       # noqa: E402
from app.core.напрями import наука as Н          # noqa: E402
from app.core.напрями import оцінювачі as ОЦ     # noqa: E402


def _синтетика():
    """Payload напряму D1 з синтетичного господарства, без приватних даних."""
    import importlib.util
    шлях = КОРІНЬ / "перевірки" / "d1_гібрид_норма.py"
    spec = importlib.util.spec_from_file_location("ff_d1_синт", шлях)
    модуль = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(модуль)
    return модуль


class ЧитачСигналу(unittest.TestCase):
    """Читає СЕРІАЛІЗОВАНИЙ payload, як зробив би майбутній споживач."""

    @classmethod
    def setUpClass(cls):
        синт = _синтетика()
        ціль = синт.ціль(синт.ПОЛІССЯ, "PL-01")
        cls.оцінка = ОЦ.гібрид(ціль, синт.згорток(синт.ПОЛІССЯ))
        payload = cls.оцінка.як_словник() if hasattr(
            cls.оцінка, "як_словник") else cls.оцінка.__dict__
        # СЕРІАЛІЗАЦІЯ Й ЗВОРОТНЕ ЧИТАННЯ: читач отримує JSON, не обʼєкт.
        cls.сигнал = json.loads(json.dumps(payload, ensure_ascii=False,
                                           default=str))

    # ── ОСОБИСТІСТЬ СТАБІЛЬНА ────────────────────────────────────────
    def test_особистість_читається_ключами(self):
        """Канонічне поле, культура й сезон — ключами, не текстом."""
        for ключ in ("canonical_field_id", "crop", "season"):
            self.assertIn(ключ, self.сигнал, ключ)
            self.assertIsNotNone(self.сигнал[ключ], ключ)
        self.assertEqual(self.сигнал["assessment_scope"], "FIELD_CROP_SEASON")

    def test_версії_методу_й_джерела_присутні(self):
        self.assertTrue(self.сигнал.get("method_version"))
        self.assertTrue(self.сигнал.get("source_version"))

    # ── ФАКТ НОРМИ З ОРИГІНАЛЬНОЮ ОСНОВОЮ ───────────────────────────
    def test_факт_норми_несе_оригінальну_основу_й_джерело(self):
        факт = (self.сигнал.get("component_assessments") or {}).get(
            "recorded_rate_fact")
        self.assertIsNotNone(факт)
        for ключ in ("recorded_value", "original_unit_class",
                     "original_unit_text_as_written", "source",
                     "evidence_level"):
            self.assertIn(ключ, факт, ключ)
        self.assertTrue(факт["sown_is_not_established_stand"])
        self.assertTrue(факт["mass_is_not_a_seed_count"])
        self.assertFalse(факт["thousand_seed_weight_recorded"])
        self.assertFalse(факт["germination_recorded"])
        self.assertEqual(факт["source"], "FARM_OPERATION_JOURNAL")

    # ── ПОВНА РОЗРІДЖЕНА 2×2 ────────────────────────────────────────
    def test_усі_чотири_клітини_читаються_без_екранного_тексту(self):
        м = (self.сигнал.get("component_assessments") or {}).get(
            "rate_bipolar_2x2")
        self.assertIsNotNone(м)
        for полюс in ("past", "future"):
            self.assertIn(полюс, м)
            for походження in ("INTERNAL_FARM_EVIDENCE",
                               "EXTERNAL_LIBRARY_EVIDENCE"):
                к = м[полюс][походження]
                # Кожна клітина сама себе описує.
                for ключ in ("origin_type", "pole", "signed_t_ha",
                             "signed_uah_per_ha", "state", "evidence_class",
                             "evidence_strength", "transferability",
                             "applicability", "grain", "model_version",
                             "price_gate_state"):
                    self.assertIn(ключ, к, "%s/%s/%s" % (полюс, походження,
                                                         ключ))
                # Порожня клітина несе НАЗВАНУ причину, а не тишу.
                if к["signed_t_ha"] is None:
                    self.assertTrue(
                        к.get("why_absent")
                        or к.get("why_the_expert_model_did_not_fill_this_"
                                 "cell"),
                        "%s/%s" % (полюс, походження))
                self.assertTrue(
                    к["no_number_means_a_named_reason_never_a_zero"])
                self.assertTrue(к["origin_does_not_set_the_strength"])

    def test_жодного_сумування_в_сигналі(self):
        м = (self.сигнал.get("component_assessments") or {}).get(
            "rate_bipolar_2x2")
        self.assertFalse(м["cells_are_summable"])
        self.assertFalse(м["poles_are_summable"])
        self.assertFalse(м["origins_are_summable"])
        self.assertFalse(м["averaged"])
        self.assertTrue(м["why_not_summable"])

    def test_механізм_асоціація_й_експертна_модель_розрізнені(self):
        """Три різні речі мусять мати три різні імені в сигналі."""
        класи = set()
        м = (self.сигнал.get("component_assessments") or {}).get(
            "rate_bipolar_2x2")
        for полюс in ("past", "future"):
            for к in м[полюс].values():
                if к.get("evidence_class"):
                    класи.add(к["evidence_class"])
        # Кожен клас, що зʼявився, мусить бути з оголошеного словника.
        дозволені = set(Г.ПОРЯДОК_КЛАСІВ) | {Н.ЕКСПЕРТНА_МОДЕЛЬ,
                                             "MODELLED_OR_TRANSFERRED"}
        self.assertTrue(класи.issubset(дозволені), класи)

    # ── ЕКСПЕРТНИЙ ПРОВЕНАНС ────────────────────────────────────────
    def test_експертний_провенанс_повний_у_сигналі(self):
        e = (self.сигнал.get("component_assessments") or {}).get(
            "rate_expert_response")
        self.assertIsNotNone(e)
        for ключ in ("state", "model_id", "model_version",
                     "evidence_strength", "uncertainty_kind",
                     "client_label_uk", "is_an_expert_model_not_a_measurement",
                     "is_a_historical_proven_cause", "is_a_p2_booking",
                     "is_a_seeder_prescription", "transfer_limits",
                     "source_anchors", "indicative_band"):
            self.assertIn(ключ, e, ключ)
        self.assertFalse(e["is_a_historical_proven_cause"])
        self.assertFalse(e["is_a_p2_booking"])
        self.assertFalse(e["is_a_seeder_prescription"])

    # ── ДІЯ · КАНДИДАТ, А НЕ РІШЕННЯ ────────────────────────────────
    def test_дія_норми_має_канонічний_ід_і_готовність(self):
        дії = {д["action_id"]: д for д in self.сигнал.get(
            "possible_actions") or ()}
        self.assertIn("action.adjust_seeding_rate", дії)
        д = дії["action.adjust_seeding_rate"]
        self.assertEqual(sorted(д["planning_readiness"]),
                         sorted([ОЦ.НЕ_ОБРАНО, ОЦ.НЕ_ПРИПИС]))
        self.assertFalse(д["is_selected_by_any_planner"])
        self.assertFalse(д["is_an_executable_prescription"])
        self.assertFalse(д["is_a_confirmed_recommendation"])
        self.assertTrue(д["consumer_must_not_treat_this_as_a_decision"])
        self.assertTrue(д["why_not_executable"])

    def test_жодного_другого_авторитету_в_сигналі(self):
        """Ід дій канонічні, і нового реєстру тут не зʼявилось."""
        for д in self.сигнал.get("possible_actions") or ():
            self.assertTrue(str(д["action_id"]).startswith("action."))

    # ── РИЗИКИ, ОБМЕЖЕННЯ Й НАЗВАНІ НУЛІ ────────────────────────────
    def test_ризики_обмеження_й_причини_відсутності_читаються(self):
        for ключ in ("missing_inputs", "missing_model_reasons",
                     "production_risk", "response_applicability",
                     "transferability", "temporal_validity"):
            self.assertIn(ключ, self.сигнал, ключ)
        for запис in self.сигнал.get("unknown_evidence") or ():
            self.assertTrue(запис.get("what"))

    def test_перетини_оголошені(self):
        """Перетини живуть у записі ефекту, і це теж частина сигналу."""
        ефекти = self.сигнал.get("effect_estimates") or []
        self.assertTrue(ефекти)
        self.assertIn("overlaps", ефекти[0])

    def test_покриття_й_невизначеність_присутні(self):
        кількості = self.сигнал.get("quantities") or {}
        self.assertTrue(кількості)
        # Кожна кількість сама каже свій стан і рівень доказу.
        for імʼя, значення in кількості.items():
            if isinstance(значення, dict) and "status" in значення:
                self.assertIn("evidence_level", значення, імʼя)

    # ── СИГНАЛ НЕ ЗАЛЕЖИТЬ ВІД ВИБОРУ В ІНТЕРФЕЙСІ ──────────────────
    def test_сигнал_серіалізується_без_втрат(self):
        """Повторна серіалізація нічого не губить і не додає."""
        знову = json.loads(json.dumps(self.сигнал, ensure_ascii=False,
                                      default=str))
        self.assertEqual(знову, self.сигнал)

    def test_читач_не_мусить_розбирати_екранний_текст(self):
        """Ключові числа лежать числами, а не всередині речень."""
        м = (self.сигнал.get("component_assessments") or {}).get(
            "rate_bipolar_2x2")
        for полюс in ("past", "future"):
            for к in м[полюс].values():
                if к["signed_t_ha"] is not None:
                    self.assertIsInstance(к["signed_t_ha"], (int, float))
                if к["signed_uah_per_ha"] is not None:
                    # Гроші — рядок десяткового вигляду, і він парситься.
                    float(к["signed_uah_per_ha"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
