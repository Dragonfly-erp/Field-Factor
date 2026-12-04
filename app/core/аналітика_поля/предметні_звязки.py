"""Перевірка предметних посилань дій Р1–Р3, без домислу з тексту.

Джерела контракту: висновки.py:44–45,245–310; ядро.py:366–405,553–587;
рушій.py:610–728. Це читач уже створених finding/v1 і trace/v1, а не
нове агрономічне правило чи розрахунок майбутнього ефекту.
"""

from __future__ import annotations

from app.core.аналітика_поля import р1_докази as Р1_ДОКАЗИ
from app.core.аналітика_поля import підстави_р2 as Р2_ПІДСТАВИ


ПРОВЕНАНС = {
    "Р1": "рушій.py:610–644; висновки.py:60; ядро.py:553–566",
    "Р2": "рушій.py:648–705; висновки.py:60; ядро.py:553–566",
    "Р3.калій": "рушій.py:706–728; висновки.py:245–310; ядро.py:366–405,553–566",
}


def _ref(record):
    identifier, revision = record.get("id"), record.get("revision")
    return f"{identifier}@{revision}" if identifier and revision else None


def _scope(record):
    area = record.get("область") or {}
    return area.get("господарство_id"), area.get("поле_id")


def _facts_of_potassium(action, index, scope):
    """Тільки заявлений action→K-зони→K/ЄКО граф; кожне ребро за id@revision."""
    links = (action.get("залежності") or {}).get("факти") or []
    rules = (action.get("залежності") or {}).get("правила") or []
    if not any(rule.get("правило_id") == "Р3" for rule in rules):
        return [], None, "у дії немає явного правила Р3"
    if (action.get("залежності") or {}).get("розкладено_на_факти") != "так" or len(links) != 1:
        return [], None, "у дії немає одного перевірюваного посилання на висновок K по зонах"
    intermediate = index.get(links[0])
    if not intermediate or (intermediate.get("твердження") or {}).get("код") != "ґрунт.K_зони":
        return [], None, "посилання дії не веде до актуальної ревізії висновку ґрунт.K_зони"
    if _scope(intermediate) != scope:
        return [], None, "висновок K належить іншому полю або господарству"
    rows = intermediate.get("зональні") or []
    declared = set((intermediate.get("залежності") or {}).get("факти") or [])
    if not rows:
        return [], None, "у висновку K немає зональних записів"
    used, facts = set(), []
    for zone in rows:
        for key, code in (("факт_K", "ґрунт.K"), ("факт_ЄКО", "ґрунт.ЄКО")):
            ref = zone.get(key)
            fact = index.get(ref)
            if not ref or ref not in declared or not fact or (fact.get("твердження") or {}).get("код") != code:
                return [], None, f"для зони {zone.get('zone_id')} бракує актуального первинного {code} id@revision"
            if _scope(fact) != scope:
                return [], None, "первинний факт належить іншому полю або господарству"
            area_zones = (fact.get("область") or {}).get("зони") or []
            if not any(z.get("zone_id") == zone.get("zone_id") and zone.get("sample_id") in (z.get("sample_ids") or []) for z in area_zones):
                return [], None, f"зона/проба первинного {code} не збігається з висновком"
            if (fact.get("твердження") or {}).get("значення") != zone.get("K" if key == "факт_K" else "ЄКО"):
                return [], None, f"значення первинного {code} не збігається із зональним висновком"
            used.add(ref)
            facts.append({"посилання": ref, "код": code, "zone_id": zone.get("zone_id"), "sample_id": zone.get("sample_id")})
    if used != declared:
        return [], None, "у висновку K є невикористані або сторонні залежності"
    return facts, _ref(intermediate), None


def _book_trace_matches(row, intermediate):
    """Зіставляє зональні входи trace/v1 із зональним finding/v1."""
    zones = intermediate.get("зональні") or []
    trace_zones = row.get("зони") or []
    if len(zones) != len(trace_zones):
        return False
    by_id = {str(zone.get("zone_id")): zone for zone in zones}
    if len(by_id) != len(zones):
        return False
    seen = set()
    for item in trace_zones:
        zone_id = item.get("zone_id")
        zone = by_id.get(str(zone_id))
        reference = item.get("посилання") or {}
        if not zone or str(zone_id) in seen:
            return False
        if (reference.get("finding_id") != intermediate.get("id") or
                reference.get("revision") != intermediate.get("revision") or
                reference.get("zone_id") != zone_id or
                reference.get("sample_id") != zone.get("sample_id") or
                item.get("K_мг_кг") != zone.get("K") or
                item.get("ЄКО") != zone.get("ЄКО")):
            return False
        seen.add(str(zone_id))
    return len(seen) == len(zones)


def перевірити_предметні_звязки(findings, trace=None, *, поле_id=None, книга=None):
    """Повертає записи для наявних дій Р1, Р2 і Р3-калій.

    `findings`: чинне fieldfactor.findings/v1 з масивами `факти`, `висновки`.
    `trace`: чинне fieldfactor.trace/v1 живлення з `рядки` (може бракувати).
    Числова норма книги тут служить лише перевірці її додатного тригера;
    вона не повертається як порада, прогноз прибавки чи економіка.
    """
    records = list(findings.get("факти") or []) + list(findings.get("висновки") or [])
    index = {_ref(record): record for record in records if _ref(record)}
    trace_rows = (trace or {}).get("рядки") or []
    result = []
    for action in findings.get("висновки") or []:
        code = (action.get("твердження") or {}).get("код")
        if code not in ("дія.Р1", "дія.Р2", "дія.Р3.калій"):
            continue
        if поле_id is not None and (action.get("область") or {}).get("поле_id") != поле_id:
            continue
        rule = "Р3.калій" if code == "дія.Р3.калій" else code[4:]
        entry = {"дія": _ref(action), "код": code, "правило": rule,
                 "первинні_факти": [], "проміжний_висновок": None,
                 "стан": "відкрито", "прогноз_майбутнього_ефекту": None,
                 "джерело_правила": ПРОВЕНАНС[rule]}
        if rule == "Р1":
            checked = Р1_ДОКАЗИ.перевірити_р1(action, findings, trace, книга)
            entry.update({key: checked[key] for key in
                          ("стан", "первинні_факти", "чого_бракує")})
            if checked.get("слід_книги"):
                entry["слід_книги"] = checked["слід_книги"]
        elif rule == "Р2":
            selected = action.get("предметний_розклад") or {}
            if not selected.get("bray") or not selected.get("balance"):
                entry["чого_бракує"] = "потрібна явна гілка OR з активними версійованими підставами Bray і балансу P"
            else:
                checked = Р2_ПІДСТАВИ.розкласти_р2(
                    action, findings.get("факти") or [],
                    bray=selected["bray"], balance=selected["balance"])
                entry["гілки_OR"] = checked["гілки"]
                entry["активні_гілки"] = checked["спрацювали"]
                if checked["стан"] == "простежено":
                    entry["первинні_факти"] = checked["залежності_id_revision"]
                    entry["стан"] = "простежено_до_первинних_фактів_і_правила"
                    entry["чого_бракує"] = None
                else:
                    entry["чого_бракує"] = checked["чого_бракує"]
        else:
            facts, intermediate, error = _facts_of_potassium(action, index, _scope(action))
            if error:
                entry["чого_бракує"] = error
            else:
                entry["первинні_факти"] = facts
                entry["проміжний_висновок"] = intermediate
                entry["стан"] = "частково_простежено"
                entry["чого_бракує"] = "застосованого сліду книги для тієї самої ревізії з додатним K₂O"
                matching = [row for row in trace_rows
                            if row.get("finding_id") == index[intermediate].get("id")
                            and row.get("revision") == index[intermediate].get("revision")
                            and row.get("поле") == _scope(action)[1]
                            and row.get("status") == "застосовано"
                            and _book_trace_matches(row, index[intermediate])
                            and isinstance((row.get("effect_after") or {}).get("K2O_норма_книги_кг_га"), (int, float))
                            and (row.get("effect_after") or {}).get("K2O_норма_книги_кг_га") > 0]
                if matching:
                    entry["стан"] = "простежено_до_первинних_фактів_і_книги"
                    entry["чого_бракує"] = None
                    entry["слід_книги"] = {"candidate": matching[0].get("candidate"),
                                             "decision_id": matching[0].get("decision_id"),
                                             "finding": intermediate}
        result.append(entry)
    return result
