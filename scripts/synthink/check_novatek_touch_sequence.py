#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Guard Novatek NT36672A touchscreen power/reset/IRQ sequencing."""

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
    source = Path("drivers/input/touchscreen/novatek-nvt-ts.c").read_text()
    start = function_body(source, "static int nvt_ts_start(")
    stop = function_body(source, "static void nvt_ts_stop(")
    probe = function_body(source, "static int nvt_ts_probe(")

    ordered(start, [
        "regulator_bulk_enable(",
        "gpiod_set_value_cansleep(data->reset_gpio, 0);",
        "msleep(100);",
        "enable_irq(data->client->irq);",
    ], "nvt_ts_start")
    ordered(stop, [
        "disable_irq(data->client->irq);",
        "gpiod_set_value_cansleep(data->reset_gpio, 1);",
        "regulator_bulk_disable(",
    ], "nvt_ts_stop")

    if "IRQF_NO_AUTOEN" not in probe:
        raise AssertionError("nvt_ts_probe must request IRQ disabled until start")
    if "input->open = nvt_ts_start;" not in probe:
        raise AssertionError("input open callback is not wired to nvt_ts_start")
    if "input->close = nvt_ts_stop;" not in probe:
        raise AssertionError("input close callback is not wired to nvt_ts_stop")

    print("PASS: Novatek regulator -> reset release -> 100ms startup -> IRQ enable")
    print("PASS: Novatek IRQ disable -> reset assert -> regulator shutdown")
    print("PASS: IRQF_NO_AUTOEN and input open/close callbacks are wired")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (AssertionError, OSError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        raise SystemExit(1)
