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
        "CONFIG_DRM_FBDEV_EMULATION": "y",
        "CONFIG_DRM_MSM": "y",
        "CONFIG_NVMEM_QCOM_QFPROM": "y",
        "CONFIG_PM_DEVFREQ": "y",
        "CONFIG_BACKLIGHT_CLASS_DEVICE": "y",
        "CONFIG_BACKLIGHT_QCOM_WLED": "y",
        "CONFIG_REGULATOR_QCOM_SPMI": "y",
        "CONFIG_MFD_SPMI_PMIC": "y",
        "CONFIG_FB": "y",
        "CONFIG_KSU": "y",
        "CONFIG_KSU_MANUAL_HOOK": "y",
        "CONFIG_KALLSYMS_ALL": "y",
    }
    for key, expected in required_prod.items():
        actual = prod.get(key, "n")
        if actual != expected:
            raise ValueError(f"production config {key}: expected {expected}, got {actual}")
    for key in ("CONFIG_QCOM_KGSL",):
        if prod.get(key, "n") != "y":
            raise ValueError(f"production config must enable {key}=y for the Beryllium Adreno 630 GPU stack")
        if exp.get(key, "n") != "y":
            raise ValueError(f"KGSL reference config must explicitly enable {key}=y")
    for key in ("CONFIG_ION", "CONFIG_ION_MSM_HEAPS", "CONFIG_QCOM_KGSL_A630_LEGACY_SQE", "CONFIG_DEVFREQ_GOV_QCOM_ADRENO_TZ"):
        if prod.get(key, "n") != "y" or exp.get(key, "n") != "y":
            raise ValueError(f"production and experiment configs must enable {key}=y")
    for key in ("CONFIG_DRM_MSM", "CONFIG_KSU", "CONFIG_KSU_MANUAL_HOOK"):
        if exp.get(key, "n") != "y":
            raise ValueError(f"KGSL reference config must preserve {key}=y")
    if prod.get("CONFIG_TOUCHSCREEN_NT36XXX_BERYLLIUM", "n") != "y":
        raise ValueError("production build must use the Beryllium NVT/NT36xxx driver at hardware I2C 0x62")
    if prod.get("CONFIG_TOUCHSCREEN_FTS_MI", "n") == "y":
        raise ValueError("production NVT/Tianma package must not compile the unvalidated FTS notifier driver")
    if prod.get("CONFIG_DRM_PANEL_EBBG_FT8719", "n") == "y":
        raise ValueError("production package is NVT/Tianma only; EBBG/FTS panel is not validated for this artifact")
    installer = Path(__file__).with_name("anykernel.sh").read_text(encoding="utf-8")
    if 'patch_cmdline "msm.skip_gpu" "msm.skip_gpu=1"' not in installer:
        raise ValueError("recovery installer must set msm.skip_gpu=1 so KGSL owns the shared Adreno node")
    if "select_beryllium_dtb" in installer or "Image.gz.kernel-source" in installer:
        raise ValueError("Chimera-style installer must not dynamically select DTBs or stage a separate Image.gz")
    if '[ -s "$AKHOME/Image.gz-dtb" ]' not in installer:
        raise ValueError("installer must require the single root Image.gz-dtb payload")
    for setting in (
        "BLOCK=/dev/block/bootdevice/by-name/boot;",
        "IS_SLOT_DEVICE=0;",
        "RAMDISK_COMPRESSION=auto;",
        "PATCH_VBMETA_FLAG=auto;",
    ):
        if setting not in installer:
            raise ValueError(f"installer must explicitly set pinned AnyKernel3 variable: {setting}")
    if "dump_boot;" not in installer or "write_boot;" not in installer:
        raise ValueError("installer must use the Chimera AnyKernel dump_boot/write_boot flow")
    if any(token in installer.lower() for token in ("backup_dir", "boot-before-synthink", "restore_previous_boot", "restore-previous-boot", "restore_stock_boot")):
        raise ValueError("installer must not create boot snapshots or expose a previous-boot restore utility")
    if (Path(__file__).with_name("restore_previous_boot.sh")).exists():
        raise ValueError("obsolete previous-boot restore utility must be deleted from source")
    for tool in ("collect_recovery_failure_evidence.sh", "collect_runtime_evidence.sh"):
        tool_path = Path(__file__).with_name(tool)
        if not tool_path.is_file():
            raise ValueError(f"required diagnostic tool is missing: {tool}")
        if tool not in installer:
            raise ValueError(f"installer must copy and expose the diagnostic tool: {tool}")
    comment = experiment.read_text(encoding="utf-8").splitlines()[:4]
    if not any("EXPERIMENT ONLY" in line and "never flash" in line.lower() for line in comment):
        raise ValueError("KGSL experiment config must retain an explicit never-flash warning")
    return {
        "result": "PASS",
        "production": str(production),
        "production_kgsl": "built-in; installer sets msm.skip_gpu=1 to keep DRM MSM from claiming Adreno",
        "production_drm_msm": prod["CONFIG_DRM_MSM"],
        "experiment": str(experiment),
        "experiment_kgsl": "enabled for compile/link CI only",
        "bakasu_manual_hook": prod["CONFIG_KSU_MANUAL_HOOK"],
        "release_decision": "NVT/Tianma-only test ZIP; verify GMU/ZAP/SQE firmware, KGSL probe, GPU HAL, bootanimation and HOME on device; FTS is not built into this artifact; no restore helper or boot snapshot is packaged",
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
