# -*- coding: utf-8 -*-
"""Фаза 4 (16.12.2026): Розв'язувач етапу S7 «Бюджет і Закупівлі» у Контракті v5 (`БюджетРозвязувач`).

Реалізує канон Власника (`docs/product/теми/бюджет_трьох_типів_року.md`, `DEC-128..211`, `DEC-145`):
  • Три повні бюджети поруч: «Сухий рік · Нормальний рік · Вологий рік» (одна ціна продукції з ПДВ,
    різний урожай, Базова закупівля окремо, Можлива/резервна закупівля окремо ПОВНОЮ СУМОЮ — НІКОЛИ не
    множиться на ймовірність!).
  • Фінансовий підсумок — «Різниця (Виручка − Витрати)» (без назви «чистий прибуток», DEC-173 п. 2);
    «Очікувана різниця» — лише середньозважене трьох різниць.
  • Режим робіт і сушіння: за замовчуванням поза бюджетом матеріалів (`DEC-145 п. 3`), із перемикачем
    повного виробничого бюджету (`include_ops_in_budget=True`).
  • Поля без контуру — окремим списком (`DEC-129 п. 3`), у суми господарства не входять.
  • Касовий календар (Cash-Flow по місяцях із піком потреби в оборотних коштах), точка беззбитковості,
    стрес-тест ціни/врожаю, зведена відомість закупівель мінус залишки складу та неадитивний Міст втрат S1..S6.
"""
from __future__ import annotations

import copy
from typing import Any

from app.core import контракт_розвязувача as КР
from app.core.мозок import контекст_плану as КП
from app.core.мозок import пам_ять as ПМ
from app.core.мозок import правила_власника as ПВ
from app.core.мозок import радари_етапів as РЕ
from app.core.мозок import розвязувач_база as РБ

ВЕРСІЯ_МОДУЛЯ = "бюджет_варіанти/1.0-v5"

# Місяці касового циклу сезону планування (від осінньої підготовки N-1 до реалізації N)
МІСЯЦІ_КАСОВОГО_ЦИКЛУ: tuple[tuple[str, str], ...] = (
    ("10_prev", "Жовтень N−1"),
    ("11_prev", "Листопад N−1"),
    ("01", "Січень"),
    ("02", "Лютий"),
    ("03", "Березень"),
    ("04", "Квітень"),
    ("05", "Травень"),
    ("06", "Червень"),
    ("07", "Липень"),
    ("08", "Серпень"),
    ("09", "Вересень"),
    ("10", "Жовтень"),
    ("11", "Листопад"),
)


def _fnum(v: Any) -> float | None:
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return float(v)
    return None


def _місяць_збирання_з_дати(iso_date: str | None, crop_name: str) -> str:
    if iso_date and len(str(iso_date)) >= 7:
        mm = str(iso_date)[5:7]
        if mm in ("07", "08", "09", "10", "11"):
            return mm
    low = str(crop_name or "").lower()
    if "ріпак" in low or "горох" in low or "ячмін" in low:
        return "07"
    if "пшениц" in low:
        return "08"
    if "соняшн" in low or "соя" in low:
        return "09"
    return "10"


def _зібрати_статті_з_контексту(
    memory: ПМ.FieldMemoryView,
    cross_ctx: КП.ПланКонтекстПоля | None,
    kwargs: dict[str, Any],
) -> dict[str, Any]:
    """Витягує реальні суми та фізичні потреби з усіх 6 попередніх солверів S1..S6 (без вигадування цін!)."""
    out_s2 = (cross_ctx.stage_outputs.get("посів") if cross_ctx else None) or {}
    out_s3 = (cross_ctx.stage_outputs.get("живлення") if cross_ctx else None) or {}
    out_s4 = (cross_ctx.stage_outputs.get("захист") if cross_ctx else None) or {}
    out_s5 = (cross_ctx.stage_outputs.get("обробіток") if cross_ctx else None) or {}
    out_s6 = (cross_ctx.stage_outputs.get("збирання") if cross_ctx else None) or {}
    money_c = (cross_ctx.couplings.get("operations_resources_money").value if (cross_ctx and cross_ctx.couplings.get("operations_resources_money")) else None) or {}

    def _top_var(stage_out: dict[str, Any]) -> dict[str, Any]:
        vs = stage_out.get("варіанти") or []
        return vs[0] if vs and isinstance(vs[0], dict) else {}

    def _top_dec(stage_out: dict[str, Any]) -> dict[str, Any]:
        return _top_var(stage_out).get("рішення_етапу") or {}

    var_s3 = _top_var(out_s3)
    dec_s2 = _top_dec(out_s2)
    dec_s3 = _top_dec(out_s3)
    dec_s4 = _top_dec(out_s4)
    dec_s5 = _top_dec(out_s5)
    dec_s6 = _top_dec(out_s6)

    # Прямі матеріали (у грн/га) — дозволяємо також явну передачу через kwargs["статті_грн_га"] для незалежного тесту/порівняння
    ov = kwargs.get("статті_грн_га") if isinstance(kwargs.get("статті_грн_га"), dict) else {}

    seed_ha = _fnum(
        ov.get("насіння")
        if "насіння" in ov
        else (
            dec_s2.get("вартість_насіння_грн_га")
            if dec_s2.get("вартість_насіння_грн_га") is not None
            else (
                money_c.get("seed_cost_uah_ha")
                if money_c.get("seed_cost_uah_ha") is not None
                else money_c.get("sowing_cost_uah_ha")
            )
        )
    )

    # Розділяємо мінеральні добрива і меліорант (вапно) з реальних дій S3 без подвійного рахунку (W0 Г1)
    s3_actions = [a for a in (var_s3.get("дії") or []) if isinstance(a, dict)]
    s3_lime_costs: list[float] = []
    s3_mineral_costs: list[float] = []
    s3_mineral_unpriced = False
    for a3 in s3_actions:
        is_lime_a = (a3.get("спосіб_внесення") == "liming" or a3.get("етап_сезону") == "осінь_меліорація")
        c_a = _fnum(a3.get("вартість_добрива_грн_га"))
        if is_lime_a:
            if c_a is not None:
                s3_lime_costs.append(c_a)
        else:
            if c_a is not None:
                s3_mineral_costs.append(c_a)
            elif _fnum(a3.get("фіз_норма_кг_га")):
                s3_mineral_unpriced = True

    lime_ha_from_s3 = round(sum(s3_lime_costs), 2) if s3_lime_costs else None
    fert_ha_from_s3: float | None = None
    if s3_mineral_costs:
        fert_ha_from_s3 = round(sum(s3_mineral_costs), 2)
    elif not s3_mineral_unpriced and dec_s3.get("вартість_живлення_грн_га") is not None:
        raw_n3 = _fnum(dec_s3.get("вартість_живлення_грн_га"))
        if raw_n3 is not None:
            fert_ha_from_s3 = round(max(0.0, raw_n3 - (lime_ha_from_s3 or 0.0)), 2)
    elif dec_s3.get("вартість_добрив_грн_га") is not None:
        fert_ha_from_s3 = _fnum(dec_s3.get("вартість_добрив_грн_га"))
    elif money_c.get("fertilizer_cost_uah_ha") is not None:
        fert_ha_from_s3 = _fnum(money_c.get("fertilizer_cost_uah_ha"))
    elif money_c.get("nutrition_cost_uah_ha") is not None:
        raw_nm = _fnum(money_c.get("nutrition_cost_uah_ha"))
        if raw_nm is not None:
            fert_ha_from_s3 = round(max(0.0, raw_nm - (lime_ha_from_s3 or 0.0)), 2)

    fert_ha = _fnum(ov.get("добрива")) if "добрива" in ov else fert_ha_from_s3
    lime_ha = (
        _fnum(ov.get("вапно"))
        if "вапно" in ov
        else (
            lime_ha_from_s3
            if lime_ha_from_s3 is not None
            else (
                _fnum(dec_s3.get("вартість_вапна_грн_га"))
                if dec_s3.get("вартість_вапна_грн_га") is not None
                else _fnum(money_c.get("lime_cost_uah_ha"))
            )
        )
    )
    prot_base_ha = _fnum(ov.get("захист_база") if "захист_база" in ov else (dec_s4.get("базова_вартість_грн_га") if dec_s4.get("базова_вартість_грн_га") is not None else money_c.get("protection_base_cost_uah_ha")))
    prot_res_ha = _fnum(ov.get("захист_резерв") if "захист_резерв" in ov else (dec_s4.get("умовна_вартість_грн_га") if dec_s4.get("умовна_вартість_грн_га") is not None else money_c.get("protection_conditional_cost_uah_ha")))

    till_ops_ha = _fnum(ov.get("обробіток_роботи") if "обробіток_роботи" in ov else (dec_s5.get("базова_вартість_грн_га") if dec_s5.get("базова_вартість_грн_га") is not None else money_c.get("tillage_cost_uah_ha")))
    drying_ha = _fnum(ov.get("сушіння") if "сушіння" in ov else (dec_s6.get("вартість_сушіння_грн_га") if dec_s6.get("вартість_сушіння_грн_га") is not None else money_c.get("harvest_drying_cost_uah_ha")))
    # W0 P0-4: збирання без подвійного сушіння — беремо окремо комбайнування (+ очищення), а сушіння додається лише 1 раз у нормальний/вологий рік!
    if "збирання_роботи" in ov:
        harv_ops_ha = _fnum(ov.get("збирання_роботи"))
    elif _fnum(dec_s6.get("вартість_комбайнів_грн_га")) is not None:
        clean_ha = _fnum(dec_s6.get("вартість_очищення_грн_га")) or 0.0
        harv_ops_ha = round(float(dec_s6["вартість_комбайнів_грн_га"]) + clean_ha, 2)
    else:
        raw_h_dir = _fnum(dec_s6.get("прямі_витрати_грн_га") if dec_s6.get("прямі_витрати_грн_га") is not None else money_c.get("harvest_direct_cost_uah_ha"))
        if raw_h_dir is not None and drying_ha is not None and raw_h_dir >= drying_ha:
            harv_ops_ha = round(raw_h_dir - drying_ha, 2)
        else:
            harv_ops_ha = raw_h_dir

    # Загальні витрати господарства (оренда, адмін, страхування, фінансування, логістика) — ЛИШЕ якщо передано господарством!
    raw_oh = kwargs.get("загальні_витрати_грн_га")
    if isinstance(raw_oh, dict) and raw_oh:
        oh_items = {k: _fnum(v) for k, v in raw_oh.items() if _fnum(v) is not None and _fnum(v) > 0}
        overhead_ha: float | None = round(sum(oh_items.values()), 2) if oh_items else None
    elif _fnum(raw_oh) is not None:
        oh_items = {"разом": float(raw_oh)}
        overhead_ha = round(float(raw_oh), 2)
    elif isinstance(kwargs.get("farm_cost_items"), list) and kwargs["farm_cost_items"]:
        target_yr = kwargs.get("target_season")
        by_art: dict[str, tuple[int, int, float]] = {}
        for row in kwargs["farm_cost_items"]:
            if not isinstance(row, dict):
                continue
            art = str(row.get("article") or row.get("name") or "").strip()
            val = _fnum(row.get("uah_per_ha"))
            if not art or val is None or val <= 0:
                continue
            yr = int(row.get("year") or 0) if str(row.get("year") or "").isdigit() else 0
            exact = 1 if (target_yr is not None and yr == int(target_yr)) else 0
            prev = by_art.get(art)
            if prev is None or (exact, yr) > (prev[0], prev[1]):
                by_art[art] = (exact, yr, round(val, 2))
        oh_items = {k: v for k, (_, _, v) in by_art.items()}
        overhead_ha = round(sum(oh_items.values()), 2) if oh_items else None
    else:
        oh_items = {}
        overhead_ha = None

    # Міст втрат поля сумарно по S1..S6 (неадитивно з різницею, закон Ж6; суворо <= початковий розрив!)
    closed_by_stage: dict[str, float] = {}
    stage_labels = {
        "ротація": "1. Ротація",
        "посів": "2. Посів",
        "живлення": "3. Живлення й вапнування",
        "захист": "4. Захист",
        "обробіток": "5. Обробіток",
        "збирання": "6. Збирання",
    }
    for st_name, st_out in (
        ("ротація", (cross_ctx.stage_outputs.get("ротація") if cross_ctx else None) or {}),
        ("посів", out_s2),
        ("живлення", out_s3),
        ("захист", out_s4),
        ("обробіток", out_s5),
        ("збирання", out_s6),
    ):
        z_blk = st_out.get("закриття_втрат_поля")
        if not isinstance(z_blk, dict):
            vs = st_out.get("варіанти") or []
            if vs and isinstance(vs[0], dict):
                z_blk = vs[0].get("закриття_втрат_поля")
        if isinstance(z_blk, dict):
            zv = _fnum(z_blk.get("закрито_грн_га"))
            if zv is not None and zv > 0:
                closed_by_stage[st_name] = round(zv, 2)

    # Прямий аудит із `cross_ctx.loss_remaining_by_id` (гарантія: 0 подвійного рахунку, sum_closed <= initial_gap!)
    loss_map = (getattr(cross_ctx, "loss_remaining_by_id", None) if cross_ctx else None) or {}
    initial_gap_ha: float | None = None
    closed_from_map_by_stage: dict[str, dict[str, Any]] = {}
    confs_rank = {"висока": 3, "середня": 2, "низька": 1}
    confs_found: list[str] = []
    if loss_map:
        init_vals = [float(r["початково_грн_га"]) for r in loss_map.values() if isinstance(r, dict) and isinstance(r.get("початково_грн_га"), (int, float))]
        initial_gap_ha = round(sum(init_vals), 0) if init_vals else 0.0
        for lid, r in loss_map.items():
            if not isinstance(r, dict):
                continue
            own = r.get("закрито_етапом")
            c_val = float(r.get("закрито_грн_га") or 0.0)
            if own and c_val > 0:
                p_init = float(r.get("початково_грн_га") or c_val)
                share_r = min(1.0, c_val / p_init) if p_init > 0 else 1.0
                # Вилка оцінки закриття (пропорційно частці закриття; без вигадування!)
                raw_fork = r.get("вилка_грн_га")
                if isinstance(raw_fork, (list, tuple)) and len(raw_fork) == 2 and all(isinstance(x, (int, float)) for x in raw_fork):
                    f_lo = round(min(float(raw_fork[0]), c_val) * share_r if float(raw_fork[0]) <= p_init else c_val * 0.80, 0)
                    f_hi = round(min(float(raw_fork[1]), p_init) * share_r if float(raw_fork[1]) <= p_init else min(p_init, c_val * 1.15), 0)
                else:
                    f_lo, f_hi = round(c_val * 0.80, 0), round(min(p_init, c_val * 1.15), 0)
                conf_r = str(r.get("упевненість") or "середня")
                confs_found.append(conf_r)
                ent = closed_from_map_by_stage.setdefault(
                    str(own),
                    {"етап": str(own), "назва": stage_labels.get(str(own), str(own)), "знято_грн_га": 0.0, "вилка_мін": 0.0, "вилка_макс": 0.0, "упевненість": conf_r, "причини": []},
                )
                ent["знято_грн_га"] = round(ent["знято_грн_га"] + c_val, 0)
                ent["вилка_мін"] = round(ent["вилка_мін"] + f_lo, 0)
                ent["вилка_макс"] = round(ent["вилка_макс"] + f_hi, 0)
                if confs_rank.get(conf_r, 0) < confs_rank.get(ent["упевненість"], 3):
                    ent["упевненість"] = conf_r
                ent["причини"].append({
                    "loss_id": str(lid),
                    "назва": r.get("назва"),
                    "знято_грн_га": round(c_val, 0),
                    "пояснення": r.get("пояснення_закриття") or "",
                    "окупність_рахується": r.get("окупність_рахується", True),
                })
        # Синхронізуємо `closed_by_stage` із єдиним джерелом `loss_remaining_by_id`
        closed_by_stage = {k: v["знято_грн_га"] for k, v in closed_from_map_by_stage.items() if v["знято_грн_га"] > 0}

    # Фізичні позиції для відомості закупівель (зібрані з S2..S6; W0 P0-6: узгоджені ключі S2 `сорт_гібрид` і `потреба_по`)
    proc_items: list[dict[str, Any]] = []
    area_ha = float(memory.area_ha or 0.0)
    s2_name = str(
        dec_s2.get("сорт_гібрид")
        or dec_s2.get("сорт_кандидат_бд")
        or dec_s2.get("гібрид")
        or dec_s2.get("сорт")
        or ""
    ).strip()
    if s2_name or seed_ha is not None or dec_s2.get("причина_не_пораховано"):
        seed_price_u = str(dec_s2.get("одиниця_ціни_насіння") or "").strip().lower()
        is_seed_weight = (
            seed_price_u in ("т", "t", "тонна", "тонн", "кг", "kg")
            or _fnum(dec_s2.get("норма_т_га")) is not None
            or _fnum(dec_s2.get("ціна_т_грн")) is not None
        )
        if is_seed_weight:
            norm_t_ha = _fnum(dec_s2.get("норма_т_га"))
            s2_qty_t = _fnum(dec_s2.get("потреба_т"))
            if s2_qty_t is None and area_ha > 0 and norm_t_ha is not None:
                s2_qty_t = round(area_ha * float(norm_t_ha), 3)
            s2_unit_price_t = _fnum(dec_s2.get("ціна_т_грн")) or (
                round((seed_ha * area_ha) / s2_qty_t, 2) if (seed_ha is not None and s2_qty_t and s2_qty_t > 0 and area_ha > 0) else None
            )
            proc_items.append({
                "категорія": "насіння",
                "закупівля": "база",
                "назва": s2_name or f"Насіння ({dec_s2.get('культура') or 'культура плану'})",
                "одиниця": "т",
                "кількість": s2_qty_t if (area_ha > 0) else None,
                "ціна_грн": s2_unit_price_t,
                "вартість_грн_га": seed_ha,
                "місяць_оплати": "02",
                "причина_не_пораховано": dec_s2.get("причина_не_пораховано"),
            })
        else:
            s2_qty = (
                _fnum(dec_s2.get("потреба_по"))
                or _fnum(dec_s2.get("посівних_одиниць_усього"))
                or (round(area_ha * float(_fnum(dec_s2.get("норма_по_га"))), 1) if (area_ha > 0 and _fnum(dec_s2.get("норма_по_га"))) else None)
            )
            s2_unit_price = _fnum(dec_s2.get("ціна_по_грн")) or (
                round((seed_ha * area_ha) / s2_qty, 2) if (seed_ha is not None and s2_qty and s2_qty > 0 and area_ha > 0) else None
            )
            proc_items.append({
                "категорія": "насіння",
                "закупівля": "база",
                "назва": s2_name or f"Насіння ({dec_s2.get('культура') or 'культура плану'})",
                "одиниця": "п.о.",
                "кількість": s2_qty if (area_ha > 0) else None,
                "ціна_грн": s2_unit_price,
                "вартість_грн_га": seed_ha,
                "місяць_оплати": "02",
                "причина_не_пораховано": dec_s2.get("причина_не_пораховано"),
            })
    if s3_actions:
        for a3 in s3_actions:
            nm3 = str(a3.get("продукт") or "").strip()
            qty_t = _fnum(a3.get("потреба_т"))
            if qty_t is None and _fnum(a3.get("фіз_норма_кг_га")) and area_ha > 0:
                qty_t = round((float(a3["фіз_норма_кг_га"]) / 1000.0) * area_ha, 2)
            if not nm3 or not qty_t:
                continue
            is_lime_a = (a3.get("спосіб_внесення") == "liming" or a3.get("етап_сезону") == "осінь_меліорація")
            proc_items.append({
                "категорія": "меліоранти" if is_lime_a else "добрива",
                "закупівля": "база",
                "назва": nm3,
                "одиниця": "т",
                "кількість": round(qty_t, 2),
                "ціна_грн": _fnum(a3.get("ціна_грн_т")),
                "вартість_грн_га": _fnum(a3.get("вартість_добрива_грн_га")),
                "місяць_оплати": "10_prev" if (is_lime_a or "осінь" in str(a3.get("етап_сезону") or "")) else "03",
            })
    elif dec_s3.get("вапно_перший_прохід_т_га") or dec_s3.get("вапно_т_га"):
        lt = float(_fnum(dec_s3.get("вапно_перший_прохід_т_га")) or _fnum(dec_s3.get("вапно_т_га")) or 0.0)
        if lt > 0:
            proc_items.append({
                "категорія": "меліоранти",
                "закупівля": "база",
                "назва": "Меліорант (вапно / дефекат)",
                "одиниця": "т",
                "кількість": round(lt * area_ha, 1) if area_ha else None,
                "ціна_грн": round(lime_ha / lt, 2) if (lime_ha is not None and lt > 0) else None,
                "вартість_грн_га": lime_ha,
                "місяць_оплати": "10_prev",
            })
    for z in (dec_s4.get("заходи_5") or []):
        if not isinstance(z, dict):
            continue
        pr = z.get("обраний_препарат") or {}
        nm = pr.get("назва")
        norm = _fnum(z.get("норма"))
        if nm and norm and area_ha > 0:
            proc_items.append({
                "категорія": "ззр",
                "закупівля": "резерв" if z.get("режим") == "резерв" else "база",
                "назва": str(nm),
                "одиниця": str(z.get("одиниця") or "л").replace("/га", ""),
                "кількість": round(norm * area_ha, 1),
                "ціна_грн": _fnum(pr.get("ціна_господарства")),
                "вартість_грн_га": _fnum(z.get("вартість_препарату_грн_га") if z.get("вартість_препарату_грн_га") is not None else z.get("вартість_грн_га")),
                "місяць_оплати": "03" if z.get("режим") != "резерв" else "05",
            })

    # Віднімаємо залишки складу господарства (`farm_resources`) і рахуємо реальну економію складу
    stock_by_name: dict[str, float] = {}
    for fr in (kwargs.get("farm_resources") or []):
        if not isinstance(fr, dict):
            continue
        nm_l = str(fr.get("name") or "").strip().lower()
        st_q = _fnum(fr.get("stock_t") if fr.get("stock_t") is not None else fr.get("stock_qty"))
        if nm_l and st_q is not None and st_q > 0:
            stock_by_name[nm_l] = stock_by_name.get(nm_l, 0.0) + st_q

    stock_savings_uah = 0.0
    for item in proc_items:
        sk = stock_by_name.get(item["назва"].strip().lower(), 0.0)
        item["залишок_на_складі"] = round(sk, 2)
        if item["кількість"] is not None:
            used_sk = min(float(item["кількість"]), sk)
            item["докупити"] = round(max(0.0, float(item["кількість"]) - sk), 2)
            if used_sk > 0 and item.get("ціна_грн") is not None:
                stock_savings_uah += used_sk * float(item["ціна_грн"])
            if item.get("ціна_грн") is not None:
                item["сума_докупівлі_грн"] = round(item["докупити"] * float(item["ціна_грн"]), 0)
        else:
            item["докупити"] = None

    return {
        "насіння_грн_га": seed_ha,
        "добрива_грн_га": fert_ha,
        "вапно_грн_га": lime_ha,
        "захист_база_грн_га": prot_base_ha,
        "захист_резерв_грн_га": prot_res_ha,
        "обробіток_роботи_грн_га": till_ops_ha,
        "збирання_роботи_грн_га": harv_ops_ha,
        "сушіння_грн_га": drying_ha,
        "загальні_грн_га": overhead_ha,
        "загальні_деталі": oh_items,
        "закрито_втрат_за_етапами": closed_by_stage,
        "закрито_деталі_за_етапами": closed_from_map_by_stage,
        "початкові_втрати_поля_грн_га": initial_gap_ha,
        "упевненості_втрат": confs_found,
        "економія_складу_грн": round(stock_savings_uah, 0),
        "відомість_закупівель": proc_items,
        "причина_не_пораховано_насіння": dec_s2.get("причина_не_пораховано") or money_c.get("sowing_uncomputed_reason"),
        "дефіцитів_технології": sum(
            len((st_out.get("ворота") or {}).get("причини") or [])
            for st_out in (out_s2, out_s3, out_s4, out_s5, out_s6)
        ),
    }


def _побудувати_касовий_календар(
    *,
    area_ha: float,
    base_ha: float,
    reserve_ha: float,
    ops_ha: float,
    overhead_ha: float,
    rev_ha: float | None,
    harvest_month: str,
) -> dict[str, Any]:
    """Будує помісячний касовий календар (відтік коштів vs прихід виручки) та визначає пік касового розриву."""
    # Типовий розподіл оплат по місяцях сезону (у межах реальних 100% затверджених сум без вигадування нових витрат)
    outflow_weights: dict[str, tuple[float, float, float, float]] = {
        # місяць: (частка_бази, частка_резерву, частка_робіт, частка_загальних)
        "10_prev": (0.15, 0.0, 0.25, 0.0),
        "11_prev": (0.10, 0.0, 0.15, 0.0),
        "02": (0.30, 0.0, 0.0, 0.10),
        "03": (0.30, 0.15, 0.10, 0.15),
        "04": (0.15, 0.25, 0.15, 0.15),
        "05": (0.0, 0.40, 0.05, 0.10),
        "06": (0.0, 0.20, 0.0, 0.10),
        "07": (0.0, 0.0, 0.05, 0.10),
        "08": (0.0, 0.0, 0.05, 0.10),
        "09": (0.0, 0.0, 0.10, 0.10),
        "10": (0.0, 0.0, 0.10, 0.10),
    }
    rows: list[dict[str, Any]] = []
    cum = 0.0
    min_cum = 0.0
    peak_month = "04"

    for m_code, m_lbl in МІСЯЦІ_КАСОВОГО_ЦИКЛУ:
        wb, wr, wo, woh = outflow_weights.get(m_code, (0.0, 0.0, 0.0, 0.0))
        out_m = round((base_ha * wb + reserve_ha * wr + ops_ha * wo + overhead_ha * woh) * area_ha, 0)
        in_m = round((rev_ha or 0.0) * area_ha, 0) if (m_code == harvest_month and rev_ha is not None) else 0.0
        cum = round(cum + in_m - out_m, 0)
        if cum < min_cum:
            min_cum = cum
            peak_month = m_lbl
        rows.append({
            "код": m_code,
            "місяць": m_lbl,
            "відтік_грн": out_m,
            "надходження_грн": in_m,
            "накопичений_залишок_грн": cum,
        })

    return {
        "місяці": rows,
        "пік_касового_розриву_грн": round(abs(min_cum), 0),
        "пік_касового_розриву_грн_га": round(abs(min_cum) / area_ha, 0) if area_ha > 0 else 0.0,
        "місяць_піку": peak_month,
    }


class БюджетРозвязувач(РБ.БазовийРозвязувач):
    назва_профілю = "бюджет_варіанти"
    етап_ід: КП.StageId = "бюджет"
    версія_правил = ВЕРСІЯ_МОДУЛЯ
    читаю_з = КП.КАНОНІЧНІ_СТИКИ_8
    публікую_в_контекст = ("operations_resources_money",)

    def побудувати_контекст(
        self,
        memory: ПМ.FieldMemoryView,
        *,
        cross_ctx: КП.ПланКонтекстПоля | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        рік_плану = int(kwargs.get("target_season") or (cross_ctx.season if cross_ctx else int(memory.season) + 1))
        реєстр_правил = (
            kwargs.get("реєстр_правил")
            if isinstance(kwargs.get("реєстр_правил"), ПВ.РеєстрПравилВласника)
            else ПВ.РеєстрПравилВласника.завантажити_типові()
        )
        правила_бюд = реєстр_правил.правила_бюджету()

        crop_coup = (cross_ctx.couplings.get("crop_plan").value if (cross_ctx and cross_ctx.couplings.get("crop_plan")) else None) or {}
        harv_coup = (cross_ctx.couplings.get("harvest_and_release_window").value if (cross_ctx and cross_ctx.couplings.get("harvest_and_release_window")) else None) or {}
        культура = str(kwargs.get("культура") or crop_coup.get("crop_t") or "Кукурудза")

        # Чи є контур у поля (DEC-129 п. 3: поля без контуру — окремим списком, не в суму господарства!)
        has_contour = bool(kwargs.get("має_контур", float(memory.area_ha or 0.0) > 0.0))

        # Ціна продукції (одна на всі 3 типи року, з ПДВ — DEC-186; пріоритет farm_resource kind='product' і memory.farm_prices)
        eff_farm_prices: dict[str, float] = {}
        for fr in (kwargs.get("farm_resources") or []):
            if not isinstance(fr, dict) or str(fr.get("kind") or "").strip().lower() != "product":
                continue
            nm_p = str(fr.get("name") or "").strip()
            p_v = _fnum(fr.get("price_uah") if fr.get("price_uah") is not None else fr.get("price"))
            if nm_p and p_v is not None and p_v > 0:
                norm_p = ПМ.нормалізувати_культуру(nm_p) or nm_p
                if fr.get("organization_id") or norm_p not in eff_farm_prices:
                    eff_farm_prices[norm_p] = p_v
                if fr.get("organization_id") or nm_p not in eff_farm_prices:
                    eff_farm_prices[nm_p] = p_v
        for k_m, v_m in (memory.farm_prices or {}).items():
            v_f = _fnum(v_m)
            if v_f is not None and v_f > 0:
                eff_farm_prices[k_m] = v_f
        ціна_інфо = реєстр_правил.ціна_культури(культура, eff_farm_prices)
        price_t = _fnum(
            ціна_інфо.get("ціна_грн_т")
            if isinstance(ціна_інфо, dict)
            else (ціна_інфо[0] if isinstance(ціна_інфо, (tuple, list)) and ціна_інфо else ціна_інфо)
        )
        b_patch: dict[str, Any] = {}
        if cross_ctx and isinstance(cross_ctx.applied_patches.get("бюджет"), dict):
            b_patch.update(cross_ctx.applied_patches["бюджет"])
        if isinstance(kwargs.get("constraint_patch"), dict):
            b_patch.update(kwargs["constraint_patch"])
        if price_t is not None and isinstance(b_patch.get("price_scale_factor"), (int, float)) and not isinstance(b_patch.get("price_scale_factor"), bool):
            p_sf = max(0.25, min(2.0, float(b_patch["price_scale_factor"])))
            price_t = round(price_t * p_sf, 2)

        # Урожайність по 3 типах року (сухий · нормальний · вологий)
        raw_y3 = kwargs.get("врожай_3_погод") if isinstance(kwargs.get("врожай_3_погод"), dict) else {}
        base_y = _fnum(kwargs.get("урожай_т_га") if kwargs.get("урожай_т_га") is not None else crop_coup.get("expected_yield_t_ha"))
        # Резерв 1: реальна історія врожайності поля (підтримує український ключ `урожай_т_га` і англ. `yield_t_ha`, пріоритет — та сама культура!)
        if base_y is None and memory.yield_history:
            k_low = культура.lower()
            same_crop_y: list[float] = []
            any_crop_y: list[float] = []
            for y in memory.yield_history.values():
                if not isinstance(y, dict):
                    continue
                yv = _fnum(y.get("урожай_т_га") if y.get("урожай_т_га") is not None else y.get("yield_t_ha"))
                if yv is None or yv <= 0:
                    continue
                any_crop_y.append(yv)
                yc = str(y.get("культура") or y.get("crop") or "").lower()
                if yc and (k_low in yc or yc in k_low):
                    same_crop_y.append(yv)
            chosen_y = same_crop_y or []
            if chosen_y:
                chosen_y.sort()
                base_y = chosen_y[len(chosen_y) // 2]
        # Резерв 2: з очікуваної виручки ротації `expected_revenue_uah_ha / price_t` (якщо культури ще не було на цьому полі!)
        if base_y is None and price_t and price_t > 0:
            rot_rev = _fnum(crop_coup.get("expected_revenue_uah_ha"))
            if rot_rev is not None and rot_rev > 0:
                base_y = round(rot_rev / price_t, 2)
        # Резерв 3: загальна медіана врожайності поля (лише якщо культури зовсім не було й ротація без виручки)
        if base_y is None and memory.yield_history:
            any_y = sorted(
                float(_fnum(y.get("урожай_т_га") if y.get("урожай_т_га") is not None else y.get("yield_t_ha")))
                for y in memory.yield_history.values()
                if isinstance(y, dict) and _fnum(y.get("урожай_т_га") if y.get("урожай_т_га") is not None else y.get("yield_t_ha")) is not None
            )
            if any_y:
                base_y = any_y[len(any_y) // 2]

        yield_by_wx: dict[str, float | None] = {}
        for wx, mult in (("сухий", 0.84), ("нормальний", 1.00), ("вологий", 1.07)):
            if _fnum(raw_y3.get(wx)) is not None:
                yield_by_wx[wx] = round(float(raw_y3[wx]), 2)
            elif base_y is not None:
                yield_by_wx[wx] = round(base_y * mult, 2)
            else:
                yield_by_wx[wx] = None

        include_ops = bool(
            kwargs["include_ops_in_budget"]
            if "include_ops_in_budget" in kwargs
            else правила_бюд["включати_роботи_й_сушіння_типово"]
        )
        статті = _зібрати_статті_з_контексту(memory, cross_ctx, kwargs)
        harv_month = _місяць_збирання_з_дати(harv_coup.get("field_release_date"), культура)

        return {
            "memory": memory,
            "cross_ctx": cross_ctx,
            "реєстр_правил": реєстр_правил,
            "правила_бюд": правила_бюд,
            "рік_плану": рік_плану,
            "культура": культура,
            "має_контур": has_contour,
            "ціна_т_грн": price_t,
            "врожай_3_погод": yield_by_wx,
            "include_ops": include_ops,
            "статті": статті,
            "місяць_збирання": harv_month,
        }

    def визначити_потреби(self, ctx: dict[str, Any]) -> list[dict[str, Any]]:
        return [
            КР.потреба(
                ід="budget_3_weathers_cashflow_procurement",
                що=f"Сформувати три повні бюджети (Сухий · Нормальний · Вологий рік), касовий календар та відомість закупівель для «{ctx['культура']}»",
                стан=КР.ОБҐРУНТОВАНО if ctx["має_контур"] else КР.НЕ_ОЦІНЕНО,
                підстава="Канон Власника DEC-128..211: три погоди поруч, можлива закупівля повною сумою, поля без контуру окремо",
                джерела=["docs/product/теми/бюджет_трьох_типів_року.md", "правила_власника.json"],
            )
        ]

    def перевірити_ворота(self, ctx: dict[str, Any], потреби: list[dict[str, Any]]) -> dict[str, Any]:
        if not ctx["має_контур"] and ctx["правила_бюд"]["виключати_поля_без_контуру"]:
            return {"стан": КР.НЕ_ДОВЕДЕНО, "причини": ["DEC-129 п. 3: поле без контуру виводиться окремим списком і не входить у суми бюджету господарства."]}
        return {"стан": КР.ДОПУСТИМО, "причини": []}

    def оцінити_осі_та_варіанти(
        self,
        ctx: dict[str, Any],
        потреби: list[dict[str, Any]],
        ворота: dict[str, Any],
    ) -> list[dict[str, Any]]:
        п_бюд = ctx["правила_бюд"]
        ст = ctx["статті"]
        area_ha = float(ctx["memory"].area_ha or 0.0)
        price_t = ctx["ціна_т_грн"]
        probs = п_бюд["ймовірності_погод"]

        # Чесний перелік відсутніх цін (нічого не вигадуємо!)
        missing_prices: list[str] = []
        if price_t is None:
            missing_prices.append("ціна продукції")
        for lbl, val in (
            ("насіння", ст["насіння_грн_га"]),
            ("добрива", ст["добрива_грн_га"]),
            ("захист (база)", ст["захист_база_грн_га"]),
        ):
            if val is None:
                if lbl == "насіння" and ст.get("причина_не_пораховано_насіння") == "відсутня_M1000":
                    missing_prices.append("насіння (відсутня МТН)")
                else:
                    missing_prices.append(lbl)

        base_components = [v for v in (ст["насіння_грн_га"], ст["добрива_грн_га"], ст["вапно_грн_га"], ст["захист_база_грн_га"]) if v is not None]
        base_ha_norm = round(sum(base_components), 2) if base_components else 0.0
        reserve_ha_full = round(float(ст["захист_резерв_грн_га"]), 2) if ст["захист_резерв_грн_га"] is not None else 0.0
        ops_raw_list = [v for v in (ст["обробіток_роботи_грн_га"], ст["збирання_роботи_грн_га"]) if v is not None]
        ops_ha_val = round(sum(ops_raw_list), 2) if ops_raw_list else 0.0
        drying_ha_val = round(float(ст["сушіння_грн_га"]), 2) if ст["сушіння_грн_га"] is not None else 0.0
        oh_ha_val = round(float(ст["загальні_грн_га"]), 2) if ст["загальні_грн_га"] is not None else 0.0

        # Три повні бюджети поруч: Сухий · Нормальний · Вологий рік (витрати НІКОЛИ не множаться на ймовірність!)
        три_погоди: dict[str, dict[str, Any]] = {}
        diffs_for_expected: list[tuple[float, float]] = []
        has_all_direct_prices = len(missing_prices) == 0

        for wx in п_бюд["порядок_погод"]:
            y_t = ctx["врожай_3_погод"].get(wx)
            rev_ha = round(y_t * price_t, 2) if (y_t is not None and price_t is not None) else None
            # У сухий рік — мінімальні планові витрати (резерв фунгіцидів і сушіння не активуються); у нормальний/вологий — повною сумою!
            wx_base_ha = base_ha_norm
            wx_res_ha = 0.0 if wx == "сухий" else reserve_ha_full
            wx_ops_ha = (ops_ha_val + (drying_ha_val if wx != "сухий" else 0.0)) if ctx["include_ops"] else 0.0
            total_cost_ha = round(wx_base_ha + wx_res_ha + wx_ops_ha + oh_ha_val, 2)
            # W0 P0-7 («немає даних ≠ 0»): при відсутніх прямих цінах матеріалів Різниця чесно = None (не фіктивна виручка!)
            diff_ha = round(rev_ha - total_cost_ha, 2) if (rev_ha is not None and has_all_direct_prices) else None

            if diff_ha is not None and wx in probs:
                diffs_for_expected.append((diff_ha, float(probs[wx])))

            три_погоди[wx] = {
                "тип_року": wx,
                "ймовірність": float(probs.get(wx, 0.0)),
                "урожай_т_га": y_t,
                "ціна_грн_т": price_t,
                "виручка_грн_га": rev_ha,
                "виручка_грн": round(rev_ha * area_ha, 0) if (rev_ha is not None and area_ha > 0) else None,
                "базова_закупівля_грн_га": wx_base_ha,
                "можлива_закупівля_грн_га": wx_res_ha,
                "роботи_і_сушіння_грн_га": wx_ops_ha if ctx["include_ops"] else None,
                "роботи_поза_бюджетом_dec145": not ctx["include_ops"],
                "загальні_витрати_грн_га": ст["загальні_грн_га"],
                "витрати_усього_грн_га": total_cost_ha,
                "витрати_усього_грн": round(total_cost_ha * area_ha, 0) if area_ha > 0 else None,
                "різниця_грн_га": diff_ha,
                "різниця_грн": round(diff_ha * area_ha, 0) if (diff_ha is not None and area_ha > 0) else None,
                "причина_неповної_різниці": (None if has_all_direct_prices else "відсутні ціни: " + ", ".join(missing_prices)),
            }

        # Очікувана різниця (середньозважена 3 різниць; витрати на ймовірність НЕ множилися!)
        w_sum = sum(w for _, w in diffs_for_expected)
        expected_diff_ha = round(sum(d * w for d, w in diffs_for_expected) / w_sum, 2) if w_sum > 0 else None

        norm_b = три_погоди["нормальний"]
        norm_cost_ha = float(norm_b["витрати_усього_грн_га"])
        norm_yield = norm_b["урожай_т_га"]
        norm_rev = norm_b["виручка_грн_га"]

        # Точка беззбитковості
        be_yield = round(norm_cost_ha / price_t, 2) if (price_t and price_t > 0 and norm_cost_ha > 0) else None
        be_price = round(norm_cost_ha / norm_yield, 0) if (norm_yield and norm_yield > 0 and norm_cost_ha > 0) else None
        safety_margin_pct = round(((norm_yield - be_yield) / norm_yield) * 100.0, 1) if (norm_yield and be_yield is not None and norm_yield > 0) else None

        # Стрес-тест ціни та врожаю
        stress_points: list[dict[str, Any]] = []
        if norm_rev is not None:
            for lbl, p_mult, y_mult in (
                ("Ціна −20 %", 0.80, 1.00),
                ("Ціна −10 %", 0.90, 1.00),
                ("Урожай −15 %", 1.00, 0.85),
                ("Базовий план", 1.00, 1.00),
                ("Ціна +10 %", 1.10, 1.00),
            ):
                s_diff = round(norm_rev * p_mult * y_mult - norm_cost_ha, 2)
                stress_points.append({"сценарій": lbl, "різниця_грн_га": s_diff, "у_мінусі": s_diff < 0})

        # Касовий календар (Cash-Flow)
        cashflow = _побудувати_касовий_календар(
            area_ha=area_ha,
            base_ha=base_ha_norm,
            reserve_ha=reserve_ha_full,
            ops_ha=(ops_ha_val + drying_ha_val) if ctx["include_ops"] else 0.0,
            overhead_ha=oh_ha_val,
            rev_ha=norm_rev,
            harvest_month=ctx["місяць_збирання"],
        )

        # 6 канонічних осей Радара 1 для `"бюджет"` (`радари_етапів.py:92-99`; unknown -> None!)
        has_cost_data = norm_cost_ha > 0
        r_cash = round(min(0.92, max(0.08, (cashflow["пік_касового_розриву_грн_га"] / max(1.0, norm_rev)) * 1.1)), 3) if (has_cost_data and norm_rev) else None
        r_sens = round(min(0.92, max(0.08, 1.0 - max(0.0, (safety_margin_pct or 0.0) / 70.0))), 3) if safety_margin_pct is not None else None
        r_res = round(min(0.92, max(0.08, (reserve_ha_full / max(1.0, norm_cost_ha)) * 2.1)), 3) if has_cost_data else None
        r_dry = round(min(0.92, max(0.08, (drying_ha_val / max(1.0, norm_rev)) * 4.5)), 3) if (drying_ha_val > 0 and norm_rev) else (0.14 if norm_rev else None)
        r_def = round(min(0.92, max(0.10, 0.14 + ст["дефіцитів_технології"] * 0.22)), 3)
        r_unc = round(min(0.92, max(0.08, 0.12 + len(missing_prices) * 0.20)), 3)

        радар_1 = РЕ.побудувати_радар_ризиків(
            "бюджет",
            {
                "касовий_розрив_і_витрати": {"значення": r_cash, "статус": "known" if r_cash is not None else "unknown", "драйвери": [f"пік {cashflow['пік_касового_розриву_грн_га']:g} грн/га ({cashflow['місяць_піку']})"] if r_cash is not None else []},
                "чутливість_до_ціни_та_врожаю": {"значення": r_sens, "статус": "known" if r_sens is not None else "unknown", "драйвери": [f"запас міцності {safety_margin_pct}%"] if safety_margin_pct is not None else []},
                "частка_умовного_резерву": {"значення": r_res, "статус": "known" if r_res is not None else "unknown", "драйвери": [f"резерв {reserve_ha_full:g} грн/га"] if r_res is not None else []},
                "ризик_сушіння_та_логістики": {"значення": r_dry, "статус": "known" if r_dry is not None else "unknown", "драйвери": [f"сушіння {drying_ha_val:g} грн/га"] if drying_ha_val > 0 else []},
                "непокриті_дефіцити_технології": {"значення": r_def, "статус": "known", "драйвери": [f"блокувань S2..S6: {ст['дефіцитів_технології']}"]},
                "ризик_невизначеності_даних": {"значення": r_unc, "статус": "known", "драйвери": [f"бракує цін: {', '.join(missing_prices) if missing_prices else 'усі ціни є'}"]},
            },
        )

        avg_r1 = float(радар_1.get("середній_ризик") or 0.35)
        радар_2 = РЕ.побудувати_радар_цінності(
            "бюджет",
            {
                "агрономічна_відповідність_полю": {"значення": round(max(0.20, 1.0 - r_def * 0.8), 3), "статус": "known"},
                "економічна_ефективність_маржа": {
                    "значення": round(min(0.95, max(0.18, 0.55 + (expected_diff_ha / max(1.0, norm_rev)) * 0.7)), 3) if (expected_diff_ha is not None and norm_rev) else None,
                    "статус": "known" if (expected_diff_ha is not None and norm_rev) else "unknown",
                },
                "стійкість_у_3_погодах": {
                    "значення": round(0.88 if (три_погоди["сухий"]["різниця_грн_га"] or 0) > 0 else 0.42, 3) if три_погоди["сухий"]["різниця_грн_га"] is not None else None,
                    "статус": "known" if три_погоди["сухий"]["різниця_грн_га"] is not None else "unknown",
                },
                "спадкова_користь_t3": {"значення": round(max(0.25, 1.0 - avg_r1 * 0.65), 3), "статус": "known"},
                "технологічна_здійсненність": {"значення": round(max(0.25, 1.0 - (r_cash or 0.3) * 0.7), 3) if r_cash is not None else None, "статус": "known" if r_cash is not None else "unknown"},
                "узгодженість_із_пайплайном": {"значення": round(max(0.25, 1.0 - r_def * 0.75), 3), "статус": "known"},
                "доказовість_опори": {"значення": round(max(0.20, 1.0 - r_unc * 0.85), 3), "статус": "known"},
            },
        )

        raw_closed_sum = round(sum(ст["закрито_втрат_за_етапами"].values()), 2)
        init_gap_val = ст.get("початкові_втрати_поля_грн_га")
        # Суворий інваріант W0: сума закритих втрат S1..S6 ніколи не перевищує початковий керований розрив поля!
        total_closed_bridge = (
            round(min(raw_closed_sum, float(init_gap_val)), 0)
            if isinstance(init_gap_val, (int, float))
            else round(raw_closed_sum, 0)
        )
        det_map = ст.get("закрито_деталі_за_етапами") or {}
        if det_map:
            fork_lo = round(min(total_closed_bridge, sum(float(v["вилка_мін"]) for v in det_map.values())), 0)
            fork_hi = round(
                min(float(init_gap_val), sum(float(v["вилка_макс"]) for v in det_map.values()))
                if isinstance(init_gap_val, (int, float))
                else sum(float(v["вилка_макс"]) for v in det_map.values()),
                0,
            )
        elif total_closed_bridge > 0:
            fork_lo = round(total_closed_bridge * 0.80, 0)
            fork_hi = round(
                min(float(init_gap_val), total_closed_bridge * 1.15)
                if isinstance(init_gap_val, (int, float))
                else total_closed_bridge * 1.15,
                0,
            )
        else:
            fork_lo, fork_hi = 0.0, 0.0

        confs_all = ст.get("упевненості_втрат") or []
        if not confs_all:
            roi_conf = "середня" if total_closed_bridge > 0 else "немає даних"
        elif "низька" in confs_all:
            roi_conf = "низька"
        elif "середня" in confs_all:
            roi_conf = "середня"
        else:
            roi_conf = "висока"

        stage_order_6 = ("ротація", "посів", "живлення", "захист", "обробіток", "збирання")
        stage_lbl_6 = {
            "ротація": "1. Ротація",
            "посів": "2. Посів",
            "живлення": "3. Живлення й вапнування",
            "захист": "4. Захист",
            "обробіток": "5. Обробіток",
            "збирання": "6. Збирання",
        }
        roi_by_stage: list[dict[str, Any]] = []
        for s_code in stage_order_6:
            if s_code in det_map:
                d_it = det_map[s_code]
                roi_by_stage.append({
                    "етап": s_code,
                    "назва": d_it["назва"],
                    "знято_грн_га": d_it["знято_грн_га"],
                    "вилка_грн_га": [d_it["вилка_мін"], d_it["вилка_макс"]],
                    "упевненість": d_it["упевненість"],
                    "причини": d_it["причини"],
                })
            elif ст["закрито_втрат_за_етапами"].get(s_code, 0.0) > 0:
                zv_s = round(float(ст["закрито_втрат_за_етапами"][s_code]), 0)
                roi_by_stage.append({
                    "етап": s_code,
                    "назва": stage_lbl_6[s_code],
                    "знято_грн_га": zv_s,
                    "вилка_грн_га": [round(zv_s * 0.80, 0), round(zv_s * 1.15, 0)],
                    "упевненість": "середня",
                    "причини": [],
                })

        stock_sav_uah = float(ст.get("економія_складу_грн") or 0.0)
        stock_sav_ha = round(stock_sav_uah / area_ha, 0) if (area_ha > 0 and stock_sav_uah > 0) else 0.0
        інтелектуальна_віддача = {
            "історичні_керовані_втрати_грн_га": init_gap_val,
            "закрито_рішеннями_грн_га": total_closed_bridge,
            "закрито_рішеннями_грн": round(total_closed_bridge * area_ha, 0) if area_ha > 0 else None,
            "вилка_грн_га": [fork_lo, fork_hi] if total_closed_bridge > 0 else None,
            "вилка_грн": [round(fork_lo * area_ha, 0), round(fork_hi * area_ha, 0)] if (total_closed_bridge > 0 and area_ha > 0) else None,
            "упевненість": roi_conf,
            "залишок_незакритих_втрат_грн_га": (
                round(max(0.0, float(init_gap_val) - total_closed_bridge), 0)
                if isinstance(init_gap_val, (int, float))
                else None
            ),
            "по_етапах": roi_by_stage,
            "економія_складу_грн": round(stock_sav_uah, 0),
            "економія_складу_грн_га": stock_sav_ha,
            "неадитивно_з_різницею": True,
            "закон": "Закон Ж6: оцінка зняття втрат поля з вилкою й упевненістю; не додається до Різниця (Виручка − Витрати).",
        }

        рішення_етапу = {
            "культура": ctx["культура"],
            "площа_га": area_ha,
            "має_контур": ctx["має_контур"],
            "поза_сумою_господарства": not ctx["має_контур"],
            "режим_робіт_і_сушіння": "повний виробничий" if ctx["include_ops"] else "поза бюджетом (DEC-145)",
            "три_погоди": три_погоди,
            "очікувана_різниця_грн_га": expected_diff_ha,
            "очікувана_різниця_грн": round(expected_diff_ha * area_ha, 0) if expected_diff_ha is not None else None,
            "статті_матеріалів_грн_га": {
                "насіння": ст["насіння_грн_га"],
                "добрива": ст["добрива_грн_га"],
                "вапно": ст["вапно_грн_га"],
                "захист_база": ст["захист_база_грн_га"],
                "захист_резерв": ст["захист_резерв_грн_га"],
                "загальні": ст["загальні_грн_га"],
            },
            "загальні_витрати_деталі": ст["загальні_деталі"],
            "точка_беззбитковості": {
                "врожай_т_га": be_yield,
                "ціна_грн_т": be_price,
                "запас_міцності_відс": safety_margin_pct,
            },
            "стрес_тест": stress_points,
            "касовий_календар": cashflow,
            "відомість_закупівель": ст["відомість_закупівель"],
            "міст_втрат_сумарно": {
                "за_етапами_грн_га": ст["закрито_втрат_за_етапами"],
                "разом_знято_грн_га": total_closed_bridge,
                "вилка_грн_га": інтелектуальна_віддача["вилка_грн_га"],
                "упевненість": roi_conf,
                "неадитивно_з_різницею": True,
            },
            "інтелектуальна_віддача_плану": інтелектуальна_віддача,
            "відсутні_ціни": missing_prices,
            "причина_не_пораховано_насіння": ст.get("причина_не_пораховано_насіння"),
            "застосовані_правила_власника": п_бюд["rule_ids"],
        }

        перевірки = [
            КР.перевірка(
                "економіка",
                "Канон трьох типів року (DEC-186), окремий резерв, контур поля (DEC-129) та відсутні ціни",
                КР.ПІДТВЕРДЖЕНО if (missing_prices or not ctx["має_контур"]) else КР.НЕ_ВИЯВЛЕНО,
                рівень="помірний" if missing_prices else None,
                підстава=f"Відсутні ціни: {', '.join(missing_prices) if missing_prices else 'немає'}; режим робіт: {рішення_етапу['режим_робіт_і_сушіння']}",
                джерело="app/core/мозок/бюджет_варіанти.py + правила_власника.json",
            )
        ]

        вар = КР.варіант(
            ід=f"budget_{ctx['memory'].field_id}_{ctx['рік_плану']}",
            назва=f"Бюджет 3 погод · {ctx['культура']} ({'повний' if ctx['include_ops'] else 'матеріали DEC-145'})",
            логіка=f"Сухий / Нормальний / Вологий рік поруч; резерв повною сумою; різниця норм.: {norm_b['різниця_грн_га']} грн/га",
            дії=[{"тип": "бюджет", "режим": рішення_етапу["режим_робіт_і_сушіння"]}],
            потреби=потреби,
            перевірки=перевірки,
            гроші_=КР.гроші(базова=base_ha_norm, можлива=round(base_ha_norm + reserve_ha_full, 2)),
            переваги=[f"Очікувана різниця: {expected_diff_ha} грн/га; пік каси: {cashflow['пік_касового_розриву_грн_га']:g} грн/га ({cashflow['місяць_піку']})"],
            стан="узгоджено" if not missing_prices else "потребує перевірки",
        )
        КР.доповнити(
            вар,
            розвʼязувач="бюджет",
            рівень_даних=КР.рівень_даних_поля(
                журнал=bool(ctx["memory"].yield_history),
                історія=bool(ctx["memory"].crop_history),
                аналіз=bool(ctx["memory"].soil_zones),
            ),
            опори=[
                КР.опора("три типи року без множення витрат (DEC-186)", КР.ДАНІ_ПОЛЯ),
                КР.опора("повнота цін матеріалів", КР.ДАНІ_ПОЛЯ if not missing_prices else КР.НЕВІДОМО, ", ".join(missing_prices)),
            ],
            закриває=[],
            відбиток="",
            поле=ctx["memory"].field_id,
            сезон=ctx["рік_плану"],
        )
        вар["рішення_етапу"] = рішення_етапу
        вар["радар_ризиків"] = радар_1
        вар["радар_цінності"] = радар_2
        вар["сигнали_перегляду"] = []
        return [вар]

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
        prev_m = (cross_ctx.couplings.get("operations_resources_money").value if cross_ctx.couplings.get("operations_resources_money") else None) or {}
        all_mat_priced = not ріш["відсутні_ціни"]
        cross_ctx.опублікувати_стик(
            "operations_resources_money",
            {
                **prev_m,
                "expected_margin_partial_uah_ha": (
                    ріш["очікувана_різниця_грн_га"]
                    if (all_mat_priced and ріш["очікувана_різниця_грн_га"] is not None)
                    else prev_m.get("expected_margin_partial_uah_ha")
                ),
                "budget_expected_diff_uah_ha": ріш["очікувана_різниця_грн_га"] if all_mat_priced else None,
                "budget_dry_diff_uah_ha": ріш["три_погоди"]["сухий"]["різниця_грн_га"] if all_mat_priced else None,
                "budget_normal_diff_uah_ha": ріш["три_погоди"]["нормальний"]["різниця_грн_га"] if all_mat_priced else None,
                "budget_wet_diff_uah_ha": ріш["три_погоди"]["вологий"]["різниця_грн_га"] if all_mat_priced else None,
                "budget_peak_cash_gap_uah": ріш["касовий_календар"]["пік_касового_розриву_грн"],
                "budget_missing_prices": ріш["відсутні_ціни"],
                "budget_intellectual_roi_uah_ha": (ріш.get("інтелектуальна_віддача_плану") or {}).get("закрито_рішеннями_грн_га"),
            },
            status="known" if all_mat_priced else "partial",
            owner_stage="бюджет",
            version=self.версія_правил,
            provenance=("бюджет_варіанти.py", "правила_власника.json"),
        )


def оцінити_бюджет_поля(
    memory: ПМ.FieldMemoryView,
    *,
    target_season: int | None = None,
    cross_ctx: КП.ПланКонтекстПоля | None = None,
    **kwargs: Any,
) -> dict[str, Any]:
    """Точка входу профілю «бюджет_варіанти» для `розбір.py`, `шлюз_і_черга.py` та `МенеджерПланування`."""
    solver = БюджетРозвязувач()
    return solver.виконати(memory, cross_ctx=cross_ctx, target_season=target_season, **kwargs)


def звести_бюджет_господарства(бюджети_полів: list[dict[str, Any]]) -> dict[str, Any]:
    """Зводить бюджети полів у єдиний бюджет господарства за DEC-129 п. 3 (поля без контуру — окремим списком!)."""
    включені_га = 0.0
    поля_без_контуру: list[dict[str, Any]] = []
    суми_3_погод: dict[str, dict[str, float]] = {
        wx: {"виручка_грн": 0.0, "базова_грн": 0.0, "можлива_грн": 0.0, "витрати_усього_грн": 0.0, "різниця_грн": 0.0}
        for wx in ("сухий", "нормальний", "вологий")
    }
    закупівлі_агрег: dict[tuple[str, str, str, str], dict[str, Any]] = {}
    віддача_га_сума = 0.0
    віддача_мін_сума = 0.0
    віддача_макс_сума = 0.0
    віддача_втрати_поч_сума = 0.0
    віддача_по_етапах: dict[str, float] = {}
    економія_складу_разом = 0.0

    for b in (бюджети_полів or []):
        vs = b.get("варіанти") or []
        if not vs:
            continue
        ріш = vs[0].get("рішення_етапу") or {}
        if ріш.get("поза_сумою_господарства"):
            поля_без_контуру.append({
                "поле": b.get("поле") or vs[0].get("поле"),
                "культура": ріш.get("культура"),
                "площа_га": ріш.get("площа_га"),
            })
            continue
        ha = float(ріш.get("площа_га") or 0.0)
        включені_га += ha
        for wx in ("сухий", "нормальний", "вологий"):
            w = (ріш.get("три_погоди") or {}).get(wx) or {}
            суми_3_погод[wx]["виручка_грн"] += float(w.get("виручка_грн") or 0.0)
            суми_3_погод[wx]["базова_грн"] += float(w.get("базова_закупівля_грн_га") or 0.0) * ha
            суми_3_погод[wx]["можлива_грн"] += float(w.get("можлива_закупівля_грн_га") or 0.0) * ha
            суми_3_погод[wx]["витрати_усього_грн"] += float(w.get("витрати_усього_грн") or 0.0)
            суми_3_погод[wx]["різниця_грн"] += float(w.get("різниця_грн") or 0.0)

        roi_f = ріш.get("інтелектуальна_віддача_плану") or {}
        if isinstance(roi_f.get("історичні_керовані_втрати_грн_га"), (int, float)):
            віддача_втрати_поч_сума += float(roi_f["історичні_керовані_втрати_грн_га"]) * ha
        if isinstance(roi_f.get("закрито_рішеннями_грн_га"), (int, float)):
            віддача_га_сума += float(roi_f["закрито_рішеннями_грн_га"]) * ha
        fk_f = roi_f.get("вилка_грн_га")
        if isinstance(fk_f, (list, tuple)) and len(fk_f) == 2:
            віддача_мін_сума += float(fk_f[0] or 0.0) * ha
            віддача_макс_сума += float(fk_f[1] or 0.0) * ha
        for st_row in (roi_f.get("по_етапах") or []):
            if isinstance(st_row, dict) and st_row.get("етап"):
                sk_e = str(st_row["етап"])
                віддача_по_етапах[sk_e] = round(віддача_по_етапах.get(sk_e, 0.0) + float(st_row.get("знято_грн_га") or 0.0) * ha, 0)

        for p in (ріш.get("відомість_закупівель") or []):
            key = (str(p.get("категорія")), str(p.get("закупівля")), str(p.get("назва")), str(p.get("одиниця")))
            sk_val = p.get("залишок_на_складі") if p.get("залишок_на_складі") is not None else p.get("на_складі")
            if key not in закупівлі_агрег:
                закупівлі_агрег[key] = copy.deepcopy(p)
                if sk_val is not None:
                    закупівлі_агрег[key]["залишок_на_складі"] = sk_val
                    закупівлі_агрег[key]["на_складі"] = sk_val
            else:
                if p.get("кількість") is not None:
                    закупівлі_агрег[key]["кількість"] = round(float(закупівлі_агрег[key].get("кількість") or 0.0) + float(p["кількість"]), 2)
                if sk_val is not None and закупівлі_агрег[key].get("залишок_на_складі") is None:
                    закупівлі_агрег[key]["залишок_на_складі"] = sk_val
                    закупівлі_агрег[key]["на_складі"] = sk_val

    # Перерахунок «докупити» на рівні господарства (щоб склад не віднімався двічі для різних полів)
    for row in закупівлі_агрег.values():
        if row.get("кількість") is not None:
            qty = float(row["кількість"])
            stock = float(row.get("залишок_на_складі") if row.get("залишок_на_складі") is not None else (row.get("на_складі") or 0.0))
            used_stock = min(qty, stock)
            row["докупити"] = round(max(0.0, qty - stock), 2)
            if row.get("ціна_грн") is not None:
                row["сума_докупівлі_грн"] = round(row["докупити"] * float(row["ціна_грн"]), 0)
                економія_складу_разом += used_stock * float(row["ціна_грн"])

    for wx in суми_3_погод:
        for k in суми_3_погод[wx]:
            суми_3_погод[wx][k] = round(суми_3_погод[wx][k], 0)

    return {
        "площа_з_контуром_га": round(включені_га, 1),
        "три_погоди_господарства": суми_3_погод,
        "поля_без_контуру": поля_без_контуру,
        "зведена_відомість_закупівель": list(закупівлі_агрег.values()),
        "інтелектуальна_віддача_господарства": {
            "історичні_керовані_втрати_грн": round(віддача_втрати_поч_сума, 0),
            "закрито_рішеннями_грн": round(min(віддача_га_сума, віддача_втрати_поч_сума) if віддача_втрати_поч_сума > 0 else віддача_га_сума, 0),
            "закрито_рішеннями_грн_га": round((min(віддача_га_сума, віддача_втрати_поч_сума) if віддача_втрати_поч_сума > 0 else віддача_га_сума) / включені_га, 0) if включені_га > 0 else 0.0,
            "вилка_грн": [round(віддача_мін_сума, 0), round(віддача_макс_сума, 0)] if віддача_га_сума > 0 else None,
            "по_етапах_грн": віддача_по_етапах,
            "економія_складу_грн": round(економія_складу_разом, 0),
            "неадитивно_з_різницею": True,
            "закон": "Закон Ж6: оцінка зняття втрат поля з вилкою; не додається до Різниця (Виручка − Витрати).",
        },
    }
