# -*- coding: utf-8 -*-
"""Сторожа ярлика запуску: єдина копія програми, одна ціль, яка існує.

Навіщо. 19–20.10 програма жила в кількох копіях, і ярлик на робочому столі
вказував на видалену теку. Користувач клацав — нічого не відкривалось, а
8756 міг працювати зі застарілої копії. Рішення Власника: одна копія в
`C:\\WORK D\\FieldFactor`, усе інше — всередині неї.

Що перевіряється:
  * еталонний `FieldFactor.lnk` у корені репозиторію вказує на `ЗАПУСК.bat`
    поруч із собою, робоча тека — корінь;
  * ярлик на робочому столі (якщо він є) вказує туди ж;
  * ціль існує, і в ній немає кирилиці (cmd читає .bat в OEM-кодуванні).

Ярлик — бінарний файл Windows (.lnk). Читається без COM: шлях цілі лежить
у структурі ShellLink як StringData після LinkInfo; простіше й надійніше
витягти всі UTF-16 і ANSI рядки й знайти серед них шлях до `.bat`.

Запуск: runtime/python.exe -X utf8 перевірки/ярлик_запуску.py
Код виходу 1 — ярлик веде не туди.
"""
import os
import pathlib
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")
КОРІНЬ = pathlib.Path(__file__).resolve().parent.parent
ЦІЛЬ = КОРІНЬ / "ЗАПУСК.bat"
ЕТАЛОН = КОРІНЬ / "FieldFactor.lnk"
РОБОЧІ_СТОЛИ = [
    pathlib.Path(os.environ.get("USERPROFILE", "")) / "OneDrive - Spectr-Agro LLC" / "Рабочий стол",
    pathlib.Path(os.environ.get("USERPROFILE", "")) / "Desktop",
    pathlib.Path(os.environ.get("USERPROFILE", "")) / "OneDrive" / "Desktop",
]


def шляхи_з_lnk(шлях):
    """Усі рядки, схожі на шлях Windows, із бінарного .lnk (UTF-16 і ANSI)."""
    дані = шлях.read_bytes()
    знайдено = []
    for текст in (дані.decode("utf-16-le", "ignore"), дані.decode("cp1251", "ignore")):
        знайдено += re.findall(r"[A-Za-z]:\\[^\x00\"<>|?*]{2,260}", текст)
    return знайдено


def ціль_ярлика(шлях):
    кандидати = [к for к in шляхи_з_lnk(шлях) if к.lower().endswith(".bat")]
    if not кандидати:
        return None
    # найдовший — повний шлях із UTF-16 блоку; ANSI-копія може бути спотворена
    return max(кандидати, key=len)


def перевірити_ярлик(шлях, назва):
    ціль = ціль_ярлика(шлях)
    if ціль is None:
        return ["%s: у ярлику не знайдено цілі .bat" % назва]
    помилки = []
    очікувана = str(ЦІЛЬ)
    if os.path.normcase(ціль) != os.path.normcase(очікувана):
        помилки.append("%s: ціль %r, очікувано %r" % (назва, ціль, очікувана))
    if not pathlib.Path(ціль).exists():
        помилки.append("%s: ціль не існує: %r" % (назва, ціль))
    print("  %-14s → %s%s" % (назва, ціль, "" if помилки else " · OK"))
    return помилки


def main():
    помилки = []
    if not ЦІЛЬ.exists():
        помилки.append("немає %s" % ЦІЛЬ)
    else:
        bat = ЦІЛЬ.read_bytes()
        if any(б > 0x7F for б in bat):
            помилки.append("ЗАПУСК.bat містить не-ASCII байти — cmd зламає розбір")
    if ЕТАЛОН.exists():
        помилки += перевірити_ярлик(ЕТАЛОН, "еталон")
    else:
        помилки.append("немає еталонного FieldFactor.lnk у корені")
    знайдено_стіл = False
    for стіл in РОБОЧІ_СТОЛИ:
        ярлик = стіл / "FieldFactor.lnk"
        if ярлик.exists():
            знайдено_стіл = True
            помилки += перевірити_ярлик(ярлик, "робочий стіл")
    if not знайдено_стіл:
        print("  робочий стіл: ярлика FieldFactor.lnk не знайдено — не перевіряється (не є провалом)")
    for п in помилки:
        print("  ПРОВАЛ %s" % п)
    print("ярлик запуску: %s" % ("PASS" if not помилки else "FAIL · %d" % len(помилки)))
    return 1 if помилки else 0


if __name__ == "__main__":
    sys.exit(main())
