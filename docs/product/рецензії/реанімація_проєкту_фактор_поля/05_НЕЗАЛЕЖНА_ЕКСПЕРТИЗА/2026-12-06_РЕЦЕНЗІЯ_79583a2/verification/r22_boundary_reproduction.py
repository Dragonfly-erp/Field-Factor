#!/usr/bin/env python3
"""Independent recheck on 79583a2; adapted from the 12b586b reproduction.

Executes the real canonical scenario producer and planning wrapper. Only the
planning function at the final call boundary is replaced by a recording spy;
this does not claim to execute a real farm's program construction or SQLite DB.
The canonical fixture is the repository's own focused-test fixture, with the
same R8-to-R22 adjustment that the repository's R22 test makes.
"""
from __future__ import annotations

import copy
import hashlib
import json
import pathlib
import sys
from unittest.mock import patch

REPO = pathlib.Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else pathlib.Path(__file__).resolve().parents[1] / "repo"
sys.path.insert(0, str(REPO))
from app.core.аналітика_поля import вхід_солверів as bridge
from app.core import планування_атлас as planning
from перевірки.test_r13_споживання_захисту import вхід


def main():
    _, season, findings, _ = вхід()
    action = findings[0]
    action["твердження"]["код"] = "дія.Р22"
    insight = {"ключ": "synthetic", "правило": "Р22", "напрям_солвера": "захист",
               "стан": "спрацювало", "поле": "поле", "сезон": season,
               "finding_id": action["id"], "revision": action["revision"]}
    result = {"господарство": "тест", "сезон": season,
              "поля": {"поле": {"інсайти": [insight]}}}
    scenario, = bridge.сценарії_поля(result, "поле", висновки=findings)

    wrong_group = copy.deepcopy(scenario)
    wrong_group["умови"]["толерантність_цілі"][0]["група"] = "HRAC 1"
    wrong_species_and_group = copy.deepcopy(wrong_group)
    wrong_species_and_group["умови"]["толерантність_цілі"][0]["лат"] = "Avena fatua"
    wrong_revision = copy.deepcopy(scenario)
    for part in [wrong_revision["інсайт"], *wrong_revision["умови"]["толерантність_цілі"]]:
        part["revision"] = "e" * 64
    legacy = copy.deepcopy(scenario)
    legacy["інсайт"].pop("область")
    for part in [legacy["інсайт"], *legacy["умови"]["толерантність_цілі"]]:
        part.pop("finding_id")
        part.pop("revision")

    wrong_basis = copy.deepcopy(scenario)
    wrong_basis["підстава"] = "Підтверджена резистентність популяції бур’янів цього поля до HRAC 2"
    cases = {}
    for name, selected, supplied_findings in [
        ("canonical_baseline", [scenario], findings),
        ("same_reference_changed_basis", [wrong_basis], findings),
        ("same_reference_changed_group", [wrong_group], findings),
        ("same_reference_changed_species_and_group", [wrong_species_and_group], findings),
        ("wrong_revision_negative_control", [wrong_revision], findings),
        ("addressed_scenario_without_canonical_bundle", [scenario], None),
        ("legacy_scenario_with_canonical_bundle", [legacy], findings),
        ("legacy_scenario_without_canonical_bundle", [legacy], None),
        ("removed_scenario_ablation", [], findings),
    ]:
        before = copy.deepcopy(selected)
        with patch.object(planning, "програми_поля", return_value={}) as sink:
            output = bridge.програми_сценарію(
                ".", "тест", season + 1, "поле", "Пшениця озима",
                selected, висновки=supplied_findings)
        assert sink.call_count == 1
        assert selected == before
        cases[name] = {"conditions_forwarded": sink.call_args.kwargs["умови"],
                       "scenario_metadata_in_output": bool(output.get("сценарій")),
                       "scenario_basis_in_output": [row.get("підстава") for row in output.get("сценарій", [])],
                       "input_unchanged": True}

    assert cases["same_reference_changed_group"]["conditions_forwarded"] is None
    assert cases["same_reference_changed_species_and_group"]["conditions_forwarded"] is None
    for key in ("wrong_revision_negative_control", "addressed_scenario_without_canonical_bundle", "removed_scenario_ablation"):
        assert cases[key]["conditions_forwarded"] is None
    assert cases["legacy_scenario_with_canonical_bundle"]["conditions_forwarded"]

    module_file = REPO / "app/core/аналітика_поля/вхід_солверів.py"
    raw = module_file.read_bytes()
    out = {"source_commit": "79583a2bd1e936babc1a4402554a686b9c374b68",
           "bridge_git_blob_sha": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest(),
           "executed_real_functions": ["сценарії_поля", "_у_плані", "програми_сценарію"],
           "spy_boundary": "планування_атлас.програми_поля",
           "cases": cases,
           "scope": "Synthetic input-contract reproduction. Current producer generates the correct Brassica napus / HRAC 2 condition. The changed payload is deliberately introduced after generation. No real-field treatment change or private-data regression is claimed. Legacy compatibility is intentionally supported by the repository test."}
    target = pathlib.Path(__file__).with_suffix(".json")
    target.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"cases": len(cases), "source_commit": out["source_commit"],
                      "bridge_git_blob_sha": out["bridge_git_blob_sha"],
                      "same_reference_changed_payload_forwarded": False,
                      "wrong_revision_blocked": True, "removal_has_no_conditions": True,
                      "output": str(target)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
