# -*- coding: utf-8 -*-
"""Контрольований smoke-тест Хвилі W2 на 1 полі (`ZH_01_172 · Карпівці`) із звітом вартості USD.

За замовчуванням працює в режимі `--dry-run` (`$0.00`, без інтернету і без API-ключа).
Живий виклик Anthropic API виконується ЛИШЕ за явним прапорцем `--live` (для Claude Code / Власника
після встановлення ключа Anthropic у DPAPI / Windows Credential Manager / `ANTHROPIC_API_KEY`).

Приклад:
  Dry-run ($0):  runtime/python.exe -X utf8 -B перевірки/smoke_w2_live_field.py
  Live (≤$0.50): runtime/python.exe -X utf8 -B перевірки/smoke_w2_live_field.py --live --max-usd 0.50
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
if str(КОРІНЬ) not in sys.path:
    sys.path.insert(0, str(КОРІНЬ))

from app.core.мозок import бюджет_варіанти as БВар
from app.core.мозок import інтелект_ші as ШІ
from app.core.мозок import менеджер_планування as МП
from app.core.мозок import розбір as РЗ
from app.core.мозок import шлюз_і_черга as ШЧ

ЗНІМОК_ТИПОВИЙ = pathlib.Path(r"C:\WORK D\FieldFactor_Antigravity_дані\знімок_бази")


def main() -> int:
    parser = argparse.ArgumentParser(description="Smoke-тест W2 Anthropic AI на 1 полі (ZH_01_172)")
    parser.add_argument("--live", action="store_true", help="Виконати реальний виклик Anthropic API (інакше --dry-run)")
    parser.add_argument("--opus", action="store_true", help="Перевірити точковий аудит на claude-opus-5-5")
    parser.add_argument("--max-usd", type=float, default=0.50, help="Жорстка стеля витрат USD (типово 0.50)")
    parser.add_argument("--знімок", type=str, default=str(ЗНІМОК_ТИПОВИЙ), help="Шлях до локального знімка бази")
    args = parser.parse_args()

    snap = pathlib.Path(args.знімок)
    if not snap.exists():
        print(json.dumps({"ok": False, "error": f"знімок бази не знайдено: {snap}"}, ensure_ascii=False))
        return 2

    gw = ШЧ.ПідставнийШлюзЗіЗнімка(snap)
    obr = ШЧ.ОбробникЧергиМозку(gw)
    obr.оновити_знання_зі_шлюзу(оновити_довідники=True, оновити_правила=True)
    agro_b = next(b for b in obr._прив_язки() if "4ad23e55" in b["field_id"])
    mem = obr._побудувати_пам_ять(agro_b["organization_id"], agro_b["field_id"], 2025, примусово_експорт=True)

    res_an = РЗ.розібрати_сезон_поля(mem, sky=obr.небо, реєстр_правил=obr.правила)
    res_pipe = МП.оцінити_пайплайн_технології(
        mem,
        target_season=2026,
        farm_preset="збалансований",
        реєстр_правил=obr.правила,
        розбір_поля=res_an,
    )
    bud_out = БВар.оцінити_бюджет_поля(mem, target_season=2026, реєстр_правил=obr.правила)
    farm_agg = БВар.звести_бюджет_господарства([bud_out])

    eng = ШІ.ІнтелектШІ(
        dry_run=not args.live,
        max_usd_per_field=float(args.max_usd),
        max_usd_per_run=float(args.max_usd),
        auto_escalate_opus=False,
    )
    out_a = eng.пояснити_розбір_поля(mem, res_an, farm_name=str(agro_b.get("farm") or ""), use_opus=args.opus)
    out_b = eng.крос_аудит_планування(mem, res_pipe, rozbir_res=res_an, budget_res=bud_out, farm_name=str(agro_b.get("farm") or ""), use_opus=args.opus)
    out_c = eng.резюме_господарства(farm_agg, field_summaries=[{"field_id": mem.field_id, "field_name": mem.field_name, "area_ha": mem.area_ha}], organization_name=str(agro_b.get("farm") or ""), use_opus=args.opus)

    summary = {
        "mode": "live" if args.live else "dry-run",
        "field": "ZH_01_172",
        "outputs": {
            "field_review": {
                "джерело": out_a["джерело"],
                "fallback_used": out_a["fallback_used"],
                "оцінка_ШІ_не_перевірено": out_a["оцінка_ШІ_не_перевірено"],
                "verified_numbers_ratio": out_a["validation"]["verified_numbers_ratio"],
                "model": out_a["ai_meta"]["model"],
                "cost_usd": out_a["ai_meta"]["cost_usd"],
            },
            "planning_audit": {
                "джерело": out_b["джерело"],
                "fallback_used": out_b["fallback_used"],
                "оцінка_ШІ_не_перевірено": out_b["оцінка_ШІ_не_перевірено"],
                "узгодженість": out_b["загальна_оцінка_узгодженості"],
                "verified_numbers_ratio": out_b["validation"]["verified_numbers_ratio"],
                "model": out_b["ai_meta"]["model"],
                "cost_usd": out_b["ai_meta"]["cost_usd"],
            },
            "farm_summary": {
                "джерело": out_c["джерело"],
                "fallback_used": out_c["fallback_used"],
                "оцінка_ШІ_не_перевірено": out_c["оцінка_ШІ_не_перевірено"],
                "verified_numbers_ratio": out_c["validation"]["verified_numbers_ratio"],
                "model": out_c["ai_meta"]["model"],
                "cost_usd": out_c["ai_meta"]["cost_usd"],
            },
        },
        "usage_summary": eng.зведення_витрат(),
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
