# -*- coding: utf-8 -*-
"""Оновлення програми.

Перевірка доступності релізу не змінює інсталяцію.
Частковий in-process updater замінено контрольованим локальним
встановленням через setup/install_release.py після резервування.
"""

import json
from urllib.request import Request, urlopen



def _число(версія):
    частини = []
    for шматок in str(версія).lstrip("vV").split("."):
        цифри = "".join(с for с in шматок if с.isdigit())
        частини.append(int(цифри) if цифри else 0)
    while len(частини) < 3:
        частини.append(0)
    return tuple(частини[:3])


def _запит(адреса, як_текст=True, таймаут=15):
    запит = Request(адреса, headers={"User-Agent": "FieldFactor", "Accept": "application/vnd.github+json"})
    with urlopen(запит, timeout=таймаут) as відповідь:
        дані = відповідь.read()
    return дані.decode("utf-8") if як_текст else дані


def перевірити(налаштування, поточна):
    """Чи є новіша версія. Мережевий збій — не помилка, просто мовчимо."""
    репо = (налаштування.get("оновлення") or {}).get("репозиторій") or ""
    репо = репо.strip().strip("/")
    if not репо or "/" not in репо:
        return {
            "доступно": False,
            "причина": "Канал оновлень не налаштований. Впишіть репозиторій "
                       "у файл налаштування.json, рядок «репозиторій».",
            "поточна": поточна,
        }
    try:
        сирець = _запит("https://api.github.com/repos/{}/releases/latest".format(репо))
        реліз = json.loads(сирець)
    except Exception as помилка:
        return {"доступно": False, "причина": "Не вдалось звʼязатися: {}".format(помилка),
                "поточна": поточна}

    нова = (реліз.get("tag_name") or "").lstrip("vV")
    if not нова or _число(нова) <= _число(поточна):
        return {"доступно": False, "причина": "У вас найновіша версія.", "поточна": поточна}

    return {
        "доступно": True,
        "поточна": поточна,
        "нова": нова,
        "що_нового": (реліз.get("body") or "").strip()[:2000],
        "адреса": реліз.get("zipball_url"),
    }


def поставити(база, налаштування, поточна):
    """The old partial in-process updater cannot install a complete report release."""
    return {
        "гаразд": False,
        "стан": "CONTROLLED_PACKAGE_REQUIRED",
        "помилка": "Потрібен перевірений повний пакет і окреме встановлення після резервування.",
        "повідомлення": "Потрібен перевірений повний пакет оновлення. "
                        "Встановлення виконується окремо після резервування й зупинки програми. "
                        "Поточні файли та дані не змінено.",
    }
