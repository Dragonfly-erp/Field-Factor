# -*- coding: utf-8 -*-
"""Фаза 3 (16.12.2026): Розв'язувач етапу S6 «Збирання врожаю» у Контракті v5 (`ЗбиранняРозвязувач`).

Ключові принципи:
  • Огляд кампанії від озимих (липень) до пізніх ярих (жовтень–листопад): оптимальне вікно,
    виявлення накладок культур, перестій/осипання та дата звільнення поля під S5 і озимину `t+1`.
  • Практичний вибір господарства у 3 варіантах:
      - Варіант А: Лише власні комбайни + власна сушарка (без витрат на підряд);
      - Варіант Б: Власні + Наймані комбайни в пік накладки (+ десикація / ранній вхід під озимину);
      - Варіант С: Досушування на корені в полі (мінімум витрат на сушарку, чесний показ перестою).
  • Усі тверді правила читаються з `РеєстрПравилВласника` (`ВЛ-СУШІННЯ-ВЛАСНА`, `ВЛ-СУШІННЯ-ЕЛЕВАТОР`,
    `ВЛ-ЗБИРАННЯ-БАЗИС-ВОЛОГОСТІ`, `ВЛ-ЗБИРАННЯ-ВОЛОГИЙ-ҐРУНТ-ЗЕРНОВОЗ`, `ВЛ-ЗБИРАННЯ-ОБЛІК-РОБІТ`).
  • Жодних вигаданих цін підряду чи власних робіт у коді: тарифи робіт — лише з `op_rates`,
    парк комбайнів — лише з `farm_machines`; за відсутності даних — чесне `None` (інваріант `unknown -> None`).
"""
from __future__ import annotations

import copy
import datetime
from typing import Any

from app.core import контракт_розвязувача as КР
from app.core.мозок import контекст_плану as КП
from app.core.мозок import пам_ять as ПМ
from app.core.мозок import правила_власника as ПВ
from app.core.мозок import профілі_культур as ПК
from app.core.мозок import радари_етапів as РЕ
from app.core.мозок import розвязувач_база as РБ

ВЕРСІЯ_МОДУЛЯ = "збирання_варіанти/1.0-v5"

ДЖЕРЕЛА: dict[str, str] = {
    "Стиглість": "БІБЛІОТЕКА/ЗНАННЯ/СТИГЛІСТЬ_КУКУРУДЗИ.md (Sentinel-2 NDVI + 21 доба; слово Власника 10.12.2026)",
    "Сушіння": "правила_власника.json: ВЛ-СУШІННЯ-ВЛАСНА (80 грн/т·%, DEC-955) та ВЛ-СУШІННЯ-ЕЛЕВАТОР (160 грн/т·%, DEC-089)",
    "Очищення": "БІБЛІОТЕКА/ЗНАННЯ/картки/6_ціни/6.8-К-01.json (первинне очищення 31 грн/т·%, ДСТУ базис 1.8)",
    "Висихання": "Iowa State / Ohio Agronomy Guide (висихання кукурудзи 0,75–0,8 %/добу у вересні → 0,4 % у жовтні)",
    "Ущільнення": "AHDB Soil Compaction / ВЛ-ЗБИРАННЯ-ВОЛОГИЙ-ҐРУНТ-ЗЕРНОВОЗ (заборона зерновозів у вологому полі перед S5)",
    "DEC-145": "docs/product/теми/бюджет_трьох_типів_року.md:60 (роботи й сушіння: за тарифами або поза бюджетом DEC-145)",
}

# Хронологічний календар культур (дні від 1 липня планового року: 0 = 01.07, 31 = 01.08, 62 = 01.09, 92 = 01.10, 123 = 01.11)
# Орієнтири дозрівання для Лісостепу/Житомирщини (прив'язано до широти через `_зсув_агрозони_днів`); джерело на кожен запис — оцінка проєкту до прив'язки суми температур (GDD).
ДЖЕРЕЛО_КАТАЛОГУ_ВІКОН = "орієнтир_проєкту_Лісостеп_потрібен_GDD_по_областях"

# Тепловий зсув строків збирання за широтою погодного вузла (діб відносно центрального Лісостепу ~49,5°N)
def _зсув_агрозони_днів(lat: float | None) -> tuple[int, str]:
    if not isinstance(lat, (int, float)):
        return 0, "невідома_широта_база_Лісостеп"
    if lat >= 50.8:
        return 4, "Полісся (+4 доби)"
    if lat >= 49.8:
        return 2, "Північний Лісостеп / Захід (+2 доби)"
    if lat >= 48.3:
        return 0, "Лісостеп (база 0 діб)"
    return -6, "Степ (−6 діб)"


КАТАЛОГ_ВІКОН_КУЛЬТУР: dict[str, dict[str, Any]] = {
    "ріпак": {
        "група_черговості": "озимі",
        "порядок": 1,
        "оптимум_старт": {"сухий": 4, "нормальний": 8, "вологий": 14},
        "оптимум_кінець": {"сухий": 13, "нормальний": 18, "вологий": 24},
        "перестій_кінець": {"сухий": 20, "нормальний": 25, "вологий": 32},
        "вологість_стиглості": 14.5,
        "вологовіддача_добу": {"сухий": 1.5, "нормальний": 1.0, "вологий": 0.45},
        "втрата_перестою_відс_добу": {"сухий": 0.75, "нормальний": 1.05, "вологий": 1.85},
        "жатка": "Ріпаковий стіл + бокові ножі",
        "ризик_перестою_опис": "Розтріскування стручків після дощу/вітру",
    },
    "горох": {
        "група_черговості": "ранні_ярі",
        "порядок": 2,
        "оптимум_старт": {"сухий": 8, "нормальний": 12, "вологий": 18},
        "оптимум_кінець": {"сухий": 15, "нормальний": 20, "вологий": 26},
        "перестій_кінець": {"сухий": 21, "нормальний": 26, "вологий": 33},
        "вологість_стиглості": 17.5,
        "вологовіддача_добу": {"сухий": 1.3, "нормальний": 0.9, "вологий": 0.45},
        "втрата_перестою_відс_добу": {"сухий": 0.90, "нормальний": 1.15, "вологий": 1.60},
        "жатка": "Флекс-жатка (низький зріз)",
        "ризик_перестою_опис": "Вилягання та осипання нижніх бобів",
    },
    "ячмінь": {
        "група_черговості": "озимі",
        "порядок": 2,
        "оптимум_старт": {"сухий": 3, "нормальний": 7, "вологий": 13},
        "оптимум_кінець": {"сухий": 12, "нормальний": 17, "вологий": 23},
        "перестій_кінець": {"сухий": 19, "нормальний": 24, "вологий": 31},
        "вологість_стиглості": 18.0,
        "вологовіддача_добу": {"сухий": 1.4, "нормальний": 0.95, "вологий": 0.40},
        "втрата_перестою_відс_добу": {"сухий": 0.45, "нормальний": 0.70, "вологий": 1.25},
        "жатка": "Зернова жатка Vario",
        "ризик_перестою_опис": "Ламкість колоса та осипання",
    },
    "пшениця": {
        "група_черговості": "озимі",
        "порядок": 3,
        "оптимум_старт": {"сухий": 10, "нормальний": 14, "вологий": 21},
        "оптимум_кінець": {"сухий": 24, "нормальний": 29, "вологий": 37},
        "перестій_кінець": {"сухий": 32, "нормальний": 38, "вологий": 46},
        "вологість_стиглості": 18.5,
        "вологовіддача_добу": {"сухий": 1.4, "нормальний": 0.95, "вологий": 0.40},
        "втрата_перестою_відс_добу": {"сухий": 0.25, "нормальний": 0.45, "вологий": 1.30},
        "жатка": "Зернова жатка Vario",
        "ризик_перестою_опис": "Падіння числа падіння (втрата 2 класу) та проростання в колосі",
    },
    "соя": {
        "група_черговості": "пізні_ярі",
        "порядок": 4,
        "оптимум_старт": {"сухий": 58, "нормальний": 64, "вологий": 72},
        "оптимум_кінець": {"сухий": 69, "нормальний": 76, "вологий": 85},
        "перестій_кінець": {"сухий": 77, "нормальний": 84, "вологий": 93},
        "вологість_стиглості": 17.0,
        "вологовіддача_добу": {"сухий": 1.2, "нормальний": 0.80, "вологий": 0.40},
        "втрата_перестою_відс_добу": {"сухий": 0.70, "нормальний": 0.85, "вологий": 1.25},
        "жатка": "Флекс-жатка (копіювання рельєфу)",
        "ризик_перестою_опис": "Розтріскування бобів у спеку та затримка сівби озимини",
    },
    "соняшник": {
        "група_черговості": "пізні_ярі",
        "порядок": 5,
        "оптимум_старт": {"сухий": 61, "нормальний": 67, "вологий": 76},
        "оптимум_кінець": {"сухий": 74, "нормальний": 81, "вологий": 91},
        "перестій_кінець": {"сухий": 84, "нормальний": 92, "вологий": 102},
        "вологість_стиглості": 19.0,
        "вологовіддача_добу": {"сухий": 1.1, "нормальний": 0.75, "вологий": 0.35},
        "втрата_перестою_відс_добу": {"сухий": 0.45, "нормальний": 0.65, "вологий": 1.35},
        "жатка": "Соняшникова жатка з ліфтерами",
        "ризик_перестою_опис": "Кошикова гниль, осипання, ріст кислотного числа олії та зрив озимої пшениці",
    },
    "кукурудза": {
        "група_черговості": "пізні_ярі",
        "порядок": 6,
        "оптимум_старт": {"сухий": 84, "нормальний": 94, "вологий": 106},
        "оптимум_кінець": {"сухий": 114, "нормальний": 124, "вологий": 136},
        "перестій_кінець": {"сухий": 132, "нормальний": 142, "вологий": 150},
        "вологість_стиглості": 31.0,
        "вологовіддача_добу": {"сухий": 0.75, "нормальний": 0.50, "вологий": 0.22},
        "втрата_перестою_відс_добу": {"сухий": 0.20, "нормальний": 0.35, "вологий": 0.80},
        "жатка": "Кукурудзяна 8-рядна жатка з подрібнювачем",
        "ризик_перестою_опис": "Вилягання стебла, опадання качанів, фузаріоз (DON/ZEA) та вологий листопад",
    },
}

# W13: підтягуємо вікна жнив усіх відсутніх культур із профілі_культур_skycore.json
for _ck_w13, _wj_w13 in ПК.додаткові_вікна_жнив().items():
    if _ck_w13 not in КАТАЛОГ_ВІКОН_КУЛЬТУР:
        КАТАЛОГ_ВІКОН_КУЛЬТУР[_ck_w13] = _wj_w13

# Дедлайни звільнення поля під наступну культуру t+1 (дні від 1 липня)
ДЕДЛАЙНИ_ЗВІЛЬНЕННЯ_T1: dict[str, tuple[int, bool, str]] = {
    "ріпак озимий": (30, True, "до 31.07 (під лущення й збереження вологи для ріпаку озимого)"),
    "пшениця озима": (81, True, "до 20.09 (під обробіток S5 і сівбу пшениці озимої)"),
    "ячмінь озимий": (78, True, "до 17.09 (під сівбу ячменю озимого)"),
    "жито озиме": (76, True, "до 15.09 (під сівбу жита озимого)"),
    "яра": (134, False, "до 12.11 (під осінній зяблевий обробіток S5 до перезволоження)"),
}


def _fnum(v: Any) -> float | None:
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return float(v)
    return None


def _ключ_культури(назва: str | None) -> str | None:
    if not назва:
        return None
    low = str(назва).lower()
    for k in КАТАЛОГ_ВІКОН_КУЛЬТУР:
        if k in low:
            return k
    return None


def _день_у_дату(рік: int, day_offset: int) -> str:
    dt = datetime.date(int(рік), 7, 1) + datetime.timedelta(days=int(day_offset))
    return dt.isoformat()


def _дедлайн_під_наступну(next_crop: str | None) -> tuple[int, bool, str]:
    low = str(next_crop or "").lower()
    if "ріпак" in low and "озим" in low:
        return ДЕДЛАЙНИ_ЗВІЛЬНЕННЯ_T1["ріпак озимий"]
    if "пшениц" in low and "озим" in low:
        return ДЕДЛАЙНИ_ЗВІЛЬНЕННЯ_T1["пшениця озима"]
    if "ячмін" in low and "озим" in low:
        return ДЕДЛАЙНИ_ЗВІЛЬНЕННЯ_T1["ячмінь озимий"]
    if "жито" in low and "озим" in low:
        return ДЕДЛАЙНИ_ЗВІЛЬНЕННЯ_T1["жито озиме"]
    return ДЕДЛАЙНИ_ЗВІЛЬНЕННЯ_T1["яра"]


def побудувати_календар_жнив_господарства(
    культури_площі: list[dict[str, Any]],
    *,
    рік_плану: int = 2027,
    сценарій_погоди: str = "нормальний",
    lat: float | None = None,
    sowing_shift_days: int = 0,
    gdd_shift_days: int | None = None,
) -> dict[str, Any]:
    """Будує хронологічний календар жнив господарства (озимі → ранні ярі → пізні ярі)
    та автоматично виявляє накладки культур у вікнах збирання."""
    сцен = сценарій_погоди if сценарій_погоди in ("сухий", "нормальний", "вологий") else "нормальний"
    lat_shift, zone_label = _зсув_агрозони_днів(lat)
    base_shift = int(gdd_shift_days) if gdd_shift_days is not None else int(lat_shift)
    total_shift = base_shift + int(sowing_shift_days or 0)
    cal_source = "gdd_від_погоди_і_сівби" if gdd_shift_days is not None else "орієнтир_за_широтою_без_GDD"
    рядки: list[dict[str, Any]] = []
    for item in (культури_площі or []):
        cname = str(item.get("культура") or item.get("crop") or "").strip()
        if not cname:
            continue
        ckey = _ключ_культури(cname)
        if not ckey:
            continue
        meta = КАТАЛОГ_ВІКОН_КУЛЬТУР[ckey]
        s_day = int(meta["оптимум_старт"][сцен]) + total_shift
        e_day = int(meta["оптимум_кінець"][сцен]) + total_shift
        ov_day = int(meta["перестій_кінець"][сцен]) + total_shift
        рядки.append({
            "культура": cname,
            "ключ": ckey,
            "група_черговості": meta["група_черговості"],
            "порядок": meta["порядок"],
            "площа_га": round(float(item.get("площа_га") or item.get("ha") or 0.0), 1),
            "полів": int(item.get("полів") or item.get("fields_count") or 1),
            "старт_день": s_day,
            "кінець_день": e_day,
            "перестій_день": ov_day,
            "старт_дата": _день_у_дату(рік_плану, s_day),
            "кінець_дата": _день_у_дату(рік_плану, e_day),
            "жатка": meta["жатка"],
            "ризик_перестою": meta["ризик_перестою_опис"],
            "джерело_вікна": meta.get("джерело_параметрів"),
            "зсув_діб": total_shift,
        })

    рядки.sort(key=lambda r: (r["порядок"], r["старт_день"], r["культура"]))

    накладки: list[dict[str, Any]] = []
    for i in range(len(рядки)):
        for j in range(i + 1, len(рядки)):
            a, b = рядки[i], рядки[j]
            s = max(a["старт_день"], b["старт_день"])
            e = min(a["кінець_день"], b["кінець_день"])
            if e >= s:
                days = e - s + 1
                tot_ha = round(a["площа_га"] + b["площа_га"], 1)
                накладки.append({
                    "культура_1": a["культура"],
                    "культура_2": b["культура"],
                    "старт_дата": _день_у_дату(рік_плану, s),
                    "кінець_дата": _день_у_дату(рік_плану, e),
                    "днів_накладки": days,
                    "сумарна_площа_га": tot_ha,
                    "критичність": "висока" if (tot_ha >= 400 or days >= 7) else "помірна",
                    "причина": f"Збіг оптимальних вікон {a['культура']} + {b['культура']} ({days} діб) — навантаження на комбайни й переналаштування жаток.",
                })

    return {
        "рік_плану": рік_плану,
        "сценарій_погоди": сцен,
        "джерело_календаря": cal_source,
        "зсув_агрозони_днів": lat_shift,
        "зсув_агрозони_опис": zone_label,
        "зсув_сівби_днів": int(sowing_shift_days or 0),
        "культури_календаря": рядки,
        "накладки": накладки,
    }


def _знайти_тарифи_збирання(op_rates: list[dict[str, Any]]) -> dict[str, float | None]:
    """Витягує виключно реальні тарифи господарства з `farm_operation_rate` (жодних вигаданих чисел!)."""
    out: dict[str, float | None] = {
        "власний_комбайн_грн_га": None,
        "підряд_комбайн_грн_га": None,
        "бункер_грн_т": None,
        "вивіз_грн_т_км": None,
        "десикація_грн_га": None,
        "пальне_комбайн_л_га": None,
    }
    for r in (op_rates or []):
        if not isinstance(r, dict):
            continue
        nm = str(r.get("operation") or r.get("name") or r.get("назва") or "").lower()
        rate = _fnum(r.get("rate_uah_ha") if r.get("rate_uah_ha") is not None else r.get("rate"))
        fuel = _fnum(r.get("fuel_l_ha"))
        if any(k in nm for k in ("підряд", "найма", "contractor", "послуг")) and any(k in nm for k in ("збиран", "комбайн", "намолот", "harvest")):
            if rate is not None:
                out["підряд_комбайн_грн_га"] = rate
        elif any(k in nm for k in ("збиран", "комбайн", "намолот", "обмолот", "harvest")):
            if rate is not None and out["власний_комбайн_грн_га"] is None:
                out["власний_комбайн_грн_га"] = rate
            if fuel is not None and out["пальне_комбайн_л_га"] is None:
                out["пальне_комбайн_л_га"] = fuel
        elif any(k in nm for k in ("бункер", "перевантаж", "chaser")):
            if rate is not None:
                out["бункер_грн_т"] = rate
        elif any(k in nm for k in ("зерновоз", "вивіз", "перевез", "transport", "доставка зерна")):
            if rate is not None:
                out["вивіз_грн_т_км"] = rate
        elif "десикац" in nm:
            if rate is not None:
                out["десикація_грн_га"] = rate
    return out


def _розібрати_парк_збирання(farm_machines: list[dict[str, Any]]) -> dict[str, Any]:
    """Збирає реальні комбайни, бункери-перевантажувачі та зерновози з `farm_machine` господарства."""
    combines: list[dict[str, Any]] = []
    chasers: list[dict[str, Any]] = []
    trucks: list[dict[str, Any]] = []
    for m in (farm_machines or []):
        if not isinstance(m, dict):
            continue
        txt = f"{m.get('kind') or ''} {m.get('category') or ''} {m.get('name') or ''} {m.get('model_name') or ''} {m.get('operation') or ''}".lower()
        ha_day = _fnum(m.get("productivity_ha_day") if m.get("productivity_ha_day") is not None else m.get("ha_per_day"))
        fuel = _fnum(m.get("fuel_l_ha"))
        rec = {
            "назва": str(m.get("name") or m.get("model_name") or "Техніка"),
            "власність": "найманий" if any(w in txt for w in ("найма", "підряд", "оренд")) else "власний",
            "продуктивність_га_добу": ha_day,
            "пальне_л_га": fuel,
        }
        if any(k in txt for k in ("комбайн", "combine", "lexion", "s780", "s680", "axial-flow", "tucano")):
            combines.append(rec)
        elif any(k in txt for k in ("бункер", "перевантаж", "пбн", "kinze", "chaser")):
            chasers.append(rec)
        elif any(k in txt for k in ("зерновоз", "камаз", "man tgx", "scania", "daf", "truck")):
            trucks.append(rec)

    own_combines = [c for c in combines if c["власність"] == "власний"]
    own_ha_day_vals = [float(c["продуктивність_га_добу"]) for c in own_combines if c["продуктивність_га_добу"]]
    return {
        "комбайни_власні": own_combines,
        "комбайни_усього": combines,
        "бункери": chasers,
        "зерновози": trucks,
        "є_комбайни_в_базі": len(own_combines) > 0,
        "сумарна_продукт_власних_га_добу": round(sum(own_ha_day_vals), 1) if own_ha_day_vals else None,
        "середнє_пальне_комбайна_л_га": (
            round(sum(float(c["пальне_л_га"]) for c in own_combines if c["пальне_л_га"]) / len([c for c in own_combines if c["пальне_л_га"]]), 1)
            if any(c["пальне_л_га"] for c in own_combines)
            else None
        ),
    }


def _витягти_історію_збирання(memory: ПМ.FieldMemoryView) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for yr in sorted(memory.crop_history.keys()):
        yrec = (memory.yield_history or {}).get(yr) or {}
        out.append({
            "рік": int(yr),
            "культура": memory.crop_history[yr],
            "урожай_т_га": _fnum(yrec.get("yield_t_ha")),
            "дата_збирання": yrec.get("harvest_date") or yrec.get("дата_збирання"),
            "вологість_відс": _fnum(yrec.get("harvest_moisture_pct") if yrec.get("harvest_moisture_pct") is not None else yrec.get("вологість")),
        })
    return out[-4:]


class ЗбиранняРозвязувач(РБ.БазовийРозвязувач):
    назва_профілю = "збирання_варіанти"
    етап_ід: КП.StageId = "збирання"
    версія_правил = ВЕРСІЯ_МОДУЛЯ
    читаю_з = (
        "crop_plan",
        "canopy_and_sowing",
        "soil_moisture_profile",
        "residue_and_tillage_state",
        "phytosanitary_state",
        "harvest_and_release_window",
    )
    публікую_в_контекст = (
        "harvest_and_release_window",
        "operations_resources_money",
    )

    def побудувати_контекст(
        self,
        memory: ПМ.FieldMemoryView,
        *,
        cross_ctx: КП.ПланКонтекстПоля | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        рік_плану = int(kwargs.get("target_season") or (cross_ctx.season if cross_ctx else int(memory.season) + 1))
        patch: dict[str, Any] = {}
        if cross_ctx and "збирання" in cross_ctx.applied_patches:
            patch.update(cross_ctx.applied_patches["збирання"])
        if isinstance(kwargs.get("constraint_patch"), dict):
            patch.update(kwargs["constraint_patch"])

        реєстр_правил = (
            kwargs.get("реєстр_правил")
            if isinstance(kwargs.get("реєстр_правил"), ПВ.РеєстрПравилВласника)
            else ПВ.РеєстрПравилВласника.завантажити_типові()
        )
        правила_зб = реєстр_правил.правила_збирання()

        crop_coup = (cross_ctx.couplings.get("crop_plan").value if (cross_ctx and cross_ctx.couplings.get("crop_plan")) else None) or {}
        sow_coup = (
            (cross_ctx.couplings.get("canopy_and_sowing").value if (cross_ctx and cross_ctx.couplings.get("canopy_and_sowing")) else None)
            or (cross_ctx.couplings.get("sowing_state").value if (cross_ctx and cross_ctx.couplings.get("sowing_state")) else None)
            or (kwargs.get("sowing_state") if isinstance(kwargs.get("sowing_state"), dict) else None)
            or {}
        )
        moist_coup = (cross_ctx.couplings.get("soil_moisture_profile").value if (cross_ctx and cross_ctx.couplings.get("soil_moisture_profile")) else None) or {}
        phyto_coup = (cross_ctx.couplings.get("phytosanitary_state").value if (cross_ctx and cross_ctx.couplings.get("phytosanitary_state")) else None) or {}

        # W14 міст КК-1 -> КК-12: пізня сівба після фальшивого ложа без скоростиглого сорту
        # зсуває вікно жнив, додає очікувану вологість і впливає на витрати сушіння й дедлайн озимих
        _sow_strategy = str(sow_coup.get("sow_strategy") or patch.get("sow_strategy") or "").strip()
        _early_mat_ok = bool(sow_coup.get("early_maturity_selected") or sow_coup.get("prefer_earlier_maturity") or patch.get("prefer_earlier_maturity"))
        sow_late_shift = 0
        sow_late_moist_add = 0.0
        sow_late_reason = None
        if _sow_strategy == "late_sow_stale_seedbed" and not _early_mat_ok:
            sow_late_shift = int(sow_coup.get("shift_sowing_window_days") or patch.get("shift_sowing_window_days") or 12)
            sow_late_moist_add = 1.5
            sow_late_reason = f"Пізня сівба після зняття хвилі бур’янів (+{sow_late_shift} діб) без скоростиглого сорту зсуває жнива та підвищує вологість (+1,5 в.п.)."

        raw_crop_h = kwargs.get("культура") or crop_coup.get("crop_t") or sow_coup.get("crop")
        культура = str(raw_crop_h).strip() if raw_crop_h else None
        наступна_культура = kwargs.get("наступна_культура") or crop_coup.get("crop_t1") or crop_coup.get("next_crop")
        ckey = _ключ_культури(культура)
        meta = КАТАЛОГ_ВІКОН_КУЛЬТУР.get(ckey) if ckey else None
        w_meta = getattr(memory, "weather_meta", None) or {}
        lat_shift, zone_label = _зсув_агрозони_днів(_fnum(w_meta.get("lat")))
        if meta is not None and lat_shift != 0:
            meta = copy.deepcopy(meta)
            for wk_fld in ("оптимум_старт", "оптимум_кінець", "перестій_кінець"):
                if isinstance(meta.get(wk_fld), dict):
                    meta[wk_fld] = {k_w: int(v_w) + lat_shift for k_w, v_w in meta[wk_fld].items()}
            meta["зсув_агрозони_днів"] = lat_shift
            meta["агрозона_вікна"] = zone_label
            meta["джерело_вікна"] = ДЖЕРЕЛО_КАТАЛОГУ_ВІКОН
        elif meta is not None:
            meta = {**meta, "зсув_агрозони_днів": 0, "агрозона_вікна": zone_label, "джерело_вікна": ДЖЕРЕЛО_КАТАЛОГУ_ВІКОН}
        сцен = str(kwargs.get("сценарій_погоди") or (cross_ctx.weather_scenario if cross_ctx else moist_coup.get("weather_scenario") or "нормальний"))
        if сцен not in ("сухий", "нормальний", "вологий"):
            сцен = "нормальний"

        if not культура:
            yield_t = None
            ціна_т_num = None
            базис_вол = None
            dead_day, is_winter_next, dead_desc = 134, False, "не визначено без культури"
        else:
            # Очікувана врожайність (із crop_plan або медіана історії поля; не вигадуємо якщо взагалі немає)
            yield_t = _fnum(kwargs.get("урожай_т_га") if kwargs.get("урожай_т_га") is not None else crop_coup.get("expected_yield_t_ha"))
            if yield_t is None and memory.yield_history:
                k_low = культура.lower()
                same_y: list[float] = []
                any_y: list[float] = []
                for y in memory.yield_history.values():
                    if not isinstance(y, dict):
                        continue
                    yv = _fnum(y.get("урожай_т_га") if y.get("урожай_т_га") is not None else y.get("yield_t_ha"))
                    if yv is None or yv <= 0:
                        continue
                    any_y.append(yv)
                    yc = str(y.get("культура") or y.get("crop") or "").lower()
                    if yc and (k_low in yc or yc in k_low):
                        same_y.append(yv)
                chosen_y = same_y or any_y
                if chosen_y:
                    chosen_y.sort()
                    yield_t = chosen_y[len(chosen_y) // 2]

            # Ціна зерна з farm_prices або з реєстру правил Власника (ВЛ-ЦІНА-*)
            ціна_інфо = реєстр_правил.ціна_культури(культура, memory.farm_prices or {})
            ціна_т_num = _fnum(
                ціна_інфо.get("ціна_грн_т")
                if isinstance(ціна_інфо, dict)
                else (ціна_інфо[0] if isinstance(ціна_інфо, (tuple, list)) and ціна_інфо else ціна_інфо)
            )
            if yield_t is None and ціна_т_num and ціна_т_num > 0:
                rot_rev = _fnum(crop_coup.get("expected_revenue_uah_ha"))
                if rot_rev is not None and rot_rev > 0:
                    yield_t = round(rot_rev / ціна_т_num, 2)

            базис_вол = float(правила_зб["базис_вологості"].get(ckey, 14.0)) if ckey else None
            dead_day, is_winter_next, dead_desc = _дедлайн_під_наступну(наступна_культура)

        # Парк техніки та тарифи робіт із БД (жодних вигаданих чисел!)
        farm_machines = list(kwargs.get("farm_machines") or [])
        op_rates = list(kwargs.get("op_rates") or [])
        парк = _розібрати_парк_збирання(farm_machines)
        тарифи = _знайти_тарифи_збирання(op_rates)

        # Календар жнив та накладки (якщо передано інші культури господарства або для поточного поля)
        камп_культури = kwargs.get("кампанія_культур") or [{"культура": культура, "площа_га": float(memory.area_ha or 0.0), "полів": 1}]
        календар = побудувати_календар_жнив_господарства(
            камп_культури,
            рік_плану=рік_плану,
            сценарій_погоди=сцен,
            lat=_fnum(w_meta.get("lat")),
            sowing_shift_days=sow_late_shift,
        )
        є_накладка = any(
            (n["культура_1"] == культура or n["культура_2"] == культура)
            for n in календар["накладки"]
        )

        # Міст втрат із розбору поля (`пакети_планування_8` або `loss_remaining_by_id`)
        пакети_8 = kwargs.get("analysis_packets_8") or (getattr(cross_ctx, "analysis_packets_8", None) if cross_ctx else None) or {}
        втрати_містка = 0.0
        for p_item in (пакети_8.get("втрати_для_планування") or []):
            if not isinstance(p_item, dict):
                continue
            rcpt = str(p_item.get("одержувач") or "").lower()
            cause = str(p_item.get("причина") or "").lower()
            if "збиран" in rcpt or any(w in cause for w in ("збиран", "сушін", "перест", "осип", "жатка", "волог")):
                val = _fnum(p_item.get("втрата_грн_га"))
                if val is not None:
                    втрати_містка += val
        if втрати_містка == 0.0 and cross_ctx and getattr(cross_ctx, "loss_remaining_by_id", None):
            for lrec in cross_ctx.loss_remaining_by_id.values():
                if lrec.get("етап_власник") == "збирання" and _fnum(lrec.get("початково_грн_га")):
                    втрати_містка += float(lrec["початково_грн_га"])

        if "off_budget" in kwargs:
            off_budget = bool(kwargs["off_budget"])
        elif "include_ops_in_budget" in kwargs:
            off_budget = not bool(kwargs["include_ops_in_budget"])
        else:
            off_budget = bool(правила_зб["поза_бюджетом_за_замовчуванням"])
        відстань_км = _fnum(kwargs.get("відстань_до_сушарки_км"))

        return {
            "memory": memory,
            "cross_ctx": cross_ctx,
            "farm_preset": str(kwargs.get("farm_preset") or (getattr(cross_ctx, "farm_preset", None) if cross_ctx else None) or "збалансований"),
            "реєстр_правил": реєстр_правил,
            "правила_зб": правила_зб,
            "рік_плану": рік_плану,
            "культура": культура,
            "ключ_культури": ckey,
            "мета_культури": meta,
            "наступна_культура": наступна_культура,
            "дедлайн_день": dead_day,
            "озимина_наступна": is_winter_next,
            "дедлайн_опис": dead_desc,
            "сценарій_погоди": сцен,
            "зсув_жнив_від_сівби_днів": sow_late_shift,
            "надбавка_вологості_пізньої_сівби": sow_late_moist_add,
            "причина_зсуву_жнив": sow_late_reason,
            "урожай_т_га": yield_t,
            "ціна_т_грн": ціна_т_num,
            "базис_вологості": базис_вол,
            "парк": парк,
            "тарифи": тарифи,
            "календар": календар,
            "є_накладка": є_накладка,
            "історія_збирання": _витягти_історію_збирання(memory),
            "phi_заблоковано": bool(phyto_coup.get("phi_violation") or patch.get("force_phi_violation")),
            "відстань_км": відстань_км,
            "off_budget": off_budget,
            "patch": patch,
            "втрати_містка_грн_га": round(втрати_містка, 2),
        }

    def визначити_потреби(self, ctx: dict[str, Any]) -> list[dict[str, Any]]:
        basis_txt = f"{ctx['базис_вологості']:g} %" if isinstance(ctx.get("базис_вологості"), (int, float)) else "не визначено"
        return [
            КР.потреба(
                ід="harvest_window_fleet_drying_release",
                що=f"Сформувати 3 варіанти збирання «{ctx['культура'] or 'не визначено'}» (власні vs власні+наймані vs на корені) та дату звільнення поля",
                стан=КР.ОБҐРУНТОВАНО if (ctx["парк"]["є_комбайни_в_базі"] and ctx.get("культура")) else КР.НЕ_ОЦІНЕНО,
                підстава=f"Базис вологості {basis_txt}, дедлайн t+1: {ctx['дедлайн_опис']}",
                джерела=["збирання_варіанти.py", "правила_власника.json"],
            )
        ]

    def перевірити_ворота(self, ctx: dict[str, Any], потреби: list[dict[str, Any]]) -> dict[str, Any]:
        if not ctx.get("культура"):
            return {"стан": КР.НЕ_ДОВЕДЕНО, "причини": ["Культура плану не визначена — збирання не підставляє культуру за замовчуванням."]}
        if ctx.get("мета_культури") is None:
            return {"стан": КР.НЕ_ДОВЕДЕНО, "причини": [f"Для культури «{ctx['культура']}» відсутній календар збирання в каталозі."]}
        причини: list[str] = []
        if ctx["phi_заблоковано"]:
            причини.append("Карантинний строк очікування PHI після внесення ЗЗР (S4 Захист) не завершено — збирання заборонено!")
        if ctx["patch"].get("force_truck_in_field") and ctx["сценарій_погоди"] == "вологий" and ctx["правила_зб"]["заборона_зерновоза_у_вологе_поле"]:
            причини.append("ВЛ-ЗБИРАННЯ-ВОЛОГИЙ-ҐРУНТ-ЗЕРНОВОЗ: заїзд шосейних зерновозів у вологе поле заборонено (колії перед S5)!")
        if причини:
            return {"стан": КР.НЕПРИДАТНО, "причини": причини}
        return {"стан": КР.ДОПУСТИМО, "причини": []}

    def _оцінити_варіант(
        self,
        *,
        letter: str,
        mode_key: str,
        title: str,
        badge: str,
        hired_combines: int,
        unload_mode: str,
        dryer_mode: str,
        target_moist_pct: float,
        days_shift: int,
        use_desiccation: bool,
        residue_mode: str,
        ctx: dict[str, Any],
        потреби: list[dict[str, Any]],
        ворота: dict[str, Any],
        сигнали: list[КП.СигналПерегляду],
    ) -> dict[str, Any]:
        meta = ctx["мета_культури"]
        сцен = ctx["сценарій_погоди"]
        п_зб = ctx["правила_зб"]
        парк = ctx["парк"]
        тарифи = ctx["тарифи"]
        area_ha = float(ctx["memory"].area_ha or 0.0)
        yield_t = ctx["урожай_т_га"]
        price_t = ctx["ціна_т_грн"]
        basis = ctx["базис_вологості"]

        # Ефективна вологість на збиранні залежно від сценарію погоди та зсуву від пізньої сівби (КК-1 -> КК-12)
        wx_moist_add = 2.1 if сцен == "вологий" else (-0.9 if сцен == "сухий" else 0.0)
        sow_shift_d = int(ctx.get("зсув_жнив_від_сівби_днів") or 0)
        sow_moist_add = float(ctx.get("надбавка_вологості_пізньої_сівби") or 0.0)
        eff_moist = round(max(basis, target_moist_pct + wx_moist_add + sow_moist_add), 1)
        rem_pts = round(max(0.0, eff_moist - basis), 1)

        # Продуктивність комбайнів (лише якщо власна техніка є в базі; без бази -> None!)
        own_ha_day = парк["сумарна_продукт_власних_га_добу"]
        fleet_known = own_ha_day is not None and own_ha_day > 0
        boost_mult = (1.0 + п_зб["приріст_темпу_бункера_відс"] / 100.0) if unload_mode == "chaser_on_move" else (0.86 if unload_mode == "headland_truck" else 0.94)
        wx_pace = 0.80 if сцен == "вологий" else 1.0
        overlap_share = 0.62 if ctx["є_накладка"] else 1.0

        if fleet_known:
            own_eff = float(own_ha_day) * overlap_share
            # Один найманий комбайн оцінюється за середньою продуктивністю 1 власного комбайна господарства (не вигадане число!)
            avg_one_cmb = float(own_ha_day) / max(1, len(парк["комбайни_власні"]))
            hired_ha_day = avg_one_cmb * hired_combines
            daily_ha: float | None = round((own_eff + hired_ha_day) * boost_mult * wx_pace, 1)
            harvest_days: float | None = round(area_ha / max(5.0, daily_ha), 1) if area_ha > 0 else 1.0
            hired_share = hired_ha_day / max(1.0, own_eff + hired_ha_day)
        else:
            daily_ha = None
            harvest_days = None
            hired_share = 0.5 if hired_combines > 0 else 0.0

        start_day = int(meta["оптимум_старт"][сцен]) + int(days_shift) + sow_shift_d
        dur_days_est = int(round(harvest_days)) if harvest_days is not None else (2 if hired_combines > 0 else 5)
        release_day = start_day + max(1, dur_days_est)
        margin_days = int(ctx["дедлайн_день"]) - release_day

        # Втрати врожаю (перестій + жатка)
        days_beyond_opt = max(0, release_day - int(meta["оптимум_кінець"][сцен]))
        overstay_loss_pct = round(days_beyond_opt * float(meta["втрата_перестою_відс_добу"][сцен]) * 0.55, 2)
        header_loss_pct = 1.0 if unload_mode == "chaser_on_move" else 1.25
        total_loss_pct = round(overstay_loss_pct + header_loss_pct, 2)
        lost_rev_ha: float | None = (
            round(yield_t * (total_loss_pct / 100.0) * price_t, 2)
            if (yield_t is not None and price_t is not None)
            else None
        )

        # Сушіння (ЗАКОНИ ВЛАСНИКА `ВЛ-СУШІННЯ-ВЛАСНА` = 80 / `ВЛ-СУШІННЯ-ЕЛЕВАТОР` = 160 грн/т·%)
        if dryer_mode == "own":
            dry_rate = п_зб["сушіння_власна_грн_т_п"]
            dry_label = f"Власна сушарка ({dry_rate:g} грн/т·%)"
        elif dryer_mode == "mix":
            dry_rate = round(0.7 * п_зб["сушіння_власна_грн_т_п"] + 0.3 * п_зб["сушіння_елеватор_грн_т_п"], 1)
            dry_label = f"Власна (70%) + Елеватор пік (30%) ({dry_rate:g} грн/т·%)"
        elif dryer_mode == "elevator":
            dry_rate = п_зб["сушіння_елеватор_грн_т_п"]
            dry_label = f"Сторонній елеватор ({dry_rate:g} грн/т·%)"
        else:
            dry_rate = 0.0
            dry_label = "Без сушіння (у базисній вологості)"

        drying_cost_ha: float | None = (
            None if ctx["off_budget"]
            else (round(yield_t * rem_pts * dry_rate, 2) if yield_t is not None else None)
        )
        cleaning_cost_ha: float | None = (
            None if ctx["off_budget"]
            else (round(yield_t * п_зб["очищення_грн_т_відс"], 2) if yield_t is not None else None)
        )

        # Вартість робіт комбайнів/підряду — ЛИШЕ з op_rates (без тарифу -> None!)
        own_rate = тарифи["власний_комбайн_грн_га"]
        hired_rate = тарифи["підряд_комбайн_грн_га"]
        desic_rate = тарифи["десикація_грн_га"] if use_desiccation else 0.0

        combine_cost_ha: float | None = None
        if not ctx["off_budget"]:
            if hired_combines == 0 and own_rate is not None:
                combine_cost_ha = round(own_rate + (desic_rate or 0.0), 2) if (not use_desiccation or desic_rate is not None) else None
            elif hired_combines > 0 and own_rate is not None and hired_rate is not None:
                base_mix = (1.0 - hired_share) * own_rate + hired_share * hired_rate
                combine_cost_ha = round(base_mix + (desic_rate or 0.0), 2) if (not use_desiccation or desic_rate is not None) else None

        if ctx["off_budget"]:
            direct_cost_ha: float | None = None
            cost_status = "поза бюджетом (DEC-145)"
        elif combine_cost_ha is not None and drying_cost_ha is not None:
            direct_cost_ha = round(combine_cost_ha + drying_cost_ha + (cleaning_cost_ha or 0.0), 2)
            cost_status = "повна (тарифи робіт + ВЛ-СУШІННЯ-*)"
        elif drying_cost_ha is not None:
            direct_cost_ha = None
            cost_status = "часткова (є сушіння ВЛ-СУШІННЯ-*, але немає тарифів комбайнів у farm_operation_rate)"
        else:
            direct_cost_ha = None
            cost_status = "тариф не вказано"

        # Перевірка жорстких правил та попереджень
        блокуючі: list[str] = []
        попередження: list[str] = []
        if ctx["phi_заблоковано"]:
            блокуючі.append("S4 PHI: карантинний строк очікування після ЗЗР не минув — збирання заблоковано.")
        if dryer_mode == "none" and rem_pts > 0.6:
            блокуючі.append(f"Вологість на збиранні {eff_moist:g}% перевищує базис {basis:g}% (+{rem_pts:g} п.п.): зберігання без сушарки спричинить псування зерна!")
        if unload_mode == "truck_in_field" and сцен == "вологий" and п_зб["заборона_зерновоза_у_вологе_поле"]:
            блокуючі.append("ВЛ-ЗБИРАННЯ-ВОЛОГИЙ-ҐРУНТ-ЗЕРНОВОЗ: заїзд шосейних зерновозів у вологе поле заборонено (колії руйнують ґрунт перед S5)!")

        if ctx["озимина_наступна"] and margin_days < 0:
            попередження.append(f"Звільнення поля {_день_у_дату(ctx['рік_плану'], release_day)} запізнюється на {abs(margin_days)} діб відносно вікна сівби озимини ({ctx['дедлайн_опис']}).")
        if ctx["є_накладка"] and hired_combines == 0:
            попередження.append(f"Накладка культур у пік: лише власний парк комбайнів ділиться між масивами → ризик перестою {overstay_loss_pct:g}%.")

        # 6 канонічних осей Радара 1 (ризики ↓, [0..1]; unknown -> None!)
        r_overstay = round(min(0.92, max(0.08, total_loss_pct / 8.5)), 3)
        r_dry = round(min(0.92, max(0.08, (rem_pts / 14.0) * (1.2 if dryer_mode == "elevator" else 0.78) + (0.45 if (dryer_mode == "none" and rem_pts > 0.6) else 0.0))), 3)
        r_myco = round(min(0.92, max(0.08, 0.14 + days_beyond_opt * (0.048 if сцен == "вологий" else 0.022))), 3)
        r_combines: float | None = (
            round(min(0.92, max(0.08, (0.48 if (ctx["є_накладка"] and hired_combines == 0) else 0.16) + max(0.0, (harvest_days or 0.0) - 7.0) * 0.04)), 3)
            if fleet_known
            else None
        )
        r_winter = (
            round(min(0.92, max(0.08, 0.22 - margin_days * 0.032)), 3)
            if ctx["озимина_наступна"]
            else round(min(0.85, max(0.10, 0.18 - min(12, margin_days) * 0.01)), 3)
        )
        r_comp = 0.12 if unload_mode == "chaser_on_move" else (0.84 if (unload_mode == "truck_in_field" and сцен == "вологий") else (0.42 if unload_mode == "truck_in_field" else 0.26))

        радар_1 = РЕ.побудувати_радар_ризиків(
            "збирання",
            {
                "перестій_і_осипання": {"значення": r_overstay, "статус": "known", "драйвери": [f"втрати {total_loss_pct:g}% ({overstay_loss_pct:g}% перестій)"]},
                "вологість_і_сушіння": {"значення": r_dry, "статус": "known", "драйвери": [f"вологість {eff_moist:g}% → {basis:g}% ({dry_label})"]},
                "мікотоксини_і_якість": {"значення": r_myco, "статус": "known", "драйвери": [f"вихід за оптимум +{days_beyond_opt} діб ({сцен})"]},
                "конфлікт_комбайнів": {"значення": r_combines, "статус": "known" if r_combines is not None else "unknown", "драйвери": [f"{harvest_days} діб ({daily_ha} га/д)"] if fleet_known else []},
                "зрив_вікна_озимини": {"значення": r_winter, "статус": "known", "драйвери": [f"запас {margin_days:+d} діб до {ctx['дедлайн_опис']}"]},
                "втрати_і_ущільнення": {"значення": r_comp, "статус": "partial", "шкала": "умовна_технічна_0_1", "драйвери": [f"вивантаження: {unload_mode}"]},
            },
        )

        avg_r1 = float(радар_1.get("середній_ризик") or 0.30)
        радар_2 = РЕ.побудувати_радар_цінності(
            "збирання",
            {
                "агрономічна_відповідність_полю": {"значення": 0.18 if блокуючі else round(max(0.25, 1.0 - avg_r1 * 0.85), 3), "статус": "known"},
                "економічна_ефективність_маржа": {
                    "значення": round(max(0.20, 0.92 - ((direct_cost_ha + (lost_rev_ha or 0.0)) / max(1.0, (yield_t or 5.0) * (price_t or 8000.0))) * 2.2), 3) if direct_cost_ha is not None else None,
                    "статус": "known" if direct_cost_ha is not None else "unknown",
                },
                "стійкість_у_3_погодах": {"значення": round(max(0.22, 1.0 - (r_overstay * 0.5 + r_myco * 0.5)), 3), "статус": "known"},
                "спадкова_користь_t3": {"значення": round(max(0.22, 1.0 - (r_winter * 0.55 + r_comp * 0.45)), 3), "статус": "known"},
                "технологічна_здійсненність": {"значення": round(1.0 - (r_combines or 0.2) * 0.75, 3) if fleet_known else None, "статус": "known" if fleet_known else "unknown"},
                "узгодженість_із_пайплайном": {"значення": 0.20 if блокуючі else (0.90 if margin_days >= 0 else 0.45), "статус": "known"},
                "доказовість_опори": {"значення": 0.86 if (fleet_known and yield_t is not None) else 0.58, "статус": "known"},
            },
        )

        радар_ui_6 = {
            "збереження_врожаю": round((1.0 - r_overstay) * 100),
            "економіка_і_найм": round((1.0 - r_dry) * 100),
            "якість_і_мікотоксини": round((1.0 - r_myco) * 100),
            "ритм_без_накладок": round((1.0 - r_combines) * 100) if r_combines is not None else None,
            "звільнення_під_озимину": round((1.0 - r_winter) * 100),
            "захист_ґрунту_S5": round((1.0 - r_comp) * 100),
        }
        відомі_ui = [v for v in радар_ui_6.values() if isinstance(v, (int, float))]
        бал_радара = round(sum(відомі_ui) / len(відомі_ui)) if відомі_ui else 0

        close_share = 0.25 if блокуючі else min(0.95, max(0.45, бал_радара / 100.0))
        закрито_містка = round(ctx["втрати_містка_грн_га"] * close_share, 0) if ctx["втрати_містка_грн_га"] > 0 else 0.0

        рішення_етапу = {
            "літера": letter,
            "код_режиму": mode_key,
            "назва_варіанта": title,
            "бейдж": badge,
            "культура": ctx["культура"],
            "наступна_культура": ctx["наступна_культура"],
            "власних_комбайнів": len(парк["комбайни_власні"]),
            "найманих_комбайнів": hired_combines,
            "техніка_задана": fleet_known,
            "темп_га_добу": daily_ha,
            "тривалість_діб": harvest_days,
            "старт_збирання_дата": _день_у_дату(ctx["рік_плану"], start_day),
            "дата_звільнення_поля": _день_у_дату(ctx["рік_плану"], release_day),
            "дедлайн_t1_дата": _день_у_дату(ctx["рік_плану"], ctx["дедлайн_день"]),
            "запас_до_дедлайну_діб": margin_days,
            "вологість_входу_відс": eff_moist,
            "базис_вологості_відс": basis,
            "зняти_вологи_пп": rem_pts,
            "маршрут_сушіння": dryer_mode,
            "маршрут_сушіння_назва": dry_label,
            "тариф_сушіння_грн_т_п": dry_rate,
            "десикація": use_desiccation,
            "спосіб_вивантаження": unload_mode,
            "режим_решток_для_S5": residue_mode,
            "втрати_перестою_відс": overstay_loss_pct,
            "втрати_жатки_відс": header_loss_pct,
            "втрати_усього_відс": total_loss_pct,
            "втрати_врожаю_грн_га": lost_rev_ha,
            "вартість_сушіння_грн_га": drying_cost_ha,
            "вартість_очищення_грн_га": cleaning_cost_ha,
            "вартість_комбайнів_грн_га": combine_cost_ha,
            "прямі_витрати_грн_га": direct_cost_ha,
            "статус_ціни": cost_status,
            "поза_бюджетом": ctx["off_budget"],
            "пальне_л_га": парк["середнє_пальне_комбайна_л_га"] or тарифи["пальне_комбайн_л_га"],
            "радар_6_осей": радар_ui_6,
            "бал_радара": бал_радара,
            "блокуючі_правила": блокуючі,
            "попередження_правила": попередження,
            "застосовані_правила_власника": п_зб["rule_ids"],
            "втрати_містка_грн_га": ctx["втрати_містка_грн_га"],
            "закрито_втрат_містка_грн_га": закрито_містка,
            "зсув_жнив_від_сівби_днів": sow_shift_d,
            "причина_зсуву_жнив": ctx.get("причина_зсуву_жнив"),
            "джерело_вікна": meta.get("джерело_вікна") or meta.get("джерело_параметрів"),
            "агрозона_вікна": meta.get("агрозона_вікна"),
        }

        перевірки = [
            КР.перевірка(
                "потреба",
                "Ворота PHI, сушіння ВЛ-СУШІННЯ-*, заборони зерновозів у вологому полі та дедлайну звільнення t+1",
                КР.ПІДТВЕРДЖЕНО if блокуючі else КР.НЕ_ВИЯВЛЕНО,
                рівень="високий" if блокуючі else None,
                підстава=f"Вологість {eff_moist:g}% (базис {basis:g}%), звільнення {рішення_етапу['дата_звільнення_поля']}, втрати {total_loss_pct:g}%",
                джерело="app/core/мозок/збирання_варіанти.py + правила_власника.json",
            )
        ]

        known_harv_ha = (
            direct_cost_ha
            if direct_cost_ha is not None
            else (
                round(float(drying_cost_ha or 0.0) + float(cleaning_cost_ha or 0.0), 2)
                if (drying_cost_ha is not None or cleaning_cost_ha is not None)
                else 0.0
            )
        )
        вар = КР.варіант(
            ід=f"harv_{letter}_{mode_key}_{сцен}",
            назва=f"Варіант {letter} · {title}",
            логіка=f"{badge}; звільнення {рішення_етапу['дата_звільнення_поля']}; вологість {eff_moist:g}%; {cost_status}",
            дії=[{"тип": "збирання", "режим": mode_key, "найманих_комбайнів": hired_combines, "сушіння": dryer_mode, "вивантаження": unload_mode}],
            потреби=потреби,
            перевірки=перевірки,
            гроші_=КР.гроші(
                базова=float(known_harv_ha),
                можлива=float(known_harv_ha),
                без_ціни=("тарифи збирання не вказані",) if direct_cost_ha is None else (),
                можлива_без_ціни=("тарифи збирання не вказані",) if direct_cost_ha is None else (),
            ),
            переваги=[f"Звільнення поля {рішення_етапу['дата_звільнення_поля']} (запас {margin_days:+d} діб), втрати {total_loss_pct:g}%"],
            стан="потребує перевірки" if (ворота["стан"] == КР.НЕПРИДАТНО or блокуючі) else "узгоджено",
        )
        КР.доповнити(
            вар,
            розвʼязувач="збирання",
            рівень_даних=КР.рівень_даних_поля(
                журнал=bool(ctx["історія_збирання"]),
                історія=bool(ctx["memory"].crop_history),
                аналіз=bool(ctx["memory"].soil_zones),
            ),
            опори=[
                КР.опора("тарифи сушіння Власника (ВЛ-СУШІННЯ-*)", КР.ДАНІ_ПОЛЯ, f"власна {п_зб['сушіння_власна_грн_т_п']:g} / елеватор {п_зб['сушіння_елеватор_грн_т_п']:g} грн/т·%"),
                КР.опора("парк комбайнів господарства", КР.ДАНІ_ПОЛЯ if fleet_known else КР.НЕВІДОМО),
            ],
            закриває=[
                {
                    "проблема": "Втрати перестою, сушіння та запізнення звільнення поля",
                    "ступінь": "повністю" if бал_радара >= 82 else "частково",
                    "натурально": f"знято {закрито_містка:g} грн/га ({бал_радара}/100)",
                }
            ] if закрито_містка > 0 else [],
            відбиток="",
            поле=ctx["memory"].field_id,
            сезон=ctx["рік_плану"],
        )
        вар["рішення_етапу"] = рішення_етапу
        вар["закриття_втрат_поля"] = {
            "етап": "збирання",
            "закрито_грн_га": закрито_містка if ctx["втрати_містка_грн_га"] > 0 else None,
            "усього_втрат_етапу_грн_га": ctx["втрати_містка_грн_га"] if ctx["втрати_містка_грн_га"] > 0 else None,
            "неадитивно_з_грошима_кроку": True,
        }
        вар["радар_ризиків"] = радар_1
        вар["радар_цінності"] = радар_2
        вар["сигнали_перегляду"] = сигнали
        return вар

    def оцінити_осі_та_варіанти(
        self,
        ctx: dict[str, Any],
        потреби: list[dict[str, Any]],
        ворота: dict[str, Any],
    ) -> list[dict[str, Any]]:
        if not ctx.get("культура") or ctx.get("мета_культури") is None:
            return []
        ckey = ctx["ключ_культури"]
        basis = ctx["базис_вологості"]
        patch = ctx["patch"]
        is_corn = ckey == "кукурудза"
        is_sun = ckey == "соняшник"

        unload_a = "truck_in_field" if patch.get("force_truck_in_field") else "chaser_on_move"

        # Сигнал S6 -> S2 Посів, якщо пізній гібрид зриває вікно озимини t+1
        сигнали: list[КП.СигналПерегляду] = []
        est_release_base = int(ctx["мета_культури"]["оптимум_старт"][ctx["сценарій_погоди"]]) + 5
        if ctx["озимина_наступна"] and est_release_base > int(ctx["дедлайн_день"]):
            сигнали.append(
                КП.створити_сигнал_перегляду(
                    severity="високий_ризик",
                    emitter_stage="збирання",
                    target_stage="посів",
                    target_decision_ref="hybrid.maturity_group",
                    reason_human=(
                        f"Пізнє дозрівання «{ctx['культура']}» зриває дедлайн звільнення поля під «{ctx['наступна_культура']}» — "
                        f"рекомендовано підібрати більш ранній гібрид/ФАО у S2 Посів."
                    ),
                    evidence_refs=("СТИГЛІСТЬ_КУКУРУДЗИ.md", "збирання_варіанти.py"),
                    quantified_impact={"days_shift": -8},
                    constraint_patch={"prefer_earlier_maturity": True},
                )
            )

        парк_ctx = ctx.get("парк") or {}
        has_own_fleet = bool(парк_ctx.get("комбайни_власні")) and bool(парк_ctx.get("сумарна_продукт_власних_га_добу"))
        title_a = (
            "Лише власні комбайни + власна сушарка (без підряду)"
            if has_own_fleet
            else "Базовий режим (без підряду; власний парк комбайнів не задано)"
        )
        вар_а = self._оцінити_варіант(
            letter="А",
            mode_key="own_only",
            title=title_a,
            badge="Мінімум грошового підряду",
            hired_combines=0,
            unload_mode=unload_a,
            dryer_mode="own" if (is_corn or is_sun) else "none",
            target_moist_pct=19.0 if is_corn else (10.5 if is_sun else basis + 0.5),
            days_shift=0,
            use_desiccation=False,
            residue_mode="chop_spread",
            ctx=ctx,
            потреби=потреби,
            ворота=ворота,
            сигнали=сигнали,
        )

        вар_б = self._оцінити_варіант(
            letter="Б",
            mode_key="own_plus_hired",
            title="Власні + Наймані комбайни в пік накладки (+ раннє звільнення)",
            badge="Знімає накладку й перестій",
            hired_combines=2,
            unload_mode="chaser_on_move",
            dryer_mode="mix" if is_corn else "own",
            target_moist_pct=21.0 if is_corn else (9.5 if is_sun else basis + 1.5),
            days_shift=-4 if is_sun else -2,
            use_desiccation=is_sun,
            residue_mode="chop_spread",
            ctx=ctx,
            потреби=потреби,
            ворота=ворота,
            сигнали=сигнали,
        )

        вар_с = self._оцінити_варіант(
            letter="С",
            mode_key="field_drydown",
            title="Досушування на корені в полі (мінімум сушіння й без підряду)",
            badge="Економія сушарки / вищий перестій",
            hired_combines=0,
            unload_mode="headland_truck",
            dryer_mode="own" if is_corn else "none",
            target_moist_pct=15.5 if is_corn else basis,
            days_shift=12 if is_corn else 9,
            use_desiccation=False,
            residue_mode="high_stubble",
            ctx=ctx,
            потреби=потреби,
            ворота=ворота,
            сигнали=сигнали,
        )

        варіанти = [вар_а, вар_б, вар_с]
        farm_preset = str(ctx.get("farm_preset") or "збалансований")
        if farm_preset == "максимум_маржі":
            _prio_h = {"field_drydown": 0, "own_only": 1, "own_plus_hired": 2}
            варіанти.sort(key=lambda v: (
                1 if (v.get("рішення_етапу") or {}).get("блокуючі_правила") else 0,
                _prio_h.get(str((v.get("рішення_етапу") or {}).get("код_режиму") or ""), 9),
            ))
        elif farm_preset in ("оздоровлення_поля", "мінімум_ризику_в_посуху"):
            _prio_h = {"own_plus_hired": 0, "own_only": 1, "field_drydown": 2}
            варіанти.sort(key=lambda v: (
                1 if (v.get("рішення_етапу") or {}).get("блокуючі_правила") else 0,
                _prio_h.get(str((v.get("рішення_етапу") or {}).get("код_режиму") or ""), 9),
            ))
        for _vh in варіанти:
            _vh["рішення_етапу"]["пресет_господарства"] = farm_preset
        return варіанти

    def записати_в_крос_контекст(
        self,
        cross_ctx: КП.ПланКонтекстПоля,
        ctx: dict[str, Any],
        результат: dict[str, Any],
    ) -> None:
        super().записати_в_крос_контекст(cross_ctx, ctx, результат)
        обраний = результат["варіанти"][0] if результат.get("варіанти") else None
        if not обраний:
            return
        ріш = обраний["рішення_етапу"]

        if cross_ctx.loss_remaining_by_id and not ріш["блокуючі_правила"]:
            for lid, lrec in list(cross_ctx.loss_remaining_by_id.items()):
                if lrec.get("етап_власник") == "збирання" or str(lid).startswith("loss_harv"):
                    cross_ctx.зафіксувати_закриття_втрати(
                        lid,
                        етап="збирання",
                        опис=f"Режим «{ріш['назва_варіанта']}» закриває втрати перестою й сушіння",
                    )
        зв_закр_зб = cross_ctx.зведення_закриття_для_етапу(
            "збирання",
            попередні_мітки=("ротація", "посів", "живлення", "захист", "обробіток"),
        )
        обраний["закриття_втрат_поля"] = зв_закр_зб
        результат["закриття_втрат_поля"] = зв_закр_зб

        cross_ctx.опублікувати_стик(
            "harvest_and_release_window",
            {
                "crop": ріш["культура"],
                "harvest_start_date": ріш["старт_збирання_дата"],
                "field_release_date": ріш["дата_звільнення_поля"],
                "winter_t1_deadline_date": ріш["дедлайн_t1_дата"],
                "margin_days": ріш["запас_до_дедлайну_діб"],
                "harvest_moisture_pct": ріш["вологість_входу_відс"],
                "residue_mode": ріш["режим_решток_для_S5"],
                "hired_combines": ріш["найманих_комбайнів"],
                "harvest_shift_from_sowing_days": ріш.get("зсув_жнив_від_сівби_днів") or 0,
                "harvest_shift_reason": ріш.get("причина_зсуву_жнив"),
                "expected_drying_cost_uah_ha": ріш.get("вартість_сушіння_грн_га"),
            },
            status="known",
            owner_stage="збирання",
            version=self.версія_правил,
            provenance=("збирання_варіанти.py",),
        )

        prev_money = (cross_ctx.couplings.get("operations_resources_money").value if cross_ctx.couplings.get("operations_resources_money") else None) or {}
        cross_ctx.опублікувати_стик(
            "operations_resources_money",
            {
                **prev_money,
                "harvest_direct_cost_uah_ha": ріш["прямі_витрати_грн_га"],
                "harvest_drying_cost_uah_ha": ріш["вартість_сушіння_грн_га"],
                "expected_drying_cost_uah_ha": ріш["вартість_сушіння_грн_га"],
                "harvest_overstay_loss_uah_ha": ріш["втрати_врожаю_грн_га"],
                "harvest_price_status": ріш["статус_ціни"],
                "harvest_off_budget": ріш["поза_бюджетом"],
            },
            status="known" if (ріш["прямі_витрати_грн_га"] is not None or ріш["поза_бюджетом"]) else "partial",
            owner_stage="збирання",
            version=self.версія_правил,
            provenance=("збирання_варіанти.py", "правила_власника.json"),
        )


def оцінити_варіанти_збирання(
    memory: ПМ.FieldMemoryView,
    *,
    target_season: int | None = None,
    cross_ctx: КП.ПланКонтекстПоля | None = None,
    **kwargs: Any,
) -> dict[str, Any]:
    """Точка входу профілю «збирання_варіанти» для `розбір.py`, `шлюз_і_черга.py` та `МенеджерПланування`."""
    solver = ЗбиранняРозвязувач()
    ctx = solver.побудувати_контекст(memory, cross_ctx=cross_ctx, target_season=target_season, **kwargs)
    res = solver.виконати(memory, cross_ctx=cross_ctx, target_season=target_season, **kwargs)
    res["календар_жнив"] = ctx["календар"]
    res["контекст_поля"] = {
        "культура": ctx["культура"],
        "наступна_культура": ctx["наступна_культура"],
        "дедлайн_t1_опис": ctx["дедлайн_опис"],
        "озимина_наступна": ctx["озимина_наступна"],
        "базис_вологості": ctx["базис_вологості"],
        "урожай_т_га": ctx["урожай_т_га"],
        "ціна_т_грн": ctx["ціна_т_грн"],
        "є_накладка": ctx["є_накладка"],
        "парк": ctx["парк"],
        "історія_збирання": ctx["історія_збирання"],
        "втрати_містка_грн_га": ctx["втрати_містка_грн_га"],
        "тарифи_сушіння_власника": {
            "власна_грн_т_п": ctx["правила_зб"]["сушіння_власна_грн_т_п"],
            "елеватор_грн_т_п": ctx["правила_зб"]["сушіння_елеватор_грн_т_п"],
            "очищення_грн_т_відс": ctx["правила_зб"]["очищення_грн_т_відс"],
        },
    }
    res["каталог_вікон_культур"] = copy.deepcopy(КАТАЛОГ_ВІКОН_КУЛЬТУР)
    return res
