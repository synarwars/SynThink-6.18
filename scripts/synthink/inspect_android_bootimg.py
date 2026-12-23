#!/usr/bin/env python3
"""Read-only Android boot image header inspector (formats v0-v4).

This tool never extracts, repacks, patches, or writes an image. It reports
header-derived component offsets and rejects malformed/truncated layouts.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import struct
import sys
from pathlib import Path

MAGIC = b"ANDROID!"
LEGACY_HEADER_SIZES = {0: 1632, 1: 1648, 2: 1660}
MODERN_HEADER_SIZES = {3: 1580, 4: 1584}
MODERN_PAGE_SIZE = 4096


class BootImageError(ValueError):
    pass


def u32(data: bytes, offset: int) -> int:
    return struct.unpack_from("<I", data, offset)[0]


def u64(data: bytes, offset: int) -> int:
    return struct.unpack_from("<Q", data, offset)[0]


def align(value: int, boundary: int) -> int:
    return (value + boundary - 1) // boundary * boundary


def c_string(data: bytes) -> str:
    return data.split(b"\0", 1)[0].decode("utf-8", errors="replace")


def detect_payload_format(payload: bytes, kind: str) -> str:
    """Identify common kernel/ramdisk container signatures without decompressing."""
    signatures = (
        (b"\x1f\x8b", "gzip"),
        (b"\x04\x22\x4d\x18", "lz4-frame"),
        (b"\x02\x21\x4c\x18", "lz4-legacy"),
        (b"\xfd7zXZ\x00", "xz"),
        (b"\x28\xb5\x2f\xfd", "zstd"),
    )
    for magic, label in signatures:
        if payload.startswith(magic):
            return label
    if kind == "ramdisk" and payload.startswith((b"070701", b"070702")):
        return "cpio-newc"
    if kind == "kernel" and len(payload) >= 0x3c and payload[0x38:0x3c] == b"ARM\x64":
        return "arm64-Image"
    if kind == "kernel" and payload.startswith(b"\x7fELF"):
        return "elf"
    return "unknown"


def decode_os_version(value: int) -> dict:
    """Decode the packed Android boot header OS version field."""
    return {
        "raw": value,
        "major": (value >> 25) & 0x7f,
        "minor": (value >> 18) & 0x7f,
        "patch": (value >> 11) & 0x7f,
        "year": 2000 + ((value >> 4) & 0x7f),
        "month": value & 0x0f,
    }


def checked_region(name: str, offset: int, size: int, total: int) -> dict:
    if size < 0 or offset < 0 or offset + size > total:
        raise BootImageError(
            f"{name} region [{offset}, {offset + size}) exceeds image size {total}"
        )
    return {"offset": offset, "size": size, "end": offset + size}


def inspect_image(data: bytes) -> dict:
    total = len(data)
    if total < 44:
        raise BootImageError("file is too small to contain an Android boot header")
    if data[:8] != MAGIC:
        raise BootImageError("ANDROID! magic not found at offset 0")

    version = u32(data, 40)
    if version not in range(5):
        raise BootImageError(f"unsupported boot header version: {version}")

    result = {
        "format": "ANDROID!",
        "header_version": version,
        "image_size": total,
        "sha256": hashlib.sha256(data).hexdigest(),
        "components": {},
        "notes": [],
    }

    if version <= 2:
        header_size = LEGACY_HEADER_SIZES[version]
        if total < header_size:
            raise BootImageError(f"truncated v{version} header: need {header_size} bytes")
        kernel_size = u32(data, 8)
        kernel_addr = u32(data, 12)
        ramdisk_size = u32(data, 16)
        ramdisk_addr = u32(data, 20)
        second_size = u32(data, 24)
        second_addr = u32(data, 28)
        tags_addr = u32(data, 32)
        page_size = u32(data, 36)
        if page_size < header_size or page_size > 65536 or page_size & (page_size - 1):
            raise BootImageError(f"invalid legacy page_size: {page_size}")
        name = c_string(data[48:64])
        cmdline = c_string(data[64:576])
        extra_cmdline = c_string(data[608:1632])
        os_version = u32(data, 44)
        result.update({
            "header_size": header_size,
            "page_size": page_size,
            "os_version": decode_os_version(os_version),
            "name": name,
            "kernel_addr": kernel_addr,
            "ramdisk_addr": ramdisk_addr,
            "second_addr": second_addr,
            "tags_addr": tags_addr,
            "cmdline": " ".join(x for x in (cmdline, extra_cmdline) if x),
        })
        cursor = page_size
        result["components"]["kernel"] = checked_region(
            "kernel", cursor, kernel_size, total
        )
        cursor = align(cursor + kernel_size, page_size)
        result["components"]["ramdisk"] = checked_region(
            "ramdisk", cursor, ramdisk_size, total
        )
        cursor = align(cursor + ramdisk_size, page_size)
        if second_size:
            result["components"]["second"] = checked_region(
                "second", cursor, second_size, total
            )
            cursor = align(cursor + second_size, page_size)

        if version >= 1:
            recovery_size = u32(data, 1632)
            recovery_offset = u64(data, 1636)
            declared_header_size = u32(data, 1644)
            if declared_header_size != header_size:
                raise BootImageError(
                    f"header_size field {declared_header_size} != expected {header_size}"
                )
            if recovery_size:
                if recovery_offset % page_size:
                    raise BootImageError("recovery_dtbo_offset is not page-aligned")
                if recovery_offset < cursor:
                    raise BootImageError(
                        "recovery_dtbo_offset overlaps the header/kernel/ramdisk/second-stage region"
                    )
                result["components"]["recovery_dtbo"] = checked_region(
                    "recovery_dtbo", recovery_offset, recovery_size, total
                )
                cursor = align(recovery_offset + recovery_size, page_size)
        if version == 2:
            dtb_size = u32(data, 1648)
            dtb_addr = u64(data, 1652)
            result["dtb_addr"] = dtb_addr
            if u32(data, 1644) != header_size:
                raise BootImageError("v2 header_size field mismatch")
            if dtb_size:
                result["components"]["dtb"] = checked_region(
                    "dtb", cursor, dtb_size, total
                )
        elif version == 0:
            result["notes"].append(
                "v0 has no DTB size/offset field; appended or externally selected DTB cannot be inferred safely."
            )
    else:
        header_size = MODERN_HEADER_SIZES[version]
        if total < header_size:
            raise BootImageError(f"truncated v{version} header: need {header_size} bytes")
        declared_header_size = u32(data, 20)
        if declared_header_size != header_size:
            raise BootImageError(
                f"header_size field {declared_header_size} != expected {header_size}"
            )
        kernel_size = u32(data, 8)
        ramdisk_size = u32(data, 12)
        page_size = MODERN_PAGE_SIZE
        os_version = u32(data, 16)
        result.update({
            "header_size": header_size,
            "page_size": page_size,
            "os_version": decode_os_version(os_version),
            "cmdline": c_string(data[44:1580]),
            "note": "v3/v4 boot image stores DTB in vendor_boot; this parser does not inspect vendor_boot.",
        })
        cursor = page_size
        result["components"]["kernel"] = checked_region(
            "kernel", cursor, kernel_size, total
        )
        cursor = align(cursor + kernel_size, page_size)
        result["components"]["ramdisk"] = checked_region(
            "ramdisk", cursor, ramdisk_size, total
        )
        if version == 4:
            signature_size = u32(data, 1580)
            signature_offset = align(cursor + ramdisk_size, page_size)
            if signature_size:
                result["components"]["boot_signature"] = checked_region(
                    "boot_signature", signature_offset, signature_size, total
                )
    if not result["components"].get("kernel", {}).get("size"):
        raise BootImageError("kernel_size is zero")

    for component in ("kernel", "ramdisk"):
        region = result["components"].get(component)
        if region:
            start, end = region["offset"], region["end"]
            result.setdefault("payload_formats", {})[component] = detect_payload_format(
                data[start:end], component
            )
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path, help="input boot.img (read-only)")
    args = parser.parse_args()
    try:
        data = args.image.read_bytes()
        report = inspect_image(data)
    except (OSError, BootImageError, struct.error) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
