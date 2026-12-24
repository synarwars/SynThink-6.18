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
        "CONFIG_NVMEM_QCOM_QFPROM": "y",
        "CONFIG_BACKLIGHT_CLASS_DEVICE": "y",
        "CONFIG_TOUCHSCREEN_FTS_MI": "y",
        "CONFIG_FB": "y",
        "CONFIG_KSU": "y",
        "CONFIG_KSU_MANUAL_HOOK": "y",
        "CONFIG_KALLSYMS_ALL": "y",
    }
    for key, expected in required_prod.items():
        actual = prod.get(key, "n")
        if actual != expected:
            raise ValueError(f"production config {key}: expected {expected}, got {actual}")
    for key in ("CONFIG_QCOM_KGSL", "CONFIG_QCOM_KGSL_UPSTREAM"):
        if prod.get(key, "n") != "y":
            raise ValueError(f"production config must enable {key}=y for the Beryllium Adreno 630 GPU stack")
        if exp.get(key, "n") != "y":
            raise ValueError(f"KGSL reference config must explicitly enable {key}=y")
    for key in ("CONFIG_DRM_MSM", "CONFIG_KSU", "CONFIG_KSU_MANUAL_HOOK"):
        if exp.get(key, "n") != "y":
            raise ValueError(f"KGSL reference config must preserve {key}=y")
    fts_import = Path(__file__).with_name("import_fts_touchscreen_54.py")
    if not fts_import.is_file():
        raise ValueError("SynThink 5.4 Action #203 FTS import/port script is missing")
    fts_import_source = fts_import.read_text(encoding="utf-8")
    if "38007c795ea4b235ddf7c36fc61220f6349fdaeacf51547af9c13e42340462b9" not in fts_import_source:
        raise ValueError("FTS import must pin the exact SynThink 5.4 source archive used by Action #203")
    touchscreen_kconfig = Path("drivers/input/touchscreen/Kconfig").read_text(encoding="utf-8")
    touchscreen_makefile = Path("drivers/input/touchscreen/Makefile").read_text(encoding="utf-8")
    edt_source = Path("drivers/input/touchscreen/edt-ft5x06.c").read_text(encoding="utf-8")
    if 'source "drivers/input/touchscreen/focaltech_touch_mi/Kconfig"' not in touchscreen_kconfig:
        raise ValueError("FocalTech MI Kconfig import point is missing")
    if "obj-$(CONFIG_TOUCHSCREEN_FTS_MI)" not in touchscreen_makefile:
        raise ValueError("FocalTech MI Makefile import point is missing")
    if '"focaltech,ft8719"' in edt_source:
        raise ValueError("generic EDT driver must not steal the FTS FT8719 node from SynThink 5.4 FocalTech")
    common_dts = Path("arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium-common.dtsi").read_text(encoding="utf-8")
    for label, fragments in {
        "fts_int_active:": ('pins = "gpio31";', "bias-pull-up;", "input-enable;"),
        "fts_reset_active:": ('pins = "gpio32";', "bias-pull-up;", "output-high;"),
        "fts_int_suspend:": ('pins = "gpio31";', "bias-pull-down;", "input-enable;"),
        "fts_reset_suspend:": ('pins = "gpio32";', "bias-pull-down;", "output-low;"),
    }.items():
        start = common_dts.find(label)
        end = common_dts.find("\\n\\t};", start)
        if start < 0 or end < 0:
            raise ValueError(f"missing FTS pinctrl state: {label}")
        state = common_dts[start:end]
        missing = [fragment for fragment in fragments if fragment not in state]
        if missing:
            raise ValueError(f"{label}: incorrect FTS pinctrl electrical state: {missing}")
    for path in Path("arch/arm64/boot/dts/qcom").glob("sdm845-xiaomi-beryllium-*-ebbg.dts"):
        source = path.read_text(encoding="utf-8")
        if 'compatible = "focaltech,focal";' not in source:
            raise ValueError(f"{path.name}: FTS must bind to the SynThink 5.4 FocalTech driver")
        for prop in ("focaltech,reset-gpio", "focaltech,irq-gpio", "focaltech,display-coords",
                     "vddio-supply", "lab-supply", "ibb-supply"):
            if prop not in source:
                raise ValueError(f"{path.name}: missing SynThink 5.4 FTS property {prop}")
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
    if "boot-before-SynThink-6.18.70-" not in installer:
        raise ValueError("installer must save a clearly named pre-install boot snapshot")
    if "blockdev --getsize64" not in installer or "sha256sum" not in installer:
        raise ValueError("installer must verify boot partition size and snapshot checksum before writing")
    rollback = Path(__file__).with_name("restore_previous_boot.sh")
    if not rollback.is_file():
        raise ValueError("previous-boot recovery restore tool is missing")
    rollback_source = rollback.read_text(encoding="utf-8")
    for fragment in ("blockdev --getsize64", "sha256sum -c", 'MAGIC="$(dd if="$BACKUP"',
                     '"ANDROID!"', "dd if=", "cmp -s",
                     "not necessarily the ROM factory-stock image"):
        if fragment not in rollback_source:
            raise ValueError(f"previous-boot restore tool is missing safety check: {fragment}")
    if "restore_stock_boot.sh" in installer or "restore-stock-boot.sh" in installer:
        raise ValueError("rollback helper must not be mislabeled as a guaranteed factory-stock restore")
    if "restore-previous-boot.sh" not in installer:
        raise ValueError("installer must print and install the recovery rollback command")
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
        "release_decision": "KGSL is enabled in the test ZIP; verify GMU/ZAP/SQE firmware, KGSL probe, GPU HAL, bootanimation and HOME on device",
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
