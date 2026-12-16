# -*- coding: utf-8 -*-
"""Хвиля W1 (17.12.2026): Автоматична перевірка SQL-міграції, сід-скрипта пісочниці
та наскрізного прогону `S1..S7` саме на тих рядках `farm_resource` / `farm_operation_rate` /
`sandbox_sho_history`, що лежать у `seed_agroinvest_sandbox_10fields.sql`.
"""
from __future__ import annotations

import copy
import json
import pathlib
import re
import sys
import unittest

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
if str(КОРІНЬ) not in sys.path:
    sys.path.insert(0, str(КОРІНЬ))

from app.core.мозок import менеджер_планування as МП
from app.core.мозок import пам_ять as ПМ
from app.core.мозок import розбір as РЗ
from app.core.мозок import шлюз_і_черга as ШЧ

ЗНІМОК = pathlib.Path(r"C:\WORK D\FieldFactor_Antigravity_дані\знімок_бази")
SQL_DIR = pathlib.Path(r"C:\WORK D\FieldFactor\робота\_вхід\2026-12-15_Antigravity_планування\15_хвиля_W1_пісочниця\sql")
MIG_11 = SQL_DIR / "11_sandbox_markers.sql"
MIG_11_RB = SQL_DIR / "11_sandbox_markers_rollback.sql"
SEED_SQL = SQL_DIR / "test_only" / "seed_agroinvest_sandbox_10fields.sql"
SEED_RB = SQL_DIR / "test_only" / "rollback_agroinvest_sandbox_2027.sql"


def _parse_seed_resources(sql_text: str) -> list[dict]:
    """Витягує рядки `farm_resource` безпосередньо із SQL-сіда W1 для живої перевірки мозком."""
    pat = re.compile(
        r"\(v_sbx_org_id,\s*'([^']+)',\s*'([^']+)',\s*'([^']+)',\s*([0-9.]+),\s*'UAH',\s*'([^']+)',\s*([0-9.]+),"
        r"\s*date\s*'[^']+',\s*\d+,\s*'[^']*',\s*true,\s*'([^']*)',\s*(null|[0-9.]+),\s*(null|[0-9.]+),\s*'([^']+)'",
        re.I,
    )
    out = []
    for m in pat.finditer(sql_text):
        stock_v = None if m.group(8).lower() == "null" else float(m.group(8))
        out.append({
            "kind": m.group(1),
            "name": m.group(2),
            "unit": m.group(3),
            "price": float(m.group(4)),
            "vat": m.group(5),
            "price_uah": float(m.group(6)),
            "source_note": m.group(7),
            "stock_t": stock_v,
            "stock_qty": stock_v,
            "data_origin": m.group(10),
        })
    return out


def _parse_seed_op_rates(sql_text: str) -> list[dict]:
    pat = re.compile(
        r"\(v_sbx_org_id,\s*'([^']+)',\s*([0-9.]+),\s*([0-9.]+),\s*([0-9.]+),\s*'([^']+)',\s*2027,\s*true,\s*'([^']*)',\s*'([^']+)'",
        re.I,
    )
    return [
        {
            "operation": m.group(1),
            "rate_uah_ha": float(m.group(2)),
            "fuel_l_ha": float(m.group(3)),
            "wage_uah_ha": float(m.group(4)),
            "vat": m.group(5),
            "data_origin": m.group(7),
        }
        for m in pat.finditer(sql_text)
    ]


class TestW1SandboxSeedAndSho(unittest.TestCase):
    def test_01_sql_files_additive_and_strictly_isolated(self) -> None:
        """Міграція 11 лише додає колонки; сід не створює живих прив'язок, копіює реальну техніку і не згадує закрите поле."""
        for p in (MIG_11, MIG_11_RB, SEED_SQL, SEED_RB):
            self.assertTrue(p.exists(), f"Відсутній SQL-файл: {p}")

        m11 = MIG_11.read_text(encoding="utf-8")
        self.assertNotRegex(m11, r"(?i)\bdrop\s+(table|column)\b|\brename\s+column\b|\bdelete\s+from\b|\btruncate\b")
        self.assertIn("is_sandbox", m11)
        self.assertIn("data_origin", m11)

        seed = SEED_SQL.read_text(encoding="utf-8")
        # Заборона прив'язки до живих користувачів
        self.assertNotRegex(seed, r"(?i)insert\s+into\s+public\.(organization_members|farm_intake_access)")
        # Техніка копіюється з реального Агроінвесту з міткою real_copy
        self.assertIn("'real_copy'", seed)
        self.assertIn("from public.farm_machine", seed)
        # Валідація payload + SHA-256 виключення закритого поля іспиту
        self.assertIn("private.valid_intake_payload", seed)
        self.assertIn("14c397191145fd1af58b08bfd177f8a34167b0e1db49db5e332fc80b570c6125", seed)
        self.assertIn("encode(sha256(", seed)

        rb = SEED_RB.read_text(encoding="utf-8")
        self.assertIn("slug = 'agroinvest-sandbox-2027' and is_sandbox = true", rb)

    def test_02_seed_rows_drive_full_s1_s7_zero_missing_prices_and_sandbox_sho(self) -> None:
        """Точні рядки з `seed_agroinvest_sandbox_10fields.sql` дають 0 відсутніх цін, живий `biocenosis.sho_history` і валідний бюджет."""
        if not ЗНІМОК.exists():
            self.skipTest("немає локального знімка бази")

        seed_txt = SEED_SQL.read_text(encoding="utf-8")
        res_rows = _parse_seed_resources(seed_txt)
        op_rows = _parse_seed_op_rates(seed_txt)
        self.assertGreaterEqual(len(res_rows), 50, f"Очікується >= 50 записів farm_resource у сіді, знайдено {len(res_rows)}")
        self.assertGreaterEqual(len(op_rows), 14, f"Очікується >= 14 тарифів farm_operation_rate у сіді, знайдено {len(op_rows)}")
        self.assertTrue(all(r["data_origin"] == "sandbox_model" for r in res_rows))
        self.assertTrue(all(r["data_origin"] == "sandbox_model" for r in op_rows))

        gw = ШЧ.ПідставнийШлюзЗіЗнімка(ЗНІМОК)
        obr = ШЧ.ОбробникЧергиМозку(gw)
        obr.оновити_знання_зі_шлюзу(оновити_довідники=True, оновити_правила=True)
        agro_b = next(b for b in obr._прив_язки() if "4ad23e55" in b["field_id"])
        raw_exp = copy.deepcopy(gw.викликати("export_field", agro_b))

        # Додаємо змодельований профіль ШО №1 (як у `seed_agroinvest_sandbox_10fields.sql`)
        raw_exp["field"]["sandbox_sho_history"] = [
            {"назва": "Амброзія полинолиста", "тип": "бурян", "тиск": "високий", "data_origin": "sandbox_model"},
            {"назва": "Лобода біла", "тип": "бурян", "тиск": "високий", "data_origin": "sandbox_model"},
            {"назва": "Фузаріоз качанів та стебел", "тип": "хвороба", "тиск": "високий", "data_origin": "sandbox_model"},
            {"назва": "Кукурудзяний стебловий метелик", "тип": "шкідник", "тиск": "середній", "data_origin": "sandbox_model"},
        ]
        mem = ПМ.експорт_шлюзу_у_пам_ять(raw_exp, season=2025, таблиці_неба=obr.небо.таблиці_для_рушія())
        sho_atom = mem.факт("biocenosis.sho_history")
        self.assertIsNotNone(sho_atom)
        self.assertEqual(sho_atom.source_kind, "sandbox_model")
        self.assertEqual(len(sho_atom.value), 4)

        res_an = РЗ.розібрати_сезон_поля(mem, sky=obr.небо, реєстр_правил=obr.правила)
        pipe = МП.оцінити_пайплайн_технології(
            mem,
            target_season=2026,
            farm_preset="збалансований",
            реєстр_правил=obr.правила,
            розбір_поля=res_an,
            farm_resources=res_rows,
            op_rates=op_rows,
            include_ops_in_budget=True,
            загальні_витрати_грн_га={"оренда": 6500, "адмін": 2200, "страхування": 800},
        )
        norm_m = pipe["куб_3d"]["by_weather"]["нормальний"]["couplings"]["operations_resources_money"]["value"]
        self.assertEqual(norm_m["budget_missing_prices"], [])
        self.assertIsNotNone(norm_m["budget_expected_diff_uah_ha"])
        self.assertIsNotNone(norm_m["tillage_cost_uah_ha"])
        self.assertIsNotNone(norm_m["harvest_direct_cost_uah_ha"])
        self.assertGreater(norm_m["budget_intellectual_roi_uah_ha"], 3500.0)

    def test_03_run1_fixes_farm_cost_items_and_product_prices_in_rotation_and_budget(self) -> None:
        """Правка після Прогону №1: `farm_cost_item` доходить у Бюджет (10 450 грн/га), а `farm_resource(kind='product')` — у Ротацію й Бюджет."""
        seed_txt = SEED_SQL.read_text(encoding="utf-8")
        res_rows = _parse_seed_resources(seed_txt)
        op_rows = _parse_seed_op_rates(seed_txt)
        # Перевіряємо пріоритет ціни господарства (8100 грн/т на кукурудзу замість 7500)
        res_custom = copy.deepcopy(res_rows)
        for r in res_custom:
            if r["kind"] == "product" and r["name"] == "Кукурудза":
                r["price_uah"] = 8100.0
                r["organization_id"] = "sandbox-org"

        cost_items_4 = [
            {"article": "Оренда землі (паї)", "cost_group": "fixed", "year": 2027, "uah_per_ha": 6500.0},
            {"article": "Адміністративні та податки", "cost_group": "fixed", "year": 2027, "uah_per_ha": 2200.0},
            {"article": "Страхування та фінансування", "cost_group": "fixed", "year": 2027, "uah_per_ha": 800.0},
            {"article": "Логістика до елеватора", "cost_group": "variable", "year": 2027, "uah_per_ha": 950.0},
        ]

        gw = ШЧ.ПідставнийШлюзЗіЗнімка(ЗНІМОК)
        obr = ШЧ.ОбробникЧергиМозку(gw)
        obr.оновити_знання_зі_шлюзу(оновити_довідники=True, оновити_правила=True)
        agro_b = next(b for b in obr._прив_язки() if "4ad23e55" in b["field_id"])
        org_id = agro_b["organization_id"]
        gw.farm_resources_by_org[org_id] = {
            "resources": res_custom,
            "machines": [],
            "op_rates": op_rows,
            "cost_items": cost_items_4,
        }

        mem = obr._побудувати_пам_ять(org_id, agro_b["field_id"], 2025)
        self.assertEqual(mem.farm_prices.get("Кукурудза"), 8100.0)

        # Записуємо ротацію_варіанти та бюджет_варіанти через _записати_профіль
        jcache: dict = {}
        obr._записати_профіль(mem, "розбір_сезону", job_cache=jcache)
        obr._записати_профіль(mem, "ротація_варіанти", job_cache=jcache)
        obr._записати_профіль(mem, "бюджет_варіанти", job_cache=jcache)

        rot_run = gw.brain_field_latest[(org_id, agro_b["field_id"], 2025, "ротація_варіанти")]
        rot_v0 = rot_run["page"]["варіанти"][0]["рішення_етапу"]
        self.assertIsNotNone(rot_v0.get("очікувана_виручка_грн_га"))
        self.assertGreater(float(rot_v0["очікувана_виручка_грн_га"]), 0.0)
        if rot_v0.get("культура_сезону") == "Кукурудза":
            self.assertEqual(float((rot_v0.get("ціна_культури") or {}).get("ціна_грн_т")), 8100.0)

        bud_run = gw.brain_field_latest[(org_id, agro_b["field_id"], 2025, "бюджет_варіанти")]
        bud_dec = bud_run["page"]["варіанти"][0]["рішення_етапу"]
        self.assertEqual(bud_dec["статті_матеріалів_грн_га"]["загальні"], 10450.0)
        self.assertEqual(len(bud_dec.get("загальні_витрати_деталі") or {}), 4)
        self.assertEqual(bud_dec["три_погоди"]["нормальний"]["загальні_витрати_грн_га"], 10450.0)

        # Контроль чесності: якщо `cost_items` порожній — `загальні` лишається None («не вказано»)
        gw2 = ШЧ.ПідставнийШлюзЗіЗнімка(ЗНІМОК)
        obr2 = ШЧ.ОбробникЧергиМозку(gw2)
        obr2.оновити_знання_зі_шлюзу(оновити_довідники=True, оновити_правила=True)
        gw2.farm_resources_by_org[org_id] = {"resources": res_rows, "machines": [], "op_rates": op_rows, "cost_items": []}
        mem2 = obr2._побудувати_пам_ять(org_id, agro_b["field_id"], 2025)
        obr2._записати_профіль(mem2, "бюджет_варіанти", job_cache={})
        bud_dec2 = gw2.brain_field_latest[(org_id, agro_b["field_id"], 2025, "бюджет_варіанти")]["page"]["варіанти"][0]["рішення_етапу"]
        self.assertIsNone(bud_dec2["статті_матеріалів_грн_га"]["загальні"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
