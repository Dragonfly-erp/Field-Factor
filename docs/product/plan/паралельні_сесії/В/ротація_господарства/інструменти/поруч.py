"""Знімки «макет | програма» поруч: ліворуч знімок макета ChatGPT Work, праворуч — екран програми на копії; обидва
1440 завширшки на всю довжину; підпис зверху."""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

МАКЕТ = r"C:\WORK D\FieldFactor\робота\_від_ChatGPT\ротація_господарства_3_макети_2026-11-06\розпаковано\screenshots"
ТЕКА = sys.argv[1]
ПАРИ = [("01_Матриця_весь_екран", "01_програма_Матриця_весь_екран"),
        ("02_Матриця_картка_поля", "02_програма_Матриця_картка_поля"),
        ("03_Матриця_порівняння", "03_програма_Матриця_порівняння"),
        ("04_Дошка_весь_екран", "04_програма_Дошка_весь_екран"),
        ("07_Панорама_весь_екран", "07_програма_Панорама_весь_екран")]
try:
    шрифт = ImageFont.truetype(r"C:\Windows\Fonts\segoeui.ttf", 28)
except OSError:
    шрифт = ImageFont.load_default()
for м, п in ПАРИ:
    шм, шп = os.path.join(МАКЕТ, м + ".png"), os.path.join(ТЕКА, п + ".png")
    if not (os.path.exists(шм) and os.path.exists(шп)):
        print("немає пари", м)
        continue
    а, б = Image.open(шм).convert("RGB"), Image.open(шп).convert("RGB")
    б = б.resize((1440, round(б.height * 1440 / б.width))) if б.width != 1440 else б
    в = max(а.height, б.height) + 60
    п_ = Image.new("RGB", (2900, в), "white")
    п_.paste(а, (0, 60))
    п_.paste(б, (1460, 60))
    д = ImageDraw.Draw(п_)
    д.text((20, 14), "Макет ChatGPT Work · " + м.replace("_", " "), fill=(23, 62, 67), font=шрифт)
    д.text((1480, 14), "Програма · копія, справжні дані господарства", fill=(0, 125, 120), font=шрифт)
    п_.save(os.path.join(ТЕКА, "поруч_" + м + ".png"), optimize=True)
    print("поруч", м, п_.size)
