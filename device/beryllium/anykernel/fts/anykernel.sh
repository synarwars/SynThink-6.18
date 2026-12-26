# AnyKernel3 installer for POCO F1 Beryllium - FocalTech FTS / EBBG panel
# Upstream AnyKernel3 core is fetched by the packaging workflow.
properties() { '
kernel.string=SynThink 6.18 FTS (EBBG FT8719)
do.devicecheck=1
do.modules=0
do.systemless=0
do.cleanup=1
do.cleanuponabort=0
device.name1=beryllium
device.name2=
device.name3=
device.name4=
device.name5=
supported.versions=
supported.patchlevels=
'; }

BLOCK=/dev/block/bootdevice/by-name/boot;
IS_SLOT_DEVICE=0;
RAMDISK_COMPRESSION=auto;
PATCH_VBMETA_FLAG=auto;

. tools/ak3-core.sh;

ui_print " "
ui_print " SynThink 6.18 - POCO F1 Beryllium"
ui_print " Touch: FocalTech FTS FT8719"
ui_print " Panel/DTB: EBBG"
ui_print " Boot partition only; existing ramdisk preserved."
ui_print " "

dump_boot;
write_boot;
