#!/system/bin/sh
# SPDX-License-Identifier: GPL-2.0
# SynThink 6.18 Beryllium AnyKernel3 installer.
# Installs only the kernel into the existing boot image; preserves the ROM ramdisk.
properties() { '
kernel.string=SynThink 6.18.70 by @synarwars
do.devicecheck=1
do.modules=0
do.systemless=0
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
ui_print "Checking recovery DTB identity and boot partition...";

[ -e "$BLOCK" ] || abort "Boot partition not found: $BLOCK";
[ -r /proc/device-tree/qcom,board-id ] || [ -r /sys/firmware/devicetree/base/qcom,board-id ] || abort "Recovery DTB identity is unavailable; refusing to guess a board variant.";

DT_ROOT=/proc/device-tree;
[ -r "$DT_ROOT/qcom,board-id" ] || DT_ROOT=/sys/firmware/devicetree/base;

# A persistent full-partition backup is mandatory before any write.
BACKUP_DIR=/sdcard/SynThink-backups;
[ -d /sdcard ] && [ -w /sdcard ] || abort "Internal storage is not mounted/writable. Mount /data in recovery and retry; no partition was changed.";
mkdir -p "$BACKUP_DIR" || abort "Cannot create boot backup directory.";
STAMP="$(date +%Y%m%d-%H%M%S)"
BACKUP="$BACKUP_DIR/boot-stock-before-SynThink-6.18.70-$STAMP.img";
ui_print "Backing up current boot partition...";
dd if="$BLOCK" of="$BACKUP" bs=1048576 2>/dev/null || abort "Boot backup failed; refusing to flash.";
BACKUP_BYTES=$(wc -c < "$BACKUP" | tr -d ' ');
[ "$BACKUP_BYTES" -eq 67108864 ] || abort "Boot backup must be exactly 67108864 bytes; got $BACKUP_BYTES. Refusing to flash.";
sync;
if command -v sha256sum >/dev/null 2>&1; then
  sha256sum "$BACKUP" > "$BACKUP.sha256" || abort "Cannot checksum boot backup.";
fi;
[ -s "$AKHOME/tools/restore_stock_boot.sh" ] || abort "Rollback script is missing from installer.";
cp "$AKHOME/tools/restore_stock_boot.sh" "$BACKUP_DIR/restore-stock-boot.sh" || abort "Cannot install persistent rollback script.";
chmod 0755 "$BACKUP_DIR/restore-stock-boot.sh";
ui_print "Backup saved: $BACKUP ($BACKUP_BYTES bytes)";
ui_print "Rollback command: sh $BACKUP_DIR/restore-stock-boot.sh";

ui_print "Selecting exactly one of five Beryllium Tianma DTBs...";
sh tools/select_beryllium_dtb.sh "$DT_ROOT" "$AKHOME" "$AKHOME/Image.gz-dtb" || abort "DTB selection failed; no kernel write attempted.";
[ -s "$AKHOME/Image.gz-dtb" ] || abort "Selected Image.gz-dtb is missing.";
# AnyKernel3 searches Image.gz before Image.gz-dtb. Move the source only after
# DTB selection so write_boot can flash the selected combined Image.gz-dtb.
mv "$AKHOME/Image.gz" "$AKHOME/tools/Image.gz.kernel-source" || abort "Cannot move Image.gz source out of AnyKernel image search path; no kernel write attempted.";

ui_print "Unpacking existing boot image; retaining its ramdisk and boot metadata...";
dump_boot;
ui_print "Assigning Adreno 630 exclusively to KGSL; retaining DRM DPU/DSI...";
patch_cmdline "msm.skip_gpu" "msm.skip_gpu=1";
grep -R -q "msm.skip_gpu=1" "$SPLITIMG" || abort "Could not persist msm.skip_gpu=1 in the boot command line; no kernel write attempted.";
ui_print "Repacking boot image with SynThink kernel...";
write_boot;
ui_print "SynThink kernel written. Stock boot backup is on internal storage.";
ui_print "If Android does not boot, restore the saved boot image from recovery.";
