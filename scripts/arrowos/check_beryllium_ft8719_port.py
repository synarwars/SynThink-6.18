#!/usr/bin/env python3
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[2]
base = root / "drivers/input/touchscreen/focaltech_touch_mi"
required = [
    "Kconfig", "Makefile", "focaltech_core.c", "focaltech_core.h",
    "focaltech_i2c.c", "focaltech_config.h", "focaltech_upgrade_ft8719.c",
    "include/firmware/fw_ft8719_e10.i",
    "include/pramboot/FT8719_Pramboot_V0.5_20171221.i",
]
missing = [name for name in required if not (base / name).is_file()]
if missing:
    raise SystemExit("FAIL: missing FTS/FT8719 source assets: " + ", ".join(missing))
config = (base / "focaltech_config.h").read_text(errors="replace")
kconfig = (base / "Kconfig").read_text(errors="replace")
makefile = (base / "Makefile").read_text(errors="replace")
top_kconfig = (root / "drivers/input/touchscreen/Kconfig").read_text(errors="replace")
top_makefile = (root / "drivers/input/touchscreen/Makefile").read_text(errors="replace")
if "#define FTS_CHIP_TYPE   _FT8719" not in config:
    raise SystemExit("FAIL: FocalTech config is not targeting FT8719")
if "config TOUCHSCREEN_FTS_MI" not in kconfig or "focaltech_fts_mi.o" not in makefile:
    raise SystemExit("FAIL: FTS Kconfig/Makefile target is incomplete")
if 'source "drivers/input/touchscreen/focaltech_touch_mi/Kconfig"' not in top_kconfig:
    raise SystemExit("FAIL: FTS Kconfig is not sourced by touchscreen Kconfig")
if "focaltech_touch_mi/" not in top_makefile:
    raise SystemExit("FAIL: FTS driver directory is not built")
print("PASS: FocalTech FT8719 driver source, firmware, Kconfig and Makefile wiring are present")
