#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Compare the built Beryllium DTB identity with a stock DTB or pinned upstream DTS.

Legacy device diagnostics are retained for investigation only. They are not an
identity authority because their original byte representation was not recorded.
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


def load_upstream_identity(path: Path | None, variant: str | None = None) -> tuple[dict | None, dict | None]:
    if path is None or not path.is_file():
        return None, None
    data = json.loads(path.read_text(encoding="utf-8"))
    source = data.get("upstream_dtb_identity")
    if not isinstance(source, dict):
        return None, None
    selected = source
    if variant:
        selected = source.get("variants", {}).get(variant)
        if not isinstance(selected, dict):
            raise IdentityError(f"{path}: no pinned DTB identity for variant {variant}")
    normalized = {
        key: [str(value) for value in selected.get(key, [])]
        for key in PROPERTIES
    }
    if any(not normalized.get(key) for key in PROPERTIES):
        raise IdentityError(f"{path}: upstream_dtb_identity must contain both root properties")
    provenance = {
        key: selected.get(key, source.get(key)) for key in (
            "source_repository", "source_ref", "common_dtsi_path",
            "common_dtsi_last_commit", "tianma_dts_path",
            "tianma_touchscreen_commit", "common_touchscreen_commit",
        )
    }
    if not provenance["source_repository"] or not provenance["source_ref"]:
        raise IdentityError(f"{path}: upstream DTB identity provenance is incomplete")
    return normalized, provenance


def audit(reference_boot: Path, candidate_dtb: Path,
          reference_manifest: Path | None = None, variant: str | None = None) -> dict:
    if not candidate_dtb.is_file():
        raise IdentityError(f"candidate DTB not found: {candidate_dtb}")

    upstream_ids, upstream_provenance = load_upstream_identity(reference_manifest, variant)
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

    if reference_ids is None and upstream_ids:
        reference_ids = upstream_ids
        reference_source = "pinned-upstream-v6.18-beryllium-dts"

    if reference_ids is None:
        return {
            "result": "BLOCKED_REFERENCE_MISSING",
            "reference_boot": str(reference_boot),
            "candidate_dtb": str(candidate_dtb),
            "reason": "No embedded stock DTB or provenance-pinned upstream Beryllium DTS identity is available.",
            "flash_approval": False,
        }

    if variant and upstream_ids:
        reference_ids = upstream_ids
        reference_source = f"pinned-vendor-board-variant:{variant}"

    candidate_ids = read_identity(candidate_dtb)
    errors = compare_identities(reference_ids, candidate_ids)
    result = "PASS" if not errors else "FAIL"
    return {
        "result": result,
        "reference_boot": str(reference_boot),
        "candidate_dtb": str(candidate_dtb),
        "boot_header_version": header_version,
        "reference_source": reference_source,
        "reference_provenance": upstream_provenance if reference_source.startswith(("pinned-upstream", "pinned-vendor")) else None,
        "reference_dtb_identity": reference_ids,
        "candidate_dtb_identity": candidate_ids,
        "errors": errors,
        "interpretation": (
            f"Candidate root identity exactly matches pinned Beryllium variant {variant or 'default'}."
            if not errors else "Candidate root identity differs from the authoritative reference."
        ),
        "flash_approval": False,
        "limitation": (
            "Identity equality verifies only the root board/MSM ID cells. It does not prove bootloader "
            "DTB selection, DTBO compatibility, panel initialization, AVB trust, or physical boot-to-HOME."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference-boot", type=Path, required=True)
    parser.add_argument("--candidate-dtb", type=Path, required=True)
    parser.add_argument("--reference-manifest", type=Path)
    parser.add_argument("--variant", help="Pinned board-revision identity key")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--allow-missing-reference", action="store_true")
    args = parser.parse_args()
    try:
        report = audit(args.reference_boot, args.candidate_dtb, args.reference_manifest, args.variant)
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
