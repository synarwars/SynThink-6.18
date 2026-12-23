#!/system/bin/sh
# Read-only previous-boot failure evidence collector for TWRP/OrangeFox.
# Run as root after returning to recovery from a failed candidate boot.
set -eu

OUT="${1:-/sdcard/Download/SynThink-boot-failure}"
PSTORE="${PSTORE_PATH:-/sys/fs/pstore}"
mkdir -p "$OUT/pstore"

if [ "$(id -u)" != "0" ]; then
  echo "ERROR: root is required." >&2
  exit 1
fi

{
  echo "capture_context=recovery_after_failed_candidate_boot"
  echo "device=$(getprop ro.product.device 2>/dev/null || true)"
  echo "recovery_kernel=$(uname -a 2>/dev/null || true)"
  echo "pstore_path=$PSTORE"
  echo "capture_time=$(date -u 2>/dev/null || true)"
} > "$OUT/context.txt"

{
  echo "=== pstore listing ==="
  ls -la "$PSTORE" 2>&1 || true
} > "$OUT/pstore-list.txt"

copied=0
for file in "$PSTORE"/console-ramoops* "$PSTORE"/dmesg-ramoops*; do
  # Android /system/bin/sh leaves unmatched globs unchanged. Ignore those
  # literals and empty files rather than letting cp abort under set -e.
  [ -f "$file" ] || continue
  [ -s "$file" ] || continue
  name="$(basename "$file")"
  cp "$file" "$OUT/pstore/$name"
  copied=$((copied + 1))
  echo "Captured pstore/$name"
done

if [ -r /proc/last_kmsg ]; then
  cp /proc/last_kmsg "$OUT/last_kmsg.txt"
  echo "Captured /proc/last_kmsg"
fi

{
  echo "=== Recovery dmesg (not the failed kernel's dmesg) ==="
  dmesg 2>/dev/null \
    | grep -iE 'pstore|ramoops|boot|panic|oops|kgsl|adreno|drm|dsi|panel|firmware|touch' \
    | tail -n 500 || true
} > "$OUT/recovery-dmesg.txt"

{
  echo "=== Read-only partition symlinks ==="
  for base in /dev/block/bootdevice/by-name /dev/block/by-name; do
    if [ -d "$base" ]; then
      echo "[$base]"
      ls -l "$base" 2>/dev/null || true
    fi
  done
} > "$OUT/partition-map.txt"

echo "Previous-boot pstore files copied: $copied"
if [ "$copied" -eq 0 ] && [ ! -s "$OUT/last_kmsg.txt" ]; then
  echo "WARNING: no previous-boot console/dmesg pstore or last_kmsg is available."
fi

if command -v tar >/dev/null 2>&1; then
  tar -czf "$OUT.tar.gz" -C "$OUT" .
  echo "Archive: $OUT.tar.gz"
fi

echo "Read-only capture complete. Recovery dmesg is clearly separated from previous-boot pstore."
