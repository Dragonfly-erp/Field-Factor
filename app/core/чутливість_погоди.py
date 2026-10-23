# -*- coding: utf-8 -*-
"""Чутливість поля до погоди й важкість років (`weather_sensitivity`, `важкість_років`).

Перенесено з приватного кроку 13 бази без зміни логіки (рішення Власника 23.10.2026:
уся програма — на погоді Copernicus). Тепер рахується на кожному перерахунку після
погоди сезону, тож дефіцит вологи береться з того самого ряду погодних зон, що й решта.

Метод (як у кроці 13). Індекс урожайності вже нормований на рік, тому важкість року
рахується з абсолютних урожайностей: середня культури за рік ділиться на її ж
багаторічну середню, відношення зважуються кількістю полів. Третина найгірших років —
важкі, третина найкращих — легкі (рангом, без вигаданого порога). Просідання поля —
індекс у легкі роки проти важких; де є фактичне вікно вегетації (≥ 4 сезони) —
кореляція Спірмена дефіциту вологи з індексом.
"""
import collections
import io
import json
import os
import statistics

РОКИ = [2021, 2022, 2023, 2024, 2025, 2026]
ВХОДИ = ("index", "yields_all", "fields_all", "weather_season")
ФАЙЛИ = ("weather_sensitivity", "важкість_років")


def обчислити(index, yields_all, fields_all, weather_season):
    """→ (weather_sensitivity, важкість_років) — ті самі списки, що писав крок 13."""
    from scipy import stats

    врожай = collections.defaultdict(list)
    for y in yields_all:
        if y["врожайність_ц_га"] is not None and y["культура"] != "Чорний пар":
            врожай[(y["культура"], y["рік"])].append(y["врожайність_ц_га"])
    багаторічна = collections.defaultdict(list)
    for (культура, рік), знач in врожай.items():
        багаторічна[культура].extend(знач)
    норма_культури = {к: statistics.fmean(v) for к, v in багаторічна.items()}

    важкість = {}
    for рік in РОКИ:
        частки, ваги = [], []
        for культура in норма_культури:
            знач = врожай.get((культура, рік))
            if not знач or not норма_культури[культура]:
                continue
            частки.append(statistics.fmean(знач) / норма_культури[культура])
            ваги.append(len(знач))
        важкість[рік] = (round(sum(ч * в for ч, в in zip(частки, ваги)) / sum(ваги), 4)
                         if ваги else None)
    роки_з_числом = [р for р in РОКИ if важкість[р] is not None]
    за_важкістю = sorted(роки_з_числом, key=lambda р: важкість[р])
    скільки = max(1, len(за_важкістю) // 3)
    важкі = set(за_важкістю[:скільки])
    легкі = set(за_важкістю[-скільки:])

    індекс_поля_року = collections.defaultdict(list)
    for р in index:
        індекс_поля_року[(р["field_id"], р["рік"])].append(р["індекс"])

    дефіцит_поля = collections.defaultdict(dict)
    for s in weather_season:
        if s.get("дефіцит_вологи_мм") is not None and s.get("вікно_підозріле") == "ні":
            дефіцит_поля[s["field_id"]][s["рік"]] = s["дефіцит_вологи_мм"]

    чутливість = []
    for f in fields_all:
        fid = f["field_id"]
        важ = [i for р in важкі for i in індекс_поля_року.get((fid, р), [])]
        лег = [i for р in легкі for i in індекс_поля_року.get((fid, р), [])]
        рядок = {"field_id": fid,
                 "індекс_у_важкі_роки": round(statistics.fmean(важ), 4) if важ else None,
                 "індекс_у_легкі_роки": round(statistics.fmean(лег), 4) if лег else None,
                 "n_важких": len(важ), "n_легких": len(лег)}
        if важ and лег and statistics.fmean(лег):
            просідання = (statistics.fmean(лег) - statistics.fmean(важ)) / statistics.fmean(лег) * 100
            рядок["просідання_відсотків"] = round(просідання, 1)
            рядок["чутливість"] = ("стійке" if просідання < 5 else
                                   "середнє" if просідання <= 15 else "чутливе")
        else:
            рядок["просідання_відсотків"] = None
            рядок["чутливість"] = "недостатньо спостережень"
        пари = [(дефіцит_поля[fid][р], statistics.fmean(індекс_поля_року[(fid, р)]))
                for р in дефіцит_поля.get(fid, {})
                if (fid, р) in індекс_поля_року]
        if len(пари) >= 4:
            rho, p = stats.spearmanr([x for x, _ in пари], [y for _, y in пари])
            рядок["дефіцит_вологи_середній_мм"] = round(statistics.fmean([x for x, _ in пари]), 1)
            рядок["кореляція_дефіцит_індекс_rho"] = round(float(rho), 4) if rho == rho else None
            рядок["кореляція_p"] = round(float(p), 4) if p == p else None
            рядок["n_сезонів_із_вікном"] = len(пари)
        else:
            рядок.update({"дефіцит_вологи_середній_мм": None,
                          "кореляція_дефіцит_індекс_rho": None, "кореляція_p": None,
                          "n_сезонів_із_вікном": len(пари)})
        чутливість.append(рядок)
    роки = [{"рік": р, "важкість": важкість[р],
             "клас": "важкий" if р in важкі else "легкий" if р in легкі else "середній"}
            for р in РОКИ]
    return чутливість, роки


def з_бази(тека_бази):
    """Входи з теки бази → (weather_sensitivity, важкість_років)."""
    вх = {}
    for ім in ВХОДИ:
        with io.open(os.path.join(тека_бази, ім + ".json"), encoding="utf-8") as ф:
            вх[ім] = json.load(ф)
    return обчислити(вх["index"], вх["yields_all"], вх["fields_all"], вх["weather_season"])


def записати(тека, чутливість, роки):
    """Той самий формат файлів, що й крок 13 (indent=1, без ASCII-екранування)."""
    for ім, дані in zip(ФАЙЛИ, (чутливість, роки)):
        with io.open(os.path.join(тека, ім + ".json"), "w", encoding="utf-8") as ф:
            json.dump(дані, ф, ensure_ascii=False, indent=1)
