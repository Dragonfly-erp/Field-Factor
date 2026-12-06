"""Pilot boundaries: full question coverage, read-only tools, spend stop."""

import json
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from app.core.sky_core_ai.pilot import BudgetExceeded, BudgetLedger, run_mock, run_openai_synthetic, synthetic_case
from app.core.sky_core_ai.questions import SOWING_QUESTIONS, validate_coverage
from app.core.sky_core_ai.toolbox import PilotCase, Toolbox


class SkyAIPilotTests(unittest.TestCase):
    def test_mock_covers_all_questions_without_api_or_activation(self):
        result = run_mock()
        self.assertEqual(result["status"], "EXPERIMENTAL_DRAFT")
        self.assertEqual(result["api_status"], "NOT_RUN")
        self.assertFalse(result["activated"])
        self.assertEqual(result["canonical_writes"], 0)
        self.assertEqual(len(result["draft"]["questions"]), 15)
        self.assertEqual(len(result["tool_trace"]), 7)

    def test_tool_allowlist_rejects_arguments_and_unknown_name(self):
        tools = Toolbox(synthetic_case())
        with self.assertRaises(ValueError):
            tools.call("read_file", {})
        with self.assertRaises(ValueError):
            tools.call("get_history", {"path": "private.sqlite"})
        self.assertEqual(tools.trace, [])

    def test_case_whitelist_rejects_nested_payloads(self):
        case = synthetic_case()
        value = {"case_id": case.case_id, "kind": case.kind, "crop": case.crop,
                 "history": list(case.history), "weather": [], "findings": [], "decision_links": []}
        value["weather"] = [{"year": 2023, "phase": "emergence", "precip_mm": {"file": "private.sqlite"},
                             "et0_mm": None, "source_ref": "synthetic:weather:2023"}]
        with self.assertRaises(ValueError):
            PilotCase.from_dict(value)
        value["weather"] = []
        value["findings"] = [{"finding_ref": "ref1", "kind": "note", "status": "open",
                              "summary": "x" * 301}]
        with self.assertRaises(ValueError):
            PilotCase.from_dict(value)

    def test_coverage_rejects_missing_and_invented_source(self):
        result = run_mock()
        rows = result["draft"]["questions"]
        refs = {x["result"]["evidence_ref"] for x in result["tool_trace"]}
        with self.assertRaises(ValueError):
            validate_coverage(rows[:-1], refs)
        altered = json.loads(json.dumps(rows))
        altered[0]["evidence_refs"] = ["invented:source"]
        with self.assertRaises(ValueError):
            validate_coverage(altered, refs)

    def test_budget_reserves_before_call_and_fails_closed(self):
        with tempfile.TemporaryDirectory() as raw:
            ledger = BudgetLedger(Path(raw) / "ledger.json", 0.2)
            request = {"input": "synthetic", "store": False}
            cost = ledger.reserve("gpt-6.2-astra", request, 1000)
            self.assertGreater(cost, 0)
            state = json.loads((Path(raw) / "ledger.json").read_text("utf8"))
            self.assertEqual(state["reserved_usd"], cost)
            with self.assertRaises(BudgetExceeded):
                BudgetLedger(Path(raw) / "ledger.json", 0.01).reserve("gpt-6.2-astra", request, 1000)
            with self.assertRaises(ValueError):
                ledger.reserve("unknown-model", request, 1000)

    def test_sdk_adapter_replays_tool_call_with_store_false(self):
        requests = []

        class Item:
            def __init__(self, **values):
                self.__dict__.update(values)

            def model_dump(self, exclude_none=True):
                return dict(self.__dict__)

        class FakeResponses:
            def create(self, **request):
                requests.append(request)
                if len(requests) == 1:
                    call = Item(type="function_call", name="get_history", arguments="{}", call_id="call_synthetic")
                    return SimpleNamespace(status="completed", model=request["model"], usage=None,
                                           output=[call], output_text="")
                tool_output = json.loads(request["input"][-1]["output"])
                rows = []
                for question in SOWING_QUESTIONS:
                    rows.append({"id": question.id,
                                 "status": "ANSWERED" if question.id == "sow.01" else "OPEN_NOT_IMPLEMENTED",
                                 "answer": "Synthetic history available." if question.id == "sow.01" else "",
                                 "evidence_refs": [tool_output["evidence_ref"]] if question.id == "sow.01" else [],
                                 "unknowns": [] if question.id == "sow.01" else ["No applicable method in this fixture."]})
                final = {"case_id": "synthetic_sowing_01", "questions": rows, "planning_note": "Synthetic draft."}
                return SimpleNamespace(status="completed", model=request["model"], usage=None,
                                       output=[Item(type="message")], output_text=json.dumps(final))

        fake = SimpleNamespace(OpenAI=lambda **kwargs: SimpleNamespace(responses=FakeResponses()),
                               __version__="synthetic-sdk")
        with tempfile.TemporaryDirectory() as raw, patch.dict(sys.modules, {"openai": fake}), \
             patch("app.core.sky_core_ai.secrets.get_api_key", return_value="synthetic-never-sent"):
            result = run_openai_synthetic(model="gpt-6.2-astra", cap_usd=10,
                                          ledger_path=Path(raw) / "budget.json")
            self.assertTrue((Path(raw) / "budget.json").is_file())
        self.assertEqual(result["status"], "EXPERIMENTAL_DRAFT")
        self.assertEqual(result["canonical_writes"], 0)
        self.assertEqual(len(requests), 2)
        self.assertTrue(all(r["store"] is False and r["reasoning"] == {"effort": "high"} for r in requests))
        self.assertTrue(any(isinstance(x, dict) and x.get("call_id") == "call_synthetic"
                            for x in requests[1]["input"]))
        self.assertTrue(all(t["strict"] for t in requests[0]["tools"]))


if __name__ == "__main__":
    unittest.main()
