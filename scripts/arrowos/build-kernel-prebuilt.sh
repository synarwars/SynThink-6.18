#!/usr/bin/env bash
set -euo pipefail

KERNEL_DIR="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$KERNEL_DIR"
LLVM_HOME="${LLVM_HOME:-/opt/llvm-23.1.8}"
OUT="$KERNEL_DIR/out/arrowos"
DTB_OUT="$OUT/arch/arm64/boot/dts/qcom"
IMAGE_OUT="$OUT/Image.gz-dtb"
PANEL="${PANEL_VARIANT:-nvt}"
case "$PANEL" in
    nvt|fts) ;;
    *) echo "ERROR: PANEL_VARIANT must be nvt or fts" >&2; exit 2 ;;
esac
if [[ "$PANEL" == "fts" ]]; then
    test -d drivers/input/touchscreen/focaltech_touch_mi || {
        echo "ERROR: FTS/FT8719 driver source is not ported into this 6.18 tree yet." >&2
        exit 3
    }
fi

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

rm -rf "$OUT"
mkdir -p "$OUT"
python3 scripts/synthink/prepare_kgsl_in_tree.py
scripts/kconfig/merge_config.sh -m -O "$OUT" arch/arm64/configs/defconfig arch/arm64/configs/synthink_beryllium.config
if [[ "$PANEL" == "fts" ]]; then
    scripts/config --file "$OUT/.config" -e TOUCHSCREEN_FTS_MI -d TOUCHSCREEN_NT36XXX_BERYLLIUM
else
    scripts/config --file "$OUT/.config" -d TOUCHSCREEN_FTS_MI -e TOUCHSCREEN_NT36XXX_BERYLLIUM
fi
make -j"$(nproc)" O="$OUT" ARCH=arm64 LLVM="$LLVM" CC="$CC" olddefconfig

python3 scripts/synthink/check_beryllium_config_safety.py
python3 scripts/synthink/check_beryllium_boot_config.py "$OUT/.config" --panel-variant "$PANEL"
python3 scripts/synthink/check_beryllium_panel_port.py
python3 scripts/synthink/check_beryllium_display_handoff.py
python3 scripts/synthink/check_beryllium_board_revisions.py
if [[ "$PANEL" == "nvt" ]]; then\n    python3 scripts/synthink/check_beryllium_nt36xxx_port.py\nelse\n    python3 scripts/arrowos/check_beryllium_ft8719_port.py\nfi
python3 -m unittest discover -s scripts/synthink -p 'test_*.py' -v

grep -qx 'CONFIG_KSU=y' "$OUT/.config"
grep -qx 'CONFIG_KSU_MANUAL_HOOK=y' "$OUT/.config"
grep -qx 'CONFIG_ANDROID_BINDER_IPC=y' "$OUT/.config"
grep -qx 'CONFIG_SCSI_UFS_QCOM=y' "$OUT/.config"
grep -qx 'CONFIG_DRM_MSM=y' "$OUT/.config"
grep -qx 'CONFIG_DRM_MSM_DPU=y' "$OUT/.config"
grep -qx 'CONFIG_DRM_MSM_DSI=y' "$OUT/.config"
grep -qx 'CONFIG_QCOM_KGSL=y' "$OUT/.config"

mkdir -p "$OUT/security/selinux"
cc -O2 -Wall -Werror -Isecurity/selinux/include security/selinux/genheaders.c -o "$OUT/security/selinux/genheaders"
"$OUT/security/selinux/genheaders" "$OUT/security/selinux/flask.h" "$OUT/security/selinux/av_permissions.h"

make -j"$(nproc)" O="$OUT" ARCH=arm64 LLVM="$LLVM" CC="$CC" KCFLAGS="-I$OUT/security/selinux" Image.gz
test -s "$OUT/arch/arm64/boot/Image.gz"

if [[ "$PANEL" == nvt ]]; then
    DTBS=(
      sdm845-xiaomi-beryllium-p0-v2-tianma
      sdm845-xiaomi-beryllium-p0-v2.1-tianma
      sdm845-xiaomi-beryllium-p1-v2.1-tianma
      sdm845-xiaomi-beryllium-p2-v2.1-tianma
      sdm845-xiaomi-beryllium-mp-v2.1-tianma
    )
else
    DTBS=(
      sdm845-xiaomi-beryllium-p0-v2-ebbg
      sdm845-xiaomi-beryllium-p0-v2-1-ebbg
      sdm845-xiaomi-beryllium-p1-v2-1-ebbg
      sdm845-xiaomi-beryllium-p2-v2-1-ebbg
      sdm845-xiaomi-beryllium-mp-v2-1-ebbg
    )
fi
for dtb in "${DTBS[@]}"; do
    make -j"$(nproc)" O="$OUT" ARCH=arm64 LLVM="$LLVM" "qcom/$dtb.dtb"
    test -s "$DTB_OUT/$dtb.dtb"
done
python3 scripts/synthink/validate_beryllium_ten_dtbs.py "$DTB_OUT" --panel "$PANEL"
python3 scripts/synthink/verify_kgsl_archive.py "$LLVM_HOME/bin/llvm-ar" "$LLVM_HOME/bin/llvm-nm"
python3 scripts/synthink/verify_kgsl_link.py "$LLVM_HOME/bin/llvm-ar" "$LLVM_HOME/bin/llvm-nm"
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
    find "$MODDIR" -type f -name '*.ko' -printf '%f\n' | sort > "$OUT/modules.load"
    depmod -b "$MODULE_ROOT" "$KERNELRELEASE"
else
    : > "$OUT/modules.load"
fi

python3 scripts/synthink/build_five_dtb_image.py "$OUT/arch/arm64/boot/Image.gz" "$DTB_OUT" "$PANEL" "$IMAGE_OUT"
test -s "$IMAGE_OUT"
echo "PASS: $IMAGE_OUT"
echo "KERNELRELEASE=$KERNELRELEASE"
echo "PANEL_VARIANT=$PANEL"
echo "MODULE_COUNT=$(find "$MODULE_ROOT/lib/modules" -type f -name '*.ko' 2>/dev/null | wc -l)"
