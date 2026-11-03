# -*- coding: utf-8 -*-
"""Читання пакетів даних, вірних джерелу (`пакети_даних/`, сесія 2, 03.11.2026), для ядра захисту.

Пакети не замінюють загальну базу знань, а стають авторитетом там, де вони сильніші за неї:
- **групи дії** — офіційні списки HRAC 2026, FRAC 2026, IRAC 11.5 (AgroPlace частину кодів зсунув: HPPD 12 → 27);
- **статус речовини в ЄС** — знімок бази ЄС 29.01.2026 (п'ять станів, не булевий);
- **реєстрація в Україні** — перелік (аркуш «2024», знімок 30.01.2026): строк, дата знімка; аркуш охоплює лише
  реєстрації 2020–2024, тож відсутність препарату в ньому — не доказ, що реєстрації немає;
- **ефективність** — записи досліджень рядок у рядок (джерело, рівень доказу, фаза), без зведення.

Ізомер чи ефір без власного коду в офіційному списку (S-метолахлор, флуазифоп-П-бутил) отримує код базової
речовини — правило ядра, назване в `групи_звідки`. Нічого не домислюється: немає в пакеті — None.
"""

import csv
import json
import os
import re

ТЕКА = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "пакети_даних")
_КЕШ = {}

ОФІЦІЙНІ = {"HRAC 2026 Master List (офіційний)": "HRAC 2026", "FRAC Code List 2026 (офіційний)": "FRAC 2026",
            "IRAC MoA Classification v11.5 (офіційний)": "IRAC 11.5"}
ЗНІМОК_ЄС = "знімок бази ЄС 29.01.2026"
ЗНІМОК_ПЕРЕЛІКУ = "перелік пестицидів України, знімок 30.01.2026 (реєстрації 2020–2024)"


def _jsonl(шлях):
    with open(шлях, encoding="utf-8") as ф:
        return [json.loads(р) for р in ф if р.strip()]


def _csv(шлях):
    with open(шлях, encoding="utf-8", newline="") as ф:
        return list(csv.DictReader(ф))


def _читати(назва, функція):
    шлях = os.path.join(ТЕКА, *назва.split("/"))
    ключ = (шлях, os.path.getmtime(шлях) if os.path.isfile(шлях) else None)
    if ключ not in _КЕШ:
        _КЕШ[ключ] = функція(шлях) if ключ[1] else []
    return _КЕШ[ключ]


def ключ(назва):
    return re.sub(r"\s+", " ", str(назва or "").strip().lower())


def _базові(к):
    """Ключі базової речовини для ізомера чи ефіру: s-metolachlor → metolachlor, fluazifop-p-butyl →
    fluazifop-butyl, halauxifen-methyl → halauxifen, bentazone → bentazon."""
    сіль = r"[- ](mono|di|tri)?(isopropyl|dimethyl|methyl)?(ammonium|amine|potassium|sodium|dibromide|dichloride|chloride)( salt)?$"
    варіанти = [re.sub(r"^(s|r|\(s\)|\(r\))-", "", к), re.sub(r"-p-", "-", к), re.sub(r"-p$", "", к),
                re.sub(r"-(methyl|ethyl|butyl|sodium|potassium)$", "", к), re.sub(r"e$", "", к),
                re.sub(сіль, "", к), re.sub(r" \S*(ester|salt)$", "", re.sub(r" \d?-?\S*ethylhexyl ester$", "", к))]
    return [в for в in dict.fromkeys(варіанти) if в != к]


def _склеїти(т):
    return re.sub(r"(.)\1+", r"\1", ключ(т).replace("і", "и").replace("'", "").replace("ʼ", ""))


def англійські(назва_укр):
    """Англійські назви речовини з мосту назв пакета (AgroPlace, база ЄС) — для речовин бази без англійської назви."""
    if "міст" not in _КЕШ:
        м = {}
        for з in _читати("дозволене_використання/речовини_переліку.jsonl", _jsonl):
            for н in [з.get("назва_як_написано"), з.get("ключ")] + list(з.get("інші_написання") or []):
                if н:
                    м.setdefault(_склеїти(н), []).extend(з.get("назва_en_з_мосту") or з.get("назва_єс") or [])
        _КЕШ["міст"] = м
    # Абревіатури, яких міст не знає (МЦПА — MCPA, 2,4-Д — 2,4-D, МЦПБ — MCPB), — за першим словом назви.
    скорочення = {"мцпа": "MCPA", "мцпб": "MCPB", "2,4-д": "2,4-D", "2,4-дб": "2,4-DB"}
    перше = ключ(назва_укр).split(" ")[0] if назва_укр else ""
    return list(dict.fromkeys((_КЕШ["міст"].get(_склеїти(назва_укр)) or []) + ([скорочення[перше]] if перше in скорочення else [])))


def _групи_таблиця():
    т = {}
    for з in _читати("класифікації_груп/речовини.jsonl", _jsonl):
        версія = ОФІЦІЙНІ.get(з.get("джерело"))
        if not версія or not з.get("ключ") or not з.get("код_канонічний"):
            continue
        for код in str(з["код_канонічний"]).split("/"):
            т.setdefault(з["ключ"], {}).setdefault("%s %s" % (з["класифікація"], код.strip()), версія)
    return т


def групи(назва_англ):
    """Офіційні групи дії речовини → ({"HRAC 27": "HRAC 2026", ...}, звідки) або (None, None)."""
    if "групи" not in _КЕШ:
        _КЕШ["групи"] = _групи_таблиця()
    т, к = _КЕШ["групи"], ключ(назва_англ)
    if not к:
        return None, None
    if к in т:
        return dict(т[к]), "офіційний список"
    for б in _базові(к):
        if б in т:
            return dict(т[б]), "офіційний список, код базової речовини «%s»" % б
    сіль = [х for х in т if х.startswith(к + "-") or х.startswith(к + " ")]
    if len(сіль) == 1:
        return dict(т[сіль[0]]), "офіційний список, «%s»" % сіль[0]
    return None, None


def статус_єс(назва_англ):
    """Статус у знімку ЄС: approved / not_approved / expired / pending (як у базі знань) або None."""
    if "єс" not in _КЕШ:
        _КЕШ["єс"] = {ключ(з.get("назва")): з for з in _читати("дозволене_використання/статус_єс.jsonl", _jsonl)}
    з = _КЕШ["єс"].get(ключ(назва_англ))
    if not з or з.get("статус") in (None, "unknown"):
        return None
    return {"статус": з["статус"].replace(" ", "_"), "дата_закінчення": з.get("дата_закінчення_схвалення"),
            "кандидат_на_заміну": з.get("кандидат_на_заміну"), "джерело": ЗНІМОК_ЄС}


def ключ_препарату(назва):
    """Той самий ключ торгової назви, що й у пакеті «дозволене_використання»."""
    from app.core.довідники.пакети import спільне
    return спільне.ключ_препарату(назва)


def реєстрація(назва_препарату):
    """Записи переліку для торгової назви → {"строк_до", "сплила", "джерело"} або None (у знімку немає — це не
    доказ відсутності реєстрації: аркуш охоплює лише 2020–2024)."""
    if "перелік" not in _КЕШ:
        п = {}
        for з in _читати("дозволене_використання/препарати.csv", _csv):
            п.setdefault(з.get("ключ_торгової_назви"), []).append(з)
        _КЕШ["перелік"] = п
    зз = _КЕШ["перелік"].get(ключ_препарату(назва_препарату))
    if not зз:
        return None
    строки = sorted(з.get("строк_реєстрації_до") or "" for з in зз)
    return {"строк_до": строки[-1] or None, "сплила": all(з.get("строк_минув_на_дату_збирання") == "true" for з in зз),
            "записів": len(зз), "джерело": ЗНІМОК_ПЕРЕЛІКУ}


КУЛЬТУРИ_ІНТЕРВАЛІВ = (("пшениц", "winter wheat"), ("жит", "winter rye"), ("ячмін", "barley (spring)"),
                       ("кукурудз", "maize (grain corn)"), ("соняшник", "sunflower"), ("ріпак", "winter oilseed rape"),
                       ("со", "soybean"), ("горох", "field pea"), ("гречк", "buckwheat"))


НЕЗАЛЕЖНІ = r"NDSU|Saskatchewan|LfL|Manitoba|Alberta|Purdue|Iowa|Penn State|Ohio|Minnesota|AHDB|Universit|Extension|Weed Science|Kotoula"


def вид_джерела(назва):
    """Таблиця університету чи держслужби (незалежне) або етикетка виробника (довідка) — DEC-120 п. 2."""
    return "незалежні" if re.search(НЕЗАЛЕЖНІ, str(назва or ""), re.I) else "етикетки"


def інтервал_сівозміни(назви_англ, культура, вид=None):
    """Інтервал сівозміни після гербіциду для культури (пакет «інтервали_сівозміни»: NDSU, Saskatchewan, етикетки,
    LfL) → {"місяців", "джерело", "умова"} — найдовший серед числових рядків джерел; немає числа — None."""
    if "інтервали" not in _КЕШ:
        т = {}
        for з in _читати("інтервали_сівозміни/інтервали.csv", _csv):
            try:
                м = float(з.get("interval_months_min") or "")
            except ValueError:
                continue
            if з.get("proxy") and з["follow_crop"].startswith("winter"):
                continue   # ярий аналог (яра пшениця, канола) не описує озимину, посіяну тієї ж осені

            т.setdefault((ключ(з["substance"]), з["follow_crop"]), []).append((м, з, вид_джерела(з.get("source_name"))))
        _КЕШ["інтервали"] = т
    н = ключ(культура)
    к_англ = next((е for у, е in КУЛЬТУРИ_ІНТЕРВАЛІВ if н.startswith(у) or (" " + у) in н), None)
    if not к_англ:
        return None
    for назва in назви_англ or []:
        к = ключ(назва)
        for кк in [к] + _базові(к):
            рр = [(м, з) for м, з, в in _КЕШ["інтервали"].get((кк, к_англ)) or [] if вид is None or в == вид]
            if рр:
                # «Наступний сезон» (next season, year following, no restriction the year after) збирач записав як 11
                # міс. для ярих культур: це дозвіл сіяти яру культуру наступної весни, а не число місяців.
                сезон = lambda з: re.search(r"next|following|year after|spring after|no restriction", str(з.get("interval_months_text")), re.I)
                явні = [(м, з) for м, з in рр if not (м == 11 and сезон(з))]
                if not явні:
                    з = рр[0][1]
                    return {"місяців": None, "наступний_сезон": True, "джерело": з.get("source_name"),
                            "умова": з.get("condition") or None, "текст": з.get("interval_months_text"), "джерел": len(рр)}
                м, з = max(явні, key=lambda х: х[0])
                return {"місяців": м, "джерело": з.get("source_name"), "умова": з.get("condition") or None,
                        "текст": з.get("interval_months_text"), "джерел": len(рр)}
    return None


def _латина(т):
    """Біноміальні латинські назви з тексту: «Zymoseptoria tritici», «Fusarium graminearum / F. culmorum» → ключі."""
    вихід, рід = [], None
    for р, в in re.findall(r"\b([A-Z][a-z]+|[A-Z]\.)\s+([a-z][a-z-]+)", str(т or "")):
        рід = рід if р.endswith(".") and рід else р
        вихід.append(("%s %s" % (рід, в)).lower())
    return вихід


def оцінки_фунгіцидів_інсектицидів():
    """Оцінки ефективності фунгіцидів та інсектицидів (AHDB, LfL, CPN, NC State, NDSU; пакет 03.11) →
    [(речовина англ., [латинські ключі об'єкта], об'єкт як написано, бал 0–5, джерело)]; без бала 0–5 — пропуск."""
    if "фі" not in _КЕШ:
        в = []
        for з in _читати("ефективність_фунгіцидів_інсектицидів/ефективність.csv", _csv):
            try:
                б = float(з.get("rating_0_5") or "")
            except ValueError:
                continue
            лат = _латина(з.get("object"))
            if лат:
                в.append((ключ(з.get("substance")), лат, з.get("object"), б, з.get("source_name")))
        _КЕШ["фі"] = в
    return _КЕШ["фі"]


def ефективність_записи(назва_англ, культура_шаблони):
    """Записи досліджень для речовини на культурі: {"записів", "джерел", "рівні": {A: n…}, "фази": [...]} або None.
    `культура_шаблони` — підрядки нормалізованої культури пакета («кукурудз», «зернов»)."""
    if "еф" not in _КЕШ:
        е = {}
        for з in _читати("ефективність_записи/записи.csv", _csv):
            try:
                рр = json.loads(з.get("речовини") or "[]")
            except ValueError:
                рр = []
            for р in рр:
                е.setdefault(ключ(р), []).append(з)
        _КЕШ["еф"] = е
    к = ключ(назва_англ)
    зз = _КЕШ["еф"].get(к) or next((_КЕШ["еф"][б] for б in _базові(к) if б in _КЕШ["еф"]), [])
    зз = [з for з in зз if any(ш in (з.get("культура_норм") or "") for ш in культура_шаблони)]
    if not зз:
        return None
    рівні = {}
    for з in зз:
        рівні[з.get("рівень_доказу") or "?"] = рівні.get(з.get("рівень_доказу") or "?", 0) + 1
    return {"записів": len(зз), "джерел": len({з.get("джерело_ід") for з in зз}), "рівні": рівні,
            "фази": sorted({з.get("строк") for з in зз if з.get("строк")})[:8]}
