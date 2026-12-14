# -*- coding: utf-8 -*-
r"""Прототип декларативного рушія умов Неба (4-значна логіка, Decimal, живий тест динаміки).

Раунд 2 переговорів Antigravity ↔ Claude Code (14.12.2026).
Повністю самодостатній (0 змін у репозиторії); сумісний за семантикою з `app/core/кухня/логіка.py`.

Запуск (у тимчасовій копії):
    Copy-Item "C:\WORK D\FieldFactor\робота\_задачі\2026-12-14_переговори_ядра\раунд_2_відповідь_Antigravity\докази\*" "$env:TEMP\ff_r2_demo\" -Force
    & "C:\WORK D\FieldFactor\runtime\python.exe" -X utf8 -B "$env:TEMP\ff_r2_demo\рушій_умов.py"
"""
from __future__ import annotations

import datetime as dt
import decimal
from decimal import Decimal
import json
import pathlib
from typing import Any

# 4-значна логіка, сумісна з app/core/кухня/логіка.py
TRUE, FALSE, UNKNOWN, CONFLICT = "true", "false", "unknown", "conflict"
decimal.getcontext().prec = 36


class AtomValue:
    """Атом Пам'яті поля з двома датами, джерелом і станом (відомо / невідомо / конфлікт)."""

    def __init__(
        self,
        state: str = "known",
        value: Any = None,
        *,
        unit: str | None = None,
        date_event: str | None = None,
        date_known: str | None = None,
        source: str = "",
        conflict_sources: list[str] | None = None,
    ):
        if date_event and date_known and date_known < date_event:
            raise ValueError(f"неможливе минуле: date_known ({date_known}) < date_event ({date_event})")
        self.state = state  # known | unknown | conflict
        self.value = value
        self.unit = unit
        self.date_event = date_event
        self.date_known = date_known
        self.source = source
        self.conflict_sources = list(conflict_sources or [])

    @classmethod
    def wrap(cls, raw: Any) -> "AtomValue":
        if isinstance(raw, AtomValue):
            return raw
        if raw is None:
            return cls("unknown", None)
        return cls("known", raw)


def _dec(x: Any) -> Decimal:
    if isinstance(x, Decimal):
        return x
    if isinstance(x, bool):
        raise TypeError("bool не можна порівнювати як число")
    return Decimal(str(x))


def _k_not(a: str) -> str:
    return {TRUE: FALSE, FALSE: TRUE, UNKNOWN: UNKNOWN, CONFLICT: CONFLICT}[a]


def _k_and(vals: list[str]) -> str:
    if CONFLICT in vals:
        return CONFLICT
    if FALSE in vals:
        return FALSE
    if UNKNOWN in vals:
        return UNKNOWN
    return TRUE


def _k_or(vals: list[str]) -> str:
    if CONFLICT in vals:
        return CONFLICT
    if TRUE in vals:
        return TRUE
    if UNKNOWN in vals:
        return UNKNOWN
    return FALSE


def _months_between(d1: str, d2: str) -> Decimal:
    t1 = dt.date.fromisoformat(str(d1)[:10])
    t2 = dt.date.fromisoformat(str(d2)[:10])
    return Decimal(str(round((t2 - t1).days / 30.4375, 2)))


class EvalTrace:
    """Точний слід обчислення: прочитані атоми, відсутні атоми, конфлікти, збіги колекцій."""

    def __init__(self):
        self.read_atoms: set[str] = set()
        self.missing_atoms: list[str] = []
        self.conflicts: list[str] = []
        self.matched_items: list[dict[str, Any]] = []

    def mark_missing(self, key: str):
        if key not in self.missing_atoms:
            self.missing_atoms.append(key)

    def mark_conflict(self, key: str):
        if key not in self.conflicts:
            self.conflicts.append(key)


def _resolve_expr(
    expr: Any,
    atoms: dict[str, AtomValue],
    ctx: dict[str, Any],
    refs: dict[str, Any],
    env: dict[str, Any],
    trace: EvalTrace,
) -> AtomValue:
    """Обчислює терм виразу → AtomValue."""
    if not isinstance(expr, dict):
        return AtomValue.wrap(expr)
    if "const" in expr:
        return AtomValue("known", expr["const"])
    if "atom" in expr:
        k = expr["atom"]
        trace.read_atoms.add(k)
        v = atoms.get(k)
        if v is not None and v.state == "conflict":
            trace.mark_conflict(f"atom:{k}")
            return v
        if v is None or v.state == "unknown" or v.value is None:
            trace.mark_missing(f"atom:{k}")
            return AtomValue("unknown", None)
        return v
    if "ctx" in expr:
        path = expr["ctx"]
        cur: Any = ctx
        for part in path.split("."):
            if isinstance(cur, dict) and part in cur:
                cur = cur[part]
            else:
                trace.mark_missing(f"ctx:{path}")
                return AtomValue("unknown", None)
        if cur is None:
            trace.mark_missing(f"ctx:{path}")
            return AtomValue("unknown", None)
        return AtomValue("known", cur)
    if "var" in expr:
        path = expr["var"]
        parts = path.split(".")
        cur = env.get(parts[0])
        for part in parts[1:]:
            if isinstance(cur, dict) and part in cur:
                cur = cur[part]
            else:
                return AtomValue("unknown", None)
        return AtomValue.wrap(cur)
    if "coalesce" in expr:
        for sub in expr["coalesce"]:
            v = _resolve_expr(sub, atoms, ctx, refs, env, trace)
            if v.state == "conflict":
                return v
            if v.state == "known" and v.value is not None:
                return v
        return AtomValue("unknown", None)
    if "lookup" in expr:
        tbl = refs.get(expr["lookup"], {})
        kv = _resolve_expr(expr["key"], atoms, ctx, refs, env, trace)
        if kv.state != "known":
            return kv
        if str(kv.value) not in tbl:
            trace.mark_missing(f"ref:{expr['lookup']}[{kv.value}]")
            return AtomValue("unknown", None)
        return AtomValue("known", tbl[str(kv.value)])
    if "lookup_tuple" in expr:
        tbl = refs.get(expr["lookup_tuple"], {})
        parts = []
        for k_expr in expr["keys"]:
            kv = _resolve_expr(k_expr, atoms, ctx, refs, env, trace)
            if kv.state != "known":
                return kv
            parts.append(str(kv.value))
        composite = "|".join(parts)
        if composite not in tbl:
            trace.mark_missing(f"ref:{expr['lookup_tuple']}[{composite}]")
            return AtomValue("unknown", None)
        return AtomValue("known", tbl[composite])
    if "months_between" in expr:
        d1 = _resolve_expr(expr["months_between"][0], atoms, ctx, refs, env, trace)
        d2 = _resolve_expr(expr["months_between"][1], atoms, ctx, refs, env, trace)
        if d1.state == "conflict" or d2.state == "conflict":
            return AtomValue("conflict", None)
        if d1.state != "known" or d2.state != "known":
            return AtomValue("unknown", None)
        return AtomValue("known", _months_between(d1.value, d2.value))
    raise ValueError(f"невідомий вираз терму: {expr!r}")


def evaluate_ast(
    node: dict[str, Any],
    atoms: dict[str, AtomValue],
    ctx: dict[str, Any],
    refs: dict[str, Any],
    env: dict[str, Any] | None = None,
    trace: EvalTrace | None = None,
) -> tuple[str, EvalTrace]:
    """Оцінює дерево умови у 4-значній логіці (true | false | unknown | conflict)."""
    env = env or {}
    trace = trace or EvalTrace()
    op = node["op"]

    if op == "const":
        return (TRUE if node["value"] else FALSE), trace
    if op == "not":
        v, _ = evaluate_ast(node["arg"], atoms, ctx, refs, env, trace)
        return _k_not(v), trace
    if op in ("and", "or"):
        sub_results = []
        for a in node["args"]:
            st_trace = EvalTrace()
            st_val, _ = evaluate_ast(a, atoms, ctx, refs, env, st_trace)
            trace.read_atoms.update(st_trace.read_atoms)
            for c in st_trace.conflicts:
                trace.mark_conflict(c)
            trace.matched_items.extend(st_trace.matched_items)
            sub_results.append((st_val, st_trace))
        combined = _k_and([v for v, _ in sub_results]) if op == "and" else _k_or([v for v, _ in sub_results])
        # Лише коли сам вузол залишився UNKNOWN, піднімаємо відсутні атоми з UNKNOWN-гілок!
        if combined == UNKNOWN:
            for st_val, st_trace in sub_results:
                if st_val == UNKNOWN:
                    for m in st_trace.missing_atoms:
                        trace.mark_missing(m)
        return combined, trace
    if op == "known":
        v = _resolve_expr(node["arg"], atoms, ctx, refs, env, trace)
        if v.state == "conflict":
            return CONFLICT, trace
        return (TRUE if v.state == "known" and v.value is not None else FALSE), trace
    if op == "exists":
        col = _resolve_expr(node["collection"], atoms, ctx, refs, env, trace)
        if col.state == "conflict":
            return CONFLICT, trace
        if col.state != "known":
            return UNKNOWN, trace
        items = list(col.value or [])
        if not items:
            return FALSE, trace
        var_name = node["var"]
        statuses = []
        for item in items:
            sub_env = dict(env, **{var_name: item})
            st, _ = evaluate_ast(node["where"], atoms, ctx, refs, sub_env, trace)
            statuses.append(st)
            if st == TRUE:
                trace.matched_items.append(item)
        return _k_or(statuses), trace

    # Бінарні порівняння
    lv = _resolve_expr(node["left"], atoms, ctx, refs, env, trace)
    rv = _resolve_expr(node["right"], atoms, ctx, refs, env, trace)
    if lv.state == "conflict" or rv.state == "conflict":
        return CONFLICT, trace
    if lv.state != "known" or rv.state != "known":
        return UNKNOWN, trace

    a, b = lv.value, rv.value
    if op in ("lt", "le", "gt", "ge"):
        da, db = _dec(a), _dec(b)
        ok = {"lt": da < db, "le": da <= db, "gt": da > db, "ge": da >= db}[op]
        return (TRUE if ok else FALSE), trace
    if op == "eq":
        if isinstance(a, (int, float, Decimal)) and not isinstance(a, bool) and isinstance(b, (int, float, Decimal)) and not isinstance(b, bool):
            return (TRUE if _dec(a) == _dec(b) else FALSE), trace
        return (TRUE if a == b else FALSE), trace
    if op == "ne":
        return (FALSE if a == b else TRUE), trace
    if op == "in":
        return (TRUE if a in b else FALSE), trace
    if op == "contains":
        return (TRUE if b in a else FALSE), trace
    raise ValueError(f"невідомий оператор: {op}")


def evaluate_mechanism(
    mech: dict[str, Any],
    atoms: dict[str, AtomValue],
    ctx: dict[str, Any],
    refs: dict[str, Any],
    *,
    profile: str,
) -> dict[str, Any]:
    """Запускає один механізм Неба в заданому профілі без жодного рядка агрономії в коді."""
    if profile not in mech.get("profiles", []):
        return {"id": mech["id"], "skipped": True, "reason": f"профіль «{profile}» не в списку механізму"}
    state, trace = evaluate_ast(mech["trigger_ast"], atoms, ctx, refs)
    gate_map = mech.get("gate_mapping")
    gate_state = gate_map[state] if isinstance(gate_map, dict) and state in gate_map else None
    return {
        "id": mech["id"],
        "name": mech["name"],
        "role": mech["role"],
        "profile": profile,
        "state": state,
        "gate_state": gate_state,
        "read_atoms": sorted(trace.read_atoms),
        "missing": trace.missing_atoms if state == UNKNOWN else [],
        "conflicts": trace.conflicts,
        "matched_items": trace.matched_items,
    }


def _enrich_applications(raw_apps: list[dict[str, Any]], ai_registry: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    """Збагачує записи журналу обробок даними з Довідникової Павутини (д.р. → MoA, персистентність, чутливі культури)."""
    out = []
    for app in raw_apps:
        ai_meta = ai_registry.get(app["ai_id"], {})
        rec = dict(app)
        rec["ai_moa_group"] = ai_meta.get("moa_group")
        rec["ai_persistent"] = ai_meta.get("persistent", False)
        rec["ai_sensitive_next_crops"] = ai_meta.get("sensitive_next_crops", [])
        rec["carryover_months"] = ai_meta.get("carryover_months")
        rec["strict_interval_always"] = ai_meta.get("strict_interval_always", False)
        out.append(rec)
    return out


def run_demo() -> dict[str, Any]:
    here = pathlib.Path(__file__).resolve().parent
    bundle = json.loads((here / "механізми_приклади.json").read_text(encoding="utf-8"))
    mechs = {m["id"]: m for m in bundle["mechanisms"]}
    refs = json.loads(json.dumps(bundle["reference_tables"]))  # чиста копія

    results: dict[str, Any] = {"tests": []}

    # ── ТЕСТ 1: ЖВ-001 (Причина втрати з власником шляху) на профілі поле_А (pH KCl 4.26 → кисле) + Unknown + Conflict
    t1_acid = evaluate_mechanism(
        mechs["ЖВ-001"],
        {"soil.pH_KCl": AtomValue("known", "4.26", date_event="2026-08-12", date_known="2026-08-20", source="лаб_ZH172")},
        {"crop": "Пшениця озима"},
        refs,
        profile="розбір_сезону",
    )
    t1_missing = evaluate_mechanism(mechs["ЖВ-001"], {}, {"crop": "Пшениця озима"}, refs, profile="розбір_сезону")
    t1_conflict = evaluate_mechanism(
        mechs["ЖВ-001"],
        {"soil.pH_H2O": AtomValue("conflict", None, conflict_sources=["лаб_А:5.1", "лаб_Б:6.8"])},
        {"crop": "Пшениця озима"},
        refs,
        profile="розбір_сезону",
    )
    assert t1_acid["state"] == TRUE
    assert t1_missing["state"] == UNKNOWN and "atom:soil.pH_H2O" in t1_missing["missing"]
    assert t1_conflict["state"] == CONFLICT and "atom:soil.pH_H2O" in t1_conflict["conflicts"]
    results["tests"].append({"name": "1_ЖВ-001_кислотність_true_unknown_conflict", "ok": True, "true": t1_acid, "unknown": t1_missing, "conflict": t1_conflict})

    # ── ТЕСТ 2: E01 (Спільна дія А × Б → В): спрацьовує лише при поєднанні всіх 3 факторів
    t2_joint_ok = evaluate_mechanism(
        mechs["E01"],
        {
            "weather.rain_5d_before_pass_mm": AtomValue("known", 28),
            "machinery.wheel_load_t": AtomValue("known", 7.5),
            "soil.clay_pct": AtomValue("known", 26),
        },
        {},
        refs,
        profile="розбір_сезону",
    )
    t2_joint_missing = evaluate_mechanism(
        mechs["E01"],
        {"weather.rain_5d_before_pass_mm": AtomValue("known", 28), "soil.clay_pct": AtomValue("known", 26)},
        {},
        refs,
        profile="розбір_сезону",
    )
    assert t2_joint_ok["state"] == TRUE
    assert t2_joint_missing["state"] == UNKNOWN and t2_joint_missing["missing"] == ["atom:machinery.wheel_load_t"]
    results["tests"].append({"name": "2_E01_спільна_дія", "ok": True, "triggered": t2_joint_ok, "missing_wheel_load": t2_joint_missing})

    # ── ТЕСТ 3: ЖВ-059 (Перевага поля Ж6 з 4 бар'єрами відділення)
    t3_adv = evaluate_mechanism(
        mechs["ЖВ-059"],
        {
            "history.seasons_count": AtomValue("known", 4),
            "history.distinct_crops_count": AtomValue("known", 3),
            "history.field_index_I": AtomValue("known", "1.14"),
            "advantage.barrier_accounting_ok": AtomValue("known", True),
            "advantage.barrier_weather_separated": AtomValue("known", True),
            "advantage.barrier_no_tech_favoritism": AtomValue("known", True),
            "advantage.barrier_not_in_benchmark": AtomValue("known", True),
            "soil.K_class": AtomValue("known", "high"),
        },
        {},
        refs,
        profile="розбір_сезону",
    )
    t3_adv_blocked_by_tech = evaluate_mechanism(
        mechs["ЖВ-059"],
        {
            "history.seasons_count": AtomValue("known", 4),
            "history.distinct_crops_count": AtomValue("known", 3),
            "history.field_index_I": AtomValue("known", "1.14"),
            "advantage.barrier_accounting_ok": AtomValue("known", True),
            "advantage.barrier_weather_separated": AtomValue("known", True),
            "advantage.barrier_no_tech_favoritism": AtomValue("known", False),
            "advantage.barrier_not_in_benchmark": AtomValue("known", True),
            "soil.K_class": AtomValue("known", "high"),
        },
        {},
        refs,
        profile="розбір_сезону",
    )
    assert t3_adv["state"] == TRUE
    assert t3_adv_blocked_by_tech["state"] == FALSE
    results["tests"].append({"name": "3_ЖВ-059_перевага_поля_Ж6", "ok": True, "confirmed": t3_adv, "rejected_tech_favoritism": t3_adv_blocked_by_tech})

    # ── ТЕСТ 4 (ЖИВИЙ ТЕСТ ДИНАМІКИ БЕЗ КОДУ — ЗХ-001): НОВА д.р. + НОВИЙ препарат заходять ЗАПИСОМ
    # Два поля: Поле А має в журналі нову д.р. «піроксисулам_2027», Поле Б — не має.
    ai_registry: dict[str, dict[str, Any]] = {}
    field_a_raw_apps = [{"product": "НовийГерб-2027", "ai_id": "піроксисулам_2027", "date_event": "2026-04-20"}]
    field_b_raw_apps = [{"product": "Гранстар", "ai_id": "трибенурон_нестійкий", "date_event": "2026-04-20"}]

    # До внесення запису про нову д.р. у довідник — ворота не знають її стійкості
    before_a = evaluate_mechanism(
        mechs["ЗХ-001"],
        {
            "history.applications": AtomValue("known", _enrich_applications(field_a_raw_apps, ai_registry)),
            "soil.pH_H2O": AtomValue("known", "7.3"),
            "weather.rain_since_app_mm": AtomValue("known", 150),
        },
        {"target_crop": "Ріпак озимий", "planned_sowing_date": "2026-08-25"},
        refs,
        profile="ротація",
    )
    # Додаємо НОВУ д.р. чисто записом у словник даних (0 рядків коду!)
    ai_registry["піроксисулам_2027"] = {
        "moa_group": "HRAC_2",
        "persistent": True,
        "sensitive_next_crops": ["Ріпак озимий", "Цукрові буряки"],
        "carryover_months": 12,
        "strict_interval_always": False,
    }
    # Вибірковий перерахунок: перевіряємо, яке поле зачепило новим записом `піроксисулам_2027`
    dirty_fields = [
        fid for fid, apps in (("Поле_А", field_a_raw_apps), ("Поле_Б", field_b_raw_apps))
        if any(a["ai_id"] == "піроксисулам_2027" for a in apps)
    ]
    after_a_rotation = evaluate_mechanism(
        mechs["ЗХ-001"],
        {
            "history.applications": AtomValue("known", _enrich_applications(field_a_raw_apps, ai_registry)),
            "soil.pH_H2O": AtomValue("known", "7.3"),
            "weather.rain_since_app_mm": AtomValue("known", 150),
        },
        {"target_crop": "Ріпак озимий", "planned_sowing_date": "2026-08-25"},
        refs,
        profile="ротація",
    )
    after_a_diagnosis = evaluate_mechanism(
        mechs["ЗХ-001"],
        {
            "history.applications": AtomValue("known", _enrich_applications(field_a_raw_apps, ai_registry)),
            "soil.pH_H2O": AtomValue("known", "7.3"),
            "weather.rain_since_app_mm": AtomValue("known", 150),
        },
        {"target_crop": "Ріпак озимий", "planned_sowing_date": "2026-08-25"},
        refs,
        profile="розбір_сезону",
    )
    assert dirty_fields == ["Поле_А"]
    assert before_a["gate_state"] == "ДОПУСТИМО"
    assert after_a_rotation["gate_state"] == "ЗАБОРОНЕНО"
    assert after_a_diagnosis["state"] == TRUE  # Той самий запис працює і в розборі сезону!
    results["tests"].append({
        "name": "4_ЗХ-001_динаміка_нової_д_р_в_обидва_боки",
        "ok": True,
        "dirty_fields": dirty_fields,
        "before_rotation_gate": before_a["gate_state"],
        "after_rotation_gate": after_a_rotation["gate_state"],
        "after_diagnosis_state": after_a_diagnosis["state"],
    })

    # ── ТЕСТ 5 (ЖИВИЙ ТЕСТ ДИНАМІКИ БЕЗ КОДУ — ЗХ-004): НОВИЙ гібрид змінює ворота захисту
    prod_imi = {"name": "Євро-Лайтнінг", "safener_id": None, "ingredients": [{"ai_id": "імазамокс", "g_l": 33}]}
    hyb_conv = evaluate_mechanism(
        mechs["ЗХ-004"],
        {"sowing.hybrid_tech": AtomValue("known", "conventional")},
        {"crop": "Соняшник", "candidate_product": prod_imi},
        refs,
        profile="захист",
    )
    hyb_new_cl = evaluate_mechanism(
        mechs["ЗХ-004"],
        {"sowing.hybrid_tech": AtomValue("known", "Clearfield")},
        {"crop": "Соняшник", "candidate_product": prod_imi},
        refs,
        profile="захист",
    )
    assert hyb_conv["gate_state"] == "ЗАБОРОНЕНО"
    assert hyb_new_cl["gate_state"] == "ДОПУСТИМО"
    results["tests"].append({
        "name": "5_ЗХ-004_жорсткі_ворота_і_новий_гібрид",
        "ok": True,
        "conventional_hybrid_gate": hyb_conv["gate_state"],
        "new_clearfield_hybrid_gate": hyb_new_cl["gate_state"],
    })

    # ── ТЕСТ 6: Неможливе минуле (дві дати) блокується
    past_blocked = False
    try:
        AtomValue("known", 5.2, date_event="2026-08-12", date_known="2026-08-01")
    except ValueError:
        past_blocked = True
    assert past_blocked
    results["tests"].append({"name": "6_захист_від_знання_заднім_числом", "ok": True})

    results["summary"] = {
        "total_tests": len(results["tests"]),
        "passed": sum(1 for t in results["tests"] if t["ok"]),
        "mechanisms_executed": len(mechs),
    }
    return results


if __name__ == "__main__":
    res = run_demo()
    print(json.dumps(res, ensure_ascii=False, indent=2))
