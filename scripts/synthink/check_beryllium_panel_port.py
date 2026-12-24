#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Check the Beryllium Tianma/NT36672A Linux 6.18 panel and touch port."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def require(path: str, fragments: tuple[str, ...]) -> None:
    text = (ROOT / path).read_text(encoding="utf-8")
    missing = [fragment for fragment in fragments if fragment not in text]
    if missing:
        raise SystemExit(f"{path}: missing port requirements: {missing}")


def main() -> int:
    # These timings match the pinned Beryllium vendor panel DTS:
    # 1080x2246, HFP/HBP/HSW=40/44/20, VFP/VBP/VSW=15/8/2 at 60 Hz.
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
    ))
    require("drivers/input/touchscreen/novatek-nvt-ts.c", (
        '.compatible = "novatek,nt36672a-ts"',
        "nvt_nt36672a_ts_data",
    ))
    require("arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium-common.dtsi", (
        "vddio-supply = <&vreg_l14a_1p8>;",
        "vddpos-supply = <&lab>;",
        "vddneg-supply = <&ibb>;",
        "regulator-min-microvolt = <5500000>;",
        "regulator-max-microvolt = <5500000>",
        "backlight = <&pmi8998_wled>;",
        "reset-gpios = <&tlmm 6 GPIO_ACTIVE_LOW>;",
        "ts_int_default: ts-int-default-state",
        'pins = "gpio31";',
        "ts_reset_default: ts-reset-default-state",
        'pins = "gpio32";',
        "ts_int_sleep: ts-int-sleep-state",
        "input-enable;",
        "ts_reset_sleep: ts-reset-sleep-state",
        "qcom,discharge-resistor-kohms = <300>;",
        "regulator-over-current-protection;",
        "regulator-pull-down;",
        "regulator-soft-start;",
    ))
    for variant in (
        "p0-v2-tianma",
        "p0-v2.1-tianma",
        "p1-v2.1-tianma",
        "p2-v2.1-tianma",
        "mp-v2.1-tianma",
    ):
        require(f"arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium-{variant}.dts", (
            '"tianma,fhd-video", "novatek,nt36672a"',
            "touchscreen@62 {",
            'compatible = "novatek,nt36672a-ts";',
            "reg = <0x62>;",
            "interrupts-extended = <&tlmm 31 IRQ_TYPE_EDGE_RISING>;",
            "reset-gpios = <&tlmm 32 GPIO_ACTIVE_LOW>;",
            "iovcc-supply = <&vreg_l14a_1p8>;",
            "vcc-supply = <&lab>;",
            "touchscreen-size-x = <1080>;",
            "touchscreen-size-y = <2246>;",
        ))
    print("PASS: Tianma panel mode/rails/reset and NT36672A touch GPIO/supply port source checks")
    print("LIMIT: source checks do not prove DSI panel light-up, touch IRQ operation, or physical boot.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
