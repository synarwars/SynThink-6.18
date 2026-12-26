#!/usr/bin/env bash
set -euo pipefail

TOP="$(cd "${ANDROID_BUILD_TOP:-.}" && pwd)"
DEVICE="$TOP/device/xiaomi/beryllium"
COMMON="$TOP/device/xiaomi/sdm845-common"
KERNEL="$TOP/kernel/xiaomi/sdm845"
PRODUCTS="$DEVICE/AndroidProducts.mk"
COMMON_BOARD="$COMMON/BoardConfigCommon.mk"
DEVICE_BOARD="$DEVICE/BoardConfig.mk"
FSTAB="$DEVICE/rootdir/etc/fstab.qcom"

for file in "$PRODUCTS" "$COMMON_BOARD" "$DEVICE_BOARD" "$FSTAB" "$KERNEL/Makefile" "$KERNEL/arch/arm64/configs/synthink_beryllium.config"; do
    [[ -s "$file" ]] || { echo "ERROR: required source file missing: $file" >&2; exit 1; }
done

grep -Eq '/dev/block/by-name/system[[:space:]]+/system[[:space:]]+ext4.*first_stage_mount' "$FSTAB"
grep -Eq '/dev/block/by-name/cust[[:space:]]+/system_ext[[:space:]]+ext4.*first_stage_mount' "$FSTAB"
grep -Eq '/dev/block/by-name/vendor[[:space:]]+/vendor[[:space:]]+ext4.*first_stage_mount' "$FSTAB"
if grep -Eq 'super|dynamic_partitions|logical' "$FSTAB" "$COMMON_BOARD"; then
    echo "ERROR: dynamic/super partition assumptions detected; Beryllium target is non-dynamic." >&2
    exit 1
fi

python3 - "$PRODUCTS" "$COMMON_BOARD" "$DEVICE_BOARD" "$DEVICE/arrow_beryllium.mk" <<'PY'
from pathlib import Path
import re, sys

products, common_board, device_board, product_mk = map(Path, sys.argv[1:])
p = products.read_text()
if "arrow_beryllium.mk" not in p:
    pattern = r"(?m)^PRODUCT_MAKEFILES :=[ \t]*\\[ \t]*\n"
    replacement = "PRODUCT_MAKEFILES := \\\n    $(LOCAL_DIR)/arrow_beryllium.mk \\\n"
    p, count = re.subn(pattern, replacement, p, count=1)
    if count != 1:
        raise SystemExit("Could not safely add Arrow product to AndroidProducts.mk")
    if "COMMON_LUNCH_CHOICES :=" in p and "arrow_beryllium-userdebug" not in p:
        p += "\nCOMMON_LUNCH_CHOICES += \\\n    arrow_beryllium-user \\\n    arrow_beryllium-userdebug\n"
    products.write_text(p)

cb = common_board.read_text()
cb = re.sub(r"(?m)^TARGET_KERNEL_CONFIG\s*:=.*(?:\n|$)", "", cb)
prebuilt = "TARGET_PREBUILT_KERNEL := $(TOP)/kernel/xiaomi/sdm845/out/arrowos/Image.gz-dtb"
append_dtb = "TARGET_KERNEL_APPEND_DTB := false"
if prebuilt not in cb:
    cb += "\n# SynThink 6.18 prebuilt from the pinned kernel source revision.\n" + prebuilt + "\n"
if append_dtb not in cb:
    cb += "# Image.gz-dtb already contains its selected five-DTB payload; do not append again.\n" + append_dtb + "\n"
modules_dir = "$(TARGET_KERNEL_SOURCE)/out/arrowos/modules/lib/modules"
module_vars = (
    "BOARD_VENDOR_KERNEL_MODULES := $(shell find " + modules_dir + " -type f -name '*.ko' 2>/dev/null)\n"
    "BOARD_VENDOR_KERNEL_MODULES_LOAD := $(strip $(shell cat $(TARGET_KERNEL_SOURCE)/out/arrowos/modules.load 2>/dev/null))\n"
)
if "BOARD_VENDOR_KERNEL_MODULES_LOAD :=" not in cb:
    cb += "\n# SynThink 6.18 modules generated with the same kernel configuration.\n" + module_vars
common_board.write_text(cb)

db = device_board.read_text()
db = re.sub(r"(?m)^TARGET_KERNEL_CONFIG\s*\+=.*(?:\n|$)", "", db)
device_board.write_text(db)

product = """#
# ArrowOS 13.1 Vanilla product for Xiaomi POCO F1 (beryllium).
# GApps are intentionally not included.
#
$(call inherit-product, $(SRC_TARGET_DIR)/product/core_64_bit.mk)
$(call inherit-product, $(SRC_TARGET_DIR)/product/full_base_telephony.mk)
$(call inherit-product, device/xiaomi/beryllium/device.mk)
$(call inherit-product, vendor/arrow/config/common.mk)

PRODUCT_NAME := arrow_beryllium
PRODUCT_DEVICE := beryllium
PRODUCT_BRAND := Xiaomi
PRODUCT_MODEL := POCO F1
PRODUCT_MANUFACTURER := Xiaomi
PRODUCT_SYSTEM_NAME := beryllium
PRODUCT_CHARACTERISTICS := phone
PRODUCT_BUILD_PROP_OVERRIDES += TARGET_PRODUCT=beryllium
"""
if product_mk.exists() and product_mk.read_text() != product:
    raise SystemExit("arrow_beryllium.mk exists with unexpected contents; refusing to overwrite")
product_mk.write_text(product)
PY

grep -q 'arrow_beryllium.mk' "$PRODUCTS"
grep -q 'PRODUCT_NAME := arrow_beryllium' "$DEVICE/arrow_beryllium.mk"
grep -q 'vendor/arrow/config/common.mk' "$DEVICE/arrow_beryllium.mk"
grep -q 'TARGET_PREBUILT_KERNEL := $(TOP)/kernel/xiaomi/sdm845/out/arrowos/Image.gz-dtb' "$COMMON_BOARD"
grep -q 'TARGET_KERNEL_APPEND_DTB := false' "$COMMON_BOARD"
! grep -Eq '^TARGET_KERNEL_CONFIG[[:space:]]*[:+]?=' "$COMMON_BOARD" "$DEVICE_BOARD"
grep -q 'BOARD_SYSTEM_EXTIMAGE_PARTITION_SIZE := 872415232' "$COMMON_BOARD"
grep -q 'BOARD_VENDORIMAGE_PARTITION_SIZE := 1073741824' "$COMMON_BOARD"
grep -q 'BOARD_BOOT_HEADER_VERSION := 1' "$COMMON_BOARD"
grep -q 'BOARD_KERNEL_PAGESIZE := 4096' "$COMMON_BOARD"
echo "PASS: ArrowOS product overlay applied; non-dynamic system/cust/vendor layout preserved; SynThink prebuilt handoff configured."
