# -*- coding: utf-8 -*-
"""Рельєф полів і зон господарства (план робочого фактора, D «рельєф»).

`<господарство>/_рельєф/рельєф_полів.json` читають еталон, екран 03 і
фактор поля. Досі його збирали поза програмою; тут той самий файл
збирається з контурів картотеки двигуном `terrain.py` (Copernicus DEM
GLO-30): поле — на свій контур, зона — на свою геометрію з шару «зони
відбору». На пілоті результат збігається з нинішнім файлом до байта.

Модель висот під господарство (`dem.tif`) береться наявна, якщо покриває
всі контури; інакше вирізається з плиток кешу (`_кеш_рельєфу`), а бракуючі
плитки качаються — це видно в стані кроку. Поле без контуру рельєфу не має:
порожньо, не нуль.
"""

import json
import os

ФАЙЛ = "рельєф_полів.json"


def _контури(картотека, господарство):
    import geopandas as gpd
    вихід = {}
    for п in sorted(картотека.поля(господарство), key=lambda п: п["ключ"]):
        шар = картотека.шар(господарство, п["ключ"], "контур")
        if not шар:
            continue
        дані = gpd.read_file(шар["_шлях"])
        if дані.crs is None or дані.empty:
            continue
        зони = картотека.шар(господарство, п["ключ"], "зони_відбору")
        вихід[п["ключ"]] = (дані, gpd.read_file(зони["_шлях"]) if зони else None)
    return вихід


def _межі_4326(контури):
    import geopandas as gpd
    import pandas as pd
    усі = gpd.GeoDataFrame(pd.concat([д.to_crs(4326)[["geometry"]] for д, _ in контури.values()]), crs=4326)
    return tuple(усі.total_bounds.tolist())


def _покриває(шлях_dem, межі):
    import rasterio
    try:
        with rasterio.open(шлях_dem) as src:
            з, п, с, пн = src.bounds.left, src.bounds.bottom, src.bounds.right, src.bounds.top
    except Exception:  # noqa: BLE001 — битий dem перерізається з кешу
        return False
    return з <= межі[0] and п <= межі[1] and с >= межі[2] and пн >= межі[3]


def зібрати(картотека, господарство, кеш):
    """Повний `рельєф_полів.json` господарства → (дані, стан)."""
    from app.core import terrain as T

    контури = _контури(картотека, господарство)
    if not контури:
        return None, {"state": "NO_CONTOURS", "why": "жодного контуру поля — рельєф рахувати нема на чому"}
    тека = os.path.join(картотека.корінь, господарство, "_рельєф")
    dem = os.path.join(тека, "dem.tif")
    межі = _межі_4326(контури)
    вирізано = False
    if not _покриває(dem, межі):
        T.вирізати(межі, кеш, dem)
        вирізано = True
    шари = T.усі_шари(dem)
    профіль = шари["профіль"]
    поля, зони = {}, {}
    for ключ, (контур, шар_зон) in контури.items():
        поля[ключ] = T.на_геометрію(шари, контур.to_crs(профіль["crs"]).geometry.union_all(), профіль)
        зони[ключ] = {}
        if шар_зон is not None and not шар_зон.empty:
            шар_зон = шар_зон.to_crs(профіль["crs"])
            for _, р in шар_зон.iterrows():
                зони[ключ][str(р.get("ZONE_ID") or р.get("номер"))] = T.на_геометрію(шари, р.geometry, профіль)
    дані = {"джерело": "Copernicus DEM GLO-30", "статус": T.СТАТУС, "крок_м": list(шари["крок_м"]),
            "радіус_околу_м": T.РАДІУС_ОКОЛУ_М, "поля": поля, "зони": зони}
    return дані, {"state": "BUILT", "fields": len(поля), "dem_cut_from_cache": вирізано}


def байти(дані):
    return json.dumps(дані, ensure_ascii=False, indent=1).replace("\n", "\r\n").encode("utf-8")
