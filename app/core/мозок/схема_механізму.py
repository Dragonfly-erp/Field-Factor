# -*- coding: utf-8 -*-
"""Схема й перевірка записів механізмів Неба (`fieldfactor.sky_mechanism/1.0`) та збирання знімка Неба.

Кожен запис механізму проходить сувору структурну й семантичну перевірку ДО компіляції Неба:
  • відповідність схемі `sky_mechanism.schema.json`;
  • рекурсивна перевірка дерева `trigger_ast` (лише дозволені оператори й терми, без вбудованих кривих);
  • механізм без формалізованої умови (`trigger_ast: null`) зобов'язаний мати `eval_mode: "agent_only"`
    (чесне «оцінює агент», жодного тихого фолбеку);
  • розведення твердого й м'якого (пакт 14.12, розд. 6 п. 2): `tier: "hard"` — лише гроші й заборони;
    `tier: "soft_textbook"` — підручник для ШІ з позначкою «оцінка ШІ, не перевірено» і контуром
    `soft_textbook_no_money` (не може нести грошей чи жорсткої заборони);
  • перевірка `path_owner_id` за закритим реєстром `власники_шляху.json`;
  • обчислення канонічного криптографічного відбитка `snapshot_sha256` усього зібраного Неба.
"""
from __future__ import annotations

import dataclasses
import functools
import hashlib
import json
import pathlib
import re
from typing import Any

from app.core.мозок import рушій as Р

СХЕМА_ІД = "fieldfactor.sky_mechanism/1.0"
_ТЕКА_ДАНИХ = pathlib.Path(__file__).resolve().parent / "дані"
_КОРІНЬ_ПРОЄКТУ = pathlib.Path(__file__).resolve().parents[3]
_ШЛЯХ_СХЕМИ = _ТЕКА_ДАНИХ / "sky_mechanism.schema.json"
_ШЛЯХ_МЕХАНІЗМІВ_30 = _ТЕКА_ДАНИХ / "механізми_30.json"
_ШЛЯХ_ВЛАСНИКІВ_ШЛЯХУ = pathlib.Path(__file__).resolve().parents[1] / "лічильник_ядра" / "дані" / "власники_шляху.json"
_ШЛЯХ_КАРТИ_ЗАЛЕЖНОСТЕЙ = pathlib.Path(__file__).resolve().parents[1] / "лічильник_ядра" / "дані" / "карта_залежностей.json"
_ШЛЯХ_ПІСЛЯДІЇ = pathlib.Path(__file__).resolve().parents[1] / "довідники" / "післядія_гербіцидів.json"
_ШЛЯХ_СОРТІВ = pathlib.Path(__file__).resolve().parents[1] / "довідники" / "засів" / "сорти.json"

ДОЗВОЛЕНІ_РОЛІ = frozenset({
    "causal_loss",
    "causal_advantage",
    "hard_gate",
    "decision_rule",
    "alternative",
    "observation",
})
ДОЗВОЛЕНІ_ТИПИ_ДОКАЗУ = frozenset({"М", "У", "Д", "А", "С", "В"})
ДОЗВОЛЕНІ_КОНТУРИ_ГРОШЕЙ = frozenset({
    "weather_year",
    "seasonal_loss_J2",
    "in_benchmark_not_seasonal_loss",
    "chronic_field_gap",
    "field_advantage_J6_non_summable",
    "tech_decision_then_now",
    "hard_gate_or_seasonal_loss",
    "soft_textbook_no_money",
})
ДОЗВОЛЕНІ_ПРОФІЛІ = frozenset({
    "розбір_сезону",
    "ротація",
    "посів",
    "гібрид_і_норма",
    "живлення",
    "захист",
    "обробіток",
    "збирання",
    "бюджет",
})
ДОЗВОЛЕНІ_ПЛОЩИНИ = frozenset({f"В{i}" for i in range(1, 14)})
ДОЗВОЛЕНІ_СТАТУСИ = frozenset({"candidate", "approved", "disputed", "archived"})
ДОЗВОЛЕНІ_СТЕЛІ_ДОВІРИ = frozenset({"У1", "У2", "У3", "У4"})
ДОЗВОЛЕНІ_СТАНИ_ВОРІТ = frozenset({
    "ЗАБОРОНЕНО",
    "ДОПУСТИМО",
    "УМОВНО",
    "УМОВНО_НЕВІДОМО",
    "НЕ_ВІДОМО",
    "КОНФЛІКТ",
})
ДОЗВОЛЕНІ_РІВНІ = frozenset({"hard", "soft_textbook"})
ДОЗВОЛЕНІ_РЕЖИМИ = frozenset({"ast", "agent_only"})

# Додаткові власники шляху для переваг Ж6, хронічного індексу та жорстких воріт фітотоксичності
_ДОДАТКОВІ_ВЛАСНИКИ_ШЛЯХУ = frozenset({
    "перевага_поля_Ж6",
    "фітотоксичність_д_р",
    "хронічне_відставання_поля",
    "сушіння_вологість_В13",
})

_ID_RE = re.compile(r"^[A-Za-zА-ЯІЇЄҐа-яіїєґ0-9_.-]{2,32}$")
_LAW_REF_RE = re.compile(r"^(ЯДРО|DEC)-[А-ЯІЇЄҐA-Z0-9-]+$")
_ЗАБОРОНЕНІ_КЛЮЧІ_КРИВИХ = frozenset({
    "response_curve",
    "loss_table",
    "yield_curve",
    "крива_втрат",
    "таблиця_втрат",
})


class ПомилкаСхемиМеханізму(ValueError):
    """Помилка валідації запису механізму перед збиранням Неба."""


@functools.lru_cache(maxsize=2)
def завантажити_json_схему() -> dict[str, Any]:
    return json.loads(_ШЛЯХ_СХЕМИ.read_text(encoding="utf-8"))


@functools.lru_cache(maxsize=2)
def дозволені_власники_шляху() -> frozenset[str]:
    власники: set[str] = set(_ДОДАТКОВІ_ВЛАСНИКИ_ШЛЯХУ)
    if _ШЛЯХ_ВЛАСНИКІВ_ШЛЯХУ.exists():
        raw = json.loads(_ШЛЯХ_ВЛАСНИКІВ_ШЛЯХУ.read_text(encoding="utf-8"))
        власники.update(raw.get("у_мірилі") or [])
        власники.update((raw.get("поза_розривом") or {}).keys())
        власники.update((raw.get("шляхи") or {}).keys())
    return frozenset(власники)


def _перевірити_терм(expr: Any, шлях: str) -> None:
    if isinstance(expr, (str, int, float, bool)) or expr is None:
        return
    if not isinstance(expr, dict):
        raise ПомилкаСхемиМеханізму(f"{шлях}: непідтримуваний тип терму {type(expr).__name__}")
    if any(k in expr for k in _ЗАБОРОНЕНІ_КЛЮЧІ_КРИВИХ):
        raise ПомилкаСхемиМеханізму(f"{шлях}: заборонено вбудовувати таблиці/криві всередину механізму")

    терм_ключі = (
        "const", "atom", "атом", "ctx", "контекст", "var", "rule",
        "coalesce", "lookup", "lookup_tuple", "months_between", "days_between",
        "add", "sub", "mul", "div",
    )
    знайдені = [k for k in терм_ключі if k in expr]
    if len(знайдені) != 1:
        raise ПомилкаСхемиМеханізму(f"{шлях}: очікується рівно один конструктор терму, отримано {sorted(expr.keys())}")
    k = знайдені[0]

    if k == "const":
        return
    if k in ("atom", "атом", "ctx", "контекст", "var", "rule"):
        if not isinstance(expr[k], str) or not expr[k].strip():
            raise ПомилкаСхемиМеханізму(f"{шлях}.{k}: має бути непорожнім рядком")
        return
    if k == "coalesce":
        if not isinstance(expr["coalesce"], list) or len(expr["coalesce"]) < 2:
            raise ПомилкаСхемиМеханізму(f"{шлях}.coalesce: очікується список із ≥ 2 термів")
        for i, sub in enumerate(expr["coalesce"]):
            _перевірити_терм(sub, f"{шлях}.coalesce[{i}]")
        return
    if k == "lookup":
        if not isinstance(expr["lookup"], str) or not expr["lookup"].strip():
            raise ПомилкаСхемиМеханізму(f"{шлях}.lookup: назва таблиці має бути непорожнім рядком")
        if "key" not in expr:
            raise ПомилкаСхемиМеханізму(f"{шлях}.lookup: бракує поля 'key'")
        _перевірити_терм(expr["key"], f"{шлях}.key")
        return
    if k == "lookup_tuple":
        if not isinstance(expr["lookup_tuple"], str) or not expr["lookup_tuple"].strip():
            raise ПомилкаСхемиМеханізму(f"{шлях}.lookup_tuple: назва таблиці має бути непорожнім рядком")
        keys = expr.get("keys")
        if not isinstance(keys, list) or not keys:
            raise ПомилкаСхемиМеханізму(f"{шлях}.keys: очікується непорожній список ключів")
        for i, ke in enumerate(keys):
            _перевірити_терм(ke, f"{шлях}.keys[{i}]")
        return
    if k in ("months_between", "days_between", "add", "sub", "mul", "div"):
        pair = expr[k]
        if not isinstance(pair, list) or len(pair) != 2:
            raise ПомилкаСхемиМеханізму(f"{шлях}.{k}: очікується список рівно з 2 термів")
        _перевірити_терм(pair[0], f"{шлях}.{k}[0]")
        _перевірити_терм(pair[1], f"{шлях}.{k}[1]")


def перевірити_ast(node: Any, шлях: str = "trigger_ast") -> None:
    """Рекурсивно перевіряє синтаксичне дерево умови `trigger_ast`."""
    if not isinstance(node, dict):
        raise ПомилкаСхемиМеханізму(f"{шлях}: вузол AST має бути словником, отримано {type(node).__name__}")
    if any(k in node for k in _ЗАБОРОНЕНІ_КЛЮЧІ_КРИВИХ):
        raise ПомилкаСхемиМеханізму(f"{шлях}: заборонено вбудовувати числові криві в AST")

    if "оп" in node and "op" not in node:
        node = Р._нормалізувати_вузол_кухні(node)

    op = node.get("op")
    if not isinstance(op, str):
        raise ПомилкаСхемиМеханізму(f"{шлях}: бракує рядкового поля 'op'")

    if op == "const":
        if not isinstance(node.get("value"), bool):
            raise ПомилкаСхемиМеханізму(f"{шлях}.const: 'value' має бути bool")
        return
    if op == "not":
        if "arg" not in node:
            raise ПомилкаСхемиМеханізму(f"{шлях}.not: бракує 'arg'")
        перевірити_ast(node["arg"], f"{шлях}.arg")
        return
    if op in ("and", "or"):
        args = node.get("args")
        if not isinstance(args, list) or len(args) < 1:
            raise ПомилкаСхемиМеханізму(f"{шлях}.{op}: 'args' має бути непорожнім списком")
        for i, a in enumerate(args):
            перевірити_ast(a, f"{шлях}.args[{i}]")
        return
    if op == "known":
        if "arg" not in node:
            raise ПомилкаСхемиМеханізму(f"{шлях}.known: бракує 'arg'")
        _перевірити_терм(node["arg"], f"{шлях}.arg")
        return
    if op == "exists":
        if "collection" not in node or "var" not in node or "where" not in node:
            raise ПомилкаСхемиМеханізму(f"{шлях}.exists: обов'язкові поля 'collection', 'var', 'where'")
        if not isinstance(node["var"], str) or not node["var"].strip():
            raise ПомилкаСхемиМеханізму(f"{шлях}.exists.var: має бути непорожнім рядком")
        _перевірити_терм(node["collection"], f"{шлях}.collection")
        перевірити_ast(node["where"], f"{шлях}.where")
        return
    if op in ("lt", "le", "gt", "ge", "eq", "ne", "in", "contains"):
        if "left" not in node or "right" not in node:
            raise ПомилкаСхемиМеханізму(f"{шлях}.{op}: обов'язкові поля 'left' і 'right'")
        _перевірити_терм(node["left"], f"{шлях}.left")
        _перевірити_терм(node["right"], f"{шлях}.right")
        return

    raise ПомилкаСхемиМеханізму(f"{шлях}: невідомий оператор AST {op!r}")


def перевірити_запис_механізму(mech: Any) -> dict[str, Any]:
    """Перевіряє один запис механізму за схемою `fieldfactor.sky_mechanism/1.0`.
    Повертає нормалізовану копію або кидає `ПомилкаСхемиМеханізму`."""
    if not isinstance(mech, dict):
        raise ПомилкаСхемиМеханізму("запис механізму має бути JSON-об'єктом")

    схема = завантажити_json_схему()
    дозволені_поля = set(схема["properties"].keys())
    зайві = set(mech.keys()) - дозволені_поля
    if зайві:
        raise ПомилкаСхемиМеханізму(f"[{mech.get('id', '?')}] недозволені поля запису: {sorted(зайві)}")

    обов = схема["required"]
    відсутні = [k for k in обов if k not in mech]
    if відсутні:
        raise ПомилкаСхемиМеханізму(f"[{mech.get('id', '?')}] відсутні обов'язкові поля: {відсутні}")

    mid = mech["id"]
    if not isinstance(mid, str) or not _ID_RE.match(mid):
        raise ПомилкаСхемиМеханізму(f"некоректний id механізму: {mid!r}")
    if not isinstance(mech["name"], str) or len(mech["name"].strip()) < 5:
        raise ПомилкаСхемиМеханізму(f"[{mid}] поле 'name' має містити щонайменше 5 символів")

    law_ref = mech.get("law_ref")
    if not isinstance(law_ref, str) or not _LAW_REF_RE.match(law_ref.strip()):
        raise ПомилкаСхемиМеханізму(
            f"[{mid}] обов'язкове поле 'law_ref' має бути стабільним ключем ЯДРО-… або DEC-…, отримано {law_ref!r}"
        )

    tier = mech["tier"]
    if tier not in ДОЗВОЛЕНІ_РІВНІ:
        raise ПомилкаСхемиМеханізму(f"[{mid}] невідомий tier: {tier!r}")

    role = mech["role"]
    if role not in ДОЗВОЛЕНІ_РОЛІ:
        raise ПомилкаСхемиМеханізму(f"[{mid}] невідома role: {role!r}")

    sec_roles = mech.get("secondary_roles") or []
    if not isinstance(sec_roles, list) or any(r not in ДОЗВОЛЕНІ_РОЛІ for r in sec_roles):
        raise ПомилкаСхемиМеханізму(f"[{mid}] некоректні secondary_roles: {sec_roles!r}")
    усі_ролі = {role, *sec_roles}

    if mech["evidence_type"] not in ДОЗВОЛЕНІ_ТИПИ_ДОКАЗУ:
        raise ПомилкаСхемиМеханізму(f"[{mid}] невідомий evidence_type: {mech['evidence_type']!r}")

    contour = mech["money_contour"]
    if contour not in ДОЗВОЛЕНІ_КОНТУРИ_ГРОШЕЙ:
        raise ПомилкаСхемиМеханізму(f"[{mid}] невідомий money_contour: {contour!r}")

    # Пакт 14.12 розд. 6 п. 2: м'які знання не можуть входити в гроші чи ставити жорстку заборону
    if tier == "soft_textbook":
        if contour != "soft_textbook_no_money":
            raise ПомилкаСхемиМеханізму(
                f"[{mid}] запис 'soft_textbook' не може мати грошовий контур {contour!r} (лише 'soft_textbook_no_money')"
            )
        if "hard_gate" in усі_ролі:
            raise ПомилкаСхемиМеханізму(f"[{mid}] запис 'soft_textbook' не може бути жорсткими воротами 'hard_gate'")

    profiles = mech["profiles"]
    if not isinstance(profiles, list) or not profiles or any(p not in ДОЗВОЛЕНІ_ПРОФІЛІ for p in profiles):
        raise ПомилкаСхемиМеханізму(f"[{mid}] некоректний список profiles: {profiles!r}")

    crops = mech["crops"]
    if not isinstance(crops, list) or not crops or any(not isinstance(c, str) or len(c.strip()) < 2 for c in crops):
        raise ПомилкаСхемиМеханізму(f"[{mid}] некоректний список crops: {crops!r}")

    planes = mech["planes"]
    if not isinstance(planes, list) or not planes or any(pl not in ДОЗВОЛЕНІ_ПЛОЩИНИ for pl in planes):
        raise ПомилкаСхемиМеханізму(f"[{mid}] некоректний список planes: {planes!r}")

    if mech.get("joint_action"):
        jf = mech.get("joint_factors")
        if not isinstance(jf, list) or len(jf) < 2:
            raise ПомилкаСхемиМеханізму(f"[{mid}] для joint_action=true потрібно joint_factors із ≥ 2 чинників")

    for ak in ("required_atoms", "optional_atoms"):
        arr = mech[ak]
        if not isinstance(arr, list) or any(not isinstance(x, str) or not x.strip() for x in arr):
            raise ПомилкаСхемиМеханізму(f"[{mid}] {ak} має бути списком непорожніх рядків")

    eval_mode = mech["eval_mode"]
    if eval_mode not in ДОЗВОЛЕНІ_РЕЖИМИ:
        raise ПомилкаСхемиМеханізму(f"[{mid}] невідомий eval_mode: {eval_mode!r}")

    ast_node = mech["trigger_ast"]
    if eval_mode == "agent_only":
        if ast_node is not None:
            raise ПомилкаСхемиМеханізму(f"[{mid}] для eval_mode='agent_only' поле trigger_ast має бути null")
    else:
        if ast_node is None:
            raise ПомилкаСхемиМеханізму(
                f"[{mid}] trigger_ast є null без eval_mode='agent_only' — тихий обхід заборонено"
            )
        перевірити_ast(ast_node, f"[{mid}].trigger_ast")

    path_owner = mech.get("path_owner_id")
    if tier == "hard" and role in ("causal_loss", "causal_advantage"):
        if not isinstance(path_owner, str) or not path_owner.strip():
            raise ПомилкаСхемиМеханізму(f"[{mid}] для ролі {role} обов'язковий path_owner_id")
    if path_owner is not None:
        дозволені_вл = дозволені_власники_шляху()
        if path_owner not in дозволені_вл:
            raise ПомилкаСхемиМеханізму(
                f"[{mid}] path_owner_id {path_owner!r} відсутній у закритому реєстрі власників шляху"
            )

    gate_map = mech.get("gate_mapping")
    if "hard_gate" in усі_ролі:
        if not isinstance(gate_map, dict):
            raise ПомилкаСхемиМеханізму(f"[{mid}] для hard_gate обов'язковий словник gate_mapping")
        if set(gate_map.keys()) != set(Р.ЛОГІЧНІ):
            raise ПомилкаСхемиМеханізму(f"[{mid}] gate_mapping має визначати всі 4 стани {Р.ЛОГІЧНІ}")
        for st_val in gate_map.values():
            if st_val not in ДОЗВОЛЕНІ_СТАНИ_ВОРІТ:
                raise ПомилкаСхемиМеханізму(f"[{mid}] невідомий стан воріт {st_val!r}")
    elif gate_map is not None:
        if not isinstance(gate_map, dict) or any(v not in ДОЗВОЛЕНІ_СТАНИ_ВОРІТ for v in gate_map.values()):
            raise ПомилкаСхемиМеханізму(f"[{mid}] некоректний gate_mapping")

    refs = mech["response_refs"]
    if not isinstance(refs, list) or not refs or any(not isinstance(r, str) or len(r.strip()) < 3 for r in refs):
        raise ПомилкаСхемиМеханізму(f"[{mid}] response_refs має містити посилання на картки, довідники або правила Власника")
    for r in refs:
        if r.startswith(("БІБЛІОТЕКА/", "app/", "ПРАВИЛА/")):
            rel_path = r.split(":", 1)[0]
            if not (_КОРІНЬ_ПРОЄКТУ / rel_path).exists():
                raise ПомилкаСхемиМеханізму(f"[{mid}] посилання response_refs не знайдено на диску: {rel_path!r}")

    pc = mech.get("planning_contract")
    if pc is not None:
        if not isinstance(pc, dict):
            raise ПомилкаСхемиМеханізму(f"[{mid}] planning_contract має бути словником або null")
        if "conditional_ast" in pc and pc["conditional_ast"] is not None:
            if tier == "soft_textbook":
                raise ПомилкаСхемиМеханізму(f"[{mid}] soft_textbook не може визначати ворота conditional_ast")
            перевірити_ast(pc["conditional_ast"], f"[{mid}].planning_contract.conditional_ast")
        if "conditional_gate" in pc and pc["conditional_gate"] not in ДОЗВОЛЕНІ_СТАНИ_ВОРІТ:
            raise ПомилкаСхемиМеханізму(f"[{mid}] невідомий conditional_gate: {pc['conditional_gate']!r}")

    if "розбір_сезону" in profiles and eval_mode == "ast":
        dc = mech.get("diagnosis_contract")
        if not isinstance(dc, dict) or dc.get("evidence_class_default") not in ("D0", "D1", "D2", "D3", "D4"):
            raise ПомилкаСхемиМеханізму(
                f"[{mid}] для профілю розбір_сезону обов'язковий diagnosis_contract з evidence_class_default (D0..D4)"
            )

    if mech["status"] not in ДОЗВОЛЕНІ_СТАТУСИ:
        raise ПомилкаСхемиМеханізму(f"[{mid}] невідомий status: {mech['status']!r}")
    if mech["confidence_cap"] not in ДОЗВОЛЕНІ_СТЕЛІ_ДОВІРИ:
        raise ПомилкаСхемиМеханізму(f"[{mid}] невідомий confidence_cap: {mech['confidence_cap']!r}")
    if not isinstance(mech["version"], str) or not mech["version"].strip():
        raise ПомилкаСхемиМеханізму(f"[{mid}] порожня version")

    return json.loads(json.dumps(mech, ensure_ascii=False))


def канонічний_відбиток(дані: Any) -> str:
    """Обчислює детермінований SHA-256 від канонічно серіалізованого JSON."""
    payload = json.dumps(дані, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


@dataclasses.dataclass(frozen=True)
class ЗібранеНебо:
    """Перевірений незмінний знімок Неба з криптографічним відбитком `snapshot_sha256`."""

    schema: str
    version: str
    mechanisms: tuple[dict[str, Any], ...]
    mechanisms_by_id: dict[str, dict[str, Any]]
    owner_rules: dict[str, dict[str, Any]]
    reference_tables: dict[str, dict[str, Any]]
    reverse_index: dict[str, set[str]]
    snapshot_sha256: str

    def таблиці_для_рушія(self) -> dict[str, Any]:
        out = {k: dict(v) for k, v in self.reference_tables.items()}
        out["owner_rules"] = {k: dict(v) for k, v in self.owner_rules.items()}
        return out

    def зачеплені_механізми(self, ключі_змін: list[str] | set[str]) -> set[str]:
        зачеплені: set[str] = set()
        for k in ключі_змін:
            зачеплені.update(self.reverse_index.get(k, set()))
        return зачеплені


def зібрати_небо(
    mechanisms: list[dict[str, Any]],
    *,
    owner_rules: dict[str, dict[str, Any]] | None = None,
    reference_tables: dict[str, dict[str, Any]] | None = None,
    version: str = "1.0.0",
) -> ЗібранеНебо:
    """Перевіряє КОЖЕН запис механізму за схемою `fieldfactor.sky_mechanism/1.0` і збирає Небо."""
    перевірені: list[dict[str, Any]] = []
    за_ід: dict[str, dict[str, Any]] = {}
    for raw_m in mechanisms:
        clean_m = перевірити_запис_механізму(raw_m)
        mid = clean_m["id"]
        if mid in за_ід:
            raise ПомилкаСхемиМеханізму(f"дублікат id механізму при збиранні Неба: {mid!r}")
        перевірені.append(clean_m)
        за_ід[mid] = clean_m

    rules_copy = json.loads(json.dumps(owner_rules or {}, ensure_ascii=False))
    if rules_copy:
        for clean_m in перевірені:
            for r in clean_m["response_refs"]:
                if r.startswith("owner_rules:"):
                    rid = r.split(":", 1)[1]
                    if rid not in rules_copy:
                        raise ПомилкаСхемиМеханізму(
                            f"[{clean_m['id']}] response_refs посилається на невідоме правило Власника {rid!r}"
                        )
    refs_copy = json.loads(json.dumps(reference_tables or {}, ensure_ascii=False))
    rev_idx = Р.побудувати_зворотний_індекс(перевірені)

    тіло_знімка = {
        "schema": СХЕМА_ІД,
        "version": version,
        "mechanisms": перевірені,
        "owner_rules": rules_copy,
        "reference_tables": refs_copy,
    }
    sha = канонічний_відбиток(тіло_знімка)

    return ЗібранеНебо(
        schema=СХЕМА_ІД,
        version=version,
        mechanisms=tuple(перевірені),
        mechanisms_by_id=за_ід,
        owner_rules=rules_copy,
        reference_tables=refs_copy,
        reverse_index=rev_idx,
        snapshot_sha256=sha,
    )


def застосувати_додаткові_записи_довідників(
    таблиці: dict[str, dict[str, Any]],
    extra_records: list[dict[str, Any]] | None,
) -> dict[str, dict[str, Any]]:
    """Вносить динамічні записи `reference_records` (нова д.р. з післядією, новий гібрид/сорт, препарат)
    у таблиці Неба без жодної зміни коду."""
    out = json.loads(json.dumps(таблиці, ensure_ascii=False))
    if not extra_records:
        return out

    ai_group = out.setdefault("ai_carryover_group", {})
    ai_hrac = out.setdefault("ai_hrac_group", {})
    ai_hard = out.setdefault("ai_crop_hard_months", {})
    ai_cond = out.setdefault("ai_crop_cond_months", {})
    ai_tol = out.setdefault("ai_tech_tolerance", {})
    ai_aliases = out.setdefault("ai_name_aliases", {})
    prod_to_ai = out.setdefault("product_active_ingredients", {})
    hyb_fao = out.setdefault("hybrid_fao", {})
    hyb_tech = out.setdefault("hybrid_herbicide_tech", {})
    hyb_crop = out.setdefault("hybrid_crop", {})

    for rec in extra_records:
        if not isinstance(rec, dict):
            continue
        kind = rec.get("kind") or rec.get("довідник") or ""
        data = rec.get("дані") if isinstance(rec.get("дані"), dict) else rec

        if kind in ("active_ingredient", "діючі_речовини"):
            ai_id = str(data.get("ai_id") or data.get("active_en") or data.get("назва") or "").strip().lower()
            if not ai_id:
                continue
            for alias in data.get("aliases") or data.get("синоніми") or []:
                if isinstance(alias, str) and alias.strip():
                    ai_aliases[alias.strip().lower()] = ai_id
            if isinstance(data.get("назва"), str) and data["назва"].strip():
                ai_aliases[data["назва"].strip().lower()] = ai_id
            if "hrac_group" in data and data["hrac_group"] is not None:
                ai_hrac[ai_id] = str(data["hrac_group"])
            if "carryover_group" in data and data["carryover_group"] is not None:
                ai_group[ai_id] = str(data["carryover_group"])
            for crop_name, limits in (data.get("restrictions") or {}).items():
                if isinstance(limits, dict):
                    if limits.get("hard_months") is not None:
                        ai_hard[f"{ai_id}|{crop_name}"] = limits["hard_months"]
                    if limits.get("cond_months") is not None:
                        ai_cond[f"{ai_id}|{crop_name}"] = limits["cond_months"]
                elif isinstance(limits, (int, float)):
                    ai_hard[f"{ai_id}|{crop_name}"] = limits
            for tech_name, is_tol in (data.get("tolerant_technologies") or {}).items():
                ai_tol[f"{ai_id}|{str(tech_name).strip().lower()}"] = bool(is_tol)

        elif kind in ("product", "препарати"):
            p_name = str(data.get("name") or data.get("назва") or "").strip().lower()
            ais = data.get("ai_ids") or [
                str(s.get("ai_id") or s.get("назва") or "").strip().lower()
                for s in (data.get("склад") or [])
                if isinstance(s, dict) and (s.get("ai_id") or s.get("назва"))
            ]
            if p_name and ais:
                prod_to_ai[p_name] = [a for a in ais if a]

        elif kind in ("hybrid", "variety", "сорти"):
            v_name = str(data.get("name") or data.get("назва") or "").strip()
            if not v_name:
                continue
            oz = data.get("ознаки") if isinstance(data.get("ознаки"), dict) else {}
            fao = data.get("fao") if data.get("fao") is not None else data.get("фао", oz.get("фао"))
            tech = (
                data.get("herbicide_tech")
                or data.get("технологія_гербіциду")
                or oz.get("технологія_гербіциду")
                or oz.get("технологія")
            )
            crop = data.get("crop") or data.get("культура_назва") or oz.get("культура_каталогу")
            for key_variant in {v_name, v_name.lower(), v_name.upper()}:
                if fao is not None:
                    hyb_fao[key_variant] = int(fao)
                if isinstance(tech, str) and tech.strip():
                    hyb_tech[key_variant] = tech.strip().lower()
                if isinstance(crop, str) and crop.strip():
                    hyb_crop[key_variant] = crop.strip()
    return out


_МАПА_КУЛЬТУР_ДОВІДНИКІВ: dict[str, str] = {
    "barley (spring)": "Ячмінь ярий",
    "buckwheat": "Гречка",
    "field pea": "Горох",
    "maize (grain corn)": "Кукурудза",
    "maize": "Кукурудза",
    "corn": "Кукурудза",
    "soybean": "Соя",
    "sunflower": "Соняшник",
    "winter oilseed rape": "Ріпак озимий",
    "winter rye": "Жито озиме",
    "winter wheat": "Пшениця озима",
    "пшениця озима": "Пшениця озима",
    "пшениця м'яка (озима)": "Пшениця озима",
    "кукурудза": "Кукурудза",
    "кукурудза на зерно": "Кукурудза",
    "кукурудза звичайна": "Кукурудза",
    "соняшник": "Соняшник",
    "соняшник однорічний": "Соняшник",
    "ріпак озимий": "Ріпак озимий",
    "ріпак (озимий)": "Ріпак озимий",
    "соя": "Соя",
    "соя культурна": "Соя",
    "горох": "Горох",
    "горох посівний (зерновий)": "Горох",
    "горох посівний (озимий)": "Горох",
    "гречка": "Гречка",
    "гречка їстівна": "Гречка",
    "ячмінь ярий": "Ячмінь ярий",
    "ячмінь звичайний (ярий)": "Ячмінь ярий",
    "ячмінь озимий": "Ячмінь озимий",
    "жито озиме": "Жито озиме",
    "жито посівне (озиме)": "Жито озиме",
    "буряк цукровий": "Буряк цукровий",
}

_МАПА_ТЕХНОЛОГІЙ_ГІБРИДІВ: dict[str, str] = {
    "класична": "classic",
    "classic": "classic",
    "звичайна": "classic",
    "імі": "imi",
    "імідазолінони": "imi",
    "clearfield": "imi",
    "clearfield plus": "imi",
    "imi": "imi",
    "трибенурон": "tribenuron",
    "трибенурон-метил": "tribenuron",
    "експрес": "tribenuron",
    "express": "tribenuron",
    "гранстар": "tribenuron",
    "su": "tribenuron",
    "сульфо": "tribenuron",
    "duo": "cycloxydim",
    "duo system": "cycloxydim",
    "циклоксидим": "cycloxydim",
    "фокус ультра": "cycloxydim",
    "гліфосат": "glyphosate",
    "rr": "glyphosate",
}


def _ключ_препарату_каталогу(назва: str) -> str:
    s = назва.lower().strip().replace("®", "").replace("™", "").replace("*", "")
    s = re.sub(
        r"\b(к\.?\s*е\.?|к\.?\s*с\.?|в\.?\s*г\.?|в\.?\s*р\.?|р\.?\s*к\.?|м\.?\s*д\.?|с\.?\s*е\.?|"
        r"sc|od|ec|wg|sl|se|cs|ew|бт)\b",
        " ",
        s,
    )
    s = re.sub(r"[^a-zа-яіїєґ0-9+-]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def _нормалізувати_технологію_гібрида(raw_tech: Any) -> str | None:
    if not isinstance(raw_tech, str) or not raw_tech.strip():
        return None
    low = raw_tech.strip().lower()
    if low in _МАПА_ТЕХНОЛОГІЙ_ГІБРИДІВ:
        return _МАПА_ТЕХНОЛОГІЙ_ГІБРИДІВ[low]
    for k, v in _МАПА_ТЕХНОЛОГІЙ_ГІБРИДІВ.items():
        if k in low:
            return v
    return low


def зібрати_таблиці_неба_зі_шлюзу(
    довідники_шлюзу: dict[str, list[dict[str, Any]]],
    *,
    базові_таблиці: dict[str, dict[str, Any]] | None = None,
) -> dict[str, dict[str, Any]]:
    """Формує `reference_tables` Неба та криптографічний маніфест наборів СУТО зі знімка `reference` шлюзу сайту
    (без читання локальних файлів довідників комп'ютера)."""
    bundle_tables = базові_таблиці
    if bundle_tables is None:
        bundle = json.loads(_ШЛЯХ_МЕХАНІЗМІВ_30.read_text(encoding="utf-8"))
        bundle_tables = bundle.get("reference_tables") or {}

    out: dict[str, dict[str, Any]] = json.loads(json.dumps(bundle_tables, ensure_ascii=False))
    ai_group = out.setdefault("ai_carryover_group", {})
    ai_hrac = out.setdefault("ai_hrac_group", {})
    ai_hard = out.setdefault("ai_crop_hard_months", {})
    ai_cond = out.setdefault("ai_crop_cond_months", {})
    ai_tol = out.setdefault("ai_tech_tolerance", {})
    ai_aliases = out.setdefault("ai_name_aliases", {})
    prod_to_ai = out.setdefault("product_active_ingredients", {})
    hyb_fao = out.setdefault("hybrid_fao", {})
    hyb_tech = out.setdefault("hybrid_herbicide_tech", {})
    hyb_crop = out.setdefault("hybrid_crop", {})
    fert_comp = out.setdefault("fertilizer_composition", {})

    # Звірені українські інтервали післядії (45 речовин ядра ротації) не перетираються сирими іноземними
    # рядками літератури («11 = next spring» Саскачевану), але ПЕРЕТИРАЮТЬСЯ явними записами адміністратора сайту
    звірені_ai_бази = set(ai_group.keys())

    # 1. Маніфест відбитків усіх наборів `reference` шлюзу для `snapshot_sha256`
    digests: dict[str, dict[str, Any]] = {}
    for ds_name in sorted(довідники_шлюзу.keys()):
        rows = довідники_шлюзу.get(ds_name) or []
        digests[ds_name] = {
            "count": len(rows),
            "sha256": канонічний_відбиток(rows),
        }
    out["_gateway_reference_digests"] = digests

    # 2. Механізми дії (`механізми_дії` -> код HRAC)
    moa_hrac_by_rec: dict[str, str] = {}
    for row in довідники_шлюзу.get("механізми_дії") or []:
        if not isinstance(row, dict) or row.get("archived"):
            continue
        rec_id = str(row.get("rec_id") or "")
        dn = row.get("data") if isinstance(row.get("data"), dict) else row
        cls_s = str(dn.get("класифікація") or "").upper()
        code_s = str(dn.get("код") or "").strip()
        name_s = str(dn.get("назва") or "")
        if cls_s == "HRAC" and code_s:
            moa_hrac_by_rec[rec_id] = code_s
        else:
            m = re.search(r"HRAC\s*([0-9]{1,2}[A-Z]?)", name_s, flags=re.IGNORECASE)
            if m and rec_id:
                moa_hrac_by_rec[rec_id] = m.group(1)

    # 3. Діючі речовини (`діючі_речовини`)
    ai_id_by_rec: dict[str, str] = {}
    for row in довідники_шлюзу.get("діючі_речовини") or []:
        if not isinstance(row, dict) or row.get("archived"):
            continue
        rec_id = str(row.get("rec_id") or "")
        dn = row.get("data") if isinstance(row.get("data"), dict) else row
        n_en = str(dn.get("назва_англ") or dn.get("active_en") or dn.get("ai_id") or "").strip().lower()
        n_uk = str(dn.get("назва_укр") or dn.get("назва") or "").strip().lower()
        n_main = str(dn.get("назва") or "").strip().lower()

        ai_id = ""
        for cand in (n_en, n_uk, n_main):
            if cand and cand in ai_group:
                ai_id = cand
                break
            if cand and cand in ai_aliases:
                ai_id = str(ai_aliases[cand])
                break
        if not ai_id:
            ai_id = n_en or n_uk or n_main
        if not ai_id:
            continue

        if rec_id:
            ai_id_by_rec[rec_id] = ai_id
        for cand in (n_en, n_uk, n_main):
            if cand:
                ai_aliases[cand] = ai_id
        for syn in (dn.get("синоніми") or dn.get("aliases") or []):
            if isinstance(syn, str) and syn.strip():
                ai_aliases[syn.strip().lower()] = ai_id

        # Код HRAC
        hrac_val = dn.get("hrac_group") or dn.get("група_дії")
        if isinstance(hrac_val, str) and hrac_val.strip():
            m = re.search(r"([0-9]{1,2}[A-Z]?)", hrac_val.strip().upper())
            ai_hrac[ai_id] = m.group(1) if m else hrac_val.strip()
        else:
            for m_ref in (dn.get("механізми") or []):
                if isinstance(m_ref, str) and m_ref in moa_hrac_by_rec:
                    ai_hrac.setdefault(ai_id, moa_hrac_by_rec[m_ref])
                    break

        is_admin = row.get("source_flag") == "admin_brain" or bool(dn.get("джерело_мозку"))
        cg = dn.get("carryover_group") or dn.get("група_післядії")
        if isinstance(cg, str) and cg.strip():
            if is_admin or ai_id not in звірені_ai_бази:
                ai_group[ai_id] = cg.strip()
        else:
            ai_group.setdefault(ai_id, "NONE")

        restr = dn.get("restrictions") or dn.get("післядія")
        if isinstance(restr, dict) and (is_admin or ai_id not in звірені_ai_бази):
            has_pos = False
            for raw_c, lim in restr.items():
                c_ua = _МАПА_КУЛЬТУР_ДОВІДНИКІВ.get(str(raw_c).strip().lower(), str(raw_c).strip())
                c_variants = [c_ua, "Кукурудза на зерно"] if c_ua == "Кукурудза" else [c_ua]
                if isinstance(lim, dict):
                    hm = lim.get("hard_months", lim.get("жорстко_міс"))
                    cm = lim.get("cond_months", lim.get("умовно_міс", hm))
                elif isinstance(lim, (int, float)):
                    hm, cm = lim, lim
                else:
                    hm, cm = None, None
                for cv in c_variants:
                    if hm is not None:
                        ai_hard[f"{ai_id}|{cv}"] = float(hm)
                        if float(hm) > 0:
                            has_pos = True
                    if cm is not None:
                        ai_cond[f"{ai_id}|{cv}"] = float(cm)
                        if float(cm) > 0:
                            has_pos = True
            if has_pos and ai_group.get(ai_id) in (None, "", "NONE"):
                hg = ai_hrac.get(ai_id, "")
                ai_group[ai_id] = "ЗХ-002" if hg == "2" else ("ЗХ-003" if hg == "4" else "ЗХ-001")

        for tech_k, tol_v in (dn.get("tolerant_technologies") or dn.get("стійкі_технології") or {}).items():
            norm_t = _нормалізувати_технологію_гібрида(str(tech_k)) or str(tech_k).strip().lower()
            ai_tol[f"{ai_id}|{norm_t}"] = bool(tol_v)

    # 4. Інтервали сівозміни (`інтервали_сівозміни`)
    for row in довідники_шлюзу.get("інтервали_сівозміни") or []:
        if not isinstance(row, dict) or row.get("archived"):
            continue
        dn = row.get("data") if isinstance(row.get("data"), dict) else row
        raw_sub = str(dn.get("речовина") or "").strip()
        if not raw_sub:
            continue
        ai_id = ai_id_by_rec.get(raw_sub) or ai_aliases.get(raw_sub.lower(), raw_sub.lower())
        is_admin = row.get("source_flag") == "admin_brain" or bool(dn.get("джерело_мозку"))
        if not is_admin and ai_id in звірені_ai_бази:
            continue

        raw_crop = str(dn.get("наступна_культура") or "").strip()
        c_ua = _МАПА_КУЛЬТУР_ДОВІДНИКІВ.get(raw_crop.lower(), raw_crop)
        if not c_ua:
            continue
        hm = dn.get("інтервал_міс_мін")
        cm = dn.get("інтервал_умовний_міс", hm)
        if not isinstance(hm, (int, float)) and not isinstance(cm, (int, float)):
            continue
        c_variants = [c_ua, "Кукурудза на зерно"] if c_ua == "Кукурудза" else [c_ua]
        for cv in c_variants:
            if isinstance(hm, (int, float)):
                prev_h = ai_hard.get(f"{ai_id}|{cv}")
                ai_hard[f"{ai_id}|{cv}"] = float(hm) if (is_admin or prev_h is None) else max(float(prev_h), float(hm))
            if isinstance(cm, (int, float)):
                prev_c = ai_cond.get(f"{ai_id}|{cv}")
                ai_cond[f"{ai_id}|{cv}"] = float(cm) if (is_admin or prev_c is None) else max(float(prev_c), float(cm))
        if ((isinstance(hm, (int, float)) and hm > 0) or (isinstance(cm, (int, float)) and cm > 0)):
            cg_row = dn.get("група_післядії")
            if isinstance(cg_row, str) and cg_row.strip():
                ai_group[ai_id] = cg_row.strip()
            elif ai_group.get(ai_id) in (None, "", "NONE"):
                hg = ai_hrac.get(ai_id, "")
                ai_group[ai_id] = "ЗХ-002" if hg == "2" else ("ЗХ-003" if hg == "4" else "ЗХ-001")

    # 5. Склад препаратів + препарати (`склад_препаратів`, `препарати`)
    sklad_by_prep: dict[str, list[str]] = {}
    for row in довідники_шлюзу.get("склад_препаратів") or []:
        if not isinstance(row, dict) or row.get("archived"):
            continue
        dn = row.get("data") if isinstance(row.get("data"), dict) else row
        p_ref = str(dn.get("препарат") or "").strip()
        if not p_ref:
            continue
        r_ref = str(dn.get("речовина") or "").strip()
        w_name = str(dn.get("назва_як_написано") or "").strip().lower()
        if any(skip in w_name for skip in ("антидот", "етоксилат", "прилипач", "амінокислот")):
            continue
        ai_id = ai_id_by_rec.get(r_ref) or (ai_aliases.get(w_name, w_name) if w_name else "")
        if not ai_id or any(skip in ai_id for skip in ("антидот", "етоксилат", "прилипач")):
            continue
        lst = sklad_by_prep.setdefault(p_ref, [])
        if ai_id not in lst:
            lst.append(ai_id)

    base_fallbacks: list[tuple[str, list[str]]] = []
    for row in довідники_шлюзу.get("препарати") or []:
        if not isinstance(row, dict) or row.get("archived"):
            continue
        rec_id = str(row.get("rec_id") or "")
        dn = row.get("data") if isinstance(row.get("data"), dict) else row
        p_name = str(dn.get("назва") or "").strip()
        if not p_name:
            continue
        ais = list(sklad_by_prep.get(rec_id) or [])
        if not ais and isinstance(dn.get("склад"), list):
            for s_it in dn["склад"]:
                if not isinstance(s_it, dict):
                    continue
                r_ref = str(s_it.get("речовина") or "").strip()
                s_nm = str(s_it.get("ai_id") or s_it.get("назва") or "").strip().lower()
                if any(skip in s_nm for skip in ("антидот", "етоксилат", "прилипач")):
                    continue
                aid = ai_id_by_rec.get(r_ref) or ai_aliases.get(s_nm, s_nm)
                if aid and aid not in ais:
                    ais.append(aid)
        if not ais:
            continue

        is_admin = row.get("source_flag") == "admin_brain" or bool(dn.get("джерело_мозку"))
        raw_low = p_name.lower()
        norm_key = _ключ_препарату_каталогу(p_name)
        if is_admin:
            prod_to_ai[raw_low] = ais
            if norm_key:
                prod_to_ai[norm_key] = ais
        else:
            prod_to_ai.setdefault(raw_low, ais)
            if norm_key:
                prod_to_ai.setdefault(norm_key, ais)
                stripped = re.sub(r"\s+\d+(\s+[a-zа-яіїєґ]{1,4})?$", "", norm_key).strip()
                if stripped and stripped != norm_key:
                    base_fallbacks.append((stripped, ais))

    for b_key, b_ais in base_fallbacks:
        prod_to_ai.setdefault(b_key, b_ais)

    # 6. Сорти й гібриди (`сорти`)
    for row in довідники_шлюзу.get("сорти") or []:
        if not isinstance(row, dict) or row.get("archived"):
            continue
        dn = row.get("data") if isinstance(row.get("data"), dict) else row
        v_name = str(dn.get("назва") or dn.get("name") or "").strip()
        if not v_name:
            continue
        oz = dn.get("ознаки") if isinstance(dn.get("ознаки"), dict) else {}
        fao_raw = dn.get("фао") if dn.get("фао") is not None else dn.get("fao", oz.get("фао"))
        fao_val: int | None = None
        if isinstance(fao_raw, (int, float)) and fao_raw > 0:
            fao_val = int(fao_raw)
        elif isinstance(fao_raw, str) and fao_raw.strip().isdigit():
            fao_val = int(fao_raw.strip())

        tech_val = _нормалізувати_технологію_гібрида(
            dn.get("технологія")
            or dn.get("технологія_гербіциду")
            or dn.get("herbicide_tech")
            or oz.get("технологія_гербіциду")
            or oz.get("технологія")
        )
        raw_tax = str(dn.get("культура_назва") or dn.get("таксон") or dn.get("crop") or "").strip()
        crop_ua = _МАПА_КУЛЬТУР_ДОВІДНИКІВ.get(raw_tax.lower(), raw_tax) if raw_tax else ""

        variants = {v_name, v_name.lower(), v_name.upper()}
        orig_lang = str(oz.get("назва_мовою_заявника") or "").strip()
        if orig_lang:
            variants.update({orig_lang, orig_lang.lower(), orig_lang.upper()})
        for syn in (dn.get("синоніми") or oz.get("синоніми") or []):
            if isinstance(syn, str) and syn.strip():
                variants.update({syn.strip(), syn.strip().lower(), syn.strip().upper()})

        for kv in variants:
            if fao_val is not None:
                hyb_fao[kv] = fao_val
            if tech_val:
                hyb_tech[kv] = tech_val
            if crop_ua:
                hyb_crop[kv] = crop_ua

    # 7. Добрива (`добрива`)
    for row in довідники_шлюзу.get("добрива") or []:
        if not isinstance(row, dict) or row.get("archived"):
            continue
        dn = row.get("data") if isinstance(row.get("data"), dict) else row
        comp_entry: dict[str, float] = {}
        for src_f, dst_f in (("n_відс", "N"), ("p2o5_відс", "P2O5"), ("k2o_відс", "K2O"), ("s_відс", "S")):
            v = dn.get(src_f)
            if isinstance(v, (int, float)) and v > 0:
                comp_entry[dst_f] = float(v)
        if not comp_entry:
            continue
        for fn in (dn.get("назва"), dn.get("назва_англ")):
            if isinstance(fn, str) and fn.strip():
                fert_comp[fn.strip().lower()] = comp_entry

    return out


def завантажити_небо_зі_шлюзу(
    довідники_шлюзу: dict[str, list[dict[str, Any]]],
    *,
    owner_rules: dict[str, dict[str, Any]] | None = None,
    extra_mechanisms: list[dict[str, Any]] | None = None,
    extra_reference_records: list[dict[str, Any]] | None = None,
) -> ЗібранеНебо:
    """Збирає перевірений знімок `ЗібранеНебо`, де довідкові таблиці та відбиток `snapshot_sha256`
    походять із наборів `reference` шлюзу бази сайту (не з локальних файлів довідників комп'ютера)."""
    from app.core.мозок import правила_власника as ПВ

    bundle = json.loads(_ШЛЯХ_МЕХАНІЗМІВ_30.read_text(encoding="utf-8"))
    mechs = list(bundle.get("mechanisms") or [])
    if extra_mechanisms:
        mechs.extend(extra_mechanisms)

    ref_tables = зібрати_таблиці_неба_зі_шлюзу(
        довідники_шлюзу,
        базові_таблиці=bundle.get("reference_tables") or {},
    )
    if extra_reference_records:
        ref_tables = застосувати_додаткові_записи_довідників(ref_tables, extra_reference_records)

    if owner_rules is None:
        owner_rules = ПВ.РеєстрПравилВласника.завантажити_типові().для_таблиць_рушія()

    return зібрати_небо(
        mechs,
        owner_rules=owner_rules,
        reference_tables=ref_tables,
        version=str(bundle.get("version") or "1.0.0"),
    )


@functools.lru_cache(maxsize=2)
def _базові_гібриди_фао() -> dict[str, int]:
    out: dict[str, int] = {}
    if _ШЛЯХ_СОРТІВ.exists():
        raw = json.loads(_ШЛЯХ_СОРТІВ.read_text(encoding="utf-8"))
        for rec in raw.get("записи") or []:
            dn = rec.get("дані") or {}
            nm = str(dn.get("назва") or "").strip()
            fao = dn.get("фао")
            if nm and isinstance(fao, (int, float)) and fao > 0:
                out[nm] = int(fao)
                out[nm.lower()] = int(fao)
    return out


def завантажити_небо_типове(
    *,
    owner_rules: dict[str, dict[str, Any]] | None = None,
    extra_mechanisms: list[dict[str, Any]] | None = None,
    extra_reference_records: list[dict[str, Any]] | None = None,
    включити_неформалізовані_картки: bool = False,
) -> ЗібранеНебо:
    """Завантажує 30 формалізованих механізмів Зрізу 1, довідкові таблиці та правила Власника,
    перевіряє кожен запис і повертає незмінний знімок `ЗібранеНебо`."""
    from app.core.мозок import правила_власника as ПВ

    bundle = json.loads(_ШЛЯХ_МЕХАНІЗМІВ_30.read_text(encoding="utf-8"))
    mechs = list(bundle.get("mechanisms") or [])
    if extra_mechanisms:
        mechs.extend(extra_mechanisms)

    ref_tables: dict[str, dict[str, Any]] = json.loads(
        json.dumps(bundle.get("reference_tables") or {}, ensure_ascii=False)
    )
    # Доповнюємо ФАО гібридів із базового довідника сортів (не перезаписуючи явно заданих)
    hyb_fao = ref_tables.setdefault("hybrid_fao", {})
    for k, v in _базові_гібриди_фао().items():
        hyb_fao.setdefault(k, v)

    # Переконуємось, що всі 45 речовин із післядія_гербіцидів.json присутні у таблицях HRAC / груп післядії
    if _ШЛЯХ_ПІСЛЯДІЇ.exists():
        carry = json.loads(_ШЛЯХ_ПІСЛЯДІЇ.read_text(encoding="utf-8"))
        ai_hrac = ref_tables.setdefault("ai_hrac_group", {})
        ai_group = ref_tables.setdefault("ai_carryover_group", {})
        for row in carry.get("ґрунт") or []:
            a_en = str(row.get("active_en") or "").strip().lower()
            if a_en:
                ai_hrac.setdefault(a_en, str(row.get("hrac_group") or ""))
                ai_group.setdefault(a_en, "NONE")

    ref_tables = застосувати_додаткові_записи_довідників(ref_tables, extra_reference_records)

    if owner_rules is None:
        owner_rules = ПВ.РеєстрПравилВласника.завантажити_типові().для_таблиць_рушія()

    if включити_неформалізовані_картки:
        наявні_ід = {m["id"] for m in mechs}
        mechs.extend(обгорнути_неформалізовані_картки_неба(виключити_ід=наявні_ід))

    return зібрати_небо(
        mechs,
        owner_rules=owner_rules,
        reference_tables=ref_tables,
        version=str(bundle.get("version") or "1.0.0"),
    )


def обгорнути_неформалізовані_картки_неба(
    *,
    виключити_ід: set[str] | None = None,
) -> list[dict[str, Any]]:
    """Перетворює решту неформалізованих карток `карта_залежностей.json` на чесні записи
    `eval_mode: "agent_only"`, `tier: "soft_textbook"`, `money_contour: "soft_textbook_no_money"`.
    Жодна з них не отримує тихого обходу чи права впливати на гроші або жорсткі заборони."""
    викл = виключити_ід or set()
    if not _ШЛЯХ_КАРТИ_ЗАЛЕЖНОСТЕЙ.exists():
        return []
    raw = json.loads(_ШЛЯХ_КАРТИ_ЗАЛЕЖНОСТЕЙ.read_text(encoding="utf-8"))
    результат: list[dict[str, Any]] = []
    for card in raw.get("картки") or []:
        cid = str(card.get("код") or "").strip()
        if not cid or cid in викл or not _ID_RE.match(cid):
            continue
        назва = str(card.get("назва") or f"Картка {cid}").strip()
        if len(назва) < 5:
            назва = f"Картка Неба {cid}"
        тип = str(card.get("тип") or "М")
        if тип not in ДОЗВОЛЕНІ_ТИПИ_ДОКАЗУ:
            тип = "М"
        площини = [p for p in (card.get("площини") or []) if p in ДОЗВОЛЕНІ_ПЛОЩИНИ] or ["В1"]
        культури = [str(c) for c in (card.get("культури") or []) if isinstance(c, str) and len(c.strip()) >= 2] or [
            "Усі культури"
        ]
        результат.append({
            "id": cid,
            "name": назва,
            "law_ref": f"ЯДРО-{площини[0]}-{cid}",
            "source_card_origin": "app/core/лічильник_ядра/дані/карта_залежностей.json",
            "tier": "soft_textbook",
            "role": "observation",
            "evidence_type": тип,
            "money_contour": "soft_textbook_no_money",
            "profiles": ["розбір_сезону"],
            "crops": культури,
            "planes": площини,
            "required_atoms": [],
            "optional_atoms": [],
            "eval_mode": "agent_only",
            "trigger_ast": None,
            "response_refs": ["app/core/лічильник_ядра/дані/карта_залежностей.json"],
            "status": "candidate",
            "confidence_cap": "У4",
            "version": "1.0.0",
        })
    return результат


def перевірити_джерела_таблиць(шлях: pathlib.Path | None = None) -> dict[str, dict[str, str]]:
    """Звіряє маніфест `table_sources` у пакеті Неба (`механізми_30.json`):
    кожна таблиця з `reference_tables` мусить мати `law_ref`, існуюче першоджерело і збіжний `source_sha256`."""
    target = шлях or _ШЛЯХ_МЕХАНІЗМІВ_30
    bundle = json.loads(target.read_text(encoding="utf-8"))
    ref_tables = bundle.get("reference_tables") or {}
    t_sources = bundle.get("table_sources") or {}
    if not isinstance(t_sources, dict):
        raise ПомилкаСхемиМеханізму("у пакеті Неба бракує словника 'table_sources'")
    for tname in ref_tables:
        meta = t_sources.get(tname)
        if not isinstance(meta, dict):
            raise ПомилкаСхемиМеханізму(f"для таблиці reference_tables.{tname} відсутній запис у table_sources")
        src_rel = str(meta.get("source") or "").strip()
        lref = str(meta.get("law_ref") or "").strip()
        sha_exp = str(meta.get("source_sha256") or "").strip()
        if not _LAW_REF_RE.match(lref):
            raise ПомилкаСхемиМеханізму(f"таблиця {tname}: некоректний law_ref {lref!r}")
        src_p = _КОРІНЬ_ПРОЄКТУ / src_rel
        if not src_rel or not src_p.exists():
            raise ПомилкаСхемиМеханізму(f"таблиця {tname}: першоджерело не знайдено на диску ({src_rel!r})")
        # Відбиток змісту, а не закінчень рядків: на Windows git дає CRLF, у сховищі й копіях — LF.
        sha_actual = hashlib.sha256(src_p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
        if sha_actual != sha_exp:
            raise ПомилкаСхемиМеханізму(
                f"таблиця {tname}: змінився відбиток першоджерела {src_rel} ({sha_actual[:12]} != {sha_exp[:12]})"
            )
    return t_sources
