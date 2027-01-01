# =============================================================================
# URTC-COMMON - what the documents and notes state against what the data says
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Sentences and numbers written by hand that must follow the specification.

Each test pins one statement that a reader takes as fact: a count a document quotes, the length of a note, the limit the catalogue
offers for a pulse, or a status sentence of a README. A change of the data without its sentence (or the reverse) fails here.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _json(name: str):
    return json.loads((ROOT / "spec" / name).read_text(encoding="utf-8"))


def _text(name: str) -> str:
    return (ROOT / name).read_text(encoding="utf-8")


def _by_id() -> dict:
    return {m["id"]: m for m in _json("can_protocol.json")["messages"]}


def test_the_catalogue_offers_the_pulse_lengths_the_frames_carry():
    constants = {c["name"]: c["value"] for c in _json("can_protocol.json")["constants"]}
    tools = {t["name"]: t for t in _json("tools.json")["tools"]}
    assert tools["SPOT_WELDER"]["limits"]["max"] == constants["WELD_PULSE_MAX_MS"]
    assert tools["PASTE_JETTING"]["limits"]["max"] == constants["PASTE_PULSE_MAX_MS"]


def test_the_counts_the_contracts_quote_are_those_of_the_specification():
    spec = _json("can_protocol.json")
    contracts = _text("docs/CONTRACTS.md")
    words = {4: "four", 5: "five", 6: "six"}
    assert f"| {len(spec['messages'])} identifiers:" in contracts
    assert f"The {words[len(spec['magic_payloads'])]} 4-byte values" in contracts
    firmware = sum(1 for m in spec["messages"] if m["implemented_by"]["firmware"])
    assert f"| Firmware | {firmware} |" in contracts
    assert f"rose to {spec['protocol_version']}" in contracts or f"which is {spec['protocol_version']} today" in contracts


def test_the_notes_of_the_specification_say_what_the_firmware_does():
    by_id = _by_id()
    assert by_id["0x7EA"]["implemented_by"]["firmware"] and by_id["0x7EB"]["implemented_by"]["firmware"]
    assert any("allow-list" in note for note in by_id["0x220"]["notes"])
    assert not any("no host implements it" in note for note in by_id["0x1A8"]["notes"])
    registers = [entry["name"] for bank in _json("can_protocol.json")["registers"].values() for entry in bank["entries"]]
    assert "ADS_STATUS" in registers


def test_the_note_of_the_rack_reason_follows_its_highest_value():
    spec = _json("can_protocol.json")
    notes = [note for frame in spec["rack"]["frames"] for variant in frame.get("variants", [frame]) for note in variant.get("notes", [])]
    assert any("a reason above 9 is a malformed frame" in note for note in notes)
    assert not any("a reason above 8" in note for note in notes)


def test_the_readme_files_do_not_deny_the_bench_or_the_bootloader():
    stale = ("no populated URTC board exists", "no board runs it")
    for path in ROOT.glob("README*.md"):
        text = path.read_text(encoding="utf-8")
        assert not [phrase for phrase in stale if phrase in text], path.name


def test_a_section_of_vectors_that_is_empty_does_not_pass():
    from urtc_common import conformance

    vectors = conformance.load()
    assert conformance.check_all(vectors) == []
    for section in conformance.CHECKS:
        assert any(section in problem for problem in conformance.check_all({**vectors, section: []})), section


def test_the_hand_written_timeouts_are_compared_and_not_replaced(monkeypatch):
    import make_estop_vectors

    assert make_estop_vectors.expected_timeouts() == []
    monkeypatch.setattr(make_estop_vectors, "TIMEOUT_MASTER_CASES", [(100, 0, 99, 0)])
    assert make_estop_vectors.expected_timeouts()


def test_the_head_takes_the_same_highest_nozzle_temperature_as_the_rack():
    from urtc_common import rack_sim

    constants = {c["name"]: c["value"] for c in _json("can_protocol.json")["constants"]}
    tools = {t["name"]: t for t in _json("tools.json")["tools"]}
    ceiling = rack_sim.MAX_PREHEAT_C[10]
    assert constants["NOZZLE_SETPOINT_MAX_C"] == ceiling == 310
    assert tools["PRINTER_3D"]["limits"]["max"] == ceiling
    ranges = [f["range"] for lay in _by_id()["0x170"]["layouts"] for f in lay["fields"] if f["name"] == "nozzle_setpoint_c"]
    assert ranges == [[0, ceiling], [0, ceiling]]
