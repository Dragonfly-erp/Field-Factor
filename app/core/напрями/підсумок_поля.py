# -*- coding: utf-8 -*-
"""Підсумок пелюстки по ПОЛЮ · відповідь замість сітки.

ЧОМУ ЦЕЙ МОДУЛЬ ІСНУЄ.

    Агроном відкриває поле, щоб дізнатись чотири речі: де втратили, чому
    втратили, скільки це коштує і що зробити. Екран давав сітку на один
    сезон, і ці чотири питання доводилось складати в голові з шести
    сезонів по чотири клітини.

    Тут вони складаються один раз, у ядрі, де це можна перевірити
    тестом, а не в браузері.

ЧОГО ЦЕЙ МОДУЛЬ НЕ РОБИТЬ — і це головне.

    НЕ ДОДАЄ грошей між сезонами. Гривня на гектар за 2022 і за 2024 —
    різні роки, різні ціни, різні культури; їхня сума не є ні втратою,
    ні виграшем, і жодне погоджене правило такої суми не визначає.

    НЕ ОБИРАЄ між чотирма читаннями. `rate_bipolar_2x2` дає чотири
    НЕЗАЛЕЖНІ читання, які за методом не додаються й не зводяться до
    одного. Підсумок перелічує ті, що мають число, кожне під власним
    іменем, і не називає «головного».

    НЕ РАХУЄ нічого нового. Усі числа тут — ті самі, що вже лежать у
    payload; модуль лише переставляє їх і рахує, скількох бракує.
"""
from . import причини as П

СХЕМА = "fieldfactor.petal-field-summary/v1.0"

ІМЕНА_КЛІТИН = {
    "INTERNAL_FARM_EVIDENCE": "досвід господарства",
    "EXTERNAL_LIBRARY_EVIDENCE": "експертна модель",
}
ІМЕНА_ПОЛЮСІВ = {"past": "результат сезону", "future": "можлива зміна"}
# Ті самі чотири назви, що стоять на клітинах D2 в екрані. Один підпис
# на одну річ: інакше підсумок і сітка говорили б про неї по-різному.
ІМЕНА_СІВБИ = {
    "S_local": "минулий сезон · порівняння полів",
    "S_external": "минулий сезон · експертна модель",
    "F_local": "наступний сезон · досвід господарства",
    "F_external": "наступний сезон · експертна модель",
}


def _число(значення):
    return значення if isinstance(значення, (int, float)) else None


def _клітини_норми(напрям):
    """Чотири незалежні читання D1 · кожне під власним іменем."""
    матриця = ((напрям.get("component_assessments") or {})
               .get("rate_bipolar_2x2") or {})
    for полюс in ("past", "future"):
        for походження, c in (матриця.get(полюс) or {}).items():
            if not isinstance(c, dict):
                continue
            yield {
                "cell": "%s/%s" % (полюс.upper(), походження),
                "label": "%s · %s" % (ІМЕНА_ПОЛЮСІВ.get(полюс, полюс),
                                      ІМЕНА_КЛІТИН.get(походження,
                                                       походження)),
                "money_uah_per_ha": _число(c.get("signed_uah_per_ha")),
                "yield_t_ha": _число(c.get("signed_t_ha")),
                "reason": c.get("why_absent"),
            }


def _клітини_сівби(напрям):
    проєкція = ((напрям.get("component_assessments") or {})
                .get("d2_client_projection") or {})
    for імʼя, c in ((проєкція.get("cells") or {})).items():
        if not isinstance(c, dict):
            continue
        причина = (c.get("reason_text") or "").strip() or None
        if not причина:
            блок = c.get("blockers") or []
            причина = блок[0] if блок else None
        yield {
            "cell": імʼя,
            "label": ІМЕНА_СІВБИ.get(імʼя, імʼя),
            "money_uah_per_ha": _число(c.get("value_uah_per_ha")),
            "yield_t_ha": _число(c.get("value_t_ha")),
            "reason": причина,
        }


ЧИТАЧІ = {"hybrid": _клітини_норми, "sowing": _клітини_сівби}


def _сезон(с, ключ):
    напрям = next((н for н in (с.get("directions") or ())
                   if н.get("direction_key") == ключ), None)
    рядок = {
        "season": с.get("season"),
        "crop": с.get("crop"),
        "readings_with_a_number": [],
        "missing_inputs": [],
        "missing_input_labels": [],
        "kinds": [],
    }
    if напрям is None:
        рядок["state"] = "NO_ASSESSMENT_FOR_THIS_SEASON"
        return рядок
    входи, види = [], []
    for к in ЧИТАЧІ[ключ](напрям):
        якщо_число = к["money_uah_per_ha"] is not None or \
            к["yield_t_ha"] is not None
        if якщо_число:
            рядок["readings_with_a_number"].append(
                {"cell": к["cell"], "label": к["label"],
                 "money_uah_per_ha": к["money_uah_per_ha"],
                 "yield_t_ha": к["yield_t_ha"]})
            continue
        вид = П.клас(к["reason"])
        види.append(вид)
        входи.extend(в for в in П.входи(к["reason"]) if в != П.БЕЗ_ІМЕНІ)
    рядок["kinds"] = sorted(set(види))
    рядок["missing_inputs"] = sorted(set(входи))
    рядок["missing_input_labels"] = [П.ВХОДИ.get(в, в)
                                     for в in рядок["missing_inputs"]]
    if рядок["readings_with_a_number"]:
        рядок["state"] = "NUMBER_PRESENT"
    elif види and all(в == П.РЕЗУЛЬТАТ for в in види):
        # Усі читання кажуть «втрат немає». Це ВІДПОВІДЬ, а не прогалина.
        рядок["state"] = "NO_LOSS_FOUND"
    elif рядок["missing_inputs"]:
        рядок["state"] = "BLOCKED_BY_MISSING_INPUT"
    else:
        рядок["state"] = "BLOCKED_BY_METHOD_OR_BASE"
    return рядок


def _речення(ключ, сезони, що_заповнити):
    назва = "Норму висіву" if ключ == "hybrid" else "Строк сівби"
    усього = len(сезони)
    з_числом = sum(1 for с in сезони if с["state"] == "NUMBER_PRESENT")
    без_втрат = sum(1 for с in сезони if с["state"] == "NO_LOSS_FOUND")
    частини = []
    if з_числом:
        частини.append("%s оцінено числом у %d сезонах із %d."
                       % (назва, з_числом, усього))
    if без_втрат:
        частини.append("У %d сезонах втрат не знайдено — практика в межах "
                       "погодженого." % без_втрат)
    if not з_числом and not без_втрат:
        частини.append("%s на цьому полі числом поки не оцінено жодного "
                       "сезону з %d." % (назва, усього))
    if що_заповнити:
        перелік = "; ".join(
            "%s — %s" % (р["label"], ", ".join(str(с) for с in р["seasons"]))
            for р in що_заповнити)
        частини.append("Щоб порахувати решту, заповніть: %s." % перелік)
    else:
        заблоковані = sum(1 for с in сезони
                          if с["state"] == "BLOCKED_BY_METHOD_OR_BASE")
        if заблоковані:
            частини.append("Решту заповненням даних не розблокувати: "
                           "%d сезонів поза межами моделі або без бази "
                           "порівняння." % заблоковані)
    return " ".join(частини)


def підсумок(payload, ключ):
    """Один підсумок пелюстки по всьому полю.

    `payload` — той самий словник екрана 03, що віддає API.
    """
    if ключ not in ЧИТАЧІ:
        return None
    сезони = [_сезон(с, ключ) for с in (payload.get("seasons") or ())]
    по_входу = {}
    for с in сезони:
        for в, підпис in zip(с["missing_inputs"], с["missing_input_labels"]):
            р = по_входу.setdefault(в, {"missing_input": в, "label": підпис,
                                        "seasons": []})
            if с["season"] is not None:
                р["seasons"].append(с["season"])
    що_заповнити = sorted(по_входу.values(),
                          key=lambda р: (-len(р["seasons"]),
                                         р["missing_input"]))
    for р in що_заповнити:
        р["seasons"] = sorted(set(р["seasons"]), reverse=True)
    return {
        "schema": СХЕМА,
        "direction_key": ключ,
        "seasons_total": len(сезони),
        "seasons_with_a_number": sum(1 for с in сезони
                                     if с["state"] == "NUMBER_PRESENT"),
        "seasons_with_no_loss_found": sum(1 for с in сезони
                                          if с["state"] == "NO_LOSS_FOUND"),
        "seasons_blocked_by_missing_input": sum(
            1 for с in сезони if с["state"] == "BLOCKED_BY_MISSING_INPUT"),
        "seasons_blocked_by_method_or_base": sum(
            1 for с in сезони if с["state"] == "BLOCKED_BY_METHOD_OR_BASE"),
        "seasons": сезони,
        "what_to_fill": що_заповнити,
        "sentence": _речення(ключ, сезони, що_заповнити),
        # Три обіцянки, які цей підсумок дає й мусить тримати.
        "no_total_is_computed_across_seasons": True,
        "independent_readings_are_listed_not_summed": True,
        "a_season_without_loss_is_an_answer_not_a_gap": True,
    }
