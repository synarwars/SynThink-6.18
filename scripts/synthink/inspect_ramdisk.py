#!/usr/bin/env python3
"""Read-only Android ramdisk inspector.

Recognizes gzip, xz and LZMA-alone compressed newc/crc CPIO archives, plus
uncompressed CPIO. It lists paths and hashes regular-file payloads; it never
extracts files, executes init scripts, modifies images or repacks a boot image.
LZ4/Zstandard and vendor-specific wrappers are reported as unsupported.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import lzma
import sys
import zlib
from pathlib import Path

CPIO_MAGICS = (b"070701", b"070702")
TRAILER = "TRAILER!!!"
MAX_DECOMPRESSED_SIZE = 512 * 1024 * 1024


class RamdiskError(ValueError):
    pass


def bounded_lzma_decompress(data: bytes, fmt: int, label: str) -> bytes:
    try:
        decoder = lzma.LZMADecompressor(format=fmt)
        decoded = decoder.decompress(data, max_length=MAX_DECOMPRESSED_SIZE + 1)
        if len(decoded) > MAX_DECOMPRESSED_SIZE:
            raise RamdiskError(f"{label} ramdisk exceeds decompressed-size limit")
        while not decoder.eof and not decoder.needs_input:
            decoded += decoder.decompress(
                b"", max_length=MAX_DECOMPRESSED_SIZE + 1 - len(decoded)
            )
            if len(decoded) > MAX_DECOMPRESSED_SIZE:
                raise RamdiskError(f"{label} ramdisk exceeds decompressed-size limit")
        if len(decoded) > MAX_DECOMPRESSED_SIZE:
            raise RamdiskError(f"{label} ramdisk exceeds decompressed-size limit")
        if not decoder.eof:
            raise RamdiskError(f"invalid or truncated {label} ramdisk")
        return decoded
    except (lzma.LZMAError, EOFError) as exc:
        raise RamdiskError(f"invalid {label} ramdisk: {exc}") from exc


def decompress(data: bytes) -> tuple[bytes, str]:
    if data.startswith(b"\x1f\x8b"):
        try:
            decoder = zlib.decompressobj(16 + zlib.MAX_WBITS)
            decoded = decoder.decompress(data, MAX_DECOMPRESSED_SIZE + 1)
            if len(decoded) > MAX_DECOMPRESSED_SIZE or decoder.unconsumed_tail:
                raise RamdiskError("gzip ramdisk exceeds decompressed-size limit")
            decoded += decoder.flush()
            if len(decoded) > MAX_DECOMPRESSED_SIZE:
                raise RamdiskError("gzip ramdisk exceeds decompressed-size limit")
            if not decoder.eof:
                raise RamdiskError("invalid or truncated gzip ramdisk")
            return decoded, "gzip"
        except zlib.error as exc:
            raise RamdiskError(f"invalid gzip ramdisk: {exc}") from exc
    if data.startswith(b"\xfd7zXZ\x00"):
        return bounded_lzma_decompress(data, lzma.FORMAT_XZ, "xz"), "xz"
    if data.startswith(b"\x5d\x00\x00"):
        return bounded_lzma_decompress(data, lzma.FORMAT_ALONE, "LZMA"), "lzma"
    if data.startswith(CPIO_MAGICS):
        return data, "none"
    if data.startswith((b"\x02!\x4c\x18", b"\x04\x22\x4d\x18")):
        raise RamdiskError("LZ4 ramdisk detected; this read-only parser does not decode LZ4")
    if data.startswith(b"\x28\xb5\x2f\xfd"):
        raise RamdiskError("Zstandard ramdisk detected; decoder is not included")
    raise RamdiskError("unknown ramdisk compression or wrapper")

def parse_newc(data: bytes) -> list[dict]:
    entries = []
    offset = 0
    while True:
        if offset + 110 > len(data):
            raise RamdiskError("truncated CPIO header")
        magic = data[offset:offset + 6]
        if magic not in CPIO_MAGICS:
            raise RamdiskError(f"invalid CPIO magic at offset {offset}")
        try:
            fields = [int(data[offset + 6 + i * 8:offset + 14 + i * 8], 16)
                      for i in range(13)]
        except ValueError as exc:
            raise RamdiskError(f"non-hexadecimal CPIO header at offset {offset}") from exc
        filesize, namesize = fields[6], fields[11]
        if namesize < 1:
            raise RamdiskError("CPIO namesize must include a NUL terminator")
        name_start = offset + 110
        name_end = name_start + namesize
        if name_end > len(data):
            raise RamdiskError("CPIO pathname exceeds archive bounds")
        raw_name = data[name_start:name_end]
        if raw_name[-1:] != b"\x00":
            raise RamdiskError("CPIO pathname is not NUL terminated")
        name = raw_name[:-1].decode("utf-8", errors="replace")
        file_start = (name_end + 3) & ~3
        file_end = file_start + filesize
        if file_end > len(data):
            raise RamdiskError(f"CPIO payload for {name!r} exceeds archive bounds")
        if name == TRAILER:
            if filesize != 0:
                raise RamdiskError("CPIO trailer must have an empty payload")
            return entries
        payload = data[file_start:file_end]
        if magic == b"070702" and (sum(payload) & 0xffffffff) != fields[12]:
            raise RamdiskError(f"CPIO CRC mismatch for {name!r}")
        mode = fields[1]
        kind = mode & 0o170000
        entry = {
            "path": name, "mode": mode, "size": filesize,
            "type": "directory" if kind == 0o040000 else
                    "symlink" if kind == 0o120000 else
                    "file" if kind == 0o100000 else "other",
        }
        if entry["type"] == "file":
            entry["sha256"] = hashlib.sha256(payload).hexdigest()
        entries.append(entry)
        offset = (file_end + 3) & ~3


def inspect_ramdisk(data: bytes) -> dict:
    decoded, compression = decompress(data)
    entries = parse_newc(decoded)
    paths = {entry["path"] for entry in entries}
    return {
        "input_size": len(data),
        "decoded_size": len(decoded),
        "compression": compression,
        "cpio_format": "newc/crc",
        "entry_count": len(entries),
        "has_init": "init" in paths or "./init" in paths,
        "fstab_candidates": sorted(
            path for path in paths if path.rsplit("/", 1)[-1].startswith("fstab")
        ),
        "entries": entries,
        "sha256": hashlib.sha256(data).hexdigest(),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ramdisk", type=Path)
    args = parser.parse_args()
    try:
        report = inspect_ramdisk(args.ramdisk.read_bytes())
    except (OSError, RamdiskError) as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
