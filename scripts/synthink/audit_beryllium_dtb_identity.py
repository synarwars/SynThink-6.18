#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Compare built Beryllium DTB boot IDs with the DTB embedded in known-good stock boot.img.

This gate deliberately reports BLOCKED when the stock reference image is absent.
It never substitutes source-declared constants for device evidence.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from inspect_android_bootimg import BootImageError, inspect_image


class IdentityError(ValueError):
    pass


def read_identity(dtb: Path) -> dict[str, list[str]]:
    result = {}
    for prop in ("qcom,board-id", "qcom,msm-id"):
        proc = subprocess.run(
            ["fdtget", "-t", "u", str(dtb), "/", prop],
            check=False, text=True, capture_output=True,
        )
        if proc.returncode:
            raise IdentityError(f"{dtb}: cannot read root {prop}: {proc.stderr.strip()}")
        values = proc.stdout.split()
        if not values:
            raise IdentityError(f"{dtb}: empty root {prop}")
        result[prop] = values
    return result


def compare_identities(reference: dict, candidate: dict) -> list[str]:
    errors = []
    for prop in ("qcom,board-id", "qcom,msm-id"):
        expected = reference.get(prop)
        actual = candidate.get(prop)
        if not expected or not actual:
            errors.append(f"{prop}: missing reference or candidate value")
        elif expected != actual:
            errors.append(f"{prop}: stock={expected}, build={actual}")
    return errors


def audit(reference_boot: Path, candidate_dtb: Path) -> dict:
    if not reference_boot.is_file():
        return {
            "result": "BLOCKED_REFERENCE_MISSING",
            "reference_boot": str(reference_boot),
            "candidate_dtb": str(candidate_dtb),
            "reason": "Known-good stock boot.img is not present; no device-specific DTB identity comparison was performed.",
            "flash_approval": False,
        }
    if not candidate_dtb.is_file():
        raise IdentityError(f"candidate DTB not found: {candidate_dtb}")

    image = reference_boot.read_bytes()
    try:
        inspected = inspect_image(image)
    except (BootImageError, ValueError) as exc:
        raise IdentityError(f"cannot inspect stock boot image: {exc}") from exc
    component = inspected.get("components", {}).get("dtb")
    if not component:
        return {
            "result": "BLOCKED_REFERENCE_DTB_ABSENT",
            "reference_boot": str(reference_boot),
            "candidate_dtb": str(candidate_dtb),
            "boot_header_version": inspected.get("header_version"),
            "reason": "The stock boot image parser found no standalone DTB component; bootloader-selected DTB identity remains unverified.",
            "flash_approval": False,
        }

    start, end = component["offset"], component["end"]
    reference_data = image[start:end]
    with tempfile.NamedTemporaryFile(prefix="beryllium-stock-dtb-", suffix=".dtb") as tmp:
        tmp.write(reference_data)
        tmp.flush()
        reference_ids = read_identity(Path(tmp.name))
    candidate_ids = read_identity(candidate_dtb)
    errors = compare_identities(reference_ids, candidate_ids)
    report = {
        "result": "FAIL" if errors else "PASS",
        "reference_boot": str(reference_boot),
        "candidate_dtb": str(candidate_dtb),
        "boot_header_version": inspected.get("header_version"),
        "stock_dtb_identity": reference_ids,
        "candidate_dtb_identity": candidate_ids,
        "errors": errors,
        "flash_approval": False,
        "limitation": "Matching root IDs do not prove which overlay the bootloader selects or prove physical boot-to-HOME.",
    }
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference-boot", type=Path, required=True)
    parser.add_argument("--candidate-dtb", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--allow-missing-reference", action="store_true")
    args = parser.parse_args()
    try:
        report = audit(args.reference_boot, args.candidate_dtb)
    except (OSError, IdentityError, KeyError, TypeError) as exc:
        report = {"result": "ERROR", "error": str(exc), "flash_approval": False}
    rendered = json.dumps(report, indent=2, sort_keys=True)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    if report["result"] == "PASS":
        return 0
    if report["result"].startswith("BLOCKED_") and args.allow_missing_reference:
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
