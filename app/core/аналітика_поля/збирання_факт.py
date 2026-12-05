# -*- coding: utf-8 -*-
"""Дата фактичного збирання як первинний контекст, без причинної атрибуції.

Дата звільнення поля потрібна для оцінки наступної ротації та сівби, проте
не встановлює строкову оптимальність, втрати, якість або ефект урожаю.
"""

from __future__ import annotations

from datetime import date
import hashlib
import json
from pathlib import Path
from typing import Any


FACTOR_ID = "збирання.дата"


def _hash(value: Any) -> str:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _date(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    try:
        return date.fromisoformat(value.strip()).isoformat()
    except ValueError:
        return None


def зібрати(тека_поля: str | Path, господарство: str, поле: str,
           сезон: int, культура: str, *, код_sha256: str,
           дата_знань: str | None = None) -> dict[str, Any]:
    """Повернути `{fact, factor, sources, dependencies}` за первинним журналом.

    Порожній або плановий сезон не означає, що збирання не відбулося.
    Висновок надає точну причину непідтвердженого факту.
    """
    if not all(isinstance(x, str) and x.strip() for x in (господарство, поле, культура)):
        raise ValueError("господарство, поле й культура обов'язкові")
    if not isinstance(сезон, int) or isinstance(сезон, bool) or сезон <= 0:
        raise ValueError("сезон: потрібен рік")
    if not isinstance(код_sha256, str) or len(код_sha256) != 64 or any(c not in "0123456789abcdef" for c in код_sha256):
        raise ValueError("код_sha256: потрібен SHA-256")
    asof = _date(дата_знань) if дата_знань is not None else None
    if дата_знань is not None and asof is None:
        raise ValueError("дата_знань: потрібна дата ISO")
    root = Path(тека_поля)
    if root.name != поле:
        raise ValueError("тека_поля не відповідає полю")
    source_path = root / "історія" / "загальне.json"
    raw = source_path.read_bytes() if source_path.is_file() else None
    general = json.loads(raw.decode("utf-8-sig")) if raw is not None else None
    if general is not None and not isinstance(general, dict):
        raise ValueError("загальне.json: очікувався JSON-об'єкт")
    years = (general or {}).get("роки") or {}
    if not isinstance(years, dict):
        raise ValueError("загальне.json: `роки` має бути об'єктом")
    entry = years.get(str(сезон))
    if entry is not None and not isinstance(entry, dict):
        raise ValueError("загальне.json: сезон має бути об'єктом")
    entry = entry or {}
    same_crop = entry.get("культура") == культура
    actual = entry.get("рід") != "план"
    harvest = _date(entry.get("збирання"))
    sow = _date(entry.get("посів"))
    chronology = (sow is None or harvest is None or sow <= harvest)
    visible = asof is None or harvest is None or harvest <= asof
    sow_visible = asof is None or (sow is not None and sow <= asof)
    verified = bool(same_crop and actual and harvest and chronology and visible)
    source = ({"source_id": hashlib.sha1(f"{господарство}|{поле}|{сезон}|збирання".encode("utf-8")).hexdigest()[:16],
               "тип": "первинний_сезон", "шлях": f"{господарство}/{поле}/історія/загальне.json",
               "рядок_або_json_path": f"/роки/{сезон}",
               "файл_sha256": hashlib.sha256(raw).hexdigest(),
               "підзначення_sha256": _hash({k: entry.get(k) for k in ("культура", "рід", "посів", "збирання")}),
               "підполя": ["культура", "рід", "посів", "збирання"]}
              if raw is not None and entry and visible else None)
    if not entry:
        reason = "первинного запису сезону немає"
    elif not same_crop:
        reason = "первинна культура сезону не збігається"
    elif not actual:
        reason = "сезон позначений планом, а не виконанням"
    elif not harvest:
        reason = "фактичної дати збирання у форматі ISO немає"
    elif not chronology:
        reason = "дата збирання передує записаній даті сівби"
    elif not visible:
        reason = "фактична дата збирання станом на дату знань невідома"
    else:
        reason = "дату підтверджено; втрати, вологість і якість збирання цим записом не виміряні"
    dependencies = {"первинна_культура": _hash({k: entry.get(k) for k in ("культура", "рід")}),
                    "первинна_дата": _hash(entry.get("збирання") if visible else None),
                    "первинний_посів": _hash(entry.get("посів") if sow_visible else None),
                    "дата_знань": asof, "код_виробника": код_sha256}
    fid = hashlib.sha1(f"{господарство}|{поле}|{сезон}|{FACTOR_ID}".encode("utf-8")).hexdigest()[:16]
    fact = ({"код": FACTOR_ID, "значення": harvest, "стан": "записано_в_журналі",
             "джерела": [source]} if verified and source else None)
    decision_reason = ("Дата звільнення поля відома; придатність наступної культури й строку сівби "
                       "потребує її вибору та інших умов." if verified else reason)
    factor = {
        "factor_id": FACTOR_ID, "finding_id": fid,
        "revision": _hash({"finding_id": fid, **dependencies}),
        "назва": "Фактична дата збирання", "стан": "факт_дати" if verified else "не_оцінено",
        "значення_поля": harvest if verified else None,
        "для_поля": None if verified else reason,
        "напрям_впливу": "невідомо", "керованість": "організація збирання керована",
        "механізм": None, "чому": reason,
        "напрями_рішень": ["ротація", "сівба"],
        "стани_рішень": {direction: {"стан": "потрібні_дані", "чому": decision_reason,
                                     "джерело": [source] if source else []}
                           for direction in ("ротація", "сівба")},
        "пов'язані_дії": [], "джерела": [source] if source else [],
        "історичний_вплив_т_га": None, "історичний_вплив_грн": None,
        "майбутній_ефект_т_га": None, "майбутній_ефект_грн": None,
    }
    return {"fact": fact, "factor": factor, "sources": factor["джерела"],
            "dependencies": dependencies}
