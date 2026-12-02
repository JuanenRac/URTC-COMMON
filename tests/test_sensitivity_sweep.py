# =============================================================================
# URTC-COMMON - tests/test_sensitivity_sweep.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The sensitivity sweep of the simulated soldering iron: the groups, the findings, the physics it must show and the refusals."""
from __future__ import annotations

import json

import pytest

from urtc_common import sensitivity_sweep as ss

QUICK = ss.load_config(duration_s=45.0, steps_per_range=2, sensor_offset_c=[-10.0, 10.0])


def test_configuration_file_holds_every_key_and_loads():
    data = json.loads(ss.CONFIG_PATH.read_text(encoding="utf-8"))
    assert all(key in data for key in ss._DEFAULTS)
    assert ss.load_config()["limits"] == data["limits"]


def test_groups_and_case_counts():
    report = ss.sweep(QUICK)
    groups = [case["group"] for case in report["cases"]]
    assert groups[0] == "baseline"
    assert groups.count("oat") == 4 * 2 and groups.count("corners") == 2 ** 4 and groups.count("sensor") == 2
    assert [g for g in dict.fromkeys(groups)] == list(ss.GROUPS)


def test_sweep_is_deterministic():
    assert ss.render(ss.sweep(QUICK), "json") == ss.render(ss.sweep(QUICK), "json")


def test_nominal_iron_reaches_the_target_inside_every_limit():
    case = ss.run_case(ss.load_config(), "nominal", "baseline", {})
    assert case["broke"] == [] and case["rise_s"] is not None and abs(case["steady_error_c"]) < 1


def test_double_loss_cannot_reach_the_target_and_is_reported():
    case = ss.run_case(ss.load_config(), "poor contact", "oat", {"loss_w_per_k": 2.0})
    assert case["rise_s"] is None and "rise_s_max" in case["broke"] and case["steady_error_c"] < -50


def test_a_sensor_offset_is_a_steady_error_of_the_same_size():
    for offset in (-10.0, 5.0, 20.0):
        case = ss.run_case(ss.load_config(), "sensor", "sensor", {}, offset)
        assert abs(case["steady_error_c"] + offset) < 1.0


def test_a_sensor_that_reads_low_makes_the_tip_hotter_than_the_target():
    case = ss.run_case(ss.load_config(), "sensor", "sensor", {}, -20.0)
    assert case["peak_c"] > ss.load_config()["target_c"]


def test_limits_decide_the_findings():
    strict = ss.load_config(limits={"rise_s_max": 1.0, "overshoot_c_max": 25.0, "steady_error_c_max": 5.0, "peak_c_max": 445.0}, duration_s=45.0, steps_per_range=2)
    assert len(ss.findings(ss.sweep(strict))) > len(ss.findings(ss.sweep(QUICK)))
    assert ss.findings(ss.sweep(QUICK)) == [c for c in ss.sweep(QUICK)["cases"] if c["broke"]]


def test_worst_case_picks_the_largest_and_counts_a_miss_as_the_whole_run():
    report = ss.sweep(QUICK)
    assert report["config"]["duration_s"] == 45.0
    assert ss.worst(report, "rise_s")["rise_s"] is None   # a corner that never gets there is the worst
    assert abs(ss.worst(report, "steady_error_c")["steady_error_c"]) == max(abs(c["steady_error_c"]) for c in report["cases"])


def test_render_formats():
    report = ss.sweep(QUICK)
    md = ss.render(report, "md")
    assert md.startswith("# Sensitivity sweep") and "model estimates" in md and "Only a bench run" in md
    csv_lines = ss.render(report, "csv").splitlines()
    assert csv_lines[0] == "group,case,rise_s,overshoot_c,steady_error_c,peak_c,broke" and len(csv_lines) == 1 + len(report["cases"])
    doc = json.loads(ss.render(report, "json"))
    assert doc["evidence"] == "simulator" and doc["findings"] == len(ss.findings(report)) and len(doc["cases"]) == len(report["cases"])
    with pytest.raises(ss.SweepError):
        ss.render(report, "xml")


@pytest.mark.parametrize("bad", [
    {"target_c": 10}, {"target_c": True}, {"duration_s": 1}, {"refresh_s": 1}, {"band_c": 0}, {"settle_s": 99999}, {"steps_per_range": 1}, {"steps_per_range": 20},
    {"duration_s": 10.0, "settle_s": 20.0}, {"scale": {"heat_capacity_j_per_k": [1, 2]}}, {"scale": {"heat_capacity_j_per_k": [2, 1], "loss_w_per_k": [1, 2], "heater_power_w": [1, 2]}},
    {"ambient_c": [50, 10]}, {"ambient_c": [1]}, {"sensor_offset_c": [100]}, {"sensor_offset_c": [float("nan")]}, {"limits": {"rise_s_max": 1}},
    {"limits": {"rise_s_max": 0, "overshoot_c_max": 1, "steady_error_c_max": 1, "peak_c_max": 1}},
])
def test_bad_configuration_is_refused(bad):
    with pytest.raises(ss.SweepError):
        ss.load_config(**bad)


def test_cli(capsys, tmp_path):
    assert ss.main(["--steps", "2", "--format", "csv"]) == 0
    assert capsys.readouterr().out.startswith("group,case")
    target = tmp_path / "r.md"
    assert ss.main(["--steps", "2", "--out", str(target)]) == 0
    assert target.read_text(encoding="utf-8").startswith("# Sensitivity sweep")
    assert ss.main(["--steps", "2", "--strict"]) == 1   # the corners of the default ranges include a tip that cannot reach the target
    assert ss.main(["--steps", "1"]) == 2
    assert "ERROR" in capsys.readouterr().err
