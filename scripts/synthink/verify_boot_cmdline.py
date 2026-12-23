#!/usr/bin/env python3
"""Verify required tokens in an Android boot image's embedded kernel command line."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from inspect_android_bootimg import BootImageError, inspect_image


def verify_cmdline(data: bytes, required: str) -> dict:
    report = inspect_image(data)
    tokens = report.get("cmdline", "").split()
    matches = [token for token in tokens if token.split("=", 1)[0] == required.split("=", 1)[0]]
    if matches != [required]:
        raise BootImageError(
            f"expected exactly one {required!r} token in boot image cmdline; found {matches!r}"
        )
    return {
        "header_version": report["header_version"],
        "sha256": report["sha256"],
        "cmdline": report.get("cmdline", ""),
        "verified_token": required,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path, help="reconstructed Android boot.img")
    parser.add_argument("--require", default="msm.skip_gpu=1")
    args = parser.parse_args()
    try:
        result = verify_cmdline(args.image.read_bytes(), args.require)
    except (OSError, BootImageError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    import json
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
