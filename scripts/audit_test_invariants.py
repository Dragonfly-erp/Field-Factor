# -*- coding: utf-8 -*-
"""Хвиля 8 · W8-A: Автономний офлайн-аудитор інваріантів FieldFactor для зрізу `brain_run`.

Запуск:
  runtime\\python.exe scripts\\audit_test_invariants.py --input path\\to\\brain_runs.json [--out-json report.json] [--out-md report.md]

100% офлайн, $0.00, без мережі та ключів API.
Перевіряє кожен запис `brain_run` (об'єкт `{organization_id, field_id, field_name?, season, profile, page, why?}`):
  1. Суворий контракт виходу (`app.core.мозок.контракт_виходу_схема.перевірити_вихід_мозку`).
  2. Нуль забороненої лексики (без похідних «прибут…» і «скаут…») у всьому `page`.
  3. Нуль фальшивих `0 грн/га` у вартості етапів, де є операції / дії.
  4. Грошові інваріанти на `бюджет_варіанти`:
       - `Різниця ≈ Виручка − Витрати` (допуск ≤ 1 грн/га), Ж6 не додається до `Різниці`;
       - вапнування не має поля окупності (`окупність_рахується` не True, немає ROI/окупності);
       - відсутність від'ємних цін і аномальної ціни насіння > 250 000 грн/т.
  5. Чесна невідома культура у `розбір_сезону`: якщо `pole.crop` порожній / None —
     `сила_поля.мірило_сезону.центр_т_га` має бути None (без вигаданої «Пшениці озимої»).
  6. Зведена таблиця фактичних витрат ШІ (`висновок_ші`, `крос_аудит_ші`, `резюме_господарства_ші`):
     модель, вхідні/кеш/вихідні токени, фактична вартість USD, `fallback_used`, статус валідатора,
     підсумкова сума USD, середня й максимальна вартість за 1 поле.
"""
from __future__ import annotations

import argparse
import json
import math
import pathlib
import re
import sys
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.core.мозок import контракт_виходу_схема as КОНТРАКТ

_FORBIDDEN_RE = re.compile(r"прибут|скаут", re.IGNORECASE)
_FAKE_WHEAT_RE = re.compile(r"пшениця\s+озима", re.IGNORECASE)
_MAX_SEED_PRICE_T = 250_000.0
_DIFF_TOL_UAH = 1.0

_STEP_COST_KEYS = (
    "вартість_посіву_грн_га",
    "вартість_живлення_грн_га",
    "базова_вартість_грн_га",
    "прямі_витрати_грн_га",
)


def _is_num(val: Any) -> bool:
    return isinstance(val, (int, float)) and not isinstance(val, bool) and math.isfinite(float(val))


def _walk_forbidden(obj: Any, path: str, hits: list[str]) -> None:
    if isinstance(obj, str):
        m = _FORBIDDEN_RE.search(obj)
        if m:
            hits.append(f"{path}: заборонене слово '{m.group(0)}'")
        return
    if isinstance(obj, dict):
        for k, v in obj.items():
            _walk_forbidden(v, f"{path}.{k}", hits)
        return
    if isinstance(obj, (list, tuple)):
        for i, item in enumerate(obj):
            _walk_forbidden(item, f"{path}[{i}]", hits)


def _load_records(input_path: pathlib.Path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    if input_path.is_dir():
        files = sorted(input_path.glob("*.json"))
    else:
        files = [input_path]
    for fp in files:
        raw = json.loads(fp.read_text(encoding="utf-8"))
        if isinstance(raw, list):
            records.extend(r for r in raw if isinstance(r, dict))
        elif isinstance(raw, dict):
            if isinstance(raw.get("runs"), list):
                records.extend(r for r in raw["runs"] if isinstance(r, dict))
            elif isinstance(raw.get("records"), list):
                records.extend(r for r in raw["records"] if isinstance(r, dict))
            elif "profile" in raw and "page" in raw:
                records.append(raw)
    return records


def _check_budget_invariants(page: dict[str, Any], tag: str, errors: list[str], warnings: list[str]) -> None:
    variants = page.get("варіанти") if isinstance(page.get("варіанти"), list) else []
    for vi, var in enumerate(variants):
        if not isinstance(var, dict):
            continue
        dec = var.get("рішення_етапу") if isinstance(var.get("рішення_етапу"), dict) else {}
        vp = f"{tag}.варіанти[{vi}].рішення_етапу"

        # 1. Вапнування: без окупності
        lime = dec.get("вапнування") if isinstance(dec.get("вапнування"), dict) else None
        if lime is not None:
            if lime.get("окупність_рахується") is True:
                errors.append(f"{vp}.вапнування: окупність_рахується=True (порушення правила Власника)")
            for rk in ("roi", "окупність", "окупність_грн_га", "строк_окупності_років"):
                if rk in lime and lime[rk] is not None:
                    errors.append(f"{vp}.вапнування.{rk}: заборонено рахувати окупність вапнування")

        # 2. Відомість закупівель: від'ємні ціни / аномальна ціна насіння
        for pi, item in enumerate(dec.get("відомість_закупівель") or []):
            if not isinstance(item, dict):
                continue
            price = item.get("ціна_грн")
            if _is_num(price):
                fp = float(price)
                if fp < 0:
                    errors.append(f"{vp}.відомість_закупівель[{pi}]: від'ємна ціна {fp}")
                if str(item.get("категорія") or "").strip().lower() == "насіння" and fp > _MAX_SEED_PRICE_T:
                    errors.append(f"{vp}.відомість_закупівель[{pi}]: аномальна ціна насіння {fp:.0f} грн/т")

        # 3. Три погоди: Різниця == Виручка - Витрати (Ж6 не додається) і відсутність фальшивих 0 грн/га
        tp = dec.get("три_погоди") if isinstance(dec.get("три_погоди"), dict) else {}
        for wk, wrow in tp.items():
            if not isinstance(wrow, dict):
                continue
            rev = wrow.get("виручка_грн_га")
            cost = wrow.get("витрати_грн_га")
            diff = wrow.get("різниця_грн_га")
            if _is_num(rev) and _is_num(cost) and _is_num(diff):
                expected = float(rev) - float(cost)
                if abs(float(diff) - expected) > _DIFF_TOL_UAH:
                    errors.append(
                        f"{vp}.три_погоди.{wk}: Різниця {float(diff):.2f} != Виручка {float(rev):.2f} - Витрати {float(cost):.2f} (Δ={float(diff)-expected:.2f})"
                    )
            if _is_num(cost) and float(cost) == 0.0:
                errors.append(f"{vp}.три_погоди.{wk}: фальшиві витрати 0 грн/га (очікувалось None за відсутності ціни)")

        # 4. Верхній рівень бюджету: якщо задано прямі виручка/витрати/різниця
        rev_top = dec.get("виручка_грн_га")
        cost_top = dec.get("витрати_грн_га")
        diff_top = dec.get("різниця_грн_га")
        if _is_num(rev_top) and _is_num(cost_top) and _is_num(diff_top):
            expected = float(rev_top) - float(cost_top)
            if abs(float(diff_top) - expected) > _DIFF_TOL_UAH:
                errors.append(
                    f"{vp}: Різниця {float(diff_top):.2f} != Виручка {float(rev_top):.2f} - Витрати {float(cost_top):.2f}"
                )
        if dec.get("ж6_у_різниці") is True:
            errors.append(f"{vp}: інтелектуальна віддача (Ж6) не може додаватися до Різниці")

        # 5. Застереження про відсутній дозвіл на перевірку вапна у Ж6
        if isinstance(dec.get("інтелектуальна_віддача"), dict) and _is_num(diff_top) and _is_num(rev_top) and _is_num(cost_top):
            j6_val = dec["інтелектуальна_віддача"].get("грн_га")
            if _is_num(j6_val) and float(j6_val) > 0 and abs(float(diff_top) - (float(rev_top) - float(cost_top) + float(j6_val))) <= _DIFF_TOL_UAH:
                warnings.append(f"{vp}: перевірити, чи не додано Ж6 ({j6_val}) до Різниці")


def _extract_ai_entry(
    ai_obj: dict[str, Any],
    *,
    field_id: str,
    field_name: str,
    season: Any,
    profile: str,
    block_key: str,
) -> dict[str, Any]:
    meta = ai_obj.get("ai_meta") if isinstance(ai_obj.get("ai_meta"), dict) else {}
    val = ai_obj.get("validation") if isinstance(ai_obj.get("validation"), dict) else {}
    usage = (
        meta.get("tokens")
        if isinstance(meta.get("tokens"), dict)
        else (meta.get("usage") if isinstance(meta.get("usage"), dict) else meta)
    )
    t_in = int(usage.get("input_tokens") or meta.get("input_tokens") or 0)
    t_out = int(usage.get("output_tokens") or meta.get("output_tokens") or 0)
    t_cache_r = int(usage.get("cache_read_input_tokens") or meta.get("cache_read_input_tokens") or 0)
    t_cache_w = int(usage.get("cache_creation_input_tokens") or meta.get("cache_creation_input_tokens") or 0)
    cost = meta.get("cost_usd")
    cost_f = float(cost) if _is_num(cost) else 0.0
    blocked_nums = len(val.get("blocked_numbers") or val.get("unverified_numbers") or [])
    blocked_ids = len(val.get("blocked_ids") or val.get("invalid_ids") or [])
    passed = val.get("ok")
    if passed is None:
        passed = val.get("passed")
    return {
        "field_id": field_id,
        "field_name": field_name or field_id,
        "season": season,
        "profile": profile,
        "block": block_key,
        "model": str(meta.get("model") or ai_obj.get("джерело") or "невідомо"),
        "input_tokens": t_in,
        "cache_read_tokens": t_cache_r,
        "cache_write_tokens": t_cache_w,
        "output_tokens": t_out,
        "cost_usd": round(cost_f, 6),
        "fallback_used": bool(ai_obj.get("fallback_used")),
        "validator_passed": None if passed is None else bool(passed),
        "blocked_numbers": blocked_nums,
        "blocked_ids": blocked_ids,
        "unverified_flag": ai_obj.get("оцінка_ШІ_не_перевірено"),
    }


def audit_records(records: list[dict[str, Any]]) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    ai_entries: list[dict[str, Any]] = []
    profile_counts: dict[str, int] = {}
    fields_seen: set[str] = set()
    unknown_crop_fields: list[str] = []

    for idx, rec in enumerate(records):
        fid = str(rec.get("field_id") or f"unknown_{idx}")
        fname = str(rec.get("field_name") or fid)
        season = rec.get("season")
        profile = str(rec.get("profile") or "")
        page = rec.get("page") if isinstance(rec.get("page"), dict) else {}
        tag = f"{profile}[{fid}|{season}]"
        profile_counts[profile] = profile_counts.get(profile, 0) + 1
        fields_seen.add(fid)

        # 1. Суворий контракт виходу (передаємо page як корінь схеми)
        cres = КОНТРАКТ.перевірити_вихід_мозку(page)
        for ce in cres.get("errors") or []:
            errors.append(f"{tag} контракт: {ce}")
        for cw in cres.get("warnings") or []:
            warnings.append(f"{tag} контракт: {cw}")

        # 2. Заборонена лексика по всьому page
        forb_hits: list[str] = []
        _walk_forbidden(page, f"{tag}.page", forb_hits)
        # уникаємо дублювання помилок, що вже зловив контракт
        for fh in forb_hits:
            msg = f"лексика: {fh}"
            if not any("заборонена лексика" in e and tag in e for e in errors):
                errors.append(msg)

        # 3. Фальшиві 0 грн/га у вартості етапів
        variants = page.get("варіанти") if isinstance(page.get("варіанти"), list) else []
        for vi, var in enumerate(variants):
            if not isinstance(var, dict):
                continue
            dec = var.get("рішення_етапу") if isinstance(var.get("рішення_етапу"), dict) else {}
            has_ops = bool(
                dec.get("заходи_5")
                or dec.get("операції")
                or dec.get("дії")
                or var.get("дії")
                or dec.get("норма_насінин_га")
                or dec.get("N_кг_га")
                or dec.get("P2O5_кг_га")
                or dec.get("K2O_кг_га")
            )
            if has_ops:
                for ck in _STEP_COST_KEYS:
                    cv = dec.get(ck)
                    if _is_num(cv) and float(cv) == 0.0:
                        errors.append(f"{tag}.варіанти[{vi}].рішення_етапу.{ck}: фальшиві 0 грн/га при наявних операціях")

        # 4. Грошові інваріанти на бюджет_варіанти
        if profile == "бюджет_варіанти":
            _check_budget_invariants(page, tag, errors, warnings)

        # 5. Чесна невідома культура у розбір_сезону
        if profile == "розбір_сезону":
            pole = page.get("pole") if isinstance(page.get("pole"), dict) else (page.get("поле") if isinstance(page.get("поле"), dict) else {})
            crop_raw = pole.get("crop")
            crop_empty = crop_raw is None or (isinstance(crop_raw, str) and not crop_raw.strip())
            sp = page.get("сила_поля") if isinstance(page.get("сила_поля"), dict) else {}
            mir = sp.get("мірило_сезону") if isinstance(sp.get("мірило_сезону"), dict) else {}
            if crop_empty:
                unknown_crop_fields.append(fid)
                if mir.get("центр_т_га") is not None:
                    errors.append(
                        f"{tag}: культура сезону невідома, але мірило_сезону.центр_т_га={mir.get('центр_т_га')!r} (має бути None)"
                    )
                if _FAKE_WHEAT_RE.search(json.dumps(mir, ensure_ascii=False)):
                    errors.append(f"{tag}: культура сезону невідома, але у мірилі згадано 'Пшениця озима'")
                knyga = page.get("живлення_книги_і_вапно") if isinstance(page.get("живлення_книги_і_вапно"), dict) else {}
                if knyga.get("є_аналіз") is True:
                    errors.append(f"{tag}: культура сезону невідома, але живлення_книги_і_вапно.є_аналіз=True")

        # 6. Збір телеметрії ШІ
        for bk in ("висновок_ші", "крос_аудит_ші", "резюме_господарства_ші"):
            ai_obj = page.get(bk)
            if isinstance(ai_obj, dict) and ai_obj:
                ai_entries.append(
                    _extract_ai_entry(
                        ai_obj,
                        field_id=fid,
                        field_name=fname,
                        season=season,
                        profile=profile,
                        block_key=bk,
                    )
                )

    # Агрегація витрат ШІ по полях
    ai_by_field: dict[str, float] = {}
    total_ai_usd = 0.0
    fallback_count = 0
    for e in ai_entries:
        total_ai_usd += e["cost_usd"]
        ai_by_field[e["field_id"]] = ai_by_field.get(e["field_id"], 0.0) + e["cost_usd"]
        if e["fallback_used"]:
            fallback_count += 1
    field_costs = list(ai_by_field.values())
    ai_summary = {
        "calls_count": len(ai_entries),
        "fields_with_ai": len(ai_by_field),
        "fallback_count": fallback_count,
        "total_usd": round(total_ai_usd, 6),
        "min_field_usd": round(min(field_costs), 6) if field_costs else 0.0,
        "avg_field_usd": round(sum(field_costs) / len(field_costs), 6) if field_costs else 0.0,
        "max_field_usd": round(max(field_costs), 6) if field_costs else 0.0,
        "projected_10_fields_usd": round((sum(field_costs) / len(field_costs)) * 10.0, 4) if field_costs else 0.0,
        "projected_100_fields_usd": round((sum(field_costs) / len(field_costs)) * 100.0, 2) if field_costs else 0.0,
        "entries": ai_entries,
    }

    return {
        "ok": len(errors) == 0,
        "total_records": len(records),
        "unique_fields": len(fields_seen),
        "profile_counts": profile_counts,
        "unknown_crop_fields": sorted(set(unknown_crop_fields)),
        "errors_count": len(errors),
        "warnings_count": len(warnings),
        "errors": errors,
        "warnings": warnings,
        "ai_summary": ai_summary,
    }


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Звіт аудиту інваріантів FieldFactor",
        "",
        f"- Статус: **{'OK' if report['ok'] else 'FAIL'}**",
        f"- Записів перевірено: **{report['total_records']}** (полів: {report['unique_fields']})",
        f"- Помилок: **{report['errors_count']}** · Попереджень: **{report['warnings_count']}**",
        f"- Поля без відомої культури: {', '.join(report['unknown_crop_fields']) or 'немає'}",
        "",
    ]
    if report["errors"]:
        lines.append("## Помилки")
        for err in report["errors"][:50]:
            lines.append(f"- {err}")
        lines.append("")
    if report["warnings"]:
        lines.append("## Попередження")
        for w in report["warnings"][:30]:
            lines.append(f"- {w}")
        lines.append("")
    ai = report["ai_summary"]
    lines.extend([
        "## Зведена вартість і якість ШІ",
        f"- Викликів ШІ: **{ai['calls_count']}** · Полів із ШІ: **{ai['fields_with_ai']}** · Fallback: **{ai['fallback_count']}**",
        f"- Усього USD: **\\${ai['total_usd']:.4f}** (мін/сер/макс за поле: \\${ai['min_field_usd']:.4f} / \\${ai['avg_field_usd']:.4f} / \\${ai['max_field_usd']:.4f})",
        f"- Екстраполяція: 10 полів ≈ **\\${ai['projected_10_fields_usd']:.2f}**, 100 полів ≈ **\\${ai['projected_100_fields_usd']:.2f}**",
        "",
    ])
    if ai["entries"]:
        lines.append("| Поле | Блок | Модель | Вхід | Кеш | Вихід | USD | Fallback | Валідатор |")
        lines.append("|---|---|---|---:|---:|---:|---:|---|---|")
        for e in ai["entries"]:
            lines.append(
                f"| {e['field_name']} | {e['block']} | {e['model']} | {e['input_tokens']} | "
                f"{e['cache_read_tokens']} | {e['output_tokens']} | {e['cost_usd']:.4f} | "
                f"{'так' if e['fallback_used'] else 'ні'} | {e['validator_passed']} |"
            )
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Офлайн-аудит інваріантів brain_run FieldFactor")
    parser.add_argument("--input", required=True, help="JSON-файл або тека з JSON-дампами brain_run")
    parser.add_argument("--out-json", default="", help="Шлях для збереження JSON-звіту")
    parser.add_argument("--out-md", default="", help="Шлях для збереження Markdown-звіту")
    args = parser.parse_args(argv)

    records = _load_records(pathlib.Path(args.input))
    report = audit_records(records)
    md = render_markdown(report)

    if args.out_json:
        out_j = pathlib.Path(args.out_json)
        out_j.parent.mkdir(parents=True, exist_ok=True)
        out_j.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    if args.out_md:
        out_m = pathlib.Path(args.out_md)
        out_m.parent.mkdir(parents=True, exist_ok=True)
        out_m.write_text(md, encoding="utf-8")

    print(md)
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
