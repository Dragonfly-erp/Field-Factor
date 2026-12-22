# -*- coding: utf-8 -*-
"""Хвиля 2 · Пакет W2-A: Господарський MILP-оптимізатор портфеля посівів (`scipy.optimize.milp` / HiGHS).

Оптимізує розподіл технологічних пакетів `S1..S7` по всіх полях господарства одночасно з урахуванням:
  - квот культур (`мін/макс частка` та `мін/макс га`, типова стеля `макс_частка_культури = 40%`);
  - загального ліміту бюджету господарства (`грн`);
  - пікових вікон техніки (`весняна_сівба`, `осіння_сівба`, `ранні_жнива`, `пізні_жнива` в `га`);
  - пропускної здатності сушарки за сезон (`т/добу × діб`);
  - чесного закону «немає даних ≠ 0» (поля без площі або без цін не підставляють фейкові `0`/`100 га`).
"""
from __future__ import annotations

import copy
from dataclasses import dataclass, field
from typing import Any

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

from app.core.мозок import контекст_плану as КП

ВЕРСІЯ_МОДУЛЯ = "портфель_мілп/1.0"

ДНІ_АГРОВІКОН_ТИПОВІ: dict[str, int] = {
    "весняна_сівба": 12,
    "осіння_сівба": 14,
    "ранні_жнива": 14,
    "пізні_жнива": 18,
}

БАЗОВА_ВОЛОГІСТЬ_КУЛЬТУР: dict[str, float] = {
    "кукурудза": 14.0,
    "пшениця озима": 14.0,
    "ячмінь ярий": 14.0,
    "жито озиме": 14.0,
    "соя": 12.0,
    "горох": 14.0,
    "гречка": 14.0,
    "соняшник": 8.0,
    "ріпак озимий": 8.0,
}

_ОСІННІ_КУЛЬТУРИ = frozenset({"пшениця озима", "ріпак озимий", "жито озиме", "ячмінь озимий"})
_РАННІ_ЖНИВА = frozenset({"пшениця озима", "ячмінь ярий", "ячмінь озимий", "ріпак озимий", "горох", "жито озиме"})
_НІШЕВІ_КУЛЬТУРИ = frozenset({
    "гречка", "просо", "коріандр", "гірчиця біла", "гірчиця",
    "льон олійний", "льон", "нут", "сочевиця", "квасоля", "сорго",
})
_НІШЕВІ_ТИПОВА_СТЕЛЯ = 0.15
_АЛІАСИ_КУЛЬТУР: dict[str, str] = {
    "кукурудза на зерно": "кукурудза",
    "кукурудза": "кукурудза",
    "пшениця яра": "пшениця яра",
    "яра пшениця": "пшениця яра",
    "пшениця озима": "пшениця озима",
    "озима пшениця": "пшениця озима",
    "пшениця": "пшениця озима",
    "ріпак озимий": "ріпак озимий",
    "озимий ріпак": "ріпак озимий",
    "ріпак ярий": "ріпак ярий",
    "ріпак": "ріпак озимий",
    "жито озиме": "жито озиме",
    "озиме жито": "жито озиме",
    "жито": "жито озиме",
    "ячмінь озимий": "ячмінь озимий",
    "озимий ячмінь": "ячмінь озимий",
    "ячмінь ярий": "ячмінь ярий",
    "ячмінь": "ячмінь ярий",
    "соя": "соя",
    "соняшник": "соняшник",
    "горох": "горох",
    "гречка": "гречка",
}


def _fnum(val: Any) -> float | None:
    if isinstance(val, bool) or val is None:
        return None
    if isinstance(val, (int, float)):
        f = float(val)
        return f if np.isfinite(f) else None
    return None


def _канон_культури(raw: Any) -> str:
    txt = " ".join(str(raw or "").strip().lower().split())
    if not txt:
        return ""
    if txt in _АЛІАСИ_КУЛЬТУР:
        return _АЛІАСИ_КУЛЬТУР[txt]
    for alias, canon in _АЛІАСИ_КУЛЬТУР.items():
        if alias in txt:
            return canon
    return txt


def _класифікувати_вікна_культури(crop: Any) -> tuple[str, str]:
    c_can = _канон_культури(crop)
    sowing = "осіння_сівба" if (c_can in _ОСІННІ_КУЛЬТУРИ or "озим" in c_can) else "весняна_сівба"
    harvest = "ранні_жнива" if (c_can in _РАННІ_ЖНИВА or "озим" in c_can) else "пізні_жнива"
    return sowing, harvest


def _обчислити_бал_пресета(
    owner_axes: dict[str, Any],
    farm_preset: КП.FarmPreset,
    raw_score: float | None = None,
) -> float:
    if raw_score is not None and isinstance(raw_score, (int, float)):
        return float(raw_score)
    пр_інфо = КП.ПРЕСЕТИ_ГОСПОДАРСТВА.get(farm_preset) or КП.ПРЕСЕТИ_ГОСПОДАРСТВА["збалансований"]
    ваги = пр_інфо["ваги_осей"]
    g = float(_fnum(owner_axes.get("гроші")) or 0.5)
    s = float(_fnum(owner_axes.get("стабільність")) or 0.5)
    pot = float(_fnum(owner_axes.get("потенціал")) or 0.5)
    penalty = 0.12 if (farm_preset == "збалансований" and min(g, s, pot) < 0.35) else 0.0
    return round(ваги["гроші"] * g + ваги["стабільність"] * s + ваги["потенціал"] * pot - penalty, 4)


@dataclass
class ОбмеженняПортфеля:
    """Портфельні обмеження на рівні всього господарства."""

    макс_частка_культури: float | None = 0.40
    квоти_культур: dict[str, dict[str, float]] = field(default_factory=dict)
    ліміт_бюджету_грн: float | None = None
    ліміти_техніки: dict[str, float] | None = None
    потужність_сушарки_т_добу: float | None = None
    днів_роботи_сушарки: int = 20
    джерело_техніки: str | None = None
    застосувати_стелю_нішевих: bool = True

    @classmethod
    def з_словника(cls, raw: ОбмеженняПортфеля | dict[str, Any] | None) -> "ОбмеженняПортфеля":
        if isinstance(raw, ОбмеженняПортфеля):
            return raw
        d = raw if isinstance(raw, dict) else {}
        max_sh = d["макс_частка_культури"] if "макс_частка_культури" in d else 0.40
        src_t = str(d.get("джерело_техніки") or "").strip() or None
        return cls(
            макс_частка_культури=float(max_sh) if _fnum(max_sh) is not None else None,
            квоти_культур=copy.deepcopy(d.get("квоти_культур") or {}),
            ліміт_бюджету_грн=_fnum(d.get("ліміт_бюджету_грн")),
            ліміти_техніки=copy.deepcopy(d.get("ліміти_техніки")) if isinstance(d.get("ліміти_техніки"), dict) else None,
            потужність_сушарки_т_добу=_fnum(d.get("потужність_сушарки_т_добу")),
            днів_роботи_сушарки=max(1, int(d.get("днів_роботи_сушарки") or 20)),
            джерело_техніки=src_t,
            застосувати_стелю_нішевих=bool(d.get("застосувати_стелю_нішевих", True)),
        )


@dataclass
class КандидатПоляПортфеля:
    """Нормалізований допустимий технологічний пакет конкретного поля для MILP."""

    field_id: str
    field_name: str
    area_ha: float
    package_id: str
    package_title: str
    crop: str
    crop_canon: str
    margin_uah_ha: float | None
    cost_uah_ha: float | None
    preset_score: float
    owner_axes: dict[str, float]
    peak_risk_3wx: float
    sowing_bucket: str
    harvest_bucket: str
    wet_tonnes_norm: float | None
    wet_tonnes_wet: float | None
    missing_prices: list[str]
    blocked: bool = False
    is_base_best: bool = False
    plan_3y_crops: tuple[str, ...] = ()
    raw_package: dict[str, Any] = field(default_factory=dict)


@dataclass
class _ЛінійнеОбмеження:
    key: str
    label: str
    kind: str  # "upper" | "lower"
    coeffs: np.ndarray
    rhs: float
    unit: str
    scale: float
    ctype: str


def обчислити_ліміти_техніки_з_парку(
    farm_machines: list[dict[str, Any]] | None,
    *,
    дні_вікон: dict[str, int] | None = None,
) -> dict[str, float] | None:
    """Обчислює пропускну здатність сівалок і комбайнів за вікнами (`га`) з реального `farm_machine`.

    Не вигадує техніку: якщо жодна машина не має `productivity_ha_day > 0`, повертає `None`.
    """
    if not farm_machines:
        return None
    windows = {**ДНІ_АГРОВІКОН_ТИПОВІ, **(дні_вікон or {})}
    planter_ha_day = 0.0
    combine_ha_day = 0.0
    for m in farm_machines:
        if not isinstance(m, dict):
            continue
        ha_day = _fnum(m.get("productivity_ha_day") if m.get("productivity_ha_day") is not None else m.get("ha_per_day"))
        if ha_day is None or ha_day <= 0:
            continue
        txt = f"{m.get('kind') or ''} {m.get('category') or ''} {m.get('name') or ''} {m.get('operation') or ''}".lower()
        if any(k in txt for k in ("комбайн", "combine", "lexion", "s780", "s680", "tucano", "axial-flow")):
            combine_ha_day += ha_day
        elif any(k in txt for k in ("сівал", "сівб", "planter", "sow", "maestro", "tempo", "vaderstad", "kinze")):
            planter_ha_day += ha_day

    limits: dict[str, float] = {}
    if planter_ha_day > 0:
        limits["весняна_сівба_га"] = round(planter_ha_day * float(windows["весняна_сівба"]), 1)
        limits["осіння_сівба_га"] = round(planter_ha_day * float(windows["осіння_сівба"]), 1)
    if combine_ha_day > 0:
        limits["ранні_жнива_га"] = round(combine_ha_day * float(windows["ранні_жнива"]), 1)
        limits["пізні_жнива_га"] = round(combine_ha_day * float(windows["пізні_жнива"]), 1)
    return limits or None


def _витягти_метрики_кандидата(
    field_id: str,
    field_name: str,
    area_ha: float,
    pkg: dict[str, Any],
    *,
    farm_preset: КП.FarmPreset,
    is_base_best: bool = False,
) -> КандидатПоляПортфеля:
    crop = str(pkg.get("культура_сезону") or pkg.get("культура") or "").strip()
    c_canon = _канон_культури(crop)
    sow_b, harv_b = _класифікувати_вікна_культури(crop)

    by_wx = pkg.get("by_weather_contexts") if isinstance(pkg.get("by_weather_contexts"), dict) else {}
    ctx_norm = by_wx.get("нормальний")
    ctx_wet = by_wx.get("вологий")

    def _stage_dec(ctx_obj: Any, stage: str) -> dict[str, Any]:
        if ctx_obj is None:
            return {}
        so = getattr(ctx_obj, "stage_outputs", None) if not isinstance(ctx_obj, dict) else ctx_obj.get("stage_outputs")
        if not isinstance(so, dict):
            return {}
        vars_l = (so.get(stage) or {}).get("варіанти") or []
        return (vars_l[0].get("рішення_етапу") if isinstance(vars_l, list) and vars_l else None) or {}

    bud_dec = _stage_dec(ctx_norm, "бюджет")
    missing_prices = [str(x) for x in (pkg.get("відсутні_ціни") or bud_dec.get("відсутні_ціни") or [])]

    margin_ha = _fnum(
        pkg.get("очікувана_маржа_сер_грн_га")
        if pkg.get("очікувана_маржа_сер_грн_га") is not None
        else (pkg.get("очікувана_різниця_грн_га") if pkg.get("очікувана_різниця_грн_га") is not None else pkg.get("margin_uah_ha"))
    )

    cost_ha = _fnum(pkg.get("cost_uah_ha") if pkg.get("cost_uah_ha") is not None else pkg.get("витрати_усього_грн_га"))
    if cost_ha is None and bud_dec:
        norm_b = (bud_dec.get("три_погоди") or {}).get("нормальний") or {}
        if not missing_prices:
            cost_ha = _fnum(norm_b.get("витрати_усього_грн_га"))

    def _wet_t(ctx_obj: Any, wx_name: str) -> float | None:
        exp_w = _fnum(pkg.get(f"wet_tonnes_{wx_name}") if wx_name == "norm" else None)
        if exp_w is not None:
            return round(exp_w, 3)
        harv_dec = _stage_dec(ctx_obj, "збирання")
        b_dec = _stage_dec(ctx_obj, "бюджет")
        tri_key = "нормальний" if wx_name == "norm" else "вологий"
        yield_t = _fnum(((b_dec.get("три_погоди") or {}).get(tri_key) or {}).get("урожай_т_га"))
        if yield_t is None:
            yield_t = _fnum(pkg.get("урожай_т_га"))
        rem_pts = _fnum(harv_dec.get("зняти_вологи_пп"))
        if rem_pts is None:
            moist = _fnum(harv_dec.get("вологість_входу_відс") or pkg.get("вологість_входу_відс"))
            basis = _fnum(harv_dec.get("базис_вологості_відс")) or БАЗОВА_ВОЛОГІСТЬ_КУЛЬТУР.get(c_canon, 14.0)
            if moist is not None:
                rem_pts = max(0.0, moist - basis)
        if rem_pts is None or yield_t is None:
            return None
        return round(yield_t * area_ha, 3) if rem_pts > 0.0 else 0.0

    wet_norm = _fnum(pkg.get("wet_tonnes")) if _fnum(pkg.get("wet_tonnes")) is not None else _wet_t(ctx_norm, "norm")
    wet_wet = _wet_t(ctx_wet, "wet") if ctx_wet is not None else wet_norm

    axes = dict(pkg.get("осі_власника_3") or {"гроші": 0.5, "стабільність": 0.5, "потенціал": 0.5})
    preset_match = pkg.get("пресет") == farm_preset
    p_score = _obчиcлити_бал_пресета_безпечно(axes, farm_preset, _fnum(pkg.get("бал_пресета")) if preset_match else None)

    rot_dec = _stage_dec(ctx_norm, "ротація")
    raw_p3 = pkg.get("план_3_роки") or pkg.get("plan_3y") or rot_dec.get("план_3_роки") or []
    p3_crops: list[str] = []
    if isinstance(raw_p3, (list, tuple)):
        for _it in raw_p3[:3]:
            if isinstance(_it, str) and _it.strip():
                p3_crops.append(_канон_культури(_it))
            elif isinstance(_it, dict):
                _cn = _it.get("культура") or _it.get("crop")
                if _cn:
                    p3_crops.append(_канон_культури(str(_cn)))
    elif isinstance(raw_p3, dict):
        for _yk in sorted(raw_p3.keys(), key=lambda x: str(x))[:3]:
            _cv = raw_p3[_yk]
            if isinstance(_cv, str) and _cv.strip():
                p3_crops.append(_канон_культури(_cv))

    return КандидатПоляПортфеля(
        field_id=str(field_id),
        field_name=str(field_name),
        area_ha=float(area_ha),
        package_id=str(pkg.get("ід_пакета") or pkg.get("package_id") or f"PKG_{crop}"),
        package_title=str(pkg.get("назва_пакета") or crop),
        crop=crop,
        crop_canon=c_canon,
        margin_uah_ha=margin_ha,
        cost_uah_ha=cost_ha,
        preset_score=p_score,
        owner_axes={k: float(_fnum(v) or 0.0) for k, v in axes.items()},
        peak_risk_3wx=float(_fnum(pkg.get("пік_ризику_3_погод")) or 0.5),
        sowing_bucket=sow_b,
        harvest_bucket=harv_b,
        wet_tonnes_norm=wet_norm,
        wet_tonnes_wet=wet_wet,
        missing_prices=missing_prices,
        blocked=bool(pkg.get("заблоковано_воротами")),
        is_base_best=is_base_best,
        plan_3y_crops=tuple(p3_crops),
        raw_package={k: v for k, v in pkg.items() if k != "by_weather_contexts"},
    )


def _obчиcлити_бал_пресета_безпечно(
    axes: dict[str, Any],
    farm_preset: КП.FarmPreset,
    raw_score: float | None,
) -> float:
    return _обчислити_бал_пресета(axes, farm_preset, raw_score)


def _зібрати_лінійні_обмеження(
    cands: list[КандидатПоляПортфеля],
    valid_field_ids: list[str],
    total_area: float,
    обм: ОбмеженняПортфеля,
) -> tuple[list[_ЛінійнеОбмеження], np.ndarray, list[str]]:
    """Формує єдиний список портфельних обмежень та маску заборони неповних кандидатів."""
    n = len(cands)
    constraints: list[_ЛінійнеОбмеження] = []
    upper_x = np.ones(n, dtype=float)
    warnings: list[str] = []

    norm_quotas: dict[str, dict[str, float]] = {}
    for raw_c, qdict in (обм.квоти_культур or {}).items():
        if isinstance(qdict, dict):
            norm_quotas[_канон_культури(raw_c)] = {
                k: float(v) for k, v in qdict.items() if _fnum(v) is not None
            }

    all_crops = sorted({c.crop_canon for c in cands if c.crop_canon} | set(norm_quotas.keys()))
    area_by_field: dict[str, float] = {}
    for cand in cands:
        area_by_field.setdefault(cand.field_id, cand.area_ha)

    # Адаптація портфельної межі для малого господарства (1–2 поля, напр. Королівське агро)
    _MIN_TECH_FIELD_HA = 0.05
    small_farm_cap_ha: float | None = None
    if обм.макс_частка_культури is not None and обм.макс_частка_культури < 1.0:
        if len(valid_field_ids) == 2:
            areas_2 = [float(area_by_field.get(fid, 0.0)) for fid in valid_field_ids]
            min_single_ha = min(areas_2) if areas_2 else 0.0
            max_single_ha = max(areas_2) if areas_2 else 0.0
            if min_single_ha < _MIN_TECH_FIELD_HA:
                warnings.append(
                    "Одне з двох полів менше технічного порогу 0,05 га — "
                    "обмеження частки культури не застосовано."
                )
            elif max_single_ha < total_area - 1e-6:
                eps = min(1e-3, min_single_ha * 0.5)
                eff_cap_ha = max(обм.макс_частка_культури * total_area, max_single_ha + eps * 0.1)
                small_farm_cap_ha = min(eff_cap_ha, total_area - eps)
                warnings.append(
                    f"Мале господарство (2 поля): стелю {обм.макс_частка_культури * 100:.0f}% адаптовано "
                    f"до не більше 1 поля на культуру (до {small_farm_cap_ha / total_area * 100:.0f}%), "
                    f"щоб уникнути 100% монокультури."
                )
        elif len(valid_field_ids) == 1:
            warnings.append("Одне прив’язане поле — портфельна межа часток культур не застосовується.")

    # 1. Квоти культур (`min_share`, `max_share`, `min_ha`, `max_ha` + типова стеля `макс_частка_культури`)
    for c_canon in all_crops:
        q = norm_quotas.get(c_canon, {})
        vec_ha = np.array([cand.area_ha if cand.crop_canon == c_canon else 0.0 for cand in cands], dtype=float)
        if np.all(vec_ha == 0.0) and "min_share" not in q and "min_ha" not in q:
            continue

        cap_ha: float | None = None
        cap_desc = ""
        if "max_ha" in q:
            cap_ha = q["max_ha"]
            cap_desc = f"квота «{c_canon}» ≤ {cap_ha:g} га"
        if "max_share" in q:
            sh_ha = q["max_share"] * total_area
            if cap_ha is None or sh_ha < cap_ha:
                cap_ha = sh_ha
                cap_desc = f"квота «{c_canon}» ≤ {q['max_share'] * 100:.0f}% ({cap_ha:.1f} га)"
        elif обм.макс_частка_культури is not None and len(valid_field_ids) >= 3:
            cap_ha = обм.макс_частка_культури * total_area
            cap_desc = f"стеля культури «{c_canon}» ≤ {обм.макс_частка_культури * 100:.0f}% ({cap_ha:.1f} га)"
        elif small_farm_cap_ha is not None:
            cap_ha = small_farm_cap_ha
            cap_desc = f"адаптована стеля «{c_canon}» ≤ {cap_ha / total_area * 100:.0f}% (не більше 1 з 2 полів)"

        # W13: захист від перекосу портфеля нішевою культурою (напр. 30 % гречки без контракту Власника)
        explicit_quota = any(k in q for k in ("max_ha", "max_share", "min_ha", "min_share"))
        if (
            cap_ha is not None
            and обм.застосувати_стелю_нішевих
            and обм.макс_частка_культури is not None
            and обм.макс_частка_культури < 1.0
            and len(valid_field_ids) >= 4
            and c_canon in _НІШЕВІ_КУЛЬТУРИ
            and not explicit_quota
        ):
            crop_field_areas = sorted({cand.area_ha for cand in cands if cand.crop_canon == c_canon and cand.area_ha > 0})
            if crop_field_areas:
                niche_base_ha = _НІШЕВІ_ТИПОВА_СТЕЛЯ * total_area
                niche_cap_ha = max(niche_base_ha, crop_field_areas[0] + 1e-3)
                if niche_cap_ha < cap_ha:
                    cap_ha = niche_cap_ha
                    cap_desc = (
                        f"типова стеля нішевої культури «{c_canon}» ≤ "
                        f"{cap_ha / total_area * 100:.1f}% ({cap_ha:.1f} га)"
                    )
                    warnings.append(
                        f"Нішева культура «{c_canon}»: без контракту Власника обмежено до "
                        f"{cap_ha / total_area * 100:.0f}% площі (типова стеля 15% або 1 найменше поле)."
                    )

        if cap_ha is not None:
            constraints.append(_ЛінійнеОбмеження(
                key=f"crop_max:{c_canon}",
                label=cap_desc,
                kind="upper",
                coeffs=vec_ha,
                rhs=float(cap_ha),
                unit="га",
                scale=max(1.0, total_area),
                ctype="квота_культури",
            ))

        floor_ha: float | None = None
        floor_desc = ""
        if "min_ha" in q:
            floor_ha = q["min_ha"]
            floor_desc = f"мінімум «{c_canon}» ≥ {floor_ha:g} га"
        if "min_share" in q:
            sh_floor = q["min_share"] * total_area
            if floor_ha is None or sh_floor > floor_ha:
                floor_ha = sh_floor
                floor_desc = f"мінімум «{c_canon}» ≥ {q['min_share'] * 100:.0f}% ({floor_ha:.1f} га)"
        if floor_ha is not None and floor_ha > 0:
            constraints.append(_ЛінійнеОбмеження(
                key=f"crop_min:{c_canon}",
                label=floor_desc,
                kind="lower",
                coeffs=vec_ha,
                rhs=float(floor_ha),
                unit="га",
                scale=max(1.0, total_area),
                ctype="квота_культури",
            ))

    # 2. Бюджетний ліміт господарства (`грн`) з чесним контролем неповних цін
    if обм.ліміт_бюджету_грн is not None:
        unpriced_fields: list[str] = []
        for fid in valid_field_ids:
            fc = [i for i, cand in enumerate(cands) if cand.field_id == fid]
            priced = [i for i in fc if cands[i].cost_uah_ha is not None]
            if not priced:
                unpriced_fields.append(cands[fc[0]].field_name)
            elif len(priced) < len(fc):
                for i in fc:
                    if cands[i].cost_uah_ha is None:
                        upper_x[i] = 0.0
        if unpriced_fields:
            warnings.append(
                f"Ліміт бюджету {обм.ліміт_бюджету_грн:,.0f} грн не застосовано строго: бракує повних цін на полях ({', '.join(unpriced_fields[:4])})"
            )
        else:
            vec_cost = np.array([float(cand.cost_uah_ha or 0.0) * cand.area_ha for cand in cands], dtype=float)
            constraints.append(_ЛінійнеОбмеження(
                key="budget_max",
                label=f"ліміт бюджету ≤ {обм.ліміт_бюджету_грн:,.0f} грн",
                kind="upper",
                coeffs=vec_cost,
                rhs=float(обм.ліміт_бюджету_грн),
                unit="грн",
                scale=max(1.0, float(обм.ліміт_бюджету_грн)),
                ctype="бюджет",
            ))

    # 3. Вікна техніки (`га` на кожне вікно)
    if обм.ліміти_техніки:
        bucket_labels = {
            "весняна_сівба": "весняна сівба",
            "осіння_сівба": "осіння сівба",
            "ранні_жнива": "ранні жнива",
            "пізні_жнива": "пізні жнива",
        }
        for b_key, b_name in bucket_labels.items():
            raw_lim = обм.ліміти_техніки.get(f"{b_key}_га")
            if raw_lim is None:
                raw_lim = обм.ліміти_техніки.get(b_key)
            lim_ha = _fnum(raw_lim)
            if lim_ha is None:
                continue
            is_sow = "сівба" in b_key
            vec_m = np.array(
                [cand.area_ha if ((cand.sowing_bucket if is_sow else cand.harvest_bucket) == b_key) else 0.0 for cand in cands],
                dtype=float,
            )
            constraints.append(_ЛінійнеОбмеження(
                key=f"machinery:{b_key}",
                label=f"вікно техніки ({b_name}) ≤ {lim_ha:g} га",
                kind="upper",
                coeffs=vec_m,
                rhs=float(lim_ha),
                unit="га",
                scale=max(1.0, float(lim_ha), total_area),
                ctype="техніка",
            ))

    # 4. Потужність сушарки (`т/добу × діб` на вологе зерно в нормальний рік)
    if обм.потужність_сушарки_т_добу is not None:
        cap_t = float(обм.потужність_сушарки_т_добу) * float(обм.днів_роботи_сушарки)
        missing_dry_fields: list[str] = []
        for fid in valid_field_ids:
            fc = [i for i, cand in enumerate(cands) if cand.field_id == fid]
            known = [i for i in fc if cands[i].wet_tonnes_norm is not None]
            if not known:
                missing_dry_fields.append(cands[fc[0]].field_name)
            elif len(known) < len(fc):
                for i in fc:
                    if cands[i].wet_tonnes_norm is None:
                        upper_x[i] = 0.0
        if missing_dry_fields:
            warnings.append(
                f"Ліміт сушарки {cap_t:,.0f} т не застосовано строго: бракує врожаю/вологості на полях ({', '.join(missing_dry_fields[:4])})"
            )
        else:
            vec_dry = np.array([float(cand.wet_tonnes_norm or 0.0) for cand in cands], dtype=float)
            constraints.append(_ЛінійнеОбмеження(
                key="dryer_max",
                label=f"потужність сушарки ≤ {cap_t:,.0f} т ({обм.потужність_сушарки_т_добу:g} т/добу × {обм.днів_роботи_сушарки} діб)",
                kind="upper",
                coeffs=vec_dry,
                rhs=cap_t,
                unit="т",
                scale=max(1.0, cap_t),
                ctype="сушарка",
            ))

    # 1б. Крок 6: багаторічні обмеження допустимості на роки t+1 і t+2 із `plan_3y` (без вигаданих цін років 2–3!)
    if обм.макс_частка_культури is not None and обм.макс_частка_культури < 1.0 and len(valid_field_ids) >= 3:
        for yr_idx in (1, 2):
            yr_crops = sorted({c.plan_3y_crops[yr_idx] for c in cands if len(c.plan_3y_crops) > yr_idx and c.plan_3y_crops[yr_idx]})
            fields_with_yr = {c.field_id for c in cands if len(c.plan_3y_crops) > yr_idx and c.plan_3y_crops[yr_idx]}
            if len(fields_with_yr) < 2:
                continue
            cap_yr_ha = обм.макс_частка_культури * total_area
            for yc in yr_crops:
                vec_y = np.array(
                    [cand.area_ha if (len(cand.plan_3y_crops) > yr_idx and cand.plan_3y_crops[yr_idx] == yc) else 0.0 for cand in cands],
                    dtype=float,
                )
                if np.all(vec_y == 0.0):
                    continue
                constraints.append(
                    _ЛінійнеОбмеження(
                        key=f"max_share_y{yr_idx + 1}:{yc}",
                        label=f"рік t+{yr_idx} стеля «{yc}» ≤ {обм.макс_частка_культури * 100:.0f}% ({cap_yr_ha:.1f} га)",
                        kind="upper",
                        coeffs=vec_y,
                        rhs=cap_yr_ha,
                        unit="га",
                        scale=max(1.0, total_area),
                        ctype="квота_3р",
                    )
                )

    return constraints, upper_x, warnings


def оптимізувати_портфель_мілп(
    candidates_by_field: dict[str, dict[str, Any]],
    *,
    farm_preset: КП.FarmPreset = "збалансований",
    обмеження: ОбмеженняПортфеля | dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Розв'язує глобальну MILP-задачу вибору пакета для кожного поля господарства.

    `candidates_by_field`: `{field_id: {"field_name": str, "area_ha": float | None, "packages": list[dict]}}`
    """
    обм = ОбмеженняПортфеля.з_словника(обмеження)
    excluded_fields: list[dict[str, Any]] = []
    cands: list[КандидатПоляПортфеля] = []
    best_by_field: dict[str, КандидатПоляПортфеля] = {}
    valid_field_ids: list[str] = []

    for fid in sorted(candidates_by_field.keys()):
        fentry = candidates_by_field[fid] or {}
        fname = str(fentry.get("field_name") or fid)
        area_f = _fnum(fentry.get("area_ha"))
        if area_f is None or area_f <= 0.0:
            excluded_fields.append({"field_id": fid, "field_name": fname, "причина": "немає_площі"})
            continue

        raw_pkgs = list(fentry.get("packages") or [])
        open_pkgs = [p for p in raw_pkgs if isinstance(p, dict) and not p.get("заблоковано_воротами")]
        pool = open_pkgs if open_pkgs else [p for p in raw_pkgs if isinstance(p, dict)]
        if not pool:
            excluded_fields.append({"field_id": fid, "field_name": fname, "причина": "немає_допустимих_пакетів"})
            continue

        # Дедуплікація по `ід_пакета`, першим іде індивідуальний лідер #1
        seen_pid: set[str] = set()
        field_cands: list[КандидатПоляПортфеля] = []
        for idx_p, pkg in enumerate(pool):
            cand = _витягти_метрики_кандидата(fid, fname, area_f, pkg, farm_preset=farm_preset, is_base_best=(idx_p == 0))
            if cand.package_id in seen_pid:
                continue
            seen_pid.add(cand.package_id)
            field_cands.append(cand)

        if not field_cands:
            excluded_fields.append({"field_id": fid, "field_name": fname, "причина": "немає_допустимих_пакетів"})
            continue

        valid_field_ids.append(fid)
        best_by_field[fid] = field_cands[0]
        cands.extend(field_cands)

    total_area = sum(best_by_field[fid].area_ha for fid in valid_field_ids)
    if not valid_field_ids or total_area <= 0.0:
        return {
            "рушій_оптимізації": "scipy_highs_milp",
            "статус_оптимізації": "недостатньо_даних",
            "обрано_за_полем": {},
            "поля_без_площі_не_враховано": excluded_fields,
            "загальна_площа_га": None,
            "площа_за_культурою_га": {},
            "структура_посівів_відс": {},
            "жертва_коня": [],
            "порушені_обмеження": [],
            "попередження": ["Немає жодного поля з відомою площею та допустимим пакетом."],
            "завантаження_ресурсів": {},
            "зведення_портфеля": {
                "оптимізована_різниця_грн": None,
                "індивідуальна_різниця_грн": None,
                "сумарна_ціна_поступок_грн": None,
                "сумарні_витрати_грн": None,
                "статус_цін": "немає_даних",
            },
        }

    # Детермінований порядок змінних + індекси
    field_pos = {fid: idx for idx, fid in enumerate(valid_field_ids)}
    n = len(cands)
    constraints, upper_x, warnings = _зібрати_лінійні_обмеження(cands, valid_field_ids, total_area, обм)

    # Перевірка, чи відома маржа на ВСІХ кандидатах (для чисто грошової цільової функції `максимум_маржі`)
    all_margins_known = all(c.margin_uah_ha is not None for c in cands)
    use_pure_margin = farm_preset == "максимум_маржі" and all_margins_known

    # Цільова функція (мінімізуємо `-obj`, бо `scipy.optimize.milp` мінімізує) з нормалізацією масштабів (Крок 6)
    c_obj = np.zeros(n, dtype=float)
    for i, cand in enumerate(cands):
        if use_pure_margin:
            val = float(cand.margin_uah_ha) * cand.area_ha + 1e-3 * cand.area_ha * cand.preset_score
        else:
            margin_tie = (float(cand.margin_uah_ha) / 100000.0 * 0.05) if cand.margin_uah_ha is not None else 0.0
            val = cand.area_ha * (cand.preset_score + margin_tie)
        c_obj[i] = -val
    obj_scale = max(1.0, float(np.max(np.abs(c_obj)))) if n > 0 else 1.0
    c_milp = c_obj / obj_scale

    # Індивідуальний оптимум кожного поля без портфельних обмежень (інваріантно до порядку списку!)
    for fid in valid_field_ids:
        f_indices = [i for i, c in enumerate(cands) if c.field_id == fid]
        best_by_field[fid] = cands[min(f_indices, key=lambda idx: (float(c_obj[idx]), cands[idx].package_id))]

    # Матриця рівностей вибору: рівно 1 пакет на кожне поле
    rows_a: list[np.ndarray] = []
    lb_list: list[float] = []
    ub_list: list[float] = []

    for fid in valid_field_ids:
        row = np.zeros(n, dtype=float)
        for i, cand in enumerate(cands):
            if cand.field_id == fid:
                row[i] = 1.0
        rows_a.append(row)
        lb_list.append(1.0)
        ub_list.append(1.0)

    # Додаткові портфельні обмеження (Фаза 1: жорсткі)
    for con in constraints:
        rows_a.append(con.coeffs)
        if con.kind == "upper":
            lb_list.append(-np.inf)
            ub_list.append(con.rhs)
        else:
            lb_list.append(con.rhs)
            ub_list.append(np.inf)

    milp_opts = {"time_limit": 10.0, "mip_rel_gap": 1e-4}
    res1 = milp(
        c=c_milp,
        integrality=np.ones(n, dtype=int),
        bounds=Bounds(lb=np.zeros(n, dtype=float), ub=upper_x),
        constraints=LinearConstraint(np.vstack(rows_a), lb_list, ub_list),
        options=milp_opts,
    )

    opt_status = "оптимально"
    x_sol: np.ndarray | None = res1.x if res1.success and res1.x is not None else None
    violated: list[dict[str, Any]] = []

    # Фаза 2: чесна діагностика нерозв'язності через невід'ємні слаки `s_j >= 0`
    if x_sol is None:
        opt_status = "нерозвязні_обмеження"
        m = len(constraints)
        total_vars = n + m
        c_rel = np.zeros(total_vars, dtype=float)
        c_rel[:n] = c_milp
        # Штраф слаку мусить безумовно домінувати над ціллю: після нормалізації `obj_scale`
        # сума |c_milp_i * x_i| по всьому портфелю обмежена `len(valid_field_ids)` (рівно 1 вибір
        # на поле, |c_milp_i| <= 1) — тож множник, що з запасом перевищує цю межу, гарантує:
        # жодна вигода в цілі не "перекупить" зайву одиницю порушення (знайдено й перевірено
        # на синтетичному портфелі 20 полів Хвилі 18, де старий фіксований множник 100 програвав).
        _big_m = 1000.0 * max(1.0, float(len(valid_field_ids)))
        for j, con in enumerate(constraints):
            c_rel[n + j] = _big_m / max(1e-6, con.scale)

        integrality_rel = np.concatenate([np.ones(n, dtype=int), np.zeros(m, dtype=int)])
        lb_rel = np.zeros(total_vars, dtype=float)
        ub_rel = np.concatenate([upper_x, np.full(m, np.inf, dtype=float)])

        rows_rel: list[np.ndarray] = []
        lb_con_rel: list[float] = []
        ub_con_rel: list[float] = []

        for fid in valid_field_ids:
            row = np.zeros(total_vars, dtype=float)
            for i, cand in enumerate(cands):
                if cand.field_id == fid:
                    row[i] = 1.0
            rows_rel.append(row)
            lb_con_rel.append(1.0)
            ub_con_rel.append(1.0)

        for j, con in enumerate(constraints):
            row = np.zeros(total_vars, dtype=float)
            row[:n] = con.coeffs
            if con.kind == "upper":
                row[n + j] = -1.0  # A*x - s <= rhs
                lb_con_rel.append(-np.inf)
                ub_con_rel.append(con.rhs)
            else:
                row[n + j] = 1.0   # A*x + s >= rhs
                lb_con_rel.append(con.rhs)
                ub_con_rel.append(np.inf)
            rows_rel.append(row)

        res2 = milp(
            c=c_rel,
            integrality=integrality_rel,
            bounds=Bounds(lb=lb_rel, ub=ub_rel),
            constraints=LinearConstraint(np.vstack(rows_rel), lb_con_rel, ub_con_rel),
            options=milp_opts,
        )
        if res2.success and res2.x is not None:
            x_sol = res2.x[:n]
            warnings.append("Обмеження суперечливі — показано найменш болючий компроміс із фіксацією порушень.")
        else:
            # Крайній випадок (наприклад, на всіх кандидатах поля не було ціни при масці upper_x=0):
            x_sol = np.zeros(n, dtype=float)
            for fid in valid_field_ids:
                idx_first = next(i for i, c in enumerate(cands) if c.field_id == fid)
                x_sol[idx_first] = 1.0
            warnings.append("Жорсткі обмеження блокують усі доступні варіанти — показано базовий набір №1.")

    # Збираємо обрані кандидати на кожне поле (ровно 1 з найбільшим x_sol)
    chosen_by_field: dict[str, КандидатПоляПортфеля] = {}
    chosen_vec = np.zeros(n, dtype=float)
    for fid in valid_field_ids:
        f_indices = [i for i, c in enumerate(cands) if c.field_id == fid]
        best_i = max(f_indices, key=lambda idx: float(x_sol[idx]))
        chosen_vec[best_i] = 1.0
        chosen_by_field[fid] = cands[best_i]

    # Перевіряємо фактичне дотримання всіх обмежень
    binding_reasons: list[str] = []
    quota_usage: dict[str, dict[str, Any]] = {}
    machinery_usage: dict[str, dict[str, Any]] = {}
    budget_usage: dict[str, Any] = {}
    dryer_usage: dict[str, Any] = {}

    for con in constraints:
        actual = float(np.dot(con.coeffs, chosen_vec))
        is_violated = (actual > con.rhs + 1e-4) if con.kind == "upper" else (actual < con.rhs - 1e-4)
        is_tight = abs(actual - con.rhs) <= max(1e-3, 0.02 * max(1.0, con.rhs))
        if is_tight or is_violated:
            if con.label not in binding_reasons:
                binding_reasons.append(con.label)
        if is_violated:
            diff_v = round(actual - con.rhs if con.kind == "upper" else con.rhs - actual, 2)
            violated.append({
                "тип": con.ctype,
                "обмеження": con.label,
                "ліміт": round(con.rhs, 2),
                "факт": round(actual, 2),
                "перевищення_або_дефіцит": diff_v,
                "одиниця": con.unit,
                "пояснення": f"Порушено «{con.label}»: факт {actual:,.2f} {con.unit} vs ліміт {con.rhs:,.2f} {con.unit}",
            })
        if con.key.startswith("crop_"):
            _, c_name = con.key.split(":", 1)
            q_rec = quota_usage.setdefault(c_name, {"площа_га": round(actual, 2), "частка_відс": round(actual / total_area * 100.0, 1)})
            q_rec["ліміт_макс_га" if con.kind == "upper" else "ліміт_мін_га"] = round(con.rhs, 2)
        elif con.key.startswith("machinery:"):
            _, b_name = con.key.split(":", 1)
            machinery_usage[b_name] = {
                "факт_га": round(actual, 2),
                "ліміт_га": round(con.rhs, 2),
                "завантаження_відс": round(actual / max(1e-6, con.rhs) * 100.0, 1) if con.rhs > 0 else None,
            }
        elif con.key == "budget_max":
            budget_usage = {
                "факт_грн": round(actual, 0),
                "ліміт_грн": round(con.rhs, 0),
                "завантаження_відс": round(actual / max(1e-6, con.rhs) * 100.0, 1) if con.rhs > 0 else None,
            }
        elif con.key == "dryer_max":
            dryer_usage = {
                "факт_вологого_зерна_т": round(actual, 1),
                "ліміт_т": round(con.rhs, 1),
                "завантаження_відс": round(actual / max(1e-6, con.rhs) * 100.0, 1) if con.rhs > 0 else None,
            }

    if violated and opt_status == "оптимально":
        opt_status = "нерозвязні_обмеження"

    # Структура посівів і підсумки + чесні «жертви коня»
    area_by_crop: dict[str, float] = {}
    sacrifices: list[dict[str, Any]] = []
    opt_margins: list[float] = []
    base_margins: list[float] = []
    opt_costs: list[float] = []
    any_missing_margin = False
    any_missing_cost = False

    reason_text = "; ".join(binding_reasons[:3]) if binding_reasons else "глобальна збалансованість портфеля господарства"

    for fid in valid_field_ids:
        star = chosen_by_field[fid]
        best = best_by_field[fid]
        if star.crop:
            area_by_crop[star.crop] = round(area_by_crop.get(star.crop, 0.0) + star.area_ha, 2)

        if star.margin_uah_ha is not None:
            opt_margins.append(star.margin_uah_ha * star.area_ha)
        else:
            any_missing_margin = True

        if best.margin_uah_ha is not None:
            base_margins.append(best.margin_uah_ha * best.area_ha)

        if star.cost_uah_ha is not None:
            opt_costs.append(star.cost_uah_ha * star.area_ha)
        else:
            any_missing_cost = True

        if star.package_id != best.package_id:
            if best.margin_uah_ha is not None and star.margin_uah_ha is not None:
                loss_uah: float | None = round((best.margin_uah_ha - star.margin_uah_ha) * star.area_ha, 0)
                loss_reason = None
            else:
                loss_uah = None
                loss_reason = "не пораховано — відсутні повні ціни"
            sacrifices.append({
                "field_id": fid,
                "field_name": star.field_name,
                "площа_га": round(star.area_ha, 2),
                "від_культури": best.crop,
                "до_культури": star.crop,
                "від_пакета": best.package_id,
                "до_пакета": star.package_id,
                "ціна_поступки_поля_грн": loss_uah,
                "причина_ціни_поступки": loss_reason,
                "втрата_балу_пресета": round(best.preset_score - star.preset_score, 4),
                "виграш_господарства": f"Оптимальна заміна ({reason_text})",
            })

    shares_pct = {k: round(v / total_area * 100.0, 1) for k, v in sorted(area_by_crop.items())}

    # Додаємо площу по решті культур без явної квоти в `quota_usage`
    for c_name, ha_val in area_by_crop.items():
        cc = _канон_культури(c_name)
        if cc not in quota_usage:
            quota_usage[cc] = {"площа_га": round(ha_val, 2), "частка_відс": round(ha_val / total_area * 100.0, 1)}

    opt_diff_sum = round(sum(opt_margins), 0) if (not any_missing_margin and len(opt_margins) == len(valid_field_ids)) else None
    base_diff_sum = round(sum(base_margins), 0) if (not any_missing_margin and len(base_margins) == len(valid_field_ids)) else None
    cost_sum = round(sum(opt_costs), 0) if (not any_missing_cost and len(opt_costs) == len(valid_field_ids)) else None

    if sacrifices:
        if all(s["ціна_поступки_поля_грн"] is not None for s in sacrifices):
            sac_sum: float | None = round(sum(float(s["ціна_поступки_поля_грн"]) for s in sacrifices), 0)
        else:
            sac_sum = None
    else:
        sac_sum = 0.0 if opt_diff_sum is not None else None

    price_status = "повна" if (not any_missing_margin and not any_missing_cost) else (
        "часткова_без_маржі" if any_missing_margin and not any_missing_cost else "неповні_ціни"
    )

    mach_source = обм.джерело_техніки or ("дані_господарства" if (обм.ліміти_техніки or machinery_usage) else "не_задано")

    # Крок 6: структура посівів на 3 роки (t, t+1, t+2) без вигаданих цін років 2–3
    shares_3y: dict[str, dict[str, float]] = {}
    for yr_idx, yr_lbl in ((0, "рік_1"), (1, "рік_2"), (2, "рік_3")):
        yr_area: dict[str, float] = {}
        yr_tot = 0.0
        for cand in chosen_by_field.values():
            c_y = cand.crop_canon if yr_idx == 0 else (cand.plan_3y_crops[yr_idx] if len(cand.plan_3y_crops) > yr_idx else "")
            if c_y:
                yr_area[c_y] = yr_area.get(c_y, 0.0) + cand.area_ha
                yr_tot += cand.area_ha
        if yr_area and yr_tot > 0:
            shares_3y[yr_lbl] = {k: round(v / yr_tot * 100.0, 1) for k, v in sorted(yr_area.items())}

    return {
        "рушій_оптимізації": "scipy_highs_milp",
        "статус_оптимізації": opt_status,
        "обрано_за_полем": chosen_by_field,
        "поля_без_площі_не_враховано": excluded_fields,
        "загальна_площа_га": round(total_area, 2),
        "площа_за_культурою_га": area_by_crop,
        "структура_посівів_відс": shares_pct,
        "структура_посівів_3_роки_відс": shares_3y,
        "примітка_цін_3р": "поточний орієнтир цін, не прогноз",
        "жертва_коня": sacrifices,
        "порушені_обмеження": violated,
        "попередження": warnings,
        "джерело_техніки": mach_source,
        "завантаження_ресурсів": {
            "квоти_культур": quota_usage,
            "бюджет": budget_usage or ({"факт_грн": cost_sum} if cost_sum is not None else {}),
            "техніка": machinery_usage,
            "сушарка": dryer_usage,
            "джерело_техніки": mach_source,
        },
        "зведення_портфеля": {
            "оптимізована_різниця_грн": opt_diff_sum,
            "індивідуальна_різниця_грн": base_diff_sum,
            "сумарна_ціна_поступок_грн": sac_sum,
            "сумарні_витрати_грн": cost_sum,
            "статус_цін": price_status,
            "джерело_техніки": mach_source,
        },
    }
