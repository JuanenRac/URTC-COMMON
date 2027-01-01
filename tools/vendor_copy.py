#!/usr/bin/env python3
# =============================================================================
# URTC-COMMON - tools/vendor_copy.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Copy parts of URTC-COMMON into another repository, and keep the copies honest.

The other repositories do not depend on URTC-COMMON at run time: the tools are packaged with PyInstaller, the
web app is static and the firmware is built on its own. They carry a COPY, and this tool is what makes a copy
safe to carry:

    python tools/vendor_copy.py sync  TARGET --set python --set vectors   # copy, write the lock file
    python tools/vendor_copy.py refresh TARGET                             # copy again what the lock lists (a copy that fell behind)
    python tools/vendor_copy.py status TARGET                              # what is there and what it is based on
    python tools/vendor_copy.py check  TARGET [--source PATH | --lock-only]

``sync`` copies the files of the chosen sets into TARGET (with LF endings) and writes ``urtc_common.lock.json``
there: the version of URTC-COMMON and the SHA-256 of every file. ``check`` fails when

* a copied file no longer matches the lock (somebody edited a generated file by hand), or
* with a checkout of URTC-COMMON at hand (``--source``, or the checkout this script lives in), a copied file
  differs from the current one (the copy fell behind).

``--as NAME`` gives a single copied file another name (a repository that already keeps the vectors under an
older file name). ``--lock-only`` checks only the first, for a repository that has no checkout of URTC-COMMON beside it.
Nothing here is ever imported by the code that ships: it is a development tool, standard library only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOCK_NAME = "urtc_common.lock.json"
SETS = {
    "python": [
        "src/urtc_common/__init__.py", "src/urtc_common/protocol.py", "src/urtc_common/framing.py", "src/urtc_common/slcan.py",
        "src/urtc_common/transports.py", "src/urtc_common/versioning.py", "src/urtc_common/quick_state.py", "src/urtc_common/conformance.py", "src/urtc_common/bus_health.py", "src/urtc_common/health_info.py",
    ],
    "typescript": ["generated/urtcCanIds.ts"],
    "dangerous_ts": ["generated/dangerousIds.ts"],
    "bus_health_vectors": ["conformance/bus_health_vectors.json"],
    "c": ["generated/urtc_can_ids.h"],
    "vectors": ["conformance/can_vectors.json"],
    "ui": [
        "src/urtc_ui/__init__.py", "src/urtc_ui/languages.py", "src/urtc_ui/status.py", "src/urtc_ui/formatting.py",
    ],
    "tool": ["tools/vendor_copy.py"],
    "tools_catalog": ["src/urtc_common/tools_catalog.py"],
    "tools_ts": ["generated/urtcTools.ts"],
    "tool_panels": ["src/urtc_common/tool_panels.py", "src/urtc_common/tool_panel_model.py"],
    "blackbox": ["src/urtc_common/blackbox.py", "conformance/blackbox_vectors.json"],
    "crash_dump": ["src/urtc_common/crash_dump.py"],
    "rack": ["src/urtc_common/rack_sim.py", "src/urtc_common/rack_status.py", "conformance/rack_vectors.json"],
    "thermal": ["src/urtc_common/thermal_view.py", "conformance/thermal_vectors.json"],
    "rack_c": ["generated/rack_vectors.h"],
    "fuzz": ["src/urtc_common/fuzz.py", "conformance/fuzz_corpus.txt"],
    "virtual_board": ["src/urtc_common/virtual_board.py", "src/urtc_common/safety_policy.py", "src/urtc_common/estop_follow.py", "src/urtc_common/heater_sim.py", "src/urtc_common/heater_model.json", "src/urtc_common/local_build.py"],
    "local_build": ["src/urtc_common/local_build.py"],
    "bus_scenario": ["src/urtc_common/bus_scenario.py"],
    "update": ["src/urtc_common/self_update.py", "src/urtc_common/update_service.py", "src/urtc_common/update_controller.py", "src/urtc_common/launcher.py"],
    "signing": ["src/urtc_common/record_signing.py"],
    "firmware_check": ["src/urtc_common/firmware_check.py", "src/urtc_common/firmware_check_strings.py", "src/urtc_common/firmware_names.py"],
    "update_qt": ["src/urtc_common/update_qt.py", "src/urtc_common/update_strings.py"],
    "update_qml": ["qml/UpdateDialog.qml"],
    "package_tool": ["tools/make_update_package.py"],
    "help": ["src/urtc_common/help_text.py", "src/urtc_common/help_qt.py"],
    "help_qml": ["qml/HelpDialog.qml"],
    "sensor": ["src/urtc_common/sensor_frame.py", "conformance/sensor_vectors.json"],
    "sensor_c": ["generated/sensor_vectors.h"],
    "compat": ["docs/COMPATIBILITY.md"],
    "compat_data": ["src/urtc_common/compat.py", "src/urtc_common/firmware_names.py", "generated/compat.json"],
    "firmware_names_ts": ["generated/firmwareNames.ts"],
    "compat_qt": ["src/urtc_common/compat_qt.py"],
    "compat_qml": ["qml/CompatDialog.qml"],
    "evidence": ["src/urtc_common/evidence.py", "src/urtc_common/evidence_history.py"],
    "release_notes": ["tools/changelog_section.py"],
    "report": ["src/urtc_common/evidence_report.py", "src/urtc_common/evidence_report_strings.py", "src/urtc_common/evidence_report_fonts.py",
               "src/urtc_common/evidence_report_fonts_OFL.txt"],
    "history_qt": ["src/urtc_common/evidence_history_qt.py", "src/urtc_common/evidence_history_strings.py", "src/urtc_common/evidence_report.py",
                   "src/urtc_common/evidence_report_strings.py", "src/urtc_common/evidence_report_fonts.py", "src/urtc_common/evidence_report_fonts_OFL.txt"],
    "history_qml": ["qml/EvidenceHistoryDialog.qml"],
    "tool_ids_c": ["generated/urtc_tool_ids.h"],
    "firmware_base": ["firmware_base/urtc_crc8.h"],
    "firmware_test": ["firmware_base/urtc_test.h"],
    "firmware_frame": ["firmware_base/urtc_frame.h", "firmware_base/urtc_rate_limiter.h"],
    "firmware_ring": ["firmware_base/urtc_ring.h"],
    "firmware_image_header": ["firmware_base/urtc_image_header.h"],
    "firmware_bootloader_auth": ["firmware_base/urtc_ed25519.h", "firmware_base/urtc_ed25519.c", "firmware_base/urtc_auth.h", "firmware_base/urtc_bl_select.h", "firmware_base/urtc_bl_serial.h"],
    "bootloader_auth_c": ["generated/ed25519_vectors.h", "generated/signed_image_vectors.h", "generated/bootloader_select_vectors.h", "generated/bl_serial_vectors.h"],
    "bootloader_auth_test": ["tests/c/test_bootloader_auth.c"],
    "bootloader_auth": ["src/urtc_common/ed25519.py", "src/urtc_common/image_auth.py", "src/urtc_common/bl_select.py",
                        "src/urtc_common/bl_serial.py", "conformance/ed25519_vectors.json", "conformance/signed_image_vectors.json", "conformance/bootloader_select_vectors.json",
                        "conformance/bl_serial_vectors.json"],
    "firmware_downgrade_order": ["firmware_base/urtc_downgrade_order.h"],
    "downgrade_order": ["src/urtc_common/downgrade_order.py"],
    "firmware_key_rotation": ["firmware_base/urtc_key_rotation.h"],
    "key_rotation_c": ["generated/key_rotation_vectors.h"],
    "key_rotation_test": ["tests/c/test_key_rotation.c"],
    "firmware_key_rotation_cmd": ["firmware_base/urtc_key_rotation_cmd.h"],
    "key_rotation_cmd_c": ["generated/key_rotation_command_vectors.h"],
    "key_rotation_cmd_test": ["tests/c/test_key_rotation_cmd.c"],
    "key_rotation_cmd_py": ["src/urtc_common/key_rotation.py", "src/urtc_common/key_rotation_command.py"],
    "firmware_version_compat": ["firmware_base/urtc_version_compat.h"],
    "version_compat_c": ["generated/version_compat_vectors.h"],
    "version_compat": ["src/urtc_common/version_compat.py", "conformance/version_compat_vectors.json"],
    "bl_serial_tool": ["src/urtc_common/ed25519.py", "src/urtc_common/bl_select.py", "src/urtc_common/bl_serial.py"],
    "image_record": ["src/urtc_common/__init__.py", "src/urtc_common/ed25519.py", "src/urtc_common/image_auth.py", "src/urtc_common/image_header.py",
                     "src/urtc_common/image_sig.py"],
    "image_header_c": ["generated/image_header_vectors.h", "generated/image_header_embedded_vectors.h"],
    "image_header_test": ["tests/c/test_image_header.c"],
    "image_header": ["src/urtc_common/image_header.py", "conformance/image_header_vectors.json", "conformance/image_header_embedded_vectors.json"],
    "rate_c": ["generated/rate_vectors.h"],
    "blackbox_c": ["generated/blackbox_vectors.h"],
    "safety_c": ["generated/safety_policy_vectors.h"],
    "estop_c": ["generated/estop_follow_vectors.h"],
    "fw_vectors": ["generated/urtc_fw_vectors.h"],
    "multinode": [
        "src/urtc_common/multinode.py", "src/urtc_common/multinode_sim.py", "src/urtc_common/multinode_host.py",
        "conformance/multinode_vectors.json", "conformance/multinode_scenarios.json",
    ],
    "multinode_c": ["generated/multinode_scenarios.h"],
    "node_monitor": ["src/urtc_common/node_monitor.py"],
    "slave_version": ["conformance/slave_version_vectors.json"],
    "node_picker": [
        "src/urtc_common/node_picker.py", "src/urtc_common/node_picker_strings.py", "src/urtc_common/node_picker_qt.py",
        "conformance/node_picker_vectors.json",
    ],
    "node_picker_qml": ["qml/NodePickerDialog.qml"],
}


def normalized(data: bytes) -> bytes:
    return data.replace(b"\r\n", b"\n")


def digest(data: bytes) -> str:
    return hashlib.sha256(normalized(data)).hexdigest()


def common_version(source: Path) -> str:
    text = (source / "pyproject.toml").read_text(encoding="utf-8")
    match = re.search(r'(?m)^version\s*=\s*"([^"]+)"', text)
    return match.group(1) if match else "unknown"


def find_source(explicit: str | None) -> Path | None:
    for candidate in ([Path(explicit)] if explicit else [HERE.parent]):
        if (candidate / "spec" / "can_protocol.json").is_file():
            return candidate.resolve()
    return None


def read_lock(target: Path) -> dict | None:
    path = target / LOCK_NAME
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None


def target_name(relative: str) -> str:
    """The file keeps its own name inside the target (the package files are not nested)."""
    return Path(relative).name


def sync(source: Path, target: Path, sets: list[str], only: list[str] | None, rename: str | None = None) -> int:
    relatives: list[str] = []
    for name in sets:
        relatives += SETS[name]
    if only:
        relatives = [r for r in relatives if target_name(r) in only]
    if not relatives:
        print("VENDOR=FAIL nothing selected", file=sys.stderr)
        return 1
    if rename is not None and len(relatives) != 1:
        print("VENDOR=FAIL --as needs exactly one file selected", file=sys.stderr)
        return 1
    previous = read_lock(target) or {"files": {}}
    files = dict(previous.get("files", {}))
    target.mkdir(parents=True, exist_ok=True)
    for relative in relatives:
        data = normalized((source / relative).read_bytes())
        name = rename or target_name(relative)
        (target / name).write_bytes(data)
        files[name] = {"from": relative, "sha256": digest(data)}
        print(f"copied {relative} -> {name}")
    # a partial sync does not make the files it left behind new: the lock keeps the older version until they are all current
    behind = any(not (source / entry["from"]).is_file() or digest(normalized((source / entry["from"]).read_bytes())) != entry["sha256"] for entry in files.values())
    version = previous.get("urtc_common_version") if behind else common_version(source)
    lock = {"format": 1, "urtc_common_version": version, "files": dict(sorted(files.items()))}
    (target / LOCK_NAME).write_bytes((json.dumps(lock, indent=2) + "\n").encode("utf-8"))
    print(f"wrote {LOCK_NAME} (urtc-common {lock['urtc_common_version']}, {len(files)} files)")
    return 0


def refresh(source: Path, target: Path) -> int:
    """Copy again every file the lock of TARGET lists, from where the lock says it came from (a copy that fell behind)."""
    previous = read_lock(target)
    if previous is None:
        print(f"VENDOR=FAIL {target}: no {LOCK_NAME}", file=sys.stderr)
        return 1
    files = {}
    for name, entry in previous["files"].items():
        origin = source / entry["from"]
        if not origin.is_file():
            print(f"VENDOR=FAIL {entry['from']} no longer exists in URTC-COMMON", file=sys.stderr)
            return 1
        data = normalized(origin.read_bytes())
        (target / name).write_bytes(data)
        files[name] = {"from": entry["from"], "sha256": digest(data)}
        print(f"copied {entry['from']} -> {name}")
    lock = {"format": 1, "urtc_common_version": common_version(source), "files": dict(sorted(files.items()))}
    (target / LOCK_NAME).write_bytes((json.dumps(lock, indent=2) + "\n").encode("utf-8"))
    print(f"wrote {LOCK_NAME} (urtc-common {lock['urtc_common_version']}, {len(files)} files)")
    return 0


def problems(target: Path, source: Path | None) -> list[str]:
    lock = read_lock(target)
    if lock is None:
        return [f"{target}: no {LOCK_NAME}: this folder was not written by vendor_copy.py sync"]
    found: list[str] = []
    for name, entry in lock["files"].items():
        path = target / name
        if not path.is_file():
            found.append(f"{name}: listed in the lock but missing")
            continue
        if digest(path.read_bytes()) != entry["sha256"]:
            found.append(f"{name}: edited by hand (it no longer matches the lock); regenerate it with sync, never edit it")
            continue
        if source is not None:
            origin = source / entry["from"]
            if not origin.is_file():
                found.append(f"{name}: {entry['from']} no longer exists in URTC-COMMON")
            elif digest(origin.read_bytes()) != entry["sha256"]:
                found.append(f"{name}: behind URTC-COMMON {common_version(source)} (it was copied from {lock['urtc_common_version']}); run sync again")
    return found


def _keep_min_common(code: int, target: Path) -> int:
    """After a copy was written, bring the ``min_common`` of the manifest of the repository to the oldest copy it carries (tools/min_common.py, when it sits next to this file)."""
    if code != 0 or not (HERE / "min_common.py").is_file():
        return code
    repo = next((folder for folder in [target.resolve(), *target.resolve().parents] if (folder / "urtc.project.json").is_file()), None)
    if repo is not None:
        sys.path.insert(0, str(HERE))
        try:
            import min_common
            if min_common.apply(repo):
                print(f"min_common of {repo.name} updated")
        finally:
            sys.path.remove(str(HERE))
    return code


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("sync", "refresh", "status", "check"):
        command = sub.add_parser(name)
        command.add_argument("target", help="the folder inside the other repository that holds the copy")
        command.add_argument("--source", help="a checkout of URTC-COMMON (default: the one this script is in)")
        if name == "sync":
            command.add_argument("--set", dest="sets", action="append", choices=sorted(SETS), required=True)
            command.add_argument("--only", action="append", help="copy only the files with these names")
            command.add_argument("--as", dest="rename", help="the name of the copy, when exactly one file is selected (for a copy that keeps an older name)")
        if name == "check":
            command.add_argument("--lock-only", action="store_true", help="compare with the lock file only")
    args = parser.parse_args(argv)
    target = Path(args.target)
    source = find_source(args.source)
    if args.command == "sync":
        if source is None:
            print("VENDOR=FAIL no checkout of URTC-COMMON found (use --source)", file=sys.stderr)
            return 1
        return _keep_min_common(sync(source, target, args.sets, args.only, args.rename), target)
    if args.command == "refresh":
        if source is None:
            print("VENDOR=FAIL no checkout of URTC-COMMON found (use --source)", file=sys.stderr)
            return 1
        return _keep_min_common(refresh(source, target), target)
    if args.command == "status":
        lock = read_lock(target)
        if lock is None:
            print(f"{target}: no lock file")
            return 1
        print(f"{target}: copied from urtc-common {lock['urtc_common_version']}")
        for line in problems(target, source) or ["every file matches the lock" + (" and the checkout" if source else "")]:
            print(f"  {line}")
        return 0
    found = problems(target, None if args.lock_only else source)
    if args.lock_only is False and source is None:
        print("VENDOR_CHECK=FAIL no checkout of URTC-COMMON to compare with (use --source or --lock-only)", file=sys.stderr)
        return 1
    if found:
        print("\n".join(found), file=sys.stderr)
        print(f"VENDOR_CHECK=FAIL {len(found)} problem(s)", file=sys.stderr)
        return 1
    print("VENDOR_CHECK=PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
