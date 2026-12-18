# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
"""Files and typed texts that are damaged on purpose: each one is answered, none ends the program with an unhandled error."""
from __future__ import annotations

import io
import json

import pytest

from urtc_common import evidence, evidence_history, evidence_report, fault_sweep, firmware_check, heater_sim, node_monitor, self_update, sensitivity_sweep, tool_panel_model, update_service

HUGE = "1" + "0" * 400
DEEP = "[" * 200_000


@pytest.mark.parametrize("text", [
    '{"repo": "%s", "checked_at": %s, "tag": "v1", "images": []}' % (firmware_check.FIRMWARE_REPO, HUGE),
    '{"failed_at": %s}' % HUGE,
    '{"failed_at": -%s}' % HUGE,
    DEEP,
], ids=["checked-at", "failed-at", "failed-at-negative", "deep"])
def test_a_damaged_cache_of_the_firmware_check_is_asked_again(tmp_path, text):
    cache = tmp_path / "cache.json"
    cache.write_text(text, encoding="utf-8")
    release = {"tag_name": "v9.9.9", "assets": []}
    with pytest.raises(firmware_check.FirmwareCheckError) as refused:
        firmware_check.latest_release(lambda url: io.BytesIO(json.dumps(release).encode()), cache, lambda: 1000.0)
    assert refused.value.code == "no_release"    # the request was made: neither answered from the cache nor held back


def test_a_deeply_nested_release_listing_is_refused(tmp_path):
    with pytest.raises(firmware_check.FirmwareCheckError) as refused:
        firmware_check.latest_release(lambda url: io.BytesIO(DEEP.encode()), tmp_path / "c.json", lambda: 1000.0)
    assert refused.value.code == "bad_release"


@pytest.mark.parametrize("assets", [5, None, True])
def test_a_listing_whose_assets_are_not_a_list_is_refused(assets):
    with pytest.raises(self_update.UpdateError) as refused:
        self_update.find_update({"tag_name": "v9.9.9", "assets": assets}, "app", "0.1.0", "linux-x64")
    assert refused.value.code == "bad_release_listing"


def test_a_deeply_nested_line_of_the_history_loses_only_that_line(tmp_path):
    (tmp_path / "history.jsonl").write_text(DEEP + "\n" + '{"event": "check"}\n', encoding="utf-8")
    assert self_update.read_history(tmp_path) == [{"event": "check"}]


def test_a_deeply_nested_update_listing_is_an_update_error():
    service = update_service.UpdateService.__new__(update_service.UpdateService)
    service.fetch = lambda url: io.BytesIO(DEEP.encode())
    service.repo = "owner/name"
    with pytest.raises(self_update.UpdateError) as refused:
        service.check()
    assert refused.value.code == "bad_release_listing"


@pytest.mark.parametrize("module", [heater_sim, sensitivity_sweep, fault_sweep])
@pytest.mark.parametrize("text", ["[1]", "3", "null", DEEP], ids=["list", "number", "null", "deep"])
def test_a_configuration_file_that_is_not_an_object_leaves_the_fallbacks(tmp_path, module, text):
    path = tmp_path / "config.json"
    path.write_text(text, encoding="utf-8")
    assert module.load_config(path) == module.load_config(tmp_path / "absent.json")


def test_odd_digits_in_a_node_filter_are_ignored():
    assert node_monitor.parse_nodes("n\u00b2 n" + "1" * 5000 + " n5") == {5}


@pytest.mark.parametrize("raw, expected", [("\u00b2", 0), ("7\u00b2", 7), ("1" * 400, 9), ("-" + "1" * 5000, 0), (10 ** 400, 9), (-(10 ** 400), 0), ("0" * 30 + "7", 7)],
                         ids=["superscript", "digit-then-superscript", "long", "long-negative", "huge", "huge-negative", "leading-zeros"])
def test_a_typed_number_of_any_size_is_held_to_its_range(raw, expected):
    assert tool_panel_model.clamp_control({"type": "number", "min": 0, "max": 9}, raw) == expected


@pytest.mark.parametrize("change", [{"kind": ["a"]}, {"outcome": {}}, {"tool": "\ud800"}, {"subject": {"name": ["a"]}}, {"subject": {"name": None}}, {"timestamp_utc": 5}])
def test_one_damaged_record_does_not_stop_the_list_or_the_report(tmp_path, change):
    record = {"format": evidence.FORMAT, "kind": "test", "outcome": "pass", "timestamp_utc": "2000-01-01T00:00:00Z", "tool": "x", "tool_version": "1",
              "evidence_sha256": "0" * 64, **change}
    (tmp_path / "record.json").write_text(json.dumps(record), encoding="utf-8")
    entries = evidence_history.load_folder(tmp_path)
    assert len(entries) == 1 and not entries[0].valid
    for text in (evidence_history.to_text(entries), evidence_history.to_csv(entries), evidence_history.to_json(entries)):
        assert text.encode("utf-8")
    for name in evidence_report.FORMATS:
        assert evidence_report.render(entries, name)
    assert evidence.verify(record)
