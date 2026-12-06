# -*- coding: utf-8 -*-
"""ЖВ-016 / A1.4. Діагностика K×ЄКО за канонічними пробами та фактичним сезоном."""
from __future__ import annotations

from datetime import date
from math import isclose, isfinite

from app.core import кабінет
from app.core.аналітика_поля import висновки as В


FACTOR_ID = "живлення.K_ЄКО_історичний_контекст"
RULE = next(p for p in кабінет.ПРАВИЛА if p["ід"] == "живлення_відсоток_від_урожаю")
SOURCE = {**next(s for s in RULE["джерела"] if s["що"].startswith("Калій:")),
          "першоджерело": "https://doi.org/10.1002/saj2.20564",
          "межа": "Огайо: зернова кукурудза, соя, пшениця; класи в публікації приведено до Mehlich-3. "
                  "Бенди NH4Ac і відсотки цього сценарію — чинна інтерпретація кабінету."}
BASE = "Відносний урожай за обмеженого K проти достатнього K; типове правило кабінету, редакція 2."
CLASSES = {"достатньо": 0, **RULE["параметри"]["відсотки"]["K"]}


def _число(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and isfinite(x) and x >= 0


def _дата(x):
    try:
        return date.fromisoformat(x) if isinstance(x, str) else None
    except ValueError:
        return None


def _календар_жнив(metadata, sample, sow):
    """Перевірити історію між найранішою придатною пробою та сівбою в усіх зонах."""
    reasons, sources = [], {}
    seasons = metadata.get("сезони") or []
    for year in range(sample.year, sow.year + 1):
        indexed = [s for s in seasons if isinstance(s, dict) and str(s.get("рік")) == str(year)]
        detail = metadata.get(str(year))
        # У старому агрегаті рядок сезону міг містити лише врожай; повний
        # запис за ключем року тоді додає фактичну дату або ознаку плану.
        entries = [(f"/сезони[рік={year}]", r, "урожай") for r in indexed]
        if isinstance(detail, dict) and detail:
            entries.append((f"/{year}", detail, "урожай_т_га"))
        dated, kinds, has_yield, invalid_date = set(), set(), False, False
        for path, row, yield_key in entries:
            raw_date, kind = row.get("збирання"), row.get("рід")
            if kind:
                kinds.add(kind)
            actual_yield = _число(row.get(yield_key)) and row[yield_key] > 0
            sources.setdefault(path, []).append({"збирання": raw_date, "рід": kind,
                                                 "культура": row.get("культура"),
                                                 "є_запис_урожаю": actual_yield})
            if kind != "план":
                has_yield = has_yield or actual_yield
                if raw_date is not None and raw_date != "":
                    parsed = _дата(raw_date)
                    if parsed is None:
                        invalid_date = True
                    else:
                        dated.add(parsed.isoformat())
        if not entries:
            sources[f"/сезони[рік={year}]"] = []
        # Точність до дня не дозволяє встановити чергу робіт у той самий день.
        day = _дата(next(iter(dated))) if len(dated) == 1 else None
        confirmed_fallow = bool(entries) and all(
            row.get("культура") == "Чорний пар" and row.get("рід") == "факт"
            and row.get("збирання") is None and not _число(row.get(yield_key))
            for _, row, yield_key in entries)
        if invalid_date:
            reason = (f"За {year} рік немає узгодженого фактичного календаря жнив "
                      "через непридатний тип або формат дати; проміжний урожай не виключено.")
        elif "план" in kinds or len(dated) > 1 or (dated and (not day or day.year != year)):
            reason = f"За {year} рік немає узгодженого фактичного календаря жнив; проміжний урожай не виключено."
        elif day and sample < day < sow:
            reason = f"Між відбором і сівбою є інший завершений урожай ({day.isoformat()}); зміна запасу K не визначена."
        elif day in (sample, sow):
            reason = f"Жнива {day.isoformat()} збігаються датою з відбором або сівбою; порядок подій протягом доби невідомий."
        elif day:
            continue
        elif confirmed_fallow:
            continue
        elif has_yield and sample.year < year < sow.year:
            reason = f"Урожай {year} року припадає між відбором і сівбою; зміна запасу K не визначена."
        elif has_yield:
            reason = f"Є врожай {year} року без дати жнив; його порядок щодо відбору і сівби невідомий."
        else:
            reason = f"Історія {year} року не підтверджує час жнив; проміжний урожай не виключено."
        reasons.append(reason)
    return reasons, sources


def _зона(row, facts):
    """Посилання перевіряються разом із ключем показника, пробою, датою та одиницею."""
    refs = [row.get("факт_K"), row.get("факт_ЄКО")]
    zone = {"зона": row.get("zone_id"), "дата": row.get("дата_відбору"), "площа_га": row.get("площа_га"),
            "клас": None, "довідковий_контраст_відс": None, "факти": refs}
    for key, ref in zip(("K", "ЄКО"), refs):
        fact = facts.get(ref) or {}
        claim = fact.get("твердження") or {}
        source = next(iter(fact.get("джерела") or []), {})
        if (claim.get("код") != "ґрунт." + key or claim.get("придатність") != "придатний"
                or not row.get("zone_id") or not row.get("sample_id")
                or source.get("зона_id") != row["zone_id"] or source.get("проба_id") != row["sample_id"]
                or source.get("дата_виміру") != zone["дата"] or not source.get("підполе_sha256")
                or not _число(claim.get("значення")) or claim["значення"] != row.get(key)
                or claim.get("одиниця") != source.get("одиниця") or claim.get("одиниця") != row.get(key + "_одиниця")):
            return {**zone, "чому": f"Не підтверджено адресний вимір {key} цієї проби."}
        if key == "K" and (source.get("метод") != row.get("K_метод") or source.get("метод") != "NH4Ac"
                           or claim["одиниця"] != "мг/кг"):
            return {**zone, "чому": "Цей маршрут потребує обмінного K за NH4Ac у мг/кг."}
        if key == "ЄКО" and claim["одиниця"] not in ("meq/100g", "мекв/100 г", "смоль(+)/кг"):
            return {**zone, "чому": "Одиниця ЄКО несумісна з таблицею бендів."}
    cls = row.get("клас")
    if cls not in CLASSES or not row.get("бенд"):
        return {**zone, "чому": row.get("чому_без_класу") or "У канонічному висновку немає класу K."}
    return {**zone, "клас": cls, "бенд": row["бенд"], "K_мг_кг": row["K"], "метод_K": row["K_метод"],
            "ЄКО": row["ЄКО"], "ЄКО_одиниця": row["ЄКО_одиниця"], "довідковий_контраст_відс": CLASSES[cls]}


def оцінити(поле, сезон, факти, висновки, *, виробник_sha256, факти_сезону=None, джерело_сезону=None,
            ціна_грн_т=None, джерело_ціни=None):
    """Один фактор від результату того самого поля і сезону; старі грошові рядки не є входом."""
    candidates = [x for x in висновки if x.get("твердження", {}).get("код") == "ґрунт.K_зони"
                  and x.get("область", {}).get("поле_id") == поле and x["область"].get("сезон") == сезон]
    if len(candidates) != 1:
        return None
    k_finding = candidates[0]
    farm = k_finding["область"].get("господарство_id")
    by_ref = {В.посилання(f): f for f in факти if f.get("тип") == "факт"
              and f.get("область", {}).get("поле_id") == поле and f["область"].get("господарство_id") == farm}
    rows = [_зона(row, by_ref) for row in k_finding.get("зональні", [])]
    addressed = [r for r in rows if r["клас"]]
    limited = [r for r in addressed if r["довідковий_контраст_відс"] > 0]
    metadata = факти_сезону or {}
    traced = bool(metadata.get("поле") == поле and джерело_сезону and джерело_сезону.get("файл_sha256"))
    general = metadata.get(str(сезон), {}) if traced else {}
    nutrition = (metadata.get("живлення") or {}).get(str(сезон), {}) if traced else {}
    crop = general.get("культура")
    sow, harvest = _дата(general.get("посів")), _дата(general.get("збирання"))
    applied = nutrition.get("K")
    unconfirmed = {"план", "planned", "partial", "частково", "неповно", "неповний", "unknown"}
    if any(str(nutrition.get(key, "")).lower() in unconfirmed for key in ("рід", "статус", "повнота")):
        applied = None
    reasons = []
    harvest_sources = {}
    if not addressed or len(addressed) != len(rows) or len({r["зона"] for r in rows}) != len(rows):
        reasons.append("Не всі зони мають однозначний придатний клас K.")
    if not crop or general.get("рід") == "план" or not sow or not harvest or sow > harvest or harvest.year != сезон:
        reasons.append("Не підтверджено культуру й календар фактичного історичного сезону.")
    elif any(not _дата(r["дата"]) or _дата(r["дата"]) > sow for r in addressed):
        late = any(_дата(r["дата"]) and _дата(r["дата"]) > harvest for r in addressed)
        reasons.append("Проба після збирання; доступність K до сівби не встановлена." if late else
                       "Проба без дати або пізніша за сівбу; стартову забезпеченість K не підтверджено.")
    elif addressed:
        dates = [_дата(r["дата"]) for r in addressed]
        calendar_reasons, harvest_sources = _календар_жнив(metadata, min(dates), sow)
        reasons.extend(calendar_reasons)
    if crop and crop not in {"Кукурудза на зерно", "Соя", "Пшениця озима", "Пшениця яра"}:
        reasons.append("Культура поза зерновою кукурудзою, пшеницею та соєю, перевіреними у джерелі.")
    asof = _дата(k_finding.get("час", {}).get("оцінка_станом_на"))
    if asof and harvest and harvest > asof:
        reasons.append("На дату знань сезон ще не завершено.")
    if not _число(applied):
        reasons.append("Фактичне внесення K невідоме; порожній журнал не підтверджує нуль.")
    elif applied > 0:
        reasons.append("У сезоні внесено K; контроль без K не відтворює цю технологію.")
    relative = [r["довідковий_контраст_відс"] for r in addressed]
    scenario = [min(relative), max(relative)] if relative and not reasons else None
    # Для переведення з відсотка бази достатнього K у т/га потрібний той самий знаменник.
    # Різні зональні класи і середній урожай поля не визначають зональних урожаїв.
    area = k_finding["область"].get("площа_контуру_га")
    areas = [r["площа_га"] for r in rows]
    coverage = (sum(areas) / area if _число(area) and area > 0 and areas
                and all(_число(a) and a > 0 for a in areas) else None)
    fully_covered = coverage is not None and abs(1 - coverage) <= В.ДОПУСК_ПЛОЩІ
    y = general.get("урожай_т_га")
    effect = None
    if scenario and scenario[0] == scenario[1] and fully_covered and _число(y) and y > 0:
        pct = scenario[0]
        effect = y * pct / (100 - pct)
    price_ok = _число(ціна_грн_т) and bool(джерело_ціни)
    per_ha = effect * ціна_грн_т if effect is not None and price_ok else None
    total = per_ha * area if per_ha is not None and isclose(coverage, 1.0) else None
    refs = [В.посилання(k_finding)]
    sources = [{"висновок": refs[0], "первинні_факти": sorted({x for r in addressed for x in r["факти"]})},
               {"правило": RULE["ід"], "редакція": RULE["редакція"], "джерело_K": SOURCE}]
    if traced:
        paths = {f"/{сезон}/{key}": general.get(key) for key in ("посів", "збирання", "культура", "рід", "урожай_т_га")}
        paths.update({f"/живлення/{сезон}/{key}": nutrition.get(key) for key in ("K", "статус", "рід", "повнота")})
        paths.update(harvest_sources)
        sources.append({**джерело_сезону, "підполя": list(paths), "значення": paths,
                        "підзначення_sha256": В.sha256(paths)})
    if price_ok:
        sources.append({"ціна_грн_т": ціна_грн_т, "джерело": джерело_ціни})
    value = {"підзначення_сезону_sha256": sources[2]["підзначення_sha256"] if traced else None,
             "mechanism_id": "ЖВ-016", "method_id": "A1.4", "база": BASE,
             "масштаб_методу": "зони канонічного протоколу", "зони": rows, "охоплення_площі": coverage,
             "культура": crop, "сівба": general.get("посів"), "збирання": general.get("збирання"),
             "внесено_K2O_кг_га": applied if _число(applied) else None, "причини_відмови": reasons,
             "історичний_контраст_відс": scenario, "одиниця_контрасту": "% урожаю за достатнього K",
             "альтернатива": {"метод": "канонічний клас K за ЄКО на дату проби",
                              "стан": "застосовано" if addressed else "не_застосовано"},
             "історичний_сценарій_т_га": effect, "історичний_сценарій_грн_га": per_ha,
             "історичний_сценарій_грн": total,
             "межа_переведення": "Т/га лише за єдиного відсотка в усіх зонах, узгодженої площі й відомого фактичного врожаю.",
             "перекриття": "Той самий K у старому A1.4; із водним стресом можливий спільний шлях засвоєння. Не сумувати.",
             "статус_величини": "умовний зовнішній сценарій" if scenario else "історичну величину не встановлено"}
    if limited:
        state, why = "релевантно", "Є зональні проби з низьким класом K за ЄКО; перевірити забезпеченість живлення."
    elif len(addressed) == len(rows) and addressed:
        state, why = "без_зміни_за_наявними_даними", "У всіх оцінених зонах K достатній за бендом ЄКО."
    else:
        state, why = "потрібні_дані", "Для висновку про забезпеченість потрібні сумісні проби та їхні класи."
    decision = {"стан": state, "роль": "обмеження" if limited else "контекст",
                "чутливість": "клас змінюється зі співвідношенням обмінного K до межі свого бенду ЄКО",
                "доказовість": "лабораторний стан зон" if addressed else "недостатня",
                "масштаб": f"{len(limited)} зон з низьким класом серед {len(addressed)} оцінених",
                "чому": why, "джерело": refs[0]}
    return {"factor_id": FACTOR_ID, "method_id": "A1.4", "назва": "Забезпеченість обмінним K за ЄКО",
            "стан": state, "значення_поля": value, "напрям_впливу": "можливе обмеження" if limited else "невідомо",
            "механізм": "Низький обмінний K у бенді ЄКО може обмежувати живлення рослин; вода змінює доступність K.",
            "керованість": "просторовий контроль живлення", "напрями_рішень": ["живлення"],
            "стани_рішень": {"живлення": decision}, "джерела": sources,
            "revision": В.sha256({"значення": value, "факти": refs, "вхідні_факти": sources[0]["первинні_факти"],
                                  "правило": sources[1], "ціна": sources[-1] if price_ok else None,
                                  "код": виробник_sha256}),
            "історичний_вплив_т_га": None, "історичний_вплив_грн": None,
            "майбутній_ефект_т_га": None, "майбутній_ефект_грн": None}
