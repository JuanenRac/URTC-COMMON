# =============================================================================
# URTC-COMMON - tests/test_protocol_wrappers.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Every builder and parser of the generated protocol module, one by one: the builder agrees with the layout of the specification, the parser reads back what the builder wrote,
and the identifier is the one the layout names. The generated functions are thin, so a wrong name or a swapped field would otherwise go unseen."""
from __future__ import annotations

import inspect

import pytest

from urtc_common import protocol as wire

LAYOUT_NAMES = sorted(wire.LAYOUTS)


def sample(field: dict):
    """A value the layout accepts for this field."""
    kind = field["type"]
    if kind == "bytes":
        if "length" in field:
            return bytes(range(1, field["length"] + 1))
        return b"\x01\x02"
    if "allowed" in field:
        return field["allowed"][0]
    if "range" in field:
        return field["range"][0]
    return -2 if kind.startswith("i") else 1


def required_values(layout: str, builder) -> dict:
    """A value for each argument the builder cannot do without (a layout of a node of the multinode set also takes the node number)."""
    fields = {f["name"]: f for f in wire.LAYOUTS[layout]["fields"]}
    return {name: sample(fields[name]) if name in fields else 1
            for name, parameter in inspect.signature(builder).parameters.items() if parameter.default is inspect.Parameter.empty}


@pytest.mark.parametrize("layout", LAYOUT_NAMES)
def test_every_layout_has_a_builder_and_a_parser(layout):
    assert callable(getattr(wire, f"encode_{layout}", None))
    assert callable(getattr(wire, f"decode_{layout}", None))


@pytest.mark.parametrize("layout", LAYOUT_NAMES)
def test_the_builder_writes_what_the_layout_says_and_the_parser_reads_it_back(layout):
    builder = getattr(wire, f"encode_{layout}")
    parser = getattr(wire, f"decode_{layout}")
    values = required_values(layout, builder)
    identifier, payload = builder(**values)
    assert identifier == wire.LAYOUTS[layout]["id"] + values.get("node", 0)   # a node of the multinode set adds its number to the base identifier
    assert payload is not None
    assert (identifier, payload) == builder(**values)
    read = parser(payload)
    assert read is not None
    for name, value in values.items():
        if name in read:
            assert read[name] == value
    assert parser(payload, strict=True) is not None


@pytest.mark.parametrize("layout", LAYOUT_NAMES)
def test_a_parser_gives_none_for_an_empty_payload_when_the_layout_needs_bytes(layout):
    spec = wire.LAYOUTS[layout]
    needs = any(not f.get("optional") and "fixed" not in f for f in spec["fields"]) and not spec["dlc"].get("any")
    if needs:
        assert getattr(wire, f"decode_{layout}")(b"") is None
