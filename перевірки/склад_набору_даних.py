# -*- coding: utf-8 -*-
"""Відтворюваний маніфест безособового складу набору даних.

Приватна сировина господарства лишається під ``робота/`` і не входить до Git.
Цей скрипт будує або звіряє лише безособовий версійований знімок популяцій,
площ і поле-років. Він не друкує та не записує ідентифікатори полів.

Звичайний запуск призначений лише для зручного неблокувального локального
огляду. Коли приватний зріз недоступний, він коректно виводить ``NOT RUN`` і
може завершитися з кодом 0. Це не PASS, не доказ приймання і не підстава
писати, що manifest перевірено.

Запуск:
  runtime/python.exe -X utf8 "перевірки/склад_набору_даних.py"
  runtime/python.exe -X utf8 "перевірки/склад_набору_даних.py" --вимагати-джерело
  runtime/python.exe -X utf8 "перевірки/склад_набору_даних.py" --записати

Режими:
  * без аргументів — convenience / non-blocking inspection. За відсутності
    приватних даних можливі ``NOT RUN`` і код 0; ``NOT RUN`` ніколи не
    записується як PASS і цей режим не є acceptance evidence;
  * ``--вимагати-джерело`` — acceptance mode. Авторитетне приватне джерело
    обов'язкове. Лише ``PASS`` разом із кодом 0 означає, що manifest звірено.
    Відсутність джерела або помилка звірки мають ненульовий код. Саме цей
    запуск обов'язковий для приймання та merge receipts, які заявляють
    перевірку складу набору даних проти фактичного приватного джерела;
  * ``--записати`` — дія регенерації/оновлення manifest, а не незалежне
    приймання. Використовується лише після перегляду зміни приватного джерела.

Для окремого локального work-root:
  FIELDFACTOR_WORK_ROOT=C:\\...\\робота runtime/python.exe -X utf8 ...
"""

from __future__ import annotations

import hashlib
import json
import os
import pathlib
import sys
from typing import Any


КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
МАНІФЕСТ = (КОРІНЬ / "docs" / "product" / "data" /
            "FIELDFACTOR_DATASET_COMPOSITION_MANIFEST_V1.json")
ПРИВАТНИЙ_ПАРАМЕТР = pathlib.Path("_АІК_звіт/pipeline/params/склад_бази.json")

if str(КОРІНЬ) not in sys.path:
    sys.path.insert(0, str(КОРІНЬ))
sys.stdout.reconfigure(encoding="utf-8")

from app.core import звіт_дані as ЗД  # noqa: E402


def _json(шлях: pathlib.Path) -> Any:
    return json.loads(шлях.read_text(encoding="utf-8"))


def _hash(значення: bytes | Any) -> str:
    if not isinstance(значення, bytes):
        значення = json.dumps(
            значення, ensure_ascii=False, sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
    return hashlib.sha256(значення).hexdigest()


def _корінь_даних() -> pathlib.Path:
    return pathlib.Path(os.environ.get("FIELDFACTOR_WORK_ROOT") or
                        (КОРІНЬ / "робота"))


def _значення(числа: dict[str, Any], ключ: str) -> Any:
    try:
        return числа[ключ]["значення"]
    except (KeyError, TypeError) as exc:
        raise RuntimeError("У приватному складі бази немає ключа: {}".format(ключ)) from exc


def _побудувати() -> tuple[dict[str, Any] | None, str | None]:
    корінь_даних = _корінь_даних()
    параметр = корінь_даних / ПРИВАТНИЙ_ПАРАМЕТР
    if not параметр.exists():
        return None, "приватний параметр не знайдено: {}".format(параметр)

    господарство = ЗД.господарство_зі_звітом(str(корінь_даних))
    if not господарство:
        return None, "у приватному work-root немає господарства зі звітом"
    дані = ЗД.зібрати(str(корінь_даних), господарство["ключ"])
    екран = ((дані.get("екрани") or {}).get("04") or {})
    вхід = екран.get("вхід_03") or {}
    поля = екран.get("поля") or []
    if not поля or not вхід:
        return None, "producer Screen 03 не повернув поле або вхідний payload"

    приватний = _json(параметр)
    числа = приватний.get("числа") or {}
    # Хешуємо лише джерельні байти та безособовий payload популяцій. Це дає
    # відтворювану identity зрізу без винесення поля, контуру чи запису в Git.
    snapshot = {
        "private_composition_parameters_sha256": _hash(параметр.read_bytes()),
        "screen_03_population_payload_sha256": _hash({
            "поля_продукту": вхід.get("поля_продукту"),
            "поля_з_історією_врожайності": вхід.get("поля_з_історією_врожайності"),
            "ядро_індексу_й_типу": вхід.get("ядро_індексу_й_типу"),
            "поглиблений_профіль": вхід.get("поглиблений_профіль"),
            "основні_блоки_всі_сезони": вхід.get("основні_блоки_всі_сезони"),
        }),
    }
    manifest = {
        "schema": "fieldfactor.dataset-composition-manifest/v1",
        "status": "VERSIONED PRODUCT SNAPSHOT / MACHINE-VERIFIED WHEN PRIVATE SOURCE IS AVAILABLE",
        "source_snapshot": snapshot,
        "period": {
            "completed_yield_history": "all harvested field-seasons; a season closes per field (DEC-058)",
            "partial_season": {
                "status": "unharvested fields join the history after their yield is recorded and recalculated",
            },
        },
        "populations": {
            "total_product_fields": {
                "count": вхід.get("поля_продукту"),
                "meaning": "all fields in the product registry",
            },
            "fields_with_yield_history": {
                "count": вхід.get("поля_з_історією_врожайності"),
                "meaning": "fields with at least one completed historical yield season",
            },
            "index_type_core": {
                "count": вхід.get("ядро_індексу_й_типу"),
                "meaning": "typed/index-eligible core; not the full product universe",
            },
            "deep_profile": {
                "count": вхід.get("поглиблений_профіль"),
                "meaning": "yield history + laboratory soil + partial operations history",
            },
            "strict_all_season_operations": {
                "count": вхід.get("основні_блоки_всі_сезони"),
                "meaning": "deep-profile fields with main operation blocks in every completed season; not a full journal claim",
            },
        },
        "field_years": {
            "completed_yield_history": _значення(числа, "поле_років"),
        },
        "area_ha": {
            "total_product_fields": _значення(числа, "площа_земельного_банку_га"),
            "fields_with_yield_history": _значення(числа, "площа_полів_у_розрахунку_га"),
            "deep_profile": вхід.get("га_поглибленого_профілю"),
        },
        "provenance": {
            "private_raw_data": "local work root only; never tracked",
            "private_composition_parameter": "робота/_АІК_звіт/pipeline/params/склад_бази.json",
            "population_producer": "app/core/звіт_дані.py → Screen 03 вхід_03",
            "verification_guard": "перевірки/склад_набору_даних.py",
            "contains": "aggregate non-identifying counts, area summaries and source snapshot identities only",
            "must_not_contain": "field IDs, geometries, raw operation rows or identity-linked laboratory records",
        },
    }
    return manifest, None


def main() -> int:
    write = "--записати" in sys.argv[1:]
    require_source = "--вимагати-джерело" in sys.argv[1:]
    expected, reason = _побудувати()
    if expected is None:
        print("NOT RUN · dataset composition manifest was not verified: {}".format(reason))
        return 1 if require_source or write else 0

    rendered = json.dumps(expected, ensure_ascii=False, indent=2) + "\n"
    if write:
        МАНІФЕСТ.parent.mkdir(parents=True, exist_ok=True)
        МАНІФЕСТ.write_text(rendered, encoding="utf-8")
        print("GENERATED · {}".format(МАНІФЕСТ.relative_to(КОРІНЬ)))
        return 0
    if not МАНІФЕСТ.exists():
        print("FAIL · tracked dataset composition manifest is missing: {}".format(
            МАНІФЕСТ.relative_to(КОРІНЬ)))
        return 1
    actual = _json(МАНІФЕСТ)
    if actual != expected:
        print("FAIL · tracked dataset composition manifest differs from authoritative local source")
        print("Run with --записати only after reviewing the private-source change.")
        return 1
    print("PASS · dataset composition manifest matches private source and Screen 03 producer")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
