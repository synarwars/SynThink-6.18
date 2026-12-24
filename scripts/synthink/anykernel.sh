#!/system/bin/sh
# SPDX-License-Identifier: GPL-2.0
# SynThink 6.18.70 POCO F1 installer — Chimera-style single Image.gz-dtb.
properties() { '
kernel.string=SynThink 6.18.70 by @synarwars
do.devicecheck=1
do.modules=0
do.systemless=1
do.cleanup=1
do.cleanuponabort=0
device.name1=beryllium
device.name2=Pocophone F1
device.name3=POCO F1
'; }

block=/dev/block/bootdevice/by-name/boot;
is_slot_device=0;
ramdisk_compression=auto;
patch_vbmeta_flag=auto;
BLOCK="$block";

. tools/ak3-core.sh;

ui_print "SynThink 6.18.70 - POCO F1 Beryllium";
[ -e "$BLOCK" ] || abort "Boot partition not found: $BLOCK";
[ -s "$AKHOME/Image.gz-dtb" ] || abort "Single Image.gz-dtb payload is missing.";

BACKUP_DIR=/sdcard/SynThink-backups;
[ -d /sdcard ] && [ -w /sdcard ] || abort "Internal storage is not mounted/writable. Mount /data in recovery; no partition was changed.";
mkdir -p "$BACKUP_DIR" || abort "Cannot create boot backup directory.";
STAMP="$(date +%Y%m%d-%H%M%S)";
BACKUP="$BACKUP_DIR/boot-before-SynThink-6.18.70-$STAMP.img";
command -v blockdev >/dev/null 2>&1 || abort "blockdev is required to verify the boot partition size; no partition was changed.";
PARTITION_BYTES="$(blockdev --getsize64 "$BLOCK" 2>/dev/null)" || abort "Cannot determine boot partition size; no partition was changed.";
[ "$PARTITION_BYTES" -eq 67108864 ] || abort "Unexpected boot partition size: $PARTITION_BYTES bytes; expected 67108864. Refusing to flash.";
command -v sha256sum >/dev/null 2>&1 || abort "sha256sum is required to verify the rollback image; no partition was changed.";
ui_print "Saving exact pre-install boot partition...";
dd if="$BLOCK" of="$BACKUP" bs=1048576 count="$((PARTITION_BYTES / 1048576))" 2>/dev/null || abort "Boot backup failed; refusing to flash.";
BACKUP_BYTES=$(wc -c < "$BACKUP" | tr -d ' ');
[ "$BACKUP_BYTES" -eq "$PARTITION_BYTES" ] || abort "Boot snapshot size $BACKUP_BYTES does not match boot partition size $PARTITION_BYTES. Refusing to flash.";
sync;
sha256sum "$BACKUP" > "$BACKUP.sha256" || abort "Cannot checksum boot backup.";
sha256sum -c "$BACKUP.sha256" >/dev/null 2>&1 || abort "Boot snapshot checksum verification failed; refusing to flash.";
BACKUP_MAGIC="$(dd if="$BACKUP" bs=1 count=8 2>/dev/null)";
[ "$BACKUP_MAGIC" = "ANDROID!" ] || abort "Pre-install partition is not a valid Android boot image; refusing to flash.";
[ -s "$AKHOME/tools/restore_previous_boot.sh" ] || abort "Previous-boot restore tool is missing.";
cp "$AKHOME/tools/restore_previous_boot.sh" "$BACKUP_DIR/restore-previous-boot.sh" || abort "Cannot install previous-boot restore tool.";
chmod 0755 "$BACKUP_DIR/restore-previous-boot.sh";
for tool in collect_recovery_failure_evidence.sh collect_runtime_evidence.sh; do
  [ -s "$AKHOME/tools/$tool" ] || abort "Diagnostic tool is missing: $tool";
  cp "$AKHOME/tools/$tool" "$BACKUP_DIR/$tool" || abort "Cannot install diagnostic tool: $tool";
  chmod 0755 "$BACKUP_DIR/$tool";
done;
ui_print "Verified pre-install boot snapshot: $BACKUP";
ui_print "Unpacking current boot; retaining ROM ramdisk and boot metadata...";
dump_boot;
patch_cmdline "msm.skip_gpu" "msm.skip_gpu=1";
patch_cmdline "drm.debug" "drm.debug=0x1ff";
patch_cmdline "loglevel" "loglevel=8";
patch_cmdline "ignore_loglevel" "ignore_loglevel";
grep -R -q "msm.skip_gpu=1" "$SPLITIMG" || abort "Could not persist KGSL GPU ownership cmdline; no boot write attempted.";
grep -R -q "drm.debug=0x1ff" "$SPLITIMG" || abort "Could not persist DRM diagnostic cmdline; no boot write attempted.";
grep -R -q "loglevel=8" "$SPLITIMG" || abort "Could not persist verbose kernel loglevel; no boot write attempted.";
grep -R -q "ignore_loglevel" "$SPLITIMG" || abort "Could not persist ignore_loglevel; no boot write attempted.";
ui_print "Writing single Image.gz-dtb with AnyKernel3...";
write_boot;
ui_print "SynThink kernel written. Pre-install boot snapshot is on internal storage.";
ui_print "Rollback from recovery terminal: sh /sdcard/SynThink-backups/restore-previous-boot.sh";
ui_print "After failed boot, collect pstore: sh /sdcard/SynThink-backups/collect_recovery_failure_evidence.sh";
ui_print "After Android starts, collect runtime: su -c sh /sdcard/SynThink-backups/collect_runtime_evidence.sh";
ui_print "Snapshot restores the exact boot image present before installation; it is not guaranteed factory stock."
