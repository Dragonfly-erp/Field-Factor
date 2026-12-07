"""Заморожений вхід реального поля в тому самому форматі, що й `підготовка_поля_58` (Codex, 20.11).

    runtime/python.exe -B "робота/_дослідне_ядро/заморозити_поле.py" <ід_поля> <№ бази> <культура задуму> [дата_зрізу]

Метод (як у підготовці поля 58): openpyxl read_only, data_only=False, обмежені координати; JSON — записи з точним field_id
з первинними вказівниками; SHA256 первинних байтів. Книги не зберігаються.
Відмінність від поля 58 — розділ «задум_виконавця»: культура задуму не з екрана планування (він не поданий), а рішення
виконавця за словом Власника 21.11 («для плану 27 бери, які культури хочеш»; порада — кукурудза). Планова врожайність —
історична середня господарства для цієї культури (слово Власника 21.11, ЗАРАЗ.md) з переліком полів і років, з яких узята.
Вихід — приватний: `робота/_розрахункова_специфікація/підготовка_поля_<№>/входи_й_очікування_<дата>.json`.
"""
import hashlib
import json
import sys
from datetime import datetime
from fractions import Fraction as Fr
from pathlib import Path

import openpyxl
from openpyxl.utils import get_column_letter

КОРІНЬ = Path(__file__).resolve().parents[2]
ДЖ = {
    "owner_v08": КОРІНЬ / "шаблони_збору/власник/АІК Spectr_Farm_History_Template_v0.8.xlsx",
    # лабораторна книга: єдиний файл «Результати … (1).xlsx» у теці джерел аналізів (назву господарства в коді не тримаємо)
    "lab_workbook": next(iter(sorted((КОРІНЬ / "робота/Агроінвест/_джерела_аналізів_ґрунту").glob("Результати * (1).xlsx"))), None),
    "base_20260920": КОРІНЬ / "робота/_АІК_база/АІК_база_2026-09-20.xlsx",
    "fields_json": КОРІНЬ / "робота/Агроінвест/_АІК_база/проміжне/fields_all.json",
    "soil_zones_json": КОРІНЬ / "робота/Агроінвест/_АІК_база/проміжне/ґрунт.json",
    "soil_field_json": КОРІНЬ / "робота/Агроінвест/_АІК_база/проміжне/soil_field.json",
    "agronomy_json": КОРІНЬ / "робота/Агроінвест/_АІК_база/проміжне/agronomy.json",
    "yield_json": КОРІНЬ / "робота/Агроінвест/_АІК_база/проміжне/yields_all.json",
    "zones_json": КОРІНЬ / "робота/Агроінвест/_АІК_база/проміжне/зони_з_kml.json",
    "prices_json": КОРІНЬ / "робота/Агроінвест/_АІК_база/проміжне/prices.json",
    "plan_ui_state": КОРІНЬ / "робота/Агроінвест/_планування/стан_2027.json",
    "governing03": КОРІНЬ / "ПРАВИЛА/03_ЖУРНАЛ_РІШЕНЬ.md",
}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def тип(v) -> str:
    if v is None or isinstance(v, (int, float)):
        return "n"
    if isinstance(v, datetime):
        return "d"
    return "s"


def діапазон(ws, r1, r2, c1, c2) -> dict:
    out = {}
    for ri, row in enumerate(ws.iter_rows(min_row=r1, max_row=r2, min_col=c1, max_col=c2, values_only=True), r1):
        for ci, v in enumerate(row, c1):
            out[f"{get_column_letter(ci)}{ri}"] = {"raw": v.isoformat() if isinstance(v, datetime) else v, "type": тип(v)}
    return {f"{get_column_letter(c1)}{r1}:{get_column_letter(c2)}{r2}": out}


def рядки_поля(ws, ід, кол=1):
    return [i for i, r in enumerate(ws.iter_rows(min_col=кол, max_col=кол, values_only=True), 1) if r[0] == ід]


def json_записи(p: Path, ід, ключ="field_id"):
    d = json.loads(p.read_text(encoding="utf-8"))
    return d, [{"json_pointer": f"/{i}", "raw": z} for i, z in enumerate(d) if isinstance(z, dict) and z.get(ключ) == ід]


def заморозити(ід: str, номер: int, культура: str, зріз: str, тека: Path = None) -> Path:
    captured = {"owner_v08": {}, "lab_workbook": {}, "base_20260920": {}}
    wb = openpyxl.load_workbook(ДЖ["owner_v08"], read_only=True, data_only=False)
    for лист, шапка, ширина in (("02_Поля", (2, 2), 13), ("03_Історія_врожайності", (2, 3), 33), ("04_Операції", (2, 3), 32)):
        ws = wb[лист]
        рр = рядки_поля(ws, ід)
        if not рр:
            raise SystemExit(f"{лист}: поля {ід} немає")
        captured["owner_v08"][лист] = {**діапазон(ws, шапка[0], шапка[1], 1, ширина), **діапазон(ws, min(рр), max(рр), 1, ширина)}
    lab = openpyxl.load_workbook(ДЖ["lab_workbook"], read_only=True, data_only=False)[ід]
    n = max(i for i, r in enumerate(lab.iter_rows(min_col=5, max_col=5, values_only=True), 1) if r[0] is not None)
    captured["lab_workbook"][ід] = {**діапазон(lab, 1, n, 1, 31), **діапазон(lab, 1, n, 34, 38)}
    base = openpyxl.load_workbook(ДЖ["base_20260920"], read_only=True, data_only=False)
    for лист, кол_ід, ширина in (("fields_all", 1, 14), ("soil", 2, 39)):
        ws = base[лист]
        рр = рядки_поля(ws, ід, кол_ід)
        captured["base_20260920"][лист] = {**діапазон(ws, 1, 1, 1, ширина), **({} if not рр else діапазон(ws, min(рр), max(рр), 1, ширина))}
    for к in ("fields_json", "soil_zones_json", "soil_field_json", "agronomy_json", "yield_json", "zones_json"):
        _, captured[к] = json_записи(ДЖ[к], ід)
    # ціна культури задуму
    ціни, _ = json_записи(ДЖ["prices_json"], None)
    captured["prices_json"] = [{"json_pointer": f"/{i}", "raw": z} for i, z in enumerate(ціни) if isinstance(z, dict) and z.get("культура") == культура]
    ui = json.loads(ДЖ["plan_ui_state"].read_text(encoding="utf-8"))
    captured["plan_ui_state"] = {k: ui.get(k) for k in ("submitted", "approvedDemo", "snapshot", "_запис")}
    captured["plan_ui_state"]["crop"] = {"json_pointer": f"/культури/{ід}", "raw": (ui.get("культури") or {}).get(ід)}
    # планова врожайність: історична середня господарства для культури задуму (усі поля, усі роки джерела)
    урож, _ = json_записи(ДЖ["yield_json"], None)
    спост = [(z["field_id"], z["рік"], z["врожайність_ц_га"]) for z in урож
             if isinstance(z, dict) and z.get("культура") == культура and isinstance(z.get("врожайність_ц_га"), (int, float)) and z["врожайність_ц_га"] > 0]
    if not спост:
        raise SystemExit(f"для культури «{культура}» в історії господарства немає врожайності — планову врожайність задати нічим")
    середня_ц = sum(Fr(str(v)) for _, _, v in спост) / len(спост)
    задум = {
        "культура": культура,
        "походження_культури": "рішення виконавця за словом Власника 21.11: «Для плану 27 бери … які культури хочеш» (порада Власника — кукурудза); "
                              f"екран планування не поданий, в ньому для поля: {captured['plan_ui_state']['crop']['raw']!r}",
        "планова_врожайність": {
            "знач_ц_га": str(середня_ц), "знач_т_га": str(середня_ц / 10), "од": "т/га",
            "правило": "проста середня всіх ненульових записів врожайності культури по господарству (yields_all.json); не зважена за площею",
            "спостережень": len(спост), "полів": len({f for f, _, _ in спост}), "роки": sorted({р for _, р, _ in спост}),
            "походження": "слово Власника 21.11: урожай не прогнозуємо; планова врожайність задається вручну, старт — історична середня господарства",
            "статус": "видиме припущення; не прогноз і не погодна нормалізація; до якої програми належить — чинна практика господарства для культури",
        },
    }
    вихід = {
        "kind": "frozen field input (executor, format of Codex 20.11 field 58); not engine result",
        "created_local": datetime.now().astimezone().isoformat(),
        "field_number": номер, "private_field_id": ід, "decision_cutoff_date": зріз,
        "time_policy": "Earlier source availability is unknown unless separately evidenced. Observation dates are not availability dates. Snapshot known at this inspection; not a historical forecast backtest.",
        "extraction_method": "openpyxl read_only=True data_only=False, bounded coordinates; JSON selected by exact field_id, with original zero-based JSON pointers; SHA256 of original bytes. No workbook saved.",
        "sources": {k: {"path": str(p), "sha256": sha(p)} for k, p in ДЖ.items()},
        "captured": captured,
        "задум_виконавця": задум,
        "expected_arithmetic": [],
        "critical_limits": [
            "No more farm data expected: owner decision in governing03.",
            "Planning target is a visible assumption (farm historical average), not a forecast. UI state is not submitted.",
            "Questionnaire, contour and zone areas are separate branches.",
            "Unknown depth, method lineage, source availability, future rates and external context stay unknown.",
            "Do not import old engine forecasts, default probabilities, prices or biological effects.",
            "Historical pesticide names are observations only, not future permitted applications.",
        ],
    }
    тека = Path(тека) if тека else КОРІНЬ / f"робота/_розрахункова_специфікація/підготовка_поля_{номер}"
    тека.mkdir(parents=True, exist_ok=True)
    шлях = тека / f"входи_й_очікування_{зріз}.json"
    шлях.write_text(json.dumps(вихід, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    return шлях


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    а = sys.argv[1:]
    if len(а) < 3:
        raise SystemExit(__doc__)
    print(заморозити(а[0], int(а[1]), а[2], а[3] if len(а) > 3 else "2026-11-21", а[4] if len(а) > 4 else None))
