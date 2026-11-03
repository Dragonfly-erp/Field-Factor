# -*- coding: utf-8 -*-
"""Засів загальної бази з AgroPlace Weather (план 21.10.2026, Е3).

Читає каталоги репозиторію AgroPlace Weather (`data/…`), розкладає їх по
полях довідників FieldFactor (`схеми.json`) і пише знімок у
`засів/*.json`. Нічого не вигадує: значення переносяться як є, порожні
лишаються порожніми; зв'язки (сорт → культура, препарат → діючі речовини →
механізм дії) розв'язуються за назвою, нерозв'язане не підставляється.
Кожен запис має джерело — файл AgroPlace і, де є, власне посилання рядка.

Запуск: `python -m app.core.довідники.agroplace <шлях до agroplace-weather/data>`.
"""

import csv
import json
import os
import re
import sys

from .сховище import ідентифікатор

ТЕКА = os.path.dirname(os.path.abspath(__file__))
ЗАСІВ = os.path.join(ТЕКА, "засів")
РЕПО = "https://github.com/Dragonfly-erp/agroplace-weather"
КОРІНЬ_FF = os.path.dirname(os.path.dirname(os.path.dirname(ТЕКА)))


def _csv(дані, відносний):
    with open(os.path.join(дані, відносний), encoding="utf-8-sig", newline="") as ф:
        return list(csv.DictReader(ф))


def _з(з):
    з = (з or "").strip()
    return None if з in ("", "nan", "NaN", "None", "—", "-") else з


def _число(з):
    з = _з(з)
    if з is None:
        return None
    try:
        return float(з.replace(",", ".").replace(" ", "").replace(" ", ""))
    except ValueError:
        return None


def _ціле(з):
    ч = _число(з)
    return int(ч) if ч is not None and ч == int(ч) else None


def _знеособити(текст):
    """Назва господарства в примітках («from <НАЗВА> field history/data») → «господарства-партнера».

    Знання з господарств потрапляють у загальну базу лише знеособленими
    (рішення Власника 21.10.2026, 2А).
    """
    if not текст:
        return текст
    return re.sub(r"\b(from|з|із)\s+[А-ЯІЇЄҐA-Z][А-ЯІЇЄҐA-Z\-]{3,}\s+(field|data|даних|історії)",
                  r"\1 господарства-партнера \2", текст)


def _норм(з):
    return re.sub(r"[\s\-–—«»\"'’ʼ.,()]+", " ", str(з or "").lower()).strip()


class Засів:
    def __init__(self):
        self.джерела = {}
        self.довідники = {}
        self.атом_ід = {}
        self.види_довідників = []

    def джерело(self, ключ, **дані):
        if ключ not in self.джерела:
            self.джерела[ключ] = {к: з for к, з in дані.items() if з}
        return ключ

    def файл(self, відносний, назва=None, примітка=None):
        return self.джерело("agroplace:" + відносний, назва=назва or "AgroPlace Weather · " + відносний,
                            автор="AgroPlace (Власник)", тип="каталог", посилання=РЕПО + "/blob/main/data/" + відносний,
                            примітка=примітка)

    def посилання(self, url, назва=None):
        url = _з(url)
        if not url or not re.match(r"https?://", url):
            return None
        return self.джерело("url:" + url, назва=назва or url, тип="веб-джерело", посилання=url)

    def текст(self, текст):
        текст = _з(текст)
        if not текст:
            return None
        return self.джерело("текст:" + текст[:200], назва=текст[:200], тип="посилання з каталогу")

    def додати(self, довідник, дані, джерела):
        дані = {к: з for к, з in дані.items() if з is not None and з != "" and з != [] and з != {}}
        ід = ідентифікатор(довідник, дані)
        записи = self.довідники.setdefault(довідник, {})
        джерела = [д for д in джерела if д]
        if ід in записи:
            стар = записи[ід]
            for к, з in дані.items():
                стар["дані"].setdefault(к, з)
            стар["джерела"] = sorted(set(стар["джерела"]) | set(джерела))
        else:
            записи[ід] = dict(дані=дані, джерела=sorted(set(джерела)))
        return ід

    def записати(self, тека=ЗАСІВ):
        os.makedirs(тека, exist_ok=True)
        with open(os.path.join(тека, "_джерела.json"), "w", encoding="utf-8") as ф:
            json.dump(dict(джерела=self.джерела), ф, ensure_ascii=False, indent=0, sort_keys=True)
        for довідник, записи in self.довідники.items():
            with open(os.path.join(тека, довідник + ".json"), "w", encoding="utf-8") as ф:
                json.dump(dict(довідник=довідник, записів=len(записи),
                               записи=[записи[к] for к in sorted(записи)]), ф, ensure_ascii=False, indent=0)
        if self.види_довідників:
            # Види атомів довідників (властивості речовин і добрив) — їх додає до
            # довідника «Атоми» `атоми/види.py`, бо там живе весь довідник видів.
            with open(os.path.join(тека, "_види_довідників.json"), "w", encoding="utf-8") as ф:
                json.dump(dict(види=self.види_довідників), ф, ensure_ascii=False, indent=0)
        return {д: len(з) for д, з in self.довідники.items()}


# Назви культур у даних господарств FieldFactor, що відрізняються від AgroPlace.
СИНОНІМИ = {"Кукурудза": "Кукурудза на зерно", "Горох посівний": "Горох", "Ячмінь ярий": "Ячмінь"}
АНГЛ_КУЛЬТУРИ = {"wheat": "Пшениця озима", "sunflower": "Соняшник", "rapeseed": "Ріпак озимий", "corn": "Кукурудза"}


def _група(crop_id):
    for ключі, група in ((("maize", "wheat", "barley", "rye", "oat", "sorghum", "millet", "buckwheat"), "зернові"),
                         (("sunflower", "rapeseed", "flax", "mustard"), "олійні"),
                         (("soybean", "pea", "chickpea", "lentil", "bean"), "бобові"),
                         (("sugarbeet",), "технічні")):
        if any(к in crop_id for к in ключі):
            return група
    return None


def культури(з, дані):
    дж = з.файл("synthetic/cultures/crops.csv")
    дж_тех = з.файл("synthetic/cultures/crop_agrotech.csv")
    дж_l1 = з.файл("synthetic/crop_l1_constants.csv")
    техніка = {р["crop_id"]: р for р in _csv(дані, "synthetic/cultures/crop_agrotech.csv")}
    l1 = {р["crop_id"]: р for р in _csv(дані, "synthetic/crop_l1_constants.csv")}
    ід = {}
    for р in _csv(дані, "synthetic/cultures/crops.csv"):
        c, т, л = р["crop_id"], техніка.get(р["crop_id"], {}), l1.get(р["crop_id"], {})
        цикл = (р.get("life_cycle") or "").lower()
        озима = ("озима" if ("winter" in c or "озим" in цикл or "winter" in цикл) else
                 "дворічна" if "sugarbeet" in c else "яра")
        міжряддя = _число(re.sub(r"[^\d.,]", " ", т.get("row_spacing_cm") or "").split()[0]
                          if re.search(r"\d", т.get("row_spacing_cm") or "") else None)
        посів = "широкорядний" if міжряддя and міжряддя >= 45 else "суцільний" if міжряддя and міжряддя <= 20 else None
        норма = _з(т.get("sowing_rate"))
        одиниця = ("тис. насінин/га" if норма and "тис" in норма else "млн насінин/га" if норма and "млн" in норма
                   else "кг/га" if норма and "кг" in норма else None)
        запис = dict(назва=_з(р["name_ua"]), латинська=_з(р["name_latin"]), синоніми=СИНОНІМИ.get(р["name_ua"]),
                     група=_група(c), озима=озима, посів=посів, одиниця_норми=одиниця, норма_висіву=норма,
                     глибина_загортання_см=_з(т.get("sowing_depth_cm")), міжряддя_см=_з(т.get("row_spacing_cm")),
                     температура_ґрунту_сівба_c=_з(т.get("sowing_soil_temp_c")),
                     база_тепла_c=_число(р.get("thermal_base_c")), верхня_тепла_c=_число(р.get("thermal_cap_c")),
                     вода_за_сезон_мм=_з(р.get("season_water_mm")), фотоперіод=_з(р.get("photoperiod")),
                     яровизація=_з(р.get("vernalization")), тип_фотосинтезу=_з(р.get("photosynthesis_type")),
                     структура_врожаю=_з(р.get("yield_structure")), домінантний_ризик=_з(р.get("dominant_risk")),
                     ph_оптимум=_з(т.get("soil_ph_opt")), ґрунт_переваги=_з(т.get("soil_pref")),
                     попередники_добрі=_з(т.get("prev_crop_good")), попередники_уникати=_з(т.get("prev_crop_avoid")),
                     ky=_число(л.get("ky")), zr_м=_число(л.get("zr_m")), p_виснаження=_число(л.get("depletion_p")),
                     примітка=_з(т.get("note")), код_agroplace=c)
        джерела = [дж, дж_тех if т else None, дж_l1 if л else None, з.текст(р.get("source"))]
        for url in re.split(r"[;\s|]+", р.get("enrichment_source_urls") or ""):
            джерела.append(з.посилання(url))
        ід[c] = з.додати("культури", запис, джерела)
    return ід


def фази(з, дані, культура):
    дж = з.файл("synthetic/cultures/crop_phases.csv")
    for р in _csv(дані, "synthetic/cultures/crop_phases.csv"):
        if р["crop_id"] not in культура:
            continue
        з.додати("фази_розвитку", dict(культура=культура[р["crop_id"]], bbch=_з(р["bbch"]), назва=_з(р["name_ua"]),
                                       опис=_з(р.get("description")), сума_тепла_від_сівби=_з(р.get("gdd_from_sowing")),
                                       критичність=_з(р.get("criticality"))), [дж, з.текст(р.get("source"))])


def попередники(з, дані, культура):
    дж = з.файл("synthetic/cultures/crop_rotation_matrix.csv")
    вердикт = {"добрий": "добре", "прийнятний": "можна", "обережно": "обережно", "уникати": "не можна",
               "уникати (монокультура)": "не можна"}
    for р in _csv(дані, "synthetic/cultures/crop_rotation_matrix.csv"):
        if р["prev_crop_id"] not in культура or р["next_crop_id"] not in культура:
            continue
        післядія = " · ".join(x for x in (_з(р.get("herbicide_carryover_risk")), _з(р.get("herbicide_carryover_note"))) if x)
        зерно = (р.get("cereal_after_cereal") or "").strip().lower()
        з.додати("попередники", dict(
            попередник=культура[р["prev_crop_id"]], культура=культура[р["next_crop_id"]],
            вердикт=вердикт.get((р.get("verdict") or "").strip(), "невідомо"),
            n_кредит_кг_га=_число(р.get("n_credit_kg_ha")), спільні_хвороби=_з(р.get("shared_soilborne_diseases")),
            спільні_шкідники=_з(р.get("shared_persistent_pests")),
            зерно_після_зерна=True if зерно in ("true", "так", "1", "yes") else False if зерно in ("false", "ні", "0", "no") else None,
            ризик_післядії=післядія or None, алелопатія=_з(р.get("allelopathy")), пояснення=_з(р.get("basis"))),
            [дж, з.текст(р.get("source"))])


def винос(з, дані, культура):
    дж = з.файл("synthetic/cultures/crop_nutrient_removal.csv")
    for р in _csv(дані, "synthetic/cultures/crop_nutrient_removal.csv"):
        if р["crop_id"] not in культура:
            continue
        з.додати("винос", dict(культура=культура[р["crop_id"]], елемент=_з(р["nutrient"]), база=_з(р.get("basis")),
                               основна_кг_т=_число(р.get("removal_main")), з_рештками_кг_т=_число(р.get("removal_with_residue")),
                               у_формі=_з(р.get("elemental")), рівень_доказу=_з(р.get("tier")),
                               розбіжність=_з(р.get("disagreement")), примітка=_з(р.get("note"))),
                 [дж, з.посилання(р.get("source_url")), з.текст(р.get("source"))])


def сорти(з, дані, культура):
    дж = з.файл("synthetic/hybrids/derzhreestr_2025.csv", "Державний реєстр сортів рослин 2025 (AgroPlace)")
    ознаки = {}
    дж_оз = з.файл("synthetic/hybrids/hybrid_traits_normalized.csv")
    for р in _csv(дані, "synthetic/hybrids/hybrid_traits_normalized.csv"):
        ознаки.setdefault((р["crop_id"], _норм(р["variety_ua"])), {})[р["trait_key"]] = _з(р.get("raw_value"))
    зони = set()
    for р in _csv(дані, "synthetic/hybrids/derzhreestr_2025.csv"):
        if р["crop_id"] not in культура:
            continue
        оз = ознаки.get((р["crop_id"], _норм(р["variety_ua"])))
        гібрид = (р.get("is_hybrid") or "").strip().lower()
        for зона in re.split(r"[+,;]", р.get("zone_decoded") or ""):
            if _з(зона):
                зони.add(зона.strip())
        з.додати("сорти", dict(
            назва=_з(р["variety_ua"]), культура=культура[р["crop_id"]], таксон=_з(р.get("taxon_ua")),
            гібрид=True if гібрид == "true" else False if гібрид == "false" else None,
            фао=_ціле(р.get("fao_number")), стиглість=_з(р.get("maturity_decoded")),
            рік_реєстрації=_ціле(р.get("year_registered")), зона=_з(р.get("zone_decoded")),
            використання=_з(р.get("use_decoded")), якість=_з(р.get("quality_decoded")),
            країна=_з(р.get("origin_country")), заявник=_з(р.get("applicant")), власник=_з(р.get("owner")),
            номер_свідоцтва=_з(р.get("cert_no")), ознаки=оз, код_agroplace=_з(р.get("hybrid_id"))),
            [дж, дж_оз if оз else None])
    дж_з = з.файл("synthetic/hybrids/derzhreestr_2025.csv", "Державний реєстр сортів рослин 2025 (AgroPlace)")
    for зона in sorted(зони):
        з.додати("агрозони", dict(назва=зона, опис="зона рекомендації Державного реєстру сортів"), [дж_з])


def речовини(з, дані):
    дж = з.файл("atom_kb/00_raw_snapshot/active_ingredients_moa.csv")
    дж_п = з.файл("atom_kb/00_raw_snapshot/active_ingredient_passport.csv")
    паспорт = {_норм(р["ingredient_name_ua"]): р for р in _csv(дані, "atom_kb/00_raw_snapshot/active_ingredient_passport.csv")}
    дж_рег = з.файл("atom_kb/00_raw_snapshot/ingredient_regulatory.csv", "Реєстр ЗЗР власника: статус у ЄС і в Україні")
    регуляторне = {}
    for р in _csv(дані, "atom_kb/00_raw_snapshot/ingredient_regulatory.csv"):
        регуляторне.setdefault(_норм(р["name_ua"]), р)
    післядія = {}
    шлях_п = os.path.join(КОРІНЬ_FF, "довідники_ротації", "післядія_ЗЗР.json")
    if os.path.isfile(шлях_п):
        with open(шлях_п, encoding="utf-8") as ф:
            сирі = json.load(ф)
        for р in ((сирі.get("rows") or сирі.get("записи")) if isinstance(сирі, dict) else сирі) or []:
            if isinstance(р, dict):
                ім = р.get("діюча_речовина") or р.get("назва") or р.get("name_ua")
                if ім:
                    післядія[_норм(ім)] = р
    дж_пр = з.джерело("ff:довідники_ротації/післядія_ЗЗР.json", назва="Довідник післядії ЗЗР (AgroPlace, 2026-08-22)",
                      тип="каталог", посилання=РЕПО) if післядія else None
    ід, uuid = {}, {}
    for р in _csv(дані, "atom_kb/00_raw_snapshot/active_ingredients_moa.csv"):
        ім = _з(р["name_ua"])
        if not ім:
            continue
        механізми = []
        for клас, код in (("HRAC", р.get("hrac_code")), ("FRAC", р.get("frac_code")), ("IRAC", р.get("irac_code"))):
            for к in re.split(r"[;,/ ]+", код or ""):
                к = _з(к)
                if к:
                    к = re.sub(r"\.0$", "", к)
                    механізми.append(з.додати("механізми_дії", dict(класифікація=клас, код=к), [дж]))
        п, пс, рг = паспорт.get(_норм(ім), {}), післядія.get(_норм(ім), {}), регуляторне.get(_норм(ім), {})
        ід[_норм(ім)] = з.додати("діючі_речовини", dict(
            назва=ім, назва_англ=_з(р.get("name_en")), cas=_з(р.get("cas_number")),
            клас=_з(п.get("action_type")) or _з(р.get("ingredient_class")), механізми=sorted(set(механізми)) or None,
            ризик_резистентності=_з(п.get("resistance_risk")),
            статус_єс=_з(рг.get("eu_status")) or _з(р.get("eu_status")) or _з(п.get("eu_status")),
            статус_україна=_з(рг.get("ua_status")) or _з(п.get("ua_status")), штам=_з(р.get("organism_strain")),
            dt50_днів=_з(str(пс.get("dt50_days") or пс.get("dt50") or пс.get("dt50_днів") or "")),
            koc=_з(str(пс.get("koc") or "")),
            післядія=_з(str(пс.get("обмежені_культури") or пс.get("restricted_next_crops") or "")),
            безпечний_інтервал=_з(str(пс.get("safe_interval_months") or пс.get("безпечний_інтервал") or пс.get("safe_interval") or "")),
            код_agroplace=_з(р.get("id"))), [дж, дж_п if п else None, дж_пр if пс else None, дж_рег if рг else None])
        uuid[р.get("id")] = ід[_норм(ім)]
    # Бібліотека атомів AgroPlace: речовини, яких немає в переліку вище (ефіри, солі,
    # штами), заводяться окремими записами; синоніми назв ведуть на той самий запис.
    дж_kb = з.файл("atom_kb/01_atom_entities.csv", "Бібліотека атомів AgroPlace · речовини")
    сутності = {р["atom_id"]: р for р in _csv(дані, "atom_kb/01_atom_entities.csv")}
    назви = {}
    for р in _csv(дані, "atom_kb/02_atom_names_aliases.csv"):
        назви.setdefault(р["atom_id"], []).append(р["name"])
    for атом, р in сутності.items():
        варіанти = [р.get("canonical_name_ua")] + назви.get(атом, [])
        наявний = next((ід[_норм(в)] for в in варіанти if _норм(в) in ід), None)
        if наявний is None and _з(р.get("canonical_name_ua")):
            наявний = з.додати("діючі_речовини", dict(
                назва=_з(р["canonical_name_ua"]), назва_англ=_з(р.get("canonical_name_en")), cas=_з(р.get("cas")),
                клас=_з(р.get("action_type")), штам=_з(р.get("strain_identifier")), код_agroplace=атом), [дж_kb])
        if наявний:
            з.атом_ід[атом] = наявний
            for в in варіанти:
                if _з(в):
                    ід.setdefault(_норм(в), наявний)
    # ідентифікатори thresholds_export (для таблиці ефективності)
    for р in _csv(дані, "synthetic/thresholds_export/active_ingredients.csv"):
        if _норм(р["name_ua"]) in ід:
            uuid[р["id"]] = ід[_норм(р["name_ua"])]
    return ід, uuid


ВЛАСТИВОСТІ = ("Статус", "Зареєстровані культури", "BBCH стадії", "Норма мін", "Норма макс", "Ризик резистентності 1-5",
               "Кросрезистентність", "DT50 ґрунт (днів)", "Koc", "Антидощовий період (год)", "Сумісність з No-Till",
               "Сумісність з Strip-Till", "Сумісність з Mini-Till", "Чутливість до роси", "Оптимальна вологість повітря",
               "Термостабільність розчину", "Тип системності", "Механізм дії простими словами",
               "Тривалість захисної дії (днів)")


# Орфографічні варіанти назв речовин у каталогах (той самий запис, інше написання).
ВАРІАНТИ_НАПИСАННЯ = {"s металохлор": "S-метолахлор", "с металахлор": "S-метолахлор",
                      "дифуфенікан": "дифлуфенікан", "диметинамід п": "диметенамід-П",
                      "хлороксид міді": "хлорокис міді"}


def _склад(речовини_ід, пари):
    склад = []
    for ім, конц in пари:
        ім = _з(ім)
        if not ім or len(ім) < 4 or "еквівалент" in ім:
            continue
        ід = речовини_ід.get(_норм(ім)) or речовини_ід.get(_норм(ВАРІАНТИ_НАПИСАННЯ.get(_норм(ім), "")))
        склад.append(dict(речовина=ід or ім, назва=ім, концентрація=_з(конц), **({} if ід else {"не_розв_язано": True})))
    return склад or None


def препарати(з, дані, речовини_ід, культури_за_назвою):
    відн = "synthetic/product_catalog_canonical.csv"
    дж = з.файл(відн, "Каталог ЗЗР AgroPlace (Довідник_v4)")
    ід = {}
    for р in _csv(дані, відн):
        ім = _з(р.get("Назва препарату"))
        if not ім:
            continue
        власт = {к: _з(р.get(к)) for к in ВЛАСТИВОСТІ if _з(р.get(к))}
        ід[_норм(ім)] = з.додати("препарати", dict(
            назва=ім, виробник=_з(р.get("Постачальник")), бренд=_з(р.get("Бренд-оригінатор")), клас=_з(р.get("Група")),
            форма=_з(р.get("Препаративна форма")), фасування=_з(р.get("Фасування")),
            склад=_склад(речовини_ід, [(р.get("ДР_%d" % і), р.get("Концентрація_%d" % і)) for і in (1, 2, 3)]),
            механізми=" · ".join(x for x in (_з(р.get("MoA код")), _з(р.get("Назва групи MoA"))) if x) or None,
            тип_дії=_з(р.get("Тип дії")), спектр=_з(р.get("Спектр дводольні/злаки")), властивості=власт or None,
            код_agroplace=_з(р.get("product_id"))), [дж])
        норма_від, норма_до = _число(р.get("Норма мін")), _число(р.get("Норма макс"))
        for культура in re.split(r"[,;/]+", р.get("Зареєстровані культури") or ""):
            культура = _з(культура)
            if культура:
                з.додати("реєстрація_препаратів", dict(
                    препарат=ід[_норм(ім)], культура=культура, норма_від=норма_від, норма_до=норма_до,
                    bbch=_з(р.get("BBCH стадії")), країна="Україна"), [дж])
    # Реєстр України: препарат × культура; препарати, яких немає в каталозі, заводяться з тексту реєстру.
    відн = "proposals/atom_research/ua_registry/ua_registered_products.csv"
    дж_р = з.файл(відн, "Державний реєстр пестицидів України (AgroPlace)")
    for р in _csv(дані, відн):
        текст = _з(р.get("product")) or ""
        частини = [x.strip() for x in текст.split(",")]
        ім = частини[0] if частини else None
        if not ім:
            continue
        if _норм(ім) not in ід:
            пари = re.findall(r"(?:^|[(,+;])\s*([А-ЯІЇЄҐа-яіїєґA-Za-z][А-ЯІЇЄҐа-яіїєґA-Za-z\-' ]{2,}?)\s+([\d.,]+\s*г/(?:л|кг))",
                              текст.split("(", 1)[-1])
            ід[_норм(ім)] = з.додати("препарати", dict(
                назва=ім, виробник=_з(р.get("applicant")), форма=частини[1] if len(частини) > 1 else None,
                клас=(частини[2].split("(")[0].strip() if len(частини) > 2 else None),
                склад=_склад(речовини_ід, [(a.strip(), b) for a, b in пари])), [дж_р])
        з.додати("реєстрація_препаратів", dict(
            препарат=ід[_норм(ім)], культура=АНГЛ_КУЛЬТУРИ.get((р.get("crop") or "").strip(), _з(р.get("crop"))),
            чинність=_з(р.get("expiry")), країна="Україна", номер_реєстрації=_з(р.get("cert"))), [дж_р])
    return ід


def шкідливі(з, дані):
    відн = "synthetic/harmful_objects_canonical.csv"
    дж = з.файл(відн, "Шкодочинні об'єкти AgroPlace")
    тип = {"disease": "хвороба", "pest": "шкідник", "weed": "бур'ян"}
    основні = {"object_id", "type", "name_ua", "name_latin", "name_en", "affected_crops", "affected_bbch",
               "damage_mechanism", "favorable_weather", "monitoring_method", "symptoms", "economic_threshold",
               "weed_group", "family", "bayer_code", "source", "enrichment_source_urls"}
    резистентність = {}
    шлях_р = "proposals/weed_herbicide_resistance_2026-07-23.csv"
    if os.path.isfile(os.path.join(дані, шлях_р)):
        for р in _csv(дані, шлях_р):
            # Колонки файла: latin, resistant_hrac, regions, first_case_year (ДП-21: раніше читались чужі назви).
            ключ = _норм(р.get("latin") or р.get("weed_latin") or р.get("name_latin") or "")
            if ключ:
                резистентність.setdefault(ключ, []).append(" · ".join(x for x in (
                    "HRAC " + _з(р.get("resistant_hrac")) if _з(р.get("resistant_hrac")) else None,
                    _з(р.get("regions")), "з %s" % _з(р.get("first_case_year")) if _з(р.get("first_case_year")) else None,
                    _з(р.get("source_url"))) if x))
    ід = {}
    for р in _csv(дані, відн):
        ім = _з(р["name_ua"])
        if not ім:
            continue
        джерела = [дж, з.текст(р.get("source"))] + [з.посилання(u) for u in re.split(r"[;\s|]+", р.get("enrichment_source_urls") or "")]
        ід[р["object_id"]] = з.додати("шкідливі_обєкти", dict(
            назва=ім, тип=тип.get(р["type"], "інше"), латинська=_з(р.get("name_latin")), англійська=_з(р.get("name_en")),
            культури=_з(р.get("affected_crops")), фази_bbch=_з(р.get("affected_bbch")),
            механізм_шкоди=_з(р.get("damage_mechanism")), погода=_з(р.get("favorable_weather")),
            моніторинг=_з(р.get("monitoring_method")), симптоми=_з(р.get("symptoms")),
            поріг=_з(р.get("economic_threshold")), група_бурянів=_з(р.get("weed_group")), родина=_з(р.get("family")),
            код_bayer=_з(р.get("bayer_code")),
            резистентність="; ".join(x for x in резистентність.get(_норм(р.get("name_latin")), []) if x) or None,
            додатково={к: _з(з_) for к, з_ in р.items() if к not in основні and _з(з_)} or None,
            код_agroplace=_з(р["object_id"])), джерела)
    return ід


def ефективність(з, дані, речовини_uuid, обєкти):
    відн = "synthetic/thresholds_export/ingredient_efficacy.csv"
    дж = з.файл(відн, "Ефективність діючих речовин (AgroPlace)")
    назва_речовини = {}
    for р in _csv(дані, "synthetic/thresholds_export/active_ingredients.csv"):
        назва_речовини[р["id"]] = _з(р["name_ua"])
    назва_обєкта = {р["object_id"]: _з(р["name_ua"]) for р in _csv(дані, "synthetic/harmful_objects_canonical.csv")}
    for р in _csv(дані, відн):
        р_ім, о_ім = назва_речовини.get(р["ingredient_id"]), назва_обєкта.get(р["object_id"])
        if not р_ім or not о_ім:
            continue
        зірки = _ціле(р.get("stars"))
        з.додати("ефективність", dict(речовина_або_препарат=р_ім, обєкт=о_ім,
                                      ефективність=("%d з 5" % зірки) if зірки is not None else None,
                                      умови=_знеособити(_з(р.get("notes"))), рівень_доказу=_з(р.get("confidence"))),
                 [дж, з.текст(р.get("source"))])


def добрива(з, дані):
    відн = "synthetic/fertilizers.csv"
    дж = з.файл(відн, "Каталог добрив AgroPlace")
    основні = {"fert_id", "name_ua", "name_en", "formula", "category", "supplier", "price_uah", "basis", "N_pct",
               "P2O5_pct", "K2O_pct", "S_pct", "CaO_pct", "MgO_pct", "micro", "form", "application_timing",
               "acidifying", "source", "product_url", "n_amide_pct", "n_ammonium_pct", "n_nitrate_pct", "salt_index",
               "solubility_20_g_l", "density_kg_l", "acidity_equiv_caco3"}
    for р in _csv(дані, відн):
        ім = _з(р["name_ua"])
        if not ім:
            continue
        джерела = [дж, з.посилання(р.get("product_url")), з.текст(р.get("source"))]
        з.додати("добрива", dict(
            назва=ім, назва_англ=_з(р.get("name_en")), формула=_з(р.get("formula")), категорія=_з(р.get("category")),
            постачальник=_з(р.get("supplier")), n_відс=_число(р.get("N_pct")), n_амідний_відс=_число(р.get("n_amide_pct")),
            n_амонійний_відс=_число(р.get("n_ammonium_pct")), n_нітратний_відс=_число(р.get("n_nitrate_pct")),
            p2o5_відс=_число(р.get("P2O5_pct")), k2o_відс=_число(р.get("K2O_pct")), s_відс=_число(р.get("S_pct")),
            cao_відс=_число(р.get("CaO_pct")), mgo_відс=_число(р.get("MgO_pct")), мікро=_з(р.get("micro")),
            форма=_з(р.get("form")), сольовий_індекс=_число(р.get("salt_index")),
            розчинність_г_л=_число(р.get("solubility_20_g_l")), підкислення=_з(р.get("acidifying")),
            щільність_кг_л=_число(р.get("density_kg_l")), строк_внесення=_з(р.get("application_timing")),
            властивості={к: _з(з_) for к, з_ in р.items() if к not in основні and _з(з_)} or None,
            код_agroplace=_з(р.get("fert_id"))), джерела)
        дата = re.search(r"(20\d\d-\d\d-\d\d)", " ".join((р.get("source") or "", р.get("basis") or "")))
        ціна = _число(р.get("price_uah"))
        if ціна and дата:
            з.додати("ціни", dict(товар=ім, вид_товару="добриво", ціна=ціна, одиниця="грн/т", валюта="грн",
                                  пдв="невідомо", дата=дата.group(1), регіон="Україна", базис=_з(р.get("basis"))), джерела)
    відн = "synthetic/fertilizer_compatibility.csv"
    дж = з.файл(відн, "Сумісність добрив AgroPlace")
    вердикт = {"incompatible": "несумісно", "limited": "умовно", "restricted": "умовно", "compatible": "сумісно"}
    for р in _csv(дані, відн):
        з.додати("сумісність_добрив", dict(перше=_з(р["a"]), друге=_з(р["b"]),
                                           сумісність=вердикт.get(р["verdict"], "умовно"), умови=_з(р.get("reason"))),
                 [дж, з.текст(р.get("source"))])


def ґрунти(з, дані):
    дж = з.файл("synthetic/soil_types.csv")
    for р in _csv(дані, "synthetic/soil_types.csv"):
        з.додати("типи_ґрунтів", dict(
            назва=_з(р["name_ua"]), гранулометрія=_з(р.get("texture_class")),
            доступна_волога_мм_м=_з(р.get("awc_mm_per_m")),
            примітка=" · ".join("%s: %s" % (к, _з(р.get(п))) for к, п in (
                ("зона", "zone"), ("гумус %", "humus_pct"), ("pH", "ph_range"), ("ЄКО", "cec_class"),
                ("дренаж", "drainage"), ("живлення", "nutrition_note"), ("вода", "water_note")) if _з(р.get(п)))),
            [дж, з.текст(р.get("source"))])
    дж = з.файл("synthetic/soil_water_capacity.csv")
    for р in _csv(дані, "synthetic/soil_water_capacity.csv"):
        з.додати("типи_ґрунтів", dict(
            назва="Гранулометричний клас: " + (_з(р["texture_class_ua"]) or ""), гранулометрія=_з(р["texture_class_ua"]),
            польова_вологоємність_мм=_з(р.get("theta_fc_m3m3")) and "θ ПВ %s м³/м³" % р["theta_fc_m3m3"],
            доступна_волога_мм_м=_з(р.get("awc_mm_per_m")), примітка=_з(р.get("notes"))),
            [дж, з.текст(р.get("source"))])


def шкали_ff(з):
    """Шкали забезпеченості й методи аналізу — з параметрів FieldFactor (уже з джерелами)."""
    шлях = os.path.join(КОРІНЬ_FF, "app", "core", "фактор_поля", "params", "soil_scales.json")
    with open(шлях, encoding="utf-8") as ф:
        д = json.load(ф)
    дж = з.джерело("ff:soil_scales", назва="Шкали забезпеченості FieldFactor (params/soil_scales.json)",
                   тип="параметри методу")
    for ключ, шк in (д.get("шкали") or {}).items():
        if not isinstance(шк, dict):
            continue
        з.додати("шкали_забезпеченості", dict(
            показник=шк.get("назва") or ключ, метод=шк.get("метод"), одиниця=шк.get("одиниця"),
            межі={к: шк[к] for к in шк if к not in ("назва", "метод", "одиниця", "source", "джерело")},
            примітка=шк.get("source") or шк.get("джерело")), [дж, з.текст(шк.get("source"))])
    olsen = д.get("olsen_у_bray")
    if olsen:
        з.додати("методи_аналізу", dict(назва="Олсен (P)", показник="рухомий фосфор", одиниця="мг/кг",
                                        перерахунок=json.dumps(olsen, ensure_ascii=False)[:500]), [дж])


def ціни_ff(з):
    """Ціни й операції зі спільного довідника цін FieldFactor (`довідник_цін.json`)."""
    шлях = os.path.join(КОРІНЬ_FF, "довідник_цін.json")
    if not os.path.isfile(шлях):
        return
    with open(шлях, encoding="utf-8") as ф:
        д = json.load(ф)
    дж = з.джерело("ff:довідник_цін", назва="Довідник цін FieldFactor", тип="ціни консультанта")
    вид = {"добриво": "добриво", "насіння": "насіння", "ЗЗР": "препарат", "ззр": "препарат"}
    for м in д.get("матеріали") or []:
        if м.get("ціна") and м.get("дата_ціни"):
            з.додати("ціни", dict(товар=м["назва"], вид_товару=вид.get(м.get("вид"), "інше"), ціна=м["ціна"],
                                  одиниця="грн/" + (м.get("одиниця") or "од."), валюта="грн", пдв="невідомо",
                                  дата=м["дата_ціни"], регіон="Україна"), [дж, з.текст(м.get("джерело_ціни"))])
    for р in д.get("роботи") or []:
        if р.get("назва"):
            з.додати("операції", dict(операція=р["назва"], техніка=р.get("агрегат") or р.get("техніка"),
                                      пальне_л_га=р.get("пальне_л_га"), вартість_грн_га=р.get("ставка") or р.get("ціна")), [дж])


ОДИНИЦІ = [("ц/га", "т/га", 0.1, None), ("т/га", "ц/га", 10, None), ("кг/га", "т/га", 0.001, None),
           ("г/л", "кг/л", 0.001, None), ("тис. насінин/га", "кг/га", None, "кг/га = тис. насінин/га × МТН (г) ÷ 1000"),
           ("кг/га", "тис. насінин/га", None, "тис. насінин/га = кг/га × 1000 ÷ МТН (г)"),
           ("P", "P₂O₅", 2.291, None), ("K", "K₂O", 1.205, None), ("CaCO₃", "CaO", 0.56, None),
           ("Mg", "MgO", 1.658, None), ("S", "SO₃", 2.497, None)]


def одиниці(з):
    дж = з.джерело("ff:одиниці", назва="Стандартні перерахунки одиниць (молярні маси, визначення)", тип="довідкове")
    for а, б, м, п in ОДИНИЦІ:
        з.додати("одиниці", {"з": а, "в": б, "множник": м, "правило": п}, [дж])


def джерела_бібліографія(з, дані):
    """Бібліографія: наявні джерела FieldFactor + реєстри джерел AgroPlace."""
    шлях = os.path.join(КОРІНЬ_FF, "app", "core", "атоми", "params", "джерела_засів.json")
    if os.path.isfile(шлях):
        with open(шлях, encoding="utf-8") as ф:
            д = json.load(ф)
        for р in (д.get("записи") or д.get("джерела") or []):
            if isinstance(р, dict) and (р.get("назва") or р.get("title")):
                з.джерело("ff-джерело:" + str(р.get("ід") or р.get("id") or р.get("назва")),
                          назва=р.get("назва") or р.get("title"), автор=р.get("автор") or р.get("authors"),
                          рік=str(р.get("рік") or р.get("year") or "") or None, тип=р.get("тип") or "література",
                          посилання=р.get("doi_url") or р.get("посилання") or р.get("url"))
    for р in _csv(дані, "synthetic/sources_canonical.csv"):
        url = _з(р.get("doi_or_url"))
        if url and not url.startswith("http"):
            url = "https://doi.org/" + url
        з.джерело("ap-джерело:" + р["source_id"], назва=_з(р.get("title")), автор=_з(р.get("authors")),
                  рік=_з(р.get("year")), тип=_з(р.get("source_type")), посилання=url, примітка=_з(р.get("confidence_note")))
    for р in _csv(дані, "atom_kb/06_source_registry.csv"):
        з.джерело("ap-реєстр:" + р["source_id"], назва=_з(р.get("title")), автор=_з(р.get("org")),
                  тип=_з(р.get("evidence_tier")) or "реєстр", посилання=_з(р.get("url")),
                  дата_перевірки=_з(р.get("retrieved_at")))


# Властивості з фактів бібліотеки атомів, яких немає в її словнику полів.
НАЗВИ_ВЛАСТИВОСТЕЙ = {
    "acute_oral_toxicity_ld50": "Гостра оральна токсичність LD50", "aquatic_fish_toxicity_lc50": "Токсичність для риб LC50",
    "vapour_pressure": "Тиск насиченої пари", "bird_ld50": "Токсичність для птахів LD50",
    "aquatic_invertebrate_ec50": "Токсичність для водних безхребетних EC50", "earthworm_ld50": "Токсичність для дощових червів",
    "temp_max_c": "Максимальна температура дії (етикетка)", "gus_leaching_index": "Індекс вимивання GUS",
    "protection_duration": "Тривалість захисної дії", "algae_ec50": "Токсичність для водоростей EC50",
    "content_n_pct": "Вміст азоту", "content_p2o5_pct": "Вміст P₂O₅", "content_k2o_pct": "Вміст K₂O",
    "content_s_pct": "Вміст сірки", "content_cao_pct": "Вміст CaO", "content_mgo_pct": "Вміст MgO",
    "soil_activity_type": "Дія в ґрунті", "soil_incorporation_needed": "Потрібне загортання в ґрунт",
    "acid_base_character": "Кислотно-основний характер", "ph_persistence_direction": "Як pH ґрунту змінює стійкість",
    "pka": "Константа дисоціації pKa", "solution_ph": "pH розчину", "micronutrient_content": "Вміст мікроелементів",
    "salt_index": "Сольовий індекс", "acidity_equiv_caco3": "Підкислення (еквівалент CaCO₃)",
    "solubility_20c_g_l": "Розчинність при 20 °C", "solubility_cold_g_l": "Розчинність у холодній воді",
    "solubility_warm_g_l": "Розчинність у теплій воді", "n_form_ammonium_pct": "Амонійний азот",
    "n_form_nitrate_pct": "Нітратний азот", "n_form_amide_pct": "Амідний азот",
    "nh3_volatilization_risk": "Ризик втрат аміаку", "chloride_present": "Містить хлор",
    "critical_relative_humidity": "Критична відносна вологість", "p2o5_water_soluble_pct": "Водорозчинний P₂O₅",
    "storage_hazard": "Небезпека зберігання", "granule_reaction": "Реакція гранул", "cadmium_content": "Вміст кадмію",
    "p_fixation_behavior": "Закріплення фосфору в ґрунті"}
ЖИВЛЕННЯ_ВЛАСТИВОСТІ = re.compile(r"^(content_|n_form_|salt_index|solubility|acidity_equiv|chloride|critical_relative|"
                                  r"p2o5_water|storage_hazard|granule|cadmium|p_fixation|micronutrient|nh3_|solution_ph)")
ТОТОЖНІСТЬ = {"atom_id", "canonical_name_en", "canonical_name_ua", "iupac_name", "cas", "ec_number", "cipac_number",
              "strain_identifier", "entity_type"}
СТАН_ДАНИХ = {"verified": "перевірено", "verified_range": "перевірено діапазоном",
              "product_label_dependent": "залежить від етикетки",
              "not_found_authoritative": "не знайдено в авторитетних джерелах", "not_applicable": "не застосовне",
              "not_retrieved_tool_limit": "не отримано"}
ДОВІРА = {"high": "висока", "medium": "середня", "low": "низька"}
ДЖЕРЕЛА_ФАКТІВ = {"PPDB": ("Pesticide Properties DataBase (PPDB)", "University of Hertfordshire",
                           "https://sitem.herts.ac.uk/aeru/ppdb/")}


def атоми_kb(з, дані):
    """Факти бібліотеки атомів AgroPlace → довідник «Атоми довідників» (одна властивість речовини = один запис)."""
    відн = "atom_kb/04_atom_facts.csv"
    дж = з.файл(відн, "Бібліотека атомів AgroPlace · факти")
    словник = {р["predicate"]: р for р in _csv(дані, "atom_kb/field_dictionary.csv")}
    види = {}
    for р in _csv(дані, відн):
        предикат, сутність = р["predicate"], з.атом_ід.get(р["atom_id"])
        if предикат in ТОТОЖНІСТЬ or not сутність:
            continue
        if предикат not in види:
            сл = словник.get(предикат) or {}
            живлення = bool(ЖИВЛЕННЯ_ВЛАСТИВОСТІ.match(предикат))
            види[предикат] = {"код": "довідник_" + предикат,
                              "назва": НАЗВИ_ВЛАСТИВОСТЕЙ.get(предикат) or _з(сл.get("definition")) or предикат,
                              "адреса": "довідник", "напрям": "живлення" if живлення else "захист",
                              "вид": "з довідника", "одиниця": _з(сл.get("canonical_unit")) or _з(р.get("unit")),
                              "що_вимірює": _з(сл.get("definition")), "звідки": "бібліотека атомів AgroPlace",
                              "картка": "Живлення" if живлення else "Захист"}
        умови = " · ".join(_з(р.get(к)) for к in ("temp", "method", "duration", "test_organism") if _з(р.get(к)))
        дані_ = dict(сутність=сутність, вид=ідентифікатор("види_атомів", {"код": "довідник_" + предикат}),
                     значення=_знеособити(_з(р.get("value_raw"))), мін=_число(р.get("value_min")),
                     макс=_число(р.get("value_max")), одиниця=_з(р.get("unit")), умови=умови or None,
                     стан_даних=СТАН_ДАНИХ.get(р.get("data_state")), довіра=ДОВІРА.get(р.get("confidence")),
                     примітка=_знеособити(" · ".join(x for x in (_з(р.get("operator")) and "оператор " + р["operator"],
                                                                 _з(р.get("locator")), _з(р.get("notes"))) if x)) or None)
        назва_дж = _з(р.get("source"))
        джерело_ф = None
        if назва_дж in ДЖЕРЕЛА_ФАКТІВ:
            н, а, url = ДЖЕРЕЛА_ФАКТІВ[назва_дж]
            джерело_ф = з.джерело("url:" + url, назва=н, автор=а, тип="база даних", посилання=url)
        elif назва_дж and назва_дж != "source_pending":
            джерело_ф = з.текст(назва_дж)
        # Той самий предикат за тих самих умов із різних джерел — окремі записи, не затирання.
        наявні = з.довідники.get("атоми_довідників", {})
        ід = ідентифікатор("атоми_довідників", дані_)
        if ід in наявні and наявні[ід]["дані"].get("значення") != дані_.get("значення"):
            дані_["умови"] = " · ".join(x for x in (умови, "за джерелом " + (назва_дж or "без назви")) if x)
        з.додати("атоми_довідників", {к: v for к, v in дані_.items() if v is not None}, [дж, джерело_ф])
    # Зв'язки між речовинами (сіль, ефір, ізомер, «містить») — атоми довідника з назвою пов'язаної речовини.
    відн_з = "atom_kb/03_atom_relations.csv"
    дж_з = з.файл(відн_з, "Бібліотека атомів AgroPlace · зв'язки речовин")
    ЗВ = {"salt_of": "Сіль речовини", "ester_of": "Ефір речовини", "stereoisomer_of": "Стереоізомер речовини",
          "contains": "Містить речовину"}
    for р in _csv(дані, відн_з):
        тип, сутність = р.get("relation_type"), з.атом_ід.get(р.get("subject_atom_id"))
        if тип not in ЗВ or not сутність:
            continue
        код = "довідник_зв_" + тип
        види.setdefault(код, {"код": "довідник_" + "зв_" + тип, "назва": ЗВ[тип], "адреса": "довідник",
                              "напрям": "захист", "вид": "з довідника", "звідки": "бібліотека атомів AgroPlace",
                              "що_вимірює": "зв'язок між формами діючої речовини", "картка": "Захист"})
        інша = з.атом_ід.get(р.get("object_atom_id"))
        з.додати("атоми_довідників", {к: v for к, v in dict(
            сутність=сутність, вид=ідентифікатор("види_атомів", {"код": "довідник_зв_" + тип}),
            значення=_з(р.get("object_name")), умови=("запис " + інша) if інша else None,
            стан_даних="перевірено" if р.get("review_status") not in ("unreviewed",) else None,
            примітка="зв'язок не перевірено незалежно" if р.get("review_status") == "unreviewed" else None).items()
            if v is not None}, [дж_з])
    з.види_довідників = [{к: v for к, v in види[п].items() if v is not None} for п in sorted(види)]


def побудувати(дані):
    з = Засів()
    культура = культури(з, дані)
    фази(з, дані, культура)
    попередники(з, дані, культура)
    винос(з, дані, культура)
    сорти(з, дані, культура)
    речовини_ід, речовини_uuid = речовини(з, дані)
    атоми_kb(з, дані)
    препарати(з, дані, речовини_ід, {})
    обєкти = шкідливі(з, дані)
    ефективність(з, дані, речовини_uuid, обєкти)
    добрива(з, дані)
    ґрунти(з, дані)
    шкали_ff(з)
    ціни_ff(з)
    одиниці(з)
    джерела_бібліографія(з, дані)
    return з


if __name__ == "__main__":
    кількості = побудувати(sys.argv[1]).записати()
    for д, н in sorted(кількості.items()):
        print("%-24s %6d" % (д, н))
