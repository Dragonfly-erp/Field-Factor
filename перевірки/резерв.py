# -*- coding: utf-8 -*-
"""Резервна копія баз FieldFactor: копія · перевірка · маніфест · пробне відновлення (ІП-10, ІП-11, ІП-13; І.3).

Бази: загальна база знань (`робота/_база_знань/знання.sqlite`) і дані господарств — усі `*.sqlite` у
`робота/<господарство>/_кухня/` (кухня, `атоми.sqlite`). Живі бази лише читаються (`mode=ro`); копія — `VACUUM INTO`
(узгоджений знімок засобами SQLite), не копіювання файла.

Після копії, для кожної бази:
  * `PRAGMA journal_mode=DELETE` на копії (щоб її відкриття не породжувало `-wal` / `-shm`);
  * `PRAGMA integrity_check` = ok;
  * лічби копії = лічбам живої бази, знятим до й після копії (якщо жива змінилась під час копії — копія повторюється);
    лічби: рядки кожної таблиці, чинні записи за довідниками (як `імпорт_довідника.py --лічби`), останній № історії,
    `user_version`, відбиток таблиці `записи`;
  * SHA-256 файла копії.
Маніфест — `<тека>/МАНІФЕСТ.json` (уся тека) і рядок на кожну базу в `робота/_резерв/МАНІФЕСТ.jsonl`.
Нічого не видаляється.

Щоденна копія на Google Диск (DEC-209 п. 4, ІП-13; задача Windows «FieldFactor · копія на Диск»), `на-диск`:
  1. свіжа копія всіх баз у `робота/_резерв/щоденні/<РРРР-ММ-ДД_ГГХХ>/` і повторна перевірка з файлів → «перевірено»;
  2. ротація: лишаються останні перевірені копії 7 днів (остання тека кожного дня, завжди найсвіжіша перевірена);
     старші перевірені — переносяться (не видаляються) у карантин поза дзеркалом
     `C:\\WORK D\\FieldFactor_карантин_резерву\\<дата>\\щоденні\\` (ІП-12); червоні й чужі теки не чіпаються;
  3. дзеркало теки `робота/` на Диск (`robocopy /MIR`) **без живих баз** (`знання.sqlite`, `*/_кухня/*.sqlite`),
     без `-wal` / `-shm` / `-journal`, без неперевірених копій поруч із живою (`*.sqlite.до_*`) і без неперевірених
     щоденних тек — бази на Диск ідуть лише перевіреними копіями з `_резерв/`;
  4. копія на Диску перевіряється тим самим `перевірити` (SHA-256, integrity, лічби); рядок у
     `робота/_резерв/ДЗЕРКАЛО.jsonl` і в `робота/_журнал_резерву.log`.
`прибрати-з-цілі` — разовий перенос з Диска того, що дзеркало більше не несе (застиглі копії живих баз), у
`<Диск>/FieldFactor_резерв/_замінено_<дата>/` — переміщення, не видалення; без `--записати` лише показ.

Запуск:
    runtime/python.exe -X utf8 перевірки/резерв.py копія [--тека 2026-11-15_ранок] [--причина "..."]
            [--лише-загальна | --лише-господарства] [--господарство <тека>]...
    runtime/python.exe -X utf8 перевірки/резерв.py перевірити <тека резерву>
    runtime/python.exe -X utf8 перевірки/резерв.py відновити-пробно <тека резерву> [--куди <порожня тека>]
    runtime/python.exe -X utf8 перевірки/резерв.py на-диск [--ціль <тека дзеркала>] [--тримати 7] [--карантин <тека>]
    runtime/python.exe -X utf8 перевірки/резерв.py прибрати-з-цілі [--ціль <тека дзеркала>] [--записати]
Тека резерву — ім'я в `робота/_резерв/` або повний шлях. Код 0 — усе ok; 1 — червоне (копія не рахується).
Дописати в наявну теку можна (напр., дані господарства після перерахунку), наявну копію перезаписати — ні.
"""
import argparse
import datetime
import fnmatch
import hashlib
import json
import os
import pathlib
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time

РЕПО = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if РЕПО not in sys.path:
    sys.path.insert(0, РЕПО)

МАНІФЕСТ = "МАНІФЕСТ.json"
ЖУРНАЛ = "МАНІФЕСТ.jsonl"
ЗАГАЛЬНА = os.path.join("_база_знань", "знання.sqlite")
СПРОБ = 3
ЩОДЕННІ = "щоденні"
ДЗЕРКАЛО = "ДЗЕРКАЛО.jsonl"
ЖУРНАЛ_РЕЗЕРВУ = "_журнал_резерву.log"
ЦІЛЬ_ДИСКА = "G:\\Мій диск\\FieldFactor_резерв\\робота"
КАРАНТИН = os.path.join(os.path.dirname(РЕПО), "FieldFactor_карантин_резерву")
ТРИМАТИ = 7
КЕШІ = ("_кеш_рельєфу", "_кеш_знімків", "кеш_знімків")  # програма відновлює сама
# Що дзеркало не несе ніде в теці: журнали SQLite, неперевірені копії поруч із живою, власні журнали резерву.
ПОЗА_ДЗЕРКАЛОМ = ("*.sqlite-wal", "*.sqlite-shm", "*.sqlite-journal", "*.db-wal", "*.db-shm", "*.db-journal",
                  "*.sqlite.до_*", "*.sqlite.змінилась_під_час_копії_*", МАНІФЕСТ + ".тимч", ЖУРНАЛ_РЕЗЕРВУ + "*")
_БЕЗ_ВІКНА = getattr(subprocess, "CREATE_NO_WINDOW", 0)  # задача запускає pythonw — дочірні без консолі


def корінь_роботи(явний=None):
    return os.path.abspath(явний or os.environ.get("FF_PRIVATE_ROOT") or os.path.join(РЕПО, "робота"))


def _зараз():
    return datetime.datetime.now().isoformat(timespec="seconds")


def _uri(шлях, immutable=False):
    return pathlib.Path(os.path.abspath(шлях)).as_uri() + ("?mode=ro&immutable=1" if immutable else "?mode=ro")


def відкрити_на_читання(шлях, immutable=False):
    """Жива база — `mode=ro` (бачить WAL); копія — `mode=ro&immutable=1` (нічого поруч не створює)."""
    if not os.path.isfile(шлях):
        raise FileNotFoundError(шлях)
    з = sqlite3.connect(_uri(шлях, immutable), uri=True, timeout=30)
    з.execute("PRAGMA busy_timeout=30000")
    return з


def sha256(шлях):
    х = hashlib.sha256()
    with open(шлях, "rb") as ф:
        for шматок in iter(lambda: ф.read(1 << 20), b""):
            х.update(шматок)
    return х.hexdigest()


def _коміт():
    try:
        return subprocess.run(["git", "-C", РЕПО, "rev-parse", "HEAD"], capture_output=True, text=True,
                              timeout=10, creationflags=_БЕЗ_ВІКНА).stdout.strip() or None
    except (OSError, subprocess.SubprocessError):
        return None


def _ключі_загальної():
    """Довідники загальної бази за реєстром схем — та сама множина, що в `імпорт_довідника.py --лічби`."""
    try:
        from app.core.довідники import сховище as С
        сх = С.схеми()
        return sorted(к for к, д in сх["довідники"].items() if д.get("кошик", С.ЗАГАЛЬНА) == С.ЗАГАЛЬНА)
    except Exception:  # noqa: BLE001 — без реєстру схем лічби за всіма довідниками лишаються
        return None


def лічби(з, ключі_загальної=None):
    """Лічби бази одним читальним знімком: рядки таблиць, чинні записи за довідниками, № історії, відбиток записів."""
    з.execute("BEGIN")
    try:
        таблиці = [р[0] for р in з.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_stat%' ORDER BY name")]
        л = {"user_version": з.execute("PRAGMA user_version").fetchone()[0],
             "рядків": {т: з.execute('SELECT count(*) FROM "%s"' % т.replace('"', '""')).fetchone()[0] for т in таблиці}}
        if "записи" in таблиці:
            за = dict(з.execute("SELECT довідник, count(*) FROM записи WHERE архів=0 GROUP BY довідник ORDER BY довідник"))
            л["записів_чинних"] = sum(за.values())
            л["за_довідниками"] = за
            if ключі_загальної is not None:
                л["лічби_довідників"] = sum(за.get(к, 0) for к in ключі_загальної)
            х = hashlib.sha256()
            for р in з.execute("SELECT довідник, ід, версія, архів, дані FROM записи ORDER BY довідник, ід"):
                х.update(json.dumps(р, ensure_ascii=False).encode("utf-8"))
                х.update(b"\n")
            л["відбиток_записів"] = х.hexdigest()
        if "історія" in таблиці:
            л["історія_max"] = з.execute("SELECT max(н) FROM історія").fetchone()[0]
        if "випуски_кухні" in таблиці:
            л["випусків_кухні"] = л["рядків"]["випуски_кухні"]
        return л
    finally:
        з.execute("ROLLBACK")


def _цілісність(з):
    рядки = [р[0] for р in з.execute("PRAGMA integrity_check")]
    return "ok" if рядки == ["ok"] else "; ".join(рядки[:5])


def бази_до_копії(корінь, загальна=True, господарства=True, лише_господарства=None):
    """[(вид, відносний шлях живої бази)] у сталому порядку."""
    бази = []
    if загальна and os.path.isfile(os.path.join(корінь, ЗАГАЛЬНА)):
        бази.append(("загальна", ЗАГАЛЬНА))
    if господарства:
        for г in sorted(os.listdir(корінь)):
            if г.startswith("_") or (лише_господарства and г not in лише_господарства):
                continue
            тека = os.path.join(корінь, г, "_кухня")
            if not os.path.isdir(тека):
                continue
            for ф in sorted(os.listdir(тека)):
                if ф.endswith(".sqlite") and os.path.isfile(os.path.join(тека, ф)):
                    бази.append(("атоми" if ф == "атоми.sqlite" else "кухня", os.path.join(г, "_кухня", ф)))
    return бази


def скопіювати_базу(жива, ціль, ключі=None):
    """`VACUUM INTO` → DELETE-журнал → integrity → лічби = живій до й після → SHA-256. → запис маніфесту."""
    if os.path.exists(ціль):
        raise FileExistsError("копія вже є, не перезаписую: %s" % ціль)
    os.makedirs(os.path.dirname(ціль), exist_ok=True)
    почато = time.time()
    for спроба in range(1, СПРОБ + 1):
        з = відкрити_на_читання(жива)
        try:
            до = лічби(з, ключі)
            з.execute("VACUUM INTO ?", (ціль,))
            після = лічби(з, ключі)
        finally:
            з.close()
        if до == після:
            break
        os.replace(ціль, ціль + ".змінилась_під_час_копії_%d" % спроба)  # не видаляємо: лишається поруч, не рахується
    else:
        raise RuntimeError("жива база змінювалась під час кожної з %d спроб: %s" % (СПРОБ, жива))
    з = sqlite3.connect(ціль)
    try:
        режим = з.execute("PRAGMA journal_mode=DELETE").fetchone()[0]
    finally:
        з.close()
    з = відкрити_на_читання(ціль, immutable=True)
    try:
        цілісність = _цілісність(з)
        лічби_копії = лічби(з, ключі)
        режим = з.execute("PRAGMA journal_mode").fetchone()[0] if режим == "delete" else режим
    finally:
        з.close()
    рівні = лічби_копії == після
    return {
        "копія": ціль, "байт": os.path.getsize(ціль), "sha256": sha256(ціль), "integrity": цілісність,
        "journal_mode": режим, "лічби": лічби_копії, "лічби_живої_рівні": рівні, "спроб": спроба,
        "сек": round(time.time() - почато, 1),
        "ok": цілісність == "ok" and рівні and режим == "delete",
    }


def _тека(корінь, тека):
    return тека if os.path.isabs(тека) else os.path.join(корінь, "_резерв", тека)


def _прочитати_маніфест(тека):
    with open(os.path.join(тека, МАНІФЕСТ), encoding="utf-8") as ф:
        return json.load(ф)


def _записати_маніфест(тека, м):
    тимч = os.path.join(тека, МАНІФЕСТ + ".тимч")
    with open(тимч, "w", encoding="utf-8") as ф:
        json.dump(м, ф, ensure_ascii=False, indent=1)
    os.replace(тимч, os.path.join(тека, МАНІФЕСТ))


def копія(корінь, тека=None, причина="резервна копія", загальна=True, господарства=True, лише_господарства=None,
          друк=print):
    """Копія всіх вибраних баз у теку резерву з маніфестом. → (маніфест, усе_ok)."""
    тека = _тека(корінь, тека or datetime.datetime.now().strftime("%Y-%m-%d_%H%M"))
    os.makedirs(тека, exist_ok=True)
    м = _прочитати_маніфест(тека) if os.path.isfile(os.path.join(тека, МАНІФЕСТ)) else {
        "тека": os.path.relpath(тека, корінь), "створено": _зараз(), "бази": []}
    м.setdefault("причини", []).append({"коли": _зараз(), "причина": причина, "коміт": _коміт(),
                                         "sqlite": sqlite3.sqlite_version})
    ключі = _ключі_загальної()
    вже = {б["база"] for б in м["бази"]}
    усе_ok = True
    for вид, відн in бази_до_копії(корінь, загальна, господарства, лише_господарства):
        if відн in вже:
            друк("  = %s — уже є в цій теці, пропускаю" % відн)
            continue
        ціль = os.path.join(тека, os.path.basename(відн)) if вид == "загальна" else \
            os.path.join(тека, відн.split(os.sep)[0], os.path.basename(відн))
        запис = скопіювати_базу(os.path.join(корінь, відн), ціль, ключі if вид == "загальна" else None)
        запис.update(база=відн, вид=вид, коли=_зараз(), причина=причина, копія=os.path.relpath(ціль, корінь))
        м["бази"].append(запис)
        _записати_маніфест(тека, м)
        os.makedirs(os.path.join(корінь, "_резерв"), exist_ok=True)
        with open(os.path.join(корінь, "_резерв", ЖУРНАЛ), "a", encoding="utf-8") as ф:
            ф.write(json.dumps({к: в for к, в in запис.items() if к != "лічби"} | {
                "записів_чинних": запис["лічби"].get("записів_чинних"),
                "історія_max": запис["лічби"].get("історія_max")}, ensure_ascii=False) + "\n")
        усе_ok &= запис["ok"]
        друк("  %s %s → %s · %s · %.1f МБ · sha256 %s… · %s" % (
            "ok" if запис["ok"] else "ЧЕРВОНЕ", відн, запис["копія"], запис["integrity"], запис["байт"] / 1e6,
            запис["sha256"][:12], _коротко(запис["лічби"])))
    м["усе_ok"] = all(б["ok"] for б in м["бази"])
    _записати_маніфест(тека, м)
    return м, усе_ok and м["усе_ok"]


def _коротко(л):
    if "записів_чинних" in л:
        return "записів %d, історія до №%s, таблиць %d" % (л["записів_чинних"], л.get("історія_max"), len(л["рядків"]))
    return "рядків %d у %d таблицях" % (sum(л["рядків"].values()), len(л["рядків"]))


def перевірити_файл(шлях, запис):
    """Файл копії проти запису маніфесту: SHA-256, integrity, journal_mode, лічби. → список розбіжностей."""
    if not os.path.isfile(шлях):
        return ["немає файла %s" % шлях]
    біда = []
    if sha256(шлях) != запис["sha256"]:
        біда.append("SHA-256 не збігається з маніфестом")
    try:
        з = відкрити_на_читання(шлях, immutable=True)
        try:
            ц = _цілісність(з)
            if ц != "ok":
                біда.append("integrity_check: %s" % ц)
            if з.execute("PRAGMA journal_mode").fetchone()[0] != "delete":
                біда.append("journal_mode не delete")
            if лічби(з, _ключі_загальної() if запис["вид"] == "загальна" else None) != запис["лічби"]:
                біда.append("лічби не збігаються з маніфестом")
        finally:
            з.close()
    except sqlite3.DatabaseError as п:
        біда.append("не відкривається: %s" % п)
    return біда


def перевірити(корінь, тека, друк=print):
    тека = _тека(корінь, тека)
    м = _прочитати_маніфест(тека)
    усе_ok = bool(м["бази"])
    for запис in м["бази"]:
        біда = перевірити_файл(os.path.join(корінь, запис["копія"]), запис)
        усе_ok &= not біда
        друк("  %s %s%s" % ("ok" if not біда else "ЧЕРВОНЕ", запис["копія"], "" if not біда else " — " + "; ".join(біда)))
    return усе_ok


def відновити_пробно(корінь, тека, куди=None, друк=print):
    """Копіює теку резерву в ізольовану теку (поза `робота/`), відкриває кожну базу й звіряє з маніфестом.
    Робочу теку не чіпає. → (куди, усе_ok)."""
    тека = _тека(корінь, тека)
    м = _прочитати_маніфест(тека)
    куди = os.path.abspath(куди or os.path.join(tempfile.gettempdir(), "FF_ВІДНОВЛЕННЯ", os.path.basename(тека)))
    try:
        всередині = os.path.commonpath([куди, os.path.abspath(корінь)]) == os.path.abspath(корінь)
    except ValueError:  # різні диски
        всередині = False
    if всередині:
        raise ValueError("пробне відновлення — лише поза робочою текою: %s" % куди)
    if os.path.exists(куди) and os.listdir(куди):
        raise FileExistsError("тека відновлення не порожня: %s" % куди)
    почато = time.time()
    усе_ok = bool(м["бази"])
    підсумок = []
    for запис in м["бази"]:
        джерело = os.path.join(корінь, запис["копія"])
        ціль = os.path.join(куди, os.path.relpath(джерело, тека))
        os.makedirs(os.path.dirname(ціль), exist_ok=True)
        shutil.copy2(джерело, ціль)
        біда = перевірити_файл(ціль, запис)
        усе_ok &= not біда
        підсумок.append({"база": запис["база"], "відновлено": ціль, "ok": not біда, "біда": біда})
        друк("  %s %s → %s · %s" % ("ok" if not біда else "ЧЕРВОНЕ", запис["база"], ціль,
                                    _коротко(запис["лічби"]) if not біда else "; ".join(біда)))
    м.setdefault("пробні_відновлення", []).append({"коли": _зараз(), "куди": куди, "ok": усе_ok,
                                                   "сек": round(time.time() - почато, 1), "бази": підсумок})
    _записати_маніфест(тека, м)
    return куди, усе_ok


# ── Щоденна копія на Google Диск (DEC-209 п. 4) ─────────────────────────────────────────────────────────────────

def _поза(шлях, корінь):
    """Шлях поза текою `корінь` (інший диск — теж поза)."""
    try:
        return os.path.commonpath([os.path.abspath(шлях), os.path.abspath(корінь)]) != os.path.abspath(корінь)
    except ValueError:
        return True


def щоденні(корінь):
    """[(ім'я, шлях, маніфест | None)] тек `_резерв/щоденні/` у порядку імен (= у порядку часу)."""
    тека = os.path.join(корінь, "_резерв", ЩОДЕННІ)
    if not os.path.isdir(тека):
        return []
    рядки = []
    for ім in sorted(os.listdir(тека)):
        ш = os.path.join(тека, ім)
        if not os.path.isdir(ш):
            continue
        try:
            м = _прочитати_маніфест(ш)
        except (OSError, ValueError):
            м = None
        рядки.append((ім, ш, м))
    return рядки


def перевірена(м):
    """Тека щоденної копії рахується, лише якщо всі бази `ok` і повторна перевірка з файлів пройдена."""
    return bool(м and м.get("бази") and м.get("усе_ok") and м.get("перевірено"))


def _день(ім):
    """`РРРР-ММ-ДД_ГГХХ` → `РРРР-ММ-ДД`; інша назва — None (така тека ротацією не чіпається)."""
    try:
        datetime.datetime.strptime(ім, "%Y-%m-%d_%H%M")
    except ValueError:
        return None
    return ім[:10]


def ротація_щоденних(корінь, тримати=ТРИМАТИ, карантин=None, друк=print):
    """Лишає останню перевірену теку кожного з `тримати` останніх днів (і завжди найсвіжішу перевірену); старші
    перевірені — переносить у карантин поза дзеркалом. Нічого не видаляє; червоні й чужі теки не чіпає.
    → [{тека, куди}]."""
    if тримати < 1:
        raise ValueError("тримати ≥ 1")
    карантин = os.path.abspath(карантин or КАРАНТИН)
    if not _поза(карантин, корінь):
        raise ValueError("карантин — лише поза текою даних (дзеркало його не несе): %s" % карантин)
    перевірені = [(ім, ш) for ім, ш, м in щоденні(корінь) if _день(ім) and перевірена(м)]
    if not перевірені:
        return []
    останні_дня = {}
    for ім, ш in перевірені:
        останні_дня[_день(ім)] = ім  # порядок імен = порядок часу: лишається остання тека дня
    лишити = set(sorted(останні_дня.values())[-тримати:]) | {перевірені[-1][0]}
    сьогодні = datetime.date.today().isoformat()
    перенесено = []
    for ім, ш in перевірені:
        if ім in лишити:
            continue
        куди = os.path.join(карантин, сьогодні, ЩОДЕННІ, ім)
        if os.path.exists(куди):
            raise FileExistsError("у карантині вже є: %s" % куди)
        os.makedirs(os.path.dirname(куди), exist_ok=True)
        shutil.move(ш, куди)
        рядок = {"коли": _зараз(), "тека": os.path.relpath(ш, корінь), "куди": куди,
                 "чому": "ротація щоденних копій: лишаються %d днів (ІП-12)" % тримати}
        with open(os.path.join(карантин, сьогодні, "ПЕРЕНЕСЕНО.jsonl"), "a", encoding="utf-8") as ф:
            ф.write(json.dumps(рядок, ensure_ascii=False) + "\n")
        перенесено.append(рядок)
        друк("  → карантин %s" % рядок["тека"])
    return перенесено


def виключення_дзеркала(корінь):
    """(/XF, /XD) для `robocopy`: живі бази повними шляхами + шаблони ПОЗА_ДЗЕРКАЛОМ; кеші й неперевірені щоденні."""
    xf = [os.path.join(корінь, відн) for _, відн in бази_до_копії(корінь)] + list(ПОЗА_ДЗЕРКАЛОМ)
    xd = list(КЕШІ) + [ш for ім, ш, м in щоденні(корінь) if not перевірена(м)]
    return xf, xd


def поза_дзеркалом(відн, живі):
    """Відносний шлях файла, якого дзеркало не несе: жива база або шаблон ПОЗА_ДЗЕРКАЛОМ."""
    відн = os.path.normcase(os.path.normpath(відн))
    if відн in {os.path.normcase(os.path.normpath(ж)) for ж in живі}:
        return True
    ім = os.path.normcase(os.path.basename(відн))
    return any(fnmatch.fnmatch(ім, os.path.normcase(ш)) for ш in ПОЗА_ДЗЕРКАЛОМ)


def дзеркалити(корінь, ціль):
    """`robocopy /MIR` теки даних у ціль без живих баз і журналів SQLite. → код robocopy (0–7 успіх, ≥ 8 збій)."""
    xf, xd = виключення_дзеркала(корінь)
    os.makedirs(ціль, exist_ok=True)
    команда = ["robocopy", корінь, ціль, "/MIR", "/FFT", "/R:1", "/W:2", "/MT:8", "/NP", "/NDL", "/NFL",
               "/XD", *xd, "/XF", *xf, "/UNILOG:" + os.path.join(корінь, ЖУРНАЛ_РЕЗЕРВУ + ".robocopy")]
    return subprocess.run(команда, capture_output=True, timeout=3 * 3600, creationflags=_БЕЗ_ВІКНА).returncode


def на_диск(корінь, ціль=ЦІЛЬ_ДИСКА, тримати=ТРИМАТИ, карантин=None, тека=None, друк=print, дзеркальник=None):
    """Свіжа перевірена копія → ротація → дзеркало без живих баз → перевірка копії на Диску. → (запис, усе_ok)."""
    почато = time.time()
    ім = тека or datetime.datetime.now().strftime("%Y-%m-%d_%H%M")
    відн = os.path.join(ЩОДЕННІ, ім)
    запис = {"коли": _зараз(), "тека": os.path.join("_резерв", відн), "ціль": ціль}
    try:
        м, ok = копія(корінь, відн, "щоденна копія на Google Диск (DEC-209 п. 4)", друк=друк)
        ok = ok and перевірити(корінь, відн, друк=друк)
        if ok:
            м = _прочитати_маніфест(_тека(корінь, відн))
            м["перевірено"] = _зараз()
            _записати_маніфест(_тека(корінь, відн), м)
        запис.update(копія_ok=ok, баз=len(м["бази"]), записів_чинних=sum(
            б["лічби"].get("записів_чинних") or 0 for б in м["бази"]))
        запис["у_карантин"] = [р["тека"] for р in ротація_щоденних(корінь, тримати, карантин, друк)] if ok else []
        if not os.path.isdir(os.path.dirname(os.path.dirname(ціль))):
            запис.update(robocopy=None, на_диску_ok=False, біда="Google Диск не підключено: %s" % ціль)
        else:
            код = (дзеркальник or дзеркалити)(корінь, ціль)
            запис["robocopy"] = код
            запис["на_диску_ok"] = bool(код < 8 and ok and перевірити(ціль, відн, друк=друк))
            if код >= 8:
                запис["біда"] = "дзеркало: частина файлів не скопійована (код %d)" % код
            elif not запис["на_диску_ok"]:
                запис["біда"] = "копія баз на Диску не пройшла перевірку" if ok else "свіжа копія баз червона"
    except Exception as п:  # noqa: BLE001 — задача без консолі: збій мусить лишити слід у журналі
        запис.update(на_диску_ok=False, біда="%s: %s" % (type(п).__name__, п))
    запис["ok"] = bool(запис.get("копія_ok") and запис.get("на_диску_ok"))
    запис["хв"] = round((time.time() - почато) / 60, 1)
    os.makedirs(os.path.join(корінь, "_резерв"), exist_ok=True)
    with open(os.path.join(корінь, "_резерв", ДЗЕРКАЛО), "a", encoding="utf-8") as ф:
        ф.write(json.dumps(запис, ensure_ascii=False) + "\n")
    with open(os.path.join(корінь, ЖУРНАЛ_РЕЗЕРВУ), "a", encoding="utf-8") as ф:
        ф.write("%s · %s · код %s · %.0f хв · бази — перевірена копія %s%s\n" % (
            datetime.datetime.now().strftime("%Y-%m-%d %H:%M"), "гаразд" if запис["ok"] else "ПОМИЛКА",
            запис.get("robocopy"), запис["хв"], ім, "" if запис["ok"] else " · " + запис.get("біда", "")))
    return запис, запис["ok"]


def прибрати_з_цілі(корінь, ціль=ЦІЛЬ_ДИСКА, записати=False, друк=print):
    """Файли в дзеркалі, яких воно більше не несе (застиглі копії живих баз, журнали SQLite, копії `.до_`), —
    переміщення в `<батько цілі>/_замінено_<дата>/<ім'я цілі>/…`. Не видаляє. → [відносні шляхи]."""
    живі = [відн for _, відн in бази_до_копії(корінь)]
    куди = os.path.join(os.path.dirname(ціль), "_замінено_" + datetime.date.today().isoformat(), os.path.basename(ціль))
    знайдено = []
    for тека, підтеки, файли in os.walk(ціль):
        підтеки[:] = [п for п in підтеки if п not in КЕШІ]
        for ф in файли:
            відн = os.path.relpath(os.path.join(тека, ф), ціль)
            if поза_дзеркалом(відн, живі):
                знайдено.append(відн)
    for відн in знайдено:
        if записати:
            нове = os.path.join(куди, відн)
            if os.path.exists(нове):
                raise FileExistsError(нове)
            os.makedirs(os.path.dirname(нове), exist_ok=True)
            shutil.move(os.path.join(ціль, відн), нове)
        друк("  %s %s" % ("→ _замінено" if записати else "буде перенесено", відн))
    return знайдено


def головне(argv=None):
    а = argparse.ArgumentParser(description="Резервна копія баз FieldFactor: копія · перевірка · пробне відновлення.")
    а.add_argument("--корінь", help="тека даних (типово FF_PRIVATE_ROOT або робота/)")
    п = а.add_subparsers(dest="дія", required=True)
    к = п.add_parser("копія")
    к.add_argument("--тека")
    к.add_argument("--причина", default="резервна копія")
    гр = к.add_mutually_exclusive_group()
    гр.add_argument("--лише-загальна", action="store_true")
    гр.add_argument("--лише-господарства", action="store_true")
    к.add_argument("--господарство", action="append")
    в = п.add_parser("перевірити")
    в.add_argument("тека")
    р = п.add_parser("відновити-пробно")
    р.add_argument("тека")
    р.add_argument("--куди")
    д = п.add_parser("на-диск")
    д.add_argument("--ціль", default=ЦІЛЬ_ДИСКА)
    д.add_argument("--тримати", type=int, default=ТРИМАТИ)
    д.add_argument("--карантин")
    д.add_argument("--тека")
    ц = п.add_parser("прибрати-з-цілі")
    ц.add_argument("--ціль", default=ЦІЛЬ_ДИСКА)
    ц.add_argument("--записати", action="store_true")
    а_ = а.parse_args(argv)
    корінь = корінь_роботи(а_.корінь)
    if а_.дія == "на-диск":
        запис, ok = на_диск(корінь, а_.ціль, а_.тримати, а_.карантин, а_.тека)
        print("%s · %s · на Диску %s%s" % ("ok" if ok else "ЧЕРВОНЕ", запис["тека"], запис.get("на_диску_ok"),
                                          "" if ok else " · " + запис.get("біда", "")))
        return 0 if ok else 1
    if а_.дія == "прибрати-з-цілі":
        знайдено = прибрати_з_цілі(корінь, а_.ціль, а_.записати)
        print("%s: %d файлів" % ("перенесено в _замінено" if а_.записати else "буде перенесено", len(знайдено)))
        return 0
    if а_.дія == "копія":
        м, ok = копія(корінь, а_.тека, а_.причина, загальна=not а_.лише_господарства,
                      господарства=not а_.лише_загальна, лише_господарства=а_.господарство)
        print("%s · %s · баз %d" % ("ok" if ok else "ЧЕРВОНЕ", м["тека"], len(м["бази"])))
    elif а_.дія == "перевірити":
        ok = перевірити(корінь, а_.тека)
        print("ok" if ok else "ЧЕРВОНЕ")
    else:
        куди, ok = відновити_пробно(корінь, а_.тека, а_.куди)
        print("%s · відновлено в %s" % ("ok" if ok else "ЧЕРВОНЕ", куди))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(головне())
