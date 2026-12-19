# -*- coding: utf-8 -*-
"""Хвиля 10 · Календарний світлофор вікон сівби та збирання.

Детермінований модуль (нуль захардкоджених культур — використовує лише дати з
`ротація_варіанти`, `посів_варіанти`, `збирання_варіанти` відносно `as_of_date` / «сьогодні»).
Заборонена лексика відсутня.
"""
from __future__ import annotations

import datetime
from typing import Any

ВЕРСІЯ_МОДУЛЯ = "календар_вікон/1.0"
ПОРІГ_СКОРО_ДІБ = 14


def _parse_iso(val: Any) -> datetime.date | None:
    s = str(val or "").strip()[:10]
    if len(s) != 10 or s[4] != "-" or s[7] != "-":
        return None
    try:
        return datetime.date.fromisoformat(s)
    except ValueError:
        return None


def _top_dec(page: dict[str, Any] | None) -> dict[str, Any]:
    if not isinstance(page, dict):
        return {}
    vs = page.get("варіанти")
    if isinstance(vs, list) and vs and isinstance(vs[0], dict):
        dec = vs[0].get("рішення_етапу")
        return dec if isinstance(dec, dict) else {}
    dec_d = page.get("рішення_етапу")
    return dec_d if isinstance(dec_d, dict) else {}


def _classify_date(
    target: datetime.date | None,
    ref: datetime.date,
    *,
    force_red: bool = False,
    red_reason: str = "вікно минуло",
    soon_label: str = "вікно зачиняється",
    ok_label: str = "у межах вікна",
) -> dict[str, Any]:
    if force_red:
        days = (target - ref).days if target is not None else None
        return {
            "колір": "червоний",
            "код": "вікно_минуло",
            "днів": days,
            "пояснення": red_reason,
        }
    if target is None:
        return {
            "колір": "сірий",
            "код": "не_визначено",
            "днів": None,
            "пояснення": "дата не визначена",
        }
    delta = (target - ref).days
    if delta < 0:
        return {
            "колір": "червоний",
            "код": "вікно_минуло",
            "днів": delta,
            "пояснення": f"{red_reason} ({abs(delta)} діб тому)",
        }
    if delta <= ПОРІГ_СКОРО_ДІБ:
        return {
            "колір": "жовтий",
            "код": "зачиняється",
            "днів": delta,
            "пояснення": f"{soon_label} (через {delta} діб)",
        }
    return {
        "колір": "зелений",
        "код": "у_межах_вікна",
        "днів": delta,
        "пояснення": f"{ok_label} (через {delta} діб)",
    }


_SEVERITY_ORDER = {"червоний": 3, "жовтий": 2, "зелений": 1, "сірий": 0}


def ефективна_дата_сьогодні(
    as_of_date: str | None = None,
    *,
    today: datetime.date | None = None,
) -> datetime.date:
    """Повертає реальну дату для календарних перевірок: не дозволяє синтетичному кінцю року
    `{season}-12-31` забігати вперед відносно сьогоднішньої дати, водночас зберігаючи бектести в минулому."""
    now = today or datetime.date.today()
    parsed = _parse_iso(as_of_date)
    if parsed is None:
        return now
    return min(parsed, now)


def оцінити_світлофор_вікон_поля(
    field_id: str,
    field_name: str,
    *,
    as_of_date: str | None = None,
    rot_page: dict[str, Any] | None = None,
    sow_page: dict[str, Any] | None = None,
    harv_page: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Оцінює статус вікон сівби та збирання одного поля відносно `ефективна_дата_сьогодні(as_of_date)`."""
    ref = ефективна_дата_сьогодні(as_of_date)
    d_rot = _top_dec(rot_page)
    d_sow = _top_dec(sow_page)
    d_hrv = _top_dec(harv_page)

    crop = d_sow.get("культура") or d_rot.get("культура_сезону") or d_hrv.get("культура")
    sow_raw = d_sow.get("дата_сівби")
    sow_dt = _parse_iso(sow_raw)
    winter_passed = bool(d_rot.get("озимина_вікно_минуло")) or bool(d_sow.get("дата_в_минулому"))

    sow_win = _classify_date(
        sow_dt,
        ref,
        force_red=winter_passed and (sow_dt is None or sow_dt < ref or bool(d_rot.get("озимина_вікно_минуло"))),
        red_reason="строк сівби уже минув",
        soon_label="сівба скоро",
        ok_label="сівба в межах вікна",
    )

    harv_raw = d_hrv.get("старт_збирання_дата") or d_hrv.get("дата_звільнення_поля")
    harv_dt = _parse_iso(harv_raw)
    harv_win = _classify_date(
        harv_dt,
        ref,
        red_reason="вікно збирання минуло",
        soon_label="збирання скоро",
        ok_label="до збирання достатньо часу",
    )

    overall_color = max(
        (sow_win["колір"], harv_win["колір"]),
        key=lambda c: _SEVERITY_ORDER.get(c, 0),
    )

    return {
        "версія": ВЕРСІЯ_МОДУЛЯ,
        "field_id": str(field_id),
        "field_name": str(field_name or field_id),
        "дата_звірки": ref.isoformat(),
        "культура": crop,
        "загальний_колір": overall_color,
        "дата_сівби": sow_dt.isoformat() if sow_dt else None,
        "днів_до_сівби": sow_win["днів"],
        "статус_сівби": sow_win,
        "дата_збирання": harv_dt.isoformat() if harv_dt else None,
        "днів_до_збирання": harv_win["днів"],
        "статус_збирання": harv_win,
    }


def звести_світлофор_господарства(
    field_lights: list[dict[str, Any]],
    *,
    as_of_date: str | None = None,
) -> dict[str, Any]:
    """Зводить календарні вікна по полях господарства для дашборда планування."""
    ref = ефективна_дата_сьогодні(as_of_date)
    counts = {"червоний": 0, "жовтий": 0, "зелений": 0, "сірий": 0}
    rows: list[dict[str, Any]] = []
    for item in field_lights or []:
        if not isinstance(item, dict):
            continue
        col = str(item.get("загальний_колір") or "сірий")
        if col not in counts:
            col = "сірий"
        counts[col] += 1
        rows.append(item)

    urgent = sorted(
        [r for r in rows if r.get("загальний_колір") in ("червоний", "жовтий")],
        key=lambda r: (
            -_SEVERITY_ORDER.get(str(r.get("загальний_колір") or "сірий"), 0),
            r["днів_до_сівби"] if isinstance(r.get("днів_до_сівби"), int) else 9999,
        ),
    )
    return {
        "версія": ВЕРСІЯ_МОДУЛЯ,
        "дата_звірки": ref.isoformat(),
        "лічильники": counts,
        "усього_полів": len(rows),
        "термінові_поля": urgent,
        "поля": rows,
    }
