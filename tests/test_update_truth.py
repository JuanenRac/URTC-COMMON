# =============================================================================
# URTC-COMMON - tests/test_update_truth.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""What the update says and writes is what happens: the order of the first-start mark, a damaged package, a system with no package, a release that is
already installed, and the button that goes back."""
from __future__ import annotations

import json

import pytest
from test_update_service import KEY_ID, PUBLIC, Stream, make_package, server, service

from urtc_common import self_update as su
from urtc_common import update_controller as uc
from urtc_common import update_service as svc
from urtc_common import update_strings as strings


def prepared(tmp_path):
    fetch, _ = server(make_package(tmp_path))
    app = service(tmp_path, fetch)
    return app, app.prepare(app.check())


def test_the_first_start_mark_is_there_when_current_changes(tmp_path, monkeypatch):
    app, ready = prepared(tmp_path)
    seen = []
    real = su._write_current

    def write(base, version):
        seen.append(svc.pending_first_start(base))
        real(base, version)

    monkeypatch.setattr(su, "_write_current", write)
    app.install(ready, confirmed=True)
    assert seen == ["0.5.0"]


def test_a_refused_install_leaves_no_mark_and_keeps_an_older_one(tmp_path, monkeypatch):
    app, ready = prepared(tmp_path)

    def refuse(*args, **kwargs):
        raise su.UpdateError("app_info_missing", "x")

    monkeypatch.setattr(su, "install_package", refuse)
    with pytest.raises(su.UpdateError):
        app.install(ready, confirmed=True)
    assert svc.pending_first_start(app.root) is None
    (app.root / svc.PENDING_FILE).write_text("0.4.5\n", encoding="utf-8")
    with pytest.raises(su.UpdateError):
        app.install(ready, confirmed=True)
    assert svc.pending_first_start(app.root) == "0.4.5"


@pytest.mark.parametrize("name", ["bad.zip", "bad.tar.gz"])
def test_a_package_damaged_after_it_was_verified_is_an_update_error(tmp_path, name):
    archive = tmp_path / name
    archive.write_bytes(b"not an archive at all")
    with pytest.raises(su.UpdateError) as error:
        su.safe_extract(archive, tmp_path / "out")
    assert error.value.code == "corrupt" and strings.error_key("corrupt") == "UPD_ERR_CORRUPT"


def listing(version, assets=()):
    return lambda url: Stream(json.dumps({"tag_name": "v" + version, "assets": list(assets)}).encode())


def test_a_newer_release_without_a_package_for_this_system_is_not_called_up_to_date(tmp_path):
    controller = uc.UpdateController(service(tmp_path, listing("0.5.0")), background=False)
    controller.check()
    shot = controller.snapshot()
    assert (shot["state"], shot["error_code"]) == (uc.ERROR, "unsupported_platform")


def test_an_older_release_without_packages_is_still_up_to_date(tmp_path):
    controller = uc.UpdateController(service(tmp_path, listing("0.3.0")), background=False)
    controller.check()
    assert controller.state == uc.UP_TO_DATE


def test_a_release_already_installed_next_to_the_code_folder_is_not_offered_again(tmp_path):
    app, ready = prepared(tmp_path)
    app.install(ready, confirmed=True)
    controller = uc.UpdateController(app, background=False)   # the program in the code folder still says it is 0.4.0
    controller.check()
    assert controller.snapshot()["error_code"] == "already_installed"
    for language in strings.LANGUAGES:
        assert strings.text(language, strings.error_key("already_installed")) != "UPD_ERR_ALREADY_INSTALLED"
    assert svc.pending_first_start(app.root) == "0.5.0"


def test_going_back_is_offered_only_when_a_lower_release_is_kept(tmp_path):
    root = tmp_path / "root"
    for version in ("0.4.0", "0.5.0"):
        (root / "releases" / version).mkdir(parents=True)
    controller = uc.UpdateController(svc.UpdateService("urtc-flasher", "0.4.0", root, svc.UpdatePolicy(), PUBLIC.hex(), KEY_ID, platform="windows-x64"))
    su._write_current(root, "0.5.0")
    assert controller.snapshot()["can_roll_back"] is True
    su._write_current(root, "0.4.0")
    assert controller.snapshot()["can_roll_back"] is False
