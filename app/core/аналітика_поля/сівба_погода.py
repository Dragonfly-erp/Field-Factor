# -*- coding: utf-8 -*-
"""Адресний контекст «строк сівби × погода» з описового тесту A1.1.

Рядок поле-сезону підтверджує лише наявність двох значень для цього поля.
Когортний тест за культурою не є оцінкою впливу на це поле. Модуль не
рахує історичний чи майбутній ефект і не створює дію солвера.
"""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any


НАЗВА = "строк сівби × погода"
ЧИННИК = "строк_днів"
УМОВА = "волога_крит_мм_відхилення"
ФАКТОР = "сівба_погода"
МЕТОД = "A1.1"


def _hash(value: Any) -> str:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _число(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _рік(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.isdecimal():
        return int(value)
    return None


def _sha(value: str, name: str) -> None:
    if not isinstance(value, str) or len(value) != 64 or any(c not in "0123456789abcdef" for c in value):
        raise ValueError(f"{name}: потрібен перевірений sha256")


def _джерело(kind: str, pointer: str, subhash: str, file_sha: str, **extra: Any) -> dict[str, Any]:
    return {"source_id": hashlib.sha1(f"{kind}|дані/фактори.json|{pointer}".encode("utf-8")).hexdigest()[:16],
            "тип": kind, "шлях": "дані/фактори.json", "файл": "дані/фактори.json",
            "рядок_або_json_path": pointer, "json_pointer": pointer,
            "файл_sha256": file_sha, "підзначення_sha256": subhash,
            "підзапис_sha256": subhash, **extra}


def зібрати(
    шлях_факторів: str | Path,
    господарство: str,
    поле: str,
    сезон: int,
    культура: str,
    *,
    код_sha256: str,
) -> dict[str, Any]:
    """Зв'язати рядок поля з описовим тестом тієї ж культури.

    Читає локальний `дані/фактори.json`, щоб SHA файла не можна було
    підставити ззовні. Приватний вміст не передається назовні модулем.
    Повертає `factor`, `method`, `sources`, `dependencies`; поля об'єкта
    `factor` сумісні з `релевантність.побудувати_матрицю`.
    """
    if not all(isinstance(x, str) and x.strip() for x in (господарство, поле, культура)):
        raise ValueError("господарство, поле й культура обов'язкові")
    if not isinstance(сезон, int) or isinstance(сезон, bool) or сезон <= 0:
        raise ValueError("сезон: потрібен рік")
    _sha(код_sha256, "код_sha256")
    raw = Path(шлях_факторів).read_bytes()
    file_sha = hashlib.sha256(raw).hexdigest()
    data = json.loads(raw.decode("utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("рядки"), list) or not isinstance(data.get("поєднання"), list):
        raise ValueError("фактори.json: немає рядків або поєднань")
    rule = data.get("правило") or {}
    if not isinstance(rule, dict) or "поєднання — описові, без грошей" not in str(rule.get("сім_я_поправки") or ""):
        raise ValueError("фактори.json: не підтверджено описову методику поєднання")

    matches = [(i, row) for i, row in enumerate(data["рядки"])
               if isinstance(row, dict) and row.get("поле") == поле
               and _рік(row.get("рік")) == сезон and row.get("культура") == культура
               and row.get("рід") != "план"]
    if len(matches) > 1:
        raise ValueError("фактори.json: неоднозначний рядок поле-сезону")
    context_matches = [(i, row) for i, row in enumerate(data.get("контекстні_рядки") or [])
                       if isinstance(row, dict) and row.get("поле") == поле
                       and _рік(row.get("рік")) == сезон and row.get("культура") == культура
                       and row.get("рід") != "план"]
    if len(context_matches) > 1:
        raise ValueError("фактори.json: неоднозначний контекст поле-сезону")
    pair = [(i, test) for i, test in enumerate(data["поєднання"])
            if isinstance(test, dict) and test.get("культура") == культура
            and test.get("поєднання") == НАЗВА and test.get("чинник") == ЧИННИК
            and test.get("умова") == УМОВА]
    if len(pair) > 1:
        raise ValueError("фактори.json: неоднозначний тест поєднання")

    row_index, row = matches[0] if matches else (None, None)
    row_kind, row_pointer = "рядок_поле_сезону", "/рядки"
    if row is None and context_matches:
        row_index, row = context_matches[0]
        row_kind, row_pointer = "рядок_спостережного_контексту", "/контекстні_рядки"
    test_index, test = pair[0] if pair else (None, None)
    measured = bool(row and _число(row.get(ЧИННИК)) and _число(row.get(УМОВА)))
    has_observation = bool(row and (row.get("посів") or _число(row.get(ЧИННИК)) or _число(row.get(УМОВА))))
    source = []
    if row is not None:
        fields = ("поле", "рік", "культура", "рід", "посів", ЧИННИК, УМОВА)
        source.append(_джерело(row_kind, f"{row_pointer}/{row_index}",
                               _hash({k: row.get(k) for k in fields}), file_sha,
                               поля=list(fields)))
    if test is not None:
        source.append(_джерело("когортний_описовий_тест", f"/поєднання/{test_index}",
                               _hash(test), file_sha, метод="фактори.py:тест_поєднання"))
    source.append(_джерело("правило_описового_поєднання", "/правило/сім_я_поправки",
                           _hash(rule["сім_я_поправки"]), file_sha))

    if row is None:
        reason = "немає точного рядка цього поля, сезону й культури; когортний тест не переноситься на поле"
    elif not measured:
        reason = ("посів або погода спостерігаються, але немає обох придатних відхилень для поєднання"
                  if has_observation else "для цього поля-сезону немає спостережень строку сівби й погоди")
    elif test is None:
        reason = "немає описового когортного тесту саме для цієї культури й поєднання"
    else:
        reason = "когортний описовий тест не доводить індивідуальний вплив на поле; потрібна перевірка умов посіву"
    state = ("спостережний_контекст_поля" if measured else
             "частковий_спостережний_контекст_поля" if has_observation else "не_оцінено")
    finding_id = hashlib.sha1(f"{господарство}|{поле}|{сезон}|{ФАКТОР}".encode("utf-8")).hexdigest()[:16]
    dependencies = {
        "поле_сезон": source[0]["підзапис_sha256"] if row is not None else None,
        "когортний_тест": _hash(test) if test is not None else None,
        "правило": _hash(rule["сім_я_поправки"]),
        "код_виробника": код_sha256,
    }
    revision = _hash({"finding_id": finding_id, **dependencies})
    factor = {
        "factor_id": "сівба.строк_погода", "finding_id": finding_id, "revision": revision,
        "назва": НАЗВА, "стан": state, "напрям_впливу": "невідомо",
        "механізм": "умови сезону можуть змінювати зв'язок строку сівби з результатом; локальна причинність не встановлена",
        "керованість": "строк сівби керований; погода ні",
        "метод_id": МЕТОД, "method_id": МЕТОД,
        "стани_рішень": {
            "сівба": {"стан": "потрібні_дані", "чому": reason, "джерело": source},
            "водний_режим": {"стан": "потрібні_дані", "чому": reason, "джерело": source},
        },
        "значення_поля": ({k: row.get(k) for k in ("посів", ЧИННИК, УМОВА) if row.get(k) is not None}
                           if has_observation else None),
        "для_поля": None if has_observation else reason,
        "висновок": (test.get("висновок") if test and test.get("висновок") != "неможливо" else
                     None if has_observation else "неможливо"),
        "когортний_висновок": test.get("висновок") if test else None,
        "полів": (test.get("полів") if test else None),
        "поле_сезонів": (test.get("рядків") if test else None),
        "первинні_джерела": source,
        "історичний_вплив_т_га": None, "історичний_вплив_грн": None,
        "майбутній_ефект_т_га": None, "майбутній_ефект_грн": None,
        "пов'язані_дії": [], "напрями_рішень": ["сівба", "водний_режим"],
    }
    return {
        "factor": factor,
        "method": {"method_id": МЕТОД, "route": "фактори.py:тест_поєднання",
                   "status": "описовий_когортний_тест_без_числового_допуску",
                   "cohort_conclusion": test.get("висновок") if test else None,
                   "field_applicability": ("контекст_виміряно" if measured else
                                           "контекст_частково_спостережено" if has_observation else "не_підтверджено"),
                   "historical_effect_admitted": False,
                   "reason": "описове поєднання не обчислює т/га й не входить до числового відбору A1.1"},
        "sources": source,
        "dependencies": dependencies,
    }
