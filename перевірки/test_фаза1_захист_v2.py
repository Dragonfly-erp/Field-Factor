# -*- coding: utf-8 -*-
"""Тести Фази 1 («S4 Захист» v2): 3 пресети × 5 стокових заходів, Закони Власника,
подвійна післядія (t-1 і t+1), антагонізм бакових сумішей, гідроліз піретроїдів,
запобіжник ОР/Koc, суміщення з Живленням (0 грн прохід), фільтр виробників, Міст і 3 погоди."""
from __future__ import annotations

import unittest

from app.core.мозок import захист_варіанти as ЗВар
from app.core.мозок import небо_ротації as НР
from перевірки.test_міст_розбір_планування import _field_mem


class TestPhase1ProtectionSolverV2(unittest.TestCase):
    def test_1_three_presets_five_passes_on_modeled_sho_history(self) -> None:
        """На 3 змодельованих полях солвер будує 3 пресети × 5 стокових заходів із чесним покриттям ШО."""
        scenarios = ЗВар.завантажити_тестову_історію_шо()
        self.assertEqual(scenarios.get("джерело"), "тестові (змодельовано)")
        for sc_key in ("test_corn_sandy", "test_wheat_before_rapeseed", "test_sunflower_classic"):
            sc = scenarios["сценарії_полів"][sc_key]
            mem = _field_mem(
                field_id=sc_key,
                crop=sc["попередник"],
                ph=sc["ґрунт"]["ph"],
                p_mg=18.0,
                k_mg=140.0,
            )
            res = ЗВар.оцінити_варіанти_захисту(
                mem,
                target_season=2027,
                культура=sc["культура_плану"],
                ор_відс=sc["ґрунт"]["ор_відс"],
                технологія_гібрида=sc["технологія_гібрида"],
                історія_шо=sc["записи_шо"],
            )
            self.assertEqual(len(res["варіанти"]), 3, f"{sc_key}: очікується 3 пресети")
            for v in res["варіанти"]:
                r = v["рішення_етапу"]
                self.assertEqual(len(r["заходи_5"]), 5, f"{sc_key}: очікується 5 стокових заходів")
                self.assertIsNone(r["базова_вартість_грн_га"])
                self.assertEqual(r["статус_ціни"], "ціна не вказана")
                self.assertGreater(r["середнє_покриття_шо_відс"], 0)
                self.assertEqual(len(r["радар_6_осей"]), 6)

    def test_2_owner_laws_ban_imi_sdhi_cap_sunflower_soil(self) -> None:
        """Закони Власника: заборона Євро-Лайтнінг/IMI, SDHI ≤ 1, ґрунтовий на класичному соняшнику."""
        tank_imi = ЗВар.перевірити_бакову_суміш(["імазамокс", "імазапір"], ["HRAC:2"])
        self.assertEqual(tank_imi["статус"], "блокуючий")
        self.assertTrue(any(f["код"] == "OWNER_BAN_IMI" for f in tank_imi["прапори"]))

        # Пшениця: Збалансований і Інтенсив дотримуються ліміту SDHI <= 1
        sc_w = ЗВар.завантажити_тестову_історію_шо("test_wheat_before_rapeseed")
        mem_w = _field_mem(field_id="w-sdhi", crop="Соя", ph=6.4, p_mg=22.0, k_mg=145.0)
        res_w = ЗВар.оцінити_варіанти_захисту(mem_w, target_season=2027, культура="Пшениця озима", історія_шо=sc_w["записи_шо"])
        for v in res_w["варіанти"]:
            self.assertLessEqual(v["рішення_етапу"]["sdhi_внесень"], 1)

        # Соняшник класичний: у p1 обов'язково є ґрунтовий гербіцид
        sc_s = ЗВар.завантажити_тестову_історію_шо("test_sunflower_classic")
        mem_s = _field_mem(field_id="s-soil", crop="Пшениця озима", ph=6.3, p_mg=20.0, k_mg=140.0)
        res_s = ЗВар.оцінити_варіанти_захисту(
            mem_s, target_season=2027, культура="Соняшник", технологія_гібрида="класичний", історія_шо=sc_s["записи_шо"]
        )
        for v in res_s["варіанти"]:
            p1 = v["рішення_етапу"]["заходи_5"][0]
            self.assertEqual(p1["id"], "p1")
            self.assertTrue(len(p1["діючі_речовини"]) >= 1)

    def test_3_forward_carryover_t_plus_1(self) -> None:
        """Контроль післядії вперед (t+1): амінопіралід блокується перед Ріпаком озимим, галауксифен — допустимий."""
        небо = НР.завантажити_небо()
        bad = ЗВар.перевірити_післядію_вперед(["амінопіралід"], "Ріпак озимий", небо)
        self.assertEqual(bad["вердикт"], "ЗАБОРОНЕНО")
        ok = ЗВар.перевірити_післядію_вперед(["галауксифен-метил"], "Ріпак озимий", небо)
        self.assertEqual(ok["вердикт"], "ДОПУСТИМО")

    def test_4_tank_mix_antagonism_hydrolysis_and_mixing_order(self) -> None:
        """Контроль бакових сумішей: ACCase+ауксин = блок, піретроїд при pH>7.2 = гідроліз + бджоли-ніч, порядок ВГ→КС→КЕ."""
        ant = ЗВар.перевірити_бакову_суміш(
            ["флуазифоп-П-бутил", "2,4-Д"], ["HRAC:1", "HRAC:4"], формуляції=["КЕ", "ВГ", "КС"]
        )
        self.assertEqual(ant["статус"], "блокуючий")
        self.assertTrue(any(f["код"] == "TANK_ANTAGONISM_ACCASE_AUXIN" for f in ant["прапори"]))
        self.assertEqual(ant["порядок_змішування"], "Вода → ВГ → КС → КЕ")

        pyr = ЗВар.перевірити_бакову_суміш(
            ["лямбда-цигалотрин"], ["IRAC:3A"], water_ph=7.8, ентомофільна_культура=True
        )
        self.assertEqual(pyr["статус"], "попередження")
        self.assertTrue(pyr["нічне_внесення_бджоли"])
        self.assertTrue(any(f["код"] == "PYRETHROID_HYDROLYSIS" for f in pyr["прапори"]))

    def test_5_sandy_soil_om_koc_safeguard_and_three_weathers(self) -> None:
        """На супіску (ОР 1,8%) Економ із ацетохлором дає запобіжник ОР/Koc; у Вологий рік вмикається резерв p4."""
        sc_c = ЗВар.завантажити_тестову_історію_шо("test_corn_sandy")
        mem = _field_mem(field_id="c-sand", crop="Соняшник", ph=6.1, p_mg=18.0, k_mg=130.0)
        res_norm = ЗВар.оцінити_варіанти_захисту(
            mem, target_season=2027, культура="Кукурудза", ор_відс=1.8, сценарій_погоди="нормальний", історія_шо=sc_c["записи_шо"]
        )
        eco_v = next(v for v in res_norm["варіанти"] if v["рішення_етапу"]["пресет"] == "економ")
        p1_eco = eco_v["рішення_етапу"]["заходи_5"][0]
        self.assertIsNotNone(p1_eco["запобіжник_ор"])

        bal_norm = res_norm["варіанти"][0]["рішення_етапу"]
        p4_norm = next(z for z in bal_norm["заходи_5"] if z["id"] == "p4")
        self.assertFalse(p4_norm["активно_у_сценарії"])

        res_wet = ЗВар.оцінити_варіанти_захисту(
            mem, target_season=2027, культура="Кукурудза", ор_відс=1.8, сценарій_погоди="вологий", історія_шо=sc_c["записи_шо"]
        )
        bal_wet = res_wet["варіанти"][0]["рішення_етапу"]
        p4_wet = next(z for z in bal_wet["заходи_5"] if z["id"] == "p4")
        self.assertTrue(p4_wet["активно_у_сценарії"])
        self.assertTrue(len(bal_wet["інсайти_для_виконання"]) >= 1)

    def test_6_bridge_losses_foliar_merge_and_manufacturer_filter(self) -> None:
        """Міст закриває втрати ШО; суміщення p3 з Живленням дає прохід 0 грн; фільтр виробників працює чесно."""
        sc_c = ЗВар.завантажити_тестову_історію_шо("test_corn_sandy")
        mem = _field_mem(field_id="c-bridge", crop="Соняшник", ph=6.1, p_mg=18.0, k_mg=130.0)
        res = ЗВар.оцінити_варіанти_захисту(
            mem,
            target_season=2027,
            культура="Кукурудза",
            історія_шо=sc_c["записи_шо"],
            op_rates=[{"operation": "Обприскування", "rate_uah_ha": 245.0}],
            allowed_manufacturers=["syngenta"],
            analysis_packets_8={
                "втрати_для_планування": [
                    {"одержувач": "захист", "причина": "бур'яни та шкідники", "втрата_грн_га": 4500.0}
                ]
            },
        )
        r0 = res["варіанти"][0]["рішення_етапу"]
        self.assertEqual(r0["втрати_містка_грн_га"], 4500.0)
        self.assertGreater(r0["закрито_втрат_містка_грн_га"], 3000.0)
        p3 = next(z for z in r0["заходи_5"] if z["id"] == "p3")
        self.assertTrue(p3["суміщено_з_живленням"])
        self.assertEqual(p3["вартість_проходу_грн_га"], 0.0)
        for z in r0["заходи_5"]:
            for pr in z.get("препарати") or []:
                self.assertIn("syngenta", str(pr.get("виробник") or "").lower())


if __name__ == "__main__":
    unittest.main()
