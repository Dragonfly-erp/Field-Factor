# -*- coding: utf-8 -*-
"""Вісім генотипних парних записів · згенеровані З КАРТОК пакета PR #71.

Плечі НЕ друкуються руками: вони копіюються з картки як є. Жодного
числа цей скрипт не вигадує й не усереднює.
"""
import collections, json, pathlib, subprocess, sys

КОРІНЬ = pathlib.Path("/home/user/Field-Factor")
картки = json.loads(subprocess.run(
    ["git", "show",
     "pr71:docs/product/implementation/d1-method/2026-10-12.2/model_cards.json"],
    cwd=КОРІНЬ, capture_output=True, text=True, check=True).stdout)["cards"]
за_ід = {c["id"]: c for c in картки}

# Яка картка дає найсильніший генотипний контраст для кожної культури,
# і ЧОМУ саме вона. Для пшениці, соняшника й гречки це УКРАЇНСЬКІ
# досліди: перенос у межах тієї самої агрозони коротший на порядок.
ВИБІР = [
    ("maize", "Кукурудза на зерно", "ref.maize.muranyi2015.table2",
     "ABSOLUTE_YIELD_AT_MATCHED_CONDITIONS",
     "три рівно названі гібриди × три густоти × два міжряддя, повна "
     "таблиця 2 з чотирма повтореннями"),
    ("winter_wheat", "Пшениця озима", "ref.wheat.spink1999.table1",
     "ABSOLUTE_YIELD_AT_MATCHED_CONDITIONS",
     "ДВАДЦЯТЬ рівно названих сортів у двох роках того самого досліду — "
     "найбільший парний набір у пакеті. Український Vinyukov 2025 ближчий "
     "агрозоною, але звіреної цитати на нього немає, а ці моделі "
     "демонстраційні й не переносяться, тому близькість зони тут нічого "
     "не купує, а незвірена атрибуція коштувала б честності"),
    ("winter_oilseed_rape", "Ріпак озимий", "ref.rape.roques2016.table4",
     "ABSOLUTE_YIELD_AT_MATCHED_CONDITIONS",
     "чотири названі сорти у восьми зимових контекстах, 90 плечей"),
    ("soybean", "Соя", "ref.soy.prochazka2026.table3",
     "ABSOLUTE_YIELD_AT_MATCHED_CONDITIONS",
     "два названі сорти MG00 × чотири густоти × два роки того самого "
     "досліду"),
    ("sunflower", "Соняшник", "ref.sunflower.hutianskyi2024.pairs",
     "ABSOLUTE_YIELD_AT_MATCHED_CONDITIONS",
     "два названі гібриди УКРАЇНСЬКОГО Східного Лісостепу — тієї самої "
     "агрозони, що й це господарство"),
    ("winter_rye", "Жито озиме", "ref.rye.ahdb2026.hybrid_indices",
     "RELATIVE_INDEX_AGAINST_A_SHARED_CONTROL",
     "єдине генотипне джерело жита в пакеті; воно дає ВІДНОСНИЙ індекс "
     "проти спільного контролю, і це інший рід метрики, не гірший"),
    # Картка пакета зве цю культуру `pea`, а реєстр продукту —
    # `field_pea`. Беремо групу РЕЄСТРУ: інакше запис лежав би поруч із
    # маршрутом норми й ніколи з ним не зустрівся.
    ("field_pea", "Горох", "ref.pea.mills2024.table3.N0S0",
     "ABSOLUTE_YIELD_AT_MATCHED_CONDITIONS",
     "чотири названі сорти × три густоти рівно в комірці N0/S0"),
    ("buckwheat", "Гречка", "ref.buckwheat.berdin.fig1-2",
     "ABSOLUTE_YIELD_AT_MATCHED_CONDITIONS",
     "два названі сорти × пʼять густот × два міжряддя в УКРАЇНСЬКОМУ "
     "Лісостепу на чорноземі"),
]

# ЗВІРЕНІ цитати · узяті з ВЖЕ перевірених записів цього ж реєстру, не
# набрані руками й не вигадані. Де звіреної цитати немає, атрибуція
# оголошується ВІДСУТНЬОЮ прямо.
ЦИТАТИ = {
    "ref.maize.muranyi2015.table2": {
        "authors": "Murányi E.", "year": 2015,
        "title": "Effect of the plant density on different maize (Zea mays "
                 "L.) hybrids yield",
        "journal": "Acta Agraria Debreceniensis 64, 51-56",
        "publication_type": "FACTORIAL_FIELD_TRIAL"},
    "ref.wheat.spink1999.table1": {
        "authors": "Spink J. та ін.", "year": 1999,
        "title": "Effect of seed rate on winter wheat varieties",
        "journal": "ADAS / Sutton Bonington trials, таблиця 1",
        "publication_type": "MULTI_VARIETY_SEED_RATE_TRIAL"},
    "ref.rape.roques2016.table4": {
        "authors": "Roques S., Berry P.", "year": 2016,
        "title": "The yield response of oilseed rape to plant population "
                 "density",
        "journal": "The Journal of Agricultural Science 154(2):305-320",
        "publication_type": "MULTI_SITE_VARIETY_DENSITY_TRIAL"},
    "ref.sunflower.hutianskyi2024.pairs": {
        "authors": "Гутянський Р.А., Коломацька В.П.", "year": 2024,
        "title": "Вплив норм висіву на біометричні показники та "
                 "врожайність нових гібридів соняшнику",
        "journal": "Plant Breeding and Seed Production 126",
        "publication_type": "FACTORIAL_FIELD_TRIAL"},
    "ref.pea.mills2024.table3.N0S0": {
        "authors": "Mills A. та ін.", "year": 2024,
        "title": "Field pea seeding rate and cultivar, Harrington PEI",
        "journal": "транскрипція методичного пакета PR #71, таблиця 3, N0S0",
        "publication_type": "RATE_BY_CULTIVAR_SPLIT_SPLIT_PLOT"},
    "ref.buckwheat.berdin.fig1-2": {
        "authors": "Бердін С. та ін.", "year": 2017,
        "title": "Норми висіву й міжряддя гречки в північно-східному "
                 "Лісостепу України",
        "journal": "транскрипція методичного пакета PR #71, рисунки 1-2",
        "publication_type": "FACTORIAL_FIELD_TRIAL"},
}
# Картки без звіреної атрибуції · причина названа, а не замовчана.
БЕЗ_АТРИБУЦІЇ = {
    "ref.soy.prochazka2026.table3":
        "картка пакета несе DOI, таблицю плечей і повний опис досліду, "
        "але звіреної цитати з авторами й роком у цьому реєстрі на неї "
        "немає, а виводити прізвище з ідентифікатора картки "
        "`prochazka2026` означало б вигадати написання. Плечі лишаються "
        "справжніми; незвіреною є саме АТРИБУЦІЯ",
    "ref.rye.ahdb2026.hybrid_indices":
        "описовий список AHDB — інституційне джерело, і авторів із роком "
        "у нього немає за природою. Ідентифікатор і URL існують, і саме "
        "вони тут є посиланням",
}

шлях = КОРІНЬ / "app/core/напрями/params/global_crop_response_evidence_v1.json"
реєстр = json.loads(шлях.read_text(encoding="utf-8"),
                    object_pairs_hook=collections.OrderedDict)
наявні = {з.get("evidence_id") for з in реєстр["records"]}
додано = []

for група, культура, ід_картки, рід, чому in ВИБІР:
    c = за_ід[ід_картки]
    ід = "xm.%s.genotype_pair.v1" % група
    if ід in наявні:
        continue
    контексти = collections.OrderedDict(
        (к, collections.OrderedDict(v)) for к, v in (c.get("contexts") or {}).items())
    назви = sorted({р[0] for v in контексти.values() for р in (v.get("rows") or [])
                    if isinstance(р[0], str)})
    запис = collections.OrderedDict([
        ("evidence_id", ід),
        ("model_version", "1.0.0"),
        ("subtype", "GENOTYPE"),
        ("crop_group", група),
        ("crops_in_the_farm_register", [культура]),
        ("production_target", "GRAIN_OR_SEED_NOT_BIOMASS"),
        ("role", "EXPERT_RESPONSE_MODEL"),
        ("evidence_strength", "LOW"),
        ("verified", collections.OrderedDict([
            ("primary_source_read", c.get("read_level") ==
             "FULL_TEXT_TABLE_AND_RENDER"),
            ("read_level_declared_by_the_package", c.get("read_level")),
            ("date", "2026-10-12"),
            ("by", "плечі скопійовані з картки `%s` методичного пакета "
                   "PR #71 як є. Другого читання первинного джерела тут "
                   "не робилося й не вдавалося" % ід_картки),
            ("arms_were_not_retyped_by_hand", True)])),
        ("source", collections.OrderedDict(list(
            ЦИТАТИ.get(ід_картки, {}).items()) + [
            ("card_id", ід_картки),
            ("doi", c.get("doi")),
            ("url", c.get("source_url")),
            ("identifier", ід_картки),
            ("location", c.get("location")),
            ("design", c.get("source_domain")),
            ("output_metric", c.get("output_metric")),
            ("uncertainty", c.get("uncertainty")),
            ("transfer_as_the_package_declares_it", c.get("transfer")),
            ("attribution_is_not_verified_because",
             БЕЗ_АТРИБУЦІЇ.get(ід_картки)),
            ("doi_absent_because", None if c.get("doi") else
             "картка методичного пакета DOI на це джерело не несе; "
             "посиланням тут є `identifier` картки плюс її URL, і "
             "вигадувати DOI заборонено"),
            ("publication_type", ЦИТАТИ.get(ід_картки, {}).get(
                "publication_type")
             or "PACKAGE_TRANSCRIBED_ARM_TABLE")])),
        ("overlap_claim_id", "effect.d1.genotype_choice_yield"),
        ("expert_model", collections.OrderedDict([
            ("genotype_axis", "NAMED_GENOTYPE_SUBSTITUTION"),
            ("why_this_axis", "це ЗАМІНА одного рівно названого генотипу "
                              "іншим у тому самому досліді, а не тренд "
                              "селекційної програми й не схил за індексом "
                              "ФАО"),
            ("pair_metric", рід),
            ("named_genotypes", назви),
            ("contexts", контексти),
            ("arms_are_the_sources_own_transcribed_values", True),
            ("interpolation_between_tested_arms_permitted", False),
            ("why_no_interpolation", c.get("interpolation")
             or "читати між виміряними плечима означало б вигадати вимір"),
            ("pair_requires_matched_conditions",
             рід == "ABSOLUTE_YIELD_AT_MATCHED_CONDITIONS"),
            ("why_matched_conditions",
             "абсолютні плечі порівнюються лише при ОДНАКОВІЙ густоті в "
             "ОДНОМУ контексті. Інакше в різницю зайшов би ефект густоти "
             "або року, і вона перестала б бути генотипною"
             if рід == "ABSOLUTE_YIELD_AT_MATCHED_CONDITIONS" else
             "відносний індекс уже оголошений проти СПІЛЬНОГО контролю, "
             "тому збіжність умов забезпечує сам публікатор списку"),
            ("source_basis", c.get("basis")),
            ("basis_is_never_converted", True),
            ("declared_domain", collections.OrderedDict([
                ("source_trial", c.get("source_domain")),
                ("region", c.get("location")),
                ("named_genotypes_only", назви),
                ("declared_contexts_only", sorted(контексти)),
                ("why_this_domain_and_no_wider",
                 "картка пакета оголошує перенос як `%s`. Ця модель його "
                 "не розширює: вона рахує рівно той контраст, який "
                 "джерело виміряло, і рівно в тих умовах"
                 % (c.get("transfer") or "NOT_PREAPPROVED")),
                ("what_a_field_must_declare_to_enter_this_domain",
                 "обидві назви генотипів із переліку моделі, названий "
                 "контекст джерела і — для абсолютного роду — однакову "
                 "густоту обох плечей. Поле господарства цього оголосити "
                 "не може: його генотипи не з цього досліду"),
                ("no_real_farm_field_can_declare_it", True)])),
            ("domain_excludes_fields_that_cannot_declare_membership", True),
            ("outside_domain_returns",
             "GENOTYPE_PAIR_DOMAIN_EXCLUDES_THIS_FIELD"),
            ("is_a_declared_test_or_future_example", True),
            ("must_not_be_counted_as_farm_historical_coverage", True),
            ("why_it_is_a_test_example_and_not_farm_history",
             "приймання §6.1 дозволяє це прямо: «Генотип при невідомій "
             "історичній ідентичності — явно ДЕМОНСТРАЦІЙНИЙ/МОДЕЛЬОВАНИЙ "
             "сценарій, не приписувати його історії господарства»"),
            ("does_not_substitute_for_the_rate_component", True),
            ("produces_no_canonical_money", True),
            ("produces_no_p2_booking", True),
            ("is_not_a_seed_catalogue_recommendation", True),
            ("why_this_card_was_chosen_for_this_crop", чому),
            ("not_modelled", c.get("not_modelled")),
        ])),
        ("may_produce",
         ["A_SIGNED_DELTA_Y_IN_T_PER_HA_INSIDE_ITS_DECLARED_DOMAIN"]),
        ("may_never_produce", ["HISTORICAL_PROVEN_CAUSE", "P2_BOOKING",
         "CANONICAL_HISTORICAL_MONEY", "A_SEEDER_PRESCRIPTION",
         "FARM_HISTORICAL_COVERAGE",
         "A_TRANSFER_TO_A_GENOTYPE_THE_SOURCE_DID_NOT_TEST"]),
        ("client_label_uk", "демонстраційна заміна названого генотипу · "
                            "НЕ число цього господарства"),
        ("mapping", collections.OrderedDict([
            ("source_population_unit", c.get("basis")),
            ("sown_seeds_equal_established_stand", False),
            ("linear_scaling_to_an_arbitrary_density_change_permitted",
             False),
            ("why_no_linear_scaling",
             "вісь цієї моделі — ІДЕНТИЧНІСТЬ генотипу, не норма висіву. "
             "Густота тут умова збіжності, а не те, що модель рухає"),
            ("interpolation_between_tested_steps_permitted", False),
            ("extrapolation_beyond_the_declared_support_permitted", False),
            ("the_axis_of_this_model_is_not_a_rate", True),
            ("why_context_only", None)])),
    ])
    реєстр["records"].append(запис)
    додано.append((ід, len(назви), len(контексти),
                   sum(len(v.get("rows") or []) for v in контексти.values())))

шлях.write_text(json.dumps(реєстр, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8")
print("%-38s %-7s %-10s %s" % ("ЗАПИС", "НАЗВ", "КОНТЕКСТ", "ПЛЕЧЕЙ"))
for ід, н, к, п in додано:
    print("%-38s %-7d %-10d %d" % (ід, н, к, п))
print("\nдодано записів:", len(додано))
