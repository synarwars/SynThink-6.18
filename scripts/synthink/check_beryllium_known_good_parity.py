#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Enforce Beryllium hardware parity with SynThinkV1-5.4 and SynThink-5.4."""
from __future__ import annotations
import argparse
import re
from pathlib import Path


def fail(message: str) -> None:
    raise SystemExit("FAIL: " + message)


def read(root: Path, relative: str) -> str:
    path = root / relative
    if not path.is_file():
        fail(f"missing source file: {path}")
    return path.read_text(encoding="utf-8", errors="replace")


def find_file(root: Path, relative: str) -> Path:
    direct = root / relative
    if direct.is_file():
        return direct
    matches = sorted(root.rglob(Path(relative).name))
    if not matches:
        fail(f"cannot find {relative} under {root}")
    return matches[0]


def node_body(source: str, node: str) -> str:
    start = source.find(node)
    if start < 0:
        return ""
    opening = source.find("{", start)
    if opening < 0:
        return ""
    depth = 0
    for index in range(opening, len(source)):
        if source[index] == "{":
            depth += 1
        elif source[index] == "}":
            depth -= 1
            if depth == 0:
                return source[opening + 1:index]
    return ""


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
    parser.add_argument("--v1-root", type=Path, required=True)
    parser.add_argument("--synthink54-root", type=Path, required=True)
    parser.add_argument("--kernel-root", type=Path, default=Path("."))
    args = parser.parse_args()

    v1, hydra, target = args.v1_root.resolve(), args.synthink54_root.resolve(), args.kernel_root.resolve()
    v1_panel_rel = "arch/arm64/boot/dts/xiaomi/beryllium/display/dsi-panel-tianma-fhd-nt36672a-video.dtsi"
    hydra_panel_path = find_file(hydra, v1_panel_rel)
    v1_panel = read(v1, v1_panel_rel)
    hydra_panel = hydra_panel_path.read_text(encoding="utf-8", errors="replace")
    panel = read(target, "drivers/gpu/drm/panel/panel-novatek-nt36672a.c")
    common = read(target, "arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium-common.dtsi")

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
        require(timing(v1_panel, prop) == value, f"SynThinkV1 reference timing {prop} changed")
        require(timing(hydra_panel, prop) == value, f"SynThink-5.4 reference timing {prop} changed")
    for field, expression in {
        "hdisplay": "1080", "hsync_start": "1080 + 40",
        "hsync_end": "1080 + 40 + 20", "htotal": "1080 + 40 + 20 + 44",
        "vdisplay": "2246", "vsync_start": "2246 + 15",
        "vsync_end": "2246 + 15 + 2", "vtotal": "2246 + 15 + 2 + 8",
    }.items():
        require(re.search(rf"\.{field}\s*=\s*{re.escape(expression)}\s*,", panel) is not None,
                f"Linux 6.18 panel mode {field} differs from both 5.4 references")

    ref_on_v1 = command_pairs_from_dtsi(v1_panel, "qcom,mdss-dsi-on-command")
    ref_on_hydra = command_pairs_from_dtsi(hydra_panel, "qcom,mdss-dsi-on-command")
    ref_off_v1 = command_pairs_from_dtsi(v1_panel, "qcom,mdss-dsi-off-command")
    ref_off_hydra = command_pairs_from_dtsi(hydra_panel, "qcom,mdss-dsi-off-command")
    require(ref_on_v1 == ref_on_hydra, "SynThinkV1 and SynThink-5.4 Tianma init payloads differ; manual review required")
    require(ref_off_v1 == ref_off_hydra, "SynThinkV1 and SynThink-5.4 Tianma shutdown payloads differ; manual review required")
    dcs_control = {(0x29, 0x00), (0x11, 0x00)}
    ref_on_vendor = [pair for pair in ref_on_v1 if pair not in dcs_control]
    drv_on = command_pairs_from_driver(panel, "tianma_fhd_video_on_cmds_1") + command_pairs_from_driver(panel, "tianma_fhd_video_on_cmds_2")
    require(drv_on == ref_on_vendor,
            f"Linux 6.18 Tianma init sequence differs from 5.4 ({len(drv_on)} vs {len(ref_on_vendor)} vendor writes)")
    ref_off_vendor = [pair for pair in ref_off_v1 if pair not in {(0x28, 0x00), (0x10, 0x00)}]
    drv_off = command_pairs_from_driver(panel, "tianma_fhd_video_off_cmds")
    require(drv_off == ref_off_vendor, "Linux 6.18 Tianma shutdown sequence differs from 5.4")

    v1_p0 = read(v1, "arch/arm64/boot/dts/xiaomi/beryllium/beryllium-p0.dtsi")
    hydra_p0_path = find_file(hydra, "beryllium-p0.dtsi")
    hydra_p0 = hydra_p0_path.read_text(encoding="utf-8", errors="replace")
    v1_header = read(v1, "drivers/input/touchscreen/nt36xxx_los/nt36xxx.h")
    v1_driver = read(v1, "drivers/input/touchscreen/nt36xxx_los/nt36xxx.c")
    hydra_header = read(hydra, "drivers/input/touchscreen/nt36xxx_los/nt36xxx.h")
    hydra_driver = read(hydra, "drivers/input/touchscreen/nt36xxx_los/nt36xxx.c")
    for label, source, header, driver in (
        ("SynThinkV1-5.4", v1_p0, v1_header, v1_driver),
        ("SynThink-5.4", hydra_p0, hydra_header, hydra_driver),
    ):
        nvt = node_body(source, "novatek@62")
        require("reg = <0x62>;" in nvt and "novatek,NVT-ts_mi845" in nvt,
                f"{label}: NVT must use vendor compatible at hardware address 0x62")
        require("I2C_HW_Address 0x62" in header and "I2C_FW_Address 0x01" in header,
                f"{label}: NVT hardware/firmware I2C address distinction missing")
        require("novatek,NVT-ts_mi845" in driver,
                f"{label}: matching NT36xxx driver compatible missing")

    # Every one of the five compiled board DTS roots must use the same actual
    # NVT controller binding; the board identity remains revision-specific.
    for variant in ("p0-v2", "p0-v2.1", "p1-v2.1", "p2-v2.1", "mp-v2.1"):
        board = read(target, f"arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium-{variant}-tianma.dts")
        nvt = node_body(board, "novatek@62")
        require(nvt, f"{variant}: missing vendor NT36xxx node")
        require("reg = <0x62>;" in nvt, f"{variant}: NVT hardware I2C address must be 0x62")
        require('compatible = "novatek,NVT-ts_mi845";' in nvt, f"{variant}: vendor NVT compatible missing")
        require("novatek,reset-gpio = <&tlmm 32 0x00>;" in nvt, f"{variant}: GPIO32 reset mapping missing")
        require("novatek,irq-gpio = <&tlmm 31 0x2001>;" in nvt, f"{variant}: GPIO31 IRQ mapping missing")
        require("lab-supply = <&lab>;" in nvt and "ibb-supply = <&ibb>;" in nvt, f"{variant}: analog panel/touch rails missing")
        require("novatek,fw-name = \"novatek_nt36672_e10_hw01.fw\";" in nvt and
                "novatek,fw-name = \"novatek_nt36672_e10_hw02.fw\";" in nvt,
                f"{variant}: hardware-revision firmware selections missing")

    # The imported vendor protocol driver is deliberately separate from the
    # generic upstream NT11205 driver, which is not the Beryllium NT36672A path.
    nvt_c = read(target, "drivers/input/touchscreen/nt36xxx_beryllium/nt36xxx.c")
    nvt_h = read(target, "drivers/input/touchscreen/nt36xxx_beryllium/nt36xxx.h")
    nvt_fw = read(target, "drivers/input/touchscreen/nt36xxx_beryllium/nt36xxx_fw_update.c")
    config = read(target, "arch/arm64/configs/synthink_beryllium.config")
    require("novatek,NVT-ts_mi845" in nvt_c and "I2C_HW_Address 0x62" in nvt_h,
            "Linux 6.18 vendor NT36xxx driver does not match the Beryllium NVT binding")
    require("I2C_FW_Address 0x01" in nvt_h and "request_firmware" in nvt_fw,
            "Linux 6.18 NVT firmware protocol/update path is incomplete")
    require("CONFIG_TOUCHSCREEN_NT36XXX_BERYLLIUM=y" in config and
            "# CONFIG_TOUCHSCREEN_NOVATEK_NVT_TS is not set" in config,
            "Linux 6.18 must select the Beryllium driver and disable the generic NT11205 driver")
    require("CONFIG_FW_LOADER=y" in config, "firmware loader must be built in")
    require("DEFINE_SIMPLE_DEV_PM_OPS(nvt_ts_pm_ops" in nvt_c and
            "pm_sleep_ptr(&nvt_ts_pm_ops)" in nvt_c,
            "Linux 6.18 NVT system suspend/resume PM callbacks missing")
    require("WAKEUP_GESTURE 1" in nvt_h and "enable_irq_wake" in nvt_c and "disable_irq_wake" in nvt_c,
            "NVT wake gesture IRQ lifecycle missing")
    require('pins = "gpio31";' in common and "input-enable;" in common,
            "GPIO31 interrupt pin must remain input-enabled")
    require("ts_reset_default: ts-reset-default-state" in common and
            "ts_reset_sleep: ts-reset-sleep-state" in common,
            "GPIO32 active/sleep pinctrl states missing")
    require("ARM_SMMU_CB_S1_TLBIALL" in read(target, "drivers/iommu/arm/arm-smmu/arm-smmu.h"),
            "SDM845 v2 SMMU TLBIALL register definition missing")
    p0v2 = read(target, "arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium-p0-v2-tianma.dts")
    require("qcom,no-asid-retention;" in p0v2, "P0 v2 SMMU retention workaround missing")

    # Pixel clock remains a separate reconciliation item: 5.4 vendor DTS
    # encodes 60Hz geometry/porches, while the current ROM diagnostic reported
    # 147160 and the DRM mode has its own clock. Do not silently equate them.
    clock_match = re.search(r"\.clock\s*=\s*(\d+)", panel)
    print("PASS: 6.18 Beryllium NVT, Tianma panel command tables, mode geometry, GPIO/regulator wiring and P0 v2 SMMU source parity match both 5.4 references.")
    print("REVIEW: reconcile DRM pixel clock with stock live mode (ROM diagnostic 147160; current DRM mode " +
          (clock_match.group(1) if clock_match else "not found") + ") before physical display acceptance.")
    print("LIMIT: source parity/compile does not prove DSI light-up, touch IRQ/input events, or bootanimation/HOME.")


if __name__ == "__main__":
    main()
