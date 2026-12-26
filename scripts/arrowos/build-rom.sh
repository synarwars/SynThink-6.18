#!/usr/bin/env bash
set -euo pipefail

TOP="$(cd "${ANDROID_BUILD_TOP:-.}" && pwd)"
KERNEL="$TOP/kernel/xiaomi/sdm845"
OUT="$KERNEL/out/arrowos"

[[ -s "$TOP/build/envsetup.sh" ]] || { echo "Missing ArrowOS source tree at $TOP" >&2; exit 1; }
[[ -s "$OUT/Image.gz-dtb-nvt" && -s "$OUT/Image.gz-dtb-fts" ]] || {
    echo "Missing universal NVT+FTS kernel outputs. Run scripts/arrowos/build-kernel-prebuilt.sh first." >&2
    exit 1
}
grep -qx 'CONFIG_TOUCHSCREEN_NT36XXX_BERYLLIUM=y' "$OUT/.config"
grep -qx 'CONFIG_TOUCHSCREEN_FTS_MI=y' "$OUT/.config"
grep -qx 'CONFIG_DRM_PANEL_NOVATEK_NT36672A=y' "$OUT/.config"
grep -qx 'CONFIG_DRM_PANEL_EBBG_FT8719=y' "$OUT/.config"

# Do not silently build an NVT-only ROM and label it universal. Both appended
# payloads share one kernel binary, but each contains five DTBs with identical
# Qualcomm board/MSM match tuples across panel vendors. The recovery installer
# must detect the installed panel and select the matching payload before boot.
SELECTOR="$KERNEL/scripts/arrowos/select-beryllium-panel-payload.sh"
if [[ ! -s "$SELECTOR" ]]; then
    echo "RELEASE BLOCKED: universal kernel is built, but single-ROM recovery panel detection/boot-payload selection is not implemented." >&2
    echo "No ROM ZIP will be produced until the selector is present and hardware-tested." >&2
    exit 42
fi

echo "Panel selector present; run the complete ROM build only after selector validation is added to CI."
exit 43
