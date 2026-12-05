# -*- coding: utf-8 -*-
"""Спостережна історична сила поля як контекст Р5, без причинного ефекту."""
from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence
from typing import Any


def _sha(value: Any) -> str:
    data = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def _subvalue_sha(value: Any) -> str:
    # Той самий канон sha(значення), що в ядро.py:дж_фактів.
    data = json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def _ref(record: Mapping[str, Any]) -> str | None:
    identifier, revision = record.get("id"), record.get("revision")
    return f"{identifier}@{revision}" if identifier and revision else None


def знайти_канонічну_силу(висновки: Sequence[Mapping[str, Any]],
                          походження: Mapping[str, Any],
                          джерело_фактів: Mapping[str, Any] | None,
                          *, господарство: str, поле: str, рівень: float,
                          група: str) -> Mapping[str, Any] | None:
    """Звірити єдиний finding сили з точним підзначенням і файлом фактів."""
    if not isinstance(джерело_фактів, Mapping) or not джерело_фактів.get("файл_sha256") or not джерело_фактів.get("шлях"):
        return None
    сила = [x for x in висновки if (x.get("твердження") or {}).get("код") == "поле.Фактор_поля"
            and (x.get("область") or {}).get("господарство_id") == господарство
            and (x.get("область") or {}).get("поле_id") == поле]
    if len(сила) != 1 or not _ref(сила[0]):
        return None
    finding = сила[0]
    значення = (finding.get("твердження") or {}).get("значення") or {}
    if значення.get("Фактор_поля") != рівень or значення.get("група_поля") != група:
        return None
    if not any(s.get("рядок_або_json_path") == "Фактор_поля"
               and s.get("підзначення_sha256") == _subvalue_sha(рівень)
               and s.get("шлях") == джерело_фактів["шлях"]
               and {x for x in (
                   ((походження.get(finding["id"]) or {}).get(str(i)) or {}).get("файл_sha256"),
                   s.get("файл_sha256")) if x} == {джерело_фактів["файл_sha256"]}
               for i, s in enumerate(finding.get("джерела") or [])):
        return None
    return finding


def зібрати(запис: Mapping[str, Any], висновки: Sequence[Mapping[str, Any]],
           факти_прогону: Mapping[str, Any] | None, джерело_фактів: Mapping[str, Any] | None,
           походження: Mapping[str, Any],
           *, господарство: str, поле: str, виробник_sha256: str,
           коди_Р5: Mapping[str, str] | None = None,
           причина_графа: str | None = None) -> dict[str, Any] | None:
    """Звірити джерело і канон; повний зв'язок лише за предметним графом дії."""
    if not isinstance(факти_прогону, Mapping) or not isinstance(джерело_фактів, Mapping) or not виробник_sha256:
        return None
    if not джерело_фактів.get("файл_sha256") or not джерело_фактів.get("шлях"):
        return None
    паспорт = запис.get("паспорт") or {}
    рівень = факти_прогону.get("Фактор_поля")
    група = паспорт.get("група_поля")
    if (not isinstance(рівень, (int, float)) or isinstance(рівень, bool) or
            рівень <= 0 or паспорт.get("Фактор_поля") != рівень or група is None):
        return None
    # Повний SHA файла — у нормалізованому походженні[id][номер_джерела],
    # підзначення SHA — у самому finding. Тим самим шлюзом користується ядро.
    finding = знайти_канонічну_силу(
        висновки, походження, джерело_фактів,
        господарство=господарство, поле=поле, рівень=рівень, група=група)
    if finding is None:
        return None
    значення = (finding.get("твердження") or {}).get("значення") or {}
    by_ref = {_ref(x): x for x in висновки if _ref(x)}
    linked: list[dict[str, str]] = []
    for action in запис.get("дії") or []:
        rule = action.get("правило")
        if rule not in ("Р5", "Р5в"):
            continue
        identifier, revision = action.get("finding_id"), action.get("revision")
        item = by_ref.get(f"{identifier}@{revision}")
        if (not item or (item.get("твердження") or {}).get("код") != f"дія.{rule}"
                or (item.get("область") or {}).get("господарство_id") != господарство
                or (item.get("область") or {}).get("поле_id") != поле
                or not any(r.get("правило_id") == rule for r in
                           (item.get("залежності") or {}).get("правила") or [])):
            continue
        linked.append({"finding_id": identifier, "revision": revision, "правило": rule})
    linked.sort(key=lambda x: (x["finding_id"], x["revision"]))
    graph = None
    if len(linked) == 1:
        action = by_ref.get(f"{linked[0]['finding_id']}@{linked[0]['revision']}") or {}
        subject = (action.get("предметний_розклад") or {}).get("граф_Р5")
        if (isinstance(subject, Mapping) and subject.get("стан") == "відтворено_з_первинних"
                and subject.get("гілка") == linked[0]["правило"]
                and subject.get("господарство_sha256") == _sha(господарство)
                and subject.get("поле_sha256") == _sha(поле)
                and isinstance(subject.get("Фактор_поля_точний"), (int, float))
                and round(subject["Фактор_поля_точний"], 3) == рівень
                and isinstance(subject.get("revision"), str) and len(subject["revision"]) == 64
                and isinstance(subject.get("джерела"), list) and subject["джерела"]
                and (action.get("залежності") or {}).get("розкладено_на_факти") == "так"
                and _ref(finding) in ((action.get("залежності") or {}).get("факти") or [])
                and isinstance(коди_Р5, Mapping) and subject.get("версії_правил") == коди_Р5):
            graph = subject
    # Повний SHA файла перевіряє походження, але не є змістом цього фактора:
    # зміна іншого ключа у фактах прогону не повинна міняти його revision.
    revision = _sha({"факт": _ref(finding), "значення": значення,
                    "дії": [{"finding_id": x["finding_id"], "правило": x["правило"]} for x in linked],
                    "первинний_граф_revision": graph["revision"] if graph else None,
                    "адреса": джерело_фактів["шлях"] + "#Фактор_поля",
                    "виробник": виробник_sha256})
    return {
        "factor_id": "історія.відносна_продуктивність",
        "назва": "Історична відносна продуктивність поля",
        "стан": "спостережний_історичний_розрахунок",
        "значення_поля": {"Фактор_поля": рівень, "група_поля": група},
        "напрям_впливу": "невідомо",
        "механізм": "Фактор поля порівнює історичні результати з медіаною культури-року; причини різниці не встановлено",
        "керованість": "історичний контекст вибору культури; наслідок зміни визначає солвер ротації",
        "напрями_рішень": ["ротація"],
        "пов'язані_дії": [x["finding_id"] for x in linked],
        "тип_звязку": ("повний: канонічна дія Р5/R5в містить відтворений первинний граф порогів і когорт"
                        if graph else "частковий: Р5/R5в читає Фактор поля; повний граф порогів і когорт не доведено"
                        + ("; " + причина_графа if причина_графа else "")),
        "джерела": [{"finding": _ref(finding), "проміжні_дані": dict(джерело_фактів),
                     "пов'язані_дії": [f"{x['finding_id']}@{x['revision']}" for x in linked],
                     **({"первинний_граф_Р5": {"finding": f"{linked[0]['finding_id']}@{linked[0]['revision']}",
                                                  "revision": graph["revision"],
                                                  "полів_у_знімку": graph["полів_у_знімку"],
                                                  "когорт": len(graph["джерела"])}}
                        if graph else {})}],
        "revision": revision,
        "майбутній_ефект_т_га": None, "майбутній_ефект_грн": None,
    }
