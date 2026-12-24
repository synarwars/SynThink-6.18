#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Guard the vendor NT36xxx Beryllium probe, firmware, IRQ and PM lifecycle."""
from pathlib import Path
import re
import sys


def function_body(source: str, signature: str) -> str:
    start = source.find(signature)
    if start < 0:
        raise AssertionError(f"function not found: {signature}")
    opening = source.find("{", start)
    if opening < 0:
        raise AssertionError(f"function body not found: {signature}")
    depth = 0
    for index in range(opening, len(source)):
        if source[index] == "{":
            depth += 1
        elif source[index] == "}":
            depth -= 1
            if depth == 0:
                return source[opening + 1:index]
    raise AssertionError(f"unterminated function: {signature}")


def ordered(body: str, tokens: list[str], name: str) -> None:
    positions = [body.find(token) for token in tokens]
    if any(position < 0 for position in positions):
        raise AssertionError(f"{name}: missing required operation: {tokens}")
    if positions != sorted(positions):
        raise AssertionError(f"{name}: unsafe operation order: {tokens}")


def main() -> int:
    base = Path("drivers/input/touchscreen/nt36xxx_beryllium")
    source = (base / "nt36xxx.c").read_text()
    header = (base / "nt36xxx.h").read_text()
    firmware = (base / "nt36xxx_fw_update.c").read_text()

    probe = function_body(source, "static int nvt_ts_probe(")
    suspend = function_body(source, "static int32_t nvt_ts_suspend(")
    resume = function_body(source, "static int32_t nvt_ts_resume(")
    gpio = function_body(source, "static int32_t nvt_gpio_config(")

    ordered(probe, [
        "nvt_parse_dt(&client->dev);",
        "nvt_pinctrl_init(ts);",
        "nvt_gpio_config(ts);",
        "i2c_check_functionality(client->adapter, I2C_FUNC_I2C)",
        "nvt_ts_check_chip_ver_trim();",
        "nvt_bootloader_reset();",
        "nvt_get_fw_info();",
        "input_register_device(ts->input_dev);",
        "nvt_get_reg(ts, true);",
        "gpio_to_irq(ts->irq_gpio);",
        "request_threaded_irq(",
        "nvt_get_config(ts);",
        "queue_delayed_work(nvt_fwu_wq, &ts->nvt_fwu_work",
        "nvt_irq_enable(true);",
    ], "nvt_ts_probe")

    ordered(suspend, [
        "nvt_irq_enable(false);",
        "enable_irq_wake(ts->client->irq);",
    ], "nvt_ts_suspend")
    ordered(resume, [
        "disable_irq_wake(ts->client->irq);",
        "nvt_bootloader_reset();",
        "nvt_irq_enable(true);",
    ], "nvt_ts_resume")

    for token in (
        'of_get_named_gpio_flags(np, "novatek,reset-gpio"',
        'of_get_named_gpio_flags(np, "novatek,irq-gpio"',
        "gpio_to_irq(ts->irq_gpio)",
    ):
        if token not in source and token not in gpio:
            raise AssertionError(f"GPIO binding path missing: {token}")
    for token in ("I2C_HW_Address 0x62", "I2C_FW_Address 0x01", "WAKEUP_GESTURE 1"):
        if token not in header:
            raise AssertionError(f"vendor NT36xxx hardware protocol setting missing: {token}")
    if "request_firmware(&fw_entry, filename" not in firmware:
        raise AssertionError("NVT firmware request path missing")
    if "novatek_nt36672_e10.fw" not in header:
        raise AssertionError("NVT fallback firmware filename missing")

    print("PASS: vendor NVT probe configures pinctrl/GPIO, identifies chip, registers input, then enables IRQ")
    print("PASS: NVT firmware update is deferred and loaded through request_firmware")
    print("PASS: gesture suspend/resume balances IRQ wake and resets the NT36xxx bootloader")
    print("LIMIT: runtime probe, firmware availability/version and actual IRQ reports still require device logs")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (AssertionError, OSError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        raise SystemExit(1)
