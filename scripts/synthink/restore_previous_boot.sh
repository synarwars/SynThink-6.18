#!/sbin/sh
# SPDX-License-Identifier: GPL-2.0
# Restore the exact boot partition snapshot taken immediately before SynThink installation.
set -eu

BLOCK=/dev/block/bootdevice/by-name/boot
BACKUP_DIR=/sdcard/SynThink-backups
BACKUP="${1:-}"

[ "$(id -u)" = 0 ] || { echo "Run this script as root from TWRP/OrangeFox recovery." >&2; exit 1; }
[ -e "$BLOCK" ] || { echo "Boot partition not found: $BLOCK" >&2; exit 1; }
command -v blockdev >/dev/null 2>&1 || { echo "blockdev is required; refusing to write." >&2; exit 1; }
command -v sha256sum >/dev/null 2>&1 || { echo "sha256sum is required; refusing to write." >&2; exit 1; }
command -v cmp >/dev/null 2>&1 || { echo "cmp is required for read-back verification; refusing to write." >&2; exit 1; }

if [ -z "$BACKUP" ]; then
  BACKUP="$(ls -1t "$BACKUP_DIR"/boot-before-SynThink-6.18.70-*.img 2>/dev/null | head -n 1)"
fi
[ -n "$BACKUP" ] && [ -f "$BACKUP" ] || { echo "No pre-install boot snapshot found in $BACKUP_DIR." >&2; exit 1; }

PARTITION_BYTES="$(blockdev --getsize64 "$BLOCK" 2>/dev/null)"
[ -n "$PARTITION_BYTES" ] && [ "$PARTITION_BYTES" -gt 0 ] || { echo "Cannot determine boot partition size." >&2; exit 1; }
BACKUP_BYTES="$(wc -c < "$BACKUP" | tr -d ' ')"
[ "$BACKUP_BYTES" -eq "$PARTITION_BYTES" ] || {
  echo "Snapshot size $BACKUP_BYTES does not match boot partition size $PARTITION_BYTES; boot was not changed." >&2
  exit 1
}
[ -s "$BACKUP.sha256" ] || { echo "Snapshot checksum file is missing; boot was not changed." >&2; exit 1; }
(cd "$(dirname "$BACKUP")" && sha256sum -c "$(basename "$BACKUP").sha256") || {
  echo "Snapshot checksum failed; boot partition was not changed." >&2
  exit 1
}
MAGIC="$(dd if="$BACKUP" bs=1 count=8 2>/dev/null)"
[ "$MAGIC" = "ANDROID!" ] || { echo "Snapshot is not an Android boot image; boot partition was not changed." >&2; exit 1; }

echo "Restoring the exact boot image present BEFORE SynThink installation..."
dd if="$BACKUP" of="$BLOCK" bs=1048576 || { echo "Restore write failed; remain in recovery." >&2; exit 1; }
sync

VERIFY="$BACKUP_DIR/boot-restore-readback.tmp"
rm -f "$VERIFY"
dd if="$BLOCK" of="$VERIFY" bs=1048576 2>/dev/null || {
  rm -f "$VERIFY"
  echo "Could not read back restored boot; remain in recovery." >&2
  exit 1
}
if ! cmp -s "$BACKUP" "$VERIFY"; then
  rm -f "$VERIFY"
  echo "Read-back verification failed. Do not reboot; remain in recovery." >&2
  exit 1
fi
rm -f "$VERIFY"
echo "Previous boot image restored and byte-for-byte read-back verified."
echo "This is the pre-install boot image, not necessarily the ROM factory-stock image."
