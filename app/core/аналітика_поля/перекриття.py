"""Журнал пар історичних ефектів FieldFactor (R13, блок 3).

Порівняння не є доказом причинності або числовою моделлю взаємодії. Поки
незалежність і спосіб поєднання не встановлено, окремі т/га і гривні
залишаються окремими. Розрив до медіани не є сумою ефектів.
"""

from __future__ import annotations

import hashlib
import json
import math
from collections import Counter
from collections.abc import Mapping, Sequence
from typing import Any


СХЕМА = "fieldfactor.effect-overlap/v1"
ІСТОРИЧНІ = frozenset({"обмеження", "перевага"})


def _число(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _текст(value: Any) -> str | None:
    value = str(value).strip() if value is not None else ""
    return value or None


def _тип(оцінка: Mapping[str, Any]) -> str:
    if оцінка.get("method_id") == "A1.8":
        return "історичний_модельний_контраст"
    питання = _текст(оцінка.get("питання"))
    if питання in ІСТОРИЧНІ:
        return "історичний_вплив"
    if питання == "відставання":
        return "порівняльний_розрив"
    if питання == "резерв":
        return "сценарій_зміни_умов"
    if питання == "витрати":
        return "витрати"
    return "якісний_або_невизначений"


def _напрям(value: Any) -> str:
    if not _число(value):
        return "без_числа"
    if value > 0:
        return "обмеження"
    if value < 0:
        return "перевага"
    return "нейтрально"


def _id(оцінка: Mapping[str, Any], контекст: Mapping[str, Any]) -> str:
    given = _текст(оцінка.get("effect_id"))
    if given:
        return given
    # Значення й людське пояснення не входять: ревізія числа не міняє ідентичність.
    subject = оцінка.get("finding_id") or оцінка.get("чинник") or оцінка.get("factor_id")
    key = {"поле": контекст.get("поле"), "сезон": оцінка.get("сезон", контекст.get("сезон")),
           "культура": оцінка.get("культура", контекст.get("культура")),
           "finding_id": оцінка.get("finding_id"), "factor_id": оцінка.get("чинник") or оцінка.get("factor_id"),
           "method_id": оцінка.get("method_id"), "питання": оцінка.get("питання"),
           "база": оцінка.get("база_id") or оцінка.get("база"), "назва_без_коду": оцінка.get("що") if not subject else None,
           "площа_id": оцінка.get("площа_id")}
    raw = json.dumps(key, ensure_ascii=False, sort_keys=True, default=str).encode("utf-8")
    return "eff-" + hashlib.sha1(raw).hexdigest()[:16]


def _нормалізувати(оцінка: Mapping[str, Any], контекст: Mapping[str, Any]) -> dict[str, Any]:
    т_га = оцінка.get("т_га")
    частка = оцінка.get("контраст_частка")
    напрям = _напрям(т_га if _число(т_га) else частка)
    тип = _тип(оцінка)
    return {"effect_id": _id(оцінка, контекст), "тип": тип, "напрям": напрям,
            "т_га": т_га if _число(т_га) else None,
            **({"контраст_частка": частка} if _число(частка) else {}),
            "грн_га": оцінка.get("грн_га") if _число(оцінка.get("грн_га")) else None,
            "грн": оцінка.get("грн") if _число(оцінка.get("грн")) else None,
            "база": _текст(оцінка.get("база_id") or оцінка.get("база")),
            "предмет": _текст(оцінка.get("чинник") or оцінка.get("factor_id")),
            "культура": _текст(оцінка.get("культура", контекст.get("культура"))),
            "сезон": оцінка.get("сезон", контекст.get("сезон")),
            "одиниця": _текст(оцінка.get("одиниця")) or ("частка" if _число(частка) and not _число(т_га) else "т/га"),
            "площа_id": _текст(оцінка.get("площа_id")),
            "механізм_id": _текст(оцінка.get("механізм_id")),
            "перекриття_id": _текст(оцінка.get("перекриття_id") or оцінка.get("перекриття")),
            "група_свідчень": _текст(оцінка.get("група_свідчень")),
            "включає_ефекти": tuple(оцінка.get("включає_ефекти") or ()),
            "доказ_незалежності": dict(оцінка.get("доказ_незалежності") or {}),
            "походження": {"method_id": оцінка.get("method_id"),
                           "finding_id": оцінка.get("finding_id"),
                           "revision": оцінка.get("revision"),
                           "джерела": [x.get("назва") for x in оцінка.get("джерела") or [] if isinstance(x, Mapping)]},
            "статус_обліку": "окремо_без_суми" if тип == "історичний_вплив" else "інша_категорія_не_додавати"}


def _пара(a: Mapping[str, Any], b: Mapping[str, Any]) -> dict[str, Any]:
    причини: list[str] = []
    спільна_база = bool(a["база"] and b["база"] and
                        (a["база"], a["культура"], a["сезон"], a["одиниця"]) ==
                        (b["база"], b["культура"], b["сезон"], b["одиниця"]))
    компенсація = bool(спільна_база and a["тип"] == b["тип"] == "історичний_вплив" and
                       (a["напрям"], b["напрям"]) in (("обмеження", "перевага"), ("перевага", "обмеження")))
    if a["тип"] != "історичний_вплив" or b["тип"] != "історичний_вплив":
        звязок = "поза_спільним_історичним_обліком"
        причини.append("розрив, сценарій, витрати або якісний рядок не є другим історичним впливом")
    elif not a["база"] or not b["база"]:
        звязок = "база_не_встановлена"
        причини.append("бракує явної бази хоча б однієї оцінки")
    elif (a["база"], a["культура"], a["сезон"], a["одиниця"]) != (b["база"], b["культура"], b["сезон"], b["одиниця"]):
        звязок = "несумісні_порівняння"
        причини.append("різняться база, культура, сезон або одиниця")
    elif a["effect_id"] in b["включає_ефекти"] or b["effect_id"] in a["включає_ефекти"]:
        звязок = "ціле_і_складова"
        причини.append("один ефект уже включає другий причинний шлях")
    elif a["предмет"] and a["предмет"] == b["предмет"]:
        звязок = "альтернативні_оцінки"
        причини.append("дві оцінки того самого чинника й результату не є двома незалежними наслідками")
    elif a["перекриття_id"] and a["перекриття_id"] == b["перекриття_id"]:
        звязок = "спільний_пул"
        причини.append("обидві оцінки мають один перекриття_id")
    elif a["механізм_id"] and a["механізм_id"] == b["механізм_id"]:
        звязок = "спільний_механізм"
        причини.append("обидві оцінки описують той самий механізм")
    elif a["група_свідчень"] and a["група_свідчень"] == b["група_свідчень"]:
        звязок = "спільне_свідчення"
        причини.append("спільне первинне свідчення не є незалежним повторним доказом")
    elif (a["доказ_незалежності"].get(b["effect_id"]) and
          b["доказ_незалежності"].get(a["effect_id"]) and
          a["площа_id"] and b["площа_id"] and a["площа_id"] != b["площа_id"]):
        звязок = "кандидат_на_неперекриття"
        причини.append("є взаємні посилання на доказ і різні названі області; фактичне неперекриття та форму поєднання ще слід перевірити")
    else:
        звязок = "перекриття_не_розв'язане"
        причини.append("відсутній перевірений зв'язок шляхів і доказ неперекриття")
    if компенсація:
        причини.append("знаки протилежні: можлива компенсація, але числовий баланс без спільної моделі не визначений")
    return {"a": a["effect_id"], "b": b["effect_id"], "зв'язок": звязок,
            "можлива_компенсація": компенсація, "сума_допустима": False,
            "чому": причини}


def оцінити_перекриття(оцінки: Sequence[Mapping[str, Any]], контекст: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """Return deterministic pair ledger; never manufacture a joint numerical effect.

    Existing `гроші.json#поля/<поле>/оцінки` can be passed directly. Optional
    mechanism/evidence/inclusion IDs make stronger relations visible; their
    absence remains unresolved, never a proof of independence.
    """
    if not isinstance(оцінки, Sequence) or isinstance(оцінки, (str, bytes)):
        raise TypeError("оцінки must be a sequence of mappings")
    контекст = контекст or {}
    if not isinstance(контекст, Mapping):
        raise TypeError("контекст must be a mapping")
    rows = []
    seen: Counter[str] = Counter()
    for оцінка in оцінки:
        if not isinstance(оцінка, Mapping):
            raise TypeError("each assessment must be a mapping")
        row = _нормалізувати(оцінка, контекст)
        seen[row["effect_id"]] += 1
        if seen[row["effect_id"]] > 1:
            row["effect_id"] += f"-{seen[row['effect_id']]}"
        rows.append(row)
    pairs = [_пара(a, b) for i, a in enumerate(rows) for b in rows[i + 1:]]
    return {"схема": СХЕМА, "оцінки": rows, "пари": pairs,
            "зведення": {"історичні_т_га": None, "історичні_грн": None,
                         "стан": "не_сумувати_без_методу_спільної_дії",
                         "чому": "пари й база перевірені структурно; форму поєднання й незалежність не доведено для всього набору"}}
