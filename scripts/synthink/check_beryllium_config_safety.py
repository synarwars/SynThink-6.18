#!/usr/bin/env python3
"""Guard production vs experimental Beryllium kernel configuration boundaries."""
from __future__ import annotations

import argparse
from pathlib import Path


def read_config(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line.startswith("CONFIG_") and "=" in line:
            key, value = line.split("=", 1)
            values[key] = value
        elif line.startswith("# CONFIG_") and line.endswith(" is not set"):
            values[line[2:-11]] = "n"
    return values


def verify(production: Path, experiment: Path) -> dict:
    prod = read_config(production)
    exp = read_config(experiment)
    required_prod = {
        "CONFIG_ARM64_VA_BITS_48": "y",
        "CONFIG_ARM64_PA_BITS_48": "y",
        "CONFIG_ANDROID_BINDER_IPC": "y",
        "CONFIG_ANDROID_BINDERFS": "y",
        "CONFIG_BLK_DEV_DM": "y",
        "CONFIG_DM_VERITY": "y",
        "CONFIG_EXT4_FS": "y",
        "CONFIG_FS_ENCRYPTION": "y",
        "CONFIG_DRM": "y",
        "CONFIG_DRM_MSM": "y",
        "CONFIG_BACKLIGHT_CLASS_DEVICE": "y",
        "CONFIG_KSU": "y",
        "CONFIG_KSU_MANUAL_HOOK": "y",
        "CONFIG_KALLSYMS_ALL": "y",
    }
    for key, expected in required_prod.items():
        actual = prod.get(key, "n")
        if actual != expected:
            raise ValueError(f"production config {key}: expected {expected}, got {actual}")
    for key in ("CONFIG_QCOM_KGSL", "CONFIG_QCOM_KGSL_UPSTREAM"):
        if prod.get(key, "n") == "y":
            raise ValueError(
                f"production config unexpectedly enables {key}; KGSL runtime ownership/firmware/HAL gate is not cleared"
            )
        if exp.get(key, "n") != "y":
            raise ValueError(f"experiment config must explicitly enable {key}=y")
    for key in ("CONFIG_DRM_MSM", "CONFIG_KSU", "CONFIG_KSU_MANUAL_HOOK"):
        if exp.get(key, "n") != "y":
            raise ValueError(f"experiment config must preserve {key}=y")
    comment = experiment.read_text(encoding="utf-8").splitlines()[:4]
    if not any("EXPERIMENT ONLY" in line and "never flash" in line.lower() for line in comment):
        raise ValueError("KGSL experiment config must retain an explicit never-flash warning")
    return {
        "result": "PASS",
        "production": str(production),
        "production_kgsl": "disabled pending runtime ownership/firmware/vendor-HAL acceptance",
        "production_drm_msm": prod["CONFIG_DRM_MSM"],
        "experiment": str(experiment),
        "experiment_kgsl": "enabled for compile/link CI only",
        "bakasu_manual_hook": prod["CONFIG_KSU_MANUAL_HOOK"],
        "release_decision": "do not flash KGSL experiment before runtime and boot-to-home acceptance",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--production", type=Path, default=Path("arch/arm64/configs/synthink_beryllium.config"))
    parser.add_argument("--experiment", type=Path, default=Path("arch/arm64/configs/synthink_beryllium_kgsl_experiment.config"))
    args = parser.parse_args()
    try:
        import json
        print(json.dumps(verify(args.production, args.experiment), indent=2))
    except (OSError, ValueError) as exc:
        raise SystemExit(f"CONFIG SAFETY ERROR: {exc}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
