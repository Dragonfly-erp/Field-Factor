# -*- coding: utf-8 -*-
"""Static guard for Screen 03 client-language boundaries."""
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = (ROOT / "app" / "web" / "звіт-03.js").read_text(encoding="utf-8")


def test_machine_states_have_client_language():
    for state in (
        "EMPIRICAL_LOCAL_PEER_FRONTIER",
        "PROVISIONAL",
        "NOT_COMPUTED_VALUE_ABSENT",
        "RETROSPECTIVE_HYPOTHESIS_REQUIRES_TEMPORAL_ASSUMPTION",
    ):
        assert f"{state}:" in SOURCE
    assert "const clientString = text =>" in SOURCE
    assert "technicalClientValue(value)" in SOURCE


def test_client_templates_do_not_expose_internal_identifiers():
    assert "${esc(selected.action_id)}" not in SOURCE
    assert "farm-scoped canonical таблиця" not in SOURCE
    assert "API Screen 03 · ${esc(api.payload" not in SOURCE
    assert "apiText(effects[0])" not in SOURCE
    assert "reference / price / model gates" not in SOURCE


def test_historical_and_future_values_stay_separate():
    assert "Діагностичний внесок і строга історична атрибуція не змішуються." in SOURCE
    assert "Сценарії не сумуються й не є історичною втратою" in SOURCE
    assert "Валова умовна можливість:" in SOURCE


if __name__ == "__main__":
    test_machine_states_have_client_language()
    test_client_templates_do_not_expose_internal_identifiers()
    test_historical_and_future_values_stay_separate()
    print("PASS: Screen 03 client language guard")
