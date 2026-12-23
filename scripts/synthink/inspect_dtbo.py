#!/usr/bin/env python3
"""Read-only Android DTBO table inspector (versions 0-2).

Reports table metadata and entry ranges only. It never applies overlays,
extracts blobs, modifies an image, or decides which overlay a bootloader picks.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
import sys
from pathlib import Path

DTBO_MAGIC = 0xD7B7AB1E
FDT_MAGIC = 0xD00DFEED
HEADER_SIZE = 32
ENTRY_SIZES = {0: 32, 1: 32, 2: 64}


class DtboError(ValueError):
    pass


def be32(data: bytes, offset: int) -> int:
    return struct.unpack_from(">I", data, offset)[0]


def checked_region(name: str, offset: int, size: int, limit: int) -> dict:
    if size <= 0 or offset < 0 or offset + size > limit:
        raise DtboError(
            f"{name} region [{offset}, {offset + size}) is outside total_size {limit}"
        )
    return {"offset": offset, "size": size, "end": offset + size}


def inspect_dtbo(data: bytes) -> dict:
    if len(data) < HEADER_SIZE:
        raise DtboError("file is too small for a DTBO table header")
    magic, total_size, header_size, entry_size, count, entries_offset, page_size, version = struct.unpack_from(
        ">8I", data, 0
    )
    if magic != DTBO_MAGIC:
        raise DtboError(f"bad DTBO magic: 0x{magic:08x}")
    if version not in ENTRY_SIZES:
        raise DtboError(f"unsupported DTBO version: {version}")
    if total_size < HEADER_SIZE or total_size > len(data):
        raise DtboError(f"invalid total_size: {total_size}")
    if header_size < HEADER_SIZE or header_size > total_size:
        raise DtboError(f"invalid header_size: {header_size}")
    if entry_size != ENTRY_SIZES[version]:
        raise DtboError(
            f"version {version} requires dt_entry_size {ENTRY_SIZES[version]}, got {entry_size}"
        )
    if page_size < 512 or page_size > 65536 or page_size & (page_size - 1):
        raise DtboError(f"invalid page_size: {page_size}")
    if entries_offset < header_size or entries_offset % 4:
        raise DtboError("dt_entries_offset overlaps header or is not 4-byte aligned")
    metadata_end = entries_offset + count * entry_size
    if metadata_end > total_size:
        raise DtboError("DTBO entry table exceeds total_size")

    entries = []
    occupied = []
    for index in range(count):
        pos = entries_offset + index * entry_size
        words = struct.unpack_from(">" + "I" * (entry_size // 4), data, pos)
        size, offset, image_id, rev = words[:4]
        flags = words[4] if version >= 1 else 0
        custom = list(words[5:] if version >= 1 else words[4:])
        region = checked_region(f"entry[{index}]", offset, size, total_size)
        if offset < metadata_end:
            raise DtboError(f"entry[{index}] overlaps DTBO header/entry metadata")
        if offset % page_size:
            raise DtboError(f"entry[{index}] offset is not page-aligned")
        for prior_start, prior_end, prior_index in occupied:
            if offset < prior_end and region["end"] > prior_start:
                raise DtboError(f"entry[{index}] overlaps entry[{prior_index}]")
        occupied.append((offset, region["end"], index))

        compression = flags & 0xF if version >= 1 else 0
        if compression not in (0, 1, 2):
            raise DtboError(f"entry[{index}] uses unsupported compression type {compression}")
        fdt = None
        if compression == 0:
            if size < 8 or be32(data, offset) != FDT_MAGIC:
                raise DtboError(f"entry[{index}] is not an uncompressed FDT blob")
            fdt_total = be32(data, offset + 4)
            if fdt_total < 40 or fdt_total > size:
                raise DtboError(f"entry[{index}] has invalid FDT totalsize {fdt_total}")
            fdt = {"magic": f"0x{FDT_MAGIC:08x}", "totalsize": fdt_total}
        entries.append({
            "index": index,
            **region,
            "id": image_id,
            "rev": rev,
            "flags": flags,
            "compression": {0: "none", 1: "zlib", 2: "gzip"}[compression],
            "custom": custom,
            "fdt": fdt,
        })

    return {
        "format": "DTBO",
        "version": version,
        "image_size": len(data),
        "total_size": total_size,
        "header_size": header_size,
        "entry_size": entry_size,
        "entry_count": count,
        "entries_offset": entries_offset,
        "page_size": page_size,
        "sha256": hashlib.sha256(data).hexdigest(),
        "entries": entries,
        "notes": [
            "This is structural metadata only; it does not identify the bootloader-selected overlay.",
            "Board identity matching, overlay application and runtime display behavior require separate validation.",
        ],
    }


def main() -> int:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("image", type=Path, help="input dtbo.img (read-only)")
    args = cli.parse_args()
    try:
        report = inspect_dtbo(args.image.read_bytes())
    except (OSError, DtboError, struct.error) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
