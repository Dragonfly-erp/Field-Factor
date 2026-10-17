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

from app.core import canonical_registry as КР
from app.core import evidence_runtime as E
from app.core import відгук_ґрунту as ВГ
from app.core.напрями import генотип as ГТ
from app.core.напрями import гібрид_d1 as D1
from app.core.напрями.дані import r_bool as НД_r_bool
from app.core.напрями import кількісно as КВ
from app.core.напрями import наука as Н
from app.core.напрями import норма_книга as КНИГА
from app.core.напрями import зведення_сівби as ЗВС
from app.core.напрями import подія_сівби as ПСВ
from app.core.напрями import часові_читання as ЧЧ
from app.core.напрями import (АВТОРИТЕТ_ПОПЕРЕДНІЙ, БЕЗ_АГРОВІКНА, БЕЗ_ВХОДУ,
                              БЕЗ_ЖУРНАЛУ, БЕЗ_ЗОНАЛЬНОГО_ВІДГУКУ,
                              БЕЗ_МОДЕЛІ, ДІЯ_ЛИШЕ_РЕЄСТР, ДІЯ_ЧИННА,
                              КОНТРАСТ_НЕ_ПРИЧИННИЙ, НОРМА_РЕКОНСТРУЙОВАНА,
                              ЧИСЛО_НЕ_ПОРАХОВАНЕ, ЧИСЛО_НУЛЬ,
                              ЧИСЛО_ПОРАХОВАНЕ, ВІДПОВІДЬ_ЗБЕРЕГТИ,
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
                 "method_version", "notes", "components",
                 "quantities", "scenarios")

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
        # Складові оцінки: що саме ВСТАНОВЛЕНО окремо від того, чи практика
        # оптимальна. Сприятливий стан сходів — не доказ оптимальної сівби.
        self.components = {}
        # Кількісний шар: факти, показники й діагностика з одиницями та
        # статусом кожного числа.
        self.quantities = {}
        # Умовні сценарії майбутньої дії. Історичної втрати тут немає.
        self.scenarios = []
        for імʼя, значення in поля.items():
            setattr(self, імʼя, значення)

    def як_словник(self):
        return {
            "direction_key": self.key,
            "direction_label": НАЗВИ.get(self.key),
            "canonical_field_id": self.field,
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
            "component_assessments": dict(self.components),
            "quantities": dict(self.quantities),
            "conditional_scenarios": list(self.scenarios),
            "effect_estimates": [стан_числа(е) for е in self.effects],
            "numeric_effect_state": зведений_стан_числа(self.effects),
            "has_a_computed_numeric_effect": any(
                стан_числа(е)["numeric_state"] in (ЧИСЛО_ПОРАХОВАНЕ,
                                                   ЧИСЛО_НУЛЬ)
                for е in self.effects),
            "strict_historical_attributions": list(self.strict),
            "missing_inputs": list(self.missing_inputs),
            "missing_model_reasons": list(self.missing_reasons),
            # ── що з цим можна зробити ────────────────────────────────────
            "possible_actions": [життєвий_цикл(д) for д in self.actions],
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


def ґрунтовий_час(оцінка, сезон, cause_id=None, дата=None):
    """Чотири різні відповіді про ту саму пробу · класифікатор P2, не свій.

    НАВІЩО ЧУЖИЙ. Правило «проба пізніша за сезон» уже оголошене в
    `app/core/причинність/атрибуція.py`, і другого визначення того самого
    тут не зʼявляється: інакше два місця продукту почали б по-різному
    відповідати на одне питання.

        SEASON_VALID_HISTORICAL_EVIDENCE            проба ПЕРЕД сезоном
        MEASURED_CURRENT_SOIL_STATE                 проба в рік сезону
        RETROSPECTIVE_HYPOTHESIS_…                  проба ПІСЛЯ сезону
        QUANTIFIED_HISTORICAL_EFFECT                є забронь(P2) · не тут

    Четвертий клас цей модуль НЕ видає: кількісний історичний ефект
    існує рівно там, де його забронювала атрибуція.
    """
    from app.core.причинність import атрибуція as А

    запис = dict(оцінка or {})
    запис.setdefault("cause_id", cause_id)
    запис["season"] = сезон
    # Дата проби приходить із канонічної оцінки; якщо цього механізму в P1
    # на цій цілі немає, береться дата протоколу самого поля. Вигаданої
    # дати тут не зʼявляється: немає дати — немає класу.
    показники = dict(запис.get("observed_indicators") or {})
    if not показники.get("measured_at") and дата:
        показники["measured_at"] = дата
    запис["observed_indicators"] = показники
    клас = А.клас_ґрунтового_часу(запис)
    if клас is None:
        return {"soil_evidence_temporal_class": None,
                "reason": "MECHANISM_IS_NOT_AN_ACQUIRED_SOIL_STATE",
                "classifier": "app/core/причинність/атрибуція.py",
                "second_definition_created": False}
    вихід = dict(клас)
    вихід.update({
        "classifier": "app/core/причинність/атрибуція.py",
        "second_definition_created": False,
        "quantified_historical_effect": False,
        "quantified_historical_effect_owner": "P2 strict attribution only",
    })
    return вихід


# Ключі ефекту, що несуть ЧИСЛО. Усе інше в ефекті — провенанс і стани.
ЧИСЛОВІ_КЛЮЧІ = (
    "raw_modelled_water_pressure_t_ha",
    "diagnostic_contribution_to_yield_gap_t_ha",
    "booked_physical_loss_t_ha",
    "effect_t_ha", "effect_fraction",
)


def не_порожнє(щось):
    return bool(щось)


def стан_числа(ефект):
    """Чи в цьому ефекті СПРАВДІ є число — і чи це законний нуль.

    НАВІЩО. Непорожній список ефектів ще не означає пораховане число:
    ефект може нести провенанс і `null` замість величини. Лічильник
    покриття, який рахує сам список, звітує вигадане покриття. Тут кожен
    ефект сам каже, у якому він стані, і `null` НЕ стає нулем.
    """
    if not isinstance(ефект, dict):
        return ефект
    значення = {}
    for ключ in ЧИСЛОВІ_КЛЮЧІ:
        if ключ in ефект:
            значення[ключ] = ефект[ключ]
    числа = [в for в in значення.values() if isinstance(в, (int, float))
             and not isinstance(в, bool)]
    if not числа:
        стан = ЧИСЛО_НЕ_ПОРАХОВАНЕ
    elif any(abs(float(в)) > 1e-9 for в in числа):
        стан = ЧИСЛО_ПОРАХОВАНЕ
    else:
        стан = ЧИСЛО_НУЛЬ
    вихід = dict(ефект)
    вихід.update({
        "numeric_state": стан,
        "numeric_keys_present": sorted(значення),
        "numeric_values_known": len(числа),
        "null_counted_as_zero": False,
    })
    return вихід


def зведений_стан_числа(ефекти):
    """Один стан на весь напрям: пораховане важить більше за нуль."""
    стани = [стан_числа(е)["numeric_state"] for е in ефекти
             if isinstance(е, dict)]
    if not стани:
        return ЧИСЛО_НЕ_ПОРАХОВАНЕ
    for бажаний in (ЧИСЛО_ПОРАХОВАНЕ, ЧИСЛО_НУЛЬ):
        if бажаний in стани:
            return бажаний
    return ЧИСЛО_НЕ_ПОРАХОВАНЕ


def життєвий_цикл(дія):
    """Життєвий цикл канонічної дії · REGISTER_ONLY не є рекомендацією.

    НАВІЩО. У реєстрі частина дій залочена лише за тожсамістю і до рантайму
    не підключена. Віддати її фронтендові без цієї позначки означало б
    показати як чинний інструмент те, чого продукт ще не виконує.
    """
    if not isinstance(дія, dict) or not дія.get("action_id"):
        return дія
    ід = дія["action_id"]
    цикл = None
    if КР.has_entity(ід):
        цикл = getattr(КР.get_entity(ід), "lifecycle_state", None)
    вихід = dict(дія)
    вихід.update({
        "lifecycle_state": цикл,
        "is_runtime_connected": цикл == ДІЯ_ЧИННА,
        "is_an_executable_recommendation": False,
        "register_only_note": (
            "canonical identity is locked but this action is NOT connected to "
            "the product runtime: it is a named instrument, not an executable "
            "recommendation" if цикл == ДІЯ_ЛИШЕ_РЕЄСТР else None),
    })
    return вихід


# ── ГОТОВНІСТЬ ДЛЯ МАЙБУТНЬОГО ПЛАНУВАЛЬНИКА · ОДНЕ ІМʼЯ НА СТАН ─────
#
# Координатор просив, щоб сигнал читався машиною без розбору екранного
# тексту, і назвав саме ці два стани. Прапорці
# `is_a_confirmed_recommendation` / `is_an_executable_recommendation`
# уже казали те саме, але НЕ тими іменами, тому споживач мусив би
# вгадувати. Тут вони отримують канонічне імʼя.
#
# Жодного вирішувача це не вмикає: обидва стани — «ще ні».
НЕ_ОБРАНО = "NOT_YET_SELECTED"
НЕ_ПРИПИС = "NOT_EXECUTABLE_PRESCRIPTION"


def _факт_норми(d1):
    """Записана норма як ФАКТ: значення, оригінальна основа, джерело."""
    контекст = d1.get("agronomic_context") or {}
    запис = контекст.get("seeding_rate_record") or {}
    експерт = d1.get("rate_expert_response") or {}
    return {
        "recorded_value": запис.get("value"),
        "original_unit_class": запис.get("unit_class"),
        "original_unit_text_as_written": запис.get("unit_text"),
        "scaled_basis_used_by_the_model": експерт.get("recorded_rate_basis"),
        "scaled_value_used_by_the_model": експерт.get("recorded_rate"),
        "scaling_changed_only_the_magnitude_not_the_measured_thing": True,
        "source": "FARM_OPERATION_JOURNAL",
        "evidence_level": "A_ESTABLISHED_FIELD_FACT",
        "sown_is_not_established_stand": True,
        "mass_is_not_a_seed_count": True,
        "thousand_seed_weight_recorded": False,
        "germination_recorded": False,
        "why_absent": запис.get("why"),
        "established_plant_population_per_ha": контекст.get(
            "established_plant_population_per_ha"),
    }


def _дія(ід, роль, чому, умови=None, адреса=None):
    """Канонічний кандидат дії. Ід береться з реєстру, а не вигадується.

    `адреса` — ключ СПІЛЬНОГО контексту (§11). Без неї споживач сигналу
    не може сказати, чи генетика й норма дивились на ті самі факти, і
    два напрями могли б забронювати ту саму гривню двічі.
    """
    return {"action_id": ід, "role": роль, "why": чому,
            "conditions": умови, "is_a_confirmed_recommendation": False,
            "shared_context": адреса,
            "both_d1_children_read_this_same_context": bool(адреса),
            # ── МАШИНОЧИТНА ГОТОВНІСТЬ ────────────────────────────────
            "planning_readiness": [НЕ_ОБРАНО, НЕ_ПРИПИС],
            "is_selected_by_any_planner": False,
            "is_an_executable_prescription": False,
            "why_not_executable": "D1 produces a diagnostic and conditional "
                                  "signal only. Selecting an action and "
                                  "turning it into a prescription belongs to "
                                  "Planning, which is not implemented and is "
                                  "not called from here",
            "consumer_must_not_treat_this_as_a_decision": True}


def адреса_контексту(ц, дані, сценарій=None, читання=None):
    """Ключ спільного контексту для цього поле-сезону · §2 і §11.

    Генетика, норма й строк мусять називати ОДНУ адресу. Для озимих рік
    сівби живе окремо від сезону збирання: інакше ріпак, посіяний у
    серпні, і ріпак, зібраний наступного літа, злились би в одну подію.
    """
    журнал = дані.операція(ц["field"], ц["season"]) or {}
    дата = журнал.get("дата_посіву")
    рік_сівби = None
    if isinstance(дата, str) and len(дата) >= 4 and дата[:4].isdigit():
        рік_сівби = int(дата[:4])
    return ЧЧ.адреса(
        farm=getattr(дані, "farm", None),
        field=ц["field"], crop=ц["crop"], harvest_season=ц["season"],
        sowing_year=рік_сівби,
        sowing_event=(None if not дата else "%s|%s|%s"
                      % (ц["field"], ц["crop"], дата)),
        temporal_view=читання, scenario=сценарій,
        input_snapshot=getattr(дані, "знімок", None),
        method_version=D1.ВЕРСІЯ)


def адаптер_сівби(ц, дані):
    """ТОНКИЙ read-only адаптер спільного контексту для «Сівби» · A18.

    §11 дозволяє у «Сівбі» лише адаптер, ПОСИЛАННЯ й відображення ВЖЕ
    ОТРИМАНОГО контексту. Тому тут немає жодного власного обчислення:
    ні дати, ні глибини, ні рівномірності, ні врожайного ефекту.

    АДАПТЕР ПОСИЛАЄТЬСЯ, А НЕ ПЕРЕРАХОВУЄ — І ЦЕ НЕ ДРІБНИЦЯ.
    Перша редакція кликала тут `D1.оцінити` ще раз, щоб «показати вже
    отриманий контекст». Сторожа `d1_гібрид_норма.test_18` одразу
    впала: знак урожаю цілі порахувався ДВІЧІ. Вона стоїть саме проти
    цього, бо два обчислення того самого числа — це два числа, які
    колись розійдуться. Тому адаптер несе АДРЕСУ спільного контексту, а
    склад читає споживач — за тим самим ключем, із напряму D1.

    І немає ДРУГОЇ гривні: напрям строку посилається на
    `action.adjust_sowing_date`, але гривня норми в D1 не бронюється
    вдруге.
    """
    адреса = адреса_контексту(ц, дані)
    return {
        "adapter_version": D1.ВЕРСІЯ,
        "is_read_only": True,
        "computes_nothing_of_its_own": True,
        "shared_context": адреса,
        "shared_context_key": ЧЧ.ключ_кешу(адреса),
        "same_context_id_as_d1": True,
        "facts_shown_here_are_the_same_objects_d1_read": True,
        # ЩО САМЕ ВІДОБРАЖАЄТЬСЯ — і нічого більше. Записана дата тут
        # ЧИТАЄТЬСЯ з журналу, а не рахується: це той самий факт.
        "recorded_sowing_date": (
            (дані.операція(ц["field"], ц["season"]) or {}).get("дата_посіву")),
        # ЦЕ СИРИЙ ЗАПИС ЖУРНАЛУ, А НЕ ДОПУЩЕНИЙ ФАКТИЧНИЙ ДЕНЬ D2.
        #
        # Спільна адреса контексту D1 будувалась із цього значення ще до
        # D2 і лишається незмінною: її склад і ключ кешу є оголошеною
        # тожсамістю D1. Але читач цього блоку мусить бачити, що допуск
        # походження й придатність запису вирішує НЕ тут. Присуд D2 про
        # той самий запис лежить поруч, і саме він каже, чи цей день
        # узагалі є фактичним.
        "recorded_sowing_date_is_the_raw_journal_record": True,
        "recorded_sowing_date_is_not_the_d2_admitted_factual_day": True,
        "the_d2_verdict_on_this_record_is_in": (
            "component_assessments.d2_sowing_event"),
        "d1_shared_address_predates_d2_and_is_unchanged": True,
        # Склад контексту НЕ копіюється сюди: споживач бере його з
        # напряму D1 за тим самим ключем. Копія розійшлася б з
        # оригіналом, а друге обчислення порахувало б знак двічі.
        "read_these_from_the_d1_direction_by_the_same_key": [
            "pre_sowing_phase_climate",
            "rape_start_signal",
            "sourced_sowing_windows",
        ],
        "the_adapter_links_and_does_not_recompute": True,
        "why_it_does_not_recompute": (
            "повторний виклик оцінки D1 рахує знак урожаю цілі ДВІЧІ. "
            "Сторожа одного знака на ціль стоїть саме проти цього: два "
            "обчислення того самого числа — це два числа, які колись "
            "розійдуться"),
        # МЕЖІ ВЛАСНОСТІ ЧИСЛА.
        "creates_no_delta_y": True,
        "creates_no_money": True,
        "does_not_book_the_rate_money_a_second_time": True,
        "why_no_second_money": (
            "контекст строку посилається на action.adjust_sowing_date, але "
            "гривня норми належить D1 і вдруге тут не бронюється"),
        "does_not_open_the_depth_or_uniformity_module": True,
        "the_sowing_petal_is_not_declared_accepted": True,
        "why_not_accepted": (
            "§11 дозволяє тут лише тонкий адаптер. Повний числовий модуль "
            "строку, глибини й рівномірності — наступна пелюстка, і "
            "прийнятою вона цим не стає"),
        "effect_id_is_shared_not_duplicated": True,
    }


# ── 1 · КУЛЬТУРА І ГІБРИД ─────────────────────────────────────────────────


def _паспорт_генотипу(ц, сирий, текстура):
    """Ідентичність, джерельна характеристика й ворота книги.

    ЧОМУ ЦЕ ОКРЕМО ВІД `recorded_hybrid`. У журналі стоїть рядок
    накладної («Насіння гібриду кукурудзи ЛГ30267 (Пончо)»), а не
    назва. Дитина рішення «Гібрид / сорт» мусить показувати, ЩО саме
    розпізнано, що з того джерельно підтверджене, і які рядки книги це
    відчиняє або закриває.

    ПАСПОРТ НЕ ВИНОСИТЬ ПРИСУДУ ПРО НОРМУ. Присуд норми — у книзі й у
    своїй дитині; тут лише генетика та її застосовність.
    """
    ідентичність = ГТ.розібрати(сирий)
    характеристики = ГТ.характеристики(ідентичність)
    код = КНИГА.керована(ц["crop"])
    базове = {
        "layer_version": ГТ.ВЕРСІЯ,
        "recorded_text": сирий,
        "identity": ідентичність,
        "characteristics": характеристики,
        "no_fuzzy_match_to_a_different_genotype": True,
        "a_missing_passport_does_not_make_the_genotype_wrong": True,
        "this_passport_produces_no_rate_verdict": True,
        "why_no_rate_verdict": (
            "норму цих культур судить канонічна книга у своїй дитині "
            "рішення. Генетика тут відчиняє або закриває рядки, але "
            "другої довідки норми не створює"),
        "produces_no_delta_y": True,
        "produces_no_money": True,
    }
    # Passport availability is independent of the rate workbook's crops.
    # An absent rate chapter cannot hide a known (or missing) genotype.
    # Які рядки книги генетика відчиняє, а які закриває САМЕ нею.
    відчинені, закриті, умовні = [], [], []
    for рядок in (КНИГА.М.нормові_рядки(код) if код else ()):
        п = рядок.get("predicates") or {}
        імена = (п.get("named_genotype") or {})
        if імена.get("state") != КНИГА.М.ПОВНО:
            continue
        з = ГТ.збіг(імена.get("names"), ідентичність)
        запис = {"rule_id": рядок["rule_id"],
                 "row_names": імена.get("names"),
                 "match_state": з["state"]}
        if з["state"] == ГТ.ЗБІГ:
            відчинені.append(запис)
        elif з["state"] == ГТ.НЕ_ТОЙ:
            закриті.append(запис)
        else:
            умовні.append(_рядок_із_причиною(запис, з))
    # Сумісність: підтверджена, конфліктна, умовна чи невідома.
    if ідентичність["state"] == ГТ.ВІДСУТНЯ:
        стан = "NO_GENOTYPE_RECORDED"
    elif ідентичність["state"] == ГТ.БАГАТО:
        стан = "AMBIGUOUS_RECORD_SO_COMPATIBILITY_IS_NOT_ESTABLISHED"
    elif характеристики.get("primary_source_read") and any(
            характеристики.get(k) is not None for k in ("fao", "genotype_kind", "maturity_group", "ear_type")):
        стан = "SOURCED_CHARACTERISTICS_AVAILABLE"
    elif any(характеристики.get(k) is not None
             for k in ("fao", "genotype_kind", "maturity_group", "ear_type")):
        стан = "CHARACTERISTIC_EXISTS_BUT_ITS_SOURCE_WAS_NOT_READ"
    else:
        стан = "NO_SOURCED_CHARACTERISTICS_FOR_THIS_NAME"
    return dict(
        базове,
        state=стан,
        workbook_crop_applicable=bool(код),
        soil_texture_class=текстура,
        rows_opened=відчинені,
        rows_closed_by_identity=закриті,
        rows_whose_identity_is_unverified=умовні,
        maturity_was_not_guessed_from_the_name=True,
        ear_type_was_not_inferred_from_fao=True,
    )


def _рядок_із_причиною(запис, збіг):
    """Запис рядка плюс причина невстановленого збігу."""
    return dict(запис, why=збіг.get("why"),
                one_of_the_recorded_names_does_match=збіг.get(
                    "one_of_the_recorded_names_does_match"))


def гібрид(ц, дані, знак=None):
    """Гібрид / сорт і норма висіву · D1 · локальне, потім світова наука.

    ЦЕЙ НАПРЯМ ВОЛОДІЄ ДВОМА СКЛАДОВИМИ. Вибором генотипу (G) і записаною
    нормою висіву / густотою стояння (R), плюс їхньою взаємодією. Дату
    сівби він НЕ забирає — вона лишається за «Сівбою та строками»; вибір
    самої культури він теж не забирає — він за «Ротацією та вибором
    культури». Числа лічить `гібрид_d1`, а доказову бібліотеку світової
    науки тримає `наука.py`; другого еталона, другої ціни й нової броні
    P2 тут не виникає.
    """
    о = Оцінка(НАПРЯМ_ГІБРИД, ц["field"], ц["crop"], ц["season"])
    о.method_version = D1.ВЕРСІЯ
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

    # ── ПАСПОРТ ГЕНОТИПУ · ІДЕНТИЧНІСТЬ, ХАРАКТЕРИСТИКА, ВОРОТА ─────
    паспорт_генотипу = _паспорт_генотипу(ц, гібр, тип)

    о.state = ОЦІНЕНО if гібр else ОЦІНЕНО_ЧАСТКОВО
    if гібр:
        о.positive.append({
            # ── ВЛАСНИК СКЛАДОВОЇ ОГОЛОШЕНИЙ ЯВНО ────────────────────
            #
            # Без цього ключа клієнт не може відрізнити генотипове
            # свідчення від нормового, і в дитині рішення «Норма
            # висіву» генотипів присуд читався б як нормовий.
            "component": D1.ГЕНОТИП,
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
        о.unknown.append({"component": D1.ГЕНОТИП,
                          "what": "hybrid or variety suitability",
                          "why": "no cultivar recorded for this field-season"})
    # ── D1 · ЧИСЛО НАПРЯМУ ───────────────────────────────────────────
    #
    # Каталогу ознак гібридів у продукті як не було, так і немає — і
    # вигаданого бала стиглості чи стійкості тут не зʼявляється. Але
    # відсутність каталогу більше НЕ закриває весь напрям: контраст того
    # самого сезону між полями господарства й перевірений світовий
    # контраст густоти дають число там, де вони справді підходять.
    d1 = D1.оцінити(ц, дані, знак=знак)
    ген, норма_скл = d1["components"]["gene"], d1["components"]["rate"]
    o_іст, o_сцен = d1["historical_diagnostic"], d1["future_opportunity"]
    о.source_version = d1["evidence_version"]
    о.scenarios.extend(d1["future_scenarios"])
    # ── СЦЕНАРНЕ ЧИСЛО · ОКРЕМИМИ РЯДКАМИ УМОВНИХ СЦЕНАРІЇВ ──────────
    #
    # Канал іде саме сюди, у `conditional_scenarios`, а НЕ в
    # `effect_estimates`: інакше `has_a_computed_numeric_effect` почав
    # би рахувати сценарій як пораховану величину факту, і покриття
    # вийшло б завищеним рівно на вигадану частину.
    for _склад in ("rate", "genotype"):
        _сц = (d1.get("numeric_scenario") or {}).get(_склад)
        if _сц:
            о.scenarios.append(_сц)
    модель_ґрунту = (d1.get("agronomic_context") or {}).get(
        "external_modelled_soil") or {}
    if модель_ґрунту.get("evidence_class") == "MODELLED_OR_TRANSFERRED":
        # LOW public 250m / 0–5cm context belongs to D1's observation
        # and solver provenance, NEVER to the measured soil comparator.
        о.observations.append({
            "what": "external modelled topsoil context for genotype and "
                    "seeding-rate hypothesis screening",
            "soil_evidence": модель_ґрунту,
            "not_a_measured_here_soil_lab": True,
            "not_a_field_fertiliser_or_seeding_rate_prescription": True,
            "not_a_y4_p2_causal_or_money_evidence": True,
        })
    о.notes.append({
        "what": "the recorded genotype has no trait or vintage catalogue in "
                "this product",
        "consequence": "no maturity, drought or disease score is produced for "
                       "the named genotype, and no trait is inferred from "
                       "the crop name",
        "what_is_produced_instead": "local same-crop same-year observational "
                                    "comparisons where eligible; world "
                                    "literature without a matched treatment "
                                    "and agroclimate remains context only"})

    # ПРИДАТНІСТЬ РОЗМІЩЕННЯ НЕ ВСТАНОВЛЮЄТЬСЯ ЦИМ КОНТРАСТОМ.
    #
    # Порівняння культури з її ж медіаною інших сезонів на цьому полі — це
    # СПОСТЕРЕЖУВАНИЙ контраст, а не причинна ідентифікація: роки різняться
    # погодою, живленням, захистом і датою сівби. Тому контраст живе як
    # сигнал із названим конфаундингом, а напрям оцінки по ньому НЕ
    # виставляється ні в СПРИЯТЛИВО, ні в ОБМЕЖУЄ.
    контраст = None
    if порівняння and порівняння.get("relative") is not None:
        відносно = порівняння["relative"]
        контраст = ("ABOVE_OWN_FIELD_MEDIAN" if відносно >= 1.05 else
                    "BELOW_OWN_FIELD_MEDIAN" if відносно <= 0.95 else
                    "NEAR_OWN_FIELD_MEDIAN")
        о.neutral.append({
            "what": "observed performance contrast of this crop against its "
                    "own median on this field",
            "contrast": контраст, "relative": відносно,
            "seasons_compared": порівняння["seasons_compared"],
            "confounded_by": ["season weather", "nutrition applied",
                              "protection applied", "sowing date",
                              "predecessor"],
            "is_causal_identification": False,
            "why_it_is_not_a_verdict": "seasons differ in weather and in "
                                       "every other management decision, so "
                                       "this contrast cannot attribute the "
                                       "difference to the placement itself"})
        о.missing_reasons.append({
            "reason": КОНТРАСТ_НЕ_ПРИЧИННИЙ,
            "what_is_missing": "a weather-controlled or replicated comparison "
                               "of this crop against an alternative on this "
                               "field",
            "consequence": "the contrast is reported as a diagnostic signal; "
                           "the placement itself is not called favorable or "
                           "limiting"})
    else:
        о.unknown.append({
            "what": "whether this crop suits this field better or worse than "
                    "the alternatives",
            "why": "fewer than two completed seasons of this crop on this "
                   "field"})
    # ── ДОКАЗ, ЯКИЙ ЧИТАЄ КЛІЄНТ ─────────────────────────────────────
    іст_стан = o_іст.get("status")
    if іст_стан == D1.ОЦІНЕНО_ЧИСЛОМ:
        о.negative.append({
            "what": "orientative diagnostic contribution of the recorded "
                    "hybrid or seeding rate to this season's yield shortfall",
            "component": o_іст.get("subtype"),
            "effect_t_ha": o_іст.get("effect_t_ha"),
            "orientative_diagnostic_uah_per_ha": o_іст.get(
                "orientative_diagnostic_uah_per_ha"),
            "evidence_class": o_іст.get("evidence_class"),
            "is_strict_historical_attribution": False})
    elif іст_стан == D1.ЗАПИСАНЕ_КРАЩЕ:
        о.positive.append({
            "component": o_іст.get("subtype"),
            "what": "the recorded hybrid outperformed the compared "
                    "alternative on this farm in this season",
            "ratio_alternative_over_recorded": o_іст.get(
                "ratio_alternative_over_recorded"),
            "why_it_matters": "a favorable recorded choice is a result, not a "
                              "loss, and it is never valued as one"})
    elif іст_стан == D1.БЕЗ_МАТЕРІАЛЬНОГО_ЕФЕКТУ:
        о.neutral.append({
            "component": o_іст.get("subtype"),
            "what": "no material effect of the recorded hybrid or seeding "
                    "rate was established for this season",
            "evidence_class": o_іст.get("evidence_class")})
    # ── ЕКСПЕРТНИЙ ВІДГУК НОРМИ · СВІДЧЕННЯ З ОГОЛОШЕНИМ ВЛАСНИКОМ ───
    #
    # Під дитиною «Норма висіву» загальні секції свідчень показують лише
    # записи, що САМІ називають свою складову. Тому відповідь експертної
    # моделі приходить сюди з `component`, інакше вона була б невидимою
    # саме там, де потрібна.
    експерт = d1.get("rate_expert_response") or {}
    # ── ПРИСУД ПРО НОРМУ — ЗНАХІДКА, А НЕ НЕВІДОМЕ ──────────────────
    #
    # «Норма придатна для цих умов» — це ВІДПОВІДЬ на питання Власника,
    # навіть коли захищуваного числа за нею немає. Якби вона їхала в
    # «невідоме», екран казав би, що про норму нічого не з'ясовано, —
    # а з'ясовано саме те, що вона не була причиною.
    if експерт.get("suitability"):
        о.neutral.append({
            "component": D1.ГУСТОТА,
            "what": "suitability of the recorded seeding rate for the "
                    "conditions of this field-season",
            "client_label_uk": експерт.get("client_label_uk"),
            "rate_suitability": експерт.get("suitability"),
            "why_this_verdict": експерт.get("why_this_verdict"),
            "comparator": експерт.get("comparator"),
            "why_this_comparator_is_credible_here": експерт.get(
                "why_this_comparator_is_credible_here"),
            "condition_reference_low": експерт.get("condition_reference_low"),
            "condition_reference_high": експерт.get(
                "condition_reference_high"),
            "condition_reference_unit": експерт.get(
                "condition_reference_unit"),
            "signed_delta_y_t_ha": експерт.get("signed_delta_y_t_ha"),
            "signed_delta_y_low_t_ha": експерт.get("signed_delta_y_low_t_ha"),
            "signed_delta_y_high_t_ha": експерт.get(
                "signed_delta_y_high_t_ha"),
            "forward_opportunity_signed_delta_y_t_ha": експерт.get(
                "forward_opportunity_signed_delta_y_t_ha"),
            "they_must_never_be_summed": експерт.get(
                "they_must_never_be_summed"),
            "sensitivity_signed_delta_y_t_ha": експерт.get(
                "sensitivity_signed_delta_y_t_ha"),
            "sensitivity_is_a_labelled_reading_not_the_finding": експерт.get(
                "sensitivity_is_a_labelled_reading_not_the_finding"),
            "no_quantified_credit_is_defensible": експерт.get(
                "no_quantified_credit_is_defensible"),
            "no_penalty_is_supported_on_this_side": експерт.get(
                "no_penalty_is_supported_on_this_side"),
            "this_is_not_a_zero_effect": експерт.get(
                "this_is_not_a_zero_effect"),
            "model_id": експерт.get("model_id"),
            "evidence_strength": експерт.get("evidence_strength"),
            "uncertainty_kind": експерт.get("uncertainty_kind"),
            "is_an_expert_model_not_a_measurement": True,
            "is_a_historical_proven_cause": False,
            "is_a_p2_booking": False,
            "is_causal_identification": False,
            "why_it_is_not_a_proven_cause": "an expert curve with declared "
                                            "assumptions is a conditional "
                                            "reading, not a measured effect "
                                            "of this field's own rate"})
    elif експерт.get("state"):
        о.unknown.append({
            "component": D1.ГУСТОТА,
            "what": "conditional expert response of the recorded seeding "
                    "rate",
            "why": експерт.get("why") or експерт.get("state"),
            "blocked_state": експерт.get("state"),
            "model_id": експерт.get("model_id"),
            "what_would_unblock_it": експерт.get("what_would_unblock_it"),
            "unknown_was_not_replaced_by_zero": True})
    for складова, імʼя in ((ген, "genotype choice"),
                           (норма_скл, "recorded seeding rate")):
        # ── ОБМЕЖЕНЕ НЕВІДОМЕ — ОКРЕМИЙ РЯДОК ────────────────────────
        #
        # Складова, де джерело не виявило різниці, НЕ йде ні в нейтральні
        # (там сказано «ефекту не встановлено», а тут ефект міг бути і
        # просто не видно), ні в один рядок із «входу не записано». Вона
        # йде у невідоме з НАЗВАНОЮ межею: питання ставилось, відповідь
        # є, і вона — смуга, а не нуль.
        if складова.get("status") == D1.НЕ_ВИЯВЛЕНО_ЕФЕКТУ:
            о.unknown.append({
                "component": складова.get("subtype"),
                "what": "the yield effect of the %s on this field-season"
                        % імʼя,
                "why": "the only admissible source could not detect a "
                       "difference within its own resolution",
                "smallest_difference_the_source_could_see_t_ha":
                    складова.get("detection_bound_t_ha"),
                "equivalence": складова.get("equivalence"),
                "this_is_a_bound_not_a_zero_effect": True,
                "transfer_caveats": складова.get("transfer_caveats"),
                "unknown_was_not_replaced_by_zero": True})
            continue
        if складова.get("status") != D1.НЕ_ОЦІНЕНО_СКЛАДОВА:
            continue
        о.unknown.append({
            "component": складова.get("subtype"),
            "what": "the yield effect of the %s on this field-season" % імʼя,
            "why": складова.get("reason"),
            "unknown_was_not_replaced_by_zero": True})
        о.missing_reasons.append({
            "reason": (БЕЗ_ВХОДУ if складова.get("reason") in (
                D1.ГІБРИД_НЕ_ЗАПИСАНИЙ, D1.НОРМА_НЕ_ЗАПИСАНА,
                D1.ОЗНАК_ГІБРИДА_НЕМА, D1.ОДИНИЦЯ_НЕ_РОЗІБРАНА,
                D1.СТОЯННЯ_НЕ_ЗАПИСАНЕ) else БЕЗ_МОДЕЛІ),
            "component": складова.get("subtype"),
            "what_is_missing": складова.get("reason"),
            "consequence": "no effect is produced for this component, and "
                           "the absence of evidence is not a zero effect"})

    # Напрям оцінки стоїть на тому, що ВСТАНОВЛЕНО. Спостережуваний
    # контраст культури з її ж медіаною причинності не дає й присудом не
    # стає; присуд дає рівно складова D1, якщо вона порахувалась.
    о.direction = (ОБМЕЖУЄ if іст_стан == D1.ОЦІНЕНО_ЧИСЛОМ else
                   СПРИЯТЛИВО if іст_стан == D1.ЗАПИСАНЕ_КРАЩЕ else
                   НЕЙТРАЛЬНО if іст_стан in (
                       D1.БЕЗ_МАТЕРІАЛЬНОГО_ЕФЕКТУ,
                       "NO_Y4_SHORTFALL_TO_EXPLAIN") else
                   НЕВІДОМО if контраст is None else НЕЙТРАЛЬНО)
    о.components = {
        "hybrid_recorded": "RECORDED" if гібр else "NOT_RECORDED",
        "observed_performance_contrast": контраст or "NOT_ESTABLISHED",
        "crop_placement_suitability": "NOT_ESTABLISHED",
        "crop_placement_suitability_owner": НАПРЯМ_РОТАЦІЯ,
        # ── ПАСПОРТ ГЕНОТИПУ · БІЛЬШЕ НЕ «ABSENT» ────────────────────
        #
        # Доки джерельних характеристик не було, тут стояло голе
        # `ABSENT`, і дитина «Гібрид / сорт» не мала ЧОГО показувати.
        # Тепер є: ідентичність, відділена від рядка накладної, і
        # джерельна характеристика там, де первинне джерело справді
        # прочитане. Там, де не прочитане, стан каже це словом — і
        # воротами книги таке число не стає.
        "hybrid_trait_catalogue": (
            "SOURCED_FOR_THE_GENOTYPES_ACTUALLY_RECORDED"
            if (паспорт_генотипу or {}).get("characteristics", {}).get("fao")
            is not None else "NO_SOURCE_FOUND_FOR_THIS_NAME"),
        "genotype_passport": паспорт_генотипу,
        # ── G · ГЕНОТИП ──────────────────────────────────────────────
        "gene": {
            "known_id": гібр,
            "availability": ген.get("availability"),
            "availability_detail": ген.get("availability_detail"),
            "origin": ген.get("origin"),
            "temporal_validity": ген.get("temporal_validity"),
            "local_coverage": ген.get("local_coverage"),
            "eligible_evidence_ids": ген.get("eligible_evidence_ids"),
            "context_evidence_ids": ген.get("context_evidence_ids"),
            "evidence_strength": ген.get("evidence_strength"),
            "applicability": ген.get("applicability"),
            "fallback_explanation": ген.get("fallback_explanation"),
            "numeric_value_or_typed_missing_reason": ген.get(
                "numeric_value_or_typed_missing_reason"),
            "status": ген.get("status"),
            "reason": ген.get("reason"),
            "evidence_class": ген.get("evidence_class"),
            "strength": ген.get("strength"),
            "ratio_alternative_over_recorded": ген.get(
                "ratio_alternative_over_recorded"),
            "local_match": ген.get("local_match"),
            "transfer_match": ген.get("transfer_match"),
            # Числова звірка середовища поля з конвертом джерела. Без
            # неї «перенос» читався б як зіставлення, якого ніхто не
            # перевіряв.
            "environment_match": ((ген.get("transfer_match") or {})
                                  .get("environment_match")),
            # ── МЕЖА, А НЕ НУЛЬ ─────────────────────────────────
            # Коли джерело не змогло побачити різницю, читач мусить
            # бачити САМУ МЕЖУ. Інакше «не виявлено» зовні не
            # відрізняється ні від нуля, ні від «не питали».
            "no_effect_detected": bool(ген.get("no_effect_detected")),
            "detection_bound_t_ha": ген.get("detection_bound_t_ha"),
            "equivalence": ген.get("equivalence"),
            "undetected_is_not_zero": ген.get("undetected_is_not_zero"),
            "why_no_point_estimate": ген.get("why_no_point_estimate"),
            "transfer_caveats": ген.get("transfer_caveats"),
            "traits_were_not_inferred_from_the_crop_name": True,
            "class_level_opportunity_is_not_a_defect_of_this_hybrid": True},
        # ── R · НОРМА ВИСІВУ ────────────────────────────────────────
        "rate": {
            "recorded_value": d1["agronomic_context"]["seeding_rate_value"],
            "recorded_unit": d1["agronomic_context"][
                "seeding_rate_unit_class"],
            "actual_plant_population_status": (
                "RECORDED" if d1["agronomic_context"][
                    "established_plant_population_per_ha"]
                else D1.СТОЯННЯ_НЕ_ЗАПИСАНЕ),
            "availability": норма_скл.get("availability"),
            "availability_detail": норма_скл.get("availability_detail"),
            "origin": норма_скл.get("origin"),
            "temporal_validity": норма_скл.get("temporal_validity"),
            "local_coverage": норма_скл.get("local_coverage"),
            "eligible_evidence_ids": норма_скл.get("eligible_evidence_ids"),
            "context_evidence_ids": норма_скл.get("context_evidence_ids"),
            "evidence_strength": норма_скл.get("evidence_strength"),
            "applicability": норма_скл.get("applicability"),
            "fallback_explanation": норма_скл.get("fallback_explanation"),
            "numeric_value_or_typed_missing_reason": норма_скл.get(
                "numeric_value_or_typed_missing_reason"),
            "status": норма_скл.get("status"),
            "reason": норма_скл.get("reason"),
            "evidence_class": норма_скл.get("evidence_class"),
            "strength": норма_скл.get("strength"),
            "ratio_alternative_over_recorded": норма_скл.get(
                "ratio_alternative_over_recorded"),
            "local_match": норма_скл.get("local_match"),
            "transfer_match": норма_скл.get("transfer_match"),
            # Числова звірка середовища поля з конвертом джерела. Без
            # неї «перенос» читався б як зіставлення, якого ніхто не
            # перевіряв.
            "environment_match": ((норма_скл.get("transfer_match") or {})
                                  .get("environment_match")),
            "peer_yield_comparison": норма_скл.get("peer_yield_comparison"),
            # ── МЕЖА, А НЕ НУЛЬ ─────────────────────────────────
            # Коли джерело не змогло побачити різницю, читач мусить
            # бачити САМУ МЕЖУ. Інакше «не виявлено» зовні не
            # відрізняється ні від нуля, ні від «не питали».
            "no_effect_detected": bool(норма_скл.get("no_effect_detected")),
            "detection_bound_t_ha": норма_скл.get("detection_bound_t_ha"),
            "equivalence": норма_скл.get("equivalence"),
            "undetected_is_not_zero": норма_скл.get("undetected_is_not_zero"),
            "why_no_point_estimate": норма_скл.get("why_no_point_estimate"),
            "transfer_caveats": норма_скл.get("transfer_caveats"),
            "arm_envelope": норма_скл.get("arm_envelope"),
            "seed_count_is_not_a_plant_stand": True,
            "emergence_fraction_assumed": False},
        # ── СЕРЕДОВИЩЕ ПОЛЯ · ВІСЬ ЗА ВІССЮ ──────────────────────────
        #
        # Один блок на напрям, не копія в кожній складовій: інакше два
        # списки осей того самого поля могли б розійтись.
        "field_environment": (d1.get("agronomic_context") or {}).get(
            "field_environment"),
        # ── РОЗРІДЖЕНА 2×2 НОРМИ ВИСІВУ ──────────────────────────────
        #
        # Окремий блок саме норми: дитина «Норма висіву» мусить показати
        # СВОЇ числа, а не один заголовок напряму, обраний між генотипом
        # і нормою. Генотип тут ні ховає норму, ні постачає їй гроші.
        "rate_bipolar_2x2": d1.get("rate_bipolar_2x2"),
        # ── РОЗРІДЖЕНА 2×2 ГЕНОТИПУ · ЧОТИРИ НЕЗАЛЕЖНІ ЧИТАННЯ ───────
        #
        # Матриця була ЛИШЕ в норми, і дитина «Гібрид / сорт» показувала
        # тишу там, де мусила показати ПРИЧИНУ.
        #
        # Коментар тут раніше казав «жодного числа не зʼявляється». Це
        # вже не так, і твердження виправлене: внутрішнє минуле
        # масштабує ВЛАСНЕ відношення господарства у тонни спільною
        # функцією ΔY = Y × (R − 1), а зовнішні полюси несуть два РІЗНІ
        # читання — вимір заміни названих генотипів у минулому й схил
        # кохорт у майбутньому. Кожна клітина називає свій час, пару,
        # базис, контекст і метод; число між полюсами не копіюється.
        "genotype_bipolar_2x2": d1.get("genotype_bipolar_2x2"),
        "genotype_field_application": d1.get("genotype_field_application"),
        "rate_comparison": d1.get("rate_comparison"),
        "product_scope": d1.get("product_scope"),
        "rate_clarification": (d1.get("agronomic_context") or {}).get("rate_clarification"),
        "maize_maturity": d1.get("maize_maturity"),
        # ── ЕКСПЕРТНИЙ ВІДГУК НОРМИ · ОКРЕМА ПОВЕРХНЯ ────────────────
        #
        # Owner GO 2026-10-11. Власна роль, власний підпис «умовна
        # експертна оцінка · низька доказовість», власний потік грошей.
        # У клітини 2×2 не заходить: та описує опубліковані контрасти.
        "rate_expert_response": d1.get("rate_expert_response"),
        # ── ПЕРЕДСІВНА ФАЗОВА КЛІМАТОЛОГІЯ · `W01`–`W15`, `D20`–`D24` ─
        #
        # Те, що можна було знати НА ДАТУ РІШЕННЯ, поруч із присудом про
        # норму. Фактична погода сезону лишається окремим шаром: `W15` і
        # `D24` забороняють карати за дощ, якого на дату сівби ніхто не
        # міг знати, тому ці два шари не зливаються.
        "pre_sowing_phase_climate": d1.get("pre_sowing_phase_climate"),
        "rape_start_signal": d1.get("rape_start_signal"),
        "the_pre_sowing_layer_is_not_the_actual_season_weather": True,
        # ── ФАКТ НОРМИ · ЗНАЧЕННЯ, ОРИГІНАЛЬНА ОСНОВА Й ДЖЕРЕЛО ──────
        #
        # Споживач сигналу не має лазити в контекст і не має розбирати
        # екранний текст: сам факт, його ОРИГІНАЛЬНА одиниця так, як
        # записана в журналі, і звідки вона взялась — тут.
        "recorded_rate_fact": _факт_норми(d1),
        "the_expert_response_is_not_a_cell_of_the_2x2": True,
        # Експертна смуга господарства · LOW, окрема категорія
        # провенансу, без DOI і без числа відгуку.
        "farm_expert_band": (d1.get("agronomic_context") or {}).get(
            "farm_expert_band"),
        # Знаковий контраст практики · ЧЕТВЕРТА семантика, ні з чим не
        # сумується й канонічного конверта Y4 не торкається.
        "signed_practice_contrast": d1.get("signed_practice_contrast"),
        "direction_level_selection": d1["direction_level_selection"],
        "source_layers_present": d1["source_layers_present"],
        "external_modelled_soil_context": модель_ґрунту,
        "external_modelled_soil_is_not_a_numeric_yield_response": True,
        "direction_is_partial": d1["direction_is_partial"],
        "a_computed_component_survives_a_missing_sibling": True,
        "mandatory_complete_field_profile_required": False,
        "components_were_summed": False,
        "seeding_rate_effect_owner": НАПРЯМ_ГІБРИД,
        "sowing_date_effect_owner": НАПРЯМ_СІВБА,
        "crop_choice_effect_owner": НАПРЯМ_РОТАЦІЯ,
    }

    о.quantities = dict(
        КВ.гібрид_кількісно(ц["crop"], історія, ц["season"], гібр),
        **КВ.d1_кількісно(d1))
    о.effects.append({
        "effect_claim_id": "effect.d1.hybrid_and_seeding_rate",
        "component": o_іст.get("subtype"),
        "diagnostic_contribution_to_yield_gap_t_ha": o_іст.get("effect_t_ha"),
        "unit": "t/ha",
        "semantic_role": o_іст.get("semantic_role"),
        "status": іст_стан,
        "orientative_diagnostic_uah_per_ha": o_іст.get(
            "orientative_diagnostic_uah_per_ha"),
        "valuation_state": o_іст.get("valuation_state"),
        "y4_shortfall_t_ha": o_іст.get("y4_shortfall_t_ha"),
        "percent_of_the_y4_shortfall_explained": o_іст.get(
            "percent_of_the_y4_shortfall_explained"),
        "diagnostic_contribution_bounded_by_yield_gap": True,
        # ТІ САМІ МЕЖІ, ЩО В КОЖНОГО НЕВОДНОГО ЕФЕКТУ. Сувора бронь має
        # рівно одного власника, і це не цей напрям; канонічними грошима
        # конверта це число теж не стає. Орієнтовна гривня поруч —
        # ОКРЕМА семантична роль, і вона це про себе й каже.
        "result_status": КВ.ЛИШЕ_ДІАГНОСТИКА,
        "evidence_level": КВ.РІВЕНЬ_ДІАГНОЗ,
        "is_strictly_attributed": False,
        "is_money_eligible": False,
        "orientative_diagnostic_valuation_is_not_canonical_money": True,
        "is_strict_historical_attribution": False,
        "is_a_p2_booking": False,
        "reduces_p2_unattributed": False,
        "overlaps": o_іст.get("overlaps"),
        "why_not": o_іст.get("reason") or o_іст.get("why")})
    о.mechanisms.append("signal.crop_field_mismatch")
    о.actions.append(_дія("action.select_hybrid",
                          "ADAPT" if іст_стан in (
                              D1.ОЦІНЕНО_ЧИСЛОМ,
                              D1.БЕЗ_МАТЕРІАЛЬНОГО_ЕФЕКТУ) else "CANDIDATE",
                          "the genotype can be chosen again next season "
                          "for the same crop",
                          "a comparable contrast must actually match: no "
                          "target rate and no named hybrid is prescribed"))
    о.actions.append(_дія("action.adjust_seeding_rate", "CANDIDATE",
                          "the sowing rate is a separate adjustable "
                          "decision from genotype choice",
                          "compare an actual supported change in seed "
                          "rate and establishment; D1 does not prescribe "
                          "a specific norm"))
    о.actions.append(_дія("action.place_crop", "CANDIDATE",
                          "which crop stands on this field is reviewable, but "
                          "that decision belongs to rotation and crop choice",
                          "evaluated by the rotation direction, not here"))
    о.response = (ВІДПОВІДЬ_ПІДТРИМАНА
                  if any((s.get("conditional_delta_y") or 0) > 0
                         for s in d1["future_scenarios"]) else
                  ВІДПОВІДЬ_ЗБЕРЕГТИ if іст_стан == D1.ЗАПИСАНЕ_КРАЩЕ
                  else ВІДПОВІДЬ_КАНДИДАТ)
    о.applicability = ("the genotype and the seeding rate can both be chosen "
                       "again next season; the crop placement itself is "
                       "evaluated by rotation and crop choice, not here")
    о.risk = ("a different genotype or a higher density carries its own "
              "establishment, lodging and seed-cost risk, and the estimated "
              "gain is conditional on a comparable season")
    обрана = (d1["direction_level_selection"].get("selected") or {})
    о.origin = обрана.get("origin_type") or E.OriginType.OBSERVED_RECORD
    о.strength = (обрана.get("strength") or
                  (E.EvidenceStrength.LOW if порівняння
                   else E.EvidenceStrength.UNASSESSED))
    о.transferability = (
        E.TransferabilityState.LIMITED_TRANSFER
        if обрана.get("evidence_class") == D1.СВІТОВИЙ_ПЕРЕНОС else None)
    о.temporal = E.TemporalState.CURRENT_BY_RULE
    о.notes.append({"what": "D1 model and evidence versions",
                    "d1_model_version": d1["d1_model_version"],
                    "evidence_version": d1["evidence_version"],
                    "agronomic_context": d1["agronomic_context"],
                    "overlaps": d1["overlaps"]})
    return о


# ── 2 · СІВБА ─────────────────────────────────────────────────────────────

def _проєкція_d2(ц, дані, подія_d2):
    """Складові D2, які йдуть у payload · проєкція, приватність, ланки.

    Внутрішній блок зведення тут НЕ розкривається: у payload їде лише
    те, що пройшло оголошений перелік дозволеного, і присуд перевірки
    приватності поруч — щоб його було видно, а не лише обіцяно.
    """
    зведене = ЗВС.зведення(ц, дані, подія=подія_d2)
    # Ланки й готовність лежать ВСЕРЕДИНІ проєкції, а не поруч із
    # нею: усе, що їде поруч, не проходить ні переліку дозволеного,
    # ні перевірки приватності.
    return {
        "d2_client_projection": зведене["projection"],
        "d2_projection_privacy": зведене["privacy"],
    }


def сівба(ц, дані):
    """Фактична дата й норма сівби проти агрономічного вікна культури."""
    о = Оцінка(НАПРЯМ_СІВБА, ц["field"], ц["crop"], ц["season"])
    о.method_version = "sowing-window-view/1.1.0"
    # МЕЖА ВЛАСНОСТІ ЧИСЛА · оголошується до будь-якої оцінки.
    # Записана норма висіву лишається тут видимим історичним фактом, а її
    # ефект на урожай оцінює напрям «Гібрид / сорт і норма висіву»: одне
    # число має рівно одного власника.
    о.components = {
        "seeding_rate_yield_effect_owner": НАПРЯМ_ГІБРИД,
        "sowing_date_yield_effect_owner": НАПРЯМ_СІВБА,
    }
    журнал = дані.операція(ц["field"], ц["season"]) or {}
    погода = дані.погода(ц["field"], ц["crop"], ц["season"]) or {}
    # ── ПЕРЕВІРЕНИЙ ФАКТИЧНИЙ КОНТЕКСТ D2 · E1b ─────────────────────────
    #
    # ЩО ЦЕ ВИПРАВЛЯЄ. Тут стояв власний предикат фактичності дати
    # (`факт`/`фактична`/`журнал`), якому не відповідало жодне джерело
    # цього господарства, і погодний fallback: коли журналу не було,
    # датою ставала `дата_посіву` погодного агрегату — а вона на 531
    # поле-сезоні є МЕДІАНОЮ по культурі. Присуд джерельного вікна
    # рахувався саме на цій медіані.
    #
    # Тепер подію, походження й придатність дати називає перевірений
    # селектор D2. Реконструйована дата лишається видимою, але вже не як
    # дата події: вона супроводжує стан сходів, і тільки його.
    подія_d2 = ПСВ.для_цілі(ц["field"], ц["crop"], ц["season"], дані)
    фактична = bool(подія_d2.get("factual_sowing_date_is_available"))
    # ЖОДНОГО ВИВОДУ ДАТИ ТУТ. Перевірений контекст уже сказав, що саме
    # дозволено взяти: `factual_single_day` заповнений ЛИШЕ коли
    # походження допущене й запис придатний, а підтверджений інтервал
    # лишається інтервалом. Початок, кінець і середина інтервалу датою
    # посіву не стають, і недопущений запис — теж.
    дата = подія_d2.get("factual_single_day")
    факт_інтервал = подія_d2.get("factual_interval")
    вхід_вікна = подія_d2.get("window_comparison_input") or {}
    день_для_вікна = вхід_вікна.get("single_day")
    запис_дати = ((подія_d2.get("target_event") or {})
                  .get("date_provenance") or {})
    джерело_дати = (запис_дати.get("stated_provenance")
                    or журнал.get("джерело_дати_посіву"))
    реконструйована = погода.get("дата_посіву")
    норма = журнал.get("норма_висіву")
    о.observations.append({
        "what": "sowing record of this field-season",
        "sowing_date": дата, "sowing_date_source": джерело_дати,
        "sowing_date_is_recorded_fact": фактична,
        "sowing_date_value_state": подія_d2.get("factual_date_value_state"),
        "sowing_date_interval": факт_інтервал,
        # Сирий запис лишається видимим — як ЗАПИС, не як фактичний день.
        "recorded_value_in_the_source": запис_дати.get("recorded_date"),
        "recorded_value_is_not_a_factual_day_unless_stated_above": True,
        "why_no_factual_sowing_date": подія_d2.get("no_factual_date_reason"),
        "seeding_rate": норма,
        "seeding_rate_text": журнал.get("норма_висіву_текстом"),
        "origin_type": E.OriginType.OBSERVED_RECORD})
    if реконструйована and not фактична:
        о.observations.append({
            "what": "a sowing date reconstructed from the weather aggregate",
            "reconstructed_date": реконструйована,
            "reconstruction_source": погода.get("джерело_вікна"),
            "it_is_not_the_sowing_date_of_this_event": True,
            "used_only_for": "the establishment-condition narrative",
            "origin_type": E.OriginType.MODELLED_ESTIMATE})

    # Поріг раннього виходу той самий, що й раніше: у цього поле-сезону
    # немає ЖОДНОГО запису про дату — ні в журналі, ні в погодному
    # агрегаті. Непридатний запис раннім виходом не стає: його причина
    # має бути видимою, а не зникнути разом із напрямом.
    if not (дата or факт_інтервал or реконструйована
            or журнал.get("дата_посіву")):
        о.state = НЕ_ОЦІНЕНО
        о.direction = НЕВІДОМО
        о.missing_inputs.append("sowing_date")
        о.missing_reasons.append({
            "reason": БЕЗ_ВХОДУ,
            "what_is_missing": "no sowing date for this field-season",
            "consequence": "the agronomic window cannot be compared at all"})
        о.unknown.append({"what": "sowing timing", "why": "no date recorded"})
        о.components = dict(о.components or {}, d2_sowing_event=подія_d2,
                            **_проєкція_d2(ц, дані, подія_d2))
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

    # ДВІ РІЗНІ РЕЧІ, ЯКІ НЕ ЗЛИВАЮТЬСЯ В ОДНУ.
    #
    #   стан сходів   — ПЕРЕВІРЕНО канонічним P1: холодний ґрунт і сухе
    #                   ложе або знайдені, або ні. Відсутність обох — це
    #                   справжній сприятливий ДОКАЗ, і він лишається.
    #   практика сівби — чи дата й норма були доречні. Це вимагає
    #                   агрономічного вікна культури, якого в продукті
    #                   НЕМАЄ, і фактичної дати, якої часом теж немає.
    #
    # Тому «дві перевірки не знайшли проблеми» НЕ робить практику сівби
    # сприятливою: напрям називає точне невідоме.
    стан_сходів = (ОБМЕЖУЄ if о.negative else
                   СПРИЯТЛИВО if о.positive else НЕВІДОМО)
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
    # МЕЖА ВЛАСНОСТІ ЧИСЛА. Записана норма висіву лишається тут видимим
    # історичним фактом, але її ефект на урожай оцінює напрям «Гібрид /
    # сорт і норма висіву»: одне число має рівно одного власника.
    о.missing_reasons.append({
        "reason": ВЛАСНИК_ЧИСЛА_ІНШИЙ,
        "what_is_missing": "a seeding-rate yield effect under sowing",
        "owner_direction": НАПРЯМ_ГІБРИД,
        "consequence": "the recorded seeding rate stays here as a documented "
                       "fact; its yield effect is evaluated once, by the "
                       "hybrid, variety and seeding-rate direction"})
    # ── ДЖЕРЕЛЬНЕ ВІКНО СІВБИ · ДЛЯ ДВОХ КУЛЬТУР ВОНО ТЕПЕР Є ───────
    #
    # ЩО ЦЕ ВИПРАВЛЯЄ. Напрям казав «no sourced agronomic sowing window
    # for this crop» КОЖНІЙ культурі. Для озимого ріпаку це вже
    # неправда: канонічна книга називає три різні вікна з датами —
    # `DT02` допустиме 5.08–1.10, `DT03` дорадче 15.08–5.09, `DT04`
    # локальне 15–25.08. Твердження «джерела немає» поряд із книгою, де
    # воно є, — просто хибне.
    #
    # Три вікна НЕ зводяться в одне: `DT03` прямо каже, що дорадчий
    # оптимум «не скасовує ширшого допустимого вікна», а `DT02` називає
    # 1 жовтня крайнім пізнім строком, а не оптимумом. Тому присуд
    # окремий по кожному вікну.
    #
    # Що НЕ змінилось: ΔY тут не народжується й далі. Вікно каже, чи
    # дата в межах джерела, а не скільки центнерів це коштувало.
    #
    # E1b · ПРИСУД ВІКНА СТОЇТЬ ЛИШЕ НА ФАКТИЧНІЙ ДАТІ. `з_датами` і далі
    # означає «ця культура має машинозчитні вікна» — тому всі причини
    # відсутності лишаються такими самими правдивими, як були. Присуд же
    # зʼявляється тільки тоді, коли є записана придатна дата: вікно,
    # порівняне з медіаною по культурі, не є твердженням про цей посів.
    вікна = КНИГА.дата_у_вікнах(ц["crop"], день_для_вікна)
    з_датами = [в for в in вікна if в["state"] == "EXTRACTED"]
    присуди = з_датами if день_для_вікна else []
    if з_датами and not день_для_вікна:
        # Вікно є, а входу для порівняння немає — і причина названа саме
        # та, яку дав перевірений контекст: недопущений запис, непридатний
        # запис або підтверджений інтервал, який чинний порівнювач не бере.
        о.missing_reasons.append({
            "reason": БЕЗ_ВХОДУ,
            "what_is_missing": ("a single recorded sowing day to compare "
                                "against the sourced windows"),
            "window_comparison_state": вхід_вікна.get("state"),
            "why": вхід_вікна.get("why"),
            "consequence": ("the sourced windows stay named but unjudged for "
                            "this event; no boundary of an interval and no "
                            "non-admitted record is used as the day")})
    # ── ТОНКИЙ ЧИТАЛЬНИЙ АДАПТЕР СПІЛЬНОГО КОНТЕКСТУ · §11, A18 ──────
    #
    # «Сівба» бачить ТУ САМУ адресу контексту, що й D1, і той самий
    # погодний сигнал старту. Власного обчислення тут немає, і гривня
    # норми вдруге не бронюється: один effect ID, не два.
    о.components = dict(о.components or {}, **{
        "d1_shared_context_adapter": адаптер_сівби(ц, дані),
        # E1b · перевірений фактичний контекст D2 поруч із рештою:
        # актуальна подія поля, походження й придатність дати, версії
        # входу й механізму читання. Чисел тут немає.
        "d2_sowing_event": подія_d2,
    })
    if присуди:
        о.components = dict(о.components, **{
            "sourced_sowing_windows": вікна,
            "sowing_date_vs_sourced_windows": [
                {"rule_id": в["rule_id"], "window_text": в["window_text"],
                 "verdict": в["verdict"], "rule_status": в["rule_status"]}
                for в in присуди],
            "windows_are_not_averaged_into_one": True,
            "why_not_averaged": "DT03 прямо каже, що дорадчий оптимум не "
                                "скасовує ширшого допустимого вікна, а DT02 "
                                "називає 1 жовтня крайнім пізнім строком, а "
                                "не оптимумом. PR02 забороняє усереднювати "
                                "різні придатні інтервали",
            "the_window_says_nothing_about_yield": True,
            "why_no_yield": "вікно каже, чи дата в межах джерела, а не "
                            "скільки центнерів це коштувало. ΔY потребує "
                            "окремої кривої (D26)",
        })
        о.observations.append({
            "what": "recorded sowing date against the sourced windows of the "
                    "canonical seeding matrix",
            "authority": КНИГА.М.версія(),
            "windows": [{"rule_id": в["rule_id"], "verdict": в["verdict"]}
                        for в in присуди],
            # Вікна `DT*` — оголошені правила затвердженої книги, а не
            # спостереження й не модельна оцінка.
            "origin_type": E.OriginType.NORMATIVE_RULE})
    else:
        # Для решти культур, і для кукурудзи, чиє `DT01` називає межу
        # нечітко («середина квітня»), твердження лишається — але
        # точніше: не «джерела немає», а «джерело дат не дає».
        о.missing_inputs.append("agronomic_sowing_window_for_this_crop")
        о.missing_reasons.append({
            "reason": БЕЗ_АГРОВІКНА,
            "what_is_missing": (
                "the canonical seeding matrix names a sowing window for this "
                "crop but WITHOUT machine-readable dates"
                if вікна else
                "no sourced agronomic sowing window (optimal date range and "
                "seeding rate band) for this crop in this zone"),
            "named_windows_without_dates": [
                {"rule_id": в["rule_id"], "why_no_dates": в["why_no_dates"]}
                for в in вікна] or None,
            "consequence": "the sowing date cannot be called timely or late, "
                           "and the practice is not declared favorable merely "
                           "because two establishment risks were not "
                           "detected"})
    о.unknown.append({
        "what": "whether the sowing date and rate were agronomically suitable",
        "why": ("the recorded date is placed against each sourced window, but "
                "neither the window nor this direction turns that into a "
                "yield effect" if з_датами
                else "no established agronomic window to compare against"),
        "explicit_warning": "the absence of a cold-start or dry-seedbed "
                            "finding is NOT evidence that the sowing decision "
                            "was optimal"})
    # Напрям оцінки стоїть на тому, що встановлено: обмеження сходів — якщо
    # його знайдено; інакше — невідоме щодо практики.
    # Стан сходів оцінений на ДАТІ. Якщо дата виведена, а не записана, то й
    # висновок про сходи стоїть на виведеній даті — і присудом сезону стати
    # не може, хоч і лишається видимим доказом.
    о.direction = ОБМЕЖУЄ if (о.negative and фактична) else НЕВІДОМО
    if о.negative and not фактична:
        о.unknown.append({
            "what": "whether establishment actually limited this season",
            "why": "the establishment check ran on an INFERRED sowing date, "
                   "not a documented one",
            "finding_at_the_inferred_date": ОБМЕЖУЄ,
            "explicit_warning": "a finding computed at an inferred date is a "
                                "hypothesis about this season, not an "
                                "established season-specific limitation"})
    о.components = dict(о.components, **{
        "establishment_conditions": стан_сходів,
        "seeding_rate_recorded": норма is not None,
        "assessment_direction_describes": "THIS_FIELD_SEASON",
        "assessment_direction_describes_this_season": True,
        "establishment_conditions_evaluated_at": (
            "DOCUMENTED_SOWING_INTERVAL" if (фактична and факт_інтервал)
            else "DOCUMENTED_SOWING_DATE" if фактична
            else "INFERRED_SOWING_DATE"),
        "window_comparison_input_state": вхід_вікна.get("state"),
        "season_specific_establishment_effect": (
            стан_сходів if (фактична and стан_сходів != НЕВІДОМО)
            else "NOT_ESTABLISHED"),
        "sowing_date_is_a_recorded_fact": фактична,
        "seeding_rate_recorded": норма is not None,
        "sowing_practice_optimality": "NOT_ESTABLISHED",
        # Оптимальність і далі НЕ встановлена — але причина тепер правдива
        # для кожної культури окремо, а не одна на всіх.
        "why_not_established": (
            "the recorded date is placed against each sourced window of the "
            "canonical matrix, but being inside a window is not a proven "
            "yield optimum: no sourced curve maps date to yield"
            if з_датами and фактична else
            "no recorded sowing date, although the canonical matrix does "
            "name dated windows for this crop" if з_датами else
            "no sourced agronomic window for this crop" if фактична else
            "no recorded sowing date AND no sourced agronomic window for "
            "this crop"),
    })

    # ── E7 · ПУБЛІЧНА АНАЛІТИЧНА ПРОЄКЦІЯ · ПІДКЛЮЧЕНА, НЕ ОКРЕМА ──
    #
    # Окремий модуль проєкції ще не був результатом: доки зведення не
    # стоїть у серверному потоці, клієнт бачив старий вихід. Тепер
    # уся послідовність D2 — подія, факти, погода, аналоги, стан
    # профілів, J і чотири клітини — збирається один раз і виходить
    # ЛИШЕ через оголошений перелік дозволеного.
    о.components = dict(о.components, **_проєкція_d2(ц, дані, подія_d2))
    о.quantities = КВ.сівба_кількісно(дата, джерело_дати, норма, фактична,
                                      придатність=подія_d2)
    о.missing_reasons.append({
        "reason": БЕЗ_МОДЕЛІ,
        "what_is_missing": "no published function mapping sowing date or "
                           "seeding rate to a yield fraction for these crops",
        "consequence": "timing and density are reported as states and "
                       "practices; no conditional delta-Y is produced"})
    о.actions.append(_дія("action.adjust_sowing_date", "ADAPT",
                          "the sowing date is a decision taken every season; "
                          "whether the current one is right is not "
                          "established here"))
    if норма is not None:
        о.actions.append(_дія("action.adjust_seeding_rate", "CANDIDATE",
                              "a seeding rate is recorded and can be changed",
                              "no response function available"))
    о.actions.append(_дія("action.assess_establishment", "OBSERVE",
                          "establishment is what would confirm or refute the "
                          "timing decision"))
    # MAINTAIN_CURRENT_PRACTICE — це присуд про практику. Доки оптимальність
    # практики не встановлена, його тут бути не може: чистий стан сходів на
    # МЕДІАННІЙ даті не є підставою радити «лишити як є».
    о.response = ВІДПОВІДЬ_КАНДИДАТ
    о.applicability = ("sowing date and rate are fully controllable next "
                       "season; neither their suitability nor the size of any "
                       "response is established here")
    о.risk = ("moving a date whose establishment came out clean risks the "
              "establishment it secured" if стан_сходів == СПРИЯТЛИВО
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
    # ЗЕРНО ЦЬОГО НАПРЯМУ — ПОЛЕ, А НЕ СЕЗОН.
    #
    # Лабораторна проба описує ҒРУНТ ПОЛЯ, а не окремий сезон: одна проба
    # стоїть за всіма сезонами поля. Тому напрям оцінює ВИМІРЯНИЙ СТАН ПОЛЯ
    # (це справжня, корисна й перевірювана заява), а вплив на конкретний
    # сезон лишається окремою відповіддю — і вона NOT_ESTABLISHED, доки
    # проба не датована перед сезоном.
    о = Оцінка(НАПРЯМ_ЖИВЛЕННЯ, ц["field"], ц["crop"], ц["season"],
               scope=ЗЕРНО_ПОЛЯ)
    о.method_version = "nutrition-view/2.0.0"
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
    часовий = ґрунтовий_час(п1.get("Г3"), ц["season"],
                            "cause.phosphorus_limitation", дата_проби)
    о.observations.append({
        "what": "soil nutrient measurements of this field",
        "protocol_date": дата_проби,
        "measured_before_target_season": історичний,
        "soil_evidence_temporal": часовий,
        # Та сама польова проба стоїть за КОЖНИМ сезоном цього поля: вона не
        # є незалежним доказом окремо на кожен сезон.
        "field_level_observation_repeated_across_seasons": True,
        "independent_per_season_evidence": False,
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

    # КІЛЬКІСНИЙ ШАР · чинна крива відгуку ґрунту.
    #
    # Крива перенесена з чужих дослідів і її статус у файлі оголошений
    # попереднім. Тому вона дає ДІАГНОСТИКУ (скільки врожаю коштує цей
    # рівень) і УМОВНИЙ СЦЕНАРІЙ (що дала б корекція до критичного
    # рівня) — і НЕ дає суворої історичної причини й грошей леджера.
    урожай_ц = (дані.еталон(ц) or {}).get("actual_t_ha")
    урожай_ц = None if урожай_ц is None else float(урожай_ц) * 10.0
    хімія_поля = дані.хімія_плюс(ц["field"]) or {}
    о.quantities = КВ.живлення_кількісно(
        ознаки, хімія_поля, ц["crop"], урожай_ц,
        елементи=("P", "K", "Mg", "S"), сезон=ц["season"],
        # Методи, які назвав протокол ЦЬОГО господарства.
        методи=КВ.методи_поля(ознаки, хімія_поля))
    о.scenarios = list(о.quantities.get("scenarios") or ())

    # ДРУГИЙ ЩАБЕЛЬ ДРАБИНИ. Канонічні оцінки P1 — найкращий доказ стану
    # елемента, але на новому господарстві їх може ще не бути. Крива
    # відгуку ґрунту при цьому вже рахує: вона дивиться на ВИМІРЯНИЙ
    # рівень проти критичного й не потребує P1. Тому брак P1 не робить
    # напрям «не оціненим» — він лише знижує рівень доказу.
    з_кривої = 0
    if (обмежень + сприятливих) == 0:
        for рядок in (о.quantities.get("indicators") or ()):
            ry = рядок.get("relative_yield")
            if ry is None:
                continue
            з_кривої += 1
            запис = {"element": рядок.get("indicator"),
                     "measured": рядок.get("measured"),
                     "unit": рядок.get("measured_unit"),
                     "critical_level": рядок.get("critical_level"),
                     "relative_yield": ry,
                     "state_source": "soil response authority curve",
                     "state_source_is_P1": False}
            if float(ry) < 1.0:
                обмежень += 1
                о.negative.append(dict(запис, what=(
                    "measured level below the authority critical level")))
            else:
                сприятливих += 1
                о.positive.append(dict(запис, what=(
                    "measured level at or above the authority critical "
                    "level"), why_it_matters=(
                    "a measured sufficient nutrient state")))
        if з_кривої:
            о.notes.append("no P1 nutrient assessment for this target: the "
                           "state comes from the response authority curve on "
                           "the measured level, at a lower evidence level")
    о.state = (ОЦІНЕНО if (обмежень + сприятливих) >= 4
               else ОЦІНЕНО_ЧАСТКОВО if (обмежень + сприятливих)
               else НЕ_ОЦІНЕНО)
    # ВИМІРЯНИЙ СТАН ПОЛЯ І ВПЛИВ НА ЦЕЙ СЕЗОН — ДВІ РІЗНІ РЕЧІ.
    #
    # Проба 2026 року описує поле ЗАРАЗ. Назвати нею 2022-й «обмеженим» —
    # означає судити минуле пізнішим виміром. Тому виміряний стан лишається
    # повністю видимим (числа, пороги, елементи), а присуд САМОГО СЕЗОНУ
    # стоїть лише там, де проба датована ПЕРЕД сезоном.
    клас_часу = (часовий or {}).get("soil_evidence_temporal_class")
    сезонно_чинний = клас_часу == "SEASON_VALID_HISTORICAL_EVIDENCE"
    виміряний_стан = (ОБМЕЖУЄ if обмежень else
                      СПРИЯТЛИВО if сприятливих and not невідомих else
                      НЕЙТРАЛЬНО if сприятливих else НЕВІДОМО)
    # Напрям каже про ПОЛЕ: його виміряний стан. Про сезон він каже окремо.
    о.direction = виміряний_стан
    if not сезонно_чинний:
        о.unknown.append({
            "what": "whether soil nutrition limited or helped THIS season",
            "why": "the only protocol is not dated before this season",
            "soil_evidence_temporal_class": клас_часу,
            "current_measured_field_state": виміряний_стан,
            "explicit_warning": "the measured levels describe the field as "
                                "sampled; they do NOT establish a proven "
                                "influence on this season"})
    о.components = {
        "current_measured_field_state": виміряний_стан,
        "historical_season_effect_assessment": (
            виміряний_стан if сезонно_чинний else "NOT_ESTABLISHED"),
        "measured_nutrient_state": виміряний_стан,
        "assessment_direction_describes": "THE_MEASURED_FIELD_STATE",
        "assessment_direction_describes_this_season": False,
        "elements_below_the_critical_level": обмежень,
        "elements_sufficient": сприятливих,
        "elements_unknown": невідомих,
        "soil_evidence_temporal_class": клас_часу,
        "establishes_a_historical_state_of_this_season": сезонно_чинний,
        "retrospective_hypothesis": (None if сезонно_чинний else {
            "hypothesis": виміряний_стан,
            "protocol_date": дата_проби,
            "target_season": ц["season"],
            "requires_assuming": "the measured state did not change between "
                                 "the season and the sampling date",
            "uncertainty": "unquantified"}),
        "quantified_historical_effect": "NOT_ESTABLISHED",
        "why_not_quantified": "the soil response authority is PROVISIONAL and "
                              "does not permit a standalone historical effect",
    }
    if not журнал:
        о.missing_inputs.append("fertiliser_operation_record")
    if о.quantities.get("diagnostic_total_c_ha") is not None:
        о.effects.append({
            "cause_id": "state.soil_nutrient_supply",
            "diagnostic_loss_t_ha": round(
                о.quantities["diagnostic_total_c_ha"] / 10.0, 4),
            "unit": "t/ha",
            "result_status": КВ.ЛИШЕ_ДІАГНОСТИКА,
            "evidence_level": КВ.РІВЕНЬ_ДІАГНОЗ,
            "authority": КВ.АВТОРИТЕТ_ҒРУНТУ,
            "authority_status": КВ.СТАТУС_АВТОРИТЕТУ,
            "is_strictly_attributed": False,
            "is_money_eligible": False,
            "sums_to_the_yield_gap": False,
            "why_not_strictly_attributed":
                "the response authority is PROVISIONAL and transferred",
        })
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
    о.method_version = "rotation-view/1.1.0"
    # МЕЖА ВЛАСНОСТІ, ЯКУ ЦЕЙ ПАКЕТ ЛИШЕ НАЗИВАЄ, А НЕ РАХУЄ.
    #
    # Вибір САМОЇ КУЛЬТУРИ на це поле належить цьому напрямові; варіанти
    # ВСЕРЕДИНІ записаної культури — гібрид, сорт і норма висіву — ні.
    # Роль напряму оголошується до будь-якої оцінки: вона не залежить від
    # того, чи P1 дав цьому поле-сезону свій присуд про сівозміну.
    о.components = {
        "crop_choice_effect_owner": НАПРЯМ_РОТАЦІЯ,
        "crop_choice_effect_status": "NOT_QUANTIFIED_IN_THIS_PACKAGE",
        "within_crop_variant_effect_owner": НАПРЯМ_ГІБРИД,
        "within_crop_variant_effect_includes": ["genotype or variety choice",
                                                "recorded seeding rate"],
    }
    о.missing_reasons.append({
        "reason": БЕЗ_МОДЕЛІ,
        "what_is_missing": "a sourced response model for the CROP CHOICE "
                           "itself on this field",
        "consequence": "the crop choice is named as this direction's own "
                       "decision and stays unquantified; no number is "
                       "borrowed from the within-crop variant direction"})
    сезон = дані.сезон(ц["field"], ц["season"]) or {}
    попередники = [п for п in (сезон.get("predecessors") or ())]
    п1 = дані.оцінки_p1(ц)
    о.mechanisms.append("cause.rotation_biological_pressure")
    о.quantities = КВ.ротація_кількісно(
        ц["crop"], попередники, дані.сезони_поля(ц["field"]), ц["season"])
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

    # ДРУГИЙ ЩАБЕЛЬ ДРАБИНИ. Без присуду P1 лишаються ФАКТИ послідовності:
    # інтервал повернення, скільки років поспіль, частка культури в записі.
    # Вони пораховані, тому «не оцінено» тут було б неправдою.
    факти_є = any((о.quantities.get(к) or {}).get("value") is not None
                  for к in ("return_interval_years",
                            "consecutive_years_of_this_crop",
                            "share_of_the_recorded_rotation"))
    if not стани:
        о.state = ОЦІНЕНО_ЧАСТКОВО if факти_є else НЕ_ОЦІНЕНО
        о.direction = НЕВІДОМО
        о.missing_inputs.append("p1_rotation_rule_assessment")
        о.missing_reasons.append({
            "reason": БЕЗ_ВХОДУ,
            "what_is_missing": "no P1 rotation rule assessment for this "
                               "field-season",
            "consequence": ("the sequence facts are computed; the rule "
                            "verdict is not" if факти_є
                            else "rotation cannot be assessed at all")})
        if факти_є:
            о.neutral.append({
                "what": "crop sequence facts of this field",
                "return_interval_years": (о.quantities.get(
                    "return_interval_years") or {}).get("value"),
                "consecutive_years": (о.quantities.get(
                    "consecutive_years_of_this_crop") or {}).get("value"),
                "rule_verdict": "NOT_ESTABLISHED"})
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
    о.applicability = ("the sequence and the choice of crop for this field "
                       "are controllable; the size of the biological-pressure "
                       "effect and of the crop-choice effect is not "
                       "quantified in this product, and variants within the "
                       "recorded crop belong to the hybrid, variety and "
                       "seeding-rate direction")
    о.risk = ("lengthening the interval constrains the cropping plan and the "
              "market mix")
    о.origin = E.OriginType.OBSERVED_RECORD
    о.strength = E.EvidenceStrength.LOW
    о.temporal = E.TemporalState.CURRENT_BY_RULE
    return о


# ── 5 · СИСТЕМА ЗАХИСТУ ───────────────────────────────────────────────────

def захист(ц, дані):
    """Обробки, діючі речовини, ротація MoA й ризик резистентності.

    ШАР ЗАХИСТУ В БАЗІ ЄСТЬ. Він лежить не колонками журналу сівби, а
    окремими таблицями — подіями обробок, навантаженням діючої речовини,
    MoA за рік і вироком конвеєра про резистентність. Тому напрям читає
    записане, а не оголошує шар відсутнім.

    ЧОГО ВІН НЕ РОБИТЬ. Не вигадує відсотка ефективності. Не рахує втрати
    від хвороб. Не оголошує відсутність скаутингу відсутністю тиску. Норми
    в подіях здебільшого РЕКОНСТРУЙОВАНІ з каталогу — і це сказано, а не
    подано як виміряну дозу.
    """
    о = Оцінка(НАПРЯМ_ЗАХИСТ, ц["field"], ц["crop"], ц["season"])
    о.method_version = "protection-view/2.0.0"
    о.source_version = "FRAC · HRAC · IRAC mode-of-action classifications"
    події = дані.захист_сезону(ц["field"], ц["season"])
    діючі = дані.діючі_речовини(ц["field"], ц["season"])
    moa_рядки = дані.moa_сезону(ц["field"], ц["season"])
    резист = дані.резистентність(ц["field"])
    о.mechanisms.append("cause.resistance_selection_pressure")

    пестициди = [п for п in події
                 if str(п.get("клас") or "").strip().lower() in
                 ("гербіцид", "фунгіцид", "інсектицид", "десикант",
                  "гліфосат-допосівний")]
    за_класом = {}
    for п in пестициди:
        клас = str(п.get("клас") or "невідомо").strip()
        за_класом[клас] = за_класом.get(клас, 0) + 1
    moa_коди = sorted({str(п.get("moa_code")) for п in пестициди
                       if п.get("moa_code")})
    впевненість = {}
    прапорці = {}
    for п in події:
        впевненість[str(п.get("впевненість"))] = впевненість.get(
            str(п.get("впевненість")), 0) + 1
        if п.get("прапорець"):
            прапорці[п["прапорець"]] = прапорці.get(п["прапорець"], 0) + 1
    о.observations.append({
        "what": "protection applications recorded for this field-season",
        "application_events": len(події),
        "pesticide_events": len(пестициди),
        "events_by_class": dict(sorted(за_класом.items())),
        "distinct_modes_of_action": moa_коди,
        "sources": дані.джерела_захисту(),
        "origin_type": E.OriginType.OBSERVED_RECORD})
    if не_порожнє(діючі):
        реконструйовані = sum(
            1 for р in діючі
            if float(р.get("частка_реконструйована") or 0) > 0)
        о.observations.append({
            "what": "active ingredient load of this field-season",
            "active_ingredient_rows": len(діючі),
            "rows_with_a_reconstructed_rate": реконструйовані,
            "grams_of_ai_per_ha_total": round(sum(
                float(р.get("г_д_р_на_га") or 0) for р in діючі), 3),
            "rate_is_a_measured_applied_dose": False,
            "origin_type": E.OriginType.DERIVED_CALCULATION})

    if not події:
        о.state = НЕ_ОЦІНЕНО
        о.direction = НЕВІДОМО
        о.missing_inputs.extend(["protection_applications_for_this_season",
                                 "scouting_observations"])
        о.missing_reasons.append({
            "reason": БЕЗ_ВХОДУ,
            "what_is_missing": "the protection layer exists for this farm but "
                               "carries no application for this field-season",
            "sources_checked": дані.джерела_захисту(),
            "consequence": "no programme, no resistance reading and no "
                           "efficacy percentage for this season"})
        о.unknown.append({
            "what": "whether disease or pest pressure occurred this season",
            "why": "no application recorded and no scouting record anywhere",
            "explicit_warning": "a missing record is NOT evidence that "
                                "disease or pests were absent"})
        о.actions.append(_дія("action.scout_crop", "OBSERVE",
                              "scouting is what would make the pressure "
                              "itself visible"))
        о.components = {
            "recorded_applications": "NONE_FOR_THIS_SEASON",
            "season_specific_programme": "NOT_RECORDED",
            "season_specific_protection_effect": "NOT_ESTABLISHED",
            "protection_efficacy": "NOT_ESTABLISHED",
            "why_not_established": "no application recorded for this "
                                   "field-season"}
        о.response = ВІДПОВІДЬ_КАНДИДАТ
        о.applicability = ("the protection programme is controllable; this "
                           "season has no record to assess")
        о.risk = "acting without records risks both waste and missed pressure"
        о.origin = E.OriginType.OBSERVED_RECORD
        о.strength = E.EvidenceStrength.UNASSESSED
        о.temporal = E.TemporalState.DATE_UNKNOWN
        return о

    # ── ВИРОК РЕЗИСТЕНТНОСТІ · беремо ЧУЖИЙ, не рахуємо свій ──────────────
    критичні = [р for р in резист if str(р.get("стан")) == "критично"]
    сигнали = [р for р in резист if str(р.get("стан")) == "сигнал"]
    у_нормі = [р for р in резист if str(р.get("стан")) == "у межах норми"]
    if резист:
        о.observations.append({
            "what": "resistance verdict of the existing pipeline for this "
                    "field, by mode of action",
            "moa_rows": len(резист),
            "critical": len(критичні), "signal": len(сигнали),
            "within_norm": len(у_нормі),
            "highest_risk_classes": sorted({
                str(р.get("ризик_резистентності")) for р in резист
                if р.get("ризик_резистентності")}),
            "verdict_source": "resistance_field.json · existing pipeline",
            "recomputed_here": False,
            # Вирок стоїть на ПОЛІ за всі роки, а не на цьому сезоні окремо.
            "scope": "FIELD_ACROSS_RECORDED_YEARS",
            "independent_per_season_evidence": False,
            "origin_type": E.OriginType.DERIVED_CALCULATION})

    о.quantities = КВ.захист_кількісно(події, діючі, moa_рядки)
    оцінка = (дані.оцінки_p1(ц).get("Т6") or {})
    if оцінка:
        о.claims.append({"legacy_code": "Т6",
                         "cause_id": оцінка.get("cause_id"),
                         "effect_claim_id": оцінка.get("effect_claim_id"),
                         "state_assessment": оцінка.get("state_assessment"),
                         "effect_state": оцінка.get("effect_state")})

    о.state = ОЦІНЕНО if пестициди else ОЦІНЕНО_ЧАСТКОВО

    # ПРИСУД ПОЛЯ ЗА ВСІ РОКИ НЕ Є ПРИСУДОМ ЦЬОГО СЕЗОНУ.
    #
    # `resistance_field.json` дивиться на поле через усі записані роки — у
    # тому числі ПІЗНІШІ за цей сезон. Поставити його присуд сезону 2022
    # означало б судити 2022-й даними 2025-го. Тому присуд поля живе як
    # ПЕРСПЕКТИВА УПРАВЛІННЯ зі своїм часовим масштабом, а сезонна оцінка
    # стоїть рівно на тому, що записано ЦЬОГО сезону.
    перспектива = ("CRITICAL" if критичні else "SIGNAL" if сигнали else
                   "WITHIN_NORM" if у_нормі else "NOT_ESTABLISHED")
    роки_вироку = sorted({int(р["рік"]) for р in moa_рядки if р.get("рік")})
    if резист:
        о.neutral.append({
            "what": "field-wide resistance outlook across the recorded years",
            "outlook": перспектива,
            "modes_of_action": [str(р.get("moa_group") or р.get("moa_code"))
                                for р in (критичні or сигнали or у_нормі)],
            "detail": [{к: р.get(к) for к in
                        ("moa_code", "moa_group", "років_поспіль",
                         "частка_років", "ризик_резистентності", "стан")}
                       for р in (критичні or сигнали or у_нормі)],
            "time_scope": "FIELD_ACROSS_ALL_RECORDED_YEARS",
            "established_for_this_season": False,
            "may_use_later_years_than_this_season": True,
            "is_an_established_yield_loss": False,
            "caveat": "this is a RULE verdict on the field's application "
                      "pattern over years, not a finding independently "
                      "established for this season"})
    # Сезонне: скільки обробок кожним MoA саме цього року. Поріг тут не
    # вигадується — число показується як є.
    повтори = [р for р in moa_рядки
               if (р.get("кількість_обробок_цим_moa_за_рік") or 0) >= 2]
    if moa_рядки:
        о.observations.append({
            "what": "modes of action applied in THIS season",
            "moa_rows_this_season": len(moa_рядки),
            "modes_with_two_or_more_applications_this_season": [
                str(р.get("moa_group") or р.get("moa_code")) for р in повтори],
            "threshold_applied": None,
            "why_no_threshold": "no sourced per-season application limit for "
                                "these modes of action on these crops",
            "time_scope": "THIS_FIELD_SEASON",
            "origin_type": E.OriginType.OBSERVED_RECORD})
    if пестициди:
        о.direction = НЕЙТРАЛЬНО
        о.neutral.append({
            "what": "a protection programme is documented for this season",
            "pesticide_applications": len(пестициди),
            "classes": sorted(за_класом),
            "established_season_specific_effect": False,
            "why": "the programme is recorded, but with no scouting record "
                   "and no efficacy function nothing about its effect on THIS "
                   "season is established"})
    else:
        о.direction = НЕВІДОМО
        о.unknown.append({
            "what": "protection of this season",
            "why": "no pesticide application recorded for this field-season"})

    # Якість записаного · норми переважно з каталогу, не з ваги в полі.
    якість = {"event_confidence": dict(sorted(впевненість.items())),
              "event_flags": dict(sorted(прапорці.items()))}
    о.observations.append(dict(якість, what="quality of the protection record"))
    if прапорці:
        о.missing_reasons.append({
            "reason": НОРМА_РЕКОНСТРУЙОВАНА,
            "what_is_missing": "the applied rate of most events is taken from "
                               "a product catalogue, sometimes for a "
                               "neighbouring crop, not weighed in the field",
            "flags": dict(sorted(прапорці.items())),
            "consequence": "active ingredient load is a reconstruction: it "
                           "supports rotation and resistance reading, not a "
                           "dose-response claim"})
    о.missing_inputs.append("scouting_observations")
    о.missing_inputs.append("per_application_target_and_outcome")
    о.missing_reasons.append({
        "reason": БЕЗ_МОДЕЛІ,
        "what_is_missing": "no scouting record of actual disease, weed or "
                           "pest pressure and no published efficacy function "
                           "for these products on these crops",
        "consequence": "the programme is described and its resistance "
                       "pattern judged; no efficacy percentage and no yield "
                       "effect is produced"})
    о.unknown.append({
        "what": "how much yield the protection programme saved or lost",
        "why": "no scouting record and no efficacy model",
        "explicit_warning": "recorded applications are NOT evidence that "
                            "pressure was controlled, and their absence is "
                            "NOT evidence that pressure was absent"})

    о.actions.append(_дія("action.rotate_moa", "CANDIDATE",
                          "mode-of-action rotation is the standard "
                          "anti-resistance instrument and the recorded "
                          "pattern is what it acts on"))
    о.actions.append(_дія("action.scout_crop", "OBSERVE",
                          "scouting is what would turn the programme into a "
                          "response to measured pressure"))
    о.actions.append(_дія("action.evaluate_protection_efficacy", "OBSERVE",
                          "efficacy cannot be judged without observations of "
                          "the pressure itself"))
    о.components = {
        "recorded_applications": len(події),
        "pesticide_applications": len(пестициди),
        "assessment_direction_describes": "THIS_FIELD_SEASON",
        "assessment_direction_describes_this_season": True,
        "season_specific_programme": ("DOCUMENTED" if пестициди
                                      else "NOT_RECORDED"),
        "season_specific_protection_effect": "NOT_ESTABLISHED",
        "field_management_outlook": перспектива,
        "field_management_outlook_scope": "FIELD_ACROSS_ALL_RECORDED_YEARS",
        "field_outlook_established_for_this_season": False,
        "outlook_years_in_the_record": роки_вироку,
        "applied_rate_is_measured": False,
        "protection_efficacy": "NOT_ESTABLISHED",
        "pressure_actually_observed": "NOT_RECORDED",
        "why_efficacy_not_established": "no scouting record and no efficacy "
                                        "function for these products",
    }
    о.response = ВІДПОВІДЬ_КАНДИДАТ
    о.applicability = ("the programme and the rotation of modes of action are "
                       "fully controllable next season; the size of any yield "
                       "response is not established")
    о.risk = ("narrowing the rotation raises selection pressure; widening it "
              "may cost more per hectare")
    о.origin = E.OriginType.OBSERVED_RECORD
    о.strength = (E.EvidenceStrength.LOW if резист
                  else E.EvidenceStrength.UNASSESSED)
    о.temporal = E.TemporalState.CURRENT_BY_RULE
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
    о.quantities = КВ.обробіток_кількісно(
        дані.історія_обробітку(ц["field"], ц["season"]), ц["season"])
    о.quantities["measured_compaction"] = КВ.заблоковано(
        "g/cm3", КВ.НЕМА_ВИМІРУ,
        "no bulk density or penetrometer measurement for this field: a "
        "practice record is not a measured structural state")
    о.quantities["tillage_response_delta_y"] = КВ.заблоковано(
        "t/ha", КВ.НЕМА_ВІДГУКУ_ДІЇ,
        "no sourced response function tying a tillage change to a yield "
        "fraction on this soil and climate", рівень=КВ.РІВЕНЬ_ДІАГНОЗ)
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
    # Зерно — ПОЛЕ: реакція ґрунту виміряна на полі, не на сезоні.
    о = Оцінка(НАПРЯМ_ВАПНУВАННЯ, ц["field"], ц["crop"], ц["season"],
               scope=ЗЕРНО_ПОЛЯ)
    о.method_version = "liming-view/2.0.0 · reuses app/core/liming.py"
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

    часовий = ґрунтовий_час(оцінка, ц["season"],
                            "cause.soil_acidity_constraint",
                            ознаки.get("state_measured_at"))
    о.observations.append({
        "what": "temporal validity of this soil protocol for this season",
        "soil_evidence_temporal": часовий,
        "field_level_observation_repeated_across_seasons": True,
        "independent_per_season_evidence": False,
        "origin_type": E.OriginType.DIRECT_MEASUREMENT})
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

    # Застосовність самої моделі вапнування — ПИТАЄМО ЧИННУ МОДЕЛЬ.
    #
    # Наявність ємності вбирання не є застосовністю: чинна модель має власні
    # умови й повертає «тримати», коли назвати норму нема від чого. Тут
    # віддається ЇЇ статус, а не наш здогад про нього.
    застосовність = дані.застосовність_вапнування(ц["field"], ц["crop"])
    о.observations.append(dict(застосовність,
                               what="applicability of the existing liming "
                                    "model to this field"))
    о.state = (ОЦІНЕНО if оцінка.get("state_assessment") in
               ("STATE_PRESENT", "STATE_ABSENT") else ОЦІНЕНО_ЧАСТКОВО)
    клас_часу = (часовий or {}).get("soil_evidence_temporal_class")
    сезонно_чинний = клас_часу == "SEASON_VALID_HISTORICAL_EVIDENCE"
    виміряний_стан = (ОБМЕЖУЄ if о.negative else
                      СПРИЯТЛИВО if о.positive else НЕВІДОМО)
    о.direction = виміряний_стан
    if not сезонно_чинний and виміряний_стан != НЕВІДОМО:
        о.unknown.append({
            "what": "whether soil reaction limited or helped THIS season",
            "why": "the only protocol is not dated before this season",
            "soil_evidence_temporal_class": клас_часу,
            "current_measured_field_state": виміряний_стан,
            "explicit_warning": "the measured reaction describes the field as "
                                "sampled; it does NOT establish a proven "
                                "influence on this season"})
    о.components = {
        "current_measured_field_state": виміряний_стан,
        "historical_season_effect_assessment": (
            виміряний_стан if сезонно_чинний else "NOT_ESTABLISHED"),
        "measured_soil_reaction_state": виміряний_стан,
        "assessment_direction_describes": "THE_MEASURED_FIELD_STATE",
        "assessment_direction_describes_this_season": False,
        "soil_evidence_temporal_class": клас_часу,
        "establishes_a_historical_state_of_this_season": сезонно_чинний,
        "retrospective_hypothesis": (None if сезонно_чинний else {
            "hypothesis": виміряний_стан,
            "protocol_date": ознаки.get("state_measured_at"),
            "target_season": ц["season"],
            "requires_assuming": "the measured reaction did not change "
                                 "between the season and the sampling date",
            "uncertainty": "unquantified"}),
        "existing_liming_model_status": застосовність.get(
            "liming_model_status"),
        "existing_liming_model_decides": застосовність.get(
            "liming_model_applicable"),
        "existing_liming_model_requires_liming": застосовність.get(
            "liming_is_required"),
        "quantified_historical_effect": "NOT_ESTABLISHED",
    }
    # КАНДИДАТ ВАПНУВАННЯ ІДЕ ВІД СТАТУСУ МОДЕЛІ, А НЕ ВІД ТОГО, ЩО МОДЕЛЬ
    # ВІДПОВІЛА. «Без вапнування» — це теж чинна відповідь, і вона означає
    # РІВНО «вапнувати нічого», навіть якщо P1 підняв сигнал кислотності.
    статус = застосовність.get("liming_model_status")
    потрібно = статус == застосовність.get("liming_model_required_status")
    на_межі = статус == застосовність.get("liming_model_boundary_status")
    if о.negative and (потрібно or на_межі):
        о.actions.append(_дія("action.liming",
                              "CORRECT" if потрібно else "CANDIDATE",
                              "measured acidity is outside the working band "
                              "and the existing liming model concludes %r"
                              % статус,
                              "rate and product come from the liming screen, "
                              "not from here"))
        о.response = ВІДПОВІДЬ_КАНДИДАТ
    elif о.negative:
        # Сигнал кислотності є, а модель каже не вапнувати або не може
        # назвати норму. Кандидата немає, і причина названа.
        о.response = ВІДПОВІДЬ_НЕМАЄ
        о.notes.append("P1 raised an acidity signal, but the existing liming "
                       "model concludes %r: no liming candidate is offered "
                       "and none is invented" % статус)
        о.missing_reasons.append({
            "reason": БЕЗ_МОДЕЛІ,
            "what_is_missing": "agreement between the acidity signal and the "
                               "existing liming model",
            "liming_model_status": статус,
            "liming_model_basis": застосовність.get("liming_model_basis"),
            "consequence": "the acidity state stays visible; no liming action "
                           "is proposed against the existing model"})
    elif о.direction == СПРИЯТЛИВО:
        о.response = ВІДПОВІДЬ_ЗБЕРЕГТИ
        о.notes.append("no liming candidate: reaction is already inside the "
                       "working band")
    else:
        о.response = ВІДПОВІДЬ_НЕМАЄ
    # Числа вапнування — з ЧИННОЇ моделі плюс кислотна крива авторитету.
    кислотність = КВ.живлення_кількісно(
        ознаки, додаткові, ц["crop"],
        None if (дані.еталон(ц) or {}).get("actual_t_ha") is None
        else float((дані.еталон(ц))["actual_t_ha"]) * 10.0,
        елементи=("pH",), сезон=ц["season"])
    рядок_pH = (кислотність.get("indicators") or [None])[0]
    урожай_вапна = (дані.еталон(ц) or {}).get("actual_t_ha")
    урожай_вапна = (None if урожай_вапна is None
                    else float(урожай_вапна) * 10.0)
    о.quantities = КВ.вапнування_кількісно(застосовність, рядок_pH, ц["crop"],
                                           урожай_вапна, ц["season"])
    о.quantities["acidity_response"] = рядок_pH
    сцен = о.quantities.get("scenario")
    if сцен:
        о.scenarios.append(сцен)
    if рядок_pH and рядок_pH.get("diagnostic_loss_c_ha"):
        о.effects.append({
            "cause_id": "cause.soil_acidity_constraint",
            "diagnostic_loss_t_ha": round(
                рядок_pH["diagnostic_loss_c_ha"] / 10.0, 4),
            "unit": "t/ha",
            "result_status": КВ.ЛИШЕ_ДІАГНОСТИКА,
            "evidence_level": КВ.РІВЕНЬ_ДІАГНОЗ,
            "authority": КВ.АВТОРИТЕТ_ҒРУНТУ,
            "authority_status": КВ.СТАТУС_АВТОРИТЕТУ,
            "is_strictly_attributed": False,
            "is_money_eligible": False,
            "sums_to_the_yield_gap": False,
        })
    о.actions.append(_дія("action.soil_sampling", "OBSERVE",
                          "exchangeable acidity with the sampling date is "
                          "what the authority actually calibrates on"))
    if о.negative and not застосовність.get("liming_model_applicable"):
        о.missing_reasons.append({
            "reason": БЕЗ_ВХОДУ,
            "what_is_missing": застосовність.get("note"),
            "liming_model_status": застосовність.get("liming_model_status"),
            "consequence": "acidity is visible as a state, but the existing "
                           "liming model declines to name a rate on this "
                           "field, so no liming candidate is offered"})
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
    # ІСТОРИЧНА ВТРАТА НЕ Є ПІДТВЕРДЖЕНОЮ МАЙБУТНЬОЮ ВІДПОВІДДЮ.
    #
    # Заброньовані 0,26 т/га водної втрати 2026 року кажуть, що тоді забрала
    # вода. Вони НЕ кажуть, що якась дія наступного року поверне ці 0,26:
    # для цього потрібні конкретна дія, базова лінія, альтернатива й
    # джерельна модель умовного відгуку. Ні того, ні іншого тут немає —
    # дефіцит у критичній фазі на дощовому полі взагалі не керований.
    # Тому відповідь лишається КАНДИДАТОМ, а число — історичним.
    о.response = (ВІДПОВІДЬ_КАНДИДАТ if (тиск or 0) > 0
                  else ВІДПОВІДЬ_ЗБЕРЕГТИ)
    о.quantities = {
        "raw_modelled_water_pressure": КВ.величина(
            тиск, "t/ha", рівень=КВ.РІВЕНЬ_ДІАГНОЗ,
            метод=о.method_version, джерело=о.source_version,
            статус=КВ.ЛИШЕ_ДІАГНОСТИКА if тиск else None,
            чому=None if тиск is not None else "no modelled pressure for "
                                              "this field-season"),
        "diagnostic_contribution_to_yield_gap": КВ.величина(
            внесок, "t/ha", рівень=КВ.РІВЕНЬ_ДІАГНОЗ,
            статус=КВ.ЛИШЕ_ДІАГНОСТИКА if внесок else None),
        "strict_attributed_loss": КВ.величина(
            бронь, "t/ha", рівень=КВ.РІВЕНЬ_СУВОРО,
            метод=(первинний.get("provenance") or {}).get("water_method_id"),
            статус=None if бронь else КВ.ЗАБЛОКОВАНО,
            перешкода=None if бронь else КВ.РИЗИК_ПОДВІЙНОГО,
            чому=None if бронь else (
                первинний.get("money_exclusion_reason")
                or первинний.get("attribution_reason"))),
        "critical_phase_eta_etc": КВ.величина(
            показники.get("indicator.crop_water_supply_ratio"), "ratio"),
        "whole_season_eta_etc": КВ.величина(
            показники.get("whole_season_eta_etc"), "ratio"),
        "critical_phase_days": КВ.величина(
            показники.get("critical_phase_days"), "days"),
        "irrigation_response_delta_y": КВ.заблоковано(
            "t/ha", КВ.НЕМА_ВІДГУКУ_ДІЇ,
            "this field is rainfed: the deficit itself is not a controllable "
            "action, and no sourced response function exists for moisture "
            "retention on this soil and climate", рівень=КВ.РІВЕНЬ_ДІАГНОЗ),
    }
    о.components = {
        "historical_water_loss_booked_t_ha": бронь,
        "historical_attribution_implies_a_future_gain": False,
        "future_conditional_response": "NOT_ESTABLISHED",
        "why_future_response_not_established":
            "no action, baseline, alternative and sourced conditional "
            "response model for rainfed critical-phase water deficit",
        "water_deficit_itself_is_controllable": False,
    }
    if (бронь or 0) > 0:
        о.missing_reasons.append({
            "reason": БЕЗ_МОДЕЛІ,
            "what_is_missing": "a specific action with a baseline, an "
                               "alternative and a sourced conditional "
                               "response function for water",
            "consequence": "the booked historical loss stays historical: it "
                           "does NOT become a supported future response and "
                           "no action is credited with recovering it"})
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
    # УНІКАЛЬНІ зони: дубль того самого `zone_id` не стає другою пробою й не
    # може зробити «оцінений» багатозональний присуд з одного відбору.
    зони = дані.унікальні_зони(ц["field"])
    прочитано = len(дані.зони(ц["field"]))
    конфлікти = дані.зональні_конфлікти(ц["field"])
    геометрія = дані.геометрія(ц["field"]) or {}
    о.mechanisms.append("state.within_field_soil_heterogeneity")
    # Тожсамість зон перевіряється, а не приймається на віру: два рядки з
    # тим самим `zone_id` — це одна зона, а не дві незалежні проби.
    ід_зон = [з.get("zone_id") for з in зони]
    унікальні = sorted({і for і in ід_зон if і})
    без_ід = sum(1 for і in ід_зон if not і)
    дублі = прочитано - len(зони)
    клас_підтримки = ("NO_SPATIAL_SUPPORT" if not зони else
                      "SINGLE_COMPOSITE_SAMPLE" if len(унікальні) + без_ід < 2
                      else "MEASURED_ZONAL_SAMPLING")
    о.observations.append({
        "what": "spatial support available for this field",
        "measured_soil_zones": len(зони),
        "zonal_rows_read": прочитано,
        "unique_zone_ids": len(унікальні),
        "zone_rows_without_an_id": без_ід,
        "duplicate_zone_id_rows": дублі,
        "duplicates_counted_as_independent_zones": False,
        "duplicate_value_conflicts": конфлікти,
        "spatial_support_class": клас_підтримки,
        "zones_declared_in_the_soil_summary": ознаки.get("soil_zones"),
        # Той самий нормалізатор «так/ні»: `bool("ні")` правдивий, і без
        # нього контур виглядав би знятим на кожному полі.
        "field_contour_available": НД_r_bool(геометрія.get("має_контур")),
        "field_area_ha": геометрія.get("площа_га"),
        "modelled_zones": None,
        "measured_zonal_yield": None,
        # Та сама польова проба повторюється в кожному сезоні поля: вона НЕ
        # є незалежним сезонним доказом, і напрям це оголошує сам.
        "field_level_observation_repeated_across_seasons": True,
        "independent_per_season_evidence": False,
        "origin_type": E.OriginType.DIRECT_MEASUREMENT})
    if дублі:
        о.notes.append("%d zonal rows share a zone id with another: they are "
                       "collapsed into one measured zone, not counted as "
                       "independent samples" % дублі)
    if конфлікти:
        о.unknown.append({
            "what": "duplicate zonal records disagree on a measured value",
            "conflicts": конфлікти,
            "resolution": "the indicator is set to unknown for that zone: no "
                          "row is silently preferred over the other"})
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
        о.components = {
            "measured_soil_heterogeneity": "NOT_OBSERVABLE",
            "spatial_support_class": клас_підтримки,
            "unique_zone_ids": len(унікальні),
            "yield_influence_of_uniform_management": "NOT_ESTABLISHED",
            "benefit_of_variable_rate_management": "NOT_ESTABLISHED",
            "why_not_established": "fewer than two measured soil zones"}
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

    # СПОСТЕРЕЖУВАНА НЕОДНОРІДНІСТЬ — НЕ ВТРАТА УРОЖАЮ.
    #
    # Різні числа між пробами доводять лише те, що ґрунт у полі різний. Ні
    # того, що однорідне управління щось забрало, ні того, що змінне
    # управління щось додасть, ці проби не доводять: для цього потрібен
    # ВИМІРЯНИЙ зональний відгук урожаю або керований контраст управління,
    # і ні того, ні того в знімку немає. Тому розкид лишається знахідкою,
    # яка вимагає рішення, а не встановленим негативним впливом.
    о.missing_inputs.append("zonal_management_contrast")
    о.missing_reasons.append({
        "reason": БЕЗ_ЗОНАЛЬНОГО_ВІДГУКУ,
        "what_is_missing": "no measured per-zone yield and no controlled "
                           "uniform-versus-variable management contrast on "
                           "this field",
        "consequence": "measured soil heterogeneity is reported as a finding "
                       "requiring decision assessment; it is NOT classified "
                       "as an established negative yield influence"})
    if суттєві:
        о.direction = НЕЙТРАЛЬНО
        о.neutral.append({
            "what": "material measured heterogeneity between soil zones",
            "indicators": суттєві,
            "detail": {імʼя: розкид[імʼя] for імʼя in суттєві},
            "requires_decision_assessment": True,
            "is_an_established_yield_loss": False,
            "caveat": "a uniform application over this spread treats unlike "
                      "zones alike, but neither the loss from doing so nor "
                      "the gain from differentiating it is established here"})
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
    о.components = {
        "assessment_direction_describes": "THE_MEASURED_FIELD_STATE",
        "assessment_direction_describes_this_season": False,
        "measured_soil_heterogeneity": ("MATERIAL" if суттєві else
                                        "WITHIN_SAMPLING_SPREAD"),
        "heterogeneous_indicators": суттєві,
        "spatial_support_class": клас_підтримки,
        "unique_zone_ids": len(унікальні),
        "yield_influence_of_uniform_management": "NOT_ESTABLISHED",
        "benefit_of_variable_rate_management": "NOT_ESTABLISHED",
        "why_not_established": "no measured zonal yield and no management "
                               "contrast on this field",
    }
    о.quantities = КВ.точність_кількісно(
        зони, конфлікти, геометрія.get("площа_га"), розкид)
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
# Які напрями беруть нормалізований знак урожаю входом. Поки такий лише
# один: D1 рахує історичний діагноз і прогнозний сценарій ВІД факту й від
# класу еталона, тому мусить стояти на тому самому знаку, що й екран.
ОЦІНЮВАЧІ_ЗІ_ЗНАКОМ = frozenset({НАПРЯМ_ГІБРИД})


def оцінити_ціль(ціль, дані, знак=None):
    """Усі девʼять напрямів на одній цілі. Жоден не пропускається мовчки.

    `знак` — уже порахований нормалізований знак урожаю цієї цілі. Він
    приходить входом, щоб напрям і екран стояли на ОДНОМУ числі та одному
    класі еталона. Напрям, якому знак не потрібен, його просто не бере.
    """
    from app.core.напрями import КЛЮЧІ
    вихід = []
    for ключ in КЛЮЧІ:
        оцінювач = ОЦІНЮВАЧІ.get(ключ)
        if оцінювач is None:
            raise KeyError("напрям без оцінювача: %s" % ключ)
        вихід.append(оцінювач(ціль, дані, знак=знак)
                     if ключ in ОЦІНЮВАЧІ_ЗІ_ЗНАКОМ else оцінювач(ціль, дані))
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
            НАПРЯМ_ЗАХИСТ: ["recorded protection events with product, "
                            "class and mode of action",
                            "active ingredient load (reconstructed rates)",
                            "modes of action applied per year",
                            "existing pipeline resistance verdict per field",
                            "P1 Т6"],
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
        "assessment_grain_by_direction": {
            НАПРЯМ_ГІБРИД: ЗЕРНО_СЕЗОНУ,
            НАПРЯМ_СІВБА: ЗЕРНО_СЕЗОНУ,
            НАПРЯМ_ЖИВЛЕННЯ: ЗЕРНО_ПОЛЯ,
            НАПРЯМ_РОТАЦІЯ: ЗЕРНО_СЕЗОНУ,
            НАПРЯМ_ЗАХИСТ: ЗЕРНО_СЕЗОНУ,
            НАПРЯМ_ОБРОБІТОК: ЗЕРНО_СЕЗОНУ,
            НАПРЯМ_ВАПНУВАННЯ: ЗЕРНО_ПОЛЯ,
            НАПРЯМ_ВОДА: ЗЕРНО_СЕЗОНУ,
            НАПРЯМ_ТОЧНІСТЬ: ЗЕРНО_ПОЛЯ,
        },
        "field_grain_direction_does_not_claim_a_season_effect": True,
        "historical_season_effect_needs_evidence_dated_before_the_season": True,
        "field_wide_verdict_cannot_become_a_season_finding": True,
        "historical_attribution_implies_a_future_gain": False,
        "water_effect_single_owner": НАПРЯМ_ВОДА,
        "no_direction_invents_a_numeric_effect": True,
        "soil_response_authority_reused": True,
        "liming_model_reused": "app/core/liming.py",
    }
