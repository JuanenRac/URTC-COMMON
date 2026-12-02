# =============================================================================
# URTC-COMMON - tests/test_conformance_catches_wrong_vectors.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""A conformance check that never fails is worth nothing: every section of the shared vectors is broken on purpose, one way at a time, and the check of that section
(and only that one) must name it. Also the loader and the missing-section report."""
from __future__ import annotations

import copy
import json

import pytest

from urtc_common import conformance, protocol


@pytest.fixture(scope="module")
def vectors() -> dict:
    return conformance.load()


def first(vectors: dict, section: str, test) -> int:
    return next(index for index, entry in enumerate(vectors[section]) if test(entry))


def broken(vectors: dict, section: str, index: int, change) -> dict:
    copied = copy.deepcopy(vectors)
    change(copied[section][index])
    return copied


def set_key(key, value):
    def change(entry):
        entry[key] = value
    return change


def test_the_untouched_vectors_pass_every_check_alone(vectors):
    for name, check in conformance.CHECKS.items():
        assert check(vectors) == [], name


def run_alone(vectors: dict, section: str) -> list[str]:
    return conformance.CHECKS[section](vectors)


def test_an_identifier_that_is_not_in_the_table_is_named(vectors):
    unknown = next(f"0x{value:03X}" for value in range(0x7FF, 0, -1) if value not in protocol.MESSAGES)
    found = run_alone(broken(vectors, "identifiers", 0, set_key("id", unknown)), "identifiers")
    assert found and found[0] == f"identifiers: {unknown} is not in the protocol table"


def test_a_wrong_name_or_a_wrong_count_of_all_identifiers_is_named(vectors):
    found = run_alone(broken(vectors, "identifiers_all", 0, set_key("name", "NO_SUCH_NAME")), "identifiers_all")
    assert any("CAN_ID_NO_SUCH_NAME is None" in line for line in found)
    found = run_alone(broken(vectors, "identifiers_all", 0, set_key("id", "0x7FF")), "identifiers_all")
    assert any("the vector says 0x7FF" in line for line in found)
    short = copy.deepcopy(vectors)
    short["identifiers_all"].pop()
    assert any("vectors for" in line for line in run_alone(short, "identifiers_all"))


def test_a_magic_payload_that_differs_unknown_or_missing_is_named(vectors):
    assert any("differs from the protocol" in line for line in run_alone(broken(vectors, "magic_payloads", 0, set_key("id", "0x001")), "magic_payloads"))
    assert any("differs from the protocol" in line for line in run_alone(broken(vectors, "magic_payloads", 0, set_key("name", "no_such_payload")), "magic_payloads"))
    short = copy.deepcopy(vectors)
    short["magic_payloads"].pop()
    assert "magic_payloads: the set of names differs from the protocol" in run_alone(short, "magic_payloads")


def test_a_wrong_slcan_line_and_a_frame_that_should_have_been_refused_are_named(vectors):
    assert any(line.startswith("slcan_encode: ") and "expected" in line for line in run_alone(broken(vectors, "slcan_encode", 0, set_key("line", "t0000")), "slcan_encode"))
    accepted = copy.deepcopy(vectors)
    accepted["slcan_encode_rejected"][0] = {"id": "0x100", "data": ""}
    assert any("slcan_encode_rejected: 0x100" in line and "was accepted" in line for line in run_alone(accepted, "slcan_encode"))


def test_a_wrong_decoded_frame_is_named_and_a_note_entry_is_skipped(vectors):
    wrong = broken(vectors, "slcan_decode", 0, lambda entry: entry["frame"].update({"data": "FFFFFF"}))
    assert any(line.startswith("slcan_decode: ") for line in run_alone(wrong, "slcan_decode"))
    skipped = broken(vectors, "slcan_decode", 0, lambda entry: (entry.update({"note": "readers may differ"}), entry["frame"].update({"data": "FFFFFF"})))
    assert run_alone(skipped, "slcan_decode") == []


def test_a_quick_state_answer_that_is_wrong_missing_or_unexpected_is_named(vectors):
    answered = first(vectors, "quick_state", lambda e: e["expect"] is not None)
    unanswered = first(vectors, "quick_state", lambda e: e["expect"] is None)
    assert any("got " in line for line in run_alone(broken(vectors, "quick_state", answered, lambda e: e["expect"].update({"tool_id": 99})), "quick_state"))
    assert any("expected no answer" in line for line in run_alone(broken(vectors, "quick_state", answered, set_key("expect", None)), "quick_state"))
    assert any("got None" in line for line in run_alone(broken(vectors, "quick_state", unanswered, set_key("expect", {"tool_id": 1})), "quick_state"))


def test_a_version_answer_that_is_wrong_missing_or_unexpected_is_named(vectors):
    answered = first(vectors, "version_query", lambda e: e["expect"] is not None)
    unanswered = first(vectors, "version_query", lambda e: e["expect"] is None)
    assert any("expected 999" in line for line in run_alone(broken(vectors, "version_query", answered, lambda e: e["expect"].update({"major": 999})), "version_query"))
    assert any("expected no answer" in line for line in run_alone(broken(vectors, "version_query", answered, set_key("expect", None)), "version_query"))
    assert any(": no answer" in line for line in run_alone(broken(vectors, "version_query", unanswered, set_key("expect", {"major": 1})), "version_query"))
    assert any("bootloader" in line for line in run_alone(broken(vectors, "version_query", answered, lambda e: e["expect"].update({"bootloader": [9, 9, 9]})), "version_query"))


def test_a_wrong_minor_field_and_a_wrong_version_order_are_named(vectors):
    assert any(line.startswith("minor_field: ") for line in run_alone(broken(vectors, "minor_field", 0, lambda e: e.update({"expect": e["expect"] + 1})), "minor_field"))
    assert any(line.startswith("version_order: ") for line in run_alone(broken(vectors, "version_order", 0, lambda e: e.update({"expect": e["expect"] + 5})), "version_order"))


def test_a_frame_that_does_not_encode_or_encodes_wrongly_is_named(vectors):
    raised = broken(vectors, "frames_encode", 0, lambda e: e["fields"].update({"event": 100000}))
    assert any(line.startswith("frames_encode: ") and "raised" in line for line in run_alone(raised, "frames_encode"))
    wrong = broken(vectors, "frames_encode", 0, lambda e: e["frame"].update({"id": "0x001"}))
    assert any("expected 0x001" in line for line in run_alone(wrong, "frames_encode"))


def test_a_frame_that_decodes_to_other_fields_or_belongs_to_another_layout_is_named(vectors):
    other = broken(vectors, "frames_decode", 0, lambda e: e["fields"].update({"event": 77}))
    assert any(line.startswith("frames_decode: ") and "got " in line for line in run_alone(other, "frames_decode"))
    foreign = broken(vectors, "frames_decode", 0, lambda e: e["frame"].update({"id": "0x001"}))
    assert any("the identifier does not belong to the layout" in line for line in run_alone(foreign, "frames_decode"))


def test_a_frame_that_should_have_been_refused_but_encodes_is_named(vectors):
    accepted = copy.deepcopy(vectors)
    accepted["frames_rejected"][0] = {"name": "now valid", "layout": vectors["frames_encode"][0]["layout"], "fields": vectors["frames_encode"][0]["fields"]}
    assert run_alone(accepted, "frames_rejected") == ["frames_rejected: now valid was accepted"]


def test_a_stream_that_yields_other_frames_is_named(vectors):
    found = run_alone(broken(vectors, "slcan_stream", 0, lambda e: e["frames"].pop()), "slcan_stream")
    assert found and found[0].startswith("slcan_stream: two frames in one chunk")


def test_a_missing_section_is_reported_once_and_the_others_still_run(vectors):
    partial = copy.deepcopy(vectors)
    del partial["quick_state"]
    del partial["frames_rejected"]
    found = conformance.check_all(partial)
    assert found == ["the vectors have no quick_state section", "the vectors have no frames_rejected section"]


def test_load_reads_any_path_and_check_all_loads_the_default_when_given_nothing(tmp_path, vectors):
    path = tmp_path / "copy.json"
    path.write_text(json.dumps(vectors), encoding="utf-8")
    assert conformance.load(path) == vectors
    assert conformance.load(str(path)) == vectors
    assert conformance.check_all() == []
    with pytest.raises(FileNotFoundError):
        conformance.load(tmp_path / "absent.json")
