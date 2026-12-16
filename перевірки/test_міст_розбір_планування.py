# -*- coding: utf-8 -*-
"""Тести мосту «розбір поля -> планування» (8 пакетів З.1 п.1, Закон Власника 30.11 [114],
переваги Ж6 / ЖВ-059 і заборона подвійного рахунку між кроками)."""
from __future__ import annotations

import unittest
from typing import Any

from app.core.мозок import живлення_варіанти as ЖВар
from app.core.мозок import контекст_плану as КП
from app.core.мозок import менеджер_планування as МПл
from app.core.мозок import пам_ять as ПМ
from app.core.мозок import посів_варіанти as ПВар
from app.core.мозок import розбір as РЗ
from app.core.мозок import ротація_варіанти as РВар


def _atom(key: str, val: Any, season: int = 2026) -> ПМ.AtomRecord:
    return ПМ.AtomRecord(
        atom_key=key,
        value=val,
        status="known",
        unit="",
        date_event=f"{season}-05-15",
        date_known=f"{season}-05-15",
        source_kind="test",
        source_ref="test_bridge",
    )


def _field_mem(
    *,
    field_id: str = "field-bridge-1",
    crop: str = "Кукурудза",
    crop_history: dict[int, str] | None = None,
    ph: float = 6.2,
    ph_buf: float = 6.8,
    p_mg: float = 18.0,
    k_mg: float = 135.0,
    yield_t: float = 6.8,
    bench_t: float = 9.0,
) -> ПМ.FieldMemoryView:
    hist = crop_history if crop_history is not None else {
        2023: "Пшениця озима",
        2024: "Ріпак озимий",
        2025: "Соя",
        2026: crop,
    }
    years_sorted = sorted(int(y) for y in hist if int(y) < 2026)
    prev_crop = hist.get(2025) or (hist[years_sorted[-1]] if years_sorted else None)
    same_yrs = [y for y in years_sorted if hist.get(y) == crop]
    gap_same = (2026 - max(same_yrs)) if same_yrs else None
    atoms: dict[str, ПМ.AtomRecord] = {
        "season.crop": _atom("season.crop", crop),
        "season.yield_t_ha": _atom("season.yield_t_ha", yield_t),
        "soil.ph_h2o": _atom("soil.ph_h2o", ph),
        "soil.ph_buffer": _atom("soil.ph_buffer", ph_buf),
        "soil.p_mg_kg": _atom("soil.p_mg_kg", p_mg),
        "soil.k_mg_kg": _atom("soil.k_mg_kg", k_mg),
        "soil.om_pct": _atom("soil.om_pct", 2.8),
        "soil.cec_cmol_kg": _atom("soil.cec_cmol_kg", 16.0),
        "soil.s_mg_kg": _atom("soil.s_mg_kg", 9.0),
        "nutrition.n_total_kg_ha": _atom("nutrition.n_total_kg_ha", 95.0),
        "nutrition.p_deficit_kg_ha": _atom("nutrition.p_deficit_kg_ha", 45.0 if p_mg < 15.0 else 0.0),
        "nutrition.k_deficit_kg_ha": _atom("nutrition.k_deficit_kg_ha", 55.0 if k_mg < 110.0 else 0.0),
    }
    if prev_crop is not None:
        atoms["season.prev_crop"] = _atom("season.prev_crop", prev_crop)
    if gap_same is not None:
        atoms["season.years_since_same_crop"] = _atom("season.years_since_same_crop", gap_same)
    zones = [
        {
            "зона": "1",
            "площа_га": 100.0,
            "BD": 1.30,
            "pH": ph,
            "pH_H2O": ph,
            "pH_буф": ph_buf,
            "P_bray": p_mg,
            "P_olsen": p_mg,
            "K": k_mg,
            "OM": 2.8,
            "CEC": 16.0,
            "S": 9.0,
            "Mg": 190.0,
            "Zn": 0.9,
            "B": 0.5,
        }
    ]
    return ПМ.FieldMemoryView(
        organization_id="org-test-bridge",
        farm_name="Тест Господарство Міст",
        field_id=field_id,
        field_name=f"Поле {field_id}",
        season=2026,
        as_of_date="2026-12-15",
        memory_revision=1,
        area_ha=100.0,
        atoms=atoms,
        crop_history=hist,
        yield_history={
            2024: {"crop": hist.get(2024, crop), "yield_t_ha": bench_t},
            2025: {"crop": hist.get(2025, crop), "yield_t_ha": bench_t},
            2026: {"crop": crop, "yield_t_ha": yield_t},
        },
        peer_yields_by_year={
            2024: {hist.get(2024, crop): [bench_t]},
            2025: {hist.get(2025, crop): [bench_t]},
            2026: {crop: [bench_t, bench_t]},
        },
        peer_records_by_year={},
        soil_zones=zones,
        soil_raw_for_core=None,
        daily_weather_for_core={},
        weather_summary={},
        satellite_for_core={},
        farm_prices={"Кукурудза": 6200.0, "Пшениця озима": 6800.0, "Соняшник": 17500.0, "Соя": 18000.0, "Ріпак озимий": 21000.0, "Горох": 10500.0},
    )


class TestBridgeAnalysisToPlanning(unittest.TestCase):
    def test_a_pk_deficit_closes_loss_and_high_fertility_gives_jv059(self) -> None:
        """(а) Дефіцит P/K: варіант живлення закриває втрату; високий P/K -> економія ЖВ-059."""
        mem_def = _field_mem(
            field_id="field-pk-def",
            crop="Кукурудза",
            p_mg=7.0,
            k_mg=75.0,
            yield_t=6.8,
            bench_t=9.2,
        )
        розбір_деф = РЗ.розібрати_сезон_поля(mem_def)
        pkts = розбір_деф["page"].get("пакети_планування_8")
        self.assertIsNotNone(pkts)
        self.assertEqual(pkts["мапінг_кроків"]["4_живлення"], "живлення")

        ctx = КП.ПланКонтекстПоля(field_id=mem_def.field_id, season=2027, weather_scenario="нормальний")
        ctx.ініціалізувати_втрати_з_розбору(pkts)
        ctx.опублікувати_стик("crop_plan", {"crop_t": "Кукурудза", "crop": "Кукурудза"}, status="known", owner_stage="ротація", version="test/1")
        res_def = ЖВар.оцінити_варіанти_живлення(mem_def, target_season=2027, cross_ctx=ctx)
        br_def = res_def["варіанти"][0].get("закриття_втрат_поля")
        self.assertIsNotNone(br_def)
        self.assertTrue(br_def["неадитивно_з_грошима_кроку"])
        # Якщо у втратах поля є дефіцит живлення — він фіксується як закритий на етапі живлення
        closed_ids = [d["loss_id"] for d in br_def["деталі"] if float(d.get("знято_грн_га") or 0.0) > 0]
        self.assertIn("loss_nutr_pk_deficit", closed_ids)

        # Поле з високою накопиченою родючістю (P=55, K=260) -> ЖВ-059 економія
        mem_hi = _field_mem(
            field_id="field-pk-hi",
            crop="Соя",
            crop_history={2023: "Кукурудза", 2024: "Пшениця озима", 2025: "Ріпак озимий", 2026: "Соя"},
            p_mg=55.0,
            k_mg=260.0,
            yield_t=3.0,
            bench_t=3.1,
        )
        розбір_hi = РЗ.розібрати_сезон_поля(mem_hi)
        pkts_hi = розбір_hi["page"]["пакети_планування_8"]
        adv6 = pkts_hi["переваги_Ж6"]
        self.assertGreater(float(adv6.get("економія_ЖВ059_грн_га") or 0.0), 0.0)

        ctx_hi = КП.ПланКонтекстПоля(field_id=mem_hi.field_id, season=2027, weather_scenario="нормальний")
        ctx_hi.ініціалізувати_втрати_з_розбору(pkts_hi)
        ctx_hi.опублікувати_стик("crop_plan", {"crop_t": "Соя", "crop": "Соя"}, status="known", owner_stage="ротація", version="test/1")
        res_hi = ЖВар.оцінити_варіанти_живлення(mem_hi, target_season=2027, cross_ctx=ctx_hi)
        br_hi = res_hi["варіанти"][0]["закриття_втрат_поля"]
        self.assertGreater(float(br_hi.get("економія_ЖВ059_грн_га") or 0.0), 0.0)

    def test_b_acid_field_liming_burden_no_one_year_roi(self) -> None:
        """(б) Кислий ґрунт (pH 4.8): вапнування знімає щорічний кислотний тягар мірила БЕЗ 1-річної окупності [114]."""
        mem_acid = _field_mem(
            field_id="field-acid-1",
            crop="Пшениця озима",
            crop_history={2023: "Соя", 2024: "Кукурудза", 2025: "Горох", 2026: "Пшениця озима"},
            ph=4.8,
            ph_buf=6.0,
            p_mg=18.0,
            k_mg=140.0,
            yield_t=5.1,
            bench_t=6.5,
        )
        розбір_acid = РЗ.розібрати_сезон_поля(mem_acid)
        pkts = розбір_acid["page"]["пакети_планування_8"]
        lime_losses = [x for x in pkts["втрати_поіменно"] if x.get("loss_id") == "loss_nutr_acidity_lime"]
        self.assertEqual(len(lime_losses), 1)
        self.assertIs(lime_losses[0]["окупність_рахується"], False)
        self.assertGreater(float(lime_losses[0]["щорічний_тягар_мірила_грн_га"] or 0.0), 0.0)

        ctx = КП.ПланКонтекстПоля(field_id=mem_acid.field_id, season=2027, weather_scenario="нормальний")
        ctx.ініціалізувати_втрати_з_розбору(pkts)
        ctx.опублікувати_стик("crop_plan", {"crop_t": "Кукурудза", "crop": "Кукурудза"}, status="known", owner_stage="ротація", version="test/1")
        res = ЖВар.оцінити_варіанти_живлення(mem_acid, target_season=2027, cross_ctx=ctx)
        br = res["варіанти"][0]["закриття_втрат_поля"]
        self.assertIs(br["вапно_окупність_рахується"], False)
        self.assertIsNotNone(br["вапно_тягар_мірила_грн_га_рік"])
        self.assertGreater(float(br["вапно_тягар_мірила_грн_га_рік"]), 0.0)

    def test_c_no_double_counting_when_rotation_closes_repeat_loss(self) -> None:
        """(в) Втрата повтору, знята ротацією, на етапах посів і живлення показує «закрито ротацією — 0 грн додатково»."""
        mem_rep = _field_mem(
            field_id="field-repeat-1",
            crop="Соняшник",
            crop_history={2023: "Пшениця озима", 2024: "Кукурудза", 2025: "Соняшник", 2026: "Соняшник"},
            ph=6.4,
            p_mg=16.0,
            k_mg=130.0,
            yield_t=2.1,
            bench_t=3.0,
        )
        розбір_rep = РЗ.розібрати_сезон_поля(mem_rep)
        pkts = розбір_rep["page"]["пакети_планування_8"]
        rot_losses = [x for x in pkts["втрати_поіменно"] if x.get("loss_id") == "loss_rot_monoculture"]
        self.assertTrue(rot_losses, "Очікується виявлена втрата монокультури в розборі поля")

        mgr = МПл.МенеджерПланування()
        out = mgr.спланувати_поле_3d(mem_rep, target_season=2027)
        pkg = out["обраний_пакет"]
        self.assertIsNotNone(pkg)
        sow_bridge = pkg["закриття_втрат_поля"]["посів"]
        nutr_bridge = pkg["закриття_втрат_поля"]["живлення"]
        self.assertIsNotNone(sow_bridge)
        self.assertIsNotNone(nutr_bridge)
        sow_rot = [d for d in sow_bridge["деталі"] if d.get("loss_id") == "loss_rot_monoculture"]
        nutr_rot = [d for d in nutr_bridge["деталі"] if d.get("loss_id") == "loss_rot_monoculture"]
        self.assertTrue(sow_rot and "закрито ротацією — 0 грн додатково" in sow_rot[0]["статус"])
        self.assertTrue(nutr_rot and "закрито ротацією — 0 грн додатково" in nutr_rot[0]["статус"])
        # Лишаємо гарантію, що закрита сума на етапі посів/живлення не повторно додає rot_val
        self.assertEqual(sow_rot[0]["знято_грн_га"], 0.0)
        self.assertEqual(nutr_rot[0]["знято_грн_га"], 0.0)


if __name__ == "__main__":
    unittest.main()
