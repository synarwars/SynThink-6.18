#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Validate the imported SynThink 5.4 Action #203 FocalTech driver port."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DRIVER = ROOT / "drivers/input/touchscreen/focaltech_touch_mi"


def require(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit(f"FTS PORT BLOCKED: {message}")


def main() -> int:
    required = (
        "focaltech_core.c",
        "focaltech_core.h",
        "focaltech_i2c.c",
        "focaltech_flash.c",
        "focaltech_gesture.c",
        "focaltech_upgrade_ft8719.c",
        "fw_ft8719_e10.i",
        "pramboot_ft8719_e10.i",
        "Kconfig",
        "Makefile",
    )
    for name in required:
        require((DRIVER / name).is_file(), f"imported Action #203 file missing: {name}")

    core = (DRIVER / "focaltech_core.c").read_text(encoding="utf-8")
    flash = (DRIVER / "focaltech_flash.c").read_text(encoding="utf-8")
    ex_fun = (DRIVER / "focaltech_ex_fun.c").read_text(encoding="utf-8")
    i2c = (DRIVER / "focaltech_i2c.c").read_text(encoding="utf-8")
    kconfig = (DRIVER / "Kconfig").read_text(encoding="utf-8")

    require('regulator_get_optional(&data->client->dev, "avdd")' in core,
            "Beryllium AVDD must be optional")
    require("fb_register_client(" in core and "fb_unregister_client(" in core,
            "screen blank notifier must use the mainline FB notifier API")
    require("drm_register_client" not in core and "drm/drm_notifier.h" not in core,
            "downstream-only DRM notifier API remains")
    require("static int fts_ts_probe(struct i2c_client *client," not in core,
            "I2C probe still uses the removed two-argument signature")
    require("static void fts_ts_remove(struct i2c_client *client)" in core,
            "I2C remove must use the Linux 6.18 void signature")
    for text, name in ((core, "core"), (ex_fun, "ex_fun"), (flash, "flash")):
        for legacy in ("struct file_operations", "get_fs(", "set_fs(", "vfs_read("):
            require(legacy not in text, f"{name}: legacy kernel API remains: {legacy}")
    require("kernel_read(" in flash, "firmware-file read path must use kernel_read()")
    require("select INPUT_MT" in kconfig and "TOUCHSCREEN_COMMON" not in kconfig,
            "FTS Kconfig must use mainline INPUT_MT, not Xiaomi downstream TOUCHSCREEN_COMMON")
    require('"focaltech,focal"' in i2c,
            "FocalTech I2C OF table does not match the Beryllium FTS DTS compatible")

    root_kconfig = (ROOT / "drivers/input/touchscreen/Kconfig").read_text(encoding="utf-8")
    root_makefile = (ROOT / "drivers/input/touchscreen/Makefile").read_text(encoding="utf-8")
    production = (ROOT / "arch/arm64/configs/synthink_beryllium.config").read_text(encoding="utf-8")
    require('source "drivers/input/touchscreen/focaltech_touch_mi/Kconfig"' in root_kconfig,
            "root touchscreen Kconfig import missing")
    require("obj-$(CONFIG_TOUCHSCREEN_FTS_MI)" in root_makefile,
            "root touchscreen Makefile import missing")
    require("CONFIG_TOUCHSCREEN_FTS_MI=y" in production and "CONFIG_FB=y" in production,
            "production config must build FTS MI and FB notifier support")

    print("PASS: SynThink 5.4 Action #203 FocalTech FT8719 driver imported and Linux 6.18 API ported.")
    print("PASS: embedded E10 firmware/pramboot, optional AVDD, mainline I2C/proc/fb-notifier APIs and built-in config.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
