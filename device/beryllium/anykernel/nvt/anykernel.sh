# AnyKernel3 installer for POCO F1 Beryllium - Novatek NVT / Tianma panel
# Upstream AnyKernel3 core is fetched by the packaging workflow.
properties() { '
kernel.string=SynThink 6.18 NVT (Tianma NT36672A)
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
PATCH_VBMETA_FLAG=0;

. tools/ak3-core.sh;

ui_print " "
ui_print " SynThink 6.18 - POCO F1 Beryllium"
ui_print " Touch: Novatek NVT NT36672A"
ui_print " Panel/DTB: Tianma"
ui_print " Boot partition only; existing ramdisk preserved."
ui_print " "

dump_boot;
write_boot;
