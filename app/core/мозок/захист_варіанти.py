# -*- coding: utf-8 -*-
"""Фаза 1 (`S4 Захист`): Повноцінний доказовий розв'язувач «захист_варіанти» v2 (Контракт v5).

Працює поверх доказового Неба ШО (`небо_ротації.py`, 401 картка ШО), 1 097 паспортів д.р.
(`active_ingredients`: DT50, Koc, MoA, статус ЄС/UA), 4 376+ зареєстрованих препаратів БД
(`registered_products_by_ai`), 426 інтервалів післядії, 16 правил резистентності (`HRAC / FRAC / IRAC`)
та Законів Власника (docs/product/теми/захист.md):
  - Євро-Лайтнінг / IMI (імазамокс + імазапір) — ЗАБОРОНЕНО назавжди;
  - SDHI (FRAC 7) — максимум 1 внесення за сезон;
  - класичний соняшник — ґрунтовий гербіцид обов'язковий;
  - озима пшениця — фунгіцид T1 завжди в Базі;
  - HRAC 2025 (2-метричне правило): 1× низький, 2× помірний, ≥3× високий ризик резистентності;
  - База і Резерв (умовні заходи у вологий рік) — строго окремо, за повною ціною (без множення на ймовірність);
  - жодних вигаданих цін: без `farm_resources` -> `None` («ціна не вказана»).

Генерує 3 стратегічні варіанти системи («Збалансований», «Економ», «Інтенсив») з 5 стоковими заходами
обприскувача (`p1..p5`), контролем бакових сумішей (антагонізм ACCase + ауксини, лужний гідроліз піретроїдів,
нічне внесення для бджіл, порядок змішування, суміщення з позакореневим Живленням S3 = 0 грн прохід),
подвійною післядією (`t-1` і `t+1`), запобіжником ґрунтових за ОР % / Koc, матрицею покриття ШО,
передачею PHI у S6 Збирання та підключенням Містка втрат поля (`пакети_планування_8`).
"""
from __future__ import annotations

import json
import pathlib
from typing import Any

from app.core import контракт_розвязувача as КР
from app.core.мозок import захист_павутина as ЗП
from app.core.мозок import контекст_плану as КП
from app.core.мозок import небо_ротації as НР
from app.core.мозок import пам_ять as ПМ
from app.core.мозок import правила_власника as ПВ
from app.core.мозок import профілі_культур as ПК
from app.core.мозок import радари_етапів as РЕ
from app.core.мозок import розвязувач_база as РБ
from app.core.мозок import ротація_варіанти as РВар

ВЕРСІЯ_МОДУЛЯ = "захист_варіанти/2.1-v5"

# 5 стокових заходів обприскувача (затверджено Власником 16.12.2026)
СТОКОВІ_ЗАХОДИ_5: tuple[dict[str, Any], ...] = (
    {"id": "p1", "num": 1, "title": "Основне / ґрунтове внесення", "bbch": "BBCH 00–05", "cat": "herb_soil"},
    {"id": "p2", "num": 2, "title": "Страхове внесення", "bbch": "BBCH 12–18", "cat": "herb_post"},
    {"id": "p3", "num": 3, "title": "Захист 1", "bbch": "BBCH 31–39", "cat": "fung_ins_t1"},
    {"id": "p4", "num": 4, "title": "Захист 2", "bbch": "BBCH 55–65", "cat": "fung_t2"},
    {"id": "p5", "num": 5, "title": "Захист 3 (пізній / десикація)", "bbch": "BBCH 75–89", "cat": "desic_late"},
)

# Закони Власника (ВЛ-ЗАХИСТ-ЗАБОРОНА-ІМІ, ВЛ-ЗАХИСТ-SDHI-МАКС-СЕЗОН, ВЛ-ЗАХИСТ-СОНЯШНИК-ҐРУНТОВИЙ,
# ВЛ-ЗАХИСТ-ПШЕНИЦЯ-T1-БАЗА, ВЛ-ЗАХИСТ-HRAC-ПОВТОРИ-СЕЗОН) живуть у `brain_owner_rule` (`правила_власника.json`)
# і зчитуються динамічно через `реєстр_правил.правила_захисту()`.

# Відомі піретроїди та неонікотиноїди (для контролю гідролізу при pH > 7.2 та бджолобезпечності)
_ПІРЕТРОЇДИ_МАРКЕРИ: tuple[str, ...] = (
    "лямбда-цигалотрин",
    "lambda-cyhalothrin",
    "альфа-циперметрин",
    "alpha-cypermethrin",
    "дельтаметрин",
    "deltamethrin",
    "зета-циперметрин",
    "біфентрин",
    "есфенвалерат",
    "гамма-цигалотрин",
)

_БДЖОЛОТОКСИЧНІ_MOA: frozenset[str] = frozenset({"IRAC:3A", "IRAC 3A", "IRAC:4A", "IRAC 4A", "IRAC:1B", "IRAC 1B"})
_SDHI_МАРКЕРИ: tuple[str, ...] = ("frac:7", "frac 7", "sdhi", "біксафен", "флуксапіроксад", "боскалід", "солатенол", "бензовіндифлупір", "ізопіразам", "піраклостробін+боскалід")
_ПОРЯДОК_ФОРМУЛЯЦІЙ: dict[str, int] = {
    "ВГ": 1, "ЗП": 1, "ВДГ": 1, "СП": 1,
    "КС": 2, "МКС": 2, "ЗК": 2, "ТН": 2,
    "СЕ": 3, "КЕ": 4, "ЕВ": 4, "МД": 5, "РК": 6, "ВР": 6, "ВРК": 6,
}

# Типові схеми під 5 стокових заходів для головних культур (д.р. звіряються з active_ingredients та registered_products_by_ai!)
_СХЕМИ_КУЛЬТУР: dict[str, dict[str, list[dict[str, Any]]]] = {
    "кукурудза": {
        "p1": [
            {"id": "k_soil_bal", "tier": "збалансований", "ais": ["S-метолахлор", "тербутилазин"], "rate": 4.0, "unit": "л/га", "form": "КС", "phi": 90, "target_types": ["бур'ян"]},
            {"id": "k_soil_prem", "tier": "інтенсив", "ais": ["S-метолахлор", "тербутилазин", "мезотріон"], "rate": 3.5, "unit": "л/га", "form": "СЕ", "phi": 90, "target_types": ["бур'ян"]},
            {"id": "k_soil_eco", "tier": "економ", "ais": ["S-метолахлор"], "rate": 1.6, "unit": "л/га", "form": "КЕ", "phi": 90, "target_types": ["бур'ян"]},
        ],
        "p2": [
            {"id": "k_post_bal", "tier": "збалансований", "ais": ["мезотріон", "нікосульфурон"], "rate": 1.5, "unit": "л/га", "form": "МД", "phi": 60, "target_types": ["бур'ян"]},
            {"id": "k_post_prem", "tier": "інтенсив", "ais": ["форамсульфурон", "тієнкарбазон-метил"], "rate": 1.25, "unit": "л/га", "form": "МД", "phi": 60, "target_types": ["бур'ян"]},
            {"id": "k_post_eco", "tier": "економ", "ais": ["нікосульфурон", "2,4-Д", "флорасулам"], "rate": 1.5, "unit": "л/га", "form": "КС", "phi": 60, "target_types": ["бур'ян"]},
        ],
        "p3": [
            {"id": "k_t1_bal", "tier": "збалансований", "ais": ["хлорантраніліпрол"], "rate": 0.15, "unit": "л/га", "form": "КС", "phi": 30, "target_types": ["шкідник"], "foliar_compatible": True},
            {"id": "k_t1_prem", "tier": "інтенсив", "ais": ["хлорантраніліпрол", "лямбда-цигалотрин"], "rate": 0.25, "unit": "л/га", "form": "ЗК", "phi": 30, "target_types": ["шкідник"], "foliar_compatible": True},
            {"id": "k_t1_eco", "tier": "економ", "ais": ["лямбда-цигалотрин"], "rate": 0.2, "unit": "л/га", "form": "МКС", "phi": 20, "target_types": ["шкідник"], "foliar_compatible": True},
        ],
        "p4": [
            {"id": "k_t2_res", "tier": "збалансований", "mode": "reserve", "ais": ["азоксистробін", "ципроконазол"], "rate": 0.75, "unit": "л/га", "form": "КС", "phi": 35, "target_types": ["хвороба"]},
            {"id": "k_t2_prem", "tier": "інтенсив", "mode": "reserve", "ais": ["піраклостробін", "епоксиконазол"], "rate": 1.25, "unit": "л/га", "form": "СЕ", "phi": 35, "target_types": ["хвороба"]},
        ],
        "p5": [],
    },
    "пшениця": {
        "p1": [
            {"id": "w_soil_hrac15", "tier": "інтенсив", "mode": "reserve", "grass_target": True, "ais": ["флуфенацет", "дифлуфенікан"], "rate": 0.6, "unit": "л/га", "form": "КС", "phi": 90, "target_types": ["бур'ян"]},
            {"id": "w_soil_pros", "tier": "збалансований", "mode": "reserve", "grass_target": True, "ais": ["просульфокарб"], "rate": 3.0, "unit": "л/га", "form": "КЕ", "phi": 90, "target_types": ["бур'ян"]},
            {"id": "w_soil_tri", "tier": "економ", "mode": "reserve", "grass_target": True, "ais": ["триалат"], "rate": 2.0, "unit": "л/га", "form": "КЕ", "phi": 90, "target_types": ["бур'ян"]},
        ],
        "p2": [
            {"id": "w_post_bal", "tier": "збалансований", "ais": ["галауксифен-метил", "флорасулам"], "rate": 0.05, "unit": "кг/га", "form": "ВГ", "phi": 60, "target_types": ["бур'ян"]},
            {"id": "w_post_eco", "tier": "економ", "ais": ["трибенурон-метил"], "rate": 0.025, "unit": "кг/га", "form": "ВГ", "phi": 60, "target_types": ["бур'ян"]},
            {"id": "w_post_prem", "tier": "інтенсив", "ais": ["флорасулам", "флуроксипір"], "rate": 0.6, "unit": "л/га", "form": "СЕ", "phi": 60, "target_types": ["бур'ян"]},
        ],
        "p3": [
            {"id": "w_t1_bal", "tier": "збалансований", "mode": "base", "ais": ["біксафен", "протіоконазол", "лямбда-цигалотрин"], "rate": 0.95, "unit": "л/га", "form": "КЕ", "phi": 35, "target_types": ["хвороба", "шкідник"], "foliar_compatible": True},
            {"id": "w_t1_eco", "tier": "економ", "mode": "base", "ais": ["флутріафол", "тебуконазол", "лямбда-цигалотрин"], "rate": 0.95, "unit": "л/га", "form": "КС", "phi": 30, "target_types": ["хвороба", "шкідник"], "foliar_compatible": True},
            {"id": "w_t1_prem", "tier": "інтенсив", "mode": "base", "ais": ["флуксапіроксад", "піраклостробін", "ацетаміприд"], "rate": 1.05, "unit": "л/га", "form": "КЕ", "phi": 35, "target_types": ["хвороба", "шкідник"], "foliar_compatible": True},
        ],
        "p4": [
            {"id": "w_t2_bal", "tier": "збалансований", "mode": "base", "ais": ["протіоконазол", "тебуконазол"], "rate": 0.8, "unit": "л/га", "form": "КЕ", "phi": 35, "target_types": ["хвороба"]},
            {"id": "w_t2_eco", "tier": "економ", "mode": "reserve", "ais": ["тебуконазол"], "rate": 0.8, "unit": "л/га", "form": "ЕВ", "phi": 30, "target_types": ["хвороба"]},
            {"id": "w_t2_prem", "tier": "інтенсив", "mode": "base", "ais": ["протіоконазол", "азоксистробін"], "rate": 0.9, "unit": "л/га", "form": "КС", "phi": 35, "target_types": ["хвороба"]},
        ],
        "p5": [],
    },
    "соняшник": {
        "p1": [
            {"id": "s_soil_bal", "tier": "збалансований", "mode": "base", "ais": ["прометрин", "S-метолахлор"], "rate": 4.4, "unit": "л/га", "form": "КС", "phi": 90, "target_types": ["бур'ян"]},
            {"id": "s_soil_prem", "tier": "інтенсив", "mode": "base", "ais": ["аклоніфен", "S-метолахлор"], "rate": 3.9, "unit": "л/га", "form": "КС", "phi": 90, "target_types": ["бур'ян"]},
            {"id": "s_soil_eco", "tier": "економ", "mode": "base", "ais": ["прометрин"], "rate": 3.0, "unit": "л/га", "form": "КС", "phi": 90, "target_types": ["бур'ян"]},
        ],
        "p2": [
            {"id": "s_post_bal", "tier": "збалансований", "mode": "base", "ais": ["флуазифоп-П-бутил"], "rate": 1.2, "unit": "л/га", "form": "КЕ", "phi": 60, "target_types": ["бур'ян"]},
            {"id": "s_post_eco", "tier": "економ", "mode": "base", "ais": ["хізалофоп-П-етил"], "rate": 1.0, "unit": "л/га", "form": "КЕ", "phi": 60, "target_types": ["бур'ян"]},
            {"id": "s_post_prem", "tier": "інтенсив", "mode": "base", "ais": ["клетодим"], "rate": 1.0, "unit": "л/га", "form": "КЕ", "phi": 60, "target_types": ["бур'ян"]},
        ],
        "p3": [
            {"id": "s_t1_bal", "tier": "збалансований", "mode": "base", "ais": ["азоксистробін", "дифеноконазол"], "rate": 0.75, "unit": "л/га", "form": "КС", "phi": 35, "target_types": ["хвороба"], "foliar_compatible": True},
            {"id": "s_t1_prem", "tier": "інтенсив", "mode": "base", "ais": ["боскалід", "димоксистробін"], "rate": 0.5, "unit": "л/га", "form": "КС", "phi": 35, "target_types": ["хвороба"], "foliar_compatible": True},
            {"id": "s_t1_eco", "tier": "економ", "mode": "base", "ais": ["тебуконазол"], "rate": 0.75, "unit": "л/га", "form": "ЕВ", "phi": 30, "target_types": ["хвороба"], "foliar_compatible": True},
        ],
        "p4": [
            {"id": "s_t2_prem", "tier": "інтенсив", "mode": "reserve", "ais": ["боскалід", "протіоконазол"], "rate": 0.6, "unit": "л/га", "form": "КС", "phi": 35, "target_types": ["хвороба"]},
        ],
        "p5": [
            {"id": "s_des_bal", "tier": "збалансований", "mode": "reserve", "ais": ["дикват"], "rate": 2.0, "unit": "л/га", "form": "РК", "phi": 6, "target_types": ["хвороба"]},
            {"id": "s_des_prem", "tier": "інтенсив", "mode": "reserve", "ais": ["дикват"], "rate": 2.0, "unit": "л/га", "form": "РК", "phi": 6, "target_types": ["хвороба"]},
            {"id": "s_des_eco", "tier": "економ", "mode": "reserve", "ais": ["дикват"], "rate": 1.8, "unit": "л/га", "form": "РК", "phi": 6, "target_types": ["хвороба"]},
        ],
    },
    "соя": {
        "p1": [
            {"id": "soy_soil_bal", "tier": "збалансований", "mode": "base", "ais": ["метрибузин", "S-метолахлор"], "rate": 2.0, "unit": "л/га", "form": "КС", "phi": 90, "target_types": ["бур'ян"]},
            {"id": "soy_soil_prem", "tier": "інтенсив", "mode": "base", "ais": ["флуміоксазин", "S-метолахлор"], "rate": 1.6, "unit": "л/га", "form": "КС", "phi": 90, "target_types": ["бур'ян"]},
            {"id": "soy_soil_eco", "tier": "економ", "mode": "base", "ais": ["прометрин"], "rate": 2.5, "unit": "л/га", "form": "КС", "phi": 90, "target_types": ["бур'ян"]},
        ],
        "p2": [
            {"id": "soy_post_bal", "tier": "збалансований", "mode": "base", "ais": ["бентазон"], "rate": 2.0, "unit": "л/га", "form": "РК", "phi": 60, "target_types": ["бур'ян"]},
            {"id": "soy_post_prem", "tier": "інтенсив", "mode": "base", "ais": ["бентазон", "тифенсульфурон-метил"], "rate": 1.8, "unit": "л/га", "form": "РК", "phi": 60, "target_types": ["бур'ян"]},
            {"id": "soy_post_eco", "tier": "економ", "mode": "base", "ais": ["хізалофоп-П-етил"], "rate": 1.0, "unit": "л/га", "form": "КЕ", "phi": 60, "target_types": ["бур'ян"]},
        ],
        "p3": [
            {"id": "soy_t1_bal", "tier": "збалансований", "mode": "reserve", "ais": ["азоксистробін", "ципроконазол"], "rate": 0.75, "unit": "л/га", "form": "КС", "phi": 30, "target_types": ["хвороба"], "foliar_compatible": True},
            {"id": "soy_t1_prem", "tier": "інтенсив", "mode": "base", "ais": ["піраклостробін", "боскалід"], "rate": 0.6, "unit": "л/га", "form": "ВГ", "phi": 35, "target_types": ["хвороба"], "foliar_compatible": True},
        ],
        "p4": [
            {"id": "soy_ins_res", "tier": "збалансований", "mode": "reserve", "ais": ["абамектин"], "rate": 0.5, "unit": "л/га", "form": "КЕ", "phi": 21, "target_types": ["шкідник"]},
        ],
        "p5": [],
    },
    "ріпак": {
        "p1": [
            {"id": "rap_soil_bal", "tier": "збалансований", "mode": "base", "ais": ["метазахлор", "квінмерак"], "rate": 2.0, "unit": "л/га", "form": "КС", "phi": 90, "target_types": ["бур'ян"]},
            {"id": "rap_soil_prem", "tier": "інтенсив", "mode": "base", "ais": ["диметенамід-П", "метазахлор", "квінмерак"], "rate": 2.5, "unit": "л/га", "form": "СЕ", "phi": 90, "target_types": ["бур'ян"]},
            {"id": "rap_soil_eco", "tier": "економ", "mode": "base", "ais": ["метазахлор"], "rate": 1.5, "unit": "л/га", "form": "КС", "phi": 90, "target_types": ["бур'ян"]},
        ],
        "p2": [
            {"id": "rap_post_bal", "tier": "збалансований", "mode": "base", "ais": ["клопіралід", "піклорам"], "rate": 0.35, "unit": "л/га", "form": "РК", "phi": 60, "target_types": ["бур'ян"]},
            {"id": "rap_post_eco", "tier": "економ", "mode": "base", "ais": ["хізалофоп-П-етил"], "rate": 1.0, "unit": "л/га", "form": "КЕ", "phi": 60, "target_types": ["бур'ян"]},
        ],
        "p3": [
            {"id": "rap_t1_bal", "tier": "збалансований", "mode": "base", "ais": ["метконазол", "ацетаміприд"], "rate": 0.8, "unit": "л/га", "form": "РК", "phi": 35, "target_types": ["хвороба", "шкідник"], "foliar_compatible": True},
            {"id": "rap_t1_eco", "tier": "економ", "mode": "base", "ais": ["тебуконазол", "ацетаміприд"], "rate": 0.75, "unit": "л/га", "form": "ЕВ", "phi": 35, "target_types": ["хвороба", "шкідник"], "foliar_compatible": True},
        ],
        "p4": [
            {"id": "rap_t2_bal", "tier": "збалансований", "mode": "base", "ais": ["боскалід", "протіоконазол"], "rate": 0.6, "unit": "л/га", "form": "КС", "phi": 35, "target_types": ["хвороба"]},
            {"id": "rap_t2_eco", "tier": "економ", "mode": "reserve", "ais": ["азоксистробін", "протіоконазол"], "rate": 0.75, "unit": "л/га", "form": "КС", "phi": 35, "target_types": ["хвороба"]},
        ],
        "p5": [],
    },
    "горох": {
        "p1": [
            {"id": "pea_soil_bal", "tier": "збалансований", "mode": "base", "ais": ["прометрин"], "rate": 2.5, "unit": "л/га", "form": "КС", "phi": 90, "target_types": ["бур'ян"]},
            {"id": "pea_soil_prem", "tier": "інтенсив", "mode": "base", "ais": ["пендиметалін"], "rate": 3.0, "unit": "л/га", "form": "КЕ", "phi": 90, "target_types": ["бур'ян"]},
            {"id": "pea_soil_tri", "tier": "економ", "mode": "reserve", "grass_target": True, "ais": ["триалат"], "rate": 2.0, "unit": "л/га", "form": "КЕ", "phi": 90, "target_types": ["бур'ян"]},
        ],
        "p2": [
            {"id": "pea_post_bal", "tier": "збалансований", "mode": "base", "ais": ["МЦПА", "бентазон"], "rate": 2.0, "unit": "л/га", "form": "РК", "phi": 60, "target_types": ["бур'ян"]},
            {"id": "pea_post_eco", "tier": "економ", "mode": "base", "ais": ["бентазон"], "rate": 2.0, "unit": "л/га", "form": "РК", "phi": 60, "target_types": ["бур'ян"]},
        ],
        "p3": [
            {"id": "pea_t1_bal", "tier": "збалансований", "mode": "base", "ais": ["лямбда-цигалотрин"], "rate": 0.15, "unit": "л/га", "form": "МКС", "phi": 20, "target_types": ["шкідник"], "foliar_compatible": True},
        ],
        "p4": [
            {"id": "pea_t2_res", "tier": "збалансований", "mode": "reserve", "ais": ["азоксистробін", "ципроконазол"], "rate": 0.6, "unit": "л/га", "form": "КС", "phi": 30, "target_types": ["хвороба"]},
        ],
        "p5": [],
    },
    "ячмінь": {
        "p1": [
            {"id": "bar_soil_bal", "tier": "збалансований", "mode": "reserve", "grass_target": True, "ais": ["просульфокарб"], "rate": 3.0, "unit": "л/га", "form": "КЕ", "phi": 90, "target_types": ["бур'ян"]},
            {"id": "bar_soil_prem", "tier": "інтенсив", "mode": "reserve", "grass_target": True, "ais": ["флуфенацет", "дифлуфенікан"], "rate": 0.6, "unit": "л/га", "form": "КС", "phi": 90, "target_types": ["бур'ян"]},
            {"id": "bar_soil_tri", "tier": "економ", "mode": "reserve", "grass_target": True, "ais": ["триалат"], "rate": 2.0, "unit": "л/га", "form": "КЕ", "phi": 90, "target_types": ["бур'ян"]},
        ],
        "p2": [
            {"id": "bar_post_bal", "tier": "збалансований", "mode": "base", "ais": ["галауксифен-метил", "флорасулам"], "rate": 0.05, "unit": "кг/га", "form": "ВГ", "phi": 60, "target_types": ["бур'ян"]},
            {"id": "bar_post_prem", "tier": "інтенсив", "mode": "base", "ais": ["піноксаден", "клоквінтоцет-мексил"], "rate": 0.8, "unit": "л/га", "form": "КЕ", "phi": 60, "target_types": ["бур'ян"]},
            {"id": "bar_post_eco", "tier": "економ", "mode": "base", "ais": ["трибенурон-метил"], "rate": 0.025, "unit": "кг/га", "form": "ВГ", "phi": 60, "target_types": ["бур'ян"]},
        ],
        "p3": [
            {"id": "bar_t1_bal", "tier": "збалансований", "mode": "base", "ais": ["біксафен", "протіоконазол", "лямбда-цигалотрин"], "rate": 0.9, "unit": "л/га", "form": "КЕ", "phi": 35, "target_types": ["хвороба", "шкідник"], "foliar_compatible": True},
            {"id": "bar_t1_eco", "tier": "економ", "mode": "base", "ais": ["тебуконазол", "лямбда-цигалотрин"], "rate": 0.8, "unit": "л/га", "form": "КЕ", "phi": 30, "target_types": ["хвороба", "шкідник"], "foliar_compatible": True},
        ],
        "p4": [
            {"id": "bar_t2_res", "tier": "збалансований", "mode": "reserve", "ais": ["флуксапіроксад", "піраклостробін"], "rate": 1.0, "unit": "л/га", "form": "КЕ", "phi": 35, "target_types": ["хвороба"]},
        ],
        "p5": [],
    },
    "жито": {
        "p1": [
            {"id": "rye_soil_bal", "tier": "збалансований", "mode": "base", "grass_target": True, "ais": ["флуфенацет", "дифлуфенікан"], "rate": 0.5, "unit": "л/га", "form": "КС", "phi": 90, "target_types": ["бур'ян"]},
            {"id": "rye_soil_eco", "tier": "економ", "mode": "base", "grass_target": True, "ais": ["просульфокарб"], "rate": 2.5, "unit": "л/га", "form": "КЕ", "phi": 90, "target_types": ["бур'ян"]},
            {"id": "rye_soil_prem", "tier": "інтенсив", "mode": "base", "grass_target": True, "ais": ["пендиметалін"], "rate": 2.5, "unit": "л/га", "form": "КЕ", "phi": 90, "target_types": ["бур'ян"]},
        ],
        "p2": [
            {"id": "rye_post_bal", "tier": "збалансований", "mode": "base", "ais": ["МЦПА", "флуроксипір"], "rate": 1.0, "unit": "л/га", "form": "РК", "phi": 60, "target_types": ["бур'ян"]},
            {"id": "rye_post_eco", "tier": "економ", "mode": "base", "ais": ["трибенурон-метил"], "rate": 0.025, "unit": "кг/га", "form": "ВГ", "phi": 60, "target_types": ["бур'ян"]},
            {"id": "rye_post_prem", "tier": "інтенсив", "mode": "base", "ais": ["клопіралід", "флуроксипір"], "rate": 0.6, "unit": "л/га", "form": "СЕ", "phi": 60, "target_types": ["бур'ян"]},
        ],
        "p3": [
            {"id": "rye_t1_bal", "tier": "збалансований", "mode": "base", "ais": ["протіоконазол", "тебуконазол", "лямбда-цигалотрин"], "rate": 0.9, "unit": "л/га", "form": "КЕ", "phi": 35, "target_types": ["хвороба", "шкідник"], "foliar_compatible": True},
            {"id": "rye_t1_eco", "tier": "економ", "mode": "reserve", "ais": ["пропіконазол", "лямбда-цигалотрин"], "rate": 0.6, "unit": "л/га", "form": "КЕ", "phi": 30, "target_types": ["хвороба", "шкідник"], "foliar_compatible": True},
        ],
        "p4": [
            {"id": "rye_t2_res", "tier": "збалансований", "mode": "reserve", "ais": ["протіоконазол", "ацетаміприд"], "rate": 0.7, "unit": "л/га", "form": "КС", "phi": 35, "target_types": ["хвороба", "шкідник"]},
        ],
        "p5": [],
    },
    "овес": {
        "p1": [
            {"id": "oat_stale_glyph", "tier": "збалансований", "mode": "reserve", "stale_seedbed": True, "ais": ["гліфосат"], "rate": 2.0, "unit": "л/га", "form": "РК", "phi": 90, "target_types": ["бур'ян"]},
            {"id": "oat_soil_ibs", "tier": "інтенсив", "mode": "reserve", "grass_target": True, "ais": ["просульфокарб", "S-метолахлор"], "rate": 2.5, "unit": "л/га", "form": "КЕ", "phi": 90, "target_types": ["бур'ян"]},
        ],
        "p2": [
            {"id": "oat_post_bal", "tier": "збалансований", "mode": "base", "ais": ["МЦПА", "флуроксипір"], "rate": 1.0, "unit": "л/га", "form": "РК", "phi": 60, "target_types": ["бур'ян"]},
            {"id": "oat_post_eco", "tier": "економ", "mode": "base", "ais": ["МЦПА"], "rate": 1.0, "unit": "л/га", "form": "РК", "phi": 60, "target_types": ["бур'ян"]},
            {"id": "oat_post_prem", "tier": "інтенсив", "mode": "base", "ais": ["флуроксипір", "клопіралід"], "rate": 0.7, "unit": "л/га", "form": "СЕ", "phi": 60, "target_types": ["бур'ян"]},
        ],
        "p3": [
            {"id": "oat_t1_bal", "tier": "збалансований", "mode": "base", "ais": ["тебуконазол", "протіоконазол", "лямбда-цигалотрин"], "rate": 0.9, "unit": "л/га", "form": "КЕ", "phi": 35, "target_types": ["хвороба", "шкідник"], "foliar_compatible": True},
            {"id": "oat_t1_eco", "tier": "економ", "mode": "reserve", "ais": ["тебуконазол", "лямбда-цигалотрин"], "rate": 0.7, "unit": "л/га", "form": "ЕВ", "phi": 30, "target_types": ["хвороба", "шкідник"], "foliar_compatible": True},
        ],
        "p4": [
            {"id": "oat_t2_res", "tier": "збалансований", "mode": "reserve", "ais": ["флуксапіроксад", "протіоконазол"], "rate": 0.8, "unit": "л/га", "form": "КЕ", "phi": 35, "target_types": ["хвороба"]},
        ],
        "p5": [],
    },
    "просо": {
        "p1": [
            {"id": "mil_stale_glyph", "tier": "збалансований", "mode": "reserve", "stale_seedbed": True, "ais": ["гліфосат"], "rate": 2.0, "unit": "л/га", "form": "РК", "phi": 90, "target_types": ["бур'ян"]},
            {"id": "mil_soil_pend", "tier": "інтенсив", "mode": "reserve", "ais": ["пендиметалін"], "rate": 2.0, "unit": "л/га", "form": "КЕ", "phi": 90, "target_types": ["бур'ян"]},
        ],
        "p2": [
            {"id": "mil_post_bal", "tier": "збалансований", "mode": "base", "ais": ["2,4-Д", "дикамба"], "rate": 0.6, "unit": "л/га", "form": "РК", "phi": 60, "target_types": ["бур'ян"]},
            {"id": "mil_post_eco", "tier": "економ", "mode": "base", "ais": ["2,4-Д"], "rate": 0.8, "unit": "л/га", "form": "РК", "phi": 60, "target_types": ["бур'ян"]},
            {"id": "mil_post_prem", "tier": "інтенсив", "mode": "base", "ais": ["флуроксипір", "карфентразон-етил"], "rate": 0.5, "unit": "л/га", "form": "КЕ", "phi": 60, "target_types": ["бур'ян"]},
        ],
        "p3": [
            {"id": "mil_t1_bal", "tier": "збалансований", "mode": "reserve", "ais": ["азоксистробін", "пропіконазол"], "rate": 0.6, "unit": "л/га", "form": "КС", "phi": 30, "target_types": ["хвороба"], "foliar_compatible": True},
            {"id": "mil_t1_prem", "tier": "інтенсив", "mode": "base", "ais": ["піраклостробін", "тебуконазол"], "rate": 0.75, "unit": "л/га", "form": "СЕ", "phi": 30, "target_types": ["хвороба"], "foliar_compatible": True},
        ],
        "p4": [
            {"id": "mil_ins_res", "tier": "збалансований", "mode": "reserve", "ais": ["хлорантраніліпрол", "лямбда-цигалотрин"], "rate": 0.2, "unit": "л/га", "form": "ЗК", "phi": 25, "target_types": ["шкідник"]},
        ],
        "p5": [],
    },
    "коріандр": {
        "p1": [
            {"id": "cor_soil_bal", "tier": "збалансований", "mode": "base", "ais": ["прометрин"], "rate": 2.5, "unit": "л/га", "form": "КС", "phi": 90, "target_types": ["бур'ян"]},
            {"id": "cor_soil_prem", "tier": "інтенсив", "mode": "base", "ais": ["лінурон"], "rate": 1.5, "unit": "л/га", "form": "КС", "phi": 90, "target_types": ["бур'ян"]},
            {"id": "cor_soil_eco", "tier": "економ", "mode": "base", "ais": ["пендиметалін"], "rate": 2.5, "unit": "л/га", "form": "КЕ", "phi": 90, "target_types": ["бур'ян"]},
        ],
        "p2": [
            {"id": "cor_post_bal", "tier": "збалансований", "mode": "base", "ais": ["клетодим"], "rate": 0.8, "unit": "л/га", "form": "КЕ", "phi": 60, "target_types": ["бур'ян"]},
            {"id": "cor_post_eco", "tier": "економ", "mode": "base", "ais": ["хізалофоп-П-етил"], "rate": 1.0, "unit": "л/га", "form": "КЕ", "phi": 60, "target_types": ["бур'ян"]},
        ],
        "p3": [
            {"id": "cor_t1_bal", "tier": "збалансований", "mode": "base", "ais": ["азоксистробін", "пенконазол"], "rate": 0.75, "unit": "л/га", "form": "КС", "phi": 30, "target_types": ["хвороба"], "foliar_compatible": True},
            {"id": "cor_t1_prem", "tier": "інтенсив", "mode": "base", "ais": ["пентіопірад", "азоксистробін"], "rate": 0.8, "unit": "л/га", "form": "КС", "phi": 30, "target_types": ["хвороба"], "foliar_compatible": True},
        ],
        "p4": [
            {"id": "cor_t2_res", "tier": "збалансований", "mode": "reserve", "ais": ["гідроксид міді"], "rate": 2.0, "unit": "кг/га", "form": "ВГ", "phi": 20, "target_types": ["хвороба"]},
        ],
        "p5": [],
    },
    "гречка": {
        "p1": [
            {"id": "bkw_stale_glyph", "tier": "збалансований", "mode": "reserve", "stale_seedbed": True, "ais": ["гліфосат"], "rate": 2.0, "unit": "л/га", "form": "РК", "phi": 90, "target_types": ["бур'ян"]},
        ],
        "p2": [
            {"id": "bkw_post_bal", "tier": "збалансований", "mode": "base", "ais": ["клетодим"], "rate": 0.8, "unit": "л/га", "form": "КЕ", "phi": 60, "target_types": ["бур'ян"]},
            {"id": "bkw_post_eco", "tier": "економ", "mode": "base", "ais": ["сетоксидим"], "rate": 1.0, "unit": "л/га", "form": "КЕ", "phi": 60, "target_types": ["бур'ян"]},
        ],
        "p3": [],
        "p4": [],
        "p5": [],
    },
    "гірчиця біла": {
        "p1": [
            {"id": "mus_soil_bal", "tier": "збалансований", "mode": "base", "ais": ["метазахлор"], "rate": 1.5, "unit": "л/га", "form": "КС", "phi": 90, "target_types": ["бур'ян"]},
        ],
        "p2": [
            {"id": "mus_post_bal", "tier": "збалансований", "mode": "base", "ais": ["клопіралід", "клетодим"], "rate": 0.8, "unit": "л/га", "form": "РК", "phi": 60, "target_types": ["бур'ян"]},
        ],
        "p3": [
            {"id": "mus_t1_bal", "tier": "збалансований", "mode": "base", "ais": ["ацетаміприд"], "rate": 0.2, "unit": "кг/га", "form": "ВГ", "phi": 25, "target_types": ["шкідник"], "foliar_compatible": True},
        ],
        "p4": [
            {"id": "mus_t2_res", "tier": "збалансований", "mode": "reserve", "ais": ["азоксистробін", "боскалід"], "rate": 0.6, "unit": "л/га", "form": "КС", "phi": 30, "target_types": ["хвороба"]},
        ],
        "p5": [],
    },
    "льон олійний": {
        "p1": [
            {"id": "flx_soil_bal", "tier": "збалансований", "mode": "reserve", "ais": ["триалат"], "rate": 2.0, "unit": "л/га", "form": "КЕ", "phi": 90, "target_types": ["бур'ян"]},
        ],
        "p2": [
            {"id": "flx_post_bal", "tier": "збалансований", "mode": "base", "ais": ["МЦПА", "клетодим"], "rate": 0.9, "unit": "л/га", "form": "РК", "phi": 60, "target_types": ["бур'ян"]},
            {"id": "flx_post_eco", "tier": "економ", "mode": "base", "ais": ["бентазон"], "rate": 1.5, "unit": "л/га", "form": "РК", "phi": 60, "target_types": ["бур'ян"]},
        ],
        "p3": [
            {"id": "flx_t1_bal", "tier": "збалансований", "mode": "base", "ais": ["ацетаміприд", "азоксистробін"], "rate": 0.7, "unit": "л/га", "form": "КС", "phi": 30, "target_types": ["шкідник", "хвороба"], "foliar_compatible": True},
        ],
        "p4": [],
        "p5": [
            {"id": "flx_des_bal", "tier": "збалансований", "mode": "reserve", "ais": ["дикват"], "rate": 2.0, "unit": "л/га", "form": "РК", "phi": 7, "target_types": ["бур'ян"]},
        ],
    },
    "сорго": {
        "p1": [
            {"id": "srg_soil_bal", "tier": "збалансований", "mode": "base", "ais": ["S-метолахлор", "тербутилазин"], "rate": 3.5, "unit": "л/га", "form": "КС", "phi": 90, "target_types": ["бур'ян"]},
            {"id": "srg_soil_eco", "tier": "економ", "mode": "base", "ais": ["атразин"], "rate": 1.5, "unit": "л/га", "form": "КС", "phi": 90, "target_types": ["бур'ян"]},
        ],
        "p2": [
            {"id": "srg_post_bal", "tier": "збалансований", "mode": "base", "ais": ["квінклорак", "дикамба"], "rate": 0.7, "unit": "л/га", "form": "КС", "phi": 60, "target_types": ["бур'ян"]},
            {"id": "srg_post_eco", "tier": "економ", "mode": "base", "ais": ["2,4-Д", "дикамба"], "rate": 0.6, "unit": "л/га", "form": "РК", "phi": 60, "target_types": ["бур'ян"]},
        ],
        "p3": [
            {"id": "srg_t1_bal", "tier": "збалансований", "mode": "reserve", "ais": ["азоксистробін", "сульфоксафлор"], "rate": 0.6, "unit": "л/га", "form": "КС", "phi": 30, "target_types": ["хвороба", "шкідник"], "foliar_compatible": True},
        ],
        "p4": [
            {"id": "srg_t2_res", "tier": "збалансований", "mode": "reserve", "ais": ["хлорантраніліпрол"], "rate": 0.15, "unit": "л/га", "form": "КС", "phi": 25, "target_types": ["шкідник"]},
        ],
        "p5": [],
    },
    "нут": {
        "p1": [
            {"id": "chk_soil_bal", "tier": "збалансований", "mode": "base", "ais": ["пендиметалін", "прометрин"], "rate": 3.0, "unit": "л/га", "form": "КС", "phi": 90, "target_types": ["бур'ян"]},
            {"id": "chk_soil_prem", "tier": "інтенсив", "mode": "base", "ais": ["ізоксафлутол", "метрибузин"], "rate": 0.6, "unit": "кг/га", "form": "ВГ", "phi": 90, "target_types": ["бур'ян"]},
        ],
        "p2": [
            {"id": "chk_post_bal", "tier": "збалансований", "mode": "base", "ais": ["клетодим"], "rate": 0.8, "unit": "л/га", "form": "КЕ", "phi": 60, "target_types": ["бур'ян"]},
        ],
        "p3": [
            {"id": "chk_t1_bal", "tier": "збалансований", "mode": "base", "ais": ["азоксистробін", "протіоконазол"], "rate": 0.75, "unit": "л/га", "form": "КС", "phi": 30, "target_types": ["хвороба"], "foliar_compatible": True},
        ],
        "p4": [
            {"id": "chk_t2_res", "tier": "збалансований", "mode": "reserve", "ais": ["хлорантраніліпрол"], "rate": 0.15, "unit": "л/га", "form": "КС", "phi": 21, "target_types": ["шкідник"]},
        ],
        "p5": [],
    },
    "сочевиця": {
        "p1": [
            {"id": "len_soil_bal", "tier": "збалансований", "mode": "base", "ais": ["пендиметалін", "метрибузин"], "rate": 2.5, "unit": "л/га", "form": "КС", "phi": 90, "target_types": ["бур'ян"]},
            {"id": "len_soil_tri", "tier": "економ", "mode": "reserve", "grass_target": True, "ais": ["триалат"], "rate": 2.0, "unit": "л/га", "form": "КЕ", "phi": 90, "target_types": ["бур'ян"]},
        ],
        "p2": [
            {"id": "len_post_bal", "tier": "збалансований", "mode": "base", "ais": ["клетодим"], "rate": 0.8, "unit": "л/га", "form": "КЕ", "phi": 60, "target_types": ["бур'ян"]},
            {"id": "len_post_prem", "tier": "інтенсив", "mode": "base", "ais": ["імазамокс"], "rate": 0.8, "unit": "л/га", "form": "РК", "phi": 60, "target_types": ["бур'ян"]},
        ],
        "p3": [
            {"id": "len_t1_bal", "tier": "збалансований", "mode": "base", "ais": ["азоксистробін", "протіоконазол"], "rate": 0.75, "unit": "л/га", "form": "КС", "phi": 30, "target_types": ["хвороба"], "foliar_compatible": True},
        ],
        "p4": [
            {"id": "len_ins_res", "tier": "збалансований", "mode": "reserve", "ais": ["лямбда-цигалотрин"], "rate": 0.15, "unit": "л/га", "form": "МКС", "phi": 20, "target_types": ["шкідник"]},
        ],
        "p5": [
            {"id": "len_des_bal", "tier": "збалансований", "mode": "reserve", "ais": ["дикват"], "rate": 2.0, "unit": "л/га", "form": "РК", "phi": 7, "target_types": ["бур'ян"]},
        ],
    },
    "квасоля": {
        "p1": [
            {"id": "bean_soil_bal", "tier": "збалансований", "mode": "base", "ais": ["пендиметалін", "S-метолахлор"], "rate": 2.8, "unit": "л/га", "form": "КС", "phi": 90, "target_types": ["бур'ян"]},
        ],
        "p2": [
            {"id": "bean_post_bal", "tier": "збалансований", "mode": "base", "ais": ["бентазон"], "rate": 2.0, "unit": "л/га", "form": "РК", "phi": 60, "target_types": ["бур'ян"]},
            {"id": "bean_post_prem", "tier": "інтенсив", "mode": "base", "ais": ["імазамокс", "клетодим"], "rate": 0.8, "unit": "л/га", "form": "РК", "phi": 60, "target_types": ["бур'ян"]},
        ],
        "p3": [
            {"id": "bean_t1_bal", "tier": "збалансований", "mode": "base", "ais": ["боскалід", "протіоконазол"], "rate": 0.6, "unit": "л/га", "form": "КС", "phi": 30, "target_types": ["хвороба"], "foliar_compatible": True},
        ],
        "p4": [
            {"id": "bean_ins_res", "tier": "збалансований", "mode": "reserve", "ais": ["хлорантраніліпрол"], "rate": 0.15, "unit": "л/га", "form": "КС", "phi": 21, "target_types": ["шкідник"]},
        ],
        "p5": [],
    },
    "цукрові буряки": {
        "p1": [
            {"id": "sbt_soil_bal", "tier": "збалансований", "mode": "base", "ais": ["метамітрон"], "rate": 2.5, "unit": "л/га", "form": "КС", "phi": 90, "target_types": ["бур'ян"]},
        ],
        "p2": [
            {"id": "sbt_post_bal", "tier": "збалансований", "mode": "base", "ais": ["фенмедифам", "десмедифам", "етофумезат"], "rate": 1.5, "unit": "л/га", "form": "КЕ", "phi": 60, "target_types": ["бур'ян"]},
            {"id": "sbt_post_prem", "tier": "інтенсив", "mode": "base", "ais": ["трифлусульфурон-метил", "клопіралід"], "rate": 0.3, "unit": "кг/га", "form": "ВГ", "phi": 60, "target_types": ["бур'ян"]},
            {"id": "sbt_post_eco", "tier": "економ", "mode": "base", "ais": ["клетодим"], "rate": 0.8, "unit": "л/га", "form": "КЕ", "phi": 60, "target_types": ["бур'ян"]},
        ],
        "p3": [
            {"id": "sbt_t1_bal", "tier": "збалансований", "mode": "base", "ais": ["дифеноконазол", "азоксистробін"], "rate": 0.75, "unit": "л/га", "form": "КС", "phi": 35, "target_types": ["хвороба"], "foliar_compatible": True},
        ],
        "p4": [
            {"id": "sbt_ins_res", "tier": "збалансований", "mode": "reserve", "ais": ["ацетаміприд"], "rate": 0.2, "unit": "кг/га", "form": "ВГ", "phi": 21, "target_types": ["шкідник"]},
        ],
        "p5": [],
    },
}


def завантажити_тестову_історію_шо(ключ_сценарію: str | None = None) -> dict[str, Any]:
    """Читає `app/core/мозок/дані/тестова_історія_шо.json` (змодельовано з дозволу Власника 16.12.2026)."""
    fp = pathlib.Path(__file__).resolve().parent / "дані" / "тестова_історія_шо.json"
    if not fp.exists():
        return {}
    data = json.loads(fp.read_text(encoding="utf-8"))
    if ключ_сценарію:
        return dict((data.get("сценарії_полів") or {}).get(ключ_сценарію) or {})
    return data


def _нормалізувати_культуру_ключа(культура: str) -> str | None:
    """Точне визначення ключа базової схеми захисту (розділені пшениця/ячмінь/жито + 11 культур W13)."""
    kl = str(культура or "").strip().lower()
    if not kl:
        return None
    if "кукурудз" in kl:
        return "кукурудза"
    if "пшениц" in kl:
        return "пшениця"
    if "ячмін" in kl or "ячмен" in kl:
        return "ячмінь"
    if "жито" in kl or "жита" in kl or "житі" in kl:
        return "жито"
    if "овес" in kl or "вівс" in kl:
        return "овес"
    if "просо" in kl or "проса" in kl or "просі" in kl:
        return "просо"
    if "коріандр" in kl:
        return "коріандр"
    if "гречк" in kl:
        return "гречка"
    if "гірчиц" in kl:
        return "гірчиця біла"
    if "льон" in kl or "льну" in kl or "льону" in kl:
        return "льон олійний"
    if "сорго" in kl:
        return "сорго"
    if "сочевиц" in kl:
        return "сочевиця"
    if "квасол" in kl:
        return "квасоля"
    if "буряк" in kl:
        return "цукрові буряки"
    if "нут" in kl:
        return "нут"
    if "соняш" in kl:
        return "соняшник"
    if "соя" in kl or "сої" in kl or kl == "сою":
        return "соя"
    if "ріпак" in kl:
        return "ріпак"
    if "горох" in kl:
        return "горох"
    return None


def _отримати_правила_захисту(реєстр_правил: ПВ.РеєстрПравилВласника | None = None) -> dict[str, Any]:
    реєстр = реєстр_правил if isinstance(реєстр_правил, ПВ.РеєстрПравилВласника) else ПВ.РеєстрПравилВласника.завантажити_типові()
    return реєстр.правила_захисту()


def _чи_заборонено_власником(назва_або_др: str, заборонені_маркери: tuple[str, ...] | None = None) -> bool:
    маркери = заборонені_маркери if заборонені_маркери is not None else _отримати_правила_захисту()["заборонені_маркери"]
    if not маркери:
        return False
    low = str(назва_або_др or "").strip().lower()
    return any(m in low for m in маркери)


def _чи_sdhi(ais: list[str], moa_codes: list[str]) -> bool:
    joined = " ".join([*(str(a).lower() for a in ais), *(str(m).lower() for m in moa_codes)])
    return any(m in joined for m in _SDHI_МАРКЕРИ)


def _паспорт_др(ai_name: str, небо: dict[str, Any]) -> dict[str, Any]:
    ai_map = небо.get("active_ingredients") or {}
    key = str(ai_name or "").strip().lower()
    if key in ai_map and isinstance(ai_map[key], dict):
        return ai_map[key]
    for k, v in ai_map.items():
        if isinstance(v, dict) and (key == k or key in k or k in key):
            return v
    return {"назва": ai_name, "dt50_днів": None, "koc": None, "moa_codes": [], "статус_єс": None, "післядія": None}


def _знайти_препарати_для_др(
    ais: list[str],
    небо: dict[str, Any],
    *,
    allowed_manufacturers: set[str] | None = None,
    farm_resources: list[dict[str, Any]] | None = None,
    заборонені_маркери: tuple[str, ...] | None = None,
) -> list[dict[str, Any]]:
    """Підбирає зареєстровані препарати БД для набору д.р. з пріоритетом складу господарства та фільтром виробників."""
    reg_by_ai = небо.get("registered_products_by_ai") or {}
    res_by_nm = {
        str(r.get("name") or r.get("назва") or "").strip().lower(): r
        for r in (farm_resources or [])
        if isinstance(r, dict)
    }

    cand_map: dict[str, dict[str, Any]] = {}
    for ai in ais:
        ai_l = str(ai or "").strip().lower()
        hits = reg_by_ai.get(ai_l) or []
        if not hits:
            for rk, rv in reg_by_ai.items():
                if ai_l and (ai_l in rk or rk in ai_l) and isinstance(rv, list):
                    hits = rv
                    break
        for p in hits[:30]:
            if not isinstance(p, dict):
                continue
            nm = str(p.get("назва") or "").strip()
            if not nm or _чи_заборонено_власником(nm, заборонені_маркери):
                continue
            mfr = str(p.get("виробник") or "").strip()
            if allowed_manufacturers:
                if not any(am in mfr.lower() for am in allowed_manufacturers):
                    continue
            if nm.lower() not in cand_map:
                fr = res_by_nm.get(nm.lower())
                stock_val = None
                price_val = None
                price_is_per_ha = False
                price_unit = None
                supplier = None
                if fr:
                    for sk in ("stock_qty", "stock_t", "залишок"):
                        if isinstance(fr.get(sk), (int, float)):
                            stock_val = float(fr[sk])
                            break
                    price_unit = str(fr.get("unit") or fr.get("одиниця") or "").strip().lower() or None
                    for pk in ("price_uah", "price_uah_ha", "price", "ціна"):
                        if isinstance(fr.get(pk), (int, float)):
                            price_val = float(fr[pk])
                            if pk == "price_uah_ha" or (price_unit and "/га" in price_unit):
                                price_is_per_ha = True
                            break
                    supplier = fr.get("supplier") or fr.get("постачальник")
                cand_map[nm.lower()] = {
                    "rec_id": p.get("rec_id"),
                    "назва": nm,
                    "виробник": mfr,
                    "діючі_речовини": p.get("діючі_речовини") or [ai],
                    "стан_реєстрації": p.get("стан_реєстрації"),
                    "на_складі": stock_val,
                    "ціна_господарства": price_val,
                    "ціна_за_га": price_is_per_ha,
                    "одиниця_ціни": price_unit,
                    "постачальник": supplier,
                    "збіг_др": 1,
                }
            else:
                cand_map[nm.lower()]["збіг_др"] += 1

    ordered = sorted(
        cand_map.values(),
        key=lambda x: (
            1 if (isinstance(x.get("на_складі"), (int, float)) and x["на_складі"] > 0) else 0,
            int(x.get("збіг_др") or 0),
            1 if x.get("ціна_господарства") is not None else 0,
        ),
        reverse=True,
    )
    return ordered[:8]


def перевірити_післядію_вперед(
    ais: list[str],
    наступна_культура: str | None,
    небо: dict[str, Any],
    *,
    сценарій_погоди: str = "нормальний",
    ph_ґрунту: float | None = None,
) -> dict[str, Any]:
    """Перевіряє ризик післядії запланованих д.р. на наступну культуру `t+1` за `intervals` (426) та `dt50_днів`."""
    if not наступна_культура or not ais:
        return {"вердикт": "ДОПУСТИМО", "події": []}

    next_l = str(наступна_культура).strip().lower()
    intervals = небо.get("intervals") or []
    події: list[dict[str, Any]] = []
    вердикт = "ДОПУСТИМО"

    for ai in ais:
        ai_l = str(ai or "").strip().lower()
        passp = _паспорт_др(ai, небо)
        dt50 = passp.get("dt50_днів")

        # Прямий пошук у таблиці 426 інтервалів сівозміни
        matched_max_m: float | None = None
        matched_src: str | None = None
        for iv in intervals:
            if not isinstance(iv, dict):
                continue
            iv_ai = str(iv.get("діюча_речовина") or iv.get("речовина") or iv.get("ai") or "").strip().lower()
            iv_crop = str(iv.get("культура") or iv.get("наступна_культура") or "").strip().lower()
            if not iv_ai or not iv_crop:
                continue
            if (ai_l in iv_ai or iv_ai in ai_l) and (next_l[:5] in iv_crop or iv_crop[:5] in next_l):
                m_val = iv.get("інтервал_міс") if isinstance(iv.get("інтервал_міс"), (int, float)) else iv.get("місяців")
                if isinstance(m_val, (int, float)):
                    if matched_max_m is None or float(m_val) > matched_max_m:
                        matched_max_m = float(m_val)
                        matched_src = str(iv.get("джерело") or "інтервали_сівозміни.json")

        # Озимі після ярих мають ~4–5 міс., озимий ріпак після пшениці ~2–3 міс.
        вікно_міс = 3.0 if ("ріпак" in next_l and "озим" in next_l) else (5.0 if "озим" in next_l else 11.0)
        if сценарій_погоди == "сухий":
            вікно_міс *= 0.8

        # Спеціальна жорстка перевірка відомих персистентних д.р. на озимий ріпак (амінопіралід, клопіралід, імазамокс)
        if ("ріпак" in next_l) and any(k in ai_l for k in ("амінопіралід", "aminopyralid", "імазамокс", "імазапір", "мезотріон")):
            вердикт = "ЗАБОРОНЕНО"
            події.append({
                "др": ai,
                "рівень": "блокуючий",
                "пояснення": f"Високий ризик післядії «{ai}» перед «{наступна_культура}» (DT50={dt50 or 'високий'} дн.)",
                "джерело": matched_src or "діючі_речовини.json",
            })
        elif matched_max_m is not None and matched_max_m > вікно_міс:
            if matched_max_m >= вікно_міс + 4.0:
                вердикт = "ЗАБОРОНЕНО"
                рів = "блокуючий"
            else:
                if вердикт != "ЗАБОРОНЕНО":
                    вердикт = "УМОВНО"
                рів = "попередження"
            події.append({
                "др": ai,
                "рівень": рів,
                "інтервал_міс": matched_max_m,
                "вікно_міс": round(вікно_міс, 1),
                "пояснення": f"Інтервал очікування «{ai}» до «{наступна_культура}» = {matched_max_m:g} міс. (доступне вікно ≈ {вікно_міс:.1f} міс.)",
                "джерело": matched_src or "інтервали_сівозміни.json",
            })
        elif isinstance(ph_ґрунту, (int, float)) and ph_ґрунту >= 7.4 and сценарій_погоди == "сухий" and any(k in ai_l for k in ("сульфурон", "тієнкарбазон")):
            if вердикт != "ЗАБОРОНЕНО":
                вердикт = "УМОВНО"
            події.append({
                "др": ai,
                "рівень": "попередження",
                "пояснення": f"Лужний ґрунт (pH={ph_ґрунту:.1f}) + посушливий рік сповільнюють розпад сульфонілсечовини «{ai}».",
                "джерело": "carryover_soil_rules",
            })

    return {"вердикт": вердикт, "події": події}


def перевірити_бакову_суміш(
    ais: list[str],
    moa_codes: list[str],
    *,
    формуляції: list[str] | None = None,
    water_ph: float | None = None,
    суміщено_з_бором: bool = False,
    ентомофільна_культура: bool = False,
    реєстр_правил: ПВ.РеєстрПравилВласника | None = None,
    заборонені_маркери: tuple[str, ...] | None = None,
) -> dict[str, Any]:
    """Контроль хімічної та регламентної сумісності бакової суміші (у мозку, не на сторінці!)."""
    маркери_імі = заборонені_маркери if заборонені_маркери is not None else _отримати_правила_захисту(реєстр_правил)["заборонені_маркери"]
    moa_up = {str(m).upper().replace(" ", ":") for m in moa_codes}
    ais_low = [str(a).lower() for a in ais]
    прапори: list[dict[str, Any]] = []
    статус = "ok"

    # 1. Закон Власника з brain_owner_rule (`ВЛ-ЗАХИСТ-ЗАБОРОНА-ІМІ`)
    for a in ais:
        if _чи_заборонено_власником(a, маркери_імі):
            статус = "блокуючий"
            прапори.append({
                "рівень": "блокуючий",
                "код": "OWNER_BAN_IMI",
                "rule_id": "ВЛ-ЗАХИСТ-ЗАБОРОНА-ІМІ",
                "текст": f"Закон Власника (ВЛ-ЗАХИСТ-ЗАБОРОНА-ІМІ): «{a}» заборонено!",
            })

    # 2. Антагонізм ACCase (HRAC:1) + Ауксин (HRAC:4)
    has_accase = any(m in ("HRAC:1", "1") for m in moa_up) or any(k in a for a in ais_low for k in ("флуазифоп", "хізалофоп", "клетодим", "пропахізафоп"))
    has_auxin = any(m in ("HRAC:4", "4") for m in moa_up) or any(k in a for a in ais_low for k in ("2,4-д", "дикамба", "амінопіралід", "флуроксипір", "галауксифен"))
    if has_accase and has_auxin:
        статус = "блокуючий"
        прапори.append({
            "рівень": "блокуючий",
            "код": "TANK_ANTAGONISM_ACCASE_AUXIN",
            "текст": "Антагонізм у баку: грамініцид ACCase (HRAC 1) + ауксин (HRAC 4) знижують дію по злаках на 25–35 %. Розділіть внесення на 5–7 днів.",
        })

    # 3. Лужний гідроліз піретроїдів (pH води > 7.2 або бакова суміш із Бором)
    has_pyr = any(any(m in a for m in _ПІРЕТРОЇДИ_МАРКЕРИ) for a in ais_low) or any(m == "IRAC:3A" for m in moa_up)
    if has_pyr and ((isinstance(water_ph, (int, float)) and water_ph > 7.2) or суміщено_з_бором):
        if статус != "блокуючий":
            статус = "попередження"
        прич = "лужна вода (pH > 7.2)" if (isinstance(water_ph, (int, float)) and water_ph > 7.2) else "суміщення з Бором (підлужує бак)"
        прапори.append({
            "рівень": "попередження",
            "код": "PYRETHROID_HYDROLYSIS",
            "текст": f"Ризик лужного гідролізу піретроїду ({прич}) — додайте кондиціонер/підкислювач води до pH 5,8–6,2.",
        })

    # 4. Безпека бджіл (нічне внесення 21:00–05:00)
    bee_night = has_pyr or any(m in _БДЖОЛОТОКСИЧНІ_MOA for m in moa_up)
    if bee_night:
        if статус == "ok" and ентомофільна_культура:
            статус = "попередження"
        прапори.append({
            "рівень": "попередження" if ентомофільна_культура else "інфо",
            "код": "BEE_NIGHT_SPRAY",
            "текст": "Нічне внесення (21:00–05:00): захист бджіл та запилювачів.",
        })

    # 5. Порядок змішування за формуляціями (ВГ/ЗП -> КС -> СЕ -> КЕ -> МД -> РК)
    forms = [str(f).upper() for f in (формуляції or []) if f]
    sorted_forms = sorted(forms, key=lambda f: _ПОРЯДОК_ФОРМУЛЯЦІЙ.get(f, 5))
    порядок = "Вода → " + " → ".join(sorted_forms) if sorted_forms else "Вода → препарат"

    return {
        "статус": статус,
        "нічне_внесення_бджоли": bee_night,
        "порядок_змішування": порядок,
        "прапори": прапори,
    }


def _підібрати_сумісні_заходи_шо(
    ризики_неба: list[dict[str, Any]],
    заблоковані_соло_moa: list[str],
    небо: dict[str, Any],
    *,
    заборонені_маркери: tuple[str, ...] | None = None,
) -> tuple[list[dict[str, Any]], int]:
    """Підбирає зареєстровані в БД заходи захисту під активні ШО з фільтрацією заблокованих соло-груп `HRAC/FRAC/IRAC`
    та виключенням заборонених правилом `ВЛ-ЗАХИСТ-ЗАБОРОНА-ІМІ` д.р."""
    маркери = заборонені_маркери if заборонені_маркери is not None else _отримати_правила_захисту()["заборонені_маркери"]
    blocked_set = {str(m).upper() for m in заблоковані_соло_moa}
    cards_by_id = {str(c.get("id")): c for c in (небо.get("sho_cards") or [])}
    заходи_програми: list[dict[str, Any]] = []
    відфільтровано_через_moa = 0

    for r in ризики_неба[:6]:
        cid = str(r.get("шо_ід") or "")
        card = cards_by_id.get(cid)
        if not card:
            continue
        заходи_к = card.get("заходи") if isinstance(card.get("заходи"), list) else []
        обраний_з: dict[str, Any] | None = None
        for z in заходи_к:
            if not isinstance(z, dict):
                continue
            if _чи_заборонено_власником(str(z.get("речовина") or ""), маркери):
                continue
            moas = [str(m).upper() for m in (z.get("moa_codes") or [])]
            if len(moas) == 1 and moas[0] in blocked_set:
                відфільтровано_через_moa += 1
                continue
            обраний_з = z
            break
        if обраний_з is None and заходи_к and isinstance(заходи_к[0], dict) and not _чи_заборонено_власником(str(заходи_к[0].get("речовина") or ""), маркери):
            обраний_з = {
                **заходи_к[0],
                "попередження_moa": "Потрібна бакова суміш з альтернативним MoA через історію резистентності поля",
            }
        if обраний_з:
            reg_clean = [
                p for p in (обраний_з.get("зареєстровані_препарати_бд") or [])
                if not _чи_заборонено_власником(str(p.get("назва") if isinstance(p, dict) else p), маркери)
            ]
            заходи_програми.append({
                "ціль_шо": r.get("назва"),
                "латина": r.get("латина"),
                "клас_ризику": r.get("клас_ризику"),
                "речовина_або_схема": обраний_з.get("речовина"),
                "moa_codes": обраний_з.get("moa_codes") or [],
                "зареєстровані_препарати_бд": reg_clean,
                "фаза": обраний_з.get("фаза") or r.get("фаза_контролю"),
                "джерело": обраний_з.get("джерело"),
            })
    return заходи_програми, відфільтровано_через_moa


def _зібрати_історію_шо_поля(memory: ПМ.FieldMemoryView, kwargs: dict[str, Any]) -> list[dict[str, Any]]:
    """Збирає ШО з історії поля (`kwargs['історія_шо']`, `biocenosis.sho_history` або атомів `protection.applications`/`operations.passes`)."""
    out: list[dict[str, Any]] = []
    if isinstance(kwargs.get("історія_шо"), list):
        for item in kwargs["історія_шо"]:
            if isinstance(item, dict) and (item.get("назва") or item.get("sho_id")):
                out.append(dict(item))
    if not out and hasattr(memory, "факт"):
        for atom_key in ("biocenosis.sho_history", "protection.applications", "operations.passes", "operations.journal"):
            at = memory.факт(atom_key)
            if at is None or not isinstance(at.value, list):
                continue
            for item in at.value:
                if not isinstance(item, dict):
                    continue
                if isinstance(item.get("записи_шо"), list):
                    for sub in item["записи_шо"]:
                        if isinstance(sub, dict) and (sub.get("назва") or sub.get("sho_id")):
                            out.append(dict(sub))
                elif item.get("назва") or item.get("sho_id"):
                    out.append(dict(item))
            if out:
                break
    return out


_ПРІОРИТЕТ_ДЖЕРЕЛ_ЗЗР = "BVL / JKI (Німеччина) → PPDB → EFSA / EPPO"


def _мітка_реєстрації_др(psp: dict[str, Any]) -> str:
    ua = str(psp.get("статус_україна") or "").strip().lower()
    eu = str(psp.get("статус_єс") or "").strip().lower()
    ua_txt = "UA: дозволено" if ua in ("registered", "approved", "allowed", "дозволено") else (f"UA: {ua}" if ua else "UA: н/д")
    if eu in ("approved_eu", "approved", "схвалено"):
        eu_txt = "EU: схвалено"
    elif eu in ("banned_eu", "not_approved", "заборонено", "не схвалено"):
        eu_txt = "EU: не схвалено"
    else:
        eu_txt = f"EU: {eu}" if eu else "EU: н/д"
    return f"{ua_txt} / {eu_txt}"


def _оцінити_легкість_ґрунту(memory: ПМ.FieldMemoryView) -> tuple[bool, str | None]:
    raw = memory.soil_raw_for_core or {}
    texts = [str(raw.get("текстура") or raw.get("texture_usda") or raw.get("грунт_текстура") or "")]
    for z in (memory.soil_zones or ()):
        if isinstance(z, dict):
            texts.append(str(z.get("текстура") or z.get("texture_usda") or ""))
    joined = " ".join(texts).lower()
    if any(w in joined for w in ("піс", "супіс", "легк", "sand")):
        return True, "текстура легка / супісок"
    clay = raw.get("clay_pct") or raw.get("глина_відс")
    if isinstance(clay, (int, float)) and float(clay) < 15.0:
        return True, f"глина {float(clay):.1f}% (<15%)"
    cec = raw.get("CEC") or raw.get("cec")
    if not isinstance(cec, (int, float)) and memory.soil_zones:
        vals = [float(z.get("CEC") or z.get("cec")) for z in memory.soil_zones if isinstance(z, dict) and isinstance(z.get("CEC") or z.get("cec"), (int, float))]
        if vals:
            cec = sum(vals) / len(vals)
    if isinstance(cec, (int, float)) and float(cec) < 12.0:
        return True, f"ЄКО {float(cec):.1f} мг-екв (<12)"
    return False, None


def _прометрин_критичний_для_поля(ais: list[str], passports: list[dict[str, Any]], ctx: dict[str, Any]) -> str | None:
    """Перевіряє закон Власника ЗЗР: прометрин залишається в схемах України, але блокується на легких ґрунтах із низьким ОР і вологою."""
    has_prometryn = any("прометрин" in str(a).lower() or "prometryn" in str(a).lower() for a in ais)
    has_mobile_triazine = has_prometryn or any(
        isinstance(p.get("koc"), (int, float)) and float(p["koc"]) < 180 and "тріазин" in str(p.get("хімічна_група") or "").lower()
        for p in passports
    )
    if not has_mobile_triazine:
        return None
    is_light, light_why = ctx.get("легкий_ґрунт"), ctx.get("легкий_ґрунт_причина")
    om = ctx.get("ор_відс")
    wet_risk = (ctx.get("сценарій_погоди") == "вологий") or (
        isinstance(ctx.get("опади_сівба_14д_мм"), (int, float)) and float(ctx["опади_сівба_14д_мм"]) >= 35.0
    )
    if is_light and isinstance(om, (int, float)) and float(om) < 2.0 and wet_risk:
        return (
            f"Паспорт д.р. ({_ПРІОРИТЕТ_ДЖЕРЕЛ_ЗЗР}): «прометрин» (DT50≈60 д., Koc≈400, UA: дозволено / EU: не схвалено) "
            f"відхилено саме на цьому полі — {light_why}, низький ОР={float(om):.1f}% (<2.0%) та високий ризик промивання у вологих умовах"
        )
    return None


class ЗахистРозвязувач(РБ.БазовийРозвязувач):
    назва_профілю = "захист_варіанти"
    етап_ід: КП.StageId = "захист"
    версія_правил = f"{ВЕРСІЯ_МОДУЛЯ}+{НР.ВЕРСІЯ_ДВИГУНА}"
    читаю_з = (
        "crop_plan",
        "canopy_and_sowing",
        "nitrogen_and_fertility",
        "residue_and_tillage_state",
        "phytosanitary_state",
    )
    публікую_в_контекст = ("phytosanitary_state", "operations_resources_money")

    def побудувати_контекст(
        self,
        memory: ПМ.FieldMemoryView,
        *,
        cross_ctx: КП.ПланКонтекстПоля | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        рік_плану = int(kwargs.get("target_season") or (cross_ctx.season if cross_ctx else int(memory.season) + 1))
        patch: dict[str, Any] = {}
        if cross_ctx and "захист" in cross_ctx.applied_patches:
            patch.update(cross_ctx.applied_patches["захист"])
        if isinstance(kwargs.get("constraint_patch"), dict):
            patch.update(kwargs["constraint_patch"])

        crop_coup = (cross_ctx.couplings.get("crop_plan").value if (cross_ctx and cross_ctx.couplings.get("crop_plan")) else None) or {}
        sow_coup = (cross_ctx.couplings.get("canopy_and_sowing").value if (cross_ctx and cross_ctx.couplings.get("canopy_and_sowing")) else None) or {}
        fert_coup = (cross_ctx.couplings.get("nitrogen_and_fertility").value if (cross_ctx and cross_ctx.couplings.get("nitrogen_and_fertility")) else None) or {}
        res_coup = (cross_ctx.couplings.get("residue_and_tillage_state").value if (cross_ctx and cross_ctx.couplings.get("residue_and_tillage_state")) else None) or {}
        phyto_coup = (cross_ctx.couplings.get("phytosanitary_state").value if (cross_ctx and cross_ctx.couplings.get("phytosanitary_state")) else None) or {}

        raw_crop_p = kwargs.get("культура") or crop_coup.get("crop_t") or sow_coup.get("crop")
        культура = str(raw_crop_p).strip() if raw_crop_p else None
        ост_рік = max(memory.crop_history) if memory.crop_history else None
        попередник = crop_coup.get("predecessor") or (memory.crop_history.get(ост_рік) if ост_рік is not None else None)
        сцен = str(kwargs.get("сценарій_погоди") or (cross_ctx.weather_scenario if cross_ctx else "нормальний"))
        журнал_ззр = kwargs.get("журнал_ззр") if kwargs.get("журнал_ззр") is not None else РВар._витягти_журнал_ззр(memory, рік_плану, культура)

        allowed_mfrs_raw = kwargs.get("allowed_manufacturers")
        allowed_mfrs = {str(x).strip().lower() for x in allowed_mfrs_raw if str(x).strip()} if isinstance(allowed_mfrs_raw, (list, set, tuple)) else None

        # Міст «Аналітика -> Захист» (`пакети_планування_8` або `cross_ctx.loss_remaining_by_id`)
        пакети_8 = kwargs.get("analysis_packets_8") or (getattr(cross_ctx, "analysis_packets_8", None) if cross_ctx else None) or {}
        втрати_містка = 0.0
        for p_item in (пакети_8.get("втрати_для_планування") or []):
            if not isinstance(p_item, dict):
                continue
            rcpt = str(p_item.get("одержувач") or "").lower()
            cause = str(p_item.get("причина") or "").lower()
            if "захист" in rcpt or any(w in cause for w in ("бур'ян", "хвороб", "шкідн", "післяді", "фітосан")):
                val = p_item.get("втрата_грн_га")
                if isinstance(val, (int, float)):
                    втрати_містка += float(val)
        if втрати_містка == 0.0 and cross_ctx and getattr(cross_ctx, "loss_remaining_by_id", None):
            for lid, lrec in cross_ctx.loss_remaining_by_id.items():
                if not isinstance(lrec, dict):
                    continue
                if lrec.get("етап_власник") == "захист" or str(lid).startswith("loss_prot"):
                    rem_v = lrec.get("залишок_грн_га") if lrec.get("залишок_грн_га") is not None else lrec.get("грн_га")
                    if isinstance(rem_v, (int, float)) and rem_v > 0:
                        втрати_містка += float(rem_v)

        реєстр_правил = kwargs.get("реєстр_правил") if isinstance(kwargs.get("реєстр_правил"), ПВ.РеєстрПравилВласника) else ПВ.РеєстрПравилВласника.завантажити_типові()
        правила_зах = реєстр_правил.правила_захисту()
        легк, легк_прич = _оцінити_легкість_ґрунту(memory)
        precip_at = memory.факт("weather.seedbed_14d_precip_mm") if hasattr(memory, "факт") else None
        precip_14 = kwargs.get("seedbed_14d_precip_mm")
        if precip_14 is None and precip_at is not None:
            precip_14 = precip_at.value

        return {
            "memory": memory,
            "cross_ctx": cross_ctx,
            "реєстр_правил": реєстр_правил,
            "правила_захисту": правила_зах,
            "рік_плану": рік_плану,
            "культура": культура,
            "попередник": попередник,
            "технологія_гібрида": str(kwargs.get("технологія_гібрида") or sow_coup.get("hybrid_tech") or "класичний").lower(),
            "сценарій_погоди": сцен,
            "журнал_ззр": журнал_ззр,
            "історія_шо": _зібрати_історію_шо_поля(memory, kwargs),
            "ph_ґрунту": kwargs.get("ph_ґрунту") if kwargs.get("ph_ґрунту") is not None else РВар._витягти_ph_поля(memory),
            "ор_відс": kwargs.get("ор_відс") if kwargs.get("ор_відс") is not None else РВар._витягти_ор_поля(memory),
            "легкий_ґрунт": легк,
            "легкий_ґрунт_причина": легк_прич,
            "опади_сівба_14д_мм": float(precip_14) if isinstance(precip_14, (int, float)) else None,
            "water_ph": float(kwargs["water_ph"]) if isinstance(kwargs.get("water_ph"), (int, float)) else None,
            "обробіток": kwargs.get("обробіток") or res_coup.get("tillage_system"),
            "crop_coup": crop_coup,
            "sow_coup": sow_coup,
            "fert_coup": fert_coup,
            "res_coup": res_coup,
            "phyto_coup": phyto_coup,
            "patch": patch,
            "farm_resources": list(kwargs.get("farm_resources") or []),
            "op_rates": list(kwargs.get("op_rates") or []),
            "farm_machines": list(kwargs.get("farm_machines") or []),
            "allowed_manufacturers": allowed_mfrs,
            "втрати_містка_грн_га": round(втрати_містка, 2),
        }

    def визначити_потреби(self, ctx: dict[str, Any]) -> list[dict[str, Any]]:
        к = ctx["культура"] or "не визначено"
        return [
            КР.потреба(
                ід="prot_program_moa_carryover",
                що=f"Побудувати 3 варіанти доказового захисту «{к}» ({ctx['рік_плану']}) із контролем післядії t±1, MoA, баку й Законів Власника",
                стан=КР.ОБҐРУНТОВАНО if ctx["культура"] else КР.НЕ_ОЦІНЕНО,
                підстава="Небо ШО (401 картка) + 1 097 д.р. + 4 376 препаратів + 16 правил HRAC/FRAC/IRAC + Закони Власника",
                джерела=["app/core/мозок/небо_ротації.py", "docs/product/теми/захист.md", "правила_резистентності.json"],
            )
        ]

    def перевірити_ворота(self, ctx: dict[str, Any], потреби: list[dict[str, Any]]) -> dict[str, Any]:
        if not ctx.get("культура"):
            return КР.ворота(
                КР.НЕ_ДОВЕДЕНО,
                "Культура плану не визначена — захист не підставляє культуру за замовчуванням",
                "захист_варіанти",
            )
        небо = НР.завантажити_небо()
        післядія = НР.оцінити_післядію_фізико_хімічно(
            культура=ctx["культура"],
            рік_плану=ctx["рік_плану"],
            журнал_ззр=ctx["журнал_ззр"],
            ph_ґрунту=ctx["ph_ґрунту"],
            ор_відс=ctx["ор_відс"],
            обробіток=ctx["обробіток"],
            сценарій_погоди=ctx["сценарій_погоди"],
            опади_після_внесення_мм=None,
            небо=небо,
        )
        ctx["_попередня_післядія"] = післядія
        if післядія["вердикт_воріт"] == "ЗАБОРОНЕНО":
            причини = "; ".join(p.get("назва", "") for p in (післядія.get("події_ризику") or [])[:2])
            return КР.ворота(
                КР.НЕПРИДАТНО,
                f"Фізико-хімічна післядія ЗЗР ЗАБОРОНЯЄ сівбу «{ctx['культура']}»: {причини}",
                "небо_ротації:фізика_післядії",
            )
        if _нормалізувати_культуру_ключа(ctx["культура"]) is None:
            return КР.ворота(
                КР.НЕ_ДОВЕДЕНО,
                f"Немає затвердженої базової схеми захисту для культури «{ctx['культура']}» — кукурудзяні чи чужі гербіциди не підставляються (W0 P0-1)",
                "захист_варіанти:схема_культури",
            )
        return КР.ворота(
            КР.ДОПУСТИМО,
            f"Ворота післядії пройдено ({післядія['вердикт_воріт']})",
            "небо_ротації:фізика_післядії",
        )

    def _побудувати_варіант_пресета(
        self,
        *,
        preset_key: str,
        preset_label: str,
        ctx: dict[str, Any],
        небо: dict[str, Any],
        небо_оц: dict[str, Any],
        потреби: list[dict[str, Any]],
        ворота: dict[str, Any],
        сигнали: list[КП.СигналПерегляду],
        заходи_неба: list[dict[str, Any]],
        відфільтровано_moa: int,
        наст_культура: str | None,
        spray_rate_ha: float | None,
    ) -> dict[str, Any]:
        к = ctx["культура"]
        crop_key = _нормалізувати_культуру_ключа(к)
        схеми_к = _СХЕМИ_КУЛЬТУР.get(crop_key) if crop_key else {}
        ентомофільна = any(w in к.lower() for w in ("ріпак", "соняшник", "соя", "горох"))
        fert_c = ctx["fert_coup"]
        has_foliar_s3 = bool(fert_c.get("has_foliar") or fert_c.get("foliar_operations") or ("соняш" in к.lower()) or ("кукурудз" in к.lower()))
        суміщено_з_бором = "соняш" in к.lower() and has_foliar_s3
        сцен = ctx["сценарій_погоди"]
        п_зах = ctx["правила_захисту"]
        маркери_імі: tuple[str, ...] = п_зах["заборонені_маркери"]
        sdhi_max = int(п_зах["sdhi_макс_сезон"])
        sunflower_soil_req = bool(п_зах["соняшник_ґрунтовий_обов_язковий"])
        wheat_t1_always_base = bool(п_зах["пшениця_t1_завжди_база"])
        wheat_t2_normal = bool(п_зах["пшениця_t2_план_нормальний_рік"])
        hrac_mod_from = int(п_зах["hrac_помірний_від"])
        hrac_high_from = int(п_зах["hrac_високий_від"])

        заходи_5: list[dict[str, Any]] = []
        усі_ais: list[str] = []
        усі_moas: list[str] = []
        sdhi_cnt = 0
        max_phi = 0
        base_prices: list[float] = []
        res_prices: list[float] = []
        unpriced_base = False
        unpriced_res = False
        перевірки_системи: list[dict[str, Any]] = []
        блокуючі_правила: list[str] = []
        попередження_правила: list[str] = []
        відхилені_схеми_паспортом: list[dict[str, Any]] = []
        моа_лічильник: dict[str, int] = {}
        patch = ctx.get("patch") or {}

        for tpl in СТОКОВІ_ЗАХОДИ_5:
            pid = tpl["id"]
            cands = list(схеми_к.get(pid) or [])
            chosen = next((c for c in cands if c.get("tier") == preset_key), None)
            if chosen is None and cands and preset_key != "економ":
                chosen = cands[0]

            # W13 КК-1: для проса/вівса/гречки при пізньому сіві обираємо фальшиве ложе (гліфосат)
            sow_c_now = ctx.get("sow_coup") or {}
            if pid == "p1" and cands:
                if sow_c_now.get("sow_strategy") == "late_sow_stale_seedbed" or patch.get("sow_strategy") == "late_sow_stale_seedbed":
                    stale_c = next((c for c in cands if c.get("stale_seedbed")), None)
                    if stale_c is not None:
                        chosen = stale_c
                elif patch.get("require_autumn_hrac15") or patch.get("force_herbicide_moa_rotation"):
                    h15_c = next((c for c in cands if c.get("grass_target")), None)
                    if h15_c is not None:
                        chosen = h15_c

            # Оживлення constraint_patch (`avoid_persistent_carryover_ai`, `require_multi_moa_mix`)
            if cands and patch.get("avoid_persistent_carryover_ai"):
                safe_no_pers = []
                for cand in cands:
                    c_ais = [a for a in (cand.get("ais") or []) if not _чи_заборонено_власником(a, маркери_імі)]
                    c_psps = [_паспорт_др(a, небо) for a in c_ais]
                    c_dt50 = max((float(p.get("dt50_днів") or 0.0) for p in c_psps), default=0.0)
                    c_fwd = перевірити_післядію_вперед(c_ais, наст_культура, небо, сценарій_погоди=сцен, ph_ґрунту=ctx["ph_ґрунту"])
                    if c_dt50 < 45.0 and c_fwd.get("вердикт") == "ДОЗВОЛЕНО":
                        safe_no_pers.append(cand)
                if safe_no_pers and chosen not in safe_no_pers:
                    chosen = next((c for c in safe_no_pers if c.get("tier") == preset_key), safe_no_pers[0])
                cands = safe_no_pers or cands

            if cands and patch.get("require_multi_moa_mix"):
                multi_cands = [c for c in cands if len(c.get("ais") or []) >= 2]
                if multi_cands and chosen not in multi_cands:
                    chosen = next((c for c in multi_cands if c.get("tier") == preset_key), multi_cands[0])

            if chosen is None:
                заходи_5.append({
                    **tpl,
                    "режим": "резерв",
                    "препарати": [],
                    "діючі_речовини": [],
                    "вартість_грн_га": None,
                    "статус_ціни": "порожньо",
                })
                continue

            ais = [a for a in (chosen.get("ais") or []) if not _чи_заборонено_власником(a, маркери_імі)]
            # W13: жорстка перевірка фітотоксичності, антидоту (сорго + S-метолахлор) і сортової толерантності (КК-4)
            phyto_chk = ПК.перевірити_фітотоксичність_культури(
                к,
                ais,
                seed_safener=(ctx.get("sow_coup") or {}).get("seed_safener") or patch.get("seed_safener"),
                variety_trait=(ctx.get("sow_coup") or {}).get("variety_tolerance_checked") or patch.get("variety_trait"),
            )
            if phyto_chk["заблоковано"]:
                alt_safe_phyto = None
                for cand in cands:
                    if cand.get("id") == chosen.get("id"):
                        continue
                    c_ais_p = [a for a in (cand.get("ais") or []) if not _чи_заборонено_власником(a, маркери_імі)]
                    if not ПК.перевірити_фітотоксичність_культури(
                        к,
                        c_ais_p,
                        seed_safener=(ctx.get("sow_coup") or {}).get("seed_safener") or patch.get("seed_safener"),
                        variety_trait=(ctx.get("sow_coup") or {}).get("variety_tolerance_checked") or patch.get("variety_trait"),
                    )["заблоковано"]:
                        alt_safe_phyto = cand
                        break
                блокуючі_правила.extend(phyto_chk["причини_блокування"])
                if alt_safe_phyto is not None:
                    chosen = alt_safe_phyto
                    ais = [a for a in (chosen.get("ais") or []) if not _чи_заборонено_власником(a, маркери_імі)]
                else:
                    ais = []
            for need_var in phyto_chk["потрібен_сорт"]:
                попередження_правила.append(
                    f"Сортова умова для «{need_var['ai']}» на «{к}»: потрібен {need_var['requirement']}."
                )
            passports = [_паспорт_др(a, небо) for a in ais]

            # Попольова паспортна перевірка ґрунтової схеми (`прометрин` на легкому ґрунті з низьким ОР + вологою)
            if pid == "p1":
                prom_why = _прометрин_критичний_для_поля(ais, passports, ctx)
                if prom_why:
                    alt_safe = None
                    for cand in cands:
                        if cand.get("id") == chosen.get("id"):
                            continue
                        c_ais = [a for a in (cand.get("ais") or []) if not _чи_заборонено_власником(a, маркери_імі)]
                        c_psps = [_паспорт_др(a, небо) for a in c_ais]
                        if _прометрин_критичний_для_поля(c_ais, c_psps, ctx) is None:
                            alt_safe = cand
                            break
                    відхилені_схеми_паспортом.append({
                        "захід_ід": pid,
                        "відхилена_схема_ід": chosen.get("id"),
                        "д_р": ais,
                        "причина": prom_why,
                        "замінено_на": alt_safe.get("id") if alt_safe else None,
                    })
                    if alt_safe is not None:
                        попередження_правила.append(prom_why + f" → автоматично замінено на «{alt_safe.get('id')}».")
                        chosen = alt_safe
                        ais = [a for a in (chosen.get("ais") or []) if not _чи_заборонено_власником(a, маркери_імі)]
                        passports = [_паспорт_др(a, небо) for a in ais]
                    else:
                        блокуючі_правила.append(prom_why + " — безпечного замінника в базовій схемі немає.")

            moas: list[str] = []
            for psp in passports:
                for m in (psp.get("moa_codes") or []):
                    ms = str(m).upper()
                    if ms not in moas:
                        moas.append(ms)

            mode = str(chosen.get("mode") or ("reserve" if pid in ("p4", "p5") and crop_key != "пшениця" else "base"))
            if pid == "p1" and chosen.get("stale_seedbed") and ((ctx.get("sow_coup") or {}).get("sow_strategy") == "late_sow_stale_seedbed" or patch.get("sow_strategy") == "late_sow_stale_seedbed"):
                mode = "base"
            if pid == "p1" and chosen.get("grass_target") and (patch.get("require_autumn_hrac15") or patch.get("force_herbicide_moa_rotation")):
                mode = "base"
            if patch.get("conditional_threshold_mode") and pid in ("p3", "p4"):
                mode = "reserve"
            # W14 КК-8: споживач `require_t3_head_fungicide` (після кукурудзи/зернових без оранки)
            if pid == "p4" and patch.get("require_t3_head_fungicide") and crop_key in ("пшениця", "ячмінь", "жито"):
                mode = "base"
            # Закон Власника `ВЛ-ЗАХИСТ-ПШЕНИЦЯ-T1-БАЗА` (не перекривається пороговим режимом!)
            if crop_key == "пшениця":
                if pid == "p3":
                    mode = "base" if wheat_t1_always_base else ("reserve" if preset_key == "економ" else mode)
                elif pid == "p4" and not wheat_t2_normal:
                    mode = "reserve"
            is_reserve = mode == "reserve"
            active_now = (not is_reserve) or (сцен == "вологий")

            # Закон Власника `ВЛ-ЗАХИСТ-SDHI-МАКС-СЕЗОН`: обмеження кількості обробок SDHI за сезон
            if _чи_sdhi(ais, moas):
                if sdhi_cnt >= sdhi_max:
                    alt_no_sdhi = next((c for c in cands if not _чи_sdhi(c.get("ais") or [], [])), None)
                    if alt_no_sdhi is not None:
                        chosen = alt_no_sdhi
                        ais = [a for a in (chosen.get("ais") or []) if not _чи_заборонено_власником(a, маркери_імі)]
                        passports = [_паспорт_др(a, небо) for a in ais]
                        moas = sorted({str(m).upper() for psp in passports for m in (psp.get("moa_codes") or [])})
                    else:
                        sdhi_cnt += 1
                        блокуючі_правила.append(f"ВЛ-ЗАХИСТ-SDHI-МАКС-СЕЗОН: SDHI > {sdhi_max} за сезон у заході «{tpl['title']}»")
                if _чи_sdhi(ais, moas):
                    sdhi_cnt += 1

            # Перевірка післядії вперед (t+1)
            carry_fwd = перевірити_післядію_вперед(
                ais, наст_культура, небо, сценарій_погоди=сцен, ph_ґрунту=ctx["ph_ґрунту"],
            )
            if carry_fwd["вердикт"] == "ЗАБОРОНЕНО":
                блокуючі_правила.append(f"Післядія t+1 ({наст_культура}) у «{tpl['title']}»: {carry_fwd['події'][0]['пояснення']}")
            elif carry_fwd["вердикт"] == "УМОВНО":
                попередження_правила.append(carry_fwd["події"][0]["пояснення"])

            # Запобіжник ґрунтових гербіцидів за ОР % та Koc
            om_warn = None
            if pid == "p1" and isinstance(ctx["ор_відс"], (int, float)) and ctx["ор_відс"] < 2.2:
                for psp in passports:
                    koc = psp.get("koc")
                    if isinstance(koc, (int, float)) and koc < 180:
                        om_warn = f"Низький ОР ({ctx['ор_відс']:.1f}%) + Koc={koc:g} ({psp.get('назва')}): ризик промивання при зливі — знизити норму або замінити."
                        попередження_правила.append(om_warn)

            # Перевірка бакової суміші та суміщення з Кроком 3 Живлення
            merged_foliar = bool(chosen.get("foliar_compatible") and has_foliar_s3)
            tank = перевірити_бакову_суміш(
                ais, moas,
                формуляції=[str(chosen.get("form") or "КС")],
                water_ph=ctx["water_ph"],
                суміщено_з_бором=merged_foliar and суміщено_з_бором,
                ентомофільна_культура=ентомофільна,
                заборонені_маркери=маркери_імі,
            )
            if tank["статус"] == "блокуючий":
                for fl in tank["прапори"]:
                    if fl["рівень"] == "блокуючий":
                        блокуючі_правила.append(fl["текст"])
            elif tank["статус"] == "попередження":
                for fl in tank["прапори"]:
                    if fl["рівень"] == "попередження":
                        попередження_правила.append(fl["текст"])

            # Підбір реальних зареєстрованих препаратів БД
            reg_prods = _знайти_препарати_для_др(
                ais, небо,
                allowed_manufacturers=ctx["allowed_manufacturers"],
                farm_resources=ctx["farm_resources"],
                заборонені_маркери=маркери_імі,
            )
            top_prod = reg_prods[0] if reg_prods else None
            rate_val = float(chosen.get("rate") or 0.0)
            phi_val = int(chosen.get("phi") or 0)
            if active_now and phi_val > max_phi:
                max_phi = phi_val

            # Чесний розрахунок ціни ЛИШЕ з farm_resources (жодних вигаданих чисел і подвійного множення!)
            pass_cost_uah: float | None = 0.0 if merged_foliar else spray_rate_ha
            op_total_uah: float | None = None
            if top_prod and isinstance(top_prod.get("ціна_господарства"), (int, float)):
                raw_pr = float(top_prod["ціна_господарства"])
                if top_prod.get("ціна_за_га"):
                    chem_cost = raw_pr
                else:
                    pr_u = str(top_prod.get("одиниця_ціни") or "").lower()
                    rate_u = str(chosen.get("unit") or "").lower()
                    if pr_u in ("т", "t", "тонна") and "кг" in rate_u:
                        chem_cost = (raw_pr / 1000.0) * rate_val
                    else:
                        chem_cost = raw_pr * rate_val
                op_total_uah = round(chem_cost + float(pass_cost_uah or 0.0), 2)

            if is_reserve:
                if op_total_uah is not None:
                    res_prices.append(op_total_uah)
                else:
                    unpriced_res = True
            else:
                if op_total_uah is not None:
                    base_prices.append(op_total_uah)
                else:
                    unpriced_base = True

            if active_now:
                усі_ais.extend(ais)
                усі_moas.extend(moas)
                for m in moas:
                    моа_лічильник[m] = моа_лічильник.get(m, 0) + 1

            заходи_5.append({
                **tpl,
                "схема_ід": chosen.get("id"),
                "режим": "резерв" if is_reserve else "база",
                "активно_у_сценарії": active_now,
                "підстава_потреби": (
                    "підтверджено_даними_поля"
                    if any(x for x in (ctx.get("phyto_coup") or {}).get("execution_insights") or [])
                    else "типова_схема_культури_без_обстеження_поля"
                ),
                "потребує_підтвердження_обстеженням": not bool((ctx.get("phyto_coup") or {}).get("execution_insights")),
                "діючі_речовини": [
                    {
                        "назва": a,
                        "dt50_днів": psp.get("dt50_днів"),
                        "koc": psp.get("koc"),
                        "moa_codes": psp.get("moa_codes") or [],
                        "статус_україна": psp.get("статус_україна"),
                        "статус_єс": psp.get("статус_єс"),
                        "реєстрація_мітка": _мітка_реєстрації_др(psp),
                        "пріоритет_джерел": _ПРІОРИТЕТ_ДЖЕРЕЛ_ЗЗР,
                    }
                    for a, psp in zip(ais, passports)
                ],
                "норма": rate_val,
                "одиниця": chosen.get("unit") or "л/га",
                "формуляція": chosen.get("form") or "КС",
                "phi_днів": phi_val,
                "суміщено_з_живленням": merged_foliar,
                "вартість_проходу_грн_га": pass_cost_uah,
                "препарати": reg_prods[:5],
                "обраний_препарат": top_prod,
                "вартість_грн_га": op_total_uah,
                "післядія_вперед": carry_fwd,
                "запобіжник_ор": om_warn,
                "бакова_суміш": tank,
                "альтернативи": [
                    {"схема_ід": alt.get("id"), "tier": alt.get("tier"), "ais": alt.get("ais"), "норма": alt.get("rate"), "одиниця": alt.get("unit")}
                    for alt in cands if alt.get("id") != chosen.get("id")
                ],
            })

        # Закон Власника `ВЛ-ЗАХИСТ-СОНЯШНИК-ҐРУНТОВИЙ`: класичний соняшник = ґрунтовий обов'язковий
        if sunflower_soil_req and crop_key == "соняшник" and "класич" in ctx["технологія_гібрида"]:
            p1_row = next((z for z in заходи_5 if z["id"] == "p1"), None)
            if not p1_row or not p1_row.get("діючі_речовини"):
                блокуючі_правила.append("Закон Власника (ВЛ-ЗАХИСТ-СОНЯШНИК-ҐРУНТОВИЙ): на класичному соняшнику ґрунтовий гербіцид обов'язковий!")

        # Закон Власника `ВЛ-ЗАХИСТ-ПШЕНИЦЯ-T1-БАЗА`: на озимій пшениці T1 обов'язковий у базі
        if wheat_t1_always_base and crop_key == "пшениця":
            p3_row = next((z for z in заходи_5 if z["id"] == "p3"), None)
            if not p3_row or not p3_row.get("діючі_речовини") or p3_row.get("режим") != "база":
                блокуючі_правила.append("Закон Власника (ВЛ-ЗАХИСТ-ПШЕНИЦЯ-T1-БАЗА): на пшениці фунгіцид T1 обов'язковий у базовому плані!")

        # Закон Власника `ВЛ-ЗАХИСТ-HRAC-ПОВТОРИ-СЕЗОН`: пороги повторів однієї групи MoA (HRAC 2025)
        moa_pen = 0
        for m, cnt in моа_лічильник.items():
            if cnt >= hrac_high_from:
                moa_pen += 28
                блокуючі_правила.append(f"HRAC/FRAC/IRAC (ВЛ-ЗАХИСТ-HRAC-ПОВТОРИ-СЕЗОН): критичний повтор {m} ({cnt}× ≥ {hrac_high_from}× за сезон)")
            elif cnt >= hrac_mod_from:
                moa_pen += 10
                попередження_правила.append(f"HRAC/FRAC/IRAC (ВЛ-ЗАХИСТ-HRAC-ПОВТОРИ-СЕЗОН): помірний повтор {m} ({cnt}× за сезон)")

        # Підсумок вартості: НІКОЛИ не вигадуємо!
        prot_cost_base: float | None = round(sum(base_prices), 2) if (base_prices and not unpriced_base) else None
        prot_cost_cond: float | None = round(sum(res_prices), 2) if (res_prices and not unpriced_res) else None
        if prot_cost_base is not None:
            prot_price_status = "повна"
        elif base_prices or res_prices:
            prot_price_status = "часткова (бракує цін ЗЗР)"
        else:
            prot_price_status = "ціна не вказана"

        # Матриця покриття ШО поля (об'єднані ШО з історії + Небо ШО)
        sho_targets = list(ctx["історія_шо"])
        seen_sho = {str(s.get("назва") or "").lower() for s in sho_targets}
        for r in (небо_оц.get("ризики") or [])[:6]:
            nm = str(r.get("назва") or "")
            if nm and nm.lower() not in seen_sho:
                r_vis = str(r.get("вісь") or "").lower()
                r_tip = r.get("тип")
                if not r_tip:
                    if any(w in r_vis for w in ("бур", "падалиц", "паразит")):
                        r_tip = "бур'ян"
                    elif any(w in r_vis for w in ("шкідник", "переносник", "нематод")):
                        r_tip = "шкідник"
                    else:
                        r_tip = "хвороба"
                sho_targets.append({
                    "sho_id": r.get("id") or r.get("шо_ід"),
                    "назва": nm,
                    "латина": r.get("латина"),
                    "тип": r_tip,
                    "тиск": r.get("клас_ризику") or r.get("рівень") or "середній",
                    "джерело": "небо_шо",
                })
                seen_sho.add(nm.lower())

        # Матриця протруйників (`пари_протруйників`) для ґрунтових шкідників і хвороб сходів
        протруйник_матриця = ЗП.підібрати_протруйник_з_матриці(
            к, sho_targets, заборонені_маркери=маркери_імі, небо=небо,
        )
        sow_seed_ais = [str(a) for a in ((ctx.get("sow_coup") or {}).get("seed_treatment_ais") or []) if a]
        if sow_seed_ais:
            протруйник_активний_др = sow_seed_ais
            протруйник_джерело = "S2_посів"
        elif ((ctx.get("sow_coup") or {}).get("seed_treatment") or preset_key != "економ") and протруйник_матриця.get("статус") == "підібрано":
            протруйник_активний_др = list(протруйник_матриця.get("рекомендовані_др") or [])
            протруйник_джерело = "матриця_протруйників"
        else:
            протруйник_активний_др = []
            протруйник_джерело = None

        покриття_рез = ЗП.оцінити_покриття_програми(
            к, заходи_5, sho_targets, протруйник_др=протруйник_активний_др, небо=небо,
        )
        покриття_шо = покриття_рез["покриття_шо"]
        avg_cov_pct: int | None = покриття_рез["середнє_покриття_шо_відс"]
        avg_cov_txt = f"{avg_cov_pct}%" if avg_cov_pct is not None else "невідомо"

        # Багатоцільовий set-cover («павутина ЗЗР») за авторитетною матрицею ефективності
        павутина_за_класами: dict[str, Any] = {}
        унікальні_moa_павутини: set[str] = set()
        for кл_п in ("гербіцид", "фунгіцид", "інсектицид"):
            є_цілі = any(ЗП._клас_обробки_для_типу(s.get("тип")) == кл_п for s in sho_targets)
            if not є_цілі:
                continue
            пв_кл = ЗП.підібрати_павутину_захисту(
                к,
                sho_targets,
                клас_обробки=кл_п,
                заблоковані_соло_moa=list((небо_оц.get("резистентність") or {}).get("заборонити_соло_групи") or []),
                заборонені_маркери=маркери_імі,
                sdhi_ліміт=sdhi_max,
                небо=небо,
                макс_проходів=2,
            )
            павутина_за_класами[кл_п] = пв_кл
            унікальні_moa_павутини.update(пв_кл.get("унікальні_moa") or [])

        павутина_ззр = {
            "версія": ЗП.ВЕРСІЯ_МОДУЛЯ,
            "культура_матриці": покриття_рез.get("культура_матриці"),
            "підтверджено_матрицею": покриття_рез.get("кількість_підтверджено_матрицею", 0),
            "підтверджено_протруйником": покриття_рез.get("кількість_підтверджено_протруйником", 0),
            "невідомо_в_матриці": покриття_рез.get("кількість_невідомо", 0),
            "дір_покриття": покриття_рез.get("кількість_дір", 0),
            "суперечностей_джерел": покриття_рез.get("кількість_суперечностей", 0),
            "протруйник_джерело": протруйник_джерело,
            "протруйник_матриця": протруйник_матриця,
            "унікальні_moa": sorted(унікальні_moa_павутини),
            "set_cover": павутина_за_класами,
        }

        # Міст «Аналітика -> Захист» (не додається до маржі!)
        закрито_втрат_містка = (
            round(ctx["втрати_містка_грн_га"] * (avg_cov_pct / 100.0), 2)
            if (ctx["втрати_містка_грн_га"] > 0 and avg_cov_pct is not None)
            else 0.0
        )

        # Подвійні радари (Контракт v5) + 6-вісьовий UI-радар (0–100)
        післядія = небо_оц["післядія"]
        резист = небо_оц["резистентність"]
        заблок_moa = list(резист.get("заборонити_соло_групи") or [])
        raw_peak_sho = max(
            (
                float(небо_оц["радар"][ax])
                for ax in (
                    "ґрунтові_хвороби", "рештково_стерньові", "повітряні_регіональні",
                    "вірусні_з_переносниками", "нематоди", "ґрунтові_шкідники",
                    "решткові_шкідники", "мігруючі_шкідники", "буряни", "паразитичні_і_падалиця",
                )
            ),
            default=0.25,
        )
        sow_c_eff = ctx.get("sow_coup") or {}
        has_gen_trait = bool(sow_c_eff.get("genetic_traits"))
        has_seed_trt_eff = bool(sow_c_eff.get("seed_treatment"))
        genetic_bonus = (0.12 if has_gen_trait else 0.0) + (0.06 if has_seed_trt_eff else 0.0)
        залишковий_шо = round(max(0.08, raw_peak_sho * (1.0 - min(0.60, (avg_cov_pct or 0) / 160.0)) - genetic_bonus), 3)
        moa_press = float(резист["ризик_бал"]) if резист["статус"] == "known" else None
        carry_risk = 0.90 if (післядія["вердикт_воріт"] == "ЗАБОРОНЕНО" or any("Післядія t+1" in b for b in блокуючі_правила)) else (0.52 if післядія["вердикт_воріт"] == "УМОВНО" else 0.16)
        phyto_risk = 0.80 if блокуючі_правила else (0.36 if попередження_правила else 0.14)
        wx_risk = 0.40 if сцен == "вологий" else (0.30 if сцен == "сухий" else 0.18)
        bee_risk = 0.28 if ентомофільна else 0.12

        радар_1 = РЕ.побудувати_радар_ризиків(
            "захист",
            {
                "залишковий_ризик_шо": {"значення": залишковий_шо, "статус": "known", "драйвери": [z["ціль_шо"] for z in заходи_неба[:3]]},
                "тиск_резистентності_moa": {"значення": moa_press, "статус": "known" if moa_press is not None else "unknown", "драйвери": заблок_moa[:4]},
                "післядія_на_наступні_культури": {"значення": carry_risk, "статус": "known", "драйвери": [f"ворота: {післядія['вердикт_воріт']}", f"t+1: {наст_культура or 'не вказано'}"]},
                "фітотоксичність_і_сумісність": {"значення": phyto_risk, "статус": "known"},
                "погодний_ризик_вікна": {"значення": wx_risk, "статус": "known", "драйвери": [f"сценарій: {сцен}"]},
                "регламент_і_бджоли": {"значення": bee_risk, "статус": "known", "драйвери": ["нічне внесення 21:00–05:00"] if bee_risk > 0.2 else []},
            },
        )

        радар_2 = РЕ.побудувати_радар_цінності(
            "захист",
            {
                "агрономічна_відповідність_полю": {"значення": 0.15 if ворота["стан"] == КР.НЕПРИДАТНО else round(1.0 - залишковий_шо * 0.72, 3), "статус": "known"},
                "економічна_ефективність_маржа": {
                    "значення": round(max(0.20, 0.88 - (prot_cost_base / 12000.0)), 3) if prot_cost_base is not None else None,
                    "статус": "known" if prot_cost_base is not None else "unknown",
                },
                "стійкість_у_3_погодах": {"значення": round(1.0 - wx_risk * 0.72, 3), "статус": "known"},
                "спадкова_користь_t3": {"значення": 0.84 if not заблок_moa else 0.58, "статус": "partial", "шкала": "умовна_технічна"},
                "технологічна_здійсненність": {"значення": 0.12 if ворота["стан"] == КР.НЕПРИДАТНО else 0.86, "статус": "partial", "шкала": "умовна_технічна"},
                "узгодженість_із_пайплайном": {"значення": 0.18 if ворота["стан"] == КР.НЕПРИДАТНО else (0.58 if сигнали else 0.90), "статус": "partial", "шкала": "умовна_технічна"},
                "доказовість_опори": {"значення": небо_оц["упевненість_частка"], "статус": "known"},
            },
        )

        радар_ui_6 = {
            "контроль_шо": avg_cov_pct,
            "економіка": max(25, min(98, round(112 - prot_cost_base / 95.0))) if prot_cost_base is not None else None,
            "безпека_t1": round((1.0 - carry_risk) * 100),
            "антирезистентність": max(18, min(98, 96 - moa_pen - (40 if sdhi_cnt > sdhi_max else 0))),
            "бак_і_мякість": round((1.0 - phyto_risk) * 100),
            "погодостійкість": round((1.0 - wx_risk * 0.65) * 100),
        }
        відомі_осі = [v for v in радар_ui_6.values() if isinstance(v, (int, float))]
        загальний_бал_радара = round(sum(відомі_осі) / len(відомі_осі)) if відомі_осі else 0

        # Задачі спостереження для модуля «Виконання» (без зайвих блоків у Закупівлі)
        інсайти_виконання = [
            {
                "захід_ід": z["id"],
                "фаза": z["bbch"],
                "умова": f"Перевірити поріг у «{z['title']}» ({z['bbch']}) перед запуском резервного внесення",
                "діючі_речовини": [d["назва"] for d in (z.get("діючі_речовини") or [])],
            }
            for z in заходи_5
            if z.get("режим") == "резерв" and z.get("діючі_речовини")
        ]

        рішення_етапу = {
            "культура": к,
            "пресет": preset_key,
            "наступна_культура": наст_культура,
            "вердикт_післядії": післядія["вердикт_воріт"],
            "заблоковані_соло_moa": заблок_moa,
            "відфільтровано_соло_moa_кандидатів": відфільтровано_moa,
            "заходи_програми": заходи_неба,
            "заходи_5": заходи_5,
            "покриття_шо": покриття_шо,
            "середнє_покриття_шо_відс": avg_cov_pct,
            "павутина_ззр": павутина_ззр,
            "радар_6_осей": радар_ui_6,
            "бал_радара": загальний_бал_радара,
            "sdhi_внесень": sdhi_cnt,
            "sdhi_макс_сезон": sdhi_max,
            "застосовані_правила_власника": п_зах["rule_ids"],
            "phi_макс_днів": max_phi,
            "блокуючі_правила": блокуючі_правила,
            "попередження_правила": попередження_правила,
            "відхилені_схеми_паспортом": відхилені_схеми_паспортом,
            "пріоритет_джерел_ззр": _ПРІОРИТЕТ_ДЖЕРЕЛ_ЗЗР,
            "інсайти_для_виконання": інсайти_виконання,
            "захист_бджіл": (
                {
                    "медонос": True,
                    "заборона_піретроїдів_у_цвітіння": True,
                    "правило": "Усі інсектицидні обробки винести суворо до початку цвітіння або проводити нетоксичними засобами у вечірній час після льоту бджіл.",
                }
                if ПК.профіль_культури(к).get("медонос_цвітіння")
                else None
            ),
            "регулятор_росту_та_хвороби": (
                "високий_азот_потрібен_ретардант_і_фунгіцид_проти_борошнистої_роси"
                if (patch.get("require_pgr_and_mildew_shield") or (ctx.get("fert_coup") or {}).get("high_n_lodging_risk"))
                else ("низький_азот_ретардант_знято" if (ctx.get("fert_coup") or {}).get("low_n_drop_pgr") else None)
            ),
            "вимога_фунгіциду_по_колосу": bool(patch.get("require_t3_head_fungicide")),
            "втрати_містка_грн_га": ctx["втрати_містка_грн_га"],
            "закрито_втрат_містка_грн_га": закрито_втрат_містка,
            "базова_вартість_грн_га": prot_cost_base,
            "умовна_вартість_грн_га": prot_cost_cond,
            "статус_ціни": prot_price_status,
        }

        перевірки_системи.append(
            КР.перевірка(
                "потреба",
                "Фізико-хімічна післядія (t±1), антирезистентне сито MoA та Закони Власника",
                КР.ПІДТВЕРДЖЕНО if (ворота["стан"] == КР.НЕПРИДАТНО or блокуючі_правила) else КР.НЕ_ВИЯВЛЕНО,
                рівень="високий" if (ворота["стан"] == КР.НЕПРИДАТНО or блокуючі_правила) else None,
                підстава=f"Ворота: {післядія['вердикт_воріт']}; SDHI: {sdhi_cnt}/{sdhi_max}; блоків: {len(блокуючі_правила)}; покриття ШО: {avg_cov_txt}",
                джерело="app/core/мозок/захист_варіанти.py + захист_павутина.py + правила_власника.json + небо_ротації.py",
            )
        )

        вар = КР.варіант(
            ід=f"prot_{preset_key}_{к}_{сцен}_{len([z for z in заходи_5 if z.get('діючі_речовини')])}ops",
            назва=f"{preset_label} · Захист «{к}» ({avg_cov_txt} покриття ШО, SDHI {sdhi_cnt}/{sdhi_max})",
            логіка=f"Післядія: {післядія['вердикт_воріт']}; відсіяно MoA: {відфільтровано_moa}; ціна: {prot_price_status}",
            дії=[{"тип": "захист", **z} for z in заходи_неба] or [{"тип": "захист", "ціль_шо": "базовий гербіцидний контроль", "культура": к}],
            потреби=потреби,
            перевірки=перевірки_системи,
            гроші_=КР.гроші(
                базова=float(prot_cost_base) if prot_cost_base is not None else 0.0,
                можлива=float(prot_cost_cond) if prot_cost_cond is not None else (float(prot_cost_base) if prot_cost_base is not None else 0.0),
                без_ціни=(
                    ("ціни базового захисту не вказані",)
                    if (prot_cost_base is None and (bool(заходи_неба) or any(z.get("режим") != "резерв" for z in заходи_5)))
                    else ()
                ),
                можлива_без_ціни=(
                    ("ціни можливого захисту не вказані",)
                    if (prot_cost_cond is None and any(z.get("режим") == "резерв" for z in заходи_5))
                    else ()
                ),
            ),
            переваги=[f"5 стокових заходів із перевіркою t±1, баку, SDHI≤{sdhi_max} і матричним покриттям ШО {avg_cov_txt}"],
            стан="потребує перевірки" if (ворота["стан"] == КР.НЕПРИДАТНО or сигнали or блокуючі_правила) else "узгоджено",
        )
        КР.доповнити(
            вар,
            розвʼязувач="захист",
            рівень_даних=КР.рівень_даних_поля(журнал=bool(ctx["журнал_ззр"]), історія=bool(ctx["memory"].crop_history), аналіз=bool(ctx["memory"].soil_zones)),
            опори=[КР.опора("журнал ЗЗР, історія ШО та Небо ШО", КР.ДАНІ_ПОЛЯ if (ctx["журнал_ззр"] or ctx["історія_шо"]) else КР.НЕВІДОМО)],
            закриває=[{"проблема": "Втрати поля від ШО", "ступінь": "повністю" if (avg_cov_pct or 0) >= 85 else "частково", "натурально": f"{закрито_втрат_містка:g} грн/га ({avg_cov_txt})"}] if закрито_втрат_містка > 0 else [],
            відбиток="",
            поле=ctx["memory"].field_id,
            сезон=ctx["рік_плану"],
        )
        вар["рішення_етапу"] = рішення_етапу
        вар["радар_ризиків"] = радар_1
        вар["радар_цінності"] = радар_2
        вар["сигнали_перегляду"] = сигнали
        вар["ризики"] = небо_оц["ризики"]
        вар["вигоди"] = небо_оц["вигоди"]
        вар["що_зібрати"] = небо_оц["що_зібрати"]
        вар["стан_у_часі"] = небо_оц["стан_у_часі"]
        вар["обмеження_для_наступних"] = {
            "заблоковані_соло_moa": заблок_moa,
            "вердикт_післядії": післядія["вердикт_воріт"],
            "phi_макс_днів": max_phi,
            "інсайти_для_виконання": інсайти_виконання,
        }
        return вар

    def оцінити_осі_та_варіанти(
        self,
        ctx: dict[str, Any],
        потреби: list[dict[str, Any]],
        ворота: dict[str, Any],
    ) -> list[dict[str, Any]]:
        if not ctx.get("культура"):
            return []
        небо = НР.завантажити_небо()
        к = ctx["культура"]
        sow_c = ctx["sow_coup"]
        fert_c = ctx["fert_coup"]

        ландшафт_і_сорт: dict[str, Any] = {}
        if sow_c.get("variety") or sow_c.get("genetic_traits") or sow_c.get("seed_treatment"):
            ландшафт_і_сорт = {
                "сорт": sow_c.get("variety") or sow_c.get("variety_candidate_db"),
                "стійкості": list(sow_c.get("genetic_traits") or []),
                "протруйник": sow_c.get("seed_treatment"),
            }

        план_3р = ctx["crop_coup"].get("plan_3y") or {ctx["рік_плану"]: к}
        небо_оц = НР.оцінити_ризики_неба(
            культура=к,
            попередник=ctx["попередник"],
            історія=ctx["memory"].crop_history or {},
            рік_плану=ctx["рік_плану"],
            ph_ґрунту=ctx["ph_ґрунту"],
            ор_відс=ctx["ор_відс"],
            обробіток=ctx["обробіток"],
            журнал_ззр=ctx["журнал_ззр"],
            сценарій_погоди=ctx["сценарій_погоди"],
            роки_плану=sorted(int(y) for y in план_3р.keys() if str(y).isdigit()),
            планові_культури={int(y): str(v) for y, v in план_3р.items() if str(y).isdigit()},
            ландшафт_і_сорт=ландшафт_і_сорт or None,
        )

        післядія = небо_оц["післядія"]
        резист = небо_оц["резистентність"]
        заблок_moa = list(резист.get("заборонити_соло_групи") or [])
        заходи, відфільтровано_moa = _підібрати_сумісні_заходи_шо(
            небо_оц["ризики"],
            заблок_moa,
            небо,
            заборонені_маркери=ctx["правила_захисту"]["заборонені_маркери"],
        )
        наст_культура = план_3р.get(ctx["рік_плану"] + 1) or план_3р.get(str(ctx["рік_плану"] + 1))

        # ЕМІСІЯ ЖИВИХ ЗВОРОТНИХ СИГНАЛІВ `СигналПерегляду` (§4.3 Постанови)
        сигнали: list[КП.СигналПерегляду] = []

        if післядія["вердикт_воріт"] == "ЗАБОРОНЕНО":
            прич = "; ".join(p.get("назва", "") for p in (післядія.get("події_ризику") or [])[:2])
            сигнали.append(
                КП.створити_сигнал_перегляду(
                    severity="блокуючий_конфлікт",
                    emitter_stage="захист",
                    target_stage="ротація",
                    target_decision_ref="crop",
                    reason_human=f"Фізико-хімічна післядія ЗЗР поля блокує «{к}»: {прич}. Потрібна заміна культури в S1.",
                    evidence_refs=("небо_ротації:фізика_післядії", "діючі_речовини.json", "інтервали_сівозміни.json"),
                    quantified_impact={"risk_delta": -0.65, "blocked_crop": к},
                    constraint_patch={"exclude_crops": [к]},
                )
            )
        else:
            t0_pools = (РВар._стан_року_з_неба(небо_оц["стан_у_часі"], ctx["рік_плану"]).get("inoculum_pools") or {})
            if "ріпак" in к.lower() and isinstance(ctx["ph_ґрунту"], (int, float)) and ctx["ph_ґрунту"] < 5.5 and float(t0_pools.get("plasmodiophora") or 0.0) >= 0.35:
                сигнали.append(
                    КП.створити_сигнал_перегляду(
                        severity="високий_ризик",
                        emitter_stage="захист",
                        target_stage="ротація",
                        target_decision_ref="crop",
                        reason_human=(
                            f"Критичний ризик кили капустяних (Plasmodiophora brassicae) на кислому ґрунті pH={ctx['ph_ґрунту']:.2f} "
                            f"(хімічний захист по вегетації не діє) — рекомендовано замінити ріпак у S1."
                        ),
                        evidence_refs=("IOR_rzepak_doradcy_2019:p42", "soil_lab_ph"),
                        quantified_impact={"risk_delta": -0.40, "blocked_crop": к},
                        constraint_patch={"exclude_crops": [к]},
                    )
                )

        вірус_пік = float(небо_оц["радар"].get("вірусні_з_переносниками") or 0.0)
        early_sow = bool(sow_c.get("early_autumn_sowing"))
        has_seed_trt = bool(sow_c.get("seed_treatment") and "інсектицид" in str(sow_c.get("seed_treatment")).lower())
        if "озим" in к.lower() and (early_sow or вірус_пік >= 0.38) and not has_seed_trt:
            сигнали.append(
                КП.створити_сигнал_перегляду(
                    severity="високий_ризик",
                    emitter_stage="захист",
                    target_stage="посів",
                    target_decision_ref="sowing_date_and_seed_treatment",
                    reason_human=(
                        f"Ризик осіннього зараження вірусами (BYDV/WDV/TuYV, бал {вірус_пік:.2f}) на «{к}»: "
                        f"зсунути сівбу від раннього вікна та додати інсектицидно-фунгіцидне протруєння."
                    ),
                    evidence_refs=("AHDB_IRAG2_2021", "IOR_pszenica_2017:p84"),
                    quantified_impact={"risk_delta": -0.20, "days_shift": 12},
                    constraint_patch={"shift_sowing_window_days": 12, "require_seed_treatment": True},
                )
            )

        наявні_ознаки = list(sow_c.get("genetic_traits") or [])
        if not наявні_ознаки and not sow_c.get("seed_treatment"):
            for r in небо_оц["ризики"]:
                lat_l = str(r.get("латина") or "").lower()
                nm_l = str(r.get("назва") or "").lower()
                rb = float(r.get("ризик_бал") or 0.0)
                if rb < 0.48:
                    continue
                trait_needed = None
                if "orobanche" in lat_l or "вовчок" in nm_l:
                    trait_needed = "вовчок стійкість гербіцид"
                elif "sclerotinia" in lat_l or "склеротин" in nm_l:
                    trait_needed = "склеротин хвороб стійкість"
                elif "leptosphaeria" in lat_l or "фомоз" in nm_l:
                    trait_needed = "фомоз хвороб стійкість"
                elif "septoria" in lat_l or "септоріоз" in nm_l or "fusarium" in lat_l:
                    trait_needed = "хвороб стійкість"
                if trait_needed:
                    сигнали.append(
                        КП.створити_сигнал_перегляду(
                            severity="високий_ризик",
                            emitter_stage="захист",
                            target_stage="посів",
                            target_decision_ref="hybrid.genetic_trait",
                            reason_human=(
                                f"Високий тиск «{r.get('назва')}» (бал {rb:.2f}) без генетичного захисту: "
                                f"підібрати стійкий сорт/гібрид із `сорти.json` та протруєння насіння."
                            ),
                            evidence_refs=(str(r.get("шо_ід") or "sho_card"), "сорти.json"),
                            quantified_impact={"risk_delta": -0.18},
                            constraint_patch={"require_genetic_trait": trait_needed, "require_seed_treatment": True},
                        )
                    )
                    break

        n_rate = fert_c.get("N_rate_kg_ha")
        leaf_risk = max(float(небо_оц["радар"].get("рештково_стерньові") or 0.0), float(небо_оц["радар"].get("повітряні_регіональні") or 0.0))
        if isinstance(n_rate, (int, float)) and float(n_rate) > 100.0 and ctx["сценарій_погоди"] == "вологий" and leaf_risk >= 0.45 and not fert_c.get("split_nitrogen"):
            cap_rec = 85.0 if "пшениц" in к.lower() else 95.0
            сигнали.append(
                КП.створити_сигнал_перегляду(
                    severity="високий_ризик",
                    emitter_stage="захист",
                    target_stage="живлення",
                    target_decision_ref="N_rate",
                    reason_human=(
                        f"Тиск листово-стеблових хвороб ({leaf_risk:.2f}) у вологий рік посилюється високою дозою N={n_rate:.0f} кг/га (НП-03): "
                        f"обмежити N ≤ {cap_rec:.0f} кг/га та перейти на дрібне внесення."
                    ),
                    evidence_refs=("НП-03", "AHDB_WB_DMG_2019:Table1"),
                    quantified_impact={"risk_delta": -0.15, "N_cap_rec": cap_rec},
                    constraint_patch={"cap_nitrogen_rate_kg_ha": cap_rec, "split_nitrogen": True},
                )
            )

        if float(небо_оц["радар"].get("рештково_стерньові") or 0.0) >= 0.60 and ctx.get("обробіток") != "оранка":
            сигнали.append(
                КП.створити_сигнал_перегляду(
                    severity="оптимізація",
                    emitter_stage="захист",
                    target_stage="обробіток",
                    target_decision_ref="tillage.residue_management",
                    reason_human="Високий стерньовий інокулюм попередника — рекомендовано подрібнення й заробку решток на етапі S5 Обробіток.",
                    evidence_refs=("NDSU_PP1249", "IOR_kukurydza_2019:Tabela32"),
                    quantified_impact={"risk_delta": -0.16},
                    constraint_patch={"incorporate_stubble": True},
                )
            )

        # ---- W13: Крос-контекстні ланцюги КК-1..КК-6, КК-8 у захисті ----
        prof_k = ПК.профіль_культури(к)
        patch_top = ctx.get("patch") or {}
        # КК-1: Ранній vs пізній посів для проса, вівса, гречки через обмежену протизлакову хімію
        if prof_k.get("підтримує_пізній_сів_фальшиве_ложе") and not sow_c.get("sow_strategy") and not patch_top.get("sow_strategy"):
            сигнали.append(
                КП.створити_сигнал_перегляду(
                    severity="оптимізація",
                    emitter_stage="захист",
                    target_stage="посів",
                    target_decision_ref="sow_strategy",
                    reason_human=(
                        f"Для «{к}» протизлакова хімія по сходах обмежена: оберіть або пізній посів після зняття хвилі бур’янів гліфосатом "
                        f"(зі скоростиглим сортом), або ранній посів із чистим попередником, стартовим фосфором і густішою нормою."
                    ),
                    evidence_refs=("skycore_crop_profiles:КК-1", "світовий_довідник_захисту.json"),
                    quantified_impact={"risk_delta": -0.22},
                    constraint_patch={"sow_strategy_options": ["late_sow_stale_seedbed", "early_sow_competitive"], "kk_code": "KK1_GRASS_SOW_STRATEGY"},
                )
            )

        # КК-2: Легкий піщаний ґрунт ↔ ґрунтовий гербіцид ↔ мінімальна глибина сівби
        soil_txt_low = str(getattr(ctx["memory"], "soil_type", "") or "").lower()
        is_light_s, _light_why = _оцінити_легкість_ґрунту(ctx["memory"])
        min_d_sand = prof_k.get("мін_глибина_сівби_см_пісок")
        cur_d_sow = sow_c.get("sowing_depth_cm")
        if (is_light_s or "піщ" in soil_txt_low or "супіщ" in soil_txt_low or "супіс" in soil_txt_low or "піс" in soil_txt_low) and isinstance(min_d_sand, (int, float)):
            if cur_d_sow is None or float(cur_d_sow) < float(min_d_sand):
                сигнали.append(
                    КП.створити_сигнал_перегляду(
                        severity="високий_ризик",
                        emitter_stage="захист",
                        target_stage="посів",
                        target_decision_ref="sowing_depth_cm",
                        reason_human=(
                            f"На легкому ґрунті ґрунтовий гербіцид при мілкій сівбі може пригнітити сходи «{к}» — "
                            f"забезпечте глибину ≥ {min_d_sand:.1f} см або перейдіть на схему по сходах."
                        ),
                        evidence_refs=("skycore_crop_profiles:КК-2",),
                        quantified_impact={"min_sowing_depth_cm": float(min_d_sand)},
                        constraint_patch={"min_sowing_depth_cm": float(min_d_sand), "kk_code": "KK2_SANDY_SOIL_HERBICIDE_DEPTH"},
                    )
                )

        # КК-3: Міжсезонна резистентність HRAC 2 / FRAC 11 (2 роки поспіль або прапорець)
        prior_moa_rep = bool(patch_top.get("prior_moa_repeat"))
        if not prior_moa_rep and len(ctx.get("журнал_ззр") or []) >= 2:
            years_hrac2 = set()
            for rec in (ctx.get("журнал_ззр") or []):
                if not isinstance(rec, dict):
                    continue
                txt_r = json.dumps(rec, ensure_ascii=False).lower()
                if any(w in txt_r for w in ("піроксулам", "мезосульфурон", "трибенурон", "флорасулам", "hrac 2", "імазамокс")):
                    yr_r = rec.get("season") or rec.get("рік")
                    if yr_r:
                        years_hrac2.add(yr_r)
            prior_moa_rep = len(years_hrac2) >= 2
        if prior_moa_rep and not patch_top.get("require_autumn_hrac15"):
            сигнали.append(
                КП.створити_сигнал_перегляду(
                    severity="високий_ризик",
                    emitter_stage="захист",
                    target_stage="ротація",
                    target_decision_ref="herbicide_moa_rotation",
                    reason_human="Два роки поспіль працювала однакова група гербіцидів (HRAC 2 / ALS) — потрібна осіння ґрунтова база HRAC 15 або зміна культури.",
                    evidence_refs=("HRAC_2025", "skycore_crop_profiles:КК-3"),
                    quantified_impact={"risk_delta": -0.25},
                    constraint_patch={"force_herbicide_moa_rotation": True, "require_autumn_hrac15": True, "kk_code": "KK3_MOA_RESISTANCE_ROTATION"},
                )
            )

        # КК-4: Антидот на насінні (сорго + S-метолахлор) і сортова толерантність (овес + тербутрин, сочевиця + імазамокс)
        ck_norm = _нормалізувати_культуру_ключа(к)
        if ck_norm == "сорго" and "флуксофенім" not in str(sow_c.get("seed_safener") or "").lower() and "fluxofenim" not in str(sow_c.get("seed_safener") or "").lower():
            сигнали.append(
                КП.створити_сигнал_перегляду(
                    severity="блокуючий_конфлікт",
                    emitter_stage="захист",
                    target_stage="посів",
                    target_decision_ref="seed_safener",
                    reason_human="Для сорго внесення S-метолахлору дозволене лише з антидотом флуксофенімом (Concept III) на насінні.",
                    evidence_refs=("світовий_довідник_захисту.json", "skycore_crop_profiles:КК-4"),
                    quantified_impact={"risk_delta": -0.70},
                    constraint_patch={"require_seed_safener": "fluxofenim", "kk_code": "KK4_REQUIRE_SEED_SAFENER"},
                )
            )
        if ck_norm in ("овес", "сочевиця") and not sow_c.get("variety_tolerance_checked"):
            сигнали.append(
                КП.створити_сигнал_перегляду(
                    severity="оптимізація",
                    emitter_stage="захист",
                    target_stage="посів",
                    target_decision_ref="variety_tolerance",
                    reason_human=f"Для окремих гербіцидів на «{к}» потрібне підтвердження сортової толерантності перед внесенням.",
                    evidence_refs=("світовий_довідник_захисту.json", "skycore_crop_profiles:КК-4"),
                    quantified_impact={"risk_delta": -0.15},
                    constraint_patch={"require_variety_tolerance_check": True, "kk_code": "KK4_VARIETY_TOLERANCE_GATE"},
                )
            )

        # КК-6: pH ґрунту й вапнування → уповільнений розпад гербіцидів (HRAC 2 при pH > 7.2, IMI при pH < 5.5)
        eff_ph = fert_c.get("effective_ph_post_liming") if isinstance(fert_c.get("effective_ph_post_liming"), (int, float)) else ctx.get("ph_ґрунту")
        if isinstance(eff_ph, (int, float)) and (float(eff_ph) > 7.2 or float(eff_ph) < 5.5):
            carry_flag = "alkaline_hrac2_slowdown" if float(eff_ph) > 7.2 else "acidic_imi_slowdown"
            сигнали.append(
                КП.створити_сигнал_перегляду(
                    severity="високий_ризик",
                    emitter_stage="захист",
                    target_stage="ротація",
                    target_decision_ref="ph_carryover_months",
                    reason_human=(
                        f"pH ґрунту ({float(eff_ph):.2f}) уповільнює розпад гербіцидів ({'сульфонілсечовини HRAC 2' if float(eff_ph) > 7.2 else 'імідазолінони'}) — "
                        f"обмежено підбір чутливих культур на наступні сезони."
                    ),
                    evidence_refs=("skycore_crop_profiles:КК-6",),
                    quantified_impact={"ph_adjusted_carryover_months": 18 if float(eff_ph) > 7.2 else 24},
                    constraint_patch={"ph_carryover_flag": carry_flag, "ph_adjusted_carryover_months": 18 if float(eff_ph) > 7.2 else 24, "kk_code": "KK6_PH_CARRYOVER_EXTENDED"},
                )
            )

        # КК-8: Фузаріозний пакет (зернові після кукурудзи/зернових при мілкому обробітку)
        prev_l = str(ctx.get("попередник") or "").lower()
        fus_preds = [str(x).lower() for x in (prof_k.get("фузаріоз_після_попередників") or ())]
        if fus_preds and any(fp in prev_l for fp in fus_preds) and str(ctx.get("обробіток") or "").lower() != "оранка":
            сигнали.append(
                КП.створити_сигнал_перегляду(
                    severity="високий_ризик",
                    emitter_stage="захист",
                    target_stage="обробіток",
                    target_decision_ref="fusarium_residue_bundle",
                    reason_human=(
                        f"Після «{ctx.get('попередник')}» на поверхні багато заражених решток під «{к}» — "
                        f"заробіть їх глибше, оберіть стійкіший сорт і закладіть захист колосу (T3)."
                    ),
                    evidence_refs=("Krebs_2000", "skycore_crop_profiles:КК-8"),
                    quantified_impact={"risk_delta": -0.25},
                    constraint_patch={"incorporate_stubble": True, "require_fusarium_tolerant_variety": True, "require_t3_head_fungicide": True, "kk_code": "KK8_FUSARIUM_RESIDUE_BUNDLE"},
                )
            )

        spray_rate_ha = None
        for r_op in (ctx.get("op_rates") or []):
            if isinstance(r_op, dict) and "обприск" in str(r_op.get("operation") or "").lower():
                rv = r_op.get("rate_uah_ha")
                if isinstance(rv, (int, float)):
                    spray_rate_ha = float(rv)
                    break

        варіанти: list[dict[str, Any]] = []
        for p_key, p_lbl in (
            ("збалансований", "Б · Збалансований"),
            ("економ", "А · Економ"),
            ("інтенсив", "В · Інтенсив"),
        ):
            варіанти.append(
                self._побудувати_варіант_пресета(
                    preset_key=p_key,
                    preset_label=p_lbl,
                    ctx=ctx,
                    небо=небо,
                    небо_оц=небо_оц,
                    потреби=потреби,
                    ворота=ворота,
                    сигнали=сигнали,
                    заходи_неба=заходи,
                    відфільтровано_moa=відфільтровано_moa,
                    наст_культура=наст_культура,
                    spray_rate_ha=spray_rate_ha,
                )
            )
        return варіанти

    def записати_в_крос_контекст(
        self,
        cross_ctx: КП.ПланКонтекстПоля,
        ctx: dict[str, Any],
        результат: dict[str, Any],
    ) -> None:
        super().записати_в_крос_контекст(cross_ctx, ctx, результат)
        обраний = результат["варіанти"][0] if результат.get("варіанти") else None
        if not обраний:
            return
        ріш = обраний["рішення_етапу"]
        # Закриття втрат поля етапом S4 Захист без подвійного рахунку (W0 Г3)
        avg_cov_val = float(ріш.get("середнє_покриття_шо_відс") or 0.0)
        if cross_ctx.loss_remaining_by_id and not ріш.get("блокуючі_правила") and avg_cov_val > 0.0:
            cov_share = min(1.0, avg_cov_val / 100.0)
            for lid, lrec in list(cross_ctx.loss_remaining_by_id.items()):
                if not isinstance(lrec, dict):
                    continue
                if lrec.get("етап_власник") == "захист" or str(lid).startswith("loss_prot"):
                    rem = lrec.get("залишок_грн_га")
                    if isinstance(rem, (int, float)) and rem > 0:
                        taken_req = round(float(rem) * cov_share, 0)
                        cross_ctx.зафіксувати_закриття_втрати(
                            lid,
                            етап="захист",
                            знято_грн_га=taken_req,
                            опис=f"Програма захисту ({avg_cov_val:.0f}% покриття ШО, SDHI {ріш.get('sdhi_внесень', 0)}/{ріш.get('sdhi_макс_сезон', 1)}) закриває втрати від ШО",
                        )
        зв_закр_зах = cross_ctx.зведення_закриття_для_етапу(
            "захист",
            попередні_мітки=("ротація", "посів", "живлення"),
        )
        обраний["закриття_втрат_поля"] = зв_закр_зах
        результат["закриття_втрат_поля"] = зв_закр_зах
        prev_phyto = (cross_ctx.couplings.get("phytosanitary_state").value if cross_ctx.couplings.get("phytosanitary_state") else None) or {}
        cross_ctx.опублікувати_стик(
            "phytosanitary_state",
            {
                **prev_phyto,
                "carryover_verdict": ріш["вердикт_післядії"],
                "blocked_solo_moa": ріш["заблоковані_соло_moa"],
                "protection_measures_count": len(ріш["заходи_програми"]),
                "sdhi_count": ріш.get("sdhi_внесень", 0),
                "phi_max_days": ріш.get("phi_макс_днів", 0),
                "execution_insights": ріш.get("інсайти_для_виконання") or [],
                "residual_sho_risk": ((обраний["радар_ризиків"]["осі"].get("залишковий_ризик_шо") or {}).get("значення")),
                "efficacy_matrix_verified_count": ((ріш.get("павутина_ззр") or {}).get("підтверджено_матрицею", 0)),
                "efficacy_matrix_unknown_count": ((ріш.get("павутина_ззр") or {}).get("невідомо_в_матриці", 0)),
                "efficacy_matrix_conflicts": ((ріш.get("павутина_ззр") or {}).get("суперечностей_джерел", 0)),
            },
            status="known" if ріш["вердикт_післядії"] != "НЕ_ВІДОМО" else "partial",
            owner_stage="захист",
            version=self.версія_правил,
            provenance=("захист_варіанти.py", "небо_ротації.py"),
        )
        prev_money = (cross_ctx.couplings.get("operations_resources_money").value if cross_ctx.couplings.get("operations_resources_money") else None) or {}
        sow_cost = prev_money.get("sowing_cost_uah_ha")
        nutr_cost = prev_money.get("nutrition_cost_uah_ha")
        prot_cost = ріш.get("базова_вартість_грн_га")
        missing_prices = [
            st_lbl for st_lbl, val in (("посів", sow_cost), ("живлення", nutr_cost), ("захист", prot_cost))
            if not isinstance(val, (int, float))
        ]
        known_costs = [float(x) for x in (sow_cost, nutr_cost, prot_cost) if isinstance(x, (int, float))]
        total_direct_known = round(sum(known_costs), 2) if known_costs else None
        all_s2_s4_priced = len(missing_prices) == 0
        rev_ha = ((cross_ctx.couplings.get("crop_plan").value if cross_ctx.couplings.get("crop_plan") else None) or {}).get("expected_revenue_uah_ha")
        exp_margin = (
            round(float(rev_ha) - float(total_direct_known), 0)
            if (isinstance(rev_ha, (int, float)) and total_direct_known is not None and all_s2_s4_priced)
            else None
        )

        cross_ctx.опублікувати_стик(
            "operations_resources_money",
            {
                **prev_money,
                "protection_base_cost_uah_ha": prot_cost,
                "protection_conditional_cost_uah_ha": ріш.get("умовна_вартість_грн_га"),
                "protection_price_status": ріш.get("статус_ціни"),
                "total_direct_cost_s2_s4_uah_ha": total_direct_known if all_s2_s4_priced else None,
                "partial_direct_cost_s2_s4_uah_ha": total_direct_known,
                "all_s2_s4_priced": all_s2_s4_priced,
                "missing_price_stages": missing_prices,
                "expected_margin_partial_uah_ha": exp_margin,
            },
            status="known" if (exp_margin is not None) else "partial",
            owner_stage="захист",
            version=self.версія_правил,
            provenance=("захист_варіанти.py",),
        )

    def запропонувати_альтернативи_за_сигналом(
        self,
        memory: ПМ.FieldMemoryView,
        cross_ctx: КП.ПланКонтекстПоля,
        signal: КП.СигналПерегляду,
    ) -> list[dict[str, Any]]:
        base_patch = dict(cross_ctx.applied_patches.get("захист") or {})
        return [
            {
                "ід": "prot_alt_multi_moa_mix",
                "етап_власник": "захист",
                "назва": "Перехід на двокомпонентні бакові суміші різних груп MoA без післядії на t+1",
                "пояснення": "Знімає селективний тиск на резистентні біотипи та виключає персистентні ґрунтові д.р.",
                "constraint_patch": {**base_patch, "require_multi_moa_mix": True, "avoid_persistent_carryover_ai": True},
            },
            {
                "ід": "prot_alt_bio_and_threshold_split",
                "етап_власник": "захист",
                "назва": "Базовий досходовий захист + умовна страхова обробка лише за ЕПШ із `пороги.json`",
                "пояснення": "Мінімізує прямі витрати в посушливий рік і переносить фунгіцид/інсектицид в умовний резерв.",
                "constraint_patch": {**base_patch, "conditional_threshold_mode": True},
            },
        ]


def оцінити_варіанти_захисту(
    memory: ПМ.FieldMemoryView,
    *,
    target_season: int | None = None,
    cross_ctx: КП.ПланКонтекстПоля | None = None,
    **kwargs: Any,
) -> dict[str, Any]:
    return ЗахистРозвязувач().виконати(memory, cross_ctx=cross_ctx, target_season=target_season, **kwargs)
