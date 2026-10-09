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
ЧУЖА_ЦІНА = "DIFFERENT_PRICE_BASIS_FOR_THE_SAME_CROP"
ЧУЖЕ_ГОСПОДАРСТВО = "DIFFERENT_FARM"
НЕСКІНЧЕННЕ = "NON_FINITE_OR_MALFORMED_AMOUNT"
ПЛОЩА_НЕПРИДАТНА = "AREA_NOT_A_USABLE_POSITIVE_NUMBER"

# ── M3 · ЄДИНЕ ПІДТРИМАНЕ ПРАВИЛО ПРИВЕДЕННЯ ДО РОКУ ────────────────────
# Інших правил тут немає навмисно: «будь-який непорожній рядок» означав
# би, що приведення виконується без методу.
ПРАВИЛО_ПОДІЛ = "DIVIDE_TOTAL_BY_COMPLETED_SEASONS_INCLUDED"
ПІДТРИМАНІ_ПРАВИЛА = (ПРАВИЛО_ПОДІЛ,)
# Чому приведення не виконано.
ПРАВИЛО_НЕВІДОМЕ = "UNSUPPORTED_ANNUALIZATION_RULE"
ПЕРІОД_НЕ_ЗБІГАЄТЬСЯ = "DECLARED_PERIOD_DOES_NOT_MATCH_INCLUDED_SEASONS"
СЕЗОН_НЕ_ЗАВЕРШЕНИЙ = "INCLUDED_SEASON_NOT_DECLARED_COMPLETED"
НЕМА_ПЕРІОДУ = "NO_DECLARED_PERIOD_OR_RULE"

_ЦЕНТ = decimal.Decimal("0.01")


def _скінченне(x):
    """`Decimal` або `None` · НЕСКІНЧЕННЕ Й НЕ-ЧИСЛО сюда не проходять.

    M5 · РЕГРЕСІЯ, ЯКУ ТУТ ВИПРАВЛЕНО. `Decimal("NaN")` і
    `Decimal("Infinity")` — цілком законні десяткові значення, і попередня
    редакція пускала їх далі як «число». Далі `NaN` отруював суму, а
    квантування нескінченності падало винятком. Жодне з двох не має права
    потрапити в канонічний підсумок, і жодне з двох НЕ дорівнює нулю:
    це відсутнє або зіпсоване значення з названою причиною.

    `bool` теж відсікається: `str(True)` не є десятковим літералом, і
    `True` ніколи не означає «одна гривня».
    """
    if x is None or isinstance(x, bool):
        return None
    try:
        значення = decimal.Decimal(str(x))
    except (decimal.InvalidOperation, TypeError, ValueError):
        return None
    return значення if значення.is_finite() else None


def _гроші(x):
    return _скінченне(x)


def _площа(x):
    значення = _скінченне(x)
    if значення is None:
        return None
    return значення if значення > 0 else None


def _квант(значення):
    return значення.quantize(_ЦЕНТ, rounding=decimal.ROUND_HALF_UP)


def _ключ_сумісності(запис):
    """Що саме робить дві суми СКЛАДАНИМИ.

    M1 · Господарство і знімок даних. Різне господарство — різні поля й
    різні ціни; різний знімок — інша версія тих самих фактів. Жодна з
    двох пар не описує одну величину, тому складати їх не можна.

    Ціна сюда НЕ входить: різні культури законно мають різні цінові
    рядки, і вимагати один ціновий рядок на все господарство означало б
    вигадати правило, якого немає. Узгодженість ціни перевіряється
    ОКРЕМО й ПО КУЛЬТУРІ — нижче.
    """
    return (запис.get("farm"), запис.get("data_snapshot"))


def _провенанс_ціни(запис):
    """Ціновий провенанс, за яким звіряються записи ОДНІЄЇ культури."""
    return (запис.get("price_basis"), запис.get("price_vat_status"),
            запис.get("price_version"))


def агрегувати(записи, *, period=None, annualization_rule=None,
               population_total_fields=None, population_total_area_ha=None):
    """Канонічне зведення господарства з `поле × культура × сезон`.

    `записи` — уже ПОРАХОВАНІ канонічні історичні суми, по одній на
    унікальне зерно. Нічого не перераховується: модуль складає й називає.

    Кожен запис: `canonical_field_id`, `crop`, `season`, `uah_per_ha`,
    необовʼязково `eligible_area_ha`, `farm`, `data_snapshot`,
    `price_basis`, `price_vat_status`, `price_version`, `season_completed`.

    ── ЩО ЗМІНИЛОСЬ ПІСЛЯ ОГЛЯДУ M1–M3 ─────────────────────────────────

    M1 · НЕСУМІСНЕ БІЛЬШЕ НЕ СКЛАДАЄТЬСЯ. Записи розкладаються на групи
    сумісності `господарство × знімок`; усередині групи ціновий провенанс
    звіряється ПО КУЛЬТУРІ. Загальний підсумок віддається ЛИШЕ коли група
    рівно одна. Дві групи — два окремі підсумки, які не додаються.

    M2 · ГЕКТАРИ НЕ РОЗМНОЖУЮТЬСЯ ПО РОКАХ. Поле 50 га у 2024 і 2025 дає
    100 **га-сезонів експозиції**, а не 100 фізичних гектарів. Обидві
    величини віддаються окремо й під своїми іменами.

    M3 · ПРИВЕДЕННЯ ДО РОКУ МАЄ ВОРОТА. Потрібні підтримане правило,
    оголошений період, що ЗБІГАЄТЬСЯ з включеними сезонами, і щоб кожен
    включений сезон був оголошений завершеним.
    """
    групи, відмови, бачені = {}, [], set()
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
        # M5 · малформоване або нескінченне значення не є нулем.
        сума = _гроші(з.get("uah_per_ha"))
        if сума is None:
            сире = з.get("uah_per_ha")
            if сире is None:
                відмови.append(_відмова(
                    з, НЕМА_СУМИ, з.get("why")
                    or "канонічної грошової оцінки для цього зерна не "
                       "розраховано, і це не нуль"))
            else:
                відмови.append(_відмова(
                    з, НЕСКІНЧЕННЕ,
                    "грошове значення не є скінченним числом, тому не "
                    "входить у підсумок; відсутнє значення не дорівнює нулю"))
            continue
        площа = _площа(з.get("eligible_area_ha"))
        if площа is None and з.get("eligible_area_ha") is not None:
            # Площа ПОДАНА, але непридатна. Запис лишається (грн/га
            # чинна), а непридатність площі названа окремо.
            відмови.append(_відмова(
                з, ПЛОЩА_НЕПРИДАТНА,
                "подана площа не є скінченним додатним числом: грн/га "
                "лишається чинною, але вага поля невідома"))
        бачені.add(ключ)
        група = групи.setdefault(_ключ_сумісності(з), {
            "farm": з.get("farm"), "data_snapshot": з.get("data_snapshot"),
            "records": [], "price_provenance_by_crop": {}})
        група["records"].append((ключ, сума, площа, з))

    # ── M1 · ціновий провенанс звіряється ПО КУЛЬТУРІ всередині групи ──
    for група in групи.values():
        залишені = []
        for ключ, сума, площа, з in група["records"]:
            культура = з.get("crop")
            провенанс = _провенанс_ціни(з)
            відомий = група["price_provenance_by_crop"].setdefault(
                культура, провенанс)
            if провенанс != відомий:
                відмови.append(_відмова(
                    з, ЧУЖА_ЦІНА,
                    "для цієї культури в межах одного господарства й знімка "
                    "вже вжито інший ціновий провенанс: два різні цінові "
                    "рядки однієї культури не описують одну величину"))
                бачені.discard(ключ)
                continue
            залишені.append((ключ, сума, площа, з))
        група["records"] = залишені
    групи = {к: г for к, г in групи.items() if г["records"]}

    зведені = [_звести_групу(г) for г in групи.values()]
    зведені.sort(key=lambda г: (str(г["farm"]), str(г["data_snapshot"])))
    одна = len(зведені) == 1
    головна = зведені[0] if одна else None

    усі_сезони = sorted({с for г in зведені for с in г["seasons_included"]})
    прийнято = sum(г["field_crop_seasons_accepted"] for г in зведені)

    вихід = {
        "schema": СХЕМА,
        "version": ВЕРСІЯ,
        "currency": ВАЛЮТА,
        "presentation_class": КАНОНІЧНЕ,
        "presentation_class_label": КЛАС_НАЗВА[КАНОНІЧНЕ],
        "presentation_class_is_a_canonical_semantic_type": False,
        # ── M1 · ГРУПИ СУМІСНОСТІ ───────────────────────────────────────
        "compatibility_grouping": "farm × data snapshot",
        "price_provenance_checked_per_crop": True,
        "groups": зведені,
        "group_count": len(зведені),
        "groups_are_additive": False,
        "why_groups_are_not_additive": (
            "a different farm or a different data snapshot is a different "
            "set of facts: two such totals do not describe one quantity and "
            "must not be added"),
        # ── ЩО САМЕ СКЛАДЕНО ────────────────────────────────────────────
        "field_crop_seasons_accepted": прийнято,
        "seasons_included": усі_сезони,
        "aggregation_rule": ("sum of UAH/ha × eligible area over UNIQUE "
                             "field × crop × completed season, within ONE "
                             "farm and ONE data snapshot"),
        "refused": відмови,
        "refusal_reasons": sorted({в["reason"] for в in відмови}),
        # ── ЧОТИРИ ЗАБОРОНИ, ОГОЛОШЕНІ В ПЕЙЛОУДІ ───────────────────────
        "is_an_annual_quantity": False,
        "multi_year_sum_of_uah_per_ha_is_an_annual_uah_per_ha": False,
        "nine_directions_were_summed": False,
        "overlapping_prospective_actions_were_summed": False,
        "narrow_eligible_subset_replaces_the_broad_population": False,
        "missing_is_zero": False,
        "non_finite_amount_counted_as_zero": False,
    }

    if одна:
        вихід.update({
            "farm": головна["farm"],
            "data_snapshot": головна["data_snapshot"],
            "total_uah": головна["total_uah"],
            "total_is_partial": головна["total_is_partial"],
            "why_total_is_partial": головна["why_total_is_partial"],
            "area_weighted_uah_per_ha": головна["area_weighted_uah_per_ha"],
            "area_season_exposure_ha_seasons": головна[
                "area_season_exposure_ha_seasons"],
            "unique_field_area_ha": головна["unique_field_area_ha"],
            "fields_with_conflicting_area": головна[
                "fields_with_conflicting_area"],
            "field_crop_seasons_with_known_area": головна[
                "field_crop_seasons_with_known_area"],
            "field_crop_seasons_without_area": головна[
                "field_crop_seasons_without_area"],
            "price_provenance_by_crop": головна["price_provenance_by_crop"],
        })
    else:
        вихід.update({
            "farm": None, "data_snapshot": None,
            "total_uah": None,
            "total_is_partial": None,
            "why_total_is_partial": None,
            "area_weighted_uah_per_ha": None,
            "area_season_exposure_ha_seasons": None,
            "unique_field_area_ha": None,
            "fields_with_conflicting_area": [],
            "field_crop_seasons_with_known_area": None,
            "field_crop_seasons_without_area": None,
            "price_provenance_by_crop": None,
            "why_no_single_total": (
                "the records span %d incompatible farm × snapshot groups: "
                "each group carries its own total and they are NOT added"
                % len(зведені)) if зведені else (
                "no record was accepted, so there is no total — and that is "
                "not zero"),
        })

    # ── ПОКРИТТЯ · оголошене, а не вгадане ──────────────────────────────
    без_площі = sum((г["field_crop_seasons_without_area"] or 0)
                    for г in зведені)
    вихід["coverage"] = {
        "money_eligible_field_crop_seasons": прийнято,
        "records_offered": len(записи or ()),
        "records_refused": len(відмови),
        "population_total_fields": population_total_fields,
        "population_total_area_ha": (str(_площа(population_total_area_ha))
                                     if _площа(population_total_area_ha)
                                     else None),
        "area_known_for_every_included_record": not без_площі,
        "why_area_matters": ("without an eligible area the UAH/ha is still "
                             "valid, but it cannot enter a farm total: the "
                             "field is not worth zero, its weight is simply "
                             "unknown"),
        "area_season_exposure_is_physical_hectares": False,
        "why_area_season_exposure_is_not_hectares": (
            "the same field counted in two seasons contributes twice to "
            "exposure: that is area × season, not twice the land"),
    }
    вихід["data_snapshots"] = sorted({г["data_snapshot"] for г in зведені
                                      if г["data_snapshot"] is not None})
    вихід["price_bases"] = sorted({п[0] for г in зведені
                                   for п in г["price_provenance_by_crop"]
                                   .values() if п[0] is not None})
    вихід["one_snapshot"] = len(вихід["data_snapshots"]) <= 1
    вихід["one_price_basis"] = len(вихід["price_bases"]) <= 1
    вихід["comparable_only_within_one_snapshot_and_price_basis"] = True

    # ── M3 · ПРИВЕДЕННЯ ДО РОКУ · ВОРОТА, А НЕ ПРАПОРЕЦЬ ────────────────
    вихід["period"] = period
    вихід["annualization_rule"] = annualization_rule
    вихід["supported_annualization_rules"] = list(ПІДТРИМАНІ_ПРАВИЛА)
    вихід["annual_representation"] = None
    причина, чому = _ворота_приведення(
        period, annualization_rule, усі_сезони,
        [з for г in групи.values() for _, _, _, з in г["records"]], одна)
    if причина is None:
        років = len(усі_сезони)
        вихід["annual_representation"] = {
            "period": period,
            "rule": annualization_rule,
            "completed_seasons_included": років,
            "annual_total_uah": str(_квант(
                _гроші(вихід["total_uah"]) / decimal.Decimal(років))),
            "why": ("the total divided by the DECLARED and VERIFIED number "
                    "of completed seasons; without a supported rule, a "
                    "matching period and completed seasons no annual figure "
                    "is produced at all"),
        }
    else:
        вихід["annualization_blocked_reason"] = причина
        вихід["why_no_annual_representation"] = чому
    return вихід


def _звести_групу(група):
    """Підсумок ОДНІЄЇ групи сумісності `господарство × знімок`."""
    записи = група["records"]
    з_площею = [(к, с, п) for к, с, п, _ in записи if п is not None]
    без_площі = [к for к, с, п, _ in записи if п is None]
    експозиція = sum((п for _, _, п in з_площею), decimal.Decimal("0"))
    всього = sum((с * п for _, с, п in з_площею), decimal.Decimal("0"))

    # ── M2 · УНІКАЛЬНІ ФІЗИЧНІ ГЕКТАРИ · ОКРЕМО Й ІЗ ПРИПУЩЕННЯМ ───────
    # Поле, пораховане у двох сезонах, НЕ дає подвійної землі. Тут площа
    # кожного поля береться ОДИН раз; якщо роки дають різну площу, це
    # названо, а не усереднено мовчки.
    по_полю = {}
    суперечливі = set()
    for (поле, _, _), _, площа in ((к, с, п) for к, с, п, _ in записи
                                   if п is not None):
        if поле in по_полю and по_полю[поле] != площа:
            суперечливі.add(поле)
            по_полю[поле] = max(по_полю[поле], площа)
        else:
            по_полю[поле] = площа
    унікальна = sum(по_полю.values(), decimal.Decimal("0"))

    зважене = (_квант(всього / експозиція) if експозиція > 0 else None)
    return {
        "farm": група["farm"],
        "data_snapshot": група["data_snapshot"],
        "field_crop_seasons_accepted": len(записи),
        "field_crop_seasons_with_known_area": len(з_площею),
        "field_crop_seasons_without_area": len(без_площі),
        "total_uah": str(_квант(всього)) if з_площею else None,
        # M2 · ЧАСТКОВИЙ ПІДСУМОК НЕ Є ПІДСУМКОМ ГОСПОДАРСТВА.
        "total_is_partial": bool(без_площі),
        "why_total_is_partial": (
            "%d of %d accepted grains carry no eligible area, so this total "
            "covers only the grains whose area is known: it is NOT the whole "
            "farm, and the uncovered grains are not zero"
            % (len(без_площі), len(записи))) if без_площі else None,
        "area_weighted_uah_per_ha": str(зважене) if зважене else None,
        # M2 · ДВІ РІЗНІ ВЕЛИЧИНИ ПІД ДВОМА РІЗНИМИ ІМЕНАМИ.
        "area_season_exposure_ha_seasons": (str(експозиція)
                                            if експозиція > 0 else None),
        "unique_field_area_ha": (str(унікальна) if унікальна > 0 else None),
        "unique_field_area_assumption": (
            "each field contributes its area ONCE; where seasons disagree "
            "the larger recorded area is used and the field is named below"),
        "fields_with_conflicting_area": sorted(суперечливі),
        "seasons_included": sorted({з.get("season") for _, _, _, з in записи
                                    if з.get("season") is not None}),
        "price_provenance_by_crop": {
            к: list(п) for к, п in
            sorted(група["price_provenance_by_crop"].items(),
                   key=lambda пара: str(пара[0]))},
    }


def _ворота_приведення(period, rule, сезони, записи, одна_група):
    """M3 · чи МОЖНА привести підсумок до року. `None` = можна."""
    if not period or not rule:
        return НЕМА_ПЕРІОДУ, ("an annual figure needs a declared period AND "
                              "a supported annualization rule: a multi-year "
                              "sum of UAH/ha is not an annual UAH/ha")
    if not одна_група:
        return НЕМА_ПЕРІОДУ, ("the records span several incompatible farm × "
                              "snapshot groups: there is no single total to "
                              "annualize")
    if rule not in ПІДТРИМАНІ_ПРАВИЛА:
        return ПРАВИЛО_НЕВІДОМЕ, (
            "the annualization rule %r is not one this module supports (%s): "
            "an unnamed rule means the figure has no method"
            % (rule, ", ".join(ПІДТРИМАНІ_ПРАВИЛА)))
    оголошені = period.get("seasons") if isinstance(period, dict) else period
    if isinstance(оголошені, (str, int)):
        оголошені = None
    if оголошені is None:
        return ПЕРІОД_НЕ_ЗБІГАЄТЬСЯ, (
            "the declared period does not name its seasons, so it cannot be "
            "checked against the seasons actually included")
    if sorted(set(оголошені)) != list(сезони):
        return ПЕРІОД_НЕ_ЗБІГАЄТЬСЯ, (
            "the declared period covers %s but the included seasons are %s: "
            "dividing by a mismatched count would invent a rate"
            % (sorted(set(оголошені)), list(сезони)))
    незавершені = sorted({з.get("season") for з in записи
                          if з.get("season_completed") is not True})
    if незавершені:
        return СЕЗОН_НЕ_ЗАВЕРШЕНИЙ, (
            "season(s) %s are not declared completed: a partial season must "
            "not be annualized as if it were a full one" % незавершені)
    if not сезони:
        return НЕМА_ПЕРІОДУ, "no season is included, so there is nothing to "\
                             "annualize"
    return None, None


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
    if legacy.get("area_ha") or к.get("unique_field_area_ha"):
        додати(ВИМІР_ПОПУЛЯЦІЯ, legacy.get("area_ha"),
               к.get("unique_field_area_ha"),
               "площі теж різні, і канонічна сторона рахує УНІКАЛЬНІ "
               "фізичні гектари, а не га-сезони експозиції")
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
            # M2 · обидві площі під своїми іменами, щоб порівняння з
            # legacy не читалось як порівняння фізичних гектарів.
            "unique_field_area_ha": к.get("unique_field_area_ha"),
            "area_season_exposure_ha_seasons": к.get(
                "area_season_exposure_ha_seasons"),
            "total_is_partial": к.get("total_is_partial"),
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


# ── M4 · ЩО САМЕ РОБИТЬ ДВА ЧИСЛА ПОРІВНЮВАНИМИ ────────────────────────
#
# Канонічна адреса величини. Поки всі сім збігаються, два екрани читають
# ОДИН розрахунок, і будь-яка розбіжність сум є дефектом. Щойно хоч одне
# розійшлося — це РІЗНІ величини, і порівнювати їхні суми безглуздо.
КЛЮЧ_ЗЕРНА = ("farm", "canonical_field_id", "crop", "season")
ПРОВЕНАНС_ЗЕРНА = ("method", "price_basis", "data_snapshot")
ПОЛЯ_ЗЕРНА = КЛЮЧ_ЗЕРНА + ПРОВЕНАНС_ЗЕРНА

ЗЕРНО_РІЗНЕ = "DIFFERENT_GRAIN_OR_PROVENANCE"
ЗЕРНО_НЕПОВНЕ = "GRAIN_IDENTITY_INCOMPLETE"


def звірити_суми(а, б):
    """ЛИШЕ ДВІ СУМИ · без жодної перевірки, що це одна й та сама величина.

    M4 · НАЗВА ТУТ Є ЧАСТИНОЮ КОНТРАКТУ. Попередня редакція називалась
    «звірити зерно», але приймала два голі числа — і казала IDENTICAL про
    суми різних полів, культур, сезонів і цінових основ. Тепер голе
    порівняння має чесне імʼя, а воротами тожсамості є `звірити_зерно`.

    Самостійно цю функцію для приймання використовувати НЕ можна.
    """
    ліве, праве = _гроші(а), _гроші(б)
    if ліве is None or праве is None:
        return {
            "holds": None,
            "state": "ONE_SIDE_HAS_NO_AMOUNT",
            "why": ("one screen reports no finite amount for this grain: "
                    "that is not a mismatch to reconcile, and it is not "
                    "zero"),
            "screen_00_uah": а,
            "fieldfactor_uah": б,
            "grain_identity_was_checked": False,
        }
    різниця = _квант(ліве - праве)
    нуль = різниця == decimal.Decimal("0.00")
    return {
        "holds": нуль,
        "state": "IDENTICAL" if нуль else "MISMATCH",
        "difference_uah": str(різниця),
        "tolerance_uah": "0.00",
        "screen_00_uah": str(_квант(ліве)),
        "fieldfactor_uah": str(_квант(праве)),
        "grain_identity_was_checked": False,
        "amount_only_comparison": True,
        "why": ("amounts only: this says nothing about whether the two "
                "numbers describe the same field, crop, season, method, "
                "price basis and data snapshot"),
    }


def звірити_зерно(екран_00, fieldfactor):
    """Інваріант DEC-034 · на ОДНОМУ зерні два екрани мусять збігтися.

    Приймає два ЗАПИСИ, а не два числа. Спершу звіряється тожсамість —
    господарство, поле, культура, сезон — і провенанс — метод, цінова
    основа, знімок даних. Лише коли всі сім збігаються, порівняння сум
    має сенс, і тоді розбіжність є ДЕФЕКТОМ: обидва екрани читають один
    канонічний розрахунок.

    Різне зерно або різний провенанс — це не розбіжність, яку треба
    усунути, а дві різні величини, які не можна порівнювати.
    """
    ліве, праве = dict(екран_00 or {}), dict(fieldfactor or {})
    бракує = sorted(поле for поле in ПОЛЯ_ЗЕРНА
                    if ліве.get(поле) in (None, "")
                    or праве.get(поле) in (None, ""))
    if бракує:
        return {
            "holds": None,
            "state": ЗЕРНО_НЕПОВНЕ,
            "grain_identity_was_checked": True,
            "missing_identity_fields": бракує,
            "why": ("the grain identity is incomplete on at least one side: "
                    "without farm, field, crop, season, method, price basis "
                    "and data snapshot there is nothing to compare"),
            "comparable": False,
        }
    розбіжні = sorted(поле for поле in ПОЛЯ_ЗЕРНА
                      if ліве.get(поле) != праве.get(поле))
    if розбіжні:
        return {
            "holds": None,
            "state": ЗЕРНО_РІЗНЕ,
            "grain_identity_was_checked": True,
            "mismatched_identity_fields": розбіжні,
            "screen_00_grain": {п: ліве.get(п) for п in ПОЛЯ_ЗЕРНА},
            "fieldfactor_grain": {п: праве.get(п) for п in ПОЛЯ_ЗЕРНА},
            "comparable": False,
            "why": ("these are two DIFFERENT quantities (%s differ): "
                    "comparing their amounts would be meaningless, and "
                    "equal amounts would not prove agreement"
                    % ", ".join(розбіжні)),
        }
    результат = звірити_суми(ліве.get("uah"), праве.get("uah"))
    результат.update({
        "grain_identity_was_checked": True,
        "amount_only_comparison": False,
        "comparable": True,
        "grain": {п: ліве.get(п) for п in ПОЛЯ_ЗЕРНА},
    })
    if результат["state"] in ("IDENTICAL", "MISMATCH"):
        результат["why"] = (
            "on the SAME farm, field, crop, completed season, method, price "
            "basis and data snapshot both screens read one canonical "
            "calculation: any difference is a defect")
    return результат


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
        # ── M1 · несумісне не складається ───────────────────────────────
        "compatibility_grouping": "farm × data snapshot",
        "incompatible_snapshots_or_farms_may_be_summed": False,
        "price_provenance_checked_per_crop": True,
        "one_price_row_required_across_different_crops": False,
        "groups_are_additive": False,
        # ── M2 · га-сезони не є фізичними гектарами ──────────────────────
        "area_season_exposure_is_physical_hectares": False,
        "unique_field_area_is_reported_separately": True,
        "partial_total_is_labelled": True,
        # ── M3 · ворота приведення до року ──────────────────────────────
        "supported_annualization_rules": list(ПІДТРИМАНІ_ПРАВИЛА),
        "any_nonempty_rule_triggers_annualization": False,
        "declared_period_must_match_included_seasons": True,
        "every_included_season_must_be_declared_completed": True,
        # ── M4 · рівність зерна перевіряє тожсамість ─────────────────────
        "grain_identity_fields": list(КЛЮЧ_ЗЕРНА),
        "grain_provenance_fields": list(ПРОВЕНАНС_ЗЕРНА),
        "grain_equality_compares_amounts_only": False,
        "amount_only_helper": "звірити_суми",
        # ── M5 · нескінченне не є числом і не є нулем ───────────────────
        "non_finite_amount_is_rejected": True,
        "non_finite_amount_counted_as_zero": False,
        "boolean_is_a_valid_amount": False,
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
        "refusal_reasons": sorted([ДУБЛЬ, ПЕЛЮСТКА, НЕ_ІСТОРИЧНЕ, НЕМА_СУМИ,
                                   НЕМА_ЗЕРНА, ЧУЖИЙ_ЗНІМОК, ЧУЖА_ЦІНА,
                                   ЧУЖЕ_ГОСПОДАРСТВО, НЕСКІНЧЕННЕ,
                                   ПЛОЩА_НЕПРИДАТНА]),
        "annualization_blocked_reasons": sorted([
            ПРАВИЛО_НЕВІДОМЕ, ПЕРІОД_НЕ_ЗБІГАЄТЬСЯ, СЕЗОН_НЕ_ЗАВЕРШЕНИЙ,
            НЕМА_ПЕРІОДУ]),
    }
