# -*- coding: utf-8 -*-
# ЗАМОРОЖЕНО (аудит 15.12.2026, слово Власника «один мозок»): поза робочим шляхом мозку поля. Не розвивати й не підключати до мозку; не видаляти. Рішення — в Е4 (docs/КАРТА_ОДНОГО_МОЗКУ.md).
"""Карти зонування для відбору ґрунту — без matplotlib, лише Pillow.

Кожна карта: шар у межах поля, чорний контур поля, тонкі білі межі зон,
номер зони в кружечку. Однакова палітра в перегляді, PDF і KML.
"""

import os

import numpy as np

ШРИФТ = r"C:\Windows\Fonts\arial.ttf"
ШРИФТ_Ж = r"C:\Windows\Fonts\arialbd.ttf"

ПАЛІТРИ = {
    "вегетація": ["#a50026", "#f46d43", "#fee08b", "#a6d96a", "#1a9850"],
    "ґрунт": ["#3b2a1a", "#7a5a3a", "#b9925f", "#e2c99a", "#fbf0d9"],      # темний → світлий
    "рельєф": ["#2c7bb6", "#abd9e9", "#ffffbf", "#fdae61", "#8c510a"],     # низ → верх
    "зволоження": ["#fff7bc", "#c7e9b4", "#7fcdbb", "#2c7fb8", "#253494"],
}


def _rgb(hex_):
    return tuple(int(hex_[i:i + 2], 16) for i in (1, 3, 5))


def _шрифт(розмір, жирний=False):
    from PIL import ImageFont

    return ImageFont.truetype(ШРИФТ_Ж if жирний else ШРИФТ, розмір)


def _колір_з_рампи(значення, палітра):
    """0…1 → RGB з лінійною інтерполяцією між вузлами палітри."""
    вузли = np.array([_rgb(к) for к in палітра], dtype="float32")
    з = np.clip(значення, 0, 1) * (len(вузли) - 1)
    і = np.clip(np.floor(з).astype(int), 0, len(вузли) - 2)
    ч = (з - і)[..., None]
    return (вузли[і] * (1 - ч) + вузли[і + 1] * ч).astype("uint8")


def _у_пікселі(геом, сітка, масштаб):
    x0, _, _, y1 = сітка["межі"]
    крок = сітка["крок"]
    for p in getattr(геом, "geoms", [геом]):
        yield [((x - x0) / крок * масштаб, (y1 - y) / крок * масштаб) for x, y in p.exterior.coords]
        for i in p.interiors:
            yield [((x - x0) / крок * масштаб, (y1 - y) / крок * масштаб) for x, y in i.coords]


def _полотно(rgb, маска, сітка, ширина):
    from PIL import Image

    h, w = маска.shape
    масштаб = ширина / w
    фон = np.full((h, w, 3), 255, dtype="uint8")
    фон[маска] = rgb[маска]
    картинка = Image.fromarray(фон).resize((int(w * масштаб), int(h * масштаб)), Image.NEAREST)
    return картинка, масштаб


def малюнок_шару(карта, маска, сітка, поле_utm, палітра, ширина=420, межі=None):
    """Неперервний шар (0…1 або сирі значення з межами) → картинка."""
    from PIL import ImageDraw

    значення = np.where(маска, карта, np.nan)
    if межі is None:
        низ, верх = np.nanpercentile(значення, 2), np.nanpercentile(значення, 98)
    else:
        низ, верх = межі
    норм = (значення - низ) / (верх - низ) if верх > низ else np.zeros_like(значення)
    rgb = _колір_з_рампи(np.nan_to_num(норм, nan=0.5), ПАЛІТРИ[палітра])
    картинка, масштаб = _полотно(rgb, маска & np.isfinite(значення), сітка, ширина)
    малюй = ImageDraw.Draw(картинка)
    for кільце in _у_пікселі(поле_utm, сітка, масштаб):
        малюй.line(кільце, fill=(0, 0, 0), width=2)
    return картинка


def малюнок_зон(мітки_5, сітка_5, поле_utm, зони_utm, кольори, ширина=900):
    """Зони (мітки на сітці 5 м, 0 — найкраща) → картинка з номерами."""
    from PIL import ImageDraw
    from rasterio.features import rasterize

    маска = rasterize([(поле_utm, 1)], out_shape=мітки_5.shape, transform=сітка_5["перетворення"],
                      fill=0, all_touched=True, dtype="uint8").astype(bool)
    rgb = np.array([_rgb(к) for к in кольори], dtype="uint8")[np.clip(мітки_5, 0, len(кольори) - 1)]
    картинка, масштаб = _полотно(rgb, маска, сітка_5, ширина)
    малюй = ImageDraw.Draw(картинка)
    for _, г in зони_utm:
        for кільце in _у_пікселі(г, сітка_5, масштаб):
            малюй.line(кільце, fill=(255, 255, 255), width=2)
    for кільце in _у_пікселі(поле_utm, сітка_5, масштаб):
        малюй.line(кільце, fill=(0, 0, 0), width=3)
    шрифт = _шрифт(max(14, ширина // 40), True)
    x0, _, _, y1 = сітка_5["межі"]
    for номер, г in зони_utm:
        for частина in getattr(г, "geoms", [г]):
            if частина.area / 1e4 < 0.6:
                continue
            т = частина.representative_point()
            px, py = (т.x - x0) / сітка_5["крок"] * масштаб, (y1 - т.y) / сітка_5["крок"] * масштаб
            р = шрифт.size * 0.8
            малюй.ellipse((px - р, py - р, px + р, py + р), fill=(0, 0, 0))
            малюй.text((px, py), str(номер), fill=(255, 255, 255), font=шрифт, anchor="mm")
    return картинка


def склеїти(панелі, підписи, заголовок, нижні_тексти=None, проміжок=16):
    """Кілька картинок в один рядок із підписами й текстом під кожною."""
    from PIL import Image, ImageDraw

    нижні_тексти = нижні_тексти or [""] * len(панелі)
    шрифт, шрифт_з, шрифт_т = _шрифт(17, True), _шрифт(24, True), _шрифт(14)
    висота_тексту = max((len(т.splitlines()) for т in нижні_тексти), default=0) * 19 + 10
    висота = max(п.height for п in панелі) + 80 + висота_тексту
    ширина = sum(п.width for п in панелі) + проміжок * (len(панелі) + 1)
    полотно = Image.new("RGB", (ширина, висота), (255, 255, 255))
    малюй = ImageDraw.Draw(полотно)
    малюй.text((проміжок, 8), заголовок, fill=(0, 0, 0), font=шрифт_з)
    x = проміжок
    for панель, підпис, текст in zip(панелі, підписи, нижні_тексти):
        малюй.text((x, 46), підпис, fill=(0, 0, 0), font=шрифт)
        полотно.paste(панель, (x, 72))
        малюй.multiline_text((x, 72 + панель.height + 6), текст, fill=(30, 30, 30), font=шрифт_т, spacing=4)
        x += панель.width + проміжок
    return полотно


def зберегти(картинка, шлях):
    os.makedirs(os.path.dirname(шлях), exist_ok=True)
    картинка.save(шлях)
    return шлях
