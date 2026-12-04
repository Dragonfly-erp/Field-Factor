# -*- coding: utf-8 -*-
"""Штатний читач прийнятого зрізу для ізольованого доказу Р2.

Не обчислює норму P або майбутній ефект. Відсутній вхід лишає дію без
первинного графа; рішення чинного рушія не змінюється.
"""
from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path

from app.core.прийом_ґрунту import знімок_прийнятих_аналізів
from app.core.аналітика_поля.р2_адаптер import адаптувати_р2


КОРІНЬ = Path(__file__).resolve().parents[3]


def _sha(path: Path) -> str | None:
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def _read(path: Path) -> dict:
    return json.loads(path.read_text("utf8")) if path.is_file() else {}


def _literal(path: Path, name: str):
    """Поточні константи коду без імпорту рушія з його глобальним контекстом."""
    for statement in ast.parse(path.read_text("utf8")).body:
        if isinstance(statement, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in statement.targets):
            return ast.literal_eval(statement.value)
    raise ValueError(f"не знайдено чинної константи {name} у {path.name}")


def _selected_years_match(view: Path, original: Path) -> bool:
    """Кожний використаний сезон має бути байтово тим самим JSON-значенням у джерелі."""
    selected = _read(view).get("роки") or {}
    source = _read(original).get("роки") or {}
    return all(source.get(year) == record for year, record in selected.items())


def _p_records(accepted: dict) -> list[tuple]:
    return sorted((str(year), str(record.get("zone_id")), str(record.get("sample_id")),
                   record.get("P_Bray"), record.get("P_Bray_норм"), record.get("P_method"))
                  for year, zones in (accepted.get("роки") or {}).items()
                  for record in zones.values() if isinstance(record, dict) and record.get("zone_id"))


def підготувати(тека: Path, господарство: str, поле: str, дія: dict,
               баланс: dict, книга_поля: dict, ґрунт_правила: dict) -> dict:
    """Звірити кандидата Р2 з точними входами чинного правила цього прогону."""
    тека = Path(тека)
    г = тека / "знімок_сезону" / господарство
    первинний_корінь = Path(_read(тека / "параметри.json").get("знімок") or "") / господарство
    h = г / поле / "історія"
    soil, general, nutrition = (h / f"{name}.json" for name in ("ґрунт", "загальне", "живлення"))
    h0 = первинний_корінь / поле / "історія"
    soil0, general0, nutrition0 = (h0 / f"{name}.json" for name in ("ґрунт", "загальне", "живлення"))
    if not all(p.is_file() for p in (soil, general, nutrition, soil0, general0, nutrition0)):
        return {"готове_до_приєднання": False, "прогалини": ["Р2: бракує прийнятих файлів ґрунту або історії"]}
    source = КОРІНЬ / "app/core/аналітика_поля/рушій.py"
    plan = КОРІНЬ / "app/core/живлення_плану.py"
    book_source = КОРІНЬ / "app/core/довідники/живлення_книги.json"
    soil_intake = КОРІНЬ / "app/core/прийом_ґрунту.py"
    producer = КОРІНЬ / "app/core/аналітика_поля/первинні_р2.py"
    try:
        _, _, accepted = знімок_прийнятих_аналізів(первинний_корінь / поле)
        _, _, accepted_view = знімок_прийнятих_аналізів(г / поле)
        if (_p_records(accepted) != _p_records(accepted_view) or
                not _selected_years_match(general, general0) or
                not _selected_years_match(nutrition, nutrition0)):
            raise ValueError("P, культура або урожай у сезонному зрізі не тотожні незміненому джерелу")
        critical = _literal(source, "КРИТ_P")
        keys = _literal(source, "КЛЮЧ_ПРОГРАМИ")
        book_keys = _literal(source, "КЛЮЧ_КНИГИ")
        rates = _literal(plan, "ВИНОС")
        crops = [name for name in книга_поля if not name.startswith("_")]
        if not crops or any(c not in critical or c not in keys or c not in book_keys or
                            keys[c] not in rates or "P2O5" not in rates[keys[c]] for c in crops):
            raise ValueError("культури чинної книги не мають точних констант Р2")
        practice = {}
        for folder in sorted(г.iterdir()):
            field_file = folder / "поле.json"
            if not folder.is_dir() or not field_file.is_file():
                continue
            history = folder / "історія"
            gen, nut = history / "загальне.json", history / "живлення.json"
            original_folder = первинний_корінь / folder.name
            field0 = original_folder / "поле.json"
            gen0, nut0 = original_folder / "історія" / "загальне.json", original_folder / "історія" / "живлення.json"
            if (not field0.is_file() or not _selected_years_match(gen, gen0) or
                    not _selected_years_match(nut, nut0)):
                raise ValueError("практика господарства в сезонному зрізі не тотожна первинному знімку")
            practice[folder.name] = {"поле_sha256": _sha(field0),
                                     "загальне_sha256": _sha(gen0), "живлення_sha256": _sha(nut0),
                                     "загальне_роки": _read(gen).get("роки") or {},
                                     "живлення_роки": _read(nut).get("роки") or {}}
        sha = {"ґрунт": _sha(soil0), "загальне": _sha(general0), "живлення": _sha(nutrition0),
               "рушій": _sha(source), "живлення_плану": _sha(plan), "книга_p_tbl": _sha(book_source)}
        return адаптувати_р2(
            господарство, поле, ґрунт_роки=accepted.get("роки") or {},
            загальне_роки=_read(general).get("роки") or {},
            живлення_роки=_read(nutrition).get("роки") or {},
            критичні_чинні={c: critical[c] for c in crops},
            винос_чинний={c: rates[keys[c]]["P2O5"] for c in crops},
            джерела_sha256=sha, виробник_sha256=_sha(producer), нормалізація_sha256=_sha(soil_intake),
            дія=дія, фактичне_правило={"P_Bray_гірша_зона": (ґрунт_правила.get("гірша_зона") or {}).get("P_Bray_норм"),
                                      "культури_книги": crops, "баланс_P_знак": баланс.get("знак"),
                                      "дія_створена": True, "зон": ґрунт_правила.get("зон"),
                                      "поля_господарства": list(practice),
                                      "макс_P_невідомі_роки": баланс.get("макс_по_роках") or {}},
            практика_господарства=practice, книга_p_tbl=(_read(book_source).get("таблиці") or {}).get("p_tbl"),
            ключі_книги=book_keys)
    except (KeyError, TypeError, ValueError, OSError) as error:
        return {"готове_до_приєднання": False,
                "прогалини": [f"Р2: не вдалося відтворити прийняті входи: {type(error).__name__}: {error}"]}
