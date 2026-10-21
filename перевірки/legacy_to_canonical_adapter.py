# -*- coding: utf-8 -*-
"""Сторожа перекладача legacy → канонічна тожсамість · B6.4.

ЩО ВОНА ДОВОДИТЬ. Що всі 127 рядків матриці Блоку 5 стоять у рантаймі
**до одного квалійфікованого ключа**, що жоден не вигаданий і жоден не
загублений, і що мапа не віддає першого таргета там, де документ вимагає
контексту.

ПАРИТЕТ ЧИТАЄТЬСЯ З ДОКУМЕНТА. Сторожа розбирає таблиці §7.1–7.8 тут, у
тесті, і порівнює МНОЖИНАМИ — і ключі рядків, і цілі в кожному рядку
окремо. Лічба «127» нічого не гарантує: можна втратити один рядок і
додати інший.

ОКРЕМО ПЕРЕВІРЯЄТЬСЯ ЖИВЕ ДЖЕРЕЛО. Дев'ятнадцять Product-механізмів
зіставляються з `app/core/механізми.py::МЕХАНІЗМИ`, а не з Report:
Блок 5 §16, ворота 3, вимагає саме цього. Модуль читається, не змінюється.

ЧЕРВОНИЙ РОЗДІЛ — що саме мусить впасти:

 1. НЕВІДОМИЙ LEGACY-КЛЮЧ, ЩО ТИХО МАПИТЬСЯ.
 2. НЕОДНОЗНАЧНА МАПА, ЩО ОБИРАЄ ПЕРШИЙ ТАРГЕТ.
 3. ВИЛУЧЕНА ПЛОЩИНА, ЩО СТАЄ КАНОНІЧНОЮ СУТНІСТЮ.
 4. T1 І T2, ЗМАПЛЕНІ В CAUSE.
 5. G2 → `cause.nitrogen_limitation` НАПРЯМУ.
 6. ПОВТОР MOA, ЗМАПЛЕНИЙ У РЕЗИСТЕНТНІСТЬ.
 7. КІЛЬКІСТЬ ОРАНКИ, ЗМАПЛЕНА В УЩІЛЬНЕННЯ.
 8. НОРМА СІВБИ, ЗМАПЛЕНА В СХОЖІСТЬ / ГУСТОТУ.
 9. ВІДСУТНІЙ СТАН, ЗМАПЛЕНИЙ У НУЛЬ.
10. `PLANE` ЯК СЕМАНТИЧНИЙ ТИП.
"""
import dataclasses
import io
import pathlib
import re
import sys

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(КОРІНЬ))
sys.stdout.reconfigure(encoding="utf-8")

from app.core import evidence_runtime as E  # noqa: E402
from app.core import legacy_canonical_adapter as A  # noqa: E402
from app.core import canonical_registry as R  # noqa: E402
from app.core import механізми as MEX  # noqa: E402

ДОК5 = КОРІНЬ / "docs" / "FIELDFACTOR_MIGRATION_MATRIX_CONTRACT_V1_1_DRAFT.md"
ДОК4 = КОРІНЬ / "docs" / "FIELDFACTOR_EVIDENCE_DATA_STATE_CONTRACT_V1_0.md"
ДОК1 = КОРІНЬ / "docs" / "FIELDFACTOR_SEMANTIC_CONTRACT_V1_1.md"

біди = []
зроблено = []


def chk(назва, умова, деталі=""):
    зроблено.append((назва, bool(умова), деталі))
    if not умова:
        біди.append("%s%s" % (назва, (" · " + деталі) if деталі else ""))


def множини(назва, рантайм, документ):
    лишнє = sorted(set(рантайм) - set(документ))
    бракує = sorted(set(документ) - set(рантайм))
    chk(назва, not лишнє and not бракує,
        "лишнє=%s бракує=%s (%d)"
        % (лишнє[:4] or 0, бракує[:4] or 0, len(set(рантайм))))


def червоний(назва, дія, очікуваний=Exception):
    try:
        дія()
    except очікуваний:
        chk("RED %s" % назва, True, "впало як належить")
        return
    except Exception as e:  # noqa: BLE001
        chk("RED %s" % назва, False, "впало НЕ тим класом: %r" % (e,))
        return
    chk("RED %s" % назва, False, "НЕ впало — правило не діє")


ТЕКСТ5 = io.open(ДОК5, encoding="utf-8").read() if ДОК5.is_file() else ""
ТЕКСТ4 = io.open(ДОК4, encoding="utf-8").read() if ДОК4.is_file() else ""
ТЕКСТ1 = io.open(ДОК1, encoding="utf-8").read() if ДОК1.is_file() else ""

СЕКЦІЇ = (
    ("### 7.1.", "### 7.2.", A.LegacySystem.PRODUCT_MECHANISMS, 19),
    ("### 7.2.", "### 7.3.", A.LegacySystem.REPORT_MECHANISMS, 17),
    ("### 7.3.", "### 7.4.", A.LegacySystem.SCREEN_03_CRITERIA, 25),
    ("### 7.4.", "### 7.5.", A.LegacySystem.RADAR_A, 7),
    ("### 7.5.", "### 7.6.", A.LegacySystem.RADAR_B, 5),
    ("### 7.6.", "### 7.7.", A.LegacySystem.SCREEN_04_LEVERS, 21),
    ("### 7.7.", "### 7.8.", A.LegacySystem.SCREEN_04_PROBLEMS, 18),
    ("### 7.8.", "## 8.", A.LegacySystem.SCREEN_04_TOOLS, 15),
)


def рядки_секції(від, до, txt=None):
    """Рядки однієї секції §7.x. `txt` дає прогнати розбір на копії (§6)."""
    txt = ТЕКСТ5 if txt is None else txt
    i, j = txt.find(від), txt.find(до)
    if i < 0 or j < 0 or j <= i:
        return []
    part = txt[i:j]
    rows = re.findall(r"^\| (\w+) \| (.+?) \| (.+?) \| (.+?) \|$", part, re.M)
    вихід = []
    for rid, legacy, targets, op in rows:
        if rid == "Row" or set(legacy) <= {"-", " "}:
            continue
        вихід.append((rid, legacy.strip(),
                      tuple(re.findall(r"`([a-z]+\.[a-z0-9_]+)`", targets)),
                      op.strip()))
    return вихід


# ══ ЗЕЛЕНИЙ РОЗДІЛ · ПАРИТЕТ ІЗ ДОКУМЕНТОМ ═══════════════════════════

chk("1 залочені документи на місці",
    ДОК5.is_file() and ДОК4.is_file() and ДОК1.is_file())

_усього_док = 0
for n, (від, до, сис, очік) in enumerate(СЕКЦІЇ, start=2):
    рядки = рядки_секції(від, до)
    _усього_док += len(рядки)
    chk("%d %s · рядків у документі = %d" % (n, сис, очік),
        len(рядки) == очік, "фактично %d" % len(рядки))

chk("10 усього рядків матриці = 127", _усього_док == 127,
    "фактично %d" % _усього_док)

# Множини квалійфікованих ключів `(row_id, legacy_id)` по кожній системі.
for n, (від, до, сис, _) in enumerate(СЕКЦІЇ, start=11):
    рядки = рядки_секції(від, до)
    док = {(rid, legacy) for rid, legacy, _, _ in рядки}
    рантайм = {(r.legacy_row_id, r.legacy_id)
               for r in A.all_resolutions() if r.legacy_system == сис}
    множини("%d %s · множина ключів" % (n, сис), рантайм, док)

# Множини ЦІЛЕЙ у кожному рядку окремо. Саме тут ловиться втрачена або
# дописана канонічна ціль, якої лічба рядків не побачила б.
_розбіг_цілей = []
for від, до, сис, _ in СЕКЦІЇ:
    for rid, legacy, цілі, _ in рядки_секції(від, до):
        r = A.find(сис, legacy)
        if r is None:
            _розбіг_цілей.append("%s/%s немає в рантаймі" % (сис, rid))
            continue
        if set(r.canonical_targets) != set(цілі):
            _розбіг_цілей.append(
                "%s/%s: рантайм %s проти документа %s"
                % (сис, rid, sorted(r.canonical_targets), sorted(цілі)))
# ЗАГАРТОВАНО B6.V-R1. `_розбіг_цілей` збирається В ЦИКЛІ, тому на
# порожньому розборі лишався порожнім і ворота давали ЗЕЛЕНО ні про що.
# Тепер умова несе канарку: 127 рядків — лічба, залочена Блоком 5 §16,
# ворота 5; нового нормативного числа тут не вводиться.
chk("19 цілі кожного рядка збігаються з документом",
    _усього_док == 127 and not _розбіг_цілей,
    "розібрано %d рядків · розбіжностей %d: %s"
    % (_усього_док, len(_розбіг_цілей), _розбіг_цілей[:3] or ""))

# Дослівна операція документа збережена в записі, не переписана.
_розбіг_оп = []
for від, до, сис, _ in СЕКЦІЇ:
    for rid, legacy, _, оп in рядки_секції(від, до):
        r = A.find(сис, legacy)
        if r and r.source_operation.replace("'", "") != оп.replace('"', "") \
                .replace("'", ""):
            _розбіг_оп.append("%s/%s" % (сис, rid))
chk("20 дослівна операція документа збережена в кожному записі",
    _усього_док == 127 and not _розбіг_оп,
    "розібрано %d рядків · розбіжностей %d" % (_усього_док, len(_розбіг_оп)))

chk("21 усього розвʼязань = 127 рядків + 5 площин",
    A.resolution_counts()["усього"] == 132,
    str(A.resolution_counts()))

chk("22 адаптер валідний як ціле",
    A.validate_adapter() == (), str(A.validate_adapter()[:2]))


# ── ЖИВЕ ДЖЕРЕЛО · 19/19 із Product, не з Report ─────────────────────
#
# Блок 5 §16, ворота 3. Модуль читається, не змінюється.
_жиі = {"%s / %s" % (m["код"], m["ключ"]) for m in MEX.МЕХАНІЗМИ}
множини("23 19 Product-механізмів узяті з Product МЕХАНІЗМИ",
        A.legacy_keys(A.LegacySystem.PRODUCT_MECHANISMS), _жиі)

chk("24 Report-рядки живуть у ВЛАСНОМУ namespace",
    len(A.legacy_keys(A.LegacySystem.REPORT_MECHANISMS)) == 17
    and A.legacy_keys(A.LegacySystem.REPORT_MECHANISMS)
    != A.legacy_keys(A.LegacySystem.PRODUCT_MECHANISMS),
    "17 проти 19; локальні 19 origin-перевіреними не вважаються")

# Той самий рядок у двох системах — ДВА різні legacy-ключі.
_p = A.resolve(A.LegacySystem.PRODUCT_MECHANISMS, "П1 / холодний_старт")
_r = A.resolve(A.LegacySystem.REPORT_MECHANISMS, "холодний_старт")
chk("25 однакове слово у двох системах — два різні ключі",
    _p.legacy_system != _r.legacy_system
    and _p.canonical_targets == _r.canonical_targets,
    "цілі ті самі, тожсамість ключа — ні")

# Блок 5 §16, ворота 7: рантайм НЕ має інваріанта «канонічних механізмів
# 17» або «19». Перевіряється джерелом адаптера: ні 17, ні 19 у ньому не
# зашиті як цільова лічба.
_дж_адаптера = io.open(КОРІНЬ / "app" / "core" / "legacy_canonical_adapter.py",
                       encoding="utf-8").read()

# ЗАГАРТОВАНО B6.V-R1 · позитивні семантичні анкери замість сліпого зрізу.
# До ремонту `_тіло_адаптера` виходило зі `split('\"\"\"', 2)[2]` без
# жодної перевірки, і на порожньому джерелі «`== 17` тут немає» ставало
# істиною ні про що.
_АНКЕРИ_АДАПТЕРА = ("def resolve", "def resolve_canonical_target",
                    "class LegacyResolution", "_МАТРИЦЯ")


def _тіло_адаптера_з(дж):
    """Тіло без докстринга, або None, якщо зрізу не вийшло."""
    if дж.count('"""') < 2:
        return None
    return дж.split('"""', 2)[2]


def _розбір_адаптера_ок(дж):
    тіло = _тіло_адаптера_з(дж)
    return bool(тіло is not None
                and all(а in тіло for а in _АНКЕРИ_АДАПТЕРА))


def _ворота26(дж):
    тіло = _тіло_адаптера_з(дж)
    return bool(_розбір_адаптера_ок(дж)
                and "== 17" not in тіло and "== 19" not in тіло)


_тіло_адаптера = _тіло_адаптера_з(_дж_адаптера) or ""
chk("25a CANARY джерело адаптера розібране", _розбір_адаптера_ок(_дж_адаптера),
    "бракує анкерів: %s" % (", ".join(
        а for а in _АНКЕРИ_АДАПТЕРА if а not in _тіло_адаптера) or "жодного"))

chk("26 інваріанта «канонічних механізмів 17 або 19» не існує",
    _ворота26(_дж_адаптера) and len(R.canonical_ids()) == 238,
    "канонічний реєстр не знає поняття «кількість механізмів»; "
    "namespace-и різні за побудовою, а не за зашитим числом")


# ══ ЗЕЛЕНИЙ РОЗДІЛ · ЗАКОНИ МАПИ ═════════════════════════════════════

# 1 · детермінованість: кожен ключ розвʼязується однаково двічі
_детерм = all(A.resolve(r.legacy_system, r.legacy_id) is r
              for r in A.all_resolutions())
chk("27 кожен legacy-ключ розвʼязується детерміновано",
    _детерм, "той самий незмінний запис, не новий обʼєкт щоразу")

# 2 · дублів у межах однієї системи немає (перевіряється при збірці)
_дублі = []
for сис in A.ДОЗВОЛЕНІ_СИСТЕМИ - {A.LegacySystem.EVIDENCE_VOCABULARY}:
    ключі = [r.legacy_id for r in A.all_resolutions()
             if r.legacy_system == сис]
    if len(ключі) != len(set(ключі)):
        _дублі.append(сис)
chk("28 дублів legacy-ключа в межах системи немає", not _дублі, str(_дублі))

# 3 · усі канонічні цілі існують у реєстрі
_немає = [ц for r in A.all_resolutions() for ц in r.canonical_targets
          if not R.has_entity(ц)]
chk("29 усі канонічні цілі існують у реєстрі", not _немає, str(_немає[:4]))

# 4 · вилучене не стає активною канонічною тожсамістю
_вилучені = [r for r in A.all_resolutions() if r.retired]
chk("30 вилучене канонічної тожсамості не отримує",
    all(not r.canonical_targets for r in _вилучені) and len(_вилучені) == 7,
    "вилучених %d: 5 площин + L19 t6 + T14 x_rem" % len(_вилучені))

# 5–7 · SIGNAL_ONLY / ACTION_ONLY / PRESENTATION_ONLY не стають Cause
for n, дія in enumerate((A.MigrationAction.SIGNAL_ONLY,
                         A.MigrationAction.ACTION_ONLY,
                         A.MigrationAction.PRESENTATION_ONLY), start=31):
    рядки = [r for r in A.all_resolutions() if r.migration_action == дія]
    chk("%d %s не отримує роли Cause (%d рядків)" % (n, дія, len(рядки)),
        рядки and all(not r.cause_targets for r in рядки)
        and all(r.money_permission == A.MoneyPermission.NONE for r in рядки),
        "жодної придатної до грошей цілі")

# 8 · мапа один-до-багатьох вимагає контексту
_багато = [r for r in A.all_resolutions() if len(r.canonical_targets) > 1]
chk("34 усі мапи один-до-багатьох вимагають контексту",
    _багато and all(r.requires_context for r in _багато)
    and all(r.ambiguity_state == A.AmbiguityState.CONTEXT_REQUIRED
            for r in _багато),
    "таких рядків %d" % len(_багато))

# 9 · перший таргет НЕ віддається
_pH = A.resolve(A.LegacySystem.PRODUCT_MECHANISMS, "Г1 / pH")
chk("35 Г1 / pH → пʼять цілей, контекст обовʼязковий",
    len(_pH.canonical_targets) == 5 and _pH.requires_context
    and _pH.money_permission == A.MoneyPermission.CAUSE_TARGET_PRESENT,
    "три методи pH + стан + причина: «перший» тут нічого не означає")

chk("36 контекст із однією ціллю розвʼязує однозначно",
    A.resolve_canonical_target(
        A.LegacySystem.PRODUCT_MECHANISMS, "Г1 / pH",
        context=("indicator.ph_kcl",)) == "indicator.ph_kcl",
    "споживач назвав метод — адаптер віддав саме його")

chk("37 функції «взяти перший таргет» у модулі немає",
    not any(n for n in dir(A)
            if any(s in n.lower() for s in ("first", "перший", "any_target"))),
    "Блок 5 §5 · GO §39")

# 10 · T1 / T2 — сигнали
for n, (ключ, ціль) in enumerate((
        ("Т1 / невідповідність", "signal.crop_field_mismatch"),
        ("Т2 / провали_під_слабкою",
         "signal.crop_massif_underperformance")), start=38):
    r = A.resolve(A.LegacySystem.PRODUCT_MECHANISMS, ключ)
    chk("%d %s → SIGNAL_ONLY, нуль права на гроші" % (n, ключ.split(" /")[0]),
        r.migration_action == A.MigrationAction.SIGNAL_ONLY
        and r.canonical_targets == (ціль,)
        and r.money_permission == A.MoneyPermission.NONE
        and R.get_entity(ціль).historical_money_role == R.MoneyRole.NONE,
        "борг D11 · Блок 3 §22")

# 11 · G2 не стає азотною Cause
_G2 = A.resolve(A.LegacySystem.PRODUCT_MECHANISMS, "Г2 / N")
chk("40 G2 / N НЕ мапиться в cause.nitrogen_limitation",
    "cause.nitrogen_limitation" not in _G2.canonical_targets
    and "cause.nitrogen_limitation" in _G2.forbidden_targets
    and not _G2.cause_targets
    and _G2.money_permission == A.MoneyPermission.NONE,
    "заборона оголошена ЯВНО, а не лишена відсутністю (D01 §9, борг D10)")

chk("41 G2 розкладається на норму, еталон, перевитрату, практику й правило",
    set(_G2.canonical_targets) == {
        "indicator.nitrogen_rate", "indicator.nitrogen_rate_reference",
        "indicator.nitrogen_overspend", "practice.fertilizer_application",
        "violation.nitrogen_rate_rule"},
    "ресурсний контур окремо від причинного")

# 12 · РОЗВЕДЕННЯ MOA
MOA = {
    "сезони з використанням": "indicator.moa_seasons_with_use",
    "застосувань за сезон": "indicator.same_moa_applications_per_season",
    "довжина серії": "indicator.moa_streak_length",
    "резистентність (стан)": "state.pest_resistance",
    "підозра на резистентність": "signal.suspected_resistance",
    "недостатній контроль": "signal.insufficient_target_control",
    "тиск відбору (причина)": "cause.resistance_selection_pressure",
}
chk("42 сім понять MOA — сім РІЗНИХ канонічних ID",
    len(set(MOA.values())) == 7
    and all(R.has_entity(ц) for ц in MOA.values()),
    " · ".join(sorted(MOA)))

_роки_moa = [A.resolve(A.LegacySystem.SCREEN_03_CRITERIA, k)
             for k in ("тріазоли_років", "тіофанат_років",
                       "стробілурини_років", "accase_років", "als_років")]
chk("43 «роки MOA» мапляться ЛИШЕ в сезони з використанням",
    all(r.canonical_targets == ("indicator.moa_seasons_with_use",)
        for r in _роки_moa)
    and all(not r.cause_targets for r in _роки_moa),
    "CW-01: count не стає серією, не стає резистентністю, не стає втратою")

_за_сезон = A.resolve(A.LegacySystem.SCREEN_03_CRITERIA, "тріазоли_за_сезон")
chk("44 «за сезон» не тягне за собою резистентності",
    "state.pest_resistance" not in _за_сезон.canonical_targets
    and "signal.suspected_resistance" not in _за_сезон.canonical_targets
    and "cause.resistance_selection_pressure"
    not in _за_сезон.canonical_targets,
    "повтор MOA резистентності НЕ підтверджує (Блок 5 ворота 46)")

chk("45 cause.protection_failure не існує ніде",
    not R.has_entity("cause.protection_failure")
    and not any("protection_failure" in ц
                for r in A.all_resolutions() for ц in r.canonical_targets),
    "генерична «невдача захисту» канонічною сутністю не є")

# 13 · РОЗВЕДЕННЯ ОБРОБІТКУ
ОРАНКА = ("indicator.ploughing_season_count", "indicator.ploughing_share",
          "indicator.tillage_pass_count", "state.soil_compaction",
          "cause.mechanical_root_restriction")
chk("46 пʼять понять обробітку — пʼять РІЗНИХ канонічних ID",
    len(set(ОРАНКА)) == 5 and all(R.has_entity(ц) for ц in ОРАНКА),
    "кількість сезонів · частка · проходи · ущільнення · обмеження кореня")

_оранка = A.resolve(A.LegacySystem.SCREEN_03_CRITERIA, "оранка_3")
chk("47 оранка_3 несе І кількість, І частку — окремими цілями",
    "indicator.ploughing_season_count" in _оранка.canonical_targets
    and "indicator.ploughing_share" in _оранка.canonical_targets
    and _оранка.requires_context,
    "CW-02: частка лише з явним знаменником, count зберігається сирим")

chk("48 кількість оранки НЕ мапиться в ущільнення",
    "state.soil_compaction" not in _оранка.canonical_targets
    and "cause.mechanical_root_restriction" not in _оранка.canonical_targets
    and "indicator.tillage_pass_count" not in _оранка.canonical_targets,
    "Блок 5 ворота 50–51: назва системи обробітку знака ефекту не дає")

# 14 · РОЗВЕДЕННЯ СІВБИ Й СХОДІВ
СІВБА = ("practice.seeding_rate", "practice.seeding_depth",
         "state.seed_soil_contact", "indicator.seed_germination",
         "indicator.establishment_fraction",
         "indicator.established_plant_population")
chk("49 норма, розміщення, схожість, сходи й густота — РІЗНІ ID",
    len(set(СІВБА)) == 6 and all(R.has_entity(ц) for ц in СІВБА),
    "Блок 5 ворота 54–57")

_сівба = A.resolve(A.LegacySystem.RADAR_B, "sowing")
chk("50 вісь sowing вимагає контексту — норма не віддається за сходи",
    _сівба.requires_context
    and "practice.seeding_rate" in _сівба.canonical_targets
    and "indicator.established_plant_population" in _сівба.canonical_targets,
    "запитавши про сходи, споживач НЕ отримає норму сівби першим таргетом")

# 15 · ЗАХИСТ
chk("51 підозра, недостатній контроль і тиск відбору — три різні ID",
    R.get_entity("signal.suspected_resistance").historical_money_role
    == R.MoneyRole.NONE
    and R.get_entity("signal.insufficient_target_control")
    .historical_money_role == R.MoneyRole.NONE
    and R.get_entity("cause.resistance_selection_pressure")
    .historical_money_role == R.MoneyRole.CAUSE_ELIGIBLE,
    "сигнали грошей не володіють; причина лише ПРИДАТНА")

# 16 · ПЛОЩИНИ
_площини = [r for r in A.all_resolutions()
            if r.legacy_system == A.LegacySystem.PLANES]
множини("52 пʼять легасі-площин узяті з живого джерела",
        {r.legacy_id for r in _площини}, set(MEX.ПОРЯДОК_ПЛОЩИН))

chk("53 площина не створює семантичного типу PLANE",
    all(not r.canonical_targets and r.retired
        and r.presentation_grouping_allowed
        and r.money_permission == A.MoneyPermission.NONE
        for r in _площини)
    and "PLANE" not in R.ДОЗВОЛЕНІ_ТИПИ
    and "PLANE IS NOT A CANONICAL SEMANTIC ENTITY" in ТЕКСТ1,
    "групування показу дозволене, канонічна роль вилучена (борг D07)")

chk("54 площина не стає другим грошовим леджером",
    all(r.money_permission == A.MoneyPermission.NONE for r in _площини),
    "борг D08 · Блок 5 §10")


# ══ 17 · КРОСВОК СЛОВНИКА ДОКАЗУ ═════════════════════════════════════

chk("55 кросвок покриває 25 legacy-термінів",
    len(A.all_evidence_terms()) == 25,
    "фактично %d" % len(A.all_evidence_terms()))

# Терміни, що ЗМІШУЮТЬ кілька понять, мусять вимагати контексту, а не
# зводитись до одного вгаданого enum.
ЗМІШАНІ = ("оцінено", "за правилом", "даних немає", "не розраховується",
           "criterion None", "approved=false",
           "підтверджено на господарстві", "доведено",
           "не оцінюється: немає скаутингу")
_не_вимагають = [t for t in ЗМІШАНІ
                 if not A.resolve_evidence_term(t).requires_context]
chk("56 змішані legacy-терміни вимагають контексту, не вгадуються",
    not _не_вимагають, "без контексту: %s" % (_не_вимагають or 0))

# Терміни, вилучені як канонічний стан.
for n, t in enumerate(("з даних", "confidence A/B/C/D"), start=57):
    c = A.resolve_evidence_term(t)
    chk("%d «%s» вилучений як канонічний стан" % (n, t),
        c.retired_as_canonical and c.migration_action == A.MigrationAction.RETIRE
        and not (c.data_states + c.origin_types + c.finding_states
                 + c.approval_states + c.missing_reasons + c.effect_classes),
        "координати не вигадані замість вилучення")

# `кандидат` — гіпотеза, не клас доказу й не дозвіл на гроші.
_канд = A.resolve_evidence_term("кандидат")
chk("59 «кандидат» не є класом доказу й не дає грошей",
    not _канд.is_evidence_class
    and _канд.effect_classes == (E.EffectEvidenceClass.ASSOCIATION_ONLY,),
    "Блок 4 D1: diagnostic hypothesis / candidate signal")

# `підтверджено на господарстві` не мапиться автоматично в LOCAL_IDENTIFIED.
_підтв = A.resolve_evidence_term("підтверджено на господарстві")
chk("60 «підтверджено на господарстві» не стає LOCAL_IDENTIFIED автоматично",
    _підтв.requires_context
    and E.EffectEvidenceClass.ASSOCIATION_ONLY in _підтв.effect_classes
    and E.EffectEvidenceClass.LOCAL_IDENTIFIED in _підтв.effect_classes
    and "асоціація, не дослід" in _підтв.notes,
    "Блок 4 D2 · чинний радар А вживає це навколо асоціацій")

# ВІДСУТНІЙ СТАН НЕ СТАЄ НУЛЕМ І НЕ ЗЛИВАЄТЬСЯ З ІНШИМ.
_замало = A.resolve_evidence_term("замало даних")
_сигналу = A.resolve_evidence_term("сигналу немає")
chk("61 INSUFFICIENT_SAMPLE і NO_SIGNAL_DETECTED не злиті",
    _замало.data_states == (E.DataState.INSUFFICIENT_SAMPLE,)
    and _замало.finding_states == (E.FindingState.UNKNOWN,)
    and _сигналу.missing_reasons == (E.MissingReason.NO_SIGNAL_DETECTED,)
    and _замало.missing_reasons != _сигналу.missing_reasons,
    "E5-5: детектор відпрацював проти «даних для тесту бракує»")

chk("62 «сигналу немає» не дає нульового ефекту",
    _сигналу.effect_classes == (E.EffectEvidenceClass.UNKNOWN_EFFECT,),
    "NO_SIGNAL_DETECTED != zero effect")

chk("63 «немає агрохімії» дає NOT_MEASURED + UNKNOWN, не нуль і не «добре»",
    A.resolve_evidence_term("немає агрохімії — кислотність невідома")
    .data_states == (E.DataState.NOT_MEASURED,)
    and A.resolve_evidence_term("немає агрохімії — кислотність невідома")
    .finding_states == (E.FindingState.UNKNOWN,))

chk("64 координати доказу лежать в ОКРЕМИХ осях",
    {f.name for f in dataclasses.fields(A.EvidenceCrosswalk)}
    >= {"data_states", "origin_types", "finding_states", "approval_states",
        "missing_reasons", "effect_classes"},
    "єдиного універсального status немає (Блок 4 §I1)")

# Кросвок Блоку 4 §D справді містить ці слова — прочитано з документа.
_D = ТЕКСТ4[ТЕКСТ4.find("# D. LEGACY EVIDENCE CROSSWALK"):]
_не_в_док = [t for t in ("замало даних", "сигналу немає", "кандидат",
                         "доведено", "з даних", "не розраховується")
             if t not in _D]
chk("65 legacy-слова справді названі Блоком 4 §D",
    not _не_в_док, "немає в документі: %s" % (_не_в_док or 0))


# ══ МЕЖА B6.4 · ЖОДНОГО ПЕРЕКЛЮЧЕННЯ СПОЖИВАЧІВ ══════════════════════

ЗАБОРОНЕНО_ТОРКАТИ = (
    "app/core/механізми.py", "app/core/причини.py",
    "app/core/площини_поля.py", "app/core/фактор_господарства.py",
    "app/core/звіт_дані.py", "app/core/інсайти.py",
)
_імпортують = []
_оглянуто = []
# Споживач адаптера може бути лише в коді програми; приватні дані (`робота/`),
# архіви й `runtime/` не обходимо — там десятки тисяч файлів і сторожа не вкладалась у 10 хвилин.
_ТЕКИ_КОДУ = ("app", "tests", "setup")
for шлях in [ш for т in _ТЕКИ_КОДУ for ш in (КОРІНЬ / т).rglob("*.py")] + sorted(КОРІНЬ.glob("*.py")):
    відн = шлях.relative_to(КОРІНЬ).as_posix()
    if відн.startswith("перевірки/") or "legacy_canonical_adapter" in відн:
        continue
    try:
        txt = io.open(шлях, encoding="utf-8").read()
    except (OSError, UnicodeDecodeError):
        continue
    _оглянуто.append(відн)
    if "legacy_canonical_adapter" in txt:
        _імпортують.append(відн)

# ЗАГАРТОВАНО B6.V-R1. Обхід дерева — теж розбір: якщо `rglob` не знайшов
# нічого, `_імпортують` лишається порожнім і «жоден споживач не імпортує»
# ставало істиною ні про що. Канарка — позитивна: обхід мусить ПОБАЧИТИ
# ті самі модулі, яких цей крок не має права торкатись.
_БАЧИТИ_ОБОВ = ЗАБОРОНЕНО_ТОРКАТИ + (
    "app/core/canonical_money_ledger.py", "app/core/canonical_claims.py")
_не_побачені = [ш for ш in _БАЧИТИ_ОБОВ if ш not in _оглянуто]
chk("65a CANARY обхід дерева справді відбувся",
    not _не_побачені and len(_оглянуто) >= len(_БАЧИТИ_ОБОВ),
    "оглянуто %d файлів · не побачені: %s"
    % (len(_оглянуто), _не_побачені or "жодного"))

# ЗМІНЕНО B6.5A v2. До цього крок B6.4 стверджував «жоден споживач не
# імпортує»: тоді це була правда й межа кроку. GO B6.5A v2 §11 прямо велить
# вертикальному зрізу брати тожсамість із АДАПТЕРА, а не вгадувати її, тому
# один споживач тепер авторизований Власником. Ворота зубів не втратили:
# будь-який ІНШИЙ імпортер валить їх так само, як раніше валив цей.
АВТОРИЗОВАНІ_СПОЖИВАЧІ = frozenset({
    "app/core/report_vertical_slice.py",   # B6.5A v2 §11
})
_неавторизовані = sorted(set(_імпортують) - АВТОРИЗОВАНІ_СПОЖИВАЧІ)
chk("66 адаптер імпортують ЛИШЕ авторизовані споживачі",
    not _не_побачені and not _неавторизовані,
    "оглянуто %d · авторизованих %d · неавторизованих: %s"
    % (len(_оглянуто), len(set(_імпортують) & АВТОРИЗОВАНІ_СПОЖИВАЧІ),
       _неавторизовані or 0))

# Порожній файл теж дав би «не читає адаптера» ні про що, тому кожен
# заборонений модуль мусить бути непорожнім і мати власний анкер `def`.
_порожні = [ш for ш in ЗАБОРОНЕНО_ТОРКАТИ
            if not (КОРІНЬ / ш).is_file()
            or "def " not in io.open(КОРІНЬ / ш, encoding="utf-8").read()]
chk("67 заборонені модулі на місці й не читають адаптера",
    not _порожні
    and not any("legacy_canonical_adapter"
                in io.open(КОРІНЬ / ш, encoding="utf-8").read()
                for ш in ЗАБОРОНЕНО_ТОРКАТИ),
    "порожні або відсутні: %s · переключення авторизує B6.5"
    % (_порожні or "жодного"))


# ══ ЧЕРВОНИЙ РОЗДІЛ ══════════════════════════════════════════════════

червоний("невідомий legacy-ключ тихо мапиться",
         lambda: A.resolve(A.LegacySystem.PRODUCT_MECHANISMS, "Я9 / вигадане"),
         A.UnknownLegacyId)

червоний("невідома legacy-система",
         lambda: A.resolve("ЕКРАН_99", "щось"), E.InvalidEvidenceState)

червоний("невідомий legacy-термін доказу",
         lambda: A.resolve_evidence_term("майбуть"), A.UnknownLegacyId)

# НЕОДНОЗНАЧНА МАПА НЕ ОБИРАЄ ПЕРШОГО
червоний("неоднозначна мапа без контексту",
         lambda: A.resolve_canonical_target(
             A.LegacySystem.PRODUCT_MECHANISMS, "Г1 / pH"),
         A.AmbiguousLegacyMapping)

червоний("неоднозначна мапа з контекстом на ДВІ цілі",
         lambda: A.resolve_canonical_target(
             A.LegacySystem.PRODUCT_MECHANISMS, "Г1 / pH",
             context=("indicator.ph_kcl", "indicator.ph_h2o")),
         A.AmbiguousLegacyMapping)

червоний("контекст, що не перетинається з цілями",
         lambda: A.resolve_canonical_target(
             A.LegacySystem.PRODUCT_MECHANISMS, "Г1 / pH",
             context=("indicator.yield",)),
         A.AmbiguousLegacyMapping)

# ВИЛУЧЕНЕ НЕ СТАЄ КАНОНІЧНОЮ СУТНІСТЮ
червоний("вилучена площина стає канонічною сутністю",
         lambda: A.resolve_canonical_target(
             A.LegacySystem.PLANES, "ґрунтове_середовище"),
         A.RetiredLegacyIdentity)

червоний("вилучений важіль t6 стає канонічною сутністю",
         lambda: A.resolve_canonical_target(
             A.LegacySystem.SCREEN_04_LEVERS, "t6"),
         A.RetiredLegacyIdentity)


def _запис(**kw):
    базово = dict(
        legacy_system=A.LegacySystem.PRODUCT_MECHANISMS,
        legacy_row_id="X01", legacy_id="тест",
        migration_action=A.MigrationAction.SPLIT,
        canonical_targets=("indicator.ph_kcl",),
        ambiguity_state=A.AmbiguityState.RESOLVED_SINGLE,
        money_permission=A.MoneyPermission.NONE,
        requires_context=False,
        source_contract="тест", source_section="§0", source_operation="тест")
    базово.update(kw)
    return A.LegacyResolution(**базово)


# T1 / T2 ЯК CAUSE
for _підпис, _ціль in (("T1", "signal.crop_field_mismatch"),
                       ("T2", "signal.crop_massif_underperformance")):
    червоний("%s змаплений у Cause" % _підпис,
             (lambda ц=_ціль: _запис(
                 migration_action=A.MigrationAction.SIGNAL_ONLY,
                 canonical_targets=(ц, "cause.rotation_biological_pressure"),
                 ambiguity_state=A.AmbiguityState.CONTEXT_REQUIRED,
                 requires_context=True,
                 money_permission=A.MoneyPermission.CAUSE_TARGET_PRESENT)),
             A.AdapterError)

# G2 → азотна Cause НАПРЯМУ
червоний("G2 змаплений у cause.nitrogen_limitation",
         lambda: _запис(
             legacy_row_id="M14",
             canonical_targets=("indicator.nitrogen_rate",
                                "cause.nitrogen_limitation"),
             ambiguity_state=A.AmbiguityState.CONTEXT_REQUIRED,
             requires_context=True,
             money_permission=A.MoneyPermission.CAUSE_TARGET_PRESENT,
             forbidden_targets=("cause.nitrogen_limitation",)),
         A.AdapterError)

# ACTION_ONLY / PRESENTATION_ONLY З CAUSE
for _дія in (A.MigrationAction.ACTION_ONLY,
             A.MigrationAction.PRESENTATION_ONLY,
             A.MigrationAction.RETIRE, A.MigrationAction.BLOCKED):
    червоний("%s із придатною до грошей ціллю" % _дія,
             (lambda д=_дія: _запис(
                 migration_action=д,
                 canonical_targets=("cause.soil_acidity_constraint",),
                 money_permission=A.MoneyPermission.CAUSE_TARGET_PRESENT)),
             A.AdapterError)

# НЕІСНУЮЧА ЦІЛЬ
червоний("мапа на неіснуючий канонічний ID",
         lambda: _запис(canonical_targets=("indicator.вигадана",)),
         R.UnknownCanonicalId)

# ТИХЕ ЗГОРТАННЯ КІЛЬКОХ ЦІЛЕЙ В ОДНУ ВІДПОВІДЬ
червоний("дві цілі оголошені як RESOLVED_SINGLE",
         lambda: _запис(
             canonical_targets=("indicator.ph_kcl", "indicator.ph_h2o"),
             ambiguity_state=A.AmbiguityState.RESOLVED_SINGLE),
         A.AdapterError)

червоний("дві цілі без requires_context",
         lambda: _запис(
             canonical_targets=("indicator.ph_kcl", "indicator.ph_h2o"),
             ambiguity_state=A.AmbiguityState.CONTEXT_REQUIRED,
             requires_context=False),
         A.AdapterError)

червоний("вилучений рядок із канонічними цілями",
         lambda: _запис(retired=True), A.AdapterError)

червоний("повторена канонічна ціль у рядку",
         lambda: _запис(
             canonical_targets=("indicator.ph_kcl", "indicator.ph_kcl"),
             ambiguity_state=A.AmbiguityState.CONTEXT_REQUIRED,
             requires_context=True),
         A.AdapterError)

червоний("ціль одночасно дозволена й заборонена",
         lambda: _запис(forbidden_targets=("indicator.ph_kcl",)),
         A.AdapterError)

червоний("наслідок для грошей оголошений невірно",
         lambda: _запис(
             canonical_targets=("cause.soil_acidity_constraint",),
             money_permission=A.MoneyPermission.NONE),
         A.AdapterError)

червоний("операція поза словником",
         lambda: _запис(migration_action="ПЕРЕНЕСТИ"),
         E.InvalidEvidenceState)


# ВІДСУТНІЙ СТАН ЯК НУЛЬ — у кросвоку це неможливо виразити
червоний("координата доказу поза словником Блоку 4",
         lambda: A.EvidenceCrosswalk(
             legacy_term="тест", migration_action=A.MigrationAction.RENAME,
             data_states=("НУЛЬ",)),
         E.InvalidEvidenceState)

червоний("кілька значень в одній осі без requires_context",
         lambda: A.EvidenceCrosswalk(
             legacy_term="тест", migration_action=A.MigrationAction.SPLIT,
             data_states=(E.DataState.NOT_MEASURED, E.DataState.BLOCKED)),
         A.AdapterError)

червоний("вилучений термін із координатами",
         lambda: A.EvidenceCrosswalk(
             legacy_term="тест", migration_action=A.MigrationAction.RETIRE,
             retired_as_canonical=True,
             data_states=(E.DataState.NOT_MEASURED,)),
         A.AdapterError)

червоний("термін без жодної координати і не вилучений",
         lambda: A.EvidenceCrosswalk(
             legacy_term="тест", migration_action=A.MigrationAction.KEEP),
         A.AdapterError)


def _мутація():
    _pH.canonical_targets = ("indicator.yield",)  # noqa


червоний("мутація запису розвʼязання", _мутація,
         dataclasses.FrozenInstanceError)


def _вставка():
    A._РОЗВʼЯЗАННЯ[("PLANES", "нова")] = None  # noqa


червоний("вставка в незмінний покажчик розвʼязань", _вставка, TypeError)

chk("RED червоні контролі не зачепили адаптера",
    A.resolution_counts()["усього"] == 132
    and A.validate_adapter() == ()
    and len(R.canonical_ids()) == 238,
    "132 розвʼязання · адаптер чистий · реєстр 238")


# ══ МУТАЦІЙНІ КОНТРОЛІ · B6.V-R1 §6 ══════════════════════════════════
#
# Зіпсована КОПІЯ входу (в памʼяті) мусить валити ворота. Залочена матриця
# на диску не торкана. Зелений мутант — FAIL контролю.

def мутація(назва, умова_на_мутанті, що_зіпсовано):
    chk("MUT %s" % назва, not умова_на_мутанті, що_зіпсовано)


# ── розбір документа нічого не знайшов
мутація("порожня матриця не дає рядків",
        len(рядки_секції("### 7.1.", "### 7.2.", "")) > 0,
        "ТЕКСТ5 → порожній рядок")
мутація("матриця без заголовка §7.1 не дає рядків",
        len(рядки_секції("### 7.1.", "### 7.2.",
                         ТЕКСТ5.replace("### 7.1.", "### X.X."))) > 0,
        "прибрано заголовок секції")

# Та сама логіка воріт 19, прогнана на копії з ВИРІЗАНОЮ ціллю одного
# рядка: порівняння множин мусить це побачити.
def _розбіжності_цілей(txt5):
    біди = []
    разом = 0
    for від, до, сис, _ in СЕКЦІЇ:
        рядки = рядки_секції(від, до, txt5)
        разом += len(рядки)
        for rid, legacy, цілі, _ in рядки:
            r = A.find(сис, legacy)
            if r is None or set(r.canonical_targets) != set(цілі):
                біди.append("%s/%s" % (сис, rid))
    return разом, біди


_разом_справжнє, _біди_справжнє = _розбіжності_цілей(ТЕКСТ5)
chk("MUT справжня матриця розбирається чисто",
    _разом_справжнє == 127 and not _біди_справжнє,
    "127 рядків, 0 розбіжностей")

_мутант_цілі = ТЕКСТ5.replace("`signal.crop_field_mismatch`", "`signal.crop_affinity`", 1)
_разом_м, _біди_м = _розбіжності_цілей(_мутант_цілі)
мутація("підмінена ціль у рядку матриці ловиться",
        _разом_м == 127 and not _біди_м,
        "M06 · signal.crop_field_mismatch → signal.crop_affinity")

мутація("ворота 19 на порожній матриці",
        _розбіжності_цілей("")[0] == 127 and not _розбіжності_цілей("")[1],
        "до ремонту тут було ЗЕЛЕНО: цикл не крутився, розбіжностей 0")

# ── розбір джерела адаптера
мутація("порожнє джерело адаптера не розібране",
        _розбір_адаптера_ок(""), "джерело → порожній рядок")
мутація("ворота 26 на порожньому джерелі",
        _ворота26(""), "до ремонту тут було ЗЕЛЕНО")
мутація("джерело без анкера _МАТРИЦЯ не розібране",
        _розбір_адаптера_ок(_дж_адаптера.replace("_МАТРИЦЯ", "_XXX")),
        "прибрано анкер `_МАТРИЦЯ`")
мутація("зашита лічба механізмів ловиться",
        _ворота26(_дж_адаптера + "\n\nassert len(_МАТРИЦЯ) == 19\n"),
        "додано `== 19` у тіло")

# ── обхід дерева
мутація("обхід, що не побачив заборонених модулів, валить ворота",
        not [ш for ш in _БАЧИТИ_ОБОВ if ш not in []],
        "перелік оглянутих → порожній")
мутація("НЕавторизований споживач адаптера ловиться",
        not sorted({"app/core/звіт_дані.py"} - АВТОРИЗОВАНІ_СПОЖИВАЧІ),
        "звіт_дані.py як імпортер: ворота 66 зубів не втратили")

chk("MUT справжні ворота лишаються зеленими",
    _ворота26(_дж_адаптера) and _розбір_адаптера_ок(_дж_адаптера)
    and not _не_побачені,
    "мутації не зламали чинної перевірки")


# ── ВИСНОВОК ─────────────────────────────────────────────────────────

print("СТОРОЖА ПЕРЕКЛАДАЧА LEGACY → КАНОНІЧНЕ · B6.4")
print("=" * 78)
for назва, добре, деталі in зроблено:
    print("  %s  %-56s %s" % ("ok " if добре else "FAIL", назва, деталі))
print("=" * 78)
_л = A.resolution_counts()
print("  " + " · ".join("%s %d" % (k, _л[k]) for k in sorted(_л) if k != "усього"))
_дії = {}
for r in A.all_resolutions():
    _дії[r.migration_action] = _дії.get(r.migration_action, 0) + 1
print("  операції: " + " · ".join("%s %d" % (k, _дії[k]) for k in sorted(_дії)))
print("  контекст обовʼязковий у %d рядках · вилучено %d"
      % (sum(1 for r in A.all_resolutions() if r.requires_context),
         sum(1 for r in A.all_resolutions() if r.retired)))
print("  воріт усього %d · зелених %d · червоних %d"
      % (len(зроблено),
         sum(1 for н, _, _ in зроблено if not н.startswith("RED")),
         sum(1 for н, _, _ in зроблено if н.startswith("RED"))))

if біди:
    print()
    print("ЧЕРВОНО · %d" % len(біди))
    for б in біди:
        print("  · %s" % б)
    sys.exit(1)

print()
print("ЗЕЛЕНО · 127 рядків матриці збігаються з документом до ключа й цілі · "
      "перший таргет не віддається")
sys.exit(0)
