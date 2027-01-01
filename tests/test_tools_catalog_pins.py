"""The pins the tool catalog shows are the ones the firmware drives: cabling by the catalog must never damage a board.

The expected sets are read from the tool handlers and the pin definitions of the firmware (``firmware_common.h``). When the firmware repository is beside this
one, the definitions are read from it too.
Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
GPL-3.0-or-later - see LICENSE
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest
from conftest import workspace

ROOT = Path(__file__).resolve().parents[1]
TOOLS = {tool["id"]: tool for tool in json.loads((ROOT / "spec" / "tools.json").read_text(encoding="utf-8"))["tools"]}
FIRMWARE_HEADER = workspace() / "URTC" / "src" / "F303-master" / "firmware_common.h"

STEP = {"PB3", "PB5", "PB6"}
EXPECTED = {
    0: {"PA0", "PA1"} | STEP, 1: STEP, 2: STEP, 3: STEP, 4: {"PB0", "PB3"}, 5: {"PA8", "PA3", "PA4", "PB9", "PB3"}, 6: STEP, 7: STEP,
    8: {"PB1", "PB3"}, 9: {"PA8", "PB9", "PB3"}, 10: {"PB0", "PA1", "PA8", "PA3", "PA5", "PA6"} | STEP, 11: {"PB3"}, 12: STEP, 13: {"PA1"},
    14: {"PA1", "PB3"}, 15: set(), 16: STEP, 17: {"PB3"}, 18: {"PA8"}, 19: {"PA0", "PA1", "PA8"}, 20: set(), 21: {"PB12", "PB13", "PB14", "PC15"},
    22: set(), 23: set(), 24: {"PA1"},
}


def _pins(tool_id: int) -> set[str]:
    return set(re.findall(r"\bP[A-F]\d{1,2}\b", " ".join(TOOLS[tool_id]["pins_used"])))


def test_every_tool_has_an_expected_set() -> None:
    assert set(EXPECTED) == set(TOOLS)


@pytest.mark.parametrize("tool_id", sorted(EXPECTED))
def test_the_catalog_names_the_pins_the_firmware_drives(tool_id: int) -> None:
    assert _pins(tool_id) == EXPECTED[tool_id]


def test_no_pin_of_the_bus_or_the_display_is_offered_to_a_tool() -> None:
    for tool_id in TOOLS:
        assert not _pins(tool_id) & {"PA9", "PA10", "PA11", "PA12", "PB4", "PB7"}, tool_id


def test_protections_that_do_not_exist_are_not_announced() -> None:
    text = json.dumps([[tool["pins_used"], tool["features"], tool["description"]] for tool in TOOLS.values()]).lower()
    for claim in ("interlock door", "safety interlock loop", "energy monitor", "demagnetization", "stall detection", "load cell"):
        assert claim not in text, claim


def test_the_expected_pins_are_the_definitions_of_the_firmware() -> None:
    if not FIRMWARE_HEADER.exists():
        pytest.skip("the firmware repository is not beside this one")
    header = FIRMWARE_HEADER.read_text(encoding="utf-8", errors="replace")
    ports = dict(re.findall(r"#define\s+(\w+)_PORT\s+GPIO([A-F])\b", header))
    defined = {f"{m.group(1)}_PIN": m.group(3) or f"P{ports.get(m.group(1), '?')}{m.group(2)}"
               for m in re.finditer(r"#define\s+(\w+)_PIN\s+GPIO_PIN_(\d+)(?:[ \t]+//\s*(P[A-F]\d{1,2}))?", header)}
    wanted = {"T12_PWM_PIN": "PA1", "T12_ADC_PIN": "PA0", "STEP_PIN": "PB3", "DIR_PIN": "PB5", "TMC_ENN_PIN": "PB6", "LASER_SAFETY_PIN": "PB9",
              "LED_RING_PIN": "PB1", "TCRT_A0_ADC_PIN": "PB0", "DRILL_BRAKE_PIN": "PB9", "DRILL_FGIN_PIN": "PA3", "DRILL_FRIN_PIN": "PA4",
              "HOTEND_FAN_PWM_PIN": "PA5", "HOTEND_FAN_FG_PIN": "PA6", "EXP_TMC_STEP_PIN": "PB12", "EXP_TMC_DIR_PIN": "PB13",
              "EXP_TMC_EN_PIN": "PB14", "TMC_DIAG0_PIN": "PC15"}
    assert {name: defined.get(name) for name in wanted} == wanted
