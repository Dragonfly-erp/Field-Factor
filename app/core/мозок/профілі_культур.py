"""Єдиний довідник агропрофілів 22 культур SkyCore та світового захисту (Хвиля 13А).

Усі перевірки детерміновані: без вигаданих запасних чисел.
"""
from __future__ import annotations

import functools
import json
import pathlib
from typing import Any

_ШЛЯХ_ДАНИХ = pathlib.Path(__file__).resolve().parent / "дані"
_ШЛЯХ_ПРОФІЛІВ = _ШЛЯХ_ДАНИХ / "профілі_культур_skycore.json"
_ШЛЯХ_ЗАХИСТУ = _ШЛЯХ_ДАНИХ / "світовий_довідник_захисту.json"


@functools.lru_cache(maxsize=1)
def завантажити_профілі_культур() -> dict[str, dict[str, Any]]:
    if not _ШЛЯХ_ПРОФІЛІВ.exists():
        return {}
    raw = json.loads(_ШЛЯХ_ПРОФІЛІВ.read_text(encoding="utf-8"))
    return dict(raw.get("культури") or {})


@functools.lru_cache(maxsize=1)
def завантажити_світовий_захист() -> dict[str, Any]:
    if not _ШЛЯХ_ЗАХИСТУ.exists():
        return {}
    return json.loads(_ШЛЯХ_ЗАХИСТУ.read_text(encoding="utf-8"))


def канон_культури_skycore(назва: str | None) -> str | None:
    low = str(назва or "").strip().lower()
    if not low:
        return None
    profiles = завантажити_профілі_культур()
    if low in profiles:
        return low
    for key, prof in profiles.items():
        if key in low:
            return key
        for syn in prof.get("синоніми") or ():
            s = str(syn).lower()
            if s and (s == low or (len(s) >= 4 and s in low)):
                return key
    return None


def профіль_культури(назва: str | None) -> dict[str, Any]:
    ck = канон_культури_skycore(назва)
    if not ck:
        return {}
    return dict(завантажити_профілі_культур().get(ck) or {})


def додаткові_вікна_жнив() -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for ck, prof in завантажити_профілі_культур().items():
        wj = prof.get("вікно_жнив")
        if isinstance(wj, dict):
            out[ck] = dict(wj)
    return out


def _норм_др(ai: str) -> str:
    return str(ai or "").strip().lower().replace("c", "с")


def перевірити_фітотоксичність_культури(
    культура: str | None,
    ais: list[str] | tuple[str, ...],
    *,
    seed_safener: str | None = None,
    variety_trait: str | None = None,
    mode: str | None = None,
) -> dict[str, Any]:
    """Жорстка перевірка червоних прапорців фітотоксичності, антидоту та сортової толерантності.

    Повертає словник із `заблоковано`, `причини_блокування`, `потрібен_антидот`, `потрібен_сорт`.
    """
    prof = профіль_культури(культура)
    if not prof:
        return {
            "заблоковано": False,
            "причини_блокування": [],
            "потрібен_антидот": [],
            "потрібен_сорт": [],
        }
    ck = str(prof.get("канон") or культура or "")
    low_ais = [str(a or "").strip().lower() for a in (ais or ()) if str(a or "").strip()]
    banned_list = [str(b).strip().lower() for b in (prof.get("заборонені_др") or ())]
    safener_map = {str(k).strip().lower(): str(v) for k, v in (prof.get("антидот_насіння_для_др") or {}).items()}
    variety_map = {str(k).strip().lower(): str(v) for k, v in (prof.get("сортова_толерантність_для_др") or {}).items()}

    saf_low = str(seed_safener or "").strip().lower()
    var_low = str(variety_trait or "").strip().lower()

    reasons: list[str] = []
    need_safener: list[dict[str, str]] = []
    need_variety: list[dict[str, str]] = []

    for ai in low_ais:
        for bad in banned_list:
            if bad and bad in ai:
                reasons.append(f"Червоний прапорець фітотоксичності: «{ai}» заборонено для культури «{ck}».")
        for key_ai, req_saf in safener_map.items():
            if key_ai and key_ai in ai:
                ok_saf = ("флуксофенім" in saf_low or "fluxofenim" in saf_low or "concept" in saf_low) if "флуксофенім" in req_saf.lower() else bool(saf_low)
                if not ok_saf:
                    need_safener.append({"ai": ai, "safener": req_saf})
                    reasons.append(f"Без антидоту на насінні «{req_saf}» внесення «{ai}» на «{ck}» заблоковано.")
        for key_ai, req_var in variety_map.items():
            if key_ai and key_ai in ai:
                ok_var = bool(var_low) and ("clearfield" in var_low or "толер" in var_low or "підтвердж" in var_low or "стійк" in var_low)
                if not ok_var:
                    need_variety.append({"ai": ai, "requirement": req_var})

    return {
        "заблоковано": bool(reasons),
        "причини_блокування": reasons,
        "потрібен_антидот": need_safener,
        "потрібен_сорт": need_variety,
    }
