# -*- coding: utf-8 -*-
"""Чотиризначний рушій умов на основі `app.core.кухня.логіка` (без жодної предметної константи).

Успадковує чотиризначну логіку `true · false · unknown · conflict` (українські підписи:
`так · ні · не відомо · конфлікт`), сім станів `Значення` (включно з проміжками та
`нижче виявлення`) і точну десяткову арифметику `Decimal(36)` із `app.core.кухня.логіка`.

Розширення граматики предикатів:
  1. `exists` (`collection`, `var`, `where`) — квантор існування над колекціями змінної довжини;
  2. `contains` — перевірка належності елемента колекції (`right in left`);
  3. `lookup` / `lookup_tuple` / `rule` — читання значень із зовнішніх таблиць і правил за ключем;
  4. `months_between` / `days_between` та `coalesce` — календарна різниця дат і явне заміщення;
  5. Чисте збирання `missing_atoms` — відсутні входи піднімаються лише з `unknown`-гілок і лише
     тоді, коли сам логічний вузол залишився у стані `unknown`.
"""
from __future__ import annotations

import datetime as dt
from decimal import Decimal
from typing import Any

from app.core.кухня import логіка as Л

TRUE, FALSE, UNKNOWN, CONFLICT = Л.TRUE, Л.FALSE, Л.UNKNOWN, Л.CONFLICT
ЛОГІЧНІ = Л.ЛОГІЧНІ

ТАК, НІ, НЕ_ВІДОМО, КОНФЛІКТ_ЛОГ = "так", "ні", "не відомо", "конфлікт"
ПОЗНАЧКА_М_ЯКОГО_ЗНАННЯ = "оцінка ШІ, не перевірено"
ПОЗНАЧКА_ОЦІНЮЄ_АГЕНТ = "оцінює агент"
ЛОГІЧНИЙ_У_УКР = {
    TRUE: ТАК,
    FALSE: НІ,
    UNKNOWN: НЕ_ВІДОМО,
    CONFLICT: КОНФЛІКТ_ЛОГ,
}
УКР_У_ЛОГІЧНИЙ = {v: k for k, v in ЛОГІЧНИЙ_У_УКР.items()}

ВІДОМО = Л.ВІДОМО
НЕВІДОМО = Л.НЕВІДОМО
ЗАСТАРІЛО = Л.ЗАСТАРІЛО
НЕДІЙСНЕ = Л.НЕДІЙСНЕ
НЕ_ЗАСТОСОВУЄТЬСЯ = Л.НЕ_ЗАСТОСОВУЄТЬСЯ
НИЖЧЕ_ВИЯВЛЕННЯ = Л.НИЖЧЕ_ВИЯВЛЕННЯ
КОНФЛІКТ = Л.КОНФЛІКТ
СТАНИ_ЗНАЧЕННЯ = Л.СТАНИ_ЗНАЧЕННЯ

_АЛІАСИ_СТАНІВ = {
    "known": ВІДОМО,
    "unknown": НЕВІДОМО,
    "stale": ЗАСТАРІЛО,
    "invalid": НЕДІЙСНЕ,
    "not_applicable": НЕ_ЗАСТОСОВУЄТЬСЯ,
    "below_dl": НИЖЧЕ_ВИЯВЛЕННЯ,
    "conflict": КОНФЛІКТ,
    **{s: s for s in СТАНИ_ЗНАЧЕННЯ},
}

_ДНІВ_У_МІСЯЦІ = Decimal("30.4375")
_КВАНТ_МІСЯЦІВ = Decimal("0.01")


def норм_стан(стан: str | None) -> str:
    if стан is None:
        return НЕВІДОМО
    if стан not in _АЛІАСИ_СТАНІВ:
        raise ValueError(f"невідомий стан значення: {стан!r}")
    return _АЛІАСИ_СТАНІВ[стан]


def _iso_date(val: Any, назва: str = "дата") -> dt.date:
    if isinstance(val, dt.datetime):
        return val.date()
    if isinstance(val, dt.date):
        return val
    s = str(val or "").strip()
    if len(s) < 10:
        raise ValueError(f"некоректна {назва}: {val!r} (очікується YYYY-MM-DD)")
    return dt.date.fromisoformat(s[:10])


class AtomValue:
    """Атом входу з двома датами (`date_event`, `date_known`), джерелом і сумісністю з `кухня.логіка.Значення`."""

    __slots__ = (
        "стан",
        "значення",
        "нижня",
        "верхня",
        "одиниця",
        "date_event",
        "date_known",
        "source",
        "джерела",
        "method",
        "layer",
        "zone_id",
        "confidence",
    )

    def __init__(
        self,
        state: str = ВІДОМО,
        value: Any = None,
        *,
        lower: Any = None,
        upper: Any = None,
        unit: str | None = None,
        date_event: str | None = None,
        date_known: str | None = None,
        source: str = "",
        conflict_sources: list[str] | tuple[str, ...] | None = None,
        method: str | None = None,
        layer: str | None = None,
        zone_id: str | None = None,
        confidence: str | None = None,
    ):
        ст = норм_стан(state)
        d_ev = _iso_date(date_event, "date_event").isoformat() if date_event else None
        d_kn = _iso_date(date_known, "date_known").isoformat() if date_known else None
        if d_ev and d_kn and d_kn < d_ev:
            raise ValueError(f"неможливий порядок дат: date_known ({d_kn}) < date_event ({d_ev})")
        self.стан = ст
        self.значення = value
        self.нижня = lower
        self.верхня = upper
        self.одиниця = unit
        self.date_event = d_ev
        self.date_known = d_kn
        self.source = str(source or "")
        self.джерела = tuple(conflict_sources or ())
        self.method = method
        self.layer = layer
        self.zone_id = zone_id
        self.confidence = confidence

    @property
    def state(self) -> str:
        return {
            ВІДОМО: "known",
            НЕВІДОМО: "unknown",
            ЗАСТАРІЛО: "stale",
            НЕДІЙСНЕ: "invalid",
            НЕ_ЗАСТОСОВУЄТЬСЯ: "not_applicable",
            НИЖЧЕ_ВИЯВЛЕННЯ: "below_dl",
            КОНФЛІКТ: "conflict",
        }[self.стан]

    @property
    def value(self) -> Any:
        return self.значення

    def у_словник(self) -> dict[str, Any]:
        out: dict[str, Any] = {"стан": self.стан, "значення": self.значення}
        if self.нижня is not None or self.верхня is not None:
            out["нижня"] = self.нижня
            out["верхня"] = self.верхня
        if self.source:
            out["source"] = self.source
        return out

    def у_значення(self) -> Л.Значення:
        return Л.Значення(
            стан=self.стан,
            значення=self.значення,
            нижня=self.нижня,
            верхня=self.верхня,
            звідки=self.source or None,
            одиниця=self.одиниця,
            джерела=self.джерела,
        )

    @classmethod
    def wrap(cls, raw: Any) -> "AtomValue":
        if isinstance(raw, AtomValue):
            return raw
        if isinstance(raw, Л.Значення):
            return cls(
                raw.стан,
                raw.значення,
                lower=raw.нижня,
                upper=raw.верхня,
                unit=raw.одиниця,
                source=str(raw.звідки or ""),
                conflict_sources=raw.джерела,
            )
        if isinstance(raw, dict) and "стан" in raw and ("значення" in raw or "нижня" in raw or "верхня" in raw):
            return cls(
                raw["стан"],
                raw.get("значення"),
                lower=raw.get("нижня"),
                upper=raw.get("верхня"),
                source=str(raw.get("source") or ""),
            )
        if raw is None:
            return cls(НЕВІДОМО, None)
        return cls(ВІДОМО, raw)


Значення = AtomValue


def зробити_значення(
    значення: Any = None,
    *,
    стан: str = ВІДОМО,
    нижня: Any = None,
    верхня: Any = None,
    одиниця: str | None = None,
    date_event: str | None = None,
    date_known: str | None = None,
    джерело: str | None = None,
    позначка: str | None = None,
    джерела: list[str] | tuple[str, ...] | None = None,
) -> AtomValue:
    src = str(джерело or "")
    if позначка:
        src = f"{src} ({позначка})".strip()
    return AtomValue(
        стан,
        значення,
        lower=нижня,
        upper=верхня,
        unit=одиниця,
        date_event=date_event,
        date_known=date_known,
        source=src,
        conflict_sources=джерела,
    )

    def словник(self) -> dict[str, Any]:
        out = self.у_значення().словник()
        if self.date_event:
            out["date_event"] = self.date_event
        if self.date_known:
            out["date_known"] = self.date_known
        if self.method:
            out["method"] = self.method
        if self.layer:
            out["layer"] = self.layer
        if self.zone_id:
            out["zone_id"] = self.zone_id
        if self.confidence:
            out["confidence"] = self.confidence
        return out


class EvalTrace:
    """Точний слід виконання умови: прочитані входи, відсутні входи, конфлікти, збіги колекцій."""

    def __init__(self) -> None:
        self.read_atoms: set[str] = set()
        self.read_refs: set[str] = set()
        self.read_rules: set[str] = set()
        self.missing_atoms: list[str] = []
        self.conflicts: list[str] = []
        self.matched_items: list[dict[str, Any]] = []
        self.assumptions: list[str] = []

    def mark_missing(self, key: str) -> None:
        if key and key not in self.missing_atoms:
            self.missing_atoms.append(key)

    def mark_conflict(self, key: str) -> None:
        if key and key not in self.conflicts:
            self.conflicts.append(key)

    def merge_reads_and_conflicts(self, other: "EvalTrace") -> None:
        self.read_atoms.update(other.read_atoms)
        self.read_refs.update(other.read_refs)
        self.read_rules.update(other.read_rules)
        for c in other.conflicts:
            self.mark_conflict(c)
        for a in other.assumptions:
            if a not in self.assumptions:
                self.assumptions.append(a)


def _різниця_днів(d1_raw: Any, d2_raw: Any) -> Decimal:
    t1 = _iso_date(d1_raw, "дата_початку")
    t2 = _iso_date(d2_raw, "дата_кінця")
    return Decimal(t2.toordinal() - t1.toordinal())


def _різниця_місяців(d1_raw: Any, d2_raw: Any) -> Decimal:
    днів = _різниця_днів(d1_raw, d2_raw)
    return Л.КОНТЕКСТ.divide(днів, _ДНІВ_У_МІСЯЦІ).quantize(_КВАНТ_МІСЯЦІВ, context=Л.КОНТЕКСТ)


def _діапазон_дат(av: AtomValue) -> tuple[Any, Any] | None:
    if isinstance(av.значення, dict) and ("min" in av.значення or "max" in av.значення):
        lo = av.значення.get("min") or av.значення.get("max")
        hi = av.значення.get("max") or av.значення.get("min")
        if lo and hi:
            return lo, hi
    if av.нижня is not None and av.верхня is not None:
        return av.нижня, av.верхня
    if av.значення is not None:
        return av.значення, av.значення
    return None


def _календарна_різниця(av1: AtomValue, av2: AtomValue, *, у_місяцях: bool) -> AtomValue:
    if av1.стан == КОНФЛІКТ or av2.стан == КОНФЛІКТ:
        return AtomValue(КОНФЛІКТ, None, conflict_sources=av1.джерела + av2.джерела)
    if av1.стан != ВІДОМО or av2.стан != ВІДОМО:
        return AtomValue(НЕВІДОМО, None)
    r1 = _діапазон_дат(av1)
    r2 = _діапазон_дат(av2)
    if r1 is None or r2 is None:
        return AtomValue(НЕВІДОМО, None)
    fn = _різниця_місяців if у_місяцях else _різниця_днів
    candidates = [fn(r1[0], r2[0]), fn(r1[0], r2[1]), fn(r1[1], r2[0]), fn(r1[1], r2[1])]
    lo, hi = min(candidates), max(candidates)
    if lo == hi:
        return AtomValue(ВІДОМО, lo)
    mid = Л.КОНТЕКСТ.divide(Л.КОНТЕКСТ.add(lo, hi), Decimal(2))
    if у_місяцях:
        mid = mid.quantize(_КВАНТ_МІСЯЦІВ, context=Л.КОНТЕКСТ)
    return AtomValue(ВІДОМО, mid, lower=lo, upper=hi)


def _є_вміст_атома(v: AtomValue) -> bool:
    return v.значення is not None or (v.нижня is not None and v.верхня is not None)


def _порівняти_два_атоми(оп: str, лівий: AtomValue, правий: AtomValue) -> str:
    if лівий.стан == КОНФЛІКТ or правий.стан == КОНФЛІКТ:
        return CONFLICT
    if правий.стан == НИЖЧЕ_ВИЯВЛЕННЯ:
        return UNKNOWN
    if правий.стан != ВІДОМО or not _є_вміст_атома(правий):
        return UNKNOWN

    # Якщо лівий або правий має явний інтервал невизначеності [нижня; верхня],
    # висновок істинний/хибний лише коли ВЕСЬ інтервал дає однаковий результат.
    має_інтервал_л = лівий.стан == ВІДОМО and лівий.нижня is not None and лівий.верхня is not None and лівий.нижня != лівий.верхня
    має_інтервал_п = правий.нижня is not None and правий.верхня is not None and правий.нижня != правий.верхня
    if (має_інтервал_л or має_інтервал_п) and оп in ("lt", "le", "gt", "ge", "eq", "ne"):
        л_низ = Л.десяткове(лівий.нижня if має_інтервал_л else лівий.значення)
        л_верх = Л.десяткове(лівий.верхня if має_інтервал_л else лівий.значення)
        п_низ = Л.десяткове(правий.нижня if має_інтервал_п else правий.значення)
        п_верх = Л.десяткове(правий.верхня if має_інтервал_п else правий.значення)
        if л_низ is None or л_верх is None or п_низ is None or п_верх is None:
            return UNKNOWN
        if оп == "lt":
            return TRUE if л_верх < п_низ else (FALSE if л_низ >= п_верх else UNKNOWN)
        if оп == "le":
            return TRUE if л_верх <= п_низ else (FALSE if л_низ > п_верх else UNKNOWN)
        if оп == "gt":
            return TRUE if л_низ > п_верх else (FALSE if л_верх <= п_низ else UNKNOWN)
        if оп == "ge":
            return TRUE if л_низ >= п_верх else (FALSE if л_верх < п_низ else UNKNOWN)
        if оп == "eq":
            if л_верх < п_низ or л_низ > п_верх:
                return FALSE
            return TRUE if (л_низ == л_верх == п_низ == п_верх) else UNKNOWN
        if оп == "ne":
            if л_верх < п_низ or л_низ > п_верх:
                return TRUE
            return FALSE if (л_низ == л_верх == п_низ == п_верх) else UNKNOWN

    if лівий.стан == ВІДОМО and лівий.значення is None:
        return UNKNOWN
    return Л.порівняння(оп, лівий.у_значення(), правий.значення)


def _арифметика(оп: str, a_av: AtomValue, b_av: AtomValue) -> AtomValue:
    if a_av.стан == КОНФЛІКТ or b_av.стан == КОНФЛІКТ:
        return AtomValue(КОНФЛІКТ, None, conflict_sources=a_av.джерела + b_av.джерела)
    if a_av.стан != ВІДОМО or b_av.стан != ВІДОМО or a_av.значення is None or b_av.значення is None:
        return AtomValue(НЕВІДОМО, None)
    da = Л.десяткове(a_av.значення)
    db = Л.десяткове(b_av.значення)
    if da is None or db is None:
        return AtomValue(НЕВІДОМО, None)
    if оп == "add":
        return AtomValue(ВІДОМО, Л.КОНТЕКСТ.add(da, db))
    if оп == "sub":
        return AtomValue(ВІДОМО, Л.КОНТЕКСТ.subtract(da, db))
    if оп == "mul":
        return AtomValue(ВІДОМО, Л.КОНТЕКСТ.multiply(da, db))
    if оп == "div":
        if db == 0:
            return AtomValue(НЕВІДОМО, None)
        return AtomValue(ВІДОМО, Л.КОНТЕКСТ.divide(da, db))
    raise ValueError(f"невідома арифметична операція: {оп}")


def resolve_expr(
    expr: Any,
    atoms: dict[str, Any],
    ctx: dict[str, Any],
    refs: dict[str, Any],
    env: dict[str, Any] | None = None,
    trace: EvalTrace | None = None,
) -> AtomValue:
    """Обчислює терм виразу в `AtomValue` без жодних предметних припущень."""
    env = env or {}
    trace = trace if trace is not None else EvalTrace()

    if not isinstance(expr, dict):
        return AtomValue.wrap(expr)

    if "const" in expr:
        return AtomValue(ВІДОМО, expr["const"])

    if "atom" in expr or "атом" in expr:
        k = expr.get("atom") if "atom" in expr else expr["атом"]
        trace.read_atoms.add(k)
        raw = atoms.get(k)
        v = AtomValue.wrap(raw) if raw is not None else AtomValue(НЕВІДОМО, None)
        if v.стан == КОНФЛІКТ:
            trace.mark_conflict(f"atom:{k}")
            return v
        if v.стан == НИЖЧЕ_ВИЯВЛЕННЯ:
            return v
        if v.стан != ВІДОМО or not _є_вміст_атома(v):
            trace.mark_missing(f"atom:{k}")
            return AtomValue(НЕВІДОМО, None)
        return v

    if "ctx" in expr or "контекст" in expr:
        path = expr.get("ctx") if "ctx" in expr else expr["контекст"]
        cur: Any = ctx
        for part in str(path).split("."):
            if isinstance(cur, dict) and part in cur:
                cur = cur[part]
            else:
                trace.mark_missing(f"ctx:{path}")
                return AtomValue(НЕВІДОМО, None)
        v = AtomValue.wrap(cur)
        if v.стан == КОНФЛІКТ:
            trace.mark_conflict(f"ctx:{path}")
            return v
        if v.стан != ВІДОМО or not _є_вміст_атома(v):
            trace.mark_missing(f"ctx:{path}")
            return AtomValue(НЕВІДОМО, None)
        return v

    if "var" in expr:
        path = str(expr["var"])
        parts = path.split(".")
        if parts[0] not in env:
            trace.mark_missing(f"var:{path}")
            return AtomValue(НЕВІДОМО, None)
        cur = env[parts[0]]
        for part in parts[1:]:
            if isinstance(cur, dict) and part in cur:
                cur = cur[part]
            else:
                trace.mark_missing(f"var:{path}")
                return AtomValue(НЕВІДОМО, None)
        v = AtomValue.wrap(cur)
        if v.стан == КОНФЛІКТ:
            trace.mark_conflict(f"var:{path}")
            return v
        if v.стан != ВІДОМО or not _є_вміст_атома(v):
            trace.mark_missing(f"var:{path}")
        return v

    if "rule" in expr:
        rule_id = str(expr["rule"])
        trace.read_rules.add(rule_id)
        rules_tbl = refs.get("owner_rules", {})
        if rule_id not in rules_tbl:
            trace.mark_missing(f"rule:{rule_id}")
            return AtomValue(НЕВІДОМО, None)
        entry = rules_tbl[rule_id]
        raw_val = entry["value"] if isinstance(entry, dict) and "value" in entry else entry
        return AtomValue.wrap(raw_val)

    if "coalesce" in expr:
        items = expr["coalesce"]
        sub_traces: list[EvalTrace] = []
        for idx, sub in enumerate(items):
            st_tr = EvalTrace()
            v = resolve_expr(sub, atoms, ctx, refs, env, st_tr)
            trace.merge_reads_and_conflicts(st_tr)
            sub_traces.append(st_tr)
            if v.стан == КОНФЛІКТ:
                return v
            if v.стан == ВІДОМО and _є_вміст_атома(v):
                if idx > 0 and isinstance(sub, dict) and "const" in sub:
                    trace.assumptions.append(f"coalesce_default={sub['const']!r}")
                return v
        for st_tr in sub_traces:
            for m in st_tr.missing_atoms:
                trace.mark_missing(m)
        return AtomValue(НЕВІДОМО, None)

    if "lookup" in expr:
        tbl_name = str(expr["lookup"])
        trace.read_refs.add(tbl_name)
        if tbl_name == "owner_rules" and isinstance(expr.get("key"), dict) and "const" in expr["key"]:
            trace.read_rules.add(str(expr["key"]["const"]))
        tbl = refs.get(tbl_name)
        kv = resolve_expr(expr["key"], atoms, ctx, refs, env, trace)
        if kv.стан == КОНФЛІКТ:
            return kv
        if kv.стан != ВІДОМО or kv.значення is None:
            return AtomValue(НЕВІДОМО, None)
        skey = str(kv.значення)
        if not isinstance(tbl, dict) or skey not in tbl:
            if "default" in expr:
                return AtomValue.wrap(expr["default"])
            trace.mark_missing(f"ref:{tbl_name}[{skey}]")
            return AtomValue(НЕВІДОМО, None)
        entry = tbl[skey]
        if tbl_name == "owner_rules" and isinstance(entry, dict) and "value" in entry:
            return AtomValue.wrap(entry["value"])
        return AtomValue.wrap(entry)

    if "lookup_tuple" in expr:
        tbl_name = str(expr["lookup_tuple"])
        trace.read_refs.add(tbl_name)
        tbl = refs.get(tbl_name)
        parts: list[str] = []
        for k_expr in expr["keys"]:
            kv = resolve_expr(k_expr, atoms, ctx, refs, env, trace)
            if kv.стан == КОНФЛІКТ:
                return kv
            if kv.стан != ВІДОМО or kv.значення is None:
                return AtomValue(НЕВІДОМО, None)
            parts.append(str(kv.значення))
        composite = "|".join(parts)
        if not isinstance(tbl, dict) or composite not in tbl:
            if "default" in expr:
                return AtomValue.wrap(expr["default"])
            trace.mark_missing(f"ref:{tbl_name}[{composite}]")
            return AtomValue(НЕВІДОМО, None)
        return AtomValue.wrap(tbl[composite])

    if "months_between" in expr:
        pair = expr["months_between"]
        d1 = resolve_expr(pair[0], atoms, ctx, refs, env, trace)
        d2 = resolve_expr(pair[1], atoms, ctx, refs, env, trace)
        return _календарна_різниця(d1, d2, у_місяцях=True)

    if "days_between" in expr:
        pair = expr["days_between"]
        d1 = resolve_expr(pair[0], atoms, ctx, refs, env, trace)
        d2 = resolve_expr(pair[1], atoms, ctx, refs, env, trace)
        return _календарна_різниця(d1, d2, у_місяцях=False)

    for a_op in ("add", "sub", "mul", "div"):
        if a_op in expr:
            pair = expr[a_op]
            av1 = resolve_expr(pair[0], atoms, ctx, refs, env, trace)
            av2 = resolve_expr(pair[1], atoms, ctx, refs, env, trace)
            return _арифметика(a_op, av1, av2)

    raise ValueError(f"невідомий терм виразу: {expr!r}")


def _нормалізувати_вузол_кухні(node: dict[str, Any]) -> dict[str, Any]:
    """Підтримка предикатів формату `app.core.кухня.логіка` (`оп` / `вхід` / `значення` / `аргументи`)."""
    if "op" in node or "оп" not in node:
        return node
    оп = node["оп"]
    if оп == "const":
        return {"op": "const", "value": node["значення"]}
    if оп in ("and", "or"):
        return {"op": оп, "args": [_нормалізувати_вузол_кухні(a) for a in node["аргументи"]]}
    if оп == "not":
        return {"op": "not", "arg": _нормалізувати_вузол_кухні(node["аргумент"])}
    вхід = node["вхід"]
    if "атом" in вхід:
        left_expr: dict[str, Any] = {"atom": вхід["атом"]}
    elif "контекст" in вхід:
        left_expr = {"ctx": вхід["контекст"]}
    elif "матриця" in вхід:
        left_expr = {"ctx": f"{вхід['матриця']}#{вхід['поле']}"}
    else:
        raise ValueError(f"невідомий вхід предиката: {вхід!r}")
    if оп == "known":
        return {"op": "known", "arg": left_expr}
    return {"op": оп, "left": left_expr, "right": {"const": node["значення"]}}


def evaluate_ast(
    node: dict[str, Any],
    atoms: dict[str, Any],
    ctx: dict[str, Any] | None = None,
    refs: dict[str, Any] | None = None,
    env: dict[str, Any] | None = None,
    trace: EvalTrace | None = None,
) -> tuple[str, EvalTrace]:
    """Оцінює дерево умови в чотиризначній логіці `true | false | unknown | conflict`."""
    ctx = ctx if ctx is not None else {}
    refs = refs if refs is not None else {}
    env = env if env is not None else {}
    trace = trace if trace is not None else EvalTrace()

    node = _нормалізувати_вузол_кухні(node)
    op = node["op"]

    if op == "const":
        return (TRUE if node["value"] else FALSE), trace

    if op == "const_unknown":
        return UNKNOWN, trace

    if op == "not":
        sub_tr = EvalTrace()
        v, _ = evaluate_ast(node["arg"], atoms, ctx, refs, env, sub_tr)
        trace.merge_reads_and_conflicts(sub_tr)
        trace.matched_items.extend(sub_tr.matched_items)
        res = Л.не(v)
        if res == UNKNOWN:
            for m in sub_tr.missing_atoms:
                trace.mark_missing(m)
        return res, trace

    if op in ("and", "or"):
        sub_results: list[tuple[str, EvalTrace]] = []
        for a in node["args"]:
            st_trace = EvalTrace()
            st_val, _ = evaluate_ast(a, atoms, ctx, refs, env, st_trace)
            trace.merge_reads_and_conflicts(st_trace)
            if st_val == TRUE:
                trace.matched_items.extend(st_trace.matched_items)
            sub_results.append((st_val, st_trace))
        vals = [v for v, _ in sub_results]
        combined = Л.і(*vals) if op == "and" else Л.або(*vals)
        if combined == UNKNOWN:
            for st_val, st_trace in sub_results:
                if st_val == UNKNOWN:
                    for m in st_trace.missing_atoms:
                        trace.mark_missing(m)
        return combined, trace

    if op == "known":
        sub_tr = EvalTrace()
        v = resolve_expr(node["arg"], atoms, ctx, refs, env, sub_tr)
        trace.merge_reads_and_conflicts(sub_tr)
        if v.стан == КОНФЛІКТ:
            return CONFLICT, trace
        return (TRUE if v.стан == ВІДОМО and v.значення is not None else FALSE), trace

    if op == "exists":
        col_tr = EvalTrace()
        col = resolve_expr(node["collection"], atoms, ctx, refs, env, col_tr)
        trace.merge_reads_and_conflicts(col_tr)
        if col.стан == КОНФЛІКТ:
            return CONFLICT, trace
        if col.стан != ВІДОМО or col.значення is None:
            for m in col_tr.missing_atoms:
                trace.mark_missing(m)
            return UNKNOWN, trace
        items = list(col.значення)
        if not items:
            return FALSE, trace
        var_name = str(node["var"])
        item_results: list[tuple[str, EvalTrace, Any]] = []
        for item in items:
            it_tr = EvalTrace()
            sub_env = dict(env, **{var_name: item})
            st, _ = evaluate_ast(node["where"], atoms, ctx, refs, sub_env, it_tr)
            trace.merge_reads_and_conflicts(it_tr)
            item_results.append((st, it_tr, item))
        combined = Л.або(*(st for st, _, _ in item_results))
        if combined == TRUE:
            for st, _, item in item_results:
                if st == TRUE:
                    trace.matched_items.append(item if isinstance(item, dict) else {"value": item})
        elif combined == UNKNOWN:
            for st, it_tr, _ in item_results:
                if st == UNKNOWN:
                    for m in it_tr.missing_atoms:
                        trace.mark_missing(m)
        return combined, trace

    left_tr = EvalTrace()
    right_tr = EvalTrace()
    lv = resolve_expr(node["left"], atoms, ctx, refs, env, left_tr)
    rv = resolve_expr(node["right"], atoms, ctx, refs, env, right_tr)
    trace.merge_reads_and_conflicts(left_tr)
    trace.merge_reads_and_conflicts(right_tr)

    if lv.стан == КОНФЛІКТ or rv.стан == КОНФЛІКТ:
        return CONFLICT, trace

    if op in ("lt", "le", "gt", "ge", "eq", "ne"):
        res = _порівняти_два_атоми(op, lv, rv)
        if res == UNKNOWN:
            for m in left_tr.missing_atoms + right_tr.missing_atoms:
                trace.mark_missing(m)
        return res, trace

    if lv.стан != ВІДОМО or rv.стан != ВІДОМО or lv.значення is None or rv.значення is None:
        for m in left_tr.missing_atoms + right_tr.missing_atoms:
            trace.mark_missing(m)
        return UNKNOWN, trace

    a, b = lv.значення, rv.значення
    if op == "in":
        if not isinstance(b, (list, tuple, set, frozenset)):
            raise TypeError(f"пра операнд 'in' має бути колекцією, отримано: {type(b).__name__}")
        return (TRUE if a in b else FALSE), trace
    if op == "contains":
        if not isinstance(a, (list, tuple, set, frozenset, str)):
            raise TypeError(f"лівий операнд 'contains' має бути колекцією, отримано: {type(a).__name__}")
        return (TRUE if b in a else FALSE), trace

    raise ValueError(f"невідомий логічний оператор: {op!r}")


def витягти_залежності_ast(node: Any) -> dict[str, set[str]]:
    """Статично витягує з дерева умови всі ключі входів (`atoms`, `ctx`, `refs`, `rules`)."""
    deps: dict[str, set[str]] = {
        "atoms": set(),
        "ctx": set(),
        "refs": set(),
        "rules": set(),
    }

    def _обійти(x: Any) -> None:
        if isinstance(x, list):
            for el in x:
                _обійти(el)
            return
        if not isinstance(x, dict):
            return
        if "оп" in x and "op" not in x:
            _обійти(_нормалізувати_вузол_кухні(x))
            return
        if "atom" in x:
            deps["atoms"].add(str(x["atom"]))
        if "ctx" in x:
            deps["ctx"].add(str(x["ctx"]))
        if "rule" in x:
            deps["rules"].add(str(x["rule"]))
            deps["refs"].add("owner_rules")
        if "lookup" in x:
            tbl = str(x["lookup"])
            deps["refs"].add(tbl)
            if tbl == "owner_rules" and isinstance(x.get("key"), dict) and "const" in x["key"]:
                deps["rules"].add(str(x["key"]["const"]))
        if "lookup_tuple" in x:
            deps["refs"].add(str(x["lookup_tuple"]))
        for val in x.values():
            if isinstance(val, (dict, list)):
                _обійти(val)

    if node is not None:
        _обійти(node)
    return deps


def побудувати_зворотний_індекс(mechanisms: list[dict[str, Any]]) -> dict[str, set[str]]:
    """Будує індекс інвалідації `ключ_залежності -> {mechanism_id}` для вибіркового перерахунку."""
    idx: dict[str, set[str]] = {}

    def _додати(ключ: str, mid: str) -> None:
        idx.setdefault(ключ, set()).add(mid)

    for m in mechanisms:
        mid = str(m["id"])
        for a in m.get("required_atoms") or []:
            s = str(a)
            _додати(s if ":" in s else f"atom:{s}", mid)
        for a in m.get("optional_atoms") or []:
            s = str(a)
            _додати(s if ":" in s else f"atom:{s}", mid)
        ast_nodes = [m.get("trigger_ast")]
        pc = m.get("planning_contract")
        if isinstance(pc, dict) and isinstance(pc.get("conditional_ast"), dict):
            ast_nodes.append(pc["conditional_ast"])
        for ast_n in ast_nodes:
            ast_deps = витягти_залежності_ast(ast_n)
            for a in ast_deps["atoms"]:
                _додати(f"atom:{a}", mid)
            for c in ast_deps["ctx"]:
                _додати(f"ctx:{c}", mid)
            for r in ast_deps["refs"]:
                _додати(f"ref:{r}", mid)
            for rl in ast_deps["rules"]:
                _додати(f"rule:{rl}", mid)
    return idx


def _у_чистий_json(obj: Any) -> Any:
    if isinstance(obj, AtomValue):
        return obj.у_словник()
    if isinstance(obj, Decimal):
        return float(obj)
    if isinstance(obj, dict):
        return {str(k): _у_чистий_json(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_у_чистий_json(x) for x in obj]
    return obj


def evaluate_mechanism(
    mech: dict[str, Any],
    atoms: dict[str, Any],
    ctx: dict[str, Any] | None = None,
    refs: dict[str, Any] | None = None,
    *,
    profile: str,
) -> dict[str, Any]:
    """Виконує один запис механізму в заданому профілі без предметних правил у коді."""
    ctx = ctx if ctx is not None else {}
    refs = refs if refs is not None else {}

    if profile not in (mech.get("profiles") or []):
        return {
            "id": mech["id"],
            "skipped": True,
            "reason": f"профіль «{profile}» не входить до списку профілів запису",
        }

    eval_mode = mech.get("eval_mode") or ("agent_only" if mech.get("trigger_ast") is None else "ast")
    tier = mech.get("tier", "hard")
    is_soft = tier != "hard"

    if eval_mode == "agent_only" or mech.get("trigger_ast") is None:
        return {
            "id": mech["id"],
            "name": mech["name"],
            "role": mech["role"],
            "profile": profile,
            "eval_mode": "agent_only",
            "tier": tier,
            "state": UNKNOWN,
            "state_uk": НЕ_ВІДОМО,
            "gate_state": None,
            "agent_only": True,
            "ai_unverified": True,
            "ai_badge": ПОЗНАЧКА_М_ЯКОГО_ЗНАННЯ if is_soft else ПОЗНАЧКА_ОЦІНЮЄ_АГЕНТ,
            "money_allowed": False,
            "read_atoms": [],
            "read_rules": [],
            "read_refs": [],
            "missing": ["eval_mode:agent_only"],
            "conflicts": [],
            "matched_items": [],
            "assumptions": [],
        }

    state, trace = evaluate_ast(mech["trigger_ast"], atoms, ctx, refs)
    gate_map = mech.get("gate_mapping")
    gate_state = gate_map.get(state) if isinstance(gate_map, dict) else None
    conditional_state: str | None = None
    missing_out = list(trace.missing_atoms) if state == UNKNOWN else []
    conflicts_out = list(trace.conflicts)
    matched_out = list(trace.matched_items)
    read_atoms = set(trace.read_atoms)
    read_rules = set(trace.read_rules)
    read_refs = set(trace.read_refs)
    assumptions_out = list(trace.assumptions)

    pc = mech.get("planning_contract")
    cond_ast = pc.get("conditional_ast") if isinstance(pc, dict) else None
    if profile != "розбір_сезону" and isinstance(gate_map, dict) and state == FALSE and isinstance(cond_ast, dict):
        c_state, c_trace = evaluate_ast(cond_ast, atoms, ctx, refs)
        conditional_state = c_state
        read_atoms |= c_trace.read_atoms
        read_rules |= c_trace.read_rules
        read_refs |= c_trace.read_refs
        for x in c_trace.assumptions:
            if x not in assumptions_out:
                assumptions_out.append(x)
        if c_state == TRUE:
            gate_state = pc.get("conditional_gate", "УМОВНО")
            for it in c_trace.matched_items:
                if it not in matched_out:
                    matched_out.append(it)
        elif c_state == UNKNOWN:
            gate_state = gate_map.get(UNKNOWN, "НЕ_ВІДОМО")
            for m_at in c_trace.missing_atoms:
                if m_at not in missing_out:
                    missing_out.append(m_at)
        elif c_state == CONFLICT:
            gate_state = gate_map.get(CONFLICT, "КОНФЛІКТ")
            for cf in c_trace.conflicts:
                if cf not in conflicts_out:
                    conflicts_out.append(cf)

    if is_soft and gate_state == "ЗАБОРОНЕНО":
        gate_state = None

    return {
        "id": mech["id"],
        "name": mech["name"],
        "role": mech["role"],
        "profile": profile,
        "eval_mode": "ast",
        "tier": tier,
        "state": state,
        "state_uk": ЛОГІЧНИЙ_У_УКР[state],
        "conditional_state": conditional_state,
        "gate_state": gate_state,
        "agent_only": False,
        "ai_unverified": is_soft,
        "ai_badge": ПОЗНАЧКА_М_ЯКОГО_ЗНАННЯ if is_soft else None,
        "money_allowed": not is_soft,
        "read_atoms": sorted(read_atoms),
        "read_rules": sorted(read_rules),
        "read_refs": sorted(read_refs),
        "missing": missing_out,
        "conflicts": conflicts_out,
        "matched_items": _у_чистий_json(matched_out),
        "assumptions": assumptions_out,
    }
