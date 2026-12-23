#!/usr/bin/env python3
"""Read-only Android Verified Boot vbmeta header/descriptor-block inspector.

This validates the AVB0 header and bounded block layout only. It does not
verify signatures, rollback indexes, chained partitions, or bootloader policy.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import struct
import sys
from pathlib import Path

HEADER_SIZE = 256
MAGIC = b"AVB0"


class AvbError(ValueError):
    pass


def inspect_vbmeta(data: bytes) -> dict:
    if len(data) < HEADER_SIZE:
        raise AvbError("vbmeta is shorter than the 256-byte AVB header")
    if data[:4] != MAGIC:
        raise AvbError("AVB0 magic not found")
    required_major, required_minor = struct.unpack_from(">II", data, 4)
    auth_size, aux_size = struct.unpack_from(">QQ", data, 12)
    algorithm_type = struct.unpack_from(">I", data, 28)[0]
    rollback_index = struct.unpack_from(">Q", data, 96)[0]
    flags = struct.unpack_from(">I", data, 104)[0]
    rollback_location = struct.unpack_from(">I", data, 108)[0]
    total = HEADER_SIZE + auth_size + aux_size
    if auth_size == 0 or aux_size == 0:
        raise AvbError("authentication and auxiliary blocks must both be non-empty")
    if total > len(data):
        raise AvbError(f"declared vbmeta blocks end at {total}, beyond image size {len(data)}")
    if total != len(data):
        trailing = data[total:]
        if any(trailing):
            raise AvbError("non-zero trailing data exists after declared vbmeta blocks")
    auth_start = HEADER_SIZE
    aux_start = auth_start + auth_size
    # AVB header descriptor fields are byte arrays in the auxiliary block.
    hash_offset, hash_size = struct.unpack_from(">QQ", data, 32)
    signature_offset, signature_size = struct.unpack_from(">QQ", data, 48)
    public_key_offset, public_key_size = struct.unpack_from(">QQ", data, 64)
    metadata_offset, metadata_size = struct.unpack_from(">QQ", data, 80)
    descriptors_offset, descriptors_size = struct.unpack_from(">QQ", data, 112)
    for name, offset, size in (
        ("hash", hash_offset, hash_size),
        ("signature", signature_offset, signature_size),
    ):
        if offset + size > auth_size:
            raise AvbError(f"{name} region exceeds authentication block")
    for name, offset, size in (
        ("public_key", public_key_offset, public_key_size),
        ("public_key_metadata", metadata_offset, metadata_size),
        ("descriptors", descriptors_offset, descriptors_size),
    ):
        if offset + size > aux_size:
            raise AvbError(f"{name} region exceeds auxiliary block")
    if algorithm_type == 0 and (hash_size or signature_size):
        raise AvbError("algorithm NONE must not declare hash/signature bytes")
    if algorithm_type != 0 and (not hash_size or not signature_size):
        raise AvbError("signed algorithm requires non-empty hash and signature regions")
    return {
        "magic": "AVB0",
        "image_size": len(data),
        "declared_size": total,
        "sha256": hashlib.sha256(data).hexdigest(),
        "required_libavb_version": {"major": required_major, "minor": required_minor},
        "algorithm_type": algorithm_type,
        "rollback_index": rollback_index,
        "flags": flags,
        "rollback_index_location": rollback_location,
        "authentication_block": {"offset": auth_start, "size": auth_size},
        "auxiliary_block": {"offset": aux_start, "size": aux_size},
        "regions": {
            "hash": {"offset": hash_offset, "size": hash_size},
            "signature": {"offset": signature_offset, "size": signature_size},
            "public_key": {"offset": public_key_offset, "size": public_key_size},
            "public_key_metadata": {"offset": metadata_offset, "size": metadata_size},
            "descriptors": {"offset": descriptors_offset, "size": descriptors_size},
        },
        "verification_limit": "Structural bounds only; cryptographic signature, descriptor chain, rollback policy and bootloader acceptance are NOT verified.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("vbmeta", type=Path)
    args = parser.parse_args()
    try:
        result = inspect_vbmeta(args.vbmeta.read_bytes())
    except (OSError, AvbError, struct.error) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
