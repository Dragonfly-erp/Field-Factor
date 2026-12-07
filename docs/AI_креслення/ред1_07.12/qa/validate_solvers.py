#!/usr/bin/env python3
"""Перевіряє адреси, типізовані значення, підстави і виклики на синтетичних даних."""
from copy import deepcopy
from datetime import date
from pathlib import Path
import json

from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1]


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def require(test, reason):
    if not test:
        raise ValueError(reason)


def unique(records, key):
    pairs = {r[key]: r for r in records}
    require(len(pairs) == len(records), f"duplicate_{key}")
    return pairs


def evidence_refs(value):
    if isinstance(value, list):
        for item in value:
            yield from evidence_refs(item)
    elif isinstance(value, dict):
        if "evidence_ref" in value:
            yield value["evidence_ref"], value
        for child in value.values():
            yield from evidence_refs(child)


def value(fields, name):
    return fields[name]["value"]


class PacketChecks:
    def __init__(self, example):
        self.fixture = example["fixture_producer"]
        self.programs = {}
        self.evidence = {}
        data = load(ROOT / "contracts" / "solver_handoff.schema.json")
        Draft202012Validator.check_schema(data)
        self.shape = Draft202012Validator(data, format_checker=FormatChecker())
        for file in (ROOT / "examples").glob("*.program.json"):
            result = load(file)
            key = (result["result_id"], result["revision"])
            require(key not in self.programs, "duplicate_revision")
            self.programs[key] = result
            self.evidence[key] = unique(result["read_evidence"], "evidence_id")
        self.fixture_key = (self.fixture["result_id"], self.fixture["revision"])
        require(self.fixture_key not in self.programs, "fixture_id_collision")
        self.programs[self.fixture_key] = self.fixture
        self.evidence[self.fixture_key] = unique(example["fixture_source"]["facts"], "evidence_id")

    def verify(self, p):
        err = next(self.shape.iter_errors(p), None)
        require(err is None, f"schema: {err.message}" if err else "")
        key = (p["producer_result_id"], p["producer_revision"])
        require(key in self.programs, "producer_revision_unknown")
        producer = self.programs[key]
        scope = p["scope"]
        src = producer["scope"]
        require(scope["farm_id"] == src["farm_id"], "foreign_farm")
        require(scope["field_id"] in src["field_ids"], "foreign_field")
        require(scope["season"] == src["season"], "wrong_season")
        if producer["moment"] == "planning":
            options = producer["payload"]["options"]
            require(p["scenario_id"] == producer["payload"]["scenario_id"], "foreign_scenario")
            require(any(o["option_id"] == p["option_id"] and scope["field_id"] in o["field_ids"] for o in options), "foreign_option")
        else:
            require(p["scenario_id"] is None and p["option_id"] is None, "unexpected_scenario")
        links = [h for h in producer["handoffs"] if p["packet_id"] in h.get("solver_packet_ids", [])]
        require(len(links) == 1 and links[0]["consumer"] == p["dispatch"]["consumer"], "misaddressed_packet")
        safe = set(links[0]["evidence_ids"])
        facts = self.evidence[key]
        fields = p["dispatch"]["fields"]
        for eid, holder in [(e, {}) for e in p["context_evidence_refs"]] + list(evidence_refs(p)):
            require(eid in safe and eid in facts, "unknown_or_unauthorized_evidence")
            fact = facts[eid]
            require(fact["farm_id"] == scope["farm_id"], "foreign_evidence_farm")
            require(not fact["field_ids"] or scope["field_id"] in fact["field_ids"], "foreign_evidence_field")
            if key == self.fixture_key and "value" in holder:
                require(holder["value"] == fact["value"] and holder.get("unit") == fact["unit"], "value_source_mismatch")
        if key == self.fixture_key:
            for field_key, cell in fields.items():
                if cell["state"] in ("known", "estimated"):
                    expected = f'{p["dispatch"]["passport"]}-{field_key}'
                    require(facts[cell["evidence_ref"]]["semantic_key"] == expected, "wrong_input_meaning")
        missing = {name for name, cell in fields.items() if cell["state"] == "unknown"}
        for op in p["operations"]:
            missing.update(f'operations.{op["physical_operation_id"]}.{k}' for k, cell in op.items()
                           if isinstance(cell, dict) and cell.get("state") == "unknown")
        readiness = p["readiness"]
        if missing:
            require(readiness["state"] == "insufficient", "missing_required_input")
            require(set(readiness["missing_arguments"]) == missing, "incomplete_missing_list")
            return "blocked", sorted(missing)
        require(readiness["state"] != "insufficient", "insufficient_without_missing_input")
        self.domain_checks(p, fields)
        if readiness["state"] == "conditional":
            return "conditional", [g["input_key"] for g in readiness["guards"]]
        return "ready", []

    def domain_checks(self, p, fields):
        passport = p["dispatch"]["passport"]
        ops = p["operations"]
        unique(ops, "physical_operation_id")
        if passport in ("P03", "P05", "P06", "P07"):
            start = date.fromisoformat(value(fields, "window_start"))
            end = date.fromisoformat(value(fields, "window_end"))
            require(start <= end, "inverted_window")
            for op in ops:
                require(value(op, "window_start") >= start.isoformat() and value(op, "window_end") <= end.isoformat(), "operation_outside_window")
        for op in ops:
            require(value(op, "window_start") <= value(op, "window_end"), "inverted_operation")
            require(value(op, "area") > 0, "invalid_operation_area")
            if "area" in fields:
                require(value(op, "area") <= value(fields, "area"), "wrong_operation_area")
        if passport == "P02":
            if value(fields, "structure_mode") == "fixed":
                require(fields["target_share"]["state"] != "not_applicable", "fixed_structure_needs_share")
            if fields["target_share"]["state"] != "not_applicable":
                require(value(fields, "target_share") <= 100, "invalid_crop_share")
        if passport == "P03":
            require(value(fields, "sowing_rate") > 0, "empty_seed_rate")
        if passport == "P04":
            require(value(fields, "manual_yield_target") > 0, "missing_plan_target")
        if passport == "P05":
            trigger = value(fields, "trigger_type") if "trigger_type" in fields else "field_confirmation"
            if value(fields, "budget_class") == "conditional_reserve":
                require(p["readiness"]["state"] == "conditional" and trigger != "none", "reserve_without_trigger")
            else:
                require(value(fields, "reserve_amount") == 0, "base_line_has_conditional_reserve")
        if passport == "P06":
            if value(fields, "system") == "no_till":
                require(not ops, "no_till_with_pass")
            else:
                require(fields["implement"]["state"] != "not_applicable" and fields["working_depth"]["state"] != "not_applicable", "tillage_input_not_applicable")
        if passport == "P07":
            require(value(fields, "field_release") >= value(fields, "window_end"), "release_before_harvest_finishes")
            require(value(fields, "grain_moisture") <= 100 and value(fields, "target_moisture") <= 100, "invalid_moisture")
            if p["readiness"]["state"] == "ready":
                require(value(fields, "capacity") * value(fields, "available_hours") >= value(fields, "area"), "harvest_resource_shortage")
                require(value(fields, "booking_state") == "held", "unconfirmed_booking")


def operation_index(packets):
    index = {}
    for p in packets:
        if p["readiness"]["state"] == "insufficient":
            continue
        for op in p["operations"]:
            key = (p["scope"]["farm_id"], p["scenario_id"], p["option_id"], p["scope"]["season"], p["scope"]["field_id"], op["physical_operation_id"])
            if key in index:
                require(index[key] == op, "conflicting_shared_operation")
            index[key] = op
    return index


def rejected(action, reason):
    try:
        action()
    except ValueError as error:
        require(reason in str(error), f"wrong_failure_{reason}:{error}")
    else:
        raise ValueError(f"expected_rejection_{reason}")


def run():
    sample = load(ROOT / "examples" / "solver_handoffs.json")
    checks = PacketChecks(sample)
    packets = unique(sample["packets"], "packet_id")
    states = {k: checks.verify(p) for k, p in packets.items()}
    for producer in checks.programs.values():
        for handoff in producer["handoffs"]:
            for pid in handoff.get("solver_packet_ids", []):
                require(pid in packets and packets[pid]["producer_result_id"] == producer["result_id"]
                        and packets[pid]["producer_revision"] == producer["revision"], "dangling_packet")
    require(set(p["dispatch"]["passport"] for p in packets.values()) == {f"P0{i}" for i in range(2,8)}, "missing_solver")
    require(states["SP-AN-NUT"][0] == "blocked", "partial_result_was_executed")
    require("swat_version" in states["SP-AN-NUT"][1], "swat_gap_not_reported")
    require(states["SP-FX-P05"] == ("conditional", ["verified_observation"]), "protection_gate_lost")
    index = operation_index(packets.values())
    shared = [op for key, op in index.items() if key[-1] == "FX-pass-incorp"]
    require(len(shared) == 1 and set(shared[0]["purposes"]) == {"incorporate_lime", "seedbed"}, "shared_pass_counted_twice")

    rotation = packets["SP-FX-P02"]["dispatch"]["fields"]
    seed = packets["SP-FX-P03"]["dispatch"]["fields"]
    nutrition = packets["SP-FX-P04"]["dispatch"]["fields"]
    tillage = packets["SP-FX-P06"]["dispatch"]["fields"]
    harvest = packets["SP-FX-P07"]["dispatch"]["fields"]
    require(value(rotation, "crop") == value(seed, "crop") == value(harvest, "crop"), "crop_context_changed")
    require(value(seed, "sowing_rate") * value(seed, "area") == 3000000, "wrong_seed_quantity")
    require(value(nutrition, "physical_material_rate") * value(nutrition, "area") == 8000, "material_quantity_lost")
    require(value(nutrition, "incorporation_depth") == value(tillage, "working_depth"), "depth_conflict")
    require(value(harvest, "field_release") == "2027-08-16", "wrong_release_for_rotation")

    bad = deepcopy(packets["SP-FX-P02"])
    bad["scope"]["field_id"] = "other-field"
    rejected(lambda: checks.verify(bad), "foreign_field")
    bad = deepcopy(packets["SP-FX-P03"])
    bad["dispatch"]["fields"]["sowing_rate"]["unit"] = "kg/ha"
    rejected(lambda: checks.verify(bad), "schema")
    bad = deepcopy(packets["SP-AN-NUT"])
    bad["readiness"] = {"state":"ready"}
    rejected(lambda: checks.verify(bad), "missing_required_input")
    bad = deepcopy(packets["SP-FX-P05"])
    bad["readiness"] = {"state":"ready"}
    rejected(lambda: checks.verify(bad), "reserve_without_trigger")
    bad = deepcopy(packets["SP-FX-P03"])
    bad["option_id"] = "wrong-option"
    rejected(lambda: checks.verify(bad), "foreign_option")
    bad = deepcopy(packets["SP-FX-P06"])
    bad["operations"][0]["area"]["value"] = 7
    rejected(lambda: operation_index([packets["SP-FX-P04"], bad]), "conflicting_shared_operation")
    bad = deepcopy(packets["SP-FX-P05"])
    bad["dispatch"]["fields"]["product_rate"]["value"] = 1
    rejected(lambda: checks.verify(bad), "value_source_mismatch")
    print("PASS · 7 packets · 6 solvers · 1 main example link · 7 rejection cases · 1 shared physical pass")


if __name__ == "__main__":
    run()
