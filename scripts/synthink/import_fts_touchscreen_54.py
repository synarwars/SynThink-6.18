#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Import and Linux 6.18-port the exact FocalTech driver used by SynThink 5.4 Action #203."""

from __future__ import annotations

import argparse
import hashlib
import re
import shutil
import zipfile
from pathlib import Path, PurePosixPath

SOURCE_SHA256 = "38007c795ea4b235ddf7c36fc61220f6349fdaeacf51547af9c13e42340462b9"
SOURCE_PREFIX = "beryllium_kernel_sdm845-rebase-exp/drivers/input/touchscreen/focaltech_touch_mi/"


def replace_once(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected one source anchor, found {count}")
    return text.replace(old, new, 1)


def apply_optional_avdd(core: str) -> str:
    if 'regulator_get_optional(&data->client->dev, "avdd")' in core:
        return core
    anchor = '#include "focaltech_core.h"\n'
    if "#include <linux/errno.h>" not in core:
        core = replace_once(core, anchor, anchor + "#include <linux/errno.h>\n", "AVDD errno include")
    core = replace_once(
        core,
        'data->avdd = regulator_get(&data->client->dev, "avdd");\n'
        '\tif (IS_ERR(data->avdd)) {\n'
        '\t\tret = PTR_ERR(data->avdd);\n'
        '\t\tFTS_ERROR("get vddio regulator failed,ret=%d", ret);\n'
        '\t\treturn ret;\n'
        '\t}\n',
        'data->avdd = regulator_get_optional(&data->client->dev, "avdd");\n'
        '\tif (IS_ERR(data->avdd)) {\n'
        '\t\tret = PTR_ERR(data->avdd);\n'
        '\t\tif (ret == -ENODEV || ret == -ENOENT) {\n'
        '\t\t\tdata->avdd = NULL;\n'
        '\t\t\tFTS_INFO("optional avdd supply absent; using vddio/lab/ibb rails");\n'
        '\t\t} else {\n'
        '\t\t\tFTS_ERROR("get optional avdd regulator failed,ret=%d", ret);\n'
        '\t\t\tgoto err_set_vtg_vdd;\n'
        '\t\t}\n'
        '\t}\n',
        "optional AVDD acquisition",
    )
    core = replace_once(
        core,
        'err_get_vsn:\n'
        '\tregulator_put(data->vsp);\n'
        'err_get_vsp:\n'
        'err_set_vtg_vdd:\n'
        '\tregulator_put(data->vddio);\n',
        'err_get_vsn:\n'
        '\tregulator_put(data->vsp);\n'
        'err_get_vsp:\n'
        '\tif (data->avdd)\n'
        '\t\tregulator_put(data->avdd);\n'
        'err_set_vtg_vdd:\n'
        '\tregulator_put(data->vddio);\n',
        "optional AVDD error cleanup",
    )
    core = replace_once(
        core,
        '\tregulator_put(data->vddio);\n\n'
        '\tregulator_put(data->vsp);\n',
        '\tif (data->avdd)\n'
        '\t\tregulator_put(data->avdd);\n'
        '\tregulator_put(data->vddio);\n\n'
        '\tregulator_put(data->vsp);\n',
        "optional AVDD release",
    )
    core = replace_once(
        core,
        '\t\t\tret = regulator_enable(data->avdd);\n'
        '\t\t\tif (ret) {\n'
        '\t\t\t\tFTS_ERROR("enable avdd regulator failed,ret=%d", ret);\n'
        '\t\t\t}\n',
        '\t\t\tif (data->avdd) {\n'
        '\t\t\t\tret = regulator_enable(data->avdd);\n'
        '\t\t\t\tif (ret)\n'
        '\t\t\t\t\tFTS_ERROR("enable avdd regulator failed,ret=%d", ret);\n'
        '\t\t\t}\n',
        "optional AVDD enable",
    )
    core = replace_once(
        core,
        '\t\t\tret = regulator_disable(data->avdd);\n'
        '\t\t\tif (ret) {\n'
        '\t\t\t\tFTS_ERROR("disable avdd regulator failed,ret=%d", ret);\n'
        '\t\t\t}\n',
        '\t\t\tif (data->avdd) {\n'
        '\t\t\t\tret = regulator_disable(data->avdd);\n'
        '\t\t\t\tif (ret)\n'
        '\t\t\t\t\tFTS_ERROR("disable avdd regulator failed,ret=%d", ret);\n'
        '\t\t\t}\n',
        "optional AVDD disable",
    )
    return core


def convert_proc_ops_text(text: str, label: str) -> str:
    pattern = re.compile(
        r"(?P<head>static\s+const\s+)struct file_operations"
        r"(?P<name>\s+\w+\s*=\s*\{)(?P<body>.*?)\n(?P<close>\};)",
        re.S,
    )

    def convert(match: re.Match[str]) -> str:
        # debugfs_create_file() still consumes struct file_operations in
        # Linux 6.18; only procfs registrations use struct proc_ops.
        if "tpdbg_operations" in match.group("name"):
            return match.group(0)
        body = match.group("body")
        body = body.replace("\t.owner = THIS_MODULE,\n", "")
        for old, new in (
            ("\t.read =", "\t.proc_read ="),
            ("\t.write =", "\t.proc_write ="),
            ("\t.open =", "\t.proc_open ="),
            ("\t.release =", "\t.proc_release ="),
        ):
            body = body.replace(old, new)
        return match.group("head") + "struct proc_ops" + match.group("name") + body + "\n" + match.group("close")

    converted, count = pattern.subn(convert, text)
    if count == 0 and "struct file_operations" in text:
        raise SystemExit(f"{label}: could not convert legacy proc file_operations")
    return converted


def convert_proc_ops(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    text = convert_proc_ops_text(text, path.name)
    remaining = re.findall(
        r"static\s+const\s+struct\s+file_operations\s+([A-Za-z0-9_]+)",
        text,
    )
    expected = ["tpdbg_operations"] if path.name == "focaltech_core.c" else []
    if remaining != expected:
        raise SystemExit(f"{path.name}: unexpected file_operations remain: {remaining}; expected {expected}")
    path.write_text(text, encoding="utf-8")

def patch_driver(driver: Path) -> None:
    core_path = driver / "focaltech_core.c"
    core = core_path.read_text(encoding="utf-8")
    core = apply_optional_avdd(core)

    # Linux 6.18 no longer gets pinctrl/of-GPIO declarations transitively
    # from downstream headers; include the owning mainline interfaces.
    required_headers = (
        "#include <linux/pinctrl/consumer.h>\n",
        "#include <linux/of_gpio.h>\n",
    )
    missing_headers = [header for header in required_headers if header.strip() not in core]
    if missing_headers:
        first_include = re.search(r"(?m)^#include\s+", core)
        if not first_include:
            raise SystemExit("FTS core has no include block for Linux 6.18 API headers")
        core = core[:first_include.start()] + "".join(missing_headers) + core[first_include.start():]

    # Linux 6.18 retains the framebuffer notifier payload and registration
    # helpers, but no longer exports the legacy FB_EVENT_BLANK numeric token.
    # Keep the established notifier event ABI used by the imported FocalTech
    # callback without depending on downstream DRM notifier headers.
    if "FB_EVENT_BLANK" in core and "#define FB_EVENT_BLANK" not in core:
        core = core.replace(
            '#include <linux/fb.h>\n',
            '#include <linux/fb.h>\n'
            '#ifndef FB_EVENT_BLANK\n'
            '#define FB_EVENT_BLANK 0x09\n'
            '#endif\n',
            1,
        )

    core = replace_once(
        core,
        '#ifdef CONFIG_DRM_PANEL\n'
        '#include <linux/notifier.h>\n'
        '#include <linux/fb.h>\n'
        '#include <drm/drm_notifier.h>\n'
        '#elif defined(CONFIG_HAS_EARLYSUSPEND)',
        '#ifdef CONFIG_FB\n'
        '#include <linux/notifier.h>\n'
        '#include <linux/fb.h>\n'
        '#elif defined(CONFIG_HAS_EARLYSUSPEND)',
        "mainline framebuffer notifier include",
    )
    core = core.replace("#ifdef CONFIG_DRM_PANEL", "#ifdef CONFIG_FB")

    # The mainline OF-GPIO API removed the downstream flags helper. Preserve
    # the GPIO specifier flags explicitly from the provider's #gpio-cells data.
    gpio_compat = (
        "static int synthink_of_get_named_gpio_flags(const struct device_node *np,\\n"
        "\\t\\tconst char *propname, int index, void *flags)\\n"
        "{\\n"
        "\\tstruct of_phandle_args gpiospec;\\n"
        "\\tint gpio;\\n"
        "\\n"
        "\\tgpio = of_get_named_gpio(np, propname, index);\\n"
        "\\tif (gpio < 0)\\n"
        "\\t\\treturn gpio;\\n"
        "\\n"
        "\\tif (flags) {\\n"
        "\\t\\t*(u32 *)flags = 0;\\n"
        "\\t\\tif (!of_parse_phandle_with_args(np, propname,\\n"
        "\\t\\t\\t\\t\\t   \"#gpio-cells\", index, &gpiospec)) {\\n"
        "\\t\\t\\tif (gpiospec.args_count > 1)\\n"
        "\\t\\t\\t\\t*(u32 *)flags = gpiospec.args[1];\\n"
        "\\t\\t\\tof_node_put(gpiospec.np);\\n"
        "\\t\\t}\\n"
        "\\t}\\n"
        "\\n"
        "\\treturn gpio;\\n"
        "}\\n\\n"
    )
    if "of_get_named_gpio_flags(" in core:
        first_include = re.search(r"(?m)^#include\\s+", core)
        if not first_include:
            raise SystemExit("FTS core has no include block for OF-GPIO compatibility helper")
        core = core[:first_include.start()] + gpio_compat + core[first_include.start():]
        core = core.replace(
            "of_get_named_gpio_flags(np, \\"focaltech,reset-gpio\\", 0, &pdata->reset_gpio_flags)",
            "synthink_of_get_named_gpio_flags(np, \\"focaltech,reset-gpio\\", 0, &pdata->reset_gpio_flags)",
        )
        if "of_get_named_gpio_flags(" in core.replace("static int synthink_of_get_named_gpio_flags(", ""):
            raise SystemExit("FTS core still calls removed of_get_named_gpio_flags API")
    core = core.replace("drm_register_client(", "fb_register_client(")
    core = core.replace("drm_unregister_client(", "fb_unregister_client(")
    # Translate downstream DRM blank-event payload to the mainline FB notifier
    # callback contract. fb_event keeps the data pointer; event is the callback
    # action argument rather than a member of the payload structure.
    core = core.replace("struct drm_notify_data", "struct fb_event")
    core = core.replace("evdata->event == DRM_EVENT_BLANK", "event == FB_EVENT_BLANK")
    core = core.replace("event == DRM_EVENT_BLANK", "event == FB_EVENT_BLANK")
    core = core.replace("event == DRM_EVENT_BLANK", "event == FB_EVENT_BLANK")
    core = core.replace("DRM_BLANK_UNBLANK", "FB_BLANK_UNBLANK")
    core = core.replace("DRM_BLANK_POWERDOWN", "FB_BLANK_POWERDOWN")
    forbidden_notifier_tokens = (
        "drm/drm_notifier.h",
        "drm_register_client",
        "drm_unregister_client",
        "struct drm_notify_data",
        "DRM_EVENT_BLANK",
        "DRM_BLANK_",
    )
    remaining_notifier_tokens = [
        token for token in forbidden_notifier_tokens if token in core
    ]
    if remaining_notifier_tokens:
        locations = []
        for token in remaining_notifier_tokens:
            for line_number, line in enumerate(core.splitlines(), 1):
                if token in line:
                    locations.append(f"{token!r} at focaltech_core.c:{line_number}: {line.strip()}")
        raise SystemExit(
            "FTS core still references downstream DRM notifier API; "
            "remaining token names and source lines: " + repr(locations)
        )

    core = replace_once(
        core,
        "static int fts_ts_probe(struct i2c_client *client, const struct i2c_device_id *id)",
        "static int fts_ts_probe(struct i2c_client *client)",
        "Linux 6.18 I2C probe signature",
    )
    core = replace_once(
        core,
        "static int fts_ts_remove(struct i2c_client *client)",
        "static void fts_ts_remove(struct i2c_client *client)",
        "Linux 6.18 I2C remove signature",
    )
    remove_start = core.index("static void fts_ts_remove(struct i2c_client *client)")
    remove_open = core.index("{", remove_start)
    depth = 0
    remove_end = -1
    for offset in range(remove_open, len(core)):
        if core[offset] == "{":
            depth += 1
        elif core[offset] == "}":
            depth -= 1
            if depth == 0:
                remove_end = offset + 1
                break
    if remove_end < 0:
        raise SystemExit("cannot find end of FocalTech I2C remove function")
    remove_body = core[remove_start:remove_end]
    if "\treturn 0;" not in remove_body:
        raise SystemExit("void I2C remove return: final int return not found")
    remove_body = remove_body.replace("\treturn 0;", "\treturn;")
    core = core[:remove_start] + remove_body + core[remove_end:]

    core = convert_proc_ops_text(core, "focaltech_core.c")

    # The legacy driver expects these project-name and lockdown properties.
    core = core.replace(
        'if (!ret)\n\t\tFTS_ERROR("Unable to get project name");',
        'if (ret)\n\t\tFTS_ERROR("Unable to get project name");',
    )
    core = core.replace(
        'if (!ret)\n\t\tFTS_ERROR("Unable to get lockdown-info-addr");',
        'if (ret)\n\t\tFTS_ERROR("Unable to get lockdown-info-addr");',
    )
    core_path.write_text(core, encoding="utf-8")

    flash_path = driver / "focaltech_flash.c"
    flash = flash_path.read_text(encoding="utf-8")
    flash = replace_once(flash, "\tmm_segment_t old_fs;\n", "", "removed set_fs type")
    flash = replace_once(
        flash,
        '\told_fs = get_fs();\n'
        '\tset_fs(KERNEL_DS);\n'
        '\tpos = 0;\n'
        '\tret = vfs_read(filp, *file_buf, file_len, &pos);\n'
        '\tif (ret < 0)\n'
        '\t\tFTS_ERROR("read file fail");\n'
        '\tFTS_INFO("file len:%x read len:%x pos:%x", (u32) file_len, ret, (u32) pos);\n'
        '\tfilp_close(filp, NULL);\n'
        '\tset_fs(old_fs);\n',
        '\tpos = 0;\n'
        '\tret = kernel_read(filp, *file_buf, file_len, &pos);\n'
        '\tif (ret < 0)\n'
        '\t\tFTS_ERROR("read file fail");\n'
        '\tFTS_INFO("file len:%x read len:%x pos:%x", (u32) file_len, ret, (u32) pos);\n'
        '\tfilp_close(filp, NULL);\n',
        "Linux 6.18 kernel_read conversion",
    )
    flash_path.write_text(flash, encoding="utf-8")

    convert_proc_ops(driver / "focaltech_ex_fun.c")

    kconfig = driver / "Kconfig"
    k = kconfig.read_text(encoding="utf-8")
    k = k.replace("select TOUCHSCREEN_COMMON", "select INPUT_MT")
    if "select INPUT_MT" not in k:
        raise SystemExit("FTS Kconfig must select INPUT_MT")
    k = k.replace(
        "depends on I2C",
        "depends on I2C && INPUT && GPIOLIB && REGULATOR && PINCTRL && OF",
    )
    kconfig.write_text(k, encoding="utf-8")

    for name in ("focaltech_core.c", "focaltech_flash.c", "focaltech_ex_fun.c"):
        text = (driver / name).read_text(encoding="utf-8")
        for legacy in ("get_fs(", "set_fs(", "vfs_read(", "drm_register_client", "drm_unregister_client", "struct drm_notify_data", "DRM_EVENT_BLANK", "DRM_BLANK_"):
            if legacy in text:
                raise SystemExit(f"{name}: unsupported Linux 6.18 API remains: {legacy}")
    if not re.search(r"static\s+const\s+struct\s+file_operations\s+tpdbg_operations", core):
        raise SystemExit("debugfs tpdbg_operations must retain struct file_operations on Linux 6.18")
    if "debugfs_create_file(" not in core or "&tpdbg_operations" not in core:
        raise SystemExit("debugfs operations type is not wired to debugfs_create_file")

    if "static int fts_ts_probe(struct i2c_client *client," in core:
        raise SystemExit("FTS probe still has the removed I2C device-id argument")
    if "static int fts_ts_remove(" in core:
        raise SystemExit("FTS remove still returns int")
    if 'regulator_get(&data->client->dev, "avdd")' in core:
        raise SystemExit("FTS AVDD must remain optional on Beryllium")


def extract_driver(source_zip: Path, root: Path) -> Path:
    digest = hashlib.sha256(source_zip.read_bytes()).hexdigest()
    if digest != SOURCE_SHA256:
        raise SystemExit(f"SynThink 5.4 source SHA-256 mismatch: {digest}")
    target = root / "drivers/input/touchscreen/focaltech_touch_mi"
    if target.exists():
        shutil.rmtree(target)
    target.mkdir(parents=True)
    count = 0
    with zipfile.ZipFile(source_zip) as archive:
        for info in archive.infolist():
            if not info.filename.startswith(SOURCE_PREFIX) or info.is_dir():
                continue
            relative = PurePosixPath(info.filename[len(SOURCE_PREFIX):])
            if not relative.parts or ".." in relative.parts:
                raise SystemExit(f"unsafe FTS source archive path: {info.filename}")
            output = target.joinpath(*relative.parts)
            output.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(info) as src, output.open("wb") as dst:
                shutil.copyfileobj(src, dst)
            count += 1
    if count < 10 or not (target / "focaltech_core.c").is_file():
        raise SystemExit(f"FTS source archive did not contain expected driver tree (files={count})")
    return target


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-zip", type=Path, required=True)
    parser.add_argument("--kernel-root", type=Path, default=Path.cwd())
    args = parser.parse_args()
    root = args.kernel_root.resolve()
    driver = extract_driver(args.source_zip.resolve(), root)
    patch_driver(driver)
    core = (driver / "focaltech_core.c").read_text(encoding="utf-8").splitlines()
    for first, last in ((1615, 1660), (1895, 1960), (1, 110)):
        print(f"FTS SOURCE DIAGNOSTIC focaltech_core.c:{first}-{last}")
        for index in range(first - 1, min(last, len(core))):
            print(f"{index + 1}: {core[index]}")
    print(f"PASS: imported and Linux 6.18-ported SynThink 5.4 Action #203 FTS source: {driver}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
