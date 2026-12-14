# -*- coding: utf-8 -*-
"""Живий тест записами (п. 9 завдання Кроку 1, поки без сайту):
  1) нова діюча речовина з післядією додається ЛИШЕ записом (0 змін коду) →
     перераховується лише зачеплене поле, контрольне поле без змін (0 перерахунків),
     і той самий запис змінює І ворота сівозміни (`ротація`), І гіпотезу в розборі сезону (`розбір_сезону`);
  2) новий гібрид додається ЛИШЕ записом (0 змін коду) →
     перераховується лише зачеплене поле, контрольне поле без змін,
     і оновлюються оцінки ФАО/сушіння (`НП-07`) та гербіцидної сумісності гібрида (`ЗХ-004`).
"""
from __future__ import annotations

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from app.core.мозок import (
    МенеджерМозку,
    запис_сайту_у_пам_ять,
)


def _синтетичне_господарство_живого_тесту() -> dict:
    return {
        "organization_id": "org_live_records_test",
        "revision": 1,
        "updated_at": "2026-11-20T12:00:00Z",
        "payload": {
            "name": "Господарство Живого Тесту",
            "fields": [
                {
                    "id": "FIELD_CARRY_A",
                    "name": "Дослідне поле післядії А",
                    "area": 45.0,
                    "soil": {"ph_h2o_1_1": 6.4, "om_pct": 2.6, "date": "2025-04-10"},
                    "seasons": {
                        "2025": {
                            "crop": "Пшениця озима",
                            "yield": 5.3,
                            "operations": [
                                {
                                    "id": "op_2025_new_ai",
                                    "block": "protection",
                                    "date": {"kind": "exact", "value": "2025-09-05"},
                                    "materials": [
                                        {
                                            "name": "ПрепаратНовоїДР",
                                            "type": "гербіцид",
                                            "activeIngredients": ["флуметсулам_новий_зріз1"],
                                            "amount": 0.08,
                                            "unit": "кг/га",
                                        }
                                    ],
                                }
                            ],
                        },
                        "2026": {
                            "crop": "Соняшник",
                            "yield": 1.75,
                            "operations": [
                                {
                                    "id": "op_2026_sow_a",
                                    "block": "sowing",
                                    "date": {"kind": "exact", "value": "2026-04-25"},
                                    "variety": "КласикСтандарт",
                                },
                                {
                                    "id": "op_2026_new_ai_again",
                                    "block": "protection",
                                    "date": {"kind": "exact", "value": "2026-06-10"},
                                    "materials": [
                                        {
                                            "name": "ПрепаратНовоїДР",
                                            "type": "гербіцид",
                                            "activeIngredients": ["флуметсулам_новий_зріз1"],
                                            "amount": 0.08,
                                            "unit": "кг/га",
                                        }
                                    ],
                                },
                            ],
                        },
                    },
                },
                {
                    "id": "FIELD_HYBRID_B",
                    "name": "Дослідне поле гібрида Б",
                    "area": 52.0,
                    "seasons": {
                        "2025": {"crop": "Соя", "yield": 2.6},
                        "2026": {
                            "crop": "Кукурудза",
                            "yield": 8.8,
                            "operations": [
                                {
                                    "id": "op_2026_sow_b",
                                    "block": "sowing",
                                    "date": {"kind": "exact", "value": "2026-04-28"},
                                    "variety": "ГІБРИД_НОВИЙ_ПІЗНІЙ_390",
                                },
                                {
                                    "id": "op_2026_prot_b",
                                    "block": "protection",
                                    "date": {"kind": "exact", "value": "2026-05-25"},
                                    "materials": [
                                        {
                                            "name": "ЄвроЛайтнінгТест",
                                            "type": "гербіцид",
                                            "activeIngredients": ["imazamox"],
                                        }
                                    ],
                                },
                                {
                                    "id": "op_2026_harv_b",
                                    "block": "harvest",
                                    "date": {"kind": "exact", "value": "2026-10-29"},
                                    "yield": 8.8,
                                    "moisture": 25.5,
                                },
                            ],
                        },
                    },
                },
                {
                    "id": "FIELD_CONTROL_C",
                    "name": "Контрольне поле В",
                    "area": 64.0,
                    "soil": {"ph_h2o_1_1": 6.2, "k_mg_kg": 135.0, "p_bray_mg_kg": 28.0, "om_pct": 3.1, "date": "2025-08-20"},
                    "seasons": {
                        "2025": {"crop": "Горох", "yield": 3.1},
                        "2026": {
                            "crop": "Пшениця озима",
                            "yield": 5.8,
                            "operations": [
                                {
                                    "id": "op_2026_sow_c",
                                    "block": "sowing",
                                    "date": {"kind": "exact", "value": "2025-09-20"},
                                    "variety": "СортКонтрольний",
                                },
                                {
                                    "id": "op_2026_fert_c",
                                    "block": "fertilizer",
                                    "date": {"kind": "exact", "value": "2026-03-18"},
                                    "materials": [{"name": "КАС-32", "amount": 250, "unit": "кг/га", "composition": {"N": 32}}],
                                },
                            ],
                        },
                    },
                },
            ],
        },
    }


class ТестЖивийЗаписами(unittest.TestCase):
    """Перевіряє динаміку мозку без жодної зміни коду: нова д.р. + новий гібрид + недоторканість контролю."""

    def test_нова_др_і_новий_гібрид_змінюють_лише_зачеплене(self):
        intake = _синтетичне_господарство_живого_тесту()
        mgr = МенеджерМозку()
        табл0 = mgr.небо.таблиці_для_рушія()

        for fid in ("FIELD_CARRY_A", "FIELD_HYBRID_B", "FIELD_CONTROL_C"):
            mgr.зареєструвати_поле(запис_сайту_у_пам_ять(intake, field_id=fid, season=2026, таблиці_неба=табл0))

        профілі = ("розбір_сезону", "ротація", "захист")
        mgr.запустити_все(profiles=профілі)
        sha_0 = mgr.небо.snapshot_sha256

        # Зберігаємо еталонний результат контрольного поля ДО будь-яких нових записів
        контроль_розбір_до = mgr.отримати_результат("FIELD_CONTROL_C", 2026, "розбір_сезону")
        контроль_ротація_до = mgr.отримати_результат("FIELD_CONTROL_C", 2026, "ротація")

        # ДО додавання запису нової д.р.: і ворота сівозміни, і гіпотеза ЗХ-002 на полі А чесно в стані «не відомо»
        рот_а_до = mgr.отримати_результат("FIELD_CARRY_A", 2026, "ротація")["page"]["культури"]
        self.assertEqual(рот_а_до["Ріпак озимий"]["ворота"], "не відомо")
        розб_а_до = {
            d["id"]: d["state_uk"]
            for d in mgr.отримати_результат("FIELD_CARRY_A", 2026, "розбір_сезону")["page"]["механізми_неба"]["деталі"]
        }
        self.assertEqual(розб_а_до["ЗХ-002"], "не відомо")

        # --- КРОК 1: Додаємо НОВУ ДІЮЧУ РЕЧОВИНУ з післядією ЛИШЕ ЗАПИСОМ ---
        запис_нової_др = {
            "kind": "active_ingredient",
            "ai_id": "флуметсулам_новий_зріз1",
            "hrac_group": "2",
            "carryover_group": "ЗХ-002",
            "restrictions": {
                "Соняшник": {"hard_months": 12, "cond_months": 18},
                "Ріпак озимий": {"hard_months": 14, "cond_months": 22},
                "Соя": {"hard_months": 0, "cond_months": 0},
                "Пшениця озима": {"hard_months": 4, "cond_months": 6},
                "Кукурудза": {"hard_months": 0, "cond_months": 0},
                "Горох": {"hard_months": 4, "cond_months": 8},
                "Гречка": {"hard_months": 12, "cond_months": 18},
            },
        }
        звіт_др = mgr.додати_запис_довідника(запис_нової_др)
        sha_1 = mgr.небо.snapshot_sha256
        self.assertNotEqual(sha_0, sha_1)

        # Перевірка 1а: перераховано ЛИШЕ FIELD_CARRY_A; контрольне поле FIELD_CONTROL_C і поле гібрида FIELD_HYBRID_B НЕ чіпались!
        перераховані_поля_1 = {fid for (fid, _, _) in звіт_др["recalculated"]}
        self.assertEqual(перераховані_поля_1, {"FIELD_CARRY_A"})
        for prof in профілі:
            self.assertEqual(mgr.кількість_перерахунків("FIELD_CONTROL_C", 2026, prof), 1)
            self.assertEqual(mgr.кількість_перерахунків("FIELD_HYBRID_B", 2026, prof), 1)
            self.assertEqual(mgr.кількість_перерахунків("FIELD_CARRY_A", 2026, prof), 2)

        # Перевірка 1б: той самий один запис змінив І ворота сівозміни, І гіпотезу в розборі сезону!
        рот_а_після = mgr.отримати_результат("FIELD_CARRY_A", 2026, "ротація")["page"]["культури"]
        self.assertEqual(рот_а_після["Ріпак озимий"]["ворота"], "заборонено")
        self.assertEqual(рот_а_після["Соняшник"]["ворота"], "заборонено")
        self.assertEqual(рот_а_після["Соя"]["ворота"], "допустимо")

        розб_а_після = {
            d["id"]: d["state_uk"]
            for d in mgr.отримати_результат("FIELD_CARRY_A", 2026, "розбір_сезону")["page"]["механізми_неба"]["деталі"]
        }
        self.assertEqual(розб_а_після["ЗХ-002"], "так")

        # --- КРОК 2: Додаємо НОВИЙ ГІБРИД ЛИШЕ ЗАПИСОМ ---
        # До додавання гібрида НП-07 (пізній ФАО × волога осінь) і ЗХ-004 (стійкість до імазамоксу) на FIELD_HYBRID_B «не відомо»
        розб_б_до = {
            d["id"]: d["state_uk"]
            for d in mgr.отримати_результат("FIELD_HYBRID_B", 2026, "розбір_сезону")["page"]["механізми_неба"]["деталі"]
        }
        self.assertEqual(розб_б_до["НП-07"], "не відомо")
        зах_б_до = mgr.отримати_результат("FIELD_HYBRID_B", 2026, "захист")["mechanisms"]["ЗХ-004"]
        self.assertEqual(зах_б_до["gate_state"], "НЕ_ВІДОМО")

        запис_нового_гібрида = {
            "kind": "hybrid",
            "name": "ГІБРИД_НОВИЙ_ПІЗНІЙ_390",
            "crop": "Кукурудза",
            "fao": 390,
            "herbicide_tech": "classic",
        }
        звіт_гіб = mgr.додати_запис_довідника(запис_нового_гібрида)
        sha_2 = mgr.небо.snapshot_sha256
        self.assertNotEqual(sha_1, sha_2)

        # Перевірка 2а: перераховано ЛИШЕ FIELD_HYBRID_B; контрольне поле FIELD_CONTROL_C і FIELD_CARRY_A недоторкані!
        перераховані_поля_2 = {fid for (fid, _, _) in звіт_гіб["recalculated"]}
        self.assertEqual(перераховані_поля_2, {"FIELD_HYBRID_B"})
        for prof in профілі:
            self.assertEqual(mgr.кількість_перерахунків("FIELD_CONTROL_C", 2026, prof), 1)

        # Перевірка 2б: на FIELD_HYBRID_B активувався НП-07 (ФАО 390 > 320 при вологості 25,5 % > 22 %) і ворота ЗХ-004 стали ЗАБОРОНЕНО
        розб_б_після_повний = mgr.отримати_результат("FIELD_HYBRID_B", 2026, "розбір_сезону")
        розб_б_після = {
            d["id"]: d["state_uk"]
            for d in розб_б_після_повний["page"]["механізми_неба"]["деталі"]
        }
        self.assertEqual(розб_б_після["НП-07"], "так")
        self.assertTrue(any(a.get("механізм_ід") == "НП-07" for a in розб_б_після_повний["page"]["три_дії"]))

        зах_б_після = mgr.отримати_результат("FIELD_HYBRID_B", 2026, "захист")["mechanisms"]["ЗХ-004"]
        self.assertEqual(зах_б_після["gate_state"], "ЗАБОРОНЕНО")

        # Перевірка 3: контрольне поле FIELD_CONTROL_C залишилось 100 % тотожним початковому прогону
        self.assertEqual(mgr.отримати_результат("FIELD_CONTROL_C", 2026, "розбір_сезону"), контроль_розбір_до)
        self.assertEqual(mgr.отримати_результат("FIELD_CONTROL_C", 2026, "ротація"), контроль_ротація_до)


if __name__ == "__main__":
    unittest.main()
