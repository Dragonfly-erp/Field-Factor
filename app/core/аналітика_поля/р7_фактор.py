# -*- coding: utf-8 -*-
"""Спостережний фактор Р7 з перевіреним графом фактичних обробок.

Не робить із застосування препарату висновок про шкідника, хворобу,
ефективність, надлишковість обробки або вплив на урожай.
"""
from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from typing import Any


def _sha(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":"), default=str).encode("utf8")).hexdigest()


def _ref(record: Mapping) -> str | None:
    identifier, revision = record.get("id"), record.get("revision")
    return f"{identifier}@{revision}" if identifier and revision else None


def _without_origin(record: Mapping) -> dict:
    return {**record, "джерела": [{k: v for k, v in source.items()
                                  if k not in ("файл_sha256", "запис_sha256")}
                                 for source in record.get("джерела") or []]}


def зібрати(запис: Mapping[str, Any], висновки: Sequence[Mapping[str, Any]], *,
           господарство: str, поле: str, сезон: int,
           виробник_sha256: str, походження: Mapping | None = None) -> dict[str, Any] | None:
    """Прив'язати первинний зріз Р7 до канону або показати предметну прогалину."""
    evidence = запис.get("докази_Р7")
    if not isinstance(evidence, Mapping):
        return None
    breakdown = evidence.get("предметний_розклад") or {}
    raw_facts = evidence.get("факти") or []
    refs = evidence.get("залежності_id_revision") or []
    reason = None
    if (evidence.get("готове_до_приєднання") is not True or not isinstance(raw_facts, list)
            or any(not isinstance(f, Mapping) for f in raw_facts)
            or not isinstance(refs, list) or not refs or len(refs) != len(raw_facts)
            or len(refs) != len(set(refs))
            or set(refs) != {_ref(f) for f in raw_facts}):
        reason = (evidence.get("прогалини") or ["первинний граф Р7 неповний"])[0]
    canonical = {}
    if reason is None:
        origins = походження or {}
        for record in висновки:
            if isinstance(record, Mapping) and _ref(record):
                canonical.setdefault(_ref(record), []).append(record)
        if any(len(canonical.get(ref, [])) != 1
               or _without_origin(canonical[ref][0]) != _without_origin(raw)
               or canonical[ref][0].get("тип") != "факт"
               or (canonical[ref][0].get("область") or {}).get("господарство_id") != господарство
               or (canonical[ref][0].get("область") or {}).get("поле_id") != поле
               or any((origins.get(raw["id"]) or {}).get(str(i), {}).get(key) != source.get(key)
                      for i, source in enumerate(raw.get("джерела") or [])
                      for key in ("файл_sha256", "запис_sha256") if key in source)
               for ref, raw in zip(refs, raw_facts)):
            reason = "первинні факти Р7 не збігаються з canonical id@revision"
    verified = reason is None
    link = None
    if reason is None:
        actions = [a for a in запис.get("дії") or [] if isinstance(a, Mapping)
                   and a.get("правило") == "Р7" and a.get("finding_id") and a.get("revision")]
        if len(actions) == 1:
            action = actions[0]
            wanted = f"{action['finding_id']}@{action['revision']}"
            found = canonical.get(wanted) or []
            if len(found) == 1:
                finding = found[0]
                scope, claim, deps = (finding.get("область") or {}, finding.get("твердження") or {},
                                      finding.get("залежності") or {})
                presentation = (finding.get("подання") or {}).get("запис") or {}
                if (finding.get("тип") == "оцінка_рішення"
                        and scope.get("господарство_id") == господарство
                        and scope.get("поле_id") == поле and scope.get("сезон") == сезон
                        and claim.get("код") == "дія.Р7" and claim.get("людською") == action.get("що")
                        and presentation.get("підстава") == action.get("підстава")
                        and len(deps.get("факти") or []) == len(refs)
                        and set(deps["факти"]) == set(refs)
                        and str(deps.get("розкладено_на_факти") or "").startswith("частково")):
                    link = wanted
        if link is None:
            reason = "дія Р7 не має точного часткового графа canonical фактів"
    value = {"рік_журналу": breakdown.get("рік") if verified else None,
             "подій_у_журналі": breakdown.get("подій") if verified else None,
             "фунгіцидних_інсектицидних_препаратів":
                 breakdown.get("фунгіцидних_інсектицидних_препаратів") if verified else None,
             "класів_із_журналу": breakdown.get("класів_із_журналу") if verified else None,
             "проходів": breakdown.get("проходів") if verified else None,
             "факт_ураження": "невідомо", "ефективність": "не оцінено"}
    semantic = {"поле": поле, "сезон": сезон, "значення": value,
                "первинні": refs if verified else [],
                "дія_id": link.split("@", 1)[0] if link else None,
                "прогалина": reason, "виробник": виробник_sha256}
    return {"factor_id": "захист.фактичні_обробки_Р7",
            "назва": "Фактичний захист і невідомий фітосанітарний результат",
            "стан": "спостережено" if verified else "первинний_зв’язок_не_доведено",
            "значення_поля": value, "напрям_впливу": "невідомо",
            "механізм": "Обробка зафіксована; без оглядів та результату контролю ураження й ефективність не встановлені.",
            "керованість": "історичний контекст для захисту; конкретну програму визначає солвер",
            "напрями_рішень": ["захист"] if verified else [],
            "пов'язані_дії": [link.split("@", 1)[0]] if link else [],
            "тип_звязку": ("частковий: події, класи за каталогом або журналом і лічба Р7 простежені; "
                            "вартість, потреба й ефективність обробок не доведені"
                            if link else "дію Р7 предметно не пов'язано"),
            "бракує": reason,
            "джерела": [{"первинні_id_revision": refs if verified else [],
                         "пов'язана_дія": link, "прогалини": evidence.get("прогалини") or [],
                         "межа": "застосування ≠ ураження або ефект"}],
            "revision": _sha(semantic),
            "історичний_вплив_т_га": None, "історичний_вплив_грн": None,
            "майбутній_ефект_т_га": None, "майбутній_ефект_грн": None}
