# -*- coding: utf-8 -*-
"""Знання Constellation у загальному графі (контракт 25.10, Е3.2; вигляд Г2).

Сусідній дослідницький репозиторій Constellation (`registries/revisions/archive`) тримає версіоновані
записи знань: джерела, твердження, механізми, ознаки культур, шкали, калібрування, гармонізації шкал і
карту активації. Тут вони переносяться в загальну базу консультанта:

* **джерела** вже лежать у довіднику «Джерела» (імпорт джерел, `імпорт_джерел.py`); твердження
  посилаються саме на ці записи — другого переліку джерел немає;
* **механізми** (10) стають записами того самого розділу «Агрономічні механізми», що й 90 механізмів
  реєстру FieldFactor (`кошик.засів_знань`);
* **твердження, ознаки культур, шкали, калібрування, гармонізації, карта активації** — окремі розділи
  групи «Знання».

Усе перенесене стоїть «для рішень — ні»: це дослідні приклади й іноземні дані, а не українська
виробнича істина. Числа калібрувань показуються з позначкою «не валідовано» й у рішення не йдуть.

Програма під час роботи архіву не читає: знімок `params/знання_constellation.json` (лише потрібні поля
останньої версії кожного запису й перелік усіх версій) і переклад `params/знання_переклад.json`
(український текст для екрана, з версією, для якої його зроблено) — версіоновані файли репозиторію.
Повторне перенесення не дублює записів: ключ кожного — його код у Constellation.

Оновлення знімка:
    runtime/python.exe -X utf8 -m app.core.атоми.знання_constellation --constellation <тека репозиторію>
"""

import json
import os
import re
import subprocess

ТЕКА_PARAMS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "params")
ЗНІМОК = os.path.join(ТЕКА_PARAMS, "знання_constellation.json")
ПЕРЕКЛАД = os.path.join(ТЕКА_PARAMS, "знання_переклад.json")
АРХІВ = os.path.join("registries", "revisions", "archive")
ДЖЕРЕЛА_ЗАСІВ = os.path.join(ТЕКА_PARAMS, "джерела_засів.json")

ТИПИ = ("SOURCE", "CLAIM", "MECHANISM", "TRAIT", "SCALE", "CALIBRATION", "HARMONIZATION", "ACTIVATION_MAP")
ДЖЕРЕЛО = "текст:Constellation — дослідницька база знань"
ДЖЕРЕЛО_ЗАПИС = {"назва": "Constellation — дослідницька база знань (механізми, ознаки культур, шкали, калібрування)",
                 "тип": "база знань", "рік": "2026",
                 "примітка": "дослідні приклади й іноземні дані; не українська виробнича істина; для рішень — ні"}
ДЛЯ_РІШЕНЬ = "ні"

# ── перелічення Constellation → українські слова екрана ─────────────────────
ВИД_ТВЕРДЖЕННЯ = {"CLASSIFICATION": "класифікація", "MECHANISM": "механізм", "NEGATIVE_EVIDENCE": "доказ відсутності ефекту",
                  "OTHER": "інше", "THRESHOLD": "поріг", "COEFFICIENT": "коефіцієнт",
                  "UNCERTAINTY_METHOD": "оцінка невизначеності", "PREVALENCE": "поширеність",
                  "FUNCTIONAL_FORM": "форма залежності"}
НАПРЯМ_ЕФЕКТУ = {"NOT_APPLICABLE": "не застосовується", "CONDITIONAL": "залежить від умов", "DECREASE": "зменшує",
                 "INCREASE": "збільшує", "NO_EFFECT": "без ефекту", "UNKNOWN": "невідомо", "NON_MONOTONIC": "немонотонно"}
ЯКІСТЬ = {"HIGH": "висока", "MEDIUM": "середня", "LOW": "низька"}
СТАН_ДОКАЗУ = {"SOURCE_SUPPORTED": "підтверджено джерелом", "HYPOTHESIS": "гіпотеза", "CONTESTED": "оскаржується",
               "MECHANISM_SUPPORTED": "підтверджено механізмом", "LOCALLY_VALIDATED": "перевірено на місці"}
ПЕРЕНОСИМІСТЬ = {"UNCERTAIN": "невизначена", "LIKELY": "імовірна", "UNKNOWN": "невідома", "DIRECT": "пряма"}
ГЕОГРАФІЯ = {
    "BIOLOGICALLY_PLAUSIBLE_METHOD_CONTEXT_DIFFERS": "біологічно правдоподібно; умови досліду інші",
    "SOURCE_CONTEXT_NOT_UKRAINE": "умови джерела — не Україна",
    "REGIONALLY_RELEVANT_BUT_NOT_UA_VALIDATED": "регіонально близько; для України не перевірено",
    "MAJOR_CONTEXT_MISMATCH": "умови суттєво інші", "DIRECTLY_RELEVANT_TO_TARGET_GEOGRAPHY": "прямо стосується України",
    "CANADA_NOT_UKRAINE": "Канада, не Україна", "ENGLAND_NOT_UKRAINE": "Англія, не Україна",
    "SOUTHERN_ITALY_NOT_UKRAINE": "південь Італії, не Україна", "NORWAY_NOT_UKRAINE": "Норвегія, не Україна",
    "ARGENTINA_NOT_UKRAINE": "Аргентина, не Україна", "ITALY_NOT_UKRAINE": "Італія, не Україна",
    "SWITZERLAND_NOT_UKRAINE": "Швейцарія, не Україна"}
ДОСЛІДЖЕННЯ = {
    "SECONDARY_REVIEW_OR_EXTENSION_GUIDANCE": "огляд або настанови дорадчої служби",
    "PRIMARY_LABORATORY_AND_OUTDOOR_STUDY": "первинне дослідження: лабораторія й відкритий ґрунт",
    "PRIMARY_MULTIYEAR_FIELD_STUDY": "первинне багаторічне польове дослідження",
    "PRIMARY_LABORATORY_OUTDOOR_AND_FIELD_STUDIES": "первинні дослідження: лабораторія, відкритий ґрунт і поле",
    "PRIMARY_FIELD_AIR_SAMPLING_PLUS_MECHANISTIC_BACKGROUND": "польовий відбір проб повітря й опис механізму",
    "PRIMARY_FIELD_AIR_SAMPLING": "польовий відбір проб повітря",
    "PRIMARY_THREE_YEAR_FIELD_STUDY": "первинне трирічне польове дослідження",
    "AUTHORITATIVE_PROFILE_PLUS_PRIMARY_GREENHOUSE_STUDIES": "авторитетний довідковий опис і тепличні дослідження",
    "PRIMARY_TWO_YEAR_TWO_SITE_FIELD_STUDY": "дворічне польове дослідження на двох ділянках",
    "PRIMARY_FIELD_STUDY_PLUS_AUTHORITATIVE_PROFILE": "польове дослідження й авторитетний довідковий опис",
    "PRIMARY_FIELD_RESIDUE_STUDY": "польове дослідження решток",
    "PRIMARY_BURIED_SAMPLE_EXPERIMENT": "дослід із закопаними в ґрунт зразками"}
КУЛЬТУРИ = {
    "maize": "кукурудза", "grain maize": "кукурудза на зерно", "corn/maize": "кукурудза",
    "maize stalk substrate": "стебла кукурудзи (субстрат)", "sunflower": "соняшник", "wheat": "пшениця",
    "winter wheat": "озима пшениця", "spring wheat": "ярова пшениця", "spring_wheat": "ярова пшениця",
    "durum wheat": "тверда пшениця", "common wheat": "м'яка пшениця", "wheat residue": "рештки пшениці",
    "winter rapeseed": "озимий ріпак", "rapeseed": "ріпак", "oilseed rape": "ріпак", "canola/oilseed rape": "ріпак",
    "canola": "ріпак (канола)", "soybean": "соя", "barley": "ячмінь", "oats": "овес", "oat precrop": "овес (попередник)",
    "example_cereal": "зернові (умовний приклад)", "field pea": "горох", "lentil": "сочевиця", "faba bean": "кормові боби",
    "chickpea": "нут", "alfalfa": "люцерна", "cruciferous crops": "хрестоцвіті культури", "pulses": "зернобобові",
    "Brassicaceae vegetables": "капустяні овочі", "dry bean": "квасоля", "red clover": "конюшина лучна",
    "clover": "конюшина", "vetch": "вика", "spinach": "шпинат", "red-root pigweed": "щириця загнута",
    "grain sorghum": "сорго зернове", "triticale": "тритикале", "lupin": "люпин"}
СТАН_МЕХАНІЗМУ = {"HYPOTHESIS": "гіпотеза", "MECHANISM_SUPPORTED": "підтверджено механізмом"}
НАПРЯМ_ВИХОДУ = {"INCREASE": "збільшує", "DECREASE": "зменшує", "UNKNOWN": "напрям невідомий"}
# Напрям і розв'язувачі, що беруть механізм, — прив'язка FieldFactor (у Constellation їх немає).
НАПРЯМ_МЕХАНІЗМУ = {
    "MECH-CROP-904": ("сівба", ("сівба_строки", "погода")),
    "MECH-DEN-001": ("гібрид і норма", ("гібрид_норма",)),
    "MECH-EST-001": ("сівба", ("сівба_строки", "гібрид_норма")),
    "MECH-HARV-001": ("погода", ("гібрид_норма", "погода")),
    "MECH-HARV-002": ("захист", ("захист", "погода")),
    "MECH-HARV-003": ("гібрид і норма", ("гібрид_норма", "погода")),
    "MECH-SOIL-001": ("ґрунт", ("сівба_строки", "обробіток")),
    "MECH-SOIL-901": ("живлення", ("живлення", "обробіток")),
    "MECH-SOIL-903": ("живлення", ("живлення",)),
    "MECH-WATER-905": ("обробіток", ("обробіток", "сівба_строки", "погода"))}
ВИД_ОЗНАКИ = {"EVALUATIVE_DIRECTIONAL": "оцінка з напрямом", "PHYSICAL_MEASURED": "фізичний вимір",
              "CATEGORICAL": "категорія", "OPTIMUM_SEEKING": "має оптимум", "IDENTITY": "тотожність",
              "NATIVE_SYSTEM_CODED": "код національної системи"}
ОХОПЛЮЄ = {"seedling_growth_rate": "швидкість росту сходів", "early_canopy_development": "ранній розвиток листкової поверхні",
           "rooting_response": "реакція кореневої системи", "canopy_water_conservation": "збереження води листками"}
РИНОК = {"AT": "Австрія", "US": "США", "DE": "Німеччина", "UA": "Україна", "UK": "Велика Британія", "PL": "Польща"}
ПОЛЯРНІСТЬ = {"HIGH_IS_MORE_OF_TRAIT": "більший бал — більше ознаки", "LOW_IS_MORE_OF_TRAIT": "менший бал — більше ознаки"}
ЯКОРІ = {"EXPLICIT_PER_LEVEL": "описано кожен рівень", "EXPLICIT_PARTIAL": "описано частину рівнів",
         "DIRECTION_ONLY": "лише напрям"}
ПІДСТАВА_ПОЛЯРНОСТІ = {"SOURCE_SAYS": "так каже джерело", "INFERENCE": "висновок із даних джерела"}
НЕ_ОПУБЛІКОВАНО = {"NOT_PUBLISHED": "не опубліковано"}
СПОСІБ = {"LINEAR_ENDPOINT_NORMALIZATION": "лінійне зведення кінців шкали", "SEMANTIC_ANCHOR_TABLE": "таблиця змістових якорів",
          "CATEGORY_TABLE": "таблиця категорій", "NOT_HARMONIZABLE": "не зводиться"}
ПОРІВНЯННІСТЬ = {"EXPERT_HARMONIZED": "зведено експертно", "WITHIN_EXACT_SCALE_ONLY": "лише в межах тієї самої шкали"}
АВТОР_ГАРМОНІЗАЦІЇ = {"AGROPLACE_EXPERT_INTERPRETATION": "експертне тлумачення AgroPlace"}
ЦІЛЬОВА_ШКАЛА = {"AGROPLACE_EXPERT_LEVEL_V1": "експертна п'ятирівнева шкала AgroPlace"}
КАРТА = {"S4_MAIZE_FIELD_FACTOR_TRAIT_ACTIVATION_V1": "Активація ознак гібрида кукурудзи для «Фактора поля»"}
КУЛЬТУРА_КАРТИ = {"ZEA_MAYS": "кукурудза"}
СПОЖИВАЧ_КАРТИ = {"AGROPLACE_WEATHER_S4_HYBRID": "Гібрид і норма · вибір гібрида з погодою"}
СТАН_КАЛІБРУВАННЯ = "кандидат на калібрування · не валідовано · не для виробництва"

_КОД = re.compile(r"^[A-Z0-9_]+$")


# ── знімок архіву ──────────────────────────────────────────────────────────
def _версія(імʼя):
    return tuple(int(х) for х in імʼя.rsplit("@", 1)[1][:-5].split("."))


def _коміт(тека):
    try:
        return subprocess.run(["git", "-C", тека, "rev-parse", "--short", "HEAD"], capture_output=True,
                              text=True, timeout=10).stdout.strip() or None
    except (OSError, subprocess.SubprocessError):
        return None


ПОЛЯ = {
    "CLAIM": ("id", "claim_type", "effect_direction", "evidence_quality", "evidence_status", "local_transferability",
              "geographic_applicability", "study_context", "crop_soil_weather_scope", "normalized_statement",
              "limitations", "input_variables", "output_variable", "source_id", "conflicting_claim_ids",
              "reported_result", "polarity"),
    "MECHANISM": ("id", "name", "description", "family", "status", "inputs", "outputs", "failure_modes", "evidence_refs"),
    "TRAIT": ("id", "canonical_name", "family", "kind", "definition", "higher_means", "native_units",
              "does_not_license", "umbrella_over", "mechanism_refs"),
    "SCALE": ("id", "native_trait_name", "market", "source_owner", "numeric_min", "numeric_max", "numeric_step",
              "polarity", "polarity_assertion_kind", "polarity_evidence", "anchor_strength", "anchors", "protocol",
              "catalogue_edition", "source_refs", "usage_direction", "reanchoring_policy", "reference_population",
              "category_set"),
    "CALIBRATION": ("id", "title", "mechanism_id", "parameters", "scope", "evidence_claim_ids"),
    "HARMONIZATION": ("id", "source_scale_id", "canonical_trait_id", "mapping_method", "comparability_class",
                      "invert_polarity", "rationale", "mapping_table", "forbidden_uses", "known_weaknesses",
                      "semantic_assumptions", "authority", "target_scale"),
    "ACTIVATION_MAP": ("map_id", "crop", "consumer", "activations"),
}


def зібрати(тека):
    """Архів Constellation → знімок: остання версія кожного запису (потрібні поля) і перелік усіх версій."""
    архів = os.path.join(тека, АРХІВ)
    записи, лічби, файлів = {}, {}, 0
    for тип in ТИПИ:
        за_ід = {}
        for імʼя in os.listdir(os.path.join(архів, тип)):
            if not імʼя.endswith(".json"):
                continue
            файлів += 1
            за_ід.setdefault(імʼя.rsplit("@", 1)[0], []).append(імʼя)
        лічби[тип] = len(за_ід)
        if тип == "SOURCE":
            # Самі джерела — у «Джерелах» (імпорт джерел); тут лише культури джерела — для «Тверджень».
            записи[тип] = {}
            for ід, імена in sorted(за_ід.items()):
                with open(os.path.join(архів, тип, max(імена, key=_версія)), encoding="utf-8") as ф:
                    записи[тип][ід] = {"культури": (json.load(ф).get("scope") or {}).get("crops") or []}
            continue
        записи[тип] = {}
        for ід, імена in sorted(за_ід.items()):
            імена.sort(key=_версія)
            with open(os.path.join(архів, тип, імена[-1]), encoding="utf-8") as ф:
                сирий = json.load(ф)
            записи[тип][ід] = {"версії": [".".join(map(str, _версія(і))) for і in імена],
                               "запис": {к: сирий.get(к) for к in ПОЛЯ[тип]}}
    return {"маніфест": {"constellation": {"шлях": АРХІВ.replace(os.sep, "/"), "коміт": _коміт(тека),
                                           "записів": лічби, "файлів_версій": файлів},
                         "german_research": {"стан": "джерела вже в довіднику «Джерела»",
                                             "чому": "German Research дає джерела й схему атома доказу для препаратів; "
                                                     "атом доказу відповідає полям «Тверджень»"},
                         "для_рішень": ДЛЯ_РІШЕНЬ},
            "записи": записи}


def прочитати(шлях=ЗНІМОК, переклад=ПЕРЕКЛАД):
    with open(шлях, encoding="utf-8") as ф:
        знімок = json.load(ф)
    with open(переклад, encoding="utf-8") as ф:
        return знімок, json.load(ф)


# ── допоміжне ───────────────────────────────────────────────────────────────
def _з(перелік, код, що):
    if код in (None, ""):
        return None
    if код not in перелік:
        raise ValueError("немає українського слова для %s «%s»" % (що, код))
    return перелік[код]


def _текст(сире, перекладене, перелік=None, що=""):
    """Вільний текст — з перекладу; код-перелічення — зі словника."""
    if сире in (None, ""):
        return None
    if isinstance(сире, str) and _КОД.match(сире.strip()):
        return _з(перелік or {}, сире.strip(), що)
    if not перекладене:
        raise ValueError("немає перекладу: %s «%s»" % (що, str(сире)[:60]))
    return перекладене


def _пункти(список, роздільник="; "):
    return роздільник.join(х.strip().rstrip(".;") for х in список if х and х.strip()) or None


def _версія_рядком(версії):
    if len(версії) == 1:
        return версії[0]
    return "%s · попередні: %s" % (версії[-1], ", ".join(версії[:-1]))


def _переклад_для(переклад, розділ, ід, версії):
    п = (переклад.get(розділ) or {}).get(ід)
    if п is None:
        raise ValueError("немає перекладу запису %s (%s)" % (ід, розділ))
    if п.get("_версія") and п["_версія"] != версії[-1]:
        raise ValueError("переклад %s зроблено для версії %s, а в знімку %s — оновіть переклад"
                         % (ід, п["_версія"], версії[-1]))
    return п


def _джерела_тверджень():
    """Код джерела Constellation → (ключ, дані) запису довідника «Джерела» — того самого, що вже засіяно."""
    шлях = os.path.join(os.path.dirname(os.path.dirname(ТЕКА_PARAMS)), "довідники", "засів", "_джерела.json")
    with open(шлях, encoding="utf-8") as ф:
        джерела = json.load(ф)["джерела"]
    with open(ДЖЕРЕЛА_ЗАСІВ, encoding="utf-8") as ф:
        імпорт = json.load(ф)["записи"]
    за_кодом = {}
    for р in імпорт:
        ключ = "ff-джерело:" + str(р.get("ід") or р.get("id") or р.get("назва"))
        for код in re.findall(r"constellation (SRC-\d+)@", р.get("де_вжито") or ""):
            за_кодом[код] = (ключ, джерела[ключ])
    return за_кодом


# ── засів ───────────────────────────────────────────────────────────────────
def механізми(знімок=None, переклад=None):
    """Записи «Агрономічних механізмів» з Constellation (10). → [{"дані", "джерела"}]."""
    from . import кошик as К

    if знімок is None:
        знімок, переклад = прочитати()
    твердження = знімок["записи"]["CLAIM"]
    вихід = []
    for ід, з in знімок["записи"]["MECHANISM"].items():
        р, п = з["запис"], _переклад_для(переклад, "механізми", ід, з["версії"])
        напрям, хто = НАПРЯМ_МЕХАНІЗМУ[ід]
        входи = [п["inputs"][н] if п["inputs"][н] else None for н in range(len(р["inputs"]))]
        виходи = ["%s: %s" % (_з(НАПРЯМ_ВИХОДУ, о["direction"], "напряму виходу"), т) if т
                  else _з(НАПРЯМ_ВИХОДУ, о["direction"], "напряму виходу")
                  for о, т in zip(р["outputs"], п.get("outputs") or [None] * len(р["outputs"]))]
        вихід.append({"дані": {
            "код": ід, "назва": п["name"], "напрям": напрям, "роль": "дослідний механізм", "сили": К.СИЛИ,
            "що_каже": п["description"], "коли_вмикається": _пункти(входи, " · "), "що_змінює": _пункти(виходи),
            "хто_бере": " · ".join(К.НАЗВА_РОЗВЯЗУВАЧА[к] for к in хто),
            "межі": _пункти(п.get("failure_modes") or []),
            "стан_доказу": _з(СТАН_МЕХАНІЗМУ, р["status"], "стану механізму"),
            "версія": _версія_рядком(з["версії"]), "походження": "Constellation", "для_рішень": ДЛЯ_РІШЕНЬ,
            "атоми_сигналу": []},
            "джерела": [ДЖЕРЕЛО], "_твердження": [е["ref_id"] for е in р["evidence_refs"] if е["ref_id"] in твердження]})
    return вихід


def засів(знімок=None, переклад=None):
    """Знімки засіву розділів «Знань» з Constellation. → [знімок довідника, …]."""
    from app.core.довідники.сховище import ідентифікатор

    if знімок is None:
        знімок, переклад = прочитати()
    з = знімок["записи"]
    джерела = _джерела_тверджень()
    мех_ід = {ід: ідентифікатор("агро_механізми", {"код": ід}) for ід in з["MECHANISM"]}
    твер_ід = {ід: ідентифікатор("твердження", {"код": ід}) for ід in з["CLAIM"]}
    озн_ід = {ід: ідентифікатор("ознаки_культур", {"код": ід}) for ід in з["TRAIT"]}
    шкала_ід = {ід: ідентифікатор("шкали", {"код": ід}) for ід in з["SCALE"]}
    механізм_твердження = {т: м["дані"]["код"] for м in механізми(знімок, переклад) for т in м["_твердження"]}

    # Твердження: перший прохід — записи; другий — посилання «суперечить» (твердження ↔ твердження).
    твердження, суперечності, власні_джерела = [], [], {}
    for ід, зп in з["CLAIM"].items():
        р, п = зп["запис"], _переклад_для(переклад, "твердження", ід, зп["версії"])
        if р["source_id"] not in джерела:
            raise ValueError("джерела %s твердження %s немає в «Джерелах»" % (р["source_id"], ід))
        ключ, дані_джерела = джерела[р["source_id"]]
        власні_джерела[ключ] = дані_джерела
        культури = []
        for к in знімок_джерела_культури(знімок, р["source_id"]):
            н = _з(КУЛЬТУРИ, к, "культури")
            if н not in культури:
                культури.append(н)
        дані = {"код": ід, "твердження": п["statement"], "оригінал": р["normalized_statement"].strip(),
                "вид": _з(ВИД_ТВЕРДЖЕННЯ, р["claim_type"], "виду твердження"),
                "напрям": _з(НАПРЯМ_ЕФЕКТУ, р["effect_direction"], "напряму ефекту"),
                "якість_доказу": _з(ЯКІСТЬ, р["evidence_quality"], "якості доказу"),
                "стан_доказу": _з(СТАН_ДОКАЗУ, р["evidence_status"], "стану доказу"),
                "переносимість": _з(ПЕРЕНОСИМІСТЬ, р["local_transferability"], "переносимості"),
                "де": _текст(р["geographic_applicability"], п.get("geography"), ГЕОГРАФІЯ, "географія"),
                "умови": _текст(р["crop_soil_weather_scope"], п.get("scope"), {}, "умови"),
                "дослідження": _текст(р["study_context"], п.get("study"), ДОСЛІДЖЕННЯ, "дослідження"),
                "що_впливає": _пункти(п.get("input") or [], " · "), "на_що": п.get("output"),
                "межі": _текст(р["limitations"], п.get("limitations"), {}, "межі"),
                "культури": ", ".join(культури) or None,
                "механізм": мех_ід[механізм_твердження[ід]] if ід in механізм_твердження else None,
                "версія": _версія_рядком(зп["версії"]), "для_рішень": ДЛЯ_РІШЕНЬ}
        твердження.append({"дані": {к: в for к, в in дані.items() if в not in (None, "", [])}, "джерела": [ключ]})
        if р["conflicting_claim_ids"]:
            суперечності.append({"дані": {"код": ід, "суперечить": [твер_ід[к] for к in р["conflicting_claim_ids"]]},
                                 "джерела": [ключ]})

    ознаки = []
    активація = {}
    карта = next(iter(з["ACTIVATION_MAP"].values()))
    карта_п = (переклад.get("карта_активації") or {})
    for н, а in enumerate(карта["запис"]["activations"]):
        п = карта_п["%s#%d" % (карта["запис"]["map_id"], н + 1)]
        for т in а["relevant_trait_ids"]:
            активація.setdefault(т, []).append("%s → %s" % (п["causal_pressure"], п["mechanism_key"]))
    назви_ознак = {зп["запис"]["canonical_name"]: _переклад_для(переклад, "ознаки", ід, зп["версії"])["name"]
                   for ід, зп in з["TRAIT"].items()}
    for ід, зп in з["TRAIT"].items():
        р, п = зп["запис"], _переклад_для(переклад, "ознаки", ід, зп["версії"])
        охоплює = [назви_ознак.get(х) or _з(ОХОПЛЮЄ, х, "складової ознаки") for х in р["umbrella_over"] or []]
        дані = {"код": ід, "назва": п["name"], "група": п["family"], "вид": _з(ВИД_ОЗНАКИ, р["kind"], "виду ознаки"),
                "визначення": п.get("definition"), "більше_означає": п.get("higher_means"),
                "одиниці": п.get("native_units"), "чого_не_дозволяє": _пункти(п.get("does_not_license") or []),
                "охоплює": _пункти(охоплює, " · "), "активується": _пункти(активація.get(ід, [])),
                "версія": _версія_рядком(зп["версії"]), "для_рішень": ДЛЯ_РІШЕНЬ}
        ознаки.append({"дані": {к: в for к, в in дані.items() if в not in (None, "", [])}, "джерела": [ДЖЕРЕЛО]})

    шкали = []
    for ід, зп in з["SCALE"].items():
        р, п = зп["запис"], _переклад_для(переклад, "шкали", ід, зп["версії"])
        крок = р.get("numeric_step")
        діапазон = None
        if р.get("numeric_min") is not None and р.get("numeric_max") is not None:
            діапазон = "%g–%g" % (р["numeric_min"], р["numeric_max"]) + (", крок %g" % крок if крок else "")
        дані = {"код": ід, "назва": п["native_trait_name"], "ринок": _з(РИНОК, р["market"], "ринку"),
                "власник": р.get("source_owner"), "діапазон": діапазон,
                "категорії": " ".join(р.get("category_set") or []) or None,
                "полярність": _з(ПОЛЯРНІСТЬ, р["polarity"], "полярності"),
                "підстава_полярності": " — ".join(х for х in (_з(ПІДСТАВА_ПОЛЯРНОСТІ, р.get("polarity_assertion_kind"), "підстави"),
                                                              п.get("polarity_evidence")) if х) or None,
                "сила_якорів": _з(ЯКОРІ, р.get("anchor_strength"), "сили якорів"),
                "якорі": _пункти(п.get("anchors") or []), "протокол": п.get("protocol"),
                "видання": р.get("catalogue_edition"), "посилання": _пункти(р.get("source_refs") or []),
                "як_вживати": п.get("usage_direction"),
                "переякорення": _текст(р.get("reanchoring_policy"), п.get("reanchoring_policy"), НЕ_ОПУБЛІКОВАНО, "переякорення"),
                "сукупність": _текст(р.get("reference_population"), п.get("reference_population"), НЕ_ОПУБЛІКОВАНО, "сукупність"),
                "версія": _версія_рядком(зп["версії"]), "для_рішень": ДЛЯ_РІШЕНЬ}
        шкали.append({"дані": {к: в for к, в in дані.items() if в not in (None, "", [])}, "джерела": [ДЖЕРЕЛО]})

    калібрування = []
    for ід, зп in з["CALIBRATION"].items():
        р, п = зп["запис"], _переклад_для(переклад, "калібрування", ід, зп["версії"])
        параметри, докази = [], list(р.get("evidence_claim_ids") or [])
        for пар, пп in zip(р["parameters"], п.get("parameters") or []):
            о = пар.get("estimate") or {}
            if о.get("kind") == "INTERVAL" and о.get("low") is not None:
                число = "%g–%g" % (о["low"], о["high"])
            else:
                число = "%g" % о["point"] if о.get("point") is not None else (
                    "%g" % пар["value"] if пар.get("value") is not None else "невідомо")
            параметри.append("%s: %s %s — не валідовано%s" % (пп["name"], число, пп.get("unit") or "",
                                                            (". " + пп["uncertainty"]) if пп.get("uncertainty") else ""))
            докази += [д for д in пар.get("evidence_claim_ids") or [] if д not in докази]
        дані = {"код": ід, "назва": п["title"], "механізм": мех_ід.get(р.get("mechanism_id")),
                "параметри": "\n".join(параметри) or None, "межі": п.get("scope_notes"),
                "пояснення": _пункти([пп.get("notes") for пп in п.get("parameters") or [] if пп.get("notes")], "\n"),
                "опис_стану": СТАН_КАЛІБРУВАННЯ, "стан": "чернетка", "твердження": [твер_ід[д] for д in докази if д in твер_ід],
                "версія": _версія_рядком(зп["версії"]), "для_рішень": ДЛЯ_РІШЕНЬ}
        калібрування.append({"дані": {к: в for к, в in дані.items() if в not in (None, "", [])}, "джерела": [ДЖЕРЕЛО]})

    гармонізації = []
    for ід, зп in з["HARMONIZATION"].items():
        р, п = зп["запис"], _переклад_для(переклад, "гармонізації", ід, зп["версії"])
        дані = {"код": ід, "шкала": шкала_ід[р["source_scale_id"]], "ознака": озн_ід.get(р["canonical_trait_id"]),
                "у_шкалу": _з(ЦІЛЬОВА_ШКАЛА, р.get("target_scale"), "цільової шкали"),
                "спосіб": _з(СПОСІБ, р["mapping_method"], "способу"),
                "порівнянність": _з(ПОРІВНЯННІСТЬ, р["comparability_class"], "порівнянності"),
                "обернути_полярність": "так" if р.get("invert_polarity") else "ні",
                "обґрунтування": п.get("rationale"), "відповідність": _пункти(п.get("mapping") or [], "\n"),
                "заборонено": _пункти(п.get("forbidden_uses") or []), "слабкі_місця": _пункти(п.get("known_weaknesses") or []),
                "припущення": _пункти(п.get("semantic_assumptions") or []),
                "хто_звів": _з(АВТОР_ГАРМОНІЗАЦІЇ, р.get("authority"), "автора"),
                "версія": _версія_рядком(зп["версії"]), "для_рішень": ДЛЯ_РІШЕНЬ}
        гармонізації.append({"дані": {к: в for к, в in дані.items() if в not in (None, "", [])}, "джерела": [ДЖЕРЕЛО]})

    рядки_карти = []
    кр = карта["запис"]
    for н, а in enumerate(кр["activations"]):
        п = карта_п["%s#%d" % (кр["map_id"], н + 1)]
        дані = {"код": а["mechanism_key"], "назва": п["mechanism_key"], "тиск": п["causal_pressure"],
                "сигнали": _пункти(п.get("signals") or [], " · "),
                "ознаки": [озн_ід[т] for т in а["relevant_trait_ids"] if т in озн_ід],
                "вимога": п.get("requirement"), "обґрунтування": п.get("rationale"),
                "карта": _з(КАРТА, кр["map_id"], "карти"), "культура": _з(КУЛЬТУРА_КАРТИ, кр["crop"], "культури карти"),
                "хто_бере": _з(СПОЖИВАЧ_КАРТИ, кр["consumer"], "споживача карти"),
                "версія": _версія_рядком(карта["версії"]), "для_рішень": ДЛЯ_РІШЕНЬ}
        рядки_карти.append({"дані": {к: в for к, в in дані.items() if в not in (None, "", [])}, "джерела": [ДЖЕРЕЛО]})

    def знімок_довідника(довідник, записи, джерела_файла, записів=None):
        return {"довідник": довідник, "записів": записів if записів is not None else len(записи),
                "джерела": джерела_файла, "записи": записи}

    свої = {ДЖЕРЕЛО: ДЖЕРЕЛО_ЗАПИС}
    return [знімок_довідника("твердження", твердження + суперечності, власні_джерела, len(твердження)),
            знімок_довідника("ознаки_культур", ознаки, свої), знімок_довідника("шкали", шкали, свої),
            знімок_довідника("калібрування", калібрування, свої), знімок_довідника("гармонізації", гармонізації, свої),
            знімок_довідника("карта_активації", рядки_карти, свої)]


def знімок_джерела_культури(знімок, код):
    return (знімок["записи"]["SOURCE"].get(код) or {}).get("культури") or []


def main():
    import argparse

    а = argparse.ArgumentParser(description="Знімок знань Constellation для загального графа (Е3.2)")
    а.add_argument("--constellation", required=True, help="тека репозиторію Constellation")
    арг = а.parse_args()
    знімок = зібрати(арг.constellation)
    with open(ЗНІМОК, "w", encoding="utf-8", newline="\n") as ф:
        json.dump(знімок, ф, ensure_ascii=False, indent=0, sort_keys=False)
        ф.write("\n")
    with open(ПЕРЕКЛАД, encoding="utf-8") as ф:
        переклад = json.load(ф)
    засів(знімок, переклад)  # перевірка: кожен запис має переклад і слова для перелічень
    print(ЗНІМОК, json.dumps(знімок["маніфест"]["constellation"]["записів"], ensure_ascii=False))


if __name__ == "__main__":
    main()
