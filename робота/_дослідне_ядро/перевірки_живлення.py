"""Перевірка `yadro/zhyvlennia.py` проти кешованих значень самої книги Власника (власна перевірка виконавця, не приймання).

    runtime/python.exe -B "робота/_дослідне_ядро/перевірки_живлення.py" [шлях_до_копії_книги.xlsm]

Для кожного рядка аркушів полів книги («… SWAT», «Ставки SWAT») рахує вапно (BC) і Zn (AT) модулем і порівнює з кешованим
значенням книги (ROUND як у книзі). Книга лише читається (data_only=True, read_only).
"""
import sys
from fractions import Fraction as Fr
from pathlib import Path

import openpyxl

sys.path.insert(0, str(Path(__file__).resolve().parent))
from yadro import zhyvlennia as zh  # noqa: E402

ТИПОВО = Path(r"C:/WORK D/99_Особисте/Золота нива/04_Агрохімія_3_відбір/Золота Нива SWAT.xlsm")


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    шлях = Path(sys.argv[1]) if len(sys.argv) > 1 else ТИПОВО
    wb = openpyxl.load_workbook(шлях, data_only=True, read_only=True)
    рядків, розб = 0, []
    кат = list(wb["Довідник_катіони"].iter_rows(min_row=2, max_row=102, min_col=16, max_col=17, values_only=True))
    if [r[0] for r in кат] != zh._HTHR or [r[1] for r in кат] != zh._CATHR:
        розб.append(("Довідник_катіони", "P2:Q102", "таблиці порогів", "книга", "модуль не збігається"))
    print("таблиці порогів H і Ca (101 клас ЄКО) збігаються з книгою:", not розб)
    for ws in wb.worksheets:
        рядки = list(ws.iter_rows(min_row=1, values_only=True))
        if not рядки or "RECOM CaCO3 60%" not in рядки[0] or "Rec Zn" not in рядки[0]:
            continue
        h = {v: i for i, v in enumerate(рядки[0]) if v}
        for r in рядки[1:]:
            if r[h["Sample"]] in (None, "") or r[h["CEC"]] in (None, ""):
                continue
            рядків += 1
            в = zh.вапно_кг_га(r[h["CEC"]], r[h["H%"]], r[h["Ca"]], r[h["BD"]])["норма"]
            P = zh.P_bray_екв(r[h["P (Bray 1)"]], r[h["P (Olsen)"]])
            ц = zh.Zn_кг_га(P, r[h["ZN"]], r[h["BD"]])["норма"]
            кн_в, кн_ц = r[h["RECOM CaCO3 60%"]], r[h["Rec Zn"]]
            мій_в = round(float(в)) if в is not None else None
            мій_ц = round(float(ц), 2) if ц is not None else None
            if кн_в not in (None, "") and мій_в != round(float(кн_в)):
                розб.append((ws.title, r[h["Sample"]], "вапно", кн_в, мій_в))
            if кн_ц not in (None, "") and abs((мій_ц or 0) - float(кн_ц)) > 0.006:
                розб.append((ws.title, r[h["Sample"]], "Zn", кн_ц, мій_ц))
    print(f"рядків книги: {рядків}; розбіжностей: {len(розб)}")
    for x in розб[:20]:
        print("  ", x)
    return 0 if рядків and not розб else 1


if __name__ == "__main__":
    sys.exit(main())
