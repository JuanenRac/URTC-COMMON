# =============================================================================
# URTC-COMMON - tests/test_fault_sweep.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The fault sweep of the stop following: the real head passes it, and a head that relaxes a rule after a fault is caught by it."""
from __future__ import annotations

import json

import pytest

from urtc_common import bus_scenario as bs
from urtc_common import estop_follow as ef
from urtc_common import fault_sweep as fs

SMALL = fs.load_config(count=12, seed=7)


def _scenario(*faults):
    return bs.from_dict({"format": bs.FORMAT, "name": "t", "seed": 3, "faults": list(faults)})


# -- the real head ----------------------------------------------------------------------------------------------------------
def test_configuration_file_holds_every_key_and_loads():
    data = json.loads(fs.CONFIG_PATH.read_text(encoding="utf-8"))
    assert all(key in data for key in fs._DEFAULTS)
    assert fs.load_config() == {**fs._DEFAULTS, **{k: v for k, v in data.items() if k in fs._DEFAULTS}}


def test_script_has_every_role_in_time_order():
    script = fs.master_script(fs.load_config())
    assert [at for at, _, _ in script] == sorted(at for at, _, _ in script)
    assert {role for _, _, role in script} == {"trip", "release", "alive", "busoff_release"}
    assert all(at < fs.load_config()["silent_from_ms"] for at, _, role in script if role == "alive")
    assert all(ef.decode(data) is not None for _, data, _ in script)


def test_run_without_faults_goes_ready_and_falls_back():
    outcome = fs.run_scenario(_scenario())
    assert outcome.ok
    assert outcome.releases_accepted >= 1
    assert 0 < outcome.ready_steps < outcome.steps


def test_real_head_breaks_no_rule_under_any_fault_kind():
    report = fs.sweep(SMALL)
    assert fs.violations_total(report) == 0
    assert fs.clean_run_is_alive(report)
    assert [row.kind for row in report["rows"]] == list(bs.FRAME_KINDS) + ["mixed"]
    assert all(row.scenarios == 12 and row.faults_applied > 0 for row in report["rows"] if row.kind != "reorder")


def test_when_every_frame_is_lost_nothing_is_ever_released():
    # a bus that loses everything never gives the head a release
    outcome = fs.run_scenario(_scenario({"fault": "drop", "direction": "tx", "from": 0, "count": 1000, "id": 1, "per_mille": 1000}))
    assert outcome.ok and outcome.releases_accepted == 0


def test_sweep_is_deterministic():
    assert fs.render(fs.sweep(SMALL), "json") == fs.render(fs.sweep(SMALL), "json")
    other = fs.load_config(count=12, seed=8)
    assert fs.render(fs.sweep(SMALL), "csv").splitlines()[0] == fs.render(fs.sweep(other), "csv").splitlines()[0]


def test_unknown_kinds_and_bad_configuration_are_refused():
    with pytest.raises(fs.SweepError):
        fs.sweep(SMALL, kinds=("reject",))
    with pytest.raises(fs.SweepError):
        fs.sweep(SMALL, kinds=())
    for bad in ({"timeout_ms": 10}, {"timeout_ms": 900}, {"count": 0}, {"count": 5000}, {"seed": -1}, {"step_ms": True}, {"trip_at_ms": []}, {"release_at_ms": [-1]}):
        with pytest.raises(fs.SweepError):
            fs.load_config(**bad)


def test_render_formats():
    report = fs.sweep(SMALL, kinds=("drop", "mute"))
    assert fs.render(report, "md").startswith("# Fault sweep")
    assert "No scenario broke a rule." in fs.render(report, "md")
    csv_lines = fs.render(report, "csv").splitlines()
    assert csv_lines[0].split(",")[-len(fs.INVARIANTS):] == list(fs.INVARIANTS) and len(csv_lines) == 1 + 3   # drop, mute, mixed
    doc = json.loads(fs.render(report, "json"))
    assert doc["format"] == "urtc-fault-sweep/1" and doc["evidence"] == "simulator" and doc["violations"] == 0
    with pytest.raises(fs.SweepError):
        fs.render(report, "xml")


# -- a head that relaxes a rule after a fault must be caught (degrade to the safe side, never the other way) -----------------------
class _NoLatchOnMalformed(ef.Node):
    def on_frame(self, now_ms, data):
        if ef.decode(data) is None:
            return ef.Effect()
        return super().on_frame(now_ms, data)


class _NeverSilenceLatches(ef.Node):
    def tick(self, now_ms):
        return ef.Effect()


class _ReleaseWithoutHeartbeat(ef.Node):
    def _alive(self, now_ms):
        return True


class _IgnoresBusoff(ef.Node):
    def on_bus_off(self):
        return ef.Effect()


class _ReleaseAcceptedTwice(ef.Node):
    def on_frame(self, now_ms, data):
        frame = ef.decode(data)
        if frame is not None and frame.kind == ef.KIND_RELEASE:
            self.latched = False
            return ef.Effect(released=True)
        return super().on_frame(now_ms, data)


@pytest.mark.parametrize("factory,rule", [
    (_NoLatchOnMalformed, "stop_refused"),
    (_NeverSilenceLatches, "silence_not_latched"),
    (_ReleaseWithoutHeartbeat, "release_without_heartbeat"),
    (_IgnoresBusoff, "release_after_busoff"),
    (_ReleaseAcceptedTwice, "release_invented"),
])
def test_a_weakened_head_is_caught(factory, rule):
    report = fs.sweep(SMALL, node_factory=factory)
    broken = sum(row.violations[rule] for row in report["rows"]) + (rule in dict(report["clean"].violations))
    assert broken > 0, f"the sweep did not notice a head that breaks {rule}"
    assert fs.violations_total(report) > 0


def test_retained_seed_can_be_replayed():
    report = fs.sweep(SMALL, kinds=("truncate",), node_factory=_NoLatchOnMalformed)
    row = report["rows"][0]
    assert row.retained, "a head that ignores malformed frames must be caught under truncation"
    seed, _ = row.retained[0]
    assert not fs.replay(seed, ("truncate",), SMALL, node_factory=_NoLatchOnMalformed).ok
    assert fs.replay(seed, ("truncate",), SMALL).ok


# -- command line ------------------------------------------------------------------------------------------------------------
def test_cli_prints_and_writes(capsys, tmp_path):
    assert fs.main(["--count", "3", "--kinds", "drop,mute"]) == 0
    assert "Fault sweep" in capsys.readouterr().out
    target = tmp_path / "r.csv"
    assert fs.main(["--count", "3", "--format", "csv", "--out", str(target)]) == 0
    assert target.read_text(encoding="utf-8").startswith("kind,scenarios")


def test_cli_replay_and_errors(capsys):
    assert fs.main(["--replay", "5", "--kinds", "drop"]) == 0
    assert "no rule broken" in capsys.readouterr().out
    assert fs.main(["--kinds", "reject"]) == 2
    assert fs.main(["--replay", "5", "--kinds", "reject"]) == 2
    assert fs.main(["--count", "0"]) == 2
    assert "ERROR" in capsys.readouterr().err
