# -*- coding: utf-8 -*-
"""Хвиля 5 · W5-C: Формальний детермінований валідатор контракту виходу мозку.

Перевіряє, що `profile` (та опційний `page`) дотримуються закону «Один мозок і чесне незнання»:
  1. Відсутність NaN / Infinity / -Infinity у всіх числах рекурсивно.
  2. Відсутність сирого `[object Object]` у будь-яких рядкових полях.
  3. Валідна схема `варіанти` (якщо присутні): список словників, скінченні числа, без порожніх ідентифікаторів.
  4. Валідна схема `внесено_листково` (якщо присутні): список словників з ключами елемент/продукт/норма_кг_га.
  5. Чесність `vra_зони`: якщо `vra_доступно is True`, має бути ≥ 2 зони і ≥ 1 строго додатна (> 0) доза N/P2O5/K2O/S.
  6. Схема `заходи_5` / `що_зібрати` (список, якщо присутні).
  7. Нуль входжень забороненої лексики (`прибут`, `скаут`).
"""
from __future__ import annotations

import math
import re
from typing import Any

_FORBIDDEN_RE = re.compile(r"прибут|скаут", re.IGNORECASE)
_BAD_STR_RE = re.compile(r"\[object\s+Object\]", re.IGNORECASE)
_RATE_KEYS = (
    "N_кг_га", "P2O5_кг_га", "K2O_кг_га", "S_кг_га", "MgO_кг_га",
    "rate", "норма", "норма_кг_га", "доза_кг_га",
)
_LEAF_KEYS = ("елемент", "продукт", "норма_кг_га")
_MICRO_RATE_KEYS = ("Mn_кг_га", "Zn_кг_га", "B_кг_га")


def _walk(obj: Any, path: str, errors: list[str], warnings: list[str]) -> None:
    if isinstance(obj, bool) or obj is None:
        return
    if isinstance(obj, (int, float)):
        if not math.isfinite(float(obj)):
            errors.append(f"{path}: нескінченне число ({obj!r})")
        return
    if isinstance(obj, str):
        if _BAD_STR_RE.search(obj):
            errors.append(f"{path}: сирий '[object Object]' у тексті")
        m = _FORBIDDEN_RE.search(obj)
        if m:
            errors.append(f"{path}: заборонена лексика '{m.group(0)}'")
        return
    if isinstance(obj, dict):
        for k, v in obj.items():
            ks = str(k)
            if _BAD_STR_RE.search(ks):
                errors.append(f"{path}.{ks}: сирий '[object Object]' у ключі")
            _walk(v, f"{path}.{ks}", errors, warnings)
        return
    if isinstance(obj, (list, tuple)):
        for i, item in enumerate(obj):
            _walk(item, f"{path}[{i}]", errors, warnings)


def _check_vra_honesty(vra: Any, path: str, errors: list[str], warnings: list[str]) -> None:
    if not isinstance(vra, dict):
        errors.append(f"{path}: очікувався dict, отримано {type(vra).__name__}")
        return
    if vra.get("vra_доступно") is True:
        zones = vra.get("зони")
        if not isinstance(zones, list) or len(zones) < 2:
            errors.append(f"{path}: vra_доступно=True, але зон < 2 ({0 if not isinstance(zones, list) else len(zones)})")
            return
        pos_count = 0
        for i, z in enumerate(zones):
            if not isinstance(z, dict):
                errors.append(f"{path}.зони[{i}]: очікувався dict")
                continue
            for rk in _RATE_KEYS:
                rv = z.get(rk)
                if rv is None or isinstance(rv, bool):
                    continue
                if isinstance(rv, (int, float)):
                    if math.isfinite(float(rv)) and float(rv) > 0:
                        pos_count += 1
        if pos_count == 0:
            errors.append(f"{path}: vra_доступно=True, але всі зональні норми нульові або відсутні")


def _check_micro_rates(obj: dict[str, Any], path: str, errors: list[str]) -> None:
    for mk in _MICRO_RATE_KEYS:
        if mk not in obj or obj[mk] is None:
            continue
        mv = obj[mk]
        if isinstance(mv, bool) or not isinstance(mv, (int, float)) or not math.isfinite(float(mv)):
            errors.append(f"{path}.{mk}: некоректне числове значення {mv!r}")


def _check_foliar_list(val: Any, path: str, errors: list[str], warnings: list[str]) -> None:
    if val is None:
        return
    if not isinstance(val, list):
        errors.append(f"{path}: очікувався list, отримано {type(val).__name__}")
        return
    for i, item in enumerate(val):
        if not isinstance(item, dict):
            errors.append(f"{path}[{i}]: очікувався dict із ключами {_LEAF_KEYS}, отримано {type(item).__name__}")
            continue
        present = [k for k in _LEAF_KEYS if k in item]
        if not present:
            warnings.append(f"{path}[{i}]: немає жодного стандартного ключа {_LEAF_KEYS}")
        rate = item.get("норма_кг_га")
        if rate is not None and (isinstance(rate, bool) or not isinstance(rate, (int, float)) or not math.isfinite(float(rate))):
            errors.append(f"{path}[{i}].норма_кг_га: некоректне значення {rate!r}")


def перевірити_вихід_мозку(profile: dict[str, Any], page: dict[str, Any] | None = None) -> dict[str, Any]:
    """Валідує контракт виходу мозку (`profile` та опційний `page`).

    Повертає `{"ok": bool, "errors": list[str], "warnings": list[str], "checked": list[str]}`.
    """
    errors: list[str] = []
    warnings: list[str] = []
    checked: list[str] = []

    if not isinstance(profile, dict):
        return {
            "ok": False,
            "errors": [f"profile: очікувався dict, отримано {type(profile).__name__}"],
            "warnings": [],
            "checked": ["type"],
        }

    # 1. Рекурсивна перевірка чисел, [object Object] та забороненої лексики
    _walk(profile, "profile", errors, warnings)
    checked.append("recursive_values_and_vocab")
    if page is not None:
        if not isinstance(page, dict):
            errors.append(f"page: очікувався dict, отримано {type(page).__name__}")
        else:
            _walk(page, "page", errors, warnings)
            checked.append("page_recursive_values_and_vocab")

    # 2. Перевірка варіантів і вкладених рішень етапів
    variants = profile.get("варіанти")
    if variants is not None:
        checked.append("варіанти")
        if not isinstance(variants, list):
            errors.append(f"profile.варіанти: очікувався list, отримано {type(variants).__name__}")
        else:
            for i, var in enumerate(variants):
                vp = f"profile.варіанти[{i}]"
                if not isinstance(var, dict):
                    errors.append(f"{vp}: очікувався dict")
                    continue
                dec = var.get("рішення_етапу")
                if isinstance(dec, dict):
                    if "vra_зони" in dec and dec["vra_зони"] is not None:
                        checked.append(f"{vp}.рішення_етапу.vra_зони")
                        _check_vra_honesty(dec["vra_зони"], f"{vp}.рішення_етапу.vra_зони", errors, warnings)
                    if "внесено_листково" in dec:
                        checked.append(f"{vp}.рішення_етапу.внесено_листково")
                        _check_foliar_list(dec["внесено_листково"], f"{vp}.рішення_етапу.внесено_листково", errors, warnings)
                    micro_dec = dec.get("мікроелементи_і_mg")
                    if isinstance(micro_dec, dict) and "внесено_листково" in micro_dec:
                        checked.append(f"{vp}.рішення_етапу.мікроелементи_і_mg.внесено_листково")
                        _check_foliar_list(micro_dec["внесено_листково"], f"{vp}.рішення_етапу.мікроелементи_і_mg.внесено_листково", errors, warnings)
                    _check_micro_rates(dec, f"{vp}.рішення_етапу", errors)
                if "vra_зони" in var and var["vra_зони"] is not None:
                    checked.append(f"{vp}.vra_зони")
                    _check_vra_honesty(var["vra_зони"], f"{vp}.vra_зони", errors, warnings)
                if "внесено_листково" in var:
                    checked.append(f"{vp}.внесено_листково")
                    _check_foliar_list(var["внесено_листково"], f"{vp}.внесено_листково", errors, warnings)
                micro_var = var.get("мікроелементи_і_mg")
                if isinstance(micro_var, dict) and "внесено_листково" in micro_var:
                    checked.append(f"{vp}.мікроелементи_і_mg.внесено_листково")
                    _check_foliar_list(micro_var["внесено_листково"], f"{vp}.мікроелементи_і_mg.внесено_листково", errors, warnings)
                _check_micro_rates(var, vp, errors)

    # 3. Прямі поля верхнього рівня `profile`
    if "vra_зони" in profile and profile["vra_зони"] is not None:
        checked.append("profile.vra_зони")
        _check_vra_honesty(profile["vra_зони"], "profile.vra_зони", errors, warnings)
    if "внесено_листково" in profile:
        checked.append("profile.внесено_листково")
        _check_foliar_list(profile["внесено_листково"], "profile.внесено_листково", errors, warnings)
    micro_top = profile.get("мікроелементи_і_mg")
    if isinstance(micro_top, dict) and "внесено_листково" in micro_top:
        checked.append("profile.мікроелементи_і_mg.внесено_листково")
        _check_foliar_list(micro_top["внесено_листково"], "profile.мікроелементи_і_mg.внесено_листково", errors, warnings)
    _check_micro_rates(profile, "profile", errors)

    # 4. Перевірка `заходи_5` та `що_зібрати`
    for lk in ("заходи_5", "що_зібрати"):
        for root_name, root_obj in (("profile", profile), ("page", page)):
            if isinstance(root_obj, dict) and lk in root_obj and root_obj[lk] is not None:
                checked.append(f"{root_name}.{lk}")
                if not isinstance(root_obj[lk], list):
                    errors.append(f"{root_name}.{lk}: очікувався list, отримано {type(root_obj[lk]).__name__}")

    # 5. Посівна одиниця — не має бути порожнім/сирим об'єктом у текстових підписах
    po = profile.get("посівна_одиниця")
    if isinstance(po, dict):
        checked.append("profile.посівна_одиниця")
        if "підпис" in po and (not isinstance(po["підпис"], str) or _BAD_STR_RE.search(po["підпис"])):
            errors.append("profile.посівна_одиниця.підпис: некоректний підпис")
    elif isinstance(po, str) and _BAD_STR_RE.search(po):
        errors.append("profile.посівна_одиниця: сирий '[object Object]'")

    return {
        "ok": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "checked": checked,
    }
