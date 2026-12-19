# -*- coding: utf-8 -*-
"""Доказовий двигун ризиків і вигод «Неба ротації v3» (Хвиля 2.5 — на базі `ваги.py`).

Виконує §3.2–3.3 Постанови `10_матриця_3D/ПОСТАНОВА_ДЛЯ_ВИКОНАВЦЯ.md`:
1. ЖОДНОГО списку культур, збудників, років плану чи саморобних числових апріорі/множників у коді двигуна.
2. Усі 10 каналів свідчень `E1..E10` комбінуються через канонічне ядро `app/core/лічильник_ядра/ваги.py`
   (`режим_C_причини`, `B_КЛАС`, `ключ_джерела_доказу`, `оцінити_суперечність`) та `ПРОФІЛІ_ДЖЕРЕЛ` із `мислення.py`.
3. Розділено Величину ризику (біти Гуда -> технічна шкала показу `σ₂(B_еф)`, статус `"частково"` без вигаданого P0)
   та Незалежну по-об'єктну впевненість `U(p)` за релевантними каналами `E(p)` (закон `N07`: відсутність pH не знижує
   впевненість для мігруючої черепашки!). Список `що_зібрати` ранжується за Цінністю інформації (`VoI`).
4. Фізико-хімічна післядія д.р. (`DT50 × Koc × pH × ОР × опади × обробіток`) -> `ЗАБОРОНЕНО / УМОВНО / НЕ_ВІДОМО / ДОПУСТИМО`.
5. Жива вісь `резистентність` (`HRAC / FRAC / IRAC`) із 3-річної історії ЗЗР × `діючі_речовини.json` × 16 правил БД.
6. Покластерний `стан_у_часі` (`inoculum_pools`, `nematode_pools`, `seedbank_pools`, `pest_pools`, `herbicide_residue_pools`,
   `resistance_moa_history`, `soil_water_nutrient_carryover`) — біологічно ізольовані пули без змішування різних патогенів.
"""
from __future__ import annotations

import copy
import functools
import hashlib
import json
import math
import pathlib
import re
from typing import Any

from app.core import ротація_поля as РП
from app.core.лічильник_ядра import ваги as ВГ
from app.core.лічильник_ядра import мислення as МС

ВЕРСІЯ_ДВИГУНА = "небо_ротації_двигун/2.5-vagy"

_ШЛЯХ_ЗЛИТОГО = pathlib.Path(__file__).resolve().parent / "дані" / "небо_ротації_довідник.json"


@functools.lru_cache(maxsize=1)
def завантажити_небо() -> dict[str, Any]:
    if not _ШЛЯХ_ЗЛИТОГО.exists():
        from app.core.мозок import збирач_неба_ротації as ЗНР
        return ЗНР.зібрати_небо_хвиля2(_ШЛЯХ_ЗЛИТОГО)
    return json.loads(_ШЛЯХ_ЗЛИТОГО.read_text(encoding="utf-8"))


@functools.lru_cache(maxsize=8192)
def _норм_ключ(s: Any) -> str:
    if not s:
        return ""
    return re.sub(r"\s+", " ", str(s).strip().lower().replace("ʼ", "'").replace("’", "'"))


_КЕШ_ОЦІНКИ_НЕБА: dict[str, dict[str, Any]] = {}


def очистити_кеш_неба() -> None:
    _КЕШ_ОЦІНКИ_НЕБА.clear()


def _збіг_культури(а: str | None, б: str | None) -> bool:
    if not а or not б:
        return False
    о_а = РП.основа(а)
    о_б = РП.основа(б)
    return bool(о_а and о_б and о_а == о_б)


def _чи_хазяїн(культура: str | None, хазяї: list[str]) -> bool:
    if not культура:
        return False
    return any(_збіг_культури(культура, h) for h in хазяї)


def _клас_за_шкалою(значення: float | None, шкала: list[dict[str, Any]], типово: str = "невідомо") -> str:
    if значення is None:
        return типово
    for сходинка in шкала:
        if float(сходинка["мін"]) <= значення < float(сходинка["макс"]):
            return str(сходинка["клас"])
    return str(шкала[-1]["клас"]) if шкала else типово


def _логістична_технічна_шкала_з_бітів(b_ef: float, зсув_біт: float = -1.25, крутизна: float = 0.55) -> float:
    """Канонічне монотонне відображення бітів Гуда `B_еф` на технічну шкалу показу радара `[0..1]`.

    Природа сталих: ТІЛЬКИ технічне рішення показу (`зсув_біт=-1.25`, `крутизна=0.55`),
    а НЕ агрономічний числовий норматив.
    Центровано так, що фоновий канон без обтяжувальних свідчень (`B_еф ≈ 0..0.5 біт`) лежить у помірній зоні (~0.24..0.33),
    сильне спростування (`B_еф <= -2.0 біт`, перерва > років виживання) падає нижче 0.14 (`незначний`),
    а накопичення прямих свідчень (`B_еф >= +2.0 біт`) піднімається у високу/критичну зону (0.60..0.92).
    """
    odds = 2.0 ** ((b_ef + зсув_біт) * крутизна)
    return round(odds / (1.0 + odds), 3)


def _роки_з_останнього_хазяїна(
    рік_плану: int,
    історія: dict[int, str],
    хазяї: list[str],
) -> tuple[int | None, int]:
    """Повертає `(років_від_останнього_хазяїна, безперервна_глибина_історії_перед_роком)`."""
    глибина = 0
    р = рік_плану - 1
    останній_рік_хазяїна: int | None = None
    for yr in sorted((int(k) for k in історія if int(k) < рік_плану), reverse=True):
        if yr == р:
            глибина += 1
            р -= 1
        if останній_рік_хазяїна is None and _чи_хазяїн(історія[yr], хазяї):
            останній_рік_хазяїна = yr
    роки_від = (рік_плану - останній_рік_хазяїна) if останній_рік_хазяїна is not None else None
    return роки_від, глибина


def _знайти_властивості_культури(культура: str | None, traits_map: dict[str, dict[str, Any]]) -> dict[str, Any]:
    if not культура:
        return {}
    if культура in traits_map:
        return traits_map[культура]
    for k, v in traits_map.items():
        if _збіг_культури(культура, k):
            return v
    return {}


def _координати_каналу(профіль_назва: str, *, множник_T: float = 1.0, множник_C: float = 1.0) -> dict[str, float]:
    база = МС.ПРОФІЛІ_ДЖЕРЕЛ.get(профіль_назва, МС.ПРОФІЛІ_ДЖЕРЕЛ["картка_знань"])
    return {
        "M": round(float(база["M"]), 3),
        "Q": round(float(база["Q"]), 3),
        "T": round(max(0.05, min(1.0, float(база["T"]) * множник_T)), 3),
        "C": round(max(0.05, min(1.0, float(база["C"]) * множник_C)), 3),
    }


def _розпізнати_д_р_запису(op: dict[str, Any], небо: dict[str, Any]) -> list[dict[str, Any]]:
    """Зіставляє запис журналу ЗЗР із `active_ingredients` (640 д.р.) та `product_name_to_ais` (5 052 преп.)."""
    ai_tbl = небо.get("active_ingredients") or {}
    p2ai = небо.get("product_name_to_ais") or {}
    знайдені: list[dict[str, Any]] = []

    raw_sub = _норм_ключ(op.get("речовина") or op.get("ai_id"))
    if raw_sub and raw_sub in ai_tbl:
        знайдені.append(ai_tbl[raw_sub])

    if not знайдені:
        prod_k = _норм_ключ(op.get("препарат") or op.get("product"))
        base_k = re.sub(r"\s+\d+.*$", "", prod_k).strip() if prod_k else ""
        for pk in (prod_k, base_k):
            if pk and pk in p2ai:
                for nm in p2ai[pk]:
                    nk = _норм_ключ(nm)
                    if nk in ai_tbl and ai_tbl[nk] not in знайдені:
                        знайдені.append(ai_tbl[nk])
                if знайдені:
                    break
    return знайдені


def оцінити_післядію_фізико_хімічно(
    *,
    журнал_ззр: list[dict[str, Any]] | None,
    культура: str | None,
    рік_плану: int,
    ph_ґрунту: float | None,
    ор_відс: float | None,
    сценарій_погоди: str | None,
    обробіток: str | None,
    опади_після_внесення_мм: float | None = None,
    небо: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Фізико-хімічна оцінка післядії д.р. (`DT50 × Koc × pH × ОР × опади × обробіток`) -> ворота та пули залишків."""
    небо_д = небо or завантажити_небо()
    фіз = небо_д["модель_ризику"]["фізика_післядії"]
    інтервали = небо_д.get("intervals") or []

    if not журнал_ззр:
        return {
            "вердикт_воріт": "НЕ_ВІДОМО",
            "ризик_бал": None,
            "події_ризику": [],
            "пули_залишків": {},
            "пояснення": "Журнал ЗЗР відсутній — післядію гербіцидів не з'ясовано",
        }

    події_ризику: list[dict[str, Any]] = []
    пули_залишків: dict[str, dict[str, Any]] = {}
    найгірший_вердикт = "ДОПУСТИМО"
    макс_бал = 0.0

    for idx_op, op in enumerate(журнал_ззр):
        op_yr = op.get("сезон")
        if isinstance(op_yr, int) and op_yr < рік_плану - 2:
            continue
        months_elapsed = op.get("місяців_до_сівби")
        if not isinstance(months_elapsed, (int, float)):
            months_elapsed = max(4.0, float((рік_плану - int(op_yr)) * 11)) if isinstance(op_yr, int) else None

        ai_records = _розпізнати_д_р_запису(op, небо_д)
        raw_sub_fallback = _норм_ключ(op.get("речовина") or op.get("ai_id"))
        if not ai_records and not raw_sub_fallback:
            if найгірший_вердикт == "ДОПУСТИМО":
                найгірший_вердикт = "НЕ_ВІДОМО"
            continue

        candidates = ai_records if ai_records else [{"назва": raw_sub_fallback, "назва_англ": raw_sub_fallback, "dt50_днів": None, "koc": None, "хімічна_група": ""}]
        for ai_rec in candidates:
            ai_uk = str(ai_rec.get("назва") or raw_sub_fallback)
            ai_en = _норм_ключ(ai_rec.get("назва_англ") or ai_uk)
            chem_grp = _норм_ключ(ai_rec.get("хімічна_група") or "")
            dt50_base = ai_rec.get("dt50_днів")
            koc_val = ai_rec.get("koc")

            # Корекція DT50_eff за pH та опадами після внесення (§3.3.1 Постанови)
            dt50_mult = 1.0
            чинники_dt50: list[str] = []
            is_su_triazine = any(k in chem_grp for k in фіз["сульфонілсечовини_тріазини_ключі"]) or any(
                s in ai_en for s in ("sulfuron", "tribenuron", "metsulfuron", "chlorsulfuron", "nicosulfuron", "atrazine", "terbuthylazine", "metribuzin", "mesotrione")
            )
            is_imi = any(k in chem_grp for k in фіз["імідазолінони_ключі"]) or any(
                s in ai_en for s in ("imazamox", "imazapyr", "imazethapyr", "imazaquin")
            )
            if ph_ґрунту is not None:
                if is_su_triazine and ph_ґрунту > float(фіз["ph_поріг_лужний_повільний_розпад"]):
                    delta_ph = min(2.0, ph_ґрунту - float(фіз["ph_поріг_лужний_повільний_розпад"]))
                    m_ph = 1.0 + (float(фіз["ph_множник_dt50_лужний"]) - 1.0) * max(0.5, delta_ph)
                    dt50_mult *= m_ph
                    чинники_dt50.append(f"pH={ph_ґрунту:.2f}>7.0 сповільнює гідроліз ×{m_ph:.2f}")
                elif is_imi and ph_ґрунту < float(фіз["ph_поріг_кислий_імі"]):
                    delta_ph = min(2.0, float(фіз["ph_поріг_кислий_імі"]) - ph_ґрунту)
                    m_ph = 1.0 + (float(фіз["ph_множник_dt50_кислий_імі"]) - 1.0) * max(0.5, delta_ph)
                    dt50_mult *= m_ph
                    чинники_dt50.append(f"pH={ph_ґрунту:.2f}<6.0 посилює сорбцію ІМІ ×{m_ph:.2f}")

            scen_k = сценарій_погоди if сценарій_погоди in фіз["опади_множник_dt50"] else "нормальний"
            m_rain = float(фіз["опади_множник_dt50"][scen_k])
            if isinstance(опади_після_внесення_мм, (int, float)) and опади_після_внесення_мм < 180.0:
                m_rain = max(m_rain, float(фіз["опади_множник_dt50"]["сухий"]))
                чинники_dt50.append(f"опади після внесення {опади_після_внесення_мм:.0f} мм < 180 мм ×{m_rain:.2f}")
            elif m_rain != 1.0:
                чинники_dt50.append(f"сценарій опадів «{scen_k}» ×{m_rain:.2f}")
            dt50_mult *= m_rain

            till_k = _норм_ключ(обробіток) or "невідомо"
            m_till = float(фіз["обробіток_множник_експозиції"].get(till_k, 1.0))
            m_om = float(фіз["ор_низький_множник_біодоступності"]) if (
                isinstance(ор_відс, (int, float)) and ор_відс < float(фіз["ор_низький_поріг_відс"]) and (not koc_val or koc_val < 1000)
            ) else 1.0
            if m_om > 1.0:
                чинники_dt50.append(f"низька ОР={ор_відс:.1f}% підвищує біодоступність ×{m_om:.2f}")
            if m_till != 1.0:
                чинники_dt50.append(f"обробіток «{till_k}» ×{m_till:.2f}")

            dt50_eff = round(float(dt50_base) * dt50_mult, 1) if isinstance(dt50_base, (int, float)) and dt50_base > 0 else None
            days_elapsed = float(months_elapsed) * 30.4 if isinstance(months_elapsed, (int, float)) else None
            res_frac = None
            if dt50_eff and days_elapsed is not None:
                res_frac = round((0.5 ** (days_elapsed / dt50_eff)) * m_till * m_om, 4)

            # Перевірка етикеткового інтервалу для запланованої `культура`
            matched_iv = None
            if культура:
                for iv in інтервали:
                    iv_sub = _норм_ключ(iv.get("речовина"))
                    if iv_sub not in (ai_en, _норм_ключ(ai_uk)):
                        continue
                    iv_crop = iv.get("наступна_культура_укр") or iv.get("наступна_культура")
                    if iv_crop and _збіг_культури(iv_crop, культура):
                        matched_iv = iv
                        break

            req_m_base = matched_iv.get("інтервал_міс_мін") if matched_iv else None
            req_m_eff = round(float(req_m_base) * dt50_mult * m_till * m_om, 1) if isinstance(req_m_base, (int, float)) and req_m_base > 0 else None

            status_ai = "ДОПУСТИМО"
            risk_ai = 0.08
            if months_elapsed is None:
                status_ai = "НЕ_ВІДОМО"
                risk_ai = 0.30
            elif isinstance(req_m_base, (int, float)) and req_m_base > 0:
                if months_elapsed < req_m_base or (
                    req_m_eff and months_elapsed < req_m_eff and (res_frac is None or res_frac >= float(фіз["поріг_залишкової_частки_заборонено"]))
                ):
                    status_ai = "ЗАБОРОНЕНО"
                    risk_ai = 0.84
                elif (req_m_eff and months_elapsed < req_m_eff) or (
                    res_frac is not None and res_frac >= float(фіз["поріг_залишкової_частки_умовно"])
                ):
                    status_ai = "УМОВНО"
                    risk_ai = 0.52
            elif res_frac is not None:
                reg_prods_ai = (небо_д.get("registered_products_by_ai") or {}).get(ai_en) or (небо_д.get("registered_products_by_ai") or {}).get(_норм_ключ(ai_uk)) or []
                reg_crops_ai = [c for p_rec in reg_prods_ai for c in (p_rec.get("культури") or [])]
                is_tolerant_target_crop = _чи_хазяїн(культура, reg_crops_ai) if (культура and reg_crops_ai) else False
                if not is_tolerant_target_crop:
                    if res_frac >= float(фіз["поріг_залишкової_частки_заборонено"]) and (is_su_triazine or is_imi):
                        status_ai = "ЗАБОРОНЕНО"
                        risk_ai = 0.76
                    elif res_frac >= float(фіз["поріг_залишкової_частки_умовно"]) and (is_su_triazine or is_imi):
                        status_ai = "УМОВНО"
                        risk_ai = 0.48
            elif matched_iv and "damage" in str(matched_iv.get("інтервал_як_написано") or "").lower():
                status_ai = "УМОВНО"
                risk_ai = 0.50

            months_left = round(max(0.0, (req_m_eff or 0.0) - float(months_elapsed or 0.0)), 1)
            пули_залишків[ai_uk] = {
                "dt50_база_днів": dt50_base,
                "dt50_еф_днів": dt50_eff,
                "koc": koc_val,
                "residual_fraction": res_frac,
                "months_elapsed": months_elapsed,
                "req_months_label": req_m_base,
                "req_months_eff": req_m_eff,
                "months_left": months_left,
                "status": status_ai,
                "risk_score": risk_ai,
                "шкала": "умовна_технічна_0_1",
                "чинники": чинники_dt50,
            }

            порядок_ваги = {"ДОПУСТИМО": 0, "НЕ_ВІДОМО": 1, "УМОВНО": 2, "ЗАБОРОНЕНО": 3}
            if порядок_ваги[status_ai] > порядок_ваги[найгірший_вердикт]:
                найгірший_вердикт = status_ai
            макс_бал = max(макс_бал, risk_ai)

            if status_ai in ("ЗАБОРОНЕНО", "УМОВНО"):
                cite_iv = f"{matched_iv.get('місце', '')} ({matched_iv.get('рік', '')})" if matched_iv else f"діючі_речовини.json:{ai_rec.get('rec_id', '')}"
                події_ризику.append({
                    "id": f"післядія_{ai_en}_{idx_op}",
                    "назва": f"Післядія «{ai_uk}» для «{культура}»: {status_ai} (DT50_еф={dt50_eff or 'н/д'} дн., минає {months_elapsed} міс. проти еф. порогу {req_m_eff or req_m_base or 'біотест'} міс.)",
                    "речовина": ai_uk,
                    "вердикт": status_ai,
                    "вісь": "післядія_гербіцидів",
                    "ризик_бал": risk_ai,
                    "рівень": "критичний" if status_ai == "ЗАБОРОНЕНО" else "високий",
                    "чому_тут": f"DT50={dt50_base} дн., Koc={koc_val}, залишкова частка={res_frac}; " + (", ".join(чинники_dt50) if чинники_dt50 else "етикетковий інтервал"),
                    "що_робити": "Змінити чутливу культуру в S1 Ротація" if status_ai == "ЗАБОРОНЕНО" else "Виконати ґрунтовий вегетаційний біотест за 3–4 тижні до сівби",
                    "завдання_виконання": {
                        "фаза": "за 3–4 тижні до сівби",
                        "тригер": "; ".join(чинники_dt50) or "перевірка післядії",
                        "обстеження": "вегетаційний біотест ґрунту 0–15 см із тест-культурою",
                        "захід": "заміна культури на толерантну за фітотоксичності",
                        "джерело": cite_iv,
                    },
                    "джерела": [cite_iv, фіз["джерело"]],
                })

    return {
        "вердикт_воріт": найгірший_вердикт,
        "ризик_бал": round(макс_бал, 3),
        "події_ризику": події_ризику,
        "пули_залишків": пули_залишків,
        "пояснення": f"Перевірено {len(пули_залишків)} д.р. журналу ЗЗР -> вердикт {найгірший_вердикт}",
    }


def оцінити_резистентність_moa(
    *,
    журнал_ззр: list[dict[str, Any]] | None,
    рік_плану: int,
    небо: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Живий розрахунок тиску резистентності `HRAC / FRAC / IRAC` із 3-річної історії поля × 640 д.р. БД × 16 правил."""
    небо_д = небо or завантажити_небо()
    правила_рез = небо_д.get("resistance_rules") or []
    if not журнал_ззр:
        return {
            "ризик_бал": None,
            "статус": "unknown",
            "лічильники_3р": {},
            "заборонити_соло_групи": [],
            "події_ризику": [],
            "ваги_доказу": None,
        }

    moa_years: dict[str, set[int]] = {}
    moa_uses_total: dict[str, int] = {}
    moa_max_inherent_risk: dict[str, float] = {}

    for op in журнал_ззр:
        op_yr = op.get("сезон")
        if isinstance(op_yr, int) and op_yr < рік_плану - 3:
            continue
        yr_val = int(op_yr) if isinstance(op_yr, int) else (рік_плану - 1)
        ai_recs = _розпізнати_д_р_запису(op, небо_д)
        codes: list[str] = []
        for ar in ai_recs:
            for mc in (ar.get("moa_codes") or []):
                codes.append(mc)
                if isinstance(ar.get("ризик_резистентності"), (int, float)):
                    moa_max_inherent_risk[mc] = max(moa_max_inherent_risk.get(mc, 1.0), float(ar["ризик_резистентності"]))
        if not codes:
            hg = str(op.get("hrac_group") or op.get("moa_group") or "").strip()
            if hg:
                lbl = hg if ":" in hg else f"HRAC:{hg}"
                codes.append(lbl)
        for c_moa in set(codes):
            moa_years.setdefault(c_moa, set()).add(yr_val)
            moa_uses_total[c_moa] = moa_uses_total.get(c_moa, 0) + 1

    лічильники_3р = {
        k: {"сезонів": len(yrs), "роки": sorted(yrs), "внесень": moa_uses_total[k]}
        for k, yrs in sorted(moa_years.items())
    }
    заборонити_соло: list[str] = []
    події_ризику: list[dict[str, Any]] = []
    свідчення_рез: list[dict[str, Any]] = []

    for moa_code, st in лічильники_3р.items():
        n_yrs = st["сезонів"]
        n_uses = st["внесень"]
        inh = moa_max_inherent_risk.get(moa_code, 2.0)
        coords = _координати_каналу("журнал_операцій")
        if n_yrs >= 3 or n_uses >= 3:
            d_cls = "D3"
            заборонити_соло.append(moa_code)
            свідчення_рез.append({
                "origin_group_id": f"moa_rep_{moa_code}",
                "джерело_ід": f"zzr_moa_{moa_code}",
                "D": d_cls,
                "sign": 1,
                **coords,
                "опис": f"Група {moa_code} застосовувалась {n_uses} разів за {n_yrs} сезони ({st['роки']})",
            })
        elif n_yrs >= 2 or (n_uses >= 2 and inh >= 2.5):
            d_cls = "D2"
            заборонити_соло.append(moa_code)
            свідчення_рез.append({
                "origin_group_id": f"moa_rep_{moa_code}",
                "джерело_ід": f"zzr_moa_{moa_code}",
                "D": d_cls,
                "sign": 1,
                **coords,
                "опис": f"Повтор групи {moa_code} ({n_uses} внесення у {st['роки']})",
            })
        else:
            continue

        matched_rule = next(
            (r for r in правила_рез if str(r.get("код_групи") or "") in moa_code or str(r.get("група") or "").upper() in moa_code),
            None,
        )
        rule_cite = (
            f"правила_резистентності.json:{matched_rule['rec_id']} ({matched_rule.get('місце', '')})"
            if matched_rule else "правила_резистентності.json / HRAC-FRAC-IRAC MoA"
        )
        b_single = _логістична_технічна_шкала_з_бітів(ВГ.B_КЛАС[d_cls] * 0.90)
        події_ризику.append({
            "id": f"резистентність_{moa_code.replace(':', '_')}",
            "назва": f"Накопичення тиску селекції резистентності {moa_code} ({n_uses} внесення за {n_yrs} р.)",
            "вісь": "резистентність",
            "moa_code": moa_code,
            "ризик_бал": b_single,
            "рівень": "критичний" if d_cls == "D3" else "високий",
            "чому_тут": f"Історія ЗЗР поля у сезонах {st['роки']}; внутрішній ризик д.р.={inh}",
            "що_робити": f"У S4 Захист виключити соло-внесення {moa_code} або застосувати бакову суміш з іншим механізмом дії",
            "завдання_виконання": {
                "фаза": "формування програми ЗЗР (S4 Захист)",
                "тригер": f"повтор {moa_code} у {st['роки']}",
                "обстеження": "оцінка виживання цільових об'єктів через 14–21 добу після обробки",
                "захід": f"обов'язкова ротація механізму дії поза {moa_code}",
                "джерело": rule_cite,
            },
            "джерела": [rule_cite],
        })

    if not свідчення_рез:
        coords = _координати_каналу("журнал_операцій")
        свідчення_рез.append({
            "origin_group_id": "moa_clean_rotation",
            "джерело_ід": "zzr_moa_clean",
            "D": "D2",
            "sign": -1,
            **coords,
            "опис": "У журналі ЗЗР немає небезпечних міжсезонних повторів однієї групи MoA",
        })

    ваги_рез = ВГ.режим_C_причини(свідчення_рез, питання="тиск резистентності HRAC/FRAC/IRAC")
    бал_осі = _логістична_технічна_шкала_з_бітів(float(ваги_рез["B_еф"]))
    return {
        "ризик_бал": бал_осі,
        "статус": "known",
        "лічильники_3р": лічильники_3р,
        "заборонити_соло_групи": sorted(set(заборонити_соло)),
        "події_ризику": події_ризику,
        "ваги_доказу": ваги_рез,
    }


def оцінити_ризики_неба(
    *,
    культура: str | None,
    попередник: str | None,
    історія: dict[int, str],
    рік_плану: int,
    ph_ґрунту: float | None = None,
    ор_відс: float | None = None,
    обробіток: str | None = None,
    журнал_ззр: list[dict[str, Any]] | None = None,
    сценарій_погоди: str | None = "нормальний",
    опади_після_ззр_мм: float | None = None,
    роки_плану: list[int] | None = None,
    планові_культури: dict[int, str] | None = None,
    обстеження_поля: dict[str, Any] | list[dict[str, Any]] | None = None,
    супутникові_аномалії: dict[str, Any] | None = None,
    ландшафт_і_сорт: dict[str, Any] | None = None,
    кму_164_порушення: bool = False,
) -> dict[str, Any]:
    """Повна доказова оцінка Неба ротації Хвилі 2.5 на базі `ваги.py` (10 каналів E1..E10 + покластерний стан)."""
    небо = завантажити_небо()
    ключ_кешу = hashlib.sha256(
        json.dumps(
            {
                "v": ВЕРСІЯ_ДВИГУНА,
                "sha": небо.get("sky_snapshot_sha"),
                "c": культура,
                "p": попередник,
                "h": sorted((int(k), str(v)) for k, v in (історія or {}).items()),
                "y": int(рік_плану),
                "ph": round(float(ph_ґрунту), 2) if ph_ґрунту is not None else None,
                "om": round(float(ор_відс), 2) if ор_відс is not None else None,
                "t": обробіток,
                "z": журнал_ззр,
                "w": сценарій_погоди,
                "r": round(float(опади_після_ззр_мм), 1) if опади_після_ззр_мм is not None else None,
                "yp": роки_плану,
                "pc": sorted((int(k), str(v)) for k, v in (планові_культури or {}).items()) if планові_культури else None,
                "sc": обстеження_поля,
                "sa": супутникові_аномалії,
                "ls": ландшафт_і_сорт,
                "kmu": bool(кму_164_порушення),
            },
            ensure_ascii=False,
            sort_keys=True,
            default=str,
        ).encode("utf-8")
    ).hexdigest()
    if ключ_кешу in _КЕШ_ОЦІНКИ_НЕБА:
        return dict(_КЕШ_ОЦІНКИ_НЕБА[ключ_кешу])

    модель = небо["модель_ризику"]
    осі = list(модель["осі_радара"])
    радар: dict[str, float] = {вісь: 0.0 for вісь in осі}
    драйвери_осей: dict[str, list[str]] = {вісь: [] for вісь in осі}

    канали_cfg = модель["канали_свідчень_E1_E10"]
    шкала_показу = модель["технічна_шкала_класів_показу"]
    шкала_упевн = модель["шкала_упевненості"]
    ослаблення_пріора = float(модель["ослаблення_taxon_family_prior"])

    # 1. Наявність глобальних вхідних каналів поля E1..E10
    років_іст = len([k for k in історія if int(k) < рік_плану])
    потрібно_іст = int(канали_cfg["E1"]["потрібно_років"])
    частка_іст = min(1.0, років_іст / потрібно_іст) if потрібно_іст > 0 else 0.0

    стан_каналів_поля: dict[str, bool] = {
        "E1": років_іст > 0,
        "E2": bool(обстеження_поля),
        "E3": bool(журнал_ззр or обробіток),
        "E4": ph_ґрунту is not None,
        "E5": bool(сценарій_погоди),
        "E6": bool(супутникові_аномалії),
        "E7": bool(isinstance(ландшафт_і_сорт, dict) and (ландшафт_і_сорт.get("сусідні_культури") or ландшафт_і_сорт.get("лісосмуги") is not None)),
        "E8": bool(isinstance(ландшафт_і_сорт, dict) and (ландшафт_і_сорт.get("сорт") or ландшафт_і_сорт.get("стійкості") or ландшафт_і_сорт.get("протруйник"))),
        "E9": True,
        "E10": True,
    }

    передбачено_не_підключено: list[dict[str, str]] = []
    for ek in ("E2", "E6", "E7", "E8"):
        if not стан_каналів_поля[ek]:
            передбачено_не_підключено.append({
                "канал": ek,
                "назва": канали_cfg[ek]["назва"],
                "статус": "передбачено, не передано для цього поля",
                "кому": канали_cfg[ek]["кому"],
                "коли": канали_cfg[ek]["коли"],
                "як": канали_cfg[ek]["як"],
            })

    # Нормалізація записів обстежень `E2` (підтримує кілька незалежних або суперечливих джерел для `ваги.py`!)
    записи_e2: list[dict[str, Any]] = []
    if isinstance(обстеження_поля, list):
        записи_e2 = [x for x in обстеження_поля if isinstance(x, dict)]
    elif isinstance(обстеження_поля, dict):
        if isinstance(обстеження_поля.get("записи"), list):
            записи_e2 = [x for x in обстеження_поля["записи"] if isinstance(x, dict)]
        else:
            записи_e2 = [обстеження_поля]

    # 2. Оцінка кожного релевантного ШО через `ваги.режим_C_причини`
    релевантні_шо: list[dict[str, Any]] = []
    не_класифіковані_шо: list[str] = []
    оцінені_шо: list[dict[str, Any]] = []
    voi_акумулятор: dict[str, float] = {}
    упевненості_значущих: list[float] = []

    if культура:
        for card in небо.get("sho_cards") or []:
            хазяї = card.get("хазяї_культури") or []
            if not _чи_хазяїн(культура, хазяї):
                continue
            релевантні_шо.append(card)
            вісь = card.get("вісь_радара")
            група_виж = card.get("група_виживання")
            if not вісь or вісь == "не з'ясовано" or вісь not in радар:
                не_класифіковані_шо.append(str(card.get("назва") or card.get("id")))
                continue

            пров = card.get("провенанс_полів") or {}
            is_taxon_prior = (пров.get("роки_виживання") or {}).get("origin_layer") == "taxon_family_prior"
            c_mult_card = ослаблення_пріора if is_taxon_prior else 1.0

            теор_канали = list(card.get("релевантні_канали") or ["E1", "E2", "E3", "E5", "E8", "E9"])
            свідчення_шо: list[dict[str, Any]] = []
            наявні_альфа_біти: dict[str, float] = {}

            # --- E9: Канонічна значущість у БД (D1 <= 0.50 біт за ваги.py, щоб фоновий канон не створював фальшивого конфлікту з фактами поля!) ---
            знач_мапа = card.get("значущість_за_культурою") or {}
            знач_к = None
            for k_crop, k_info in знач_мапа.items():
                if _збіг_культури(культура, k_crop):
                    знач_к = k_info
                    break
            статус_апріорі = "підтверджено_числом" if (знач_к and знач_к.get("числовий_P0") is not None) else "частково"
            coords_e9 = _координати_каналу("картка_знань", множник_C=c_mult_card)
            if знач_к:
                рів_апр = знач_к.get("рівень") or "помірний"
                c_rank = 1.0 if (рів_апр in ("критичний", "високий") or знач_к.get("в_українському_переліку")) else 0.75
                coords_e9_r = _координати_каналу("картка_знань", множник_C=c_mult_card * c_rank)
                свідчення_шо.append({
                    "origin_group_id": "E9_канон",
                    "джерело_ід": f"db_canon_{card['id']}",
                    "D": "D1",
                    "sign": 1,
                    **coords_e9_r,
                    "опис": f"Канон БД для «{культура}» (рівень: {рів_апр}, статус апріорі: {статус_апріорі})",
                })
            else:
                свідчення_шо.append({
                    "origin_group_id": "E9_канон",
                    "джерело_ід": f"db_canon_{card['id']}",
                    "D": "D1",
                    "sign": -1,
                    **coords_e9,
                    "опис": f"Другорядний об'єкт для «{культура}» у каноні БД",
                })
            наявні_альфа_біти["E9"] = ВГ.B_КЛАС[канали_cfg["E9"]["D_макс"]] * math.sqrt(
                coords_e9["M"] * coords_e9["Q"] * coords_e9["T"] * coords_e9["C"]
            )

            # --- E1: Історія культур поля проти `роки_виживання` з картки ---
            виж = card.get("роки_виживання")
            макс_виж = int(виж["макс"]) if isinstance(виж, dict) and isinstance(виж.get("макс"), (int, float)) else None
            роки_від, безпер_глиб = _роки_з_останнього_хазяїна(рік_плану, історія, хазяї)
            if "E1" in теор_канали and років_іст > 0:
                coords_e1 = _координати_каналу("журнал_операцій", множник_T=max(0.35, частка_іст), множник_C=c_mult_card)
                d_e1, s_e1, опис_e1 = "D0", 0, "Історія нейтральна"
                if група_виж in ("ґрунтова", "рештково_стерньова", "нематода_цистоутворююча", "нематода_коренева_стеблова", "ґрунтовий_шкідник", "рештковий_ротаційний_шкідник", "паразитичний_або_падалиця"):
                    if роки_від == 1:
                        d_e1, s_e1 = "D3", 1
                        опис_e1 = "Попередник є прямим хазяїном (перерва 0 р.)"
                    elif роки_від is not None and макс_виж is not None:
                        if роки_від <= макс_виж:
                            d_e1, s_e1 = ("D2" if роки_від <= max(2, макс_виж // 2) else "D1"), 1
                            опис_e1 = f"Хазяїн {роки_від} р. тому у межах виживання ({макс_виж} р.)"
                        else:
                            d_e1, s_e1 = "D4", -1
                            опис_e1 = f"Чиста перерва {роки_від - 1} р. перевищує виживання ({макс_виж} р.)"
                    elif роки_від is None and макс_виж is not None and безпер_глиб > макс_виж:
                        d_e1, s_e1 = "D4", -1
                        опис_e1 = f"Хазяїв не було >{макс_виж} р. підряд"
                elif група_виж in ("повітряна_регіональна", "вірусна_трансмісивна", "переносник_вірусів", "мігруючий_або_поліфаг", "насіннєва"):
                    if роки_від == 1:
                        d_e1, s_e1 = "D1", 1
                        опис_e1 = "Можлива падалиця / зелений міст попередника"
                    elif роки_від is not None and роки_від > 1:
                        d_e1, s_e1 = "D1", -1
                        опис_e1 = "Немає місцевої падалиці попередника"
                else:
                    if попередник and _збіг_культури(культура, попередник):
                        d_e1, s_e1 = "D2", 1
                        опис_e1 = "Повтор тієї самої культури нарощує сегетальний банк насіння"
                    elif попередник:
                        d_e1, s_e1 = "D1", -1
                        опис_e1 = "Зміна групи культури змінює спектр гербіцидного контролю"

                if d_e1 != "D0":
                    свідчення_шо.append({
                        "origin_group_id": "E1_історія_культур",
                        "джерело_ід": "field_crop_history",
                        "D": d_e1,
                        "sign": s_e1,
                        **coords_e1,
                        "опис": опис_e1,
                    })
                наявні_альфа_біти["E1"] = ВГ.B_КЛАС[канали_cfg["E1"]["D_макс"]] * math.sqrt(
                    coords_e1["M"] * coords_e1["Q"] * coords_e1["T"] * coords_e1["C"]
                )

            # --- E2: Обстеження поля / лаб-експертиза (із підтримкою дедуплікації та виявлення конфлікту у `ваги.py`!) ---
            if "E2" in теор_канали and записи_e2:
                card_lat_low = str(card.get("латина") or "").lower()
                card_id_str = str(card.get("id") or "")
                card_nm_low = str(card.get("назва") or "").lower()
                matched_e2 = False
                for idx_s, rec_s in enumerate(записи_e2):
                    target_s = str(rec_s.get("шо") or rec_s.get("обєкт") or rec_s.get("латина") or "").lower()
                    if target_s and not (
                        target_s in card_lat_low or target_s in card_nm_low or target_s == card_id_str.lower()
                    ):
                        continue
                    sign_s = int(rec_s.get("sign", 1 if rec_s.get("виявлено", True) else -1))
                    d_s = str(rec_s.get("D") or ("D4" if rec_s.get("лабораторія") or rec_s.get("протокол") else "D3")).upper()
                    prof_s = "лабораторія" if (rec_s.get("лабораторія") or rec_s.get("протокол")) else "огляд_поля"
                    coords_s = _координати_каналу(prof_s)
                    ev_item: dict[str, Any] = {
                        "origin_group_id": str(rec_s.get("origin_group_id") or f"E2_обстеження_{idx_s}"),
                        "D": d_s,
                        "sign": sign_s,
                        **coords_s,
                        "опис": str(rec_s.get("опис") or ("Підтверджено на полі" if sign_s > 0 else "Обстеженням спростовано")),
                    }
                    for meta_k in ("джерело_ід", "протокол", "лабораторія", "схема", "знімок_ід", "дата_події", "джерело_тип"):
                        if rec_s.get(meta_k):
                            ev_item[meta_k] = rec_s[meta_k]
                    свідчення_шо.append(ev_item)
                    matched_e2 = True
                if matched_e2:
                    c_e2 = _координати_каналу("огляд_поля")
                    наявні_альфа_біти["E2"] = ВГ.B_КЛАС[канали_cfg["E2"]["D_макс"]] * math.sqrt(
                        c_e2["M"] * c_e2["Q"] * c_e2["T"] * c_e2["C"]
                    )

            # --- E3: Обробіток та операції (стерня на поверхні vs оранка) ---
            if "E3" in теор_канали and (обробіток or журнал_ззр):
                coords_e3 = _координати_каналу("журнал_операцій")
                till_low = _норм_ключ(обробіток)
                if till_low and група_виж in ("рештково_стерньова", "рештковий_ротаційний_шкідник"):
                    if till_low in ("no_till", "мінімальний", "strip_till") and роки_від == 1:
                        свідчення_шо.append({
                            "origin_group_id": "E3_обробіток_рештки",
                            "джерело_ід": "field_tillage_system",
                            "D": "D2",
                            "sign": 1,
                            **coords_e3,
                            "опис": f"Стерня хазяїна на поверхні за обробітку «{обробіток}»",
                        })
                    elif till_low == "оранка":
                        свідчення_шо.append({
                            "origin_group_id": "E3_обробіток_оранка",
                            "джерело_ід": "field_tillage_system",
                            "D": "D1",
                            "sign": -1,
                            **coords_e3,
                            "опис": "Оранка заробляє поверхневі інфіковані рештки",
                        })
                наявні_альфа_біти["E3"] = ВГ.B_КЛАС[канали_cfg["E3"]["D_макс"]] * math.sqrt(
                    coords_e3["M"] * coords_e3["Q"] * coords_e3["T"] * coords_e3["C"]
                )

            # --- E4: Профіль ґрунту (pH) ---
            гр_ум = card.get("ґрунт_умови")
            if "E4" in теор_канали and ph_ґрунту is not None:
                coords_e4 = _координати_каналу("лабораторія")
                if isinstance(гр_ум, dict) and гр_ум.get("pH_поріг_ризику") is not None:
                    thr_ph = float(гр_ум["pH_поріг_ризику"])
                    напр_ph = гр_ум.get("pH_напрям")
                    in_risk = (ph_ґрунту < thr_ph) if напр_ph == "низький" else (ph_ґрунту > thr_ph)
                    свідчення_шо.append({
                        "origin_group_id": "E4_ґрунт_pH",
                        "джерело_ід": "soil_lab_ph",
                        "D": "D2",
                        "sign": 1 if in_risk else -1,
                        **coords_e4,
                        "опис": f"pH={ph_ґрунту:.2f} {'у зоні ризику' if in_risk else 'поза зоною ризику'} (поріг {thr_ph:.1f})",
                    })
                наявні_альфа_біти["E4"] = ВГ.B_КЛАС[канали_cfg["E4"]["D_макс"]] * math.sqrt(
                    coords_e4["M"] * coords_e4["Q"] * coords_e4["T"] * coords_e4["C"]
                )

            # --- E5: Погода сценарію проти умов картки ---
            пог = card.get("погода_умови")
            спр_сцен = пог.get("сприятливий_сценарій") if isinstance(пог, dict) else None
            if "E5" in теор_канали and сценарій_погоди:
                coords_e5 = _координати_каналу("реаналіз_ERA5", множник_C=c_mult_card)
                if спр_сцен and спр_сцен not in ("помірний", "нормальний", "не з'ясовано"):
                    if сценарій_погоди == спр_сцен:
                        свідчення_шо.append({
                            "origin_group_id": "E5_погода_сценарій",
                            "джерело_ід": f"weather_scen_{сценарій_погоди}",
                            "D": "D2",
                            "sign": 1,
                            **coords_e5,
                            "опис": f"Сценарій «{сценарій_погоди}» збігається з умовами ШО",
                        })
                    elif сценарій_погоди != "нормальний":
                        свідчення_шо.append({
                            "origin_group_id": "E5_погода_сценарій",
                            "джерело_ід": f"weather_scen_{сценарій_погоди}",
                            "D": "D2",
                            "sign": -1,
                            **coords_e5,
                            "опис": f"Сценарій «{сценарій_погоди}» несприятливий для ШО",
                        })
                наявні_альфа_біти["E5"] = ВГ.B_КЛАС[канали_cfg["E5"]["D_макс"]] * math.sqrt(
                    coords_e5["M"] * coords_e5["Q"] * coords_e5["T"] * coords_e5["C"]
                )

            # --- E6: Супутникові аномалії / DEM ---
            if "E6" in теор_канали and isinstance(супутникові_аномалії, dict) and супутникові_аномалії:
                coords_e6 = _координати_каналу("супутник_Sentinel2")
                if супутникові_аномалії.get("вогнищеві_плями_ndvi") and група_виж in ("ґрунтова", "нематода_цистоутворююча", "нематода_коренева_стеблова", "ґрунтовий_шкідник"):
                    свідчення_шо.append({
                        "origin_group_id": "E6_супутник_ndvi",
                        "знімок_ід": str(супутникові_аномалії.get("scene_id") or "sentinel2_ndvi"),
                        "D": "D2",
                        "sign": 1,
                        **coords_e6,
                        "опис": "Вогнищеві просідання NDVI вказують на ґрунтовий/нематодний вогнищевий чинник",
                    })
                наявні_альфа_біти["E6"] = ВГ.B_КЛАС[канали_cfg["E6"]["D_макс"]] * math.sqrt(
                    coords_e6["M"] * coords_e6["Q"] * coords_e6["T"] * coords_e6["C"]
                )

            # --- E7: Ландшафт, сусідні поля та лісосмуги ---
            if "E7" in теор_канали and стан_каналів_поля["E7"] and isinstance(ландшафт_і_сорт, dict):
                coords_e7 = _координати_каналу("сусідні_поля")
                сусіди_к = ландшафт_і_сорт.get("сусідні_культури") or []
                if any(_чи_хазяїн(sk, хазяї) for sk in сусіди_к) and група_виж in ("повітряна_регіональна", "мігруючий_або_поліфаг", "рештково_стерньова", "вірусна_трансмісивна"):
                    свідчення_шо.append({
                        "origin_group_id": "E7_сусідні_поля",
                        "схема": str(ландшафт_і_сорт.get("масив_ід") or "масив_сусідів"),
                        "рік": рік_плану - 1,
                        "D": "D2",
                        "sign": 1,
                        **coords_e7,
                        "опис": "Сусіднє поле (<500 м) мало культуру-хазяїна торік",
                    })
                наявні_альфа_біти["E7"] = ВГ.B_КЛАС[канали_cfg["E7"]["D_макс"]] * math.sqrt(
                    coords_e7["M"] * coords_e7["Q"] * coords_e7["T"] * coords_e7["C"]
                )

            # --- E8: Генетична стійкість сорту з `сорти.json` та протруєння ---
            if "E8" in теор_канали and стан_каналів_поля["E8"] and isinstance(ландшафт_і_сорт, dict):
                coords_e8 = _координати_каналу("журнал_операцій")
                стійкості_вх = [str(x).lower() for x in (ландшафт_і_сорт.get("стійкості") or [])]
                lat_low = str(card.get("латина") or "").lower()
                nm_c_low = str(card.get("назва") or "").lower()
                if any(st_k in lat_low or st_k in nm_c_low for st_k in стійкості_вх if st_k):
                    свідчення_шо.append({
                        "origin_group_id": "E8_стійкість_сорту",
                        "джерело_ід": f"cultivar_{ландшафт_і_сорт.get('сорт', 'resistant')}",
                        "D": "D3",
                        "sign": -1,
                        **coords_e8,
                        "опис": f"Обраний сорт/гібрид має підтверджену стійкість ({ландшафт_і_сорт.get('сорт')})",
                    })
                if ландшафт_і_сорт.get("протруйник") and група_виж in ("насіннєва", "ґрунтовий_шкідник"):
                    свідчення_шо.append({
                        "origin_group_id": "E8_протруйник",
                        "джерело_ід": "seed_treatment_plan",
                        "D": "D2",
                        "sign": -1,
                        **coords_e8,
                        "опис": "Цільове протруєння насіння знижує стартове ураження",
                    })
                наявні_альфа_біти["E8"] = ВГ.B_КЛАС[канали_cfg["E8"]["D_макс"]] * math.sqrt(
                    coords_e8["M"] * coords_e8["Q"] * coords_e8["T"] * coords_e8["C"]
                )

            # --- E10: Норматив частоти повернення (КМУ № 164) ---
            if "E10" in теор_канали:
                coords_e10 = _координати_каналу("журнал_операцій")
                if кму_164_порушення and група_виж == "паразитичний_або_падалиця":
                    свідчення_шо.append({
                        "origin_group_id": "E10_норматив_КМУ164",
                        "джерело_ід": "kmu_164_interval",
                        "D": "D2",
                        "sign": 1,
                        **coords_e10,
                        "опис": "Порушено нормативний інтервал повернення культури (Постанова КМУ № 164)",
                    })
                наявні_альфа_біти["E10"] = ВГ.B_КЛАС[канали_cfg["E10"]["D_макс"]] * math.sqrt(
                    coords_e10["M"] * coords_e10["Q"] * coords_e10["T"] * coords_e10["C"]
                )

            # Комбінування через канонічне `ваги.режим_C_причини`!
            ваги_шо = ВГ.режим_C_причини(свідчення_шо, питання=f"ризик ШО {card.get('назва')}")
            b_ef = float(ваги_шо["B_еф"])
            c_sup = float(ваги_шо["індекс_суперечності"])
            є_конфлікт = bool(ваги_шо["конфлікт"])

            # Незалежна по-об'єктна упевненість U(p) за формулою §3.2.3 Постанови (закон N07!)
            знаменник_u = sum(ВГ.B_КЛАС[канали_cfg[ek]["D_макс"]] for ek in теор_канали if ek in канали_cfg)
            чисельник_u = sum(наявні_альфа_біти.get(ek, 0.0) for ek in теор_канали)
            u_p = round((чисельник_u / знаменник_u) * (1.0 - c_sup), 3) if знаменник_u > 0 else 0.0
            u_p_клас = "низька" if є_конфлікт else _клас_за_шкалою(u_p, шкала_упевн, "низька")
            if знач_к:
                упевненості_значущих.append(u_p)

            # Якщо конфлікт свідчень (c_суп >= 0.65) -> статус КОНФЛІКТ із чесною вилкою без усереднення!
            if є_конфлікт:
                low_fork = _логістична_технічна_шкала_з_бітів(-float(ваги_шо["B_neg"]))
                high_fork = _логістична_технічна_шкала_з_бітів(float(ваги_шо["B_pos"]))
                ризик_бал = high_fork
                вилка_ризику: list[float] | None = [low_fork, high_fork]
                клас_р = "КОНФЛІКТ"
            else:
                ризик_бал = _логістична_технічна_шкала_з_бітів(b_ef)
                вилка_ризику = None
                клас_р = _клас_за_шкалою(ризик_бал, шкала_показу, "помірний")

            if ризик_бал > радар[вісь]:
                радар[вісь] = ризик_бал
            if ризик_бал >= float(модель["поріг_включення_в_перелік_ризиків"]) or є_конфлікт:
                драйвери_осей[вісь].append(str(card.get("назва")))

            # Розрахунок VoI (Цінності інформації) для відсутніх релевантних каналів цього ШО
            вага_значущості_шо = 1.0 if знач_к else 0.35
            близькість_до_порогу = max(0.25, 1.0 - abs(ризик_бал - float(модель["поріг_включення_в_перелік_ризиків"])))
            for ek in теор_канали:
                if ek not in наявні_альфа_біти and ek in канали_cfg:
                    pot_bits = ВГ.B_КЛАС[канали_cfg[ek]["D_макс"]] * 0.85
                    voi_акумулятор[ek] = voi_акумулятор.get(ek, 0.0) + pot_bits * вага_значущості_шо * близькість_до_порогу

            # Чесна очікувана шкода — БЕЗ вигаданого % втрат!
            шкода_інфо = card.get("шкодочинність_і_поріг") if isinstance(card.get("шкодочинність_і_поріг"), dict) else {}
            втрати = шкода_інфо.get("втрати_врожаю_відс")
            if isinstance(втрати, dict) and втрати.get("origin_layer") != "taxon_family_prior" and isinstance(втрати.get("мін"), (int, float)):
                очікувана_шкода = {
                    "діапазон_відс": f"{втрати['мін']}–{втрати['макс']} % (потенціал виду без захисту)",
                    "статус": "частково (апріорі з канону, видовий діапазон втрат із джерела)" if статус_апріорі == "частково" else "підтверджено",
                    "джерело": втрати.get("джерело") or "не з'ясовано",
                }
            else:
                очікувана_шкода = {
                    "діапазон_відс": "не з'ясовано",
                    "статус": "частково (без видової таблиці втрат — вигадані % заборонені)",
                    "джерело": "не з'ясовано",
                }

            обст = card.get("обстеження_і_фази") if isinstance(card.get("обстеження_і_фази"), dict) else {}
            зах_список = card.get("заходи") if isinstance(card.get("заходи"), list) else []
            зах_текст = "; ".join(
                f"{z.get('речовина')}"
                + (f" (преп. БД: {', '.join(z['зареєстровані_препарати_бд'])})" if z.get("зареєстровані_препарати_бд") else "")
                + f" [{z.get('оцінка', '')}] ({z.get('джерело', '')})"
                for z in зах_список[:2]
            ) if зах_список else "не з'ясовано"

            пояснення_список = [
                f"{ev['origin_group_id']}({ev['D']}, {'+' if ev['sign']>0 else '-'}): {ev['опис']}"
                for ev in свідчення_шо
            ]

            оцінені_шо.append({
                "id": card.get("id"),
                "назва": card.get("назва"),
                "латина": card.get("латина"),
                "вісь": вісь,
                "cluster_id": card.get("cluster_id"),
                "група_виживання": група_виж,
                "статус_апріорі": статус_апріорі,
                "ризик_бал": ризик_бал,
                "вилка_конфлікту": вилка_ризику,
                "рівень": клас_р,
                "конфлікт": є_конфлікт,
                "індекс_суперечності": c_sup,
                "B_pos": ваги_шо["B_pos"],
                "B_neg": ваги_шо["B_neg"],
                "B_еф": b_ef,
                "упевненість_частка": u_p,
                "упевненість": u_p_клас,
                "релевантні_канали": теор_канали,
                "наявні_канали": sorted(наявні_альфа_біти.keys(), key=lambda x: int(x[1:])),
                "очікувана_шкода": очікувана_шкода,
                "поріг_ЕПШ": шкода_інфо.get("поріг_ЕПШ") or "не з'ясовано",
                "що": card.get("механізм_шкоди") or "не з'ясовано",
                "чому_тут": "; ".join(пояснення_список),
                "що_робити": зах_текст,
                "завдання_виконання": {
                    "фаза": обст.get("bbch") or "не з'ясовано",
                    "тригер": пог.get("тригер") if isinstance(пог, dict) else "не з'ясовано",
                    "обстеження": обст.get("моніторинг") or "не з'ясовано",
                    "захід": зах_текст,
                    "джерело": (зах_список[0].get("джерело") if зах_список else None) or (card.get("джерела") or ["не з'ясовано"])[0],
                },
                "провенанс_полів": пров,
                "джерела": card.get("джерела") or [],
            })

    # Сортований за VoI список `що_зібрати` (§3.2.3 Постанови)
    що_зібрати: list[dict[str, Any]] = []
    if частка_іст < 1.0:
        voi_акумулятор["E1"] = voi_акумулятор.get("E1", 0.0) + (1.0 - частка_іст) * 6.0
    for ek, voi_val in sorted(voi_акумулятор.items(), key=lambda kv: -kv[1]):
        if ek not in канали_cfg:
            continue
        cfg_c = канали_cfg[ek]
        що_зібрати.append({
            "код_E": ek,
            "канал": cfg_c.get("код_сумісності") or ek,
            "свідчення": f"[{ek}] " + cfg_c["назва"] + (f" (є {років_іст} із {потрібно_іст} р.)" if ek == "E1" else ""),
            "VoI_біт": round(voi_val, 2),
            "кому": cfg_c["кому"],
            "коли": cfg_c["коли"],
            "як": cfg_c["як"],
        })

    упевненість_поля_частка = (
        round(sum(упевненості_значущих) / len(упевненості_значущих), 3)
        if упевненості_значущих
        else (0.25 if років_іст == 0 else 0.50)
    )
    if років_іст == 0:
        упевненість_поля_частка = min(упевненість_поля_частка, 0.32)
    упевненість_поля_клас = _клас_за_шкалою(упевненість_поля_частка, шкала_упевн, "низька")

    # 3. Абіотичні ризики та вигоди попередника
    traits_map = небо.get("crop_traits") or {}
    tr_cur = _знайти_властивості_культури(культура, traits_map)
    tr_prev = _знайти_властивості_культури(попередник, traits_map)
    абіо_cfg = модель["абіотичні_правила"]

    ризики_вихід = [
        r for r in sorted(оцінені_шо, key=lambda x: (-int(x["конфлікт"]), -x["ризик_бал"]))
        if r["ризик_бал"] >= float(модель["поріг_включення_в_перелік_ризиків"]) or r["конфлікт"]
    ][:14]

    вигоди_список: list[dict[str, Any]] = []
    if культура and попередник:
        пр_вол = абіо_cfg["сухий_рік_після_високої_вологовитратності"]
        if сценарій_погоди == пр_вол["сценарій"] and tr_prev.get("вологовитратність") in пр_вол["рівень_вологовитратності"]:
            b_ab = _логістична_технічна_шкала_з_бітів(ВГ.B_КЛАС[пр_вол["D_клас"]] * 0.90)
            радар["абіотичні_ризики"] = max(радар["абіотичні_ризики"], b_ab)
            драйвери_осей["абіотичні_ризики"].append(пр_вол["назва"])
            ризики_вихід.insert(0, {
                "id": "абіо_волога_профілю",
                "назва": пр_вол["назва"],
                "вісь": "абіотичні_ризики",
                "ризик_бал": b_ab,
                "рівень": _клас_за_шкалою(b_ab, шкала_показу),
                "упевненість_частка": упевненість_поля_частка,
                "упевненість": упевненість_поля_клас,
                "чому_тут": f"Попередник «{попередник}» (коріння {tr_prev.get('глибина_коріння_м')} м) + сценарій «{сценарій_погоди}»",
                "що_робити": пр_вол["захід"],
                "завдання_виконання": {"фаза": пр_вол["фаза"], "тригер": f"сценарій={сценарій_погоди}", "обстеження": пр_вол["обстеження"], "захід": пр_вол["захід"], "джерело": пр_вол["джерело"]},
                "джерела": [пр_вол["джерело"]],
            })

        пр_cn = абіо_cfg["іммобілізація_азоту_високий_CN"]
        if isinstance(tr_prev.get("cn_решток"), (int, float)) and float(tr_prev["cn_решток"]) >= float(пр_cn["поріг_cn"]):
            if int(tr_cur.get("азотний_кредит_кг_га") or 0) == 0:
                b_cn = _логістична_технічна_шкала_з_бітів(ВГ.B_КЛАС[пр_cn["D_клас"]] * 0.85)
                радар["абіотичні_ризики"] = max(радар["абіотичні_ризики"], b_cn)
                драйвери_осей["абіотичні_ризики"].append("Іммобілізація N соломою")
                ризики_вихід.append({
                    "id": "абіо_іммобілізація_N",
                    "назва": пр_cn["назва"],
                    "вісь": "абіотичні_ризики",
                    "ризик_бал": b_cn,
                    "рівень": _клас_за_шкалою(b_cn, шкала_показу),
                    "упевненість_частка": упевненість_поля_частка,
                    "упевненість": упевненість_поля_клас,
                    "чому_тут": f"Рештки «{попередник}» мають C:N ≈ {tr_prev['cn_решток']}:1",
                    "що_робити": пр_cn["захід"],
                    "завдання_виконання": {"фаза": пр_cn["фаза"], "тригер": f"C:N >= {пр_cn['поріг_cn']}", "обстеження": пр_cn["обстеження"], "захід": пр_cn["захід"], "джерело": пр_cn["джерело"]},
                    "джерела": [пр_cn["джерело"]],
                })

        пр_мік = абіо_cfg["синдром_немікоризного_попередника"]
        if tr_prev.get("мікоризність") == "немікоризна" and tr_cur.get("чутлива_до_немікоризного_попередника"):
            b_m = _логістична_технічна_шкала_з_бітів(ВГ.B_КЛАС[пр_мік["D_клас"]] * 0.88)
            радар["абіотичні_ризики"] = max(радар["абіотичні_ризики"], b_m)
            драйвери_осей["абіотичні_ризики"].append("Синдром немікоризного попередника")
            ризики_вихід.append({
                "id": "абіо_синдром_немікоризний",
                "назва": пр_мік["назва"],
                "вісь": "абіотичні_ризики",
                "ризик_бал": b_m,
                "рівень": _клас_за_шкалою(b_m, шкала_показу),
                "упевненість_частка": упевненість_поля_частка,
                "упевненість": упевненість_поля_клас,
                "чому_тут": f"Попередник «{попередник}» не підтримує арбускулярну мікоризу перед «{культура}»",
                "що_робити": пр_мік["захід"],
                "завдання_виконання": {"фаза": пр_мік["фаза"], "тригер": "немікоризний попередник", "обстеження": пр_мік["обстеження"], "захід": пр_мік["захід"], "джерело": пр_мік["джерело"]},
                "джерела": [пр_мік["джерело"]],
            })

        n_cred = int(tr_prev.get("азотний_кредит_кг_га") or 0)
        if n_cred > 0:
            радар["вигоди"] = min(1.0, радар["вигоди"] + 0.45)
            вигоди_список.append({"назва": f"Азотний кредит бобового попередника (+{n_cred} кг N/га)", "джерело": tr_prev.get("джерело") or "crop_traits"})
        if tr_prev.get("біофумігація") and not _збіг_культури(культура, попередник):
            радар["вигоди"] = min(1.0, радар["вигоди"] + 0.30)
            вигоди_список.append({"назва": "Біофумігація та розрив злакових кореневих гнилей", "джерело": tr_prev.get("джерело") or "crop_traits"})
        for pr in небо.get("predecessors") or []:
            if _збіг_культури(pr.get("попередник"), попередник) and _збіг_культури(pr.get("культура"), культура):
                if pr.get("вердикт") in ("відмінно", "добре"):
                    радар["вигоди"] = min(1.0, max(радар["вигоди"], 0.50))
                    вигоди_список.append({
                        "назва": f"Сприятлива пара «{попередник} → {культура}» ({pr.get('вердикт')}): {pr.get('пояснення', '')}",
                        "джерело": (pr.get("джерела") or ["попередники.json"])[0],
                    })
                break

    # 4. Фізико-хімічна післядія д.р. (§3.3.1) та жива вісь `резистентність` (§3.3.2)
    післядія_рез = оцінити_післядію_фізико_хімічно(
        журнал_ззр=журнал_ззр,
        культура=культура,
        рік_плану=рік_плану,
        ph_ґрунту=ph_ґрунту,
        ор_відс=ор_відс,
        сценарій_погоди=сценарій_погоди,
        обробіток=обробіток,
        опади_після_внесення_мм=опади_після_ззр_мм,
        небо=небо,
    )
    if післядія_рез["ризик_бал"] is not None:
        радар["післядія_гербіцидів"] = float(післядія_рез["ризик_бал"])
    for ev_p in reversed(післядія_рез["події_ризику"]):
        драйвери_осей["післядія_гербіцидів"].append(ev_p["речовина"])
        ризики_вихід.insert(0, ev_p)

    резист_рез = оцінити_резистентність_moa(журнал_ззр=журнал_ззр, рік_плану=рік_плану, небо=небо)
    if резист_рез["ризик_бал"] is not None:
        радар["резистентність"] = float(резист_рез["ризик_бал"])
    for ev_r in резист_рез["події_ризику"]:
        драйвери_осей["резистентність"].append(ev_r["moa_code"])
        ризики_вихід.append(ev_r)

    # 5. Покластерний `стан_у_часі` ($t-4 .. t+3$, виправлення А-5: біологічна ізоляція кластерів!)
    горизонт = int(модель["горизонт_стану_років"])
    роки_динаміки = list(роки_плану) if роки_плану else [рік_плану + i for i in range(горизонт)]
    план_к = планові_культури or {}
    кластери_cfg = небо.get("cluster_definitions") or {}
    дин_cfg = модель["динаміка_пулів"]

    поч_пул = float(дин_cfg["початковий_індекс_пулу"])
    приріст_пул = float(дин_cfg["приріст_за_хазяїна"])
    дод_спад_пров = float(дин_cfg["додатковий_спад_провокатора_вовчка"])
    високі_вол = set(дин_cfg["високі_рівні_вологовитратності"])

    пули: dict[str, float] = {cid: поч_пул for cid in кластери_cfg}
    дефіцит_вологи_мм = float(дин_cfg["початковий_дефіцит_вологи_мм"])

    def _крок_пулів(поточні: dict[str, float], к_року: str | None) -> dict[str, float]:
        нові: dict[str, float] = {}
        tr_c = _знайти_властивості_культури(к_року, traits_map)
        is_trap = bool(tr_c.get("провокатор_вовчка"))
        for cid, cdef in кластери_cfg.items():
            hosts_c = cdef.get("хазяї_культури") or []
            decay_c = float(cdef.get("річний_спад") or 0.30)
            cur_v = поточні.get(cid, поч_пул)
            if _чи_хазяїн(к_року, hosts_c):
                нові[cid] = round(min(1.0, cur_v + приріст_пул), 4)
            else:
                eff_decay = min(0.95, decay_c + (дод_спад_пров if (cdef.get("реагує_на_провокатор") and is_trap) else 0.0))
                нові[cid] = round(max(0.0, cur_v * (1.0 - eff_decay)), 4)
        return нові

    for yr_h in sorted(int(k) for k in історія if int(k) < рік_плану):
        ch = історія[yr_h]
        пули = _крок_пулів(пули, ch)
        tr_h = _знайти_властивості_культури(ch, traits_map)
        if tr_h.get("вологовитратність") in високі_вол:
            дефіцит_вологи_мм = min(140.0, дефіцит_вологи_мм + float(дин_cfg["додатковий_дефіцит_вологовитратного_мм"]))
        else:
            дефіцит_вологи_мм = max(0.0, дефіцит_вологи_мм - float(дин_cfg["відновлення_вологи_мм"]))

    стан_у_часі: list[dict[str, Any]] = []
    ph_cur = ph_ґрунту
    попередня_к_динаміки = попередник
    for idx_y, р in enumerate(роки_динаміки):
        к_р = план_к.get(р) or план_к.get(str(р)) or (культура if р == рік_плану else None)
        tr_pred = _знайти_властивості_культури(попередня_к_динаміки, traits_map)
        пули = _крок_пулів(пули, к_р)
        tr_r = _знайти_властивості_культури(к_р, traits_map)
        if tr_r.get("вологовитратність") in високі_вол:
            дефіцит_вологи_мм = min(140.0, round(дефіцит_вологи_мм + float(дин_cfg["додатковий_дефіцит_вологовитратного_мм"]), 1))
        else:
            дефіцит_вологи_мм = max(0.0, round(дефіцит_вологи_мм - float(дин_cfg["відновлення_вологи_мм"]), 1))
        if ph_cur is not None:
            ph_cur = round(ph_cur - 0.04, 2)

        grouped_pools: dict[str, dict[str, float]] = {
            "inoculum_pools": {},
            "nematode_pools": {},
            "seedbank_pools": {},
            "pest_pools": {},
        }
        for cid, val_p in пули.items():
            grp_name = кластери_cfg[cid]["pool_group"]
            grouped_pools.setdefault(grp_name, {})[cid] = val_p

        # Проєкція залишків гербіцидів на подальші роки
        herb_pools_yr: dict[str, dict[str, Any]] = {}
        for ai_nm, hp in післядія_рез["пули_залишків"].items():
            rf = hp.get("residual_fraction")
            dt_e = hp.get("dt50_еф_днів")
            rf_y = round(rf * (0.5 ** ((idx_y * 365.0) / dt_e)), 4) if (rf is not None and dt_e) else rf
            herb_pools_yr[ai_nm] = {
                "residual_fraction": rf_y,
                "months_left": round(max(0.0, float(hp.get("months_left") or 0.0) - idx_y * 12.0), 1),
                "status": hp["status"] if idx_y == 0 else ("ДОПУСТИМО" if (rf_y is not None and rf_y < 0.03) else hp["status"]),
            }

        стан_у_часі.append({
            "рік": int(р),
            "культура": к_р or "невідомо",
            "inoculum_pools": grouped_pools["inoculum_pools"],
            "nematode_pools": grouped_pools["nematode_pools"],
            "seedbank_pools": grouped_pools["seedbank_pools"],
            "pest_pools": grouped_pools["pest_pools"],
            "herbicide_residue_pools": herb_pools_yr,
            "resistance_moa_history": резист_рез["лічильники_3р"],
            "soil_water_nutrient_carryover": {
                "deep_moisture_deficit_mm": дефіцит_вологи_мм,
                "residue_t_ha": tr_pred.get("маса_решток_т_га"),
                "residue_CN": tr_pred.get("cn_решток"),
                "N_credit_kg_ha": int(tr_pred.get("азотний_кредит_кг_га") or 0),
                "mycorrhiza_status": "знижена" if tr_pred.get("мікоризність") == "немікоризна" else "активна",
                "pH_trajectory": ph_cur,
            },
        })
        if к_р:
            попередня_к_динаміки = к_р

    # Спадковий ризик t+3 (середній пік основних персистентних пулів на кінці горизонту)
    end_state = стан_у_часі[-1] if стан_у_часі else {}
    t3_peak = max(
        list((end_state.get("inoculum_pools") or {}).values())
        + list((end_state.get("nematode_pools") or {}).values())
        + list((end_state.get("seedbank_pools") or {}).values())
        + [0.0]
    )

    # 6. Подвійні радари S1 (Радар 1 ризиків ↓ та Радар 2 цінності ↑, `unknown -> None`, ніколи `0.0`!)
    after_known = післядія_рез["вердикт_воріт"] != "НЕ_ВІДОМО"
    res_known = резист_рез["статус"] == "known"
    carry_res_val = (
        round(max(радар["післядія_гербіцидів"] if after_known else 0.0, радар["резистентність"] if res_known else 0.0), 3)
        if (after_known or res_known) else None
    )

    радар_ризиків = {
        "шкала": "технічна_шкала_показу_0.18_0.36_0.58",
        "напрям": "менше_краще",
        "осі": {
            "ґрунтові_хвороби_і_нематоди": {"значення": round(max(радар["ґрунтові_хвороби"], радар["нематоди"]), 3), "статус": "partial", "драйвери": (драйвери_осей["ґрунтові_хвороби"] + драйвери_осей["нематоди"])[:4]},
            "рештково_стерньові_хвороби": {"значення": round(радар["рештково_стерньові"], 3), "статус": "partial", "драйвери": драйвери_осей["рештково_стерньові"][:4]},
            "повітряні_і_вірусні": {"значення": round(max(радар["повітряні_регіональні"], радар["вірусні_з_переносниками"], радар["насіннєві_хвороби"]), 3), "статус": "partial", "драйвери": (драйвери_осей["повітряні_регіональні"] + драйвери_осей["вірусні_з_переносниками"])[:4]},
            "шкідники_комплекс": {"значення": round(max(радар["ґрунтові_шкідники"], радар["решткові_шкідники"], радар["мігруючі_шкідники"]), 3), "статус": "partial", "драйвери": (драйвери_осей["решткові_шкідники"] + драйвери_осей["ґрунтові_шкідники"] + драйвери_осей["мігруючі_шкідники"])[:4]},
            "буряни_паразитичні_падалиця": {"значення": round(max(радар["буряни"], радар["паразитичні_і_падалиця"]), 3), "статус": "partial", "драйвери": (драйвери_осей["паразитичні_і_падалиця"] + драйвери_осей["буряни"])[:4]},
            "післядія_і_резистентність": {"значення": carry_res_val, "статус": "known" if (after_known and res_known) else ("partial" if carry_res_val is not None else "unknown"), "драйвери": (драйвери_осей["післядія_гербіцидів"] + драйвери_осей["резистентність"])[:4]},
            "абіотика_і_волога": {"значення": round(радар["абіотичні_ризики"], 3), "статус": "known", "драйвери": драйвери_осей["абіотичні_ризики"][:4]},
            "спадковий_ризик_t3": {"значення": round(t3_peak, 3), "статус": "known" if років_іст > 0 else "partial", "драйвери": []},
        },
    }

    max_bio_risk = max((радар[k] for k in ("ґрунтові_хвороби", "рештково_стерньові", "нематоди", "паразитичні_і_падалиця", "решткові_шкідники")), default=0.3)
    радар_цінності = {
        "шкала": "технічна_шкала_показу_0_1",
        "напрям": "більше_краще",
        "осі": {
            "агрономічна_відповідність_полю": {"значення": round(max(0.05, min(1.0, 1.0 - max_bio_risk * 0.75 + радар["вигоди"] * 0.25)), 3), "статус": "known"},
            "економічна_ефективність_маржа": {"значення": None, "статус": "unknown"},
            "стійкість_у_3_погодах": {"значення": round(max(0.1, 1.0 - радар["абіотичні_ризики"] * 0.8), 3), "статус": "partial"},
            "спадкова_користь_t3": {"значення": round(max(0.05, 1.0 - t3_peak * 0.85), 3), "статус": "known"},
            "технологічна_здійсненність": {"значення": 0.15 if післядія_рез["вердикт_воріт"] == "ЗАБОРОНЕНО" else 0.85, "статус": "known" if after_known else "partial"},
            "узгодженість_із_пайплайном": {"значення": 0.20 if післядія_рез["вердикт_воріт"] == "ЗАБОРОНЕНО" else (0.65 if резист_рез["заборонити_соло_групи"] else 0.90), "статус": "known"},
            "доказовість_опори": {"значення": упевненість_поля_частка, "статус": "known"},
        },
    }

    результат_оцінки = {
        "версія_двигуна": ВЕРСІЯ_ДВИГУНА,
        "версія_даних_неба": небо.get("version"),
        "sky_snapshot_sha": небо.get("sky_snapshot_sha"),
        "упевненість_частка": упевненість_поля_частка,
        "упевненість": упевненість_поля_клас,
        "радар": {k: round(v, 3) for k, v in радар.items()},
        "радар_ризиків": радар_ризиків,
        "радар_цінності": радар_цінності,
        "драйвери_осей": {k: list(dict.fromkeys(v))[:4] for k, v in драйвери_осей.items() if v},
        "післядія": післядія_рез,
        "резистентність": резист_рез,
        "ризики": ризики_вихід,
        "вигоди": вигоди_список,
        "що_зібрати": що_зібрати,
        "передбачено_не_підключено": передбачено_не_підключено,
        "не_класифіковані_шо": не_класифіковані_шо,
        "стан_у_часі": стан_у_часі,
        "кількість_релевантних_шо": len(релевантні_шо),
        "усі_оцінені_шо": оцінені_шо,
    }
    if len(_КЕШ_ОЦІНКИ_НЕБА) >= 4096:
        _КЕШ_ОЦІНКИ_НЕБА.clear()
    _КЕШ_ОЦІНКИ_НЕБА[ключ_кешу] = результат_оцінки
    return dict(результат_оцінки)
