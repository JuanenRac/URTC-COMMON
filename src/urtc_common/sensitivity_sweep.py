# =============================================================================
# URTC-COMMON - src/urtc_common/sensitivity_sweep.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""A sweep of the physical sensitivity of the simulated soldering iron: what a tolerance, a bad contact or a sensor that sits wrong does to the loop.

The plant is the one of ``heater_sim`` (a first-order thermal model and a PID loop). The sweep heats it to a target and measures, for each case:
the time to reach the target band, the overshoot, the error once it has settled and the highest temperature. The cases are

* one parameter at a time (``oat``): the heat capacity (a bigger or smaller tip), the loss to the air (a tip in a poor contact or a draught), the power of the
  heater (a tolerance of the element) and the ambient temperature, each over its range;
* the corners (``corners``): every combination of the two ends of each range, the worst of them being the answer to "can these tolerances add up";
* a sensor that reads high or low by some degrees (``sensor``), which is how a sensor that sits misaligned on the tip shows itself: the loop is right about
  what it reads and wrong about the tip.

Every range, the target and the limits a case must keep are in ``sensitivity_sweep.json``; nothing is chosen in the code. A case outside a limit is a
*finding*, listed with its numbers, never hidden. The numbers are estimates of a model for tests (``evidence=simulator``), not measurements of a real iron,
and the report says so: only a bench run with a real iron and a real sensor can tell if the limits are met. Off unless called
(``python -m urtc_common.sensitivity_sweep``). Standard library only.
"""
from __future__ import annotations

import argparse
import itertools
import json
import sys
from pathlib import Path
from typing import Any

from . import heater_sim

CONFIG_PATH = Path(__file__).with_name("sensitivity_sweep.json")
FORMATS = ("md", "csv", "json")
GROUPS = ("baseline", "oat", "corners", "sensor")
PARAMS = ("heat_capacity_j_per_k", "loss_w_per_k", "heater_power_w", "ambient_c")
LIMITS = ("rise_s_max", "overshoot_c_max", "steady_error_c_max", "peak_c_max")
_DEFAULTS: dict[str, Any] = {
    "target_c": 320, "duration_s": 60.0, "refresh_s": 0.1, "band_c": 5.0, "settle_s": 5.0, "steps_per_range": 3,
    "scale": {"heat_capacity_j_per_k": [0.7, 1.3], "loss_w_per_k": [0.8, 2.0], "heater_power_w": [0.85, 1.15]},
    "ambient_c": [10.0, 40.0], "sensor_offset_c": [-20.0, -10.0, -5.0, 5.0, 10.0, 20.0],
    "limits": {"rise_s_max": 35.0, "overshoot_c_max": 25.0, "steady_error_c_max": 5.0, "peak_c_max": 445.0},
}


class SweepError(ValueError):
    """A configuration the sweep cannot run."""


def _num(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and value == value and abs(value) != float("inf")


def load_config(path: Path | None = None, **overrides: Any) -> dict[str, Any]:
    """The ranges and the limits: built-in fallbacks, then the JSON file, then the overrides; anything out of range is refused."""
    config = json.loads(json.dumps(_DEFAULTS))
    try:
        loaded = json.loads(Path(path or CONFIG_PATH).read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):
        loaded = {}
    if not isinstance(loaded, dict):    # a file that holds something else is read like one that cannot be read
        loaded = {}
    for key, value in loaded.items():
        if key in config:
            config[key] = value
    for key, value in overrides.items():
        if key in config and value is not None:
            config[key] = value
    problems: list[str] = []
    if not _num(config["target_c"]) or not 40 <= config["target_c"] <= 440:
        problems.append("target_c must be from 40 to 440")
    for key, low, high in (("duration_s", 5, 600), ("refresh_s", 0.01, 0.2), ("band_c", 0.5, 50), ("settle_s", 1, 300)):
        if not _num(config[key]) or not low <= config[key] <= high:
            problems.append(f"{key} must be from {low} to {high}")
    if not isinstance(config["steps_per_range"], int) or isinstance(config["steps_per_range"], bool) or not 2 <= config["steps_per_range"] <= 9:
        problems.append("steps_per_range must be a whole number from 2 to 9")
    if _num(config["duration_s"]) and _num(config["settle_s"]) and config["settle_s"] >= config["duration_s"]:
        problems.append("settle_s must be shorter than duration_s")
    scale = config["scale"]
    if not isinstance(scale, dict) or set(scale) != set(PARAMS[:3]):
        problems.append(f"scale needs exactly {PARAMS[:3]}")
    else:
        for key, pair in scale.items():
            if not (isinstance(pair, list) and len(pair) == 2 and all(_num(v) for v in pair) and 0.1 <= pair[0] <= pair[1] <= 5):
                problems.append(f"scale.{key} must be [low, high] from 0.1 to 5")
    pair = config["ambient_c"]
    if not (isinstance(pair, list) and len(pair) == 2 and all(_num(v) for v in pair) and -40 <= pair[0] <= pair[1] <= 60):
        problems.append("ambient_c must be [low, high] from -40 to 60")
    offsets = config["sensor_offset_c"]
    if not (isinstance(offsets, list) and len(offsets) <= 16 and all(_num(v) and -60 <= v <= 60 for v in offsets)):
        problems.append("sensor_offset_c must be a list of at most 16 numbers from -60 to 60")
    limits = config["limits"]
    if not isinstance(limits, dict) or set(limits) != set(LIMITS) or any(not _num(v) or v <= 0 for v in limits.values()):
        problems.append(f"limits needs exactly {LIMITS}, all above 0")
    if problems:
        raise SweepError("; ".join(problems))
    return config


def _span(low: float, high: float, steps: int) -> list[float]:
    return [round(low + (high - low) * i / (steps - 1), 6) for i in range(steps)]


def _model_config(config: dict[str, Any], values: dict[str, float]) -> dict[str, Any]:
    base = heater_sim.load_config()
    for key in PARAMS[:3]:
        base[key] = base[key] * values.get(key, 1.0)
    base["ambient_c"] = values.get("ambient_c", base["ambient_c"])
    return base


def run_case(config: dict[str, Any], label: str, group: str, values: dict[str, float], offset_c: float = 0.0) -> dict[str, Any]:
    """Heat one model to the target and measure it. ``values`` holds the scale of three parameters and the ambient; ``offset_c`` is how many degrees the
    sensor reads above the tip (the loop is given the target less that, which is the same thing for a loop that only sees what the sensor says)."""
    model_cfg = _model_config(config, values)
    model = heater_sim.SolderingIronModel(model_cfg)
    target = float(config["target_c"])
    used = min(target, float(model_cfg["max_temperature_c"])) - offset_c
    step = float(config["refresh_s"])
    ticks = int(round(config["duration_s"] / step))
    settle_from = ticks - int(round(config["settle_s"] / step))
    rise = None
    tail: list[float] = []
    for tick in range(ticks):
        model.set_target(int(round(max(0.0, used))))
        model.advance(step)
        if rise is None and abs(model.temperature_c - used) <= config["band_c"]:
            rise = (tick + 1) * step
        if tick >= settle_from:
            tail.append(model.temperature_c)
    settled = sum(tail) / len(tail)
    result: dict[str, Any] = {"group": group, "case": label, "rise_s": rise, "overshoot_c": round(max(0.0, model.peak_c - used), 2),
              "steady_error_c": round(settled - target, 2), "peak_c": round(model.peak_c, 2)}
    limits = config["limits"]
    broke = []
    if rise is None or rise > limits["rise_s_max"]:
        broke.append("rise_s_max")
    if result["overshoot_c"] > limits["overshoot_c_max"]:
        broke.append("overshoot_c_max")
    if abs(result["steady_error_c"]) > limits["steady_error_c_max"]:
        broke.append("steady_error_c_max")
    if result["peak_c"] > limits["peak_c_max"]:
        broke.append("peak_c_max")
    result["broke"] = broke
    return result


def sweep(config: dict[str, Any] | None = None) -> dict[str, Any]:
    """Run every case of the configuration; the results are in the order of the groups, and the same configuration gives the same results."""
    config = load_config() if config is None else config
    steps = config["steps_per_range"]
    cases: list[dict[str, Any]] = [run_case(config, "nominal", "baseline", {})]
    ranges = {key: config["scale"][key] for key in PARAMS[:3]}
    ranges["ambient_c"] = config["ambient_c"]
    for key in PARAMS:
        for value in _span(ranges[key][0], ranges[key][1], steps):
            cases.append(run_case(config, f"{key}={value:g}" + ("" if key == "ambient_c" else " x"), "oat", {key: value}))
    for combo in itertools.product(*[(ranges[key][0], ranges[key][1]) for key in PARAMS]):
        values = dict(zip(PARAMS, combo))
        cases.append(run_case(config, " ".join(f"{k.split('_')[0]}={v:g}" for k, v in values.items()), "corners", values))
    for offset in config["sensor_offset_c"]:
        cases.append(run_case(config, f"sensor reads {offset:+g} C", "sensor", {}, offset))
    return {"config": config, "cases": cases, "evidence": "simulator"}


def findings(report: dict[str, Any]) -> list[dict[str, Any]]:
    return [case for case in report["cases"] if case["broke"]]


def worst(report: dict[str, Any], key: str) -> dict[str, Any]:
    """The case with the highest absolute value of a metric (a case that never reached the band counts as the whole duration for ``rise_s``)."""
    duration = report["config"]["duration_s"]
    return max(report["cases"], key=lambda case: abs(case[key]) if case[key] is not None else duration)


def render(report: dict[str, Any], fmt: str = "md") -> str:
    """The report as Markdown, CSV or JSON."""
    if fmt not in FORMATS:
        raise SweepError(f"format must be one of {FORMATS}")
    cases = report["cases"]
    config = report["config"]
    if fmt == "csv":
        lines = ["group,case,rise_s,overshoot_c,steady_error_c,peak_c,broke"]
        for c in cases:
            lines.append(",".join([c["group"], '"' + c["case"] + '"', "" if c["rise_s"] is None else f"{c['rise_s']:g}", f"{c['overshoot_c']:g}",
                                   f"{c['steady_error_c']:g}", f"{c['peak_c']:g}", "|".join(c["broke"])]))
        return "\n".join(lines) + "\n"
    if fmt == "json":
        doc = {"format": "urtc-sensitivity-sweep/1", "evidence": "simulator", "target_c": config["target_c"], "limits": config["limits"], "findings": len(findings(report)), "cases": cases}
        return json.dumps(doc, indent=2) + "\n"
    out = ["# Sensitivity sweep of the simulated soldering iron (model estimates, not measurements)", "",
           f"Target {config['target_c']} C, {len(cases)} cases, {len(findings(report))} outside a limit. Limits: " + ", ".join(f"{k} {v:g}" for k, v in config["limits"].items()) + ".", "",
           "| group | case | rise s | overshoot C | steady error C | peak C | outside |", "|---|---|---|---|---|---|---|"]
    for c in cases:
        out.append(f"| {c['group']} | {c['case']} | {'never' if c['rise_s'] is None else format(c['rise_s'], 'g')} | {c['overshoot_c']:g} | {c['steady_error_c']:+g} | {c['peak_c']:g} | {', '.join(c['broke']) or '-'} |")
    out += ["", "Worst cases: " + "; ".join(f"{key} {worst(report, key)['case']}" for key in ("rise_s", "overshoot_c", "steady_error_c", "peak_c")) + ".",
            "", "A sensor that reads off by some degrees shows as a steady error of the same size: the loop is right about the sensor and wrong about the tip.",
            "Only a bench run with a real iron and a real sensor can say whether a limit is met."]
    return "\n".join(out) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="sensitivity_sweep", description="Sweep the physical sensitivity of the simulated soldering iron (simulation only).")
    parser.add_argument("--target", type=int, help="target in degrees (default: the configuration file)")
    parser.add_argument("--steps", type=int, help="points of each range (2 to 9)")
    parser.add_argument("--format", choices=FORMATS, default="md")
    parser.add_argument("--out", help="write the report to this file instead of printing it")
    parser.add_argument("--strict", action="store_true", help="exit 1 when a case is outside a limit (by default the findings are only reported)")
    args = parser.parse_args(argv)
    try:
        report = sweep(load_config(target_c=args.target, steps_per_range=args.steps))
        text = render(report, args.format)
    except SweepError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8", newline="\n")
        print(f"wrote {args.out}")
    else:
        print(text, end="")
    return 1 if args.strict and findings(report) else 0


if __name__ == "__main__":
    raise SystemExit(main())
