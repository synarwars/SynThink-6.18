        "ts->gesture_regulators_enabled = false;",
#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Guard the Beryllium NT36xxx probe, dual-address protocol, IRQ and PM lifecycle."""
from pathlib import Path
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
    remove = function_body(source, "static void nvt_ts_remove(")
    gpio = function_body(source, "static int nvt_gpio_config(")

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
        "nvt_irq_enable(false);",
        "nvt_irq_enable(true);",
    ], "nvt_ts_probe")

    ordered(suspend, [
        "nvt_enable_reg(ts, true);",
        "ts->gesture_regulators_enabled = true;",
        "buf[1] = 0x13;",
        "CTP_I2C_WRITE(ts->client, I2C_FW_Address, buf, 2);",
        "enable_irq_wake(ts->client->irq);",
    ], "nvt_ts_suspend")
    ordered(resume, [
        "disable_irq_wake(ts->client->irq);",
        "nvt_enable_reg(ts, false);",
        "nvt_bootloader_reset();",
        "bTouchIsAwake = 1;",
    ], "nvt_ts_resume")

    ordered(remove, [
        "if (ts->gesture_regulators_enabled)",
        "nvt_enable_reg(ts, false);",
        "ts->gesture_regulators_enabled = false;",
        "nvt_get_reg(ts, false);",
    ], "nvt_ts_remove")

    for token in (
        'of_get_named_gpio_flags(np, "novatek,irq-gpio"',
        "gpio_to_irq(ts->irq_gpio)",
    ):
        if token not in source and token not in gpio:
            raise AssertionError(f"GPIO binding path missing: {token}")
    for token in (
        "I2C_HW_Address 0x62", "I2C_FW_Address 0x01",
        "I2C_BLDR_Address 0x01", "WAKEUP_GESTURE 1",
        "BOOT_UPDATE_FIRMWARE 0",
    ):
        if token not in header:
            raise AssertionError(f"vendor NT36xxx hardware protocol setting missing: {token}")
    if "request_firmware(&fw_entry, filename" not in firmware:
        raise AssertionError("NVT firmware update source path missing")
    if "#define BOOT_UPDATE_FIRMWARE 0" not in header:
        raise AssertionError("unverified NVT firmware flashing must remain disabled")

    print("PASS: vendor NVT probe configures pinctrl/GPIO, identifies chip, registers input, then enables IRQ")
    print("PASS: suspend/resume keeps NT36xxx rails alive for gesture wake and balances IRQ wake")
    print("PASS: hardware address 0x62 and firmware/bootloader address 0x01 remain distinct")
    print("PASS: firmware flashing is disabled until a matching, verified Beryllium firmware blob is supplied")
    print("LIMIT: runtime probe, controller firmware state and actual IRQ/input reports still require device logs")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (AssertionError, OSError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        raise SystemExit(1)
