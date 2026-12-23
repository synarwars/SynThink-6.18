#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Fail closed on Beryllium first-stage boot-critical kernel config omissions."""

from __future__ import annotations
import argparse
from pathlib import Path


REQUIRED_BUILTIN = {
    "CONFIG_BLK_DEV_INITRD": "initramfs support",
    "CONFIG_DEVTMPFS": "device node population",
    "CONFIG_DEVTMPFS_MOUNT": "early devtmpfs mount",
    "CONFIG_MODULES": "vendor module loading",
    "CONFIG_SCSI": "SCSI core for UFS",
    "CONFIG_SCSI_UFSHCD": "UFS host core",
    "CONFIG_SCSI_UFSHCD_PLATFORM": "platform UFS host",
    "CONFIG_SCSI_UFS_QCOM": "Qualcomm UFS host glue",
    "CONFIG_BLK_DEV_DM": "device mapper for Android logical/verified partitions",
    "CONFIG_DM_VERITY": "Android verified block devices",
    "CONFIG_EXT4_FS": "ext4 system/vendor partitions",
    "CONFIG_FS_ENCRYPTION": "Android userdata encryption",
    "CONFIG_ANDROID_BINDER_IPC": "Android Binder IPC",
    "CONFIG_ANDROID_BINDERFS": "Binder filesystem",
    "CONFIG_SERIAL_MSM": "Qualcomm early serial",
    "CONFIG_SERIAL_MSM_CONSOLE": "Qualcomm serial console",
    "CONFIG_PINCTRL_MSM": "Qualcomm pin controller",
    "CONFIG_PINCTRL_SDM845": "SDM845 pin controller",
    "CONFIG_QCOM_RPMH": "Qualcomm RPMh power controller",
    "CONFIG_QCOM_RPMHPD": "Qualcomm RPMh power domains",
    "CONFIG_QCOM_COMMAND_DB": "Qualcomm command database",
    "CONFIG_QCOM_AOSS_QMP": "Qualcomm AOSS power management",
    "CONFIG_ARM_SMMU": "Qualcomm IOMMU/SMMU",
    "CONFIG_REGULATOR_QCOM_SPMI": "PMIC SPMI regulators",
    "CONFIG_SECURITY_SELINUX": "Android SELinux",
    "CONFIG_DRM": "display framework",
    "CONFIG_DRM_MSM": "MSM DPU/DSI display",
    "CONFIG_BACKLIGHT_CLASS_DEVICE": "panel backlight framework",
    "CONFIG_TOUCHSCREEN_NOVATEK_NVT_TS": "Tianma Novatek touchscreen",
    "CONFIG_TOUCHSCREEN_EDT_FT5X06": "EBBG FocalTech touchscreen",
    "CONFIG_ANDROID_BINDER_DEVICES": 'binder,hwbinder,vndbinder',
}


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


def validate(path: Path) -> list[str]:
    config = read_config(path)
    errors = []
    for key, description in REQUIRED_BUILTIN.items():
        expected = '"binder,hwbinder,vndbinder"' if key == "CONFIG_ANDROID_BINDER_DEVICES" else "y"
        actual = config.get(key, "n")
        if actual != expected:
            errors.append(f"{key}: expected {expected}, got {actual} ({description})")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path, help="final merged .config after olddefconfig")
    args = parser.parse_args()
    errors = validate(args.config)
    if errors:
        raise SystemExit("BOOT CONFIG BLOCKED:\n" + "\n".join(errors))
    print("PASS: UFS, device-mapper/verity, ext4/fscrypt, Binder, devtmpfs, console, SDM845 pinctrl, PMIC regulators, SELinux, display and both touch drivers are built-in.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
