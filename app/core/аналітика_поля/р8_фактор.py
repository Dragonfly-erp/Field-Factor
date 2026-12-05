# -*- coding: utf-8 -*-
"""Якісний фактор Р8: розбіжності класифікації є якістю даних.

Не створює нової агрономічної рекомендації чи оцінки впливу на врожай.
Пов'язана дія допустима тільки за повного первинного графа finding/v1.
"""
from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping, Sequence
from typing import Any


FACTOR_ID = "якість_даних.класифікація_препаратів_Р8"
EVIDENCE_KEY = "докази_Р8"
FACT_CODES = {"подія": "захист.р8.подія", "каталог": "захист.р8.каталог",
              "HRAC_мапа": "захист.р8.HRAC_мапа"}
PROVENANCE_KEYS = ("файл_sha256", "запис_sha256")


def _sha(value: Any) -> str:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(raw.encode("utf8")).hexdigest()


def _ref(record: Mapping) -> str | None:
    identifier, revision = record.get("id"), record.get("revision")
    return f"{identifier}@{revision}" if isinstance(identifier, str) and identifier and isinstance(revision, str) and revision else None


def _without_provenance(record: Mapping) -> dict:
    """Уніфікувати сирий факт і finding/v1 після винесення походження."""
    return {**record, "джерела": [{k: v for k, v in source.items() if k not in PROVENANCE_KEYS}
                                for source in record.get("джерела") or []]}


def _source_ok(record: Mapping, role: str, господарство: str, поле: str,
               походження: Mapping, первинний: Mapping) -> bool:
    area, claim = record.get("область") or {}, record.get("твердження") or {}
    sources = record.get("джерела") or []
    if (record.get("schema") != "fieldfactor.finding/v1" or record.get("тип") != "факт"
            or not isinstance(area, Mapping) or area.get("господарство_id") != господарство
            or area.get("поле_id") != поле or not isinstance(claim, Mapping)
            or claim.get("код") != FACT_CODES[role] or not isinstance(sources, list) or len(sources) != 1):
        return False
    source = sources[0]
    if not isinstance(source, Mapping) or not all(isinstance(source.get(k), str) and source[k]
                                                    for k in ("source_id", "шлях", "рядок_або_json_path",
                                                              "підзначення_sha256")):
        return False
    if source["підзначення_sha256"] != _sha(claim.get("значення")):
        return False
    raw_source = (первинний.get("джерела") or [{}])[0]
    origin = (походження.get(record.get("id")) or {}).get("0") or {}
    for key in PROVENANCE_KEYS:
        raw = raw_source.get(key) if isinstance(raw_source, Mapping) else None
        canonical = source.get(key)
        normalized = origin.get(key) if isinstance(origin, Mapping) else None
        expected = raw or normalized
        if (not isinstance(expected, str) or not re.fullmatch(r"[0-9a-f]{64}", expected)
                or canonical is None and normalized is None
                or canonical is not None and canonical != expected
                or normalized is not None and normalized != expected):
            return False
    pointer = source["рядок_або_json_path"]
    if source["source_id"] != f"{source['шлях']}#{pointer}":
        return False
    if role == "подія":
        return (source["шлях"] == f"{господарство}/{поле}/історія/захист.json"
                and pointer.startswith("роки/") and "/_події/" in pointer)
    if role == "каталог":
        return source["шлях"] == "app/core/довідники/звірені_препарати.json" and pointer.startswith("препарати/")
    return source["шлях"] == "app/core/аналітика_поля/факти.py" and pointer.startswith("ДР_EN/")


def _покриття(запис: Mapping, records: Sequence[Mapping], походження: Mapping,
              господарство: str, поле: str) -> tuple[list[str], str]:
    evidence = запис.get(EVIDENCE_KEY)
    if not isinstance(evidence, Mapping):
        return [], "немає первинного доказового зрізу Р8"
    gaps = evidence.get("прогалини") or []
    if (evidence.get("готове_до_приєднання") is not True or evidence.get("стан") != "повний"
            or not isinstance(gaps, list) or gaps):
        return [], str(gaps[0]) if isinstance(gaps, list) and gaps else "первинний граф Р8 частковий"
    facts, discrepancies = evidence.get("факти"), evidence.get("розбіжності")
    dependencies = evidence.get("залежності_id_revision")
    if (not isinstance(facts, list) or not facts or not isinstance(discrepancies, list) or not discrepancies
            or not isinstance(dependencies, list)):
        return [], "первинний граф Р8 не містить повного переліку фактів і розбіжностей"
    by_ref = {_ref(r): r for r in facts if isinstance(r, Mapping) and _ref(r)}
    if len(by_ref) != len(facts) or set(by_ref) != set(dependencies) or len(dependencies) != len(set(dependencies)):
        return [], "первинні залежності Р8 не збігаються з фактами id@revision"
    canonical = {}
    for record in records:
        if isinstance(record, Mapping) and _ref(record):
            canonical.setdefault(_ref(record), []).append(record)
    if any(len(canonical.get(ref, [])) != 1 or _without_provenance(canonical[ref][0]) != _without_provenance(fact)
           for ref, fact in by_ref.items()):
        return [], "первинні факти Р8 відсутні у канонічному наборі або мають іншу ревізію"
    used = set()
    for row in discrepancies:
        if not isinstance(row, Mapping) or not isinstance(row.get("запис"), Mapping):
            return [], "розбіжність Р8 не має предметного запису"
        kind = row["запис"].get("що")
        if kind not in ("клас", "група HRAC"):
            return [], "невідомий тип розбіжності Р8"
        roles = {"подія": row.get("подія"), "каталог": row.get("каталог")}
        mapping_refs = row.get("HRAC_мапа")
        if not isinstance(mapping_refs, list) or (kind == "група HRAC" and not mapping_refs):
            return [], "розбіжність групи HRAC не має точного посилання на мапу"
        for role, refs in (("подія", [roles["подія"]]), ("каталог", [roles["каталог"]]),
                           ("HRAC_мапа", mapping_refs)):
            for ref in refs:
                if (ref not in by_ref or not _source_ok(canonical[ref][0], role, господарство, поле,
                                                       походження, by_ref[ref])):
                    return [], f"непідтверджена первинна ланка Р8: {role}"
                used.add(ref)
        event_value = (by_ref[roles["подія"]].get("твердження") or {}).get("значення") or {}
        catalog_value = (by_ref[roles["каталог"]].get("твердження") or {}).get("значення") or {}
        discrepancy = row["запис"]
        if (not isinstance(event_value, Mapping) or not isinstance(catalog_value, Mapping)
                or event_value.get("розбіжність") != kind
                or event_value.get("препарат") != discrepancy.get("препарат")
                or catalog_value.get("назва") != discrepancy.get("препарат")
                or str(discrepancy.get("рік")) != str((by_ref[roles["подія"]].get("область") or {}).get("сезон"))):
            return [], "розбіжність Р8 не відповідає події та рядку каталогу"
        if kind == "клас":
            matching = (event_value.get("клас") == discrepancy.get("у_даних")
                        and catalog_value.get("клас") == discrepancy.get("за_каталогом"))
        else:
            actives = catalog_value.get("діючі") or []
            groups = sorted({a.get("hrac") for a in actives if isinstance(a, Mapping) and a.get("hrac")})
            matching = (event_value.get("moa_code") == discrepancy.get("у_даних")
                        and catalog_value.get("клас") == "гербіцид"
                        and discrepancy.get("за_каталогом") == "HRAC " + ", ".join(groups))
        if not matching:
            return [], "значення розбіжності Р8 не підтверджено первинними фактами"
    if used != set(dependencies):
        return [], "первинні залежності Р8 містять незастосований або пропущений факт"
    return list(dependencies), ""


def _дія(запис: Mapping, records: Sequence[Mapping], refs: list[str],
         господарство: str, поле: str, сезон: int) -> tuple[dict | None, str]:
    actions = [x for x in запис.get("дії") or [] if isinstance(x, Mapping) and x.get("правило") == "Р8"]
    if len(actions) != 1 or not actions[0].get("finding_id") or not actions[0].get("revision"):
        return None, "для поля-сезону немає рівно однієї дії Р8 з finding_id@revision"
    action = actions[0]
    wanted = f"{action['finding_id']}@{action['revision']}"
    matches = [x for x in records if isinstance(x, Mapping) and _ref(x) == wanted]
    if len(matches) != 1:
        return None, "точний канонічний висновок дії Р8 не знайдено"
    finding = matches[0]
    area, claim, deps = finding.get("область") or {}, finding.get("твердження") or {}, finding.get("залежності") or {}
    presented = (finding.get("подання") or {}).get("запис") or {}
    if (finding.get("тип") != "оцінка_рішення" or area.get("господарство_id") != господарство
            or area.get("поле_id") != поле or area.get("сезон") != сезон
            or claim.get("код") != "дія.Р8" or presented.get("правило") != "Р8"
            or not isinstance(deps, Mapping) or deps.get("розкладено_на_факти") != "так"
            or not isinstance(deps.get("факти"), list) or set(deps["факти"]) != set(refs)
            or len(deps["факти"]) != len(refs)):
        return None, "канонічна дія Р8 не має повного точного графа первинних фактів"
    return {"finding_id": action["finding_id"], "revision": action["revision"]}, ""


def зібрати(запис: Mapping[str, Any], висновки: Sequence[Mapping[str, Any]], *,
           господарство: str, поле: str, сезон: int, виробник_sha256: str,
           походження: Mapping | None = None) -> dict[str, Any] | None:
    """Зібрати якісний фактор із ``запис['докази_Р8']``.

    ``висновки`` мають містити всі канонічні факти Р8 і висновок дії;
    ``походження`` — канонічне ``набір['походження']`` після нормалізації.
    За partial фактор зберігається без пов'язаної дії та без числового ефекту.
    """
    if EVIDENCE_KEY not in запис and not any(isinstance(x, Mapping) and x.get("правило") == "Р8"
                                             for x in запис.get("дії") or []):
        return None
    refs, reason = _покриття(запис, висновки, походження or {}, господарство, поле)
    link = None
    if refs:
        link, action_reason = _дія(запис, висновки, refs, господарство, поле, сезон)
        reason = action_reason if link is None else ""
    evidence = запис.get(EVIDENCE_KEY) if isinstance(запис.get(EVIDENCE_KEY), Mapping) else {}
    count = len(evidence.get("розбіжності") or []) if isinstance(evidence.get("розбіжності"), list) else None
    value = {"розбіжностей": count if refs else None,
             "простежених_розбіжностей": count if refs else 0,
             "відтворених_розбіжностей": count,
             "статус_відтворення": "перевірено" if refs else "непідтверджено",
             "первинний_граф": "повний" if refs else "частково"}
    semantic = {"поле": поле, "сезон": сезон, "значення": value,
                "первинні": refs, "дія": link["finding_id"] if link else None,
                "причина_без_дії": reason,
                "виробник": виробник_sha256}
    return {"factor_id": FACTOR_ID, "назва": "Якість класифікації препаратів Р8",
            "стан": "розбіжності_простежено" if refs else "розбіжності_частково_простежено",
            "значення_поля": value, "напрям_впливу": "невідомо",
            "механізм": "Це розбіжність між журналом і каталогом; вплив на урожай та захист культури не встановлено.",
            "керованість": "звірити і виправити класифікацію в обліку",
            # Непідтверджений граф не створює релевантного продуктового
            # сигналу; наскрізне управління знаннями йде через чинну дію Р8.
            "напрями_рішень": ["захист"] if refs else [],
            "бракує": None if refs else reason,
            "пов'язані_дії": [link["finding_id"]] if link else [],
            "тип_звязку": "повний первинний граф Р8 і точна канонічна дія" if link else "дію Р8 предметно не пов'язано",
            "причина_без_дії": None if link else reason,
            "джерела": [{"первинні_id_revision": refs,
                         "пов'язана_дія": f"{link['finding_id']}@{link['revision']}" if link else None,
                         "прогалини": evidence.get("прогалини") or [],
                         "межа": "лише якість даних; історичний та майбутній агрономічний ефект не оцінено"}],
            "revision": _sha(semantic), "історичний_вплив_т_га": None,
            "історичний_вплив_грн": None, "майбутній_ефект_т_га": None,
            "майбутній_ефект_грн": None}
