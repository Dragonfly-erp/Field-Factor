# -*- coding: utf-8 -*-
"""Збирач не рахує — він переписує вже пораховане з провенансом.

Перевіряється: походження й довіра беруться з виробника; відсутній
названий вхід стає атомом «невідомо», а не нулем; діагностичний ефект
стає перенесеною діагностикою, не бронею; клітина D1 без числа несе
причину; картка компаса дає атоми зі своєю літерою довіри; знаменник
по родинах рахує відоме й невідоме окремо. Дані синтетичні.
"""
import os
import sys
import unittest

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if КОРІНЬ not in sys.path:
    sys.path.insert(0, КОРІНЬ)

from app.core.атоми import збирач as З, контракт as К  # noqa: E402
from перевірки.test_атоми_полиці import payload, напрям, сезон, КЛЮЧІ  # noqa: E402


def _за(зіб, назва_частина, родина=None):
    return [а for а in зіб["atoms"] if назва_частина in а["name"] and (родина is None or а["family"] == родина)]


class ПоходженняЙДовіра(unittest.TestCase):
    def setUp(self):
        self.зіб = З.зібрати(payload())

    def test_фактичний_урожай_записано_з_довірою_B(self):
        а = _за(self.зіб, "фактичний урожай", "урожайність")
        self.assertTrue(а)
        self.assertEqual(а[0]["origin"], К.ЗАПИСАНО)
        self.assertEqual(а[0]["confidence"], "B")
        self.assertEqual(а[0]["value"], 3.1)

    def test_виміряне_значення_доказу_стає_атомом_із_джерелом(self):
        а = _за(self.зіб, "indicator.soil_phosphorus", "хімія")
        self.assertTrue(а)
        self.assertEqual(а[0]["value"], 8.0)
        self.assertTrue(а[0]["source"])

    def test_відсутній_вхід_це_невідомий_атом_а_не_нуль(self):
        а = _за(self.зіб, "щільність ґрунту", "склад")
        self.assertTrue(а)
        self.assertEqual(а[0]["state"], К.НЕВІДОМО)
        self.assertIsNone(а[0]["value"])
        self.assertEqual(а[0]["confidence"], "D")

    def test_похідна_водна_величина_це_модель(self):
        а = _за(self.зіб, "critical_phase_eta_etc", "погода")
        self.assertTrue(а)
        self.assertEqual(а[0]["origin"], К.МОДЕЛЬ)

    def test_знаменник_рахує_відоме_й_невідоме_окремо(self):
        з = self.зіб["denominator"]
        self.assertGreaterEqual(з["склад"]["unknown"], 1)
        self.assertGreaterEqual(з["хімія"]["known"], 1)
        self.assertFalse(self.зіб["atoms_are_summable"])


class ҐрунтНаЗону(unittest.TestCase):
    """F3: аналіз ґрунту — атом на зону за датою відбору, не за сезоном."""

    def test_зонові_атоми_з_протоколом_і_без_сезону(self):
        рядки = [{"zone_id": "П_Z1", "field_id": "П", "протокол": "77/1", "дата_відбору": "2026-08-12",
                  "pH_KCl": 5.4, "P_Bray_норм": 28.0, "P_method": "Olsen→Bray", "K": None},
                 {"zone_id": "П_Z2", "field_id": "П", "протокол": "77/1", "дата_відбору": "2026-08-12", "pH_KCl": 6.1}]
        зіб = З.зібрати(payload(), рядки_ґрунту=рядки)
        зонові = [а for а in зіб["atoms"] if а["address"]["zone"]]
        self.assertEqual({а["address"]["zone"] for а in зонові}, {"П_Z1", "П_Z2"})
        self.assertTrue(all(а["address"]["harvest_season"] is None for а in зонові))
        ph = next(а for а in зонові if а["name"] == "measured · pH_KCl" and а["address"]["zone"] == "П_Z1")
        self.assertEqual((ph["value"], ph["origin"], ph["unit"]), (5.4, К.ВИМІРЯНО, "од. pH"))
        self.assertIn("77/1", ph["source"])
        self.assertEqual(ph["address"]["temporal_view"], "дата відбору 2026-08-12")
        k = next(а for а in зонові if а["name"] == "measured · K")
        self.assertEqual(k["state"], К.НЕВІДОМО, "порожній вимір — невідомо, не нуль")
        p = next(а for а in зонові if а["name"] == "measured · P_Bray_норм")
        self.assertEqual(p["method"], "Olsen→Bray")
        # ДП-96: фосфор, зведений з Olsen до Bray, — перерахунок, не вимір; довіра як у виміру.
        self.assertEqual((p["origin"], p["confidence"]), (К.ПЕРЕРАХОВАНО, "B"))
        self.assertEqual(К.ПОХОДЖЕННЯ_ПІДПИС[p["origin"]], "перераховано з виміру іншого методу")

    def test_перерахований_фосфор_посилається_на_вимір_olsen(self):
        рядки = [{"zone_id": "П_Z1", "field_id": "П", "протокол": "77/1", "дата_відбору": "2026-08-12",
                  "P_Olsen": 20.0, "P_Bray_норм": 28.0, "P_method": "Olsen→Bray"}]
        атоми = З.зібрати(payload(), рядки_ґрунту=рядки)["atoms"]
        olsen = next(а for а in атоми if а["name"] == "measured · P_Olsen")
        p = next(а for а in атоми if а["name"] == "measured · P_Bray_норм")
        self.assertEqual(olsen["origin"], К.ВИМІРЯНО, "лабораторний Olsen лишається виміром")
        self.assertIn(olsen["id"], p["note"])
        self.assertIn("× 1,4", p["note"])

    def test_фосфор_bray_виміряний_лишається_виміром(self):
        рядки = [{"zone_id": "П_Z1", "field_id": "П", "протокол": "77/1", "дата_відбору": "2026-08-12",
                  "P_Bray_норм": 41.0, "P_Bray": 41.0, "P_method": "Bray"}]
        атоми = З.зібрати(payload(), рядки_ґрунту=рядки)["atoms"]
        p = next(а for а in атоми if а["name"] == "measured · P_Bray_норм")
        self.assertEqual(p["origin"], К.ВИМІРЯНО)

    def test_без_рядків_зонових_атомів_немає(self):
        self.assertFalse([а for а in З.зібрати(payload())["atoms"] if а["address"]["zone"]])


class ПогодаСезону(unittest.TestCase):
    """F5: погода поле-сезону — атоми CONTEXT з метеоточкою; урожай знає свою погоду."""

    РЯДКИ = [{"field_id": "П1", "рік": 2025, "культура": "К", "метеоточка_id": "WX-1", "дата_посіву": "2025-04-25",
              "дата_збирання": "2025-09-20", "джерело_вікна": "факт", "вікно_підозріле": "ні",
              "опади_сума_мм": 310.5, "дефіцит_вологи_мм": None},
             {"field_id": "П1", "рік": 2024, "культура": "К", "метеоточка_id": "WX-1",
              "вікно_підозріле": "так", "опади_сума_мм": 999.0}]

    def setUp(self):
        self.зіб = З.зібрати(payload(), рядки_погоди=self.РЯДКИ)
        self.погода = [а for а in self.зіб["atoms"] if а["name"].startswith("сезон ·")]

    def test_атоми_з_метеоточкою_і_довірою_моделі(self):
        опади = next(а for а in self.погода if а["name"] == "сезон · опади_сума_мм")
        self.assertEqual((опади["value"], опади["family"], опади["origin"]), (310.5, "погода", К.МОДЕЛЬ))
        self.assertEqual(опади["confidence"], "C")
        self.assertEqual(опади["address"]["weather_point"], "WX-1")
        self.assertEqual(опади["address"]["harvest_season"], 2025)
        дефіцит = next(а for а in self.погода if а["name"] == "сезон · дефіцит_вологи_мм")
        self.assertEqual(дефіцит["state"], К.НЕВІДОМО, "порожня величина — невідомо, не нуль")

    def test_підозріле_вікно_не_стає_погодою(self):
        self.assertFalse([а for а in self.погода if а["address"]["harvest_season"] == 2024])

    def test_урожай_посилається_на_погоду_свого_сезону(self):
        урожай = [а for а in self.зіб["atoms"] if а["family"] == "урожайність"
                  and а["address"]["harvest_season"] == 2025]
        ід = {а["id"] for а in self.погода}
        self.assertTrue(урожай and all(set(а.get("weather_context_atom_ids") or []) <= ід
                                       and а.get("weather_context_atom_ids") for а in урожай))
        інший = [а for а in self.зіб["atoms"] if а["family"] == "урожайність" and а["address"]["harvest_season"] == 2024]
        self.assertTrue(all(not а.get("weather_context_atom_ids") for а in інший))


class СувораАтрибуція(unittest.TestCase):
    """Гілка суворої історичної атрибуції P2 (20.10.2026 падала TypeError на справжньому перерахунку)."""

    def test_сувора_бронь_стає_тлумаченням(self):
        п = payload()
        н = п["seasons"][0]["directions"][0]
        н["strict_historical_attributions"] = [{"cause_id": "cause.phosphorus_limitation",
                                               "booked_uah_per_ha": -1200.0, "booked_t_ha": -0.3}]
        зіб = З.зібрати(п)
        сувора = [т for т in зіб["interpretations"] if "сувора бронь" in str(т.get("condition"))]
        self.assertEqual(len(сувора), 1)
        self.assertEqual(сувора[0]["uah_per_ha"], -1200.0)


class ГрошіНеПідміняються(unittest.TestCase):
    def setUp(self):
        self.зіб = З.зібрати(payload())
        self.тл = self.зіб["interpretations"]

    def test_діагностичний_ефект_це_перенесена_діагностика_з_причиною_без_гривні(self):
        т = [x for x in self.тл if x["direction_key"] == "nutrition" and x["money_type"] == К.ІСТОРИЧНА_ДІАГНОСТИКА]
        self.assertTrue(т)
        # виробник дає величину втрати 0,9; тлумачення підписує її знаком «−»
        self.assertEqual(т[0]["t_ha"], -0.9)
        self.assertEqual(т[0]["sign"], К.МІНУС)
        self.assertIsNone(т[0]["uah_per_ha"])
        self.assertFalse(т[0]["is_a_proven_cause"])

    def test_сценарій_це_проспективні_валові_гроші(self):
        т = [x for x in self.тл if x["direction_key"] == "nutrition" and x["money_type"] == К.ПРОСПЕКТИВНА_ВАЛОВА]
        self.assertEqual(len(т), 1)
        self.assertEqual(т[0]["uah_per_ha"], 12000.0)
        self.assertEqual(т[0]["sign"], К.ПЛЮС)
        self.assertIn("Скоригувати фосфор", т[0]["condition"])

    def test_сезон_без_прийнятої_брони_не_стає_суворою_історією(self):
        т = [x for x in self.тл if x["direction_key"] == "__season__"]
        self.assertEqual(len(т), 2)
        self.assertTrue(all(x["money_type"] != К.СУВОРА_ІСТОРИЧНА for x in т))
        self.assertTrue(all(x["uah_per_ha"] is None for x in т))

    def test_клітина_D2_без_числа_несе_причину(self):
        т = [x for x in self.тл if x["direction_key"] == "sowing" and "S_local" in str(x["condition"])]
        self.assertTrue(т)
        self.assertEqual(т[0]["sign"], К.ЗНАК_НЕВІДОМИЙ)
        self.assertIn("зіставних полів", т[0]["why_no_number"])

    def test_клітина_D2_з_числом_це_історична_діагностика_зі_знаком(self):
        т = [x for x in self.тл if x["direction_key"] == "sowing" and "S_external" in str(x["condition"])]
        self.assertEqual(т[0]["money_type"], К.ІСТОРИЧНА_ДІАГНОСТИКА)
        self.assertEqual(т[0]["sign"], К.МІНУС)
        self.assertEqual(т[0]["uah_per_ha"], -180.0)

    def test_строк_поза_вікном_читається_як_мінус_без_грошей(self):
        т = [x for x in self.тл if x["direction_key"] == "sowing" and "вікна" in str(x["condition"])]
        self.assertTrue(т)
        self.assertEqual(т[0]["sign"], К.МІНУС)
        self.assertIsNone(т[0]["money_type"])


class D1Клітини(unittest.TestCase):
    def test_порожня_клітина_несе_why_absent_а_повна_свій_сенс(self):
        p = payload()
        г = next(н for н in p["seasons"][0]["directions"] if н["direction_key"] == "hybrid")
        г["component_assessments"] = {"rate_bipolar_2x2": {
            "past": {"INTERNAL_FARM_EVIDENCE": {"signed_uah_per_ha": None, "signed_t_ha": None,
                                                "why_absent": "RATE_RESPONSE_INSUFFICIENT_MATCHED_PEER_ARMS",
                                                "model_version": "d1/тест"},
                     "EXTERNAL_LIBRARY_EVIDENCE": {"signed_uah_per_ha": -700.0, "signed_t_ha": -0.03,
                                                   "evidence_strength": "LOW", "model_version": "d1/тест"}},
            "future": {"EXTERNAL_LIBRARY_EVIDENCE": {"signed_uah_per_ha": 700.0, "signed_t_ha": 0.03,
                                                     "evidence_strength": "LOW", "model_version": "d1/тест"}}},
            "rate_expert_response": {"seed_resource_loss": {"loss_uah_ha": 1185.0, "recorded_rate": 639000,
                                                            "recorded_basis": "SOWN_SEEDS_PER_HA",
                                                            "label": "перевитрата насіння"}}}
        зіб = З.зібрати(p)
        тл = [x for x in зіб["interpretations"] if x["direction_key"] == "hybrid"]
        порожня = next(x for x in тл if "власні поля" in str(x["comparison_base"]) and x["money_type"] == К.ІСТОРИЧНА_ДІАГНОСТИКА)
        self.assertEqual(порожня["sign"], К.ЗНАК_НЕВІДОМИЙ)
        # причину виробника агроном читає українською, не кодом
        self.assertEqual(порожня["why_no_number"], "замало зіставних полів для відгуку норми")
        минуле = next(x for x in тл if "зовнішня" in str(x["comparison_base"]) and x["money_type"] == К.ІСТОРИЧНА_ДІАГНОСТИКА)
        self.assertEqual(минуле["uah_per_ha"], -700.0)
        майбутнє = next(x for x in тл if x["money_type"] == К.ПРОСПЕКТИВНА_ВАЛОВА)
        self.assertEqual(майбутнє["uah_per_ha"], 700.0)
        ресурс = next(x for x in тл if x["money_type"] == К.РЕСУРСНІ)
        self.assertEqual(ресурс["uah_per_ha"], 1185.0)
        # перенесене походження клітини не стає «виміряно тут»
        атом_зовн = next(a for a in зіб["atoms"] if "EXTERNAL_LIBRARY_EVIDENCE" in a["name"])
        self.assertEqual(атом_зовн["origin"], К.ПЕРЕНЕСЕНО)


class КарткаКомпаса(unittest.TestCase):
    def test_осі_радара_несуть_літеру_довіри_компаса(self):
        картка = {"radar_A": {"relief": {"score": 4.2, "confidence": "B", "reference": "DEM 30 м", "status": None},
                              "water": {"score": None, "confidence": "D", "status": "даних немає"}},
                  "trend": {"відсотків_на_рік": -0.1, "напрям": "сталий", "сезонів": 5},
                  "core_B": {"atoms": {"hard_year_reaction": {"value": None, "confidence": "D", "status": "замало сезонів"}}},
                  "header": {"affinity": [{"crop": "Соя", "delta_pct": 10.3, "seasons": 4, "against": "господарства", "status": "схильне"}]}}
        зіб = З.зібрати(payload(), картка)
        рельєф = next(a for a in зіб["atoms"] if a["name"] == "радар А · relief")
        self.assertEqual(рельєф["confidence"], "B")
        self.assertEqual(рельєф["family"], "рельєф")
        self.assertEqual(рельєф["origin"], К.МОДЕЛЬ)
        вода = next(a for a in зіб["atoms"] if a["name"] == "радар А · water")
        self.assertEqual(вода["state"], К.НЕВІДОМО)
        схильність = [t for t in зіб["interpretations"] if "Соя" in str(t["condition"])]
        self.assertEqual(схильність[0]["sign"], К.ПЛЮС)
        self.assertEqual(схильність[0]["direction_key"], "rotation")


if __name__ == "__main__":
    unittest.main()
