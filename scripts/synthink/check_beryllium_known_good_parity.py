#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Require Beryllium display/touch/board parity with both boot-confirmed SynThink 5.4 trees."""

from __future__ import annotations

import argparse
import re
from pathlib import Path

BOARD_VARIANTS = {
    "p0-v2": (60, 0x20000, "sdm845-v2.dtsi", "beryllium-p0-v2.dts"),
    "p0-v2.1": (60, 0x20001, "sdm845-v2.1.dtsi", "beryllium-p0-v2.1.dts"),
    "p1-v2.1": (61, 0x20001, "sdm845-v2.1.dtsi", "beryllium-p1-v2.1.dts"),
    "p2-v2.1": (62, 0x20001, "sdm845-v2.1.dtsi", "beryllium-p2-v2.1.dts"),
    "mp-v2.1": (69, 0x20001, "sdm845-v2.1.dtsi", "beryllium-mp-v2.1.dts"),
}
BOARD_DIR = Path("arch/arm64/boot/dts/xiaomi/beryllium")
PANEL_REL = BOARD_DIR / "display/dsi-panel-tianma-fhd-nt36672a-video.dtsi"
P0_REL = BOARD_DIR / "beryllium-p0.dtsi"
PINCTRL_REL = BOARD_DIR / "beryllium-p0-pinctrl.dtsi"


def fail(message: str) -> None:
    raise SystemExit("FAIL: " + message)


def read(path: Path) -> str:
    if not path.is_file():
        fail(f"missing source/reference file: {path}")
    return path.read_text(encoding="utf-8", errors="replace")


def command_pairs_from_driver(source: str, array_name: str) -> list[tuple[int, int]]:
    pattern = (
        rf"static const struct nt36672a_panel_cmd {re.escape(array_name)}\[\] "
        rf"= \{{(.*?)\n\}};"
    )
    match = re.search(pattern, source, re.S)
    if not match:
        fail(f"panel driver array {array_name} not found")
    pairs = re.findall(
        r"\.data\s*=\s*\{\s*0x([0-9a-fA-F]{1,2})\s*,\s*0x([0-9a-fA-F]{1,2})\s*\}",
        match.group(1),
    )
    return [(int(a, 16), int(b, 16)) for a, b in pairs]


def command_pairs_from_dtsi(source: str, property_name: str) -> list[tuple[int, int]]:
    start = source.find(property_name)
    if start < 0:
        fail(f"reference DTS property {property_name} missing")
    opening = source.find("[", start)
    closing = source.find("];", opening)
    if opening < 0 or closing < 0:
        fail(f"malformed reference DTS command property {property_name}")
    block = re.sub(r"/\*.*?\*/|//[^\n]*", "", source[opening + 1:closing], flags=re.S)
    pairs: list[tuple[int, int]] = []
    for line in block.splitlines():
        values = re.findall(
            r"(?<![0-9A-Fa-f])(?:0x)?([0-9A-Fa-f]{2})(?![0-9A-Fa-f])",
            line,
        )
        # Qualcomm GCDB packet: 7-byte header then a two-byte DCS payload.
        if len(values) >= 9 and int(values[6], 16) == 2:
            pairs.append((int(values[7], 16), int(values[8], 16)))
    if not pairs:
        fail(f"no two-byte GCDB payloads parsed from {property_name}")
    return pairs


def timing(source: str, property_name: str) -> int:
    match = re.search(
        rf"{re.escape(property_name)}\s*=\s*<\s*(\d+)\s*>",
        source,
    )
    if not match:
        fail(f"reference panel timing {property_name} missing")
    return int(match.group(1))


def check_reference_board_roots(root: Path, label: str) -> None:
    for variant, (board_id, msm_rev, soc_include, filename) in BOARD_VARIANTS.items():
        source = read(root / BOARD_DIR / filename)
        board_pattern = rf"qcom,board-id\s*=\s*<\s*{board_id}\s+0\s*>"
        if not re.search(board_pattern, source):
            fail(f"{label}/{variant}: board-id does not match {board_id}")
        if f"../../qcom/{soc_include}" not in source:
            fail(f"{label}/{variant}: expected silicon include {soc_include} missing")
        # Older 5.4 DTS trees commonly encode the silicon revision in the
        # included SDM845 v2/v2.1 base rather than the root msm-id cell.
        if msm_rev == 0x20000 and "sdm845-v2.dtsi" not in source:
            fail(f"{label}/{variant}: P0 v2 silicon revision include mismatch")


def check_target_board_roots(root: Path) -> None:
    for variant, (board_id, msm_rev, _soc_include, _filename) in BOARD_VARIANTS.items():
        source = read(
            root / "arch/arm64/boot/dts/qcom/"
            / f"sdm845-xiaomi-beryllium-{variant}-tianma.dts"
        )
        if not re.search(
            rf"qcom,board-id\s*=\s*<\s*{board_id}\s+0\s*>",
            source,
        ):
            fail(f"6.18/{variant}: board-id mismatch")
        if not re.search(
            rf"qcom,msm-id\s*=\s*<\s*321\s+{msm_rev}\s*>",
            source,
        ):
            fail(f"6.18/{variant}: msm-id mismatch")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--v1-root", type=Path, required=True,
                        help="SynThinkV1-5.4 pinned source checkout")
    parser.add_argument("--s54-root", type=Path, required=True,
                        help="SynThink-5.4 source-5.4.302 extracted source root")
    parser.add_argument("--kernel-root", type=Path, default=Path("."))
    args = parser.parse_args()

    ref_panel = read(args.v1_root / PANEL_REL)
    ref54_panel = read(args.s54_root / PANEL_REL)
    ref_p0 = read(args.v1_root / P0_REL)
    ref54_p0 = read(args.s54_root / P0_REL)
    ref_pinctrl = read(args.v1_root / PINCTRL_REL)
    ref54_pinctrl = read(args.s54_root / PINCTRL_REL)

    panel = read(args.kernel_root / "drivers/gpu/drm/panel/panel-novatek-nt36672a.c")
    common = read(args.kernel_root / "arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium-common.dtsi")
    board = read(args.kernel_root / "arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium-p0-v2-tianma.dts")
    smmu_header = read(args.kernel_root / "drivers/iommu/arm/arm-smmu/arm-smmu.h")
    smmu_driver = read(args.kernel_root / "drivers/iommu/arm/arm-smmu/arm-smmu.c")

    check_reference_board_roots(args.v1_root, "SynThinkV1-5.4")
    check_reference_board_roots(args.s54_root, "SynThink-5.4")
    check_target_board_roots(args.kernel_root)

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
    for label, source in (("SynThinkV1-5.4", ref_panel), ("SynThink-5.4", ref54_panel)):
        for prop, value in expected_timings.items():
            if timing(source, prop) != value:
                fail(f"{label}: unexpected {prop}, expected {value}")
    for field, value in ((".hdisplay", 1080), (".vdisplay", 2246)):
        if not re.search(rf"{re.escape(field)}\s*=\s*{value}\s*,", panel):
            fail(f"Linux 6.18 panel driver does not preserve {field}={value}")

    mode_expressions = {
        "hsync_start": "1080 + 40",
        "hsync_end": "1080 + 40 + 20",
        "htotal": "1080 + 40 + 20 + 44",
        "vsync_start": "2246 + 15",
        "vsync_end": "2246 + 15 + 2",
        "vtotal": "2246 + 15 + 2 + 8",
    }
    for field, expression in mode_expressions.items():
        if not re.search(rf"\.{field}\s*=\s*{re.escape(expression)}\s*,", panel):
            fail(f"Linux 6.18 mode {field} does not match 5.4 porch value {expression}")

    ref_on = command_pairs_from_dtsi(ref_panel, "qcom,mdss-dsi-on-command")
    ref_off = command_pairs_from_dtsi(ref_panel, "qcom,mdss-dsi-off-command")
    ref54_on = command_pairs_from_dtsi(ref54_panel, "qcom,mdss-dsi-on-command")
    ref54_off = command_pairs_from_dtsi(ref54_panel, "qcom,mdss-dsi-off-command")
    if ref_on != ref54_on:
        fail("SynThinkV1-5.4 and SynThink-5.4 Tianma init payloads diverge")
    if ref_off != ref54_off:
        fail("SynThinkV1-5.4 and SynThink-5.4 Tianma shutdown payloads diverge")

    dcs_on = {(0x29, 0x00), (0x11, 0x00)}
    ref_on_vendor = [pair for pair in ref_on if pair not in dcs_on]
    drv_on = (
        command_pairs_from_driver(panel, "tianma_fhd_video_on_cmds_1")
        + command_pairs_from_driver(panel, "tianma_fhd_video_on_cmds_2")
    )
    if drv_on != ref_on_vendor:
        fail(f"Linux 6.18 init payload differs from SynThinkV1-5.4 ({len(drv_on)} vs {len(ref_on_vendor)} writes)")
    if drv_on != [pair for pair in ref54_on if pair not in dcs_on]:
        fail("Linux 6.18 init payload differs from SynThink-5.4")

    dcs_off = {(0x28, 0x00), (0x10, 0x00)}
    ref_off_vendor = [pair for pair in ref_off if pair not in dcs_off]
    drv_off = command_pairs_from_driver(panel, "tianma_fhd_video_off_cmds")
    if drv_off != ref_off_vendor:
        fail("Linux 6.18 shutdown payload differs from SynThinkV1-5.4")
    if drv_off != [pair for pair in ref54_off if pair not in dcs_off]:
        fail("Linux 6.18 shutdown payload differs from SynThink-5.4")

    # Panel power and backlight must preserve the downstream electrical values.
    for prop in (
        "vddio-supply = <&vreg_l14a_1p8>;",
        "vddpos-supply = <&lab>;",
        "vddneg-supply = <&ibb>;",
        "backlight = <&pmi8998_wled>;",
        "reset-gpios = <&tlmm 6 GPIO_ACTIVE_LOW>;",
    ):
        if prop not in common:
            fail(f"6.18 panel electrical binding missing: {prop}")
    if common.count("regulator-min-microvolt = <5500000>;") < 2:
        fail("6.18 panel LAB/IBB rails are not both fixed at 5.5 V")

    # NVT hardware address is 0x62; 0x01 is a firmware/bootloader address only.
    for label, source in (("SynThinkV1-5.4", ref_p0), ("SynThink-5.4", ref54_p0)):
        if "novatek@62 {" not in source or "reg = <0x62>;" not in source:
            fail(f"{label}: NVT hardware I2C address 0x62 missing")
        if "focaltech@38 {" not in source or "reg = <0x38>;" not in source:
            fail(f"{label}: FTS hardware I2C address 0x38 missing")
    if "iovcc-supply = <&vreg_l14a_1p8>;" not in board or "vcc-supply = <&lab>;" not in board:
        fail("6.18 NVT VDDIO/LAB supplies differ from the 5.4 hardware reference")

    # The shared NVT/FTS lines must remain input IRQ GPIO31 and reset GPIO32.
    for label, source in (("SynThinkV1-5.4", ref_pinctrl), ("SynThink-5.4", ref54_pinctrl)):
        if 'pins = "gpio31";' not in source or 'pins = "gpio32";' not in source:
            fail(f"{label}: GPIO31/GPIO32 touchscreen pinctrl definitions missing")
    if 'pins = "gpio31";' not in common or "input-enable;" not in common:
        fail("6.18 GPIO31 IRQ must be configured as input")
    if "ts_reset_default: ts-reset-default-state" not in common or "output-high;" not in common:
        fail("6.18 GPIO32 active reset state missing")
    if "ts_reset_sleep: ts-reset-sleep-state" not in common or "output-low;" not in common:
        fail("6.18 GPIO32 sleep reset state missing")

    # P0 v2 only: the SDM845 retention erratum uses context-bank TLBIALL at 0x618.
    if "#define ARM_SMMU_CB_S1_TLBIALL" not in smmu_header or "0x618" not in smmu_header:
        fail("SDM845 P0 v2 context-bank TLBIALL register 0x618 missing")
    if "ARM_SMMU_CB_S1_TLBIALL" not in smmu_driver or "qcom,no-asid-retention" not in smmu_driver:
        fail("SMMU P0 v2 retention workaround is not wired into the driver")
    if "qcom,no-asid-retention;" not in board:
        fail("P0 v2 board DTS does not request the SMMU retention workaround")

    print("PASS: Beryllium board IDs, Tianma init/shutdown packets, 1080x2246 porch geometry, panel rails, NVT 0x62, FTS 0x38, GPIO31/32 and P0 v2 SMMU workaround match BOTH SynThink 5.4 references.")
    print("LIMIT: source parity is not a device test; physical bootanimation and HOME remain unverified by CI.")


if __name__ == "__main__":
    main()
