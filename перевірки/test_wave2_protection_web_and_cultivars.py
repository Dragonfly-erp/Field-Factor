# -*- coding: utf-8 -*-
"""Хвиля 2 · Пакет W2-C: Автотести павутини ефективності ЗЗР (S4) і розумного підбору сортів (S2).

100% офлайн ($0.00), 0 пропусків (`skipTest` заборонено), 0 забороненої лексики.
"""
from __future__ import annotations

import json
import pathlib
import re
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.core import матриця_ефективності as МЕ
from app.core.мозок import захист_варіанти as ЗВ
from app.core.мозок import захист_павутина as ЗП
from app.core.мозок import менеджер_планування as МП
from app.core.мозок import небо_ротації as НР
from app.core.мозок import пам_ять as ПМ
from app.core.мозок import посів_варіанти as ПВ
from app.core.мозок import посів_підбір as ППД


def _mk_memory(
    *,
    field_id: str = "w2c_test_field",
    area_ha: float = 50.0,
    crop_history: dict[int, str] | None = None,
    atoms: dict[str, object] | None = None,
    lat: float | None = 49.9,
    lon: float | None = 28.0,
    daily_weather: dict[str, dict[str, float]] | None = None,
    soil_zones: list[dict[str, object]] | None = None,
) -> ПМ.FieldMemoryView:
    atom_map: dict[str, ПМ.AtomRecord] = {}
    for k, v in (atoms or {}).items():
        atom_map[k] = ПМ.AtomRecord(
            atom_key=k,
            value=v,
            status="known",
            date_event="2025-12-01",
            date_known="2025-12-01",
            source_kind="test",
            source_ref="test_w2c",
            unit=None,
            zone_id=None,
            notes=None,
        )
    wm: dict[str, object] = {}
    if lat is not None:
        wm["lat"] = lat
    if lon is not None:
        wm["lon"] = lon
    return ПМ.FieldMemoryView(
        organization_id="org_w2c",
        farm_name="Тест W2-C",
        field_id=field_id,
        field_name="Поле W2-C",
        season=2025,
        as_of_date="2025-12-01",
        memory_revision="rev_w2c_1",
        area_ha=area_ha,
        atoms=atom_map,
        crop_history=crop_history or {2023: "Пшениця озима", 2024: "Соя", 2025: "Пшениця озима"},
        yield_history={
            2023: {"yield_t_ha": 6.1, "crop": "Пшениця озима"},
            2024: {"yield_t_ha": 3.1, "crop": "Соя"},
            2025: {"yield_t_ha": 6.4, "crop": "Пшениця озима"},
        },
        peer_yields_by_year={},
        peer_records_by_year={},
        soil_zones=soil_zones if soil_zones is not None else [{"id": "z1", "share": 1.0, "ph": 6.6, "humus": 3.8, "soil_type": "чорнозем типовий"}],
        soil_raw_for_core={"ph": 6.6, "humus": 3.8, "soil_type": "чорнозем типовий"},
        daily_weather_for_core=daily_weather or {},
        weather_summary={},
        satellite_for_core={},
        farm_prices={},
        provenance_tag="test_w2c",
        warnings=[],
        missing_in_db=[],
        weather_meta=wm,
        used_ai_ids=[],
        used_products=[],
        used_varieties=[],
    )


class TestWave2ProtectionWebAndCultivars(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.nebo = НР.завантажити_небо()

    def test_01_s4_efficacy_matrix_real_ratings_and_honest_unknown(self) -> None:
        # Реальна авторитетна пара для кукурудзи (Echinochloa crus-galli × нікосульфурон)
        res_ok = ЗП.оцінити_дію_на_обʼєкт(
            "Кукурудза",
            ["нікосульфурон"],
            {"назва": "Плоскуха звичайна", "латина": "Echinochloa crus-galli", "тип": "бур'ян"},
            клас_обробки="гербіцид",
            небо=self.nebo,
        )
        self.assertTrue(res_ok["знайдено"], msg=f"Очікували реальну оцінку матриці: {res_ok}")
        self.assertIn(res_ok["клас"], ("висока", "добра", "середня", "слабка", "немає дії"))
        self.assertIsNotNone(res_ok["джерело"])
        self.assertIsNotNone(res_ok["покриття_відс"])

        # Непідтримувана культура (ячмінь) → чесне «невідомо», нуль вигаданих відсотків
        res_unk_crop = ЗП.оцінити_дію_на_обʼєкт(
            "Ячмінь ярий",
            ["нікосульфурон"],
            {"назва": "Плоскуха звичайна", "латина": "Echinochloa crus-galli", "тип": "бур'ян"},
            небо=self.nebo,
        )
        self.assertFalse(res_unk_crop["знайдено"])
        self.assertEqual(res_unk_crop["клас"], "невідомо")
        self.assertIsNone(res_unk_crop["покриття_відс"])

        # Неіснуюча д.р. → чесне «невідомо»
        res_unk_ai = ЗП.оцінити_дію_на_обʼєкт(
            "Кукурудза",
            ["вигаданий_препарат_xyz"],
            {"назва": "Плоскуха звичайна", "латина": "Echinochloa crus-galli", "тип": "бур'ян"},
            небо=self.nebo,
        )
        self.assertFalse(res_unk_ai["знайдено"])
        self.assertIsNone(res_unk_ai["ранг"])
        self.assertIsNone(res_unk_ai["покриття_відс"])

    def test_02_s4_ai_iso_alias_mapping_coverage(self) -> None:
        all_me_ais: set[str] = set()
        for c in МЕ.ПАКЕТИ:
            m = МЕ.побудувати(c)
            for (_, ai_key) in m["пари"]:
                for part in ai_key.split("+"):
                    all_me_ais.add(part.strip().lower())

        uniq_ais = sorted({
            a for slots in ЗВ._СХЕМИ_КУЛЬТУР.values()
            for cands in slots.values()
            for cand in cands
            for a in (cand.get("ais") or [])
        })
        matched = 0
        for a in uniq_ais:
            en_tokens = ЗП.нормалізувати_др_в_англ(a, небо=self.nebo)
            if any(t in all_me_ais for t in en_tokens):
                matched += 1
        # Перевірка 4 конкретних ISO-аліасів із аудиту
        self.assertIn("s-metolachlor", ЗП.нормалізувати_др_в_англ("S-метолахлор", небо=self.nebo))
        self.assertIn("dimethenamid-p", ЗП.нормалізувати_др_в_англ("диметенамід-П", небо=self.nebo))
        self.assertIn("prometryn", ЗП.нормалізувати_др_в_англ("прометрин", небо=self.nebo))
        self.assertIn("fluazifop-p-butyl", ЗП.нормалізувати_др_в_англ("флуазифоп-П-бутил", небо=self.nebo))
        self.assertGreaterEqual(matched, 42, msg=f"Покриття д.р. у матриці замале: {matched}/{len(uniq_ais)}")

    def test_03_s4_multitarget_set_cover_and_owner_laws(self) -> None:
        weeds = [
            {"назва": "Плоскуха звичайна", "латина": "Echinochloa crus-galli", "тип": "бур'ян"},
            {"назва": "Лобода біла", "латина": "Chenopodium album", "тип": "бур'ян"},
            {"назва": "Щириця звичайна", "латина": "Amaranthus retroflexus", "тип": "бур'ян"},
        ]
        web = ЗП.підібрати_павутину_захисту(
            "Соя",
            weeds,
            клас_обробки="гербіцид",
            заборонені_маркери=("імазамокс", "імазетапір", "імазапір", "імазапік"),
            заблоковані_соло_moa=("HRAC:2",),
            sdhi_ліміт=1,
            небо=self.nebo,
            макс_проходів=2,
        )
        self.assertEqual(web["статус"], "підібрано")
        self.assertGreaterEqual(len(web["обрані_проходи"]), 1)
        self.assertGreater(web["частка_покриття_відс"] or 0, 0)
        # Жодного забороненого IMI та жодної соло-групи HRAC:2
        for ps in web["обрані_проходи"]:
            for ai in ps["речовини"]:
                self.assertFalse(any(b in ai for b in ("imazamox", "imazethapyr", "imazapyr", "imazapic")), msg=f"Заборонений IMI у set-cover: {ps}")
            if len(ps["речовини"]) == 1:
                self.assertNotEqual(ps["moa_codes"], ["HRAC:2"], msg=f"Заблокований соло MoA HRAC:2: {ps}")

        # Ліміт SDHI ≤ 1 для фунгіцидів
        diseases = [
            {"назва": "Септоріоз листя", "латина": "Zymoseptoria tritici", "тип": "хвороба"},
            {"назва": "Бура іржа", "латина": "Puccinia triticina", "тип": "хвороба"},
        ]
        web_f = ЗП.підібрати_павутину_захисту(
            "Пшениця озима",
            diseases,
            клас_обробки="фунгіцид",
            sdhi_ліміт=1,
            небо=self.nebo,
            макс_проходів=2,
        )
        sdhi_passes = sum(1 for ps in web_f["обрані_проходи"] if ps.get("is_sdhi"))
        self.assertLessEqual(sdhi_passes, 1)

    def test_04_s4_solver_wired_to_matrix_and_preserves_prometryn_law(self) -> None:
        mem_chern = _mk_memory(field_id="w2c_chern", soil_zones=[{"id": "z1", "share": 1.0, "ph": 6.6, "humus": 4.2, "soil_type": "чорнозем"}])
        r_soy = ЗВ.оцінити_варіанти_захисту(mem_chern, культура="Соя", target_season=2027, сценарій_погоди="нормальний")
        ріш = r_soy["варіанти"][0]["рішення_етапу"]
        self.assertIn("павутина_ззр", ріш)
        self.assertEqual(ріш["павутина_ззр"]["культура_матриці"], "соя")
        self.assertIsInstance(ріш["павутина_ззр"]["set_cover"], dict)
        # На чорноземі прометрин не відхиляється
        self.assertEqual(ріш["відхилені_схеми_паспортом"], [])
        # У кожному записі покриття ШО є ключ `клас_ефективності` (замість хардкоду 74/90/95)
        for row in ріш["покриття_шо"]:
            self.assertIn("клас_ефективності", row)
            self.assertIn("джерело_ефективності", row)

        # Піщаний + низький гумус + вологий рік → прометрин у економ-схемі блокується/замінюється
        mem_sand = _mk_memory(
            field_id="w2c_sand",
            soil_zones=[{
                "zone_id": "Z1", "площа_га": 50.0, "pH": 6.0, "pH_H2O": 6.0,
                "OM": 1.4, "CEC": 9.0, "clay_pct": 9.0, "глина": 9.0,
                "texture": "пісок / легкий супісок", "soil_type": "пісок / легкий супісок",
            }],
        )
        mem_sand.soil_raw_for_core = {"pH": 6.0, "OM": 1.4, "CEC": 9.0, "clay_pct": 9.0, "texture": "пісок / легкий супісок"}
        r_sand = ЗВ.оцінити_варіанти_захисту(mem_sand, культура="Соя", target_season=2027, сценарій_погоди="вологий")
        eco_sand = next(v for v in r_sand["варіанти"] if v["рішення_етапу"]["пресет"] == "економ")
        self.assertGreaterEqual(len(eco_sand["рішення_етапу"]["відхилені_схеми_паспортом"]), 1)

    def test_05_s2_agrozone_suitability_from_csv(self) -> None:
        mem_steppe = _mk_memory(lat=46.6, lon=32.6, atoms={"field.agrozone": "Степ"})
        res_s = ППД.підібрати_розумні_сорти("Кукурудза", mem_steppe, топ_n=5)
        self.assertEqual(res_s["агрозона"], "Степ")
        self.assertEqual(res_s["статус"], "підібрано")
        self.assertTrue(len(res_s["топ_кандидати"]) >= 1)
        top_s = res_s["обраний"]
        self.assertNotEqual(top_s["придатний_зоні"], False, msg=f"Непридатний гібрид опинився першим у Степу: {top_s}")

        mem_pol = _mk_memory(lat=51.1, lon=28.8, atoms={"field.agrozone": "Полісся"})
        res_p = ППД.підібрати_розумні_сорти("Кукурудза", mem_pol, топ_n=5)
        self.assertEqual(res_p["агрозона"], "Полісся")
        self.assertNotEqual(res_p["обраний"]["придатний_зоні"], False)

    def test_06_s2_corn_fao_gdd_duval_and_flowering_heat_vpd(self) -> None:
        # Прохолодний рік (низький GDD) без RH → чесний vpd_статус="немає_даних_RH", Дюваль попереджає про ФАО 380
        mem_cool = _mk_memory(
            lat=51.2,
            atoms={"weather.gdd10_sum": 1220.0, "weather.flowering_days_ge_32c": 1.0},
        )
        kl_cool = ППД.порахувати_клімат_сівби(mem_cool)
        self.assertEqual(kl_cool["vpd_статус"], "немає_даних_RH")
        self.assertIsNone(kl_cool["vpd_flowering_p80_kpa"])
        m_cool = ППД.розрахувати_модель_фао_кукурудзи(kl_cool, "Полісся")
        self.assertFalse(m_cool["ризик_спеки_цвітіння"])
        self.assertTrue(m_cool["ризик_досушування_дуваль_380"]["високий_ризик_досушування"])
        self.assertGreater(m_cool["ризик_досушування_дуваль_380"]["надлишок_вологи_оцінка_відс"], 1.8)

        # Спека + високий VPD у цвітінні → зсув ФАО у раніший бік і зсув сівби -5 діб
        mem_hot = _mk_memory(
            lat=47.2,
            atoms={"weather.gdd10_sum": 1620.0, "weather.flowering_days_ge_32c": 9.0, "weather.vpd_flowering_kpa": 2.95},
        )
        kl_hot = ППД.порахувати_клімат_сівби(mem_hot)
        m_hot = ППД.розрахувати_модель_фао_кукурудзи(kl_hot, "Степ")
        self.assertTrue(m_hot["ризик_спеки_цвітіння"])
        self.assertLess(m_hot["зсув_фао_через_спеку"], 0)
        self.assertLess(m_hot["рекомендований_фао_макс"], m_hot["базовий_фао_макс"])
        self.assertEqual(m_hot["рекомендація_зсув_сівби_днів"], -5)

    def test_07_s2_soybean_photoperiod_latitude_model(self) -> None:
        m_north = ППД.розрахувати_модель_фотоперіоду_сої(51.0, {})
        self.assertEqual(m_north["статус"], "пораховано")
        self.assertEqual(m_north["допустимі_групи"], ["000", "00"])
        self.assertIn("I", m_north["ризиковані_групи"])

        m_south = ППД.розрахувати_модель_фотоперіоду_сої(46.5, {})
        self.assertEqual(m_south["допустимі_групи"], ["0", "I"])

        m_none = ППД.розрахувати_модель_фотоперіоду_сої(None, {})
        self.assertEqual(m_none["статус"], "немає_координат")
        self.assertIsNone(m_none["допустимі_групи"])

    def test_08_s2_sho_resistance_excludes_absent_and_coboru_bridge_honesty(self) -> None:
        # Соняшник із «Orobanche cumana — відсутня» НЕ має отримувати бонус за стійкість до вовчка
        pos = ППД._ознаки_стійкості_реальні(
            {"ознаки_стійкості": {"опис_стійкість_вовчок": "Orobanche cumana — відсутня"}},
            None,
        )
        self.assertEqual(pos, {})

        # COBORU міст завжди містить чесний `статус_мосту` та `джерело_pdf`
        co_idx = ППД._завантажити_coboru_кукурудза()
        self.assertGreater(len(co_idx), 10)
        sample_co = next(iter(co_idx.values()))
        self.assertIn("не доказ генотипу", sample_co["статус_мосту"])
        self.assertIn("статус_мосту", sample_co)
        self.assertIn("джерело_pdf", sample_co)

    def test_09_s2_farm_resource_priority_and_honest_unknown_no_geometry(self) -> None:
        # Без координат і без погоди — чесні None без падіння
        mem_empty = _mk_memory(lat=None, lon=None, daily_weather={})
        res_empty = ППД.підібрати_розумні_сорти("Кукурудза", mem_empty, топ_n=3)
        self.assertIsNone(res_empty["агрозона"])
        self.assertIsNone(res_empty["широта_lat"])
        self.assertEqual(res_empty["клімат_сівби"]["статус"], "немає_даних_погоди")

        # Пріоритет наявного насіння господарства за точною назвою
        base_corn = (self.nebo.get("cultivars_by_crop") or {}).get("Кукурудза") or []
        if base_corn:
            target_name = str(base_corn[3]["назва"]) if len(base_corn) > 3 else str(base_corn[0]["назва"])
            mem_res = _mk_memory(lat=49.9, lon=28.0)
            res_p = ППД.підібрати_розумні_сорти("Кукурудза", mem_res, farm_seed_names=[target_name], топ_n=10)
            hit = next((c for c in res_p["топ_кандидати"] if c.get("назва") == target_name), None)
            self.assertIsNotNone(hit)
            self.assertTrue(hit["є_в_ресурсах_господарства"])
            self.assertEqual(hit["розшифровка_балу"]["ресурси_господарства"], 15)

    def test_10_w2c_end_to_end_pipeline_json_and_zero_forbidden_lexicon(self) -> None:
        mem = _mk_memory(
            field_id="w2c_e2e_corn",
            lat=49.9,
            lon=28.0,
            atoms={"weather.gdd10_sum": 1480.0, "weather.flowering_days_ge_32c": 4.0},
        )
        r_s2 = ПВ.оцінити_варіанти_посіву(mem, культура="Кукурудза", target_season=2027)
        r_s4 = ЗВ.оцінити_варіанти_захисту(mem, культура="Кукурудза", target_season=2027)
        s2_dec = ((r_s2.get("варіанти") or [{}])[0]).get("рішення_етапу") or {}
        s4_dec = ((r_s4.get("варіанти") or [{}])[0]).get("рішення_етапу") or {}
        self.assertIn("розумний_підбір_сорту", s2_dec)
        self.assertIn("модель_фао_спека_vpd", s2_dec)
        self.assertIn("павутина_ззр", s4_dec)

        res_pipe = МП.оцінити_пайплайн_технології(mem, target_season=2027, farm_preset="збалансований")
        self.assertIn("обраний_пакет", res_pipe)
        self.assertIn("радари_етапів", res_pipe["обраний_пакет"])
        self.assertIn("посів", res_pipe["обраний_пакет"]["радари_етапів"])
        self.assertIn("захист", res_pipe["обраний_пакет"]["радари_етапів"])

        # 100% JSON-серіалізованість
        dumped = json.dumps(res_pipe, ensure_ascii=False)
        self.assertGreater(len(dumped), 500)

        # 0 забороненої лексики у нових модулях
        for rel in (
            "app/core/мозок/захист_павутина.py",
            "app/core/мозок/посів_підбір.py",
        ):
            txt = (ROOT / rel).read_text(encoding="utf-8")
            hits = re.findall(r"(прибут\w*|скаутинг\w*)", txt, flags=re.IGNORECASE)
            self.assertEqual(hits, [], msg=f"Заборонена лексика у {rel}: {hits}")


if __name__ == "__main__":
    unittest.main()
