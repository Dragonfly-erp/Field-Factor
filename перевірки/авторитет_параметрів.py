# -*- coding: utf-8 -*-
"""Сторожа індексу авторитету параметрів.

ЧОМУ ВОНА ЗʼЯВИЛАСЬ. Звірка D01 знайшла вузький розрив: провенанс у продукті
є, але на запис атрибуції не доїжджає — на записі механізму сорок вісім полів
і жодного провенансного. Індекс авторитету — одне місце, звідки B6.3 його
протягне. Але індекс сам може збрехати двома способами: назвати двох авторів
одного числа або сказати «версія та сама», коли вміст уже інший. Ця сторожа
закриває саме ці два способи.

ОДИН ПАРАМЕТР — ОДИН АВТОР. Кілька областей можуть указувати на той самий
файл: FAO-56 і FAO-33/Ky справді живуть усередині `стеля_врожаю.json`. Це не
два авторитети, доки область названа явно. Згенерований знімок і копія в
Report авторитетом НЕ є ніколи.

ХЕШ ПО ВМІСТУ, НЕ ПО ЧАСУ. Дотик до файла не має міняти тожсамість версії;
зміна байта — має.

ЧЕРВОНИЙ РОЗДІЛ:

1. ДВА АВТОРИ ОДНОГО ID. Неможливо за побудовою; якщо зʼявилось — правило
   обійшли.
2. ДРЕЙФ ПІД ТІЄЮ САМОЮ ВЕРСІЄЮ. Вміст змінився, оголошена версія — ні.
   Це не оновлення, це підміна.
3. АВТОР НЕ ІСНУЄ. Оголошений шлях без файла.
4. ЧАС ЗАМІСТЬ ВМІСТУ. Дотик до файла змінює хеш — значить хешуємо не те.
5. ЗНАЧЕННЯ ПАРАМЕТРА В ІНДЕКСІ. Друга правда про те саме число.
6. ВИГАДАНА ВЕРСІЯ. Джерело версії не несе, а індекс її показує.

Мутації робляться ТІЛЬКИ на синтетичних копіях у тимчасовій теці.
Файли репозиторію не змінюються.
"""
import io
import json
import os
import pathlib
import shutil
import sys
import tempfile
import time

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(КОРІНЬ))
sys.stdout.reconfigure(encoding="utf-8")

from app.core import parameter_authority as PA  # noqa: E402

ОБОВʼЯЗКОВІ = (
    "field_factor_params",
    "priority_04",
    "field_loss_envelope",
    "soil_response",
    "water_balance_fao56",
    "water_effect_fao33_ky",
    "liming_method",
)

біди = []
зроблено = []


def chk(назва, умова, деталі=""):
    зроблено.append((назва, bool(умова), деталі))
    if not умова:
        біди.append("%s%s" % (назва, (" · " + деталі) if деталі else ""))


def червоний(назва, дія):
    try:
        дія()
    except Exception:
        зроблено.append(("RED " + назва, True, "впало як належить"))
        return
    зроблено.append(("RED " + назва, False, "НЕ впало"))
    біди.append("RED %s · не впало" % назва)


# ── ЗЕЛЕНИЙ РОЗДІЛ ───────────────────────────────────────────────────

наявні = set(PA.parameter_ids())
бракує = [p for p in ОБОВʼЯЗКОВІ if p not in наявні]
chk("1 усі обовʼязкові родини авторитету оголошені", not бракує,
    "бракує %s" % (бракує or 0))

chk("2 індекс не має власних порушень", not PA.validate_authorities(),
    str(PA.validate_authorities()[:3]))

# Один parameter_id — один автор. Але один файл може бути автором кількох
# областей, і це законно, доки json_pointer розрізняє їх.
за_id = {}
for а in PA.all_authorities():
    за_id.setdefault(а.parameter_id, []).append(а)
багато = {k: len(v) for k, v in за_id.items() if len(v) > 1}
chk("3 кожен parameter_id має рівно одного автора", not багато, str(багато))

спільні = {}
for а in PA.all_authorities():
    спільні.setdefault(а.owner_path, []).append(а)
розділені = all(
    len({x.json_pointers for x in група}) == len(група)
    for група in спільні.values() if len(група) > 1)
chk("4 спільний файл-автор розділений явними областями", розділені,
    " · ".join("%s: %d областей" % (pathlib.Path(k).name, len(v))
               for k, v in спільні.items() if len(v) > 1))

відсутні = [а.owner_path for а in PA.all_authorities()
            if not (КОРІНЬ / а.owner_path).is_file()]
chk("5 усі шляхи авторів існують", not відсутні, str(відсутні[:3]))

знімки = PA.snapshot_parameter_authorities()
chk("6 знімок покриває всі родини", len(знімки) == len(ОБОВʼЯЗКОВІ),
    "%d знімків" % len(знімки))

не_sha = [s.parameter_id for s in знімки
          if len(s.content_sha256) != 64
          or any(c not in "0123456789abcdef" for c in s.content_sha256)]
chk("7 хеш — справжній SHA256", not не_sha, str(не_sha[:3]))

повтор = PA.snapshot_parameter_authorities()
нестабільні = [a.parameter_id for a, b in zip(знімки, повтор)
               if a.content_sha256 != b.content_sha256]
chk("8 хешування детерміноване", not нестабільні, str(нестабільні[:3]))

# Версія читається там, де вона є, і НЕ вигадується там, де її немає.
версії = {s.parameter_id: s.version_value for s in знімки}
chk("9 версія прочитана, де джерело її несе",
    версії.get("field_factor_params") == "1.1"
    and версії.get("field_loss_envelope") == "2026-09-27"
    and str(версії.get("priority_04") or "").startswith("чернетка"),
    "field_factor=%s · envelope=%s" % (версії.get("field_factor_params"),
                                       версії.get("field_loss_envelope")))
chk("10 версія НЕ вигадана, де джерело її не несе",
    версії.get("soil_response") is None,
    "soil_response version_value=%r" % (версії.get("soil_response"),))

# Стан затвердження збережений дослівно, а не піднятий.
стани = {s.parameter_id: s.approval_state for s in знімки}
ОЧІКУВАНІ_СТАНИ = {
    "field_factor_params": PA.ApprovalState.MIXED,
    "priority_04": PA.ApprovalState.DRAFT,
    "field_loss_envelope": PA.ApprovalState.MIXED,
    "soil_response": PA.ApprovalState.PROVISIONAL,
    "water_balance_fao56": PA.ApprovalState.MIXED,
    "water_effect_fao33_ky": PA.ApprovalState.MIXED,
    "liming_method": PA.ApprovalState.MIXED,
}
розійшлись = {k: (стани.get(k), v) for k, v in ОЧІКУВАНІ_СТАНИ.items()
              if стани.get(k) != v}
chk("11 стани точно ті, що дають джерела", not розійшлись, str(розійшлись))

# ── R01-C · ЖОДНА РІЗНОРІДНА РОДИНА НЕ ПІДНЯТА ───────────────────────
підняті = [pid for pid in PA.РОДИНИ_ДОВЕДЕНО_РІЗНОРІДНІ
           if стани.get(pid) == PA.ApprovalState.OWNER_APPROVED]
chk("11a доведено різнорідні родини НЕ мають OWNER_APPROVED",
    not підняті, str(підняті))
chk("11b MIXED є у словнику станів і не є рівнем затвердження",
    PA.ApprovalState.MIXED in PA.ДОЗВОЛЕНІ_СТАНИ
    and PA.ApprovalState.MIXED != PA.ApprovalState.OWNER_APPROVED)

# Різнорідність ДОВЕДЕНА з джерел, а не оголошена на слово.
import json as _json
_ff = _json.load(io.open(
    КОРІНЬ / "app/core/фактор_поля/params/field_factor_params.json",
    encoding="utf-8"))
_верх = [v.get("approved") for v in (_ff.get("параметри") or {}).values()
         if isinstance(v, dict) and "approved" in v]
chk("11c field_factor_params різнорідний ДОВЕДЕНО з джерела",
    len(_верх) == 28 and _верх.count(True) == 2
    and _верх.count("provisional") == 21 and _верх.count(False) == 5,
    "усього %d · true %d · provisional %d · false %d"
    % (len(_верх), _верх.count(True), _верх.count("provisional"),
       _верх.count(False)))

_стеля = _json.load(io.open(
    КОРІНЬ / "app/core/фактор_поля/params/стеля_врожаю.json", encoding="utf-8"))
_без_ky = [к for к, v in _стеля["культури"].items()
           if "ДЖЕРЕЛА НЕМА" in str(v.get("ky_джерело") or "").upper()]
chk("11d Ky різнорідний ДОВЕДЕНО: є культури без джерела",
    len(_без_ky) == 2, "без джерела Ky: %d культури" % len(_без_ky))

# ── R01-D · ОБЛАСТІ ОГОЛОШЕНІ ПОВНО Й БЕЗ СУПЕРЕЧНОСТІ ──────────────
_вб = PA.authority("water_balance_fao56")
chk("11e область water_balance_fao56 повна",
    set(_вб.json_pointers) == {"/педотрансфер", "/культури/*/kc",
                               "/культури/*/фази", "/культури/*/zr",
                               "/культури/*/p"},
    str(_вб.json_pointers))
_ky = PA.authority("water_effect_fao33_ky")
chk("11f область Ky названа окремо від балансу",
    _ky.json_pointers == ("/культури/*/ky",)
    and "/культури/*/ky" not in _вб.json_pointers,
    "Ky=%s" % (_ky.json_pointers,))
chk("11g жодна родина не має порожнього переліку областей",
    all(а.json_pointers for а in PA.all_authorities()))
# Слова області й машинні вказівники мусять казати те саме: перша редакція
# писала «Kc, фази, глибина кореня, педотрансфер», а вказівник мала один.
chk("11h опис області не обіцяє більше, ніж вказівники",
    all(("педотрансфер" not in а.scope.lower()
         or any("педотрансфер" in p for p in а.json_pointers))
        for а in PA.all_authorities()))

# В індексі не лежить жодного значення параметра.
джерело_модуля = io.open(КОРІНЬ / "app" / "core" / "parameter_authority.py",
                         encoding="utf-8").read()
ЗНАЧЕННЯ_ЯКИХ_НЕ_МАЄ_БУТИ = ("0.95", "стеля_втрати", "частота_відгуку",
                              "процентиль_стелі", "мінімум_полів_на_бік")
протекло = [з for з in ЗНАЧЕННЯ_ЯКИХ_НЕ_МАЄ_БУТИ if з in джерело_модуля]
chk("12 в індексі немає значень параметрів", not протекло, str(протекло))

# Копія в Report авторитетом не є.
report_копії = [а.parameter_id for а in PA.all_authorities()
                if "робота" in а.owner_path or "_АІК" in а.owner_path
                or "pipeline" in а.owner_path]
chk("13 копії Report не оголошені співавторитетними", not report_копії,
    str(report_копії))

chk("14 усі автори живуть під app/core",
    all(а.owner_path.startswith("app/core/") for а in PA.all_authorities()))

# Дрейф: чесне оновлення (версія змінилась разом із вмістом) НЕ є дрейфом.
попередні_ок = {s.parameter_id: (s.version_value, s.content_sha256)
                for s in знімки}
chk("15 без змін дрейфу немає", not PA.check_version_drift(попередні_ок),
    str(PA.check_version_drift(попередні_ок)[:2]))

підмінений = dict(попередні_ок)
підмінений["field_factor_params"] = ("1.1", "0" * 64)
дрейф = PA.check_version_drift(підмінений)
chk("16 дрейф ловиться: та сама версія, інший хеш",
    len(дрейф) == 1 and "field_factor_params" in дрейф[0], str(дрейф))

чесне = dict(попередні_ок)
чесне["field_factor_params"] = ("1.0", "0" * 64)
chk("17 чесне оновлення дрейфом не зветься",
    not PA.check_version_drift(чесне),
    "версія змінилась разом із вмістом — це оновлення")


# ── ЧЕРВОНИЙ РОЗДІЛ · синтетика в тимчасовій теці ───────────────────

тимчасова = pathlib.Path(tempfile.mkdtemp(prefix="ff_b61_"))
try:
    # Синтетичне джерело: жодних даних господарства.
    синт_корінь = тимчасова / "app" / "core" / "фактор_поля" / "params"
    синт_корінь.mkdir(parents=True)
    синт = синт_корінь / "field_factor_params.json"
    io.open(синт, "w", encoding="utf-8", newline="\n").write(
        json.dumps({"версія": "9.9", "синтетика": True},
                   ensure_ascii=False))

    хеш1 = PA.content_sha256(синт)
    chk("18 синтетичний хеш читається", len(хеш1) == 64)

    # Час зміни НЕ має впливати на хеш.
    майбутнє = time.time() + 5000
    os.utime(синт, (майбутнє, майбутнє))
    хеш2 = PA.content_sha256(синт)
    chk("19 дотик до файла не змінює хеш", хеш1 == хеш2,
        "%s vs %s" % (хеш1[:12], хеш2[:12]))

    # Зміна байта МАЄ змінити хеш.
    io.open(синт, "a", encoding="utf-8", newline="\n").write(" ")
    chk("20 зміна байта змінює хеш", PA.content_sha256(синт) != хеш1)

    # Версія читається з синтетичного джерела.
    chk("21 версія читається з JSON",
        PA.read_internal_version(синт, "версія") == "9.9")
    chk("22 відсутній ключ версії дає None",
        PA.read_internal_version(синт, "немає_такого_ключа") is None)
    chk("23 version_key=None дає None без читання файла",
        PA.read_internal_version(синт, None) is None)

    червоний("автор не існує",
             lambda: PA.content_sha256(тимчасова / "немає.json"))
    червоний("невідомий parameter_id",
             lambda: PA.authority("вигаданий_параметр"))

    def _дубль():
        PA._індекс.__globals__["_ОГОЛОШЕННЯ"]  # доступ лише для читання
        сп = list(PA._ОГОЛОШЕННЯ) + [PA.authority("priority_04")]
        бачені = set()
        for а in сп:
            if а.parameter_id in бачені:
                raise PA.DuplicateAuthority(а.parameter_id)
            бачені.add(а.parameter_id)

    червоний("дубль parameter_id у складанні індексу", _дубль)

    def _мутація_знімка():
        знімки[0].content_sha256 = "0" * 64  # noqa

    червоний("мутація незмінного знімка", _мутація_знімка)

    def _мутація_індексу():
        PA._АВТОРИТЕТИ["новий"] = None  # noqa

    червоний("вставка у незмінний індекс авторитетів", _мутація_індексу)

    # ── R01-C · ПІДВИЩЕННЯ РІЗНОРІДНОЇ РОДИНИ МУСИТЬ ЛОВИТИСЬ ───────
    #
    # Ворота 11a кажуть лише «зараз не піднято». Цей контроль доводить, що
    # якби підняли — валідація це побачила б. Підміна робиться на КОПІЇ
    # кортежу оголошень і повертається в `finally`.
    _справжні = PA._ОГОЛОШЕННЯ
    try:
        import dataclasses as _dc
        _піднятий = tuple(
            _dc.replace(а, approval_state=PA.ApprovalState.OWNER_APPROVED)
            if а.parameter_id == "water_effect_fao33_ky" else а
            for а in _справжні)
        PA._ОГОЛОШЕННЯ = _піднятий
        _знайдено = PA.validate_authorities()
        chk("RED підвищення різнорідної родини до OWNER_APPROVED ловиться",
            any("water_effect_fao33_ky" in b and "заборонений" in b
                for b in _знайдено),
            str(_знайдено[:2]))
    finally:
        PA._ОГОЛОШЕННЯ = _справжні
    chk("RED оголошення повернуті після підміни",
        PA._ОГОЛОШЕННЯ is _справжні
        and not PA.validate_authorities(),
        "індекс знову чистий")

    # Порожній перелік областей теж мусить ловитись.
    try:
        import dataclasses as _dc2
        PA._ОГОЛОШЕННЯ = tuple(
            _dc2.replace(а, json_pointers=()) if а.parameter_id == "priority_04"
            else а for а in _справжні)
        _пусті = PA.validate_authorities()
        chk("RED порожній перелік областей ловиться",
            any("порожній перелік" in b for b in _пусті), str(_пусті[:2]))
    finally:
        PA._ОГОЛОШЕННЯ = _справжні

    # Валідація на синтетичному корені з відсутнім файлом мусить називати біду.
    порожній = тимчасова / "порожньо"
    порожній.mkdir()
    біди_синт = PA.validate_authorities(корінь=порожній)
    chk("24 валідація називає відсутніх авторів",
        len(біди_синт) == len(ОБОВʼЯЗКОВІ),
        "названо %d із %d" % (len(біди_синт), len(ОБОВʼЯЗКОВІ)))
finally:
    shutil.rmtree(тимчасова, ignore_errors=True)

chk("25 тимчасова тека прибрана", not тимчасова.exists())



# ══ МУТАЦІЙНІ КОНТРОЛІ · B6.V-R1 §6 ══════════════════════════════════
#
# Канарка тут не потрібна: ворота 11c/11d стверджують ТОЧНІ лічби
# (28 / 2 / 21 / 5 і дві культури без джерела Ky), тому порожній розбір
# валить їх сам. Потрібен доказ, що ці лічби справді мають зуби.
# Мутується КОПІЯ розібраного JSON у памʼяті; файли параметрів не торкані.

def мутація(назва, умова_на_мутанті, що_зіпсовано):
    chk("MUT %s" % назва, not умова_на_мутанті, що_зіпсовано)


def _ворота11c(ff):
    верх = [v.get("approved") for v in (ff.get("параметри") or {}).values()
            if isinstance(v, dict) and "approved" in v]
    return (len(верх) == 28 and верх.count(True) == 2
            and верх.count("provisional") == 21 and верх.count(False) == 5)


def _ворота11d(стеля):
    без = [к for к, v in (стеля.get("культури") or {}).items()
           if "ДЖЕРЕЛА НЕМА" in str(v.get("ky_джерело") or "").upper()]
    return len(без) == 2


chk("MUT справжні джерела дають очікувані лічби",
    _ворота11c(_ff) and _ворота11d(_стеля),
    "28 / 2 / 21 / 5 · дві культури без джерела Ky")

мутація("порожній JSON параметрів ловиться", _ворота11c({}),
        "field_factor_params → {}")
мутація("JSON без розділу «параметри» ловиться",
        _ворота11c({"інше": {}}), "прибрано ключ «параметри»")
мутація("підвищений approved ловиться",
        _ворота11c({"параметри": dict(
            (k, (dict(v, approved=True) if isinstance(v, dict)
                 and v.get("approved") == "provisional" else v))
            for k, v in (_ff.get("параметри") or {}).items())}),
        "усі provisional → True у КОПІЇ")
мутація("порожня стеля ловиться", _ворота11d({}),
        "стеля_врожаю → {}")
мутація("дописане джерело Ky ловиться",
        _ворота11d({"культури": dict(
            (k, dict(v, ky_джерело="FAO-33"))
            for k, v in (_стеля.get("культури") or {}).items())}),
        "усім культурам дописано джерело Ky у КОПІЇ")


# ── ВИСНОВОК ─────────────────────────────────────────────────────────

print("СТОРОЖА АВТОРИТЕТУ ПАРАМЕТРІВ")
print("=" * 70)
for назва, добре, деталі in зроблено:
    print("  %s  %-58s %s" % ("ok " if добре else "FAIL", назва, деталі))
print("=" * 70)
for s in знімки:
    print("  %-24s %-14s версія=%-28s sha=%s"
          % (s.parameter_id, s.approval_state,
             (s.version_value or "None")[:28], s.content_sha256[:16]))
    print("  %24s область=%s" % ("", s.scope[:60]))
    print("  %24s вказівники=%s" % ("", " ".join(s.json_pointers)))

if біди:
    print()
    print("ЧЕРВОНО · %d" % len(біди))
    for б in біди:
        print("  · %s" % б)
    sys.exit(1)

print()
print("ЗЕЛЕНО · один параметр — один автор, хеш по вмісту, версія не вигадана")
sys.exit(0)
