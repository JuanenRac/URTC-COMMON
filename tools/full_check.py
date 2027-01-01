#!/usr/bin/env python3
# =============================================================================
# URTC-COMMON - tools/full_check.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The whole test suite on a PC that has everything, where a test that is skipped is a failure.

The CI of this repository sees only this repository and has no PySide6, so the tests of the windows and the comparisons with the
firmware and the programs skip there. This run is the one that executes them: keep the other URTC repositories next to this one
(or name the folder in ``URTC_WORKSPACE``), install PySide6 and start it.

    python tools/full_check.py              # fails on a failed test and on a skipped one
    python tools/full_check.py -k siblings  # any other argument goes to pytest
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ElementTree
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def skipped_in(report: Path) -> list[str]:
    """``test: why`` for every test of a JUnit report that did not run."""
    found = []
    for case in ElementTree.parse(report).getroot().iter("testcase"):
        skip = case.find("skipped")
        if skip is not None:
            name = "::".join(part for part in (case.get("classname"), case.get("name")) if part)
            found.append(f"{name}: {skip.get('message', '')}")
    return found


def main(argv: list[str] | None = None) -> int:
    with tempfile.TemporaryDirectory() as folder:
        report = Path(folder) / "report.xml"
        code = subprocess.run([sys.executable, "-m", "pytest", "-q", f"--junitxml={report}", *(sys.argv[1:] if argv is None else argv)], cwd=ROOT).returncode
        skipped = skipped_in(report) if report.is_file() else ["no report was written"]
    for line in skipped:
        print(f"SKIPPED {line}")
    if code or skipped:
        print(f"FULL_CHECK=FAIL pytest returned {code}, {len(skipped)} not run", file=sys.stderr)
        return 1
    print("FULL_CHECK=PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
