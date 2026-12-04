# -*- coding: utf-8 -*-
"""Первинні входи Р1 і перевірка їхнього точного зв'язку з дією.

Чинне правило: живлення_поля_книги.py:63–77 → живлення_книги.py:240–255
→ рушій.py:610–637. H_percent, Ca, bulk_density і ЄКО визначають вихід
книги; pH у поясненні дії сам по собі не є її тригером. ЄКО вже має
первинний finding/v1 у висновки.py:60,245–310, інші три тут додаються.

Модуль не рахує норму й не створює рекомендацію. Trace/v1 підтверджується
лише коли книга зберегла фактичні входи вапна та всі вони збігаються з
первинними фактами того самого поля, зони і проби.
"""

from __future__ import annotations

from collections.abc import Mapping

from app.core.аналітика_поля import висновки as В


НОВІ_ПОКАЗНИКИ = ("H_percent", "Ca", "bulk_density")
ВХОДИ_КНИГИ = {"H_percent": "Hp", "Ca": "Ca", "bulk_density": "BD", "ЄКО": "CEC"}


def первинні_факти_р1(господарство, поле, зони, файл_sha256, виробник):
    """Факти для вибраних зон протоколу `(рік, ключ, запис)`.

    Викликач передає саме зони протоколу, які книга використала в цьому
    прогоні. Невідомий вимір лишається фактом зі станом `невідомо`.
    """
    if not файл_sha256:
        raise ValueError("Р1: потрібен sha256 файлу прийнятого ґрунтового запису")
    if not (виробник or {}).get("код_sha256"):
        raise ValueError("Р1: потрібен sha256 коду виробника finding/v1")
    result = []
    for рік, ключ, zone in зони:
        if not isinstance(zone, Mapping) or not zone.get("zone_id"):
            raise ValueError("Р1: кожній пробі потрібен zone_id")
        source = zone.get("_джерело") or {}
        sample_id = zone.get("sample_id")
        received = В.дата_отримання_проби(zone.get("джерело_протоколу"))
        for indicator in НОВІ_ПОКАЗНИКИ:
            value = zone.get(indicator)
            meta = (source.get("показники") or {}).get(indicator) or {}
            descriptor = {"значення": value, "метод": meta.get("метод"), "одиниця": meta.get("одиниця"),
                          "дата_відбору": zone.get("дата_відбору"), "zone_id": zone["zone_id"],
                          "sample_id": sample_id, "протокол": zone.get("протокол"),
                          "рядок_файла": source.get("рядок_файла")}
            pointer = f"роки/{В.сег(рік)}/{В.сег(ключ)}/{В.сег(indicator)}"
            identifier = В.ід(господарство, поле, "факт.ґрунт", f"{sample_id or ключ}|{indicator}")
            source_record = {
                "source_id": f"{поле}/історія/ґрунт.json#{pointer}",
                "шлях": f"{господарство}/{поле}/історія/ґрунт.json",
                "файл_sha256": файл_sha256, "запис_sha256": В.sha256(zone),
                "підполе_sha256": В.sha256(value), "дескриптор_sha256": В.sha256(descriptor),
                "рядок_або_json_path": pointer,
                "файл_лабораторії": В.назва_файла(source.get("файл")),
                "файл_лабораторії_sha256": source.get("sha256"),
                "рядок_файла": source.get("рядок_файла"), "метод": meta.get("метод"),
                "одиниця": meta.get("одиниця"), "дата_виміру": zone.get("дата_відбору"),
                "дата_отримання_результату": received,
                "зона_id": zone["zone_id"], "проба_id": sample_id,
                "значення": value, "якість": "виміряно" if value is not None else "не виміряно",
            }
            fact = В._запис(
                "факт", identifier,
                {"код": f"ґрунт.{indicator}", "значення": value, "одиниця": meta.get("одиниця"),
                 "стан_значення": "відомо" if value is not None else "невідомо",
                 "людською": f"{indicator} у зоні {zone['zone_id']} (проба {sample_id})"},
                {"господарство_id": господарство, "поле_id": поле,
                 "зони": [{"zone_id": zone["zone_id"], "sample_ids": [sample_id],
                            "площа_га": (zone.get("_зона") or {}).get("площа_га")}]},
                {"дата_виміру": zone.get("дата_відбору"), "дата_отримання_результату": received,
                 "режим": "тепер",
                 "відомо_від": {"нижня": zone.get("дата_відбору"), "верхня": received,
                                "статус": "дата отримання з джерела" if received else "верхня межа невідома"}},
                [source_record],
                {"якість_фактів": source_record["якість"], "тип_доказу": "лабораторний або прийнятий ґрунтовий запис"},
                {"факти": [], "правила": []}, виробник,
                {"дескриптор_sha256": source_record["дескриптор_sha256"],
                 "підполе_sha256": source_record["підполе_sha256"]},
                підполе=descriptor,
            )
            result.append(fact)
    return result


def _ref(record):
    if record.get("id") and record.get("revision"):
        return f"{record['id']}@{record['revision']}"
    return None


def _scope(record):
    area = record.get("область") or {}
    return area.get("господарство_id"), area.get("поле_id")


def підготувати_слід_р1(факти, книга, господарство, поле, код_книги_sha256):
    """Звірити зональні входи чинної книги з finding/v1; не рахувати норму.

    Посилання K у книзі фіксує ту саму пробу зони; окремі `входи_вапна`
    підтверджують точні H, Ca, BD і CEC, прочитані чинним адаптером.
    """
    if not isinstance(книга, Mapping) or not код_книги_sha256:
        return None, []
    індекс = {}
    for факт in факти:
        if _scope(факт) != (господарство, поле):
            continue
        код = (факт.get("твердження") or {}).get("код")
        if код not in {f"ґрунт.{x}" for x in ВХОДИ_КНИГИ} or not _ref(факт):
            continue
        for зона in (факт.get("область") or {}).get("зони") or []:
            for проба in зона.get("sample_ids") or []:
                індекс.setdefault((str(зона.get("zone_id")), str(проба), код), []).append(факт)
    for candidate, book_row in книга.items():
        if str(candidate).startswith("_") or not isinstance(book_row, Mapping):
            continue
        output = (book_row.get("елементи") or {}).get("вапно")
        ids, links, lime, inputs = (book_row.get("зони_ід") or [],
                                   book_row.get("висновки_зон") or [],
                                   book_row.get("вапно_зони") or [], book_row.get("входи_вапна") or [])
        if (not isinstance(output, (int, float)) or isinstance(output, bool) or output <= 0 or
                not ids or len(ids) != len(links) or len(ids) != len(lime) or len(ids) != len(inputs)):
            continue
        rows, refs, k_ref, seen = [], [], None, set()
        for book_id, link, lime_zone, book_input in zip(ids, links, lime, inputs):
            if not isinstance(link, Mapping) or not isinstance(lime_zone, Mapping) or not isinstance(book_input, Mapping):
                break
            zid, sid = link.get("zone_id"), link.get("sample_id")
            if (not zid or sid is None or (str(zid), str(sid)) in seen or
                    str(lime_zone.get("зона")) != str(book_id) or
                    str(book_input.get("зона")) != str(book_id) or
                    not link.get("finding_id") or not link.get("revision")):
                break
            current_k = (link["finding_id"], link["revision"])
            if k_ref is None:
                k_ref = current_k
            elif k_ref != current_k:
                break
            seen.add((str(zid), str(sid)))
            input_refs, values = {}, {}
            for indicator in ВХОДИ_КНИГИ:
                code = f"ґрунт.{indicator}"
                matches = індекс.get((str(zid), str(sid), code)) or []
                if len(matches) != 1 or (matches[0].get("твердження") or {}).get("значення") is None:
                    break
                fact = matches[0]
                input_refs[indicator] = _ref(fact)
                values[indicator] = fact["твердження"]["значення"]
                if (book_input.get("значення") or {}).get(ВХОДИ_КНИГИ[indicator]) != values[indicator]:
                    break
                refs.append(_ref(fact))
            else:
                rows.append({"zone_id": zid, "sample_id": sid, "зона_книги": book_id,
                             "факти": input_refs, "значення": values,
                             "вапно_кг_га": lime_zone.get("знач")})
                continue
            break
        else:
            if len(set(refs)) != len(refs) or not any(isinstance(z["вапно_кг_га"], (int, float)) and
                    not isinstance(z["вапно_кг_га"], bool) and z["вапно_кг_га"] > 0 for z in rows):
                continue
            return ({"господарство_id": господарство, "поле": поле, "candidate": candidate,
                     "decision_id": f"живлення/{поле}/{candidate}", "status": "застосовано",
                     "код_книги_sha256": код_книги_sha256,
                     "книга_рядок_sha256": В.sha256(book_row),
                     "зони_всього": len(rows), "входи_вапна": rows,
                     "effect_after": {"вапно_норма_книги_кг_га": output}}, refs)
    return None, []


def перевірити_р1(action, findings, trace, книга=None):
    """Перевірити action→4 входи × кожна зона→додатний вихід книги.

    Потрібний доповнений `fieldfactor.trace/v1`: рядок з `finding_id` і
    `revision` дії, `status=застосовано`, `effect_after.вапно_норма_книги_кг_га`,
    `господарство_id`, `код_книги_sha256`, та `входи_вапна[]` з `zone_id`, `sample_id`,
    `факти` (4 id@revision), `значення` (4 входи) і `вапно_кг_га`.
    Рядок також має `зони_всього` і sha канонічного виходу кандидата книги.
    `книга` — той самий запис `дані/книги/<поле>.json["книга"]`; без нього
    заяву про повний ланцюг не робимо.
    Сам K-only trace не проходить ці ворота.
    """
    result = {"дія": _ref(action), "стан": "відкрито", "первинні_факти": [],
              "майбутній_ефект": None,
              "чого_бракує": "точного сліду Р1 з входами H/Ca/BD/CEC і виходом книги"}
    if (action.get("твердження") or {}).get("код") != "дія.Р1":
        result["чого_бракує"] = "це не дія Р1"
        return result
    if not any(x.get("правило_id") == "Р1" for x in (action.get("залежності") or {}).get("правила") or []):
        result["чого_бракує"] = "у дії немає явного правила Р1"
        return result
    if (trace or {}).get("схема") != "fieldfactor.trace/v1":
        return result
    if not isinstance(книга, Mapping):
        result["чого_бракує"] = "запис кандидата книги для звірки сліду Р1"
        return result
    index = {_ref(x): x for x in (findings.get("факти") or []) if _ref(x)}
    declared = set((action.get("залежності") or {}).get("факти") or [])
    if (action.get("залежності") or {}).get("розкладено_на_факти") != "так" or not declared:
        result["чого_бракує"] = "дія Р1 ще не посилається на первинні факти id@revision"
        return result
    scope = _scope(action)
    for row in trace.get("рядки") or []:
        if (row.get("finding_id") != action.get("id") or row.get("revision") != action.get("revision") or
                row.get("поле") != scope[1] or row.get("господарство_id") != scope[0] or
                row.get("status") != "застосовано" or
                not row.get("код_книги_sha256") or not row.get("книга_рядок_sha256")):
            continue
        output = (row.get("effect_after") or {}).get("вапно_норма_книги_кг_га")
        zones = row.get("входи_вапна") or []
        book_row = книга.get(row.get("candidate"))
        if not isinstance(book_row, Mapping) or В.sha256(book_row) != row["книга_рядок_sha256"]:
            continue
        book_output = (book_row.get("елементи") or {}).get("вапно")
        book_zones = book_row.get("вапно_зони") or []
        book_inputs = book_row.get("входи_вапна") or []
        if (not isinstance(output, (int, float)) or isinstance(output, bool) or output <= 0 or not zones or
                row.get("зони_всього") != len(zones) or len(book_zones) != len(zones) or len(book_inputs) != len(zones) or
                book_output != output):
            continue
        book_by_id = {str(z.get("зона")): z for z in book_zones}
        inputs_by_id = {str(z.get("зона")): z for z in book_inputs}
        if len(book_by_id) != len(book_zones) or len(inputs_by_id) != len(book_inputs):
            continue
        used, evidence, seen = set(), [], set()
        for zone in zones:
            zid, sid = zone.get("zone_id"), zone.get("sample_id")
            refs, values = zone.get("факти") or {}, zone.get("значення") or {}
            book_zone = book_by_id.get(str(zone.get("зона_книги")))
            book_input = inputs_by_id.get(str(zone.get("зона_книги")))
            if (not zid or sid is None or (zid, str(sid)) in seen or not book_zone or not book_input or
                    book_zone.get("знач") != zone.get("вапно_кг_га")):
                break
            seen.add((zid, str(sid)))
            for indicator in ВХОДИ_КНИГИ:
                ref = refs.get(indicator)
                fact = index.get(ref)
                if (not ref or ref not in declared or not fact or _scope(fact) != scope or
                        (fact.get("твердження") or {}).get("код") != f"ґрунт.{indicator}" or
                        (fact.get("твердження") or {}).get("значення") is None or
                        (fact.get("твердження") or {}).get("значення") != values.get(indicator) or
                        (book_input.get("значення") or {}).get(ВХОДИ_КНИГИ[indicator]) != values.get(indicator) or
                        not any(z.get("zone_id") == zid and sid in (z.get("sample_ids") or [])
                                for z in (fact.get("область") or {}).get("зони") or [])):
                    break
                used.add(ref)
                evidence.append({"посилання": ref, "код": f"ґрунт.{indicator}",
                                 "zone_id": zid, "sample_id": sid})
            else:
                continue
            break
        else:
            if used == declared and any(isinstance(z.get("вапно_кг_га"), (int, float)) and
                                        not isinstance(z.get("вапно_кг_га"), bool) and z["вапно_кг_га"] > 0
                                        for z in zones):
                result.update({"стан": "простежено_до_первинних_фактів_і_книги",
                               "первинні_факти": evidence, "чого_бракує": None,
                               "слід_книги": {"decision_id": row.get("decision_id"),
                                               "candidate": row.get("candidate"),
                                               "код_книги_sha256": row["код_книги_sha256"],
                                               "книга_рядок_sha256": row["книга_рядок_sha256"]}})
                return result
    return result
