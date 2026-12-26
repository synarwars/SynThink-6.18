#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Fail closed on Beryllium first-stage boot-critical kernel config omissions."""

from __future__ import annotations
import argparse
from pathlib import Path


REQUIRED_BUILTIN = {
    "CONFIG_BLK_DEV_INITRD": "initramfs support",
    "CONFIG_PROC_FS": "Android procfs",
    "CONFIG_SYSFS": "Android sysfs",
    "CONFIG_TMPFS": "Android tmpfs",
    "CONFIG_DEVTMPFS": "device node population",
    "CONFIG_DEVTMPFS_MOUNT": "early devtmpfs mount",
    "CONFIG_MODULES": "vendor module loading",
    "CONFIG_SCSI": "SCSI core for UFS",
    "CONFIG_SCSI_UFSHCD": "UFS host core",
    "CONFIG_SCSI_UFSHCD_PLATFORM": "platform UFS host",
    "CONFIG_SCSI_UFS_QCOM": "Qualcomm UFS host glue",
    "CONFIG_PHY_QCOM_QMP_UFS": "Qualcomm SDM845 UFS QMP PHY",
    "CONFIG_BLK_DEV_DM": "device mapper for Android verified/block partitions",
    "CONFIG_DM_VERITY": "Android verified block devices",
    "CONFIG_EXT4_FS": "ext4 system/vendor/userdata partitions",
    "CONFIG_F2FS_FS": "F2FS userdata alternative advertised by ROM fstab",
    "CONFIG_F2FS_FS_SECURITY": "F2FS SELinux security labels",
    "CONFIG_FS_ENCRYPTION": "fscrypt framework",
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
    "CONFIG_MFD_SPMI_PMIC": "PMI8998 SPMI PMIC parent/MFD",
    "CONFIG_USB": "USB core",
    "CONFIG_USB_COMMON": "USB common framework",
    "CONFIG_USB_GADGET": "USB gadget framework for Android peripheral mode",
    "CONFIG_USB_CONFIGFS": "Android configfs USB gadget",
    "CONFIG_USB_CONFIGFS_F_FS": "FunctionFS for ADB",
    "CONFIG_USB_DWC3": "Synopsys DWC3 controller",
    "CONFIG_USB_DWC3_QCOM": "Qualcomm SDM845 DWC3 glue",
    "CONFIG_PHY_QCOM_QUSB2": "Qualcomm QUSB2 USB2 PHY",
    "CONFIG_PHY_QCOM_QMP": "Qualcomm QMP PHY framework",
    "CONFIG_PHY_QCOM_QMP_USB": "Qualcomm QMP USB3 PHY driver",
    "CONFIG_DEBUG_FS": "runtime USB debugfs inspection",
    "CONFIG_TRACING": "kernel trace events for USB runtime",
    "CONFIG_PSTORE": "persistent kernel log framework",
    "CONFIG_PSTORE_RAM": "Beryllium ramoops RAM backend",
    "CONFIG_PSTORE_CONSOLE": "previous-boot console capture",
    "CONFIG_PSTORE_PMSG": "persistent userspace diagnostic messages",
    "CONFIG_USB_MON": "usbmon packet/event capture",
    "CONFIG_SECURITY_SELINUX": "Android SELinux",
    "CONFIG_DRM": "display framework",
    "CONFIG_DRM_FBDEV_EMULATION": "Android legacy framebuffer compatibility",
    "CONFIG_DRM_MSM_KMS_FBDEV": "MSM DRM fbdev bridge for Android display HAL compatibility",
    "CONFIG_DRM_MSM": "MSM DPU/DSI display",
    "CONFIG_DRM_MSM_DPU": "SDM845 DPU display controller",
    "CONFIG_DRM_MSM_DSI": "SDM845 MIPI-DSI host",
    "CONFIG_DRM_MSM_DSI_10NM_PHY": "SDM845 10nm DSI PHY",
    "CONFIG_NVMEM_QCOM_QFPROM": "Adreno 630 speed-bin fuse access",
    "CONFIG_QCOM_KGSL": "built-in Qualcomm Adreno 630 KGSL driver",
    "CONFIG_BACKLIGHT_CLASS_DEVICE": "panel backlight framework",
    "CONFIG_BACKLIGHT_QCOM_WLED": "PMI8998 WLED panel backlight driver",
    "CONFIG_TOUCHSCREEN_NT36XXX_BERYLLIUM": "Beryllium NT36672A vendor-protocol touchscreen at hardware I2C 0x62",
    "CONFIG_FW_LOADER": "Novatek firmware loader",
    "CONFIG_DRM_PANEL_NOVATEK_NT36672A": "Tianma NT36672A panel driver",
    "CONFIG_ANDROID_BINDER_DEVICES": "binder,hwbinder,vndbinder",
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


def validate(path: Path, panel_variant: str = "both") -> list[str]:
    config = read_config(path)
    errors = []
    required = dict(REQUIRED_BUILTIN)
    if panel_variant == "nvt":
        required.pop("CONFIG_TOUCHSCREEN_EDT_FT5X06", None)
    elif panel_variant == "fts":
        required.pop("CONFIG_TOUCHSCREEN_NT36XXX_BERYLLIUM", None)
        required["CONFIG_DRM_PANEL_EBBG_FT8719"] = "EBBG FT8719 panel driver"
        required["CONFIG_TOUCHSCREEN_FTS_MI"] = "FocalTech FT8719 touchscreen driver"
    elif panel_variant == "both":
        required["CONFIG_DRM_PANEL_EBBG_FT8719"] = "EBBG FT8719 panel driver"
        required["CONFIG_TOUCHSCREEN_FTS_MI"] = "FocalTech FT8719 touchscreen driver"
    else:
        raise ValueError(f"unsupported panel variant: {panel_variant}")
    for key, description in required.items():
        expected = '"binder,hwbinder,vndbinder"' if key == "CONFIG_ANDROID_BINDER_DEVICES" else "y"
        actual = config.get(key, "n")
        if actual != expected:
            errors.append(f"{key}: expected {expected}, got {actual} ({description})")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path, help="final merged .config after olddefconfig")
    parser.add_argument("--panel-variant", choices=("both", "nvt", "fts"), default="nvt")
    args = parser.parse_args()
    errors = validate(args.config, args.panel_variant)
    if errors:
        raise SystemExit("BOOT CONFIG BLOCKED:\n" + "\n".join(errors))
    print(f"PASS: initramfs, proc/sys/tmpfs, UFS, DM/verity, ext4/F2FS/fscrypt, Binder, console, SDM845 power/pinctrl, SELinux, display and {args.panel_variant} touchscreen configuration are built-in.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
