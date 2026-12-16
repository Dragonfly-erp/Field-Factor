# -*- coding: utf-8 -*-
"""Запобіжник FieldFactor (DEC-334, ПВ-1028; редакція 2 — 19.11.2026, за незалежним розбором 18.11).
Викликається програмою Claude перед діями й після них, а не виконавцем.

Що робить (подія → дія):
  PreToolUse Write/Edit/NotebookEdit — зупиняє зміну файлів у app/ і робота/_база_знань/ без чинного дозволу Власника,
      а також зміну самого запобіжника, його налаштувань і файла дозволу;
  PreToolUse Bash/PowerShell — розбирає команду на прості частини (умови, цикли, дужки, підстановки, bash -c, cmd /c,
      powershell -Command, find -exec, xargs), веде робочу теку за cd і зупиняє: відправку (git push, gh), схованку,
      перемикання гілок, скидання й очищення спільної теки, злиття без дозволу, рекурсивне видалення поза тимчасовими
      теками, запис у програму, базу знань і власні файли запобіжника; перед git commit запускає сторожу даних;
  PostToolUse — звіряє, що насправді змінилось у програмі, базі й налаштуваннях під час команди й між командами;
  UserPromptSubmit — записує дозвіл із повідомлення Власника «Дозвіл Власника: …»; нагадує про розмір розмови;
  SessionStart / PreCompact — нагадування про дисципліну сесій, хендоф і стартер.

Правила git діють лише на сховище проєкту та його робочі дерева (визначається запитом до git, де він справді
працює); чужі сховища й тимчасові теки поза проєктом — вільні. Згадка стережених слів у тексті, пошуку, heredoc чи
повідомленні коміту — не зупинка: дивимось лише на те, що справді буде виконано.

Власна помилка запобіжника зупиняє лише ризикову на вигляд команду; решту пропускає (код 0, рядок у stderr)."""
import datetime
import glob
import hashlib
import json
import os
import posixpath
import re
import subprocess
import sys
import tempfile
import time


def _дійсний(шлях):
    """Справжній шлях: довгі імена, перехідники, регістр наявних частин; прямі риски."""
    try:
        if str(шлях).replace("\\", "/").startswith("//"):
            return str(шлях).replace("\\", "/").rstrip("/")     # мережевий шлях: на диск не ходимо (зависає)
        return os.path.realpath(шлях).replace("\\", "/").rstrip("/")
    except Exception:
        return str(шлях).replace("\\", "/").rstrip("/")


КОРІНЬ = (os.environ.get("FF_GUARD_TEST_ROOT") or "C:/WORK D/FieldFactor").replace("\\", "/").rstrip("/")  # змінна — лише для tests/check_guard.py
КОРІНЬ_Д = _дійсний(КОРІНЬ)
GIT_ПРОЄКТУ = _дійсний(КОРІНЬ + "/.git")
ФАЙЛ_ДОЗВОЛУ = ".claude/дозвіл_власника.json"
ДОЗВІЛ = КОРІНЬ + "/" + ФАЙЛ_ДОЗВОЛУ
ЗОНИ = ("app", "робота/_база_знань")
СВОЇ = (".claude/hooks/guard.py", ".claude/settings.json", ".claude/settings.local.json", "перевірки/дані_в_git.py",
        ".git/config", ".git/hooks")
СЛУЖБОВА = ".git/ff_guard"      # відбиток дозволу й «дозвіл чекає» — поза тимчасовою текою, виконавцеві не писати
НІКОЛИ = (ФАЙЛ_ДОЗВОЛУ, СЛУЖБОВА)
ТЕКА_БАЗИ = КОРІНЬ + "/робота/_база_знань"
ПОРОГИ_ТОКЕНІВ = (150_000, 400_000, 700_000)
МАКС_ДНІВ_ДОЗВОЛУ = 7
МАКС_ДНІВ_ДОЗВОЛУ_ПРОГРАМИ = 365      # слово Власника 21.11: «дозвіл на програму лишити на всю програму» (з нагадуванням перед кінцем)
ТИМЧ = _дійсний(tempfile.gettempdir())
ТИМЧАСОВІ = (ТИМЧ, "C:/Temp", "C:/tmp", "C:/Windows/Temp")
ДІМ = _дійсний(os.path.expanduser("~"))
НЕВІДОМЕ = "\x00"   # позначка в слові: тут було те, чого до виконання не видно (змінна, підстановка)
ПОЧАТОК = time.time()


def _у(шлях, корінь):
    а, б = шлях.casefold(), корінь.casefold().rstrip("/")
    return а == б or а.startswith(б + "/")


# ---------- відповіді програмі ----------

ДО_ВІДОМА = []   # текст для виконавця, який треба донести разом із відповіддю на цю дію


def відмова(причина):
    вихід = {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                    "permissionDecisionReason": "ЗАПОБІЖНИК FieldFactor: " + причина
                                    + "".join("\n\n" + т for т in ДО_ВІДОМА)}}
    sys.stdout.buffer.write(json.dumps(вихід, ensure_ascii=True).encode("ascii"))
    sys.exit(0)


def контекст(подія, текст):
    вихід = {"hookSpecificOutput": {"hookEventName": подія, "additionalContext": текст}}
    sys.stdout.buffer.write(json.dumps(вихід, ensure_ascii=True).encode("ascii"))
    sys.exit(0)


# ---------- шляхи ----------

def розвʼязати(слово, cwd, діалект="bash"):
    """Повний шлях за словом команди й робочою текою; None — до виконання невідомий."""
    if слово is None or НЕВІДОМЕ in слово or слово == "":
        return None
    ш = слово.replace("\\", "/")
    ш = re.sub(r"(?i)::\$DATA$", "", ш)
    ш = "/".join(ч if ч in (".", "..") else (ч.rstrip(". ") or ч) for ч in ш.split("/"))   # Windows відкидає крапки й пробіли в кінці назв
    if ш == "~" or ш.startswith("~/"):
        ш = ДІМ + ш[1:]
    м = re.match(r"(?i)^//(?:localhost|127\.0\.0\.1|\.|\?)/([a-z])[$:](/.*)?$", ш)
    if м:
        ш = м.group(1).upper() + ":" + (м.group(2) or "/")
    м = re.match(r"(?i)^(?:/proc)?/cygdrive/([a-z])(/.*)?$", ш)
    if м:
        ш = м.group(1).upper() + ":" + (м.group(2) or "/")
    if re.match(r"^[A-Za-z]:", ш):
        if len(ш) == 2:
            ш += "/"
        elif ш[2] != "/":      # «C:тека» — відносно робочої теки на цьому диску
            ш = (cwd.rstrip("/") + "/" + ш[2:]) if cwd and cwd[:2].casefold() == ш[:2].casefold() else ш[:2] + "/" + ш[2:]
    elif ш.startswith("//"):
        pass
    elif ш.startswith("/"):
        if діалект == "bash":
            ш = posixpath.normpath(ш)
            м = re.match(r"^/([A-Za-z])(/.*)?$", ш)
            if м:
                ш = м.group(1).upper() + ":" + (м.group(2) or "/")
            elif ш == "/tmp" or ш.startswith("/tmp/"):
                ш = ТИМЧ + ш[4:]
            elif ш.startswith(("/dev/", "/proc/")):
                return ш
            else:
                return "MSYS:" + ш
        else:
            ш = ((cwd or "C:")[:2] if re.match(r"^[A-Za-z]:", cwd or "") else "C:") + ш
    else:
        if cwd is None:
            return None
        if cwd.startswith(("MSYS:", "/dev/", "/proc/")):
            return cwd.rstrip("/") + "/" + ш
        ш = cwd.rstrip("/") + "/" + ш
    ш = posixpath.normpath(ш)
    if ш.startswith("//"):
        return ш
    return _дійсний(ш)


_інші_дерева = None


def дерева_проєкту():
    """Робочі дерева сховища проєкту (крім спільної теки) — з .git/worktrees, без запуску git."""
    global _інші_дерева
    if _інші_дерева is None:
        _інші_дерева = []
        for ф in glob.glob(glob.escape(GIT_ПРОЄКТУ) + "/worktrees/*/gitdir"):
            try:
                with open(ф, encoding="utf-8", errors="replace") as х:
                    д = _дійсний(os.path.dirname(х.read().strip()))
                if os.path.isdir(д):
                    _інші_дерева.append(д)
            except Exception:
                pass
    return _інші_дерева


def зона(абс):
    """Шлях відносно кореня проєкту чи його робочого дерева; None — поза проєктом."""
    if абс is None or абс.startswith(("MSYS:", "/dev/", "/proc/", "//")):
        return None
    if _у(абс, GIT_ПРОЄКТУ):
        return ".git" + абс[len(GIT_ПРОЄКТУ):]
    if _у(абс, КОРІНЬ_Д):
        в = абс[len(КОРІНЬ_Д) + 1:]
        return re.sub(r"(?i)^\.claude/worktrees/[^/]+(/|$)", "", в)
    for д in дерева_проєкту():
        if _у(абс, д):
            return абс[len(д) + 1:]
    return None


def тимчасове(абс):
    return абс is not None and зона(абс) is None and any(_у(абс, т) and абс.casefold() != т.casefold() for т in ТИМЧАСОВІ)


def захищене(в, з_предками=False):
    """Назва стереженого місця, до якого належить шлях (відносний), або None."""
    import fnmatch
    к = в.casefold().rstrip("/")
    шаблон = к.split("/") if re.search(r"[*?\[{]", к) else None
    for з in НІКОЛИ + СВОЇ + ЗОНИ:
        зк = з.casefold()
        if к == зк or к.startswith(зк + "/"):
            return з
        if шаблон is not None:
            частини = зк.split("/")
            спільне = min(len(шаблон), len(частини))
            try:
                збіг = all(fnmatch.fnmatchcase(частини[i], re.sub(r"\{[^}]*\}", "*", шаблон[i])) for i in range(спільне))
            except Exception:
                збіг = True
            if збіг and (len(шаблон) >= len(частини) or з_предками):
                return з
        if з_предками and (к == "" or зк.startswith(к + "/")):
            return з
    return None


# ---------- дозвіл Власника ----------

def чинні_дозволи():
    try:
        with open(ДОЗВІЛ, encoding="utf-8") as ф:
            д = json.load(ф)
    except Exception:
        return []
    if _відбиток(ДОЗВІЛ) != _прочитати(_службовий("dozvil_sha")):
        return []       # файл дозволу записала не програма з повідомлення Власника — не діє
    сьогодні = datetime.date.today()
    чинні = []
    for з in д.get("дозволи", []) if isinstance(д, dict) else []:
        try:
            від = datetime.date.fromisoformat(з["дата"])
            до = datetime.date.fromisoformat(з["діє_до"])
        except Exception:
            continue
        if not str(з.get("слово_власника", "")).strip():
            continue
        межа = МАКС_ДНІВ_ДОЗВОЛУ_ПРОГРАМИ if (set(з.get("шляхи") or []) == {"app/"} and not з.get("злиття")) else МАКС_ДНІВ_ДОЗВОЛУ
        if від <= сьогодні <= до and (до - від).days <= межа:
            чинні.append(з)
    return чинні


def дозволено_шлях(в):
    к = в.replace("\\", "/").casefold().rstrip("/")
    for з in чинні_дозволи():
        for п in з.get("шляхи", []) or []:
            п = str(п).replace("\\", "/").lstrip("./") if not str(п).startswith(".claude") else str(п).replace("\\", "/")
            п = п.casefold().rstrip("/")
            if п and (к == п or к.startswith(п + "/")):
                return True
    return False


def дозволено_злиття():
    return any(з.get("злиття") for з in чинні_дозволи())


ЯК_ДОЗВІЛ = ("Дозвіл дає лише сам Власник: повідомленням у розмові, яке починається словами «Дозвіл Власника:» і "
             "називає, на що — програма, база знань, злиття чи запобіжник — і до якого дня (не довше 7 днів); програма "
             "записує його сама. Виконавець файла дозволу не створює й не змінює. Немає такого слова — зупинись і спитай "
             "Власника трьома рядками: що побачить · звідки вигляд · що не чіпаю.")


def перевірити_запис(абс, з_предками=False):
    """Зупиняє, якщо шлях — у стереженому місці, а чинного дозволу на нього немає."""
    в = зона(абс)
    if в is None:
        return
    з = захищене(в, з_предками)
    if з is None:
        return
    if з in НІКОЛИ:
        відмова("файл дозволу Власника (%s) і службові файли запобіжника виконавець не створює й не змінює. %s" % (ФАЙЛ_ДОЗВОЛУ, ЯК_ДОЗВІЛ))
    ціле = в if (в.casefold().rstrip("/") + "/").startswith(з.casefold() + "/") and not re.search(r"[*?\[{]", в) else з
    if дозволено_шлях(ціле):
        return
    if з in СВОЇ:
        відмова("«%s» — сам запобіжник, його налаштування, сторожа даних або налаштування git; змінювати їх можна лише з дозволом Власника на "
                "«запобіжник». %s" % (в or з, ЯК_ДОЗВІЛ))
    відмова("«%s» — це програма (app/) або база знань; без слова Власника «можна» їх не міняємо (домовленість, "
            "DEC-229). %s" % (в or з, ЯК_ДОЗВІЛ))


def перевірити_файл(вхід):
    ті = вхід.get("tool_input") or {}
    шлях = ті.get("file_path") or ті.get("notebook_path") or ""
    if not шлях or not isinstance(шлях, str):
        return
    cwd = _дійсний(вхід.get("cwd") or КОРІНЬ)
    перевірити_запис(розвʼязати(str(шлях), cwd, "ps"))


# ---------- розбір команди bash на прості частини ----------
# Слово — список частин: ("л", текст) дослівно · ("з", назва) змінна · ("п", текст) вкладена команда · ("?", "") невідоме.

def _парна_дужка(т, i):
    глибина, n = 1, len(т)
    while i < n:
        с = т[i]
        if с == "\\":
            i += 2
            continue
        if с == "<" and т.startswith("<<", i) and not т.startswith("<<<", i):   # heredoc: тіло — не код, лапки в ньому не рахуються
            м = re.compile(r"<<-?[ \t]*(['\"]?)([A-Za-z_]\w*)\1").match(т, i)
            к = т.find("\n", м.end()) if м else -1
            кінець = re.compile(r"^[ \t]*" + re.escape(м.group(2)) + r"[ \t]*\r?$", re.M).search(т, к + 1) if к >= 0 else None
            if кінець:
                i = кінець.end()
                continue
        if с == "'":
            j = т.find("'", i + 1)
            i = (j if j >= 0 else n) + 1
            continue
        if с == '"':
            i = _кінець_подвійних(т, i + 1) + 1
            continue
        if с == "(":
            глибина += 1
        elif с == ")":
            глибина -= 1
            if глибина == 0:
                return i
        i += 1
    return n


def _кінець_подвійних(т, i):
    n = len(т)
    while i < n:
        if т[i] == "\\":
            i += 2
            continue
        if т[i] == '"':
            return i
        if т[i] == "$" and т[i + 1:i + 2] == "(":
            i = _парна_дужка(т, i + 2) + 1
            continue
        i += 1
    return n


def _долар(т, i, частини, буф):
    n = len(т)

    def злити():
        if буф:
            частини.append(("л", "".join(буф)))
            буф.clear()
    if т[i] == "`":
        j = i + 1
        while j < n and т[j] != "`":
            j += 2 if т[j] == "\\" else 1
        злити()
        частини.append(("п", т[i + 1:j]))
        return j + 1
    if т.startswith("$((", i):
        j = т.find("))", i)
        злити()
        частини.append(("?", ""))
        return j + 2 if j >= 0 else n
    if т.startswith("$(", i):
        к = _парна_дужка(т, i + 2)
        злити()
        частини.append(("п", т[i + 2:к]))
        return к + 1
    if т.startswith("${", i):
        j = т.find("}", i)
        вміст = т[i + 2:j] if j >= 0 else ""
        злити()
        частини.append(("з", вміст) if re.fullmatch(r"[A-Za-z_]\w*", вміст) else ("?", ""))
        return j + 1 if j >= 0 else n
    м = re.compile(r"\$([A-Za-z_]\w*)").match(т, i)
    if м:
        злити()
        частини.append(("з", м.group(1)))
        return м.end()
    if i + 1 < n and т[i + 1] in "0123456789@*#?!$-":
        злити()
        частини.append(("?", ""))
        return i + 2
    буф.append("$")
    return i + 1


def _слово_bash(т, i):
    частини, буф, n = [], [], len(т)
    while i < n:
        с = т[i]
        if с in " \t\r\n;|&()<>":
            if с in "<>" and т[i + 1:i + 2] == "(":   # підстановка процесу <(…)
                к = _парна_дужка(т, i + 2)
                if буф:
                    частини.append(("л", "".join(буф)))
                    буф = []
                частини.append(("п", т[i + 2:к]))
                частини.append(("?", ""))
                i = к + 1
                continue
            break
        if с == "\\":
            if i + 1 < n and т[i + 1] != "\n":
                буф.append(т[i + 1])
            i += 2
            continue
        if с == "'":
            j = т.find("'", i + 1)
            j = n if j < 0 else j
            буф.append(т[i + 1:j])
            i = j + 1
            continue
        if с == '"':
            i += 1
            while i < n and т[i] != '"':
                if т[i] == "\\" and i + 1 < n and т[i + 1] in '$`"\\\n':
                    if т[i + 1] != "\n":
                        буф.append(т[i + 1])
                    i += 2
                elif т[i] in "$`":
                    i = _долар(т, i, частини, буф)
                else:
                    буф.append(т[i])
                    i += 1
            i += 1
            continue
        if с == "$" and т[i + 1:i + 2] == "'":
            j = i + 2
            while j < n and т[j] != "'":
                j += 2 if т[j] == "\\" else 1
            буф.append(т[i + 2:j])
            i = j + 1
            continue
        if с in "$`":
            i = _долар(т, i, частини, буф)
            continue
        буф.append(с)
        i += 1
    if буф:
        частини.append(("л", "".join(буф)))
    return частини, i


_ПЕРЕНАПР = re.compile(r"(\d*)(&>>|&>|>>|>\||>&|<<<|<<-|<<|<&|<>|>|<)")
_ОПЕРАТОРИ = ("&&", "||", ";;", "|&", ";", "|", "&", "(", ")")


def скан_bash(т):
    """Текст → прості команди: {"слова", "перенапр": [(оп, слово)], "heredoc": [сховки], "після": оператор}."""
    токени, очікують, i, n = [], [], 0, len(т)
    while i < n:
        с = т[i]
        if с in " \t\r":
            i += 1
            continue
        if с == "\\" and т[i + 1:i + 2] == "\n":
            i += 2
            continue
        if с == "\n":
            токени.append(("о", "\n"))
            i += 1
            for розд, таб, сховок in очікують:
                рядки = []
                while i < n:
                    j = т.find("\n", i)
                    j = n if j < 0 else j
                    рядок = т[i:j]
                    i = j + 1
                    if (рядок.lstrip("\t") if таб else рядок).rstrip("\r") == розд:
                        break
                    рядки.append(рядок)
                сховок["тіло"] = "\n".join(рядки)
            очікують = []
            continue
        if с == "#":
            j = т.find("\n", i)
            i = n if j < 0 else j
            continue
        м = _ПЕРЕНАПР.match(т, i)
        if м and not (м.group(2) in ("<", ">") and not м.group(1) and т[м.end():м.end() + 1] == "("):
            оп = м.group(2)
            i = м.end()
            if оп in ("<<", "<<-"):
                while i < n and т[i] in " \t":
                    i += 1
                початок_розд = i
                частини, i = _слово_bash(т, i)
                розд = "".join(з for в, з in частини if в == "л")
                сховок = {"тіло": "", "лапки": bool(re.search(r"['\"\\]", т[початок_розд:i]))}
                очікують.append((розд, оп == "<<-", сховок))
                токени.append(("г", сховок))
            else:
                токени.append(("р", оп))
            continue
        for оп in _ОПЕРАТОРИ:
            if т.startswith(оп, i):
                токени.append(("о", оп))
                i += len(оп)
                break
        else:
            частини, j = _слово_bash(т, i)
            if j == i:      # символ, який не вдалося розібрати, — пропустити, щоб не зациклитись
                i += 1
                continue
            i = j
            токени.append(("с", частини))
    return _у_команди(токени)


def _у_команди(токени):
    команди = []
    пот = {"слова": [], "перенапр": [], "heredoc": [], "після": ""}
    чекає = None
    for вид, зн in токени:
        if вид == "с":
            if чекає:
                пот["перенапр"].append((чекає, зн))
                чекає = None
            else:
                пот["слова"].append(зн)
        elif вид == "р":
            чекає = зн
        elif вид == "г":
            пот["heredoc"].append(зн)
        else:
            пот["після"] = зн
            команди.append(пот)
            пот = {"слова": [], "перенапр": [], "heredoc": [], "після": ""}
    команди.append(пот)
    return команди


# ---------- стан обходу: робоча тека, змінні ----------

class Стан:
    def __init__(self, cwd, інструмент):
        self.cwds = [cwd]            # можливі робочі теки (cd у неіснуючу теку може не вдатись)
        self.змінні = {}
        self.створені = set()        # теки, створені раніше в цій самій команді
        self.нові_сховища = []       # git init / clone у цій команді — чужі сховища
        self.нові_дерева = []        # git worktree add у цій команді
        self.інструмент = інструмент
        self.фігурні = 0             # глибина { … } — там cd може бути тілом функції
        self.масово = False          # команда з find -exec / xargs: діє на ціле дерево
        self.труба_перед = None      # (слова, heredoc) попередньої команди, якщо вона подає вивід сюди
        self.рядок_сюди = None       # текст із <<<
        self.псевдоніми = {}         # git config alias.x … у цій самій команді
        self.додані = []             # git add … у цій самій команді

    def копія(self):
        н = Стан(None, self.інструмент)
        н.cwds, н.змінні, н.створені = list(self.cwds), dict(self.змінні), set(self.створені)
        н.нові_сховища, н.нові_дерева = self.нові_сховища, self.нові_дерева
        н.псевдоніми, н.додані, н.масово = self.псевдоніми, self.додані, self.масово
        return н


КОМІТИ = []          # (тека, верх, аргументи, додані) — перевірити після розбору всієї команди
ЗАПИС_СЛОВА = [False]  # чи є серед простих команд справжній запис слова Власника
ЗАПУСКИ = [0]          # скільки скриптів запускає команда (запис слова має бути єдиним)


def значення_змінної(назва, стан):
    if назва in стан.змінні:
        return стан.змінні[назва]
    к = назва.upper()
    if к == "PWD":
        return стан.cwds[0] if len(стан.cwds) == 1 and стан.cwds[0] else НЕВІДОМЕ
    if к in ("HOME", "USERPROFILE"):
        return ДІМ
    if к in ("TEMP", "TMP", "TMPDIR"):
        return ТИМЧ
    if к in ("LOCALAPPDATA", "APPDATA", "USERNAME", "USER", "SYSTEMROOT", "WINDIR", "PROGRAMFILES"):
        return os.environ.get(к) or НЕВІДОМЕ
    return НЕВІДОМЕ


def розкрити(частини, стан, глибина, діалект="bash"):
    вих = []
    for вид, зн in частини:
        if вид == "л":
            вих.append(зн)
        elif вид == "з":
            вих.append(значення_змінної(зн, стан))
        elif вид == "п":
            if діалект == "ps":
                обійти_ps(зн, стан.копія(), глибина + 1)
                вих.append(НЕВІДОМЕ)
                continue
            обійти_bash(зн, стан.копія(), глибина + 1)
            перше = зн.strip().split()
            назва = _назва(перше[0]) if перше else ""
            if назва == "mktemp":
                вих.append(ТИМЧ + "/tmp.ff_mktemp")
            elif назва == "pwd" and len(стан.cwds) == 1 and стан.cwds[0]:
                вих.append(стан.cwds[0])
            else:
                вих.append(НЕВІДОМЕ)
        else:
            вих.append(НЕВІДОМЕ)
    return "".join(вих)


def _назва(слово):
    н = слово.replace("\\", "/").rstrip("/").rsplit("/", 1)[-1].lower()
    return re.sub(r"\.(exe|cmd|bat|com)$", "", н)


def запис(слово, стан, діалект, з_предками=False):
    if слово in ("/dev/null", "NUL", "nul", "$null", "-", ""):
        return
    for c in стан.cwds:
        перевірити_запис(розвʼязати(слово, c, діалект), з_предками or стан.масово)


def запис_у_теку(куди, джерела, стан, діалект, дерево=False):
    """Копіювання чи розпакування в теку: стережеться й файл, що опиниться в ній під назвою джерела."""
    запис(куди, стан, діалект, дерево)
    for c in стан.cwds:
        абс = розвʼязати(куди, c, діалект)
        if абс and (os.path.isdir(абс) or куди.endswith(("/", "\\"))):
            for д in джерела:
                імʼя = д.replace("\\", "/").rstrip("/").rsplit("/", 1)[-1]
                if імʼя and імʼя not in (".", "..") and НЕВІДОМЕ not in імʼя and not re.search(r"[*?\[]", імʼя):
                    перевірити_запис(розвʼязати(імʼя, абс, "ps"))
                else:
                    перевірити_запис(абс, True)


def винесення_теки(джерела, куди, стан, діалект):
    """Перенесення цілої теки проєкту за його межі — те саме, що її видалення."""
    for c in стан.cwds:
        ціль = розвʼязати(куди, c, діалект) if куди else None
        if ціль is not None and зона(ціль) is not None:
            continue
        for д in джерела:
            абс = розвʼязати(д, c, діалект)
            if абс and зона(абс) is not None and os.path.isdir(абс):
                відмова("перенесення цілої теки проєкту за його межі — те саме, що її видалення. " + ЧОМУ_ВИДАЛЕННЯ)


ЧОМУ_ВИДАЛЕННЯ = ("рекурсивне видалення тек дозволене лише в тимчасових теках поза проєктом: у проєкті є перехідники на "
                  "робота/ і runtime/ (видалення йде крізь них у справжні дані), поруч працюють інші сесії, а правило "
                  "проєкту — нічого не видаляти, замінене — в архів (git mv). Якщо ціль — тимчасова тека, назви її "
                  "прямо (повним шляхом чи через $TEMP), а не змінною, якої до виконання не видно.")


def рекурсивне_видалення(цілі, стан, діалект):
    for ц in цілі:
        for c in стан.cwds:
            if not тимчасове(розвʼязати(ц, c, діалект)):
                відмова(ЧОМУ_ВИДАЛЕННЯ)


def змінити_теку(ціль, після, стан, діалект):
    нові = []
    for c in стан.cwds:
        if ціль is None:
            нові.append(ДІМ)
            continue
        н = розвʼязати(ціль, c, діалект)
        if н is None:
            нові += [None, c]
        elif os.path.isdir(н) or н.casefold() in стан.створені or після == "&&":
            нові.append(н)
        else:
            нові += [н, c]      # теки немає: cd може не вдатись, і наступна команда піде в попередній теці
    унікальні = []
    for н in нові:
        if н not in унікальні:
            унікальні.append(н)
    стан.cwds = унікальні[:4]


КЛЮЧОВІ = {"if", "then", "else", "elif", "fi", "do", "done", "while", "until", "!", "{", "}", "esac", "coproc"}
ОБГОРТКИ = {"sudo", "command", "builtin", "exec", "nohup", "nice", "time", "winpty", "busybox", "stdbuf", "ionice", "setsid", "doas"}
ОБГОРТКИ_ЗІ_ЗНАЧЕННЯМ = {"nice": ("-n",), "sudo": ("-u", "-g", "-h", "-p", "-C", "-D", "-r", "-t", "-T", "-U"), "doas": ("-u", "-C"),
                         "stdbuf": ("-i", "-o", "-e"), "ionice": ("-c", "-n", "-p"), "time": ("-o", "-f"), "exec": ("-a",)}


def обійти_bash(текст, стан, глибина=0):
    if глибина > 8:
        return
    стек = []
    перед = ""
    for к in скан_bash(текст):
        слова = [розкрити(с, стан, глибина) for с in к["слова"]]
        перенапр = [(оп, розкрити(с, стан, глибина)) for оп, с in к["перенапр"]]
        heredoc = "\n".join(г["тіло"] for г in к["heredoc"]) if к["heredoc"] else None
        for г in к["heredoc"]:
            if not г.get("лапки"):      # у heredoc без лапок підстановки $(…) і `…` виконуються
                тіло, j = г["тіло"], 0
                while True:
                    j = тіло.find("$(", j)
                    if j < 0:
                        break
                    кін = _парна_дужка(тіло, j + 2)
                    обійти_bash(тіло[j + 2:кін], стан.копія(), глибина + 1)
                    j = кін + 1
                for вкладене in re.findall(r"`([^`]*)`", тіло):
                    обійти_bash(вкладене, стан.копія(), глибина + 1)
        if перед not in ("|", "|&"):
            стан.труба_перед = None
        стан.рядок_сюди = next((ц for оп, ц in перенапр if оп == "<<<"), None)
        if слова or перенапр:
            команда_bash(слова, перенапр, heredoc, к["після"], стан, глибина, перед)
        стан.труба_перед = (слова, heredoc) if к["після"] in ("|", "|&") else None
        перед = к["після"]
        if к["після"] == "(":
            стек.append((list(стан.cwds), dict(стан.змінні)))
        elif к["після"] == ")" and стек:
            стан.cwds, стан.змінні = стек.pop()


def команда_bash(слова, перенапр, heredoc, після, стан, глибина, перед=""):
    for оп, ціль in перенапр:
        if оп in (">", ">>", ">|", "&>", "&>>", "<>") or (оп == ">&" and not re.fullmatch(r"\d+|-", ціль)):
            запис(ціль, стан, "bash")
    призначення = []
    while слова:
        с = слова[0]
        if с in КЛЮЧОВІ:
            стан.фігурні += 1 if с == "{" else (-1 if с == "}" and стан.фігурні > 0 else 0)
            слова = слова[1:]
            continue
        if с == "function":
            слова = слова[2:]
            continue
        if с in ("for", "select"):
            if len(слова) > 1:
                перелік = слова[слова.index("in") + 1:] if "in" in слова else []
                стан.змінні[слова[1]] = перелік[0] if len(перелік) == 1 else НЕВІДОМЕ
            return
        if с == "case":
            return
        м = re.match(r"^([A-Za-z_]\w*)\+?=(.*)$", с, re.S)
        if м:
            призначення.append((м.group(1), м.group(2)))
            слова = слова[1:]
            continue
        break
    умовно = перед in ("&&", "||") or стан.фігурні > 0     # присвоєння, яке може й не відбутись, — значення невідоме
    if not слова:
        for назва, знач in призначення:
            стан.змінні[назва] = НЕВІДОМЕ if умовно else знач
        return
    if слова[0] in ("export", "declare", "local", "readonly", "typeset"):
        for с in слова[1:]:
            м = re.match(r"^([A-Za-z_]\w*)=(.*)$", с, re.S)
            if м:
                стан.змінні[м.group(1)] = НЕВІДОМЕ if умовно else м.group(2)
        return
    if слова[0] in ("read", "mapfile", "readarray", "unset", "getopts"):
        for с in слова[1:]:
            if re.fullmatch(r"[A-Za-z_]\w*", с):
                стан.змінні[с] = НЕВІДОМЕ
        return
    було = list(стан.cwds)
    виконати(слова, dict(призначення), heredoc, після, стан, "bash", глибина)
    if стан.cwds != було and (стан.фігурні > 0 or перед in ("|", "|&") or після in ("|", "|&", "&")):
        стан.cwds = (стан.cwds + [c for c in було if c not in стан.cwds])[:4]    # cd у функції, трубі чи фоні основної теки не міняє


def _позиційні(арг, зі_значенням=(), діалект="bash"):
    """Слова, що не є опціями; значення названих опцій пропускаються; після «--» — усе позиційне."""
    вих, i, усе = [], 0, False
    while i < len(арг):
        а = арг[i]
        if усе:
            вих.append(а)
        elif а == "--":
            усе = True
        elif а in зі_значенням:
            i += 1
        elif а.startswith("-") and а != "-":
            pass
        elif діалект != "bash" and re.match(r"^/[A-Za-z?]", а) and not os.path.exists(а):
            pass
        else:
            вих.append(а)
        i += 1
    return вих


def _опція(арг, короткі=(), довгі=()):
    """Значення опції: «-o X», «-oX», «--output X», «--output=X»."""
    for i, а in enumerate(арг):
        for к in короткі:
            if not а.startswith("--") and re.fullmatch(r"-[A-Za-z0-9]*" + re.escape(к[1:]), а) and i + 1 < len(арг):
                return арг[i + 1]
            if а.startswith(к) and len(а) > len(к) and not а.startswith("--"):
                return а[len(к):]
        for д in довгі:
            if а == д and i + 1 < len(арг):
                return арг[i + 1]
            if а.startswith(д + "="):
                return а[len(д) + 1:]
    return None


_ОПЦІЇ_ROBOCOPY = {"S", "E", "MIR", "PURGE", "MOV", "MOVE", "R", "W", "XD", "XF", "Y", "I", "Q", "H", "K", "D", "C", "NP", "NFL", "NDL",
                   "NJH", "NJS", "L", "Z", "B", "ZB", "COPY", "DCOPY", "COPYALL", "A", "M", "MT", "LOG", "TEE", "XO", "XN", "XC", "FFT",
                   "IS", "IT", "SL", "J", "LEV", "V", "F", "T", "U", "G", "O", "X", "EXCLUDE", "NOCOPY", "SEC", "CREATE", "MAXAGE",
                   "MINAGE", "IF", "NC", "NS", "BYTES", "ETA", "UNILOG", "XA", "XJ", "XJD", "XJF", "IA", "MON", "RH", "PF", "IPG"}
ЗАПИС_SQL = re.compile(r"\b(insert|update|delete|drop|create|alter|vacuum|reindex|attach)\b|\breplace\s+into\b|\.(import|restore|read|recover|clone)\b|pragma\s+\w+\s*=", re.I)
ЧИТАННЯ_GH = {"list", "view", "status", "diff", "checks", "ls", "download", "watch"}
НА_МІСЦІ = {"dos2unix", "unix2dos", "gzip", "gunzip", "bzip2", "bunzip2", "xz", "unxz", "zstd", "black", "isort", "autopep8", "yapf",
            "autoflake", "recode", "ed", "ex", "vi", "vim", "nano", "strip", "prettier", "ruff", "eslint", "iconv"}


def виконати(слова, оточення, heredoc, після, стан, діалект, глибина, дод_невідомі=False):
    """Одна проста команда (уже без ключових слів і присвоєнь): знайти, що вона змінює, і перевірити."""
    if time.time() - ПОЧАТОК > 30:
        raise TimeoutError("розбір команди триває надто довго")
    while слова:
        назва = _назва(слова[0])
        if назва in ОБГОРТКИ:
            зі = ОБГОРТКИ_ЗІ_ЗНАЧЕННЯМ.get(назва, ())
            слова = слова[1:]
            while слова and слова[0].startswith("-"):
                слова = слова[2:] if слова[0] in зі else слова[1:]
            continue
        if назва == "env":
            слова = слова[1:]
            while слова and (слова[0].startswith("-") or re.match(r"^[A-Za-z_]\w*=", слова[0])):
                м = re.match(r"^([A-Za-z_]\w*)=(.*)$", слова[0], re.S)
                if м:
                    оточення[м.group(1)] = м.group(2)
                слова = слова[2:] if слова[0] in ("-u", "-C", "-S", "--unset", "--chdir") else слова[1:]
            continue
        if назва == "wsl":
            слова = слова[1:]
            while слова and слова[0].startswith("-"):
                слова = слова[2:] if слова[0] in ("-d", "-u", "--distribution", "--user", "--cd") else слова[1:]
            діалект = "bash"
            continue
        if назва == "timeout":
            слова = слова[1:]
            while слова and слова[0].startswith("-"):
                слова = слова[2:] if слова[0] in ("-s", "-k", "--signal", "--kill-after") else слова[1:]
            слова = слова[1:]
            continue
        if назва == "xargs":
            слова = слова[1:]
            while слова and слова[0].startswith("-"):
                слова = слова[2:] if слова[0] in ("-n", "-I", "-P", "-d", "-L", "-s", "-E", "-a") else слова[1:]
            дод_невідомі = True
            continue
        if назва in ("npx", "pnpx", "bunx") and len(слова) > 1:
            слова = слова[1:]
            continue
        break
    if not слова:
        return
    назва, арг = _назва(слова[0]), слова[1:]
    хвіст = [НЕВІДОМЕ] if дод_невідомі else []

    if назва in ("cd", "pushd", "chdir") and діалект != "ps":
        цілі = [а for а in арг if not (а.startswith("-") and а != "-") and not (діалект == "cmd" and re.match(r"(?i)^/d$", а))]
        змінити_теку(НЕВІДОМЕ if цілі[:1] == ["-"] else (цілі[0] if цілі else None), після, стан, діалект)
        return
    if назва == "popd":
        стан.cwds = ([None] + стан.cwds)[:4]
        return
    if назва == "git":
        return git(арг, оточення, після, стан, діалект, глибина, дод_невідомі)
    if назва == "trap":
        код = next((а for а in арг if not а.startswith("-")), "")
        return обійти_bash(код, стан.копія(), глибина + 1) if код and not re.fullmatch(r"[A-Z0-9]+", код) else None
    if назва == "gh":
        return gh(арг, стан)
    if назва in ("bash", "sh", "zsh", "dash", "ksh"):
        for i, а in enumerate(арг):
            if re.fullmatch(r"-[a-zA-Z]*c[a-zA-Z]*", а) and i + 1 < len(арг):
                return обійти_bash(арг[i + 1], стан.копія(), глибина + 1)
        if not _позиційні(арг, ("-o", "-O", "--rcfile", "--init-file")):
            if heredoc:
                обійти_bash(heredoc, стан.копія(), глибина + 1)
            elif стан.рядок_сюди is not None:
                обійти_bash(стан.рядок_сюди, стан.копія(), глибина + 1)
            elif стан.труба_перед:
                пс, пг = стан.труба_перед
                if пг:
                    обійти_bash(пг, стан.копія(), глибина + 1)
                elif пс and _назва(пс[0]) in ("echo", "printf"):
                    обійти_bash(" ".join(а for а in пс[1:] if not re.fullmatch(r"-[neE]+", а)), стан.копія(), глибина + 1)
                elif пс:
                    відмова("текст команд подається оболонці через трубу — до виконання його не видно. Запиши команди прямо.")
        return
    if назва == "eval":
        return обійти_bash(" ".join(арг), стан, глибина + 1)
    if назва == "cmd":
        for i, а in enumerate(арг):
            if re.fullmatch(r"(?i)//?[ck]", а):
                return обійти_cmd(" ".join(арг[i + 1:]), стан.копія(), глибина + 1)
        return
    if назва in ("powershell", "pwsh"):
        for i, а in enumerate(арг):
            if re.fullmatch(r"(?i)-c(o(m(m(a(nd?)?)?)?)?)?", а):
                return обійти_ps(" ".join(арг[i + 1:]), стан.копія(), глибина + 1)
            if re.fullmatch(r"(?i)-(e|ec|en|enc|enco|encod|encode|encoded|encodedc\w*)", а) and i + 1 < len(арг):
                try:
                    import base64
                    return обійти_ps(base64.b64decode(арг[i + 1]).decode("utf-16-le", "replace"), стан.копія(), глибина + 1)
                except Exception:
                    відмова("команду PowerShell у закодованому вигляді запобіжник прочитати не може — запиши її відкрито.")
            if re.fullmatch(r"(?i)-f(i(le?)?)?", а):
                return
        решта = [а for а in арг if not а.startswith("-")]
        if решта:
            обійти_ps(" ".join(решта), стан.копія(), глибина + 1)
        return
    if назва == "find" and діалект == "bash":
        return знайти(арг, після, стан, діалект, глибина)
    if re.fullmatch(r"python[\d.]*|pythonw|py|node|deno|perl|ruby", назва):
        return інтерпретатор(назва, арг, heredoc, стан, діалект, глибина)
    if назва == "sqlite3":
        поз = _позиційні(арг, ("-cmd", "-separator", "-init", "-newline", "-nullvalue", "-vfs"))
        if поз and ЗАПИС_SQL.search(" ".join(поз[1:]) + " " + (heredoc or "") + " " + (_опція(арг, довгі=("-cmd",)) or "")):
            запис(поз[0], стан, діалект)
        return

    # --- видалення ---
    if назва in ("rm", "unlink", "shred") and (діалект == "bash" or re.search(r"(?i)\.exe$", слова[0])):
        опції = []
        for а in арг:
            if а == "--":
                break
            if а.startswith("-") and а != "-":
                опції.append(а)
        цілі = _позиційні(арг) + хвіст
        if назва == "rm" and (стан.масово or хвіст or any(
                (о.startswith("--r") and "--recursive".startswith(о)) or (not о.startswith("--") and re.search(r"[rR]", о)) for о in опції)):
            return рекурсивне_видалення(цілі, стан, діалект)      # також масове видалення файлів через find -exec / xargs
        for ц in цілі:
            запис(ц, стан, діалект, True)
        return
    if назва == "rimraf":
        return рекурсивне_видалення(_позиційні(арг) + хвіст, стан, діалект)

    # --- запис ---
    if назва in НА_МІСЦІ:
        текст_опцій = " ".join(арг)
        if (назва == "black" and re.search(r"--(check|diff)\b", текст_опцій)) or (назва == "ruff" and not (
                "--fix" in арг or арг[:1] == ["format"]) or назва == "ruff" and re.search(r"--(check|diff)\b", текст_опцій)) \
                or (назва == "eslint" and "--fix" not in арг) or (назва == "prettier" and not re.search(r"(^|\s)(--write|-w)\b", текст_опцій)) \
                or (назва in ("gzip", "bzip2", "xz", "zstd") and re.search(r"(^|\s)-[a-zA-Z]*[clt]", текст_опцій)):
            return
        if назва == "iconv":
            куди = _опція(арг, ("-o",), ("--output",))
            if куди:
                запис(куди, стан, діалект)
            return
        for ц in _позиційні(арг)[(1 if назва in ("ruff",) and арг[:1] in (["check"], ["format"]) else 0):] + хвіст:
            запис(ц, стан, діалект, True)
        return
    if діалект == "bash" or re.search(r"(?i)\.exe$", слова[0]) or назва in ("tar", "bsdtar", "unzip", "7z", "7za", "curl", "wget", "rsync", "scp", "patch"):
        if назва in ("tee", "touch", "mkdir", "mkfifo", "rmdir", "sponge"):
            for ц in _позиційні(арг, ("-r", "-d", "-t", "-m") if назва == "touch" else (("-m",) if назва == "mkdir" else ())) + хвіст:
                запис(ц, стан, діалект)
                if назва == "mkdir":
                    for c in стан.cwds:
                        н = розвʼязати(ц, c, діалект)
                        if н:
                            стан.створені.add(н.casefold())
            return
        if назва == "truncate":
            for ц in _позиційні(арг, ("-s", "-r", "--size", "--reference")) + хвіст:
                запис(ц, стан, діалект)
            return
        if назва in ("chmod", "chown", "chgrp"):
            for ц in _позиційні(арг)[1:] + хвіст:
                запис(ц, стан, діалект)
            return
        if назва in ("cp", "install", "ln", "rsync", "scp"):
            поз = _позиційні(арг, ("-t", "--target-directory", "-S", "--suffix", "-m", "-o", "-g", "-e", "--exclude", "--include"))
            куди = _опція(арг, ("-t",), ("--target-directory",))
            if куди is None and len(поз) >= 2:
                куди = поз[-1]
            if куди is None and хвіст:
                куди = НЕВІДОМЕ
            if куди is not None:
                if назва == "rsync" and any(re.match(r"--del", а) for а in арг):
                    рекурсивне_видалення([куди], стан, діалект)
                цілим_деревом = назва == "rsync" or any(а == "--recursive" or а == "--archive" or re.fullmatch(r"-[a-zA-Z]*[rRa][a-zA-Z]*", а) for а in арг)
                запис_у_теку(куди, [д for д in поз if д != куди], стан, діалект, цілим_деревом)
            return
        if назва == "mv":
            поз = _позиційні(арг, ("-t", "--target-directory", "-S", "--suffix"))
            куди = _опція(арг, ("-t",), ("--target-directory",))
            джерела = (поз if куди else поз[:-1]) + хвіст
            for ц in джерела:
                запис(ц, стан, діалект, True)
            for ц in ([куди] if куди else поз[-1:]):
                запис_у_теку(ц, джерела, стан, діалект, True)
                винесення_теки(джерела, ц, стан, діалект)
            return
        if назва in ("sed", "gsed"):
            if any(а.startswith("--in-place") or re.match(r"^-(?!-)[a-zA-Z]*i", а) for а in арг):
                поз = _позиційні(арг, ("-e", "-f", "--expression", "--file", "-l", "-s"))
                if not any(а in ("-e", "-f") or а.startswith(("--expression", "--file")) for а in арг):
                    поз = поз[1:]
                for ц in поз + хвіст:
                    запис(ц, стан, діалект)
            return
        if назва in ("awk", "gawk"):
            if _опція(арг, ("-i",), ("--include",)) == "inplace":
                for ц in _позиційні(арг, ("-i", "-v", "-f", "-F"))[1:] + хвіст:
                    запис(ц, стан, діалект)
            return
        if назва == "dd":
            for а in арг:
                if а.startswith("of="):
                    запис(а[3:], стан, діалект)
            return
        if назва == "curl":
            куди = _опція(арг, ("-o",), ("--output",))
            if куди:
                запис(куди, стан, діалект)
            if any(а in ("-O", "--remote-name", "-J", "--remote-name-all") or re.fullmatch(r"-[a-zA-Z]*O[a-zA-Z]*", а) for а in арг):
                запис(".", стан, діалект)
            return
        if назва == "wget":
            куди = _опція(арг, ("-O", "-P"), ("--output-document", "--directory-prefix"))
            запис(куди if куди else ".", стан, діалект)
            return
        if назва in ("tar", "bsdtar"):
            перша = арг[0] if арг else ""
            короткі = "".join(а[1:] for а in арг if re.match(r"^-[a-zA-Z]+$", а)) + (перша if перша and not перша.startswith("-") else "")
            if "x" in короткі or any(а in ("--extract", "--get") for а in арг):
                запис(_опція(арг, ("-C",), ("--directory",)) or ".", стан, діалект, True)
            elif "c" in короткі or "r" in короткі or "u" in короткі:
                ф = _опція(арг, ("-f",), ("--file",))
                if ф is None and "f" in короткі:
                    поз = _позиційні(арг[1:] if перша and not перша.startswith("-") else арг)
                    ф = поз[0] if поз else None
                if ф:
                    запис(ф, стан, діалект)
            return
        if назва == "unzip":
            if not any(re.fullmatch(r"-[a-zA-Z]*[lptvZ][a-zA-Z]*", а) for а in арг):
                запис(_опція(арг, ("-d",)) or ".", стан, діалект, True)
            return
        if назва in ("7z", "7za", "7zr"):
            if арг and арг[0] in ("x", "e"):
                куди = next((а[2:] for а in арг if а.startswith("-o") and len(а) > 2), ".")
                запис(куди, стан, діалект, True)
            return
        if назва == "patch":
            запис(_опція(арг, ("-d",), ("--directory",)) or ".", стан, діалект, True)
            for ц in _позиційні(арг, ("-d", "-i", "-p", "-o", "--directory", "--input"))[:1]:
                запис(ц, стан, діалект)
            return
        if назва == "sort":
            куди = _опція(арг, ("-o",), ("--output",))
            if куди:
                запис(куди, стан, діалект)
            return
    if назва in ("xcopy", "robocopy"):
        поз, i, мітки = [], 0, set()
        while i < len(арг):
            а = арг[i]
            м = re.match(r"^//?([A-Za-z]+)(:.*)?$", а)
            if м and (діалект != "bash" or м.group(1).upper() in _ОПЦІЇ_ROBOCOPY) and not (діалект == "bash" and os.path.isdir(а)):
                мітка = м.group(1).upper()
                мітки.add(мітка)
                if мітка in ("XD", "XF"):
                    while i + 1 < len(арг) and not re.match(r"^//?[A-Za-z]", арг[i + 1]):
                        i += 1
            else:
                поз.append(а)
            i += 1
        if len(поз) >= 2:
            if мітки & {"MIR", "PURGE"}:
                рекурсивне_видалення([поз[1]], стан, діалект)
            запис(поз[1], стан, діалект, True)
            if мітки & {"MOV", "MOVE"}:
                запис(поз[0], стан, діалект, True)
        return


def знайти(арг, після, стан, діалект, глибина):
    while арг and арг[0] in ("-H", "-L", "-P"):
        арг = арг[1:]
    корені, i = [], 0
    while i < len(арг) and not (арг[i].startswith("-") or арг[i] in ("(", "!", ")")):
        корені.append(арг[i])
        i += 1
    корені = корені or ["."]
    решта = арг[i:]
    if "-delete" in решта:
        рекурсивне_видалення(корені, стан, діалект)
    j = 0
    while j < len(решта):
        if решта[j] in ("-exec", "-execdir", "-ok", "-okdir"):
            k, команда = j + 1, []
            while k < len(решта) and решта[k] not in (";", "+"):
                команда.append(решта[k])
                k += 1
            було_масово, стан.масово = стан.масово, True
            try:
                for корінь in корені:
                    виконати([с.replace("{}", корінь) for с in команда], {}, None, після, стан, діалект, глибина + 1)
            finally:
                стан.масово = було_масово
            j = k
        j += 1


# ---------- вбудований код (python -c, heredoc у python, node -e) ----------

_РЯДОК = r"""(?:[rRbBuUfF]{0,2})(?:"((?:[^"\\\n]|\\.)*)"|'((?:[^'\\\n]|\\.)*)')"""


def _літерали(текст):
    return [(а if а else б).replace("\\\\", "\\") for а, б in re.findall(_РЯДОК, текст)]


def перевірити_код(код, стан, мова, глибина):
    if мова == "python":
        for м in re.finditer(r"\brmtree\s*\(\s*([^,)]*)", код):
            літ = _літерали(м.group(1))
            if літ and re.fullmatch(_РЯДОК, м.group(1).strip()):
                рекурсивне_видалення(літ[:1], стан, "ps")
            else:
                змінна = м.group(1).strip()
                if not (re.fullmatch(r"[A-Za-z_]\w*", змінна) and re.search(
                        r"\b" + re.escape(змінна) + r"\s*=\s*[^\n;]*(mkdtemp|TemporaryDirectory|gettempdir)", код)):
                    відмова(ЧОМУ_ВИДАЛЕННЯ)
        for м in re.finditer(r"\bopen\s*\(\s*(" + _РЯДОК + r")\s*,\s*(?:mode\s*=\s*)?[\"']([^\"']*)[\"']", код):
            if re.search(r"[wax+]", м.group(4)):
                запис(_літерали(м.group(1))[0], стан, "ps")
        for м in re.finditer(r"Path\s*\(\s*(" + _РЯДОК + r")\s*\)\s*\.\s*(?:write_text|write_bytes|unlink|rename|replace|touch|rmdir|mkdir|open\s*\(\s*[\"'][wax])", код):
            запис(_літерали(м.group(1))[0], стан, "ps", True)
        for м in re.finditer(r"\b(os\.(?:remove|unlink|rename|replace|rmdir|removedirs|makedirs|mkdir|truncate)|shutil\.(?:move|copy|copy2|copyfile|copytree))\s*\(([^)]*)\)", код):
            літ = _літерали(м.group(2))
            if re.search(r"copy", м.group(1)):
                літ = літ[1:2]
            for л in літ:
                запис(л, стан, "ps", True)
        for м in re.finditer(r"\b(?:os\.system|os\.popen|subprocess\.\w+)\s*\(\s*(" + _РЯДОК + r")", код):
            обійти_bash(_літерали(м.group(1))[0], стан.копія(), глибина + 1)
        for м in re.finditer(r"\b(?:subprocess\.\w+|os\.exec\w+|os\.spawn\w+)\s*\(\s*\[([^\]]*)\]", код):
            слова_ = _літерали(м.group(1))
            if слова_:
                виконати(слова_, {}, None, "", стан.копія(), "bash", глибина + 1)
        if re.search(r"""\[\s*["'](?:[^"']*[/\\])?git(?:\.exe)?["']\s*(?:,\s*["'][^"']*["']\s*)*,\s*["'](?:push|stash)["']""", код):
            відмова("git push і git stash заборонені й зсередини скрипта: на GitHub нічого не відправляємо (ПВ-1029), "
                    "схованка спільна для всіх сесій.")
    elif мова in ("node", "deno"):
        for м in re.finditer(r"(?:\b(?:fs|fsp|fsPromises)|\))\s*\.\s*(\w+)\s*\(\s*(" + _РЯДОК + r")([^)]*)\)", код):
            дія = м.group(1)
            if re.match(r"rm(dir)?(Sync)?$", дія) and re.search(r"recursive\s*:\s*true", м.group(5)):
                рекурсивне_видалення(_літерали(м.group(2))[:1], стан, "ps")
            elif re.match(r"(write|append|unlink|rm|rename|copy|mkdir|truncate|cp)", дія):
                запис(_літерали(м.group(2))[0], стан, "ps", True)


def інтерпретатор(назва, арг, heredoc, стан, діалект, глибина):
    мова = "python" if назва.startswith("py") else ("node" if назва in ("node", "deno") else назва)
    ЗАПУСКИ[0] += 1
    код, скрипт, решта, i = None, None, [], 0
    на_місці = False
    while i < len(арг):
        а = арг[i]
        if мова == "python" and а == "-c" and i + 1 < len(арг):
            код = арг[i + 1]
            break
        if мова == "python" and а in ("-X", "-W"):
            i += 2
            continue
        if мова == "python" and а == "-m":
            break
        if мова == "node" and а in ("-e", "--eval", "-p", "--print") and i + 1 < len(арг):
            код = арг[i + 1]
            break
        if мова in ("perl", "ruby") and re.fullmatch(r"-[a-zA-Z0-9.]*", а):
            if re.match(r"-[a-zA-Z0-9]*i", а):
                на_місці = True
            if а.endswith("e") and i + 1 < len(арг):
                код = арг[i + 1]
                решта = арг[i + 2:]
                break
            i += 1
            continue
        if а == "-":
            break
        if not а.startswith("-"):
            скрипт, решта = а, арг[i + 1:]
            break
        i += 1
    if код is None and скрипт is None and heredoc:
        код = heredoc
    if код:
        перевірити_код(код, стан, мова, глибина)
    if на_місці:
        for ц in _позиційні(решта):
            запис(ц, стан, діалект)
    if скрипт and мова == "python":
        шлях = скрипт.replace("\\", "/")
        імʼя = шлях.rsplit("/", 1)[-1].casefold()
        місця = [зона(розвʼязати(скрипт, c, діалект)) for c in стан.cwds]
        свій = lambda відносний: bool(місця) and all(м is not None and м.casefold() == відносний for м in місця)   # справжній скрипт проєкту
        довідник = _опція(решта, довгі=("--довідник",))
        if імʼя == "імпорт_довідника.py" and any(len(а) > 3 and "--записати".startswith(а.split("=")[0]) for а in решта):
            if довідник == "рішення_власника" and свій("перевірки/імпорт_довідника.py"):
                ЗАПИС_СЛОВА[0] = True
            elif довідник != "рішення_власника" and not дозволено_шлях("робота/_база_знань/знання.sqlite"):
                відмова("запис у базу знань (довідник «%s») — лише після слова Власника «можна». Без зупинки проходять "
                        "тільки записи його слів (--довідник рішення_власника). %s" % (довідник or "?", ЯК_ДОЗВІЛ))
        if свій("перевірки/запис_слова_власника.py") or (імʼя == "партія.py" and місця and all(
                м is not None and "/записи_слова/" in "/" + м.casefold() for м in місця)):
            ЗАПИС_СЛОВА[0] = True


# ---------- git і gh ----------

_кеш_git = {}


def _git(тека, *арг, час=10):
    try:
        р = subprocess.run(["git", "-c", "core.quotepath=false", "-C", тека] + list(арг), capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=час)
        return р.returncode, (р.stdout or "")
    except Exception:
        return 1, ""


def де_git(тека, стан):
    """Чиє сховище в цій теці: ("спільна" | "дерево" | "чуже" | "чуже?" | "нема", верх)."""
    if тека is None:
        return "спільна", КОРІНЬ_Д
    for н in стан.нові_дерева:
        if _у(тека, н):
            return "дерево", н
    for н in стан.нові_сховища:
        if _у(тека, н):
            return "чуже", н
    к = тека.casefold()
    if к not in _кеш_git:
        if not os.path.isdir(тека):
            _кеш_git[к] = ("спільна", КОРІНЬ_Д) if зона(тека) is not None else ("чуже?", None)
        else:
            код, вих = _git(тека, "rev-parse", "--path-format=absolute", "--git-common-dir", "--show-toplevel")
            рядки = [р for р in вих.splitlines() if р.strip()]
            if not рядки:
                _кеш_git[к] = ("нема", None)
            else:
                спільний = _дійсний(рядки[0])
                верх = _дійсний(рядки[1]) if len(рядки) > 1 else None
                if спільний.casefold() == GIT_ПРОЄКТУ.casefold():
                    _кеш_git[к] = ("спільна" if верх is None or верх.casefold() == КОРІНЬ_Д.casefold() else "дерево", верх or КОРІНЬ_Д)
                else:
                    _кеш_git[к] = ("чуже", верх)
    return _кеш_git[к]


ВІДОМІ_GIT = {"add", "am", "apply", "archive", "bisect", "blame", "branch", "bundle", "cat-file", "checkout", "checkout-index",
              "cherry", "cherry-pick", "clean", "clone", "commit", "config", "count-objects", "describe", "diff", "diff-index",
              "diff-tree", "fetch", "filter-branch", "for-each-ref", "format-patch", "fsck", "gc", "grep", "hash-object", "help",
              "init", "log", "ls-files", "ls-remote", "ls-tree", "merge", "merge-base", "mv", "notes", "pull", "push", "range-diff",
              "read-tree", "rebase", "reflog", "remote", "repack", "replace", "reset", "restore", "rev-list", "rev-parse", "revert",
              "rm", "send-pack", "shortlog", "show", "show-ref", "stash", "status", "submodule", "switch", "symbolic-ref", "tag",
              "update-index", "update-ref", "verify-commit", "version", "whatchanged", "worktree", "write-tree", "lfs", "subtree",
              "svn", "filter-repo", "maintenance", "prune", "sparse-checkout", "name-rev", "var", "check-ignore", "check-attr"}
_ШИРОКІ = (".", "./", "*", ":/", ":/*", "..")


def _широкий(шлях, тека):
    if шлях in _ШИРОКІ or re.search(r"[*?\[]", шлях) or шлях.startswith(":") or шлях.endswith(("/", "\\")):
        return True
    повний = розвʼязати(шлях, тека, "ps") if тека else None
    return bool(повний) and os.path.isdir(повний)


def _шляхи_git(шляхи, тека, діалект, лише_з_іншого_джерела):
    """Повернення файлів git-ом: цілі теки — ні; стережені файли з іншого джерела — лише з дозволом."""
    for ш in шляхи:
        if _широкий(ш, тека):
            відмова("повернення цілої теки чи набору файлів («%s») git-ом стирає незбережені зміни, зокрема чужих сесій. "
                    "Повертати можна лише названі свої файли, по одному." % ш)
        if лише_з_іншого_джерела:
            перевірити_запис(розвʼязати(ш, тека, "ps"))


def git(арг, оточення, після, стан, діалект, глибина, дод_невідомі=False):
    i, теки, налашт = 0, [], {}
    git_dir = оточення.get("GIT_DIR") or стан.змінні.get("GIT_DIR")
    work_tree = оточення.get("GIT_WORK_TREE") or стан.змінні.get("GIT_WORK_TREE")
    if any(к.startswith("GIT_CONFIG") for к in list(оточення) + list(стан.змінні)):
        налашт["core.hookspath"] = "?"       # налаштування git, підкладені змінними оточення, — як -c core.hooksPath
    while i < len(арг):
        а = арг[i]
        if а == "-C" and i + 1 < len(арг):
            теки.append(арг[i + 1])
            i += 2
        elif а == "-c" and i + 1 < len(арг):
            к, _, з = арг[i + 1].partition("=")
            налашт[к.lower()] = з
            i += 2
        elif а in ("--git-dir", "--work-tree", "--namespace", "--super-prefix", "--config-env") and i + 1 < len(арг):
            if а == "--git-dir":
                git_dir = арг[i + 1]
            elif а == "--work-tree":
                work_tree = арг[i + 1]
            i += 2
        elif а.startswith("--git-dir="):
            git_dir = а.split("=", 1)[1]
            i += 1
        elif а.startswith("--work-tree="):
            work_tree = а.split("=", 1)[1]
            i += 1
        elif а.startswith("-"):
            i += 1
        else:
            break
    if i >= len(арг):
        if дод_невідомі:
            відмова("дія git приходить із труби (xargs) — до виконання її не видно. Запиши команду git прямо.")
        return
    дія, решта = арг[i], арг[i + 1:]
    місця = []
    for c in стан.cwds:
        т = c
        for д in теки:
            т = розвʼязати(д, т, діалект) if т is not None or re.match(r"^([A-Za-z]:|/|~)", д) else None
            if т is None:
                break
        if теки and т is not None and not os.path.isdir(т) and not any(_у(т, н) for н in стан.нові_сховища + стан.нові_дерева):
            continue        # git -C у неіснуючу теку просто не виконається
        if git_dir or work_tree:
            г = розвʼязати(git_dir or (work_tree + "/.git"), т, діалект)
            місця.append((т, ("спільна", КОРІНЬ_Д) if г is None or _у(г, GIT_ПРОЄКТУ) or зона(г) is not None else ("чуже", None)))
        else:
            місця.append((т, де_git(т, стан)))
    # псевдоніми: названі тут же через -c або налаштовані в сховищі
    if дія not in ВІДОМІ_GIT:
        заміна = налашт.get("alias." + дія.lower()) or стан.псевдоніми.get(дія.lower())
        if заміна is None:
            for т, (вид, _) in місця:
                if вид in ("спільна", "дерево"):
                    код, вих = _git(т or КОРІНЬ, "config", "--get", "alias." + дія)
                    if код == 0 and вих.strip():
                        заміна = вих.strip()
                        break
        if заміна:
            if заміна.startswith("!"):
                return обійти_bash(заміна[1:] + " " + " ".join(решта), стан.копія(), глибина + 1)
            частини = заміна.split()
            return git(арг[:i] + частини + решта, оточення, після, стан, діалект, глибина + 1) if глибина < 6 else None
        return
    if дія == "config":
        слова_ = [а for а in решта if not а.startswith("-")]
        читання = any(а in ("--get", "--get-all", "--get-regexp", "--list", "-l", "--unset", "--unset-all") for а in решта)
        if слова_ and слова_[0].lower() == "core.hookspath" and len(слова_) > 1 and not читання:
            відмова("зміна core.hooksPath вимикає перевірки перед комітом і відправкою — рішення Власника, не виконавця.")
        if слова_ and слова_[0].lower().startswith("alias.") and len(слова_) > 1 and not читання:
            стан.псевдоніми[слова_[0][6:].lower()] = " ".join(слова_[1:])
    for тека, (вид, верх) in місця:
        _правила_git(дія, решта, налашт, тека, вид, верх, стан, діалект)
        if дія == "add" and вид in ("спільна", "дерево"):
            шляхи_ = _позиційні(решта, ("--pathspec-from-file", "--chmod"))
            if not шляхи_ or any(а in ("-A", "--all", "-u", "--update") for а in решта):
                стан.додані.append((тека, "*"))
            стан.додані += [(тека, ш) for ш in шляхи_]
    # нові сховища й дерева, створені цією командою, — для наступних частин
    поз = _позиційні(решта, ("-b", "-B", "--template", "--separate-git-dir", "--object-format", "--initial-branch", "-o",
                              "--origin", "--depth", "--branch", "--reference", "-c", "--config", "--reason"))
    for c in стан.cwds:
        база = c
        for д in теки:
            база = розвʼязати(д, база, діалект) if база is not None else None
        if дія == "init":
            н = розвʼязати(поз[0], база, діалект) if поз else база
            if н and зона(н) is None:
                стан.нові_сховища.append(н)
                стан.створені.add(н.casefold())
        elif дія == "clone" and len(поз) >= 1:
            ціль = поз[1] if len(поз) > 1 else re.sub(r"\.git$", "", поз[0].replace("\\", "/").rstrip("/").rsplit("/", 1)[-1])
            н = розвʼязати(ціль, база, діалект)
            if н:
                if зона(н) is None:
                    стан.нові_сховища.append(н)
                стан.створені.add(н.casefold())
        elif дія == "worktree" and поз[:1] == ["add"] and len(поз) > 1:
            н = розвʼязати(поз[1], база, діалект)
            if н:
                стан.нові_дерева.append(н)
                стан.створені.add(н.casefold())


def _віддалені_місцеві(тека):
    код, вих = _git(тека, "remote", "-v")
    if код != 0:
        return False
    for рядок in вих.splitlines():
        адреса = (рядок.split() + ["", ""])[1]
        if "://" in адреса and not адреса.startswith("file://"):
            return False
        if re.match(r"^[\w.-]+@[\w.-]+:", адреса):
            return False
    return True


ВІДПРАВКА_АДРЕСА = "github.com/Dragonfly-erp/Field-Factor"
_ВІДПРАВКА_ПРАПОРЦІ = {"-u", "--set-upstream", "-v", "--verbose", "--porcelain", "-q", "--quiet"}


def _дозволена_відправка(решта, тека):
    """Дозволено рівно `git push origin main` (з -u/-v/-q) у спільній теці проєкту, коли origin — репозиторій проєкту.
    Заборонено: примус (-f, --force*, «+» у refspec), видалення гілок, --all/--mirror/--tags, --no-verify, інші адреси й гілки."""
    позиційні = [а for а in решта if not а.startswith("-")]
    прапорці = [а for а in решта if а.startswith("-")]
    if позиційні != ["origin", "main"] or any(п not in _ВІДПРАВКА_ПРАПОРЦІ for п in прапорці):
        return False
    try:
        адреса = subprocess.run(["git", "-C", str(тека), "config", "--get", "remote.origin.url"], capture_output=True,
                                text=True, timeout=10).stdout.strip()
    except Exception:
        return False
    return ВІДПРАВКА_АДРЕСА in адреса.replace("\\", "/")


def _правила_git(дія, решта, налашт, тека, вид, верх, стан, діалект):
    if вид == "нема":
        return
    проєкт = вид in ("спільна", "дерево")
    перший = next((а for а in решта if not а.startswith("-")), "")
    if дія == "push" and вид == "спільна" and _дозволена_відправка(решта, тека):
        return      # слово Власника 21.11: «Можеш відправляти регулярно» — лише `git push origin main`, без примусу й без обходу перевірок
    if дія in ("push", "send-pack") or (дія in ("subtree", "lfs") and перший == "push") or (дія == "svn" and перший == "dcommit"):
        у_мережу = any(("://" in а and not а.startswith("file://")) or re.match(r"^[\w.-]+@[\w.-]+:", а) for а in решта)
        if проєкт or у_мережу or вид == "чуже?" or not _віддалені_місцеві(тека):
            відмова("git push заборонено: на сервер GitHub нічого не відправляємо, копії — лише на Google Диск "
                    "(слово Власника 18.11, ПВ-1029). Відправити може тільки сам Власник.")
        return
    if not проєкт:
        return      # чуже сховище (тимчасова копія, пробне сховище) — правила проєкту на нього не діють
    if дія == "stash" and перший not in ("list", "show"):
        відмова("git stash заборонено: схованка спільна для всіх сесій і робочих дерев, чужі незбережені зміни "
                "зникають з теки. Комітити лише свої файли: git commit --only <шляхи>.")
    if дія in ("pull", "rebase", "merge", "am", "cherry-pick", "revert") and (
            "--autostash" in решта or str(налашт.get("rebase.autostash", "")).lower() in ("true", "1", "yes", "on")
            or str(налашт.get("merge.autostash", "")).lower() in ("true", "1", "yes", "on")):
        відмова("--autostash заборонено з тієї ж причини, що й git stash: ховає чужі незбережені зміни.")
    if дія == "commit":
        if "core.hookspath" in налашт:
            відмова("коміт в обхід перевірок (core.hooksPath) — рішення Власника, не виконавця.")
        if _без_перевірок(решта):
            відмова("коміт в обхід перевірок (--no-verify) — рішення Власника, не виконавця.")
        КОМІТИ.append((тека or КОРІНЬ_Д, верх or КОРІНЬ_Д, решта, list(стан.додані)))
        return
    # куди git сам пише файли
    for куди in [_опція(решта, довгі=("--output",)), _опція(решта, довгі=("--output-directory",)),
                 _опція(решта, ("-o",)) if дія in ("archive", "format-patch") else None]:
        if куди and тека:
            перевірити_запис(розвʼязати(куди, тека, "ps"))
    if дія == "worktree" and перший == "add" and тека:
        for ш in _позиційні(решта, ("-b", "-B", "--reason"))[1:2]:
            куди_ = розвʼязати(ш, тека, "ps")
            if куди_ and "/.claude/worktrees/" not in куди_.casefold() + "/":
                перевірити_запис(куди_, True)
    if дія == "submodule" and перший == "add" and тека:
        for ш in _позиційні(решта, ("-b", "--name", "--reference", "--depth"))[-1:]:
            перевірити_запис(розвʼязати(ш, тека, "ps"), True)
    if вид == "дерево":
        # в окремому робочому дереві агента гілки, скидання й злиття — його справа (зливає основна сесія);
        # але файли програми й тут не видаляються й не беруться з іншої гілки без дозволу
        джерело_, шляхи_ = None, []
        if дія == "checkout" and "--" in решта:
            перед_ = [а for а in решта[:решта.index("--")] if not а.startswith("-")]
            джерело_, шляхи_ = (перед_[0] if перед_ else None), решта[решта.index("--") + 1:]
        elif дія == "restore":
            джерело_, шляхи_ = _опція(решта, ("-s",), ("--source",)), _позиційні(решта, ("-s", "--source"))
        if джерело_ and джерело_ != "HEAD" and тека:
            for ш in шляхи_:
                перевірити_запис(розвʼязати(ш, тека, "ps"), True)
        if дія not in ("rm", "mv"):
            return
    if дія == "switch":
        відмова("перемикання гілок у спільній теці заборонено: тут одночасно працюють кілька сесій, усі на main. "
                "Окрема гілка — лише в окремому робочому дереві (git worktree add).")
    if дія == "checkout":
        if any(а in ("-b", "-B", "--orphan", "--detach") for а in решта):
            відмова("створення й перемикання гілок (git checkout -b) у спільній теці заборонено: окрема гілка — лише в "
                    "окремому робочому дереві (git worktree add).")
        if "--" in решта:
            перед = [а for а in решта[:решта.index("--")] if not а.startswith("-")]
            шляхи = решта[решта.index("--") + 1:]
            if not шляхи:
                відмова("git checkout -- без названих файлів стирає всі незбережені зміни, зокрема чужих сесій.")
            _шляхи_git(шляхи, тека, діалект, bool(перед) and перед[0] != "HEAD")
        elif not перший:
            if any(а in ("--force", "--patch") or re.fullmatch(r"-[a-zA-Z]*[fp][a-zA-Z]*", а) for а in решта):
                відмова("git checkout -f / -p без названих файлів стирає незбережені зміни всіх сесій у спільній теці. Заборонено.")
        elif тека and all(os.path.isfile(розвʼязати(а, тека, "ps") or "") for а in решта if not а.startswith("-")):
            _шляхи_git([а for а in решта if not а.startswith("-")], тека, діалект, False)     # git checkout <свій файл>
        elif перший:
            відмова("перемикання гілок (git checkout <гілка>) у спільній теці заборонено: тут одночасно працюють "
                    "кілька сесій, усі на main. Повернути свій файл: git checkout -- <шлях>; окрема гілка — лише в "
                    "окремому робочому дереві.")
        return
    if дія == "restore":
        джерело = _опція(решта, ("-s",), ("--source",))
        лише_індекс = any(а in ("--staged", "-S") for а in решта) and not any(а in ("--worktree", "-W") for а in решта)
        if лише_індекс:
            return
        _шляхи_git(_позиційні(решта, ("-s", "--source")), тека, діалект, bool(джерело) and джерело != "HEAD")
        return
    if дія == "reset":
        if any(re.fullmatch(r"--(hard|merge|keep)", а) for а in решта):
            відмова("git reset --hard у спільній теці стирає незбережені зміни всіх сесій. Заборонено.")
        до = решта[:решта.index("--")] if "--" in решта else решта
        після_рисок = решта[решта.index("--") + 1:] if "--" in решта else []
        поз = [а for а in до if not а.startswith("-")]
        if поз and поз[0] != "HEAD" and not (тека and os.path.exists(розвʼязати(поз[0], тека, "ps") or "")) and len(поз) == 1 and not після_рисок:
            відмова("git reset на інший коміт пересуває спільну гілку main для всіх сесій. Заборонено; зняти файл із "
                    "підготовлених: git reset HEAD <шлях>.")
        return
    if дія == "clean":
        короткі = "".join(а[1:] for а in решта if re.fullmatch(r"-[a-zA-Z]+", а))
        if ("f" in короткі or "--force" in решта) and "n" not in короткі and "--dry-run" not in решта:
            відмова("git clean у спільній теці видаляє чужі нові файли. Заборонено.")
        return
    if дія in ("merge", "cherry-pick", "rebase", "am", "apply", "pull"):
        if any(а in ("--abort", "--continue", "--quit", "--skip") for а in решта) and дія != "apply":
            return
        if дія in ("rebase", "am") and any(а in ("--show-current-patch", "--edit-todo") or а.startswith("--show-current-patch=") for а in решта):
            return
        if дія == "apply" and any(а in ("--check", "--stat", "--numstat", "--summary") for а in решта) and "--apply" not in решта:
            return
        if not дозволено_злиття():
            відмова("злиття й перенесення змін у main (merge, pull, rebase, cherry-pick, am, apply) — лише після слова "
                    "Власника «можна» на злиття (домовленість, DEC-229). " + ЯК_ДОЗВІЛ)
        return
    if дія == "branch":
        if any(а in ("--force", "--move", "--copy") or re.fullmatch(r"-[a-zA-Z]*[fMmC][a-zA-Z]*", а) for а in решта):
            відмова("пересування чи перейменування гілки (git branch -f / -m) у спільному сховищі змінює main для всіх "
                    "сесій. Заборонено.")
        if any(re.fullmatch(r"-[a-zA-Z]*D[a-zA-Z]*", а) for а in решта):
            відмова("примусове видалення гілки (git branch -D) знищує незлиту роботу (слово Власника 21.11: «заборонити "
                    "примусове видалення гілок»). Злиту гілку видаляє git branch -d.")
        return
    if дія in ("update-ref", "read-tree", "filter-branch", "filter-repo", "replace") or (дія == "symbolic-ref" and len(_позиційні(решта)) > 1) \
            or (дія == "checkout-index" and any(а in ("-a", "--all") or re.fullmatch(r"-[a-zA-Z]*[af][a-zA-Z]*", а) for а in решта)):
        відмова("низькорівнева зміна гілок чи історії (git %s) у спільному сховищі зачіпає всі сесії. Заборонено." % дія)
    if дія == "rm":
        if "--cached" in решта:
            return
        шляхи = _позиційні(решта, ("--pathspec-from-file",))
        if any(а == "--recursive" or re.fullmatch(r"-[a-zA-Z]*r[a-zA-Z]*", а) for а in решта) or any(re.search(r"[*?\[]", ш) for ш in шляхи):
            for ш in шляхи:
                if not тимчасове(розвʼязати(ш, тека, "ps") if тека else None):
                    відмова(ЧОМУ_ВИДАЛЕННЯ)
        for ш in шляхи:
            перевірити_запис(розвʼязати(ш, тека, "ps") if тека else None, True)
        return
    if дія == "mv":
        поз = _позиційні(решта)
        for ш in поз[:-1]:
            перевірити_запис(розвʼязати(ш, тека, "ps") if тека else None, True)
        for ш in поз[-1:]:
            перевірити_запис(розвʼязати(ш, тека, "ps") if тека else None)


_КОМІТ_ЗІ_ЗНАЧЕННЯМ = {"m", "F", "C", "c", "t"}
_КОМІТ_ДОВГІ_ЗІ_ЗНАЧЕННЯМ = {"--message", "--file", "--author", "--date", "--reuse-message", "--reedit-message", "--fixup",
                              "--squash", "--template", "--cleanup", "--pathspec-from-file", "--trailer", "--gpg-sign"}


def _розбір_коміту(арг):
    """→ (без_перевірок, усе_змінене, шляхи)."""
    без, усе, шляхи, i, далі_шляхи = False, False, [], 0, False
    while i < len(арг):
        а = арг[i]
        if далі_шляхи:
            шляхи.append(а)
        elif а == "--":
            далі_шляхи = True
        elif len(а) >= 6 and "--no-verify".startswith(а):      # git приймає скорочення довгих опцій
            без = True
        elif а in ("--all",):
            усе = True
        elif а in _КОМІТ_ДОВГІ_ЗІ_ЗНАЧЕННЯМ:
            i += 1
        elif а.startswith("--"):
            pass
        elif а.startswith("-") and len(а) > 1:
            for j, л in enumerate(а[1:]):
                if л == "n":
                    без = True
                elif л == "a":
                    усе = True
                elif л in _КОМІТ_ЗІ_ЗНАЧЕННЯМ:
                    if j == len(а) - 2:
                        i += 1      # значення — наступне слово
                    break
                elif л in ("S", "u"):
                    break
        else:
            шляхи.append(а)
        i += 1
    return без, усе, шляхи


def _без_перевірок(арг):
    return _розбір_коміту(арг)[0]


def перевірити_коміти():
    for тека, верх, арг, додані in КОМІТИ:
        _, усе, шляхи = _розбір_коміту(арг)
        if not шляхи:       # git add … && git commit: підготовлене тією самою командою
            for де, ш in додані:
                if ш == "*":
                    код, вих = _git(де or тека, "status", "--porcelain", "--", "app")
                    if вих.strip() and not дозволено_шлях("app"):
                        відмова("git add усього разом із комітом забирає в коміт зміни програми (app/) без дозволу Власника. "
                                "Додавай і коміть лише свої файли. " + ЯК_ДОЗВІЛ)
                else:
                    в_ = зона(розвʼязати(ш, де, "ps")) if де else None
                    if в_ is not None and захищене(в_, True) in ЗОНИ and not дозволено_шлях(в_ if захищене(в_) else "app"):
                        відмова("у коміт потрапляють зміни програми (app/) без дозволу Власника: %s. %s" % (в_, ЯК_ДОЗВІЛ))
        if шляхи:
            код, вих = _git(тека, "diff", "--name-only", "HEAD", "--", *шляхи)
            if код != 0:
                код, вих = _git(тека, "status", "--porcelain", "--", *шляхи)
                вих = "\n".join(р[3:] for р in вих.splitlines())
        elif усе:
            код, вих = _git(тека, "diff", "--name-only", "HEAD")
        else:
            код, вих = _git(тека, "diff", "--cached", "--name-only")
        програма = [ф.strip().strip('"') for ф in вих.splitlines() if ф.strip()]
        без_дозволу = [ф for ф in програма if захищене(ф) in ЗОНИ and not дозволено_шлях(ф)]
        if без_дозволу:
            відмова("у коміт потрапляють зміни програми (app/) без дозволу Власника: %s. Якщо це не твої зміни — "
                    "коміть лише свої файли (git commit --only <шляхи>); якщо твої — потрібен дозвіл. %s"
                    % ("; ".join(без_дозволу[:8]), ЯК_ДОЗВІЛ))
    # Сторожу даних господарств перед комітом знято словом Власника 15.12.2026 («Не треба захищати ніякі
    # приватні дані… викиньте це з голови»; «Дозвіл Власника: запобіжник, до 22.12.2026 — прибрати захист даних
    # господарств і полегшити перевірку документів»). Функцію лишено без виклику — для історії й відкату.


def сторожа_перед_комітом(верх):
    скрипт = "перевірки/дані_в_git.py"
    if not os.path.exists(верх + "/" + скрипт):
        верх = КОРІНЬ
    if not os.path.exists(верх + "/" + скрипт):
        відмова("сторожу даних (перевірки/дані_в_git.py) не знайдено — без неї коміт не йде. Скажи Власникові.")
    сер = dict(os.environ)
    сер["FF_PRIVATE_ROOT"] = КОРІНЬ + "/робота"
    сер["PATH"] = КОРІНЬ.replace("/", os.sep) + os.sep + "runtime" + os.pathsep + сер.get("PATH", "")
    сер["PYTHONIOENCODING"] = "utf-8"
    сер.pop("FF_GUARD_TEST_ROOT", None)
    try:
        р = subprocess.run([sys.executable, "-X", "utf8", скрипт], cwd=верх, env=сер, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=max(20, 150 - (time.time() - ПОЧАТОК)))
    except subprocess.TimeoutExpired:
        відмова("сторожа даних (перевірки/дані_в_git.py) не встигла за відведений час — коміт не йде; запусти її вручну й розберись.")
    except Exception as п:
        відмова("сторожу даних не вдалося запустити (%s) — коміт не йде. Скажи Власникові." % type(п).__name__)
    if р.returncode != 0:
        хвіст = "\n".join(((р.stdout or "") + "\n" + (р.stderr or "")).strip().splitlines()[-25:])
        відмова("сторожа даних червона (код %s) — коміт не йде, доки в файлах є дані господарств "
                "(коди полів, назви) поза дозволеним переліком. Виправ файли, не обходь.\n%s" % (р.returncode, хвіст))


def gh(арг, стан):
    слова = _позиційні(арг, ("-R", "--repo", "--hostname"))
    if not слова or слова[0] in ("help", "version", "status", "search", "browse", "completion", "--version"):
        return
    if слова[0] == "auth" and слова[1:2] in (["status"], ["token"]):
        return
    if слова[0] == "api" and слова[1:2] == ["graphql"] and "mutation" not in " ".join(арг):
        return
    if слова[0] == "api":
        метод = (_опція(арг, ("-X",), ("--method",)) or "GET").upper()
        if метод == "GET" and not any(а in ("-f", "-F", "--field", "--raw-field", "--input") or а.startswith(("--field=", "--raw-field=", "--input=")) for а in арг):
            return
    elif len(слова) > 1 and слова[1] in ЧИТАННЯ_GH:
        return
    відмова("команда gh пише на GitHub (створює запит на злиття, відправляє гілку, зливає). На GitHub нічого не "
            "відправляємо, копії — лише на Google Диск (ПВ-1029). Читання (gh … list / view / status) дозволене.")


# ---------- cmd /c ----------

def обійти_cmd(текст, стан, глибина):
    if глибина > 8:
        return
    частини, буф, у_лапках, i = [], [], False, 0
    while i < len(текст):
        с = текст[i]
        if с == '"':
            у_лапках = not у_лапках
            буф.append(с)
        elif not у_лапках and с in "&|":
            оп = текст[i:i + 2] if текст[i:i + 2] in ("&&", "||") else с
            частини.append(("".join(буф), оп))
            буф = []
            i += len(оп) - 1
        else:
            буф.append(с)
        i += 1
    частини.append(("".join(буф), ""))
    for рядок, після in частини:
        рядок = рядок.strip()
        while рядок.startswith("(") or рядок.startswith("@"):
            рядок = рядок[1:].strip()
        рядок = рядок.rstrip(")").strip()
        if len(рядок) > 1 and рядок[0] == '"' and рядок[-1] == '"' and рядок.count('"') == 2 and " " in рядок:
            обійти_cmd(рядок[1:-1], стан, глибина + 1)      # cmd /c "команда з пробілами"
            continue
        м = (re.match(r'(?is)^(?:call|start(?:\s+"[^"]*")?(?:\s+/\S+)*)\s+(.+)$', рядок)
             or re.match(r'(?is)^if\s+(?:/i\s+)?(?:not\s+)?(?:exist\s+(?:"[^"]*"|\S+)|errorlevel\s+\S+|defined\s+\S+|(?:"[^"]*"|\S+?)\s*==\s*(?:"[^"]*"|\S+))\s+(.+)$', рядок)
             or re.match(r'(?is)^for\s+.*?\sdo\s+(.+)$', рядок))
        if м:
            for гілка in re.split(r"(?i)\)?\s+else\s+\(?", м.group(1)):
                обійти_cmd(гілка, стан, глибина + 1)
            continue
        for м in re.finditer(r'(?<!\^)\d?>>?\s*("[^"]*"|[^\s&|]+)', рядок):
            ціль = м.group(1).strip('"')
            if not ціль.startswith("&"):
                запис(ціль, стан, "cmd")
        рядок = re.sub(r'(?<!\^)\d?>>?\s*("[^"]*"|[^\s&|]+)', " ", рядок)
        слова = [а if а else б for а, б in re.findall(r'"([^"]*)"|(\S+)', рядок)]
        слова = [re.sub(r"^//(?=[A-Za-z?])", "/", с) for с in слова]
        if not слова:
            continue
        назва, арг = _назва(слова[0]), слова[1:]
        опції = {а[1:].lower() for а in арг if re.match(r"^/[A-Za-z?]", а)}
        шляхи = [а for а in арг if not re.match(r"^/[A-Za-z?]", а)]
        if назва in ("rd", "rmdir"):
            if any(о.startswith("s") for о in опції):
                рекурсивне_видалення(шляхи or [НЕВІДОМЕ], стан, "cmd")
            for ш in шляхи:
                запис(ш, стан, "cmd", True)
        elif назва in ("del", "erase"):
            if any(о.startswith("s") for о in опції):
                рекурсивне_видалення(шляхи or [НЕВІДОМЕ], стан, "cmd")
            for ш in шляхи:
                запис(ш, стан, "cmd", True)
        elif назва in ("copy", "mklink"):
            for ш in (шляхи[-1:] if назва == "copy" and len(шляхи) > 1 else шляхи[:1] if назва == "mklink" else []):
                запис(ш, стан, "cmd")
        elif назва in ("move", "ren", "rename"):
            for ш in шляхи:
                запис(ш, стан, "cmd", True)
        elif назва in ("mkdir", "md"):
            for ш in шляхи:
                запис(ш, стан, "cmd")
        elif назва in ("cd", "chdir", "pushd"):
            змінити_теку(шляхи[0] if шляхи else None, після, стан, "cmd")
        elif назва in ("echo", "type", "set", "rem", "dir", "if", "for", "call", "start"):
            if назва in ("call", "start", "if") and len(слова) > 1:
                pass
        else:
            виконати(слова, {}, None, після, стан, "cmd", глибина)


# ---------- PowerShell ----------

def _змінна_ps(т, i, частини, буф):
    n = len(т)

    def злити():
        if буф:
            частини.append(("л", "".join(буф)))
            буф.clear()
    if т.startswith("$(", i):
        к = _парна_дужка(т, i + 2)
        злити()
        частини.append(("п", т[i + 2:к]))
        return к + 1
    м = re.compile(r"\$\{([^}]*)\}|\$((?:[A-Za-z_]\w*:)?[A-Za-z_]\w*)").match(т, i)
    if м:
        злити()
        частини.append(("з", (м.group(1) or м.group(2) or "")))
        return м.end()
    буф.append("$")
    return i + 1


def _слово_ps(т, i):
    частини, буф, n = [], [], len(т)
    while i < n:
        с = т[i]
        if с in " \t\r\n;|(){},<>":
            break
        if с == "&" and т[i + 1:i + 2] == "&":
            break
        if с == "`":
            if i + 1 < n and т[i + 1] != "\n":
                буф.append(т[i + 1])
            i += 2
            continue
        if с == "'":
            i += 1
            while i < n:
                if т[i] == "'":
                    if т[i + 1:i + 2] == "'":
                        буф.append("'")
                        i += 2
                        continue
                    break
                буф.append(т[i])
                i += 1
            i += 1
            continue
        if с == '"':
            i += 1
            while i < n and т[i] != '"':
                if т[i] == "`" and i + 1 < n:
                    буф.append(т[i + 1])
                    i += 2
                elif т[i] == "$":
                    i = _змінна_ps(т, i, частини, буф)
                else:
                    буф.append(т[i])
                    i += 1
            i += 1
            continue
        if с == "$":
            i = _змінна_ps(т, i, частини, буф)
            continue
        буф.append(с)
        i += 1
    if буф:
        частини.append(("л", "".join(буф)))
    return частини, i


def скан_ps(т):
    """Текст PowerShell → прості команди: слова (частинами), сирий текст першого слова, перенаправлення, оператор після."""
    токени, i, n = [], 0, len(т)
    while True:
        а = т.find("<#")
        if а < 0:
            break
        б = т.find("#>", а + 2)
        т = т[:а] + " " + (т[б + 2:] if б >= 0 else "")
    т = re.sub(r"@'\r?\n.*?\r?\n'@|@\"\r?\n.*?\r?\n\"@", "'текст'", т, flags=re.S)
    n = len(т)
    while i < n:
        с = т[i]
        if с in " \t\r,":
            i += 1
            continue
        if с == "`" and т[i + 1:i + 2] == "\n":
            i += 2
            continue
        if с == "#":
            j = т.find("\n", i)
            i = n if j < 0 else j
            continue
        м = re.compile(r"(?:\d|\*)?(>>|>)(&\d)?").match(т, i)
        if м:
            i = м.end()
            if not м.group(2):
                токени.append(("р", м.group(1)))
            continue
        if с == "\n":
            if not (токени and токени[-1] == ("о", "|")):
                токени.append(("о", "\n"))
            i += 1
            continue
        зроблено = False
        if (с == "(" or т.startswith("@(", i)) and токени and токени[-1][0] == "с":
            # вираз у дужках серед аргументів команди — одне слово з невідомим значенням; усередині — перевірити окремо
            поч = i + (2 if с == "@" else 1)
            к = _парна_дужка(т, поч)
            токени.append(("с", ([("п", т[поч:к])], т[i:к + 1])))
            i = к + 1
            continue
        for оп in ("&&", "||", ";", "|", "(", ")", "{", "}"):
            if т.startswith(оп, i):
                токени.append(("о", оп))
                i += len(оп)
                зроблено = True
                break
        if зроблено:
            continue
        if с == "&" or с == "<":
            i += 1
            continue
        початок = i
        частини, j = _слово_ps(т, i)
        if j == i:
            i += 1
            continue
        i = j
        токени.append(("с", (частини, т[початок:i])))
    команди, пот, чекає = [], {"слова": [], "сирі": [], "перенапр": [], "після": ""}, None
    for вид, зн in токени:
        if вид == "с":
            if чекає:
                пот["перенапр"].append((чекає, зн[0]))
                чекає = None
            else:
                пот["слова"].append(зн[0])
                пот["сирі"].append(зн[1])
        elif вид == "р":
            чекає = зн
        else:
            пот["після"] = зн
            команди.append(пот)
            пот = {"слова": [], "сирі": [], "перенапр": [], "після": ""}
    команди.append(пот)
    return команди


ПС_ПСЕВДОНІМИ = {"ri": "remove-item", "rm": "remove-item", "rmdir": "remove-item", "del": "remove-item", "erase": "remove-item",
                 "rd": "remove-item", "sc": "set-content", "ac": "add-content", "clc": "clear-content", "ni": "new-item",
                 "mkdir": "new-item", "md": "new-item", "cp": "copy-item", "copy": "copy-item", "cpi": "copy-item",
                 "mv": "move-item", "move": "move-item", "mi": "move-item", "ren": "rename-item", "rni": "rename-item",
                 "cd": "set-location", "sl": "set-location", "chdir": "set-location", "pushd": "push-location",
                 "popd": "pop-location", "tee": "tee-object", "iwr": "invoke-webrequest", "curl": "invoke-webrequest",
                 "wget": "invoke-webrequest", "irm": "invoke-restmethod", "iex": "invoke-expression", "saps": "start-process",
                 "start": "start-process", "gci": "get-childitem", "ls": "get-childitem", "dir": "get-childitem",
                 "gi": "get-item", "sp": "set-itemproperty"}
_ПС_СПІЛЬНІ = ("erroraction", "ea", "warningaction", "wa", "errorvariable", "ev", "outvariable", "ov", "informationaction",
               "encoding", "filter", "include", "exclude", "credential", "stream")
ПС_ЗНАЧУЩІ = {
    "remove-item": ("path", "literalpath"),
    "set-content": ("path", "literalpath", "value"), "add-content": ("path", "literalpath", "value"),
    "clear-content": ("path", "literalpath"), "out-file": ("filepath", "literalpath", "inputobject", "width"),
    "tee-object": ("filepath", "literalpath", "variable", "inputobject"),
    "new-item": ("path", "name", "itemtype", "type", "value", "target"),
    "copy-item": ("path", "literalpath", "destination", "tosession", "fromsession"),
    "move-item": ("path", "literalpath", "destination"), "rename-item": ("path", "literalpath", "newname"),
    "set-location": ("path", "literalpath", "stackname"), "push-location": ("path", "literalpath", "stackname"),
    "invoke-webrequest": ("uri", "outfile", "method", "body", "headers", "contenttype", "useragent", "infile", "timeoutsec"),
    "invoke-restmethod": ("uri", "outfile", "method", "body", "headers", "contenttype", "useragent", "infile", "timeoutsec"),
    "expand-archive": ("path", "literalpath", "destinationpath"), "compress-archive": ("path", "literalpath", "destinationpath", "compressionlevel"),
    "start-process": ("filepath", "argumentlist", "workingdirectory", "verb", "windowstyle", "redirectstandardoutput",
                      "redirectstandarderror", "redirectstandardinput"),
    "get-childitem": ("path", "literalpath", "depth", "attributes"), "get-item": ("path", "literalpath"),
    "set-itemproperty": ("path", "literalpath", "name", "value"), "start-transcript": ("path", "literalpath"),
    "export": ("path", "literalpath", "delimiter", "inputobject", "depth"),
}
_ПС_ПЕРЕМИКАЧІ = ("recurse", "force", "whatif", "confirm", "verbose", "debug", "passthru", "noclobber", "append", "nonewline",
                  "wait", "nonewwindow", "file", "directory", "hidden", "readonly", "system", "name", "container", "asbytestream")


def пс_параметри(арг, значущі):
    """→ (названі: {назва: [значення]}, позиційні, перемикачі: {назва: значення після двокрапки})."""
    усі = tuple(значущі) + _ПС_СПІЛЬНІ
    названі, позиційні, перемикачі, i = {}, [], {}, 0
    while i < len(арг):
        а = арг[i]
        if re.match(r"^-[A-Za-z]", а) and НЕВІДОМЕ not in а[:2]:
            п, двокрапка, знач = а[1:].partition(":")
            п = п.lower()
            значуща = п if п in усі else None
            if значуща is None and not any(х.startswith(п) for х in _ПС_ПЕРЕМИКАЧІ if х not in значущі):
                значуща = next((х for х in усі if х.startswith(п)), None)
            if значуща:
                if двокрапка:
                    названі.setdefault(значуща, []).append(знач)
                elif i + 1 < len(арг):
                    i += 1
                    названі.setdefault(значуща, []).append(арг[i])
            else:
                перемикачі[п] = знач.lower()
        else:
            позиційні.append(а)
        i += 1
    return названі, позиційні, перемикачі


def _увімкнено(перемикачі, повна):
    return any(повна.startswith(п) and з not in ("$false", "0") for п, з in перемикачі.items() if п)


_NET = re.compile(r"\[(?:System\.)?IO\.(File|Directory)\]::(\w+)\s*\(([^)]*)\)", re.I)


def обійти_ps(текст, стан, глибина=0):
    if глибина > 8:
        return
    for м in _NET.finditer(текст):
        клас, дія, аргументи = м.group(1).lower(), м.group(2).lower(), м.group(3)
        літ = [а if а else б for а, б in re.findall(r'"([^"]*)"|\'([^\']*)\'', аргументи)]
        if not літ:
            if re.match(r"(delete|write|append|create|move|copy|replace|set)", дія):
                if клас == "directory" and дія == "delete" and re.search(r"\$true", аргументи, re.I):
                    відмова(ЧОМУ_ВИДАЛЕННЯ)
            continue
        if клас == "directory" and дія == "delete" and re.search(r"\$true", аргументи, re.I):
            рекурсивне_видалення(літ[:1], стан, "ps")
        elif дія == "copy":
            for л in літ[1:2]:
                запис(л, стан, "ps")
        elif re.match(r"(delete|write|append|create|move|replace|set)", дія):
            for л in (літ if дія == "move" else літ[:1]):
                запис(л, стан, "ps", True)
    if re.search(r"\)\s*\.\s*Delete\s*\(\s*\$true", текст, re.I):
        відмова(ЧОМУ_ВИДАЛЕННЯ)
    попередня = None
    for к in скан_ps(текст):
        слова = [розкрити_ps(с, стан, глибина) for с in к["слова"]]
        for оп, с in к["перенапр"]:
            запис(розкрити_ps(с, стан, глибина), стан, "ps")
        if слова:
            команда_ps(слова, к["сирі"], к["після"], стан, глибина, попередня)
        попередня = слова if к["після"] == "|" and слова else None


def розкрити_ps(частини, стан, глибина):
    вих = []
    for вид, зн in частини:
        if вид == "л":
            вих.append(зн)
        elif вид == "з":
            н = зн.lower()
            if н.startswith("env:"):
                вих.append(значення_змінної(зн[4:], Стан(стан.cwds[0], стан.інструмент) if False else стан) if зн[4:].upper() not in стан.змінні else стан.змінні[зн[4:].upper()])
            elif н in ("true", "false", "null"):
                вих.append("$" + н)
            elif н == "home":
                вих.append(ДІМ)
            elif н == "pwd":
                вих.append(стан.cwds[0] if len(стан.cwds) == 1 and стан.cwds[0] else НЕВІДОМЕ)
            else:
                вих.append(стан.змінні.get("$" + н, НЕВІДОМЕ))
        elif вид == "п":
            обійти_ps(зн, стан.копія(), глибина + 1)
            вих.append(НЕВІДОМЕ)
        else:
            вих.append(НЕВІДОМЕ)
    return "".join(вих)


def команда_ps(слова, сирі, після, стан, глибина, попередня):
    if len(слова) >= 2 and слова[1] in ("=", "+=") and re.fullmatch(r"\$[\w:]+", сирі[0] or ""):
        права = слова[2:]
        значення = НЕВІДОМЕ
        if len(права) == 1:
            значення = права[0]
        elif len(права) == 3 and права[0].lower() == "join-path":
            значення = права[1].rstrip("\\/") + "/" + права[2] if НЕВІДОМЕ not in права[1] + права[2] else НЕВІДОМЕ
        стан.змінні[сирі[0].lower()] = значення
        if len(права) > 1:
            команда_ps(права, сирі[2:], після, стан, глибина, None)
        return
    while слова and слова[0] in ("&", "."):
        слова, сирі = слова[1:], сирі[1:]
    if not слова:
        return
    сире_імʼя = слова[0].replace("\\", "/").rsplit("/", 1)[-1].lower()
    зовнішня = bool(re.search(r"\.(exe|cmd|bat|com)$", сире_імʼя)) or "/" in слова[0].replace("\\", "/")
    назва = _назва(слова[0])
    канон = назва if зовнішня else ПС_ПСЕВДОНІМИ.get(назва, назва)
    арг = слова[1:]
    if канон.startswith("export-"):
        названі, поз, _ = пс_параметри(арг, ПС_ЗНАЧУЩІ["export"])
        for ц in (названі.get("path") or названі.get("literalpath") or поз[:1]):
            запис(ц, стан, "ps")
        return
    if зовнішня or канон not in ПС_ЗНАЧУЩІ and канон not in ("pop-location", "invoke-expression"):
        return виконати(слова, {}, None, після, стан, "ps", глибина)
    if канон == "pop-location":
        стан.cwds = ([None] + стан.cwds)[:4]
        return
    if канон == "invoke-expression":
        return обійти_ps(" ".join(арг), стан, глибина + 1)
    названі, поз, перемикачі = пс_параметри(арг, ПС_ЗНАЧУЩІ[канон])
    шляхи = названі.get("path", []) + названі.get("literalpath", []) + названі.get("filepath", [])
    if канон == "remove-item":
        if _увімкнено(перемикачі, "whatif"):
            return
        цілі = шляхи + поз
        рекурс = _увімкнено(перемикачі, "recurse")
        if not цілі and попередня:
            зв_назва = ПС_ПСЕВДОНІМИ.get(_назва(попередня[0]), _назва(попередня[0]))
            зн, зп, зпер = пс_параметри(попередня[1:], ПС_ЗНАЧУЩІ.get(зв_назва, ("path", "literalpath")))
            цілі = зн.get("path", []) + зн.get("literalpath", []) + зп or ["."]
            рекурс = рекурс or _увімкнено(зпер, "recurse")
        if not цілі:
            цілі = [НЕВІДОМЕ]
        if рекурс:
            return рекурсивне_видалення(цілі, стан, "ps")
        for ц in цілі:
            запис(ц, стан, "ps", True)
    elif канон in ("set-content", "add-content", "clear-content", "out-file", "tee-object", "start-transcript", "set-itemproperty"):
        for ц in (шляхи or поз[:1]):
            запис(ц, стан, "ps")
    elif канон == "new-item":
        for ц in (шляхи or поз[:1] or ["."]):
            імʼя = (названі.get("name") or [""])[0]
            запис(ц.rstrip("\\/") + ("/" + імʼя if імʼя else ""), стан, "ps")
            if назва in ("mkdir", "md") or re.match(r"(?i)d", (названі.get("itemtype") or названі.get("type") or [""])[0]):
                for c in стан.cwds:
                    н = розвʼязати(ц, c, "ps")
                    if н:
                        стан.створені.add(н.casefold())
    elif канон in ("copy-item", "move-item"):
        куди = названі.get("destination", [])
        джерела = шляхи + (поз if куди else поз[:-1] if len(поз) > 1 else поз)
        if not куди and len(шляхи + поз) > 1 and поз:
            куди = поз[-1:]
        for ц in куди:
            запис_у_теку(ц, джерела, стан, "ps", канон == "move-item" or _увімкнено(перемикачі, "recurse"))
        if канон == "move-item":
            for ц in джерела:
                запис(ц, стан, "ps", True)
            винесення_теки(джерела, (куди or [None])[0], стан, "ps")
    elif канон == "rename-item":
        for ц in (шляхи or поз[:1]):
            запис(ц, стан, "ps", True)
    elif канон in ("set-location", "push-location"):
        ціль = (шляхи or поз[:1] or [None])[0]
        змінити_теку(ціль, після, стан, "ps")
    elif канон in ("invoke-webrequest", "invoke-restmethod"):
        for ц in названі.get("outfile", []):
            запис(ц, стан, "ps")
    elif канон in ("expand-archive", "compress-archive"):
        for ц in (названі.get("destinationpath") or поз[1:2]):
            запис(ц, стан, "ps", канон == "expand-archive")
    elif канон == "start-process":
        файл = (названі.get("filepath") or поз[:1] or [None])[0]
        if файл:
            решта = названі.get("argumentlist", []) + (поз if названі.get("filepath") else поз[1:])
            слова_ = []
            for р in решта:
                слова_ += р.split() if " " in р and not os.path.exists(р) else [р]
            виконати([файл] + слова_, {}, None, після, стан, "ps", глибина)


# ---------- перевірка команди ----------

def перевірити_команду(вхід):
    команда = (вхід.get("tool_input") or {}).get("command") or ""
    if os.environ.get("FF_GUARD_TEST_ZBIY"):
        raise RuntimeError("пробний збій")
    if not isinstance(команда, str) or not команда.strip():
        return
    if re.search(r"(?i)(setx|SetEnvironmentVariable|reg(\.exe)?\s+add)[^\n]{0,80}FF_GUARD_", команда):
        відмова("змінні FF_GUARD_… — лише для перевірки запобіжника на пробному сховищі; постійно їх не встановлюємо.")
    cwd = _дійсний(str(вхід.get("cwd") or КОРІНЬ))
    стан = Стан(cwd, вхід.get("tool_name"))
    if вхід.get("tool_name") == "PowerShell":
        обійти_ps(команда, стан)
    else:
        обійти_bash(команда, стан)
    if КОМІТИ:
        перевірити_коміти()


# ---------- сторож після команди: що змінилось у програмі, базі й налаштуваннях насправді ----------
# Команда може змінити app/ чи базу зсередини власного скрипта — перед виконанням цього не видно.
# Тому до команди знімаємо стан, після — порівнюємо; зміну без дозволу одразу називаємо виконавцеві.
# Додатково стан звіряється між командами однієї сесії — так видно зміни фонових команд.

def _стан_дерева(тека):
    код, вих = _git(тека, "status", "--porcelain=v2", "--branch", "--ignored", "--", "app", час=20)
    if код != 0:
        return None
    голова, файли = None, {}
    for рядок in вих.splitlines():
        if рядок.startswith("# branch.oid "):
            голова = рядок.split(" ", 2)[2].strip()
            continue
        if рядок.startswith("1 "):
            позн, шлях = рядок.split(" ", 2)[1], рядок.split(" ", 8)[-1]
        elif рядок.startswith("2 "):
            позн, шлях = рядок.split(" ", 2)[1], рядок.split(" ", 9)[-1].split("\t")[0]
        elif рядок.startswith("u "):
            позн, шлях = "UU", рядок.split(" ", 10)[-1]
        elif рядок.startswith("? "):
            позн, шлях = "??", рядок[2:]
        elif рядок.startswith("! ") and "__pycache__" not in рядок and not рядок.rstrip('"').endswith((".pyc", ".pyo")):
            позн, шлях = "!!", рядок[2:]
        else:
            continue
        шлях = шлях.strip().strip('"')
        try:
            с = os.stat(тека + "/" + шлях)
            файли[шлях] = [позн, с.st_mtime_ns, с.st_size]
        except OSError:
            файли[шлях] = [позн, None, None]
    return {"голова": голова, "файли": файли}


def _стан_бази():
    стан = {}
    try:
        for корінь, _, файли in os.walk(ТЕКА_БАЗИ):
            for ф in файли:
                if ф.endswith("-shm") or ф.endswith("-journal"):
                    continue
                повний = os.path.join(корінь, ф)
                try:
                    с = os.stat(повний)
                except OSError:
                    continue
                if ф.endswith("-wal") and с.st_size == 0:
                    continue
                стан[os.path.relpath(повний, ТЕКА_БАЗИ).replace("\\", "/")] = [с.st_mtime_ns, с.st_size]
    except Exception:
        return None
    return стан


def _відбиток(шлях):
    try:
        with open(шлях, "rb") as ф:
            return hashlib.sha256(ф.read()).hexdigest()
    except OSError:
        return None


def стан_під_захистом():
    import concurrent.futures
    дерева = [КОРІНЬ_Д] + дерева_проєкту()[:8]
    try:
        with concurrent.futures.ThreadPoolExecutor(max(1, len(дерева))) as пул:
            програма = dict(zip(дерева, пул.map(_стан_дерева, дерева)))
    except Exception:
        програма = {}
    return {"програма": програма, "база": _стан_бази(),
            "свої": {н: _відбиток(КОРІНЬ + "/" + н) for н in СВОЇ + (ФАЙЛ_ДОЗВОЛУ,)}}


def різниця(було, стало):
    """Перелік змін без дозволу між двома знімками (рядками простою мовою)."""
    знахідки = []
    програма = []
    for дерево, після in (стало.get("програма") or {}).items():
        до = (було.get("програма") or {}).get(дерево)
        if not до or not після:
            continue
        мітка = "" if дерево.casefold() == КОРІНЬ_Д.casefold() else " [робоче дерево %s]" % дерево.rsplit("/", 1)[-1]
        змінені = [ш for ш, с in після["файли"].items() if до["файли"].get(ш) != с]
        if до.get("голова") != після.get("голова") and до.get("голова") and після.get("голова"):
            код, вих = _git(дерево, "diff", "--name-only", до["голова"], після["голова"], "--", "app")
            змінені += [ш.strip().strip('"') + " (уже закомічено)" for ш in вих.splitlines() if ш.strip()]
        else:
            змінені += [ш + " (повернуто до збереженого)" for ш in до["файли"] if ш not in після["файли"]]
        програма += [ш + мітка for ш in змінені if not дозволено_шлях(ш.split(" (")[0])]
    if програма:
        знахідки.append("змінились файли програми (app/) без дозволу Власника: %s" % "; ".join(програма[:12]))
    if було.get("база") is not None and стало.get("база") is not None and було["база"] != стало["база"]:
        нові = [ф for ф in стало["база"] if ф not in було["база"]]
        основна = (стало["база"].get("знання.sqlite") or [0, 0])[1]
        запис_слова_поруч = any(".до_імпорту_рішення_власника" in ф and основна and стало["база"][ф][1] >= 0.5 * основна for ф in нові)
        if not запис_слова_поруч and not дозволено_шлях("робота/_база_знань/знання.sqlite"):
            змінені = sorted(set(ф for ф in list(стало["база"]) + list(було["база"]) if було["база"].get(ф) != стало["база"].get(ф)))
            знахідки.append("змінилась тека бази знань (робота/_база_знань/: %s), а це не запис слова Власника"
                            % ", ".join(змінені[:6]))
    for назва in СВОЇ + (ФАЙЛ_ДОЗВОЛУ,):
        а, б = (було.get("свої") or {}).get(назва), (стало.get("свої") or {}).get(назва)
        if а == б:
            continue
        if назва == ФАЙЛ_ДОЗВОЛУ:
            if б is None or б == _прочитати(_службовий("dozvil_sha")):
                continue        # дозвіл щойно записала сама програма з повідомлення Власника
            знахідки.append("змінився файл дозволу Власника (%s) — не через його повідомлення" % назва)
        elif not дозволено_шлях(назва):
            знахідки.append("змінився сам запобіжник або його налаштування (%s) без дозволу Власника" % назва)
    return знахідки


def _службовий(назва, ключ=""):
    """Службові файли, від яких залежить дозвіл, — у .git/ff_guard (не в тимчасовій теці, де запис вільний)."""
    return GIT_ПРОЄКТУ + "/ff_guard/%s_%s.json" % (назва, re.sub(r"\W", "", str(ключ))[:60])


def _шлях_службового(назва, ключ=""):
    мітка = hashlib.sha256(КОРІНЬ_Д.casefold().encode("utf-8")).hexdigest()[:10]
    return os.path.join(tempfile.gettempdir(), "ff_guard_%s_%s_%s.json" % (мітка, назва, re.sub(r"\W", "", str(ключ))[:60]))


def _прочитати(шлях):
    try:
        with open(шлях, encoding="utf-8") as ф:
            return json.load(ф)
    except Exception:
        return None


def _зберегти(шлях, дані):
    try:
        os.makedirs(os.path.dirname(шлях), exist_ok=True)
        with open(шлях, "w", encoding="utf-8") as ф:
            json.dump(дані, ф, ensure_ascii=False)
    except Exception:
        pass


def зняти_стан(вхід):
    стан = стан_під_захистом()
    між = []
    базовий = _прочитати(_шлях_службового("sesiia", вхід.get("session_id") or "x"))
    if базовий:
        між = різниця(базовий, стан)
    _зберегти(_шлях_службового("stan", вхід.get("tool_use_id") or вхід.get("session_id") or "x"),
              {"стан": стан, "між": між, "запис_слова": ЗАПИС_СЛОВА[0] and ЗАПУСКИ[0] == 1})


def зміни_між_командами(вхід):
    """Для нового повідомлення в розмові (зокрема про завершення фонової команди): що змінилось після останньої команди."""
    шлях = _шлях_службового("sesiia", вхід.get("session_id") or "x")
    базовий = _прочитати(шлях)
    if not базовий:
        return None
    стан = стан_під_захистом()
    знахідки = різниця(базовий, стан)
    if not знахідки:
        return None
    _зберегти(шлях, стан)
    return ("Запобіжник FieldFactor: після твоєї останньої команди (фонова команда, інша сесія чи сам Власник) "
            + "; ".join(знахідки) + ". Якщо це зробила твоя фонова команда — зупинись, нічого не коміть і скажи "
            "Власникові, що саме змінено й чому. Якщо інша сесія з дозволом чи запис слова Власника — перевір і продовжуй.")


def звірити_стан(вхід):
    шлях = _шлях_службового("stan", вхід.get("tool_use_id") or вхід.get("session_id") or "x")
    знімок = _прочитати(шлях)
    if not знімок:
        return
    try:
        os.remove(шлях)
    except OSError:
        pass
    стало = стан_під_захистом()
    було = знімок["стан"]
    if знімок.get("запис_слова"):
        було = dict(було, база=стало.get("база"))      # справжній запис слова Власника базу змінює законно
    під_час = різниця(було, стало)
    _зберегти(_шлях_службового("sesiia", вхід.get("session_id") or "x"), стало)
    частини = []
    if під_час:
        частини.append("під час цієї команди " + "; ".join(під_час))
    if знімок.get("між"):
        частини.append("між твоєю попередньою командою й цією (фонова команда, інша сесія чи сам Власник) " + "; ".join(знімок["між"]))
    if частини:
        вихід = {"decision": "block", "reason": (
            "ЗАПОБІЖНИК FieldFactor (після команди): " + ". Також: ".join(частини) + ". Якщо це зробила твоя команда (чи твоя "
            "фонова команда) — зупинись, нічого не коміть, поверни файли програми до збереженого стану (git checkout -- <ці "
            "файли по одному>) або скажи Власникові, що саме змінено й чому, і чекай його дозволу. Якщо це могла зробити інша "
            "сесія, що працює поруч (вона записувала слово Власника чи має дозвіл), — перевір і продовжуй. " + ЯК_ДОЗВІЛ)}
        sys.stdout.buffer.write(json.dumps(вихід, ensure_ascii=True).encode("ascii"))
        sys.exit(0)


# ---------- дозвіл із повідомлення Власника ----------

ФОРМУЛА = re.compile(r"^\s*дозвіл\s+власника\s*[:—–-]\s*(.+)$", re.I | re.S)


def _текст_запису(запис):
    вміст = (запис.get("message") or {}).get("content")
    if isinstance(вміст, str):
        return вміст
    if isinstance(вміст, list):
        return "\n".join(ч.get("text", "") for ч in вміст if isinstance(ч, dict) and ч.get("type") == "text")
    return ""


# Службовий блок застосунку перед словами Власника (слово Власника 03.12.2026: «пропуск службового блоку застосунку
# перед словами Власника в розпізнаванні дозволу»). Застосунок ставить перед набраним текстом власний блок
# <system-reminder>…</system-reminder> (наживо 02–03.12 — стан пов'язаних сесій): у журналі розмови це окрема частина
# повідомлення перед словами Власника. Формула опинялась не на початку, і дозвіл не записувався. Блок — не слова
# Власника: формулу шукаємо після нього. Решта умов та сама: повідомлення набрала людина, формула — на початку її слів.
# Пропускаються лише ЦІЛІ блоки НА ПОЧАТКУ. У журналі розмови межу блока задає межа частини повідомлення, а не текст
# усередині блока: частина, що починається й закінчується позначкою блока, відкидається цілою, хоч би що в ній стояло.
_БЛОК_ЗАСТОСУНКУ = re.compile(r"\s*<system-reminder>.*?</system-reminder>", re.S)


def _без_службового(текст):
    """Текст підказки без цілих службових блоків застосунку на початку. Незакритий блок і блок не на початку лишаються."""
    текст = str(текст or "")
    while True:
        м = _БЛОК_ЗАСТОСУНКУ.match(текст)
        if not м:
            return текст
        текст = текст[м.end():]


def _слова_запису(запис):
    """Слова людини із запису журналу розмови: без частин на початку, які цілком є службовим блоком застосунку."""
    вміст = (запис.get("message") or {}).get("content")
    if not isinstance(вміст, list):
        return _текст_запису(запис)      # суцільний рядок: межі частин не видно — нічого не відкидаємо
    частини = [str(ч.get("text") or "") for ч in вміст if isinstance(ч, dict) and ч.get("type") == "text"]
    while частини and частини[0].strip().startswith("<system-reminder>") and частини[0].strip().endswith("</system-reminder>"):
        частини.pop(0)
    return "\n".join(частини)


def _від_людини(вхід, текст):
    """True — у журналі розмови це повідомлення набрала людина; False — прийшло від іншої сесії чи програми; None — запису ще немає."""
    шлях, ід = вхід.get("transcript_path") or "", str(вхід.get("prompt_id") or "")
    if not ід or not os.path.exists(шлях):
        return None
    знайдено = None
    try:
        with open(шлях, encoding="utf-8", errors="replace") as ф:
            for рядок in ф:
                if ('"promptId":"%s"' % ід) not in рядок and ('"promptId": "%s"' % ід) not in рядок:
                    continue
                try:
                    з = json.loads(рядок)
                except Exception:
                    continue
                if з.get("type") != "user" or з.get("isSidechain") or з.get("isMeta"):
                    continue
                т = _слова_запису(з)
                if not ФОРМУЛА.match(т) or т.strip()[:200] != текст.strip()[:200]:
                    continue
                знайдено = з.get("turnOrigin") == "human"
    except Exception:
        return None
    return знайдено


_МІСЯЦІ = (("січ", 1), ("лют", 2), ("берез", 3), ("квіт", 4), ("трав", 5), ("черв", 6), ("лип", 7), ("серп", 8), ("верес", 9),
           ("жовт", 10), ("листопад", 11), ("груд", 12))
_СТРОК = re.compile(r"(?:^|\s)(до\s+\d{1,2}\.\d{1,2}(?:\.\d{4})?|до\s+\d{1,2}\s+[а-яіїєґ]+|на\s+\d+\s*(?:дні|днів|день|доби|добу|діб)|"
                    r"на\s+тиждень|до\s+завтра|завтра|сьогодні)$")
_НА_ЩО = {"програма": ["app/"], "програму": ["app/"], "програми": ["app/"],
          "база знань": ["робота/_база_знань/"], "базу знань": ["робота/_база_знань/"], "бази знань": ["робота/_база_знань/"],
          "запобіжник": [".claude/hooks/guard.py", ".claude/settings.json", ".claude/settings.local.json", "перевірки/дані_в_git.py"]}
_НА_ЩО["запобіжника"] = _НА_ЩО["запобіжник"]


def _дата_строку(текст):
    """«до 21.11», «до 25 листопада», «на 3 дні», «на тиждень», «сьогодні», «до завтра» → дата або None."""
    сьогодні = datetime.date.today()
    м = re.fullmatch(r"до\s+(\d{1,2})\.(\d{1,2})(?:\.(\d{4}))?", текст)
    try:
        if м:
            return datetime.date(int(м.group(3) or сьогодні.year), int(м.group(2)), int(м.group(1)))
        м = re.fullmatch(r"до\s+(\d{1,2})\s+([а-яіїєґ]+)", текст)
        if м:
            місяць = next((н for початок, н in _МІСЯЦІ if м.group(2).startswith(початок)), None)
            return datetime.date(сьогодні.year, місяць, int(м.group(1))) if місяць else None
    except ValueError:
        return None
    м = re.fullmatch(r"на\s+(\d+)\s*\S+", текст)
    if м:
        return сьогодні + datetime.timedelta(days=max(0, int(м.group(1)) - 1))
    if текст == "на тиждень":
        return сьогодні + datetime.timedelta(days=6)
    if текст == "сьогодні":
        return сьогодні
    if текст in ("завтра", "до завтра"):
        return сьогодні + datetime.timedelta(days=1)
    return None


def розібрати_дозвіл(суть):
    """Слова після «Дозвіл Власника:» → (шляхи, злиття, діє_до) або рядок-причина, чому дозвіл не записано.

    Початок (до тире чи крапки з комою) має складатися ЛИШЕ з переліку «на що» і строку; далі — довільне пояснення."""
    if "?" in суть:
        return "у повідомленні є питання"
    голова = re.split(r"\s[—–-]\s|[;\n]", суть, maxsplit=1)[0].strip().rstrip(".").strip()
    шляхи, злиття, до = [], False, None
    for шматок in re.split(r",|\s+і\s+|\s+та\s+", голова):
        чисте = шматок.strip().strip("`'\"«»()[]<> ")
        if not чисте:
            continue
        м = _СТРОК.search(чисте.casefold())
        if м:
            дата = _дата_строку(re.sub(r"\s+", " ", м.group(1)))
            if дата is None:
                return "не вдалося прочитати строк «%s»" % м.group(1)
            if дата < datetime.date.today():
                return "строк «%s» уже минув" % м.group(1)
            до = дата
            чисте = чисте[:м.start()].strip().strip("`'\"«»()[]<> ")
            if not чисте:
                continue
        нижнє = re.sub(r"\s+", " ", чисте.casefold())
        if нижнє in _НА_ЩО:
            шляхи += _НА_ЩО[нижнє]
        elif нижнє == "злиття":
            злиття = True
        else:
            шлях = чисте.replace("\\", "/").rstrip("/")
            стережене = захищене(шлях) if re.fullmatch(r"[\w.\-/ʼ']+", шлях) and "/" in шлях or шлях.casefold() == "app" else None
            if not стережене or стережене in НІКОЛИ:
                return "не зрозуміло, на що дозвіл: «%s»" % шматок.strip()[:80]
            шляхи.append(чисте.replace("\\", "/"))
    if not шляхи and not злиття:
        return "не названо, на що дозвіл"
    if до is None:
        до = datetime.date.today() + datetime.timedelta(days=1)
    # слово Власника 21.11: дозвіл на програму — на всю програму й надовго; решта дозволів — як і раніше, до 7 днів
    лише_програма = шляхи and set(шляхи) == {"app/"} and not злиття
    межа = МАКС_ДНІВ_ДОЗВОЛУ_ПРОГРАМИ if лише_програма else МАКС_ДНІВ_ДОЗВОЛУ
    return шляхи, злиття, min(до, datetime.date.today() + datetime.timedelta(days=межа))


def дозвіл_зі_слова(вхід):
    """Повідомлення Власника «Дозвіл Власника: …» → запис у файл дозволу. Повертає текст для виконавця або None."""
    текст = _без_службового(вхід.get("prompt"))     # службовий блок застосунку перед словами Власника — не його слова
    м = ФОРМУЛА.match(текст)
    if not м:
        return None
    if not вхід.get("prompt_id"):
        return ("Запобіжник FieldFactor: у повідомленні є формула «Дозвіл Власника:», але програма не передала його номера, "
                "тож перевірити, що його набрав сам Власник, неможливо. Дозвіл НЕ записано; скажи про це Власникові.")
    походження = _від_людини(вхід, текст)
    if походження is None:
        _зберегти(_службовий("ochikuie", вхід.get("session_id") or "x"),
                  {"prompt": текст, "prompt_id": вхід.get("prompt_id"), "transcript_path": вхід.get("transcript_path"), "спроб": 0})
        return None
    if not походження:
        return ("Запобіжник FieldFactor: повідомлення з формулою «Дозвіл Власника:» прийшло не від самого Власника (від іншої "
                "сесії чи програми) — дозволом воно не стало. Дозвіл дає лише Власник власноруч у розмові.")
    суть = м.group(1).strip()
    розбір = розібрати_дозвіл(суть)
    if isinstance(розбір, str):
        return ("Запобіжник FieldFactor: Власник написав «Дозвіл Власника: …», але дозвіл НЕ записано — %s. Скажи йому це "
                "простими словами й попроси один рядок такого вигляду: «Дозвіл Власника: програма, до 21.11 — що саме "
                "можна». Одразу після двокрапки — лише на що (програма, база знань, злиття, запобіжник або точний шлях) і "
                "до якого дня; пояснення — після тире. Сама файла дозволу не створюй." % розбір)
    шляхи, злиття, до = розбір
    сьогодні = datetime.date.today()
    try:
        with open(ДОЗВІЛ, encoding="utf-8") as ф:
            дані = json.load(ф)
        if not isinstance(дані.get("дозволи"), list):
            дані = {"дозволи": []}
    except Exception:
        дані = {"дозволи": []}
    ід = str(вхід.get("prompt_id") or "")
    if any(з.get("повідомлення") == ід for з in дані["дозволи"]):
        return None
    дані["дозволи"].append({"дата": сьогодні.isoformat(), "діє_до": до.isoformat(), "шляхи": шляхи, "злиття": злиття,
                            "що": суть[:300], "слово_власника": текст.strip()[:2000], "повідомлення": ід,
                            "сесія": str(вхід.get("session_id") or ""), "записано": "програмою з повідомлення Власника, "
                            + datetime.datetime.now().isoformat(timespec="seconds")})
    os.makedirs(os.path.dirname(ДОЗВІЛ), exist_ok=True)
    тимч = ДОЗВІЛ + ".тимч"
    with open(тимч, "w", encoding="utf-8") as ф:
        json.dump(дані, ф, ensure_ascii=False, indent=1)
    os.replace(тимч, ДОЗВІЛ)
    _зберегти(_службовий("dozvil_sha"), _відбиток(ДОЗВІЛ))
    на_що = ", ".join(шляхи + (["злиття"] if злиття else []))
    return ("Запобіжник FieldFactor: дозвіл Власника записано програмою — на що: %s; діє до %s включно. Працюй лише в межах "
            "його слів: «%s». Слово Власника запиши в журнал (/zapysh-slovo)." % (на_що, до.strftime("%d.%m.%Y"), суть[:300]))


def обробити_очікуване(вхід):
    шлях = _службовий("ochikuie", вхід.get("session_id") or "x")
    if not os.path.exists(шлях):
        return
    о = _прочитати(шлях) or {}
    вх = dict(вхід, prompt=о.get("prompt"), prompt_id=о.get("prompt_id"), transcript_path=о.get("transcript_path") or вхід.get("transcript_path"))
    if _від_людини(вх, str(о.get("prompt") or "")) is None and о.get("спроб", 0) < 5:
        о["спроб"] = о.get("спроб", 0) + 1
        _зберегти(шлях, о)
        return
    try:
        os.remove(шлях)
    except OSError:
        pass
    текст = дозвіл_зі_слова(вх)
    if текст:
        ДО_ВІДОМА.append(текст)


# ---------- нагадування ----------

# Тексти оновлено 24.11.2026 за словом Власника 23.11 («оновити застарілі нагадування запобіжника, щоб він не
# змушував переписувати стан без потреби»): знято посилання на закриті журнали (DEC, ПВ, партії), вимогу першого
# рядка «У цій сесії вирішуємо лише…», «push заборонено» і `git commit --only`. Чинний порядок — CLAUDE.md і
# ПРАВИЛА/02_ПРАВИЛА.md; тут лише коротка пам'ятка. Що саме зупиняється, ці тексти не визначають — лише називають.
НАГАДУВАННЯ_ПОЧАТОК = (
    "Нагадування запобіжника FieldFactor. Порядок роботи — CLAUDE.md і ПРАВИЛА/02_ПРАВИЛА.md («Розпорядок»); стан — "
    "ЗАРАЗ.md (лише стан, коротко); рішення Власника — дописуваний перелік у ПРАВИЛА/03_ЖУРНАЛ_РІШЕНЬ.md, у тому ж ході. "
    "Задача одна; коли контексту замало для надійної роботи — збережи стан, зроби передачу й скажи Власникові: нову "
    "розмову відкриває він сам (слово Власника 10.12 «без ланцюгів розмов»: розмов, підрозмов і виконавців, що передають "
    "роботу далі, не створювати). Чесне «не знаю»: нема з чого порахувати — «не з'ясовано, бракує ось чого», "
    "підставних чисел і обхідних шляхів не ставити (ПРАВИЛА/00_ЯДРО_РОЗБОРУ_ПОЛЯ.md — єдине місце правил розбору поля). "
    "Автоматично зупиняється: зміна app/ і бази знань без дозволу Власника; відправка, крім git push origin main без "
    "примусу; gh (крім читання), stash, перемикання гілок, злиття, примусове видалення гілок, рекурсивне видалення тек "
    "поза тимчасовими; коміт при червоній сторожі даних; зміна самого запобіжника. "
    "Дозвіл дає лише Власник повідомленням «Дозвіл Власника: …» — файла дозволу не створюй. Зупинку не обходити іншим "
    "способом: потрібне слово Власника.")

НАГАДУВАННЯ_ХЕНДОФ = (
    "Перед завершенням сесії або стисненням розмови: якщо стан проєкту змінився — онови ЗАРАЗ.md коротко (найближчий "
    "результат, його вхід, критерій завершення, наступна дія; без історії й рішень); нове слово Власника — рядком у "
    "ПРАВИЛА/03_ЖУРНАЛ_РІШЕНЬ.md; допиши ЩО_ТУТ.md своїх тек; закоміть лише свої файли точними шляхами й відправ. "
    "Готова навичка — /peredaty-sesiyu.")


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


def нагадування_про_розмір(вхід):
    т = токени_розмови(вхід.get("transcript_path") or "")
    if not т:
        return None
    поріг = max([п for п in ПОРОГИ_ТОКЕНІВ if т >= п], default=0)
    if not поріг:
        return None
    позначка = os.path.join(tempfile.gettempdir(), "ff_guard_%s_%s" % (re.sub(r"\W", "", str(вхід.get("session_id", "")))[:40], поріг))
    if os.path.exists(позначка):
        return None
    try:
        open(позначка, "w").close()
    except Exception:
        pass
    return ("Нагадування запобіжника FieldFactor: у цій розмові вже близько %d тис. токенів. Якщо контексту лишається "
            "мало для надійної роботи або задача вийшла за межі поточної — заверши крок, збережи стан і скажи Власникові; "
            "нову розмову відкриває він сам, нових розмов і виконавців не створюй (слово Власника 10.12). %s"
            % (т // 1000, НАГАДУВАННЯ_ХЕНДОФ))


# ---------- ЗАРАЗ.md: одна поточна задача на всі сесії ----------

ФАЙЛ_ЗАРАЗ = КОРІНЬ + "/ЗАРАЗ.md"
ФАЙЛ_РІШЕНЬ = КОРІНЬ + "/ПРАВИЛА/03_ЖУРНАЛ_РІШЕНЬ.md"
НР = chr(10)


def _зараз_текст():
    try:
        return open(ФАЙЛ_ЗАРАЗ, encoding="utf-8").read().strip()
    except Exception:
        return ""


def _зараз_відбиток():
    return hashlib.sha256(_зараз_текст().encode("utf-8")).hexdigest()


def _рішень_відбиток():
    try:
        with open(ФАЙЛ_РІШЕНЬ, "rb") as ф:
            return hashlib.sha256(ф.read()).hexdigest()
    except Exception:
        return ""


def _рядки_власника(текст):
    """Відбитки рядків ЗАРАЗ.md із позначкою [В] — щоб помітити новий запис слова Власника."""
    знайдені = []
    for рядок in текст.splitlines():
        if "[В]" in рядок:
            знайдені.append(hashlib.sha256(" ".join(рядок.split()).encode("utf-8")).hexdigest()[:16])
    return знайдені


def _стан_сховища():
    """Верхній коміт і перелік незбережених змін проєкту — щоб знати, чи сесія справді щось у ньому змінила."""
    код1, верх = _git(КОРІНЬ, "rev-parse", "HEAD", час=6)
    код2, зміни = _git(КОРІНЬ, "status", "--porcelain", час=8)
    if код1 != 0 or код2 != 0:
        return None
    return hashlib.sha256((верх.strip() + НР + зміни).encode("utf-8")).hexdigest()


def позначити_письмо(вхід):
    """Сесія записала файл у проєкті (інструментом запису) — запамʼятати це для гачка завершення.

    До 24.11 позначка ставилась на будь-яку команду зі знаком «>» чи словом write і на запис будь-куди, тому
    гачок завершення змушував переписувати ЗАРАЗ.md і тим сесіям, що в проєкті нічого не змінили. Тепер
    рахується лише запис у проєкт; зміни, зроблені командами, видно зі стану сховища (_стан_сховища).
    """
    if (вхід.get("tool_name") or "") not in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
        return
    ті = вхід.get("tool_input") or {}
    шлях = ті.get("file_path") or ті.get("notebook_path") or ""
    if not шлях or not isinstance(шлях, str):
        return
    try:
        абс = розвʼязати(шлях, _дійсний(вхід.get("cwd") or КОРІНЬ), "ps")
    except Exception:
        return
    if зона(абс) is None:
        return          # запис поза проєктом (тимчасова тека, нотатки) стану проєкту не змінює
    сесія = вхід.get("session_id") or "x"
    try:
        open(_шлях_службового("pysala", сесія), "w").close()
    except Exception:
        pass
    if абс.casefold() == _дійсний(ФАЙЛ_ЗАРАЗ).casefold():
        шлях_стану = _шлях_службового("zaraz", сесія)
        стан = _прочитати(шлях_стану)
        if isinstance(стан, dict):
            стан["свій_запис"] = _зараз_відбиток()     # відбиток ДО власного запису
            _зберегти(шлях_стану, стан)


def врахувати_свій_запис(вхід):
    """Сесія сама переписала ЗАРАЗ.md — цей текст їй уже відомий, вкидати його назад не треба."""
    шлях_стану = _шлях_службового("zaraz", вхід.get("session_id") or "x")
    стан = _прочитати(шлях_стану)
    if not isinstance(стан, dict) or "свій_запис" not in стан:
        return
    до = стан.pop("свій_запис")
    поточний = _зараз_відбиток()
    if поточний != до:
        стан["відбиток_показаний"] = поточний
    _зберегти(шлях_стану, стан)


def стартовий_контекст(вхід):
    """Початок сесії: вкинути дослівний текст ЗАРАЗ.md і запамʼятати його відбиток."""
    _зберегти(_шлях_службового("zaraz", вхід.get("session_id") or "x"),
              {"відбиток": _зараз_відбиток(), "рядки_власника": _рядки_власника(_зараз_текст()),
               "відбиток_рішень": _рішень_відбиток(), "сховище": _стан_сховища()})
    т = _зараз_текст()
    if т:
        шапка = ("ПОТОЧНА РОБОТА ПРОЄКТУ — дослівно з файла ЗАРАЗ.md у корені. Це чинне. "
                 "Інших задач собі не придумуй і черг не вигадуй; чого тут немає — того Власник не казав.")
        контекст("SessionStart", шапка + НР + НР + т + НР + НР + НАГАДУВАННЯ_ПОЧАТОК)
    контекст("SessionStart", "ЗАРАЗ.md у корені проєкту відсутній або порожній. Скажи про це Власникові "
                             "першим рядком і склади його, перш ніж братися за будь-що. " + НАГАДУВАННЯ_ПОЧАТОК)


def _нагадати_й_вийти(причина):
    sys.stdout.buffer.write(json.dumps({"decision": "block", "reason": причина},
                                       ensure_ascii=True).encode("ascii"))
    sys.exit(0)


def перевірити_зараз(вхід):
    """Гачок Stop: два одноразові нагадування наприкінці ходу.

    1. У ЗАРАЗ.md зʼявився новий рядок [В], а перелік рішень (ПРАВИЛА/03) у цій сесії не змінено —
       слово Власника записується в перелік (порядок роботи, правило 9; журнал помилок, П-01, повтор 21–23.11).
    2. Сесія справді змінила проєкт (запис інструментом у теку проєкту або зміна стану сховища), а
       ЗАРАЗ.md лишився таким, як на початку. Нагадування одне на сесію (слово Власника 15.12:
       «раз наприкінці роботи, не після кожного запису»), і воно прямо каже: стан не змінився — нічого
       не переписуй (слово Власника 23.11).
    """
    if вхід.get("stop_hook_active"):
        return
    сесія = вхід.get("session_id") or "x"
    шлях_стану = _шлях_службового("zaraz", сесія)
    стан = _прочитати(шлях_стану)
    if not isinstance(стан, dict):
        стан = {}

    # 1 · новий [В] у ЗАРАЗ.md без запису в перелік рішень
    if "рядки_власника" in стан and стан.get("відбиток_рішень"):
        відомі = set(стан.get("рядки_власника") or []) | set(стан.get("нагадано_рядки") or [])
        нові = [р for р in _рядки_власника(_зараз_текст()) if р not in відомі]
        if нові and стан.get("відбиток_рішень") == _рішень_відбиток():
            стан["нагадано_рядки"] = list(стан.get("нагадано_рядки") or []) + нові
            _зберегти(шлях_стану, стан)
            _нагадати_й_вийти(
                "У ЗАРАЗ.md зʼявився новий рядок із позначкою [В], а ПРАВИЛА/03_ЖУРНАЛ_РІШЕНЬ.md у цій сесії не "
                "змінено. Слово Власника записується дописуваним рядком у перелік рішень (дата · слово · що "
                "замінює), у тому ж ході; ЗАРАЗ.md тримає лише стан і на перелік посилається. Якщо це справді "
                "нове слово Власника — допиши рядок зараз. Якщо це переказ уже записаного рішення — нічого не "
                "змінюй і закінчуй: нагадування одноразове.")

    # 2 · проєкт змінено, а ЗАРАЗ.md той самий
    позначка = _шлях_службового("pysala", сесія)
    сховище = _стан_сховища()
    нагадано = стан.get("нагадано_стан") if isinstance(стан.get("нагадано_стан"), dict) else None
    if нагадано is not None:
        return  # раз на сесію, наприкінці роботи, а не після кожного запису (слово Власника 15.12, аудит)
    if нагадано is None:
        писала = os.path.exists(позначка)
        змінено_сховище = bool(стан.get("сховище")) and сховище is not None and сховище != стан.get("сховище")
    else:
        try:
            писала = os.path.getmtime(позначка) > float(нагадано.get("час") or 0)
        except Exception:
            писала = False
        змінено_сховище = сховище is not None and bool(нагадано.get("сховище")) and сховище != нагадано.get("сховище")
    if not (писала or змінено_сховище):
        return
    if стан.get("відбиток") and стан.get("відбиток") != _зараз_відбиток():
        return
    стан["нагадано_стан"] = {"час": time.time(), "сховище": сховище}
    _зберегти(шлях_стану, стан)
    _нагадати_й_вийти(
        "У цій сесії змінено файли проєкту, а ЗАРАЗ.md лишився таким, як на її початку. Якщо стан проєкту "
        "змінився (найближчий результат, його вхід, критерій завершення, наступна дія, відкрите для Власника) — "
        "онови " + ФАЙЛ_ЗАРАЗ + " коротко: він тримає лише стан, переписується, а не дописується; рішення "
        "Власника — рядком у ПРАВИЛА/03_ЖУРНАЛ_РІШЕНЬ.md. Якщо стан не змінився — нічого не переписуй і "
        "закінчуй: нагадування одноразове.")


def зміна_зараз(вхід):
    """UserPromptSubmit: ЗАРАЗ.md змінився під сесією — вкинути новий текст дослівно.

    Причина — П-13: керівні документи перезаписали під сесією, а вкидання
    відбувалось лише на старті, тому сесія вирішувала за старим знімком.
    Відбиток старту ("відбиток") НЕ чіпаємо: на ньому стоїть гачок Stop.
    """
    сесія = вхід.get("session_id") or "x"
    шлях = _шлях_службового("zaraz", сесія)
    стан = _прочитати(шлях)
    if not isinstance(стан, dict) or not стан.get("відбиток"):
        return ""
    поточний = _зараз_відбиток()
    показаний = стан.get("відбиток_показаний") or стан.get("відбиток")
    if поточний == показаний:
        return ""
    стан["відбиток_показаний"] = поточний
    _зберегти(шлях, стан)
    т = _зараз_текст()
    if not т:
        return ("ЗАРАЗ.md у корені проєкту став порожнім або зник. Скажи про це Власникові "
                "й не бери жодної задачі, доки файл не відновлено.")
    return ("ЗАРАЗ.md ЗМІНИВСЯ ПІД ЦІЄЮ СЕСІЄЮ. Нижче його поточний текст дослівно — це чинне; "
            "те, що ти читав раніше, більше не чинне. Якщо задача, яку ти робиш, тут не названа — "
            "зупинись і скажи про це Власникові, замість того щоб вигадувати черги." + НР + НР + т)


def головне(вхід):
    подія = вхід.get("hook_event_name") or ""
    інструмент = вхід.get("tool_name") or ""
    if подія in ("PreToolUse", "UserPromptSubmit", "Stop"):
        врахувати_свій_запис(вхід)
    if подія == "PreToolUse":
        позначити_письмо(вхід)
        обробити_очікуване(вхід)
        if інструмент in ("Write", "Edit", "NotebookEdit", "MultiEdit"):
            перевірити_файл(вхід)
        elif інструмент in ("Bash", "PowerShell"):
            перевірити_команду(вхід)
            зняти_стан(вхід)
        if ДО_ВІДОМА:
            контекст("PreToolUse", "\n\n".join(ДО_ВІДОМА))
    elif подія in ("PostToolUse", "PostToolUseFailure"):
        if інструмент in ("Bash", "PowerShell"):
            звірити_стан(вхід)
    elif подія == "SessionStart":
        try:        # прибрати старі службові знімки з тимчасової теки
            for ф in glob.glob(os.path.join(glob.escape(tempfile.gettempdir()), "ff_guard_*")):
                if os.path.isfile(ф) and time.time() - os.path.getmtime(ф) > 2 * 86400:
                    os.remove(ф)
        except Exception:
            pass
        if вхід.get("source") == "compact":
            контекст("SessionStart", "Розмову щойно стиснуто. Перевір, чи ЗАРАЗ.md відповідає зробленому; "
                                     "якщо ні — онови зараз. " + НАГАДУВАННЯ_ХЕНДОФ)
        стартовий_контекст(вхід)
    elif подія == "Stop":
        перевірити_зараз(вхід)
    elif подія == "UserPromptSubmit":
        тексти = [т for т in (зміна_зараз(вхід), дозвіл_зі_слова(вхід), зміни_між_командами(вхід),
                              нагадування_про_розмір(вхід)) if т]
        if тексти:
            контекст("UserPromptSubmit", "\n\n".join(тексти))
    elif подія == "PreCompact":
        sys.stdout.buffer.write(("У підсумку обовʼязково збережи: поточну задачу та її етап (одним рядком); які файли "
                                 "змінено й не закомічено; чи оновлено ЗАРАЗ.md і чи записано нові слова Власника в "
                                 "ПРАВИЛА/03_ЖУРНАЛ_РІШЕНЬ.md; що лишилось у пакеті питань Власникові.").encode("utf-8"))


РИЗИКОВЕ = re.compile(r"(?i)\b(git|gh|rm|rmdir|rd|del|erase|remove-item|ri|robocopy|xcopy|rimraf|rmtree|mv|move|move-item|"
                      r"find|rsync|format|mklink|sed|cp|copy|copy-item|tee|curl|wget|touch|truncate|dd|tar|unzip|perl|"
                      r"set-content|add-content|out-file|new-item|xargs|bash|sh|cmd|powershell|pwsh)\b|>|"
                      r"(^|[\s\"'/\\=])app([/\\]|$)|_база_знань|\.claude|\.git\b")

if __name__ == "__main__":
    вхід = {}
    try:
        вхід = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace") or "{}")
        if not isinstance(вхід, dict):
            вхід = {}
        if not isinstance(вхід.get("tool_input"), dict):
            вхід["tool_input"] = {}
        # самоперевірка підключення (нешкідлива): навмисний збій або затримка лише на цих двох дослівних командах
        проба = str((вхід.get("tool_input") or {}).get("command") or "").strip() if вхід.get("hook_event_name") == "PreToolUse" else ""
        if проба == ": FF_GUARD_PROBA_ZBOYU":
            sys.stderr.write("guard.py: пробний збій (самоперевірка підключення)\n")
            os._exit(1)
        if проба == ": FF_GUARD_PROBA_CHASU" and "--проба-часу" in sys.argv:
            time.sleep(40)
        if "--проба-часу" in sys.argv:
            sys.exit(0)
        головне(вхід)
    except SystemExit:
        raise
    except Exception as помилка:
        sys.stderr.write("guard.py: %s: %s\n" % (type(помилка).__name__, помилка))
        if вхід.get("hook_event_name") == "PreToolUse":
            ті = вхід.get("tool_input") or {}
            текст = " ".join(str(ті.get(к) or "") for к in ("command", "file_path", "notebook_path"))
            if РИЗИКОВЕ.search(текст):
                відмова("запобіжник не зміг розібрати цю дію (власна помилка: %s), а в ній є ризикові слова (git, видалення, "
                        "app/, база знань, .claude). Для безпеки зупинено. Запиши дію простіше; якщо повторюється — скажи "
                        "Власникові, що запобіжник зламано." % type(помилка).__name__)
        sys.exit(0)
