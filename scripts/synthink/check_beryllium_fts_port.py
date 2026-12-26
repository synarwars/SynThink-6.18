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
        "focaltech_esdcheck.c",
        "focaltech_ex_fun.c",
        "focaltech_ex_mode.c",
        "focaltech_flash.c",
        "focaltech_gesture.c",
        "focaltech_point_report_check.c",
        "focaltech_upgrade_ft8719.c",
        "focaltech_upgrade_ft5452.c",
        "include/firmware/fw_ft8719_e10.i",
        "include/pramboot/FT8719_Pramboot_V0.5_20171221.i",
        "Kconfig",
        "Makefile",
    )
    for name in required:
        require((DRIVER / name).is_file(), f"imported Action #203 file missing: {name}")

    core = (DRIVER / "focaltech_core.c").read_text(encoding="utf-8")
    flash = (DRIVER / "focaltech_flash.c").read_text(encoding="utf-8")
    ex_fun = (DRIVER / "focaltech_ex_fun.c").read_text(encoding="utf-8")
    kconfig = (DRIVER / "Kconfig").read_text(encoding="utf-8")

    require('regulator_get_optional(&data->client->dev, "avdd")' in core,
            "Beryllium AVDD must be optional")
    require("fb_register_client(" in core and "fb_unregister_client(" in core,
            "screen blank notifier must use the mainline FB notifier API")
    require("#include <linux/pinctrl/consumer.h>" in core and "#include <linux/of_gpio.h>" in core,
            "mainline pinctrl and OF-GPIO declarations must be included explicitly")
    require("synthink_of_get_named_gpio_with_flags(" in core and
            "of_parse_phandle_with_args(" in core and
            "of_get_named_gpio_flags(np," not in core,
            "removed downstream OF-GPIO flags helper must be ported using mainline OF phandle parsing")
    require("struct fb_event" in core and "event == FB_EVENT_BLANK" in core,
            "screen blank callback must use the mainline FB notifier payload/action")
    require("FB_BLANK_UNBLANK" in core and "FB_BLANK_POWERDOWN" in core,
            "screen blank callback must use mainline FB blank states")
    require(
        "drm_register_client" not in core and "drm/drm_notifier.h" not in core
        and "DRM_EVENT_BLANK" not in core and "DRM_BLANK_" not in core,
        "downstream-only DRM notifier API remains",
    )
    require("struct file_operations tpdbg_operations" in core,
            "debugfs operations must retain struct file_operations on Linux 6.18")
    require("debugfs_create_file(" in core and "&tpdbg_operations" in core,
            "debugfs operations are not wired to debugfs_create_file")
    require("static int fts_ts_probe(struct i2c_client *client," not in core,
            "I2C probe still uses the removed two-argument signature")
    require("static void fts_ts_remove(struct i2c_client *client)" in core,
            "I2C remove must use the Linux 6.18 void signature")
    for text, name in ((core, "core"), (ex_fun, "ex_fun"), (flash, "flash")):
        for legacy in ("get_fs(", "set_fs(", "vfs_read("):
            require(legacy not in text, f"{name}: legacy kernel API remains: {legacy}")
    require("struct file_operations" not in ex_fun and "struct file_operations" not in flash,
            "procfs files must use proc_ops; debugfs exception applies only to core tpdbg_operations")
    require("kernel_read(" in flash, "firmware-file read path must use kernel_read()")
    require("select INPUT_MT" in kconfig and "TOUCHSCREEN_COMMON" not in kconfig,
            "FTS Kconfig must use mainline INPUT_MT, not Xiaomi downstream TOUCHSCREEN_COMMON")
    require('"focaltech,focal"' in core,
            "FocalTech I2C OF table does not match the Beryllium FTS DTS compatible")

    root_kconfig = (ROOT / "drivers/input/touchscreen/Kconfig").read_text(encoding="utf-8")
    root_makefile = (ROOT / "drivers/input/touchscreen/Makefile").read_text(encoding="utf-8")
    production = (ROOT / "arch/arm64/configs/synthink_beryllium_fts.config").read_text(encoding="utf-8")
    require('source "drivers/input/touchscreen/focaltech_touch_mi/Kconfig"' in root_kconfig,
            "root touchscreen Kconfig import missing")
    require("obj-$(CONFIG_TOUCHSCREEN_FTS_MI)" in root_makefile,
            "root touchscreen Makefile import missing")
    require("CONFIG_TOUCHSCREEN_FTS_MI=y" in production and "CONFIG_FB=y" in production,
            "FTS overlay must build FTS MI and FB notifier support")
    require("# CONFIG_DRM_PANEL_NOVATEK_NT36672A is not set" in production and
            "# CONFIG_TOUCHSCREEN_NT36XXX_BERYLLIUM is not set" in production,
            "FTS overlay must disable NVT/Tianma panel and touchscreen")

    # Verify the separate EBBG DRM panel path, not only its DT compatible.
    panel = (ROOT / "drivers/gpu/drm/panel/panel-ebbg-ft8719.c").read_text(encoding="utf-8")
    panel_kconfig = (ROOT / "drivers/gpu/drm/panel/Kconfig").read_text(encoding="utf-8")
    panel_makefile = (ROOT / "drivers/gpu/drm/panel/Makefile").read_text(encoding="utf-8")
    require("config DRM_PANEL_EBBG_FT8719" in panel_kconfig and
            "obj-$(CONFIG_DRM_PANEL_EBBG_FT8719) += panel-ebbg-ft8719.o" in panel_makefile,
            "EBBG FT8719 panel Kconfig/Kbuild wiring missing")
    for token in (
        '"vddio"', '"vddpos"', '"vddneg"', "regulator_bulk_enable(",
        "regulator_bulk_disable(", 'devm_gpiod_get(dev, "reset", GPIOD_OUT_HIGH)',
        ".hdisplay = 1080", ".vdisplay = 2246", "dsi->lanes = 4",
        "MIPI_DSI_FMT_RGB888", "ctx->panel.prepare_prev_first = true",
        "drm_panel_of_backlight(&ctx->panel)", "drm_panel_add(&ctx->panel)",
        "mipi_dsi_attach(dsi)", '.compatible = "ebbg,ft8719"',
    ):
        require(token in panel, f"EBBG panel driver missing display-path element: {token}")

    installer_path = ROOT / "device/beryllium/anykernel/fts/anykernel.sh"
    require(installer_path.is_file(), "FTS AnyKernel installer is missing")
    installer = installer_path.read_text(encoding="utf-8")
    for setting in (
        "BLOCK=/dev/block/bootdevice/by-name/boot;",
        "IS_SLOT_DEVICE=0;",
        "RAMDISK_COMPRESSION=auto;",
        "PATCH_VBMETA_FLAG=auto;",
        "do.systemless=1",
    ):
        require(setting in installer, f"FTS installer is missing required setting: {setting}")
    require('[ -e "$BLOCK" ] || abort' in installer,
            "FTS installer must verify the boot partition before writing")
    require('[ -s "$AKHOME/Image.gz-dtb" ] || abort' in installer,
            "FTS installer must require one root Image.gz-dtb payload")
    require('patch_cmdline "msm.skip_gpu" "msm.skip_gpu=1";' in installer,
            "FTS installer must enforce KGSL/DRM single GPU ownership")
    require('grep -R -q "msm.skip_gpu=1" "$SPLITIMG" || abort' in installer,
            "FTS installer must verify the GPU ownership cmdline before boot write")
    require("dump_boot;" in installer and "write_boot;" in installer,
            "FTS installer must preserve the existing boot ramdisk via AnyKernel dump/write")
    for tool in ("collect_recovery_failure_evidence.sh", "collect_runtime_evidence.sh"):
        require(tool in installer, f"FTS installer must expose diagnostic tool: {tool}")
    require(not any(token in installer.lower() for token in (
        "restore_previous_boot", "restore-previous-boot", "restore_stock_boot",
        "backup_dir", "boot-before-synthink",
    )), "FTS installer must not add a previous-boot restore or backup tool")

    print("PASS: SynThink 5.4 Action #203 FocalTech FT8719 driver imported and Linux 6.18 API ported.")
    print("PASS: embedded E10 firmware/pramboot, optional AVDD, mainline I2C/proc/fb-notifier APIs and built-in config.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
