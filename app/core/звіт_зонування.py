# -*- coding: utf-8 -*-
"""Звіт «Зонування поля» — одна сторінка A4 (PDF) і PNG-перегляд з фактичного прогону зонування поля.

Візуальний контракт — погоджений Власником макет «карта на першому місці» (27.10.2026):
шапка → знімок поля й чотири числа → велика карта зон → таблиця зон → п'ять інформаційних
шарів → вага шарів і погода сезонів → перевірки якості → підвал.

Усе на сторінці — з прогону поля (`в_картку` у зонування_ґрунту): паспорт `зонування.json`,
`зони.shp`, точкові шари й `знімок.png` у теці прогону. Чого немає — «немає даних», не нуль.
Методика зонування тут не рахується й не змінюється: звіт лише читає її результат.
"""

import base64
import datetime as dt
import html as _html
import io
import json
import os
import subprocess
import tempfile

import numpy as np

from app.core import зонування_ґрунту as З

ШРИФТ = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web", "шрифти", "Inter.ttf")
БРАУЗЕРИ = (r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe")
НЕМАЄ = "немає даних"

# шари внизу сторінки: ключ у паспорті, файл прогону, колонка, назва, опис, джерело, колір смужки, палітра
ШАРИ = (
    ("ґрунт", "ґрунт.shp", "BRIGHT", "Голий ґрунт", "Яскравість сухого відкритого ґрунту", "Sentinel-2", "#8d6e4f",
     ("#3b2a1a", "#7a5a3a", "#b9925f", "#e2c99a", "#fbf0d9")),
    ("вегетація", "вегетація.shp", "NDVI_RANK", "Вегетація", "Індекси стану посівів NDVI та NDRE", "Sentinel-2",
     "#3f9b47", ("#a50026", "#f46d43", "#fee08b", "#a6d96a", "#1a9850")),
    ("тепло", "тепло.shp", "COOL", "Температура", "Температура поверхні в період вегетації", "Landsat 8/9",
     "#e8762f", ("#a50026", "#f46d43", "#fee08b", "#a6d96a", "#1a9850")),
    ("радар", "волога.shp", "WET", "Радарне відбиття", "Сила радарного сигналу; це не вимір вологості", "Sentinel-1",
     "#2c62a6", ("#edf8e9", "#c7e9c0", "#7fcdbb", "#2c7fb8", "#253494")),
    ("рельєф", "рельєф.shp", "ELEV_M", "Рельєф", "Висоти та положення в межах поля", "Copernicus DEM", "#7a7a7a",
     ("#2c7bb6", "#abd9e9", "#ffffbf", "#fdae61", "#8c510a")),
)
КОЛІР_РОКУ = {"сухий": "#f6d59c", "середній": "#dfe3de", "вологий": "#a9d4df"}


# ---------------------------------------------------------------------- допоміжне
def _т(х):
    return _html.escape("" if х is None else str(х))


def _ч(х, знаків=2):
    if х is None or (isinstance(х, float) and not np.isfinite(х)):
        return None
    return ("{:." + str(знаків) + "f}").format(х).replace(".", ",")


def _сцени(н, сухі=False):
    if н % 10 == 1 and н % 100 != 11:
        return "{} {}сцена".format(н, "суха " if сухі else "")
    if 2 <= н % 10 <= 4 and not 12 <= н % 100 <= 14:
        return "{} {}сцени".format(н, "сухі " if сухі else "")
    return "{} {}сцен".format(н, "сухих " if сухі else "")


def _роки(н):
    if н % 10 == 1 and н % 100 != 11:
        return "{} рік".format(н)
    if 2 <= н % 10 <= 4 and not 12 <= н % 100 <= 14:
        return "{} роки".format(н)
    return "{} років".format(н)


def _дата(д):
    return dt.date.fromisoformat(д).strftime("%d.%m.%Y") if д else ""


def _png_uri(шлях_або_байти):
    if isinstance(шлях_або_байти, (bytes, bytearray)):
        дані = шлях_або_байти
    else:
        with open(шлях_або_байти, "rb") as ф:
            дані = ф.read()
    return "data:image/png;base64," + base64.b64encode(дані).decode("ascii")


def _до_utm(геом):
    from pyproj import Transformer
    from shapely.ops import transform

    return transform(Transformer.from_crs(4326, З.CRS_МЕТРИЧНА, always_xy=True).transform, геом)


def _відносне(в, плюс, мінус, поріг=0.04):
    """Відхилення рангу зони від поля → слово; невідоме — «немає даних»."""
    if в is None or (isinstance(в, float) and not np.isfinite(в)):
        return НЕМАЄ
    return плюс if в >= поріг else мінус if в <= -поріг else "як у полі"


def _рельєф(в):
    if в is None or (isinstance(в, float) and not np.isfinite(в)):
        return НЕМАЄ
    return "знижений" if в <= -0.5 else "підвищений" if в >= 0.5 else "рівний"


# ---------------------------------------------------------------------- малі карти шарів
def _карта_шару(шлях_shp, колонка, палітра, ширина_px=640):
    """Точковий шар прогону (сітка 10 м) → PNG: кожна точка — піксель, колір за 2–98 перцентилем."""
    import geopandas as gpd
    from PIL import Image

    if not os.path.isfile(шлях_shp):
        return None
    g = gpd.read_file(шлях_shp).to_crs(З.CRS_МЕТРИЧНА)
    if колонка not in g.columns or not len(g):
        return None
    x, y = g.geometry.x.to_numpy(), g.geometry.y.to_numpy()
    v = g[колонка].to_numpy(dtype="float64")
    крок = З.КРОК
    стовп = np.round((x - x.min()) / крок).astype(int)
    ряд = np.round((y.max() - y) / крок).astype(int)
    h, w = ряд.max() + 1, стовп.max() + 1
    ok = np.isfinite(v)
    if not ok.any():
        return None
    низ, верх = np.nanpercentile(v[ok], 2), np.nanpercentile(v[ok], 98)
    норм = np.clip((v - низ) / max(верх - низ, 1e-9), 0, 1)
    вузли = np.array([[int(к[і:і + 2], 16) for і in (1, 3, 5)] for к in палітра], dtype="float64")
    п = норм * (len(вузли) - 1)
    і = np.clip(np.floor(п).astype(int), 0, len(вузли) - 2)
    ч = (п - і)[:, None]
    колір = вузли[і] * (1 - ч) + вузли[і + 1] * ч
    rgba = np.zeros((h, w, 4), "uint8")
    rgba[ряд[ok], стовп[ok], :3] = колір[ok].astype("uint8")
    rgba[ряд[ok], стовп[ok], 3] = 255
    масштаб = max(1, int(ширина_px / w))
    картинка = Image.fromarray(rgba, "RGBA").resize((w * масштаб, h * масштаб), Image.NEAREST)
    буфер = io.BytesIO()
    картинка.save(буфер, "PNG")
    return _png_uri(буфер.getvalue())


# ---------------------------------------------------------------------- головна карта зон (SVG, мм)
def _svg_зон(зони_wgs, поле, k, ширина_мм, висота_мм):
    """Зони, номер у кожній частині, контур поля, масштабна лінійка, північ — вектором у мм."""
    from shapely.ops import unary_union

    записи = [(поле, int(р.ZONE_ID), int(р.ZONES), р.geometry, {}) for р in зони_wgs.itertuples()]
    частини = З.частини_зон_kml(записи)
    кольори = З.КОЛЬОРИ.get(k, З.КОЛЬОРИ[4])
    геом = [(зона, [_до_utm(ч) for ч in ч_], [_до_utm(ц) for ц in ц_]) for _, зона, _, _, ч_, ц_ in частини]
    усе = unary_union([ч for _, ч_, _ in геом for ч in ч_])
    x0, y0, x1, y1 = усе.bounds
    низ_мм = 9.0                                         # місце під лінійку й північ
    м = min(ширина_мм / (x1 - x0), (висота_мм - низ_мм) / (y1 - y0))
    зсув_x = (ширина_мм - (x1 - x0) * м) / 2
    зсув_y = (висота_мм - низ_мм - (y1 - y0) * м) / 2

    def шлях(g):
        кільця = [g.exterior] + list(g.interiors)
        return " ".join("M" + " L".join("{:.2f},{:.2f}".format(зсув_x + (x - x0) * м, зсув_y + (y1 - y) * м)
                                        for x, y in кільце.coords) + "Z" for кільце in кільця)

    шматки = []
    for зона, ч_, _ in геом:
        for ч in ч_:
            шматки.append('<path d="{}" fill="{}" fill-rule="evenodd" stroke="#ffffff" stroke-width="0.25"/>'.format(
                шлях(ч), кольори[зона - 1]))
    for поліг in getattr(усе, "geoms", [усе]):
        шматки.append('<path d="{}" fill="none" stroke="#1d2a22" stroke-width="0.45" fill-rule="evenodd"/>'.format(шлях(поліг)))
    for _, _, ц_ in геом:
        for ц in ц_:
            for п in getattr(ц, "geoms", [ц]):
                шматки.append('<path d="{}" fill="#ffffff" stroke="#1d2a22" stroke-width="0.22" fill-rule="evenodd"/>'.format(шлях(п)))
    # масштабна лінійка: найбільша «кругла» довжина, що займає не більше чверті ширини
    довжина = next(l for l in (2000, 1000, 500, 250, 200, 100, 50, 20) if l * м <= ширина_мм * 0.25)
    л = довжина * м
    ly = висота_мм - 5.2
    шматки.append('<rect x="0" y="{:.2f}" width="{:.2f}" height="1.1" fill="#1d2a22"/>'.format(ly, л / 2))
    шматки.append('<rect x="{:.2f}" y="{:.2f}" width="{:.2f}" height="1.1" fill="#ffffff" stroke="#1d2a22" stroke-width="0.2"/>'.format(
        л / 2, ly, л / 2))
    шматки.append('<text x="0" y="{:.2f}" class="мітка">0</text>'.format(ly + 4.2))
    шматки.append('<text x="{:.2f}" y="{:.2f}" class="мітка" text-anchor="middle">{} м</text>'.format(л, ly + 4.2, довжина))
    nx = ширина_мм - 3
    шматки.append('<path d="M{0:.2f},{1:.2f} L{2:.2f},{3:.2f} L{0:.2f},{4:.2f} L{5:.2f},{3:.2f} Z" fill="#1d2a22"/>'.format(
        nx, ly - 4.6, nx - 1.6, ly + 0.6, ly - 0.6, nx + 1.6))
    шматки.append('<text x="{:.2f}" y="{:.2f}" class="мітка жирна" text-anchor="middle">Пн</text>'.format(nx, ly + 4.2))
    return '<svg viewBox="0 0 {w:.2f} {h:.2f}" width="{w:.2f}mm" height="{h:.2f}mm">{тіло}</svg>'.format(
        w=ширина_мм, h=висота_мм, тіло="".join(шматки))


# ---------------------------------------------------------------------- дані
def дані(картотека, господарство, поле, тека_прогону):
    """Прогін поля → усе, що показує сторінка. Нічого не вигадує: чого немає — None."""
    import geopandas as gpd

    with open(os.path.join(тека_прогону, "зонування.json"), encoding="utf-8") as ф:
        п = json.load(ф)
    з = п.get("звіт") or {}
    k = int(п.get("зон") or 1)
    зони = gpd.read_file(os.path.join(тека_прогону, "зони.shp")).sort_values("ZONE_ID")
    ваги, пояснення = п.get("ваги") or {}, п.get("пояснення_ваг") or {}
    перевірки = п.get("перевірки") or {}
    площі = {int(к): в for к, в in (з.get("площі_зон_га") or {}).items()}
    рядки = []
    for р in зони.itertuples():
        н = int(р.ZONE_ID)
        площа = площі.get(н, float(р.AREA_HA))
        рядки.append({"зона": н, "площа_га": площа,
                      "частка": площа / з["площа_поля_га"] * 100 if з.get("площа_поля_га") else None,
                      "вегетація": getattr(р, "VEG_REL", None), "ґрунт": getattr(р, "SOIL_REL", None),
                      "температура": _відносне(getattr(р, "COOL_DEV", None), "нижча", "вища"),
                      "радар": _відносне(getattr(р, "WET_DEV", None), "вище", "нижче"),
                      "рельєф": _рельєф(getattr(р, "ELEV_REL", None)),
                      "κ": getattr(р, "KAPPA", None),
                      "надійність": (з.get("надійність_зон") or {}).get(str(н))})
    шари = []
    for ключ, файл, колонка, назва, опис, джерело, смужка, палітра in ШАРИ:
        шлях = os.path.join(тека_прогону, файл)
        if not os.path.isfile(шлях):
            # шару в прогоні немає: картка лишається на своєму місці з «немає даних», а не зникає й не показує нулі
            шари.append({"ключ": ключ, "назва": назва, "опис": опис, "джерело": джерело, "смужка": смужка, "карта": None,
                         "рядок_2": НЕМАЄ, "рядок_3": ("Повторюваність", None), "вага": None, "η2": None})
            continue
        сцен = (з.get("сцен") or {}).get(ключ)
        if ключ == "рельєф":
            рядок_2 = "Перепад висот {} м".format(_ч(п.get("перепад_м"), 1)) if п.get("перепад_м") is not None else НЕМАЄ
            рядок_3 = ("Збіг з вегетацією", пояснення.get("рельєф_збіг_з_вегетацією"))
        else:
            if сцен is None:
                рядок_2 = НЕМАЄ
            elif ключ == "ґрунт":
                рядок_2 = _сцени(сцен, сухі=True)
            elif ключ == "вегетація":
                рядок_2 = "{} · {}".format(_сцени(сцен), _роки(з.get("років_вегетації") or 0))
            else:
                рядок_2 = _сцени(сцен)
            рядок_3 = ("Повторюваність", пояснення.get(ключ + "_надійність"))
        шари.append({"ключ": ключ, "назва": назва, "опис": опис, "джерело": джерело, "смужка": смужка,
                     "карта": _карта_шару(шлях, колонка, палітра), "рядок_2": рядок_2, "рядок_3": рядок_3,
                     "вага": ваги.get(ключ), "η2": (з.get("η2") or {}).get(ключ)})
    паспорт_г = картотека.паспорт_господарства(господарство) or {}
    паспорт_п = картотека.паспорт_поля(господарство, поле) or {}
    період = з.get("період")
    роки_погоди = sorted((п.get("типи_років") or {}).items())
    return {
        "господарство": паспорт_г.get("назва") or господарство,
        "поле": паспорт_п.get("назва") or поле,
        "дата": _дата(п.get("дата")),
        "площа_поля_га": з.get("площа_поля_га"),
        "зон": k,
        "κ_поля": перевірки.get("каппа_половин"),
        "період": "{}–{}".format(*період) if період else None,
        "знімок": _png_uri(os.path.join(тека_прогону, "знімок.png")) if os.path.isfile(os.path.join(тека_прогону, "знімок.png")) else None,
        "карта": (_svg_зон, (зони.to_crs(4326), поле, k)),
        "кольори": З.КОЛЬОРИ.get(k, З.КОЛЬОРИ[4]),
        "зони": рядки,
        "шари": шари,
        "ваги": [(ш["ключ"], ш["смужка"], ваги.get(ш["ключ"])) for ш in шари],
        "погода": роки_погоди,
        "погода_врахована": bool((п.get("параметри") or {}).get("погода")) and bool(роки_погоди),
        "пари": перевірки.get("пари") or [],
        "смуги": з.get("смуги_вилучено"),
        "kml_url": None,
        "метадані": {"шаблон": п.get("шаблон"), "назва_прогону": п.get("назва"), "дата": п.get("дата"),
                     "тека": тека_прогону},
    }


# ---------------------------------------------------------------------- сторінка
CSS = """
@font-face{font-family:Inter;src:url(__ШРИФТ__) format('truetype');font-weight:100 900}
@page{size:A4;margin:0}
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:210mm;height:297mm}
body{font-family:Inter,'Segoe UI',Arial,sans-serif;color:#1d2a22;background:#f6f8f5;-webkit-print-color-adjust:exact;print-color-adjust:exact}
.с{position:relative;width:210mm;height:297mm;padding:2.2mm 8.9mm 0;overflow:hidden}
.г{text-align:center;font-size:10pt;color:#4d5a52;font-weight:500;letter-spacing:.1px}
.заг{text-align:center;font-size:24pt;font-weight:700;color:#1e4a36;letter-spacing:-.4px;line-height:1.12;margin-top:.6mm}
.під{display:flex;justify-content:space-between;align-items:baseline;margin-top:1.4mm;font-size:9.2pt;color:#1d2a22;font-weight:500;
 padding-bottom:1.3mm;border-bottom:.75mm solid #1e4a36}
.під .д{color:#4d5a52;font-weight:400;font-size:9.4pt}
.верх{display:flex;gap:2.2mm;margin-top:1.8mm;height:39.6mm}
.знімок{width:48.3mm;flex:none;background:#fff;border:.25mm solid #dbe2dc;border-radius:2.4mm;display:flex;align-items:center;justify-content:center;padding:2mm}
.знімок img{width:100%;max-height:100%;object-fit:contain}
.факти{flex:1;display:flex;flex-direction:column}
.факти h2{font-size:11.2pt;font-weight:700;color:#1e4a36}
.факти p{font-size:8pt;color:#4d5a52;margin-top:.4mm}
.сітка4{display:grid;grid-template-columns:1fr 1fr;gap:1.2mm;margin-top:2.6mm;flex:1;min-height:0}
.ф{background:#fff;border:.25mm solid #dbe2dc;border-radius:1.8mm;padding:.7mm 1.6mm .8mm;overflow:hidden}
.ф b{display:block;font-size:16pt;font-weight:700;color:#1e4a36;line-height:1.1}
.ф span{display:block;font-size:6.9pt;color:#4d5a52;margin-top:1mm}
.розділ{display:flex;justify-content:space-between;align-items:flex-end;margin-top:.9mm}
.розділ h3{font-size:11.8pt;font-weight:700;color:#1e4a36}
.розділ .пр{font-size:7.6pt;color:#5d6a62}
.легенда{display:flex;gap:4mm;font-size:8pt;font-weight:500;align-items:center}
.легенда i{display:inline-block;width:3.2mm;height:3.2mm;border-radius:.7mm;margin-right:1.3mm;vertical-align:-.5mm}
.карта{margin-top:1mm;background:#fff;border:.25mm solid #dbe2dc;border-radius:2.4mm;height:70.6mm;padding:3mm 4.5mm 1.6mm;position:relative}
svg .мітка{font-size:2.6px;fill:#1d2a22;font-family:Inter,'Segoe UI',Arial,sans-serif}
svg .жирна{font-weight:700}
table.з{width:100%;border-collapse:separate;border-spacing:0;margin-top:.8mm;border:.25mm solid #dbe2dc;border-radius:1.8mm;overflow:hidden;background:#fff}
table.з th{background:#e9efe9;font-size:7.4pt;font-weight:600;color:#1d2a22;padding:.5mm .6mm .35mm;line-height:1.15;border-right:.2mm solid #f3f6f3}
table.з th small{display:block;font-size:6.4pt;font-weight:400;color:#5d6a62;margin-top:.2mm}
table.з td{font-size:8pt;text-align:center;padding:1.15mm .6mm;border-top:.2mm solid #e3e9e3;border-right:.2mm solid #eef2ee;height:6.6mm}
table.з tr:nth-child(even) td{background:#fbfcfb}
table.з td.н{color:#fff;font-weight:700;font-size:8.6pt;width:8.6mm}
table.з td.ж{font-weight:700}
.шари{display:grid;grid-template-columns:repeat(5,1fr);gap:1.1mm;margin-top:.8mm}
.ш{background:#fff;border:.25mm solid #dbe2dc;border-radius:1.8mm;border-top-width:.9mm;padding:1.4mm 1.1mm 1.1mm;height:49.4mm;display:flex;flex-direction:column}
.ш h4{font-size:9pt;font-weight:700;color:#1e4a36;padding-left:.2mm}
.ш .мк{height:11.4mm;display:flex;align-items:center;justify-content:center;margin:.6mm 0}
.ш .мк img{max-width:94%;max-height:11.4mm}
.ш .оп{font-size:6.8pt;color:#4d5a52;line-height:1.3;min-height:6.6mm;padding-bottom:1.1mm;border-bottom:.2mm solid #e3e9e3}
.ш .дж{font-size:7.7pt;font-weight:600;margin-top:1mm}
.ш .р2{font-size:7.7pt;margin-top:.5mm}
.ш .р3{font-size:7pt;color:#5d6a62;margin-top:1mm}
.ш .вага{margin-top:auto;flex:none;background:#eef3ee;border-radius:1.4mm;text-align:center;padding:.9mm 0 .8mm}
.ш .вага b{display:block;font-size:8.5pt;color:#1e4a36}
.ш .вага span{display:block;font-size:7.9pt;color:#1e4a36;font-weight:600;margin-top:.2mm}
.прим{font-size:6.9pt;color:#5d6a62;margin-top:.6mm}
.низ{display:grid;grid-template-columns:1fr 1fr;gap:1.6mm;margin-top:.6mm}
.к{background:#fff;border:.25mm solid #dbe2dc;border-radius:1.8mm;padding:1.2mm 1.4mm 1.3mm;height:18mm}
.к h5{font-size:9pt;font-weight:700;color:#1e4a36}
.смуга{display:flex;height:4.2mm;margin-top:1.8mm;border-radius:.4mm;overflow:hidden}
.смуга div{display:flex;align-items:center;justify-content:center;color:#fff;font-size:7.6pt;font-weight:700}
.пояс{font-size:6.9pt;color:#4d5a52;margin-top:1.7mm}
.роки{display:flex;gap:.8mm;margin-top:1.8mm}
.роки div{flex:1;height:4.2mm;border-radius:.6mm;display:flex;align-items:center;justify-content:center;font-size:7.4pt;font-weight:600;color:#5a4a28}
.типи{display:flex;justify-content:space-between;font-size:6.9pt;color:#4d5a52;margin-top:1.4mm;align-items:center}
.типи i{display:inline-block;width:2.4mm;height:2.4mm;border-radius:.4mm;margin-right:1mm;vertical-align:-.3mm}
.типи small{font-size:6.6pt}
.як{background:#eef3ee;border-radius:2.4mm;margin-top:1.6mm;padding:1.5mm 1.6mm 1.6mm;height:22.6mm}
.як h5{font-size:8.6pt;font-weight:700;color:#1e4a36;padding-bottom:1.2mm;border-bottom:.2mm solid #cfd9cf}
.як .р{display:grid;grid-template-columns:repeat(4,1fr);margin-top:1.6mm}
.як .р div{padding:0 2mm 0 .3mm;border-left:.2mm solid #cfd9cf}
.як .р div:first-child{border-left:0}
.як b{display:block;font-size:10.4pt;color:#1e4a36;font-weight:700}
.як span{display:block;font-size:6.9pt;color:#4d5a52;margin-top:1.7mm;line-height:1.3}
.підвал{position:absolute;left:8.9mm;right:8.9mm;bottom:2.3mm;display:flex;justify-content:space-between;font-size:6.9pt;color:#4d5a52;
 border-top:.2mm solid #d3dbd4;padding-top:1.6mm}
.qr{position:absolute;right:4mm;top:3mm;width:22mm;text-align:center;font-size:6pt;color:#5d6a62}
"""


def html(д):
    """Дані звіту → сторінка HTML (A4). Розміри — у мм, за погодженим макетом."""
    def ч(х, знаків=2, суфікс=""):
        т = _ч(х, знаків)
        return НЕМАЄ if т is None else т + суфікс

    with open(ШРИФТ, "rb") as ф:
        шрифт = "data:font/ttf;base64," + base64.b64encode(ф.read()).decode("ascii")
    k, кольори = д["зон"], д["кольори"]
    функція, аргументи = д["карта"]
    карта = функція(*аргументи, ширина_мм=192.2 - 9.0 - 0.5, висота_мм=70.6 - 4.6 - 0.5)
    легенда = "".join('<span><i style="background:{}"></i>Зона {}</span>'.format(кольори[і], і + 1) for і in range(k))
    рядки = "".join(
        '<tr><td class="н" style="background:{}">{}</td><td>{}</td><td>{}</td><td class="ж">{}</td><td class="ж">{}</td>'
        '<td>{}</td><td>{}</td><td>{}</td><td class="ж">{}</td><td>{}</td></tr>'.format(
            кольори[р["зона"] - 1], р["зона"], ч(р["площа_га"], 1), ч(р["частка"], 0, " %"),
            ч(р["вегетація"], 0), ч(р["ґрунт"], 0), _т(р["температура"]), _т(р["радар"]), _т(р["рельєф"]),
            ч(р["κ"], 2), _т(р["надійність"] or "не визначено")) for р in д["зони"])
    картки = "".join(
        '<div class="ш" style="border-top-color:{смужка}"><h4>{назва}</h4><div class="мк">{карта}</div>'
        '<div class="оп">{опис}</div><div class="дж">{джерело}</div><div class="р2">{р2}</div><div class="р3">{р3}</div>'
        '<div class="вага"><b>Вага {вага}</b><span>η² {η}</span></div></div>'.format(
            смужка=ш["смужка"], назва=_т(ш["назва"]), карта='<img src="{}">'.format(ш["карта"]) if ш["карта"] else _т(НЕМАЄ),
            опис=_т(ш["опис"]).replace("; ", ";<br>", 1), джерело=_т(ш["джерело"]), р2=_т(ш["рядок_2"]),
            р3="{} {}".format(_т(ш["рядок_3"][0]), ч(ш["рядок_3"][1])),
            вага=ч(None if ш["вага"] is None else ш["вага"] * 100, 0, " %"), η=ч(ш["η2"])) for ш in д["шари"])
    назви_ваг = {"ґрунт": "Ґрунт", "вегетація": "Вегетація", "тепло": "Температура", "радар": "Радар", "рельєф": "Рельєф"}
    смуга = "".join('<div style="width:{:.3f}%%;background:{}">{}</div>'.replace("%%", "%").format(
        в * 100, колір, "{:.0f}%".format(в * 100) if в >= 0.045 else "") for _, колір, в in д["ваги"] if в)
    роки = "".join('<div style="background:{}">{}</div>'.format(КОЛІР_РОКУ.get(т, "#eeeeee"), р[2:]) for р, т in д["погода"])
    лічба = {т: sum(1 for _, х in д["погода"] if х == т) for т in ("сухий", "середній", "вологий")}
    пари = д["пари"]
    порядок = " / ".join("{:.0f}".format(п_["повторюваність"] * 100) for п_ in пари) + " %" if пари else НЕМАЄ
    контраст = " / ".join(_ч(п_["розділення"], 1) for п_ in пари) + "×" if пари else НЕМАЄ
    qr = ""
    if д.get("kml_url"):
        qr = _qr_блок(д["kml_url"])
    return """<!doctype html><html lang="uk"><head><meta charset="utf-8"><title>Зонування поля {поле}</title>
<style>{css}</style></head><body><div class="с">
<div class="г">{господарство}</div>
<div class="заг">Зонування поля {поле}</div>
<div class="під"><span>Зони для відбору ґрунтових зразків</span><span class="д">{дата}</span></div>
<div class="верх"><div class="знімок">{знімок}</div>
 <div class="факти"><h2>Зони зі стійкими відмінностями в межах поля</h2><p>Визначено за супутниковими спостереженнями та рельєфом.</p>
  <div class="сітка4"><div class="ф"><b>{площа}</b><span>Площа поля</span></div><div class="ф"><b>{зон}</b><span>Зони відбору</span></div>
  <div class="ф"><b>{κ}</b><span>Збіг зон між непарними й парними роками (κ)</span></div><div class="ф"><b>{період}</b><span>Період аналізу</span></div></div></div></div>
<div class="розділ"><h3>Карта зонування</h3><div class="легенда">{легенда}</div></div>
<div class="карта">{карта}{qr}</div>
<div class="розділ"><h3>Порівняння зон</h3><div class="пр">Вегетація й ґрунт: поле = 100; температура й радар — відносно поля</div></div>
<table class="з"><thead><tr><th>Зона</th><th>Площа,<small>га</small></th><th>Частка,<small>%</small></th><th>Вегетація<small>поле = 100</small></th>
<th>Яскравість<small>поле = 100</small></th><th>Температура<small>поверхні</small></th><th>Радарне<small>відбиття</small></th><th>Рельєф</th>
<th>Стійкість<small>зони (κ)</small></th><th>Надійність</th></tr></thead><tbody>{рядки}</tbody></table>
<div class="розділ"><h3>Інформаційні шари</h3><div class="пр">Повторюваність — сталість між роками &nbsp;·&nbsp; η² — відмінність зон</div></div>
<div class="шари">{картки}</div>
<div class="прим">Кількість сцен — прийняті після відбору. Для рельєфу використано модель висот, а не серію супутникових знімків.</div>
<div class="низ"><div class="к"><h5>Вага шарів у зонуванні</h5><div class="смуга">{смуга}</div>
  <div class="пояс">{назви}</div></div>
 <div class="к"><h5>Погода сезонів · квітень–серпень</h5><div class="роки">{роки}</div>
  <div class="типи"><span><i style="background:{кс}"></i>Сухі: {сухі}</span><span><i style="background:{ксер}"></i>Середні: {середні}</span>
  <span><i style="background:{кв}"></i>Вологі: {вологі}</span><small>{рівна}</small></div></div></div>
<div class="як"><h5>Перевірки якості зонування</h5><div class="р">
 <div><b>{порядок}</b><span>Збереження порядку<br>сусідніх зон між роками</span></div>
 <div><b>{контраст}</b><span>Контраст сусідніх зон<br>до міжрічної мінливості</span></div>
 <div><b>κ {κ}</b><span>Збіг зон за непарними<br>й парними роками</span></div>
 <div><b>{смуги}</b><span>{смуги_опис}</span></div></div></div>
<div class="підвал"><span>FieldFactor &nbsp;·&nbsp; Зонування для відбору зразків ґрунту</span><span>{дата}</span></div>
</div></body></html>""".format(
        css=CSS.replace("__ШРИФТ__", шрифт), поле=_т(д["поле"]), господарство=_т(д["господарство"]), дата=_т(д["дата"]),
        знімок='<img src="{}">'.format(д["знімок"]) if д["знімок"] else '<span class="прим">{}</span>'.format(НЕМАЄ),
        площа=ч(д["площа_поля_га"], 1, " га"), зон=д["зон"], κ=ч(д["κ_поля"]), період=_т(д["період"] or НЕМАЄ),
        легенда=легенда, карта=карта, qr=qr, рядки=рядки, картки=картки, смуга=смуга,
        назви=" &nbsp;·&nbsp; ".join(назви_ваг[к] for к, _, в in д["ваги"] if в),
        роки=роки or '<span class="прим">{}</span>'.format(НЕМАЄ),
        кс=КОЛІР_РОКУ["сухий"], ксер=КОЛІР_РОКУ["середній"], кв=КОЛІР_РОКУ["вологий"],
        сухі=лічба["сухий"], середні=лічба["середній"], вологі=лічба["вологий"],
        рівна="Наявні типи років — рівна вага" if д["погода_врахована"] else "Погоду в зонуванні не враховано",
        порядок=порядок, контраст=контраст,
        смуги="Смуги вилучено" if д["смуги"] else "Не застосовано",
        смуги_опис="Вплив проходів техніки<br>прибрано зі знімків" if д["смуги"] else "Смуги техніки<br>не вирізалися")


def _qr_блок(url):
    """QR лише з дійсного посилання на KML; без бібліотеки QR — блок не показується."""
    try:
        import qrcode
    except ImportError:
        return ""
    код = qrcode.QRCode(border=1, box_size=8)
    код.add_data(url)
    код.make(fit=True)
    буфер = io.BytesIO()
    код.make_image(fill_color="#1d2a22", back_color="white").save(буфер, "PNG")
    return '<div class="qr"><img src="{}" style="width:20mm"><br>Карта зон (KML)</div>'.format(_png_uri(буфер.getvalue()))


# ---------------------------------------------------------------------- PDF і PNG
def _браузер():
    return next((б for б in БРАУЗЕРИ if os.path.isfile(б)), None)


def _дочекатися(шлях, секунд=60):
    """Браузер у режимі без вікна завершує свій процес раніше, ніж допише файл (~1 с): чекаємо, доки файл з'явиться й
    перестане рости. Не дочекались — помилка з назвою файла, а не мовчазне «готово» без файла."""
    import time
    кінець, розмір = time.time() + секунд, -1
    while time.time() < кінець:
        if os.path.isfile(шлях):
            новий = os.path.getsize(шлях)
            if новий > 0 and новий == розмір:
                return шлях
            розмір = новий
        time.sleep(0.25)
    raise RuntimeError("Браузер не дописав файл звіту: %s" % os.path.basename(шлях))


def сформувати(картотека, господарство, поле, тека_прогону, вихід=None):
    """→ {"html", "pdf", "png"}: сторінка з даних прогону, PDF A4 (одна сторінка) і PNG 300 dpi."""
    браузер = _браузер()
    if not браузер:
        raise RuntimeError("Немає браузера Edge чи Chrome — PDF скласти нічим")
    д = дані(картотека, господарство, поле, тека_прогону)
    вихід = вихід or тека_прогону
    os.makedirs(вихід, exist_ok=True)
    назва = "Зонування_поля_{}".format(поле)
    шлях_html = os.path.join(вихід, назва + ".html")
    with open(шлях_html, "w", encoding="utf-8") as ф:
        ф.write(html(д))
    pdf, png = os.path.join(вихід, назва + ".pdf"), os.path.join(вихід, назва + ".png")
    for старий in (pdf, png):        # очікування файла не має спрацювати на попередньому звіті
        if os.path.isfile(старий):
            os.remove(старий)
    адреса = "file:///" + шлях_html.replace("\\", "/")
    # Дочірній процес браузера ще тримає lockfile профілю, коли тека прибирається (аудит 30.10, A7-6).
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as профіль:
        спільне = [браузер, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
                   "--user-data-dir=" + профіль, "--hide-scrollbars"]
        subprocess.run(спільне + ["--no-pdf-header-footer", "--print-to-pdf=" + pdf, адреса],
                       check=True, timeout=180, capture_output=True)
        _дочекатися(pdf)
        subprocess.run(спільне + ["--window-size=794,1123", "--force-device-scale-factor=3.125",
                                  "--screenshot=" + png, адреса], check=True, timeout=180, capture_output=True)
        _дочекатися(png)
    with open(os.path.join(вихід, назва + ".json"), "w", encoding="utf-8") as ф:
        json.dump(dict(д["метадані"], сформовано=dt.datetime.now().isoformat(timespec="seconds")), ф, ensure_ascii=False, indent=1)
    return {"html": шлях_html, "pdf": pdf, "png": png}


# ---------------------------------------------------------------------- для програми
def прогони(картотека, господарство, поле):
    """Прогони зонування поля (теки в «шари/зонування») — найновіші першими."""
    корінь = os.path.join(картотека.тека_поля(господарство, поле), "шари", "зонування")
    вихід = []
    for імʼя in sorted(os.listdir(корінь), reverse=True) if os.path.isdir(корінь) else []:
        шлях = os.path.join(корінь, імʼя, "зонування.json")
        if not os.path.isfile(шлях):
            continue
        with open(шлях, encoding="utf-8") as ф:
            п = json.load(ф)
        вихід.append({"прогін": імʼя, "назва": п.get("назва"), "дата": п.get("дата"), "зон": п.get("зон"),
                      "для_звіту": "звіт" in п})
    return вихід


def файл_звіту(картотека, господарство, поле, прогін, формат="pdf"):
    """Шлях до PDF чи PNG звіту прогону; немає — складає. Прогін — лише з переліку поля (не шлях наосліп)."""
    if формат not in ("pdf", "png"):
        raise ValueError("Формат звіту — pdf або png")
    наявні = {п["прогін"]: п for п in прогони(картотека, господарство, поле)}
    if прогін not in наявні:
        raise ValueError("Такого прогону зонування в полі немає")
    if not наявні[прогін]["для_звіту"]:
        raise ValueError("Цей прогін зроблено до звіту — перерахуйте зонування поля")
    тека = os.path.join(картотека.тека_поля(господарство, поле), "шари", "зонування", прогін)
    шлях = os.path.join(тека, "Зонування_поля_{}.{}".format(поле, формат))
    if not os.path.isfile(шлях):
        сформувати(картотека, господарство, поле, тека)
    return шлях
