# =============================================================================
# URTC-COMMON - tests/test_update_first_start_flow.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The first-start protection across the whole flow: an update installed while the old program runs under the launcher, a rollback made before the new
release ever started, and a random sequence of those steps with a fixed seed."""
from __future__ import annotations

import json
import random

import pytest

from urtc_common import launcher
from urtc_common import self_update as su
from urtc_common import update_service as svc

VERSIONS = ("0.4.0", "0.5.0", "0.6.0")


def release(root, version):
    folder = root / "releases" / version
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "app.py").write_text("print('hi')\n", encoding="utf-8")
    (folder / "app_info.json").write_text(json.dumps({"name": "urtc-flasher", "version": version, "entry": "app.py"}), encoding="utf-8")


def installed(root, version):
    """What the installer leaves behind: the release, ``current.txt`` on it and the pending first start."""
    release(root, version)
    su._write_current(root, version)
    (root / svc.PENDING_FILE).write_text(version + "\n", encoding="utf-8")


def running(root, code, during=lambda: None, seen=None):
    """Launches the current release; ``during`` is what happens while it runs."""
    def run(command, cwd):
        if seen is not None:
            seen.append(cwd.replace("\\", "/").rsplit("/", 1)[-1])
        during()
        return code

    return launcher.launch(root, run=run)


def old_program(tmp_path):
    root = tmp_path / "root"
    release(root, "0.3.0")
    release(root, "0.4.0")
    su._write_current(root, "0.4.0")
    return root


@pytest.mark.parametrize("code", [0, 1], ids=["closed-normally", "ended-with-an-error"])
def test_an_update_installed_while_the_old_release_runs_still_has_its_own_first_start(tmp_path, code):
    root = old_program(tmp_path)
    assert running(root, code, during=lambda: installed(root, "0.5.0")) == code
    assert su.current_version(root) == "0.5.0", "a release that was never started is not rolled back"
    assert svc.pending_first_start(root) == "0.5.0", "and it keeps its protection"
    assert not any(entry["event"] in ("first_start", "rollback") for entry in su.read_history(root))
    assert running(root, 7) == 7
    assert su.current_version(root) == "0.4.0" and svc.pending_first_start(root) is None


@pytest.mark.parametrize("code", [0, 1], ids=["closed-normally", "ended-with-an-error"])
def test_a_release_rolled_back_before_its_first_start_leaves_no_pending_start_behind(tmp_path, code):
    root = old_program(tmp_path)
    installed(root, "0.5.0")
    assert su.rollback(root) == "0.4.0"
    assert running(root, code) == code
    assert su.current_version(root) == "0.4.0", "the release that was working is not rolled back"
    assert svc.pending_first_start(root) is None


def test_a_rollback_made_inside_the_release_being_started_is_not_followed_by_a_second_one(tmp_path):
    root = old_program(tmp_path)
    installed(root, "0.5.0")
    assert running(root, 1, during=lambda: su.rollback(root)) == 1
    assert su.current_version(root) == "0.4.0" and svc.pending_first_start(root) is None


@pytest.mark.parametrize("content", [b"", b"\xff\xfe"], ids=["cut-before-the-text", "damaged"])
def test_a_pending_start_that_cannot_be_read_still_protects_the_release_being_started(tmp_path, content):
    root = old_program(tmp_path)
    installed(root, "0.5.0")
    (root / svc.PENDING_FILE).write_bytes(content)
    assert running(root, 3) == 3
    assert su.current_version(root) == "0.4.0" and not (root / svc.PENDING_FILE).exists()


def test_any_sequence_of_installs_rollbacks_and_starts_only_rolls_back_the_release_that_failed_its_first_start(tmp_path):
    rng = random.Random(20260101)
    for case in range(150):
        root = tmp_path / str(case)
        release(root, "0.3.0")
        release(root, "0.4.0")
        su._write_current(root, "0.4.0")
        waiting = None                      # the version whose first start has not happened yet
        for _ in range(6):
            before = su.current_version(root)
            step = rng.choice(("run", "run-and-install", "rollback"))
            if step == "rollback":
                if any(su.parse_version(v) < su.parse_version(before) for v in su.installed_versions(root)):
                    su.rollback(root)
                continue
            code = rng.choice((0, 1))
            new = rng.choice(VERSIONS) if step == "run-and-install" else None
            if new is not None and su.parse_version(new) <= su.parse_version(before):
                new = None
            running(root, code, during=(lambda v=new: installed(root, v)) if new else (lambda: None))
            after = su.current_version(root)
            if new:
                waiting = new
                assert after == new, (case, "an install made during a run stays")
            elif waiting == before and code != 0:
                assert su.parse_version(after) < su.parse_version(before), (case, "a failed first start goes back")
                waiting = None
            else:
                assert after == before, (case, "nothing else moves the current release")
                if waiting == before:
                    waiting = None
