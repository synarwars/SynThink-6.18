#!/usr/bin/env python3
"""Guard Qualcomm GENI QUP mutually-exclusive I2C/SPI/UART aliases on Beryllium."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[2]
QUP = ROOT / "arch/arm64/boot/dts/qcom/sdm845.dtsi"
PANEL_DTS = (
    ROOT / "arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium-ebbg.dts",
    ROOT / "arch/arm64/boot/dts/qcom/sdm845-xiaomi-beryllium-tianma.dts",
)


def node_status(source: str, label: str) -> str | None:
    match = re.search(
        rf"(?m)^\s*{re.escape(label)}:\s*[^{{]+\{{(.*?)^\s*\}};",
        source,
        re.S,
    )
    if not match:
        raise AssertionError(f"missing GENI node {label}")
    status = re.search(r'(?m)^\s*status\s*=\s*"([^"]+)"\s*;', match.group(1))
    return status.group(1) if status else None


def overlay_status(source: str, label: str) -> str | None:
    match = re.search(
        rf"(?m)^\s*&{re.escape(label)}\s*\{{(.*?)^\s*\}};",
        source,
        re.S,
    )
    if not match:
        return None
    status = re.search(r'(?m)^\s*status\s*=\s*"([^"]+)"\s*;', match.group(1))
    return status.group(1) if status else None


class BerylliumGeniQupAliasTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = QUP.read_text(encoding="utf-8")
        cls.panels = [path.read_text(encoding="utf-8") for path in PANEL_DTS]

    def test_base_geni_aliases_are_disabled(self):
        for label in ("i2c14", "spi14", "uart14", "i2c15", "spi15", "uart15"):
            with self.subTest(label=label):
                self.assertEqual(node_status(self.base, label), "disabled")

    def test_each_panel_enables_only_touch_i2c14_alias(self):
        for panel, source in zip(PANEL_DTS, self.panels):
            enabled = []
            for label in ("i2c14", "spi14", "uart14", "i2c15", "spi15", "uart15"):
                if overlay_status(source, label) == "okay":
                    enabled.append(label)
            with self.subTest(panel=panel.name):
                self.assertEqual(enabled, ["i2c14"])

    def test_no_panel_overlay_switches_to_spi_or_uart_alias(self):
        for panel, source in zip(PANEL_DTS, self.panels):
            for label in ("spi14", "uart14", "i2c15", "spi15", "uart15"):
                with self.subTest(panel=panel.name, label=label):
                    self.assertNotEqual(overlay_status(source, label), "okay")


if __name__ == "__main__":
    unittest.main(verbosity=2)
