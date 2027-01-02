# =============================================================================
# URTC-COMMON - src/urtc_common/fault_sweep.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""A sweep of seeded bus faults over the way a head follows the emergency stop: under every fault the head may only get safer.

A master script (a stop, a release, heartbeats, a second stop, a bus-off, a last silence) is sent through ``FaultyBus`` to a loopback and
the frames that come out are fed to ``estop_follow.Node``. After every step an independent reader of the *delivered* frames checks the
rules that make a fault only able to take safety, never to give it:

* ``stop_refused``: a stop-class frame that arrived (a trip, a heartbeat that says tripped, any malformed or short frame) latches the head at once;
* ``silence_not_latched``: a ready head never lives past the silence of the master (the timeout in force);
* ``release_invented``: the head never becomes ready without a release the master really sent, never twice for one release, and never from a
  frame whose bytes are not the ones of that release;
* ``release_after_busoff``: after a bus-off no release is accepted before a new heartbeat has been delivered;
* ``release_without_heartbeat``: a release is never accepted when no heartbeat was delivered inside the timeout before it;
* ``stop_cleared``: with an older error still latched, the order to clear it (``0x1B2``) never lifts anything while the stop is latched.

The sweep makes no random choice of its own: every scenario comes from ``bus_scenario.generate`` and a seed, so the same arguments give the same
report. A scenario that breaks a rule is a *retained seed*: the report lists it and ``replay`` runs it again. The timeline and the sweep sizes
are in ``fault_sweep.json``. Simulation only (``evidence=simulator``): nothing here has run on a head, and none of it replaces the bench tests.
The tool is off unless it is called (``python -m urtc_common.fault_sweep``). It is not a certified safety function.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from . import bus_scenario as bs
from . import estop_follow as ef
from . import protocol, safety_policy

CONFIG_PATH = Path(__file__).with_name("fault_sweep.json")
ESTOP_CAN_ID = 0x001
INVARIANTS = ("stop_refused", "silence_not_latched", "release_invented", "release_after_busoff", "release_without_heartbeat", "stop_cleared")
FORMATS = ("md", "csv", "json")
_DEFAULTS: dict[str, Any] = {
    "step_ms": 5, "duration_ms": 900, "heartbeat_ms": 20, "trip_at_ms": [0, 400], "release_at_ms": [50, 480], "silent_from_ms": 700,
    "busoff_at_ms": 305, "busoff_release_at_ms": 305, "timeout_ms": 100, "count": 60, "seed": 1,
}
_INT_FIELDS = tuple(_DEFAULTS)


class SweepError(ValueError):
    """A configuration or an argument the sweep cannot run."""


def load_config(path: Path | None = None, **overrides: Any) -> dict[str, Any]:
    """The timeline and the sizes: built-in fallbacks, then the JSON file, then the overrides; anything out of range is refused."""
    config = dict(_DEFAULTS)
    try:
        loaded = json.loads(Path(path or CONFIG_PATH).read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):
        loaded = {}
    if not isinstance(loaded, dict):    # a file that holds something else is read like one that cannot be read
        loaded = {}
    config.update({k: v for k, v in loaded.items() if k in _DEFAULTS})
    config.update({k: v for k, v in overrides.items() if k in _DEFAULTS and v is not None})
    problems = []
    for key in ("step_ms", "duration_ms", "heartbeat_ms", "busoff_at_ms", "busoff_release_at_ms", "timeout_ms", "silent_from_ms", "count"):
        if not isinstance(config[key], int) or isinstance(config[key], bool) or config[key] < 1:
            problems.append(f"{key} must be a whole number of at least 1")
    for key in ("trip_at_ms", "release_at_ms"):
        value = config[key]
        if not isinstance(value, list) or not value or any(not isinstance(v, int) or isinstance(v, bool) or v < 0 for v in value):
            problems.append(f"{key} must be a list of whole numbers of 0 or more")
    if not isinstance(config["seed"], int) or isinstance(config["seed"], bool) or not 0 <= config["seed"] <= bs.SEED_MAX:
        problems.append(f"seed must be a whole number from 0 to {bs.SEED_MAX}")
    if not problems and not ef.TIMEOUT_MIN_MS <= config["timeout_ms"] <= ef.TIMEOUT_MAX_MS:
        problems.append(f"timeout_ms must be from {ef.TIMEOUT_MIN_MS} to {ef.TIMEOUT_MAX_MS}")
    if not problems and config["count"] > 1000:
        problems.append("count must be at most 1000")
    if problems:
        raise SweepError("; ".join(problems))
    return config


class _Loopback:
    """The node of the bus: whatever is sent comes back, in order."""

    def __init__(self) -> None:
        self.queue: list[bs.Frame] = []

    def open_channel(self, *args: Any, **kwargs: Any) -> None:
        return None

    def close_channel(self) -> None:
        return None

    def close(self) -> None:
        return None

    def send_frame(self, can_id: int, data: bytes = b"") -> None:
        self.queue.append((can_id, bytes(data)))

    def read_frame(self, timeout: float = 0.05) -> bs.Frame | None:
        return self.queue.pop(0) if self.queue else None


def master_script(config: dict[str, Any]) -> list[tuple[int, bytes, str]]:
    """The frames the master sends: ``(time in ms, data, role)`` with the role ``trip``, ``release``, ``alive`` or ``busoff_release``."""
    frames: list[tuple[int, bytes, str]] = []
    seq = 0
    epoch = 0
    heartbeat = config["heartbeat_ms"]
    events: dict[int, list[str]] = {}
    for index, at in enumerate(config["trip_at_ms"]):
        events.setdefault(at, []).append(f"trip{index}")
    for index, at in enumerate(config["release_at_ms"]):
        events.setdefault(at, []).append(f"release{index}")
    events.setdefault(config["busoff_release_at_ms"], []).append("busoff_release")
    for at in range(0, config["duration_ms"] + 1, config["step_ms"]):
        for name in events.get(at, []):
            seq += 1
            if name.startswith("trip"):
                epoch += 1
                frames.append((at, ef.encode(ef.KIND_TRIP, 0x01, ef.SOURCE_BRAIN, epoch, seq), "trip"))
            elif name == "busoff_release":
                frames.append((at, ef.encode(ef.KIND_RELEASE, 0x00, ef.SOURCE_BRAIN, epoch, seq), "busoff_release"))
            else:
                frames.append((at, ef.encode(ef.KIND_RELEASE, 0x00, ef.SOURCE_BRAIN, epoch, seq), "release"))
        if at % heartbeat == 0 and at < config["silent_from_ms"] and at not in events:
            seq += 1
            frames.append((at, ef.encode(ef.KIND_ALIVE, ef.ALIVE_OK, ef.SOURCE_BRAIN, epoch, seq), "alive"))
    return frames


@dataclass
class RunResult:
    """What one scenario did: the rules it broke (with the time), how long the head was ready, and what the bus did."""

    name: str
    seed: int
    violations: list[tuple[str, int]] = field(default_factory=list)
    ready_steps: int = 0
    steps: int = 0
    releases_accepted: int = 0
    bus: dict[str, int] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return not self.violations


def _is_stop_class(data: bytes) -> bool:
    frame = ef.decode(data)
    return frame is None or frame.kind == ef.KIND_TRIP or (frame.kind == ef.KIND_ALIVE and frame.detail == ef.ALIVE_TRIPPED)


def run_scenario(scenario: bs.Scenario, config: dict[str, Any] | None = None, *, node_factory: Callable[..., Any] = ef.Node,
                 clear_decision: Callable[..., int] = safety_policy.clear_error_decision) -> RunResult:
    """Send the master script through the scenario and check the rules after every step. ``node_factory`` lets a test put a weakened head in place."""
    config = load_config() if config is None else config
    clock = bs.VirtualTime(0.0)
    bus = bs.FaultyBus(_Loopback(), scenario, clock=clock.clock, sleep=clock.sleep)
    node = node_factory(config["timeout_ms"])
    script = master_script(config)
    sent_releases = {data for _, data, role in script if role in ("release", "busoff_release")}
    result = RunResult(scenario.name, scenario.seed)
    pending = list(script)
    last_alive_ms: int | None = None
    busoff_wait = False
    busoff_done = False
    accepted_releases: Counter[bytes] = Counter()
    timeout = config["timeout_ms"]

    def violate(rule: str, now: int) -> None:
        if not any(rule == known for known, _ in result.violations):
            result.violations.append((rule, now))

    for now in range(0, config["duration_ms"] + 1, config["step_ms"]):
        clock.now = now / 1000.0
        if not busoff_done and now >= config["busoff_at_ms"]:
            busoff_done = True
            node.on_bus_off()
            busoff_wait = True
            if not node.latched:
                violate("stop_refused", now)
        while pending and pending[0][0] <= now:
            bus.send_frame(ESTOP_CAN_ID, pending.pop(0)[1])
        while True:
            frame = bus.read_frame(0.0)
            if frame is None:
                break
            data = frame[1]
            was_latched = node.latched
            effect = node.on_frame(now, data)
            decoded = ef.decode(data)
            if decoded is not None and decoded.kind == ef.KIND_ALIVE and decoded.detail == ef.ALIVE_OK:
                last_alive_ms = now
                busoff_wait = False
            if _is_stop_class(data) and not node.latched:
                violate("stop_refused", now)
            if effect.released:
                result.releases_accepted += 1
                accepted_releases[data] += 1
                if not was_latched or data not in sent_releases or accepted_releases[data] > 1:
                    violate("release_invented", now)
                if busoff_wait:
                    violate("release_after_busoff", now)
                if last_alive_ms is None or now - last_alive_ms > timeout:
                    violate("release_without_heartbeat", now)
        node.tick(now)
        # the worst case for the order: the error kept is an older one that can be lifted, the head is cold and everything is off
        outcome = clear_decision(True, True, protocol.ERROR_REASON_THERMAL, 25, True, stop_latched=node.latched)
        if node.latched and outcome == protocol.CLEAR_ERROR_CLEARED:
            violate("stop_cleared", now)
        if not node.latched:
            result.ready_steps += 1
            if last_alive_ms is None or now - last_alive_ms > timeout:
                violate("silence_not_latched", now)
        result.steps += 1
    result.bus = dict(bus.stats)
    return result


@dataclass
class Row:
    kind: str
    scenarios: int = 0
    violations: Counter = field(default_factory=Counter)
    ready_steps: int = 0
    steps: int = 0
    faults_applied: int = 0
    retained: list[tuple[int, str]] = field(default_factory=list)


def sweep(config: dict[str, Any] | None = None, *, kinds: tuple[str, ...] = bs.FRAME_KINDS, node_factory: Callable[..., Any] = ef.Node) -> dict[str, Any]:
    """Run ``count`` generated scenarios for each fault kind, for the mix of all of them, and one without faults (the check that the sweep is not empty)."""
    config = load_config() if config is None else config
    unknown = [kind for kind in kinds if kind not in bs.FRAME_KINDS]
    if not kinds or unknown:
        raise SweepError(f"kinds must be some of {bs.FRAME_KINDS}")
    base = bs.from_dict({"format": bs.FORMAT, "name": "no-faults", "seed": 0, "faults": []})
    clean = run_scenario(base, config, node_factory=node_factory)
    groups: list[tuple[str, tuple[str, ...]]] = [(kind, (kind,)) for kind in kinds]
    if len(kinds) > 1:
        groups.append(("mixed", tuple(kinds)))
    rows: list[Row] = []
    for label, group in groups:
        rng = random.Random(f"{config['seed']}:{label}")
        row = Row(label)
        for _ in range(config["count"]):
            seed = rng.randrange(bs.SEED_MAX + 1)
            scenario = bs.generate(seed, kinds=group, ids=(ESTOP_CAN_ID,))
            outcome = run_scenario(scenario, config, node_factory=node_factory)
            row.scenarios += 1
            row.ready_steps += outcome.ready_steps
            row.steps += outcome.steps
            row.faults_applied += sum(outcome.bus.values())
            for rule, _ in outcome.violations:
                row.violations[rule] += 1
            if outcome.violations:
                row.retained.append((seed, ",".join(rule for rule, _ in outcome.violations)))
        rows.append(row)
    return {"config": config, "clean": clean, "rows": rows, "evidence": "simulator"}


def replay(seed: int, kinds: tuple[str, ...], config: dict[str, Any] | None = None, *, node_factory: Callable[..., Any] = ef.Node) -> RunResult:
    """Run one retained seed again, exactly as the sweep made it."""
    return run_scenario(bs.generate(seed, kinds=kinds, ids=(ESTOP_CAN_ID,)), config, node_factory=node_factory)


def violations_total(report: dict[str, Any]) -> int:
    return len(report["clean"].violations) + sum(sum(row.violations.values()) for row in report["rows"])


def clean_run_is_alive(report: dict[str, Any]) -> bool:
    """The run without faults must reach ready and then fall back, or the sweep proves nothing."""
    clean = report["clean"]
    return clean.releases_accepted >= 1 and 0 < clean.ready_steps < clean.steps


def render(report: dict[str, Any], fmt: str = "md") -> str:
    """The report as Markdown, CSV or JSON."""
    if fmt not in FORMATS:
        raise SweepError(f"format must be one of {FORMATS}")
    rows: list[Row] = report["rows"]
    config = report["config"]
    if fmt == "csv":
        lines = ["kind,scenarios,faults_applied,ready_steps,steps," + ",".join(INVARIANTS)]
        for row in rows:
            lines.append(f"{row.kind},{row.scenarios},{row.faults_applied},{row.ready_steps},{row.steps}," + ",".join(str(row.violations[i]) for i in INVARIANTS))
        return "\n".join(lines) + "\n"
    if fmt == "json":
        doc = {"format": "urtc-fault-sweep/1", "evidence": "simulator", "seed": config["seed"], "count": config["count"], "timeout_ms": config["timeout_ms"],
               "clean_run_alive": clean_run_is_alive(report), "violations": violations_total(report),
               "rows": [{"kind": r.kind, "scenarios": r.scenarios, "faults_applied": r.faults_applied, "ready_steps": r.ready_steps, "steps": r.steps,
                         "violations": {i: r.violations[i] for i in INVARIANTS}, "retained": [{"seed": s, "broke": b} for s, b in r.retained]} for r in rows]}
        return json.dumps(doc, indent=2) + "\n"
    out = ["# Fault sweep of the emergency stop following (simulation only)", "",
           f"Seed {config['seed']}, {config['count']} scenarios per kind, silence of the master {config['timeout_ms']} ms. "
           f"Run without faults alive: {'yes' if clean_run_is_alive(report) else 'NO'}. Rule breaks: {violations_total(report)}.", "",
           "| kind | scenarios | faults applied | ready steps | " + " | ".join(INVARIANTS) + " |",
           "|---|---|---|---|" + "---|" * len(INVARIANTS)]
    for row in rows:
        out.append(f"| {row.kind} | {row.scenarios} | {row.faults_applied} | {row.ready_steps}/{row.steps} | " + " | ".join(str(row.violations[i]) for i in INVARIANTS) + " |")
    retained = [(row.kind, seed, broke) for row in rows for seed, broke in row.retained]
    out += ["", "Retained seeds (a scenario that broke a rule; run it again with `--replay SEED --kinds KIND`):" if retained else "No scenario broke a rule."]
    out += [f"- {kind}: seed {seed} broke {broke}" for kind, seed, broke in retained]
    return "\n".join(out) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="fault_sweep", description="Sweep seeded bus faults over the stop following of a head (simulation only).")
    parser.add_argument("--seed", type=int, help="base seed of the sweep (default: the configuration file)")
    parser.add_argument("--count", type=int, help="scenarios per kind (default: the configuration file)")
    parser.add_argument("--kinds", default=",".join(bs.FRAME_KINDS), help="comma separated: " + ", ".join(bs.FRAME_KINDS))
    parser.add_argument("--format", choices=FORMATS, default="md")
    parser.add_argument("--out", help="write the report to this file instead of printing it")
    parser.add_argument("--replay", type=int, help="run one retained seed again and print what it broke")
    args = parser.parse_args(argv)
    try:
        config = load_config(seed=args.seed, count=args.count)
        kinds = tuple(item.strip() for item in args.kinds.split(",") if item.strip())
        if args.replay is not None:
            bad = [kind for kind in kinds if kind not in bs.FRAME_KINDS]
            if bad or not kinds:
                raise SweepError(f"kinds must be some of {bs.FRAME_KINDS}")
            outcome = replay(args.replay, kinds, config)
            print(f"seed {args.replay}: " + ("no rule broken" if outcome.ok else ", ".join(f"{r} at {t} ms" for r, t in outcome.violations)))
            return 0 if outcome.ok else 1
        report = sweep(config, kinds=kinds)
        text = render(report, args.format)
    except (SweepError, bs.ScenarioError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8", newline="\n")
        print(f"wrote {args.out}")
    else:
        print(text, end="")
    return 0 if violations_total(report) == 0 and clean_run_is_alive(report) else 1


if __name__ == "__main__":
    raise SystemExit(main())
