# -*- coding: utf-8 -*-
"""Збирач атомів · проєкція вже порахованого, не другий рушій.

Читає payload екрана 03 одного поля (вихід `екран_03.поле`) і, коли є,
картку компаса (`field_factor.json`) — і виписує з них атоми й тлумачення
за контрактом. Жодного числа тут не рахується заново: значення беруться
дослівно з виробника, із його провенансом і версією.

Чому саме так. Три виробники вже існують і вже кажуть, звідки їхні числа
(`origin_type`, `evidence_origin`, `authority`, `confidence`). Атом лише дає
їм одну адресу, одну родину й один словник станів, щоб екран читав
компас, напрями й еталон однією мовою.
"""
from . import контракт as К
from . import мова as М
from .полиці import НАЗВИ_ДІЙ

# ── словники виробників → словник атома ───────────────────────────────────
ПОХОДЖЕННЯ = {
    "OBSERVED_RECORD": К.ЗАПИСАНО, "RECORDED_IN_SOURCE_TABLE": К.ЗАПИСАНО,
    "INTERNAL_FARM_EVIDENCE": К.ЗАПИСАНО, "LOCAL": К.ЗАПИСАНО, "Y0_FACTUAL_YIELD": К.ЗАПИСАНО,
    "DIRECT_MEASUREMENT": К.ВИМІРЯНО, "MEASURED_HERE": К.ВИМІРЯНО,
    "DERIVED_CALCULATION": К.МОДЕЛЬ, "MODELLED": К.МОДЕЛЬ, "REANALYSIS": К.МОДЕЛЬ,
    "MODELLED_OR_TRANSFERRED": К.ПЕРЕНЕСЕНО, "EXTERNAL_LIBRARY_EVIDENCE": К.ПЕРЕНЕСЕНО,
    "EXTERNAL": К.ПЕРЕНЕСЕНО, "TRANSFERRED": К.ПЕРЕНЕСЕНО,
    "ASSUMED": К.ПРИПУЩЕННЯ, "NOT_ESTABLISHED": К.ПРИПУЩЕННЯ,
}
ДОВІРА_ЗІ_СИЛИ = {"HIGH": "A", "MEDIUM": "B", "LOW": "C", "VERY_LOW": "D"}
РОДИНА_НАПРЯМУ = {
    "hybrid": "відгук", "sowing": "відгук", "nutrition": "хімія", "liming": "хімія",
    "precision": "хімія", "rotation": "ротація", "protection": "післядія",
    "tillage": "практика", "water": "вода",
}
ПОНЯТТЯ_НАПРЯМУ = {
    "nutrition": "CORE_C_NUTRIENT_SUPPLY", "liming": "CORE_C_PH", "precision": "CORE_C_SOIL_ANALYSIS",
    "rotation": "MEM_A_ROTATION_PATTERN", "protection": "MEM_C_HERBICIDE_MOA_LEGACY",
    "tillage": "MEM_E_MANAGEMENT_RESPONSE", "water": "CORE_B_WATER_BEHAVIOUR",
    "hybrid": "MEM_E_MANAGEMENT_RESPONSE", "sowing": "MEM_E_MANAGEMENT_RESPONSE",
}
ЗНАК_СПИСКУ = {"positive_evidence": К.ПЛЮС, "negative_evidence": К.МІНУС,
               "neutral_evidence": К.НУЛЬ, "unknown_evidence": К.ЗНАК_НЕВІДОМИЙ}
ЗНАК_ВІДХИЛЕННЯ = {"BELOW_REFERENCE": К.МІНУС, "ABOVE_REFERENCE": К.ПЛЮС,
                   "AT_REFERENCE": К.НУЛЬ, "NOT_ESTABLISHED": К.ЗНАК_НЕВІДОМИЙ}
# Ключі спостережень, які описують запис, а не є фактами про поле.
СЛУЖБОВІ = {"what", "origin_type", "sources", "journal_present", "detection_scope",
            "effect_multiplier_scope", "phase_evidence", "why", "explicit_warning",
            "duplicates_counted_as_independent_zones", "duplicate_value_conflicts",
            "zone_rows_without_an_id", "duplicate_zone_id_rows"}
# Коди відсутніх входів → назва атома, якого бракує (стан НЕВІДОМО).
НАЗВА_ВХОДУ = {
    "measured_bulk_density_or_penetration": ("склад", "щільність ґрунту або опір пенетрометра"),
    "field_traffic_record": ("практика", "запис проходів техніки"),
    "scouting_observations": ("біологія", "спостереження скаутингу"),
    "per_application_target_and_outcome": ("біологія", "ціль і результат кожної обробки"),
    "measured_zonal_yield": ("урожайність", "урожай по зонах"),
    "zonal_management_contrast": ("відгук", "контраст зонального проти рівномірного управління"),
    "FIELD_GROUP": ("склад", "група поля"), "THOUSAND_SEED_MASS": ("практика", "маса 1000 насінин"),
    "SEED_TYPE_HYBRID_OR_VARIETY": ("практика", "тип насіння: гібрид чи сорт"),
    "START_CONDITIONS": ("погода", "стартові умови сівби"),
    "RECORDED_SEEDING_RATE": ("практика", "записана норма висіву"),
    "SEEDING_RATE_UNIT": ("практика", "одиниця норми висіву"),
    "OPERATION_JOURNAL": ("практика", "журнал операцій"),
    "RECORDED_SOWING_DATE": ("практика", "записана дата сівби"),
    "RECORDED_APPLICATION_RATE": ("практика", "записана норма внесення"),
    "RAINFED_OR_IRRIGATED_REGIME": ("вода", "богарний чи поливний режим"),
    "ROW_SPACING": ("практика", "міжряддя"),
    "FIELD_CONTEXT_ATTRIBUTES": ("склад", "ознаки поля для матриці умов"),
}

# ── доказ за змістом ───────────────────────────────────────────────────────
# Пункт оцінки, що не несе власного числа, спирається на свої факти — за назвою, а не на «перший факт
# напряму»: перший залежав від порядку ключів виробника, і після повного перерахунку 26.10.2026 доказом
# ущільнення стали операції обробітку, а фактом повернення культури — кількість попередників (аудит 26.10).
# Ключ — початок `what` пункту або елемент живлення; значення — назви атомів спостережень і названих
# відсутніх входів того самого поле-сезону. Немає таких атомів — пункт стоїть на власному «невідомо».
ФАКТИ_ПУНКТУ = (
    ("actual soil compaction", ("bulk_density_measured",)),
    ("machinery traffic intensity and load", ("запис проходів техніки",)),
    ("frequent inversion tillage across recorded history",
     ("operations", "seasons_with_a_tillage_record_up_to_this_season")),
    ("unbroken run of the same crop", ("predecessors_most_recent_first",)),
    ("distance back to the previous appearance", ("predecessors_most_recent_first",)),
    ("soil acidity state", ("ph_kcl", "ph_water", "exchangeable_acidity_percent_of_cec")),
    ("whether soil reaction limited or helped THIS season", ("ph_kcl", "protocol_date")),
    ("whether soil nutrition limited or helped THIS season",
     ("measured · P_Bray", "measured · K", "measured · S", "measured · Mg", "protocol_date")),
    ("N", ("applied_kg_per_ha · N",)),
    ("P", ("measured · P_Bray", "applied_kg_per_ha · P2O5")),
    ("K", ("measured · K", "applied_kg_per_ha · K2O")),
    ("Mg", ("measured · Mg", "applied_kg_per_ha · Mg")),
    ("S", ("measured · S", "applied_kg_per_ha · S")),
    ("within-field heterogeneity", ("measured_soil_zones", "zones_declared_in_the_soil_summary")),
    ("material measured heterogeneity between soil zones", ("measured_soil_zones",)),
    ("measured zones are close to each other", ("measured_soil_zones",)),
    ("whether disease or pest pressure occurred this season", ("спостереження скаутингу",)),
    ("how much yield the protection programme saved or lost", ("ціль і результат кожної обробки",)),
    ("a protection programme is documented for this season", ("pesticide_events", "distinct_modes_of_action")),
    ("field-wide resistance outlook across the recorded years", ("distinct_modes_of_action",)),
    ("the hybrid or variety actually sown is documented", ("hybrid_recorded",)),
    ("hybrid or variety suitability", ("hybrid_recorded",)),
    ("the yield effect of the genotype", ("hybrid_recorded",)),
    ("the recorded hybrid outperformed", ("hybrid_recorded",)),
    ("orientative diagnostic contribution of the recorded", ("hybrid_recorded", "записана норма висіву")),
    ("the yield effect of the recorded seeding rate", ("записана норма висіву",)),
    ("suitability of the recorded seeding rate", ("записана норма висіву",)),
    ("observed performance contrast of this crop", ("this_season_c_ha", "median_of_other_seasons_c_ha")),
    ("whether this crop suits this field", ("seasons_of_this_crop_on_this_field",)),
    ("excess water penalty", ("critical_phase_eta_etc", "whole_season_eta_etc")),
    ("modelled water pressure without a local yield gap", ("critical_phase_eta_etc", "whole_season_eta_etc")),
    ("no critical-phase water deficit", ("critical_phase_eta_etc",)),
    ("no excess over the reference peers", ("whole_season_eta_etc",)),
)
# Власні числа пункту, що мають свій вид атома (решта чисел пункту — службові межі й прапорці).
ЧИСЛА_ПУНКТУ = ("inversion_seasons",)
# Грошовий запис напряму — на фактах своєї причини чи дії (ключ — cause_id, action_id або складова D1).
ФАКТИ_ГРОШЕЙ = {
    "cause.soil_acidity_constraint": ("ph_kcl", "ph_water", "exchangeable_acidity_percent_of_cec"),
    "action.liming": ("ph_kcl", "ph_water", "exchangeable_acidity_percent_of_cec"),
    "state.soil_nutrient_supply": ("measured · P_Bray", "measured · K", "measured · S", "measured · Mg"),
    "action.adjust_nitrogen_rate": ("applied_kg_per_ha · N",),
    "action.correct_phosphorus": ("measured · P_Bray", "applied_kg_per_ha · P2O5"),
    "action.correct_potassium": ("measured · K", "applied_kg_per_ha · K2O"),
    "action.correct_magnesium": ("measured · Mg", "applied_kg_per_ha · Mg"),
    "action.correct_sulfur": ("measured · S", "applied_kg_per_ha · S"),
    "cause.water_stress": ("critical_phase_eta_etc", "whole_season_eta_etc"),
    "cause.rotation_biological_pressure": ("predecessors_most_recent_first",),
    "cause.inversion_tillage_structure_degradation": ("operations", "seasons_with_a_tillage_record_up_to_this_season"),
    "GENOTYPE": ("hybrid_recorded",), "action.select_hybrid": ("hybrid_recorded",),
    "SEEDING_DENSITY": ("записана норма висіву",), "action.adjust_seeding_rate": ("записана норма висіву",),
    "effect.d1.hybrid_and_seeding_rate": ("hybrid_recorded", "записана норма висіву"),
}


def _за_назвами(назви, кандидати):
    """Атоми з тими назвами — у порядку назв, без повторів."""
    вихід, бачив = [], set()
    for назва in назви:
        for а in кандидати:
            if а["name"] == назва and а["id"] not in бачив:
                бачив.add(а["id"])
                вихід.append(а)
    return вихід


def _факти_пункту(д, кандидати):
    ключ = str(д.get("what") or д.get("element") or "")
    for початок, назви in ФАКТИ_ПУНКТУ:
        if ключ == початок or (len(початок) > 3 and ключ.startswith(початок)):
            return _за_назвами(назви, кандидати)
    return []


class Збірка:
    """Накопичувач атомів і тлумачень одного поля."""

    def __init__(self):
        self.атоми = []
        self.тлумачення = []
        self._ід = set()

    def атом(self, **п):
        а = К.атом(**п)
        if а["id"] not in self._ід:
            self._ід.add(а["id"])
            self.атоми.append(а)
        return а

    def тлумачення_(self, **п):
        т = К.тлумачення(**п)
        self.тлумачення.append(т)
        return т


def _число(x):
    if isinstance(x, bool) or x is None:
        return None
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def _походження(код, типово=К.ЗАПИСАНО):
    return ПОХОДЖЕННЯ.get(код, типово)


def _довіра(напрям):
    return ДОВІРА_ЗІ_СИЛИ.get(str(напрям.get("evidence_strength") or "").upper())


def _адреса(payload, сезон, **решта):
    return К.адреса(
        farm=payload.get("farm"), field=payload.get("canonical_field_id"),
        crop=сезон.get("crop") if сезон else None,
        harvest_season=сезон.get("season") if сезон else None,
        input_snapshot=payload.get("data_snapshot_id"),
        method_version=payload.get("version"), **решта)


def _джерело_напряму(н):
    return (н.get("source_version") or н.get("method_version")
            or "app/core/напрями/оцінювачі.py · %s" % н.get("direction_key"))


# ── урожайність і гроші сезону ─────────────────────────────────────────────
def _сезонний_результат(зб, payload, с):
    адр = _адреса(payload, с)
    зн = с.get("signed_yield") or {}
    факт = зб.атом(адреса_=адр, родина="урожайність", назва="фактичний урожай",
                   значення=_число(зн.get("actual_yield_t_ha")), одиниця="т/га",
                   origin=_походження(зн.get("actual_yield_source")),
                   джерело="yield_history · Y0 (%s)" % (зн.get("actual_yield_source") or "—"),
                   довіра="B" if зн.get("actual_yield_t_ha") is not None else None,
                   джерело_поняття="MEM_D_YIELD_PERFORMANCE")
    еталон = None
    for к, v in sorted(зн.items()):
        if "reference" in к and к.endswith("_t_ha") and _число(v) is not None:
            еталон = зб.атом(адреса_=адр, родина="урожайність", назва="еталон досяжного (%s)" % к,
                             значення=_число(v), одиниця="т/га", origin=К.МОДЕЛЬ,
                             джерело="еталон Y4 · %s" % (зн.get("reference_class") or "—"),
                             довіра="B" if зн.get("reference_class") == "ACCEPTED_Y4_SNAPSHOT" else "C",
                             джерело_поняття="MEM_D_YIELD_PERFORMANCE")
            break
    відх = _число(зн.get("signed_deviation_t_ha"))
    знак = ЗНАК_ВІДХИЛЕННЯ.get(зн.get("state"), К.ЗНАК_НЕВІДОМИЙ)
    атр = с.get("historical_attribution") or {}
    вал = с.get("historical_valuation") or {}
    гривня = _число(вал.get("gross_shortfall_value_uah_per_ha"))
    суворо = bool(атр.get("accepted_p2_strict_booking_for_this_y0_y4"))
    тип = К.СУВОРА_ІСТОРИЧНА if суворо else К.ІСТОРИЧНА_ДІАГНОСТИКА
    причина = None
    if гривня is None:
        причина = ((вал.get("price_gate") or {}).get("state") or val_state(вал)
                   or "гривня не розрахована")
    зб.тлумачення_(
        атоми=[факт] + ([еталон] if еталон else []), знак=знак,
        умова="фактичний урожай проти досяжного еталона сезону",
        база="еталон Y4 · %s · знімок %s" % (зн.get("reference_class") or "—",
                                             (зн.get("reference_snapshot") or {}).get("accepted_snapshot_id") or "—"),
        метод=атр.get("attribution_method_version") or "cause-attribution/p2",
        довіра="B" if суворо else "C", джерело=вал.get("valuation_method") or "historical_valuation",
        тип_грошей=тип if (гривня is not None or відх is not None) else None,
        сума_грн_га=гривня, фізика_т_га=відх, напрям="__season__",
        причина_відсутності=причина if гривня is None else None)
    return адр


def val_state(вал):
    return вал.get("state")


# ── напрями ────────────────────────────────────────────────────────────────
def _факти_спостереження(зб, адр, н, спост, родина, origin_типово, джерело):
    """Скалярні й вкладені числа спостереження → атоми. Повертає список атомів.

    Ключі — за абеткою: виробник у пам'яті й архів оцінок (`sort_keys`) віддають їх у різному порядку,
    а кошик мусить бути той самий, звідки б його не зібрали."""
    зроблені = []
    origin = _походження(спост.get("origin_type"), origin_типово)
    for к, v in sorted(спост.items()):
        if к in СЛУЖБОВІ:
            continue
        if isinstance(v, dict):
            for к2, v2 in sorted(v.items()):
                if isinstance(v2, (int, float, str)) and not isinstance(v2, bool):
                    зроблені.append(зб.атом(адреса_=адр, родина=родина,
                                             назва="%s · %s" % (к, к2),
                                             значення=v2 if not isinstance(v2, str) else v2[:120],
                                             origin=origin, джерело=джерело, довіра=_довіра(н),
                                             джерело_поняття=ПОНЯТТЯ_НАПРЯМУ.get(н["direction_key"])))
                elif v2 is None:
                    зроблені.append(зб.атом(адреса_=адр, родина=родина, назва="%s · %s" % (к, к2),
                                             значення=None, origin=К.ПРИПУЩЕННЯ, джерело=джерело,
                                             джерело_поняття=ПОНЯТТЯ_НАПРЯМУ.get(н["direction_key"])))
        elif isinstance(v, list):
            if v and all(isinstance(x, (str, int, float)) for x in v):
                зроблені.append(зб.атом(адреса_=адр, родина=родина, назва=к,
                                         значення=[str(x)[:80] for x in v][:24], origin=origin,
                                         джерело=джерело, довіра=_довіра(н),
                                         джерело_поняття=ПОНЯТТЯ_НАПРЯМУ.get(н["direction_key"])))
        elif v is None:
            зроблені.append(зб.атом(адреса_=адр, родина=родина, назва=к, значення=None,
                                     origin=К.ПРИПУЩЕННЯ, джерело=джерело,
                                     джерело_поняття=ПОНЯТТЯ_НАПРЯМУ.get(н["direction_key"])))
        elif isinstance(v, (int, float, str)) and not isinstance(v, bool):
            зроблені.append(зб.атом(адреса_=адр, родина=родина, назва=к,
                                     значення=v if not isinstance(v, str) else v[:120],
                                     origin=origin, джерело=джерело, довіра=_довіра(н),
                                     джерело_поняття=ПОНЯТТЯ_НАПРЯМУ.get(н["direction_key"])))
    return зроблені


def _тлумачення_доказів(зб, адр, н, кандидати):
    """Пункти оцінки (плюс, мінус, нуль, невідомо) → тлумачення на своїх атомах: власні числа пункту
    (виміряне, показники, `ЧИСЛА_ПУНКТУ`) і факти, названі для пункту в `ФАКТИ_ПУНКТУ`."""
    ключ = н["direction_key"]
    джерело = _джерело_напряму(н)
    for список, знак in ЗНАК_СПИСКУ.items():
        for д in н.get(список) or []:
            if not isinstance(д, dict):
                continue
            свої = []
            вим = _число(д.get("measured"))
            if вим is not None:
                свої.append(зб.атом(адреса_=адр, родина=РОДИНА_НАПРЯМУ[ключ],
                                    назва="%s · виміряно" % (д.get("indicator") or д.get("element") or д.get("what") or ключ),
                                    значення=вим, origin=_походження(н.get("evidence_origin"), К.ЗАПИСАНО),
                                    джерело=джерело, довіра=_довіра(н),
                                    джерело_поняття=ПОНЯТТЯ_НАПРЯМУ.get(ключ)))
            інд = д.get("indicators")
            if isinstance(інд, dict):
                # Головний показник («indicator.…») — першим; невиміряний головний показник — «невідомо», не пропуск.
                for к, v in sorted(інд.items(), key=lambda кv: (not str(кv[0]).startswith("indicator."), str(кv[0]))):
                    if _число(v) is not None:
                        свої.append(зб.атом(адреса_=адр, родина=РОДИНА_НАПРЯМУ[ключ], назва=str(к),
                                            значення=_число(v), origin=_походження(н.get("evidence_origin"), К.МОДЕЛЬ),
                                            джерело=джерело, довіра=_довіра(н),
                                            джерело_поняття=ПОНЯТТЯ_НАПРЯМУ.get(ключ)))
                    elif v is None and str(к).startswith("indicator."):
                        свої.append(зб.атом(адреса_=адр, родина=РОДИНА_НАПРЯМУ[ключ], назва=str(к), значення=None,
                                            origin=К.ПРИПУЩЕННЯ, джерело=джерело,
                                            джерело_поняття=ПОНЯТТЯ_НАПРЯМУ.get(ключ)))
            for к in ЧИСЛА_ПУНКТУ:
                v = д.get(к)
                # Виробник дає перелік років («сезони з оранкою: 2022, 2024») — атом несе їх кількість, роки — у примітці.
                число = float(len(v)) if isinstance(v, list) else _число(v)
                if число is not None:
                    свої.append(зб.атом(адреса_=адр, родина=РОДИНА_НАПРЯМУ[ключ], назва=к, значення=число,
                                        origin=_походження(н.get("evidence_origin"), К.ЗАПИСАНО),
                                        джерело=джерело, довіра=_довіра(н),
                                        примітка=", ".join(str(х) for х in v) if isinstance(v, list) else None,
                                        джерело_поняття=ПОНЯТТЯ_НАПРЯМУ.get(ключ)))
            свої += [а for а in _факти_пункту(д, кандидати) if а["id"] not in {с["id"] for с in свої}]
            if not свої:
                свої = [зб.атом(адреса_=адр, родина=РОДИНА_НАПРЯМУ[ключ],
                                назва=str(д.get("what") or д.get("element") or ключ),
                                значення=None, origin=К.ПРИПУЩЕННЯ, джерело=джерело,
                                джерело_поняття=ПОНЯТТЯ_НАПРЯМУ.get(ключ))]
            поріг = д.get("threshold")
            база = ("поріг %s (%s)" % (поріг, д.get("threshold_authority")) if поріг is not None
                    else М.укр(д.get("violation_step")) or М.укр(d_base(д)) or "правило напряму %s" % ключ)
            умова = М.укр(д.get("what"))
            if not умова or умова == д.get("what") and not isinstance(д.get("what"), str):
                умова = М.укр(д.get("element") or д.get("state") or ключ)
            if д.get("element") and д.get("state") and д.get("what") is None:
                умова = "%s: %s" % (М.укр(д.get("indicator")) if д.get("indicator") else д["element"], М.укр(д["state"]))
            зб.тлумачення_(атоми=свої, знак=знак,
                           умова=str(умова)[:200],
                           база=str(база)[:200],
                           метод="%s · %s" % (ключ, д.get("indicator") or д.get("violation_step") or "оцінювач"),
                           довіра=_довіра(n_or(н)) or "C", джерело=джерело, напрям=ключ,
                           причина_відсутності=М.укр(д.get("why") or д.get("caveat")) if знак == К.ЗНАК_НЕВІДОМИЙ else None)


def d_base(д):
    return д.get("outlook") or д.get("state")


def n_or(н):
    return н


def _опора_грошей(зб, адр, ключ, джерело, кандидати, ключі_причини, назва):
    """Атоми грошового запису: факти його причини чи дії (`ФАКТИ_ГРОШЕЙ`); немає — власне «невідомо»."""
    for к in ключі_причини:
        if к in ФАКТИ_ГРОШЕЙ:
            атоми = _за_назвами(ФАКТИ_ГРОШЕЙ[к], кандидати)
            if атоми:
                return атоми
    return [зб.атом(адреса_=адр, родина=РОДИНА_НАПРЯМУ[ключ], назва=str(назва), значення=None,
                    origin=К.ПРИПУЩЕННЯ, джерело=джерело)]


def _гроші_напряму(зб, адр, н, кандидати):
    ключ = н["direction_key"]
    джерело = _джерело_напряму(н)
    for е in н.get("effect_estimates") or []:
        if not isinstance(е, dict):
            continue
        фіз = _число(е.get("diagnostic_loss_t_ha"))
        if фіз is None:
            фіз = _число(е.get("diagnostic_contribution_to_yield_gap_t_ha"))
        # Виробник сам каже, чи число пораховане. Заглушка з нулем і станом
        # «не пораховано» — не законний нуль; заглушка без причини й числа —
        # взагалі не читання (її пояснюють missing_model_reasons).
        if е.get("numeric_state") == "NOT_COMPUTED_VALUE_ABSENT":
            фіз = None
        if фіз is None and not е.get("cause_id"):
            continue
        # Виробник віддає втрату величиною; у тлумаченні фізика підписана
        # знаком «−», щоб жоден читач не прийняв втрату за приріст.
        if фіз is not None and фіз > 0:
            фіз = -фіз
        суворо = bool(е.get("is_strictly_attributed"))
        зб.тлумачення_(
            атоми=_опора_грошей(зб, адр, ключ, джерело, кандидати,
                                (е.get("cause_id"), е.get("component"), е.get("effect_claim_id")),
                                е.get("cause_id") or ключ),
            знак=К.МІНУС if (фіз or 0) < 0 else К.ЗНАК_НЕВІДОМИЙ,
            умова="оцінка внеску причини «%s»" % str(е.get("cause_id") or "—").replace("cause.", "").replace("state.", "").replace("_", " "),
            база="авторитет відгуку %s" % str(е.get("authority") or "").replace("app/core/фактор_поля/params/", "") if е.get("authority") else "авторитет відгуку",
            метод=М.укр(е.get("result_status") or "DIAGNOSTIC"),
            довіра="B" if суворо else "C", джерело=str(е.get("authority") or джерело), напрям=ключ,
            тип_грошей=К.СУВОРА_ІСТОРИЧНА if суворо else К.ІСТОРИЧНА_ДІАГНОСТИКА,
            сума_грн_га=_число(е.get("uah_per_ha")), фізика_т_га=фіз,
            причина_відсутності=М.укр(е.get("why_not_strictly_attributed") or е.get("numeric_state"))
            if фіз is None else None)
    for с in н.get("strict_historical_attributions") or []:
        if not isinstance(с, dict):
            continue
        грн = next((_число(v) for к, v in sorted(с.items()) if "uah" in к and _число(v) is not None), None)
        тон = next((_число(v) for к, v in sorted(с.items()) if к.endswith("t_ha") and _число(v) is not None), None)
        зб.тлумачення_(атоми=_опора_грошей(зб, адр, ключ, джерело, кандидати, (с.get("cause_id"),),
                                           с.get("cause_id") or ключ), знак=К.МІНУС,
                       умова="сувора бронь причини %s" % (с.get("cause_id") or "—"),
                       база="канонічний леджер P2", метод="P2 strict attribution", довіра="B",
                       джерело=джерело, напрям=ключ, тип_грошей=К.СУВОРА_ІСТОРИЧНА,
                       сума_грн_га=грн, фізика_т_га=тон)
    for сц in n_scen(н):
        грн = _знайти_грн(сц)
        фіз = _число(сц.get("conditional_delta_y"))
        if фіз is None:
            фіз = _число((сц.get("delta_y_t_ha") or {}).get("central")) if isinstance(сц.get("delta_y_t_ha"), dict) else _число(сц.get("delta_y_t_ha"))
        # Сценарій без дії, без тонн і без гривні — порожня заготовка, не читання.
        if грн is None and фіз is None and not сц.get("action_id"):
            continue
        док = сц.get("evidence") or {}
        дж = (док.get("sources") or [None])[0] or док.get("authority") or джерело
        дія = str(сц.get("action_id") or "")
        назва_дії = НАЗВИ_ДІЙ.get(дія) or дія or М.укр(str(
            сц.get("label") or сц.get("component") or сц.get("channel") or "сценарій"))
        зб.тлумачення_(
            атоми=_опора_грошей(зб, адр, ключ, джерело, кандидати,
                                (сц.get("action_id"), сц.get("component"), сц.get("blocking_component")), назва_дії),
            # Умовний сценарій — це МОЖЛИВІСТЬ, не стан поля: знак тут
            # означає напрям можливої зміни, і це видно в сенсі грошей.
            знак=К.ПЛЮС if (фіз or 0) > 0 else (К.МІНУС if (фіз or 0) < 0 else К.ЗНАК_НЕВІДОМИЙ),
            умова="можлива зміна: %s" % назва_дії,
            база=_база_сценарію(сц), метод=str(сц.get("response_model") or док.get("curve") or "сценарій"),
            довіра="C", джерело=str(дж)[:200], напрям=ключ, тип_грошей=К.ПРОСПЕКТИВНА_ВАЛОВА,
            сума_грн_га=грн, фізика_т_га=фіз,
            причина_відсутності=None if грн is not None else "гривня сценарію не розрахована (ціна або придатність)")


def n_scen(н):
    return [сц for сц in (н.get("conditional_scenarios") or []) if isinstance(сц, dict)]


def _знайти_грн(д, глибина=0):
    if глибина > 2 or not isinstance(д, dict):
        return None
    for к, v in sorted(д.items()):
        if "uah" in к.lower() and _число(v) is not None and "field" not in к:
            return _число(v)
    for к, v in sorted(д.items()):
        # scenario_money — умовна гривня сценарію норми висіву (сценарне_число.гривня): ΔY × ціна культури.
        if isinstance(v, dict) and к in ("valuation", "money", "gross", "central_valuation", "money_valuation", "scenario_money"):
            з = _знайти_грн(v, глибина + 1)
            if з is not None:
                return з
    return None


def _база_сценарію(сц):
    б = сц.get("baseline") or {}
    if isinstance(б, dict) and б:
        частини = []
        if б.get("baseline_crop") or б.get("baseline_season"):
            частини.append("%s %s" % (б.get("baseline_crop") or "", б.get("baseline_season") or ""))
        if б.get("baseline_yield_c_ha") is not None:
            частини.append("%s ц/га" % б["baseline_yield_c_ha"])
        if б.get("horizon"):
            частини.append("горизонт: %s" % М.укр(str(б["horizon"])))
        if частини:
            return "база: " + " · ".join(ч.strip() for ч in частини)
    if isinstance(сц.get("baseline"), str) and сц["baseline"].strip():
        return "база: " + сц["baseline"].strip()[:160]
    return "база сценарію не названа виробником"


def _d1(зб, адр, н):
    """Клітини 2×2 норми й генотипу, ресурсні гроші насіння."""
    ka = н.get("component_assessments") or {}
    джерело_мод = None
    for назва_матриці, складова in (("rate_bipolar_2x2", "норма висіву"),
                                    ("genotype_bipolar_2x2", "гібрид / сорт")):
        м = ka.get(назва_матриці) or {}
        for полюс in ("past", "future"):
            for походж, кл in sorted((м.get(полюс) or {}).items()):
                if not isinstance(кл, dict):
                    continue
                джерело_мод = кл.get("evidence_registry_version") or кл.get("model_version") or "D1"
                грн = _число(кл.get("signed_uah_per_ha"))
                тон = _число(кл.get("signed_t_ha"))
                факт = зб.атом(адреса_=адр, родина="відгук",
                               назва="%s · %s · %s" % (складова, полюс, походж),
                               значення=тон, одиниця="т/га" if тон is not None else None,
                               origin=_походження(походж, К.ПЕРЕНЕСЕНО), джерело=str(джерело_мод),
                               довіра=ДОВІРА_ЗІ_СИЛИ.get(str(кл.get("evidence_strength") or "").upper()),
                               джерело_поняття="MEM_E_MANAGEMENT_RESPONSE")
                база = ("власні поля господарства" if "INTERNAL" in str(походж)
                        else "зовнішня бібліотека доказів" if "EXTERNAL" in str(походж) else str(походж))
                # Норма в кг/га переведена в насінини через типову М1000 — це модель, не вимір (DEC-098 п. 4; аудит
                # 01.11, A10-06): підпис доходить до панелі картки.
                if складова == "норма висіву" and ((ka.get("rate_expert_response") or {}).get("count_input") or {}).get("modelled"):
                    база += " · М1000 модельна (типова для культури)"
                зб.тлумачення_(
                    атоми=[факт],
                    знак=(К.МІНУС if (грн if грн is not None else тон or 0) < 0 else
                          К.ПЛЮС if (грн if грн is not None else тон or 0) > 0 else
                          К.НУЛЬ if (грн is not None or тон is not None) else К.ЗНАК_НЕВІДОМИЙ),
                    умова="%s · читання %s за %s" % (складова, "минуле" if полюс == "past" else "майбутнє", база),
                    база=база, метод=str(кл.get("model_version") or "D1 2×2"),
                    довіра=ДОВІРА_ЗІ_СИЛИ.get(str(кл.get("evidence_strength") or "").upper()) or "C",
                    джерело=str(джерело_мод), напрям="hybrid",
                    тип_грошей=К.ІСТОРИЧНА_ДІАГНОСТИКА if полюс == "past" else К.ПРОСПЕКТИВНА_ВАЛОВА,
                    сума_грн_га=грн, фізика_т_га=тон,
                    причина_відсутності=М.укр(кл.get("why_absent") or кл.get("state")) if грн is None and тон is None else None)
    р = (ka.get("rate_expert_response") or {}).get("seed_resource_loss") or {}
    if р:
        грн = _число(р.get("loss_uah_ha"))
        норма = зб.атом(**_норма_d1(адр, р))
        зб.тлумачення_(атоми=[норма], знак=К.МІНУС if грн is not None else К.ЗНАК_НЕВІДОМИЙ,
                       умова=str(р.get("label") or "перевитрата посівного матеріалу"),
                       база="верхня межа експертного орієнтира норми", метод="D1 seed resource (DEC-049)",
                       довіра="C", джерело=str(р.get("price_registry_version") or "D1"), напрям="hybrid",
                       тип_грошей=К.РЕСУРСНІ, сума_грн_га=грн,
                       причина_відсутності=р.get("why_absent") if грн is None else None)


def _d2(зб, адр, н):
    ka = н.get("component_assessments") or {}
    пр = ka.get("d2_client_projection") or {}
    дата = (пр.get("sowing_date") or {})
    факт = зб.атом(адреса_=адр, родина="практика", назва="дата сівби",
                   значення=дата.get("factual_single_day") or ((дата.get("factual_interval") or {}).get("from")),
                   origin=_походження(дата.get("date_provenance_class"), К.ПРИПУЩЕННЯ)
                   if дата.get("factual_single_day") or дата.get("factual_interval") else К.ПРИПУЩЕННЯ,
                   джерело="журнал операцій · D2", довіра="B" if дата.get("factual_single_day") else None,
                   джерело_поняття="MEM_E_MANAGEMENT_RESPONSE")
    j = пр.get("J") or {}
    if j:
        кл = j.get("class")
        зб.тлумачення_(атоми=[факт],
                       знак=К.МІНУС if кл == "OUTSIDE" else К.ПЛЮС if кл in ("CORE", "INSIDE") else
                       К.НУЛЬ if кл == "ACCEPTABLE" else К.ЗНАК_НЕВІДОМИЙ,
                       умова="строк сівби проти погодженого вікна (%s)" % (кл or "не встановлено"),
                       база="вікно %s · %s–%s" % (j.get("window_profile_id") or "—",
                                                 j.get("assessed_acceptable_from") or "—",
                                                 j.get("assessed_acceptable_to") or "—"),
                       метод=str(j.get("window_version") or "D2 window"), довіра="C",
                       джерело=str(j.get("window_profile_id") or "D2"), напрям="sowing",
                       причина_відсутності="; ".join(j.get("why_not_established") or []) or None
                       if кл in (None, "UNKNOWN") else None)
    for кл_назва, кл in sorted((пр.get("cells") or {}).items()):
        if not isinstance(кл, dict):
            continue
        грн = _число(кл.get("value_uah_per_ha"))
        тон = _число(кл.get("value_t_ha"))
        минуле = кл_назва.startswith("S")
        зб.тлумачення_(атоми=[факт],
                       знак=(К.МІНУС if (грн if грн is not None else тон or 0) < 0 else
                             К.ПЛЮС if (грн if грн is not None else тон or 0) > 0 else
                             К.НУЛЬ if (грн is not None or тон is not None) else К.ЗНАК_НЕВІДОМИЙ),
                       умова="строк сівби · клітина %s (%s)" % (кл_назва, М.укр(кл.get("headline") or кл.get("state") or "")),
                       база=str(кл.get("baseline_in_words") or кл.get("baseline_code") or "—"),
                       метод="D2 %s · %s" % (кл.get("evidence_origin") or "", кл.get("evidence_class") or ""),
                       довіра="C", джерело=str(кл.get("approval_state") or "D2"), напрям="sowing",
                       тип_грошей=К.ІСТОРИЧНА_ДІАГНОСТИКА if минуле else К.ПРОСПЕКТИВНА_ВАЛОВА,
                       сума_грн_га=грн, фізика_т_га=тон,
                       причина_відсутності=(кл.get("reason_text") or кл.get("reason")) if грн is None and тон is None else None)


def _норма_d1(адр, р):
    """Параметри атома записаної норми висіву з ресурсного читання D1 (`seed_resource_loss`)."""
    return dict(адреса_=адр, родина="практика", назва="записана норма висіву",
                значення=_число(р.get("recorded_rate")), одиниця=р.get("recorded_basis"),
                origin=К.ЗАПИСАНО, джерело="журнал операцій · D1", довіра="B",
                джерело_поняття="MEM_E_MANAGEMENT_RESPONSE")


def _невідомі_входи(зб, адр, н, лише_побудувати=False):
    """Атоми названих відсутніх входів; `лише_побудувати` — без запису в збірку (кандидати доказів)."""
    ключ = н["direction_key"]
    вихід = []
    for код in н.get("missing_inputs") or []:
        родина, назва = НАЗВА_ВХОДУ.get(str(код), (РОДИНА_НАПРЯМУ[ключ], str(код)))
        п = dict(адреса_=адр, родина=родина, назва=назва, значення=None, origin=К.ПРИПУЩЕННЯ,
                 джерело="названий відсутній вхід · %s" % ключ, примітка=str(код),
                 джерело_поняття=ПОНЯТТЯ_НАПРЯМУ.get(ключ))
        вихід.append(К.атом(**п) if лише_побудувати else зб.атом(**п))
    return вихід


def _напрям(зб, payload, с, н):
    ключ = н.get("direction_key")
    if ключ not in РОДИНА_НАПРЯМУ:
        return
    адр = _адреса(payload, с)
    джерело = _джерело_напряму(н)
    родина = "погода" if ключ == "water" else РОДИНА_НАПРЯМУ[ключ]
    факти = []
    for спост in н.get("observations") or []:
        if isinstance(спост, dict):
            факти += _факти_спостереження(зб, адр, н, спост, родина,
                                          _походження(н.get("evidence_origin"), К.ЗАПИСАНО), джерело)
    # Кандидати доказів: факти спостережень, названі відсутні входи й записана норма D1 — ті самі атоми,
    # що збірка запише нижче (`_невідомі_входи`, `_d1`), тож тлумачення не посилається на неіснуючий атом.
    кандидати = факти + _невідомі_входи(зб, адр, н, лише_побудувати=True)
    ресурс = ((н.get("component_assessments") or {}).get("rate_expert_response") or {}).get("seed_resource_loss")
    if ключ == "hybrid" and ресурс:
        кандидати.append(К.атом(**_норма_d1(адр, ресурс)))
    _тлумачення_доказів(зб, адр, н, кандидати)
    _гроші_напряму(зб, адр, н, кандидати)
    if ключ == "hybrid":
        _d1(зб, адр, н)
    if ключ == "sowing":
        _d2(зб, адр, н)
    _невідомі_входи(зб, адр, н)


# ── компас ─────────────────────────────────────────────────────────────────
РОДИНА_ОСІ = {"water": "вода", "physics": "склад", "acidity": "хімія", "limiting_elements": "хімія",
              "organic_matter": "хімія", "relief": "рельєф", "zone_uniformity": "хімія"}


def з_компаса(зб, payload, картка_поля):
    """Атоми з картки компаса одного поля (`field_factor.json["fields"][id]`)."""
    if not картка_поля:
        return
    адр = _адреса(payload, None)
    for вісь, в in sorted((картка_поля.get("radar_A") or {}).items()):
        if not isinstance(в, dict) or вісь not in РОДИНА_ОСІ:
            continue
        зб.атом(адреса_=адр, родина=РОДИНА_ОСІ[вісь], назва="радар А · %s" % вісь,
                значення=_число(в.get("score")), одиниця="бал осі",
                origin=К.МОДЕЛЬ if в.get("score") is not None else К.ПРИПУЩЕННЯ,
                довіра=в.get("confidence") if в.get("confidence") in К.ДОВІРА else None,
                джерело=str(в.get("reference") or в.get("source") or "компас · радар А"),
                примітка=в.get("status"), джерело_поняття="CORE_D_RELIEF" if вісь == "relief" else None)
    тр = картка_поля.get("trend") or {}
    if тр:
        зб.атом(адреса_=адр, родина="урожайність", назва="тренд відносного врожаю",
                значення=_число(тр.get("відсотків_на_рік")), одиниця="% на рік",
                origin=К.МОДЕЛЬ if тр.get("відсотків_на_рік") is not None else К.ПРИПУЩЕННЯ,
                джерело="компас · trend (%s сезонів)" % тр.get("сезонів"), довіра="C",
                примітка=тр.get("напрям"), джерело_поняття="MEM_D_YIELD_PERFORMANCE")
    реакція = ((картка_поля.get("core_B") or {}).get("atoms") or {}).get("hard_year_reaction") or {}
    if реакція:
        а = зб.атом(адреса_=адр, родина="урожайність", назва="реакція на важкий рік",
                    значення=_число(реакція.get("value")), origin=К.МОДЕЛЬ if реакція.get("value") is not None else К.ПРИПУЩЕННЯ,
                    довіра=реакція.get("confidence") if реакція.get("confidence") in К.ДОВІРА else None,
                    джерело=str(реакція.get("source") or "компас · ядро Б"), примітка=реакція.get("status"),
                    джерело_поняття="MEM_D_YIELD_PERFORMANCE")
    for аф in (картка_поля.get("header") or {}).get("affinity") or []:
        if not isinstance(аф, dict):
            continue
        факт = зб.атом(адреса_=адр, родина="урожайність", назва="схильність до культури · %s" % аф.get("crop"),
                       значення=_число(аф.get("delta_pct")), одиниця="% проти " + str(аф.get("against") or "господарства"),
                       origin=К.МОДЕЛЬ if аф.get("delta_pct") is not None else К.ПРИПУЩЕННЯ,
                       джерело="компас · affinity (%s сезонів)" % аф.get("seasons"), довіра="C",
                       примітка=аф.get("status") or аф.get("reason"), джерело_поняття="MEM_D_YIELD_PERFORMANCE")
        д = _число(аф.get("delta_pct"))
        зб.тлумачення_(атоми=[факт], знак=К.ПЛЮС if (д or 0) > 0 else К.МІНУС if (д or 0) < 0 else К.ЗНАК_НЕВІДОМИЙ,
                       умова="відносний урожай культури %s на цьому полі" % аф.get("crop"),
                       база="рівень %s · ряд LOO" % (аф.get("against") or "господарства"),
                       метод="компас · affinity", довіра="C", джерело="компас · affinity", напрям="rotation",
                       причина_відсутності=аф.get("reason") if д is None else None)


# ── вхід ───────────────────────────────────────────────────────────────────
# ── ґрунт на зону й на поле (план атомів §4.3; план робочого фактора, F3) ──
# Аналіз ґрунту — вимір за датою відбору, а не за сезоном: атом має адресу
# зони, без сезону й культури, і часову позначку «дата відбору». Поле, де
# зона одна (аналіз «по полю»), має той самий атом із зоною, щоб «Живлення»
# бачило ґрунт без прив'язки до сезону й не плутало польовий висновок із зональним.
ҐРУНТ_ОДИНИЦІ = {"pH_H2O": "од. pH", "pH_KCl": "од. pH", "pH_буф": "од. pH", "P_Bray": "мг/кг",
                 "P_Olsen": "мг/кг", "P_Bray_норм": "мг/кг", "K": "мг/кг", "Ca": "мг/кг", "Mg": "мг/кг",
                 "Na": "мг/кг", "S": "мг/кг", "B": "мг/кг", "Cu": "мг/кг", "Fe": "мг/кг", "Mn": "мг/кг",
                 "Zn": "мг/кг", "NO3_N": "мг/кг", "орг_речовина": "%", "ЄКО": "мг-екв/100 г",
                 "засоленість": "дС/м", "bulk_density": "г/см³", "пісок": "%", "глина": "%", "мул": "%"}
ҐРУНТ_СКЛАД = {"пісок", "глина", "мул", "bulk_density", "USDA_texture"}


def _рівень_фосфору(р):
    """Рівень фосфору зони за шкалою її методу (Bray або Olsen) з протоколу лабораторії; немає — None."""
    from app.core.картка_поля import фосфор_зони
    ф = фосфор_зони(р)
    return ф and {"назва": ф["назва_рівня"], "рівень": ф["рівень"], "рівнів": ф["рівнів"],
                  "метод": ф["метод"], "число": ф["число"]}


def ґрунт_зон(зб, payload, рядки):
    """Рядки `ґрунт.json` цього поля → атоми вимірів на кожну зону."""
    for р in рядки or ():
        дата = р.get("дата_відбору")
        адр = К.адреса(farm=payload.get("farm"), field=payload.get("canonical_field_id"),
                       zone=р.get("zone_id"), temporal_view="дата відбору %s" % (дата or "невідома"),
                       input_snapshot=payload.get("data_snapshot_id"), method_version=payload.get("version"))
        джерело = "протокол %s · відбір %s" % (р.get("протокол") or "без номера", дата or "без дати")
        олсен = "→" in str(р.get("P_method") or "")
        for ключ, одиниця in ҐРУНТ_ОДИНИЦІ.items():
            if ключ not in р:
                continue
            # Фосфор — кожен метод своєю шкалою лабораторії (слово Власника 29.10.2026): число Olsen
            # не зводиться до Bray, тож зона з Olsen атома «на шкалі Bray» не має — лише виміряний Olsen.
            if ключ == "P_Bray_норм" and олсен:
                continue
            зб.атоми.append(К.атом(адр, "склад" if ключ in ҐРУНТ_СКЛАД else "хімія", "measured · %s" % ключ,
                                   р.get(ключ), одиниця=одиниця,
                                   метод=р.get("P_method") if ключ == "P_Bray_норм" else None,
                                   origin=К.ВИМІРЯНО if р.get(ключ) is not None else None, джерело=джерело))
        рівень = _рівень_фосфору(р)
        if рівень:
            зб.атоми.append(К.атом(адр, "хімія", "рівень · P", рівень["назва"],
                                   метод="шкала %s лабораторії" % рівень["метод"],
                                   origin=К.ВИМІРЯНО, джерело=джерело,
                                   примітка="рівень %d з %d за шкалою %s протоколу лабораторії; число %s мг/кг"
                                   % (рівень["рівень"], рівень["рівнів"], рівень["метод"], рівень["число"])))
        if р.get("USDA_texture"):
            зб.атоми.append(К.атом(адр, "склад", "measured · USDA_texture", р["USDA_texture"],
                                   origin=К.ВИМІРЯНО, джерело=джерело))


# ── погода сезону як контекст (план атомів §5; хендоф §4.4; план F5) ──────
# Погода поле-сезону з бази (`weather_season_all`: вікно від посіву до
# збирання на метеоточці поля) стає атомами родини «погода» з адресою
# метеоточки. Довіра — з провенансу ряду: реаналіз Open-Meteo — модель
# (C); власний вимір метеостанції поля був би B. Атоми врожаю сезону
# отримують посилання на погодні атоми того самого сезону.
ПОГОДА_СЕЗОНУ = (("опади_сума_мм", "мм"), ("опади_осінь_мм", "мм"), ("опади_весна_мм", "мм"),
                 ("сума_активних_температур_вище_10", "°C·доба"), ("ET0_сума_мм", "мм"),
                 ("дефіцит_вологи_мм", "мм"), ("днів_Tmax_вище_30", "діб"), ("днів_VPD_вище_2кПа", "діб"),
                 ("днів_Tmin_нижче_мінус15_взимку", "діб"), ("вологість_ґрунту_середня", "м³/м³"),
                 ("T_ґрунту_на_посіві", "°C"), ("днів_вегетації", "діб"))
# Погодні зони «ПЗ_…» — Copernicus ERA5-Land (з 22.10.2026); давні метеоточки — Open-Meteo archive.
ДЖЕРЕЛО_ПОГОДИ = "%s (реаналіз) · вікно посів–збирання · %s"


def _джерело_погоди(точка):
    if str(точка or "").startswith("ПЗ_"):
        return ДЖЕРЕЛО_ПОГОДИ % ("Copernicus ERA5-Land", "погодна зона %d" % int(str(точка)[3:]))
    return ДЖЕРЕЛО_ПОГОДИ % ("Open-Meteo archive", "метеоточка %s" % точка)


def погода_сезонів(зб, payload, рядки):
    """Рядки `weather_season_all` цього поля → погодні атоми сезонів."""
    за_сезоном = {}
    for р in рядки or ():
        if р.get("вікно_підозріле") == "так":
            continue
        адр = К.адреса(farm=payload.get("farm"), field=payload.get("canonical_field_id"), crop=р.get("культура"),
                       harvest_season=р.get("рік"), weather_point=р.get("метеоточка_id"),
                       temporal_view="вікно %s–%s" % (р.get("дата_посіву") or "?", р.get("дата_збирання") or "?"),
                       input_snapshot=payload.get("data_snapshot_id"), method_version=payload.get("version"))
        for ключ, одиниця in ПОГОДА_СЕЗОНУ:
            if ключ in р:
                а = К.атом(адр, "погода", "сезон · %s" % ключ, р.get(ключ), одиниця=одиниця,
                           origin=К.МОДЕЛЬ if р.get(ключ) is not None else None,
                           джерело=_джерело_погоди(р.get("метеоточка_id")),
                           примітка="вікно від %s: %s" % ("факту посіву" if р.get("джерело_вікна") == "факт"
                                                          else "медіани посіву культури", р.get("джерело_вікна")))
                зб.атоми.append(а)
                за_сезоном.setdefault(р.get("рік"), []).append(а["id"])
    # MEMORY → CONTEXT: урожай сезону знає свою погоду.
    for а in зб.атоми:
        if а.get("family") == "урожайність":
            ід = за_сезоном.get((а.get("address") or {}).get("harvest_season"))
            if ід:
                а["weather_context_atom_ids"] = ід


def зібрати(payload, картка_поля=None, рядки_ґрунту=None, рядки_погоди=None):
    """Усі атоми й тлумачення одного поля з payload екрана 03 (+ картка компаса,
    + рядки аналізів ґрунту цього поля для атомів на зону, + погода сезонів)."""
    зб = Збірка()
    for с in payload.get("seasons") or []:
        _сезонний_результат(зб, payload, с)
        for н in с.get("directions") or []:
            _напрям(зб, payload, с, н)
    з_компаса(зб, payload, картка_поля)
    ґрунт_зон(зб, payload, рядки_ґрунту)
    погода_сезонів(зб, payload, рядки_погоди)
    return {"schema": "fieldfactor.field-atoms/v1", "version": К.ВЕРСІЯ,
            "canonical_field_id": payload.get("canonical_field_id"), "farm": payload.get("farm"),
            "input_snapshot": payload.get("data_snapshot_id"),
            "atoms": зб.атоми, "interpretations": зб.тлумачення,
            "denominator": знаменник(зб.атоми), "atoms_are_summable": False}


def знаменник(атоми):
    з = {}
    for а in атоми:
        р = з.setdefault(а["family"], {"known": 0, "unknown": 0, "conflicting": 0})
        р["known" if а["state"] == К.ВІДОМО else "unknown" if а["state"] == К.НЕВІДОМО else "conflicting"] += 1
    return dict(sorted(з.items()))
