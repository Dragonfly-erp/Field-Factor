# -*- coding: utf-8 -*-
"""Адресні когортні факти для індексів у дії Р10.

Приймає лише граф Р5, щойно відтворений з повного знімка господарства.
Порівняння з когортою не приписує короткому інтервалу причинної шкоди.
"""
from __future__ import annotations

import hashlib
import json
import math
import statistics
from pathlib import Path
from typing import Any, Mapping, Sequence

from app.core.аналітика_поля import висновки as В
from app.core.аналітика_поля.р10_підключення import _число

_БЕЗПЕЧНІ_ПОЯСНЕННЯ = {
    "граф Р5 цього поля не підтверджений", "культура або роки Р10 відсутні",
    "роки Р10 неоднозначні", "сезони неоднозначні",
    "повний знімок господарства недоступний",
    "сезон Р10 не збігається з похідними фактами",
    "когорти культури-року немає у графі Р5",
    "знаменник когорти не збігається з повним знімком",
    "первинний член когорти змінився або не адресований",
    "індекс Р10 не відтворено з точного урожаю й медіани",
}


def _sha_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _відмова(reason: str) -> dict:
    return {"готове_до_приєднання": False, "факти": [],
            "залежності_id_revision": [], "прогалини": [reason]}


def підготувати(знімок: Path, господарство: str, поле: str,
               сезони: Sequence[Mapping[str, Any]], розклад_р10: Mapping[str, Any],
               граф_р5: Mapping[str, Any] | None,
               *, дія: Mapping[str, Any] | None = None,
               канон_дія: Mapping[str, Any] | None = None) -> dict:
    """Звірити індекси Р10 з повною когортою Р5 і первинними роками.

    Caller має передати граф з ``р5_докази.відтворити`` цього самого прогону.
    Відсутній граф або будь-яка невідтворена ланка залишає дію частковою.
    """
    if not isinstance(граф_р5, Mapping):
        return _відмова("Р10: повний граф когорт Р5 цього прогону відсутній")
    try:
        знімок = Path(знімок)
        if (граф_р5.get("схема") != "fieldfactor.r5.evidence/v1"
                or граф_р5.get("стан") != "відтворено_з_первинних"
                or граф_р5.get("господарство_sha256") != В.sha256(господарство)
                or граф_р5.get("поле_sha256") != В.sha256(поле)
                or not граф_р5.get("revision")):
            raise ValueError("граф Р5 цього поля не підтверджений")
        crop, years = розклад_р10["культура"], розклад_р10["роки"]
        if not isinstance(crop, str) or not crop or not isinstance(years, list) or len(years) < 2:
            raise ValueError("культура або роки Р10 відсутні")
        if len(years) != len(set(years)) or any(type(y) is not int for y in years):
            raise ValueError("роки Р10 неоднозначні")
        by_year = {int(s["рік"]): s for s in сезони if isinstance(s, Mapping)
                   and str(s.get("рік", "")).isdigit()}
        if len(by_year) != len(сезони):
            raise ValueError("сезони неоднозначні")
        graph_rows = {(int(g["рік"]), g["культура_sha256"]): g
                      for g in граф_р5["джерела"]}
        field_dirs = sorted(p for p in (знімок / господарство).iterdir()
                            if p.is_dir() and (p / "поле.json").is_file())
        if not field_dirs or not any(p.name == поле for p in field_dirs):
            raise ValueError("повний знімок господарства недоступний")
        facts = []
        producer = {"модуль": "аналітика_поля/р10_когорти.py",
                    "код_sha256": _sha_file(Path(__file__))}
        for year in years:
            season = by_year.get(year)
            if not season or season.get("культура") != crop:
                raise ValueError("сезон Р10 не збігається з похідними фактами")
            # Рушій виводить лише визначені індекси; роки без індексу
            # доводяться первинним фактом року, але не когортним фактом.
            if season.get("індекс") is None:
                continue
            cohort = graph_rows.get((year, В.sha256(crop)))
            if cohort is None:
                raise ValueError("когорти культури-року немає у графі Р5")
            members = []
            for directory in field_dirs:
                path = directory / "історія" / "загальне.json"
                if not path.is_file():
                    continue
                record = json.loads(path.read_text("utf-8-sig")).get("роки", {}).get(str(year))
                if not isinstance(record, Mapping) or record.get("культура") != crop:
                    continue
                value = record.get("урожай_т_га")
                if not isinstance(value, (int, float)) or isinstance(value, bool) or value <= 0:
                    continue
                members.append((directory.name, float(value), path, record))
            graph_members = cohort.get("члени") or []
            if len(members) < 3 or len(members) != cohort.get("n") or len(members) != len(graph_members):
                raise ValueError("знаменник когорти не збігається з повним знімком")
            graph_by_field = {m["поле_sha256"]: m for m in graph_members}
            source_refs = []
            for member_field, value, path, record in members:
                member = graph_by_field.get(В.sha256(member_field))
                pointer = f"роки/{В.сег(year)}"
                if (member is None
                        or member.get("source_id") != f"{member_field}/історія/загальне.json#{pointer}"
                        or member.get("запис_культура_sha256") != В.sha256(crop)
                        or member.get("запис_урожай_sha256") != В.sha256(record["урожай_т_га"])
                        or member.get("файл_sha256") != _sha_file(path)):
                    raise ValueError("первинний член когорти змінився або не адресований")
                source_refs.append({"source_id": member["source_id"],
                                    "шлях": f"{господарство}/{member_field}/історія/загальне.json",
                                    "рядок_або_json_path": pointer,
                                    "файл_sha256": member["файл_sha256"],
                                    "підзначення_sha256": В.sha256({"культура": crop,
                                                                     "урожай_т_га": record["урожай_т_га"]})})
            median = statistics.median(value for _, value, _, _ in members)
            target = next((v for f, v, _, _ in members if f == поле), None)
            if (target is None or not math.isclose(median, cohort["медіана_т_га"], rel_tol=1e-12)
                    or not math.isclose(target / median, season["індекс"], rel_tol=1e-12)
                    or season.get("полів") != len(members)
                    or season.get("медіана") != round(median, 2)
                    or season.get("урожай") != target):
                raise ValueError("індекс Р10 не відтворено з точного урожаю й медіани")
            content = {"рік": year, "культура": crop, "урожай_т_га": target,
                       "медіана_т_га": median, "полів": len(members), "індекс": target / median,
                       "члени": [{"source_id": r["source_id"],
                                   "підзначення_sha256": r["підзначення_sha256"]}
                                  for r in source_refs], "граф_Р5_revision": граф_р5["revision"]}
            facts.append(В._запис(
                "факт", В.ід(господарство, поле, "факт.Р10.індекс_когорти", str(year)),
                {"код": "історія.індекс_когорти", "людською": f"Індекс {crop} {year} проти когорти",
                 "значення": target / median, "одиниця": "частка медіани", "стан_значення": "оцінено"},
                {"господарство_id": господарство, "поле_id": поле, "сезон": year, "культура": crop},
                {"режим": "тепер", "відомо_від": {"статус": "час отримання історичних записів не встановлено"}},
                source_refs,
                {"тип_доказу": "історичне порівняння з повною когортою культури-року",
                 "причинність": "вплив інтервалу ротації і майбутній ефект не доведено"},
                {"факти": [], "правила": [{"правило_id": "Р5", "граф_revision": граф_р5["revision"]}]},
                producer, content, предметний_розклад=content))
        # Повне «так» в каноні дозволене лише після звірки обох текстів,
        # що містять індекси, та всіх адресних id@revision.
        full = False
        if дія is not None and канон_дія is not None:
            values = [(y, by_year[y]["індекс"]) for y in years]
            interval = розклад_р10["найменший_інтервал_років"]
            minimum = розклад_р10["орієнтир_років"]
            expected_basis = (f"{crop.lower()} у {', '.join(map(str, years))} "
                              f"(найменший інтервал {interval}); на полі: "
                              + ", ".join(f"{y} — {_число(v)}" for y, v in values if v)
                              + f" медіани; таблиця ротації: не раніше ніж через {minimum}")
            expected_nature = (
                "таблиця ротації без затвердження Власником (статус «попередній»); "
                f"користь невідома: сезонів культури на полі — {len(years)}, "
                f"з орієнтиром — {sum(bool(v) for _, v in values)} ("
                + ", ".join(_число(v) for _, v in values if v)
                + " медіани); вплив короткого інтервалу від рівня поля й погоди років не відділити")
            presentation = (канон_дія.get("подання") or {}).get("запис") or {}
            full = (дія.get("правило") == "Р10"
                    and дія.get("підстава") == expected_basis
                    and дія.get("природа") == expected_nature
                    and presentation.get("підстава") == expected_basis
                    and presentation.get("природа") == expected_nature
                    and (канон_дія.get("твердження") or {}).get("код") == "дія.Р10")
        return {"готове_до_приєднання": True,
                "готове_до_повного_розкладу": full,
                "факти": facts,
                "залежності_id_revision": [В.посилання(f) for f in facts],
                "прогалини": [] if full else ["Р10: текст підстави й природи дії не звірено з когортними індексами"]}
    except (OSError, UnicodeError, ValueError, KeyError, TypeError, AttributeError,
            ZeroDivisionError, OverflowError) as exc:
        # Текст системної помилки може містити абсолютний шлях до приватного
        # знімка. У канонічний результат пропускаємо тільки власні сталі коди.
        причина = str(exc) if type(exc) is ValueError and str(exc) in _БЕЗПЕЧНІ_ПОЯСНЕННЯ else type(exc).__name__
        return _відмова(f"Р10: когортні індекси не доведено: {причина}")
