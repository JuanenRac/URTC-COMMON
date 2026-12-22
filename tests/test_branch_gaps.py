# =============================================================================
# URTC-COMMON - tests/test_branch_gaps.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Branches and limits the other tests leave out: the optional and derived fields of the frame builder, the refusals of the
signature check, the length rules of the version command, the frame of the sensor and the numbers of a tool panel. Fast and deterministic."""
from __future__ import annotations

import math

import pytest

from urtc_common import protocol, rack_status, self_update as su, sensor_frame, tool_panel_model, version_compat


# ---- the frame builder and parser ------------------------------------------------------------------------------------------------------
def test_a_fixed_field_refuses_a_text_instead_of_bytes():
    with pytest.raises(TypeError, match="magic must be bytes"):
        protocol.encode("erase_fram", magic="E3A5E0FF")


def test_a_fixed_field_refuses_other_bytes():
    with pytest.raises(ValueError, match="must be"):
        protocol.encode("erase_fram", magic=b"\x00\x00\x00\x00")


def test_a_fixed_field_is_filled_in_when_left_out():
    assert protocol.encode("erase_fram")[1] == bytes.fromhex("E3A5E0FF")


def test_a_bytes_field_with_no_default_is_required():
    with pytest.raises(TypeError, match="missing field"):
        protocol.encode("blackbox_chunk")


def test_a_bytes_field_has_its_exact_length():
    with pytest.raises(ValueError, match="8 bytes"):
        protocol.encode("blackbox_chunk", data=b"1234567")


def test_the_derived_length_matches_or_is_refused():
    identifier, payload = protocol.encode("expansion_spi_req", data=b"\x01\x02\x03")
    assert payload == b"\x03\x01\x02\x03"
    with pytest.raises(ValueError, match="length of data"):
        protocol.encode("expansion_spi_req", data=b"\x01\x02\x03", count=2)
    assert protocol.encode("expansion_spi_req", data=b"\x01\x02\x03", count=3) == (identifier, payload)


def test_data_longer_than_its_count_can_say_is_refused():
    with pytest.raises(ValueError, match="outside 1..7"):
        protocol.encode("expansion_spi_req", data=bytes(8))


def test_a_payload_that_breaks_the_length_rule_is_refused(monkeypatch):
    monkeypatch.setitem(protocol.LAYOUTS, "gap_tight", {
        "id": 5, "role": "request", "dlc": {"exact": 3},
        "fields": [{"name": "a", "type": "u8", "offset": 0, "width": 1}, {"name": "b", "type": "u8", "offset": 1, "width": 1}]})
    with pytest.raises(ValueError, match="length rule"):
        protocol.encode("gap_tight", a=1, b=2)


def test_a_length_field_longer_than_the_data_is_not_read():
    assert protocol.decode("expansion_spi_req", bytes([5, 1, 2])) is None
    assert protocol.decode("expansion_spi_req", bytes([2, 1, 2, 9]))["data"] == b"\x01\x02"


def test_an_optional_integer_is_left_out_or_given():
    assert protocol.encode("status", status=1)[1] == b"\x01"
    assert protocol.encode("status", status=1, reason=None)[1] == b"\x01"
    assert protocol.encode("status", status=1, reason=7)[1] == b"\x01\x07"
    assert protocol.decode("status", b"\x01") == {"status": 1, "reason": None}


def test_an_integer_must_be_an_integer_and_inside_its_range():
    with pytest.raises(TypeError, match="integer"):
        protocol.encode("status", status=True)
    with pytest.raises(TypeError, match="integer"):
        protocol.encode("status", status=1.0)
    with pytest.raises(ValueError, match="does not fit"):
        protocol.encode("status", status=256)
    with pytest.raises(ValueError, match="does not fit"):
        protocol.encode("status", status=-1)


def test_an_unknown_field_is_refused():
    with pytest.raises(TypeError, match="unknown field"):
        protocol.encode("status", status=1, colour=3)


def _with_layouts(monkeypatch):
    monkeypatch.setitem(protocol.LAYOUTS, "gap_optional_bytes", {
        "id": 1, "role": "request", "dlc": {"min": 1, "max": 8},
        "fields": [{"name": "a", "type": "u8", "offset": 0, "width": 1},
                   {"name": "tail", "type": "bytes", "offset": 1, "length": 2, "optional": True}]})
    monkeypatch.setitem(protocol.LAYOUTS, "gap_after_omitted", {
        "id": 2, "role": "request", "dlc": {"min": 1, "max": 8},
        "fields": [{"name": "a", "type": "u8", "offset": 0, "width": 1},
                   {"name": "b", "type": "u8", "offset": 1, "width": 1, "optional": True},
                   {"name": "c", "type": "u8", "offset": 2, "width": 1},
                   {"name": "tail", "type": "bytes", "offset": 3, "length": 1}]})
    monkeypatch.setitem(protocol.LAYOUTS, "gap_bytes_after_omitted", {
        "id": 3, "role": "request", "dlc": {"min": 0, "max": 8},
        "fields": [{"name": "head", "type": "bytes", "offset": 0, "length": 1, "optional": True},
                   {"name": "tail", "type": "bytes", "offset": 1, "length": 1, "optional": True}]})
    monkeypatch.setitem(protocol.LAYOUTS, "gap_short_bytes", {
        "id": 4, "role": "request", "dlc": {"min": 1, "max": 8},
        "fields": [{"name": "a", "type": "u8", "offset": 0, "width": 1},
                   {"name": "tail", "type": "bytes", "offset": 1, "length": 3}]})


def test_an_optional_bytes_field_is_left_out_given_or_unread(monkeypatch):
    _with_layouts(monkeypatch)
    assert protocol.encode("gap_optional_bytes", a=5) == (1, b"\x05")
    assert protocol.encode("gap_optional_bytes", a=5, tail=b"\x01\x02") == (1, b"\x05\x01\x02")
    assert protocol.decode("gap_optional_bytes", b"\x05") == {"a": 5, "tail": None}
    assert protocol.decode("gap_optional_bytes", b"\x05\x01") == {"a": 5, "tail": None}
    assert protocol.decode("gap_optional_bytes", b"\x05\x01\x02") == {"a": 5, "tail": b"\x01\x02"}


def test_nothing_may_follow_an_omitted_optional_field(monkeypatch):
    _with_layouts(monkeypatch)
    with pytest.raises(ValueError, match="follows an omitted optional field"):
        protocol.encode("gap_after_omitted", a=1, c=2, tail=b"\x03")
    with pytest.raises(TypeError, match="missing field"):
        protocol.encode("gap_after_omitted", a=1, tail=b"\x03")
    with pytest.raises(ValueError, match="follows an omitted optional field"):
        protocol.encode("gap_bytes_after_omitted", tail=b"\x09")
    assert protocol.encode("gap_bytes_after_omitted") == (3, b"")


def test_a_required_bytes_field_that_the_payload_cannot_hold_is_not_read(monkeypatch):
    _with_layouts(monkeypatch)
    assert protocol.decode("gap_short_bytes", b"\x01\x02") is None
    assert protocol.decode("gap_short_bytes", b"\x01\x02\x03\x04") == {"a": 1, "tail": b"\x02\x03\x04"}


@pytest.mark.parametrize("rule, length, allowed", [
    ({"exact": 4}, 4, True), ({"exact": 4}, 3, False),
    ({"one_of": [2, 5]}, 5, True), ({"one_of": [2, 5]}, 3, False),
    ({"min": 2, "max": 3}, 3, True), ({"min": 2, "max": 3}, 4, False), ({"min": 2, "max": 3}, 1, False),
    ({}, 0, True), ({}, protocol.DLC_MAX, True), ({}, protocol.DLC_MAX + 1, False),
])
def test_every_kind_of_length_rule(rule, length, allowed):
    assert protocol.dlc_allows(rule, length) is allowed


def test_the_shortest_payload_each_rule_can_hold():
    assert protocol._dlc_floor({"exact": 4}) == 4
    assert protocol._dlc_floor({"one_of": [5, 2]}) == 2
    assert protocol._dlc_floor({"min": 3, "max": 8}) == 3
    assert protocol._dlc_floor({}) == 0


def test_a_strict_read_refuses_a_payload_the_length_rule_does_not_allow():
    assert protocol.decode("erase_fram", bytes.fromhex("E3A5E0FF") + b"\x00", strict=True) is None
    assert protocol.decode("erase_fram", bytes.fromhex("E3A5E0FF") + b"\x00") == {"magic": bytes.fromhex("E3A5E0FF")}


# ---- Ed25519 of the update --------------------------------------------------------------------------------------------------------------
def test_a_key_or_a_signature_of_the_wrong_size_is_never_valid():
    assert su.ed25519_verify(bytes(31), b"m", bytes(64)) is False
    assert su.ed25519_verify(bytes(32), b"m", bytes(63)) is False
    assert su.ed25519_verify(b"", b"m", b"") is False


def test_a_signature_scalar_at_or_above_the_group_order_is_refused():
    base = su.BASE_POINT
    zi = pow(base[2], su._P - 2, su._P)
    x, y = base[0] * zi % su._P, base[1] * zi % su._P
    public = (y | ((x & 1) << 255)).to_bytes(32, "little")
    assert su.ed25519_verify(public, b"m", public + su._Q.to_bytes(32, "little")) is False
    assert su.ed25519_verify(public, b"m", public + (su._Q + 5).to_bytes(32, "little")) is False


def test_a_coordinate_that_is_not_below_the_field_prime_is_not_a_point():
    assert su._decompress(su._P.to_bytes(32, "little")) is None
    assert su._decompress((su._P + 3).to_bytes(32, "little")) is None
    assert su._recover_x(su._P, 0) is None


def test_the_point_with_x_zero_has_no_odd_form():
    assert su._recover_x(1, 0) == 0
    assert su._recover_x(1, 1) is None


def test_a_value_that_is_not_a_square_is_not_a_point():
    refused = [y for y in range(2, 40) if su._recover_x(y, 0) is None]
    accepted = [y for y in range(2, 40) if su._recover_x(y, 0) is not None]
    assert refused and accepted
    for y in refused:
        assert su._decompress(y.to_bytes(32, "little")) is None
    for y in accepted:
        x = su._recover_x(y, 0)
        assert x is not None and x % 2 == 0
        assert su._recover_x(y, 1) % 2 == 1


def test_a_download_host_needs_https_and_a_name():
    for url in ("http://github.com/x", "ftp://github.com/x", "https:///path", "github.com/x", ""):
        with pytest.raises(su.UpdateError) as refused:
            su.check_host(url)
        assert refused.value.code == "bad_host"
    su.check_host("HTTPS://GitHub.com/x")


# ---- the command that sets the version rule ---------------------------------------------------------------------------------------------
def test_the_signed_message_has_exact_lengths():
    kid = bytes(version_compat.KEY_ID_SIZE)
    assert len(version_compat.message([1, 2, 3], 0, 1, kid)) > 0
    for uid in ([1, 2], [1, 2, 3, 4], []):
        with pytest.raises(ValueError, match="wrong length"):
            version_compat.message(uid, 0, 1, kid)
    for size in (0, version_compat.KEY_ID_SIZE - 1, version_compat.KEY_ID_SIZE + 1):
        with pytest.raises(ValueError, match="wrong length"):
            version_compat.message([1, 2, 3], 0, 1, bytes(size))


def test_a_command_of_another_size_is_not_decided():
    for size in (0, version_compat.COMMAND_SIZE - 1, version_compat.COMMAND_SIZE + 1):
        with pytest.raises(ValueError, match="84 bytes"):
            version_compat.decide(bytes(size), [1, 2, 3], 7, [], 0)


def test_an_unknown_stored_mode_falls_back_to_the_build_default():
    assert version_compat.effective_mode(99, True) == version_compat.MODE_STRICT
    assert version_compat.effective_mode(99, False) == version_compat.MODE_ACCEPT_PATCHLESS
    assert version_compat.effective_mode(version_compat.MODE_ACCEPT_PATCHLESS, True) == version_compat.MODE_ACCEPT_PATCHLESS


# ---- the frame of a sensor ---------------------------------------------------------------------------------------------------------------
def test_a_sensor_frame_holds_the_longest_payload_and_no_more():
    assert sensor_frame.encode_frame(1, 2, 3, bytes(sensor_frame.MAX_PAYLOAD))
    with pytest.raises(ValueError, match="too long"):
        sensor_frame.encode_frame(1, 2, 3, bytes(sensor_frame.MAX_PAYLOAD + 1))


def test_the_numbers_of_a_sensor_frame_wrap_to_their_width():
    wrapped = sensor_frame.encode_frame(0x101, 0x102, 0x1_0000_0005, b"")
    assert wrapped == sensor_frame.encode_frame(0x01, 0x02, 5, b"")


# ---- the numbers of a tool panel ---------------------------------------------------------------------------------------------------------
def test_a_panel_number_is_never_an_unhandled_error():
    assert tool_panel_model._number(True) == 1.0
    assert tool_panel_model._number(False) == 0.0
    assert tool_panel_model._number(3) == 3.0
    assert tool_panel_model._number("2.5") == 2.5
    for value in (None, "abc", [1], {}, object()):
        assert math.isnan(tool_panel_model._number(value))


# ---- the page of the rack ------------------------------------------------------------------------------------------------------------------
def test_a_slot_that_ran_out_of_pre_heat_raises_its_alarm():
    status = {"occupied": 1, "slots": [{"slot": 2, "unit": "", "occupied": True, "target_c": 0, "expired": True}]}
    card = rack_status.snapshot(status, verdicts={2: "overshoot"})
    texts = " ".join(card["alarms"])
    assert "pre-heat limit reached" in texts
    assert "thermal check says overshoot" in texts


def test_a_rack_that_was_not_read_says_so_and_has_no_slots():
    card = rack_status.snapshot(None)
    assert card["alarms"] == ["the rack was not read: no slot data"]
    assert card["slots"] == []
