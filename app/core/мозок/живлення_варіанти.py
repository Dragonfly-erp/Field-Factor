# -*- coding: utf-8 -*-
"""Хвиля 3А (`S3 Живлення`): Живий крос-пов'язаний розв'язувач «живлення_варіанти» за Контрактом v5.

Працює поверх `живлення_правила.py` (`живлення_книги.py` SWAT + 7 методик + `liming.py`).
Читає стики: `crop_plan`, `canopy_and_sowing`, `soil_moisture_profile`, `nitrogen_and_fertility`, `residue_and_tillage_state`.
Публікує стики: `nitrogen_and_fertility`, `operations_resources_money`.

Живі двосторонні петлі (§4.3 Постанови):
  • `ЖВ-040` — чинна стеля азоту за сценарієм погоди (слово Власника 15.12);
  • азотний кредит бобових та компенсація високого `C:N` соломи зі стиків `S1 Ротація`;
  • немікоризний попередник (`mycorrhiza_status == "знижена"`, напр. ріпак/пар/буряк перед мікоризозалежною культурою)
    -> емісія `СигналПерегляду` (`S3 -> S2 Посів`) з вимогою стартового бункера сівалки під P+Zn у рядок;
  • `НП-03` (`N > 100` кг/га + загущений посів + вологий рік) -> емісія `СигналПерегляду` до `S2 Посів` / `S4 Захист`
    та генерація альтернатив із дрібним/локальним внесенням N (коеф. 1.40 для N із `ЕФЕКТИВНІСТЬ_СПОСОБІВ`);
  • `ЖВ-005 / ЖВ-006 / ЖВ-010` — несумісність вапна з NH₄⁺ та P в одному проході й сольова стеля N+K₂O ≤ 25 кг/га в борозну.
"""
from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path
from typing import Any

from app.core import liming as ЛМ
from app.core import контракт_розвязувача as КР
from app.core.довідники import сховище as С
from app.core.мозок import живлення_лп as ЖЛп
from app.core.мозок import живлення_правила as ЖПр
from app.core.мозок import контекст_плану as КП
from app.core.мозок import небо_ротації as НР
from app.core.мозок import пам_ять as ПМ
from app.core.мозок import правила_власника as ПВ
from app.core.мозок import профілі_культур as ПК
from app.core.мозок import радари_етапів as РЕ
from app.core.мозок import розвязувач_база as РБ

ВЕРСІЯ_МОДУЛЯ = "живлення_варіанти/2.0-v5"

_КЕШ_ПРАВИЛ_ЖИВЛЕННЯ: dict[tuple[Any, ...], dict[str, Any]] = {}
_ДОБРИВА_КЕШ: list[dict[str, Any]] | None = None


def _fnum(v: Any) -> float | None:
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return float(v)
    return None


def _нормалізувати_запис_добрива(raw: dict[str, Any]) -> dict[str, Any] | None:
    d = raw.get("data") if isinstance(raw.get("data"), dict) else raw
    name = str(d.get("назва") or d.get("name") or "").strip()
    if not name:
        return None
    props = d.get("властивості") if isinstance(d.get("властивості"), dict) else {}
    s_val = _fnum(d.get("s_відс"))
    if s_val is None and _fnum(props.get("SO3_відс")) is not None:
        s_val = round(float(props["SO3_відс"]) * 0.4, 2)
    micro_str = str(d.get("мікро") or "").lower()
    name_l = name.lower()
    zn_pct = 0.0
    b_pct = 0.0
    mn_pct = 0.0
    cu_pct = 0.0
    if "zn" in micro_str or "цинк" in name_l:
        zn_pct = 10.0 if "100 г/л" in micro_str or "100" in name_l else (35.0 if "35" in micro_str else (33.0 if "33" in micro_str else 10.0))
    if "b " in micro_str or micro_str.startswith("b") or "бор" in name_l or re.search(r"\bb\b", name_l):
        b_pct = 15.0 if ("150" in micro_str or "150" in name_l) else (17.0 if "17" in micro_str else 10.0)
    if re.search(r"\bmn\b|mnpro|марган", micro_str + " " + name_l):
        mn_pct = 10.0 if "100" in micro_str else (15.0 if "150" in micro_str else 8.0)
    if re.search(r"\bcu\b|мідь|міді", micro_str + " " + name_l):
        cu_pct = 10.0 if "100" in micro_str else (5.0 if "50" in micro_str else 6.0)
    form_raw = str(d.get("форма") or d.get("form") or "тверде").lower()
    is_liquid = "рідк" in form_raw or "жидк" in form_raw or "вод" in form_raw and "листк" in str(d.get("строк_внесення") or "").lower()
    is_lime = ("вапн" in name_l) or ("дефекат" in name_l) or ("доломіт" in name_l) or ((_fnum(d.get("cao_відс")) or 0.0) >= 25.0 and (_fnum(d.get("p2o5_відс")) or 0.0) == 0.0)
    return {
        "rec_id": str(raw.get("rec_id") or raw.get("id") or name),
        "назва": name,
        "форма": "рідке" if "рідк" in form_raw else "тверде",
        "is_liquid": is_liquid,
        "is_lime": is_lime,
        "категорія": str(d.get("категорія") or d.get("cat") or ""),
        "n_pct": float(_fnum(d.get("n_відс")) or 0.0),
        "p2o5_pct": float(_fnum(d.get("p2o5_відс")) or 0.0),
        "k2o_pct": float(_fnum(d.get("k2o_відс")) or 0.0),
        "s_pct": float(s_val or 0.0),
        "mgo_pct": float(_fnum(d.get("mgo_відс")) or 0.0),
        "cao_pct": float(_fnum(d.get("cao_відс")) or 0.0),
        "zn_pct": zn_pct,
        "b_pct": b_pct,
        "mn_pct": mn_pct,
        "cu_pct": cu_pct,
        "сольовий_індекс": _fnum(d.get("сольовий_індекс")),
        "підкислення": str(d.get("підкислення") or "").strip() or None,
        "еквівалент_caco3_кг_100кг": _fnum(d.get("еквівалент_caco3_кг_100кг")),
        "розчинність_г_л": _fnum(d.get("розчинність_г_л")),
        "джерело": "довідник_добрив" if raw.get("rec_id") else "переданий_довідник",
    }


def _збагатити_добрива_з_бази_знань(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Read-only підтягує фізхім-поля (Крок 2/5.1) із `знання.sqlite?mode=ro`, якщо їх немає в JSON-знімку."""
    if not items:
        return items
    repo_root = Path(__file__).resolve().parents[3]
    шлях_бази = С.шлях_бази_знань(str(repo_root))
    db_path = Path(шлях_бази) if (шлях_бази and Path(шлях_бази).is_file()) else None
    if db_path is None:
        return items
    by_id: dict[str, dict[str, Any]] = {}
    by_name: dict[str, dict[str, Any]] = {}
    try:
        uri = f"file:{db_path.as_posix()}?mode=ro"
        con = sqlite3.connect(uri, uri=True)
        try:
            rows = con.execute(
                "SELECT ід, дані FROM записи WHERE довідник = 'добрива'"
            ).fetchall()
        finally:
            con.close()
        for rid, raw_json in rows:
            try:
                d = json.loads(raw_json) if isinstance(raw_json, str) else {}
            except ValueError:
                continue
            if not isinstance(d, dict):
                continue
            extra = {
                "сольовий_індекс": _fnum(d.get("сольовий_індекс")),
                "підкислення": str(d.get("підкислення") or "").strip() or None,
                "еквівалент_caco3_кг_100кг": _fnum(d.get("еквівалент_caco3_кг_100кг")),
                "розчинність_г_л": _fnum(d.get("розчинність_г_л")),
            }
            if any(v is not None for v in extra.values()):
                if rid:
                    by_id[str(rid)] = extra
                nm = str(d.get("назва") or "").strip().lower()
                if nm:
                    by_name[nm] = extra
    except (sqlite3.Error, OSError):
        return items
    if not by_id and not by_name:
        return items
    for it in items:
        ext = by_id.get(str(it.get("rec_id") or "")) or by_name.get(str(it.get("назва") or "").strip().lower())
        if not ext:
            continue
        for k, v in ext.items():
            if it.get(k) is None and v is not None:
                it[k] = v
    return items


def _завантажити_довідник_добрив(explicit_catalog: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    """Завантажує довідник добрив із сусідньої теки `*_дані/знімок_бази/довідники/добрива.json` або переданого списку."""
    global _ДОБРИВА_КЕШ
    if isinstance(explicit_catalog, list) and explicit_catalog:
        out: list[dict[str, Any]] = []
        for item in explicit_catalog:
            if isinstance(item, dict):
                norm = _нормалізувати_запис_добрива(item)
                if norm is not None:
                    out.append(norm)
        return out
    if _ДОБРИВА_КЕШ is not None:
        return _ДОБРИВА_КЕШ
    repo_root = Path(__file__).resolve().parents[3]
    candidates = [
        repo_root.parent / f"{repo_root.name}_дані" / "знімок_бази" / "довідники" / "добрива.json",
        repo_root.parent / "FieldFactor_Antigravity_дані" / "знімок_бази" / "довідники" / "добрива.json",
    ]
    loaded: list[dict[str, Any]] = []
    for p in candidates:
        if p.exists():
            try:
                raw_list = json.loads(p.read_text(encoding="utf-8"))
                if isinstance(raw_list, list):
                    for row in raw_list:
                        if isinstance(row, dict):
                            norm = _нормалізувати_запис_добрива(row)
                            if norm is not None:
                                loaded.append(norm)
                break
            except (OSError, ValueError):
                pass
    loaded = _збагатити_добрива_з_бази_знань(loaded)
    _ДОБРИВА_КЕШ = loaded
    return loaded


def _підібрати_продукт(catalog: list[dict[str, Any]], role: str) -> dict[str, Any] | None:
    if not catalog:
        return None
    prefs: dict[str, tuple[str, ...]] = {
        "lime": ("вапно (caco3)", "доломітове борошно", "дефекат"),
        "k": ("калій хлористий", "калій сульфат"),
        "p_map": ("амофос (map) np 12-52", "амофос (map)", "амофос map"),
        "nps": ("сульфоамофос nps 20-20+13s", "сульфоамофос np 20:20"),
        "s_am": ("сульфат амонію",),
        "n_liq": ("кас-32", "кас-28"),
        "n_solid": ("карбамід (сечовина)", "карбамід", "селітра аміачна"),
        "zn": ("реаком-хелат цинку", "сульфат цинку"),
        "b": ("спектрум борон", "борне добриво"),
    }
    for pref in prefs.get(role, ()):
        for it in catalog:
            if pref in it["назва"].lower():
                return it
    # Фолбек за складом
    if role == "lime":
        return next((x for x in catalog if x["is_lime"]), None)
    if role == "k":
        return next((x for x in catalog if x["k2o_pct"] >= 45.0), None)
    if role == "p_map":
        return next((x for x in catalog if x["p2o5_pct"] >= 40.0 and not x["is_liquid"]), None)
    if role == "nps":
        return next((x for x in catalog if x["p2o5_pct"] >= 15.0 and x["s_pct"] >= 5.0), None)
    if role == "s_am":
        return next((x for x in catalog if x["s_pct"] >= 18.0 and x["n_pct"] >= 15.0 and not x["is_liquid"]), None)
    if role == "n_liq":
        return next((x for x in catalog if x["n_pct"] >= 24.0 and x["is_liquid"]), None)
    if role == "n_solid":
        return next((x for x in catalog if x["n_pct"] >= 30.0 and not x["is_liquid"]), None)
    if role == "zn":
        return next((x for x in catalog if x["zn_pct"] > 0), None)
    if role == "b":
        return next((x for x in catalog if x["b_pct"] > 0), None)
    return None


def _карта_ресурсів_господарства(raw_res: Any) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    items: list[dict[str, Any]] = []
    if isinstance(raw_res, dict):
        for k, v in raw_res.items():
            if isinstance(v, dict):
                items.append({"name": k, **v})
    elif isinstance(raw_res, list):
        items = [x for x in raw_res if isinstance(x, dict)]
    for it in items:
        nm = str(it.get("name") or it.get("назва") or "").strip().lower()
        if not nm:
            continue
        pv = _fnum(it.get("price_uah")) if _fnum(it.get("price_uah")) is not None else (_fnum(it.get("ціна_грн_т")) if _fnum(it.get("ціна_грн_т")) is not None else _fnum(it.get("price")))
        st = _fnum(it.get("stock_t")) if _fnum(it.get("stock_t")) is not None else _fnum(it.get("залишок_т"))
        ct = _fnum(it.get("contract_t")) if _fnum(it.get("contract_t")) is not None else _fnum(it.get("контракти_т"))
        out[nm] = {
            "price_uah_t": pv,
            "stock_t": st,
            "contract_t": ct,
            "src": str(it.get("src") or it.get("джерело") or "ресурси господарства"),
        }
    return out


def _пошук_ресурсу(res_map: dict[str, dict[str, Any]], prod_name: str, rec_id: str = "") -> dict[str, Any] | None:
    if not res_map:
        return None
    low = prod_name.strip().lower()
    if low in res_map:
        return res_map[low]
    if rec_id and rec_id.lower() in res_map:
        return res_map[rec_id.lower()]
    # Безпечний пошук по основній частині назви (напр. «Карбамід» -> «Карбамід (сечовина)»)
    base = low.split("(")[0].strip()
    for k, v in res_map.items():
        k_base = k.split("(")[0].strip()
        if k == base or (len(k_base) >= 4 and k_base in low) or (len(base) >= 4 and base in k):
            return v
    return None


def _оцінити_сумісність_техніки(
    farm_machines: list[dict[str, Any]],
    machine_models: list[dict[str, Any]],
    спосіб_внесення: str,
    має_рідкі_операції: bool,
    має_розкидання: bool,
    є_зони_vra: bool,
) -> dict[str, Any]:
    """Перевіряє відповідність обраної технології живлення наявним бункерам і VRA техніки господарства."""
    model_by_name = {str(m.get("name") or "").strip().lower(): m for m in machine_models if isinstance(m, dict)}
    dry_hoppers = 0
    liq_hoppers = 0
    has_spreader = False
    has_sprayer = False
    vra_planter = False
    vra_spreader = False
    planters: list[str] = []

    for fm in farm_machines:
        if not isinstance(fm, dict):
            continue
        op = str(fm.get("operation") or fm.get("category") or "").lower()
        nm = str(fm.get("name") or "").lower()
        mod = model_by_name.get(str(fm.get("model_name") or "").strip().lower())
        hoppers = fm.get("hoppers") if isinstance(fm.get("hoppers"), list) else (mod.get("hoppers") if mod and isinstance(mod.get("hoppers"), list) else [])
        vra = bool(
            (fm.get("vra_compatible") if "vra_compatible" in fm else (mod.get("vra_compatible") if mod else False))
            or str(fm.get("control_mode") or "").strip().lower() == "vra"
        )
        if "сів" in op or "sow" in op or "сівалк" in op or "planter" in op:
            planters.append(str(fm.get("name") or "Сівалка"))
            if vra:
                vra_planter = True
            d_cnt = 0
            l_cnt = 0
            for h in hoppers:
                if not isinstance(h, dict):
                    continue
                kind = str(h.get("kind") or "").lower()
                if "рідк" in kind or "liquid" in kind:
                    l_cnt += 1
                elif "сух" in kind or "твер" in kind or "dry" in kind or "добр" in kind or "gran" in kind:
                    d_cnt += 1
            if not hoppers:
                d_cnt = int(fm.get("dry_hoppers") or (1 if fm.get("has_fert_hopper", True) else 0))
                l_cnt = int(fm.get("liquid_hoppers") or (1 if fm.get("has_liquid_starter") else 0))
            dry_hoppers = max(dry_hoppers, d_cnt)
            liq_hoppers = max(liq_hoppers, l_cnt)
        elif "розкид" in op or "добрив" in op or "spread" in nm or "розкид" in nm or "za-ts" in nm or "za-m" in nm:
            has_spreader = True
            if vra:
                vra_spreader = True
        elif "обприск" in op or "spray" in nm or "обприск" in nm:
            has_sprayer = True

    if not farm_machines:
        return {
            "техніка_задана": False,
            "сумісна": True,
            "причина": "Техніка господарства не передана — оцінку бункерів відкладено",
            "vra_можливе": None,
        }

    issues: list[str] = []
    if спосіб_внесення == "sow_1fert" and (dry_hoppers + liq_hoppers) < 1:
        issues.append("Сівалка не має жодного бункера під добрива для способу sow_1fert")
    if спосіб_внесення == "sow_2fert" and not ((dry_hoppers >= 2) or (dry_hoppers >= 1 and liq_hoppers >= 1)):
        issues.append("Спосіб sow_2fert потребує 2 бункери добрив (2 сухі або сухий+рідкий), але в господарстві такої сівалки немає")
    if має_рідкі_операції and not has_sprayer and liq_hoppers == 0:
        issues.append("Заплановано рідке внесення, але обприскувача чи рідкого аплікатора не знайдено")
    if має_розкидання and not has_spreader:
        issues.append("Заплановано розкидання гранул, але розкидача в парку техніки не вказано")

    vra_possible = (vra_planter or vra_spreader) if є_зони_vra else False
    if є_зони_vra and not vra_possible:
        vra_note = "Є карта зон, але наявні машини не сумісні зі змінною нормою (VRA вимкнено)"
    elif є_зони_vra:
        vra_note = "Карта зон і VRA-сумісна техніка підтверджені"
    else:
        vra_note = "Поле без карти зон"

    return {
        "техніка_задана": True,
        "сумісна": len(issues) == 0,
        "причина": "; ".join(issues) if issues else "Бункери та агрегати відповідають обраній схемі внесення",
        "сухі_бункери_сівалки": dry_hoppers,
        "рідкі_аплікатори_сівалки": liq_hoppers,
        "vra_можливе": vra_possible,
        "vra_примітка": vra_note,
        "машини_сівби": planters,
    }


def _нормалізувати_методику_живлення(raw: Any) -> str:
    s = str(raw or "SWAT").strip()
    low = s.lower()
    aliases = {
        "swat": "SWAT",
        "ward": "WARD",
        "midwest": "Midwest",
        "німеччина": "Німеччина",
        "germany": "Німеччина",
        "vdlufa": "Німеччина",
        "tlllr": "Німеччина",
        "midwestlabs": "MidwestLabs",
        "midwest labs": "MidwestLabs",
        "midwest_labs": "MidwestLabs",
        "kansas": "Kansas",
        "k-state": "Kansas",
        "онтаріо": "Онтаріо",
        "ontario": "Онтаріо",
        "omafra": "Онтаріо",
        "польща": "Польща",
        "poland": "Польща",
        "iung": "Польща",
    }
    return aliases.get(low, s if s in {m["id"] for m in ЖПр.МЕТОДИКИ} else "SWAT")


def _підібрати_фізичний_кошик_жадібно(
    *,
    catalog: list[dict[str, Any]],
    res_map: dict[str, dict[str, Any]],
    op_rates: list[dict[str, Any]],
    area_ha: float | None,
    strategy_name: str,
    n_goal: float | None,
    p_goal: float | None,
    k_goal: float | None,
    s_goal: float | None,
    zn_goal: float | None,
    вапно_т_га: float,
    спосіб_внесення: str,
    розд_вапно: bool,
    стеля_n: float,
    lime_rule_price_t: float | None,
    lime_app_rate_ha: float | None = None,
    pk_mult_override: float | None = None,
    enforce_salt_cap: bool = True,
) -> dict[str, Any]:
    """Формує фізичні операції з добривами з `добрива.json`, складську відомість та дотримання ЖВ-005/006/010/040."""
    # Для 7 зовнішніх методик стратегія вже врахована в формулах методики (`pk_mult_override=1.0`);
    # для базової SWAT (у книзі немає окремих таблиць Підтримання/Наростання) — орієнтовний множник (припущення проєкту, вилка ±5 %).
    pk_mult_source = "методика_зовнішня" if pk_mult_override is not None else ("swat_достатність" if strategy_name == "Достатність" else "припущення_проєкту_swat_множник")
    pk_mult = float(pk_mult_override) if pk_mult_override is not None else (
        1.0 if strategy_name == "Достатність" else (1.12 if strategy_name == "Підтримання" else 1.25)
    )
    p_need = round(float(p_goal) * pk_mult, 1) if isinstance(p_goal, (int, float)) and p_goal > 0 else 0.0
    k_need = round(float(k_goal) * pk_mult, 1) if isinstance(k_goal, (int, float)) and k_goal > 0 else 0.0
    s_need = round(float(s_goal), 1) if isinstance(s_goal, (int, float)) and s_goal > 0 else 0.0
    zn_need = round(float(zn_goal), 2) if isinstance(zn_goal, (int, float)) and zn_goal > 0 else 0.0
    n_need = round(min(стеля_n, max(0.0, float(n_goal))), 1) if isinstance(n_goal, (int, float)) and n_goal > 0 else 0.0

    ops: list[dict[str, Any]] = []
    furrow_cap = float(ЖПр.ТВЕРДІ_ПРАВИЛА["ЖВ-010"]["макс_сума_кг_га"])
    salt_in_row = 0.0
    salt_violation = False

    def _add_op(prod: dict[str, Any] | None, phys_kg_ha: float, *, season_stage: str, way: str, shared_sowing: bool, in_furrow: bool = False, note: str = "") -> tuple[float, float, float, float]:
        if prod is None or phys_kg_ha <= 0.1:
            return 0.0, 0.0, 0.0, 0.0
        n_kg = round(phys_kg_ha * prod["n_pct"] / 100.0, 2)
        p_kg = round(phys_kg_ha * prod["p2o5_pct"] / 100.0, 2)
        k_kg = round(phys_kg_ha * prod["k2o_pct"] / 100.0, 2)
        s_kg = round(phys_kg_ha * prod["s_pct"] / 100.0, 2)

        rate_op = None
        if not shared_sowing:
            if way == "liming":
                for r in op_rates:
                    if "вапн" in str(r.get("operation") or "").lower() and _fnum(r.get("rate_uah_ha")) is not None:
                        rate_op = float(r["rate_uah_ha"])
                        break
                if rate_op is None and isinstance(lime_app_rate_ha, (int, float)):
                    rate_op = float(lime_app_rate_ha)
            else:
                op_key = "розкид" if way == "broadcast" else "обприск"
                for r in op_rates:
                    if op_key in str(r.get("operation") or "").lower() and _fnum(r.get("rate_uah_ha")) is not None:
                        rate_op = float(r["rate_uah_ha"])
                        break

        res_info = _пошук_ресурсу(res_map, prod["назва"], prod["rec_id"])
        price_t: float | None = res_info["price_uah_t"] if res_info else None
        price_src = res_info["src"] if (res_info and price_t is not None) else None
        if prod["is_lime"] and price_t is None and isinstance(lime_rule_price_t, (int, float)):
            price_t = float(lime_rule_price_t)
            price_src = "правило Власника ВЛ-ВАПНО-ЦІНА"

        cost_ha = round((phys_kg_ha / 1000.0) * price_t, 2) if price_t is not None else None
        has_area = isinstance(area_ha, (int, float)) and float(area_ha) > 0.0
        need_t = round((phys_kg_ha * float(area_ha)) / 1000.0, 3) if has_area else None
        stock_t = res_info["stock_t"] if res_info else None
        contract_t = res_info["contract_t"] if res_info else None
        buy_t = (
            round(max(0.0, need_t - float(stock_t or 0.0) - float(contract_t or 0.0)), 3)
            if need_t is not None
            else None
        )

        ops.append({
            "rec_id": prod["rec_id"],
            "продукт": prod["назва"],
            "форма": prod["форма"],
            "етап_сезону": season_stage,
            "спосіб_внесення": way,
            "суміщено_з_посівом": shared_sowing,
            "в_борозну_рядок": in_furrow,
            "вартість_проходу_грн_га": 0.0 if shared_sowing else rate_op,
            "фіз_норма_кг_га": round(phys_kg_ha, 1),
            "елементи_кг_га": {"N": n_kg, "P2O5": p_kg, "K2O": k_kg, "S": s_kg},
            "сіль_N_K2O_кг_га": round(n_kg + k_kg, 2) if in_furrow else 0.0,
            "ціна_грн_т": price_t,
            "статус_ціни": "відома" if price_t is not None else "ціна не вказана",
            "джерело_ціни": price_src or "не вказано в farm_resource",
            "вартість_добрива_грн_га": cost_ha,
            "потреба_т": need_t,
            "залишок_складу_т": stock_t,
            "контракти_т": contract_t,
            "докупити_т": buy_t,
            "примітка": note,
        })
        return n_kg, p_kg, k_kg, s_kg

    # 1. Вапно (ЖВ-005: >= 0.5 т/га, <= 1.5 т/га за прохід; ЖВ-006: окремим проходом від NH4+/P)
    if вапно_т_га >= 0.5:
        lime_prod = _підібрати_продукт(catalog, "lime")
        _add_op(
            lime_prod,
            вапно_т_га * 1000.0,
            season_stage="осінь_меліорація" if розд_вапно else "весна_суміщено_КОНФЛІКТ",
            way="liming",
            shared_sowing=False,
            note="Окремий меліоративний прохід ЖВ-006" if розд_вапно else "ПОРУШЕННЯ ЖВ-006: суміщено з NP!",
        )

    # 2. Калій основним розкиданням восени
    rem_n, rem_p, rem_k, rem_s = n_need, p_need, k_need, s_need
    if rem_k > 0:
        k_prod = _підібрати_продукт(catalog, "k")
        if k_prod and k_prod["k2o_pct"] > 0:
            phys_k = (rem_k * 100.0) / k_prod["k2o_pct"]
            dn, dp, dk, ds = _add_op(k_prod, phys_k, season_stage="осінь_основне", way="broadcast", shared_sowing=False)
            rem_n = max(0.0, rem_n - dn)
            rem_k = max(0.0, rem_k - dk)
            rem_s = max(0.0, rem_s - ds)

    # 3. Фосфор і сірка (частина або все — у рядок/стрічку під посів якщо sow_1fert/sow_2fert, з контролем ЖВ-010!)
    if rem_p > 0:
        p_prod = _підібрати_продукт(catalog, "nps") if rem_s >= 8.0 else _підібрати_продукт(catalog, "p_map")
        if not p_prod:
            p_prod = _підібрати_продукт(catalog, "p_map")
        if p_prod and p_prod["p2o5_pct"] > 0:
            use_starter = спосіб_внесення in ("sow_1fert", "sow_2fert")
            phys_p = (rem_p * 100.0) / p_prod["p2o5_pct"]
            # Якщо в борозну йде N+K2O > 25 кг/га за ЖВ-010, обмежуємо припосівну частину
            salt_per_kg = (p_prod["n_pct"] + p_prod["k2o_pct"]) / 100.0
            in_furrow_flag = use_starter
            if use_starter and salt_per_kg > 0 and enforce_salt_cap:
                max_phys_row = furrow_cap / salt_per_kg
                if phys_p > max_phys_row:
                    # Ділимо: безпечна стартова доза в борозну/стрічку з посівом, решта — осінь розкиданням
                    dn1, dp1, dk1, ds1 = _add_op(
                        p_prod, max_phys_row, season_stage="посів_старт", way=спосіб_внесення,
                        shared_sowing=True, in_furrow=True, note="Обмежено ЖВ-010 (N+K₂O ≤ 25 кг/га в борозну)",
                    )
                    salt_in_row += dn1 + dk1
                    rem_n = max(0.0, rem_n - dn1)
                    rem_p = max(0.0, rem_p - dp1)
                    rem_s = max(0.0, rem_s - ds1)
                    phys_rest = max(0.0, (rem_p * 100.0) / p_prod["p2o5_pct"])
                    if phys_rest > 5.0:
                        dn2, dp2, dk2, ds2 = _add_op(p_prod, phys_rest, season_stage="осінь_основне", way="broadcast", shared_sowing=False)
                        rem_n = max(0.0, rem_n - dn2)
                        rem_p = max(0.0, rem_p - dp2)
                        rem_s = max(0.0, rem_s - ds2)
                else:
                    dn, dp, dk, ds = _add_op(p_prod, phys_p, season_stage="посів_старт", way=спосіб_внесення, shared_sowing=True, in_furrow=True)
                    salt_in_row += dn + dk
                    rem_n = max(0.0, rem_n - dn)
                    rem_p = max(0.0, rem_p - dp)
                    rem_s = max(0.0, rem_s - ds)
            else:
                dn, dp, dk, ds = _add_op(
                    p_prod,
                    phys_p,
                    season_stage="посів_старт" if use_starter else "осінь_основне",
                    way=спосіб_внесення if use_starter else "broadcast",
                    shared_sowing=use_starter,
                    in_furrow=in_furrow_flag,
                )
                if in_furrow_flag:
                    salt_in_row += dn + dk
                    if salt_in_row > furrow_cap:
                        salt_violation = True
                rem_n = max(0.0, rem_n - dn)
                rem_p = max(0.0, rem_p - dp)
                rem_s = max(0.0, rem_s - ds)

    # 4. Залишок сірки (Сульфат амонію, при дотриманні ЖВ-040 N-стелі)
    if rem_s >= 4.0 and rem_n >= 4.0:
        s_prod = _підібрати_продукт(catalog, "s_am")
        if s_prod and s_prod["s_pct"] > 0:
            phys_s = min((rem_s * 100.0) / s_prod["s_pct"], (rem_n * 100.0) / max(1.0, s_prod["n_pct"]))
            dn, dp, dk, ds = _add_op(s_prod, phys_s, season_stage="весна_передпосівне", way="broadcast", shared_sowing=False)
            rem_n = max(0.0, rem_n - dn)
            rem_s = max(0.0, rem_s - ds)

    # 5. Залишок азоту (КАС-32 або Карбамід — із суворим дотриманням стелі N ЖВ-040!)
    if rem_n >= 2.0:
        prefer_liq = спосіб_внесення in ("sow_2fert", "sidedress") or strategy_name != "Достатність"
        n_prod = _підібрати_продукт(catalog, "n_liq" if prefer_liq else "n_solid") or _підібрати_продукт(catalog, "n_solid")
        if n_prod and n_prod["n_pct"] > 0:
            phys_n = (rem_n * 100.0) / n_prod["n_pct"]
            _add_op(
                n_prod,
                phys_n,
                season_stage="весна_підживлення" if n_prod["is_liquid"] else "весна_передпосівне",
                way="sidedress" if n_prod["is_liquid"] else "broadcast",
                shared_sowing=False,
            )

    # 6. Листковий Zn якщо є дефіцит
    if zn_need >= 0.3:
        zn_prod = _підібрати_продукт(catalog, "zn")
        if zn_prod and zn_prod["zn_pct"] > 0:
            phys_zn = min(5.0, (zn_need * 100.0) / zn_prod["zn_pct"])
            _add_op(zn_prod, phys_zn, season_stage="вегетація_листкове", way="foliar", shared_sowing=False)

    # Підсумок вартості без вигадування цін
    mineral_ops = [o for o in ops if not any(w in o["продукт"].lower() for w in ("вапно", "дефекат", "доломіт"))]
    priced_all = all(o["вартість_добрива_грн_га"] is not None for o in ops) if ops else False
    any_mineral_priced = any(o["вартість_добрива_грн_га"] is not None for o in mineral_ops)
    partial_cost = round(sum(float(o["вартість_добрива_грн_га"]) for o in ops if o["вартість_добрива_грн_га"] is not None), 2)
    pass_cost = round(sum(float(o["вартість_проходу_грн_га"]) for o in ops if isinstance(o["вартість_проходу_грн_га"], (int, float))), 2)

    if not ops:
        total_cost: float | None = None
        price_status = "операції відсутні"
    elif mineral_ops and not any_mineral_priced:
        # Жодної ціни мінерального добрива немає в farm_resource — не вигадуємо вартість!
        total_cost = None
        price_status = "ціна не вказана"
    elif priced_all:
        total_cost = round(partial_cost + pass_cost, 2)
        price_status = "повна"
    else:
        total_cost = None
        price_status = "часткова (бракує цін у farm_resource)"

    procurement = [
        {
            "rec_id": o["rec_id"],
            "продукт": o["продукт"],
            "потреба_т": o["потреба_т"],
            "залишок_складу_т": o["залишок_складу_т"],
            "контракти_т": o["контракти_т"],
            "докупити_т": o["докупити_т"],
            "ціна_грн_т": o["ціна_грн_т"],
            "статус_ціни": o["статус_ціни"],
        }
        for o in ops
    ]
    total_elems = {
        "N": round(sum(o["елементи_кг_га"]["N"] for o in ops), 1),
        "P2O5": round(sum(o["елементи_кг_га"]["P2O5"] for o in ops), 1),
        "K2O": round(sum(o["елементи_кг_га"]["K2O"] for o in ops), 1),
        "S": round(sum(o["елементи_кг_га"]["S"] for o in ops), 1),
    }
    return {
        "кошик_добрив": ops,
        "відомість_закупівлі": procurement,
        "сума_елементів_кг_га": total_elems,
        "сіль_в_рядку_кг_га": round(salt_in_row, 2),
        "порушення_ЖВ010": salt_violation or (salt_in_row > furrow_cap + 1e-6),
        "вартість_живлення_грн_га": total_cost,
        "часткова_вартість_грн_га": partial_cost if any_mineral_priced or partial_cost > 0 else None,
        "статус_ціни": price_status,
        "має_рідкі": any(o["форма"] == "рідке" for o in ops),
        "має_розкидання": any(o["спосіб_внесення"] in ("broadcast", "liming") for o in ops),
    }


def _підібрати_фізичний_кошик(
    *,
    catalog: list[dict[str, Any]],
    res_map: dict[str, dict[str, Any]],
    op_rates: list[dict[str, Any]],
    area_ha: float | None,
    strategy_name: str,
    n_goal: float | None,
    p_goal: float | None,
    k_goal: float | None,
    s_goal: float | None,
    zn_goal: float | None,
    вапно_т_га: float,
    спосіб_внесення: str,
    розд_вапно: bool,
    стеля_n: float,
    lime_rule_price_t: float | None,
    lime_app_rate_ha: float | None = None,
    pk_mult_override: float | None = None,
    enforce_salt_cap: bool = True,
    mgo_goal: float | None = None,
    b_goal: float | None = None,
    mn_goal: float | None = None,
    cu_goal: float | None = None,
    is_peat_soil: bool = False,
    crop_name: str = "",
    ph_h2o: float | None = None,
    use_lp: bool = True,
) -> dict[str, Any]:
    """LP-кошик добрив (`живлення_лп.py`, HiGHS) із чесним порівнянням проти жадібного базового кошика."""
    greedy_res = _підібрати_фізичний_кошик_жадібно(
        catalog=catalog, res_map=res_map, op_rates=op_rates, area_ha=area_ha,
        strategy_name=strategy_name, n_goal=n_goal, p_goal=p_goal, k_goal=k_goal,
        s_goal=s_goal, zn_goal=zn_goal, вапно_т_га=вапно_т_га, спосіб_внесення=спосіб_внесення,
        розд_вапно=розд_вапно, стеля_n=стеля_n, lime_rule_price_t=lime_rule_price_t,
        lime_app_rate_ha=lime_app_rate_ha, pk_mult_override=pk_mult_override,
        enforce_salt_cap=enforce_salt_cap,
    )
    if not use_lp:
        greedy_res.setdefault("рушій_кошика", "greedy_baseline")
        return greedy_res
    return ЖЛп.оптимізувати_кошик_добрив_лп(
        catalog=catalog,
        res_map=res_map,
        op_rates=op_rates,
        area_ha=area_ha,
        strategy_name=strategy_name,
        n_goal=n_goal,
        p_goal=p_goal,
        k_goal=k_goal,
        s_goal=s_goal,
        zn_goal=zn_goal,
        mgo_goal=mgo_goal,
        b_goal=b_goal,
        mn_goal=mn_goal,
        cu_goal=cu_goal,
        вапно_т_га=вапно_т_га,
        спосіб_внесення=спосіб_внесення,
        розд_вапно=розд_вапно,
        стеля_n=стеля_n,
        lime_rule_price_t=lime_rule_price_t,
        lime_app_rate_ha=lime_app_rate_ha,
        pk_mult_override=pk_mult_override,
        enforce_salt_cap=enforce_salt_cap,
        is_peat_soil=is_peat_soil,
        crop_name=crop_name,
        ph_h2o=ph_h2o,
        role_fallback_fn=_підібрати_продукт,
        greedy_baseline_cost_ha=greedy_res.get("вартість_живлення_грн_га"),
    )


def _правила_живлення_кеш(
    memory: ПМ.FieldMemoryView,
    рік_плану: int,
    сценарій_погоди: str = "нормальний",
    реєстр_правил: Any = None,
) -> dict[str, Any]:
    zones_sig = tuple(
        (
            round(float(z.get("pH") or z.get("pH_H2O") or 0.0), 2),
            round(float(z.get("P_bray") or z.get("P_olsen") or z.get("P_m3") or z.get("P_cal") or z.get("P_kirsanov") or z.get("P_chirikov") or z.get("P_unknown") or 0.0), 1),
            str(z.get("P_метод") or ""),
            round(float(z.get("K") or 0.0), 1),
            round(float(z.get("OM") or 0.0), 2),
            bool(z.get("зрошення")),
        )
        for z in (memory.soil_zones or ())
        if isinstance(z, dict)
    )
    reg_sig = id(реєстр_правил) if реєстр_правил is not None else 0
    ключ = (
        memory.field_id,
        memory.memory_revision,
        zones_sig,
        int(рік_плану),
        str(сценарій_погоди or "нормальний"),
        reg_sig,
    )
    if ключ not in _КЕШ_ПРАВИЛ_ЖИВЛЕННЯ:
        if len(_КЕШ_ПРАВИЛ_ЖИВЛЕННЯ) >= 512:
            _КЕШ_ПРАВИЛ_ЖИВЛЕННЯ.clear()
        _КЕШ_ПРАВИЛ_ЖИВЛЕННЯ[ключ] = ЖПр.оцінити_правила_живлення(
            memory,
            target_season=рік_плану,
            сценарій_погоди=str(сценарій_погоди or "нормальний"),
            реєстр_правил=реєстр_правил,
        )
    return _КЕШ_ПРАВИЛ_ЖИВЛЕННЯ[ключ]


class ЖивленняРозвязувач(РБ.БазовийРозвязувач):
    назва_профілю = "живлення_варіанти"
    етап_ід: КП.StageId = "живлення"
    версія_правил = f"{ВЕРСІЯ_МОДУЛЯ}+{ЖПр.ВЕРСІЯ_МОДУЛЯ}"
    читаю_з = (
        "crop_plan",
        "canopy_and_sowing",
        "soil_moisture_profile",
        "nitrogen_and_fertility",
        "residue_and_tillage_state",
    )
    публікую_в_контекст = ("nitrogen_and_fertility", "operations_resources_money")

    def побудувати_контекст(
        self,
        memory: ПМ.FieldMemoryView,
        *,
        cross_ctx: КП.ПланКонтекстПоля | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        рік_плану = int(kwargs.get("target_season") or (cross_ctx.season if cross_ctx else int(memory.season) + 1))
        patch: dict[str, Any] = {}
        if cross_ctx and "живлення" in cross_ctx.applied_patches:
            patch.update(cross_ctx.applied_patches["живлення"])
        if isinstance(kwargs.get("constraint_patch"), dict):
            patch.update(kwargs["constraint_patch"])

        crop_coup = (cross_ctx.couplings.get("crop_plan").value if (cross_ctx and cross_ctx.couplings.get("crop_plan")) else None) or {}
        sow_coup = (cross_ctx.couplings.get("canopy_and_sowing").value if (cross_ctx and cross_ctx.couplings.get("canopy_and_sowing")) else None) or {}
        moist_coup = (cross_ctx.couplings.get("soil_moisture_profile").value if (cross_ctx and cross_ctx.couplings.get("soil_moisture_profile")) else None) or {}
        fert_coup = (cross_ctx.couplings.get("nitrogen_and_fertility").value if (cross_ctx and cross_ctx.couplings.get("nitrogen_and_fertility")) else None) or {}
        res_coup = (cross_ctx.couplings.get("residue_and_tillage_state").value if (cross_ctx and cross_ctx.couplings.get("residue_and_tillage_state")) else None) or {}

        raw_crop_n = kwargs.get("культура") or crop_coup.get("crop_t") or sow_coup.get("crop")
        культура = str(raw_crop_n).strip() if raw_crop_n else None
        сценарій_погоди = str(kwargs.get("сценарій_погоди") or (cross_ctx.weather_scenario if cross_ctx else moist_coup.get("weather_scenario") or "нормальний"))
        реєстр_правил = (
            kwargs.get("реєстр_правил")
            if isinstance(kwargs.get("реєстр_правил"), ПВ.РеєстрПравилВласника)
            else ПВ.РеєстрПравилВласника.завантажити_типові()
        )
        правила_живл = _правила_живлення_кеш(memory, рік_плану, сценарій_погоди, реєстр_правил=реєстр_правил)
        методика = _нормалізувати_методику_живлення(kwargs.get("методика") or patch.get("nutrition_method") or "SWAT")
        return {
            "memory": memory,
            "cross_ctx": cross_ctx,
            "farm_preset": str(kwargs.get("farm_preset") or (getattr(cross_ctx, "farm_preset", None) if cross_ctx else None) or "збалансований"),
            "реєстр_правил": реєстр_правил,
            "рік_плану": рік_плану,
            "культура": культура,
            "сценарій_погоди": сценарій_погоди,
            "правила_живл": правила_живл,
            "crop_coup": crop_coup,
            "sow_coup": sow_coup,
            "moist_coup": moist_coup,
            "fert_coup": fert_coup,
            "res_coup": res_coup,
            "patch": patch,
            "методика": методика,
            "catalog": _завантажити_довідник_добрив(kwargs.get("fertilizer_catalog")),
            "res_map": _карта_ресурсів_господарства(kwargs.get("farm_resources")),
            "farm_machines": list(kwargs.get("farm_machines") or []),
            "machine_models": list(kwargs.get("machine_models") or []),
            "op_rates": list(kwargs.get("op_rates") or []),
        }

    def визначити_потреби(self, ctx: dict[str, Any]) -> list[dict[str, Any]]:
        к = ctx.get("культура") or "не визначено"
        аналіз_є = bool(((ctx["правила_живл"].get("page") or {}).get("ґрунт") or {}).get("аналіз_є"))
        return [
            КР.потреба(
                ід="nutr_program_and_liming",
                що=f"Сформувати систему живлення та меліорації для «{к}» ({ctx['рік_плану']}, сценарій: {ctx['сценарій_погоди']})",
                стан=КР.ОБҐРУНТОВАНО if аналіз_є else КР.НЕ_ОЦІНЕНО,
                підстава="Книга SWAT (`живлення_книги.py`) + чинні тверді правила ЖВ-040 / ЖВ-005 / ЖВ-006 / ЖВ-010",
                джерела=["app/core/мозок/живлення_правила.py", "app/core/liming.py"],
            )
        ]

    def перевірити_ворота(self, ctx: dict[str, Any], потреби: list[dict[str, Any]]) -> dict[str, Any]:
        if not ctx.get("культура"):
            return КР.ворота(
                КР.НЕ_ДОВЕДЕНО,
                "Культура плану не визначена — живлення не підставляє культуру за замовчуванням",
                "живлення_варіанти",
            )
        ґрунт = ((ctx["правила_живл"].get("page") or {}).get("ґрунт") or {})
        if not ґрунт.get("аналіз_є"):
            return КР.ворота(
                КР.НЕ_ДОВЕДЕНО,
                "Лабораторний аналіз ґрунту відсутній — дефіцити P, K, вапна не вигадуються (діє лише стеля ЖВ-040)",
                "живлення_правила",
            )
        return КР.ворота(КР.ДОПУСТИМО, "Зональний аналіз ґрунту наявний, розрахунок за SWAT та твердими правилами активний", "живлення_правила")

    def оцінити_осі_та_варіанти(
        self,
        ctx: dict[str, Any],
        потреби: list[dict[str, Any]],
        ворота: dict[str, Any],
    ) -> list[dict[str, Any]]:
        к = ctx["культура"]
        if not к:
            return []
        сцен = ctx["сценарій_погоди"]
        patch = ctx["patch"]
        page = ctx["правила_живл"].get("page") or {}
        ґрунт = page.get("ґрунт") or {}
        аналіз_є = bool(ґрунт.get("аналіз_є"))
        ph_поля = ґрунт.get("pH")
        if ph_поля is None:
            _ph_atom = ctx["memory"].soil_raw_for_core or {}
            for _pk in ("pH_H2O", "ph_h2o", "pH", "ph", "pH_KCl"):
                if isinstance(_ph_atom.get(_pk), (int, float)):
                    ph_поля = float(_ph_atom[_pk])
                    break
        кількість_зон = int(ґрунт.get("кількість_зон") or 0)

        методика_id = _нормалізувати_методику_живлення(ctx["методика"])
        запис_к: dict[str, Any] = {}
        for kk, kv in (page.get("культури") or {}).items():
            if НР._збіг_культури(к, kk):
                запис_к = kv
                break
        мірило_т_га = запис_к.get("мірило_т_га")
        елементи_swat = запис_к.get("елементи") or {}
        методики_всі = запис_к.get("методики") or {}

        def _елементи_стратегії(strat_name: str) -> dict[str, Any]:
            if методика_id == "SWAT":
                return елементи_swat
            by_s = методики_всі.get(методика_id) or {}
            return by_s.get(strat_name) or by_s.get("Підтримання") or by_s.get("Достатність") or {}

        def _норма_з(el_map: dict[str, Any], ел: str) -> float | None:
            r = el_map.get(ел) or {}
            return float(r["норма"]) if isinstance(r.get("норма"), (int, float)) else None

        елементи = _елементи_стратегії("Достатність")

        def _норма_ел(ел: str) -> float | None:
            return _норма_з(елементи, ел)

        # 1. Азот із урахуванням ЖВ-040 (реєстр правил Власника + 15 кг N/т зерна), кредиту бобових, соломи C:N та локального способу
        полив_поля = bool(ctx["memory"].atoms.get("passport.irrigation") and ctx["memory"].atoms["passport.irrigation"].value)
        стеля_n = ЖПр.стеля_азоту_кг_га(к, сцен, полив=полив_поля, реєстр_правил=ctx.get("реєстр_правил"))
        cap_15n = ЖПр.стеля_азоту_на_тонну_зерна(к, мірило_т_га)
        if cap_15n is not None:
            стеля_n = min(стеля_n, cap_15n)
        if isinstance(patch.get("cap_nitrogen_rate_kg_ha"), (int, float)):
            стеля_n = min(стеля_n, float(patch["cap_nitrogen_rate_kg_ha"]))

        n_credit = float(ctx["fert_coup"].get("N_credit_kg_ha") or 0.0)
        res_cn = ctx["res_coup"].get("residue_CN") or ctx["fert_coup"].get("residue_CN")
        def_mm = float(ctx["moist_coup"].get("deep_moisture_deficit_mm") or 0.0)
        myco_status = ctx["fert_coup"].get("mycorrhiza_status")

        небо = НР.завантажити_небо()
        cn_thr = float((((небо.get("модель_ризику") or {}).get("абіотичні_правила") or {}).get("іммобілізація_азоту_високий_CN") or {}).get("поріг_cn") or 65)
        needs_straw_starter_n = bool(isinstance(res_cn, (int, float)) and float(res_cn) >= cn_thr)
        straw_n_already_done = bool(ctx["res_coup"].get("straw_n_compensated_by_tillage"))
        straw_n_active = (not straw_n_already_done) and bool(needs_straw_starter_n or patch.get("straw_n_compensated"))
        спосіб_внесення = str(patch.get("application_way") or ("sow_1fert" if ctx["sow_coup"].get("starter_hopper_mode") == "sow_1fert" else "broadcast"))
        коеф_n = float(((ЖПр.ЕФЕКТИВНІСТЬ_СПОСОБІВ.get(спосіб_внесення) or {}).get("коеф_по_елементах") or {}).get("N") or 1.0)

        def _рахувати_n(el_map: dict[str, Any]) -> float | None:
            n_base = _норма_з(el_map, "N")
            if n_base is not None:
                n_target = max(0.0, n_base - n_credit + (15.0 if straw_n_active else 0.0))
                if сцен == "сухий" and def_mm >= 40.0:
                    n_target = min(n_target, стеля_n * 0.90)
                val = round(min(стеля_n, n_target), 1)
            else:
                val = round(float(patch["cap_nitrogen_rate_kg_ha"]), 1) if isinstance(patch.get("cap_nitrogen_rate_kg_ha"), (int, float)) else None
            if val is not None and patch.get("use_localized_n_efficiency") and коеф_n > 1.0:
                val = round(val / коеф_n, 1)
            if val is not None and isinstance(patch.get("n_scale_factor"), (int, float)) and not isinstance(patch.get("n_scale_factor"), bool):
                n_sf = max(0.1, min(1.5, float(patch["n_scale_factor"])))
                val = round(min(стеля_n, max(0.0, val * n_sf)), 1)
            return val

        n_plan = _рахувати_n(елементи)
        p_plan = _норма_ел("P2O5")
        k_plan = _норма_ел("K2O")
        s_plan = _норма_ел("S")
        zn_plan = _норма_ел("Zn")
        вапно_кг = _норма_ел("вапно") or _норма_з(елементи_swat, "вапно")
        if вапно_кг is None and аналіз_є and ph_поля is not None:
            п_вап = ЛМ.потреба(
                None,
                ґрунт.get("pH_буф"),
                к,
                ґрунт.get("CEC"),
                None,
                pH_H2O=float(ph_поля),
            )
            if isinstance(п_вап.get("норма_CaCO3_кг_га"), (int, float)):
                вапно_кг = float(п_вап["норма_CaCO3_кг_га"])
        мін_вапно_кг = float(ЖПр.ТВЕРДІ_ПРАВИЛА["ЖВ-005"]["мін_доза_кг_га"])
        вапно_потрібне = bool(isinstance(вапно_кг, (int, float)) and вапно_кг >= мін_вапно_кг)
        вапно_відкладено = bool(patch.get("defer_liming")) and вапно_потрібне
        вапно_перший_прохід_т = 0.0 if вапно_відкладено else (round(min(1.5, float(вапно_кг) / 1000.0), 2) if вапно_потрібне else 0.0)

        # 2. Перевірка крос-солверних правил та емісія `СигналПерегляду`
        сигнали: list[КП.СигналПерегляду] = []
        ризики_етапу: list[dict[str, Any]] = []

        # (а) Синдром немікоризного попередника (ріпак / пар / буряк перед кукурудзою/соєю/соняшником) -> сигнал у S2 Посів
        crop_traits = небо.get("crop_traits") or {}
        tr_cur = None
        for ck, cv in crop_traits.items():
            if НР._збіг_культури(к, ck):
                tr_cur = cv
                break
        залежна_від_мікоризи = bool(tr_cur and tr_cur.get("мікоризність") != "немікоризна")
        стартовий_бункер_увімкнено = (ctx["sow_coup"].get("starter_hopper_mode") not in (None, "none")) or (спосіб_внесення in ("sow_1fert", "sow_2fert"))
        non_myco_conflict = bool(myco_status == "знижена" and залежна_від_мікоризи and not стартовий_бункер_увімкнено)
        if non_myco_conflict:
            sig_myco = КП.створити_сигнал_перегляду(
                severity="високий_ризик",
                emitter_stage="живлення",
                target_stage="посів",
                target_decision_ref="starter_hopper_mode",
                reason_human=(
                    f"Немікоризний попередник («{ctx['crop_coup'].get('predecessor')}») знижує засвоєння P і Zn на старті «{к}»: "
                    f"потрібен посів зі стартовим внесенням P₂O₅ + Zn у рядок/стрічку (OMAFRA Pub 611)."
                ),
                evidence_refs=("OMAFRA_Pub611_Ch2_7", "небо_ротації:синдром_немікоризного_попередника"),
                quantified_impact={"risk_delta": -0.22, "starter_P2O5_kg_ha": 20.0},
                constraint_patch={"require_starter_furrow_hopper": True},
            )
            сигнали.append(sig_myco)
            ризики_етапу.append({"код": "NON_MYCORRHIZAL_STARTER_P", "назва": sig_myco.reason_human, "рівень": "високий"})

        # (б) Правило НП-03: N > 100 кг/га + загущений стеблостій + вологий рік -> ріст ризику хвороб листя й вилягання
        частка_густ = ctx["sow_coup"].get("density_band_ratio")
        np03_active = bool(
            isinstance(n_plan, (int, float))
            and n_plan > 100.0
            and сцен == "вологий"
            and (частка_густ is None or float(частка_густ) >= 0.50)
            and not patch.get("split_nitrogen")
        )
        if np03_active:
            sig_np03 = КП.створити_сигнал_перегляду(
                severity="високий_ризик",
                emitter_stage="живлення",
                target_stage="посів",
                target_decision_ref="density_seeds_ha",
                reason_human=(
                    f"Правило НП-03: доза N={n_plan:.0f} кг/га (>100) у вологий рік при високій густоті створює загущений вологий стеблостій "
                    f"(ризик хвороб і вилягання) — рекомендовано знизити густоту посіву або розбити N."
                ),
                evidence_refs=("НП-03", "ЖВ-040"),
                quantified_impact={"risk_delta": -0.18, "N_rate": n_plan},
                constraint_patch={"reduce_density_for_canopy": True},
            )
            сигнали.append(sig_np03)
            ризики_етапу.append({"код": "НП-03", "назва": sig_np03.reason_human, "рівень": "високий"})

        # W13 КК-7, КК-9, КК-10: вологозалежна стеля азоту, кредит бобових (з профілю SkyCore), вилягання зернових
        prof_cur_f = ПК.профіль_культури(к)
        prof_pred_f = ПК.профіль_культури(ctx["crop_coup"].get("predecessor"))
        lodg_thr = prof_cur_f.get("поріг_вилягання_n_кг_га")
        high_n_lodging = bool(isinstance(lodg_thr, (int, float)) and isinstance(n_plan, (int, float)) and float(n_plan) >= float(lodg_thr))
        low_n_drop_pgr = bool(isinstance(lodg_thr, (int, float)) and isinstance(n_plan, (int, float)) and float(n_plan) < 0.65 * float(lodg_thr))
        if high_n_lodging:
            сигнали.append(
                КП.створити_сигнал_перегляду(
                    severity="високий_ризик",
                    emitter_stage="живлення",
                    target_stage="захист",
                    target_decision_ref="pgr_and_mildew_shield",
                    reason_human=(
                        f"Високе живлення азотом ({float(n_plan):.0f} ≥ {float(lodg_thr):.0f} кг/га) на «{к}» підвищує ризик вилягання "
                        f"й борошнистої роси — потрібні стійкий сорт, регулятор росту та підсилений фунгіцид."
                    ),
                    evidence_refs=("skycore_crop_profiles:КК-7",),
                    quantified_impact={"N_rate": float(n_plan), "lodging_threshold_N": float(lodg_thr)},
                    constraint_patch={"require_pgr_and_mildew_shield": True, "kk_code": "KK7_HIGH_N_PGR_MILDEW"},
                )
            )

        moisture_limited_n = (
            {
                "обмежено": True,
                "рекомендована_стеля_N_кг_га": round(min(float(n_plan), float(n_plan) * 0.85), 1) if isinstance(n_plan, (int, float)) else None,
                "порада": "За нестачі весняної вологи обмежте верхню дозу азоту, перенесіть основу на старт і зніміть пізнє підживлення.",
            }
            if (сцен == "сухий" or float((ctx.get("moist_coup") or {}).get("spring_moisture_mm") or 150.0) < 100.0)
            else None
        )
        pred_n_credit_profile = prof_pred_f.get("кредит_азоту_кг_га") if prof_pred_f.get("бобова") else None
        pred_n_credit_src = prof_pred_f.get("кредит_азоту_джерело") if prof_pred_f.get("бобова") else None
        acidic_legume_risk = bool(
            prof_cur_f.get("бобова")
            and isinstance(ph_поля, (int, float))
            and float(ph_поля) < float(prof_cur_f.get("мін_ph_азотфіксації") or 5.8)
        )
        starter_p_early_vigor = bool((ctx.get("sow_coup") or {}).get("require_starter_p_early_vigor"))

        # (в) ЖВ-006: несумісність вапна з NH4+ і P в одному внесенні + ЖВ-010: сольова стеля в рядок <= 25 кг/га
        розд_вапно = bool(patch.get("separate_liming_pass", True)) if not patch.get("force_co_apply_lime_np") else False
        zhv006_conflict = bool(вапно_потрібне and ((n_plan or 0) > 0 or (p_plan or 0) > 0) and not розд_вапно)
        if zhv006_conflict:
            ризики_етапу.append({
                "код": "ЖВ-006",
                "назва": "Несумісність вапнування з амонійним азотом і фосфором в одному проході (втрати NH₃ і ретроградація P)",
                "рівень": "критичний",
            })

        furrow_salt_cap = float(ЖПр.ТВЕРДІ_ПРАВИЛА["ЖВ-010"]["макс_сума_кг_га"])
        n_in_row = min(15.0, float(n_plan or 0.0)) if спосіб_внесення in ("sow_1fert", "sow_2fert") else 0.0
        k_in_row = min(10.0, float(k_plan or 0.0)) if (спосіб_внесення == "sow_2fert" and not patch.get("enforce_salt_cap", True)) else 0.0
        zhv010_violation = (n_in_row + k_in_row) > furrow_salt_cap

        # 3. Подвійні радари S3 Живлення (6 осей Радара 1 ↓ та 7 осей Радара 2 ↑)
        if not аналіз_є:
            def_risk = None
            acid_risk = None
            zone_uneven = None
        else:
            def_risk = 0.42 if non_myco_conflict else (0.20 if (p_plan is not None and k_plan is not None) else 0.34)
            acid_risk = (0.64 if (isinstance(ph_поля, (int, float)) and ph_поля < 5.3 and (not вапно_потрібне or вапно_відкладено)) else (0.52 if (isinstance(ph_поля, (int, float)) and ph_поля < 5.6 and вапно_відкладено) else (0.38 if (isinstance(ph_поля, (int, float)) and ph_поля < 5.6) else 0.14))) if ph_поля is not None else None
            zone_uneven = (0.38 if кількість_зон >= 3 else 0.16) if кількість_зон > 0 else None

        water_n_risk = (0.45 if (сцен == "сухий" and (n_plan or 0) > стеля_n * 0.85) else 0.18) if n_plan is not None else None
        incompat_risk = 0.72 if (zhv006_conflict or zhv010_violation) else (0.14 if аналіз_є else None)
        np03_risk = 0.56 if np03_active else (0.20 if n_plan is not None else None)

        радар_1 = РЕ.побудувати_радар_ризиків(
            "живлення",
            {
                "недобір_від_дефіциту": {"значення": def_risk, "статус": "known" if аналіз_є else "unknown", "драйвери": ["синдром немікоризного попередника"] if non_myco_conflict else []},
                "кислотність_і_блокування": {"значення": acid_risk, "статус": "known" if acid_risk is not None else "unknown", "драйвери": [f"pH={ph_поля}, вапно={вапно_перший_прохід_т} т/га"] if ph_поля is not None else []},
                "водний_перекіс_азоту": {"значення": water_n_risk, "статус": "known" if water_n_risk is not None else "unknown", "драйвери": [f"стеля ЖВ-040 ({сцен}): {стеля_n:.0f} кг/га"]},
                "втрати_і_несумісність_жв006_010": {"значення": incompat_risk, "статус": "known" if incompat_risk is not None else "unknown", "драйвери": ["ЖВ-006 розведено в часі" if not zhv006_conflict else "ЖВ-006 КОНФЛІКТ вапно+NP"]},
                "біотичний_ефект_азоту_нп03": {"значення": np03_risk, "статус": "known" if np03_risk is not None else "unknown", "драйвери": ["НП-03 активний"] if np03_active else []},
                "зональна_нерівномірність": {"значення": zone_uneven, "статус": "known" if zone_uneven is not None else "unknown", "драйвери": [f"зон аналізу: {кількість_зон}"] if кількість_зон else []},
            },
        )

        # Ціна та вартість внесення вапна за ВЛ-ВАПНО-ЦІНА-Т / ВЛ-ВАПНО-ВНЕСЕННЯ-ГА
        lime_rule_price = None
        lime_app_rate = None
        reg_rules = ctx.get("реєстр_правил") if isinstance(ctx.get("реєстр_правил"), ПВ.РеєстрПравилВласника) else ПВ.РеєстрПравилВласника.завантажити_типові()
        for rk in ("ВЛ-ВАПНО-ЦІНА-Т", "ВЛ-ВАПНО-ЦІНА"):
            try:
                lime_rule_price = _fnum(reg_rules.значення(rk))
                if lime_rule_price is not None:
                    break
            except KeyError:
                continue
        try:
            lime_app_rate = _fnum(reg_rules.значення("ВЛ-ВАПНО-ВНЕСЕННЯ-ГА"))
        except KeyError:
            lime_app_rate = None

        area_ha = ctx["memory"].area_ha
        enforce_salt = bool(patch.get("enforce_salt_cap", True))
        farm_preset = str(ctx.get("farm_preset") or "збалансований")
        if аналіз_є and not patch.get("force_co_apply_lime_np"):
            if farm_preset in ("мінімум_ризику_в_посуху", "максимум_маржі"):
                strategies = ["Підтримання", "Достатність", "Наростання"]
            elif farm_preset == "оздоровлення_поля":
                strategies = ["Наростання", "Достатність", "Підтримання"]
            else:
                strategies = ["Достатність", "Підтримання", "Наростання"]
        else:
            strategies = ["Достатність"]

        variants_out: list[dict[str, Any]] = []
        cross_ctx_in = ctx.get("cross_ctx")
        adv_j6 = ((cross_ctx_in.analysis_packets_8.get("переваги_Ж6") if (cross_ctx_in and cross_ctx_in.analysis_packets_8) else None) or {})
        sav_59 = float(adv_j6.get("економія_ЖВ059_грн_га") or 0.0) if (аналіз_є and (p_plan or 0.0) == 0.0 and (k_plan or 0.0) == 0.0) else 0.0

        acid_burden = None
        if cross_ctx_in and getattr(cross_ctx_in, "loss_remaining_by_id", None):
            for lid, lrec in cross_ctx_in.loss_remaining_by_id.items():
                if lrec.get("етап_власник") == "живлення":
                    if lid == "loss_nutr_pk_deficit" and аналіз_є and ((p_plan or 0.0) > 0 or (k_plan or 0.0) > 0):
                        cross_ctx_in.зафіксувати_закриття_втрати(
                            lid, етап="живлення", опис="Базове/стартове внесення P₂O₅ і K₂O за книгою SWAT знімає дефіцит елементів"
                        )
                    elif lid == "loss_nutr_acidity_lime" and вапно_потрібне and вапно_перший_прохід_т > 0:
                        acid_burden = lrec.get("щорічний_тягар_мірила_грн_га") or lrec.get("початково_грн_га")
                        cross_ctx_in.зафіксувати_закриття_втрати(
                            lid,
                            етап="живлення",
                            опис=f"Вапнування ({вапно_перший_прохід_т:.2f} т/га за 1-й прохід) знімає щорічний кислотний тягар мірила (окупність не рахується [114])",
                        )
            bridge_base = cross_ctx_in.зведення_закриття_для_етапу("живлення", ("ротація", "посів"))
            bridge_base["економія_ЖВ059_грн_га"] = sav_59
            bridge_base["вапно_тягар_мірила_грн_га_рік"] = acid_burden
            bridge_base["вапно_окупність_рахується"] = False
        else:
            bridge_base = (
                {"етап": "живлення", "економія_ЖВ059_грн_га": sav_59, "вапно_окупність_рахується": False, "неадитивно_з_грошима_кроку": True}
                if sav_59 > 0 else None
            )

        is_peat_soil = ЖЛп.оцінити_торфяність_ґрунту(ctx["memory"].soil_zones)
        n_no3_val, _ = ЖЛп._витягти_n_no3_з_зон_або_атомів(ctx["memory"])
        legume_n = ЖЛп.оцінити_азотфіксацію_бобових(
            к,
            ph_h2o=ph_поля,
            yield_t_ha=мірило_т_га,
            soil_n_min_kg_ha=n_no3_val,
        )

        for idx_v, strat in enumerate(strategies):
            if idx_v == 0 and farm_preset == "максимум_маржі":
                way_v = "sow_2fert"
            elif idx_v == 0:
                way_v = спосіб_внесення
            else:
                way_v = "sow_2fert" if (idx_v == 1 and спосіб_внесення != "sow_2fert") else "broadcast"
            split_v = bool(patch.get("split_nitrogen")) or (idx_v >= 1) or (idx_v == 0 and farm_preset == "мінімум_ризику_в_посуху")
            el_s = _елементи_стратегії(strat)
            n_s = _рахувати_n(el_s)
            p_s = _норма_з(el_s, "P2O5")
            k_s = _норма_з(el_s, "K2O")
            s_s = _норма_з(el_s, "S")
            mgo_s = _норма_з(el_s, "MgO")
            zn_s = _норма_з(el_s, "Zn")
            b_s = _норма_з(el_s, "B")
            mn_s = _норма_з(el_s, "Mn")
            cu_s = _норма_з(el_s, "Cu")
            p_rec_s = el_s.get("P2O5") or {}
            p_compat_ok = p_rec_s.get("код_причини") != "несумісна_витяжка_P"
            p_miss_reason = None if p_compat_ok else str(p_rec_s.get("чому") or "несумісна витяжка P")
            p_compat_methods = list(p_rec_s.get("сумісні_методики") or [])
            approx_notes: list[str] = []
            if p_rec_s.get("орієнтовно") and p_rec_s.get("примітка"):
                approx_notes.append(str(p_rec_s["примітка"]))
            if методика_id == "SWAT" and strat != "Достатність":
                approx_notes.append(f"орієнтовно (множник стратегії «{strat}» для SWAT без окремої таблиці в книзі)")

            basket = _підібрати_фізичний_кошик(
                catalog=ctx["catalog"],
                res_map=ctx["res_map"],
                op_rates=ctx["op_rates"],
                area_ha=area_ha,
                strategy_name=strat,
                n_goal=n_s,
                p_goal=p_s if аналіз_є else None,
                k_goal=k_s if аналіз_є else None,
                s_goal=s_s if аналіз_є else None,
                zn_goal=zn_s if аналіз_є else None,
                вапно_т_га=вапно_перший_прохід_т if аналіз_є else 0.0,
                спосіб_внесення=way_v,
                розд_вапно=розд_вапно,
                стеля_n=стеля_n,
                lime_rule_price_t=lime_rule_price,
                lime_app_rate_ha=lime_app_rate,
                pk_mult_override=(None if методика_id == "SWAT" else 1.0),
                enforce_salt_cap=enforce_salt,
                mgo_goal=mgo_s if аналіз_є else None,
                b_goal=b_s if аналіз_є else None,
                mn_goal=mn_s if аналіз_є else None,
                cu_goal=cu_s if аналіз_є else None,
                is_peat_soil=is_peat_soil,
                crop_name=к,
                ph_h2o=ph_поля,
            ) if (аналіз_є or n_s is not None) else {
                "кошик_добрив": [],
                "відомість_закупівлі": [],
                "сума_елементів_кг_га": {"N": 0.0, "P2O5": 0.0, "K2O": 0.0, "S": 0.0},
                "сіль_в_рядку_кг_га": 0.0,
                "порушення_ЖВ010": False,
                "вартість_живлення_грн_га": None,
                "часткова_вартість_грн_га": None,
                "статус_ціни": "бракує аналізу ґрунту",
                "має_рідкі": False,
                "має_розкидання": False,
                "рушій_кошика": "none_no_soil",
                "економія_проти_жадібного_грн_га": None,
                "використано_зі_складу_т": None,
                "мікроелементи_і_mg": {"торф_правило_Mn_Cu": is_peat_soil, "внесено_листково": []},
            }

            tech_compat = _оцінити_сумісність_техніки(
                ctx["farm_machines"],
                ctx["machine_models"],
                way_v,
                basket["має_рідкі"],
                basket["має_розкидання"],
                кількість_зон >= 2,
            )

            v_salt_bad = bool(zhv010_violation or basket["порушення_ЖВ010"])
            v_incompat = 0.72 if (zhv006_conflict or v_salt_bad) else (0.14 if аналіз_є else None)
            v_r1 = РЕ.побудувати_радар_ризиків(
                "живлення",
                {
                    "недобір_від_дефіциту": {"значення": (max(0.08, (def_risk or 0.2) - 0.04 * idx_v) if аналіз_є else None), "статус": "known" if аналіз_є else "unknown", "драйвери": ["синдром немікоризного попередника"] if non_myco_conflict else []},
                    "кислотність_і_блокування": {"значення": acid_risk, "статус": "known" if acid_risk is not None else "unknown", "драйвери": [f"pH={ph_поля}, вапно={вапно_перший_прохід_т} т/га"] if ph_поля is not None else []},
                    "водний_перекіс_азоту": {"значення": water_n_risk, "статус": "known" if water_n_risk is not None else "unknown", "драйвери": [f"стеля ЖВ-040 ({сцен}): {стеля_n:.0f} кг/га"]},
                    "втрати_і_несумісність_жв006_010": {"значення": v_incompat, "статус": "known" if v_incompat is not None else "unknown", "драйвери": ["ЖВ-006 розведено в часі" if not zhv006_conflict else "ЖВ-006 КОНФЛІКТ вапно+NP"]},
                    "біотичний_ефект_азоту_нп03": {"значення": np03_risk, "статус": "known" if np03_risk is not None else "unknown", "драйвери": ["НП-03 активний"] if np03_active else []},
                    "зональна_нерівномірність": {"значення": zone_uneven, "статус": "known" if zone_uneven is not None else "unknown", "драйвери": [f"зон аналізу: {кількість_зон}"] if кількість_зон else []},
                },
            ) if idx_v > 0 or v_salt_bad else радар_1

            fert_cost = basket["вартість_живлення_грн_га"]
            # Реальні зональні потреби з обраної методики живлення (без вигаданих чисел; None лишається None).
            zone_needs_for_vra: list[dict[str, Any]] | None = None
            n_zones_cnt = len(ctx["memory"].soil_zones or [])
            if idx_v == 0 and аналіз_є and n_zones_cnt >= 2:
                def _z_list(el_name: str) -> list[float | None]:
                    rec_el = el_s.get(el_name) or {}
                    arr = rec_el.get("зони")
                    if isinstance(arr, list) and len(arr) == n_zones_cnt:
                        return [float(x) if isinstance(x, (int, float)) else None for x in arr]
                    return [None] * n_zones_cnt

                z_n_raw = _z_list("N")
                z_p_raw = _z_list("P2O5")
                z_k_raw = _z_list("K2O")
                z_s_raw = _z_list("S")
                z_zn_raw = _z_list("Zn")
                built_zn: list[dict[str, Any]] = []
                any_zn = False
                for zi in range(n_zones_cnt):
                    nz_base = z_n_raw[zi]
                    if nz_base is not None:
                        nz_t = max(0.0, nz_base - n_credit + (15.0 if straw_n_active else 0.0))
                        if сцен == "сухий" and def_mm >= 40.0:
                            nz_t = min(nz_t, стеля_n * 0.90)
                        nz_val: float | None = round(min(стеля_n, nz_t), 1)
                        if patch.get("use_localized_n_efficiency") and коеф_n > 1.0:
                            nz_val = round(nz_val / коеф_n, 1)
                        if isinstance(patch.get("n_scale_factor"), (int, float)) and not isinstance(patch.get("n_scale_factor"), bool):
                            n_sf = max(0.1, min(1.5, float(patch["n_scale_factor"])))
                            nz_val = round(min(стеля_n, max(0.0, nz_val * n_sf)), 1)
                    else:
                        nz_val = None
                    row_zn = {
                        "N": nz_val,
                        "P2O5": z_p_raw[zi],
                        "K2O": z_k_raw[zi],
                        "S": z_s_raw[zi],
                        "Zn": z_zn_raw[zi],
                    }
                    if any(v is not None for v in row_zn.values()):
                        any_zn = True
                    built_zn.append(row_zn)
                if any_zn:
                    zone_needs_for_vra = built_zn

            vra_info = ЖЛп.порахувати_зональні_норми_vra(
                soil_zones=ctx["memory"].soil_zones,
                tech_compat=tech_compat,
                catalog=ctx["catalog"],
                res_map=ctx["res_map"],
                op_rates=ctx["op_rates"],
                спосіб_внесення=way_v,
                стеля_n=стеля_n,
                uniform_basket_cost_ha=fert_cost,
                lime_rule_price_t=lime_rule_price,
                lime_app_rate_ha=lime_app_rate,
                is_peat_soil=is_peat_soil,
                crop_name=к,
                zone_needs_override=zone_needs_for_vra,
                role_fallback_fn=_підібрати_продукт,
            ) if idx_v == 0 else {"vra_доступно": False, "причина": "розраховується_для_базового_варіанта", "зони": []}
            v_r2 = РЕ.побудувати_радар_цінності(
                "живлення",
                {
                    "агрономічна_відповідність_полю": {"значення": (min(0.94, (0.82 if not (non_myco_conflict or zhv006_conflict) else 0.48) + 0.04 * idx_v)) if аналіз_є else None, "статус": "known" if аналіз_є else "unknown"},
                    "економічна_ефективність_маржа": {"значення": (0.80 if way_v in ("sow_1fert", "sow_2fert") else 0.70) if аналіз_є else None, "статус": "partial" if fert_cost is None else "known"},
                    "стійкість_у_3_погодах": {"значення": (0.82 if split_v else 0.76) if not np03_active else 0.52, "статус": "known" if аналіз_є else "partial"},
                    "спадкова_користь_t3": {"значення": (min(0.95, (0.88 if вапно_потрібне else 0.72) + 0.03 * idx_v)) if аналіз_є else None, "статус": "known" if аналіз_є else "unknown"},
                    "технологічна_здійсненність": {"значення": 0.30 if (zhv006_conflict or not tech_compat["сумісна"]) else 0.88, "статус": "known"},
                    "узгодженість_із_пайплайном": {"значення": 0.52 if сигнали else 0.88, "статус": "known"},
                    "доказовість_опори": {"значення": 0.86 if аналіз_є else 0.22, "статус": "known"},
                },
            )

            sum_el = basket["сума_елементів_кг_га"]
            рішення_етапу = {
                "культура": к,
                "аналіз_ґрунту_наявний": аналіз_є,
                "методика": методика_id,
                "стратегія": strat,
                "пресет_господарства": farm_preset,
                "стеля_N_ЖВ040_кг_га": стеля_n,
                "N_кг_га": None if n_s is None else (sum_el["N"] if basket["кошик_добрив"] else n_s),
                "P2O5_кг_га": None if p_s is None else (sum_el["P2O5"] if basket["кошик_добрив"] else p_s),
                "K2O_кг_га": None if k_s is None else (sum_el["K2O"] if basket["кошик_добрив"] else k_s),
                "S_кг_га": None if s_s is None else (sum_el["S"] if basket["кошик_добрив"] else s_s),
                "MgO_кг_га": (basket.get("мікроелементи_і_mg") or {}).get("MgO_кг_га") if mgo_s in (None, 0, 0.0) else mgo_s,
                "Zn_кг_га": zn_s,
                "B_кг_га": b_s,
                "Mn_кг_га": (basket.get("мікроелементи_і_mg") or {}).get("Mn_кг_га", mn_s),
                "Cu_кг_га": (basket.get("мікроелементи_і_mg") or {}).get("Cu_кг_га", cu_s),
                "торф_правило_Mn_Cu": is_peat_soil,
                "рушій_кошика": basket.get("рушій_кошика"),
                "економія_лп_грн_га": basket.get("економія_проти_жадібного_грн_га"),
                "використано_зі_складу_т": basket.get("використано_зі_складу_т"),
                "мікроелементи_і_mg": basket.get("мікроелементи_і_mg"),
                "vra_зони": vra_info,
                "азотфіксація_бобових": legume_n,
                "p_сумісність_витяжки": p_compat_ok,
                "p_причина_не_пораховано": p_miss_reason,
                "сумісні_методики_P": p_compat_methods,
                "орієнтовно_позначки": approx_notes,
                "вапно_перший_прохід_т_га": вапно_перший_прохід_т if аналіз_є else None,
                "вапно_окупність_рахується": False,
                "спосіб_внесення": way_v,
                "вапно_розведено_з_NP_ЖВ006": розд_вапно,
                "дрібне_внесення_N": split_v,
                "компенсація_соломи_N": bool(straw_n_active or straw_n_already_done),
                "кредит_бобових_N_кг_га": n_credit,
                "кредит_азоту_бобових": (
                    {"кредит_N_кг_га": pred_n_credit_profile, "джерело": pred_n_credit_src, "попередник": ctx["crop_coup"].get("predecessor")}
                    if pred_n_credit_profile is not None
                    else None
                ),
                "ризик_азотфіксації_бобових_pH": (
                    "Кислі умови знижують азотфіксацію бобової культури — рекомендовано інокулянт та молібден (Mo)."
                    if acidic_legume_risk
                    else None
                ),
                "вологозалежна_стеля_n": moisture_limited_n,
                "стартовий_P_швидке_змикання": starter_p_early_vigor,
                "високий_N_ризик_вилягання": high_n_lodging,
                "сіль_в_рядку_кг_га": basket["сіль_в_рядку_кг_га"],
                "сіль_індекс_rader_в_рядку": basket.get("сіль_індекс_rader_в_рядку"),
                "статус_сольового_ризику": basket.get("статус_сольового_ризику", "немає_даних"),
                "підкислення_кошика_caco3_кг_га": basket.get("підкислення_кошика_caco3_кг_га"),
                "ph_пріоритет_форми": basket.get("ph_пріоритет_форми"),
                "вартість_живлення_грн_га": fert_cost,
                "часткова_вартість_грн_га": basket["часткова_вартість_грн_га"],
                "статус_ціни": basket["статус_ціни"],
            }

            дії = basket["кошик_добрив"] or [
                {
                    "тип": "живлення",
                    "культура": к,
                    "спосіб": way_v,
                    "N_кг_га": n_s,
                    "P2O5_кг_га": p_s,
                    "K2O_кг_га": k_s,
                    "вапно_т_га": вапно_перший_прохід_т if аналіз_є else None,
                }
            ]
            вар = КР.варіант(
                ід=f"nutr_{к}_{методика_id}_{strat}_{way_v}_{n_s if n_s is not None else 'no_soil'}",
                назва=f"{strat} · Живлення «{к}» ({методика_id}, {way_v})",
                логіка=f"Стеля ЖВ-040 ({сцен})={стеля_n:.0f} кг/га; кредит N={n_credit:.0f}; ЖВ-006 розведено={розд_вапно}; сіль={basket['сіль_в_рядку_кг_га']:.1f} ≤ 25 кг/га",
                дії=дії,
                потреби=потреби,
                перевірки=[
                    КР.перевірка(
                        "потреба",
                        "Дотримання стелі азоту ЖВ-040 та сумісності ЖВ-006/010",
                        КР.ПІДТВЕРДЖЕНО if (zhv006_conflict or v_salt_bad) else КР.НЕ_ВИЯВЛЕНО,
                        рівень="високий" if (zhv006_conflict or v_salt_bad) else None,
                        підстава=f"N={рішення_етапу['N_кг_га']} <= {стеля_n}; ЖВ-006 конфлікт={zhv006_conflict}; сіль в рядку={basket['сіль_в_рядку_кг_га']} кг/га",
                        джерело="app/core/мозок/живлення_правила.py",
                    )
                ],
                гроші_=КР.гроші(
                    базова=float(fert_cost) if fert_cost is not None else 0.0,
                    можлива=float(fert_cost) if fert_cost is not None else 0.0,
                    без_ціни=(
                        ("ціни добрив не вказані",)
                        if (fert_cost is None and (bool(basket["кошик_добрив"]) or any(x is not None and float(x) > 0 for x in (n_s, p_s, k_s, вапно_перший_прохід_т if аналіз_є else None))))
                        else ()
                    ),
                    можлива_без_ціни=(
                        ("ціни добрив не вказані",)
                        if (fert_cost is None and (bool(basket["кошик_добрив"]) or any(x is not None and float(x) > 0 for x in (n_s, p_s, k_s, вапно_перший_прохід_т if аналіз_є else None))))
                        else ()
                    ),
                ),
                переваги=[f"Дотримано чинну стелю ЖВ-040 ({стеля_n:.0f} кг/га)"] + (["Меліорацію розведено в часі з NH₄⁺/P за ЖВ-006"] if вапно_потрібне and розд_вапно else []),
                стан="потребує перевірки" if (zhv006_conflict or not аналіз_є or not tech_compat["сумісна"]) else "узгоджено",
            )
            КР.доповнити(
                вар,
                розвʼязувач="живлення",
                рівень_даних=КР.рівень_даних_поля(історія=bool(ctx["memory"].crop_history), аналіз=аналіз_є),
                опори=[КР.опора("зональний аналіз ґрунту", КР.ДАНІ_ПОЛЯ if аналіз_є else КР.НЕВІДОМО)],
                закриває=[],
                відбиток="",
                поле=ctx["memory"].field_id,
                сезон=ctx["рік_плану"],
            )
            вар["рішення_етапу"] = рішення_етапу
            вар["кошик_добрив"] = basket["кошик_добрив"]
            вар["відомість_закупівлі"] = basket["відомість_закупівлі"]
            вар["сумісність_техніки"] = tech_compat
            вар["радар_ризиків"] = v_r1
            вар["радар_цінності"] = v_r2
            вар["сигнали_перегляду"] = сигнали
            вар["ризики"] = ризики_етапу
            вар["вигоди"] = [{"назва": f"Враховано азотний кредит попередника ({n_credit:.0f} кг/га)"}] if n_credit > 0 else []
            need_list = (
                [{"канал": "E4", "назва": "Лабораторний аналіз ґрунту (pH, P, K, ОР, ЄКО)"}]
                if not аналіз_є
                else ([{"канал": "E3", "назва": "Ціни добрив у farm_resource"}] if fert_cost is None else [])
            )
            if not p_compat_ok and p_miss_reason:
                need_list.append({"канал": "E4", "назва": p_miss_reason, "код": "несумісна_витяжка_P"})
            вар["що_зібрати"] = need_list
            вар["обмеження_для_наступних"] = {
                "N_кг_га": рішення_етапу["N_кг_га"],
                "нп03_активний": np03_active,
                "вапно_т_га": вапно_перший_прохід_т,
            }
            вар["закриття_втрат_поля"] = bridge_base
            variants_out.append(вар)

        return variants_out

    def записати_в_крос_контекст(
        self,
        cross_ctx: КП.ПланКонтекстПоля,
        ctx: dict[str, Any],
        результат: dict[str, Any],
    ) -> None:
        super().записати_в_крос_контекст(cross_ctx, ctx, результат)
        обраний = результат["варіанти"][0] if результат.get("варіанти") else None
        if not обраний:
            return
        ріш = обраний["рішення_етапу"]
        prev_fert = (cross_ctx.couplings.get("nitrogen_and_fertility").value if cross_ctx.couplings.get("nitrogen_and_fertility") else None) or {}
        if cross_ctx.loss_remaining_by_id and not обраний.get("закриття_втрат_поля"):
            обраний["закриття_втрат_поля"] = cross_ctx.зведення_закриття_для_етапу("живлення", ("ротація", "посів"))
        cross_ctx.опублікувати_стик(
            "nitrogen_and_fertility",
            {
                **prev_fert,
                "soil_analysis_present": ріш["аналіз_ґрунту_наявний"],
                "N_cap_ZHV040_kg_ha": ріш["стеля_N_ЖВ040_кг_га"],
                "N_rate_kg_ha": ріш["N_кг_га"],
                "P2O5_rate_kg_ha": ріш["P2O5_кг_га"],
                "K2O_rate_kg_ha": ріш["K2O_кг_га"],
                "S_rate_kg_ha": ріш["S_кг_га"],
                "Zn_rate_kg_ha": ріш["Zn_кг_га"],
                "lime_first_pass_t_ha": ріш["вапно_перший_прохід_т_га"],
                "application_way": ріш["спосіб_внесення"],
                "split_nitrogen": ріш["дрібне_внесення_N"],
                "straw_n_compensated": bool(ріш.get("компенсація_соломи_N")),
                "legume_n_credit_next_kg_ha": ((ріш.get("азотфіксація_бобових") or {}).get("кредит_N_наступній_культурі_кг_га") or 0.0),
                "legume_n_credit_from_prev_kg_ha": ((ріш.get("кредит_азоту_бобових") or {}).get("кредит_N_кг_га")),
                "high_n_lodging_risk": bool(ріш.get("високий_N_ризик_вилягання")),
                "low_n_drop_pgr": bool(isinstance(ПК.профіль_культури(ріш.get("культура")).get("поріг_вилягання_n_кг_га"), (int, float)) and isinstance(ріш.get("N_кг_га"), (int, float)) and float(ріш["N_кг_га"]) < 0.65 * float(ПК.профіль_культури(ріш.get("культура"))["поріг_вилягання_n_кг_га"])),
                "effective_ph_post_liming": (
                    min(6.5, float(ctx["ph_ґрунту"]) + 0.4)
                    if (ctx.get("ph_ґрунту") is not None and float(ріш.get("вапно_перший_прохід_т_га") or 0.0) > 0)
                    else ctx.get("ph_ґрунту")
                ),
                "ph_carryover_flag": (
                    "alkaline_hrac2_slowdown"
                    if (isinstance(ctx.get("ph_ґрунту"), (int, float)) and float(ctx["ph_ґрунту"]) > 7.2)
                    else ("acidic_imi_slowdown" if (isinstance(ctx.get("ph_ґрунту"), (int, float)) and float(ctx["ph_ґрунту"]) < 5.5) else None)
                ),
                "moisture_limited_n_cap": ріш.get("вологозалежна_стеля_n"),
            },
            status="known" if ріш["аналіз_ґрунту_наявний"] else "partial",
            owner_stage="живлення",
            version=self.версія_правил,
            provenance=("живлення_правила.py", "живлення_книги.py", "liming.py"),
        )
        prev_money = (cross_ctx.couplings.get("operations_resources_money").value if cross_ctx.couplings.get("operations_resources_money") else None) or {}
        money_pub: dict[str, Any] = {
            **prev_money,
            "nutrition_cost_uah_ha": ріш["вартість_живлення_грн_га"],
        }
        vra_d = ріш.get("vra_зони") if isinstance(ріш.get("vra_зони"), dict) else {}
        vra_zones_list = list(vra_d.get("зони") or [])
        if len(vra_zones_list) >= 2:
            money_pub["vra_zones_summary"] = {
                "vra_доступно": bool(vra_d.get("vra_доступно")),
                "статус": vra_d.get("статус"),
                "кількість_зон": int(vra_d.get("кількість_зон") or len(vra_zones_list)),
                "зони": vra_zones_list,
                "середньозважена_вартість_грн_га": vra_d.get("середньозважена_вартість_грн_га"),
                "економія_vra_проти_рівномірного_грн_га": vra_d.get("економія_vra_проти_рівномірного_грн_га"),
            }
        cross_ctx.опублікувати_стик(
            "operations_resources_money",
            money_pub,
            status="known" if ріш["вартість_живлення_грн_га"] is not None else "partial",
            owner_stage="живлення",
            version=self.версія_правил,
            provenance=("живлення_варіанти.py",),
        )

    def запропонувати_альтернативи_за_сигналом(
        self,
        memory: ПМ.FieldMemoryView,
        cross_ctx: КП.ПланКонтекстПоля,
        signal: КП.СигналПерегляду,
    ) -> list[dict[str, Any]]:
        """Генерує 2–3 альтернативи живлення (НП-03, локальне внесення з посівом 1.40 по N, розведення вапна ЖВ-006)."""
        patch = signal.constraint_patch or {}
        base_patch = dict(cross_ctx.applied_patches.get("живлення") or {})
        cap_n = patch.get("cap_nitrogen_rate_kg_ha")
        альтернативи = []
        if patch.get("straw_n_compensated"):
            альтернативи.append({
                "ід": "nutr_alt_straw_starter_n",
                "етап_власник": "живлення",
                "назва": "Стартова компенсація +15 кг N/га під іммобілізацію соломи (C:N ≥ 65)",
                "пояснення": "Знімає мікробну іммобілізацію азоту після заробки великої маси соломи (сигнал S5 → S3).",
                "constraint_patch": {
                    **base_patch,
                    "straw_n_compensated": True,
                    "separate_liming_pass": True,
                },
            })
        альтернативи.extend([
            {
                "ід": "nutr_alt_split_and_cap_n",
                "етап_власник": "живлення",
                "назва": f"Дрібне внесення азоту та обмеження дози N ≤ {cap_n or 90:.0f} кг/га (проти НП-03)",
                "пояснення": "Знімає надлишковий вегетативний ріст і вологість у стеблостої у вологий рік, знижуючи тиск листових хвороб.",
                "constraint_patch": {
                    **base_patch,
                    "cap_nitrogen_rate_kg_ha": float(cap_n or 90.0),
                    "split_nitrogen": True,
                    "separate_liming_pass": True,
                },
            },
            {
                "ід": "nutr_alt_localized_sow_1fert",
                "етап_власник": "живлення",
                "назва": "Локальне внесення з посівом (стрічка 5×5, коеф. N = 1.40 за словом Власника 15.12)",
                "пояснення": "Зменшує фізичну норму азоту на ~28.5% при збереженні доступного N і дотримується сольової стелі ЖВ-010 (≤ 25 кг/га).",
                "constraint_patch": {
                    **base_patch,
                    "application_way": "sow_1fert",
                    "use_localized_n_efficiency": True,
                    "enforce_salt_cap": True,
                    "separate_liming_pass": True,
                },
            },
            {
                "ід": "nutr_alt_separate_liming_zhv006",
                "етап_власник": "живлення",
                "назва": "Розведення осінньої меліорації під основний обробіток і весняного стартового NP (ЖВ-005 / ЖВ-006)",
                "пояснення": "Унеможливлює втрати амонійного азоту та блокування фосфору кальцієм вапна.",
                "constraint_patch": {
                    **base_patch,
                    "separate_liming_pass": True,
                    "application_way": "sow_1fert",
                    "split_nitrogen": True,
                },
            },
        ])
        return альтернативи[:3]


def оцінити_варіанти_живлення(
    memory: ПМ.FieldMemoryView,
    *,
    target_season: int | None = None,
    cross_ctx: КП.ПланКонтекстПоля | None = None,
    **kwargs: Any,
) -> dict[str, Any]:
    return ЖивленняРозвязувач().виконати(memory, cross_ctx=cross_ctx, target_season=target_season, **kwargs)
