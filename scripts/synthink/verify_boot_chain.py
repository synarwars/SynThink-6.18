#!/usr/bin/env python3
"""Read-only boot-chain consistency checker for Beryllium Android boot images.

Checks the required GPU ownership argument across boot.img cmdline,
vendor_boot cmdline and vendor_boot v4 bootconfig. DTBO is inspected for
structure only; selection remains a bootloader/device evidence requirement.
"""
from __future__ import annotations

import argparse
import json
import re
import struct
import sys
from pathlib import Path

from inspect_android_bootimg import BootImageError, inspect_image
from inspect_vendor_bootimg import VendorBootError, inspect_image as inspect_vendor
from inspect_dtbo import DtboError, inspect_dtbo

BOOTCONFIG_MAGIC = b"#BOOTCONFIG\n"
PARAM_NAME = "msm.skip_gpu"


class BootChainError(ValueError):
    pass


def parse_bootconfig(section: bytes) -> dict:
    """Validate Linux bootconfig footer and return parameter assignments."""
    if not section:
        return {"present": False, "text": "", "assignments": []}
    footer_size = 8 + len(BOOTCONFIG_MAGIC)
    if len(section) < footer_size or not section.endswith(BOOTCONFIG_MAGIC):
        raise BootChainError("vendor_boot bootconfig has no valid #BOOTCONFIG footer")
    data_size, checksum = struct.unpack_from("<II", section, len(section) - footer_size)
    data = section[:len(section) - footer_size]
    if data_size != len(data):
        raise BootChainError(
            f"bootconfig footer size {data_size} does not match payload size {len(data)}"
        )
    actual_checksum = sum(data) & 0xffffffff
    if checksum != actual_checksum:
        raise BootChainError(
            f"bootconfig checksum mismatch: footer={checksum:#x}, actual={actual_checksum:#x}"
        )
    text = data.decode("utf-8", errors="strict")
    assignments = []
    for line in text.splitlines():
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        match = re.fullmatch(r"([A-Za-z0-9_.-]+)\s*=\s*(.*?)\s*", line)
        if match:
            value = match.group(2).strip().strip('"').strip("'")
            assignments.append((match.group(1), value))
    return {
        "present": True,
        "text": text,
        "assignments": assignments,
        "payload_size": data_size,
        "checksum": checksum,
    }


def verify_boot_chain(boot_data: bytes, vendor_data: bytes | None = None,
                      dtbo_data: bytes | None = None,
                      required: str = "msm.skip_gpu=1") -> dict:
    boot = inspect_image(boot_data)
    sources = []
    for token in boot.get("cmdline", "").split():
        sources.append({"source": "boot.img.cmdline", "token": token})

    vendor = None
    bootconfig = {"present": False, "assignments": []}
    if vendor_data is not None:
        vendor = inspect_vendor(vendor_data)
        for token in vendor.get("cmdline", "").split():
            sources.append({"source": "vendor_boot.cmdline", "token": token})
        region = vendor["components"].get("bootconfig", {})
        if region.get("size", 0):
            start, end = region["offset"], region["end"]
            bootconfig = parse_bootconfig(vendor_data[start:end])
            for key, value in bootconfig["assignments"]:
                sources.append({
                    "source": "vendor_boot.bootconfig",
                    "token": f"{key}={value}",
                })

    key = required.split("=", 1)[0]
    matches = [item for item in sources
               if item["token"].split("=", 1)[0] == key]
    if len(matches) != 1 or matches[0]["token"] != required:
        raise BootChainError(
            f"expected exactly one {required!r} across boot arguments; found {matches!r}"
        )

    dtbo = inspect_dtbo(dtbo_data) if dtbo_data is not None else None
    return {
        "boot_image": {
            "header_version": boot["header_version"],
            "sha256": boot["sha256"],
            "page_size": boot.get("page_size"),
            "cmdline": boot.get("cmdline", ""),
            "components": boot["components"],
        },
        "vendor_boot": None if vendor is None else {
            "header_version": vendor["header_version"],
            "sha256": vendor["sha256"],
            "cmdline": vendor.get("cmdline", ""),
            "ramdisk_table": vendor.get("ramdisk_table", []),
            "bootconfig": bootconfig,
        },
        "dtbo": None if dtbo is None else {
            "sha256": dtbo["sha256"],
            "entry_count": dtbo["entry_count"],
            "entries": dtbo["entries"],
            "selection_note": "DTBO structure only; bootloader-selected overlay is not inferred.",
        },
        "verified_parameter": required,
        "parameter_source": matches[0]["source"],
        "argument_sources": sources,
        "limitations": [
            "Does not parse AVB/vbmeta signatures or prove bootloader acceptance.",
            "Does not infer which DTBO overlay the bootloader selects.",
            "Does not prove runtime KGSL/DRM binding, panel output, bootanimation or homescreen.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("boot", type=Path, help="working ROM boot.img")
    parser.add_argument("--vendor-boot", type=Path)
    parser.add_argument("--dtbo", type=Path)
    parser.add_argument("--require", default="msm.skip_gpu=1")
    args = parser.parse_args()
    try:
        result = verify_boot_chain(
            args.boot.read_bytes(),
            args.vendor_boot.read_bytes() if args.vendor_boot else None,
            args.dtbo.read_bytes() if args.dtbo else None,
            args.require,
        )
    except (OSError, BootImageError, VendorBootError, DtboError,
            BootChainError, struct.error, UnicodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
