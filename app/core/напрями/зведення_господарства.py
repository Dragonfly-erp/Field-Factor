# -*- coding: utf-8 -*-
"""Одна грошова істина господарства · агрегація Y4/P2 і READ-ONLY comparator.

ЩО ЦЕ ТАКЕ. Екран 00 (резюме власника) і детальний FieldFactor НЕ мають
права незалежно рахувати ту саму історичну величину (DEC-034). Тут живе
ОДНЕ правило, як із канонічних `поле × культура × завершений сезон`
скласти число господарства — і один READ-ONLY comparator, який ставить
поруч стару широку модельну оцінку й нову канонічну, не підганяючи їх
одна до одної.

ЧОГО ТУТ НЕ З'ЯВЛЯЄТЬСЯ. Другого калькулятора грошей. Нової формули
еталона. Нового цінового авторитету. Нових канонічних сутностей — класи
нижче є ПРЕЗЕНТАЦІЙНИМИ мітками, а не семантичними типами. Жодне число
тут не народжується: модуль лише складає вже пораховане й називає, що
саме склав.

── ЧОТИРИ ЗАБОРОНЕНІ ДІЇ ───────────────────────────────────────────────

1. СУМА ГРН/ГА ЗА КІЛЬКА РОКІВ — НЕ «РІЧНІ ГРН/ГА». Це різні величини, і
   підписати першу другою означає збільшити число в стільки разів,
   скільки років у вибірці. Річне представлення зʼявляється ЛИШЕ з
   оголошеним періодом і правилом приведення.

2. ДЕВʼЯТЬ ПЕЛЮСТОК НЕ СКЛАДАЮТЬСЯ. Напрями — це погляди на ту саму
   величину, а не дев'ять доданків. Запис із `direction_key` сюда не
   приймається взагалі.

3. ПЕРЕКРИТІ ПРОСПЕКТИВНІ ДІЇ НЕ СКЛАДАЮТЬСЯ. Вапнування міняє
   доступність фосфору, тому їхні умовні прирости перетинаються, а
   поділу перетину не існує.

4. ВУЗЬКА ВИБІРКА НЕ ПІДМІНЯЄ ШИРОКОЇ ПОПУЛЯЦІЇ. Старе число екрана 00
   описує приблизно всі поля господарства; канонічна грошова придатність
   є лише у вужчої підмножини. Замінити перше другим означало б
   оголосити, що решта полів коштує нуль. `MISSING ≠ ZERO`.

── ЩО РОБИТЬ COMPARATOR ────────────────────────────────────────────────

Він НЕ зводить числа докупи. Він ставить їх поруч і називає, ЧИМ вони
відрізняються: популяцією, часом, еталоном, ціною, типом величини й
рівнем доказу. Розбіжність — це інформація, а не помилка, яку треба
усунути округленням.
"""

import decimal

ВЕРСІЯ = "farm-money-aggregation/1.0.0"
СХЕМА = "fieldfactor.farm-money-aggregation/v1.0"
ВАЛЮТА = "UAH"

# ── ПРЕЗЕНТАЦІЙНІ КЛАСИ · мітки показу, НЕ канонічні семантичні типи ────
КАНОНІЧНЕ = "CANONICAL_HISTORICAL"
СУВОРА_ПРИЧИНА = "STRICT_CAUSE"
НЕПРИПИСАНЕ = "UNATTRIBUTED"
LEGACY = "LEGACY_COMPARATOR"
МОДЕЛЬНЕ = "MODELLED_DIAGNOSTIC"
МАЙБУТНЄ = "CONDITIONAL_FUTURE_GROSS"
ПРОСТОРОВЕ = "SPATIAL_COST_AVOIDANCE"
КЛАСИ = (КАНОНІЧНЕ, СУВОРА_ПРИЧИНА, НЕПРИПИСАНЕ, LEGACY, МОДЕЛЬНЕ,
         МАЙБУТНЄ, ПРОСТОРОВЕ)
КЛАС_НАЗВА = {
    КАНОНІЧНЕ: "Канонічний історичний недобір",
    СУВОРА_ПРИЧИНА: "Строго приписана причина",
    НЕПРИПИСАНЕ: "Неприписаний залишок",
    LEGACY: "Стара модельна оцінка · інша методика",
    МОДЕЛЬНЕ: "Модельна діагностика",
    МАЙБУТНЄ: "Умовна можливість майбутньої дії",
    ПРОСТОРОВЕ: "Зекономлений ресурс",
}
# Класи, які можна складати між собою на рівні господарства.
СУМОВНІ = (КАНОНІЧНЕ,)

# ── ПРИЧИНИ ВІДМОВИ · кожна названа, жодного тихого пропуску ───────────
ДУБЛЬ = "DUPLICATE_FIELD_CROP_SEASON"
ПЕЛЮСТКА = "PER_DIRECTION_RECORD_IS_NOT_A_FARM_ADDEND"
НЕ_ІСТОРИЧНЕ = "NOT_A_HISTORICAL_AMOUNT"
НЕМА_СУМИ = "NO_ELIGIBLE_AMOUNT"
НЕМА_ЗЕРНА = "INCOMPLETE_FIELD_CROP_SEASON_KEY"
ЧУЖИЙ_ЗНІМОК = "DIFFERENT_DATA_SNAPSHOT"
ЧУЖА_ЦІНА = "DIFFERENT_PRICE_BASIS"

_ЦЕНТ = decimal.Decimal("0.01")


def _гроші(x):
    if x is None:
        return None
    try:
        return decimal.Decimal(str(x))
    except (decimal.InvalidOperation, TypeError, ValueError):
        return None


def _площа(x):
    if x is None:
        return None
    try:
        значення = decimal.Decimal(str(x))
    except (decimal.InvalidOperation, TypeError, ValueError):
        return None
    return значення if значення > 0 else None


def _квант(значення):
    return значення.quantize(_ЦЕНТ, rounding=decimal.ROUND_HALF_UP)


def агрегувати(записи, *, period=None, annualization_rule=None,
               population_total_fields=None, population_total_area_ha=None):
    """Канонічне зведення господарства з `поле × культура × сезон`.

    `записи` — уже ПОРАХОВАНІ канонічні історичні суми, по одній на
    унікальне зерно. Нічого не перераховується: модуль складає й називає.

    Кожен запис: `canonical_field_id`, `crop`, `season`, `uah_per_ha`
    (історична валова оцінка недобору), необовʼязково `eligible_area_ha`,
    `data_snapshot`, `price_basis`.

    ЩО ПОВЕРТАЄТЬСЯ. Сума `грн/га × придатна площа` по УНІКАЛЬНИХ зернах,
    оголошене покриття `n/N`, площа, роки, ціна й знімок — і окремо
    перелік відмов із причиною кожної. Поле без площі не стає нулем: його
    грн/га лишається чинним, а загальна сума по господарству чесно каже,
    що площу знає не для всіх.
    """
    прийняті, відмови, бачені = [], [], set()
    знімки, ціни, роки = set(), set(), set()
    for сирий in записи or ():
        з = dict(сирий or {})
        if з.get("direction_key"):
            відмови.append(_відмова(з, ПЕЛЮСТКА,
                                    "напрям — це погляд на ту саму величину, "
                                    "а не доданок господарства"))
            continue
        ключ = (з.get("canonical_field_id"), з.get("crop"), з.get("season"))
        if not all(к is not None and к != "" for к in ключ):
            відмови.append(_відмова(з, НЕМА_ЗЕРНА,
                                    "без поля, культури й завершеного сезону "
                                    "запис не можна ні звірити, ні скласти"))
            continue
        if ключ in бачені:
            відмови.append(_відмова(з, ДУБЛЬ,
                                    "це зерно вже враховано: повторне "
                                    "додавання було б подвійним обліком"))
            continue
        клас = з.get("presentation_class", КАНОНІЧНЕ)
        if клас not in СУМОВНІ:
            відмови.append(_відмова(
                з, НЕ_ІСТОРИЧНЕ,
                "лише канонічна історична величина складається на "
                "господарство; %s має інший зміст"
                % КЛАС_НАЗВА.get(клас, клас)))
            continue
        сума = _гроші(з.get("uah_per_ha"))
        if сума is None:
            відмови.append(_відмова(з, НЕМА_СУМИ,
                                    з.get("why")
                                    or "канонічної грошової оцінки для цього "
                                       "зерна не розраховано, і це не нуль"))
            continue
        бачені.add(ключ)
        роки.add(з.get("season"))
        if з.get("data_snapshot"):
            знімки.add(з["data_snapshot"])
        if з.get("price_basis"):
            ціни.add(з["price_basis"])
        прийняті.append((ключ, сума, _площа(з.get("eligible_area_ha")), з))

    з_площею = [(к, с, п) for к, с, п, _ in прийняті if п is not None]
    без_площі = [к for к, с, п, _ in прийняті if п is None]
    загальна_площа = sum((п for _, _, п in з_площею), decimal.Decimal("0"))
    всього = sum((с * п for _, с, п in з_площею), decimal.Decimal("0"))
    # Середньозважене грн/га має сенс ЛИШЕ там, де площа відома.
    зважене = (_квант(всього / загальна_площа)
               if загальна_площа > 0 else None)

    вихід = {
        "schema": СХЕМА,
        "version": ВЕРСІЯ,
        "currency": ВАЛЮТА,
        "presentation_class": КАНОНІЧНЕ,
        "presentation_class_label": КЛАС_НАЗВА[КАНОНІЧНЕ],
        "presentation_class_is_a_canonical_semantic_type": False,
        # ── ЩО САМЕ СКЛАДЕНО ────────────────────────────────────────────
        "field_crop_seasons_accepted": len(прийняті),
        "field_crop_seasons_with_known_area": len(з_площею),
        "field_crop_seasons_without_area": len(без_площі),
        "eligible_area_ha": (str(загальна_площа)
                             if загальна_площа > 0 else None),
        "total_uah": str(_квант(всього)) if з_площею else None,
        "area_weighted_uah_per_ha": str(зважене) if зважене else None,
        "seasons_included": sorted(р for р in роки if р is not None),
        "aggregation_rule": ("sum of UAH/ha × eligible area over UNIQUE "
                             "field × crop × completed season"),
        # ── ПОКРИТТЯ · оголошене, а не вгадане ──────────────────────────
        "coverage": {
            "money_eligible_field_crop_seasons": len(прийняті),
            "records_offered": len(записи or ()),
            "records_refused": len(відмови),
            "population_total_fields": population_total_fields,
            "population_total_area_ha": (str(_площа(population_total_area_ha))
                                         if _площа(population_total_area_ha)
                                         else None),
            "area_known_for_every_included_record": not без_площі,
            "why_area_matters": ("without an eligible area the UAH/ha is "
                                 "still valid, but it cannot enter a farm "
                                 "total: the field is not worth zero, its "
                                 "weight is simply unknown"),
        },
        "data_snapshots": sorted(знімки),
        "price_bases": sorted(ціни),
        "one_snapshot": len(знімки) <= 1,
        "one_price_basis": len(ціни) <= 1,
        "comparable_only_within_one_snapshot_and_price_basis": True,
        # ── ЧОТИРИ ЗАБОРОНИ, ОГОЛОШЕНІ В ПЕЙЛОУДІ ───────────────────────
        "is_an_annual_quantity": False,
        "multi_year_sum_of_uah_per_ha_is_an_annual_uah_per_ha": False,
        "nine_directions_were_summed": False,
        "overlapping_prospective_actions_were_summed": False,
        "narrow_eligible_subset_replaces_the_broad_population": False,
        "missing_is_zero": False,
        "refused": відмови,
        "refusal_reasons": sorted({в["reason"] for в in відмови}),
    }

    # ── РІЧНЕ ПРЕДСТАВЛЕННЯ · лише з оголошеним періодом і правилом ─────
    вихід["period"] = period
    вихід["annualization_rule"] = annualization_rule
    if period and annualization_rule and len(вихід["seasons_included"]) > 0:
        років = len(вихід["seasons_included"])
        вихід["annual_representation"] = {
            "period": period,
            "rule": annualization_rule,
            "completed_seasons_included": років,
            "annual_total_uah": (str(_квант(_гроші(вихід["total_uah"])
                                            / decimal.Decimal(років)))
                                 if вихід["total_uah"] else None),
            "why": ("a multi-year total divided by the DECLARED number of "
                    "completed seasons; without the period and the rule no "
                    "annual figure is produced at all"),
        }
    else:
        вихід["annual_representation"] = None
        вихід["why_no_annual_representation"] = (
            "an annual figure needs a declared period AND an annualization "
            "rule: a multi-year sum of UAH/ha is not an annual UAH/ha")
    return вихід


def _відмова(запис, причина, чому):
    return {
        "canonical_field_id": запис.get("canonical_field_id"),
        "crop": запис.get("crop"),
        "season": запис.get("season"),
        "reason": причина,
        "why": чому,
        "counted_as_zero": False,
    }


# ═════════════════════════════════════════════════════════════════════════
# READ-ONLY COMPARATOR · чому старе й нове число різні
# ═════════════════════════════════════════════════════════════════════════

ВИМІР_ПОПУЛЯЦІЯ = "population"
ВИМІР_ЧАС = "time"
ВИМІР_ЕТАЛОН = "reference"
ВИМІР_ЦІНА = "price"
ВИМІР_ТИП = "metric_type"
ВИМІР_ДОКАЗ = "evidence"
ВИМІРИ = (ВИМІР_ПОПУЛЯЦІЯ, ВИМІР_ЧАС, ВИМІР_ЕТАЛОН, ВИМІР_ЦІНА, ВИМІР_ТИП,
          ВИМІР_ДОКАЗ)
ВИМІР_НАЗВА = {
    ВИМІР_ПОПУЛЯЦІЯ: "Різна вибірка полів",
    ВИМІР_ЧАС: "Різні роки",
    ВИМІР_ЕТАЛОН: "Різний еталон порівняння",
    ВИМІР_ЦІНА: "Різна цінова основа",
    ВИМІР_ТИП: "Різний тип величини",
    ВИМІР_ДОКАЗ: "Різний рівень доказу",
}


def порівняти(канонічне, legacy):
    """READ-ONLY порівняння канонічного Y4/P2 і старої моделі екрана 00.

    НІЧОГО НЕ ЗВОДИТЬ ДОКУПИ. Два числа лишаються двома числами під
    своїми справжніми назвами; модуль називає, ЧИМ вони відрізняються, і
    прямо каже, що розбіжність — це інформація, а не похибка.

    `legacy` описує стару оцінку своїми ж полями: `label`, `fields`,
    `area_ha`, `seasons`, `reference_basis`, `price_basis`, `metric_type`,
    `evidence_level`, `uah` / `uah_per_ha`.
    """
    legacy = dict(legacy or {})
    к = dict(канонічне or {})
    покриття = к.get("coverage") or {}
    розбіжності = []

    def додати(вимір, старе, нове, чому):
        розбіжності.append({
            "dimension": вимір,
            "dimension_label": ВИМІР_НАЗВА[вимір],
            "legacy": старе,
            "canonical": нове,
            "why_it_matters": чому,
        })

    старих_полів = legacy.get("fields")
    нових = покриття.get("money_eligible_field_crop_seasons")
    if старих_полів is not None or нових is not None:
        додати(ВИМІР_ПОПУЛЯЦІЯ, старих_полів, нових,
               "стара оцінка описує широку популяцію полів, канонічна — "
               "лише ті зерна, де грошова придатність доведена. Це різні "
               "знаменники, і менший НЕ скасовує більшого")
    if legacy.get("seasons") or к.get("seasons_included"):
        додати(ВИМІР_ЧАС, legacy.get("seasons"), к.get("seasons_included"),
               "модельні сценарії нормального й несприятливого року — не те "
               "саме, що фактичні завершені сезони під фактичну погоду")
    додати(ВИМІР_ЕТАЛОН, legacy.get("reference_basis"),
           "Y4 attainable reference · P2 canonical ledger",
           "історичні модельні стелі й канонічний досяжний еталон міряють "
           "розрив від РІЗНИХ точок відліку")
    if legacy.get("price_basis") or к.get("price_bases"):
        додати(ВИМІР_ЦІНА, legacy.get("price_basis"), к.get("price_bases"),
               "інша цінова основа дає інше число з тієї самої фізики")
    додати(ВИМІР_ТИП, legacy.get("metric_type") or LEGACY, КАНОНІЧНЕ,
           "модельний резерв розміщення культури — не встановлена історична "
           "втрата, а перевитрата ресурсу — інший тип грошей узагалі")
    додати(ВИМІР_ДОКАЗ, legacy.get("evidence_level"),
           "P2 strict attribution plus named unattributed remainder",
           "модельна оцінка й строго приписана причина стоять на різних "
           "рівнях доказу й не взаємозамінні")

    return {
        "schema": "fieldfactor.farm-money-comparator/v1.0",
        "version": ВЕРСІЯ,
        "comparison_is_read_only": True,
        "numbers_were_reconciled_to_each_other": False,
        "why_not_reconciled": ("these are two different metrics on two "
                               "different populations: forcing them to agree "
                               "would destroy the information in the gap"),
        "canonical": {
            "presentation_class": КАНОНІЧНЕ,
            "label": КЛАС_НАЗВА[КАНОНІЧНЕ],
            "total_uah": к.get("total_uah"),
            "area_weighted_uah_per_ha": к.get("area_weighted_uah_per_ha"),
            "eligible_area_ha": к.get("eligible_area_ha"),
            "field_crop_seasons": к.get("field_crop_seasons_accepted"),
            "seasons_included": к.get("seasons_included"),
            "price_bases": к.get("price_bases"),
            "data_snapshots": к.get("data_snapshots"),
        },
        "legacy": {
            "presentation_class": LEGACY,
            "label": legacy.get("label") or КЛАС_НАЗВА[LEGACY],
            "is_the_same_canonical_number": False,
            "is_deleted": False,
            "why_kept": ("it carries real information about a broader "
                         "population; deleting it because its causality is "
                         "unproven would lose coverage, not gain rigour"),
            **{к_: в for к_, в in legacy.items() if к_ != "label"},
        },
        "differences": розбіжності,
        "dimensions_checked": list(ВИМІРИ),
        "the_narrow_number_replaces_the_broad_one": False,
        "the_broad_number_is_deleted": False,
        "missing_is_zero": False,
    }


def звірити_зерно(екран_00_сума, fieldfactor_сума):
    """Інваріант DEC-034 · на ОДНОМУ зерні два екрани мусять збігтися.

    Для однакових `farm / field / crop / completed season / method /
    price basis / snapshot` сума екрана 00 і сума FieldFactor мають
    збігатися до копійки. Розбіжність тут — це дефект, а не інформація:
    на одному зерні обидва екрани читають ОДИН канонічний розрахунок.
    """
    а, б = _гроші(екран_00_сума), _гроші(fieldfactor_сума)
    if а is None or б is None:
        return {
            "holds": None,
            "state": "ONE_SIDE_HAS_NO_AMOUNT",
            "why": ("one screen reports no amount for this grain: that is "
                    "not a mismatch to reconcile, and it is not zero"),
            "screen_00_uah": екран_00_сума,
            "fieldfactor_uah": fieldfactor_сума,
        }
    різниця = _квант(а - б)
    return {
        "holds": різниця == decimal.Decimal("0.00"),
        "state": "IDENTICAL" if різниця == decimal.Decimal("0.00")
                 else "MISMATCH",
        "difference_uah": str(різниця),
        "tolerance_uah": "0.00",
        "screen_00_uah": str(_квант(а)),
        "fieldfactor_uah": str(_квант(б)),
        "why": ("on the SAME farm, field, crop, completed season, method, "
                "price basis and data snapshot both screens read one "
                "canonical calculation: any difference is a defect"),
    }


def специфікація():
    return {
        "schema": СХЕМА,
        "version": ВЕРСІЯ,
        "currency": ВАЛЮТА,
        "presentation_classes": list(КЛАСИ),
        "presentation_class_labels": dict(КЛАС_НАЗВА),
        "presentation_classes_are_canonical_semantic_types": False,
        "classes_that_may_be_summed_for_a_farm": list(СУМОВНІ),
        "aggregation_grain": "field × crop × completed season",
        "aggregation_rule": ("sum of UAH/ha × eligible area over UNIQUE "
                             "field × crop × completed season"),
        "duplicate_grain_is_counted_twice": False,
        "nine_directions_may_be_summed": False,
        "overlapping_prospective_actions_may_be_summed": False,
        "multi_year_sum_of_uah_per_ha_is_an_annual_uah_per_ha": False,
        "annual_figure_requires_a_declared_period_and_rule": True,
        "narrow_eligible_subset_may_replace_the_broad_population": False,
        "legacy_screen_00_ab_is_the_same_canonical_number": False,
        "legacy_screen_00_ab_is_deleted": False,
        "missing_is_zero": False,
        "unknown_area_makes_the_field_worth_zero": False,
        "comparator_reconciles_the_two_numbers": False,
        "comparator_dimensions": list(ВИМІРИ),
        "comparator_dimension_labels": dict(ВИМІР_НАЗВА),
        "same_grain_tolerance_uah": "0.00",
        "second_money_engine_created": False,
        "second_reference_formula_created": False,
        "new_price_authority_created": False,
        "refusal_reasons": [ДУБЛЬ, ПЕЛЮСТКА, НЕ_ІСТОРИЧНЕ, НЕМА_СУМИ,
                            НЕМА_ЗЕРНА, ЧУЖИЙ_ЗНІМОК, ЧУЖА_ЦІНА],
    }
