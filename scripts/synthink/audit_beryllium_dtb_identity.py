#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Compare built Beryllium DTB identity with stock-image or recorded device evidence.

A stock boot header v1 has no DTB component field. In that case this audit can
compare against explicitly recorded legacy device diagnostics, but it labels
that evidence source and never treats it as an embedded-DTB extraction.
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


PROPERTIES = ("qcom,board-id", "qcom,msm-id")


def read_identity(dtb: Path) -> dict[str, list[str]]:
    result = {}
    for prop in PROPERTIES:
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
    for prop in PROPERTIES:
        expected = reference.get(prop)
        actual = candidate.get(prop)
        if not expected or not actual:
            errors.append(f"{prop}: missing reference or candidate value")
        elif expected != actual:
            errors.append(f"{prop}: reference={expected}, build={actual}")
    return errors


def byte_swap_identity(identity: dict) -> dict:
    """Return 32-bit byte-swapped values as a diagnostic, never as a pass rule.

    This detects values copied from little-endian host-word dumps of big-endian
    FDT cells. It does not establish how the original device diagnostic was
    collected and must not be used to rewrite or approve a DTB.
    """
    swapped = {}
    for prop in PROPERTIES:
        values = identity.get(prop, [])
        converted = []
        for value in values:
            number = int(value, 10)
            if number < 0 or number > 0xffffffff:
                raise IdentityError(f"{prop}: value outside uint32 range: {value}")
            converted.append(str(int.from_bytes(number.to_bytes(4, "big"), "little")))
        swapped[prop] = converted
    return swapped


def load_manifest_identity(path: Path | None) -> tuple[dict | None, str | None]:
    if path is None or not path.is_file():
        return None, None
    data = json.loads(path.read_text(encoding="utf-8"))
    identity = data.get("device", {}).get("observed_dtb_identity")
    if not isinstance(identity, dict):
        return None, None
    normalized = {key: [str(value) for value in values]
                  for key, values in identity.items() if key in PROPERTIES}
    if any(not normalized.get(key) for key in PROPERTIES):
        raise IdentityError(f"{path}: observed_dtb_identity must contain both root properties")
    return normalized, "recorded-device-diagnostics"


def audit(reference_boot: Path, candidate_dtb: Path,
          reference_manifest: Path | None = None) -> dict:
    if not candidate_dtb.is_file():
        raise IdentityError(f"candidate DTB not found: {candidate_dtb}")

    manifest_ids, manifest_source = load_manifest_identity(reference_manifest)
    reference_ids = None
    reference_source = None
    header_version = None

    if reference_boot.is_file():
        image = reference_boot.read_bytes()
        try:
            inspected = inspect_image(image)
        except (BootImageError, ValueError) as exc:
            raise IdentityError(f"cannot inspect stock boot image: {exc}") from exc
        header_version = inspected.get("header_version")
        component = inspected.get("components", {}).get("dtb")
        if component:
            start, end = component["offset"], component["end"]
            with tempfile.NamedTemporaryFile(prefix="beryllium-stock-dtb-", suffix=".dtb") as tmp:
                tmp.write(image[start:end])
                tmp.flush()
                reference_ids = read_identity(Path(tmp.name))
            reference_source = "dtb-embedded-in-stock-boot-image"
        elif manifest_ids:
            reference_ids, reference_source = manifest_ids, manifest_source
        else:
            return {
                "result": "BLOCKED_REFERENCE_DTB_ABSENT",
                "reference_boot": str(reference_boot),
                "candidate_dtb": str(candidate_dtb),
                "boot_header_version": header_version,
                "reason": "Stock boot image has no header-declared DTB component and no recorded device DTB identity was supplied.",
                "flash_approval": False,
            }
    elif manifest_ids:
        reference_ids, reference_source = manifest_ids, manifest_source
    else:
        return {
            "result": "BLOCKED_REFERENCE_MISSING",
            "reference_boot": str(reference_boot),
            "candidate_dtb": str(candidate_dtb),
            "reason": "Neither a stock boot image nor recorded device DTB identity is available.",
            "flash_approval": False,
        }

    candidate_ids = read_identity(candidate_dtb)
    errors = compare_identities(reference_ids, candidate_ids)
    byte_swapped_reference_ids = byte_swap_identity(reference_ids)
    byte_swapped_match = bool(errors) and not compare_identities(
        byte_swapped_reference_ids, candidate_ids
    )
    result = "PASS" if not errors else (
        "REVIEW_BYTE_ORDER" if byte_swapped_match else "FAIL"
    )
    return {
        "result": result,
        "reference_boot": str(reference_boot),
        "candidate_dtb": str(candidate_dtb),
        "boot_header_version": header_version,
        "reference_source": reference_source,
        "reference_dtb_identity": reference_ids,
        "candidate_dtb_identity": candidate_ids,
        "reference_identity_byte_swapped_diagnostic": byte_swapped_reference_ids,
        "byte_swapped_reference_matches_candidate": byte_swapped_match,
        "errors": errors,
        "interpretation": (
            "The recorded values become an exact match after 32-bit byte swapping. "
            "This is consistent with values copied from a little-endian host-word "
            "dump of big-endian FDT cells, but the original diagnostic command is "
            "not recorded; confirm its collection method before changing the manifest."
            if byte_swapped_match else
            "No exact or byte-swapped identity match was found."
        ),
        "flash_approval": False,
        "limitation": "Neither raw nor byte-swapped identity equality alone proves bootloader DTB selection, panel initialization or physical boot-to-HOME.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference-boot", type=Path, required=True)
    parser.add_argument("--candidate-dtb", type=Path, required=True)
    parser.add_argument("--reference-manifest", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--allow-missing-reference", action="store_true")
    args = parser.parse_args()
    try:
        report = audit(args.reference_boot, args.candidate_dtb, args.reference_manifest)
    except (OSError, IdentityError, KeyError, TypeError, json.JSONDecodeError) as exc:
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
