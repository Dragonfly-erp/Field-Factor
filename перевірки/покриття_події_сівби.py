# -*- coding: utf-8 -*-
"""D2 E1a · покриття актуальних подій і дат на СПРАВЖНЬОМУ зрізі.

НАВІЩО ОКРЕМИЙ РАННЕР, А НЕ ТЕСТ. Критерій приймання E1a вимагає
відтворити покриття на живих приватних джерелах. Unittest, який без
приватних даних пропускається, прийманням не є: пропуск не дорівнює
`PASS`. Тому логіка селектора перевіряється синтетичними тестами
(`test_подія_сівби.py`), а цей раннер показує, що той самий селектор
дає на реальному знімку.

НАВІЩО ОКРЕМИЙ ФАЙЛ, А НЕ ПРАВКА ПРОГОНУ ЕКРАНА 03. `напрями_екрана_03`
є спільним продюсером Screen 03. E1a його не змінює й не переозначує:
тут він ТІЛЬКИ читається — звідти беруться чинний Y0, шлях рельєфу,
відпечаток прийнятого знімка й маскування кодів полів. Другої
класифікації завершеності цей файл не створює.

ПРИВАТНІСТЬ. Приватні дані відкриваються тільки на читання. У вивід
ідуть агрегати; у режимі `--поля` кожне поле зветься маскованим номером
за порядком у реєстрі. Перед друком вивід звіряється на залишки
справжніх кодів, і їхня наявність валить прогін.

НІЧОГО НЕ ПИШЕ без явного `--json`. Жодних тонн, гривень, штрафів,
вікон і рекомендацій тут не з'являється: числова придатність події на
цьому етапі `NOT_EVALUATED`.
"""
import argparse
import json
import os
import pathlib
import sys

КОРІНЬ_ПАКЕТА = pathlib.Path(__file__).resolve().parents[1]
if str(КОРІНЬ_ПАКЕТА) not in sys.path:
    sys.path.insert(0, str(КОРІНЬ_ПАКЕТА))

from app.core.напрями import дані as НД  # noqa: E402
from app.core.напрями import подія_сівби as ПС  # noqa: E402
from app.core.еталон import джерела as ДЖ  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")

# Контрольні величини перевіреного зрізу · ОРІЄНТИРИ, не константи методу.
#
# Інший знімок джерел має право дати інші числа. Тоді прогін друкує
# відмінність і вимагає пояснити її версією джерел, а не підганяє
# результат під очікування.
КОНТРОЛЬНІ = {
    "fields_in_registry": 133,
    "yield_rows_in_snapshot": 657,
    "fields_with_a_latest_terminal_event": 132,
    "latest_terminal_event_by_harvest_season": {"2025": 87, "2026": 45},
    "latest_events_with_a_factual_sowing_date": 22,
    "factual_date_crops": {"Пшениця озима": 18, "Горох": 4},
}


def _прогін_екрана():
    """Спільний продюсер Screen 03 · читається, не змінюється.

    Імпортується ліниво й за шляхом: тека `перевірки` не є пакетом, а
    другого визначення Y0, рельєфу чи маскування заводити не можна.
    """
    import importlib.util

    шлях = pathlib.Path(__file__).with_name("напрями_екрана_03.py")
    spec = importlib.util.spec_from_file_location(
        "ff_screen03_for_d2_coverage", шлях)
    модуль = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(модуль)
    return модуль


def зібрати(корінь, farm_id):
    """Факти для селектора · тими самими чинними механізмами."""
    ПР = _прогін_екрана()
    корінь = pathlib.Path(корінь)
    контекст = ДЖ.прочитати(корінь, farm_id, "", ПР.рельєф(корінь, farm_id),
                            (), ПР._y0())
    журнал, колонки = НД.журнал_операцій(корінь)
    сирі, сирі_колонки = НД.журнал_операцій_сирі(корінь)
    знімок, приймання = ПР.прийнятий_знімок_із_картотеки(корінь, farm_id)
    дані = НД.Дані(контекст, журнал=журнал, журнал_колонки=колонки,
                   журнал_сирі=сирі, farm=farm_id, знімок=контекст.знімок,
                   прийнятий_знімок=знімок, приймання_провенанс=приймання)
    носії = {
        "accepted_reference_snapshot": знімок,
        "accepted_snapshot_provenance": приймання,
        "journal_columns_match_raw_read": колонки == сирі_колонки,
        "source_state": {роль: {к: з.get(к) for к in
                                ("state", "record_count", "sha256")}
                         for роль, з in sorted(контекст.стан_джерел.items())},
    }
    return дані, ПР.маски(контекст), носії


def звірка(зведення):
    """Факт проти контрольних орієнтирів · без підгонки."""
    рядки = []
    for ключ, очікуване in КОНТРОЛЬНІ.items():
        фактичне = зведення.get(ключ)
        if isinstance(очікуване, dict):
            фактичне = {str(к): в for к, в in (фактичне or {}).items()}
        рядки.append({
            "metric": ключ, "control_value": очікуване,
            "observed_value": фактичне,
            "verdict": "MATCH" if фактичне == очікуване else "DIFFERS",
            "if_it_differs": ("пояснити версією джерел, не підганяти"
                             if фактичне != очікуване else None),
        })
    return рядки


def по_полях(дані, мапа):
    """Один рядок на поле · МАСКОВАНИЙ номер, без коду поля."""
    вихід = []
    for поле in дані.поля():
        вибір = ПС.вибрати(поле, дані)
        подія = вибір.get("latest_terminal_event") or {}
        вихід.append({
            "field": мапа.get(поле),
            "selection_state": вибір["selection_state"],
            "harvest_season": подія.get("harvest_season"),
            "crop": подія.get("crop"),
            "y0_status": подія.get("y0_status"),
            "d2_event_role": подія.get("d2_event_role"),
            "sowing_year": подія.get("sowing_year"),
            "sowing_year_state": подія.get("sowing_year_state"),
            "date_provenance_class": (подія.get("date_provenance") or {})
            .get("provenance_class"),
            "factual_sowing_date": вибір.get(
                "factual_sowing_date_is_available"),
            "no_factual_date_reason": вибір.get("no_factual_date_reason"),
            "predecessor_state": (подія.get("predecessor") or {}).get("state"),
            "event_area_state": (подія.get("area") or {}).get(
                "event_area_state"),
            "numeric_eligibility": вибір["numeric_eligibility"],
        })
    return вихід


def залишки_кодів(значення, мапа):
    """Чи лишився у виводі справжній код поля. Наявність — відмова."""
    текст = json.dumps(значення, ensure_ascii=False, default=str)
    return sorted(к for к in мапа if к in текст)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-root")
    parser.add_argument("--farm-id", default="FARM")
    parser.add_argument("--поля", action="store_true",
                        help="рядок на кожне поле з маскованим номером")
    parser.add_argument("--json", type=pathlib.Path,
                        help="зберегти звіт ПОЗА приватним коренем; "
                             "без цього прогін нічого не пише")
    args = parser.parse_args(argv)

    корінь = args.private_root or os.environ.get("FIELDFACTOR_WORK_ROOT")
    if not корінь:
        print("NOT RUN: потрібен --private-root або FIELDFACTOR_WORK_ROOT. "
              "Це НЕ PASS.")
        return 1
    if not pathlib.Path(корінь).is_dir():
        print("NOT RUN: приватного кореня немає: %s. Це НЕ PASS." % корінь)
        return 1

    try:
        дані, мапа, носії = зібрати(корінь, args.farm_id)
    except (FileNotFoundError, ValueError, KeyError,
            json.JSONDecodeError) as помилка:
        print("FAIL: %s: %s" % (type(помилка).__name__, помилка))
        return 1

    зведення = ПС.покриття(дані)
    звіт = {
        "runner": "d2-e1a-sowing-event-coverage/v1.0",
        "method_version": ПС.ВЕРСІЯ_ЧИТАННЯ,
        "farm_id": args.farm_id,
        "input_snapshot": дані.контекст.знімок,
        "carriers": носії,
        "coverage": зведення,
        "control_reconciliation": звірка(зведення),
        "numeric_eligibility": "NOT_EVALUATED",
        "private_data_was_only_read": True,
    }
    if args.поля:
        звіт["fields_masked"] = по_полях(дані, мапа)

    залишки = залишки_кодів(звіт, мапа)
    if залишки:
        print("FAIL: у звіті лишилися справжні коди полів: %d" % len(залишки))
        return 1

    текст = json.dumps(звіт, ensure_ascii=False, indent=2, default=str)
    print(текст)
    if args.json:
        шлях = pathlib.Path(args.json)
        if pathlib.Path(корінь) in шлях.resolve().parents:
            print("FAIL: --json не пише у приватний корінь")
            return 1
        шлях.parent.mkdir(parents=True, exist_ok=True)
        шлях.write_text(текст + "\n", encoding="utf-8")
        print("звіт збережено:", шлях)

    розбіжні = [р["metric"] for р in звіт["control_reconciliation"]
                if р["verdict"] == "DIFFERS"]
    if розбіжні:
        print("DIFFERS: %s — потрібне пояснення версією джерел"
              % ", ".join(розбіжні))
        return 2
    print("PASS: покриття відтворене за контрольними орієнтирами; "
          "числова придатність лишається NOT_EVALUATED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
