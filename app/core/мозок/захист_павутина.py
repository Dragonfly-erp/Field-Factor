# -*- coding: utf-8 -*-
"""Хвиля 2 · Пакет W2-C (`S4 Захист`): Павутина ефективності ЗЗР та багатоцільовий set-cover.

Підключає наявний доказовий модуль `app.core.матриця_ефективності` (8 пакетів культур:
LfL 1–9, NDSU E/G/F/P/N, Terres Inovia — 11 936 пар без вигаданих оцінок) до етапу `S4 Захист`.

Принципи:
  • Жодних вигаданих відсотків чи балів: якщо пари «д.р. × ШО» немає у матриці — чесно
    повертаємо `клас="невідомо"`, `ранг=None`, `покриття_відс=None`.
  • Прозорість джерел і суперечностей (`суперечність=True`, коли джерела розходяться ≥2 класи).
  • Багатоцільовий жадібний set-cover (`підібрати_павутину_захисту`) закриває активні ШО поля
    мінімальною кількістю проходів із ротацією груп `HRAC/FRAC/IRAC`, повагою до
    `ВЛ-ЗАХИСТ-ЗАБОРОНА-ІМІ` та лімітом `SDHI` (`FRAC:7`).
"""
from __future__ import annotations

import csv
import functools
import pathlib
from typing import Any

from app.core import матриця_ефективності as МЕ
from app.core.мозок import небо_ротації as НР

ВЕРСІЯ_МОДУЛЯ = "захист_павутина/1.0-w2c"

# Авторитетний ранг (ЯЄ-ЗАХ-033: 1..5) → орієнтовний діапазон покриття для зведення.
# Позначено як похідну шкалу класів LfL/NDSU; для відсутніх пар — None («невідомо»).
_РАНГ_У_ПОКРИТТЯ: dict[int, int] = {
    5: 92,  # висока
    4: 82,  # добра
    3: 65,  # середня
    2: 35,  # слабка
    1: 5,   # немає дії
}

_КАНОН_КУЛЬТУР_МАТРИЦІ: tuple[tuple[tuple[str, ...], str], ...] = (
    (("кукурудз",), "кукурудза на зерно"),
    (("пшениц",), "пшениця озима"),
    (("ріпак",), "ріпак озимий"),
    (("жит",), "жито озиме"),
    (("соя", "сої", "соєв"), "соя"),
    (("соняш",), "соняшник"),
    (("горох",), "горох"),
    (("гречк",), "гречка"),
)

# Точні ISO-аліаси для розбіжностей написання між `діючі_речовини.json` та `матриця_ефективності`
_АЛІАСИ_ДР_АНГЛ: dict[str, tuple[str, ...]] = {
    "s-метолахлор": ("s-metolachlor", "metolachlor"),
    "metolachlor": ("s-metolachlor", "metolachlor"),
    "s-metolachlor": ("s-metolachlor", "metolachlor"),
    "диметенамід-п": ("dimethenamid-p", "dimethenamid"),
    "dimethenamid": ("dimethenamid-p", "dimethenamid"),
    "dimethenamid-p": ("dimethenamid-p", "dimethenamid"),
    "прометрин": ("prometryn", "prometryne"),
    "prometryne": ("prometryn", "prometryne"),
    "prometryn": ("prometryn", "prometryne"),
    "флуазифоп-п-бутил": ("fluazifop-p-butyl", "fluazifop-p", "fluazifop-butyl"),
    "fluazifop-butyl": ("fluazifop-p-butyl", "fluazifop-p", "fluazifop-butyl"),
    "fluazifop-p-butyl": ("fluazifop-p-butyl", "fluazifop-p"),
    "хізалофоп-п-етил": ("quizalofop-p", "quizalofop-p-ethyl"),
    "quizalofop-p-ethyl": ("quizalofop-p", "quizalofop-p-ethyl"),
    "галоксифоп-р-метил": ("haloxyfop-p", "haloxyfop-r-methyl"),
    "haloxyfop-r-methyl": ("haloxyfop-p", "haloxyfop-r-methyl"),
    "дикват": ("diquat", "diquat dibromide"),
    "diquat": ("diquat", "diquat dibromide"),
    "епоксиконазол": ("epoxiconazole",),
    "epoxiconazole": ("epoxiconazole",),
}

# Стандартні англ. → укр. заборонені маркери для перевірки кандидатів із `матриця_ефективності`
_ЗАБОРОНЕНІ_АНГЛ_ЗА_УКР: dict[str, tuple[str, ...]] = {
    "імазамокс": ("imazamox",),
    "імазетапір": ("imazethapyr",),
    "імазапір": ("imazapyr",),
    "імазапік": ("imazapic",),
    "євро-лайтнінг": ("imazamox", "imazapyr"),
    "євролайтнінг": ("imazamox", "imazapyr"),
    "eurolightning": ("imazamox", "imazapyr"),
}

_SDHI_АНГЛ: frozenset[str] = frozenset({
    "bixafen", "fluxapyroxad", "boscalid", "benzovindiflupyr", "isopyrazam",
    "fluopyram", "penthiopyrad", "sedaxane", "inpyrfluxam", "pidiflumetofen",
    "pydiflumetofen", "penflufen",
})

_ТИП_У_КЛАС: dict[str, str] = {
    "бур": "гербіцид",
    "weed": "гербіцид",
    "хвор": "фунгіцид",
    "dis": "фунгіцид",
    "шкід": "інсектицид",
    "pest": "інсектицид",
    "insect": "інсектицид",
}

_ТЕКА_ПАКЕТІВ = pathlib.Path(МЕ.ТЕКА)


def нормалізувати_культуру_для_матриці(культура: str | None) -> str | None:
    """Повертає точний ключ `МЕ.ПАКЕТИ` або `None`, якщо культура відсутня у матриці."""
    low = str(культура or "").strip().lower()
    if not low:
        return None
    if low in МЕ.ПАКЕТИ:
        return low
    for маркери, канон in _КАНОН_КУЛЬТУР_МАТРИЦІ:
        if any(m in low for m in маркери):
            return канон if канон in МЕ.ПАКЕТИ else None
    return None


def _клас_обробки_для_типу(тип_шо: str | None) -> str | None:
    low = str(тип_шо or "").strip().lower()
    for ключ, клас in _ТИП_У_КЛАС.items():
        if ключ in low:
            return клас
    return None


def _слоти_для_типу(тип_шо: str | None) -> tuple[str, ...]:
    кл = _клас_обробки_для_типу(тип_шо)
    if кл == "гербіцид":
        return ("p1", "p2")
    if кл == "фунгіцид":
        return ("p3", "p4", "p5")
    if кл == "інсектицид":
        return ("p3", "p4")
    return ()


@functools.lru_cache(maxsize=1)
def _індекс_карток_шо() -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    небо = НР.завантажити_небо()
    cards = небо.get("sho_cards") or []
    by_id: dict[str, dict[str, Any]] = {}
    by_name: dict[str, dict[str, Any]] = {}
    for c in cards:
        if not isinstance(c, dict):
            continue
        cid = str(c.get("id") or "").strip().lower()
        if cid:
            by_id[cid] = c
        nm = str(c.get("назва") or "").strip().lower()
        if nm:
            by_name[nm] = c
            # Назва без дужок: «Злакові попелиці (Rhopalosiphum padi)» → «злакові попелиці»
            if "(" in nm:
                short = nm.split("(", 1)[0].strip()
                if short:
                    by_name.setdefault(short, c)
    return by_id, by_name


@functools.lru_cache(maxsize=16)
def _основні_обʼєкти_пакета(пакет: str) -> dict[str, list[str]]:
    шлях = _ТЕКА_ПАКЕТІВ / пакет / "основні_обʼєкти.csv"
    out: dict[str, list[str]] = {}
    if not шлях.is_file():
        return out
    try:
        with шлях.open("r", encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                укр = str(row.get("укр") or "").strip().lower()
                лат = str(row.get("лат") or "").strip()
                if укр and лат:
                    out.setdefault(укр, []).append(лат)
    except OSError:
        return {}
    return out


@functools.lru_cache(maxsize=1)
def _індекс_англ_др() -> dict[str, dict[str, Any]]:
    небо = НР.завантажити_небо()
    idx: dict[str, dict[str, Any]] = {}
    for k, rec in (небо.get("active_ingredients") or {}).items():
        if not isinstance(rec, dict):
            continue
        en = str(rec.get("назва_англ") or "").strip().lower()
        if en:
            idx.setdefault(en, rec)
        nm = str(rec.get("назва") or k).strip().lower()
        if nm:
            idx.setdefault(nm, rec)
    return idx


def _карта_укр_др(небо: dict[str, Any] | None) -> dict[str, dict[str, Any]]:
    nb = небо if небо is not None else НР.завантажити_небо()
    return nb.get("active_ingredients") or {}


def нормалізувати_др_в_англ(ai_name: str | None, небо: dict[str, Any] | None = None) -> list[str]:
    """Перетворює укр./англ. назву діючої речовини на список можливих ISO-ключів матриці."""
    raw = str(ai_name or "").strip().lower()
    if not raw:
        return []
    out: list[str] = []

    def _add(token: str) -> None:
        t = str(token or "").strip().lower()
        if t and t not in out:
            out.append(t)

    for al in _АЛІАСИ_ДР_АНГЛ.get(raw, ()):
        _add(al)

    ai_map = _карта_укр_др(небо)
    rec = ai_map.get(raw)
    if rec is None:
        # Точний збіг за полем «назва» або «назва_англ»
        for v in ai_map.values():
            if not isinstance(v, dict):
                continue
            if str(v.get("назва") or "").strip().lower() == raw or str(v.get("назва_англ") or "").strip().lower() == raw:
                rec = v
                break
    if isinstance(rec, dict):
        en = str(rec.get("назва_англ") or "").strip().lower()
        if en:
            for al in _АЛІАСИ_ДР_АНГЛ.get(en, ()):
                _add(al)
            _add(en)

    _add(raw)
    return out


def _moa_для_англ_др(en_name: str, небо: dict[str, Any] | None = None) -> list[str]:
    idx = _індекс_англ_др()
    кандидати = list(_АЛІАСИ_ДР_АНГЛ.get(en_name.lower(), ())) + [en_name.lower()]
    for cand in кандидати:
        rec = idx.get(cand)
        if isinstance(rec, dict) and rec.get("moa_codes"):
            return sorted({str(m).upper() for m in (rec.get("moa_codes") or []) if m})
    # Резервний точний пошук у переданому `небо`
    if небо:
        for rec in (небо.get("active_ingredients") or {}).values():
            if isinstance(rec, dict) and str(rec.get("назва_англ") or "").strip().lower() in кандидати:
                return sorted({str(m).upper() for m in (rec.get("moa_codes") or []) if m})
    return []


def _чи_заборонена_др_англ(en_name: str, заборонені_маркери: tuple[str, ...] | list[str]) -> bool:
    low = str(en_name or "").strip().lower()
    if not low:
        return False
    for m in заборонені_маркери or ():
        ml = str(m or "").strip().lower()
        if not ml:
            continue
        if ml in low:
            return True
        for en_m in _ЗАБОРОНЕНІ_АНГЛ_ЗА_УКР.get(ml, ()):
            if en_m in low:
                return True
    return False


def _чи_sdhi_англ(en_names: list[str], moa_codes: list[str]) -> bool:
    for m in moa_codes:
        ms = str(m).lower().replace(" ", ":")
        if "frac:7" in ms or "sdhi" in ms:
            return True
    return any(str(e).strip().lower() in _SDHI_АНГЛ for e in en_names)


def розв_язати_ключі_шо(
    sho: dict[str, Any],
    культура_ме: str | None,
    небо: dict[str, Any] | None = None,
) -> list[str]:
    """Знаходить латинські ключі `матриця_ефективності` для цілі ШО."""
    latin_raw: list[str] = []
    for tax in (sho.get("латинські_таксони") or []):
        if tax:
            latin_raw.append(str(tax))
    if sho.get("латина"):
        latin_raw.append(str(sho["латина"]))

    by_id, by_name = _індекс_карток_шо()
    sid = str(sho.get("sho_id") or sho.get("шо_ід") or sho.get("id") or "").strip().lower()
    nm = str(sho.get("назва") or "").strip().lower()
    nm_short = nm.split("(", 1)[0].strip() if "(" in nm else nm

    card = by_id.get(sid) if sid else None
    if card is None and nm:
        card = by_name.get(nm) or by_name.get(nm_short)
    if card is not None:
        for tax in (card.get("латинські_таксони") or []):
            if tax:
                latin_raw.append(str(tax))
        if card.get("латина"):
            latin_raw.append(str(card["латина"]))

    # Додаємо прямий пошук за укр. назвою у `основні_обʼєкти.csv` пакета культури
    if культура_ме and культура_ме in МЕ.ПАКЕТИ:
        пакет = МЕ.ПАКЕТИ[культура_ме][0]
        obj_map = _основні_обʼєкти_пакета(пакет)
        for key_try in (nm, nm_short):
            if not key_try:
                continue
            for lat in obj_map.get(key_try, ()):
                latin_raw.append(lat)

    keys: set[str] = set()
    for raw in latin_raw:
        for part in str(raw).replace(";", ",").split(","):
            p = part.strip()
            if not p:
                continue
            for lk in МЕ.лат_ключі(p):
                if lk and not lk.startswith("група:"):
                    keys.add(lk)
    return sorted(keys)


# Явні таксономічні мости для протруйників: у Небі родина `Elateridae spp.`,
# у порівняльних таблицях протруйників (LfL, IOR-PIB) — рід `Agriotes spp.`.
_ТАКСОНОМІЧНІ_МОСТИ_ПРОТРУЙНИКІВ: dict[str, tuple[str, ...]] = {
    "elateridae spp": ("agriotes spp", "elateridae spp"),
    "elateridae": ("agriotes spp", "elateridae spp"),
}


def _розширити_ключі_протруйника(sho_keys: list[str]) -> tuple[list[str], dict[str, str]]:
    out: set[str] = set(sho_keys)
    bridges: dict[str, str] = {}
    for k in sho_keys:
        kl = str(k).strip().lower()
        for src_k, targets in _ТАКСОНОМІЧНІ_МОСТИ_ПРОТРУЙНИКІВ.items():
            if kl == src_k or kl.startswith(src_k):
                for tk in targets:
                    if tk != kl:
                        out.add(tk)
                        bridges[tk] = "Elateridae → Agriotes spp."
    return sorted(out), bridges


def підібрати_протруйник_з_матриці(
    культура: str | None,
    sho_targets: list[dict[str, Any]],
    *,
    заборонені_маркери: tuple[str, ...] | list[str] = (),
    небо: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Підбирає діючі речовини протруйника з `пари_протруйників` матриці ефективності.

    Повертає чесне `статус="немає_даних_протруйників"` для культур без таблиці (напр. ріпак озимий).
    """
    к_ме = нормалізувати_культуру_для_матриці(культура)
    if not к_ме:
        return {"статус": "немає_даних_протруйників", "культура_матриці": None, "рекомендовані_др": [], "покриті_цілі": {}, "джерела": []}
    м = МЕ.побудувати(к_ме)
    пари = (м or {}).get("пари_протруйників") or {}
    if not пари:
        return {"статус": "немає_даних_протруйників", "культура_матриці": к_ме, "рекомендовані_др": [], "покриті_цілі": {}, "джерела": []}

    target_keys: set[str] = set()
    bridge_map: dict[str, str] = {}
    for s in sho_targets or []:
        raw_k = розв_язати_ключі_шо(s, к_ме, небо=небо)
        ext_k, br = _розширити_ключі_протруйника(raw_k)
        target_keys.update(ext_k)
        bridge_map.update(br)
    if not target_keys:
        return {"статус": "немає_збігів_цілей", "культура_матриці": к_ме, "рекомендовані_др": [], "покриті_цілі": {}, "джерела": []}

    by_ai: dict[str, dict[str, dict[str, Any]]] = {}
    for (cell_obj, ai_key), cell in пари.items():
        if not (cell_obj in target_keys or МЕ.збіг(cell_obj, target_keys)):
            continue
        comps = [str(a).strip().lower() for a in (cell.get("речовини") or []) if a]
        if any(_чи_заборонена_др_англ(a, заборонені_маркери) for a in comps):
            continue
        by_ai.setdefault(ai_key, {})[cell_obj] = cell

    if not by_ai:
        return {"статус": "немає_збігів_цілей", "культура_матриці": к_ме, "рекомендовані_др": [], "покриті_цілі": {}, "джерела": []}

    best_key = None
    best_score = None
    for ai_key, cells in by_ai.items():
        good_cnt = sum(1 for c in cells.values() if int(c.get("ранг") or 0) >= 4)
        rank_sum = sum(int(c.get("ранг") or 0) for c in cells.values())
        conflicts_cnt = sum(1 for c in cells.values() if c.get("суперечність"))
        # Віддаємо перевагу чистим назвам без `;` чи `/` при рівному рейтингу
        is_clean = 0 if (";" in ai_key or "/" in ai_key) else 1
        sc = (good_cnt, rank_sum, is_clean, -conflicts_cnt, -len(ai_key))
        if best_score is None or sc > best_score:
            best_score = sc
            best_key = ai_key

    assert best_key is not None
    chosen_cells = by_ai[best_key]
    covered: dict[str, dict[str, Any]] = {}
    srcs: set[str] = set()
    for obj_k, cell in sorted(chosen_cells.items()):
        r_int = int(cell.get("ранг") or 0) if cell.get("ранг") is not None else None
        if cell.get("джерело"):
            srcs.add(str(cell["джерело"]))
        covered[obj_k] = {
            "клас": str(cell.get("клас") or "невідомо"),
            "ранг": r_int,
            "покриття_відс": _РАНГ_У_ПОКРИТТЯ.get(r_int) if r_int is not None else None,
            "джерело": cell.get("джерело"),
            "суперечність": bool(cell.get("суперечність")),
            "таксономічний_міст": bridge_map.get(obj_k),
        }
    rec_ais = [p.strip() for p in best_key.split("+") if p.strip()]
    return {
        "статус": "підібрано",
        "культура_матриці": к_ме,
        "рекомендовані_др": rec_ais,
        "ключ_матриці": best_key,
        "покриті_цілі": covered,
        "джерела": sorted(srcs),
    }


def оцінити_дію_на_обʼєкт(
    культура: str | None,
    ais_ukr: list[str] | tuple[str, ...],
    sho: dict[str, Any],
    *,
    клас_обробки: str | None = None,
    небо: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Шукає авторитетну оцінку ефективності `д.р. × ШО` у `матриця_ефективності`.

    Повертає чесне `клас="невідомо", ранг=None, покриття_відс=None`, коли пари немає.
    """
    порожній = {
        "знайдено": False,
        "клас": "невідомо",
        "ранг": None,
        "покриття_відс": None,
        "джерело": None,
        "рік": None,
        "як_написано": None,
        "суперечність": False,
        "інші_джерела": [],
        "слабша_на_резистентних": False,
        "успадковано_від": None,
        "обʼєкт_матриці": None,
        "латинські_ключі": [],
        "нотатки_резистентності": [],
        "таксономічний_міст": None,
    }
    к_ме = нормалізувати_культуру_для_матриці(культура)
    if not к_ме:
        return порожній
    sho_keys = розв_язати_ключі_шо(sho, к_ме, небо=небо)
    if not sho_keys:
        return порожній
    bridge_map: dict[str, str] = {}
    if клас_обробки == "протруйник":
        sho_keys, bridge_map = _розширити_ключі_протруйника(sho_keys)
    порожній["латинські_ключі"] = sho_keys

    en_set: set[str] = set()
    for a in ais_ukr or ():
        en_set.update(нормалізувати_др_в_англ(a, небо=небо))
    if not en_set:
        return порожній

    м = МЕ.побудувати(к_ме)
    if not м:
        return порожній
    пари = (м.get("пари_протруйників") or {}) if клас_обробки == "протруйник" else (м.get("пари") or {})
    sho_set = set(sho_keys)

    кандидати: list[tuple[tuple[int, int, int], dict[str, Any], str]] = []
    for (cell_obj, ai_key), cell in пари.items():
        if клас_обробки and клас_обробки != "протруйник" and cell.get("клас_обʼєкта") != клас_обробки:
            continue
        if not (cell_obj in sho_set or МЕ.збіг(cell_obj, sho_set)):
            continue
        comps = set(cell.get("речовини") or [])
        if not comps or not (comps <= en_set or (клас_обробки == "протруйник" and ai_key.strip().lower() in en_set)):
            continue
        # Точний збіг усіх компонент перед одинарним успадкуванням, кращий ранг, пріоритетніше джерело
        is_exact = 0 if len(comps) == len(ais_ukr or []) else 1
        sort_key = (-(int(cell.get("ранг") or 0)), is_exact, int(cell.get("пріоритет") or 99))
        кандидати.append((sort_key, cell, ai_key))

    if not кандидати:
        return порожній

    кандидати.sort(key=lambda t: t[0])
    _, best, ai_key = кандидати[0]
    rank_val = best.get("ранг")
    rank_int = int(rank_val) if isinstance(rank_val, (int, float)) else None
    cov_pct = _РАНГ_У_ПОКРИТТЯ.get(rank_int) if rank_int is not None else None
    res_notes = [
        {"речовини": r.get("речовини"), "примітка": r.get("примітка"), "джерело": r.get("джерело")}
        for r in МЕ.резистентність(к_ме, best["обʼєкт"])[:4]
    ]
    return {
        "знайдено": True,
        "клас": str(best.get("клас") or "невідомо"),
        "ранг": rank_int,
        "покриття_відс": cov_pct,
        "джерело": best.get("джерело"),
        "рік": best.get("рік"),
        "як_написано": best.get("як_написано"),
        "суперечність": bool(best.get("суперечність")),
        "інші_джерела": list(best.get("інші") or [])[:4],
        "слабша_на_резистентних": bool(best.get("слабша_на_резистентних")),
        "успадковано_від": None if len(best.get("речовини") or []) == len(ais_ukr or []) else ai_key,
        "обʼєкт_матриці": best.get("обʼєкт"),
        "латинські_ключі": sho_keys,
        "нотатки_резистентності": res_notes,
        "таксономічний_міст": bridge_map.get(best["обʼєкт"]),
    }


def оцінити_покриття_програми(
    культура: str | None,
    заходи_5: list[dict[str, Any]],
    sho_targets: list[dict[str, Any]],
    *,
    протруйник_др: list[str] | tuple[str, ...] | None = None,
    небо: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Оцінює реальне матричне покриття цілей ШО активними проходами `заходи_5` та протруйником.

    Жодних підставних чисел (74/90/95%): де пари в `матриця_ефективності` і `пари_протруйників`
    відсутні — чесно ставить `покриття_відс=None`, `клас_ефективності="невідомо"`, `статус="невідомо"`.
    """
    к_ме = нормалізувати_культуру_для_матриці(культура)
    покриття_шо: list[dict[str, Any]] = []
    відомі_покриття: list[int] = []
    підтверджено = 0
    підтверджено_протруйником = 0
    невідомо = 0
    дір = 0
    суперечностей = 0
    seed_ais = [str(a) for a in (протруйник_др or ()) if a]

    def _спробувати_протруйник(sho_item: dict[str, Any], lat_keys_acc: set[str]) -> dict[str, Any] | None:
        if not seed_ais:
            return None
        oc_p = оцінити_дію_на_обʼєкт(культура, seed_ais, sho_item, клас_обробки="протруйник", небо=небо)
        lat_keys_acc.update(oc_p.get("латинські_ключі") or [])
        return oc_p if oc_p["знайдено"] else None

    for s in (sho_targets or [])[:8]:
        styp = str(s.get("тип") or "").lower()
        клас_обр = _клас_обробки_для_типу(styp)
        слоти = _слоти_для_типу(styp)
        matching_passes = [
            z for z in (заходи_5 or [])
            if z.get("діючі_речовини") and z.get("активно_у_сценарії") and z.get("id") in слоти
        ]
        all_lat_keys: set[str] = set(розв_язати_ключі_шо(s, к_ме, небо=небо))
        if not matching_passes:
            oc_seed = _спробувати_протруйник(s, all_lat_keys)
            if oc_seed is not None:
                cov_s = oc_seed["покриття_відс"]
                if cov_s is not None:
                    відомі_покриття.append(cov_s)
                підтверджено += 1
                підтверджено_протруйником += 1
                if oc_seed["суперечність"]:
                    суперечностей += 1
                r_s = oc_seed["ранг"] or 0
                статус_s = "закрито" if r_s >= 4 else ("частково" if r_s == 3 else "діра")
                if статус_s == "діра":
                    дір += 1
                покриття_шо.append({
                    "sho_id": s.get("sho_id"),
                    "назва": s.get("назва"),
                    "тип": s.get("тип"),
                    "джерело": s.get("джерело") or "небо_шо",
                    "покриття_відс": cov_s,
                    "закривають_заходи": ["протруйник"],
                    "найкращий_захід": "протруйник",
                    "спосіб_закриття": "протруйник",
                    "таксономічний_міст": oc_seed.get("таксономічний_міст"),
                    "статус": статус_s,
                    "клас_ефективності": oc_seed["клас"],
                    "ранг_ефективності": oc_seed["ранг"],
                    "джерело_ефективності": oc_seed["джерело"],
                    "суперечність": bool(oc_seed["суперечність"]),
                    "слабша_на_резистентних": bool(oc_seed["слабша_на_резистентних"]),
                    "латинські_ключі": sorted(all_lat_keys),
                })
                continue
            дір += 1
            відомі_покриття.append(0)
            покриття_шо.append({
                "sho_id": s.get("sho_id"),
                "назва": s.get("назва"),
                "тип": s.get("тип"),
                "джерело": s.get("джерело") or "небо_шо",
                "покриття_відс": 0,
                "закривають_заходи": [],
                "статус": "діра",
                "клас_ефективності": "немає обробки",
                "ранг_ефективності": None,
                "джерело_ефективності": None,
                "суперечність": False,
                "слабша_на_резистентних": False,
                "латинські_ключі": sorted(all_lat_keys),
            })
            continue

        оцінки_проходів: list[tuple[dict[str, Any], dict[str, Any]]] = []
        for z in matching_passes:
            ais_z = [str(d.get("назва") or "") for d in (z.get("діючі_речовини") or []) if d.get("назва")]
            oc = оцінити_дію_на_обʼєкт(культура, ais_z, s, клас_обробки=клас_обр, небо=небо)
            all_lat_keys.update(oc.get("латинські_ключі") or [])
            if oc["знайдено"]:
                оцінки_проходів.append((z, oc))

        if not оцінки_проходів:
            oc_seed = _спробувати_протруйник(s, all_lat_keys)
            if oc_seed is not None:
                cov_s = oc_seed["покриття_відс"]
                if cov_s is not None:
                    відомі_покриття.append(cov_s)
                підтверджено += 1
                підтверджено_протруйником += 1
                if oc_seed["суперечність"]:
                    суперечностей += 1
                r_s = oc_seed["ранг"] or 0
                статус_s = "закрито" if r_s >= 4 else ("частково" if r_s == 3 else "діра")
                if статус_s == "діра":
                    дір += 1
                покриття_шо.append({
                    "sho_id": s.get("sho_id"),
                    "назва": s.get("назва"),
                    "тип": s.get("тип"),
                    "джерело": s.get("джерело") or "небо_шо",
                    "покриття_відс": cov_s,
                    "закривають_заходи": ["протруйник"],
                    "найкращий_захід": "протруйник",
                    "спосіб_закриття": "протруйник",
                    "таксономічний_міст": oc_seed.get("таксономічний_міст"),
                    "статус": статус_s,
                    "клас_ефективності": oc_seed["клас"],
                    "ранг_ефективності": oc_seed["ранг"],
                    "джерело_ефективності": oc_seed["джерело"],
                    "суперечність": bool(oc_seed["суперечність"]),
                    "слабша_на_резистентних": bool(oc_seed["слабша_на_резистентних"]),
                    "латинські_ключі": sorted(all_lat_keys),
                })
                continue
            невідомо += 1
            покриття_шо.append({
                "sho_id": s.get("sho_id"),
                "назва": s.get("назва"),
                "тип": s.get("тип"),
                "джерело": s.get("джерело") or "небо_шо",
                "покриття_відс": None,
                "закривають_заходи": [z["id"] for z in matching_passes],
                "статус": "невідомо",
                "клас_ефективності": "невідомо",
                "ранг_ефективності": None,
                "джерело_ефективності": None,
                "суперечність": False,
                "слабша_на_резистентних": False,
                "латинські_ключі": sorted(all_lat_keys),
            })
            continue

        оцінки_проходів.sort(key=lambda pair: -(pair[1]["ранг"] or 0))
        best_z, best_oc = оцінки_проходів[0]
        base_cov = best_oc["покриття_відс"]
        # Бонус +3 лише коли ≥2 проходи з РІЗНИМИ групами MoA обидва мають ранг ≥ 4
        strong_moas: set[str] = set()
        strong_passes = 0
        for z, oc in оцінки_проходів:
            if (oc["ранг"] or 0) >= 4:
                z_moas = {str(m).upper() for d in (z.get("діючі_речовини") or []) for m in (d.get("moa_codes") or [])}
                if strong_passes == 0 or not (z_moas and z_moas <= strong_moas):
                    strong_passes += 1
                    strong_moas.update(z_moas)
        cov_pct = min(96, int(base_cov) + (3 if strong_passes >= 2 else 0)) if base_cov is not None else None
        if cov_pct is not None:
            відомі_покриття.append(cov_pct)
        підтверджено += 1
        any_conflict = any(oc["суперечність"] for _, oc in оцінки_проходів)
        if any_conflict:
            суперечностей += 1
        r_best = best_oc["ранг"] or 0
        if r_best >= 4:
            статус = "закрито"
        elif r_best == 3:
            статус = "частково"
        else:
            статус = "діра"
            дір += 1

        покриття_шо.append({
            "sho_id": s.get("sho_id"),
            "назва": s.get("назва"),
            "тип": s.get("тип"),
            "джерело": s.get("джерело") or "небо_шо",
            "покриття_відс": cov_pct,
            "закривають_заходи": [z["id"] for z in matching_passes],
            "найкращий_захід": best_z["id"],
            "статус": статус,
            "клас_ефективності": best_oc["клас"],
            "ранг_ефективності": best_oc["ранг"],
            "джерело_ефективності": best_oc["джерело"],
            "суперечність": any_conflict,
            "слабша_на_резистентних": bool(best_oc["слабша_на_резистентних"]),
            "успадковано_від": best_oc["успадковано_від"],
            "латинські_ключі": sorted(all_lat_keys),
            "нотатки_резистентності": best_oc["нотатки_резистентності"],
        })

    avg_cov = round(sum(відомі_покриття) / len(відомі_покриття)) if відомі_покриття else None
    return {
        "культура_матриці": к_ме,
        "покриття_шо": покриття_шо,
        "середнє_покриття_шо_відс": avg_cov,
        "кількість_підтверджено_матрицею": підтверджено,
        "кількість_підтверджено_протруйником": підтверджено_протруйником,
        "кількість_невідомо": невідомо,
        "кількість_дір": дір,
        "кількість_суперечностей": суперечностей,
    }


def підібрати_павутину_захисту(
    культура: str | None,
    sho_targets: list[dict[str, Any]],
    *,
    клас_обробки: str = "гербіцид",
    заблоковані_соло_moa: tuple[str, ...] | list[str] = (),
    заборонені_маркери: tuple[str, ...] | list[str] = (),
    sdhi_ліміт: int = 1,
    небо: dict[str, Any] | None = None,
    макс_проходів: int = 2,
) -> dict[str, Any]:
    """Жадібний багатоцільовий set-cover поверх авторитетної `матриця_ефективності`.

    Враховує:
      • `заборонені_маркери` (`ВЛ-ЗАХИСТ-ЗАБОРОНА-ІМІ`);
      • `заблоковані_соло_moa` (блокує одинарні д.р. із групи високого тиску резистентності);
      • `sdhi_ліміт` (`FRAC:7`, `ВЛ-ЗАХИСТ-SDHI-МАКС-СЕЗОН`);
      • різноманітність груп `HRAC/FRAC/IRAC` між проходами.
    """
    к_ме = нормалізувати_культуру_для_матриці(культура)
    if not к_ме:
        return {
            "статус": "немає_даних_матриці",
            "культура_матриці": None,
            "клас_обробки": клас_обробки,
            "цільові_шо": [],
            "обрані_проходи": [],
            "покриті_цілі": [],
            "непокриті_цілі": [],
            "частка_покриття_відс": None,
            "унікальні_moa": [],
            "суперечності_джерел": 0,
        }

    obj_records: list[dict[str, str]] = []
    seen_keys: set[str] = set()
    for s in sho_targets or []:
        t_cls = _клас_обробки_для_типу(s.get("тип"))
        if t_cls is not None and t_cls != клас_обробки:
            continue
        for lk in розв_язати_ключі_шо(s, к_ме, небо=небо):
            if lk not in seen_keys:
                seen_keys.add(lk)
                obj_records.append({"ключ": lk, "назва": str(s.get("назва") or lk)})

    if not obj_records:
        return {
            "статус": "немає_латинських_ключів",
            "культура_матриці": к_ме,
            "клас_обробки": клас_обробки,
            "цільові_шо": [],
            "обрані_проходи": [],
            "покриті_цілі": [],
            "непокриті_цілі": [],
            "частка_покриття_відс": None,
            "унікальні_moa": [],
            "суперечності_джерел": 0,
        }

    кандидати_raw = МЕ.варіанти(к_ме, клас_обробки, obj_records)
    blocked_solo = {str(m).strip().upper() for m in (заблоковані_соло_moa or ()) if m}

    # Попередня фільтрація за законами Власника та MoA
    фільтровані: list[dict[str, Any]] = []
    for c in кандидати_raw:
        ais_en = [str(a).strip().lower() for a in (c.get("речовини") or []) if a]
        if any(_чи_заборонена_др_англ(a, заборонені_маркери) for a in ais_en):
            continue
        moas = sorted({m for a in ais_en for m in _moa_для_англ_др(a, небо=небо)})
        if len(ais_en) == 1 and moas and set(moas) <= blocked_solo:
            continue
        is_sdhi = _чи_sdhi_англ(ais_en, moas)
        фільтровані.append({
            "речовини": ais_en,
            "ключ": c.get("ключ"),
            "moa_codes": moas,
            "is_sdhi": is_sdhi,
            "оцінки": c.get("оцінки") or {},
        })

    усі_цілі = {o["ключ"] for o in obj_records}
    покриті: set[str] = set()
    used_moas: set[str] = set()
    used_keys: set[str] = set()
    sdhi_used = 0
    обрані: list[dict[str, Any]] = []
    конфліктів = 0

    for _ in range(max(1, int(макс_проходів))):
        непокриті = усі_цілі - покриті
        if not непокриті:
            break
        best_cand = None
        best_score = None
        for c in фільтровані:
            if c["ключ"] in used_keys:
                continue
            if c["is_sdhi"] and sdhi_used >= int(sdhi_ліміт):
                continue
            new_good = 0
            rank_gain = 0
            conflicts_c = 0
            for t_key in непокриті:
                cell = c["оцінки"].get(t_key)
                if not cell:
                    continue
                rv = int(cell.get("ранг") or 0)
                if rv >= 4:
                    new_good += 1
                    rank_gain += rv
                elif rv == 3:
                    rank_gain += 2
                if cell.get("суперечність"):
                    conflicts_c += 1
            if new_good == 0 and rank_gain == 0:
                continue
            new_moas = len(set(c["moa_codes"]) - used_moas)
            moa_bonus = new_moas if c["moa_codes"] else 0
            score = (new_good, rank_gain, moa_bonus, -conflicts_c, -len(c["речовини"]))
            if best_score is None or score > best_score:
                best_score = score
                best_cand = c
        if best_cand is None:
            break

        closed_now: list[str] = []
        oc_summary: dict[str, dict[str, Any]] = {}
        srcs: set[str] = set()
        for t_key in sorted(усі_цілі):
            cell = best_cand["оцінки"].get(t_key)
            if not cell:
                continue
            rv = int(cell.get("ранг") or 0)
            oc_summary[t_key] = {
                "клас": cell.get("клас"),
                "ранг": rv,
                "джерело": cell.get("джерело"),
                "суперечність": bool(cell.get("суперечність")),
            }
            if cell.get("джерело"):
                srcs.add(str(cell["джерело"]))
            if rv >= 4 and t_key not in покриті:
                покриті.add(t_key)
                closed_now.append(t_key)
                if cell.get("суперечність"):
                    конфліктів += 1
        used_keys.add(best_cand["ключ"])
        used_moas.update(best_cand["moa_codes"])
        if best_cand["is_sdhi"]:
            sdhi_used += 1
        обрані.append({
            "речовини": best_cand["речовини"],
            "moa_codes": best_cand["moa_codes"],
            "is_sdhi": best_cand["is_sdhi"],
            "закриті_цілі": closed_now,
            "оцінки": oc_summary,
            "джерела": sorted(srcs),
        })

    непокриті_кінцеві = sorted(усі_цілі - покриті)
    cov_share = round(100.0 * len(покриті) / len(усі_цілі), 1) if усі_цілі else None
    return {
        "статус": "підібрано" if обрані else "немає_допустимих_кандидатів",
        "культура_матриці": к_ме,
        "клас_обробки": клас_обробки,
        "цільові_шо": sorted(усі_цілі),
        "обрані_проходи": обрані,
        "покриті_цілі": sorted(покриті),
        "непокриті_цілі": непокриті_кінцеві,
        "частка_покриття_відс": cov_share,
        "унікальні_moa": sorted(used_moas),
        "суперечності_джерел": конфліктів,
    }
