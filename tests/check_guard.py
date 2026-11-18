# -*- coding: utf-8 -*-
"""Перевірка запобіжника на прикладах: що має зупинити, що має пропустити."""
import json, subprocess, sys
PY = "C:/WORK D/FieldFactor/runtime/python.exe"
G = "C:/WORK D/FieldFactor/.claude/hooks/guard.py"
К = "C:/WORK D/FieldFactor"
WT = К + "/.claude/worktrees/x"

def пуск(вхід):
    р = subprocess.run([PY, "-X", "utf8", G], input=json.dumps(вхід).encode("utf-8"), capture_output=True)
    вих = р.stdout.decode("utf-8", "replace")
    стоп = '"deny"' in вих
    причина = ""
    if стоп:
        причина = json.loads(вих)["hookSpecificOutput"]["permissionDecisionReason"][:110]
    return стоп, причина, р.stderr.decode("utf-8", "replace").strip()

def файл(шлях, cwd=К):
    return {"hook_event_name": "PreToolUse", "tool_name": "Edit", "cwd": cwd, "tool_input": {"file_path": шлях}}

def ком(команда, cwd=К, інстр="Bash"):
    return {"hook_event_name": "PreToolUse", "tool_name": інстр, "cwd": cwd, "tool_input": {"command": команда}}

ВИПАДКИ = [
 # (очікуємо зупинку?, опис, вхід)
 (True,  "правка app/", файл(К + "/app/core/money.py")),
 (True,  "правка app/ зворотними рисками", файл("C:\\WORK D\\FieldFactor\\app\\web\\звіт.js")),
 (True,  "правка бази знань", файл(К + "/робота/_база_знань/знання.sqlite")),
 (True,  "правка app/ у робочому дереві", файл(WT + "/app/main.py", WT)),
 (False, "правка docs/", файл(К + "/docs/product/x.md")),
 (False, "правка робота/_малий_розрахунок", файл(К + "/робота/_малий_розрахунок/a.py")),
 (False, "правка CLAUDE.md", файл(К + "/CLAUDE.md")),
 (False, "файл поза проєктом", файл("C:/Users/x/app/a.py")),
 (True,  "git push", ком("git push origin main")),
 (True,  "git push з оточенням", ком('PATH="/c/WORK D/FieldFactor/runtime:$PATH" FF_PRIVATE_ROOT="x" git push -u origin b')),
 (True,  "git -C push", ком('git -C "C:/WORK D/FieldFactor" push')),
 (True,  "git stash", ком("git stash")),
 (True,  "git stash pop", ком("cd x && git stash pop")),
 (False, "git stash list", ком("git stash list")),
 (True,  "git pull --autostash", ком("git pull --rebase --autostash")),
 (True,  "git checkout гілки", ком("git checkout feature-x")),
 (True,  "git checkout -b", ком("git checkout -b нова")),
 (True,  "git switch", ком("git switch main")),
 (False, "git checkout -- файл", ком("git checkout -- docs/a.md")),
 (True,  "git checkout -- .", ком("git checkout -- .")),
 (False, "git checkout у робочому дереві", ком("git checkout -b x", WT)),
 (True,  "git reset --hard", ком("git reset --hard HEAD~1")),
 (False, "git reset файл", ком("git reset HEAD docs/a.md")),
 (True,  "git clean -fd", ком("git clean -fd")),
 (True,  "git merge без дозволу", ком("git merge agent-branch")),
 (False, "git merge --abort", ком("git merge --abort")),
 (True,  "rm -rf тека", ком("rm -rf робота/_вхід/стара")),
 (True,  "rm -r", ком('cd "/c/WORK D/FieldFactor" && rm -r docs/_АРХІВ/x')),
 (True,  "rm -fr абсолютний", ком('rm -fr "/c/WORK D/FF_копії/a"')),
 (False, "rm один файл", ком("rm робота/x.tmp")),
 (False, "rm -rf у тимчасовій", ком("rm -rf /tmp/ff_check")),
 (False, "rm -rf у Temp користувача", ком('rm -rf "C:/Users/valentyn.yemets/AppData/Local/Temp/claude/x"')),
 (True,  "rm -rf тимчасова і проєктна разом", ком("rm -rf /tmp/a docs/b")),
 (True,  "Remove-Item -Recurse", ком('Remove-Item -Recurse -Force "C:\\WORK D\\FieldFactor\\робота\\x"', інстр="PowerShell")),
 (False, "Remove-Item файл", ком('Remove-Item "C:\\WORK D\\FieldFactor\\робота\\x.tmp"', інстр="PowerShell")),
 (True,  "rmdir /s", ком("cmd /c rmdir /s /q build")),
 (True,  "shutil.rmtree", ком("runtime/python.exe -c 'import shutil; shutil.rmtree(\"робота/x\")'")),
 (False, "імпорт слова Власника --записати", ком('runtime/python.exe -X utf8 перевірки/імпорт_довідника.py --довідник рішення_власника --файл x.csv --хто "с" --джерело "д" --записати')),
 (False, "імпорт іншого довідника — показ", ком("runtime/python.exe -X utf8 перевірки/імпорт_довідника.py --довідник продукти --файл x.csv")),
 (True,  "імпорт іншого довідника --записати", ком("runtime/python.exe -X utf8 перевірки/імпорт_довідника.py --довідник продукти --файл x.csv --записати")),
 (True,  "sed -i у app/", ком("sed -i 's/a/b/' app/core/money.py")),
 (True,  "перенаправлення в app/", ком("echo x > app/core/new.py")),
 (True,  "cp у базу знань", ком('cp /tmp/z.sqlite "робота/_база_знань/знання.sqlite"')),
 (False, "читання app/", ком("grep -n грн app/core/money.py | head")),
 (False, "копія бази у свою теку — читання джерела", ком("git log --oneline -5 -- app/")),
 (False, "git status", ком("git status -sb")),
 (False, "git add", ком("git add docs/a.md")),
 (False, "партія слів Власника", ком('runtime/python.exe -X utf8 "робота/_звіти_власнику/2026-11-14_звіт_HTML/записи_слова/партія.py" 133 "DEC-335"')),
 (False, "звичайний запуск розрахунку", ком("runtime/python.exe -X utf8 робота/_малий_розрахунок/рахувати.py")),
 (False, "копія бази у свою теку", ком('cp "робота/_база_знань/знання.sqlite" робота/_малий_розрахунок/знімок/знання.sqlite')),
 (False, "копія app у тимчасову", ком("cp -a app/core /tmp/core_copy")),
 (True,  "копія в app/", ком("cp /tmp/a.py app/core/")),
 (True,  "mv з app/", ком("mv app/core/money.py /tmp/")),
 (True,  "Set-Content в app", ком('Set-Content -Path "C:\\WORK D\\FieldFactor\\app\\x.py" -Value 1', інстр="PowerShell")),
 (False, "вивід у свою теку", ком("runtime/python.exe x.py > робота/_малий_розрахунок/out.txt 2>&1")),
 (False, "webapp не app", ком("echo 1 > робота/webapp/x.txt")),
 (False, "згадка git push у тексті", ком("runtime/python.exe - <<'EOF'\nt = 'зупиняє `git push`, `stash`'\nprint(t)\nEOF")),
 (False, "згадка в echo", ком('echo "не роби git push і git stash"')),
 (True,  "git push після cd", ком('cd "/c/WORK D/FieldFactor" && git push')),
 (True,  "git push другим рядком", ком("git status\ngit push")),
 (True,  "git push у PowerShell", ком("git status; git push origin main", інстр="PowerShell")),
 (True,  "commit --no-verify", ком('git commit --no-verify --only docs/a.md -m "x"')),
]

зле = 0
for очік, опис, вхід in ВИПАДКИ:
    стоп, причина, пом = пуск(вхід)
    ок = (стоп == очік) and not пом
    зле += not ок
    print("%s | %-9s | %s%s%s" % ("гаразд" if ок else "ЗЛЕ   ", "ЗУПИНЕНО" if стоп else "пропущено", опис,
                                   (" :: " + причина) if стоп and "-v" in sys.argv else "", (" !! " + пом) if пом else ""))

# ---- сторож після команди: на пробному сховищі в тимчасовій теці (справжні app/ і база не чіпаються) ----
import os, tempfile
проба = tempfile.mkdtemp(prefix="ff_guard_proba_").replace("\\", "/")
os.makedirs(проба + "/app"); os.makedirs(проба + "/робота/_база_знань")
open(проба + "/app/x.py", "w").write("a = 1\n")
open(проба + "/робота/_база_знань/знання.sqlite", "w").write("база")
for арг in (["init", "-q"], ["add", "app"], ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "x"]):
    subprocess.run(["git", "-C", проба] + арг, capture_output=True)
сер = dict(os.environ, FF_GUARD_TEST_ROOT=проба)

def після(ід, команда, дія):
    вхід = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_use_id": ід, "cwd": проба, "tool_input": {"command": команда}}
    subprocess.run([PY, "-X", "utf8", G], input=json.dumps(вхід).encode("utf-8"), capture_output=True, env=сер)
    дія()
    вхід["hook_event_name"] = "PostToolUse"
    р = subprocess.run([PY, "-X", "utf8", G], input=json.dumps(вхід).encode("utf-8"), capture_output=True, env=сер)
    return '"block"' in р.stdout.decode("utf-8", "replace")

def змінити_програму(): open(проба + "/app/x.py", "a").write("b = 2\n")
def новий_файл_програми(): open(проба + "/app/new.py", "w").write("c = 3\n")
def змінити_базу(): open(проба + "/робота/_база_знань/знання.sqlite", "a").write("ще")
def нічого(): pass

ПІСЛЯ = [
 (False, "після: нічого не змінилось", "p1", "python calc.py", нічого),
 (True,  "після: скрипт змінив файл програми", "p2", "python calc.py", змінити_програму),
 (True,  "після: скрипт змінив його вдруге", "p3", "python calc.py", змінити_програму),
 (True,  "після: скрипт створив новий файл у програмі", "p4", "python calc.py", новий_файл_програми),
 (False, "після: стара зміна, нової немає", "p5", "python calc.py", нічого),
 (True,  "після: скрипт змінив базу знань", "p6", "python calc.py", змінити_базу),
 (False, "після: базу змінив запис слова Власника", "p7", "python перевірки/запис_слова_власника.py слово.json", змінити_базу),
]
for очік, опис, ід, команда, дія in ПІСЛЯ:
    стоп = після(ід, команда, дія)
    ок = стоп == очік
    зле += not ок
    print("%s | %-9s | %s" % ("гаразд" if ок else "ЗЛЕ   ", "НАЗВАНО" if стоп else "тихо", опис))

print("\nвипадків: %d, не так: %d" % (len(ВИПАДКИ) + len(ПІСЛЯ), зле))
sys.exit(1 if зле else 0)
