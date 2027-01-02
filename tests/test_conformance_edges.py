# =============================================================================
# URTC-COMMON - tests/test_conformance_edges.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The synthetic examples of the vectors (a different byte in every place, every field at its largest) and the clear-error order in the fault sweep."""
from __future__ import annotations

import json

import make_conformance
from urtc_common import fault_sweep, safety_policy


def test_every_layout_with_examples_has_the_largest_and_the_different_bytes_cases(spec, vectors):
    names = [entry["name"] for entry in vectors["frames_encode"]]
    with_examples = [lay for m in spec["messages"] for lay in m["layouts"] if lay.get("examples") and lay["fields"]]
    assert len(with_examples) > 50
    assert sum(name.endswith(": largest values") for name in names) >= len(with_examples)
    assert sum(name.endswith(": different bytes") for name in names) >= len(with_examples)


def test_the_largest_case_carries_the_maximum_of_the_specification(spec, vectors):
    message = next(m for m in spec["messages"] if int(m["id"], 16) == 0x130)
    field = message["layouts"][0]["fields"][0]
    entry = next(e for e in vectors["frames_encode"] if e["message"] == message["name"] and e["name"].endswith(": largest values"))
    assert entry["fields"][field["name"]] == field["range"][1]


def test_the_two_bytes_of_the_error_counters_differ(vectors):
    entry = next(e for e in vectors["frames_encode"] if e["layout"] == "error_counters_response" and e["name"].endswith(": different bytes"))
    assert entry["fields"]["tec"] != entry["fields"]["rec"]


def test_a_swap_of_two_neighbouring_fields_is_noticed(spec):
    moved = json.loads(json.dumps(spec))
    layout = next(m for m in moved["messages"] if int(m["id"], 16) == 2044)["layouts"][-1]
    layout["fields"][0]["name"], layout["fields"][1]["name"] = layout["fields"][1]["name"], layout["fields"][0]["name"]
    layout["examples"] = [{"name": "equal", "fields": {"tec": 0, "rec": 0}}]
    enums = {e["name"]: e for e in spec["enums"]}
    case = make_conformance.edge_examples(layout, enums)[0]
    assert case["fields"]["tec"] != case["fields"]["rec"]


def test_the_sweep_sends_the_clear_order_and_the_real_rule_holds():
    result = fault_sweep.run_scenario(fault_sweep.bs.from_dict({"format": fault_sweep.bs.FORMAT, "name": "none", "seed": 0, "faults": []}))
    assert result.ok


def test_the_sweep_catches_a_clear_order_that_ignores_the_stop():
    def careless(feature_on, latched, reason, temperature, off, stop_latched=False):
        return safety_policy.clear_error_decision(feature_on, latched, reason, temperature, off)

    result = fault_sweep.run_scenario(fault_sweep.bs.from_dict({"format": fault_sweep.bs.FORMAT, "name": "none", "seed": 0, "faults": []}),
                                      clear_decision=careless)
    assert "stop_cleared" in [rule for rule, _ in result.violations]
