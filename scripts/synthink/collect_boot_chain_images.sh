#!/system/bin/sh
# Read-only dump of boot-chain partitions for private structural inspection.
# Run from rooted Android/Termux; NEVER write these files back to block devices.
set -eu

OUT="${1:-/sdcard/Download/SynThink-boot-chain-evidence}"
if [ "$(id -u)" != "0" ]; then
  echo "ERROR: root is required. Run through su -c." >&2
  exit 1
fi
mkdir -p "$OUT"

find_partition() {
  name="$1"
  for base in /dev/block/bootdevice/by-name /dev/block/by-name; do
    if [ -e "$base/$name" ]; then
      printf '%s\n' "$base/$name"
      return 0
    fi
  done
  return 1
}

dump_partition() {
  name="$1"
  required="$2"
  if ! source="$(find_partition "$name")"; then
    if [ "$required" = "yes" ]; then
      echo "ERROR: required partition '$name' not found in by-name paths." >&2
      return 1
    fi
    echo "SKIP: optional partition '$name' not present."
    return 0
  fi

  destination="$OUT/$name.img"
  echo "READ: $source -> $destination"
  if command -v blockdev >/dev/null 2>&1; then
    blockdev --getsize64 "$source" 2>/dev/null | sed "s/^/$name.bytes=/" >> "$OUT/partition-metadata.txt" || true
  fi
  dd if="$source" of="$destination" bs=4M 2>"$OUT/$name-dd.log"
  test -s "$destination"
  echo "OK: $name ($(wc -c < "$destination") bytes)"
}

{
  echo "device=$(getprop ro.product.device 2>/dev/null || true)"
  echo "model=$(getprop ro.product.model 2>/dev/null || true)"
  echo "kernel=$(uname -a 2>/dev/null || true)"
  echo "slot_suffix=$(getprop ro.boot.slot_suffix 2>/dev/null || true)"
  echo "verifiedbootstate=$(getprop ro.boot.verifiedbootstate 2>/dev/null || true)"
  echo "vbmeta_device_state=$(getprop ro.boot.vbmeta.device_state 2>/dev/null || true)"
} > "$OUT/device-context.txt"

: > "$OUT/partition-metadata.txt"
dump_partition boot yes
dump_partition dtbo yes
dump_partition vendor_boot no
dump_partition vbmeta no
dump_partition vbmeta_system no

{
  echo "=== by-name links ==="
  for base in /dev/block/bootdevice/by-name /dev/block/by-name; do
    if [ -d "$base" ]; then
      echo "[$base]"
      ls -l "$base" 2>/dev/null || true
    fi
  done
} > "$OUT/by-name.txt"

(
  cd "$OUT"
  sha256sum *.img > SHA256SUMS.txt
)

if command -v tar >/dev/null 2>&1; then
  tar -czf "$OUT.tar.gz" -C "$OUT" .
  echo "Archive: $OUT.tar.gz"
fi

echo "Read-only boot-chain capture complete. No partition was modified."
echo "Share the archive privately for inspection; do not commit boot images to the public repository."
