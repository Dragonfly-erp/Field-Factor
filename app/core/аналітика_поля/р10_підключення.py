# -*- coding: utf-8 -*-
"""Адресні первинні ланки дії Р10 у чинному finding/v1.

Цей адаптер не рахує шкоду від ротації і не змінює правило рушія.
Він відтворює культуру й роки з прийнятої історії та точний рядок
попереднього довідника. Індекси врожайності в тексті дії потребують
окремих когортних фактів Р5, тому повним графом Р10 це не називається.
"""
from __future__ import annotations

import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from typing import Any, Mapping

from app.core.аналітика_поля import висновки as В
from app.core.аналітика_поля.р10_історія import _назва_для_довідника, _рік


def _sha_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _відмова(причина: str) -> dict:
    return {"готове_до_часткового_приєднання": False, "факти": [],
            "залежності_id_revision": [], "прогалини": [причина]}


def _число(value: Any) -> str:
    """Те саме відображення індексу, що рушій.ч(x, 2)."""
    rendered = f"{value:.2f}"
    if float(rendered) == 0:
        rendered = rendered.lstrip("-")
    return rendered.replace(".", ",").replace("-", "−")


def _зміст_року(year: int, record: Mapping[str, Any]) -> dict:
    return {"рік": year, "культура": record["культура"],
            "статус": record["статус"], "джерело": record["джерело"]}


def _факт_року(господарство: str, поле: str, year: int, record: Mapping[str, Any],
                path: str, file_sha: str, producer: dict) -> dict:
    content = _зміст_року(year, record)
    pointer = f"роки/{В.сег(year)}"
    return В._запис(
        "факт", В.ід(господарство, поле, "факт.історія.культура", str(year)),
        {"код": "історія.культура_року", "людською": f"Культура {year} року",
         "значення": record["культура"], "одиниця": "назва культури",
         "стан_значення": "відомо"},
        {"господарство_id": господарство, "поле_id": поле, "сезон": year},
        {"режим": "тепер", "дата_виміру": None, "дата_отримання_результату": None,
         "відомо_від": {"нижня": None, "верхня": None,
                        "статус": "час отримання історичного запису не встановлено"}},
        [{"source_id": f"{поле}/історія/загальне.json#{pointer}", "шлях": path,
          "рядок_або_json_path": pointer, "файл_sha256": file_sha,
          "запис_sha256": В.sha256(record), "підзначення_sha256": В.sha256(content),
          "статус_атрибутів": {"культура": "облік", "статус": "облік",
                               "джерело": "облік"}}],
        {"тип_доказу": "прийнятий історичний облік; не причинний вплив",
         "якість_фактів": "джерело і статус записані"},
        {"факти": [], "правила": []}, producer,
        {"підзначення": content})


def _факт_довідника(господарство: str, поле: str, crop: str, minimum: int,
                    row: Mapping[str, Any], number: int,
                    path: str, file_sha: str, producer: dict) -> dict:
    content = {"crop": crop, "minReturnYears": minimum}
    return В._запис(
        "факт", В.ід(господарство, поле, "довідник.Р10.рядок", crop),
        {"код": "довідник.Р10.інтервал", "людською": f"Попередній орієнтир повернення: {crop}",
         "значення": minimum, "одиниця": "років", "стан_значення": "оцінено",
         "статус_методу": "попередній; не затверджений Власником"},
        {"господарство_id": господарство, "поле_id": поле},
        {"режим": "тепер"},
        [{"source_id": f"{path}#рядок/{number}", "шлях": path,
          "рядок_або_json_path": f"рядок/{number}", "файл_sha256": file_sha,
          "запис_sha256": В.sha256(row), "підзначення_sha256": В.sha256(content),
          "статус_атрибутів": {"minReturnYears": "оцінено, попередній довідник"}}],
        {"тип_доказу": "довідковий поріг; історичну шкоду не доводить",
         "якість_фактів": "статус попередній"},
        {"факти": [], "правила": []}, producer,
        {"підзначення": content})


def підготувати(тека: Path, знімок: Path, господарство: str, поле: str,
               дія: Mapping[str, Any], канон_дія: Mapping[str, Any],
               факти_прогону: Mapping[str, Any], довідник: Path,
               *, дата_знань: str | None = None) -> dict:
    """Повернути точні первинні факти Р10 для часткового приєднання до дії.

    Повна залежність потребує також фактів когортних медіан/індексів, які
    використані у «підстава» та «природа» дії. До їх появи caller мусить
    лишити «розкладено_на_факти» частковим.
    """
    if дія.get("правило") != "Р10" or (канон_дія.get("твердження") or {}).get("код") != "дія.Р10":
        return _відмова("Р10: не та дія або канонічний код")
    if (канон_дія.get("твердження") or {}).get("людською") != дія.get("що"):
        return _відмова("Р10: дія не збігається з канонічним твердженням")
    presentation = ((канон_дія.get("подання") or {}).get("запис") or {})
    if (presentation.get("підстава") != дія.get("підстава")
            or presentation.get("що") != дія.get("що")
            or (дія.get("інсайт") is not None and presentation.get("інсайт") != дія["інсайт"])):
        return _відмова("Р10: подання і фактична дія розійшлись")
    scope = канон_дія.get("область") or {}
    if scope.get("господарство_id") != господарство or scope.get("поле_id") != поле:
        return _відмова("Р10: канонічна дія належить іншому полю")
    if not isinstance(факти_прогону, Mapping) or not isinstance(факти_прогону.get("сезони"), list):
        return _відмова("Р10: похідний ряд сезонів відсутній")
    тека, знімок, довідник = Path(тека), Path(знімок), Path(довідник)
    params_path = тека / "параметри.json"
    if not params_path.is_file():
        return _відмова("Р10: параметри прогону відсутні")
    try:
        params = json.loads(params_path.read_text("utf-8-sig"))
        if (params.get("господарство") != господарство
                or int(params.get("рік")) != int(scope.get("сезон"))
                or Path(params["знімок"]).resolve() != (тека / "знімок_сезону").resolve()
                or Path(params["_знімок_вихідний"]).resolve() != знімок.resolve()):
            return _відмова("Р10: область дії, прогін і первинний знімок не збігаються")
    except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError):
        return _відмова("Р10: параметри прогону непридатні")
    # Історичний запис без часу отримання не стає жорстким фактом «на дату».
    if дата_знань or params.get("дата_знань"):
        return _відмова("Р10: дата отримання історичного запису невідома; режим на дату не доведений")
    view = тека / "знімок_сезону" / господарство / поле / "історія" / "загальне.json"
    origin = знімок / господарство / поле / "історія" / "загальне.json"
    derived = тека / "дані" / f"факти_{поле}.json"
    if not all(path.is_file() for path in (view, origin, derived, довідник)):
        return _відмова("Р10: бракує прийнятого, первинного, похідного файла або довідника")
    try:
        source_years = json.loads(origin.read_text("utf-8-sig"))["роки"]
        selected_years = json.loads(view.read_text("utf-8-sig"))["роки"]
        saved_facts = json.loads(derived.read_text("utf-8-sig"))
        if not all(isinstance(x, Mapping) for x in (source_years, selected_years, saved_facts)):
            raise ValueError("структура років або фактів не є картою")
        if saved_facts.get("сезони") != факти_прогону["сезони"]:
            raise ValueError("похідний ряд не тотожний збереженому файлу фактів")
        with довідник.open("r", encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
        if not rows or len({r.get("crop") for r in rows}) != len(rows):
            raise ValueError("довідник Р10 порожній або має дубль культури")
        by_crop: dict[str, list[tuple[int, Mapping[str, Any], Mapping[str, Any]]]] = defaultdict(list)
        all_years = set()
        previous_year = None
        for season in факти_прогону["сезони"]:
            year = _рік(season.get("рік")) if isinstance(season, Mapping) else None
            if year is None or (previous_year is not None and year <= previous_year):
                raise ValueError("похідні сезони не зростають за роком")
            previous_year = year
            all_years.add(str(year))
            if year > int(scope.get("сезон")):
                raise ValueError("сезон з майбутнього")
            raw, accepted = source_years.get(str(year)), selected_years.get(str(year))
            if not isinstance(raw, Mapping) or raw != accepted or raw.get("культура") != season.get("культура"):
                raise ValueError("прийнятий рік або культура не збігається з первинним")
            raw_yield = raw.get("урожай_т_га")
            used_yield = (float(raw_yield) if isinstance(raw_yield, (int, float))
                          and not isinstance(raw_yield, bool) and raw_yield > 0 else None)
            if used_yield != season.get("урожай"):
                raise ValueError("похідний урожай не збігається з первинним роком")
            if any(not isinstance(raw.get(k), str) or not raw[k].strip() for k in ("статус", "джерело")):
                raise ValueError("первинний рік без статусу або джерела")
            if season["культура"] not in (None, "Чорний пар"):
                by_crop[season["культура"]].append((year, raw, season))
        if {str(y) for y in selected_years if _рік(y) is not None and int(y) <= int(scope["сезон"])} != all_years:
            raise ValueError("набір прийнятих років не збігається з похідним рядом")
        matches = []
        for crop, entries in by_crop.items():
            if len(entries) < 2:
                continue
            reference_crop = _назва_для_довідника(crop)
            row_matches = [(n, row) for n, row in enumerate(rows, 2) if row["crop"] == reference_crop]
            if len(row_matches) != 1:
                continue
            number, row = row_matches[0]
            minimum = int(row["minReturnYears"])
            years = [y for y, _, _ in entries]
            observed = min(b - a for a, b in zip(years, years[1:]))
            if not 1 <= minimum <= 20 or observed >= minimum:
                continue
            text = f"{crop} — не частіше ніж раз на {minimum} " + ("роки" if minimum < 5 else "років")
            index_values = {y: s.get("індекс") for y, _, s in entries}
            basis = (f"{crop.lower()} у {', '.join(map(str, years))} (найменший інтервал {observed}); на полі: " +
                     ", ".join(f"{y} — {_число(value)}" for y, value in sorted(index_values.items()) if value) +
                     f" медіани; таблиця ротації: не раніше ніж через {minimum}")
            insight = f"{crop} повертається частіше за таблицю ротації"
            if (дія.get("що") == text and дія.get("підстава") == basis
                    and presentation.get("інсайт") == insight):
                matches.append((crop, entries, reference_crop, minimum, row, number, years, observed))
        if len(matches) != 1:
            raise ValueError("дію Р10 не відтворено однозначно з історії та таблиці")
        crop, entries, reference_crop, minimum, row, number, years, observed = matches[0]
        producer = {"модуль": "аналітика_поля/р10_підключення.py",
                    "код_sha256": _sha_file(Path(__file__))}
        history_sha, table_sha = _sha_file(origin), _sha_file(довідник)
        history_path = f"{господарство}/{поле}/історія/загальне.json"
        table_path = "довідники_ротації/інтервали_повернення.csv"
        facts = [_факт_року(господарство, поле, y, raw, history_path, history_sha, producer)
                 for y, raw, _ in entries]
        facts.append(_факт_довідника(господарство, поле, reference_crop, minimum, row, number,
                                    table_path, table_sha, producer))
        return {"готове_до_часткового_приєднання": True,
                "факти": facts,
                "залежності_id_revision": [В.посилання(f) for f in facts],
                "прогалини": ["Р10: індекси врожайності в підставі дії потребують фактів когорт Р5"],
                "предметний_розклад": {"культура": crop, "роки": years,
                                       "найменший_інтервал_років": observed,
                                       "рядок_довідника": reference_crop,
                                       "орієнтир_років": minimum,
                                       "джерела": [f["id"] for f in facts],
                                       "джерела_id_revision": [В.посилання(f) for f in facts]}}
    except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError) as error:
        return _відмова(f"Р10: первинний маршрут не доведено: {type(error).__name__}: {error}")
