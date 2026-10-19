# -*- coding: utf-8 -*-
"""Список робіт господарства · «де чого бракує, щоб оцінка зʼявилась».

ЧОМУ ЦЕЙ МОДУЛЬ ІСНУЄ.

    Шар причин (`причини.py`) відповідає на питання окремої клітини:
    чому тут немає числа. Цього досить агроному, який дивиться на одне
    поле, і замало господарству, яке хоче знати, ЩО ЗРОБИТИ, щоб чисел
    стало більше.

    Той самий класифікатор, згрупований по господарству, дає список
    робіт: «група поля не встановлена на 42 оцінках», «норму висіву не
    записано на 450 поле-сезонах». Це найдешевший важіль, який узагалі
    є: заповнення названих записів оживляє оцінки БЕЗ зміни коду,
    формул, порогів і меж моделі.

ЧОГО ЦЕЙ МОДУЛЬ НЕ РОБИТЬ.

    Не рахує агрономії, не рахує грошей, не оцінює, не вгадує причин і
    не вирішує, що важливіше. Він лише групує те, що вже сказали
    оцінювачі, і рахує знаменники.

ПРИВАТНІСТЬ. Модуль НЕ друкує нічого сам. Він віддає дві частини:
`масковане` (позиції полів у реєстрі, придатне до tracked-артефактів і
до stdout) і `приватне` (справжні коди полів, лише для приватного
кореня). Змішування цих двох частин — помилка споживача, і саме тому
вони лежать окремо, а не позначені прапорцем в одному словнику.
"""
from . import причини as П

СХЕМА = "fieldfactor.petal-worklist/v1.0"

# Людська назва пелюстки. Ключі — ті самі, що в `КЛЮЧІ` напрямів; тут
# лише ті, для яких цей список має зміст сьогодні.
ПЕЛЮСТКА = {
    "hybrid": "Гібрид/сорт і норма висіву",
    "sowing": "Сівба та строки",
}


def читання(пелюстка, причина, *, field_id=None, masked_field_position=None,
            season=None, crop=None, cell=None, area_ha=None):
    """Одне елементарне свідчення: «ось тут причина була такою».

    Саме це, а не форма чийогось JSON, є входом збирача. Адаптери
    джерел (нижче) зводять свої рядки до таких читань, і завдяки цьому
    збирач не знає нічого про те, хто його кормить.
    """
    return {
        "petal": пелюстка,
        "reason": причина,
        "field_id": field_id,
        "masked_field_position": masked_field_position,
        "season": season,
        "crop": crop,
        "cell": cell,
        "area_ha": area_ha,
    }


def з_покриття_d1(рядки):
    """Адаптер приватного `d1_числове_покриття.jsonl` → читання.

    Беремо ДВА джерела причин з одного рядка і не змішуємо їх:
    `missing_reason` — чому немає сценарного числа, а `why_absent`
    кожної з чотирьох клітин 2×2 — чому немає саме того читання.
    Клітина названа, бо «нема числа в минулому зовнішньому» і «нема
    числа в майбутньому власному» — різні роботи.
    """
    for р in рядки:
        спільне = {
            "field_id": р.get("field_id"),
            "masked_field_position": р.get("masked_field_position"),
            "season": р.get("season"),
            "crop": р.get("crop"),
            "area_ha": р.get("field_area_ha"),
        }
        якщо = р.get("missing_reason")
        if якщо:
            yield читання("hybrid", якщо,
                          cell=р.get("component") or "SCENARIO", **спільне)
        for імʼя, клітина in (р.get("sparse_2x2_cells") or {}).items():
            чому = (клітина or {}).get("why_absent")
            if чому:
                yield читання("hybrid", чому, cell=імʼя, **спільне)


def з_напрямів(поля):
    """Адаптер приватного `screen03_fields.json` → читання.

    Той самий збирач обслуговує когортний прогін девʼяти напрямів:
    `missing_model_reasons` кожного напряму на кожному поле-сезоні.
    """
    for і, п in enumerate(поля):
        for с in п.get("seasons") or ():
            for н in с.get("directions") or ():
                ключ = н.get("direction_key")
                for р in н.get("missing_model_reasons") or ():
                    код = р.get("reason") if isinstance(р, dict) else р
                    if not код:
                        continue
                    yield читання(
                        ключ, код,
                        field_id=п.get("canonical_field_id"),
                        masked_field_position=п.get(
                            "masked_field_position") or і + 1,
                        season=с.get("season"), crop=с.get("crop"),
                        cell=(р.get("what_is_missing")
                              if isinstance(р, dict) else None))


def _порожня_робота(вхід):
    return {
        "missing_input": вхід,
        "label": П.ВХОДИ.get(вхід, вхід),
        "readings": 0,
        "field_seasons": set(),
        "fields": set(),
        "petals": set(),
        "cells": set(),
        "crops": set(),
        "area_ha": {},
        "source_reasons": set(),
    }


def зібрати(читання_потік):
    """Згрупувати читання у список робіт.

    РІЗНІ ЗНАМЕННИКИ НЕ ЗМІШУЮТЬСЯ. `readings` — скільком клітинам це
    зашкодило; `field_seasons` — на скількох поле-сезонах; `fields` —
    скільком полям. Одне число замість трьох завжди читалося б як
    найбільше з них.

    ПЛОЩА РАХУЄТЬСЯ ПО ПОЛЮ, А НЕ ПО ЧИТАННЮ. Поле площею 100 га із
    чотирма порожніми клітинами — це сто гектарів, а не чотириста.
    """
    роботи = {}
    по_класу = {}
    поле_сезони = set()
    усього = 0
    невідомі = {}
    for ч in читання_потік:
        усього += 1
        причина = ч.get("reason")
        вид = П.клас(причина)
        ключ_поля = ч.get("field_id") or ч.get("masked_field_position")
        ключ_сезону = (ключ_поля, ч.get("season"))
        поле_сезони.add(ключ_сезону)
        по_класу[вид] = по_класу.get(вид, 0) + 1
        if вид == П.НЕВІДОМО:
            невідомі[str(причина)] = невідомі.get(str(причина), 0) + 1
            continue
        for вхід in П.входи(причина):
            р = роботи.setdefault(вхід, _порожня_робота(вхід))
            р["readings"] += 1
            р["field_seasons"].add(ключ_сезону)
            if ключ_поля is not None:
                р["fields"].add(ключ_поля)
                if ч.get("area_ha") is not None:
                    р["area_ha"][ключ_поля] = ч["area_ha"]
            if ч.get("petal"):
                р["petals"].add(ч["petal"])
            if ч.get("cell"):
                р["cells"].add(str(ч["cell"]))
            if ч.get("crop"):
                р["crops"].add(ч["crop"])
            р["source_reasons"].add(str(причина))
    return _звести(роботи, по_класу, поле_сезони, усього, невідомі)


def _звести(роботи, по_класу, поле_сезони, усього, невідомі):
    впорядковані = sorted(
        роботи.values(),
        key=lambda р: (-len(р["field_seasons"]), -р["readings"],
                       р["missing_input"]))
    масковане = []
    приватне = []
    for р in впорядковані:
        масковане.append({
            "missing_input": р["missing_input"],
            "label": р["label"],
            "readings_blocked": р["readings"],
            "field_seasons_blocked": len(р["field_seasons"]),
            "fields_blocked": len(р["fields"]),
            "hectares_blocked": (round(sum(р["area_ha"].values()), 1)
                                 if р["area_ha"] else None),
            "petals": sorted(р["petals"]),
            "petal_labels": [ПЕЛЮСТКА.get(к, к) for к in sorted(р["petals"])],
            "cells": sorted(р["cells"]),
            "crops": sorted(р["crops"]),
            "masked_field_positions": sorted(
                п for п in (ч[0] for ч in р["field_seasons"])
                if isinstance(п, int)),
            "seasons": sorted({str(ч[1]) for ч in р["field_seasons"]
                               if ч[1] is not None}),
            "source_reasons": sorted(р["source_reasons"])[:12],
            "filling_this_in_needs_no_code_change": True,
        })
        приватне.append({
            "missing_input": р["missing_input"],
            "label": р["label"],
            "field_ids": sorted(str(п) for п in р["fields"]),
            "field_seasons": sorted(
                "%s|%s" % (ч[0], ч[1]) for ч in р["field_seasons"]),
        })
    return {
        "schema": СХЕМА,
        "masked": {
            "readings_seen": усього,
            "field_seasons_seen": len(поле_сезони),
            "readings_by_kind": dict(sorted(по_класу.items())),
            "kind_headlines": {к: П.ЗАГОЛОВОК[к] for к in sorted(по_класу)},
            "work": масковане,
            # Робота, якої господарство НЕ може зробити заповненням
            # записів, у список не входить — і це сказано вголос, щоб
            # відсутність рядка не читалась як «тут усе гаразд».
            "kinds_not_unlockable_by_filling_in_data": [
                к for к in sorted(по_класу)
                if к not in (П.БРАКУЄ_ДАНИХ, П.НЕВІДОМО)],
            "unclassified_reasons": dict(sorted(невідомі.items())),
            "an_unclassified_reason_is_not_an_empty_worklist": True,
            "no_real_field_code_appears_in_this_part": True,
        },
        "private": {
            "work": приватне,
            "real_field_codes_are_present_here": True,
        },
    }
