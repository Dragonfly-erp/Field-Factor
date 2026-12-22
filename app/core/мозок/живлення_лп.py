# -*- coding: utf-8 -*-
"""Хвиля 2 · Пакет W2-B: LP-оптимізатор кошика добрив (`scipy.optimize.linprog` / HiGHS),
повні мікроелементи (`Zn/B/Mn/Cu` + правило торфу), зональний VRA, азотфіксація бобових
та відносні криві відгуку NPK (Mitscherlich-Baule, Варіант А Власника).
"""
from __future__ import annotations

import math
import re
from typing import Any

import numpy as np
from scipy.optimize import linprog

from app.core.мозок import живлення_правила as ЖПр

ВЕРСІЯ_МОДУЛЯ = "живлення_лп/1.0"

_БОБОВІ_КУЛЬТУРИ = {
    "соя": {"фіксація_частка": 0.60, "винос_n_кг_т": 62.0, "мін_кредит": 20.0, "макс_кредит": 45.0, "тип_урожай": 2.6, "стартовий_n_макс": 20.0},
    "горох": {"фіксація_частка": 0.70, "винос_n_кг_т": 45.0, "мін_кредит": 15.0, "макс_кредит": 38.0, "тип_урожай": 3.0, "стартовий_n_макс": 20.0},
}
_ДЖЕРЕЛО_БОБОВИХ = "Salvagiotti et al. (2008), Field Crops Res. 108:1–13 (орієнтир проєкту; потребує підтвердження аналізом ґрунту)"

# Відносні параметри кривої Mitscherlich-Baule `R(N) = 1 - exp(-c_N * N_eff)`
# (орієнтовна агрономічна модель відносного відгуку до мірила; абсолютний урожай не прогнозується!)
_C_N_ЗА_ПОГОДОЮ: dict[str, float] = {
    "сухий": 0.022,      # більш полога крива: ліміт — волога, не лише азот
    "нормальний": 0.017, # стандартний відгук
    "вологий": 0.014,    # крутіший спад при нестачі азоту у вологий рік
}
_ДЖЕРЕЛО_C_N = "Теоретична форма: Mitscherlich (1909) / Baule (1918); коефіцієнти c_N — припущення проєкту, вилка ±20 % без локального калібрування"

_БОРОВИМАГАЮЧІ = ("ріпак", "соняшник", "соя", "горох", "буряк")


def _fnum(v: Any) -> float | None:
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, (int, float)):
        f = float(v)
        return f if math.isfinite(f) else None
    return None


def _нормалізувати_культуру(raw: Any) -> str:
    txt = str(raw or "").strip().lower()
    if "соя" in txt or "сої" in txt:
        return "соя"
    if "горох" in txt:
        return "горох"
    if "кукурудз" in txt:
        return "кукурудза"
    if "пшениц" in txt:
        return "пшениця"
    if "ріпак" in txt:
        return "ріпак"
    if "соняшник" in txt:
        return "соняшник"
    if "ячмін" in txt:
        return "ячмінь"
    return txt


def _витягти_n_no3_з_зон_або_атомів(memory: Any) -> tuple[float | None, str | None]:
    """Читає виміряний `N-NO3` із `soil_zones` або атомів пам'яті; `мг/кг` (0–30 см) переводить у `кг/га` (×3.9)."""
    vals_kg_ha: list[float] = []
    sources: list[str] = []

    if memory is not None:
        for z in (getattr(memory, "soil_zones", None) or ()):
            if not isinstance(z, dict):
                continue
            for k in ("N_NO3_kg_ha", "n_no3_kg_ha", "N_min_kg_ha", "n_min_kg_ha"):
                fv = _fnum(z.get(k))
                if fv is not None and fv >= 0:
                    vals_kg_ha.append(fv)
                    sources.append(f"soil_zones.{k}")
                    break
            else:
                for k in ("NO3", "N_NO3", "n_no3", "n_no3_mg_kg", "nitrate_n"):
                    fv = _fnum(z.get(k))
                    if fv is not None and fv >= 0:
                        vals_kg_ha.append(round(fv * 3.9, 1))
                        sources.append(f"soil_zones.{k}×3.9")
                        break
        if not vals_kg_ha and hasattr(memory, "atoms"):
            atoms = getattr(memory, "atoms") or {}
            for ak in ("soil.n_no3_kg_ha", "soil.n_min_kg_ha"):
                at = atoms.get(ak)
                fv = _fnum(getattr(at, "value", None)) if at is not None else None
                if fv is not None and fv >= 0:
                    vals_kg_ha.append(fv)
                    sources.append(ak)
                    break
            if not vals_kg_ha:
                for ak in ("soil.n_no3", "soil.n_no3_mg_kg", "soil.no3"):
                    at = atoms.get(ak)
                    fv = _fnum(getattr(at, "value", None)) if at is not None else None
                    if fv is not None and fv >= 0:
                        vals_kg_ha.append(round(fv * 3.9, 1))
                        sources.append(f"{ak}×3.9")
                        break

    if not vals_kg_ha:
        return None, None
    return round(sum(vals_kg_ha) / len(vals_kg_ha), 1), sources[0]


_OM_ПРИПИСКА_RE = re.compile(
    r"(?:\bom\b|\bом\b|гумус\w*|organic\s+matter|органічн\w*\s+речовин\w*)"
    r"[^.;\n]{0,20}?(?:(?:>=?|≥|понад|більше|вище)\s*(?P<n>\d+(?:[.,]\d+)?)|(?P<n2>\d+(?:[.,]\d+)?)\s*\+)"
)


_МЕЖА_БЕЗ_НАЗВИ_RE = re.compile(r"(?:>=?|≥|понад|більше|вище)\s*(?P<n>\d+(?:[.,]\d+)?)\s*%")


def _parse_om_value(val: Any) -> tuple[float | None, bool]:
    """Парсить показник OM/гумусу, включно з текстовими записами понад межу приладу (`>21.6`, `понад 21,6%`).

    Повертає `(числова_межа, понад_межу)`. Ніколи не вигадує точне значення вище межі приладу.
    """
    num = _fnum(val)
    if num is not None:
        return num, False
    if not isinstance(val, str):
        return None, False
    s = val.strip().lower().replace("\u00a0", " ")
    if not s:
        return None, False
    is_above = (
        s.startswith(">")
        or "понад" in s
        or "більше" in s
        or "вище" in s
        or bool(re.search(r"\d+(?:[.,]\d+)?\s*\+", s))
    )
    m = re.search(r"(?:>=?|понад|більше|вище)?\s*(\d+(?:[.,]\d+)?)", s)
    if not m:
        return None, False
    try:
        return float(m.group(1).replace(",", ".")), is_above
    except ValueError:
        return None, False


def оцінити_торфяність_ґрунту(soil_zones: list[dict[str, Any]] | None) -> bool:
    """Повертає `True`, якщо будь-яка зона має ознаки торф'яного ґрунту (`OM >= 15%`, `>21.6` або «торф» у текстурі/примітці)."""
    for z in (soil_zones or ()):
        if not isinstance(z, dict):
            continue
        for key in ("OM", "om", "om_pct", "гумус"):
            if z.get(key) is None:
                continue
            om_val, _above = _parse_om_value(z.get(key))
            if om_val is not None and om_val >= 15.0:
                return True
        txt = (
            f"{z.get('текстура') or ''} {z.get('тип_ґрунту') or ''} "
            f"{z.get('texture') or ''} {z.get('soil_type') or ''} "
            f"{z.get('примітка') or ''} {z.get('note') or ''}"
        ).lower()
        if "торф" in txt or "peat" in txt:
            return True
        # Межа органіки лише біля слова ОМ / гумус / organic matter — не біля будь-якого показника
        # (приписки «K > 21 мг/кг», «Zn > 20 ppm», «organic fertiliser» торфом не є).
        for m_om in _OM_ПРИПИСКА_RE.finditer(txt):
            try:
                if float((m_om.group("n") or m_om.group("n2")).replace(",", ".")) >= 15.0:
                    return True
            except ValueError:
                continue
        # Безіменна межа у відсотках («понад 21.6%») — лише на початку фрази, без назви іншого показника перед нею.
        for m_bare in _МЕЖА_БЕЗ_НАЗВИ_RE.finditer(txt):
            if re.search(r"[a-zа-яіїєґ]", txt[: m_bare.start()].split(";")[-1].split(".")[-1].strip().lower()):
                continue
            try:
                if float(m_bare.group("n").replace(",", ".")) >= 15.0:
                    return True
            except ValueError:
                continue
    return False


def _пошук_ресурсу_локально(res_map: dict[str, dict[str, Any]], prod_name: str, rec_id: str = "") -> dict[str, Any] | None:
    keys = [str(rec_id or "").strip().lower(), str(prod_name or "").strip().lower()]
    for k in keys:
        if k and k in res_map:
            return res_map[k]
    nm_l = str(prod_name or "").strip().lower()
    if not nm_l:
        return None
    # Збіг лише за ЦІЛИМИ словами (приймання 18.12): підрядок «діамофос» ⊂ «діамофоска» давав чужу ціну.
    def _слова(t: str) -> list[str]:
        return t.replace("(", " ").replace(")", " ").split()

    nm_w = _слова(nm_l)
    for rk, rv in res_map.items():
        rk_w = _слова(rk)
        if len(rk) >= 4 and rk_w and nm_w and (rk_w[: len(nm_w)] == nm_w or nm_w[: len(rk_w)] == rk_w):
            return rv
    # Базова назва до дужок — лише точний збіг (напр. «карбамід (46%)» ↔ «карбамід»)
    base = nm_l.split("(")[0].strip()
    if len(base) >= 5:
        for rk, rv in res_map.items():
            if rk.split("(")[0].strip() == base:
                return rv
    return None


def _вибрати_мікро_продукт(catalog: list[dict[str, Any]], elem: str, res_map: dict[str, dict[str, Any]]) -> dict[str, Any] | None:
    pct_key = {"Zn": "zn_pct", "B": "b_pct", "Mn": "mn_pct", "Cu": "cu_pct"}[elem]
    prefs = {
        "Zn": ("реаком-хелат цинку", "сульфат цинку", "цинк"),
        "B": ("спектрум борон", "борне добриво", "борна кислота", "b + mo"),
        "Mn": ("спектрум mnpro", "mnpro", "марган"),
        "Cu": ("спектрум мідь", "хелат міді", "сульфат міді"),
    }[elem]

    cands = [p for p in catalog if float(p.get(pct_key) or 0.0) > 0.0]
    if not cands:
        return None

    def _rank(p: dict[str, Any]) -> tuple[int, int, float]:
        res = _пошук_ресурсу_локально(res_map, p["назва"], p["rec_id"])
        has_price = 1 if (res and res.get("price_uah_t") is not None) else 0
        nm_l = p["назва"].lower()
        pref_hit = 1 if any(pr in nm_l for pr in prefs) else 0
        return (has_price, pref_hit, float(p.get(pct_key) or 0.0))

    cands.sort(key=_rank, reverse=True)
    return cands[0]


def _побудувати_макро_пул(
    catalog: list[dict[str, Any]],
    res_map: dict[str, dict[str, Any]],
    *,
    role_fallback_fn: Any,
    needs: dict[str, float],
) -> tuple[list[dict[str, Any]], bool]:
    """Формує пул макродобрив із пріоритетом реальних позицій `farm_resource` (з ціною)."""
    macro_all = [
        p for p in catalog
        if not p.get("is_lime")
        and (
            float(p.get("n_pct") or 0.0) > 0.0
            or float(p.get("p2o5_pct") or 0.0) > 0.0
            or float(p.get("k2o_pct") or 0.0) > 0.0
            or float(p.get("s_pct") or 0.0) > 0.0
            or float(p.get("mgo_pct") or 0.0) > 0.0
        )
        and "хелат" not in p["назва"].lower()
        and "спектрум" not in p["назва"].lower()
        and "yaravita" not in p["назва"].lower()
        and "борне" not in p["назва"].lower()
        and "борна" not in p["назва"].lower()
    ]

    priced_pool: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for p in macro_all:
        res = _пошук_ресурсу_локально(res_map, p["назва"], p["rec_id"])
        if res and res.get("price_uah_t") is not None:
            pid = p["rec_id"]
            if pid not in seen_ids:
                seen_ids.add(pid)
                priced_pool.append(p)

    # Перевіряємо, які елементи потребують фолбеку з каталогу (якщо в `res_map` їх немає)
    all_unpriced = len(priced_pool) == 0
    pool = list(priced_pool)

    elem_role_checks = (
        ("N", "n_pct", ("n_liq", "n_solid")),
        ("P2O5", "p2o5_pct", ("p_map", "nps")),
        ("K2O", "k2o_pct", ("k",)),
        ("S", "s_pct", ("s_am", "nps")),
        ("MgO", "mgo_pct", ()),
    )
    for elem, pk, roles in elem_role_checks:
        if float(needs.get(elem) or 0.0) <= 0.1:
            continue
        covered = any(float(p.get(pk) or 0.0) >= (1.0 if elem != "MgO" else 2.0) for p in pool)
        if covered:
            continue
        added = False
        for r in roles:
            cand = role_fallback_fn(catalog, r) if callable(role_fallback_fn) else None
            if cand and cand["rec_id"] not in seen_ids:
                seen_ids.add(cand["rec_id"])
                pool.append(cand)
                added = True
        if not added:
            best_c = max(
                (p for p in macro_all if float(p.get(pk) or 0.0) >= (1.0 if elem != "MgO" else 2.0)),
                key=lambda x: float(x.get(pk) or 0.0),
                default=None,
            )
            if best_c and best_c["rec_id"] not in seen_ids:
                seen_ids.add(best_c["rec_id"])
                pool.append(best_c)

    return pool, all_unpriced


def оптимізувати_кошик_добрив_лп(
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
    mgo_goal: float | None = None,
    b_goal: float | None = None,
    mn_goal: float | None = None,
    cu_goal: float | None = None,
    вапно_т_га: float = 0.0,
    спосіб_внесення: str = "broadcast",
    розд_вапно: bool = True,
    стеля_n: float = 110.0,
    lime_rule_price_t: float | None = None,
    lime_app_rate_ha: float | None = None,
    pk_mult_override: float | None = None,
    enforce_salt_cap: bool = True,
    is_peat_soil: bool = False,
    crop_name: str = "",
    ph_h2o: float | None = None,
    role_fallback_fn: Any = None,
    greedy_baseline_cost_ha: float | None = None,
) -> dict[str, Any]:
    """Формує фізично оптимальний кошик добрив (`N, P2O5, K2O, S, MgO`) через `scipy.optimize.linprog` (HiGHS)
    із пріоритетом складських залишків, дотриманням `ЖВ-040` / `ЖВ-010` / `ЖВ-005` / `ЖВ-006` та правилом торфу (`Mn/Cu`)."""
    pk_mult = float(pk_mult_override) if pk_mult_override is not None else (
        1.0 if strategy_name == "Достатність" else (1.12 if strategy_name == "Підтримання" else 1.25)
    )
    p_need = round(float(p_goal) * pk_mult, 1) if isinstance(p_goal, (int, float)) and p_goal > 0 else 0.0
    k_need = round(float(k_goal) * pk_mult, 1) if isinstance(k_goal, (int, float)) and k_goal > 0 else 0.0
    s_need = round(float(s_goal), 1) if isinstance(s_goal, (int, float)) and s_goal > 0 else 0.0
    mgo_need = round(float(mgo_goal), 1) if isinstance(mgo_goal, (int, float)) and mgo_goal > 0 else 0.0
    n_need = round(min(float(стеля_n), max(0.0, float(n_goal))), 1) if isinstance(n_goal, (int, float)) and n_goal > 0 else 0.0
    zn_need = round(float(zn_goal), 2) if isinstance(zn_goal, (int, float)) and zn_goal > 0 else 0.0
    b_need = round(float(b_goal), 2) if isinstance(b_goal, (int, float)) and b_goal > 0 else 0.0
    mn_need = round(float(mn_goal), 2) if isinstance(mn_goal, (int, float)) and mn_goal > 0 else 0.0
    cu_need = round(float(cu_goal), 2) if isinstance(cu_goal, (int, float)) and cu_goal > 0 else 0.0

    # Правило торфу Власника (06.12 / 10.12): на торфі Mn і Cu НЕ обнуляти!
    if is_peat_soil:
        mn_need = max(mn_need, 0.5)
        cu_need = max(cu_need, 0.2)

    ops: list[dict[str, Any]] = []
    has_area = isinstance(area_ha, (int, float)) and float(area_ha) > 0.0
    furrow_cap = float(ЖПр.ТВЕРДІ_ПРАВИЛА["ЖВ-010"]["макс_сума_кг_га"])
    salt_in_row = 0.0
    salt_violation = False
    stock_used_total_t = 0.0

    def _op_rate(way: str) -> float | None:
        if way == "liming":
            for r in op_rates:
                if "вапн" in str(r.get("operation") or "").lower() and _fnum(r.get("rate_uah_ha")) is not None:
                    return float(r["rate_uah_ha"])
            return float(lime_app_rate_ha) if isinstance(lime_app_rate_ha, (int, float)) else None
        op_key = "розкид" if way == "broadcast" else "обприск"
        for r in op_rates:
            if op_key in str(r.get("operation") or "").lower() and _fnum(r.get("rate_uah_ha")) is not None:
                return float(r["rate_uah_ha"])
        return None

    def _append_op(
        prod: dict[str, Any] | None,
        phys_kg_ha: float,
        *,
        season_stage: str,
        way: str,
        shared_sowing: bool,
        in_furrow: bool = False,
        note: str = "",
    ) -> tuple[float, float, float, float]:
        nonlocal stock_used_total_t
        if prod is None or phys_kg_ha <= 0.1:
            return 0.0, 0.0, 0.0, 0.0
        n_kg = round(phys_kg_ha * float(prod.get("n_pct") or 0.0) / 100.0, 2)
        p_kg = round(phys_kg_ha * float(prod.get("p2o5_pct") or 0.0) / 100.0, 2)
        k_kg = round(phys_kg_ha * float(prod.get("k2o_pct") or 0.0) / 100.0, 2)
        s_kg = round(phys_kg_ha * float(prod.get("s_pct") or 0.0) / 100.0, 2)

        rate_op = 0.0 if shared_sowing else _op_rate(way)
        res_info = _пошук_ресурсу_локально(res_map, prod["назва"], prod["rec_id"])
        price_t: float | None = _fnum(res_info.get("price_uah_t")) if res_info else None
        price_src = str(res_info.get("src") or "") if (res_info and price_t is not None) else None
        if prod.get("is_lime") and price_t is None and isinstance(lime_rule_price_t, (int, float)):
            price_t = float(lime_rule_price_t)
            price_src = "правило Власника ВЛ-ВАПНО-ЦІНА"

        cost_ha = round((phys_kg_ha / 1000.0) * price_t, 2) if price_t is not None else None
        need_t = round((phys_kg_ha * float(area_ha)) / 1000.0, 3) if has_area else None
        stock_t = _fnum(res_info.get("stock_t")) if res_info else None
        contract_t = _fnum(res_info.get("contract_t")) if res_info else None
        avail_t = float(stock_t or 0.0) + float(contract_t or 0.0)
        if need_t is not None and avail_t > 0:
            stock_used_total_t += min(need_t, avail_t)
        buy_t = round(max(0.0, need_t - avail_t), 3) if need_t is not None else None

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

    # 1. Вапно (ЖВ-005 / ЖВ-006: окремий прохід, окупність не рахується)
    if вапно_т_га >= 0.5:
        lime_prod = role_fallback_fn(catalog, "lime") if callable(role_fallback_fn) else next((x for x in catalog if x.get("is_lime")), None)
        _append_op(
            lime_prod,
            float(вапно_т_га) * 1000.0,
            season_stage="осінь_меліорація" if розд_вапно else "весна_суміщено_КОНФЛІКТ",
            way="liming",
            shared_sowing=False,
            note="Окремий меліоративний прохід ЖВ-006" if розд_вапно else "ПОРУШЕННЯ ЖВ-006: суміщено з NP!",
        )

    # 2. Макроелементи через `scipy.optimize.linprog` (HiGHS)
    needs = {"N": n_need, "P2O5": p_need, "K2O": k_need, "S": s_need, "MgO": mgo_need}
    any_macro_need = any(v > 0.1 for v in needs.values())
    lp_engine = "scipy_highs_lp"
    lp_used_fallback = False

    if any_macro_need:
        pool, all_unpriced = _побудувати_макро_пул(catalog, res_map, role_fallback_fn=role_fallback_fn, needs=needs)
        if pool:
            m_prod = len(pool)
            # По 2 змінні на продукт: [x_stock_i, x_buy_i] у кг/га
            c_obj = np.zeros(2 * m_prod, dtype=float)
            bounds: list[tuple[float, float | None]] = []
            for i, p in enumerate(pool):
                res_i = _пошук_ресурсу_локально(res_map, p["назва"], p["rec_id"])
                price_t = _fnum(res_i.get("price_uah_t")) if res_i else None
                if all_unpriced:
                    unit_cost = 1.0  # Мінімізуємо фізичну масу, якщо цін взагалі немає
                elif price_t is not None:
                    unit_cost = float(price_t) / 1000.0
                else:
                    unit_cost = 1e6  # Сильний штраф, щоб LP не брав неціновані добрива без крайньої потреби

                stock_t = _fnum(res_i.get("stock_t")) if res_i else None
                contract_t = _fnum(res_i.get("contract_t")) if res_i else None
                avail_t = float(stock_t or 0.0) + float(contract_t or 0.0)
                stock_cap_kg_ha = (avail_t * 1000.0 / float(area_ha)) if (has_area and avail_t > 0) else 0.0

                # Склад/контракти мають пріоритет (×0.25 у цільовій функції, щоб спочатку витратити вже куплений залишок);
                # м'який пріоритет форми добрива за pH поля (Крок 5.1, без зміни стель N ЖВ-040 і K₂O 90);
                # у звіті й економіці — чесна повна `price_uah_t`!
                caco3_eq = _fnum(p.get("еквівалент_caco3_кг_100кг"))
                ph_mult = 1.0
                if isinstance(ph_h2o, (int, float)) and caco3_eq is not None:
                    if float(ph_h2o) < 5.8:
                        ph_mult = 1.0 + max(-0.08, min(0.15, -float(caco3_eq) / 800.0))
                    elif float(ph_h2o) > 7.3:
                        ph_mult = 1.0 + max(-0.08, min(0.15, float(caco3_eq) / 800.0))
                lp_unit_cost = unit_cost * ph_mult
                c_obj[2 * i] = lp_unit_cost * 0.25
                c_obj[2 * i + 1] = lp_unit_cost
                bounds.append((0.0, stock_cap_kg_ha))
                bounds.append((0.0, None))

            def _elem_vec(key: str) -> np.ndarray:
                arr = np.zeros(2 * m_prod, dtype=float)
                for i, p in enumerate(pool):
                    frac = float(p.get(key) or 0.0) / 100.0
                    arr[2 * i] = frac
                    arr[2 * i + 1] = frac
                return arr

            v_n = _elem_vec("n_pct")
            v_p = _elem_vec("p2o5_pct")
            v_k = _elem_vec("k2o_pct")
            v_s = _elem_vec("s_pct")
            v_mg = _elem_vec("mgo_pct")

            def _solve_lp(tight_overshoot: bool) -> Any:
                A_ub: list[np.ndarray] = []
                b_ub: list[float] = []

                # ЖОРСТКА стеля азоту ЖВ-040 (ніколи не послаблюється!)
                A_ub.append(v_n)
                b_ub.append(float(стеля_n) + 1e-6)

                for vec, target, soft_tol_mult, soft_tol_add in (
                    (v_n, n_need, 1.05, 5.0),
                    (v_p, p_need, 1.20, 8.0),
                    (v_k, k_need, 1.20, 8.0),
                    (v_s, s_need, 1.50, 15.0),
                    (v_mg, mgo_need, 1.50, 15.0),
                ):
                    if target > 0.1 and np.any(vec > 0):
                        A_ub.append(-vec)
                        b_ub.append(-float(target))
                        if tight_overshoot:
                            A_ub.append(vec)
                            b_ub.append(float(target) * soft_tol_mult + soft_tol_add)

                return linprog(
                    c=c_obj,
                    A_ub=np.vstack(A_ub),
                    b_ub=np.array(b_ub, dtype=float),
                    bounds=bounds,
                    method="highs",
                )

            sol = _solve_lp(tight_overshoot=True)
            if not sol.success:
                sol = _solve_lp(tight_overshoot=False)
                lp_used_fallback = True
            if not sol.success:
                # Аварійне розслаблення зі слаком, але ЖВ-040 `N <= стеля_n` залишається ЖОРСТКИМ!
                lp_engine = "scipy_highs_lp_relaxed"
                m_el = 5
                c_rel = np.concatenate([c_obj, np.full(m_el, 1e5, dtype=float)])
                A_rel = []
                b_rel = []
                A_rel.append(np.concatenate([v_n, np.zeros(m_el)]))
                b_rel.append(float(стеля_n) + 1e-6)
                for idx_e, (vec, target) in enumerate(((v_n, n_need), (v_p, p_need), (v_k, k_need), (v_s, s_need), (v_mg, mgo_need))):
                    if target > 0.1:
                        row = np.zeros(2 * m_prod + m_el, dtype=float)
                        row[:2 * m_prod] = -vec
                        row[2 * m_prod + idx_e] = -1.0
                        A_rel.append(row)
                        b_rel.append(-float(target))
                b_rel_bounds = bounds + [(0.0, None)] * m_el
                sol = linprog(c=c_rel, A_ub=np.vstack(A_rel), b_ub=np.array(b_rel, dtype=float), bounds=b_rel_bounds, method="highs")

            if sol.success and sol.x is not None:
                x_raw = sol.x[:2 * m_prod]
                for i, p in enumerate(pool):
                    phys_kg = float(x_raw[2 * i] + x_raw[2 * i + 1])
                    if phys_kg <= 0.5:
                        continue
                    has_p = float(p.get("p2o5_pct") or 0.0) >= 10.0 and not p.get("is_liquid")
                    has_k = float(p.get("k2o_pct") or 0.0) >= 40.0
                    use_starter = has_p and спосіб_внесення in ("sow_1fert", "sow_2fert")

                    if use_starter:
                        salt_per_kg = (float(p.get("n_pct") or 0.0) + float(p.get("k2o_pct") or 0.0)) / 100.0
                        rem_cap = max(0.0, furrow_cap - salt_in_row)
                        if enforce_salt_cap and salt_per_kg > 0 and phys_kg * salt_per_kg > rem_cap:
                            in_row_kg = rem_cap / salt_per_kg
                            if in_row_kg > 1.0:
                                dn1, _, dk1, _ = _append_op(
                                    p, in_row_kg,
                                    season_stage="посів_старт",
                                    way=спосіб_внесення,
                                    shared_sowing=True,
                                    in_furrow=True,
                                    note="LP-оптимум · обмежено ЖВ-010 (N+K₂O ≤ 25 кг/га)",
                                )
                                salt_in_row += dn1 + dk1
                            rest_kg = phys_kg - in_row_kg
                            if rest_kg > 1.0:
                                _append_op(p, rest_kg, season_stage="осінь_основне", way="broadcast", shared_sowing=False, note="LP-оптимум")
                        else:
                            dn1, _, dk1, _ = _append_op(
                                p, phys_kg,
                                season_stage="посів_старт",
                                way=спосіб_внесення,
                                shared_sowing=True,
                                in_furrow=True,
                                note="LP-оптимум",
                            )
                            salt_in_row += dn1 + dk1
                            if salt_in_row > furrow_cap + 1e-6:
                                salt_violation = True
                    elif has_k:
                        _append_op(p, phys_kg, season_stage="осінь_основне", way="broadcast", shared_sowing=False, note="LP-оптимум")
                    elif p.get("is_liquid") and float(p.get("n_pct") or 0.0) >= 20.0:
                        _append_op(p, phys_kg, season_stage="весна_підживлення", way="sidedress", shared_sowing=False, note="LP-оптимум")
                    else:
                        _append_op(p, phys_kg, season_stage="весна_передпосівне", way="broadcast", shared_sowing=False, note="LP-оптимум")

    # 3. Повні мікроелементи (`Zn`, `B`, `Mn`, `Cu`) + правило торфу (06.12 / 10.12)
    micro_summary: dict[str, Any] = {
        "MgO_кг_га": mgo_need if mgo_need > 0 else None,
        "Zn_кг_га": zn_need if zn_need > 0 else None,
        "B_кг_га": b_need if b_need > 0 else None,
        "Mn_кг_га": mn_need if mn_need > 0 else None,
        "Cu_кг_га": cu_need if cu_need > 0 else None,
        "торф_правило_Mn_Cu": bool(is_peat_soil),
        "внесено_листково": [],
    }
    crop_l = str(crop_name or "").lower()
    micro_targets = (
        ("Zn", zn_need, 0.3, 5.0),
        ("B", b_need, 0.15 if any(w in crop_l for w in _БОРОВИМАГАЮЧІ) else 0.25, 3.0),
        ("Mn", mn_need, 0.3 if not is_peat_soil else 0.1, 4.0),
        ("Cu", cu_need, 0.1 if not is_peat_soil else 0.05, 3.0),
    )
    for elem, need_val, thr, max_phys in micro_targets:
        if need_val >= thr:
            mp = _вибрати_мікро_продукт(catalog, elem, res_map)
            pct_k = {"Zn": "zn_pct", "B": "b_pct", "Mn": "mn_pct", "Cu": "cu_pct"}[elem]
            if mp and float(mp.get(pct_k) or 0.0) > 0:
                phys_m = min(max_phys, (need_val * 100.0) / float(mp[pct_k]))
                note_m = f"Торф: {elem} не обнуляється (06.12)" if (is_peat_soil and elem in ("Mn", "Cu")) else f"Листкова корекція {elem}"
                _append_op(mp, phys_m, season_stage="вегетація_листкове", way="foliar", shared_sowing=False, note=note_m)
                micro_summary["внесено_листково"].append({"елемент": elem, "продукт": mp["назва"], "норма_кг_га": round(phys_m, 2)})

    # 4. Підсумок вартості без вигадування цін
    mineral_ops = [o for o in ops if not any(w in o["продукт"].lower() for w in ("вапно", "дефекат", "доломіт"))]
    priced_all = all(o["вартість_добрива_грн_га"] is not None for o in ops) if ops else False
    any_mineral_priced = any(o["вартість_добрива_грн_га"] is not None for o in mineral_ops)
    partial_cost = round(sum(float(o["вартість_добрива_грн_га"]) for o in ops if o["вартість_добрива_грн_га"] is not None), 2)
    pass_cost = round(sum(float(o["вартість_проходу_грн_га"]) for o in ops if isinstance(o["вартість_проходу_грн_га"], (int, float))), 2)

    if not ops:
        total_cost: float | None = None
        price_status = "операції відсутні"
    elif mineral_ops and not any_mineral_priced:
        total_cost = None
        price_status = "ціна не вказана"
    elif priced_all:
        total_cost = round(partial_cost + pass_cost, 2)
        price_status = "повна"
    else:
        total_cost = None
        price_status = "часткова (бракує цін у farm_resource)"

    lp_saving: float | None = (
        round(float(greedy_baseline_cost_ha) - float(total_cost), 2)
        if (total_cost is not None and isinstance(greedy_baseline_cost_ha, (int, float)))
        else None
    )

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

    # Крок 5.1: баланс підкислення кошика (кг CaCO₃/га) та сольовий індекс Rader (1943) у борозну (без вигаданих чисел)
    _by_rec_id = {str(it.get("rec_id") or it.get("назва")): it for it in (catalog or []) if isinstance(it, dict)}
    _acid_sum = 0.0
    _acid_known = False
    _rader_sum = 0.0
    _rader_known = False
    for o in mineral_ops:
        _cat = _by_rec_id.get(str(o.get("rec_id") or o.get("продукт"))) or {}
        _norm_kg = _fnum(o.get("фіз_норма_кг_га")) or 0.0
        _eq = _fnum(_cat.get("еквівалент_caco3_кг_100кг"))
        if _eq is not None and _norm_kg > 0:
            _acid_sum += (_norm_kg / 100.0) * _eq
            _acid_known = True
        if o.get("в_борозну_рядок"):
            _si = _fnum(_cat.get("сольовий_індекс"))
            if _si is not None and _norm_kg > 0:
                _rader_sum += (_norm_kg / 100.0) * _si
                _rader_known = True
    acid_balance_caco3 = round(_acid_sum, 1) if _acid_known else None
    rader_in_row = round(_rader_sum, 1) if _rader_known else None
    if rader_in_row is None:
        salt_risk_status = "немає_даних"
    elif rader_in_row < 20.0:
        salt_risk_status = "низький"
    elif rader_in_row <= 40.0:
        salt_risk_status = "помірний"
    else:
        salt_risk_status = "високий"
    if isinstance(ph_h2o, (int, float)):
        ph_form_prio = (
            "уникати_підкислення"
            if float(ph_h2o) < 5.8
            else ("допустиме_підкислення_лужний" if float(ph_h2o) > 7.3 else "нейтральний")
        )
    else:
        ph_form_prio = None

    return {
        "кошик_добрив": ops,
        "відомість_закупівлі": procurement,
        "сума_елементів_кг_га": total_elems,
        "сіль_в_рядку_кг_га": round(salt_in_row, 2),
        "сіль_індекс_rader_в_рядку": rader_in_row,
        "статус_сольового_ризику": salt_risk_status,
        "підкислення_кошика_caco3_кг_га": acid_balance_caco3,
        "ph_пріоритет_форми": ph_form_prio,
        "порушення_ЖВ010": salt_violation or (salt_in_row > furrow_cap + 1e-6),
        "вартість_живлення_грн_га": total_cost,
        "часткова_вартість_грн_га": partial_cost if (any_mineral_priced or partial_cost > 0) else None,
        "статус_ціни": price_status,
        "має_рідкі": any(o["форма"] == "рідке" for o in ops),
        "має_розкидання": any(o["спосіб_внесення"] in ("broadcast", "liming") for o in ops),
        "рушій_кошика": lp_engine,
        "lp_м_який_режим": lp_used_fallback,
        "економія_проти_жадібного_грн_га": lp_saving,
        "використано_зі_складу_т": round(stock_used_total_t, 3) if has_area else None,
        "мікроелементи_і_mg": micro_summary,
    }


def порахувати_зональні_норми_vra(
    *,
    soil_zones: list[dict[str, Any]] | None,
    tech_compat: dict[str, Any] | None,
    catalog: list[dict[str, Any]],
    res_map: dict[str, dict[str, Any]],
    op_rates: list[dict[str, Any]],
    спосіб_внесення: str,
    стеля_n: float,
    uniform_basket_cost_ha: float | None,
    lime_rule_price_t: float | None = None,
    lime_app_rate_ha: float | None = None,
    is_peat_soil: bool = False,
    crop_name: str = "",
    zone_needs_override: list[dict[str, Any]] | None = None,
    role_fallback_fn: Any = None,
) -> dict[str, Any]:
    """Зональний розрахунок VRA за правилом Власника `15.12` (лише за наявності карти зон + сумісної техніки)."""
    zones = [z for z in (soil_zones or ()) if isinstance(z, dict)]
    if len(zones) < 2:
        return {
            "vra_доступно": False,
            "причина": "немає_карти_зон_ґрунту",
            "кількість_зон": len(zones),
            "зони": [],
            "економія_vra_проти_рівномірного_грн_га": None,
        }

    vra_mach = (tech_compat or {}).get("vra_можливе")
    zone_rows: list[dict[str, Any]] = []
    areas: list[float] = []
    costs: list[float] = []
    all_priced = True
    any_zone_goal = False

    for idx, z in enumerate(zones):
        z_area = _fnum(z.get("площа_га") if z.get("площа_га") is not None else z.get("area_ha"))
        z_area_eff = float(z_area) if (z_area is not None and z_area > 0) else 1.0
        areas.append(z_area_eff)

        override = zone_needs_override[idx] if (zone_needs_override and idx < len(zone_needs_override) and isinstance(zone_needs_override[idx], dict)) else {}
        zn_goal = _fnum(override.get("Zn"))
        n_z = _fnum(override.get("N"))
        p_z = _fnum(override.get("P2O5"))
        k_z = _fnum(override.get("K2O"))
        s_z = _fnum(override.get("S"))
        has_goal = any(v is not None for v in (n_z, p_z, k_z, s_z, zn_goal))
        if has_goal:
            any_zone_goal = True

        if vra_mach is False or not has_goal:
            zone_rows.append({
                "зона": str(z.get("назва") or z.get("name") or f"Зона {idx + 1}"),
                "площа_га": z_area,
                "N_кг_га": n_z,
                "P2O5_кг_га": p_z,
                "K2O_кг_га": k_z,
                "вартість_грн_га": None,
            })
            all_priced = False
            continue

        z_basket = оптимізувати_кошик_добрив_лп(
            catalog=catalog,
            res_map=res_map,
            op_rates=op_rates,
            area_ha=z_area,
            strategy_name="Достатність",
            n_goal=n_z,
            p_goal=p_z,
            k_goal=k_z,
            s_goal=s_z,
            zn_goal=zn_goal,
            спосіб_внесення=спосіб_внесення,
            стеля_n=стеля_n,
            lime_rule_price_t=lime_rule_price_t,
            lime_app_rate_ha=lime_app_rate_ha,
            pk_mult_override=1.0,
            is_peat_soil=is_peat_soil,
            crop_name=crop_name,
            role_fallback_fn=role_fallback_fn,
        )
        z_cost = z_basket.get("вартість_живлення_грн_га")
        if z_cost is None:
            all_priced = False
        else:
            costs.append(float(z_cost) * z_area_eff)
        zone_rows.append({
            "зона": str(z.get("назва") or z.get("name") or f"Зона {idx + 1}"),
            "площа_га": z_area,
            "N_кг_га": z_basket["сума_елементів_кг_га"]["N"],
            "P2O5_кг_га": z_basket["сума_елементів_кг_га"]["P2O5"],
            "K2O_кг_га": z_basket["сума_елементів_кг_га"]["K2O"],
            "вартість_грн_га": z_cost,
        })

    if vra_mach is False:
        return {
            "vra_доступно": False,
            "статус": "не_доступно",
            "причина": "техніка_не_підтримує_vra",
            "кількість_зон": len(zones),
            "зони": zone_rows,
            "середньозважена_вартість_грн_га": None,
            "економія_vra_проти_рівномірного_грн_га": None,
        }

    any_positive_rate = any(
        isinstance(r.get(k), (int, float)) and float(r[k]) > 0
        for r in zone_rows
        for k in ("N_кг_га", "P2O5_кг_га", "K2O_кг_га")
    )
    if not any_zone_goal or not any_positive_rate:
        return {
            "vra_доступно": False,
            "статус": "не_пораховано",
            "причина": "немає_зональних_потреб" if not any_zone_goal else "нульові_зональні_норми",
            "кількість_зон": len(zones),
            "зони": zone_rows,
            "середньозважена_вартість_грн_га": None,
            "економія_vra_проти_рівномірного_грн_га": None,
        }

    total_w = sum(areas)
    weighted_cost = round(sum(costs) / total_w, 2) if (all_priced and total_w > 0 and len(costs) == len(zones)) else None
    saving = (
        round(float(uniform_basket_cost_ha) - float(weighted_cost), 2)
        if (weighted_cost is not None and uniform_basket_cost_ha is not None)
        else None
    )
    # W6-A/B: прозора діагностика зон, що вперлися у стелю N (ЖВ-040) або стелю K₂O книги SWAT (crops._CAPK)
    k_cap_val = 90.0
    crop_low = str(crop_name or "").strip().lower()
    if any(tok in crop_low for tok in ("буряк", "beet", "картопл", "potato", "моркв", "carrot", "цибул", "onion")):
        k_cap_val = 150.0
    n_cap_val = round(float(стеля_n), 1)
    n_at_cap = [
        str(r["зона"])
        for r in zone_rows
        if isinstance(r.get("N_кг_га"), (int, float)) and abs(float(r["N_кг_га"]) - n_cap_val) <= 0.5
    ]
    k_at_90 = [
        str(r["зона"])
        for r in zone_rows
        if isinstance(r.get("K2O_кг_га"), (int, float)) and float(r["K2O_кг_га"]) >= (k_cap_val - 0.5)
    ]
    cap_notes: list[str] = []
    if n_at_cap:
        cap_notes.append(f"N зупинено на стелі правила ЖВ-040 ({n_cap_val:g} кг/га): {', '.join(n_at_cap)}")
    if k_at_90:
        cap_notes.append(
            f"K₂O на стелі книги SWAT ({k_cap_val:g} кг/га, живлення_книги.json → crops._CAPK): {', '.join(k_at_90)}"
        )
    cap_diag = {
        "N_стеля_кг_га": n_cap_val,
        "K2O_стеля_книги_кг_га": k_cap_val,
        "K2O_стеля_джерело": "живлення_книги.json → crops._CAPK",
        "зони_на_стелі_N": n_at_cap,
        "зони_K2O_від_90": k_at_90,
        "примітка": "; ".join(cap_notes) if cap_notes else None,
    }
    return {
        "vra_доступно": True if vra_mach is True else False,
        "статус": "готово_до_карти_завдання" if vra_mach is True else "потенційно_перевірити_техніку",
        "причина": None if vra_mach is True else "техніка_не_підтверджена_для_vra",
        "кількість_зон": len(zones),
        "зони": zone_rows,
        "середньозважена_вартість_грн_га": weighted_cost,
        "економія_vra_проти_рівномірного_грн_га": saving,
        "обмеження_стелі": cap_diag,
    }


def оцінити_азотфіксацію_бобових(
    crop_name: str | None,
    *,
    ph_h2o: float | None,
    yield_t_ha: float | None,
    soil_n_min_kg_ha: float | None = None,
    inoculated: bool | None = None,
) -> dict[str, Any]:
    """Оцінка симбіотичної азотфіксації для бобових (`Соя`, `Горох`) із урахуванням pH, інокуляції та Nmin."""
    c_key = _нормалізувати_культуру(crop_name)
    spec = _БОБОВІ_КУЛЬТУРИ.get(c_key)
    if spec is None:
        return {
            "бобова_культура": False,
            "культура": crop_name,
            "біофіксація_N_кг_га": 0.0,
            "стартовий_N_рекомендовано_кг_га": 0.0,
            "кредит_N_наступній_культурі_кг_га": 0.0,
            "попередження": [],
        }

    is_approx = yield_t_ha is None
    y_eff = float(yield_t_ha) if (isinstance(yield_t_ha, (int, float)) and yield_t_ha > 0) else float(spec["тип_урожай"])
    total_n_uptake = y_eff * float(spec["винос_n_кг_т"])

    warnings: list[str] = []
    ph_mult = 1.0
    if isinstance(ph_h2o, (int, float)):
        if float(ph_h2o) < 5.2:
            ph_mult = 0.55
            warnings.append(f"Критично кислий pH ({float(ph_h2o):.1f}): робота бульбочкових бактерій пригнічена на ~45%")
        elif float(ph_h2o) < 5.5:
            ph_mult = 0.75
            warnings.append(f"Слабокислий pH ({float(ph_h2o):.1f}): зниження біофіксації N (~25%), доцільне вапнування")

    inoc_mult = 1.0
    if inoculated is False:
        inoc_mult = 0.65
        warnings.append("Посів без інокуляції: ризик втрати ~35% симбіотичного азоту")

    n_min_mult = 1.0
    if isinstance(soil_n_min_kg_ha, (int, float)) and float(soil_n_min_kg_ha) > 60.0:
        excess = min(0.50, (float(soil_n_min_kg_ha) - 60.0) / 140.0)
        n_min_mult = 1.0 - excess
        warnings.append(f"Високий мінеральний N ґрунту ({float(soil_n_min_kg_ha):.0f} кг/га) частково пригнічує бульбочки")

    fix_n = round(total_n_uptake * float(spec["фіксація_частка"]) * ph_mult * inoc_mult * n_min_mult, 1)
    starter_n = round(min(float(spec["стартовий_n_макс"]), max(0.0, 20.0 * (1.0 - ph_mult * inoc_mult * 0.6))), 1)
    if isinstance(soil_n_min_kg_ha, (int, float)) and float(soil_n_min_kg_ha) >= 60.0:
        starter_n = 0.0

    health_factor = ph_mult * inoc_mult
    credit_next = round(
        float(spec["мін_кредит"]) + (float(spec["макс_кредит"]) - float(spec["мін_кредит"])) * max(0.0, min(1.0, (health_factor - 0.35) / 0.65)),
        1,
    )

    return {
        "бобова_культура": True,
        "культура": crop_name,
        "орієнтовно_без_урожаю": is_approx,
        "біофіксація_N_кг_га": fix_n,
        "стартовий_N_рекомендовано_кг_га": starter_n,
        "кредит_N_наступній_культурі_кг_га": credit_next,
        "попередження": warnings,
        "джерело": "Salvagiotti et al. / OMAFRA Pub 611 (відносна модель)",
    }


def оцінити_відгук_npk_mitscherlich(
    *,
    crop_name: str | None,
    weather_scenario: str,
    base_yield_t_ha: float | None,
    base_n_kg_ha: float | None,
    scenario_n_kg_ha: float | None,
    om_pct: float | None = None,
    soil_n_no3_kg_ha: float | None = None,
    n_no3_source: str | None = None,
    price_uah_t: float | None = None,
    base_cost_uah_ha: float | None = None,
    scenario_cost_uah_ha: float | None = None,
) -> dict[str, Any]:
    """Відносний відгук урожаю до `мірила` за кривою Mitscherlich-Baule (Варіант А Власника 18.12).

    Без `N-NO3`: повертає орієнтовну вилку (`мін / база / макс`), НЕ розкриваючи точкову `Різницю`!
    З виміряним `N-NO3`: звужує вилку і дозволяє розкрити точкову `Різницю` з міткою «орієнтовно».
    """
    c_key = _нормалізувати_культуру(crop_name)
    is_legume = c_key in _БОБОВІ_КУЛЬТУРИ
    has_n_no3 = isinstance(soil_n_no3_kg_ha, (int, float)) and float(soil_n_no3_kg_ha) >= 0.0

    if base_yield_t_ha is None or base_yield_t_ha <= 0 or base_n_kg_ha is None or scenario_n_kg_ha is None:
        return {
            "модель": "mitscherlich_baule_relative",
            "статус": "недостатньо_даних",
            "наявний_n_no3": has_n_no3,
            "розблокувати_точкову_різницю": False,
            "позначка": "немає базового мірила або дози N для кривої відгуку",
            "вилка_недобору_врожаю_відс": None,
            "вилка_урожаю_т_га": None,
            "вилка_різниці_грн_га": None,
            "вилка_дельти_різниці_грн_га": None,
        }

    c_n = float(_C_N_ЗА_ПОГОДОЮ.get(str(weather_scenario or "нормальний"), 0.017))
    if is_legume:
        # У бобових власна фіксація зменшує чутливість до мінерального азоту
        c_n *= 1.8

    # Мінералізація ОР (орієнтовний фон ґрунту)
    om_val = float(om_pct) if (isinstance(om_pct, (int, float)) and om_pct > 0) else 3.0
    n_min_om = om_val * 14.0  # ~42 кг N/га для типового гумусу 3%

    if has_n_no3:
        n_bg_center = float(soil_n_no3_kg_ha) + n_min_om * 0.65
        n_bg_low = max(10.0, n_bg_center * 0.88)
        n_bg_high = n_bg_center * 1.12
        status = "уточнено_з_N_NO3"
        label = f"орієнтовно за кривою відгуку Mitscherlich-Baule (з урахуванням N-NO3 = {float(soil_n_no3_kg_ha):.1f} кг/га)"
    else:
        # Без аналізу N-NO3 мінеральний фон ґрунту невідомий -> ширша чесна вилка!
        n_bg_low = max(15.0, n_min_om * 0.55)
        n_bg_center = max(35.0, n_min_om * 1.15)
        n_bg_high = max(75.0, n_min_om * 1.95)
        status = "орієнтовна_вилка_без_N_NO3"
        label = "орієнтовно за кривою відгуку, без N-NO3"

    def _rel_ratio(n_bg: float) -> float:
        r_base = 1.0 - math.exp(-c_n * max(1.0, n_bg + float(base_n_kg_ha)))
        r_scen = 1.0 - math.exp(-c_n * max(1.0, n_bg + float(scenario_n_kg_ha)))
        return max(0.35, min(1.30, r_scen / max(1e-6, r_base)))

    # Низький фон ґрунту = найбільше просідання при зрізі N (макс ризик); високий фон = найменше просідання
    ratio_worst = _rel_ratio(n_bg_low)
    ratio_base = _rel_ratio(n_bg_center)
    ratio_best = _rel_ratio(n_bg_high)
    r_min, r_max = min(ratio_worst, ratio_best), max(ratio_worst, ratio_best)

    y_min = round(float(base_yield_t_ha) * r_min, 2)
    y_base = round(float(base_yield_t_ha) * ratio_base, 2)
    y_max = round(float(base_yield_t_ha) * r_max, 2)

    drop_band_pct = {
        "мін": round((r_min - 1.0) * 100.0, 1),
        "база": round((ratio_base - 1.0) * 100.0, 1),
        "макс": round((r_max - 1.0) * 100.0, 1),
    }

    diff_band = None
    delta_diff_band = None
    base_diff = None
    delta_base_diff = None
    if price_uah_t is not None and scenario_cost_uah_ha is not None:
        d_min = round(y_min * float(price_uah_t) - float(scenario_cost_uah_ha), 0)
        d_base = round(y_base * float(price_uah_t) - float(scenario_cost_uah_ha), 0)
        d_max = round(y_max * float(price_uah_t) - float(scenario_cost_uah_ha), 0)
        diff_band = {"мін": d_min, "база": d_base, "макс": d_max}
        base_diff = d_base
        if base_cost_uah_ha is not None:
            orig_diff = float(base_yield_t_ha) * float(price_uah_t) - float(base_cost_uah_ha)
            delta_diff_band = {
                "мін": round(d_min - orig_diff, 0),
                "база": round(d_base - orig_diff, 0),
                "макс": round(d_max - orig_diff, 0),
            }
            delta_base_diff = delta_diff_band["база"]

    return {
        "модель": "mitscherlich_baule_relative",
        "статус": status,
        "калібрування_статус": "не_калібровано_по_господарству",
        "джерело_теоретичної_форми": "Mitscherlich (1909) / Baule (1918)",
        "обмеження_бобових": "Для бобових власна азотфіксація змінює форму відгуку на мінеральний N." if is_legume else None,
        "позначка": label,
        "наявний_n_no3": has_n_no3,
        "n_no3_кг_га": soil_n_no3_kg_ha,
        "n_no3_джерело": n_no3_source,
        "розблокувати_точкову_різницю": has_n_no3,
        "вилка_зміни_урожаю_відс": drop_band_pct,
        "вилка_урожаю_т_га": {"мін": y_min, "база": y_base, "макс": y_max},
        "вилка_різниці_грн_га": diff_band,
        "вилка_дельти_різниці_грн_га": delta_diff_band,
        "урожай_база_т_га": y_base if has_n_no3 else None,
        "різниця_база_грн_га": base_diff if has_n_no3 else None,
        "дельта_різниці_база_грн_га": delta_base_diff if has_n_no3 else None,
    }
