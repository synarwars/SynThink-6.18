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

# Record Android display HAL/allocator interfaces and available firmware.
# Only selected paths, hashes and ioctl/device-node strings are collected.
{
  echo "### Selected graphics properties"
  getprop 2>/dev/null | grep -iE 'graphics|composer|gralloc|display|egl|vulkan|surfaceflinger' || true
  echo
  echo "### Composer/allocator services"
  if command -v service >/dev/null 2>&1; then
    service list 2>/dev/null | grep -iE 'composer|display|allocator|mapper' || true
  else
    echo "service command unavailable"
  fi
  echo
  echo "### Display/GPU device nodes"
  for node in "${DEV_ROOT:-/dev}/dri" "${DEV_ROOT:-/dev}/graphics" "${DEV_ROOT:-/dev}/kgsl-3d0"; do
    ls -ld "$node" 2>&1 || true
    [ -d "$node" ] && ls -l "$node" 2>&1 || true
  done
  echo
  echo "### DRM connectors"
  ls -l "${SYS_ROOT:-/sys}/class/drm" 2>&1 || true
  echo
  echo "### Vendor graphics HAL identity and kernel interface markers"
  for file in \
    "${VENDOR_ROOT:-/vendor}/lib64/hw/hwcomposer.sdm845.so" \
    "${VENDOR_ROOT:-/vendor}/lib64/hw/gralloc.sdm845.so" \
    "${VENDOR_ROOT:-/vendor}/lib64/hw/vulkan.adreno.so" \
    "${VENDOR_ROOT:-/vendor}/lib64/egl/libEGL_adreno.so" \
    "${VENDOR_ROOT:-/vendor}/lib64/libgsl.so" \
    "${VENDOR_ROOT:-/vendor}/lib/hw/hwcomposer.sdm845.so" \
    "${VENDOR_ROOT:-/vendor}/lib/hw/gralloc.sdm845.so"; do
    [ -f "$file" ] || continue
    echo "--- $file"
    ls -l "$file" 2>&1 || true
    sha256sum "$file" 2>&1 || true
    grep -a -o -E '/dev/(dri/card[0-9]*|graphics/fb[0-9]*|kgsl-3d0)|MSMFB_[A-Z0-9_]+|DRM_IOCTL_[A-Z0-9_]+' "$file" 2>/dev/null | sort -u | head -n 100 || true
  done
  echo
  echo "### Adreno 630 firmware files"
  for base in "${VENDOR_ROOT:-/vendor}/firmware" \
    "${VENDOR_ROOT:-/vendor}/firmware_mnt/image" \
    "${VENDOR_ROOT:-/vendor}/etc/firmware"; do
    [ -d "$base" ] || continue
    find "$base" -maxdepth 4 -type f 2>/dev/null \
      | grep -iE 'a630|adreno|gmu|sqe|zap' | sort || true
  done
} > "$OUT/display-stack.txt"

# Capture the live DRM DSI connector and mode. This catches a kernel that
# reaches Android services while the physical panel remains disconnected.
{
  found=0
  for connector in "${SYS_ROOT:-/sys}/class/drm"/card*-DSI-*; do
    [ -d "$connector" ] || continue
    found=1
    echo "connector=${connector##*/}"
    if [ -r "$connector/status" ]; then
      printf 'status='
      cat "$connector/status"
    else
      echo "status=missing"
    fi
    if [ -r "$connector/modes" ]; then
      sed 's/^/mode=/' "$connector/modes"
    else
      echo "mode=missing"
    fi
  done
  [ "$found" -eq 1 ] || echo "dsi_connector=missing"
} > "$OUT/drm-connectors.txt"

# Capture actual panel backlight state. A connected DSI panel with no WLED
# brightness can still look completely black to the user.
{
  found=0
  for backlight in "${SYS_ROOT:-/sys}/class/backlight/"*; do
    [ -d "$backlight" ] || continue
    found=1
    echo "backlight_device=${backlight##*/}"
    for attr in brightness actual_brightness max_brightness bl_power type; do
      [ -r "$backlight/$attr" ] || continue
      printf '%s=' "$attr"
      cat "$backlight/$attr"
      echo
    done
  done
  [ "$found" -eq 1 ] || echo "backlight_device=missing"
} > "$OUT/backlight.txt"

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
  surfaceflinger.txt display-stack.txt drm-connectors.txt backlight.txt logcat.txt dmesg.txt input-devices.txt \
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
