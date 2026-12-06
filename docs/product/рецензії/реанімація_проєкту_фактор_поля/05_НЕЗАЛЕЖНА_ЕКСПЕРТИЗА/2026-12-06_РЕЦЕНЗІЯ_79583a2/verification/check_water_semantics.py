#!/usr/bin/env python3
"""Independent synthetic checks; no private farm inputs and no replacement model."""
import copy
from datetime import date, timedelta
import json
from pathlib import Path
from statistics import median
import sys
from tempfile import TemporaryDirectory

REPO = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(REPO))
from app.core.аналітика_поля.водний_механізм import експозиція_сезону
from app.core.аналітика_поля.комплексний_паспорт import зібрати as passport

results = []

def fixture(root, historical, current):
    field = root / "synthetic" / "field"
    history = field / "історія"
    history.mkdir(parents=True)
    weather = field.parent / "_прийом_погоди"
    weather.mkdir()
    start = date(2024, 5, 1)
    end = start + timedelta(days=2 * len(current) - 1)
    season = {"культура": "Пшениця озима", "рід": "факт", "посів": str(start), "збирання": str(end)}
    (history / "загальне.json").write_text(json.dumps({"роки": {"2024": season}}, ensure_ascii=False))
    (weather / "метеоточки.json").write_text(json.dumps({"точки": [{"ід": "meteo", "поля": ["field"]}]}))
    lines = ["latitude,longitude", "0,0", "", "time,precipitation_sum (mm),et0_fao_evapotranspiration (mm)"]
    for year, values in [*zip(range(2024-len(historical), 2024), historical), (2024, current)]:
        for i, value in enumerate(values):
            for j in range(2):
                day = start.replace(year=year) + timedelta(days=2*i+j)
                rain, et0 = (value/2, 0) if value >= 0 else (0, -value/2)
                lines.append(f"{day},{rain},{et0}")
    csv = weather / "meteo.csv"
    csv.write_text("\n".join(lines), encoding="utf-8")
    facts = {"сезон": 2024, "поле": "field", "2024": season, "погодна_зона": "meteo", "погода_фаз": []}
    for i, value in enumerate(current):
        facts["погода_фаз"].append({
            "фаза": f"calendar-{i+1}", "вікно": [str(start+timedelta(days=2*i)), str(start+timedelta(days=2*i+1))],
            "2024": {"дні": 2, "опади_мм": max(value, 0), "ET0_мм": max(-value, 0), "баланс_мм": value},
            "проти_35_сезонів": {"баланс_мм": {"сезонів": len(historical), "норма_медіана": median(row[i] for row in historical)}}})
    return field, csv, facts

def check(name, mutate=None, predicate=None, historical=None, current=None):
    with TemporaryDirectory() as tmp:
        field, csv, facts = fixture(Path(tmp), historical or [[-4]*6]*3, current or [-8]*6)
        if mutate:
            mutate(field, csv, facts)
        before = copy.deepcopy(facts)
        out = експозиція_сезону(facts, 2024, тека_поля=field)
        assert facts == before
        assert predicate(out), (name, out)
        results.append({"case": name, "passed": True, "state": out["стан"],
                        "full_coverage": out["повне_покриття_сезону"],
                        "sequence": out["послідовність_нижче_медіани"], "reasons": out["пропуски"]})
        return out

none = lambda out: out["послідовність_нижче_медіани"] is None
baseline = check("six_contiguous_phases", predicate=lambda out: out["послідовність_нижче_медіани"]["фаз"] == 6 and
                 out["послідовність_нижче_медіани"]["діб"] == 12 and
                 out["послідовність_нижче_медіани"]["сума_фазових_відхилень_мм"] == -24)
neutral = check("neutral_hybrid_name", mutate=lambda f,c,x: x["2024"].update(гібрид="neutral"),
                predicate=lambda out: out["послідовність_нижче_медіани"] == baseline["послідовність_нижче_медіани"])
check("all_phase_balances_equal_reference", current=[-4]*6, predicate=none)
check("positive_phase_breaks_negative_run", current=[-8,-8,0,-8,-8,-8],
      predicate=lambda out: out["послідовність_нижче_медіани"]["фаз"] == 3)
check("reordered_windows", mutate=lambda f,c,x: x["погода_фаз"].reverse(), predicate=none)
check("missing_calendar_window", mutate=lambda f,c,x: x["погода_фаз"].pop(2), predicate=none)
check("overlapping_window", mutate=lambda f,c,x: x["погода_фаз"].insert(1, copy.deepcopy(x["погода_фаз"][0])), predicate=none)
check("missing_reference", mutate=lambda f,c,x: x["погода_фаз"][0].pop("проти_35_сезонів"), predicate=none)
check("forged_reference_median", mutate=lambda f,c,x: x["погода_фаз"][0]["проти_35_сезонів"]["баланс_мм"].update(норма_медіана=-999), predicate=none)
check("missing_current_weather_day", mutate=lambda f,c,x: c.write_text(c.read_text().replace("2024-05-03,0,4.0", "")), predicate=none)
check("duplicate_current_weather_day", mutate=lambda f,c,x: c.write_text(c.read_text()+"\n2024-05-03,0,4.0"), predicate=none)
contrast = check("sum_phase_medians_differs_from_season_median", historical=[[0,0,-30],[0,-30,0],[-30,0,0]], current=[-12]*3,
                 predicate=lambda out: out["послідовність_нижче_медіани"]["сума_фазових_відхилень_мм"] == -36)
results[-1].update(independently_computed_season_anomaly=-6,
                   conclusion="The program correctly labels -36 as a sum of phase anomalies, not the -6 seasonal anomaly.")

field_record = {"перекриття_впливів": {"предметні_методи": [{
    "метод": "A1.9", "стан": "не_оцінено", "сезон": 2024, "діапазон_відс": None,
    "альтернатива": {"метод": baseline["method_id"], "стан": baseline["стан"], "фази": baseline["фази"],
                     "послідовність_нижче_медіани": baseline["послідовність_нижче_медіани"]}}]}}
shown = passport(field_record)
assert "6 послідовних фаз нижче медіани, 12 діб" in shown["markdown"]
assert "не медіана сезону" in shown["markdown"]
assert "Кореневий дефіцит і втрату врожаю за цим не визначено" in shown["markdown"]
assert field_record["перекриття_впливів"]["предметні_методи"][0].get("т_га") is None
results.append({"case": "automatic_passport_preserves_atmospheric_scope", "passed": True})

output = {"commit": "79583a2bd1e936babc1a4402554a686b9c374b68", "scope": "Synthetic algorithm and display checks; no real-field -132.5 mm verification.",
          "cases": results, "passed": len(results)}
target = Path(__file__).with_suffix(".json")
target.write_text(json.dumps(output, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
print(json.dumps({"passed": len(results), "output": str(target)}, ensure_ascii=False))
