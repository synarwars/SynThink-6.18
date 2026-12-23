#!/usr/bin/env python3
"""Read-only Android vendor_boot v3/v4 image inspector.

Reports header-derived component regions and v4 ramdisk table entries. It never
extracts, repacks, patches, or writes an image.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
import sys
from pathlib import Path

MAGIC = b"VNDRBOOT"
HEADER_SIZES = {3: 2112, 4: 2128}
V4_RAMDISK_ENTRY_MIN_SIZE = 108
VENDOR_RAMDISK_NAME_SIZE = 32
BOARD_ID_WORDS = 16


class VendorBootError(ValueError):
    pass


def u32(data: bytes, offset: int) -> int:
    return struct.unpack_from("<I", data, offset)[0]


def u64(data: bytes, offset: int) -> int:
    return struct.unpack_from("<Q", data, offset)[0]


def align(value: int, boundary: int) -> int:
    return (value + boundary - 1) // boundary * boundary


def checked_region(name: str, offset: int, size: int, total: int) -> dict:
    if size < 0 or offset < 0 or offset + size > total:
        raise VendorBootError(
            f"{name} region [{offset}, {offset + size}) exceeds image size {total}"
        )
    return {"offset": offset, "size": size, "end": offset + size}


def c_string(data: bytes) -> str:
    return data.split(b"\0", 1)[0].decode("utf-8", errors="replace")


def inspect_image(data: bytes) -> dict:
    total = len(data)
    if total < 12:
        raise VendorBootError("file is too small to contain a vendor_boot header")
    if data[:8] != MAGIC:
        raise VendorBootError("VNDRBOOT magic not found at offset 0")
    version = u32(data, 8)
    if version not in HEADER_SIZES:
        raise VendorBootError(f"unsupported vendor_boot header version: {version}")
    header_size = HEADER_SIZES[version]
    if total < header_size:
        raise VendorBootError(f"truncated v{version} header: need {header_size} bytes")

    page_size = u32(data, 12)
    if (page_size < header_size or page_size > 65536
            or page_size & (page_size - 1)):
        raise VendorBootError(f"invalid vendor_boot page_size: {page_size}")
    vendor_ramdisk_size = u32(data, 24)
    dtb_size = u32(data, 2100)
    declared_header_size = u32(data, 2096)
    if declared_header_size != header_size:
        raise VendorBootError(
            f"header_size field {declared_header_size} != expected {header_size}"
        )
    if vendor_ramdisk_size == 0 or dtb_size == 0:
        raise VendorBootError("vendor ramdisk and DTB must both be nonzero")

    result = {
        "format": "VNDRBOOT",
        "header_version": version,
        "header_size": header_size,
        "page_size": page_size,
        "image_size": total,
        "sha256": hashlib.sha256(data).hexdigest(),
        "kernel_addr": u32(data, 16),
        "ramdisk_addr": u32(data, 20),
        "tags_addr": u32(data, 2076),
        "name": c_string(data[2080:2096]),
        "cmdline": c_string(data[28:2076]),
        "dtb_addr": u64(data, 2104),
        "components": {},
        "ramdisk_table": [],
    }

    cursor = align(header_size, page_size)
    result["components"]["vendor_ramdisk"] = checked_region(
        "vendor_ramdisk", cursor, vendor_ramdisk_size, total
    )
    cursor = align(cursor + vendor_ramdisk_size, page_size)
    result["components"]["dtb"] = checked_region("dtb", cursor, dtb_size, total)
    cursor = align(cursor + dtb_size, page_size)

    if version == 4:
        table_size = u32(data, 2112)
        entry_count = u32(data, 2116)
        entry_size = u32(data, 2120)
        bootconfig_size = u32(data, 2124)
        if entry_count and entry_size < V4_RAMDISK_ENTRY_MIN_SIZE:
            raise VendorBootError(
                f"vendor ramdisk table entry size {entry_size} is smaller than "
                f"{V4_RAMDISK_ENTRY_MIN_SIZE}"
            )
        if entry_count * entry_size > table_size:
            raise VendorBootError(
                "vendor ramdisk table entries exceed declared table size"
            )
        if not entry_count and table_size:
            raise VendorBootError("non-empty vendor ramdisk table has zero entries")
        result["vendor_ramdisk_table_entry_count"] = entry_count
        result["vendor_ramdisk_table_entry_size"] = entry_size
        result["components"]["vendor_ramdisk_table"] = checked_region(
            "vendor_ramdisk_table", cursor, table_size, total
        )
        table_offset = cursor
        ramdisk_ranges = []
        for index in range(entry_count):
            offset = table_offset + index * entry_size
            size = u32(data, offset)
            ramdisk_offset = u32(data, offset + 4)
            ramdisk_type = u32(data, offset + 8)
            name = c_string(data[offset + 12:offset + 44])
            board_id = list(struct.unpack_from("<16I", data, offset + 44))
            if size == 0 or ramdisk_offset + size > vendor_ramdisk_size:
                raise VendorBootError(
                    f"vendor ramdisk table entry {index} exceeds vendor ramdisk section"
                )
            for prior_start, prior_end, prior_index in ramdisk_ranges:
                if ramdisk_offset < prior_end and ramdisk_offset + size > prior_start:
                    raise VendorBootError(
                        f"vendor ramdisk table entry {index} overlaps entry {prior_index}"
                    )
            ramdisk_ranges.append((ramdisk_offset, ramdisk_offset + size, index))
            result["ramdisk_table"].append({
                "index": index,
                "size": size,
                "offset": ramdisk_offset,
                "type": ramdisk_type,
                "name": name,
                "board_id": board_id,
            })
        cursor = align(cursor + table_size, page_size)
        result["components"]["bootconfig"] = checked_region(
            "bootconfig", cursor, bootconfig_size, total
        )
        result["notes"] = [
            "v4 may contain multiple vendor ramdisks; bootloader selection depends on table metadata and device-specific policy."
        ]
    else:
        result["notes"] = [
            "v3 has a single vendor ramdisk and no v4 ramdisk table or bootconfig section."
        ]
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path, help="input vendor_boot.img (read-only)")
    args = parser.parse_args()
    try:
        report = inspect_image(args.image.read_bytes())
    except (OSError, VendorBootError, struct.error) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
