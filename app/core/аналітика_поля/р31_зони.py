# -*- coding: utf-8 -*-
"""Адресна перевірка підстав Р31. Жодного ефекту врожаю з карти не виводить.

Факти проб, зональні виходи книги і модельована карта є різними джерелами.
Їх збіг за zone_id дозволяє описати покриття, але сам по собі не доводить
точність супутникового розподілу або відсутність комбайнової карти.
"""
from __future__ import annotations

from collections import defaultdict
import hashlib
import json
import math


def _sha(запис):
    сире = json.dumps(запис, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(сире.encode("utf-8")).hexdigest()


def _зона_книги(поле, zone_id):
    zone_id = str(zone_id or "")
    префікс = f"{поле}_Z"
    if zone_id.startswith(префікс) and zone_id[len(префікс):].isdigit():
        return zone_id[len(префікс):]
    return zone_id if zone_id.isdigit() else None


def перевірити(поле, сезон, факти, книга, рядки_карти, дата_знань=None):
    """Повернути лише доведене покриття; ``рядки_карти`` — CSV DictReader.

    Дані карти без дат створення не допускаються до режиму з ``дата_знань``.
    Книга повинна мати зональні виходи, а проба — адресне первинне джерело.
    """
    проби = defaultdict(list)
    for факт in факти:
        область = факт.get("область") or {}
        твердження = факт.get("твердження") or {}
        показник = str(твердження.get("код") or "").removeprefix("ґрунт.")
        if область.get("поле_id") != поле or показник not in ("K", "Zn", "B", "Cu", "S"):
            continue
        for зона in область.get("зони") or []:
            zid = str(зона.get("zone_id") or "")
            книжна_зона = _зона_книги(поле, zid)
            sid = set(зона.get("sample_ids") or [])
            джерела = [д for д in факт.get("джерела") or []
                       if д.get("проба_id") in sid and str(д.get("зона_id") or "") == zid
                       and д.get("рядок_або_json_path") and (д.get("підполе_sha256") or д.get("запис_sha256"))
                       and (показник == "K" or
                            (твердження.get("придатність") == "придатний_для_простеження"
                             and д.get("метод") and д.get("одиниця") == "мг/кг"
                             and д.get("підполе_sha256") and д.get("source_id")))]
            if книжна_зона and джерела:
                проби[книжна_зона].append({"finding": f"{факт['id']}@{факт['revision']}",
                                   "показник": показник, "sample_id": джерела[0]["проба_id"],
                                   "source_id": джерела[0].get("source_id"),
                                   "підполе_sha256": джерела[0].get("підполе_sha256"),
                                   "метод": джерела[0].get("метод"), "одиниця": джерела[0].get("одиниця")})

    виходи = []
    for культура, блок in книга.items():
        if not isinstance(блок, dict):
            continue
        зони = [str(z) for z in блок.get("зони_ід") or []]
        if len(зони) < 2 or len(set(зони)) != len(зони):
            continue
        проєкції = {str(п.get("zone_id")): п for п in блок.get("висновки_зон") or []
                    if isinstance(п, dict) and п.get("zone_id")}
        for елемент, величини in (блок.get("зони") or {}).items():
            показник = "K" if елемент == "K2O" else елемент
            if показник not in ("K", "Zn", "B", "Cu", "S"):
                continue
            if not isinstance(величини, list) or len(величини) != len(зони):
                continue
            if any(v is None or isinstance(v, bool) or not isinstance(v, (int, float))
                   or not math.isfinite(v) for v in величини):
                continue
            if len(set(величини)) < 2 or not all(z in проби for z in зони):
                continue
            звязки = {}
            for z in зони:
                п = проєкції.get(f"{поле}_Z{z}")
                if not п:
                    break
                ref = (п.get("факт_K") if показник == "K" else
                       (п.get("факти_елементів") or {}).get(показник))
                збіг = next((д for д in проби[z] if д["показник"] == показник and д["finding"] == ref
                             and д["sample_id"] == п.get("sample_id")), None)
                if not збіг:
                    break
                звязки[z] = збіг
            if len(звязки) != len(зони):
                continue
            виходи.append({"культура": культура, "елемент": елемент,
                           "зони": зони, "значення": величини,
                           "проби": звязки,
                           "book_output_sha256": _sha({"культура": культура, "елемент": елемент,
                                                        "зони": зони, "значення": величини})})

    карта = defaultdict(list)
    if дата_знань is None:
        for номер, рядок in enumerate(рядки_карти, start=2):
            try:
                if рядок.get("поле") != поле or int(рядок["рік"]) > int(сезон):
                    continue
                урожай = float(рядок["урожай_зони_т_га"])
                if not math.isfinite(урожай) or урожай <= 0:
                    continue
                карта[int(рядок["рік"])].append({"зона": str(рядок["зона"]),
                                                "рядок": номер, "row_sha256": _sha(рядок)})
            except (KeyError, TypeError, ValueError):
                continue
    підтверджені = {рік: записи for рік, записи in карта.items()
                    if len(записи) >= 2 and len({z["зона"] for z in записи}) == len(записи)
                    and any({z["зона"] for z in записи} == set(в["зони"]) for в in виходи)}
    return {"schema": "fieldfactor.r31.spatial_evidence/v1", "поле": поле,
            "сезон": int(сезон), "зональні_виходи_книги": виходи,
            "модельована_карта": {"стан": "є" if підтверджені else
                                 ("недопустима_без_дати_запису" if дата_знань else "не_доведена"),
                                 "роки": {str(y): z for y, z in sorted(підтверджені.items())},
                                 "якість": "супутниковий розподіл урожаю поля; точність по зонах не доведена"},
            "можна_стверджувати_що_карти_немає": False,
            "межа": "Відсутність комбайнової карти не доведена цим входом; збіг зон не доводить причинного ефекту."}
