#!/usr/bin/env python3
"""Verify a built-in DRM MSM parameter is present in the final linked kernel."""
from __future__ import annotations

import argparse
import re
import subprocess
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("vmlinux", type=Path)
    parser.add_argument("llvm_nm", type=Path)
    args = parser.parse_args()

    if not args.vmlinux.is_file() or args.vmlinux.stat().st_size == 0:
        raise SystemExit(f"missing or empty linked kernel: {args.vmlinux}")
    if not args.llvm_nm.is_file():
        raise SystemExit(f"missing llvm-nm: {args.llvm_nm}")

    symbols = subprocess.check_output(
        [str(args.llvm_nm), "--defined-only", str(args.vmlinux)],
        text=True,
        errors="replace",
    )
    if not any(line.split() and line.split()[-1] == "__param_str_skip_gpu"
               for line in symbols.splitlines()):
        raise SystemExit(
            "built-in parameter metadata __param_str_skip_gpu is absent from vmlinux"
        )

    strings = subprocess.check_output(
        ["strings", "-a", str(args.vmlinux)],
        text=True,
        errors="replace",
    ).splitlines()
    if "msm.skip_gpu" not in strings:
        raise SystemExit(
            "expected built-in parameter name 'msm.skip_gpu' is absent from vmlinux"
        )

    root = Path(__file__).resolve().parents[2]
    adreno_source = root / "drivers/gpu/drm/msm/adreno/adreno_device.c"
    msm_makefile = root / "drivers/gpu/drm/msm/Makefile"
    if not adreno_source.is_file() or not msm_makefile.is_file():
        raise SystemExit("missing DRM MSM source or Makefile for skip_gpu semantics audit")

    source = adreno_source.read_text(encoding="utf-8")
    makefile = msm_makefile.read_text(encoding="utf-8")
    required_source = (
        "static bool skip_gpu;",
        "module_param(skip_gpu, bool, 0400);",
        "void __init adreno_register(void)",
        "void __exit adreno_unregister(void)",
    )
    for fragment in required_source:
        if fragment not in source:
            raise SystemExit(f"DRM MSM skip_gpu source guard is missing: {fragment!r}")

    # Match C whitespace rather than literal escaped newline sequences so this
    # check is stable across tabs/spaces and does not reject valid formatting.
    guards = (
        (r"bool\s+adreno_has_gpu\s*\([^)]*\)\s*\{[\s\S]*?if\s*\(\s*skip_gpu\s*\)\s*return\s+false\s*;", "adreno_has_gpu() skip guard"),
        (r"void\s+__init\s+adreno_register\s*\(void\)\s*\{\s*if\s*\(\s*skip_gpu\s*\)\s*return\s*;", "adreno_register() skip guard"),
        (r"void\s+__exit\s+adreno_unregister\s*\(void\)\s*\{\s*if\s*\(\s*skip_gpu\s*\)\s*return\s*;", "adreno_unregister() skip guard"),
    )
    for pattern, description in guards:
        if not re.search(pattern, source):
            raise SystemExit(f"DRM MSM {description} is missing")
    if not re.search(r"(?m)^\s*obj-\$\(CONFIG_DRM_MSM\)\s*\+=\s*msm\.o\s*$", makefile):
        raise SystemExit("DRM MSM is no longer linked as the msm.o composite")
    if "adreno/adreno_device.o" not in makefile:
        raise SystemExit("adreno_device.o is not part of the DRM MSM composite")

    print("PASS: vmlinux contains __param_str_skip_gpu")
    print("PASS: built-in parameter namespace is msm.skip_gpu")
    print("PASS: skip_gpu gates Adreno match detection and driver registration")
    print("PASS: adreno_device.o is linked into the msm.o composite")
    print("NOTE: this proves source/link semantics, not that bootargs set it or KGSL binds successfully.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
