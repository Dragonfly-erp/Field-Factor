# -*- coding: utf-8 -*-
"""Форма 3 · Варіант В: Пробний запуск пульта «Що-якщо» та контекстного питання «Чому?» на полі ZH_01_172.

Використання:
  • Без мережі і витрат ($0.00):
      setup/run_tests.py --child перевірки/smoke_form3_whatif_qa.py --dry-run
  • Живий прогін через Anthropic API (стеля $0.20/What-If, $0.05/QA, $2.00/день):
      setup/run_tests.py --child перевірки/smoke_form3_whatif_qa.py --live
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
if str(КОРІНЬ) not in sys.path:
    sys.path.insert(0, str(КОРІНЬ))

from app.core.мозок import інтелект_ші as ШІ
from app.core.мозок import шлюз_і_черга as ШЧ

ЗНІМОК = pathlib.Path(r"C:\WORK D\FieldFactor_Antigravity_дані\знімок_бази")

РЕСУРСИ_ПРОБИ = [
    {"kind": "seed", "name": "23М", "crop": "Кукурудза", "price_uah": 5200, "unit": "п.о.", "stock_qty": 25},
    {"kind": "fertilizer", "name": "КАС-32", "price_uah": 18500, "unit": "т", "stock_t": 5},
    {"kind": "fertilizer", "name": "Амофос", "price_uah": 34000, "unit": "т"},
    {"kind": "fertilizer", "name": "Калій хлористий KALIMOP gran (60er Kali gran)", "price_uah": 24000, "unit": "т", "stock_t": 4},
    {"kind": "pesticide", "name": "Термейз", "price_uah": 680, "unit": "л"},
    {"kind": "pesticide", "name": "Цитата", "price_uah": 1150, "unit": "л"},
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Smoke-перевірка Форми 3 (Варіант В: Пульт «Що-якщо» + Контекстні питання)")
    grp = parser.add_mutually_exclusive_group()
    grp.add_argument("--dry-run", action="store_true", help="Автономна проба без мережі ($0.00)")
    grp.add_argument("--live", action="store_true", help="Живий виклик Anthropic API (до $0.20)")
    parser.add_argument("--snapshot", type=str, default=str(ЗНІМОК), help="Шлях до локального знімка бази")
    args = parser.parse_args()

    dry = not bool(args.live)
    gw = ШЧ.ПідставнийШлюзЗіЗнімка(args.snapshot)
    worker = ШЧ.ОбробникЧергиМозку(gw, ai_enabled=True, ai_dry_run=dry)
    worker.оновити_знання_зі_шлюзу(оновити_довідники=True, оновити_правила=True)
    b = next(x for x in worker._прив_язки() if "4ad23e55" in x["field_id"])
    gw.farm_resources_by_org[b["organization_id"]] = {"resources": РЕСУРСИ_ПРОБИ, "machines": [], "op_rates": [], "cost_items": []}
    mem = worker._побудувати_пам_ять(b["organization_id"], b["field_id"], 2025, примусово_експорт=True)
    farm_nm = str(b.get("farm") or "")

    eng = ШІ.створити_інтелект_форми3(dry_run=dry)
    r_whatif = worker.виконати_сценарій_що_якщо(
        mem,
        {"preset_id": "price_minus_15"},
        farm_name=farm_nm,
        with_ai=True,
        dry_run=dry,
        ai_engine=eng,
    )
    r_qa_fact = worker.відповісти_на_питання_поля(
        mem,
        "Чому ядро обрало цю культуру на полі?",
        farm_name=farm_nm,
        dry_run=dry,
        ai_engine=eng,
    )
    r_qa_bridge = worker.відповісти_на_питання_поля(
        mem,
        "А якщо зменшити азот на 20%?",
        farm_name=farm_nm,
        dry_run=dry,
        ai_engine=eng,
    )

    report = {
        "mode": "dry_run" if dry else "live",
        "field": mem.field_name,
        "what_if": {
            "verdict": r_whatif["ai"]["вердикт_сценарію"],
            "fallback_used": r_whatif["ai"]["fallback_used"],
            "verified_numbers_ratio": r_whatif["ai"]["validation"]["verified_numbers_ratio"],
            "delta_normal_uah_ha": r_whatif["core"]["дельта_погод"]["нормальний"]["дельта_різниці_грн_га"],
            "cost_usd": r_whatif["ai"]["ai_meta"]["cost_usd"],
        },
        "qa_fact": {
            "mode": r_qa_fact["ai"]["режим_відповіді"],
            "fallback_used": r_qa_fact["ai"]["fallback_used"],
            "verified_numbers_ratio": r_qa_fact["ai"]["validation"]["verified_numbers_ratio"],
            "cost_usd": r_qa_fact["ai"]["ai_meta"]["cost_usd"],
        },
        "qa_bridge": {
            "mode": r_qa_bridge["ai"]["режим_відповіді"],
            "proposed": r_qa_bridge["ai"]["пропонований_сценарій"],
            "fallback_used": r_qa_bridge["ai"]["fallback_used"],
            "cost_usd": r_qa_bridge["ai"]["ai_meta"]["cost_usd"],
        },
        "usage_summary": eng.зведення_витрат(),
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
