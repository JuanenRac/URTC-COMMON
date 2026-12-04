# =============================================================================
# URTC-COMMON - tests/test_update_history_unwritable.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""A history file that cannot be written loses its line and nothing more: the step that was already done is reported as done."""
from __future__ import annotations

import json
import zipfile
from pathlib import Path

from urtc_common import self_update as su

APP = "URTC-TESTER"


def offer(version: str) -> su.Offer:
    asset = su.Asset("package.zip", "", 0)
    return su.Offer(APP, version, "windows-x64", "v" + version, "", "", asset, asset, asset, "")


def package(folder: Path, version: str) -> Path:
    path = folder / f"{version}.zip"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("app_info.json", json.dumps({"name": APP, "version": version, "entry": "run.py"}))
        archive.writestr("run.py", "pass\n")
    return path


def installed(tmp_path: Path) -> Path:
    """Two releases installed, and then a folder where the history file should be, so that no line can be written."""
    root = tmp_path / "app"
    for version in ("1.0.0", "1.1.0"):
        su.install_package(package(tmp_path, version), root, offer(version))
    (root / "history.jsonl").unlink()
    (root / "history.jsonl").mkdir()
    return root


def test_an_installation_is_not_reported_as_failed_because_of_the_history(tmp_path: Path):
    root = installed(tmp_path)
    final = su.install_package(package(tmp_path, "1.2.0"), root, offer("1.2.0"))
    assert final.name == "1.2.0"
    assert su.current_version(root) == "1.2.0"


def test_a_rollback_is_done_and_returned(tmp_path: Path):
    root = installed(tmp_path)
    assert su.rollback(root) == "1.0.0"
    assert su.current_version(root) == "1.0.0"


def test_a_first_start_is_closed_either_way(tmp_path: Path):
    root = installed(tmp_path)
    assert su.finish_first_start(root, True) is None
    assert su.finish_first_start(root, False) == "1.0.0"
    assert su.finish_first_start(root, False) is None      # nothing earlier to go back to: still no exception
