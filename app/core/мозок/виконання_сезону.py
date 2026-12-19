# -*- coding: utf-8 -*-
"""Хвиля 2 · Пакет W2-D («Виконання сезону · План ↔ Факт»): детерміноване ядро обліку сезону.

Реалізує замкнутий цикл:
  Затверджений план (S2..S6)
    → Факт виконання (клік / Excel-журнал / форма)
    → Відхилення за строком, нормою, матеріалом і грошима
    → Перерахунок залишку бюджету й очікуваної Різниця (чесні `None` за відсутності ціни чи площі)
    → Агрономічні запобіжники (`ВЛ-ЗАХИСТ-ЗАБОРОНА-ІМІ`, `SDHI`, `PHI`, `±15%` норми)
    → Типізовані тригери перерахунку мозку (`S1..S7`)
    → Накопичення пам'яті на сезон `t+1`

Непорушні принципи:
  • Окремий контур від `intake_operation_facts` («План ≠ Виконання ≠ Результат»).
  • Обмеження повністю відповідають рекомендованій таблиці `public.plan_execution_log`
    (`status ∈ {за_планом, зі_змінами, не_виконано, скасовано}`,
     `source ∈ {клік, excel, форма}`, `step ∈ 7 кроків`, `season ∈ [2024, 2040]`).
  • Окупність вапнування НЕ рахується (`вапно_окупність_рахується = False`).
  • Резервні заходи не роздувають базовий план до фактичного запуску.
  • Поля без контуру (`area_ha is None` або `<= 0`) виносяться в `поля_без_контуру`
    і НЕ входять у грошові суми господарства (`DEC-129 п. 3`).
"""
from __future__ import annotations

import csv
import datetime as _дт
import io
import math
import pathlib
import re
from typing import Any

ВЕРСІЯ_МОДУЛЯ = "виконання_сезону/1.0-w2d"

ДОПУСТИМІ_КРОКИ: tuple[str, ...] = (
    "ротація",
    "посів",
    "живлення",
    "захист",
    "обробіток",
    "збирання",
    "бюджет",
)
ДОПУСТИМІ_СТАТУСИ: tuple[str, ...] = (
    "за_планом",
    "зі_змінами",
    "не_виконано",
    "скасовано",
)
ДОПУСТИМІ_ДЖЕРЕЛА: tuple[str, ...] = ("клік", "excel", "форма")
МІН_СЕЗОН = 2024
МАКС_СЕЗОН = 2040

ТИПОВІ_ЗАБОРОНЕНІ_МАРКЕРИ: tuple[str, ...] = (
    "імазамокс",
    "імазетапір",
    "імазапір",
    "імазапік",
    "євро-лайтнінг",
    "євролайтнінг",
    "imazamox",
    "imazethapyr",
    "imazapyr",
    "imazapic",
    "eurolightning",
)

_SDHI_МАРКЕРИ: tuple[str, ...] = (
    "frac:7", "frac 7", "sdhi", "біксафен", "флуксапіроксад", "боскалід",
    "солатенол", "бензовіндифлупір", "ізопіразам", "bixafen", "fluxapyroxad",
    "boscalid", "benzovindiflupyr", "isopyrazam", "fluopyram", "penthiopyrad",
)

_БАЖАНИЙ_ПОРЯДОК_КРОКІВ: tuple[str, ...] = ("посів", "живлення", "захист", "обробіток", "збирання")


def _fnum(v: Any) -> float | None:
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        fv = float(v)
        return fv if math.isfinite(fv) else None
    if isinstance(v, str):
        s = v.strip().replace("\u00a0", "").replace(" ", "").replace(",", ".")
        if not s:
            return None
        try:
            fv = float(s)
            return fv if math.isfinite(fv) else None
        except ValueError:
            return None
    return None


def _норм_текст(v: Any) -> str:
    s = str(v or "").strip().lower()
    s = s.replace("'", "").replace("’", "").replace("`", "").replace("«", "").replace("»", "").replace('"', "")
    return " ".join(s.split())


def _перевірити_iso_дату(val: Any, поле: str) -> str:
    s = str(val or "").strip()
    if not s:
        raise ValueError(f"Поле «{поле}» має бути непорожньою датою ISO (YYYY-MM-DD).")
    date_part = s[:10]
    try:
        dt = _дт.date.fromisoformat(date_part)
    except ValueError as exc:
        raise ValueError(f"Некоректний формат дати у полі «{поле}»: {val!r} (очікується YYYY-MM-DD).") from exc
    if dt.year < 1990 or dt.year > 2100:
        raise ValueError(f"Рік у полі «{поле}» поза розумними межами: {dt.year}.")
    return s if ("T" in s and len(s) > 10) else dt.isoformat()


def _парсити_дату_опційно(val: Any) -> _дт.date | None:
    if isinstance(val, _дт.datetime):
        return val.date()
    if isinstance(val, _дт.date):
        return val
    s = str(val or "").strip()
    if not s:
        return None
    m_iso = re.match(r"^(\d{4})-(\d{2})-(\d{2})", s)
    if m_iso:
        try:
            return _дт.date(int(m_iso.group(1)), int(m_iso.group(2)), int(m_iso.group(3)))
        except ValueError:
            return None
    m_ua = re.match(r"^(\d{2})\.(\d{2})\.(\d{4})$", s)
    if m_ua:
        try:
            return _дт.date(int(m_ua.group(3)), int(m_ua.group(2)), int(m_ua.group(1)))
        except ValueError:
            return None
    return None


def _обраний_варіант(stage_obj: Any) -> dict[str, Any]:
    if not isinstance(stage_obj, dict):
        return {}
    vs = stage_obj.get("варіанти")
    if isinstance(vs, list) and vs and isinstance(vs[0], dict):
        return vs[0]
    return stage_obj


def _чи_sdhi(ais: list[str], moas: list[str]) -> bool:
    blob = " ".join([*(str(a) for a in ais), *(str(m) for m in moas)]).lower()
    return any(mk in blob for mk in _SDHI_МАРКЕРИ)


def _чи_заборонено_імі(тексти: list[str], заборонені_маркери: tuple[str, ...] | list[str]) -> list[str]:
    found: list[str] = []
    blob = " | ".join(str(x or "").lower() for x in тексти)
    for m in заборонені_маркери or ():
        ml = str(m or "").strip().lower()
        if ml and ml in blob and ml not in found:
            found.append(ml)
    return found


def витягти_планові_завдання(
    результати_етапів: dict[str, Any],
    *,
    organization_id: str,
    field_id: str,
    season: int,
    snapshot_sha256: str = "",
    area_ha: float | None = None,
) -> list[dict[str, Any]]:
    """Витягує детермінований список планових польових завдань із результатів S2..S6."""
    season_i = int(season)
    if not (МІН_СЕЗОН <= season_i <= МАКС_СЕЗОН):
        raise ValueError(f"Сезон {season_i} поза діапазоном {МІН_СЕЗОН}..{МАКС_СЕЗОН}.")
    area_ok = float(area_ha) if (isinstance(area_ha, (int, float)) and not isinstance(area_ha, bool) and float(area_ha) > 0) else None
    tasks: list[dict[str, Any]] = []

    def _base_task(step: str, local_id: str, **fields: Any) -> dict[str, Any]:
        return {
            "organization_id": str(organization_id),
            "field_id": str(field_id),
            "season": season_i,
            "step": step,
            "task_ref": f"{field_id}:{season_i}:{step}:{local_id}",
            "plan_approval_ref": f"{organization_id}:{season_i}:{step}",
            "snapshot_sha256": str(snapshot_sha256 or ""),
            "area_ha": area_ok,
            "режим": "база",
            "вапно": False,
            "діючі_речовини": [],
            "moa_codes": [],
            "phi_днів": None,
            **fields,
        }

    # S2 · Посів
    var_s2 = _обраний_варіант((результати_етапів or {}).get("посів"))
    dec_s2 = var_s2.get("рішення_етапу") if isinstance(var_s2.get("рішення_етапу"), dict) else {}
    if dec_s2 or var_s2:
        cultivar = dec_s2.get("сорт_гібрид") or dec_s2.get("сорт_кандидат_бд")
        seed_cost = _fnum(dec_s2.get("вартість_насіння_грн_га"))
        if seed_cost is None:
            seed_cost = _fnum(dec_s2.get("вартість_посіву_грн_га"))
        norm_plan = _fnum(dec_s2.get("норма_по_га"))
        norm_unit = (dec_s2.get("посівна_одиниця") if isinstance(dec_s2.get("посівна_одиниця"), str) and dec_s2.get("посівна_одиниця") else "п.о./га") if norm_plan is not None else "нас./га"
        if norm_plan is None:
            norm_plan = _fnum(dec_s2.get("норма_насінин_га"))
        tasks.append(_base_task(
            "посів",
            "sow_1",
            назва=f"Сівба: {dec_s2.get('культура') or 'культура не вказана'}",
            культура=dec_s2.get("культура"),
            продукт=cultivar,
            сорт_гібрид=cultivar,
            протруйник=dec_s2.get("протруйник"),
            дата_план=dec_s2.get("дата_сівби"),
            норма_план=norm_plan,
            одиниця=norm_unit,
            вартість_план_грн_га=round(seed_cost, 2) if seed_cost is not None else None,
        ))

    # S3 · Живлення
    var_s3 = _обраний_варіант((результати_етапів or {}).get("живлення"))
    dec_s3 = var_s3.get("рішення_етапу") if isinstance(var_s3.get("рішення_етапу"), dict) else {}
    s3_actions = [a for a in (var_s3.get("дії") or []) if isinstance(a, dict)]
    for i, a3 in enumerate(s3_actions, start=1):
        is_lime = bool(
            a3.get("спосіб_внесення") == "liming"
            or a3.get("етап_сезону") == "осінь_меліорація"
            or "вапн" in str(a3.get("добриво") or a3.get("тип") or "").lower()
        )
        prod_nm = a3.get("добриво") or a3.get("продукт") or a3.get("назва") or ("Вапно" if is_lime else f"Добриво {i}")
        cost_f = _fnum(a3.get("вартість_добрива_грн_га"))
        if cost_f is None:
            cost_f = _fnum(a3.get("вартість_грн_га"))
        n_val = _fnum(a3.get("N_кг_га")) if _fnum(a3.get("N_кг_га")) is not None else _fnum(a3.get("n_кг_га"))
        p_val = _fnum(a3.get("P2O5_кг_га")) if _fnum(a3.get("P2O5_кг_га")) is not None else _fnum(a3.get("p2o5_кг_га"))
        k_val = _fnum(a3.get("K2O_кг_га")) if _fnum(a3.get("K2O_кг_га")) is not None else _fnum(a3.get("k2o_кг_га"))
        norm_f = _fnum(a3.get("норма_кг_га"))
        if norm_f is None:
            norm_f = _fnum(a3.get("доза_фіз_т_га"))
            unit_f = "т/га" if norm_f is not None else "кг/га"
        else:
            unit_f = "кг/га"
        tasks.append(_base_task(
            "живлення",
            f"fert_{i}",
            назва=f"{'Вапнування' if is_lime else 'Внесення добрива'}: {prod_nm}",
            культура=dec_s3.get("культура") or dec_s2.get("культура"),
            продукт=prod_nm,
            етап_сезону=a3.get("етап_сезону"),
            вапно=is_lime,
            дата_план=a3.get("дата_план"),
            норма_план=norm_f,
            одиниця=unit_f,
            n_кг_га=n_val,
            p2o5_кг_га=p_val,
            k2o_кг_га=k_val,
            вартість_план_грн_га=round(cost_f, 2) if cost_f is not None else None,
        ))

    # S4 · Захист (5 стокових заходів)
    var_s4 = _обраний_варіант((результати_етапів or {}).get("захист"))
    dec_s4 = var_s4.get("рішення_етапу") if isinstance(var_s4.get("рішення_етапу"), dict) else {}
    insights_by_id = {
        str(ins.get("захід_ід")): ins.get("умова")
        for ins in (dec_s4.get("інсайти_для_виконання") or [])
        if isinstance(ins, dict) and ins.get("захід_ід")
    }
    for z in (dec_s4.get("заходи_5") or []):
        if not isinstance(z, dict) or not z.get("діючі_речовини"):
            continue
        zid = str(z.get("id") or f"p{z.get('num') or 0}")
        dr_list = [d for d in (z.get("діючі_речовини") or []) if isinstance(d, dict)]
        ai_names = [str(d.get("назва") or "") for d in dr_list if d.get("назва")]
        moas = sorted({str(m).upper() for d in dr_list for m in (d.get("moa_codes") or []) if m})
        top_prod = z.get("обраний_препарат") if isinstance(z.get("обраний_препарат"), dict) else None
        prod_nm = (top_prod.get("назва") if top_prod else None) or " + ".join(ai_names)
        cost_p = _fnum(z.get("вартість_грн_га"))
        режим_z = "резерв" if str(z.get("режим") or "").lower() == "резерв" else "база"
        tasks.append(_base_task(
            "захист",
            zid,
            назва=str(z.get("title") or f"Захист {zid}"),
            bbch=z.get("bbch"),
            культура=dec_s4.get("культура") or dec_s2.get("культура"),
            режим=режим_z,
            продукт=prod_nm,
            діючі_речовини=ai_names,
            moa_codes=moas,
            дата_план=z.get("дата_план"),
            норма_план=_fnum(z.get("норма")),
            одиниця=str(z.get("одиниця") or "л/га"),
            phi_днів=int(z["phi_днів"]) if _fnum(z.get("phi_днів")) is not None else None,
            вартість_план_грн_га=round(cost_p, 2) if cost_p is not None else None,
            умова_обстеження=insights_by_id.get(zid),
        ))

    # S5 · Обробіток
    var_s5 = _обраний_варіант((результати_етапів or {}).get("обробіток"))
    dec_s5 = var_s5.get("рішення_етапу") if isinstance(var_s5.get("рішення_етапу"), dict) else {}
    s5_actions = [a for a in (var_s5.get("дії") or []) if isinstance(a, dict)]
    for i, a5 in enumerate(s5_actions, start=1):
        op_nm = a5.get("операція") or a5.get("назва") or a5.get("тип") or f"Обробіток {i}"
        cost_t = _fnum(a5.get("вартість_грн_га"))
        if cost_t is None and i == 1:
            cost_t = _fnum(dec_s5.get("вартість_грн_га"))
        tasks.append(_base_task(
            "обробіток",
            f"till_{i}",
            назва=str(op_nm),
            культура=dec_s5.get("культура") or dec_s2.get("культура"),
            продукт=str(op_nm),
            дата_план=a5.get("дата_план"),
            норма_план=_fnum(a5.get("глибина_см")),
            одиниця="см" if _fnum(a5.get("глибина_см")) is not None else None,
            вартість_план_грн_га=round(cost_t, 2) if cost_t is not None else None,
        ))

    # S6 · Збирання
    var_s6 = _обраний_варіант((результати_етапів or {}).get("збирання"))
    dec_s6 = var_s6.get("рішення_етапу") if isinstance(var_s6.get("рішення_етапу"), dict) else {}
    if dec_s6 or var_s6:
        harv_date = dec_s6.get("дата_збирання") or dec_s6.get("очікувана_дата_збирання") or dec_s6.get("вікно_від")
        harv_cost = _fnum(dec_s6.get("вартість_збирання_грн_га"))
        tasks.append(_base_task(
            "збирання",
            "harv_1",
            назва=f"Збирання врожаю: {dec_s6.get('культура') or dec_s2.get('культура') or 'культура не вказана'}",
            культура=dec_s6.get("культура") or dec_s2.get("культура"),
            дата_план=harv_date,
            phi_днів=int(dec_s4["phi_макс_днів"]) if _fnum(dec_s4.get("phi_макс_днів")) is not None else None,
            вартість_план_грн_га=round(harv_cost, 2) if harv_cost is not None else None,
        ))

    return tasks


def зафіксувати_факт_виконання(
    task: dict[str, Any],
    *,
    status: str,
    date_event: str,
    fact: dict[str, Any] | None = None,
    source: str = "клік",
    date_known: str | None = None,
    notes: str | None = None,
    заборонені_маркери: tuple[str, ...] = ТИПОВІ_ЗАБОРОНЕНІ_МАРКЕРИ,
) -> dict[str, Any]:
    """Валідує й формує запис `plan_execution_log` з точним розрахунком відхилень і тривог."""
    if status not in ДОПУСТИМІ_СТАТУСИ:
        raise ValueError(f"Недопустимий статус «{status}». Дозволено: {ДОПУСТИМІ_СТАТУСИ}.")
    if source not in ДОПУСТИМІ_ДЖЕРЕЛА:
        raise ValueError(f"Недопустиме джерело «{source}». Дозволено: {ДОПУСТИМІ_ДЖЕРЕЛА}.")
    step = str(task.get("step") or "")
    if step not in ДОПУСТИМІ_КРОКИ:
        raise ValueError(f"Недопустимий крок «{step}». Дозволено: {ДОПУСТИМІ_КРОКИ}.")
    season_i = int(task.get("season") or 0)
    if not (МІН_СЕЗОН <= season_i <= МАКС_СЕЗОН):
        raise ValueError(f"Сезон {season_i} поза межами {МІН_СЕЗОН}..{МАКС_СЕЗОН}.")

    ev_iso = _перевірити_iso_дату(date_event, "date_event")
    dk_raw = date_known if date_known is not None else _дт.datetime.now(_дт.timezone.utc).date().isoformat()
    dk_iso = _перевірити_iso_дату(dk_raw, "date_known")

    raw_fact = dict(fact or {})
    area_fact = _fnum(raw_fact.get("площа_факт_га"))
    if area_fact is None:
        area_fact = _fnum(task.get("area_ha"))
    cost_fact_ha = _fnum(raw_fact.get("вартість_факт_грн_га"))
    cost_fact_total = _fnum(raw_fact.get("вартість_факт_грн"))
    if cost_fact_ha is None and cost_fact_total is not None and area_fact is not None and area_fact > 0:
        cost_fact_ha = round(cost_fact_total / area_fact, 2)
    if cost_fact_total is None and cost_fact_ha is not None and area_fact is not None and area_fact > 0:
        cost_fact_total = round(cost_fact_ha * area_fact, 2)

    norm_fact = _fnum(raw_fact.get("норма_факт"))
    if norm_fact is None and status == "за_планом":
        norm_fact = _fnum(task.get("норма_план"))

    prod_fact = raw_fact.get("продукт") or (task.get("продукт") if status == "за_планом" else None)
    ais_fact = list(raw_fact.get("діючі_речовини") or (task.get("діючі_речовини") if status == "за_планом" else []) or [])
    moas_fact = sorted({str(m).upper() for m in (raw_fact.get("moa_codes") or (task.get("moa_codes") if status == "за_планом" else []) or []) if m})
    phi_fact = int(_fnum(raw_fact.get("phi_днів"))) if _fnum(raw_fact.get("phi_днів")) is not None else (
        int(task["phi_днів"]) if (_fnum(task.get("phi_днів")) is not None and status == "за_планом") else None
    )

    fact_norm = {
        "продукт": prod_fact,
        "діючі_речовини": ais_fact,
        "moa_codes": moas_fact,
        "норма_факт": norm_fact,
        "одиниця": raw_fact.get("одиниця") or task.get("одиниця"),
        "площа_факт_га": area_fact,
        "вартість_факт_грн_га": round(cost_fact_ha, 2) if cost_fact_ha is not None else None,
        "вартість_факт_грн": round(cost_fact_total, 2) if cost_fact_total is not None else None,
        "phi_днів": phi_fact,
        "культура_факт": raw_fact.get("культура_факт"),
        "обстеження_поля": raw_fact.get("обстеження_поля"),
        "n_кг_га_факт": _fnum(raw_fact.get("n_кг_га_факт")),
        "p2o5_кг_га_факт": _fnum(raw_fact.get("p2o5_кг_га_факт")),
        "k2o_кг_га_факт": _fnum(raw_fact.get("k2o_кг_га_факт")),
    }

    # Розрахунок відхилень
    ev_dt = _парсити_дату_опційно(ev_iso)
    plan_dt = _парсити_дату_опційно(task.get("дата_план"))
    shift_days = (ev_dt - plan_dt).days if (ev_dt and plan_dt) else None

    norm_plan = _fnum(task.get("норма_план"))
    if status in ("не_виконано", "скасовано"):
        rate_delta = None
        rate_delta_pct = None
    elif norm_plan is not None and norm_fact is not None:
        rate_delta = round(norm_fact - norm_plan, 4)
        rate_delta_pct = round(100.0 * rate_delta / norm_plan, 1) if norm_plan > 0 else None
    else:
        rate_delta = None
        rate_delta_pct = None

    cost_plan_ha = _fnum(task.get("вартість_план_грн_га"))
    if status in ("не_виконано", "скасовано") and cost_plan_ha is not None:
        cost_delta_ha = round(-cost_plan_ha, 2)
    elif cost_plan_ha is not None and cost_fact_ha is not None:
        cost_delta_ha = round(cost_fact_ha - cost_plan_ha, 2)
    else:
        cost_delta_ha = None

    prod_plan_n = _норм_текст(task.get("продукт"))
    prod_fact_n = _норм_текст(prod_fact)
    material_changed = bool(status == "зі_змінами" and prod_plan_n and prod_fact_n and prod_plan_n != prod_fact_n)

    # Попередження
    alerts: list[dict[str, str]] = []
    if status in ("за_планом", "зі_змінами"):
        bad_imi = _чи_заборонено_імі([str(prod_fact or ""), *(str(a) for a in ais_fact)], заборонені_маркери)
        if bad_imi:
            alerts.append({
                "код": "ВЛ-ЗАХИСТ-ЗАБОРОНА-ІМІ",
                "рівень": "критичний",
                "текст": f"Зафіксовано заборонену Власником групу IMI ({', '.join(bad_imi)}) у фактичній операції «{task.get('task_ref')}»!",
            })
        if rate_delta_pct is not None and abs(rate_delta_pct) > 15.0:
            alerts.append({
                "код": "ДОЗА_ВІДХИЛЕННЯ",
                "рівень": "високий",
                "текст": f"Фактична норма відхиляється від плану на {rate_delta_pct:+.1f}% ({norm_plan} → {norm_fact} {fact_norm['одиниця'] or ''}).".strip(),
            })
        if shift_days is not None and abs(shift_days) >= 10:
            alerts.append({
                "код": "ЗАТРИМКА_СТРОКУ",
                "рівень": "середній",
                "текст": f"Зсув строку виконання становить {shift_days:+d} діб відносно плану ({task.get('дата_план')} → {ev_iso[:10]}).",
            })

    return {
        "organization_id": str(task.get("organization_id") or ""),
        "season": season_i,
        "field_id": str(task.get("field_id") or ""),
        "plan_approval_ref": str(task.get("plan_approval_ref") or f"{task.get('organization_id')}:{season_i}:{step}"),
        "snapshot_sha256": str(task.get("snapshot_sha256") or ""),
        "step": step,
        "task_ref": str(task.get("task_ref") or ""),
        "status": status,
        "fact": fact_norm,
        "date_event": ev_iso,
        "date_known": dk_iso,
        "source": source,
        "notes": notes,
        "відхилення": {
            "зсув_днів": shift_days,
            "дельта_норми": rate_delta,
            "дельта_норми_відс": rate_delta_pct,
            "дельта_вартості_грн_га": cost_delta_ha,
            "заміна_матеріалу": material_changed,
        },
        "попередження": alerts,
    }


def _визначити_крок_з_тексту(step_raw: Any, op_raw: Any) -> str | None:
    low_s = _норм_текст(step_raw)
    if low_s in ДОПУСТИМІ_КРОКИ:
        return low_s
    blob = f"{low_s} {_норм_текст(op_raw)}"
    if any(w in blob for w in ("сівб", "посів", "висів", "sow")):
        return "посів"
    if any(w in blob for w in ("живлен", "добрив", "піджив", "вапн", "fert", "lime")):
        return "живлення"
    if any(w in blob for w in ("захист", "догляд", "обприск", "гербіц", "фунгіц", "інсект", "десик", "ззр", "spray", "care")):
        return "захист"
    if any(w in blob for w in ("обробіт", "оранк", "диск", "культив", "глибокорозп", "борон", "лущ", "till")):
        return "обробіток"
    if any(w in blob for w in ("збиран", "обмолот", "жнива", "harv")):
        return "збирання"
    return None


def _нормалізувати_статус_excel(val: Any) -> str:
    low = _норм_текст(val)
    if low in ДОПУСТИМІ_СТАТУСИ:
        return low
    if any(w in low for w in ("змін", "замін", "відхил", "chang")):
        return "зі_змінами"
    if any(w in low for w in ("не викон", "пропущ", "невикон", "miss")):
        return "не_виконано"
    if any(w in low for w in ("скасов", "відмін", "cancel")):
        return "скасовано"
    return "за_планом"


def _зіставити_заголовки(headers: list[Any]) -> dict[str, int]:
    # Точні синоніми з КОЛОНКИ_ФОРМИ_САЙТУ_FieldFactor.csv (аркуші «Роботи», «Матеріали», «Поля та роки») + вільні журнали
    excluded_exact: set[str] = {
        "точність дати", "приблизна дата", "значення дати", "норма / всього",
        "джерело площі", "рік джерела площі", "первинні реквізити роботи json",
        "первинні реквізити матеріалу json", "походження копії json", "первинний склад json",
        "різниця, га", "різниця, %",
    }
    aliases: dict[str, tuple[str, ...]] = {
        "field": ("поле", "назва поля", "field_name", "field"),
        "field_id": ("id поля", "field_id", "ід поля"),
        "crop": ("культура", "crop"),
        "year": ("рік", "сезон", "year", "season"),
        "date": ("дата / початок", "дата", "дата операції", "date_event", "date"),
        "date_end": ("дата завершення роботи", "кінець періоду"),
        "step": ("розділ", "крок", "етап", "блок", "step"),
        "op": ("робота", "операція", "назва операції", "тип операції догляду", "task_name", "operation"),
        "task_ref": ("id роботи", "task_ref", "код завдання", "ід завдання"),
        "product": ("препарат / добриво", "сорт / гібрид", "препарат", "добриво", "сорт", "гібрид", "матеріал", "продукт", "product"),
        "rate": ("кількість", "норма висіву", "норма", "доза", "rate"),
        "unit": ("одиниця продукту", "одиниця висіву", "одиниця врожайності", "одиниця", "од.", "unit"),
        "area": ("площа, га", "площа поля, га", "площа га", "площа", "area_ha", "area"),
        "cost_ha": ("вартість грн/га", "ціна грн/га", "витрати грн/га", "дизпаливо: попередня вартість, грн/га", "cost_uah_ha"),
        "yield_t_ha": ("залікова врожайність", "урожайність", "yield"),
        "fuel_l_ha": ("дизпаливо, л/га", "пальне, л/га"),
        "wage_ha": ("оплата праці за вибраною технікою, грн/га", "оплата праці, грн/га"),
        "aggregate": ("агрегат", "техніка"),
        "depth_cm": ("глибина обробітку, см", "глибина сівби, см"),
        "row_spacing_cm": ("міжряддя, см",),
        "app_way": ("спосіб внесення",),
        "before_after_sow": ("до / після сівби",),
        "water_l_ha": ("вода, л/га",),
        "fao": ("фао",),
        "mtn_g": ("маса 1000 насінин, г",),
        "n_kg_ha": ("внесено n, кг/га",),
        "p2o5_kg_ha": ("внесено p₂o₅, кг/га", "внесено p2o5, кг/га"),
        "k2o_kg_ha": ("внесено k₂o, кг/га", "внесено k2o, кг/га"),
        "mgo_kg_ha": ("внесено mgo, кг/га",),
        "s_kg_ha": ("внесено s, кг/га",),
        "status": ("статус", "status"),
        "notes": ("примітка", "примітка до препарату", "коментар", "notes"),
    }
    col_map: dict[str, int] = {}
    # 1-й прохід: точні збіги (мають пріоритет над підрядками)
    for idx, h in enumerate(headers):
        hn = _норм_текст(h)
        if not hn or hn in excluded_exact:
            continue
        for key, als in aliases.items():
            if key not in col_map and hn in als:
                col_map[key] = idx
                break
    # 2-й прохід: м'який підрядковий збіг (лише для нерозпізнаних колонок)
    for idx, h in enumerate(headers):
        hn = _норм_текст(h)
        if not hn or hn in excluded_exact or idx in col_map.values():
            continue
        for key, als in aliases.items():
            if key not in col_map and any(len(a) >= 4 and a in hn for a in als):
                col_map[key] = idx
                break
    return col_map


_ПОРОГИ_ВРОЖАЙНОСТІ_Т_ГА: tuple[tuple[tuple[str, ...], float, float | None], ...] = (
    (("кукурудз", "corn", "maize"), 16.0, 1.5),
    (("пшениц", "ячмін", "тритикал", "wheat", "barley", "triticale"), 12.0, 1.0),
    (("овес", "вівс", "жито", "жит", "oat", "rye"), 8.0, 1.0),
    (("соняшник", "соя", "сої", "ріпак", "горох", "гречк", "просо", "проса", "льон", "sunflower", "soy", "rapeseed", "canola", "pea", "buckwheat", "millet", "flax"), 5.5, 1.0),
    (("буряк", "картопл", "beet", "potato"), 120.0, None),
)
_МАКС_ВРОЖАЙНІСТЬ_ІНШІ_Т_ГА = 20.0

_УКР_ТРАНСЛІТ: dict[str, str] = {
    "а": "a", "б": "b", "в": "v", "г": "h", "ґ": "g", "д": "d", "е": "e", "є": "ie",
    "ж": "zh", "з": "z", "и": "y", "і": "i", "ї": "i", "й": "i", "к": "k", "л": "l",
    "м": "m", "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u",
    "ф": "f", "х": "kh", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "shch", "ь": "", "ю": "iu",
    "я": "ia", "ё": "yo", "ы": "y", "э": "e", "ъ": "",
    "А": "A", "Б": "B", "В": "V", "Г": "H", "Ґ": "G", "Д": "D", "Е": "E", "Є": "Ye",
    "Ж": "Zh", "З": "Z", "И": "Y", "І": "I", "Ї": "Yi", "Й": "Y", "К": "K", "Л": "L",
    "М": "M", "Н": "N", "О": "O", "П": "P", "Р": "R", "С": "S", "Т": "T", "У": "U",
    "Ф": "F", "Х": "Kh", "Ц": "Ts", "Ч": "Ch", "Ш": "Sh", "Щ": "Shch", "Ь": "", "Ю": "Yu",
    "Я": "Ya", "Ё": "Yo", "Ы": "Y", "Э": "E", "Ъ": "",
}
_VALID_FIELD_ID_RE = re.compile(r"^[A-Za-z0-9_.:-]{1,150}$")


def нормалізувати_врожайність_за_культурою(
    значення: Any,
    культура: str | None,
    *,
    заголовок_одиниці: str | None = None,
) -> dict[str, Any]:
    """Визначає одиницю врожайності (т/га або ц/га→т/га) за культурою («думай, яка культура»).

    Порожні / нечислові значення дають `значення_т_га=None` (ніколи не підставляється `0`).
    Підозріло низькі значення лишаються як введені з міткою `підозріло_низька=True` і приміткою.
    """
    raw = _fnum(значення)
    if raw is None:
        return {
            "значення_т_га": None,
            "вихідне_значення": None,
            "визначена_одиниця": None,
            "підозріло_низька": False,
            "примітка": None,
        }
    if raw < 0:
        return {
            "значення_т_га": None,
            "вихідне_значення": raw,
            "визначена_одиниця": None,
            "підозріло_низька": False,
            "примітка": f"Від'ємна врожайність {raw} відхилена (очікується ≥ 0).",
        }

    crop_n = _норм_текст(культура)
    max_t_ha = _МАКС_ВРОЖАЙНІСТЬ_ІНШІ_Т_ГА
    min_t_ha: float | None = None
    for markers, mx, mn in _ПОРОГИ_ВРОЖАЙНОСТІ_Т_ГА:
        if crop_n and any(m in crop_n for m in markers):
            max_t_ha = mx
            min_t_ha = mn
            break

    hdr_n = _норм_текст(заголовок_одиниці)
    hdr_says_c = ("ц/га" in hdr_n) or ("цнт" in hdr_n) or ("centner" in hdr_n) or ("q/ha" in hdr_n)

    notes_parts: list[str] = []
    if raw > max_t_ha:
        val_t = round(raw / 10.0, 4)
        det_unit = "ц/га→т/га"
        crop_lbl = культура.strip() if isinstance(культура, str) and культура.strip() else "невідома культура"
        notes_parts.append(
            f"Врожайність {raw:g} > {max_t_ha:g} т/га для «{crop_lbl}» → розпізнано як ц/га, переведено в {val_t:g} т/га."
        )
    else:
        val_t = round(raw, 4)
        det_unit = "т/га"
        if hdr_says_c:
            crop_lbl = культура.strip() if isinstance(культура, str) and культура.strip() else "невідома культура"
            notes_parts.append(
                f"Заголовок вказує ц/га, але значення {raw:g} ≤ {max_t_ha:g} для «{crop_lbl}» — лишено як {val_t:g} т/га."
            )

    low_flag = False
    if min_t_ha is not None and val_t < min_t_ha:
        low_flag = True
        crop_lbl = культура.strip() if isinstance(культура, str) and культура.strip() else "культура"
        notes_parts.append(
            f"Підозріло низька врожайність для «{crop_lbl}» ({val_t:g} т/га < {min_t_ha:g} т/га) — збережено як введено."
        )

    return {
        "значення_т_га": val_t,
        "вихідне_значення": raw,
        "визначена_одиниця": det_unit,
        "підозріло_низька": low_flag,
        "примітка": "; ".join(notes_parts) if notes_parts else None,
    }


def нормалізувати_field_id_ascii(raw_id: Any, *, prefix: str = "F") -> str:
    """Повертає ASCII `field_id`, сумісний з `private.valid_intake_payload` (`^[A-Za-z0-9_.:-]{1,150}$`)."""
    raw = str(raw_id if raw_id is not None else "").strip()
    if raw and _VALID_FIELD_ID_RE.match(raw):
        return raw
    trans = "".join(_УКР_ТРАНСЛІТ.get(ch, ch) for ch in raw)
    cleaned = re.sub(r"[^A-Za-z0-9_.:-]+", "-", trans)
    cleaned = re.sub(r"-{2,}", "-", cleaned).strip("-_.")
    if not cleaned:
        pfx = re.sub(r"[^A-Za-z0-9_.:-]+", "-", str(prefix or "F")).strip("-_.") or "F"
        cleaned = f"{pfx}-unknown"
    if len(cleaned) > 150:
        cleaned = cleaned[:150].rstrip("-_.")
        if not cleaned:
            cleaned = "F-unknown"
    return cleaned


def розібрати_журнал_операцій_excel(
    шлях_або_потік: str | pathlib.Path | bytes,
    *,
    organization_id: str,
    season: int,
    карта_полів: dict[str, str] | None = None,
    формат: str | None = None,
) -> dict[str, Any]:
    """Розбирає `.xlsx` (через `openpyxl`) або `.csv` журнал польових робіт у записи `source='excel'`."""
    season_i = int(season)
    if not (МІН_СЕЗОН <= season_i <= МАКС_СЕЗОН):
        raise ValueError(f"Сезон {season_i} поза межами {МІН_СЕЗОН}..{МАКС_СЕЗОН}.")

    fmt = str(формат or "").strip().lower().lstrip(".")
    if not fmt and isinstance(шлях_або_потік, (str, pathlib.Path)):
        fmt = pathlib.Path(шлях_або_потік).suffix.lower().lstrip(".")
    if fmt not in ("xlsx", "csv"):
        if isinstance(шлях_або_потік, (bytes, bytearray)) and bytes(шлях_або_потік[:2]) == b"PK":
            fmt = "xlsx"
        else:
            fmt = "csv"

    sheet_name: str | None = None
    raw_rows: list[list[Any]] = []
    crop_by_field_year: dict[tuple[str, int], str] = {}
    crop_by_field: dict[str, str] = {}
    if fmt == "xlsx":
        import openpyxl  # noqa: PLC0415

        wb_src: Any = io.BytesIO(шлях_або_потік) if isinstance(шлях_або_потік, (bytes, bytearray)) else str(шлях_або_потік)
        wb = openpyxl.load_workbook(wb_src, data_only=True, read_only=True)
        try:
            preferred = ("польові роботи", "роботи", "журнал", "виконання", "operations")
            chosen_ws = wb.sheetnames[0]
            for pref in preferred:
                hit = next((sn for sn in wb.sheetnames if pref == sn.strip().lower() or pref in sn.strip().lower()), None)
                if hit is not None:
                    chosen_ws = hit
                    break
            sheet_name = chosen_ws
            ws = wb[chosen_ws]
            for r in ws.iter_rows(values_only=True):
                raw_rows.append(list(r))
            # Підтягуємо культуру з аркуша «Поля та роки», якщо її немає в рядку роботи
            fy_ws_name = next(
                (sn for sn in wb.sheetnames if "поля" in sn.strip().lower() and "рок" in sn.strip().lower()),
                None,
            )
            if fy_ws_name and fy_ws_name != chosen_ws:
                fy_rows = [list(r) for r in wb[fy_ws_name].iter_rows(values_only=True)]
                if fy_rows:
                    f_map = _зіставити_заголовки(fy_rows[0])
                    c_crop_i = f_map.get("crop")
                    if c_crop_i is not None:
                        c_fid_i = f_map.get("field_id")
                        c_fld_i = f_map.get("field")
                        c_yr_i = f_map.get("year")
                        for fr in fy_rows[1:]:
                            crop_val = str(fr[c_crop_i] or "").strip() if c_crop_i < len(fr) else ""
                            if not crop_val:
                                continue
                            yr_num: int | None = None
                            if c_yr_i is not None and c_yr_i < len(fr):
                                y_f = _fnum(fr[c_yr_i])
                                if y_f is not None:
                                    yr_num = int(y_f)
                            keys_norm: list[str] = []
                            if c_fid_i is not None and c_fid_i < len(fr):
                                k1 = _норм_текст(fr[c_fid_i])
                                if k1:
                                    keys_norm.append(k1)
                            if c_fld_i is not None and c_fld_i < len(fr):
                                k2 = _норм_текст(fr[c_fld_i])
                                if k2:
                                    keys_norm.append(k2)
                            for kn in keys_norm:
                                crop_by_field[kn] = crop_val
                                if yr_num is not None:
                                    crop_by_field_year[(kn, yr_num)] = crop_val
            # Якщо це багатоаркушевий експорт форми сайту («Роботи» + «Матеріали»), підтягуємо матеріали по «ID роботи»
            mat_ws_name = next((sn for sn in wb.sheetnames if "матеріал" in sn.strip().lower()), None)
            mat_by_work_id: dict[str, list[dict[str, Any]]] = {}
            if mat_ws_name and mat_ws_name != chosen_ws:
                mat_rows = [list(r) for r in wb[mat_ws_name].iter_rows(values_only=True)]
                if mat_rows:
                    m_map = _зіставити_заголовки(mat_rows[0])
                    m_wid = m_map.get("task_ref")
                    if m_wid is not None:
                        for mr in mat_rows[1:]:
                            wid = str(mr[m_wid] or "").strip() if m_wid < len(mr) else ""
                            if not wid:
                                continue
                            def _mc(k: str) -> Any:
                                j = m_map.get(k)
                                return mr[j] if (j is not None and j < len(mr)) else None
                            mat_by_work_id.setdefault(wid, []).append({
                                "продукт": str(_mc("product") or "").strip() or None,
                                "норма": _fnum(_mc("rate")),
                                "одиниця": str(_mc("unit") or "").strip() or None,
                                "n_кг_га": _fnum(_mc("n_kg_ha")),
                                "p2o5_кг_га": _fnum(_mc("p2o5_kg_ha")),
                                "k2o_кг_га": _fnum(_mc("k2o_kg_ha")),
                                "mgo_кг_га": _fnum(_mc("mgo_kg_ha")),
                                "s_кг_га": _fnum(_mc("s_kg_ha")),
                                "примітка": str(_mc("notes") or "").strip() or None,
                            })
        finally:
            wb.close()
    else:
        mat_by_work_id = {}
        if isinstance(шлях_або_потік, (bytes, bytearray)):
            text = bytes(шлях_або_потік).decode("utf-8-sig")
        else:
            text = pathlib.Path(шлях_або_потік).read_text(encoding="utf-8-sig")
        first_line = text.splitlines()[0] if text.splitlines() else ""
        delim = ";" if first_line.count(";") > first_line.count(",") else ","
        sheet_name = "csv"
        for r in csv.reader(io.StringIO(text), delimiter=delim):
            raw_rows.append(list(r))

    if not raw_rows:
        return {"записи": [], "кількість_розпізнано": 0, "помилки_рядків": [], "нерозпізнані_поля": [], "джерело": "excel", "аркуш": sheet_name}

    headers = raw_rows[0]
    cmap = _зіставити_заголовки(headers)
    yield_hdr_idx = cmap.get("yield_t_ha")
    yield_hdr_txt = str(headers[yield_hdr_idx] or "").strip() if (yield_hdr_idx is not None and yield_hdr_idx < len(headers)) else None
    norm_fmap = {_норм_текст(k): str(v) for k, v in (карта_полів or {}).items() if _норм_текст(k)}
    known_fids = set((карта_полів or {}).values())

    записи: list[dict[str, Any]] = []
    помилки: list[dict[str, Any]] = []
    нерозпізнані: set[str] = set()
    dk_now = _дт.datetime.now(_дт.timezone.utc).date().isoformat()

    def _cell(row: list[Any], key: str) -> Any:
        i = cmap.get(key)
        return row[i] if (i is not None and i < len(row)) else None

    for row_num, row in enumerate(raw_rows[1:], start=2):
        if not any(x is not None and str(x).strip() != "" for x in row):
            continue
        raw_field = str(_cell(row, "field") or "").strip()
        raw_field_id = str(_cell(row, "field_id") or "").strip()
        if not raw_field and not raw_field_id:
            помилки.append({"рядок": row_num, "причина": "порожня назва поля"})
            continue
        fid = norm_fmap.get(_норм_текст(raw_field)) if raw_field else None
        if fid is None and raw_field_id and (raw_field_id in known_fids or not карта_полів):
            fid = raw_field_id
        if fid is None and raw_field in known_fids:
            fid = raw_field
        if fid is None and not карта_полів:
            fid = raw_field or raw_field_id
        if fid is None:
            нерозпізнані.add(raw_field or raw_field_id)
            помилки.append({"рядок": row_num, "поле": raw_field or raw_field_id, "причина": "поле не знайдено у карта_полів"})
            continue

        dt_obj = _парсити_дату_опційно(_cell(row, "date")) or _парсити_дату_опційно(_cell(row, "date_end"))
        if dt_obj is None:
            помилки.append({"рядок": row_num, "поле": raw_field or raw_field_id, "причина": f"некоректна дата: {_cell(row, 'date')!r}"})
            continue

        op_txt = str(_cell(row, "op") or "").strip()
        step = _визначити_крок_з_тексту(_cell(row, "step"), op_txt)
        if step is None:
            помилки.append({"рядок": row_num, "поле": raw_field or raw_field_id, "причина": f"не вдалося визначити крок для операції {op_txt!r}"})
            continue

        status = _нормалізувати_статус_excel(_cell(row, "status"))
        work_id_raw = str(_cell(row, "task_ref") or "").strip()
        task_ref = work_id_raw or f"{fid}:{season_i}:{step}:excel_r{row_num}"
        linked_mats = mat_by_work_id.get(work_id_raw, []) if work_id_raw else []
        first_mat = linked_mats[0] if linked_mats else {}
        product = str(_cell(row, "product") or "").strip() or first_mat.get("продукт") or None
        rate_v = _fnum(_cell(row, "rate"))
        if rate_v is None:
            rate_v = first_mat.get("норма")
        unit_v = str(_cell(row, "unit") or "").strip() or first_mat.get("одиниця") or None
        area_v = _fnum(_cell(row, "area"))
        cost_ha = _fnum(_cell(row, "cost_ha"))
        notes_v = str(_cell(row, "notes") or "").strip() or first_mat.get("примітка") or None

        fact_dict: dict[str, Any] = {
            "продукт": product,
            "операція": op_txt or None,
            "норма_факт": rate_v,
            "одиниця": unit_v,
            "площа_факт_га": area_v,
            "вартість_факт_грн_га": round(cost_ha, 2) if cost_ha is not None else None,
        }
        # Врожайність: визначаємо одиницю (т/га або ц/га→т/га) за культурою («думай, яка культура»)
        raw_yield_cell = _cell(row, "yield_t_ha")
        if raw_yield_cell is not None and str(raw_yield_cell).strip() != "":
            row_crop = str(_cell(row, "crop") or "").strip() or None
            if not row_crop:
                for cand_k in (_норм_текст(raw_field_id), _норм_текст(raw_field), _норм_текст(fid)):
                    if not cand_k:
                        continue
                    row_crop = crop_by_field_year.get((cand_k, dt_obj.year)) or crop_by_field.get(cand_k)
                    if row_crop:
                        break
            y_norm = нормалізувати_врожайність_за_культурою(
                raw_yield_cell,
                row_crop,
                заголовок_одиниці=yield_hdr_txt,
            )
            if y_norm["значення_т_га"] is not None:
                fact_dict["урожайність_т_га"] = y_norm["значення_т_га"]
                fact_dict["урожайність_одиниця_джерело"] = y_norm["визначена_одиниця"]
                if y_norm["підозріло_низька"]:
                    fact_dict["урожайність_підозріло_низька"] = True
            if y_norm["примітка"]:
                notes_v = f"{notes_v}; {y_norm['примітка']}" if notes_v else y_norm["примітка"]

        # Додаткові фактичні реквізити з форми історії сайту (лише якщо заповнені — нуль вигаданих нулів)
        for fk, ck in (
            ("дизпаливо_л_га", "fuel_l_ha"),
            ("оплата_праці_грн_га", "wage_ha"),
            ("глибина_см", "depth_cm"),
            ("міжряддя_см", "row_spacing_cm"),
            ("вода_л_га", "water_l_ha"),
            ("фао", "fao"),
            ("мтн_г", "mtn_g"),
            ("n_кг_га", "n_kg_ha"),
            ("p2o5_кг_га", "p2o5_kg_ha"),
            ("k2o_кг_га", "k2o_kg_ha"),
            ("mgo_кг_га", "mgo_kg_ha"),
            ("s_кг_га", "s_kg_ha"),
        ):
            val_num = _fnum(_cell(row, ck))
            if val_num is None and fk in first_mat:
                val_num = first_mat.get(fk)
            if val_num is not None:
                fact_dict[fk] = val_num
        agg_txt = str(_cell(row, "aggregate") or "").strip()
        if agg_txt:
            fact_dict["агрегат"] = agg_txt
        for tk, ck in (("спосіб_внесення", "app_way"), ("до_після_сівби", "before_after_sow")):
            txt_v = str(_cell(row, ck) or "").strip()
            if txt_v:
                fact_dict[tk] = txt_v
        if len(linked_mats) > 1:
            fact_dict["матеріали"] = linked_mats

        записи.append({
            "organization_id": str(organization_id),
            "season": season_i,
            "field_id": fid,
            "field_name_raw": raw_field or raw_field_id,
            "plan_approval_ref": f"{organization_id}:{season_i}:{step}",
            "snapshot_sha256": "",
            "step": step,
            "task_ref": task_ref,
            "status": status,
            "fact": fact_dict,
            "date_event": dt_obj.isoformat(),
            "date_known": dk_now,
            "source": "excel",
            "notes": notes_v,
        })

    return {
        "записи": записи,
        "кількість_розпізнано": len(записи),
        "помилки_рядків": помилки,
        "нерозпізнані_поля": sorted(нерозпізнані),
        "джерело": "excel",
        "аркуш": sheet_name,
    }


def звести_виконання_поля(
    планові_завдання: list[dict[str, Any]],
    факти_виконання: list[dict[str, Any]],
    *,
    field_id: str,
    season: int,
    area_ha: float | None = None,
    виручка_план_грн_га: float | None = None,
    sdhi_макс_сезон: int = 1,
) -> dict[str, Any]:
    """Зводить План ↔ Факт одного поля: прогрес, залишок бюджету, тригери перерахунку, пам'ять t+1."""
    area_ok = float(area_ha) if (isinstance(area_ha, (int, float)) and not isinstance(area_ha, bool) and float(area_ha) > 0) else None
    tasks_by_ref = {str(t["task_ref"]): t for t in планові_завдання if isinstance(t, dict) and t.get("task_ref")}

    # Останній факт для кожного task_ref за (date_known, date_event)
    latest_by_ref: dict[str, dict[str, Any]] = {}
    history_cnt: dict[str, int] = {}
    for rec in факти_виконання or []:
        if not isinstance(rec, dict) or not rec.get("task_ref"):
            continue
        tref = str(rec["task_ref"])
        history_cnt[tref] = history_cnt.get(tref, 0) + 1
        prev = latest_by_ref.get(tref)
        cur_key = (str(rec.get("date_known") or ""), str(rec.get("date_event") or ""))
        if prev is None or cur_key >= (str(prev.get("date_known") or ""), str(prev.get("date_event") or "")):
            latest_by_ref[tref] = rec

    cnt = {"за_планом": 0, "зі_змінами": 0, "не_виконано": 0, "скасовано": 0, "очікує_виконання": 0}
    total_base = 0
    total_reserve = 0
    done_base = 0

    plan_base_known = 0.0
    fact_base_known = 0.0
    fact_reserve_known = 0.0
    rem_plan_known = 0.0
    lime_plan_known = 0.0
    lime_fact_known = 0.0
    missing_prices: list[str] = []

    alerts: list[dict[str, str]] = []
    triggers: list[dict[str, Any]] = []
    seen_trig: set[str] = set()
    sdhi_exec_cnt = 0
    spray_phi_events: list[tuple[_дт.date, int, str]] = []
    actual_harvest_dt: _дт.date | None = None
    planned_harvest_dt: _дт.date | None = None

    used_varieties: list[str] = []
    used_products: list[str] = []
    used_ai_ids: list[str] = []
    obs_list: list[str] = []
    nutrients_n = 0.0
    nutrients_p = 0.0
    nutrients_k = 0.0
    actual_crop: str | None = None
    actual_sow_date: str | None = None

    def _add_trig(key: str, stages: list[str], reason: str, task_ref: str) -> None:
        if key not in seen_trig:
            seen_trig.add(key)
            triggers.append({"ціль_етапи": stages, "причина": reason, "task_ref": task_ref})

    рядки: list[dict[str, Any]] = []
    for tref, task in tasks_by_ref.items():
        is_reserve = task.get("режим") == "резерв"
        is_lime = bool(task.get("вапно"))
        step = str(task.get("step") or "")
        cost_plan = _fnum(task.get("вартість_план_грн_га"))
        if is_reserve:
            total_reserve += 1
        else:
            total_base += 1
            if is_lime and cost_plan is not None:
                lime_plan_known += cost_plan
            elif cost_plan is not None:
                plan_base_known += cost_plan

        if step == "збирання" and task.get("дата_план"):
            planned_harvest_dt = _парсити_дату_опційно(task.get("дата_план"))

        rec = latest_by_ref.get(tref)
        if rec is None:
            if not is_reserve:
                cnt["очікує_виконання"] += 1
                if not is_lime:
                    if cost_plan is not None:
                        rem_plan_known += cost_plan
                    else:
                        missing_prices.append(tref)
            рядки.append({
                "task_ref": tref, "step": step, "назва": task.get("назва"),
                "режим": task.get("режим"), "статус": "очікує",
                "вартість_план_грн_га": cost_plan, "вартість_факт_грн_га": None,
                "записів_історії": 0,
            })
            continue

        st = str(rec.get("status") or "за_планом")
        if st in cnt:
            cnt[st] += 1
        if not is_reserve and st in ("за_планом", "зі_змінами", "не_виконано", "скасовано"):
            done_base += 1

        fact_d = rec.get("fact") if isinstance(rec.get("fact"), dict) else {}
        cost_fact = _fnum(fact_d.get("вартість_факт_грн_га"))
        if st in ("за_планом", "зі_змінами"):
            if cost_fact is None and st == "за_планом":
                cost_fact = cost_plan
            if is_lime:
                if cost_fact is not None:
                    lime_fact_known += cost_fact
            elif is_reserve:
                if cost_fact is not None:
                    fact_reserve_known += cost_fact
                else:
                    missing_prices.append(tref)
            else:
                if cost_fact is not None:
                    fact_base_known += cost_fact
                else:
                    missing_prices.append(tref)

            # Накопичення пам'яті t+1 та перевірки
            if fact_d.get("продукт"):
                p_nm = str(fact_d["продукт"])
                if step == "посів":
                    if p_nm not in used_varieties:
                        used_varieties.append(p_nm)
                elif p_nm not in used_products:
                    used_products.append(p_nm)
            for ai in (fact_d.get("діючі_речовини") or []):
                if ai and str(ai) not in used_ai_ids:
                    used_ai_ids.append(str(ai))
            if fact_d.get("обстеження_поля"):
                obs_list.append(str(fact_d["обстеження_поля"]))
            if step == "посів":
                actual_sow_date = str(rec.get("date_event") or "")[:10]
                c_fact = fact_d.get("культура_факт")
                if c_fact:
                    actual_crop = str(c_fact)
                    if task.get("культура") and _норм_текст(c_fact) != _норм_текст(task.get("культура")):
                        _add_trig("crop_change", list(_БАЖАНИЙ_ПОРЯДОК_КРОКІВ) + ["ротація", "бюджет"], "зміна_культури_у_факті", tref)
                elif task.get("культура") and not actual_crop:
                    actual_crop = str(task["культура"])
            if step == "живлення":
                n_p = _fnum(task.get("n_кг_га"))
                n_f = _fnum(fact_d.get("n_кг_га_факт"))
                if n_f is None and n_p is not None and st == "за_планом":
                    n_f = n_p
                if n_f is not None:
                    nutrients_n += n_f
                if n_p is not None and n_f is not None and n_p > 0 and abs(n_f - n_p) / n_p >= 0.20:
                    _add_trig("n_delta", ["живлення", "захист", "бюджет"], "істотна_зміна_дози_азоту", tref)
                p_f = _fnum(fact_d.get("p2o5_кг_га_факт"))
                if p_f is None and st == "за_планом":
                    p_f = _fnum(task.get("p2o5_кг_га"))
                if p_f is not None:
                    nutrients_p += p_f
                k_f = _fnum(fact_d.get("k2o_кг_га_факт"))
                if k_f is None and st == "за_планом":
                    k_f = _fnum(task.get("k2o_кг_га"))
                if k_f is not None:
                    nutrients_k += k_f
            if step == "захист":
                ais_z = list(fact_d.get("діючі_речовини") or task.get("діючі_речовини") or [])
                moas_z = list(fact_d.get("moa_codes") or task.get("moa_codes") or [])
                if _чи_sdhi(ais_z, moas_z):
                    sdhi_exec_cnt += 1
                ev_dt = _парсити_дату_опційно(rec.get("date_event"))
                phi_v = _fnum(fact_d.get("phi_днів"))
                if phi_v is None:
                    phi_v = _fnum(task.get("phi_днів"))
                if ev_dt and phi_v is not None and phi_v > 0:
                    spray_phi_events.append((ev_dt, int(phi_v), tref))
                dev = rec.get("відхилення") if isinstance(rec.get("відхилення"), dict) else {}
                if is_reserve or dev.get("заміна_матеріалу"):
                    _add_trig("prot_change", ["захист", "збирання", "бюджет"], "зміна_схеми_захисту_у_факті", tref)
            if step == "збирання":
                actual_harvest_dt = _парсити_дату_опційно(rec.get("date_event"))
        elif is_reserve is False and st in ("не_виконано", "скасовано") and cost_plan is None and not is_lime:
            missing_prices.append(tref)

        for al in (rec.get("попередження") or []):
            if isinstance(al, dict):
                alerts.append(al)

        рядки.append({
            "task_ref": tref, "step": step, "назва": task.get("назва"),
            "режим": task.get("режим"), "статус": st, "date_event": rec.get("date_event"),
            "source": rec.get("source"),
            "вартість_план_грн_га": cost_plan, "вартість_факт_грн_га": cost_fact,
            "відхилення": rec.get("відхилення"),
            "записів_історії": history_cnt.get(tref, 1),
        })

    # Сезонні перевірки SDHI та PHI
    if sdhi_exec_cnt > int(sdhi_макс_сезон):
        alerts.append({
            "код": "ВЛ-ЗАХИСТ-SDHI-МАКС-СЕЗОН",
            "рівень": "критичний",
            "текст": f"Перевищено сезонний ліміт SDHI (FRAC:7): виконано {sdhi_exec_cnt}× > {sdhi_макс_сезон}×.",
        })
    ref_harv = actual_harvest_dt or planned_harvest_dt
    if ref_harv is not None:
        for sp_dt, phi_d, tref in spray_phi_events:
            gap = (ref_harv - sp_dt).days
            if gap < phi_d:
                alerts.append({
                    "код": "PHI_ПОРУШЕННЯ",
                    "рівень": "критичний",
                    "текст": f"Порушення строку очікування PHI у «{tref}»: між внесенням і збиранням {gap} дн. < {phi_d} дн.",
                })

    # Чесна фінансова арифметика
    has_missing = len(missing_prices) > 0
    fact_total_ha_known = round(fact_base_known + fact_reserve_known, 2)
    forecast_ha_known = round(fact_total_ha_known + rem_plan_known, 2)
    plan_base_ha = round(plan_base_known, 2) if not has_missing else None
    fact_ha = fact_total_ha_known if not has_missing else None
    rem_ha = round(rem_plan_known, 2) if not has_missing else None
    forecast_ha = forecast_ha_known if not has_missing else None
    delta_budget_ha = round(forecast_ha_known - plan_base_known, 2) if not has_missing else None
    rev_ha = _fnum(виручка_план_грн_га)
    recalc_margin_ha = (
        round(rev_ha - forecast_ha_known, 2)
        if (not has_missing and rev_ha is not None)
        else None
    )

    def _mul_area(v: float | None) -> float | None:
        return round(v * area_ok, 2) if (v is not None and area_ok is not None) else None

    progress_pct = round(100.0 * done_base / total_base, 1) if total_base > 0 else None
    return {
        "версія": ВЕРСІЯ_МОДУЛЯ,
        "field_id": str(field_id),
        "season": int(season),
        "area_ha": area_ok,
        "лічильники": {
            "усього_базових": total_base,
            "усього_резервних": total_reserve,
            **cnt,
            "прогрес_бази_відс": progress_pct,
        },
        "бюджет": {
            "статус_бюджету": "частковий (бракує цін)" if has_missing else "повний",
            "позицій_без_ціни": sorted(set(missing_prices)),
            "план_база_грн_га": plan_base_ha,
            "факт_на_дату_грн_га": fact_ha,
            "факт_резерв_грн_га": round(fact_reserve_known, 2),
            "залишок_плану_грн_га": rem_ha,
            "прогноз_підсумку_грн_га": forecast_ha,
            "відхилення_бюджету_грн_га": delta_budget_ha,
            "відомий_план_база_грн_га": round(plan_base_known, 2),
            "відомий_факт_грн_га": fact_total_ha_known,
            "відомий_залишок_плану_грн_га": round(rem_plan_known, 2),
            "виручка_план_грн_га": rev_ha,
            "перерахована_різниця_грн_га": recalc_margin_ha,
            "план_база_грн": _mul_area(plan_base_ha),
            "факт_на_дату_грн": _mul_area(fact_ha),
            "залишок_плану_грн": _mul_area(rem_ha),
            "прогноз_підсумку_грн": _mul_area(forecast_ha),
            "відхилення_бюджету_грн": _mul_area(delta_budget_ha),
            "відомий_факт_грн": _mul_area(fact_total_ha_known),
            "вапно_план_грн_га": round(lime_plan_known, 2),
            "вапно_факт_грн_га": round(lime_fact_known, 2),
            "вапно_окупність_рахується": False,
        },
        "sdhi_виконано": sdhi_exec_cnt,
        "попередження": alerts,
        "тригери_перерахунку_мозку": triggers,
        "накопичення_пам_яті_t1": {
            "actual_crop": actual_crop,
            "actual_sowing_date": actual_sow_date,
            "actual_harvest_date": actual_harvest_dt.isoformat() if actual_harvest_dt else None,
            "used_varieties": used_varieties,
            "used_products": used_products,
            "used_ai_ids": used_ai_ids,
            "applied_nutrients_kg_ha": {
                "N": round(nutrients_n, 2),
                "P2O5": round(nutrients_p, 2),
                "K2O": round(nutrients_k, 2),
            },
            "field_observations": obs_list,
        },
        "рядки": рядки,
    }


def звести_виконання_господарства(зведення_полів: list[dict[str, Any]]) -> dict[str, Any]:
    """Агрегує План ↔ Факт по господарству; поля без контуру виносяться окремо (`DEC-129 п. 3`)."""
    included: list[dict[str, Any]] = []
    no_contour: list[dict[str, Any]] = []
    all_alerts: list[dict[str, Any]] = []

    for f in зведення_полів or []:
        if not isinstance(f, dict):
            continue
        ar = _fnum(f.get("area_ha"))
        if ar is None or ar <= 0:
            no_contour.append({
                "field_id": f.get("field_id"),
                "причина": "немає_контуру_або_площі",
            })
            continue
        included.append(f)
        for al in (f.get("попередження") or []):
            if isinstance(al, dict):
                all_alerts.append({"field_id": f.get("field_id"), **al})

    total_area = round(sum(float(f["area_ha"]) for f in included), 2)
    all_priced = bool(included) and all((f.get("бюджет") or {}).get("статус_бюджету") == "повний" for f in included)

    def _sum_key(key: str) -> float | None:
        if not included or not all_priced:
            return None
        vals = [_fnum((f.get("бюджет") or {}).get(key)) for f in included]
        if any(v is None for v in vals):
            return None
        return round(sum(float(v) for v in vals if v is not None), 2)

    partial_fact = round(sum(float(_fnum((f.get("бюджет") or {}).get("відомий_факт_грн")) or 0.0) for f in included), 2)
    w_prog_vals = [
        (float(f["area_ha"]), float(p))
        for f in included
        for p in [_fnum((f.get("лічильники") or {}).get("прогрес_бази_відс"))]
        if p is not None
    ]
    w_prog_area = sum(a for a, _ in w_prog_vals)
    weighted_progress = round(sum(a * p for a, p in w_prog_vals) / w_prog_area, 1) if w_prog_area > 0 else None

    return {
        "версія": ВЕРСІЯ_МОДУЛЯ,
        "полів_у_розрахунку": len(included),
        "площа_га": total_area,
        "поля_без_контуру": no_contour,
        "зважений_прогрес_відс": weighted_progress,
        "статус_бюджету": "повний" if all_priced else ("немає_полів" if not included else "частковий (бракує цін)"),
        "план_база_грн": _sum_key("план_база_грн"),
        "факт_на_дату_грн": _sum_key("факт_на_дату_грн"),
        "залишок_плану_грн": _sum_key("залишок_плану_грн"),
        "прогноз_підсумку_грн": _sum_key("прогноз_підсумку_грн"),
        "відхилення_бюджету_грн": _sum_key("відхилення_бюджету_грн"),
        "частковий_факт_грн": partial_fact,
        "критичні_попередження": [a for a in all_alerts if a.get("рівень") == "критичний"][:20],
        "усього_попереджень": len(all_alerts),
    }
