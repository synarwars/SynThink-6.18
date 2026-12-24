#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Check the Beryllium Tianma panel and real NT36xxx hardware protocol port."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def require(path: str, fragments: tuple[str, ...]) -> None:
    source = (ROOT / path).read_text(encoding="utf-8")
    missing = [fragment for fragment in fragments if fragment not in source]
    if missing:
        raise SystemExit(f"{path}: missing port requirements: {missing}")


def main() -> int:
    # Preserve the boot-confirmed SynThinkV1 5.4 Tianma mode and GCDB init data.
    require("drivers/gpu/drm/panel/panel-novatek-nt36672a.c", (
        ".clock\t\t= 161331",
        ".hdisplay\t= 1080",
        ".hsync_start\t= 1080 + 40",
        ".hsync_end\t= 1080 + 40 + 20",
        ".htotal\t\t= 1080 + 40 + 20 + 44",
        ".vdisplay\t= 2246",
        ".vsync_start\t= 2246 + 15",
        ".vsync_end\t= 2246 + 15 + 2",
        ".vtotal\t\t= 2246 + 15 + 2 + 8",
        '"tianma,fhd-video"',
        '"vddio"', '"vddpos"', '"vddneg"',
        "{ .data = {0xFF, 0x22} }",
        "{ .data = {0x11, 0x01} }",
        "{ .data = {0x29, 0x0A} }",
        "{ .data = {0xFF, 0x10} }",
        "{ .data = {0xC3, 0x00} }",
    ))
    require("drivers/gpu/drm/panel/panel-ebbg-ft8719.c", (
        ".hdisplay = 1080",
        ".hsync_start = 1080 + 28",
        ".hsync_end = 1080 + 28 + 4",
        ".htotal = 1080 + 28 + 4 + 16",
        ".vdisplay = 2246",
        ".vsync_start = 2246 + 120",
        ".vsync_end = 2246 + 120 + 4",
        ".vtotal = 2246 + 120 + 4 + 12",
        "dsi->lanes = 4;",
        "dsi->format = MIPI_DSI_FMT_RGB888;",
        "MIPI_DSI_MODE_VIDEO_BURST",
        "regulator_bulk_enable",
        "regulator_bulk_disable",
        "ebbg_ft8719_reset(ctx);",
        "mipi_dsi_dcs_exit_sleep_mode_multi(&dsi_ctx);",
        "mipi_dsi_msleep(&dsi_ctx, 90);",
        "mipi_dsi_dcs_set_display_on_multi(&dsi_ctx);",
        ".prepare = ebbg_ft8719_prepare",
        ".unprepare = ebbg_ft8719_unprepare",
    ))
    require("drivers/input/touchscreen/nt36xxx_beryllium/nt36xxx.h", (
        "#define I2C_HW_Address 0x62",
        "#define I2C_FW_Address 0x01",
        "#define I2C_BLDR_Address 0x01",
        "#define BOOT_UPDATE_FIRMWARE 0",
        "#define TOUCH_DEFAULT_MAX_WIDTH 1080",
        "#define TOUCH_DEFAULT_MAX_HEIGHT 2246",
    ))
    require("drivers/input/touchscreen/nt36xxx_beryllium/nt36xxx.c", (
        "CTP_I2C_READ", "CTP_I2C_WRITE", "nvt_set_page",
        "nvt_ts_check_chip_ver_trim", "EVENT_BUF_ADDR",
        "novatek,NVT-ts_mi845", "DEFINE_SIMPLE_DEV_PM_OPS",
    ))
    require("arch/arm64/configs/synthink_beryllium.config", (
        "CONFIG_TOUCHSCREEN_NT36XXX_BERYLLIUM=y",
        "# CONFIG_TOUCHSCREEN_NOVATEK_NVT_TS is not set",
        "CONFIG_DRM_MSM_DPU=y",
        "CONFIG_DRM_MSM_DSI=y",
        "CONFIG_DRM_MSM_DSI_10NM_PHY=y",
        "CONFIG_DRM_PANEL_NOVATEK_NT36672A=y",
    ))
    require("arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium-common.dtsi", (
        '&mdss {\n\tstatus = "okay";\n};',
        '&mdss_dsi0 {\n\tstatus = "okay";',
        "vdda-supply = <&vreg_l26a_1p2>;",
        "display_panel: panel@0 {",
        "remote-endpoint = <&mdss_dsi0_out>;",
        "&mdss_dsi0_out {",
        "remote-endpoint = <&panel_in_0>;",
        "data-lanes = <0 1 2 3>;",
        '&mdss_dsi0_phy {\n\tstatus = "okay";',
        "vdds-supply = <&vreg_l1a_0p875>;",
        '&pmi8998_wled {\n\tstatus = "okay";',
        "vddio-supply = <&vreg_l14a_1p8>;",
        "vddpos-supply = <&lab>;",
        "vddneg-supply = <&ibb>;",
        "regulator-min-microvolt = <5500000>;",
        "regulator-max-microvolt = <5500000>",
        "backlight = <&pmi8998_wled>;",
        "reset-gpios = <&tlmm 6 GPIO_ACTIVE_LOW>;",
        "ts_int_default: ts-int-default-state", 'pins = "gpio31";',
        "ts_reset_default: ts-reset-default-state", 'pins = "gpio32";',
        "ts_int_sleep: ts-int-sleep-state", "input-enable;",
        "ts_reset_sleep: ts-reset-sleep-state",
        "qcom,discharge-resistor-kohms = <300>;",
        "regulator-over-current-protection;", "regulator-pull-down;",
        "regulator-soft-start;",
    ))
    for variant in (
        "p0-v2-tianma", "p0-v2.1-tianma", "p1-v2.1-tianma",
        "p2-v2.1-tianma", "mp-v2.1-tianma",
    ):
        require(f"arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium-{variant}.dts", (
            '&display_panel {\n\tcompatible = "tianma,fhd-video", "novatek,nt36672a";\n\tstatus = "okay";',
            "novatek@62 {", 'compatible = "novatek,NVT-ts_mi845", "novatek,NVT-ts";',
            "reg = <0x62>;", "vddio-supply = <&vreg_l14a_1p8>;",
            "lab-supply = <&lab>;", "ibb-supply = <&ibb>;",
            "novatek,irq-gpio = <&tlmm 31 0x2001>;",
            "novatek,reset-gpio = <&tlmm 32 0x00>;",
            'pinctrl-names = "pmx_ts_active", "pmx_ts_suspend";',
            "pinctrl-0 = <&ts_int_default &ts_reset_default>;",
            "pinctrl-1 = <&ts_int_sleep &ts_reset_sleep>;",
        ))
    print("PASS: Tianma/NT36672A and EBBG/FT8719 DSI modes, reset, rails, command sequences and Beryllium NVT touch protocol")
    print("LIMIT: source checks do not prove DSI panel light-up, touch IRQ operation, or physical boot.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
