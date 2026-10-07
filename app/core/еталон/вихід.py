# -*- coding: utf-8 -*-
"""Фізичний вихід еталона: знакове відхилення, payload 03 і шов для карти.

ЗНАКОВИЙ РЕЗУЛЬТАТ (§9.2, `DEC-030`) — і недобір, і перевищення:

    signed_deviation_t_ha = actual_t_ha − reference_t_ha
    shortfall_t_ha        = max(reference_t_ha − actual_t_ha, 0)
    outperformance_t_ha   = max(actual_t_ha − reference_t_ha, 0)

Знак НЕ обрізається. Перевищення НЕ є «відʼємними грошима втрати»: це вхід
майбутнього перекалібрування.

ОДИН РОЗРАХУНОК — ДВА СПОЖИВАЧІ. Майбутня карта «Фактор поля» мусить
споживати ТУ САМУ істину, що екран 03, і не має права рахувати другу версію.
Тому шов один: `map_ready` будується з тих самих записів, що `screen_03`.

БАГАТОРІЧНИЙ ШАР — ОПИСОВИЙ. Синтетичного числа «багаторічний резерв = X т/га»
тут немає й бути не може (§9.10): сезонні записи первинні, над ними живуть
частота, персистентність, напрям, тренд і стійкість.

ВІДСУТНІСТЬ — СТАН, НЕ НУЛЬ. `NO_DATA` і `REFERENCE_NOT_ESTABLISHED` їздять
словом; нуля замість них не буває.
"""
import statistics as st

from app.core.еталон import ЗЕРНО, ВЕРСІЯ_МЕТОДУ as ВЕРСІЯ_ПАКЕТА, т_га
from app.core.еталон import рушій as Р
from app.core.еталон import схожість as СХ

СХЕМА = "fieldfactor.attainable-reference/v1"

ВСТАНОВЛЕНО = "ESTABLISHED"
НЕ_ВСТАНОВЛЕНО = "REFERENCE_NOT_ESTABLISHED"
НЕМАЄ_ДАНИХ = "NO_DATA"

МЕТРИКИ = ("actual_yield", "attainable_reference", "signed_deviation",
           "shortfall", "outperformance")

ОДИНИЦЯ = "t/ha"


def _округлити(x, знаків=4):
    return None if x is None else round(float(x), знаків)


def знакові(факт_ц_га, еталон_ц_га):
    """Пʼять фізичних чисел однієї цілі. Знак зберігається завжди."""
    факт = т_га(факт_ц_га)
    еталон = т_га(еталон_ц_га)
    if факт is None or еталон is None:
        return {"actual_t_ha": _округлити(факт), "reference_t_ha": _округлити(еталон),
                "signed_deviation_t_ha": None, "shortfall_t_ha": None,
                "outperformance_t_ha": None}
    знакове = факт - еталон
    return {"actual_t_ha": _округлити(факт),
            "reference_t_ha": _округлити(еталон),
            "signed_deviation_t_ha": _округлити(знакове),
            "shortfall_t_ha": _округлити(max(еталон - факт, 0.0)),
            "outperformance_t_ha": _округлити(max(факт - еталон, 0.0))}


def запис(контекст, кеш, ціль, профіль, повний=True):
    """Один канонічний запис `ПОЛЕ × КУЛЬТУРА × ЗАВЕРШЕНИЙ СЕЗОН`."""
    параметри = профіль.параметри
    тип_цілі, типи, обʼєкт_типу = Р.типи_для_цілі(контекст, кеш, ціль)
    базовий = Р.оцінити(контекст, кеш, ціль, параметри, тип_цілі, типи)
    челенджери = ([ч(контекст, ціль, параметри) for ч in Р.ЧЕЛЕНДЖЕРИ]
                  if повний else [])
    розбіжність = Р.розбіжність_челенджерів(базовий["reference_c_ha"],
                                            челенджери)
    складові = (Р.смуга_стійкості(контекст, кеш, ціль, параметри, базовий,
                                  тип_цілі, типи)
                if повний and базовий["established"] else {})
    смуга = (Р.смуга_числом(складові, базовий["reference_c_ha"])
             if складові else None)
    if смуга:
        смуга = {"central_t_ha": _округлити(т_га(смуга["central_c_ha"])),
                 "half_width_t_ha": _округлити(т_га(смуга["half_width_c_ha"])),
                 "low_t_ha": _округлити(т_га(смуга["low_c_ha"])),
                 "high_t_ha": _округлити(т_га(смуга["high_c_ha"])),
                 "aggregation": смуга["aggregation"],
                 "is_statistical_confidence_interval": False,
                 "name": смуга["name"],
                 "components_c_ha": складові}
    довіра = Р.довіра(базовий, параметри, розбіжність)
    набутий = (Р.вплив_набутого(контекст, кеш, ціль, параметри, базовий,
                                тип_цілі, типи) if повний else None)
    статус = ВСТАНОВЛЕНО if базовий["established"] else НЕ_ВСТАНОВЛЕНО
    фізика = знакові(ціль["yield_c_ha"], базовий["reference_c_ha"])
    return {
        "schema": СХЕМА,
        "grain": ЗЕРНО,
        "farm_id": контекст.farm_id,
        "canonical_field_id": ціль["field"],
        "crop": ціль["crop"],
        "season": ціль["season"],
        "source_row": ціль.get("source_row"),
        "area_ha": ціль.get("area_ha"),
        "area_role": "registry_accounting_area_ha",
        "reference_status": статус,
        "reference_class": Р.КАНОНІЧНИЙ_КЛАС,
        "reference_not_established_reason": базовий["reason"],
        **фізика,
        "price_is_a_gate": False,
        "is_pre_season_forecast": False,
        "retrospective_completed_season_fact": True,
        "field_type_for_reference": тип_цілі,
        "field_type_state": базовий["field_type_state"],
        "field_type_detail": (обʼєкт_типу.як_словник() if обʼєкт_типу
                             else None),
        "origin": базовий["origin"],
        "fallback_step": базовий["fallback_step"],
        "fallback_depth": базовий["fallback_depth"],
        "peer_count": базовий["peer_count"],
        "effective_peer_support": базовий["effective_peer_support"],
        "mean_similarity_support": базовий["mean_similarity_support"],
        "peer_frontier_t_ha": _округлити(т_га(базовий["peer_frontier_c_ha"])),
        "upper_estimator": параметри.estimator,
        "upper_level": параметри.рівень_верху,
        "upper_at_observed_peer_maximum": базовий["upper_at_sample_max"],
        "raw_maximum_estimator": False,
        "universal_fixed_quantile": False,
        "legacy_80_percent_applied": False,
        "own_history": базовий["own_history"],
        "similarity_provenance": Р.провенанс_пулу(базовий),
        "p_k_mg_s_influence": набутий,
        "challengers": челенджери,
        "challenger_disagreement": розбіжність,
        "reference_stability_band": смуга,
        "support_confidence": довіра,
        "target_field_excluded_from_own_peers": True,
        "other_fields_same_season_allowed": True,
        "target_observation_excluded_from_own_type": True,
        **профіль.ідентичність(),
    }


def багаторічне(записи):
    """Описові атрибути багаторічної картини поля. Без синтетичного резерву."""
    за_полем = {}
    for з in записи:
        за_полем.setdefault(з["canonical_field_id"], []).append(з)
    вихід = {}
    for поле, рядки in за_полем.items():
        рядки = sorted(рядки, key=lambda з: (з["season"], з["crop"]))
        встановлені = [з for з in рядки
                       if з["reference_status"] == ВСТАНОВЛЕНО
                       and з["signed_deviation_t_ha"] is not None]
        if not встановлені:
            вихід[поле] = {
                "seasons_recorded": len(рядки), "seasons_established": 0,
                "state": НЕ_ВСТАНОВЛЕНО,
                "synthetic_multi_year_reserve_t_ha": None,
                "note": "сезонні записи первинні; описові атрибути потребують "
                        "щонайменше одного встановленого еталона"}
            continue
        знаки = [з["signed_deviation_t_ha"] for з in встановлені]
        недобори = sum(1 for x in знаки if x < 0)
        перевищення = sum(1 for x in знаки if x > 0)
        # Напрям — не середнє. Він називає, чого більше, і скільки разів.
        напрям = ("PREDOMINANTLY_SHORTFALL" if недобори > перевищення else
                  "PREDOMINANTLY_OUTPERFORMANCE" if перевищення > недобори
                  else "MIXED")
        роки = [з["season"] for з in встановлені]
        тренд = None
        if len(встановлені) >= 3:
            # Нахил Тейла–Сена: медіана попарних нахилів. Один провальний
            # сезон його не перекидає.
            нахили = [(знаки[j] - знаки[і]) / (роки[j] - роки[і])
                      for і in range(len(роки)) for j in range(і + 1, len(роки))
                      if роки[j] != роки[і]]
            тренд = round(st.median(нахили), 4) if нахили else None
        вихід[поле] = {
            "seasons_recorded": len(рядки),
            "seasons_established": len(встановлені),
            "shortfall_frequency": round(недобори / len(встановлені), 4),
            "outperformance_frequency": round(перевищення / len(встановлені), 4),
            "persistent_shortfall": недобори == len(встановлені),
            "persistent_outperformance": перевищення == len(встановлені),
            "direction": напрям,
            "trend_t_ha_per_season": тренд,
            "stability_sd_t_ha": (round(st.pstdev(знаки), 4)
                                  if len(знаки) >= 2 else None),
            "median_signed_deviation_t_ha": round(st.median(знаки), 4),
            "state": "DESCRIPTIVE_ONLY",
            "synthetic_multi_year_reserve_t_ha": None,
            "replaces_season_level_truth": False,
        }
    return вихід


def шов_карти(записи):
    """Один структурований шов метрик поля. Карта споживає ЦЕ, не свій розрахунок."""
    вихід = []
    для_метрик = {
        "actual_yield": ("actual_t_ha", "measured completed result"),
        "attainable_reference": ("reference_t_ha", Р.КАНОНІЧНИЙ_КЛАС),
        "signed_deviation": ("signed_deviation_t_ha", "actual − reference"),
        "shortfall": ("shortfall_t_ha", "max(reference − actual, 0)"),
        "outperformance": ("outperformance_t_ha", "max(actual − reference, 0)"),
    }
    for з in записи:
        for метрика in МЕТРИКИ:
            ключ, зміст = для_метрик[метрика]
            значення = з.get(ключ)
            if значення is None:
                статус = (НЕМАЄ_ДАНИХ if метрика == "actual_yield"
                          else з["reference_status"])
            else:
                статус = ВСТАНОВЛЕНО
            вихід.append({
                "farm_id": з["farm_id"],
                "canonical_field_id": з["canonical_field_id"],
                "crop": з["crop"],
                "season": з["season"],
                "metric_id": метрика,
                "value": значення,
                "unit": ОДИНИЦЯ,
                "sign": (None if значення is None else
                         "+" if значення > 0 else "-" if значення < 0 else "0"),
                "status": статус,
                "origin": з["origin"],
                "meaning": зміст,
                "support": {
                    "peer_count": з["peer_count"],
                    "effective_peer_support": з["effective_peer_support"],
                    "similarity_support": з["mean_similarity_support"],
                    "fallback_step": з["fallback_step"],
                    "confidence": з["support_confidence"],
                },
                "reference_profile_id": з["reference_profile_id"],
                "reference_profile_version": з["reference_profile_version"],
                "reference_method_version": з["reference_method_version"],
                "data_snapshot_id": з["data_snapshot_id"],
                "calculated_at": з["calculated_at"],
                "zero_substituted_for_unknown": False,
            })
    return вихід


def payload_03(записи, багаторічні, поля):
    """Payload польового досьє екрана 03, ключований канонічним ідентифікатором.

    Вкладка «Результат і практика» бере звідси: сезон, культуру, факт, еталон,
    знакове відхилення, недобір, перевищення, статус, опору й версію профілю.
    Композиції екрана цей шов не міняє: він дає числа, а не верстку.
    """
    за_полем = {}
    for з in записи:
        за_полем.setdefault(з["canonical_field_id"], []).append(з)
    вихід = {}
    for ключ, поле in поля.items():
        рядки = sorted(за_полем.get(ключ, []),
                       key=lambda з: (з["season"], з["crop"]))
        вихід[ключ] = {
            "canonical_field_id": ключ,
            "display_name": поле.display_name,
            "geometry_state": поле.geometry_state,
            "seasons": [{
                "season": з["season"],
                "crop": з["crop"],
                "actual_t_ha": з["actual_t_ha"],
                "reference_t_ha": з["reference_t_ha"],
                "signed_deviation_t_ha": з["signed_deviation_t_ha"],
                "shortfall_t_ha": з["shortfall_t_ha"],
                "outperformance_t_ha": з["outperformance_t_ha"],
                "reference_status": з["reference_status"],
                "reference_not_established_reason":
                    з["reference_not_established_reason"],
                "support_confidence": з["support_confidence"],
                "effective_peer_support": з["effective_peer_support"],
                "peer_count": з["peer_count"],
                "fallback_step": з["fallback_step"],
                "origin": з["origin"],
                "field_type_for_reference": з["field_type_for_reference"],
                "field_type_state": з["field_type_state"],
                "stability_band": (
                    {"low_t_ha": (з["reference_stability_band"] or {}).get("low_t_ha"),
                     "high_t_ha": (з["reference_stability_band"] or {}).get("high_t_ha"),
                     "is_statistical_confidence_interval": False}
                    if з.get("reference_stability_band") else None),
                "reference_profile_id": з["reference_profile_id"],
                "reference_profile_version": з["reference_profile_version"],
                "reference_method_version": з["reference_method_version"],
                "profile_status": з["status"],
                "data_snapshot_id": з["data_snapshot_id"],
            } for з in рядки],
            "multi_season": багаторічні.get(ключ) or {
                "seasons_recorded": 0, "seasons_established": 0,
                "state": НЕМАЄ_ДАНИХ,
                "synthetic_multi_year_reserve_t_ha": None},
        }
    return вихід


def артефакт(контекст, профілі, записи, поля):
    """Повний артефакт для конвеєра: payload 03, шов карти і самоопис методу."""
    багаторічні = багаторічне(записи)
    return {
        "схема": СХЕМА,
        "метод": "LOCAL PEER FRONTIER · REALISTIC MODELED UPPER",
        "версія_пакета": ВЕРСІЯ_ПАКЕТА,
        "зерно": ЗЕРНО,
        "farm_id": контекст.farm_id,
        "data_snapshot_id": контекст.знімок,
        "одиниця": ОДИНИЦЯ,
        "перерахунок": "1 t/ha = 10 ц/га",
        "гроші": False,
        "причини": False,
        "прогноз_до_збирання": False,
        "профілі": {культура: п.як_словник()
                    for культура, п in sorted(профілі.items())},
        "схожість": СХ.специфікація(),
        "поля": payload_03(записи, багаторічні, поля),
        "map_ready": шов_карти(записи),
        "map_ready_metrics": list(МЕТРИКИ),
        "map_recalculates_field_factor": False,
    }
