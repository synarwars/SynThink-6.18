#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Validate POCO F1 panel/touch DTB wiring after the real DTB build."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def fdtget(dtb: Path, node: str, prop: str, kind: str = "s") -> str:
    result = subprocess.run(
        ["fdtget", "-t", kind, str(dtb), node, prop],
        check=False, text=True, capture_output=True,
    )
    if result.returncode:
        raise AssertionError(
            f"{dtb.name}: missing/unreadable {prop} at {node}: "
            f"{result.stderr.strip()}"
        )
    return result.stdout.strip()


def properties(dtb: Path, node: str) -> set[str]:
    result = subprocess.run(
        ["fdtget", "-p", str(dtb), node],
        check=False, text=True, capture_output=True,
    )
    if result.returncode:
        raise AssertionError(f"{dtb.name}: cannot enumerate properties at {node}")
    return set(result.stdout.split())


def find_compatible(dtb: Path, wanted: str) -> str:
    pending = ["/"]
    while pending:
        node = pending.pop()
        try:
            compatibles = fdtget(dtb, node, "compatible").split()
        except AssertionError:
            compatibles = []
        if wanted in compatibles:
            return node
        result = subprocess.run(
            ["fdtget", "-l", str(dtb), node],
            check=False, text=True, capture_output=True,
        )
        if result.returncode == 0:
            for child in result.stdout.split():
                pending.append((node.rstrip("/") + "/" + child) or "/")
    raise AssertionError(f"{dtb.name}: compatible node not found: {wanted}")


def require_props(dtb: Path, node: str, required: set[str]) -> None:
    missing = required - properties(dtb, node)
    if missing:
        raise AssertionError(
            f"{dtb.name}: {node} missing properties: {', '.join(sorted(missing))}"
        )


def validate(dtb_name: str, variant: str, panel_compat: str,
             touch_compat: str, address: str) -> None:
    dtb = Path(dtb_name)
    if not dtb.is_file():
        raise AssertionError(f"DTB does not exist: {dtb}")

    board_id = fdtget(dtb, "/", "qcom,board-id", "u").split()
    msm_id = fdtget(dtb, "/", "qcom,msm-id", "u").split()
    assert board_id == ["69", "0"], f"{dtb.name}: unexpected board-id {board_id}"
    assert msm_id == ["321", "131073"], f"{dtb.name}: unexpected msm-id {msm_id}"

    panel = find_compatible(dtb, panel_compat)
    touch = find_compatible(dtb, touch_compat)
    assert fdtget(dtb, panel, "status") == "okay", (
        f"{dtb.name}: panel node is not enabled"
    )
    require_props(dtb, panel, {
        "reset-gpios", "backlight", "vddio-supply",
        "vddpos-supply", "vddneg-supply",
    })
    require_props(dtb, touch, {
        "reg", "interrupts-extended", "reset-gpios", "panel",
        "iovcc-supply", "vcc-supply", "pinctrl-0", "pinctrl-1",
        "pinctrl-names", "touchscreen-size-x", "touchscreen-size-y",
    })

    actual_address = fdtget(dtb, touch, "reg", "x").split()
    assert actual_address == [address], (
        f"{dtb.name}: unexpected I2C address {actual_address}, expected {address}"
    )
    assert fdtget(dtb, touch, "touchscreen-size-x", "u") == "1080"
    assert fdtget(dtb, touch, "touchscreen-size-y", "u") == "2246"
    assert fdtget(dtb, touch, "pinctrl-names").split() == ["default", "sleep"]
    panel_phandle = fdtget(dtb, panel, "phandle", "x")
    touch_panel_phandle = fdtget(dtb, touch, "panel", "x")
    if panel_phandle != touch_panel_phandle:
        raise AssertionError(
            f"{dtb.name}: touchscreen panel phandle {touch_panel_phandle} "
            f"does not reference panel node {panel_phandle}"
        )
    i2c_bus = touch.rsplit("/", 1)[0] or "/"
    if fdtget(dtb, i2c_bus, "status") != "okay":
        raise AssertionError(f"{dtb.name}: touchscreen I2C controller is not enabled")

    print(
        f"PASS: {variant}: board identity, enabled {panel_compat} panel, "
        f"{touch_compat} touchscreen, I2C 0x{address}, IRQ/reset, "
        "panel supplies, touch supplies, pinctrl and 1080x2246 geometry"
    )


def main() -> int:
    if len(sys.argv) != 3:
        print(f"Usage: {sys.argv[0]} EBBG.dtb TIANMA.dtb", file=sys.stderr)
        return 2
    try:
        validate(sys.argv[1], "EBBG", "ebbg,ft8719", "focaltech,ft8719", "38")
        validate(
            sys.argv[2], "Tianma", "tianma,fhd-video",
            "novatek,nt36672a-ts", "1",
        )
    except (AssertionError, OSError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
