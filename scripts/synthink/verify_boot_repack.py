#!/usr/bin/env python3
"""Verify a candidate Android boot image preserves stock boot-critical metadata.

Read-only gate: it never repacks or writes images. It checks kernel bytes against
an explicitly selected build output and requires ramdisk, cmdline, page size,
header version, OS version and any stock second/recovery-DTBO/DTB payloads to
remain byte-identical. This is a structural comparison, not a boot guarantee.
"""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("android_bootimg", HERE / "inspect_android_bootimg.py")
BOOT = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(BOOT)


class RepackError(ValueError):
    pass


def region(data: bytes, report: dict, name: str) -> bytes | None:
    item = report["components"].get(name)
    if item is None:
        return None
    return data[item["offset"]:item["end"]]


def verify_repack(stock: bytes, candidate: bytes, expected_kernel: bytes,
                  expected_dtb: bytes | None = None) -> dict:
    try:
        original = BOOT.inspect_image(stock)
        rebuilt = BOOT.inspect_image(candidate)
    except (BOOT.BootImageError, ValueError) as exc:
        raise RepackError(str(exc)) from exc

    for field in ("header_version", "page_size", "header_size", "os_version", "cmdline"):
        if original.get(field) != rebuilt.get(field):
            raise RepackError(f"boot metadata changed: {field}")
    kernel = region(candidate, rebuilt, "kernel")
    if kernel != expected_kernel:
        raise RepackError("candidate kernel component does not exactly match selected build output")
    for name in ("ramdisk", "second", "recovery_dtbo", "dtb"):
        before = region(stock, original, name)
        after = region(candidate, rebuilt, name)
        if before != after:
            raise RepackError(f"stock {name} component was not preserved byte-for-byte")
    if expected_dtb is not None:
        actual_dtb = region(candidate, rebuilt, "dtb")
        if actual_dtb != expected_dtb:
            raise RepackError("candidate DTB component does not match selected panel DTB")
    return {
        "result": "PASS",
        "stock_sha256": hashlib.sha256(stock).hexdigest(),
        "candidate_sha256": hashlib.sha256(candidate).hexdigest(),
        "kernel_sha256": hashlib.sha256(kernel).hexdigest(),
        "header_version": original["header_version"],
        "page_size": original["page_size"],
        "cmdline_unchanged": True,
        "ramdisk_unchanged": True,
        "second_recovery_dtbo_dtb_unchanged": True,
        "expected_dtb_checked": expected_dtb is not None,
        "flash_approval": False,
        "limitation": "Structural byte-preservation only; AVB signature/rollback, bootloader acceptance and physical boot-to-HOME are separate gates.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stock_boot", type=Path)
    parser.add_argument("candidate_boot", type=Path)
    parser.add_argument("expected_kernel", type=Path)
    parser.add_argument("--expected-dtb", type=Path)
    args = parser.parse_args()
    try:
        report = verify_repack(args.stock_boot.read_bytes(), args.candidate_boot.read_bytes(),
                               args.expected_kernel.read_bytes(),
                               args.expected_dtb.read_bytes() if args.expected_dtb else None)
    except (OSError, RepackError) as exc:
        print(json.dumps({"result": "BLOCKED", "error": str(exc)}, indent=2), file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
