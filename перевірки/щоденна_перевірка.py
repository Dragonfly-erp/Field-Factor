# -*- coding: utf-8 -*-
"""Щоденна перевірка стану FieldFactor (DEC-209 п. 4; ІП-51, С-03, С-07…С-09, С-11, С-12, С-16; задача Windows
«FieldFactor · щоденна перевірка», щодня 05:30).

Лише читання й звіт, без мережі, ≤ 2 хв. Запускає наявні сторожі з приватним коренем
(`FF_PRIVATE_ROOT`, інакше `робота/` поруч із кодом):
  * `дані_в_git.py` — даних господарств у тому, що йде в Git, немає;
  * `журнал_база.py --вимагати-джерело` — журнал рішень і реєстр положень = база;
  * `база_прийом.py --вимагати-джерело` — кожна тека досліджень і входу з квитанцією;
  * `склад_набору_даних.py --вимагати-джерело` — склад бази = приватному джерелу;
і перевіряє копії: остання щоденна перевірена копія баз (`_резерв/щоденні/`) не старша доби й ціла (SHA-256,
integrity, лічби — `резерв.перевірити`); остання копія на Google Диск (`_резерв/ДЗЕРКАЛО.jsonl`) вдала й не старша
доби, задача копії увімкнена; вільне місце на диску даних.

Звіт — `робота/_стан/стан_<РРРР-ММ-ДД_ГГХХСС>.json` (мовою екранів); HTML у «Завантаження» — лише якщо є червоне.
Код виходу: 0 — усе зелене; 1 — є червоне; 2 — NOT RUN (немає приватних даних; це не «зелене»).

Запуск:
    runtime/python.exe -X utf8 перевірки/щоденна_перевірка.py [--корінь <робота>] [--завантаження <тека>]
"""
import argparse
import datetime
import html
import json
import os
import shutil
import subprocess
import sys
import time

РЕПО = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ТУТ = os.path.dirname(os.path.abspath(__file__))
if ТУТ not in sys.path:
    sys.path.insert(0, ТУТ)

import резерв as Р  # noqa: E402

ЗЕЛЕНЕ, ЖОВТЕ, ЧЕРВОНЕ, NOT_RUN = "зелене", "жовте", "червоне", "NOT RUN"
МЕЖА_СЕК = 110  # уся перевірка — до 2 хв
ДОБА_ГОД = 26  # копія старша — червоне (наглядачі С-07, С-11)
ЗАДАЧА_КОПІЇ = "FieldFactor · копія на Диск"
_БЕЗ_ВІКНА = getattr(subprocess, "CREATE_NO_WINDOW", 0)

СТОРОЖІ = (
    ("С-03а", "Дані господарств не йдуть у Git", ["дані_в_git.py"],
     "У тому, що йде в Git, даних господарств немає.",
     "У тому, що йде в Git, знайдено дані господарств — не відправляти, доки не прибрано."),
    ("С-16", "Журнал рішень = база", ["журнал_база.py", "--вимагати-джерело"],
     "Журнал рішень, реєстр положень і база кажуть одне.",
     "Журнал рішень і база розійшлися — завести партію «рішення Власника»."),
    ("С-12", "Квитанції тек досліджень і входу", ["база_прийом.py", "--вимагати-джерело"],
     "Кожна тека досліджень і входу має квитанцію.",
     "Є тека досліджень чи входу без квитанції або з хибною квитанцією."),
    ("С-03б", "Склад набору даних = приватному джерелу", ["склад_набору_даних.py", "--вимагати-джерело"],
     "Склад бази (поля, площа, поле-роки) збігається з приватним джерелом.",
     "Склад бази розійшовся з приватним джерелом."),
)


def _зараз():
    return datetime.datetime.now()


def _python():
    """Задача запускає pythonw; сторожі — звичайним python того самого рантайму."""
    шлях = sys.executable
    if os.path.basename(шлях).lower() == "pythonw.exe":
        поруч = os.path.join(os.path.dirname(шлях), "python.exe")
        if os.path.isfile(поруч):
            return поруч
    return шлях


def _коли(рядок):
    try:
        return datetime.datetime.fromisoformat(рядок)
    except (TypeError, ValueError):
        return None


def _дата(д):
    return д.strftime("%d.%m %H:%M") if д else "—"


def сторожа(корінь, код, назва, аргументи, зелене, червоне, межа):
    почато = time.time()
    середовище = dict(os.environ, FF_PRIVATE_ROOT=корінь, FIELDFACTOR_WORK_ROOT=корінь, PYTHONIOENCODING="utf-8")
    try:
        п = subprocess.run([_python(), "-X", "utf8", "-B", os.path.join(ТУТ, аргументи[0]), *аргументи[1:]],
                           cwd=РЕПО, env=середовище, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=max(5, межа), creationflags=_БЕЗ_ВІКНА)
        вивід = (п.stdout or "") + "\n" + (п.stderr or "")
        рядки = [р.strip() for р in (п.stdout or "").splitlines() if р.strip()] or \
                [р.strip() for р in (п.stderr or "").splitlines() if р.strip()]
        доказ = (рядки[-1] if рядки else "")[:300]
        if "NOT RUN" in вивід and not (п.returncode == 0 and "PASS" in вивід):
            стан, що = NOT_RUN, "Не перевірено: немає приватних даних (це не «зелене»)."
        elif п.returncode == 0:
            стан, що = ЗЕЛЕНЕ, зелене
        else:
            стан, що = ЧЕРВОНЕ, червоне
        доказ = "код %d · %s" % (п.returncode, доказ)
    except subprocess.TimeoutExpired:
        стан, що, доказ = ЧЕРВОНЕ, "Сторожа не вклалась у час перевірки.", "понад %d с" % межа
    return {"код": код, "назва": назва, "стан": стан, "що": що, "доказ": доказ, "сек": round(time.time() - почато, 1)}


def копія_баз(корінь, зараз):
    почато = time.time()
    р = {"код": "С-07, С-09", "назва": "Свіжа перевірена копія баз"}
    перевірені = [(ім, м) for ім, _, м in Р.щоденні(корінь) if Р.перевірена(м)]
    if not перевірені:
        р.update(стан=ЧЕРВОНЕ, що="Щоденної перевіреної копії баз немає.", доказ="_резерв/щоденні/ порожня")
    else:
        ім, м = перевірені[-1]
        коли = _коли(м.get("перевірено"))
        ціла = Р.перевірити(корінь, os.path.join(Р.ЩОДЕННІ, ім), друк=lambda *_: None)
        записів = sum(б["лічби"].get("записів_чинних") or 0 for б in м["бази"] if б.get("вид") == "загальна")
        доказ = "_резерв/щоденні/%s · баз %d" % (ім, len(м["бази"]))
        if not ціла:
            р.update(стан=ЧЕРВОНЕ, що="Копія баз від %s пошкоджена: відбиток, цілісність чи лічби не збігаються "
                                      "з маніфестом." % _дата(коли), доказ=доказ)
        elif not коли or (зараз - коли).total_seconds() > ДОБА_ГОД * 3600:
            р.update(стан=ЧЕРВОНЕ, що="Остання перевірена копія баз — %s, старша за добу." % _дата(коли), доказ=доказ)
        else:
            р.update(стан=ЗЕЛЕНЕ, що="Копія баз від %s ціла: %d баз, у базі знань %d записів, відбитки збігаються."
                                     % (_дата(коли), len(м["бази"]), записів), доказ=доказ)
    р["сек"] = round(time.time() - почато, 1)
    return р


def _задача(ім):
    """(є, увімкнена) задачі Windows або None, якщо планувальника немає. Стан — останнє поле CSV
    («Ready» / «Running» / «Disabled»)."""
    try:
        п = subprocess.run(["schtasks", "/query", "/tn", ім, "/fo", "CSV", "/nh"], capture_output=True,
                           timeout=20, creationflags=_БЕЗ_ВІКНА)
    except (OSError, subprocess.SubprocessError):
        return None
    if п.returncode != 0:
        return (False, False)
    рядки = [р for р in п.stdout.decode("utf-8", errors="replace").splitlines() if р.strip()]
    стан = рядки[-1].rsplit(",", 1)[-1].strip().strip('"').lower() if рядки else ""
    return (True, стан not in ("disabled", "отключено", "вимкнуто"))


def копія_на_диску(корінь, зараз, перевіряти_задачу=True):
    р = {"код": "С-11", "назва": "Копія на Google Диску"}
    шлях = os.path.join(корінь, "_резерв", Р.ДЗЕРКАЛО)
    останній = None
    if os.path.isfile(шлях):
        with open(шлях, encoding="utf-8") as ф:
            рядки = [р_ for р_ in ф.read().splitlines() if р_.strip()]
        try:
            останній = json.loads(рядки[-1]) if рядки else None
        except ValueError:
            останній = None
    задача = _задача(ЗАДАЧА_КОПІЇ) if перевіряти_задачу else None
    if not останній:
        р.update(стан=ЧЕРВОНЕ, що="Копії на Google Диск ще не було.", доказ="_резерв/%s немає" % Р.ДЗЕРКАЛО)
    else:
        коли = _коли(останній.get("коли"))
        доказ = "%s · robocopy %s" % (останній.get("тека"), останній.get("robocopy"))
        if not останній.get("ok"):
            р.update(стан=ЧЕРВОНЕ, що="Остання копія на Диск (%s) не вдалась: %s." % (
                _дата(коли), останній.get("біда", "причина в журналі")), доказ=доказ)
        elif not коли or (зараз - коли).total_seconds() > ДОБА_ГОД * 3600:
            р.update(стан=ЧЕРВОНЕ, що="Остання копія на Диску — %s, старша за добу (компʼютер був вимкнений "
                                      "чи задача не запускалась)." % _дата(коли), доказ=доказ)
        else:
            р.update(стан=ЗЕЛЕНЕ, що="Копія на Диску від %s перевірена; бази там — лише перевіреною копією."
                                     % _дата(коли), доказ=доказ)
    if задача is not None and not all(задача) and р["стан"] != ЧЕРВОНЕ:
        р.update(стан=ЧЕРВОНЕ, що="Задача «%s» %s." % (ЗАДАЧА_КОПІЇ, "вимкнена" if задача[0] else "відсутня"))
    р["сек"] = 0.0
    return р


def місце(корінь):
    вільно = shutil.disk_usage(корінь).free / 1e9
    стан = ЧЕРВОНЕ if вільно < 5 else ЖОВТЕ if вільно < 15 else ЗЕЛЕНЕ
    return {"код": "С-08", "назва": "Вільне місце на диску даних", "стан": стан,
            "що": "Вільно %.0f ГБ%s." % (вільно, "" if стан == ЗЕЛЕНЕ else " — замало для щоденних копій"),
            "доказ": os.path.splitdrive(корінь)[0] or корінь, "сек": 0.0}


def зовнішні_місця():
    """Чи на місці зовнішні адреси програми (`app/core/зовнішні_шляхи.py`; DEC-300, DEC-302): обовʼязкового немає —
    червоне, необовʼязкового — жовте."""
    if РЕПО not in sys.path:
        sys.path.insert(0, РЕПО)
    from app.core import зовнішні_шляхи as ЗШ
    місця = ЗШ.перевірити()
    немає = [м for м in місця if not м["є"]]
    стан = ЧЕРВОНЕ if any(м["обовʼязкове"] for м in немає) else ЖОВТЕ if немає else ЗЕЛЕНЕ
    що = ("Усі %d зовнішніх місць на місці." % len(місця) if not немає else
          "Немає: " + "; ".join("%s (%s)" % (м["що"], м["шлях"]) for м in немає) + ".")
    return {"код": "ЗШ-1", "назва": "Зовнішні адреси програми", "стан": стан, "що": що,
            "доказ": "app/core/зовнішні_шляхи.py", "сек": 0.0}


def _коміт():
    try:
        return subprocess.run(["git", "-C", РЕПО, "rev-parse", "--short", "HEAD"], capture_output=True, text=True,
                              timeout=10, creationflags=_БЕЗ_ВІКНА).stdout.strip() or None
    except (OSError, subprocess.SubprocessError):
        return None


def _попередній(тека):
    if not os.path.isdir(тека):
        return None
    звіти = sorted(ф for ф in os.listdir(тека) if ф.startswith("стан_") and ф.endswith(".json"))
    if not звіти:
        return None
    try:
        with open(os.path.join(тека, звіти[-1]), encoding="utf-8") as ф:
            return звіти[-1], json.load(ф)
    except (OSError, ValueError):
        return None


def перевірити_все(корінь, перевіряти_задачу=True, сторожі=СТОРОЖІ, зовнішні=None):
    """`зовнішні` — підміна перевірки зовнішніх адрес для тестів (за замовчуванням справжня `зовнішні_місця`)."""
    почато = time.time()
    зараз = _зараз()
    if not os.path.isdir(корінь):
        перевірки = [{"код": к, "назва": н, "стан": NOT_RUN, "що": "Не перевірено: немає приватних даних.",
                      "доказ": корінь, "сек": 0.0} for к, н, *_ in сторожі]
    else:
        перевірки = []
        for код, назва, аргументи, зелене, червоне in сторожі:
            лишилось = МЕЖА_СЕК - (time.time() - почато)
            перевірки.append(сторожа(корінь, код, назва, аргументи, зелене, червоне, min(60, лишилось)))
        перевірки += [копія_баз(корінь, зараз), копія_на_диску(корінь, зараз, перевіряти_задачу), місце(корінь),
                      (зовнішні or зовнішні_місця)()]
    стани = [п["стан"] for п in перевірки]
    загалом = ЧЕРВОНЕ if ЧЕРВОНЕ in стани else NOT_RUN if NOT_RUN in стани else ЗЕЛЕНЕ
    червоні = [п for п in перевірки if п["стан"] == ЧЕРВОНЕ]
    коротко = ("Усе зелене: %d перевірок." % len(перевірки) if загалом == ЗЕЛЕНЕ else
               "Червоне — %d з %d: %s." % (len(червоні), len(перевірки), "; ".join(п["назва"] for п in червоні))
               if загалом == ЧЕРВОНЕ else "Частину не перевірено (NOT RUN) — це не «зелене».")
    звіт = {"схема": "fieldfactor.стан/v1", "коли": зараз.isoformat(timespec="seconds"), "загалом": загалом,
            "код": {ЗЕЛЕНЕ: 0, ЧЕРВОНЕ: 1, NOT_RUN: 2}[загалом], "коротко": коротко, "коміт": _коміт(),
            "корінь": корінь, "перевірки": перевірки}
    попередній = _попередній(os.path.join(корінь, "_стан"))
    if попередній:
        було = {п["код"] for п in попередній[1].get("перевірки", []) if п.get("стан") == ЧЕРВОНЕ}
        звіт["попередній"] = попередній[0]
        звіт["нове_червоне"] = sorted(п["код"] for п in червоні if п["код"] not in було)
        звіт["зникло_червоне"] = sorted(було - {п["код"] for п in червоні})
    звіт["сек"] = round(time.time() - почато, 1)
    return звіт


def html_звіту(звіт):
    е = html.escape
    червоні = [п for п in звіт["перевірки"] if п["стан"] == ЧЕРВОНЕ]
    колір = {ЗЕЛЕНЕ: "#009d98", ЖОВТЕ: "#d4a741", ЧЕРВОНЕ: "#c4522f", NOT_RUN: "#789094"}
    рядки = "".join(
        '<tr><td><span class="k">%s</span>%s</td><td style="color:%s;font-weight:600">%s</td><td>%s</td></tr>' % (
            е(п["код"]), е(п["назва"]), колір[п["стан"]], е(п["стан"]), е(п["що"])) for п in звіт["перевірки"])
    пункти = "".join("<li><b>%s</b> — %s</li>" % (е(п["назва"]), е(п["що"])) for п in червоні)
    коли = _коли(звіт["коли"])
    return """<!doctype html>
<html lang="uk"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>FieldFactor · щоденна перевірка</title>
<style>
:root{--ink:#173e43;--muted:#789094;--teal:#009d98;--line:#dce8e8;--bg:#f2f6f7;--coral:#eb8066;--card:#fff}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.6 'Segoe UI',Arial,sans-serif}
.wrap{max-width:980px;margin:0 auto;padding:28px 18px 48px}
.eyebrow{font-size:10px;letter-spacing:1.6px;font-weight:700;text-transform:uppercase;color:#80999c}
h1{margin:8px 0 6px;font-size:28px;line-height:1.2;font-weight:600}.lead{color:var(--muted);margin:0 0 18px}
.check{margin:18px 0 8px;border:3px solid var(--coral);background:#fff6f2;border-radius:14px;padding:16px 20px}
.check h2{margin:0 0 8px;font-size:20px;color:#c4522f}.check ol{margin:6px 0 6px 20px;padding:0}.check li{margin:9px 0}
.k{display:inline-block;background:#e7f1f1;border-radius:6px;padding:1px 8px;font-size:13px;font-weight:600;margin-right:6px}
.tw{overflow-x:auto;border:1px solid #e6eeee;border-radius:9px;background:#fff;margin:14px 0}
table{width:100%%;border-collapse:collapse;font-size:13.5px}
th{background:#f0f6f5;color:#6f8c8f;text-align:left;font-size:11px;padding:9px 10px;font-weight:600;text-transform:uppercase}
td{padding:9px 10px;border-top:1px solid #e6eeee;vertical-align:top}
@media (max-width:640px){h1{font-size:23px}.wrap{padding:20px 14px 40px}}
</style></head><body><div class="wrap">
<div class="eyebrow">FieldFactor · щоденна перевірка %s</div>
<h1>Щоденна перевірка: є червоне</h1>
<p class="lead">%s</p>
<div class="check"><h2>Перевірити</h2><ol>%s</ol></div>
<div class="tw"><table><tr><th>Перевірка</th><th>Стан</th><th>Що</th></tr>%s</table></div>
</div></body></html>
""" % (е(_дата(коли)), е(звіт["коротко"]), пункти, рядки)


def записати(звіт, корінь, завантаження=None):
    """JSON у `робота/_стан/`; HTML у «Завантаження» — лише з червоним. → (json, html | None)."""
    тека = os.path.join(корінь, "_стан")
    os.makedirs(тека, exist_ok=True)
    мітка = _коли(звіт["коли"]).strftime("%Y-%m-%d_%H%M%S")
    шлях = os.path.join(тека, "стан_%s.json" % мітка)
    with open(шлях + ".тимч", "w", encoding="utf-8") as ф:
        json.dump(звіт, ф, ensure_ascii=False, indent=1)
    os.replace(шлях + ".тимч", шлях)
    сторінка = None
    if звіт["загалом"] == ЧЕРВОНЕ:
        завантаження = завантаження or os.path.join(os.path.expanduser("~"), "Downloads")
        if os.path.isdir(завантаження):
            сторінка = os.path.join(завантаження, "FieldFactor_стан_%s.html" % мітка)
            with open(сторінка, "w", encoding="utf-8") as ф:
                ф.write(html_звіту(звіт))
    return шлях, сторінка


def головне(argv=None):
    а = argparse.ArgumentParser(description="Щоденна перевірка стану FieldFactor: лише читання й звіт.")
    а.add_argument("--корінь", help="приватний корінь (типово FF_PRIVATE_ROOT або робота/ поруч із кодом)")
    а.add_argument("--завантаження", help="куди класти HTML з червоним (типово ~/Downloads)")
    а_ = а.parse_args(argv)
    корінь = os.path.abspath(а_.корінь or os.environ.get("FF_PRIVATE_ROOT") or os.path.join(РЕПО, "робота"))
    звіт = перевірити_все(корінь)
    шлях = сторінка = None
    if os.path.isdir(корінь):
        шлях, сторінка = записати(звіт, корінь, а_.завантаження)
    for п in звіт["перевірки"]:
        print("%-8s %-7s %s" % (п["код"], п["стан"], п["що"]))
    print("%s · %s%s%s" % (звіт["загалом"], звіт["коротко"], " · звіт " + шлях if шлях else "",
                            " · сторінка " + сторінка if сторінка else ""))
    return звіт["код"]


if __name__ == "__main__":
    sys.exit(головне())
