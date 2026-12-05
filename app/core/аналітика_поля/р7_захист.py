# -*- coding: utf-8 -*-
"""Первинний зріз Р7: фактичні обробки, не фітосанітарне ураження.

Відтворює тільки чинну гілку лічби фунгіцидних/інсектицидних препаратів
і проходів. Не оцінює потребу обробки, ефективність або урожайний вплив.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from app.core.аналітика_поля import висновки as В


def _sha_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _відмова(reason: str) -> dict:
    return {"готове_до_приєднання": False, "факти": [],
            "залежності_id_revision": [], "прогалини": [reason]}


def _fact(г: str, f: str, kind: str, key: str, claim: dict, scope: dict,
          source: dict, content: dict, producer: dict) -> dict:
    return В._запис(
        "факт", В.ід(г, f, "факт.Р7." + kind, key), claim,
        {"господарство_id": г, "поле_id": f, **scope},
        {"режим": "тепер", "відомо_від": {"статус": "час отримання історичного журналу не встановлено"}},
        [source], {"тип_доказу": "облік операції або рядок каталогу; ураження не виміряно",
                   "причинність": "обробка не доводить наявність шкідливого об'єкта чи ефект"},
        {"факти": [], "правила": []}, producer, content)


def підготувати(господарство: str, поле: str, сезон: int,
               первинний: Path, прийнятий: Path, каталог: Path,
               дія: Mapping[str, Any], канон_дія: Mapping[str, Any],
               *, дата_знань: str | None = None) -> dict:
    """Звірити Р7 із повним прийнятим журналом та чинним каталогом.

    Повертає факти всіх подій останнього року, щоб довести і знаменник
    лічби, і виключення гербіцидів/десикантів, а також використані рядки
    каталогу. Без точного джерела або тексту дії — fail closed.
    """
    if дата_знань:
        return _відмова("Р7: час отримання журналу невідомий; режим на дату не доведений")
    if type(сезон) is not int or not isinstance(дія, Mapping) or not isinstance(канон_дія, Mapping):
        return _відмова("Р7: непридатна область або дія")
    primary, selected, catalog = Path(первинний), Path(прийнятий), Path(каталог)
    if not all(path.is_file() for path in (primary, selected, catalog)):
        return _відмова("Р7: первинний, прийнятий журнал або каталог відсутній")
    try:
        raw = json.loads(primary.read_text("utf-8-sig"))
        view = json.loads(selected.read_text("utf-8-sig"))
        cat = json.loads(catalog.read_text("utf-8-sig"))
        raw_years, view_years, rows = raw["роки"], view["роки"], cat["препарати"]
        if not isinstance(raw_years, dict) or not isinstance(view_years, dict) or not isinstance(rows, list):
            raise ValueError("роки або каталог не є потрібною структурою")
        accepted = {y: row for y, row in raw_years.items()
                    if str(y).isdigit() and int(y) <= сезон}
        if accepted != view_years:
            raise ValueError("прийнятий захист не збігається з первинним на сезон")
        if any(not str(y).isdigit() or int(y) > сезон or not isinstance(v, Mapping)
               for y, v in view_years.items()):
            raise ValueError("рік журналу непридатний")
        by_name: dict[str, tuple[int, dict]] = {}
        for n, row in enumerate(rows):
            if not isinstance(row, dict) or not isinstance(row.get("назва"), str) or not row["назва"]:
                raise ValueError("рядок каталогу без назви")
            if row["назва"] in by_name:
                raise ValueError("повторна назва в каталозі")
            by_name[row["назва"]] = (n, row)
        relevant = [(int(y), year) for y, year in view_years.items()
                    if isinstance(year.get("_події"), list) and year["_події"]]
        if not relevant:
            raise ValueError("у журналі немає подій захисту")
        year, year_record = max(relevant, key=lambda item: item[0])
        events = year_record["_події"]
        if any(not isinstance(e, Mapping) for e in events):
            raise ValueError("подія захисту непридатна")
        if any(e.get("дата") for e in events):
            raise ValueError("дія Р7 каже, що дат немає, але журнал має дату")
        if any(any("огляд" in str(k).lower() or "поріг" in str(k).lower() for k in obj)
               for obj in [year_record, *events]):
            raise ValueError("журнал містить огляд або поріг; текст Р7 не відтворено")
        event_ids = [e.get("event_id") for e in events if e.get("event_id")]
        if len(event_ids) != len(set(event_ids)):
            raise ValueError("повторний event_id")
        classified = []
        for index, event in enumerate(events):
            name = event.get("препарат")
            match = by_name.get(name)
            catalog_class = match[1].get("клас") if match else None
            chosen = catalog_class or event.get("клас")
            classified.append((index, event, match, chosen))
        selected_events = [item for item in classified if item[3] in ("фунгіцид", "інсектицид")]
        journal_class_count = sum(1 for _, _, match, chosen in classified
                                  if chosen and (not match or not match[1].get("клас")))
        passes = sorted({str(item[1].get("слот")) for item in selected_events})
        basis = (f"{year}: {len(selected_events)} фунгіцидних та інсектицидних препаратів "
                 f"у {len(passes)} проходах (за каталогом або класом журналу; десикант не враховано); "
                 "дат, оглядів і порогів у даних немає — чи обробки були за потребою, невідомо")
        presentation = (канон_дія.get("подання") or {}).get("запис") or {}
        scope = канон_дія.get("область") or {}
        claim = канон_дія.get("твердження") or {}
        if (дія.get("правило") != "Р7" or дія.get("що") != "Захист — за оглядами й порогами"
                or дія.get("підстава") != basis
                or claim.get("код") != "дія.Р7" or claim.get("людською") != дія["що"]
                or scope.get("господарство_id") != господарство or scope.get("поле_id") != поле
                or scope.get("сезон") != сезон
                or presentation.get("підстава") != basis or presentation.get("що") != дія["що"]):
            raise ValueError("канонічна дія Р7 не збігається з первинною лічбою")
        producer = {"модуль": "аналітика_поля/р7_захист.py", "код_sha256": _sha_file(Path(__file__))}
        primary_sha, catalog_sha = _sha_file(primary), _sha_file(catalog)
        facts = []
        year_content = {"рік": year, "подій": len(events), "у_лічбі": len(selected_events),
                        "проходів": len(passes),
                        "event_ids": [e.get("event_id") or f"{year}#{i}" for i, e in enumerate(events)]}
        path = f"{господарство}/{поле}/історія/захист.json"
        pointer = f"роки/{В.сег(year)}"
        facts.append(_fact(господарство, поле, "рік", str(year),
                           {"код": "захист.р7.рік", "людською": f"Журнал захисту {year}",
                            "значення": year_content, "стан_значення": "відомо"},
                           {"сезон": year},
                           {"source_id": f"{path}#{pointer}", "шлях": path,
                            "рядок_або_json_path": pointer, "файл_sha256": primary_sha,
                            "запис_sha256": В.sha256(year_record),
                            "підзначення_sha256": В.sha256(year_content)},
                           year_content, producer))
        catalog_facts = {}
        for i, event, match, chosen in classified:
            ep = f"роки/{В.сег(year)}/_події/{i}"
            content = {"рік": year, "позиція": i, "event_id": event.get("event_id"),
                       "препарат": event.get("препарат"), "клас_у_журналі": event.get("клас"),
                       "клас_за_каталогом": match[1].get("клас") if match else None,
                       "клас_для_лічби": chosen,
                       "джерело_класу": "каталог" if match and match[1].get("клас") else "журнал",
                       "слот": event.get("слот"),
                       "дата": event.get("дата")}
            facts.append(_fact(господарство, поле, "подія", str(event.get("event_id") or f"{year}#{i}"),
                               {"код": "захист.р7.подія", "людською": "Фактичний запис обробки",
                                "значення": content, "стан_значення": "відомо"},
                               {"сезон": year},
                               {"source_id": f"{path}#{ep}", "шлях": path,
                                "рядок_або_json_path": ep, "файл_sha256": primary_sha,
                                "запис_sha256": В.sha256(event),
                                "підзначення_sha256": В.sha256(content)},
                               content, producer))
            if match and match[0] not in catalog_facts:
                n, row = match
                cp = f"препарати/{n}"
                catalog_content = {"назва": row["назва"], "клас": row.get("клас")}
                catalog_facts[n] = _fact(
                    господарство, поле, "каталог", row["назва"],
                    {"код": "захист.р7.каталог", "людською": "Клас препарату за каталогом",
                     "значення": catalog_content, "стан_значення": "довідково"},
                    {},
                    {"source_id": f"app/core/довідники/звірені_препарати.json#{cp}",
                     "шлях": "app/core/довідники/звірені_препарати.json",
                     "рядок_або_json_path": cp, "файл_sha256": catalog_sha,
                     "запис_sha256": В.sha256(row),
                     "підзначення_sha256": В.sha256(catalog_content)},
                    catalog_content, producer)
        facts.extend(catalog_facts[n] for n in sorted(catalog_facts))
        refs = [В.посилання(f) for f in facts]
        return {"готове_до_приєднання": True, "факти": facts,
                "залежності_id_revision": refs, "прогалини": [],
                "предметний_розклад": {"рік": year, "подій": len(events),
                                       "фунгіцидних_інсектицидних_препаратів": len(selected_events),
                                       "проходів": len(passes), "класів_із_журналу": journal_class_count,
                                       "джерела_id_revision": refs,
                                       "межа": "журнал обробок не доводить огляди, ураження, ефективність чи вплив урожаю"}}
    except (OSError, UnicodeError, json.JSONDecodeError, KeyError, TypeError,
            ValueError, AttributeError) as error:
        # Текст OSError може містити абсолютний шлях приватного журналу.
        # Канонічна прогалина містить лише клас помилки без її аргументів.
        return _відмова(f"Р7: первинний маршрут не доведено: {type(error).__name__}")
