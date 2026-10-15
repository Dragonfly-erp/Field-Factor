# -*- coding: utf-8 -*-
"""Якір модельованої М1000 · із `seed_defaults.json` методичного пакета.

Приймання Власника, пункт 4, і §4 повного промпту: М1000 дозволено
МОДЕЛЮВАТИ з джерелом, діапазоном і чутливістю. Значення тут не
вигадуються: вони копіюються з підготовленого файла пакета PR #71.

`D18` НЕ скасовується. Фактичний канал лишається UNKNOWN без виміряної
МТН партії; модельований якір відчиняє лише ОКРЕМИЙ умовний сценарій.
"""
import collections, json, pathlib, subprocess

КОРІНЬ = pathlib.Path("/home/user/Field-Factor")
типові = json.loads(subprocess.run(
    ["git", "show",
     "pr71:docs/product/implementation/d1-method/2026-10-12.3/seed_defaults.json"],
    cwd=КОРІНЬ, capture_output=True, text=True, check=True).stdout)

# Яка модель норми якої групи культур чекає на якір.
МОДЕЛІ = {
    "winter_wheat": "xm.winter_wheat.rate_response.v1",
    "soybean": "xm.soybean.rate_response.v1",
    "pea": "xm.field_pea.rate_response.v1",
    "winter_rye": "xm.winter_rye.rate_response.v1",
    "buckwheat": "xm.buckwheat.rate_response.v1",
}

шлях = КОРІНЬ / "app/core/напрями/params/global_crop_response_evidence_v1.json"
реєстр = json.loads(шлях.read_text(encoding="utf-8"),
                    object_pairs_hook=collections.OrderedDict)
за_ід = {з.get("evidence_id"): з for з in реєстр["records"]}
звіт = []

for група, ід in МОДЕЛІ.items():
    тип = (типові["defaults"] or {}).get(група)
    запис = за_ід.get(ід)
    if not тип or not запис:
        звіт.append((ід, "НЕМАЄ", None, None, None))
        continue
    п = (запис["expert_model"].get("derived_rate_conversion")
         or collections.OrderedDict())
    низ, верх = тип["sensitivity_g"]
    п["state"] = "MODELLED_THOUSAND_SEED_WEIGHT_ANCHOR_FROM_THE_PACKAGE"
    п["why"] = (
        "§4 повного промпту дозволяє МОДЕЛЮВАТИ М1000 з джерелом, "
        "діапазоном і чутливістю. Значення взяті з `seed_defaults.json` "
        "пакета PR #71 як є; це НЕ вимір партії й не середнє популяції")
    # ── ЗВІРЕНИЙ ЯКІР НЕ ПЕРЕЗАПИСУЄТЬСЯ ТИПОВИМ ─────────────────────
    #
    # МОЯ ВЛАСНА РЕГРЕСІЯ, знайдена тестами. Перша редакція цього
    # скрипта затирала ВЖЕ ЗВІРЕНИЙ якір значенням пакета: пшениця мала
    # Teagasc 40-55 г із `primary_source_read: true`, прочитаний
    # 2026-10-11, а я поставив замість нього типове 35-50 г із
    # `OWNER_EXAMPLE_SELECTED`. Замінити прочитане первинне джерело
    # менш звіреним — це втрата, а не доробка.
    #
    # Тому: де звірений якір є, він ЛИШАЄТЬСЯ, а значення пакета стоїть
    # поруч НАЗВАНОЮ альтернативою. Де якоря не було — типове стає
    # якорем. Різниця між двома смугами не згладжується.
    наявний = п.get("thousand_seed_weight") or {}
    пакетне = collections.OrderedDict([
        ("central_g", тип["central_g"]),
        ("assumed_low_g", низ),
        ("assumed_high_g", верх),
        ("unit", "GRAMS_PER_THOUSAND_SEEDS"),
        ("role", типові["default_role"]),
        ("basis", тип["basis"]),
        ("source_url", тип["source_url"]),
        ("source_file", "2026-10-12.3/seed_defaults.json"),
        ("is_a_measured_lot_tsw", False),
        ("is_an_estimated_population_mean", False),
        ("a_confirmed_lot_value_replaces_this_assumption", True),
        ("central_is_a_pointer_inside_the_interval_not_an_answer", True),
    ])
    if наявний.get("assumed_low_g") is not None:
        # Наявний якір лишається чинним. Пакетний — видимою альтернативою.
        п["thousand_seed_weight"] = collections.OrderedDict(
            list(наявний.items()) + [
                ("role", наявний.get("role") or типові["default_role"]),
                ("central_g", наявний.get("central_g")),
                ("is_a_measured_lot_tsw", False),
                ("is_an_estimated_population_mean", False),
                ("a_confirmed_lot_value_replaces_this_assumption", True),
                ("central_is_a_pointer_inside_the_interval_not_an_answer",
                 True),
                ("kept_because_it_was_already_verified", True),
                ("package_alternative", пакетне),
                ("why_the_package_value_did_not_replace_it",
                 "наявний якір прочитаний із первинного джерела "
                 "(`primary_source_read: %s`). Замінити прочитане "
                 "первинне джерело типовим значенням пакета означало б "
                 "втратити звірку, а не додати доказ. Обидві смуги "
                 "стоять видимими, і різниця між ними не згладжена"
                 % наявний.get("primary_source_read")),
            ])
    else:
        п["thousand_seed_weight"] = пакетне
    # ── БАЗИС ЦІЛІ · ВЛАСНИЙ БАЗИС МОДЕЛІ, НЕ ІНШИЙ ──────────────────
    #
    # ЗНАЙДЕНИЙ ДЕФЕКТ. Пшеничний запис оголошував цілю
    # `ESTABLISHED_PLANTS_PER_SQ_M` і МНОЖИВ похідну кількість на частку
    # приживання 0,6-0,85. Отриманий інтервал — ВСТАНОВЛЕНІ РОСЛИНИ, а
    # порівнювався він з опорою в ПОСІЯНИХ насінинах. Це рівно та
    # невідповідність базисів, яку §4 забороняє: «Фізичні, схожі, PLS та
    # встановлені рослини не тотожні».
    #
    # Сценарій рахує те, що оголошує формула §4: ПОСІЯНІ насінини з
    # маси. Частка приживання лишається ОГОЛОШЕНОЮ як окремий крок до
    # іншого базису, але в множення не входить.
    модель_базис = запис["expert_model"].get("rate_basis")
    друге = п.get("second_assumption_required") or {}
    потрібне_друге = друге.get("what") in ("GERMINATION_AND_PURITY_FRACTION",)
    п["target_basis"] = модель_базис
    п["why_the_target_is_the_models_own_basis"] = (
        "порівнювати похідну кількість можна лише з опорою В ТОМУ САМОМУ "
        "базисі. Інакше в порівняння заходить інша виміряна річ")
    if друге and not потрібне_друге:
        п["second_assumption_required"] = None
        п["reaching_a_different_basis_would_additionally_need"] = dict(
            друге, is_declared_but_not_applied=True,
            why_not_applied=(
                "ця частка веде до ІНШОГО базису (встановлені рослини), "
                "а модель оголошена в посіяних насінинах. Помножити на "
                "неї означало б порівняти встановлені рослини з опорою "
                "посіяних — і це той самий тихий знак рівності між "
                "базисами, який D19 забороняє"))
    п["count_basis"] = типові["count_basis"]
    п["germination_is_not_assumed_for_sown_count"] = типові[
        "germination_is_not_assumed_for_sown_count"]
    п["mass_basis_assumption"] = типові["mass_basis_assumption"]
    п["rate_record_semantics"] = типові["rate_record_semantics"]
    п["formula"] = "seeds/ha = kg/ha × 1 000 000 / TSW[g]"
    п["d18_is_not_cancelled_by_this_anchor"] = (
        "фактичний канал лишається UNKNOWN без виміряної МТН партії. Цей "
        "якір відчиняє ОКРЕМИЙ умовний сценарій, і підстановка "
        "припущення не робить М1000 виміряною")
    п["germination_is_never_multiplied_twice"] = True
    запис["expert_model"]["derived_rate_conversion"] = п
    звіт.append((ід, "ЯКІР", тип["central_g"], низ, верх))

шлях.write_text(json.dumps(реєстр, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8")
print("%-38s %-6s %-8s %s" % ("МОДЕЛЬ", "СТАН", "ЦЕНТР", "СМУГА"))
for ід, стан, ц, н, в in звіт:
    print("%-38s %-6s %-8s %s" % (ід, стан, ц, "%s-%s" % (н, в) if н else "—"))
