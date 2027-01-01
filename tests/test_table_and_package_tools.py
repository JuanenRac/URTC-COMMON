# =============================================================================
# URTC-COMMON - the tools that write tables, packages and copies
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""A refresh with half the family beside it, a clone inside a folder called ``build``, a second package of the same files and a
copy of one file: none of them may lose rows, check nothing, change bytes or call old copies new."""
from __future__ import annotations

import importlib.util
import json
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _tool(name: str, root: Path = ROOT):
    sys.path.insert(0, str(ROOT / "tools"))
    sys.path.insert(0, str(ROOT / "src"))
    spec = importlib.util.spec_from_file_location(f"tool_{name}_{id(root)}", root / "tools" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_a_refresh_keeps_the_rows_of_the_repositories_that_are_not_there(tmp_path, capsys):
    for name, listed in (("compat_table", "versions.json"), ("status_table", "status.json")):
        tool = _tool(name)
        current = ROOT / "spec" / listed
        before = [p["repo"] for p in json.loads(current.read_text(encoding="utf-8"))["projects"]]
        merged = tool.keep_missing_rows({"projects": []}, current, [row[0] for row in tool.REPOS])
        assert [p["repo"] for p in merged["projects"]] == before
        assert "WARNING" in capsys.readouterr().err


def test_the_status_table_says_what_the_bench_did_not_cover():
    tool = _tool("status_table")
    clauses = tool.pending_clauses("Firmware (a populated board has been run on the bench; of the heads that can burn only the soldering iron was tried, and no record says which version ran).")
    assert any("soldering iron" in c for c in clauses) and any("no record says" in c for c in clauses)
    row = next(p for p in tool.load()["projects"] if p["repo"] == "URTC")
    assert row["evidence"] == "bench" and not any("no populated board" in c for c in row["pending"])


def test_a_clone_inside_a_folder_called_build_is_still_checked(tmp_path, monkeypatch, capsys):
    tool = _tool("build_test")
    clone = tmp_path / "build" / "clone"
    clone.mkdir(parents=True)
    (clone / "module.py").write_text("x = 1\n", encoding="utf-8")
    monkeypatch.setattr(tool, "ROOT", clone)
    tool.compile_python_sources()
    assert "files=1" in capsys.readouterr().out


def test_the_linux_package_is_the_same_bytes_a_second_later(tmp_path):
    tool = _tool("make_update_package")
    (tmp_path / "app.py").write_text("print('x')\n", encoding="utf-8")
    first = tool.build_archive(tmp_path, [Path("app.py")], {"app": "x"}, "linux-x64")
    time.sleep(1.1)
    assert tool.build_archive(tmp_path, [Path("app.py")], {"app": "x"}, "linux-x64") == first


def test_copying_one_file_does_not_make_the_old_copies_new(tmp_path):
    tool = _tool("vendor_copy")
    source = tmp_path / "source"
    shutil.copytree(ROOT / "src", source / "src")
    (source / "spec").mkdir()
    target = tmp_path / "copy"
    version = {"value": "1.0.0"}
    tool.common_version = lambda _source: version["value"]
    relatives = tool.SETS["python"]
    assert tool.sync(source, target, ["python"], None) == 0
    (source / relatives[1]).write_bytes(b"# changed\n")
    version["value"] = "1.1.0"
    assert tool.sync(source, target, ["python"], [Path(relatives[0]).name]) == 0
    assert tool.read_lock(target)["urtc_common_version"] == "1.0.0"
    assert tool.sync(source, target, ["python"], None) == 0
    assert tool.read_lock(target)["urtc_common_version"] == "1.1.0"
