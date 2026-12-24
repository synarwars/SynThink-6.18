#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Verify real Beryllium DRM/HWC/Adreno KGSL runtime evidence before release."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


class RuntimeGpuError(ValueError):
    pass


def read_text(directory: Path, name: str) -> str:
    path = directory / name
    if not path.is_file():
        raise RuntimeGpuError(f"missing required evidence file: {name}")
    value = path.read_text(encoding="utf-8", errors="replace")
    if not value.strip():
        raise RuntimeGpuError(f"evidence file is empty: {name}")
    return value


def require(text: str, pattern: str, message: str) -> None:
    if not re.search(pattern, text, re.I):
        raise RuntimeGpuError(message)


def verify_gpu_display_runtime(directory: Path) -> dict:
    gpu = read_text(directory, "gpu.txt")
    display = read_text(directory, "display-stack.txt")
    dmesg = read_text(directory, "dmesg.txt")

    for key in (
        "kgsl_device_node=present",
        "kgsl_sysfs_device=present",
        "kgsl_bound_driver=kgsl-3d0",
        "drm_card0=present",
    ):
        require(gpu, re.escape(key), f"runtime GPU/display evidence missing: {key}")

    require(display, r"hwcomposer[.]sdm845[.]so|graphics[.]composer",
            "Qualcomm HWC/composer binary or service not found")
    require(display, r"gralloc[.]sdm845[.]so|graphics[.]allocator",
            "Qualcomm gralloc/allocator binary or service not found")
    require(display, r"libEGL_adreno[.]so", "Adreno EGL vendor library not found")
    require(display, r"libgsl[.]so", "Qualcomm GSL userspace library not found")
    require(display, r"gmu", "Adreno GMU firmware filename not found")
    require(display, r"sqe", "Adreno SQE firmware filename not found")
    require(display, r"zap", "Adreno ZAP firmware filename not found")

    fatal = re.search(
        r"Kernel panic - not syncing|BUG: unable to handle|Oops:\\s|"
        r"watchdog bite|Unable to handle kernel",
        dmesg,
        re.I,
    )
    if fatal:
        raise RuntimeGpuError(f"fatal kernel diagnostic found: {fatal.group(0)!r}")

    return {
        "result": "PASS",
        "checks": {
            "kgsl_device_node": True,
            "kgsl_sysfs_device": True,
            "kgsl_driver_bound": True,
            "drm_card0": True,
            "vendor_hwc_and_gralloc": True,
            "adreno_egl_and_gsl": True,
            "adreno_gmu_sqe_zap_firmware_present": True,
            "fatal_kernel_diagnostic_found": False,
        },
        "limitations": [
            "File presence and driver binding do not prove successful GPU command submission or sustained 3D rendering.",
            "A final release still requires the same physical session to complete bootanimation, display HOME, and accept touch input.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence_dir", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        report = verify_gpu_display_runtime(args.evidence_dir)
        code = 0
    except (OSError, RuntimeGpuError) as exc:
        report = {"result": "BLOCKED", "error": str(exc)}
        code = 2
    rendered = json.dumps(report, indent=2, sort_keys=True)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\\n", encoding="utf-8")
    print(rendered)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
