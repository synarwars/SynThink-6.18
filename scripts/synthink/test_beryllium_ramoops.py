#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0
"""Guard Beryllium persistent crash/console logging across failed boots."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]


class BerylliumRamoopsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dts = (ROOT / "arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium-common.dtsi").read_text()
        cls.config = (ROOT / "arch/arm64/configs/synthink_beryllium.config").read_text()
        cls.gate = (ROOT / "scripts/synthink/check_beryllium_boot_config.py").read_text()

    def test_reserved_ram_matches_known_beryllium_crash_area(self):
        self.assertIn("ramoops: ramoops@b0000000 {", self.dts)
        self.assertIn('compatible = "ramoops";', self.dts)
        self.assertIn("reg = <0 0xb0000000 0 0x00400000>;", self.dts)
        self.assertIn("record-size = <0x40000>;", self.dts)
        self.assertIn("console-size = <0x40000>;", self.dts)
        self.assertIn("ftrace-size = <0x40000>;", self.dts)
        self.assertIn("pmsg-size = <0x200000>;", self.dts)

    def test_pstore_console_and_ram_backend_are_builtin(self):
        for option in (
            "CONFIG_PSTORE=y",
            "CONFIG_PSTORE_RAM=y",
            "CONFIG_PSTORE_CONSOLE=y",
            "CONFIG_PSTORE_PMSG=y",
        ):
            with self.subTest(option=option):
                self.assertIn(option, self.config)
                self.assertIn(f'"{option.split("=")[0]}"', self.gate)

    def test_boot_config_gate_does_not_treat_pstore_as_optional(self):
        for option in ("CONFIG_PSTORE", "CONFIG_PSTORE_RAM",
                       "CONFIG_PSTORE_CONSOLE", "CONFIG_PSTORE_PMSG"):
            with self.subTest(option=option):
                self.assertIn(f'"{option}":', self.gate)


if __name__ == "__main__":
    unittest.main(verbosity=2)
