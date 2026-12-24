#!/system/bin/sh
# SPDX-License-Identifier: GPL-2.0
# Select exactly one Beryllium DTB from the live recovery FDT and append it
# to Image.gz. This helper only creates an output file; it never flashes.
set -eu

if [ "$#" -ne 3 ]; then
  echo "Usage: $0 <recovery-device-tree-root> <payload-directory> <output-Image.gz-dtb>" >&2
  exit 2
fi

dt_root="$1"
payload_dir="$2"
output="$3"
board_file="$dt_root/qcom,board-id"
msm_file="$dt_root/qcom,msm-id"

if [ ! -r "$board_file" ] || [ ! -r "$msm_file" ]; then
  echo "ERROR: recovery does not expose qcom,board-id and qcom,msm-id." >&2
  exit 1
fi

read_be32_hex() {
  od -An -N4 -j "$2" -tx1 "$1" 2>/dev/null | tr -d ' \n'
}

board_hex="$(read_be32_hex "$board_file" 0)"
msm_rev_hex="$(read_be32_hex "$msm_file" 4)"
case "$board_hex:$msm_rev_hex" in
  ????????:????????) ;;
  *)
    echo "ERROR: invalid Beryllium board/MSM identity cells." >&2
    exit 1
    ;;
esac

board_id=$((0x$board_hex))
msm_rev=$((0x$msm_rev_hex))
case "$board_id:$msm_rev" in
  60:131072) selected_dtb="beryllium-p0-v2-tianma.dtb" ;;
  60:131073) selected_dtb="beryllium-p0-v2.1-tianma.dtb" ;;
  61:131073) selected_dtb="beryllium-p1-v2.1-tianma.dtb" ;;
  62:131073) selected_dtb="beryllium-p2-v2.1-tianma.dtb" ;;
  69:131073) selected_dtb="beryllium-mp-v2.1-tianma.dtb" ;;
  *)
    # Existing POCO F1 vendor recovery DTBs expose the legacy Qualcomm IDs
    # (board 0x45000000, MSM 0x41000000 / revision 0x01000000), not the
    # upstream Linux variant IDs above. Only select when the model string
    # identifies the exact MP v2.1 board; otherwise fail closed.
    board_first_hex="$(read_be32_hex "$board_file" 0)"
    msm_first_hex="$(read_be32_hex "$msm_file" 0)"
    msm_rev_hex="$(read_be32_hex "$msm_file" 4)"
    model_file="$dt_root/model"
    model=""
    [ -r "$model_file" ] && model="$(tr -d '\000' < "$model_file")"
    if [ "$board_first_hex:$msm_first_hex:$msm_rev_hex" = "45000000:41000000:01000000" ] &&
       echo "$model" | grep -qi 'beryllium.*mp.*v2[.]1'; then
      selected_dtb="beryllium-mp-v2.1-tianma.dtb"
    else
      echo "ERROR: unsupported Beryllium identity board=$board_id msm_rev=$msm_rev model=$model; refusing to guess." >&2
      exit 1
    fi
    ;;
esac

kernel="$payload_dir/Image.gz"
dtb="$payload_dir/dtbs/$selected_dtb"
if [ ! -s "$kernel" ] || [ ! -s "$dtb" ]; then
  echo "ERROR: missing Image.gz or selected DTB: $selected_dtb" >&2
  exit 1
fi

out_dir="$(dirname "$output")"
[ -d "$out_dir" ] || mkdir -p "$out_dir"
tmp="$output.tmp.$$"
trap 'rm -f "$tmp"' EXIT HUP INT TERM
cat "$kernel" "$dtb" > "$tmp"
[ -s "$tmp" ]
mv "$tmp" "$output"
trap - EXIT HUP INT TERM
echo "SELECTED_DTB=$selected_dtb"
echo "BOARD_ID=$board_id"
echo "MSM_REVISION=$msm_rev"
echo "OUTPUT=$output"
