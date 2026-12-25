#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Validate the Beryllium NT36xxx hardware/firmware address and DT contract."""

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
VARIANTS = ("p0-v2", "p0-v2.1", "p1-v2.1", "p2-v2.1", "mp-v2.1")


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def require(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit("FAIL: " + message)


def node_body(source: str, node: str) -> str:
    match = re.search(r"(?m)^\s*" + re.escape(node) + r"\s*[{]", source)
    if not match:
        return ""
    start = match.end()
    depth = 1
    for index in range(start, len(source)):
        if source[index] == "{":
            depth += 1
        elif source[index] == "}":
            depth -= 1
            if depth == 0:
                return source[start:index]
    return ""


def function_body(source: str, signature: str) -> str:
    start = source.find(signature)
    require(start >= 0, f"missing function {signature}")
    opening = source.find("{", start)
    require(opening >= 0, f"missing body for {signature}")
    depth = 0
    for index in range(opening, len(source)):
        if source[index] == "{":
            depth += 1
        elif source[index] == "}":
            depth -= 1
            if depth == 0:
                return source[opening + 1:index]
    require(False, f"unterminated function {signature}")
    return ""

def ordered(body: str, tokens: tuple[str, ...], name: str) -> None:
    positions = [body.find(token) for token in tokens]
    require(all(position >= 0 for position in positions), f"{name}: missing required operation")
    require(positions == sorted(positions), f"{name}: unsafe operation ordering")

def main() -> int:
    driver_path = "drivers/input/touchscreen/nt36xxx_beryllium/nt36xxx.c"
    header_path = "drivers/input/touchscreen/nt36xxx_beryllium/nt36xxx.h"
    firmware_path = "drivers/input/touchscreen/nt36xxx_beryllium/nt36xxx_fw_update.c"
    driver, header, firmware = read(driver_path), read(header_path), read(firmware_path)
    config = read("arch/arm64/configs/synthink_beryllium.config")
    kconfig = read("drivers/input/touchscreen/Kconfig")
    parent_makefile = read("drivers/input/touchscreen/Makefile")
    sub_makefile = read("drivers/input/touchscreen/nt36xxx_beryllium/Makefile")

    require("#include <linux/pm.h>" in driver, "Linux 6.18 PM API include missing")
    require("#include <linux/gpio/consumer.h>" in driver and 'devm_gpiod_get(dev, "irq", GPIOD_IN)' in driver,
            "NVT IRQ GPIO must use the Linux descriptor consumer API")
    require('devm_gpiod_get(dev, "reset", GPIOD_OUT_HIGH)' in driver and
            "gpiod_to_irq(ts->irq_gpio)" in driver and
            "gpiod_set_value_cansleep(ts->reset_gpio, 1)" in driver,
            "NVT reset/IRQ operations must remain descriptor-based")
    for legacy in ("linux/of_gpio.h", "of_get_named_gpio(", "gpio_request_one(", "gpio_free(", "gpio_to_irq(", "gpio_set_value("):
        require(legacy not in driver, f"removed Linux 6.18 GPIO API remains: {legacy}")
    require("I2C_HW_Address 0x62" in header, "NT36672A hardware I2C address must be 0x62")
    require("I2C_FW_Address 0x01" in header and "I2C_BLDR_Address 0x01" in header,
            "firmware/bootloader I2C address must remain 0x01")
    require("#define BOOT_UPDATE_FIRMWARE 0" in header,
            "unverified firmware flashing must remain disabled")
    require("I2C_FW_Address 0x01" in header and "I2C_BLDR_Address 0x01" in header,
            "NT36xxx firmware/bootloader address 0x01 must remain distinct from hardware address 0x62")
    require('.compatible = "novatek,NVT-ts_mi845"' in driver and
            '.compatible = "novatek,NVT-ts"' in driver,
            "both boot-proven SynThinkV1 and SynThink 5.4 vendor OF compatibles must bind")
    require("config TOUCHSCREEN_NT36XXX_BERYLLIUM" in kconfig,
            "Beryllium NT36xxx Kconfig symbol missing")
    require("obj-$(CONFIG_TOUCHSCREEN_NT36XXX_BERYLLIUM)" in parent_makefile and
            "nt36xxx_beryllium/" in parent_makefile,
            "touchscreen parent Makefile does not include Beryllium NT36xxx directory")
    require("nt36xxx_beryllium-y := nt36xxx.o nt36xxx_fw_update.o" in sub_makefile,
            "Beryllium NT36xxx composite object is incomplete")
    require("CONFIG_TOUCHSCREEN_NT36XXX_BERYLLIUM=y" in config,
            "Beryllium NT36xxx driver is not built in")
    require("# CONFIG_TOUCHSCREEN_NOVATEK_NVT_TS is not set" in config,
            "generic Novatek driver must not compete with the Beryllium NT36xxx protocol driver")

    for token in (
        "novatek,vddio-reg-name", "novatek,lab-reg-name", "novatek,ibb-reg-name",
        "novatek,config-array-size", "novatek,fw-name",
    ):
        require(token in driver, f"driver does not parse required DT property {token}")
    require("nvt_set_page(I2C_FW_Address" in driver,
            "NT36xxx firmware event-buffer page selection missing")
    require("EVENT_BUF_ADDR" in driver and "POINT_DATA_LEN + 1" in driver,
            "NT36xxx touch event-buffer read path missing")
    require("request_firmware(&fw_entry" in firmware,
            "firmware loader path is missing")
    require("pm_sleep_ptr(&nvt_ts_pm_ops)" in driver,
            "Linux 6.18 runtime/system sleep PM ops are not wired")
    require("bool gesture_regulators_enabled;" in header,
            "gesture regulator reference ownership state missing")
    suspend = function_body(driver, "static int32_t nvt_ts_suspend(")
    resume = function_body(driver, "static int32_t nvt_ts_resume(")
    remove = function_body(driver, "static void nvt_ts_remove(")
    ordered(suspend, (
        "nvt_enable_reg(ts, true);",
        "ts->gesture_regulators_enabled = true;",
        "buf[1] = 0x13;",
        "CTP_I2C_WRITE(ts->client, I2C_FW_Address, buf, 2);",
        "enable_irq_wake(ts->client->irq);",
    ), "gesture suspend")
    ordered(resume, (
        "disable_irq_wake(ts->client->irq);",
        "nvt_enable_reg(ts, false);",
        "ts->gesture_regulators_enabled = false;",
        "nvt_bootloader_reset();",
    ), "gesture resume")
    ordered(remove, (
        "if (ts->gesture_regulators_enabled)",
        "nvt_enable_reg(ts, false);",
        "ts->gesture_regulators_enabled = false;",
        "nvt_get_reg(ts, false);",
    ), "remove regulator cleanup")
    require("static const struct proc_ops nvt_flash_fops" in driver and
            ".proc_read = nvt_flash_read" in driver and "struct file_operations nvt_flash_fops" not in driver,
            "NT36xxx proc interface must use the Linux 6.18 proc_ops API")

    common = read("arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium-common.dtsi")
    for token in (
        "ts_int_default: ts-int-default-state",
        "ts_int_sleep: ts-int-sleep-state",
        "ts_reset_default: ts-reset-default-state",
        "ts_reset_sleep: ts-reset-sleep-state",
        'pins = "gpio31";',
        'pins = "gpio32";',
    ):
        require(token in common, f"common Beryllium pinctrl is missing {token}")

    for variant in VARIANTS:
        path = f"arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium-{variant}-tianma.dts"
        source = read(path)
        node = node_body(source, "novatek@62")
        require(bool(node), f"{variant}: novatek@62 node missing")
        for token in (
            'compatible = "novatek,NVT-ts_mi845", "novatek,NVT-ts";',
            "reg = <0x62>;",
            'vddio-supply = <&vreg_l14a_1p8>;',
            "lab-supply = <&lab>;",
            "ibb-supply = <&ibb>;",
            'novatek,vddio-reg-name = "vddio";',
            'novatek,lab-reg-name = "lab";',
            'novatek,ibb-reg-name = "ibb";',
            "reset-gpios = <&tlmm 32 0x00>;",
            "irq-gpios = <&tlmm 31 0x01>;",
            "novatek,reset-gpio = <&tlmm 32 0x00>;",
            "novatek,irq-gpio = <&tlmm 31 0x2001>;",
            'pinctrl-names = "pmx_ts_active", "pmx_ts_suspend";',
            "pinctrl-0 = <&ts_int_default &ts_reset_default>;",
            "pinctrl-1 = <&ts_int_sleep &ts_reset_sleep>;",
            "novatek,config-array-size = <2>;",
            'novatek,fw-name = "novatek_nt36672_e10_hw01.fw";',
            'novatek,fw-name = "novatek_nt36672_e10_hw02.fw";',
        ):
            require(token in node, f"{variant}: missing NT36xxx binding token: {token}")
        require("touchscreen@1" not in source and "reg = <0x01>;" not in node,
                f"{variant}: stale generic NVT address remains")

    print("PASS: SynThinkV1/SynThink 5.4 NT36xxx hardware 0x62 and firmware 0x01 address split")
    print("PASS: Beryllium OF match, regulator names, GPIO31/32, active/suspend pinctrl and firmware config")
    print("PASS: Linux 6.18 built-in NT36xxx driver and PM binding")
    print("LIMIT: actual firmware availability and touch IRQ/reporting still require device runtime evidence")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
