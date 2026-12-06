"""Ретроспективний зональний сценарій води від первинного сезону до рішення.

Один FAO-56 для ґрунту, кореня, погоди та фаз. Сезонний Ky застосовується
тільки до сезонного ETa/ETc. Діапазон між пробами не є інтервалом довіри.
"""
from __future__ import annotations

from collections import Counter
import csv
from datetime import date, timedelta
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path

from app.core import водний_баланс as ВБ
from app.core.похідне.ряд import прочитати_csv
from app.core.прийом_ґрунту import знімок_прийнятих_аналізів
from app.core.причинність import зовнішнє as ФАО


FACTOR_ID = "вода.фази_і_ґрунт"
SOIL_KEYS = ("пісок", "глина", "орг_речовина")
DIRECTIONS = ("водний_режим", "сівба")
BASIS = "та сама зона, культура й сезон за повного покриття потреби у воді (ETa=ETc)"
MODEL = "FAO-56 / Saxton–Rawls 2006 + " + ФАО.МЕТОД_ВОДИ
NO_WINTER = "фазна шкала цього розрахунку не відтворює зимовий спокій"
NO_CROP = "параметрів цієї культури у чинній моделі немає"


def _digest(value):
    return sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False,
                             separators=(",", ":")).encode()).hexdigest()


def _read(path):
    return json.loads(path.read_text(encoding="utf-8-sig")) if path.is_file() else {}


def _date(value):
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        return None


def _window(entry, year, params, asof):
    crop = entry.get("культура")
    start, end = (_date(entry.get(key)) for key in ("посів", "збирання"))
    if entry.get("рід") == "план" or not start or not end or end.year != year:
        return None, "немає завершеного фактичного вікна сівба–збирання"
    if entry.get("зрошення") not in (None, False, "", "ні", "богара", "без поливу"):
        return None, "богарний сценарій несумісний із зазначеним зрошенням"
    if asof and (end > asof or (_date(entry.get("записано")) or end) > asof):
        return None, "фактичне вікно ще не було відоме на дату знань"
    if crop not in params["культури"]:
        return None, NO_CROP
    if "озим" in crop.lower() or start.year != end.year:
        return None, NO_WINTER
    if not 60 <= (end - start).days <= 400:  # межі фактичного вікна в фактор_господарства.водний_баланс
        return None, "вікно поза межами застосування чинного водного балансу"
    if entry.get("впевненість_дати_посіву") == "низька" or "аналог" in str(entry.get("джерело_дати_посіву", "")).lower():
        return None, "строк реконструйований, а для цього маршруту потрібна фактична сівба"
    if entry.get("дата_посіву_у_джерелі") not in (None, "", start.isoformat()):
        return None, "дата сівби суперечить значенню первинного джерела"
    return (start, end), None


def _samples(field, soil, sow, asof, mode):
    by_zone = {}
    for year, entries in soil.get("роки", {}).items():
        if not isinstance(entries, dict):
            continue
        for key, sample in entries.items():
            if not isinstance(sample, dict) or sample.get("field_id") != field:
                continue
            zone, taken = sample.get("zone_id"), _date(sample.get("дата_відбору"))
            if not zone or not taken or (asof and taken > asof) or (mode == "рішення" and taken > sow):
                continue
            vals = [sample.get(k) for k in SOIL_KEYS]
            if not all(type(n) in (float, int) and isfinite(n) and 0 <= n <= 100 for n in vals):
                continue
            if sum(vals[:2]) > 100:
                continue
            # Остання доступна проба до сівби; лише в поясненні — найближча пізніша.
            score = (taken > sow, abs((taken - sow).days))
            by_zone.setdefault(zone, []).append((score, year, key, sample))
    selected = []
    for zone, rows in sorted(by_zone.items()):
        best = min(r[0] for r in rows)
        tied = [r for r in rows if r[0] == best]
        if len(tied) != 1:
            continue  # дві різні проби рівного пріоритету не об'єднуємо довільно
        _, year, key, sample = tied[0]
        selected.append((zone, f"/роки/{year}/{key}", sample))
    return selected


def _weather(field_dir, asof):
    folder = field_dir.parent / "_прийом_погоди"
    mapping = _read(folder / "метеоточки.json")
    matches = [x for x in mapping.get("точки", []) if field_dir.name in x.get("поля", [])]
    if len(matches) != 1:
        return None, None, "немає однозначної прив'язки поля до погодної клітинки"
    point = matches[0].get("ід")
    if not isinstance(point, str) or not point or Path(point).name != point:
        return None, None, "некоректний ідентифікатор погодної клітинки"
    path = folder / (point + ".csv")
    if not path.is_file():
        return None, None, "немає CSV прив'язаної погодної клітинки"
    if asof and (_date(mapping.get("оновлено")) or date.min) > asof:
        return None, None, "погодна прив'язка з цієї редакції пізніша за дату знань"
    try:
        series = прочитати_csv(path, point)
    except (IndexError, ValueError):
        return None, None, "CSV добової погоди має некоректну дату, заголовок або число"
    return point, series, None


def _winter_readiness(field_dir, entry, asof):
    """Перевірити наявні входи весняної альтернативи, не запускати її без Dr₀ і фаз."""
    sow, harvest = _date(entry.get("посів")), _date(entry.get("збирання"))
    point, series, weather_reason = _weather(field_dir, asof)
    daily_ok = bool(sow and harvest and series and
                    _daily(series, sow, harvest + timedelta(days=1)) is not None)
    columns = {
        "опади_ET0": daily_ok,
        "вологість_0_7_см": False,
        "температура_0_7_см": False,
        "снігопад_см": False,
        "SWE_мм": False,
        "вологість_7_28_см": False,
        "вологість_28_100_см": False,
    }
    names = {
        "вологість_0_7_см": "soil_moisture_0_to_7cm_mean (m³/m³)",
        "температура_0_7_см": "soil_temperature_0_to_7cm_mean (°C)",
        "снігопад_см": "snowfall_sum (cm)",
        "вологість_7_28_см": "soil_moisture_7_to_28cm_mean (m³/m³)",
        "вологість_28_100_см": "soil_moisture_28_to_100cm_mean (m³/m³)",
        "SWE_мм": "snow_water_equivalent (mm)",
    }
    if point and sow and harvest and harvest >= sow:
        path = field_dir.parent / "_прийом_погоди" / (point + ".csv")
        with path.open(encoding="utf-8-sig", newline="") as stream:
            # CSV ERA5-Land містить три рядки метаданих перед заголовком діб.
            for _ in range(3):
                next(stream, None)
            rows = csv.DictReader(stream)
            seen = Counter()
            valid = Counter()
            available = {key: names[key] in (rows.fieldnames or ()) for key in names}
            for row in rows:
                day = _date(row.get("time"))
                if day is None or not sow <= day <= harvest:
                    continue
                seen[day] += 1
                for key, present in available.items():
                    if not present:
                        continue
                    try:
                        value = float(row[names[key]])
                    except (TypeError, ValueError):
                        continue
                    if isfinite(value):
                        valid[(key, day)] += 1
            days = (harvest - sow).days + 1
            unique = len(seen) == days and all(n == 1 for n in seen.values())
            for key in names:
                columns[key] = bool(unique and available[key] and
                                    all(valid[(key, sow + timedelta(days=i))] == 1 for i in range(days)))
    return {
        "горизонт": "після відтавання → жнива; дату відтавання не підтверджено",
        "погодні_входи": columns,
        "погода_причина": weather_reason if weather_reason else (None if daily_ok else "немає повного добового P/ET0"),
        "початковий_стан_кореня": "не підтверджено: 0–7 см не є всім ефективним кореневим шаром",
        "фенологія_для_Kc": "не підтверджено: календарні вікна не є спостереженими фазами",
        "альтернативи_ініціалізації": {
            "близький_вимір": "немає канонічного входу профільної вологості й перенесення потоків",
            "безперервний_стан": "чинний баланс не відтворює зимовий спокій і снігові потоки",
            "ERA5_Land_шари": ("кандидат для звірки, але не польовий Dr₀" if
                                columns["вологість_0_7_см"] and columns["вологість_7_28_см"] and
                                columns["вологість_28_100_см"] else "немає повного кореневого профілю шарів"),
            "сценарний_інтервал": "не визначено обґрунтованих меж початкового запасу",
        },
        "стан": "не_готово", "кореневий_баланс": None, "історичний_вплив_т_га": None,
        "джерело": f"_прийом_погоди/{point}.csv" if point else None,
    }


def _daily(series, start, end):
    counts = Counter(d for d in series.дати if start <= d < end)
    rows = {}
    for index in range((end - start).days):
        day = start + timedelta(days=index)
        if counts[day] != 1:
            return None
        i = series.і(day)
        values = series.колонки["et0"][i], series.колонки["p"][i]
        if not all(isfinite(v) and v >= 0 for v in values):
            return None
        rows[day.isoformat()] = values
    return rows


def _zone_result(params, crop, start, end, daily, sample):
    wp, fc = ВБ.вода_ґрунту(params["педотрансфер"], *(sample[k] for k in SOIL_KEYS))
    if not 0 <= wp < fc <= 1:
        return None
    balance = ВБ.прогнати(daily, start, (end-start).days, params["культури"][crop], wp, fc,
                          params["пороги_розробника"])
    stages = balance["стадії"]
    if not balance["досить_даних"] or any(stage["відношення"] is None for stage in stages):
        return None
    loss, reason, ky = ФАО.частка_води(crop, balance["відношення"], params)
    return {"зона": sample["zone_id"], "дата_проби": sample["дата_відбору"],
            "проба_після_сівби": _date(sample["дата_відбору"]) > start,
            "wp_м3_м3": round(wp, 5), "fc_м3_м3": round(fc, 5),
            "eta_мм": round(balance["eta"], 3), "etc_мм": round(balance["etc"], 3),
            "дефіцит_ET_мм": round(balance["etc"] - balance["eta"], 3),
            "eta_etc_сезону": round(float(balance["відношення"]), 6),
            "модельна_нестача_врожаю_pct": round(100*loss, 4) if loss is not None else None,
            "причина_без_відгуку": reason, "Ky": ky,
            "фази": [{"фаза": s["фаза"], "з": s["з"], "по": s["по"],
                      "eta_мм": s["eta"], "etc_мм": s["etc"],
                      "eta_etc": round(float(s["відношення"]), 6)} for s in stages]}


def _source(path, where, inputs):
    record = {"шлях": path, "рядок_або_json_path": where, "підзначення_sha256": _digest(inputs)}
    if path == "історія/ґрунт.json":
        record.update(тип_джерела="лабораторна_проба", значення=dict(inputs))
    elif path == "історія/загальне.json":
        record.update(тип_джерела="первинний_сезон", значення=dict(inputs))
    elif path.endswith(".csv"):
        record.update(тип_джерела="добовий_реаналіз", значення={
            "початок": min(inputs), "кінець": max(inputs), "межі_включно": True,
            "кількість_діб": len(inputs), "одиниця": "мм/добу", "колонки": [ВБ.ET0, ВБ.ДОЩ]})
    elif path == "_прийом_погоди/метеоточки.json":
        record.update(тип_джерела="прив’язка_погодної_клітинки",
                      значення={"поле": inputs[0], "метеоточка": inputs[1]})
    else:
        record.update(тип_джерела="параметри_методу", правило_id="A1.9", метод_id=ФАО.МЕТОД_ВОДИ)
    return record


def _calculate(field_dir, year, entry, params, window, point, series, soil, asof, mode):
    start, end = window
    crop = entry["культура"]
    samples = _samples(field_dir.name, soil, start, asof, mode)
    if not samples:
        return None, [], "немає однозначної датованої зональної проби піску, глини й органічної речовини для режиму"
    daily = _daily(series, start, end)
    if daily is None:
        return None, [], "у вікні є пропущені, повторні або некоректні добові ET0 чи опади"
    sample_sources, zones = [], []
    for _, pointer, sample in samples:
        result = _zone_result(params, crop, start, end, daily, sample)
        if result:
            zones.append(result)
            sample_sources.append(_source("історія/ґрунт.json", pointer,
                                          {k: sample[k] for k in ("field_id","zone_id","дата_відбору",*SOIL_KEYS)}))
    if not zones:
        return None, [], "педотрансфер або попит ETc принаймні однієї фази не дозволяє порівняти модельні фази"
    # Порядок перевірки фаз за часткою незадоволеного попиту, без порога втрат урожаю.
    ordered = sorted((dict(s, зона=z["зона"]) for z in zones for s in z["фази"]),
                     key=lambda row: (row["eta_etc"], row["з"], row["зона"]))
    first = ordered[0]
    priority = None
    if first["eta_etc"] < 1:
        priority = {**first, "критерій": "найменше фазне ETa/ETc серед оцінених зон",
                    "однакових_мінімумів": sum(1 for s in ordered if s["eta_etc"] == first["eta_etc"])}
    losses = [z["модельна_нестача_врожаю_pct"] for z in zones if z["модельна_нестача_врожаю_pct"] is not None]
    sources = [
        _source("історія/загальне.json", f"/роки/{year}", {k: entry.get(k) for k in
                ("культура","посів","збирання","зрошення","дата_посіву_у_джерелі","впевненість_дати_посіву","джерело_дати_посіву","рід")}),
        _source("_прийом_погоди/метеоточки.json", "поле → погодна клітинка", [field_dir.name,point]),
        _source(f"_прийом_погоди/{point}.csv", f"[{start},{end}): {ВБ.ET0}, {ВБ.ДОЩ}", daily),
        *sample_sources,
        _source("app/core/фактор_поля/params/стеля_врожаю.json", f"/культури/{crop}; /педотрансфер; /пороги_розробника",
                [params["культури"][crop], params["педотрансфер"], params["пороги_розробника"]]),
    ]
    value = {"сезон": year, "культура": crop, "посів": start.isoformat(), "збирання": end.isoformat(),
             "діб": len(daily), "метеоточка": point, "зони": zones, "зон_оцінено": len(zones),
             "статус": "умовна_ретроспективна_модель", "база": BASIS, "метод": MODEL,
             "модельна_нестача_врожаю_pct": [min(losses), max(losses)] if losses else None,
             "одиниця": "% досяжного за водою врожаю (мінімум і максимум серед оцінених зон)",
             "пріоритет_перевірки": priority,
             "враховано_разом": ["погода", "вікно сівба–збирання", "водоутримання ґрунту", "розвиток кореня", "фази культури"],
             "припущення": ["богарний сценарій без поливу, Dr=0 від польової вологоємності на сівбу",
                          "Kc, глибина кореня та тривалість фаз модельні; добова погода — реаналіз клітинки",
                          "поверхневу пробу поширено на модельний кореневий шар"],
             "проба_як_пізніший_проксі": any(z["проба_після_сівби"] for z in zones),
             "межа": "Фази, ґрунт і строк уже враховані у водному шляху. Окремих втрат та польової суми з них немає."}
    return value, sources, None


def зібрати(тека_поля, *, сезон, дата_знань=None, режим="пояснення"):
    """Останній придатний завершений ярий сезон у штатному виді знімка."""
    field_dir = Path(тека_поля)
    asof = date.fromisoformat(дата_знань) if дата_знань else None
    if режим not in ("рішення", "пояснення") or (режим == "рішення" and asof is None):
        raise ValueError("режим рішення потребує дати знань")
    history = _read(field_dir / "історія" / "загальне.json").get("роки", {})
    _, _, soil = знімок_прийнятих_аналізів(field_dir)
    params = ВБ.параметри()
    attempts, sources, value = [], [], None
    point, series, weather_reason = _weather(field_dir, asof) if history else (None, None, None)
    for year in sorted((int(y) for y in history if y.isdecimal() and int(y) <= сезон), reverse=True):
        entry = history[str(year)]
        if not isinstance(entry, dict):
            continue
        window, reason = _window(entry, year, params, asof)
        if window:
            reason = weather_reason
            if reason is None:
                value, sources, reason = _calculate(field_dir, year, entry, params, window, point,
                                                    series, soil, asof, режим)
        gap = "межа_реалізації_методу" if reason in (NO_WINTER, NO_CROP) else "умови_або_входи"
        attempt = {"метод": "A1.9", "сезон": year, "стан": "пропущено" if reason else "застосовано",
                   "вид_прогалини": gap if reason else None, "чому": reason}
        if reason == NO_WINTER:
            attempt["готовність_весняного_маршруту"] = _winter_readiness(field_dir, entry, asof)
        attempts.append(attempt)
        if value:
            break
    if not attempts:
        attempts.append({"метод": "A1.9", "сезон": сезон, "стан": "пропущено", "вид_прогалини": "вхід_сезону",
                         "чому": "немає завершеного історичного сезону"})
    priority = value["пріоритет_перевірки"] if value else None
    if value:
        reason = (f"У сезоні {value['сезон']} найменше фазне ETa/ETc ({priority['eta_etc']:.4f}) "
                  f"припало на фазу «{priority['фаза']}»." if priority else
                  "За розрахунком у перевірених зонах покрито весь фазний попит на воду.")
    else:
        reason = " | ".join(dict.fromkeys(x["чому"] for x in attempts if x["чому"])) or "немає завершеного історичного сезону"
    method_limits = [x["чому"] for x in attempts if x["вид_прогалини"] == "межа_реалізації_методу"]
    input_limits = [x["чому"] for x in attempts if x["вид_прогалини"] not in (None, "межа_реалізації_методу")]
    if value:
        decision_state = "релевантно" if priority else "без_зміни_за_наявними_даними"
        evidence = "умовний зональний сценарій"
    elif method_limits:
        decision_state = "потрібна_перевірка"
        evidence = "непідключений придатний варіант моделі"
        reason = "Виконавцю ядра перевірити або підключити предметний метод: " + " / ".join(dict.fromkeys(method_limits))
        if input_limits:
            reason += ". Окремі невиконані умови чи входи: " + " / ".join(dict.fromkeys(input_limits))
    else:
        decision_state = "потрібні_дані"
        evidence = "входи не підтверджено"
    states = {}
    for direction in DIRECTIONS:
        states[direction] = {"стан": decision_state,
                             "роль": "час водного навантаження" if direction == "сівба" else "забезпеченість водою у фазах",
                             "чутливість": "модельна; ефект майбутньої зміни не визначено",
                             "доказовість": evidence,
                             "масштаб": "оцінені зони × фази одного історичного сезону",
                             "чому": reason, "джерело": sources or [{"метод": "A1.9", "перевірені_сезони": attempts}],
                             "пріоритет_перевірки": priority}
    finding_id = _digest([field_dir.parent.name, field_dir.name, сезон, FACTOR_ID])[:16]
    factor = {"factor_id": FACTOR_ID, "finding_id": finding_id, "назва": "Водозабезпеченість за фазами у зонах поля",
              "стан": value["статус"] if value else "не_оцінено", "значення_поля": value, "для_поля": reason if not value and not method_limits else None,
              "method_id": "A1.9", "механізм": MODEL, "база": BASIS, "чому": reason,
              "напрям_впливу": ("обмеження" if priority else "нейтрально") if value else "невідомо",
              "керованість": "ґрунт і погода задають контекст для вибору технології солвером",
              "джерела": sources, "перевірені_сезони": attempts,
              "звірка_реєстру_неба": {"код": "ПЛ-003", "стан_картки": "сценарний; на перевірці",
                                       "роль": "предметний зв'язок; величину дає чинний A1.9"},
              "стани_рішень": states, "напрями_рішень": list(DIRECTIONS), "пов'язані_дії": [],
              "історичний_вплив_т_га": None, "історичний_вплив_грн": None,
              "майбутній_ефект_т_га": None, "майбутній_ефект_грн": None}
    factor["revision"] = _digest([factor, asof.isoformat() if asof else None, режим, MODEL])
    return factor



def _calendar_totals(series, start, end):
    """Ті самі включні межі та округлення, що у факти.показники."""
    rows = _daily(series, start, end + timedelta(days=1))
    if rows is None:
        return None, None
    return {"опади_мм": round(sum(p for _, p in rows.values()), 0),
            "ET0_мм": round(sum(et for et, _ in rows.values()), 0),
            "баланс_мм": round(sum(p - et for et, p in rows.values()), 0)}, _digest(rows)


def _calendar_reference(series, start, end, season):
    # Лише завершені аналоги цього самого календарного вікна та клітинки.
    # У давнішого аналога кількість діб може відрізнятися через 29 лютого.
    from statistics import median

    balances, used = [], []
    for year in range(1991, season):
        try:
            a = start.replace(year=year + start.year - season)
            b = end.replace(year=year + end.year - season)
        except ValueError:  # дата 29 лютого не має відповідника
            continue
        if a.year < 1991:
            continue
        total, stamp = _calendar_totals(series, a, b)
        if total is not None:
            balances.append(total["баланс_мм"])
            used.append([a.isoformat(), b.isoformat(), stamp])
    return len(balances), (round(median(balances), 1) if balances else None), used


def експозиція_сезону(факти_сезону, сезон, *, тека_поля=None, дата_знань=None):
    """Календарний P−ET0 для озимої пшениці без оцінки втрат від посухи чи зимівлі."""
    facts = факти_сезону or {}
    season_data = facts.get(str(сезон)) or {}
    crop = season_data.get("культура")
    out = {"method_id": "погода.календарна_експозиція", "сезон": сезон, "культура": crop,
           "стан": "не_оцінено", "повне_покриття_сезону": False, "фази": [], "пропуски": [], "джерела": [],
           "база": "медіана P−ET0 за те саме календарне вікно попередніх сезонів у тій самій погодній клітинці",
           "межа": "Інтервали календарні. P−ET0 характеризує атмосферну експозицію; запас кореневої води, "
                    "перезимівлю та внесок у врожай цей показник не визначає."}

    def finish():
        out["послідовність_нижче_медіани"] = None
        if (out["стан"] == "оцінено" and out["повне_покриття_сезону"] and
                out["фази"] and all(row["контраст_мм"] is not None for row in out["фази"])):
            runs, run = [], []
            for row in out["фази"]:
                if row["контраст_мм"] < 0:
                    run.append(row)
                elif run:
                    runs.append(run)
                    run = []
            if run:
                runs.append(run)
            if runs:
                chosen = max(runs, key=lambda r: (sum(x["діб"] for x in r), len(r)))
                out["послідовність_нижче_медіани"] = {
                    "фаз": len(chosen), "діб": sum(x["діб"] for x in chosen),
                    "з": chosen[0]["з"], "по": chosen[-1]["по"],
                    "сума_фазових_відхилень_мм": round(sum(x["контраст_мм"] for x in chosen), 1),
                    "база": "сума відхилень від окремих календарних медіан фаз; не медіана сезону",
                }
        contrasts = [row["контраст_мм"] for row in out["фази"] if row["контраст_мм"] is not None]
        if any(x != 0 for x in contrasts):
            state = "релевантно"
            why = "Підтверджено відхилення P−ET0 від медіани: зіставити умови відповідного вікна з польовими спостереженнями."
        elif contrasts and out["стан"] == "оцінено" and out["повне_покриття_сезону"]:
            state = "без_зміни_за_наявними_даними"
            why = "В усіх перевірених вікнах атмосферний баланс збігається з історичною медіаною у точності агрегату."
        else:
            state = "потрібні_дані"
            why = "Для висновку потрібні перевірені поточні суми й порівнянна історична база у календарних вікнах."
        out.update(стан_рішення=state, підстава_рішення=why)
        # Хеш усього CSV ідентифікує фізичну копію. Ревізія самого висновку
        # залежить від полів агрегату та добових P/ET0 тільки використаних вікон.
        content_sources = [{k: v for k, v in source.items() if k != "файл_sha256"}
                           for source in out["джерела"]]
        out["revision"] = _digest({**out, "поле": facts.get("поле"), "джерела": content_sources})
        return out

    def reject(reason):
        out["пропуски"].append({"чому": reason})
        return finish()

    if facts.get("сезон") != сезон or crop != "Пшениця озима" or not facts.get("погода_фаз"):
        return reject("немає агрегатів календарних фаз озимої пшениці цього сезону")
    if not тека_поля:
        return reject("для звірки добового покриття й історичної бази потрібен CSV зі знімка")
    root = Path(тека_поля)
    if facts.get("поле") != root.name:
        return reject("поле агрегату відрізняється від поля знімка")
    history = _read(root / "історія" / "загальне.json").get("роки", {}).get(str(сезон)) or {}
    if history.get("культура") != crop or history.get("рід") == "план":
        return reject("сезон або культура фактичного первинного журналу не збігається")
    asof = date.fromisoformat(дата_знань) if дата_знань else None
    if asof and (_date(history.get("записано")) or date.min) > asof:
        return reject("первинний запис культури пізніший за дату знань")
    point, series, reason = _weather(root, asof)
    if reason or point != facts.get("погодна_зона"):
        return reject(reason or "погодна клітинка агрегату не збігається з прив'язкою поля")

    sow, harvest = _date(history.get("посів")), _date(history.get("збирання"))
    raw_weather = (root.parent / "_прийом_погоди" / (point + ".csv")).read_bytes()
    if sha256(raw_weather.replace(b"\r\n", b"\n")).hexdigest() != series.відбиток:
        return reject("погодний файл змінився під час читання; потрібен узгоджений знімок")
    last = None
    used_weather, used_aggregates = [], []
    for phase in facts["погода_фаз"]:
        name = phase.get("фаза")
        window = phase.get("вікно") or []
        start, end = (_date(d) for d in window) if len(window) == 2 else (None, None)
        observed = phase.get(str(сезон)) or {}
        if (not start or not end or end < start or not name or not observed
                or start.year < сезон - 1 or end.year > сезон or (last is not None and start <= last)
                or (sow and start < sow) or (harvest and end > harvest) or (asof and end > asof)):
            out["пропуски"].append({"фаза": name, "чому": phase.get("прогалина") or "немає придатного вікна цього сезону"})
            continue
        last = end
        days = (end - start).days + 1
        totals, current_stamp = _calendar_totals(series, start, end)
        used_weather.append([start.isoformat(), end.isoformat(), current_stamp])
        used_aggregates.append([name, window, {k: observed.get(k) for k in ("дні", "опади_мм", "ET0_мм", "баланс_мм")}])
        if totals is None or observed.get("дні") != days or any(observed.get(k) != v for k, v in totals.items()):
            out["пропуски"].append({"фаза": name, "чому": "добові ET0, опади або суми у вікні не підтверджені"})
            continue
        n, median, historical_stamps = _calendar_reference(series, start, end, сезон)
        used_weather.extend(historical_stamps)
        reference = (phase.get("проти_35_сезонів") or {}).get("баланс_мм") or {}
        used_aggregates.append([reference.get("сезонів"), reference.get("норма_медіана")])
        comparable = n > 0 and reference.get("сезонів") == n and reference.get("норма_медіана") == median
        if not comparable:
            out["пропуски"].append({"фаза": name, "чому": "медіана чи число повних календарних аналогів не підтвердилися"})
        out["фази"].append({"фаза": name, "з": start.isoformat(), "по": end.isoformat(), "діб": days,
                            **totals, "медіана_балансу_мм": median if comparable else None,
                            "сезонів_бази": n if comparable else None,
                            "контраст_мм": round(totals["баланс_мм"] - median, 1) if comparable else None})
    if out["фази"]:
        phases = out["фази"]
        contiguous = all(_date(a["по"]) + timedelta(days=1) == _date(b["з"]) for a, b in zip(phases, phases[1:]))
        out["повне_покриття_сезону"] = bool(contiguous and sow == _date(phases[0]["з"]) and harvest == _date(phases[-1]["по"]))
        out["стан"] = "частково" if out["пропуски"] else "оцінено"
    out["джерела"] = [
        {"шлях": f"дані/факти_{root.name}.json", "рядок_або_json_path": "/погода_фаз",
         "тип_джерела": "календарний_агрегат", "підзначення_sha256": _digest(used_aggregates)},
        _source("_прийом_погоди/метеоточки.json", "поле → погодна клітинка", [root.name, point]),
        {"шлях": f"_прийом_погоди/{point}.csv", "тип_джерела": "добовий_реаналіз",
         "файл_sha256": sha256(raw_weather).hexdigest(), "підзначення_sha256": _digest(used_weather),
         "колонки": [ВБ.ET0, ВБ.ДОЩ], "одиниця": "мм/добу"},
        {"шлях": "app/core/аналітика_поля/факти.py", "тип_джерела": "правило_методу",
         "рядок_або_json_path": "ФАЗИ; показники; фаза_проти_історії"},
    ]
    return finish()
