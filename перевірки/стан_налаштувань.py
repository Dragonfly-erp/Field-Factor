# -*- coding: utf-8 -*-
"""Стан налаштувань середовища одним запуском (DEC-334, DEC-336): запобіжники, копії на Google Диск, дозволи.

Запуск:  runtime/python.exe -X utf8 перевірки/стан_налаштувань.py [--швидко]
Нічого не змінює. Кожен рядок — «гаразд» або «НЕ ГАРАЗД» простою мовою. Код 0 — усе гаразд, 1 — є «НЕ ГАРАЗД».
`--швидко` — без прогону прикладів запобіжника (він триває близько хвилини)."""
import datetime
import json
import os
import subprocess
import sys

К = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ДИСК = "G:\\Мій диск\\FieldFactor_резерв\\робота"
ЗАВДАННЯ = ("FieldFactor · історія на Диск", "FieldFactor · копія на Диск", "FieldFactor · щоденна перевірка")
рядки, зле = [], 0


def рядок(добре, текст):
    global зле
    зле += not добре
    рядки.append("%s · %s" % ("гаразд   " if добре else "НЕ ГАРАЗД", текст))


def годин_тому(коли):
    return (datetime.datetime.now() - коли).total_seconds() / 3600


# 1. запобіжники підключено
try:
    н = json.load(open(os.path.join(К, ".claude", "settings.json"), encoding="utf-8"))
    події = set(н.get("hooks", {}))
    потрібні = {"PreToolUse", "PostToolUse", "SessionStart", "UserPromptSubmit", "PreCompact"}
    є = os.path.exists(os.path.join(К, ".claude", "hooks", "guard.py"))
    рядок(потрібні <= події and є, "запобіжники підключено до програми" if потрібні <= події and є
          else "запобіжники підключено не повністю: бракує %s" % (", ".join(sorted(потрібні - події)) or "файла запобіжника"))
    при_збої = [г.get("onFailure") for запис in н.get("hooks", {}).get("PreToolUse", []) if "Bash" in запис.get("matcher", "")
                for г in запис.get("hooks", [])]
    рядок(bool(при_збої) and all(з == "block" for з in при_збої),
          "якщо запобіжник сам дасть збій, команди зупиняються, а не проходять мовчки" if при_збої and all(з == "block" for з in при_збої)
          else "якщо запобіжник сам дасть збій, команди пройдуть мовчки (у налаштуваннях немає «onFailure: block»)")
    додатки = н.get("enabledPlugins", {})
    рядки.append("до відома · додатки Figma і Remotion для проєкту %s; підключення облікового запису (Supabase, Vercel, Figma, "
                 "Google Drive) налаштуванням проєкту не вимикаються — це робить Власник у застосунку"
                 % ("вимкнено" if додатки.get("figma@inline") is False and додатки.get("remotion@inline") is False else "НЕ вимкнено"))
except Exception as п:
    рядок(False, "файл налаштувань не читається: %s" % п)

# 2. приклади запобіжника
if "--швидко" not in sys.argv:
    р = subprocess.run([os.path.join(К, "runtime", "python.exe"), "-X", "utf8", os.path.join(К, "tests", "check_guard.py")],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=К)
    хвіст = (р.stdout or "").strip().splitlines()[-1] if (р.stdout or "").strip() else "немає виводу"
    рядок(р.returncode == 0, "запобіжник на прикладах: %s" % хвіст)

# 3. заплановані завдання Windows
for назва in ЗАВДАННЯ:
    пш = ("$t=Get-ScheduledTask -TaskName '%s' -ErrorAction Stop; $i=$t|Get-ScheduledTaskInfo; "
          "'{0}|{1:yyyy-MM-ddTHH:mm:ss}|{2}|{3:yyyy-MM-ddTHH:mm:ss}' -f $t.State,$i.LastRunTime,$i.LastTaskResult,$i.NextRunTime") % назва
    р = subprocess.run(["powershell", "-NoProfile", "-Command", пш], capture_output=True, text=True, encoding="utf-8", errors="replace")
    частини = (р.stdout or "").strip().split("|")
    if р.returncode != 0 or len(частини) < 4:
        рядок(False, "завдання «%s» не знайдено" % назва)
        continue
    стан, останній, результат, наступний = частини[:4]
    try:
        давно = годин_тому(datetime.datetime.fromisoformat(останній))
    except ValueError:
        давно = 1e9
    добре = стан in ("Ready", "Running") and результат == "0" and давно < 26
    рядок(добре, "завдання «%s»: останній запуск %s, %s; наступний %s" % (
        назва, останній.replace("T", " ")[:16] if давно < 1e8 else "ще не було",
        "без помилок" if результат == "0" else "код помилки %s" % результат, наступний.replace("T", " ")[:16]))

# 4. файл з історією документів і програми
тека = os.path.join(К, "робота", "_резерв", "репозиторій")
файли = sorted(ф for ф in os.listdir(тека) if ф.endswith(".bundle")) if os.path.isdir(тека) else []
if файли:
    останній = файли[-1]
    вік = годин_тому(datetime.datetime.fromtimestamp(os.path.getmtime(os.path.join(тека, останній))))
    на_диску = os.path.exists(os.path.join(ДИСК, "_резерв", "репозиторій", останній))
    рядок(вік < 26, "файл з історією документів і програми: %s, %.0f год тому" % (останній, вік))
    рядок(на_диску, "цей файл %s на Google Диску" % ("є" if на_диску else "ЩЕ НЕ"))
else:
    рядок(False, "файла з історією документів і програми немає")

# 5. щоденна копія на Диск
try:
    записи = [json.loads(р_) for р_ in open(os.path.join(К, "робота", "_резерв", "ДЗЕРКАЛО.jsonl"), encoding="utf-8") if р_.strip()]
    з = записи[-1]
    вік = годин_тому(datetime.datetime.fromisoformat(з["коли"]))
    рядок(bool(з.get("ok")) and вік < 26, "копія на Google Диск: %s, %s, баз перевірено %s, %.0f год тому" % (
        з["коли"].replace("T", " ")[:16], "без помилок" if з.get("ok") else "З ПОМИЛКОЮ: %s" % з.get("біда", "?"), з.get("баз", "?"), вік))
except Exception as п:
    рядок(False, "журнал копії на Диск не читається: %s" % п)
рядок(os.path.isdir(ДИСК), "Google Диск підключено (диск G:)" if os.path.isdir(ДИСК) else "Google Диск не підключено — диска G: немає")

# 6. збереження й дозволи
р = subprocess.run(["git", "-C", К, "status", "--porcelain"], capture_output=True, text=True, encoding="utf-8", errors="replace")
незбережені = [х for х in (р.stdout or "").splitlines() if х.strip()]
рядки.append("до відома · незбережених файлів у теці проєкту: %d" % len(незбережені))
змінено_програму = [х for х in незбережені if х[3:].strip().strip('"').startswith("app/")]
рядок(not змінено_програму, "незбережених змін у програмі (app/) немає" if not змінено_програму
      else "у програмі (app/) є незбережені зміни: %s" % "; ".join(змінено_програму[:8]))
try:
    д = json.load(open(os.path.join(К, ".claude", "дозвіл_власника.json"), encoding="utf-8")).get("дозволи", [])
    сьогодні = datetime.date.today().isoformat()
    чинні = [з for з in д if з.get("дата", "") <= сьогодні <= з.get("діє_до", "")]
    рядки.append("до відома · чинних дозволів Власника на зміну програми чи бази: %d%s" % (
        len(чинні), "".join(" · «%s» до %s" % (з.get("що", "?"), з.get("діє_до")) for з in чинні)))
    не_програмою = [з for з in чинні if not str(з.get("записано", "")).startswith("програмою з повідомлення Власника")]
    рядок(not не_програмою, "усі чинні дозволи записала сама програма з повідомлень Власника" if not не_програмою
          else "є чинний дозвіл, записаний не програмою з повідомлення Власника: %s"
          % "; ".join("«%s»" % з.get("що", "?") for з in не_програмою))
except FileNotFoundError:
    рядки.append("до відома · чинних дозволів Власника на зміну програми чи бази: 0")
except Exception as п:
    рядок(False, "файл дозволів не читається: %s" % п)

print("\n".join(рядки))
print("\nпідсумок: %s" % ("усе гаразд" if not зле else "НЕ ГАРАЗД у %d пунктах" % зле))
sys.exit(1 if зле else 0)
