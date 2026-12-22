# =============================================================================
# URTC-COMMON - tests/test_self_update_limits.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Exact limits and refusals of the signed-package update that the other tests leave out: the name of the application, the
announced size of a package (a limit, a bool, NaN and infinity), the checksum and signature files, the numbers of files and
folders of an archive, a stale folder of a half install and a release whose entry cannot be resolved. Fast and deterministic."""
from __future__ import annotations

import hashlib
import io
import json
import tarfile
import zipfile

import pytest

from urtc_common import self_update as su

_BASE = "https://github.com/JuanenRac/URTC-TESTER/releases/download/v9.9.9/"


class _Stream(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def _release(app="urtc-tester", version="9.9.9", size=10, **top):
    name = su.package_name(app, version, "windows-x64")
    assets = [{"name": n, "browser_download_url": _BASE + n, "size": size if n == name else 64} for n in (name, name + ".sha256", name + ".sig")]
    return {"tag_name": "v" + version, "assets": assets, **top}


def _offer(size=0, version="9.9.9"):
    name = su.package_name("urtc-tester", version, "windows-x64")
    return su.Offer("urtc-tester", version, "windows-x64", "v" + version, "", "",
                    su.Asset(name, _BASE + name, size), su.Asset(name + ".sha256", _BASE + name + ".sha256", 64),
                    su.Asset(name + ".sig", _BASE + name + ".sig", 128), "")


def _fetch(package=b"", sha="", sig=""):
    def fetch(url):
        if url.endswith(".sha256"):
            return _Stream(sha.encode() if isinstance(sha, str) else sha)
        if url.endswith(".sig"):
            return _Stream(sig.encode() if isinstance(sig, str) else sig)
        return _Stream(package)
    return fetch


# ---- the name of the application -------------------------------------------------------------------------------
@pytest.mark.parametrize("app", ["", "a", "A1", "1ab", "-ab", "a_b", "a b", "a" * 42, "ab\n", "ab\r\n", "ñu"])
def test_an_application_name_outside_the_pattern_is_refused(app):
    with pytest.raises(su.UpdateError) as refused:
        su.find_update(_release(), app, "0.0.1", "windows-x64")
    assert refused.value.code == "bad_app"


@pytest.mark.parametrize("app", ["ab", "a" * 41])
def test_the_shortest_and_the_longest_application_name_are_accepted(app):
    offer = su.find_update(_release(app=app), app, "0.0.1", "windows-x64")
    assert offer is not None and offer.app == app


# ---- the announced size of the package -------------------------------------------------------------------------
def test_a_package_of_exactly_the_limit_is_offered_and_one_byte_more_is_refused():
    assert su.find_update(_release(size=su.MAX_PACKAGE_BYTES), "urtc-tester", "0.0.1", "windows-x64") is not None
    with pytest.raises(su.UpdateError) as refused:
        su.find_update(_release(size=su.MAX_PACKAGE_BYTES + 1), "urtc-tester", "0.0.1", "windows-x64")
    assert refused.value.code == "too_big"


@pytest.mark.parametrize("size", [True, False, -1, float("nan"), float("inf"), "10", None, [10]])
def test_a_size_that_is_not_a_plain_count_is_read_as_unknown(size):
    offer = su.find_update(_release(size=size), "urtc-tester", "0.0.1", "windows-x64")
    assert offer is not None and offer.package.size == 0


def test_a_release_with_a_tag_that_is_not_text_offers_nothing():
    for tag in (None, 3, ["v9.9.9"], "", "latest", "v9.9", "v9.9.9.9.9"):
        release = _release()
        release["tag_name"] = tag
        assert su.find_update(release, "urtc-tester", "0.0.1", "windows-x64") is None


def test_a_tag_of_four_components_gives_a_version_of_four():
    release = _release(version="9.9.9.1")
    offer = su.find_update(release, "urtc-tester", "9.9.9", "windows-x64")
    assert offer is not None and offer.version == "9.9.9.1"


def test_the_same_version_is_not_an_update():
    assert su.find_update(_release(), "urtc-tester", "9.9.9", "windows-x64") is None
    assert su.find_update(_release(), "urtc-tester", "9.9.9.0", "windows-x64") is None


# ---- the checksum and signature files --------------------------------------------------------------------------
@pytest.mark.parametrize("text", ["", "   \n", "0" * 63, "0" * 65, "g" * 64, "0" * 63 + "\u00e9"])
def test_a_checksum_file_that_is_not_one_sha256_is_refused(tmp_path, text):
    with pytest.raises(su.UpdateError) as refused:
        su.download_package(_offer(), _fetch(sha=text), tmp_path)
    assert refused.value.code == "bad_checksum_file"
    assert not list(tmp_path.glob("*.part"))


def test_a_checksum_file_of_exactly_4096_bytes_is_read_and_one_more_is_too_big(tmp_path):
    with pytest.raises(su.UpdateError) as refused:
        su.download_package(_offer(), _fetch(sha=" " * 4096), tmp_path)
    assert refused.value.code == "bad_checksum_file"
    with pytest.raises(su.UpdateError) as refused:
        su.download_package(_offer(), _fetch(sha=" " * 4097), tmp_path)
    assert refused.value.code == "too_big"


@pytest.mark.parametrize("sig", ["abc", "zz", b"\xff\xfe"])
def test_a_signature_file_that_is_not_hexadecimal_is_refused(tmp_path, sig):
    with pytest.raises(su.UpdateError) as refused:
        su.download_package(_offer(), _fetch(sha="0" * 64, sig=sig), tmp_path)
    assert refused.value.code == "bad_signature_file"


def test_a_failed_download_leaves_no_part_file_and_keeps_the_error(tmp_path):
    def fetch(url):
        if url.endswith(".sha256"):
            return _Stream(b"0" * 64)
        if url.endswith(".sig"):
            return _Stream(b"00")
        raise OSError("the network went away")

    with pytest.raises(OSError, match="network"):
        su.download_package(_offer(), fetch, tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_a_package_one_byte_longer_than_announced_is_refused_and_one_shorter_too(tmp_path):
    data = b"x" * 100
    sha = hashlib.sha256(data).hexdigest()
    path, found, signature = su.download_package(_offer(size=100), _fetch(package=data, sha=sha, sig="00"), tmp_path)
    assert path.read_bytes() == data and found == sha and signature == b"\x00"
    for body, code in ((data + b"y", "too_big"), (data[:-1], "size_mismatch")):
        with pytest.raises(su.UpdateError) as refused:
            su.download_package(_offer(size=100), _fetch(package=body, sha=hashlib.sha256(body).hexdigest(), sig="00"), tmp_path)
        assert refused.value.code == code
        assert not list(tmp_path.glob("*.part"))


def test_the_checksum_is_compared_without_regard_to_case_and_a_wrong_one_is_refused(tmp_path):
    data = b"abc"
    sha = hashlib.sha256(data).hexdigest()
    _path, found, _sig = su.download_package(_offer(), _fetch(package=data, sha=sha.upper() + "  file.zip\n", sig="00"), tmp_path)
    assert found == sha
    with pytest.raises(su.UpdateError) as refused:
        su.download_package(_offer(), _fetch(package=data, sha="0" * 64, sig="00"), tmp_path)
    assert refused.value.code == "sha256_mismatch"


def test_the_progress_callback_gets_the_bytes_written_and_the_announced_size(tmp_path):
    seen = []
    su.download_package(_offer(size=3), _fetch(package=b"abc", sha=hashlib.sha256(b"abc").hexdigest(), sig="00"), tmp_path, progress=lambda a, b: seen.append((a, b)))
    assert seen == [(3, 3)]


# ---- verification ----------------------------------------------------------------------------------------------
def test_a_pinned_key_that_is_not_hexadecimal_is_refused(tmp_path):
    data = b"abc"
    path = tmp_path / "p.zip"
    path.write_bytes(data)
    for key in ("zz", "abc", "\u00e9\u00e9"):
        with pytest.raises(su.UpdateError) as refused:
            su.verify_package(_offer(), path, hashlib.sha256(data).hexdigest(), b"\x00" * 64, key, "")
        assert refused.value.code == "bad_key"


# ---- extraction ------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("member", ["../x", "a/../../x", "/abs", "C:x", "C:\\x", "\\\\host\\share\\x", "a\x00b", "", ".."])
def test_a_member_name_that_leaves_the_folder_is_refused(tmp_path, member):
    with pytest.raises(su.UpdateError) as refused:
        su._safe_target(tmp_path, member)
    assert refused.value.code == "unsafe_path"


def test_a_zip_with_a_folder_entry_creates_the_folder(tmp_path):
    archive = tmp_path / "p.zip"
    with zipfile.ZipFile(archive, "w") as zf:
        zf.writestr("sub/", b"")
        zf.writestr("sub/file.txt", b"1")
    assert su.safe_extract(archive, tmp_path / "out") == 1
    assert (tmp_path / "out" / "sub" / "file.txt").read_bytes() == b"1"


def test_a_tar_with_a_folder_entry_creates_the_folder(tmp_path):
    archive = tmp_path / "p.tar.gz"
    with tarfile.open(archive, "w:gz") as tf:
        folder = tarfile.TarInfo("sub")
        folder.type = tarfile.DIRTYPE
        tf.addfile(folder)
        member = tarfile.TarInfo("sub/file.txt")
        member.size = 1
        tf.addfile(member, io.BytesIO(b"1"))
    assert su.safe_extract(archive, tmp_path / "out") == 1
    assert (tmp_path / "out" / "sub").is_dir()


@pytest.mark.parametrize("kind", ["zip", "tar"])
def test_an_archive_of_exactly_the_file_limit_is_extracted_and_one_file_more_is_refused(tmp_path, monkeypatch, kind):
    monkeypatch.setattr(su, "MAX_EXTRACTED_FILES", 2)

    def build(count):
        if kind == "zip":
            archive = tmp_path / f"p{count}.zip"
            with zipfile.ZipFile(archive, "w") as zf:
                for n in range(count):
                    zf.writestr(f"f{n}", b"1")
        else:
            archive = tmp_path / f"p{count}.tar.gz"
            with tarfile.open(archive, "w:gz") as tf:
                for n in range(count):
                    member = tarfile.TarInfo(f"f{n}")
                    member.size = 1
                    tf.addfile(member, io.BytesIO(b"1"))
        return archive

    assert su.safe_extract(build(2), tmp_path / "ok") == 2
    with pytest.raises(su.UpdateError) as refused:
        su.safe_extract(build(3), tmp_path / "over")
    assert refused.value.code == "too_big"


def test_a_tar_that_expands_past_the_byte_limit_is_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(su, "MAX_EXTRACTED_BYTES", 4)
    archive = tmp_path / "p.tar.gz"
    with tarfile.open(archive, "w:gz") as tf:
        member = tarfile.TarInfo("f")
        member.size = 5
        tf.addfile(member, io.BytesIO(b"12345"))
    with pytest.raises(su.UpdateError) as refused:
        su.safe_extract(archive, tmp_path / "out")
    assert refused.value.code == "too_big"


def test_an_archive_with_an_unknown_extension_is_refused(tmp_path):
    for name in ("p.rar", "p", "p.zip.txt", "p.tar"):
        with pytest.raises(su.UpdateError) as refused:
            su.safe_extract(tmp_path / name, tmp_path / "out")
        assert refused.value.code == "unknown_archive"


# ---- installation and rollback ---------------------------------------------------------------------------------
def _package(tmp_path, version="9.9.9", **info):
    archive = tmp_path / f"pkg-{version}.zip"
    body = {"name": "urtc-tester", "version": version, "entry": "run.py", **info}
    with zipfile.ZipFile(archive, "w") as zf:
        zf.writestr("app_info.json", json.dumps(body))
        zf.writestr("run.py", "print(1)\n")
    return archive


def test_a_stale_partial_folder_and_an_existing_release_folder_are_replaced(tmp_path):
    root = tmp_path / "app"
    (root / "releases" / "9.9.9.partial").mkdir(parents=True)
    (root / "releases" / "9.9.9.partial" / "old.txt").write_text("stale")
    (root / "releases" / "9.9.9").mkdir(parents=True)
    (root / "releases" / "9.9.9" / "old.txt").write_text("previous")
    final = su.install_package(_package(tmp_path), root, _offer())
    assert not (final / "old.txt").exists()
    assert (final / "run.py").is_file()
    assert not (root / "releases" / "9.9.9.partial").exists()
    assert su.current_version(root) == "9.9.9"


@pytest.mark.parametrize("info", [[], "text", None, 3, {"name": "other", "version": "9.9.9"}, {"name": "urtc-tester", "version": "9.9.8"},
                                  {"name": "urtc-tester", "version": None}])
def test_an_app_info_that_does_not_match_the_offer_is_refused_and_leaves_nothing(tmp_path, info):
    archive = tmp_path / "pkg.zip"
    with zipfile.ZipFile(archive, "w") as zf:
        zf.writestr("app_info.json", json.dumps(info))
    root = tmp_path / "app"
    with pytest.raises(su.UpdateError) as refused:
        su.install_package(archive, root, _offer())
    assert refused.value.code == "app_info_mismatch"
    assert not (root / "releases" / "9.9.9").exists() and not (root / "releases" / "9.9.9.partial").exists()
    assert su.current_version(root) is None


def _installed_pair(tmp_path, old_info):
    root = tmp_path / "app"
    for version, info in (("9.9.8", old_info), ("9.9.9", {"name": "urtc-tester", "version": "9.9.9", "entry": "run.py"})):
        folder = root / "releases" / version
        folder.mkdir(parents=True)
        (folder / "app_info.json").write_text(json.dumps(info))
        (folder / "run.py").write_text("1")
    (root / "current.txt").write_text("9.9.9\n")
    return root


@pytest.mark.parametrize("entry", [None, "", 3, True, ["run.py"], "../9.9.9/run.py", "\x00", "a\x00b"])
def test_a_rollback_to_a_release_whose_entry_is_unusable_is_refused_and_changes_nothing(tmp_path, entry):
    root = _installed_pair(tmp_path, {"name": "urtc-tester", "version": "9.9.8", "entry": entry})
    with pytest.raises(su.UpdateError) as refused:
        su.rollback(root)
    assert refused.value.code == "rollback_target_damaged"
    assert su.current_version(root) == "9.9.9"
    assert su.read_history(root)[-1]["result"] == "refused"


def test_a_rollback_to_a_good_release_moves_current_back(tmp_path):
    root = _installed_pair(tmp_path, {"name": "urtc-tester", "version": "9.9.8", "entry": "run.py"})
    assert su.rollback(root) == "9.9.8"
    assert su.current_version(root) == "9.9.8"
    with pytest.raises(su.UpdateError) as refused:
        su.rollback(root)
    assert refused.value.code == "nothing_to_roll_back"


@pytest.mark.parametrize("text", ["1.2.3\n", "1.2.3\r\n", "1.2.3 "])
def test_a_version_folder_name_with_a_trailing_line_break_or_space_is_not_a_version(text):
    assert su._VERSION.match(text) is None
    assert su.parse_version(text) == (1, 2, 3, 0)  # the readers strip a text they were handed on purpose
