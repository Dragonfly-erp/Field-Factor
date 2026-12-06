"""Local SKY CORE AI pilot loop. Drafts never write fieldfactor.finding/v1.

The mock path costs nothing. The OpenAI path is explicitly enabled, uses only
the synthetic fixture for the first smoke, and has a fail-closed local budget.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from .questions import SOWING_QUESTIONS, QUESTION_IDS, validate_coverage
from .toolbox import PilotCase, Toolbox, canonical, tool_specs


MODEL_PRICES = {"gpt-6.2-astra": (8.0, 40.0), "gpt-6.2-sol": (2.0, 10.0)}
MAX_TURNS = 12
MAX_TOOL_CALLS = 30
MAX_OUTPUT_TOKENS = 6000
MAX_REQUEST_BYTES = 60000


def synthetic_case() -> PilotCase:
    """Invented control data only; never presented as a real farm result."""
    return PilotCase.from_dict({
        "case_id": "synthetic_sowing_01", "kind": "synthetic", "crop": "Пшениця озима",
        "history": [
            {"year": 2022, "crop": "Пшениця озима", "sowing_date": "2021-09-25", "date_quality": "exact",
             "predecessor": "Соя", "yield_t_ha": 5.8, "source_ref": "synthetic:history:2022"},
            {"year": 2023, "crop": "Пшениця озима", "sowing_date": "2022-10-03", "date_quality": "exact",
             "predecessor": "Ріпак", "yield_t_ha": 6.2, "source_ref": "synthetic:history:2023"},
            {"year": 2024, "crop": "Пшениця озима", "sowing_date": None, "date_quality": "missing",
             "predecessor": "Соя", "yield_t_ha": 6.0, "source_ref": "synthetic:history:2024"},
        ],
        "weather": [], "findings": [], "decision_links": [],
    })


def draft_schema() -> dict:
    row = {"type": "object", "properties": {
        "id": {"type": "string", "enum": sorted(QUESTION_IDS)},
        "status": {"type": "string", "enum": ["ANSWERED", "OPEN_MISSING", "OPEN_NOT_IMPLEMENTED", "NOT_APPLICABLE"]},
        "answer": {"type": "string"},
        "evidence_refs": {"type": "array", "items": {"type": "string"}},
        "unknowns": {"type": "array", "items": {"type": "string"}},
    }, "required": ["id", "status", "answer", "evidence_refs", "unknowns"], "additionalProperties": False}
    return {"type": "object", "properties": {
        "case_id": {"type": "string"},
        "questions": {"type": "array", "items": row},
        "planning_note": {"type": "string"},
    }, "required": ["case_id", "questions", "planning_note"], "additionalProperties": False}


def validate_draft(draft: dict, tools: Toolbox) -> dict:
    if not isinstance(draft, dict) or set(draft) != {"case_id", "questions", "planning_note"}:
        raise ValueError("invalid draft envelope")
    if draft["case_id"] != tools.case.case_id or not isinstance(draft["planning_note"], str):
        raise ValueError("draft does not match the selected case")
    validate_coverage(draft["questions"], tools.valid_refs)
    return {"status": "EXPERIMENTAL_DRAFT", "canonical_writes": 0, "activated": False,
            "draft": draft, "tool_trace": tools.trace}


def run_mock(case: PilotCase | None = None) -> dict:
    """Exercise the same allowlist and coverage gate without pretending to be B."""
    case = case or synthetic_case()
    if case.kind != "synthetic" or case.case_id != "synthetic_sowing_01":
        raise ValueError("the scripted mock covers only its named synthetic fixture")
    tools = Toolbox(case)
    observations = {name: tools.call(name, {}) for name in (
        "get_field_profile", "get_history", "get_weather_context",
        "compare_field_seasons", "list_applicable_methods",
        "get_existing_findings", "get_decision_links")}
    answered = {
        "sow.01": ("Історичні записи доступні; їхні культури, попередники, дати й результати наведені інструментом.",
                   [observations["get_history"]["evidence_ref"]]),
        "sow.02": ("Точність дат подана в первинних рядках; відсутня дата лишається відсутньою.",
                   [observations["get_history"]["evidence_ref"]]),
        "sow.06": ("Доступне лише описове порівняння власних сезонів тієї самої культури.",
                   [observations["compare_field_seasons"]["evidence_ref"]]),
    }
    missing = {"sow.04": "Погодні фази не надані в цьому випадку.",
               "sow.05": "Немає виміру сходів, густоти та фенології.",
               "sow.09": "Немає погодних і діагностичних фактів для перевірки альтернатив.",
               "sow.12": "Описових сезонів недостатньо для стійкої закономірності строку.",
               "sow.15": "Потрібні факти сходів, погоди й управлінських рішень за роками."}
    rows = []
    for q in SOWING_QUESTIONS:
        if q.id in answered:
            answer, refs = answered[q.id]
            rows.append({"id": q.id, "status": "ANSWERED", "answer": answer,
                         "evidence_refs": refs, "unknowns": []})
        else:
            reason = missing.get(q.id, "Придатний виконуваний метод або доказ для цього питання не підключено.")
            rows.append({"id": q.id, "status": "OPEN_MISSING" if q.id in missing else "OPEN_NOT_IMPLEMENTED",
                         "answer": "", "evidence_refs": [], "unknowns": [reason]})
    result = validate_draft({"case_id": case.case_id, "questions": rows,
                             "planning_note": "Синтетичний контроль; жодного майбутнього строку чи ефекту не призначено."}, tools)
    result.update({"provider": "local_mock", "api_status": "NOT_RUN", "usd_reserved": 0.0})
    return result


class BudgetExceeded(RuntimeError):
    pass


class BudgetLedger:
    """Conservative pre-call reservation in a private file outside Git.

    A reservation is not refunded after an API error because billing may still
    have occurred. This early pilot accepts one process at a time; lock
    contention fails closed.
    """

    def __init__(self, path: Path, cap_usd: float):
        if not 0 < cap_usd <= 10:
            raise ValueError("first synthetic smoke is capped at the owner's $10 limit")
        self.path = path
        self.cap_usd = cap_usd
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def reserve(self, model: str, request: dict, max_output_tokens: int) -> float:
        if model not in MODEL_PRICES or not 1 <= max_output_tokens <= MAX_OUTPUT_TOKENS:
            raise ValueError("unapproved model or output limit")
        request_bytes = len(canonical(request).encode("utf-8"))
        if request_bytes > MAX_REQUEST_BYTES:
            raise ValueError("request exceeds the bounded pilot context")
        input_price, output_price = MODEL_PRICES[model]
        # UTF-8 bytes are a deliberately conservative token ceiling for this
        # short text request. Double input and 1.5x output rates, then add 25%.
        reserve = round(1.25 * ((request_bytes + 5000) * input_price * 2
                                + max_output_tokens * output_price * 1.5) / 1_000_000, 6)
        import os
        lock = self.path.with_suffix(".lock")
        try:
            fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError as exc:
            raise BudgetExceeded("another pilot request or stale budget lock; stop and inspect") from exc
        try:
            os.close(fd)
            ledger = {"cap_usd": self.cap_usd, "reserved_usd": 0.0, "reservations": []}
            if self.path.exists():
                ledger = json.loads(self.path.read_text("utf-8"))
                if ledger["cap_usd"] != self.cap_usd:
                    raise BudgetExceeded("budget cap changed; use the frozen pilot limit")
            if ledger["reserved_usd"] + reserve > self.cap_usd:
                raise BudgetExceeded("next call would exceed the local pilot cap")
            ledger["reserved_usd"] = round(ledger["reserved_usd"] + reserve, 6)
            ledger["reservations"].append({"model": model, "reserved_usd": reserve,
                                            "request_sha256": hashlib.sha256(canonical(request).encode("utf-8")).hexdigest()})
            temporary = self.path.with_suffix(".new")
            temporary.write_text(json.dumps(ledger, ensure_ascii=False, indent=2) + "\n", "utf-8")
            os.replace(temporary, self.path)
        finally:
            lock.unlink(missing_ok=True)
        return reserve


def run_openai_synthetic(*, model: str, cap_usd: float, ledger_path: Path) -> dict:
    """Explicitly paid synthetic smoke. Never accepts real client data here."""
    from .secrets import get_api_key
    try:
        from openai import OpenAI
        import openai
    except ImportError as exc:
        raise RuntimeError("install the pinned OpenAI Python SDK in the local pilot runtime") from exc
    case = synthetic_case()
    tools = Toolbox(case)
    ledger = BudgetLedger(ledger_path, cap_usd)
    client = OpenAI(api_key=get_api_key(), timeout=45.0, max_retries=0)
    tool_defs = tool_specs()
    input_items: list[Any] = [
        {"role": "system", "content": "You are a research router for a synthetic agronomy fixture. Use only the supplied read-only tools. Never infer a causal sowing effect, future treatment or missing fact. Return all 15 pilot question statuses. Every answered question must cite exact tool evidence_ref. Open questions need a reason. Your output is an experimental draft, never canonical knowledge."},
        {"role": "user", "content": canonical({"case_id": case.case_id, "kind": case.kind,
                                                 "crop": case.crop,
                                                 "questions": [{"id": q.id, "title": q.title} for q in SOWING_QUESTIONS]})},
    ]
    usage = []
    reservations = []
    last_model = None
    calls_seen = 0
    for turn in range(MAX_TURNS):
        request = {"model": model, "reasoning": {"effort": "high"}, "store": False,
                   "input": input_items, "tools": tool_defs, "max_output_tokens": MAX_OUTPUT_TOKENS,
                   "text": {"format": {"type": "json_schema", "name": "fieldfactor_pilot_draft",
                                       "strict": True, "schema": draft_schema()}}}
        reservations.append(ledger.reserve(model, request, MAX_OUTPUT_TOKENS))
        response = client.responses.create(**request)
        last_model = response.model
        usage.append(response.usage.model_dump(exclude_none=True) if response.usage else None)
        if response.status != "completed":
            return {"status": "PARTIAL", "reason": f"model status {response.status}",
                    "provider": "openai", "model": last_model, "usage": usage,
                    "usd_reserved": sum(reservations), "tool_trace": tools.trace}
        input_items.extend(item.model_dump(exclude_none=True) for item in response.output)
        calls = [item for item in response.output if item.type == "function_call"]
        if calls:
            if calls_seen + len(calls) > MAX_TOOL_CALLS:
                return {"status": "PARTIAL", "reason": "tool-call limit", "provider": "openai",
                        "model": last_model, "usage": usage, "usd_reserved": sum(reservations), "tool_trace": tools.trace}
            for call in calls:
                result = tools.call(call.name, json.loads(call.arguments))
                input_items.append({"type": "function_call_output", "call_id": call.call_id,
                                    "output": canonical(result)})
                calls_seen += 1
            continue
        if not response.output_text:
            return {"status": "PARTIAL", "reason": "no structured final answer", "provider": "openai",
                    "model": last_model, "usage": usage, "usd_reserved": sum(reservations), "tool_trace": tools.trace}
        result = validate_draft(json.loads(response.output_text), tools)
        result.update({"provider": "openai", "api_status": "RUN", "model_requested": model,
                       "model_returned": last_model, "sdk_version": openai.__version__,
                       "reasoning_effort": "high", "store": False, "usage": usage,
                       "usd_reserved": sum(reservations), "turns": turn + 1})
        return result
    return {"status": "PARTIAL", "reason": "turn limit", "provider": "openai",
            "model": last_model, "usage": usage, "usd_reserved": sum(reservations), "tool_trace": tools.trace}
