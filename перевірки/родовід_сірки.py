# -*- coding: utf-8 -*-
"""Родовід методу сірки · від колонки протоколу до сценарію екрана 03.

ПИТАННЯ. Чи існує для проб Агроінвесту ВИТЯЖКА сірки — і якщо так, де вона
губиться між протоколом лабораторії та розрахунком.

ЛАНЦЮГ, ЯКИЙ ТУТ ПРОХОДИТЬСЯ ПОКРОКОВО.

    1 · колонка оригінального XLSX + рядок методів (рядок 4)
    2 · номер проби / поле / зона
    3 · нормалізований ґрунт.json
    4 · канонічне спостереження ґрунту
    5 · сумісність методу P01
    6 · сценарій відгуку екрана 03

ЧУЖИЙ МЕТОД НЕ ПОЗИЧАЄТЬСЯ. `app/core/lab.py` несе метод сірки «фосфатна
витяжка 500 ppm P», але його провенанс — протокол № 56667–56669 від
17.06.2026, господарство «Господарство Г», поле Ж 03. Це ІНША лабораторна
робота й ІНШЕ господарство. Переписати цей метод на проби Агроінвесту без
доказу означало б оголосити сумісність, якої ніхто не встановлював.
"""
import argparse
import io
import json
import os
import pathlib
import sys

КОРІНЬ_ПАКЕТА = pathlib.Path(__file__).resolve().parents[1]
if str(КОРІНЬ_ПАКЕТА) not in sys.path:
    sys.path.insert(0, str(КОРІНЬ_ПАКЕТА))

from app.core import intake_soil as ВГ_ІН  # noqa: E402
from app.core import lab as ЛАБ  # noqa: E402
from app.core.напрями import кількісно as КВ  # noqa: E402

# Оригінальні протоколи, названі Власником, розпізнаються за НОМЕРАМИ
# протоколу й датою. Юридичних назв підприємств тут немає: це дані
# господарства, а їм у відстежуваних файлах не місце.
НОМЕРИ_ПРОТОКОЛІВ = ("58008", "58057", "57314")
ОПИС_ОЧІКУВАНОГО = ("робочий зошит протоколу лабораторії з номерами %s, "
                    "аркуш «%%s», рядок методів %%d"
                    % " / ".join(НОМЕРИ_ПРОТОКОЛІВ))
# Підписи колонки сірки, які можуть стояти в носіях.
ПІДПИСИ_СІРКИ = ("Сірка, мг/кг", "Сірка", "S")


def _знайти(тека):
    """Робочі зошити протоколу в одній теці · без рекурсії по всьому диску."""
    знайдені = []
    try:
        імена = os.listdir(тека)
    except OSError:
        return знайдені
    for імʼя in імена:
        if not імʼя.lower().endswith(".xlsx"):
            continue
        if ("протокол" in імʼя.lower()
                or any(н in імʼя for н in НОМЕРИ_ПРОТОКОЛІВ)):
            знайдені.append(os.path.join(тека, імʼя))
    return знайдені


def _json(шлях):
    if not os.path.exists(шлях):
        return None
    with io.open(шлях, encoding="utf-8") as ф:
        return json.load(ф)


# Де конвеєр СПРАВДІ шукає протокол. Крок нормалізації ґрунту читає його не
# з картотеки, а з теки завантажень оператора, тому пошук лише в `робота/`
# давав неправдиву відповідь «протоколу немає».
ТЕКИ_ПРОТОКОЛУ = ("FIELDFACTOR_PROTOCOL_DIR", "USERPROFILE", "HOME")


def _теки_пошуку(корінь):
    теки = [str(корінь)]
    пряма = os.environ.get("FIELDFACTOR_PROTOCOL_DIR")
    if пряма:
        теки.append(пряма)
    домівка = os.environ.get("USERPROFILE") or os.environ.get("HOME")
    if домівка:
        теки.append(os.path.join(домівка, "Downloads"))
    return [т for т in теки if т and os.path.isdir(т)]


def крок_1_оригінал(корінь):
    """Оригінальний протокол: чи він є і що каже рядок методів."""
    знайдені = []
    for тека in _теки_пошуку(корінь):
        знайдені.extend(_знайти(тека))
    знайдені = sorted(set(знайдені))
    if False:
        for корінь_пошуку, _, файли in os.walk(корінь):
            pass
    # У звіт ідуть лише БАЗОВІ імена: приватний шлях нікуди не їде.
    крок = {
        "step": "1_ORIGINAL_PROTOCOL_COLUMN_AND_METHOD",
        "expected_file": ОПИС_ОЧІКУВАНОГО % (ВГ_ІН.АРКУШ_ПРОТОКОЛУ,
                                             ВГ_ІН.РЯДОК_МЕТОДІВ),
        "protocol_numbers": list(НОМЕРИ_ПРОТОКОЛІВ),
        "protocol_sheet": ВГ_ІН.АРКУШ_ПРОТОКОЛУ,
        "method_row": ВГ_ІН.РЯДОК_МЕТОДІВ,
        "reader": "app/core/intake_soil.py · протокол() + методи_проби()",
        "files_found": [os.path.basename(ш) for ш in знайдені],
        "present": bool(знайдені),
    }
    if not знайдені:
        крок.update({
            "sulfur_method_in_source": None,
            "state": "ORIGINAL_PROTOCOL_NOT_PRESENT_IN_THIS_REPOSITORY",
            "why": ("the reader can read the method row, but the original "
                    "workbook named by the Owner is not in the data tree: "
                    "only its CSV export is"),
        })
        return крок
    # Протокол є — читаємо метод сірки просто з нього.
    методи = []
    for шлях in знайдені:
        прочитане = ВГ_ІН.протокол(шлях)
        if not прочитане.get("гаразд"):
            методи.append({"file": os.path.basename(шлях),
                           "error": прочитане.get("чому")})
            continue
        for проба in прочитане.get("проби") or ():
            усі = ВГ_ІН.методи_проби(проба)
            for підпис, з in усі.items():
                if any(с.lower() in str(підпис).lower()
                       for с in ("сірка", "sulfur")) or підпис == "S":
                    методи.append({"file": os.path.basename(шлях),
                                   "sample": проба.get("лабораторний_ід"),
                                   "label": підпис, "method": з.get("метод"),
                                   "verdict": з.get("вирок")})
    крок.update({"sulfur_method_in_source": методи[:5],
                 "state": "ORIGINAL_PROTOCOL_READ"})
    return крок


def крок_2_носій_csv(корінь, farm):
    """Експорт CSV: чи він друкує метод хоч для сірки."""
    зразок = None
    тека = os.path.join(корінь, farm)
    if os.path.isdir(тека):
        for поле in sorted(os.listdir(тека)):
            шлях = os.path.join(тека, поле, "1_вхідні_дані")
            if not os.path.isdir(шлях):
                continue
            for імʼя in sorted(os.listdir(шлях)):
                if імʼя.lower().endswith(".csv") and "аналіз" in імʼя.lower():
                    зразок = os.path.join(шлях, імʼя)
                    break
            if зразок:
                break
    крок = {"step": "2_CSV_EXPORT_CARRIER", "file": зразок}
    if not зразок:
        крок.update({"state": "NO_CSV_EXPORT_FOUND"})
        return крок
    заголовок = io.open(зразок, encoding="utf-8-sig").readline().strip()
    колонки = заголовок.split(";")
    сірка = [(і + 1, к) for і, к in enumerate(колонки)
             if any(с in к for с in ("Сірка", "S,"))]
    фосфор = [(і + 1, к) for і, к in enumerate(колонки) if "Фосфор" in к]
    крок.update({
        "columns": len(колонки),
        "sulfur_column": сірка,
        "phosphorus_columns": фосфор,
        "method_row_present": False,
        "sulfur_method_in_carrier": None,
        "state": "CSV_EXPORT_PRINTS_NO_METHOD_ROW",
        "why": ("the export is a flat table: the phosphorus method survives "
                "only because it is written into the COLUMN NAME, and the "
                "sulfur column carries no method at all"),
    })
    return крок


def крок_3_нормалізований(корінь):
    """ґрунт.json: які методи доїхали до нормалізованого носія."""
    рядки = _json(os.path.join(корінь, "_АІК_база", "проміжне",
                               "ґрунт.json")) or []
    крок = {"step": "3_NORMALIZED_SOIL_JSON", "rows": len(рядки)}
    if not рядки:
        крок["state"] = "NO_NORMALIZED_SOIL_FILE"
        return крок
    ключі = sorted(рядки[0].keys())
    методи = [к for к in ключі if "method" in к.lower() or "метод" in к.lower()]
    з_сіркою = [р for р in рядки if р.get("S") is not None]
    крок.update({
        "keys": ключі,
        "method_keys_present": методи,
        "sulfur_values_present": len(з_сіркою),
        "sulfur_method_key_present": any("S_method" == к for к in ключі),
        "example": ({"zone_id": з_сіркою[0].get("zone_id"),
                     "field_id": з_сіркою[0].get("field_id"),
                     "sample_id": з_сіркою[0].get("sample_id"),
                     "протокол": з_сіркою[0].get("протокол"),
                     "дата_відбору": з_сіркою[0].get("дата_відбору"),
                     "S": з_сіркою[0].get("S"),
                     "P_method": з_сіркою[0].get("P_method")}
                    if з_сіркою else None),
        "state": ("SULFUR_VALUE_PRESENT_METHOD_ABSENT" if з_сіркою
                  else "NO_SULFUR_VALUES"),
    })
    return крок


def крок_4_чужий_метод():
    """lab.py: метод сірки є, але він належить ІНШОМУ протоколу."""
    профіль = ЛАБ.ПРОФІЛЬ
    сірка = ЛАБ.ПОКАЗНИКИ.get("S")
    return {
        "step": "4_ANOTHER_LABORATORY_PROFILE_IN_THE_CODEBASE",
        "module": "app/core/lab.py",
        "sulfur_method_declared_there": getattr(сірка, "метод", None),
        "method_status": getattr(сірка, "метод_статус", None),
        "profile_laboratory": профіль.get("лабораторія"),
        "profile_method_source": профіль.get("джерело_методів"),
        "belongs_to_agroinvest": False,
        "why_not_copied": ("the profile declares its methods come from "
                           "protocol 56667-56669 of 17.06.2026 for a "
                           "different farm and field; copying that method "
                           "onto AgroInvest samples would assert a "
                           "compatibility nobody established"),
        "state": "PRESENT_BUT_NOT_APPLICABLE_WITHOUT_PROOF",
    }


def крок_5_сумісність():
    """Що про сірку каже авторитет відгуку й ворота сумісності."""
    from app.core import відгук_ґрунту as ВГ

    пок = (ВГ.параметри()["показники"] or {}).get("S") or {}
    сум = КВ.сумісність_витяжки(пок)
    return {
        "step": "5_P01_METHOD_COMPATIBILITY",
        "response_authority": КВ.АВТОРИТЕТ_ҒРУНТУ,
        "authority_declares_extraction": пок.get("витяжка"),
        "compatibility": сум,
        "blocks": "the sulfur RESPONSE, not the sulfur measurement",
        "state": сум["method_compatibility"],
    }


def крок_6_сценарій(врожай_ц_га=30.0, культура="Горох", сірка=4.7561,
                    методи=None):
    """Що екран 03 робить зі сіркою після воріт сумісності."""
    ознаки = {"S": сірка, "ЄКО": 15.0}
    ознаки.update(методи or {})
    res = КВ.живлення_кількісно(ознаки, {}, культура, врожай_ц_га,
                                елементи=("S",), сезон=2026)
    рядок = res["indicators"][0]
    сцен = (res["scenarios"] or [None])[0]
    return {
        "step": "6_SCREEN_03_RESPONSE_SCENARIO",
        "crop": культура,
        "measured_s_mg_kg": рядок.get("measured"),
        "measurement_preserved": рядок.get("measurement_preserved"),
        "diagnostic_loss_c_ha": рядок.get("diagnostic_loss_c_ha"),
        "scenario_delta_y_t_ha": (сцен or {}).get("conditional_delta_y"),
        "method_compatible": (сцен or {}).get("method_compatible"),
        "is_a_marked_hypothesis": (сцен or {}).get("is_a_marked_hypothesis"),
        "valuation_eligible": (сцен or {}).get("valuation_eligible"),
        "blocked_reason": (сцен or {}).get("blocked_reason"),
        "hypothesis_assumption": (сцен or {}).get("hypothesis_assumption"),
        "state": ("CONDITIONAL_RESEARCH_HYPOTHESIS"
                  if (сцен or {}).get("is_a_marked_hypothesis")
                  else "METHOD_COMPATIBLE_RESPONSE"),
    }


def родовід(корінь, farm):
    кроки = [крок_1_оригінал(корінь), крок_2_носій_csv(корінь, farm),
             крок_3_нормалізований(корінь), крок_4_чужий_метод(),
             крок_5_сумісність()]
    # Метод для сценарію беремо з НОСІЯ, якщо він там є.
    приклад = (кроки[2].get("example") or {})
    методи = {к: в for к, в in приклад.items()
              if к.endswith("_method") and в}
    кроки.append(крок_6_сценарій(методи=методи))
    джерело_є = кроки[0]["present"]
    носій_несе = кроки[2].get("sulfur_method_key_present")
    return {
        "schema": "fieldfactor.sulfur-method-lineage/v1.0",
        "farm": farm,
        "steps": кроки,
        "method_present_in_source": джерело_є,
        "method_present_in_carrier": bool(носій_несе),
        # ЧЕСНО ПРО ПЕРЕНОС. Читач методів є, шлях до носія є, екран 03 цей
        # метод приймає — це перевірено синтетичним XLSX-кругообігом. Але
        # КРОК КОНВЕЄРА, який насправді пише `ґрунт.json`, живе в приватній
        # теці господарства й має власний цикл openpyxl: він цього читача
        # ще не викликає. Тому автоматичного переносу НЕМА, доки той крок
        # не під'єднають, і казати інакше було б неправдою.
        "reader_available": True,
        "carrier_merge_available": True,
        "screen_03_accepts_declared_method": True,
        "roundtrip_tested_on_a_synthetic_workbook": True,
        "pipeline_step_calls_the_reader": False,
        "pipeline_step": ("the private step that writes the normalized soil "
                          "carrier has its own openpyxl loop and sets "
                          "P_method by hand; it does not call intake_soil"),
        "ingestion_automatic_today": False,
        "what_is_needed": ("one call to intake_soil.методи_для_носія() plus "
                           "злити_методи() inside that private pipeline step, "
                           "with the original workbook present"),
        "verdict": ("SULFUR_METHOD_IN_SOURCE_NOT_YET_IN_CARRIER"
                    if джерело_є and not носій_несе else
                    "SULFUR_METHOD_AVAILABLE" if носій_несе else
                    "SULFUR_METHOD_NOT_ESTABLISHED_FOR_THIS_FARM"),
        "consequence": (
            "the protocol states the extraction and the connection is "
            "implemented and verified, but the carrier of the accepted data "
            "snapshot does not yet carry it: adopting it regenerates the "
            "soil carrier and therefore shifts the data-snapshot "
            "fingerprint, which invalidates the stored comparator profiles "
            "the reference and P2 chain are keyed to"
            if джерело_є and not носій_несе else
            "the measured value is preserved and the response is "
            "method-compatible" if носій_несе else
            "the measurement is preserved and the response stays an "
            "explicitly conditional research hypothesis"),
        "adoption_requires": (
            ["re-run the reference/comparator pipeline for the new data "
             "snapshot", "re-validate PR #47 artifacts against it"]
            if джерело_є and not носій_несе else []),
        "other_nutrients_unaffected": True,
        "another_farm_method_copied": False,
    }


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--private-root", required=True)
    p.add_argument("--farm-id", required=True)
    p.add_argument("--json", action="store_true")
    args = p.parse_args(argv)
    звіт = родовід(args.private_root, args.farm_id)
    if args.json:
        print(json.dumps(звіт, ensure_ascii=False, indent=2))
        return 0
    for к in звіт["steps"]:
        print("── %s" % к["step"])
        for ключ in ("files_found", "file", "sulfur_column",
                     "phosphorus_columns", "method_keys_present",
                     "sulfur_method_key_present", "sulfur_values_present",
                     "example", "sulfur_method_declared_there",
                     "profile_method_source", "authority_declares_extraction",
                     "measured_s_mg_kg", "scenario_delta_y_t_ha",
                     "method_compatible", "is_a_marked_hypothesis",
                     "valuation_eligible", "blocked_reason", "state", "why",
                     "why_not_copied"):
            if ключ in к and к[ключ] not in (None, [], {}):
                значення = к[ключ]
                if isinstance(значення, (dict, list)):
                    значення = json.dumps(значення, ensure_ascii=False)
                print("   %-34s %s" % (ключ, str(значення)[:150]))
    print("── ВИРОК: %s" % звіт["verdict"])
    if звіт.get("adoption_requires"):
        print("   щоб ухвалити:", "; ".join(звіт["adoption_requires"]))
    print("   метод у джерелі: %s · у носії: %s"
          % (звіт["method_present_in_source"], звіт["method_present_in_carrier"]))
    print("   чужий метод скопійовано:", звіт["another_farm_method_copied"])
    print("   наслідок:", звіт["consequence"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
