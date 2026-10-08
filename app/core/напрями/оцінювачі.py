# -*- coding: utf-8 -*-
"""Девʼять оцінювачів напрямів · кожен дивиться у СВОЇ справжні входи.

ПРАВИЛО, СПІЛЬНЕ ДЛЯ ВСІХ ДЕВʼЯТИ. Оцінювач не є міткою й не є шаблоном: він
читає конкретні записи цього поле-року, називає, що саме побачив, і каже,
чого йому бракує. Відповідь «оцінено, матеріального ефекту не встановлено» —
повноцінна; відповідь «не порахували» без причини — ні.

ЩО ЖОДЕН З НИХ НЕ РОБИТЬ. Не вигадує числа там, де немає джерельної моделі
відгуку. Не оголошує сприятливу практику втратою. Не приписує собі ефект,
власник якого — інший напрям (водний ефект має рівно одного власника —
`water`). Не перетворює брак запису на нуль.

ЗВІДКИ БЕРУТЬСЯ ФАКТИ. З уже зібраного контексту еталона (ознаки полів,
ознаки сезонів, погода), з канонічних оцінок P1, з атрибуції P2, з
авторитету відгуку ґрунту й з наявного зонального протоколу. Нових джерел
правди тут не створюється.
"""
import statistics as st

from app.core import evidence_runtime as E
from app.core import відгук_ґрунту as ВГ
from app.core.напрями import (АВТОРИТЕТ_ПОПЕРЕДНІЙ, БЕЗ_ВХОДУ, БЕЗ_ЖУРНАЛУ,
                              БЕЗ_МОДЕЛІ, ВІДПОВІДЬ_ЗБЕРЕГТИ,
                              ВІДПОВІДЬ_КАНДИДАТ, ВІДПОВІДЬ_НЕМАЄ,
                              ВІДПОВІДЬ_ПІДТРИМАНА, ВЛАСНИК_ЧИСЛА_ІНШИЙ,
                              ЗЕРНО_ПОЛЯ, ЗЕРНО_СЕЗОНУ, НАЗВИ, НЕ_ОЦІНЕНО,
                              НЕЙТРАЛЬНО, НЕВІДОМО, ОБМЕЖУЄ, ОЦІНЕНО,
                              ОЦІНЕНО_ЧАСТКОВО, СПРИЯТЛИВО, ЧАС_НЕ_ЗБІГАЄТЬСЯ,
                              НАПРЯМ_ВАПНУВАННЯ, НАПРЯМ_ВОДА, НАПРЯМ_ГІБРИД,
                              НАПРЯМ_ЖИВЛЕННЯ, НАПРЯМ_ЗАХИСТ,
                              НАПРЯМ_ОБРОБІТОК, НАПРЯМ_РОТАЦІЯ,
                              НАПРЯМ_СІВБА, НАПРЯМ_ТОЧНІСТЬ)


class Оцінка:
    """Результат одного напряму на одній цілі. Містить рівно те, що відоме."""

    __slots__ = ("key", "field", "crop", "season", "scope", "state",
                 "direction", "observations", "positive", "negative",
                 "neutral", "unknown", "mechanisms", "claims", "effects",
                 "strict", "missing_inputs", "missing_reasons", "actions",
                 "response", "applicability", "risk", "origin", "strength",
                 "transferability", "temporal", "source_version",
                 "method_version", "notes")

    def __init__(self, key, field, crop=None, season=None,
                 scope=ЗЕРНО_СЕЗОНУ, **поля):
        self.key = key
        self.field = field
        self.crop = crop
        self.season = season
        self.scope = scope
        self.state = НЕ_ОЦІНЕНО
        self.direction = НЕВІДОМО
        self.observations = []
        self.positive = []
        self.negative = []
        self.neutral = []
        self.unknown = []
        self.mechanisms = []
        self.claims = []
        self.effects = []
        self.strict = []
        self.missing_inputs = []
        self.missing_reasons = []
        self.actions = []
        self.response = ВІДПОВІДЬ_НЕМАЄ
        self.applicability = None
        self.risk = None
        self.origin = None
        self.strength = E.EvidenceStrength.UNASSESSED
        self.transferability = None
        self.temporal = None
        self.source_version = None
        self.method_version = None
        self.notes = []
        for імʼя, значення in поля.items():
            setattr(self, імʼя, значення)

    def як_словник(self, маска=None):
        return {
            "direction_key": self.key,
            "direction_label": НАЗВИ.get(self.key),
            "canonical_field_id": маска or self.field,
            "crop": self.crop,
            "season": self.season,
            "assessment_scope": self.scope,
            # ── чи вдалося оцінити і що саме сказано ───────────────────────
            "evaluation_state": self.state,
            "assessment_direction": self.direction,
            "assessment_direction_is_a_causal_claim": False,
            # ── що саме побачили ──────────────────────────────────────────
            "observations": list(self.observations),
            "positive_evidence": list(self.positive),
            "negative_evidence": list(self.negative),
            "neutral_evidence": list(self.neutral),
            "unknown_evidence": list(self.unknown),
            # ── звідки це в канонічній системі ────────────────────────────
            "applicable_mechanisms": list(self.mechanisms),
            "canonical_claim_references": list(self.claims),
            "effect_estimates": list(self.effects),
            "strict_historical_attributions": list(self.strict),
            "missing_inputs": list(self.missing_inputs),
            "missing_model_reasons": list(self.missing_reasons),
            # ── що з цим можна зробити ────────────────────────────────────
            "possible_actions": list(self.actions),
            "conditional_response": self.response,
            "response_applicability": self.applicability,
            "production_risk": self.risk,
            # ── якість доказу ─────────────────────────────────────────────
            "evidence_origin": self.origin,
            "evidence_strength": self.strength,
            "transferability": self.transferability,
            "temporal_validity": self.temporal,
            "source_version": self.source_version,
            "method_version": self.method_version,
            "notes": list(self.notes),
            # ── межі, які тут не переступаються ───────────────────────────
            "numeric_effect_invented_for_a_qualitative_state": False,
            "favorable_practice_counted_as_loss": False,
            "money_present": False,
        }


def _дія(ід, роль, чому, умови=None):
    """Канонічний кандидат дії. Ід береться з реєстру, а не вигадується."""
    return {"action_id": ід, "role": роль, "why": чому,
            "conditions": умови, "is_a_confirmed_recommendation": False}


# ── 1 · КУЛЬТУРА І ГІБРИД ─────────────────────────────────────────────────

def гібрид(ц, дані):
    """Розміщення культури, її історія на полі й наявні ознаки гібрида."""
    о = Оцінка(НАПРЯМ_ГІБРИД, ц["field"], ц["crop"], ц["season"])
    о.method_version = "crop-placement-view/1.0.0"
    журнал = дані.операція(ц["field"], ц["season"]) or {}
    гібр = (журнал.get("гібрид") or "").strip() or None
    історія = дані.сезони_поля(ц["field"])
    тієї_культури = [р for р in історія if р["crop"] == ц["crop"]]
    інші = [р for р in історія if р["crop"] != ц["crop"]]
    тип = (дані.ознаки(ц["field"]) or {}).get("USDA_texture")
    о.observations.append({
        "what": "crop placed on this field-season",
        "crop": ц["crop"], "season": ц["season"],
        "hybrid_recorded": гібр,
        "seasons_of_this_crop_on_this_field": len(тієї_культури),
        "seasons_of_other_crops_on_this_field": len(інші),
        "soil_texture_class": тип,
        "origin_type": E.OriginType.OBSERVED_RECORD})

    # Відносна поведінка культури на цьому полі проти її ж історії тут.
    порівняння = None
    with_yield = [р for р in тієї_культури if р.get("yield_c_ha")]
    if len(with_yield) >= 2:
        поточний = next((р for р in with_yield if р["season"] == ц["season"]),
                        None)
        інші_роки = [float(р["yield_c_ha"]) for р in with_yield
                     if р["season"] != ц["season"]]
        if поточний and інші_роки:
            медіана = st.median(інші_роки)
            порівняння = {
                "this_season_c_ha": float(поточний["yield_c_ha"]),
                "median_of_other_seasons_c_ha": round(медіана, 4),
                "seasons_compared": len(інші_роки),
                "relative": round(float(поточний["yield_c_ha"]) / медіана, 4)
                if медіана else None,
                "origin_type": E.OriginType.LOCAL_ASSOCIATION,
                "is_causal_identification": False}
            о.observations.append(dict(порівняння,
                                       what="this crop on this field over time"))

    о.state = ОЦІНЕНО if гібр else ОЦІНЕНО_ЧАСТКОВО
    if гібр:
        о.positive.append({
            "what": "the hybrid or variety actually sown is documented",
            "hybrid": гібр,
            "why_it_matters": "a named hybrid makes maturity and placement "
                              "reviewable instead of assumed"})
    else:
        о.missing_inputs.append("recorded_hybrid_or_variety")
        о.missing_reasons.append({
            "reason": БЕЗ_ВХОДУ,
            "what_is_missing": "the operation journal of this field-season "
                               "carries no hybrid or variety",
            "consequence": "maturity group and cultivar suitability cannot be "
                           "judged; no suitability score is manufactured"})
        о.unknown.append({"what": "hybrid or variety suitability",
                          "why": "no cultivar recorded for this field-season"})
    # Жодних характеристик гібрида в довідниках продукту немає — і це
    # називається прямо, а не закривається вигаданим балом.
    о.missing_inputs.append("hybrid_agronomic_characteristics_catalogue")
    о.missing_reasons.append({
        "reason": БЕЗ_МОДЕЛІ,
        "what_is_missing": "no catalogue of maturity group, drought or "
                           "disease tolerance for the recorded hybrids",
        "consequence": "no hybrid suitability score is produced"})

    if порівняння and порівняння.get("relative") is not None:
        if порівняння["relative"] >= 1.05:
            о.direction = СПРИЯТЛИВО
            о.positive.append({
                "what": "this crop performed above its own median on this "
                        "field", "relative": порівняння["relative"],
                "caveat": "a local association over seasons, not a causal "
                          "identification of the placement decision"})
        elif порівняння["relative"] <= 0.95:
            о.direction = ОБМЕЖУЄ
            о.negative.append({
                "what": "this crop performed below its own median on this "
                        "field", "relative": порівняння["relative"],
                "caveat": "weather and management differ between seasons; "
                          "this is a signal to investigate placement, not "
                          "proof the placement was wrong"})
        else:
            о.direction = НЕЙТРАЛЬНО
            о.neutral.append({
                "what": "this crop performed close to its own median here",
                "relative": порівняння["relative"]})
    else:
        о.direction = НЕВІДОМО
        о.unknown.append({
            "what": "whether this crop suits this field better or worse than "
                    "the alternatives",
            "why": "fewer than two completed seasons of this crop on this "
                   "field"})

    о.mechanisms.append("signal.crop_field_mismatch")
    о.actions.append(_дія("action.place_crop", "ADAPT",
                          "crop placement is reviewable from the recorded "
                          "sequence and the field's own history"))
    о.actions.append(_дія("action.select_hybrid", "CANDIDATE",
                          "a hybrid choice exists every season, but no "
                          "cultivar catalogue supports ranking them here",
                          "requires hybrid characteristics"))
    о.response = (ВІДПОВІДЬ_ЗБЕРЕГТИ if о.direction == СПРИЯТЛИВО
                  else ВІДПОВІДЬ_КАНДИДАТ)
    о.applicability = ("placement can be changed next season; the hybrid "
                       "decision cannot be evaluated without a cultivar "
                       "catalogue")
    о.risk = ("changing a crop that performs well here risks losing a "
              "working placement" if о.direction == СПРИЯТЛИВО
              else "a different crop carries its own rotation and market "
                   "constraints")
    о.origin = E.OriginType.OBSERVED_RECORD
    о.strength = (E.EvidenceStrength.LOW if порівняння
                  else E.EvidenceStrength.UNASSESSED)
    о.temporal = E.TemporalState.CURRENT_BY_RULE
    return о


# ── 2 · СІВБА ─────────────────────────────────────────────────────────────

def сівба(ц, дані):
    """Фактична дата й норма сівби проти агрономічного вікна культури."""
    о = Оцінка(НАПРЯМ_СІВБА, ц["field"], ц["crop"], ц["season"])
    о.method_version = "sowing-window-view/1.0.0"
    журнал = дані.операція(ц["field"], ц["season"]) or {}
    погода = дані.погода(ц["field"], ц["crop"], ц["season"]) or {}
    дата = журнал.get("дата_посіву") or погода.get("дата_посіву")
    джерело_дати = (журнал.get("джерело_дати_посіву")
                    or погода.get("джерело_вікна"))
    норма = журнал.get("норма_висіву")
    фактична = str(джерело_дати or "").strip().lower() in (
        "факт", "фактична", "журнал")
    о.observations.append({
        "what": "sowing record of this field-season",
        "sowing_date": дата, "sowing_date_source": джерело_дати,
        "sowing_date_is_recorded_fact": фактична,
        "seeding_rate": норма,
        "seeding_rate_text": журнал.get("норма_висіву_текстом"),
        "origin_type": E.OriginType.OBSERVED_RECORD})

    if not дата:
        о.state = НЕ_ОЦІНЕНО
        о.direction = НЕВІДОМО
        о.missing_inputs.append("sowing_date")
        о.missing_reasons.append({
            "reason": БЕЗ_ВХОДУ,
            "what_is_missing": "no sowing date for this field-season",
            "consequence": "the agronomic window cannot be compared at all"})
        о.unknown.append({"what": "sowing timing", "why": "no date recorded"})
        return о

    # Стан старту приходить із канонічних оцінок P1: холодний ґрунт і сухе
    # посівне ложе вже оцінені там, і другого визначення тут не зʼявляється.
    п1 = дані.оцінки_p1(ц)
    холод = п1.get("П1") or {}
    сухо = п1.get("П2") or {}
    о.mechanisms.extend(["cause.cold_emergence_delay",
                         "cause.seedbed_moisture_limitation"])
    for код, оцінка, що in (("П1", холод, "cold soil at sowing"),
                            ("П2", сухо, "dry seedbed at sowing")):
        if not оцінка:
            continue
        о.claims.append({"legacy_code": код,
                         "cause_id": оцінка.get("cause_id"),
                         "effect_claim_id": оцінка.get("effect_claim_id"),
                         "state_assessment": оцінка.get("state_assessment"),
                         "effect_state": оцінка.get("effect_state")})
        стан = оцінка.get("state_assessment")
        запис = {"what": що, "state": стан,
                 "indicators": оцінка.get("observed_indicators"),
                 "thresholds": оцінка.get("detection_thresholds")}
        if стан == "STATE_PRESENT":
            о.negative.append(запис)
        elif стан == "STATE_ABSENT":
            о.positive.append(dict(запис, why_it_matters=(
                "the establishment condition was checked and found absent: "
                "this is a verified favorable state, not a missing problem")))
        else:
            о.unknown.append(запис)
        if оцінка.get("effect_refusal_reason"):
            о.missing_reasons.append({
                "reason": БЕЗ_МОДЕЛІ,
                "mechanism": оцінка.get("cause_id"),
                "what_is_missing": оцінка.get("effect_refusal_reason"),
                "consequence": "the establishment state is visible; no t/ha "
                               "contribution is invented for it"})

    о.state = ОЦІНЕНО if фактична else ОЦІНЕНО_ЧАСТКОВО
    негативних = len(о.negative)
    if негативних:
        о.direction = ОБМЕЖУЄ
    elif о.positive:
        о.direction = СПРИЯТЛИВО
        о.notes.append("the recorded sowing produced no detected "
                       "establishment limitation; the practice is reported "
                       "as favorable and is not called a loss")
    else:
        о.direction = НЕВІДОМО
    if not фактична:
        о.unknown.append({
            "what": "how precise the sowing window actually was",
            "why": "the sowing date is a crop median, not a recorded fact",
            "reason": БЕЗ_ВХОДУ})
        о.missing_inputs.append("recorded_sowing_date_for_this_field_season")
    if норма is None:
        о.missing_inputs.append("seeding_rate")
        о.unknown.append({"what": "seeding density",
                          "why": "no seeding rate recorded"})

    о.missing_reasons.append({
        "reason": БЕЗ_МОДЕЛІ,
        "what_is_missing": "no published function mapping sowing date or "
                           "seeding rate to a yield fraction for these crops",
        "consequence": "timing and density are reported as states and "
                       "practices; no conditional delta-Y is produced"})
    о.actions.append(_дія("action.adjust_sowing_date",
                          "MAINTAIN" if о.direction == СПРИЯТЛИВО else "ADAPT",
                          "the sowing date is a decision taken every season"))
    if норма is not None:
        о.actions.append(_дія("action.adjust_seeding_rate", "CANDIDATE",
                              "a seeding rate is recorded and can be changed",
                              "no response function available"))
    о.actions.append(_дія("action.assess_establishment", "OBSERVE",
                          "establishment is what would confirm or refute the "
                          "timing decision"))
    о.response = (ВІДПОВІДЬ_ЗБЕРЕГТИ if о.direction == СПРИЯТЛИВО
                  else ВІДПОВІДЬ_КАНДИДАТ)
    о.applicability = ("sowing date and rate are fully controllable next "
                       "season; the size of the response is not quantified")
    о.risk = ("moving a date that already worked risks the establishment it "
              "secured" if о.direction == СПРИЯТЛИВО
              else "an earlier date raises cold and moisture risk, a later "
                   "one shortens the season")
    о.origin = E.OriginType.OBSERVED_RECORD
    о.strength = E.EvidenceStrength.LOW
    о.temporal = E.TemporalState.CURRENT_BY_RULE
    return о


# ── 3 · СИСТЕМА ЖИВЛЕННЯ ──────────────────────────────────────────────────

_ЕЛЕМЕНТИ = (
    ("N", "indicator.nitrogen_rate", None, "action.adjust_nitrogen_rate"),
    ("P", "indicator.soil_phosphorus", "cause.phosphorus_limitation",
     "action.correct_phosphorus"),
    ("K", "indicator.soil_potassium", "cause.potassium_limitation",
     "action.correct_potassium"),
    ("Mg", "indicator.soil_magnesium", "cause.magnesium_limitation",
     "action.correct_magnesium"),
    ("S", "indicator.soil_sulfur", "cause.sulfur_limitation",
     "action.correct_sulfur"),
)
_КОД_ЕЛЕМЕНТА = {"P": "Г3", "K": "Г4", "Mg": "Г5", "S": "Г6", "N": "Г2"}


def живлення(ц, дані):
    """N · P · K · Mg · S: вимір, застосоване, крива відгуку, час проби."""
    о = Оцінка(НАПРЯМ_ЖИВЛЕННЯ, ц["field"], ц["crop"], ц["season"])
    о.method_version = "nutrition-view/1.0.0"
    о.source_version = "soil_response authority via відгук_ґрунту"
    ознаки = дані.ознаки(ц["field"]) or {}
    журнал = дані.операція(ц["field"], ц["season"]) or {}
    п1 = дані.оцінки_p1(ц)
    дата_проби = ознаки.get("state_measured_at")
    рік_проби = ознаки.get("state_as_of_year")
    історичний = bool(рік_проби and int(рік_проби) < int(ц["season"]))

    внесено = {"N": журнал.get("N_кг_га"), "P2O5": журнал.get("P2O5_кг_га"),
               "K2O": журнал.get("K2O_кг_га"), "Mg": журнал.get("Mg_кг_га"),
               "S": журнал.get("S_кг_га")}
    о.observations.append({
        "what": "fertiliser actually applied in this field-season",
        "applied_kg_per_ha": внесено,
        "journal_present": bool(журнал.get("management_source") or журнал),
        "origin_type": E.OriginType.OBSERVED_RECORD})
    о.observations.append({
        "what": "soil nutrient measurements of this field",
        "protocol_date": дата_проби,
        "measured_before_target_season": історичний,
        "measured": {к: ознаки.get(п) for к, п in
                     (("pH_KCl", "pH_KCl"), ("P_Bray", "P_Bray_норм"),
                      ("K", "K"), ("Mg", "Mg"), ("S", "S"),
                      ("organic_matter", "орг_речовина"), ("CEC", "ЄКО"))},
        "origin_type": E.OriginType.DIRECT_MEASUREMENT})

    обмежень, сприятливих, невідомих = 0, 0, 0
    for елемент, показник, причина, дія in _ЕЛЕМЕНТИ:
        код = _КОД_ЕЛЕМЕНТА[елемент]
        оцінка = п1.get(код) or {}
        if оцінка:
            о.claims.append({
                "legacy_code": код, "cause_id": оцінка.get("cause_id"),
                "effect_claim_id": оцінка.get("effect_claim_id"),
                "state_assessment": оцінка.get("state_assessment"),
                "effect_state": оцінка.get("effect_state")})
        if причина:
            о.mechanisms.append(причина)
        стан = оцінка.get("state_assessment")
        поріг = (оцінка.get("detection_thresholds") or [{}])
        запис = {"element": елемент, "state": стан,
                 "indicator": показник,
                 "measured": (оцінка.get("observed_indicators") or {}).get(
                     показник),
                 "threshold": (поріг[0] or {}).get("value") if поріг else None,
                 "threshold_authority": (поріг[0] or {}).get("authority_id")
                 if поріг else None,
                 "applied_this_season_kg_per_ha": внесено.get(
                     {"P": "P2O5", "K": "K2O"}.get(елемент, елемент))}
        if стан == "STATE_PRESENT":
            обмежень += 1
            о.negative.append(запис)
            о.actions.append(_дія(
                дія, "CORRECT",
                "the measured level is below the authority critical level",
                "a corrective application is a future decision; the "
                "historical contribution is not quantified"))
        elif стан == "STATE_ABSENT":
            сприятливих += 1
            о.positive.append(dict(запис, why_it_matters=(
                "the level was measured and is sufficient: a verified "
                "favorable nutrient state")))
        else:
            невідомих += 1
            о.unknown.append(запис)
        if оцінка.get("effect_refusal_reason"):
            о.missing_reasons.append({
                "reason": АВТОРИТЕТ_ПОПЕРЕДНІЙ,
                "element": елемент, "mechanism": причина,
                "what_is_missing": оцінка.get("effect_refusal_reason"),
                "consequence": "the nutrient state is visible; the soil "
                               "response authority is PROVISIONAL and does "
                               "not permit a standalone historical effect"})

    if not історичний and дата_проби:
        о.missing_reasons.append({
            "reason": ЧАС_НЕ_ЗБІГАЄТЬСЯ,
            "protocol_date": дата_проби, "target_season": ц["season"],
            "what_is_missing": "a protocol dated before this season",
            "consequence": "the measured levels serve as CONTEXT for this "
                           "season, not as a measured historical state"})
        о.temporal = E.TemporalState.AGE_KNOWN_VALIDITY_UNASSESSED
    else:
        о.temporal = (E.TemporalState.CURRENT_BY_RULE if історичний
                      else E.TemporalState.DATE_UNKNOWN)

    о.state = (ОЦІНЕНО if (обмежень + сприятливих) >= 4
               else ОЦІНЕНО_ЧАСТКОВО if (обмежень + сприятливих)
               else НЕ_ОЦІНЕНО)
    о.direction = (ОБМЕЖУЄ if обмежень else
                   СПРИЯТЛИВО if сприятливих and not невідомих else
                   НЕЙТРАЛЬНО if сприятливих else НЕВІДОМО)
    if not журнал:
        о.missing_inputs.append("fertiliser_operation_record")
    о.actions.append(_дія("action.soil_sampling", "OBSERVE",
                          "a protocol dated before the season is what would "
                          "turn these levels into historical evidence"))
    о.response = (ВІДПОВІДЬ_КАНДИДАТ if обмежень else
                  ВІДПОВІДЬ_ЗБЕРЕГТИ if о.direction == СПРИЯТЛИВО
                  else ВІДПОВІДЬ_НЕМАЄ)
    о.applicability = ("a corrective application is possible next season; "
                       "its response is evaluated separately from the "
                       "historical gap and is not derived from it")
    о.risk = ("correcting one element while another stays limiting may give "
              "no measurable response" if обмежень else
              "cutting a rate that currently works carries a yield risk")
    о.origin = E.OriginType.DIRECT_MEASUREMENT
    о.strength = E.EvidenceStrength.LOW
    return о


# ── 4 · РОТАЦІЯ ───────────────────────────────────────────────────────────

def ротація(ц, дані):
    """Попередник, послідовність, інтервал повернення, монокультура."""
    о = Оцінка(НАПРЯМ_РОТАЦІЯ, ц["field"], ц["crop"], ц["season"])
    о.method_version = "rotation-view/1.0.0"
    сезон = дані.сезон(ц["field"], ц["season"]) or {}
    попередники = [п for п in (сезон.get("predecessors") or ())]
    п1 = дані.оцінки_p1(ц)
    о.mechanisms.append("cause.rotation_biological_pressure")
    о.observations.append({
        "what": "crop sequence of this field",
        "crop": ц["crop"], "predecessors_most_recent_first": попередники,
        "declared_predecessors": sum(1 for п in попередники if п),
        "same_crop_as_predecessor": сезон.get("same_crop_as_predecessor"),
        "origin_type": E.OriginType.OBSERVED_RECORD})

    стани = []
    for код, що in (("Т3", "unbroken run of the same crop"),
                    ("Т4", "distance back to the previous appearance")):
        оцінка = п1.get(код) or {}
        if not оцінка:
            continue
        стани.append(оцінка.get("state_assessment"))
        о.claims.append({"legacy_code": код,
                         "cause_id": оцінка.get("cause_id"),
                         "effect_claim_id": оцінка.get("effect_claim_id"),
                         "state_assessment": оцінка.get("state_assessment"),
                         "effect_state": оцінка.get("effect_state")})
        запис = {"what": що, "state": оцінка.get("state_assessment"),
                 "indicators": оцінка.get("observed_indicators"),
                 "violation_step": next(
                     (к for к in (оцінка.get("causal_path") or ())
                      if к.startswith("violation.")), None)}
        стан = оцінка.get("state_assessment")
        if стан == "STATE_PRESENT":
            о.negative.append(dict(запис, caveat=(
                "a breached rotation rule is a VIOLATION, not a quantified "
                "yield loss")))
        elif стан == "STATE_ABSENT":
            о.positive.append(dict(запис, why_it_matters=(
                "the rotation rule was checked and holds: a documented "
                "compliant rotation is a useful favorable result")))
        elif стан == "STATE_UNKNOWN":
            о.unknown.append(dict(запис, why=(
                "the journal horizon is shorter than the return interval "
                "being tested")))
        else:
            о.unknown.append(запис)
        if оцінка.get("effect_refusal_reason"):
            о.missing_reasons.append({
                "reason": БЕЗ_МОДЕЛІ,
                "what_is_missing": оцінка.get("effect_refusal_reason"),
                "consequence": "the locked crosswalk routes rotation through "
                               "a violation with no canonical exposure, so "
                               "no historical effect can attach"})

    if not стани:
        о.state = НЕ_ОЦІНЕНО
        о.direction = НЕВІДОМО
        о.missing_inputs.append("crop_sequence_history")
        о.missing_reasons.append({
            "reason": БЕЗ_ВХОДУ,
            "what_is_missing": "no predecessor record for this field-season",
            "consequence": "rotation cannot be assessed"})
        return о
    if all(с == "NOT_TESTABLE_REQUIRED_INPUT_MISSING" for с in стани):
        о.state = НЕ_ОЦІНЕНО
        о.direction = НЕВІДОМО
        о.missing_inputs.append("crop_sequence_history")
    else:
        о.state = (ОЦІНЕНО if all(
            с in ("STATE_PRESENT", "STATE_ABSENT") for с in стани)
            else ОЦІНЕНО_ЧАСТКОВО)
    о.direction = (ОБМЕЖУЄ if о.negative else
                   СПРИЯТЛИВО if о.positive and not о.unknown else
                   НЕЙТРАЛЬНО if о.positive else НЕВІДОМО)
    о.actions.append(_дія(
        "action.adjust_rotation",
        "MAINTAIN" if о.direction == СПРИЯТЛИВО else "CORRECT",
        "the next crop in the sequence is a decision available every season"))
    о.actions.append(_дія("action.place_crop", "ADAPT",
                          "placement and sequence are the same decision seen "
                          "from two directions; the effect is not doubled"))
    о.response = (ВІДПОВІДЬ_ЗБЕРЕГТИ if о.direction == СПРИЯТЛИВО
                  else ВІДПОВІДЬ_КАНДИДАТ if о.negative
                  else ВІДПОВІДЬ_НЕМАЄ)
    о.applicability = ("the sequence is controllable; the size of the "
                       "biological-pressure effect is not quantified in this "
                       "product")
    о.risk = ("lengthening the interval constrains the cropping plan and the "
              "market mix")
    о.origin = E.OriginType.OBSERVED_RECORD
    о.strength = E.EvidenceStrength.LOW
    о.temporal = E.TemporalState.CURRENT_BY_RULE
    return о


# ── 5 · СИСТЕМА ЗАХИСТУ ───────────────────────────────────────────────────

def захист(ц, дані):
    """Гербіциди, фунгіциди, інсектициди, резистентність — за записами.

    У цьому знімку шару захисту НЕМАЄ ЖОДНОЮ КОЛОНКОЮ. Тому напрям не
    вигадує ні програми, ні ефективності, ні відсутності хвороб: він
    називає відсутній шар і ту єдину канонічну оцінку, яка його вже чекає.
    """
    о = Оцінка(НАПРЯМ_ЗАХИСТ, ц["field"], ц["crop"], ц["season"])
    о.method_version = "protection-view/1.0.0"
    журнал = дані.операція(ц["field"], ц["season"]) or {}
    колонки = дані.колонки_журналу()
    захисні = [к for к in колонки
               if any(с in к.lower() for с in
                      ("гербіцид", "фунгіцид", "інсектицид", "препарат",
                       "захист", "moa", "діюч"))]
    о.observations.append({
        "what": "protection records searched in the operation journal",
        "journal_columns_available": len(колонки),
        "protection_columns_found": захисні,
        "operation_record_exists_for_this_season": bool(журнал),
        "origin_type": E.OriginType.OBSERVED_RECORD})

    оцінка = (дані.оцінки_p1(ц).get("Т6") or {})
    о.mechanisms.append("cause.resistance_selection_pressure")
    if оцінка:
        о.claims.append({"legacy_code": "Т6",
                         "cause_id": оцінка.get("cause_id"),
                         "effect_claim_id": оцінка.get("effect_claim_id"),
                         "state_assessment": оцінка.get("state_assessment"),
                         "effect_state": оцінка.get("effect_state")})
    if захисні:
        о.state = ОЦІНЕНО_ЧАСТКОВО
        о.neutral.append({"what": "protection columns exist but carry no "
                                  "mode-of-action declaration",
                          "columns": захисні})
    else:
        о.state = НЕ_ОЦІНЕНО
    о.direction = НЕВІДОМО
    о.missing_inputs.extend(["herbicide_applications", "fungicide_applications",
                             "insecticide_applications",
                             "mode_of_action_per_application",
                             "scouting_observations"])
    о.missing_reasons.append({
        "reason": БЕЗ_ЖУРНАЛУ,
        "what_is_missing": "the snapshot has no protection layer at all: the "
                           "operation journal declares sowing, tillage and "
                           "fertiliser columns only",
        "consequence": "no protection programme, no resistance assessment and "
                       "no efficacy percentage is produced"})
    о.unknown.append({
        "what": "whether disease or pest pressure occurred and how it was "
                "managed",
        "why": "no application and no scouting record",
        "explicit_warning": "a missing scouting record is NOT evidence that "
                            "disease or pests were absent"})
    о.actions.append(_дія("action.scout_crop", "OBSERVE",
                          "scouting is the input that would make this "
                          "direction assessable at all"))
    о.actions.append(_дія("action.rotate_moa", "CANDIDATE",
                          "mode-of-action rotation is the standard "
                          "anti-resistance instrument",
                          "requires a declared mode of action per "
                          "application"))
    о.actions.append(_дія("action.evaluate_protection_efficacy", "OBSERVE",
                          "efficacy cannot be judged without applications "
                          "and observations"))
    о.response = ВІДПОВІДЬ_КАНДИДАТ
    о.applicability = ("the protection programme is fully controllable, but "
                       "nothing about it is currently recorded")
    о.risk = ("acting without records risks both unnecessary applications and "
              "missed pressure")
    о.origin = E.OriginType.UNKNOWN_ORIGIN
    о.strength = E.EvidenceStrength.UNASSESSED
    о.temporal = E.TemporalState.DATE_UNKNOWN
    return о


# ── 6 · ОБРОБІТОК І ТРАФІК ────────────────────────────────────────────────

def обробіток(ц, дані):
    """Записані операції обробітку, їхня частота й фізика ґрунту."""
    о = Оцінка(НАПРЯМ_ОБРОБІТОК, ц["field"], ц["crop"], ц["season"])
    о.method_version = "tillage-view/1.0.0"
    сезон = дані.сезон(ц["field"], ц["season"]) or {}
    ознаки = дані.ознаки(ц["field"]) or {}
    операції = list(сезон.get("обробіток") or ())
    історія = дані.історія_обробітку(ц["field"], ц["season"])
    оцінка = (дані.оцінки_p1(ц).get("Т7") or {})
    о.mechanisms.append("cause.inversion_tillage_structure_degradation")
    о.observations.append({
        "what": "tillage operations recorded in this field-season",
        "operations": операції,
        "seasons_with_a_tillage_record_up_to_this_season": len(історія),
        "soil_texture": {к: ознаки.get(к) for к in
                         ("пісок", "мул", "глина")},
        "usda_texture_class": ознаки.get("USDA_texture"),
        "bulk_density_measured": ознаки.get("bulk_density"),
        "slope_deg": ознаки.get("схил_град"),
        "origin_type": E.OriginType.OBSERVED_RECORD})
    if оцінка:
        о.claims.append({"legacy_code": "Т7",
                         "cause_id": оцінка.get("cause_id"),
                         "effect_claim_id": оцінка.get("effect_claim_id"),
                         "state_assessment": оцінка.get("state_assessment"),
                         "effect_state": оцінка.get("effect_state")})
        стан = оцінка.get("state_assessment")
        показники = оцінка.get("observed_indicators") or {}
        запис = {"what": "frequent inversion tillage across recorded history",
                 "state": стан,
                 "ploughing_share": показники.get("indicator.ploughing_share"),
                 "seasons_with_record": показники.get(
                     "seasons_with_tillage_record"),
                 "inversion_seasons": показники.get(
                     "inversion_tillage_seasons")}
        if стан == "STATE_PRESENT":
            о.negative.append(dict(запис, caveat=(
                "a frequent practice is a VIOLATION of the tillage rule; it "
                "is not a measured compaction and not a quantified loss")))
        elif стан == "STATE_ABSENT":
            о.positive.append(dict(запис, why_it_matters=(
                "inversion tillage is not frequent here: a documented "
                "favorable practice")))
        else:
            о.unknown.append(dict(запис, why=(
                "fewer recorded tillage seasons than the frequency rule "
                "needs; frequency has no denominator")))
        if оцінка.get("effect_refusal_reason"):
            о.missing_reasons.append({
                "reason": БЕЗ_МОДЕЛІ,
                "what_is_missing": оцінка.get("effect_refusal_reason"),
                "consequence": "the practice is visible; no structural "
                               "degradation effect is quantified"})

    if ознаки.get("bulk_density") is None:
        о.missing_inputs.append("measured_bulk_density_or_penetration")
        о.missing_reasons.append({
            "reason": БЕЗ_ВХОДУ,
            "what_is_missing": "no measured bulk density or penetration "
                               "resistance for this field",
            "consequence": "compaction is not claimed as measured; only the "
                           "practice record is reported"})
        о.unknown.append({"what": "actual soil compaction",
                          "why": "no physical measurement"})
    о.missing_inputs.append("field_traffic_record")
    о.unknown.append({"what": "machinery traffic intensity and load",
                      "why": "the journal has no traffic layer"})

    о.state = (ОЦІНЕНО if операції and оцінка.get("state_assessment") in
               ("STATE_PRESENT", "STATE_ABSENT")
               else ОЦІНЕНО_ЧАСТКОВО if операції else НЕ_ОЦІНЕНО)
    о.direction = (ОБМЕЖУЄ if о.negative else
                   СПРИЯТЛИВО if о.positive else НЕВІДОМО)
    if not операції:
        о.missing_inputs.append("tillage_operations_for_this_season")
    о.actions.append(_дія(
        "action.adjust_tillage_system",
        "MAINTAIN" if о.direction == СПРИЯТЛИВО else "ADAPT",
        "the tillage system is chosen every season"))
    о.actions.append(_дія("action.assess_soil_structure", "OBSERVE",
                          "a structure assessment is what would turn the "
                          "practice record into a physical state"))
    о.actions.append(_дія("action.manage_field_traffic", "CANDIDATE",
                          "traffic control is the companion instrument",
                          "requires a traffic record"))
    о.response = (ВІДПОВІДЬ_ЗБЕРЕГТИ if о.direction == СПРИЯТЛИВО
                  else ВІДПОВІДЬ_КАНДИДАТ)
    о.applicability = ("the tillage system is controllable; without a "
                       "measured structural state the benefit of changing it "
                       "is not quantified")
    о.risk = ("reducing tillage changes residue, weed and establishment "
              "behaviour and may need other practices to change with it")
    о.origin = E.OriginType.OBSERVED_RECORD
    о.strength = E.EvidenceStrength.LOW
    о.temporal = E.TemporalState.CURRENT_BY_RULE
    return о


# ── 7 · ВАПНУВАННЯ ────────────────────────────────────────────────────────

def вапнування(ц, дані):
    """Кислотність як стан і вапнування як інструмент — через чинний P4."""
    о = Оцінка(НАПРЯМ_ВАПНУВАННЯ, ц["field"], ц["crop"], ц["season"])
    о.method_version = "liming-view/1.0.0 · reuses app/core/liming.py"
    о.source_version = "soil_response authority via відгук_ґрунту"
    ознаки = дані.ознаки(ц["field"]) or {}
    додаткові = дані.хімія_плюс(ц["field"]) or {}
    оцінка = (дані.оцінки_p1(ц).get("Г1") or {})
    о.mechanisms.append("cause.soil_acidity_constraint")
    показники = оцінка.get("observed_indicators") or {}
    о.observations.append({
        "what": "soil reaction measurements of this field",
        "ph_kcl": ознаки.get("pH_KCl"),
        "ph_water": додаткові.get("pH_H2O"),
        "exchangeable_acidity_percent_of_cec": додаткові.get("H_percent"),
        "buffer_ph": додаткові.get("pH_буф"),
        "cec": ознаки.get("ЄКО"),
        "acidity_measure_used_by_the_engine": показники.get(
            "acidity_measure_used"),
        "protocol_date": ознаки.get("state_measured_at"),
        "ph_method": ознаки.get("ph_method"),
        "ph_depth": ознаки.get("ph_depth"),
        "zones_sampled": ознаки.get("soil_zones"),
        "origin_type": E.OriginType.DIRECT_MEASUREMENT})
    if оцінка:
        о.claims.append({"legacy_code": "Г1",
                         "cause_id": оцінка.get("cause_id"),
                         "effect_claim_id": оцінка.get("effect_claim_id"),
                         "state_assessment": оцінка.get("state_assessment"),
                         "effect_state": оцінка.get("effect_state")})
        стан = оцінка.get("state_assessment")
        запис = {"what": "soil acidity state", "state": стан,
                 "indicators": показники,
                 "thresholds": оцінка.get("detection_thresholds")}
        if стан == "STATE_PRESENT":
            о.negative.append(запис)
        elif стан == "STATE_ABSENT":
            о.positive.append(dict(запис, why_it_matters=(
                "reaction was measured and is inside the working band: a "
                "verified favorable soil state")))
        else:
            о.unknown.append(dict(запис, why=(
                "the authority calibrates the acid side on exchangeable "
                "acidity and the alkaline side on water pH; neither is "
                "available for this field")))
        if оцінка.get("effect_refusal_reason"):
            о.missing_reasons.append({
                "reason": АВТОРИТЕТ_ПОПЕРЕДНІЙ,
                "what_is_missing": оцінка.get("effect_refusal_reason"),
                "consequence": "acidity is visible as a state; the soil "
                               "response authority is PROVISIONAL and does "
                               "not permit a standalone historical effect"})

    рік_проби = ознаки.get("state_as_of_year")
    історичний = bool(рік_проби and int(рік_проби) < int(ц["season"]))
    if not історичний and ознаки.get("state_measured_at"):
        о.missing_reasons.append({
            "reason": ЧАС_НЕ_ЗБІГАЄТЬСЯ,
            "protocol_date": ознаки.get("state_measured_at"),
            "target_season": ц["season"],
            "what_is_missing": "a protocol dated before this season",
            "consequence": "a 2026 laboratory value is not treated as a "
                           "directly measured state of an earlier season"})
        о.temporal = E.TemporalState.AGE_KNOWN_VALIDITY_UNASSESSED
    else:
        о.temporal = (E.TemporalState.CURRENT_BY_RULE if історичний
                      else E.TemporalState.DATE_UNKNOWN)

    # Застосовність самої моделі вапнування — з чинного P4, не з нової.
    застосовність = дані.застосовність_вапнування(ц["field"])
    о.observations.append(dict(застосовність,
                               what="applicability of the existing liming "
                                    "model to this field"))
    о.state = (ОЦІНЕНО if оцінка.get("state_assessment") in
               ("STATE_PRESENT", "STATE_ABSENT") else ОЦІНЕНО_ЧАСТКОВО)
    о.direction = (ОБМЕЖУЄ if о.negative else
                   СПРИЯТЛИВО if о.positive else НЕВІДОМО)
    if о.negative and застосовність.get("liming_model_applicable"):
        о.actions.append(_дія("action.liming", "CORRECT",
                              "measured acidity is outside the working band "
                              "and the existing liming model applies",
                              "rate and product come from the liming screen, "
                              "not from here"))
        о.response = ВІДПОВІДЬ_КАНДИДАТ
    elif о.direction == СПРИЯТЛИВО:
        о.response = ВІДПОВІДЬ_ЗБЕРЕГТИ
        о.notes.append("no liming candidate: reaction is already inside the "
                       "working band")
    else:
        о.response = ВІДПОВІДЬ_НЕМАЄ
    о.actions.append(_дія("action.soil_sampling", "OBSERVE",
                          "exchangeable acidity with the sampling date is "
                          "what the authority actually calibrates on"))
    о.applicability = застосовність.get("note")
    о.risk = ("over-liming raises pH beyond the band and can depress "
              "micronutrient availability")
    о.origin = E.OriginType.DIRECT_MEASUREMENT
    о.strength = E.EvidenceStrength.LOW
    return о


# ── 8 · ВОДНИЙ РЕЖИМ ──────────────────────────────────────────────────────

def вода(ц, дані):
    """Єдиний напрям із числом · споживає відремонтований P1/P2 без змін.

    Водний ефект має РІВНО ОДНОГО власника. Сівба, обробіток і гібрид
    бачать воду як контекст, але числа не отримують: подвійного бронювання
    того самого ефекту тут не виникає.
    """
    о = Оцінка(НАПРЯМ_ВОДА, ц["field"], ц["crop"], ц["season"])
    о.mechanisms.extend(["cause.water_stress",
                         "exposure.critical_phase_water_deficit"])
    п1 = дані.оцінки_p1(ц)
    п2 = дані.атрибуція_p2(ц) or {}
    водні = [п2а for п2а in (п2.get("attributions") or ())
             if п2а.get("cause_id") == "cause.water_stress"]
    первинний = next((а for а in водні if а.get("legacy_code") == "П3"), None)
    о.method_version = ((первинний or {}).get("provenance") or {}).get(
        "water_method_id")
    о.source_version = "FAO_33_DOORENBOS_KASSAM_1979"

    п3 = п1.get("П3") or {}
    показники = п3.get("observed_indicators") or {}
    о.observations.append({
        "what": "critical-phase water exposure of this field-season",
        "critical_phase_start": показники.get("critical_phase_start"),
        "critical_phase_end": показники.get("critical_phase_end"),
        "critical_phase_days": показники.get("critical_phase_days"),
        "critical_phase_eta_etc": показники.get(
            "indicator.crop_water_supply_ratio"),
        "whole_season_eta_etc": показники.get("whole_season_eta_etc"),
        "detection_scope": показники.get("detection_scope"),
        "effect_multiplier_scope": показники.get("effect_multiplier_scope"),
        "phase_evidence": показники.get("phase_evidence"),
        "origin_type": E.OriginType.DERIVED_CALCULATION})
    for код in ("П3", "П4", "П5"):
        оцінка = п1.get(код)
        if оцінка:
            о.claims.append({"legacy_code": код,
                             "cause_id": оцінка.get("cause_id"),
                             "effect_claim_id": оцінка.get("effect_claim_id"),
                             "state_assessment": оцінка.get("state_assessment"),
                             "effect_state": оцінка.get("effect_state")})

    о.actions.append(_дія("action.residue_management", "CANDIDATE",
                          "moisture retention is the standard instrument "
                          "where the critical phase runs dry",
                          "no response function for this farm"))
    о.actions.append(_дія("action.adjust_tillage_system", "CANDIDATE",
                          "tillage changes infiltration and storage; the "
                          "water effect is not re-booked under tillage"))
    о.applicability = ("rainfed: the deficit itself is not controllable; "
                       "retention and crop choice are")
    о.risk = ("residue and reduced tillage change weed and establishment "
              "behaviour")

    if первинний is None:
        о.state = НЕ_ОЦІНЕНО
        о.direction = НЕВІДОМО
        о.missing_inputs.append("p2_water_attribution_for_this_target")
        о.missing_reasons.append({
            "reason": БЕЗ_ВХОДУ,
            "what_is_missing": "this field-season has no P2 attribution row",
            "consequence": "no water pressure, contribution or booking"})
        return о

    тиск = первинний.get("raw_modelled_water_pressure_t_ha")
    внесок = первинний.get("diagnostic_contribution_to_yield_gap_t_ha")
    бронь = первинний.get("booked_physical_loss_t_ha")
    комп = первинний.get("peer_comparator") or {}
    якість = комп.get("water_evidence_quality") or {}
    о.effects.append({
        "cause_id": "cause.water_stress",
        "raw_modelled_water_pressure_t_ha": тиск,
        "diagnostic_contribution_to_yield_gap_t_ha": внесок,
        "raw_pressure_is_explained_shortfall": False,
        "diagnostic_contribution_bounded_by_yield_gap": True,
        "comparator_state": комп.get("comparator_state"),
        "reference_frontier_member_count": комп.get(
            "reference_frontier_member_count"),
        "per_peer_counterfactuals": комп.get("per_peer_counterfactuals"),
        "top3_cutoff_tie_audit": комп.get("top3_cutoff_tie_audit"),
        "water_evidence_quality": якість,
        "unit": "t/ha"})
    if (бронь or 0) > 0:
        о.strict.append({
            "cause_id": "cause.water_stress",
            "effect_claim_id": первинний.get("effect_claim_id"),
            "booked_physical_loss_t_ha": бронь,
            "owner": "P2 strict money-eligible physical booking",
            "single_money_owner": True})
    о.state = ОЦІНЕНО
    стан_п3 = п3.get("state_assessment")
    if (тиск or 0) > 0 and (внесок or 0) > 0:
        о.direction = ОБМЕЖУЄ
        о.negative.append({
            "what": "excess water penalty over the reference frontier peers",
            "diagnostic_contribution_to_yield_gap_t_ha": внесок,
            "strict_booked_t_ha": бронь})
    elif (тиск or 0) > 0:
        о.direction = НЕЙТРАЛЬНО
        о.neutral.append({
            "what": "modelled water pressure without a local yield gap",
            "raw_modelled_water_pressure_t_ha": тиск,
            "why_it_is_not_a_loss": "the field matched or beat its reference; "
                                    "pressure existed but no local shortfall "
                                    "did"})
    elif стан_п3 == "STATE_ABSENT":
        о.direction = СПРИЯТЛИВО
        о.positive.append({
            "what": "no critical-phase water deficit detected",
            "indicators": показники,
            "why_it_matters": "a verified favorable season-water state"})
    else:
        о.direction = НЕЙТРАЛЬНО
        о.neutral.append({"what": "no excess over the reference peers",
                          "state": стан_п3})
    причина = (первинний.get("money_exclusion_reason")
               or первинний.get("attribution_reason"))
    if причина and not (бронь or 0) > 0:
        о.missing_reasons.append({
            "reason": причина,
            "what_is_missing": "strict booking conditions",
            "consequence": "the physical estimate stays diagnostic; it does "
                           "not reduce strict UNATTRIBUTED and does not "
                           "become money"})
    о.response = (ВІДПОВІДЬ_ПІДТРИМАНА if (бронь or 0) > 0
                  else ВІДПОВІДЬ_КАНДИДАТ if (тиск or 0) > 0
                  else ВІДПОВІДЬ_ЗБЕРЕГТИ)
    о.origin = E.OriginType.DERIVED_CALCULATION
    о.strength = (E.EvidenceStrength.LOW if (тиск or 0) > 0
                  else E.EvidenceStrength.UNASSESSED)
    о.transferability = первинний.get("transferability_state")
    о.temporal = E.TemporalState.CURRENT_BY_RULE
    return о


# ── 9 · ТОЧНЕ УПРАВЛІННЯ ──────────────────────────────────────────────────

def точність(ц, дані):
    """Внутрішньопольова неоднорідність за ВИМІРЯНИМИ зонами, не за моделлю."""
    о = Оцінка(НАПРЯМ_ТОЧНІСТЬ, ц["field"], ц["crop"], ц["season"],
               scope=ЗЕРНО_ПОЛЯ)
    о.method_version = "precision-view/1.0.0"
    ознаки = дані.ознаки(ц["field"]) or {}
    зони = дані.зони(ц["field"])
    геометрія = дані.геометрія(ц["field"]) or {}
    о.mechanisms.append("state.within_field_soil_heterogeneity")
    о.observations.append({
        "what": "spatial support available for this field",
        "measured_soil_zones": len(зони),
        "zones_declared_in_the_soil_summary": ознаки.get("soil_zones"),
        "field_contour_available": bool(геометрія.get("має_контур")),
        "field_area_ha": геометрія.get("площа_га"),
        "modelled_zones": None,
        "measured_zonal_yield": None,
        "origin_type": E.OriginType.DIRECT_MEASUREMENT})
    о.missing_inputs.append("measured_zonal_yield")
    о.missing_reasons.append({
        "reason": БЕЗ_ВХОДУ,
        "what_is_missing": "no per-zone yield measurement anywhere in the "
                           "snapshot",
        "consequence": "the benefit of differentiated management is not "
                       "quantified; no zonal yield is invented"})

    if len(зони) < 2:
        о.state = НЕ_ОЦІНЕНО
        о.direction = НЕВІДОМО
        о.missing_inputs.append("zonal_soil_sampling")
        о.unknown.append({
            "what": "within-field heterogeneity",
            "why": "fewer than two measured soil zones on this field",
            "note": "one composite sample cannot show variation"})
        о.actions.append(_дія("action.soil_sampling", "OBSERVE",
                              "zonal sampling is the input that would make "
                              "this direction assessable"))
        о.response = ВІДПОВІДЬ_КАНДИДАТ
        о.applicability = ("zonal sampling is a one-off investment; its "
                           "benefit is not quantified here")
        о.risk = "differentiated management is not automatically beneficial"
        о.origin = E.OriginType.DIRECT_MEASUREMENT
        о.strength = E.EvidenceStrength.UNASSESSED
        о.temporal = E.TemporalState.NOT_TIME_SENSITIVE
        return о

    # Справжній розкид ВИМІРЯНИХ зон. Жодної моделі: це лабораторні рядки.
    розкид = {}
    for ключ, імʼя in (("pH_KCl", "ph_kcl"), ("P_Bray_норм", "p_bray"),
                       ("K", "potassium"), ("Mg", "magnesium"), ("S", "sulfur"),
                       ("H_percent", "exchangeable_acidity_percent")):
        значення = [float(з[ключ]) for з in зони
                    if з.get(ключ) is not None]
        if len(значення) < 2:
            continue
        низ, верх = min(значення), max(значення)
        розкид[імʼя] = {
            "zones": len(значення), "min": round(низ, 4),
            "max": round(верх, 4), "median": round(st.median(значення), 4),
            "spread": round(верх - низ, 4),
            "relative_spread": (round((верх - низ) / st.median(значення), 4)
                                if st.median(значення) else None)}
    о.observations.append({"what": "measured spread across soil zones",
                           "by_indicator": розкид,
                           "origin_type": E.OriginType.DIRECT_MEASUREMENT,
                           "modelled_not_measured": False})
    о.state = ОЦІНЕНО if розкид else ОЦІНЕНО_ЧАСТКОВО
    суттєві = [імʼя for імʼя, р in розкид.items()
               if (р.get("relative_spread") or 0) >= 0.30]
    if суттєві:
        о.direction = ОБМЕЖУЄ
        о.negative.append({
            "what": "material measured heterogeneity between zones",
            "indicators": суттєві,
            "detail": {імʼя: розкид[імʼя] for імʼя in суттєві},
            "caveat": "a uniform application over this spread treats unlike "
                      "zones alike; the gain from differentiating it is not "
                      "quantified"})
        о.actions.append(_дія("action.soil_sampling", "MAINTAIN",
                              "zonal sampling already exists here and is "
                              "what makes the spread visible"))
        о.actions.append(_дія("action.calibrate_application_equipment",
                              "CANDIDATE",
                              "differentiated application needs equipment "
                              "able to vary the rate",
                              "no measured zonal yield response"))
        о.response = ВІДПОВІДЬ_КАНДИДАТ
    else:
        о.direction = СПРИЯТЛИВО
        о.positive.append({
            "what": "measured zones are close to each other",
            "detail": розкид,
            "why_it_matters": "a uniform practice remains a reasonable "
                              "choice: precision management is not "
                              "automatically beneficial"})
        о.response = ВІДПОВІДЬ_ЗБЕРЕГТИ
    о.applicability = ("the spread is measured on soil, not on yield; the "
                       "field conclusion is not transferred to every zone")
    о.risk = ("differentiating without a measured zonal response may move "
              "cost without moving yield")
    о.origin = E.OriginType.DIRECT_MEASUREMENT
    о.strength = E.EvidenceStrength.LOW
    о.temporal = E.TemporalState.NOT_TIME_SENSITIVE
    return о


ОЦІНЮВАЧІ = {
    НАПРЯМ_ГІБРИД: гібрид,
    НАПРЯМ_СІВБА: сівба,
    НАПРЯМ_ЖИВЛЕННЯ: живлення,
    НАПРЯМ_РОТАЦІЯ: ротація,
    НАПРЯМ_ЗАХИСТ: захист,
    НАПРЯМ_ОБРОБІТОК: обробіток,
    НАПРЯМ_ВАПНУВАННЯ: вапнування,
    НАПРЯМ_ВОДА: вода,
    НАПРЯМ_ТОЧНІСТЬ: точність,
}


def оцінити_ціль(ціль, дані):
    """Усі девʼять напрямів на одній цілі. Жоден не пропускається мовчки."""
    from app.core.напрями import КЛЮЧІ
    вихід = []
    for ключ in КЛЮЧІ:
        оцінювач = ОЦІНЮВАЧІ.get(ключ)
        if оцінювач is None:
            raise KeyError("напрям без оцінювача: %s" % ключ)
        вихід.append(оцінювач(ціль, дані))
    return вихід


def специфікація_оцінювачів():
    """Чим саме кожен напрям живиться. Для звіту й сторожі."""
    return {
        "evaluators": len(ОЦІНЮВАЧІ),
        "inputs_by_direction": {
            НАПРЯМ_ГІБРИД: ["operation journal hybrid", "crop sequence",
                            "own-field crop history", "soil texture class"],
            НАПРЯМ_СІВБА: ["recorded sowing date and its source",
                           "seeding rate", "P1 cold start", "P1 dry seedbed"],
            НАПРЯМ_ЖИВЛЕННЯ: ["applied N P K Mg S", "soil laboratory levels",
                              "soil_response critical levels",
                              "protocol date", "P1 Г2…Г6"],
            НАПРЯМ_РОТАЦІЯ: ["predecessors", "P1 Т3 monocrop",
                             "P1 Т4 return interval"],
            НАПРЯМ_ЗАХИСТ: ["operation journal column scan", "P1 Т6"],
            НАПРЯМ_ОБРОБІТОК: ["tillage operations", "tillage history",
                               "texture", "bulk density", "slope", "P1 Т7"],
            НАПРЯМ_ВАПНУВАННЯ: ["pH KCl", "water pH", "exchangeable acidity",
                                "buffer pH", "CEC", "protocol date",
                                "existing liming model applicability",
                                "P1 Г1"],
            НАПРЯМ_ВОДА: ["P1 П3 П4 П5", "P2 water attribution",
                          "per-peer counterfactuals", "tie audit",
                          "evidence quality"],
            НАПРЯМ_ТОЧНІСТЬ: ["measured soil zones", "field geometry",
                              "per-indicator zonal spread"],
        },
        "water_effect_single_owner": НАПРЯМ_ВОДА,
        "no_direction_invents_a_numeric_effect": True,
        "soil_response_authority_reused": True,
        "liming_model_reused": "app/core/liming.py",
    }
