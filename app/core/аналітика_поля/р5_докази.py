# -*- coding: utf-8 -*-
"""Первинний доказ Р5/Р5в. Лише реконструкція; ядро викликає окремо.

Граф вважається доведеним тільки після звірки повного знімка господарства,
проміжного файла факти_<поле>.json і фактичної гілки рушія. Історичний
Фактор поля не є оцінкою майбутньої користі зміни культури.
"""
from __future__ import annotations

import hashlib
import json
import math
import statistics as st
from pathlib import Path
from typing import Any, Mapping, Sequence


class НеповнийГраф(ValueError):
    """Відсутня первинна ланка або точні значення суперечать виходу."""


def _sha(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":"), default=str).encode("utf-8")).hexdigest()


def _file_sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _yield(record: Mapping[str, Any]) -> float | None:
    # Рівно як факти.py:урожай; підтверджений нуль не входить у Фактор поля.
    value = record.get("урожай_т_га")
    return float(value) if isinstance(value, (int, float)) and value > 0 else None


def _middle(values: Sequence[float]) -> float:
    # НЕ statistics.median: це чинна факти.py:межа_навпіл.
    ordered = sorted(values)
    k = len(ordered) // 2
    return (ordered[k - 1] + ordered[k]) / 2


def _same(actual: Any, expected: Any) -> bool:
    if isinstance(actual, (int, float)) and isinstance(expected, (int, float)):
        return math.isclose(actual, expected, rel_tol=1e-12, abs_tol=1e-12)
    return actual == expected


def _require(condition: bool, reason: str) -> None:
    if not condition:
        raise НеповнийГраф(reason)


def _відтворити(знімок: Path, господарство: str, поле: str, рік: int,
               факти: Mapping[str, Any], дії: Sequence[Mapping[str, Any]],
               *, код_фактів_sha256: str, код_рушія_sha256: str) -> dict[str, Any]:
    """Повернути версійований доказ гілки; fail closed при неповній когорті.

    `знімок` — корінь знімка, який використовував прогін; у кожному каталозі
    поля мають бути `поле.json` та (якщо є історія) `історія/загальне.json`.
    SHA коду передаються з маніфесту того самого прогону, не з поточного HEAD.
    Повернений граф містить приватні адреси полів і точні агрономічні числа;
    зберігати його можна лише в локальному приватному прогоні. CLI нижче
    повертає тільки агрегований підсумок для знеособленої перевірки.
    """
    root = Path(знімок) / господарство
    _require(root.is_dir(), "знімок господарства відсутній")
    _require(bool(код_фактів_sha256 and код_рушія_sha256), "немає версій коду факти.py і рушій.py")
    field_dirs = sorted((p for p in root.iterdir() if p.is_dir() and (p / "поле.json").is_file()), key=lambda p: p.name)
    _require(any(p.name == поле for p in field_dirs), "цільового поля немає у знімку")
    all_rows: dict[str, dict[str, Mapping[str, Any]]] = {}
    source_files: dict[str, tuple[Path, str]] = {}
    for directory in field_dirs:
        path = directory / "історія" / "загальне.json"
        if not path.is_file():
            all_rows[directory.name] = {}
            continue
        payload = json.loads(path.read_text("utf-8-sig"))
        _require(isinstance(payload.get("роки"), dict), "історія поля не має карти років")
        all_rows[directory.name] = {str(y): v for y, v in payload["роки"].items()
                                    if isinstance(v, dict) and str(y).lstrip("-").isdigit() and int(y) <= рік}
        source_files[directory.name] = (path, _file_sha(path))
    cohorts: dict[tuple[str, Any], list[tuple[str, float]]] = {}
    for f, years in all_rows.items():
        for y, record in years.items():
            value = _yield(record)
            if value is not None:
                cohorts.setdefault((y, record.get("культура")), []).append((f, value))
    medians = {key: (st.median(v for _, v in members), len(members))
               for key, members in cohorts.items()}
    indices: dict[str, list[dict[str, Any]]] = {}
    for f, years in all_rows.items():
        rows = []
        for y, record in sorted(years.items()):
            value, crop = _yield(record), record.get("культура")
            median, n = medians.get((y, crop), (None, 0))
            usable = value is not None and n >= 3
            rows.append({"рік": y, "культура": crop, "урожай": value,
                         "медіана": round(float(median), 2) if median is not None else None,
                         "полів": n, "індекс": value / median if usable else None,
                         **({} if usable else {"чому_немає": "урожаю немає" if value is None
                                              else "у господарстві < 3 полів культури-року"})})
        indices[f] = rows
    levels, cvs = {}, {}
    for f, rows in indices.items():
        v = [s["індекс"] for s in rows if s["індекс"] is not None]
        if len(v) >= 3:
            levels[f] = math.exp(st.mean(math.log(x) for x in v))
            cvs[f] = st.stdev(v) / st.mean(v)
    i1 = _middle(list(levels.values())) if len(levels) >= 2 else None
    c1 = _middle(list(cvs.values())) if len(cvs) >= 2 else None
    level, cv = levels.get(поле), cvs.get(поле)
    _require(_same(факти.get("сезони"), indices[поле]), "проміжні сезони не збігаються з первинними записами")
    _require(_same(факти.get("Фактор_поля"), round(level, 3) if level is not None else None),
             "Фактор поля не збігається з первинними сезонами")
    _require(_same(факти.get("CV"), round(cv, 3) if cv is not None else None), "CV не збігається")
    _require(_same(факти.get("межі_груп"), {"рівень": round(i1, 3) if i1 is not None else None,
                                          "CV": round(c1, 3) if c1 is not None else None}),
             "межі груп не збігаються з усіма полями")
    group = None
    if level is not None and i1 is not None:
        group = {(0, 1): "СВ", (1, 1): "ВН", (0, 0): "СН", (1, 0): "НН"}[(int(cv > c1), int(level > i1))]
    _require(факти.get("група") == group, "група поля не збігається")
    if level is None:
        branch = None
    else:
        _require(i1 is not None and c1 is not None, "менше двох полів з Фактором: межа Р5 не визначена")
        # У чинному рушії Фактор/I1/C1 точні, але CV читається з округленого файла фактів.
        if level >= 1.05 and level > i1:
            branch = ("Р5", "Використати перевагу поля у виборі культур")
        elif level <= i1:
            branch = ("Р5", "Вибирати культури, які поле тримає")
        elif факти["CV"] is not None and факти["CV"] <= c1 and level > i1:
            branch = ("Р5в", "Ставити культури, яким важлива стабільність")
        else:
            branch = None
    actual = [(a.get("правило"), a.get("що")) for a in дії if a.get("правило") in ("Р5", "Р5в")]
    _require(actual == ([branch] if branch else []), "гілка Р5/Р5в не збігається з фактичною дією")
    # Когорти усіх поле-сезонів, що входять у рівні полів для меж I1/C1.
    # Лише когорти цілі не пояснили б межу групи.
    used = {(s["рік"], s["культура"]) for f in levels for s in indices[f]
            if s["індекс"] is not None}
    target_used = {(s["рік"], s["культура"]) for s in indices[поле]
                   if s["індекс"] is not None}
    references = []
    for (y, crop), members in sorted(cohorts.items(), key=lambda x: (x[0][0], str(x[0][1]))):
        if (y, crop) not in used:
            continue
        references.append({"рік": y, "культура_sha256": _sha(crop),
                           "роль": "рівень_поля_і_межа" if (y, crop) in target_used else "межа_групи",
                           "n": len(members),
                           "медіана_т_га": medians[(y, crop)][0],
                           "члени": [{"поле_sha256": _sha(f),
                                      "source_id": f"{f}/історія/загальне.json#роки/{y}",
                                      "source_id_sha256": _sha(f"{f}/історія/загальне.json#роки/{y}"),
                                      "запис_культура_sha256": _sha(all_rows[f][y].get("культура")),
                                      "запис_урожай_sha256": _sha(all_rows[f][y].get("урожай_т_га")),
                                      "файл_sha256": source_files[f][1]} for f, _ in sorted(members)]})
    graph = {"схема": "fieldfactor.r5.evidence/v1", "стан": "відтворено_з_первинних",
             "рік": рік, "господарство_sha256": _sha(господарство), "поле_sha256": _sha(поле),
             "джерела": references,
             "полів_у_знімку": len(field_dirs),
             "межа_когорти": {"полів_зі_рівнем": len(levels), "I1": i1, "C1": c1,
                               "члени_sha256": _sha(sorted((f, levels[f], cvs[f]) for f in levels))},
             "Фактор_поля_точний": level, "CV_точний": cv,
             "гілка": branch[0] if branch else None,
             "тип_дії": ({"Використати перевагу поля у виборі культур": "історична_перевага",
                           "Вибирати культури, які поле тримає": "історична_слабкість",
                           "Ставити культури, яким важлива стабільність": "історична_стабільність"}.get(branch[1])
                          if branch else None),
             "версії_правил": {"факти.py": код_фактів_sha256, "рушій.py": код_рушія_sha256},
             "майбутня_користь_зміни_культури": None,
             "межа_висновку": "історична відносна продуктивність; рішення про культуру і майбутній ефект належать солверу ротації"}
    graph["revision"] = _sha({k: v for k, v in graph.items()
                              if k not in ("revision", "джерела", "полів_у_знімку")} |
                              {"джерела": [{"рік": c["рік"], "культура_sha256": c["культура_sha256"],
                                             "члени": [{k: m[k] for k in m if k != "файл_sha256"} for m in c["члени"]]}
                                            for c in references]})
    # Помітити зміну знімка під час читання; file sha — тільки provenance, не revision.
    _require(all(_file_sha(p) == h for p, h in source_files.values()), "джерело змінилося під час читання")
    return graph


def відтворити(знімок: Path, господарство: str, поле: str, рік: int,
              факти: Mapping[str, Any], дії: Sequence[Mapping[str, Any]],
              *, код_фактів_sha256: str, код_рушія_sha256: str) -> dict[str, Any]:
    """Пошкоджене джерело робить граф неповним, а не зупиняє решту поля."""
    try:
        return _відтворити(
            знімок, господарство, поле, рік, факти, дії,
            код_фактів_sha256=код_фактів_sha256,
            код_рушія_sha256=код_рушія_sha256)
    except НеповнийГраф:
        raise
    except (OSError, UnicodeError, ValueError, KeyError, TypeError,
            AttributeError, IndexError, ZeroDivisionError, OverflowError) as exc:
        raise НеповнийГраф(
            "первинний граф Р5 не відтворено: пошкоджене або неповне джерело "
            f"({type(exc).__name__})") from exc


def перевірити_прогін(тека: Path, код: Path) -> dict[str, Any]:
    """Лише агрегований приватний аудит; жодних назв полів чи значень назовні."""
    from collections import Counter

    тека, код = Path(тека), Path(код)
    params = json.loads((тека / "параметри.json").read_text("utf-8"))
    result = json.loads((тека / "результат.json").read_text("utf-8"))
    findings = json.loads((тека / "висновки.json").read_text("utf-8"))
    by_ref = {(x.get("id"), x.get("revision")): x
              for x in findings.get("висновки") or []}
    versions = result["маніфест"]["код_ядра_sha256"]
    required = {"факти.py": _file_sha(код / "факти.py"),
                "рушій.py": _file_sha(код / "рушій.py")}
    _require(all(versions.get(k) == v for k, v in required.items()),
             "код кандидата не збігається з версією приватного прогону")
    counter = Counter()
    for f, record in result["поля"].items():
        path = тека / "дані" / f"факти_{f}.json"
        if not path.is_file():
            counter["немає проміжних фактів"] += 1
            continue
        facts = json.loads(path.read_text("utf-8"))
        try:
            graph = відтворити(тека / "знімок_сезону", params["господарство"], f,
                               int(params["рік"]), facts, record.get("дії") or [],
                               код_фактів_sha256=required["факти.py"],
                               код_рушія_sha256=required["рушій.py"])
            actions = [a for a in record.get("дії") or [] if a.get("правило") in ("Р5", "Р5в")]
            for action in actions:
                canonical = by_ref.get((action.get("finding_id"), action.get("revision")))
                _require(canonical is not None, "дія не має чинного id@revision у каноні")
                _require((canonical.get("твердження") or {}).get("код") == "дія." + action["правило"],
                         "канонічний код дії не збігається")
                _require((canonical.get("область") or {}).get("поле_id") == f and
                         (canonical.get("область") or {}).get("господарство_id") == params["господарство"],
                         "канонічна дія належить іншому полю")
                _require(any(r.get("правило_id") == action["правило"] for r in
                             (canonical.get("залежності") or {}).get("правила") or []),
                         "канонічна дія не посилається на правило Р5")
        except НеповнийГраф as exc:
            counter[str(exc)] += 1
        else:
            counter["відтворено з первинних"] += 1
            counter["гілка " + str(graph["гілка"])] += 1
    return {"полів": len(result["поля"]), "підсумок": dict(sorted(counter.items()))}


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Агрегований аудит Р5; приватних значень не друкує")
    parser.add_argument("прогін", type=Path)
    parser.add_argument("--код", type=Path, default=Path(__file__).parent)
    args = parser.parse_args()
    print(json.dumps(перевірити_прогін(args.прогін, args.код), ensure_ascii=False, indent=2))
