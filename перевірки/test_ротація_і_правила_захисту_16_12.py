# -*- coding: utf-8 -*-
"""Тести до зауважень Фази 1 (16.12.2026):
  1) Ротація поля (пробне поле): 2–3 змістовно різні варіанти без 3-річної монокультури
     та ненульова виручка з `ВЛ-ЦІНА-*` через `РеєстрПравилВласника`;
  2) Знімки ротації господарства (4 пресети): `виручка_млн_грн > 0` та реакція на зміну ціни Власника;
  3) 5 законів Власника у Захисті (`ВЛ-ЗАХИСТ-*` у `brain_owner_rule`): живий вплив зміни записів на солвер."""
from __future__ import annotations

import os
import pathlib
import unittest

from app.core.мозок import захист_варіанти as ЗВар
from app.core.мозок import контекст_плану as КП
from app.core.мозок import пам_ять as ПМ
from app.core.мозок import правила_власника as ПВ
from app.core.мозок import ротація_варіанти as РВар
from app.core.мозок import шлюз_і_черга as ШЧ
from перевірки.test_міст_розбір_планування import _field_mem

_КОД_ПОЛЯ = os.environ.get("FF_TEST_FIELD", "TEST_FIELD_1")
_ШЛЯХ_ЗНІМКА = pathlib.Path(
    os.environ.get("FF_BRAIN_DB_SNAPSHOT", r"C:\WORK D\FieldFactor_Antigravity_дані\знімок_бази")
)


def _пам_ять_zh_01_172_або_модель() -> ПМ.FieldMemoryView:
    if _ШЛЯХ_ЗНІМКА.exists():
        gw = ШЧ.ПідставнийШлюзЗіЗнімка(_ШЛЯХ_ЗНІМКА)
        worker = ШЧ.ОбробникЧергиМозку(gw, default_season=2026)
        for b in gw.викликати("bindings", {}):
            if b.get("field_id") == _КОД_ПОЛЯ:
                return worker._побудувати_пам_ять(b["organization_id"], _КОД_ПОЛЯ, 2026)
    mem = _field_mem(field_id=_КОД_ПОЛЯ, crop="Кукурудза", ph=6.1, p_mg=22.0, k_mg=145.0)
    return mem


class TestRotationVariantsAndProtectionOwnerRules(unittest.TestCase):
    def test_1_zh_01_172_three_distinct_variants_and_owner_rule_revenue(self) -> None:
        """Пробне поле (навіть без farm_prices, як на test.field-factor.com) дає 3 змістовно різні варіанти сівозміни
        (без монокультури кукурудзи 2027–2029) та виручку > 0 із записів `ВЛ-ЦІНА-*`."""
        import dataclasses as _dc
        mem = _dc.replace(_пам_ять_zh_01_172_або_модель(), farm_prices={})
        правила = ПВ.РеєстрПравилВласника.завантажити_типові()
        cross_ctx = КП.ПланКонтекстПоля(field_id=mem.field_id, season=2027)

        res_standalone = РВар.оцінити_варіанти_ротації(mem, target_season=2027, реєстр_правил=правила)
        vars_3 = res_standalone["варіанти"]
        self.assertGreaterEqual(len(vars_3), 3, "Має бути 3 змістовно різні варіанти ротації")

        crops_2027 = [v["рішення_етапу"]["культура_сезону"] for v in vars_3]
        self.assertEqual(len(set(crops_2027)), len(crops_2027), f"Культури 2027 мають відрізнятись: {crops_2027}")

        for v in vars_3:
            plan_3y = v["рішення_етапу"]["план_3_роки"]
            self.assertEqual(len(plan_3y), 3)
            self.assertGreater(len(set(plan_3y.values())), 1, f"Заборонена 3-річна монокультура: {plan_3y}")
            self.assertIsNotNone(v["потенційна_виручка_грн"])
            self.assertGreater(float(v["потенційна_виручка_грн"]), 1_000_000.0)
            self.assertIsNotNone(v["потенційна_виручка_грн_га"])
            self.assertGreater(float(v["потенційна_виручка_грн_га"]), 20_000.0)

        # Перевіряємо публікацію expected_revenue_uah_ha у крос-контекст для Посіву, Живлення і Захисту
        РВар.оцінити_варіанти_ротації(mem, target_season=2027, cross_ctx=cross_ctx, реєстр_правил=правила)
        crop_plan = cross_ctx.couplings["crop_plan"].value
        self.assertIsNotNone(crop_plan["expected_revenue_uah_ha"])
        self.assertGreater(float(crop_plan["expected_revenue_uah_ha"]), 20_000.0)

    def test_2_farm_rotation_4_presets_nonzero_revenue_and_live_price_change(self) -> None:
        """4 пресети ротації господарства без farm_prices беруть `ВЛ-ЦІНА-*` (виручка > 0) і реагують на зміну правил."""
        import dataclasses as _dc
        mem = _dc.replace(_пам_ять_zh_01_172_або_модель(), farm_prices={})
        правила_1 = ПВ.РеєстрПравилВласника.завантажити_типові()
        snaps_1 = РВар.побудувати_знімки_ротації_4_пресетів([mem], target_season=2027, реєстр_правил=правила_1)
        self.assertEqual(len(snaps_1), 4)
        for p_code, snap in snaps_1.items():
            rf = snap["area_resource_imbalances_json"]["radar_farm"]
            self.assertGreater(rf["виручка_млн_грн"], 0.0, f"Пресет {p_code} має мати виручку > 0")
            alloc_f = snap["portfolio_allocations_json"][mem.field_id]
            self.assertGreater(alloc_f["rev_uah"], 0.0)
            self.assertIsNotNone(alloc_f["rev_uah_ha"])

        # Підвищуємо ціни Власника удвічі — виручка у знімках ротації пропорційно зростає
        правила_2 = ПВ.РеєстрПравилВласника.завантажити_типові()
        for rid in (
            "ВЛ-ЦІНА-ПШЕНИЦЯ",
            "ВЛ-ЦІНА-КУКУРУДЗА",
            "ВЛ-ЦІНА-РІПАК",
            "ВЛ-ЦІНА-ГОРОХ",
            "ВЛ-ЦІНА-СОНЯШНИК-ОРІЄНТИР",
            "ВЛ-ЦІНА-СОЯ-ОРІЄНТИР",
        ):
            правила_2.оновити_правило(rid, float(правила_2.значення(rid)) * 2.0, said_on="2026-12-16")
        snaps_2 = РВар.побудувати_знімки_ротації_4_пресетів([mem], target_season=2027, реєстр_правил=правила_2)
        rev_bal_1 = snaps_1["збалансований"]["area_resource_imbalances_json"]["radar_farm"]["виручка_млн_грн"]
        rev_bal_2 = snaps_2["збалансований"]["area_resource_imbalances_json"]["radar_farm"]["виручка_млн_грн"]
        self.assertGreater(rev_bal_2, rev_bal_1 * 1.8)

    def test_3_five_protection_owner_rules_live_mutation(self) -> None:
        """5 законів Власника (`ВЛ-ЗАХИСТ-*`) живуть у `РеєстрПравилВласника` і динамічно керують солвером захисту."""
        правила = ПВ.РеєстрПравилВласника.завантажити_типові()
        очікувані_5 = (
            "ВЛ-ЗАХИСТ-ЗАБОРОНА-ІМІ",
            "ВЛ-ЗАХИСТ-SDHI-МАКС-СЕЗОН",
            "ВЛ-ЗАХИСТ-СОНЯШНИК-ҐРУНТОВИЙ",
            "ВЛ-ЗАХИСТ-ПШЕНИЦЯ-T1-БАЗА",
            "ВЛ-ЗАХИСТ-HRAC-ПОВТОРИ-СЕЗОН",
        )
        for rid in очікувані_5:
            rec = правила.отримати(rid)
            self.assertEqual(rec["law_ref"], "DEC-223")
            self.assertEqual(rec["tier"], "hard")

        # 1) Динамічна зміна `ВЛ-ЗАХИСТ-ЗАБОРОНА-ІМІ`
        t_ban = ЗВар.перевірити_бакову_суміш(["імазамокс"], ["HRAC:2"], реєстр_правил=правила)
        self.assertEqual(t_ban["статус"], "блокуючий")
        правила_без_імі = ПВ.РеєстрПравилВласника.завантажити_типові()
        правила_без_імі.оновити_правило("ВЛ-ЗАХИСТ-ЗАБОРОНА-ІМІ", [], said_on="2026-12-16")
        t_unban = ЗВар.перевірити_бакову_суміш(["імазамокс"], ["HRAC:2"], реєстр_правил=правила_без_імі)
        self.assertEqual(t_unban["статус"], "ok")

        # 2) Динамічна зміна `ВЛ-ЗАХИСТ-SDHI-МАКС-СЕЗОН` (1 -> 2 на соняшнику Інтенсив, де p3 і p4 містять боскалід)
        mem_s = _field_mem(field_id="sun-sdhi", crop="Пшениця озима", ph=6.3, p_mg=20.0, k_mg=140.0)
        res_sdhi_1 = ЗВар.оцінити_варіанти_захисту(
            mem_s, target_season=2027, культура="Соняшник", сценарій_погоди="вологий", реєстр_правил=правила
        )
        prem_1 = next(v for v in res_sdhi_1["варіанти"] if v["рішення_етапу"]["пресет"] == "інтенсив")
        self.assertTrue(any("ВЛ-ЗАХИСТ-SDHI-МАКС-СЕЗОН" in b for b in prem_1["рішення_етапу"]["блокуючі_правила"]))

        правила_sdhi_2 = ПВ.РеєстрПравилВласника.завантажити_типові()
        правила_sdhi_2.оновити_правило("ВЛ-ЗАХИСТ-SDHI-МАКС-СЕЗОН", 2, said_on="2026-12-16")
        res_sdhi_2 = ЗВар.оцінити_варіанти_захисту(
            mem_s, target_season=2027, культура="Соняшник", сценарій_погоди="вологий", реєстр_правил=правила_sdhi_2
        )
        prem_2 = next(v for v in res_sdhi_2["варіанти"] if v["рішення_етапу"]["пресет"] == "інтенсив")
        self.assertFalse(any("ВЛ-ЗАХИСТ-SDHI-МАКС-СЕЗОН" in b for b in prem_2["рішення_етапу"]["блокуючі_правила"]))
        self.assertEqual(prem_2["рішення_етапу"]["sdhi_макс_сезон"], 2)

        # 3) Динамічна зміна `ВЛ-ЗАХИСТ-ПШЕНИЦЯ-T1-БАЗА`
        mem_w = _field_mem(field_id="w-t1", crop="Соя", ph=6.4, p_mg=22.0, k_mg=145.0)
        правила_t1_off = ПВ.РеєстрПравилВласника.завантажити_типові()
        правила_t1_off.оновити_правило(
            "ВЛ-ЗАХИСТ-ПШЕНИЦЯ-T1-БАЗА",
            {"t1_always_base": False, "t2_normal_planned": False, "no_probability_multiply": True},
            said_on="2026-12-16",
        )
        res_w_off = ЗВар.оцінити_варіанти_захисту(
            mem_w, target_season=2027, культура="Пшениця озима", реєстр_правил=правила_t1_off
        )
        eco_w = next(v for v in res_w_off["варіанти"] if v["рішення_етапу"]["пресет"] == "економ")
        p3_eco = next(z for z in eco_w["рішення_етапу"]["заходи_5"] if z["id"] == "p3")
        self.assertEqual(p3_eco["режим"], "резерв")


if __name__ == "__main__":
    unittest.main()
