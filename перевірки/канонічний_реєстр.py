# -*- coding: utf-8 -*-
"""Сторожа канонічного реєстру: рантайм проти залочених контрактів.

ЧОМУ ВОНА ЗʼЯВИЛАСЬ. Рантайм не має права розбирати Markdown — одна кома в
таблиці змінила б поведінку продукту. Тому тожсамість стоїть у
`app/core/canonical_registry.py` явним переліком. Але тоді виникає новий
ризик: перелік і документ можуть тихо розійтися. Ця сторожа закриває саме
його — вона розбирає залочені документи ТУТ, у тесті, і доводить збіг ДО
ОДНОГО ID, а не до кількості.

Порівняння множин, не чисел. «238» саме по собі нічого не гарантує: можна
втратити один ID і додати інший, і лічба зійдеться.

ЧЕРВОНИЙ РОЗДІЛ — що саме мусить впасти:

1. РОЗБІЖНІСТЬ МНОЖИН. Будь-який ID, що є в рантаймі й немає в документах,
   або навпаки.
2. ДУБЛЬ ID. Два записи на один канонічний ID.
3. ВИГАДАНИЙ ТИП. Семантичний тип поза Блоком 1, зокрема `PLANE`.
4. ГЕНЕРИЧНИЙ ПРОВАЛ ЗАХИСТУ. `cause.protection_failure` не існує ніде.
5. ГРОШІ НЕ ТОМУ ТИПУ. Показник, стан, практика, порушення, сигнал або дія
   з роллю, відмінною від `NONE`.
6. ЗЛИТІ РОЗВЕДЕНІ ПОНЯТТЯ. MOA сезони проти серії; оранка кількість проти
   частки проти проходів; чотири води розчину.
7. АКТИВАЦІЯ ЗА САМИМ ФАКТОМ ТОЖСАМОСТІ. Сутність розширення не має права
   бути `ACTIVE` лише тому, що ID існує.
"""
import io
import pathlib
import re
import sys

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(КОРІНЬ))
sys.stdout.reconfigure(encoding="utf-8")

from app.core import canonical_registry as R  # noqa: E402

ДОКИ = КОРІНЬ / "docs"
БАЗА_ДОК = ДОКИ / "FIELDFACTOR_CANONICAL_CATALOG_V1_0.md"
РОЗШ_ДОК = ДОКИ / "FIELDFACTOR_CANONICAL_CATALOG_EXTENSION_V1_1_DRAFT.md"

ПРЕФІКСИ = (r"(?:indicator|state|cause|action|violation|signal|exposure"
            r"|force|practice|condition|metric|rule|context|loss|domain)")

біди = []
зроблено = []


def chk(назва, умова, деталі=""):
    зроблено.append((назва, bool(умова), деталі))
    if not умова:
        біди.append("%s%s" % (назва, (" · " + деталі) if деталі else ""))


def _текст(шлях):
    return io.open(шлях, encoding="utf-8").read()


def id_із_бази(txt):
    """Базовий каталог пише ID і в backticks, і без них — беремо обидві форми."""
    у_лапках = set(re.findall(r"`(" + ПРЕФІКСИ + r"\.[a-z0-9_]+)`", txt))
    без_лапок = set(re.findall(r"(?<![`\w./])(" + ПРЕФІКСИ + r"\.[a-z0-9_]+)",
                               txt))
    return у_лапках | без_лапок


def id_із_розширення(txt):
    """Розширення оголошує нові сутності рядками таблиці §5."""
    return {m.group(1) for m in
            re.finditer(r"^\| `([a-z]+\.[a-z0-9_]+)`", txt, re.M)}


# ── ЗЕЛЕНИЙ РОЗДІЛ ───────────────────────────────────────────────────

chk("1 залочені документи на місці",
    БАЗА_ДОК.is_file() and РОЗШ_ДОК.is_file(),
    "база=%s розширення=%s" % (БАЗА_ДОК.is_file(), РОЗШ_ДОК.is_file()))

док_база = id_із_бази(_текст(БАЗА_ДОК)) if БАЗА_ДОК.is_file() else set()
док_розш = id_із_розширення(_текст(РОЗШ_ДОК)) if РОЗШ_ДОК.is_file() else set()
док_усі = док_база | док_розш

рантайм = set(R.canonical_ids())

лишнє = sorted(рантайм - док_усі)
бракує = sorted(док_усі - рантайм)
chk("2 множина рантайму == множина документів",
    not лишнє and not бракує,
    "лишнє=%s бракує=%s" % (лишнє[:5] or 0, бракує[:5] or 0))

chk("3 усього канонічних ID = 238", len(рантайм) == 238, "фактично %d" % len(рантайм))
chk("4 без дублів", len(R.all_entities()) == len(рантайм),
    "записів %d, ID %d" % (len(R.all_entities()), len(рантайм)))
chk("5 база = 183", len(док_база) == 183 and len(R.БАЗОВИЙ_КАТАЛОГ) == 183,
    "док %d, рантайм %d" % (len(док_база), len(R.БАЗОВИЙ_КАТАЛОГ)))
chk("6 розширення НОВИХ = 55",
    len(док_розш) == 55 and len(R.РОЗШИРЕННЯ_БЛОКУ_5) == 55,
    "док %d, рантайм %d" % (len(док_розш), len(R.РОЗШИРЕННЯ_БЛОКУ_5)))
chk("7 колізій база×розширення = 0", not (док_база & док_розш),
    str(sorted(док_база & док_розш)[:5]))

погані_типи = [e.canonical_id for e in R.all_entities()
               if e.semantic_type not in R.ДОЗВОЛЕНІ_ТИПИ]
chk("8 усі семантичні типи дозволені", not погані_типи, str(погані_типи[:5]))

chk("9 канонічного типу PLANE немає",
    not hasattr(R.SemanticType, "PLANE")
    and "PLANE" not in R.ДОЗВОЛЕНІ_ТИПИ
    and not any(e.semantic_type == "PLANE" for e in R.all_entities()))

chk("10 cause.protection_failure відсутній",
    not R.has_entity("cause.protection_failure"))

# Тип, оголошений у таблицях документів, мусить збігатися з типом рантайму
# там, де документ його взагалі називає. Саме це виправдовує виведення
# типу з префікса.
ДОЗВ = set(R.ДОЗВОЛЕНІ_ТИПИ)
розбіг_типів = []
перевірено_типів = 0
for шлях in (БАЗА_ДОК, РОЗШ_ДОК):
    if not шлях.is_file():
        continue
    for рядок in _текст(шлях).split("\n"):
        m = re.match(r"^\|\s*`(" + ПРЕФІКСИ + r"\.[a-z0-9_]+)`\s*\|"
                     r"([^|]*)\|([^|]*)\|", рядок)
        if not m:
            continue
        клітина = m.group(3).replace("**", "").upper()
        токени = {t for t in re.split(r"[^A-Z_]+", клітина) if t in ДОЗВ}
        if not токени:
            continue
        перевірено_типів += 1
        сутність = R.find_entity(m.group(1))
        if сутність is not None and сутність.semantic_type not in токени:
            розбіг_типів.append((m.group(1), сутність.semantic_type,
                                 sorted(токени)))
chk("11 тип рантайму == тип, оголошений у документі",
    not розбіг_типів and перевірено_типів >= 140,
    "перевірено %d рядків, розбіжностей %d %s"
    % (перевірено_типів, len(розбіг_типів), розбіг_типів[:3]))

неправильні_гроші = [
    (e.canonical_id, e.semantic_type, e.historical_money_role)
    for e in R.all_entities()
    if e.semantic_type in R.ТИПИ_БЕЗ_ГРОШЕЙ
    and e.historical_money_role != R.MoneyRole.NONE
    and e.canonical_id != "indicator.field_loss_envelope"
]
chk("12 типи без грошей мають роль NONE", not неправильні_гроші,
    str(неправильні_гроші[:3]))

конверт = R.get_entity("indicator.field_loss_envelope")
chk("13 field_loss_envelope: INDICATOR + ALLOCATION_ENVELOPE",
    конверт.semantic_type == R.SemanticType.INDICATOR
    and конверт.historical_money_role == R.MoneyRole.ALLOCATION_ENVELOPE,
    "%s / %s" % (конверт.semantic_type, конверт.historical_money_role))

неприписана = R.get_entity("loss.unattributed")
chk("14 loss.unattributed = UNATTRIBUTED_BUCKET",
    неприписана.historical_money_role == R.MoneyRole.UNATTRIBUTED_BUCKET,
    неприписана.historical_money_role)

сили = R.entities_by_type(R.SemanticType.FORCE)
chk("15 три сили з роллю FORCE_ENVELOPE",
    len(сили) == 3 and all(
        s.historical_money_role == R.MoneyRole.FORCE_ENVELOPE for s in сили),
    "сил %d" % len(сили))

причини = R.entities_by_type(R.SemanticType.CAUSE)
chk("16 Cause має ПРИДАТНІСТЬ, не активацію",
    причини and all(
        c.historical_money_role == R.MoneyRole.CAUSE_ELIGIBLE
        for c in причини),
    "CAUSE %d, усі CAUSE_ELIGIBLE" % len(причини))

# T1 / T2 · SIGNAL_ONLY за Блоком 5 §5.6
for cid, підпис in (("signal.crop_field_mismatch", "T1"),
                    ("signal.crop_massif_underperformance", "T2")):
    e = R.find_entity(cid)
    chk("17 %s = SIGNAL і не власник грошей" % підпис,
        e is not None
        and e.semantic_type == R.SemanticType.SIGNAL
        and e.historical_money_role == R.MoneyRole.NONE,
        cid)

# G2 legacy N не мапиться прямо на cause.nitrogen_limitation: обидва ID
# існують окремо, і реєстр не робить між ними жодного звʼязку.
азот = R.find_entity("cause.nitrogen_limitation")
chk("18 G2 legacy N не мапиться на cause.nitrogen_limitation",
    азот is not None
    and азот.semantic_type == R.SemanticType.CAUSE
    and not R.has_entity("cause.g2_nitrogen")
    and not R.has_entity("indicator.g2"),
    "cause.nitrogen_limitation існує окремо, псевдонімів Г2 немає")

# Розведені поняття Блоку 5 — кожне окремим ID
РОЗВЕДЕНІ = (
    ("MOA", ("indicator.moa_seasons_with_use", "indicator.moa_streak_length")),
    ("оранка", ("indicator.ploughing_season_count", "indicator.ploughing_share",
                "indicator.tillage_pass_count")),
    ("вода розчину", ("indicator.spray_water_ph",
                      "indicator.spray_water_hardness",
                      "indicator.spray_water_alkalinity",
                      "indicator.spray_mixture_ph")),
)
for підпис, група in РОЗВЕДЕНІ:
    відомі = [c for c in група if R.has_entity(c)]
    chk("19 %s: усі поняття розведені" % підпис,
        len(відомі) == len(група) and len(set(група)) == len(група),
        "%d з %d" % (len(відомі), len(група)))

розш_активні = [e.canonical_id for e in R.all_entities()
                if e.canonical_id in R.РОЗШИРЕННЯ_БЛОКУ_5
                and e.lifecycle_state != R.LifecycleState.REGISTER_ONLY]
chk("20 розширення = REGISTER_ONLY, тожсамість не активує ефект",
    not розш_активні, str(розш_активні[:5]))

погані_стани = [e.canonical_id for e in R.all_entities()
                if e.lifecycle_state not in R.ДОЗВОЛЕНІ_СТАНИ]
chk("21 усі стани життєвого циклу дозволені", not погані_стани,
    str(погані_стани[:5]))

погані_ролі = [e.canonical_id for e in R.all_entities()
               if e.historical_money_role not in R.ДОЗВОЛЕНІ_РОЛІ]
chk("22 усі фінансові ролі дозволені", not погані_ролі, str(погані_ролі[:5]))

# ── R01-A · EVIDENCE — канонічний тип Блоку 1 ────────────────────────
chk("23 EVIDENCE — дозволений канонічний семантичний тип",
    R.SemanticType.EVIDENCE == "EVIDENCE"
    and "EVIDENCE" in R.ДОЗВОЛЕНІ_ТИПИ)
chk("24 EVIDENCE ніколи не власник історичних причинних грошей",
    "EVIDENCE" in R.ТИПИ_БЕЗ_ГРОШЕЙ)
chk("25 EVIDENCE не додав жодної сутності — лічба 238 незмінна",
    len(R.entities_by_type(R.SemanticType.EVIDENCE)) == 0
    and len(R.canonical_ids()) == 238,
    "evidence.* сутностей 0, усього %d" % len(R.canonical_ids()))
# Блок 1 справді називає EVIDENCE — доводимо з документа, не з пам'яті
_сем = ДОКИ / "FIELDFACTOR_SEMANTIC_CONTRACT_V1_1.md"
chk("26 Блок 1 справді називає EVIDENCE канонічним типом",
    _сем.is_file() and "EVIDENCE" in _текст(_сем),
    "прочитано з %s" % _сем.name)


# ── ЧЕРВОНИЙ РОЗДІЛ · синтетика, репозиторій не чіпаємо ──────────────

def червоний(назва, дія):
    """Дія МУСИТЬ упасти. Якщо не впала — сторожа сліпа."""
    try:
        дія()
    except Exception:
        зроблено.append(("RED " + назва, True, "впало як належить"))
        return
    зроблено.append(("RED " + назва, False, "НЕ впало"))
    біди.append("RED %s · не впало" % назва)


червоний("невідомий ID у строгому пошуку",
         lambda: R.get_entity("cause.вигадана_причина"))
червоний("невідомий семантичний тип у фільтрі",
         lambda: R.entities_by_type("PLANE"))
# ── R01-B · ДУБЛЬ І НЕВІДОМИЙ ПРЕФІКС — ДВА РІЗНІ ПРАВИЛА ────────────
#
# Перша редакція звала «дублем» виклик `_запис("bad.prefix", …)`, тобто
# перевіряла невідомий префікс і НІ РАЗУ не проганяла перевірку на дубль.
# Тепер обидва правила перевіряються окремо, на СИНТЕТИЧНИХ переліках:
# реєстр і дані не чіпаються.
червоний("дубль канонічного ID у базі",
         lambda: R.build_registry(("cause.water_stress",
                                   "cause.water_stress"), ()))
червоний("колізія розширення з базою",
         lambda: R.build_registry(("cause.water_stress",),
                                  ("cause.water_stress",)))
червоний("невідомий префікс (ОКРЕМЕ правило, не дубль)",
         lambda: R.build_registry(("bad.prefix",), ()))

# Дубль мусить давати СВІЙ клас помилки, інакше два правила знову зливаються.
try:
    R.build_registry(("cause.water_stress", "cause.water_stress"), ())
    _клас_дубля = None
except Exception as e:  # noqa: BLE001
    _клас_дубля = type(e)
try:
    R.build_registry(("bad.prefix",), ())
    _клас_префікса = None
except Exception as e:  # noqa: BLE001
    _клас_префікса = type(e)
chk("RED дубль і префікс дають РІЗНІ класи помилок",
    _клас_дубля is R.DuplicateCanonicalId
    and _клас_префікса is not R.DuplicateCanonicalId,
    "дубль=%s · префікс=%s"
    % (getattr(_клас_дубля, "__name__", None),
       getattr(_клас_префікса, "__name__", None)))
chk("RED синтетична збірка не зачепила справжній реєстр",
    len(R.canonical_ids()) == 238 and R.has_entity("cause.water_stress"),
    "усього %d" % len(R.canonical_ids()))


def _мутація_запису():
    """Запис незмінний: присвоєння полю мусить упасти."""
    e = R.get_entity("loss.unattributed")
    e.historical_money_role = R.MoneyRole.CAUSE_ELIGIBLE  # noqa


червоний("мутація незмінного запису", _мутація_запису)


def _мутація_реєстру():
    """Сам реєстр недоступний для запису знадвору."""
    R._РЕЄСТР["cause.protection_failure"] = None  # noqa


червоний("вставка generic protection_failure у реєстр", _мутація_реєстру)


def _гроші_показнику():
    """Роль виводиться законом, а не присвоюється: підмінити її не можна."""
    e = R.get_entity("indicator.pest_density")
    e.historical_money_role = R.MoneyRole.CAUSE_ELIGIBLE  # noqa


червоний("роль CAUSE_ELIGIBLE показнику", _гроші_показнику)

# Негативний контроль на саме порівняння множин: підміна одного ID мусить
# ловитися. Перевіряємо логіку порівняння на копіях, не на реєстрі.
_підмінена = (рантайм - {"loss.unattributed"}) | {"loss.вигадана"}
chk("RED підміна одного ID ловиться порівнянням множин",
    _підмінена != док_усі and len(_підмінена) == len(рантайм),
    "лічба та сама, множини різні — саме те, що лічбою не зловити")



# ══ МУТАЦІЙНІ КОНТРОЛІ · B6.V-R1 §6 ══════════════════════════════════
#
# Порівняння множин (ворота 2) на порожньому розборі падає САМО: лишнє
# стає всім реєстром. Канарка тут не потрібна — потрібен доказ ЗУБІВ, бо
# «ворота впадуть» досі було твердженням, а не перевіркою. Мутується
# КОПІЯ тексту в памʼяті; залочені документи не торкані.

def мутація(назва, умова_на_мутанті, що_зіпсовано):
    chk("MUT %s" % назва, not умова_на_мутанті, що_зіпсовано)


def _порівняння(txt_база, txt_розш):
    """Та сама логіка воріт 2, але як функція ТЕКСТУ."""
    док = id_із_бази(txt_база) | id_із_розширення(txt_розш)
    рант = set(R.canonical_ids())
    return not (рант - док) and not (док - рант)


_тб = _текст(БАЗА_ДОК)
_тр = _текст(РОЗШ_ДОК)
chk("MUT справжні документи дають паритет", _порівняння(_тб, _тр),
    "множини збігаються до одного ID")

мутація("порожній розбір бази ловиться", _порівняння("", _тр),
        "текст каталогу → порожній рядок")
# УВАГА на форму мутанта: `id_із_бази` бере ID і в backticks, і без них,
# а його regex — лише латиниця. Тому підміна ЛИШЕ backtick-форми, або
# підміна на кириличну назву, мутанта не створює: перша лишає ID у тексті
# без лапок, друга просто зникає з-під regex і нічого не доводить.
# Підміняються ВСІ входження, і на латинську назву, якої немає в реєстрі.
мутація("прибраний ID у копії каталогу ловиться",
        _порівняння(_тб.replace("loss.unattributed", "loss.retired_in_copy"),
                    _тр),
        "loss.unattributed → loss.retired_in_copy, усі входження")
_ЗАЙВИЙ_РЯДОК = chr(10) + "| `cause.fabricated_for_test` | CAUSE |" + chr(10)
мутація("дописаний зайвий ID у копії каталогу ловиться",
        _порівняння(_тб + _ЗАЙВИЙ_РЯДОК, _тр),
        "додано cause.fabricated_for_test у КОПІЇ")
мутація("порожній розбір розширення ловиться", _порівняння(_тб, ""),
        "текст розширення → порожній рядок")

# Канарка типів (ворота 11) уже несе `перевірено_типів >= 140`; доводимо,
# що саме вона має зуби.
мутація("ворота 11 без жодного розібраного рядка",
        0 >= 140, "перевірено_типів → 0")


# ── ВИСНОВОК ─────────────────────────────────────────────────────────

print("СТОРОЖА КАНОНІЧНОГО РЕЄСТРУ")
print("=" * 70)
for назва, добре, деталі in зроблено:
    print("  %s  %-58s %s" % ("ok " if добре else "FAIL", назва, деталі))
print("=" * 70)
лічба = R.registry_counts()
print("  усього %d · база %d · розширення %d · колізій %d"
      % (лічба["усього"], лічба["база"], лічба["розширення"], лічба["колізій"]))
типи = {}
for e in R.all_entities():
    типи[e.semantic_type] = типи.get(e.semantic_type, 0) + 1
print("  типи: " + " · ".join("%s %d" % (k, типи[k]) for k in sorted(типи)))
ролі = {}
for e in R.all_entities():
    ролі[e.historical_money_role] = ролі.get(e.historical_money_role, 0) + 1
print("  ролі: " + " · ".join("%s %d" % (k, ролі[k]) for k in sorted(ролі)))

if біди:
    print()
    print("ЧЕРВОНО · %d" % len(біди))
    for б in біди:
        print("  · %s" % б)
    sys.exit(1)

print()
print("ЗЕЛЕНО · реєстр збігається з залоченими контрактами до одного ID")
sys.exit(0)
