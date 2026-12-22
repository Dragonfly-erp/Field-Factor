# -*- coding: utf-8 -*-
"""Детермінований агрегатор технологічної карти поля (`fieldfactor.techcard/1.0`).

Збирає хронологічну послідовність робіт, відомість закупівель, меліорацію та чесні прогалини
СУТО з фактичних виходів етапів S1..S7 — нуль власних формул, нуль вигаданих чи запасних цін.

Межі продукту:
  • Невідома ціна чи тариф ніколи не замінюється нулем (`None` ≠ `0`).
  • Вапнування відокремлюється від річної окупності (`"окупність_рахується": False`).
  • Резерв захисту позначається окремо (активується лише за обстеженням поля).
  • Сушіння й очищення відокремлені від бюджету матеріалів.
  • Інтелектуальна віддача плану не додається до Різниці (`"не_додається_до_різниці": True`).
"""
from __future__ import annotations

from typing import Any

SCHEMA_VERSION = "fieldfactor.techcard/1.0"


def _num_or_none(val: Any) -> float | None:
    if isinstance(val, bool) or val is None:
        return None
    if isinstance(val, (int, float)):
        f = float(val)
        return f if f == f else None
    try:
        s = str(val).strip().replace(",", ".")
        if not s:
            return None
        f = float(s)
        return f if f == f else None
    except (TypeError, ValueError):
        return None


def _top_variant(page: Any) -> dict[str, Any]:
    if not isinstance(page, dict):
        return {}
    vars_list = page.get("варіанти")
    if isinstance(vars_list, list) and vars_list and isinstance(vars_list[0], dict):
        return vars_list[0]
    return page


def _extract_soil_ph(memory: Any) -> float | None:
    if memory is None:
        return None
    atoms = getattr(memory, "atoms", None)
    if isinstance(atoms, dict):
        for k in ("soil.ph_h2o", "soil.ph_kcl", "soil.ph"):
            rec = atoms.get(k)
            val = _num_or_none(getattr(rec, "value", None))
            if val is not None:
                return round(val, 2)
    sraw = getattr(memory, "soil_raw_for_core", None)
    if isinstance(sraw, dict):
        for k in ("pH_H2O", "ph_h2o", "pH", "ph", "pH_KCl"):
            val = _num_or_none(sraw.get(k))
            if val is not None:
                return round(val, 2)
    return None


def _row_totals(mat_ha: float | None, work_ha: float | None, area_ha: float | None) -> tuple[float | None, float | None]:
    if mat_ha is None or work_ha is None:
        return None, None
    total_ha = round(mat_ha + work_ha, 2)
    total_field = round(total_ha * area_ha, 2) if (area_ha is not None and area_ha > 0) else None
    return total_ha, total_field


def побудувати_техкарту_поля(
    профілі: dict[str, Any],
    *,
    memory: Any = None,
    field_id: str | None = None,
    field_name: str | None = None,
    area_ha: float | None = None,
    season: int | None = None,
    farm_name: str | None = None,
    portfolio_summary: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Збирає детермінований документ `fieldfactor.techcard/1.0` із готових профілів S1..S7."""
    p_map = профілі if isinstance(профілі, dict) else {}

    eff_field_id = str(field_id or getattr(memory, "field_id", "") or "").strip() or None
    eff_field_name = str(field_name or getattr(memory, "field_name", "") or eff_field_id or "").strip() or None
    eff_farm = str(farm_name or getattr(memory, "farm_name", "") or "").strip() or None
    eff_area = _num_or_none(area_ha)
    if eff_area is None and memory is not None:
        eff_area = _num_or_none(getattr(memory, "area_ha", None))
    if eff_area is None and memory is not None and isinstance(getattr(memory, "atoms", None), dict):
        eff_area = _num_or_none(getattr(memory.atoms.get("passport.area_ha"), "value", None))

    v_sow = _top_variant(p_map.get("посів_варіанти"))
    v_nutr = _top_variant(p_map.get("живлення_варіанти"))
    v_prot = _top_variant(p_map.get("захист_варіанти"))
    v_till = _top_variant(p_map.get("обробіток_варіанти"))
    v_harv = _top_variant(p_map.get("збирання_варіанти"))
    v_bud = _top_variant(p_map.get("бюджет_варіанти"))

    d_sow = v_sow.get("рішення_етапу") if isinstance(v_sow.get("рішення_етапу"), dict) else {}
    d_nutr = v_nutr.get("рішення_етапу") if isinstance(v_nutr.get("рішення_етапу"), dict) else {}
    d_prot = v_prot.get("рішення_етапу") if isinstance(v_prot.get("рішення_етапу"), dict) else {}
    d_harv = v_harv.get("рішення_етапу") if isinstance(v_harv.get("рішення_етапу"), dict) else {}
    d_bud = v_bud.get("рішення_етапу") if isinstance(v_bud.get("рішення_етапу"), dict) else {}

    if eff_area is None:
        eff_area = _num_or_none(d_bud.get("площа_га"))

    eff_season = int(season) if isinstance(season, (int, float)) and not isinstance(season, bool) else None
    if eff_season is None and memory is not None:
        ms = getattr(memory, "season", None)
        if isinstance(ms, (int, float)) and not isinstance(ms, bool):
            eff_season = int(ms) + 1

    crop_plan = (
        d_bud.get("культура")
        or d_sow.get("культура")
        or d_nutr.get("культура")
        or d_prot.get("культура")
        or None
    )
    variety_cand = d_sow.get("сорт_гібрид") or d_sow.get("сорт_кандидат_бд") or None
    missing_prices: list[str] = [
        str(x) for x in (d_bud.get("відсутні_ціни") or []) if x
    ]
    miss_prot = any(
        ("захист" in m.lower() or "ззр" in m.lower())
        for m in missing_prices
    )
    procurement_raw = d_bud.get("відомість_закупівель")
    procurement: list[dict[str, Any]] = list(procurement_raw) if isinstance(procurement_raw, list) else []

    vra_info = d_bud.get("бюджет_по_зонах_vra") if isinstance(d_bud.get("бюджет_по_зонах_vra"), dict) else {}
    vra_zones_cnt = int(vra_info.get("кількість_зон") or 0)

    ops_with_key: list[tuple[float, dict[str, Any]]] = []
    fid_key = eff_field_id or "field"
    yr_key = str(eff_season or "")

    # 1. Обробіток (S5): осінь/після збирання -> 10+, весна/передпосів -> 40+
    acts_till = v_till.get("дії") if isinstance(v_till.get("дії"), list) else []
    for idx, act in enumerate(acts_till):
        if not isinstance(act, dict):
            continue
        nm = str(act.get("операція") or act.get("назва") or act.get("тип") or f"Обробіток {idx + 1}")
        window = str(act.get("вікно") or act.get("строк") or act.get("дата_план") or "")
        low = f"{nm} {window}".lower()
        is_spring = any(tok in low for tok in ("весн", "передпосів", "закриття вологи", "культивац"))
        depth = _num_or_none(act.get("глибина_см"))
        work_ha = _num_or_none(act.get("вартість_грн_га"))
        mat_ha: float = 0.0  # Без витратного матеріалу
        tot_ha, tot_field = _row_totals(mat_ha, work_ha, eff_area)
        agg = act.get("агрегат") or None
        ops_with_key.append((
            (40.0 if is_spring else 10.0) + idx * 0.1,
            {
                "task_ref": f"{fid_key}:{yr_key}:обробіток:till_{idx + 1}",
                "етап": "Обробіток",
                "режим": "база",
                "вікно_дат": window or ("Весна (за строком ядра)" if is_spring else "Осінь / після збирання"),
                "операція": f"{nm} (глибина {depth:g} см)" if depth is not None else nm,
                "матеріал": None,
                "норма_на_га": None,
                "одиниця": None,
                "кількість_на_поле": None,
                "агрегат": agg,
                "причина_агрегату": None if agg else "парк техніки або прив’язка агрегата не заповнені",
                "вартість_матеріалу_грн_га": mat_ha,
                "вартість_роботи_грн_га": work_ha,
                "разом_грн_га": tot_ha,
                "разом_на_поле_грн": tot_field,
                "статус_ціни": "робота_відомо" if work_ha is not None else "не_зясовано",
                "причина_не_зясовано": None if work_ha is not None else "тарифи обробітку й витрата пального не вказані",
                "джерело_ядра": "обробіток_варіанти[0]",
                "позначки": [],
            },
        ))

    # 2. Живлення та меліорація (S3): вапно окремо без окупності -> 20+, основне -> 30+, листкове -> 68+
    acts_nutr = v_nutr.get("дії") if isinstance(v_nutr.get("дії"), list) else (
        v_nutr.get("кошик_добрив") if isinstance(v_nutr.get("кошик_добрив"), list) else []
    )
    lime_summary: dict[str, Any] | None = None
    for idx, act in enumerate(acts_nutr):
        if not isinstance(act, dict):
            continue
        prod = str(act.get("добриво") or act.get("продукт") or act.get("назва") or f"Добриво {idx + 1}")
        way = str(act.get("спосіб_внесення") or "")
        st_s = str(act.get("етап_сезону") or "")
        low = f"{prod} {way} {st_s}".lower()
        is_lime = any(tok in low for tok in ("liming", "меліорац", "вапн"))
        is_foliar = any(tok in low for tok in ("foliar", "листк", "вегетац"))
        rate_kg = _num_or_none(act.get("норма_кг_га"))
        rate_t = _num_or_none(act.get("доза_фіз_т_га"))
        norm_val = rate_kg if rate_kg is not None else rate_t
        unit = "кг/га" if rate_kg is not None else ("т/га" if rate_t is not None else None)
        vol_t = _num_or_none(act.get("обсяг_на_поле_т"))
        if vol_t is None and eff_area is not None and eff_area > 0 and norm_val is not None:
            vol_t = round((norm_val / 1000.0 if unit == "кг/га" else norm_val) * eff_area, 2)
        mat_ha = _num_or_none(
            act.get("вартість_добрива_грн_га") if act.get("вартість_добрива_грн_га") is not None else act.get("вартість_грн_га")
        )
        work_ha = _num_or_none(act.get("вартість_роботи_грн_га"))
        tot_ha, tot_field = _row_totals(mat_ha, work_ha, eff_area)
        badges: list[list[str]] = []
        if is_lime:
            badges.append(["blue", "Окремий прохід"])
            badges.append(["blue", "Окупність не рахується"])
            lime_summary = {
                "матеріал": prod,
                "норма_т_га": round(rate_t if rate_t is not None else (rate_kg / 1000.0), 3) if (rate_t is not None or rate_kg is not None) else None,
                "обсяг_на_поле_т": vol_t,
                "сума_грн_га": mat_ha,
                "сума_на_поле_грн": round(mat_ha * eff_area, 2) if (mat_ha is not None and eff_area is not None) else None,
                "окупність_рахується": False,
                "примітка": "Окремий прохід, не змішується з NP-добривами; окупність меліорації за один сезон не рахується.",
            }
        elif not is_foliar and vra_zones_cnt >= 2:
            badges.append(["ok", f"Готово до VRA · {vra_zones_cnt} зон"])
        if mat_ha is not None and work_ha is None:
            st_price = "матеріал_відомо_робота_не_зясовано"
        elif mat_ha is not None:
            st_price = "відомо"
        else:
            st_price = "не_зясовано"
        agg = act.get("агрегат") or None
        ops_with_key.append((
            (20.0 if is_lime else (68.0 if is_foliar else 30.0)) + idx * 0.1,
            {
                "task_ref": f"{fid_key}:{yr_key}:живлення:fert_{idx + 1}",
                "етап": "Живлення (меліорація)" if is_lime else ("Живлення (листкове)" if is_foliar else "Живлення (основне)"),
                "режим": "база_окремо_від_окупності" if is_lime else "база",
                "вікно_дат": str(act.get("дата_план") or st_s or ("Осінь (окремо від NP)" if is_lime else ("Вегетація" if is_foliar else "Осінь / весна"))).replace("_", " "),
                "операція": f"Внесення меліоранту: {prod}" if is_lime else (f"Листкове живлення: {prod}" if is_foliar else f"Внесення добрива: {prod}"),
                "матеріал": prod,
                "норма_на_га": norm_val,
                "одиниця": unit,
                "кількість_на_поле": vol_t,
                "агрегат": agg,
                "причина_агрегату": None if agg else "парк техніки не заповнено",
                "вартість_матеріалу_грн_га": mat_ha,
                "вартість_роботи_грн_га": work_ha,
                "разом_грн_га": tot_ha,
                "разом_на_поле_грн": tot_field,
                "статус_ціни": st_price,
                "причина_не_зясовано": (
                    "окупність вапнування за один сезон не рахується"
                    if is_lime
                    else (None if (mat_ha is not None and work_ha is not None) else "ціна добрива або тариф внесення не вказані")
                ),
                "джерело_ядра": "живлення_варіанти[0]",
                "позначки": badges,
            },
        ))

    # 3. Посів (S2) -> 50
    if d_sow:
        pu_norm = _num_or_none(d_sow.get("норма_по_га"))
        seed_norm = _num_or_none(d_sow.get("норма_насінин_га"))
        pu_unit = str(d_sow.get("посівна_одиниця") or "п.о./га")
        norm_val = pu_norm if pu_norm is not None else seed_norm
        unit = pu_unit if pu_norm is not None else ("нас./га" if seed_norm is not None else None)
        vol_seed = None
        for pr in procurement:
            if isinstance(pr, dict) and "насін" in str(pr.get("категорія") or "").lower():
                vol_seed = _num_or_none(pr.get("кількість"))
                break
        mat_ha = _num_or_none(d_sow.get("вартість_насіння_грн_га"))
        work_ha = _num_or_none(d_sow.get("вартість_посіву_грн_га"))
        tot_ha, tot_field = _row_totals(mat_ha, work_ha, eff_area)
        s_badges: list[list[str]] = []
        if d_sow.get("протруйник"):
            s_badges.append(["ok", f"Протруйник: {d_sow['протруйник']}"])
        agg = d_sow.get("сівалка") or None
        ops_with_key.append((
            50.0,
            {
                "task_ref": f"{fid_key}:{yr_key}:посів:sow_1",
                "етап": "Посів",
                "режим": "база",
                "вікно_дат": str(d_sow.get("дата_сівби") or d_sow.get("вікно_сівби") or "за строком ядра"),
                "операція": f"Сівба: {crop_plan or 'культура не вказана'}",
                "матеріал": variety_cand,
                "норма_на_га": norm_val,
                "одиниця": unit,
                "кількість_на_поле": vol_seed,
                "агрегат": agg,
                "причина_агрегату": None if agg else "парк техніки не заповнено",
                "вартість_матеріалу_грн_га": mat_ha,
                "вартість_роботи_грн_га": work_ha,
                "разом_грн_га": tot_ha,
                "разом_на_поле_грн": tot_field,
                "статус_ціни": "відомо" if (mat_ha is not None and work_ha is not None) else ("матеріал_відомо_робота_не_зясовано" if mat_ha is not None else "не_зясовано"),
                "причина_не_зясовано": None if (mat_ha is not None and work_ha is not None) else (
                    str(d_bud.get("причина_не_пораховано_насіння") or "ціна насіння або тариф сівби не вказані")
                ),
                "джерело_ядра": "посів_варіанти[0]",
                "позначки": s_badges,
            },
        ))

    # 4. Захист (S4): база -> 60+, резерв -> 80+
    z_list = d_prot.get("заходи_5") if isinstance(d_prot.get("заходи_5"), list) else []
    for idx, z in enumerate(z_list):
        if not isinstance(z, dict):
            continue
        ais = [str(x.get("назва") or "").strip() for x in (z.get("діючі_речовини") or []) if isinstance(x, dict) and x.get("назва")]
        prep_obj = z.get("обраний_препарат") if isinstance(z.get("обраний_препарат"), dict) else {}
        prep_name = str(prep_obj.get("назва") or "").strip()
        if not ais and not prep_name:
            continue
        is_res = str(z.get("режим") or "") == "резерв"
        mat_str = (f"{prep_name} · {' + '.join(ais)}" if ais else prep_name) if prep_name else " + ".join(ais)
        rate_n = _num_or_none(z.get("норма"))
        unit = str(z.get("одиниця") or "л/га")
        raw_cost = _num_or_none(z.get("вартість_грн_га"))
        # Захист від помилкового 0.0 при відсутній ціні препарату
        mat_ha = None if (raw_cost == 0.0 and (z.get("ціна_відсутня") or miss_prot)) else raw_cost
        work_ha = _num_or_none(z.get("вартість_роботи_грн_га"))
        tot_ha, tot_field = _row_totals(mat_ha, work_ha, eff_area)
        vol_z = round(rate_n * eff_area, 2) if (rate_n is not None and eff_area is not None and eff_area > 0) else None
        p_badges: list[list[str]] = []
        if is_res:
            p_badges.append(["warn", "Резерв за обстеженням"])
        phi_d = _num_or_none(z.get("phi_днів"))
        if phi_d is not None:
            p_badges.append(["line", f"PHI {phi_d:g} діб"])
        eu_st = str(z.get("статус_єс") or prep_obj.get("статус_єс") or "")
        if eu_st and "не" in eu_st.lower():
            p_badges.append(["warn", "ЄС: не схвалено"])
        agg = z.get("агрегат") or None
        ops_with_key.append((
            (80.0 if is_res else 60.0) + idx * 0.5,
            {
                "task_ref": f"{fid_key}:{yr_key}:захист:{z.get('id') or f'p{idx + 1}'}",
                "етап": "Захист",
                "режим": "резерв_за_обстеженням" if is_res else "база",
                "вікно_дат": str(z.get("дата_план") or z.get("вікно_bbch") or z.get("фаза") or ("за обстеженням поля" if is_res else "за фазою розвитку")),
                "операція": str(z.get("title") or z.get("назва") or f"Захід захисту #{idx + 1}"),
                "матеріал": mat_str or None,
                "норма_на_га": rate_n,
                "одиниця": unit,
                "кількість_на_поле": vol_z,
                "агрегат": agg,
                "причина_агрегату": None if agg else "парк техніки не заповнено",
                "вартість_матеріалу_грн_га": mat_ha,
                "вартість_роботи_грн_га": work_ha,
                "разом_грн_га": tot_ha,
                "разом_на_поле_грн": tot_field,
                "статус_ціни": (
                    "резерв_не_зясовано" if (is_res and mat_ha is None) else (
                        "матеріал_відомо_робота_не_зясовано" if (mat_ha is not None and work_ha is None) else (
                            "відомо" if mat_ha is not None else "не_зясовано"
                        )
                    )
                ),
                "причина_не_зясовано": (
                    "активується лише за підтвердженням обстеження поля"
                    if is_res
                    else (None if (mat_ha is not None and work_ha is not None) else "ціна препарату або тариф обприскування не вказані")
                ),
                "джерело_ядра": f"захист_варіанти[0] ({z.get('id') or idx + 1})",
                "позначки": p_badges,
            },
        ))

    # 5. Збирання (S6) -> 90, Доробка (сушіння/очищення) -> 95
    dry_ha_summary: float | None = None
    if d_harv:
        comb_ha = _num_or_none(d_harv.get("вартість_комбайнів_грн_га"))
        m_in = _num_or_none(d_harv.get("вологість_вхідна_відс") if d_harv.get("вологість_вхідна_відс") is not None else d_harv.get("вологість_збирання_відс"))
        m_base = _num_or_none(d_harv.get("вологість_базис_відс"))
        slack_d = _num_or_none(d_harv.get("запас_діб"))
        h_badges: list[list[str]] = []
        if slack_d is not None:
            h_badges.append(["ok" if slack_d >= 0 else "warn", f"Запас {'+' if slack_d >= 0 else ''}{slack_d:g} діб"])
        m_note = f" (вхід {m_in:g} %" + (f", базис {m_base:g} %" if m_base is not None else "") + ")" if m_in is not None else ""
        agg_c = d_harv.get("комбайн") or None
        tot_h_ha, tot_h_field = _row_totals(0.0, comb_ha, eff_area)
        ops_with_key.append((
            90.0,
            {
                "task_ref": f"{fid_key}:{yr_key}:збирання:harv_1",
                "етап": "Збирання",
                "режим": "база",
                "вікно_дат": str(d_harv.get("вікно_збирання") or d_harv.get("дата_початку") or d_harv.get("дата_звільнення_поля") or "за строком ядра"),
                "операція": f"Збирання врожаю{m_note}",
                "матеріал": None,
                "норма_на_га": None,
                "одиниця": None,
                "кількість_на_поле": None,
                "агрегат": agg_c,
                "причина_агрегату": None if agg_c else "парк комбайнів або прив’язка не задані",
                "вартість_матеріалу_грн_га": 0.0,
                "вартість_роботи_грн_га": comb_ha,
                "разом_грн_га": tot_h_ha,
                "разом_на_поле_грн": tot_h_field,
                "статус_ціни": "робота_відомо" if comb_ha is not None else "не_зясовано",
                "причина_не_зясовано": None if comb_ha is not None else "немає тарифів комбайнів у довіднику розцінок",
                "джерело_ядра": "збирання_варіанти[0]",
                "позначки": h_badges,
            },
        ))

        dry_ha = _num_or_none(d_harv.get("вартість_сушіння_грн_га"))
        if dry_ha is None:
            dry_ha = _num_or_none(d_bud.get("сушіння_очікуване_грн_га"))
        clean_ha = _num_or_none(d_harv.get("вартість_очищення_грн_га"))
        if dry_ha is not None or clean_ha is not None:
            dry_ha_summary = round((dry_ha or 0.0) + (clean_ha or 0.0), 2)
        if dry_ha_summary is not None or (m_in is not None and m_base is not None and m_in > m_base):
            pp_diff = round(m_in - m_base, 1) if (m_in is not None and m_base is not None and m_in > m_base) else None
            tot_d_ha, tot_d_field = _row_totals(0.0, dry_ha_summary, eff_area)
            ops_with_key.append((
                95.0,
                {
                    "task_ref": f"{fid_key}:{yr_key}:збирання:dry_1",
                    "етап": "Доробка (сушіння й очищення)",
                    "режим": "поза_бюджетом_матеріалів",
                    "вікно_дат": "Одразу після збирання",
                    "операція": (
                        f"Сушіння ({m_in:g} % → {m_base:g} %) та первинне очищення"
                        if (m_in is not None and m_base is not None)
                        else "Сушіння та первинне очищення"
                    ),
                    "матеріал": str(d_harv.get("сушарка") or "Сушарка (орієнтир господарства)"),
                    "норма_на_га": pp_diff,
                    "одиниця": "п.п. вологи" if pp_diff is not None else None,
                    "кількість_на_поле": None,
                    "агрегат": d_harv.get("сушарка") or None,
                    "причина_агрегату": None if d_harv.get("сушарка") else "параметри сушарки не вказані",
                    "вартість_матеріалу_грн_га": 0.0,
                    "вартість_роботи_грн_га": dry_ha_summary,
                    "разом_грн_га": tot_d_ha,
                    "разом_на_поле_грн": tot_d_field,
                    "статус_ціни": "відомо_доробка" if dry_ha_summary is not None else "не_зясовано",
                    "причина_не_зясовано": "поза бюджетом матеріалів" if dry_ha_summary is not None else "немає тарифу сушіння або очищення",
                    "джерело_ядра": "збирання_варіанти[0]",
                    "позначки": [["ok", "Поза бюджетом матеріалів"]],
                },
            ))
    elif _num_or_none(d_bud.get("сушіння_очікуване_грн_га")) is not None:
        dry_ha_summary = round(float(d_bud["сушіння_очікуване_грн_га"]), 2)

    ops_with_key.sort(key=lambda pair: pair[0])
    операції: list[dict[str, Any]] = []
    for pos, (_, row) in enumerate(ops_with_key, start=1):
        row["порядок"] = pos
        операції.append(row)

    # Чесний підсумок витрат (нуль підстановок 0 замість None)
    items_ha = d_bud.get("статті_матеріалів_грн_га") if isinstance(d_bud.get("статті_матеріалів_грн_га"), dict) else {}
    known_mat_sum = 0.0
    any_known_mat = False
    for mk in ("насіння", "добрива", "вапно", "захист_база"):
        mv = _num_or_none(items_ha.get(mk))
        if mv is not None and mv > 0:
            known_mat_sum += mv
            any_known_mat = True
    known_mat_ha = round(known_mat_sum, 2) if any_known_mat else None
    wx_norm = ((d_bud.get("три_погоди") or {}).get("нормальний") or {}) if isinstance(d_bud.get("три_погоди"), dict) else {}
    full_cost_ha = _num_or_none(wx_norm.get("витрати_усього_грн_га") if "витрати_усього_грн_га" in wx_norm else wx_norm.get("витрати_грн_га"))
    if missing_prices:
        full_cost_ha = None

    roi_src = d_bud.get("інтелектуальна_віддача_плану") if isinstance(d_bud.get("інтелектуальна_віддача_плану"), dict) else {}
    інтелектуальна_віддача = {
        "не_додається_до_різниці": True,
        "закрито_втрат_грн_га": _num_or_none(roi_src.get("закрито_втрат_грн_га")),
        "вилка_грн_га": list(roi_src["вилка_грн_га"]) if isinstance(roi_src.get("вилка_грн_га"), list) else None,
        "упевненість": roi_src.get("упевненість"),
    }

    portfolio_note = None
    if isinstance(portfolio_summary, dict) and eff_field_id:
        for sac in (portfolio_summary.get("жертва_коня") or []):
            if isinstance(sac, dict) and str(sac.get("field_id") or "") == eff_field_id:
                portfolio_note = (
                    f"У портфельному плані поле переведено з «{sac.get('базова_культура') or '—'}» "
                    f"на «{sac.get('обрана_культура') or '—'}» (обмеження частки культури / ресурсів)."
                )
                break

    gaps: list[str] = []
    if missing_prices:
        gaps.append(f"Заповнити відсутні ціни господарства: {', '.join(missing_prices)}.")
    if any(r["агрегат"] is None and r["етап"] != "Доробка (сушіння й очищення)" for r in операції):
        gaps.append("Заповнити парк техніки та прив’язати агрегати до технологічних операцій.")
    if any(r["вартість_роботи_грн_га"] is None and r["етап"] in ("Обробіток", "Збирання") for r in операції):
        gaps.append("Внести тарифи механізованих робіт і витрату пального у «Ресурсах».")
    soil_ph = _extract_soil_ph(memory)
    if soil_ph is None:
        gaps.append("Додати результати аналізу ґрунту для точних норм живлення й вапнування.")

    return {
        "schema_version": SCHEMA_VERSION,
        "meta": {
            "farm_name": eff_farm,
            "field_id": eff_field_id,
            "field_name": eff_field_name,
            "area_ha": eff_area,
            "season_plan": eff_season,
            "crop_plan": crop_plan,
            "variety_candidate": variety_cand,
            "soil_ph": soil_ph,
            "crop_portfolio_note": portfolio_note,
        },
        "операції": операції,
        "відомість_закупівель": procurement,
        "меліорація_вапнування": lime_summary,
        "підсумок_витрат": {
            "повна_сума_грн_га": full_cost_ha,
            "повна_сума_на_поле_грн": round(full_cost_ha * eff_area, 2) if (full_cost_ha is not None and eff_area is not None) else None,
            "відома_частина_матеріали_грн_га": known_mat_ha,
            "відома_частина_матеріали_грн": round(known_mat_ha * eff_area, 2) if (known_mat_ha is not None and eff_area is not None) else None,
            "відома_частина_доробка_грн_га": dry_ha_summary,
            "відома_частина_доробка_грн": round(dry_ha_summary * eff_area, 2) if (dry_ha_summary is not None and eff_area is not None) else None,
            "відсутні_ціни": missing_prices,
        },
        "інтелектуальна_віддача": інтелектуальна_віддача,
        "дірки_техкарти": gaps,
    }
