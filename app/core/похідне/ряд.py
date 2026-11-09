# -*- coding: utf-8 -*-
"""Добовий ряд погодної зони (ERA5-Land, з 1991 р.) для блюда — лише читання (шар «дані господарства»).

Формат — CSV зони `_прийом_погоди/<ід>.csv` (три рядки шапки клітинки, далі `time,…`), той самий, що пише
`погодні_зони.py`. Модуль нічого не пише. Пропуск значення — NaN: суми й середні його пропускають (як pandas у
дослідженні 08.11), порівняння з NaN хибні.
"""

import datetime as дт
import hashlib
import io
import json
import math
import os

КОЛОНКИ = {
    "temperature_2m_max (°C)": "tmax",
    "temperature_2m_min (°C)": "tmin",
    "temperature_2m_mean (°C)": "tmean",
    "precipitation_sum (mm)": "p",
    "et0_fao_evapotranspiration (mm)": "et0",
    "soil_temperature_0_to_7cm_mean (°C)": "tsoil",
}
NAN = float("nan")


def д(рядок):
    return дт.date.fromisoformat(str(рядок)[:10])


class Ряд:
    """Ряд однієї зони: дати підряд і колонки; `і(дата)` — індекс доби або None."""

    def __init__(self, ід, дати, колонки, відбиток=None):
        self.ід = ід
        self.дати = list(дати)
        self.колонки = {к: list(в) for к, в in колонки.items()}
        self._і = {дд: н for н, дд in enumerate(self.дати)}
        self.відбиток = відбиток or hashlib.sha256(json.dumps(
            [ід, [x.isoformat() for x in self.дати], {к: [None if math.isnan(v) else v for v in в]
                                                      for к, в in sorted(self.колонки.items())}],
            ensure_ascii=False).encode("utf-8")).hexdigest()

    @property
    def перша(self):
        return self.дати[0]

    @property
    def остання(self):
        return self.дати[-1]

    def і(self, дата):
        return self._і.get(дата)

    def межі(self, з, по):
        """Індекси [i0, i1) доби з `з` по `по` включно, обрізані рядом (як `df.loc[з:по]`)."""
        з = max(з, self.перша)
        по = min(по, self.остання)
        if по < з:
            return 0, 0
        return self._і[з], self._і[по] + 1

    def зріз(self, колонка, з, по):
        і0, і1 = self.межі(з, по)
        return self.дати[і0:і1], self.колонки[колонка][і0:і1]


def прочитати_csv(шлях, ід=None):
    with io.open(шлях, "rb") as ф:
        сире = ф.read()
    текст = сире.decode("utf-8-sig").replace("\r\n", "\n").split("\n")
    шапка = текст[3].split(",")
    місця = {КОЛОНКИ[к]: н for н, к in enumerate(шапка) if к in КОЛОНКИ}
    дати, колонки = [], {к: [] for к in КОЛОНКИ.values()}
    for рядок in текст[4:]:
        if not рядок.strip():
            continue
        ч = рядок.split(",")
        дати.append(д(ч[0]))
        for к, н in місця.items():
            v = ч[н] if н < len(ч) else ""
            колонки[к].append(float(v) if v not in ("", "nan", "NaN") else NAN)
    for к in колонки:
        if not колонки[к]:
            колонки[к] = [NAN] * len(дати)
    return Ряд(ід or os.path.splitext(os.path.basename(шлях))[0], дати, колонки,
               відбиток=hashlib.sha256(сире.replace(b"\r\n", b"\n")).hexdigest())


def сума(значення):
    return sum(v for v in значення if not math.isnan(v))


def середнє(значення):
    в = [v for v in значення if not math.isnan(v)]
    return sum(в) / len(в) if в else NAN


def медіана(значення):
    в = sorted(v for v in значення if v is not None and not (isinstance(v, float) and math.isnan(v)))
    if not в:
        return None
    н = len(в)
    return в[н // 2] if н % 2 else (в[н // 2 - 1] + в[н // 2]) / 2


def квантиль(значення, q):
    """Лінійна інтерполяція (як pandas `quantile`, метод `linear`)."""
    в = sorted(v for v in значення if v is not None and not (isinstance(v, float) and math.isnan(v)))
    if not в:
        return None
    поз = (len(в) - 1) * q
    н = int(math.floor(поз))
    if н + 1 >= len(в):
        return в[-1]
    return в[н] + (в[н + 1] - в[н]) * (поз - н)


def перша_серія(дати, значення, умова, діб):
    """Перший індекс i, з якого `діб` поспіль виконують умову."""
    підряд = 0
    for н, v in enumerate(значення):
        підряд = підряд + 1 if (not math.isnan(v) and умова(v)) else 0
        if підряд == діб:
            return н - діб + 1
    return None


def дата_мм_дд(рік, мм_дд):
    м, дд = (int(x) for x in мм_дд.split("-"))
    return дт.date(рік, м, дд)
