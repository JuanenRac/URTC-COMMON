# =============================================================================
# URTC-COMMON - tests/test_evidence_history_qt_read_error.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The history window when its folder cannot be read, and the fixed texts it hands to the dialog."""
from __future__ import annotations

from pathlib import Path

import pytest

pytest.importorskip("PySide6")

from urtc_common import evidence_history  # noqa: E402
from urtc_common import evidence_history_qt as qt  # noqa: E402
from urtc_common import evidence_history_strings as st  # noqa: E402


def test_a_folder_that_cannot_be_read_is_explained_and_read_again_on_refresh(tmp_path: Path, monkeypatch):
    def fail(_folder):
        raise OSError("access refused")

    monkeypatch.setattr(evidence_history, "load_folder", fail)
    model = qt.EvidenceHistoryModel(lambda: tmp_path)
    assert "access refused" in model.emptyText
    assert model.rows == []
    assert model.summaryText == ""
    monkeypatch.setattr(evidence_history, "load_folder", lambda _folder: [])
    model.refresh()
    assert model.emptyText == model.t("EH_EMPTY")


def test_the_fixed_texts_follow_the_language(tmp_path: Path):
    language = ["english"]
    model = qt.EvidenceHistoryModel(lambda: None, lambda: language[0])
    keys = {"title": "EH_TITLE", "intro": "EH_INTRO", "closeText": "EH_BTN_CLOSE", "refreshText": "EH_BTN_REFRESH",
            "searchHint": "EH_FILTER_TEXT", "onlyInvalidText": "EH_ONLY_INVALID", "outcomeLabel": "EH_FILTER_OUTCOME"}
    for name in ("english", "spanish"):
        language[0] = name
        for attribute, key in keys.items():
            assert getattr(model, attribute) == st.STRINGS[name][key], (name, attribute)
        assert model.text("EH_TITLE") == st.STRINGS[name]["EH_TITLE"]
        assert len(model.headers) == 8
        assert model.folderText == ""
        assert model.emptyText == st.STRINGS[name]["EH_NO_FOLDER"]
