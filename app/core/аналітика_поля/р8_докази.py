# -*- coding: utf-8 -*-
"""Первинні докази розбіжностей Р8 у чинному finding/v1.

Модуль відтворює саме правило ``факти.помилки_класифікації``. Він не
виправляє журнал, не оцінює шкоду і не призначає захист. Виклик із
результатом ``готове_до_приєднання=False`` не можна називати повним графом.
"""
from __future__ import annotations

import ast
import collections
import hashlib
import json
from pathlib import Path
from typing import Mapping

from app.core.аналітика_поля import висновки as В


def _файл_sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _частково(причина: str) -> dict:
    return {"готове_до_приєднання": False, "стан": "частково", "факти": [],
            "залежності_id_revision": [], "розбіжності": [], "прогалини": [причина]}


def завантажити_мапу_ДР(path: Path) -> dict[str, tuple[str | None, str | None]]:
    """Прочитати єдине літеральне ``ДР_EN`` без імпорту ``факти.py``.

    Повторне присвоєння, дублікат ключа, обчислюваний вираз або пошкоджений
    код відхиляються: значення не можна вгадувати чи виконувати через import.
    """
    try:
        tree = ast.parse(Path(path).read_text("utf8"), filename=str(path))
        assignments = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "ДР_EN" for t in node.targets):
                assignments.append(node.value)
            elif isinstance(node, (ast.AnnAssign, ast.AugAssign)) and isinstance(node.target, ast.Name) and node.target.id == "ДР_EN":
                assignments.append(node.value)
        if len(assignments) != 1 or not isinstance(assignments[0], ast.Dict):
            raise ValueError("ДР_EN має бути одним літеральним словником")
        pairs = []
        for key_node, value_node in zip(assignments[0].keys, assignments[0].values):
            key, value = ast.literal_eval(key_node), ast.literal_eval(value_node)
            if not isinstance(key, str) or not isinstance(value, tuple) or len(value) != 2:
                raise ValueError("невірна форма запису ДР_EN")
            if any(x is not None and not isinstance(x, str) for x in value):
                raise ValueError("невірна форма групи HRAC у ДР_EN")
            pairs.append((key, value))
        if len({key for key, _ in pairs}) != len(pairs):
            raise ValueError("дубльований ключ ДР_EN")
        return dict(pairs)
    except (OSError, UnicodeError, SyntaxError, TypeError, ValueError) as exc:
        raise ValueError(f"мапу ДР_EN неможливо однозначно прочитати: {exc}") from exc


def _рядок_діючих(рядок: Mapping, мапа_др: Mapping) -> tuple[list[dict], list[str]]:
    """Повторити порядок пошуку ДР_EN; неоднозначність не приховувати."""
    речовини, прогалини = [], []
    for a in рядок.get("др") or []:
        назва = a.get("назва") if isinstance(a, dict) else None
        if not isinstance(назва, str):
            прогалини.append("у каталозі є діюча речовина без назви")
            continue
        if any(x in назва for x in ("антидот", "мексил", "ципросульфамід")):
            continue
        ключі = [k for k in мапа_др if назва.lower().startswith(k.lower()) or k.lower() in назва.lower()]
        if len(ключі) > 1:
            прогалини.append(f"неоднозначна відповідність діючої речовини: {назва}")
        ключ = ключі[0] if ключі else None
        en, hrac = мапа_др.get(ключ, (None, None)) if ключ else (None, None)
        речовини.append({"др": назва, "en": en, "hrac": hrac, "ключ_ДР_EN": ключ})
        if hrac is None:
            прогалини.append(f"HRAC для діючої речовини не встановлено: {назва}")
    return речовини, прогалини


def _групи_журналу(event: Mapping) -> list[str]:
    return sorted({x.strip() for x in str(event.get("moa_code") or "").replace("HRAC", "").replace("+", ",").split(",") if x.strip()})


def _факт(господарство: str, поле: str, предмет: str, код: str, значення,
          сезон: int | None, шлях: str, pointer: str, file_sha: str,
          запис: Mapping, виробник: Mapping, *, event_id=None) -> dict:
    source = {"source_id": f"{шлях}#{pointer}", "шлях": шлях,
              "рядок_або_json_path": pointer, "файл_sha256": file_sha,
              "запис_sha256": В.sha256(запис), "підзначення_sha256": В.sha256(значення)}
    if event_id is not None:
        source["event_id"] = event_id
    return В._запис(
        "факт", В.ід(господарство, поле, код, предмет),
        {"код": код, "людською": "Первинна класифікація препарату",
         "значення": значення, "стан_значення": "відомо"},
        {"господарство_id": господарство, "поле_id": поле, "сезон": сезон},
        {"режим": "тепер"}, [source],
        {"тип_доказу": "первинний запис; якість класифікації, не агрономічна шкода",
         "причинність": "розбіжність джерел не доводить пошкодження врожаю"},
        {"факти": [], "правила": []}, dict(виробник),
        {"підзначення": значення})


def підготувати(господарство: str, поле: str, захист_за_роками: Mapping,
               шлях_захисту: Path, шлях_каталогу: Path, шлях_мапи: Path, мапа_др: Mapping,
               повідомлені_розбіжності: list[dict], виробник: Mapping) -> dict:
    """Звірити мультимножину Р8 і повернути факти для канонічної дії.

    ``захист_за_роками`` є саме прийнятим зрізом ``ПОЛЯ[поле]['зах']``:
    дата знань і фільтр сезонів уже застосовані. Файли потрібні для
    перевірного походження записів; їхні шляхи не входять у revision.
    """
    шлях_захисту, шлях_каталогу, шлях_мапи = Path(шлях_захисту), Path(шлях_каталогу), Path(шлях_мапи)
    if not шлях_захисту.is_file() or not шлях_каталогу.is_file() or not шлях_мапи.is_file():
        return _частково("первинний журнал, каталог або код HRAC недоступний")
    try:
        мапа_з_коду = завантажити_мапу_ДР(шлях_мапи)
    except ValueError as exc:
        return _частково(str(exc))
    if dict(мапа_др) != мапа_з_коду:
        return _частково("передана мапа ДР_EN не збігається з кодом факти.py")
    try:
        журнал = json.loads(шлях_захисту.read_text("utf8"))
        каталог = json.loads(шлях_каталогу.read_text("utf8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        return _частково(f"первинний журнал або каталог не читається як JSON: {type(exc).__name__}")
    if not isinstance(журнал, dict) or not isinstance(журнал.get("роки"), dict):
        return _частково("журнал не має словника років")
    if not isinstance(каталог, dict) or not isinstance(каталог.get("препарати"), list):
        return _частково("каталог не має списку препаратів")
    первинні_роки = журнал.get("роки") or {}
    каталог_рядки = каталог.get("препарати") or []
    за_назвою = collections.defaultdict(list)
    for i, row in enumerate(каталог_рядки):
        if isinstance(row, dict):
            за_назвою[row.get("назва")].append((i, row))
    fsha, csha, msha = _файл_sha(шлях_захисту), _файл_sha(шлях_каталогу), _файл_sha(шлях_мапи)
    producer = {**виробник, "модуль": "аналітика_поля/р8_докази.py",
                "код_sha256": В.sha256({"р8_докази.py": _файл_sha(Path(__file__)),
                                          "факти.py": msha,
                                          "переданий_виробник": виробник.get("код_sha256")})}
    rel_h = f"{господарство}/{поле}/історія/захист.json"
    rel_c = "app/core/довідники/звірені_препарати.json"
    факти, розбіжності, прогалини = [], [], []
    catalog_facts, mapping_facts = {}, {}
    seen_event_ids = set()
    for y, захист in захист_за_роками.items():
        events = (захист or {}).get("_події") or []
        primary_events = (первинні_роки.get(y) or {}).get("_події") or []
        if events != primary_events:
            прогалини.append(f"прийнятий зріз журналу відрізняється від первинного року {y}")
            continue
        for i, event in enumerate(events):
            if not isinstance(event, dict):
                прогалини.append(f"подія {y}#{i} не є записом")
                continue
            matches = за_назвою.get(event.get("препарат")) or []
            if len(matches) != 1:
                прогалини.append(f"подія {y}#{i}: рядок каталогу не знайдено однозначно")
                continue
            row_index, row = matches[0]
            діючі, issues = _рядок_діючих(row, мапа_др)
            клас_кат = row.get("клас")
            if клас_кат is None:
                прогалини.append(f"подія {y}#{i}: клас каталогу відсутній")
                continue
            груп_кат = sorted({a["hrac"] for a in діючі if a["hrac"]})
            груп_дані = _групи_журналу(event)
            if клас_кат != event.get("клас"):
                mismatch = {"рік": y, "препарат": event.get("препарат"), "що": "клас",
                            "у_даних": event.get("клас"), "за_каталогом": клас_кат,
                            "діючі": [a["др"] for a in діючі]}
            elif клас_кат == "гербіцид" and груп_кат and груп_дані and груп_кат != груп_дані:
                mismatch = {"рік": y, "препарат": event.get("препарат"), "що": "група HRAC",
                            "у_даних": event.get("moa_code"), "за_каталогом": "HRAC " + ", ".join(груп_кат),
                            "діючі": [a["др"] for a in діючі]}
            else:
                mismatch = None
            # Р8 перевіряє клас першим (if/elif у факти.py). Для вже доведеної
            # помилки класу moa_code журналу не є залежністю цього висновку.
            if issues and mismatch is not None and mismatch["що"] == "група HRAC":
                прогалини.extend(f"подія {y}#{i}: {issue}" for issue in issues)
            if mismatch is None:
                continue
            event_id = event.get("event_id")
            if event_id:
                key = (y, str(event_id))
                if key in seen_event_ids:
                    прогалини.append(f"подія {y}#{i}: повторний event_id")
                seen_event_ids.add(key)
            pointer = f"роки/{В.сег(y)}/_події/{i}"
            value = {"event_id": event_id, "product_id": event.get("product_id"),
                     "препарат": event.get("препарат"), "клас": event.get("клас"),
                     "moa_code": event.get("moa_code"), "розбіжність": mismatch["що"]}
            e_fact = _факт(господарство, поле, f"{y}#{event_id or i}",
                           "захист.р8.подія", value, int(y), rel_h, pointer,
                           fsha, event, producer, event_id=event_id)
            c_key = row_index
            if c_key not in catalog_facts:
                c_pointer = f"препарати/{row_index}"
                c_value = {"назва": row.get("назва"), "клас": клас_кат,
                           "діючі": діючі}
                catalog_facts[c_key] = _факт(
                    господарство, поле, str(row_index), "захист.р8.каталог",
                    c_value, None, rel_c, c_pointer, csha, row, producer)
            for active in діючі if клас_кат == "гербіцид" else []:
                key = active["ключ_ДР_EN"]
                if key is None or key in mapping_facts:
                    continue
                value_map = {"ключ": key, "en": active["en"], "HRAC": active["hrac"]}
                mapping_facts[key] = _факт(
                    господарство, поле, key, "захист.р8.HRAC_мапа",
                    value_map, None, "app/core/аналітика_поля/факти.py",
                    f"ДР_EN/{В.сег(key)}", msha, value_map, producer)
            факти.append(e_fact)
            розбіжності.append({"запис": mismatch, "подія": В.посилання(e_fact),
                                "каталог": В.посилання(catalog_facts[c_key]),
                                "HRAC_мапа": [В.посилання(mapping_facts[a["ключ_ДР_EN"]])
                                               for a in діючі if a["ключ_ДР_EN"] in mapping_facts]})
    факти.extend(catalog_facts.values())
    факти.extend(mapping_facts.values())
    rebuilt = collections.Counter(В.канон(x["запис"]) for x in розбіжності)
    reported = collections.Counter(В.канон(x) for x in повідомлені_розбіжності)
    if rebuilt != reported:
        прогалини.append("мультимножина первинних розбіжностей не збігається з дією Р8")
    ids = [В.посилання(x) for x in факти]
    if len(ids) != len(set(ids)):
        прогалини.append("неунікальна ідентичність первинних фактів")
    return {"готове_до_приєднання": bool(розбіжності) and not прогалини,
            "стан": "повний" if розбіжності and not прогалини else "частково",
            "факти": факти, "залежності_id_revision": ids,
            "розбіжності": розбіжності, "прогалини": sorted(set(прогалини))}
