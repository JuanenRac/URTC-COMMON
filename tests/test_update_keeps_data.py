"""An update never loses what the person has next to the program: settings, records, evidence, plans.
Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
GPL-3.0-or-later - see LICENSE
"""
from __future__ import annotations

import io
import json
import zipfile
from pathlib import Path

from urtc_common import self_update as su


def _install(tmp_path: Path, root: Path, version: str) -> Path:
    archive = tmp_path / f"app-{version}.zip"
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as handle:
        handle.writestr("app_info.json", json.dumps({"name": "urtc-app", "version": version, "entry": "app.exe"}))
        handle.writestr("app.exe", "x")
    archive.write_bytes(buffer.getvalue())
    offer = su.Offer(**{name: None for name in su.Offer.__dataclass_fields__} | {"app": "urtc-app", "version": version})
    return su.install_package(archive, root, offer)


def _leave_data(release: Path) -> None:
    (release / "config.json").write_text('{"trusted_keys": {"a": "b"}}', encoding="utf-8")
    (release / "logs").mkdir()
    (release / "logs" / "evidence_1.json").write_text("{}", encoding="utf-8")


def test_a_program_that_was_not_installed_keeps_using_its_own_folder(tmp_path):
    assert su.data_dir(tmp_path) == tmp_path


def test_the_data_survives_two_updates(tmp_path):
    root = tmp_path / "install"
    first = _install(tmp_path, root, "1.0.0")
    _leave_data(first)                      # what a release from before this change leaves next to itself
    _install(tmp_path, root, "1.0.1")
    _install(tmp_path, root, "1.0.2")       # the first release is pruned here
    assert not first.exists()
    assert (root / "data" / "logs" / "evidence_1.json").is_file()
    assert "trusted_keys" in (root / "data" / "config.json").read_text(encoding="utf-8")


def test_the_new_release_finds_the_data_of_the_previous_one_and_never_overwrites(tmp_path):
    root = tmp_path / "install"
    _leave_data(_install(tmp_path, root, "1.0.0"))
    second = _install(tmp_path, root, "1.0.1")
    (second / "config.json").write_text("{}", encoding="utf-8")     # a default that came with the package
    data = su.data_dir(second)
    assert data == root / "data"
    assert "trusted_keys" in (data / "config.json").read_text(encoding="utf-8")
    assert (data / "logs" / "evidence_1.json").is_file()
    (data / "config.json").write_text('{"port": "COM9"}', encoding="utf-8")
    assert su.data_dir(second) == data and "COM9" in (data / "config.json").read_text(encoding="utf-8")


def test_a_release_whose_data_cannot_be_saved_is_not_removed(tmp_path, monkeypatch):
    root = tmp_path / "install"
    first = _install(tmp_path, root, "1.0.0")
    _leave_data(first)
    _install(tmp_path, root, "1.0.1")

    def fail(*_args):
        raise OSError("disk full")

    monkeypatch.setattr(su, "keep_data", fail)
    _install(tmp_path, root, "1.0.2")
    assert (first / "logs" / "evidence_1.json").is_file()
