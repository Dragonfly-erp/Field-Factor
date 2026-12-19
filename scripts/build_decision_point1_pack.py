# -*- coding: utf-8 -*-
"""Хвиля 7 · W7-B1: Консольний генератор досьє Точки рішення №1 («число → джерело»).

Приклад запуску:
  runtime\\python.exe -X utf8 -B scripts\\build_decision_point1_pack.py \\
    --input bundle_6_fields.json \\
    --out-html dossier_dp1.html \\
    --out-json dossier_dp1.json \\
    --strict
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

CORE_ROOT = Path(__file__).resolve().parents[1]
if str(CORE_ROOT) not in sys.path:
    sys.path.insert(0, str(CORE_ROOT))

from app.core.мозок import аудит_чисел_поля as АЧ  # noqa: E402
from app.core.мозок import контракт_виходу_схема as КВ  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Зібрати досьє Точки рішення №1 (таблиця «число → джерело»).")
    ap.add_argument("--input", type=Path, required=True, help="JSON із масивом полів та їх профілів мозку")
    ap.add_argument("--out-html", type=Path, required=True, help="Куди зберегти самодостатній HTML")
    ap.add_argument("--out-json", type=Path, default=None, help="Куди зберегти JSON-аудит (опційно)")
    ap.add_argument("--title", default="Точка рішення №1 · Перевірка 6 контрольних полів")
    ap.add_argument("--date", default="2026-12-19")
    ap.add_argument("--strict", action="store_true", help="Повертати код 1 при помилках валідатора контракту")
    args = ap.parse_args(argv)

    raw_data = json.loads(args.input.read_text(encoding="utf-8"))
    if not isinstance(raw_data, list):
        print(json.dumps({"ok": False, "error": "Очікується JSON-масив контрольних полів."}, ensure_ascii=False))
        return 2

    audits: list[dict[str, Any]] = []
    contract_errors: list[dict[str, Any]] = []
    for item in raw_data:
        if not isinstance(item, dict):
            continue
        f_name = str(item.get("назва_поля") or "—")
        profiles = item.get("профілі") if isinstance(item.get("профілі"), dict) else {}
        for p_name, p_out in profiles.items():
            if not isinstance(p_out, dict):
                continue
            chk = КВ.перевірити_вихід_мозку(p_out)
            if not chk.get("ok"):
                contract_errors.append({
                    "поле": f_name,
                    "профіль": str(p_name),
                    "помилки": chk.get("errors") or chk.get("помилки") or [],
                })
        audits.append(
            АЧ.побудувати_таблицю_чисел_поля(
                f_name,
                profiles,
                господарство=str(item.get("господарство") or ""),
                архетип=str(item.get("архетип") or ""),
                площа_га=item.get("площа_га"),
                має_аналіз_ґрунту=item.get("має_аналіз_ґрунту"),
            )
        )

    html_doc = АЧ.побудувати_html_досьє_точки1(audits, заголовок=args.title, дата=args.date)
    args.out_html.parent.mkdir(parents=True, exist_ok=True)
    args.out_html.write_text(html_doc, encoding="utf-8")

    summary = {
        "ok": len(contract_errors) == 0,
        "fields": len(audits),
        "contract_errors": contract_errors,
        "out_html": str(args.out_html),
    }
    if args.out_json is not None:
        args.out_json.parent.mkdir(parents=True, exist_ok=True)
        args.out_json.write_text(
            json.dumps({"summary": summary, "поля": audits}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        summary["out_json"] = str(args.out_json)

    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if args.strict and contract_errors:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
