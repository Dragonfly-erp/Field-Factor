# -*- coding: utf-8 -*-
"""Хвиля 7 · W7-B3: CLI-генератор людського звіту розбору полів і плану сезону для Власника.

Приклад запуску:
  runtime\\python.exe -X utf8 -B scripts\\build_owner_field_report.py ^
    --bundle "C:\\WORK D\\FieldFactor\\робота\\_задачі\\2026-12-19_точка1_6полів\\bundle_6.json" ^
    --weather-dir "C:\\WORK D\\FieldFactor\\робота\\_АІК_база\\проміжне" ^
    --out-html "C:\\WORK D\\FieldFactor\\робота\\_вхід\\2026-12-15_Antigravity_планування\\38_хвиля7_пакет3_w7b3_звіт_власника_і_виправлення_бюджету\\ЗВІТ_розбір_полів_для_Власника.html"
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.core.лічильник_ядра import погода as ПОГ  # noqa: E402
from app.core.лічильник_ядра import збірка as ЗБ  # noqa: E402
from app.core.мозок import звіт_поля_власника as ЗВ  # noqa: E402

_FIELD_CODE_RE = re.compile(r"\b([A-Z]{2}_\d{2}_\d+)\b")


def _extract_soil_zones_from_bundle(entry: dict[str, Any]) -> list[dict[str, Any]]:
    """Дістає реальний pH/гумус з особливостей поля та площі зон із `vra_зони` без вигаданих чисел."""
    profs = entry.get("профілі") or {}
    rz = profs.get("розбір_сезону") or {}
    ph_val: float | None = None
    om_val: float | None = None
    for feat in rz.get("особливості_поля") or []:
        txt = str(feat.get("текст") if isinstance(feat, dict) else feat or "")
        if ph_val is None:
            mp = re.search(r"pH\s*(\d+(?:[.,]\d+)?)", txt, flags=re.IGNORECASE)
            if mp:
                ph_val = float(mp.group(1).replace(",", "."))
        if om_val is None:
            mo = re.search(r"гумус[а-яіїєґ]*\s*(\d+(?:[.,]\d+)?)", txt, flags=re.IGNORECASE)
            if mo:
                om_val = float(mo.group(1).replace(",", "."))
    if ph_val is None and om_val is None:
        return []
    nut_vars = (profs.get("живлення_варіанти") or {}).get("варіанти") or []
    vra = ((nut_vars[0].get("рішення_етапу") or {}).get("vra_зони") or {}) if nut_vars else {}
    vra_zones = vra.get("зони") if isinstance(vra.get("зони"), list) else []
    if vra_zones:
        out: list[dict[str, Any]] = []
        for idx, z in enumerate(vra_zones, start=1):
            a_ha = z.get("площа_га")
            if not isinstance(a_ha, (int, float)) or float(a_ha) <= 0:
                continue
            item: dict[str, Any] = {"зона": str(z.get("зона") or idx), "площа_га": float(a_ha)}
            if ph_val is not None:
                item["pH"] = ph_val
                item["pH_тип"] = "водний"
            if om_val is not None:
                item["OM"] = om_val
            out.append(item)
        if out:
            return out
    area_tot = entry.get("площа_га") or (rz.get("поле") or {}).get("area_ha") or 1.0
    one: dict[str, Any] = {"зона": "1", "площа_га": float(area_tot)}
    if ph_val is not None:
        one["pH"] = ph_val
        one["pH_тип"] = "водний"
    if om_val is not None:
        one["OM"] = om_val
    return [one]


def _compute_weather_assembly(
    entry: dict[str, Any],
    weather_dir: pathlib.Path | None,
    weather_seasons: list[dict[str, Any]],
) -> dict[str, Any] | None:
    if not weather_dir or not weather_dir.is_dir() or not weather_seasons:
        return None
    profs = entry.get("профілі") or {}
    rz = profs.get("розбір_сезону") or {}
    pole = rz.get("поле") or {}
    sp = rz.get("сила_поля") or {}
    season = pole.get("season")
    crop = pole.get("crop")
    fact_y = sp.get("факт_т_га")
    if not isinstance(season, int) or not crop:
        return None

    search_txt = f"{entry.get('назва_поля') or ''} {pole.get('field_name') or ''}"
    m = _FIELD_CODE_RE.search(search_txt)
    if not m:
        return None
    fcode = m.group(1)
    hit = next((r for r in weather_seasons if r.get("field_id") == fcode and r.get("рік") == season), None)
    if not hit:
        return None
    station = hit.get("метеоточка_id")
    if not station:
        return None
    wx = ПОГ.ряд_з_бази(weather_dir, station)
    price_info = sp.get("ціна_культури") or {}
    price_t = price_info.get("ціна_грн_т")
    price_obj = (
        {"ціна_грн_т": float(price_t), "стан": price_info.get("посилання") or "ціни господарства", "режим": price_info.get("джерело_тип") or "ціна_господарства"}
        if isinstance(price_t, (int, float))
        else None
    )
    zones = _extract_soil_zones_from_bundle(entry)
    return ЗБ.зібрати_розбір(
        fcode,
        crop,
        season,
        float(fact_y) if isinstance(fact_y, (int, float)) else None,
        wx,
        зони=zones or None,
        ціна=price_obj,
        дата_сівби=hit.get("дата_посіву") or None,
    )


def _check_visible_html_clean(html_text: str) -> list[str]:
    vis = re.sub(r"<style[^>]*>.*?</style>", "", html_text, flags=re.DOTALL | re.IGNORECASE)
    vis = re.sub(r"<script[^>]*>.*?</script>", "", vis, flags=re.DOTALL | re.IGNORECASE)
    vis = re.sub(r"<details[^>]*>.*?</details>", "", vis, flags=re.DOTALL | re.IGNORECASE)
    vis_txt = re.sub(r"<[^>]+>", " ", vis)
    bad: list[str] = []
    for tok, pat in (
        ("{", r"\{"),
        ("}", r"\}"),
        ("ref:", r"ref:"),
        ("VoI_біт", r"VoI[_\s-]*біт"),
        (".py", r"\.py\b"),
        ("ЖВ-001", r"\bЖВ-\d+\b"),
        ("прибут", r"прибут"),
        ("скаут", r"скаут"),
    ):
        if re.search(pat, vis_txt, flags=re.IGNORECASE):
            bad.append(tok)
    return bad


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Зібрати людський HTML/JSON звіт розбору полів для Власника")
    ap.add_argument("--bundle", required=True, help="Шлях до bundle_6.json")
    ap.add_argument("--weather-dir", default="", help="Тека з weather_daily_long.json та weather_season_all.json")
    ap.add_argument("--out-html", required=True, help="Вихідний HTML")
    ap.add_argument("--out-json", default="", help="Опційний вихідний JSON")
    ap.add_argument("--fields", default="", help="Необов'язковий фільтр за індексами (0,3) або підрядком назви")
    args = ap.parse_args()

    bundle_path = pathlib.Path(args.bundle)
    raw = json.loads(bundle_path.read_text(encoding="utf-8"))
    if isinstance(raw, dict):
        items = raw.get("поля") or raw.get("fields") or []
    else:
        items = raw

    if args.fields.strip():
        want = [x.strip() for x in args.fields.split(",") if x.strip()]
        filtered = []
        for idx, it in enumerate(items):
            nm = str(it.get("назва_поля") or "")
            if str(idx) in want or any(w.lower() in nm.lower() for w in want):
                filtered.append(it)
        items = filtered

    weather_dir = pathlib.Path(args.weather_dir) if args.weather_dir.strip() else None
    weather_seasons: list[dict[str, Any]] = []
    if weather_dir and (weather_dir / "weather_season_all.json").is_file():
        weather_seasons = json.loads((weather_dir / "weather_season_all.json").read_text(encoding="utf-8"))

    reports: list[dict[str, Any]] = []
    wx_attached = 0
    zero_costs: list[dict[str, str]] = []
    for entry in items:
        profs = entry.get("профілі") or {}
        sp_mir = (((profs.get("розбір_сезону") or {}).get("сила_поля") or {}).get("мірило_сезону") or {}).get("центр_т_га")
        wx_asm = _compute_weather_assembly(entry, weather_dir, weather_seasons)
        if wx_asm is not None or (isinstance(sp_mir, (int, float)) and not isinstance(sp_mir, bool)):
            wx_attached += 1
        rep = ЗВ.побудувати_звіт_поля_власника(
            str(entry.get("назва_поля") or "Поле"),
            profs,
            господарство=str(entry.get("господарство") or ""),
            архетип=str(entry.get("архетип") or ""),
            площа_га=entry.get("площа_га"),
            має_аналіз_ґрунту=entry.get("має_аналіз_ґрунту"),
            збірка_погоди=wx_asm,
        )
        for pr in rep["план_і_бюджет"]["рядки_плану"]:
            if pr["вартість"] == "0 грн/га":
                zero_costs.append({"поле": rep["назва_поля"], "місце": pr["крок"]})
        for wr in rep["план_і_бюджет"]["три_погоди"]:
            if wr["витрати"] == "0 грн/га":
                zero_costs.append({"поле": rep["назва_поля"], "місце": f"три_погоди:{wr['сценарій']}"})
        reports.append(rep)

    out_html = pathlib.Path(args.out_html)
    out_html.parent.mkdir(parents=True, exist_ok=True)
    html_text = ЗВ.рендерити_html_звіт_власника(reports)
    out_html.write_text(html_text, encoding="utf-8")

    bad_tokens = _check_visible_html_clean(html_text)
    if args.out_json.strip():
        out_json = pathlib.Path(args.out_json)
        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.write_text(
            json.dumps(
                {"поля": reports, "підключено_погоди": wx_attached, "брудні_токени": bad_tokens, "zero_costs": zero_costs},
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

    print(json.dumps({
        "ok": len(bad_tokens) == 0 and len(zero_costs) == 0,
        "fields": len(reports),
        "weather_attached": wx_attached,
        "bad_visible_tokens": bad_tokens,
        "zero_costs": zero_costs,
        "out_html": str(out_html),
        "html_bytes": len(html_text.encode("utf-8")),
    }, ensure_ascii=False))
    return 0 if (not bad_tokens and not zero_costs) else 1


if __name__ == "__main__":
    raise SystemExit(main())
