# -*- coding: utf-8 -*-
"""Фаза 2 (`S5 Обробіток`): Доказовий розв'язувач «обробіток_варіанти» за Контрактом v5.

Працює за методикою обробітку ґрунту ред. 1.1 (`docs/product/теми/обробіток.md`) та записами
`brain_owner_rule` (`ВЛ-ОБРОБІТОК-КЛАС-ҐРУНТУ`, `ВЛ-ОБРОБІТОК-РОЗПУШУВАННЯ-ДОКАЗ`,
`ВЛ-ОБРОБІТОК-ВАПНО-ЗАРОБКА-СМ`, `ВЛ-ОБРОБІТОК-ОБЛІК-РОБІТ`):
  • ворота агресивності за класом ґрунту (`ОБР-121`): легкий (глина < 15 % або ЄКО < 8) — без плуга;
    середній — до чизеля; важкий (глина > 25 % або ЄКО > 20) — до плуга;
  • доказ ущільнення (`В-11 / ОБР-124`): лише польовий вимір консультанта (пенетрометр ≥ 2,0 МПа
    за придатної вологості або VESS Sq4–5); лабораторна щільність — лише привід перевірити, не доказ;
    глибина розпушування = нижня межа виміряного шару + 2,5–5,0 см (AHDB; Bengough et al. 2011);
  • заробка меліоранту (`ОБР-125 / МЕЛ-12`): 10–15 см (12–15 см ціль), оранка заради вапна заборонена;
    під оранку — окремий мілкий прохід заробки по зораному;
  • 3 укрупнені групи конструктора операцій (погоджено Власником 16.12.2026):
      1) `основний` (дискування мілке/важке, чизелювання, Strip-Till, оранка, глибоке розпушування);
      2) `допоміжний` (лущення стерні ≤ 24 год, подрібнення стебел, заробка вапна/добрив 12–15 см,
         вирівнювання зябу, ранньовесняне закриття вологи);
      3) `передпосівний` (компактор, передпосівна культивація на глибину насіння, прикочування ложа);
  • чесні гроші й дизель: ставки робіт — лише з `op_rates` (`farm_operation_rate`), без тарифу -> `None`
    (або «поза бюджетом (DEC-145)» за правилом `ВЛ-ОБРОБІТОК-ОБЛІК-РОБІТ`); нуль вигаданих цін у коді;
  • завантаженість техніки по вікнах Осінь / Весна, подвійні радари (Радар 1 ↓, Радар 2 ↑) з інваріантом
    `unknown -> None`, 6-осьовий UI-радар якості варіантів А · Б · С та неадитивний Міст втрат поля.
"""
from __future__ import annotations

import copy
from typing import Any

from app.core import контракт_розвязувача as КР
from app.core.мозок import контекст_плану as КП
from app.core.мозок import небо_ротації as НР
from app.core.мозок import пам_ять as ПМ
from app.core.мозок import правила_власника as ПВ
from app.core.мозок import профілі_культур as ПК
from app.core.мозок import радари_етапів as РЕ
from app.core.мозок import розвязувач_база as РБ

ВЕРСІЯ_МОДУЛЯ = "обробіток_варіанти/1.0-v5"

# ── Джерела літератури (узгоджені з app/core/обробіток_плану.py) ─────────────────────────────────────────────────
ДЖЕРЕЛА: dict[str, str] = {
    "ОБР-121": "МЕТОДИКА_ОБРОБІТКУ ред. 1.1 (ОБР-121): клас ґрунту за глиною % та ЄКО визначає межу агресивності",
    "В-11": "DEC-206 п. 5 (В-11), ОБР-124: щільність з аналізу — не доказ; розпушування лише за пенетрометром ≥ 2 МПа (ПВ) або VESS Sq4–5",
    "ОБР-125": "DEC-186 п. 8, ОБР-125, МЕЛ-12: меліорант заробляється у шар 12–15 см; оранка заради вапна заборонена",
    "UNL_вода": "UNL Water: суцільний прохід обробітку втрачає 0,5–0,75 дюйма (13–19 мм) вологи посівного шару",
    "UNL_ерозія": "Lyon & Smith, NebGuide G1537: покриття поверхні рештками ≥ 30 % знижує вітрову ерозію на 70 %",
    "Bengough": "Bengough et al. 2011: опір ≥ 2,0 МПа вдвічі гальмує ріст коренів",
    "AHDB_ущільнення": "AHDB Soil Compaction: розпушувати на 2,5–5,0 см нижче нижньої межі виміряного шару",
    "AHDB_DON": "AHDB 2018 / Krebs et al. 2000: оранка знижує F. graminearum і DON після кукурудзи на 80 %, чизель — на 45 %",
    "AHDB_пластичність": "AHDB: заборона обробітку, коли ґрунт вологіший за межу пластичності",
    "Teagasc": "Teagasc / AHDB PR393: під ріпак — дрібне рівне ущільнене ложе до 1,5 см із прикочуванням проти слимаків",
    "Sleiderink": "Sleiderink et al. 2024: на піщаних ґрунтах під кукурудзу Strip-Till ≈ оранка за врожаєм і зберігає мульчу, No-Till −19 %",
    "Бернбург": "LLFG Бернбург: пряма сівба ріпаку по грубих рештках втрачає до половини врожаю",
}

# ── 3 укрупнені групи конструктора операцій (погоджено Власником 16.12.2026) ────────────────────────────────────
КАТАЛОГ_ГРУП_3: tuple[dict[str, Any], ...] = (
    {
        "id": "основний",
        "code": "I",
        "title": "Основний обробіток ґрунту",
        "sub": "Формування кореневмісного шару: дискування мілке/важке, чизелювання, Strip-Till, оранка, глибоке розпушування",
    },
    {
        "id": "допоміжний",
        "code": "II",
        "title": "Допоміжний обробіток (післязбиральний і догляд)",
        "sub": "Лущення стерні за комбайном, подрібнення стебел, заробка вапна/добрив (12–15 см), вирівнювання, закриття вологи",
    },
    {
        "id": "передпосівний",
        "code": "III",
        "title": "Передпосівний обробіток і фініш ложа",
        "sub": "Передпосівний компактор або культивація на глибину насіння, прикочування коткуванням",
    },
)

ВІКНА_ПРОВЕДЕННЯ: dict[str, dict[str, Any]] = {
    "post_harvest": {"назва": "Одразу після збирання (≤ 24 год)", "сезонне_вікно": "осінь", "порядок": 1},
    "autumn":       {"назва": "Осінь N−1 (основне вікно)", "сезонне_вікно": "осінь", "порядок": 2},
    "early_spring": {"назва": "Рання весна N (закриття вологи)", "сезонне_вікно": "весна", "порядок": 3},
    "pre_sow":      {"назва": "Перед сівбою культури", "сезонне_вікно": "весна", "порядок": 4},
}

КАТАЛОГ_ТИПІВ_ОПЕРАЦІЙ: tuple[dict[str, Any], ...] = (
    # I. Основний обробіток
    {
        "id": "main_disc_shallow",
        "group": "основний",
        "name": "Дискування мілке (основне)",
        "impl_classes": ["disc_light", "disc_heavy"],
        "def_timing": "autumn",
        "def_depth_cm": 10,
        "min_depth_cm": 6,
        "max_depth_cm": 12,
        "incorp_pct": 52,
        "moist_loss_mm": (13, 17),
        "aggressiveness": 1,
        "source": "Arvidsson et al. 2014; UNL Water",
    },
    {
        "id": "main_disc_heavy",
        "group": "основний",
        "name": "Дискування важке стерньове",
        "impl_classes": ["disc_heavy"],
        "def_timing": "autumn",
        "def_depth_cm": 14,
        "min_depth_cm": 10,
        "max_depth_cm": 16,
        "incorp_pct": 66,
        "moist_loss_mm": (14, 18),
        "aggressiveness": 2,
        "source": "Думич, Крупич 2023; UNL Water",
    },
    {
        "id": "main_chisel",
        "group": "основний",
        "name": "Чизелювання безполицеве",
        "impl_classes": ["chisel"],
        "def_timing": "autumn",
        "def_depth_cm": 24,
        "min_depth_cm": 18,
        "max_depth_cm": 30,
        "incorp_pct": 72,
        "moist_loss_mm": (14, 19),
        "aggressiveness": 2,
        "source": "Krebs et al. 2000 (−45% DON); UNL Water",
    },
    {
        "id": "main_striptill",
        "group": "основний",
        "name": "Стрічковий обробіток Strip-Till",
        "impl_classes": ["striptill"],
        "def_timing": "autumn",
        "def_depth_cm": 22,
        "min_depth_cm": 18,
        "max_depth_cm": 26,
        "incorp_pct": 32,
        "moist_loss_mm": (7, 11),
        "aggressiveness": 1,
        "source": "Sleiderink et al. 2024",
    },
    {
        "id": "main_plow",
        "group": "основний",
        "name": "Оранка оборотна",
        "impl_classes": ["plow"],
        "def_timing": "autumn",
        "def_depth_cm": 24,
        "min_depth_cm": 20,
        "max_depth_cm": 27,
        "incorp_pct": 95,
        "moist_loss_mm": (16, 19),
        "aggressiveness": 3,
        "source": "Krebs et al. 2000 (−80% DON); ОБР-121",
    },
    {
        "id": "main_subsoil",
        "group": "основний",
        "name": "Глибоке розпушування (за виміром В-11)",
        "impl_classes": ["subsoil"],
        "def_timing": "autumn",
        "def_depth_cm": 32,
        "min_depth_cm": 28,
        "max_depth_cm": 42,
        "incorp_pct": 28,
        "moist_loss_mm": (13, 17),
        "aggressiveness": 2,
        "requires_v11": True,
        "source": "DEC-206 (В-11); AHDB Soil Compaction; Schneider et al. 2017",
    },
    # II. Допоміжний обробіток
    {
        "id": "aux_stubble",
        "group": "допоміжний",
        "name": "Лущення стерні (≤ 24 год за комбайном)",
        "impl_classes": ["disc_light", "disc_heavy"],
        "def_timing": "post_harvest",
        "def_depth_cm": 6,
        "min_depth_cm": 4,
        "max_depth_cm": 9,
        "incorp_pct": 46,
        "moist_loss_mm": (10, 14),
        "aggressiveness": 1,
        "source": "Arvidsson et al. 2014",
    },
    {
        "id": "aux_mulch",
        "group": "допоміжний",
        "name": "Подрібнення грубих стебел",
        "impl_classes": ["disc_heavy", "mulcher"],
        "def_timing": "post_harvest",
        "def_depth_cm": 7,
        "min_depth_cm": 3,
        "max_depth_cm": 10,
        "incorp_pct": 55,
        "moist_loss_mm": (10, 14),
        "aggressiveness": 1,
        "source": "AHDB 2018",
    },
    {
        "id": "aux_lime_incorp",
        "group": "допоміжний",
        "name": "Заробка меліоранту / добрив (12–15 см)",
        "impl_classes": ["disc_light", "disc_heavy"],
        "def_timing": "autumn",
        "def_depth_cm": 12,
        "min_depth_cm": 10,
        "max_depth_cm": 15,
        "incorp_pct": 52,
        "moist_loss_mm": (12, 16),
        "aggressiveness": 1,
        "source": "DEC-186 (ОБР-125, МЕЛ-12)",
    },
    {
        "id": "aux_leveling",
        "group": "допоміжний",
        "name": "Вирівнювання зябу культиватором",
        "impl_classes": ["cult"],
        "def_timing": "autumn",
        "def_depth_cm": 8,
        "min_depth_cm": 6,
        "max_depth_cm": 12,
        "incorp_pct": 25,
        "moist_loss_mm": (11, 15),
        "aggressiveness": 1,
        "source": "МЕТОДИКА_ОБРОБІТКУ ред. 1.1",
    },
    {
        "id": "aux_moist_close",
        "group": "допоміжний",
        "name": "Ранньовесняне закриття вологи (боронування)",
        "impl_classes": ["harrow", "cult"],
        "def_timing": "early_spring",
        "def_depth_cm": 4,
        "min_depth_cm": 2,
        "max_depth_cm": 6,
        "incorp_pct": 8,
        "moist_loss_mm": (0, 3),
        "aggressiveness": 1,
        "source": "UNL Water",
    },
    # III. Передпосівний обробіток
    {
        "id": "pre_compactor",
        "group": "передпосівний",
        "name": "Передпосівна підготовка компактором",
        "impl_classes": ["compactor", "cult"],
        "def_timing": "pre_sow",
        "def_depth_cm": 4,
        "min_depth_cm": 2,
        "max_depth_cm": 7,
        "incorp_pct": 18,
        "moist_loss_mm": (11, 14),
        "aggressiveness": 1,
        "source": "AHDB PR393; Teagasc",
    },
    {
        "id": "pre_cult",
        "group": "передпосівний",
        "name": "Передпосівна культивація",
        "impl_classes": ["cult", "compactor"],
        "def_timing": "pre_sow",
        "def_depth_cm": 5,
        "min_depth_cm": 3,
        "max_depth_cm": 8,
        "incorp_pct": 22,
        "moist_loss_mm": (12, 16),
        "aggressiveness": 1,
        "source": "AHDB PR393",
    },
    {
        "id": "pre_rolling",
        "group": "передпосівний",
        "name": "Прикочування посівного ложа (коткування)",
        "impl_classes": ["roller"],
        "def_timing": "pre_sow",
        "def_depth_cm": 1,
        "min_depth_cm": 0,
        "max_depth_cm": 2,
        "incorp_pct": 0,
        "moist_loss_mm": (0, 2),
        "aggressiveness": 1,
        "source": "Teagasc; AHDB PR393 (проти слимаків)",
    },
)

_ТИПИ_ЗА_ІД: dict[str, dict[str, Any]] = {t["id"]: t for t in КАТАЛОГ_ТИПІВ_ОПЕРАЦІЙ}

# Поріг лабораторної щільності USDA NRCS (лише орієнтир/привід виміряти в полі, НЕ доказ ущільнення за В-11!)
_ПОРІГ_ЩІЛЬНОСТІ_NRCS: dict[str, float] = {
    "SAND": 1.80,
    "LOAMY SAND": 1.75,
    "SANDY LOAM": 1.65,
    "LOAM": 1.55,
    "SILT LOAM": 1.55,
    "CLAY LOAM": 1.45,
    "SILTY CLAY LOAM": 1.45,
    "CLAY": 1.39,
}


def _fnum(v: Any) -> float | None:
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return float(v)
    return None


def класифікувати_ґрунт_обробітку(
    memory: ПМ.FieldMemoryView,
    правила_обр: dict[str, Any],
) -> dict[str, Any]:
    """Визначає клас ґрунту за глиною % та ЄКО (`ОБР-121`) і звіряє лабораторну щільність з орієнтиром NRCS."""
    zones = memory.soil_zones or []
    clays: list[float] = []
    cecs: list[float] = []
    oms: list[float] = []
    phs: list[float] = []
    bds: list[float] = []
    textures: list[str] = []
    bd_alerts: list[str] = []

    for z in zones:
        if not isinstance(z, dict):
            continue
        src = z.get("значення") if isinstance(z.get("значення"), dict) else z
        for ck in ("clay", "clay_pct", "глина", "глина_відс"):
            cv = _fnum(src.get(ck))
            if cv is not None:
                clays.append(cv)
                break
        for ek in ("CEC", "cec", "ЄКО"):
            ev = _fnum(src.get(ek))
            if ev is not None:
                cecs.append(ev)
                break
        for ok in ("OM", "om", "humus", "гумус"):
            ov = _fnum(src.get(ok))
            if ov is not None:
                oms.append(ov)
                break
        for pk in ("pH_H2O", "pH", "ph"):
            pv = _fnum(src.get(pk))
            if pv is not None:
                phs.append(pv)
                break
        bd_v = _fnum(src.get("BD") if src.get("BD") is not None else src.get("bulk_density"))
        tex = str(src.get("USDA_texture") or src.get("текстура") or "").strip().upper()
        if tex:
            textures.append(tex)
        if bd_v is not None:
            bds.append(bd_v)
            thr = _ПОРІГ_ЩІЛЬНОСТІ_NRCS.get(tex)
            if thr and bd_v > thr:
                z_lbl = str(z.get("зона") or len(bd_alerts) + 1)
                bd_alerts.append(f"зона {z_lbl}: BD={bd_v:.2f} > {thr:.2f} г/см³ ({tex})")

    if not phs and hasattr(memory, "факт"):
        ph_f = memory.факт("soil.ph_h2o")
        if ph_f is not None and _fnum(ph_f.value) is not None:
            phs.append(float(ph_f.value))

    clay_avg = round(sum(clays) / len(clays), 1) if clays else None
    cec_avg = round(sum(cecs) / len(cecs), 1) if cecs else None
    om_avg = round(sum(oms) / len(oms), 2) if oms else None
    ph_avg = round(sum(phs) / len(phs), 2) if phs else None
    bd_avg = round(sum(bds) / len(bds), 2) if bds else None

    l_clay = float(правила_обр["легкий_макс_глина_відс"])
    l_cec = float(правила_обр["легкий_макс_єко"])
    h_clay = float(правила_обр["важкий_мін_глина_відс"])
    h_cec = float(правила_обр["важкий_мін_єко"])

    є_дані_ґрунту = bool(zones) or (clay_avg is not None) or (cec_avg is not None) or bool(textures)
    if not є_дані_ґрунту:
        # За ОБР-121: «Ґрунт не виміряно — як легкий» (обережна межа агресивності), статус чесний "невідомо"
        soil_class = "невідомо"
        eff_class = "легкий"
    elif (
        (clay_avg is not None and clay_avg < l_clay)
        or (cec_avg is not None and cec_avg < l_cec)
        or any(t in ("SAND", "LOAMY SAND", "SANDY LOAM") for t in textures)
    ):
        soil_class = "легкий"
        eff_class = "легкий"
    elif (
        (clay_avg is not None and clay_avg >= h_clay)
        or (cec_avg is not None and cec_avg >= h_cec)
        or any("CLAY" in t for t in textures)
    ):
        soil_class = "важкий"
        eff_class = "важкий"
    else:
        soil_class = "середній"
        eff_class = "середній"

    return {
        "є_аналіз": є_дані_ґрунту,
        "клас_ґрунту": soil_class,
        "дієвий_клас_воріт": eff_class,
        "глина_відс": clay_avg,
        "єко": cec_avg,
        "ор_відс": om_avg,
        "ph_h2o": ph_avg,
        "щільність_г_см3": bd_avg,
        "текстура_usda": textures[0] if textures else None,
        "зони_понад_поріг_nrcs": bd_alerts,
        "плуг_дозволено": not (eff_class == "легкий" and правила_обр["заборона_плуга_на_легкому"]),
    }


def перевірити_доказ_ущільнення(
    виміри: list[dict[str, Any]] | None,
    правила_обр: dict[str, Any],
) -> dict[str, Any]:
    """Перевіряє польові виміри ущільнення консультанта за законом Власника `В-11 / ОБР-124`."""
    min_mpa = float(правила_обр["мін_пенетрометр_мпа"])
    min_vess = int(правила_обр["мін_vess_sq"])
    add_lo, add_hi = правила_обр["додати_нижче_шару_см"]
    reject_dry = bool(правила_обр["відхиляти_сухий_пенетрометр"])

    підтверджені: list[dict[str, Any]] = []
    відхилені: list[str] = []
    глибини_шару: list[float] = []

    for m in (виміри or []):
        if not isinstance(m, dict):
            continue
        kind = str(m.get("вид") or m.get("method") or "").strip().lower()
        if "супут" in kind or "модел" in kind or "lab" in kind or "аналіз" in kind:
            відхилені.append("Супутникові моделі та лабораторна щільність не є доказом ущільнення (В-11)")
            continue
        depth_v = _fnum(m.get("глибина_см") if m.get("глибина_см") is not None else m.get("шар_см"))
        moist = str(m.get("вологість") or m.get("moisture") or "").strip().lower()

        if "пенетро" in kind or "penetrometer" in kind:
            mpa = _fnum(m.get("МПа") if m.get("МПа") is not None else m.get("mpa"))
            if mpa is None:
                continue
            if reject_dry and ("сух" in moist or "dry" in moist):
                відхилені.append(f"Пенетрометр {mpa:g} МПа у сухому ґрунті відхилено (сухий ґрунт завищує опір — AHDB)")
                continue
            if mpa >= min_mpa:
                підтверджені.append({
                    "що": f"Пенетрометр {mpa:g} МПа" + (f" на {depth_v:g} см" if depth_v else ""),
                    "шар_см": depth_v,
                    "джерело": ДЖЕРЕЛА["Bengough"],
                })
                if depth_v is not None:
                    глибини_шару.append(depth_v)
            else:
                відхилені.append(f"Опір {mpa:g} МПа нижчий за поріг {min_mpa:g} МПа (Bengough et al. 2011)")
        elif "vess" in kind or "структур" in kind:
            sq = _fnum(m.get("Sq") if m.get("Sq") is not None else m.get("sq") if m.get("sq") is not None else m.get("бал"))
            if sq is not None and int(sq) >= min_vess:
                підтверджені.append({
                    "що": f"Оцінка структури VESS Sq{int(sq)}",
                    "шар_см": depth_v,
                    "джерело": "SRUC VESS (Sq4–5)",
                })
                if depth_v is not None:
                    глибини_шару.append(depth_v)

    доведено = len(підтверджені) > 0 or (not правила_обр["вимагати_вимір_консультанта"])
    макс_шар = max(глибини_шару) if глибини_шару else None
    if макс_шар is not None:
        d_min = round(макс_шар + add_lo, 1)
        d_max = round(макс_шар + add_hi, 1)
        цільова_см = round((d_min + d_max) / 2.0)
        діапазон_текст = f"{d_min:g}–{d_max:g} см"
    else:
        цільова_см = 32
        діапазон_текст = f"нижня межа шару + {add_lo:g}–{add_hi:g} см"

    return {
        "доведено": доведено,
        "виміри_підтверджені": підтверджені,
        "причини_відхилення": відхилені,
        "шар_підошви_см": макс_шар,
        "рекомендована_глибина_розпушування_см": цільова_см if доведено else None,
        "діапазон_розпушування_текст": діапазон_текст if доведено else None,
        "пояснення": (
            f"Підтверджено польовим виміром ({підтверджені[0]['що']}) → глибина розпушування {діапазон_текст}"
            if підтверджені
            else (відхилені[0] if відхилені else "Польового виміру консультанта немає (щільність з аналізу — не доказ, В-11)")
        ),
    }


def _витягти_історію_обробітків(memory: ПМ.FieldMemoryView) -> list[dict[str, Any]]:
    """Збирає попередню історію обробітків поля з журналу операцій пам'яті (без вигадування відсутніх записів)."""
    out: list[dict[str, Any]] = []
    ops_raw = getattr(memory, "operations", None)
    if isinstance(ops_raw, list):
        for op in ops_raw:
            if not isinstance(op, dict):
                continue
            txt = f"{op.get('type') or ''} {op.get('operation') or ''} {op.get('назва') or ''}".lower()
            if any(w in txt for w in ("оран", "диск", "культив", "чизел", "лущ", "розпуш", "боронув", "котк", "обробіт")):
                out.append({
                    "рік": op.get("season") or op.get("рік"),
                    "операція": op.get("operation") or op.get("назва") or op.get("type"),
                    "глибина_см": op.get("depth_cm") or op.get("глибина_см"),
                    "знаряддя": op.get("machine") or op.get("знаряддя"),
                })
    return out[-6:]


def _знайти_тариф_і_пальне(
    op_type_row: dict[str, Any],
    op_rates: list[dict[str, Any]],
    farm_machines: list[dict[str, Any]],
) -> tuple[float | None, float | None, str | None, float | None]:
    """Шукає реальний тариф (грн/га), норму пального (л/га), назву агрегата і продуктивність (га/добу) з БД господарства.
    ЖОДНИХ вигаданих цін: немає запису в `op_rates` / `farm_machines` -> `None`."""
    tid = op_type_row["id"]
    name_l = op_type_row["name"].lower()
    keys_match: tuple[str, ...] = ()
    if "plow" in tid or "оран" in name_l:
        keys_match = ("оран", "плуг", "plow")
    elif "subsoil" in tid or "розпуш" in name_l:
        keys_match = ("глибок", "розпуш", "subsoil")
    elif "chisel" in tid or "чизел" in name_l:
        keys_match = ("чизел", "chisel")
    elif "striptill" in tid or "strip" in name_l:
        keys_match = ("strip", "стрічк")
    elif "stubble" in tid or "лущ" in name_l or "mulch" in tid or "подрібн" in name_l:
        keys_match = ("лущ", "мульч", "подрібн", "диск", "disc")
    elif "disc" in tid or "заробка" in name_l:
        keys_match = ("диск", "disc", "лущ")
    elif "rolling" in tid or "котк" in name_l or "прикоч" in name_l:
        keys_match = ("котк", "прикоч", "roll")
    elif "moist_close" in tid or "боронув" in name_l:
        keys_match = ("борон", "закриття вологи", "harrow")
    else:
        keys_match = ("культив", "компакт", "передпосів", "cultiv")

    rate_uah: float | None = None
    fuel_l: float | None = None
    for k in keys_match:
        hit_r = next(
            (
                r for r in (op_rates or [])
                if isinstance(r, dict) and k in str(r.get("operation") or r.get("name") or r.get("назва") or "").lower()
            ),
            None,
        )
        if hit_r is not None:
            if _fnum(hit_r.get("rate_uah_ha")) is not None:
                rate_uah = float(hit_r["rate_uah_ha"])
            if _fnum(hit_r.get("fuel_l_ha")) is not None:
                fuel_l = float(hit_r["fuel_l_ha"])
            break

    mach_name: str | None = None
    prod_ha_day: float | None = None
    for m in (farm_machines or []):
        if not isinstance(m, dict):
            continue
        m_txt = f"{m.get('name') or ''} {m.get('model_name') or ''} {m.get('category') or ''} {m.get('operation') or ''}".lower()
        if any(k in m_txt for k in keys_match):
            mach_name = str(m.get("name") or m.get("model_name") or "").strip() or None
            prod_ha_day = _fnum(m.get("productivity_ha_day") if m.get("productivity_ha_day") is not None else m.get("ha_per_day"))
            if fuel_l is None and _fnum(m.get("fuel_l_ha")) is not None:
                fuel_l = float(m["fuel_l_ha"])
            break

    return rate_uah, fuel_l, mach_name, prod_ha_day


def _побудувати_операцію(
    type_id: str,
    *,
    depth_cm: int | None = None,
    passes: int = 1,
    timing: str | None = None,
    conditional: bool = False,
    note: str | None = None,
    op_rates: list[dict[str, Any]],
    farm_machines: list[dict[str, Any]],
    off_budget: bool,
) -> dict[str, Any]:
    t = _ТИПИ_ЗА_ІД[type_id]
    eff_depth = int(depth_cm if depth_cm is not None else t["def_depth_cm"])
    eff_timing = timing or t["def_timing"]
    rate_uah, fuel_l, mach_name, prod_ha_day = _знайти_тариф_і_пальне(t, op_rates, farm_machines)
    cnt = max(1, int(passes))
    cost_val = None if (off_budget or rate_uah is None) else round(rate_uah * cnt, 2)
    fuel_val = round(fuel_l * cnt, 2) if fuel_l is not None else None
    return {
        "type_id": type_id,
        "group": t["group"],
        "назва": t["name"],
        "вікно_код": eff_timing,
        "вікно_назва": ВІКНА_ПРОВЕДЕННЯ[eff_timing]["назва"],
        "сезонне_вікно": ВІКНА_ПРОВЕДЕННЯ[eff_timing]["сезонне_вікно"],
        "глибина_см": eff_depth,
        "мін_глибина_см": t["min_depth_cm"],
        "макс_глибина_см": t["max_depth_cm"],
        "проходів": cnt,
        "режим": "резерв" if conditional else "база",
        "заробка_решток_відс": t["incorp_pct"],
        "втрата_вологи_мм": [t["moist_loss_mm"][0] * cnt, t["moist_loss_mm"][1] * cnt],
        "агрегат": mach_name,
        "продуктивність_га_добу": prod_ha_day,
        "пальне_л_га": fuel_val,
        "вартість_грн_га": cost_val,
        "поза_бюджетом": off_budget,
        "примітка": note,
        "джерело": t["source"],
    }


class ОбробітокРозвязувач(РБ.БазовийРозвязувач):
    назва_профілю = "обробіток_варіанти"
    етап_ід: КП.StageId = "обробіток"
    версія_правил = ВЕРСІЯ_МОДУЛЯ
    читаю_з = (
        "crop_plan",
        "canopy_and_sowing",
        "soil_moisture_profile",
        "nitrogen_and_fertility",
        "residue_and_tillage_state",
        "phytosanitary_state",
    )
    публікую_в_контекст = (
        "residue_and_tillage_state",
        "soil_moisture_profile",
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
        if cross_ctx and "обробіток" in cross_ctx.applied_patches:
            patch.update(cross_ctx.applied_patches["обробіток"])
        if isinstance(kwargs.get("constraint_patch"), dict):
            patch.update(kwargs["constraint_patch"])

        реєстр_правил = (
            kwargs.get("реєстр_правил")
            if isinstance(kwargs.get("реєстр_правил"), ПВ.РеєстрПравилВласника)
            else ПВ.РеєстрПравилВласника.завантажити_типові()
        )
        правила_обр = реєстр_правил.правила_обробітку()

        crop_coup = (cross_ctx.couplings.get("crop_plan").value if (cross_ctx and cross_ctx.couplings.get("crop_plan")) else None) or {}
        sow_coup = (cross_ctx.couplings.get("canopy_and_sowing").value if (cross_ctx and cross_ctx.couplings.get("canopy_and_sowing")) else None) or {}
        moist_coup = (cross_ctx.couplings.get("soil_moisture_profile").value if (cross_ctx and cross_ctx.couplings.get("soil_moisture_profile")) else None) or {}
        fert_coup = (cross_ctx.couplings.get("nitrogen_and_fertility").value if (cross_ctx and cross_ctx.couplings.get("nitrogen_and_fertility")) else None) or {}
        res_coup = (cross_ctx.couplings.get("residue_and_tillage_state").value if (cross_ctx and cross_ctx.couplings.get("residue_and_tillage_state")) else None) or {}
        phyto_coup = (cross_ctx.couplings.get("phytosanitary_state").value if (cross_ctx and cross_ctx.couplings.get("phytosanitary_state")) else None) or {}

        raw_crop_t = kwargs.get("культура") or crop_coup.get("crop_t") or sow_coup.get("crop")
        культура = str(raw_crop_t).strip() if raw_crop_t else None
        ост_рік = max(memory.crop_history) if memory.crop_history else None
        попередник = kwargs.get("попередник") or crop_coup.get("predecessor") or (memory.crop_history.get(ост_рік) if ост_рік is not None else None)
        сцен = str(kwargs.get("сценарій_погоди") or (cross_ctx.weather_scenario if cross_ctx else moist_coup.get("weather_scenario") or "нормальний"))

        ґрунт_інфо = класифікувати_ґрунт_обробітку(memory, правила_обр)
        виміри_вх: list[dict[str, Any]] = list(kwargs.get("виміри_ущільнення") or patch.get("виміри_ущільнення") or [])
        atoms_map = getattr(memory, "atoms", None) or {}
        if "tillage.compaction_measurements" in atoms_map and isinstance(atoms_map["tillage.compaction_measurements"].value, list):
            виміри_вх.extend(atoms_map["tillage.compaction_measurements"].value)
        if "tillage.penetrometer_mpa" in atoms_map:
            виміри_вх.append({
                "вид": "пенетрометр",
                "МПа": atoms_map["tillage.penetrometer_mpa"].value,
                "глибина_см": atoms_map["tillage.compacted_layer_cm"].value if "tillage.compacted_layer_cm" in atoms_map else None,
                "вологість": atoms_map["tillage.moisture_state"].value if "tillage.moisture_state" in atoms_map else "ПВ",
            })
        if "tillage.vess_sq" in atoms_map:
            виміри_вх.append({
                "вид": "VESS",
                "Sq": atoms_map["tillage.vess_sq"].value,
                "глибина_см": atoms_map["tillage.compacted_layer_cm"].value if "tillage.compacted_layer_cm" in atoms_map else None,
            })
        доказ_ущ = перевірити_доказ_ущільнення(виміри_вх, правила_обр)

        # Потреба у вапні з S3 Живлення (або передана явно)
        вапно_т_га = _fnum(kwargs.get("вапно_т_га"))
        if вапно_т_га is None:
            вапно_т_га = _fnum(fert_coup.get("lime_first_pass_t_ha") if fert_coup.get("lime_first_pass_t_ha") is not None else fert_coup.get("lime_t_ha"))
        вапно_активне = bool(вапно_т_га is not None and вапно_т_га >= 0.5)

        # Міст втрат поля з розбору поля (`пакети_планування_8` або `cross_ctx.loss_remaining_by_id`)
        пакети_8 = kwargs.get("analysis_packets_8") or (getattr(cross_ctx, "analysis_packets_8", None) if cross_ctx else None) or {}
        втрати_містка = 0.0
        for p_item in (пакети_8.get("втрати_для_планування") or []):
            if not isinstance(p_item, dict):
                continue
            rcpt = str(p_item.get("одержувач") or "").lower()
            cause = str(p_item.get("причина") or "").lower()
            if "обробіт" in rcpt or any(w in cause for w in ("ущільн", "плужн", "ложе", "ерозі", "обробіт", "структур")):
                val = _fnum(p_item.get("втрата_грн_га"))
                if val is not None:
                    втрати_містка += val
        if втрати_містка == 0.0 and cross_ctx and getattr(cross_ctx, "loss_remaining_by_id", None):
            for lrec in cross_ctx.loss_remaining_by_id.values():
                if lrec.get("етап_власник") == "обробіток" and _fnum(lrec.get("початково_грн_га")):
                    втрати_містка += float(lrec["початково_грн_га"])

        if "off_budget" in kwargs:
            off_budget = bool(kwargs["off_budget"])
        elif "include_ops_in_budget" in kwargs:
            off_budget = not bool(kwargs["include_ops_in_budget"])
        else:
            off_budget = bool(правила_обр["поза_бюджетом_за_замовчуванням"])

        return {
            "memory": memory,
            "cross_ctx": cross_ctx,
            "farm_preset": str(kwargs.get("farm_preset") or (getattr(cross_ctx, "farm_preset", None) if cross_ctx else None) or "збалансований"),
            "реєстр_правил": реєстр_правил,
            "правила_обр": правила_обр,
            "рік_плану": рік_плану,
            "культура": культура,
            "попередник": попередник,
            "сценарій_погоди": сцен,
            "ґрунт": ґрунт_інфо,
            "ущільнення": доказ_ущ,
            "вапно_т_га": вапно_т_га if вапно_активне else 0.0,
            "вапно_активне": вапно_активне,
            "історія_обробітків": _витягти_історію_обробітків(memory),
            "crop_coup": crop_coup,
            "sow_coup": sow_coup,
            "moist_coup": moist_coup,
            "fert_coup": fert_coup,
            "res_coup": res_coup,
            "phyto_coup": phyto_coup,
            "patch": patch,
            "op_rates": list(kwargs.get("op_rates") or []),
            "farm_machines": list(kwargs.get("farm_machines") or []),
            "machine_models": list(kwargs.get("machine_models") or []),
            "off_budget": off_budget,
            "втрати_містка_грн_га": round(втрати_містка, 2),
        }

    def визначити_потреби(self, ctx: dict[str, Any]) -> list[dict[str, Any]]:
        return [
            КР.потреба(
                ід="tillage_3groups_soil_moisture_lime",
                що=f"Сформувати 3 варіанти системи обробітку (Основний · Допоміжний · Передпосівний) під «{ctx['культура']}» ({ctx['рік_плану']})",
                стан=КР.ОБҐРУНТОВАНО if ctx["ґрунт"]["є_аналіз"] else КР.НЕ_ОЦІНЕНО,
                підстава="Ворота класу ґрунту ОБР-121 + закон Власника В-11 (розпушування лише за виміром) + заробка вапна 12–15 см ОБР-125",
                джерела=["docs/product/теми/обробіток.md", "правила_власника.json"],
            )
        ]

    def перевірити_ворота(self, ctx: dict[str, Any], потреби: list[dict[str, Any]]) -> dict[str, Any]:
        if not ctx.get("культура"):
            return КР.ворота(
                КР.НЕ_ДОВЕДЕНО,
                "Культура плану не визначена — обробіток не підставляє культуру за замовчуванням",
                "обробіток_варіанти",
            )
        patch = ctx["patch"]
        if patch.get("force_system") == "plow" and not ctx["ґрунт"]["плуг_дозволено"]:
            return КР.ворота(
                КР.НЕПРИДАТНО,
                "Закон Власника (ВЛ-ОБРОБІТОК-КЛАС-ҐРУНТУ / ОБР-121): на легкому ґрунті (глина < 15 % або ЄКО < 8) оранка заборонена через вітрову ерозію й втрату вологи",
                "ВЛ-ОБРОБІТОК-КЛАС-ҐРУНТУ",
            )
        if patch.get("force_system") == "subsoil" and not ctx["ущільнення"]["доведено"]:
            return КР.ворота(
                КР.НЕПРИДАТНО,
                f"Закон Власника (ВЛ-ОБРОБІТОК-РОЗПУШУВАННЯ-ДОКАЗ / В-11): {ctx['ущільнення']['пояснення']}",
                "ВЛ-ОБРОБІТОК-РОЗПУШУВАННЯ-ДОКАЗ",
            )
        if not ctx["ґрунт"]["є_аналіз"]:
            return КР.ворота(
                КР.ДОПУСТИМО,
                "Аналізу текстури/ЄКО немає — за ОБР-121 діють обережні межі легкого ґрунту (без оранки)",
                "ВЛ-ОБРОБІТОК-КЛАС-ҐРУНТУ",
            )
        return КР.ворота(
            КР.ДОПУСТИМО,
            f"Клас ґрунту «{ctx['ґрунт']['клас_ґрунту']}» — ворота агресивності ОБР-121 відкриті",
            "ВЛ-ОБРОБІТОК-КЛАС-ҐРУНТУ",
        )

    def _оцінити_варіант(
        self,
        *,
        letter: str,
        sys_code: str,
        title: str,
        badge: str,
        ops: list[dict[str, Any]],
        ctx: dict[str, Any],
        потреби: list[dict[str, Any]],
        ворота: dict[str, Any],
        сигнали: list[КП.СигналПерегляду],
    ) -> dict[str, Any]:
        к = ctx["культура"]
        поп = str(ctx["попередник"] or "")
        ґрунт = ctx["ґрунт"]
        ущ = ctx["ущільнення"]
        п_обр = ctx["правила_обр"]
        сцен = ctx["сценарій_погоди"]
        raw_area = ctx["memory"].area_ha
        area_ha = float(raw_area) if (isinstance(raw_area, (int, float)) and float(raw_area) > 0) else None

        base_passes = 0
        cond_passes = 0
        moist_min = 0
        moist_max = 0
        surface_res = 100.0
        max_depth = 0
        has_plow = False
        has_subsoil = False
        has_roller = False
        has_presow = False
        lime_incorp_ok = not ctx["вапно_активне"]
        lime_min_cm = float(п_обр["вапно_заробка_мін_см"])
        lime_max_cm = float(п_обр["вапно_заробка_макс_см"])

        base_costs: list[float] = []
        cond_costs: list[float] = []
        unpriced_base = False
        fuel_base = 0.0
        fuel_known = True
        autumn_days = 0.0
        spring_days = 0.0
        machines_known = bool(ctx["farm_machines"])

        by_group: dict[str, list[dict[str, Any]]] = {"основний": [], "допоміжний": [], "передпосівний": []}

        for op in ops:
            by_group.setdefault(op["group"], []).append(op)
            cnt = int(op["проходів"])
            is_res = op["режим"] == "резерв"
            active_now = (not is_res) or (сцен == "сухий")
            tid = op["type_id"]

            if is_res:
                cond_passes += cnt
                if op["вартість_грн_га"] is not None:
                    cond_costs.append(float(op["вартість_грн_га"]))
            else:
                base_passes += cnt
                if op["вартість_грн_га"] is not None:
                    base_costs.append(float(op["вартість_грн_га"]))
                elif not ctx["off_budget"]:
                    unpriced_base = True
                if op["пальне_л_га"] is not None:
                    fuel_base += float(op["пальне_л_га"])
                else:
                    fuel_known = False

            if op["продуктивність_га_добу"] and area_ha is not None:
                d_need = (area_ha * cnt) / max(5.0, float(op["продуктивність_га_добу"]))
                if op["сезонне_вікно"] == "весна":
                    spring_days += d_need
                else:
                    autumn_days += d_need

            if active_now:
                max_depth = max(max_depth, int(op["глибина_см"]))
                moist_min += int(op["втрата_вологи_мм"][0])
                moist_max += int(op["втрата_вологи_мм"][1])
                for _ in range(cnt):
                    surface_res *= 1.0 - (float(op["заробка_решток_відс"]) / 100.0)
                if tid == "main_plow":
                    has_plow = True
                if tid == "main_subsoil":
                    has_subsoil = True
                if tid == "pre_rolling":
                    has_roller = True
                if op["group"] == "передпосівний" or tid == "main_striptill":
                    has_presow = True

            if ctx["вапно_активне"]:
                d_cm = float(op["глибина_см"])
                if ("disc" in tid or tid in ("aux_lime_incorp", "aux_stubble")) and lime_min_cm <= d_cm <= lime_max_cm:
                    lime_incorp_ok = True

        if ctx["вапно_активне"] and has_plow:
            has_sep_lime = any(
                o["type_id"] == "aux_lime_incorp" and lime_min_cm <= float(o["глибина_см"]) <= lime_max_cm
                for o in ops
            )
            if not has_sep_lime:
                lime_incorp_ok = False

        surface_res_pct = round(max(4.0, surface_res))
        avg_moist_mm = round((moist_min + moist_max) / 2.0, 1)

        # Перевірка законів Власника та агрономічних правил
        блокуючі: list[str] = []
        попередження: list[str] = []

        if has_plow and not ґрунт["плуг_дозволено"]:
            блокуючі.append("ВЛ-ОБРОБІТОК-КЛАС-ҐРУНТУ (ОБР-121): на легкому ґрунті плуг заборонено (вітрова ерозія та втрата вологи)!")
        if has_subsoil and not ущ["доведено"]:
            блокуючі.append(f"ВЛ-ОБРОБІТОК-РОЗПУШУВАННЯ-ДОКАЗ (В-11): {ущ['пояснення']}")
        elif ущ["доведено"] and not has_subsoil:
            попередження.append("ОБР-124: виміряна плужна підошва не знімається у цьому варіанті (Schneider et al. 2017).")

        if ctx["вапно_активне"] and not lime_incorp_ok:
            блокуючі.append(
                f"ВЛ-ОБРОБІТОК-ВАПНО-ЗАРОБКА-СМ (ОБР-125): меліорант ({ctx['вапно_т_га']:g} т/га) має зароблятися у {lime_min_cm:g}–{lime_max_cm:g} см (оранка ховає глибше)!"
            )

        need_bury_corn = ("пшениц" in к.lower() or "ячмін" in к.lower()) and ("кукурудз" in поп.lower())
        if need_bury_corn and surface_res_pct > 35:
            попередження.append(f"AHDB DON / Krebs 2000: після кукурудзи під пшеницю на поверхні лишається {surface_res_pct}% решток (ризик F. graminearum).")
        if "ріпак" in к.lower() and not has_roller:
            попередження.append("Teagasc / AHDB PR393: під ріпак рекомендовано прикочування ложа у Передпосівному блоці.")
        if сцен == "вологий":
            попередження.append("AHDB: у вологий рік перед обробітком обов'язкова перевірка межі пластичності ґрунту.")
        elif сцен == "сухий" and surface_res_pct < 30 and ґрунт["дієвий_клас_воріт"] == "легкий":
            попередження.append(f"NebGuide G1537: у сухий рік на легкому ґрунті мульча {surface_res_pct}% (< 30%) підсилює випаровування й ерозію.")

        # Чесна вартість робіт: поза бюджетом DEC-145 або з op_rates (без вигаданих чисел!)
        if ctx["off_budget"]:
            cost_base_uah: float | None = None
            cost_status = "поза бюджетом (DEC-145)"
        elif base_costs and not unpriced_base:
            cost_base_uah = round(sum(base_costs), 2)
            cost_status = "повна (з тарифів робіт)"
        elif base_costs:
            cost_base_uah = None
            cost_status = "часткова (бракує тарифів у farm_operation_rate)"
        else:
            cost_base_uah = None
            cost_status = "тариф не вказано"

        fuel_total_ha = round(fuel_base, 1) if (fuel_known and fuel_base > 0) else None
        has_load = bool(machines_known and area_ha is not None and (autumn_days > 0 or spring_days > 0))
        peak_util_pct = round(max(autumn_days / 20.0, spring_days / 12.0) * 100.0) if has_load else None

        # 6 канонічних осей Радара 1 (ризики ↓, [0..1]; unknown -> None!)
        r_moist = round(min(0.92, max(0.08, (avg_moist_mm / 58.0) + (0.12 if сцен == "сухий" else 0.0) - (0.08 if surface_res_pct >= 30 else 0.0))), 3)
        r_eros = (
            round(min(0.92, max(0.08, (1.0 - min(0.75, surface_res_pct / 75.0)) * (1.25 if ґрунт["дієвий_клас_воріт"] == "легкий" else 0.65))), 3)
            if ґрунт["є_аналіз"]
            else None
        )
        if ущ["доведено"]:
            r_comp: float | None = 0.14 if has_subsoil else 0.68
        elif ґрунт["є_аналіз"]:
            r_comp = 0.42 if ґрунт["зони_понад_поріг_nrcs"] else 0.18
        else:
            r_comp = None

        r_phyto = round(
            min(0.90, max(0.10, (surface_res_pct / 105.0) if need_bury_corn else (0.14 if has_plow else (0.24 if surface_res_pct <= 55 else 0.40)))),
            3,
        )
        res_cn = _fnum(ctx["res_coup"].get("residue_CN") or ctx["fert_coup"].get("residue_CN"))
        r_seed_n = round(
            min(0.88, max(0.10, (0.16 if has_presow else 0.54) + (0.28 if (ctx["вапно_активне"] and not lime_incorp_ok) else 0.0) + (0.12 if (res_cn and res_cn >= 60) else 0.0))),
            3,
        )
        r_mach = round(min(0.92, max(0.10, (peak_util_pct or 0) / 115.0)), 3) if peak_util_pct is not None else None

        радар_1 = РЕ.побудувати_радар_ризиків(
            "обробіток",
            {
                "втрата_вологи": {"значення": r_moist, "статус": "known", "драйвери": [f"втрата {moist_min}–{moist_max} мм ({base_passes} прох.)"]},
                "ерозія_і_стік": {"значення": r_eros, "статус": "known" if r_eros is not None else "unknown", "драйвери": [f"мульча {surface_res_pct}%"]},
                "ущільнення_структури": {"значення": r_comp, "статус": "known" if r_comp is not None else "unknown", "драйвери": [ущ["пояснення"]]},
                "рештково_фітосанітарний": {"значення": r_phyto, "статус": "known", "драйвери": [f"попередник: {поп or 'не вказано'}"]},
                "іммобілізація_N_і_сівба": {"значення": r_seed_n, "статус": "known", "драйвери": ["вапно 12–15 см OK" if lime_incorp_ok else "конфлікт заробки вапна"]},
                "навантаження_техніки": {"значення": r_mach, "статус": "known" if r_mach is not None else "unknown", "драйвери": [f"пік парку {peak_util_pct}%"] if peak_util_pct is not None else []},
            },
        )

        avg_r1 = float(радар_1.get("середній_ризик") or 0.30)
        радар_2 = РЕ.побудувати_радар_цінності(
            "обробіток",
            {
                "агрономічна_відповідність_полю": {"значення": 0.18 if блокуючі else round(max(0.25, 1.0 - avg_r1 * 0.85), 3), "статус": "known"},
                "економічна_ефективність_маржа": {
                    "значення": round(max(0.20, 0.92 - (cost_base_uah / 6500.0)), 3) if cost_base_uah is not None else None,
                    "статус": "known" if cost_base_uah is not None else "unknown",
                },
                "стійкість_у_3_погодах": {"значення": round(max(0.25, 1.0 - r_moist * 0.75), 3), "статус": "known"},
                "спадкова_користь_t3": {"значення": 0.88 if (surface_res_pct >= 30 and not блокуючі) else 0.56, "статус": "known" if ґрунт["є_аналіз"] else "partial"},
                "технологічна_здійсненність": {"значення": round(1.0 - (r_mach or 0.22) * 0.7, 3) if peak_util_pct is not None else None, "статус": "known" if peak_util_pct is not None else "unknown"},
                "узгодженість_із_пайплайном": {"значення": 0.22 if блокуючі else (0.90 if lime_incorp_ok else 0.45), "статус": "known"},
                "доказовість_опори": {"значення": 0.88 if (ґрунт["є_аналіз"] and ущ["доведено"]) else (0.72 if ґрунт["є_аналіз"] else 0.42), "статус": "known"},
            },
        )

        # 6-осьовий UI-радар якості (0–100, більше = краще) для плиток А · Б · С і «Співставити радари»
        радар_ui_6 = {
            "збереження_вологи": round((1.0 - r_moist) * 100),
            "захист_від_ерозії": round((1.0 - r_eros) * 100) if r_eros is not None else None,
            "структура_ґрунту": round((1.0 - r_comp) * 100) if r_comp is not None else None,
            "фітосанітарія_решток": round((1.0 - r_phyto) * 100),
            "якість_ложа_і_вапно": round((1.0 - r_seed_n) * 100),
            "вчасність_і_дизель": round((1.0 - r_mach) * 100) if r_mach is not None else None,
        }
        відомі_ui = [v for v in радар_ui_6.values() if isinstance(v, (int, float))]
        бал_радара = round(sum(відомі_ui) / len(відомі_ui)) if відомі_ui else 0

        # Неадитивний Міст втрат поля
        close_share = 0.25 if блокуючі else min(0.95, max(0.45, бал_радара / 102.0))
        закрито_містка = round(ctx["втрати_містка_грн_га"] * close_share, 0) if ctx["втрати_містка_грн_га"] > 0 else 0.0

        рішення_етапу = {
            "літера": letter,
            "код_системи": sys_code,
            "назва_системи": title,
            "бейдж": badge,
            "культура": к,
            "попередник": поп or None,
            "клас_ґрунту": ґрунт["клас_ґрунту"],
            "операції": ops,
            "за_групами": {
                "основний": by_group.get("основний") or [],
                "допоміжний": by_group.get("допоміжний") or [],
                "передпосівний": by_group.get("передпосівний") or [],
            },
            "базових_проходів": base_passes,
            "резервних_проходів": cond_passes,
            "макс_глибина_см": max_depth,
            "мульча_на_поверхні_відс": surface_res_pct,
            "втрата_вологи_мм": [moist_min, moist_max],
            "вапно_зароблено_12_15см": lime_incorp_ok,
            "пальне_база_л_га": fuel_total_ha,
            "пальне_усього_л": round(fuel_total_ha * area_ha, 0) if (fuel_total_ha is not None and area_ha is not None) else None,
            "завантаженість_техніки": {
                "техніка_задана": machines_known,
                "осінь_діб": round(autumn_days, 1) if (machines_known and area_ha is not None) else None,
                "весна_діб": round(spring_days, 1) if (machines_known and area_ha is not None) else None,
                "пікове_завантаження_відс": peak_util_pct,
                "причина_не_пораховано": ("немає_площі" if (machines_known and area_ha is None) else None),
            },
            "базова_вартість_грн_га": cost_base_uah,
            "статус_ціни": cost_status,
            "поза_бюджетом": ctx["off_budget"],
            "радар_6_осей": радар_ui_6,
            "бал_радара": бал_радара,
            "блокуючі_правила": блокуючі,
            "попередження_правила": попередження,
            "застосовані_правила_власника": п_обр["rule_ids"],
            "втрати_містка_грн_га": ctx["втрати_містка_грн_га"],
            "закрито_втрат_містка_грн_га": закрито_містка,
        }

        перевірки = [
            КР.перевірка(
                "потреба",
                "Ворота агресивності ґрунту ОБР-121, доказ ущільнення В-11 та заробка меліоранту ОБР-125",
                КР.ПІДТВЕРДЖЕНО if блокуючі else КР.НЕ_ВИЯВЛЕНО,
                рівень="високий" if блокуючі else None,
                підстава=f"Ґрунт: {ґрунт['клас_ґрунту']}; проходів: {base_passes}; мульча: {surface_res_pct}%; волога: −{moist_min}..{moist_max} мм",
                джерело="app/core/мозок/обробіток_варіанти.py + правила_власника.json",
            )
        ]

        вар = КР.варіант(
            ід=f"till_{letter}_{sys_code}_{сцен}",
            назва=f"Варіант {letter} · {title}",
            логіка=f"{badge}; мульча {surface_res_pct}%; втрата вологи {moist_min}–{moist_max} мм; ціна: {cost_status}",
            дії=[{"тип": "обробіток", **o} for o in ops],
            потреби=потреби,
            перевірки=перевірки,
            гроші_=КР.гроші(
                базова=float(cost_base_uah) if cost_base_uah is not None else 0.0,
                можлива=float(cost_base_uah) if cost_base_uah is not None else 0.0,
                без_ціни=("тарифи обробітку не вказані",) if (cost_base_uah is None and bool(ops)) else (),
                можлива_без_ціни=("тарифи обробітку не вказані",) if (cost_base_uah is None and bool(ops)) else (),
            ),
            переваги=[f"Склад (Осн {len(by_group['основний'])} / Доп {len(by_group['допоміжний'])} / Передпос {len(by_group['передпосівний'])}), мульча {surface_res_pct}%"],
            стан="потребує перевірки" if (ворота["стан"] == КР.НЕПРИДАТНО or блокуючі) else "узгоджено",
        )
        КР.доповнити(
            вар,
            розвʼязувач="обробіток",
            рівень_даних=КР.рівень_даних_поля(
                журнал=bool(ctx["історія_обробітків"]),
                історія=bool(ctx["memory"].crop_history),
                аналіз=ґрунт["є_аналіз"],
            ),
            опори=[
                КР.опора("клас ґрунту та ЄКО (ОБР-121)", КР.ДАНІ_ПОЛЯ if ґрунт["є_аналіз"] else КР.НЕВІДОМО),
                КР.опора("польовий вимір ущільнення (В-11)", КР.НОТАТКА_КОНСУЛЬТАНТА if ущ["доведено"] else КР.НЕВІДОМО, ущ["пояснення"]),
            ],
            закриває=[
                {
                    "проблема": "Втрати поля по структурі, волозі й обробітку",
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
            "етап": "обробіток",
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
        к = ctx["культура"]
        if not к:
            return []
        поп = str(ctx["попередник"] or "")
        ґрунт = ctx["ґрунт"]
        ущ = ctx["ущільнення"]
        patch = ctx["patch"]
        is_rape = "ріпак" in к.lower()
        is_winter = "озим" in к.lower()
        seed_d = 2 if is_rape else (4 if "пшениц" in к.lower() else 5)
        incorp_signal = bool(patch.get("incorporate_stubble")) or (
            ("пшениц" in к.lower()) and ("кукурудз" in поп.lower())
        )

        def mk(tid: str, depth: int | None = None, passes: int = 1, timing: str | None = None, cond: bool = False, note: str | None = None) -> dict[str, Any]:
            return _побудувати_операцію(
                tid,
                depth_cm=depth,
                passes=passes,
                timing=timing,
                conditional=cond,
                note=note,
                op_rates=ctx["op_rates"],
                farm_machines=ctx["farm_machines"],
                off_budget=ctx["off_budget"],
            )

        def presow_ops() -> list[dict[str, Any]]:
            arr = [mk("pre_compactor", depth=seed_d)]
            if is_rape:
                arr.append(mk("pre_rolling", depth=1, note="Ущільнення ложа під ріпак (Teagasc; AHDB PR393)"))
            return arr

        # Конструювання 3 змістовно різних варіантів (А · Б · С) залежно від класу ґрунту, решток, вапна й виміру В-11
        eff_cls = ґрунт["дієвий_клас_воріт"]
        forced = patch.get("force_system")

        # Варіант А — Рекомендований програмою за класом ґрунту та фітосанітарною задачею
        if forced == "plow":
            ops_a = [mk("aux_stubble", depth=7), mk("main_plow", depth=24)]
            if ctx["вапно_активне"]:
                ops_a.append(mk("aux_lime_incorp", depth=12, note="Окремий мілкий прохід заробки вапна по зораному"))
            ops_a.extend(presow_ops())
            tpl_a = ("plow", "Оранка оборотна з підготовкою ложа", "Примусово обрано")
        elif patch.get("conserve_moisture") and not ущ["доведено"]:
            if eff_cls == "легкий":
                ops_a = [mk("aux_stubble", depth=6, timing="post_harvest")]
                if ctx["вапно_активне"]:
                    ops_a.append(mk("aux_lime_incorp", depth=12, timing="post_harvest"))
                ops_a.append(mk("main_striptill", depth=22))
                if not is_winter:
                    ops_a.append(mk("aux_moist_close", depth=4))
                ops_a.extend(presow_ops())
                tpl_a = ("striptill", "Вологозберігаючий Strip-Till (консервація вологи)", "Консервація вологи")
            else:
                ops_a = [
                    mk("aux_stubble", depth=6),
                    mk("main_disc_shallow", depth=12 if ctx["вапно_активне"] else 10, note="Одночасна заробка вапна у 12 см" if ctx["вапно_активне"] else None),
                    mk("aux_moist_close", depth=4),
                    *presow_ops(),
                ]
                tpl_a = ("shallow_disc", "Консервувальний мілкий обробіток (збереження ≥ 30 % мульчі)", "Консервація вологи")
        elif eff_cls in ("середній", "важкий") and incorp_signal:
            ops_a = [mk("aux_mulch", depth=7)]
            if ctx["вапно_активне"]:
                ops_a.append(mk("aux_lime_incorp", depth=12))
            ops_a.append(mk("main_chisel", depth=24))
            ops_a.extend(presow_ops())
            tpl_a = ("chisel", "Інтенсивний диско-чизель (заробка решток)", "Рекомендовано солвером")
        else:
            ops_a = [mk("aux_stubble", depth=6)]
            ops_a.append(mk("main_disc_shallow", depth=12 if ctx["вапно_активне"] else 10, note="Одночасна заробка вапна у 12 см" if ctx["вапно_активне"] else None))
            if not is_winter:
                ops_a.append(mk("aux_moist_close", depth=4))
            ops_a.extend(presow_ops())
            tpl_a = ("shallow_disc", "Мілкий консервувальний (дискування 10–12 см)", "Рекомендовано солвером")

        # Варіант Б — Альтернативна технологія (Зняття підошви за В-11, або Strip-Till на легких, або Фітосанітарна оранка на важких)
        if ущ["доведено"]:
            sub_d = int(ущ["рекомендована_глибина_розпушування_см"] or 32)
            ops_b = [
                mk("aux_lime_incorp" if ctx["вапно_активне"] else "aux_stubble", depth=12 if ctx["вапно_активне"] else 8),
                mk("main_subsoil", depth=sub_d, note=f"За польовим виміром В-11 ({ущ['діапазон_розпушування_текст']})"),
                *presow_ops(),
            ]
            tpl_b = ("subsoil", f"Глибоке розпушування ({sub_d} см за виміром В-11)", "За виміром консультанта")
        elif eff_cls == "легкий":
            ops_b = []
            if ctx["вапно_активне"]:
                ops_b.append(mk("aux_lime_incorp", depth=12, timing="post_harvest"))
            else:
                ops_b.append(mk("aux_stubble", depth=6, timing="post_harvest"))
            ops_b.append(mk("main_striptill", depth=22))
            if is_rape:
                ops_b.append(mk("pre_rolling", depth=1))
            tpl_b = ("striptill", "Стрічковий Strip-Till (максимум вологи й мульчі)", "Вологозберігаючий")
        else:
            ops_b = [mk("aux_mulch", depth=8), mk("main_plow", depth=24)]
            if ctx["вапно_активне"]:
                ops_b.append(mk("aux_lime_incorp", depth=12, note="Окремий прохід заробки вапна 12 см після плуга"))
            ops_b.extend(presow_ops())
            tpl_b = ("plow", "Фітосанітарна оранка (макс. заробка інокулюму)", "Макс. фітосанітарія")

        # Варіант С — Третій змістовний варіант (Диско-чизель або Важке дискування у стисле вікно)
        if tpl_a[0] != "chisel" and eff_cls != "легкий":
            first_c = mk("aux_lime_incorp", depth=12, note="Заробка вапна 12 см перед чизелем") if ctx["вапно_активне"] else mk("aux_stubble", depth=7)
            ops_c = [first_c, mk("main_chisel", depth=23), *presow_ops()]
            tpl_c = ("chisel", "Безполицеве чизелювання (23 см)", "Без обертання пласта")
        elif tpl_a[0] != "shallow_disc":
            ops_c = [
                mk("aux_stubble", depth=6),
                mk("main_disc_heavy", depth=14),
                *presow_ops(),
            ]
            tpl_c = ("heavy_disc", "Швидке дворазове дискування (стисле вікно)", "Економія часу й ДП")
        else:
            ops_c = [
                mk("aux_mulch", depth=7),
                mk("main_disc_heavy", depth=14),
                *presow_ops(),
            ]
            tpl_c = ("heavy_disc", "Посилене стерньове дискування (14 см)", "Інтенсивна мульча")

        # Крос-солверні сигнали перегляду `СигналПерегляду`
        сигнали: list[КП.СигналПерегляду] = []
        res_cn = _fnum(ctx["res_coup"].get("residue_CN") or ctx["fert_coup"].get("residue_CN"))
        if res_cn is not None and res_cn >= 65 and not ctx["fert_coup"].get("straw_n_compensated"):
            сигнали.append(
                КП.створити_сигнал_перегляду(
                    severity="оптимізація",
                    emitter_stage="обробіток",
                    target_stage="живлення",
                    target_decision_ref="straw_immobilization_N",
                    reason_human=f"Заробка великої маси соломи з C:N={res_cn:.0f}:1 потребує компенсації мікробної іммобілізації азоту на старті.",
                    evidence_refs=("небо_ротації:іммобілізація_CN",),
                    quantified_impact={"N_starter_kg_ha": 15.0},
                    constraint_patch={"straw_n_compensated": True},
                )
            )

        # W13 КК-11: Ущільнення ґрунту × стрижневий корінь (ріпак, соняшник, цукрові буряки, нут, льон)
        prof_t = ПК.профіль_культури(ctx.get("культура"))
        if prof_t.get("чутливість_до_ущільнення") == "висока" and ущ.get("доведено"):
            сигнали.append(
                КП.створити_сигнал_перегляду(
                    severity="високий_ризик",
                    emitter_stage="обробіток",
                    target_stage="ротація",
                    target_decision_ref="compaction_taproot_guard",
                    reason_human=(
                        f"Доведене ущільнення заважає стрижневому кореню культури «{ctx.get('культура')}» — "
                        f"потрібне глибоке розпушення або перерозподіл поля під культуру з мичкуватою кореневою системою."
                    ),
                    evidence_refs=(ДЖЕРЕЛА["В-11"], "skycore_crop_profiles:КК-11"),
                    quantified_impact={"risk_delta": -0.24},
                    constraint_patch={"avoid_taproot_on_compacted": True, "kk_code": "KK11_COMPACTION_TAPROOT_GUARD"},
                )
            )

        варіанти = [
            self._оцінити_варіант(letter="А", sys_code=tpl_a[0], title=tpl_a[1], badge=tpl_a[2], ops=ops_a, ctx=ctx, потреби=потреби, ворота=ворота, сигнали=сигнали),
            self._оцінити_варіант(letter="Б", sys_code=tpl_b[0], title=tpl_b[1], badge=tpl_b[2], ops=ops_b, ctx=ctx, потреби=потреби, ворота=ворота, сигнали=сигнали),
            self._оцінити_варіант(letter="С", sys_code=tpl_c[0], title=tpl_c[1], badge=tpl_c[2], ops=ops_c, ctx=ctx, потреби=потреби, ворота=ворота, сигнали=сигнали),
        ]

        # Прозорий перелік «Чому інші варіанти відсіяні / заблоковані»
        відсіяні: list[dict[str, str]] = []
        if not ущ["доведено"]:
            відсіяні.append({
                "система": "Глибоке розпушування (28–40 см)",
                "чому": ущ["пояснення"],
                "джерело": ДЖЕРЕЛА["В-11"],
            })
        if not ґрунт["плуг_дозволено"]:
            відсіяні.append({
                "система": "Оборотна оранка (20–25 см)",
                "чому": f"Клас ґрунту «{ґрунт['дієвий_клас_воріт']}» (глина < {ctx['правила_обр']['легкий_макс_глина_відс']:g}% або ЄКО < {ctx['правила_обр']['легкий_макс_єко']:g}): оранка руйнує структуру й викликає вітрову ерозію.",
                "джерело": ДЖЕРЕЛА["ОБР-121"],
            })
        відсіяні.append({
            "система": "Пряма сівба без обробітку (No-Till)",
            "чому": (
                "Ріпак озимий без підготовки дрібного ущільненого ложа втрачає до половини врожаю (LLFG Бернбург; Teagasc)."
                if is_rape
                else "За методикою ред. 1.1 без підтвердженої сівалки прямої сівби не пропонується; на супісках під ярі поступається Strip-Till та мілкому диску (Sleiderink et al. 2024)."
            ),
            "джерело": ДЖЕРЕЛА["Бернбург"] if is_rape else ДЖЕРЕЛА["Sleiderink"],
        })

        farm_preset = str(ctx.get("farm_preset") or "збалансований")
        if farm_preset == "мінімум_ризику_в_посуху":
            _prio_til = {"striptill": 0, "shallow_disc": 1, "chisel": 2, "heavy_disc": 3, "subsoil": 4, "plow": 5}
            варіанти.sort(key=lambda v: (
                1 if (v.get("рішення_етапу") or {}).get("блокуючі_правила") else 0,
                _prio_til.get(str((v.get("рішення_етапу") or {}).get("код_системи") or ""), 9),
            ))
        elif farm_preset == "оздоровлення_поля":
            _prio_til = {"subsoil": 0, "plow": 1, "chisel": 2, "heavy_disc": 3, "striptill": 4, "shallow_disc": 5}
            варіанти.sort(key=lambda v: (
                1 if (v.get("рішення_етапу") or {}).get("блокуючі_правила") else 0,
                _prio_til.get(str((v.get("рішення_етапу") or {}).get("код_системи") or ""), 9),
            ))
        elif farm_preset == "максимум_маржі":
            _prio_cost = {"shallow_disc": 0, "heavy_disc": 1, "striptill": 2, "chisel": 3, "subsoil": 4, "plow": 5}
            варіанти.sort(key=lambda v: (
                1 if (v.get("рішення_етапу") or {}).get("блокуючі_правила") else 0,
                float((v.get("рішення_етапу") or {}).get("вартість_обробітку_грн_га")) if isinstance((v.get("рішення_етапу") or {}).get("вартість_обробітку_грн_га"), (int, float)) else float("inf"),
                float((v.get("рішення_етапу") or {}).get("пальне_л_га")) if isinstance((v.get("рішення_етапу") or {}).get("пальне_л_га"), (int, float)) else float("inf"),
                _prio_cost.get(str((v.get("рішення_етапу") or {}).get("код_системи") or ""), 9),
            ))
        for v in варіанти:
            v["рішення_етапу"]["чому_інші_відсіяні"] = відсіяні
            v["рішення_етапу"]["пресет_господарства"] = farm_preset
        ctx["_чому_інші_відсіяні"] = відсіяні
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
                if lrec.get("етап_власник") == "обробіток" or str(lid).startswith(("loss_till", "loss_phys")):
                    cross_ctx.зафіксувати_закриття_втрати(
                        lid,
                        етап="обробіток",
                        опис=f"Система «{ріш['назва_системи']}» закриває втрати вологи й структури",
                    )
        зв_закр_обр = cross_ctx.зведення_закриття_для_етапу(
            "обробіток",
            попередні_мітки=("ротація", "посів", "живлення", "захист"),
        )
        обраний["закриття_втрат_поля"] = зв_закр_обр
        результат["закриття_втрат_поля"] = зв_закр_обр

        prev_res = (cross_ctx.couplings.get("residue_and_tillage_state").value if cross_ctx.couplings.get("residue_and_tillage_state") else None) or {}
        cross_ctx.опублікувати_стик(
            "residue_and_tillage_state",
            {
                **prev_res,
                "tillage_system": ріш["код_системи"],
                "tillage_title": ріш["назва_системи"],
                "max_depth_cm": ріш["макс_глибина_см"],
                "surface_residue_pct": ріш["мульча_на_поверхні_відс"],
                "lime_incorporated_12_15cm": ріш["вапно_зароблено_12_15см"],
                "base_passes": ріш["базових_проходів"],
            },
            status="known",
            owner_stage="обробіток",
            version=self.версія_правил,
            provenance=("обробіток_варіанти.py",),
        )

        prev_moist = (cross_ctx.couplings.get("soil_moisture_profile").value if cross_ctx.couplings.get("soil_moisture_profile") else None) or {}
        cross_ctx.опублікувати_стик(
            "soil_moisture_profile",
            {
                **prev_moist,
                "tillage_moisture_loss_mm": ріш["втрата_вологи_мм"],
                "mulch_cover_pct": ріш["мульча_на_поверхні_відс"],
            },
            status="known",
            owner_stage="обробіток",
            version=self.версія_правил,
            provenance=("обробіток_варіанти.py", "UNL_Water"),
        )

        prev_money = (cross_ctx.couplings.get("operations_resources_money").value if cross_ctx.couplings.get("operations_resources_money") else None) or {}
        cross_ctx.опублікувати_стик(
            "operations_resources_money",
            {
                **prev_money,
                "tillage_cost_uah_ha": ріш["базова_вартість_грн_га"],
                "tillage_fuel_l_ha": ріш["пальне_база_л_га"],
                "tillage_price_status": ріш["статус_ціни"],
                "tillage_off_budget": ріш["поза_бюджетом"],
            },
            status="known" if (ріш["базова_вартість_грн_га"] is not None or ріш["поза_бюджетом"]) else "partial",
            owner_stage="обробіток",
            version=self.версія_правил,
            provenance=("обробіток_варіанти.py",),
        )

    def запропонувати_альтернативи_за_сигналом(
        self,
        memory: ПМ.FieldMemoryView,
        cross_ctx: КП.ПланКонтекстПоля,
        signal: КП.СигналПерегляду,
    ) -> list[dict[str, Any]]:
        base_patch = dict(cross_ctx.applied_patches.get("обробіток") or {})
        patch_in = signal.constraint_patch or {}
        alts: list[dict[str, Any]] = []
        if patch_in.get("incorporate_stubble"):
            alts.append({
                "ід": "till_alt_incorporate_stubble",
                "етап_власник": "обробіток",
                "назва": "Перехід на інтенсивне подрібнення й заробку стерньового інокулюму (диско-чизель / важкий диск)",
                "пояснення": "Зменшує поверхневий стерньовий інокулюм збудників хвороб за сигналом етапу S4 Захист.",
                "constraint_patch": {**base_patch, "incorporate_stubble": True},
            })
        alts.append({
            "ід": "till_alt_moisture_conservation",
            "етап_власник": "обробіток",
            "назва": "Консервувальний мілкий обробіток зі збереженням ≥ 30 % мульчі",
            "пояснення": "Мінімізує втрату вологи посівного шару та захищає ґрунт від ерозії.",
            "constraint_patch": {**base_patch, "conserve_moisture": True},
        })
        return alts


def оцінити_варіанти_обробітку(
    memory: ПМ.FieldMemoryView,
    *,
    target_season: int | None = None,
    cross_ctx: КП.ПланКонтекстПоля | None = None,
    **kwargs: Any,
) -> dict[str, Any]:
    """Точка входу профілю «обробіток_варіанти» для `розбір.py`, `шлюз_і_черга.py` та `МенеджерПланування`."""
    solver = ОбробітокРозвязувач()
    ctx = solver.побудувати_контекст(memory, cross_ctx=cross_ctx, target_season=target_season, **kwargs)
    res = solver.виконати(memory, cross_ctx=cross_ctx, target_season=target_season, **kwargs)
    res["каталог_груп_3"] = list(КАТАЛОГ_ГРУП_3)
    res["каталог_типів_операцій"] = list(КАТАЛОГ_ТИПІВ_ОПЕРАЦІЙ)
    res["вікна_проведення"] = copy.deepcopy(ВІКНА_ПРОВЕДЕННЯ)
    res["контекст_поля"] = {
        "культура": ctx["культура"],
        "попередник": ctx["попередник"],
        "ґрунт": ctx["ґрунт"],
        "ущільнення": ctx["ущільнення"],
        "вапно_т_га": ctx["вапно_т_га"],
        "вапно_активне": ctx["вапно_активне"],
        "історія_обробітків": ctx["історія_обробітків"],
        "втрати_містка_грн_га": ctx["втрати_містка_грн_га"],
    }
    res["чому_інші_відсіяні"] = (
        res["варіанти"][0]["рішення_етапу"].get("чому_інші_відсіяні")
        if res.get("варіанти")
        else []
    )
    return res
