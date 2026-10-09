# -*- coding: utf-8 -*-
"""Девʼять напрямів управління · НАВІГАЦІЯ по канонічних фактах, не нові причини.

ЩО ЦЕ ТАКЕ. Екран 03 ставить полю одне питання: «чому поле дало такий
результат і в якому напрямі управління його можна втримати, поліпшити або
адаптувати». Девʼять напрямів — це девʼять ПРОДУКТОВИХ СПОСОБІВ дивитись на
ті самі канонічні факти, механізми й дії. Це НЕ девʼять окремих причинних
рушіїв і НЕ девʼять власників тих самих грошей.

    КАНОНІЧНИЙ ДОКАЗ
          ↓
    МЕХАНІЗМ / CLAIM, що вже існує
          ↓
    ПОГЛЯД НАПРЯМУ
          ↓
    КАНОНІЧНІ КАНДИДАТИ ДІЙ
          ↓
    ПІДТРИМАНА ВІДПОВІДЬ АБО НАЗВАНЕ НЕВІДОМЕ

Один механізм може стосуватись кількох напрямів; ефект при цьому НЕ
дублюється. Сувора історична атрибуція має рівно одного власника, і він
лишається там, де був — у P2.

КЛЮЧІ НАПРЯМІВ ЗАДАНІ ФРОНТЕНДОМ. Вони зафіксовані в `app/web/звіт-03.js`
(`НАПРЯМИ`), і цей модуль їх ПОВТОРЮЄ, а не вигадує: інакше бекенд і екран
розійшлися б іменами. Жоден із цих ключів не є канонічною причиною — для
причин є `canonical_registry`.

ЩО ТУТ НЕ З'ЯВЛЯЄТЬСЯ. Нова онтологія причин. Друга формула еталона. Другий
водний рушій. Гроші. Рейтингові бали. Девʼять ефектів, які штучно сумуються
до фізичного недобору.

ЗНАК ВІДХИЛЕННЯ ЗБЕРІГАЄТЬСЯ. Плюс — це факт, а не «негативна втрата»;
мінус — сигнал до дослідження, а не доказ помилки агронома. Нуль — питання
«що саме втримало результат».
"""

ВЕРСІЯ = "screen03-nine-directions/1.1.0"
СХЕМА = "fieldfactor.screen03-field/v1.0"

# ── ДЕВʼЯТЬ КЛЮЧІВ · ДОСЛІВНО З ФРОНТЕНДУ ─────────────────────────────────
# Порядок той самий, що в `app/web/звіт-03.js`: екран малює коло в цьому
# порядку, і бекенд не має права його переставляти.
НАПРЯМ_ГІБРИД = "hybrid"
НАПРЯМ_СІВБА = "sowing"
НАПРЯМ_ЖИВЛЕННЯ = "nutrition"
НАПРЯМ_РОТАЦІЯ = "rotation"
НАПРЯМ_ЗАХИСТ = "protection"
НАПРЯМ_ОБРОБІТОК = "tillage"
НАПРЯМ_ВАПНУВАННЯ = "liming"
НАПРЯМ_ВОДА = "water"
НАПРЯМ_ТОЧНІСТЬ = "precision"

НАПРЯМИ = (
    (НАПРЯМ_ГІБРИД, "Культура і гібрид"),
    (НАПРЯМ_СІВБА, "Сівба"),
    (НАПРЯМ_ЖИВЛЕННЯ, "Система живлення"),
    (НАПРЯМ_РОТАЦІЯ, "Ротація"),
    (НАПРЯМ_ЗАХИСТ, "Система захисту"),
    (НАПРЯМ_ОБРОБІТОК, "Обробіток і трафік"),
    (НАПРЯМ_ВАПНУВАННЯ, "Вапнування"),
    (НАПРЯМ_ВОДА, "Водний режим"),
    (НАПРЯМ_ТОЧНІСТЬ, "Точне управління"),
)
КЛЮЧІ = tuple(к for к, _ in НАПРЯМИ)
НАЗВИ = dict(НАПРЯМИ)

# ── СТАН ОЦІНЮВАННЯ · чи напрям узагалі вдалося оцінити ───────────────────
ОЦІНЕНО = "EVALUATED"
ОЦІНЕНО_ЧАСТКОВО = "EVALUATED_WITH_PARTIAL_INPUTS"
НЕ_ОЦІНЕНО = "NOT_EVALUATED_REQUIRED_INPUT_MISSING"
НЕ_ЗАСТОСОВНО = "NOT_APPLICABLE"
СТАНИ_ОЦІНЮВАННЯ = (ОЦІНЕНО, ОЦІНЕНО_ЧАСТКОВО, НЕ_ОЦІНЕНО, НЕ_ЗАСТОСОВНО)

# ── НАПРЯМ ОЦІНКИ · що саме цей напрям каже про поле ──────────────────────
# Це ПРЕЗЕНТАЦІЙНА класифікація, а не самостійна причинна претензія.
СПРИЯТЛИВО = "FAVORABLE"
ОБМЕЖУЄ = "LIMITING"
НЕЙТРАЛЬНО = "NEUTRAL_OR_NO_MATERIAL_EFFECT_ESTABLISHED"
НЕВІДОМО = "UNKNOWN"
НЕ_ЗАСТОСОВНО_НАПРЯМ = "NOT_APPLICABLE"
НАПРЯМИ_ОЦІНКИ = (СПРИЯТЛИВО, ОБМЕЖУЄ, НЕЙТРАЛЬНО, НЕВІДОМО,
                  НЕ_ЗАСТОСОВНО_НАПРЯМ)

# ── ЗЕРНО ОЦІНКИ ──────────────────────────────────────────────────────────
ЗЕРНО_СЕЗОНУ = "FIELD_CROP_SEASON"
ЗЕРНО_ПОЛЯ = "FIELD"

# ── ПРИЧИНИ, ЧОМУ ЧИСЛА НЕМАЄ · кожна названа, жодного тихого нуля ───────
БЕЗ_МОДЕЛІ = "NO_SOURCE_BACKED_RESPONSE_MODEL"
БЕЗ_ВХОДУ = "REQUIRED_INPUT_NOT_RECORDED"
БЕЗ_ЖУРНАЛУ = "OPERATION_JOURNAL_LAYER_ABSENT_IN_SNAPSHOT"
ЧАС_НЕ_ЗБІГАЄТЬСЯ = "MEASUREMENT_LATER_THAN_THE_TARGET_SEASON"
АВТОРИТЕТ_ПОПЕРЕДНІЙ = "AUTHORITY_PROVISIONAL_EFFECT_SIZE_NOT_PERMITTED"
ПЕРЕТИН_НЕ_РОЗВЕДЕНИЙ = "UNRESOLVED_OVERLAP_WITH_ANOTHER_DIRECTION"
НЕМАЄ_ЕТАЛОНА = "NO_VALID_ATTAINABLE_REFERENCE"
ВЛАСНИК_ЧИСЛА_ІНШИЙ = "NUMERIC_EFFECT_OWNED_BY_ANOTHER_DIRECTION"
БЕЗ_АГРОВІКНА = "NO_ESTABLISHED_AGRONOMIC_WINDOW_FOR_THIS_CROP"
КОНТРАСТ_НЕ_ПРИЧИННИЙ = "OBSERVED_CONTRAST_IS_NOT_A_CAUSAL_IDENTIFICATION"
БЕЗ_ЗОНАЛЬНОГО_ВІДГУКУ = "NO_MEASURED_ZONAL_YIELD_RESPONSE"
НОРМА_РЕКОНСТРУЙОВАНА = "APPLICATION_RATE_RECONSTRUCTED_FROM_A_CATALOGUE"

# ── СТАН ЧИСЛА · `null` НІКОЛИ не рахується за пораховане ─────────────────
# Порожній список ефектів і список з ефектом без числа — це РІЗНІ речі, а
# «пораховано нуль» і «не пораховано» — тим більше. Лічильник покриття
# рахує лише ЧИСЛА, і нуль не підмінює невідомого.
ЧИСЛО_ПОРАХОВАНЕ = "COMPUTED_NONZERO"
ЧИСЛО_НУЛЬ = "COMPUTED_LEGITIMATE_ZERO"
ЧИСЛО_НЕ_ПОРАХОВАНЕ = "NOT_COMPUTED_VALUE_ABSENT"
СТАНИ_ЧИСЛА = (ЧИСЛО_ПОРАХОВАНЕ, ЧИСЛО_НУЛЬ, ЧИСЛО_НЕ_ПОРАХОВАНЕ)

# ── ЧАСОВА ЧИННІСТЬ ҒРУНТОВОГО ДОКАЗУ ────────────────────────────────────
# Імена НЕ вигадуються тут: їх уже оголосила атрибуція P2, і цей модуль
# бере класифікатор звідти, щоб двох визначень одного й того самого не було.
ҒРУНТ_КВАНТИФІКОВАНИЙ = "QUANTIFIED_HISTORICAL_EFFECT"

# ── ЖИТТЄВИЙ ЦИКЛ КАНОНІЧНОЇ ДІЇ ─────────────────────────────────────────
# REGISTER_ONLY означає «тожсамість залочена, до рантайму не підключена».
# Така дія НЕ є чинною виконуваною рекомендацією, і фронтенд мусить це
# бачити з payload, а не домислювати.
ДІЯ_ЧИННА = "ACTIVE"
ДІЯ_ЛИШЕ_РЕЄСТР = "REGISTER_ONLY"

# ── УМОВНА ВІДПОВІДЬ НА ДІЮ · окремо від історичного відхилення ──────────
ВІДПОВІДЬ_ПІДТРИМАНА = "CONDITIONAL_RESPONSE_SUPPORTED"
ВІДПОВІДЬ_КАНДИДАТ = "CANDIDATE_ACTION_WITHOUT_QUANTIFIED_RESPONSE"
ВІДПОВІДЬ_ЗБЕРЕГТИ = "MAINTAIN_CURRENT_PRACTICE"
ВІДПОВІДЬ_НЕМАЄ = "NO_SUPPORTED_ACTION_IDENTIFIED"
ВІДПОВІДІ = (ВІДПОВІДЬ_ПІДТРИМАНА, ВІДПОВІДЬ_КАНДИДАТ, ВІДПОВІДЬ_ЗБЕРЕГТИ,
             ВІДПОВІДЬ_НЕМАЄ)


def специфікація():
    """Машиночитний контракт напрямів — для звіту, сторожі й фронтенду."""
    return {
        "schema": СХЕМА,
        "version": ВЕРСІЯ,
        "direction_keys": list(КЛЮЧІ),
        "direction_labels": dict(НАПРЯМИ),
        "direction_keys_source": "app/web/звіт-03.js · НАПРЯМИ (frontend "
                                 "contract, mirrored here, not invented)",
        "evaluation_states": list(СТАНИ_ОЦІНЮВАННЯ),
        "assessment_directions": list(НАПРЯМИ_ОЦІНКИ),
        "assessment_directions_are_causal_claims": False,
        "conditional_response_states": list(ВІДПОВІДІ),
        "missing_number_reasons": sorted({
            БЕЗ_МОДЕЛІ, БЕЗ_ВХОДУ, БЕЗ_ЖУРНАЛУ, ЧАС_НЕ_ЗБІГАЄТЬСЯ,
            АВТОРИТЕТ_ПОПЕРЕДНІЙ, ПЕРЕТИН_НЕ_РОЗВЕДЕНИЙ, НЕМАЄ_ЕТАЛОНА,
            ВЛАСНИК_ЧИСЛА_ІНШИЙ, БЕЗ_АГРОВІКНА, КОНТРАСТ_НЕ_ПРИЧИННИЙ,
            БЕЗ_ЗОНАЛЬНОГО_ВІДГУКУ, НОРМА_РЕКОНСТРУЙОВАНА}),
        "numeric_states": list(СТАНИ_ЧИСЛА),
        "null_counts_as_a_computed_number": False,
        "null_is_never_converted_to_zero": True,
        "action_lifecycle_states": [ДІЯ_ЧИННА, ДІЯ_ЛИШЕ_РЕЄСТР],
        # FF-A · прив'язка інструментів живе в одному модулі; тут лише
        # сказано, що вона існує і де її читати. Імпортувати її сюда
        # нельзя: `інструменти` сам читає `КЛЮЧІ` з цього пакета.
        "action_direction_solver_matrix": ("app/core/напрями/інструменти.py · "
                                           "contract.instrument_matrix in the "
                                           "field payload"),
        "an_action_may_be_visible_in_several_directions": True,
        "repeated_visibility_creates_a_second_action": False,
        "register_only_action_is_an_executable_recommendation": False,
        "component_assessments_separate_evidence_from_optimality": True,
        "observed_contrast_is_a_causal_claim": False,
        "measured_heterogeneity_is_a_yield_effect": False,
        "second_cause_ontology_created": False,
        "second_reference_formula_created": False,
        "second_water_engine_created": False,
        "nine_effects_sum_to_the_physical_shortfall": False,
        "one_mechanism_may_inform_several_directions": True,
        "one_historical_loss_has_one_money_owner": True,
        "signed_deviation_preserved": True,
        "positive_deviation_is_a_fact_not_a_negative_loss": True,
        "money_present": False,
    }
