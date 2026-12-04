# -*- coding: utf-8 -*-
"""Простежувана матриця «чинник × напрям рішення» (R13, блок 4).

Це чисте перетворення структурованих записів, а не агрономічний солвер.
Зв'язок з рішенням виникає лише з явного посилання на напрям або з дії
чинного рушія, яка вже містить правило й площину. Однакова назва або близький
текст не є доказом зв'язку. Оцінки історичного впливу не стають прогнозом
користі майбутнього заходу.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any


СХЕМА = "fieldfactor.factor-decision-relevance/v1"
ДЖЕРЕЛО_ПРІОРИТЕТУ = "чинна дія: черговість.py:ранжувати → дія.місце"

# Таксономія споживачів: ПРАВИЛА/08 §8 та V2/03 §3; це не перелік
# придатних для конкретного поля заходів.
НАПРЯМИ = (
    "ротація", "генетика", "норма_сівби", "строк_сівби", "живлення",
    "захист", "обробіток", "збирання", "управління_знаннями",
)

# Площини є виходом чинного app/core/аналітика_поля/рушій.py, не
# класифікуються тут за вільним текстом дії. Р9 має два одержувачі в
# ядро.py:приєднати_висновки; це відображено окремо.
ПЛОЩИНА_НАПРЯМИ = {
    "Ротація": ("ротація",),
    "Ротація / захист": ("ротація", "захист"),
    "Захист": ("захист",),
    "Живлення": ("живлення",),
    "Живлення — меліорація": ("живлення",),
    "Обробіток": ("обробіток",),
    "Обробіток, живлення": ("обробіток", "живлення"),
    # Загальна «Сівба» не доводить, який саме параметр рішення заторкнуто.
    "Сівба — сорт": ("генетика",),
    "Сівба — генетика": ("генетика",),
    "Сівба — норма": ("норма_сівби",),
    "Сівба — строк": ("строк_сівби",),
    "Збирання": ("збирання",),
    "Управління знаннями": ("управління_знаннями",),
}

# Класи інструментів, а не назви продуктів, норми чи строки операцій.
КЛАС_ІНСТРУМЕНТА = {
    "ротація": "розміщення культури / послідовність культур",
    "генетика": "ознаки сорту або гібрида",
    "норма_сівби": "параметр густоти посіву",
    "строк_сівби": "вікно сівби",
    "живлення": "стратегія живлення або меліорації",
    "захист": "стратегія захисту",
    "обробіток": "система обробітку",
    "збирання": "організація збирання",
    "управління_знаннями": "вимірювання або перевірка даних",
}


def _текст(value: Any) -> str | None:
    value = str(value).strip() if value is not None else ""
    return value or None


def _список(value: Any) -> list[Any]:
    if value is None:
        return []
    if isinstance(value, (str, bytes)):
        return [value]
    if isinstance(value, Sequence):
        return list(value)
    return [value]


def _посилання(запис: Mapping[str, Any]) -> dict[str, Any]:
    return {"finding_id": запис.get("finding_id"), "revision": запис.get("revision"),
            "ключ_інсайту": запис.get("ключ_інсайту"), "правило": запис.get("правило"),
            "method_id": запис.get("method_id"), "чинник": запис.get("чинник") or запис.get("factor_id"),
            "висновок": запис.get("висновок"), "база": запис.get("база"),
            "значення_поля": запис.get("значення_поля"), "p": запис.get("p"), "q": запис.get("q"),
            "поле_сезонів": запис.get("поле_сезонів"), "полів": запис.get("полів"),
            "бракує": запис.get("бракує"), "для_поля": запис.get("для_поля"),
            "доказ": запис.get("доказ"), "площина": запис.get("площина"),
            "джерела": запис.get("первинні_джерела") or запис.get("джерела") or []}


def _id_чинника(запис: Mapping[str, Any], номер: int) -> str:
    # Позиційний резерв позначено явно: він не є стабільним finding ID.
    return (_текст(запис.get("factor_id") or запис.get("чинник") or запис.get("finding_id"))
            or f"неідентифікований_чинник_{номер}")


def _id_дії(запис: Mapping[str, Any], номер: int) -> str:
    return (_текст(запис.get("finding_id") or запис.get("ключ_інсайту"))
            or f"неідентифікована_дія_{номер}")


def _напрями_чинника(запис: Mapping[str, Any]) -> list[str]:
    # Тільки структурована декларація. Площина оцінки в грошах описує
    # походження оцінки, а не придатність майбутнього рішення.
    raw = запис.get("напрями_рішень") or запис.get("decision_directions") or []
    return [x for x in (_текст(v) for v in _список(raw)) if x in НАПРЯМИ]


def _стани_рішень(запис: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    raw = запис.get("стани_рішень") or {}
    if not isinstance(raw, Mapping):
        raise TypeError("стани_рішень must be a mapping")
    allowed = {"не_застосовується", "без_зміни_за_наявними_даними", "потрібні_дані", "релевантно"}
    result = {}
    for direction, state in raw.items():
        if direction not in НАПРЯМИ or not isinstance(state, Mapping) or state.get("стан") not in allowed:
            raise ValueError("стани_рішень: unknown direction or state")
        if not _текст(state.get("чому")):
            raise ValueError("стани_рішень: explicit state requires reason")
        result[direction] = {"стан": state["стан"], "чому": state["чому"],
                             "джерело": state.get("джерело")}
    return result


def _напрями_дії(дія: Mapping[str, Any]) -> tuple[str, ...]:
    if дія.get("правило") == "Р9":
        return ("ротація", "захист")
    return ПЛОЩИНА_НАПРЯМИ.get(дія.get("площина"), ())


def _статус_дії(дія: Mapping[str, Any]) -> str:
    if дія.get("тип") == "зберегти":
        return "без_зміни_за_наявними_даними"
    if дія.get("тип") == "знання":
        return "потрібні_дані" if дія.get("пропуск_даних") else "потрібна_перевірка"
    return "релевантно" if дія.get("тип") == "дія" else "статус_дії_не_визначено"


def _пріоритет_дії(дія: Mapping[str, Any]) -> dict[str, Any]:
    місце = дія.get("місце")
    if isinstance(місце, int) and not isinstance(місце, bool) and місце > 0:
        return {"місце": місце, "стан": "успадковано", "джерело": ДЖЕРЕЛО_ПРІОРИТЕТУ,
                "новий_бал": None}
    return {"місце": None, "стан": "не_ранжовано", "джерело": None, "новий_бал": None}


def _без_пріоритету() -> dict[str, Any]:
    return {"місце": None, "стан": "не_ранжовано", "джерело": None, "новий_бал": None}


def _ключ_черги(row: Mapping[str, Any]) -> tuple[Any, ...]:
    place = (row.get("пріоритет") or {}).get("місце")
    return (place is None, place if place is not None else 0,
            str(row.get("дія_id") or row.get("дії_id") or ""),
            str(row.get("factor_id") or ""), str(row.get("напрям_рішення") or ""))


def _джерела_звязку(джерело: str, запис: Mapping[str, Any]) -> list[dict[str, Any]]:
    if джерело == "дія":
        return [{"тип": "чинне_правило_дії", "модуль": "рушій.py",
                 "правило": запис.get("правило"), "площина": запис.get("площина"),
                 "finding_id": запис.get("finding_id"), "revision": запис.get("revision")}]
    return [{"тип": "явний_структурований_зв'язок_чинника",
             "factor_id": запис.get("factor_id") or запис.get("чинник"),
             "finding_id": запис.get("finding_id"), "revision": запис.get("revision"),
             "method_id": запис.get("method_id")}]


def побудувати_матрицю(
    фактори: Sequence[Mapping[str, Any]] = (),
    оцінки: Sequence[Mapping[str, Any]] = (),
    дії: Sequence[Mapping[str, Any]] = (),
    *,
    напрями: Sequence[str] = НАПРЯМИ,
) -> dict[str, Any]:
    """Зібрати повну матрицю з факторів, історичних оцінок та дій ядра.

    `фактори` можуть задавати `напрями_рішень` і `пов'язані_дії` (стабільні
    finding_id/ключі). `оцінки` приймають записи `гроші.json#оцінки` без
    переосмислення чисел. `дії` приймають `результат.json#поля/<поле>/дії`.
    Якщо явного зв'язку немає, клітина лишається не оціненою. Дія без
    факторного посилання стає окремим «сигналом правила», а не вдаваним
    біологічним чинником. Жоден рядок не містить майбутньої прибавки.
    """
    for назва, записи in (("фактори", фактори), ("оцінки", оцінки), ("дії", дії)):
        if not isinstance(записи, Sequence) or isinstance(записи, (str, bytes)):
            raise TypeError(f"{назва}: expected sequence of mappings")
        if not all(isinstance(x, Mapping) for x in записи):
            raise TypeError(f"{назва}: each record must be a mapping")
    if len(set(напрями)) != len(напрями) or any(x not in НАПРЯМИ for x in напрями):
        raise ValueError("напрями: unknown or duplicate direction")

    rows: list[dict[str, Any]] = []
    source_rows = list(фактори) + list(оцінки)
    by_id: dict[str, dict[str, Any]] = {}
    for номер, запис in enumerate(source_rows, 1):
        fid = _id_чинника(запис, номер)
        if fid in by_id:
            row = by_id[fid]
            row["походження"].append(_посилання(запис))
            new_direction = (запис.get("напрям_впливу") or
                             (запис.get("питання") if запис.get("питання") in ("обмеження", "перевага") else None))
            if new_direction:
                if row["напрям_впливу"] == "невідомо":
                    row["напрям_впливу"] = new_direction
                elif row["напрям_впливу"] != new_direction:
                    row["напрям_впливу"] = "суперечливі_оцінки"
            row["явні_напрями"] = sorted(set(row["явні_напрями"]) | set(_напрями_чинника(запис)))
            row["пов'язані_дії"] = sorted(set(row["пов'язані_дії"]) |
                                          set(_текст(x) for x in _список(запис.get("пов'язані_дії")) if _текст(x)))
            row["стани_рішень"].update(_стани_рішень(запис))
            continue
        row = {"factor_id": fid, "тип_рядка": "чинник", "назва": запис.get("назва") or запис.get("що") or fid,
               "стан": ("немає_значення_поля" if запис.get("для_поля") else
                        "не_оцінено_методом" if запис.get("висновок") == "неможливо" else
                        запис.get("стан") or запис.get("висновок") or запис.get("статус") or "не_оцінено"),
               "методичний_висновок": запис.get("висновок"),
               "напрям_впливу": запис.get("напрям_впливу") or (запис.get("питання") if запис.get("питання") in ("обмеження", "перевага") else "невідомо"),
               "механізм": запис.get("механізм") or None,
               "чому_механізм_невідомий": None if запис.get("механізм") else "у структурованому записі механізм не наведено",
               "керованість": запис.get("керованість") or "не_оцінено",
               "підстава_стану": запис.get("бракує") or запис.get("чому") or запис.get("для_поля"),
               "явні_напрями": _напрями_чинника(запис),
               "стани_рішень": _стани_рішень(запис),
               "пов'язані_дії": [x for x in (_текст(v) for v in _список(запис.get("пов'язані_дії"))) if x],
               "походження": [_посилання(запис)]}
        rows.append(row)
        by_id[fid] = row

    action_links: dict[str, list[tuple[Mapping[str, Any], str]]] = {r["factor_id"]: [] for r in rows}
    orphan_actions: list[Mapping[str, Any]] = []
    for номер, дія in enumerate(дії, 1):
        aid = _id_дії(дія, номер)
        ids = {x for x in (_текст(v) for v in _список(дія.get("factor_ids") or дія.get("чинники"))) if x}
        linked = [r for r in rows if r["factor_id"] in ids or aid in r["пов'язані_дії"] or
                  (дія.get("finding_id") and дія.get("finding_id") == r["factor_id"])]
        if not linked:
            orphan_actions.append(дія)
            continue
        for row in linked:
            action_links[row["factor_id"]].append((дія, aid))

    signals: list[dict[str, Any]] = []
    for номер, дія in enumerate(orphan_actions, 1):
        aid = _id_дії(дія, номер)
        directions = _напрями_дії(дія)
        signals.append({"дія_id": aid, "стан": _статус_дії(дія), "напрями": list(directions),
                        "місце_чинної_дії": дія.get("місце"), "пріоритет": _пріоритет_дії(дія),
                        "клас_інструмента": {d: КЛАС_ІНСТРУМЕНТА[d] for d in directions},
                        "чому_напрям_невідомий": None if directions else "площина дії не визначає окремий параметр рішення",
                        "чого_бракує": дія.get("пропуск_даних") or дія.get("підстава") if дія.get("тип") == "знання" else None,
                        "причина_без_чинника": "дія не містить стабільного factor_id; зв'язок із перевіреними чинниками не доведено",
                        "походження": _посилання(дія), "доказ_зв'язку": _джерела_звязку("дія", дія)})

    cells: list[dict[str, Any]] = []
    opportunities: list[dict[str, Any]] = []
    questions: list[dict[str, Any]] = []
    for row in rows:
        fid = row["factor_id"]
        for напрям in напрями:
            linked = [(a, aid) for a, aid in action_links[fid] if напрям in _напрями_дії(a)]
            explicit = напрям in row["явні_напрями"]
            declared = row["стани_рішень"].get(напрям)
            if linked:
                # Кілька дій — окремі підстави, а не додані наслідки.
                states = [_статус_дії(a) for a, _ in linked]
                status = ("релевантно" if "релевантно" in states else
                          "потрібні_дані" if "потрібні_дані" in states else states[0])
                evidence = [_джерела_звязку("дія", a)[0] for a, _ in linked]
                action_ids = [aid for _, aid in linked]
            elif declared:
                status = declared["стан"]
                evidence = [{"тип": "явний_стан_рішення", "factor_id": fid,
                             "джерело": declared["джерело"], "походження_чинника": row["походження"]}]
                action_ids = []
            elif explicit:
                status = "релевантно_без_визначеної_дії"
                evidence = [_джерела_звязку("чинник", row["походження"][0])[0]]
                action_ids = []
            else:
                status = "не_оцінено"
                evidence = []
                action_ids = []
            reason = (declared["чому"] if declared and not linked else
                      "явний стан суперечить дії чинного правила — потрібна перевірка" if declared and linked and declared["стан"] in
                      ("не_застосовується", "без_зміни_за_наявними_даними") else
                      None if linked or explicit else "немає явного правила або зв'язку чинника з цим напрямом рішення")
            if declared and linked and declared["стан"] in ("не_застосовується", "без_зміни_за_наявними_даними"):
                status = "суперечливі_свідчення"
                evidence.append({"тип": "явний_стан_рішення", "factor_id": fid,
                                 "джерело": declared["джерело"], "стан": declared["стан"]})
            cell = {"factor_id": fid, "напрям_рішення": напрям, "статус": status,
                    "роль": "контекст_для_рішення" if linked or explicit or declared else "невідома",
                    "механізм": row["механізм"], "чому_механізм_невідомий": row["чому_механізм_невідомий"],
                    "керованість": row["керованість"], "клас_інструмента": КЛАС_ІНСТРУМЕНТА[напрям] if linked else None,
                    "дії_id": action_ids, "доказ_зв'язку": evidence, "чому": reason,
                    "майбутній_ефект_т_га": None, "майбутній_ефект_грн": None}
            cells.append(cell)
            if linked:
                for a, aid in linked:
                    opportunities.append({"factor_id": fid, "напрям_рішення": напрям, "статус": _статус_дії(a),
                                          "клас_інструмента": КЛАС_ІНСТРУМЕНТА[напрям], "дія_id": aid,
                                          "правило": a.get("правило"), "місце_чинної_дії": a.get("місце"),
                                          "пріоритет": _пріоритет_дії(a),
                                          "доказ": _джерела_звязку("дія", a), "майбутній_ефект": None})
                    if _статус_дії(a) in ("потрібні_дані", "потрібна_перевірка"):
                        questions.append({"factor_id": fid, "напрям_рішення": напрям,
                                          "чого_бракує": a.get("пропуск_даних") or a.get("підстава") or "потрібно уточнити дані",
                                          "дії_id": [aid], "пріоритет": _пріоритет_дії(a)})
            if not linked and status in ("потрібні_дані", "потрібна_перевірка"):
                questions.append({"factor_id": fid, "напрям_рішення": напрям,
                                  "чого_бракує": declared["чому"] if declared else "потрібно уточнити дані",
                                  "дії_id": action_ids, "пріоритет": _без_пріоритету()})
        if row["підстава_стану"] and not row["явні_напрями"] and not action_links[fid]:
            questions.append({"factor_id": fid, "напрям_рішення": None,
                              "чого_бракує": row["підстава_стану"], "дії_id": [],
                              "пріоритет": _без_пріоритету()})

    for signal in signals:
        for direction in signal["напрями"]:
            opportunities.append({"factor_id": None, "напрям_рішення": direction,
                                  "статус": signal["стан"], "клас_інструмента": КЛАС_ІНСТРУМЕНТА[direction],
                                  "дія_id": signal["дія_id"], "правило": signal["походження"]["правило"],
                                  "місце_чинної_дії": signal["місце_чинної_дії"],
                                  "пріоритет": signal["пріоритет"], "доказ": signal["доказ_зв'язку"],
                                  "майбутній_ефект": None})
            if signal["стан"] in ("потрібні_дані", "потрібна_перевірка"):
                questions.append({"factor_id": None, "напрям_рішення": direction,
                                  "чого_бракує": signal["чого_бракує"] or "потрібно уточнити дані",
                                  "дії_id": [signal["дія_id"]], "пріоритет": signal["пріоритет"]})

    signals.sort(key=_ключ_черги)
    opportunities.sort(key=_ключ_черги)
    questions.sort(key=_ключ_черги)

    return {"схема": СХЕМА, "напрями": list(напрями), "фактори": rows,
            "матриця": cells, "сигнали_дій": signals,
            "можливості": opportunities, "відкриті_питання": questions,
            "правило_пріоритету": "лише успадковане місце чинної дії; рівні місця рівні за пріоритетом; питання без пов'язаної дії не ранжуються",
            "межа": "зв'язки лише з явних структурованих полів і чинних дій; відсутній зв'язок не означає відсутність впливу"}


def матриця_поля(запис_поля: Mapping[str, Any]) -> dict[str, Any]:
    """Адаптер до поточного `результат.json#поля/<поле>` без I/O."""
    if not isinstance(запис_поля, Mapping):
        raise TypeError("запис_поля must be a mapping")
    перевірено = ((запис_поля.get("гроші_запис") or {}).get("перевірено") or ())
    # Резерви, витрати, розрив та прогалини в гроші.json не є окремими
    # оцінками історичного впливу чинника. Їх не переносимо у матрицю.
    історичні = [x for x in запис_поля.get("гроші") or ()
                 if isinstance(x, Mapping) and x.get("питання") in ("обмеження", "перевага") and
                 (x.get("чинник") or x.get("factor_id"))]
    return побудувати_матрицю(перевірено, історичні, запис_поля.get("дії") or ())


def markdown_summary(matrix: Mapping[str, Any]) -> str:
    """Стисле представлення тієї самої матриці для чинного паспорта.

    Жодних нових висновків: підраховуються лише структуровані рядки матриці,
    а місця беруться тільки з ранжування дій ядра.
    """
    if not isinstance(matrix, Mapping) or matrix.get("схема") != СХЕМА:
        raise ValueError("expected fieldfactor.factor-decision-relevance/v1")
    cells = matrix.get("матриця") or []
    signals = matrix.get("сигнали_дій") or []
    questions = matrix.get("відкриті_питання") or []
    opportunities = matrix.get("можливості") or []
    linked_states = {"релевантно", "релевантно_без_визначеної_дії", "потрібні_дані",
                     "потрібна_перевірка", "без_зміни_за_наявними_даними"}
    lines = ["### Релевантність чинників до рішень",
             "", "| Напрям рішення | Явних зв’язків чинник→рішення | Дій без зв’язку з чинником | Відкритих питань |",
             "|---|---:|---:|---:|"]
    for direction in НАПРЯМИ:
        n_link = sum(1 for c in cells if c.get("напрям_рішення") == direction and
                     c.get("статус") in linked_states and c.get("доказ_зв'язку"))
        n_signal = sum(1 for s in signals if direction in (s.get("напрями") or []))
        n_question = sum(1 for q in questions if q.get("напрям_рішення") == direction)
        lines.append(f"| {direction} | {n_link} | {n_signal} | {n_question} |")
    unranked = sum(1 for q in questions if (q.get("пріоритет") or {}).get("місце") is None)
    lines += ["", f"Питань без успадкованого місця дії: {unranked}.", "",
              "Перші дії за чинним місцем (рівні місця мають однаковий пріоритет):"]
    by_action: dict[str, dict[str, Any]] = {}
    for opportunity in opportunities:
        place = (opportunity.get("пріоритет") or {}).get("місце")
        aid = _текст(opportunity.get("дія_id"))
        if place is None or aid is None:
            continue
        item = by_action.setdefault(aid, {"місце": place, "правило": opportunity.get("правило"), "напрями": set()})
        item["напрями"].add(opportunity.get("напрям_рішення"))
    ranked = sorted(by_action.items(), key=lambda pair: (pair[1]["місце"], pair[0]))[:5]
    if ranked:
        for aid, item in ranked:
            directions = ", ".join(sorted(x for x in item["напрями"] if x))
            rule = _текст(item["правило"]) or "правило не вказано"
            lines.append(f"- Місце {item['місце']}: {rule} (`{aid}`); напрям: {directions}.")
    else:
        lines.append("- Ранжованих дій у цьому записі немає.")
    lines += ["", "Зв’язок конкретного чинника з дією не виводиться з тексту правила. "
              "Майбутній ефект заходу невідомий; місце дії успадковане з чинної черговості, нового балу немає."]
    return "\n".join(lines) + "\n"
