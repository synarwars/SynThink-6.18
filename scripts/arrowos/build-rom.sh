#!/usr/bin/env bash
set -euo pipefail

TOP="$(cd "${ANDROID_BUILD_TOP:-.}" && pwd)"
KERNEL="$TOP/kernel/xiaomi/sdm845"
LLVM_HOME="${LLVM_HOME:-/opt/llvm-23.1.8}"
PANEL_VARIANT="${PANEL_VARIANT:-nvt}"

[[ -s "$TOP/build/envsetup.sh" ]] || { echo "Missing ArrowOS source tree at $TOP" >&2; exit 1; }
[[ -s "$KERNEL/scripts/arrowos/build-kernel-prebuilt.sh" ]] || { echo "Missing SynThink kernel project" >&2; exit 1; }

export ANDROID_BUILD_TOP="$TOP"
export LLVM_HOME PANEL_VARIANT

"$KERNEL/scripts/arrowos/build-kernel-prebuilt.sh"
"$KERNEL/scripts/arrowos/prepare-beryllium.sh"

cd "$TOP"
source build/envsetup.sh
lunch arrow_beryllium-userdebug
mka bacon

PRODUCT_OUT="$TOP/out/target/product/beryllium"
for image in boot.img system.img system_ext.img vendor.img vbmeta.img; do
    [[ -s "$PRODUCT_OUT/$image" ]] || { echo "Missing required image: $image" >&2; exit 1; }
done
[[ $(stat -c '%s' "$PRODUCT_OUT/boot.img") -le 67092480 ]] || { echo "boot.img exceeds physical boot partition" >&2; exit 1; }
[[ $(stat -c '%s' "$PRODUCT_OUT/system.img") -le 3221225472 ]] || { echo "system.img exceeds system partition" >&2; exit 1; }
[[ $(stat -c '%s' "$PRODUCT_OUT/system_ext.img") -le 872415232 ]] || { echo "system_ext.img exceeds physical cust partition" >&2; exit 1; }
[[ $(stat -c '%s' "$PRODUCT_OUT/vendor.img") -le 1073741824 ]] || { echo "vendor.img exceeds vendor partition" >&2; exit 1; }

UNPACK="$TOP/system/tools/mkbootimg/unpack_bootimg.py"
[[ -s "$UNPACK" ]] || { echo "Missing Android unpack_bootimg.py" >&2; exit 1; }
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
python3 "$UNPACK" --boot_img "$PRODUCT_OUT/boot.img" --out "$TMP"
python3 - "$PRODUCT_OUT/boot.img" <<'PY'
import struct, sys
data = open(sys.argv[1], "rb").read(48)
if data[:8] != b"ANDROID!":
    raise SystemExit("Invalid Android boot image magic")
version = struct.unpack_from("<I", data, 40)[0]
if version != 1:
    raise SystemExit(f"Expected boot header v1, got v{version}")
print("PASS: boot image header version 1")
PY
cmp "$TMP/kernel" "$KERNEL/out/arrowos/Image.gz-dtb"

TARGET_FILES="$(find "$PRODUCT_OUT/obj/PACKAGING" -type f -name '*target_files*.zip' -print -quit)"
[[ -n "$TARGET_FILES" ]] || { echo "Missing target_files archive; refusing to skip partition metadata audit." >&2; exit 1; }
unzip -p "$TARGET_FILES" META/misc_info.txt > "$TMP/misc_info.txt"
if grep -Eq '^use_dynamic_partitions=true$|^dynamic_partition_list=.+; then
    echo "ERROR: target_files enables dynamic partitions on this non-dynamic device." >&2
    exit 1
fi
AVBTOOL="$TOP/external/avb/avbtool.py"
[[ -s "$AVBTOOL" ]] || { echo "Missing avbtool.py" >&2; exit 1; }
python3 "$AVBTOOL" info_image --image "$PRODUCT_OUT/vbmeta.img" > "$TMP/vbmeta-info.txt"
grep -q 'Minimum libavb version' "$TMP/vbmeta-info.txt"

ROM_ZIP="$(find "$PRODUCT_OUT" -maxdepth 1 -type f -name '*.zip' ! -name '*target_files*' -print -quit)"
[[ -n "$ROM_ZIP" ]] || { echo "No flashable ROM ZIP found in $PRODUCT_OUT" >&2; exit 1; }
unzip -t "$ROM_ZIP"
echo "PASS: ArrowOS ROM ZIP, partition sizes, non-dynamic metadata, AVB vbmeta, boot header v1, and embedded SynThink Image.gz-dtb verified."
echo "ROM_ZIP=$ROM_ZIP"
 "$TMP/misc_info.txt"; then
    echo "ERROR: target_files enables dynamic partitions on this non-dynamic device." >&2
    exit 1
fi
AVBTOOL="$TOP/external/avb/avbtool.py"
[[ -s "$AVBTOOL" ]] || { echo "Missing avbtool.py" >&2; exit 1; }
python3 "$AVBTOOL" info_image --image "$PRODUCT_OUT/vbmeta.img" > "$TMP/vbmeta-info.txt"
grep -q 'Minimum libavb version' "$TMP/vbmeta-info.txt"

ROM_ZIP="$(find "$PRODUCT_OUT" -maxdepth 1 -type f -name '*.zip' ! -name '*target_files*' -print -quit)"
[[ -n "$ROM_ZIP" ]] || { echo "No flashable ROM ZIP found in $PRODUCT_OUT" >&2; exit 1; }
unzip -t "$ROM_ZIP"
echo "PASS: ArrowOS ROM ZIP, partition sizes, non-dynamic metadata, AVB vbmeta, boot header v1, and embedded SynThink Image.gz-dtb verified."
echo "ROM_ZIP=$ROM_ZIP"
