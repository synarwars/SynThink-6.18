#!/sbin/sh
# SPDX-License-Identifier: GPL-2.0
# Restore the exact boot partition snapshot taken immediately before SynThink installation.
set -eu

BLOCK=/dev/block/bootdevice/by-name/boot
BACKUP_DIR=/sdcard/SynThink-backups
BACKUP="$(ls -1t "$BACKUP_DIR"/boot-before-SynThink-6.18.70-*.img 2>/dev/null | head -n 1)"

[ "$(id -u)" = 0 ] || { echo "Run this script as root from TWRP/OrangeFox recovery." >&2; exit 1; }
[ -n "$BACKUP" ] && [ -f "$BACKUP" ] || { echo "No pre-install boot snapshot found in $BACKUP_DIR." >&2; exit 1; }
[ -e "$BLOCK" ] || { echo "Boot partition not found: $BLOCK" >&2; exit 1; }

BYTES="$(wc -c < "$BACKUP" | tr -d ' ')"
[ "$BYTES" -eq 67108864 ] || { echo "Snapshot size mismatch: $BYTES bytes; expected 67108864." >&2; exit 1; }
command -v sha256sum >/dev/null 2>&1 || { echo "sha256sum is required; refusing to write an unchecked snapshot." >&2; exit 1; }
[ -s "$BACKUP.sha256" ] || { echo "Snapshot checksum file is missing." >&2; exit 1; }
(cd "$BACKUP_DIR" && sha256sum -c "$(basename "$BACKUP").sha256") || {
  echo "Snapshot checksum failed; boot partition was not changed." >&2
  exit 1
}

echo "Restoring the boot image that was installed BEFORE SynThink..."
dd if="$BACKUP" of="$BLOCK" bs=1048576 || { echo "Restore write failed." >&2; exit 1; }
sync
RESTORED_HASH="$(dd if="$BLOCK" bs=1048576 2>/dev/null | sha256sum | awk '{print $1}')"
EXPECTED_HASH="$(sha256sum "$BACKUP" | awk '{print $1}')"
[ "$RESTORED_HASH" = "$EXPECTED_HASH" ] || {
  echo "Read-back verification failed. Do not reboot; remain in recovery." >&2
  exit 1
}
echo "Previous boot image restored and read-back checksum verified."
echo "This is the pre-install boot image, not necessarily the ROM factory-stock image."
