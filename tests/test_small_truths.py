# =============================================================================
# URTC-COMMON - tests/test_small_truths.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Nothing is dropped or swallowed without a word: the limits of the history, the formulas of its CSV, a line break at the end of an identifier, an
answer cut in half, an adapter that fails while a head is chosen, and the scripts around them."""
from __future__ import annotations

import http.client
import inspect
import re
from pathlib import Path

import _readme_parity as parity
import pytest

from urtc_common import evidence, firmware_check, record_signing
from urtc_common import evidence_history as history
from urtc_common import node_picker, node_picker_strings
from urtc_common.transports import TransportError

ROOT = Path(__file__).resolve().parents[1]


def test_what_the_history_does_not_read_is_listed_and_the_newest_are_read(tmp_path, monkeypatch):
    for number in range(3):
        (tmp_path / f"2026-01-0{number + 1}.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(history, "FILE_LIMIT", 2)
    loaded = history.load_folder(tmp_path)
    assert [e.file for e in loaded] == ["(folder)", "2026-01-02.json", "2026-01-03.json"]
    assert "1 files were not read" in loaded[0].problems[0] and not loaded[0].valid


def test_the_lines_of_a_log_over_the_limit_are_counted_and_the_last_ones_read(tmp_path, monkeypatch):
    (tmp_path / "log.jsonl").write_text('{"a":1}\n{"a":2}\n{"a":3}\n', encoding="utf-8")
    monkeypatch.setattr(history, "LINE_LIMIT", 2)
    loaded = history.load_folder(tmp_path)
    assert [e.line for e in loaded] == [0, 2, 3] and "1 lines were not read" in loaded[0].problems[0]


@pytest.mark.parametrize("value", ['=HYPERLINK("x")', "+1", "-1", "@a", "\tx"])
def test_a_text_that_would_be_a_formula_is_quoted_in_the_csv(value):
    entry = history.Entry("a.json", 0, {"tool": value}, [])
    assert "'" + value.replace('"', '""') in history.to_csv([entry])


@pytest.mark.parametrize("pattern,good", [(evidence._SHA256, "a" * 64), (evidence._HARDWARE_ID, "0x0000ABCD"), (evidence._COMMIT, "abcdef1"),
                                          (evidence._KEY_ID, "abcdef12"), (record_signing._ALIAS, "release")])
def test_an_identifier_with_a_line_break_at_the_end_is_refused(pattern, good):
    assert pattern.match(good) and not pattern.match(good + "\n")


def test_an_answer_cut_in_half_is_a_network_error(tmp_path):
    def fetch(url):
        raise http.client.IncompleteRead(b"[")

    assert "http.client.HTTPException" in inspect.getsource(firmware_check)
    with pytest.raises(firmware_check.FirmwareCheckError) as error:
        firmware_check.latest_release(fetch=fetch, cache_file=tmp_path / "c.json")
    assert error.value.code == "network"


class Failing:
    wanted = 5
    release_on_lapse = True

    def select(self, node):
        raise TransportError("unplugged")

    def tick(self):
        raise TransportError("unplugged")

    def release(self):
        raise TransportError("unplugged")

    def take_lapses(self):
        return []


@pytest.mark.parametrize("step", ["confirm", "tick", "release"])
def test_an_adapter_that_fails_while_a_head_is_chosen_is_said_and_nothing_stays_selected(step):
    picker = node_picker.NodePicker(Failing())
    picker.pending = 5
    getattr(picker, step)()
    assert [n.key for n in picker.notices] == ["NP_MSG_ADAPTER_FAILED"] and picker.selected is None
    for table in node_picker_strings.STRINGS.values():
        assert "{text}" in table["NP_MSG_ADAPTER_FAILED"]


def test_the_scripts_keep_their_result_and_their_promises():
    run = (ROOT / "run.bat").read_text(encoding="utf-8")
    assert run.rstrip().endswith("exit /b %RESULT%")
    assert "<stddef.h>" in (ROOT / "firmware_base" / "urtc_bl_select.h").read_text(encoding="utf-8")
    assert "urtc.project.json" in (ROOT / "bump_version.py").read_text(encoding="utf-8")
    assert "`build.bat` raise it" not in (ROOT / "CONTRIBUTING.md").read_text(encoding="utf-8")
    for name in ("build-watch.yml", "nightly.yml"):
        text = (ROOT / ".github" / "workflows" / name).read_text(encoding="utf-8")
        assert not re.search(r"every (hour|night)", text), name


def test_git_is_not_waited_for_without_limit(tmp_path, monkeypatch):
    def hang(*args, **kwargs):
        assert kwargs["timeout"] == parity.GIT_TIMEOUT_S
        raise parity.subprocess.TimeoutExpired(args[0], kwargs["timeout"])

    monkeypatch.setattr(parity.subprocess, "run", hang)
    assert parity.tracked_first_level(tmp_path) is None
