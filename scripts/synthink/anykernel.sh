### AnyKernel3 Ramdisk Mod Script
## SynThink 6.18.70 - POCO F1 (beryllium)
## SynThinkV1 5.4-style AnyKernel3 flow; keep the required KGSL ownership guard.

properties() { '
kernel.string=SynThink 6.18.70 by @synarwars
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

# POCO F1 uses one A-only boot partition.
BLOCK=/dev/block/bootdevice/by-name/boot;
IS_SLOT_DEVICE=0;
RAMDISK_COMPRESSION=auto;
PATCH_VBMETA_FLAG=auto;

. tools/ak3-core.sh;

ui_print "Installing SynThink 6.18.70 for POCO F1 (beryllium)";
[ -e "$BLOCK" ] || abort "Boot partition not found: $BLOCK";
[ -s "$AKHOME/Image.gz-dtb" ] || abort "Single root Image.gz-dtb is missing.";

# Read-only diagnostics are copied to shared storage for a black-screen recovery capture.
for tool in collect_recovery_failure_evidence.sh collect_runtime_evidence.sh; do
  [ -s "$AKHOME/tools/$tool" ] || abort "Diagnostic tool is missing: $tool";
  cp "$AKHOME/tools/$tool" /sdcard/"$tool" || abort "Cannot copy diagnostic tool: $tool";
  chmod 0755 /sdcard/"$tool";
done;

dump_boot;
# Keep DRM MSM's DPU/DSI display components active while KGSL owns Adreno GPU.
patch_cmdline "msm.skip_gpu" "msm.skip_gpu=1";
grep -R -q "msm.skip_gpu=1" "$SPLITIMG" || abort "Could not set the KGSL single-owner guard; no boot write attempted.";
write_boot;
ui_print "SynThink 6.18.70 installed.";
ui_print "If boot fails, recovery capture: sh /sdcard/collect_recovery_failure_evidence.sh";
ui_print "If Android starts, runtime capture: su -c 'sh /sdcard/collect_runtime_evidence.sh'";
