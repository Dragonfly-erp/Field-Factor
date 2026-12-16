# -*- coding: utf-8 -*-
"""Ворота післядії гербіцидів у сівозміні через живі модулі `ротація_поля` та `ротація_господарства`.

Виконує п. 8 завдання Кроку 1:
  • інтегрує механізми `ЗХ-001…003` (та супутні `РТ-001`, `РТ-002`, `РТ-009`) у профілі `ротація`
    з живими модулями `app.core.ротація_поля` і `app.core.ротація_господарства` як адаптер,
    БЕЗ переписування їхньої математики й БЕЗ звернення до мертвого `rotation.py`;
  • повертає для кожної культури-кандидата чесний чотиризначний вирок воріт післядії:
    «заборонено / умовно / не відомо / допустимо» (та «конфлікт» за суперечності джерел);
  • формує точний словник `поле["культури"][культура]["ротація"]` (із числовим `місяців_до_сівби`),
    який напряму споживає `app.core.ротація_господарства.ризик` / `_ризики_кандидата`.
"""
from __future__ import annotations

import copy
from decimal import Decimal
from typing import Any

from app.core import кабінет as КАБ
from app.core import ротація_поля as РП
from app.core.лічильник_ядра import мірило as МІР
from app.core.лічильник_ядра import погода as ПОГ
from app.core.мозок import пам_ять as ПМ
from app.core.мозок import рушій as Р
from app.core.мозок import схема_механізму as СМ

ВЕРСІЯ_МОДУЛЯ = "0.1.0-slice1"

МЕХАНІЗМИ_ПІСЛЯДІЇ = ("ЗХ-001", "ЗХ-002", "ЗХ-003")
МЕХАНІЗМИ_РОТАЦІЇ_ДОДАТКОВІ = ("РТ-001", "РТ-002", "РТ-009", "ЖВ-001")

ТИПОВІ_КУЛЬТУРИ_КАНДИДАТИ = (
    "Пшениця озима",
    "Ріпак озимий",
    "Кукурудза",
    "Соняшник",
    "Соя",
    "Горох",
    "Гречка",
)

_КАНОН_У_ЛЮДСЬКИЙ_СТАН = {
    "ЗАБОРОНЕНО": "заборонено",
    "УМОВНО": "умовно",
    "УМОВНО_НЕВІДОМО": "не відомо",
    "НЕ_ВІДОМО": "не відомо",
    "ДОПУСТИМО": "допустимо",
    "КОНФЛІКТ": "конфлікт",
}

# Пріоритет агрегування воріт: невизначеність вища за «умовно», бо невідома гілка може бути жорсткою забороною
_ПРІОРИТЕТ_ВОРІТ = {
    "ДОПУСТИМО": 0,
    "УМОВНО": 1,
    "НЕ_ВІДОМО": 2,
    "УМОВНО_НЕВІДОМО": 2,
    "ЗАБОРОНЕНО": 3,
    "КОНФЛІКТ": 4,
}


def типова_дата_сівби_кандидата(культура: str, рік_урожаю: int) -> str:
    """Повертає опорну календарну дату сівби культури під урожай `рік_урожаю`."""
    к = ПМ.нормалізувати_культуру(культура) or культура
    if к == "Ріпак озимий":
        return f"{рік_урожаю - 1}-08-25"
    if к in ("Пшениця озима", "Ячмінь озимий", "Жито озиме"):
        return f"{рік_урожаю - 1}-09-25"
    if к in ("Горох", "Пшениця яра", "Ячмінь ярий", "Овес"):
        return f"{рік_урожаю}-04-05"
    if к in ("Соняшник", "Кукурудза", "Кукурудза на зерно"):
        return f"{рік_урожаю}-04-25"
    return f"{рік_урожаю}-05-10"


def _обчислити_місяців_події(ev_date: Any, target_sow_date: str) -> float | None:
    d_atom = Р.AtomValue.wrap(ev_date)
    t_atom = Р.AtomValue.wrap(target_sow_date)
    m_val = Р._календарна_різниця(d_atom, t_atom, у_місяцях=True)
    if m_val.стан != Р.ВІДОМО:
        return None
    if m_val.значення is not None:
        return round(float(m_val.значення), 2)
    if m_val.нижня is not None:
        return round(float(m_val.нижня), 2)
    return None


def оцінити_ворота_сівозміни(
    memory: ПМ.FieldMemoryView,
    sky: СМ.ЗібранеНебо | None = None,
    *,
    target_season: int | None = None,
    candidate_crops: list[str] | tuple[str, ...] | None = None,
    target_sowing_dates: dict[str, str] | None = None,
    target_varieties: dict[str, str] | None = None,
    параметри_кабінету: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Оцінює ворота післядії `ЗХ-001…003` і ризики живої ротації для набору культур-кандидатів.

    Повертає детермінований JSON профілю `ротація`, сумісний із таблицею `brain_run`
    та з адаптером для `app.core.ротація_господарства`.
    """
    небо = sky or СМ.завантажити_небо_типове()
    рік_плану = int(target_season if target_season is not None else memory.season + 1)
    кандидати = list(candidate_crops or ТИПОВІ_КУЛЬТУРИ_КАНДИДАТИ)
    параметри = параметри_кабінету if параметри_кабінету is not None else КАБ.параметри(None, None, РП.ПРАВИЛО)

    атоми = memory.атоми_для_рушія()
    таблиці = небо.таблиці_для_рушія()
    послід = dict(memory.crop_history)

    культури_вихід: dict[str, Any] = {}
    why_граф: dict[str, dict[str, Any]] = {}

    for raw_crop in кандидати:
        культура = ПМ.нормалізувати_культуру(raw_crop) or raw_crop
        дата_сівби = (target_sowing_dates or {}).get(raw_crop) or (target_sowing_dates or {}).get(культура) or типова_дата_сівби_кандидата(культура, рік_плану)
        сорт = (target_varieties or {}).get(raw_crop) or (target_varieties or {}).get(культура)

        # 1. Живий модуль `app.core.ротація_поля` (без переписування його математики)
        ф = РП.факти(послід, рік_плану, культура)
        сит_живі = РП.ситуації(ф, культура, параметри)
        рівень_живий = РП.найвищий(сит_живі)

        years_since = (ф["перерва"] + 1) if ф.get("перерва") is not None else (99 if ф.get("відомо_підряд", 0) >= 5 else None)
        ctx: dict[str, Any] = {
            "target_crop": культура,
            "target_season": рік_плану,
            "target_sowing_date": дата_сівби,
            "target_same_crop_streak": ф["поспіль"],
            "predecessor_crop": ф["попередник"],
        }
        if years_since is not None:
            ctx["target_years_since_same_crop"] = years_since
        if сорт:
            ctx["target_variety"] = сорт

        # 2. Ворота післядії ЗХ-001..003 через чотиризначний рушій умов
        вироки_післядії: dict[str, dict[str, Any]] = {}
        найгірші_ворота = "ДОПУСТИМО"
        відсутні_дані: list[str] = []
        спрацювали_події: list[dict[str, Any]] = []
        посилання_джерел: list[str] = []

        for mid in МЕХАНІЗМИ_ПІСЛЯДІЇ:
            if mid not in небо.mechanisms_by_id:
                continue
            mech = небо.mechanisms_by_id[mid]
            ev_res = Р.evaluate_mechanism(mech, атоми, ctx, таблиці, profile="ротація")
            g_code = ev_res.get("gate_state") or "НЕ_ВІДОМО"
            вироки_післядії[mid] = ev_res
            if _ПРІОРИТЕТ_ВОРІТ.get(g_code, 2) > _ПРІОРИТЕТ_ВОРІТ.get(найгірші_ворота, 0):
                найгірші_ворота = g_code
            for m_at in ev_res.get("missing") or []:
                if m_at not in відсутні_дані:
                    відсутні_дані.append(m_at)
            if g_code != "ДОПУСТИМО":
                for ref_s in mech.get("response_refs") or []:
                    if ref_s not in посилання_джерел:
                        посилання_джерел.append(ref_s)
            for item in ev_res.get("matched_items") or []:
                if isinstance(item, dict):
                    item_copy = copy.deepcopy(item)
                    item_copy["mechanism_id"] = mid
                    item_copy["gate_code"] = g_code
                    item_copy["months_to_sowing"] = _обчислити_місяців_події(item.get("date"), дата_сівби)
                    спрацювали_події.append(item_copy)

        # Додаткові сигнали ротації Неба (РТ-001, РТ-002, РТ-009, ЖВ-001)
        додаткові_сигнали: dict[str, str] = {}
        for mid_r in МЕХАНІЗМИ_РОТАЦІЇ_ДОДАТКОВІ:
            if mid_r in небо.mechanisms_by_id:
                r_res = Р.evaluate_mechanism(небо.mechanisms_by_id[mid_r], атоми, ctx, таблиці, profile="ротація")
                if not r_res.get("skipped"):
                    додаткові_сигнали[mid_r] = r_res["state_uk"]

        ворота_людські = _КАНОН_У_ЛЮДСЬКИЙ_СТАН.get(найгірші_ворота, "не відомо")

        # 3. Точний формат адаптера для живого `app.core.ротація_господарства` (`поле["культури"][культура]["ротація"]`)
        ситуації_адаптера = [
            {
                "що": с["назва"],
                "рівень": с["рівень"],
                "код": с["код"],
                "відсоток": с["відсоток"],
                "джерело": с.get("джерело"),
                "грн_га": None,
            }
            for с in сит_живі
        ]
        рівень_адаптера = рівень_живий

        if найгірші_ворота == "ЗАБОРОНЕНО":
            рівень_адаптера = "заборона"
            for sp in спрацювали_події or [{"ai_id": "невідома", "product": "гербіцид", "months_to_sowing": None, "mechanism_id": "ЗХ-001"}]:
                ai_str = str(sp.get("ai_id") or sp.get("product") or "гербіцид")
                m_num = sp.get("months_to_sowing")
                m_txt = f"до сівби ≈{m_num} міс." if m_num is not None else "інтервал менший за безпечний поріг"
                ситуації_адаптера.append({
                    "код": "післядія",
                    "речовина": ai_str,
                    "місяців_до_сівби": m_num if m_num is not None else 0,
                    "рівень": "заборона",
                    "відсоток": None,
                    "джерело": f"Небо {sp.get('mechanism_id')} · післядія_гербіцидів.json",
                    "що": f"{культура}: післядія {ai_str} ({sp.get('product')}, сезон {sp.get('season')}) — {m_txt} (жорстка заборона)",
                })
        elif найгірші_ворота == "УМОВНО":
            if рівень_адаптера in ("немає", "помірний"):
                рівень_адаптера = "високий"
            for sp in спрацювали_події or [{"ai_id": "гербіцид", "product": "гербіцид", "months_to_sowing": None, "mechanism_id": "ЗХ-001"}]:
                ai_str = str(sp.get("ai_id") or sp.get("product") or "гербіцид")
                m_num = sp.get("months_to_sowing")
                m_txt = f"до сівби ≈{m_num} міс." if m_num is not None else "умовне вікно ризику"
                ситуації_адаптера.append({
                    "код": "післядія",
                    "речовина": ai_str,
                    "місяців_до_сівби": m_num,
                    "рівень": "високий",
                    "відсоток": None,
                    "джерело": f"Небо {sp.get('mechanism_id')} · післядія_гербіцидів.json",
                    "що": f"{культура}: умовний ризик післядії {ai_str} ({m_txt}; сухе літо / pH / гумус)",
                })
        elif найгірші_ворота in ("НЕ_ВІДОМО", "УМОВНО_НЕВІДОМО"):
            if рівень_адаптера == "немає":
                рівень_адаптера = "невідомо"
            ситуації_адаптера.append({
                "код": "післядія",
                "речовина": "невідома",
                "місяців_до_сівби": None,
                "рівень": "невідомо",
                "відсоток": None,
                "джерело": "Небо ЗХ-001…003",
                "що": f"{культура}: післядію неможливо виключити — бракує даних ({', '.join(відсутні_дані[:4])})",
            })

        why_id = f"why_rot_{рік_плану}_{РП.основа(культура) or культура}"
        prot_fact = memory.факт("protection.applications")
        soil_fact = memory.факт("soil.ph_h2o")
        факти_чому: list[dict[str, Any]] = []
        if prot_fact is not None:
            факти_чому.append({
                "atom_key": "protection.applications",
                "date_event": prot_fact.date_event,
                "date_known": prot_fact.date_known,
                "source_ref": prot_fact.source_ref,
                "matched_applications": [
                    {
                        "season": sp.get("season"),
                        "product": sp.get("product"),
                        "ai_id": str(sp.get("ai_id")),
                        "date_event": sp.get("date_event"),
                        "months_to_sowing": sp.get("months_to_sowing"),
                    }
                    for sp in спрацювали_події
                ],
            })
        if soil_fact is not None:
            факти_чому.append({
                "atom_key": "soil.ph_h2o",
                "value": soil_fact.value,
                "unit": soil_fact.unit,
                "date_event": soil_fact.date_event,
                "date_known": soil_fact.date_known,
                "source_ref": soil_fact.source_ref,
            })

        # Мірило звичайного року для культури-кандидата (тим самим шляхом погоди, що й розбір) та кислотність за % втрати
        мірило_норм_т_га: float | None = None
        мірило_норм_причина: str | None = None
        к_мір = "Кукурудза на зерно" if (культура == "Кукурудза" and МІР.є_таблиця("Кукурудза на зерно")) else культура
        if МІР.є_таблиця(к_мір):
            r_норм_raw = None
            if memory.daily_weather_for_core:
                p_map = {k: v.get("P") for k, v in memory.daily_weather_for_core.items() if isinstance(v, dict)}
                дощ_інф = ПОГ.дощ_для_мірила(p_map, к_мір, int(memory.season)) if p_map else None
                if дощ_інф:
                    r_норм_raw = дощ_інф.get("дощ_норми_мм")
            if not isinstance(r_норм_raw, (int, float)) or float(r_норм_raw) <= 0:
                r_норм_raw = (memory.weather_summary or {}).get("normal_rain_mm")
            if isinstance(r_норм_raw, (int, float)) and float(r_норм_raw) > 0:
                r_норм = float(r_норм_raw)
                зони_мірила = memory.soil_zones or None
                if not зони_мірила:
                    ph_f = memory.факт("soil.ph_h2o")
                    if ph_f is not None:
                        зони_мірила = [{"зона": 1, "площа_га": float(memory.area_ha or 1.0), "pH_водний": float(ph_f.value)}]
                таб_м = МІР.мірило_таблиці(к_мір, r_норм, r_норм, зони=зони_мірила)
                ц_норм = (таб_м.get("мірило_звичайного_року") or {}).get("центр")
                мірило_норм_т_га = round(float(ц_норм), 2) if ц_норм is not None else None
            else:
                мірило_норм_причина = "не з'ясовано: бракує нормальних опадів для мірила"
                if мірило_норм_причина not in відсутні_дані:
                    відсутні_дані.append(мірило_норм_причина)
            ph_f = memory.факт("soil.ph_h2o")
            if ph_f is not None:
                частка_кисл = МІР.частка_кислотності(к_мір, float(ph_f.value))
                if частка_кисл < 1.0 and not any(s.get("код") == "кислотність" for s in сит_живі):
                    втрата_кисл = round((1.0 - частка_кисл) * 100.0, 1)
                    # Рівень лише за величиною втрати проти порогів рівноцінності (1% / 2,5% / 10%), а не ЖВ-001
                    if втрата_кисл >= 1.0:
                        if втрата_кисл > 10.0:
                            рів_кисл = "критичний"
                        elif втрата_кисл >= 2.5:
                            рів_кисл = "високий"
                        else:
                            рів_кисл = "помірний"
                        сит_живі.append({
                            "код": "кислотність",
                            "назва": f"Кислий ґрунт (pH {float(ph_f.value):.1f}) знижує врожай {культура.lower()}".replace(".", ","),
                            "відсоток": втрата_кисл,
                            "рівень": рів_кисл,
                            "крок_адресат": "живлення",
                            "джерело": "app/core/лічильник_ядра/мірило.py (градуювання за втратою %)",
                        })
                        рівень_живий = РП.найвищий(сит_живі)
                        _ord_l = {"немає": 0, "помірний": 1, "високий": 2, "критичний": 3, "заборона": 4, "невідомо": 0}
                        if _ord_l.get(рів_кисл, 0) > _ord_l.get(рівень_адаптера, 0):
                            рівень_адаптера = рів_кисл
            if додаткові_сигнали.get("ЖВ-001") == "так":
                додаткові_сигнали["сигнал_живленню_вапно"] = "потрібне вапнування (передано в крок «Живлення»)"

        why_граф[why_id] = {
            "висновок": f"{культура} ({рік_плану}): ворота післядії — «{ворота_людські}», сівозміна — «{рівень_живий}»",
            "рівень_твердості": "hard",
            "факти": факти_чому,
            "тверді_правила_й_джерела": посилання_джерел or ["app/core/довідники/післядія_гербіцидів.json", "app/core/ротація_поля.py"],
            "оцінка_ШІ_не_перевірено": False,
            "чого_бракує": відсутні_дані,
        }

        культури_вихід[культура] = {
            "культура": культура,
            "рік_плану": рік_плану,
            "дата_сівби_кандидата": дата_сівби,
            "ворота": ворота_людські,
            "gate_code": найгірші_ворота,
            "механізми_післядії": {
                mid: {
                    "state": вироки_післядії[mid]["state"],
                    "state_uk": вироки_післядії[mid]["state_uk"],
                    "conditional_state": вироки_післядії[mid].get("conditional_state"),
                    "gate_state": вироки_післядії[mid]["gate_state"],
                    "missing": вироки_післядії[mid]["missing"],
                }
                for mid in вироки_післядії
            },
            "додаткові_механізми_ротації": додаткові_сигнали,
            "мірило_звичайного_року_т_га": мірило_норм_т_га,
            "мірило_звичайного_року_причина": мірило_норм_причина,
            "сівозміна_живого_модуля": {
                "рівень": рівень_живий,
                "факти": ф,
                "ситуації": сит_живі,
            },
            "для_ротації_господарства": {
                "рівень": рівень_адаптера,
                "ситуації": ситуації_адаптера,
            },
            "why_id": why_id,
        }

    return {
        "profile": "ротація",
        "organization_id": memory.organization_id,
        "field_id": memory.field_id,
        "field_name": memory.field_name,
        "season": рік_плану,
        "page": {
            "поле": memory.field_name,
            "рік_плану": рік_плану,
            "культури": культури_вихід,
        },
        "why": why_граф,
        "snapshot_sha256": небо.snapshot_sha256,
        "code_version": ВЕРСІЯ_МОДУЛЯ,
        "as_of_date": memory.as_of_date,
        "memory_revision": memory.memory_revision,
    }


def підставити_ворота_у_дані_господарства(
    дані_планування: dict[str, Any],
    пам_яті_полів: dict[str, ПМ.FieldMemoryView],
    sky: СМ.ЗібранеНебо | None = None,
) -> dict[str, Any]:
    """Збагачує вхідний словник `дані` живого модуля `app.core.ротація_господарства`
    воротами післядії `ЗХ-001…003` без жодної правки `ротація_господарства.py`."""
    небо = sky or СМ.завантажити_небо_типове()
    рік = int(дані_планування["рік"])
    копія = copy.deepcopy(дані_планування)
    культури_госп = list((копія.get("farm") or {}).get("культури_останні_5_років") or ТИПОВІ_КУЛЬТУРИ_КАНДИДАТИ)

    for f_row in копія.get("fields") or []:
        ключ = str(f_row.get("ключ") or f_row.get("поле") or "")
        mem = пам_яті_полів.get(ключ)
        if mem is None:
            continue
        кандидати = list(set(культури_госп) | set((f_row.get("культури") or {}).keys()))
        звіт_воріт = оцінити_ворота_сівозміни(
            mem,
            небо,
            target_season=рік,
            candidate_crops=кандидати,
        )
        f_kult = f_row.setdefault("культури", {})
        for к_назва, к_інф in звіт_воріт["page"]["культури"].items():
            к_запис = f_kult.setdefault(к_назва, {})
            к_запис["ротація"] = к_інф["для_ротації_господарства"]
    return копія
