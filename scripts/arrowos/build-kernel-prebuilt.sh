#!/usr/bin/env bash
set -euo pipefail

KERNEL_DIR="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$KERNEL_DIR"
LLVM_HOME="${LLVM_HOME:-/opt/llvm-23.1.8}"
OUT="$KERNEL_DIR/out/arrowos"
DTB_OUT="$OUT/arch/arm64/boot/dts/qcom"
IMAGE_OUT="$OUT/Image.gz-dtb"

for tool in "$LLVM_HOME/bin/clang" "$LLVM_HOME/bin/llvm-ar" "$LLVM_HOME/bin/llvm-nm" fdtget dtc depmod; do
    command -v "$tool" >/dev/null 2>&1 || [[ -x "$tool" ]] || { echo "Missing tool: $tool" >&2; exit 1; }
done
export PATH="$LLVM_HOME/bin:$PATH"
export ARCH=arm64
export LLVM="$LLVM_HOME/bin/"
export CC="$LLVM_HOME/bin/clang"
export KBUILD_BUILD_USER="${KBUILD_BUILD_USER:-SynThink-CI}"
export KBUILD_BUILD_HOST="${KBUILD_BUILD_HOST:-arrowos-build}"
export LOCALVERSION="${LOCALVERSION:--SynThink}"

# Import the exact Linux-6.18-portable FTS driver before Kconfig reads the
# touchscreen menu. The checked-in copy is a reference snapshot, not the
# build input; the SHA-pinned SynThink 5.4 source is always re-imported.
command -v curl >/dev/null 2>&1 || { echo "Missing curl for pinned FTS source import" >&2; exit 1; }
SOURCE="$KERNEL_DIR/out/SynThink-5.4-source.zip"
mkdir -p "$(dirname "$SOURCE")"
curl --fail --location --retry 5 --retry-all-errors \
  "https://github.com/synarwars/SynThink-5.4/releases/download/source-5.4.302/SynThink-5.4-source.zip" \
  -o "$SOURCE"
echo "38007c795ea4b235ddf7c36fc61220f6349fdaeacf51547af9c13e42340462b9  $SOURCE" | sha256sum -c -
python3 scripts/synthink/import_fts_touchscreen_54.py --source-zip "$SOURCE" --kernel-root "$KERNEL_DIR"
rm -f "$SOURCE"
python3 scripts/synthink/check_beryllium_fts_port.py
python3 scripts/arrowos/check_beryllium_ft8719_port.py
python3 scripts/synthink/test_kgsl_pool_618.py

rm -rf "$OUT"
mkdir -p "$OUT"
python3 scripts/synthink/prepare_kgsl_in_tree.py
scripts/kconfig/merge_config.sh -m -O "$OUT" arch/arm64/configs/defconfig arch/arm64/configs/synthink_beryllium.config
scripts/config --file "$OUT/.config" -e TOUCHSCREEN_FTS_MI -e TOUCHSCREEN_NT36XXX_BERYLLIUM -e DRM_PANEL_EBBG_FT8719 -e DRM_PANEL_NOVATEK_NT36672A
make -j"$(nproc)" O="$OUT" ARCH=arm64 LLVM="$LLVM" CC="$CC" olddefconfig

python3 scripts/synthink/check_beryllium_config_safety.py
python3 scripts/synthink/check_beryllium_boot_config.py "$OUT/.config" --panel-variant both
python3 scripts/synthink/check_beryllium_panel_port.py
python3 scripts/arrowos/check_beryllium_ft8719_port.py
python3 scripts/synthink/check_beryllium_display_handoff.py
python3 scripts/synthink/check_beryllium_board_revisions.py
DTBS=(
  sdm845-xiaomi-beryllium-p0-v2-tianma
  sdm845-xiaomi-beryllium-p0-v2.1-tianma
  sdm845-xiaomi-beryllium-p1-v2.1-tianma
  sdm845-xiaomi-beryllium-p2-v2.1-tianma
  sdm845-xiaomi-beryllium-mp-v2.1-tianma
  sdm845-xiaomi-beryllium-p0-v2-ebbg
  sdm845-xiaomi-beryllium-p0-v2-1-ebbg
  sdm845-xiaomi-beryllium-p1-v2-1-ebbg
  sdm845-xiaomi-beryllium-p2-v2-1-ebbg
  sdm845-xiaomi-beryllium-mp-v2-1-ebbg
)
for dtb in "${DTBS[@]}"; do
    make -j"$(nproc)" O="$OUT" ARCH=arm64 LLVM="$LLVM" "qcom/$dtb.dtb"
    test -s "$DTB_OUT/$dtb.dtb"
done
python3 scripts/synthink/validate_beryllium_ten_dtbs.py "$DTB_OUT" --panel both

# Build the actual kernel before checking composite archives and final symbols.
# Every Kbuild output is under OUT (out/arrowos), never the repository root.
make -j"$(nproc)" O="$OUT" ARCH=arm64 LLVM="$LLVM" CC="$CC" Image.gz
test -s "$OUT/arch/arm64/boot/Image.gz"
python3 scripts/synthink/verify_kgsl_archive.py "$LLVM_HOME/bin/llvm-ar" "$LLVM_HOME/bin/llvm-nm" "$OUT"
python3 scripts/synthink/verify_kgsl_link.py "$LLVM_HOME/bin/llvm-ar" "$LLVM_HOME/bin/llvm-nm" "$OUT"
python3 scripts/synthink/verify_builtin_gpu_param.py "$OUT/vmlinux" "$LLVM_HOME/bin/llvm-nm"

KERNELRELEASE="$(make -s O="$OUT" ARCH=arm64 LLVM="$LLVM" kernelrelease)"
case "$KERNELRELEASE" in 6.18.70|6.18.70-*) ;; *) echo "Unexpected kernel release: $KERNELRELEASE" >&2; exit 1 ;; esac

# Install every configured module for the matching Android vendor image.
MODULE_ROOT="$OUT/modules"
mkdir -p "$MODULE_ROOT"
if grep -qx 'CONFIG_MODULES=y' "$OUT/.config"; then
    make -j"$(nproc)" O="$OUT" ARCH=arm64 LLVM="$LLVM" modules
    make O="$OUT" ARCH=arm64 LLVM="$LLVM" INSTALL_MOD_PATH="$MODULE_ROOT" INSTALL_MOD_STRIP=1 modules_install
    MODDIR="$MODULE_ROOT/lib/modules/$KERNELRELEASE"
    test -d "$MODDIR"
    find "$MODDIR" -type f -name '*.ko' -printf '%f
' | sort > "$OUT/modules.load"
    depmod -b "$MODULE_ROOT" "$KERNELRELEASE"
else
    : > "$OUT/modules.load"
fi

python3 scripts/synthink/build_five_dtb_image.py "$OUT/arch/arm64/boot/Image.gz" "$DTB_OUT" nvt "$OUT/Image.gz-dtb-nvt"
python3 scripts/synthink/build_five_dtb_image.py "$OUT/arch/arm64/boot/Image.gz" "$DTB_OUT" fts "$OUT/Image.gz-dtb-fts"
cp "$OUT/Image.gz-dtb-nvt" "$IMAGE_OUT"
test -s "$OUT/Image.gz-dtb-nvt" && test -s "$OUT/Image.gz-dtb-fts"
echo "PASS: one universal kernel compiled with NVT+FTS; NVT and FTS five-DTB payloads emitted"
echo "KERNELRELEASE=$KERNELRELEASE"
echo "TOUCH_DRIVERS=NVT+FTS"
echo "MODULE_COUNT=$(find "$MODULE_ROOT/lib/modules" -type f -name '*.ko' 2>/dev/null | wc -l)"
