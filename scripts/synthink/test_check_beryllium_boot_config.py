#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
import tempfile
import unittest
from pathlib import Path

from check_beryllium_boot_config import REQUIRED_BUILTIN, validate


class BootConfigTests(unittest.TestCase):
    def make_config(self, overrides=None):
        values = {key: ('"binder,hwbinder,vndbinder"' if key == "CONFIG_ANDROID_BINDER_DEVICES" else "y") for key in REQUIRED_BUILTIN}
        values.update(overrides or {})
        lines = []
        for key, value in values.items():
            if value == "y":
                lines.append(f"{key}=y")
            elif value.startswith('"'):
                lines.append(f"{key}={value}")
            else:
                lines.append(f"{key}={value}")
        tmp = tempfile.NamedTemporaryFile("w", encoding="utf-8", delete=False)
        tmp.write("\n".join(lines) + "\n")
        tmp.close()
        self.addCleanup(Path(tmp.name).unlink, missing_ok=True)
        return Path(tmp.name)

    def test_accepts_all_boot_critical_drivers_builtin(self):
        self.assertEqual(validate(self.make_config()), [])

    def test_rejects_qualcomm_ufs_as_module(self):
        errors = validate(self.make_config({"CONFIG_SCSI_UFS_QCOM": "m"}))
        self.assertTrue(any("CONFIG_SCSI_UFS_QCOM" in error for error in errors))

    def test_rejects_device_mapper_as_module(self):
        errors = validate(self.make_config({"CONFIG_BLK_DEV_DM": "m"}))
        self.assertTrue(any("CONFIG_BLK_DEV_DM" in error for error in errors))

    def test_rejects_binder_missing(self):
        errors = validate(self.make_config({"CONFIG_ANDROID_BINDER_IPC": "n"}))
        self.assertTrue(any("CONFIG_ANDROID_BINDER_IPC" in error for error in errors))

    def test_rejects_missing_sdm845_pinctrl(self):
        errors = validate(self.make_config({"CONFIG_PINCTRL_SDM845": "n"}))
        self.assertTrue(any("CONFIG_PINCTRL_SDM845" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
