# =============================================================================
# URTC-COMMON - tests/test_update_service_gaps.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Refusals of the update service that need neither the network nor a given system: a release listing that is not an object,
a redirect to a host that is not allowed, a package picked by hand with a wrong name or without its checksum, and a history
that cannot be written. Fast and deterministic."""
from __future__ import annotations

import io
import json
import urllib.request

import pytest

from urtc_common import self_update as su
from urtc_common import update_service as us


class _Stream(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def _service(tmp_path, body: bytes, **extra):
    return us.UpdateService("urtc-tester", "0.6.0", root=tmp_path, platform="windows-x64", fetch=lambda url: _Stream(body), **extra)


@pytest.mark.parametrize("body", [b"[]", b"null", b"3", b'"text"', b"{}"])
def test_a_listing_that_is_not_a_release_object_offers_nothing(tmp_path, body):
    assert _service(tmp_path, body).check() is None


@pytest.mark.parametrize("body", [b"", b"{", b"\xff\xfe"])
def test_a_listing_that_is_not_json_is_reported(tmp_path, body):
    with pytest.raises(su.UpdateError) as refused:
        _service(tmp_path, body).check()
    assert refused.value.code == "bad_release_listing"


def test_a_listing_over_two_megabytes_is_refused(tmp_path):
    with pytest.raises(su.UpdateError) as refused:
        _service(tmp_path, b" " * (2 * 1024 * 1024 + 1)).check()
    assert refused.value.code == "too_big"


def test_a_release_whose_assets_are_not_a_list_is_reported(tmp_path):
    body = json.dumps({"tag_name": "v9.9.9", "assets": {"name": "x"}}).encode()
    with pytest.raises(su.UpdateError) as refused:
        _service(tmp_path, body).check()
    assert refused.value.code == "bad_release_listing"


def test_a_pre_release_or_a_draft_is_never_offered(tmp_path):
    for flag in ("draft", "prerelease"):
        body = json.dumps({"tag_name": "v9.9.9", "assets": [], flag: True}).encode()
        assert _service(tmp_path, body).check() is None


def test_an_installed_version_that_is_not_a_version_is_refused_at_once(tmp_path):
    with pytest.raises(su.UpdateError):
        us.UpdateService("urtc-tester", "latest", root=tmp_path, platform="windows-x64")


def test_a_redirect_to_a_host_that_is_not_allowed_is_refused():
    handler = us._CheckedRedirects()
    request = urllib.request.Request("https://github.com/x")
    for target in ("http://github.com/y", "https://example.org/y", "file:///etc/passwd"):
        with pytest.raises(su.UpdateError) as refused:
            handler.redirect_request(request, None, 302, "Found", {}, target)
        assert refused.value.code == "bad_host"


def test_the_default_fetch_refuses_an_address_that_is_not_allowed():
    for url in ("http://github.com/x", "https://example.org/x"):
        with pytest.raises(su.UpdateError) as refused:
            us.urllib_fetch(url)
        assert refused.value.code == "bad_host"


@pytest.mark.parametrize("name, code", [
    ("tester.zip", "bad_package_name"),
    ("urtc-flasher-0.7.0-windows-x64.zip", "app_info_mismatch"),
    ("urtc-tester-0.7.0-linux-x64.zip", "unsupported_platform"),
    ("urtc-tester-0.6.0-windows-x64.zip", "not_newer"),
    ("urtc-tester-0.5.0-windows-x64.zip", "not_newer"),
    ("urtc-tester-0.7.0-windows-x64.zip", "incomplete_release"),
])
def test_a_package_picked_by_hand_is_checked_before_it_is_read(tmp_path, name, code):
    package = tmp_path / name
    package.write_bytes(b"x")
    with pytest.raises(su.UpdateError) as refused:
        _service(tmp_path, b"{}").prepare_local(package)
    assert refused.value.code == code


def test_a_checksum_file_with_nothing_in_it_is_an_incomplete_release(tmp_path):
    package = tmp_path / "urtc-tester-0.7.0-windows-x64.zip"
    package.write_bytes(b"x")
    (tmp_path / (package.name + ".sha256")).write_text("", encoding="ascii")
    (tmp_path / (package.name + ".sig")).write_text("00", encoding="ascii")
    with pytest.raises(su.UpdateError) as refused:
        _service(tmp_path, b"{}").prepare_local(package)
    assert refused.value.code == "incomplete_release"


def test_a_signature_file_that_is_not_hexadecimal_is_an_incomplete_release(tmp_path):
    package = tmp_path / "urtc-tester-0.7.0-windows-x64.zip"
    package.write_bytes(b"x")
    (tmp_path / (package.name + ".sha256")).write_text("a" * 64, encoding="ascii")
    (tmp_path / (package.name + ".sig")).write_text("not hex", encoding="ascii")
    with pytest.raises(su.UpdateError) as refused:
        _service(tmp_path, b"{}").prepare_local(package)
    assert refused.value.code == "incomplete_release"


def test_a_history_that_cannot_be_written_does_not_stop_a_check(tmp_path, monkeypatch):
    def broken(*args, **kwargs):
        raise OSError("read-only disk")

    monkeypatch.setattr(su, "_history", broken)
    assert _service(tmp_path, b"{}").check() is None


def test_nothing_pending_means_nothing_to_clear(tmp_path):
    assert us.mark_started(tmp_path) is False
    assert us.mark_started(tmp_path / "missing") is False


@pytest.mark.parametrize("name", ["urtc-tester-0.7.0-windows-x64.zip\n", "urtc-tester-\u0660.\u0667.\u0660-windows-x64.zip"])
def test_a_package_name_with_a_final_line_break_or_non_ascii_digits_is_refused(tmp_path, name):
    with pytest.raises(su.UpdateError) as refused:
        _service(tmp_path, b"{}").prepare_local(tmp_path / name)
    assert refused.value.code == "bad_package_name"
