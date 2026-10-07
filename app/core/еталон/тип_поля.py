# -*- coding: utf-8 -*-
"""Тип поля: той, що показується зараз, і той, що безпечний для цілі.

ОДИН МЕТОД, ДВА КОНТЕКСТИ ОЦІНКИ. Це не друга онтологія типу поля: сітка
2×2 `СВ · ВН · НН · СН`, спосіб рахувати рівень і стабільність і спосіб
проводити межу беруться з `app/core/фактор_поля` — звідти, де вони вже живуть
єдиним визначенням (`groups.ГРУПИ`, `спільне.індекс_поля`,
`спільне.межа_навпіл`, `спільне.група_з_двох`). Тут лишається тільки те, чого
там не було: **оцінка того самого методу з вилученим цільовим
спостереженням**.

    A · current_field_type
        для звичайного показу стану поля.

    B · field_type_for_reference(поле, сезон)
        лише для побудови історичного еталона конкретного цільового сезону.

ПРАВИЛО `DEC-030` / §9.4, яке тут реалізоване буквально:

    TYPE(F, Y)   MUST NOT use   yield(F, Y)

Цільовий рядок вилучається ПОВНІСТЮ — і зі власної історії поля `F`, і зі
знаменників «середнє по культурі-року», через які врожай `F` інакше просочився
б у межі класифікації чужими полями. Після вилучення мусить лишитись
**щонайменше три придатні завершені роки історії врожайності**; інакше
`FIELD TYPE = NOT ESTABLISHED`. Правило трьох років не послаблюється.

`NOT ESTABLISHED` не виключає поле з розрахунку: воно йде ухваленим шляхом
`DIRECT_SIMILARITY_REFERENCE` із нижчою довірою (§9.4). Рішення про це
ухвалює рушій, а не цей модуль.

Чого тут немає: операційної історії, лабораторії, захисту. Тип поля їх не
вимагає — він стоїть на історичній поведінці врожайності (`DEC-030`).
"""
import statistics as st

from app.core.фактор_поля import groups as ГР
from app.core.фактор_поля import спільне as СП

ВЕРСІЯ_МЕТОДУ = "field-type/target-safe/1.0.0"

# Мінімум історії для встановлення типу — рішення Власника, не параметр
# калібрування. Його не можна послабити профілем.
МІНІМУМ_РОКІВ = 3

# ── ЗАКРИТИЙ ІСТОРИЧНИЙ УНІВЕРСУМ ───────────────────────────────────────────
# R1. У продукті не може бути двох типів поля. Чинний тип рахується на
# ЗАКРИТОМУ історичному універсумі, який закінчується останнім повним
# сезоном (`спільне.ОСТАННІЙ_ПОВНИЙ_РІК`). Завершені рядки поточного,
# ще неповного сезону є ЦІЛЯМИ оцінки, але тихо перекласифіковувати
# матрицю типів господарства вони не мають права, доки сезон не закритий
# цілком.
#
# Це не другий виробник типу і не підгін лічильників: межа взята звідти ж,
# звідки її бере чинний виробник `groups.когорта`.
МЕЖА_УНІВЕРСУМУ = СП.ОСТАННІЙ_ПОВНИЙ_РІК

ВСТАНОВЛЕНО = "ESTABLISHED"
НЕ_ВСТАНОВЛЕНО = "NOT_ESTABLISHED"

# Чому тип не встановлено. Слова різні, бо стани різні.
МАЛО_ІСТОРІЇ = "FEWER_THAN_THREE_ELIGIBLE_COMPLETED_YIELD_YEARS"
НЕМАЄ_РЯДКІВ = "NO_ELIGIBLE_COMPLETED_YIELD_HISTORY"
ПОЗА_КОГОРТОЮ = "FIELD_OUTSIDE_CLASSIFICATION_COHORT"


class Тип:
    """Результат класифікації одного поля в одному контексті оцінки."""

    __slots__ = ("canonical_field_id", "code", "status", "reason", "seasons",
                 "level_index", "variability_cv", "level_class",
                 "stability_class", "boundaries", "cohort_size",
                 "excluded_observation", "method_version", "inputs")

    def __init__(self, canonical_field_id, code, status, reason, seasons,
                 level_index, variability_cv, level_class, stability_class,
                 boundaries, cohort_size, excluded_observation, inputs):
        self.canonical_field_id = canonical_field_id
        self.code = code
        self.status = status
        self.reason = reason
        self.seasons = seasons
        self.level_index = level_index
        self.variability_cv = variability_cv
        self.level_class = level_class
        self.stability_class = stability_class
        self.boundaries = boundaries
        self.cohort_size = cohort_size
        self.excluded_observation = excluded_observation
        self.method_version = ВЕРСІЯ_МЕТОДУ
        self.inputs = inputs

    @property
    def встановлений(self):
        return self.status == ВСТАНОВЛЕНО

    def як_словник(self):
        return {
            "canonical_field_id": self.canonical_field_id,
            "field_type": self.code,
            "field_type_name": ГР.НАЗВА.get(self.code) if self.code else None,
            "field_type_status": self.status,
            "field_type_reason": self.reason,
            "field_type_inputs": self.inputs,
            "field_type_method_version": self.method_version,
            "eligible_completed_yield_years": self.seasons,
            "level_index": self.level_index,
            "variability_cv": self.variability_cv,
            "cohort_size": self.cohort_size,
            "classification_boundaries": self.boundaries,
            "excluded_observation": self.excluded_observation,
        }


def _середні_культури_року(рядки):
    """`{(культура, рік): середня врожайність}` — знаменник індексу.

    Те саме визначення, що в носії даних: врожай поля проти середнього по
    господарству тієї самої культури того самого року.
    """
    суми, лічба = {}, {}
    for р in рядки:
        ключ = (р["crop"], р["season"])
        суми[ключ] = суми.get(ключ, 0.0) + р["yield_c_ha"]
        лічба[ключ] = лічба.get(ключ, 0) + 1
    return {к: суми[к] / лічба[к] for к in суми}


def _по_полях(рядки):
    """`{поле: [індекс, …]}` на завершених рядках, переданих сюди."""
    середні = _середні_культури_року(рядки)
    по_полю = {}
    for р in рядки:
        знаменник = середні.get((р["crop"], р["season"]))
        if not знаменник:
            continue
        по_полю.setdefault(р["field"], []).append(р["yield_c_ha"] / знаменник)
    return по_полю


def _характер(індекси):
    """Рівень (геометричне середнє) і мінливість (CV) ряду індексів.

    Обидва числа — за чинним визначенням звіту: рівень геометричний
    (`спільне.індекс_поля`), CV арифметичний, як в `groups.когорта`.
    """
    if len(індекси) < 2:
        return (СП.індекс_поля(індекси), None)
    return (СП.індекс_поля(індекси),
            st.stdev(індекси) / st.mean(індекси))


def класифікувати(рядки, виключити=None, межа_універсуму=None):
    """Завершені рядки врожайності → `{поле: Тип}` для всього господарства.

    `рядки` — список `{"field", "crop", "season", "yield_c_ha"}` зі статусом
    «завершений результат». `виключити` — множина `(поле, сезон)`, яку треба
    вилучити ПОВНІСТЮ: і з власної історії поля, і зі знаменників культури-року.

    Межі рівня й стабільності рахуються на когорті полів із
    `МІНІМУМ_РОКІВ` і більше придатних завершених років — тим самим методом
    середини між сусідніми спостереженнями, що на екранах 1 і 2.
    """
    виключити = set(виключити or ())
    межа = МЕЖА_УНІВЕРСУМУ if межа_універсуму is None else межа_універсуму
    придатні = [р for р in рядки
                if (р["field"], р["season"]) not in виключити
                and (межа is None or р["season"] <= межа)]
    по_полю = _по_полях(придатні)
    характер = {поле: _характер(значення) for поле, значення in по_полю.items()}
    когорта = {поле: характер[поле] for поле, значення in по_полю.items()
               if len(значення) >= МІНІМУМ_РОКІВ
               and характер[поле][0] is not None
               and характер[поле][1] is not None}

    межі = None
    if len(когорта) >= 2:
        i1 = СП.межа_навпіл([в[0] for в in когорта.values()])
        c1 = СП.межа_навпіл([в[1] for в in когорта.values()])
        межі = {"level_split": i1, "variability_split": c1,
                "method": "midpoint between adjacent observations"}

    вихід = {}
    for поле, значення in по_полю.items():
        рівень, cv = характер[поле]
        n = len(значення)
        вхід = {"eligible_completed_seasons": n,
                "source": "completed yield history only",
                "requires_operations_history": False,
                "requires_soil_lab": False}
        if поле not in когорта or межі is None:
            причина = (НЕМАЄ_РЯДКІВ if n == 0 else
                       МАЛО_ІСТОРІЇ if n < МІНІМУМ_РОКІВ else ПОЗА_КОГОРТОЮ)
            вихід[поле] = Тип(поле, None, НЕ_ВСТАНОВЛЕНО, причина, n, рівень,
                              cv, None, None, межі, len(когорта), None, вхід)
            continue
        рів = СП.група_з_двох(рівень, межі["level_split"])
        stab = СП.група_з_двох(cv, межі["variability_split"])
        вихід[поле] = Тип(поле, ГР.група(stab, рів), ВСТАНОВЛЕНО, None, n,
                          рівень, cv, рів, stab, межі, len(когорта), None, вхід)
    return вихід


def поточні(рядки, межа_універсуму=None):
    """`current_field_type` для кожного поля з історією. Нічого не вилучаємо.

    Універсум закритий: рядки сезону, що ще триває, у класифікацію не йдуть.
    """
    return класифікувати(рядки, межа_універсуму=межа_універсуму)


def для_еталона(рядки, поле, сезон, кеш=None, межа_універсуму=None):
    """`field_type_for_reference(target_season)` — тип, безпечний для цілі.

    Цільове спостереження `(поле, сезон)` вилучається повністю. Якщо після
    вилучення придатних завершених років менше трьох — `NOT ESTABLISHED`, і
    правило трьох років від цього не послаблюється.

    `кеш` ключується саме ПАРОЮ `(поле, сезон)`, а не одним сезоном:
    вилучення зміщує межі класифікації для всього господарства, тому для
    різних цільових полів того самого сезону когорта різна.
    """
    ключ = (поле, сезон)
    if кеш is not None and ключ in кеш:
        усі = кеш[ключ]
    else:
        усі = класифікувати(рядки, виключити={ключ},
                            межа_універсуму=межа_універсуму)
        if кеш is not None:
            кеш[ключ] = усі
    т = усі.get(поле)
    if т is None:
        т = Тип(поле, None, НЕ_ВСТАНОВЛЕНО, НЕМАЄ_РЯДКІВ, 0, None, None, None,
                None, None, 0, None,
                {"eligible_completed_seasons": 0,
                 "source": "completed yield history only",
                 "requires_operations_history": False,
                 "requires_soil_lab": False})
    т.excluded_observation = {"canonical_field_id": поле, "season": сезон,
                              "rule": "TYPE(F, Y) MUST NOT use yield(F, Y)"}
    return т, усі


def склад(типи):
    """Скільки полів у кожному типі й скільки без типу. Без ідентичностей."""
    розклад = {код: 0 for код in ГР.ПОРЯДОК}
    без = 0
    for т in типи.values():
        if т.встановлений:
            розклад[т.code] += 1
        else:
            без += 1
    # Порожні групи лишаються порожніми: штучних груп не створюємо, і
    # «матриця мусить мати чотири заповнені клітинки» — не наше правило.
    return {"matrix": "СВ · ВН · НН · СН",
            "closed_historical_universe_last_season": МЕЖА_УНІВЕРСУМУ,
            "by_type": розклад,
            "filled_groups": sum(1 for n in розклад.values() if n),
            "type_not_established": без,
            "minimum_history_years": МІНІМУМ_РОКІВ,
            "method_version": ВЕРСІЯ_МЕТОДУ}


def перевірити_відтворення(рядки, еталонні_коди):
    """Чи збігається цей модуль із чинним продуктовим виробником типу.

    `еталонні_коди` — `{canonical_field_id: код}` із `groups.когорта`. Це
    звірка «один метод, не два»: розходження не виправляється мовчки, воно
    повертається списком причин.
    """
    наші = поточні(рядки)
    спільні = set(наші) & set(еталонні_коди)
    розбіжності = []
    for поле in sorted(спільні):
        наш = наші[поле].code
        їх = еталонні_коди[поле]
        if (наш or None) != (їх or None):
            розбіжності.append({"masked_field": None, "engine": наш,
                                "legacy_producer": їх,
                                "eligible_completed_seasons":
                                    наші[поле].seasons})
    return {
        "engine_typed_fields": sum(1 for т in наші.values() if т.встановлений),
        "legacy_typed_fields": sum(1 for к in еталонні_коди.values() if к),
        "compared_fields": len(спільні),
        "code_mismatches": len(розбіжності),
        "mismatch_detail": розбіжності,
        "only_in_engine": len(set(наші) - set(еталонні_коди)),
        "only_in_legacy": len(set(еталонні_коди) - set(наші)),
    }
