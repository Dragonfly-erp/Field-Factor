# -*- coding: utf-8 -*-
"""Хвиля 3А (`S4 Захист`): Живий крос-пов'язаний розв'язувач «захист_варіанти» за Контрактом v5.

Працює поверх доказового Неба ШО (`небо_ротації.py`), реального реєстру препаратів БД
(`registered_products_by_ai`, 5 052 препарати + 10 562 реєстрації), `діючі_речовини.json` (640 д.р.),
16 правил резистентності (`HRAC / FRAC / IRAC`) та фізико-хімічної післядії.

Читає стики: `crop_plan`, `canopy_and_sowing` (вмикає живий канал `E8` — стійкість сорту й протруйник!),
`nitrogen_and_fertility`, `residue_and_tillage_state`, `phytosanitary_state`.
Публікує стики: `phytosanitary_state`, `operations_resources_money`.

Емітує живі зворотні `СигналПерегляду` (§4.3 та §7.1.2 Постанови):
  1. `S4 Захист -> S1 Ротація` (`exclude_crops`): коли фізико-хімічна післядія ЗЗР поля = `ЗАБОРОНЕНО`
     або критичний ґрунтовий патоген / мульти-резистентність не перекривається хімічним захистом;
  2. `S4 Захист -> S2 Посів` (`require_genetic_trait` / `shift_sowing_window_days` / `require_seed_treatment`):
     при високому ризику BYDV/WDV/TuYV на ранній озимині або вовчка / склеротинії / фомозу / септоріозу без стійкого сорту;
  3. `S4 Захист -> S3 Живлення` (`cap_nitrogen_rate_kg_ha`): коли високий азот у вологий рік (`НП-03`) розганяє хвороби листя/колоса;
  4. `S4 Захист -> S5 Обробіток` (`incorporate_stubble`): коли поверхнева стерня несе критичний стерньовий інокулюм.
"""
from __future__ import annotations

from typing import Any

from app.core import контракт_розвязувача as КР
from app.core.мозок import контекст_плану as КП
from app.core.мозок import небо_ротації as НР
from app.core.мозок import пам_ять as ПМ
from app.core.мозок import радари_етапів as РЕ
from app.core.мозок import розвязувач_база as РБ
from app.core.мозок import ротація_варіанти as РВар

ВЕРСІЯ_МОДУЛЯ = "захист_варіанти/1.1-v5"


def _підібрати_сумісні_заходи_шо(
    ризики_неба: list[dict[str, Any]],
    заблоковані_соло_moa: list[str],
    небо: dict[str, Any],
) -> tuple[list[dict[str, Any]], int]:
    """Підбирає зареєстровані в БД заходи захисту під активні ШО з фільтрацією заблокованих соло-груп `HRAC/FRAC/IRAC`."""
    blocked_set = {str(m).upper() for m in заблоковані_соло_moa}
    cards_by_id = {str(c.get("id")): c for c in (небо.get("sho_cards") or [])}
    заходи_програми: list[dict[str, Any]] = []
    відфільтровано_через_moa = 0

    for r in ризики_неба[:6]:
        cid = str(r.get("шо_ід") or "")
        card = cards_by_id.get(cid)
        if not card:
            continue
        заходи_к = card.get("заходи") if isinstance(card.get("заходи"), list) else []
        обраний_з: dict[str, Any] | None = None
        for z in заходи_к:
            if not isinstance(z, dict):
                continue
            moas = [str(m).upper() for m in (z.get("moa_codes") or [])]
            # Якщо це соло-група і вона в списку заборонених через 2–3 сезони повторів — пропускаємо (сито С5 резистентності!)
            if len(moas) == 1 and moas[0] in blocked_set:
                відфільтровано_через_moa += 1
                continue
            обраний_з = z
            break
        if обраний_з is None and заходи_к and isinstance(заходи_к[0], dict):
            обраний_з = {
                **заходи_к[0],
                "попередження_moa": "Потрібна бакова суміш з альтернативним MoA через історію резистентності поля",
            }
        if обраний_з:
            заходи_програми.append({
                "ціль_шо": r.get("назва"),
                "латина": r.get("латина"),
                "клас_ризику": r.get("клас_ризику"),
                "речовина_або_схема": обраний_з.get("речовина"),
                "moa_codes": обраний_з.get("moa_codes") or [],
                "зареєстровані_препарати_бд": обраний_з.get("зареєстровані_препарати_бд") or [],
                "фаза": обраний_з.get("фаза") or r.get("фаза_контролю"),
                "джерело": обраний_з.get("джерело"),
            })
    return заходи_програми, відфільтровано_через_moa


class ЗахистРозвязувач(РБ.БазовийРозвязувач):
    назва_профілю = "захист_варіанти"
    етап_ід: КП.StageId = "захист"
    версія_правил = f"{ВЕРСІЯ_МОДУЛЯ}+{НР.ВЕРСІЯ_ДВИГУНА}"
    читаю_з = (
        "crop_plan",
        "canopy_and_sowing",
        "nitrogen_and_fertility",
        "residue_and_tillage_state",
        "phytosanitary_state",
    )
    публікую_в_контекст = ("phytosanitary_state", "operations_resources_money")

    def побудувати_контекст(
        self,
        memory: ПМ.FieldMemoryView,
        *,
        cross_ctx: КП.ПланКонтекстПоля | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        рік_плану = int(kwargs.get("target_season") or (cross_ctx.season if cross_ctx else int(memory.season) + 1))
        patch: dict[str, Any] = {}
        if cross_ctx and "захист" in cross_ctx.applied_patches:
            patch.update(cross_ctx.applied_patches["захист"])
        if isinstance(kwargs.get("constraint_patch"), dict):
            patch.update(kwargs["constraint_patch"])

        crop_coup = (cross_ctx.couplings.get("crop_plan").value if (cross_ctx and cross_ctx.couplings.get("crop_plan")) else None) or {}
        sow_coup = (cross_ctx.couplings.get("canopy_and_sowing").value if (cross_ctx and cross_ctx.couplings.get("canopy_and_sowing")) else None) or {}
        fert_coup = (cross_ctx.couplings.get("nitrogen_and_fertility").value if (cross_ctx and cross_ctx.couplings.get("nitrogen_and_fertility")) else None) or {}
        res_coup = (cross_ctx.couplings.get("residue_and_tillage_state").value if (cross_ctx and cross_ctx.couplings.get("residue_and_tillage_state")) else None) or {}
        phyto_coup = (cross_ctx.couplings.get("phytosanitary_state").value if (cross_ctx and cross_ctx.couplings.get("phytosanitary_state")) else None) or {}

        культура = kwargs.get("культура") or crop_coup.get("crop_t") or sow_coup.get("crop") or "Кукурудза"
        ост_рік = max(memory.crop_history) if memory.crop_history else None
        попередник = crop_coup.get("predecessor") or (memory.crop_history.get(ост_рік) if ост_рік is not None else None)
        сцен = str(kwargs.get("сценарій_погоди") or (cross_ctx.weather_scenario if cross_ctx else "нормальний"))
        журнал_ззр = kwargs.get("журнал_ззр") if kwargs.get("журнал_ззр") is not None else РВар._витягти_журнал_ззр(memory, рік_плану)

        return {
            "memory": memory,
            "cross_ctx": cross_ctx,
            "рік_плану": рік_плану,
            "культура": культура,
            "попередник": попередник,
            "сценарій_погоди": сцен,
            "журнал_ззр": журнал_ззр,
            "ph_ґрунту": kwargs.get("ph_ґрунту") if kwargs.get("ph_ґрунту") is not None else РВар._витягти_ph_поля(memory),
            "ор_відс": kwargs.get("ор_відс") if kwargs.get("ор_відс") is not None else РВар._витягти_ор_поля(memory),
            "обробіток": kwargs.get("обробіток") or res_coup.get("tillage_system"),
            "crop_coup": crop_coup,
            "sow_coup": sow_coup,
            "fert_coup": fert_coup,
            "res_coup": res_coup,
            "phyto_coup": phyto_coup,
            "patch": patch,
            "farm_resources": list(kwargs.get("farm_resources") or []),
            "op_rates": list(kwargs.get("op_rates") or []),
        }

    def визначити_потреби(self, ctx: dict[str, Any]) -> list[dict[str, Any]]:
        к = ctx["культура"]
        return [
            КР.потреба(
                ід="prot_program_moa_carryover",
                що=f"Побудувати доказовий захист «{к}» ({ctx['рік_плану']}) із контролем післядії, MoA-резистентності та генетики S2",
                стан=КР.ОБҐРУНТОВАНО,
                підстава="Небо ШО Хвилі 2.5 (`ваги.py`) + 5 052 препарати БД + 16 правил HRAC/FRAC/IRAC",
                джерела=["app/core/мозок/небо_ротації.py", "app/core/вибір_захисту.py", "правила_резистентності.json"],
            )
        ]

    def перевірити_ворота(self, ctx: dict[str, Any], потреби: list[dict[str, Any]]) -> dict[str, Any]:
        # Попередньо перевіряємо фізико-хімічні ворота післядії з журналу ЗЗР поля!
        небо = НР.завантажити_небо()
        післядія = НР.оцінити_післядію_фізико_хімічно(
            культура=ctx["культура"],
            рік_плану=ctx["рік_плану"],
            журнал_ззр=ctx["журнал_ззр"],
            ph_ґрунту=ctx["ph_ґрунту"],
            ор_відс=ctx["ор_відс"],
            обробіток=ctx["обробіток"],
            сценарій_погоди=ctx["сценарій_погоди"],
            опади_після_внесення_мм=None,
            небо=небо,
        )
        ctx["_попередня_післядія"] = післядія
        if післядія["вердикт_воріт"] == "ЗАБОРОНЕНО":
            причини = "; ".join(p.get("назва", "") for p in (післядія.get("події_ризику") or [])[:2])
            return КР.ворота(
                КР.НЕПРИДАТНО,
                f"Фізико-хімічна післядія ЗЗР ЗАБОРОНЯЄ сівбу «{ctx['культура']}»: {причини}",
                "небо_ротації:фізика_післядії",
            )
        return КР.ворота(
            КР.ДОПУСТИМО,
            f"Ворота післядії пройдено ({післядія['вердикт_воріт']})",
            "небо_ротації:фізика_післядії",
        )

    def оцінити_осі_та_варіанти(
        self,
        ctx: dict[str, Any],
        потреби: list[dict[str, Any]],
        ворота: dict[str, Any],
    ) -> list[dict[str, Any]]:
        небо = НР.завантажити_небо()
        к = ctx["культура"]
        sow_c = ctx["sow_coup"]
        fert_c = ctx["fert_coup"]

        # Передаємо реальний сорт, ознаки стійкості та протруйник з S2 у канал `E8` Неба ШО!
        ландшафт_і_сорт: dict[str, Any] = {}
        if sow_c.get("variety") or sow_c.get("genetic_traits") or sow_c.get("seed_treatment"):
            ландшафт_і_сорт = {
                "сорт": sow_c.get("variety") or sow_c.get("variety_candidate_db"),
                "стійкості": list(sow_c.get("genetic_traits") or []),
                "протруйник": sow_c.get("seed_treatment"),
            }

        план_3р = ctx["crop_coup"].get("plan_3y") or {ctx["рік_плану"]: к}
        небо_оц = НР.оцінити_ризики_неба(
            культура=к,
            попередник=ctx["попередник"],
            історія=ctx["memory"].crop_history or {},
            рік_плану=ctx["рік_плану"],
            ph_ґрунту=ctx["ph_ґрунту"],
            ор_відс=ctx["ор_відс"],
            обробіток=ctx["обробіток"],
            журнал_ззр=ctx["журнал_ззр"],
            сценарій_погоди=ctx["сценарій_погоди"],
            роки_плану=sorted(int(y) for y in план_3р.keys() if str(y).isdigit()),
            планові_культури={int(y): str(v) for y, v in план_3р.items() if str(y).isdigit()},
            ландшафт_і_сорт=ландшафт_і_сорт or None,
        )

        післядія = небо_оц["післядія"]
        резист = небо_оц["резистентність"]
        заблок_moa = list(резист.get("заборонити_соло_групи") or [])
        заходи, відфільтровано_moa = _підібрати_сумісні_заходи_шо(небо_оц["ризики"], заблок_moa, небо)

        # Перевірка післядії запланованих гербіцидів на наступну культуру `t+1`
        наст_культура = план_3р.get(ctx["рік_плану"] + 1) or план_3р.get(str(ctx["рік_плану"] + 1))
        ризик_наст_післядії = 0.28 if (наст_культура and not НР._збіг_культури(к, наст_культура)) else 0.14

        # ЕМІСІЯ ЖИВИХ ЗВОРОТНИХ СИГНАЛІВ `СигналПерегляду` (§4.3 Постанови)
        сигнали: list[КП.СигналПерегляду] = []

        # 1) S4 -> S1 Ротація: блокуюча післядія ЗЗР АБО некерований ґрунтовий патоген (кила при кислому pH / критичний ґрунтовий пул без хімконтролю)
        if післядія["вердикт_воріт"] == "ЗАБОРОНЕНО":
            прич = "; ".join(p.get("назва", "") for p in (післядія.get("події_ризику") or [])[:2])
            сигнали.append(
                КП.створити_сигнал_перегляду(
                    severity="блокуючий_конфлікт",
                    emitter_stage="захист",
                    target_stage="ротація",
                    target_decision_ref="crop",
                    reason_human=f"Фізико-хімічна післядія ЗЗР поля блокує «{к}»: {прич}. Потрібна заміна культури в S1.",
                    evidence_refs=("небо_ротації:фізика_післядії", "діючі_речовини.json", "інтервали_сівозміни.json"),
                    quantified_impact={"risk_delta": -0.65, "blocked_crop": к},
                    constraint_patch={"exclude_crops": [к]},
                )
            )
        else:
            # Перевірка некерованих хімією ґрунтових патогенів (напр. кила ріпаку при pH < 5.6 + високий пул plasmodiophora, або вовчок/склеротинія при монокультурі)
            t0_pools = (РВар._стан_року_з_неба(небо_оц["стан_у_часі"], ctx["рік_плану"]).get("inoculum_pools") or {})
            if "ріпак" in к.lower() and isinstance(ctx["ph_ґрунту"], (int, float)) and ctx["ph_ґрунту"] < 5.5 and float(t0_pools.get("plasmodiophora") or 0.0) >= 0.35:
                сигнали.append(
                    КП.створити_сигнал_перегляду(
                        severity="високий_ризик",
                        emitter_stage="захист",
                        target_stage="ротація",
                        target_decision_ref="crop",
                        reason_human=(
                            f"Критичний ризик кили капустяних (Plasmodiophora brassicae) на кислому ґрунті pH={ctx['ph_ґрунту']:.2f} "
                            f"(хімічний захист по вегетації не діє) — рекомендовано замінити ріпак у S1."
                        ),
                        evidence_refs=("IOR_rzepak_doradcy_2019:p42", "soil_lab_ph"),
                        quantified_impact={"risk_delta": -0.40, "blocked_crop": к},
                        constraint_patch={"exclude_crops": [к]},
                    )
                )

        # 2) S4 -> S2 Посів:
        # (а) Віруси з переносниками (BYDV / WDV / TuYV / попелиці / цикадки) на ранній озимині без зсуву вікна чи протруйника
        вірус_пік = float(небо_оц["радар"].get("вірусні_з_переносниками") or 0.0)
        early_sow = bool(sow_c.get("early_autumn_sowing"))
        has_seed_trt = bool(sow_c.get("seed_treatment") and "інсектицид" in str(sow_c.get("seed_treatment")).lower())
        if "озим" in к.lower() and (early_sow or вірус_пік >= 0.38) and not has_seed_trt:
            сигнали.append(
                КП.створити_сигнал_перегляду(
                    severity="високий_ризик",
                    emitter_stage="захист",
                    target_stage="посів",
                    target_decision_ref="sowing_date_and_seed_treatment",
                    reason_human=(
                        f"Ризик осіннього зараження вірусами (BYDV/WDV/TuYV, бал {вірус_пік:.2f}) на «{к}»: "
                        f"зсунути сівбу від раннього вікна та додати інсектицидно-фунгіцидне протруєння."
                    ),
                    evidence_refs=("AHDB_IRAG2_2021", "IOR_pszenica_2017:p84"),
                    quantified_impact={"risk_delta": -0.20, "days_shift": 12},
                    constraint_patch={"shift_sowing_window_days": 12, "require_seed_treatment": True},
                )
            )

        # (б) Високий тиск вовчка / склеротинії / фомозу / септоріозу без підібраної генетичної стійкості з `сорти.json`
        наявні_ознаки = list(sow_c.get("genetic_traits") or [])
        if not наявні_ознаки:
            for r in небо_оц["ризики"]:
                lat_l = str(r.get("латина") or "").lower()
                nm_l = str(r.get("назва") or "").lower()
                rb = float(r.get("ризик_бал") or 0.0)
                if rb < 0.48:
                    continue
                trait_needed = None
                if "orobanche" in lat_l or "вовчок" in nm_l:
                    trait_needed = "вовчок стійкість гербіцид"
                elif "sclerotinia" in lat_l or "склеротин" in nm_l:
                    trait_needed = "склеротин хвороб стійкість"
                elif "leptosphaeria" in lat_l or "фомоз" in nm_l:
                    trait_needed = "фомоз хвороб стійкість"
                elif "septoria" in lat_l or "септоріоз" in nm_l or "fusarium" in lat_l:
                    trait_needed = "хвороб стійкість"
                if trait_needed:
                    сигнали.append(
                        КП.створити_сигнал_перегляду(
                            severity="високий_ризик",
                            emitter_stage="захист",
                            target_stage="посів",
                            target_decision_ref="hybrid.genetic_trait",
                            reason_human=(
                                f"Високий тиск «{r.get('назва')}» (бал {rb:.2f}) без генетичного захисту: "
                                f"підібрати стійкий сорт/гібрид із `сорти.json` та протруєння насіння."
                            ),
                            evidence_refs=(str(r.get("шо_ід") or "sho_card"), "сорти.json"),
                            quantified_impact={"risk_delta": -0.18},
                            constraint_patch={"require_genetic_trait": trait_needed, "require_seed_treatment": True},
                        )
                    )
                    break

        # 3) S4 -> S3 Живлення: високий азот (>100 кг/га) у вологий рік розганяє хвороби листя й колоса (НП-03)
        n_rate = fert_c.get("N_rate_kg_ha")
        leaf_risk = max(float(небо_оц["радар"].get("рештково_стерньові") or 0.0), float(небо_оц["радар"].get("повітряні_регіональні") or 0.0))
        if isinstance(n_rate, (int, float)) and float(n_rate) > 100.0 and ctx["сценарій_погоди"] == "вологий" and leaf_risk >= 0.45 and not fert_c.get("split_nitrogen"):
            cap_rec = 85.0 if "пшениц" in к.lower() else 95.0
            сигнали.append(
                КП.створити_сигнал_перегляду(
                    severity="високий_ризик",
                    emitter_stage="захист",
                    target_stage="живлення",
                    target_decision_ref="N_rate",
                    reason_human=(
                        f"Тиск листово-стеблових хвороб ({leaf_risk:.2f}) у вологий рік посилюється високою дозою N={n_rate:.0f} кг/га (НП-03): "
                        f"обмежити N ≤ {cap_rec:.0f} кг/га та перейти на дрібне внесення."
                    ),
                    evidence_refs=("НП-03", "AHDB_WB_DMG_2019:Table1"),
                    quantified_impact={"risk_delta": -0.15, "N_cap_rec": cap_rec},
                    constraint_patch={"cap_nitrogen_rate_kg_ha": cap_rec, "split_nitrogen": True},
                )
            )

        # 4) S4 -> S5 Обробіток: критичний стерньовий інокулюм на поверхні (обробляється навіть коли S5 = not_implemented)
        if float(небо_оц["радар"].get("рештково_стерньові") or 0.0) >= 0.60 and ctx.get("обробіток") != "оранка":
            сигнали.append(
                КП.створити_сигнал_перегляду(
                    severity="оптимізація",
                    emitter_stage="захист",
                    target_stage="обробіток",
                    target_decision_ref="tillage.residue_management",
                    reason_human="Високий стерньовий інокулюм попередника — рекомендовано подрібнення й заробку решток на етапі S5 Обробіток.",
                    evidence_refs=("NDSU_PP1249", "IOR_kukurydza_2019:Tabela32"),
                    quantified_impact={"risk_delta": -0.16},
                    constraint_patch={"incorporate_stubble": True},
                )
            )

        # Подвійні радари S4 Захист (6 осей Радара 1 ↓ та 7 осей Радара 2 ↑)
        raw_peak_sho = max(
            (
                float(небо_оц["радар"][ax])
                for ax in (
                    "ґрунтові_хвороби",
                    "рештково_стерньові",
                    "повітряні_регіональні",
                    "вірусні_з_переносниками",
                    "нематоди",
                    "ґрунтові_шкідники",
                    "решткові_шкідники",
                    "мігруючі_шкідники",
                    "буряни",
                    "паразитичні_і_падалиця",
                )
            ),
            default=0.25,
        )
        # Якщо програма захисту підібрана і немає блокуючої післядії — залишковий ризик нижчий за необроблений фон!
        покриття_заходами = min(0.45, 0.08 * len(заходи) + (0.10 if наявні_ознаки else 0.0) + (0.06 if sow_c.get("seed_treatment") else 0.0))
        залишковий_шо = round(max(0.10, raw_peak_sho * (1.0 - покриття_заходами)), 3)
        moa_press = float(резист["ризик_бал"]) if резист["статус"] == "known" else None
        carry_cur_or_next = (
            0.90
            if післядія["вердикт_воріт"] == "ЗАБОРОНЕНО"
            else (0.52 if післядія["вердикт_воріт"] == "УМОВНО" else (ризик_наст_післядії if післядія["вердикт_воріт"] == "ДОПУСТИМО" else None))
        )
        phyto_compat = 0.78 if післядія["вердикт_воріт"] == "ЗАБОРОНЕНО" else (0.38 if післядія["вердикт_воріт"] == "УМОВНО" else 0.14)
        wx_window_risk = 0.42 if ctx["сценарій_погоди"] == "вологий" else (0.32 if ctx["сценарій_погоди"] == "сухий" else 0.18)
        bee_reg_risk = 0.28 if any(w in к.lower() for w in ("ріпак", "соняшник", "соя", "горох")) else 0.12

        радар_1 = РЕ.побудувати_радар_ризиків(
            "захист",
            {
                "залишковий_ризик_шо": {"значення": залишковий_шо, "статус": "known", "драйвери": [z["ціль_шо"] for z in заходи[:3]]},
                "тиск_резистентності_moa": {"значення": moa_press, "статус": "known" if moa_press is not None else "unknown", "драйвери": заблок_moa[:4]},
                "післядія_на_наступні_культури": {"значення": carry_cur_or_next, "статус": "known" if carry_cur_or_next is not None else "unknown", "драйвери": [f"ворота: {післядія['вердикт_воріт']}"]},
                "фітотоксичність_і_сумісність": {"значення": phyto_compat, "статус": "known" if післядія["вердикт_воріт"] != "НЕ_ВІДОМО" else "partial"},
                "погодний_ризик_вікна": {"значення": wx_window_risk, "статус": "known", "драйвери": [f"сценарій: {ctx['сценарій_погоди']}"]},
                "регламент_і_бджоли": {"значення": bee_reg_risk, "статус": "known", "драйвери": ["цвітіння ентомофільної культури — нічні обробки"] if bee_reg_risk > 0.2 else []},
            },
        )

        # Жодних вигаданих цін ЗЗР (Фаза 0 п. 3а): рахуємо лише за реальними цінами з farm_resources; немає цін -> None
        res_pest_by_nm = {
            str(x.get("name") or x.get("назва") or "").strip().lower(): x
            for x in (ctx.get("farm_resources") or [])
            if isinstance(x, dict) and str(x.get("kind") or "").lower() in ("", "pesticide", "ззр", "захист")
        }
        spray_rate_ha = None
        for r_op in (ctx.get("op_rates") or []):
            if isinstance(r_op, dict) and "обприск" in str(r_op.get("operation") or "").lower():
                rv = r_op.get("rate_uah_ha")
                if isinstance(rv, (int, float)):
                    spray_rate_ha = float(rv)
                    break

        priced_ops: list[float] = []
        for z in заходи:
            prods = z.get("зареєстровані_препарати_бд") or []
            p_hit = None
            for p_item in prods:
                p_nm = str(p_item.get("назва") if isinstance(p_item, dict) else p_item).strip().lower()
                if p_nm in res_pest_by_nm:
                    p_hit = res_pest_by_nm[p_nm]
                    break
            if p_hit is not None:
                pv = p_hit.get("price_uah_ha") if isinstance(p_hit.get("price_uah_ha"), (int, float)) else None
                if pv is not None:
                    priced_ops.append(float(pv) + float(spray_rate_ha or 0.0))

        all_priced = bool(заходи) and (len(priced_ops) == len(заходи))
        prot_cost_base: float | None = round(sum(priced_ops), 2) if all_priced else None
        prot_cost_cond: float | None = None
        prot_price_status = "повна" if all_priced else ("часткова (бракує цін ЗЗР)" if priced_ops else "ціна не вказана")

        радар_2 = РЕ.побудувати_радар_цінності(
            "захист",
            {
                "агрономічна_відповідність_полю": {"значення": 0.15 if ворота["стан"] == КР.НЕПРИДАТНО else round(1.0 - залишковий_шо * 0.75, 3), "статус": "known"},
                "економічна_ефективність_маржа": {
                    "значення": round(max(0.20, 0.88 - (prot_cost_base / 12000.0)), 3) if prot_cost_base is not None else None,
                    "статус": "known" if prot_cost_base is not None else "unknown",
                },
                "стійкість_у_3_погодах": {"значення": round(1.0 - wx_window_risk * 0.75, 3), "статус": "known"},
                "спадкова_користь_t3": {"значення": 0.82 if not заблок_moa else 0.58, "статус": "known"},
                "технологічна_здійсненність": {"значення": 0.12 if ворота["стан"] == КР.НЕПРИДАТНО else 0.85, "статус": "known"},
                "узгодженість_із_пайплайном": {"значення": 0.18 if ворота["стан"] == КР.НЕПРИДАТНО else (0.56 if сигнали else 0.90), "статус": "known"},
                "доказовість_опори": {"значення": небо_оц["упевненість_частка"], "статус": "known"},
            },
        )

        рішення_етапу = {
            "культура": к,
            "вердикт_післядії": післядія["вердикт_воріт"],
            "заблоковані_соло_moa": заблок_moa,
            "відфільтровано_соло_moa_кандидатів": відфільтровано_moa,
            "заходи_програми": заходи,
            "базова_вартість_грн_га": prot_cost_base,
            "умовна_вартість_грн_га": prot_cost_cond,
            "статус_ціни": prot_price_status,
        }

        вар = КР.варіант(
            ід=f"prot_{к}_{ctx['сценарій_погоди']}_{len(заходи)}ops",
            назва=f"Захист «{к}»: {len(заходи)} цільових заходів із реєстру БД (MoA-фільтр: {len(заблок_moa)} груп)",
            логіка=f"Післядія: {післядія['вердикт_воріт']}; відсіяно соло-MoA повторів: {відфільтровано_moa}; ціна: {prot_price_status}",
            дії=[{"тип": "захист", **z} for z in заходи] or [{"тип": "захист", "ціль_шо": "базовий гербіцидний контроль", "культура": к}],
            потреби=потреби,
            перевірки=[
                КР.перевірка(
                    "потреба",
                    "Фізико-хімічна післядія та антирезистентне сито MoA",
                    КР.ПІДТВЕРДЖЕНО if ворота["стан"] == КР.НЕПРИДАТНО else КР.НЕ_ВИЯВЛЕНО,
                    рівень="високий" if ворота["стан"] == КР.НЕПРИДАТНО else None,
                    підстава=f"Ворота післядії: {післядія['вердикт_воріт']}; заблоковані соло-MoA: {', '.join(заблок_moa) or 'немає'}",
                    джерело="app/core/мозок/небо_ротації.py + правила_резистентності.json",
                )
            ],
            гроші_=КР.гроші(
                базова=float(prot_cost_base) if prot_cost_base is not None else 0.0,
                можлива=float(prot_cost_cond) if prot_cost_cond is not None else (float(prot_cost_base) if prot_cost_base is not None else 0.0),
            ),
            переваги=[f"Підібрано зареєстровані д.р./препарати БД із ротацією MoA (відсіяно повторів: {відфільтровано_moa})"],
            стан="потребує перевірки" if (ворота["стан"] == КР.НЕПРИДАТНО or сигнали) else "узгоджено",
        )
        КР.доповнити(
            вар,
            розвʼязувач="захист",
            рівень_даних=КР.рівень_даних_поля(журнал=bool(ctx["журнал_ззр"]), історія=bool(ctx["memory"].crop_history), аналіз=bool(ctx["memory"].soil_zones)),
            опори=[КР.опора("журнал ЗЗР та Небо ШО", КР.ДАНІ_ПОЛЯ if ctx["журнал_ззр"] else КР.НЕВІДОМО)],
            закриває=[],
            відбиток="",
            поле=ctx["memory"].field_id,
            сезон=ctx["рік_плану"],
        )
        вар["рішення_етапу"] = рішення_етапу
        вар["радар_ризиків"] = радар_1
        вар["радар_цінності"] = радар_2
        вар["сигнали_перегляду"] = сигнали
        вар["ризики"] = небо_оц["ризики"]
        вар["вигоди"] = небо_оц["вигоди"]
        вар["що_зібрати"] = небо_оц["що_зібрати"]
        вар["стан_у_часі"] = небо_оц["стан_у_часі"]
        вар["обмеження_для_наступних"] = {
            "заблоковані_соло_moa": заблок_moa,
            "вердикт_післядії": післядія["вердикт_воріт"],
        }
        return [вар]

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
        prev_phyto = (cross_ctx.couplings.get("phytosanitary_state").value if cross_ctx.couplings.get("phytosanitary_state") else None) or {}
        cross_ctx.опублікувати_стик(
            "phytosanitary_state",
            {
                **prev_phyto,
                "carryover_verdict": ріш["вердикт_післядії"],
                "blocked_solo_moa": ріш["заблоковані_соло_moa"],
                "protection_measures_count": len(ріш["заходи_програми"]),
                "residual_sho_risk": ((обраний["радар_ризиків"]["осі"].get("залишковий_ризик_шо") or {}).get("значення")),
            },
            status="known" if ріш["вердикт_післядії"] != "НЕ_ВІДОМО" else "partial",
            owner_stage="захист",
            version=self.версія_правил,
            provenance=("захист_варіанти.py", "небо_ротації.py"),
        )
        prev_money = (cross_ctx.couplings.get("operations_resources_money").value if cross_ctx.couplings.get("operations_resources_money") else None) or {}
        sow_cost = prev_money.get("sowing_cost_uah_ha")
        nutr_cost = prev_money.get("nutrition_cost_uah_ha")
        prot_cost = ріш.get("базова_вартість_грн_га")
        missing_prices = [
            st_lbl for st_lbl, val in (("посів", sow_cost), ("живлення", nutr_cost), ("захист", prot_cost))
            if not isinstance(val, (int, float))
        ]
        known_costs = [float(x) for x in (sow_cost, nutr_cost, prot_cost) if isinstance(x, (int, float))]
        total_direct_known = round(sum(known_costs), 2) if known_costs else None
        all_s2_s4_priced = len(missing_prices) == 0
        rev_ha = ((cross_ctx.couplings.get("crop_plan").value if cross_ctx.couplings.get("crop_plan") else None) or {}).get("expected_revenue_uah_ha")
        exp_margin = (
            round(float(rev_ha) - float(total_direct_known), 0)
            if (isinstance(rev_ha, (int, float)) and total_direct_known is not None and all_s2_s4_priced)
            else None
        )

        cross_ctx.опублікувати_стик(
            "operations_resources_money",
            {
                **prev_money,
                "protection_base_cost_uah_ha": prot_cost,
                "protection_conditional_cost_uah_ha": ріш.get("умовна_вартість_грн_га"),
                "protection_price_status": ріш.get("статус_ціни"),
                "total_direct_cost_s2_s4_uah_ha": total_direct_known if all_s2_s4_priced else None,
                "partial_direct_cost_s2_s4_uah_ha": total_direct_known,
                "all_s2_s4_priced": all_s2_s4_priced,
                "missing_price_stages": missing_prices,
                "expected_margin_partial_uah_ha": exp_margin,
            },
            status="known" if (exp_margin is not None) else "partial",
            owner_stage="захист",
            version=self.версія_правил,
            provenance=("захист_варіанти.py",),
        )

    def запропонувати_альтернативи_за_сигналом(
        self,
        memory: ПМ.FieldMemoryView,
        cross_ctx: КП.ПланКонтекстПоля,
        signal: КП.СигналПерегляду,
    ) -> list[dict[str, Any]]:
        base_patch = dict(cross_ctx.applied_patches.get("захист") or {})
        return [
            {
                "ід": "prot_alt_multi_moa_mix",
                "етап_власник": "захист",
                "назва": "Перехід на двокомпонентні бакові суміші різних груп MoA без післядії на t+1",
                "пояснення": "Знімає селективний тиск на резистентні біотипи та виключає персистентні ґрунтові д.р.",
                "constraint_patch": {**base_patch, "require_multi_moa_mix": True, "avoid_persistent_carryover_ai": True},
            },
            {
                "ід": "prot_alt_bio_and_threshold_split",
                "етап_власник": "захист",
                "назва": "Базовий досходовий захист + умовна страхова обробка лише за ЕПШ із `пороги.json`",
                "пояснення": "Мінімізує прямі витрати в посушливий рік і переносить фунгіцид/інсектицид в умовний резерв.",
                "constraint_patch": {**base_patch, "conditional_threshold_mode": True},
            },
        ]


def оцінити_варіанти_захисту(
    memory: ПМ.FieldMemoryView,
    *,
    target_season: int | None = None,
    cross_ctx: КП.ПланКонтекстПоля | None = None,
    **kwargs: Any,
) -> dict[str, Any]:
    return ЗахистРозвязувач().виконати(memory, cross_ctx=cross_ctx, target_season=target_season, **kwargs)
