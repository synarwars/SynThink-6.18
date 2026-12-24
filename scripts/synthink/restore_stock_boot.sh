#!/sbin/sh
# SPDX-License-Identifier: GPL-2.0
# Restore the newest full boot backup made by the SynThink Beryllium installer.
set -eu

BLOCK=/dev/block/bootdevice/by-name/boot
BACKUP_DIR=/sdcard/SynThink-backups
BACKUP="$(ls -t "$BACKUP_DIR"/boot-stock-before-SynThink-6.18.70-*.img 2>/dev/null | head -n 1)"
[ -n "$BACKUP" ] && [ -f "$BACKUP" ] || { echo "No SynThink stock boot backup found." >&2; exit 1; }
[ -e "$BLOCK" ] || { echo "Boot partition not found: $BLOCK" >&2; exit 1; }
BYTES="$(wc -c < "$BACKUP" | tr -d ' ')"
[ "$BYTES" -eq 67108864 ] || { echo "Backup size mismatch: $BYTES bytes." >&2; exit 1; }
if command -v sha256sum >/dev/null 2>&1 && [ -f "$BACKUP.sha256" ]; then
  sha256sum -c "$BACKUP.sha256" || { echo "Backup checksum failed." >&2; exit 1; }
fi
echo "Restoring $BACKUP to $BLOCK ..."
dd if="$BACKUP" of="$BLOCK" bs=1048576 || { echo "Restore write failed." >&2; exit 1; }
sync
echo "Stock boot restored. Reboot recovery/system as appropriate."
