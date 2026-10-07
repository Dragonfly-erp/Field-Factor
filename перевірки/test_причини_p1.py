# -*- coding: utf-8 -*-
"""Поведінкові сторожі причинного рушія P1.

Кожен тест стереже ОДНУ семантичну межу. Жодна з них не є стилістичною:
усі вони — місця, де продукт міг би збрехати тихо.
"""
import pathlib
import sys
import unittest

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
if str(КОРІНЬ) not in sys.path:
    sys.path.insert(0, str(КОРІНЬ))

from app.core import canonical_registry as R  # noqa: E402
from app.core import evidence_runtime as E  # noqa: E402
from app.core.причинність import вихід as ПВ  # noqa: E402
from app.core.причинність import входи as ПВх  # noqa: E402
from app.core.причинність import зовнішнє as З  # noqa: E402
from app.core.причинність import механізми as М  # noqa: E402
from app.core.причинність import оцінка as О  # noqa: E402

ПОЛЕ, КУЛЬТУРА, СЕЗОН = "SYN-F01", "Пшениця озима", 2023


def конверт(недобір=1.5, еталон=6.0, факт=4.5):
    return {"actual_t_ha": факт, "reference_central_t_ha": еталон,
            "canonical_reference_t_ha": еталон,
            "physical_shortfall_central_t_ha": недобір,
            "physical_shortfall_low_t_ha": недобір,
            "physical_shortfall_high_t_ha": недобір,
            "outperformance_t_ha": 0.0,
            "reference_status": "REFERENCE_ESTABLISHED",
            "reference_basis": "EMPIRICAL_LOCAL_PEER_FRONTIER",
            "reference_profile_id": "SYN::profile", "data_snapshot_id": "SYN",
            "source_schema": "fieldfactor.attainable-reference/v1.6-r6",
            "recomputed_here": False}


def профіль(**зміни):
    """Синтетична ціль із керованими входами. Нічого зайвого не вигадує."""
    базові = {
        М.ВХІД_ПОГОДА_СЕЗОНУ: {"опади_сума_мм": 200.0, "ET0_сума_мм": 500.0,
                               "T_ґрунту_на_посіві": 12.0,
                               "опади_осінь_мм": 60.0,
                               "опади_весна_мм": 200.0,
                               "вологість_ґрунту_середня": 0.3,
                               "дата_посіву": "2022-09-20",
                               "дата_збирання": "2023-07-20",
                               "днів_вегетації": 300},
        М.ВХІД_ЛАБОРАТОРІЯ: {"pH_KCl": 4.8, "P_Bray_норм": 40.0, "K": 90.0,
                             "Mg": 100.0, "S": 6.0, "орг_речовина": 2.0,
                             "ЄКО": 20.0},
        М.ВХІД_ОПЕРАЦІЇ: {"обробіток": ("Оранка",), "P2O5_кг_га": 40.0,
                          "K2O_кг_га": 30.0, "management_source": "journal"},
        М.ВХІД_ДАТА_СІВБИ: 263,
        М.ВХІД_НОРМА_N: 150.0,
        М.ВХІД_РОТАЦІЯ: {"predecessors": [КУЛЬТУРА, КУЛЬТУРА, "Соя"],
                         "same_as_predecessor": True},
        М.ВХІД_ТЕКСТУРА: {"пісок": 30.0, "мул": 45.0, "глина": 25.0},
    }
    базові.update(зміни.pop("входи", {}))
    рік_лабораторії = зміни.pop("рік_лабораторії", 2020)
    входи = {}
    for вид, значення in базові.items():
        if значення is None:
            входи[вид] = ПВх._немає(вид, E.MissingReason.NOT_MEASURED)
            continue
        якщо_лаб = вид == М.ВХІД_ЛАБОРАТОРІЯ
        час, до = ПВх._час_лабораторії(рік_лабораторії,
                                       "%d-09-01" % рік_лабораторії, СЕЗОН)
        входи[вид] = ПВх.Вхід(
            вид, значення, E.DataState.AVAILABLE,
            temporal=(час if якщо_лаб else E.TemporalValidity(
                E.TemporalState.CURRENT_BY_RULE, observed_at=str(СЕЗОН))),
            origin=(E.OriginType.DIRECT_MEASUREMENT if якщо_лаб
                    else E.OriginType.OBSERVED_RECORD),
            detail=({"measured_before_target_season": до,
                     "measured_at": "%d-09-01" % рік_лабораторії,
                     "serves_as_context_only": not до} if якщо_лаб else {}))
    for вид in (М.ВХІД_ФАЗА, М.ВХІД_РЕЛЬЄФ, М.ВХІД_ВІДГУК_ПОЛЯ,
                М.ВХІД_PEER_ВІДГУК, М.ВХІД_ЖУРНАЛ_MOA):
        входи.setdefault(вид, ПВх._немає(вид, E.MissingReason.NOT_MEASURED))
    if базові.get(М.ВХІД_ПОГОДА_СЕЗОНУ):
        входи[М.ВХІД_ФАЗА] = ПВх.Вхід(
            М.ВХІД_ФАЗА, {"from": "2022-09-20", "to": "2023-07-20"},
            E.DataState.AVAILABLE,
            temporal=E.TemporalValidity(E.TemporalState.CURRENT_BY_RULE,
                                        observed_at=str(СЕЗОН)))
    return ПВх.Профіль(ПОЛЕ, КУЛЬТУРА, СЕЗОН, зміни.pop("конверт", конверт()),
                       входи, {}, базові.get(М.ВХІД_ОПЕРАЦІЇ) or {},
                       базові.get(М.ВХІД_ПОГОДА_СЕЗОНУ) or {}, True)


def оцінку(legacy_code, **зміни):
    п = профіль(**зміни)
    за_кодом = {о.механізм.legacy_code: о for о in О.оцінити_ціль(п)}
    return за_кодом[legacy_code], п


class Каталог(unittest.TestCase):
    """Усі 19 legacy-рядків обліковані, і жоден не вдає з себе причину."""

    def test_девʼятнадцять_рядків_обліковано(self):
        c = М.crosswalk()
        self.assertEqual(c["legacy_rows_declared"], 19)
        self.assertEqual(c["legacy_rows_accounted"], 19)
        self.assertEqual(c["lost"], 0)
        self.assertFalse(c["all_nineteen_are_independent_causes"])

    def test_роль_механізму_збігається_з_канонічним_типом(self):
        self.assertTrue(М.перевірити_каталог())
        for м in М.КАТАЛОГ:
            тип = R.get_entity(м.canonical_id).semantic_type
            if м.роль == М.РОЛЬ_ПРИЧИНА:
                self.assertEqual(тип, R.SemanticType.CAUSE, м.legacy_code)
            else:
                self.assertNotEqual(тип, R.SemanticType.CAUSE, м.legacy_code)

    def test_кожен_крок_шляху_стоїть_у_реєстрі(self):
        for м in М.КАТАЛОГ:
            for крок in м.шлях:
                self.assertTrue(R.has_entity(крок), крок)

    def test_t1_і_t2_лишаються_сигналами(self):
        for код in ("Т1", "Т2"):
            м, = М.за_legacy(код)
            self.assertEqual(м.роль, М.РОЛЬ_СИГНАЛ)
            self.assertEqual(R.get_entity(м.canonical_id).semantic_type,
                             R.SemanticType.SIGNAL)

    def test_g2_не_стає_азотним_обмеженням(self):
        м, = М.за_legacy("Г2")
        self.assertNotEqual(м.canonical_id, "cause.nitrogen_limitation")
        self.assertNotIn("cause.nitrogen_limitation", м.шлях)
        self.assertEqual(м.роль, М.РОЛЬ_ПОКАЗНИК)


class СпоживанняНедобору(unittest.TestCase):
    """Фізичний недобір СПОЖИВАЄТЬСЯ, а не перераховується."""

    def test_конверт_береться_з_артефакту_без_перерахунку(self):
        артефакт = {"схема": "fieldfactor.attainable-reference/v1.6-r6",
                    "поля": {ПОЛЕ: {"seasons": [
                        {"crop": КУЛЬТУРА, "season": СЕЗОН,
                         "physical_shortfall_central_t_ha": 1.5,
                         "reference_central_t_ha": 6.0}]}}}
        конверти = ПВх.конверт_з_артефакту(артефакт)
        к = конверти[(ПОЛЕ, КУЛЬТУРА, СЕЗОН)]
        self.assertEqual(к["physical_shortfall_central_t_ha"], 1.5)
        self.assertFalse(к["recomputed_here"])

    def test_шов_не_перераховує_еталона(self):
        о, п = оцінку("Г1")
        запис = ПВ.оцінка_цілі(п, [о])
        self.assertFalse(
            запис["physical_shortfall"]["recomputed_by_cause_engine"])
        self.assertEqual(запис["physical_shortfall"]["central_t_ha"], 1.5)

    def test_відсутнє_не_стає_нулем(self):
        вхід = ПВх._немає(М.ВХІД_ЛАБОРАТОРІЯ, E.MissingReason.NOT_MEASURED)
        self.assertIsNone(вхід.value)
        self.assertFalse(вхід.є)
        self.assertEqual(вхід.data_state, E.DataState.NOT_MEASURED)
        # Невідома величина без причини не будується взагалі.
        with self.assertRaises(E.InvalidEvidenceState):
            E.NumericValue(None, None)


class МежіСемантики(unittest.TestCase):
    """Вимір ≠ стан ≠ причина ≠ ефект ≠ гроші."""

    def test_експозиція_не_є_причиною(self):
        о, _ = оцінку("П4")
        self.assertEqual(R.get_entity(о.механізм.canonical_id).semantic_type,
                         R.SemanticType.EXPOSURE)
        self.assertFalse(о.придатний_до_грошей)
        self.assertEqual(о.як_словник()["not_eligible_reason"],
                         "INDICATOR_ONLY_NEVER_OWNS_CAUSAL_EFFECT")

    def test_вимір_ph_не_є_грошима_за_кислотність(self):
        о, _ = оцінку("Г1")
        с = о.як_словник()
        self.assertEqual(с["state_assessment"], О.СТАН_ВИРАЖЕНИЙ)
        self.assertEqual(с["observed_indicators"]["indicator.ph_kcl"], 4.8)
        # Стан виражений, але це НЕ гривня й не локальний вимір ефекту.
        self.assertFalse(с["money_booked_here"])
        self.assertFalse(с["is_local_measurement"])
        self.assertIn("does not by itself prove a historical yield loss",
                      " ".join(с["notes"]))

    def test_асоціація_не_стає_локальною_ідентифікацією(self):
        о, _ = оцінку("П3")
        с = о.як_словник()
        self.assertNotEqual(с["effect_state"],
                            E.EffectEvidenceClass.LOCAL_IDENTIFIED)
        for сигнал in с["diagnostic_signals"]:
            self.assertEqual(сигнал["origin_type"],
                             E.OriginType.LOCAL_ASSOCIATION)
            self.assertFalse(сигнал["promotes_to_local_identified"])

    def test_сигнал_атрибуції_не_отримує(self):
        for код in ("Т1", "Т2"):
            о, _ = оцінку(код)
            self.assertFalse(о.придатний_до_грошей)
            self.assertEqual(о.як_словник()["not_eligible_reason"],
                             "SIGNAL_ONLY_NEVER_OWNS_CAUSAL_EFFECT")

    def test_порушення_правила_не_є_ефектом_автоматично(self):
        о, _ = оцінку("Т3")
        с = о.як_словник()
        self.assertEqual(с["state_assessment"], О.СТАН_ВИРАЖЕНИЙ)
        self.assertIn("does not by itself establish a historical effect",
                      " ".join(с["notes"]))
        # Порушення може дати перенесений ефект, але ніколи не локальний.
        self.assertNotEqual(с["effect_state"],
                            E.EffectEvidenceClass.LOCAL_IDENTIFIED)

    def test_норма_азоту_не_перетворюється_на_причину(self):
        о, _ = оцінку("Г2")
        с = о.як_словник()
        self.assertEqual(с["cause_id"], "violation.nitrogen_rate_rule")
        self.assertNotEqual(с["cause_id"], "cause.nitrogen_limitation")
        self.assertEqual(с["effect_state"],
                         E.EffectEvidenceClass.NOT_APPLICABLE)
        self.assertFalse(с["attribution_eligible"])


class ЧасоваПравда(unittest.TestCase):
    """Пізніший вимір не стає виміряним історичним станом."""

    def test_пізніша_проба_лишається_контекстом(self):
        о, _ = оцінку("Г1", рік_лабораторії=2026)
        с = о.як_словник()
        self.assertFalse(
            с["observed_indicators"]["measured_before_target_season"])
        self.assertIn("serves as CONTEXT for this season", " ".join(с["notes"]))
        self.assertEqual(с["transferability_state"],
                         E.TransferabilityState.LIMITED_TRANSFER)
        self.assertFalse(с["attribution_eligible"])

    def test_раніша_проба_є_історичним_станом(self):
        о, _ = оцінку("Г1", рік_лабораторії=2020)
        с = о.як_словник()
        self.assertTrue(
            с["observed_indicators"]["measured_before_target_season"])
        self.assertEqual(с["transferability_state"],
                         E.TransferabilityState.ACCEPTABLE_TRANSFER)


class КласиЕфекту(unittest.TestCase):
    """Локальне й перенесене лишаються видимо різними."""

    def test_перенесене_видно_як_перенесене(self):
        о, _ = оцінку("Г1", рік_лабораторії=2020)
        с = о.як_словник()
        self.assertEqual(с["effect_state"],
                         E.EffectEvidenceClass.TRANSFERRED_EXTERNAL)
        self.assertFalse(с["is_local_measurement"])
        пров = с["provenance"]["external_effect"]
        self.assertTrue(пров["source_id"])
        self.assertTrue(пров["applicability"])
        self.assertTrue(пров["assumptions"])
        self.assertFalse(пров["is_local_measurement"])
        self.assertFalse(пров["owner_approved"])

    def test_локальної_ідентифікації_рушій_не_видає(self):
        """У P1 її взяти нізвідки: дослідів господарство не закладало."""
        for м in М.КАТАЛОГ:
            о, _ = оцінку(м.legacy_code)
            self.assertNotEqual(о.effect_class,
                                E.EffectEvidenceClass.LOCAL_IDENTIFIED,
                                м.legacy_code)

    def test_ефект_має_право_лишитись_невідомим(self):
        # Експозиція ВИРАЖЕНА (холодний ґрунт), але зовнішньої норми ефекту
        # для неї бібліотека не має. Це і є `EXPOSURE_KNOWN_EFFECT_UNKNOWN`.
        холодно = {"опади_сума_мм": 200.0, "ET0_сума_мм": 500.0,
                   "T_ґрунту_на_посіві": 5.0, "опади_осінь_мм": 60.0,
                   "опади_весна_мм": 200.0, "вологість_ґрунту_середня": 0.3,
                   "дата_посіву": "2022-09-20", "дата_збирання": "2023-07-20",
                   "днів_вегетації": 300}
        о, _ = оцінку("П1", входи={М.ВХІД_ПОГОДА_СЕЗОНУ: холодно})
        self.assertEqual(о.стан, О.СТАН_ВИРАЖЕНИЙ)
        с = о.як_словник()
        self.assertEqual(с["effect_state"],
                         E.EffectEvidenceClass.UNKNOWN_EFFECT)
        self.assertEqual(с["missing_reason"],
                         E.MissingReason.EXPOSURE_KNOWN_EFFECT_UNKNOWN)

    def test_перенесений_ефект_вимагає_локальної_експозиції(self):
        with self.assertRaises(E.InvalidEvidenceState):
            З.ефект("cause.water_stress", "",
                    E.TransferabilityState.ACCEPTABLE_TRANSFER)


class ВідсутніВходи(unittest.TestCase):
    """Брак даних дає NOT TESTABLE, а не хибну відповідь."""

    def test_без_дати_сівби_механізм_не_перевіряється(self):
        о, _ = оцінку("П1", входи={М.ВХІД_ДАТА_СІВБИ: None})
        с = о.як_словник()
        self.assertEqual(с["state_assessment"], О.НЕ_ПЕРЕВІРЯЄТЬСЯ)
        self.assertIn(М.ВХІД_ДАТА_СІВБИ, с["missing_inputs"])
        self.assertEqual(с["effect_state"],
                         E.EffectEvidenceClass.UNKNOWN_EFFECT)
        self.assertFalse(с["attribution_eligible"])

    def test_без_норми_азоту_механізм_не_перевіряється(self):
        о, _ = оцінку("Г2", входи={М.ВХІД_НОРМА_N: None})
        self.assertEqual(о.як_словник()["state_assessment"],
                         О.НЕ_ПЕРЕВІРЯЄТЬСЯ)

    def test_без_журналу_операцій_технологія_не_перевіряється(self):
        о, _ = оцінку("Т7", входи={М.ВХІД_ОПЕРАЦІЇ: None})
        с = о.як_словник()
        self.assertEqual(с["state_assessment"], О.НЕ_ПЕРЕВІРЯЄТЬСЯ)
        self.assertIn(М.ВХІД_ОПЕРАЦІЇ, с["missing_inputs"])
        # «Не перевіряється» — це не «порушення відсутнє».
        self.assertNotEqual(с["state_assessment"], О.СТАН_ВІДСУТНІЙ)

    def test_вода_не_вимагає_операцій(self):
        о, _ = оцінку("П3", входи={М.ВХІД_ОПЕРАЦІЇ: None})
        self.assertNotEqual(о.як_словник()["state_assessment"],
                            О.НЕ_ПЕРЕВІРЯЄТЬСЯ)


class Залишок(unittest.TestCase):
    """Непояснене валідне; сума ефектів недобору не дорівнює."""

    def test_причини_не_нормалізуються_до_недобору(self):
        п = профіль()
        оцінки = О.оцінити_ціль(п)
        запис = ПВ.оцінка_цілі(п, оцінки)
        self.assertFalse(запис["unexplained"]["effects_sum_to_shortfall"])
        self.assertFalse(
            запис["unexplained"]["causes_normalised_to_100_percent"])
        self.assertTrue(запис["unexplained"]["unattributed_is_valid"])
        for о in запис["cause_assessments"]:
            self.assertFalse(о["effects_normalised_to_shortfall"])
            if о["effect_range"]:
                self.assertFalse(о["effect_range"]["capped_to_shortfall"])

    def test_непояснене_може_лишитись_більшістю(self):
        п = профіль(конверт=конверт(недобір=3.0))
        запис = ПВ.оцінка_цілі(п, О.оцінити_ціль(п))
        self.assertIn(запис["unexplained"]["state"],
                      (ПВ.ЗАЛИШОК_Є, ПВ.ЗАЛИШОК_НЕВІДОМИЙ))
        self.assertFalse(запис["unexplained"]["quantified_here"])

    def test_грошей_у_p1_немає(self):
        п = профіль()
        запис = ПВ.оцінка_цілі(п, О.оцінити_ціль(п))
        self.assertFalse(запис["money_present"])
        self.assertFalse(запис["currency_present"])
        текст = str(запис)
        for слово in ("UAH", "грн", "₴"):
            self.assertNotIn(слово, текст)


class Каскади(unittest.TestCase):
    """Підготовка проти подвійного рахунку — тожсамість, не згортання."""

    def test_кислотність_веде_до_фосфору(self):
        м, = М.за_legacy("Г1")
        self.assertIn("cause.phosphorus_limitation", м.каскад_до)
        p, = М.за_legacy("Г3")
        self.assertIn("cause.soil_acidity_constraint", p.каскад_від)

    def test_органіка_веде_до_води(self):
        м, = М.за_legacy("Г7")
        self.assertIn("cause.water_stress", м.каскад_до)

    def test_ребро_каскаду_не_обіцяє_незалежних_втрат(self):
        п = профіль()
        запис = ПВ.оцінка_цілі(п, О.оцінити_ціль(п))
        self.assertTrue(запис["cascade_edges"])
        for р in запис["cascade_edges"]:
            self.assertFalse(р["independent_losses"])
            self.assertFalse(р["resolved_here"])
            self.assertTrue(р["upstream_claim_id"])

    def test_тожсамість_claim_стабільна(self):
        перша, _ = оцінку("Г1")
        друга, _ = оцінку("Г1")
        self.assertEqual(перша.claim_id, друга.claim_id)
        self.assertIn(ПОЛЕ, перша.claim_id)
        self.assertIn("cause.soil_acidity_constraint", перша.claim_id)
        інша, _ = оцінку("Г3")
        self.assertNotEqual(перша.claim_id, інша.claim_id)



class КанонічніClaims(unittest.TestCase):
    """Вихід мусить бути контрактно ВАЛІДНИМ, а не лише контрактної форми."""

    def claims(self, **зміни):
        from app.core.причинність import claims as ПК
        п = профіль(**зміни)
        набір = ПК.побудувати(п, О.оцінити_ціль(п), "SYN-RUN")
        return набір, ПК.перевірити(набір), ПК

    def test_набір_проходить_валідацію_рантайму(self):
        набір, проблеми, _ = self.claims()
        self.assertTrue(набір)
        self.assertEqual(list(проблеми), [])

    def test_ланцюг_показник_стан_причина(self):
        from app.core import canonical_registry as RR
        набір, _, ПК = self.claims()
        за_ід = {c.claim_id: c for c in набір}
        ефекти = [c for c in набір
                  if RR.get_entity(c.canonical_id).semantic_type == "CAUSE"]
        self.assertTrue(ефекти)
        for c in ефекти:
            # Ефект не висить у повітрі: у нього є названий батько.
            self.assertTrue(c.input_claim_ids, c.claim_id)
            для_батька = за_ід[c.input_claim_ids[0]]
            self.assertNotEqual(
                RR.get_entity(для_батька.canonical_id).semantic_type, "CAUSE")

    def test_один_причинний_вузол_одна_первинна_оцінка(self):
        from app.core import canonical_claims as CC
        набір, _, _ = self.claims()
        придатні = {}
        for c in набір:
            if not CC.claim_permits_cause_money(c):
                continue
            ключ = (c.canonical_id, c.subject_id, c.grain, c.effect_scope)
            придатні.setdefault(ключ, []).append(c.claim_id)
        for ключ, ід in придатні.items():
            self.assertEqual(len(ід), 1, "%s → %s" % (ключ, ід))

    def test_підтверджувальний_рядок_другого_ефекту_не_дає(self):
        о, _ = оцінку("П5")
        м, = М.за_legacy("П5")
        self.assertFalse(м.первинний)
        self.assertIsNone(о.як_словник()["effect_estimate"])
        self.assertEqual(о.як_словник()["effect_state"],
                         E.EffectEvidenceClass.UNKNOWN_EFFECT)
        self.assertIn("carried by the primary row",
                      " ".join(о.як_словник()["notes"]))

    def test_без_канонічної_експозиції_атрибуції_немає(self):
        """Ротація йде лише через порушення — ефекту в P1 вона не отримує."""
        м, = М.за_legacy("Т3")
        self.assertFalse(м.має_канонічну_експозицію)
        о, _ = оцінку("Т3")
        с = о.як_словник()
        self.assertEqual(с["state_assessment"], О.СТАН_ВИРАЖЕНИЙ)
        self.assertEqual(с["effect_state"],
                         E.EffectEvidenceClass.UNKNOWN_EFFECT)
        self.assertFalse(с["attribution_eligible"])
        self.assertIn("routes", " ".join(с["notes"]))

    def test_порушення_не_стає_експозицією(self):
        from app.core import canonical_registry as RR
        набір, _, _ = self.claims()
        за_ід = {c.claim_id: c for c in набір}
        for c in набір:
            for ід in c.exposure_claim_ids:
                тип = RR.get_entity(за_ід[ід].canonical_id).semantic_type
                self.assertIn(тип, ("EXPOSURE", "STATE", "CONDITION"))

    def test_невідоме_число_не_має_амплітуди(self):
        набір, _, _ = self.claims()
        невідомі = [c for c in набір if not c.value.is_known]
        self.assertTrue(невідомі)
        for c in невідомі:
            self.assertIsNotNone(c.missing_reason)
            with self.assertRaises(E.UnknownValueError):
                _ = c.value.amount


class ІзоляціяLegacy(unittest.TestCase):
    """Старі модулі канонічного виходу не живлять."""

    def test_жоден_модуль_не_імпортує_legacy(self):
        тека = КОРІНЬ / "app" / "core" / "причинність"
        for файл in тека.glob("*.py"):
            текст = файл.read_text(encoding="utf-8")
            for рядок in текст.splitlines():
                голий = рядок.strip()
                if голий.startswith(("import ", "from ")):
                    self.assertNotIn("причини", голий, файл.name)
                    self.assertNotIn("атрибуція_сил", голий, файл.name)

    def test_трьох_сил_без_залишку_в_каталозі_немає(self):
        спец = М.специфікація()
        self.assertNotIn("погода", str(спец))
        self.assertNotIn("технологія", str(спец))
        self.assertFalse(спец["every_mechanism_must_answer_positively"])
        self.assertFalse(спец["missing_input_becomes_zero"])

    def test_старі_вісімдесят_відсотків_не_входять(self):
        п = профіль()
        запис = ПВ.оцінка_цілі(п, О.оцінити_ціль(п))
        self.assertEqual(запис["physical_shortfall"]["reference_basis"],
                         "EMPIRICAL_LOCAL_PEER_FRONTIER")
        self.assertNotIn("0.8", str(запис["physical_shortfall"]))
        self.assertNotIn("legacy", str(запис["physical_shortfall"]).lower())

    def test_екран_02_цим_кроком_не_чіпається(self):
        тека = КОРІНЬ / "app" / "core" / "причинність"
        for файл in тека.glob("*.py"):
            текст = файл.read_text(encoding="utf-8")
            self.assertNotIn("screen_02", текст, файл.name)
            self.assertNotIn("groups.когорта", текст, файл.name)


if __name__ == "__main__":
    unittest.main(verbosity=2)
