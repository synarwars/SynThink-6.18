#!/system/bin/sh
# SPDX-License-Identifier: GPL-2.0
# Read-only USB runtime snapshot for POCO F1 / SDM845.
# Run from an adb shell with root: sh collect_usb_runtime.sh [output-dir]

set -u

OUT="${1:-/data/local/tmp/synthink-usb-runtime}"
mkdir -p "$OUT" || exit 1

dump_file() {
    label="$1"
    shift
    {
        echo "### $label"
        "$@" 2>&1
    } > "$OUT/$label.txt"
}

dump_path() {
    label="$1"
    path="$2"
    {
        echo "### $path"
        if [ -d "$path" ]; then
            find "$path" -maxdepth 3 -type f 2>/dev/null | sort | while IFS= read -r file; do
                echo "--- $file"
                cat "$file" 2>&1
            done
        elif [ -e "$path" ]; then
            cat "$path" 2>&1
        else
            echo "NOT_PRESENT"
        fi
    } > "$OUT/$label.txt"
}

{
    echo "captured_at=$(date 2>&1)"
    echo "uname=$(uname -a 2>&1)"
    echo "build_fingerprint=$(getprop ro.build.fingerprint 2>&1)"
    echo "usb_state=$(getprop sys.usb.state 2>&1)"
    echo "usb_config=$(getprop sys.usb.config 2>&1)"
    echo "usb_configfs=$(getprop sys.usb.configfs 2>&1)"
} > "$OUT/device.txt"

dump_file dmesg dmesg
dump_file kernel_logcat logcat -b kernel -d -v threadtime
dump_file usb_logcat logcat -b all -d -v threadtime
dump_path usb_devices /sys/bus/usb/devices
dump_path usb_platform /sys/bus/platform/devices
dump_path usb_udc /sys/class/udc
dump_path usb_gadget /sys/kernel/config/usb_gadget
dump_path usb_role /sys/class/usb_role
dump_path typec /sys/class/typec
dump_path dwc3_debug /sys/kernel/debug/usb
dump_path usbmon /sys/kernel/debug/usbmon
dump_path phy /sys/class/phy
dump_path power_supply /sys/class/power_supply

{
    echo "USB runtime snapshot complete."
    echo "Output: $OUT"
    echo "Files:"
    ls -l "$OUT"
} > "$OUT/README.txt"

echo "USB runtime snapshot saved to: $OUT"
