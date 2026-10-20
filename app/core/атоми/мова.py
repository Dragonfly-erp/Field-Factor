# -*- coding: utf-8 -*-
"""Мова агронома для фраз оцінювачів.

Оцінювачі напрямів пишуть машинний англійський текст (`what`, `caveat`,
`violation_step`, коди причин) — так задумано, і клієнт перекладає коди
словниками. Картки полиць читає агроном, тому тут той самий словник для
фраз, що доходять до інсайтів і «чого бракує». Невідома фраза
повертається як є: краще англійська правда, ніж вигаданий переклад.
"""

ФРАЗИ = {
    # ── гібрид / норма ──────────────────────────────────────────────────
    "crop placed on this field-season": "культура, розміщена на цьому поле-сезоні",
    "observed performance contrast of this crop against its own median on this field":
        "результат культури проти її ж медіани на цьому полі",
    "orientative diagnostic contribution of the recorded hybrid or seeding rate to this season":
        "орієнтовний внесок записаного гібрида або норми висіву в цей сезон",
    "suitability of the recorded seeding rate for the conditions of this field-season":
        "відповідність записаної норми висіву умовам поле-сезону",
    "the hybrid or variety actually sown is documented": "посіяний гібрид або сорт задокументовано",
    "the yield effect of the genotype choice on this field-season":
        "вплив вибору генотипу на врожай цього поле-сезону",
    "the yield effect of the recorded seeding rate on this field-season":
        "вплив записаної норми висіву на врожай цього поле-сезону",
    "this crop on this field over time": "ця культура на цьому полі в часі",
    # ── вапнування ──────────────────────────────────────────────────────
    "applicability of the existing liming model to this field": "застосовність чинної моделі вапнування до цього поля",
    "soil acidity state": "стан кислотності ґрунту",
    "soil reaction measurements of this field": "виміри реакції ґрунту цього поля",
    "temporal validity of this soil protocol for this season": "часова чинність протоколу ґрунту для цього сезону",
    "whether soil reaction limited or helped THIS season": "чи реакція ґрунту обмежувала або допомагала в ЦЬОМУ сезоні",
    "the only protocol is not dated before this season": "єдиний протокол не датований до цього сезону",
    # ── живлення ────────────────────────────────────────────────────────
    "fertiliser actually applied in this field-season": "фактично внесені добрива в цьому поле-сезоні",
    "soil nutrient measurements of this field": "виміри забезпеченості ґрунту елементами",
    "whether soil nutrition limited or helped THIS season": "чи живлення обмежувало або допомагало в ЦЬОМУ сезоні",
    # ── точність ────────────────────────────────────────────────────────
    "material measured heterogeneity between soil zones": "суттєва виміряна неоднорідність між зонами ґрунту",
    "measured spread across soil zones": "виміряний розкид між зонами ґрунту",
    "spatial support available for this field": "просторова опора, доступна для цього поля",
    # ── захист ──────────────────────────────────────────────────────────
    "a protection programme is documented for this season": "програму захисту за сезон задокументовано",
    "active ingredient load of this field-season": "навантаження діючими речовинами в цьому поле-сезоні",
    "field-wide resistance outlook across the recorded years": "прогноз резистентності по полю за записані роки",
    "how much yield the protection programme saved or lost": "скільки врожаю зберегла або втратила програма захисту",
    "modes of action applied in THIS season": "механізми дії, застосовані в ЦЬОМУ сезоні",
    "protection applications recorded for this field-season": "записані обробки захисту в цьому поле-сезоні",
    "quality of the protection record": "якість запису захисту",
    "resistance verdict of the existing pipeline for this field, by mode of action":
        "присуд чинного конвеєра щодо резистентності по полю, за механізмами дії",
    "no scouting record and no efficacy model": "немає запису скаутингу й моделі ефективності",
    # ── ротація ─────────────────────────────────────────────────────────
    "crop sequence of this field": "послідовність культур цього поля",
    "distance back to the previous appearance": "скільки років минуло з попередньої появи культури",
    "unbroken run of the same crop": "безперервний ряд тієї самої культури",
    "a breached rotation rule is a VIOLATION, not a quantified yield loss":
        "порушене правило ротації — це ПОРУШЕННЯ, не кількісна втрата врожаю",
    # ── обробіток ───────────────────────────────────────────────────────
    "actual soil compaction": "фактичне ущільнення ґрунту",
    "frequent inversion tillage across recorded history": "часта оранка з обертанням пласта за записану історію",
    "machinery traffic intensity and load": "інтенсивність і навантаження проходів техніки",
    "tillage operations recorded in this field-season": "записані операції обробітку в цьому поле-сезоні",
    "a frequent practice is a VIOLATION of the tillage rule; it is not a measured compaction and not a quantified loss":
        "часта практика — порушення правила обробітку; це не виміряне ущільнення і не кількісна втрата",
    "no physical measurement": "немає фізичного виміру",
    # ── вода ────────────────────────────────────────────────────────────
    "critical-phase water exposure of this field-season": "водозабезпечення критичної фази цього поле-сезону",
    "no critical-phase water deficit detected": "дефіциту води в критичній фазі не виявлено",
    # ── коди станів, порушень, показників ───────────────────────────────
    "STATE_PRESENT": "порушення виявлено за правилом",
    "STATE_ABSENT": "порушення не виявлено за правилом",
    "STATE_UNKNOWN": "стан не встановлено",
    "STATE_NOT_PRESENT": "стан не виявлено",
    "CRITICAL": "критично",
    "NOT_TESTABLE_REQUIRED_INPUT_MISSING": "не перевірити: бракує обовʼязкового входу",
    "violation.crop_return_interval": "правило повернення культури",
    "violation.consecutive_same_crop": "правило повторного посіву тієї ж культури",
    "indicator.soil_phosphorus": "фосфор у ґрунті",
    "indicator.soil_potassium": "калій у ґрунті",
    "indicator.soil_magnesium": "магній у ґрунті",
    "indicator.soil_sulfur": "сірка в ґрунті",
    "indicator.nitrogen_rate": "норма азоту",
    "indicator.ph_kcl": "pH (KCl)",
    "indicator.crop_return_interval": "інтервал повернення культури",
    "indicator.consecutive_crop_years": "років тієї ж культури поспіль",
    "indicator.crop_water_supply_ratio": "співвідношення водозабезпечення культури",
    "indicator.critical_phase_precipitation": "опади критичної фази",
    # ── причини відсутності числа ───────────────────────────────────────
    "a protocol dated before this season": "протокол, датований до цього сезону",
    "NO_COMPARABLE_LOCAL_CONTRAST_ARMS": "немає зіставних місцевих плечей порівняння",
    "RATE_RESPONSE_INSUFFICIENT_MATCHED_PEER_ARMS": "замало зіставних полів для відгуку норми",
    "AUTHORITY_PROVISIONAL_EFFECT_SIZE_NOT_PERMITTED":
        "авторитет відгуку попередній — окремий історичний ефект не дозволений",
    "LOCKED_CROSSWALK_HAS_NO_CANONICAL_EXPOSURE":
        "залочена відповідність не має канонічної експозиції — ефект не кріпиться",
    "no per-zone yield measurement anywhere in the snapshot": "у знімку немає виміру врожаю по зонах",
    "no measured per-zone yield and no controlled uniform-versus-variable management contrast on this field":
        "немає виміряного врожаю по зонах і контрольованого порівняння рівномірного проти зонального",
    "the applied rate of most events is taken from a product catalogue, sometimes for a neighbouring crop, not weighed in the field":
        "норма більшості обробок узята з каталогу продукту, подекуди для сусідньої культури, а не зважена в полі",
    "no scouting record of actual disease, weed or pest pressure and no published efficacy model":
        "немає скаутингу фактичного тиску хвороб, бурʼянів чи шкідників і опублікованої моделі ефективності",
    "a sourced response model for the CROP CHOICE itself on this field":
        "джерельна модель відгуку для самого ВИБОРУ КУЛЬТУРИ на цьому полі",
    "a weather-controlled or replicated comparison of this crop against an alternative":
        "порівняння з контролем погоди або повтореннями цієї культури проти альтернативи",
    "no measured bulk density or penetration resistance for this field":
        "немає виміряної щільності або опору пенетрометра для цього поля",
    "strict booking conditions": "умови суворої брони",
    "NO_SOURCE_BACKED_RESPONSE_MODEL": "немає моделі відгуку з джерелом",
    "MEASUREMENT_LATER_THAN_THE_TARGET_SEASON": "вимір пізніший за цільовий сезон",
    "REQUIRED_INPUT_NOT_RECORDED": "обовʼязковий вхід не записано",
    "OBSERVED_CONTRAST_IS_NOT_A_CAUSAL_IDENTIFICATION": "спостережений контраст — не причинна ідентифікація",
    "NO_MEASURED_ZONAL_YIELD_RESPONSE": "немає виміряного зонального відгуку врожаю",
    "APPLICATION_RATE_RECONSTRUCTED_FROM_A_CATALOGUE": "норму внесення відновлено з каталогу",
    "NOT_COMPUTED_VALUE_ABSENT": "число не розраховано",
    "DIAGNOSTIC_ONLY": "лише діагностика",
    # ── складові, горизонти, стани клітин D1/D2 ─────────────────────────
    "SEEDING_DENSITY": "норма висіву",
    "GENOTYPE": "гібрид / сорт",
    "MODEL_RANGE_SENSITIVITY": "чутливість діапазону моделі",
    "NEXT_COMPLETED_SEASON_OF_THE_SAME_CROP": "наступний завершений сезон тієї ж культури",
    "COMPUTED_CONDITIONAL_LOW": "умовно розраховано, низька впевненість",
    "NOT_EVALUATED": "не оцінено",
    "LOCAL_CONTEXT_MISMATCH": "умови не зіставні локально",
    "INSUFFICIENT_INDEPENDENT_PEERS": "замало незалежних зіставних полів",
    "NO_CONTRAST_NO_PENALTY": "дата допустима — окремого контрасту немає",
    "NO_REFERENCE_ESTABLISHED": "бази порівняння не встановлено",
    "the response authority is PROVISIONAL and transferred": "авторитет відгуку попередній і перенесений",
}
_ЗА_ПОЧАТКОМ = sorted(((к[:48].lower(), в) for к, в in ФРАЗИ.items() if len(к) > 48), key=lambda x: -len(x[0]))


def укр(текст):
    """Українська фраза для відомого машинного тексту; невідоме — як є."""
    if not isinstance(текст, str):
        return текст
    т = текст.strip()
    if т in ФРАЗИ:
        return ФРАЗИ[т]
    низ = т.lower()
    for початок, переклад in _ЗА_ПОЧАТКОМ:
        if низ.startswith(початок):
            return переклад
    return текст


def укр_рядок(текст):
    """Переклад усередині складеного рядка: коди й фрази замінюються по входженню."""
    if not isinstance(текст, str):
        return текст
    з = текст
    for к, в in sorted(ФРАЗИ.items(), key=lambda x: -len(x[0])):
        if к in з:
            з = з.replace(к, в)
    return з
