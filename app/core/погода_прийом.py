# -*- coding: utf-8 -*-
"""Погода сезону в програмі (план робочого фактора, B4).

Перенесено з приватного кроку 5 бази (`_АІК_база/крок5_погода.py`) без
зміни логіки: `weather_daily`, `weather_season`, `weather_season_all`.
Добовий ряд — CSV метеоточок (Open-Meteo, по файлу на точку). Вікно
сезону — від дати посіву до дати збирання того самого рядка, обрізане
кліматичною межею вегетації (`вікно_вегетації`).

Означення, які треба знати, читаючи числа:
- «сума активних температур вище 10» — сума СЕРЕДНЬОДОБОВИХ температур
  за доби, коли середня була 10 °C і вище;
- опади_осінь — вересень–листопад вікна; опади_весна — березень–травень;
- дефіцит_вологи = опади вікна мінус ET0 вікна;
- днів_Tmin_нижче_мінус15_взимку рахується лише в грудні–лютому.

Програма викликає це в ланцюгу «Перерахувати» після бази з історії: нова
дата посіву з форми одразу дістає своє погодне вікно.
"""

import collections
import csv
import datetime
import io
import json
import os
import statistics

from app.core import вікно_вегетації as ВВ

ФАЙЛИ = ("weather_daily", "weather_season", "weather_season_all")
МЕЖА_ДІБ = 400  # жодна однорічна культура тут не росте довше; більше — хиба дати


def _д(s):
    return datetime.date.fromisoformat(s)


# Файли рядів метеоточок: пілот — порядкові «AIK_WX-NN», нові господарства —
# сталі ідентифікатори з координат «МТ_N…_E…» (правило 3 км, план «стиль A», К5).
# Погодні зони Copernicus ERA5-Land — «ПЗ_NN» за номером зони (`погодні_зони.py`).
ПРЕФІКСИ_ТОЧОК = ("AIK_WX-", "МТ_", "ПЗ_")
МАНІФЕСТ = "метеоточки.json"


def _файл_точки(ім):
    return ім.startswith(ПРЕФІКСИ_ТОЧОК) and ім.endswith(".csv")


def маніфест(тека_погоди):
    """Маніфест метеоточок (правило 3 км): точка, її поля, клітинка джерела. Немає — None."""
    try:
        with io.open(os.path.join(тека_погоди, МАНІФЕСТ), encoding="utf-8") as ф:
            return json.load(ф)
    except (OSError, ValueError, TypeError):
        return None


def добовий_ряд(тека_погоди):
    """CSV метеоточок → (колонки, {точка: {дата: значення}}, рядки weather_daily)."""
    колонки, добове, рядки = None, {}, []
    for ім in sorted(os.listdir(тека_погоди)):
        if not _файл_точки(ім):
            continue
        точка = ім[:-4]
        with io.open(os.path.join(тека_погоди, ім), encoding="utf-8") as ф:
            ф.readline(); ф.readline(); ф.readline()
            читач = csv.reader(ф)
            шапка = next(читач)
            if колонки is None:
                колонки = шапка
            добове[точка] = {}
            for р in читач:
                if not р or not р[0]:
                    continue
                знач = [None if v == "" else float(v) for v in р[1:]]
                добове[точка][р[0]] = знач
                рядки.append({"метеоточка_id": точка, "дата": р[0],
                              **{колонки[i + 1]: знач[i] for i in range(len(знач))}})
    return колонки, добове, рядки


def точки(тека_погоди):
    try:
        return {ім[:-4] for ім in os.listdir(тека_погоди) if _файл_точки(ім)}
    except OSError:
        return set()


def тека_погоди(корінь, господарство, fields_all):
    """Тека CSV цього господарства: `<г>/_прийом_погоди`, інакше та підтека
    спільного `_прийом_погоди`, що покриває всі метеоточки реєстру полів."""
    потрібні = {f.get("метеоточка_id") for f in fields_all} - {None}
    кандидати = [os.path.join(корінь, господарство, "_прийом_погоди")]
    спільна = os.path.join(корінь, "_прийом_погоди")
    if os.path.isdir(спільна):
        кандидати += [os.path.join(спільна, і) for і in sorted(os.listdir(спільна))]
    for тека in кандидати:
        є = точки(тека)
        if є and потрібні <= є:
            return тека
    return None


def обчислити(тека_погоди, база, корінь_продукту, параметри_звіту):
    """Три таблиці погоди з добового ряду і бази (`fields_all`, `agronomy`, `yields_all`).

    `база` — словник цих трьох списків; `параметри_звіту` — тека з
    `культури_погода.json` (базові температури культур).
    """
    fields_all, агро, yields_all = база["fields_all"], база["agronomy"], база["yields_all"]
    колонки, добове, рядки_daily = добовий_ряд(тека_погоди)
    І = {ім: i for i, ім in enumerate(колонки[1:])}
    TMAX = І["temperature_2m_max (°C)"]; TMIN = І["temperature_2m_min (°C)"]
    TMEAN = І["temperature_2m_mean (°C)"]; ОПАДИ = І["precipitation_sum (mm)"]
    РАД = І["shortwave_radiation_sum (MJ/m²)"]; ET0 = І["et0_fao_evapotranspiration (mm)"]
    ВОЛОГА = І["soil_moisture_0_to_7cm_mean (m³/m³)"]; TҐРУНТУ = І["soil_temperature_0_to_7cm_mean (°C)"]
    VPD = І["vapour_pressure_deficit_max (kPa)"]
    TMEAN_ПО_ТОЧЦІ = {т: {д_: з[TMEAN] for д_, з in ряд.items() if з[TMEAN] is not None}
                      for т, ряд in добове.items()}

    with io.open(os.path.join(параметри_звіту, "культури_погода.json"), encoding="utf-8") as ф:
        реєстр = json.load(ф)
    БАЗА_C = {к["назва"]: к.get("gdd_база_C") for к in реєстр["культури"]}
    with io.open(os.path.join(корінь_продукту, "app", "core", "фактор_поля", "params", "стеля_врожаю.json"),
                 encoding="utf-8") as ф:
        стеля = json.load(ф)
    ДІБ_СЕЗОНУ = {к: sum(v["фази"]) for к, v in стеля["культури"].items()}

    def обрізати_вікно(точка, культура, д_посіву, д_збирання):
        if not культура or not д_посіву or not д_збирання:
            return д_збирання, False, None
        ряд = TMEAN_ПО_ТОЧЦІ.get(точка)
        if not ряд:
            return д_збирання, False, None
        return ВВ.кінець_вікна(д_посіву, д_збирання, ряд, БАЗА_C.get(культура), ДІБ_СЕЗОНУ.get(культура))

    def підозра(з_дати, по_дату):
        if з_дати is None:
            return "немає дати посіву"
        if по_дату is None:
            return "немає дати збирання"
        if по_дату < з_дати:
            return "дата збирання раніша за дату посіву"
        if (по_дату - з_дати).days > МЕЖА_ДІБ:
            return "вікно довше за %d діб — дата збирання не з цього сезону" % МЕЖА_ДІБ
        return None

    def сезон(точка, з_дати, по_дату):
        таблиця = добове.get(точка)
        if таблиця is None or підозра(з_дати, по_дату):
            return None
        вих = {"опади_сума_мм": 0.0, "опади_осінь_мм": 0.0, "опади_весна_мм": 0.0,
               "сума_активних_температур_вище_10": 0.0, "ET0_сума_мм": 0.0,
               "радіація_сума_МДж": 0.0, "днів_VPD_вище_2кПа": 0, "днів_Tmax_вище_30": 0,
               "днів_Tmin_нижче_мінус15_взимку": 0, "діб_у_вікні": 0, "діб_без_даних": 0}
        вологи, день = [], з_дати
        while день <= по_дату:
            v = таблиця.get(день.isoformat())
            вих["діб_у_вікні"] += 1
            if v is None:
                вих["діб_без_даних"] += 1
                день += datetime.timedelta(days=1)
                continue
            if v[ОПАДИ] is not None:
                вих["опади_сума_мм"] += v[ОПАДИ]
                if день.month in (9, 10, 11):
                    вих["опади_осінь_мм"] += v[ОПАДИ]
                if день.month in (3, 4, 5):
                    вих["опади_весна_мм"] += v[ОПАДИ]
            if v[TMEAN] is not None and v[TMEAN] >= 10:
                вих["сума_активних_температур_вище_10"] += v[TMEAN]
            if v[ET0] is not None:
                вих["ET0_сума_мм"] += v[ET0]
            if v[РАД] is not None:
                вих["радіація_сума_МДж"] += v[РАД]
            if v[VPD] is not None and v[VPD] > 2:
                вих["днів_VPD_вище_2кПа"] += 1
            if v[TMAX] is not None and v[TMAX] > 30:
                вих["днів_Tmax_вище_30"] += 1
            if v[TMIN] is not None and v[TMIN] < -15 and день.month in (12, 1, 2):
                вих["днів_Tmin_нижче_мінус15_взимку"] += 1
            if v[ВОЛОГА] is not None:
                вологи.append(v[ВОЛОГА])
            день += datetime.timedelta(days=1)
        for k in ("опади_сума_мм", "опади_осінь_мм", "опади_весна_мм",
                  "сума_активних_температур_вище_10", "ET0_сума_мм", "радіація_сума_МДж"):
            вих[k] = round(вих[k], 1)
        вих["дефіцит_вологи_мм"] = round(вих["опади_сума_мм"] - вих["ET0_сума_мм"], 1)
        вих["вологість_ґрунту_середня"] = round(statistics.fmean(вологи), 4) if вологи else None
        return вих

    def T_ґрунту(точка, дата_посіву):
        v = добове.get(точка, {}).get(дата_посіву) if дата_посіву else None
        return None if v is None else v[TҐРУНТУ]

    def рядок(fid, рік, культура_вих, точка, з_дати, по_дату, д_посіву, д_збирання, джерело):
        кінець, скориговано, чому_обрізано = обрізати_вікно(точка, культура_вих, д_посіву, д_збирання)
        по_дату = _д(кінець) if кінець else по_дату
        м = сезон(точка, з_дати, по_дату)
        р = {"field_id": fid, "рік": рік, "культура": культура_вих,
             "дата_посіву": д_посіву, "дата_збирання": кінець,
             "дата_збирання_заявлена": д_збирання,
             "вікно_скориговане": скориговано, "чому_обрізано": чому_обрізано,
             "джерело_вікна": джерело, "метеоточка_id": точка,
             "днів_вегетації": (по_дату - з_дати).days if (з_дати and по_дату and по_дату >= з_дати) else None,
             "T_ґрунту_на_посіві": T_ґрунту(точка, д_посіву)}
        чому = підозра(з_дати, по_дату)
        р["вікно_підозріле"] = "так" if чому else "ні"
        р["чому_підозріле"] = чому
        р.update(м or {})
        return р

    метеоточка = {f["field_id"]: f["метеоточка_id"] for f in fields_all}
    збирання = {(y["field_id"], y["рік"]): y["дата_збирання"] for y in yields_all}
    посів_факт = {(a["field_id"], a["рік"]): a["дата_посіву"] for a in агро}

    season = []
    for a in агро:
        fid, рік, культура = a["field_id"], a["рік"], a["культура"]
        точка = метеоточка[fid]
        if культура == "Чорний пар":
            season.append(рядок(fid, рік, None, точка, datetime.date(рік, 1, 1), datetime.date(рік, 12, 31),
                                None, None, "календарний рік (чорний пар)"))
            continue
        д_посіву = a["дата_посіву"]
        д_збирання = збирання.get((fid, рік))
        season.append(рядок(fid, рік, культура, точка, _д(д_посіву) if д_посіву else None,
                            _д(д_збирання) if д_збирання else None, д_посіву, д_збирання, "факт"))

    зсуви = collections.defaultdict(list)
    for a in агро:
        if a["культура"] in (None, "Чорний пар") or not a["дата_посіву"]:
            continue
        зсуви[a["культура"]].append((_д(a["дата_посіву"]) - datetime.date(a["рік"], 1, 1)).days)
    медіана_зсуву = {к: int(statistics.median(v)) for к, v in зсуви.items()}

    season_all = []
    for y in yields_all:
        fid, рік, культура = y["field_id"], y["рік"], y["культура"]
        точка = метеоточка.get(fid)
        д_збирання = y["дата_збирання"]
        if культура == "Чорний пар":
            season_all.append(рядок(fid, рік, None, точка, datetime.date(рік, 1, 1), datetime.date(рік, 12, 31),
                                    None, д_збирання, "календарний рік (чорний пар)"))
            continue
        факт = посів_факт.get((fid, рік))
        if факт:
            д_посіву, джерело = факт, "факт"
        elif культура in медіана_зсуву:
            д_посіву = (datetime.date(рік, 1, 1) + datetime.timedelta(days=медіана_зсуву[культура])).isoformat()
            джерело = "медіана по культурі"
        else:
            д_посіву, джерело = None, "немає ні факту, ні медіани"
        season_all.append(рядок(fid, рік, культура, точка, _д(д_посіву) if д_посіву else None,
                                _д(д_збирання) if д_збирання else None, д_посіву, д_збирання, джерело))
    # Ряд погодної зони тягнеться з 1991 року (для норми); у weather_daily — як у пілота:
    # з 1 липня року перед першим сезоном бази. У пілота ряд і так починається з цієї доби.
    роки = [int(р["рік"]) for р in агро + yields_all if str(р.get("рік") or "").isdigit()]
    if роки:
        від = "%d-07-01" % (min(роки) - 1)
        рядки_daily = [р for р in рядки_daily if р["дата"] >= від]
    return {"weather_daily": рядки_daily, "weather_season": season, "weather_season_all": season_all}


def записати(тека_бази, таблиці, кінець_рядка="\r\n"):
    """Записати так само, як крок 5: indent=1, кирилиця як є, той самий кінець рядка."""
    for ім, дані in таблиці.items():
        текст = json.dumps(дані, ensure_ascii=False, indent=1)
        with open(os.path.join(тека_бази, ім + ".json"), "w", encoding="utf-8", newline="") as ф:
            ф.write(текст.replace("\n", кінець_рядка))


def прочитати_базу(тека_бази):
    вих = {}
    for ім in ("fields_all", "agronomy", "yields_all"):
        with io.open(os.path.join(тека_бази, ім + ".json"), encoding="utf-8") as ф:
            вих[ім] = json.load(ф)
    return вих


def відпечаток_джерела(корінь, господарство):
    """Відпечаток CSV метеоточок (імʼя, розмір, час зміни): новий день ряду
    робить останній розрахунок застарілим. None — джерела немає."""
    import hashlib
    from app.core import база_господарства as БГ
    try:
        with io.open(os.path.join(БГ.тека_бази(корінь, господарство), "fields_all.json"), encoding="utf-8") as ф:
            fields_all = json.load(ф)
    except (OSError, ValueError):
        return None
    тека = тека_погоди(корінь, господарство, fields_all)
    if not тека:
        return None
    h = hashlib.sha256()
    for ім in sorted(точки(тека)):
        с = os.stat(os.path.join(тека, ім + ".csv"))
        h.update(("%s|%d|%d\n" % (ім, с.st_size, с.st_mtime_ns)).encode("utf-8"))
    return h.hexdigest()


# ── Оновлення добового ряду (сторінка «Погода») ────────────────────────────
# Те саме джерело, що дало наявні CSV: Open-Meteo Historical Weather API,
# точка комірки з другого рядка файла, ті самі змінні в тому самому порядку.
ТОЧКА_ДОСТУПУ = "https://archive-api.open-meteo.com/v1/archive"


def _шапка_й_останнє(шлях):
    with io.open(шлях, encoding="utf-8", newline="") as ф:
        рядки = ф.read().split("\n")
    мета = dict(zip(рядки[0].split(","), рядки[1].split(",")))
    колонки = рядки[3].split(",")
    дати = [р.split(",", 1)[0] for р in рядки[4:] if р.strip()]
    return мета, колонки, (дати[0] if дати else None), (дати[-1] if дати else None), len(дати)


def стан_ряду(тека):
    """Для сторінки: по кожній точці — з якої і по яку добу є ряд."""
    вих = []
    for точка in sorted(точки(тека)):
        мета, колонки, перша, остання, діб = _шапка_й_останнє(os.path.join(тека, точка + ".csv"))
        вих.append({"точка": точка, "з": перша, "по": остання, "діб": діб, "змінних": len(колонки) - 1})
    return вих


def _завантажити(url):
    import urllib.request
    with urllib.request.urlopen(url, timeout=60) as в:
        return в.read().decode("utf-8")


def оновити(тека, до_дати=None, завантажити=_завантажити):
    """Дописати в кожен CSV доби після останньої наявної — до `до_дати`
    (за замовчуванням учора). Порожні хвостові доби (реаналіз ще не готовий)
    не дописуються. Файл замінюється атомарно. Повертає скільки діб додано."""
    from urllib.parse import urlencode
    до_дати = до_дати or (datetime.date.today() - datetime.timedelta(days=1)).isoformat()
    підсумок = []
    for точка in sorted(точки(тека)):
        шлях = os.path.join(тека, точка + ".csv")
        мета, колонки, _, остання, _ = _шапка_й_останнє(шлях)
        з = (_д(остання) + datetime.timedelta(days=1)).isoformat() if остання else None
        if not з or з > до_дати:
            підсумок.append({"точка": точка, "додано": 0, "по": остання})
            continue
        запит = urlencode({"latitude": мета["latitude"], "longitude": мета["longitude"],
                           "start_date": з, "end_date": до_дати, "daily": ",".join(
                               к.split(" (")[0] for к in колонки[1:]),
                           "timezone": мета.get("timezone") or "auto", "format": "csv"})
        відповідь = завантажити(ТОЧКА_ДОСТУПУ + "?" + запит).replace("\r\n", "\n").split("\n")
        if len(відповідь) < 4 or відповідь[3].split(",") != колонки:
            підсумок.append({"точка": точка, "додано": 0, "по": остання,
                             "помилка": "відповідь має інші змінні, ніж ряд — не дописано"})
            continue
        нові = [р for р in відповідь[4:] if р.strip() and р.split(",", 1)[0] > остання]
        # Хвіст без середньої температури — реаналіз ще не готовий.
        while нові and not нові[-1].split(",")[колонки.index("temperature_2m_mean (°C)")]:
            нові.pop()
        if нові:
            with io.open(шлях, encoding="utf-8", newline="") as ф:
                текст = ф.read()
            if not текст.endswith("\n"):
                текст += "\n"
            тимчасовий = шлях + ".новий"
            with io.open(тимчасовий, "w", encoding="utf-8", newline="") as ф:
                ф.write(текст + "\n".join(нові) + "\n")
            os.replace(тимчасовий, шлях)
        підсумок.append({"точка": точка, "додано": len(нові),
                         "по": нові[-1].split(",", 1)[0] if нові else остання})
    return підсумок


# ── Метеоточки нового господарства (онбординг) ──────────────────────────────
# Ті самі змінні й порядок, що в ряді пілота: обчислення сезону читає їх за
# назвою колонки, тож інший набір зламав би рахунок мовчки.
ЗМІННІ = ("temperature_2m_max", "temperature_2m_min", "temperature_2m_mean", "precipitation_sum",
          "rain_sum", "snowfall_sum", "shortwave_radiation_sum", "et0_fao_evapotranspiration",
          "wind_speed_10m_max", "relative_humidity_2m_mean", "dew_point_2m_mean",
          "soil_moisture_0_to_7cm_mean", "soil_temperature_0_to_7cm_mean", "vapour_pressure_deficit_max")
КРОК_КОМІРКИ = 0.1  # градуса: поля ближче за ~10 км ділять одну точку ряду


def комірки(центри):
    """Центри полів → комірки сітки 0,1° (центр комірки — середнє центрів полів у ній)."""
    групи = collections.defaultdict(list)
    for ш, д in центри:
        групи[(round(ш / КРОК_КОМІРКИ), round(д / КРОК_КОМІРКИ))].append((ш, д))
    return [(round(statistics.fmean(ш for ш, _ in т), 5), round(statistics.fmean(д for _, д in т), 5))
            for _, т in sorted(групи.items())]


def завести_точки(тека, центри, з_дати, до_дати=None, завантажити=_завантажити, місце=None):
    """Нове господарство: метеоточки за правилом ~3 км і їхній добовий ряд.

    `центри` — [(ключ_поля, широта, довгота)]. Поля, що лежать поруч, ділять
    точку в центрі групи; кожне поле не далі ~3 км від своєї точки; полів з
    місцем немає — одна точка в місці господарства (`місце`). Ідентифікатор
    точки — з координат (`метеоточки.ідентифікатор`), тож нове поле не
    перенумеровує наявних. Поруч пишеться маніфест: точка, її поля, клітинка,
    яку джерело справді віддало. Точки, що вже є, не перезаписуються.
    Мережа потрібна; помилка однієї точки не зупиняє решти й видна в результаті.
    """
    from urllib.parse import urlencode

    from app.core import метеоточки as МТ
    до_дати = до_дати or (datetime.date.today() - datetime.timedelta(days=1)).isoformat()
    os.makedirs(тека, exist_ok=True)
    групи = МТ.групувати(центри, місце=місце)
    вихід = []
    for г in групи:
        точка, ш, д = г["ід"], г["lat"], г["lon"]
        шлях = os.path.join(тека, точка + ".csv")
        if os.path.isfile(шлях):
            вихід.append({"точка": точка, "стан": "уже є"})
            continue
        запит = urlencode({"latitude": ш, "longitude": д, "start_date": з_дати, "end_date": до_дати,
                           "daily": ",".join(ЗМІННІ), "timezone": "auto", "format": "csv"})
        try:
            текст = завантажити(ТОЧКА_ДОСТУПУ + "?" + запит).replace("\r\n", "\n")
        except OSError as помилка:
            вихід.append({"точка": точка, "стан": "помилка", "чому": str(помилка)})
            continue
        рядки = текст.split("\n")
        if len(рядки) < 5 or not рядки[3].startswith("time,"):
            вихід.append({"точка": точка, "стан": "помилка", "чому": "відповідь не схожа на добовий ряд"})
            continue
        with io.open(шлях + ".новий", "w", encoding="utf-8", newline="") as ф:
            ф.write(текст if текст.endswith("\n") else текст + "\n")
        os.replace(шлях + ".новий", шлях)
        вихід.append({"точка": точка, "стан": "заведено", "широта": ш, "довгота": д,
                      "діб": sum(1 for р in рядки[4:] if р.strip())})
    _записати_маніфест(тека, групи)
    return вихід


def _записати_маніфест(тека, групи):
    """Маніфест поруч із рядами: правило, точки, їхні поля, клітинка від джерела."""
    from app.core import метеоточки as МТ
    for г in групи:
        try:
            with io.open(os.path.join(тека, г["ід"] + ".csv"), encoding="utf-8") as ф:
                шапка, значення = ф.readline().strip().split(","), ф.readline().strip().split(",")
            м = dict(zip(шапка, значення))
            г["клітинка_джерела"] = [float(м["latitude"]), float(м["longitude"])]
        except (OSError, KeyError, ValueError):
            г["клітинка_джерела"] = None
    with io.open(os.path.join(тека, МАНІФЕСТ + ".новий"), "w", encoding="utf-8") as ф:
        json.dump({"правило": "метеоточка в радіусі ~%.0f км від поля або центру групи полів; без полів — місце господарства"
                   % МТ.РАДІУС_КМ, "радіус_км": МТ.РАДІУС_КМ, "заведено": datetime.date.today().isoformat(),
                   "джерело": ТОЧКА_ДОСТУПУ, "точки": групи}, ф, ensure_ascii=False, indent=1)
    os.replace(os.path.join(тека, МАНІФЕСТ + ".новий"), os.path.join(тека, МАНІФЕСТ))
