#!/usr/bin/env python3
"""Classify previous-boot failure evidence collected from Android recovery."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

FATAL = re.compile(
    r"Kernel panic - not syncing|BUG: unable to handle|Oops:\s|"
    r"watchdog bite|Unable to handle kernel|Unable to handle paging request|"
    r"SError Interrupt|Internal error: Oops",
    re.I,
)


def analyze_failure_evidence(directory: Path) -> dict:
    pstore = directory / "pstore"
    files = sorted(
        path for path in pstore.glob("*")
        if path.is_file() and path.stat().st_size > 0
    ) if pstore.is_dir() else []
    last_kmsg = directory / "last_kmsg.txt"
    if last_kmsg.is_file() and last_kmsg.stat().st_size > 0:
        files.append(last_kmsg)
    if not files:
        return {
            "result": "BLOCKED_NO_PREVIOUS_BOOT_LOG",
            "fatal_signature_found": False,
            "evidence_files": [],
            "note": "No previous-boot pstore/last_kmsg was captured. Recovery dmesg is not a substitute.",
        }

    hits = []
    scanned = []
    for path in files:
        scanned.append(path.name if path.parent == directory else f"pstore/{path.name}")
        for line_no, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if FATAL.search(line):
                hits.append({"file": scanned[-1], "line": line_no, "text": line[:500]})

    if hits:
        result = "FAIL_FATAL_KERNEL_SIGNATURE"
    else:
        result = "INCONCLUSIVE_NO_FATAL_SIGNATURE"
    return {
        "result": result,
        "fatal_signature_found": bool(hits),
        "evidence_files": scanned,
        "fatal_matches": hits[:100],
        "bootanimation_verified": False,
        "homescreen_verified": False,
        "note": "Absence of a panic signature is not proof of a successful boot or of reaching Android HOME.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence_dir", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = analyze_failure_evidence(args.evidence_dir)
    rendered = json.dumps(report, indent=2, sort_keys=True)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return 2 if report["result"] == "BLOCKED_NO_PREVIOUS_BOOT_LOG" else 1 if report["fatal_signature_found"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
