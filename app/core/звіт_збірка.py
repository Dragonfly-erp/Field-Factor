# -*- coding: utf-8 -*-
"""Збірка екранів звіту програмою (план робочого фактора, B5).

Екрани звіту 00–09 читають `_АІК_звіт/pipeline/out/*.json`. Ці файли
збирають приватні скрипти `pipeline/build_*.py`. Досі їх запускали руками.
Тепер їх запускає програма — але **не поверх показаного звіту**:

1. **Пісочниця.** Скрипти, їхні параметри й база копіюються в тимчасову
   теку з тією самою будовою (`робота/_АІК_звіт/pipeline`, `робота/_АІК_база`).
   Для господарства з власною базою (B1/B3) у пісочницю кладеться саме вона —
   так нові дані з форм доходять до екранів.
2. **Кандидат.** Скрипти йдуть у порядку залежностей. Кожен файл кандидата
   порівнюється з показаним до байта.
3. **Рішення.** Збіглося все — нічого не замінюється. Розійшлося — кандидат
   лишається поруч (`_АІК_звіт/кандидат_звіту/`) з переліком змін і
   головними числами «було → стане». Показаний звіт замінюється лише
   явною дією `прийняти_кандидата` (рішення Власника), а попередній
   відкладається в архів і повертається `повернути`.

Скрипт, що впав, не ламає збірки: його файли в кандидаті лишаються
показаними, а сам провал видно в переліку.
"""

import datetime
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

from app.core import база_господарства as БГ

# Порядок залежностей: кожен наступний читає out/ попередніх.
ПОРЯДОК = (
    # Картка читає лише field_factor, тож іде одразу за ним; «Типи полів»
    # читають картку й screen_03 — тому після обох, а до 03_вплив, який
    # читає вже типи.
    "build_01", "build_02", "build_07", "build_field_factor", "build_картка",
    "build_03", "build_02_типи", "build_03_культури", "build_03_вплив", "build_04",
    "build_атлас", "build_05", "build_06", "build_08", "build_09",
    "build_фактор_господарства", "build_розбір_причин",
    "build_витрати_роки", "build_траєкторія",
    "build_монокультура", "build_підозри",
    # Кислотність читає перерозподіл типів — після нього; атрибуція сил читає кислотність,
    # гроші й перерозподіл типів і число поля — після всіх них (доти брала їх з попереднього звіту).
    "build_погода_деталі", "build_тип_культура_гроші", "build_кислотність", "build_тип_культура_розрізи",
    "build_перетасовка", "build_перетасовка_p", "build_число_поля", "build_атрибуція_сил",
    # Оцінки груп читають головне число й перерозподіл, а аудит управління
    # типами — оцінки груп: тому обидва після числа поля.
    "build_оцінки_груп", "build_управління_типами",
    "build_конверт_2025", "build_розклад_2025", "build_чутливість_погоди",
    "build_покриття_журналу", "build_екран_00",
)

КАНДИДАТ = "кандидат_звіту"
АРХІВ = "_архів_показаного_звіту"
# Вбудований Python не додає теку скрипта до sys.path — додаємо самі.
_ЗАПУСК = ("import os,runpy,sys;т=sys.argv[1];sys.path[:0]=[т,sys.argv[3]];"
           "sys.argv=[sys.argv[2]];runpy.run_path(os.path.join(т,sys.argv[0]),run_name='__main__')")


def _корінь_продукту():
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def конвеєр(корінь, господарство):
    """Тека `pipeline` звіту цього господарства або None."""
    тека = os.path.join(БГ.корінь_звіту(корінь, господарство), "_АІК_звіт", "pipeline")
    return тека if os.path.isfile(os.path.join(тека, "build_01.py")) else None


def _sha(шлях):
    h = hashlib.sha256()
    with open(шлях, "rb") as ф:
        for шматок in iter(lambda: ф.read(1 << 20), b""):
            h.update(шматок)
    return h.hexdigest()


def _без_кешу(тека, імена):
    return [і for і in імена if і == "__pycache__"]


def пісочниця(корінь, господарство, тека):
    """Копія входів збірки з тією самою будовою тек. Повертає теку pipeline."""
    корінь_звіту = БГ.корінь_звіту(корінь, господарство)
    звіт = os.path.join(корінь_звіту, "_АІК_звіт")
    # База поруч зі звітом: спільна — лише якщо вона цього господарства.
    база_звіту = os.path.join(корінь_звіту, "_АІК_база")
    р = os.path.join(тека, "робота")
    shutil.copytree(os.path.join(звіт, "pipeline"), os.path.join(р, "_АІК_звіт", "pipeline"),
                    ignore=_без_кешу)
    for підтека in ("analysis", os.path.join("report", "qa")):
        джерело = os.path.join(звіт, підтека)
        if os.path.isdir(джерело):
            shutil.copytree(джерело, os.path.join(р, "_АІК_звіт", підтека), ignore=_без_кешу)
    токени = os.path.join(звіт, "report", "tokens.css")
    if os.path.isfile(токени):
        shutil.copy2(токени, os.path.join(р, "_АІК_звіт", "report", "tokens.css"))
    if os.path.isdir(база_звіту):
        shutil.copytree(база_звіту, os.path.join(р, "_АІК_база"), ignore=_без_кешу)
    # Власна база господарства (історія → база, B3) замінює спільну.
    власна = os.path.join(корінь, господарство, "_АІК_база", "проміжне")
    база_змінена = []
    if os.path.isdir(власна):
        ціль = os.path.join(р, "_АІК_база", "проміжне")
        os.makedirs(ціль, exist_ok=True)
        for ім in sorted(os.listdir(власна)):
            шлях = os.path.join(власна, ім)
            if not os.path.isfile(шлях):
                continue
            наявний = os.path.join(ціль, ім)
            if not os.path.isfile(наявний) or _sha(наявний) != _sha(шлях):
                shutil.copy2(шлях, наявний)
                база_змінена.append(ім)
    рельєф = os.path.join(корінь, господарство, "_рельєф")
    if os.path.isdir(рельєф):
        shutil.copytree(рельєф, os.path.join(р, господарство, "_рельєф"))
    # Параметри методу частина скриптів читає відносно кореня продукту.
    параметри = os.path.join(_корінь_продукту(), "app", "core", "фактор_поля", "params")
    if os.path.isdir(параметри):
        shutil.copytree(параметри, os.path.join(тека, "app", "core", "фактор_поля", "params"),
                        ignore=_без_кешу)
    ціни = os.path.join(_корінь_продукту(), "довідник_цін.json")
    if os.path.isfile(ціни):
        shutil.copy2(ціни, os.path.join(тека, "довідник_цін.json"))
    return os.path.join(р, "_АІК_звіт", "pipeline"), база_змінена


def _книга(тека_пісочниці, python):
    """База змінилась — Excel-книгу бази збирає крок 11 у пісочниці."""
    база = os.path.join(тека_пісочниці, "робота", "_АІК_база")
    крок = os.path.join(база, "крок11_збірка.py")
    if not os.path.isfile(крок):
        return {"state": "NO_STEP_11"}
    р = subprocess.run([python, "-X", "utf8", "-c", _ЗАПУСК, база, "крок11_збірка.py", _корінь_продукту()],
                       cwd=тека_пісочниці, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if р.returncode:
        return {"state": "FAILED", "error": (р.stderr.strip().splitlines() or [""])[-1][:300]}
    for ім in os.listdir(база):
        if ім.endswith(".xlsx"):
            shutil.copy2(os.path.join(база, ім), os.path.join(база, "..", "_АІК_звіт", "pipeline", "src", ім))
    return {"state": "REBUILT"}


def _заголовок(тека_out):
    """Головні числа для «було → стане» — лише читаються з готових файлів."""
    вих = {}
    try:
        with open(os.path.join(тека_out, "число_поля.json"), encoding="utf-8") as ф:
            в = json.load(ф).get("водоспад") or {}
        for к in ("заголовне_число_грн", "стале_грн", "керування_грн", "рік_грн", "досяжне_грн", "грн_га"):
            if к in в:
                вих[к] = в[к]
    except (OSError, ValueError):
        pass
    return вих


def склад_конвеєра(тека_конвеєра, кроки=ПОРЯДОК):
    """Аудит 22.10 (F07): з якого складу конвеєра зібрано звіт. Коміт власного репозиторію
    конвеєра (якщо є) і скрипти збірки, що відрізняються від нього або не під Git.
    Чесно: `commit` без `uncommitted_builders` = звіт відтворюється з названого коміту."""
    корінь = os.path.dirname(тека_конвеєра)

    def git(*аргументи):
        р = subprocess.run(["git", "-c", "core.quotepath=false", "-C", корінь, *аргументи],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        return р.stdout if р.returncode == 0 else None
    коміт = (git("rev-parse", "HEAD") or "").strip() or None
    if not коміт:
        return {"commit": None, "uncommitted_builders": None, "why": "конвеєр не під Git"}
    стан = git("status", "--porcelain", "--untracked-files=all", "--", "pipeline") or ""
    змінені = set()
    for рядок in стан.splitlines():
        шлях = рядок[3:].strip().strip('"')
        ім = os.path.splitext(os.path.basename(шлях))[0]
        if шлях.endswith(".py") and ім in кроки:
            змінені.add(ім)
    return {"commit": коміт, "uncommitted_builders": sorted(змінені)}


def зібрати_кандидата(корінь, господарство, python=None, кроки=ПОРЯДОК, журнал=None):
    """Зібрати кандидата у пісочниці й порівняти з показаним звітом.

    Показаного звіту не змінює. Повертає стан і (якщо розійшлося) теку кандидата.
    """
    тека_конвеєра = конвеєр(корінь, господарство)
    if not тека_конвеєра:
        return {"step": "report_screens", "state": "NO_REPORT_PIPELINE_FOR_THIS_FARM"}
    python = os.path.abspath(python or sys.executable)
    корінь = os.path.abspath(корінь)
    тимчасова = tempfile.mkdtemp(prefix="ff_звіт_")
    try:
        пайп, база_змінена = пісочниця(корінь, господарство, тимчасова)
        книга = _книга(тимчасова, python) if база_змінена else {"state": "UNCHANGED_BASE"}
        скрипти = []
        дані = None
        # Звіт складається з «Фактора поля» (DEC-101): гроші пелюсток господарства рахуються тим самим кодом, що й
        # картка поля, зі справжньої картотеки (пісочниця тек полів не має), і лягають у вихід кандидата.
        # Склад полів — з історії полів одним джерелом (DEC-103): склад бази конвеєра перераховується в пісочниці з
        # власної бази господарства, «дані в роботі» — з реєстру полів програми.
        if кроки is ПОРЯДОК:
            from app.core import пелюстки_господарства as ПГ_
            from app.core import склад_звіту as СЗ
            os.makedirs(os.path.join(пайп, "out"), exist_ok=True)
            скрипти.append(СЗ.перерахувати_склад(тимчасова, python, _корінь_продукту()))
            for ім, файл, рахувати in (("пелюстки_господарства", ПГ_.ФАЙЛ, ПГ_.зібрати),
                                       ("дані_в_роботі", СЗ.ФАЙЛ, СЗ.дані_в_роботі)):
                почато = time.time()
                try:
                    вихід = рахувати(корінь, господарство)
                    with open(os.path.join(пайп, "out", файл), "w", encoding="utf-8") as ф:
                        json.dump(вихід, ф, ensure_ascii=False, indent=1)
                    if ім == "дані_в_роботі":
                        дані = вихід
                    скрипти.append({"script": ім, "state": "OK", "seconds": round(time.time() - почато, 1)})
                except Exception as помилка:  # noqa: BLE001 — крок звітує, а не валить збірку
                    скрипти.append({"script": ім, "state": "FAILED",
                                    "error": "%s: %s" % (type(помилка).__name__, помилка)})
        for ім in кроки:
            if not os.path.isfile(os.path.join(пайп, ім + ".py")):
                скрипти.append({"script": ім, "state": "ABSENT"})
                continue
            if журнал:
                журнал(ім)
            почато = time.time()
            р = subprocess.run([python, "-X", "utf8", "-c", _ЗАПУСК, пайп, ім + ".py", _корінь_продукту()],
                               cwd=тимчасова, capture_output=True, text=True, encoding="utf-8",
                               errors="replace")
            запис = {"script": ім, "state": "OK" if р.returncode == 0 else "FAILED",
                     "seconds": round(time.time() - почато, 1)}
            if р.returncode:
                запис["error"] = (р.stderr.strip().splitlines() or [""])[-1][:300]
            скрипти.append(запис)
        if кроки is ПОРЯДОК:
            # Чому поле в цьому типі (DEC-103): читає типи й рельєф кандидата, пелюстки по полях і історію полів.
            from app.core import ознаки_типів as ОТ
            почато = time.time()
            try:
                вихід = ОТ.зібрати(корінь, господарство, os.path.join(пайп, "out"))
                if вихід:
                    with open(os.path.join(пайп, "out", ОТ.ФАЙЛ), "w", encoding="utf-8") as ф:
                        json.dump(вихід, ф, ensure_ascii=False, indent=1)
                скрипти.append({"script": "ознаки_типів", "state": "OK" if вихід else "ABSENT",
                                "seconds": round(time.time() - почато, 1)})
            except Exception as помилка:  # noqa: BLE001 — крок звітує, а не валить збірку
                скрипти.append({"script": "ознаки_типів", "state": "FAILED",
                                "error": "%s: %s" % (type(помилка).__name__, помилка)})
        показаний = os.path.join(тека_конвеєра, "out")
        новий = os.path.join(пайп, "out")
        різні, нові = [], []
        for к, _, файли in os.walk(новий):
            for ф in файли:
                шлях = os.path.join(к, ф)
                відн = os.path.relpath(шлях, новий).replace(os.sep, "/")
                був = os.path.join(показаний, відн)
                if not os.path.isfile(був):
                    нові.append(відн)
                elif _sha(був) != _sha(шлях):
                    різні.append(відн)
        різні.sort()
        нові.sort()
        провали = [с["script"] for с in скрипти if с["state"] == "FAILED"]
        підсумок = {"step": "report_screens", "built_at": datetime.datetime.now().isoformat(timespec="seconds"),
                    "base_files_from_farm_history": база_змінена, "workbook": книга,
                    "scripts": скрипти, "failed_scripts": провали,
                    "changed_files": різні, "new_files": нові,
                    "headline_before": _заголовок(показаний), "headline_after": _заголовок(новий),
                    "pipeline": склад_конвеєра(тека_конвеєра, кроки)}
        if дані:
            from app.core import склад_звіту as СЗ
            # Полів у звіті стільки ж, скільки в програмі; розбіжний кандидат не приймається (DEC-103).
            підсумок["field_count_mismatch"] = СЗ.звірити(дані, пайп)
        кандидат = os.path.join(os.path.dirname(тека_конвеєра), КАНДИДАТ)
        if not різні and not нові:
            підсумок["state"] = "SAME_AS_PUBLISHED_WITH_FAILURES" if провали else "SAME_AS_PUBLISHED"
            shutil.rmtree(кандидат, ignore_errors=True)
            return підсумок
        # Розійшлося: кандидат поруч із показаним, показаний не чіпаємо.
        shutil.rmtree(кандидат, ignore_errors=True)
        os.makedirs(кандидат)
        for відн in різні + нові:
            ціль = os.path.join(кандидат, "out", відн)
            os.makedirs(os.path.dirname(ціль), exist_ok=True)
            shutil.copy2(os.path.join(новий, відн), ціль)
        підсумок["state"] = "CANDIDATE_DIFFERS_NEEDS_OWNER"
        підсумок["candidate"] = кандидат
        with open(os.path.join(кандидат, "підсумок.json"), "w", encoding="utf-8") as ф:
            json.dump(підсумок, ф, ensure_ascii=False, indent=1)
        return підсумок
    finally:
        shutil.rmtree(тимчасова, ignore_errors=True)


def кандидат(корінь, господарство):
    """Підсумок кандидата, що чекає рішення, або None."""
    тека_конвеєра = конвеєр(корінь, господарство)
    if not тека_конвеєра:
        return None
    шлях = os.path.join(os.path.dirname(тека_конвеєра), КАНДИДАТ, "підсумок.json")
    try:
        with open(шлях, encoding="utf-8") as ф:
            return json.load(ф)
    except (OSError, ValueError):
        return None


def _опублікувати(тека_конвеєра, тека_кандидата, архів, файли):
    """Аудит 22.10 (F06): показаний звіт міняється цілим — або повністю новий, або старий.

    1) кожен новий файл готується поруч із чинним (`*.нове`); збій тут чинного не торкається;
    2) підготовлені файли підміняють чинні; збій на будь-якому — уже підмінені повертаються
       з архіву цього прийняття (що його не було — прибирається), і помилка йде далі."""
    підготовлені = []
    try:
        for відн in файли:
            ціль = os.path.join(тека_конвеєра, "out", відн)
            os.makedirs(os.path.dirname(ціль), exist_ok=True)
            shutil.copyfile(os.path.join(тека_кандидата, відн), ціль + ".нове")
            підготовлені.append(відн)
    except BaseException:
        for відн in підготовлені:
            шлях = os.path.join(тека_конвеєра, "out", відн) + ".нове"
            if os.path.exists(шлях):
                os.remove(шлях)
        raise
    підмінені = []
    try:
        for відн in файли:
            ціль = os.path.join(тека_конвеєра, "out", відн)
            os.replace(ціль + ".нове", ціль)
            підмінені.append(відн)
    except BaseException:
        for відн in підмінені:
            ціль = os.path.join(тека_конвеєра, "out", відн)
            був = os.path.join(архів, "out", відн)
            if os.path.isfile(був):
                shutil.copyfile(був, ціль + ".повернення")
                os.replace(ціль + ".повернення", ціль)
            elif os.path.exists(ціль):
                os.remove(ціль)
        for відн in файли:
            шлях = os.path.join(тека_конвеєра, "out", відн) + ".нове"
            if os.path.exists(шлях):
                os.remove(шлях)
        raise


def прийняти_кандидата(корінь, господарство, хто, підпис):
    """Рішення Власника: кандидат стає показаним, попередній — в архів."""
    тека_конвеєра = конвеєр(корінь, господарство)
    підсумок = кандидат(корінь, господарство)
    if not тека_конвеєра or not підсумок:
        return {"ok": False, "why": "немає кандидата звіту"}
    if not (підпис or "").strip():
        return {"ok": False, "why": "заміна показаного звіту потребує підпису"}
    if підсумок.get("field_count_mismatch"):
        return {"ok": False, "why": "поля звіту розходяться з програмою: "
                + "; ".join(підсумок["field_count_mismatch"])}
    звіт = os.path.dirname(тека_конвеєра)
    мітка = datetime.datetime.now().strftime("%Y-%m-%d_%H%M%S")
    архів = os.path.join(звіт, АРХІВ, мітка)
    файли = підсумок["changed_files"] + підсумок["new_files"]
    for відн in файли:
        був = os.path.join(тека_конвеєра, "out", відн)
        if os.path.isfile(був):
            ціль = os.path.join(архів, "out", відн)
            os.makedirs(os.path.dirname(ціль), exist_ok=True)
            shutil.copy2(був, ціль)
    _опублікувати(тека_конвеєра, os.path.join(звіт, КАНДИДАТ, "out"), архів, файли)
    запис = {"accepted_at": мітка, "who": хто, "signature": підпис, "files": файли,
             "new_files": підсумок["new_files"],
             "headline_before": підсумок.get("headline_before"),
             "headline_after": підсумок.get("headline_after"),
             # Склад конвеєра, з якого зібрано прийнятий звіт (аудит 22.10, F07).
             "pipeline": підсумок.get("pipeline") or склад_конвеєра(тека_конвеєра)}
    os.makedirs(архів, exist_ok=True)
    with open(os.path.join(архів, "прийняття.json"), "w", encoding="utf-8") as ф:
        json.dump(запис, ф, ensure_ascii=False, indent=1)
    shutil.rmtree(os.path.join(звіт, КАНДИДАТ), ignore_errors=True)
    return {"ok": True, "archive": мітка, **запис}


def повернути(корінь, господарство, мітка):
    """Повернути показаний звіт до стану перед прийняттям `мітка`."""
    тека_конвеєра = конвеєр(корінь, господарство)
    архів = os.path.join(os.path.dirname(тека_конвеєра), АРХІВ, мітка)
    with open(os.path.join(архів, "прийняття.json"), encoding="utf-8") as ф:
        запис = json.load(ф)
    for відн in запис["files"]:
        старий = os.path.join(архів, "out", відн)
        ціль = os.path.join(тека_конвеєра, "out", відн)
        if os.path.isfile(старий):
            shutil.copyfile(старий, ціль)
        elif відн in запис.get("new_files", []) and os.path.isfile(ціль):
            os.remove(ціль)
    return {"ok": True, "restored": мітка, "files": len(запис["files"])}


def архів(корінь, господарство):
    """Прийняття звіту (екран «Звіти · Архів», К11): коли, хто, підпис, скільки файлів, головне число до → після.
    Найновіше першим. Архів тримає попередні версії змінених файлів, а не повні копії звіту."""
    тека_конвеєра = конвеєр(корінь, господарство)
    if not тека_конвеєра:
        return []
    тека = os.path.join(os.path.dirname(тека_конвеєра), АРХІВ)
    вих = []
    for мітка in sorted(os.listdir(тека) if os.path.isdir(тека) else [], reverse=True):
        try:
            with open(os.path.join(тека, мітка, "прийняття.json"), encoding="utf-8") as ф:
                з = json.load(ф)
        except (OSError, ValueError):
            continue
        вих.append({"мітка": мітка, "коли": з.get("accepted_at") or мітка, "хто": з.get("who"),
                    "підпис": з.get("signature"), "файлів": len(з.get("files") or []),
                    "нових": len(з.get("new_files") or []),
                    "до": (з.get("headline_before") or {}).get("заголовне_число_грн"),
                    "після": (з.get("headline_after") or {}).get("заголовне_число_грн")})
    return вих
