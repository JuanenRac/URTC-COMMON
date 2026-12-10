#!/usr/bin/env python3
# =============================================================================
# URTC-COMMON - tools/vendor_copy_all.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Every copy of the shared code in the repositories of a folder, checked against this repository (tools/vendor_copy.py check).

    python tools/vendor_copy_all.py FOLDER      # FOLDER holds URTC, URTC-FLASHER, ... side by side

It fails when a copy fell behind or was edited by hand, and also when there is nothing to check: a folder without any copy proves nothing.
"""
from __future__ import annotations

import sys
from pathlib import Path

import vendor_copy

SKIP = {"node_modules", ".venv", "build", "dist", ".git"}


def locks(base: Path) -> list[Path]:
    """The folders of the sibling repositories that hold a copy (a lock file)."""
    own = Path(__file__).resolve().parents[1]
    found = []
    for repo in sorted(base.glob("URTC*")):
        if not repo.is_dir() or repo.resolve() == own:
            continue
        for lock in sorted(repo.rglob(vendor_copy.LOCK_NAME)):
            if not SKIP & set(lock.relative_to(repo).parts):
                found.append(lock.parent)
    return found


def problems(base: Path, source: Path) -> list[str]:
    folders = locks(base)
    if not folders:
        return [f"no copy of the shared code under {base}: nothing was compared"]
    return [f"{folder.relative_to(base).as_posix()}: {problem}" for folder in folders for problem in vendor_copy.problems(folder, source)]


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print(__doc__, file=sys.stderr)
        return 2
    base = Path(argv[0]).resolve()
    found = problems(base, Path(__file__).resolve().parents[1])
    for problem in found:
        print(problem, file=sys.stderr)
    print("VENDOR_ALL=PASS" if not found else f"VENDOR_ALL=FAIL {len(found)} problem(s)")
    return 1 if found else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
