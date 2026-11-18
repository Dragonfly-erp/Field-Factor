# -*- coding: utf-8 -*-
"""Запобіжник FieldFactor (DEC-334, ПВ-1028). Викликається програмою Claude перед діями, а не виконавцем.

Що робить (подія → дія):
  PreToolUse Write/Edit/NotebookEdit — зупиняє зміну файлів у app/ і робота/_база_знань/ без чинного дозволу Власника;
  PreToolUse Bash/PowerShell — зупиняє git push, git stash, перемикання гілок, скидання й очищення робочої копії,
      рекурсивне видалення тек, запис у базу знань (крім слів Власника), злиття без дозволу;
      перед git commit запускає сторожу перевірки/дані_в_git.py — червона → коміту немає;
  SessionStart / UserPromptSubmit / PreCompact — нагадування про дисципліну сесій, хендоф і стартер.

Дозвіл Власника — файл .claude/дозвіл_власника.json (зразок — .claude/hooks/ЩО_ТУТ.md). Створюється лише після
його слова «можна», з цитатою; діє не довше 7 днів.

Власна помилка запобіжника роботу не зупиняє (код 0, рядок у stderr)."""
import datetime
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile

КОРІНЬ = os.environ.get("FF_GUARD_TEST_ROOT") or "C:/WORK D/FieldFactor"  # змінна — лише для tests/check_guard.py
ДОЗВІЛ = КОРІНЬ + "/.claude/дозвіл_власника.json"
ПІД_ЗАХИСТОМ = ("app/", "робота/_база_знань/")
ПОРОГИ_ТОКЕНІВ = (150_000, 400_000, 700_000)
МАКС_ДНІВ_ДОЗВОЛУ = 7

РОЗДІЛЬНИК = r"(?:&&|\|\||[;|\n&])"
# git лише на місці команди (початок, після роздільника чи присвоєнь оточення) — згадка «git push» у тексті не рахується
GIT = re.compile(r"(?:^|&&|\|\||[;|\n(&]|\$\()\s*(?:[A-Za-z_][A-Za-z0-9_]*=(?:\"[^\"]*\"|'[^']*'|\S*)\s+)*(?:sudo\s+)?"
                 r"(?:\"[^\"]*[/\\])?git(?:\.exe)?\"?((?:\s+(?:-[cC]\s+(?:\"[^\"]*\"|'[^']*'|\S+)|--[\w-]+(?:=\S+)?))*)\s+([a-z][\w-]*)([^;|&\n]*)")
ТИМЧАСОВЕ = re.compile(r"(?i)(^|[\s\"'=])(/tmp/|\$TMP|\$TEMP|\$env:TEMP|[a-z]:[/\\]users[/\\][^/\\]+[/\\]appdata[/\\]local[/\\]temp[/\\]|/c/users/[^/]+/appdata/local/temp/)")


def норм(шлях, cwd=None):
    ш = (шлях or "").replace("\\", "/")
    м = re.match(r"^/([a-zA-Z])/(.*)$", ш)
    if м:
        ш = м.group(1) + ":/" + м.group(2)
    if not re.match(r"^[a-zA-Z]:/", ш):
        ш = ((cwd or КОРІНЬ).replace("\\", "/").rstrip("/") + "/" + ш)
    частини = []
    for ч in ш.split("/"):
        if ч == "..":
            if частини:
                частини.pop()
        elif ч not in (".", ""):
            частини.append(ч)
    return "/".join(частини)


def відносний(шлях, cwd=None):
    """Шлях відносно кореня проєкту (None — поза проєктом); робочі дерева агентів прирівнюються до кореня."""
    ш = норм(шлях, cwd)
    if not ш.lower().startswith(КОРІНЬ.lower() + "/"):
        return None
    в = ш[len(КОРІНЬ) + 1:]
    return re.sub(r"^\.claude/worktrees/[^/]+/", "", в)


def чинні_дозволи():
    try:
        with open(ДОЗВІЛ, encoding="utf-8") as ф:
            д = json.load(ф)
    except Exception:
        return []
    сьогодні = datetime.date.today()
    чинні = []
    for з in д.get("дозволи", []):
        try:
            від = datetime.date.fromisoformat(з["дата"])
            до = datetime.date.fromisoformat(з["діє_до"])
        except Exception:
            continue
        if not str(з.get("слово_власника", "")).strip():
            continue
        if від <= сьогодні <= до and (до - від).days <= МАКС_ДНІВ_ДОЗВОЛУ:
            чинні.append(з)
    return чинні


def дозволено_шлях(в):
    for з in чинні_дозволи():
        for п in з.get("шляхи", []):
            п = п.replace("\\", "/").lstrip("./")
            if п and (в == п or в.startswith(п.rstrip("/") + "/")):
                return True
    return False


def дозволено_злиття():
    return any(з.get("злиття") for з in чинні_дозволи())


ЯК_ДОЗВІЛ = ("Дозвіл — запис у .claude/дозвіл_власника.json (дата, діє_до, шляхи, що, слово_власника — його цитата); "
             "створюється лише після слова Власника «можна» на саме цю роботу. Немає слова — зупинись і спитай його "
             "трьома рядками: що побачить · звідки вигляд · що не чіпаю.")


def відмова(причина):
    вихід = {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                    "permissionDecisionReason": "ЗАПОБІЖНИК FieldFactor: " + причина}}
    sys.stdout.buffer.write(json.dumps(вихід, ensure_ascii=True).encode("ascii"))
    sys.exit(0)


def контекст(подія, текст):
    вихід = {"hookSpecificOutput": {"hookEventName": подія, "additionalContext": текст}}
    sys.stdout.buffer.write(json.dumps(вихід, ensure_ascii=True).encode("ascii"))
    sys.exit(0)


# ---------- зміна файлів ----------

def перевірити_файл(вхід):
    ті = вхід.get("tool_input") or {}
    шлях = ті.get("file_path") or ті.get("notebook_path") or ""
    в = відносний(шлях, вхід.get("cwd"))
    if в is None:
        return
    if any(в.startswith(п) for п in ПІД_ЗАХИСТОМ) and not дозволено_шлях(в):
        відмова("файл «%s» — у програмі (app/) або в базі знань; без слова Власника «можна» їх не міняємо "
                "(домовленість, DEC-229). %s" % (в, ЯК_ДОЗВІЛ))


# ---------- команди ----------

def у_робочому_дереві(cwd, опції):
    return "/.claude/worktrees/" in (cwd or "").replace("\\", "/") and "-C" not in опції


def лише_тимчасове_rm(частина):
    try:
        слова = shlex.split(частина, posix=True)
    except ValueError:
        return False
    цілі = [с for с in слова[1:] if not с.startswith("-")]
    return bool(цілі) and all(ТИМЧАСОВЕ.search(" " + ц) and "work d" not in ц.lower() for ц in цілі)


def перевірити_видалення(команда):
    чому = ("рекурсивне видалення тек у робочій копії заборонене: у проєкті є перехідники на робота/ і runtime/ "
            "(видалення йде крізь них у справжні дані), поруч працюють інші сесії, а правило проєкту — нічого не "
            "видаляти, замінене — в архів (git mv). Тимчасові теки поза проєктом видаляти можна.")
    for м in re.finditer(r"(?:^|%s)\s*(?:sudo\s+)?(rm\s+[^;|&\n]*)" % РОЗДІЛЬНИК, команда):
        частина = м.group(1)
        if re.search(r"\s-(?:[a-zA-Z]*[rR][a-zA-Z]*|-recursive)\b", частина) and not лише_тимчасове_rm(частина):
            відмова(чому)
    інше = (r"(?i)\b(remove-item|ri|rm|del|erase|rd|rmdir)\b[^;|\n]*\s-recurse\b", r"(?i)\b(rmdir|rd)\s+/s\b",
            r"shutil\s*\.\s*rmtree", r"(?i)\brimraf\b", r"(?i)\bgit(?:\.exe)?\s+rm\s+[^;|&\n]*-r\b")
    for зразок in інше:
        м = re.search(зразок, команда)
        if м:
            шматок = команда[max(0, м.start() - 200): м.end() + 300]
            if ТИМЧАСОВЕ.search(шматок) and "work d" not in шматок.lower():
                continue
            відмова(чому)


def сторожа_перед_комітом(cwd):
    верх = КОРІНЬ
    ш = (cwd or "").replace("\\", "/")
    м = re.match(r"(?i)^(.*/\.claude/worktrees/[^/]+)", ш)
    if м and os.path.exists(м.group(1) + "/перевірки/дані_в_git.py"):
        верх = м.group(1)
    сер = dict(os.environ)
    сер["FF_PRIVATE_ROOT"] = КОРІНЬ + "/робота"
    сер["PATH"] = КОРІНЬ.replace("/", os.sep) + os.sep + "runtime" + os.pathsep + сер.get("PATH", "")
    сер["PYTHONIOENCODING"] = "utf-8"
    try:
        р = subprocess.run([КОРІНЬ + "/runtime/python.exe", "-X", "utf8", "перевірки/дані_в_git.py"], cwd=верх, env=сер,
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=150)
    except subprocess.TimeoutExpired:
        відмова("сторожа даних (перевірки/дані_в_git.py) не встигла за 150 с — коміт не йде; запусти її вручну й розберись.")
    if р.returncode != 0:
        хвіст = "\n".join(((р.stdout or "") + "\n" + (р.stderr or "")).strip().splitlines()[-25:])
        відмова("сторожа даних червона (код %s) — коміт не йде, доки в файлах є дані господарств "
                "(коди полів, назви) поза дозволеним переліком. Виправ файли, не обходь.\n%s" % (р.returncode, хвіст))


def перевірити_команду(вхід):
    команда = (вхід.get("tool_input") or {}).get("command") or ""
    cwd = вхід.get("cwd") or КОРІНЬ
    if not команда.strip():
        return
    коміт = False
    for м in GIT.finditer(команда):
        опції, дія, решта = м.group(1) or "", м.group(2), м.group(3) or ""
        дерево = у_робочому_дереві(cwd, опції)
        if дія == "push":
            відмова("git push заборонено: на сервер GitHub нічого не відправляємо, копії — лише на Google Диск "
                    "(слово Власника 18.11, ПВ-1029). Відправити може тільки сам Власник.")
        if дія == "stash" and not re.match(r"\s+(list|show)\b", решта):
            відмова("git stash заборонено: схованка спільна для всіх сесій і робочих дерев, чужі незбережені зміни "
                    "зникають з теки. Комітити лише свої файли: git commit --only <шляхи>.")
        if re.search(r"--autostash\b", решта):
            відмова("--autostash заборонено з тієї ж причини, що й git stash: ховає чужі незбережені зміни.")
        if дія == "switch" and not дерево:
            відмова("перемикання гілок у спільній теці заборонено: тут одночасно працюють кілька сесій, усі на main. "
                    "Окрема гілка — лише в окремому робочому дереві (git worktree add).")
        if дія == "checkout" and not дерево:
            слова = решта.split()
            if "--" in слова:
                шляхи = слова[слова.index("--") + 1:]
                if not шляхи or any(ш in (".", "./", "*", ":/") for ш in шляхи):
                    відмова("git checkout -- <уся тека> стирає всі незбережені зміни, зокрема чужих сесій. "
                            "Повертати можна лише названі свої файли.")
            else:
                відмова("перемикання гілок (git checkout <гілка>) у спільній теці заборонено: тут одночасно працюють "
                        "кілька сесій, усі на main. Повернути файл: git checkout -- <шлях>; окрема гілка — лише в "
                        "окремому робочому дереві.")
        if дія == "restore" and not дерево and re.search(r"(^|\s)(\.|\./|\*|:/)(\s|$)", решта):
            відмова("git restore на всю теку стирає незбережені зміни всіх сесій. Лише названі свої файли.")
        if дія == "reset" and not дерево and re.search(r"--(hard|merge|keep)\b", решта):
            відмова("git reset --hard у спільній теці стирає незбережені зміни всіх сесій. Заборонено.")
        if дія == "clean" and not дерево and re.search(r"\s-[a-zA-Z]*f", решта) and not re.search(r"\s-[a-zA-Z]*n|--dry-run", решта):
            відмова("git clean у спільній теці видаляє чужі нові файли. Заборонено.")
        if дія in ("merge", "cherry-pick", "rebase", "am", "apply") and not дерево \
                and not re.search(r"--(abort|continue|quit|skip|check|stat)\b", решта) and not дозволено_злиття():
            відмова("злиття й перенесення змін у main — лише після слова Власника «можна» (домовленість, DEC-229). "
                    "У дозволі має стояти \"злиття\": true. " + ЯК_ДОЗВІЛ)
        if дія == "commit":
            коміт = True
            if re.search(r"--no-verify\b|\s-[a-zA-Z]*n[a-zA-Z]*\b", " " + решта.split(" -m")[0]):
                відмова("коміт в обхід перевірок (--no-verify) — рішення Власника, не виконавця.")

    перевірити_видалення(команда)

    # запис у базу знань механізмом сховища: слова Власника — без зупинки, решта — з дозволом
    if "імпорт_довідника.py" in команда and "--записати" in команда:
        м = re.search(r"--довідник[\s=]+[\"']?([^\s\"']+)", команда)
        if not (м and м.group(1) == "рішення_власника") and not дозволено_шлях("робота/_база_знань/знання.sqlite"):
            відмова("запис у базу знань (довідник «%s») — лише після слова Власника «можна». Без зупинки проходять "
                    "тільки записи його слів (--довідник рішення_власника). %s" % (м.group(1) if м else "?", ЯК_ДОЗВІЛ))

    # запис у app/ чи в базу знань командою оболонки (перенаправлення, копіювання, правка на місці)
    for м in re.finditer(r"(?i)(?:>>?|\btee\b|\bsed\s+-i|\bcp\b|\bmv\b|\bcopy-item\b|\bmove-item\b|\bset-content\b|"
                         r"\badd-content\b|\bout-file\b|\bnew-item\b|\brobocopy\b|\bxcopy\b)([^;|&\n]*)", команда):
        цілі = re.findall(r"\"([^\"]+)\"|'([^']+)'|([^\s\"'<>]+)", м.group(1))
        цілі = [а or б or в_ for а, б, в_ in цілі if not (а or б or в_).startswith(("-", "/MIR", "/E", "/XD", "/XF"))]
        if re.match(r"(?i)\s*(cp|copy-item|robocopy|xcopy)\b", м.group(0)) and цілі:
            цілі = цілі[-1:]  # копіювання: важить лише куди; копія З бази чи з app/ у свою теку — дозволена
        for ц in цілі:
            if not re.search(r"(^|[/\\])(app|_база_знань)([/\\]|$)", ц):
                continue
            в = відносний(ц.rstrip("/\\") + "/" if re.search(r"(^|[/\\])(app|_база_знань)$", ц) else ц, cwd)
            if в and any(в.startswith(п) for п in ПІД_ЗАХИСТОМ) and not дозволено_шлях(в):
                відмова("команда пише у «%s» — це програма (app/) або база знань; без слова Власника «можна» їх не "
                        "міняємо. %s" % (в, ЯК_ДОЗВІЛ))

    if коміт:
        сторожа_перед_комітом(cwd)


# ---------- сторож після команди: що змінилось у програмі й базі насправді ----------
# Команда може змінити app/ чи базу зсередини власного скрипта — перед виконанням цього не видно.
# Тому до команди знімаємо стан, після — порівнюємо; зміну без дозволу одразу називаємо виконавцеві.

БАЗА = КОРІНЬ + "/робота/_база_знань/знання.sqlite"
СЛОВА_ВЛАСНИКА = ("запис_слова_власника.py", "рішення_власника", "записи_слова")


def стан_під_захистом():
    try:
        р = subprocess.run(["git", "-C", КОРІНЬ, "status", "--porcelain", "--", "app"], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=15)
        програма = {}
        for рядок in (р.stdout or "").splitlines():
            шлях = рядок[3:].strip().strip('"')
            повний = КОРІНЬ + "/" + шлях.split(" -> ")[-1]
            try:
                с = os.stat(повний)
                програма[рядок] = [с.st_mtime_ns, с.st_size]
            except OSError:
                програма[рядок] = None
    except Exception:
        програма = None
    try:
        с = os.stat(БАЗА)
        база = [с.st_mtime_ns, с.st_size]
    except OSError:
        база = None
    return {"програма": програма, "база": база}


def _файл_знімка(вхід):
    ключ = re.sub(r"\W", "", str(вхід.get("tool_use_id") or вхід.get("session_id") or "x"))[:60]
    return os.path.join(tempfile.gettempdir(), "ff_guard_stan_%s.json" % ключ)


def зняти_стан(вхід):
    try:
        with open(_файл_знімка(вхід), "w", encoding="utf-8") as ф:
            json.dump(стан_під_захистом(), ф)
    except Exception:
        pass


def звірити_стан(вхід):
    шлях = _файл_знімка(вхід)
    try:
        with open(шлях, encoding="utf-8") as ф:
            було = json.load(ф)
        os.remove(шлях)
    except Exception:
        return
    стало = стан_під_захистом()
    команда = (вхід.get("tool_input") or {}).get("command") or ""
    знахідки = []
    if було.get("програма") is not None and стало.get("програма") is not None:
        змінені = [р for р, с in стало["програма"].items() if було["програма"].get(р, "нема") != с]
        змінені += [р + " (повернуто до збереженого)" for р in було["програма"] if р not in стало["програма"]]
        без_дозволу = [р for р in змінені if not дозволено_шлях(р[3:].strip().strip('"').split(" -> ")[-1])]
        if без_дозволу:
            знахідки.append("під час цієї команди змінились файли програми (app/) без дозволу Власника: %s"
                            % "; ".join(без_дозволу[:12]))
    if було.get("база") != стало.get("база") and not any(с in команда for с in СЛОВА_ВЛАСНИКА) \
            and not дозволено_шлях("робота/_база_знань/знання.sqlite"):
        знахідки.append("під час цієї команди змінилась база знань (робота/_база_знань/знання.sqlite), а команда — не запис "
                        "слова Власника")
    if знахідки:
        вихід = {"decision": "block", "reason": (
            "ЗАПОБІЖНИК FieldFactor (після команди): " + "; ".join(знахідки) + ". Якщо це зробила твоя команда — зупинись, "
            "нічого не коміть, поверни файли програми до збереженого стану (git checkout -- <ці файли>) або скажи Власникові, "
            "що саме змінено й чому, і чекай його «можна». Якщо це могла зробити інша сесія, що працює поруч (вона записувала "
            "слово Власника чи має дозвіл), — перевір і продовжуй. " + ЯК_ДОЗВІЛ)}
        sys.stdout.buffer.write(json.dumps(вихід, ensure_ascii=True).encode("ascii"))
        sys.exit(0)


# ---------- нагадування ----------

НАГАДУВАННЯ_ПОЧАТОК = (
    "Нагадування запобіжника FieldFactor (DEC-334). Дисципліна сесій — обовʼязок виконавця (ПВ-1027): першим рядком "
    "першої відповіді скажи Власникові імперативно «У цій сесії вирішуємо лише: …»; задача виходить за ці межі або "
    "вікно заповнене на 80–85 % — прямо скажи «потрібна нова сесія» й подай хендоф; одну розмову цілий день не вести. "
    "Автоматично зупиняється: зміна app/ і бази знань без дозволу Власника; git push, stash, перемикання гілок, "
    "рекурсивне видалення тек; коміт при червоній сторожі даних. Зупинку не обходити іншим способом — питати Власника.")

НАГАДУВАННЯ_ХЕНДОФ = (
    "Перед завершенням сесії або стисненням розмови: онови чинний хендоф і СТАРТЕР.md (що зроблено, що ні, що "
    "наступне, останні номери DEC, ПВ і партії), допиши ЩО_ТУТ.md своїх тек, закоміть лише свої файли "
    "(git commit --only <шляхи>). Готова команда — /peredaty-sesiyu.")


def токени_розмови(шлях):
    try:
        розмір = os.path.getsize(шлях)
        with open(шлях, "rb") as ф:
            ф.seek(max(0, розмір - 400_000))
            хвіст = ф.read().decode("utf-8", "replace")
    except Exception:
        return 0
    знайдені = re.findall(r'"usage":\{"input_tokens":(\d+),"cache_creation_input_tokens":(\d+),"cache_read_input_tokens":(\d+)', хвіст)
    if not знайдені:
        return 0
    return sum(int(x) for x in знайдені[-1])


def нагадати_про_розмір(вхід):
    т = токени_розмови(вхід.get("transcript_path") or "")
    if not т:
        return
    поріг = max([п for п in ПОРОГИ_ТОКЕНІВ if т >= п], default=0)
    if not поріг:
        return
    позначка = os.path.join(tempfile.gettempdir(), "ff_guard_%s_%s" % (re.sub(r"\W", "", str(вхід.get("session_id", "")))[:40], поріг))
    if os.path.exists(позначка):
        return
    try:
        open(позначка, "w").close()
    except Exception:
        pass
    контекст("UserPromptSubmit",
             "Нагадування запобіжника FieldFactor: у цій розмові вже близько %d тис. токенів. Якщо це 80 %% вікна цієї "
             "сесії або більше, чи задача вийшла за заявлені межі, — у цій же відповіді прямо скажи Власникові "
             "«потрібна нова сесія». %s" % (т // 1000, НАГАДУВАННЯ_ХЕНДОФ))


def головне():
    вхід = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace") or "{}")
    подія = вхід.get("hook_event_name") or ""
    інструмент = вхід.get("tool_name") or ""
    if подія == "PreToolUse":
        if інструмент in ("Write", "Edit", "NotebookEdit", "MultiEdit"):
            перевірити_файл(вхід)
        elif інструмент in ("Bash", "PowerShell"):
            перевірити_команду(вхід)
            зняти_стан(вхід)
    elif подія in ("PostToolUse", "PostToolUseFailure"):
        if інструмент in ("Bash", "PowerShell"):
            звірити_стан(вхід)
    elif подія == "SessionStart":
        if вхід.get("source") == "compact":
            контекст("SessionStart", "Розмову щойно стиснуто. Перевір, чи хендоф і СТАРТЕР.md відповідають зробленому; "
                                     "якщо ні — онови зараз. " + НАГАДУВАННЯ_ХЕНДОФ)
        контекст("SessionStart", НАГАДУВАННЯ_ПОЧАТОК)
    elif подія == "UserPromptSubmit":
        нагадати_про_розмір(вхід)
    elif подія == "PreCompact":
        sys.stdout.buffer.write(("У підсумку обовʼязково збережи: що вирішує ця сесія (одним рядком); останні номери DEC, "
                                 "ПВ і партії; які файли змінено й не закомічено; чи оновлено хендоф і СТАРТЕР.md; "
                                 "відкриті питання Власникові.").encode("utf-8"))


if __name__ == "__main__":
    try:
        головне()
    except SystemExit:
        raise
    except Exception as помилка:  # власна помилка запобіжника роботу не зупиняє
        sys.stderr.write("guard.py: %s: %s\n" % (type(помилка).__name__, помилка))
        sys.exit(0)
