# =============================================================================
# URTC-COMMON - the run that does not accept a skipped test
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""A comparison that does not run must be seen: the full run names it, and a sibling that lacks the file is not a skip."""
from __future__ import annotations

import pytest
from conftest import ROOT

import full_check


def test_a_skipped_test_of_the_report_is_named(tmp_path):
    report = tmp_path / "report.xml"
    report.write_text('<testsuites><testsuite><testcase classname="tests.a" name="b"><skipped message="no PySide6"/></testcase>'
                      '<testcase classname="tests.a" name="c"/></testsuite></testsuites>', encoding="utf-8")
    assert full_check.skipped_in(report) == ["tests.a::b: no PySide6"]


def test_a_repository_that_is_there_without_the_file_is_not_a_skip(tmp_path, monkeypatch, sibling):
    monkeypatch.setenv("URTC_WORKSPACE", str(tmp_path))
    with pytest.raises(pytest.skip.Exception):
        sibling("URTC-FLASHER/flasher_config.py")
    (tmp_path / "URTC-FLASHER").mkdir()
    with pytest.raises(AssertionError):
        sibling("URTC-FLASHER/flasher_config.py")


def test_the_tests_of_the_texts_do_not_depend_on_qt():
    for name in ("test_help_text.py", "test_evidence_history_qt.py"):
        assert "\npytest.importorskip" not in (ROOT / "tests" / name).read_text(encoding="utf-8")
        assert "= pytest.importorskip" not in (ROOT / "tests" / name).read_text(encoding="utf-8")
