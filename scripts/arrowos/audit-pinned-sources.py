#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Audit the pinned ArrowOS 13.1 + Beryllium Android 13 source set."""
from __future__ import annotations
import json
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "local_manifests/arrow-6.18.xml"
LOCK = {
    "arrow_manifest": ("ArrowOS", "android_manifest", "df3205b97248c9b95e5c98d02655873e978d2679"),
    "arrow_vendor": ("ArrowOS", "android_vendor_arrow", "8623df9497f3dab1869c4f1e56e055d30756dce4"),
    "device": ("LineageOS", "android_device_xiaomi_beryllium", "30581c3f82849ad13dac61ea0917e758eb99027b"),
    "common": ("LineageOS", "android_device_xiaomi_sdm845-common", "1b44daa6f589c4ada505537641c42276d733256f"),
    "vendor": ("TheMuppets", "proprietary_vendor_xiaomi_beryllium", "59e1029e647d95d3624951a53609e48e9fcc454e"),
    "vendor_common": ("TheMuppets", "proprietary_vendor_xiaomi_sdm845-common", "71cb379dea1ee34be2d3cf976bf31347d33046d9"),
}

def raw(owner: str, repo: str, rev: str, path: str) -> str:
    url = f"https://raw.githubusercontent.com/{owner}/{repo}/{rev}/{path}"
    req = urllib.request.Request(url, headers={"User-Agent": "SynThink-ArrowOS-source-audit"})
    with urllib.request.urlopen(req, timeout=45) as response:
        return response.read().decode("utf-8", errors="replace")

def require(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit("FAIL: " + message)

def main() -> None:
    require(MANIFEST.is_file(), f"missing {MANIFEST}")
    tree = ET.parse(MANIFEST).getroot()
    projects = {p.attrib["path"]: p.attrib for p in tree.findall("project")}
    expected = {
        "device/xiaomi/beryllium": ("LineageOS", "android_device_xiaomi_beryllium", LOCK["device"][2]),
        "device/xiaomi/sdm845-common": ("LineageOS", "android_device_xiaomi_sdm845-common", LOCK["common"][2]),
        "vendor/xiaomi/beryllium": ("TheMuppets", "proprietary_vendor_xiaomi_beryllium", LOCK["vendor"][2]),
        "vendor/xiaomi/sdm845-common": ("TheMuppets", "proprietary_vendor_xiaomi_sdm845-common", LOCK["vendor_common"][2]),
        "kernel/xiaomi/sdm845": ("synarwars", "SynThink-6.18", "refs/heads/arrow-6.18"),
    }
    for path, (owner, repo, revision) in expected.items():
        require(path in projects, f"local manifest missing {path}")
        p = projects[path]
        require(p.get("name") == repo, f"{path}: unexpected repo {p.get('name')}")
        require(p.get("revision") == revision, f"{path}: unexpected revision {p.get('revision')}")
        if owner != "synarwars":
            require(p.get("remote") == "github", f"{path}: expected github remote")
    print("PASS: local manifest contains all five expected projects and pinned revisions")

    arrow_xml = raw("ArrowOS", "android_manifest", LOCK["arrow_manifest"][2], "arrow.xml")
    default_xml = raw("ArrowOS", "android_manifest", LOCK["arrow_manifest"][2], "default.xml")
    require('revision="refs/heads/arrow-13.1"' in arrow_xml, "ArrowOS manifest is not on arrow-13.1")
    require('path="vendor/arrow"' in arrow_xml and 'name="android_vendor_arrow"' in arrow_xml,
            "ArrowOS vendor project is not declared in upstream manifest")
    require("android-13.0.0_r75" in default_xml, "unexpected Android 13 base tag")\n    require('<include name="arrow.xml" />' in default_xml, "default manifest does not include ArrowOS project manifest")
    arrow_packages = raw("ArrowOS", "android_vendor_arrow", LOCK["arrow_vendor"][2], "config/packages.mk")
    for forbidden in ("GmsCore", "GoogleServicesFramework", "Phonesky", "GoogleBackupTransport"):
        require(forbidden not in arrow_packages, f"ArrowOS package list unexpectedly includes {forbidden}")
    print("PASS: ArrowOS 13.1 manifest/vendor baseline and vanilla package list")

    device_board = raw("LineageOS", "android_device_xiaomi_beryllium", LOCK["device"][2], "BoardConfig.mk")
    device_make = raw("LineageOS", "android_device_xiaomi_beryllium", LOCK["device"][2], "device.mk")
    products = raw("LineageOS", "android_device_xiaomi_beryllium", LOCK["device"][2], "AndroidProducts.mk")
    fstab = raw("LineageOS", "android_device_xiaomi_beryllium", LOCK["device"][2], "rootdir/etc/fstab.qcom")
    common_board = raw("LineageOS", "android_device_xiaomi_sdm845-common", LOCK["common"][2], "BoardConfigCommon.mk")
    common_product = raw("LineageOS", "android_device_xiaomi_sdm845-common", LOCK["common"][2], "sdm845.mk")
    require("TARGET_OTA_ASSERT_DEVICE := beryllium" in device_board, "device tree assert is not beryllium")
    require("device/xiaomi/sdm845-common/BoardConfigCommon.mk" in device_board, "device tree does not inherit SDM845 common")
    require("device/xiaomi/sdm845-common/sdm845.mk" in device_make, "device make does not inherit SDM845 common product")
    require("lineage_beryllium.mk" in products, "LineageOS 20 product baseline is missing")
    for line in (
        "/dev/block/by-name/system                    /system",
        "/dev/block/by-name/cust                      /system_ext",
        "/dev/block/by-name/vendor                    /vendor",
    ):
        require(line in fstab, f"fstab does not contain expected physical mapping: {line.strip()}")
    for setting in (
        "BOARD_BOOT_HEADER_VERSION := 1",
        "BOARD_KERNEL_PAGESIZE := 4096",
        "BOARD_SYSTEMIMAGE_PARTITION_SIZE := 3221225472",
        "BOARD_SYSTEM_EXTIMAGE_PARTITION_SIZE := 872415232",
        "BOARD_VENDORIMAGE_PARTITION_SIZE := 1073741824",
    ):
        require(setting in common_board, f"common BoardConfig missing {setting}")
    require("BOARD_SUPER_PARTITION" not in common_board, "common BoardConfig unexpectedly enables super partition")
    require("TARGET_KERNEL_CONFIG := vendor/xiaomi/mi845_defconfig" in common_board,
            "expected old 4.9 kernel config baseline changed; overlay needs review")
    require("TARGET_KERNEL_CONFIG += vendor/xiaomi/beryllium.config" in device_board,
            "expected old device 4.9 config fragment changed; overlay needs review")
    print("PASS: Android 13 Beryllium device/common tree and physical partition layout")

    vendor = raw("TheMuppets", "proprietary_vendor_xiaomi_beryllium", LOCK["vendor"][2], "beryllium-vendor.mk")
    vendor_board = raw("TheMuppets", "proprietary_vendor_xiaomi_beryllium", LOCK["vendor"][2], "BoardConfigVendor.mk")
    vendor_common = raw("TheMuppets", "proprietary_vendor_xiaomi_sdm845-common", LOCK["vendor_common"][2], "sdm845-common-vendor.mk")
    vendor_common_board = raw("TheMuppets", "proprietary_vendor_xiaomi_sdm845-common", LOCK["vendor_common"][2], "BoardConfigVendor.mk")
    require("vendor/xiaomi/beryllium" in vendor, "Beryllium proprietary vendor makefile is empty or invalid")
    require("vendor/xiaomi/sdm845-common" in vendor_common, "SDM845 common proprietary vendor makefile is empty or invalid")
    require("DO NOT MODIFY" in vendor_board and "DO NOT MODIFY" in vendor_common_board,
            "generated vendor BoardConfig files are missing")
    print("PASS: matching Android 13 vendor and SDM845 common proprietary source pins")

    print("PASS: source audit complete. This verifies source compatibility inputs, not a ROM build or device boot.")

if __name__ == "__main__":
    main()
