# -*- coding: utf-8 -*-
"""C2.1 + Хвиля 3А (`S1 Ротація`): Профіль мозку «ротація_варіанти» за Контрактом v5 поверх `ротація_господарства.py` та `небо_ротації.py`.

Не переписує математику `ротація_господарства.py` — інтегрує її у спільний `ПланКонтекстПоля`:
  • публікує стики `crop_plan`, `soil_moisture_profile`, `nitrogen_and_fertility`, `residue_and_tillage_state`, `phytosanitary_state`;
  • будує канонічні Радар 1 (8 осей + 14 підкласів ШО) та Радар 2 (7 осей);
  • обробляє зворотні `СигналПерегляду` (напр. `S4 Захист -> S1 Ротація` при фізико-хімічній післядії `ЗАБОРОНЕНО` або критичному ґрунтовому інокулюмі)
    і генерує 2–3 сумісні альтернативи через `запропонувати_альтернативи_за_сигналом`.
"""
from __future__ import annotations

import copy
import datetime
import statistics
from typing import Any

from app.core import кабінет as КАБ
from app.core import контракт_розвязувача as КР
from app.core import ротація_господарства as РГ
from app.core import ротація_поля as РП
from app.core.лічильник_ядра import мірило as МІР
from app.core.мозок import контекст_плану as КП
from app.core.мозок import небо_ротації as НР
from app.core.мозок import пам_ять as ПМ
from app.core.мозок import правила_власника as ПВ
from app.core.мозок import профілі_культур as ПК
from app.core.мозок import радари_етапів as РЕ
from app.core.мозок import розвязувач_база as РБ
from app.core.мозок import ротація_ворота as РВ

ВЕРСІЯ_МОДУЛЯ = "ротація_варіанти/3.2-v5"

_КЕШ_ДОБОРУ_РГ: dict[str, tuple[list[dict[str, Any]], Any]] = {}


def _культура_для_мірила(культура: str) -> str:
    if МІР.є_таблиця(культура):
        return культура
    префікс = str(культура or "").strip().lower() + " "
    for к_таб in (МІР.таблиці().get("культури") or {}):
        if str(к_таб).lower().startswith(префікс):
            return str(к_таб)
    return культура


def _типові_культури_варіантів() -> tuple[str, ...]:
    вихід = list(РВ.ТИПОВІ_КУЛЬТУРИ_КАНДИДАТИ)
    for к in ПВ.КУЛЬТУРА_ДО_ПРАВИЛА_ЦІНИ:
        if к not in вихід and МІР.є_таблиця(к) and not any(str(к).startswith(str(існ) + " ") for існ in вихід):
            вихід.append(к)
    return tuple(вихід)


def _побудувати_опори_врожаю_культур(
    memory: ПМ.FieldMemoryView,
    культури: list[str],
) -> dict[str, dict[str, Any]]:
    """Формує `поле['культури'][к]['погода']` для розрахунку виручки в `РГ.урожай` тим самим канонічним шляхом,
    що й `розбір.py`: власна медіана сезонів поля (якщо культура росла на полі) або `мірило_таблиці` за ґрунтом і опадами."""
    власні_за_к: dict[str, list[float]] = {}
    урожаї = memory.yield_history or {}
    for yr, cr in (memory.crop_history or {}).items():
        if not cr:
            continue
        y_rec = урожаї.get(yr)
        yv = (
            (y_rec.get("урожай_т_га") if y_rec.get("урожай_т_га") is not None else y_rec.get("yield_t_ha"))
            if isinstance(y_rec, dict)
            else y_rec
        )
        if isinstance(yv, (int, float)) and not isinstance(yv, bool) and float(yv) > 0:
            for cand in культури:
                if НР._збіг_культури(str(cr), str(cand)):
                    власні_за_к.setdefault(cand, []).append(float(yv))

    wx_sum = getattr(memory, "weather_summary", None) or {}
    r_norm = wx_sum.get("normal_rain_mm") if isinstance(wx_sum, dict) else None
    вихід: dict[str, dict[str, Any]] = {}
    for cand in культури:
        if cand in власні_за_к:
            med = round(float(statistics.median(власні_за_к[cand])), 2)
            вихід[cand] = {
                "погода": {
                    "очікуване_т_га": med,
                    "джерело": "медіана власних сезонів поля",
                    "сезонів": len(власні_за_к[cand]),
                }
            }
            continue
        к_мір = _культура_для_мірила(cand)
        if МІР.є_таблиця(к_мір):
            т_мір = МІР.таблиці()["культури"][к_мір]
            r_op = (
                float(r_norm)
                if isinstance(r_norm, (int, float)) and float(r_norm) > 0
                else float(т_мір["дощ_мм"][len(т_мір["дощ_мм"]) // 2])
            )
            таб = МІР.мірило_таблиці(к_мір, r_op, r_op, зони=memory.soil_zones or None)
            y_bench = (таб.get("мірило_звичайного_року") or {}).get("центр")
            if isinstance(y_bench, (int, float)) and float(y_bench) > 0:
                вихід[cand] = {
                    "погода": {
                        "очікуване_т_га": round(float(y_bench), 2),
                        "джерело": f"мірило поля ({к_мір})",
                        "сезонів": 0,
                    }
                }
    return вихід


def _виручка_сезону_зі_стисло(ст: dict[str, Any], рік_плану: int) -> float | None:
    """Читає виручку першого планового сезону (`рік_плану`) зі структури `РГ.стисло(варіант)`."""
    вир_за_роками = ст.get("виручка")
    if isinstance(вир_за_роками, dict):
        блок = вир_за_роками.get(str(рік_плану)) or вир_за_роками.get(рік_плану)
        if isinstance(блок, dict) and isinstance(блок.get("грн"), (int, float)):
            return float(блок["грн"])
    if isinstance(ст.get("виручка_грн"), (int, float)):
        return float(ст["виручка_грн"])
    return None


def _дані_строків() -> dict[str, Any]:
    import json
    import pathlib
    шлях = pathlib.Path(__file__).resolve().parent / "дані" / "строки_сівби_і_ознаки.json"
    return json.loads(шлях.read_text(encoding="utf-8"))


def _господарі_білої_гнилі_з_неба() -> list[str]:
    """Витягує перелік культур-господарів білої гнилі (за назвою ШО з Неба) з реальних `sho_cards` Неба ротації (W0 P0-10)."""
    небо = НР.завантажити_небо()
    best_hosts: list[str] = []
    # 1. Пріоритет: картки `sho_cards` (401 картка Неба ротації)
    cards = небо.get("sho_cards") or небо.get("картки") or []
    if isinstance(cards, dict):
        cards = list(cards.values())
    for card in cards:
        if not isinstance(card, dict) or card.get("тип") != "хвороба":
            continue
        nm = f"{card.get('назва', '')} {card.get('латина', '')}".lower()
        surv = str(card.get("група_виживання") or card.get("спосіб_виживання") or "").lower()
        hosts = [str(h) for h in (card.get("хазяї_культури") or card.get("хазяї") or []) if h]
        if any(оз in nm for оз in _дані_строків().get("біла_гниль_ознаки", [])) and hosts:
            if len(hosts) > len(best_hosts):
                best_hosts = hosts
        elif not best_hosts and ("ґрунт" in surv or "склероц" in surv) and len(hosts) >= 3:
            best_hosts = hosts
    if best_hosts:
        return sorted(set(best_hosts))
    # 2. Резерв: кластери спільних хвороб із `cluster_definitions`
    for cl in (небо.get("cluster_definitions") or {}).values():
        if isinstance(cl, dict) and ("біла гниль" in str(cl).lower() or "склеротин" in str(cl).lower()):
            ch = [str(h) for h in (cl.get("культури") or cl.get("хазяї") or []) if h]
            if ch:
                return sorted(set(ch))
    return []


def _ключ_кешу_добору(
    *,
    field_id: str,
    target_season: int,
    crop_history: dict[Any, Any],
    yield_history: dict[Any, Any],
    farm_prices: dict[Any, Any],
    cultures: list[str],
    limits: dict[str, Any],
    exclude_crops: list[str],
    force_crop: Any,
    параметри: dict[str, Any],
    стратегії: Any,
    area_ha: float,
    target_variants: int = 3,
) -> str:
    # Не залежить від сценарію погоди чи пресета ранжування — сталий для однієї конфігурації полів/меж/цін
    return КП.стабільний_sha256(
        {
            "fid": str(field_id),
            "ts": int(target_season),
            "ch": sorted((str(k), str(v)) for k, v in (crop_history or {}).items()),
            "yh": sorted(
                (
                    str(k),
                    (v.get("урожай_т_га") if v.get("урожай_т_га") is not None else v.get("yield_t_ha"))
                    if isinstance(v, dict)
                    else v,
                )
                for k, v in (yield_history or {}).items()
            ),
            "fp": sorted((str(k), v) for k, v in (farm_prices or {}).items()),
            "cul": sorted(str(c) for c in cultures),
            "lim": sorted((str(k), list(v)) for k, v in (limits or {}).items()),
            "ex": sorted(str(e) for e in (exclude_crops or [])),
            "fc": str(force_crop or ""),
            "par": параметри or {},
            "str": стратегії,
            "ha": round(float(area_ha or 0.0), 2),
            "tv": max(3, min(12, int(target_variants or 3))),
        },
        length=24,
    )


def _добір_рг_з_кешу(
    кт: dict[str, Any],
    *,
    cache_key: str,
    стратегії: Any = None,
    force_crop: Any = None,
    target_variants: int = 3,
) -> tuple[list[dict[str, Any]], Any]:
    target_n = max(3, min(12, int(target_variants or 3)))
    hit = _КЕШ_ДОБОРУ_РГ.get(cache_key)
    if hit is not None:
        return copy.deepcopy(hit[0]), copy.deepcopy(hit[1])
    пул: dict[Any, Any] = {}
    вв, наступна, _ = РГ.добір(кт, стратегії=стратегії, пул=пул)

    # Для одного поля всі стратегії `РГ.добір` можуть обрати одну й ту саму першу культуру (`рік_плану`).
    # Спочатку залишаємо по 1 найкращому варіанту на кожну культуру першого року плану, а далі добудовуємо
    # до 3 змістовно різних варіантів за матрицею `РГ.картка_поля` + `РГ.розрахувати` (без 3-річної монокультури).
    if len(кт.get("поля") or []) == 1 and not force_crop and вв:
        fid = кт["поля"][0]["ключ"]
        рік_п = int(кт["рік"])
        унік_вв: list[dict[str, Any]] = []
        вже_к1: set[Any] = set()
        for в_існ in вв:
            к1 = (в_існ.get("культури") or {}).get(fid, {}).get(рік_п)
            к_роки_існ = list(((в_існ.get("культури") or {}).get(fid) or {}).values())
            моно_3р_існ = len(кт.get("культури") or []) >= 2 and len(к_роки_існ) >= 3 and len(set(к_роки_існ)) == 1
            if к1 not in вже_к1 and not моно_3р_існ:
                унік_вв.append(в_існ)
                вже_к1.add(к1)
        if унік_вв:
            вв = унік_вв

        if len(вв) < target_n:
            кп = РГ.картка_поля(кт, вв[0], fid)
            рядки_р = (кп.get("роки") or {}).get(str(рік_п)) or []
            допустимі_р = [
                р for р in рядки_р
                if р.get("культура") not in вже_к1
                and not р.get("не_пропонується")
                and р.get("ризик") not in ("критичний", "заборона")
            ]
            # Пріоритет: спершу культури з відомою ціною (ВЛ-ЦІНА-* або ціна господарства) та нижчим ризиком ротації
            допустимі_р.sort(
                key=lambda р: (
                    0 if isinstance(р.get("грн_га"), (int, float)) and р["грн_га"] > 0 else 1,
                    РГ.РАНГ.get(р.get("ризик"), 1),
                    -float(р.get("грн_га") or 0.0),
                )
            )

            for р_канд in допустимі_р:
                if len(вв) >= target_n:
                    break
                c_alt = str(р_канд["культура"])
                кт_pin = dict(кт)
                кт_pin["поля"] = [dict(кт["поля"][0], посіяно=c_alt, сівба_стан="посіяно")] + list(кт["поля"][1:])
                задум_альт = (
                    (РГ._стратегія("максимальна_виручка") or РГ.СТРАТЕГІЇ[0])
                    if р_канд.get("ризик") in ("помірний", "високий")
                    else РГ.СТРАТЕГІЇ[0]
                )
                в_сир = РГ.розрахувати(
                    кт_pin,
                    задум_альт,
                    ід=f"варіант_{len(вв) + 1}_{c_alt}",
                    назва=f"Варіант {len(вв) + 1} · {c_alt} ({рік_п})",
                )
                в_сир["позначки"][fid][рік_п] = РГ.ЗАПРОПОНОВАНО
                в_оц = РГ.оцінити(кт, в_сир)
                к_роки = list(((в_оц.get("культури") or {}).get(fid) or {}).values())
                є_моно_3р = len(кт.get("культури") or []) >= 2 and len(к_роки) >= 3 and len(set(к_роки)) == 1
                if (в_оц.get("допустимість") or {}).get("стан") != РГ.НЕВИРІШЕНО and not є_моно_3р:
                    вв.append(в_оц)
                    вже_к1.add(c_alt)

        if len(вв) > 1:
            РГ.оцінити_набір(вв)

    if len(_КЕШ_ДОБОРУ_РГ) >= 2048:
        _КЕШ_ДОБОРУ_РГ.clear()
    _КЕШ_ДОБОРУ_РГ[cache_key] = (copy.deepcopy(вв), copy.deepcopy(наступна))
    return вв, наступна


def _стан_року_з_неба(стан_у_часі: Any, рік: int) -> dict[str, Any]:
    if isinstance(стан_у_часі, dict):
        return стан_у_часі.get(рік) or стан_у_часі.get(str(рік)) or {}
    if isinstance(стан_у_часі, list):
        for item in стан_у_часі:
            if isinstance(item, dict) and str(item.get("рік")) == str(рік):
                return item
    return {}


def _витягти_ph_поля(mem: ПМ.FieldMemoryView) -> float | None:
    ph_rec = mem.факт("soil.ph_h2o") if hasattr(mem, "факт") else None
    if ph_rec is not None and isinstance(ph_rec.value, (int, float)):
        return float(ph_rec.value)
    if mem.soil_zones:
        phs: list[float] = []
        for z in mem.soil_zones:
            raw_v = z.get("pH_H2O") if z.get("pH_H2O") is not None else (z.get("pH") if z.get("pH") is not None else z.get("ph"))
            if isinstance(raw_v, (int, float)):
                phs.append(float(raw_v))
        if phs:
            return sum(phs) / len(phs)
    return None


def _витягти_ор_поля(mem: ПМ.FieldMemoryView) -> float | None:
    om_rec = mem.факт("soil.om_pct") if hasattr(mem, "факт") else None
    if om_rec is not None and isinstance(om_rec.value, (int, float)):
        return float(om_rec.value)
    if mem.soil_zones:
        oms = [float(z["OM"]) for z in mem.soil_zones if isinstance(z.get("OM"), (int, float))]
        if oms:
            return round(sum(oms) / len(oms), 2)
    return None


def _місяців_до_сівби_культури(ev_yr: int | None, date_event: Any, рік_плану: int, культура_плану: str | None = None) -> int | None:
    """Точний розрахунок місяців між внесенням ЗЗР і сівбою цільової культури (W0 P0-10): озимі сіють восени року `рік_плану - 1`, ярі — навесні `рік_плану`."""
    app_yr = ev_yr
    app_mo = 5  # типове весняне внесення, якщо точна дата відсутня
    if isinstance(date_event, str) and len(date_event) >= 7 and date_event[:4].isdigit() and date_event[5:7].isdigit():
        app_yr = int(date_event[:4])
        app_mo = max(1, min(12, int(date_event[5:7])))
    if not isinstance(app_yr, int):
        return None
    # Строки сівби — з даних (`дані/строки_сівби_і_ознаки.json`), не з коду.
    кл = str(культура_плану or "").lower()
    дані = _дані_строків()
    правило = дані.get("строк_за_замовчуванням", {"рік": 0, "міс": 5})
    for р in дані.get("строки_сівби", []):
        if all(x in кл for x in р.get("є", [])) and not any(x in кл for x in р.get("ні", [])):
            правило = р
            break
    sow_yr, sow_mo = рік_плану + int(правило["рік"]), int(правило["міс"])
    diff = (sow_yr - app_yr) * 12 + (sow_mo - app_mo)
    return max(0, diff)


def _витягти_журнал_ззр(mem: ПМ.FieldMemoryView, рік_плану: int, культура_плану: str | None = None) -> list[dict[str, Any]] | None:
    prot_atom = mem.atoms.get("protection.applications")
    if not prot_atom or not isinstance(prot_atom.value, list):
        return None
    as_of = str(getattr(mem, "as_of_date", "") or "")
    записи: list[dict[str, Any]] = []
    for ev in prot_atom.value:
        if not isinstance(ev, dict):
            continue
        d_kn = str(ev.get("date_known") or "")
        if as_of and d_kn and d_kn > as_of:
            continue
        ai = ev.get("ai_id")
        ai_str = ai if isinstance(ai, str) else ""
        ev_yr = ev.get("season")
        months_elapsed = _місяців_до_сівби_культури(ev_yr if isinstance(ev_yr, int) else None, ev.get("date_event"), рік_плану, культура_плану)
        записи.append({
            "речовина": ai_str,
            "препарат": ev.get("product"),
            "hrac_group": ev.get("hrac_group"),
            "сезон": ev_yr,
            "дата_події": ev.get("date_event"),
            "місяців_до_сівби": months_elapsed,
        })
    return записи or None


class РотаціяРозвязувач(РБ.БазовийРозвязувач):
    назва_профілю = "ротація_варіанти"
    етап_ід: КП.StageId = "ротація"
    версія_правил = f"{ВЕРСІЯ_МОДУЛЯ}+{РГ.ВЕРСІЯ}"
    читаю_з = ("phytosanitary_state", "harvest_and_release_window")
    публікую_в_контекст = (
        "crop_plan",
        "soil_moisture_profile",
        "nitrogen_and_fertility",
        "residue_and_tillage_state",
        "phytosanitary_state",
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
        if cross_ctx and "ротація" in cross_ctx.applied_patches:
            patch.update(cross_ctx.applied_patches["ротація"])
        if isinstance(kwargs.get("constraint_patch"), dict):
            patch.update(kwargs["constraint_patch"])

        excl_raw = [str(c) for c in (patch.get("exclude_crops") or []) if c]
        force_crop = patch.get("force_crop")
        реєстр_правил = (
            kwargs.get("реєстр_правил")
            if isinstance(kwargs.get("реєстр_правил"), ПВ.РеєстрПравилВласника)
            else ПВ.РеєстрПравилВласника.завантажити_типові()
        )
        провенанс_цін: dict[str, dict[str, Any]] = {}

        дані = kwargs.get("дані_планування")
        стан = dict(kwargs.get("стан") or {})
        if not дані:
            історія = memory.crop_history or {}
            урожаї = memory.yield_history or {}
            сезони = [
                {
                    "рік": int(yr),
                    "культура": crop,
                    "урожай_т_га": (
                        (урожаї.get(yr) or {}).get("урожай_т_га")
                        if (урожаї.get(yr) or {}).get("урожай_т_га") is not None
                        else (урожаї.get(yr) or {}).get("yield_t_ha")
                    )
                    if isinstance(урожаї.get(yr), dict)
                    else None,
                }
                for yr, crop in sorted(історія.items())
                if crop
            ]
            сирі_ціни = dict(kwargs.get("ціни") or memory.farm_prices or {})
            for fr in (kwargs.get("farm_resources") or []):
                if not isinstance(fr, dict) or str(fr.get("kind") or "").strip().lower() != "product":
                    continue
                nm_p = str(fr.get("name") or "").strip()
                raw_p = fr.get("price_uah") if fr.get("price_uah") is not None else fr.get("price")
                if nm_p and isinstance(raw_p, (int, float)) and not isinstance(raw_p, bool) and float(raw_p) > 0:
                    norm_p = ПМ.нормалізувати_культуру(nm_p) or nm_p
                    if fr.get("organization_id") or norm_p not in сирі_ціни:
                        сирі_ціни[norm_p] = float(raw_p)
                    if fr.get("organization_id") or nm_p not in сирі_ціни:
                        сирі_ціни[nm_p] = float(raw_p)
            звичні = dict(kwargs.get("звичний_ц_га") or {})
            базові_культури = list(kwargs.get("культури") or _типові_культури_варіантів())
            культури_5 = [
                c for c in базові_культури
                if not any(НР._збіг_культури(c, ex) for ex in excl_raw)
            ]
            if force_crop and not any(НР._збіг_культури(c, force_crop) for c in культури_5):
                культури_5.insert(0, str(force_crop))
            if not культури_5:
                культури_5 = базові_культури

            ціни: dict[str, float] = {}
            for c_cand in культури_5:
                ц_інфо = реєстр_правил.ціна_культури(c_cand, сирі_ціни)
                провенанс_цін[c_cand] = ц_інфо
                if isinstance(ц_інфо.get("ціна_грн_т"), (int, float)) and float(ц_інфо["ціна_грн_т"]) > 0:
                    ціни[c_cand] = float(ц_інфо["ціна_грн_т"])
            for k_extra, v_extra in сирі_ціни.items():
                if k_extra not in ціни and isinstance(v_extra, (int, float)) and float(v_extra) > 0:
                    ціни[k_extra] = float(v_extra)

            опори_врожаю = _побудувати_опори_врожаю_культур(memory, культури_5)
            area_ha = float(memory.area_ha) if (isinstance(memory.area_ha, (int, float)) and float(memory.area_ha) > 0) else None
            дані = {
                "рік": рік_плану,
                "farm": {
                    "культури_останні_5_років": культури_5,
                    "звичний_урожай_ц_га": звичні,
                    "ціни_продукції_грн_т": ціни,
                },
                "fields": [
                    {
                        "ключ": memory.field_id,
                        "поле": memory.field_name,
                        "площа_га": area_ha or 0.0,
                        "площа_з": "контур" if (area_ha is not None and area_ha > 0) else None,
                        "аналіз_ґрунту": bool(memory.soil_zones),
                        "журнал_операцій": bool(memory.atoms.get("operations.journal_present") and memory.atoms["operations.journal_present"].value),
                        "сезони": сезони,
                        "культури": опори_врожаю,
                    }
                ],
            }
        else:
            ціни = dict(((дані.get("farm") or {}).get("ціни_продукції_грн_т")) or {})

        параметри = kwargs.get("параметри") if kwargs.get("параметри") else КАБ.параметри(None, None, РП.ПРАВИЛО)
        відмічені = kwargs.get("відмічені")
        кт = РГ.контекст(дані, параметри, стан=стан, відмічені=відмічені)
        # На одному полі частка будь-якої культури = 100 % цього поля, тому портфельні межі господарства (10–37,5 %)
        # не повинні штучно блокувати культури-кандидати (портфельні частки застосовуються на рівні господарства).
        if len(кт.get("поля") or []) == 1:
            for c_lim in ((кт.get("межі") or {}).get("культури") or {}).values():
                if isinstance(c_lim, dict):
                    c_lim["частка"] = 1.0
            if isinstance((кт.get("межі") or {}).get("господарі_білої_гнилі"), dict):
                кт["межі"]["господарі_білої_гнилі"]["частка"] = 1.0
            for k_top, v_top in list(кт.items()):
                if isinstance(k_top, str) and k_top.startswith("межа_") and isinstance(v_top, (int, float)):
                    кт[k_top] = 100.0

        сцен = str(kwargs.get("сценарій_погоди") or (cross_ctx.weather_scenario if cross_ctx else "нормальний"))
        return {
            "memory": memory,
            "cross_ctx": cross_ctx,
            "реєстр_правил": реєстр_правил,
            "провенанс_цін": провенанс_цін,
            "ціни_дієві": dict(кт.get("ціни") or ціни),
            "рік_плану": рік_плану,
            "кт": кт,
            "культури_список": (дані.get("farm") or {}).get("культури_останні_5_років") or list(_типові_культури_варіантів()),
            "параметри_вх": параметри,
            "стратегії": kwargs.get("стратегії"),
            "сценарій_погоди": сцен,
            "журнал_ззр": kwargs.get("журнал_ззр"),
            "constraint_patch": patch,
            "area_limits": patch.get("area_limits") or kwargs.get("area_limits") or {},
            "force_crop": force_crop,
            "exclude_crops": excl_raw,
            "avoid_taproot_on_compacted": bool(patch.get("avoid_taproot_on_compacted")),
            "ph_carryover_flag": patch.get("ph_carryover_flag"),
            "ph_adjusted_carryover_months": patch.get("ph_adjusted_carryover_months"),
            "snapshot_sha256": kwargs.get("snapshot_sha256", ""),
        }

    def визначити_потреби(self, ctx: dict[str, Any]) -> list[dict[str, Any]]:
        кт = ctx["кт"]
        return [
            КР.потреба(
                ід="rot_plan_3y",
                що=f"Сформувати 3-річну сівозміну ({', '.join(str(y) for y in кт['роки_плану'])})",
                стан=КР.ОБҐРУНТОВАНО,
                підстава="ПЛ-112 / DEC-136..138: підбір сівозміни на рік плану + 2 наступні",
                джерела=["app/core/ротація_господарства.py"],
            )
        ]

    def перевірити_ворота(self, ctx: dict[str, Any], потреби: list[dict[str, Any]]) -> dict[str, Any]:
        кт = ctx["кт"]
        if not кт.get("поля") or not кт.get("культури"):
            return КР.ворота(КР.НЕ_ДОВЕДЕНО, "Недостатньо полів або культур для підбору сівозміни", "ротація_господарства")
        mem: ПМ.FieldMemoryView = ctx["memory"]
        if not mem.crop_history:
            return КР.ворота(
                КР.НЕ_ДОВЕДЕНО,
                "Історія культур поля відсутня (0 років) — попередній підбір сівозміни потребує підтвердження історії",
                "ротація_варіанти",
            )
        return КР.ворота(КР.ДОПУСТИМО, "Дані для підбору сівозміни наявні", "ротація_господарства")

    def оцінити_осі_та_варіанти(
        self,
        ctx: dict[str, Any],
        потреби: list[dict[str, Any]],
        ворота: dict[str, Any],
    ) -> list[dict[str, Any]]:
        if ворота["стан"] == КР.НЕПРИДАТНО or not ctx["кт"].get("поля"):
            return []
        кт = ctx["кт"]
        mem: ПМ.FieldMemoryView = ctx["memory"]
        рік_плану_int = int(ctx["рік_плану"])
        area_ha = float(mem.area_ha) if (isinstance(mem.area_ha, (int, float)) and float(mem.area_ha) > 0) else 0.0
        # Показуємо до 3 варіантів за замовчуванням; для портфельного оптимізатора дозволяємо ширший пул (до 6)
        max_vars = int((ctx.get("constraint_patch") or {}).get("max_variants") or ctx.get("max_variants") or 3)
        cache_key = _ключ_кешу_добору(
            field_id=mem.field_id,
            target_season=рік_плану_int,
            crop_history=mem.crop_history or {},
            yield_history=mem.yield_history or {},
            farm_prices=ctx.get("ціни_дієві") or mem.farm_prices or {},
            cultures=list(ctx.get("культури_список") or []),
            limits=dict(ctx.get("area_limits") or {}),
            exclude_crops=list(ctx.get("exclude_crops") or []),
            force_crop=ctx.get("force_crop"),
            параметри=dict(ctx.get("параметри_вх") or {}),
            стратегії=ctx.get("стратегії"),
            area_ha=area_ha,
            target_variants=max_vars,
        )
        вв, наступна = _добір_рг_з_кешу(
            кт,
            cache_key=cache_key,
            стратегії=ctx.get("стратегії"),
            force_crop=ctx.get("force_crop"),
            target_variants=max_vars,
        )
        рівень_д = КР.рівень_даних_поля(
            журнал=bool(mem.atoms.get("operations.journal_present") and mem.atoms["operations.journal_present"].value),
            урожай=bool(mem.yield_history),
            історія=bool(mem.crop_history),
            аналіз=bool(mem.soil_zones),
        )
        макс_виручка_варіантів = max(
            (float(_виручка_сезону_зі_стисло(РГ.стисло(в), рік_плану_int) or 0.0) for в in вв[:3]),
            default=0.0,
        )
        ост_рік = max(mem.crop_history) if mem.crop_history else None
        попередник = mem.crop_history.get(ост_рік) if ост_рік is not None else None
        ph_поля = _витягти_ph_поля(mem)
        ор_поля = _витягти_ор_поля(mem)
        журнал_ззр = ctx.get("журнал_ззр") if ctx.get("журнал_ззр") is not None else _витягти_журнал_ззр(mem, рік_плану_int)
        сценарій_погоди = str(ctx.get("сценарій_погоди") or "нормальний")
        force_crop = ctx.get("force_crop")

        вихід: list[dict[str, Any]] = []
        from app.core.мозок import календар_вікон as _КВ
        ref_date = _КВ.ефективна_дата_сьогодні(getattr(mem, "as_of_date", None)).isoformat()
        is_peat = ор_поля is not None and float(ор_поля) >= 15.0
        вв_зріз = вв[:max(3, min(12, max_vars))]
        for idx_v, в in enumerate(вв_зріз):
            ст = РГ.стисло(в)
            доп = в.get("допустимість") or {}
            дії = [
                {"тип": "сівозміна", "поле": fid, "культури": dict(crops_by_yr) if isinstance(crops_by_yr, dict) else list(crops_by_yr)}
                for fid, crops_by_yr in (в.get("культури") or {}).items()
            ]
            культура_плану = None
            планові_к: dict[int, str] = {}
            if дії:
                raw_к = дії[0].get("культури")
                if isinstance(raw_к, dict):
                    планові_к = {int(k): v for k, v in raw_к.items() if str(k).isdigit() and v}
                elif isinstance(raw_к, list):
                    for idx_y, yr_val in enumerate(кт["роки_плану"]):
                        if idx_y < len(raw_к) and raw_к[idx_y]:
                            планові_к[int(yr_val)] = raw_к[idx_y]
                if force_crop and idx_v == 0:
                    планові_к[рік_плану_int] = str(force_crop)
                    дії[0]["культури"] = {str(k): v for k, v in планові_к.items()}
                культура_плану = планові_к.get(рік_плану_int)

            журнал_варіанта = ctx.get("журнал_ззр") if ctx.get("журнал_ззр") is not None else _витягти_журнал_ззр(mem, рік_плану_int, культура_плану)
            небо_оц = НР.оцінити_ризики_неба(
                культура=культура_плану,
                попередник=попередник,
                історія=mem.crop_history or {},
                рік_плану=рік_плану_int,
                ph_ґрунту=ph_поля,
                ор_відс=ор_поля,
                журнал_ззр=журнал_варіанта,
                сценарій_погоди=сценарій_погоди,
                роки_плану=кт["роки_плану"],
                планові_культури=планові_к,
            )
            вир_сезону = _виручка_сезону_зі_стисло(ст, рік_плану_int)
            # Якщо force_crop замінив культуру 1-го року без перерахунку РГ — беремо виручку прямо з РГ.виручка
            if force_crop and idx_v == 0 and культура_плану and кт.get("поля"):
                в_пр = РГ.виручка(кт, кт["поля"][0], культура_плану)
                if isinstance(в_пр.get("грн"), (int, float)):
                    вир_сезону = float(в_пр["грн"])
            вир_вар = float(вир_сезону or 0.0)
            ціна_жертви = round(max(0.0, макс_виручка_варіантів - вир_вар), 0)

            # Канонічні Радар 1 (S1, 8 осей + 14 підкласів) та Радар 2 (7 осей) через `радари_етапів.py`
            raw_r1 = dict((небо_оц["радар_ризиків"].get("осі") or {}))
            if "ґрунтові_хвороби_і_нематоди" in raw_r1:
                raw_r1["ґрунтові_хвороби_і_нематоди"] = {
                    **raw_r1["ґрунтові_хвороби_і_нематоди"],
                    "суб_осі": {k: небо_оц["радар"].get(k) for k in РЕ.ПІДОСІ_S1_РОТАЦІЯ_14},
                }
            радар_1 = РЕ.побудувати_радар_ризиків("ротація", raw_r1)

            raw_r2 = dict((небо_оц["радар_цінності"].get("осі") or {}))
            if вир_вар > 0 and макс_виручка_варіантів > 0:
                econ_ratio = min(1.0, max(0.15, вир_вар / макс_виручка_варіантів * 0.85))
                raw_r2["економічна_ефективність_маржа"] = {"значення": round(econ_ratio, 3), "статус": "partial"}
            радар_2 = РЕ.побудувати_радар_цінності("ротація", raw_r2)

            carry_verdict = небо_оц["післядія"]["вердикт_воріт"]
            has_history = bool(mem.crop_history)
            peak_r1 = float(радар_1.get("пік_ризику") or 0.0)
            has_critical_risk = peak_r1 >= 0.70

            # Календарна перевірка озимих культур відносно «сьогодні» (as_of_date) — через дані, не код
            c_low = str(культура_плану or "").lower()
            _sow_rules = _дані_строків().get("строки_сівби") or []
            _matched_sow = None
            for _r in _sow_rules:
                if all(x in c_low for x in _r.get("є", [])) and not any(x in c_low for x in _r.get("ні", [])):
                    _matched_sow = _r
                    break
            winter_cutoff = None
            if isinstance(_matched_sow, dict) and int(_matched_sow.get("рік", 0)) < 0:
                _m_sow = int(_matched_sow.get("міс", 9))
                _cut_m = min(12, _m_sow + 1)
                _cut_d = 15 if _m_sow <= 8 else 20
                winter_cutoff = f"{рік_плану_int - 1}-{_cut_m:02d}-{_cut_d:02d}"
            winter_window_passed = bool(winter_cutoff and len(ref_date) == 10 and ref_date > winter_cutoff)
            winter_warn_txt = (
                f"Озима культура «{культура_плану}» на {рік_плану_int} уже мала бути посіяна станом на {ref_date} — уточніть факт осінньої сівби або оберіть яру культуру."
                if winter_window_passed
                else None
            )

            # Узгодженість тексту `логіка` та статусу з радаром ризиків й історією (Аудит B #5)
            raw_logic = str(в.get("логіка") or "")
            if has_critical_risk and "без високих ризиків" in raw_logic.lower():
                raw_logic = raw_logic.replace("без високих ризиків ротації", f"УВАГА: радар фіксує високий/критичний ризик (пік {peak_r1:.2f})")
            elif has_critical_risk and "радар фіксує" not in raw_logic.lower():
                raw_logic = (raw_logic + f"; УВАГА: радар фіксує високий/критичний ризик (пік {peak_r1:.2f})").strip("; ")
            if not has_history:
                raw_logic = (raw_logic + "; історія культур поля відсутня (0 років) — попередня оцінка").strip("; ")
            if winter_warn_txt:
                raw_logic = (raw_logic + f"; {winter_warn_txt}").strip("; ")

            if not has_history:
                var_status = "потребує перевірки (немає історії)"
            elif carry_verdict == "ЗАБОРОНЕНО" or carry_verdict == "НЕ_ВІДОМО" or has_critical_risk or доп.get("стан") not in (РГ.ДОПУСТИМИЙ, РГ.ПОМʼЯКШЕНО) or winter_window_passed:
                var_status = "потребує перевірки"
            else:
                var_status = "узгоджено"

            перевірки = [
                КР.перевірка(
                    "потреба",
                    "Допустимість сівозміни",
                    КР.ПІДТВЕРДЖЕНО if (not has_history or доп.get("стан") not in (РГ.ДОПУСТИМИЙ, РГ.ПОМʼЯКШЕНО) or carry_verdict in ("ЗАБОРОНЕНО", "НЕ_ВІДОМО") or has_critical_risk or winter_window_passed) else КР.НЕ_ВИЯВЛЕНО,
                    рівень="високий" if (доп.get("стан") not in (РГ.ДОПУСТИМИЙ, РГ.ПОМʼЯКШЕНО) or carry_verdict == "ЗАБОРОНЕНО" or has_critical_risk or winter_window_passed) else ("помірний" if (not has_history or carry_verdict == "НЕ_ВІДОМО") else None),
                    підстава=f"Стан сівозміни: {доп.get('стан') or 'невідомо'}; післядія ЗЗР: {carry_verdict}; пік ризику радара: {peak_r1:.2f}" + ("; історія відсутня" if not has_history else ""),
                    джерело="app/core/ротація_господарства.py + небо_ротації.py",
                )
            ]
            вар = КР.варіант(
                ід=str(в["ід"]) if not (force_crop and idx_v == 0) else f"{в['ід']}_alt_{force_crop}",
                назва=str(в.get("назва") or в["ід"]) if not (force_crop and idx_v == 0) else f"Обрана культура: {force_crop}",
                логіка=raw_logic,
                дії=дії,
                потреби=потреби,
                перевірки=перевірки,
                гроші_=КР.гроші(базова=0.0, можлива=0.0),
                переваги=list(ст.get("оцінка_текст") or []),
                стан=var_status,
            )
            КР.доповнити(
                вар,
                розвʼязувач="ротація",
                рівень_даних=рівень_д,
                опори=[КР.опора("історія культур", КР.ДАНІ_ПОЛЯ if mem.crop_history else КР.НЕВІДОМО)],
                закриває=[],
                відбиток=ctx.get("snapshot_sha256"),
                поле=mem.field_id,
                сезон=ctx["рік_плану"],
            )
            t0_state = _стан_року_з_неба(небо_оц["стан_у_часі"], рік_плану_int)
            sw_nutr = t0_state.get("soil_water_nutrient_carryover") or {}

            вир_га = round(вир_сезону / area_ha, 0) if (isinstance(вир_сезону, (int, float)) and area_ha is not None and area_ha > 0) else None
            if вир_га is None and культура_плану and кт.get("поля"):
                в_пр_га = РГ.виручка(кт, кт["поля"][0], культура_плану)
                if isinstance(в_пр_га.get("грн_га"), (int, float)):
                    вир_га = float(в_пр_га["грн_га"])
            вир_3р = float(ст["виручка_разом_грн"]) if isinstance(ст.get("виручка_разом_грн"), (int, float)) else None
            вар["рішення_етапу"] = {
                "культура_сезону": культура_плану,
                "план_3_роки": планові_к,
                "попередник": попередник,
                "вердикт_післядії": carry_verdict,
                "очікувана_виручка_грн": вир_сезону,
                "очікувана_виручка_грн_га": вир_га,
                "очікувана_виручка_3р_грн": вир_3р,
                "ціна_культури": (ctx.get("провенанс_цін") or {}).get(str(культура_плану or "")),
                "озимина_вікно_минуло": winter_window_passed,
                "попередження_календаря": winter_warn_txt,
                "торфове_поле_потрібне_уточнення": is_peat,
                "чому_не_обрано": (
                    f"Поступається {ціна_жертви:.0f} грн за 1-й рік порівняно з найкращим варіантом."
                    if (idx_v > 0 and ціна_жертви > 0)
                    else ("Альтернативна культура для балансу сівозміни." if idx_v > 0 else None)
                ),
            }
            вар["обмеження_для_наступних"] = {
                "заборонити_соло_moa": небо_оц["резистентність"]["заборонити_соло_групи"],
                "дефіцит_глибокої_вологи_мм": sw_nutr.get("deep_moisture_deficit_mm"),
                "азотний_кредит_кг_га": sw_nutr.get("N_credit_kg_ha"),
                "солома_CN": sw_nutr.get("residue_CN"),
                "мікоризний_статус": sw_nutr.get("mycorrhiza_status"),
            }
            вар["стисло"] = ст
            вар["оцінка_осей"] = ст.get("оцінка")
            вар["радар"] = ст.get("радар")
            вар["радар_неба"] = небо_оц["радар"]
            вар["радар_15_осей"] = небо_оц["радар"]
            вар["радар_ризиків"] = радар_1
            вар["радар_цінності"] = радар_2
            вар["післядія"] = небо_оц["післядія"]
            вар["резистентність"] = небо_оц["резистентність"]
            вар["драйвери_осей"] = небо_оц["драйвери_осей"]
            вар["ризики"] = небо_оц["ризики"]
            вар["вигоди"] = небо_оц["вигоди"]
            вар["сигнали_перегляду"] = []
            вар["упевненість"] = небо_оц["упевненість"]
            вар["упевненість_частка"] = небо_оц["упевненість_частка"]
            extra_to_collect = list(небо_оц["що_зібрати"])
            if winter_warn_txt:
                extra_to_collect.insert(0, {"канал": "факт_осінньої_сівби", "назва": winter_warn_txt})
            if is_peat:
                extra_to_collect.append({
                    "канал": "тип_торфу_і_вода",
                    "назва": "Торфове поле (ОР ≥ 15 %): уточнити тип торфу й водний режим (осушення / рівень ґрунтових вод) перед вибором культури",
                })
            # W14 КК-11: споживач `avoid_taproot_on_compacted`
            prof_k = ПК.профіль_культури(культура_плану) if культура_плану else {}
            if ctx.get("avoid_taproot_on_compacted") and prof_k.get("група_кореня") == "стрижнева":
                вар["рішення_етапу"]["ризик_ущільнення_стрижневого_кореня"] = True
                extra_to_collect.append({
                    "канал": "обробіток_глибоке_розпушення",
                    "назва": f"Ущільнений шар заважає стрижневому кореню ({культура_плану}): потрібне глибоке розпушення або заміна культури",
                })
            # W14 КК-6: споживач `ph_carryover_flag` і `ph_adjusted_carryover_months`
            if ctx.get("ph_carryover_flag") or ctx.get("ph_adjusted_carryover_months"):
                вар["рішення_етапу"]["подовжена_післядія_ph"] = {
                    "прапорець": ctx.get("ph_carryover_flag"),
                    "місяців": ctx.get("ph_adjusted_carryover_months"),
                    "чутлива_до_hrac2": "HRAC 2" in (prof_k.get("чутливість_післядії_hrac") or []),
                }
            вар["що_зібрати"] = extra_to_collect
            вар["передбачено_не_підключено"] = небо_оц["передбачено_не_підключено"]
            вар["стан_у_часі"] = небо_оц["стан_у_часі"]
            вар["кількість_релевантних_шо"] = небо_оц["кількість_релевантних_шо"]
            вар["жертва_коня"] = {
                "ціна_жертви_грн": ціна_жертви,
                "чому": (
                    f"Поле поступається {ціна_жертви:.0f} грн відносно найкращого варіанта заради стратегії «{в.get('назва')}»"
                    if ціна_жертви > 0
                    else "Найкраща виручка серед показаних варіантів"
                ),
            }
            вар["потенційна_виручка_грн"] = вир_сезону
            вар["потенційна_виручка_грн_га"] = вир_га
            вар["потенційна_виручка_3р_грн"] = вир_3р
            # Міст Розбір → Планування: чи знімає варіант ротації втрати етапу "ротація"
            cross_ctx_in = ctx.get("cross_ctx")
            bridge_items = []
            tot_loss_all = 0.0
            closed_v = 0.0
            if cross_ctx_in and getattr(cross_ctx_in, "loss_remaining_by_id", None):
                tot_loss_all = sum(
                    float(r["початково_грн_га"])
                    for r in cross_ctx_in.loss_remaining_by_id.values()
                    if isinstance(r.get("початково_грн_га"), (int, float))
                )
                same_as_prev = НР._збіг_культури(культура_плану, попередник)
                for lid, lrec in cross_ctx_in.loss_remaining_by_id.items():
                    if lrec.get("етап_власник") == "ротація":
                        amt = float(lrec.get("початково_грн_га") or 0.0)
                        breaks_risk = (not same_as_prev) and (carry_verdict != "ЗАБОРОНЕНО")
                        val_closed = amt if breaks_risk else 0.0
                        closed_v += val_closed
                        bridge_items.append({
                            "loss_id": lid,
                            "назва": lrec.get("назва"),
                            "знято_грн_га": val_closed,
                            "вилка_грн_га": lrec.get("вилка_грн_га"),
                            "упевненість": lrec.get("упевненість"),
                            "статус": (
                                f"Ротація розриває повтор культури (знято ≈ {val_closed:.0f} грн/га)"
                                if breaks_risk
                                else "Втрата лишається (повтор/ризик збережено — 0 грн знято)"
                            ),
                        })
            вар["закриття_втрат_поля"] = {
                "етап": "ротація",
                "закрито_грн_га": round(closed_v, 0) if (cross_ctx_in and cross_ctx_in.loss_remaining_by_id) else None,
                "усього_втрат_поля_грн_га": round(tot_loss_all, 0) if (cross_ctx_in and cross_ctx_in.loss_remaining_by_id) else None,
                "деталі": bridge_items,
                "неадитивно_з_грошима_кроку": True,
            }
            вар["наступна_стратегія"] = наступна
            вихід.append(вар)

        if force_crop:
            вихід.sort(key=lambda x: 0 if НР._збіг_культури((x.get("рішення_етапу") or {}).get("культура_сезону"), force_crop) else 1)
            # Якщо force_crop не потрапив у топ-3 варіанти, гарантуємо його на позиції 0 для узгодженості з портфельним планом
            if вихід and not НР._збіг_культури((вихід[0].get("рішення_етапу") or {}).get("культура_сезону"), force_crop):
                вихід[0]["рішення_етапу"]["культура_сезону"] = str(force_crop)
                вихід[0]["рішення_етапу"].setdefault("план_3_роки", {})[рік_плану_int] = str(force_crop)
                вихід[0]["назва"] = f"Обрана культура: {force_crop}"
                вихід[0]["рішення_етапу"]["чому_не_обрано"] = None
        return вихід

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
        рік_п = int(ctx["рік_плану"])
        ріш = обраний.get("рішення_етапу") or {}
        стан_часу = обраний.get("стан_у_часі") or {}
        if isinstance(стан_часу, list):
            cross_ctx.state_over_time = {int(it["рік"]): it for it in стан_часу if isinstance(it, dict) and str(it.get("рік", "")).isdigit()}
        elif isinstance(стан_часу, dict):
            cross_ctx.state_over_time = {int(k): v for k, v in стан_часу.items() if str(k).isdigit()}
        st_t0 = cross_ctx.state_over_time.get(рік_п) or {}
        sw = st_t0.get("soil_water_nutrient_carryover") or {}
        raw_area = ctx["memory"].area_ha
        area_ha = float(raw_area) if (isinstance(raw_area, (int, float)) and float(raw_area) > 0) else None
        rev_ha = ріш.get("очікувана_виручка_грн_га")
        if not isinstance(rev_ha, (int, float)):
            rev_total = обраний.get("потенційна_виручка_грн")
            rev_ha = round(float(rev_total) / area_ha, 0) if (isinstance(rev_total, (int, float)) and float(rev_total) > 0 and area_ha) else None

        prev_crop = ріш.get("попередник")
        chosen_crop = ріш.get("культура_сезону")
        breaks_rot = bool(chosen_crop and not НР._збіг_культури(chosen_crop, prev_crop) and ріш.get("вердикт_післядії") != "ЗАБОРОНЕНО")
        if breaks_rot:
            for lid, lrec in list((cross_ctx.loss_remaining_by_id or {}).items()):
                if lrec.get("етап_власник") == "ротація":
                    cross_ctx.зафіксувати_закриття_втрати(
                        lid,
                        етап="ротація",
                        опис=f"Зміна культури «{prev_crop}» → «{chosen_crop}» розірвала ризик повтору",
                    )
        обраний["закриття_втрат_поля"] = cross_ctx.зведення_закриття_для_етапу("ротація")
        cross_ctx.опублікувати_стик(
            "crop_plan",
            {
                "crop_t": ріш.get("культура_сезону"),
                "plan_3y": ріш.get("план_3_роки") or {},
                "predecessor": ріш.get("попередник"),
                "expected_revenue_uah_ha": rev_ha,
            },
            status="known" if ріш.get("культура_сезону") else "unknown",
            owner_stage="ротація",
            version=self.версія_правил,
            provenance=("ротація_господарства.py", "небо_ротації.py"),
        )
        cross_ctx.опублікувати_стик(
            "soil_moisture_profile",
            {
                "deep_moisture_deficit_mm": sw.get("deep_moisture_deficit_mm"),
                "weather_scenario": ctx.get("сценарій_погоди"),
                "predecessor": ріш.get("попередник"),
            },
            status="partial",
            owner_stage="ротація",
            version=self.версія_правил,
            provenance=("небо_ротації.py:crop_traits",),
        )
        cross_ctx.опублікувати_стик(
            "nitrogen_and_fertility",
            {
                "N_credit_kg_ha": sw.get("N_credit_kg_ha", 0.0),
                "residue_CN": sw.get("residue_CN"),
                "mycorrhiza_status": sw.get("mycorrhiza_status"),
                "pH_trajectory": sw.get("pH_trajectory"),
            },
            status="partial",
            owner_stage="ротація",
            version=self.версія_правил,
            provenance=("небо_ротації.py:crop_traits",),
        )
        cross_ctx.опублікувати_стик(
            "residue_and_tillage_state",
            {
                "residue_t_ha": sw.get("residue_t_ha"),
                "residue_CN": sw.get("residue_CN"),
                "predecessor": ріш.get("попередник"),
                "tillage_system": None,
            },
            status="partial",
            owner_stage="ротація",
            version=self.версія_правил,
            provenance=("небо_ротації.py:crop_traits",),
        )
        cross_ctx.опублікувати_стик(
            "phytosanitary_state",
            {
                "inoculum_pools": st_t0.get("inoculum_pools") or {},
                "nematode_pools": st_t0.get("nematode_pools") or {},
                "seedbank_pools": st_t0.get("seedbank_pools") or {},
                "pest_pools": st_t0.get("pest_pools") or {},
                "herbicide_residue_pools": (обраний.get("післядія") or {}).get("пули_залишків") or {},
                "carryover_verdict": (обраний.get("післядія") or {}).get("вердикт_воріт"),
                "blocked_solo_moa": (обраний.get("резистентність") or {}).get("заборонити_соло_групи") or [],
                "resistance_3y": (обраний.get("резистентність") or {}).get("лічильники_3р") or {},
            },
            status="known" if (обраний.get("післядія") or {}).get("вердикт_воріт") != "НЕ_ВІДОМО" else "partial",
            owner_stage="ротація",
            version=self.версія_правил,
            provenance=("небо_ротації.py",),
        )

    def запропонувати_альтернативи_за_сигналом(
        self,
        memory: ПМ.FieldMemoryView,
        cross_ctx: КП.ПланКонтекстПоля,
        signal: КП.СигналПерегляду,
    ) -> list[dict[str, Any]]:
        """Генерує 2–3 сумісні культури-альтернативи на заміну заблокованої культури (`S4 Захист -> S1 Ротація`)."""
        patch = signal.constraint_patch or {}
        cur_crop = ((cross_ctx.couplings.get("crop_plan") and cross_ctx.couplings["crop_plan"].value) or {}).get("crop_t")
        excl = [str(c) for c in (patch.get("exclude_crops") or []) if c]
        if cur_crop and not any(НР._збіг_культури(cur_crop, x) for x in excl):
            excl.append(str(cur_crop))
        prev_excl = (cross_ctx.applied_patches.get("ротація") or {}).get("exclude_crops") or []
        for pe in prev_excl:
            if pe and not any(НР._збіг_культури(pe, x) for x in excl):
                excl.append(str(pe))

        рік_п = int(cross_ctx.season)
        ост_рік = max(memory.crop_history) if memory.crop_history else None
        попередник = memory.crop_history.get(ост_рік) if ост_рік is not None else None
        ph_п = _витягти_ph_поля(memory)
        ор_п = _витягти_ор_поля(memory)
        журнал = _витягти_журнал_ззр(memory, рік_п)

        кандидати_оцінені: list[tuple[float, str, dict[str, Any]]] = []
        for cand in РВ.ТИПОВІ_КУЛЬТУРИ_КАНДИДАТИ:
            if any(НР._збіг_культури(cand, ex) for ex in excl):
                continue
            оц = НР.оцінити_ризики_неба(
                культура=cand,
                попередник=попередник,
                історія=memory.crop_history or {},
                рік_плану=рік_п,
                ph_ґрунту=ph_п,
                ор_відс=ор_п,
                журнал_ззр=журнал,
                сценарій_погоди=cross_ctx.weather_scenario,
            )
            верд = оц["післядія"]["вердикт_воріт"]
            if верд == "ЗАБОРОНЕНО":
                continue
            штраф_умовно = 0.20 if верд == "УМОВНО" else 0.0
            пік_біо = float((оц["радар_ризиків"]["осі"]["ґрунтові_хвороби_і_нематоди"]["значення"]) or 0.35)
            score = round(пік_біо + штраф_умовно, 4)
            кандидати_оцінені.append((score, cand, оц))

        кандидати_оцінені.sort(key=lambda t: t[0])
        альтернативи: list[dict[str, Any]] = []
        for score, cand, оц in кандидати_оцінені[:3]:
            альтернативи.append({
                "ід": f"rot_alt_{cand}",
                "етап_власник": "ротація",
                "назва": f"Заміна культури на «{cand}» (післядія: {оц['післядія']['вердикт_воріт']})",
                "пояснення": (
                    f"За сигналом від «{signal.emitter_stage}» виключено {', '.join(excl)}; "
                    f"культура «{cand}» проходить фізико-хімічний контроль післядії ({оц['післядія']['вердикт_воріт']}) "
                    f"та знижує біотично-гербіцидний конфлікт."
                ),
                "constraint_patch": {
                    "force_crop": cand,
                    "exclude_crops": list(excl),
                },
            })
        return альтернативи


def _оцінити_навантаження_техніки_розкладу(
    alloc: dict[str, dict[str, Any]],
    mem_by_id: dict[str, ПМ.FieldMemoryView],
    mach_limits: dict[str, float] | None,
) -> dict[str, Any]:
    """Оцінює завантаження сівалок і комбайнів по 4 агровікнах для заданого розміщення культур."""
    from app.core.мозок import портфель_мілп as ПМілп
    area_by_win: dict[str, float] = {
        "весняна_сівба": 0.0,
        "осіння_сівба": 0.0,
        "ранні_жнива": 0.0,
        "пізні_жнива": 0.0,
    }
    for fid, row in (alloc or {}).items():
        m = mem_by_id.get(fid)
        ha = float(getattr(m, "area_ha", 0.0) or 0.0) if m is not None else 0.0
        c_name = row.get("crop") if isinstance(row, dict) else None
        if ha <= 0 or not c_name:
            continue
        sow_w, harv_w = ПМілп._класифікувати_вікна_культури(c_name)
        area_by_win[sow_w] += ha
        area_by_win[harv_w] += ha

    windows_out: dict[str, dict[str, Any]] = {}
    max_load_pct: float | None = None
    overloaded_windows: list[str] = []
    label_map = {
        "весняна_сівба": "Весняна сівба",
        "осіння_сівба": "Осіння сівба",
        "ранні_жнива": "Ранні жнива",
        "пізні_жнива": "Пізні жнива",
    }
    for w_key, w_ha in area_by_win.items():
        lim_ha = None
        if isinstance(mach_limits, dict):
            raw_l = mach_limits.get(f"{w_key}_га") if mach_limits.get(f"{w_key}_га") is not None else mach_limits.get(w_key)
            if isinstance(raw_l, (int, float)) and float(raw_l) > 0:
                lim_ha = float(raw_l)
        load_pct = round(100.0 * w_ha / lim_ha, 1) if (lim_ha is not None and lim_ha > 0) else None
        if load_pct is not None:
            if max_load_pct is None or load_pct > max_load_pct:
                max_load_pct = load_pct
            if load_pct > 85.0:
                overloaded_windows.append(w_key)
        windows_out[w_key] = {
            "назва": label_map[w_key],
            "площа_га": round(w_ha, 1),
            "ліміт_га": round(lim_ha, 1) if lim_ha is not None else None,
            "завантаження_відс": load_pct,
        }

    overloaded = bool(overloaded_windows)
    advice = (
        "Навантаження на техніку високе — розгляньте інше розміщення культур по полях, щоб розвести піки сівби та жнив."
        if overloaded
        else None
    )
    return {
        "має_дані_техніки": bool(mach_limits),
        "вікна": windows_out,
        "пік_завантаження_відс": max_load_pct,
        "перевантажені_вікна": overloaded_windows,
        "перевантаження": overloaded,
        "порада": advice,
    }


def оцінити_ручний_розклад_ротації(
    memories: list[ПМ.FieldMemoryView],
    manual_crops: dict[str, str],
    *,
    target_season: int | None = None,
    weather_scenario: КП.WeatherScenario = "нормальний",
    snapshot_sha256: str = "",
    реєстр_правил: ПВ.РеєстрПравилВласника | None = None,
    farm_resources: list[dict[str, Any]] | None = None,
    farm_machines: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Оцінює ручне розміщення культур по полях тими самими мірилами, що й системні розклади."""
    if not memories:
        return {}
    from app.core.мозок import портфель_мілп as ПМілп
    реєстр = реєстр_правил if isinstance(реєстр_правил, ПВ.РеєстрПравилВласника) else ПВ.РеєстрПравилВласника.завантажити_типові()
    рік_плану = int(target_season) if target_season is not None else int(memories[0].season) + 1
    mem_by_id = {m.field_id: m for m in memories if float(m.area_ha or 0.0) > 0}
    total_ha = sum(float(m.area_ha or 0.0) for m in mem_by_id.values()) or 1.0
    mach_limits = ПМілп.обчислити_ліміти_техніки_з_парку(farm_machines)

    alloc: dict[str, dict[str, Any]] = {}
    area_by_crop: dict[str, float] = {}
    tot_rev = 0.0
    rev_known_ha = 0.0
    risk_sum = 0.0
    hard_violations = 0
    warn_count = 0

    for fid, m in mem_by_id.items():
        ha = float(m.area_ha or 0.0)
        forced = str((manual_crops or {}).get(fid) or "").strip() or None
        res = оцінити_варіанти_ротації(
            m,
            target_season=рік_плану,
            snapshot_sha256=snapshot_sha256,
            сценарій_погоди=weather_scenario,
            реєстр_правил=реєстр,
            farm_resources=farm_resources,
            constraint_patch={"force_crop": forced} if forced else {"max_variants": 3},
        )
        cands = res.get("варіанти") or []
        chosen_var = cands[0] if cands else None
        if chosen_var:
            ріш = chosen_var.get("рішення_етапу") or {}
            c_name = str(forced or ріш.get("культура_сезону") or "")
            v_rev = float(chosen_var.get("потенційна_виручка_грн") or 0.0)
            r1_tot = float(((chosen_var.get("радар_ризиків") or {}).get("інтегральний_ризик") or 0.0))
            verdict = str(ріш.get("вердикт_післядії") or "")
            if verdict == "ЗАБОРОНЕНО":
                hard_violations += 1
            elif verdict == "ПОПЕРЕДЖЕННЯ":
                warn_count += 1
            area_by_crop[c_name] = area_by_crop.get(c_name, 0.0) + ha
            if v_rev > 0:
                tot_rev += v_rev
                rev_known_ha += ha
            risk_sum += r1_tot * ha
            alloc[fid] = {
                "field_id": fid,
                "crop": c_name,
                "plan_3y": ріш.get("план_3_роки") or {},
                "rev_uah": v_rev,
                "rev_uah_ha": round(v_rev / ha, 0) if (v_rev > 0 and ha > 0) else None,
                "carryover_verdict": verdict or None,
                "risk": round(r1_tot, 3),
                "manual": bool(forced),
            }
        else:
            alloc[fid] = {"field_id": fid, "crop": forced, "plan_3y": {}, "rev_uah": 0.0, "manual": bool(forced)}

    machinery_load = _оцінити_навантаження_техніки_розкладу(alloc, mem_by_id, mach_limits)
    return {
        "target_season": рік_плану,
        "виручка_грн": round(tot_rev, 0) if rev_known_ha > 0 else None,
        "виручка_млн_грн": round(tot_rev / 1e6, 2) if rev_known_ha > 0 else None,
        "площа_виручки_га": round(rev_known_ha, 1),
        "ризик_середній": round(risk_sum / total_ha, 3),
        "порушення": hard_violations,
        "попередження": warn_count,
        "структура_відс": {c: round(ha_c / total_ha * 100.0, 1) for c, ha_c in area_by_crop.items()},
        "machinery_load": machinery_load,
        "allocations": alloc,
    }


def побудувати_знімки_ротації_4_пресетів(
    memories: list[ПМ.FieldMemoryView],
    *,
    target_season: int | None = None,
    area_limits: dict[str, tuple[float, float]] | None = None,
    manual_crops: dict[str, str] | None = None,
    exclude_crops: tuple[str, ...] | list[str] = (),
    weather_scenario: КП.WeatherScenario = "нормальний",
    snapshot_sha256: str = "",
    реєстр_правил: ПВ.РеєстрПравилВласника | None = None,
    farm_resources: list[dict[str, Any]] | None = None,
    farm_machines: list[dict[str, Any]] | None = None,
    default_max_share_pct: float = 40.0,
    default_portfolio: dict[str, Any] | None = None,
) -> dict[str, dict[str, Any]]:
    """Рахує для господарства всі 4 пресети Власника (`planning_farm_rotation_snapshots`, міграція 08) через MILP.

    Типова межа на культуру — `default_max_share_pct` (40 %), якщо людина не задала власні `area_limits`.
    Якщо передано `default_portfolio` (результат `_спланувати_портфель_організації`), пресет «збалансований»
    використовує той самий розподіл, що й пайплайн та бюджет, без розходження між кроками.
    """
    if not memories:
        return {}
    from app.core.мозок import портфель_мілп as ПМілп

    рік_плану = int(target_season) if target_season is not None else int(memories[0].season) + 1
    реєстр = реєстр_правил if isinstance(реєстр_правил, ПВ.РеєстрПравилВласника) else ПВ.РеєстрПравилВласника.завантажити_типові()
    manual_map = dict(manual_crops or {})
    scl_hosts = _господарі_білої_гнилі_з_неба()
    total_ha = sum(max(0.0, float(m.area_ha or 0.0)) for m in memories if (m.area_ha or 0.0) > 0) or 1.0
    eff_cap_pct = float(default_max_share_pct) if 0.0 < float(default_max_share_pct) <= 100.0 else 40.0
    mach_limits = ПМілп.обчислити_ліміти_техніки_з_парку(farm_machines)

    # Збираємо кандидатів по кожному полю ОДИН раз (мемоїзований РГ.добір + небо)
    per_field_cands: dict[str, list[dict[str, Any]]] = {}
    for m in memories:
        ha = float(m.area_ha or 0.0)
        if ha <= 0:
            continue
        res = оцінити_варіанти_ротації(
            m,
            target_season=рік_плану,
            snapshot_sha256=snapshot_sha256,
            сценарій_погоди=weather_scenario,
            реєстр_правил=реєстр,
            farm_resources=farm_resources,
            constraint_patch={"exclude_crops": list(exclude_crops), "area_limits": area_limits or {}, "max_variants": 6},
        )
        per_field_cands[m.field_id] = res.get("варіанти") or []

    # Якщо межі часток явно не задано — типова межа Власника 40 % на культуру (замість 100 % монокультури)
    has_user_limits = bool(area_limits and any(isinstance(v, (list, tuple)) and len(v) >= 2 and (v[0] is not None or v[1] is not None) for v in area_limits.values()))
    eff_limits: dict[str, list[float]] = {}
    if has_user_limits and area_limits:
        for k, v in area_limits.items():
            if not isinstance(v, (list, tuple)) or len(v) < 2:
                continue
            lo_v = float(v[0]) if v[0] is not None else 0.0
            hi_v = float(v[1]) if v[1] is not None else 100.0
            eff_limits[str(k)] = [round(max(0.0, lo_v), 1), round(min(100.0, hi_v), 1)]
    else:
        all_cand_crops = sorted({
            str((v.get("рішення_етапу") or {}).get("культура_сезону"))
            for c_list in per_field_cands.values()
            for v in c_list
            if (v.get("рішення_етапу") or {}).get("культура_сезону")
        })
        for c in (all_cand_crops or list(_типові_культури_варіантів())):
            eff_limits[c] = [0.0, round(eff_cap_pct, 1)]

    milp_quotas: dict[str, dict[str, float]] = {}
    for c_key, lim_pair in eff_limits.items():
        qd: dict[str, float] = {}
        if lim_pair[0] > 0.0:
            qd["min_share"] = lim_pair[0] / 100.0
        if lim_pair[1] < 100.0:
            qd["max_share"] = lim_pair[1] / 100.0
        if qd:
            milp_quotas[c_key] = qd

    # Якщо явно не задано обмежень і користувач не зафіксував вручну поля —
    # можемо узгодити основний пресет «збалансований» із уже порахованим портфелем господарства.
    def_port_map = (
        dict(default_portfolio.get("crop_by_field") or {})
        if (isinstance(default_portfolio, dict) and not has_user_limits and not manual_map)
        else {}
    )
    def_port_sum = (default_portfolio.get("summary") or {}) if isinstance(default_portfolio, dict) else {}

    mem_by_id = {m.field_id: m for m in memories if float(m.area_ha or 0.0) > 0}
    snapshots: dict[str, dict[str, Any]] = {}
    for preset_code, p_meta in КП.ПРЕСЕТИ_ГОСПОДАРСТВА.items():
        w_axes = p_meta["ваги_осей"]
        alloc: dict[str, dict[str, Any]] = {}
        area_by_crop: dict[str, float] = {}
        sacrifices: list[dict[str, Any]] = []
        tot_rev = 0.0
        rev_known_ha = 0.0
        scl_ha = 0.0
        risk_sum = 0.0

        # Будуємо пакети-кандидати для MILP по кожному полю
        milp_cands_by_field: dict[str, dict[str, Any]] = {}
        var_lookup: dict[tuple[str, str], dict[str, Any]] = {}
        for fid, m in mem_by_id.items():
            ha = float(m.area_ha or 0.0)
            cands = per_field_cands.get(fid) or []
            forced = manual_map.get(fid)
            if forced:
                f_matched = [v for v in cands if (v.get("рішення_етапу") or {}).get("культура_сезону") == forced]
                use_cands = f_matched if f_matched else cands
            else:
                use_cands = cands
            pkgs: list[dict[str, Any]] = []
            for idx_v, v in enumerate(use_cands):
                ріш = v.get("рішення_етапу") or {}
                c_name = ріш.get("культура_сезону")
                if not c_name:
                    continue
                v_rev = float(v.get("потенційна_виручка_грн") or 0.0)
                r1_tot = float(((v.get("радар_ризиків") or {}).get("інтегральний_ризик") or 0.35))
                r2_axes = (v.get("радар_цінності") or {}).get("осі") or {}
                econ_val = float((r2_axes.get("економічна_ефективність_маржа") or {}).get("значення") or 0.5)
                pot_val = float((r2_axes.get("спадкова_користь_t3") or {}).get("значення") or (1.0 - r1_tot))
                stab_val = max(0.0, 1.0 - r1_tot)
                p_id = f"{fid}:{idx_v}:{c_name}"
                var_lookup[(fid, p_id)] = v
                pkgs.append({
                    "ід_пакета": p_id,
                    "назва_пакета": str(c_name),
                    "культура_сезону": str(c_name),
                    "заблоковано_воротами": ріш.get("вердикт_післядії") == "ЗАБОРОНЕНО",
                    "очікувана_маржа_сер_грн_га": round(v_rev / ha, 2) if (v_rev > 0 and ha > 0) else None,
                    "витрати_усього_грн_га": None,
                    "осі_власника_3": {
                        "гроші": round(econ_val, 4),
                        "стабільність": round(stab_val, 4),
                        "потенціал": round(pot_val, 4),
                    },
                    "бали_пресета": {
                        preset_code: round(
                            w_axes["гроші"] * econ_val + w_axes["стабільність"] * stab_val + w_axes["потенціал"] * pot_val,
                            4,
                        ),
                    },
                    "пік_ризику_3_погод": round(r1_tot, 3),
                })
            if pkgs:
                milp_cands_by_field[fid] = {"field_name": m.field_name, "area_ha": ha, "packages": pkgs}

        if preset_code == "збалансований" and def_port_map:
            milp_engine = str(def_port_sum.get("рушій_оптимізації") or "scipy_highs_milp")
            milp_status = str(def_port_sum.get("статус_оптимізації") or "оптимально")
            milp_warnings = list(def_port_sum.get("попередження") or [])
            milp_violated = list(def_port_sum.get("порушені_обмеження") or [])
            chosen_var_by_field: dict[str, dict[str, Any] | None] = {}
            for fid in mem_by_id:
                cands = per_field_cands.get(fid) or []
                target_c = def_port_map.get(fid)
                hit = None
                if target_c:
                    target_can = ПМілп._канон_культури(target_c)
                    hit = next(
                        (
                            v for v in cands
                            if ПМілп._канон_культури((v.get("рішення_етапу") or {}).get("культура_сезону")) == target_can
                        ),
                        None,
                    )
                    if hit is None:
                        forced_res = оцінити_варіанти_ротації(
                            mem_by_id[fid],
                            target_season=рік_плану,
                            snapshot_sha256=snapshot_sha256,
                            сценарій_погоди=weather_scenario,
                            реєстр_правил=реєстр,
                            farm_resources=farm_resources,
                            constraint_patch={"force_crop": target_c},
                        )
                        f_vars = forced_res.get("варіанти") or []
                        if f_vars:
                            hit = f_vars[0]
                chosen_var_by_field[fid] = hit or (cands[0] if cands else None)
        else:
            milp_preset: КП.FarmPreset = (
                preset_code  # type: ignore[assignment]
                if preset_code in ("обережний", "збалансований", "максимум_маржі")
                else "збалансований"
            )
            milp_res = ПМілп.оптимізувати_портфель_мілп(
                milp_cands_by_field,
                farm_preset=milp_preset,
                обмеження=ПМілп.ОбмеженняПортфеля(
                    макс_частка_культури=None if has_user_limits else (eff_cap_pct / 100.0),
                    квоти_культур=milp_quotas,
                    ліміти_техніки=mach_limits,
                ),
            )
            milp_engine = str(milp_res.get("рушій_оптимізації") or "scipy_highs_milp")
            milp_status = str(milp_res.get("статус_оптимізації") or "оптимально")
            milp_warnings = list(milp_res.get("попередження") or [])
            milp_violated = list(milp_res.get("порушені_обмеження") or [])
            milp_shares_3y = milp_res.get("структура_посівів_3_роки_відс") or {}
            milp_note_3y = milp_res.get("примітка_цін_3р") or "поточний орієнтир цін, не прогноз"
            picked = milp_res.get("обрано_за_полем") or {}
            chosen_var_by_field = {}
            for fid in mem_by_id:
                p_obj = picked.get(fid)
                if isinstance(p_obj, dict):
                    pid = str(p_obj.get("ід_пакета") or p_obj.get("package_id") or "")
                else:
                    pid = str(getattr(p_obj, "package_id", "") or "")
                cands = per_field_cands.get(fid) or []
                chosen_var_by_field[fid] = var_lookup.get((fid, pid)) or (cands[0] if cands else None)

        for fid, m in mem_by_id.items():
            ha = float(m.area_ha or 0.0)
            cands = per_field_cands.get(fid) or []
            best_rev_var = max((float(v.get("потенційна_виручка_грн") or 0.0) for v in cands), default=0.0)
            chosen_var = chosen_var_by_field.get(fid)
            forced = manual_map.get(fid)
            if chosen_var:
                ріш = chosen_var.get("рішення_етапу") or {}
                c_name = str(ріш.get("культура_сезону") or "")
                if not c_name and cands:
                    c_name = str((cands[0].get("рішення_етапу") or {}).get("культура_сезону") or "")
                v_rev = float(chosen_var.get("потенційна_виручка_грн") or 0.0)
                r1_tot = float(((chosen_var.get("радар_ризиків") or {}).get("інтегральний_ризик") or 0.0))
                area_by_crop[c_name] = area_by_crop.get(c_name, 0.0) + ha
                if v_rev > 0:
                    tot_rev += v_rev
                    rev_known_ha += ha
                if any(НР._збіг_культури(c_name, sh) for sh in scl_hosts):
                    scl_ha += ha
                risk_sum += r1_tot * ha
                sacrifice = round(max(0.0, best_rev_var - v_rev), 0)
                if sacrifice > 0:
                    sacrifices.append({"field_id": fid, "field_name": m.field_name, "crop": c_name, "sacrifice_uah": sacrifice})
                alloc[fid] = {
                    "field_id": fid,
                    "crop": c_name,
                    "plan_3y": ріш.get("план_3_роки") or {},
                    "rev_uah": v_rev,
                    "rev_uah_ha": round(v_rev / ha, 0) if (v_rev > 0 and ha > 0) else None,
                    "carryover_verdict": ріш.get("вердикт_післядії"),
                    "risk": round(r1_tot, 3),
                    "manual": fid in manual_map,
                }
            else:
                alloc[fid] = {"field_id": fid, "crop": forced, "plan_3y": {}, "rev_uah": 0.0, "manual": fid in manual_map}

        machinery_load = _оцінити_навантаження_техніки_розкладу(alloc, mem_by_id, mach_limits)
        if machinery_load.get("порада"):
            milp_warnings.append(str(machinery_load["порада"]))
        radar_farm = {
            "вірогідний_середній_ризик": round(risk_sum / total_ha, 3),
            "частка_білої_гнилі_відс": round((scl_ha / total_ha) * 100.0, 1),
            "господарі_білої_гнилі": scl_hosts,
            "виручка_млн_грн": round(tot_rev / 1e6, 2),
            "площа_виручки_га": round(rev_known_ha, 1),
        }
        snapshots[preset_code] = {
            "target_season": рік_плану,
            "preset_code": preset_code,
            "preset_name": p_meta["назва"],
            "portfolio_allocations_json": alloc,
            "horse_sacrifice_json": sacrifices,
            "area_resource_imbalances_json": {
                "area_limits_pct": eff_limits,
                "default_max_share_pct": round(eff_cap_pct, 1),
                "actual_pct": {c: round(ha_c / total_ha * 100.0, 1) for c, ha_c in area_by_crop.items()},
                "total_ha": round(total_ha, 1),
                "radar_farm": radar_farm,
                "machinery_load": machinery_load,
                "portfolio_engine": milp_engine,
                "portfolio_status": milp_status,
                "portfolio_warnings": milp_warnings,
                "violated_constraints": milp_violated,
                "структура_посівів_3_роки_відс": milp_shares_3y,
                "примітка_цін_3р": milp_note_3y,
            },
            "snapshot_sha256": snapshot_sha256 or КП.стабільний_sha256({"p": preset_code, "a": alloc, "l": eff_limits}, length=16),
            "pipeline_version": ВЕРСІЯ_МОДУЛЯ,
        }
    return snapshots


def оцінити_варіанти_ротації(
    memory: ПМ.FieldMemoryView,
    *,
    target_season: int | None = None,
    snapshot_sha256: str = "",
    cross_ctx: КП.ПланКонтекстПоля | None = None,
    **kwargs: Any,
) -> dict[str, Any]:
    """Точка входу профілю «ротація_варіанти» для `розбір.py`, `шлюз_і_черга.py` та `МенеджерПланування`."""
    res = РотаціяРозвязувач().виконати(
        memory,
        cross_ctx=cross_ctx,
        target_season=target_season,
        snapshot_sha256=snapshot_sha256,
        **kwargs,
    )
    рік_плану = int(target_season) if target_season is not None else (cross_ctx.season if cross_ctx else int(memory.season) + 1)
    res["page"] = {
        "field_id": memory.field_id,
        "field_name": memory.field_name,
        "season": int(memory.season),
        "target_season": рік_плану,
        "варіанти": res["варіанти"],
        "допуск": res["допуск"],
        "кошик": res["кошик"],
        "радар_ризиків": res["радар_ризиків"],
        "радар_цінності": res["радар_цінності"],
        "пресети_господарства": КП.ПРЕСЕТИ_ГОСПОДАРСТВА,
        "господарі_білої_гнилі": _господарі_білої_гнилі_з_неба(),
        "закриття_втрат_поля": (res["варіанти"][0].get("закриття_втрат_поля") if res.get("варіанти") else None),
        "версія_правил": res["версія_правил"],
    }
    res["why"] = {
        "solver": {
            "висновок": f"Підібрано {len(res['варіанти'])} варіанти сівозміни (допуск: {res['допуск']['стан']})",
            "рівень_твердості": "hard",
            "факти": [f"Поле: {memory.field_name}", f"Історія років: {len(memory.crop_history or {})}"],
            "тверді_правила_й_джерела": ["app/core/ротація_господарства.py", "app/core/мозок/небо_ротації.py", "ПЛ-112"],
            "оцінка_ШІ_не_перевірено": False,
            "чого_бракує": [] if memory.crop_history else ["історії культур поля"],
        }
    }
    return res
