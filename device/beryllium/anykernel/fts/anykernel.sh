# AnyKernel3 installer for POCO F1 Beryllium - FocalTech FTS / EBBG panel
# SynThink 6.18.70; same boot ownership and ramdisk policy as NVT package.

properties() { '
kernel.string=SynThink 6.18.70 FTS FT8719 by @synarwars
do.devicecheck=1
do.modules=0
do.systemless=1
do.cleanup=1
do.cleanuponabort=0
device.name1=beryllium
device.name2=PocoF1
device.name3=
device.name4=
device.name5=
supported.versions=
supported.patchlevels=
supported.vendorpatchlevels=
'; }

BLOCK=/dev/block/bootdevice/by-name/boot;
IS_SLOT_DEVICE=0;
RAMDISK_COMPRESSION=auto;
PATCH_VBMETA_FLAG=auto;

. tools/ak3-core.sh;

ui_print "Installing SynThink 6.18.70 FTS for POCO F1 (beryllium)";
[ -e "$BLOCK" ] || abort "Boot partition not found: $BLOCK";
[ -s "$AKHOME/Image.gz-dtb" ] || abort "Single root Image.gz-dtb payload is missing.";

for tool in collect_recovery_failure_evidence.sh collect_runtime_evidence.sh; do
    [ -s "$AKHOME/tools/$tool" ] || abort "Diagnostic tool is missing from ZIP: $tool";
    if [ -d /sdcard ]; then
        if cp "$AKHOME/tools/$tool" /sdcard/"$tool"; then
            chmod 0755 /sdcard/"$tool" || ui_print "WARNING: could not chmod /sdcard/$tool";
        else
            ui_print "WARNING: /sdcard unavailable; diagnostic tool remains inside ZIP: $tool";
        fi
    else
        ui_print "WARNING: /sdcard is not mounted; diagnostic tool remains inside ZIP: $tool";
    fi
done;

dump_boot;
patch_cmdline "msm.skip_gpu" "msm.skip_gpu=1";
grep -R -q "msm.skip_gpu=1" "$SPLITIMG" || abort "Could not set KGSL single-owner cmdline; no boot write attempted.";
write_boot;
ui_print "SynThink 6.18.70 FTS installed.";
ui_print "No previous-boot restore utility or boot snapshot is included.";
