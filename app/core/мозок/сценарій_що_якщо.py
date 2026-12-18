# -*- coding: utf-8 -*-
"""Детермінований рушій сценаріїв «Що-якщо» (Форма 3 · Варіант В) поверх ядра S1..S7.

Принцип «Один мозок і чесне незнання»:
  • Усі числа, норми, дози, виручку, витрати й Різницю в 3 погодах рахує ВИКЛЮЧНО `МенеджерПланування` (S1..S7).
  • Базовий план у `brain_field_latest` НЕ змінюється — сценарій рахується в ізольованій копії контексту.
  • Окупність вапнування не рахується; інтелектуальна віддача плану (Закон Ж6) показується окремо й
    ніколи не додається до Різниці.
  • Заборонена лексика відсутня у всіх полях виводу.
"""
from __future__ import annotations

import copy
from typing import Any

from app.core.мозок import живлення_лп as ЖЛп
from app.core.мозок import контекст_плану as КП
from app.core.мозок import менеджер_планування as МПл
from app.core.мозок import пам_ять as ПМ
from app.core.мозок import правила_власника as ПВ

ВЕРСІЯ_ЩО_ЯКЩО = "сценарій_що_якщо/1.0-f3"

ДОЗВОЛЕНІ_ПРЕСЕТИ_СЦЕНАРІЇВ: dict[str, dict[str, Any]] = {
    "n_minus_20": {
        "назва": "Економія азоту −20%",
        "n_delta_pct": -20.0,
    },
    "defer_liming": {
        "назва": "Відкласти вапнування на 1 рік",
        "defer_liming": True,
    },
    "price_minus_15": {
        "назва": "Стрес ціни реалізації −15%",
        "price_delta_pct": -15.0,
    },
    "alt_crop": {
        "назва": "Заміна культури в ротації",
    },
    "custom": {
        "назва": "Комбінований сценарій «Що-якщо»",
    },
}


def _fnum(v: Any) -> float | None:
    if isinstance(v, bool) or v is None:
        return None
    try:
        x = float(v)
        return x if x == x else None
    except Exception:
        return None


def нормалізувати_параметри_сценарію(raw: dict[str, Any] | None) -> dict[str, Any]:
    """Валідує й канонізує параметри важелів «Що-якщо» від UI або ШІ-маршрутизатора."""
    src = dict(raw) if isinstance(raw, dict) else {}
    preset_id = str(src.get("preset_id") or "custom").strip().lower()
    if preset_id not in ДОЗВОЛЕНІ_ПРЕСЕТИ_СЦЕНАРІЇВ:
        preset_id = "custom"
    preset_def = ДОЗВОЛЕНІ_ПРЕСЕТИ_СЦЕНАРІЇВ[preset_id]

    force_crop_raw = str(src.get("force_crop") or "").strip()
    force_crop = (ПМ.нормалізувати_культуру(force_crop_raw) or force_crop_raw) if force_crop_raw else None

    n_delta_raw = src.get("n_delta_pct", preset_def.get("n_delta_pct"))
    n_delta_num = _fnum(n_delta_raw)
    n_delta_pct = round(max(-50.0, min(30.0, n_delta_num)), 1) if n_delta_num is not None and abs(n_delta_num) >= 0.5 else 0.0

    defer_liming = bool(src.get("defer_liming", preset_def.get("defer_liming", False)))

    p_delta_raw = src.get("price_delta_pct", preset_def.get("price_delta_pct"))
    p_delta_num = _fnum(p_delta_raw)
    price_delta_pct = round(max(-50.0, min(50.0, p_delta_num)), 1) if p_delta_num is not None and abs(p_delta_num) >= 0.5 else 0.0

    farm_preset_raw = str(src.get("farm_preset") or "збалансований").strip()
    farm_preset: КП.FarmPreset = (
        farm_preset_raw if farm_preset_raw in КП.ПРЕСЕТИ_ГОСПОДАРСТВА else "збалансований"
    )  # type: ignore[assignment]

    parts: list[str] = []
    if force_crop:
        parts.append(f"Культура → {force_crop}")
    if n_delta_pct != 0.0:
        sign = "+" if n_delta_pct > 0 else ""
        parts.append(f"Азот {sign}{n_delta_pct:g}%")
    if defer_liming:
        parts.append("Вапнування відкладено на рік")
    if price_delta_pct != 0.0:
        sign = "+" if price_delta_pct > 0 else ""
        parts.append(f"Ціна {sign}{price_delta_pct:g}%")
    label = str(src.get("label") or "").strip() or (" · ".join(parts) if parts else preset_def["назва"])

    patches: dict[КП.StageId, dict[str, Any]] = {}
    if force_crop:
        patches["ротація"] = {"force_crop": force_crop}
    if n_delta_pct != 0.0 or defer_liming:
        p_nutr: dict[str, Any] = {}
        if n_delta_pct != 0.0:
            p_nutr["n_scale_factor"] = round(1.0 + n_delta_pct / 100.0, 4)
        if defer_liming:
            p_nutr["defer_liming"] = True
        patches["живлення"] = p_nutr
    if price_delta_pct != 0.0:
        patches["бюджет"] = {"price_scale_factor": round(1.0 + price_delta_pct / 100.0, 4)}

    return {
        "preset_id": preset_id,
        "label": label,
        "force_crop": force_crop,
        "n_delta_pct": n_delta_pct,
        "defer_liming": defer_liming,
        "price_delta_pct": price_delta_pct,
        "farm_preset": farm_preset,
        "initial_patches": patches,
    }


def _витягти_зріз_сценарію(
    mgr: МПл.МенеджерПланування,
    memory: ПМ.FieldMemoryView,
    *,
    рік_плану: int,
    patches: dict[КП.StageId, dict[str, Any]],
    farm_preset: КП.FarmPreset,
    snapshot_sha256: str,
    назва: str,
    ід: str,
) -> dict[str, Any]:
    run_n = mgr.прогнати_сценарій_поля(
        memory,
        target_season=рік_плану,
        weather_scenario="нормальний",
        farm_preset=farm_preset,
        initial_patches=patches,
        snapshot_sha256=snapshot_sha256,
    )
    ctx_norm: КП.ПланКонтекстПоля = run_n["базовий_контекст"]
    pkg = mgr._зібрати_пакет_технології_у_3_погодах(
        memory,
        ід_пакета=ід,
        назва_пакета=назва,
        patches=patches,
        рік_плану=рік_плану,
        pre_normal_ctx=ctx_norm,
    )

    bud_out = ctx_norm.stage_outputs.get("бюджет") or {}
    bud_vars = bud_out.get("варіанти") or []
    bud_dec = (bud_vars[0].get("рішення_етапу") if bud_vars else None) or {}
    tri_pog = bud_dec.get("три_погоди") or {}

    rot_out = ctx_norm.stage_outputs.get("ротація") or {}
    rot_vars = rot_out.get("варіанти") or []
    rot_dec = (rot_vars[0].get("рішення_етапу") if rot_vars else None) or {}
    crop_coup = (ctx_norm.couplings.get("crop_plan").value if ctx_norm.couplings.get("crop_plan") else None) or {}
    crop_name = str(crop_coup.get("crop_t") or bud_dec.get("культура") or rot_dec.get("культура") or "не визначено")

    # Перевіряємо жорсткі ворота ротації для обраної культури (якщо force_crop порушив інтервал сівозміни)
    gate_blocked = bool(pkg.get("заблоковано_воротами"))
    gate_reasons = list(pkg.get("причини_блоку") or pkg.get("причини_блокування") or [])
    if patches.get("ротація", {}).get("force_crop"):
        f_crop = str(patches["ротація"]["force_crop"])
        for rv in rot_vars:
            r_crop = str(rv.get("культура") or (rv.get("рішення_етапу") or {}).get("культура") or "")
            if r_crop and f_crop.lower() in r_crop.lower():
                r_gate = rv.get("ворота") or {}
                r_status = str(rv.get("статус_воріт") or r_gate.get("статус") or "").upper()
                if "НЕПРИДАТ" in r_status or "ЗАБЛОК" in r_status or r_status == "BLOCKED":
                    gate_blocked = True
                    r_pr = r_gate.get("причини")
                    pr_str = "; ".join(str(x) for x in r_pr) if isinstance(r_pr, list) and r_pr else ""
                    reason_g = str(r_gate.get("підстава") or pr_str or rv.get("пояснення_воріт") or f"Культура «{f_crop}» заблокована воротами ротації S1")
                    if reason_g not in gate_reasons:
                        gate_reasons.append(reason_g)

    nutr_out = ctx_norm.stage_outputs.get("живлення") or {}
    nutr_vars = nutr_out.get("варіанти") or []
    nutr_dec = (nutr_vars[0].get("рішення_етапу") if nutr_vars else None) or {}
    n_kg_ha = _fnum(nutr_dec.get("n_кг_га") if nutr_dec.get("n_кг_га") is not None else nutr_dec.get("N_кг_га"))
    lime_t_ha = _fnum(nutr_dec.get("вапно_перший_прохід_т_га") if nutr_dec.get("вапно_перший_прохід_т_га") is not None else nutr_dec.get("вапно_т_га"))

    tri_clean: dict[str, dict[str, Any]] = {}
    for wx in ("сухий", "нормальний", "вологий"):
        w_row = tri_pog.get(wx) or {}
        tri_clean[wx] = {
            "урожай_т_га": _fnum(w_row.get("урожай_т_га")),
            "ціна_грн_т": _fnum(w_row.get("ціна_грн_т")),
            "виручка_грн_га": _fnum(w_row.get("виручка_грн_га")),
            "витрати_усього_грн_га": _fnum(w_row.get("витрати_усього_грн_га")),
            "різниця_грн_га": _fnum(w_row.get("різниця_грн_га")),
            "різниця_грн": _fnum(w_row.get("різниця_грн")),
        }

    roi_j6 = bud_dec.get("інтелектуальна_віддача_плану") or {}
    be_info = bud_dec.get("точка_беззбитковості") or {}

    signals_compact = [
        {
            "signal_id": s.signal_id,
            "severity": s.severity,
            "emitter": s.emitter_stage,
            "target": s.target_stage,
            "reason": s.reason_human,
        }
        for s in (ctx_norm.active_signals or [])[:8]
    ]

    return {
        "ід": ід,
        "назва": назва,
        "культура": crop_name,
        "площа_га": round(float(memory.area_ha or 0.0), 2),
        "n_кг_га": n_kg_ha,
        "вапно_перший_прохід_т_га": lime_t_ha,
        "вапно_окупність_рахується": False,
        "заблоковано_воротами": gate_blocked,
        "причини_блокування": gate_reasons,
        "статус_воріт": "ЗАБЛОКОВАНО" if gate_blocked else ("ПОПЕРЕДЖЕННЯ" if signals_compact else "ДОЗВОЛЕНО"),
        "три_погоди": tri_clean,
        "очікувана_різниця_грн_га": _fnum(bud_dec.get("очікувана_різниця_грн_га")),
        "відсутні_ціни": list(bud_dec.get("відсутні_ціни") or []),
        "точка_беззбитковості_т_га": _fnum(be_info.get("урожай_т_га")),
        "інтелектуальна_віддача_Ж6_грн_га": _fnum(roi_j6.get("закрито_рішеннями_грн_га")),
        "Ж6_неадитивна_до_різниці": True,
        "пік_ризику_3_погод": _fnum(pkg.get("пік_ризику_3_погод")),
        "середній_ризик_3_погод": _fnum(pkg.get("середній_ризик_3_погод")),
        "осі_власника_3": copy.deepcopy(pkg.get("осі_власника_3") or {}),
        "активні_сигнали": signals_compact,
    }


def _різниця_чисел(new_v: float | None, base_v: float | None, digits: int = 2) -> float | None:
    if new_v is None or base_v is None:
        return None
    return round(float(new_v) - float(base_v), digits)


def порахувати_сценарій_що_якщо(
    memory: ПМ.FieldMemoryView,
    scenario: dict[str, Any] | None,
    *,
    target_season: int | None = None,
    snapshot_sha256: str = "",
    реєстр_правил: ПВ.РеєстрПравилВласника | None = None,
    розбір_поля: dict[str, Any] | None = None,
    **extra_kwargs: Any,
) -> dict[str, Any]:
    """Виконує детермінований прогін «Було (база) → Стало (сценарій)» через `МенеджерПланування` S1..S7."""
    norm = нормалізувати_параметри_сценарію(scenario)
    рік_плану = int(target_season or (int(memory.season) + 1))

    ex = dict(extra_kwargs)
    if isinstance(розбір_поля, dict):
        ex["розбір_поля"] = розбір_поля

    mgr = МПл.МенеджерПланування(
        реєстр_правил=реєстр_правил,
        extra_kwargs=ex,
    )

    база = _витягти_зріз_сценарію(
        mgr,
        memory,
        рік_плану=рік_плану,
        patches={},
        farm_preset=norm["farm_preset"],
        snapshot_sha256=snapshot_sha256,
        назва="Базовий план",
        ід="WHATIF-BASE",
    )
    сценарій = _витягти_зріз_сценарію(
        mgr,
        memory,
        рік_плану=рік_плану,
        patches=norm["initial_patches"],
        farm_preset=norm["farm_preset"],
        snapshot_sha256=snapshot_sha256,
        назва=norm["label"],
        ід=f"WHATIF-{norm['preset_id'].upper()}",
    )

    # W0 P0-5 + W2-B Варіант А Власника (18.12):
    # - без виміряного N-NO3: точкова Різниця чесно лишається None, АЛЕ додається орієнтовна вилка Mitscherlich-Baule (`мін / база / макс`);
    # - із виміряним N-NO3: розкривається відкалібрована точкова оцінка + звужена вилка з міткою «орієнтовно».
    n_delta_nonzero = bool(norm["n_delta_pct"] != 0.0)
    n_cut_unmodeled_yield = False
    npk_curves_by_wx: dict[str, dict[str, Any]] = {}
    if n_delta_nonzero:
        n_no3_kg_ha, n_no3_src = ЖЛп._витягти_n_no3_з_зон_або_атомів(memory)
        om_pct = None
        if memory.soil_zones and isinstance(memory.soil_zones[0], dict):
            om_pct = _fnum(memory.soil_zones[0].get("OM") if memory.soil_zones[0].get("OM") is not None else memory.soil_zones[0].get("om"))
        for wx in ("сухий", "нормальний", "вологий"):
            b_w = база["три_погоди"][wx]
            s_w = сценарій["три_погоди"][wx]
            npk_curves_by_wx[wx] = ЖЛп.оцінити_відгук_npk_mitscherlich(
                crop_name=сценарій.get("культура") or база.get("культура"),
                weather_scenario=wx,
                base_yield_t_ha=b_w["урожай_т_га"],
                base_n_kg_ha=база.get("n_кг_га"),
                scenario_n_kg_ha=сценарій.get("n_кг_га"),
                om_pct=om_pct,
                soil_n_no3_kg_ha=n_no3_kg_ha,
                n_no3_source=n_no3_src,
                price_uah_t=s_w["ціна_грн_т"],
                base_cost_uah_ha=b_w["витрати_усього_грн_га"],
                scenario_cost_uah_ha=s_w["витрати_усього_грн_га"],
            )
        has_n_no3_curve = bool(n_no3_kg_ha is not None)
        сценарій["відгук_npk"] = npk_curves_by_wx
        if norm["n_delta_pct"] < 0.0 and not has_n_no3_curve:
            n_cut_unmodeled_yield = True
            сценарій["різниця_потребує_кривої_N"] = True
            сценарій["очікувана_різниця_грн_га"] = None
            for wx in ("сухий", "нормальний", "вологий"):
                cv = npk_curves_by_wx[wx]
                сценарій["три_погоди"][wx]["різниця_грн_га"] = None
                сценарій["три_погоди"][wx]["різниця_грн"] = None
                сценарій["три_погоди"][wx]["причина_неповної_різниці"] = "потрібна крива відгуку врожаю на дефіцит N та аналіз N-NO3"
                сценарій["три_погоди"][wx]["вилка_урожаю_т_га"] = cv.get("вилка_урожаю_т_га")
                сценарій["три_погоди"][wx]["вилка_різниці_грн_га"] = cv.get("вилка_різниці_грн_га")
                сценарій["три_погоди"][wx]["позначка_npk"] = cv.get("позначка")
        elif has_n_no3_curve:
            сценарій["різниця_потребує_кривої_N"] = False
            area_sc = _fnum(сценарій.get("площа_га"))
            for wx in ("сухий", "нормальний", "вологий"):
                cv = npk_curves_by_wx[wx]
                if cv.get("розблокувати_точкову_різницю") and cv.get("урожай_база_т_га") is not None:
                    yb = float(cv["урожай_база_т_га"])
                    pt = сценарій["три_погоди"][wx]["ціна_грн_т"]
                    rev_b = round(yb * float(pt), 2) if pt is not None else None
                    сценарій["три_погоди"][wx]["урожай_т_га"] = yb
                    сценарій["три_погоди"][wx]["виручка_грн_га"] = rev_b
                    if cv.get("різниця_база_грн_га") is not None:
                        db = float(cv["різниця_база_грн_га"])
                        сценарій["три_погоди"][wx]["різниця_грн_га"] = db
                        сценарій["три_погоди"][wx]["різниця_грн"] = round(db * area_sc, 0) if (area_sc and area_sc > 0) else None
                    сценарій["три_погоди"][wx]["позначка_npk"] = cv.get("позначка")
            n_wx_diff = сценарій["три_погоди"]["нормальний"]["різниця_грн_га"]
            if n_wx_diff is not None:
                сценарій["очікувана_різниця_грн_га"] = n_wx_diff

    дельта_погод: dict[str, dict[str, Any]] = {}
    for wx in ("сухий", "нормальний", "вологий"):
        b_w = база["три_погоди"][wx]
        s_w = сценарій["три_погоди"][wx]
        cv = npk_curves_by_wx.get(wx)
        дельта_погод[wx] = {
            "дельта_урожаю_т_га": None if n_cut_unmodeled_yield else _різниця_чисел(s_w["урожай_т_га"], b_w["урожай_т_га"], 2),
            "дельта_виручки_грн_га": None if n_cut_unmodeled_yield else _різниця_чисел(s_w["виручка_грн_га"], b_w["виручка_грн_га"], 2),
            "дельта_витрат_грн_га": _різниця_чисел(s_w["витрати_усього_грн_га"], b_w["витрати_усього_грн_га"], 2),
            "дельта_різниці_грн_га": None if n_cut_unmodeled_yield else _різниця_чисел(s_w["різниця_грн_га"], b_w["різниця_грн_га"], 2),
            "дельта_різниці_грн": None if n_cut_unmodeled_yield else _різниця_чисел(s_w["різниця_грн"], b_w["різниця_грн"], 0),
            **({
                "вилка_зміни_урожаю_відс": cv.get("вилка_зміни_урожаю_відс"),
                "вилка_дельти_різниці_грн_га": cv.get("вилка_дельти_різниці_грн_га"),
                "позначка_npk": cv.get("позначка"),
            } if cv else {}),
        }

    notes_honest: list[str] = []
    if n_cut_unmodeled_yield:
        notes_honest.append(
            "Економію витрат на добрива пораховано точно, але без аналізу N-NO3 точкову нову Різницю чесно не рахуємо (показано лише орієнтовну вилку мін/база/макс за кривою Mitscherlich-Baule, без N-NO3)."
        )
    elif n_delta_nonzero and npk_curves_by_wx.get("нормальний", {}).get("наявний_n_no3"):
        notes_honest.append(
            "Зміну врожаю та Різниці відкалібровано орієнтовно за відносною кривою Mitscherlich-Baule з урахуванням виміряного N-NO3 ґрунту."
        )
    elif norm["n_delta_pct"] > 0.0:
        notes_honest.append(
            "Збільшення дози азоту перераховано у витратах і ризиках S3; приріст врожайності залежить від вологи весни."
        )
    if norm["defer_liming"]:
        notes_honest.append(
            "Вапнування відкладено на 1 рік (окупність вапнування не рахується за законом продукту; кислотний ризик ґрунту зафіксовано в S3)."
        )
    if сценарій["відсутні_ціни"]:
        notes_honest.append(
            "Відсутні ціни в базі: " + ", ".join(сценарій["відсутні_ціни"]) + " — відсутні статті не підставляються нулем."
        )

    return {
        "версія": ВЕРСІЯ_ЩО_ЯКЩО,
        "field_id": memory.field_id,
        "field_name": memory.field_name,
        "сезон_розбору": int(memory.season),
        "рік_плану": рік_плану,
        "параметри": {
            "preset_id": norm["preset_id"],
            "label": norm["label"],
            "force_crop": norm["force_crop"],
            "n_delta_pct": norm["n_delta_pct"],
            "defer_liming": norm["defer_liming"],
            "price_delta_pct": norm["price_delta_pct"],
            "farm_preset": norm["farm_preset"],
        },
        "база": база,
        "сценарій": сценарій,
        "дельта_погод": дельта_погод,
        "дельта_очікуваної_різниці_грн_га": _різниця_чисел(
            сценарій["очікувана_різниця_грн_га"], база["очікувана_різниця_грн_га"], 2
        ),
        "дельта_піку_ризику": _різниця_чисел(
            сценарій["пік_ризику_3_погод"], база["пік_ризику_3_погод"], 3
        ),
        "дельта_n_кг_га": _різниця_чисел(сценарій["n_кг_га"], база["n_кг_га"], 1),
        "чесні_застереження": notes_honest,
    }
