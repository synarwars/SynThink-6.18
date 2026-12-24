#!/system/bin/sh
# SPDX-License-Identifier: GPL-2.0
# Read-only stock boot/DTBO evidence capture for POCO F1 (Beryllium).
# Run on the phone from a root shell; this script never writes a block device.

set -eu

OUT="${1:-/sdcard/Download/SynThink-stock-boot-evidence}"
if [ "$(id -u)" != "0" ]; then
  echo "ERROR: root is required to read boot and DTBO partitions." >&2
  exit 1
fi
mkdir -p "$OUT"

find_block() {
  for candidate in "$@"; do
    if [ -b "$candidate" ] && [ -r "$candidate" ]; then
      printf '%s\n' "$candidate"
      return 0
    fi
  done
  return 1
}

BOOT_SOURCE="${BOOT_SOURCE:-}"
if [ -z "$BOOT_SOURCE" ]; then
  BOOT_SOURCE="$(find_block \
    /dev/block/bootdevice/by-name/boot \
    /dev/block/by-name/boot \
    /dev/block/sde45)" || {
      echo "ERROR: boot partition not found. Set BOOT_SOURCE to the read-only boot block path." >&2
      exit 1
    }
fi
if [ ! -r "$BOOT_SOURCE" ]; then
  echo "ERROR: boot source is not readable: $BOOT_SOURCE" >&2
  exit 1
fi

DTBO_SOURCE="${DTBO_SOURCE:-}"
if [ -z "$DTBO_SOURCE" ]; then
  DTBO_SOURCE="$(find_block \
    /dev/block/bootdevice/by-name/dtbo \
    /dev/block/by-name/dtbo \
    /dev/block/sde37)" || DTBO_SOURCE=""
fi

{
  echo "capture_time=$(date -u 2>/dev/null || date)"
  echo "device=$(getprop ro.product.device 2>/dev/null || true)"
  echo "build_fingerprint=$(getprop ro.build.fingerprint 2>/dev/null || true)"
  echo "boot_source=$BOOT_SOURCE"
  echo "dtbo_source=${DTBO_SOURCE:-NOT_FOUND}"
  echo "kernel=$(uname -a 2>/dev/null || true)"
  echo "verified_boot_state=$(getprop ro.boot.verifiedbootstate 2>/dev/null || true)"
  echo "vbmeta_device_state=$(getprop ro.boot.vbmeta.device_state 2>/dev/null || true)"
  echo "vbmeta_avb_version=$(getprop ro.boot.avb_version 2>/dev/null || true)"
  echo "slot_suffix=$(getprop ro.boot.slot_suffix 2>/dev/null || true)"
  echo "boot_device=$(getprop ro.boot.bootdevice 2>/dev/null || true)"
  echo "board_id_bytes=$(od -An -N8 -tx1 /proc/device-tree/qcom,board-id 2>/dev/null | tr -d ' \n' || true)"
  echo "msm_id_bytes=$(od -An -N8 -tx1 /proc/device-tree/qcom,msm-id 2>/dev/null | tr -d ' \n' || true)"
} > "$OUT/boot-chain.txt"

{
  echo "=== read-only partition links ==="
  for base in /dev/block/bootdevice/by-name /dev/block/by-name; do
    [ -d "$base" ] || continue
    ls -l "$base" 2>/dev/null || true
  done
} > "$OUT/partition-map.txt"

{
  echo "=== kernel command line ==="
  cat /proc/cmdline 2>/dev/null || true
  echo "=== bootconfig ==="
  cat /proc/bootconfig 2>/dev/null || true
} > "$OUT/boot-args.txt"

: > "$OUT/fstab-files.txt"
for fstab in /vendor/etc/fstab.qcom /system/etc/fstab.qcom \
             /first_stage_ramdisk/fstab.qcom /vendor/etc/fstab.default; do
  [ -r "$fstab" ] || continue
  {
    echo "===== $fstab ====="
    cat "$fstab"
  } >> "$OUT/fstab-files.txt"
done

echo "Reading boot partition (read-only)..."
dd if="$BOOT_SOURCE" of="$OUT/boot-stock.img" bs=4M 2>/dev/null
test -s "$OUT/boot-stock.img"

if [ -n "$DTBO_SOURCE" ] && [ -r "$DTBO_SOURCE" ]; then
  echo "Reading DTBO partition (read-only)..."
  dd if="$DTBO_SOURCE" of="$OUT/dtbo-stock.img" bs=4M 2>/dev/null
  test -s "$OUT/dtbo-stock.img"
else
  echo "DTBO partition not found; no DTBO image copied." > "$OUT/dtbo-status.txt"
fi

for vbmeta_name in vbmeta vbmeta_system vbmeta_vendor; do
  vbmeta_source=""
  if [ -b "/dev/block/bootdevice/by-name/$vbmeta_name" ] && [ -r "/dev/block/bootdevice/by-name/$vbmeta_name" ]; then
    vbmeta_source="/dev/block/bootdevice/by-name/$vbmeta_name"
  elif [ -b "/dev/block/by-name/$vbmeta_name" ] && [ -r "/dev/block/by-name/$vbmeta_name" ]; then
    vbmeta_source="/dev/block/by-name/$vbmeta_name"
  fi
  if [ -n "$vbmeta_source" ]; then
    echo "Reading $vbmeta_name partition (read-only)..."
    dd if="$vbmeta_source" of="$OUT/$vbmeta_name-stock.img" bs=4M 2>/dev/null
    test -s "$OUT/$vbmeta_name-stock.img"
  fi
done

{
  echo "=== image sizes ==="
  for image in "$OUT"/*.img; do
    [ -s "$image" ] && wc -c "$image"
  done
  echo "=== SHA256 ==="
  set -- "$OUT/boot-stock.img"
  for image in "$OUT"/*.img; do
    [ "$image" = "$OUT/boot-stock.img" ] && continue
    [ -s "$image" ] && set -- "$@" "$image"
  done
  sha256sum "$@"
} > "$OUT/SHA256SUMS.txt"

if command -v tar >/dev/null 2>&1; then
  tar -czf "$OUT.tar.gz" -C "$OUT" .
fi

echo "Evidence saved: $OUT"
[ ! -f "$OUT.tar.gz" ] || echo "Archive: $OUT.tar.gz"
echo "Read-only capture complete. No partition was modified."
