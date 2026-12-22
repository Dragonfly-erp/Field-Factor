# -*- coding: utf-8 -*-
"""Хвиля 3А (`S2 Посів`): Живий крос-пов'язаний розв'язувач «посів_варіанти» за Контрактом v5.

Працює поверх перевірених правил `посів_правила.py` (`сівба_плану.py` D1/D2/книга) та реального довідника
`сорти.json` (3 816 сортів/гібридів, 709 ознак стійкості, 322 ФАО із знімка БД у `небо_ротації_довідник.json`).

Читає стики: `crop_plan`, `soil_moisture_profile`, `phytosanitary_state`, `residue_and_tillage_state`.
Публікує стики: `canopy_and_sowing`, `harvest_and_release_window`, `operations_resources_money`.
Відповідає на сигнали перегляду (`S4 Захист -> S2 Посів`, `S3 Живлення -> S2 Посів`):
  • підбір стійкого сорту/гібрида з `сорти.json` (`require_genetic_trait`);
  • зсув строку сівби в межах допустимого вікна D1/D2 проти BYDV/WDV/TuYV/Septoria (`shift_sowing_window_days`);
  • додавання цільового протруйника (`require_seed_treatment`);
  • коригування густоти при дефіциті вологи або ризику загущення `НП-03` (`reduce_density_for_canopy`);
  • увімкнення локального бункера сівалки під стартовий P+Zn (`require_starter_furrow_hopper`).
"""
from __future__ import annotations

import csv
import datetime as _дт
import functools
import pathlib
import re
from typing import Any

from app.core import контракт_розвязувача as КР
from app.core.мозок import захист_павутина as ЗП
from app.core.мозок import контекст_плану as КП
from app.core.мозок import небо_ротації as НР
from app.core.мозок import пам_ять as ПМ
from app.core.мозок import посів_підбір as ППД
from app.core.мозок import посів_правила as ПП
from app.core.мозок import радари_етапів as РЕ
from app.core.мозок import розвязувач_база as РБ

ВЕРСІЯ_МОДУЛЯ = "посів_варіанти/2.0-v5"


def _fnum(v: Any) -> float | None:
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return float(v)
    return None


def _ресурси_насіння_карта(raw_res: Any) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    items: list[dict[str, Any]] = []
    if isinstance(raw_res, dict):
        for k, v in raw_res.items():
            if isinstance(v, dict):
                items.append({"name": k, **v})
    elif isinstance(raw_res, list):
        items = [x for x in raw_res if isinstance(x, dict)]
    for it in items:
        kind = str(it.get("kind") or "").lower()
        # W7-B4 (002): лише насіння! Протруйники/препарати (pesticide) не мають потрапляти у ціну насіння.
        if kind and kind not in ("seed", "насіння"):
            continue
        nm = str(it.get("name") or it.get("назва") or "").strip().lower()
        if not nm:
            continue
        pv = _fnum(it.get("price_uah")) if _fnum(it.get("price_uah")) is not None else (_fnum(it.get("ціна_грн")) if _fnum(it.get("ціна_грн")) is not None else _fnum(it.get("price")))
        st = _fnum(it.get("stock_t")) if _fnum(it.get("stock_t")) is not None else _fnum(it.get("залишок"))
        ct = _fnum(it.get("contract_t")) if _fnum(it.get("contract_t")) is not None else _fnum(it.get("контракти"))
        m1000 = None
        for mk in ("m1000_g", "мтн_г", "маса_1000_г", "tkw_g", "m1000"):
            mv = _fnum(it.get(mk))
            if mv is not None and mv > 0:
                m1000 = mv
                break
        germ = None
        for gk in ("germination_pct", "схожість_відс", "схожість"):
            gv = _fnum(it.get(gk))
            if gv is not None and 0 < gv <= 100:
                germ = gv
                break
        pur = None
        for pk in ("purity_pct", "чистота_відс", "чистота"):
            puv = _fnum(it.get(pk))
            if puv is not None and 0 < puv <= 100:
                pur = puv
                break
        raw_unit = str(it.get("unit") or it.get("одиниця") or "п.о.").strip()
        out[nm] = {
            "price_uah": pv,
            "stock": st,
            "contract": ct,
            "unit": raw_unit or "п.о.",
            "m1000_g": m1000,
            "germination_pct": germ,
            "purity_pct": pur,
            "src": str(it.get("src") or it.get("джерело") or "ресурси господарства"),
        }
    return out


_ШЛЯХ_МТН_CSV = pathlib.Path(__file__).resolve().parents[3] / "пакети_даних" / "сорти_2026" / "мтн_позицій.csv"


def _ключ_мтн_назви(val: Any) -> str:
    return " ".join(str(val or "").strip().lower().replace("'", "").replace("’", "").split())


def _csv_float(val: Any) -> float | None:
    """Парсить число з CSV-рядка або числового значення без падіння."""
    if isinstance(val, (int, float)) and not isinstance(val, bool):
        return float(val)
    if isinstance(val, str):
        s = val.strip().replace(",", ".")
        if not s:
            return None
        try:
            return float(s)
        except ValueError:
            return None
    return None


@functools.lru_cache(maxsize=1)
def _довідник_мтн_csv() -> dict[str, dict[str, dict[str, Any]]]:
    """Читає `пакети_даних/сорти_2026/мтн_позицій.csv` без імпорту legacy-модулів."""
    exact: dict[str, dict[str, Any]] = {}
    species: dict[str, dict[str, Any]] = {}
    if not _ШЛЯХ_МТН_CSV.is_file():
        return {"exact": exact, "species": species}
    try:
        with _ШЛЯХ_МТН_CSV.open("r", encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                crop_l = _ключ_мтн_назви(row.get("культура"))
                name_raw = str(row.get("назва_джерела") or "").strip()
                name_l = _ключ_мтн_назви(name_raw)
                v_from = _csv_float(row.get("мтн_від"))
                v_to = _csv_float(row.get("мтн_до"))
                if not crop_l or v_from is None or v_from <= 0:
                    continue
                v_mid = round((v_from + (v_to if (v_to is not None and v_to > 0) else v_from)) / 2.0, 2)
                rec = {
                    "m1000_g": v_mid,
                    "діапазон": [v_from, v_to if (v_to is not None and v_to > 0) else v_from],
                    "джерело": str(row.get("джерело") or "мтн_позицій.csv"),
                }
                if name_raw.startswith("*"):
                    species.setdefault(f"{crop_l}|{name_l}", rec)
                    species.setdefault(crop_l, rec)
                elif name_l:
                    exact[f"{crop_l}|{name_l}"] = rec
    except (OSError, ValueError):
        return {"exact": {}, "species": {}}
    return {"exact": exact, "species": species}


def _визначити_m1000(
    культура: str | None,
    v_cult: dict[str, Any] | None,
    seed_res: dict[str, Any] | None,
    memory: ПМ.FieldMemoryView,
) -> tuple[float | None, bool, str | None]:
    """Повертає `(m1000_g, орієнтовно, джерело)` з суворим пріоритетом без вигадування чисел."""
    if seed_res and isinstance(seed_res.get("m1000_g"), (int, float)) and float(seed_res["m1000_g"]) > 0:
        return round(float(seed_res["m1000_g"]), 2), False, str(seed_res.get("src") or "партія господарства")

    for ak in ("sowing.m1000_g", "seed.m1000_g", "sowing.mtn_g"):
        at = memory.atoms.get(ak)
        if at is not None:
            av = _fnum(at.value)
            if av is not None and av > 0:
                return round(av, 2), False, str(at.source_ref or ak)

    if v_cult:
        for ck in ("мтн_г", "m1000_g", "tkw_g"):
            cv = _fnum(v_cult.get(ck))
            if cv is not None and cv > 0:
                return round(cv, 2), False, str(v_cult.get("source_ref") or "сорти.json")

    csv_idx = _довідник_мтн_csv()
    crop_l = _ключ_мтн_назви(культура)
    c_candidates = [crop_l]
    if "озим" in crop_l and "пшениц" in crop_l:
        c_candidates.append("пшениця озима")
    if "ріпак" in crop_l:
        c_candidates.append("ріпак озимий")
    if "жито" in crop_l:
        c_candidates.append("жито озиме")
    if "гречк" in crop_l:
        c_candidates.append("гречка")
    if "соя" in crop_l or "сої" in crop_l:
        c_candidates.append("соя")
    if "горох" in crop_l:
        c_candidates.append("горох")
    if "соняш" in crop_l:
        c_candidates.append("соняшник")

    if v_cult and v_cult.get("назва"):
        vn = _ключ_мтн_назви(v_cult["назва"])
        for cc in c_candidates:
            hit = csv_idx["exact"].get(f"{cc}|{vn}")
            if hit:
                return float(hit["m1000_g"]), False, hit["джерело"]

    for cc in c_candidates:
        sp_hit = csv_idx["species"].get(f"{cc}|*") or csv_idx["species"].get(cc)
        if sp_hit:
            return float(sp_hit["m1000_g"]), True, sp_hit["джерело"]

    return None, False, None


def _тариф_сівби(op_rates: list[dict[str, Any]]) -> tuple[float | None, float | None]:
    for r in op_rates:
        if not isinstance(r, dict):
            continue
        op = str(r.get("operation") or "").lower()
        if "сів" in op or "посів" in op or "sow" in op:
            return _fnum(r.get("rate_uah_ha")), _fnum(r.get("fuel_l_ha"))
    return None, None


def _сівалка_vra(farm_machines: list[dict[str, Any]], machine_models: list[dict[str, Any]]) -> tuple[bool | None, int]:
    if not farm_machines:
        return None, 0
    mod_by_nm = {str(m.get("name") or "").strip().lower(): m for m in machine_models if isinstance(m, dict)}
    planter_cnt = 0
    vra_ok = False
    for fm in farm_machines:
        if not isinstance(fm, dict):
            continue
        op = str(fm.get("operation") or fm.get("category") or "").lower()
        nm = str(fm.get("name") or "").lower()
        if "сів" in op or "sow" in op or "сівалк" in nm or "planter" in nm:
            planter_cnt += 1
            mod = mod_by_nm.get(str(fm.get("model_name") or "").strip().lower())
            if bool(fm.get("vra_compatible") if "vra_compatible" in fm else (mod.get("vra_compatible") if mod else False)):
                vra_ok = True
    return (vra_ok if planter_cnt > 0 else None), planter_cnt


_МАКС_ЦІНА_НАСІННЯ_Т_ГРН = 250_000.0


def _зсунути_дату_в_межах(дата_iso: str | None, дні: int, мін_iso: str | None, макс_iso: str | None) -> str | None:
    if not дата_iso:
        return None
    try:
        dt = _дт.date.fromisoformat(дата_iso) + _дт.timedelta(days=int(дні))
        if мін_iso:
            d_min = _дт.date.fromisoformat(мін_iso)
            if dt < d_min:
                dt = d_min
        if макс_iso:
            d_max = _дт.date.fromisoformat(макс_iso)
            if dt > d_max:
                dt = d_max
        return dt.isoformat()
    except ValueError:
        return дата_iso


def _чи_рання_осіння_сівба(культура: str | None, дата_iso: str | None) -> bool:
    if not культура or not дата_iso or "озим" not in культура.lower():
        return False
    try:
        dt = _дт.date.fromisoformat(дата_iso)
    except ValueError:
        return False
    # Для озимого ріпаку рання сівба — до 15 серпня; для озимих колосових — до 22 вересня
    if "ріпак" in культура.lower():
        return (dt.month < 8) or (dt.month == 8 and dt.day <= 15)
    return (dt.month < 9) or (dt.month == 9 and dt.day <= 22)


def _підібрати_сорти_з_бд(культура: str | None, запит_ознаки: str | None = None) -> list[dict[str, Any]]:
    if not культура:
        return []
    небо = НР.завантажити_небо()
    за_культ = небо.get("cultivars_by_crop") or {}
    список: list[dict[str, Any]] = []
    for k_crop, items in за_культ.items():
        if НР._збіг_культури(культура, k_crop):
            список.extend(items)
    if not список:
        return []
    if not запит_ознаки:
        return список[:5]
    q_terms = [t.strip().lower() for t in str(запит_ознаки).replace(",", " ").split() if len(t.strip()) >= 3]
    знайдені: list[tuple[int, dict[str, Any]]] = []
    for item in список:
        ozn_blob = " ".join(f"{k}:{v}" for k, v in (item.get("ознаки_стійкості") or {}).items()).lower()
        score = sum(2 for qt in q_terms if qt in ozn_blob) + (1 if item.get("ознаки_стійкості") else 0)
        if score > 0:
            знайдені.append((score, item))
    знайдені.sort(key=lambda t: (-t[0], str(t[1].get("назва") or "")))
    return [t[1] for t in знайдені[:5]] or [x for x in список if x.get("ознаки_стійкості")][:3] or список[:3]


_КЕШ_ПРАВИЛ_ПОСІВУ: dict[tuple[Any, ...], dict[str, Any]] = {}


def _правила_посіву_кеш(memory: ПМ.FieldMemoryView, рік_плану: int) -> dict[str, Any]:
    ключ = (memory.field_id, memory.memory_revision, len(memory.soil_zones or ()), int(рік_плану))
    if ключ not in _КЕШ_ПРАВИЛ_ПОСІВУ:
        if len(_КЕШ_ПРАВИЛ_ПОСІВУ) >= 512:
            _КЕШ_ПРАВИЛ_ПОСІВУ.clear()
        _КЕШ_ПРАВИЛ_ПОСІВУ[ключ] = ПП.оцінити_правила_посіву(memory, target_season=рік_плану)
    return _КЕШ_ПРАВИЛ_ПОСІВУ[ключ]


class ПосівРозвязувач(РБ.БазовийРозвязувач):
    назва_профілю = "посів_варіанти"
    етап_ід: КП.StageId = "посів"
    версія_правил = f"{ВЕРСІЯ_МОДУЛЯ}+{ПП.ВЕРСІЯ_МОДУЛЯ}"
    читаю_з = ("crop_plan", "soil_moisture_profile", "phytosanitary_state", "residue_and_tillage_state")
    публікую_в_контекст = ("canopy_and_sowing", "harvest_and_release_window", "operations_resources_money")

    def побудувати_контекст(
        self,
        memory: ПМ.FieldMemoryView,
        *,
        cross_ctx: КП.ПланКонтекстПоля | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        рік_плану = int(kwargs.get("target_season") or (cross_ctx.season if cross_ctx else int(memory.season) + 1))
        patch: dict[str, Any] = {}
        if cross_ctx and "посів" in cross_ctx.applied_patches:
            patch.update(cross_ctx.applied_patches["посів"])
        if isinstance(kwargs.get("constraint_patch"), dict):
            patch.update(kwargs["constraint_patch"])

        crop_coup = (cross_ctx.couplings.get("crop_plan").value if (cross_ctx and cross_ctx.couplings.get("crop_plan")) else None) or {}
        moist_coup = (cross_ctx.couplings.get("soil_moisture_profile").value if (cross_ctx and cross_ctx.couplings.get("soil_moisture_profile")) else None) or {}
        phyto_coup = (cross_ctx.couplings.get("phytosanitary_state").value if (cross_ctx and cross_ctx.couplings.get("phytosanitary_state")) else None) or {}
        res_coup = (cross_ctx.couplings.get("residue_and_tillage_state").value if (cross_ctx and cross_ctx.couplings.get("residue_and_tillage_state")) else None) or {}

        культура = kwargs.get("культура") or crop_coup.get("crop_t")
        if not культура and memory.crop_history:
            культура = "Кукурудза"
        сценарій_погоди = str(kwargs.get("сценарій_погоди") or (cross_ctx.weather_scenario if cross_ctx else moist_coup.get("weather_scenario") or "нормальний"))
        правила_посіву = _правила_посіву_кеш(memory, рік_плану)
        return {
            "memory": memory,
            "cross_ctx": cross_ctx,
            "farm_preset": str(kwargs.get("farm_preset") or (getattr(cross_ctx, "farm_preset", None) if cross_ctx else None) or "збалансований"),
            "рік_плану": рік_плану,
            "культура": культура,
            "сценарій_погоди": сценарій_погоди,
            "правила_посіву": правила_посіву,
            "moist_coup": moist_coup,
            "phyto_coup": phyto_coup,
            "res_coup": res_coup,
            "patch": patch,
            "кількість_сівалок": kwargs.get("кількість_сівалок"),
            "seed_res_map": _ресурси_насіння_карта(kwargs.get("farm_resources")),
            "farm_machines": list(kwargs.get("farm_machines") or []),
            "machine_models": list(kwargs.get("machine_models") or []),
            "op_rates": list(kwargs.get("op_rates") or []),
        }

    def визначити_потреби(self, ctx: dict[str, Any]) -> list[dict[str, Any]]:
        к = ctx.get("культура") or "не визначено"
        return [
            КР.потреба(
                ід="sow_tech_window_density_cultivar",
                що=f"Узгодити сорт/гібрид, вікно, густоту висіву та протруєння для «{к}» ({ctx['рік_плану']})",
                стан=КР.ОБҐРУНТОВАНО if ctx.get("культура") else КР.НЕ_ОЦІНЕНО,
                підстава="Матриця норм D1/D2 (`сівба_плану.py`) + довідник `сорти.json` + стики вологи й фітосанітарії",
                джерела=["app/core/мозок/посів_правила.py", "сорти.json"],
            )
        ]

    def перевірити_ворота(self, ctx: dict[str, Any], потреби: list[dict[str, Any]]) -> dict[str, Any]:
        к = ctx.get("культура")
        if not к:
            return КР.ворота(КР.НЕ_ДОВЕДЕНО, "Культура плану не визначена у стику crop_plan", "посів_варіанти")
        записи_к = (ctx["правила_посіву"].get("page") or {}).get("культури") or {}
        є_к = any(НР._збіг_культури(к, kk) for kk in записи_к)
        if not є_к:
            return КР.ворота(КР.НЕ_ДОВЕДЕНО, f"Для культури «{к}» немає норм D1/книги сівби — без підставних чисел", "посів_правила")
        return КР.ворота(КР.ДОПУСТИМО, f"Правила посіву для «{к}» завантажено з мозку", "посів_правила")

    def оцінити_осі_та_варіанти(
        self,
        ctx: dict[str, Any],
        потреби: list[dict[str, Any]],
        ворота: dict[str, Any],
    ) -> list[dict[str, Any]]:
        к = ctx.get("культура")
        записи_к = ((ctx["правила_посіву"].get("page") or {}).get("культури") or {})
        пр: dict[str, Any] | None = None
        for kk, kv in записи_к.items():
            if НР._збіг_культури(к, kk):
                пр = kv
                break
        if not пр:
            return []

        patch = ctx["patch"]
        сцен = ctx["сценарій_погоди"]
        def_mm = float(ctx["moist_coup"].get("deep_moisture_deficit_mm") or 0.0)

        nv_obj = пр.get("норма_висіву") if isinstance(пр.get("норма_висіву"), dict) else {}
        ws_obj = пр.get("вікно_сівби") if isinstance(пр.get("вікно_сівби"), dict) else {}
        н_мін = пр.get("норма_мін") if пр.get("норма_мін") is not None else nv_obj.get("мін")
        н_опт = пр.get("норма_оптимум") if пр.get("норма_оптимум") is not None else nv_obj.get("оптимум")
        н_макс = пр.get("норма_макс") if пр.get("норма_макс") is not None else nv_obj.get("макс")
        вікно_від = пр.get("вікно_від") or ws_obj.get("від")
        вікно_до = пр.get("вікно_до") or ws_obj.get("до")
        базова_дата = patch.get("force_sowing_date") or пр.get("оптимальна_дата") or ws_obj.get("оптимальна_дата")

        # 1. Корекція строку сівби (за сигналом S4->S2 проти BYDV/WDV/Septoria або КК-1)
        sow_strategy = str(patch.get("sow_strategy") or "").strip()
        shift_days = int(patch.get("shift_sowing_window_days") or 0)
        prefer_earlier = bool(patch.get("prefer_earlier_maturity"))
        if sow_strategy == "late_sow_stale_seedbed":
            if not shift_days:
                shift_days = 12
            prefer_earlier = True
        дата_сівби = _зсунути_дату_в_межах(базова_дата, shift_days, вікно_від, вікно_до) if shift_days else базова_дата
        early_autumn = _чи_рання_осіння_сівба(к, дата_сівби)

        # 2. Корекція густоти висіву за вологою (S1->S2), НП-03 (S3->S2) або КК-1 (ранній конкурентний посів)
        густота = н_опт
        причина_густоти = "оптимум матриці D1 / книги"
        if isinstance(н_мін, (int, float)) and isinstance(н_опт, (int, float)):
            if sow_strategy == "early_sow_competitive":
                густота = round(float(н_опт) * 1.12)
                if isinstance(н_макс, (int, float)):
                    густота = min(густота, round(float(н_макс) * 1.05))
                причина_густоти = "підвищено (+12 %) для швидкого змикання рядків і конкуренції зі злаковими бур’янами (КК-1)"
            elif patch.get("reduce_density_for_canopy"):
                густота = round(float(н_мін) + 0.25 * (float(н_опт) - float(н_мін)))
                причина_густоти = "знижено в межах D1 для розвантаження мікроклімату стеблостою (НП-03)"
            elif сцен == "сухий" or def_mm >= 40.0:
                густота = round(float(н_мін) + 0.30 * (float(н_опт) - float(н_мін)))
                причина_густоти = f"адаптовано до вологозабезпечення (сценарій «{сцен}», дефіцит профілю {def_mm:.0f} мм)"

        частка_смуги = (
            round((float(густота) - float(н_мін)) / max(1.0, float(н_макс) - float(н_мін)), 3)
            if (isinstance(густота, (int, float)) and isinstance(н_мін, (int, float)) and isinstance(н_макс, (int, float)) and н_макс > н_мін)
            else None
        )

        # 3. Розумний підбір сорту/гібрида (`придатні_зоні_*.csv`, COBORU, ФАО×GDD×VPD, фотоперіод сої)
        req_trait = patch.get("require_genetic_trait")
        force_rec_id = patch.get("force_cultivar_rec_id")
        field_sho_hints: list[dict[str, Any]] = []
        for raw_sh in (ctx.get("phyto_coup") or {}).get("execution_insights") or []:
            if isinstance(raw_sh, dict) and raw_sh.get("умова"):
                field_sho_hints.append({"назва": raw_sh["умова"]})
        sho_atom = ctx["memory"].atoms.get("sho.history") or ctx["memory"].atoms.get("protection.sho_history")
        if sho_atom is not None and isinstance(sho_atom.value, list):
            for sh_it in sho_atom.value:
                if isinstance(sh_it, dict) and sh_it.get("назва"):
                    field_sho_hints.append(sh_it)
        розумний_підбір = ППД.підібрати_розумні_сорти(
            к,
            ctx["memory"],
            запит_ознаки=req_trait,
            історія_шо=field_sho_hints,
            сценарій_погоди=сцен,
            prefer_earlier=prefer_earlier,
            farm_seed_names=tuple((ctx.get("seed_res_map") or {}).keys()),
            force_rec_id=force_rec_id,
            топ_n=6,
        )
        сорти_канд = list(розумний_підбір.get("топ_кандидати") or []) or _підібрати_сорти_з_бд(к, req_trait)
        if prefer_earlier and сорти_канд and not розумний_підбір.get("модель_фао_спека_vpd"):
            def _rank_early(item: dict[str, Any]) -> tuple[int, float, str]:
                f_val = _fnum(item.get("фао"))
                if f_val is not None:
                    return (0, f_val, str(item.get("назва") or ""))
                st_txt = str(item.get("стиглість") or "").lower()
                r_st = 1 if ("ультра" in st_txt or "дуже ран" in st_txt) else (2 if "ран" in st_txt else (3 if "середньоран" in st_txt else 4))
                return (1, float(r_st), str(item.get("назва") or ""))
            сорти_канд = sorted(сорти_канд, key=_rank_early)
        обраний_сорт = сорти_канд[0] if сорти_канд else None
        if force_rec_id:
            for sc in сорти_канд:
                if sc.get("rec_id") == force_rec_id:
                    обраний_сорт = sc
                    break
        fao_model = розумний_підбір.get("модель_фао_спека_vpd")
        soy_model = розумний_підбір.get("модель_фотоперіоду_сої")
        if not shift_days and fao_model and fao_model.get("ризик_спеки_цвітіння") and int(fao_model.get("рекомендація_зсув_сівби_днів") or 0) < 0:
            # М'який зсув дати на раніший край вікна D1/D2 лише при стресі спеки/VPD у цвітінні кукурудзи
            дата_сівби = _зсунути_дату_в_межах(базова_дата, int(fao_model["рекомендація_зсув_сівби_днів"]), вікно_від, вікно_до)
        розумний_звіт = {
            "версія": ППД.ВЕРСІЯ_МОДУЛЯ,
            "статус": розумний_підбір.get("статус"),
            "агрозона": розумний_підбір.get("агрозона"),
            "широта_lat": розумний_підбір.get("широта_lat"),
            "джерело_зони": розумний_підбір.get("джерело_зони"),
            "обраний_назва": обраний_сорт.get("назва") if обраний_сорт else None,
            "обраний_бал": обраний_сорт.get("бал_підбору") if обраний_сорт else None,
            "розшифровка_балу": обраний_сорт.get("розшифровка_балу") if обраний_сорт else None,
            "придатний_зоні": обраний_сорт.get("придатний_зоні") if обраний_сорт else None,
            "coboru_докази": обраний_сорт.get("coboru_докази") if обраний_сорт else None,
            "ризик_досушування_дуваль": обраний_сорт.get("ризик_досушування_дуваль") if обраний_сорт else None,
            "підказки_книги_сівби": розумний_підбір.get("підказки_книги_сівби") or [],
            "топ_3_кандидати": [
                {
                    "назва": c.get("назва"),
                    "фао": c.get("фао"),
                    "група_стиглості_сої": c.get("група_стиглості_сої"),
                    "придатний_зоні": c.get("придатний_зоні"),
                    "бал_підбору": c.get("бал_підбору"),
                    "є_в_ресурсах_господарства": bool(c.get("є_в_ресурсах_господарства")),
                }
                for c in сорти_канд[:3]
            ],
        }

        ознаки_сорту = list((обраний_сорт.get("ознаки_стійкості") or {}).keys()) if (обраний_сорт and req_trait) else (
            list((обраний_сорт.get("ознаки_стійкості") or {}).keys()) if (обраний_сорт and patch.get("use_resistant_cultivar")) else []
        )
        протруйник = "цільовий фунгіцидно-інсектицидний протруйник" if patch.get("require_seed_treatment") else (
            "базовий фунгіцидний протруйник" if "озим" in str(к).lower() else None
        )
        # Матричний підбір д.р. протруйника (`пари_протруйників`, 452 пари по 7 культурах)
        seed_targets = [
            s for s in field_sho_hints
            if any(w in str(s.get("назва") or "").lower() for w in ("дрот", "elater", "fusar", "фузар", "pyth", "phytoph", "фітофт", "хрущ", "гриб"))
        ]
        if not seed_targets:
            seed_targets = [
                {"назва": "Дротяники (Elateridae)", "латина": "Elateridae spp.", "тип": "шкідник"},
                {"назва": "Фузаріоз насіння та сходів", "латина": "Fusarium spp.", "тип": "хвороба"},
                {"назва": "Фітофторозна гниль", "латина": "Phytophthora sojae", "тип": "хвороба"},
            ]
        протруйник_матриця = (
            ЗП.підібрати_протруйник_з_матриці(к, seed_targets)
            if (протруйник is not None or bool(field_sho_hints))
            else {"статус": "не_призначено", "культура_матриці": ЗП.нормалізувати_культуру_для_матриці(к), "рекомендовані_др": [], "покриті_цілі": {}, "джерела": []}
        )
        протруйник_др = list(протруйник_матриця.get("рекомендовані_др") or [])
        бункер_старту = "sow_1fert" if patch.get("require_starter_furrow_hopper") else "none"
        фао = обраний_сорт.get("фао") if обраний_сорт else None

        # 4. Фізична потреба насіння, реальна ціна з farm_resources (нуль вигаданих чисел і M1000!) та VRS
        raw_area = ctx["memory"].area_ha
        area_ha: float | None = float(raw_area) if (isinstance(raw_area, (int, float)) and float(raw_area) > 0) else None
        pu_obj = пр.get("посівна_одиниця") if isinstance(пр.get("посівна_одиниця"), dict) else {}
        pu_seeds = _fnum(pu_obj.get("насінин"))
        op_rate_ha, op_fuel_l = _тариф_сівби(ctx["op_rates"])
        planter_vra, planter_cnt = _сівалка_vra(ctx["farm_machines"], ctx["machine_models"])
        soil_zones_cnt = len(ctx["memory"].soil_zones or ())
        vrs_available = bool(soil_zones_cnt >= 2 and planter_vra is True)

        def _ціна_насіння(cand_name: str | None) -> dict[str, Any] | None:
            rmap = ctx["seed_res_map"]
            if not rmap:
                return None

            def _whole_word_match(needle: str, haystack: str) -> bool:
                if not needle or not haystack:
                    return False
                return bool(re.search(rf"(?<!\w){re.escape(needle)}(?!\w)", haystack))

            # 1. Пріоритет — точний збіг або збіг цілих слів за назвою сорту/гібрида
            if cand_name:
                low_c = str(cand_name).strip().lower()
                if low_c in rmap:
                    return rmap[low_c]
                for rk, rv in rmap.items():
                    if len(rk) >= 3 and (_whole_word_match(rk, low_c) or _whole_word_match(low_c, rk)):
                        return rv
            # 2. За назвою культури — лише точний збіг або збіг цілих слів (жодних «соя» ⊂ «сідон соя»)
            if к:
                low_k = str(к).strip().lower()
                if low_k in rmap:
                    return rmap[low_k]
                for rk, rv in rmap.items():
                    if len(rk) >= 3 and _whole_word_match(low_k, rk):
                        return rv
            return None

        # Будуємо 1 (при примусовому патчі сорту) або 3 змістовно різні варіанти посіву
        farm_preset = str(ctx.get("farm_preset") or "збалансований")
        if patch.get("force_cultivar_rec_id") or not isinstance(н_мін, (int, float)) or not isinstance(н_макс, (int, float)):
            variant_specs = [("Баланс", густота, причина_густоти, обраний_сорт, дата_сівби)]
        else:
            low_d = round(float(н_мін) + 0.20 * (float(н_макс) - float(н_мін)))
            hi_d = round(float(н_мін) + 0.80 * (float(н_макс) - float(н_мін)))
            early_c = next((c for c in сорти_канд if isinstance(c.get("фао"), (int, float)) and float(c["фао"]) <= 310), обраний_сорт)
            alt_c = сорти_канд[1] if len(сорти_канд) > 1 else обраний_сорт
            spec_bal = ("Баланс", густота, причина_густоти, обраний_сорт, дата_сівби)
            spec_stab = ("Стабільний (посухостійкий)", low_d, "нижній діапазон густоти D1 під дефіцит вологи", early_c, дата_сівби)
            spec_pot = ("Потенціал", hi_d, "верхній діапазон густоти D1 для поля високої сили", alt_c, дата_сівби)
            if farm_preset == "мінімум_ризику_в_посуху":
                variant_specs = [spec_stab, spec_bal, spec_pot]
            elif farm_preset == "максимум_маржі":
                variant_specs = [spec_pot, spec_bal, spec_stab]
            elif farm_preset == "оздоровлення_поля":
                res_c = max(
                    сорти_канд,
                    key=lambda c: len((c.get("ознаки_стійкості") or {}) if isinstance(c, dict) else {}),
                ) if сорти_канд else обраний_сорт
                spec_hlth = ("Оздоровлення (стійкий сорт, помірна густота)", low_d, "пріоритет генетичної стійкості та нижчої густоти стеблостою проти хвороб (НП-03)", res_c, дата_сівби)
                variant_specs = [spec_hlth, spec_bal, spec_pot]
            else:
                variant_specs = [spec_bal, spec_stab, spec_pot]

        cross_ctx_in = ctx.get("cross_ctx")
        bridge_sow = None
        if cross_ctx_in and getattr(cross_ctx_in, "loss_remaining_by_id", None):
            for lid, lrec in cross_ctx_in.loss_remaining_by_id.items():
                if lrec.get("етап_власник") == "посів":
                    if lid == "loss_sow_window" and дата_сівби:
                        cross_ctx_in.зафіксувати_закриття_втрати(
                            lid, етап="посів", опис=f"Оптимальне вікно посіву ({дата_сівби}) знімає втрату пізньої сівби"
                        )
                    elif lid == "loss_sow_drying_fao" and isinstance(фао, (int, float)) and float(фао) <= 320:
                        cross_ctx_in.зафіксувати_закриття_втрати(
                            lid, етап="посів", опис=f"Гібрид із ФАО {фао} зменшує збиральну вологість і витрати сушіння"
                        )
            bridge_sow = cross_ctx_in.зведення_закриття_для_етапу("посів", ("ротація",))

        from app.core.мозок import календар_вікон as _КВ
        ref_date = _КВ.ефективна_дата_сьогодні(getattr(ctx["memory"], "as_of_date", None)).isoformat()
        variants_out: list[dict[str, Any]] = []
        for idx_v, (v_label, v_dens, v_reason, v_cult, v_date) in enumerate(variant_specs):
            v_date_str = str(v_date)[:10] if v_date else ""
            is_past_sow = bool(len(v_date_str) == 10 and v_date_str[4] == "-" and len(ref_date) == 10 and v_date_str < ref_date)
            cal_warn = (
                f"Озимі / рекомендована дата сівби {v_date_str} уже минула станом на {ref_date} — уточніть факт осінньої сівби."
                if is_past_sow
                else None
            )
            v_band = (
                round((float(v_dens) - float(н_мін)) / max(1.0, float(н_макс) - float(н_мін)), 3)
                if (isinstance(v_dens, (int, float)) and isinstance(н_мін, (int, float)) and isinstance(н_макс, (int, float)) and н_макс > н_мін)
                else None
            )
            v_fao = v_cult.get("фао") if v_cult else None
            v_traits = list((v_cult.get("ознаки_стійкості") or {}).keys()) if (v_cult and (req_trait or patch.get("use_resistant_cultivar"))) else []
            v_pu_ha = round(float(v_dens) / pu_seeds, 3) if (isinstance(v_dens, (int, float)) and pu_seeds and pu_seeds > 0) else None
            v_pu_total = round(v_pu_ha * area_ha, 2) if (v_pu_ha is not None and area_ha is not None) else None
            seed_res = _ціна_насіння(v_cult.get("назва") if v_cult else None)
            seed_price_raw = seed_res["price_uah"] if seed_res else None
            price_unit = str((seed_res or {}).get("unit") or "").strip().lower()

            is_weight_unit = price_unit in ("т", "t", "тонна", "тонн", "кг", "kg")
            is_ha_unit = price_unit in ("га", "ha", "грн/га")
            m1000_g, m1000_approx, m1000_src = _визначити_m1000(к, v_cult, seed_res, ctx["memory"])
            no_germ_corr = False
            seed_kg_ha: float | None = None
            seed_t_ha: float | None = None
            seed_t_total: float | None = None
            seed_price_pu: float | None = None
            seed_price_t: float | None = None
            seed_cost_ha: float | None = None
            uncomputed_reason: str | None = None

            if isinstance(v_dens, (int, float)) and float(v_dens) > 0:
                norm_mln_ha = float(v_dens) / 1_000_000.0 if float(v_dens) >= 1000.0 else float(v_dens)
                if m1000_g is not None and m1000_g > 0:
                    germ = seed_res.get("germination_pct") if seed_res else None
                    pur = seed_res.get("purity_pct") if seed_res else None
                    if germ is None:
                        ga = ctx["memory"].atoms.get("sowing.germination_pct")
                        germ = _fnum(ga.value) if ga is not None else None
                    if pur is None:
                        pa = ctx["memory"].atoms.get("sowing.purity_pct")
                        pur = _fnum(pa.value) if pa is not None else None
                    denom = 1.0
                    if isinstance(germ, (int, float)) and 0 < float(germ) <= 100:
                        denom *= float(germ) / 100.0
                    if isinstance(pur, (int, float)) and 0 < float(pur) <= 100:
                        denom *= float(pur) / 100.0
                    if germ is None and pur is None:
                        no_germ_corr = True
                    seed_kg_ha = round((norm_mln_ha * m1000_g) / denom, 2)
                    seed_t_ha = round(seed_kg_ha / 1000.0, 4)
                    seed_t_total = round(seed_t_ha * area_ha, 3) if area_ha is not None else None

            if seed_res and seed_price_raw is not None:
                if is_weight_unit:
                    cand_price_t = round(float(seed_price_raw) * 1000.0, 2) if price_unit in ("кг", "kg") else float(seed_price_raw)
                    if cand_price_t > _МАКС_ЦІНА_НАСІННЯ_Т_ГРН:
                        seed_price_t = None
                        seed_cost_ha = None
                        uncomputed_reason = f"підозріла_одиниця_ціни_насіння ({seed_price_raw:g} грн/{price_unit} → {cand_price_t:,.0f} грн/т)"
                    elif m1000_g is None or seed_t_ha is None:
                        seed_price_t = cand_price_t
                        seed_cost_ha = None
                        uncomputed_reason = "відсутня_M1000"
                    else:
                        seed_price_t = cand_price_t
                        seed_cost_ha = round(seed_t_ha * seed_price_t, 2)
                elif is_ha_unit:
                    seed_cost_ha = round(float(seed_price_raw), 2)
                else:
                    seed_price_pu = float(seed_price_raw)
                    seed_cost_ha = round(v_pu_ha * seed_price_pu, 2) if v_pu_ha is not None else None

            sow_total_ha = (
                round(seed_cost_ha + float(op_rate_ha or 0.0), 2)
                if seed_cost_ha is not None
                else None
            )
            if uncomputed_reason == "відсутня_M1000":
                price_status = "не пораховано (відсутня МТН)"
            elif uncomputed_reason and uncomputed_reason.startswith("підозріла_одиниця_ціни_насіння"):
                price_status = "ціна потребує перевірки одиниці виміру"
            elif seed_cost_ha is not None and op_rate_ha is not None:
                price_status = "повна"
            elif seed_cost_ha is not None:
                price_status = "лише насіння (тариф сівби не вказано)"
            else:
                price_status = "ціна не вказана"
                if uncomputed_reason is None:
                    uncomputed_reason = "відсутня_ціна_насіння" if seed_price_raw is None else "відсутня_норма_сівби"

            stock_pu = seed_res["stock"] if seed_res else None
            if is_weight_unit:
                buy_qty = round(max(0.0, float(seed_t_total) - float(stock_pu or 0.0) - float((seed_res or {}).get("contract") or 0.0)), 3) if seed_t_total is not None else None
                buy_pu = None
            else:
                buy_pu = round(max(0.0, float(v_pu_total) - float(stock_pu or 0.0) - float((seed_res or {}).get("contract") or 0.0)), 2) if v_pu_total is not None else None
                buy_qty = buy_pu

            cold_risk = 0.42 if (shift_days < 0) else (0.34 if shift_days >= 14 else 0.16)
            drought_heat_risk = (0.48 if (v_band or 0.5) > 0.55 else 0.28) if сцен == "сухий" else (0.18 if сцен == "нормальний" else 0.14)
            if fao_model and fao_model.get("ризик_спеки_цвітіння"):
                drought_heat_risk = round(max(drought_heat_risk, 0.42 if (v_fao and fao_model.get("рекомендований_фао_макс") and float(v_fao) > float(fao_model["рекомендований_фао_макс"])) else 0.30), 3)
            biotic_vuln = 0.16 if (v_traits and протруйник) else (0.28 if (v_traits or (протруйник and not early_autumn)) else (0.54 if early_autumn else 0.42))
            density_risk = (
                0.46 if (сцен == "сухий" and (v_band or 0.5) > 0.55)
                else (0.44 if (сцен == "вологий" and (v_band or 0.5) > 0.65) else 0.16)
            ) if v_band is not None else None
            late_mat_risk = (0.48 if (isinstance(v_fao, (int, float)) and float(v_fao) >= 360) else 0.20) if v_fao is not None else (0.22 if вікно_до else None)
            v_dry = v_cult.get("ризик_досушування_дуваль") if v_cult else None
            if isinstance(v_dry, dict) and v_dry.get("високий_ризик_досушування"):
                late_mat_risk = round(max(float(late_mat_risk or 0.35), 0.55), 3)
            planter_conflict = 0.20 if (ctx.get("кількість_сівалок") or planter_cnt > 0) else None

            v_r1 = РЕ.побудувати_радар_ризиків(
                "посів",
                {
                    "холодний_ґрунт_і_вікно": {"значення": cold_risk, "статус": "known" if v_date else "partial", "драйвери": [f"дата сівби: {v_date or 'за температурою ґрунту'}"]},
                    "посуха_спека_цвітіння_gdd": {"значення": drought_heat_risk, "статус": "known", "драйвери": [f"сценарій: {сцен}", f"дефіцит профілю: {def_mm:.0f} мм"]},
                    "біотична_вразливість_сорту": {"значення": biotic_vuln, "статус": "known" if v_cult else "partial", "драйвери": v_traits[:2] or ["без спеціальної генетичної стійкості"]},
                    "ризик_густоти": {"значення": density_risk, "статус": "known" if density_risk is not None else "unknown", "драйвери": [v_reason]},
                    "пізнє_дозрівання_і_волога": {"значення": late_mat_risk, "статус": "known" if v_fao is not None else ("partial" if late_mat_risk is not None else "unknown")},
                    "конфлікт_сівалок": {"значення": planter_conflict, "статус": "known" if planter_conflict is not None else "unknown"},
                },
            )
            doc_support = round(0.40 + (0.20 if v_dens is not None else 0.0) + (0.20 if v_date is not None else 0.0) + (0.20 if v_cult is not None else 0.0), 3)
            v_r2 = РЕ.побудувати_радар_цінності(
                "посів",
                {
                    "агрономічна_відповідність_полю": {"значення": round(1.0 - max(cold_risk, biotic_vuln, density_risk or 0.2) * 0.75, 3), "статус": "known"},
                    "економічна_ефективність_маржа": {"значення": 0.76 if not patch.get("require_seed_treatment") else 0.72, "статус": "known" if sow_total_ha is not None else "partial"},
                    "стійкість_у_3_погодах": {"значення": round(1.0 - drought_heat_risk * 0.8, 3), "статус": "known"},
                    "спадкова_користь_t3": {"значення": 0.78 if v_traits else 0.62, "статус": "partial"},
                    "технологічна_здійсненність": {"значення": 0.86 if вікно_від else 0.70, "статус": "known"},
                    "узгодженість_із_пайплайном": {"значення": 0.88 if (бункер_старту != "none" or not patch) else 0.78, "статус": "known"},
                    "доказовість_опори": {"значення": doc_support, "статус": "known"},
                },
            )

            рішення_етапу = {
                "культура": к,
                "стратегія": v_label,
                "пресет_господарства": farm_preset,
                "сорт_гібрид": v_cult.get("назва") if (v_cult and (req_trait or patch.get("use_resistant_cultivar"))) else None,
                "сорт_кандидат_бд": v_cult.get("назва") if v_cult else None,
                "сорт_rec_id": v_cult.get("rec_id") if v_cult else None,
                "ознаки_стійкості": v_traits,
                "фао": v_fao,
                "вікно_від": вікно_від,
                "вікно_до": вікно_до,
                "дата_сівби": v_date,
                "дата_в_минулому": is_past_sow,
                "потрібно_уточнити_факт_озимини": is_past_sow,
                "попередження_календаря": cal_warn,
                "рання_осіння_сівба": early_autumn,
                "норма_насінин_га": v_dens,
                "норма_мін": н_мін,
                "норма_макс": н_макс,
                "частка_смуги_густоти": v_band,
                "посівна_одиниця": пр.get("посівна_одиниця"),
                "одиниця_ціни_насіння": (seed_res or {}).get("unit") if seed_res else None,
                "m1000_г": m1000_g,
                "m1000_орієнтовно": m1000_approx if m1000_g is not None else False,
                "m1000_джерело": m1000_src,
                "без_поправки_на_схожість": no_germ_corr if m1000_g is not None else False,
                "норма_кг_га": seed_kg_ha,
                "норма_т_га": seed_t_ha,
                "потреба_т": seed_t_total,
                "ціна_т_грн": seed_price_t,
                "норма_по_га": v_pu_ha,
                "потреба_по": v_pu_total,
                "залишок_складу_по": stock_pu,
                "докупити_по": buy_pu,
                "докупити_кількість": buy_qty,
                "ціна_по_грн": seed_price_pu,
                "вартість_насіння_грн_га": seed_cost_ha,
                "тариф_сівби_грн_га": op_rate_ha,
                "пальне_л_га": op_fuel_l,
                "вартість_посіву_грн_га": sow_total_ha,
                "статус_ціни": price_status,
                "причина_не_пораховано": uncomputed_reason,
                "орієнтовно_позначки": (["M1000 (видова оцінка)"] if (m1000_g is not None and m1000_approx) else []) + (["без поправки на схожість"] if (m1000_g is not None and no_germ_corr) else []),
                "vrs_доступне": vrs_available,
                "протруйник": протруйник,
                "протруйник_др": протруйник_др,
                "протруйник_матриця": протруйник_матриця,
                "режим_стартового_бункера": бункер_старту,
                "sow_strategy": sow_strategy or None,
                "stale_seedbed_burndown": sow_strategy == "late_sow_stale_seedbed",
                "require_starter_p_early_vigor": sow_strategy == "early_sow_competitive",
                "require_certified_clean_seed": bool(patch.get("require_certified_clean_seed") or sow_strategy == "early_sow_competitive"),
                "sowing_depth_cm": float(patch["min_sowing_depth_cm"]) if isinstance(patch.get("min_sowing_depth_cm"), (int, float)) else None,
                "seed_safener": patch.get("seed_safener") or patch.get("require_seed_safener"),
                "variety_tolerance_checked": bool(patch.get("variety_tolerance_checked") or patch.get("variety_trait")),
                "потрібна_перевірка_стійкості_сорту": bool(patch.get("require_variety_tolerance_check")),
                "вимога_стійкості_до_фузаріозу": bool(patch.get("require_fusarium_tolerant_variety")),
                "розумний_підбір_сорту": розумний_звіт,
                "модель_фао_спека_vpd": fao_model,
                "модель_фотоперіоду_сої": soy_model,
            }

            дії = [
                {
                    "тип": "посів",
                    "культура": к,
                    "дата_сівби": v_date,
                    "норма_насінин_га": v_dens,
                    "норма_по_га": v_pu_ha,
                    "сорт_гібрид": рішення_етапу["сорт_гібрид"] or рішення_етапу["сорт_кандидат_бд"],
                    "протруйник": протруйник,
                    "режим_стартового_бункера": бункер_старту,
                }
            ]
            вар = КР.варіант(
                ід=f"sow_{к}_{idx_v}_{v_date or 'soilT'}_{v_dens or 'na'}",
                назва=f"{v_label} · Посів «{к}»: {v_dens or 'н/д'} нас./га, дата {v_date or 'за T ґрунту'}",
                логіка=f"{v_reason}; протруйник: {протруйник or 'не призначено'}; ціна: {price_status}",
                дії=дії,
                потреби=потреби,
                перевірки=[
                    КР.перевірка(
                        "потреба",
                        "Відповідність вікну та густоті D1/D2",
                        КР.НЕ_ВИЯВЛЕНО,
                        підстава=f"Вікно: {вікно_від}..{вікно_до}; густота: {v_dens}",
                        джерело="app/core/мозок/посів_правила.py",
                    )
                ],
                гроші_=КР.гроші(
                    базова=float(sow_total_ha) if sow_total_ha is not None else 0.0,
                    можлива=float(sow_total_ha) if sow_total_ha is not None else 0.0,
                    без_ціни=() if sow_total_ha is not None else (uncomputed_reason or "ціна насіння/сівби не вказана",),
                    можлива_без_ціни=() if sow_total_ha is not None else (uncomputed_reason or "ціна насіння/сівби не вказана",),
                ),
                переваги=[v_reason] + ([f"Стійкість із сорти.json: {', '.join(v_traits)}"] if v_traits else []),
                стан="потребує перевірки (дата сівби минула)" if is_past_sow else "узгоджено",
            )
            КР.доповнити(
                вар,
                розвʼязувач="сівба",
                рівень_даних=КР.рівень_даних_поля(історія=bool(ctx["memory"].crop_history), аналіз=bool(ctx["memory"].soil_zones)),
                опори=[КР.опора("матриця посіву D1/D2 та сорти.json", КР.ДАНІ_ПОЛЯ)],
                закриває=[],
                відбиток="",
                поле=ctx["memory"].field_id,
                сезон=ctx["рік_плану"],
            )
            вар["рішення_етапу"] = рішення_етапу
            вар["радар_ризиків"] = v_r1
            вар["радар_цінності"] = v_r2
            вар["сигнали_перегляду"] = []
            вар["ризики"] = []
            вар["вигоди"] = []
            що_зібрати = []
            if is_past_sow:
                що_зібрати.append({
                    "канал": "факт_осінньої_сівби",
                    "назва": f"Уточнити, що фактично посіяно восени (оптимальна дата {v_date_str} уже минула станом на {ref_date})",
                })
            if planter_conflict is None:
                що_зібрати.append({"канал": "парк_сівалок", "назва": "Прив'язка сівалок господарства для розрахунку навантаження"})
            if uncomputed_reason == "відсутня_M1000":
                що_зібрати.append({"канал": "E3", "назва": f"Маса 1000 насінин (МТН, г) для партії «{к}» у Ресурсах"})
            if sow_total_ha is None:
                що_зібрати.append({"канал": "E3", "назва": "Ціна насіння у farm_resource та тариф сівби у farm_operation_rate"})
            вар["що_зібрати"] = що_зібрати
            вар["обмеження_для_наступних"] = {
                "частка_смуги_густоти": v_band,
                "режим_стартового_бункера": бункер_старту,
                "ознаки_стійкості": v_traits,
            }
            вар["закриття_втрат_поля"] = bridge_sow
            variants_out.append(вар)

        return variants_out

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
        if cross_ctx.loss_remaining_by_id:
            обраний["закриття_втрат_поля"] = cross_ctx.зведення_закриття_для_етапу("посів", ("ротація",))
        cross_ctx.опублікувати_стик(
            "canopy_and_sowing",
            {
                "crop": ріш["культура"],
                "variety": ріш["сорт_гібрид"],
                "variety_candidate_db": ріш["сорт_кандидат_бд"],
                "variety_rec_id": ріш["сорт_rec_id"],
                "genetic_traits": ріш["ознаки_стійкості"],
                "fao": ріш["фао"],
                "sowing_date": ріш["дата_сівби"],
                "window_from": ріш["вікно_від"],
                "window_to": ріш["вікно_до"],
                "early_autumn_sowing": ріш["рання_осіння_сівба"],
                "density_seeds_ha": ріш["норма_насінин_га"],
                "density_band_ratio": ріш["частка_смуги_густоти"],
                "seed_treatment": ріш["протруйник"],
                "seed_treatment_ais": ріш.get("протруйник_др") or [],
                "starter_hopper_mode": ріш["режим_стартового_бункера"],
                "sow_strategy": ріш.get("sow_strategy"),
                "stale_seedbed_burndown": bool(ріш.get("stale_seedbed_burndown")),
                "require_starter_p_early_vigor": bool(ріш.get("require_starter_p_early_vigor")),
                "require_certified_clean_seed": bool(ріш.get("require_certified_clean_seed")),
                "sowing_depth_cm": ріш.get("sowing_depth_cm"),
                "seed_safener": ріш.get("seed_safener"),
                "variety_tolerance_checked": bool(ріш.get("variety_tolerance_checked")),
                "require_variety_tolerance_check": bool(ріш.get("потрібна_перевірка_стійкості_сорту")),
                "require_fusarium_tolerant_variety": bool(ріш.get("вимога_стійкості_до_фузаріозу")),
                "agrozone": ((ріш.get("розумний_підбір_сорту") or {}).get("агрозона")),
                "cultivar_selection_score": ((ріш.get("розумний_підбір_сорту") or {}).get("обраний_бал")),
                "fao_heat_vpd_risk": ((ріш.get("модель_фао_спека_vpd") or {}).get("ризик_спеки_цвітіння")),
                "soybean_photoperiod_groups": ((ріш.get("модель_фотоперіоду_сої") or {}).get("допустимі_групи")),
            },
            status="known" if ріш["норма_насінин_га"] is not None else "partial",
            owner_stage="посів",
            version=self.версія_правил,
            provenance=("посів_правила.py", "сорти.json"),
        )
        cross_ctx.опублікувати_стик(
            "harvest_and_release_window",
            {
                "crop": ріш["культура"],
                "fao": ріш["фао"],
                "sowing_date": ріш["дата_сівби"],
                "late_maturity_risk": ((обраний["радар_ризиків"]["осі"].get("пізнє_дозрівання_і_волога") or {}).get("значення")),
            },
            status="partial",
            owner_stage="посів",
            version=self.версія_правил,
            provenance=("посів_правила.py", "сорти.json"),
        )
        prev_money = (cross_ctx.couplings.get("operations_resources_money").value if cross_ctx.couplings.get("operations_resources_money") else None) or {}
        sow_cost = ріш.get("вартість_посіву_грн_га")
        cross_ctx.опублікувати_стик(
            "operations_resources_money",
            {
                **prev_money,
                "seed_cost_uah_ha": ріш.get("вартість_насіння_грн_га"),
                "sowing_cost_uah_ha": sow_cost,
                "sowing_price_status": ріш.get("статус_ціни"),
                "sowing_uncomputed_reason": ріш.get("причина_не_пораховано"),
                "starter_combined_with_sowing": ріш["режим_стартового_бункера"] != "none",
            },
            status="known" if sow_cost is not None else "partial",
            owner_stage="посів",
            version=self.версія_правил,
            provenance=("посів_варіанти.py",),
        )

    def запропонувати_альтернативи_за_сигналом(
        self,
        memory: ПМ.FieldMemoryView,
        cross_ctx: КП.ПланКонтекстПоля,
        signal: КП.СигналПерегляду,
    ) -> list[dict[str, Any]]:
        """Генерує 2–3 узгоджені альтернативи посіву у відповідь на сигнал від `S4 Захист` або `S3 Живлення`."""
        patch = signal.constraint_patch or {}
        base_patch = dict(cross_ctx.applied_patches.get("посів") or {})
        crop_t = ((cross_ctx.couplings.get("crop_plan") and cross_ctx.couplings["crop_plan"].value) or {}).get("crop_t")
        альтернативи: list[dict[str, Any]] = []

        # 0) W13 КК-1: дві повноцінні гілки для проса / вівса / гречки через обмежену протизлакову хімію
        if patch.get("kk_code") == "KK1_GRASS_SOW_STRATEGY" or patch.get("sow_strategy_options"):
            return [
                {
                    "ід": "sow_alt_kk1_late_stale_seedbed",
                    "етап_власник": "посів",
                    "назва": "Пізній посів після фальшивого ложа (гліфосат) + скоростиглий сорт",
                    "пояснення": "Знімає першу хвилю злакових бур’янів до сівби та зберігає вікно жнив завдяки скоростиглому сорту.",
                    "constraint_patch": {**base_patch, "sow_strategy": "late_sow_stale_seedbed", "prefer_earlier_maturity": True, "shift_sowing_window_days": 12},
                },
                {
                    "ід": "sow_alt_kk1_early_competitive",
                    "етап_власник": "посів",
                    "назва": "Ранній посів (практика Власника): чисте насіння, +12 % густоти й старт фосфору",
                    "пояснення": "Допомагає культурі швидше зімкнути рядки й випередити злакові бур’яни без пізнього зсуву жнив.",
                    "constraint_patch": {**base_patch, "sow_strategy": "early_sow_competitive", "require_certified_clean_seed": True, "require_starter_furrow_hopper": True},
                },
            ]

        # 1) Гілка зі стійким сортом/гібридом із реального `сорти.json`
        trait_q = patch.get("require_genetic_trait")
        сорти = _підібрати_сорти_з_бд(crop_t, trait_q)
        if trait_q or сорти:
            top_c = сорти[0] if сорти else None
            c_name = top_c.get("назва") if top_c else "стійкий гібрид"
            c_ref = top_c.get("source_ref") if top_c else "сорти.json"
            альтернативи.append({
                "ід": f"sow_alt_cultivar_{top_c['rec_id'] if top_c else 'res'}",
                "етап_власник": "посів",
                "назва": f"Обрати стійкий сорт/гібрид «{c_name}» ({c_ref}) + цільовий протруйник",
                "пояснення": f"Підібрано генетичну стійкість із бази `сорти.json` проти сигналу «{signal.reason_human[:80]}».",
                "constraint_patch": {
                    **base_patch,
                    "use_resistant_cultivar": True,
                    "require_genetic_trait": trait_q or "стійкість",
                    "force_cultivar_rec_id": top_c.get("rec_id") if top_c else None,
                    "require_seed_treatment": True,
                },
            })

        # 1б) Гілка з ранішим ФАО / стиглістю за сигналом S6->S2 (`prefer_earlier_maturity`)
        if patch.get("prefer_earlier_maturity") and сорти:
            early_sorted = sorted(
                сорти,
                key=lambda item: (
                    0 if _fnum(item.get("фао")) is not None else 1,
                    float(_fnum(item.get("фао")) or 9999.0),
                    str(item.get("назва") or ""),
                ),
            )
            early_c = early_sorted[0]
            альтернативи.append({
                "ід": f"sow_alt_early_fao_{early_c.get('rec_id') or 'early'}",
                "етап_власник": "посів",
                "назва": f"Ранньостиглий гібрид/сорт «{early_c.get('назва')}» (ФАО {early_c.get('фао') or 'ранній'}) для звільнення поля під озимину",
                "пояснення": "Зсуває дозрівання і збирання на раніший термін за сигналом етапу S6 Збирання.",
                "constraint_patch": {
                    **base_patch,
                    "prefer_earlier_maturity": True,
                    "force_cultivar_rec_id": early_c.get("rec_id"),
                },
            })

        # 2) Гілка зі зсувом вікна сівби (проти осінніх переносників BYDV/WDV/TuYV або Septoria)
        if patch.get("shift_sowing_window_days") or "озим" in str(crop_t or "").lower():
            sh_d = int(patch.get("shift_sowing_window_days") or 12)
            альтернативи.append({
                "ід": f"sow_alt_shift_{sh_d}d",
                "етап_власник": "посів",
                "назва": f"Зсунути сівбу на +{sh_d} діб у межах вікна D1/D2 + інсектицидно-фунгіцидне протруєння",
                "пояснення": "Виводить сходи з піку осіннього льоту попелиць/цикадок та зменшує первинне осіннє ураження листя.",
                "constraint_patch": {
                    **base_patch,
                    "shift_sowing_window_days": sh_d,
                    "require_seed_treatment": True,
                },
            })

        # 3) Гілка зі стартовим бункером сівалки під локальний P+Zn або розвантаженням густоти стеблостою (НП-03)
        if patch.get("require_starter_furrow_hopper"):
            альтернативи.append({
                "ід": "sow_alt_starter_hopper",
                "етап_власник": "посів",
                "назва": "Увімкнути суміщений посів зі стартовим бункером добрив (стрічка/борозна 5×5)",
                "пояснення": "Знімає стартовий фосфорно-цинковий голод після немікоризного попередника без додаткового проходу техніки.",
                "constraint_patch": {
                    **base_patch,
                    "require_starter_furrow_hopper": True,
                },
            })

        if patch.get("reduce_density_for_canopy") or len(альтернативи) < 2:
            альтернативи.append({
                "ід": "sow_alt_moderate_canopy",
                "етап_власник": "посів",
                "назва": "Помірна густота в нижній третині діапазону D1 + протруєння насіння",
                "пояснення": "Знижує вологість у стеблостої (правило НП-03) і покращує вологозабезпечення на одну рослину.",
                "constraint_patch": {
                    **base_patch,
                    **patch,
                    "reduce_density_for_canopy": True,
                    "require_seed_treatment": True,
                },
            })

        return альтернативи[:3]


def оцінити_варіанти_посіву(
    memory: ПМ.FieldMemoryView,
    *,
    target_season: int | None = None,
    cross_ctx: КП.ПланКонтекстПоля | None = None,
    **kwargs: Any,
) -> dict[str, Any]:
    return ПосівРозвязувач().виконати(memory, cross_ctx=cross_ctx, target_season=target_season, **kwargs)
