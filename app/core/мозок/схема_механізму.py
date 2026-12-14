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
