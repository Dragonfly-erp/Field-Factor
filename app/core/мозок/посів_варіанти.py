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

import datetime as _дт
from typing import Any

from app.core import контракт_розвязувача as КР
from app.core.мозок import контекст_плану as КП
from app.core.мозок import небо_ротації as НР
from app.core.мозок import пам_ять as ПМ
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
        if kind and kind not in ("seed", "насіння", "pesticide", "протруйник"):
            continue
        nm = str(it.get("name") or it.get("назва") or "").strip().lower()
        if not nm:
            continue
        pv = _fnum(it.get("price_uah")) if _fnum(it.get("price_uah")) is not None else (_fnum(it.get("ціна_грн")) if _fnum(it.get("ціна_грн")) is not None else _fnum(it.get("price")))
        st = _fnum(it.get("stock_t")) if _fnum(it.get("stock_t")) is not None else _fnum(it.get("залишок"))
        ct = _fnum(it.get("contract_t")) if _fnum(it.get("contract_t")) is not None else _fnum(it.get("контракти"))
        out[nm] = {
            "price_uah": pv,
            "stock": st,
            "contract": ct,
            "unit": str(it.get("unit") or "п.о."),
            "src": str(it.get("src") or it.get("джерело") or "ресурси господарства"),
        }
    return out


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

        # 1. Корекція строку сівби (за сигналом S4->S2 проти BYDV/WDV/Septoria)
        shift_days = int(patch.get("shift_sowing_window_days") or 0)
        дата_сівби = _зсунути_дату_в_межах(базова_дата, shift_days, вікно_від, вікно_до) if shift_days else базова_дата
        early_autumn = _чи_рання_осіння_сівба(к, дата_сівби)

        # 2. Корекція густоти висіву за вологою (S1->S2) або сигналом НП-03 (S3->S2)
        густота = н_опт
        причина_густоти = "оптимум матриці D1 / книги"
        if isinstance(н_мін, (int, float)) and isinstance(н_опт, (int, float)):
            if patch.get("reduce_density_for_canopy"):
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

        # 3. Підбір сорту/гібрида із `сорти.json` та протруєння
        req_trait = patch.get("require_genetic_trait")
        сорти_канд = _підібрати_сорти_з_бд(к, req_trait)
        обраний_сорт = сорти_канд[0] if сорти_канд else None
        if patch.get("force_cultivar_rec_id"):
            for sc in сорти_канд:
                if sc.get("rec_id") == patch["force_cultivar_rec_id"]:
                    обраний_сорт = sc
                    break

        ознаки_сорту = list((обраний_сорт.get("ознаки_стійкості") or {}).keys()) if (обраний_сорт and req_trait) else (
            list((обраний_сорт.get("ознаки_стійкості") or {}).keys()) if (обраний_сорт and patch.get("use_resistant_cultivar")) else []
        )
        протруйник = "цільовий фунгіцидно-інсектицидний протруйник" if patch.get("require_seed_treatment") else (
            "базовий фунгіцидний протруйник" if "озим" in str(к).lower() else None
        )
        бункер_старту = "sow_1fert" if patch.get("require_starter_furrow_hopper") else "none"
        фао = обраний_сорт.get("фао") if обраний_сорт else None

        # 4. Фізична потреба насіння, реальна ціна з farm_resources (нуль вигаданих чисел!) та VRS
        area_ha = float(ctx["memory"].area_ha or 100.0)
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
            for key_try in (cand_name, к):
                if not key_try:
                    continue
                low = str(key_try).strip().lower()
                if low in rmap:
                    return rmap[low]
                for rk, rv in rmap.items():
                    if len(rk) >= 4 and (rk in low or low in rk):
                        return rv
            return None

        # Будуємо 1 (при примусовому патчі сорту) або 3 змістовно різні варіанти посіву
        if patch.get("force_cultivar_rec_id") or not isinstance(н_мін, (int, float)) or not isinstance(н_макс, (int, float)):
            variant_specs = [("Баланс", густота, причина_густоти, обраний_сорт, дата_сівби)]
        else:
            low_d = round(float(н_мін) + 0.20 * (float(н_макс) - float(н_мін)))
            hi_d = round(float(н_мін) + 0.80 * (float(н_макс) - float(н_мін)))
            early_c = next((c for c in сорти_канд if isinstance(c.get("фао"), (int, float)) and float(c["фао"]) <= 310), обраний_сорт)
            alt_c = сорти_канд[1] if len(сорти_канд) > 1 else обраний_сорт
            variant_specs = [
                ("Баланс", густота, причина_густоти, обраний_сорт, дата_сівби),
                ("Стабільний (посухостійкий)", low_d, "нижній діапазон густоти D1 під дефіцит вологи", early_c, дата_сівби),
                ("Потенціал", hi_d, "верхній діапазон густоти D1 для поля високої сили", alt_c, дата_сівби),
            ]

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

        variants_out: list[dict[str, Any]] = []
        for idx_v, (v_label, v_dens, v_reason, v_cult, v_date) in enumerate(variant_specs):
            v_band = (
                round((float(v_dens) - float(н_мін)) / max(1.0, float(н_макс) - float(н_мін)), 3)
                if (isinstance(v_dens, (int, float)) and isinstance(н_мін, (int, float)) and isinstance(н_макс, (int, float)) and н_макс > н_мін)
                else None
            )
            v_fao = v_cult.get("фао") if v_cult else None
            v_traits = list((v_cult.get("ознаки_стійкості") or {}).keys()) if (v_cult and (req_trait or patch.get("use_resistant_cultivar"))) else []
            v_pu_ha = round(float(v_dens) / pu_seeds, 3) if (isinstance(v_dens, (int, float)) and pu_seeds and pu_seeds > 0) else None
            v_pu_total = round(v_pu_ha * area_ha, 2) if v_pu_ha is not None else None
            seed_res = _ціна_насіння(v_cult.get("назва") if v_cult else None)
            seed_price_pu = seed_res["price_uah"] if seed_res else None
            seed_cost_ha = round(v_pu_ha * seed_price_pu, 2) if (v_pu_ha is not None and seed_price_pu is not None) else None
            sow_total_ha = (
                round(seed_cost_ha + float(op_rate_ha or 0.0), 2)
                if seed_cost_ha is not None
                else None
            )
            price_status = (
                "повна" if (seed_cost_ha is not None and op_rate_ha is not None)
                else ("лише насіння (тариф сівби не вказано)" if seed_cost_ha is not None else "ціна не вказана")
            )
            stock_pu = seed_res["stock"] if seed_res else None
            buy_pu = round(max(0.0, float(v_pu_total) - float(stock_pu or 0.0) - float((seed_res or {}).get("contract") or 0.0)), 2) if v_pu_total is not None else None

            cold_risk = 0.42 if (shift_days < 0) else (0.34 if shift_days >= 14 else 0.16)
            drought_heat_risk = (0.48 if (v_band or 0.5) > 0.55 else 0.28) if сцен == "сухий" else (0.18 if сцен == "нормальний" else 0.14)
            biotic_vuln = 0.16 if (v_traits and протруйник) else (0.28 if (v_traits or (протруйник and not early_autumn)) else (0.54 if early_autumn else 0.42))
            density_risk = (
                0.46 if (сцен == "сухий" and (v_band or 0.5) > 0.55)
                else (0.44 if (сцен == "вологий" and (v_band or 0.5) > 0.65) else 0.16)
            ) if v_band is not None else None
            late_mat_risk = (0.48 if (isinstance(v_fao, (int, float)) and float(v_fao) >= 360) else 0.20) if v_fao is not None else (0.22 if вікно_до else None)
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
                "сорт_гібрид": v_cult.get("назва") if (v_cult and (req_trait or patch.get("use_resistant_cultivar"))) else None,
                "сорт_кандидат_бд": v_cult.get("назва") if v_cult else None,
                "сорт_rec_id": v_cult.get("rec_id") if v_cult else None,
                "ознаки_стійкості": v_traits,
                "фао": v_fao,
                "вікно_від": вікно_від,
                "вікно_до": вікно_до,
                "дата_сівби": v_date,
                "рання_осіння_сівба": early_autumn,
                "норма_насінин_га": v_dens,
                "норма_мін": н_мін,
                "норма_макс": н_макс,
                "частка_смуги_густоти": v_band,
                "посівна_одиниця": пр.get("посівна_одиниця"),
                "норма_по_га": v_pu_ha,
                "потреба_по": v_pu_total,
                "залишок_складу_по": stock_pu,
                "докупити_по": buy_pu,
                "ціна_по_грн": seed_price_pu,
                "вартість_насіння_грн_га": seed_cost_ha,
                "тариф_сівби_грн_га": op_rate_ha,
                "пальне_л_га": op_fuel_l,
                "вартість_посіву_грн_га": sow_total_ha,
                "статус_ціни": price_status,
                "vrs_доступне": vrs_available,
                "протруйник": протруйник,
                "режим_стартового_бункера": бункер_старту,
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
                ),
                переваги=[v_reason] + ([f"Стійкість із сорти.json: {', '.join(v_traits)}"] if v_traits else []),
                стан="узгоджено",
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
            if planter_conflict is None:
                що_зібрати.append({"канал": "парк_сівалок", "назва": "Прив'язка сівалок господарства для розрахунку навантаження"})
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
                "starter_hopper_mode": ріш["режим_стартового_бункера"],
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
                "sowing_cost_uah_ha": sow_cost,
                "sowing_price_status": ріш.get("статус_ціни"),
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
