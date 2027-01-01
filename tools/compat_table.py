#!/usr/bin/env python3
# =============================================================================
# URTC-COMMON - tools/compat_table.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The compatibility table of a release (protocol, firmware, programs) made from spec/versions.json.

``spec/versions.json`` records which version of every project of the family was current, which version of the protocol it
speaks and which copy of this repository's shared code it carries. The table that goes into the body of a release and into
``docs/COMPATIBILITY.md`` is generated from it, so it is never typed by hand.

    python tools/compat_table.py --refresh      # read the manifests of the repositories next to this one into spec/versions.json
    python tools/compat_table.py --write        # write docs/COMPATIBILITY.md
    python tools/compat_table.py --check        # fail when the file is out of date, or the protocol version differs from the spec
    python tools/compat_table.py --check --siblings   # also fail when spec/versions.json or a copy of the table lags behind the repositories next to this one
    python tools/compat_table.py --markdown     # print the table (for a release body)
    python tools/compat_table.py --set REPO=X.Y.Z    # write the row of one project before its version is raised

Raising a version: write its row first (--set), copy the table into the repository (tools/vendor_copy.py), then raise the version.
tools/changelog_section.py --compat refuses the notes of a release whose row names another version.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSIONS = ROOT / "spec" / "versions.json"
PROTOCOL = ROOT / "spec" / "can_protocol.json"
OUT = ROOT / "docs" / "COMPATIBILITY.md"
DATA_OUT = ROOT / "generated" / "compat.json"
BANNER = "GENERATED from spec/versions.json by tools/compat_table.py - do not edit by hand."
REPOS = (
    ("URTC", "Tool head firmware", "firmware"), ("URTC-FLASHER", "Flasher", "program"), ("URTC-GATEWAY", "Gateway in front of the bus", "program"), ("URTC-TESTER", "Tester", "program"),
    ("URTC-WEB-STUDIO", "Web studio", "program"), ("URTC-UPDATER", "Updater", "program"), ("URTC-SMART-RACK", "Smart rack", "firmware"),
    ("URTC-VISION-TOOL", "Vision tool", "firmware"), ("URTC-DOCS", "Documentation generator", "program"), ("URTC-DEVTOOLS", "Shared tools", "library"), ("URTC-COMMON", "Shared protocol and code", "library"),
)


# A repository carries several copies of the shared code, each with its own lock file, and they are refreshed one at a time. The one that answers "which shared
# code does this project run" is the copy of the code that speaks the protocol; texts, dialogs, test vectors and tools do not say it.
CODE_LOCKS = {
    "URTC": "src/common", "URTC-FLASHER": "urtc_can", "URTC-GATEWAY": "src/urtc_gateway", "URTC-TESTER": "urtc_can", "URTC-WEB-STUDIO": "src/lib/generated",
    "URTC-UPDATER": "src/urtc_updater/urtc_pkg", "URTC-SMART-RACK": "src", "URTC-VISION-TOOL": "src",
}


# Repositories that carry no protocol code: the shared tools of the family keep older copies of other parts of URTC-COMMON for their own tests, which do not say
# which shared code the project runs, so its row shows none.
NO_PROTOCOL_CODE = {"URTC-DEVTOOLS"}


def load() -> dict:
    return json.loads(VERSIONS.read_text(encoding="utf-8"))


def _lock_version(lock: Path) -> str | None:
    try:
        return json.loads(lock.read_text(encoding="utf-8")).get("urtc_common_version")
    except (OSError, ValueError, AttributeError):
        return None


def _order(version: str) -> tuple:
    return tuple(int(part) if part.isdecimal() else 0 for part in version.split("."))


def common_version_of(repo_dir: Path, repo: str | None = None) -> str | None:
    """The version of URTC-COMMON a repository runs: the one of the lock of its protocol code (CODE_LOCKS). A repository that is not listed there, or that does
    not have that lock, gets the oldest of the copies it carries: never a newer version than something in it really is."""
    named = CODE_LOCKS.get(repo or repo_dir.name)
    if named and (repo_dir / named / "urtc_common.lock.json").is_file():
        return _lock_version(repo_dir / named / "urtc_common.lock.json")
    found = []
    for lock in repo_dir.rglob("urtc_common.lock.json"):
        if any(part in {"node_modules", ".venv", "build", "dist"} for part in lock.relative_to(repo_dir).parts):
            continue
        version = _lock_version(lock)
        if version:
            found.append(version)
    return min(found, key=_order) if found else None


def refresh(base: Path) -> dict:
    protocol = json.loads(PROTOCOL.read_text(encoding="utf-8"))["protocol_version"]
    projects = []
    for repo, title, kind in REPOS:
        manifest = base / repo / "urtc.project.json"
        if not manifest.is_file():
            continue
        data = json.loads(manifest.read_text(encoding="utf-8"))
        entry = {"repo": repo, "title": title, "kind": kind, "version": data["version"]}
        comps = data.get("components") or []
        if comps:
            entry["components"] = [{"name": c["name"], "version": c["version"]} for c in comps]
        carried = data["version"] if repo == "URTC-COMMON" else None if repo in NO_PROTOCOL_CODE else common_version_of(base / repo, repo)
        if carried:
            entry["common"] = carried
        projects.append(entry)
    return {"format": 1, "protocol_version": protocol, "projects": projects}


def set_version(doc: dict, assignment: str) -> dict:
    """The document with the version of one listed project replaced (`REPO=X.Y.Z`); URTC-COMMON also carries its own copy."""
    repo, _, version = assignment.partition("=")
    if not re.fullmatch(r"\d+(\.\d+){2,3}", version):
        raise ValueError(f"{assignment}: expected REPO=X.Y.Z")
    for project in doc["projects"]:
        if project["repo"] == repo:
            project["version"] = version
            if repo == "URTC-COMMON":
                project["common"] = version
            return doc
    raise ValueError(f"{repo} is not listed in spec/versions.json")


def keep_missing_rows(fresh: dict, current: Path, order: list[str]) -> dict:
    """``fresh`` plus the rows of ``current`` whose repository was not found: a partial checkout never drops a project from the table."""
    if not current.is_file():
        return fresh
    found = {p["repo"] for p in fresh["projects"]}
    kept = [p for p in json.loads(current.read_text(encoding="utf-8"))["projects"] if p["repo"] in order and p["repo"] not in found]
    for project in kept:
        print(f"WARNING {project['repo']} is not beside this repository: its row of spec/versions.json is kept as it was", file=sys.stderr)
    fresh["projects"] = sorted(fresh["projects"] + kept, key=lambda p: order.index(p["repo"]))
    return fresh


def render(doc: dict) -> str:
    lines = [f"<!-- {BANNER} -->", "", "## Compatibility", "",
             f"Protocol version **{doc['protocol_version']}** (identifiers, layouts and magic payloads of `spec/can_protocol.json`).", "",
             "| Project | Kind | Version | Shared code |", "|---|---|---|---|"]
    for p in doc["projects"]:
        version = p["version"]
        if p.get("components"):
            version += " (" + ", ".join(f"{c['name'].replace('URTC_', '').replace('_', ' ').lower()} {c['version']}" for c in p["components"]) + ")"
        lines.append(f"| {p['title']} (`{p['repo']}`) | {p['kind']} | {version} | {p.get('common', '-')} |")
    lines += ["", "Every project listed speaks the protocol version above; \"Shared code\" is the version of URTC-COMMON that the protocol code of the project is a checked copy of "
              "(its other copies, such as texts and dialogs, are refreshed on their own).", ""]
    return "\n".join(lines)


def render_data(doc: dict) -> str:
    """The machine-readable matrix the programs carry (the same document as spec/versions.json)."""
    return json.dumps(doc, indent=2) + "\n"


def stale_copies(doc: dict, base: Path) -> list[str]:
    """The copies of the table (and of its data) that the repositories next to this one carry and that are not the current ones."""
    current = {"docs/COMPATIBILITY.md": render(doc), "generated/compat.json": render_data(doc)}
    problems = []
    for repo, _title, _kind in REPOS:
        if repo == "URTC-COMMON":
            continue
        for lock in sorted((base / repo).rglob("urtc_common.lock.json")):
            if any(part in {"node_modules", ".venv", "build", "dist"} for part in lock.relative_to(base / repo).parts):
                continue
            try:
                files = json.loads(lock.read_text(encoding="utf-8")).get("files", {})
            except (OSError, ValueError):
                problems.append(f"{repo}: {lock.relative_to(base / repo).as_posix()} cannot be read")
                continue
            for name, entry in files.items():
                wanted = current.get(entry.get("from"))
                if wanted is None:
                    continue
                copy = lock.parent / name
                if not copy.is_file() or copy.read_bytes().decode("utf-8", errors="replace").replace("\r\n", "\n") != wanted:
                    problems.append(f"{repo}: {copy.relative_to(base / repo).as_posix()} is an old copy (run tools/vendor_copy.py refresh)")
    return problems


def check(doc: dict, siblings: Path | None) -> list[str]:
    problems = []
    protocol = json.loads(PROTOCOL.read_text(encoding="utf-8"))["protocol_version"]
    if doc["protocol_version"] != protocol:
        problems.append(f"protocol_version is {doc['protocol_version']} but the specification says {protocol}")
    if not OUT.is_file() or OUT.read_bytes().decode("utf-8") != render(doc):
        problems.append("docs/COMPATIBILITY.md is out of date (run python tools/compat_table.py --write)")
    if not DATA_OUT.is_file() or DATA_OUT.read_bytes().decode("utf-8") != render_data(doc):
        problems.append("generated/compat.json is out of date (run python tools/compat_table.py --write)")
    if siblings is not None:
        live = {p["repo"]: p for p in refresh(siblings)["projects"]}
        for p in doc["projects"]:
            if p["repo"] in live and live[p["repo"]] != p:
                now = live[p["repo"]]
                problems.append(f"{p['repo']}: spec/versions.json says {p['version']} with shared code {p.get('common', '-')}, "
                                f"the repository says {now['version']} with {now.get('common', '-')} (run --refresh)")
        listed = {p["repo"] for p in doc["projects"]}
        problems += [f"{repo} is next to this repository and not in spec/versions.json (run --refresh)" for repo in live if repo not in listed]
        if not set(live) - {"URTC-COMMON"}:
            problems.append(f"no other repository of the family in {siblings}: nothing was compared")
        problems += stale_copies(doc, siblings)
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--refresh", action="store_true")
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--siblings", action="store_true", help="with --check: compare with the repositories next to this one")
    parser.add_argument("--markdown", action="store_true")
    parser.add_argument("--set", dest="rows", action="append", default=[], metavar="REPO=VERSION", help="write the row of a project before its version is raised")
    args = parser.parse_args(argv)
    if args.refresh:
        doc = keep_missing_rows(refresh(ROOT.parent), VERSIONS, [row[0] for row in REPOS])
        VERSIONS.write_bytes((json.dumps(doc, indent=2) + "\n").encode("utf-8"))
        print("wrote spec/versions.json")
    doc = load()
    if args.rows:
        try:
            for assignment in args.rows:
                set_version(doc, assignment)
        except ValueError as error:
            print(f"COMPAT=FAIL {error}", file=sys.stderr)
            return 1
        VERSIONS.write_bytes((json.dumps(doc, indent=2) + "\n").encode("utf-8"))
        print("wrote spec/versions.json")
    if args.write or args.refresh or args.rows:
        OUT.write_bytes(render(doc).encode("utf-8"))
        DATA_OUT.write_bytes(render_data(doc).encode("utf-8"))
        print("wrote docs/COMPATIBILITY.md and generated/compat.json")
    if args.markdown:
        sys.stdout.write(render(doc))
    if args.check:
        problems = check(doc, ROOT.parent if args.siblings else None)
        if problems:
            print("COMPAT=FAIL " + "; ".join(problems), file=sys.stderr)
            return 1
        print("COMPAT=PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
