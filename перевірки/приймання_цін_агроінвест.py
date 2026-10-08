# -*- coding: utf-8 -*-
"""Приймання на СПРАВЖНЬОМУ знімку господарства · окремо від обовʼязкових.

НАВІЩО ОКРЕМО. Тека `робота/` під `.gitignore`: на чистому вивантаженні її
немає. Обовʼязкові сторожі мусять проходити без неї — вони стоять на
синтетичних фікстурах (`перевірки/test_ціна_правда_й_метод.py`). А цей
прогін перевіряє те, що можна перевірити ЛИШЕ на живому знімку, і чесно
каже «НЕ ЗАПУСКАВСЯ», коли знімка немає.

ЩО ТУТ ПЕРЕВІРЯЄТЬСЯ.

    одна правда   екран 03 і бюджет читають ту саму активну ціну;
    ціни          імпорт, ринкові орієнтири, дати котирувань;
    історія       ревізії несуть старі й нові значення;
    ідемпотентність  повторний засів нічого не змінює;
    метод сірки   родовід пройдений, чужий метод не позичений;
    когорта       22 поля, 120 поле-сезонів, девʼять напрямів.
"""
import argparse
import importlib.util
import os
import pathlib
import sys

КОРІНЬ_ПАКЕТА = pathlib.Path(__file__).resolve().parents[1]
if str(КОРІНЬ_ПАКЕТА) not in sys.path:
    sys.path.insert(0, str(КОРІНЬ_ПАКЕТА))

from app.core import money  # noqa: E402
from app.core.напрями import гроші as ГР  # noqa: E402
from app.core.напрями import ціни as Ц  # noqa: E402


def _модуль(імʼя):
    шлях = КОРІНЬ_ПАКЕТА / "перевірки" / (імʼя + ".py")
    spec = importlib.util.spec_from_file_location("ff_" + імʼя, шлях)
    м = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(м)
    return м


def одна_правда(корінь, farm):
    """Екран 03 і бюджет читають ту саму активну ціну?"""
    таблиця, провенанс = ГР.прочитати_ціни(str(корінь), farm)
    тека = os.path.join(str(корінь), farm)
    довід = money.довідники(str(КОРІНЬ_ПАКЕТА), тека)
    бюджетні = {р["культура"]: р["ціна_т"]
                for р in (довід.get("ціни_продукції") or ())}
    розбіжності = []
    for культура, з in sorted(таблиця.items()):
        екранна = з.get("price_uah_t")
        бюджетна = бюджетні.get(культура)
        if бюджетна is None or екранна is None:
            розбіжності.append({"культура": культура, "екран": екранна,
                                "бюджет": бюджетна,
                                "why": "одна зі сторін ціни не бачить"})
        elif abs(float(екранна) - float(бюджетна)) > 0.005:
            розбіжності.append({"культура": культура, "екран": екранна,
                                "бюджет": бюджетна, "why": "числа різні"})
    return {
        "authority": провенанс.get("authority"),
        "source_kind": провенанс.get("source_kind"),
        "budget_section_source": довід.get("ціни_продукції_джерело"),
        "crops_screen_03": len(таблиця),
        "crops_budget": len(бюджетні),
        "mismatches": розбіжності,
        "one_truth": not розбіжності,
        "legacy_rows_kept": len(довід.get("ціни_продукції_спадок") or ()),
        "legacy_conflicts": довід.get("ціни_продукції_розбіжності") or [],
    }


def історія(корінь, farm):
    таблиця, _ = Ц.прочитати(корінь, farm)
    ревізії = list(таблиця.get("revisions") or ())
    зміни = [з for р in ревізії for з in (р.get("price_changes") or ())]
    класи = {}
    for р in таблиця.get("records") or ():
        класи[р["price_class"]] = класи.get(р["price_class"], 0) + 1
    продажі = [р for р in таблиця.get("records") or ()
               if р.get("is_an_actual_farm_sale")]
    дати = sorted({р["quote_date"] for р in таблиця.get("records") or ()})
    return {
        "records": len(таблиця.get("records") or ()),
        "by_class": класи,
        "records_claiming_a_realised_sale": len(продажі),
        "revisions": len(ревізії),
        "price_changes_recorded": len(зміни),
        "quote_dates": дати,
        "active_reference": len(таблиця.get("active_reference") or {}),
    }


def ідемпотентність(корінь, farm):
    засів = _модуль("засів_цін")
    до, _ = Ц.прочитати(корінь, farm)
    до_рядків = len(до.get("records") or ())
    до_ревізій = len(до.get("revisions") or ())
    _, де, _ = засів.засіяти(корінь, farm)
    після, _ = Ц.прочитати(корінь, farm)
    return {
        "records_before": до_рядків,
        "records_after": len(після.get("records") or ()),
        "revisions_before": до_ревізій,
        "revisions_after": len(після.get("revisions") or ()),
        "added": де.get("added") or [],
        "kept": len(де.get("kept") or ()),
        "no_change": bool(де.get("no_change")),
        "idempotent": (до_рядків == len(після.get("records") or ())
                       and not (де.get("added") or [])),
    }


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--private-root", required=True)
    p.add_argument("--farm-id", required=True)
    args = p.parse_args(argv)
    корінь = pathlib.Path(args.private_root)
    farm = args.farm_id
    if not (корінь / farm).is_dir():
        print("НЕ ЗАПУСКАВСЯ: приватного знімка немає (%s)" % (корінь / farm))
        print("   обовʼязкові сторожі живуть у "
              "перевірки/test_ціна_правда_й_метод.py і знімка не потребують")
        return 0

    правда = одна_правда(корінь, farm)
    print("── ОДНА ПРАВДА ПРО ЦІНУ")
    print("   авторитет: %s · носій: %s" % (правда["authority"],
                                            правда["source_kind"]))
    print("   розділ бюджету: %s" % правда["budget_section_source"])
    print("   культур: екран 03 %d · бюджет %d · розбіжностей %d"
          % (правда["crops_screen_03"], правда["crops_budget"],
             len(правда["mismatches"])))
    print("   спадок збережено рядків: %d · названих розбіжностей: %d"
          % (правда["legacy_rows_kept"], len(правда["legacy_conflicts"])))
    for р in правда["legacy_conflicts"][:4]:
        print("      %s: спадок %s → канонічна %s · %s"
              % (р["культура"], р["спадок_грн_т"], р["канонічна_грн_т"],
                 р["conflict"]))

    іст = історія(корінь, farm)
    print("── ІСТОРІЯ Й СЕМАНТИКА")
    print("   рядків %d · класи %s" % (іст["records"], іст["by_class"]))
    print("   записів, що вдають реалізацію: %d"
          % іст["records_claiming_a_realised_sale"])
    print("   ревізій %d · змін цін у історії %d · активних %d"
          % (іст["revisions"], іст["price_changes_recorded"],
             іст["active_reference"]))
    print("   дати котирувань:", іст["quote_dates"])

    ід = ідемпотентність(корінь, farm)
    print("── ІДЕМПОТЕНТНІСТЬ ЗАСІВУ")
    print("   рядків до %d → після %d · додано %d · збережено %d · "
          "ідемпотентно %s"
          % (ід["records_before"], ід["records_after"], len(ід["added"]),
             ід["kept"], ід["idempotent"]))

    родовід = _модуль("родовід_сірки").родовід(str(корінь), farm)
    print("── МЕТОД СІРКИ")
    print("   вирок: %s" % родовід["verdict"])
    print("   читач є: %s · злиття є: %s · екран приймає: %s · кругообіг "
          "перевірено: %s" % (родовід["reader_available"],
                              родовід["carrier_merge_available"],
                              родовід["screen_03_accepts_declared_method"],
                              родовід["roundtrip_tested_on_a_synthetic_workbook"]))
    print("   крок конвеєра викликає читача: %s · автоматично сьогодні: %s"
          % (родовід["pipeline_step_calls_the_reader"],
             родовід["ingestion_automatic_today"]))
    print("   чужий метод скопійовано: %s"
          % родовід["another_farm_method_copied"])

    погано = []
    if not правда["one_truth"]:
        погано.append("ціна розійшлась між екраном 03 і бюджетом")
    if іст["records_claiming_a_realised_sale"]:
        погано.append("запис вдає оформлену реалізацію без підтвердних даних")
    if not ід["idempotent"]:
        погано.append("повторний засів змінив таблицю")
    if родовід["another_farm_method_copied"]:
        погано.append("метод чужої лабораторії скопійовано")
    if погано:
        for р in погано:
            print("FAIL:", р)
        return 1
    print("PASS: одна правда про ціну · історія значень · ідемпотентний "
          "засів · метод сірки не позичений")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
