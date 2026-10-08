# -*- coding: utf-8 -*-
"""Входи причинного рушія: глибокий профіль і те, що про ціль справді відомо.

ДВА ЗАКОНИ ЦЬОГО МОДУЛЯ.

    ВІДСУТНЄ НЕ Є НУЛЕМ.
    ПІЗНІШИЙ ВИМІР НЕ Є ІСТОРИЧНИМ ВИМІРОМ.

Перший закон реалізований структурно: кожен вхід повертається як
`Вхід` із явним `data_state` і `missing_reason`, а не як число, у якому
відсутність виглядає нулем.

Другий — через `temporal`: лабораторна проба 2026 року для сезону 2022
НЕ стає виміряним станом того сезону. Вона може лишитись КОНТЕКСТОМ, і
тоді це сказано словом, а не замовчано.

ЗВІДКИ БЕРЕТЬСЯ ФІЗИЧНИЙ НЕДОБІР. Зі злитого артефакту екрана 03
(`еталон_03a.json`). Другого розрахунку еталона тут немає й бути не може.

ТРЕТІЙ ЗАКОН, ДОДАНИЙ У R1.

    ВІКНО КРИТИЧНОЇ ФАЗИ НЕ Є СЕЗОНОМ.

Раніше `ВХІД_ФАЗА` несла дати сівби й збирання під назвою «критична
фаза» — тобто цілий сезон. Тепер вона приходить із шва `фаза.py`, який
питає криву Kc культури за FAO-56 тим самим рушієм, яким у продукті
стоїть водний баланс. Немає добового ряду або немає дати — фази немає, і
механізм лишається НЕ ПЕРЕВІРЯЄТЬСЯ, а не міряє сезон замість фази.
"""
from app.core import evidence_runtime as E
from app.core import водний_баланс as ВБ
from app.core.причинність import механізми as М
from app.core.причинність import фаза as Ф

# Що саме читається з артефакту екрана 03 як КОНВЕРТ. Перелік закритий:
# усе інше з того артефакту причинному рушієві не потрібне.
ПОЛЯ_КОНВЕРТА = (
    "actual_t_ha", "reference_central_t_ha", "canonical_reference_t_ha",
    "physical_shortfall_central_t_ha", "physical_shortfall_low_t_ha",
    "physical_shortfall_high_t_ha", "outperformance_t_ha",
    "reference_status", "reference_basis", "local_empirical_evidence_state",
    "empirical_frontier_state", "comparability_class",
    "qualifying_peer_fields", "reference_method_version",
    "reference_profile_id", "reference_profile_version", "data_snapshot_id",
)


class Вхід:
    """Один вхідний факт із явним станом даних. Нуля замість «немає» тут нема."""

    __slots__ = ("kind", "value", "data_state", "missing_reason", "temporal",
                 "origin", "detail")

    def __init__(self, kind, value=None, data_state=None, missing_reason=None,
                 temporal=None, origin=None, detail=None):
        self.kind = kind
        self.value = value
        self.data_state = data_state or (
            E.DataState.AVAILABLE if value is not None
            else E.DataState.NOT_MEASURED)
        self.missing_reason = missing_reason
        self.temporal = temporal
        self.origin = origin
        self.detail = detail or {}
        if self.value is None and self.data_state == E.DataState.AVAILABLE:
            raise E.InvalidEvidenceState(
                "вхід «%s» оголошений доступним без значення" % kind)

    @property
    def є(self):
        return self.data_state in E.СТАНИ_ДАНИХ_ПРИДАТНІ and self.value is not None

    def як_словник(self):
        return {"input_kind": self.kind,
                "data_state": self.data_state,
                "missing_reason": self.missing_reason,
                "origin_type": self.origin,
                "input_class": М.КЛАС_ВХОДУ.get(self.kind),
                "temporal_state": (self.temporal.temporal_state
                                   if self.temporal else None),
                "observed_at": (self.temporal.observed_at
                                if self.temporal else None),
                **self.detail}


class Згорток:
    """Приватні добові дані й параметри методу — одним згортком.

    Метод про розташування даних нічого не припускає (CLAUDE.md): згорток
    збирає прогін, а не цей модуль. `ряди` — {метеоточка: {дата: (et0,
    дощ)}} рівно у вигляді, який віддає `водний_баланс.добові_довгі`.
    """

    __slots__ = ("ряди", "параметри", "медіана_ґрунту", "джерело", "sha256",
                 "межі", "хімія", "хімія_джерело", "хімія_sha256")

    def __init__(self, ряди=None, параметри=None, медіана=None,
                 джерело=None, sha256=None, межі=None, хімія=None,
                 хімія_джерело=None, хімія_sha256=None):
        self.ряди = ряди or {}
        self.параметри = параметри or ВБ.параметри()
        self.медіана_ґрунту = медіана
        self.джерело = джерело
        self.sha256 = sha256
        self.межі = межі or {}
        # Колонки протоколу, яких канонічні ознаки поля не несуть, бо шарові
        # еталона вони не потрібні: обмінна кислотність і ВОДНИЙ pH. Авторитет
        # `soil_response` веде кислий бік саме ними, і підставляти замість них
        # pH у KCl означало б міряти водною таблицею сольовий вимір.
        self.хімія = хімія or {}
        self.хімія_джерело = хімія_джерело
        self.хімія_sha256 = хімія_sha256

    def ряд(self, точка):
        return self.ряди.get(точка)

    def як_словник(self):
        return {"daily_series_source": self.джерело,
                "daily_series_sha256": self.sha256,
                "weather_points": len(self.ряди),
                "series_bounds": dict(self.межі),
                "water_balance_params_version": self.параметри.get("версія"),
                "soil_limits_median_fallback_declared": bool(
                    self.медіана_ґрунту),
                "extra_protocol_columns_source": self.хімія_джерело,
                "extra_protocol_columns_sha256": self.хімія_sha256,
                "extra_protocol_columns": sorted(
                    {к for рядок in self.хімія.values() for к in рядок}),
                "extra_columns_are_read_not_recomputed": True}


def медіана_ґрунту(контекст):
    """Медіана гранулометрії когорти — лише як ОГОЛОШЕНА заміна протоколу."""
    колонки = ("пісок", "глина", "орг_речовина")
    зібране = {к: [] for к in колонки}
    for ознаки in (контекст.ознаки_полів or {}).values():
        if (ознаки or {}).get("пісок") is None:
            continue
        for к in колонки:
            значення = ознаки.get(к)
            if значення is not None:
                зібране[к].append(float(значення))
    if not all(зібране[к] for к in колонки):
        return None
    вихід = {}
    for к in колонки:
        ряд = sorted(зібране[к])
        середина = len(ряд) // 2
        вихід[к] = (ряд[середина] if len(ряд) % 2
                    else (ряд[середина - 1] + ряд[середина]) / 2.0)
    return вихід


def _немає(kind, причина):
    стан = {E.MissingReason.NOT_MEASURED: E.DataState.NOT_MEASURED,
            E.MissingReason.PARTIAL: E.DataState.PARTIAL,
            E.MissingReason.NOT_APPLICABLE: E.DataState.NOT_APPLICABLE,
            E.MissingReason.INVALID_INPUT: E.DataState.INVALID,
            E.MissingReason.DATE_UNKNOWN: E.DataState.PARTIAL,
            }.get(причина, E.DataState.NOT_MEASURED)
    return Вхід(kind, None, стан, причина)


def _час_лабораторії(рік_виміру, дата, сезон):
    """Часова чинність набутого стану ґрунту щодо ЦІЛЬОВОГО сезону.

    Правило те саме, що в шарі еталона, і воно не послаблюється: вимір
    пізніший за цільовий сезон виміряним станом того сезону не є. Він
    лишається КОНТЕКСТОМ, і саме так називається.
    """
    if not дата:
        return E.TemporalValidity(E.TemporalState.DATE_UNKNOWN), False
    виміряно_до = рік_виміру is not None and int(рік_виміру) < int(сезон)
    стан = (E.TemporalState.CURRENT_BY_RULE if виміряно_до
            else E.TemporalState.AGE_KNOWN_VALIDITY_UNASSESSED)
    return E.TemporalValidity(стан, observed_at=str(дата)), виміряно_до


class Профіль:
    """Усе, що відомо про одну ціль `поле × культура × сезон`."""

    __slots__ = ("field", "crop", "season", "конверт", "входи", "поле_ознаки",
                 "сезон_ознаки", "погода", "лабораторія_до_сезону")

    def __init__(self, field, crop, season, конверт, входи, поле_ознаки,
                 сезон_ознаки, погода, лабораторія_до_сезону):
        self.field = field
        self.crop = crop
        self.season = season
        self.конверт = конверт
        self.входи = входи
        self.поле_ознаки = поле_ознаки
        self.сезон_ознаки = сезон_ознаки
        self.погода = погода
        self.лабораторія_до_сезону = лабораторія_до_сезону

    def вхід(self, kind):
        return self.входи.get(kind) or _немає(kind, E.MissingReason.NOT_MEASURED)

    def бракує(self, механізм):
        """Яких ОБОВʼЯЗКОВИХ входів бракує цьому механізму."""
        return tuple(k for k in механізм.обовʼязкові if not self.вхід(k).є)


def глибокий_профіль(контекст):
    """Поля з найсильнішим перекриттям джерел — когорта глибокого профілю.

    Перекриття вимагається РЕАЛЬНЕ: історія врожайності, погода сезону,
    лабораторія ґрунту й журнал операцій. Поле без лабораторії до когорти
    не дотягується, і середнім ґрунтом це не лікується: брак аналізу не є
    середнім ґрунтом.
    """
    з_лабораторією = {ключ for ключ, ознаки in контекст.ознаки_полів.items()
                      if (ознаки or {}).get("soil_source") == "laboratory"}
    з_операціями = {поле for (поле, _), ознаки in
                    контекст.ознаки_сезонів.items()
                    if (ознаки or {}).get("management_source")}
    з_погодою = {ключ[0] for ключ in контекст.погода}
    з_історією = {р["field"] for р in контекст.рядки}
    когорта = sorted(з_лабораторією & з_операціями & з_погодою & з_історією)
    return {
        "fields": когорта,
        "definition": "yield history AND season weather AND soil laboratory "
                      "AND operation journal, all on the canonical field key",
        "fields_with_soil_laboratory": len(з_лабораторією),
        "fields_with_operations": len(з_операціями),
        "fields_with_season_weather": len(з_погодою),
        "fields_with_yield_history": len(з_історією),
        "missing_analysis_is_not_average_soil": True,
    }


def зібрати(контекст, ціль, конверт, добові=None):
    """Контекст + ціль + конверт недобору → повний профіль входів."""
    поле_ознаки = контекст.ознаки_полів.get(ціль["field"]) or {}
    сезон_ознаки = контекст.ознаки_сезонів.get(
        (ціль["field"], ціль["season"])) or {}
    погода = контекст.погода.get(
        (ціль["field"], ціль["crop"], ціль["season"])) or {}
    входи = {}

    # ── погода цільового сезону ────────────────────────────────────────────
    if погода:
        входи[М.ВХІД_ПОГОДА_СЕЗОНУ] = Вхід(
            М.ВХІД_ПОГОДА_СЕЗОНУ, погода, E.DataState.AVAILABLE,
            temporal=E.TemporalValidity(
                E.TemporalState.CURRENT_BY_RULE, observed_at=str(ціль["season"])),
            origin=E.OriginType.OBSERVED_RECORD,
            detail={"days_without_data": погода.get("діб_без_даних"),
                    "window_source": погода.get("джерело_вікна"),
                    "window_suspect": погода.get("вікно_підозріле")})
    else:
        входи[М.ВХІД_ПОГОДА_СЕЗОНУ] = _немає(М.ВХІД_ПОГОДА_СЕЗОНУ,
                                             E.MissingReason.NOT_MEASURED)

    # ── критична фаза ──────────────────────────────────────────────────────
    # Вікно задає крива Kc культури за FAO-56 — тим самим рушієм, яким у
    # продукті стоїть водний баланс. Сівба й збирання тут НЕ вікно фази:
    # вони вікно СЕЗОНУ, і шов тримає різницю видимою.
    вікно = (Ф.вікно(ціль["crop"], погода,
                     добові.ряд(погода.get("метеоточка_id")),
                     {к: поле_ознаки.get(к) for к in
                      ("пісок", "глина", "орг_речовина")},
                     добові.параметри, добові.медіана_ґрунту)
             if добові else Ф.Вікно(Ф.НЕМА_ПОГОДИ,
                                    причина=E.MissingReason.NOT_MEASURED))
    входи[М.ВХІД_ФАЗА] = (
        Вхід(М.ВХІД_ФАЗА, вікно.як_словник(), E.DataState.AVAILABLE,
             # Вікно не спостерігали — його ПОРАХУВАЛИ кривою культури на
             # добовому ряді. Походження це й каже, а не вдає запис.
             origin=E.OriginType.DERIVED_CALCULATION,
             temporal=E.TemporalValidity(E.TemporalState.CURRENT_BY_RULE,
                                         observed_at=str(ціль["season"])),
             detail={"phase_evidence": вікно.стан})
        if вікно.є else _немає(М.ВХІД_ФАЗА,
                               вікно.причина or E.MissingReason.PARTIAL))

    # ── лабораторія ґрунту ─────────────────────────────────────────────────
    хімія = {к: поле_ознаки.get(к) for к in
             ("pH_KCl", "P_Bray_норм", "K", "Mg", "S", "орг_речовина", "ЄКО")}
    # Обмінна кислотність і ВОДНИЙ pH приходять тим самим протоколом, але в
    # канонічних ознаках поля їх немає: шарові еталона вони не потрібні.
    # Авторитет `soil_response` веде кислий бік саме ними, тому причинний
    # рушій читає ці дві колонки окремо — читає, а не перераховує.
    додаткові = (добові.хімія.get(ціль["field"]) if добові else None) or {}
    for к in ("H_percent", "pH_H2O", "pH_буф"):
        хімія[к] = додаткові.get(к)
    є_хімія = any(в is not None for в in хімія.values())
    час, до_сезону = _час_лабораторії(поле_ознаки.get("state_as_of_year"),
                                      поле_ознаки.get("state_measured_at"),
                                      ціль["season"])
    if є_хімія:
        входи[М.ВХІД_ЛАБОРАТОРІЯ] = Вхід(
            М.ВХІД_ЛАБОРАТОРІЯ, хімія, E.DataState.AVAILABLE, temporal=час,
            origin=E.OriginType.DIRECT_MEASUREMENT,
            detail={"measured_at": поле_ознаки.get("state_measured_at"),
                    "method": поле_ознаки.get("ph_method"),
                    "depth": поле_ознаки.get("ph_depth"),
                    "measured_before_target_season": до_сезону,
                    "serves_as_historical_measurement": до_сезону,
                    "serves_as_context_only": not до_сезону,
                    "acidity_measure_available": (
                        "exchangeable_acidity_percent_of_cec"
                        if хімія.get("H_percent") is not None else
                        "water_ph" if хімія.get("pH_H2O") is not None else
                        "kcl_ph_only"),
                    "extra_protocol_columns_read_separately": sorted(
                        к for к in ("H_percent", "pH_H2O", "pH_буф")
                        if хімія.get(к) is not None)})
    else:
        входи[М.ВХІД_ЛАБОРАТОРІЯ] = _немає(М.ВХІД_ЛАБОРАТОРІЯ,
                                           E.MissingReason.NOT_MEASURED)

    # ── структура й рельєф ─────────────────────────────────────────────────
    текстура = {к: поле_ознаки.get(к) for к in ("пісок", "мул", "глина")}
    входи[М.ВХІД_ТЕКСТУРА] = (
        Вхід(М.ВХІД_ТЕКСТУРА, текстура, E.DataState.AVAILABLE,
             origin=E.OriginType.DIRECT_MEASUREMENT,
             temporal=E.TemporalValidity(E.TemporalState.NOT_TIME_SENSITIVE),
             detail={"usda": поле_ознаки.get("USDA_texture")})
        if all(в is not None for в in текстура.values())
        else _немає(М.ВХІД_ТЕКСТУРА, E.MissingReason.NOT_MEASURED))
    рельєф = {к: поле_ознаки.get(к) for к in
              ("схил_град", "twi_сер", "положення_переважне")}
    входи[М.ВХІД_РЕЛЬЄФ] = (
        Вхід(М.ВХІД_РЕЛЬЄФ, рельєф, E.DataState.AVAILABLE,
             origin=E.OriginType.DERIVED_CALCULATION,
             temporal=E.TemporalValidity(E.TemporalState.NOT_TIME_SENSITIVE))
        if any(в is not None for в in рельєф.values())
        else _немає(М.ВХІД_РЕЛЬЄФ, E.MissingReason.NOT_MEASURED))

    # ── журнал операцій ────────────────────────────────────────────────────
    є_журнал = bool(сезон_ознаки.get("management_source"))
    входи[М.ВХІД_ОПЕРАЦІЇ] = (
        Вхід(М.ВХІД_ОПЕРАЦІЇ, сезон_ознаки, E.DataState.AVAILABLE,
             origin=E.OriginType.OBSERVED_RECORD,
             temporal=E.TemporalValidity(E.TemporalState.CURRENT_BY_RULE,
                                         observed_at=str(ціль["season"])))
        if є_журнал else _немає(М.ВХІД_ОПЕРАЦІЇ, E.MissingReason.NOT_MEASURED))

    # Історія обробітку цього поля — ДО цільового сезону включно. Сезон
    # 2025 року причиною недобору 2022-го не буває, і майбутнє в частоту
    # не потрапляє.
    входи[М.ВХІД_ІСТОРІЯ_ОПЕРАЦІЙ] = _історія_обробітку(контекст, ціль)

    # Журнал MOA у цьому знімку не оголошений узагалі — і це стан джерела,
    # а не брак конкретного поля.
    входи[М.ВХІД_ЖУРНАЛ_MOA] = _немає(М.ВХІД_ЖУРНАЛ_MOA,
                                      E.MissingReason.NOT_MEASURED)

    день = сезон_ознаки.get("день_сівби")
    входи[М.ВХІД_ДАТА_СІВБИ] = (
        Вхід(М.ВХІД_ДАТА_СІВБИ, день, E.DataState.AVAILABLE,
             origin=E.OriginType.OBSERVED_RECORD,
             temporal=E.TemporalValidity(E.TemporalState.CURRENT_BY_RULE,
                                         observed_at=str(ціль["season"])),
             detail={"confidence": (погода or {}).get("впевненість_дати_посіву")})
        if день is not None
        else _немає(М.ВХІД_ДАТА_СІВБИ, E.MissingReason.NOT_MEASURED))

    норма_n = сезон_ознаки.get("N_кг_га")
    входи[М.ВХІД_НОРМА_N] = (
        Вхід(М.ВХІД_НОРМА_N, норма_n, E.DataState.AVAILABLE,
             origin=E.OriginType.OBSERVED_RECORD,
             temporal=E.TemporalValidity(E.TemporalState.CURRENT_BY_RULE,
                                         observed_at=str(ціль["season"])))
        if норма_n is not None
        else _немає(М.ВХІД_НОРМА_N, E.MissingReason.NOT_MEASURED))

    # ── ротація ────────────────────────────────────────────────────────────
    попередники = сезон_ознаки.get("predecessors")
    входи[М.ВХІД_РОТАЦІЯ] = (
        Вхід(М.ВХІД_РОТАЦІЯ,
             {"predecessors": попередники,
              "same_as_predecessor": сезон_ознаки.get(
                  "same_crop_as_predecessor")},
             E.DataState.AVAILABLE, origin=E.OriginType.OBSERVED_RECORD,
             temporal=E.TemporalValidity(E.TemporalState.CURRENT_BY_RULE,
                                         observed_at=str(ціль["season"])))
        if попередники and any(п is not None for п in попередники)
        else _немає(М.ВХІД_РОТАЦІЯ, E.MissingReason.NOT_MEASURED))

    # ── власний і peer-відгук «сухий проти вологого» ────────────────────────
    входи[М.ВХІД_ВІДГУК_ПОЛЯ] = _власний_відгук(контекст, ціль)
    входи[М.ВХІД_PEER_ВІДГУК] = _peer_відгук(контекст, ціль)

    return Профіль(ціль["field"], ціль["crop"], ціль["season"], конверт,
                   входи, поле_ознаки, сезон_ознаки, погода, до_сезону)


def _історія_обробітку(контекст, ціль):
    """Записані сезони обробітку цього поля, не пізніші за цільовий.

    Частота оранки міряється саме тут, і на одному сезоні її не виміряти:
    канонічне порушення Т7 зветься `frequent_inversion_tillage`, а частота
    потребує знаменника. Тому вхід несе ПЕРЕЛІК сезонів із записаним
    обробітком, а не прапорець «оранка була».
    """
    сезони = []
    for (поле, рік), ознаки in (контекст.ознаки_сезонів or {}).items():
        if поле != ціль["field"] or рік is None or рік > ціль["season"]:
            continue
        if not (ознаки or {}).get("management_source"):
            continue
        сезони.append({"season": рік,
                       "tillage": list(ознаки.get("обробіток") or ()),
                       "crop": ознаки.get("crop")})
    сезони.sort(key=lambda з: з["season"])
    із_записом = [з for з in сезони if з["tillage"]]
    if not із_записом:
        return _немає(М.ВХІД_ІСТОРІЯ_ОПЕРАЦІЙ, E.MissingReason.NOT_MEASURED)
    return Вхід(М.ВХІД_ІСТОРІЯ_ОПЕРАЦІЙ, із_записом, E.DataState.AVAILABLE,
                origin=E.OriginType.OBSERVED_RECORD,
                temporal=E.TemporalValidity(
                    E.TemporalState.CURRENT_BY_RULE,
                    observed_at=str(ціль["season"])),
                detail={"seasons_with_tillage_record": len(із_записом),
                        "seasons_in_journal_up_to_target": len(сезони),
                        "earliest_season": із_записом[0]["season"],
                        "latest_season": із_записом[-1]["season"],
                        "future_seasons_excluded": True})


def _вода(погода):
    """Проста міра водозабезпечення сезону. Жодної магії, лише запис джерела."""
    опади = (погода or {}).get("опади_сума_мм")
    et0 = (погода or {}).get("ET0_сума_мм")
    if опади is None or not et0:
        return None
    return float(опади) / float(et0)


def _власний_відгук(контекст, ціль):
    """Як САМЕ ЦЕ поле поводилось у сухі проти вологих сезонів тієї культури.

    Це вхід для оцінки водного механізму, і він лишається АСОЦІАЦІЄЮ:
    поля між сухими й вологими роками ніхто не рандомізував.
    """
    пари = []
    for р in контекст.сезони_поля(ціль["field"]):
        if р["crop"] != ціль["crop"] or р["season"] == ціль["season"]:
            continue
        в = _вода(контекст.погода.get((р["field"], р["crop"], р["season"])))
        if в is not None and р["yield_c_ha"]:
            пари.append((в, float(р["yield_c_ha"])))
    if len(пари) < 3:
        return _немає(М.ВХІД_ВІДГУК_ПОЛЯ, E.MissingReason.INSUFFICIENT_SAMPLE)
    return Вхід(М.ВХІД_ВІДГУК_ПОЛЯ, пари, E.DataState.AVAILABLE,
                origin=E.OriginType.LOCAL_ASSOCIATION,
                temporal=E.TemporalValidity(E.TemporalState.NOT_TIME_SENSITIVE),
                detail={"prior_seasons": len(пари),
                        "randomised": False,
                        "association_not_causal_identification": True})


def _peer_відгук(контекст, ціль):
    """Відгук інших полів господарства тієї ж культури на водозабезпечення."""
    пари = []
    for р in контекст.рядки:
        if р["crop"] != ціль["crop"] or р["field"] == ціль["field"]:
            continue
        в = _вода(контекст.погода.get((р["field"], р["crop"], р["season"])))
        if в is not None and р["yield_c_ha"]:
            пари.append((в, float(р["yield_c_ha"])))
    if len(пари) < 10:
        return _немає(М.ВХІД_PEER_ВІДГУК, E.MissingReason.INSUFFICIENT_SAMPLE)
    return Вхід(М.ВХІД_PEER_ВІДГУК, пари, E.DataState.AVAILABLE,
                origin=E.OriginType.LOCAL_ASSOCIATION,
                temporal=E.TemporalValidity(E.TemporalState.NOT_TIME_SENSITIVE),
                detail={"observations": len(пари), "randomised": False,
                        "association_not_causal_identification": True})


def конверт_з_артефакту(артефакт):
    """Фізичний недобір зі ЗЛИТОГО екрана 03. Другого розрахунку тут немає.

    Повертає `{(поле, культура, сезон): конверт}`. Жодне число не
    перераховується: беруться рівно ті поля, що вже канонічні.
    """
    вихід = {}
    for ключ, поле in (артефакт.get("поля") or {}).items():
        for сезон in поле.get("seasons") or ():
            рядок = {к: сезон.get(к) for к in ПОЛЯ_КОНВЕРТА}
            рядок["canonical_field_id"] = ключ
            рядок["recomputed_here"] = False
            рядок["source_schema"] = артефакт.get("схема")
            вихід[(ключ, сезон.get("crop"), сезон.get("season"))] = рядок
    return вихід
