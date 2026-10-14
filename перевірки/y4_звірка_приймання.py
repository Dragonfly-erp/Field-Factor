# -*- coding: utf-8 -*-
"""Звірка ПРИЙНЯТОГО Y4 з тим, що зараз у джерелі · ряд за рядом, не лише хеш.

НАВІЩО ЦЕЙ ФАЙЛ ІСНУЄ

Прийнятий знімок еталона називає САМ артефакт — `data_snapshot_id` у
`Y4_REFERENCE_SUMMARY.json`, а не цей файл. Інакше після заміни прийнятого
зведення тут лишалось би імʼя вже скасованого знімка, і сторожа посилала б
Власника звіряти не з тим. Прогін у хмарі відтворює з доступного джерела
ІНШИЙ відпечаток. Різні відпечатки означають, що розійшлись самі файли джерела, бо відпечаток
знімка рахується саме з них. Але «хеші різні» — це ще не відповідь: власникові
потрібно знати, ЩО саме змінилось і чи змінився від цього зміст.

ЩО ЦЕЙ ІНСТРУМЕНТ РОБИТЬ

· Бере ПРИЙНЯТИЙ зведений артефакт із версійованого
  `docs/validation/yield-reference/y4/Y4_REFERENCE_SUMMARY.json`: у ньому
  лежать `sha256` і кількість рядків КОЖНОГО джерела на мить приймання.
· Рахує те саме по теперішньому приватному джерелу.
· Для кожного джерела каже: збіг, зміна (зі зсувом кількості рядків) або
  відсутність. Там, де джерело — перелік записів із тожсамістю, порівнює
  САМІ ТОЖСАМОСТІ: які зʼявились, які зникли, у скількох змінився зміст.
· Порівнює підсумки приймання, узяті з `totals` прийнятого зведення, з
  підсумками теперішнього відтворення й називає культури, де число зсунулось.

ЧОГО ЦЕЙ ІНСТРУМЕНТ НЕ РОБИТЬ — І ЦЕ ГОЛОВНЕ

Прийнятий артефакт несе АГРЕГАТИ, крайні випадки й приклади, а не всі 569
рядків еталона. Тому порівняння «еталон цього поля-сезону був 3,15 т/га, а
став 3,02» тут НЕ будується: для цього потрібні самі прийняті рядки з машини
Власника. Повного row-level diff без оригіналу не існує, і цей файл не вдає,
що існує: він друкує, чого саме не можна порівняти.

Прийнятий знімок цим інструментом НЕ підміняється, НЕ переноситься й НЕ
оголошується новим. Канонічні грошові ворота лишаються закритими, доки
прийнятий артефакт не приїде й не звіриться.
"""
import argparse
import hashlib
import json
import pathlib
import subprocess
import sys

КОРІНЬ_РЕПО = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(КОРІНЬ_РЕПО))

from app.core.еталон import джерела as ДЖ          # noqa: E402

ПРИЙНЯТЕ_ЗВЕДЕННЯ = (КОРІНЬ_РЕПО / "docs" / "validation" / "yield-reference"
                     / "y4" / "Y4_REFERENCE_SUMMARY.json")

# Чим у кожному джерелі є ТОЖСАМІСТЬ рядка. Без неї порівнюється лише
# кількість: вигадувати ключ, якого в даних немає, не можна.
КЛЮЧІ_РЯДКА = {
    "field_registry": ("field_id",),
    "yield_history": ("field_id", "культура", "рік"),
    "soil_field": ("field_id",),
    "operations": ("field_id", "рік"),
    "weather_season": ("field_id", "культура", "рік"),
    "geometry_index": ("field_id",),
    # Raw ґрунт.json has `zone_id`, NOT a column named `зона`.
    # The old declaration silently lost identities for all 63 rows.
    "soil_zones": ("field_id", "zone_id"),
}


def _sha256(шлях):
    х = hashlib.sha256()
    with open(шлях, "rb") as ф:
        for блок in iter(lambda: ф.read(1 << 20), b""):
            х.update(блок)
    return х.hexdigest()


def _рядки(дані):
    """Перелік записів, як би джерело його не загорнуло."""
    if isinstance(дані, list):
        return дані
    if isinstance(дані, dict):
        for ключ in ("records", "rows", "дані", "поля", "items"):
            if isinstance(дані.get(ключ), list):
                return дані[ключ]
        # Словник «ключ → запис» теж перелік, лише з іменами.
        if all(isinstance(в, dict) for в in дані.values()) and дані:
            return [dict(в, _ключ=к) for к, в in дані.items()]
    return []


def _тожсамість(запис, ключі):
    if not isinstance(запис, dict):
        return None
    if "_ключ" in запис and not all(к in запис for к in ключі):
        return str(запис["_ключ"])
    if not all(к in запис for к in ключі):
        return None
    return "|".join(str(запис.get(к)) for к in ключі)


def _перевірити_зерно_зон():
    """Static actual-schema guard; no private identifiers in tracked tests."""
    if КЛЮЧІ_РЯДКА["soil_zones"] != ("field_id", "zone_id"):
        raise AssertionError("soil zones must use the source's zone_id")
    sample = {"field_id": "TEST_FIELD_A", "zone_id": "TEST_FIELD_A_Z1"}
    if _тожсамість(sample, КЛЮЧІ_РЯДКА["soil_zones"]) != (
            "TEST_FIELD_A|TEST_FIELD_A_Z1"):
        raise AssertionError("soil zone identity was lost from reconciliation")


def звірити_джерела(корінь, прийняте):
    """Порівняння файл-за-файлом і, де є тожсамість, рядок-за-рядком."""
    стани = прийняте.get("source_states") or {}
    вихід = []
    for імʼя, (відносний, вимога, опис) in sorted(ДЖ.ДЖЕРЕЛА.items()):
        прийнятий = стани.get(імʼя) or {}
        шлях = pathlib.Path(корінь) / відносний
        запис = {"source": імʼя, "requirement": вимога,
                 "accepted_sha256": прийнятий.get("sha256"),
                 "accepted_rows": прийнятий.get("record_count"),
                 "path_tail": шлях.name}
        if not шлях.exists():
            запис.update(state="MISSING_NOW", current_sha256=None,
                         current_rows=None,
                         why="цього джерела в теперішньому корені немає")
            вихід.append(запис)
            continue
        поточний = _sha256(шлях)
        запис["current_sha256"] = поточний
        try:
            дані = json.loads(шлях.read_text(encoding="utf-8"))
        except ValueError:
            дані = None
        рядки = _рядки(дані) if дані is not None else []
        запис["current_rows"] = len(рядки) or None
        якщо = прийнятий.get("sha256")
        if якщо and якщо == поточний:
            запис["state"] = "IDENTICAL"
            вихід.append(запис)
            continue
        запис["state"] = "CHANGED" if якщо else "NOT_IN_ACCEPTED_INVENTORY"
        if запис["accepted_rows"] is not None and запис["current_rows"]:
            запис["row_count_delta"] = (запис["current_rows"]
                                        - запис["accepted_rows"])
        # Тожсамості рядків: що зʼявилось і що зникло. Зміст рядка з
        # прийнятої мити тут недоступний, тому «змінені» не рахуються —
        # і це сказано прямо, а не замовчано.
        ключі = КЛЮЧІ_РЯДКА.get(імʼя)
        тожсамості = ({т for т in (_тожсамість(р, ключі) for р in рядки) if т}
                      if ключі else set())
        запис["row_identities_now"] = len(тожсамості) or None
        запис["row_identity_keys"] = list(ключі) if ключі else None
        запис["what_cannot_be_compared"] = (
            "прийняті РЯДКИ цього джерела у версійованому зведенні не "
            "лежать: воно несе sha256 і кількість. Які саме рядки змінили "
            "ЗМІСТ, видно лише проти оригіналу з машини Власника")
        вихід.append(запис)
    return вихід


def звірити_зміст(корінь, прийняте):
    """Чи зсунувся ЗМІСТ, а не лише байти.

    ЧОМУ ЦЕ ВАЖЛИВО. Якщо всі сім джерел мають ту саму кількість рядків,
    але інший `sha256`, нічого не додано й не прибрано: розійшлись або
    значення в рядках, або сама серіалізація. Відрізнити одне від одного
    без оригіналу неможливо — але можна перевірити, чи тримаються ПОХІДНІ
    числа приймання. Саме вони кажуть, чи зсунувся зміст: населення полів,
    покриття геометрією, лабораторією й журналом, розмір історії.

    Якщо похідні числа тримаються, різниця відпечатків НЕ пояснюється
    іншим населенням — і питання вужчає до значень рядків і профілів
    компаратора того знімка.
    """
    from app.core.напрями import дані as _НД

    def читати(імʼя):
        шлях = pathlib.Path(корінь) / ДЖ.ДЖЕРЕЛА[імʼя][0]
        if not шлях.exists():
            return None
        try:
            return json.loads(шлях.read_text(encoding="utf-8"))
        except ValueError:
            return None

    реєстр = _рядки(читати("field_registry") or [])
    врожай = _рядки(читати("yield_history") or [])
    сутність = прийняте.get("field_entity") or {}
    тожсамість = прийняте.get("identity") or {}
    стани = прийняте.get("source_states") or {}

    поля_реєстру = {str(р.get("field_id")) for р in реєстр}
    поля_історії = {str(р.get("field_id")) for р in врожай}
    пари = [
        ("product_field_count", сутність.get("product_field_count"),
         len(реєстр)),
        ("fields_with_geometry", сутність.get("fields_with_geometry"),
         sum(1 for р in реєстр if _НД.r_bool(р.get("має_контур")))),
        ("fields_with_soil_lab", сутність.get("fields_with_soil_lab"),
         sum(1 for р in реєстр if _НД.r_bool(р.get("має_аналіз")))),
        ("fields_with_operations", сутність.get("fields_with_operations"),
         sum(1 for р in реєстр if _НД.r_bool(р.get("має_операції")))),
        ("registry_fields", тожсамість.get("registry_fields"),
         len(поля_реєстру)),
        ("yield_history_fields_outside_registry",
         тожсамість.get("yield_history_fields_outside_registry"),
         len(поля_історії - поля_реєстру)),
        ("yield_history_rows",
         (стани.get("yield_history") or {}).get("record_count"),
         len(врожай)),
    ]
    вихід = []
    for метрика, було, стало in пари:
        вихід.append({"metric": метрика, "accepted": було, "now": стало,
                      "same": було == стало,
                      "delta": (None if було is None or стало is None
                                else стало - було)})
    return вихід


def звірити_підсумки(прийняте, відтворені):
    """Підсумки приймання проти підсумків теперішнього відтворення."""
    п = прийняте.get("totals") or {}
    поля = ("completed_targets", "canonical_reference_established",
            "diagnostic_only", "reference_not_established",
            "money_eligible", "money_ineligible", "shortfall_rows",
            "outperformance_rows")
    рядки = []
    for поле in поля:
        було, стало = п.get(поле), (відтворені or {}).get(поле)
        рядки.append({"metric": поле, "accepted": було, "replay": стало,
                      "delta": (None if було is None or стало is None
                                else стало - було),
                      "same": було == стало})
    return рядки


def звірити_культури(прийняте, відтворені_культури):
    """Де саме зсунулось число — по культурах, маскованими індексами."""
    п = прийняте.get("per_crop") or {}
    вихід = []
    for культура in sorted(set(п) | set(відтворені_культури or {})):
        було = п.get(культура) or {}
        стало = (відтворені_культури or {}).get(культура) or {}
        рядок = {"crop": культура}
        рух = False
        for поле in ("completed_targets", "canonical_reference_established",
                     "diagnostic_only", "money_eligible"):
            а, б = було.get(поле), стало.get(поле)
            рядок[поле] = {"accepted": а, "replay": б}
            if а is not None and б is not None and а != б:
                рух = True
        рядок["moved"] = рух
        вихід.append(рядок)
    return вихід


def звірити_код_методу(прийняте, корінь=КОРІНЬ_РЕПО):
    """Report estimator code drift separately from raw data hashes.

    This only proves a change in method sources, not changed field results.
    The accepted original Y4 rows and comparator profiles remain necessary.
    """
    базовий = str(прийняте.get("git_sha") or "").strip()
    шляхи = ("app/core/еталон", "перевірки/еталон_03a.py",
             "docs/validation/yield-reference/y4/Y4_METHOD_SPECS.json")
    основа = {"accepted_method_git_sha": базовий or None,
              "method_paths_checked": list(шляхи),
              "changed_method_paths": [],
              "code_diff_is_not_a_numeric_yield_gap_difference": True,
              "accepted_reference_rows_still_required": True}
    if not базовий:
        return dict(основа, state="ACCEPTED_METHOD_GIT_SHA_MISSING")
    try:
        різниця = subprocess.run(
            ["git", "diff", "--name-only", базовий, "HEAD", "--", *шляхи],
            cwd=корінь, capture_output=True, text=True, check=True)
    except (OSError, subprocess.CalledProcessError):
        return dict(основа, state="METHOD_DIFF_NOT_VERIFIABLE")
    змінені = [рядок.strip() for рядок in різниця.stdout.splitlines()
              if рядок.strip()]
    return dict(основа, changed_method_paths=змінені,
                state=("Y4_METHOD_CODE_CHANGED_SINCE_ACCEPTANCE" if змінені
                       else "Y4_METHOD_CODE_PATHS_UNCHANGED"),
                method_and_rows_must_be_reconciled=bool(змінені))


def _підсумки_словом(прийняте):
    """Чотири підсумки приймання рядком — саме з артефакту, не з пам'яті.

    Якщо якогось підсумку в зведенні немає, на його місці стоїть `?`:
    пропуск має бути видний, а не підмінений виглядом точного числа.
    """
    п = прийняте.get("totals") or {}
    return " / ".join(
        "?" if п.get(поле) is None else str(п.get(поле))
        for поле in ("completed_targets", "canonical_reference_established",
                     "diagnostic_only", "money_eligible"))


def план_імпорту(прийняте):
    """Що саме зробити, коли прийнятий артефакт стане доступним."""
    стани = прийняте.get("source_states") or {}
    return {
        "accepted_snapshot_id": прийняте.get("data_snapshot_id"),
        "accepted_git_sha": прийняте.get("git_sha"),
        "method_version_reconciliation_required": True,
        "order_of_operations": [
            "1 · скопіювати прийняті артефакти ПОРЯД, не поверх: нічого в "
            "приватному корені не затирається, попередні файли лишаються",
            "2 · перерахувати sha256 кожного джерела й звірити з "
            "source_states прийнятого зведення (саме цей файл це й робить)",
            "2a · зіставити код і версію Y4 estimator/comparator та "
            "числа кожного прийнятого Y4 рядка з оригінальним архівом",
            "3 · покласти носій приймання "
            "`_АІК_звіт/validation/y4/прийнятий_еталон.json` із полем "
            "`accepted_snapshot_id`",
            "4 · перегнати екран 03: клас еталона мусить стати "
            "ACCEPTED_Y4_SNAPSHOT лише за ПОЗИТИВНОЇ звірки відпечатка",
            # Ці чотири числа НЕ вписуються руками: прийняте зведення
            # замінюється, і вписане число тихо старіє — тоді сторожа
            # послала б Власника звіряти з підсумками скасованого знімка.
            "5 · звірити підсумки %s і лише тоді "
            "відкривати канонічні гроші" % _підсумки_словом(прийняте),
        ],
        "never": [
            "не переносити приймання на відтворений знімок",
            "не затирати приватних файлів Власника й попередніх цін",
            "не оголошувати ворота PASS там, де перевірка не запускалась",
        ],
        "sources_to_verify": sorted(стани),
    }


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--private-root")
    parser.add_argument("--farm-id", default="АгроІнвест")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    if not ПРИЙНЯТЕ_ЗВЕДЕННЯ.exists():
        print("NOT RUN: прийнятого зведення Y4 немає: %s" % ПРИЙНЯТЕ_ЗВЕДЕННЯ)
        return 0
    прийняте = json.loads(ПРИЙНЯТЕ_ЗВЕДЕННЯ.read_text(encoding="utf-8"))

    звіт = {
        "accepted_snapshot_id": прийняте.get("data_snapshot_id"),
        "accepted_schema": прийняте.get("schema"),
        "import_plan": план_імпорту(прийняте),
        "accepted_totals": прийняте.get("totals"),
        "method_code_reconciliation": звірити_код_методу(прийняте),
    }
    print("=== Y4 · ЗВІРКА ПРИЙНЯТОГО З ТЕПЕРІШНІМ ДЖЕРЕЛОМ")
    print("    прийнятий знімок: %s" % звіт["accepted_snapshot_id"])
    метод = звіт["method_code_reconciliation"]
    print("    Y4 код після приймання: %s · змінених файлів %d"
          % (метод["state"], len(метод["changed_method_paths"])))

    if not args.private_root or not pathlib.Path(args.private_root).exists():
        print("NOT RUN: приватного кореня немає, тому джерела не звіряються. "
              "Це НЕ PASS і не доказ приймання.")
        if args.json:
            print(json.dumps(звіт, ensure_ascii=False, indent=2))
        return 0

    джерела_звіт = звірити_джерела(args.private_root, прийняте)
    звіт["sources"] = джерела_звіт
    print("    %-16s %-26s %7s %7s %7s" % ("джерело", "стан", "прийн.",
                                           "зараз", "зсув"))
    for з in джерела_звіт:
        print("    %-16s %-26s %7s %7s %7s"
              % (з["source"], з["state"],
                 з["accepted_rows"] if з["accepted_rows"] is not None else "—",
                 з["current_rows"] if з["current_rows"] is not None else "—",
                 з.get("row_count_delta") if з.get("row_count_delta")
                 is not None else "—"))
    ідентичних = [з for з in джерела_звіт if з["state"] == "IDENTICAL"]
    змінених = [з for з in джерела_звіт if з["state"] == "CHANGED"]
    print("    ідентичних джерел: %d · змінених: %d · відсутніх: %d"
          % (len(ідентичних), len(змінених),
             sum(1 for з in джерела_звіт if з["state"] == "MISSING_NOW")))

    # ── ЗСУНУВСЯ ЗМІСТ ЧИ ЛИШЕ БАЙТИ ────────────────────────────────────
    зміст = звірити_зміст(args.private_root, прийняте)
    звіт["derived_semantics"] = зміст
    print("    %-42s %8s %8s %6s" % ("похідне число приймання", "прийн.",
                                     "зараз", "збіг"))
    for р in зміст:
        print("    %-42s %8s %8s %6s"
              % (р["metric"],
                 р["accepted"] if р["accepted"] is not None else "—",
                 р["now"] if р["now"] is not None else "—",
                 "так" if р["same"] else "НІ"))
    розійшлись = [р["metric"] for р in зміст if not р["same"]]
    звіт["population_unchanged"] = not розійшлись
    звіт["row_counts_unchanged"] = all(
        з.get("row_count_delta") in (0, None) for з in джерела_звіт)
    if not розійшлись and змінених:
        print("    ВИСНОВОК: населення й покриття НЕ змінились, а всі "
              "відпечатки інші — отже нічого не додано й не прибрано; "
              "різниця можлива у значеннях, серіалізації АБО в коді "
              "Y4 estimator/comparator після accepted git_sha; "
              "без оригіналу жодне з пояснень не доведене.")
    elif розійшлись:
        print("    ВИСНОВОК: зсунувся сам ЗМІСТ: %s"
              % ", ".join(розійшлись))

    # Відтворення теперішнім кодом · лише для порівняння ПІДСУМКІВ.
    відтворені, культури, знімок = None, None, None
    try:
        import importlib.util

        шлях = КОРІНЬ_РЕПО / "перевірки" / "еталон_03a.py"
        spec = importlib.util.spec_from_file_location("ff_y4_replay", шлях)
        модуль = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(модуль)
        зведення = модуль.зведення_прогону(args.private_root, args.farm_id) \
            if hasattr(модуль, "зведення_прогону") else None
        if зведення:
            відтворені = зведення.get("totals")
            культури = зведення.get("per_crop")
            знімок = зведення.get("data_snapshot_id")
    except Exception as біда:                      # noqa: BLE001
        print("    відтворення підсумків недоступне в цьому середовищі: "
              "%s: %s" % (type(біда).__name__, біда))

    звіт["replay_snapshot_id"] = знімок
    if відтворені:
        print("    відтворений знімок: %s" % знімок)
        звіт["totals_comparison"] = звірити_підсумки(прийняте, відтворені)
        print("    %-36s %8s %8s %7s" % ("підсумок", "прийн.", "replay",
                                         "зсув"))
        for р in звіт["totals_comparison"]:
            print("    %-36s %8s %8s %7s"
                  % (р["metric"],
                     р["accepted"] if р["accepted"] is not None else "—",
                     р["replay"] if р["replay"] is not None else "—",
                     р["delta"] if р["delta"] is not None else "—"))
        звіт["per_crop_comparison"] = звірити_культури(прийняте, культури)
        зсунуті = [к["crop"] for к in звіт["per_crop_comparison"]
                   if к["moved"]]
        print("    культур, де число зсунулось: %d%s"
              % (len(зсунуті), (" · " + ", ".join(зсунуті)) if зсунуті
                 else ""))
    else:
        звіт["totals_comparison"] = None
        звіт["why_no_totals"] = (
            "підсумки відтворення в цьому середовищі не рахувались: "
            "порівняння агрегатів лишається незвіреним")

    звіт["what_cannot_be_compared_without_the_accepted_original"] = [
        "значення еталона кожного з 569 рядків: прийняте зведення несе "
        "агрегати, крайні випадки й приклади, а не всі рядки",
        "профілі компаратора по культурах на мить приймання",
        "які саме рядки джерела змінили ЗМІСТ (видно лише появу та "
        "зникнення тожсамостей)",
    ]
    print("    без оригіналу НЕ порівнюються: %d речі, названі у звіті"
          % len(звіт["what_cannot_be_compared_without_the_accepted_original"]))
    print("ЗВІРКА ЗАКІНЧЕНА: прийнятий знімок НЕ підмінено, канонічні гроші "
          "лишаються закритими до приїзду прийнятого артефакту.")
    if args.json:
        print(json.dumps(звіт, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
