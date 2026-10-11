# -*- coding: utf-8 -*-
"""КОМПІЛЯТОР КАНОНІЧНОЇ МАТРИЦІ НОРМ ВИСІВУ · книга → рантайм-JSON.

НАВІЩО ЦЕЙ ФАЙЛ Є. Власник затвердив числову матрицю норм висіву як
книгу Excel `FF-D1-SEED-MATRIX/1.0`. Книга — ЄДИНИЙ числовий авторитет
норми для кукурудзи на зерно й озимого ріпаку. Але рантайм не має права
залежати ні від `openpyxl`, ні від порядку аркушів, ні від того, що
хтось відкрив книгу й зберіг її заново. Тому книга КОМПІЛЮЄТЬСЯ один
раз у детермінований JSON, і саме JSON читає продукт.

ЩО ТУТ ГАРАНТУЄТЬСЯ:
  · `source_workbook_sha256` прив'язує JSON до конкретних байтів книги.
    Інша книга — інший хеш — провал компіляції проти очікуваного;
  · жоден чинний рядок не губиться, і жоден порожній рядок не
    вигадується. 11 із 63 клітинок ґрунт×клімат НЕ мають числа, і вони
    лишаються з НАЗВАНОЮ причиною, а не з нулем (перевірка книги Q23);
  · порожня межа лишається `None`. Ні «від», ні «до» ніколи не стають
    нулем: нуль — це число, а відсутність межі — не число;
  · оригінальний текст кожної клітинки зберігається поруч із
    нормалізованим кодом. Нормалізація — це переклад для машини, а не
    заміна джерела.

ЧОГО ТУТ НЕ БУВАЄ: жодного числа, якого немає в книзі; жодного
«виправлення» агрономії; жодного мережевого запиту.

Запуск:
  python перевірки/компілятор_матриці.py              скомпілювати
  python перевірки/компілятор_матриці.py --перевірити  лише звірити
Код виходу 1 означає «не відправляти».
"""
import argparse
import collections
import hashlib
import json
import pathlib
import sys

sys.stdout.reconfigure(encoding="utf-8")
КОРІНЬ = pathlib.Path(__file__).resolve().parent.parent
КНИГА = (КОРІНЬ / "app" / "core" / "напрями" / "params"
         / "FieldFactor_D1_CANONICAL_Seeding_Matrix_V1_0.xlsx")
ВИХІД = (КОРІНЬ / "app" / "core" / "напрями" / "params"
         / "d1_seed_matrix_v1_0.json")

# Хеш книги, яку затвердив Власник. Книга з іншим хешем — інша книга.
ОЧІКУВАНИЙ_ХЕШ = ("c5c9a13355fbbf70794a8bd3484154c68b"
                  "630c52ab0c5e6aa3501438351747f2")
ВЕРСІЯ_МАТРИЦІ = "FF-D1-SEED-MATRIX/1.0"
СХЕМА = "fieldfactor.d1-seed-matrix/v1"

# ── ОЧІКУВАНИЙ СКЛАД · із самої книги (аркуш 00) і з GO ─────────────────
ОЧІКУВАНО = {
    "aркушів": 21,
    "кукурудза": 37,
    "ріпак": 43,
    "ґрунт_клімат": 63,
    "ґрунт_клімат_без_числа": 11,
    "джерела": 81,
    "рішення": 28,
    "перевірки": 24,
}
АРКУШІ = [
    "00_Почати", "01_Кукурудза", "02_Ріпак", "03_Ґрунт_клімат",
    "04_Чинні_поправки", "05_Калькулятор", "06_Насіння_рослини",
    "07_Геометрія", "08_Погодні_правила", "09_Генетика_строки",
    "10_Джерела", "11_Рішення_Власника", "12_Правила_даних",
    "13_Контроль", "14_Інші_культури", "15_Походження_рядків",
    "16_Claude_оригінал", "17_Gemini_оригінал", "18_Бібліографія_оригінал",
    "19_Вирішені_розбіжності", "20_Контекст_не_норма",
]
# Аркуші 16–20 — історичні. Вони НЕ є конкурентним авторитетом, і
# компілятор не бере з них жодного числа норми.
ІСТОРИЧНІ = {"16_Claude_оригінал", "17_Gemini_оригінал",
             "18_Бібліографія_оригінал", "19_Вирішені_розбіжності",
             "20_Контекст_не_норма"}

# ── СЛОВНИКИ НОРМАЛІЗАЦІЇ · переклад для машини, не заміна джерела ──────
#
# Базис — найважливіша ознака в усій книзі. Схожі насінини, фізично
# посіяні насінини й рослини на збиранні — ТРИ РІЗНІ виміряні речі, і
# без записаної схожості та встановлення вони не порівнюються. 23 із 37
# рядків кукурудзи та 26 із 43 рядків ріпаку — СХОЖІ; 39 із 63 клітинок
# ґрунт×клімат — РОСЛИНИ НА ЗБИРАННЯ.
БАЗИС = {
    "СХОЖІ НАСІНИНИ/ГА": "GERMINABLE_SEEDS_PER_HA",
    "ПОСІЯНІ НАСІНИНИ/ГА": "SOWN_PHYSICAL_SEEDS_PER_HA",
    "РОСЛИНИ/ГА НА ЗБИРАННЯ": "ESTABLISHED_PLANTS_PER_HA_AT_HARVEST",
    "СХОЖІ": "GERMINABLE_SEEDS_PER_HA",
    "ФІЗИЧНІ": "SOWN_PHYSICAL_SEEDS_PER_HA",
}
# Роль числа. Точка НЕ стає точною верхньою межею (12_Правила_даних r20).
РОЛЬ = {
    "ДІАПАЗОН": "RANGE",
    "ОРІЄНТИР": "APPROXIMATE_POINT",
    "ОРІЄНТИР, НЕ МЕЖА": "APPROXIMATE_POINT_NOT_A_LIMIT",
    "СЦЕНАРНА ТОЧКА": "SCENARIO_POINT",
    "ТОЧКА": "POINT",
    "ВЕРХНЯ МЕЖА": "UPPER_LIMIT",
    "НИЖНЯ МЕЖА": "LOWER_LIMIT",
}
# Статус і доказовість — НЕЗАЛЕЖНІ осі (12_Правила_даних r19). Чинне
# LOW-правило рахується; опублікованим дослідом воно від цього не стає.
СТАТУС = {
    "ЧИННЕ ЕКСПЕРТНЕ ПРАВИЛО": "ACTIVE_EXPERT_RULE",
    "ЧИННИЙ РОЗРАХУНКОВИЙ СЦЕНАРІЙ": "ACTIVE_COMPUTED_SCENARIO",
    "ЧИННА ЛОКАЛЬНА ОЦІНКА": "ACTIVE_LOCAL_ESTIMATE",
    "ЧИННИЙ ДЖЕРЕЛЬНИЙ СЦЕНАРІЙ": "ACTIVE_SOURCE_SCENARIO",
    "ЧИННА ДЖЕРЕЛЬНА НОРМА": "ACTIVE_SOURCE_RATE",
    "ЧИННА КЛІТИНКА": "ACTIVE_CELL",
    "ЧИННЕ": "ACTIVE",
    "ЧИННЕ · LOW": "ACTIVE_LOW",
    "ЧИННЕ · контекст": "ACTIVE_CONTEXT",
    "ВИКОНАНО": "DONE",
    "ВИПРАВЛЕНО": "CORRECTED",
    "НЕ ВХОДИТЬ": "NOT_INCLUDED",
}
КАЧАН = {
    "GENERIC": "GENERIC",
    "FIXED": "FIXED",
    "FLEX": "FLEX",
    "ТІЛЬКИ ВКАЗАНИЙ ГЕНОТИП": "NAMED_GENOTYPE_ONLY",
    "ТІЛЬКИ PT305": "NAMED_GENOTYPE_ONLY_PT305",
}
КУЛЬТУРА = {
    "Кукурудза": "MAIZE_GRAIN",
    "Кукурудза на зерно": "MAIZE_GRAIN",
    "Ріпак озимий": "WINTER_OILSEED_RAPE",
    "Обидві": "BOTH",
    "Усі": "ALL",
}


def _хеш(шлях):
    h = hashlib.sha256()
    with open(шлях, "rb") as f:
        for блок in iter(lambda: f.read(1 << 16), b""):
            h.update(блок)
    return h.hexdigest()


def _текст(значення):
    """Текст клітинки без домислів. Порожнє лишається порожнім."""
    if значення is None:
        return None
    т = str(значення).strip()
    return т or None


def _число(значення):
    """Число або `None`. ПОРОЖНЄ НЕ СТАЄ НУЛЕМ — перевірка Q23.

    Нуль — це число, і для норми висіву воно означало б «не сіяти».
    Відсутність межі означає інше: межі немає. Плутати їх тут
    заборонено прямо.
    """
    if значення is None:
        return None
    if isinstance(значення, (int, float)):
        return float(значення)
    т = str(значення).strip().replace(" ", "").replace(" ", "")
    if not т:
        return None
    т = т.replace(",", ".")
    try:
        return float(т)
    except ValueError:
        return None


def _перелік(значення, розділювач=";"):
    т = _текст(значення)
    if not т:
        return []
    return [ч.strip() for ч in т.split(розділювач) if ч.strip()]


def _норм(словник, значення, поле):
    """Нормалізований код + оригінал. Невідоме значення — це ПРОВАЛ.

    Молчазна заміна невідомого коду на `None` з'їла б рядок книги, а
    книга — авторитет. Тому невідоме піднімається як помилка складу.
    """
    т = _текст(значення)
    if т is None:
        return None, None
    if т not in словник:
        raise KeyError("%s: невідоме значення %r" % (поле, т))
    return словник[т], т


# ── ВИТЯГ ПРЕДИКАТІВ ІЗ ТЕКСТУ УМОВИ ───────────────────────────────────
#
# Умови рядків книги записані людською мовою: «ЄКО 5–12 смоль/кг; гумус
# 1,2–2 %», «12,5–15», «Не задане джерелом». Щоб рантайм міг ЗІСТАВИТИ
# поле з рядком, ці умови треба перевести в межі — і саме тут найлегше
# вигадати агрономію, якої в книзі нема.
#
# Тому витяг тут САМЕ КОНСЕРВАТИВНИЙ і живе в КОМПІЛЯТОРІ, а не в
# рантаймі: він версіонується, лягає в JSON поруч із оригінальним
# текстом і перевіряється тестами проти нього. Правило просте:
#   · чиста форма («5–12», «>18», «<5», «70», «30 / 45 / 70») — беремо;
#   · явне «не задано» — рядок НЕ обмежує цей вимір, і фраза зберігається;
#   · усе інше — `NOT_EXTRACTABLE`. Такий рядок НЕ підбирається
#     автоматично за цим виміром, і причина названа.
# Невитягнуте ніколи не стає «підходить».
ПОВНО = "EXTRACTED"
НЕ_ЗАДАНО = "ROW_DOES_NOT_CONSTRAIN_THIS_DIMENSION"
НЕ_ВИТЯГТИ = "NOT_EXTRACTABLE_FROM_THE_ROW_TEXT"

_ТИРЕ = "\u2013\u2014-"
_НЕ_ЗАДАНІ_ФРАЗИ = (
    "не задане", "не задано", "не задані", "не конкретизоване",
    "не визначено", "не підтверджене", "не встановлюю",
    "не зафіксована", "не зафіксовано", "см не задані",
)


def _межі_з_фрагмента(фрагмент):
    """`5–12`, `>18`, `<5`, `15,14` → (низ, верх) або None."""
    import re
    т = (фрагмент or "").strip().replace("\u00a0", " ")
    т = т.replace(",", ".")
    if not т:
        return None
    m = re.fullmatch(r"[<≤]\s*([\d.]+)", т)
    if m:
        return (None, float(m.group(1)))
    m = re.fullmatch(r"[>≥]\s*([\d.]+)", т)
    if m:
        return (float(m.group(1)), None)
    m = re.fullmatch(r"([\d.]+)\s*[%s]\s*([\d.]+)" % _ТИРЕ, т)
    if m:
        низ, верх = float(m.group(1)), float(m.group(2))
        return (низ, верх) if низ <= верх else (верх, низ)
    m = re.fullmatch(r"([\d.]+)", т)
    if m:
        return (float(m.group(1)), float(m.group(1)))
    return None


def _числовий_вимір(текст, ключі, одиниці=()):
    """Межі одного виміру з людського тексту умови.

    `ключі` — як вимір названий у книзі (ЄКО, гумус, органіка).
    """
    import re
    т = текст or ""
    for ключ in ключі:
        for m in re.finditer(re.escape(ключ), т, re.I):
            хвіст = т[m.end():]
            # відрізаємо до наступного розділювача умов
            хвіст = re.split(r"[;)]", хвіст)[0]
            for од in одиниці:
                хвіст = хвіст.replace(од, " ")
            хвіст = хвіст.replace("%", " ").strip()
            межі = _межі_з_фрагмента(хвіст)
            if межі:
                return межі, ПОВНО, т[m.start():m.end()] + " " + хвіст.strip()
            return None, НЕ_ВИТЯГТИ, т[m.start():m.start() + 60]
    return None, НЕ_ЗАДАНО, None


def _міжряддя(текст):
    """Список або діапазон см, або явне «не задано», або не витягти."""
    import re
    т = (текст or "").strip()
    if not т:
        return {"state": НЕ_ЗАДАНО, "original": None}
    низ = т.lower()
    if any(ф in низ for ф in _НЕ_ЗАДАНІ_ФРАЗИ):
        return {"state": НЕ_ЗАДАНО, "original": т,
                "why": "рядок книги прямо не задає міжряддя"}
    # список «30 / 45 / 70»
    if "/" in т and "(" not in т:
        частини = [ч.strip() for ч in т.split("/") if ч.strip()]
        значення = []
        for ч in частини:
            межі = _межі_з_фрагмента(ч)
            if межі is None:
                return {"state": НЕ_ВИТЯГТИ, "original": т}
            значення.extend([межі[0], межі[1]])
        чисті = sorted({v for v in значення if v is not None})
        if чисті:
            return {"state": ПОВНО, "original": т, "values_cm": чисті}
        return {"state": НЕ_ВИТЯГТИ, "original": т}
    if "(" in т or ";" in т:
        return {"state": НЕ_ВИТЯГТИ, "original": т,
                "why": "форма складніша за чистий діапазон або перелік"}
    межі = _межі_з_фрагмента(т)
    if межі is None:
        return {"state": НЕ_ВИТЯГТИ, "original": т}
    низ_, верх_ = межі
    if низ_ == верх_:
        return {"state": ПОВНО, "original": т, "values_cm": [низ_]}
    return {"state": ПОВНО, "original": т, "range_cm": [низ_, верх_]}


def _предикати(ґрунт_текст, міжряддя_текст):
    """Машинні предикати рядка поруч із його оригінальним текстом."""
    єко, єко_стан, єко_вираз = _числовий_вимір(
        ґрунт_текст, ("ЄКО", "ЄKO"), ("смоль/кг", "смоль"))
    ом, ом_стан, ом_вираз = _числовий_вимір(
        ґрунт_текст, ("гумус", "органіка", "ОР", "ОМ"))
    return collections.OrderedDict([
        ("cec_min", None if not єко else єко[0]),
        ("cec_max", None if not єко else єко[1]),
        ("cec_state", єко_стан),
        ("cec_expression", єко_вираз),
        ("om_min", None if not ом else ом[0]),
        ("om_max", None if not ом else ом[1]),
        ("om_state", ом_стан),
        ("om_expression", ом_вираз),
        ("row_spacing", _міжряддя(міжряддя_текст)),
        ("extraction_is_conservative_and_versioned", True),
        ("an_unextractable_dimension_never_counts_as_a_match", True),
    ])


def _аркуш(wb, імʼя):
    ws = wb[імʼя]
    return [[c for c in r] for r in ws.iter_rows(values_only=True)]


def _шапка(рядки, очікуваний_перший):
    """Індекс рядка шапки · у книзі перед нею є титульні рядки."""
    for i, r in enumerate(рядки):
        if _текст(r[0]) == очікуваний_перший:
            return i
    raise KeyError("шапку з першою колонкою %r не знайдено"
                   % очікуваний_перший)


def _дані(рядки, шапка_i):
    return [r for r in рядки[шапка_i + 1:] if _текст(r[0])]


def компілювати():
    import openpyxl                                   # лише на компіляції
    хеш = _хеш(КНИГА)
    if хеш != ОЧІКУВАНИЙ_ХЕШ:
        raise SystemExit(
            "ПРОВАЛ: хеш книги не той.\n  очікувано: %s\n  фактично:  %s\n"
            "Книга з іншим хешем — ІНША книга. Компіляція зупинена."
            % (ОЧІКУВАНИЙ_ХЕШ, хеш))
    wb = openpyxl.load_workbook(КНИГА, data_only=True)
    якщо_бракує = [а for а in АРКУШІ if а not in wb.sheetnames]
    зайві = [а for а in wb.sheetnames if а not in АРКУШІ]
    if якщо_бракує or зайві:
        raise SystemExit("ПРОВАЛ: склад аркушів не той. бракує=%s зайві=%s"
                         % (якщо_бракує, зайві))

    вихід = collections.OrderedDict()
    вихід["schema"] = СХЕМА
    вихід["matrix_version"] = ВЕРСІЯ_МАТРИЦІ
    вихід["source_workbook_name"] = КНИГА.name
    вихід["source_workbook_sha256"] = хеш
    вихід["compiled_sheets"] = list(АРКУШІ)
    вихід["historical_only_sheets"] = sorted(ІСТОРИЧНІ)
    вихід["historical_sheets_are_not_a_rival_authority"] = True
    вихід["runtime_reads_this_json_only"] = True
    вихід["runtime_never_opens_the_workbook_or_the_network"] = True
    вихід["an_empty_bound_is_null_never_zero"] = True
    вихід["scope"] = {
        "crops_governed": ["MAIZE_GRAIN", "WINTER_OILSEED_RAPE"],
        "other_crops_are_an_expansion_map_not_a_rate_authority": True,
        "why": "аркуш 14_Інші_культури прямо каже: КАРТА РОЗШИРЕННЯ; не "
               "автоматична норма D1 v1.0. Тому для шести інших культур "
               "ця матриця нормою не керує",
    }

    # ── НОРМОВІ РЯДКИ · кукурудза й ріпак ───────────────────────────
    for імʼя, ключ in (("01_Кукурудза", "maize_rate_rows"),
                       ("02_Ріпак", "rape_rate_rows")):
        рядки = _аркуш(wb, імʼя)
        hi = _шапка(рядки, "ID")
        гол = [_текст(c) for c in рядки[hi]]
        зібрано = []
        for r in _дані(рядки, hi):
            базис, базис_о = _норм(БАЗИС, r[8], "%s.базис" % імʼя)
            роль, роль_о = _норм(РОЛЬ, r[9], "%s.роль" % імʼя)
            качан, качан_о = _норм(КАЧАН, r[10], "%s.качан" % імʼя)
            статус, статус_о = _норм(СТАТУС, r[11], "%s.статус" % імʼя)
            зібрано.append(collections.OrderedDict([
                ("rule_id", _текст(r[0])),
                ("crop", "MAIZE_GRAIN" if імʼя == "01_Кукурудза"
                 else "WINTER_OILSEED_RAPE"),
                ("genotype_or_scenario", _текст(r[1])),
                ("sowing_date_class", _текст(r[2])),
                ("row_spacing_cm_text", _текст(r[3])),
                ("soil_cec_om_text", _текст(r[4])),
                ("weather_phase_text", _текст(r[5])),
                ("rate_from", _число(r[6])),
                ("rate_to", _число(r[7])),
                ("basis", базис), ("basis_original", базис_о),
                ("range_role", роль), ("range_role_original", роль_о),
                ("ear_type_model", качан), ("ear_type_original", качан_о),
                ("rule_status", статус), ("rule_status_original", статус_о),
                ("evidence_strength", _текст(r[12])),
                ("applies_where", _текст(r[13])),
                ("included_mechanisms", _перелік(r[14], "|")),
                ("source_ids", _перелік(r[15])),
                ("source_urls", _перелік(r[16], "\n")),
                ("reading_rule_priority", _текст(r[17])),
                ("origin_row", _текст(r[18])),
                ("predicates", _предикати(_текст(r[4]), _текст(r[3]))),
            ]))
        вихід[ключ] = зібрано
        вихід[ключ + "_header"] = гол

    # ── КЛІТИНКИ ҒРУНТ × КЛІМАТ ─────────────────────────────────────
    рядки = _аркуш(wb, "03_Ґрунт_клімат")
    hi = _шапка(рядки, "ID")
    клітинки = []
    for r in _дані(рядки, hi):
        базис, базис_о = _норм(БАЗИС, r[10], "03.базис")
        культура, культура_о = _норм(КУЛЬТУРА, r[1], "03.культура")
        від, до = _число(r[8]), _число(r[9])
        клітинки.append(collections.OrderedDict([
            ("cell_id", _текст(r[0])),
            ("crop", культура), ("crop_original", культура_о),
            ("group_genetics", _текст(r[2])),
            ("soil_cec_om_text", _текст(r[3])),
            ("climate_class", _текст(r[4])),
            ("original_from", _число(r[5])),
            ("original_to", _число(r[6])),
            ("scale_per_ha", _число(r[7])),
            ("rate_from", від), ("rate_to", до),
            ("basis", базис), ("basis_original", базис_о),
            ("rule_status", _текст(r[11])),
            ("evidence_strength", _текст(r[12])),
            ("no_duplication_note", _текст(r[13])),
            ("source_ids", _перелік(r[14])),
            ("source_urls", _перелік(r[15], "\n")),
            ("active_interpretation", _текст(r[16])),
            ("original_cell_text", _текст(r[17])),
            ("has_number", від is not None or до is not None),
            ("numeric_null_reason",
             None if (від is not None or до is not None)
             else "книга лишила цю клітинку без числа; порожнє НЕ нуль"),
        ]))
    вихід["soil_climate_cells"] = клітинки

    # ── ЧИННІ ПОПРАВКИ · G7 / G8 / G9 / G12 / GENERIC / MASS_NO_TSW ─
    рядки = _аркуш(wb, "04_Чинні_поправки")
    hi = _шапка(рядки, "ID")
    поправки = []
    for r in _дані(рядки, hi):
        культура, культура_о = _норм(КУЛЬТУРА, r[1], "04.культура")
        поправки.append(collections.OrderedDict([
            ("adjustment_id", _текст(r[0])),
            ("crop", культура), ("crop_original", культура_о),
            ("trigger", _текст(r[2])),
            ("factor_from", _число(r[3])),
            ("factor_to", _число(r[4])),
            ("factor_from_text", _текст(r[3])),
            ("shared_mechanism", _текст(r[5])),
            ("status", _текст(r[6])),
            ("evidence", _текст(r[7])),
            ("applies_to", _текст(r[8])),
            ("must_not_combine", _текст(r[9])),
            ("owner_decisions", _перелік(r[10])),
            ("source_ids", _перелік(r[11])),
        ]))
    вихід["active_adjustments"] = поправки

    # ── ПРОСТІ ДОВІДКОВІ АРКУШІ · зберігаються як є ─────────────────
    прості = (
        ("08_Погодні_правила", "weather_rules", "ID"),
        ("09_Генетика_строки", "genetics_and_dates", "ID"),
        ("10_Джерела", "sources", "ID"),
        ("11_Рішення_Власника", "owner_decisions", "ID"),
        ("12_Правила_даних", "data_rules", "Поле / сутність"),
        ("13_Контроль", "workbook_checks", "ID"),
        ("14_Інші_культури", "other_crops_expansion_map", "Культура"),
        ("15_Походження_рядків", "row_provenance", None),
        ("06_Насіння_рослини", "seed_to_plant_scenarios", "ID"),
        ("07_Геометрія", "geometry_rows", "Культура"),
        ("05_Калькулятор", "calculator", None),
    )
    for імʼя, ключ, перший in прості:
        рядки = _аркуш(wb, імʼя)
        if перший is None:
            вихід[ключ] = [[_текст(c) for c in r] for r in рядки
                           if any(_текст(c) for c in r)]
            continue
        hi = _шапка(рядки, перший)
        гол = [_текст(c) for c in рядки[hi]]
        зібрано = []
        for r in _дані(рядки, hi):
            запис = collections.OrderedDict()
            for к, v in zip(гол, r):
                if к:
                    запис[к] = _текст(v)
            зібрано.append(запис)
        вихід[ключ] = зібрано
        вихід[ключ + "_header"] = [к for к in гол if к]

    return вихід


def перевірити_склад(дані):
    """Склад мусить збігтися з книгою й з GO. Інакше це інша книга."""
    провали = []

    def каже(умова, що, деталь=""):
        if not умова:
            провали.append("%s%s" % (що, (" · " + деталь) if деталь else ""))

    каже(len(дані["compiled_sheets"]) == ОЧІКУВАНО["aркушів"],
         "аркушів не 21", str(len(дані["compiled_sheets"])))
    каже(len(дані["maize_rate_rows"]) == ОЧІКУВАНО["кукурудза"],
         "нормових рядків кукурудзи не 37",
         str(len(дані["maize_rate_rows"])))
    каже(len(дані["rape_rate_rows"]) == ОЧІКУВАНО["ріпак"],
         "нормових рядків ріпаку не 43", str(len(дані["rape_rate_rows"])))
    каже(len(дані["soil_climate_cells"]) == ОЧІКУВАНО["ґрунт_клімат"],
         "клітинок ґрунт×клімат не 63",
         str(len(дані["soil_climate_cells"])))
    без = [к for к in дані["soil_climate_cells"] if not к["has_number"]]
    каже(len(без) == ОЧІКУВАНО["ґрунт_клімат_без_числа"],
         "клітинок без числа не 11", str(len(без)))
    каже(all(к["numeric_null_reason"] for к in без),
         "клітинка без числа без названої причини")
    каже(all(к["rate_from"] is not None or к["rate_to"] is not None
             or not к["has_number"] for к in дані["soil_climate_cells"]),
         "has_number суперечить межам")
    каже(len(дані["sources"]) == ОЧІКУВАНО["джерела"],
         "джерел не 81", str(len(дані["sources"])))
    каже(len(дані["owner_decisions"]) == ОЧІКУВАНО["рішення"],
         "рішень Власника не 28", str(len(дані["owner_decisions"])))
    каже(len(дані["workbook_checks"]) == ОЧІКУВАНО["перевірки"],
         "перевірок книги не 24", str(len(дані["workbook_checks"])))

    # ── ЖОДНОГО ДУБЛЯ ІД ────────────────────────────────────────────
    for ключ, поле in (("maize_rate_rows", "rule_id"),
                       ("rape_rate_rows", "rule_id"),
                       ("soil_climate_cells", "cell_id"),
                       ("active_adjustments", "adjustment_id")):
        іди = [з[поле] for з in дані[ключ]]
        дублі = [і for і, n in collections.Counter(іди).items() if n > 1]
        каже(not дублі, "дублі ID у %s" % ключ, str(дублі))

    # ── НУЛЬ «КАНДИДАТІВ» · перевірка книги Q24 ─────────────────────
    кандидати = [з["rule_id"] for ключ in ("maize_rate_rows",
                                           "rape_rate_rows")
                 for з in дані[ключ]
                 if "КАНДИДАТ" in (з["rule_status_original"] or "").upper()]
    каже(not кандидати, "чинний рядок зі статусом кандидата", str(кандидати))

    # ── БАЗИС КОЖНОГО РЯДКА НАЗВАНИЙ ────────────────────────────────
    for ключ in ("maize_rate_rows", "rape_rate_rows"):
        без_базису = [з["rule_id"] for з in дані[ключ] if not з["basis"]]
        каже(not без_базису, "рядок без базису в %s" % ключ,
             str(без_базису))
    return провали


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--перевірити", action="store_true",
                        help="звірити вже скомпільований JSON, не писати")
    args = parser.parse_args()
    if not КНИГА.exists():
        print("ПРОВАЛ: канонічної книги немає: %s" % КНИГА)
        return 1
    try:
        дані = компілювати()
    except SystemExit as біда:
        print(біда)
        return 1
    except (KeyError, ImportError) as біда:
        print("ПРОВАЛ: %s: %s" % (type(біда).__name__, біда))
        return 1
    провали = перевірити_склад(дані)
    if провали:
        print("ПРОВАЛ складу матриці: %d" % len(провали))
        for п in провали:
            print("   ·", п)
        return 1
    текст = json.dumps(дані, ensure_ascii=False, indent=1,
                       sort_keys=False) + "\n"
    if args.перевірити:
        if not ВИХІД.exists():
            print("ПРОВАЛ: скомпільованого JSON немає: %s" % ВИХІД)
            return 1
        наявний = ВИХІД.read_text(encoding="utf-8")
        if наявний != текст:
            print("ПРОВАЛ: скомпільований JSON розійшовся з книгою. "
                  "Перекомпілюйте: python перевірки/компілятор_матриці.py")
            return 1
        print("PASS: JSON збігається з книгою байт у байт")
    else:
        ВИХІД.write_text(текст, encoding="utf-8")
        print("скомпільовано: %s" % ВИХІД.relative_to(КОРІНЬ))
    print("  книга        : %s" % КНИГА.name)
    print("  sha256       : %s" % дані["source_workbook_sha256"])
    print("  версія       : %s" % дані["matrix_version"])
    print("  аркушів      : %d (історичних %d)"
          % (len(дані["compiled_sheets"]), len(дані["historical_only_sheets"])))
    print("  кукурудза    : %d нормових рядків" % len(дані["maize_rate_rows"]))
    print("  ріпак        : %d нормових рядків" % len(дані["rape_rate_rows"]))
    без = [к for к in дані["soil_climate_cells"] if not к["has_number"]]
    print("  ґрунт×клімат : %d клітинок (%d із числом, %d без числа)"
          % (len(дані["soil_climate_cells"]),
             len(дані["soil_climate_cells"]) - len(без), len(без)))
    print("  джерел       : %d" % len(дані["sources"]))
    print("  рішень       : %d" % len(дані["owner_decisions"]))
    print("  перевірок    : %d" % len(дані["workbook_checks"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
