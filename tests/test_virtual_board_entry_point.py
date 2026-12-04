# =============================================================================
# URTC-COMMON - tests/test_virtual_board_entry_point.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The command that starts the virtual board: what it refuses, what it announces and what it cleans up when it stops."""
from __future__ import annotations

from pathlib import Path

import pytest

from urtc_common import virtual_board as vb


@pytest.mark.parametrize("arguments, word", [
    (["--firmware-bootloader"], "--firmware-repo"),
    (["--firmware-repo", "somewhere", "--exec", "board"], "--exec"),
    (["--firmware-version", "four"], "VIRTUAL_BOARD=FAIL"),
])
def test_arguments_that_cannot_be_used_end_with_status_two(arguments, word, capsys):
    assert vb.main(arguments) == 2
    assert word in capsys.readouterr().err


class Interrupted:
    """In place of the event the command waits on: the person presses Ctrl+C at once."""

    def wait(self, *_args) -> None:
        raise KeyboardInterrupt


class Server:
    url = "socket://127.0.0.1:1"
    made: list["Server"] = []

    def __init__(self, *args) -> None:
        self.args = args
        self.calls: list[str] = []
        Server.made.append(self)

    def start(self) -> None:
        self.calls.append("start")

    def stop(self) -> None:
        self.calls.append("stop")


def test_it_announces_the_address_and_removes_the_build_folder_when_stopped(monkeypatch, tmp_path: Path, capsys):
    work = tmp_path / "build"

    def make_folder(**_kwargs) -> str:
        work.mkdir()
        return str(work)

    Server.made = []
    monkeypatch.setattr(vb.tempfile, "mkdtemp", make_folder)
    monkeypatch.setattr(vb, "firmware_board_command", lambda *args, **kwargs: ["board"])
    monkeypatch.setattr(vb, "VirtualBoardServer", Server)
    monkeypatch.setattr(vb.threading, "Event", Interrupted)
    assert vb.main(["--firmware-repo", str(tmp_path)]) == 0
    assert Server.made[0].calls == ["start", "stop"]
    assert Server.made[0].args[3] == ["board"]
    assert not work.exists()
    assert "VIRTUAL_BOARD=LISTENING socket://127.0.0.1:1" in capsys.readouterr().out


def test_a_firmware_build_that_fails_removes_the_build_folder(monkeypatch, tmp_path: Path, capsys):
    work = tmp_path / "build"

    def make_folder(**_kwargs) -> str:
        work.mkdir()
        return str(work)

    def fail(*_args, **_kwargs):
        raise vb.FirmwareBoardError("no compiler")

    monkeypatch.setattr(vb.tempfile, "mkdtemp", make_folder)
    monkeypatch.setattr(vb, "firmware_board_command", fail)
    assert vb.main(["--firmware-repo", str(tmp_path)]) == 2
    assert not work.exists()
    assert "no compiler" in capsys.readouterr().err
