# -*- coding: utf-8 -*-
"""Первинний факт основного обробітку та окремий когортний контекст A1.1.

Не виводить глибину, рештки, трафік, фізичний стан або причинний ефект з
назви операції. Тест культури не переноситься як ефект на конкретне поле.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


FACTOR_ID = "обробіток.основний"
METHOD_ID = "A1.1"


def _hash(value: Any) -> str:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _load(path: Path) -> tuple[dict[str, Any] | None, str | None]:
    if not path.is_file():
        return None, None
    raw = path.read_bytes()
    obj = json.loads(raw.decode("utf-8-sig"))
    if not isinstance(obj, dict):
        raise ValueError(f"{path.name}: очікувався JSON-об'єкт")
    return obj, hashlib.sha256(raw).hexdigest()


def _source(kind: str, path: str, pointer: str, file_sha: str,
            value: Any, **extra: Any) -> dict[str, Any]:
    return {"source_id": hashlib.sha1(f"{kind}|{path}|{pointer}".encode("utf-8")).hexdigest()[:16],
            "тип": kind, "шлях": path, "рядок_або_json_path": pointer,
            "файл_sha256": file_sha, "підзначення_sha256": _hash(value), **extra}


def _norm(value: Any) -> str | None:
    # Точно правило фактори.py:норм_текст, без власної класифікації способів.
    return value.strip().lower().replace("’", "'") if isinstance(value, str) and value.strip() else None


def _year(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    return int(value) if isinstance(value, str) and value.isdecimal() else None


def зібрати(тека_поля: str | Path, шлях_факторів: str | Path,
           господарство: str, поле: str, сезон: int, культура: str,
           *, код_sha256: str) -> dict[str, Any]:
    """Адресний пакет `{fact, factor, method, sources, dependencies}`.

    `тека_поля` — каталог поля в незмінному знімку прогону. Читаються лише
    `історія/загальне.json` і `історія/обробіток.json`; фактична культура
    звіряється з `дані/фактори.json` за полем, сезоном і культурою.
    """
    if not all(isinstance(x, str) and x.strip() for x in (господарство, поле, культура)):
        raise ValueError("господарство, поле й культура обов'язкові")
    if not isinstance(сезон, int) or isinstance(сезон, bool) or сезон <= 0:
        raise ValueError("сезон: потрібен рік")
    if not isinstance(код_sha256, str) or len(код_sha256) != 64 or any(c not in "0123456789abcdef" for c in код_sha256):
        raise ValueError("код_sha256: потрібен перевірений SHA-256")

    root = Path(тека_поля)
    if root.name != поле:
        raise ValueError("тека_поля не відповідає переданому полю")
    general, general_sha = _load(root / "історія" / "загальне.json")
    tillage, tillage_sha = _load(root / "історія" / "обробіток.json")
    factors, factors_sha = _load(Path(шлях_факторів))
    if factors is None or not isinstance(factors.get("рядки"), list) or not isinstance(factors.get("тести"), list):
        raise ValueError("фактори.json: немає рядків або тестів")
    rows = [(i, r) for i, r in enumerate(factors["рядки"])
            if isinstance(r, dict) and r.get("поле") == поле
            and _year(r.get("рік")) == сезон and r.get("культура") == культура]
    context_rows = [(i, r) for i, r in enumerate(factors.get("контекстні_рядки") or [])
                    if isinstance(r, dict) and r.get("поле") == поле
                    and _year(r.get("рік")) == сезон and r.get("культура") == культура]
    tests = [(i, t) for i, t in enumerate(factors["тести"])
             if isinstance(t, dict) and t.get("культура") == культура
             and t.get("чинник") == "обробіток" and t.get("рід") == "сезон"
             and t.get("вид") in (None, "група")]
    if len(rows) > 1 or len(context_rows) > 1 or len(tests) > 1:
        raise ValueError("неоднозначний рядок або тест обробітку")
    row_i, row = rows[0] if rows else (None, None)
    row_pointer, row_kind = "/рядки", "похідний_рядок_поля"
    if row is None and context_rows:
        row_i, row = context_rows[0]
        row_pointer, row_kind = "/контекстні_рядки", "похідний_контекст_поля"
    elif row is not None and context_rows and _norm(context_rows[0][1].get("обробіток")) != _norm(row.get("обробіток")):
        raise ValueError("рядок урожайної когорти й спостережний контекст обробітку не збігаються")
    test_i, test = tests[0] if tests else (None, None)
    g = (general or {}).get("роки") or {}
    t = (tillage or {}).get("роки") or {}
    if not isinstance(g, dict) or not isinstance(t, dict):
        raise ValueError("історія: `роки` має бути об'єктом")
    season_general = g.get(str(сезон))
    season_tillage = t.get(str(сезон))
    if season_general is not None and not isinstance(season_general, dict):
        raise ValueError("загальне.json: сезон має бути об'єктом")
    if season_tillage is not None and not isinstance(season_tillage, dict):
        raise ValueError("обробіток.json: сезон має бути об'єктом")
    season_general = season_general or {}
    season_tillage = season_tillage or {}
    primary_value = _norm(season_tillage.get("основний"))
    row_value = _norm(row.get("обробіток")) if row else None
    same_crop = season_general.get("культура") == культура and season_general.get("рід") != "план"
    coherent = bool(primary_value and same_crop and row and row_value == primary_value)

    sources: list[dict[str, Any]] = []
    if season_general:
        sources.append(_source("первинна_культура_сезону", f"{господарство}/{поле}/історія/загальне.json",
                               f"/роки/{сезон}", general_sha,
                               {"культура": season_general.get("культура"),
                                "рід": season_general.get("рід")},
                               підполя=["культура", "рід"]))
    if primary_value:
        sources.append(_source("первинна_операція", f"{господарство}/{поле}/історія/обробіток.json",
                               f"/роки/{сезон}/основний", tillage_sha,
                               season_tillage["основний"], нормалізовано=primary_value))
    if row:
        subset = {k: row.get(k) for k in ("поле", "рік", "культура", "обробіток")}
        sources.append(_source(row_kind, "дані/фактори.json",
                               f"{row_pointer}/{row_i}", factors_sha, subset,
                               підполя=list(subset)))
    if test:
        sources.append(_source("когортний_тест_культури", "дані/фактори.json",
                               f"/тести/{test_i}", factors_sha, test,
                               метод="фактори.py:тест"))

    if not same_crop:
        reason = "первинна культура сезону не збігається або сезон є планом"
    elif not primary_value:
        reason = "у первинному журналі немає основної операції обробітку"
    elif not row:
        reason = "немає похідного рядка цього поля, сезону й культури"
    elif row_value != primary_value:
        reason = "похідний рядок не збігається з первинним журналом обробітку"
    else:
        reason = "операцію встановлено; глибина, рештки, трафік і фізичний наслідок не виміряні цим маршрутом"
    state = "факт_операції" if coherent else "не_оцінено"
    finding_id = hashlib.sha1(f"{господарство}|{поле}|{сезон}|{FACTOR_ID}".encode("utf-8")).hexdigest()[:16]
    dependencies = {
        "первинна_культура": _hash({"культура": season_general.get("культура"), "рід": season_general.get("рід")}),
        "первинна_операція": _hash(season_tillage.get("основний")),
        "похідний_рядок": _hash({k: row.get(k) for k in ("поле", "рік", "культура", "обробіток")}) if row else None,
        "когортний_тест": _hash(test) if test else None,
        "код_виробника": код_sha256,
    }
    revision = _hash({"finding_id": finding_id, **dependencies})
    fact = ({"код": FACTOR_ID, "значення": season_tillage["основний"],
             "нормалізовано": primary_value, "стан": "записано_в_журналі",
             "джерела": [s for s in sources if s["тип"] in ("первинна_культура_сезону", "первинна_операція")]}
            if primary_value and same_crop else None)
    factor = {
        "factor_id": FACTOR_ID, "finding_id": finding_id, "revision": revision,
        "назва": "Фактичний основний обробіток", "стан": state,
        "значення_поля": primary_value if coherent else None,
        "для_поля": None if coherent else reason,
        "напрям_впливу": "невідомо", "керованість": "система обробітку керована",
        "механізм": None, "чому": reason,
        "method_id": METHOD_ID,
        "висновок": (test.get("висновок") if test and test.get("висновок") != "неможливо" else
                     None if coherent else "неможливо"),
        "когортний_висновок": test.get("висновок") if test else None,
        "полів": test.get("полів") if test else None,
        "поле_сезонів": test.get("рядків") if test else None,
        "напрями_рішень": ["обробіток_і_трафік"],
        "стани_рішень": {"обробіток_і_трафік": {
            "стан": "потрібні_дані", "чому": reason,
            "джерело": sources}},
        "пов'язані_дії": [], "джерела": sources,
        "історичний_вплив_т_га": None, "історичний_вплив_грн": None,
        "майбутній_ефект_т_га": None, "майбутній_ефект_грн": None,
    }
    return {"fact": fact, "factor": factor,
            "method": {"method_id": METHOD_ID, "route": "фактори.py:тест",
                       "status": ("тест_неможливий" if test.get("висновок") == "неможливо" else
                                  "когортний_спостережний_контекст") if test else "тест_не_підключено",
                       "cohort_conclusion": test.get("висновок") if test else None,
                       "field_applicability": "факт_звірено" if coherent else "не_підтверджено",
                       "historical_effect_admitted": False,
                       "reason": "груповий тест не доводить причинного ефекту операції на цьому полі"},
            "sources": sources, "dependencies": dependencies}
