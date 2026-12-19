# -*- coding: utf-8 -*-
"""Хвиля 7 · W7-B3: Людський, структурований Звіт розбору поля і плану сезону для Власника.

Будує звіт за `00_ЯДРО_РОЗБОРУ_ПОЛЯ.md` (розд. З) та `08_АНАЛІТИКА_ПОЛЯ.md`:
  1. Головне (4 ключові показники + коротке резюме в 2–3 реченнях).
  2. Портрет і переваги поля (ґрунт, pH, гумус/торф, зони, попередник + окремо Закон Ж6).
  3. Причини втрат, згруповані по 5 категоріях:
       • Погода року (окремо, у розрив не входить)
       • Агрохімія ґрунту
       • Фізика ґрунту і волога
       • Технологія минулого сезону
       • Не з'ясовано (залишок розриву)
  4. Що робити далі (3–5 пріоритетних управлінських дій людською мовою).
  5. План і бюджет на наступний сезон (Ротація → Збирання + Три погоди + Інтелектуальна віддача окремо).
  6. Чого бракує від господарства (чисті людські пункти без коду й словників).
  7. Згорнута технічна звірка (`<details>`) в самому низу.

Правила:
  • Жодних вигаданих чисел; відсутнє = «немає даних» (ніколи не 0).
  • У видимій частині немає технічних кодів, `.py`, `.json`, `ref:`, `VoI_біт`, словників `{...}`.
  • Заборонена лексика = 0 (лише «Різниця» / «маржа» та «обстеження поля»).
"""
from __future__ import annotations

import html
import math
import re
from typing import Any

_МАКС_АНОМАЛЬНА_ЦІНА_НАСІННЯ_Т = 250_000.0

_КОДИ_ПРАВИЛ_RE = re.compile(
    r"\s*\((?:[А-ЯІЇЄҐA-Z]{1,4}-?\d{1,3}(?:\s*[,;/]\s*[А-ЯІЇЄҐA-Z0-9-]+)*|DEC-\d+[^)]*|ВЛ-[^)]*|V\d[^)]*|B-\d+[^)]*)\)",
    flags=re.IGNORECASE,
)
_REF_RE = re.compile(r"ref:([a-z_]+)\[([^\]|]+)(?:\|[^\]]*)?\]", flags=re.IGNORECASE)
_CODE_TOKEN_RE = re.compile(
    r"\b(?:ЖВ|ПЛ|СВ|ЗХ|ОБ|РТ|НП|ВЛ|МЕЛ|ОБР|DEC|ЗАТ|КР)-\d+[А-ЯІЇЄҐA-Z0-9-]*\b",
    flags=re.IGNORECASE,
)
_BRACKET_E_RE = re.compile(r"\[E\d+\]\s*", flags=re.IGNORECASE)
_FILE_EXT_RE = re.compile(r"\b[А-ЯІЇЄҐа-яіїєґA-Za-z0-9_/-]+\.(?:py|json|csv|php|js|sql)\b", flags=re.IGNORECASE)


def _is_num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(float(v))


def _fmt_num(v: Any, unit: str = "", digits: int = 2) -> str:
    if not _is_num(v):
        return "немає даних"
    fv = float(v)
    if digits == 0:
        s = f"{int(round(fv)):,}".replace(",", " ")
    else:
        s = f"{fv:,.{digits}f}".replace(",", " ").rstrip("0").rstrip(".")
        if s == "-0":
            s = "0"
    s = s.replace(".", ",")
    return f"{s} {unit}".strip() if unit else s


def _fmt_range(lo: Any, hi: Any, unit: str = "", digits: int = 0) -> str:
    if _is_num(lo) and _is_num(hi):
        if abs(float(lo) - float(hi)) < 1e-6:
            return _fmt_num(lo, unit=unit, digits=digits)
        a = _fmt_num(lo, unit="", digits=digits)
        b = _fmt_num(hi, unit=unit, digits=digits)
        return f"{a}–{b}"
    return "немає даних"


def _людською_мовою(val: Any) -> str:
    """Очищує рядок або словник до чистої людської фрази без внутрішніх кодів, шляхів та `{...}`."""
    if val is None:
        return ""
    if isinstance(val, dict):
        parts: list[str] = []
        for k in ("як", "назва", "свідчення", "опис", "пояснення", "що", "питання"):
            tv = val.get(k)
            if isinstance(tv, str) and tv.strip():
                parts.append(tv.strip())
                if k in ("як", "назва") and val.get("коли"):
                    parts.append(f"({val['коли']})")
                break
        if not parts:
            return ""
        raw = " ".join(parts)
    else:
        raw = str(val).strip()
    if not raw:
        return ""
    # Прибираємо випадкові repr словників або JSON-фрагментів
    if raw.startswith("{") and raw.endswith("}"):
        m_jak = re.search(r"['\"](?:як|назва|свідчення|опис)['\"]\s*:\s*['\"]([^'\"]+)['\"]", raw)
        raw = m_jak.group(1) if m_jak else ""
        if not raw:
            return ""
    t = _REF_RE.sub(lambda m: f"«{m.group(2)}»", raw)
    t = _BRACKET_E_RE.sub("", t)
    t = _КОДИ_ПРАВИЛ_RE.sub("", t)
    t = _CODE_TOKEN_RE.sub("", t)
    t = _FILE_EXT_RE.sub("", t)
    t = t.replace("{", "").replace("}", "")
    t = re.sub(r"\bVoI[_\s-]*біт\b[^,;\s)]*", "", t, flags=re.IGNORECASE)
    t = re.sub(r"\bSWAT\b", "баланс живлення", t, flags=re.IGNORECASE)
    t = t.replace("crops._CAPK", "книги живлення").replace("farm_resource", "довідника ресурсів")
    t = t.replace("farm_operation_rate", "тарифів робіт").replace("brain_run", "розрахунку")
    t = re.sub(r"\b(?:crops|soil|season|field)\.[a-z0-9_]+\b", "", t, flags=re.IGNORECASE)
    t = t.replace("pH(H₂O)", "pH").replace(" (AWC)", "").replace(" AWC", "")
    t = t.replace("→", " — ") if t.count("→") > 2 else t
    t = t.replace("Розблокувальна дія:", "").replace("  ", " ")
    t = re.sub(r"\(\s*\)", "", t)
    t = re.sub(r"\s{2,}", " ", t).strip(" ;,.-")
    t = re.sub(r"\b([Сс]каут[а-яіїєґ']*)\b", "обстеження поля", t)
    t = re.sub(r"\b([Пп]рибут[а-яіїєґ']*)\b", "різниця", t)
    if t and t[0].islower() and raw and raw[0].isupper():
        t = t[0].upper() + t[1:]
    return t


def _top_variant(page: dict[str, Any] | None) -> tuple[dict[str, Any], dict[str, Any]]:
    if not isinstance(page, dict):
        return {}, {}
    vars_ = page.get("варіанти")
    if isinstance(vars_, list) and vars_ and isinstance(vars_[0], dict):
        v0 = vars_[0]
        dec = v0.get("рішення_етапу") if isinstance(v0.get("рішення_етапу"), dict) else {}
        return v0, dec
    dec = page.get("рішення_етапу") if isinstance(page.get("рішення_етапу"), dict) else {}
    return page, dec


def _honest_step_cost(var_obj: dict[str, Any], dec_val: Any, *, has_actions: bool) -> float | None:
    """Повертає чесну вартість грн/га або None (ніколи не підставляє фіктивний 0 без цін)."""
    money = var_obj.get("гроші") if isinstance(var_obj.get("гроші"), dict) else {}
    if money.get("без_ціни"):
        return None
    val = dec_val if _is_num(dec_val) else money.get("базова_грн_га")
    if not _is_num(val):
        return None
    fv = float(val)
    if fv == 0.0 and has_actions:
        return None
    return fv


def побудувати_звіт_поля_власника(
    назва_поля: str,
    профілі: dict[str, dict[str, Any]],
    *,
    господарство: str = "",
    архетип: str = "",
    площа_га: float | None = None,
    має_аналіз_ґрунту: bool | None = None,
    збірка_погоди: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Збирає структурований людський звіт поля для Власника."""
    rz = профілі.get("розбір_сезону") or {}
    pole = rz.get("поле") if isinstance(rz.get("поле"), dict) else {}
    sp = rz.get("сила_поля") if isinstance(rz.get("сила_поля"), dict) else {}
    knyga = rz.get("живлення_книги_і_вапно") if isinstance(rz.get("живлення_книги_і_вапно"), dict) else {}

    v_rot, d_rot = _top_variant(профілі.get("ротація_варіанти"))
    v_sow, d_sow = _top_variant(профілі.get("посів_варіанти"))
    v_nut, d_nut = _top_variant(профілі.get("живлення_варіанти"))
    v_prot, d_prot = _top_variant(профілі.get("захист_варіанти"))
    v_till, d_till = _top_variant(профілі.get("обробіток_варіанти"))
    v_harv, d_harv = _top_variant(профілі.get("збирання_варіанти"))
    v_bud, d_bud = _top_variant(профілі.get("бюджет_варіанти"))

    area = площа_га if _is_num(площа_га) else (pole.get("area_ha") if _is_num(pole.get("area_ha")) else d_bud.get("площа_га"))
    fact_y = sp.get("факт_т_га") if _is_num(sp.get("факт_т_га")) else None
    price_info = sp.get("ціна_культури") if isinstance(sp.get("ціна_культури"), dict) else {}
    price_t = price_info.get("ціна_грн_т") if _is_num(price_info.get("ціна_грн_т")) else None

    # Підстановка живої погодної збірки, якщо передано
    mir_obj = sp.get("мірило_сезону") if isinstance(sp.get("мірило_сезону"), dict) else {}
    wx_obj = sp.get("погода_року") if isinstance(sp.get("погода_року"), dict) else {}
    gap_obj = sp.get("розрив_до_мірила") if isinstance(sp.get("розрив_до_мірила"), dict) else {}
    mir_norm = sp.get("мірило_звичайного_року_т_га")
    wx_source_note = "розрахунковий зріз без добової погоди"
    if isinstance(збірка_погоди, dict) and збірка_погоди.get("мірило_сезону"):
        zm = збірка_погоди["мірило_сезону"]
        if _is_num(zm.get("центр")):
            mir_obj = {
                "центр_т_га": zm.get("центр"),
                "вилка_т_га": [zm.get("низ"), zm.get("верх")],
                "джерело": zm.get("джерело") or "таблиця за кліматом і ґрунтом",
                "упевненість": zm.get("упевненість") or "низька",
            }
            if _is_num(збірка_погоди.get("мірило_звичайного_року_т_га")):
                mir_norm = збірка_погоди["мірило_звичайного_року_т_га"]
            zw = zm.get("погода_року") if isinstance(zm.get("погода_року"), dict) else {}
            if _is_num(zw.get("центр")):
                wt = float(zw["центр"])
                p_ref = float(price_t) if price_t else (
                    float(((збірка_погоди.get("розклад") or {}).get("ціна") or {}).get("ціна_грн_т") or 0) or None
                )
                if p_ref and not price_t:
                    price_t = p_ref
                wx_obj = {
                    "втрата_т_га": round(wt, 3),
                    "втрата_вилка_т_га": [zw.get("низ"), zw.get("верх")],
                    "грн_га": round(wt * p_ref, 0) if p_ref else None,
                    "напрям": "забрала врожай" if wt > 0.05 else ("додала врожай" if wt < -0.05 else "нейтральна"),
                    "режим": _людською_мовою(zw.get("режим") or "фазна модель вологи"),
                    "входить_у_розрив": False,
                }
            z_fact = збірка_погоди.get("факт_т_га")
            if _is_num(z_fact) and fact_y is None:
                fact_y = float(z_fact)
            if _is_num(fact_y) and _is_num(mir_obj.get("центр_т_га")):
                gt = round(float(mir_obj["центр_т_га"]) - float(fact_y), 3)
                gap_obj = {
                    "т_га": gt,
                    "грн_га": round(gt * float(price_t), 0) if price_t else None,
                }
            wx_source_note = "підключено реальну добову погоду метеоточки поля"

    mir_c = mir_obj.get("центр_т_га") if _is_num(mir_obj.get("центр_т_га")) else None
    mir_fork = mir_obj.get("вилка_т_га") if isinstance(mir_obj.get("вилка_т_га"), (list, tuple)) and len(mir_obj.get("вилка_т_га")) == 2 else [None, None]
    gap_t = gap_obj.get("т_га") if _is_num(gap_obj.get("т_га")) else None
    gap_uah = gap_obj.get("грн_га") if _is_num(gap_obj.get("грн_га")) else None
    wx_t = wx_obj.get("втрата_т_га") if _is_num(wx_obj.get("втрата_т_га")) else None
    wx_uah = wx_obj.get("грн_га") if _is_num(wx_obj.get("грн_га")) else None
    wx_fork = wx_obj.get("втрата_вилка_т_га") if isinstance(wx_obj.get("втрата_вилка_т_га"), (list, tuple)) and len(wx_obj.get("втрата_вилка_т_га")) == 2 else [None, None]

    # Перевірка узгодженості та аномалій у вхідному прогоні
    alerts: list[str] = []
    crop_plan_rot = d_rot.get("культура_сезону") or None
    crop_plan_sow = d_sow.get("культура") or None
    crop_plan_bud = d_bud.get("культура") or None
    crop_plan = crop_plan_rot or crop_plan_sow or crop_plan_bud or None
    if crop_plan_sow and crop_plan_bud and str(crop_plan_sow).strip().lower() != str(crop_plan_bud).strip().lower():
        alerts.append(
            f"Увага до узгодженості: посів пораховано під «{crop_plan_sow}», а бюджет — під «{crop_plan_bud}». Потрібен перепрогін плану однієї культури."
        )
    has_bad_seed_price = False
    for pi in (d_bud.get("відомість_закупівель") or []):
        if isinstance(pi, dict) and str(pi.get("категорія") or "") == "насіння":
            pr = pi.get("ціна_грн")
            if _is_num(pr) and float(pr) > _МАКС_АНОМАЛЬНА_ЦІНА_НАСІННЯ_Т:
                has_bad_seed_price = True
                nm = _людською_мовою(pi.get("назва") or "насіння")
                alerts.append(
                    f"Потрібен перепрогін бюджету після виправлення одиниці ціни насіння «{nm}» ({_fmt_num(pr, 'грн/т', 0)} — схоже, ціну за упаковку помножено на 1 000)."
                )
    if (d_nut.get("торф_правило_Mn_Cu") is True) or ("торф" in str(архетип).lower()):
        alerts.append("Торфовий ґрунт: марганець і мідь рекомендуються лише листково (не в ґрунт).")

    # Особливості / Портрет поля
    features_clean: list[str] = []
    for f_it in (rz.get("особливості_поля") or []):
        if isinstance(f_it, dict):
            ft = _людською_мовою(f_it.get("текст"))
        else:
            ft = _людською_мовою(f_it)
        if ft and ft not in features_clean:
            features_clean.append(ft)
    if має_аналіз_ґрунту is False:
        features_clean.insert(0, "Лабораторного аналізу ґрунту ще немає — усі норми живлення позначені як «немає даних».")

    prev_crop = d_rot.get("попередник") or None
    cur_crop = pole.get("crop") or None
    idx_i = sp.get("індекс_поля_I") if _is_num(sp.get("індекс_поля_I")) else None
    advantages_txt = "Сталих переваг самого поля за поточними даними ще не підтверджено (потрібні 3+ сезони порівнянних урожаїв або позонний облік)."
    if idx_i is not None and float(idx_i) >= 1.05:
        advantages_txt = f"Попередній сигнал сили поля: стабільно вище середнього по господарству (індекс {_fmt_num(idx_i, '', 2)})."
    elif "сильніш" in str(архетип).lower():
        advantages_txt = "За історією господарства поле стабільно дає вищий урожай за середній по культурах; для підтвердження самої властивості поля потрібні погода й порівняння технології."

    # 3. Причини втрат — 5 згрупованих категорій за Ядром (розд. Ж2 / З)
    acid_load = sp.get("щорічний_тягар_кислотності_в_мірилі") if isinstance(sp.get("щорічний_тягар_кислотності_в_мірилі"), dict) else {}
    acid_t = acid_load.get("втрата_в_мірилі_т_га") if _is_num(acid_load.get("втрата_в_мірилі_т_га")) else None
    acid_uah = acid_load.get("втрата_в_мірилі_грн_га") if _is_num(acid_load.get("втрата_в_мірилі_грн_га")) else None
    ph_cur = acid_load.get("рівень_за_поточного_ph_т_га")
    ph_ref = acid_load.get("рівень_за_некислого_ph_т_га")

    causes: list[dict[str, Any]] = []
    # (1) Погода року — окремо, у розрив не входить
    if wx_t is not None:
        wx_dir = "забрала врожай" if wx_t > 0.05 else ("додала врожай" if wx_t < -0.05 else "близька до норми")
        causes.append({
            "група": "Погода року (окремо, у розрив не входить)",
            "що_виявлено": f"За добовою погодою сезону вода {wx_dir} проти звичайного року ({_fmt_num(mir_norm, 'т/га', 2) if _is_num(mir_norm) else 'немає даних'} → {_fmt_num(mir_c, 'т/га', 2) if _is_num(mir_c) else 'немає даних'}).",
            "вплив_т_га": _fmt_num(wx_t, "т/га", 2),
            "вплив_грн_га": _fmt_num(wx_uah, "грн/га", 0) if wx_uah is not None else "немає даних",
            "вилка": _fmt_range(wx_fork[0], wx_fork[1], "т/га", 2) if _is_num(wx_fork[0]) else "немає даних",
            "упевненість": "низька" if mir_obj.get("упевненість") == "низька" else "середня",
            "що_перевірити": "Співставити з локальним опадоміром поля (за наявності).",
        })
    else:
        no_crop_wx = (not cur_crop) and ("культура" in str(mir_obj.get("джерело") or "").lower() or "культура" in str(wx_obj.get("стан") or "").lower())
        causes.append({
            "група": "Погода року (окремо, у розрив не входить)",
            "що_виявлено": (
                "Культура сезону невідома — перерахунок впливу погоди в т/га та грн/га чесно не виконується."
                if no_crop_wx
                else "Добову погоду сезону в цей прогін ще не підключено — вплив води не пораховано."
            ),
            "вплив_т_га": "немає даних",
            "вплив_грн_га": "немає даних",
            "вилка": "немає даних",
            "упевненість": "немає даних",
            "що_перевірити": (
                "Внести фактичну культуру сезону в журнал поля."
                if no_crop_wx
                else "Підключити ряд добових опадів і температур для координат поля."
            ),
        })

    # (2) Агрохімія ґрунту
    if acid_t is not None and acid_t > 0:
        causes.append({
            "група": "Агрохімія ґрунту",
            "що_виявлено": f"Кислотність знижує базове мірило поля ({_fmt_num(ph_cur, 'т/га', 2)} проти {_fmt_num(ph_ref, 'т/га', 2)} на некислому ґрунті). Вже враховано в мірилі, окремо в сезонний розрив не додається.",
            "вплив_т_га": _fmt_num(acid_t, "т/га", 2),
            "вплив_грн_га": _fmt_num(acid_uah, "грн/га", 0) if acid_uah is not None else "немає даних",
            "вилка": "немає даних",
            "упевненість": "середня",
            "що_перевірити": "План вапнування кислих зон (окупність вапна не рахується).",
        })
    elif має_аналіз_ґрунту is False:
        causes.append({
            "група": "Агрохімія ґрунту",
            "що_виявлено": "Аналіз ґрунту відсутній — вплив pH, фосфору, калію та мікроелементів чесно не оцінено.",
            "вплив_т_га": "немає даних",
            "вплив_грн_га": "немає даних",
            "вилка": "немає даних",
            "упевненість": "немає даних",
            "що_перевірити": "Відібрати зональні проби ґрунту перед наступним сезоном.",
        })
    elif d_nut.get("торф_правило_Mn_Cu") is True:
        causes.append({
            "група": "Агрохімія ґрунту",
            "що_виявлено": "Торфовий ґрунт: ризик дефіциту рухомих марганцю та міді (потрібне листкове підживлення, не ґрунтове).",
            "вплив_т_га": "немає даних",
            "вплив_грн_га": "немає даних",
            "вилка": "немає даних",
            "упевненість": "середня",
            "що_перевірити": "Перевірити фактичну історію мікродобрив і стан рослин у вегетацію.",
        })
    else:
        causes.append({
            "група": "Агрохімія ґрунту",
            "що_виявлено": "Критичного обмеження кислотністю не виявлено; фактичний баланс внесених добрив потребує журналу операцій.",
            "вплив_т_га": "немає даних",
            "вплив_грн_га": "немає даних",
            "вилка": "немає даних",
            "упевненість": "низька",
            "що_перевірити": "Звірити фактично внесені дози N, P, K із балансом живлення.",
        })

    # (3) Фізика ґрунту і волога
    causes.append({
        "група": "Фізика ґрунту і волога",
        "що_виявлено": "У протоколі немає гранулометричного складу, запасу доступної вологи та польового виміру ущільнення (пенетрометра).",
        "вплив_т_га": "немає даних",
        "вплив_грн_га": "немає даних",
        "вилка": "немає даних",
        "упевненість": "немає даних",
        "що_перевірити": "Додати мехсклад ґрунту та перевірити ущільнення шару 15–40 см.",
    })

    # (4) Технологія минулого сезону
    tech_txt = (
        f"Попередник: {prev_crop}. " if prev_crop else "Історія попередників неповна. "
    ) + "Без повного журналу операцій (дати сівби, густоти, фактичних добрив і препаратів захисту) втрати від технології не відокремлено."
    causes.append({
        "група": "Технологія минулого сезону",
        "що_виявлено": tech_txt,
        "вплив_т_га": "немає даних",
        "вплив_грн_га": "немає даних",
        "вилка": "немає даних",
        "упевненість": "немає даних",
        "що_перевірити": "Внести журнал операцій: дати, норми висіву, добрива, препарати захисту.",
    })

    # (5) Не з'ясовано (залишок розриву)
    if gap_t is not None:
        if gap_t > 0:
            rem_desc = f"Увесь спостережений розрив до мірила сезону ще не розкладено на окремі доведені причини (бракує журналу операцій і мехскладу ґрунту)."
        elif gap_t < 0:
            rem_desc = f"Фактичний урожай вищий за центр мірила сезону (розрив від'ємний); можливі перевага поля або локально кращий дощ."
        else:
            rem_desc = "Факт дорівнює центру мірила сезону."
        causes.append({
            "група": "Не з'ясовано (залишок розриву)",
            "що_виявлено": rem_desc,
            "вплив_т_га": _fmt_num(gap_t, "т/га", 2),
            "вплив_грн_га": _fmt_num(gap_uah, "грн/га", 0) if gap_uah is not None else "немає даних",
            "вилка": _fmt_range(
                (mir_fork[0] - fact_y) if (_is_num(mir_fork[0]) and fact_y is not None) else None,
                (mir_fork[1] - fact_y) if (_is_num(mir_fork[1]) and fact_y is not None) else None,
                "т/га", 2,
            ),
            "упевненість": "низька",
            "що_перевірити": "Зібрати журнал робіт і проби вологи/ущільнення.",
        })
    else:
        causes.append({
            "група": "Не з'ясовано (залишок розриву)",
            "що_виявлено": "Сезонний розрив не пораховано: бракує факту врожайності або добової погоди для мірила.",
            "вплив_т_га": "немає даних",
            "вплив_грн_га": "немає даних",
            "вилка": "немає даних",
            "упевненість": "немає даних",
            "що_перевірити": "Внести врожайність і погоду сезону.",
        })

    # 4. Головне обмеження + резюме
    if acid_t is not None and acid_t > 0:
        top_lim = f"Кислотність ґрунту (−{_fmt_num(acid_t, 'т/га', 2)} у мірилі)"
    elif має_аналіз_ґрунту is False:
        top_lim = "Немає аналізу ґрунту"
    elif d_nut.get("торф_правило_Mn_Cu") is True:
        top_lim = "Торфовий ґрунт (ризик дефіциту Mn/Cu)"
    elif gap_t is not None and gap_t > 0.3:
        top_lim = "Неповний журнал операцій (причина розриву не розкладена)"
    else:
        top_lim = "Бракує даних погоди та журналу робіт"

    summary_parts: list[str] = []
    if fact_y is not None and mir_c is not None and gap_t is not None:
        if gap_t > 0:
            summary_parts.append(
                f"За сезон зібрано {_fmt_num(fact_y, 'т/га', 2)} при мірилі {_fmt_num(mir_c, 'т/га', 2)} (вилка {_fmt_range(mir_fork[0], mir_fork[1], 'т/га', 2)}): недобір становить {_fmt_num(gap_t, 'т/га', 2)}"
                + (f" ({_fmt_num(gap_uah, 'грн/га', 0)})." if gap_uah is not None else ".")
            )
        else:
            summary_parts.append(
                f"Факт урожаю ({_fmt_num(fact_y, 'т/га', 2)}) не нижчий за центр мірила сезону ({_fmt_num(mir_c, 'т/га', 2)})."
            )
    elif fact_y is not None:
        summary_parts.append(f"Зафіксовано факт урожаю {_fmt_num(fact_y, 'т/га', 2)}, але мірило сезону ще не пораховано через брак погоди.")
    else:
        summary_parts.append("Фактичної врожайності в базі ще немає — розбір обмежено властивостями ґрунту та планом сезону.")
    if wx_t is not None:
        summary_parts.append(
            f"Погода року окремо {wx_obj.get('напрям')}: {_fmt_num(abs(wx_t), 'т/га', 2)}"
            + (f" ({_fmt_num(abs(wx_uah), 'грн/га', 0)})." if wx_uah is not None else ".")
        )
    if crop_plan:
        summary_parts.append(f"На наступний сезон план побудовано під культуру «{crop_plan}».")

    # 5. Що робити далі (3–5 пріоритетних дій людською мовою)
    actions: list[dict[str, Any]] = []
    for a in (rz.get("три_дії") or [])[:5]:
        if not isinstance(a, dict):
            continue
        title = _людською_мовою(a.get("назва") or a.get("коротко"))
        desc = _людською_мовою(a.get("опис") or a.get("пояснення"))
        if not title:
            continue
        cost_txt = "немає даних"
        if _is_num(a.get("вартість_грн_га")):
            cost_txt = _fmt_num(a["вартість_грн_га"], "грн/га", 0)
        elif _is_num(a.get("ефект_грн_га")):
            cost_txt = f"орієнтир до {_fmt_num(a['ефект_грн_га'], 'грн/га', 0)}"
        actions.append({
            "місце": a.get("місце") or (len(actions) + 1),
            "назва": title,
            "пояснення": desc or "Підтверджується даними поля.",
            "гроші": cost_txt,
        })

    # 6. План і бюджет на наступний сезон
    vra = d_nut.get("vra_зони") if isinstance(d_nut.get("vra_зони"), dict) else {}
    vra_zones = vra.get("кількість_зон") or (len(vra.get("зони") or []) if isinstance(vra.get("зони"), list) else None)
    lime_dose = d_nut.get("вапно_перший_прохід_т_га")
    if not _is_num(lime_dose) and isinstance(knyga.get("вапнування"), dict):
        lime_dose = knyga["вапнування"].get("доза_першого_проходу_т_га")

    sow_cost = _honest_step_cost(v_sow, d_sow.get("вартість_посіву_грн_га"), has_actions=True)
    nut_cost = _honest_step_cost(
        v_nut,
        d_nut.get("вартість_живлення_грн_га"),
        has_actions=True,
    )
    if not any(_is_num(d_nut.get(k)) and float(d_nut[k]) > 0 for k in ("N_кг_га", "P2O5_кг_га", "K2O_кг_га")) and not (_is_num(lime_dose) and float(lime_dose) > 0):
        nut_cost = None
    prot_ops = d_prot.get("заходи_5") or []
    prot_cost = _honest_step_cost(v_prot, d_prot.get("базова_вартість_грн_га"), has_actions=bool(prot_ops))
    till_ops = d_till.get("операції") or []
    till_cost = _honest_step_cost(v_till, d_till.get("базова_вартість_грн_га"), has_actions=bool(till_ops))
    harv_cost = _honest_step_cost(v_harv, d_harv.get("прямі_витрати_грн_га"), has_actions=True)

    cultivar_nm = d_sow.get("сорт_гібрид") or d_sow.get("сорт_кандидат_бд") or "не обрано"
    fao_v = d_sow.get("фао")
    sow_summary = (
        f"{crop_plan_sow or crop_plan or 'немає даних'} · сорт/гібрид: {cultivar_nm}"
        + (f" (ФАО {int(fao_v)})" if _is_num(fao_v) else "")
        + (f" · норма {_fmt_num(d_sow.get('норма_насінин_га'), 'шт/га', 0)}" if _is_num(d_sow.get("норма_насінин_га")) else "")
        + (f" ({_fmt_num(d_sow.get('норма_по_га'), 'п.о./га', 2)})" if _is_num(d_sow.get("норма_по_га")) else "")
        + (f" · дата {d_sow['дата_сівби']}" if d_sow.get("дата_сівби") else "")
    )
    nut_parts: list[str] = []
    for k, lbl in (("N_кг_га", "N"), ("P2O5_кг_га", "P₂O₅"), ("K2O_кг_га", "K₂O")):
        if _is_num(d_nut.get(k)):
            nut_parts.append(f"{lbl} {_fmt_num(d_nut[k], 'кг/га', 1)}")
    if _is_num(lime_dose) and float(lime_dose) > 0:
        nut_parts.append(f"вапно {_fmt_num(lime_dose, 'т/га', 2)} (1-й прохід, окупність не рахується)")
    if d_nut.get("торф_правило_Mn_Cu") is True:
        nut_parts.append("торфове правило: Mn/Cu листково")
    if vra_zones:
        nut_parts.append(f"зон: {vra_zones}")
    nut_summary = " · ".join(nut_parts) if nut_parts else "немає даних (потрібен аналіз ґрунту)"

    plan_rows = [
        {
            "крок": "1. Ротація",
            "рішення": f"Культура: {crop_plan or 'немає даних'}" + (f" · попередник: {prev_crop}" if prev_crop else "") + (
                " · 3 роки: " + " — ".join(f"{yr}: {cr}" for yr, cr in sorted((d_rot.get("план_3_роки") or {}).items()))
                if isinstance(d_rot.get("план_3_роки"), dict) and d_rot.get("план_3_роки") else ""
            ),
            "вартість": "не застосовується",
        },
        {"крок": "2. Посів", "рішення": sow_summary, "вартість": _fmt_num(sow_cost, "грн/га", 0) if sow_cost is not None else "немає даних"},
        {"крок": "3. Живлення і вапнування", "рішення": nut_summary, "вартість": _fmt_num(nut_cost, "грн/га", 0) if nut_cost is not None else "немає даних"},
        {"крок": "4. Захист", "рішення": f"Заходів у схемі: {len(prot_ops)}" if prot_ops else "немає даних", "вартість": _fmt_num(prot_cost, "грн/га", 0) if prot_cost is not None else "немає даних"},
        {"крок": "5. Обробіток", "рішення": f"Операцій у схемі: {len(till_ops)}" if till_ops else "немає даних", "вартість": _fmt_num(till_cost, "грн/га", 0) if till_cost is not None else "немає даних"},
        {"крок": "6. Збирання", "рішення": _людською_мовою(d_harv.get("назва_варіанта") or "план збирання й доробки"), "вартість": _fmt_num(harv_cost, "грн/га", 0) if harv_cost is not None else "немає даних"},
    ]

    # Три погоди (бюджет)
    tp = d_bud.get("три_погоди") if isinstance(d_bud.get("три_погоди"), dict) else {}
    weather_rows: list[dict[str, Any]] = []
    partial_budget = bool(d_bud.get("відсутні_ціни")) or has_bad_seed_price or not tp
    for wk, wlbl in (("сухий", "Сухий рік"), ("нормальний", "Звичайний рік"), ("вологий", "Вологий рік")):
        w = tp.get(wk) if isinstance(tp.get(wk), dict) else {}
        if has_bad_seed_price:
            weather_rows.append({"сценарій": wlbl, "виручка": "немає даних", "витрати": "потребує перерахунку", "різниця_га": "немає даних", "різниця_поле": "немає даних"})
            continue
        rev = w.get("виручка_грн_га") if _is_num(w.get("виручка_грн_га")) else None
        cost = w.get("витрати_усього_грн_га") if _is_num(w.get("витрати_усього_грн_га")) else None
        diff_ha = w.get("різниця_грн_га") if _is_num(w.get("різниця_грн_га")) else None
        if diff_ha is None and (cost is None or float(cost) == 0.0 or partial_budget):
            cost = None
        if cost is not None and float(cost) == 0.0:
            cost = None
        diff_tot = w.get("різниця_грн") if _is_num(w.get("різниця_грн")) else (
            (float(diff_ha) * float(area)) if (diff_ha is not None and _is_num(area)) else None
        )
        weather_rows.append({
            "сценарій": wlbl,
            "виручка": _fmt_num(rev, "грн/га", 0) if rev is not None else "немає даних",
            "витрати": _fmt_num(cost, "грн/га", 0) if cost is not None else "немає даних",
            "різниця_га": _fmt_num(diff_ha, "грн/га", 0) if diff_ha is not None else "немає даних",
            "різниця_поле": _fmt_num(float(diff_tot) / 1000.0, "тис. грн", 1) if _is_num(diff_tot) else "немає даних",
        })

    intel_raw = d_bud.get("інтелектуальна_віддача_плану") if isinstance(d_bud.get("інтелектуальна_віддача_плану"), dict) else {}
    intel_fork = intel_raw.get("вилка_грн_га")
    intel_txt = (
        f"{_fmt_range(intel_fork[0], intel_fork[1], 'грн/га', 0)} (оцінка зняття втрат; до Різниці не додається)"
        if isinstance(intel_fork, (list, tuple)) and len(intel_fork) == 2 and _is_num(intel_fork[0]) and _is_num(intel_fork[1])
        else "немає даних"
    )
    be_raw = d_bud.get("точка_беззбитковості") if isinstance(d_bud.get("точка_беззбитковості"), dict) else {}
    be_txt = (
        f"врожай {_fmt_num(be_raw.get('врожай_т_га'), 'т/га', 2)} · ціна {_fmt_num(be_raw.get('ціна_грн_т'), 'грн/т', 0)}"
        if (not has_bad_seed_price and _is_num(be_raw.get("врожай_т_га")) and _is_num(be_raw.get("ціна_грн_т")))
        else "немає даних"
    )

    # 7. Чого бракує від господарства (чистий список без жодного dict/коду)
    missing_items: list[str] = []
    seen_miss: set[str] = set()

    def _add_miss(raw: Any) -> None:
        t = _людською_мовою(raw)
        if not t or len(t) < 6:
            return
        key = t.lower()[:60]
        if key not in seen_miss:
            seen_miss.add(key)
            missing_items.append(t)

    for m in (rz.get("немає_в_базі") or []):
        _add_miss(m)
    for m in (d_bud.get("відсутні_ціни") or []):
        _add_miss(f"Ціни господарства: {m}")
    for q in (rz.get("три_питання") or []):
        if isinstance(q, dict):
            _add_miss(q.get("що_зробити") or q.get("питання"))
    for v_obj in (v_rot, v_sow, v_nut, v_prot, v_till, v_harv):
        for item in (v_obj.get("що_зібрати") or []):
            _add_miss(item)
    missing_items = missing_items[:6]

    return {
        "назва_поля": _людською_мовою(назва_поля) or назва_поля,
        "господарство": господарство,
        "архетип": архетип,
        "площа_га": round(float(area), 2) if _is_num(area) else None,
        "має_аналіз_ґрунту": має_аналіз_ґрунту,
        "попередження": alerts,
        "головне": {
            "факт_т_га": _fmt_num(fact_y, "т/га", 2) if fact_y is not None else "немає даних",
            "мірило_т_га": _fmt_num(mir_c, "т/га", 2) if mir_c is not None else "немає даних",
            "мірило_вилка": _fmt_range(mir_fork[0], mir_fork[1], "т/га", 2),
            "розрив_т_га": _fmt_num(gap_t, "т/га", 2) if gap_t is not None else "немає даних",
            "розрив_грн_га": _fmt_num(gap_uah, "грн/га", 0) if gap_uah is not None else "немає даних",
            "головне_обмеження": top_lim,
            "резюме": " ".join(summary_parts),
        },
        "портрет_і_переваги": {
            "культура_минулого_року": cur_crop or "немає даних",
            "попередник": prev_crop or "немає даних",
            "факти": features_clean,
            "переваги_поля": advantages_txt,
        },
        "причини_втрат_групи": causes,
        "що_робити_далі": actions,
        "план_і_бюджет": {
            "культура_плану": crop_plan or "немає даних",
            "частковий_бюджет": partial_budget,
            "роботи_поза_бюджетом": "поза бюджетом" in str(d_bud.get("режим_робіт_і_сушіння") or "").lower(),
            "рядки_плану": plan_rows,
            "три_погоди": weather_rows,
            "точка_беззбитковості": be_txt,
            "інтелектуальна_віддача": intel_txt,
        },
        "чого_бракує_від_господарства": missing_items,
        "технічна_звірка": {
            "джерело_погоди": wx_source_note,
            "мірило_джерело": mir_obj.get("джерело") or "немає даних",
            "ціна_культури_грн_т": _fmt_num(price_t, "грн/т", 0) if price_t is not None else "немає даних",
            "аномалія_ціни_насіння": has_bad_seed_price,
        },
    }


def рендерити_html_звіт_власника(
    звіти: list[dict[str, Any]],
    *,
    заголовок: str = "Розбір полів і план сезону · FieldFactor",
) -> str:
    """Рендерить чистий, журнальний офлайн HTML-звіт для Власника без технічного коду у видимій частині."""
    esc = html.escape
    n_fields = len(звіти)
    tabs_html: list[str] = []
    cards_html: list[str] = []

    for idx, r in enumerate(звіти):
        short_lbl = esc(str(r["назва_поля"]).split("(")[0].strip()[:44])
        active_cls = " active" if idx == 0 else ""
        tabs_html.append(f'<button type="button" class="tab{active_cls}" data-tab="{idx}">{short_lbl}</button>')

        gl = r["головне"]
        pp = r["портрет_і_переваги"]
        pb = r["план_і_бюджет"]
        area_s = _fmt_num(r.get("площа_га"), "га", 1) if _is_num(r.get("площа_га")) else "площа невідома"

        badges = []
        if r.get("господарство"):
            badges.append(f'<span class="pill">{esc(r["господарство"])}</span>')
        if r.get("має_аналіз_ґрунту") is True:
            badges.append('<span class="pill ok">Є аналіз ґрунту</span>')
        elif r.get("має_аналіз_ґрунту") is False:
            badges.append('<span class="pill miss">Без аналізу ґрунту</span>')
        if pb.get("частковий_бюджет"):
            badges.append('<span class="pill warn">Частковий бюджет</span>')

        alert_html = ""
        if r.get("попередження"):
            lis = "".join(f"<li>{esc(a)}</li>" for a in r["попередження"])
            alert_html = f'<div class="alerts"><ul>{lis}</ul></div>'

        facts_li = "".join(f"<li>{esc(x)}</li>" for x in pp["факти"]) or "<li>Фактичних описів ґрунту ще немає.</li>"

        causes_tr = []
        for c in r["причини_втрат_групи"]:
            st_cls = "st-miss" if c["упевненість"] == "немає даних" else ("st-ok" if c["упевненість"] == "середня" else "st-warn")
            causes_tr.append(
                "<tr>"
                f'<td class="grp">{esc(c["група"])}</td>'
                f'<td>{esc(c["що_виявлено"])}</td>'
                f'<td class="num">{esc(c["вплив_т_га"])}</td>'
                f'<td class="num">{esc(c["вплив_грн_га"])}</td>'
                f'<td class="num">{esc(c["вилка"])}</td>'
                f'<td><span class="tag {st_cls}">{esc(c["упевненість"])}</span></td>'
                f'<td>{esc(c["що_перевірити"])}</td>'
                "</tr>"
            )

        actions_html = ""
        if r["що_робити_далі"]:
            aitems = []
            for a in r["що_робити_далі"]:
                aitems.append(
                    '<div class="action-item">'
                    f'<div class="anum">{esc(str(a["місце"]))}</div>'
                    f'<div class="abody"><h4>{esc(a["назва"])}</h4><p>{esc(a["пояснення"])}</p></div>'
                    f'<div class="acost">{esc(a["гроші"])}</div>'
                    "</div>"
                )
            actions_html = "".join(aitems)
        else:
            actions_html = '<p class="muted">Пріоритетних дій ще не сформовано: внесіть базові дані поля.</p>'

        plan_tr = "".join(
            f'<tr><td class="grp">{esc(pr["крок"])}</td><td>{esc(pr["рішення"])}</td><td class="num">{esc(pr["вартість"])}</td></tr>'
            for pr in pb["рядки_плану"]
        )
        wx_tr = "".join(
            f'<tr><td class="grp">{esc(wr["сценарій"])}</td><td class="num">{esc(wr["виручка"])}</td>'
            f'<td class="num">{esc(wr["витрати"])}</td><td class="num"><b>{esc(wr["різниця_га"])}</b></td>'
            f'<td class="num">{esc(wr["різниця_поле"])}</td></tr>'
            for wr in pb["три_погоди"]
        )

        miss_li = "".join(f"<li>{esc(m)}</li>" for m in r["чого_бракує_від_господарства"]) or "<li>Усі основні дані заповнено.</li>"
        tz = r["технічна_звірка"]
        show_cls = " show" if idx == 0 else ""

        cards_html.append(
            f'<article class="field-page{show_cls}" data-page="{idx}">'
            '<header class="fp-head">'
            f'<div><h2>{esc(r["назва_поля"])}</h2><p class="sub">{esc(area_s)} · культура плану: <b>{esc(pb["культура_плану"])}</b></p></div>'
            f'<div class="pills">{"".join(badges)}</div>'
            "</header>"
            f"{alert_html}"
            '<section class="block">'
            '<h3>1. Головне по полю</h3>'
            '<div class="kpis">'
            f'<div class="kpi"><span>Факт урожаю</span><b>{esc(gl["факт_т_га"])}</b></div>'
            f'<div class="kpi"><span>Мірило сезону</span><b>{esc(gl["мірило_т_га"])}</b><small>вилка: {esc(gl["мірило_вилка"])}</small></div>'
            f'<div class="kpi"><span>Розрив до мірила</span><b>{esc(gl["розрив_т_га"])}</b><small>{esc(gl["розрив_грн_га"])}</small></div>'
            f'<div class="kpi warn-box"><span>Головне обмеження</span><b class="sm">{esc(gl["головне_обмеження"])}</b></div>'
            "</div>"
            f'<p class="lead">{esc(gl["резюме"])}</p>'
            "</section>"
            '<section class="block two-col">'
            '<div><h3>2. Портрет поля</h3><ul class="clean-list">'
            f'<li>Минула культура: <b>{esc(pp["культура_минулого_року"])}</b> · попередник: <b>{esc(pp["попередник"])}</b></li>'
            f"{facts_li}</ul></div>"
            f'<div class="adv-box"><h3>Переваги самого поля</h3><p>{esc(pp["переваги_поля"])}</p></div>'
            "</section>"
            '<section class="block">'
            '<h3>3. Причини втрат (розкладені по групах)</h3>'
            '<div class="twrap"><table><thead><tr>'
            '<th>Група</th><th>Що виявлено</th><th class="num">т/га</th><th class="num">грн/га</th>'
            '<th class="num">Вилка</th><th>Упевненість</th><th>Що перевірити</th>'
            f'</tr></thead><tbody>{"".join(causes_tr)}</tbody></table></div>'
            "</section>"
            '<section class="block">'
            '<h3>4. Що робити далі (пріоритети)</h3>'
            f'<div class="actions">{actions_html}</div>'
            "</section>"
            '<section class="block">'
            '<h3>5. План і бюджет на наступний сезон</h3>'
            f'<div class="twrap"><table><thead><tr><th>Крок</th><th>Обране рішення</th><th class="num">Вартість</th></tr></thead><tbody>{plan_tr}</tbody></table></div>'
            '<h4 class="sub-h">Сценарії за трьома погодами</h4>'
            f'<div class="twrap"><table><thead><tr><th>Сценарій</th><th class="num">Виручка</th><th class="num">Витрати</th><th class="num">Різниця, грн/га</th><th class="num">На поле</th></tr></thead><tbody>{wx_tr}</tbody></table></div>'
            f'<p class="note-row"><b>Точка беззбитковості:</b> {esc(pb["точка_беззбитковості"])} &nbsp;·&nbsp; '
            f'<b>Інтелектуальна віддача плану (окремо, не додається до Різниці):</b> {esc(pb["інтелектуальна_віддача"])}'
            + (' &nbsp;·&nbsp; <i>Роботи й сушіння обліковуються окремо від бюджету матеріалів.</i>' if pb.get("роботи_поза_бюджетом") else '')
            + '</p>'
            "</section>"
            '<section class="block missing-box">'
            '<h3>6. Чого бракує від господарства</h3>'
            f'<ol class="clean-list">{miss_li}</ol>'
            "</section>"
            '<details class="tech-box"><summary>Службова довідка розрахунку</summary>'
            f'<p>Погода: {esc(tz["джерело_погоди"])} · Джерело мірила: {esc(str(tz["мірило_джерело"]))} · Ціна культури: {esc(tz["ціна_культури_грн_т"])}</p>'
            "</details>"
            "</article>"
        )

    return f"""<!doctype html>
<html lang="uk">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(заголовок)}</title>
<style>
  :root {{ --bg:#f4f6f1; --card:#ffffff; --ink:#1d2820; --muted:#5b695e; --accent:#2d5a38; --line:#dce3d8; --warn:#8a5308; --warn-bg:#fef6e4; --ok:#1e5d31; --ok-bg:#e8f4ea; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; padding:24px; background:var(--bg); color:var(--ink); font-family:"Segoe UI",system-ui,Arial,sans-serif; font-size:14px; line-height:1.5; }}
  .wrap {{ max-width:1180px; margin:0 auto; }}
  .topbar {{ display:flex; justify-content:space-between; align-items:flex-end; flex-wrap:wrap; gap:12px; margin-bottom:16px; border-bottom:2px solid var(--accent); padding-bottom:12px; }}
  .topbar h1 {{ margin:0; font-size:24px; color:#183823; }}
  .topbar p {{ margin:4px 0 0; color:var(--muted); font-size:13px; }}
  .btn-print {{ background:var(--accent); color:#fff; border:0; border-radius:8px; padding:9px 16px; font-weight:600; cursor:pointer; }}
  .tabs {{ display:flex; flex-wrap:wrap; gap:8px; margin-bottom:18px; }}
  .tab {{ border:1px solid #c4d0bf; background:#fff; color:var(--ink); padding:8px 13px; border-radius:8px; cursor:pointer; font-size:13px; font-weight:500; }}
  .tab.active {{ background:var(--accent); color:#fff; border-color:var(--accent); font-weight:600; }}
  .field-page {{ display:none; background:var(--card); border:1px solid var(--line); border-radius:14px; padding:24px 28px; box-shadow:0 4px 18px rgba(24,56,35,.05); margin-bottom:20px; }}
  .field-page.show {{ display:block; }}
  .fp-head {{ display:flex; justify-content:space-between; align-items:flex-start; flex-wrap:wrap; gap:12px; margin-bottom:14px; }}
  .fp-head h2 {{ margin:0; font-size:21px; color:#183823; }}
  .sub {{ margin:4px 0 0; color:var(--muted); font-size:13px; }}
  .pills {{ display:flex; flex-wrap:wrap; gap:6px; }}
  .pill {{ font-size:12px; font-weight:600; padding:4px 10px; border-radius:999px; background:#edf2eb; color:#2b4632; }}
  .pill.ok {{ background:var(--ok-bg); color:var(--ok); }}
  .pill.warn {{ background:var(--warn-bg); color:var(--warn); }}
  .pill.miss {{ background:#f1efeb; color:#665e54; }}
  .alerts {{ background:var(--warn-bg); border-left:4px solid #c5841d; border-radius:8px; padding:10px 14px; margin-bottom:16px; color:var(--warn); font-size:13px; }}
  .alerts ul {{ margin:0; padding-left:18px; }}
  .block {{ margin-top:20px; padding-top:16px; border-top:1px solid #e7ede4; }}
  .block h3 {{ margin:0 0 12px; font-size:16px; color:#183823; }}
  .sub-h {{ margin:16px 0 8px; font-size:14px; color:#2d4a34; }}
  .kpis {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(190px,1fr)); gap:12px; margin-bottom:12px; }}
  .kpi {{ background:#f8faf6; border:1px solid var(--line); border-radius:10px; padding:12px 14px; }}
  .kpi span {{ display:block; font-size:12px; color:var(--muted); }}
  .kpi b {{ display:block; font-size:21px; color:#183823; margin-top:3px; }}
  .kpi b.sm {{ font-size:15px; line-height:1.3; }}
  .kpi small {{ display:block; font-size:12px; color:var(--muted); margin-top:2px; }}
  .kpi.warn-box {{ background:#fcfaf3; border-color:#e6d6b0; }}
  .lead {{ margin:0; font-size:14.5px; color:#243328; background:#f2f6ef; border-radius:8px; padding:10px 14px; }}
  .two-col {{ display:grid; grid-template-columns:1.25fr 1fr; gap:18px; }}
  .adv-box {{ background:#f4f8f5; border:1px solid #d0e1d4; border-radius:10px; padding:12px 16px; }}
  .adv-box h3 {{ margin-top:0; }}
  .adv-box p {{ margin:0; color:#2d4433; }}
  .clean-list {{ margin:0; padding-left:20px; }}
  .clean-list li {{ margin-bottom:5px; }}
  .twrap {{ overflow-x:auto; }}
  table {{ width:100%; border-collapse:collapse; font-size:13px; }}
  th, td {{ padding:8px 10px; border-bottom:1px solid #e6ece3; text-align:left; vertical-align:top; }}
  th {{ background:#eef3ec; color:#223e2a; font-weight:600; }}
  td.grp {{ font-weight:600; color:#1e3e28; white-space:nowrap; }}
  td.num, th.num {{ text-align:right; white-space:nowrap; font-variant-numeric:tabular-nums; }}
  .tag {{ display:inline-block; padding:2px 8px; border-radius:6px; font-size:11.5px; font-weight:600; }}
  .st-ok {{ background:var(--ok-bg); color:var(--ok); }}
  .st-warn {{ background:var(--warn-bg); color:var(--warn); }}
  .st-miss {{ background:#f1efeb; color:#665e54; }}
  .actions {{ display:flex; flex-direction:column; gap:10px; }}
  .action-item {{ display:grid; grid-template-columns:34px 1fr auto; gap:12px; align-items:start; background:#f8faf6; border:1px solid var(--line); border-radius:10px; padding:12px 14px; }}
  .anum {{ width:28px; height:28px; border-radius:999px; background:var(--accent); color:#fff; display:flex; align-items:center; justify-content:center; font-weight:700; font-size:13px; }}
  .abody h4 {{ margin:0 0 3px; font-size:14px; color:#183823; }}
  .abody p {{ margin:0; font-size:13px; color:#3d4c41; }}
  .acost {{ font-weight:600; color:#183823; white-space:nowrap; font-size:13px; }}
  .note-row {{ margin:12px 0 0; font-size:12.5px; color:var(--muted); }}
  .missing-box {{ background:#faf9f6; border:1px solid #e3dfd6; border-radius:10px; padding:14px 18px; }}
  .tech-box {{ margin-top:18px; font-size:12px; color:var(--muted); }}
  .tech-box summary {{ cursor:pointer; }}
  .muted {{ color:var(--muted); margin:0; }}
  @media (max-width:820px) {{ .two-col {{ grid-template-columns:1fr; }} .action-item {{ grid-template-columns:28px 1fr; }} .acost {{ grid-column:2; }} }}
  @media print {{ body {{ background:#fff; padding:0; }} .tabs, .btn-print {{ display:none; }} .field-page {{ display:block !important; box-shadow:none; break-after:page; border:0; padding:10px 0; }} }}
</style>
</head>
<body>
<div class="wrap">
  <div class="topbar">
    <div>
      <h1>{esc(заголовок)}</h1>
      <p>Контрольних полів: {n_fields} · Відсутні дані чесно позначено «немає даних» (ніколи не 0)</p>
    </div>
    <button type="button" class="btn-print" onclick="window.print()">Друкувати / PDF</button>
  </div>
  <nav class="tabs" aria-label="Поля">{"".join(tabs_html)}</nav>
  {"".join(cards_html)}
</div>
<script>
(function(){{
  var tabs = document.querySelectorAll('.tab');
  var pages = document.querySelectorAll('.field-page');
  tabs.forEach(function(btn){{
    btn.addEventListener('click', function(){{
      var id = btn.getAttribute('data-tab');
      tabs.forEach(function(t){{ t.classList.toggle('active', t === btn); }});
      pages.forEach(function(p){{ p.classList.toggle('show', p.getAttribute('data-page') === id); }});
    }});
  }});
}})();
</script>
</body>
</html>
"""
