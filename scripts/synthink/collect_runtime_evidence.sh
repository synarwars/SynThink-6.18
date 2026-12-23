#!/system/bin/sh
# Read-only, minimal POCO F1 runtime evidence collector for SynThink 6.18.70.
# Run from a root shell: su -c 'sh collect_runtime_evidence.sh /sdcard/Download/SynThink-runtime-evidence'
set -eu

OUT="${1:-/sdcard/Download/SynThink-runtime-evidence}"
PROC_CMDLINE="${PROC_CMDLINE:-/proc/cmdline}"
if [ "$(id -u)" != "0" ]; then
  echo "ERROR: root is required to capture dmesg and input-device state." >&2
  echo "Run: su -c 'sh /sdcard/Download/collect_runtime_evidence.sh'" >&2
  exit 1
fi

mkdir -p "$OUT"
command -v getprop >/dev/null 2>&1
command -v dumpsys >/dev/null 2>&1
command -v logcat >/dev/null 2>&1

# Deliberately collect only the properties required to identify the device
# and prove Android has completed boot and stopped bootanimation.
{
  for key in ro.product.device ro.build.product sys.boot_completed \
    init.svc.surfaceflinger init.svc.bootanim; do
    value="$(getprop "$key" 2>/dev/null || true)"
    printf '[%s]: [%s]\n' "$key" "$value"
  done
} > "$OUT/getprop.txt"

uname -a > "$OUT/uname.txt"

# Keep only the GPU ownership argument; do not export unrelated boot arguments.
cat "$PROC_CMDLINE" 2>/dev/null | awk '{ for (i = 1; i <= NF; i++) if ($i ~ /^msm[.]skip_gpu=/) print $i }' \
  > "$OUT/kernel-cmdline.txt" || :

# Capture only the minimal GPU ownership evidence required by the validator.
{
  if [ -e "${KGSL_DEVICE_NODE:-/dev/kgsl-3d0}" ]; then
    echo "kgsl_device_node=present"
  else
    echo "kgsl_device_node=missing"
  fi
  if [ -e "${KGSL_SYSFS_DEVICE:-/sys/class/kgsl/kgsl-3d0}" ]; then
    echo "kgsl_sysfs_device=present"
  else
    echo "kgsl_sysfs_device=missing"
  fi
  bound_driver="unbound"
  for device in "${PLATFORM_DEVICES:-/sys/bus/platform/devices}"/*kgsl-3d0*; do
    [ -L "$device/driver" ] || continue
    driver_target="$(readlink "$device/driver" 2>/dev/null || true)"
    driver_name="${driver_target##*/}"
    if [ "$driver_name" = "kgsl-3d0" ]; then
      bound_driver="kgsl-3d0"
      break
    fi
  done
  echo "kgsl_bound_driver=$bound_driver"
  if [ -e "${DRM_CARD0:-/dev/dri/card0}" ]; then
    echo "drm_card0=present"
  else
    echo "drm_card0=missing"
  fi
} > "$OUT/gpu.txt"

dumpsys activity activities 2>/dev/null \
  | grep -E 'mResumedActivity|topResumedActivity|ResumedActivity' \
  | tail -n 30 > "$OUT/activity.txt" || true

cmd package resolve-activity --brief -a android.intent.action.MAIN \
  -c android.intent.category.HOME 2>/dev/null \
  | grep -E '^[A-Za-z0-9_.]+/[A-Za-z0-9_.$]+' \
  | tail -n 1 > "$OUT/home-resolver.txt" || true

dumpsys SurfaceFlinger 2>/dev/null \
  | grep -E -A 12 -B 2 'Display [0-9]|Display \{' \
  | head -n 160 > "$OUT/surfaceflinger.txt" || true

# Only BootAnimation-related lines are retained; this avoids exporting
# unrelated app notifications, messages, or other user logcat content.
logcat -b all -d -v brief -t 50000 2>/dev/null \
  | grep -iE 'BootAnimation|bootanimation' \
  | tail -n 200 > "$OUT/logcat.txt" || true

{
  echo '# Filtered kernel diagnostics: boot, panic, GPU, display and touch only.'
  dmesg 2>/dev/null \
    | grep -iE 'Linux version|Kernel panic|BUG:|Oops:|watchdog bite|Unable to handle kernel|kgsl|adreno|drm|dsi|panel|touch|NVT|FTS' \
    | tail -n 1000 \
    | sed -E 's/([[:xdigit:]]{2}:){5}[[:xdigit:]]{2}/[MAC-REDACTED]/g' || true
} > "$OUT/dmesg.txt"

{
  echo '# Touchscreen-related input devices only.'
  cat /proc/bus/input/devices 2>/dev/null \
    | grep -iE -B 4 -A 8 'touch|NVT|FTS|Goodix|ABS_MT_POSITION' || true
} > "$OUT/input-devices.txt"

echo "Evidence directory: $OUT"
for file in getprop.txt uname.txt activity.txt home-resolver.txt \
  surfaceflinger.txt logcat.txt dmesg.txt input-devices.txt \
  kernel-cmdline.txt gpu.txt; do
  if [ ! -s "$OUT/$file" ]; then
    echo "WARNING: $file is empty; runtime acceptance will reject this capture."
  else
    echo "OK: $file ($(wc -c < "$OUT/$file") bytes)"
  fi
done

if command -v tar >/dev/null 2>&1; then
  tar -czf "$OUT.tar.gz" -C "$OUT" .
  echo "Archive: $OUT.tar.gz"
fi

echo "Collection finished. This script reads device state only; it does not flash or modify partitions."
