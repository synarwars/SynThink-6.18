#!/system/bin/sh
# SPDX-License-Identifier: GPL-2.0
# SynThink 6.18.70 POCO F1 installer — single Image.gz-dtb, Chimera-style flow.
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

BLOCK=/dev/block/bootdevice/by-name/boot;
IS_SLOT_DEVICE=0;
RAMDISK_COMPRESSION=auto;
PATCH_VBMETA_FLAG=auto;

. tools/ak3-core.sh;

ui_print "SynThink 6.18.70 - POCO F1 Beryllium";
[ -e "$BLOCK" ] || abort "Boot partition not found: $BLOCK";
[ -s "$AKHOME/Image.gz-dtb" ] || abort "Single Image.gz-dtb payload is missing.";

# Diagnostic collectors are read-only; no boot snapshot or restore utility is installed.
for tool in collect_recovery_failure_evidence.sh collect_runtime_evidence.sh; do
  [ -s "$AKHOME/tools/$tool" ] || abort "Diagnostic tool is missing: $tool";
  cp "$AKHOME/tools/$tool" /sdcard/"$tool" || abort "Cannot copy diagnostic tool: $tool";
  chmod 0755 /sdcard/"$tool";
done;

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
ui_print "SynThink kernel written.";
ui_print "After failed boot, recovery diagnostics: sh /sdcard/collect_recovery_failure_evidence.sh";
ui_print "After Android starts, runtime diagnostics: su -c 'sh /sdcard/collect_runtime_evidence.sh'";
ui_print "No previous-boot restore utility or boot snapshot is included.";
