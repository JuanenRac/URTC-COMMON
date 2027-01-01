# =============================================================================
# URTC-COMMON - tests/test_copies_and_generated_lists.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Which copy says the shared code a project runs, the check of every copy at once, the nightly that must fail when it cannot compare, and the generated lists
of dangerous identifiers."""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest
from conftest import workspace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "src"))

import compat_table  # noqa: E402
import vendor_copy  # noqa: E402
import vendor_copy_all  # noqa: E402

from urtc_common import protocol  # noqa: E402
from urtc_common.dangerous_ids import dangerous_reason  # noqa: E402


def _lock(folder: Path, version: str) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "urtc_common.lock.json").write_text(json.dumps({"urtc_common_version": version, "files": {}}), encoding="utf-8")


def test_the_lock_of_the_protocol_code_answers_whatever_sorts_first(tmp_path):
    repo = tmp_path / "URTC-FLASHER"
    _lock(repo / "assets" / "qml", "0.3.0")
    _lock(repo / "docs", "0.3.9")
    _lock(repo / "urtc_can", "0.3.5")
    assert compat_table.common_version_of(repo) == "0.3.5"


def test_without_a_named_lock_the_oldest_copy_answers(tmp_path):
    repo = tmp_path / "URTC-OTHER"
    _lock(repo / "a", "0.3.10")
    _lock(repo / "b", "0.3.9")
    _lock(repo / "node_modules" / "x", "0.0.1")
    assert compat_table.common_version_of(repo) == "0.3.9"
    assert compat_table.common_version_of(tmp_path / "URTC-EMPTY") is None


def test_the_shared_tools_row_names_no_protocol_code(tmp_path):
    shared = tmp_path / "URTC-DEVTOOLS"
    shared.mkdir()
    (shared / "urtc.project.json").write_text(json.dumps({"version": "0.1.1"}), encoding="utf-8")
    _lock(shared / "tools", "0.1.9")
    row = [p for p in compat_table.refresh(tmp_path)["projects"] if p["repo"] == "URTC-DEVTOOLS"]
    assert row == [{"repo": "URTC-DEVTOOLS", "title": "Shared tools", "kind": "library", "version": "0.1.1"}]


@pytest.mark.parametrize("repo", sorted(compat_table.CODE_LOCKS))
def test_the_named_lock_exists_in_the_repository(repo):
    folder = workspace() / repo
    if not folder.is_dir():
        pytest.skip(f"{repo} is not checked out next to this repository")
    assert (folder / compat_table.CODE_LOCKS[repo] / "urtc_common.lock.json").is_file()


def test_every_copy_is_checked_and_one_that_fell_behind_is_named(tmp_path):
    target = tmp_path / "URTC-FLASHER" / "urtc_can"
    assert vendor_copy.sync(ROOT, target, ["dangerous_ts"], None) == 0
    assert vendor_copy_all.problems(tmp_path, ROOT) == []
    lock = json.loads((target / "urtc_common.lock.json").read_text(encoding="utf-8"))
    (target / "dangerousIds.ts").write_bytes(b"old\n")
    lock["files"]["dangerousIds.ts"]["sha256"] = vendor_copy.digest(b"old\n")
    (target / "urtc_common.lock.json").write_text(json.dumps(lock), encoding="utf-8")
    found = vendor_copy_all.problems(tmp_path, ROOT)
    assert len(found) == 1 and "behind URTC-COMMON" in found[0] and found[0].startswith("URTC-FLASHER/urtc_can")
    assert vendor_copy_all.main([str(tmp_path)]) == 1


def test_a_folder_without_copies_is_not_a_pass(tmp_path):
    assert "nothing was compared" in vendor_copy_all.problems(tmp_path, ROOT)[0]


def test_the_nightly_fails_when_a_repository_cannot_be_fetched_and_checks_the_copies():
    text = (ROOT / ".github" / "workflows" / "nightly.yml").read_text(encoding="utf-8")
    assert "::warning::could not fetch" not in text
    assert 'missing="${missing} ${repository}"' in text and "exit 1" in text
    assert "tools/vendor_copy_all.py .." in text


def test_the_generated_lists_follow_the_rule_of_the_dangerous_identifiers():
    found = importlib.util.spec_from_file_location("urtc_generate_constants_for_lists", ROOT / "tools" / "generate_constants.py")
    generator = importlib.util.module_from_spec(found)
    found.loader.exec_module(generator)
    lists = generator.dangerous_id_lists(generator.load_spec())
    board_only, confirmed = set(lists["board_only"]), set(lists["bootloader"]) | set(lists["memory"])
    assert board_only == {can_id for can_id, info in protocol.MESSAGES.items() if info["direction"] == "board_to_host"}
    assert confirmed == {can_id for can_id in protocol.MESSAGES if can_id not in board_only and dangerous_reason(can_id, protocol.MESSAGES)}
    assert not set(lists["bootloader"]) & set(lists["memory"])
    assert {0x1AC, 0x1AE} <= set(lists["memory"]) and {0x220, 0x7EA, 0x7EE} <= set(lists["bootloader"])
