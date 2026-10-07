# -*- coding: utf-8 -*-
"""Фізичний вихід еталона: знакове відхилення, payload 03 і шов для карти.

ЗНАКОВИЙ РЕЗУЛЬТАТ (§9.2, `DEC-030`) — і недобір, і перевищення:

    signed_deviation_t_ha = actual_t_ha − reference_t_ha
    shortfall_t_ha        = max(reference_t_ha − actual_t_ha, 0)
    outperformance_t_ha   = max(actual_t_ha − reference_t_ha, 0)

Знак НЕ обрізається. Перевищення НЕ є «відʼємними грошима втрати»: це вхід
майбутнього перекалібрування.

R1 · ТРИ СТАНИ ВЖИТКУ ЗАМІСТЬ ОДНОГО

    REFERENCE_ESTABLISHED        канонічна фізична істина сезону
    REFERENCE_DIAGNOSTIC_ONLY    число є, але канонічним воно не є
    REFERENCE_NOT_ESTABLISHED    числа немає, і це стан, а не нуль

І окремо від них — `reference_money_eligible`. «Еталон встановлено» ще не
означає «цим числом можна рахувати гроші»: історичні гроші не мають права
брати кожне числове значення без розбору.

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
from app.core.еталон import профіль as ПФ
from app.core.еталон import рушій as Р
from app.core.еталон import схожість as СХ

СХЕМА = "fieldfactor.attainable-reference/v1.2-r2"

ВСТАНОВЛЕНО = "REFERENCE_ESTABLISHED"
ДІАГНОСТИЧНИЙ = "REFERENCE_DIAGNOSTIC_ONLY"
НЕ_ВСТАНОВЛЕНО = "REFERENCE_NOT_ESTABLISHED"
НЕМАЄ_ДАНИХ = "NO_DATA"

СТАНИ_ВЖИТКУ = (ВСТАНОВЛЕНО, ДІАГНОСТИЧНИЙ, НЕ_ВСТАНОВЛЕНО)

МЕТРИКИ = ("actual_yield", "attainable_reference", "signed_deviation",
           "shortfall", "outperformance")

ОДИНИЦЯ = "t/ha"

# Чому рядок не допущений до грошей. Вісім умов §10 R1, кожна названа.
ГРОШІ_НЕ_КАНОН = "REFERENCE_NOT_CANONICAL"
ГРОШІ_ПРОФІЛЬ = "PROFILE_NOT_ACCEPTED"
ГРОШІ_СЕЗОН = "ROUTE_NOT_TARGET_SEASON_COMPATIBLE"
ГРОШІ_ДОКАЗ = "SIMILARITY_EVIDENCE_BELOW_GATE"
ГРОШІ_ОСКАРЖЕНО = "REFERENCE_CHALLENGED_BY_OBSERVED_RESULT"
ГРОШІ_ЧЕЛЕНДЖЕР = "MATERIAL_CHALLENGER_DISAGREEMENT"
ГРОШІ_ТЕМПОРАЛЬНО = "TEMPORALLY_INVALID_STATE_FEATURE_USED"
# R2. Поріг довіри для грошей піднятий: `LOW` фізичне число лишається
# видимим там, де воно інакше захищене, але точної червоної гривні з нього
# не роблять.
ГРОШІ_ДОВІРА = "SUPPORT_CONFIDENCE_BELOW_MONEY_THRESHOLD"
# R2. Маршрут міжсезонного приведення має власні ворота: без тіньової
# валідації на цій культурі він до грошей не йде.
ГРОШІ_КРОС_СЕЗОН = "CROSS_SEASON_FALLBACK_NOT_VALIDATED"

# Межа, за якою недобір позначається як ЕКСТРЕМАЛЬНИЙ. Це ДІАГНОСТИКА, а не
# обрізання: законний фізичний розрив не обрізається через те, що він великий.
ЕКСТРЕМАЛЬНИЙ_РОЗРИВ = 0.50


def _округлити(x, знаків=4):
    return None if x is None else round(float(x), знаків)


def знакові(факт_ц_га, еталон_ц_га):
    """Пʼять фізичних чисел однієї цілі. Знак зберігається завжди."""
    факт = т_га(факт_ц_га)
    еталон = т_га(еталон_ц_га)
    if факт is None or еталон is None:
        return {"actual_t_ha": _округлити(факт),
                "reference_t_ha": _округлити(еталон),
                "signed_deviation_t_ha": None, "shortfall_t_ha": None,
                "outperformance_t_ha": None}
    знакове = факт - еталон
    return {"actual_t_ha": _округлити(факт),
            "reference_t_ha": _округлити(еталон),
            "signed_deviation_t_ha": _округлити(знакове),
            "shortfall_t_ha": _округлити(max(еталон - факт, 0.0)),
            "outperformance_t_ha": _округлити(max(факт - еталон, 0.0))}


def _темпоральне_порушення(базовий):
    """Скільки разів набутий стан узяв участь, не маючи на це права.

    За побудовою `схожість.відстань_шарів` такого не допускає. Лічильник
    лишається: інваріант, що ніхто не перевіряє, перестає бути інваріантом.
    """
    порушень = 0
    for п in базовий.get("pool") or ():
        for шар, деталь in (п.get("layers") or {}).items():
            if (деталь.get("feature_class") == СХ.НАБУТИЙ_СТАН
                    and деталь.get("features_compared")
                    and деталь.get("temporal_state") == СХ.ПІЗНІШИЙ_КОНТЕКСТ):
                порушень += 1
    return порушень


def грошова_придатність(статус, профіль, базовий, перевірка, розбіжність,
                        довіра_мітка, параметри):
    """Девʼять умов. Жодна не мовчить: кожна відмова названа.

    Грошей тут не рахується. Це ворота ПЕРЕД наступним кроком, і вони
    закриті доти, доки всі умови не виконані.

    R2 змінив дві речі: поріг довіри піднявся до `MEDIUM`, і маршрут
    міжсезонного приведення отримав власні ворота — тіньову валідацію на
    рівні культури.
    """
    причини = []
    if статус != ВСТАНОВЛЕНО:
        причини.append(ГРОШІ_НЕ_КАНОН)
    if not профіль.канонічний_дозволено:
        причини.append(ГРОШІ_ПРОФІЛЬ)
    if not базовий.get("target_season_compatible"):
        причини.append(ГРОШІ_СЕЗОН)
    опора = (базовий.get("support") or {}).get(
        "evidence_adjusted_effective_support", 0.0)
    if опора < параметри.мін_доказ:
        причини.append(ГРОШІ_ДОКАЗ)
    if (перевірка or {}).get("challenged"):
        причини.append(ГРОШІ_ОСКАРЖЕНО)
    if (розбіжність or {}).get("materially_disagree"):
        причини.append(ГРОШІ_ЧЕЛЕНДЖЕР)
    if _темпоральне_порушення(базовий):
        причини.append(ГРОШІ_ТЕМПОРАЛЬНО)
    if not Р.достатня_для_грошей(довіра_мітка):
        причини.append(ГРОШІ_ДОВІРА)
    if (базовий.get("fallback_step") == Р.КРОК_КРОС_СЕЗОН
            and not профіль.крос_сезон_для_грошей):
        причини.append(ГРОШІ_КРОС_СЕЗОН)
    return {
        "reference_money_eligible": not причини,
        "money_ineligible_reasons": причини,
        "conditions_checked": [
            "canonical reference established",
            "farm x crop profile accepted",
            "route target-season compatible",
            "similarity evidence passes the evidence-adjusted support gate",
            "reference not challenged by the observed result",
            "no material challenger disagreement",
            "no temporally invalid state feature used",
            "support confidence is MEDIUM or HIGH",
            "cross-season conditioned route validated for this crop",
        ],
        "money_confidence_threshold": list(Р.ДОВІРА_ДЛЯ_ГРОШЕЙ),
        "money_calculated_here": False,
    }


def запис(контекст, кеш, ціль, профіль, повний=True):
    """Один запис `ПОЛЕ × КУЛЬТУРА × ЗАВЕРШЕНИЙ СЕЗОН` із станом вжитку."""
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
    смуга_ц = (Р.смуга_числом(складові, базовий["reference_c_ha"])
               if складові else None)
    # Перевірка спостереженим результатом. Значення еталона вона НЕ міняє.
    перевірка = Р.перевірка_результатом(ціль["yield_c_ha"],
                                        базовий["reference_c_ha"], смуга_ц)
    довіра_мітка = Р.довіра(базовий, параметри, розбіжність, перевірка)
    смуга = None
    if смуга_ц:
        смуга = {"central_t_ha": _округлити(т_га(смуга_ц["central_c_ha"])),
                 "half_width_t_ha": _округлити(т_га(смуга_ц["half_width_c_ha"])),
                 "low_t_ha": _округлити(т_га(смуга_ц["low_c_ha"])),
                 "high_t_ha": _округлити(т_га(смуга_ц["high_c_ha"])),
                 "aggregation": смуга_ц["aggregation"],
                 "is_statistical_confidence_interval": False,
                 "name": смуга_ц["name"],
                 "components_c_ha": складові}
    набутий = (Р.вплив_набутого(контекст, кеш, ціль, параметри, базовий,
                                тип_цілі, типи) if повний else None)
    # ── стан вжитку ────────────────────────────────────────────────────────
    if not базовий["established"]:
        статус = НЕ_ВСТАНОВЛЕНО
        чому_не_канон = базовий["reason"]
    elif базовий["canonical"] and профіль.канонічний_дозволено:
        статус = ВСТАНОВЛЕНО
        чому_не_канон = None
    else:
        статус = ДІАГНОСТИЧНИЙ
        чому_не_канон = (Р.МАЛО_ДОКАЗУ if базовий["canonical"]
                         else базовий["fallback_step"])
        if not профіль.канонічний_дозволено:
            чому_не_канон = ПФ.НЕ_ПРИЙНЯТИЙ
    фізика = знакові(ціль["yield_c_ha"], базовий["reference_c_ha"])
    гроші = грошова_придатність(статус, профіль, базовий, перевірка,
                                розбіжність, довіра_мітка, параметри)
    опора = базовий.get("support") or Р.зведена_опора([])
    # Частка недобору від еталона. Велике число НЕ обрізається — воно
    # називається, щоб можна було відрізнити помилку даних, надмір моделі й
    # справді катастрофічний сезон.
    частка_недобору = None
    if фізика["shortfall_t_ha"] and фізика["reference_t_ha"]:
        частка_недобору = round(фізика["shortfall_t_ha"]
                                / фізика["reference_t_ha"], 4)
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
        "not_canonical_reason": чому_не_канон,
        "reference_not_established_reason": базовий["reason"],
        **фізика,
        # Канонічне число існує ЛИШЕ в стані `ESTABLISHED`. Діагностичне
        # лежить у `reference_t_ha` і підписане станом, щоб його не можна
        # було прочитати як канон.
        "canonical_reference_t_ha": (фізика["reference_t_ha"]
                                     if статус == ВСТАНОВЛЕНО else None),
        **гроші,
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
        "target_season_compatible": базовий["target_season_compatible"],
        "season_conditioning": базовий["season_conditioning"],
        "raw_cross_season_pooling": False,
        # ── чотири різні числа опори (R1 §2) ──────────────────────────────
        "raw_peer_count": опора["raw_peer_count"],
        "weight_effective_count": опора["weight_effective_count"],
        "similarity_evidence_mass": опора["similarity_evidence_mass"],
        "evidence_adjusted_effective_support":
            опора["evidence_adjusted_effective_support"],
        "structural_evidence_mass": опора["structural_evidence_mass"],
        "mean_similarity_support": опора["mean_similarity_support"],
        "peer_frontier_t_ha": _округлити(т_га(базовий["peer_frontier_c_ha"])),
        "upper_estimator": параметри.estimator,
        "upper_level_q": параметри.рівень_верху,
        "upper_level": параметри.рівень_верху,
        "upper_level_is_global_constant": False,
        "shortfall_share_of_reference": частка_недобору,
        "extreme_gap": bool(частка_недобору
                            and частка_недобору >= ЕКСТРЕМАЛЬНИЙ_РОЗРИВ),
        "extreme_gap_threshold": ЕКСТРЕМАЛЬНИЙ_РОЗРИВ,
        "physical_gap_capped": False,
        "upper_at_observed_peer_maximum": базовий["upper_at_sample_max"],
        "raw_maximum_estimator": False,
        "universal_fixed_quantile": False,
        "legacy_80_percent_applied": False,
        "own_history": базовий["own_history"],
        "similarity_provenance": Р.провенанс_пулу(базовий),
        "temporally_invalid_state_features_used": _темпоральне_порушення(
            базовий),
        "p_k_mg_s_influence": набутий,
        "challengers": челенджери,
        "challenger_disagreement": розбіжність,
        "reference_stability_band": смуга,
        "reference_fit": перевірка,
        "reference_fit_state": перевірка["state"],
        "support_confidence": довіра_мітка,
        "target_field_excluded_from_own_peers": True,
        "other_fields_same_season_allowed": True,
        "target_observation_excluded_from_own_type": True,
        **профіль.ідентичність(),
        "profile_state": профіль.profile_state,
    }


def багаторічне(записи):
    """Описові атрибути багаторічної картини поля. Без синтетичного резерву.

    Беруться ЛИШЕ канонічні сезонні записи: діагностичне число багаторічної
    картини не описує.
    """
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
                "seasons_diagnostic_only": sum(
                    1 for з in рядки
                    if з["reference_status"] == ДІАГНОСТИЧНИЙ),
                "state": НЕ_ВСТАНОВЛЕНО,
                "synthetic_multi_year_reserve_t_ha": None,
                "note": "сезонні записи первинні; описові атрибути потребують "
                        "щонайменше одного канонічного еталона"}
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
            "seasons_diagnostic_only": sum(
                1 for з in рядки if з["reference_status"] == ДІАГНОСТИЧНИЙ),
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
            if метрика == "actual_yield":
                статус = ВСТАНОВЛЕНО if значення is not None else НЕМАЄ_ДАНИХ
            elif значення is None:
                статус = з["reference_status"]
            else:
                статус = з["reference_status"]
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
                "money_eligible": (з["reference_money_eligible"]
                                   if метрика != "actual_yield" else None),
                "support": {
                    "raw_peer_count": з["raw_peer_count"],
                    "weight_effective_count": з["weight_effective_count"],
                    "evidence_adjusted_effective_support":
                        з["evidence_adjusted_effective_support"],
                    "similarity_evidence_mass": з["similarity_evidence_mass"],
                    "similarity_support": з["mean_similarity_support"],
                    "fallback_step": з["fallback_step"],
                    "target_season_compatible": з["target_season_compatible"],
                    "confidence": з["support_confidence"],
                    "reference_fit_state": з["reference_fit_state"],
                    "upper_level_q": з["upper_level_q"],
                },
                "reference_profile_id": з["reference_profile_id"],
                "reference_profile_version": з["reference_profile_version"],
                "reference_method_version": з["reference_method_version"],
                "profile_state": з["profile_state"],
                "data_snapshot_id": з["data_snapshot_id"],
                "calculated_at": з["calculated_at"],
                "zero_substituted_for_unknown": False,
            })
    return вихід


def payload_03(записи, багаторічні, поля):
    """Payload польового досьє екрана 03, ключований канонічним ідентифікатором.

    Вкладка «Результат і практика» бере звідси: сезон, культуру, факт, еталон,
    знакове відхилення, недобір, перевищення, СТАН ВЖИТКУ, опору, стан
    перевірки результатом, грошову придатність і версію профілю.

    Композиції екрана цей шов не міняє: він дає числа й їхній стан, а не верстку.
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
                "canonical_reference_t_ha": з["canonical_reference_t_ha"],
                "signed_deviation_t_ha": з["signed_deviation_t_ha"],
                "shortfall_t_ha": з["shortfall_t_ha"],
                "outperformance_t_ha": з["outperformance_t_ha"],
                "reference_status": з["reference_status"],
                "not_canonical_reason": з["not_canonical_reason"],
                "reference_not_established_reason":
                    з["reference_not_established_reason"],
                "reference_fit_state": з["reference_fit_state"],
                "reference_money_eligible": з["reference_money_eligible"],
                "money_ineligible_reasons": з["money_ineligible_reasons"],
                "support_confidence": з["support_confidence"],
                "upper_level_q": з["upper_level_q"],
                "shortfall_share_of_reference": з["shortfall_share_of_reference"],
                "extreme_gap": з["extreme_gap"],
                "evidence_adjusted_effective_support":
                    з["evidence_adjusted_effective_support"],
                "weight_effective_count": з["weight_effective_count"],
                "raw_peer_count": з["raw_peer_count"],
                "fallback_step": з["fallback_step"],
                "target_season_compatible": з["target_season_compatible"],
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
                "profile_state": з["profile_state"],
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
        "стани_вжитку": list(СТАНИ_ВЖИТКУ),
        "канонічний_estimator": Р.КАНОНІЧНИЙ_ESTIMATOR,
        "рівень_верху_глобальна_константа": False,
        "профілі": {культура: п.як_словник()
                    for культура, п in sorted(профілі.items())},
        "схожість": СХ.специфікація(),
        "поля": payload_03(записи, багаторічні, поля),
        "map_ready": шов_карти(записи),
        "map_ready_metrics": list(МЕТРИКИ),
        "map_recalculates_field_factor": False,
    }
