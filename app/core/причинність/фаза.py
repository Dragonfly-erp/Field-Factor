# -*- coding: utf-8 -*-
"""Шов критичної фази · справжнє вікно, а не «від сівби до збирання».

ЩО ТУТ БУЛО НЕ ТАК. Перша редакція P1 оголошувала «вікно критичної фази»
і ставила в нього дату сівби й дату збирання. Це цілий сезон. Під такою
назвою механізм П3 міряв сезонне відношення опадів до ET0 і називав його
дефіцитом критичної фази — тобто говорив про волоть кукурудзи числом,
яке включає листопад.

ЩО ТУТ ТЕПЕР. Вікно НЕ вигадується цим модулем і не має власного порога.
Його задає крива Kc культури за FAO-56 — рівно та сама крива, якою в
продукті рахується весь водний баланс (`app/core/водний_баланс`). Критична
фаза — це доби, на яких Kc стоїть на плато: для кукурудзи волоть і
запилення, для соняшнику цвітіння й ранній налив.

ОДИН РУШІЙ, А НЕ ДРУГИЙ. Цей модуль не має власного добового циклу. Він
викликає `водний_баланс.прогнати()` — той самий код, яким стоїть метод А
і нормальний рік на 36 роках клімату. Другого визначення фази в продукті
не зʼявляється, і розійтись із методом А цим шляхом неможливо.

ЧОГО ЦЕЙ ШОВ НЕ ПРИХОВУЄ. Дата сівби на цьому господарстві фактична лише
на частині поле-років; решта — медіана по культурі. Вікно, порахуване від
медіани, слабше за вікно, пораховане від факту, і це сказано станом
`phase_evidence`, а не замовчано. Так само видно: скільки діб сезону
лишилось без погоди, чи дата збирання була обрізана кліматичною межею, і
чи фаза взагалі коротша за сезон.
"""
import datetime as dt

from app.core import evidence_runtime as E
from app.core import водний_баланс as ВБ

ВЕРСІЯ = "critical-phase-seam/p1/2.0.0"

МЕТОД = ("FAO-56 Kc plateau of this crop, read from the same curve the "
         "product water balance runs on (app/core/водний_баланс.крива_kc)")

# Стани доказовості вікна. Жодне з них не є «нормальним за замовчуванням».
ФАКТИЧНА_СІВБА = "PHASE_FROM_RECORDED_SOWING_DATE"
МЕДІАННА_СІВБА = "PHASE_FROM_CROP_MEDIAN_SOWING_DATE"
ВІКНО_ПІДОЗРІЛЕ = "PHASE_FROM_SUSPECT_SEASON_WINDOW"
НЕМА_ВІКНА = "SEASON_WINDOW_NOT_DECLARED"
НЕМА_ПОГОДИ = "DAILY_WEATHER_SERIES_MISSING"
МАЛО_ПОГОДИ = "DAILY_WEATHER_COVERAGE_INSUFFICIENT"
НЕМА_КУЛЬТУРИ = "CROP_NOT_DECLARED_IN_WATER_BALANCE_PARAMS"
НЕМА_ФАЗИ = "KC_PLATEAU_NOT_RESOLVED"

# ── ЯКІСТЬ ВОДНОЇ МОДЕЛІ · «ЧИСЛО Є» НЕ ОЗНАЧАЄ «ДОКАЗ СИЛЬНИЙ» ───────────
# Шов знає про себе все: чи дата сівби фактична, чи вікно підозріле, чи
# межі вологи взяті з протоколу цього поля або з медіани когорти, скільки
# діб лишилось без погоди, чи обрізали дату збирання. Віддавати назовні
# лише частку означало б дати слабкій моделі вигляд сильної — а з такої
# моделі далі робляться гроші.
ЯКІСТЬ_СИЛЬНА = "FIELD_SPECIFIC_STRONG"
ЯКІСТЬ_МЕДІАННИЙ_ҒРУНТ = "MEDIAN_SOIL_FALLBACK"
ЯКІСТЬ_МЕДІАННА_СІВБА = "MEDIAN_SOWING_DATE"
ЯКІСТЬ_ПІДОЗРІЛЕ_ВІКНО = "SUSPECT_SEASON_WINDOW"
ЯКІСТЬ_СКОРИГОВАНЕ_ЗБИРАННЯ = "ADJUSTED_HARVEST_WINDOW"
ЯКІСТЬ_БРАК_ПОГОДИ = "MISSING_WEATHER_DAYS"

# Порядок слабкості: перший знайдений прапорець і стає зведеним станом.
# Він не «найгірший за шкалою» — він НАЙВАЖЛИВІШИЙ для читача, і порядок
# оголошений, а не випадковий: підозріле вікно перекручує сам сезон,
# медіанна сівба зсуває все вікно, медіанний ґрунт міняє лише межі вологи.
ПОРЯДОК_СЛАБКОСТІ = (ЯКІСТЬ_ПІДОЗРІЛЕ_ВІКНО, ЯКІСТЬ_МЕДІАННА_СІВБА,
                     ЯКІСТЬ_МЕДІАННИЙ_ҒРУНТ, ЯКІСТЬ_СКОРИГОВАНЕ_ЗБИРАННЯ,
                     ЯКІСТЬ_БРАК_ПОГОДИ)


def якість(дані):
    """Прапорці слабкості водної моделі цього поле-року й зведений стан.

    `FIELD_SPECIFIC_STRONG` означає рівно одне: вікно від ФАКТИЧНОЇ дати
    сівби, межі вологи з протоколу ЦЬОГО поля, вікно не підозріле, дату
    збирання не обрізали й добових даних не бракувало. Усе інше несе
    названий прапорець — і лишається придатним для діагностики, але не
    стає автоматично підставою для суворого бронювання.
    """
    впевненість = (дані or {}).get("critical_phase_confidence") or {}
    прапорці = []
    if впевненість.get("season_window_suspect"):
        прапорці.append(ЯКІСТЬ_ПІДОЗРІЛЕ_ВІКНО)
    if not впевненість.get("sowing_date_is_recorded_fact"):
        прапорці.append(ЯКІСТЬ_МЕДІАННА_СІВБА)
    if впевненість.get("soil_water_limits_from_cohort_median"):
        прапорці.append(ЯКІСТЬ_МЕДІАННИЙ_ҒРУНТ)
    if впевненість.get("harvest_date_adjusted"):
        прапорці.append(ЯКІСТЬ_СКОРИГОВАНЕ_ЗБИРАННЯ)
    if (впевненість.get("days_without_weather") or 0) > 0:
        прапорці.append(ЯКІСТЬ_БРАК_ПОГОДИ)
    зведений = ЯКІСТЬ_СИЛЬНА
    for прапорець in ПОРЯДОК_СЛАБКОСТІ:
        if прапорець in прапорці:
            зведений = прапорець
            break
    return {
        "water_model_quality_state": зведений,
        "water_model_quality_flags": прапорці,
        "field_specific_strong": not прапорці,
        "sowing_date_source": впевненість.get("sowing_date_source"),
        "sowing_date_is_recorded_fact": впевненість.get(
            "sowing_date_is_recorded_fact"),
        "soil_protocol_present": впевненість.get("soil_protocol_present"),
        "soil_water_limits_from_cohort_median": впевненість.get(
            "soil_water_limits_from_cohort_median"),
        "season_window_suspect": впевненість.get("season_window_suspect"),
        "harvest_date_adjusted": впевненість.get("harvest_date_adjusted"),
        "days_without_weather": впевненість.get("days_without_weather"),
        "imputed_evidence_is_not_zero_stress": True,
    }


class Вікно:
    """Критична фаза одного поле-року з повним провенансом."""

    __slots__ = ("стан", "дані", "причина")

    def __init__(self, стан, дані=None, причина=None):
        self.стан = стан
        self.дані = дані or {}
        self.причина = причина

    @property
    def є(self):
        return self.стан in (ФАКТИЧНА_СІВБА, МЕДІАННА_СІВБА, ВІКНО_ПІДОЗРІЛЕ)

    @property
    def відношення(self):
        return self.дані.get("critical_phase_eta_etc")

    @property
    def якість(self):
        return якість(self.дані)

    def як_словник(self):
        return dict(self.дані,
                    critical_phase_source=self.дані.get(
                        "critical_phase_source"),
                    critical_phase_method=МЕТОД,
                    critical_phase_seam_version=ВЕРСІЯ,
                    phase_evidence=self.стан,
                    phase_missing_reason=self.причина,
                    water_model_quality=якість(self.дані))


def _ґрунтова_вода(ґрунт, медіана, педотрансфер):
    """Межі вологи профілю. Брак протоколу лікується медіаною КОГОРТИ, і це видно."""
    повний = bool(ґрунт and ґрунт.get("пісок") is not None)
    джерело = ґрунт if повний else (медіана or {})
    if джерело.get("пісок") is None:
        return None, None, False
    wp, fc = ВБ.вода_ґрунту(педотрансфер, джерело["пісок"], джерело["глина"],
                            джерело["орг_речовина"])
    return wp, fc, повний


def вікно(культура, сезон_запис, ряд, ґрунт, параметри, медіана_ґрунту=None):
    """Критична фаза цього поле-року. `Вікно` повертається завжди.

    `сезон_запис` — рядок сезонного вікна господарства: дати сівби й
    збирання, метеоточка, джерело вікна. `ряд` — добовий ряд саме тієї
    метеоточки у вигляді `{дата: (et0, дощ)}`.
    """
    к = (параметри.get("культури") or {}).get(культура)
    if not к:
        return Вікно(НЕМА_КУЛЬТУРИ, причина=E.MissingReason.NOT_APPLICABLE)
    посів_s = (сезон_запис or {}).get("дата_посіву")
    збір_s = (сезон_запис or {}).get("дата_збирання")
    if not посів_s or not збір_s:
        return Вікно(НЕМА_ВІКНА, причина=E.MissingReason.DATE_UNKNOWN)
    посів = dt.date.fromisoformat(посів_s)
    збір = dt.date.fromisoformat(збір_s)
    днів = (збір - посів).days
    if днів < 60 or днів > 400:
        return Вікно(НЕМА_ВІКНА, причина=E.MissingReason.INVALID_INPUT)
    if not ряд:
        return Вікно(НЕМА_ПОГОДИ, причина=E.MissingReason.NOT_MEASURED)

    wp, fc, протокол = _ґрунтова_вода(ґрунт, медіана_ґрунту,
                                      параметри["педотрансфер"])
    if wp is None:
        return Вікно(НЕМА_ПОГОДИ, причина=E.MissingReason.PARTIAL)

    пороги = параметри["пороги_розробника"]
    # ОДИН РУШІЙ. Жодного власного добового циклу тут немає.
    баланс = ВБ.прогнати(ряд, посів, днів, к, wp, fc, пороги)
    з_фази, по_фази = ВБ.критичне_вікно_фаз(к, днів)
    кр = баланс["критична"]

    if not баланс["досить_даних"]:
        return Вікно(МАЛО_ПОГОДИ, причина=E.MissingReason.PARTIAL, дані={
            "days_without_weather": баланс["без_даних"],
            "season_days": днів,
            "max_missing_share": пороги["максимум_діб_без_погоди"]})
    if кр["з"] is None or кр["діб"] <= 0:
        return Вікно(НЕМА_ФАЗИ, причина=E.MissingReason.METHOD_UNDEFINED)

    джерело_вікна = (сезон_запис or {}).get("джерело_вікна")
    підозріле = (сезон_запис or {}).get("вікно_підозріле") == "так"
    фактична = str(джерело_вікна or "").strip().lower() in (
        "факт", "фактична", "журнал", "operation journal")
    стан = (ВІКНО_ПІДОЗРІЛЕ if підозріле else
            ФАКТИЧНА_СІВБА if фактична else МЕДІАННА_СІВБА)

    дані = {
        # ── саме вікно ──────────────────────────────────────────────────
        "critical_phase_start": кр["з"],
        "critical_phase_end": кр["по"],
        "critical_phase_days": кр["діб"],
        "critical_phase_day_index_from": з_фази,
        "critical_phase_day_index_to": по_фази,
        "season_start": посів.isoformat(),
        "season_end": збір.isoformat(),
        "season_days": днів,
        # Головна перевірка цього шва: фаза НЕ є сезоном.
        "equals_whole_season": (кр["з"] == посів.isoformat()
                                and кр["по"] == збір.isoformat()),
        "critical_phase_share_of_season": round(кр["діб"] / float(днів), 4),
        # ── що в цьому вікні сталося ────────────────────────────────────
        "critical_phase_eta_etc": кр["eta_etc"],
        "critical_phase_precipitation_mm": кр["опади_мм"],
        "critical_phase_demand_mm": кр["попит_мм"],
        "critical_phase_longest_dry_spell_days": кр["найдовша_суха"],
        "critical_phase_dry_spell_from": кр["суха_з"],
        "critical_phase_dry_spell_to": кр["суха_по"],
        # ── сезон поруч, щоб різниця була видна, а не на слово ──────────
        "whole_season_eta_etc": (round(баланс["відношення"], 3)
                                 if баланс["відношення"] is not None else None),
        "start_window_days": баланс["старт"]["діб"],
        "start_window_precipitation_mm": баланс["старт"]["опади_мм"],
        "start_window_longest_dry_spell_days": баланс["старт"]["найдовша_суха"],
        # ── провенанс ───────────────────────────────────────────────────
        "critical_phase_source": {
            "kc_curve": к.get("kc"),
            "phases": к.get("фази"),
            "kc_citation": к.get("kc_джерело"),
            "phases_citation": к.get("фази_джерело"),
            "authority_id": "water_balance_fao56",
            "params_version": параметри.get("версія"),
            "runtime": "app/core/водний_баланс.критичне_вікно_фаз",
        },
        "critical_phase_confidence": {
            "sowing_date_source": джерело_вікна,
            "sowing_date_is_recorded_fact": фактична,
            "season_window_suspect": підозріле,
            "harvest_date_adjusted": bool(
                (сезон_запис or {}).get("вікно_скориговане")),
            "days_without_weather": баланс["без_даних"],
            "soil_protocol_present": протокол,
            "soil_water_limits_from_cohort_median": not протокол,
        },
        "weather_point": (сезон_запис or {}).get("метеоточка_id"),
        "days_without_weather": баланс["без_даних"],
    }
    return Вікно(стан, дані)


def специфікація():
    return {
        "seam_version": ВЕРСІЯ,
        "method": МЕТОД,
        "window_is_sowing_to_harvest": False,
        "window_has_its_own_threshold": False,
        "second_water_engine_created": False,
        "runtime_consumed": ["app/core/водний_баланс.критичне_вікно_фаз",
                             "app/core/водний_баланс.прогнати"],
        "authority_id": "water_balance_fao56",
        "evidence_states": sorted({
            ФАКТИЧНА_СІВБА, МЕДІАННА_СІВБА, ВІКНО_ПІДОЗРІЛЕ, НЕМА_ВІКНА,
            НЕМА_ПОГОДИ, МАЛО_ПОГОДИ, НЕМА_КУЛЬТУРИ, НЕМА_ФАЗИ}),
        "usable_states": sorted({ФАКТИЧНА_СІВБА, МЕДІАННА_СІВБА,
                                 ВІКНО_ПІДОЗРІЛЕ}),
        "water_model_quality_states": sorted({
            ЯКІСТЬ_СИЛЬНА, ЯКІСТЬ_МЕДІАННИЙ_ҒРУНТ, ЯКІСТЬ_МЕДІАННА_СІВБА,
            ЯКІСТЬ_ПІДОЗРІЛЕ_ВІКНО, ЯКІСТЬ_СКОРИГОВАНЕ_ЗБИРАННЯ,
            ЯКІСТЬ_БРАК_ПОГОДИ}),
        "strong_quality_requires": "recorded sowing date AND own soil "
                                   "protocol AND window not suspect AND "
                                   "harvest not adjusted AND no missing "
                                   "weather days",
        "a_returned_fraction_is_not_evidence_of_strength": True,
    }
