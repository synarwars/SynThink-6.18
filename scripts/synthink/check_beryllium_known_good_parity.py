#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Compare the Linux 6.18 Beryllium panel/pinctrl port with SynThinkV1 5.4."""

from __future__ import annotations

import argparse
import re
from pathlib import Path


def fail(message: str) -> None:
    raise SystemExit("FAIL: " + message)


def read(path: Path) -> str:
    if not path.is_file():
        fail(f"missing reference/source file: {path}")
    return path.read_text(encoding="utf-8", errors="replace")


def command_pairs_from_driver(source: str, array_name: str) -> list[tuple[int, int]]:
    match = re.search(
        rf"static const struct nt36672a_panel_cmd {re.escape(array_name)}\[\] = \{{(.*?)\n\}};",
        source, re.S,
    )
    if not match:
        fail(f"panel driver array {array_name} not found")
    return [
        (int(a, 16), int(b, 16))
        for a, b in re.findall(
            r"\.data\s*=\s*\{\s*0x([0-9a-fA-F]{1,2})\s*,\s*0x([0-9a-fA-F]{1,2})\s*\}",
            match.group(1),
        )
    ]


def command_pairs_from_dtsi(source: str, property_name: str) -> list[tuple[int, int]]:
    start = source.find(property_name)
    if start < 0:
        fail(f"reference DTS property {property_name} missing")
    opening = source.find("[", start)
    closing = source.find("];", opening)
    if opening < 0 or closing < 0:
        fail(f"malformed reference DTS command property {property_name}")
    block = re.sub(r"/\*.*?\*/|//[^\n]*", "", source[opening + 1:closing], flags=re.S)
    pairs = []
    for line in block.splitlines():
        values = re.findall(r"(?<![0-9A-Fa-f])(?:0x)?([0-9A-Fa-f]{2})(?![0-9A-Fa-f])", line)
        if len(values) >= 9:
            # Qualcomm GCDB packet: 7-byte header followed by its 2-byte payload.
            pairs.append((int(values[7], 16), int(values[8], 16)))
    if not pairs:
        fail(f"no GCDB command payloads parsed from {property_name}")
    return pairs


def timing(source: str, property_name: str) -> int:
    match = re.search(rf"{re.escape(property_name)}\s*=\s*<\s*(\d+)\s*>", source)
    if not match:
        fail(f"reference panel timing {property_name} missing")
    return int(match.group(1))


def require(condition: bool, message: str) -> None:
    if not condition:
        fail(message)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--v1-root", type=Path, required=True,
                        help="SynThinkV1-5.4 repository checkout")
    parser.add_argument("--kernel-root", type=Path, default=Path("."))
    args = parser.parse_args()

    ref_panel = read(args.v1_root / "arch/arm64/boot/dts/xiaomi/beryllium/display/dsi-panel-tianma-fhd-nt36672a-video.dtsi")
    ref_p0 = read(args.v1_root / "arch/arm64/boot/dts/xiaomi/beryllium/beryllium-p0.dtsi")
    ref_pinctrl = read(args.v1_root / "arch/arm64/boot/dts/xiaomi/beryllium/beryllium-p0-pinctrl.dtsi")
    panel = read(args.kernel_root / "drivers/gpu/drm/panel/panel-novatek-nt36672a.c")
    common = read(args.kernel_root / "arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium-common.dtsi")
    smmu = read(args.kernel_root / "drivers/iommu/arm/arm-smmu/arm-smmu.h")

    expected_timings = {
        "qcom,mdss-dsi-panel-width": 1080,
        "qcom,mdss-dsi-panel-height": 2246,
        "qcom,mdss-dsi-h-front-porch": 40,
        "qcom,mdss-dsi-h-back-porch": 44,
        "qcom,mdss-dsi-h-pulse-width": 20,
        "qcom,mdss-dsi-v-front-porch": 15,
        "qcom,mdss-dsi-v-back-porch": 8,
        "qcom,mdss-dsi-v-pulse-width": 2,
    }
    for prop, value in expected_timings.items():
        require(timing(ref_panel, prop) == value, f"unexpected 5.4 reference value for {prop}")
    for prop, value in {
        ".hdisplay": 1080,
        ".vdisplay": 2246,
    }.items():
        require(re.search(rf"{re.escape(prop)}\s*=\s*{value}\s*;", panel) is not None,
                f"Linux 6.18 panel driver does not preserve {prop}={value}")

    # Verify each DRM mode total and porch against the downstream display timing.
    mode_values = {
        "hsync_start": 1080 + expected_timings["qcom,mdss-dsi-h-front-porch"],
        "hsync_end": 1080 + 40 + expected_timings["qcom,mdss-dsi-h-pulse-width"],
        "htotal": 1080 + 40 + 20 + expected_timings["qcom,mdss-dsi-h-back-porch"],
        "vsync_start": 2246 + expected_timings["qcom,mdss-dsi-v-front-porch"],
        "vsync_end": 2246 + 15 + expected_timings["qcom,mdss-dsi-v-pulse-width"],
        "vtotal": 2246 + 15 + 2 + expected_timings["qcom,mdss-dsi-v-back-porch"],
    }
    for field, value in mode_values.items():
        require(re.search(rf"\.{field}\s*=\s*{value}\s*;", panel) is not None,
                f"Linux 6.18 panel mode {field} does not match 5.4 reference ({value})")

    ref_on = command_pairs_from_dtsi(ref_panel, "qcom,mdss-dsi-on-command")
    ref_off = command_pairs_from_dtsi(ref_panel, "qcom,mdss-dsi-off-command")
    # These four DCS control writes are emitted through DRM/MIPI helpers in 6.18.
    dcs_control = {(0x11, 0x01), (0x29, 0x0A), (0x29, 0x00), (0x11, 0x00)}
    ref_on_vendor = [pair for pair in ref_on if pair not in dcs_control]
    drv_on = (
        command_pairs_from_driver(panel, "tianma_fhd_video_on_cmds_1")
        + command_pairs_from_driver(panel, "tianma_fhd_video_on_cmds_2")
    )
    require(drv_on == ref_on_vendor,
            f"Linux 6.18 init sequence differs from SynThinkV1 5.4 ({len(drv_on)} vs {len(ref_on_vendor)} vendor writes)")
    ref_off_vendor = [pair for pair in ref_off if pair not in {(0x28, 0x00), (0x10, 0x00)}]
    drv_off = command_pairs_from_driver(panel, "tianma_fhd_video_off_cmds")
    require(drv_off == ref_off_vendor,
            f"Linux 6.18 shutdown sequence differs from SynThinkV1 5.4 ({drv_off} vs {ref_off_vendor})")

    # Electrical and pinctrl parity: preserve GPIO31 input/IRQ and GPIO32 reset states.
    require("vddio-supply = <&vreg_l14a_1p8>;" in common, "6.18 NVT IOVCC rail differs")
    require("vcc-supply = <&lab>;" in common, "6.18 NVT analog rail differs")
    require('pins = "gpio31";' in common and "input-enable;" in common,
            "6.18 GPIO31 is not configured as an input")
    require("ts_reset_default: ts-reset-default-state" in common and "output-high;" in common,
            "6.18 GPIO32 active reset state missing")
    require("ts_reset_sleep: ts-reset-sleep-state" in common and "output-low;" in common,
            "6.18 GPIO32 sleep reset state missing")
    require('pins = "gpio31";' in ref_pinctrl and 'pins = "gpio32";' in ref_pinctrl,
            "5.4 reference touchscreen GPIO pinctrl definitions missing")
    require("ARM_SMMU_CB_S1_TLBIALL" in smmu and "0x618" in smmu,
            "SDM845 v2 P0 SMMU TLBIALL register definition missing")
    require("qcom,no-asid-retention;" in read(
        args.kernel_root / "arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium-p0-v2-tianma.dts"),
        "P0 v2 SMMU retention workaround missing from its board DTS")

    print("PASS: Linux 6.18 Tianma command tables, shutdown sequence, mode timings, touch GPIOs and P0 v2 SMMU quirk match the SynThinkV1 5.4 reference.")
    print("LIMIT: this is a source-parity check; it does not prove panel illumination, IRQ activity, or boot-to-HOME.")


if __name__ == "__main__":
    main()
