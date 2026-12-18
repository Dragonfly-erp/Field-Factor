# -*- coding: utf-8 -*-
"""Хвиля 2 · Пакет W2-E: Автотести матриці протруйників (`пари_протруйників`),
фіксу `Number(null)` у `planning-*.js` та прототипу екрана `planning-execution.js`.

100% офлайн ($0.00), 0 пропусків (`skipTest` заборонено), 0 забороненої лексики.
"""
from __future__ import annotations

import importlib.util
import json
import pathlib
import re
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SITE = ROOT.parent / "FieldFactor_сайт_Antigravity" / "код"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.core.мозок import захист_варіанти as ЗВ
from app.core.мозок import захист_павутина as ЗП
from app.core.мозок import небо_ротації as НР
from app.core.мозок import пам_ять as ПМ
from app.core.мозок import посів_варіанти as ПВ


def _mk_memory(field_id: str = "f_w2e", area_ha: float = 60.0) -> ПМ.FieldMemoryView:
    return ПМ.FieldMemoryView(
        organization_id="org_w2e",
        farm_name="Тест W2-E",
        field_id=field_id,
        field_name="Поле W2-E",
        season=2025,
        as_of_date="2025-12-01",
        memory_revision="rev_w2e",
        area_ha=area_ha,
        atoms={},
        crop_history={2024: "Соя", 2025: "Пшениця озима"},
        yield_history={
            2024: {"yield_t_ha": 3.0, "crop": "Соя"},
            2025: {"yield_t_ha": 6.2, "crop": "Пшениця озима"},
        },
        peer_yields_by_year={},
        peer_records_by_year={},
        soil_zones=[{"zone_id": "Z1", "площа_га": area_ha, "pH": 6.5, "pH_H2O": 6.5, "OM": 3.6, "P": 18.0, "K": 120.0}],
        soil_raw_for_core={"pH": 6.5, "OM": 3.6, "P": 18.0, "K": 120.0},
        daily_weather_for_core={},
        weather_summary={},
        satellite_for_core={},
        farm_prices={},
        provenance_tag="test_w2e",
        warnings=[],
        missing_in_db=[],
        weather_meta={"lat": 49.9, "lon": 28.0},
        used_ai_ids=[],
        used_products=[],
        used_varieties=[],
    )


class TestWave2SeedTreatmentAndUISafety(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.nebo = НР.завантажити_небо()

    def test_01_seed_treatment_matrix_wireworms_and_rapeseed_honest(self) -> None:
        wireworm = [{"назва": "Дротяники (Elateridae)", "латина": "Elateridae spp.", "тип": "шкідник"}]
        for crop in ("Кукурудза", "Пшениця озима", "Соняшник"):
            res = ЗП.підібрати_протруйник_з_матриці(crop, wireworm, небо=self.nebo)
            self.assertEqual(res["статус"], "підібрано", msg=f"{crop}: {res}")
            self.assertTrue(res["рекомендовані_др"])
            self.assertTrue(res["джерела"])
            # Таксономічний міст Elateridae → Agriotes spp. зафіксований явно
            self.assertTrue(
                any(v.get("таксономічний_міст") == "Elateridae → Agriotes spp." for v in res["покриті_цілі"].values()),
                msg=f"{crop} bridge missing: {res}",
            )

        # Ріпак озимий має 0 пар протруйників → чесне «немає_даних_протруйників»
        res_rape = ЗП.підібрати_протруйник_з_матриці("Ріпак озимий", wireworm, небо=self.nebo)
        self.assertEqual(res_rape["статус"], "немає_даних_протруйників")
        self.assertEqual(res_rape["рекомендовані_др"], [])

    def test_02_seed_treatment_matrix_soy_diseases(self) -> None:
        soy_targets = [
            {"назва": "Синдром раптової смерті", "латина": "Fusarium virguliforme", "тип": "хвороба"},
            {"назва": "Фітофторозна гниль", "латина": "Phytophthora sojae", "тип": "хвороба"},
        ]
        res = ЗП.підібрати_протруйник_з_матриці("Соя", soy_targets, небо=self.nebo)
        self.assertEqual(res["статус"], "підібрано")
        self.assertGreaterEqual(len(res["покриті_цілі"]), 1)
        self.assertTrue(res["джерела"])

    def test_03_program_coverage_upgrades_wireworms_keeps_nematodes_unknown(self) -> None:
        targets = [
            {"назва": "Дротяники (Elateridae)", "латина": "Elateridae spp.", "тип": "шкідник"},
            {"назва": "Кореневі пратиленхові нематоди", "латина": "Pratylenchus penetrans", "тип": "шкідник"},
        ]
        seed_pick = ЗП.підібрати_протруйник_з_матриці("Кукурудза", targets, небо=self.nebo)
        cov = ЗП.оцінити_покриття_програми(
            "Кукурудза",
            заходи_5=[],
            sho_targets=targets,
            протруйник_др=seed_pick["рекомендовані_др"],
            небо=self.nebo,
        )
        by_nm = {x["назва"]: x for x in cov["покриття_шо"]}
        self.assertEqual(by_nm["Дротяники (Elateridae)"].get("спосіб_закриття"), "протруйник")
        self.assertIsNotNone(by_nm["Дротяники (Elateridae)"]["покриття_відс"])
        self.assertEqual(by_nm["Дротяники (Elateridae)"].get("таксономічний_міст"), "Elateridae → Agriotes spp.")
        # Нематоди без клітинок у обох матрицях лишаються чесним нулем/дірою (немає обробки), НЕ фейковим 90%!
        self.assertNotEqual(by_nm["Кореневі пратиленхові нематоди"].get("спосіб_закриття"), "протруйник")
        self.assertGreaterEqual(cov["кількість_підтверджено_протруйником"], 1)

    def test_04_s2_and_s4_solvers_seed_treatment_json_serializable(self) -> None:
        mem = _mk_memory()
        r2 = ПВ.оцінити_варіанти_посіву(mem, культура="Пшениця озима", target_season=2027)
        d2 = r2["варіанти"][0]["рішення_етапу"]
        self.assertIn("протруйник_матриця", d2)
        self.assertIn("протруйник_др", d2)
        self.assertEqual(d2["протруйник_матриця"]["статус"], "підібрано")

        r4 = ЗВ.оцінити_варіанти_захисту(mem, культура="Кукурудза", target_season=2027)
        d4 = r4["варіанти"][0]["рішення_етапу"]
        self.assertIn("протруйник_матриця", d4["павутина_ззр"])
        self.assertGreaterEqual(d4["павутина_ззр"].get("підтверджено_протруйником", 0), 1)
        self.assertGreater(len(json.dumps(d2["протруйник_матриця"], ensure_ascii=False)), 50)
        self.assertGreater(len(json.dumps(d4["павутина_ззр"], ensure_ascii=False)), 100)
        self.assertGreater(len(json.dumps(d4["покриття_шо"], ensure_ascii=False)), 50)

    def test_05_js_zero_bare_number_null_traps(self) -> None:
        for fn in ("planning-protection.js", "planning-harvest.js", "planning-tillage.js", "planning-nutrition.js", "planning-budget.js", "planning-execution.js"):
            p = SITE / fn
            lines = p.read_text(encoding="utf-8").splitlines()
            traps = [
                (i, ln.strip())
                for i, ln in enumerate(lines, 1)
                if "Number.isFinite(Number(" in ln and "const numOrNull =" not in ln
            ]
            self.assertEqual(traps, [], msg=f"Залишились пастки Number(null) у {fn}: {traps}")

    def test_06_js_node_check_all_modified_files(self) -> None:
        for fn in ("planning-execution.js", "planning-protection.js", "planning-harvest.js", "planning-tillage.js", "planning-nutrition.js", "menu.js"):
            p = SITE / fn
            proc = subprocess.run(["node", "--check", str(p)], capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, msg=f"node --check failed for {fn}: {proc.stderr}")

    def test_07_build_cabinet_includes_execution_and_zero_forbidden_lexicon(self) -> None:
        bc_txt = (SITE / "build_cabinet.cjs").read_text(encoding="utf-8")
        self.assertIn("'planning-execution.js'", bc_txt)
        menu_txt = (SITE / "menu.js").read_text(encoding="utf-8")
        self.assertIn("step=execution", menu_txt)
        # Перевірка 0 забороненої лексики у нових/змінених файлах
        for fp in (
            ROOT / "app" / "core" / "мозок" / "захист_павутина.py",
            SITE / "planning-execution.js",
            SITE / "planning-protection.js",
            SITE / "planning.php",
        ):
            txt = fp.read_text(encoding="utf-8")
            hits = re.findall(r"(прибут\w*|скаутинг\w*)", txt, flags=re.IGNORECASE)
            self.assertEqual(hits, [], msg=f"Заборонена лексика у {fp.name}: {hits}")

    def test_08_page_scanner_zero_errors_on_w2e_site_files(self) -> None:
        spec = importlib.util.spec_from_file_location("ff_scanner", ROOT / "перевірки" / "сканер_сторінок_планування.py")
        assert spec and spec.loader
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        for fn in ("planning-execution.js", "planning-protection.js", "planning-harvest.js", "planning-tillage.js", "planning-nutrition.js", "planning.php"):
            findings = mod.сканувати_файл(SITE / fn)
            errs = [f for f in findings if f[2] == "ПОМИЛКА"]
            self.assertEqual(errs, [], msg=f"Помилки сканера у {fn}: {errs}")


if __name__ == "__main__":
    unittest.main()
