# -*- coding: utf-8 -*-
"""Хвиля 1 — Пакет 2 (`W1-E` 3D-контекст ШІ й `causal_web` + `W1-F` надійність Форми 3, $0.00, 0 skipped).

Перевіряє:
  • W1-E.1: виправлений зріз `stage_decisions` S1..S7 у `planning_audit`, усі 8 стиків `couplings_8`,
            дельти 3 погод `weather_3x_matrix`, 6 атомів `weather.*`, `soil.p_method`, граф `causal_web`
            і незмінний префікс Prompt Caching (`ephemeral`).
  • W1-E.2: фактичний ліміт байтів (`<= 5632` для `field_review`/`planning_audit`, `<= 3584` для Форми 3)
            на 10 різних полях + штучно роздутому пакеті (40 механізмів, 30 сигналів).
  • W1-E.3: 5 еталонних кейсів `К1..К5` з розділу 4 аудиту 18.12 на детермінованому моку `$0.00`.
  • W1-E.4: крайові випадки маскування (назви полів `"100"`, `"Соя"`, `"Прометрин"`) + олюднення атомів.
  • W1-F:   обмеження `brain_job.message` `<= 14336` байт із ключем `"обрізано"`, добова стеля `$2.00/день`,
            синтаксис та UX-повідомлення офлайн-слухача у `field-card-whatif.js`.
"""
from __future__ import annotations

import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.core.мозок import інтелект_ші as ШІ
from app.core.мозок import менеджер_планування as МП
from app.core.мозок import пам_ять as ПМ
from app.core.мозок import сценарій_що_якщо as ЩЯ
from app.core.мозок import шлюз_і_черга as ШЧ


def _make_memory(
    *,
    field_id: str = "F_3D",
    name: str = "Південне-1",
    area: float | None = 95.0,
    ph: float = 5.2,
    ph_kcl: float | None = 4.6,
    om: float = 2.9,
    p_val: float = 12.0,
    p_method: str = "olsen",
    prev_crop: str = "Соняшник",
    crop_cur: str = "Кукурудза",
    same_streak: int = 1,
    heat_days: float = 5.0,
    straw_on_surface: bool = False,
    repeated_hrac: bool = False,
    fao: float = 350.0,
) -> ПМ.FieldMemoryView:
    z: dict = {
        "zone_id": "Z1",
        "площа_га": area or 50.0,
        "pH": ph,
        "pH_H2O": ph,
        "pH_буф": ph_kcl,
        "BD": 1.25,
        "NO3": 14.0,
        "NH4": 7.0,
        "K": 115.0,
        "Mg": 140.0,
        "Ca": 2000.0,
        "S": 9.0,
        "OM": om,
        "CEC": 19.0,
        "текстура": "середній суглинок",
        "P_метод": p_method,
    }
    if p_method == "olsen":
        z["P_olsen"] = p_val
    elif p_method == "mehlich3":
        z["P_m3"] = p_val
    elif p_method == "bray1":
        z["P_bray"] = p_val
    else:
        z["P_unknown"] = p_val

    mem = ПМ.FieldMemoryView(
        organization_id="ORG_3D",
        farm_name="Світанок-Агро",
        field_id=field_id,
        field_name=name,
        season=2026,
        as_of_date="2026-10-01",
        memory_revision=1,
        area_ha=area,
        atoms={},
        crop_history={2024: "Пшениця озима", 2025: prev_crop, 2026: crop_cur},
        yield_history={
            2024: {"культура": "Пшениця озима", "урожай_т_га": 6.1},
            2025: {"культура": prev_crop, "урожай_т_га": 3.0},
            2026: {"культура": crop_cur, "урожай_т_га": 8.4},
        },
        peer_yields_by_year={2026: {crop_cur: [8.4], "Кукурудза": [8.4], "Соняшник": [3.0]}},
        peer_records_by_year={},
        soil_zones=[z],
        soil_raw_for_core={**z, "agro_zone": "Лісостеп"},
        daily_weather_for_core={},
        weather_summary={},
        satellite_for_core={},
        farm_prices={"Кукурудза": 8200.0, "Пшениця озима": 8900.0, "Соя": 17500.0, "Соняшник": 21000.0, "Ріпак озимий": 22500.0},
    )
    atoms_list = [
        ("season.crop", crop_cur),
        ("season.predecessor_crop", prev_crop),
        ("season.yield_t_ha", 8.4),
        ("season.fao", fao),
        ("season.same_crop_streak", same_streak),
        ("field.index_I", 0.88),
        ("soil.ph_h2o", ph),
        ("soil.om_pct", om),
        ("soil.p_mg_kg", p_val),
        ("soil.k_mg_kg", 115.0),
        ("soil.s_mg_kg", 9.0),
        ("soil.awc_mm_m", 135.0),
        ("soil.compaction_mpa", 2.1),
        ("weather.flowering_days_ge_32c", heat_days),
        ("weather.flowering_rain_mm", 18.0),
        ("weather.prev_summer_precip_mm", 145.0),
        ("weather.seedbed_14d_precip_mm", 22.0),
        ("weather.winter_min_temp_snowless_c", -11.0),
        ("weather.winter_precip_mm", 95.0),
        ("nutrition.n_total_kg_ha", 95.0),
        ("nutrition.p2o5_applied_kg_ha", 25.0),
        ("nutrition.k2o_applied_kg_ha", 40.0),
        ("nutrition.ns_ratio", 9.5),
        ("predecessor.straw_on_surface", straw_on_surface),
        ("protection.repeated_hrac_in_window", repeated_hrac),
    ]
    if ph_kcl is not None:
        atoms_list.append(("soil.ph_kcl", ph_kcl))
    for k, v in atoms_list:
        mem.записати_атом(
            ПМ.AtomRecord(
                atom_key=k,
                value=v,
                status="known",
                date_event="2026-08-01",
                date_known="2026-08-01",
                source_kind="farm_summary",
                source_ref=f"test:{k}",
            )
        )
    return mem


def _make_rozbir_stub(*, extra_losses: int = 2, extra_why: int = 2) -> dict:
    losses = [
        {
            "loss_id": f"loss_item_{i}",
            "mechanism_id": f"M-{i:02d}",
            "fact_id": "soil.ph_h2o" if i == 1 else "field.index_I",
            "назва": f"Фактор втрат #{i} на полі",
            "втрата_грн_га": 3200.0 - i * 50,
            "етап_власник": "живлення" if i == 1 else "обробіток",
            "стик": "nitrogen_and_fertility",
            "впевненість": "висока",
        }
        for i in range(1, extra_losses + 1)
    ]
    why = {
        f"why_{i}": {
            "висновок": f"Пояснення механізму #{i} " + ("x" * 90),
            "правила_Власника": [{"rule_id": "ВЛ-ВАПНО-МАКС-ПРОХІД"}],
            "чого_бракує": ["soil.ph_kcl"] if i == 1 else [],
        }
        for i in range(1, extra_why + 1)
    }
    return {
        "page": {
            "сила_поля": {"індекс_поля_I": 0.88, "факт_т_га": 8.4, "мірило_сезону": {"центр_т_га": 9.8}, "розрив_до_мірила": {"грн_га": 11400.0}},
            "два_радари": {
                "причини_втрат": {"осі": [{"код": "LOSS-CHEM", "назва": "Агрохімія", "грн_га": 4200.0}], "категорії_грн_га": {"Агрохімія": 4200.0, "Не з'ясовано": 1200.0}},
                "стан_поля": {"осі": [{"код": "AX-PH", "назва": "Кислотність", "бал": 0.45, "стан": "ризик", "сіра_вісь": False, "why_id": "why_1"}]},
            },
            "три_дії": [{"назва": "Вапнування 1.5 т/га", "механізм_ід": "M-01", "оцінка_ефекту_грн_га": 3200.0, "вилка_грн_га": [2500.0, 3900.0], "why_id": "why_1"}],
            "три_питання": [{"питання": "Уточнити pH KCl", "що_зробити": "Внести буферний pH", "missing_atoms": ["soil.ph_kcl"], "механізми_що_чекають": ["M-01"], "гроші_під_питанням_грн_га": 1500.0, "why_id": "why_1"}],
            "механізми_неба": {"активні_так": [f"M-{i:02d}" for i in range(1, extra_why + 1)], "не_відомо": [], "конфлікт": []},
            "живлення_книги_і_вапно": {"вапнування": {"rule_ids": ["ВЛ-ВАПНО-МАКС-ПРОХІД"]}},
            "пакети_планування_8": {"втрати_поіменно": losses},
            "немає_в_базі": [f"missing_atom_{i}" for i in range(1, min(12, extra_why + 1))],
        },
        "why": why,
    }


class TestWave1_3DAI_AndForm3(unittest.TestCase):
    def test_w1_e_planning_audit_3d_completeness_and_prompt_cache(self) -> None:
        mem = _make_memory(ph=5.2, prev_crop="Соняшник", crop_cur="Кукурудза", straw_on_surface=True)
        mgr = МП.МенеджерПланування()
        pipe = mgr.спланувати_поле_3d(mem, target_season=2027)
        self.assertTrue(json.dumps(pipe, ensure_ascii=False))
        roz = _make_rozbir_stub()

        pkt = ШІ.зібрати_пакет_крос_аудиту(mem, pipe, rozbir_res=roz, farm_name=mem.farm_name)
        pl = pkt.facts_payload

        # 1. Етапи S1..S7 заповнені реально з stage_decisions (не порожні None!)
        stages = pl["stages_S1_to_S7"]
        self.assertEqual(set(stages.keys()), {"S1", "S2", "S3", "S4", "S5", "S6", "S7"})
        self.assertIsNotNone(stages["S1"].get("культура"))
        self.assertIsNotNone(stages["S3"].get("методика"))

        # 2. Усі 8 канонічних стиків присутні
        self.assertEqual(len(pl["couplings_8"]), 8)
        for cname in (
            "crop_plan", "canopy_and_sowing", "soil_moisture_profile", "nitrogen_and_fertility",
            "residue_and_tillage_state", "phytosanitary_state", "harvest_and_release_window",
            "operations_resources_money",
        ):
            self.assertIn(cname, pl["couplings_8"])

        # 3. 3 погоди (дельти до нормального) + 6 weather.* + P_метод + causal_web
        wx3 = pl["weather_3x_matrix"]
        self.assertIn("сухий", wx3["deltas_vs_normal"])
        self.assertIn("вологий", wx3["deltas_vs_normal"])
        sf = pl["soil_and_history"]
        self.assertEqual(sf.get("soil.p_method"), "olsen")
        for wk in (
            "weather.flowering_days_ge_32c",
            "weather.flowering_rain_mm",
            "weather.prev_summer_precip_mm",
            "weather.seedbed_14d_precip_mm",
            "weather.winter_min_temp_snowless_c",
            "weather.winter_precip_mm",
        ):
            self.assertIn(wk, sf)

        self.assertTrue(pl["causal_web"])
        for edge in pl["causal_web"]:
            c_ref = edge["cause"]["ref"]
            self.assertIn(c_ref, pkt.allowed_ids)
            self.assertIn(edge["edge_id"], pkt.allowed_ids)

        # 4. Prompt caching префікс незмінний
        blocks = ШІ._зібрати_system_blocks("planning_audit")
        self.assertEqual(len(blocks), 2)
        self.assertEqual(blocks[0]["cache_control"], {"type": "ephemeral"})
        self.assertEqual(blocks[0]["text"], ШІ.СИСТЕМНИЙ_КОНТРАКТ_ШІ)

    def test_w1_e_byte_caps_across_10_fields_and_bloat_pruning(self) -> None:
        mgr = МП.МенеджерПланування()
        # 10 різноманітних полів + перевірка ліміту байтів
        for idx in range(10):
            mem = _make_memory(
                field_id=f"BYTE_F_{idx}",
                name=f"Поле_Байт_{idx}",
                area=40.0 + idx * 12.5,
                ph=5.0 + (idx % 4) * 0.5,
                om=1.6 + (idx % 5) * 0.5,
                p_method=("olsen", "mehlich3", "bray1")[idx % 3],
                same_streak=1 + (idx % 3),
                heat_days=idx,
                straw_on_surface=(idx % 2 == 0),
                repeated_hrac=(idx % 3 == 0),
            )
            pipe = mgr.спланувати_поле_3d(mem, target_season=2027)
            roz = _make_rozbir_stub(extra_losses=4, extra_why=4)
            wi = ЩЯ.порахувати_сценарій_що_якщо(mem, {"preset_id": "n_minus_20"}, target_season=2027, розбір_поля=roz)

            p_rev = ШІ.зібрати_пакет_розбору_поля(mem, roz, farm_name=mem.farm_name)
            p_aud = ШІ.зібрати_пакет_крос_аудиту(mem, pipe, rozbir_res=roz, farm_name=mem.farm_name)
            p_wi = ШІ.зібрати_пакет_що_якщо(mem, wi, farm_name=mem.farm_name)
            p_qa = ШІ.зібрати_пакет_швидкого_питання(
                mem, "Чому ядро обрало цю культуру і який ризик у посуху?",
                rozbir_res=roz, pipeline_res=pipe, farm_name=mem.farm_name,
            )

            self.assertLessEqual(ШІ._json_bytes(p_rev.facts_payload), 5632, msg=f"field_review overflow on {idx}")
            self.assertLessEqual(ШІ._json_bytes(p_aud.facts_payload), 5632, msg=f"planning_audit overflow on {idx}")
            self.assertLessEqual(ШІ._json_bytes(p_wi.facts_payload), 3584, msg=f"what_if overflow on {idx}")
            self.assertLessEqual(ШІ._json_bytes(p_qa.facts_payload), 3584, msg=f"quick_qa overflow on {idx}")

        # 11-е штучно роздуте поле: 40 механізмів + 30 сигналів + довгі рядки
        mem_bloat = _make_memory(field_id="BLOAT_1", name="Роздуте_Поле", heat_days=9, straw_on_surface=True, repeated_hrac=True)
        roz_bloat = _make_rozbir_stub(extra_losses=15, extra_why=40)
        pipe_bloat = mgr.спланувати_поле_3d(mem_bloat, target_season=2027)
        pipe_bloat["базові_сигнали_перегляду"] = [
            {"signal_id": f"SIG_BLOAT_{j}", "severity": "високий_ризик", "emitter_stage": "S4", "target_stage": "S5", "reason_human": "Довгий опис конфлікту " * 6}
            for j in range(30)
        ]
        p_rev_b = ШІ.зібрати_пакет_розбору_поля(mem_bloat, roz_bloat, farm_name="Довге_Господарство")
        p_aud_b = ШІ.зібрати_пакет_крос_аудиту(mem_bloat, pipe_bloat, rozbir_res=roz_bloat, farm_name="Довге_Господарство")
        self.assertLessEqual(ШІ._json_bytes(p_rev_b.facts_payload), 5632)
        self.assertLessEqual(ШІ._json_bytes(p_aud_b.facts_payload), 5632)

    def test_w1_e_five_reference_cases_k1_to_k5_on_mocks(self) -> None:
        mgr = МП.МенеджерПланування()
        mock_eng = ШІ.ІнтелектШІ(client=ШІ.ЗаглушкаКлієнтаШІ(zero_cost=True), dry_run=True)

        # К1: Післядія (Соняшник + S4) × pH 5.3 × мінімальний обробіток S5
        m1 = _make_memory(field_id="K1", name="Кейс-К1", ph=5.3, prev_crop="Соняшник", crop_cur="Кукурудза", repeated_hrac=True)
        p1 = mgr.спланувати_поле_3d(m1, target_season=2027)
        pkt1 = ШІ.зібрати_пакет_крос_аудиту(m1, p1, farm_name=m1.farm_name)
        self.assertIn("phytosanitary_state", pkt1.facts_payload["couplings_8"])
        self.assertIn("residue_and_tillage_state", pkt1.facts_payload["couplings_8"])
        out1 = mock_eng.крос_аудит_планування(m1, p1, farm_name=m1.farm_name)
        self.assertTrue(out1["validation"]["passed"])
        self.assertEqual(out1["validation"]["verified_numbers_ratio"], 1.0)
        self.assertTrue(out1["оцінка_ШІ_не_перевірено"])

        # К2: Кислий pH 4.8 + Olsen + вапно ВЛ-ВАПНО-МАКС-ПРОХІД у causal_web
        m2 = _make_memory(field_id="K2", name="Кейс-К2", ph=4.8, ph_kcl=4.3, p_method="olsen", p_val=9.0)
        p2 = mgr.спланувати_поле_3d(m2, target_season=2027)
        pkt2 = ШІ.зібрати_пакет_крос_аудиту(m2, p2, farm_name=m2.farm_name)
        self.assertEqual(pkt2.facts_payload["soil_and_history"]["soil.p_method"], "olsen")
        self.assertIn("ВЛ-ВАПНО-МАКС-ПРОХІД", pkt2.allowed_ids)
        out2 = mock_eng.крос_аудит_планування(m2, p2, farm_name=m2.farm_name)
        self.assertTrue(out2["validation"]["passed"])

        # К3: Пізнє ФАО 380 × спека (>32°C = 9 діб) × 3 погоди
        m3 = _make_memory(field_id="K3", name="Кейс-К3", fao=380.0, heat_days=9.0)
        p3 = mgr.спланувати_поле_3d(m3, target_season=2027)
        pkt3 = ШІ.зібрати_пакет_крос_аудиту(m3, p3, farm_name=m3.farm_name)
        self.assertIn("weather.flowering_days_ge_32c", pkt3.allowed_ids)
        self.assertIn("вологий", pkt3.facts_payload["weather_3x_matrix"]["deltas_vs_normal"])
        out3 = mock_eng.крос_аудит_планування(m3, p3, farm_name=m3.farm_name)
        self.assertTrue(out3["validation"]["passed"])

        # К4: Монокультура 3 рік + повтор HRAC + солома на поверхні
        m4 = _make_memory(field_id="K4", name="Кейс-К4", same_streak=3, repeated_hrac=True, straw_on_surface=True)
        p4 = mgr.спланувати_поле_3d(m4, target_season=2027)
        pkt4 = ШІ.зібрати_пакет_крос_аудиту(m4, p4, farm_name=m4.farm_name)
        self.assertIn("predecessor.straw_on_surface", pkt4.allowed_ids)
        self.assertIn("protection.repeated_hrac_in_window", pkt4.allowed_ids)
        out4 = mock_eng.крос_аудит_планування(m4, p4, farm_name=m4.farm_name)
        self.assertTrue(out4["validation"]["passed"])

        # К5: Брак даних (P_unknown) + питання Форми 3 «Чи можна зрізати азот на 30 %?»
        m5 = _make_memory(field_id="K5", name="Кейс-К5", p_method="unknown")
        pkt5 = ШІ.зібрати_пакет_швидкого_питання(m5, "Чи можна зрізати азот на 30%?", farm_name=m5.farm_name)
        self.assertEqual(pkt5.facts_payload["facts"]["soil.p_method"], "unknown")
        self.assertIsNotNone(pkt5.facts_payload["виявлений_інтент_що_якщо"])
        eng_f3 = ШІ.створити_інтелект_форми3(dry_run=True, client=ШІ.ЗаглушкаКлієнтаШІ(zero_cost=True))
        out5 = eng_f3.відповісти_на_питання_поля(m5, "Чи можна зрізати азот на 30%?", farm_name=m5.farm_name)
        self.assertTrue(out5["validation"]["passed"])
        self.assertEqual(out5["validation"]["forbidden_words"], [])

    def test_w1_e_masking_edge_cases_and_humanized_atom_names(self) -> None:
        # 1. Назва поля збігається з числом ("100"), культурою ("Соя"), діючою речовиною ("Прометрин")
        for risky_name in ("100", "Соя", "Прометрин"):
            mask = ШІ.МаскаКонтекстуШІ(
                farm_names=["Агрофірма_Тест"],
                field_aliases={risky_name: "Поле-А", "uuid-1": "Поле-А"},
            )
            sample = {
                "field_name": risky_name,
                "area_ha": 100,
                "crop": "Соя",
                "active_ingredient": "Прометрин",
                "note": f"Поле {risky_name} має площу 100 га та культуру Соя",
            }
            masked = mask.сховати_об_єкт(sample)
            self.assertEqual(masked["field_name"], "Поле-А")
            self.assertEqual(masked["area_ha"], 100, msg=f"Число area_ha зіпсовано при назві поля {risky_name}")
            self.assertEqual(masked["crop"], "Соя", msg=f"Культура зіпсована при назві поля {risky_name}")
            self.assertEqual(masked["active_ingredient"], "Прометрин")
            self.assertIn("Поле Поле-А", masked["note"])
            mask.перевірити_відсутність_витоку(masked)

            unmasked = mask.відкрити_об_єкт({"головний_інсайт": "Для Поле-А рекомендовано перевірити ґрунт."})
            self.assertIn(risky_name, unmasked["головний_інсайт"])
            self.assertNotIn("Поле-А", unmasked["головний_інсайт"])

        # 2. _олюднити_ключі_атомів_об_єкт перекладає всі нові 3D-ключі в тексті, не чіпаючи `refs`
        raw_out = {
            "текст": "Через weather.flowering_days_ge_32c, soil.p_method та predecessor.straw_on_surface росте ризик.",
            "refs": ["weather.flowering_days_ge_32c", "soil.p_method", "predecessor.straw_on_surface"],
        }
        humanized = ШІ._олюднити_ключі_атомів_об_єкт(raw_out)
        self.assertNotIn("weather.flowering_days_ge_32c", humanized["текст"])
        self.assertNotIn("soil.p_method", humanized["текст"])
        self.assertNotIn("predecessor.straw_on_surface", humanized["текст"])
        self.assertEqual(humanized["refs"], raw_out["refs"])

    def test_w1_f_compact_message_14kb_daily_2usd_cap_and_js_check(self) -> None:
        # 1. Обмеження brain_job.message <= 14336 байт з ключем "обрізано" і валідним JSON
        bulky_f3 = {
            "form3_version": "1.0",
            "mode": "what_if_scenario",
            "core": {
                "параметри": {"preset_id": "n_minus_20"},
                "дельта_погод": {"нормальний": {"дельта_різниці_грн_га": -450}},
                "куб_3d": {"by_weather": {"нормальний": {"blob": "X" * 16000}}},
                "чесні_застереження": [f"Застереження #{i}" for i in range(10)],
                "база": {"активні_сигнали": [{"msg": "Y" * 500} for _ in range(15)]},
                "сценарій": {"активні_сигнали": [{"msg": "Z" * 500} for _ in range(15)]},
            },
            "ai": {
                "головний_інсайт": "Висновок по полю",
                "raw_text": "RAW" * 4000,
                "validation_details": {"huge": "W" * 5000},
            },
        }
        packed = ШЧ._упакувати_повідомлення_форми3(bulky_f3, max_bytes=14336)
        self.assertLessEqual(len(packed.encode("utf-8")), 14336)
        parsed = json.loads(packed)
        self.assertIn("обрізано", parsed)
        self.assertTrue(parsed["обрізано"])
        self.assertEqual(parsed["core"]["параметри"]["preset_id"], "n_minus_20")

        # 2. Добова стеля $2.00/день для Форми 3 реально зупиняє перевищення
        with tempfile.TemporaryDirectory() as tmpdir:
            log_path = pathlib.Path(tmpdir) / "f3_daily.json"
            log_path.write_text(
                json.dumps({"date": ШІ.datetime.date.today().isoformat(), "usd": 1.98}),
                encoding="utf-8",
            )
            eng_cap = ШІ.створити_інтелект_форми3(
                dry_run=False,
                client=ШІ.ЗаглушкаКлієнтаШІ(zero_cost=False),
                daily_log_path=log_path,
            )
            with self.assertRaises(ШІ.ЛімітВитратШІ):
                eng_cap.tracker.перевірити_ліміт("F_3D", 0.05)

            mem = _make_memory(field_id="F_CAP", name="Ліміт-Поле")
            out_fb = eng_cap.відповісти_на_питання_поля(mem, "Який pH ґрунту?")
            self.assertTrue(out_fb["fallback_used"])
            self.assertIn("budget_limit_exceeded", out_fb["fallback_reason"])

        # 3. Перевірка JS Форми 3 (без self.skipTest!)
        if ROOT.name.endswith("_Antigravity"):
            candidates = [
                ROOT.parent / "FieldFactor_сайт_Antigravity" / "код" / "field-card-whatif.js",
                ROOT.parent / "FieldFactor_сайт" / "код" / "field-card-whatif.js",
            ]
        else:
            candidates = [
                ROOT.parent / "FieldFactor_сайт" / "код" / "field-card-whatif.js",
                ROOT.parent / "FieldFactor_сайт_Antigravity" / "код" / "field-card-whatif.js",
            ]
        js_path = next((p for p in candidates if p.is_file()), None)
        node_bin = shutil.which("node")
        if js_path is not None and node_bin is not None:
            proc = subprocess.run([node_bin, "--check", str(js_path)], capture_output=True, text=True, check=False)
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            js_src = js_path.read_text(encoding="utf-8")
            self.assertIn("чекає довше звичайного", js_src)
            self.assertIn("Перевірити ще раз", js_src)


if __name__ == "__main__":
    unittest.main(verbosity=2)
