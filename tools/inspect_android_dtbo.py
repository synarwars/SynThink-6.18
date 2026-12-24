#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Validate the Android DTBO table header and every embedded FDT boundary."""

from __future__ import annotations

import argparse
import json
import struct
from pathlib import Path

DT_TABLE_MAGIC = 0xD7B7AB1E
FDT_MAGIC = 0xD00DFEED
HEADER_SIZE = 32
ENTRY_SIZE = 32


class DtboError(ValueError):
    pass


def u32(data: bytes, offset: int) -> int:
    if offset < 0 or offset + 4 > len(data):
        raise DtboError(f"truncated 32-bit field at offset {offset}")
    return struct.unpack_from(">I", data, offset)[0]


def inspect_dtbo(path: Path) -> dict:
    data = path.read_bytes()
    if len(data) < HEADER_SIZE:
        raise DtboError("DTBO image is shorter than the 32-byte table header")

    magic, total_size, header_size, entry_size, entry_count, entries_offset, page_size, version = (
        struct.unpack_from(">8I", data, 0)
    )
    if magic != DT_TABLE_MAGIC:
        raise DtboError(f"bad DT table magic: 0x{magic:08x}")
    if total_size < HEADER_SIZE or total_size > len(data):
        raise DtboError(f"invalid total_size={total_size}, file_size={len(data)}")
    if header_size < HEADER_SIZE or header_size > total_size:
        raise DtboError(f"invalid header_size={header_size}")
    if entry_size < ENTRY_SIZE:
        raise DtboError(f"entry_size={entry_size} is smaller than {ENTRY_SIZE}")
    if entries_offset < header_size:
        raise DtboError("DTBO entries overlap the table header")
    if page_size and page_size & (page_size - 1):
        raise DtboError(f"page_size={page_size} is not a power of two")

    entries_end = entries_offset + entry_count * entry_size
    if entries_end > total_size:
        raise DtboError("DTBO entry table extends beyond total_size")

    entries = []
    ranges = []
    for index in range(entry_count):
        off = entries_offset + index * entry_size
        dt_size, dt_offset, dt_id, dt_rev = struct.unpack_from(">4I", data, off)
        custom = struct.unpack_from(">4I", data, off + 16)
        if dt_size < 40:
            raise DtboError(f"entry {index}: dt_size={dt_size} is too small for an FDT")
        if dt_offset < entries_end or dt_offset + dt_size > total_size:
            raise DtboError(f"entry {index}: FDT range lies outside DTBO payload")
        if page_size and dt_offset % page_size:
            raise DtboError(f"entry {index}: FDT offset {dt_offset} is not page-aligned")
        if u32(data, dt_offset) != FDT_MAGIC:
            raise DtboError(f"entry {index}: embedded FDT magic is invalid")
        fdt_size = u32(data, dt_offset + 4)
        if fdt_size < 40 or fdt_size > dt_size:
            raise DtboError(f"entry {index}: FDT totalsize={fdt_size} exceeds entry size={dt_size}")
        ranges.append((dt_offset, dt_offset + dt_size, index))
        entries.append({
            "index": index, "id": dt_id, "rev": dt_rev,
            "dt_offset": dt_offset, "dt_size": dt_size,
            "fdt_totalsize": fdt_size, "custom": list(custom),
        })

    for previous, current in zip(sorted(ranges), sorted(ranges)[1:]):
        if current[0] < previous[1]:
            raise DtboError(f"entries {previous[2]} and {current[2]} overlap")

    return {
        "result": "PASS",
        "path": str(path),
        "file_size": len(data),
        "total_size": total_size,
        "header_size": header_size,
        "entry_size": entry_size,
        "entry_count": entry_count,
        "entries_offset": entries_offset,
        "page_size": page_size,
        "version": version,
        "entries": entries,
        "trailing_bytes": len(data) - total_size,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dtbo_image", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        report = inspect_dtbo(args.dtbo_image)
    except (OSError, DtboError) as exc:
        report = {"result": "BLOCKED", "error": str(exc)}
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
