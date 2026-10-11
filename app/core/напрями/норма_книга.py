# -*- coding: utf-8 -*-
"""ПРИСУД ПРО НОРМУ ЗА КАНОНІЧНОЮ КНИГОЮ · `FF-D1-SEED-MATRIX/1.0`.

ОДИН АВТОРИТЕТ НОРМИ. Для кукурудзи на зерно й озимого ріпаку придатність
записаної норми вирішує КНИГА, і ніщо інше. Стара наукова бібліотека
`global_crop_response_evidence` лишається бібліотекою ДОКАЗІВ — форма
відгуку, напрям, чутливість — але довідкою норми цих двох культур вона
більше не є і присуду не виносить. Інакше в продукті жило б дві правди
про те саме число: опора одного якірного досліду 37 065–86 485 проти
37 рядків книги.

ЧОГО ЦЕЙ МОДУЛЬ НЕ РОБИТЬ, і це головне:

· не рахує ΔY і не народжує гривні. `D26` прямо: «Діапазон норми та
  поправка % до насіння не є % врожаю. ΔY потребує окремої кривої»;
· не усереднює придатні рядки (`PR02`) і не обирає з них «кращий»;
· не перетворює ТОЧКУ в тверду межу. `range_role` книги розрізняє
  `RANGE`, `POINT`, `SCENARIO_POINT`, `APPROXIMATE_POINT`,
  `APPROXIMATE_POINT_NOT_A_LIMIT`, `UPPER_LIMIT`, `LOWER_LIMIT` — і
  недобору проти точки не буває: напрям від точки повідомляється, але
  дефіцитом не називається;
· не прирівнює одну одиницю до іншої. Схожі насінини, посіяні насінини
  й рослини на збиранні — три різні виміряні речі, і господарство не
  записує ні схожості, ні польового встановлення, тому перевідного
  правила між ними немає;
· не виводить норму з переліку техніки. Міжряддя 12,5 см беруться лише
  з ЗАПИСУ операції; `Horsch Pronto` у переліку машин господарства —
  не доказ, що цим агрегатом сіяли саме це поле.
"""
from app.core.напрями import матриця as М
from app.core.напрями import наука as Н

ВЕРСІЯ = "rate-workbook-verdict/1.0.0"

ПРИДАТНА = Н.ПРИДАТНА
НИЖЧЕ_ДОВІДКИ = Н.НИЖЧЕ_ДОВІДКИ
ВИЩЕ_ДОВІДКИ = Н.ВИЩЕ_ДОВІДКИ
НЕ_ОЦІНЮВАНА = Н.НЕ_ОЦІНЮВАНА

# ── РОЛІ ІНТЕРВАЛУ · `range_role` книги ─────────────────────────────────
#
# Книга розрізняє ці роли не для краси. Рядок, що дає орієнтовну ТОЧКУ,
# не оголошує нічого забороненим довкола неї; назвати відхід від точки
# недобором означало б вигадати межу, якої джерело не ставило.
РОЛІ_ТОЧКИ = ("POINT", "SCENARIO_POINT", "APPROXIMATE_POINT",
              "APPROXIMATE_POINT_NOT_A_LIMIT")
РОЛЬ_СМУГА = "RANGE"
РОЛЬ_ВЕРХ = "UPPER_LIMIT"
РОЛЬ_НИЗ = "LOWER_LIMIT"

# Названі напрями · повідомляються навіть там, де присуду немає.
НИЖЧЕ = "RECORDED_RATE_IS_BELOW_THE_ROW_VALUE"
ВИЩЕ = "RECORDED_RATE_IS_ABOVE_THE_ROW_VALUE"
ВСЕРЕДИНІ = "RECORDED_RATE_IS_INSIDE_THE_ROW_VALUE"

# Стани, у яких книга присуду не дає · кожен названий.
ТОЧКА_НЕ_МЕЖА = "ROW_GIVES_A_POINT_NOT_A_BAND_SO_NO_DEFICIT_IS_ASSERTED"
БЕЗ_МЕЖ = "ROW_DECLARES_NO_NUMERIC_BOUND"


def _чис(x):
    if x is None or isinstance(x, bool):
        return None
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def керована(культура):
    """Чи вирішує норму цієї культури книга."""
    return М.керована(культура)


def вікна_сівби(культура):
    """НАЗВАНІ джерельні вікна сівби книги · `DT01`–`DT05`.

    Напрям «Сівба» мусив казати, що джерельного агрономічного вікна для
    культури немає. Для озимого ріпаку це вже НЕПРАВДА: `DT02`, `DT03`
    і `DT04` називають три різні вікна з датами. Для кукурудзи `DT01`
    своє вікно називає нечітко («середина квітня–середина травня»), і
    саме це тут і сказано — не «немає», а «названо без дат».

    Вікна НЕ усереднюються й не зводяться в одне: `DT03` прямо каже, що
    дорадчий оптимум «не скасовує ширшого допустимого вікна», а `DT02`
    називає 1 жовтня крайнім пізнім строком, а не оптимумом.
    """
    код = керована(культура)
    if not код:
        return []
    назва = {М.КУКУРУДЗА: "Кукурудза",
             М.РІПАК: "Ріпак озимий"}[код]
    вікна = []
    for р in М.матриця()["genetics_and_dates"]:
        ід = (р.get("ID") or "")
        if not ід.startswith("DT") or р.get("Культура") != назва:
            continue
        в = р.get("sowing_window") or {}
        вікна.append({
            "rule_id": ід,
            "crop": код,
            "window_text": р.get("Маршрут / вікно"),
            "rule_text": р.get("Правило"),
            "do_not": р.get("Чого не робити"),
            "rule_status": р.get("Статус"),
            "provenance": р.get("Походження"),
            "from": в.get("from"),
            "to": в.get("to"),
            "state": в.get("state"),
            "why_no_dates": (None if в.get("state") == "EXTRACTED"
                             else в.get("why")),
            "windows_are_not_averaged_into_one": True,
        })
    return вікна


def дата_у_вікнах(культура, дата):
    """Чи записана дата сівби лежить у кожному НАЗВАНОМУ вікні.

    Віддає список по вікнах, а не один присуд: `PR02` забороняє
    усереднювати різні придатні інтервали, а три вікна ріпаку —
    допустиме, дорадче й локальне — це три різні твердження.
    """
    out = []
    for в in вікна_сівби(культура):
        if в["state"] != "EXTRACTED":
            out.append(dict(в, verdict="WINDOW_HAS_NO_MACHINE_READABLE_DATES",
                            recorded_date=дата))
            continue
        якщо = М._місяць_день(дата)
        if якщо is None:
            out.append(dict(в, verdict="NO_RECORDED_SOWING_DATE",
                            recorded_date=дата))
            continue
        низ, верх = в["from"], в["to"]
        всередині = (not (низ and якщо < (низ[0], низ[1]))
                     and not (верх and якщо > (верх[0], верх[1])))
        out.append(dict(
            в, recorded_date=дата,
            verdict=("RECORDED_DATE_IS_INSIDE_THIS_WINDOW" if всередині
                     else "RECORDED_DATE_IS_OUTSIDE_THIS_WINDOW"),
            is_inside=всередині))
    return out


def _смуга_після_поправок(рядок, код, умови):
    """Межі рядка після чинних поправок `G7`/`G8`/`G9` · із журналом.

    Поправки кладуться на КОЖЕН край окремо: для смуги `[a, b]` чесна
    скоригована смуга — це `a` з мінімальним коефіцієнтом і `b` з
    максимальним. Журнал у обох викликах однаковий, бо залежить від
    умов поля, а не від величини бази, тому лишається один.
    """
    низ, верх = _чис(рядок.get("rate_from")), _чис(рядок.get("rate_to"))
    вже = рядок.get("included_mechanisms") or ()
    п_низ = М.застосувати_поправки(низ, код, умови or {}, вже)
    п_верх = М.застосувати_поправки(верх, код, умови or {}, вже)
    журнал = п_низ if низ is not None else п_верх
    return {
        "row_from": низ,
        "row_to": верх,
        "adjusted_from": (п_низ.get("adjusted_from")
                          if п_низ.get("adjusted_from") is not None else низ),
        "adjusted_to": (п_верх.get("adjusted_to")
                        if п_верх.get("adjusted_to") is not None else верх),
        "adjustments_applied": журнал.get("applied"),
        "adjustment_log": журнал.get("log"),
        "mechanisms_already_in_the_base": журнал.get(
            "mechanisms_already_in_the_base"),
        "soil_resource_adjustments_are_mutually_exclusive": True,
        "no_adjustment_is_applied_on_an_already_adjusted_base": True,
        "a_percent_of_seed_rate_is_not_a_percent_of_yield": True,
        "why_percent_is_not_yield": (
            "D26 · поправка у відсотках до НАСІННЯ не є відсотком урожаю; "
            "ΔY потребує окремої кривої, якої ця книга не дає"),
    }


def _напрям(норма, низ, верх):
    if низ is not None and норма < низ:
        return НИЖЧЕ
    if верх is not None and норма > верх:
        return ВИЩЕ
    return ВСЕРЕДИНІ


def _присуд_за_роллю(роль, норма, низ, верх):
    """`(присуд, край, чому)` з огляду на роль інтервалу."""
    if низ is None and верх is None:
        return NEMA(БЕЗ_МЕЖ, "рядок не оголошує числової межі")
    if роль in РОЛІ_ТОЧКИ:
        return (НЕ_ОЦІНЮВАНА, None,
                "рядок книги дає ТОЧКУ з роллю %s, а не смугу. Точка не "
                "є твердою межею: джерело не оголошувало нічого "
                "забороненим довкола неї, тому напрям від точки "
                "повідомляється, але недобором не називається" % роль,
                ТОЧКА_НЕ_МЕЖА)
    if роль == РОЛЬ_ВЕРХ:
        край = верх if верх is not None else низ
        if норма > край:
            return (ВИЩЕ_ДОВІДКИ, край,
                    "рядок оголошений ВЕРХНЬОЮ межею, і записана норма її "
                    "перевищує", None)
        return (ПРИДАТНА, None,
                "рядок оголошений ВЕРХНЬОЮ межею, і записана норма її не "
                "перевищує. Нижнього боку цей рядок не обмежує, тому "
                "«занадто мало» з нього не виводиться", None)
    if роль == РОЛЬ_НИЗ:
        край = низ if низ is not None else верх
        if норма < край:
            return (НИЖЧЕ_ДОВІДКИ, край,
                    "рядок оголошений НИЖНЬОЮ межею, і записана норма її "
                    "не досягає", None)
        return (ПРИДАТНА, None,
                "рядок оголошений НИЖНЬОЮ межею, і записана норма її "
                "досягає. Верхнього боку цей рядок не обмежує", None)
    # РОЛЬ_СМУГА та будь-яка інша смугова роль.
    if низ is not None and норма < низ:
        return (НИЖЧЕ_ДОВІДКИ, низ,
                "записана норма НИЖЧЕ смуги рядка книги для цих умов",
                None)
    if верх is not None and норма > верх:
        return (ВИЩЕ_ДОВІДКИ, верх,
                "записана норма ВИЩЕ смуги рядка книги для цих умов",
                None)
    return (ПРИДАТНА, None,
            "записана норма лежить УСЕРЕДИНІ смуги рядка книги для цих "
            "умов. Жодної величини тут не називається, і це НЕ нуль "
            "ефекту: придатна норма просто не дає підстав назвати суму",
            None)


def NEMA(стан, чому):
    return (НЕ_ОЦІНЮВАНА, None, чому, стан)


def присуд(культура, норма, факти, умови=None):
    """Присуд книги про записану норму · напрям, без ΔY і без гривні.

    `факти` — те, що читає `матриця.оцінити_рядок`: `recorded_basis`,
    `cec`, `organic_matter`, `row_spacing_cm`, `genotype`, та інше.
    `умови` — названі факти для поправок: `cec`, `organic_matter`,
    `weather_limiting`, `establishment_risk_defensible`.
    """
    підбір = М.підібрати(культура, факти)
    базове = {
        "module_version": ВЕРСІЯ,
        "authority": М.версія(),
        "is_the_single_rate_authority_for_this_crop": True,
        "the_older_expert_library_does_not_decide_rate_here": True,
        "why_single_authority": (
            "дві довідки норми на одну культуру — це дві правди про те "
            "саме число. Книга керує нормою кукурудзи на зерно й озимого "
            "ріпаку; стара бібліотека лишається бібліотекою доказів про "
            "ФОРМУ відгуку, але довідкою норми цих культур не є"),
        "matrix_selection": підбір,
        "recorded_rate": норма,
        "recorded_basis": факти.get("recorded_basis"),
        "produces_no_delta_y": True,
        "produces_no_money": True,
        "nothing_was_averaged": True,
        "no_rate_is_inferred_from_the_equipment_list": True,
        "why_not_from_equipment": (
            "міжряддя беруться лише із ЗАПИСУ операції. Наявність сівалки "
            "в переліку техніки господарства не є доказом, що саме нею "
            "сіяли саме це поле"),
    }
    if підбір["state"] == М.НЕ_КЕРОВАНА:
        return dict(базове, suitability=НЕ_ОЦІНЮВАНА,
                    state=М.НЕ_КЕРОВАНА,
                    is_the_single_rate_authority_for_this_crop=False,
                    why_this_verdict=підбір["why"])
    if норма is None:
        return dict(базове, suitability=НЕ_ОЦІНЮВАНА, state="NO_RECORDED_RATE",
                    why_this_verdict="записаної норми немає, і вигадувати "
                                     "її на місце відсутньої не можна")
    if підбір["state"] == М.БЕЗ_СМУГИ:
        # Придатні рядки є, але кожен книга оголошує орієнтовною точкою,
        # що НЕ є межею. Напрям від них видимий у `applicable`, присуду
        # немає, і це НЕ нуль.
        return dict(
            базове, suitability=НЕ_ОЦІНЮВАНА, state=М.БЕЗ_СМУГИ,
            why_this_verdict=підбір["why"],
            rows_that_decline_to_be_a_limit=підбір[
                "rows_that_decline_to_be_a_limit"],
            no_limit_was_invented_from_a_point=True,
            what_would_unblock_it=[
                "рядок книги зі смугою, чиї умови це поле-сезон "
                "виконує — наприклад записане міжряддя сівби, якого "
                "господарство не веде",
            ])
    if підбір["state"] == М.ЛИШЕ_УМОВНІ:
        # ЖОДЕН РЯДОК НЕ ВІДХИЛЕНИЙ, І ЖОДЕН НЕ ПІДТВЕРДЖЕНИЙ.
        #
        # Це НЕ те саме, що «немає придатних»: тут книга має рядки, чиї
        # умови цьому полю не суперечать — просто кожному бракує
        # названого факту. Присуду немає, смуги немає, нуля немає. Зате
        # є точний перелік того, ЧОГО бракує, і саме він показує
        # Власникові, який запис закриє покриття.
        return dict(
            базове, suitability=НЕ_ОЦІНЮВАНА, state=М.ЛИШЕ_УМОВНІ,
            why_this_verdict=підбір["why"],
            conditional_scenarios=підбір["conditional_scenarios"],
            what_is_unknown_blocks_these_rows=підбір[
                "what_is_unknown_blocks_these_rows"],
            no_conditional_scenario_became_a_verdict=True,
            a_conditional_scenario_is_not_a_reference_band=True,
            what_would_unblock_it=sorted(
                підбір["what_is_unknown_blocks_these_rows"]))
    if підбір["state"] in (М.БАЗИС_НЕ_ТОЙ, М.БЕЗ_ПРИДАТНИХ):
        return dict(
            базове, suitability=НЕ_ОЦІНЮВАНА, state=підбір["state"],
            why_this_verdict=підбір["why"],
            rows_sharing_the_recorded_basis=підбір[
                "rows_sharing_the_recorded_basis"],
            rejection_counts=підбір["rejection_counts"],
            no_basis_is_silently_equated_with_another=True,
            why_bases_are_not_equated=(
                "схожі насінини, посіяні насінини й рослини на збиранні — "
                "три різні виміряні речі. Господарство не записує ні "
                "схожості, ні польового встановлення, тому перевідного "
                "правила між ними немає, і покласти одне на смугу іншого "
                "означало б тихо прирівняти стояння до посіву"))
    if підбір["state"] == М.КОНФЛІКТ:
        return dict(базове, suitability=НЕ_ОЦІНЮВАНА, state=М.КОНФЛІКТ,
                    why_this_verdict=підбір["why_conflict"],
                    conflicting_rows=підбір["conflicting_rows"],
                    no_tie_breaker_was_invented=True)

    рядок = підбір["selected"]
    if рядок is None:
        # ЗАПОБІЖНИК, А НЕ ВІТКА ЛОГІКИ. Кожен стан без обраного рядка
        # обробляється вище й названий. Якщо матриця колись повернула
        # новий стан без `selected`, продукт мусить сказати це словом,
        # а не впасти на `None["rate_from"]` — саме так і впало, коли
        # з'явився стан умовних сценаріїв.
        return dict(базове, suitability=НЕ_ОЦІНЮВАНА,
                    state=підбір["state"],
                    why_this_verdict=(підбір.get("why")
                                      or підбір.get("why_conflict")),
                    no_row_was_selected_and_none_was_invented=True)
    код = підбір["crop_code"]
    смуга = _смуга_після_поправок(
        {"rate_from": рядок["rate_from"], "rate_to": рядок["rate_to"],
         "included_mechanisms": рядок["included_mechanisms"]}, код, умови)
    низ, верх = смуга["adjusted_from"], смуга["adjusted_to"]
    вердикт, край, чому, стан = _присуд_за_роллю(
        рядок["range_role"], float(норма), низ, верх)
    return dict(
        базове,
        suitability=вердикт,
        state=стан or "WORKBOOK_VERDICT",
        rule_id=рядок["rule_id"],
        row_basis=рядок["basis"],
        row_basis_original=рядок["basis_original"],
        range_role=рядок["range_role"],
        range_role_original=рядок["range_role_original"],
        rule_status=рядок["rule_status"],
        evidence_strength=рядок["evidence_strength"],
        source_ids=рядок["source_ids"],
        origin_row=рядок["origin_row"],
        a_point_is_not_a_hard_limit=рядок["a_point_is_not_a_hard_limit"],
        reference_band=смуга,
        nearest_edge=край,
        direction=_напрям(float(норма), низ, верх),
        why_this_verdict=чому,
        stage_named_by_the_row=рядок["sowing_date_class"],
        unit_is_never_converted=True,
        priority_rule=підбір["priority_rule"],
    )


# ── ЧУТЛИВІСТЬ ПРИСУДУ ДО УМОВ · §10, БЕЗ ДОВІЛЬНИХ ВАГ ─────────────────
#
# ЩО ЦЕ Є. Простежуваний аналіз чутливості КОНТРАСТУ, а не відсотки
# Шеплі. Для фіксованої записаної норми й фіксованих інших фактів
# змінюється ОДИН механізм цілою узгодженою альтернативою, і
# повідомляється, як від цього змінився присуд і смуга книги.
#
# ЖОДЕН РАНГ НЕ Є ЧАСТКОЮ ВРОЖАЮ. Тут немає ні `ΔY`, ні гривні, ні
# множника: зміна присуду — це зміна ПРИДАТНОСТІ, а не тонн. Ознака,
# якої книга не оцінює, лишається `NOT_EVALUATED`, а не нулем.
#
# МЕХАНІЗМИ, НЕРОЗДІЛЮВАНІ В КНИЗІ, ЛИШАЮТЬСЯ ЗГРУПОВАНИМИ. Погодний
# клас `W09` — один механізм із трьома станами, а не три незалежні
# ознаки; саме тому він тут один рядок із переліком станів.
МЕХАНІЗМИ_ЧУТЛИВОСТІ = (
    ("WEATHER_CLASS_W09", "weather_class", ("A", "B", "C")),
    ("SOWING_WINDOW", "sowing_date", None),
    ("ROW_SPACING", "row_spacing_cm", None),
    ("GENOTYPE_FAO", "genotype_characteristics", None),
)


def чутливість_умов(культура, норма, факти, умови=None, альтернативи=None):
    """Як присуд книги реагує на ПІДТРИМАНУ зміну одного механізму.

    `альтернативи` — `{вимір: [значення, …]}`. Беруться лише ті
    значення, які книга справді розрізняє; вигадувати альтернативу
    тут нікому не дозволено, тому за відсутності переліку вимір
    лишається `NOT_EVALUATED`.
    """
    альтернативи = альтернативи or {}
    базовий = присуд(культура, норма, факти, умови)
    рядки = []
    for мех, вимір, вбудовані in МЕХАНІЗМИ_ЧУТЛИВОСТІ:
        свої = альтернативи.get(вимір)
        if свої is None:
            свої = вбудовані
        if not свої:
            рядки.append({
                "mechanism": мех,
                "dimension": вимір,
                "state": "NOT_EVALUATED",
                "why": "підтриманих парних альтернатив для цього виміру "
                       "немає, тому його важливість НЕ ВСТАНОВЛЕНА. Це не "
                       "нульова агрономічна важливість",
            })
            continue
        варіанти = []
        for значення in свої:
            свої_факти = dict(факти, **{вимір: значення})
            п = присуд(культура, норма, свої_факти, умови)
            смуга = п.get("reference_band") or {}
            варіанти.append({
                "value": значення,
                "suitability": п.get("suitability"),
                "state": п.get("state"),
                "rule_id": п.get("rule_id"),
                "band_from": смуга.get("adjusted_from"),
                "band_to": смуга.get("adjusted_to"),
            })
        присуди = {в["suitability"] for в in варіанти}
        смуги = {(в["band_from"], в["band_to"]) for в in варіанти}
        рядки.append({
            "mechanism": мех,
            "dimension": вимір,
            "state": "EVALUATED",
            "variants": варіанти,
            "verdict_changes_with_this_mechanism": len(присуди) > 1,
            "band_changes_with_this_mechanism": len(смуги) > 1,
            "distinct_verdicts": sorted(x for x in присуди if x),
            "the_whole_consistent_alternative_was_substituted": True,
            "no_weight_and_no_multiplier_was_applied": True,
        })
    рухають = [р["mechanism"] for р in рядки
               if р.get("verdict_changes_with_this_mechanism")]
    return {
        "module_version": ВЕРСІЯ,
        "baseline_suitability": базовий.get("suitability"),
        "baseline_state": базовий.get("state"),
        "mechanisms": рядки,
        "mechanisms_that_move_the_verdict": рухають,
        "rank_is_over_evaluated_contrasts_only": True,
        "ties_and_unstable_ranks_are_allowed": True,
        "no_rank_is_multiplied_by_delta_y_or_uah": True,
        "no_rank_is_a_share_of_the_yield_gap": True,
        "a_mechanism_the_workbook_does_not_judge_is_not_evaluated_not_zero":
            True,
        "inseparable_mechanisms_stay_grouped": True,
        "why_grouped": (
            "погодний клас W09 — ОДИН механізм із трьома станами, а не три "
            "незалежні ознаки. Малювати для них три окремі відсотки "
            "означало б розділити те, чого книга не розділяє"),
        "this_block_creates_no_delta_y_and_no_money": True,
        "why_no_money": (
            "зміна присуду — це зміна ПРИДАТНОСТІ, а не тонн. D26: "
            "відсоток норми не є відсотком урожаю"),
        "full_shapley_or_sobol_is_not_a_closing_gate": True,
    }
