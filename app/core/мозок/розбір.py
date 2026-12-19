# -*- coding: utf-8 -*-
"""Розбір сезону поля через чотиризначний рушій Неба, сторінка поля (`brain_run`) і координатор перерахунку.

Виконує пп. 3, 6, 7, 9 завдання Кроку 1:
  • поєднує перевірені кількісні калькулятори `app.core.лічильник_ядра` (`збірка`, `мірило`, `вода`,
    `відставання`, `живлення`, `складання`) та `app.core.живлення_книги` з декларативним обчисленням
    30 механізмів Неба через `рушій.evaluate_mechanism(..., profile="розбір_сезону")`;
  • формує сторінку поля (`page` + `why`):
      1) `сила_поля` (індекс поля I, місце в господарстві, мірило сезону, факт, погода року, розрив);
      2) `два_радари` (`стан_поля` — 6 осей, `увага_управління` — 5 осей; невідома вісь завжди `бал: null`,
         `сіра_вісь: true`, `стан: "немає даних"`, НІКОЛИ не 0);
      3) `три_дії` (ранжовані в грн/га з урахуванням твердих правил Власника; для вапна — без окупності);
      4) `три_питання` (ранжовані за ціною інформації з `missing` атомів `unknown`-механізмів);
      5) `чому` (`why`) — біля кожного висновку: датовані факти (`date_event`, `date_known`), тверді джерела
         (`response_refs`, `owner_rules` із датою слова) або позначка «оцінка ШІ, не перевірено», та список
         відсутніх даних;
  • кожен результат містить `snapshot_sha256` знімка Неба та `code_version`;
  • `МенеджерМозку` забезпечує вибірковий перерахунок ЛИШЕ зачеплених полів і профілів при зміні запису
    правила Власника («було → стало») або додаванні запису нової д.р. чи нового гібрида.
"""
from __future__ import annotations

import copy
import datetime
import math
import re
import statistics
from typing import Any

from app.core import живлення_книги as ЖК
from app.core.лічильник_ядра import (
    ВЕРСІЯ as ВЕРСІЯ_ЛІЧИЛЬНИКА,
    відставання as ВІД,
    живлення as ЖИВ,
    збірка as ЗБ,
    мірило as МІР,
    складання as СКЛ,
)
from app.core.мозок import пам_ять as ПМ
from app.core.мозок import правила_власника as ПВ
from app.core.мозок import живлення_правила as ЖПр
from app.core.мозок import посів_правила as ПП
from app.core.мозок import ротація_варіанти as РВар
from app.core.мозок import ротація_ворота as РВ
from app.core.мозок import рушій as Р
from app.core.мозок import схема_механізму as СМ

ВЕРСІЯ_МОЗКУ = f"0.2.0-slice1-site+core-{ВЕРСІЯ_ЛІЧИЛЬНИКА}"


def _культура_для_мірила(культура: str | None) -> str:
    if not культура:
        return "Пшениця озима"
    if МІР.є_таблиця(культура):
        return культура
    if культура == "Кукурудза" and МІР.є_таблиця("Кукурудза на зерно"):
        return "Кукурудза на зерно"
    return культура


def _обчислити_потребу_книги_і_вапна(
    mem: ПМ.FieldMemoryView,
    *,
    культура: str,
    звичний_т_га: float,
    ціль_т_га: float,
    реєстр_правил: ПВ.РеєстрПравилВласника,
) -> dict[str, Any]:
    """Зважує за площею зон потребу книги SWAT (`P2O5`, `K2O`, `S`, `MgO`) та потребу у вапні за правилами Власника."""
    if not mem.soil_zones:
        return {"є_аналіз": False}

    w_sum = math.fsum(float(z.get("площа") or 1.0) for z in mem.soil_zones) or 1.0
    потреба_елем: dict[str, float] = {"N": 0.0, "P2O5": 0.0, "K2O": 0.0, "MgO": 0.0, "S": 0.0}
    відомі_елем: dict[str, float] = {k: 0.0 for k in потреба_елем}

    сира_вапно_т_зваж = 0.0
    перший_прохід_т_зваж = 0.0
    залишок_т_зваж = 0.0
    вартість_грн_га_зваж = 0.0
    площа_під_вапно_частка = 0.0
    вапно_відоме = False

    for z in mem.soil_zones:
        w = float(z.get("площа") or 1.0) / w_sum
        вхід = ЖИВ._підготувати_вхід_книги({
            **z,
            "культура": культура,
            "yreg": звичний_т_га,
            "yplan": ціль_т_га,
        })
        # Якщо об'ємна щільність BD відсутня в протоколі, підставляємо стандартну мінеральну опору 1.25 г/см3 із позначкою
        if вхід.get("BD") is None:
            вхід["BD"] = 1.25
        if вхід.get("Mgp") is None and вхід.get("Mg") is not None and вхід.get("CEC"):
            # Наближення Mgp (%) = (Mg_мг_кг / 121.5) / CEC * 100
            вхід["Mgp"] = round((float(вхід["Mg"]) / 121.5) / max(1.0, float(вхід["CEC"])) * 100.0, 2)

        р = ЖК.розрахунок(вхід)
        for е in потреба_елем:
            зн = (р["д.р."].get(е) or {}).get("знач")
            if isinstance(зн, (int, float)):
                потреба_елем[е] += float(зн) * w
                відомі_елем[е] += w

        вап_блок = р["д.р."].get("вапно") or {}
        повна_кг = вап_блок.get("меліорант_повна_кг_га")
        if повна_кг is None and isinstance(вап_блок.get("знач"), (int, float)):
            повна_кг = float(вап_блок["знач"])
        if isinstance(повна_кг, (int, float)):
            вапно_відоме = True
            сира_т = float(повна_кг) / 1000.0
            дія_з = реєстр_правил.розрахувати_дію_вапнування(сира_т)
            сира_вапно_т_зваж += сира_т * w
            перший_прохід_т_зваж += дія_з["доза_першого_проходу_т_га"] * w
            залишок_т_зваж += дія_з["залишок_на_наступні_роки_т_га"] * w
            вартість_грн_га_зваж += дія_з["вартість_першого_проходу_грн_га"] * w
            if дія_з["потрібно"]:
                площа_під_вапно_частка += w

    підс_елем = {
        е: round(потреба_елем[е] / відомі_елем[е], 1) if відомі_елем[е] >= 0.5 else None
        for е in потреба_елем
    }
    вапно_підс = None
    if вапно_відоме:
        доза_по_кислих = (
            round(перший_прохід_т_зваж / площа_під_вапно_частка, 2)
            if площа_під_вапно_частка > 0.0
            else 0.0
        )
        поясн_зваж = (
            f"Середньозважена доза по полю {round(перший_прохід_т_зваж, 2):.2f} т/га = "
            f"{round(площа_під_вапно_частка * 100.0, 1):.1f} % кислих зон × {доза_по_кислих:.2f} т/га "
            f"(у кожній зоні внесення ≥ {реєстр_правил.значення('ВЛ-ВАПНО-МІН-ДОЗА')} т/га)."
            if (перший_прохід_т_зваж > 0.0 and площа_під_вапно_частка > 0.0)
            else "Вапнування не потрібне: у жодній зоні потреба не досягає мінімального порогу внесення."
        )
        вапно_підс = {
            "потрібно": перший_прохід_т_зваж > 0.0,
            "сира_потреба_т_га": round(сира_вапно_т_зваж, 2),
            "доза_першого_проходу_т_га": round(перший_прохід_т_зваж, 2),
            "доза_по_кислих_зонах_т_га": доза_по_кислих,
            "залишок_на_наступні_роки_т_га": round(залишок_т_зваж, 2),
            "частка_площі_під_внесення": round(площа_під_вапно_частка, 3),
            "вартість_першого_проходу_грн_га": round(вартість_грн_га_зваж, 0),
            "пояснення_зваженої_дози": поясн_зваж,
            "окупність_рахується": False,
            "пояснення_окупності": "Окупність вапнування не розраховується за словом Власника 30.11 — лише норма книги з вартістю.",
            "rule_ids": [
                "ВЛ-ВАПНО-МІН-ДОЗА",
                "ВЛ-ВАПНО-МАКС-ПРОХІД",
                "ВЛ-ВАПНО-ЦІНА-Т",
                "ВЛ-ВАПНО-ВНЕСЕННЯ-ГА",
            ],
        }
    return {
        "є_аналіз": True,
        "потреба_книги_кг_га": підс_елем,
        "вапнування": вапно_підс,
    }


def _оцінити_щорічний_тягар_кислотності(
    культура_мірила: str,
    зони: list[dict[str, Any]],
    дощ_норми_мм: float | None,
    ціна_грн_т: float | None,
) -> dict[str, Any] | None:
    """Обчислює щорічне обмеження мірила через кислотність ґрунту (`pH поля` проти некислого `pH 6.75` у таблиці Г.2)."""
    if not зони or not МІР.є_таблиця(культура_мірила):
        return None
    т = МІР.таблиці()["культури"][культура_мірила]
    r_op = float(дощ_норми_мм) if isinstance(дощ_норми_мм, (int, float)) else float(т["дощ_мм"][len(т["дощ_мм"]) // 2])
    таб_кисл = МІР.мірило_таблиці(культура_мірила, r_op, r_op, зони=зони)
    зони_некислі = [dict(z, pH=6.75, pH_тип="водний", pH_H2O=6.75) for z in зони]
    таб_некисл = МІР.мірило_таблиці(культура_мірила, r_op, r_op, зони=зони_некислі)
    y_cur = (таб_кисл.get("мірило_звичайного_року") or {}).get("центр")
    y_ref = (таб_некисл.get("мірило_звичайного_року") or {}).get("центр")
    if y_cur is None or y_ref is None:
        return None
    втрата_т = round(max(0.0, float(y_ref) - float(y_cur)), 3)
    втрата_грн = round(втрата_т * float(ціна_грн_т), 0) if ціна_грн_т else None
    return {
        "втрата_в_мірилі_т_га": втрата_т,
        "втрата_в_мірилі_грн_га": втрата_грн,
        "рівень_за_поточного_ph_т_га": y_cur,
        "рівень_за_некислого_ph_т_га": y_ref,
    }


def розібрати_сезон_поля(
    memory: ПМ.FieldMemoryView,
    sky: СМ.ЗібранеНебо | None = None,
    реєстр_правил: ПВ.РеєстрПравилВласника | None = None,
) -> dict[str, Any]:
    """Виконує повний розбір сезону поля через новий рушій Неба та перевірені калькулятори ядра.

    Повертає незмінний словник формату `brain_run` (`page`, `why`, `snapshot_sha256`, `code_version`).
    """
    правила = реєстр_правил or ПВ.РеєстрПравилВласника.завантажити_типові()
    небо = sky or СМ.завантажити_небо_типове(owner_rules=правила.для_таблиць_рушія())
    mem = copy.deepcopy(memory)

    рік = mem.season
    f_crop = mem.факт("season.crop")
    культура_сира = str(f_crop.value).strip() if (f_crop and f_crop.value is not None) else ""
    культура_відома = bool(культура_сира)
    культура: str | None = культура_сира if культура_відома else None
    культура_мірила: str | None = _культура_для_мірила(культура) if культура_відома else None
    f_yield = mem.факт("season.yield_t_ha")
    факт_т_га = float(f_yield.value) if f_yield and isinstance(f_yield.value, (int, float)) else None

    if культура_відома and культура is not None:
        ціна_інф = правила.ціна_культури(культура, mem.farm_prices)
        ціна_грн_т = ціна_інф["ціна_грн_т"]
        ціна_для_ядра = (
            {"ціна_грн_т": ціна_грн_т, "стан": ціна_інф["посилання"] or "правило Власника", "режим": ціна_інф["джерело_тип"]}
            if ціна_грн_т
            else None
        )
    else:
        ціна_інф = {
            "ціна_грн_т": None,
            "rule_id": None,
            "джерело_тип": "немає_даних",
            "посилання": "культура сезону невідома",
            "said_on": None,
            "provisional": False,
        }
        ціна_грн_т = None
        ціна_для_ядра = None
        msg_no_crop = "Культура сезону невідома — мірило, погода року в т/га і розрив не розраховуються"
        if msg_no_crop not in mem.missing_in_db:
            mem.missing_in_db.append(msg_no_crop)

    # 1. Коло 1 господарства (поточний рік + опори минулих років для індексу поля I)
    peers_cur = ((mem.peer_records_by_year.get(рік) or {}).get(культура) or []) if культура_відома and культура else []
    коло1 = МІР.коло_1(mem.field_id, peers_cur) if peers_cur else None

    історія_опор: list[dict[str, Any]] = []
    for y_past, y_rec in sorted(mem.yield_history.items()):
        if y_past >= рік:
            continue
        c_past = y_rec.get("культура")
        y_val = y_rec.get("урожай_т_га")
        peers_p = (mem.peer_records_by_year.get(y_past) or {}).get(c_past or "") or []
        if y_val is not None and len(peers_p) >= 6:
            k1_p = МІР.коло_1(mem.field_id, peers_p)
            op_p = k1_p.get("p75")
            if isinstance(op_p, (int, float)) and op_p > 0:
                історія_опор.append({
                    "рік": y_past,
                    "культура": _культура_для_мірила(c_past),
                    "урожай_поля_т_га": float(y_val),
                    "опора_року_т_га": float(op_p),
                })

    # Місце поля в господарстві у досліджуваному сезоні
    місце_інф: dict[str, Any] = {"ранг": None, "усього_полів": len(peers_cur) or None, "медіана_господарства_т_га": None}
    if peers_cur and факт_т_га is not None:
        vals_sorted = sorted((float(r["урожай_т_га"]) for r in peers_cur if r.get("урожай_т_га") is not None), reverse=True)
        if vals_sorted:
            ранг = 1 + sum(1 for v in vals_sorted if v > факт_т_га + 1e-6)
            місце_інф = {
                "ранг": ранг,
                "усього_полів": len(vals_sorted),
                "медіана_господарства_т_га": round(statistics.median(vals_sorted), 2),
                "перцентиль": round(100.0 * (len(vals_sorted) - ранг) / max(1, len(vals_sorted) - 1), 1)
                if len(vals_sorted) > 1
                else 50.0,
                **(
                    {
                        "мала_вибірка": True,
                        "примітка_вибірки": "мала вибірка полів цієї культури (< 3) — ранг інформативний",
                    }
                    if len(vals_sorted) < 3
                    else {"мала_вибірка": False}
                ),
            }

    # 2. Кількісне ядро: `збірка.зібрати_розбір` (за наявності добової погоди) або `мірило` + `відставання` + `складання`
    sow_rec = mem.факт("season.sowing_date")
    sow_exact = sow_rec.value if (sow_rec and isinstance(sow_rec.value, str)) else None
    harv_rec = mem.факт("season.harvest_date")
    harv_exact = harv_rec.value if (harv_rec and isinstance(harv_rec.value, str)) else None
    pred_rec = mem.факт("season.predecessor_crop")
    pred_val = str(pred_rec.value) if pred_rec else None
    pred_harv_rec = mem.факт("season.predecessor_harvest_date")
    pred_for_core = (
        {"культура": pred_val, "збирання": str(pred_harv_rec.value), "kc_кін": 0.5}
        if (pred_val and pred_harv_rec)
        else None
    )
    var_rec = mem.факт("season.variety")
    var_val = str(var_rec.value) if var_rec else None
    fao_rec = mem.факт("season.fao")
    fao_val = int(fao_rec.value) if (fao_rec and isinstance(fao_rec.value, (int, float))) else None
    hyb_tech_val: str | None = None
    if var_val:
        hyb_fao_tbl = небо.reference_tables.get("hybrid_fao") or {}
        hyb_tech_tbl = небо.reference_tables.get("hybrid_herbicide_tech") or {}
        for vk in (var_val, var_val.lower(), var_val.upper()):
            if fao_val is None and hyb_fao_tbl.get(vk) is not None:
                fao_val = int(hyb_fao_tbl[vk])
            if hyb_tech_val is None and hyb_tech_tbl.get(vk):
                hyb_tech_val = str(hyb_tech_tbl[vk])

    збірка_рез: dict[str, Any] = {}
    if not культура_відома or not культура_мірила:
         мірило_сез = {
             "центр": None,
             "низ": None,
             "верх": None,
             "джерело": "немає даних: культура сезону невідома",
             "упевненість": "немає даних",
             "погода_року": {
                 "центр": None,
                 "низ": None,
                 "верх": None,
                 "режим": "немає даних: культура сезону невідома",
             },
         }
         м_норм = None
         відст = {}
         скл = {}
         дощ_норми_мм = mem.weather_summary.get("normal_rain_mm")
         збірка_рез = {
             "мірило_сезону": мірило_сез,
             "мірило_звичайного_року_т_га": None,
             "факт_т_га": факт_т_га,
             "відставання": відст,
             "розклад": скл,
         }
         тотожності = {
             "усі_зійшлись": True,
             "перевірки": {"культура_відома": False},
         }
    elif mem.daily_weather_for_core:
         роки_у_погоді = sorted({int(d[:4]) for d in mem.daily_weather_for_core.keys() if len(d) >= 4 and d[:4].isdigit()})
         мін_рік_норми = роки_у_погоді[0] if роки_у_погоді else 1992
         if мін_рік_норми <= 2020:
             макс_рік_норми = min(2020, рік - 1)
             роки_норми = range(мін_рік_норми, max(мін_рік_норми + 1, макс_рік_норми + 1))
         else:
             роки_норми = range(мін_рік_норми, max(роки_у_погоді) + 1)
         збірка_рез = ЗБ.зібрати_розбір(
             mem.field_id,
             культура_мірила,
             рік,
             факт_т_га,
             mem.daily_weather_for_core,
             зони=mem.soil_zones or None,
             історія=історія_опор or None,
             коло1=коло1,
             ціна=ціна_для_ядра,
             роки_норми=роки_норми,
             попередник=pred_for_core,
             дата_сівби=sow_exact,
             дата_збирання=harv_exact,
             аналіз_ґрунту=mem.soil_raw_for_core,
             сорт=var_val,
             дозволити_коротку_базу=True,
         )
         мірило_сез = збірка_рез["мірило_сезону"]
         м_норм = збірка_рез.get("мірило_звичайного_року_т_га")
         відст = збірка_рез.get("відставання") or {}
         скл = збірка_рез.get("розклад") or {}
         тотожності = збірка_рез.get("перевірка_тотожностей") or ЗБ.перевірити_наскрізну_тотожність(збірка_рез)
         дощ_норми_мм = (збірка_рез.get("дощ_мірила") or {}).get("дощ_норми_мм")
    else:
         r_рік = mem.weather_summary.get("window_rain_mm")
         r_норм = mem.weather_summary.get("normal_rain_mm")
         дощ_норми_мм = r_норм
         таб = МІР.мірило_таблиці(культура_мірила, r_рік, r_норм, зони=mem.soil_zones or None)
         мірило_сез = МІР.мірило_сезону(таб, коло1=коло1)
         м_норм = (таб.get("мірило_звичайного_року") or {}).get("центр")
         відст = (
             ВІД.розділити_відставання(
                 мірило_сез["центр"],
                 факт_т_га,
                 історія_опор,
                 поточна_культура=культура_мірила,
                 вилка_мірила_госп=(мірило_сез.get("низ"), мірило_сез.get("верх")),
                 мірило_враховує_ґрунт=bool(mem.soil_zones),
             )
             if (мірило_сез.get("центр") is not None and факт_т_га is not None)
             else {}
         )
         скл = СКЛ.скласти(мірило_сез, факт_т_га, [], ціна=ціна_для_ядра)
         збірка_рез = {
             "мірило_сезону": мірило_сез,
             "мірило_звичайного_року_т_га": м_норм,
             "факт_т_га": факт_т_га,
             "відставання": відст,
             "розклад": скл,
         }
         тотожності = ЗБ.перевірити_наскрізну_тотожність(збірка_рез)

    # 3. Збагачуємо пам'ять похідними фізичними атомами з перевіреного розрахунку (з двома датами!)
    ev_calc_date = f"{рік}-11-01"
    kn_calc_date = max(ev_calc_date, mem.as_of_date) if mem.as_of_date >= ev_calc_date else mem.as_of_date

    пог_блок = мірило_сез.get("погода_року") or {}
    # У `мірило` знак `погода_року.центр` = M_норм - M_сезон (додатне = погода забрала, від'ємне = погода додала)
    пог_втрата_т = float(пог_блок["центр"]) if isinstance(пог_блок.get("центр"), (int, float)) else None
    if пог_втрата_т is not None:
        ефект_води_на_урожай = round(-пог_втрата_т, 3)
        mem.записати_атом(
            ПМ.AtomRecord(
                atom_key="weather.season_water_effect_t_ha",
                value=ефект_води_на_урожай,
                status="known",
                unit="т/га",
                date_event=min(ev_calc_date, mem.as_of_date),
                date_known=kn_calc_date,
                source_kind="weather_station",
                source_ref="лічильник_ядра:мірило.погода_року",
            )
        )
        # Якщо фазна модель порахувала відношення води у критичну фазу
        фаз_м = збірка_рез.get("фазна_модель_погоди") or {}
        мін_фаза = None
        if isinstance(фаз_м.get("фази_року"), dict):
            ratios = [
                float(v.get("відношення"))
                for v in фаз_м["фази_року"].values()
                if isinstance(v, dict) and isinstance(v.get("відношення"), (int, float))
            ]
            if ratios:
                мін_фаза = round(min(ratios), 3)
        if мін_фаза is None and isinstance(м_норм, (int, float)) and м_норм > 0:
            мін_фаза = round(max(0.2, min(1.5, (м_норм - пог_втрата_т) / м_норм)), 3)
        if мін_фаза is not None:
            mem.записати_атом(
                ПМ.AtomRecord(
                    atom_key="weather.critical_phase_water_ratio",
                    value=мін_фаза,
                    status="known",
                    unit="частка",
                    date_event=min(ev_calc_date, mem.as_of_date),
                    date_known=kn_calc_date,
                    source_kind="weather_station",
                    source_ref="лічильник_ядра:вода",
                )
            )

    # Потреба книги SWAT (P, K, вапно)
    м_центр = (
        float(мірило_сез.get("центр") or 5.0)
        if культура_відома
        else 0.0
    )
    звичн_інф = відст.get("звичний_рівень") or {}
    звичн_т_га = (
        float(відст.get("звичний_урожай_т_га") or (м_центр * float(звичн_інф.get("індекс_звичний") or 1.0)))
        if (культура_відома and мірило_сез.get("центр") is not None)
        else 0.0
    )
    книга_інф = (
        _обчислити_потребу_книги_і_вапна(
            mem,
            культура=культура,
            звичний_т_га=round(звичн_т_га, 2),
            ціль_т_га=round(м_центр, 2),
            реєстр_правил=правила,
        )
        if (культура_відома and культура)
        else {"є_аналіз": False, "причина": "культура сезону невідома"}
    )
    if книга_інф.get("є_аналіз"):
        потреба_кн = книга_інф["потреба_книги_кг_га"]
        k_app = mem.факт("nutrition.k2o_applied_kg_ha")
        p_app = mem.факт("nutrition.p2o5_applied_kg_ha")
        if потреба_кн.get("K2O") is not None and k_app is not None:
            k_def = round(max(0.0, float(потреба_кн["K2O"]) - float(k_app.value)), 1)
            mem.записати_атом(
                ПМ.AtomRecord(
                    atom_key="nutrition.k_deficit_kg_ha",
                    value=k_def,
                    status="known",
                    unit="кг K2O/га",
                    date_event=k_app.date_event,
                    date_known=max(k_app.date_known, mem.факт("soil.k_mg_kg").date_known if mem.факт("soil.k_mg_kg") else k_app.date_known),
                    source_kind="protocol_lab",
                    source_ref="живлення_книги:SWAT_K2O",
                )
            )
        if потреба_кн.get("P2O5") is not None and p_app is not None:
            p_def = round(max(0.0, float(потреба_кн["P2O5"]) - float(p_app.value)), 1)
            mem.записати_атом(
                ПМ.AtomRecord(
                    atom_key="nutrition.p_deficit_kg_ha",
                    value=p_def,
                    status="known",
                    unit="кг P2O5/га",
                    date_event=p_app.date_event,
                    date_known=max(p_app.date_known, mem.факт("soil.p_mg_kg").date_known if mem.факт("soil.p_mg_kg") else p_app.date_known),
                    source_kind="protocol_lab",
                    source_ref="живлення_книги:SWAT_P2O5",
                )
            )

    тягар_кисл = (
        _оцінити_щорічний_тягар_кислотності(культура_мірила, mem.soil_zones, дощ_норми_мм, ціна_грн_т)
        if (культура_відома and культура_мірила)
        else None
    )

    # 4. Обчислення всіх механізмів Неба через чотиризначний рушій у профілі `розбір_сезону`
    атоми_рушія = mem.атоми_для_рушія()
    таблиці_рушія = небо.таблиці_для_рушія()
    результати_механізмів: list[dict[str, Any]] = []
    why_граф: dict[str, dict[str, Any]] = {}

    for mech in небо.mechanisms:
        ev = Р.evaluate_mechanism(mech, атоми_рушія, {}, таблиці_рушія, profile="розбір_сезону")
        if ev.get("skipped"):
            continue
        mid = mech["id"]
        why_id = f"why_mech_{mid}"
        ev["why_id"] = why_id
        ev["money_contour"] = mech["money_contour"]
        ev["path_owner_id"] = mech.get("path_owner_id")
        ev["response_refs"] = list(mech["response_refs"])
        результати_механізмів.append(ev)

        факти_вузла = []
        for ak in ev.get("read_atoms") or []:
            f_rec = mem.факт(ak)
            if f_rec is not None:
                # Не копіюємо великий масив усіх обробок у кожен вузол `why`, лише стислий слід
                val_short = (
                    f"{len(f_rec.value)} записів"
                    if isinstance(f_rec.value, list)
                    else f_rec.value
                )
                факти_вузла.append({
                    "atom_key": ak,
                    "value": val_short,
                    "unit": f_rec.unit,
                    "date_event": f_rec.date_event,
                    "date_known": f_rec.date_known,
                    "source_kind": f_rec.source_kind,
                    "source_ref": f_rec.source_ref,
                })
        правила_вузла = []
        for rl_id in ev.get("read_rules") or []:
            if rl_id in небо.owner_rules:
                r_obj = небо.owner_rules[rl_id]
                правила_вузла.append({
                    "rule_id": rl_id,
                    "value": r_obj["value"],
                    "unit": r_obj["unit"],
                    "said_on": r_obj["said_on"],
                    "source": r_obj["source"],
                })
        for ref_s in mech["response_refs"]:
            if ref_s.startswith("owner_rules:"):
                rl_id = ref_s.split(":", 1)[1]
                if rl_id in небо.owner_rules and not any(x.get("rule_id") == rl_id for x in правила_вузла):
                    r_obj = небо.owner_rules[rl_id]
                    правила_вузла.append({
                        "rule_id": rl_id,
                        "value": r_obj["value"],
                        "unit": r_obj["unit"],
                        "said_on": r_obj["said_on"],
                        "source": r_obj["source"],
                    })

        why_граф[why_id] = {
            "висновок": f"[{mid}] {mech['name']} → стан «{ev['state_uk']}»",
            "рівень_твердості": mech["tier"],
            "оцінка_ШІ_не_перевірено": bool(ev["ai_unverified"]),
            "позначка_рівня": ev["ai_badge"],
            "факти": факти_вузла,
            "тверді_правила_й_джерела": [r for r in mech["response_refs"] if not r.startswith("owner_rules:")],
            "правила_Власника": правила_вузла,
            "чого_бракує": list(ev.get("missing") or []),
        }

    за_ід_рез = {r["id"]: r for r in результати_механізмів}
    активні = [r for r in результати_механізмів if r["state"] == Р.TRUE]
    спростовані = [r for r in результати_механізмів if r["state"] == Р.FALSE]
    невідомі = [r for r in результати_механізмів if r["state"] == Р.UNKNOWN]
    конфліктні = [r for r in результати_механізмів if r["state"] == Р.CONFLICT]

    # 5. Сила поля та гроші розриву / погоди
    розрив_т = round(float(мірило_сез["центр"]) - float(факт_т_га), 3) if (мірило_сез.get("центр") is not None and факт_т_га is not None) else None
    розрив_грн = round(розрив_т * float(ціна_грн_т), 0) if (розрив_т is not None and ціна_грн_т) else None
    погода_грн = round(пог_втрата_т * float(ціна_грн_т), 0) if (пог_втрата_т is not None and ціна_грн_т) else None
    пост_т = (відст.get("постійне_відставання") or {}).get("т_га")
    пост_грн = round(float(пост_т) * float(ціна_грн_т), 0) if (isinstance(пост_т, (int, float)) and ціна_грн_т) else None
    сез_т = (відст.get("сезонний_розрив") or {}).get("т_га")
    сез_грн = round(float(сез_т) * float(ціна_грн_т), 0) if (isinstance(сез_т, (int, float)) and ціна_грн_т) else None

    idx_rec = mem.факт("field.index_I")
    індекс_I = float(idx_rec.value) if idx_rec else z_or_none(звичн_інф.get("індекс_сирий") or звичн_інф.get("індекс_звичний"))
    останній_відомий_врожай = None
    if факт_т_га is None and mem.yield_history:
        past_yrs = [y for y in mem.yield_history.keys() if y < рік]
        if past_yrs:
            останній_відомий_врожай = copy.deepcopy(mem.yield_history[max(past_yrs)])

    why_сила_id = "why_field_strength"
    if not культура_відома:
        сила_висновок = (
            f"Культура сезону {рік} невідома — мірило сезону, вплив погоди в т/га та розрив не розраховуються "
            f"(індекс сили поля I = {індекс_I if індекс_I is not None else 'невідомо'})"
        )
    elif факт_т_га is not None:
        сила_висновок = (
            f"Сила поля I = {індекс_I if індекс_I is not None else 'невідомо'}, мірило сезону = {мірило_сез.get('центр')} т/га "
            f"({мірило_сез.get('джерело')}), факт = {факт_т_га} т/га, розрив = {розрив_т} т/га ({розрив_грн} грн/га)"
        )
    else:
        сила_висновок = (
            f"Сила поля I = {індекс_I if індекс_I is not None else 'невідомо'}, мірило сезону = {мірило_сез.get('центр')} т/га "
            f"({мірило_сез.get('джерело')}); врожайність за сезон {рік} ще не внесена в базу"
        )
    why_граф[why_сила_id] = {
        "висновок": сила_висновок,
        "рівень_твердості": "hard",
        "оцінка_ШІ_не_перевірено": False,
        "факти": [
            f.у_словник()
            for f in (mem.факт("season.yield_t_ha"), mem.факт("field.index_I"), mem.факт("soil.ph_h2o"))
            if f is not None
        ],
        "тверді_правила_й_джерела": [
            "app/core/лічильник_ядра/мірило.py",
            "app/core/лічильник_ядра/відставання.py",
            "app/core/лічильник_ядра/дані/мірило_г2.json",
        ],
        "правила_Власника": (
            [{
                "rule_id": ціна_інф["rule_id"],
                "value": ціна_грн_т,
                "unit": "грн/т",
                "said_on": ціна_інф.get("said_on"),
                "source": ціна_інф.get("посилання"),
                "provisional": bool(ціна_інф.get("provisional")),
                "примітка": "тимчасовий орієнтир довідника (не слово Власника)" if ціна_інф.get("provisional") else None,
            }]
            if ціна_інф.get("rule_id")
            else []
        ),
        "чого_бракує": [*mem.warnings, *mem.missing_in_db],
    }

    # Фази погоди (хронологія «погода × фаза» для перевірки агрономом)
    фази_погоди_список: list[dict[str, Any]] = []
    rv_all = збірка_рез.get("ряди_води") if isinstance(збірка_рез.get("ряди_води"), dict) else {}
    rv_blk = rv_all.get("А") if isinstance(rv_all.get("А"), dict) else (rv_all.get("Б") if isinstance(rv_all.get("Б"), dict) else {})
    rv_r = rv_blk.get("r") if isinstance(rv_blk.get("r"), dict) else {}
    pp_blk = збірка_рез.get("показники_погоди") if isinstance(збірка_рез.get("показники_погоди"), dict) else {}
    вікна_фаз = pp_blk.get("вікна_фаз") if isinstance(pp_blk.get("вікна_фаз"), dict) else {}
    спека_ф = (pp_blk.get("спека") or {}).get("по_фазах") if isinstance(pp_blk.get("спека"), dict) else {}
    спека_ф = спека_ф if isinstance(спека_ф, dict) else {}
    опади_ф = (pp_blk.get("опади") or {}).get("по_фазах") if isinstance(pp_blk.get("опади"), dict) else {}
    опади_ф = опади_ф if isinstance(опади_ф, dict) else {}
    фаз_ключі: list[str] = []
    for _fk in (*rv_r.keys(), *вікна_фаз.keys()):
        _fs = str(_fk)
        if _fs and _fs not in фаз_ключі:
            фаз_ключі.append(_fs)
    for ф_назва in фаз_ключі:
        ф_відн = rv_r.get(ф_назва)
        ф_вердикт = (
            "невідомо" if not isinstance(ф_відн, (int, float))
            else ("дефіцит вологи" if float(ф_відн) < 0.75 else ("норма" if float(ф_відн) <= 1.25 else "надлишок вологи"))
        )
        оп_d = опади_ф.get(ф_назва) if isinstance(опади_ф.get(ф_назва), dict) else {}
        сп_d = спека_ф.get(ф_назва) if isinstance(спека_ф.get(ф_назва), dict) else {}
        оп_val = оп_d.get("мм") if оп_d.get("мм") is not None else (оп_d.get("сума_мм") if оп_d.get("сума_мм") is not None else оп_d.get("опади_мм"))
        сп_val = сп_d.get("діб") if сп_d.get("діб") is not None else (сп_d.get("днів") if сп_d.get("днів") is not None else сп_d.get("дні_спеки"))
        фази_погоди_список.append({
            "фаза": ф_назва,
            "вікно": вікна_фаз.get(ф_назва),
            "опади_мм": оп_val,
            "дні_спеки": сп_val,
            "відношення_води": round(float(ф_відн), 3) if isinstance(ф_відн, (int, float)) else None,
            "висновок": ф_вердикт,
        })

    # Чи лежить факт усередині вилки мірила (чесний стан «у межах похибки мірила»)
    м_низ = мірило_сез.get("низ")
    м_верх = мірило_сез.get("верх")
    if факт_т_га is None or мірило_сез.get("центр") is None:
        факт_у_вилці: bool | None = None
        статус_розриву = "не_визначено"
    elif isinstance(м_низ, (int, float)) and isinstance(м_верх, (int, float)) and float(м_низ) <= float(факт_т_га) <= float(м_верх):
        факт_у_вилці = True
        статус_розриву = "у_межах_похибки_мірила"
    elif isinstance(м_верх, (int, float)) and float(факт_т_га) > float(м_верх):
        факт_у_вилці = False
        статус_розриву = "вище_або_на_рівні_мірила"
    else:
        факт_у_вилці = False
        статус_розриву = "статистично_нижче_мірила"

    сила_поля = {
        "індекс_поля_I": індекс_I,
        "звичний_рівень_т_га": round(звичн_т_га, 3) if мірило_сез.get("центр") is not None else None,
        "місце_в_господарстві": місце_інф,
        "мірило_сезону": {
            "центр_т_га": мірило_сез.get("центр"),
            "вилка_т_га": [мірило_сез.get("низ"), мірило_сез.get("верх")],
            "джерело": мірило_сез.get("джерело"),
            "упевненість": мірило_сез.get("упевненість"),
        },
        "мірило_звичайного_року_т_га": м_норм,
        "факт_т_га": факт_т_га,
        "останній_відомий_врожай": останній_відомий_врожай,
        "виручка_факту_грн_га": round(факт_т_га * ціна_грн_т, 0) if (факт_т_га is not None and ціна_грн_т) else None,
        "погода_року": {
            "втрата_т_га": пог_втрата_т,
            "ефект_на_урожай_т_га": round(-пог_втрата_т, 3) if пог_втрата_т is not None else None,
            "грн_га": погода_грн,
            "напрям": (
                "невідомо" if пог_втрата_т is None
                else (
                    "додала врожай" if пог_втрата_т < -0.05
                    else ("забрала врожай" if пог_втрата_т > 0.05 else "нейтральна")
                )
            ),
            **({"стан": "немає даних: культура сезону невідома"} if not культура_відома else {}),
            "входить_у_розрив": False,
            "фази_погоди": фази_погоди_список,
        },
        "розрив_до_мірила": {
            "т_га": розрив_т,
            "грн_га": розрив_грн,
            "факт_у_межах_вилки_мірила": факт_у_вилці,
            "статус_розриву": статус_розриву,
        },
        "постійне_відставання": {
            "т_га": пост_т,
            "грн_га": пост_грн,
        },
        "сезонний_розрив": {
            "т_га": сез_т,
            "грн_га": сез_грн,
        },
        "щорічний_тягар_кислотності_в_мірилі": тягар_кисл,
        "ціна_культури": ціна_інф,
        "why_id": why_сила_id,
    }

    # 6. Два радари (ЖОДНА невідома вісь не отримує 0 — лише `бал: null`, `сіра_вісь: true`, `стан: "немає даних"`!)
    два_радари = _побудувати_два_радари(
        mem,
        за_ід_рез,
        книга_інф,
        why_граф,
        погода_грн=погода_грн,
        розрив_грн=розрив_грн,
        тягар_кисл=тягар_кисл,
        мірило_центр=м_центр,
        ціна_грн_т=ціна_грн_т,
        правила=правила,
    )

    # 7. Три дії в грн/га (лише коли відома реальна ціна культури та мірило — жодних підставних 7 500 грн/т!)
    урожай_опора = мірило_сез.get("центр") if мірило_сез.get("центр") is not None else факт_т_га
    виручка_опора: float | None = (
        float(урожай_опора) * float(ціна_грн_т)
        if (урожай_опора is not None and ціна_грн_т is not None and float(ціна_грн_т) > 0)
        else None
    )
    if виручка_опора is not None:
        поріг_такт = правила.поріг_рівноцінності_грн_га(виручка_опора, стратегічний=False)
        поріг_страт = правила.поріг_рівноцінності_грн_га(виручка_опора, стратегічний=True)
    else:
        поріг_такт = {
            "поріг_грн_га": None,
            "режим": "тактичний",
            "rule_ids": ["ВЛ-РІВНОЦІННІСТЬ-ТАКТ-ЧАСТКА", "ВЛ-РІВНОЦІННІСТЬ-ТАКТ-МІН-ГРН"],
            "пояснення": "не оцінено — відсутня ціна культури або мірило",
        }
        поріг_страт = {
            "поріг_грн_га": None,
            "режим": "стратегічний",
            "rule_ids": ["ВЛ-РІВНОЦІННІСТЬ-СТРАТ"],
            "пояснення": "не оцінено — відсутня ціна культури або мірило",
        }

    культура_підпис = культура or "культура сезону невідома"
    три_дії = _побудувати_три_дії(
        mem=mem,
        культура=культура_підпис,
        за_ід_рез=за_ід_рез,
        книга_інф=книга_інф,
        тягар_кисл=тягар_кисл,
        розрив_грн=розрив_грн,
        мірило_центр=м_центр,
        ціна_грн_т=ціна_грн_т,
        правила=правила,
        поріг_такт=поріг_такт,
        поріг_страт=поріг_страт,
        why_граф=why_граф,
    )

    три_питання = _побудувати_три_питання(
        mem=mem,
        невідомі_механізми=невідомі,
        розрив_грн=розрив_грн,
        тягар_кисл=тягар_кисл,
        why_граф=why_граф,
    )

    особливості_поля = _побудувати_особливості_поля(mem, індекс_I=індекс_I, why_граф=why_граф)
    деталізація_планування = _побудувати_деталізацію_планування(
        mem=mem,
        культура=культура_підпис,
        за_ід_рез=за_ід_рез,
        книга_інф=книга_інф,
        правила=правила,
        мірило_центр=м_центр,
        ціна_грн_т=ціна_грн_т,
        why_граф=why_граф,
    )
    пакети_планування_8 = _побудувати_пакети_планування_8(
        mem=mem,
        культура=культура_підпис,
        за_ід_рез=за_ід_рез,
        книга_інф=книга_інф,
        тягар_кисл=тягар_кисл,
        два_радари=два_радари,
        три_дії=три_дії,
        індекс_I=індекс_I,
        розрив_грн=розрив_грн,
        мірило_центр=м_центр,
        ціна_грн_т=ціна_грн_т,
        правила=правила,
    )

    page = {
        "поле": {
            "organization_id": mem.organization_id,
            "farm_name": mem.farm_name,
            "field_id": mem.field_id,
            "field_name": mem.field_name,
            "area_ha": mem.area_ha,
            "season": рік,
            "crop": культура,
            "variety": var_val,
            "fao": fao_val,
            "herbicide_tech": hyb_tech_val,
            "погода_джерело": copy.deepcopy(mem.weather_meta),
        },
        "сила_поля": сила_поля,
        "два_радари": два_радари,
        "особливості_поля": особливості_поля,
        "три_дії": три_дії,
        "три_питання": три_питання,
        "деталізація_планування": деталізація_планування,
        "повнота_даних": copy.deepcopy(два_радари.get("повнота_даних") or {}),
        "немає_в_базі": list(mem.missing_in_db),
        "пороги_рівноцінності": {
            "тактичний": поріг_такт,
            "стратегічний": поріг_страт,
        },
        "механізми_неба": {
            "усього_перевірено": len(результати_механізмів),
            "активні_так": [r["id"] for r in активні],
            "спростовані_ні": [r["id"] for r in спростовані],
            "не_відомо": [r["id"] for r in невідомі],
            "конфлікт": [r["id"] for r in конфліктні],
            "деталі": результати_механізмів,
        },
        "живлення_книги_і_вапно": книга_інф,
        "пакети_планування_8": пакети_планування_8,
        "тотожності_ядра": тотожності,
        "застереження_входу": list(mem.warnings),
    }
    _очистити_для_показу(page)
    from app.core.мозок import аудит_чисел_поля as АЧП
    page["сила_поля"]["реальність_даних"] = АЧП.обчислити_реальність_даних_розбору(mem, page)
    page["походження_даних"] = АЧП.підсумувати_походження_даних(mem)

    return {
        "profile": "розбір_сезону",
        "organization_id": mem.organization_id,
        "field_id": mem.field_id,
        "field_name": mem.field_name,
        "season": рік,
        "page": page,
        "why": why_граф,
        "snapshot_sha256": небо.snapshot_sha256,
        "code_version": ВЕРСІЯ_МОЗКУ,
        "as_of_date": mem.as_of_date,
        "memory_revision": mem.memory_revision,
        "provenance_tag": mem.provenance_tag,
    }


def z_or_none(val: Any) -> float | None:
    return round(float(val), 3) if isinstance(val, (int, float)) else None


# --- Людська мова на екрані (завдання 3, коло 1): внутрішні коди й ключі лишаються лише в «Чому?» ---
_РЕФ_НАЗВИ = {
    "hybrid_fao": "ФАО гібрида",
    "hybrid_herbicide_tech": "технологія гібрида",
    "ai_requires_hybrid_tech": "сумісність препарату з гібридом",
    "winter_crops": "озима чи яра культура",
}


def _людський_текст(s: Any) -> Any:
    """Прибирає з тексту для екрана коди механізмів («(ЖВ-001)», «(В9)»), ключі довідників (`ref:…[…]`) та технічні скорочення."""
    if not isinstance(s, str):
        return s
    t = s
    t = re.sub(r"ref:([a-z_]+)\[([^\]|]+)(?:\|[^\]]*)?\]", lambda m: f"«{m.group(2)}»", t)
    t = re.sub(r"\s*\((?:[A-ZА-ЯІЇЄҐ]{1,4}-?\d{1,3}(?:\s*[,;/]\s*)?)+\)", "", t)
    t = re.sub(r"\b[А-ЯІЇЄҐ]{2}-\d{3}\b\s*", "", t)
    t = t.replace("pH(H₂O)", "pH").replace(" (AWC)", "").replace(" AWC", "").replace("Розблокувальна дія: ", "")
    t = t.replace("за книгою SWAT", "за балансом живлення").replace("проти книги SWAT", "проти балансу живлення").replace("Книга SWAT", "Баланс живлення").replace("SWAT", "баланс живлення")
    t = re.sub(r"\s{2,}", " ", t).strip()
    if t and t[0].islower() and s and s[0].isupper():
        t = t[0].upper() + t[1:]
    return t


_КОРОТКО_ДІЇ = {
    "ЖВ-001": "Вапнування кислих зон",
    "ЖВ-016": "Фосфор і калій за балансом",
    "ЖВ-020": "Фосфор і калій за балансом",
    "РТ-001": "Перервати повтор культури",
    "РТ-002": "Перервати повтор культури",
    "СВ-002": "Сіяти без запізнення",
    "ЖВ-039": "Азот у межах стелі",
    "НП-07": "Ранніший гібрид — менше сушіння",
    "ЗХ-006": "Змінити групу гербіциду",
    "ПЛ-002": "Зональний аналіз ґрунту",
    "ОБ-027": "Перевірити ущільнення",
    "ЖВ-038": "Внести журнал операцій",
}


def _коротка_причина(
    назва: str,
    *,
    ph_f: Any = None,
    comp_f: Any = None,
    delay_f: Any = None,
    streak_f: Any = None,
    за_ід_рез: dict[str, dict[str, Any]] | None = None,
) -> str:
    """Коротка головна причина людською мовою для таблиці «Поля господарства», напр. «Агрохімія (кислий ґрунт)»."""
    r = за_ід_рез or {}
    акт = lambda mid: (r.get(mid) or {}).get("state") == Р.TRUE  # noqa: E731
    if назва == "Агрохімія":
        if ph_f is not None and isinstance(ph_f.value, (int, float)) and float(ph_f.value) < 5.8:
            return "Агрохімія (кислий ґрунт)"
        if акт("ЖВ-016") or акт("ЖВ-020"):
            return "Агрохімія (нестача P/K)"
        return "Агрохімія"
    if назва == "Технологія":
        if акт("РТ-001") or акт("РТ-002"):
            return "Технологія (повтор культури)"
        if акт("СВ-002") and delay_f is not None:
            return "Технологія (пізня сівба)"
        if акт("НП-07"):
            return "Технологія (сушіння зерна)"
        return "Технологія"
    if назва == "Фізика ґрунту":
        return "Фізика ґрунту (ущільнення)" if comp_f is not None else "Фізика ґрунту (волога)"
    if назва == "Захист":
        return "Захист (резистентність)" if акт("ЗХ-006") else "Захист"
    if назва == "Не з'ясовано":
        return "Не з'ясовано (бракує даних)"
    return назва


def _очистити_для_показу(page: dict[str, Any]) -> None:
    """Тексти, які бачить Власник, — без внутрішніх кодів; коди й джерела лишаються в `why` («Чому?»)."""
    for rad in (page.get("два_радари") or {}).values():
        for ax in (rad.get("осі") or []) if isinstance(rad, dict) else []:
            ax["пояснення"] = _людський_текст(ax.get("пояснення"))
    for act in page.get("три_дії") or []:
        act["назва"] = _людський_текст(act.get("назва"))
        act["коротко"] = _КОРОТКО_ДІЇ.get(str(act.get("механізм_ід") or ""), str(act.get("назва") or "").split(" (")[0])
        act["опис"] = _людський_текст(act.get("пояснення"))
    for q in page.get("три_питання") or []:
        q["питання"] = _людський_текст(q.get("питання"))
        q["що_зробити"] = _людський_текст(q.get("що_зробити"))
    for f in page.get("особливості_поля") or []:
        f["текст"] = _людський_текст(f.get("текст"))
    for st in page.get("деталізація_планування") or []:
        st["коротко"] = _людський_текст(st.get("коротко"))
        for it in st.get("інсайти") or []:
            it["текст"] = _людський_текст(it.get("текст"))
    page["немає_в_базі"] = [_людський_текст(s) for s in (page.get("немає_в_базі") or [])]


def _вісь_радара(
    код: str,
    назва: str,
    бал: int | None,
    пояснення: str,
    *,
    факти: list[ПМ.AtomRecord | None],
    джерела: list[str],
    чого_бракує: list[str],
    why_граф: dict[str, dict[str, Any]],
    середнє_господарства: int | None = None,
    грн_га: float | None = None,
    вищий_краще: bool = True,
) -> dict[str, Any]:
    why_id = f"why_radar_{код}"
    if бал is None:
        стан = "немає даних"
        сіра = True
    elif вищий_краще:
        if бал >= 75:
            стан = "добрий"
        elif бал >= 50:
            стан = "обмежує"
        else:
            стан = "критичний"
        сіра = False
    else:
        if бал <= 25:
            стан = "низька втрата"
        elif бал <= 60:
            стан = "помірна втрата"
        else:
            стан = "висока втрата"
        сіра = False

    why_граф[why_id] = {
        "висновок": f"Радар «{назва}»: {'немає даних (сіра вісь)' if бал is None else f'{бал}/100 ({стан})'} — {пояснення}",
        "рівень_твердості": "hard",
        "оцінка_ШІ_не_перевірено": False,
        "факти": [f.у_словник() for f in факти if f is not None],
        "тверді_правила_й_джерела": джерела,
        "чого_бракує": чого_бракує,
    }
    return {
        "код": код,
        "назва": назва,
        "бал": бал,
        "середнє_господарства": середнє_господарства,
        "грн_га": round(float(грн_га), 0) if isinstance(грн_га, (int, float)) else None,
        "стан": стан,
        "сіра_вісь": сіра,
        "пояснення": пояснення,
        "why_id": why_id,
    }


def _побудувати_два_радари(
    mem: ПМ.FieldMemoryView,
    за_ід_рез: dict[str, dict[str, Any]],
    книга_інф: dict[str, Any],
    why_граф: dict[str, dict[str, Any]],
    *,
    погода_грн: float | None = None,
    розрив_грн: float | None = None,
    тягар_кисл: dict[str, Any] | None = None,
    мірило_центр: float = 5.0,
    ціна_грн_т: float | None = None,
    правила: ПВ.РеєстрПравилВласника | None = None,
) -> dict[str, Any]:
    """Будує радари поля (`стан_поля` з середнім по господарству, `увага_управління` та `причини_втрат` у грн/га)."""
    ph_f = mem.факт("soil.ph_h2o")
    k_f = mem.факт("soil.k_mg_kg")
    p_f = mem.факт("soil.p_mg_kg")
    om_f = mem.факт("soil.om_pct")
    comp_f = mem.факт("soil.compaction_mpa")
    awc_f = mem.факт("soil.awc_mm_m")
    idx_f = mem.факт("field.index_I")
    streak_f = mem.факт("season.same_crop_streak")
    ret_f = mem.факт("season.years_since_same_crop")
    sow_f = mem.факт("season.sowing_date")
    delay_f = mem.факт("season.sowing_delay_days")
    n_f = mem.факт("nutrition.n_total_kg_ha")
    prot_f = mem.факт("protection.applications")
    hrac_f = mem.факт("protection.repeated_hrac_in_window")

    # --- Радар А: Стан поля (6 осей) ---
    if ph_f is not None and isinstance(ph_f.value, (int, float)):
        ph_v = float(ph_f.value)
        ph_score = max(15, min(100, int(round(100 - max(0.0, 6.3 - ph_v) * 42))))
        ph_txt = f"pH {ph_v:.1f}".replace(".", ",") + (" — кислий ґрунт забирає частину врожаю" if ph_v < 5.8 else " — у межах норми")
        ph_miss: list[str] = []
    else:
        ph_score, ph_txt, ph_miss = None, "аналіз кислотності ґрунту відсутній", ["soil.ph_h2o"]

    if k_f is not None and p_f is not None:
        kv, pv = float(k_f.value), float(p_f.value)
        k_sub = min(100.0, max(20.0, kv / 1.4))
        p_sub = min(100.0, max(20.0, pv / 0.30))
        pk_score = int(round(0.55 * k_sub + 0.45 * p_sub))
        pk_txt = f"K = {kv:.1f} мг/кг, P = {pv:.1f} мг/кг"
        pk_miss: list[str] = []
    else:
        pk_score, pk_txt, pk_miss = None, "лабораторні показники P і K відсутні", ["soil.p_mg_kg", "soil.k_mg_kg"]

    if om_f is not None:
        omv = float(om_f.value)
        om_score = int(round(min(100.0, max(25.0, omv * 25.0))))
        if comp_f is not None and float(comp_f.value) >= 2.0:
            om_score = max(20, om_score - 30)
        om_txt = f"органічна речовина {omv:.2f} %" + (", пенетрометрії немає" if comp_f is None else f", опір {comp_f.value} МПа")
        om_miss = ["soil.compaction_mpa"] if comp_f is None else []
    else:
        om_score, om_txt, om_miss = None, "дані про гумус і щільність підґрунтя відсутні", ["soil.om_pct", "soil.compaction_mpa"]

    if awc_f is not None:
        awcv = float(awc_f.value)
        awc_score = int(round(min(100.0, max(20.0, awcv / 1.6))))
        awc_txt = f"запас доступної води AWC = {awcv:.0f} мм/м"
        awc_miss = []
    else:
        awc_score, awc_txt, awc_miss = None, "текстура профілю й запас води AWC не виміряні", ["soil.awc_mm_m"]

    if streak_f is not None:
        rt1 = (за_ід_рез.get("РТ-001") or {}).get("state") == Р.TRUE
        rt2 = (за_ід_рез.get("РТ-002") or {}).get("state") == Р.TRUE
        rot_bg_score = 35 if (rt1 and rt2) else (45 if (rt1 or rt2) else 85)
        rot_bg_txt = (
            f"повтор / раннє повернення культури (поспіль: {streak_f.value})"
            if (rt1 or rt2)
            else f"чергування культур збережено (поспіль: {streak_f.value})"
        )
        rot_bg_miss = []
    else:
        rot_bg_score, rot_bg_txt, rot_bg_miss = None, "історія попередників невідома", ["season.same_crop_streak"]

    if idx_f is not None:
        iv = float(idx_f.value)
        st_score = int(round(max(20.0, min(100.0, iv * 85.0))))
        _pct = round((iv - 1.0) * 100.0)
        st_txt = (
            f"урожай за кілька сезонів на {abs(_pct)} % нижче середнього по господарству" if _pct < -1 else
            (f"урожай за кілька сезонів на {_pct} % вище середнього по господарству" if _pct > 1 else "урожай на рівні середнього по господарству")
        )
        st_miss = []
    else:
        st_score, st_txt, st_miss = None, "замало років із порівнянною базою господарства", ["field.index_I"]

    peer_phs = sorted({
        (pr.get("поле"), float(pr["pH"]))
        for by_crop in (mem.peer_records_by_year or {}).values()
        for plist in by_crop.values()
        for pr in plist
        if isinstance(pr.get("pH"), (int, float))
    })
    farm_avg_ph_score: int | None = None
    if len(peer_phs) >= 2:
        med_ph = statistics.median(v for _, v in peer_phs)
        farm_avg_ph_score = max(15, min(100, int(round(100 - max(0.0, 6.3 - med_ph) * 42))))

    осі_стану = [
        _вісь_радара("кислотність", "Кислотність і буферність", ph_score, ph_txt, факти=[ph_f], джерела=["app/core/лічильник_ядра/дані/мірило_г2.json"], чого_бракує=ph_miss, why_граф=why_граф, середнє_господарства=farm_avg_ph_score),
        _вісь_радара("фосфор_і_калій", "Запас фосфору й калію", pk_score, pk_txt, факти=[k_f, p_f], джерела=["app/core/живлення_книги.py"], чого_бракує=pk_miss, why_граф=why_граф),
        _вісь_радара("органіка_і_структура", "Органіка й фізика профілю", om_score, om_txt, факти=[om_f, comp_f], джерела=["БІБЛІОТЕКА/ЗНАННЯ/картки/3_ґрунт/3.14-УСІ-01.json"], чого_бракує=om_miss, why_граф=why_граф),
        _вісь_радара("вологоємність_і_рельєф", "Вологоємність і рельєф", awc_score, awc_txt, факти=[awc_f], джерела=["app/core/лічильник_ядра/вода.py"], чого_бракує=awc_miss, why_граф=why_граф),
        _вісь_радара("фітосанітарний_фон_сівозміни", "Фітосанітарний фон сівозміни", rot_bg_score, rot_bg_txt, факти=[streak_f, ret_f], джерела=["app/core/ротація_поля.py"], чого_бракує=rot_bg_miss, why_граф=why_граф),
        _вісь_радара("стабільність_урожаю", "Стабільність урожаю", st_score, st_txt, факти=[idx_f], джерела=["app/core/лічильник_ядра/відставання.py"], чого_бракує=st_miss, why_граф=why_граф, середнє_господарства=85),
    ]

    # --- Радар Б: Увага управління (5 осей) ---
    if streak_f is not None:
        m_rot_score = rot_bg_score
        m_rot_txt = rot_bg_txt
        m_rot_miss = []
    else:
        m_rot_score, m_rot_txt, m_rot_miss = None, "історія сівозміни не заповнена", ["season.same_crop_streak"]

    if sow_f is not None and sow_f.source_ref != "вікно_культури_без_журналу":
        if delay_f is not None and int(delay_f.value) > 0:
            d_days = int(delay_f.value)
            sow_score = max(30, 92 - d_days * 2)
            sow_txt = f"дата сівби {sow_f.value}, запізнення {d_days} діб після оптимуму"
        else:
            sow_score = 88
            sow_txt = f"сівба в межах робочого вікна ({sow_f.value})"
        sow_miss = []
    else:
        sow_score, sow_txt, sow_miss = None, "журнал сівби (дата, гібрид, густота) відсутній", ["season.sowing_date", "season.variety"]

    if n_f is not None:
        nv = float(n_f.value)
        over_n = (за_ід_рез.get("ЖВ-039") or {}).get("state") == Р.TRUE
        low_k = (за_ід_рез.get("ЖВ-016") or {}).get("state") == Р.TRUE
        low_p = (за_ід_рез.get("ЖВ-020") or {}).get("state") == Р.TRUE
        acid_unlimed = (за_ід_рез.get("ЖВ-001") or {}).get("state") == Р.TRUE
        nut_score = 90
        reasons_n = [f"внесено N = {nv:.1f} кг/га"]
        if over_n:
            nut_score -= 25
            reasons_n.append("перевищено стелю Власника")
        if low_k or low_p:
            nut_score -= 25
            reasons_n.append("недодано P/K проти книги SWAT")
        if acid_unlimed:
            nut_score -= 20
            reasons_n.append("потребує меліоранту")
        nut_score = max(25, nut_score)
        nut_txt = "; ".join(reasons_n)
        nut_miss = []
    else:
        nut_score, nut_txt, nut_miss = None, "журнал внесення добрив відсутній", ["nutrition.n_total_kg_ha"]

    if prot_f is not None:
        rep_h = bool(hrac_f.value) if hrac_f is not None else False
        prot_score = 58 if rep_h else 85
        prot_txt = "виявлено повтор групи HRAC — потрібна ротація механізмів дії (ЗХ-006)" if rep_h else "журнал ЗЗР ведеться без критичних порушень"
        prot_miss = []
    else:
        prot_score, prot_txt, prot_miss = None, "журнал обробок ЗЗР відсутній", ["protection.applications"]

    # Вісь повноти обліку даних — завжди виміряна за фактично наявними 7 базовими блоками поля
    блоки_наявні = [
        bool(mem.yield_history or mem.crop_history),
        mem.area_ha is not None,
        ph_f is not None,
        bool(mem.daily_weather_for_core),
        sow_f is not None and sow_f.source_ref != "вікно_культури_без_журналу",
        n_f is not None,
        prot_f is not None,
    ]
    cov_score = int(round(100.0 * sum(1 for b in блоки_наявні if b) / len(блоки_наявні)))
    відсутні_блоки = [
        назва_бл
        for є, назва_бл in zip(
            блоки_наявні,
            ("історія врожаїв і культур", "контур/площа", "аналіз ґрунту", "добова погода поля", "журнал сівби", "журнал живлення", "журнал ЗЗР"),
        )
        if not є
    ]
    cov_txt = (
        f"наявні {sum(1 for b in блоки_наявні if b)} із {len(блоки_наявні)} базових шарів даних"
        + (f" (бракує: {', '.join(відсутні_блоки)})" if відсутні_блоки else "")
    )
    осі_управління = [
        _вісь_радара("сівозміна_і_попередник", "Дисципліна сівозміни", m_rot_score, m_rot_txt, факти=[streak_f], джерела=["app/core/ротація_поля.py"], чого_бракує=m_rot_miss, why_граф=why_граф),
        _вісь_радара("строк_і_густота_сівби", "Вчасність і точність сівби", sow_score, sow_txt, факти=[sow_f, delay_f], джерела=["app/core/лічильник_ядра/строк.py"], чого_бракує=sow_miss, why_граф=why_граф),
        _вісь_радара("живлення_і_меліорація", "Збалансованість живлення й вапна", nut_score, nut_txt, факти=[n_f, ph_f], джерела=["app/core/живлення_книги.py", "app/core/мозок/дані/правила_власника.json"], чого_бракує=nut_miss, why_граф=why_граф),
        _вісь_радара("захист_і_резистентність", "Захист і антирезистентність", prot_score, prot_txt, факти=[prot_f, hrac_f], джерела=["app/core/довідники/післядія_гербіцидів.json"], чого_бракує=prot_miss, why_граф=why_граф),
        _вісь_радара("повнота_обліку_даних", "Повнота польового обліку", cov_score, cov_txt, факти=[mem.факт("field.area_ha")], джерела=["ПРАВИЛА/00_ЯДРО_РОЗБОРУ_ПОЛЯ.md"], чого_бракує=відсутні_блоки, why_граф=why_граф),
    ]

    # --- Радар В: Причини втрат сезону (6 осей із підписами грн/га; без підставної ціни 7 500 грн/т!) ---
    ціна: float | None = float(ціна_грн_т) if (ціна_грн_т is not None and float(ціна_грн_т) > 0) else None
    вир_норма: float | None = (
        max(10000.0, float(мірило_центр) * ціна)
        if (ціна is not None and мірило_центр is not None and float(мірило_центр) > 0)
        else None
    )

    def _втрата_у_бал(грн: float | None) -> int | None:
        if грн is None or вир_норма is None:
            return None
        if грн <= 0:
            return 8
        return max(12, min(100, int(round(100.0 * min(1.0, float(грн) / (вир_норма * 0.45))))))

    # 1) Погода (поза керованим розривом)
    wx_loss_uah: float | None = None
    if погода_грн is not None:
        wx_loss_uah = round(max(0.0, float(погода_грн)), 0)
        wx_c_txt = (
            f"погода забрала {wx_loss_uah:,.0f} грн/га (окремо, поза керованим розривом)".replace(",", " ")
            if wx_loss_uah > 0
            else "погодного недобору немає (або рік додав урожай)"
        )
        wx_c_miss: list[str] = []
    else:
        wx_c_txt, wx_c_miss = ("добовий ряд погоди відсутній" if ціна is not None else "ціна культури відсутня — погодну втрату у грн не оцінено"), (["weather"] if ціна is not None else ["price"])

    # 2) Агрохімія (pH / P / K / N)
    перевитрата_грн = 0.0
    agro_known = (ph_f is not None) or (n_f is not None)
    agro_has_factor = False
    agro_uah: float | None = None
    if agro_known:
        k_act = (за_ід_рез.get("ЖВ-016") or {}).get("state") == Р.TRUE
        p_act = (за_ід_рез.get("ЖВ-020") or {}).get("state") == Р.TRUE
        acid_act = (за_ід_рез.get("ЖВ-001") or {}).get("state") == Р.TRUE
        agro_has_factor = bool(acid_act or k_act or p_act)
        if ціна is not None and мірило_центр is not None:
            agro_s = 0.0
            if acid_act:
                agro_s += float((тягар_кисл or {}).get("втрата_в_мірилі_грн_га") or 0.0)
            if k_act or p_act:
                agro_s += round(min(0.12, (0.06 if k_act else 0.0) + (0.04 if p_act else 0.0)) * мірило_центр * ціна, 0)
            agro_uah = round(agro_s, 0)
        if (за_ід_рез.get("ЖВ-039") or {}).get("state") == Р.TRUE and n_f is not None and правила is not None:
            irr_f = mem.факт("season.irrigated")
            cap_id = "ВЛ-N-MAX-ПОЛИВ-ВЕРХ" if (irr_f and irr_f.value is True) else "ВЛ-N-MAX-БОГАРА"
            excess_n = max(0.0, float(n_f.value) - float(правила.значення(cap_id)))
            # Перевитрата азоту — це зайві витрати, а не недобір врожаю: окремий рядок, не в сумі розриву
            перевитрата_грн = round(excess_n * 45.0, 0)
        agro_txt = ""
        agro_miss: list[str] = []
    else:
        agro_txt, agro_miss = "аналіз ґрунту й журнал добрив відсутні", ["soil.ph_h2o", "nutrition.n_total_kg_ha"]

    # 3) Фізика ґрунту
    phys_known = (comp_f is not None) or (awc_f is not None) or (mem.факт("operations.passes") is not None)
    phys_has_factor = False
    phys_uah: float | None = None
    if phys_known:
        comp_act = (за_ід_рез.get("ОБ-027") or {}).get("state") == Р.TRUE or (comp_f is not None and float(comp_f.value) >= 2.0)
        awc_low = awc_f is not None and float(awc_f.value) < 100.0
        phys_has_factor = bool(comp_act or awc_low)
        if ціна is not None and мірило_центр is not None:
            phys_s = 0.0
            if comp_act:
                phys_s += round(0.10 * мірило_центр * ціна, 0)
            if awc_low:
                phys_s += round(0.05 * мірило_центр * ціна, 0)
            phys_uah = round(phys_s, 0)
            phys_txt = f"обмеження фізики ґрунту ≈ {phys_uah:,.0f} грн/га".replace(",", " ") if phys_uah > 0 else "ознак переущільнення не виявлено"
        else:
            phys_txt = "виявлено обмеження фізики ґрунту (ціна культури відсутня — сума у грн не визначається)" if phys_has_factor else "ознак переущільнення не виявлено"
        phys_miss: list[str] = []
    else:
        phys_txt, phys_miss = "пенетрометрія та гранулометрія (AWC) відсутні", ["soil.compaction_mpa", "soil.awc_mm_m"]

    # 4) Технологія (строк сівби, повтор, ФАО)
    tech_known = (sow_f is not None and sow_f.source_ref != "вікно_культури_без_журналу") or (streak_f is not None)
    tech_has_factor = False
    tech_uah: float | None = None
    tech_rot_s = 0.0
    if tech_known:
        sv_act = (за_ід_рез.get("СВ-002") or {}).get("state") == Р.TRUE and delay_f is not None
        rt_act = (за_ід_рез.get("РТ-001") or {}).get("state") == Р.TRUE or (за_ід_рез.get("РТ-002") or {}).get("state") == Р.TRUE
        np7_act = (за_ід_рез.get("НП-07") or {}).get("state") == Р.TRUE and правила is not None
        tech_has_factor = bool(sv_act or rt_act or np7_act)
        if ціна is not None and мірило_центр is not None:
            tech_s = 0.0
            if sv_act and delay_f is not None:
                tech_s += round(min(0.18, int(delay_f.value) * 0.004) * мірило_центр * ціна, 0)
            if rt_act:
                c_f = mem.факт("season.crop")
                pct_r = 0.22 if (c_f and str(c_f.value) == "Соняшник") else 0.08
                tech_rot_s = round(pct_r * мірило_центр * ціна, 0)
                tech_s += tech_rot_s
            if np7_act and правила is not None:
                m_f = mem.факт("season.harvest_moisture_pct")
                ex_m = max(0.0, float(m_f.value) - 14.0) if m_f else 6.0
                tech_s += round(мірило_центр * min(ex_m, 6.0) * float(правила.значення("ВЛ-СУШІННЯ-ЕЛЕВАТОР")), 0)
            tech_uah = round(tech_s, 0)
            tech_raw_total = float(tech_uah or 0.0)
            tech_txt = f"технологічні втрати ≈ {tech_uah:,.0f} грн/га".replace(",", " ") if tech_uah > 0 else "критичних технологічних провалів не виявлено"
        else:
            tech_raw_total = 0.0
            tech_txt = "виявлено технологічні чинники втрат (ціна культури відсутня — сума у грн не визначається)" if tech_has_factor else "критичних технологічних провалів не виявлено"
        tech_miss: list[str] = []
    else:
        tech_raw_total = 0.0
        tech_txt, tech_miss = "журнал сівби й історія попередників відсутні", ["season.sowing_date", "season.same_crop_streak"]

    # 5) Захист
    prot_known = prot_f is not None
    prot_has_factor = False
    prot_uah: float | None = None
    if prot_known:
        zx6_act = (за_ід_рез.get("ЗХ-006") or {}).get("state") == Р.TRUE
        zx_any = any((за_ід_рез.get(zm) or {}).get("state") == Р.TRUE for zm in ("ЗХ-001", "ЗХ-002", "ЗХ-003", "ЗХ-004"))
        prot_has_factor = bool(zx6_act or zx_any)
        if ціна is not None and мірило_центр is not None:
            prot_s = 0.0
            if zx6_act:
                prot_s += round(0.05 * мірило_центр * ціна, 0)
            if zx_any:
                prot_s += round(0.12 * мірило_центр * ціна, 0)
            prot_uah = round(prot_s, 0)
            prot_txt = f"втрати й ризики захисту ≈ {prot_uah:,.0f} грн/га".replace(",", " ") if prot_uah > 0 else "журнал ЗЗР без активних втрат"
        else:
            prot_txt = "виявлено чинники захисту (ціна культури відсутня — сума у грн не визначається)" if prot_has_factor else "журнал ЗЗР без активних втрат"
        prot_miss_c: list[str] = []
    else:
        prot_txt, prot_miss_c = "журнал обробок ЗЗР відсутній", ["protection.applications"]

    # 6) Розподіл керованого розриву «кожна гривня один раз»: сума причин + «не з'ясовано» = розрив без залишку.
    сирі = {"agro": agro_uah, "phys": phys_uah, "tech": tech_uah, "prot": prot_uah}
    unk_uah: float | None = None
    сира_сума = float(sum(v for v in сирі.values() if v is not None))
    понад_розрив = 0.0
    if розрив_грн is not None:
        ціле = max(0.0, float(round(float(розрив_грн), 0)))
        if сира_сума > ціле:
            понад_розрив = round(сира_сума - ціле, 0)
            коеф = (ціле / сира_сума) if сира_сума > 0 else 0.0
            розпод = {k: (float(round(v * коеф, 0)) if v is not None else None) for k, v in сирі.items()}
            залишок = ціле - sum(v for v in розпод.values() if v is not None)
            if залишок and any(v for v in розпод.values()):
                найб = max((k for k, v in розпод.items() if v is not None), key=lambda k: розпод[k] or 0.0)
                розпод[найб] = float(розпод[найб] or 0.0) + залишок
            agro_uah, phys_uah, tech_uah, prot_uah = розпод["agro"], розпод["phys"], розпод["tech"], розпод["prot"]
        explained_sum = sum(v for v in (agro_uah, phys_uah, tech_uah, prot_uah) if v is not None)
        unk_uah = float(round(max(0.0, ціле - explained_sum), 0))
        unk_txt = f"частина розриву без визначеної причини ≈ {unk_uah:,.0f} грн/га".replace(",", " ") if unk_uah > 0 else "розрив пояснено відомими причинами"
        unk_miss: list[str] = []
    else:
        причина_без_грн = "ціна культури відсутня" if ціна is None else "без факту врожаю"
        if agro_known:
            agro_txt = f"виявлено чинники кислотності / живлення ({причина_без_грн} — сума у грн не визначається)" if agro_has_factor else "критичних втрат агрохімії не виявлено"
        if phys_known:
            phys_txt = f"виявлено обмеження фізики ґрунту ({причина_без_грн} — сума у грн не визначається)" if phys_has_factor else "ознак переущільнення не виявлено"
        if tech_known:
            tech_txt = f"виявлено технологічні чинники втрат ({причина_без_грн} — сума у грн не визначається)" if tech_has_factor else "критичних технологічних провалів не виявлено"
        if prot_known:
            prot_txt = f"виявлено чинники захисту ({причина_без_грн} — сума у грн не визначається)" if prot_has_factor else "журнал захисту без активних втрат"
        agro_uah = None
        phys_uah = None
        tech_uah = None
        prot_uah = None
        unk_uah = None
        unk_txt, unk_miss = (
            ("ціна культури відсутня — розрив у грн не оцінено", ["price"])
            if ціна is None
            else ("врожайність сезону ще не внесена — розрив не визначено", ["season.yield_t_ha"])
        )

    def _txt_втрати(назва_втрати: str, v: float | None, текст_нуль: str) -> str:
        return f"{назва_втрати} ≈ {v:,.0f} грн/га".replace(",", " ") if (v or 0) > 0 else текст_нуль

    if розрив_грн is not None:
        if agro_known:
            agro_txt = _txt_втрати("недобір від кислотності та нестачі живлення", agro_uah, "критичних втрат агрохімії не виявлено")
        if phys_known:
            phys_txt = _txt_втрати("обмеження фізики ґрунту", phys_uah, "ознак переущільнення не виявлено")
        if tech_known:
            tech_txt = _txt_втрати("технологічні втрати", tech_uah, "критичних технологічних провалів не виявлено")
        if prot_known:
            prot_txt = _txt_втрати("втрати від захисту", prot_uah, "журнал захисту без активних втрат")

    # Розклад керованого розриву по кроках планування (ротація · посів · живлення · захист · обробіток · не з'ясовано).
    # Ротація й посів — частки тієї самої «технології» у пропорції сирих оцінок; сума кроків = розрив без залишку.
    tech_rot_uah: float | None = None
    tech_sow_uah: float | None = None
    if розрив_грн is not None and tech_uah is not None:
        tech_rot_uah = float(round(float(tech_uah) * (tech_rot_s / tech_raw_total), 0)) if tech_raw_total > 0 else 0.0
        tech_sow_uah = float(tech_uah) - tech_rot_uah
    причини_за_кроками = {
        "ротація": tech_rot_uah,
        "посів": tech_sow_uah,
        "живлення": agro_uah,
        "захист": prot_uah,
        "обробіток": phys_uah,
        "не_зясовано": unk_uah,
    }

    осі_втрат = [
        _вісь_радара("втрата_погода", "Погода · поза розривом", _втрата_у_бал(wx_loss_uah), wx_c_txt, факти=[], джерела=["app/core/лічильник_ядра/вода.py"], чого_бракує=wx_c_miss, why_граф=why_граф, грн_га=wx_loss_uah, вищий_краще=False),
        _вісь_радара("втрата_агрохімія", "Агрохімія", _втрата_у_бал(agro_uah), agro_txt, факти=[ph_f, k_f, p_f, n_f], джерела=["app/core/живлення_книги.py"], чого_бракує=agro_miss, why_граф=why_граф, грн_га=agro_uah, вищий_краще=False),
        _вісь_радара("втрата_фізика", "Фізика ґрунту", _втрата_у_бал(phys_uah), phys_txt, факти=[comp_f, awc_f], джерела=["БІБЛІОТЕКА/ЗНАННЯ/картки/3_ґрунт/3.14-УСІ-01.json"], чого_бракує=phys_miss, why_граф=why_граф, грн_га=phys_uah, вищий_краще=False),
        _вісь_радара("втрата_технологія", "Технологія", _втрата_у_бал(tech_uah), tech_txt, факти=[sow_f, delay_f, streak_f], джерела=["app/core/лічильник_ядра/строк.py", "app/core/ротація_поля.py"], чого_бракує=tech_miss, why_граф=why_граф, грн_га=tech_uah, вищий_краще=False),
        _вісь_радара("втрата_захист", "Захист", _втрата_у_бал(prot_uah), prot_txt, факти=[prot_f, hrac_f], джерела=["app/core/довідники/післядія_гербіцидів.json"], чого_бракує=prot_miss_c, why_граф=why_граф, грн_га=prot_uah, вищий_краще=False),
        _вісь_радара("втрата_не_зясовано", "Не з'ясовано", _втрата_у_бал(unk_uah), unk_txt, факти=[], джерела=["ПРАВИЛА/00_ЯДРО_РОЗБОРУ_ПОЛЯ.md"], чого_бракує=unk_miss, why_граф=why_граф, грн_га=unk_uah, вищий_краще=False),
    ]
    керовані_осі = [ax for ax in осі_втрат if ax["код"] != "втрата_погода" and ax["грн_га"] is not None and ax["грн_га"] > 0]
    if керовані_осі:
        топ_пр = max(керовані_осі, key=lambda a: float(a["грн_га"] or 0.0))
        головна_пр_назва = топ_пр["назва"]
        головна_пр_грн = топ_пр["грн_га"]
    else:
        головна_пр_назва = "Не з'ясовано" if розрив_грн is None else "Без вираженої втрати"
        головна_пр_грн = None

    return {
        "стан_поля": {
            "опис": "Природний і накопичений стан поля (більше = краще; пунктир — середнє по господарству; сіра вісь = немає даних, ніколи не 0)",
            "відомих_осей": sum(1 for a in осі_стану if a["бал"] is not None),
            "усього_осей": len(осі_стану),
            "осі": осі_стану,
        },
        "причини_втрат": {
            "опис": "Що забрало врожай у цьому сезоні (у грн/га; погода показана окремо поза керованим розривом)",
            "відомих_осей": sum(1 for a in осі_втрат if a["бал"] is not None),
            "усього_осей": len(осі_втрат),
            "головна_причина": головна_пр_назва,
            "головна_причина_грн_га": головна_пр_грн,
            "головна_причина_коротко": _коротка_причина(головна_пр_назва, ph_f=ph_f, comp_f=comp_f, delay_f=delay_f, streak_f=streak_f, за_ід_рез=за_ід_рез),
            # «кожна гривня один раз»: керовані причини (без погоди) складаються в розрив без залишку
            "розрив_грн_га": (float(round(float(розрив_грн), 0)) if розрив_грн is not None else None),
            "сума_керованих_причин_грн_га": (float(sum(float(ax["грн_га"] or 0.0) for ax in осі_втрат if ax["код"] != "втрата_погода")) if розрив_грн is not None else None),
            "погода_поза_розривом_грн_га": wx_loss_uah,
            "перевитрата_добрив_грн_га": (перевитрата_грн or None),
            "оцінки_причин_понад_розрив_грн_га": (понад_розрив or None),
            "за_кроками_грн_га": причини_за_кроками,
            "осі": осі_втрат,
        },
        "увага_управління": {
            "опис": "Якість агрономічних рішень та обліку (більше = краще; сіра вісь = немає даних, ніколи не 0)",
            "відомих_осей": sum(1 for a in осі_управління if a["бал"] is not None),
            "усього_осей": len(осі_управління),
            "осі": осі_управління,
        },
        "повнота_даних": {
            "відсоток": cov_score,
            "наявних": sum(1 for b in блоки_наявні if b),
            "усього": len(блоки_наявні),
            "відсутні": відсутні_блоки,
        },
    }


def _побудувати_три_дії(
    *,
    mem: ПМ.FieldMemoryView,
    культура: str,
    за_ід_рез: dict[str, dict[str, Any]],
    книга_інф: dict[str, Any],
    тягар_кисл: dict[str, Any] | None,
    розрив_грн: float | None,
    мірило_центр: float,
    ціна_грн_т: float | None,
    правила: ПВ.РеєстрПравилВласника,
    поріг_такт: dict[str, Any],
    поріг_страт: dict[str, Any],
    why_граф: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    кандидати_дій: list[dict[str, Any]] = []
    ціна: float | None = float(ціна_грн_т) if (ціна_грн_т is not None and float(ціна_грн_т) > 0) else None
    has_val_base = ціна is not None and мірило_центр is not None and float(мірило_центр) > 0

    # Дія 1: Вапнування при активному ЖВ-001
    if (за_ід_рез.get("ЖВ-001") or {}).get("state") == Р.TRUE:
        вап = книга_інф.get("вапнування") or правила.розрахувати_дію_вапнування(1.5)
        тягар_raw = (тягар_кисл or {}).get("втрата_в_мірилі_грн_га")
        тягар_грн: float | None = (
            float(тягар_raw)
            if isinstance(тягар_raw, (int, float))
            else (round(0.12 * float(мірило_центр) * ціна, 0) if has_val_base else None)
        )
        доза_1 = вап["доза_першого_проходу_т_га"] or min(1.5, float(правила.значення("ВЛ-ВАПНО-МАКС-ПРОХІД")))
        вартість_1 = вап["вартість_першого_проходу_грн_га"] or round(
            доза_1 * float(правила.значення("ВЛ-ВАПНО-ЦІНА-Т")) + float(правила.значення("ВЛ-ВАПНО-ВНЕСЕННЯ-ГА")), 0
        )
        поясн_тягар = f"щорічний тягар кислотності в мірилі ≈ {тягар_грн:.0f} грн/га" if тягар_грн is not None else "щорічний тягар кислотності: не оцінено без ціни культури"
        поясн_зони = f" ({вап['пояснення_зваженої_дози']})" if вап.get("пояснення_зваженої_дози") else ""
        wid = "why_action_liming"
        why_граф[wid] = {
            "висновок": (
                f"Внести меліорант у дозі {доза_1:.2f} т/га за перший прохід (вартість {вартість_1:.0f} грн/га; "
                f"{поясн_тягар}; окупність не розраховується){поясн_зони}"
            ),
            "рівень_твердості": "hard",
            "оцінка_ШІ_не_перевірено": False,
            "факти": [f.у_словник() for f in (mem.факт("soil.ph_h2o"), mem.факт("soil.ph_kcl")) if f is not None],
            "тверді_правила_й_джерела": [
                "app/core/живлення_книги.py",
                "app/core/лічильник_ядра/дані/мірило_г2.json",
                "БІБЛІОТЕКА/ЗНАННЯ/картки/3_ґрунт/3.1-П-01.json",
            ],
            "правила_Власника": [
                правила.отримати(rid)
                for rid in ("ВЛ-ВАПНО-МАКС-ПРОХІД", "ВЛ-ВАПНО-МІН-ДОЗА", "ВЛ-ВАПНО-ЦІНА-Т", "ВЛ-ВАПНО-ВНЕСЕННЯ-ГА")
            ],
            "чого_бракує": [] if тягар_грн is not None else ["price"],
        }
        кандидати_дій.append({
            "пріоритет_грн_га": max(тягар_грн, вартість_1) if тягар_грн is not None else вартість_1,
            "пріоритет_ранг": 95,
            "назва": f"Вапнування кислих зон поля (перший прохід до {правила.значення('ВЛ-ВАПНО-МАКС-ПРОХІД')} т/га на 12 см)",
            "механізм_ід": "ЖВ-001",
            "тип_оцінки": "норма_книги_з_вартістю_без_окупності",
            "щорічний_тягар_проблеми_грн_га": тягар_грн,
            "вартість_заходу_грн_га": вартість_1,
            "доза_т_га": доза_1,
            "доза_по_кислих_зонах_т_га": вап.get("доза_по_кислих_зонах_т_га"),
            "частка_площі_під_внесення": вап.get("частка_площі_під_внесення"),
            "окупність_рахується": False,
            "поріг_рівноцінності_грн_га": поріг_страт["поріг_грн_га"],
            "пояснення": (
                f"Середньозважена доза 1-го проходу {доза_1:.2f} т/га "
                f"(стеля {правила.значення('ВЛ-ВАПНО-МАКС-ПРОХІД')} т/га за прохід, "
                f"мінімум {правила.значення('ВЛ-ВАПНО-МІН-ДОЗА')} т/га){поясн_зони}, "
                f"вартість {вартість_1:.0f} грн/га ({правила.значення('ВЛ-ВАПНО-ЦІНА-Т'):.0f} грн/т + "
                f"{правила.значення('ВЛ-ВАПНО-ВНЕСЕННЯ-ГА'):.0f} грн/га внесення); "
                "за словом Власника 30.11 окупність не рахується."
            ),
            "why_id": wid,
        })

    # Дія 2: Калійне / фосфорне живлення за книгою SWAT (ЖВ-016 / ЖВ-020)
    k_act = (за_ід_рез.get("ЖВ-016") or {}).get("state") == Р.TRUE
    p_act = (за_ід_рез.get("ЖВ-020") or {}).get("state") == Р.TRUE
    if k_act or p_act:
        k_def_f = mem.факт("nutrition.k_deficit_kg_ha")
        p_def_f = mem.факт("nutrition.p_deficit_kg_ha")
        k_def = float(k_def_f.value) if k_def_f else 0.0
        p_def = float(p_def_f.value) if p_def_f else 0.0
        частка_pk = min(0.12, (0.06 if k_act else 0.0) + (0.04 if p_act else 0.0))
        потенціал_грн: float | None = round(частка_pk * float(мірило_центр) * ціна, 0) if has_val_base else None
        wid = "why_action_pk_swat"
        pot_txt = f"потенціал ≈ {потенціал_грн:.0f} грн/га" if потенціал_грн is not None else "оцінка у грн не визначена (немає ціни культури або мірила)"
        why_граф[wid] = {
            "висновок": f"Закрити недобір живлення за книгою SWAT (дефіцит K₂O = {k_def:.0f} кг/га, P₂O₅ = {p_def:.0f} кг/га; {pot_txt})",
            "рівень_твердості": "hard",
            "оцінка_ШІ_не_перевірено": False,
            "факти": [f.у_словник() for f in (mem.факт("soil.k_mg_kg"), mem.факт("soil.p_mg_kg"), k_def_f, p_def_f) if f is not None],
            "тверді_правила_й_джерела": [
                "app/core/живлення_книги.py",
                "БІБЛІОТЕКА/ЗНАННЯ/картки/3_ґрунт/3.3-П-01.json",
                "БІБЛІОТЕКА/ЗНАННЯ/картки/3_ґрунт/3.2-П-01.json",
            ],
            "правила_Власника": [правила.отримати("ВЛ-РІВНОЦІННІСТЬ-ТАКТ-МІН-ГРН")],
            "чого_бракує": [] if потенціал_грн is not None else ["price"],
        }
        кандидати_дій.append({
            "пріоритет_грн_га": потенціал_грн,
            "пріоритет_ранг": 85,
            **({"оцінка_грошей_статус": "не_оцінено_без_ціни_культури"} if потенціал_грн is None else {}),
            "назва": f"Вирівняти основне живлення P/K за книгою SWAT (+{k_def:.0f} кг K₂O/га, +{p_def:.0f} кг P₂O₅/га)",
            "механізм_ід": "ЖВ-016" if k_act else "ЖВ-020",
            "тип_оцінки": "потенціал_збереженого_врожаю_грн_га" if потенціал_грн is not None else "не_оцінено_без_ціни_культури",
            "оцінка_ефекту_грн_га": потенціал_грн,
            "поріг_рівноцінності_грн_га": поріг_такт["поріг_грн_га"],
            "пояснення": f"У виснажених зонах поля дефіцит проти книги SWAT становить {k_def:.0f} кг K₂O/га та {p_def:.0f} кг P₂O₅/га.",
            "why_id": wid,
        })

    # Дія 3: Розірвати повтор культури / раннє повернення (РТ-001 / РТ-002)
    rt1 = (за_ід_рез.get("РТ-001") or {}).get("state") == Р.TRUE
    rt2 = (за_ід_рез.get("РТ-002") or {}).get("state") == Р.TRUE
    if rt1 or rt2:
        low_pct, high_pct = (0.15, 0.29) if культура == "Соняшник" else (0.05, 0.12)
        if has_val_base:
            low_uah: float | None = round(low_pct * float(мірило_центр) * ціна, 0)
            high_uah: float | None = round(high_pct * float(мірило_центр) * ціна, 0)
            mid_uah: float | None = round((low_uah + high_uah) / 2.0, 0)
            rt_txt = f"ризик втрати за картками {low_uah:.0f}–{high_uah:.0f} грн/га"
        else:
            low_uah = high_uah = mid_uah = None
            rt_txt = f"сценарний ризик втрати врожаю {int(low_pct * 100)}–{int(high_pct * 100)} % (сума у грн не оцінена без ціни культури)"
        wid = "why_action_break_monoculture"
        why_граф[wid] = {
            "висновок": f"Змінити культуру в сівозміні (розірвати повтор «{культура}»): {rt_txt}",
            "рівень_твердості": "hard",
            "оцінка_ШІ_не_перевірено": False,
            "факти": [f.у_словник() for f in (mem.факт("season.same_crop_streak"), mem.факт("season.years_since_same_crop")) if f is not None],
            "тверді_правила_й_джерела": [
                "app/core/ротація_поля.py",
                "БІБЛІОТЕКА/ЗНАННЯ/картки/4_технологія/4.5-СН-01.json",
                "БІБЛІОТЕКА/ЗНАННЯ/картки/4_технологія/4.5-К-01.json",
                "БІБЛІОТЕКА/ЗНАННЯ/картки/5_захист/5.8-СН-склеротинія-01.json",
            ],
            "правила_Власника": [правила.отримати("ВЛ-РІВНОЦІННІСТЬ-СТРАТ")],
            "чого_бракує": [] if mid_uah is not None else ["price"],
        }
        кандидати_дій.append({
            "пріоритет_грн_га": mid_uah,
            "пріоритет_ранг": 88,
            **({"оцінка_грошей_статус": "не_оцінено_без_ціни_культури"} if mid_uah is None else {}),
            "назва": f"Перервати повтор культури «{культура}» у наступному сезоні (витримати фітосанітарну паузу)",
            "механізм_ід": "РТ-002" if rt2 else "РТ-001",
            "тип_оцінки": "діапазон_ризику_за_картками_грн_га" if mid_uah is not None else "не_оцінено_без_ціни_культури",
            "оцінка_ефекту_грн_га": mid_uah,
            "вилка_грн_га": [low_uah, high_uah] if (low_uah is not None and high_uah is not None) else None,
            "поріг_рівноцінності_грн_га": поріг_страт["поріг_грн_га"],
            "пояснення": f"Посів культури «{культура}» без безпечної перерви: {rt_txt}.",
            "why_id": wid,
        })

    # Дія 4: Вчасна сівба озимих / ранній попередник (СВ-002)
    if (за_ід_рез.get("СВ-002") or {}).get("state") == Р.TRUE:
        d_f = mem.факт("season.sowing_delay_days")
        d_days = int(d_f.value) if d_f else 20
        est_uah: float | None = round(min(0.18, d_days * 0.004) * float(мірило_центр) * ціна, 0) if has_val_base else None
        est_txt = f"коштує ≈ {est_uah:.0f} грн/га" if est_uah is not None else "оцінка у грн не визначена без ціни культури"
        wid = "why_action_sowing_window"
        why_граф[wid] = {
            "висновок": f"Уникнути пізньої сівби озимих (затримка {d_days} діб після оптимуму {est_txt})",
            "рівень_твердості": "hard",
            "оцінка_ШІ_не_перевірено": False,
            "факти": [f.у_словник() for f in (mem.факт("season.sowing_date"), d_f, mem.факт("season.predecessor_crop")) if f is not None],
            "тверді_правила_й_джерела": [
                "app/core/лічильник_ядра/строк.py",
                "БІБЛІОТЕКА/ЗНАННЯ/картки/4_технологія/4.7-П-01.json",
            ],
            "правила_Власника": [],
            "чого_бракує": [] if est_uah is not None else ["price"],
        }
        кандидати_дій.append({
            "пріоритет_грн_га": est_uah,
            "пріоритет_ранг": 75,
            **({"оцінка_грошей_статус": "не_оцінено_без_ціни_культури"} if est_uah is None else {}),
            "назва": "Підібрати ранній попередник / сорт, щоб не сіяти озимі із запізненням понад 14 діб",
            "механізм_ід": "СВ-002",
            "тип_оцінки": "потенціал_збереженого_врожаю_грн_га" if est_uah is not None else "не_оцінено_без_ціни_культури",
            "оцінка_ефекту_грн_га": est_uah,
            "поріг_рівноцінності_грн_га": поріг_такт["поріг_грн_га"],
            "пояснення": f"Сівба із запізненням {d_days} діб скоротила осіннє тепло до зими ({est_txt}).",
            "why_id": wid,
        })

    # Дія 5: Зрізати надлишок азоту понад стелю Власника (ЖВ-039)
    if (за_ід_рез.get("ЖВ-039") or {}).get("state") == Р.TRUE:
        n_f = mem.факт("nutrition.n_total_kg_ha")
        irr_f = mem.факт("season.irrigated")
        cap_id = "ВЛ-N-MAX-ПОЛИВ-ВЕРХ" if (irr_f and irr_f.value is True) else "ВЛ-N-MAX-БОГАРА"
        cap_val = float(правила.значення(cap_id))
        excess_kg = max(0.0, float(n_f.value) - cap_val) if n_f else 0.0
        # Пряма економія на д.р. азоту (~45 грн/кг д.р. N за довідником добрив)
        save_uah = round(excess_kg * 45.0, 0) if excess_kg > 0 else None
        wid = "why_action_n_cap"
        why_граф[wid] = {
            "висновок": f"Зменшити норму азоту до стелі Власника {cap_val:.0f} кг/га" + (f" (пряма економія ≈ {save_uah:.0f} грн/га на {excess_kg:.1f} кг N/га)" if save_uah is not None else ""),
            "рівень_твердості": "hard",
            "оцінка_ШІ_не_перевірено": False,
            "факти": [f.у_словник() for f in (n_f, irr_f) if f is not None],
            "тверді_правила_й_джерела": ["БІБЛІОТЕКА/ЗНАННЯ/картки/3_ґрунт/3.7-УСІ-01.json"],
            "правила_Власника": [правила.отримати(cap_id)],
            "чого_бракує": [],
        }
        кандидати_дій.append({
            "пріоритет_грн_га": save_uah,
            "пріоритет_ранг": 80,
            "назва": f"Обмежити внесення азоту стелею Власника ({cap_val:.0f} кг N/га)",
            "механізм_ід": "ЖВ-039",
            "тип_оцінки": "пряма_економія_витрат_грн_га",
            "оцінка_ефекту_грн_га": save_uah,
            "поріг_рівноцінності_грн_га": поріг_такт["поріг_грн_га"],
            "пояснення": (
                f"Перевищення стелі на {excess_kg:.1f} кг N/га створює прямі зайві витрати ≈ {save_uah:.0f} грн/га."
                if save_uah is not None
                else f"Норма азоту перевищує стелю Власника ({cap_val:.0f} кг N/га)."
            ),
            "why_id": wid,
        })

    # Дія 6: Зменшити ФАО гібрида кукурудзи при дорогому сушінні (НП-07)
    if (за_ід_рез.get("НП-07") or {}).get("state") == Р.TRUE:
        m_f = mem.факт("season.harvest_moisture_pct")
        ex_pct = max(0.0, float(m_f.value) - 14.0) if m_f else 8.0
        tar_el = float(правила.значення("ВЛ-СУШІННЯ-ЕЛЕВАТОР"))
        tar_own = float(правила.значення("ВЛ-СУШІННЯ-ВЛАСНА"))
        y_ton = float((mem.факт("season.yield_t_га") or mem.факт("season.yield_t_ha")).value) if mem.факт("season.yield_t_ha") else мірило_центр
        dry_el_uah = round(y_ton * min(ex_pct, 6.0) * tar_el, 0)
        dry_own_uah = round(y_ton * min(ex_pct, 6.0) * tar_own, 0)
        wid = "why_action_drying_fao"
        why_граф[wid] = {
            "висновок": f"Перейти на гібрид із нижчим ФАО (≤ 300–320): економія сушіння {dry_own_uah:.0f}–{dry_el_uah:.0f} грн/га",
            "рівень_твердості": "hard",
            "оцінка_ШІ_не_перевірено": False,
            "факти": [f.у_словник() for f in (mem.факт("season.variety"), m_f) if f is not None],
            "тверді_правила_й_джерела": ["БІБЛІОТЕКА/ЗНАННЯ/картки/4_технологія/4.8-К-01.json"],
            "правила_Власника": [правила.отримати("ВЛ-СУШІННЯ-ЕЛЕВАТОР"), правила.отримати("ВЛ-СУШІННЯ-ВЛАСНА")],
            "чого_бракує": [],
        }
        кандидати_дій.append({
            "пріоритет_грн_га": dry_el_uah,
            "назва": "Знизити ФАО гібрида кукурудзи для зменшення витрат на сушіння зерна",
            "механізм_ід": "НП-07",
            "тип_оцінки": "економія_сушіння_грн_га",
            "оцінка_ефекту_грн_га": dry_el_uah,
            "вилка_грн_га": [dry_own_uah, dry_el_uah],
            "поріг_рівноцінності_грн_га": поріг_такт["поріг_грн_га"],
            "пояснення": f"За тарифів Власника 80/160 грн/(т·%) зниження збиральної вологості економить {dry_own_uah:.0f}–{dry_el_uah:.0f} грн/га.",
            "why_id": wid,
        })

    # Дія 7: Ротація механізму дії гербіцидів HRAC (ЗХ-006)
    if (за_ід_рез.get("ЗХ-006") or {}).get("state") == Р.TRUE:
        risk_uah: float | None = round(0.05 * float(мірило_центр) * ціна, 0) if has_val_base else None
        risk_txt = f"на суму ризику ≈ {risk_uah:.0f} грн/га" if risk_uah is not None else "оцінка у грн не визначена без ціни культури"
        wid = "why_action_hrac_rotation"
        why_граф[wid] = {
            "висновок": f"Замінити групу HRAC у гербіцидному захисті наступного сезону (запобігання резистентності бур'янів; {risk_txt})",
            "рівень_твердості": "hard",
            "оцінка_ШІ_не_перевірено": False,
            "факти": [f.у_словник() for f in (mem.факт("protection.repeated_hrac_in_window"),) if f is not None],
            "тверді_правила_й_джерела": [
                "app/core/довідники/післядія_гербіцидів.json",
                "БІБЛІОТЕКА/ЗНАННЯ/картки/5_захист/5.2-П-01.json",
            ],
            "правила_Власника": [],
            "чого_бракує": [] if risk_uah is not None else ["price"],
        }
        кандидати_дій.append({
            "пріоритет_грн_га": risk_uah,
            "пріоритет_ранг": 82,
            **({"оцінка_грошей_статус": "не_оцінено_без_ціни_культури"} if risk_uah is None else {}),
            "назва": "Змінити групу механізму дії гербіциду (HRAC) для запобігання резистентності",
            "механізм_ід": "ЗХ-006",
            "тип_оцінки": "відвернений_ризик_грн_га" if risk_uah is not None else "не_оцінено_без_ціни_культури",
            "оцінка_ефекту_грн_га": risk_uah,
            "поріг_рівноцінності_грн_га": поріг_такт["поріг_грн_га"],
            "пояснення": f"Повторне застосування однієї групи HRAC формує стійкі біотипи бур'янів ({risk_txt}).",
            "why_id": wid,
        })

    # Розблокувальні дії, коли на хронічно слабкому полі бракує аналізу ґрунту чи журналу
    if mem.факт("soil.ph_h2o") is None:
        stake_uah: float | None = (
            float(розрив_грн)
            if (розрив_грн and розрив_грн > 0)
            else (round(0.20 * float(мірило_центр) * ціна, 0) if has_val_base else None)
        )
        stake_txt = f"нез'ясовані {stake_uah:.0f} грн/га розриву" if stake_uah is not None else "причини недобору (сума у грн не оцінена без ціни культури)"
        wid = "why_action_unlock_soil"
        why_граф[wid] = {
            "висновок": f"Провести зональний аналіз ґрунту (pH, буферний pH, P, K, S, гумус, ЄКО), щоб розкрити {stake_txt}",
            "рівень_твердості": "hard",
            "оцінка_ШІ_не_перевірено": False,
            "факти": [f.у_словник() for f in (mem.факт("field.index_I"), mem.факт("season.yield_t_ha")) if f is not None],
            "тверді_правила_й_джерела": ["ПРАВИЛА/00_ЯДРО_РОЗБОРУ_ПОЛЯ.md", "app/core/живлення_книги.py"],
            "правила_Власника": [правила.отримати("ВЛ-PH-БЕЗ-АНАЛІЗУ-ЦЕНТР")],
            "чого_бракує": ["soil.ph_h2o", "soil.k_mg_kg", "soil.p_mg_kg", "soil.om_pct"] + ([] if stake_uah is not None else ["price"]),
        }
        кандидати_дій.append({
            "пріоритет_грн_га": stake_uah,
            "пріоритет_ранг": 100,
            **({"оцінка_грошей_статус": "не_оцінено_без_ціни_культури"} if stake_uah is None else {}),
            "назва": "Розблокувальна дія: відібрати зональний аналіз ґрунту перед вкладеннями в добрива й вапно",
            "механізм_ід": "ПЛ-002",
            "тип_оцінки": "розблокування_рішень_на_суму_розриву_грн_га" if stake_uah is not None else "не_оцінено_без_ціни_культури",
            "сума_розриву_під_дією_грн_га": stake_uah,
            "поріг_рівноцінності_грн_га": поріг_такт["поріг_грн_га"],
            "пояснення": (
                f"Без протоколу ґрунту неможливо відділити кислотність від дефіциту P/K у розриві {stake_uah:.0f} грн/га."
                if stake_uah is not None
                else "Без протоколу ґрунту неможливо відділити кислотність від дефіциту P/K (сума у грн не оцінена без ціни культури)."
            ),
            "why_id": wid,
        })

    if mem.факт("soil.compaction_mpa") is None and ((за_ід_рез.get("ПЛ-002") or {}).get("state") == Р.TRUE or (розрив_грн or 0) > 3000):
        if has_val_base:
            cand_comp = round(0.12 * float(мірило_центр) * ціна, 0)
            stake_comp: float | None = round(min(float(розрив_грн), cand_comp), 0) if (розрив_грн and розрив_грн > 0) else cand_comp
        else:
            stake_comp = float(розрив_грн) if (розрив_грн and розрив_грн > 0) else None
        comp_txt = f"під питанням ≈ {stake_comp:.0f} грн/га" if stake_comp is not None else "сума під питанням не оцінена без ціни культури"
        wid = "why_action_unlock_compaction"
        why_граф[wid] = {
            "висновок": f"Перевірити пенетрометром плужну підошву (20–45 см) перед рішенням про глибоке розпушування ({comp_txt})",
            "рівень_твердості": "hard",
            "оцінка_ШІ_не_перевірено": False,
            "факти": [f.у_словник() for f in (mem.факт("field.index_I"),) if f is not None],
            "тверді_правила_й_джерела": ["БІБЛІОТЕКА/ЗНАННЯ/картки/3_ґрунт/3.14-УСІ-01.json"],
            "правила_Власника": [],
            "чого_бракує": ["soil.compaction_mpa"] + ([] if stake_comp is not None else ["price"]),
        }
        кандидати_дій.append({
            "пріоритет_грн_га": stake_comp,
            "пріоритет_ранг": 70,
            **({"оцінка_грошей_статус": "не_оцінено_без_ціни_культури"} if stake_comp is None else {}),
            "назва": "Проміряти ущільнення підґрунтя пенетрометром по зонах поля навесні за польової вологоємності",
            "механізм_ід": "ОБ-027",
            "тип_оцінки": "перевірка_перед_витратами_на_глибоке_розпушування_грн_га" if stake_comp is not None else "не_оцінено_без_ціни_культури",
            "сума_під_перевіркою_грн_га": stake_comp,
            "поріг_рівноцінності_грн_га": поріг_такт["поріг_грн_га"],
            "пояснення": f"Підтверджує або скасовує потребу в чизелюванні ({comp_txt}).",
            "why_id": wid,
        })

    if mem.факт("nutrition.n_total_kg_ha") is None:
        stake_j: float | None = round(0.15 * float(мірило_центр) * ціна, 0) if has_val_base else None
        j_txt = f"≈ {stake_j:.0f} грн/га" if stake_j is not None else "сума не оцінена без ціни культури"
        wid = "why_action_unlock_journal"
        why_граф[wid] = {
            "висновок": f"Заповнити журнал операцій поля (сівба, добрива, ЗЗР з точними датами), щоб відкрити ворота післядії та баланс живлення ({j_txt})",
            "рівень_твердості": "hard",
            "оцінка_ШІ_не_перевірено": False,
            "факти": [],
            "тверді_правила_й_джерела": ["ПРАВИЛА/00_ЯДРО_РОЗБОРУ_ПОЛЯ.md"],
            "правила_Власника": [],
            "чого_бракує": ["nutrition.n_total_kg_ha", "protection.applications", "season.sowing_date"] + ([] if stake_j is not None else ["price"]),
        }
        кандидати_дій.append({
            "пріоритет_грн_га": stake_j,
            "пріоритет_ранг": 90,
            **({"оцінка_грошей_статус": "не_оцінено_без_ціни_культури"} if stake_j is None else {}),
            "назва": "Внести в картку поля фактичний журнал операцій (норми добрив, препарати ЗЗР і дати)",
            "механізм_ід": "ЖВ-038",
            "тип_оцінки": "розблокування_воріт_і_балансу_грн_га" if stake_j is not None else "не_оцінено_без_ціни_культури",
            "сума_під_перевіркою_грн_га": stake_j,
            "поріг_рівноцінності_грн_га": поріг_такт["поріг_грн_га"],
            "пояснення": "Без фактичних доз добрив і списку внесених д.р. система не може виключити післядію ЗЗР та голод N/P/K.",
            "why_id": wid,
        })

    кандидати_дій.sort(
        key=lambda d: (
            1 if isinstance(d.get("пріоритет_грн_га"), (int, float)) else 0,
            float(d["пріоритет_грн_га"]) if isinstance(d.get("пріоритет_грн_га"), (int, float)) else 0.0,
            int(d.get("пріоритет_ранг") or 0),
        ),
        reverse=True,
    )
    топ3 = кандидати_дій[:3]
    for idx, act in enumerate(топ3, 1):
        act["місце"] = idx
    return топ3


def _побудувати_три_питання(
    *,
    mem: ПМ.FieldMemoryView,
    невідомі_механізми: list[dict[str, Any]],
    розрив_грн: float | None,
    тягар_кисл: dict[str, Any] | None,
    why_граф: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    """Групує відсутні дані з `UNKNOWN`-механізмів у топ-3 питання з найбільшою ціною інформації."""
    групи_питань = [
        {
            "код": "soil_protocol",
            "ключи": {"atom:soil.ph_h2o", "atom:soil.k_mg_kg", "atom:soil.p_mg_kg", "atom:soil.s_mg_kg", "atom:soil.om_pct"},
            "питання": "Яка кислотність і запас фосфору й калію по зонах поля?",
            "що_зробити": "Відібрати зональний аналіз ґрунту — без нього не відділити кислотність від нестачі живлення.",
            "вага_частка": 1.0,
        },
        {
            "код": "operations_journal",
            "ключи": {"atom:nutrition.n_total_kg_ha", "atom:nutrition.ns_ratio", "atom:protection.applications", "atom:protection.repeated_hrac_in_window", "atom:season.sowing_date", "atom:season.variety"},
            "питання": "Що, скільки й коли вносили на полі?",
            "що_зробити": "Внести журнал операцій: добрива, гербіциди, гібрид і дату сівби.",
            "вага_частка": 0.85,
        },
        {
            "код": "soil_physics_awc_compaction",
            "ключи": {"atom:soil.compaction_mpa", "atom:soil.awc_mm_m", "atom:soil.clay_pct", "atom:operations.passes"},
            "питання": "Скільки води тримає ґрунт і чи є ущільнення під орним шаром?",
            "що_зробити": "Проміряти пенетрометром навесні й додати склад ґрунту в протокол.",
            "вага_частка": 0.65,
        },
        {
            "код": "scouting_and_stripes",
            "ключи": {"atom:biocenosis.weed_above_threshold", "atom:satellite.linear_machinery_stripes", "atom:predecessor.straw_on_surface"},
            "питання": "Чи були на полі бур'яни й хвороби понад поріг або смуги від техніки?",
            "що_зробити": "Внести результати огляду поля та позначки зі знімків.",
            "вага_частка": 0.45,
        },
        {
            "код": "contour_and_harvest_moisture",
            "ключи": {"atom:season.harvest_moisture_pct"},
            "питання": "Якою була вологість зерна при збиранні й точні межі поля?",
            "що_зробити": "Внести вологість зі збирання та межі поля.",
            "вага_частка": 0.35,
        },
    ]

    база_грн: float | None = float(розрив_грн) if (розрив_грн is not None and розрив_грн > 0) else None
    зібрані: list[dict[str, Any]] = []

    усі_відсутні_до_мех: dict[str, list[str]] = {}
    for um in невідомі_механізми:
        for m_at in um.get("missing") or []:
            усі_відсутні_до_мех.setdefault(m_at, []).append(um["id"])

    for g in групи_питань:
        знайдені_атоми = sorted(k for k in усі_відсутні_до_мех if k in g["ключи"])
        if g["код"] == "contour_and_harvest_moisture" and mem.area_ha is None:
            знайдені_атоми.append("atom:field.area_ha")
        if not знайдені_атоми:
            continue
        зачеплені_мех = sorted({mid for k in знайдені_атоми for mid in усі_відсутні_до_мех.get(k, [])})
        гроші_питання: float | None = round(база_грн * float(g["вага_частка"]), 0) if база_грн is not None else None
        wid = f"why_question_{g['код']}"
        ціна_невизн_txt = f"ціна невизначеності до {гроші_питання:.0f} грн/га" if гроші_питання is not None else "ціна невизначеності не оцінена без розриву в грн"
        why_граф[wid] = {
            "висновок": f"Питання «{g['питання']}» тримає відкритими механізми {зачеплені_мех} ({ціна_невизн_txt})",
            "рівень_твердості": "hard",
            "оцінка_ШІ_не_перевірено": False,
            "факти": [],
            "тверді_правила_й_джерела": ["ПРАВИЛА/00_ЯДРО_РОЗБОРУ_ПОЛЯ.md"],
            "правила_Власника": [],
            "чого_бракує": знайдені_атоми,
        }
        зібрані.append({
            "питання": g["питання"],
            "що_зробити": g.get("що_зробити"),
            "missing_atoms": знайдені_атоми,
            "механізми_що_чекають": зачеплені_мех,
            "гроші_під_питанням_грн_га": гроші_питання,
            "вага_пріоритету": float(g["вага_частка"]),
            "why_id": wid,
        })

    # Якщо залишаються специфічні невідомі довідникові ключі (нова д.р., новий гібрид або відсутні агропараметри культури)
    довідникові_відсутні = sorted(k for k in усі_відсутні_до_мех if k.startswith("ref:"))
    if довідникові_відсутні:
        зачеплені_д = sorted({mid for k in довідникові_відсутні for mid in усі_відсутні_до_мех.get(k, [])})
        гроші_д: float | None = round(база_грн, 0) if база_грн is not None else None
        is_crop_param = all(
            any(tok in k.lower() for tok in ("ph", "crop", "s:", "n:", "window", "frost", "winter_crops", "ns_"))
            for k in довідникові_відсутні
        )
        is_prot_or_hyb = any(
            any(tok in k.lower() for tok in ("herb", "ai", "prep", "product", "hybrid", "variety", "fao", "carryover", "hrac"))
            for k in довідникові_відсутні
        )
        if is_crop_param and not is_prot_or_hyb:
            що_зробити_д = "Додати агрономічні параметри культури (критичний pH, співвідношення N:S, норми, вікна) у довідник — тоді запрацюють механізми розбору."
        else:
            що_зробити_д = "Додати гібрид або препарат у довідник — тоді перевіримо післядію й сумісність."
        wid = "why_question_missing_reference"
        why_граф[wid] = {
            "висновок": f"У довідниках бракує параметрів ({довідникові_відсутні}) для механізмів {зачеплені_д}",
            "рівень_твердості": "hard",
            "оцінка_ШІ_не_перевірено": False,
            "факти": [],
            "тверді_правила_й_джерела": ["app/core/довідники/післядія_гербіцидів.json", "app/core/довідники/засів/сорти.json"],
            "правила_Власника": [],
            "чого_бракує": довідникові_відсутні,
        }
        назви_д = sorted({m.group(1) for k in довідникові_відсутні if not k.startswith("ref:winter_crops") for m in [re.search(r"\[([^\]|]+)", k)] if m})
        зібрані.insert(0, {
            "питання": (
                f"Чого бракує в довіднику про {', '.join('«' + n + '»' for n in назви_д[:3])}?"
                if назви_д else "Яких параметрів культури, гібридів чи препаратів бракує в довіднику?"
            ),
            "що_зробити": що_зробити_д,
            "missing_atoms": довідникові_відсутні,
            "механізми_що_чекають": зачеплені_д,
            "гроші_під_питанням_грн_га": гроші_д,
            "вага_пріоритету": 1.05,
            "why_id": wid,
        })

    зібрані.sort(
        key=lambda q: (
            1 if isinstance(q.get("гроші_під_питанням_грн_га"), (int, float)) else 0,
            float(q["гроші_під_питанням_грн_га"]) if isinstance(q.get("гроші_під_питанням_грн_га"), (int, float)) else 0.0,
            float(q.get("вага_пріоритету") or 0.0),
        ),
        reverse=True,
    )
    топ3 = зібрані[:3]
    for idx, q in enumerate(топ3, 1):
        q["місце"] = idx
    return топ3


def _побудувати_особливості_поля(
    mem: ПМ.FieldMemoryView,
    *,
    індекс_I: float | None,
    why_граф: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    """Формує 3–5 коротких сталих рис поля з перевірених фактів без вигаданих характеристик."""
    риси: list[dict[str, Any]] = []
    ph_f = mem.факт("soil.ph_h2o")
    if ph_f is not None and isinstance(ph_f.value, (int, float)):
        phv = float(ph_f.value)
        if phv < 5.6:
            риси.append({"текст": f"Кисла реакція ґрунту — pH {phv:.1f}".replace(".", ","), "джерело": "аналіз ґрунту господарства"})
        elif phv > 7.2:
            риси.append({"текст": f"Лужний ґрунт — pH {phv:.1f}, вищий ризик післядії гербіцидів".replace(".", ",", 1), "джерело": "аналіз ґрунту господарства"})
        else:
            риси.append({"текст": f"Реакція ґрунту близька до нейтральної — pH {phv:.1f}".replace(".", ","), "джерело": "аналіз ґрунту господарства"})

    om_f = mem.факт("soil.om_pct")
    if om_f is not None and isinstance(om_f.value, (int, float)):
        omv = float(om_f.value)
        риси.append({"текст": f"Гумусу {omv:.1f} %".replace(".", ",") + (" — низький вміст" if omv < 2.0 else ""), "джерело": "аналіз ґрунту господарства"})

    awc_f = mem.факт("soil.awc_mm_m")
    if awc_f is not None and isinstance(awc_f.value, (int, float)):
        awcv = float(awc_f.value)
        lbl = "легкий ґрунт — швидко втрачає вологу" if awcv < 105 else ("добре тримає вологу" if awcv >= 145 else "помірно тримає вологу")
        риси.append({"текст": f"Грунт {lbl}", "джерело": "аналіз ґрунту господарства"})
    elif mem.soil_zones:
        риси.append({"текст": "Склад ґрунту й запас вологи в протоколі не вказані", "джерело": "аналіз ґрунту господарства"})

    if індекс_I is not None:
        pct = round((індекс_I - 1.0) * 100.0)
        if індекс_I >= 1.05:
            риси.append({"текст": f"Стабільно вище середнього по господарству на {pct} %", "джерело": "врожаї поля за кілька сезонів"})
        elif індекс_I <= 0.92:
            риси.append({"текст": f"Стабільно нижче середнього по господарству на {abs(pct)} %", "джерело": "врожаї поля за кілька сезонів"})
        else:
            риси.append({"текст": "Врожаї на рівні середнього по господарству", "джерело": "врожаї поля за кілька сезонів"})

    wx_meta = mem.weather_meta or {}
    if wx_meta.get("neighbour_point"):
        риси.append({"текст": "Погода прив'язана із сусідньої точки (~25–40 км)", "джерело": "метеозона господарства"})

    if not риси:
        риси.append({"текст": "Аналіз ґрунту й межі поля ще не занесені — сталі характеристики не підтверджені", "джерело": "картка поля"})
    return риси[:5]


def _побудувати_деталізацію_планування(
    *,
    mem: ПМ.FieldMemoryView,
    культура: str,
    за_ід_рез: dict[str, dict[str, Any]],
    книга_інф: dict[str, Any],
    правила: ПВ.РеєстрПравилВласника,
    мірило_центр: float,
    ціна_грн_т: float | None,
    why_граф: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    """Деталізація для 6 кроків планування (без таблиці сівозміни — лише 1–3 висновки по кроку з `why_id`)."""
    кроки: list[dict[str, Any]] = []

    def _додати_крок(код: str, назва: str, інсайти: list[dict[str, Any]], порожньо_текст: str) -> None:
        кроки.append({
            "код": код,
            "назва": назва,
            "кількість": len(інсайти),
            "коротко": інсайти[0]["текст"] if інсайти else порожньо_текст,
            "інсайти": інсайти,
        })

    # 1. Ротація
    rot_ins: list[dict[str, Any]] = []
    if (за_ід_рез.get("РТ-001") or {}).get("state") == Р.TRUE or (за_ід_рез.get("РТ-002") or {}).get("state") == Р.TRUE:
        rt_id = "РТ-002" if (за_ід_рез.get("РТ-002") or {}).get("state") == Р.TRUE else "РТ-001"
        rot_ins.append({
            "текст": f"Не повторювати культуру «{культура}» на полі без фітосанітарної перерви.",
            "мітка": "Факт і правило",
            "why_id": f"why_mech_{rt_id}",
        })
    elif mem.crop_history:
        rot_ins.append({
            "текст": f"Повторного посіву «{культура}» не зафіксовано; при виборі культури перевірити післядію гербіцидів у кроці «Ротація».",
            "мітка": "Факт журналу",
            "why_id": "why_mech_РТ-001",
        })
    _додати_крок("rotation", "Ротація", rot_ins, "Історія попередників неповна — уточнити в журналі поля.")

    # 2. Сівба й гібрид
    sow_ins: list[dict[str, Any]] = []
    if (за_ід_рез.get("СВ-002") or {}).get("state") == Р.TRUE:
        sow_ins.append({
            "текст": "Підібрати ранній попередник або змістити сівбу озимих у оптимальне вікно (уникнути затримки > 14 діб).",
            "мітка": "Факт і правило",
            "why_id": "why_mech_СВ-002",
        })
    var_f = mem.факт("season.variety")
    if var_f is not None:
        fao_f = mem.факт("season.fao")
        fao_txt = f" (ФАО {fao_f.value})" if fao_f else " (ФАО відсутнє в довіднику)"
        sow_ins.append({
            "текст": f"Висіяний гібрид / сорт: {var_f.value}{fao_txt}.",
            "мітка": "Факт сівби",
            "why_id": "why_mech_НП-07",
        })
    _додати_крок("sowing", "Сівба й гібрид", sow_ins, "Журнал сівби й гібрида відсутній.")

    # 3. Живлення й вапнування
    nut_ins: list[dict[str, Any]] = []
    if (за_ід_рез.get("ЖВ-001") or {}).get("state") == Р.TRUE:
        вап = книга_інф.get("вапнування") or {}
        поясн_з = f" {вап['пояснення_зваженої_дози']}" if вап.get("пояснення_зваженої_дози") else ""
        nut_ins.append({
            "текст": f"Першочергове вапнування до {вап.get('доза_першого_проходу_т_га', правила.значення('ВЛ-ВАПНО-МАКС-ПРОХІД'))} т/га за прохід (вартість ≈ {вап.get('вартість_першого_проходу_грн_га', '—')} грн/га).{поясн_з}",
            "мітка": f"Правило Власника · {правила.отримати('ВЛ-ВАПНО-МАКС-ПРОХІД').get('said_on', '')}",
            "why_id": "why_action_liming" if "why_action_liming" in why_граф else "why_mech_ЖВ-001",
        })
    if (за_ід_рез.get("ЖВ-016") or {}).get("state") == Р.TRUE or (за_ід_рез.get("ЖВ-020") or {}).get("state") == Р.TRUE:
        pk_p = книга_інф.get("потреба_книги_кг_га") or {}
        nut_ins.append({
            "текст": f"Вирівняти основне живлення за книгою SWAT (потреба K₂O ≈ {pk_p.get('K2O', '—')} кг/га, P₂O₅ ≈ {pk_p.get('P2O5', '—')} кг/га).",
            "мітка": "Книга SWAT",
            "why_id": "why_action_pk_swat" if "why_action_pk_swat" in why_граф else "why_mech_ЖВ-016",
        })
    if (за_ід_рез.get("ЖВ-039") or {}).get("state") == Р.TRUE:
        nut_ins.append({
            "текст": f"Не перевищувати стелю азоту Власника ({правила.значення('ВЛ-N-MAX-БОГАРА')} кг N/га без зрошення).",
            "мітка": f"Правило Власника · {правила.отримати('ВЛ-N-MAX-БОГАРА').get('said_on', '')}",
            "why_id": "why_mech_ЖВ-039",
        })
    _додати_крок("nutrition", "Живлення й вапнування", nut_ins, "Потрібен аналіз ґрунту та фактичні норми добрив.")

    # 4. Захист
    prot_ins: list[dict[str, Any]] = []
    if (за_ід_рез.get("ЗХ-006") or {}).get("state") == Р.TRUE:
        prot_ins.append({
            "текст": "Змінити групу HRAC у наступному сезоні через повторне навантаження однієї групи.",
            "мітка": "Факт журналу ЗЗР",
            "why_id": "why_mech_ЗХ-006",
        })
    elif mem.факт("protection.applications") is not None:
        prot_ins.append({
            "текст": "Критичного повтору HRAC не виявлено; зберегти чергування механізмів дії в плані захисту.",
            "мітка": "Факт журналу ЗЗР",
            "why_id": "why_mech_ЗХ-006",
        })
    _додати_крок("protection", "Захист", prot_ins, "Висновків поки немає — бракує журналу обробок ЗЗР.")

    # 5. Обробіток
    till_ins: list[dict[str, Any]] = []
    if (за_ід_рез.get("ОБ-027") or {}).get("state") == Р.TRUE or mem.факт("soil.compaction_mpa") is None:
        till_ins.append({
            "текст": "Перед рішенням про глибоке розпушування проміряти пенетрометром плужну підошву (20–45 см).",
            "мітка": "Факт і розблокування",
            "why_id": "why_action_unlock_compaction" if "why_action_unlock_compaction" in why_граф else "why_mech_ОБ-027",
        })
    _додати_крок("tillage", "Обробіток", till_ins, "Ущільнення підґрунтя не виміряне.")

    # 6. Збирання
    harv_ins: list[dict[str, Any]] = []
    if (за_ід_рез.get("НП-07") or {}).get("state") == Р.TRUE:
        harv_ins.append({
            "текст": "Знизити ФАО гібрида, щоб уникнути дорогого сушіння при вологій осені.",
            "мітка": "Правило Власника",
            "why_id": "why_mech_НП-07",
        })
    if mem.факт("season.yield_t_ha") is None:
        harv_ins.append({
            "текст": "Внести фактичну врожайність і вологість збирання для точного розрахунку розриву.",
            "мітка": "Дані поля",
            "why_id": "why_field_strength",
        })
    _додати_крок("harvest", "Збирання", harv_ins, "Завершити облік збирання й карти врожайності з комбайна.")

    return кроки


def _побудувати_пакети_планування_8(
    *,
    mem: ПМ.FieldMemoryView,
    культура: str,
    за_ід_рез: dict[str, dict[str, Any]],
    книга_інф: dict[str, Any],
    тягар_кисл: dict[str, Any] | None,
    два_радари: dict[str, Any],
    три_дії: list[dict[str, Any]],
    індекс_I: float | None,
    розрив_грн: float | None,
    мірило_центр: float,
    ціна_грн_т: float | None,
    правила: ПВ.РеєстрПравилВласника,
) -> dict[str, Any]:
    """Формує 8 пакетів для планування (З.1 п.1 Ядра розбору поля):
    втрати Ж2, переваги поля Ж6 (П1/П2а/П2б + ЖВ-059) і чесний мапінг 1→ротація, 2+3→посів,
    4→живлення, 5→захист, 6→обробіток, 7→збирання, 8→бюджет (без подвійного рахунку).
    """
    pv = (два_радари or {}).get("причини_втрат") or {}
    by_step = pv.get("за_кроками_грн_га") or {}
    acts_by_id = {str(a.get("механізм_ід") or ""): a for a in (три_дії or [])}
    втрати_поіменно: list[dict[str, Any]] = []

    def _conf(flag_known: bool) -> str:
        return "висока" if (flag_known and розрив_грн is not None) else ("середня" if flag_known else "низька")

    # Пакет 1 -> Ротація
    rot_val = by_step.get("ротація")
    rt_act = (за_ід_рез.get("РТ-002") or {}).get("state") == Р.TRUE or (за_ід_рез.get("РТ-001") or {}).get("state") == Р.TRUE
    if (isinstance(rot_val, (int, float)) and rot_val > 0) or rt_act:
        a_rt = acts_by_id.get("РТ-002") or acts_by_id.get("РТ-001") or {}
        v_rot = float(rot_val) if isinstance(rot_val, (int, float)) else None
        fork_rt = a_rt.get("вилка_грн_га") or ([round(v_rot * 0.7, 0), round(v_rot * 1.3, 0)] if v_rot else None)
        втрати_поіменно.append({
            "loss_id": "loss_rot_monoculture",
            "пакет": "1_ротація",
            "етап_власник": "ротація",
            "назва": f"Ризик повтору/попередника для «{культура}» (склеротинія / ґрунтові патогени)",
            "грн_га": v_rot,
            "вилка_грн_га": fork_rt,
            "упевненість": _conf(True),
            "окупність_рахується": True,
        })

    # Пакети 2 + 3 -> Посів (гібрид/сорт + строк і густота)
    sow_val = by_step.get("посів")
    sv_act = (за_ід_рез.get("СВ-002") or {}).get("state") == Р.TRUE
    if (isinstance(sow_val, (int, float)) and sow_val > 0) or sv_act:
        v_sow = float(sow_val) if isinstance(sow_val, (int, float)) else None
        втрати_поіменно.append({
            "loss_id": "loss_sow_window",
            "пакет": "3_строк_густота",
            "етап_власник": "посів",
            "назва": "Втрата через пізній строк сівби або невідповідну густоту",
            "грн_га": v_sow,
            "вилка_грн_га": ([round(v_sow * 0.75, 0), round(v_sow * 1.25, 0)] if v_sow else None),
            "упевненість": _conf(True),
            "окупність_рахується": True,
        })
    np07_act = (за_ід_рез.get("НП-07") or {}).get("state") == Р.TRUE
    if np07_act:
        a_np = acts_by_id.get("НП-07") or {}
        dry_v = a_np.get("оцінка_ефекту_грн_га")
        втрати_поіменно.append({
            "loss_id": "loss_sow_drying_fao",
            "пакет": "2_гібрид_сорт",
            "етап_власник": "посів",
            "назва": "Надлишкові витрати на сушіння зерна через високе ФАО гібрида",
            "грн_га": float(dry_v) if isinstance(dry_v, (int, float)) else None,
            "вилка_грн_га": a_np.get("вилка_грн_га"),
            "упевненість": "висока" if mem.факт("season.harvest_moisture_pct") is not None else "середня",
            "окупність_рахується": True,
        })

    # Пакет 4 -> Живлення (P/K дефіцит, ЖВ-039, кислотність/вапно без 1-річної окупності [114])
    nut_val = by_step.get("живлення")
    k_act = (за_ід_рез.get("ЖВ-016") or {}).get("state") == Р.TRUE
    p_act = (за_ід_рез.get("ЖВ-020") or {}).get("state") == Р.TRUE
    jv1_act = (за_ід_рез.get("ЖВ-001") or {}).get("state") == Р.TRUE
    has_soil = bool(книга_інф.get("є_аналіз"))
    pk_part = float(nut_val) if isinstance(nut_val, (int, float)) else None
    acid_burden_yr = float((тягар_кисл or {}).get("втрата_в_мірилі_грн_га") or 0.0) if (тягар_кисл or {}).get("втрата_в_мірилі_грн_га") else None
    if jv1_act and acid_burden_yr and acid_burden_yr > 0:
        # Закон Власника 30.11 [114]: меліорація без 1-річної окупності; показуємо щорічний тягар кислотності мірила
        вап = книга_інф.get("вапнування") or {}
        if pk_part is not None and (k_act or p_act):
            pk_split = round(max(0.0, pk_part * 0.5), 0)
            acid_split = round(max(0.0, pk_part - pk_split), 0)
        else:
            pk_split = 0.0 if pk_part is not None else None
            acid_split = pk_part
        val_acid = acid_split if acid_split is not None else acid_burden_yr
        missing_any_journal = (
            mem.факт("season.sowing_date") is None
            or mem.факт("nutrition.n_total_kg_ha") is None
            or mem.факт("protection.applications") is None
        )
        conf_acid = _conf(has_soil)
        if missing_any_journal and conf_acid == "висока":
            conf_acid = "середня"
        втрати_поіменно.append({
            "loss_id": "loss_nutr_acidity_lime",
            "пакет": "4_живлення",
            "етап_власник": "живлення",
            "назва": "Щорічний кислотний тягар у мірилі поля (меліорація без 1-річної окупності)",
            "грн_га": val_acid,
            "щорічний_тягар_мірила_грн_га": acid_burden_yr,
            "вилка_грн_га": [round(val_acid * 0.8, 0), round(val_acid * 1.2, 0)],
            "вилка_тягаря_мірила_грн_га": [round(acid_burden_yr * 0.8, 0), round(acid_burden_yr * 1.2, 0)],
            "упевненість": conf_acid,
            "окупність_рахується": False,
            "доза_першого_проходу_т_га": вап.get("доза_першого_проходу_т_га"),
        })
        if (k_act or p_act) and (pk_split or 0) > 0:
            втрати_поіменно.append({
                "loss_id": "loss_nutr_pk_deficit",
                "пакет": "4_живлення",
                "етап_власник": "живлення",
                "назва": "Дефіцит макроелементів P₂O₅ / K₂O проти книги SWAT",
                "грн_га": pk_split,
                "вилка_грн_га": [round(pk_split * 0.75, 0), round(pk_split * 1.25, 0)],
                "упевненість": _conf(has_soil),
                "окупність_рахується": True,
            })
    elif (isinstance(nut_val, (int, float)) and nut_val > 0) or k_act or p_act:
        a_pk = acts_by_id.get("ЖВ-016") or acts_by_id.get("ЖВ-020") or {}
        v_pk = float(nut_val) if isinstance(nut_val, (int, float)) else (float(a_pk["оцінка_ефекту_грн_га"]) if isinstance(a_pk.get("оцінка_ефекту_грн_га"), (int, float)) else None)
        втрати_поіменно.append({
            "loss_id": "loss_nutr_pk_deficit",
            "пакет": "4_живлення",
            "етап_власник": "живлення",
            "назва": "Дефіцит макроелементів P₂O₅ / K₂O проти книги SWAT",
            "грн_га": v_pk,
            "вилка_грн_га": ([round(v_pk * 0.75, 0), round(v_pk * 1.25, 0)] if v_pk else None),
            "упевненість": _conf(has_soil),
            "окупність_рахується": True,
        })

    # Пакет 5 -> Захист
    prot_val = by_step.get("захист")
    zx6_act = (за_ід_рез.get("ЗХ-006") or {}).get("state") == Р.TRUE
    if (isinstance(prot_val, (int, float)) and prot_val > 0) or zx6_act:
        v_prot = float(prot_val) if isinstance(prot_val, (int, float)) else None
        втрати_поіменно.append({
            "loss_id": "loss_prot_hrac_pests",
            "пакет": "5_захист",
            "етап_власник": "захист",
            "назва": "Втрати від хвороб / шкідників / резистентності HRAC",
            "грн_га": v_prot,
            "вилка_грн_га": ([round(v_prot * 0.7, 0), round(v_prot * 1.3, 0)] if v_prot else None),
            "упевненість": _conf(mem.факт("protection.applications") is not None),
            "окупність_рахується": True,
        })

    # Пакет 6 -> Обробіток
    till_val = by_step.get("обробіток")
    if isinstance(till_val, (int, float)) and till_val > 0:
        втрати_поіменно.append({
            "loss_id": "loss_till_compaction",
            "пакет": "6_обробіток",
            "етап_власник": "обробіток",
            "назва": "Ущільнення підґрунтя / порушення водного профілю",
            "грн_га": float(till_val),
            "вилка_грн_га": [round(float(till_val) * 0.7, 0), round(float(till_val) * 1.3, 0)],
            "упевненість": _conf(mem.факт("soil.compaction_mpa") is not None),
            "окупність_рахується": True,
        })

    # Переваги поля Ж6 (П1, П2а, П2б + економія на накопиченій родючості ЖВ-059; НЕ сумуються із Ж2!)
    p_bray_f = mem.факт("soil.p_mg_kg")
    k_mg_f = mem.факт("soil.k_mg_kg")
    p_hi = bool(p_bray_f and isinstance(p_bray_f.value, (int, float)) and float(p_bray_f.value) >= 35.0)
    k_hi = bool(k_mg_f and isinstance(k_mg_f.value, (int, float)) and float(k_mg_f.value) >= 180.0)
    needs_map = книга_інф.get("потреба_книги_кг_га") or {}
    економія_жв059 = 0.0
    if has_soil and not k_act and not p_act and (p_hi or k_hi):
        if p_hi and float(needs_map.get("P2O5") or 0.0) == 0.0:
            економія_жв059 += 1600.0
        if k_hi and float(needs_map.get("K2O") or 0.0) == 0.0:
            економія_жв059 += 1400.0

    p1_adv = None
    if isinstance(індекс_I, (int, float)) and float(індекс_I) >= 1.05:
        pct_i = round((float(індекс_I) - 1.0) * 100.0, 1)
        p1_adv = {
            "тип": "П1",
            "сталість_індекс_I": round(float(індекс_I), 3),
            "опис": f"Стійка перевага всього поля (+{pct_i} % до середнього господарства)",
            "упевненість": "середня" if len(mem.yield_history or {}) >= 3 else "попередня (<3 сезонів)",
        }

    p2_zones: list[dict[str, Any]] = []
    if len(mem.soil_zones or []) >= 2:
        ph_vals = [float(z.get("pH_H2O") or z.get("pH")) for z in mem.soil_zones if isinstance(z.get("pH_H2O") or z.get("pH"), (int, float))]
        if ph_vals and max(ph_vals) - min(ph_vals) >= 0.4:
            p2_zones.append({
                "тип": "П2а",
                "опис": f"Виражена контрастність зон (pH {min(ph_vals):.1f}–{max(ph_vals):.1f}) для диференційованого внесення (VRA/VRS)",
            })

    пакети = {
        "1_ротація": {"одержувач": "ротація", "втрати": [x for x in втрати_поіменно if x["пакет"] == "1_ротація"]},
        "2_гібрид_сорт": {"одержувач": "посів", "втрати": [x for x in втрати_поіменно if x["пакет"] == "2_гібрид_сорт"]},
        "3_строк_густота": {"одержувач": "посів", "втрати": [x for x in втрати_поіменно if x["пакет"] == "3_строк_густота"]},
        "4_живлення": {
            "одержувач": "живлення",
            "втрати": [x for x in втрати_поіменно if x["пакет"] == "4_живлення"],
            "економія_ЖВ059_грн_га": економія_жв059,
            "кислотний_тягар_грн_га_рік": acid_burden_yr,
        },
        "5_захист": {"одержувач": "захист", "втрати": [x for x in втрати_поіменно if x["пакет"] == "5_захист"]},
        "6_обробіток": {"одержувач": "обробіток", "втрати": [x for x in втрати_поіменно if x["пакет"] == "6_обробіток"]},
        "7_збирання": {"одержувач": "збирання", "втрати": []},
        "8_бюджет": {
            "одержувач": "бюджет",
            "усього_керованих_втрат_Ж2_грн_га": round(sum(float(x["грн_га"]) for x in втрати_поіменно if isinstance(x.get("грн_га"), (int, float))), 0) if втрати_поіменно else 0.0,
            "економія_ЖВ059_грн_га": економія_жв059,
            "чотири_контури_несумовані": True,
        },
    }

    return {
        "мапінг_кроків": {
            "1_ротація": "ротація",
            "2_3_гібрид_строк": "посів",
            "4_живлення": "живлення",
            "5_захист": "захист",
            "6_обробіток": "обробіток",
            "7_збирання": "збирання",
            "8_бюджет": "бюджет",
        },
        "втрати_поіменно": втрати_поіменно,
        "переваги_Ж6": {
            "П1": p1_adv,
            "П2": p2_zones,
            "економія_ЖВ059_грн_га": економія_жв059,
            "примітка_закон": "Чотири контури грошей не сумуються (Ж6); П1/П2 вже в реалістичному плані поля",
        },
        "пакети": пакети,
    }


class МенеджерМозку:
    """Координатор вибіркового перерахунку полів і профілів (`brain_job` / `brain_run` у пам'яті без бази сайту).

    Гарантує:
      • при зміні правила Власника (`змінити_правило_власника`) або додаванні запису довідника
        (`додати_запис_довідника` — нова д.р. з післядією, новий гібрид, новий препарат)
        перераховуються ЛИШЕ ті `(field_id, season, profile)`, які справді залежать від зміненого запису;
      • контрольні поля залишаються повністю недоторканими (0 перерахунків).
    """

    def __init__(
        self,
        *,
        реєстр_правил: ПВ.РеєстрПравилВласника | None = None,
        extra_reference_records: list[dict[str, Any]] | None = None,
    ) -> None:
        self.правила = реєстр_правил or ПВ.РеєстрПравилВласника.завантажити_типові()
        self.extra_records: list[dict[str, Any]] = copy.deepcopy(extra_reference_records or [])
        self.небо: СМ.ЗібранеНебо = СМ.завантажити_небо_типове(
            owner_rules=self.правила.для_таблиць_рушія(),
            extra_reference_records=self.extra_records,
        )
        self._поля: dict[tuple[str, int], ПМ.FieldMemoryView] = {}
        self._runs: dict[tuple[str, int, str], dict[str, Any]] = {}
        self._лічильник_перерахунків: dict[tuple[str, int, str], int] = {}
        self.журнал_завдань: list[dict[str, Any]] = []

    def зареєструвати_поле(self, memory: ПМ.FieldMemoryView) -> None:
        self._поля[(memory.field_id, memory.season)] = copy.deepcopy(memory)

    def запустити_все(self, profiles: tuple[str, ...] = ("розбір_сезону", "ротація", "посів", "живлення")) -> dict[tuple[str, int, str], dict[str, Any]]:
        for (fid, seas), mem in self._поля.items():
            for prof in profiles:
                self._порахувати_один(fid, seas, prof, reason="initial_run", trigger_ref={})
        return copy.deepcopy(self._runs)

    def отримати_результат(self, field_id: str, season: int, profile: str = "розбір_сезону") -> dict[str, Any]:
        return copy.deepcopy(self._runs[(field_id, season, profile)])

    def кількість_перерахунків(self, field_id: str, season: int, profile: str = "розбір_сезону") -> int:
        return self._лічильник_перерахунків.get((field_id, season, profile), 0)

    def _порахувати_один(
        self,
        field_id: str,
        season: int,
        profile: str,
        *,
        reason: str,
        trigger_ref: dict[str, Any],
    ) -> dict[str, Any]:
        mem = self._поля[(field_id, season)]
        pipe_run = self._runs.get((field_id, season, "пайплайн_технології"))
        _sel_pkg = ((pipe_run or {}).get("обраний_пакет") or {}) if isinstance(pipe_run, dict) else {}
        pipe_crop = (_sel_pkg.get("культура_сезону") or _sel_pkg.get("культура")) if isinstance(_sel_pkg, dict) else None
        _crop_kw = {"культура": pipe_crop} if pipe_crop else {}
        if profile == "розбір_сезону":
            res = розібрати_сезон_поля(mem, sky=self.небо, реєстр_правил=self.правила)
        elif profile == "ротація":
            res = РВ.оцінити_ворота_сівозміни(mem, sky=self.небо, target_season=season + 1)
        elif profile == "ротація_варіанти":
            res = РВар.оцінити_варіанти_ротації(mem, target_season=season + 1, snapshot_sha256=self.небо.snapshot_sha256)
        elif profile == "посів":
            res = ПП.оцінити_правила_посіву(mem, target_season=season + 1, snapshot_sha256=self.небо.snapshot_sha256)
        elif profile == "живлення":
            res = ЖПр.оцінити_правила_живлення(mem, target_season=season + 1, snapshot_sha256=self.небо.snapshot_sha256)
        elif profile == "пайплайн_технології":
            from app.core.мозок import менеджер_планування as МПл
            res = МПл.оцінити_пайплайн_технології(mem, target_season=season + 1, snapshot_sha256=self.небо.snapshot_sha256)
        elif profile == "посів_варіанти":
            from app.core.мозок import посів_варіанти as ПВар
            res = ПВар.оцінити_варіанти_посіву(mem, target_season=season + 1, **_crop_kw)
        elif profile == "живлення_варіанти":
            from app.core.мозок import живлення_варіанти as ЖВар
            res = ЖВар.оцінити_варіанти_живлення(mem, target_season=season + 1, **_crop_kw)
        elif profile == "захист_варіанти":
            from app.core.мозок import захист_варіанти as ЗВар
            res = ЗВар.оцінити_варіанти_захисту(mem, target_season=season + 1, реєстр_правил=self.правила, **_crop_kw)
        elif profile == "обробіток_варіанти":
            from app.core.мозок import обробіток_варіанти as ОВар
            res = ОВар.оцінити_варіанти_обробітку(mem, target_season=season + 1, реєстр_правил=self.правила, **_crop_kw)
        elif profile == "збирання_варіанти":
            from app.core.мозок import збирання_варіанти as ЗбВар
            res = ЗбВар.оцінити_варіанти_збирання(mem, target_season=season + 1, реєстр_правил=self.правила, **_crop_kw)
        elif profile == "бюджет_варіанти":
            from app.core.мозок import бюджет_варіанти as БВар
            res = БВар.оцінити_бюджет_поля(mem, target_season=season + 1, реєстр_правил=self.правила, **_crop_kw)
        elif profile in ("захист", "гібрид_і_норма"):
            # Прямий запуск усіх механізмів цього профілю (напр. ЗХ-004, НП-07)
            атоми = mem.атоми_для_рушія()
            табл = self.небо.таблиці_для_рушія()
            evals = {
                m["id"]: Р.evaluate_mechanism(m, атоми, {}, табл, profile=profile)
                for m in self.небо.mechanisms
                if profile in m["profiles"]
            }
            res = {
                "profile": profile,
                "field_id": field_id,
                "season": season,
                "mechanisms": evals,
                "snapshot_sha256": self.небо.snapshot_sha256,
                "code_version": ВЕРСІЯ_МОЗКУ,
            }
        else:
            raise ValueError(f"непідтримуваний профіль: {profile!r}")

        key = (field_id, season, profile)
        self._runs[key] = res
        self._лічильник_перерахунків[key] = self._лічильник_перерахунків.get(key, 0) + 1
        self.журнал_завдань.append({
            "job_id": len(self.журнал_завдань) + 1,
            "field_id": field_id,
            "season": season,
            "profile": profile,
            "reason": reason,
            "trigger_ref": copy.deepcopy(trigger_ref),
            "status": "готово",
            "snapshot_sha256": self.небо.snapshot_sha256,
            "finished_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        })
        return res

    def змінити_правило_власника(
        self,
        rule_id: str,
        new_value: Any,
        *,
        said_on: str | None = None,
        source: str | None = None,
    ) -> dict[str, Any]:
        """Оновлює запис правила Власника («було → стало») і перераховує ЛИШЕ залежні поля й профілі."""
        upd = self.правила.оновити_правило(rule_id, new_value, said_on=said_on, source=source)
        if not upd["changed"]:
            return {"changed": False, "recalculated": [], "untouched": list(self._runs.keys()), "history_entry": None}

        self.небо = СМ.завантажити_небо_типове(
            owner_rules=self.правила.для_таблиць_рушія(),
            extra_reference_records=self.extra_records,
        )
        inv_keys = set(upd["invalidation_keys"])
        зачеплені_мех = self.небо.зачеплені_механізми(inv_keys)
        # Також включаємо механізми, які явно посилаються на це правило у response_refs
        for m in self.небо.mechanisms:
            if f"owner_rules:{rule_id}" in m["response_refs"]:
                зачеплені_мех.add(m["id"])

        зачеплені_профілі = {
            prof
            for mid in зачеплені_мех
            for prof in self.небо.mechanisms_by_id[mid]["profiles"]
        }
        # Якщо змінилась ціна конкретної культури — вона зачіпає лише розбір полів цієї культури
        цільові_культури = {
            к for к, р_ід in ПВ.КУЛЬТУРА_ДО_ПРАВИЛА_ЦІНИ.items() if р_ід == rule_id
        }
        if цільові_культури:
            зачеплені_профілі.add("розбір_сезону")

        перераховані: list[tuple[str, int, str]] = []
        недоторкані: list[tuple[str, int, str]] = []

        for (fid, seas, prof) in list(self._runs.keys()):
            mem = self._поля[(fid, seas)]
            if prof not in зачеплені_профілі:
                недоторкані.append((fid, seas, prof))
                continue
            if цільові_культури:
                c_f = mem.факт("season.crop")
                if not c_f or str(c_f.value) not in цільові_культури:
                    недоторкані.append((fid, seas, prof))
                    continue
            elif not self._поле_залежить_від_правила(mem, rule_id, зачеплені_мех):
                недоторкані.append((fid, seas, prof))
                continue

            self._порахувати_один(
                fid, seas, prof, reason="owner_rule", trigger_ref={"rule_id": rule_id, "new_value": new_value}
            )
            перераховані.append((fid, seas, prof))

        return {
            "changed": True,
            "history_entry": upd["history_entry"],
            "affected_mechanisms": sorted(зачеплені_мех),
            "recalculated": перераховані,
            "untouched": недоторкані,
            "snapshot_sha256": self.небо.snapshot_sha256,
        }

    def _поле_залежить_від_правила(self, mem: ПМ.FieldMemoryView, rule_id: str, зачеплені_мех: set[str]) -> bool:
        if rule_id.startswith("ВЛ-ВАПНО-"):
            return mem.факт("soil.ph_h2o") is not None
        if rule_id.startswith("ВЛ-N-MAX-"):
            return mem.факт("nutrition.n_total_kg_ha") is not None
        if rule_id.startswith("ВЛ-СУШІННЯ-"):
            c_f = mem.факт("season.crop")
            return bool(c_f and str(c_f.value) in ("Кукурудза", "Кукурудза на зерно"))
        return bool(зачеплені_мех)

    def додати_запис_довідника(self, record: dict[str, Any]) -> dict[str, Any]:
        """Додає новий запис довідника (`active_ingredient`, `hybrid`, `product`) без змін коду
        і перераховує ЛИШЕ зачеплені поля й профілі."""
        self.extra_records.append(copy.deepcopy(record))
        self.небо = СМ.завантажити_небо_типове(
            owner_rules=self.правила.для_таблиць_рушія(),
            extra_reference_records=self.extra_records,
        )
        kind = str(record.get("kind") or record.get("довідник") or "")
        data = record.get("дані") if isinstance(record.get("дані"), dict) else record

        if kind in ("active_ingredient", "діючі_речовини"):
            ai_id = str(data.get("ai_id") or data.get("active_en") or data.get("назва") or "").strip().lower()
            aliases = [str(a).strip().lower() for a in (data.get("aliases") or data.get("синоніми") or [])]
            if isinstance(data.get("назва"), str):
                aliases.append(data["назва"].strip().lower())
            inv_keys = {"ref:ai_carryover_group", "ref:ai_crop_hard_months", "ref:ai_crop_cond_months", "ref:ai_tech_tolerance"}
            trigger_ref = {"kind": "active_ingredient", "ai_id": ai_id, "aliases": aliases}
            reason = "active_ingredient"
        elif kind in ("hybrid", "variety", "сорти"):
            v_name = str(data.get("name") or data.get("назва") or "").strip()
            inv_keys = {"ref:hybrid_fao", "ref:hybrid_herbicide_tech"}
            trigger_ref = {"kind": "hybrid", "variety": v_name}
            reason = "hybrid"
        else:
            p_name = str(data.get("name") or data.get("назва") or "").strip()
            inv_keys = {"ref:ai_carryover_group", "ref:ai_crop_hard_months"}
            trigger_ref = {"kind": "product", "product": p_name}
            reason = "product"

        зачеплені_мех = self.небо.зачеплені_механізми(inv_keys)
        зачеплені_профілі = {
            prof
            for mid in зачеплені_мех
            for prof in self.небо.mechanisms_by_id[mid]["profiles"]
        }

        перераховані: list[tuple[str, int, str]] = []
        недоторкані: list[tuple[str, int, str]] = []

        for (fid, seas, prof) in list(self._runs.keys()):
            mem = self._поля[(fid, seas)]
            if prof in зачеплені_профілі and mem.залежить_від_сутності(trigger_ref):
                self._порахувати_один(fid, seas, prof, reason=reason, trigger_ref=trigger_ref)
                перераховані.append((fid, seas, prof))
            else:
                недоторкані.append((fid, seas, prof))

        return {
            "reason": reason,
            "trigger_ref": trigger_ref,
            "affected_mechanisms": sorted(зачеплені_мех),
            "recalculated": перераховані,
            "untouched": недоторкані,
            "snapshot_sha256": self.небо.snapshot_sha256,
        }
