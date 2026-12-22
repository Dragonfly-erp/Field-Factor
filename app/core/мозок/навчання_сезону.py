# -*- coding: utf-8 -*-
"""Хвиля 9 · Навчання з сезону («прогноз → факт») та підключення `накопичення_пам_яті_t1`.

Закриває знахідку аудиту B #4:
  • порівнює плановий прогноз (культура, врожайність і вилка мірила, витрати, `Різниця`,
    строк сівби, норми N/P/K) із фактичним підсумком виконання сезону (`виконання_сезону.py`
    → `накопичення_пам_яті_t1`) та фактом збирання;
  • формує структуровані `уроки_сезону` та обмежені пропозиції калібрування з міткою
    `потребує_підтвердження_консультанта: True` (жодної автозміни правил Власника!);
  • невідомі значення чесно лишаються `None` (жодних нулів замість «немає даних»).

Заборонена лексика відсутня (`Різниця` / `маржа`, `обстеження поля`).
"""
from __future__ import annotations

import datetime
import math
from typing import Any

ВЕРСІЯ_МОДУЛЯ = "навчання_сезону/1.0"


def _fnum(v: Any) -> float | None:
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, (int, float)):
        f = float(v)
        return f if math.isfinite(f) else None
    return None


def _page(raw: Any) -> dict[str, Any]:
    if not isinstance(raw, dict):
        return {}
    return raw["page"] if isinstance(raw.get("page"), dict) else raw


def _top_dec(raw: Any) -> dict[str, Any]:
    p = _page(raw)
    vs = p.get("варіанти")
    if isinstance(vs, list) and vs and isinstance(vs[0], dict):
        dec = vs[0].get("рішення_етапу")
        return dec if isinstance(dec, dict) else {}
    dec_d = p.get("рішення_етапу")
    return dec_d if isinstance(dec_d, dict) else {}


def _iso_diff_days(planned: Any, actual: Any) -> int | None:
    ps = str(planned or "")[:10]
    ac = str(actual or "")[:10]
    if len(ps) != 10 or len(ac) != 10:
        return None
    try:
        dp = datetime.date.fromisoformat(ps)
        da = datetime.date.fromisoformat(ac)
        return (da - dp).days
    except ValueError:
        return None


def _оцінити_похибку(plan_v: float | None, act_v: float | None) -> dict[str, Any]:
    if plan_v is None or act_v is None:
        return {
            "план": plan_v,
            "факт": act_v,
            "різниця": None,
            "відхилення_відс": None,
            "статус": "немає даних",
        }
    delta = round(act_v - plan_v, 3)
    pct = round(((act_v - plan_v) / abs(plan_v)) * 100.0, 1) if abs(plan_v) > 1e-9 else None
    return {
        "план": round(plan_v, 3),
        "факт": round(act_v, 3),
        "різниця": delta,
        "відхилення_відс": pct,
        "статус": "звірено",
    }


def звірити_прогноз_і_факт_сезону(
    plan_profiles: dict[str, Any],
    execution_summary: dict[str, Any] | None,
    *,
    actual_yield_t_ha: float | None = None,
    actual_price_uah_t: float | None = None,
    actual_moisture_pct: float | None = None,
    actual_weather_type: str | None = None,
) -> dict[str, Any]:
    """Звіряє план сезону (`brain_run`) із фактичним виконанням (`накопичення_пам_яті_t1`) та фактом жнив."""
    exec_s = execution_summary if isinstance(execution_summary, dict) else {}
    mem_t1 = exec_s.get("накопичення_пам_яті_t1") if isinstance(exec_s.get("накопичення_пам_яті_t1"), dict) else {}
    exec_bud = exec_s.get("бюджет") if isinstance(exec_s.get("бюджет"), dict) else {}

    dec_rot = _top_dec(plan_profiles.get("ротація_варіанти"))
    dec_sow = _top_dec(plan_profiles.get("посів_варіанти"))
    dec_nut = _top_dec(plan_profiles.get("живлення_варіанти"))
    dec_bud = _top_dec(plan_profiles.get("бюджет_варіанти"))
    roz_page = _page(plan_profiles.get("розбір_сезону"))
    sp = roz_page.get("сила_поля") if isinstance(roz_page.get("сила_поля"), dict) else {}
    bench = sp.get("мірило_сезону") if isinstance(sp.get("мірило_сезону"), dict) else {}

    wx_key = actual_weather_type if actual_weather_type in ("сухий", "нормальний", "вологий") else "нормальний"
    b_wx = ((dec_bud.get("три_погоди") or {}).get(wx_key) or {}) if isinstance(dec_bud.get("три_погоди"), dict) else {}

    plan_crop = dec_rot.get("культура_сезону") or dec_bud.get("культура") or dec_sow.get("культура")
    act_crop = mem_t1.get("actual_crop")

    plan_yield = _fnum(b_wx.get("урожай_т_га")) or _fnum(bench.get("центр_т_га"))
    act_yield = _fnum(actual_yield_t_ha)
    yield_cmp = _оцінити_похибку(plan_yield, act_yield)
    b_fork = bench.get("вилка_т_га") if isinstance(bench.get("вилка_т_га"), (list, tuple)) and len(bench.get("вилка_т_га")) == 2 else None
    in_fork: bool | None = None
    if act_yield is not None and b_fork is not None and _fnum(b_fork[0]) is not None and _fnum(b_fork[1]) is not None:
        in_fork = float(b_fork[0]) <= act_yield <= float(b_fork[1])
    yield_cmp["у_межах_вилки_мірила"] = in_fork
    yield_cmp["вилка_мірила_т_га"] = list(b_fork) if b_fork is not None else None

    plan_cost_ha = _fnum(b_wx.get("витрати_усього_грн_га"))
    act_cost_ha = _fnum(exec_bud.get("факт_на_дату_грн_га"))
    if act_cost_ha is None and exec_bud.get("статус_бюджету") == "повний":
        act_cost_ha = _fnum(exec_bud.get("відомий_факт_грн_га"))
    cost_cmp = _оцінити_похибку(plan_cost_ha, act_cost_ha)

    plan_price = _fnum(b_wx.get("ціна_грн_т"))
    act_price = _fnum(actual_price_uah_t)
    price_cmp = _оцінити_похибку(plan_price, act_price)

    plan_diff_ha = _fnum(b_wx.get("різниця_грн_га"))
    eff_act_price = act_price if act_price is not None else None
    act_diff_ha: float | None = (
        round(act_yield * eff_act_price - act_cost_ha, 2)
        if (act_yield is not None and eff_act_price is not None and act_cost_ha is not None)
        else None
    )
    diff_cmp = _оцінити_похибку(plan_diff_ha, act_diff_ha)

    plan_sow_date = dec_sow.get("дата_сівби")
    act_sow_date = mem_t1.get("actual_sowing_date")
    sow_shift_days = _iso_diff_days(plan_sow_date, act_sow_date)

    act_nut = mem_t1.get("applied_nutrients_kg_ha") if isinstance(mem_t1.get("applied_nutrients_kg_ha"), dict) else {}
    nut_cmp = {
        "N": _оцінити_похибку(_fnum(dec_nut.get("N_кг_га")), _fnum(act_nut.get("N"))),
        "P2O5": _оцінити_похибку(_fnum(dec_nut.get("P2O5_кг_га")), _fnum(act_nut.get("P2O5"))),
        "K2O": _оцінити_похибку(_fnum(dec_nut.get("K2O_кг_га")), _fnum(act_nut.get("K2O"))),
    }

    уроки: list[dict[str, Any]] = []
    пропозиції_калібрування: list[dict[str, Any]] = []

    if plan_crop and act_crop and str(plan_crop).strip().lower() != str(act_crop).strip().lower():
        уроки.append({
            "код": "CROP_CHANGED",
            "рівень": "важливо",
            "текст": f"Культура змінилась проти плану: заплановано «{plan_crop}», фактично посіяно «{act_crop}».",
        })

    if yield_cmp["відхилення_відс"] is not None:
        yp = float(yield_cmp["відхилення_відс"])
        if in_fork is False:
            уроки.append({
                "код": "YIELD_OUTSIDE_FORK",
                "рівень": "високий",
                "текст": f"Факт урожаю ({act_yield:.2f} т/га) вийшов за межі вилки мірила {b_fork} (відхилення {yp:+.1f} % від плану {plan_yield:.2f} т/га).",
            })
            if abs(yp) >= 15.0:
                напрям = "занижувало" if yp > 0 else "завищувало"
                пропозиції_калібрування.append({
                    "параметр": "мірило_або_множники_погоди",
                    "культура": act_crop or plan_crop,
                    "тип_року": wx_key,
                    "пояснення": f"Планове мірило систематично {напрям} врожайність на {abs(yp):.1f} % — переглянути індекс сили поля або коефіцієнти погоди.",
                    "потребує_підтвердження_консультанта": True,
                })
        else:
            уроки.append({
                "код": "YIELD_WITHIN_FORK",
                "рівень": "інфо",
                "текст": f"Факт урожаю ({act_yield:.2f} т/га) в межах прогнозу/вилки мірила ({yp:+.1f} %).",
            })

    if sow_shift_days is not None and abs(sow_shift_days) >= 7:
        уроки.append({
            "код": "SOWING_DATE_SHIFT",
            "рівень": "помірний",
            "текст": f"Фактична сівба змістилась на {sow_shift_days:+d} діб проти плану ({plan_sow_date} → {act_sow_date}).",
        })

    if cost_cmp["відхилення_відс"] is not None and abs(float(cost_cmp["відхилення_відс"])) >= 10.0:
        cp = float(cost_cmp["відхилення_відс"])
        уроки.append({
            "код": "COST_DEVIATION",
            "рівень": "високий" if cp > 0 else "інфо",
            "текст": f"Фактичні витрати відхилились на {cp:+.1f} % від плану ({plan_cost_ha:.0f} → {act_cost_ha:.0f} грн/га).",
        })
        пропозиції_калібрування.append({
            "параметр": "тарифи_або_ціни_матеріалів",
            "культура": act_crop or plan_crop,
            "пояснення": f"Оновити ціни ресурсів у картці господарства (факт відрізняється від плану на {cp:+.1f} %).",
            "потребує_підтвердження_консультанта": True,
        })

    if price_cmp["відхилення_відс"] is not None and abs(float(price_cmp["відхилення_відс"])) >= 10.0:
        pp = float(price_cmp["відхилення_відс"])
        пропозиції_калібрування.append({
            "параметр": "ціна_реалізації_продукції",
            "культура": act_crop or plan_crop,
            "пояснення": f"Ціна реалізації ({act_price:.0f} грн/т) відрізняється від планової ({plan_price:.0f} грн/т, {pp:+.1f} %).",
            "потребує_підтвердження_консультанта": True,
        })

    act_n = _fnum(act_nut.get("N"))
    plan_n = _fnum(dec_nut.get("N_кг_га"))
    if act_n is not None and plan_n is not None and abs(act_n - plan_n) >= 15.0:
        уроки.append({
            "код": "NITROGEN_DEVIATION",
            "рівень": "помірний",
            "текст": f"Фактичний азот відрізняється від плану: {plan_n:.1f} → {act_n:.1f} кг N/га.",
        })

    area_ha = _fnum(exec_s.get("area_ha")) or _fnum(dec_bud.get("площа_га"))

    # Топ-3 найбільші розбіжності між планом і фактом (для екрану «Виконання сезону → Навчання»)
    dev_candidates: list[dict[str, Any]] = []

    def _add_dev(
        name: str,
        cmp_obj: dict[str, Any],
        unit: str,
        score_override: float | None = None,
        explanation: str = "",
    ) -> None:
        diff_v = _fnum(cmp_obj.get("різниця"))
        pct_v = _fnum(cmp_obj.get("відхилення_відс"))
        if diff_v is None and pct_v is None:
            return
        score = score_override if score_override is not None else (abs(pct_v) if pct_v is not None else abs(diff_v or 0.0))
        if score <= 0:
            return
        dev_candidates.append({
            "показник": name,
            "план": cmp_obj.get("план"),
            "факт": cmp_obj.get("факт"),
            "різниця": diff_v,
            "відхилення_відс": pct_v,
            "одиниця": unit,
            "вага_відхилення": round(score, 2),
            "пояснення": explanation,
        })

    _add_dev("Урожайність", yield_cmp, "т/га", explanation="Відхилення фактичної врожайності від прогнозу/мірила")
    _add_dev("Витрати", cost_cmp, "грн/га", explanation="Відхилення фактичних витрат на гектар")
    _add_dev("Різниця", diff_cmp, "грн/га", explanation="Відхилення фінансового підсумку (Виручка − Витрати)")
    _add_dev("Ціна реалізації", price_cmp, "грн/т", explanation="Відхилення ціни продажу від планової")
    if sow_shift_days is not None and sow_shift_days != 0:
        dev_candidates.append({
            "показник": "Дата сівби",
            "план": plan_sow_date,
            "факт": act_sow_date,
            "різниця": sow_shift_days,
            "відхилення_відс": None,
            "одиниця": "діб",
            "вага_відхилення": round(abs(float(sow_shift_days)) * 3.0, 2),
            "пояснення": "Зсув фактичної дати сівби відносно планової",
        })
    if isinstance(nut_cmp.get("N"), dict):
        _add_dev("Азот (N)", nut_cmp["N"], "кг N/га", explanation="Відхилення внесеного азоту від плану")
    dev_candidates.sort(key=lambda x: float(x.get("вага_відхилення") or 0.0), reverse=True)
    top_3_dev = dev_candidates[:3]

    return {
        "версія": ВЕРСІЯ_МОДУЛЯ,
        "field_id": exec_s.get("field_id") or _page(plan_profiles.get("розбір_сезону")).get("field_id"),
        "area_ha": area_ha,
        "тип_року_факт": wx_key,
        "культура_план": plan_crop,
        "культура_факт": act_crop,
        "звірка_врожаю": yield_cmp,
        "звірка_ціни": price_cmp,
        "звірка_витрат_грн_га": cost_cmp,
        "звірка_різниці_грн_га": diff_cmp,
        "зсув_сівби_діб": sow_shift_days,
        "звірка_живлення": nut_cmp,
        "вологість_факт_відс": _fnum(actual_moisture_pct),
        "найбільші_відхилення_3": top_3_dev,
        "пам_ять_для_наступного_сезону": {
            "actual_crop": act_crop,
            "actual_sowing_date": act_sow_date,
            "actual_harvest_date": mem_t1.get("actual_harvest_date"),
            "used_varieties": list(mem_t1.get("used_varieties") or []),
            "used_products": list(mem_t1.get("used_products") or []),
            "used_ai_ids": list(mem_t1.get("used_ai_ids") or []),
            "applied_nutrients_kg_ha": dict(act_nut),
            "actual_yield_t_ha": act_yield,
        },
        "уроки_сезону": уроки,
        "пропозиції_калібрування": пропозиції_калібрування,
        "потребує_підтвердження_консультанта": bool(пропозиції_калібрування),
    }


def підтвердити_пропозицію_калібрування(
    proposal: dict[str, Any],
    *,
    consultant_name: str,
    decision: str = "підтверджено",
    note: str = "",
    decided_at: str | None = None,
) -> dict[str, Any]:
    """Фіксує рішення консультанта по пропозиції калібрування без автозміни правил Власника."""
    c_name = str(consultant_name or "").strip()
    if not c_name:
        raise ValueError("Потрібно вказати ім'я консультанта для підтвердження калібрування.")
    if decision not in ("підтверджено", "відхилено", "відкладено"):
        raise ValueError(f"Невідоме рішення калібрування: {decision!r}")
    return {
        **dict(proposal or {}),
        "статус_підтвердження": decision,
        "консультант": c_name,
        "примітка_консультанта": str(note or "").strip(),
        "дата_рішення": (decided_at or datetime.date.today().isoformat())[:10],
        "автозміна_правил_власника": False,
    }


def звести_навчання_господарства(field_reviews: list[dict[str, Any]]) -> dict[str, Any]:
    """Зводить результати навчання «прогноз → факт» по полях із контуром (DEC-129)."""
    included: list[dict[str, Any]] = []
    no_contour: list[Any] = []
    abs_err_y: list[float] = []
    signed_err_y: list[float] = []
    in_fork_cnt = 0
    fork_known_cnt = 0
    proposals: list[dict[str, Any]] = []
    lessons: list[dict[str, Any]] = []

    for r in field_reviews or []:
        if not isinstance(r, dict):
            continue
        ha = _fnum(r.get("area_ha"))
        if ha is None or ha <= 0:
            no_contour.append(r.get("field_id"))
            continue
        included.append(r)
        yc = r.get("звірка_врожаю") or {}
        if _fnum(yc.get("різниця")) is not None:
            dy = float(yc["різниця"])
            abs_err_y.append(abs(dy))
            signed_err_y.append(dy)
        if isinstance(yc.get("у_межах_вилки_мірила"), bool):
            fork_known_cnt += 1
            if yc["у_межах_вилки_мірила"]:
                in_fork_cnt += 1
        for pr in (r.get("пропозиції_калібрування") or []):
            proposals.append({"field_id": r.get("field_id"), **pr})
        for ls in (r.get("уроки_сезону") or []):
            lessons.append({"field_id": r.get("field_id"), **ls})

    mae_y = round(sum(abs_err_y) / len(abs_err_y), 3) if abs_err_y else None
    bias_y = round(sum(signed_err_y) / len(signed_err_y), 3) if signed_err_y else None
    in_fork_pct = round((in_fork_cnt / fork_known_cnt) * 100.0, 1) if fork_known_cnt > 0 else None

    return {
        "версія": ВЕРСІЯ_МОДУЛЯ,
        "полів_у_зведенні": len(included),
        "поля_без_контуру": no_contour,
        "mae_врожаю_т_га": mae_y,
        "систематичне_відхилення_врожаю_т_га": bias_y,
        "частка_у_вилці_мірила_відс": in_fork_pct,
        "усього_уроків": len(lessons),
        "пропозиції_калібрування": proposals,
        "уроки_сезону": lessons,
        "автозміна_правил_власника": False,
    }


def пояснити_зміну_наступної_поради_від_факту(
    memory_before: Any,
    actual_fact: dict[str, Any],
    *,
    target_season: int | None = None,
    plan_before: dict[str, Any] | None = None,
    plan_after: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Крок 7: тонке замикання «Прогноз → Факт» на 1 полі.

    Показує, які факти сезону повернулись у пам'ять поля і що саме змінилось у наступній пораді,
    БЕЗ автоматичної зміни правил Власника і БЕЗ автокорекції `c_N` за одним сезоном.
    """
    import copy as _cp

    fact = actual_fact if isinstance(actual_fact, dict) else {}
    season_done = int(fact.get("season") or getattr(memory_before, "season", 2026))
    next_season = int(target_season or (season_done + 1))

    act_crop = str(fact.get("actual_crop") or fact.get("культура") or "").strip() or None
    act_yield = _fnum(fact.get("actual_yield_t_ha") if fact.get("actual_yield_t_ha") is not None else fact.get("урожай_т_га"))
    act_ai = [str(x).strip() for x in (fact.get("used_ai_ids") or fact.get("діючі_речовини") or []) if str(x).strip()]
    act_prods = [str(x).strip() for x in (fact.get("used_products") or fact.get("препарати") or []) if str(x).strip()]
    act_nut = fact.get("applied_nutrients_kg_ha") if isinstance(fact.get("applied_nutrients_kg_ha"), dict) else {}

    mem_after = _cp.deepcopy(memory_before)
    if act_crop:
        mem_after.crop_history = dict(getattr(mem_after, "crop_history", None) or {})
        mem_after.crop_history[season_done] = act_crop
    if act_yield is not None:
        mem_after.yield_history = dict(getattr(mem_after, "yield_history", None) or {})
        mem_after.yield_history[season_done] = {
            **dict(mem_after.yield_history.get(season_done) or {}),
            "crop": act_crop or (mem_after.crop_history or {}).get(season_done),
            "yield_t_ha": act_yield,
        }
    if act_ai:
        mem_after.used_ai_ids = set(getattr(mem_after, "used_ai_ids", set()) or set()) | set(act_ai)
    if act_prods:
        mem_after.used_products = set(getattr(mem_after, "used_products", set()) or set()) | set(act_prods)

    changed_facts: list[dict[str, Any]] = []
    prev_crop = (getattr(memory_before, "crop_history", None) or {}).get(season_done)
    if act_crop and act_crop != prev_crop:
        changed_facts.append({"поле": "crop_history", "рік": season_done, "було": prev_crop, "стало": act_crop})
    if act_yield is not None:
        prev_y_raw = (getattr(memory_before, "yield_history", None) or {}).get(season_done)
        prev_y = _fnum(prev_y_raw.get("yield_t_ha")) if isinstance(prev_y_raw, dict) else _fnum(prev_y_raw)
        if prev_y != act_yield:
            changed_facts.append({"поле": "yield_history", "рік": season_done, "було": prev_y, "стало": act_yield})
    if act_ai:
        changed_facts.append({"поле": "used_ai_ids", "рік": season_done, "було": sorted(getattr(memory_before, "used_ai_ids", set()) or set()), "стало": sorted(mem_after.used_ai_ids)})
    if act_nut:
        changed_facts.append({"поле": "applied_nutrients_kg_ha", "рік": season_done, "було": None, "стало": dict(act_nut)})

    зміни_порад: list[dict[str, str]] = []
    що_зібрати: list[str] = []

    if plan_before is not None and plan_after is not None:
        # Порівняння переданих профілів (S1 / S3 / S4)
        for stage_lbl, key_p, field_k, desc in (
            ("S1 Ротація", "ротація_варіанти", "культура_сезону", "Оновлений попередник / історія культур поля"),
            ("S3 Живлення", "живлення_варіанти", "N_кг_га", "Оновлені фактичні дані сезону (правило c_N автоматично не коригується)"),
            ("S4 Захист", "захист_варіанти", "phi_макс_днів", "Оновлений перелік застосованих д.р. та ризику повтору MoA"),
        ):
            b_v = _top_dec(plan_before.get(key_p)).get(field_k)
            a_v = _top_dec(plan_after.get(key_p)).get(field_k)
            if b_v != a_v:
                зміни_порад.append({
                    "етап": stage_lbl,
                    "було": "не задано" if b_v is None else str(b_v),
                    "стало": "не задано" if a_v is None else str(a_v),
                    "чому": desc,
                })
    else:
        # Легковагий детермінований аналіз без повного прогону 7 солверів
        if act_crop and act_crop != prev_crop:
            from app.core.мозок import небо_ротації as _НР

            blocked_after: list[str] = []
            for cand_c in ("Ріпак озимий", "Соняшник", "Соя", "Пшениця озима", "Кукурудза", "Горох"):
                ev_a = _НР.оцінити_ризики_неба(
                    культура=cand_c,
                    попередник=act_crop,
                    історія=mem_after.crop_history,
                    рік_плану=next_season,
                    журнал_ззр=fact.get("herbicides_log") or [],
                )
                verdict_a = ((ev_a.get("післядія") or {}).get("вердикт_воріт")) or ""
                if verdict_a in ("ЗАБОРОНЕНО", "УМОВНО"):
                    blocked_after.append(f"{cand_c} ({verdict_a.lower()})")
            if blocked_after:
                зміни_порад.append({
                    "етап": "S1 Ротація",
                    "було": f"попередник: {prev_crop or 'не задано'}",
                    "стало": f"попередник: {act_crop}; обмежено: {', '.join(blocked_after[:3])}",
                    "чому": "Фактичний посів/обробка в сезоні змінили перевірку попередника й післядії на наступний рік.",
                })
            else:
                зміни_порад.append({
                    "етап": "S1 Ротація",
                    "було": f"попередник: {prev_crop or 'не задано'}",
                    "стало": f"попередник: {act_crop}",
                    "чому": "Оновлено факт попередника в пам'яті поля для наступного сезону.",
                })
        if act_ai:
            зміни_порад.append({
                "етап": "S4 Захист",
                "було": "без нових застосованих д.р. у факті сезону",
                "стало": f"зафіксовано {len(act_ai)} д.р. ({', '.join(act_ai[:3])})",
                "чому": "Оновлено пам'ять механізмів дії (MoA) та післядії для перевірки наступного сезону.",
            })
        if act_yield is not None and not act_nut:
            що_зібрати.append("Фактично внесені норми N/P₂O₅/K₂O для повної звірки живлення.")
        if not act_crop:
            що_зібрати.append("Фактичну культуру сезону для оновлення історії сівозміни.")

    return {
        "версія": ВЕРСІЯ_МОДУЛЯ,
        "field_id": getattr(memory_before, "field_id", None),
        "сезон_факту": season_done,
        "наступний_сезон": next_season,
        "змінені_факти_пам_яті": changed_facts,
        "зміни_порад": зміни_порад,
        "що_зібрати": що_зібрати,
        "автозміна_правил_власника": False,
        "автокорекція_c_N": False,
        "пам_ять_після": mem_after,
    }
