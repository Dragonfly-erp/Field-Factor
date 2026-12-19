# -*- coding: utf-8 -*-
"""Автотести Хвилі 13: фундамент SkyCore (22 культури, 15 схем захисту), стеля нішевих і ланцюги КК-1..КК-12."""
from __future__ import annotations

import pathlib
import unittest
from unittest import mock

from app.core.мозок import захист_варіанти as ЗВ
from app.core.мозок import збирання_варіанти as ЗБ
from app.core.мозок import живлення_варіанти as ЖВ
from app.core.мозок import контекст_плану as КП
from app.core.мозок import обробіток_варіанти as ОБР
from app.core.мозок import пам_ять as ПМ
from app.core.мозок import посів_варіанти as ПС
from app.core.мозок import портфель_мілп as ПМілп
from app.core.мозок import профілі_культур as ПК
from app.core.мозок import шлюз_і_черга as ШЧ


def _make_memory(field_id: str = "f-w13-1", crop: str = "просо", prev: str = "пшениця озима", soil: str = "чорнозем", ph: float = 6.5, area: float = 80.0) -> ПМ.FieldMemoryView:
    ring = [[[30.0, 50.0], [30.01, 50.0], [30.01, 50.01], [30.0, 50.01], [30.0, 50.0]]]
    raw = {
        "organization": {"id": "org-w13", "name": "Тест W13"},
        "field": {
            "id": field_id,
            "name": "Поле W13",
            "area_ha": area,
            "geometry": {"type": "Polygon", "coordinates": ring},
            "soil": {
                "pH_H2O": ph,
                "pH_KCl": round(ph - 0.6, 2),
                "OM": 3.2,
                "P_olsen": 20.0,
                "P_метод": "olsen",
                "K": 140.0,
                "soil_type": soil,
            },
            "seasons": {
                "2023": {"crop": "кукурудза", "yield": 8.0},
                "2024": {"crop": "соняшник", "yield": 3.0},
                "2025": {"crop": prev, "yield": 5.5},
            },
        },
        "weather_zones": [],
    }
    mem = ПМ.експорт_шлюзу_у_пам_ять(raw, season=2026)
    mem.area_ha = area
    mem.soil_type = soil
    mem.soil_raw_for_core = {"pH_H2O": ph, "pH_KCl": round(ph - 0.6, 2), "OM": 3.2, "P_olsen": 20.0, "P_метод": "olsen", "K": 140.0, "soil_type": soil}
    return mem


class TestWave13SkyCore(unittest.TestCase):
    def test_1_profiles_and_world_protection_loaded(self) -> None:
        profs = ПК.завантажити_профілі_культур()
        self.assertGreaterEqual(len(profs), 22)
        for ck in ("пшениця", "ячмінь", "жито", "овес", "просо", "коріандр", "гречка", "гірчиця біла", "льон олійний", "сорго", "нут", "сочевиця", "квасоля", "цукрові буряки", "люцерна", "люпин"):
            self.assertIn(ck, profs)
        wp = ПК.завантажити_світовий_захист()
        self.assertEqual(len(wp.get("культури") or {}), 15)
        self.assertIn("триалат", str(wp["культури"]["пшениця"]))
        self.assertIn("триалат", str(wp["культури"]["ячмінь"]))
        self.assertIn("триалат", str(wp["культури"]["сочевиця"]))
        self.assertIn("триалат", str(wp["культури"]["горох"]))

    def test_2_cereal_split_and_11_new_protection_schemes(self) -> None:
        self.assertEqual(ЗВ._нормалізувати_культуру_ключа("Пшениця озима"), "пшениця")
        self.assertEqual(ЗВ._нормалізувати_культуру_ключа("Ячмінь ярий"), "ячмінь")
        self.assertEqual(ЗВ._нормалізувати_культуру_ключа("Жито озиме"), "жито")
        for crop_name in ("овес", "просо", "коріандр", "гречка", "гірчиця біла", "льон олійний", "сорго", "нут", "сочевиця", "квасоля", "цукрові буряки"):
            key = ЗВ._нормалізувати_культуру_ключа(crop_name)
            self.assertIn(key, ЗВ._СХЕМИ_КУЛЬТУР, f"Missing scheme for {crop_name}")
        # Просо має листові фунгіциди й НЕ має грамініцидів HRAC 1 по сходах
        proso_str = str(ЗВ._СХЕМИ_КУЛЬТУР["просо"]).lower()
        self.assertIn("азоксистробін", proso_str)
        self.assertIn("пропіконазол", proso_str)
        self.assertNotIn("клетодим", proso_str)
        self.assertNotIn("хізалофоп", proso_str)
        # Ячмінь не містить мезосульфурон/піроксулам, жито не містить піноксаден
        barley_str = str(ЗВ._СХЕМИ_КУЛЬТУР["ячмінь"]).lower()
        self.assertNotIn("мезосульфурон", barley_str)
        self.assertNotIn("піроксулам", barley_str)
        self.assertIn("піноксаден", barley_str)
        rye_str = str(ЗВ._СХЕМИ_КУЛЬТУР["жито"]).lower()
        self.assertNotIn("піноксаден", rye_str)

    def test_3_phytotoxicity_red_flags_and_safener_gate(self) -> None:
        # Овес: заборонено флуфенацет, триалат, піноксаден
        for bad in ("флуфенацет", "триалат", "піноксаден"):
            chk = ПК.перевірити_фітотоксичність_культури("овес", [bad])
            self.assertTrue(chk["заблоковано"], f"{bad} must be blocked on oats")
        # Ячмінь: заборонено мезосульфурон, піроксулам
        for bad in ("мезосульфурон-метил", "піроксулам"):
            chk = ПК.перевірити_фітотоксичність_культури("ячмінь", [bad])
            self.assertTrue(chk["заблоковано"])
        # Сорго + S-метолахлор: блокується без антидоту флуксофеніму, дозволено з антидотом
        blk = ПК.перевірити_фітотоксичність_культури("сорго", ["S-метолахлор"], seed_safener=None)
        self.assertTrue(blk["заблоковано"])
        ok = ПК.перевірити_фітотоксичність_культури("сорго", ["S-метолахлор"], seed_safener="флуксофенім (Concept III)")
        self.assertFalse(ok["заблоковано"])
        # Овес + тербутрин: вимога перевірки сортової толерантності
        var_chk = ПК.перевірити_фітотоксичність_культури("овес", ["тербутрин"], variety_trait=None)
        self.assertTrue(bool(var_chk["потрібен_сорт"]))

    def test_4_kk1_proso_both_branches(self) -> None:
        mem = _make_memory(crop="просо")
        cross = КП.ПланКонтекстПоля(field_id=mem.field_id, season=2027)
        cross.опублікувати_стик("crop_plan", {"crop_t": "просо", "predecessor": "пшениця озима"}, owner_stage="ротація", status="known", version="w13")
        res = ЗВ.оцінити_варіанти_захисту(mem, target_season=2027, cross_ctx=cross)
        sigs = res["варіанти"][0]["сигнали_перегляду"]
        kk1 = [s for s in sigs if (s.constraint_patch or {}).get("kk_code") == "KK1_GRASS_SOW_STRATEGY"]
        self.assertTrue(kk1, "Proso must emit KK1_GRASS_SOW_STRATEGY when sow_strategy is unset")
        alts = ПС.ПосівРозвязувач().запропонувати_альтернативи_за_сигналом(mem, cross, kk1[0])
        ids = {a["ід"] for a in alts}
        self.assertIn("sow_alt_kk1_late_stale_seedbed", ids)
        self.assertIn("sow_alt_kk1_early_competitive", ids)

    def test_5_kk2_kk3_kk4_kk5_kk6_kk8_signals_in_protection(self) -> None:
        # КК-2: піщаний ґрунт + соняшник; КК-5: медонос (бджоли); КК-6: лужний pH > 7.2
        mem = _make_memory(crop="соняшник", soil="супіщаний", ph=7.6)
        cross = КП.ПланКонтекстПоля(field_id=mem.field_id, season=2027)
        cross.опублікувати_стик("crop_plan", {"crop_t": "соняшник", "predecessor": "пшениця озима"}, owner_stage="ротація", status="known", version="w13")
        res = ЗВ.оцінити_варіанти_захисту(mem, target_season=2027, cross_ctx=cross, constraint_patch={"prior_moa_repeat": True})
        v0 = res["варіанти"][0]
        kk_codes = {(s.constraint_patch or {}).get("kk_code") for s in v0["сигнали_перегляду"]}
        self.assertIn("KK2_SANDY_SOIL_HERBICIDE_DEPTH", kk_codes)
        self.assertIn("KK3_MOA_RESISTANCE_ROTATION", kk_codes)
        self.assertTrue(v0["рішення_етапу"]["захист_бджіл"]["заборона_піретроїдів_у_цвітіння"])
        # КК-6: передаємо pH 7.6 через стик soil_nutrition / nitrogen_and_fertility (як у пайплайні)
        cross_ph = КП.ПланКонтекстПоля(field_id=mem.field_id, season=2027)
        cross_ph.опублікувати_стик("crop_plan", {"crop_t": "соняшник", "predecessor": "пшениця озима"}, owner_stage="ротація", status="known", version="w13")
        cross_ph.опублікувати_стик("nitrogen_and_fertility", {"effective_ph_post_liming": 7.6}, owner_stage="живлення", status="known", version="w13")
        res_ph = ЗВ.оцінити_варіанти_захисту(mem, target_season=2027, cross_ctx=cross_ph)
        kk_ph = {(s.constraint_patch or {}).get("kk_code") for s in res_ph["варіанти"][0]["сигнали_перегляду"]}
        self.assertIn("KK6_PH_CARRYOVER_EXTENDED", kk_ph)

        # КК-4: сорго без антидоту
        mem_s = _make_memory(crop="сорго")
        cross_s = КП.ПланКонтекстПоля(field_id=mem_s.field_id, season=2027)
        cross_s.опублікувати_стик("crop_plan", {"crop_t": "сорго", "predecessor": "пшениця озима"}, owner_stage="ротація", status="known", version="w13")
        res_s = ЗВ.оцінити_варіанти_захисту(mem_s, target_season=2027, cross_ctx=cross_s)
        kk_s = {(s.constraint_patch or {}).get("kk_code") for s in res_s["варіанти"][0]["сигнали_перегляду"]}
        self.assertIn("KK4_REQUIRE_SEED_SAFENER", kk_s)

        # КК-8: пшениця після кукурудзи (без оранки)
        mem_w = _make_memory(crop="пшениця озима", prev="кукурудза")
        cross_w = КП.ПланКонтекстПоля(field_id=mem_w.field_id, season=2027)
        cross_w.опублікувати_стик("crop_plan", {"crop_t": "пшениця озима", "predecessor": "кукурудза"}, owner_stage="ротація", status="known", version="w13")
        res_w = ЗВ.оцінити_варіанти_захисту(mem_w, target_season=2027, cross_ctx=cross_w)
        kk_w = {(s.constraint_patch or {}).get("kk_code") for s in res_w["варіанти"][0]["сигнали_перегляду"]}
        self.assertIn("KK8_FUSARIUM_RESIDUE_BUNDLE", kk_w)

    def test_6_kk12_harvest_catalog_extended(self) -> None:
        for ck in ("жито", "овес", "просо", "гречка", "коріандр", "гірчиця біла", "льон олійний", "сорго", "нут", "сочевиця", "квасоля", "цукрові буряки"):
            self.assertIn(ck, ЗБ.КАТАЛОГ_ВІКОН_КУЛЬТУР, f"Missing harvest window for {ck}")
        self.assertIn("жито озиме", ЗБ.ДЕДЛАЙНИ_ЗВІЛЬНЕННЯ_T1)

    def test_7_niche_crop_cap_15pct_in_portfolio_milp(self) -> None:
        # 6 полів по 100 га: без контракту гречка має бути обмежена ≤ 100 га (1 поле / 16.7 %), а не 240 га (40 %)
        cands_by_field = {}
        for i in range(6):
            fid = f"f{i}"
            cands_by_field[fid] = {
                "field_name": f"Поле {i}",
                "area_ha": 100.0,
                "packages": [
                    {
                        "ід_пакета": f"b{i}", "культура_сезону": "Гречка",
                        "осі_власника_3": {"гроші": 0.9, "стабільність": 0.7, "потенціал": 0.8},
                        "бали_пресета": {"збалансований": 0.90},
                    },
                    {
                        "ід_пакета": f"c{i}", "культура_сезону": "Кукурудза",
                        "осі_власника_3": {"гроші": 0.7, "стабільність": 0.7, "потенціал": 0.8},
                        "бали_пресета": {"збалансований": 0.75},
                    },
                    {
                        "ід_пакета": f"s{i}", "культура_сезону": "Соя",
                        "осі_власника_3": {"гроші": 0.65, "стабільність": 0.8, "потенціал": 0.7},
                        "бали_пресета": {"збалансований": 0.72},
                    },
                    {
                        "ід_пакета": f"w{i}", "культура_сезону": "Пшениця озима",
                        "осі_власника_3": {"гроші": 0.60, "стабільність": 0.75, "потенціал": 0.7},
                        "бали_пресета": {"збалансований": 0.68},
                    },
                ],
            }
        res = ПМілп.оптимізувати_портфель_мілп(
            cands_by_field,
            farm_preset="збалансований",
            обмеження=ПМілп.ОбмеженняПортфеля(макс_частка_культури=0.40),
        )
        self.assertEqual(res["статус_оптимізації"], "оптимально")
        buck_ha = sum(
            float(v.get("area_ha") or 0)
            for v in (res.get("обрано_по_полях") or {}).values()
            if "гречк" in str(v.get("crop") or v.get("культура_сезону") or "").lower()
        )
        self.assertLessEqual(buck_ha, 100.5, f"Buckwheat must be capped to 1 field (100 ha), got {buck_ha}")

    def test_8_rotation_bounds_mode_accepted_by_worker(self) -> None:
        # Перевіряємо, що planning.php шле reason='вручну' + mode='rotation_bounds', а шлюз це розуміє
        php_txt = pathlib.Path(r"C:\WORK D\FieldFactor_сайт_Antigravity\код\planning.php").read_text(encoding="utf-8")
        self.assertIn("'mode' => 'rotation_bounds'", php_txt)
        gw_txt = pathlib.Path(r"C:\WORK D\FieldFactor_Antigravity\app\core\мозок\шлюз_і_черга.py").read_text(encoding="utf-8")
        self.assertIn('"rotation_bounds"', gw_txt)
        self.assertIn("if (!$admin) ff_json(403", php_txt)

    def test_9_kk7_kk9_kk10_nutrition_crosscontext(self) -> None:
        # КК-7: високий N на пшениці; КК-9: сухий сценарій; КК-10: кредит N після сої
        mem_w = _make_memory(crop="пшениця озима", prev="соя", ph=6.5)
        cross_w = КП.ПланКонтекстПоля(field_id=mem_w.field_id, season=2027)
        cross_w.опублікувати_стик("crop_plan", {"crop_t": "пшениця озима", "predecessor": "соя"}, owner_stage="ротація", status="known", version="w13")
        res_w = ЖВ.оцінити_варіанти_живлення(
            mem_w,
            target_season=2027,
            cross_ctx=cross_w,
            сценарій_погоди="сухий",
            constraint_patch={"force_N_rate_kg_ha": 135.0},
        )
        v_w = res_w["варіанти"][0]
        r_w = v_w["рішення_етапу"]
        self.assertIsNotNone(r_w.get("вологозалежна_стеля_n"), "Dry scenario must compute moisture_limited_n_cap (KK-9)")
        self.assertTrue(r_w["вологозалежна_стеля_n"]["обмежено"])
        self.assertIsNotNone(r_w.get("кредит_азоту_бобових"), "Soybean predecessor must produce legume N credit (KK-10)")
        self.assertEqual(r_w["кредит_азоту_бобових"]["кредит_N_кг_га"], 25.0)
        # КК-7: перевіримо сигнал високого N (якщо N_кг_га >= 120)
        if isinstance(r_w.get("N_кг_га"), (int, float)) and r_w["N_кг_га"] >= 120.0:
            kk_codes = {(s.constraint_patch or {}).get("kk_code") for s in v_w["сигнали_перегляду"]}
            self.assertIn("KK7_HIGH_N_PGR_MILDEW", kk_codes)

        # КК-10: кислий ґрунт під соєю (pH < 5.8) → попередження про азотфіксацію
        mem_s = _make_memory(crop="соя", prev="кукурудза", ph=5.2)
        cross_s = КП.ПланКонтекстПоля(field_id=mem_s.field_id, season=2027)
        cross_s.опублікувати_стик("crop_plan", {"crop_t": "соя", "predecessor": "кукурудза"}, owner_stage="ротація", status="known", version="w13")
        res_s = ЖВ.оцінити_варіанти_живлення(mem_s, target_season=2027, cross_ctx=cross_s)
        self.assertIsNotNone(res_s["варіанти"][0]["рішення_етапу"].get("ризик_азотфіксації_бобових_pH"))

    def test_10_kk11_compaction_taproot_and_kk1_sowing_patches(self) -> None:
        # КК-11: доведене ущільнення під ріпаком (стрижневий корінь)
        mem_r = _make_memory(crop="ріпак озимий", prev="пшениця озима", ph=6.3)
        mem_r.atoms["soil.penetrometer_mpa"] = type("Atom", (), {"value": 2.4, "unit": "MPa", "source": "field", "quality": "підтверджено"})()
        cross_r = КП.ПланКонтекстПоля(field_id=mem_r.field_id, season=2027)
        cross_r.опублікувати_стик("crop_plan", {"crop_t": "ріпак озимий", "predecessor": "пшениця озима"}, owner_stage="ротація", status="known", version="w13")
        with mock.patch.object(ОБР, "перевірити_доказ_ущільнення", return_value={"доведено": True, "пояснення": "пенетрометр 2,4 МПа", "глибина_шару_см": 28, "рекомендована_глибина_розпушування_см": 32, "діапазон_розпушування_текст": "30–34 см"}):
            res_r = ОБР.оцінити_варіанти_обробітку(mem_r, target_season=2027, cross_ctx=cross_r)
        kk_r = {(s.constraint_patch or {}).get("kk_code") for s in res_r["варіанти"][0]["сигнали_перегляду"]}
        self.assertIn("KK11_COMPACTION_TAPROOT_GUARD", kk_r)

        # КК-1 патчі в посів_варіанти: late_sow_stale_seedbed vs early_sow_competitive
        mem_p = _make_memory(crop="кукурудза", prev="пшениця озима", ph=6.4)
        cross_late = КП.ПланКонтекстПоля(field_id=mem_p.field_id, season=2027)
        cross_late.опублікувати_стик("crop_plan", {"crop_t": "кукурудза", "predecessor": "пшениця озима"}, owner_stage="ротація", status="known", version="w13")
        res_late = ПС.оцінити_варіанти_посіву(mem_p, target_season=2027, cross_ctx=cross_late, constraint_patch={"sow_strategy": "late_sow_stale_seedbed"})
        r_late = res_late["варіанти"][0]["рішення_етапу"]
        self.assertEqual(r_late.get("sow_strategy"), "late_sow_stale_seedbed")
        self.assertTrue(r_late.get("stale_seedbed_burndown"))

        cross_early = КП.ПланКонтекстПоля(field_id=mem_p.field_id, season=2027)
        cross_early.опублікувати_стик("crop_plan", {"crop_t": "кукурудза", "predecessor": "пшениця озима"}, owner_stage="ротація", status="known", version="w13")
        res_early = ПС.оцінити_варіанти_посіву(mem_p, target_season=2027, cross_ctx=cross_early, constraint_patch={"sow_strategy": "early_sow_competitive"})
        r_early = res_early["варіанти"][0]["рішення_етапу"]
        self.assertEqual(r_early.get("sow_strategy"), "early_sow_competitive")
        self.assertTrue(r_early.get("require_starter_p_early_vigor"))
        self.assertTrue(r_early.get("require_certified_clean_seed"))


if __name__ == "__main__":
    unittest.main()
