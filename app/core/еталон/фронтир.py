# -*- coding: utf-8 -*-
"""Емпіричний локальний peer-фронтир — ПЕРВИННИЙ канонічний верхній рівень.

ЧОМУ ЦЕЙ МОДУЛЬ ІСНУЄ. До R4 канонічним верхнім числом був зважений умовний
квантиль `q`, калібрований на зерні `господарство × культура`. Математично він
поводиться добре, але відповідає не на те питання, яке ставить Власник.
Питання звучить так:

    який урожай ЦЬОГО ПОЛЯ, ЦІЄЇ КУЛЬТУРИ, у ФАКТИЧНИХ УМОВАХ ЦЬОГО СЕЗОНУ
    вже БУВ ПОКАЗАНИЙ порівнянними частинами ЦЬОГО САМОГО ГОСПОДАРСТВА?

Відповідь на нього мусить спиратись на показане, а не на рівень розподілу.
Тому первинним стає РОБУСТНИЙ ЕМПІРИЧНИЙ ВЕРХНІЙ PEER-ФРОНТИР, а `q`
лишається челенджером і fallback-ом (§7 R4).

ЩО САМЕ РАХУЄТЬСЯ. Окремі придатні peer-ПОЛЯ сортуються за СПОСТЕРЕЖЕНИМ
урожаєм цільового сезону. Далі:

    top3_center            медіана трьох найвищих
    top5_center            медіана пʼяти найвищих (коли peer-полів ≥ 5)
    leave_max_top3_center  найвище прибрано, медіана наступних трьох
    observed_peer_max      видимий доказ — КАНОНІЧНИМ САМ ПО СОБІ НЕ БУВАЄ

Канонічний центр — `top3_center`. Один щасливий максимум центру не визначає:
саме для цього центр є медіаною трьох, а `leave_max_top3_center` показує, що
лишиться, якщо найвищого peer-поля не було б узагалі.

ЧИСЛО «ТРИ» — РЕАЛІЗАЦІЙНИЙ ВИБІР, не біологічний закон і не константа
Власника. Воно версійоване (`ВЕРСІЯ_МЕТОДУ`) і звітоване в кожному записі.

ДІАПАЗОН замість довірчого інтервалу. Ніякої нової статистики тут не
вигадується. Беруться центри, які дають ПІДТРИМАНІ побудови компаратора й
підтримані способи взяти верх, і діапазон — це просто їхні мінімум і
максимум. Він інспектовний: кожен центр видно окремо разом із тим, звідки він.
"""
import statistics as st

from app.core.еталон import тип_поля as ТП

ВЕРСІЯ_МЕТОДУ = "empirical-local-peer-frontier/1.0.0-r4"
КАНОНІЧНИЙ_КЛАС = "REALISTIC_LOCALLY_DEMONSTRATED_UPPER_WORKING_LEVEL"

# ── СКІЛЬКИ PEER-ПОЛІВ ПОТРІБНО ─────────────────────────────────────────────
# Реалізаційні операційні числа. Вони названі вголос, версійовані й
# звітовані; Власник їх не ухвалював і вони не є біологічним правилом.
МІНІМУМ_ДЛЯ_ЦЕНТРУ = 3      # щоб `top3_center` узагалі існував
МІНІМУМ_ДЛЯ_ГРОШЕЙ = 5      # щоб існували ОБИДВА тести — top3 і top5

# Імена центрів.
ТОП3 = "top3_center"
ТОП5 = "top5_center"
БЕЗ_МАКСИМУМУ = "leave_max_top3_center"
МАКСИМУМ = "observed_peer_max"
ЦЕНТРИ = (ТОП3, ТОП5, БЕЗ_МАКСИМУМУ)
КАНОНІЧНИЙ_ЦЕНТР = ТОП3

# ── ФІЗИЧНА ПОРІВНЯННІСТЬ (§4) ──────────────────────────────────────────────
# Поведінковий тип — КОНТЕКСТ порівняння, а не доведення однакової фізичної
# спроможності. Тому порівнянність називається окремо й трьома словами.
ФІЗИЧНО = "PHYSICALLY_SUPPORTED"
ПОВЕДІНКОВО = "BEHAVIOURALLY_SUPPORTED"
СЛАБКИЙ_КОНТЕКСТ = "WEAK_CONTEXT_ONLY"
ПОРІВНЯННІСТЬ = (ФІЗИЧНО, ПОВЕДІНКОВО, СЛАБКИЙ_КОНТЕКСТ)

# Скільки структурного / повільного доказу мусить назбиратись у пулі, щоб
# порівняння називалось ФІЗИЧНО підтриманим. Одиниця — «peer-поле з повним
# структурним описом». Реалізаційний параметр.
ФІЗИЧНИЙ_ДОКАЗ = 1.0

# ── СТАНИ ───────────────────────────────────────────────────────────────────
ВСТАНОВЛЕНО = "EMPIRICAL_FRONTIER_ESTABLISHED"
МАЛО_PEER = "FEWER_THAN_THREE_QUALIFYING_PEER_FIELDS"
НЕМАЄ_ПУЛУ = "NO_SAME_SEASON_QUALIFYING_PEER_POOL"
НЕСТАБІЛЬНИЙ_КОМПАРАТОР = "COMPARATOR_MEMBERSHIP_UNSTABLE"
СТАБІЛЬНИЙ_КОМПАРАТОР = "COMPARATOR_MEMBERSHIP_STABLE"
КОМПАРАТОР_НЕ_ПЕРЕВІРЕНИЙ = "COMPARATOR_SENSITIVITY_NOT_AVAILABLE"


def _медіана_верхівки(значення, скільки):
    """Медіана `скільки` найвищих значень. `None`, якщо їх бракує."""
    if len(значення) < скільки:
        return None
    верхівка = sorted(значення, reverse=True)[:скільки]
    return st.median(верхівка)


def центри(значення):
    """Усі емпіричні центри одного набору спостережених peer-урожаїв.

    `observed_peer_max` повертається теж — але як ВИДИМИЙ ДОКАЗ. Канонічним
    центром він не стає ніколи: саме залежність від одного щасливого
    максимуму R4 і прибирає.
    """
    впорядковані = sorted(значення, reverse=True)
    без_максимуму = впорядковані[1:]
    return {
        ТОП3: _медіана_верхівки(впорядковані, 3),
        ТОП5: _медіана_верхівки(впорядковані, 5),
        БЕЗ_МАКСИМУМУ: _медіана_верхівки(без_максимуму, 3),
        МАКСИМУМ: (впорядковані[0] if впорядковані else None),
        "qualifying_peer_fields": len(впорядковані),
        "observed_peer_yields_c_ha": [round(в, 4) for в in впорядковані],
    }


def поля_пулу(пул):
    """Пул рядків → `{поле: спостережений урожай цільового сезону}`.

    Поля РОЗРІЗНЯЮТЬСЯ: одне поле — один голос, скільки б рядків воно не
    дало. Якщо рядків кілька, береться їхнє середнє; множити вагу поля на
    кількість його рядків означало б дати йому більше голосу без більшого
    доказу.
    """
    за_полем = {}
    for п in пул:
        за_полем.setdefault(п["row"]["field"], []).append(п["value_c_ha"])
    return {поле: sum(в) / len(в) for поле, в in за_полем.items()}


def порівнянність(пул, опора, крок, кроки_схожості, тип_цілі,
                  кроки_того_самого_типу=()):
    """Клас фізичної порівнянності пулу (§4).

    Однаковий поведінковий тип НЕ означає однакової фізичної спроможності.
    Тому клас визначає ДОКАЗ, а не мітка типу:

        A · структурний доказ набрано         → PHYSICALLY_SUPPORTED
        B · тип є, структурного доказу мало   → BEHAVIOURALLY_SUPPORTED
        C · ні типу, ні структурного доказу   → WEAK_CONTEXT_ONLY
    """
    структурний = (опора or {}).get("structural_evidence_mass") or 0.0
    якщо_схожість = крок in кроки_схожості
    # Поведінковий контекст тримається на ТОМУ САМОМУ типі. Крок іншого
    # типу, крок низького доказу й міжсезонне приведення його не дають:
    # там порівняння спирається на культуру, сезон і ротацію, і називати це
    # «та сама спроможність» означало б видати слабкий контекст за доказ.
    той_самий_тип = bool(тип_цілі) and крок in кроки_того_самого_типу
    if структурний >= ФІЗИЧНИЙ_ДОКАЗ:
        клас = ФІЗИЧНО
    elif той_самий_тип:
        клас = ПОВЕДІНКОВО
    else:
        клас = СЛАБКИЙ_КОНТЕКСТ
    return {
        "comparability_class": клас,
        "structural_evidence_mass": round(структурний, 4),
        "structural_evidence_required_for_physical": ФІЗИЧНИЙ_ДОКАЗ,
        "behavioural_type_available": bool(тип_цілі),
        "same_behavioural_type_pool": той_самий_тип,
        "similarity_step": якщо_схожість,
        "behavioural_type_means_physical_equivalence": False,
        "step": крок,
    }


def побудова(пул, опора, крок, мітка_побудови):
    """Емпіричні центри однієї ПОБУДОВИ КОМПАРАТОРА."""
    урожаї = поля_пулу(пул)
    вихід = центри(list(урожаї.values()))
    вихід["construction"] = мітка_побудови
    вихід["step"] = крок
    вихід["established"] = (вихід[ТОП3] is not None
                            and вихід["qualifying_peer_fields"]
                            >= МІНІМУМ_ДЛЯ_ЦЕНТРУ)
    вихід["peer_fields"] = sorted(урожаї)
    вихід["support"] = опора
    return вихід


def стабільність_складу(канон, челенджер, факт_ц_га=None):
    """Чи переживає ВИСНОВОК розумну іншу побудову компаратора (§3).

    Відсоткового порога тут немає навмисно, і вигадувати його не можна.
    Питання ставиться не «наскільки різні склади», а «чи той самий висновок»:
    якщо поле недобрало проти показаного верху в ОБОХ побудовах — висновок
    переживає; якщо в одній недобір є, а в іншій немає — склад компаратора
    нестабільний, і до грошей такий рядок не йде.
    """
    a = set(канон.get("peer_fields") or ())
    b = set((челенджер or {}).get("peer_fields") or ())
    спільне = {"canonical_peer_fields": len(a),
               "challenger_peer_fields": len(b),
               "fields_only_in_canonical": len(a - b) if челенджер else None,
               "fields_only_in_challenger": len(b - a) if челенджер else None,
               "shared_peer_fields": len(a & b) if челенджер else None,
               "percentage_threshold_used": None}
    if not челенджер or not челенджер.get("established"):
        return {**спільне, "state": КОМПАРАТОР_НЕ_ПЕРЕВІРЕНИЙ,
                "conclusion_survives_both_constructions": False,
                "canonical_conclusion": None, "challenger_conclusion": None}
    якщо_канон = канон.get(КАНОНІЧНИЙ_ЦЕНТР)
    якщо_челенджер = челенджер.get(КАНОНІЧНИЙ_ЦЕНТР)
    if факт_ц_га is None or якщо_канон is None or якщо_челенджер is None:
        return {**спільне, "state": КОМПАРАТОР_НЕ_ПЕРЕВІРЕНИЙ,
                "conclusion_survives_both_constructions": False,
                "canonical_conclusion": None, "challenger_conclusion": None}
    під_каноном = факт_ц_га < якщо_канон
    під_челенджером = факт_ц_га < якщо_челенджер
    однаково = під_каноном == під_челенджером
    return {**спільне,
            "state": СТАБІЛЬНИЙ_КОМПАРАТОР if однаково
                     else НЕСТАБІЛЬНИЙ_КОМПАРАТОР,
            "canonical_conclusion": ("UNDERPERFORMANCE" if під_каноном
                                     else "NO_UNDERPERFORMANCE"),
            "challenger_conclusion": ("UNDERPERFORMANCE" if під_челенджером
                                      else "NO_UNDERPERFORMANCE"),
            # «Переживає» означає саме додатний недобір в ОБОХ побудовах.
            "conclusion_survives_both_constructions": bool(
                під_каноном and під_челенджером)}


def діапазон(побудови):
    """Емпіричний діапазон порівняння: MIN і MAX підтриманих центрів (§6).

    Це НЕ довірчий інтервал і не ймовірність. Це перелік чисел, які дають
    законні способи взяти той самий верх, і межі того переліку.
    """
    усі = []
    за_іменем = {}
    for п in побудови:
        if not п or not п.get("established"):
            continue
        for імʼя in ЦЕНТРИ:
            значення = п.get(імʼя)
            if значення is None:
                continue
            усі.append(значення)
            за_іменем["%s · %s" % (п["construction"], імʼя)] = round(значення, 4)
    if not усі:
        return None
    return {
        "name": "EMPIRICAL_COMPARISON_RANGE",
        "is_statistical_confidence_interval": False,
        "kind": "range over supported empirical centres",
        "low_c_ha": round(min(усі), 4),
        "high_c_ha": round(max(усі), 4),
        "width_c_ha": round(max(усі) - min(усі), 4),
        "centres_c_ha": за_іменем,
        "centres_counted": len(усі),
    }


def зведення(канон, челенджер, порівнянність_, факт_ц_га=None):
    """Повний емпіричний блок однієї цілі."""
    # Діапазон має сенс лише навколо КАНОНІЧНОГО центру. Без нього це був би
    # розмах чисел, що не огортає нічого, і читався б як еталон, якого немає.
    межі = (діапазон([канон, челенджер]) if канон.get("established") else None)
    стабільність = стабільність_складу(канон, челенджер, факт_ц_га)
    центральний = канон.get(КАНОНІЧНИЙ_ЦЕНТР) if канон.get("established") else None
    peer_полів = канон.get("qualifying_peer_fields", 0)
    return {
        "method_version": ВЕРСІЯ_МЕТОДУ,
        "reference_class": КАНОНІЧНИЙ_КЛАС,
        "state": (ВСТАНОВЛЕНО if центральний is not None else
                  МАЛО_PEER if peer_полів else НЕМАЄ_ПУЛУ),
        "central_estimator": КАНОНІЧНИЙ_ЦЕНТР,
        "central_c_ha": (round(центральний, 4)
                         if центральний is not None else None),
        "minimum_peer_fields_for_centre": МІНІМУМ_ДЛЯ_ЦЕНТРУ,
        "minimum_peer_fields_for_money": МІНІМУМ_ДЛЯ_ГРОШЕЙ,
        "operating_choice_not_biological_law": True,
        "qualifying_peer_fields": peer_полів,
        "sufficient_peers_for_money": peer_полів >= МІНІМУМ_ДЛЯ_ГРОШЕЙ,
        "canonical_construction": канон,
        "challenger_construction": челенджер,
        "comparator_membership": стабільність,
        "comparability": порівнянність_,
        "empirical_range": межі,
        "single_maximum_is_canonical": False,
    }


def позначки_побудов():
    """Імена двох побудов компаратора — одним місцем для звітів і тестів."""
    return {"canonical": ТП.СЕЗОННО_ВИКЛЮЧЕНИЙ, "challenger": ТП.ПОПАРНИЙ}


def специфікація():
    return {
        "method_version": ВЕРСІЯ_МЕТОДУ,
        "reference_class": КАНОНІЧНИЙ_КЛАС,
        "primary": "robust empirical local peer frontier over distinct "
                   "qualifying same-season peer fields",
        "central_estimator": КАНОНІЧНИЙ_ЦЕНТР,
        "estimators_exposed": list(ЦЕНТРИ) + [МАКСИМУМ],
        "single_maximum_is_canonical": False,
        "estimators_averaged": False,
        "minimum_peer_fields_for_centre": МІНІМУМ_ДЛЯ_ЦЕНТРУ,
        "minimum_peer_fields_for_money": МІНІМУМ_ДЛЯ_ГРОШЕЙ,
        "thresholds_are_versioned_operating_choices": True,
        "comparator_constructions": позначки_побудов(),
        "comparability_classes": list(ПОРІВНЯННІСТЬ),
        "weak_context_can_be_money_ready": False,
        "empirical_range_is_confidence_interval": False,
        "own_history_multiplies_canonical_reference": False,
    }
