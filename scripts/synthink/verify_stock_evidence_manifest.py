#!/usr/bin/env python3
"""Validate Beryllium stock boot-chain evidence without approving a flash.

A valid manifest can still be BLOCKED: schema/integrity success is deliberately
separate from boot-chain readiness and physical boot acceptance.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path


class ManifestError(ValueError):
    pass


def _need(condition: bool, message: str) -> None:
    if not condition:
        raise ManifestError(message)


def validate_manifest(data: dict) -> dict:
    _need(isinstance(data, dict), "manifest root must be an object")
    _need(data.get("schema_version") == 1, "schema_version must be 1")
    device = data.get("device")
    _need(isinstance(device, dict), "device object is required")
    _need(device.get("codename") == "beryllium", "device codename must be beryllium")
    _need(device.get("model") == "POCO F1", "device model must be POCO F1")
    _need(bool(device.get("running_kernel")), "running_kernel is required")

    partitions = data.get("partitions")
    _need(isinstance(partitions, dict), "partitions object is required")
    # The supplied Arrow ROM package contains boot.img + vbmeta.img; a
    # separate dtbo.img is not a required distributable. Keep any raw DTBO
    # partition metadata optional and diagnostic-only.
    for name in ("boot", "vbmeta"):
        item = partitions.get(name)
        _need(isinstance(item, dict), f"partition metadata missing: {name}")
        _need(str(item.get("by_name", "")).startswith("/dev/block/"), f"{name}.by_name is invalid")
        _need(isinstance(item.get("bytes"), int) and item["bytes"] > 0,
              f"{name}.bytes must be a positive integer")
    if "dtbo" in partitions:
        item = partitions["dtbo"]
        _need(isinstance(item, dict), "partitions.dtbo must be an object when present")
        _need(str(item.get("by_name", "")).startswith("/dev/block/"),
              "partitions.dtbo.by_name is invalid when present")

    images = data.get("images")
    _need(isinstance(images, dict), "images object is required")
    blockers = []
    for name in ("boot", "vbmeta"):
        item = images.get(name)
        _need(isinstance(item, dict), f"image metadata missing: {name}")
        digest = item.get("sha256", "")
        _need(bool(re.fullmatch(r"[0-9a-f]{64}", digest)),
              f"{name}.sha256 must be a lowercase SHA-256 digest")
    if "dtbo" in images:
        item = images["dtbo"]
        _need(isinstance(item, dict), "images.dtbo must be an object when present")
        digest = item.get("sha256", "")
        _need(bool(re.fullmatch(r"[0-9a-f]{64}", digest)),
              "dtbo.sha256 must be a lowercase SHA-256 digest when present")
    boot = images["boot"]
    _need(boot.get("android_magic") == "ANDROID!", "boot image magic must be ANDROID!")
    _need(boot.get("header_version") in (0, 1, 2, 3, 4), "unsupported Android boot header version")
    _need(isinstance(boot.get("page_size"), int) and boot["page_size"] > 0,
          "boot page_size must be positive")
    _need(isinstance(boot.get("kernel_size"), int) and boot["kernel_size"] > 0,
          "boot kernel_size must be positive")
    _need(isinstance(boot.get("ramdisk_size"), int) and boot["ramdisk_size"] > 0,
          "boot ramdisk_size must be positive")

    if "dtbo" in images:
        dtbo = images["dtbo"]
        if dtbo.get("structurally_valid") is not True or dtbo.get("nonzero_bytes", 0) <= 0:
            blockers.append("Optional raw DTBO partition evidence is unusable; this does not imply a separate dtbo.img is required by the ROM package.")
    if data.get("evidence_limits", {}).get("vendor_boot_partition_listed") is not True:
        blockers.append("Separate vendor_boot partition status is not confirmed.")
    if data.get("evidence_limits", {}).get("avb_signature_verified") is not True:
        blockers.append("AVB/vbmeta signature and descriptor chain have not been verified.")
    if data.get("evidence_limits", {}).get("bootloader_dtbo_selection_known") is not True:
        blockers.append("Bootloader-selected DTBO overlay is unknown.")
    if data.get("evidence_limits", {}).get("candidate_kernel_booted") is not True:
        blockers.append("Candidate kernel has not been booted on the POCO F1.")
    if data.get("evidence_limits", {}).get("bootanimation_observed") is not True:
        blockers.append("Android bootanimation has not been observed.")
    if data.get("evidence_limits", {}).get("homescreen_observed") is not True:
        blockers.append("Android launcher/home has not been observed.")
    if data.get("evidence_limits", {}).get("flash_approved") is not False:
        blockers.append("Flash approval must remain explicitly false until all gates pass.")

    return {
        "manifest_schema": "PASS",
        "device": "beryllium",
        "boot_image_metadata": "PRESENT",
        "dtbo_metadata": "OPTIONAL_DIAGNOSTIC" if "dtbo" in images else "NOT_REQUIRED_AS_SEPARATE_ROM_IMAGE",
        "boot_chain_readiness": "BLOCKED" if blockers else "REQUIRES_PHYSICAL_ACCEPTANCE",
        "flash_approved": False,
        "blockers": blockers,
        "limitations": [
            "Manifest fields are recorded evidence, not independently re-read image bytes.",
            "This validator does not verify AVB signatures or bootloader behavior.",
            "A green schema check never means the phone booted; runtime acceptance requires captured bootanimation and HOME evidence.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        report = validate_manifest(json.loads(args.manifest.read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError, ManifestError) as exc:
        report = {"manifest_schema": "FAIL", "boot_chain_readiness": "BLOCKED",
                  "flash_approved": False, "error": str(exc)}
        code = 2
    else:
        code = 0
    rendered = json.dumps(report, indent=2, sort_keys=True)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
