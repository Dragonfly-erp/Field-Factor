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
"""
from app.core import evidence_runtime as E
from app.core.причинність import механізми as М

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


def зібрати(контекст, ціль, конверт):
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

    # Критична фаза: вікно сезону мусить бути оголошене джерелом, а не
    # домислене. Без дат посіву й збирання фази немає.
    фаза = None
    if погода.get("дата_посіву") and погода.get("дата_збирання"):
        фаза = {"from": погода["дата_посіву"], "to": погода["дата_збирання"],
                "days": погода.get("днів_вегетації"),
                "source": погода.get("джерело_вікна")}
    входи[М.ВХІД_ФАЗА] = (
        Вхід(М.ВХІД_ФАЗА, фаза, E.DataState.AVAILABLE,
             origin=E.OriginType.DERIVED_CALCULATION,
             temporal=E.TemporalValidity(E.TemporalState.CURRENT_BY_RULE,
                                         observed_at=str(ціль["season"])))
        if фаза else _немає(М.ВХІД_ФАЗА, E.MissingReason.PARTIAL))

    # ── лабораторія ґрунту ─────────────────────────────────────────────────
    хімія = {к: поле_ознаки.get(к) for к in
             ("pH_KCl", "P_Bray_норм", "K", "Mg", "S", "орг_речовина", "ЄКО")}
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
                    "serves_as_context_only": not до_сезону})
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
