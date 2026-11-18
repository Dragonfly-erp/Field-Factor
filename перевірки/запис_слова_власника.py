# -*- coding: utf-8 -*-
"""Запис слова Власника одним кроком: журнал рішень → реєстр положень (md і csv) → партія в базу знань
(витяг, показ, запис із резервною копією, квитанція, рядок у робота/_вхід/ЩО_ТУТ.md) → сторожа «журнал = база»
→ (за прапорцем) сторожа даних і коміт лише трьох файлів документів.

Загальна заміна скриптів `робота/_звіти_власнику/2026-11-14_звіт_HTML/записи_слова/` (запис_зразка.py + партія.py),
у яких сесія й тема були вписані жорстко; ті скрипти й їхні записи лишаються як є (DEC-334).

Запуск з будь-якої теки:
    runtime/python.exe -X utf8 перевірки/запис_слова_власника.py <слово.json> [--коміт] [--лише-партія] [--показ]

слово.json:
    {"dec": "DEC-335", "дата": "2026-11-18", "сесія": "сесія налаштування середовища", "тема": "робота",
     "заголовок": "…одним рядком…", "текст": "Слово Власника 18.11 (…). (1) … (2) …",
     "пв": [["ПВ-1030", "положення своїми словами", "дослівна цитата Власника"]],
     "опис_партії": "DEC-335, ПВ-1030: про що"}
Номери DEC і ПВ мають бути наступними за останніми в журналі й реєстрі — скрипт це перевіряє й інакше не пише.
Номер партії береться сам: найбільший наявний у робота/_вхід/ плюс один.
`--показ` — нічого не пише, лише каже, які номери наступні й що було б записано.
`--лише-партія` — журнал і реєстр уже записано (напр., попередній запуск упав на базі), зробити лише партію."""
import csv
import datetime
import hashlib
import io
import json
import os
import re
import subprocess
import sys

К = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
Ж = os.path.join(К, "docs", "product", "FIELDFACTOR_OWNER_DECISION_LOG.md")
РМ = os.path.join(К, "docs", "product", "plan", "методики", "РЕЄСТР_ПОЛОЖЕНЬ_ВЛАСНИКА.md")
РК = os.path.join(К, "docs", "product", "plan", "методики", "реєстр_положень_власника.csv")
ВХІД = os.path.join(К, "робота", "_вхід")
PY = [os.path.join(К, "runtime", "python.exe"), "-X", "utf8"]


def пуск(арг, **кв):
    return subprocess.run(арг, cwd=К, capture_output=True, text=True, encoding="utf-8", errors="replace", **кв)


def останній(текст, зразок):
    return max((int(x) for x in re.findall(зразок, текст)), default=0)


def стан():
    ж = io.open(Ж, encoding="utf-8").read()
    рм = io.open(РМ, encoding="utf-8").read()
    партії = [int(м.group(1)) for н in os.listdir(ВХІД) for м in [re.search(r"_рішення_власника_(\d+)$", н)] if м]
    return ж, рм, останній(ж, r"(?m)^### DEC-(\d+)"), останній(рм, r"(?m)^\| ПВ-(\d+) \|"), max(партії, default=0)


def записати_документи(d, ж, рм, ост_dec, ост_пв):
    н_dec = int(d["dec"].split("-")[1])
    assert н_dec == ост_dec + 1, "DEC має бути DEC-%d (останній у журналі — DEC-%d), а дано %s" % (ост_dec + 1, ост_dec, d["dec"])
    пв = d.get("пв") or []
    for i, (код, _п, _ц) in enumerate(пв):
        assert int(код.split("-")[1]) == ост_пв + 1 + i, "ПВ мають іти підряд від ПВ-%d, а дано %s" % (ост_пв + 1, код)
    дм = d["дата"][8:] + "." + d["дата"][5:7]
    джерело = "Слово Власника, %s, %s" % (d["сесія"], дм)
    хвіст = (" Положення — %s…%s." % (пв[0][0], пв[-1][0])) if len(пв) > 1 else ((" Положення — %s." % пв[0][0]) if пв else "")
    io.open(Ж, "a", encoding="utf-8", newline="\n").write(
        "%s\n### %s · %s · %s\n\n%s%s\n" % ("" if ж.endswith("\n") else "\n", d["dec"], d["дата"], d["заголовок"], d["текст"].rstrip(), хвіст))
    with io.open(РМ, "a", encoding="utf-8", newline="\n") as ф:
        if not рм.endswith("\n"):
            ф.write("\n")
        for код, пол, цит in пв:
            ф.write("| %s | %s | %s | %s | «%s» | %s | чинне |\n" % (код, дм, d.get("тема", "робота"), пол, цит, d["dec"]))
    with io.open(РК, "a", encoding="utf-8", newline="") as ф:
        п = csv.writer(ф, quoting=csv.QUOTE_ALL, lineterminator="\n")
        for код, пол, цит in пв:
            п.writerow([код, d.get("тема", "робота"), d["дата"], пол, цит, d["dec"], "чинне", джерело])
    print("журнал і реєстр: записано %s%s" % (d["dec"], (", %s…%s" % (пв[0][0], пв[-1][0])) if пв else ""))


def партія(d, номер):
    хто = "%s · записувач партії" % d["сесія"]
    назва = "%s_рішення_власника_%s" % (d["дата"], номер)
    тека = "робота/_вхід/" + назва
    os.makedirs(os.path.join(К, тека), exist_ok=True)
    р = пуск(PY + ["перевірки/журнал_база.py", "--витяг", тека])
    print("витяг:", " | ".join((р.stdout or "").strip().splitlines()[-2:]))
    заведено = []
    for файл, джерело in (("пв.csv", "Реєстр положень Власника FieldFactor"), ("dec.csv", "Журнал рішень Власника FieldFactor")):
        шлях = тека + "/" + файл
        повний = os.path.join(К, шлях)
        if not os.path.exists(повний) or sum(1 for _ in io.open(повний, encoding="utf-8")) < 2:
            continue
        арг = PY + ["перевірки/імпорт_довідника.py", "--довідник", "рішення_власника", "--файл", шлях, "--хто", хто, "--джерело", джерело]
        показ = пуск(арг).stdout
        ч = {к: int(re.search(к + r"\s+(\d+)", показ).group(1)) for к in ("нове", "змінилось", "без змін", "помилка")}
        print(файл, "показ:", ч)
        assert ч["помилка"] == 0, показ
        зап = пуск(арг + ["--записати"]).stdout
        коп = re.search(r"Резервна копія: .*?([^\\/\s]+)\s*$", зап, re.M)
        зв = re.search(r"Звірка: (.+)", зап)
        assert коп and зв and "збігається" in зв.group(1), зап
        print(файл, "запис:", зв.group(1).strip())
        заведено.append({"довідник": "рішення_власника", "кошик": "загальна", "файл": файл,
                         "sha256": hashlib.sha256(open(повний, "rb").read()).hexdigest(),
                         "нове": ч["нове"], "змінилось": ч["змінилось"], "без_змін": ч["без змін"], "помилок": ч["помилка"],
                         "джерело": джерело,
                         "команда": "runtime/python.exe -X utf8 перевірки/імпорт_довідника.py --довідник рішення_власника --файл %s --хто \"%s\" --джерело \"%s\" --записати" % (шлях, хто, джерело),
                         "резервна_копія": коп.group(1).strip(), "звірка": зв.group(1).strip()})
    опис = d.get("опис_партії") or ("%s: %s" % (d["dec"], d["заголовок"]))
    io.open(os.path.join(К, тека, "КВИТАНЦІЯ.json"), "w", encoding="utf-8", newline="\n").write(json.dumps(
        {"схема": "fieldfactor.квитанція-заведення/v1", "партія": назва, "дата": d["дата"], "хто": хто, "заведено": заведено},
        ensure_ascii=False, indent=1) + "\n")
    io.open(os.path.join(К, тека, "ЩО_ТУТ.md"), "w", encoding="utf-8", newline="\n").write(
        "# Партія %s · рішення Власника %s\n\n%s. Квитанція — `КВИТАНЦІЯ.json`.\n" % (номер, d["дата"][8:] + "." + d["дата"][5:7], опис))
    що = os.path.join(ВХІД, "ЩО_ТУТ.md")
    т = io.open(що, encoding="utf-8").read()
    if назва not in т:
        рядки = т.split("\n")
        i = max(k for k, r in enumerate(рядки) if "_рішення_власника_" in r and r.startswith("|"))
        рядки.insert(i + 1, "| `%s/` | %s | рішення_власника (загальна) | заведено, квитанція є |" % (назва, опис))
        io.open(що, "w", encoding="utf-8", newline="\n").write("\n".join(рядки))
    р = пуск(PY + ["перевірки/журнал_база.py", "--вимагати-джерело"])
    print("сторожа «журнал = база»:", (р.stdout or "").strip().splitlines()[-1] if (р.stdout or "").strip() else р.stderr.strip()[-300:])
    return р.returncode, назва


def коміт(d):
    сер = dict(os.environ, FF_PRIVATE_ROOT=os.path.join(К, "робота"), PYTHONIOENCODING="utf-8")
    сер["PATH"] = os.path.join(К, "runtime") + os.pathsep + сер.get("PATH", "")
    р = пуск(PY + ["перевірки/дані_в_git.py"], env=сер)
    if р.returncode != 0:
        print("сторожа даних ЧЕРВОНА — коміту немає:\n" + "\n".join((р.stdout or "").strip().splitlines()[-15:]))
        return 1
    шляхи = [os.path.relpath(x, К).replace("\\", "/") for x in (Ж, РМ, РК)]
    пв = d.get("пв") or []
    повід = "%s: %s%s\n\nCo-Authored-By: Claude <noreply@anthropic.com>" % (
        d["dec"], d["заголовок"][:150], (" (%s…%s)" % (пв[0][0], пв[-1][0])) if пв else "")
    пуск(["git", "add", "--"] + шляхи)
    р = пуск(["git", "commit", "--only", "-m", повід, "--"] + шляхи)
    print("коміт:", ((р.stdout or "") + (р.stderr or "")).strip().splitlines()[0] if ((р.stdout or "") + (р.stderr or "")).strip() else "?")
    return р.returncode


def головне(argv):
    прапорці = {а for а in argv if а.startswith("--")}
    файли = [а for а in argv if not а.startswith("--")]
    ж, рм, ост_dec, ост_пв, ост_партія = стан()
    if not файли:
        print("останні номери: DEC-%d, ПВ-%d, партія %d → наступні: DEC-%d, ПВ-%d, партія %d" % (
            ост_dec, ост_пв, ост_партія, ост_dec + 1, ост_пв + 1, ост_партія + 1))
        return 0
    d = json.load(io.open(файли[0], encoding="utf-8"))
    d.setdefault("дата", datetime.date.today().isoformat())
    for поле in ("dec", "сесія", "заголовок", "текст"):
        assert str(d.get(поле, "")).strip(), "у файлі слова бракує поля «%s»" % поле
    if "--показ" in прапорці:
        print("наступні: DEC-%d, ПВ-%d, партія %d; у файлі: %s, %s; нічого не записано" % (
            ост_dec + 1, ост_пв + 1, ост_партія + 1, d["dec"], ", ".join(x[0] for x in d.get("пв") or []) or "без ПВ"))
        return 0
    if "--лише-партія" not in прапорці:
        записати_документи(d, ж, рм, ост_dec, ост_пв)
    код, назва = партія(d, ост_партія + 1)
    print("партія:", назва, "· код", код)
    if код == 0 and "--коміт" in прапорці:
        код = коміт(d)
    return код


if __name__ == "__main__":
    sys.exit(головне(sys.argv[1:]))
