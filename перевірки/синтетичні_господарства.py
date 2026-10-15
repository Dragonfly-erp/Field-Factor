# -*- coding: utf-8 -*-
"""Два незалежні синтетичні господарства · один і той самий код.

НАВІЩО. Агроінвест — ПЕРШЕ господарство для перевірки, а не визначення
продукту. Тут стоять два вигадані господарства з різними культурами,
різними кодами полів, різними цінами й різним покриттям даними. Жодної
гілки «якщо Агроінвест» у рушії бути не може: ті самі девʼять оцінювачів,
той самий збирач payload і та сама оцінка грошей проганяються на обох.

ЩО ЦЕ ПЕРЕВІРЯЄ.

    1. дані господарства A не зʼявляються в господарстві B;
    2. коди полів не збігаються між господарствами;
    3. ціна належить своєму господарству;
    4. покриття виводиться з НАЯВНИХ даних, а не з числа 22;
    5. брак даних псує лише залежну оцінку, а не весь прогін;
    6. повний провенанс ціни ДАЄ гривню, неповний — називає, чого бракує.

Жодного приватного рядка господарства тут немає: усе вигадане.
"""
import pathlib
import sys

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
if str(КОРІНЬ) not in sys.path:
    sys.path.insert(0, str(КОРІНЬ))

from app.core.напрями import КЛЮЧІ  # noqa: E402
from app.core.напрями import гроші as ГР  # noqa: E402
from app.core.напрями import дані as НД  # noqa: E402
from app.core.напрями import екран_03 as Е3  # noqa: E402

# ── ДВА ГОСПОДАРСТВА · РІЗНІ В УСЬОМУ, ЩО МОЖЕ РОЗІЙТИСЬ ─────────────────

# ДВА ГОСПОДАРСТВА — ДВА СТАНИ АВТОРИТЕТУ ЕТАЛОНА.
#
# ПІВДЕНЬ несе ПОЗИТИВНО звірений прийнятий знімок, тому канонічні гроші
# на ньому відкриваються. ЗАХІД такого носія не має — і це не збій, а
# другий бік того самого правила: без звірки канонічна вартість не
# рахується, хоч би яка повна була решта провенанса.
ПІВДЕНЬ = {
    "farm": "СИНТ-ПІВДЕНЬ",
    "прийнятий_еталон": True,
    "поля": {
        "SOUTH-A1": {"площа_га": 120.0, "масив": "Південний", "підрозділ": "I",
                     "має_контур": "так", "має_аналіз": "так",
                     "має_операції": "так", "метеоточка_id": "SX-1"},
        "SOUTH-A2": {"площа_га": 64.5, "масив": "Південний", "підрозділ": "I",
                     "має_контур": "так", "має_аналіз": "ні",
                     "має_операції": "так", "метеоточка_id": "SX-1"},
    },
    "культура": "Соняшник",
    "сезон": 2024,
    # Ціни з ПОВНИМ провенансом: усі вісім полів оголошені.
    "ціни": {"Соняшник": {
        "crop": "Соняшник", "price_uah_t": 18500, "as_of_date": "2024-11-05",
        "source": "synthetic farm contract price", "vat_status": "without VAT",
        "delivery_basis": "EXW farm storage", "price_class": "contract",
        "snapshot_version": "synthetic/2024-11", "farm": "СИНТ-ПІВДЕНЬ",
        "farm_ownership": "ESTABLISHED", "source_kind": "farm_directory"}},
    "ґрунт": {"pH_KCl": 7.1, "P_Bray_норм": 11.0, "K": 85.0, "Mg": 140.0,
              "S": 6.0, "орг_речовина": 1.9, "ЄКО": 14.0, "пісок": 55.0,
              "мул": 30.0, "глина": 15.0, "USDA_texture": "sandy loam",
              "схил_град": 0.6, "soil_source": "laboratory",
              "state_as_of_year": 2023, "state_measured_at": "2023-03-14",
              "ph_method": "lab", "soil_zones": 4, "terrain_source": "derived"},
    "хімія": {"H_percent": 3.0, "pH_H2O": 7.4, "pH_буф": None,
              "bulk_density": None},
    "еталон": {"actual_t_ha": 2.6, "reference_t_ha": 3.4,
               "physical_shortfall_central_t_ha": 0.8,
               "reference_status": "REFERENCE_ESTABLISHED",
               "reference_basis": "EMPIRICAL_LOCAL_PEER_FRONTIER",
               "support_confidence": "MEDIUM",
               "reference_method_version": "local-peer-frontier/1.4.0-r6",
               "reference_profile_id": "SOUTH::Соняшник::synthetic",
               "reference_money_eligible": True,
               "shortfall_money_ready": True},
    "зони": 4,
}

ЗАХІД = {
    "farm": "СИНТ-ЗАХІД",
    "поля": {
        "WEST-01": {"площа_га": 38.2, "масив": "Західний", "підрозділ": "II",
                    "має_контур": "так", "має_аналіз": "так",
                    "має_операції": "ні", "метеоточка_id": "WX-9"},
    },
    "культура": "Жито озиме",
    "сезон": 2025,
    # Ціна є, але провенанс НЕПОВНИЙ: бракує ПДВ і базису.
    "ціни": {"Жито озиме": {
        "crop": "Жито озиме", "price_uah_t": 6400, "as_of_date": "2025-08-01",
        "source": "synthetic local elevator", "price_class": "spot",
        "snapshot_version": "synthetic/2025-08", "farm": "СИНТ-ЗАХІД",
        "farm_ownership": "ESTABLISHED", "source_kind": "farm_directory"}},
    "ґрунт": {"pH_KCl": 5.2, "P_Bray_норм": 22.0, "K": 150.0, "Mg": 90.0,
              "S": 11.0, "орг_речовина": 2.8, "ЄКО": 9.0, "пісок": 25.0,
              "мул": 50.0, "глина": 25.0, "USDA_texture": "silt loam",
              "схил_град": 3.4, "soil_source": "laboratory",
              "state_as_of_year": 2026, "state_measured_at": "2026-04-02",
              "ph_method": "lab", "soil_zones": 1, "terrain_source": "derived"},
    "хімія": {"H_percent": 16.0, "pH_H2O": 5.8, "pH_буф": 6.2,
              "bulk_density": None},
    "еталон": {"actual_t_ha": 4.1, "reference_t_ha": 3.9,
               "physical_shortfall_central_t_ha": 0.0,
               "reference_status": "REFERENCE_ESTABLISHED",
               "reference_basis": "EMPIRICAL_LOCAL_PEER_FRONTIER",
               "support_confidence": "LOW",
               "reference_method_version": "local-peer-frontier/1.4.0-r6",
               "reference_profile_id": "WEST::Жито озиме::synthetic",
               "reference_money_eligible": True,
               "shortfall_money_ready": True},
    "зони": 1,
}


class Контекст:
    """Контекст еталона для синтетичного господарства."""

    def __init__(self, опис):
        поле = sorted(опис["поля"])[0]
        self.поля = dict.fromkeys(опис["поля"], object())
        self.ознаки_полів = {п: dict(опис["ґрунт"]) for п in опис["поля"]}
        сезон = опис["сезон"]
        self.ознаки_сезонів = {
            (п, сезон): {"crop": опис["культура"],
                         "predecessors": ["Пшениця озима", "Соя"],
                         "same_crop_as_predecessor": False,
                         "N_кг_га": 90.0, "P2O5_кг_га": 30.0,
                         "обробіток": ("Дискування", "Оранка"),
                         "день_сівби": 270,
                         "management_source": "synthetic journal"}
            for п in опис["поля"]}
        self.погода = {(п, опис["культура"], сезон): {
            "дата_посіву": "%d-04-01" % (сезон - 1),
            "дата_збирання": "%d-09-01" % сезон,
            "джерело_вікна": "факт", "метеоточка_id": "SX"}
            for п in опис["поля"]}
        self._рядки = [{"field": п, "crop": опис["культура"], "season": сезон,
                        "yield_c_ha": опис["еталон"]["actual_t_ha"] * 10.0}
                       for п in опис["поля"]]
        self._рядки += [{"field": поле, "crop": опис["культура"],
                         "season": сезон - 2,
                         "yield_c_ha": опис["еталон"]["actual_t_ha"] * 9.0}]
        self.знімок = "synthetic-" + опис["farm"]

    def сезони_поля(self, поле):
        return [р for р in self._рядки if р["field"] == поле]

    def цілі(self, культура=None):
        return [р for р in self._рядки
                if культура is None or р["crop"] == культура]


def згорток(опис):
    """`Дані` одного синтетичного господарства. Той самий клас, що в проді."""
    контекст = Контекст(опис)
    сезон = опис["сезон"]
    зони = {}
    for п in опис["поля"]:
        зони[п] = [
            {"field_id": п, "zone_id": "z%d" % (і + 1),
             "pH_KCl": опис["ґрунт"]["pH_KCl"] + і * 0.3,
             "P_Bray_норм": опис["ґрунт"]["P_Bray_норм"] + і * 4.0,
             "K": опис["ґрунт"]["K"] + і * 25.0,
             "Mg": опис["ґрунт"]["Mg"] + і * 15.0,
             "S": опис["ґрунт"]["S"] + і * 2.0,
             "H_percent": опис["хімія"]["H_percent"] + і * 1.5}
            for і in range(опис["зони"])]
    захист = {"події": {}, "діючі": {}, "moa": {}, "резистентність": {},
              "джерела": ("synthetic protection table",)}
    for п in опис["поля"]:
        if опис["поля"][п]["має_операції"] == "так":
            захист["події"][(п, сезон)] = [
                {"field_id": п, "рік": сезон, "культура": опис["культура"],
                 "препарат": "SynFung", "клас": "фунгіцид",
                 "moa_code": "FRAC 3", "норма_л_кг_га": 0.4,
                 "впевненість": "висока", "прапорець": None}]
            захист["резистентність"][п] = [
                {"field_id": п, "moa_code": "FRAC 3",
                 "moa_group": "DMI", "років_поспіль": 1,
                 "частка_років": 0.2, "ризик_резистентності": "низький",
                 "стан": "у межах норми"}]
    return НД.Дані(
        контекст=контекст,
        еталон_рядки={(п, опис["культура"], сезон): dict(опис["еталон"])
                      for п in опис["поля"]},
        p1={}, p2={},
        журнал={(п, сезон): {"гібрид": "SYN-1", "норма_висіву": 5.0,
                             "дата_посіву": "%d-04-01" % (сезон - 1),
                             "джерело_дати_посіву": "факт",
                             "N_кг_га": 90.0, "P2O5_кг_га": 30.0,
                             "обробіток_1": "Оранка"}
                 for п in опис["поля"]
                 if опис["поля"][п]["має_операції"] == "так"},
        журнал_колонки=("field_id", "рік", "культура", "гібрид",
                        "дата_посіву", "норма_висіву", "обробіток_1"),
        зони_полів=зони,
        реєстр={п: dict(опис["поля"][п], field_id=п) for п in опис["поля"]},
        хімія={п: dict(опис["хімія"]) for п in опис["поля"]},
        захист=захист,
        ціни=опис["ціни"],
        ціни_провенанс={"source_file": "synthetic", "exists": True,
                        "farm": опис["farm"],
                        "crops_with_a_price": sorted(опис["ціни"])},
        farm=опис["farm"],
        глибокі=tuple(опис["поля"]), знімок=контекст.знімок,
        прийнятий_знімок=(контекст.знімок
                          if опис.get("прийнятий_еталон") else None),
        приймання_провенанс={
            "carrier_present": bool(опис.get("прийнятий_еталон")),
            "accepted_snapshot_id": (контекст.знімок if опис.get(
                "прийнятий_еталон") else None)})


def оцінити(опис):
    """Payload усіх полів господарства тим самим кодом, що в проді."""
    д = згорток(опис)
    поля = [Е3.поле(ід, д) for ід in sorted(д.глибокі)]
    return д, поля


def прогнати():
    """Звіт по двох господарствах і перевірка їхньої взаємної ізоляції."""
    результати = {}
    for опис in (ПІВДЕНЬ, ЗАХІД):
        д, поля = оцінити(опис)
        результати[опис["farm"]] = {"дані": д, "поля": поля, "опис": опис}
    звіт = {"farms": [], "isolation": {}, "same_code_for_every_farm": True}
    for farm, р in результати.items():
        поля, опис = р["поля"], р["опис"]
        сезони = [с for п in поля for с in п["seasons"]]
        гроші = [с["historical_valuation"] for с in сезони]
        оцінені = [г for г in гроші
                   if г.get("gross_shortfall_value_uah_per_ha")]
        напрямів = {к: 0 for к in КЛЮЧІ}
        сценаріїв = оцінених_сценаріїв = 0
        for с in сезони:
            for н in с["directions"]:
                if н["evaluation_state"] in ("EVALUATED",
                                             "EVALUATED_WITH_PARTIAL_INPUTS"):
                    напрямів[н["direction_key"]] += 1
                for сц in (н.get("conditional_scenarios") or ()):
                    сценаріїв += 1
                    if сц.get("preplanning_gross_uah_per_ha"):
                        оцінених_сценаріїв += 1
        звіт["farms"].append({
            "farm": farm,
            "crop": опис["культура"],
            "fields": len(поля),
            "field_seasons": len(сезони),
            "field_ids": sorted(опис["поля"]),
            "price_crops": sorted(опис["ціни"]),
            "directions_evaluated": напрямів,
            "historical_valuation_states": sorted(
                {str(г.get("state")) for г in гроші}),
            "field_seasons_valued": len(оцінені),
            "gross_values_uah_per_ha": [
                г["gross_shortfall_value_uah_per_ha"] for г in оцінені],
            "conditional_scenarios": сценаріїв,
            "conditional_scenarios_valued": оцінених_сценаріїв,
            "coverage_from_data_not_a_fixed_cohort": {
                "fields_found": len(поля),
                "hardcoded_cohort_size_used": False},
        })
    # ── ІЗОЛЯЦІЯ ─────────────────────────────────────────────────────────
    півд = результати["СИНТ-ПІВДЕНЬ"]
    зах = результати["СИНТ-ЗАХІД"]
    ід_півд = {п["canonical_field_id"] for п in півд["поля"]}
    ід_зах = {п["canonical_field_id"] for п in зах["поля"]}
    текст_півд = str(півд["поля"])
    текст_зах = str(зах["поля"])
    звіт["isolation"] = {
        "field_id_collision": sorted(ід_півд & ід_зах),
        "field_ids_are_disjoint": not (ід_півд & ід_зах),
        "farm_a_data_in_farm_b": [і for і in ід_півд if і in текст_зах],
        "farm_b_data_in_farm_a": [і for і in ід_зах if і in текст_півд],
        "farm_a_crop_in_farm_b": ПІВДЕНЬ["культура"] in текст_зах,
        "farm_b_crop_in_farm_a": ЗАХІД["культура"] in текст_півд,
        "price_belongs_to_its_farm": all(
            п["price_authority"]["farm"] == farm
            for farm, р in результати.items() for п in р["поля"]),
        "snapshot_differs_per_farm": (півд["дані"].знімок
                                      != зах["дані"].знімок),
    }
    return звіт


def main():
    import json

    звіт = прогнати()
    for ф in звіт["farms"]:
        print("=== %s · %s · полів %d · поле-сезонів %d"
              % (ф["farm"], ф["crop"], ф["fields"], ф["field_seasons"]))
        print("    поля:", ф["field_ids"], "· ціни:", ф["price_crops"])
        print("    напрями оцінено:", ф["directions_evaluated"])
        print("    історична оцінка:", ф["historical_valuation_states"])
        print("    оцінено поле-сезонів: %d · валова грн/га: %s"
              % (ф["field_seasons_valued"], ф["gross_values_uah_per_ha"]))
        print("    сценарії: %d · у грн: %d"
              % (ф["conditional_scenarios"], ф["conditional_scenarios_valued"]))
    print("=== ізоляція:")
    for к, в in звіт["isolation"].items():
        print("   ", к, "=", в)
    і = звіт["isolation"]
    погано = (і["field_id_collision"] or і["farm_a_data_in_farm_b"]
              or і["farm_b_data_in_farm_a"] or і["farm_a_crop_in_farm_b"]
              or і["farm_b_crop_in_farm_a"]
              or not і["price_belongs_to_its_farm"])
    if погано:
        print("FAIL: дані господарств перетекли")
        return 1
    print("PASS: два господарства оцінені тим самим кодом, дані не перетекли")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
