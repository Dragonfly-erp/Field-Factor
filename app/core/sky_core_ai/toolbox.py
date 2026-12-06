"""Read-only, in-memory tools for the SKY CORE AI pilot.

No tool accepts paths, SQL, Python, field IDs, credentials or arbitrary code.
The first implementation accepts only a bounded, explicitly prepared case.
Live modules with import-time reads/writes are not called by this adapter.
"""

from __future__ import annotations

import hashlib
import json
import re
import statistics
from dataclasses import dataclass
from datetime import date


TOOL_NAMES = (
    "get_field_profile", "get_history", "get_weather_context",
    "compare_field_seasons", "list_applicable_methods",
    "get_existing_findings", "get_decision_links",
)


def canonical(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


@dataclass(frozen=True)
class PilotCase:
    case_id: str
    kind: str
    crop: str
    history: tuple[dict, ...]
    weather: tuple[dict, ...] = ()
    findings: tuple[dict, ...] = ()
    decision_links: tuple[dict, ...] = ()

    @classmethod
    def from_dict(cls, value: dict) -> "PilotCase":
        allowed = {"case_id", "kind", "crop", "history", "weather", "findings", "decision_links"}
        if not isinstance(value, dict) or set(value) != allowed:
            raise ValueError("case must use the pilot whitelist exactly")
        if value["kind"] not in ("synthetic", "pseudonymized_real"):
            raise ValueError("invalid case kind")
        if not isinstance(value["case_id"], str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", value["case_id"]):
            raise ValueError("case ID must be a bounded opaque ASCII token")
        if not isinstance(value["crop"], str) or len(value["crop"]) > 80:
            raise ValueError("invalid crop")
        for name, limit in (("history", 6), ("weather", 12), ("findings", 20), ("decision_links", 20)):
            if not isinstance(value[name], list) or len(value[name]) > limit or not all(isinstance(x, dict) for x in value[name]):
                raise ValueError(f"invalid {name} records")
        for row in value["history"]:
            if set(row) != {"year", "crop", "sowing_date", "date_quality", "predecessor", "yield_t_ha", "source_ref"}:
                raise ValueError("history row has unapproved fields")
            if type(row["year"]) is not int or not 1900 <= row["year"] <= 2100:
                raise ValueError("invalid year")
            if row["date_quality"] not in ("exact", "approximate", "missing"):
                raise ValueError("invalid date quality")
            if row["sowing_date"] is not None and not isinstance(row["sowing_date"], str):
                raise ValueError("invalid sowing date")
            if row["sowing_date"] is not None:
                try:
                    date.fromisoformat(row["sowing_date"])
                except ValueError as exc:
                    raise ValueError("sowing date must be ISO calendar date") from exc
            if (row["date_quality"] == "missing") != (row["sowing_date"] is None):
                raise ValueError("date quality contradicts recorded date")
            if row["yield_t_ha"] is not None and (type(row["yield_t_ha"]) not in (int, float) or row["yield_t_ha"] < 0):
                raise ValueError("invalid yield")
            if not isinstance(row["source_ref"], str) or not re.fullmatch(r"[A-Za-z0-9:_-]{1,100}", row["source_ref"]):
                raise ValueError("invalid source reference")
            if not all(isinstance(row[k], str) and len(row[k]) <= 80 for k in ("crop", "predecessor")):
                raise ValueError("invalid history labels")
        for row in value["weather"]:
            if set(row) != {"year", "phase", "precip_mm", "et0_mm", "source_ref"}:
                raise ValueError("weather row has unapproved fields")
            if type(row["year"]) is not int or not 1900 <= row["year"] <= 2100:
                raise ValueError("invalid weather year")
            if not isinstance(row["phase"], str) or len(row["phase"]) > 80:
                raise ValueError("invalid weather phase")
            for metric in ("precip_mm", "et0_mm"):
                number = row[metric]
                if number is not None and (type(number) not in (int, float) or number < 0):
                    raise ValueError("invalid weather measure")
            if not isinstance(row["source_ref"], str) or not re.fullmatch(r"[A-Za-z0-9:_-]{1,100}", row["source_ref"]):
                raise ValueError("invalid weather source reference")
        for row in value["findings"]:
            if set(row) != {"finding_ref", "kind", "status", "summary"}:
                raise ValueError("finding row has unapproved fields")
            if not isinstance(row["finding_ref"], str) or not re.fullmatch(r"[A-Za-z0-9:_-]{1,100}", row["finding_ref"]):
                raise ValueError("invalid finding reference")
            if not all(isinstance(row[k], str) and len(row[k]) <= 300 for k in ("kind", "status", "summary")):
                raise ValueError("invalid finding text")
        for row in value["decision_links"]:
            if set(row) != {"direction", "role", "source_ref"}:
                raise ValueError("decision row has unapproved fields")
            if not all(isinstance(row[k], str) and len(row[k]) <= 160 for k in ("direction", "role")):
                raise ValueError("invalid decision link")
            if not isinstance(row["source_ref"], str) or not re.fullmatch(r"[A-Za-z0-9:_-]{1,100}", row["source_ref"]):
                raise ValueError("invalid decision source reference")
        canonical(value)  # rejects NaN/Infinity before a model sees the case
        return cls(value["case_id"], value["kind"], value["crop"], tuple(value["history"]),
                   tuple(value["weather"]), tuple(value["findings"]), tuple(value["decision_links"]))


def tool_specs() -> list[dict]:
    return [{"type": "function", "name": name,
             "description": "Read a bounded pilot case; no write or external access. " + name,
             "parameters": {"type": "object", "properties": {}, "required": [], "additionalProperties": False},
             "strict": True} for name in TOOL_NAMES]


class Toolbox:
    def __init__(self, case: PilotCase):
        self.case = case
        self.trace: list[dict] = []

    def call(self, name: str, arguments: dict) -> dict:
        if name not in TOOL_NAMES or arguments != {}:
            raise ValueError("tool name/arguments outside pilot allowlist")
        case = self.case
        if name == "get_field_profile":
            value = {"crop": case.crop, "seasons": len(case.history), "coverage":
                     {"sowing_dates": sum(r["sowing_date"] is not None for r in case.history),
                      "yields": sum(r["yield_t_ha"] is not None for r in case.history)}}
            status = "EVALUATED"
        elif name == "get_history":
            value, status = list(case.history), "EVALUATED" if case.history else "MISSING"
        elif name == "get_weather_context":
            value, status = list(case.weather), "EVALUATED" if case.weather else "MISSING"
        elif name == "compare_field_seasons":
            values = [r["yield_t_ha"] for r in case.history if r["crop"] == case.crop and r["yield_t_ha"] is not None]
            value = {"crop": case.crop, "n": len(values), "median_t_ha": statistics.median(values) if values else None,
                     "comparison": "own seasons only; descriptive, not a sowing-date effect"}
            status = "EVALUATED" if values else "MISSING"
        elif name == "list_applicable_methods":
            value = [
                {"method": "compare_field_seasons", "status": "EVALUATED", "scope": "descriptive own-season median"},
                {"method": "sowing_weather", "status": "EXISTING_NOT_CONNECTED", "scope": "descriptive date × weather; existing сівба_погода.py"},
                {"method": "validated_local_sowing_window", "status": "NOT_IMPLEMENTED", "scope": "no approved local window"},
                {"method": "sowing_causal_yield_effect", "status": "NOT_IMPLEMENTED", "scope": "no matched causal contrast"},
            ]
            status = "EVALUATED"
        elif name == "get_existing_findings":
            value, status = list(case.findings), "EVALUATED" if case.findings else "MISSING"
        else:
            value, status = list(case.decision_links), "EVALUATED" if case.decision_links else "MISSING"
        envelope = {"status": status, "case_id": case.case_id, "value": value,
                    "source_refs": sorted({r.get("source_ref") for r in case.history if r.get("source_ref")})
                    if name in ("get_history", "compare_field_seasons") else [],
                    "method": name, "limitations": "descriptive only; no causal or future treatment effect"}
        ref = "tool:" + name + ":" + hashlib.sha256(canonical(envelope).encode("utf-8")).hexdigest()[:16]
        envelope["evidence_ref"] = ref
        self.trace.append({"name": name, "arguments": {}, "result": envelope})
        return envelope

    @property
    def valid_refs(self) -> set[str]:
        return {x["result"]["evidence_ref"] for x in self.trace}
